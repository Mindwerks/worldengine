import os
import tempfile
import unittest

import numpy
import png

from worldengine.plates import read_heightmap, world_from_heightmap


class TestHeightmap(unittest.TestCase):
    def _read(self, rows, **png_options):
        with tempfile.TemporaryDirectory() as directory:
            filename = os.path.join(directory, "heightmap.png")
            with open(filename, "wb") as f:
                png.Writer(len(rows[0]) // (3 if not png_options["greyscale"] else 1), len(rows), **png_options).write(
                    f, rows
                )
            return read_heightmap(filename)

    def test_black_to_white_covers_same_range_for_every_bit_depth(self):
        for bitdepth, white in ((8, 255), (16, 65535)):
            elevation = self._read([[0, white], [white, 0]], greyscale=True, bitdepth=bitdepth)
            numpy.testing.assert_array_equal([[0, 10], [10, 0]], elevation)

    def test_color_image_is_refused(self):
        self.assertRaises(ValueError, self._read, [[0, 0, 0, 255, 0, 0]], greyscale=False, bitdepth=8)

    def test_world_follows_heightmap(self):
        y, x = numpy.mgrid[0:32, 0:48]
        elevation = numpy.clip(8 - numpy.hypot(x - 24, y - 16) * 0.6, 0, None)
        w = world_from_heightmap("Island", elevation, 1)
        numpy.testing.assert_array_equal(elevation > 1.0, ~w.layers["ocean"].data)
        self.assertTrue(w.has_biome() and w.has_rivermap())

    def test_heightmap_without_land_is_refused(self):
        self.assertRaises(ValueError, world_from_heightmap, "Sea", numpy.zeros((16, 16)), 1)
