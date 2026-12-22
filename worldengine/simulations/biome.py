from collections import Counter

import numpy

# one row per temperature zone, from polar to tropical, and in it the biomes from superarid to superhumid;
# the last biome of a row is also used for everything more humid
_BIOMES = (
    (
        "polar desert",
        "ice",
    ),
    (
        "subpolar dry tundra",
        "subpolar moist tundra",
        "subpolar wet tundra",
        "subpolar rain tundra",
    ),
    (
        "boreal desert",
        "boreal dry scrub",
        "boreal moist forest",
        "boreal wet forest",
        "boreal rain forest",
    ),
    (
        "cool temperate desert",
        "cool temperate desert scrub",
        "cool temperate steppe",
        "cool temperate moist forest",
        "cool temperate wet forest",
        "cool temperate rain forest",
    ),
    (
        "warm temperate desert",
        "warm temperate desert scrub",
        "warm temperate thorn scrub",
        "warm temperate dry forest",
        "warm temperate moist forest",
        "warm temperate wet forest",
        "warm temperate rain forest",
    ),
    (
        "subtropical desert",
        "subtropical desert scrub",
        "subtropical thorn woodland",
        "subtropical dry forest",
        "subtropical moist forest",
        "subtropical wet forest",
        "subtropical rain forest",
    ),
    (
        "tropical desert",
        "tropical desert scrub",
        "tropical thorn woodland",
        "tropical very dry forest",
        "tropical dry forest",
        "tropical moist forest",
        "tropical wet forest",
        "tropical rain forest",
    ),
)


class BiomeSimulation:
    @staticmethod
    def is_applicable(world):
        return world.has_humidity() and world.has_temperature() and not world.has_biome()

    @staticmethod
    def execute(world, seed):
        assert seed is not None

        n_humidity_zones = max(len(row) for row in _BIOMES)
        biomes = [row + row[-1:] * (n_humidity_zones - len(row)) for row in _BIOMES]
        without_temperature_zone = ("bare rock",) * n_humidity_zones
        biomes = numpy.array([*biomes, without_temperature_zone], dtype=object)

        # cells outside every zone have index -1, which picks the last row or column
        biome = biomes[world.temperature_zones(), world.humidity_zones()]
        biome[world.layers["ocean"].data] = "ocean"

        world.biome = biome
        return {}, dict(Counter(biome.ravel().tolist()))
