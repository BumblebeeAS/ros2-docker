"""Check that an environment can live outside this repository, without Docker."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONFIG = """CONFIG_IMAGE_KEY=ccache.my_layer.install_env
CONFIG_DOCKER_SEARCH_DIRS=("dockerfiles" "dockerfiles/common" "dockerfiles/environments")
BUILT_IMAGE=my-robot:latest
MOUNT_DIRS=()
WORKDIR=/
DOCKER_BUILD_BASE_IMAGE=ros:jazzy-ros-base-noble
"""


class ExternalEnvironmentTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name).resolve() / "my project"
        self.environment = self.project / "my_robot"
        (self.environment / "dockerfiles").mkdir(parents=True)
        (self.environment / ".ros_docker-config").write_text(CONFIG)
        for layer in ("my_layer", "ccache"):
            (self.environment / f"dockerfiles/Dockerfile.{layer}").touch()
        self.variables = {**os.environ, "XDG_CONFIG_HOME": str(self.project / "config"),
                          "ROS_DOCKER_PROJECT_ROOT": str(ROOT)}

    def run_cli(self, *arguments, **options):
        return subprocess.run([str(ROOT / "ros2-docker"), *arguments], env=self.variables,
                              capture_output=True, text=True, **options)

    def test_selected_path_works_from_any_folder(self):
        self.run_cli("use", "./my_robot", cwd=self.project, check=True)
        result = self.run_cli("config", cwd="/", check=True)
        self.assertEqual(result.stdout.splitlines()[0], str(self.environment / ".ros_docker-config"))
        self.assertNotEqual(self.run_cli("use", "./missing", cwd=self.project).returncode, 0)

    def test_build_uses_environment_files_before_shared_layers(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "build_image_layers.py"), "--print",
             "--config", str(self.environment / ".ros_docker-config")],
            capture_output=True, text=True, check=True)
        for expected in (self.environment / "dockerfiles/Dockerfile.ccache",
                         self.environment / "dockerfiles/Dockerfile.my_layer",
                         ROOT / "dockerfiles/environments/Dockerfile.install_env"):
            self.assertIn(f'"{expected}"', result.stdout)
        self.assertEqual(result.stdout.count(f'environment = "{self.environment}"'), 3)


if __name__ == "__main__":
    unittest.main()
