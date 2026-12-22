import numpy

RELIEF_SHARE_OF_LONGEST_SIDE = 0.1
BASE_SHARE_OF_LONGEST_SIDE = 0.02

_TRIANGLE = numpy.dtype([("normal", "<f4", 3), ("vertices", "<f4", (3, 3)), ("attributes", "<u2")])


def _surface_heights(world):
    """Sea floor is flattened, so that the coastline is visible on a print"""
    heights = numpy.maximum(world.layers["elevation"].data, world.sea_level()).astype(numpy.float64)
    heights -= heights.min()
    longest_side = max(heights.shape)
    if heights.max() > 0:
        heights *= longest_side * RELIEF_SHARE_OF_LONGEST_SIDE / heights.max()
    return heights + longest_side * BASE_SHARE_OF_LONGEST_SIDE


def _triangles(a, b, c, d):
    """Split quads, with their corners counterclockwise when seen from outside, in two triangles each"""
    quads = [corner.reshape(-1, 3) for corner in (a, b, c, d)]
    return numpy.concatenate([numpy.stack([quads[i] for i in corners], axis=1) for corners in ((0, 1, 2), (0, 2, 3))])


def solid_triangles(world):
    heights = _surface_heights(world)
    rows, columns = heights.shape
    x, y = numpy.meshgrid(numpy.arange(columns), numpy.arange(rows)[::-1])  # north is up
    top = numpy.stack([x, y, heights], axis=-1)
    bottom = numpy.stack([x, y, numpy.zeros_like(heights)], axis=-1)

    parts = [
        _triangles(top[1:, :-1], top[1:, 1:], top[:-1, 1:], top[:-1, :-1]),
        _triangles(bottom[1:, :-1], bottom[:-1, :-1], bottom[:-1, 1:], bottom[1:, 1:]),
    ]
    south, east, north, west = (
        (top[-1], bottom[-1]),
        (top[::-1, -1], bottom[::-1, -1]),
        (top[0, ::-1], bottom[0, ::-1]),
        (top[:, 0], bottom[:, 0]),
    )
    for upper, lower in (south, east, north, west):
        parts.append(_triangles(lower[:-1], lower[1:], upper[1:], upper[:-1]))
    return numpy.concatenate(parts)


def save_world_to_stl(world, filename):
    vertices = solid_triangles(world)
    normals = numpy.cross(vertices[:, 1] - vertices[:, 0], vertices[:, 2] - vertices[:, 0])
    normals /= numpy.linalg.norm(normals, axis=1, keepdims=True)

    triangles = numpy.zeros(len(vertices), dtype=_TRIANGLE)
    triangles["normal"] = normals
    triangles["vertices"] = vertices
    with open(filename, "wb") as f:
        f.write(b"WorldEngine".ljust(80, b"\0"))
        f.write(numpy.uint32(len(triangles)).astype("<u4").tobytes())
        f.write(triangles.tobytes())
