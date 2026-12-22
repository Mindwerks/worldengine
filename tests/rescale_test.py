import numpy

from tests.draw_test import TestBase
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

    def test_subset_outside_world_is_refused(self):
        self.assertRaises(ValueError, rescale_world, self.world, "Bad", 10, 10, subset=(self.world.width, 0, 5, 5))
