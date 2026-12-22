import numpy

from worldengine.compiled import compiled


@compiled
def _freeze(can_freeze, chances, solid_map, surrounding_tile_influence, random_values):
    """Every tile that freezes makes its neighbours more likely to freeze, solid_map is updated"""
    height, width = can_freeze.shape
    frozen = numpy.zeros((height, width), dtype=numpy.bool_)
    i = 0
    for y in range(height):
        for x in range(width):
            if not can_freeze[y, x]:
                continue
            chance = chances[y, x]
            if 0 < x < width - 1 and 0 < y < height - 1:  # exclude borders
                solid_neighbours = 0
                for ny in range(y - 1, y + 2):
                    for nx in range(x - 1, x + 2):
                        if solid_map[ny, nx] and (ny != y or nx != x):
                            solid_neighbours += 1
                # map amount of tiles to chance-modifier, [-1.0, 1.0]
                chance += (solid_neighbours / 4 - 1.0) * surrounding_tile_influence
            if random_values[i] <= chance:  # always freeze for chance >= 1.0, never for <= 0.0
                solid_map[y, x] = True
                frozen[y, x] = True
            i += 1
    return frozen


class IcecapSimulation:
    """This class creates an "ice-map", i.e. a numpy array with positive values
    that describe the thickness of the ice at a certain spot of the world.
    Ice can appear wherever there is an ocean and the temperature is cold enough.
    """

    # TODO: Find out if a desert planet could still freeze or if the freeze-threshold is dynamic.
    # TODO: Freeze rivers etc.

    @staticmethod
    def is_applicable(world):
        return world.has_ocean() and world.has_temperature()

    def execute(self, world, seed):
        world.icecap = self._calculate(world, seed)

    @staticmethod
    def _calculate(world, seed):
        # constants for convenience (or performance)
        ocean = world.layers["ocean"].data
        temperature = world.layers["temperature"].data

        # primary constants (could be used as global variables at some point);
        # all values should be in [0, 1]

        # only the coldest x% of the cold area will freeze (0 = no ice, 1 = all ice)
        max_freeze_percentage = 0.60

        # the warmest x% of freezable area won't completely freeze (RNG decides)
        freeze_chance_window = 0.20

        # chance-modifier to freeze a slightly warm tile when neighbors are frozen
        surrounding_tile_influence = 0.5

        # secondary constants
        temp_min = temperature.min()  # coldest spot in the world

        # upper temperature-limit for freezing effects
        freeze_threshold = world.layers["temperature"].thresholds[0][1]
        # Cold biomes: TODO: find and pick most appropriate threshold
        #    polar: self.temperature['thresholds'][0][1]
        #   alpine: self.temperature['thresholds'][1][1]
        #   boreal: self.temperature['thresholds'][2][1]

        # derived constants

        # calculate freeze threshold above min
        freeze_threshold = (freeze_threshold - temp_min) * max_freeze_percentage
        freeze_chance_threshold = freeze_threshold * (1.0 - freeze_chance_window)

        rng = numpy.random.RandomState(seed)  # create our own random generator

        # map that is True whenever there is land or (certain) ice around
        solid_map = numpy.logical_or(temperature <= freeze_chance_threshold + temp_min, numpy.logical_not(ocean))

        can_freeze = numpy.logical_and(ocean, temperature - temp_min < freeze_threshold)

        # map temperature to freeze-chance (linear interpolation)
        # *will* freeze for temp_min <= t <= freeze_chance_threshold
        # *can* freeze for freeze_chance_threshold < t < freeze_threshold
        chances = numpy.interp(temperature, [temp_min, freeze_chance_threshold, freeze_threshold], [1.0, 1.0, 0.0])

        frozen = _freeze(can_freeze, chances, solid_map, surrounding_tile_influence, rng.rand(can_freeze.sum()))
        # thickness of the ice (arbitrary scale)
        return numpy.where(frozen, freeze_threshold - (temperature - temp_min), 0.0)
