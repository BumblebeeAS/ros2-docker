"""Check the docker run arguments for each runtime option, using a stub docker."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONFIG = "BUILT_IMAGE=my-robot:latest\nMOUNT_DIRS=()\nWORKDIR=/\nISAAC_ROS_DOCKER_ARGS=()\n"
# No container exists yet, and `docker run` prints its arguments.
DOCKER = '#!/bin/bash\n[[ "$1" == container ]] && exit 1\n[[ "$1" == run ]] && echo "RUN $*"\nexit 0\n'


class RuntimeOptionsTest(unittest.TestCase):
    def docker_run(self, options=""):
        with tempfile.TemporaryDirectory() as temporary:
            environment = Path(temporary) / "my_robot"
            environment.mkdir()
            (environment / ".ros_docker-config").write_text(CONFIG + options)
            docker = Path(temporary) / "docker"
            docker.write_text(DOCKER)
            docker.chmod(0o755)
            variables = {**os.environ, "PATH": f"{temporary}:{os.environ['PATH']}", "HOME": temporary,
                         "XDG_CONFIG_HOME": temporary, "ROS_DOCKER_PROJECT_ROOT": str(ROOT)}
            for arguments in (["use", str(environment)], ["up"]):
                result = subprocess.run([str(ROOT / "ros2-docker"), *arguments], env=variables,
                                        capture_output=True, text=True, check=True)
        return next(line for line in result.stdout.splitlines() if line.startswith("RUN "))

    def test_defaults_give_full_hardware_access(self):
        command = self.docker_run()
        for argument in ("--runtime nvidia", "--privileged", "-v /dev:/dev", "--network host", "--ipc host"):
            self.assertIn(argument, command)

    def test_options_can_be_turned_off(self):
        command = self.docker_run(
            "USE_NVIDIA=0\nPRIVILEGED=0\nMOUNT_DEVICES=0\nNETWORK_MODE=bridge\nIPC_MODE=private\n")
        for argument in ("nvidia", "NVIDIA", "--privileged", "/dev:/dev", "--pid", "tegra"):
            self.assertNotIn(argument, command)
        self.assertIn("--network bridge --ipc private", command)
        self.assertEqual(command.count("--group-add"), 1)


if __name__ == "__main__":
    unittest.main()
