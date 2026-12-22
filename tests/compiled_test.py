import os
import subprocess
import sys
import unittest

import numpy

from worldengine.draw import _paint
from worldengine.generation import distance_to_land, fill_ocean
from worldengine.image_io import PNGWriter
from worldengine.model.world import _zones
from worldengine.simulations.erosion import DIR_NEIGHBORS_CENTER, _flow_directions, _river_sources
from worldengine.simulations.irrigation import _spread_water

DIGEST_OF_SMALL_WORLD = """
import hashlib, sys
if sys.argv[1] == "without":
    sys.modules["numba"] = None
import numpy
from worldengine import compiled
from worldengine.plates import world_gen
assert (compiled.numba is None) == (sys.argv[1] == "without")
numpy.random.seed(3)
world = world_gen("small", 48, 32, 3)
print(hashlib.sha256(world.protobuf_serialize()).hexdigest())
"""


class CanvasWithOnlySetPixel:
    def __init__(self):
        self.pixels = {}

    def set_pixel(self, x, y, color):
        self.pixels[x, y] = color


class TestCompiled(unittest.TestCase):
    def test_ocean_does_not_fill_inland_depressions(self):
        elevation = numpy.array([[0, 5, 5, 5, 5], [5, 0, 5, 5, 5], [5, 5, 5, 0, 5], [5, 5, 5, 5, 5]], dtype=float)
        expected = numpy.zeros((4, 5), dtype=bool)
        expected[0, 0] = expected[1, 1] = True
        numpy.testing.assert_array_equal(expected, fill_ocean(elevation, 1.0))

    def test_distance_to_land(self):
        ocean = numpy.array([[False, True, True, True, True]])
        self.assertEqual([[0, 1, 2, 3, -1]], distance_to_land(ocean, 3).tolist())

    def test_water_flows_to_the_lowest_neighbour_but_not_across_the_border(self):
        elevation = numpy.array([[5, 3, 4], [4, 5, 9], [1, 9, 9]], dtype=float)
        directions = numpy.array(DIR_NEIGHBORS_CENTER)
        none, north, east, south, _west = range(5)
        self.assertEqual(
            [[none, none, none], [south, north, none], [none, none, none]],
            _flow_directions(elevation, True, directions).tolist(),
        )
        self.assertEqual(
            [[east, none, none], [south, north, none], [none, none, none]],
            _flow_directions(elevation, False, directions).tolist(),
        )

    def test_river_starts_where_enough_rain_has_come_together(self):
        elevation = numpy.array([[9, 8, 7, 1, 1], [9, 9, 9, 9, 9]], dtype=float)
        directions = numpy.array(DIR_NEIGHBORS_CENTER)
        water_path = _flow_directions(elevation, False, directions)
        water_flow = numpy.zeros(elevation.shape)
        rain = numpy.full(elevation.shape, 0.01)
        ocean = elevation < 2
        sources = _river_sources(rain, elevation, ocean, 5.0, water_flow, water_path, directions)
        self.assertEqual([(2, 0)], [tuple(int(c) for c in source) for source in sources])

    def test_water_spreads_from_its_source_only(self):
        watermap = numpy.array([[0.0, 6.0, 0.0, 9.0]])
        source = numpy.array([[True, True, True, False]])
        resistance = numpy.array([[9, 9, 9], [3, 1, 2], [9, 9, 9]], dtype=float)
        self.assertEqual([[2.0, 6.0, 3.0, 0.0]], _spread_water(watermap, source, resistance).tolist())

    def test_zones(self):
        self.assertEqual([0, 1, 1, 2, -1], _zones(numpy.array([0, 1, 1.5, 2, numpy.nan]), [1, 2]).tolist())

    def test_every_kind_of_target_gets_the_same_pixels(self):
        colors = numpy.arange(24).reshape(2, 3, 4)
        where = numpy.array([[True, False, True], [False, True, True]])
        image, canvas = PNGWriter.rgba_from_dimensions(3, 2), CanvasWithOnlySetPixel()
        _paint(image, colors, where)
        _paint(canvas, colors, where)
        self.assertEqual({(0, 0), (2, 0), (1, 1), (2, 1)}, set(canvas.pixels))
        for (x, y), color in canvas.pixels.items():
            self.assertEqual(color, tuple(image[y, x].tolist()))
        self.assertEqual([0, 0, 0, 0], image[0, 1].tolist())

    def test_world_is_the_same_without_numba(self):
        digests = {
            subprocess.run(
                [sys.executable, "-c", DIGEST_OF_SMALL_WORLD, numba],
                capture_output=True,
                text=True,
                check=True,
                env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)},
            ).stdout
            for numba in ("with", "without")
        }
        self.assertEqual(1, len(digests))
