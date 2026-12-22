import numpy

from worldengine.common import anti_alias, get_verbose, print_elapsed_time_if_verbose
from worldengine.compiled import compiled
from worldengine.model.world import Step
from worldengine.simplex import snoise2
from worldengine.simulations.basic import find_threshold_f
from worldengine.simulations.biome import BiomeSimulation
from worldengine.simulations.erosion import ErosionSimulation
from worldengine.simulations.humidity import HumiditySimulation
from worldengine.simulations.hydrology import WatermapSimulation
from worldengine.simulations.icecap import IcecapSimulation
from worldengine.simulations.irrigation import IrrigationSimulation
from worldengine.simulations.permeability import PermeabilitySimulation
from worldengine.simulations.precipitation import PrecipitationSimulation
from worldengine.simulations.temperature import TemperatureSimulation

# ------------------
# Initial generation
# ------------------


def center_land(world):
    """Translate the map horizontally and vertically to put as much ocean as
    possible at the borders. It operates on elevation and plates map"""

    y_sums = world.layers["elevation"].data.sum(1)  # 1 == sum along x-axis
    y_with_min_sum = y_sums.argmin()
    if get_verbose():
        print("geo.center_land: height complete")

    x_sums = world.layers["elevation"].data.sum(0)  # 0 == sum along y-axis
    x_with_min_sum = x_sums.argmin()
    if get_verbose():
        print("geo.center_land: width complete")

    latshift = 0
    world.layers["elevation"].data = numpy.roll(
        numpy.roll(world.layers["elevation"].data, -y_with_min_sum + latshift, axis=0), -x_with_min_sum, axis=1
    )
    world.layers["plates"].data = numpy.roll(
        numpy.roll(world.layers["plates"].data, -y_with_min_sum + latshift, axis=0), -x_with_min_sum, axis=1
    )
    if get_verbose():
        print("geo.center_land: width complete")


def place_oceans_at_map_borders(world):
    """
    Lower the elevation near the border of the map
    """

    ocean_border = int(min(30, max(world.width / 5, world.height / 5)))

    def place_ocean(x, y, i):
        world.layers["elevation"].data[y, x] = (world.layers["elevation"].data[y, x] * i) / ocean_border

    for x in range(world.width):
        for i in range(ocean_border):
            place_ocean(x, i, i)
            place_ocean(x, world.height - i - 1, i)

    for y in range(world.height):
        for i in range(ocean_border):
            place_ocean(i, y, i)
            place_ocean(world.width - i - 1, y, i)


def add_noise_to_elevation(world, seed, noise_level=1.0):
    octaves = 8
    freq = 16.0 * octaves
    x = numpy.arange(world.width)
    y = numpy.arange(world.height).reshape(-1, 1)
    n = snoise2(x / freq * 2, y / freq * 2, octaves, base=seed)
    world.layers["elevation"].data += n * numpy.float32(noise_level)


def fill_ocean(elevation, sea_level):
    return _fill_ocean(elevation, elevation.dtype.type(sea_level))


@compiled
def _fill_ocean(elevation, sea_level):
    height, width = elevation.shape
    ocean = numpy.zeros((height, width), dtype=numpy.bool_)
    to_expand = []
    for y in range(height):
        for x in range(width):
            at_border = y == 0 or x == 0 or y == height - 1 or x == width - 1
            if at_border and elevation[y, x] <= sea_level:
                ocean[y, x] = True
                to_expand.append((y, x))
    while to_expand:
        y, x = to_expand.pop()
        for ny in range(max(y - 1, 0), min(y + 2, height)):
            for nx in range(max(x - 1, 0), min(x + 2, width)):
                if not ocean[ny, nx] and elevation[ny, nx] <= sea_level:
                    ocean[ny, nx] = True
                    to_expand.append((ny, nx))
    return ocean


def initialize_ocean_and_thresholds(world, ocean_level=1.0):
    """
    Calculate the ocean, the sea depth and the elevation thresholds
    :param world: a world having elevation but not thresholds
    :param ocean_level: the elevation representing the ocean level
    :return: nothing, the world will be changed
    """
    e = world.layers["elevation"].data
    ocean = fill_ocean(e, ocean_level)
    hl = find_threshold_f(e, 0.10)  # the highest 10% of all (!) land are declared hills
    ml = find_threshold_f(e, 0.03)  # the highest 3% are declared mountains
    e_th = [("sea", ocean_level), ("plain", hl), ("hill", ml), ("mountain", None)]
    harmonize_ocean(ocean, e, ocean_level)
    world.ocean = ocean
    world.elevation = (e, e_th)
    world.sea_depth = sea_depth(world, ocean_level)


