import copy

import numpy

from worldengine.model.world import GenerationParameters, Size, World

# blending these would invent values, e.g. a plate number between two neighbouring plates
_LAYERS_WITHOUT_BLENDING = {"ocean", "biome", "plates", "lake_map", "river_map"}


def _source_positions(start, length, new_length):
    positions = start + (numpy.arange(new_length) + 0.5) * length / new_length - 0.5
    return numpy.clip(positions, start, start + length - 1)


def _nearest(data, rows, columns):
    return data[numpy.ix_(numpy.floor(rows + 0.5).astype(int), numpy.floor(columns + 0.5).astype(int))]


def _bilinear(data, rows, columns):
    top, left = numpy.floor(rows).astype(int), numpy.floor(columns).astype(int)
    bottom, right = numpy.ceil(rows).astype(int), numpy.ceil(columns).astype(int)
    down, across = (rows - top)[:, None], columns - left

    upper = data[numpy.ix_(top, left)] * (1 - across) + data[numpy.ix_(top, right)] * across
    lower = data[numpy.ix_(bottom, left)] * (1 - across) + data[numpy.ix_(bottom, right)] * across
    return upper * (1 - down) + lower * down


def rescale_world(world, name, width, height, subset=None):
    """
    :param subset: x, y, width and height of the part of the world to use, everything by default
    """
    x, y, subset_width, subset_height = subset or (0, 0, world.width, world.height)
    if min(width, height, subset_width, subset_height) < 1:
        raise ValueError("Width and height have to be at least 1")
    if x < 0 or y < 0 or x + subset_width > world.width or y + subset_height > world.height:
        raise ValueError(f"The subset has to be inside the world, which is {world.width} x {world.height}")

    rows = _source_positions(y, subset_height, height)
    columns = _source_positions(x, subset_width, width)

    rescaled = World(
        name,
        Size(width, height),
        world.seed,
        GenerationParameters(world.n_plates, world.ocean_level, world.step),
        world.temps,
        world.humids,
        world.gamma_curve,
        world.curve_offset,
    )
    for layer_name, layer in world.layers.items():
        resample = _nearest if layer_name in _LAYERS_WITHOUT_BLENDING else _bilinear
        rescaled.layers[layer_name] = copy.copy(layer)
        rescaled.layers[layer_name].data = resample(layer.data, rows, columns)
    return rescaled
