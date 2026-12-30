# Environments

The `.ros_docker-config` file within each environment folder is the main configuration file.

## Selecting an Environment

`ros2-docker use <name|path>` saves the selected environment for the machine to a file that the other `ros2-docker` commands read from. Use a name for an environment in this folder, and a path (containing a `/`) for one anywhere else.

## Creating Your Own Environment

Keep your environment in your own repository, so that you don't need to fork this one. It is a folder with these files:

| File                                   | Purpose                                                                    |
| -------------------------------------- | -------------------------------------------------------------------------- |
| `.ros_docker-config`                   | Configuration described below                                              |
| `rosdep-apt.list`, `rosdep-pip.list`   | Packages to install, one per line                                          |
| `.bashrc`, `.bash_aliases`             | Shell setup. `.bashrc` is appended to the default one                      |
| `on_entry.sh`                          | Runs when an Isaac ROS container starts                                    |

Copy the closest folder here as a starting point. The container is named after the folder, with `_` replaced by `-`. Set `CONTAINER_NAME` to change it.

To add your own layers, put `Dockerfile.<key>` files in the environment folder or a folder inside it. Add that folder to `CONFIG_DOCKER_SEARCH_DIRS` and `<key>` to `CONFIG_IMAGE_KEY`. Layers can copy files from the environment folder with `COPY --from=environment <file> <destination>`.

## Argument Descriptions

| Key                         | Description                                                                                                                                                                                                                | Example                                                                                            |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| `CONFIG_IMAGE_KEY`          | REQUIRED. A list of image keys indicating which Dockerfiles are to be built. Inputted as a concatenation of keys separated by `.`. Each key must match the suffix of a Dockerfile's name. See [Build Order](#build-order). | `noble_pip.ccache.auv.install_env.ros2_python_pins`                                                |
| `CONFIG_DOCKER_SEARCH_DIRS` | REQUIRED. A list of directories where the script searches for the Dockerfiles indicated by `CONFIG_IMAGE_KEY`. Relative paths are looked up in the environment folder first, then in this repository.                                                                                                             | `("dockerfiles/common" "dockerfiles/amd64" "dockerfiles/environments")`                            |
| `BUILT_IMAGE`               | REQUIRED. Name of the Docker image. This will be the name of the resultant image built. `ros2-docker start` or `up` will search the disk for the image name and an error will be thrown if the image is not found.         | `isaac-ros-auv-sim:latest`                                                                         |
| `MOUNT_DIRS`                | REQUIRED. List of directories to mount (changes inside the container will be reflected outside and vice versa).                                                                                                            | `("$HOME/workspaces/ros2_ws:/workspaces/ros2_ws" "$HOME/.cache/ccache:/home/admin/.cache/ccache")` |
| `WORKDIR`                   | REQUIRED. Working directory inside a container on start.                                                                                                                                                                   | `/workspaces/isaac_ros-dev`                                                                        |
| `DOCKER_CONTEXT_DIR`        | OPTIONAL, defaults to the root of this repository, which the shared layers need. See https://docs.docker.com/build/concepts/context/.                                                                                                                            | `.`                                                                                                |
| `DOCKER_BUILD_BASE_IMAGE`   | REQUIRED. Base image that the first layer builds from.                                                                                                                                                                     | `nvcr.io/nvidia/isaac/ros:isaac_ros_de03e5dc...-amd64`                                               |

## Dependencies

As of 9 Jul 2025, `opencv-contrib-python<4.12` in `rosdep-pip.list` is required for `numpy<2`, which is required for Jetpack 6's `torch` and ROS packages.

## Build Order

For example, if `CONFIG_DOCKER_SEARCH_DIRS=("dockerfiles/common" "dockerfiles/environments")`, setting `CONFIG_IMAGE_KEY=noble_pip.ccache.auv.install_env.ros2_python_pins` builds these layers in order:

1. `dockerfiles/common/Dockerfile.noble_pip`
2. `dockerfiles/common/Dockerfile.ccache`
3. `dockerfiles/environments/Dockerfile.auv`
4. `dockerfiles/environments/Dockerfile.install_env`
5. `dockerfiles/common/Dockerfile.ros2_python_pins`

The first layer starts from `DOCKER_BUILD_BASE_IMAGE`. The final layer receives `BUILT_IMAGE`.

For Dockerfiles with no cross-dependencies, put Dockerfiles with long build times first. A change to one layer invalidates the cache for every layer after it, even when those later Dockerfiles are untouched. In the example above, a change in `Dockerfile.auv` would trigger a build for `auv`, `install_env`, and `ros2_python_pins`.
