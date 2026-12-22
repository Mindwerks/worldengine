import os
import subprocess
import sys
import tempfile
import unittest

import pytest

from tests.draw_test import TestBase
from worldengine import __main__
from worldengine.cli.main import load_world, main, name_without_directories
from worldengine.hdf5_serialization import save_world_to_hdf5


class TestCLI(TestBase):
    def setUp(self):
        super().setUp()
        self.world = "%s/seed_28070.world" % self.tests_data_dir

    def test__main__(self):
        assert __main__

    def test_runs_as_module_and_as_directory(self):
        package_dir = os.path.dirname(__main__.__file__)
        for target in (["-m", "worldengine"], [package_dir]):
            result = subprocess.run(
                [sys.executable, *target, "--help"], cwd=os.path.dirname(package_dir), capture_output=True, text=True
            )
            self.assertEqual(0, result.returncode, result.stderr)

    def test_options(self):
        sys.argv = ["python", "--help"]
        self.assertRaises(SystemExit, main)
        sys.argv = ["python", "--version"]
        self.assertRaises(SystemExit, main)
        sys.argv = ["python", "info"]
        self.assertRaises(SystemExit, main)
        sys.argv = ["python", "infooooooooo"]
        self.assertRaises(SystemExit, main)
        sys.argv = ["python", "info", "does_not_exist"]
        self.assertRaises(SystemExit, main)
        sys.argv = ["python", "info", "--gs"]
        self.assertRaises(SystemExit, main)
        sys.argv = ["python", "-o", __file__]
        self.assertRaises(Exception, main)
        sys.argv = ["python", "info", "-o", "test_dir"]
        self.assertRaises(SystemExit, main)
        self.assertTrue(os.path.isdir("test_dir"))
        sys.argv = ["python", "plates", "--number-of-plates", "0"]
        self.assertRaises(SystemExit, main)
        sys.argv = ["python", "plates", "--number-of-plates", "101"]
        self.assertRaises(SystemExit, main)

    @pytest.mark.skipif(sys.platform == "win32", reason="PyPlatec has known stability issues on Windows")
    def test_warnings(self):
        sys.argv = [
            "python",
            "--width",
            "16",
            "--height",
            "16",
            "--temps",
            "1.1/.235/.406/.561/.634/-.1",
            "--humidity",
            "1.1/.222/.493/.764/.927/.986/-.1",
        ]
        try:
            main()
        except Exception as e:
            raise e

    def test_smoke_info(self):
        backup_argv = sys.argv
        sys.argv = ["python", "info", self.world]
        try:
            main()
        except Exception as e:
            raise e
        # TODO: fill in the rest of the options and their possibilities
        sys.argv = backup_argv

    def test_world_name_cannot_choose_output_directory(self):
        world = load_world(self.world)
        for name in ("world", "../world", "/tmp/world", "..\\world", "C:world"):
            world.name = name
            self.assertEqual("world", name_without_directories(world))

    def test_load_world_detects_format(self):
        world = load_world(self.world)
        with tempfile.TemporaryDirectory() as directory:
            hdf5_filename = os.path.join(directory, "hdf5.world")
            save_world_to_hdf5(world, hdf5_filename)
            self.assertEqual(world.name, load_world(hdf5_filename).name)

            text_filename = os.path.join(directory, "text.world")
            with open(text_filename, "w") as f:
                f.write("not a world")
            self.assertRaises(Exception, load_world, text_filename)

    @pytest.mark.skipif(sys.platform == "win32", reason="PyPlatec has known stability issues on Windows")
    def test_smoke_full(self):
        # the big smoke test, can we go through
        # everything without it exploding?
        sys.argv = [
            "python",
            "--width",
            "16",
            "--height",
            "16",
            "-r",
            "-v",
            "--gs",
            "--scatter",
            "--temps",
            ".126/.235/.406/.561/.634/.876",
            "--humidity",
            ".059/.222/.493/.764/.927/.986/.998",
            "-go",
            ".2",
            "-gv",
            "1.25",
        ]
        try:
            main()
        except Exception as e:
            raise e

    def test_smoke_ancient(self):
        backup_argv = sys.argv
        sys.argv = ["python", "ancient_map", "-w", self.world]
        try:
            main()
        except Exception as e:
            raise e
        sys.argv = backup_argv

    @pytest.mark.skipif(sys.platform == "win32", reason="PyPlatec has known stability issues on Windows")
    def test_smoke_plates(self):
        backup_argv = sys.argv
        sys.argv = ["python", "plates", "--width", "16", "--height", "16", "--number-of-plates", "2"]
        try:
            main()
        except Exception as e:
            raise e
        sys.argv = backup_argv


if __name__ == "__main__":
    unittest.main()
