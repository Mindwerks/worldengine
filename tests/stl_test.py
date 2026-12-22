import os
import tempfile
from collections import Counter

import numpy

from tests.draw_test import TestBase
from worldengine.model.world import World
from worldengine.stl import save_world_to_stl, solid_triangles


class TestStl(TestBase):
    def setUp(self):
        super().setUp()
        self.world = World.open_protobuf("%s/seed_28070.world" % self.tests_data_dir)

    def test_solid_is_closed_and_faces_outwards(self):
        for name in ("elevation", "ocean"):
            self.world.layers[name].data = self.world.layers[name].data[:12, :20]
        triangles = solid_triangles(self.world)

        edges = Counter()
        for triangle in triangles:
            corners = [tuple(corner) for corner in triangle]
            edges.update(zip(corners, corners[1:] + corners[:1]))
        self.assertTrue(all(n == 1 and edges[(b, a)] == 1 for (a, b), n in list(edges.items())))

        volume = numpy.einsum("ij,ij->i", triangles[:, 0], numpy.cross(triangles[:, 1], triangles[:, 2])).sum() / 6
        self.assertGreater(volume, 0)

    def test_file_size_matches_triangle_count(self):
        with tempfile.TemporaryDirectory() as directory:
            filename = os.path.join(directory, "world.stl")
            save_world_to_stl(self.world, filename)
            with open(filename, "rb") as f:
                content = f.read()
        triangle_count = int.from_bytes(content[80:84], "little")
        self.assertEqual(len(solid_triangles(self.world)), triangle_count)
        self.assertEqual(84 + 50 * triangle_count, len(content))
