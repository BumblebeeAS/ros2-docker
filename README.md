# ROS 2 Docker <!-- omit from toc -->

A set of scripts to ease development with layered ROS 2 Docker containers, including [Isaac ROS](https://nvidia-isaac-ros.github.io/).

- [Quick Start](#quick-start)
- [Available Environments](#available-environments)
- [Sample Hardware and OS Requirements](#sample-hardware-and-os-requirements)
- [Installation](#installation)
  - [Installation on Jetson](#installation-on-jetson)
  - [Installation on x86\_64](#installation-on-x86_64)
- [Build a ROS 2 Docker Image](#build-a-ros-2-docker-image)
- [Production](#production)
- [ROS Dependencies](#ros-dependencies)
- [Notes](#notes)
  - [TODO](#todo)
  - [Issues](#issues)
- [License](#license)

## Quick Start

The `ros-jazzy` environment runs on any Ubuntu machine with [Docker](https://docs.docker.com/engine/install/ubuntu/) and doesn't need an NVIDIA GPU.

```bash
git clone https://github.com/BumblebeeAS/ros2-docker.git ~/workspaces/ros2-docker
cd ~/workspaces/ros2-docker
./setup.sh

ros2-docker use ros-jazzy
ros2-docker build
ros2-docker start
```

Your host folder `~/workspaces/ros2_ws` is now mounted at `~/ros2_ws` in the container. Try `ros2 run demo_nodes_cpp talker`.

On a Jetson, follow [Installation on Jetson](#installation-on-jetson), then use the `jetson` environment instead. To set up your own robot, see [Creating Your Own Environment](environments/README.md#creating-your-own-environment).

## Available Environments

All environments use a common runtime setup (`dockerfiles/environments/Dockerfile.install_env`):

- Base tooling: `tmux`, `tmuxp`, `colcon-clean`, `foxglove-bridge`, `speedtest-cli`
- Per-environment shell setup: `.bashrc`, `.bash_aliases`, `on_entry.sh`
- Per-environment ROS dependencies: `rosdep-apt.list`, `rosdep-pip.list`
- Environment-defined workspace and cache mounts

The Isaac ROS environments come with a GPU-accelerated vision stack utilizing TensorRT optimized for edge inference on Jetsons.

Environment-specific differences come from the `CONFIG_IMAGE_KEY` chain in each `.ros_docker-config`.

We deploy on three types of vehicles:

- Autonomous Surface Vehicle (ASVs)
- Autonomous Underwater Vehicles (AUVs)
- Unmanned Aerial Vehicles (UAVs)

| Environment | Primary use                                                                             | Unique features                                                        |
| ----------- | --------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `asv`       | ASV software stack on Jetson                                                            | Spinnaker support for cameras, `eigen-quadprog`, `pcl`, `rtcm`, `nmea` |
| `auv`       | AUV software stack on Jetson                                                            |                                                                        |
| `auv_sim`   | AUV simulation with [DAVE Sim](https://field-robotics-lab.github.io/dave.doc/) + Gazebo |                                                                        |
| `uav`      | UAV software stack on Jetson                                                            | PX4 DDS bridge support via Micro XRCE-DDS Agent, Argus camera support  |
| `uav_sim`  | UAV simulation with PX4 + Gazebo                                                        | PX4 Autopilot SITL + Gazebo, MAVSDK tooling                            |
| `jetson`    | General Isaac ROS development on Jetson                                                 | Isaac ROS image, GPU and device access                                 |
| `ros-jazzy` | General ROS 2 Jazzy development                                                          | Standard ROS image, no NVIDIA GPU needed                               |
| `bluerov_ws` | BlueROV simulation demos from [BumblebeeAS/examples](https://github.com/BumblebeeAS/examples) | Standard ROS Jazzy image, ArduSub/Gazebo base, CUDA perception stack  |

Tip: start from the nearest environment and tune `rosdep-apt.list`, `rosdep-pip.list`, and `CONFIG_IMAGE_KEY` for your project.

The `uav` environment uses GSCam with Isaac ROS 5.0 / ROS 2 Lyrical for the two IMX219 cameras. Each camera and its processing nodes run in a separate component container.

### UAV DDS

The UAV environment sets domain 38 (matching PX4), `rmw_fastrtps_cpp`, and onboard-only discovery through `/etc/ros/dds/fastdds_local.xml`. These settings apply to every container process. Set `RMW_IMPLEMENTATION` or `FASTDDS_DEFAULT_PROFILES_FILE` before `ros2-docker up` to override them; `CONFIG_ROS_DOMAIN_ID` takes precedence over the host domain.

Profiles in `environments/uav/dds` are mounted read-only at `/etc/ros/dds`. DDS Router 3.5.4 and its private libraries live under `/opt/ddsrouter`. Its named participants use ASV domain 2 and UAV domain 38; [bring-up](https://github.com/BumblebeeAS/bring-up/pull/28) owns the topic policy and startup.

## Sample Hardware and OS Requirements

We tested this repository on these configurations:

| Scenario                       | Sample hardware                                          | Sample OS / platform           | Environments          |
| ------------------------------ | -------------------------------------------------------- | ------------------------------ | --------------------- |
| Jetson development (`aarch64`) | Jetson Orin NX, AGX Orin or AGX Thor, 40 GB+ free disk   | JetPack 7 (Ubuntu 24.04 based) | `asv`, `auv`, `uav`  |
| Workstation (`x86_64`)         | 8+ CPU cores, 16-32 GB RAM, NVIDIA GPU, 50 GB+ free disk | Ubuntu 24.04 LTS               | `auv_sim`, `uav_sim` |

We tested on NVIDIA's Isaac ROS 4.6 images from the [NGC tag catalog](https://catalog.ngc.nvidia.com/orgs/nvidia/isaac/containers/ros/-/tags):

- `nvcr.io/nvidia/isaac/ros:isaac_ros_de03e5dcb6796908b25f26e17c263ea5-amd64`
- `nvcr.io/nvidia/isaac/ros:isaac_ros_de03e5dcb6796908b25f26e17c263ea5-arm64-jetpack`

These are the latest versions as of 14 Aug 2026. Feel free to update accordingly.

Start `nvargus-daemon` on the host before `ros2-docker up`; `REQUIRE_ARGUS=1` checks and mounts its socket for GStreamer. After restarting the daemon, recreate the container with `ros2-docker down` and `ros2-docker up` to refresh the socket mount.

## Installation

_For ease of installation, save this directory as `~/workspaces/ros2-docker`._

### Installation on Jetson

<details>
<summary><strong>Installation on Jetson</strong></summary>
</br>

Source: [https://nvidia-isaac-ros.github.io/getting_started/compute/index.html](https://nvidia-isaac-ros.github.io/getting_started/compute/index.html)

Commands from the above website are pasted below:

#### Install Jetpack <!-- omit from toc -->

```bash
sudo apt install nvidia-jetpack
```

#### Install Docker <!-- omit from toc -->

```bash
# Add Docker's official GPG key:
sudo apt-get update
sudo apt-get install ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

# Add the repository to Apt sources:
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update

sudo apt-get install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

#### Add Docker to User Group <!-- omit from toc -->

```bash
sudo usermod -aG docker $USER
newgrp docker
```

Reboot the computer for the changes to take effect.

#### Setup Isaac ROS <!-- omit from toc -->

Source: [https://nvidia-isaac-ros.github.io/getting_started/index.html](https://nvidia-isaac-ros.github.io/getting_started/index.html)

Commands from the above website are pasted below:

```bash
sudo systemctl daemon-reload && sudo systemctl restart docker

mkdir -p ~/workspaces/isaac_ros-dev/src
echo "export ISAAC_ROS_WS=${HOME}/workspaces/isaac_ros-dev/" >> ~/.bashrc
source ~/.bashrc
```

#### Jetson Clocks (Optional) <!-- omit from toc -->

Running `sudo jetson_clocks` maximises Jetson performance. We can make `jetson_clocks` run on start up.

Create the file `/etc/systemd/system/jetsonClocks.service` and add the following lines:

```
[Unit]
Description=Maximize Jetson Performance
After=nvpmodel.service
Requires=nvpmodel.service

[Service]
ExecStart=/usr/bin/jetson_clocks

[Install]
WantedBy=multi-user.target
```

Then run the following commands

```bash
sudo chmod 644 /etc/systemd/system/jetsonClocks.service
sudo systemctl daemon-reload
sudo systemctl enable jetsonClocks.service
```

Reboot the computer to let the changes take effect.

#### Add Authorized SSH Keys (Optional) <!-- omit from toc -->

To avoid keying in the password each time login in via SSH, add the client computer's public key (e.g. `id_rsa.pub`) into `~/.ssh/authorized_keys`. Note that `~/.ssh/authorized_keys` should be a **file** not a folder.

</details>

### Installation on x86_64

<details>
<summary><strong>Installation on x86_64</strong></summary>
</br>

Follow [https://nvidia-isaac-ros.github.io/getting_started/compute/index.html](https://nvidia-isaac-ros.github.io/getting_started/compute/index.html)
and [https://nvidia-isaac-ros.github.io/concepts/dev_env/index.html](https://nvidia-isaac-ros.github.io/concepts/dev_env/index.html) to set up
Isaac ROS docker dev environment.

Alternatively, use `scripts/install_dev_env_amd64.sh`, and then run

```bash
newgrp docker
```

outside of the script.

</details>

## Build a ROS 2 Docker Image

1. Choose an environment in the `environments` folder, or [create your own](environments/README.md#creating-your-own-environment) in any folder.

2. Install the `ros2-docker` executable.

```bash
./setup.sh
```

3. Select an environment. For example, for the `jetson` environment:

```bash
ros2-docker use jetson
```

Pass a path to select an environment outside this repository:

```bash
ros2-docker use ~/my_robot/environments/my_robot
```

4. Build the docker images.

```bash
ros2-docker build
```

5. Start the container and open a shell.

```bash
ros2-docker start
```

## Production

By default, file changes (except in the mounted workspaces) and installations in a running Docker container are not persistent. To save the current state of the container's filesystem to an image, do `docker container commit` (https://docs.docker.com/reference/cli/docker/container/commit/).

Then, set `BUILT_IMAGE` in `.ros_docker-config` (in the environment directory) to the image tag. `ros2-docker up` and `ros2-docker start` run that image and never build one. Running `ros2-docker build` replaces the image under that tag.

**NOTE**: Run `ros2-docker up` once before loading a `tmuxp` session whose panes call `ros2-docker start`. Otherwise, the panes try to create the same container at the same time.

## ROS Dependencies

Run the following command in your ROS workspace to generate a list of `apt` packages required.

```bash
rosdep install --from-paths src --ignore-src --reinstall --simulate | grep "apt-get install" | sed 's/.*apt-get install //g'
```

Similarly, run the following for a list of `pip` packages.

```bash
rosdep install --from-paths src --ignore-src --reinstall --simulate | grep "pip3 install -U -I" | sed 's/.*pip3 install -U -I //g'
```

Save the lists as `rosdep-apt.list` and `rosdep-pip.list` in your environment directory. [Dockerfile.install_env](dockerfiles/environments/Dockerfile.install_env) installs both. See [environments/jetson](environments/jetson) for an example.

## Notes

### TODO

- (Good to have) combine Isaac ROS and Husarnet default Fast RTPS scripts to poll topics outside of container while publishing over the internet
- (Good to have) Consider https://github.com/husarnet/ros-docker/tree/main

### Issues

See [ISSUES.md](ISSUES.md).

## License

This project is released under the [MIT License](LICENSE). `build_image_layers.py` is adapted from NVIDIA's [isaac-ros-cli](https://github.com/NVIDIA-ISAAC-ROS/isaac-ros-cli), which is released under the [Apache License 2.0](licenses/isaac-ros-cli-LICENSE.txt).
