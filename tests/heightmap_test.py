import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy
import png

from worldengine.cli.main import main
from worldengine.model.world import World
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

    def _cli(self, *arguments):
        with mock.patch.object(sys, "argv", ["worldengine", "world", *arguments]):
            main()

    def _write_grayscale(self, filename, rows):
        with open(filename, "wb") as f:
            png.Writer(len(rows[0]), len(rows), greyscale=True, bitdepth=8).write(f, rows)

    def test_flat_sea_and_flat_land_can_be_drawn(self):
        island = numpy.zeros((32, 32), dtype=int)
        island[8:24, 8:24] = numpy.arange(100, 356, 1).reshape(16, 16) // 2
        plateau = numpy.where(island > 0, 200, 0)
        only_land = numpy.full((32, 32), 200)
        with tempfile.TemporaryDirectory() as directory:
            for name, rows in (("island", island), ("plateau", plateau), ("only_land", only_land)):
                source = os.path.join(directory, f"{name}_source.png")
                self._write_grayscale(source, rows.tolist())
                self._cli("--heightmap", source, "-n", name, "-o", directory, "-t", "plates")
                self.assertTrue(os.path.exists(os.path.join(directory, f"{name}_elevation.png")))
                world = World.open_protobuf(os.path.join(directory, f"{name}.world"))
                self.assertTrue(numpy.isfinite(world.layers["sea_depth"].data).all(), name)

    def test_heightmap_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            source = os.path.join(directory, "mine_grayscale.png")
            self._write_grayscale(source, [[0, 100], [200, 250]])
            with open(source, "rb") as f:
                original = f.read()
            self.assertRaises(SystemExit, self._cli, "--heightmap", source, "-n", "mine", "-o", directory, "--gs")
            with open(source, "rb") as f:
                self.assertEqual(original, f.read())

    def test_heightmap_without_land_is_refused(self):
        self.assertRaises(ValueError, world_from_heightmap, "Sea", numpy.zeros((16, 16)), 1)