def harmonize_ocean(ocean, elevation, ocean_level):
    """
    The goal of this function is to make the ocean floor less noisy.
    The underwater erosion should cause the ocean floor to be more uniform
    """

    shallow_sea = ocean_level * 0.85
    midpoint = shallow_sea / 2.0

    ocean_points = numpy.logical_and(elevation < shallow_sea, ocean)

    shallow_ocean = numpy.logical_and(elevation < midpoint, ocean_points)
    elevation[shallow_ocean] = midpoint - ((midpoint - elevation[shallow_ocean]) / 5.0)

    deep_ocean = numpy.logical_and(elevation > midpoint, ocean_points)
    elevation[deep_ocean] = midpoint + ((elevation[deep_ocean] - midpoint) / 5.0)


# ----
# Misc
# ----


@compiled
def distance_to_land(ocean, max_distance):
    """0 for land and -1 for anything further away than max_distance"""
    height, width = ocean.shape
    distances = numpy.where(ocean, -1, 0)
    for distance in range(max_distance):
        for y in range(height):
            for x in range(width):
                if distances[y, x] != distance:
                    continue
                for ny in range(max(y - 1, 0), min(y + 2, height)):
                    for nx in range(max(x - 1, 0), min(x + 2, width)):
                        if distances[ny, nx] == -1:
                            distances[ny, nx] = distance + 1
    return distances


def sea_depth(world, sea_level):
    # We want to multiply the raw sea_depth by one of these factors
    # depending on the distance from the next land
    # possible TODO: make this a parameter
    factors = numpy.array([0.0, 0.3, 0.5, 0.7, 0.9])

    distances = distance_to_land(world.layers["ocean"].data, len(factors))

    result = sea_level - world.layers["elevation"].data
    near_land = distances > 0
    result[near_land] *= factors[distances[near_land] - 1]

    result = anti_alias(result, 10)

    min_depth = result.min()
    max_depth = result.max()
    if min_depth == max_depth:
        return numpy.zeros_like(result)
    result = (result - min_depth) / (max_depth - min_depth)

    return result


def generate_world(w, step):
    if isinstance(step, str):
        step = Step.get_by_name(step)

    if not step.include_precipitations:
        return w

    # Prepare sufficient seeds for the different steps of the generation
    # create a fresh RNG in case the global RNG is compromised
    # (i.e. has been queried an indefinite amount of times before generate_world() was called)
    rng = numpy.random.RandomState(w.seed)
    # choose lowest common denominator (32 bit Windows numpy cannot handle a larger value)
    sub_seeds = rng.randint(0, numpy.iinfo(numpy.int32).max, size=100)
    # after 0.19.0 do not ever switch out the seeds here to maximize seed-compatibility
    seed_dict = {
        "PrecipitationSimulation": sub_seeds[0],
        "ErosionSimulation": sub_seeds[1],
        "WatermapSimulation": sub_seeds[2],
        "IrrigationSimulation": sub_seeds[3],
        "TemperatureSimulation": sub_seeds[4],
        "HumiditySimulation": sub_seeds[5],
        "PermeabilitySimulation": sub_seeds[6],
        "BiomeSimulation": sub_seeds[7],
        "IcecapSimulation": sub_seeds[8],
        "": sub_seeds[99],
    }

    def simulate(simulation):
        simulation_name = type(simulation).__name__
        with print_elapsed_time_if_verbose(simulation_name.removesuffix("Simulation").lower()):
            return simulation.execute(w, seed_dict[simulation_name])

    simulate(TemperatureSimulation())
    simulate(PrecipitationSimulation())

    if not step.include_erosion:
        return w
    simulate(ErosionSimulation())  # seed not currently used

    simulate(WatermapSimulation())  # seed not currently used

    # FIXME: create setters
    simulate(IrrigationSimulation())  # seed not currently used
    simulate(HumiditySimulation())  # seed not currently used

    simulate(PermeabilitySimulation())

    cm, biome_cm = simulate(BiomeSimulation())  # seed not currently used
    for cl in cm:
        count = cm[cl]
        if get_verbose():
            print("%s = %i" % (str(cl), count))

    if get_verbose():
        print("")  # empty line
        print("Biome obtained:")

    for cl in biome_cm:
        count = biome_cm[cl]
        if get_verbose():
            print(" %30s = %7i" % (str(cl), count))

    simulate(IcecapSimulation())  # makes use of temperature-map

    return w
