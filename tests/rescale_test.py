import filecmp
import os
import shutil
import sys
import tempfile
from unittest import mock

import numpy

from tests.draw_test import TestBase
from worldengine.cli.main import main
from worldengine.image_io import PNGReader
from worldengine.model.world import World
from worldengine.rescale import rescale_world


class TestRescale(TestBase):
    def setUp(self):
        super().setUp()
        self.world = World.open_protobuf("%s/seed_28070.world" % self.tests_data_dir)

    def test_same_size_changes_nothing(self):
        rescaled = rescale_world(self.world, self.world.name, self.world.width, self.world.height)
        self.assertEqual(self.world, rescaled)

    def test_subset_at_original_size_is_a_crop(self):
        rescaled = rescale_world(self.world, "Crop", 30, 20, subset=(5, 7, 30, 20))
        for name, layer in self.world.layers.items():
            numpy.testing.assert_array_equal(layer.data[7:27, 5:35], rescaled.layers[name].data, name)

    def test_enlarging_stays_in_range_and_can_be_saved(self):
        width, height = self.world.width * 2, self.world.height * 3
        rescaled = rescale_world(self.world, "Large", width, height)
        loaded = World.protobuf_unserialize(rescaled.protobuf_serialize())
        for name, layer in self.world.layers.items():
            data = loaded.layers[name].data
            self.assertEqual((height, width), data.shape, name)
            if name == "biome":
                self.assertLessEqual(set(data.flat), set(layer.data.flat))
            else:
                self.assertTrue(layer.min() - 1e-9 <= data.min() and data.max() <= layer.max() + 1e-9, name)

    def _rescale(self, filename, *arguments):
        with mock.patch.object(
            sys, "argv", ["worldengine", "rescale", filename, "--rescale-to", "40", "30", *arguments]
        ):
            main()

    def test_world_is_not_overwritten(self):
        original = "%s/seed_28070.world" % self.tests_data_dir
        with tempfile.TemporaryDirectory() as directory:
            filename = os.path.join(directory, "mine.world")
            shutil.copy(original, filename)
            self.assertRaises(SystemExit, self._rescale, filename, "-n", "mine", "-o", directory)
            self.assertTrue(filecmp.cmp(original, filename, shallow=False))

    def test_black_and_white_images(self):
        with tempfile.TemporaryDirectory() as directory:
            self._rescale("%s/seed_28070.world" % self.tests_data_dir, "-n", "gray", "-o", directory, "--bw")
            for layer in ("precipitation", "temperature"):
                pixels = PNGReader(os.path.join(directory, f"gray_{layer}.png")).array
                self.assertEqual((30, 40), pixels.shape[:2])
                self.assertTrue(
                    (pixels[:, :, 0] == pixels[:, :, 1]).all() and (pixels[:, :, 0] == pixels[:, :, 2]).all()
                )
                self.assertEqual((0, 255), (pixels[:, :, 0].min(), pixels[:, :, 0].max()))

    def test_subset_outside_world_is_refused(self):
        self.assertRaises(ValueError, rescale_world, self.world, "Bad", 10, 10, subset=(self.world.width, 0, 5, 5))
