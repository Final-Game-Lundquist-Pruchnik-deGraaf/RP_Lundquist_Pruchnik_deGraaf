This project takes our game from the previous activity, and splits it into independent ROS 1 nodes communicating over topics, services, and parameters, then bridges the game data into ROS 2 using `ros1_bridge` and records it with `rosbag2`.


Project Structure:

```text
RP_Lundquist_Pruchnik_deGraaf/
├── catkin_ws/                        # ROS 1 workspace (Noetic)
│   └── src/
│       ├── robot_info/               # ROS 1 game nodes & launcher
│       │   ├── launch/
│       │   │   └── robot_info.launch
│       │   ├── scripts/
│       │   │   ├── info_user_node.py
│       │   │   ├── game_node.py
│       │   │   ├── control_node.py
│       │   │   └── result_game_node.py
│       │   ├── CMakeLists.txt
│       │   └── package.xml
│       └── robotinfo_msgs/           # ROS 1 custom messages & services
│           ├── msg/
│           │   └── GameUserMsg.msg
│           ├── srv/
│           │   ├── GetUserScore.srv
│           │   └── SetGameDifficulty.srv
│           ├── CMakeLists.txt
│           └── package.xml
└── ros2_ws/                          # ROS 2 workspace (Foxy)
    └── src/
        ├── robot_info2/              # ROS 2 listener node & recorded bag
        │   ├── bag_files/
        │   │   └── robot_info2.bag/
        │   ├── robot_info2/
        │   │   └── robot_info2_node.py
        │   ├── package.xml
        │   ├── setup.py
        │   └── setup.cfg
        └── robot_info_msgs/          # Extra: ROS 2 custom msgs/srvs + bridge rules
            ├── msg/GameUserMsg.msg
            ├── srv/GetUserScore.srv
            ├── srv/SetGameDifficulty.srv
            ├── mapping_rules.yaml
            ├── CMakeLists.txt
            └── package.xml
```

How the nodes communicate:

Nodes:
- `info_user_node` (ROS 1, `robot_info`): Asks the player in the terminal for their full name, username, and age, validates the input, and publishes it to `/user_information`, it can also optionally call `/difficulty` during phase 1.
- `game_node` (ROS 1, `robot_info`): Runs the Pygame window across three phases:
  1. `phase1` (Welcome): Waits for `/user_information`, greets the player by name, and allows changing game difficulty.
  2. `phase2` (Game): Moves and fires the ship using commands from `/keyboard_control` (`UP`, `DOWN`, `LEFT`, `RIGHT`, `SHOT`)
  3. `phase3` (Final): Calculates the final score and publishes it to `/result_information`.
  It also hosts the `/difficulty` and `/user_score` services and manages the three ROS parameters.
- `control_node` (ROS 1, `robot_info`): Reads keyboard input (`W/A/S/D` or arrow keys to move, `Space` to shoot, `Enter` to start/restart) and publishes uppercase strings onto  `/keyboard_control`.
- `result_game_node` (ROS 1, `robot_info`): Listens to `/user_information` and `/result_information`. When the game ends, it prints the player's username and final score, then calls `/user_score` to print the percentage score.
- `info_ros2_node` (`robot_info2_node.py`, ROS 2, `robot_info2`)**: Listens on ROS 2 to `/keyboard_control` (as well as `/user_information` and `/result_information` when using the source-built bridge) and logs everything it receives.

Topics, Services, and Parameters

| Type | Name | Message / Service Type | Direction |
|---|---|---|---|
| Topic | `/user_information` | `robotinfo_msgs/GameUserMsg` (`string name`, `string username`, `int64 age`) | `info_user_node` -> `game_node`, `result_game_node`, `info_ros2_node` |
| Topic | `/keyboard_control` | `std_msgs/String` (`UP`, `DOWN`, `LEFT`, `RIGHT`, `SHOT`, `START`) | `control_node` -> `game_node`, `info_ros2_node` |
| Topic | `/result_information` | `std_msgs/Int64` | `game_node` -> `result_game_node`, `info_ros2_node` |
| Service | `/difficulty` | `robotinfo_msgs/SetGameDifficulty` (`string change_difficulty` -> `bool success`) | Client / terminal -> `game_node` (`"easy"`, `"medium"`, `"hard"`; only works in `phase1`) |
| Service | `/user_score` | `robotinfo_msgs/GetUserScore` (`string username` -> `int64 score`) | `result_game_node` -> `game_node` (returns score percentage 0-100) |
| Parameter | `/game_node/user_name` | `string` | Stores the player's name in `game_node` |
| Parameter | `/game_node/change_player_color` | `int64` (`1` = Red, `2` = Purple, `3` = Blue) | Changes the player ship color live in `game_node` |
| Parameter | `/game_node/screen_param` | `string` (`phase1`, `phase2`, `phase3`) | Tracks the current game phase in `game_node` |

---

## Dependencies & Setup

Developed and tested on **Ubuntu 20.04** with **ROS 1 Noetic** and **ROS 2 Foxy**.

```bash
# Python & terminal tools for ROS 1
sudo apt update
sudo apt install -y xterm python3-pip
pip3 install pygame

# ROS 2 Foxy packages (bridge, bag recording, build tools)
sudo apt install -y ros-foxy-ros1-bridge ros-foxy-rosbag2 python3-colcon-common-extensions
```

Make sure the ROS 1 Python scripts are executable:

```bash
chmod +x catkin_ws/src/robot_info/scripts/*.py
```

---

## Building the Workspaces

### 1. Build ROS 1 (`catkin_ws`)
Open a terminal and source ROS 1 Noetic:

```bash
source /opt/ros/noetic/setup.bash
cd catkin_ws
catkin_make
source devel/setup.bash
```

### 2. Build ROS 2 (`ros2_ws`)
Open a fresh terminal (without ROS 1 sourced) and source ROS 2 Foxy:

```bash
source /opt/ros/foxy/setup.bash
cd ros2_ws
colcon build
source install/setup.bash
```

You can also run the ROS 2 linter tests on `robot_info2`:

```bash
colcon test --packages-select robot_info2 --event-handlers console_direct+
```

---

## Running the Game (ROS 1)

### Using the Launcher (starts everything in one command)
```bash
source /opt/ros/noetic/setup.bash
source catkin_ws/devel/setup.bash
roslaunch robot_info robot_info.launch
```

`info_user_node` and `control_node` open in their own `xterm` windows so they can read keyboard input cleanly. You can also override starting parameters from the command line, for example:

```bash
roslaunch robot_info robot_info.launch change_player_color:=1
```

### Running Each Node Manually
If you prefer separate terminals, run `roscore` first, then in four ROS 1-sourced terminals run:

```bash
rosrun robot_info game_node.py
rosrun robot_info result_game_node.py
rosrun robot_info info_user_node.py
rosrun robot_info control_node.py
```

### Testing Parameters & Services (in a ROS 1 terminal)
```bash
# Read the parameters created by game_node
rosparam get /game_node/user_name
rosparam get /game_node/screen_param
rosparam get /game_node/change_player_color

# Change ship color live (1 = Red, 2 = Purple, 3 = Blue)
rosparam set /game_node/change_player_color 1

# Change difficulty (returns success: True in phase1, False in phase2/phase3)
rosservice call /difficulty "change_difficulty: 'hard'"

# Query the percentage score for a username
rosservice call /user_score "username: 'your_username'"
```

---

## Running the ROS 2 Bridge & Recording `robot_info2.bag`

Keep ROS 1 and ROS 2 terminals separate except for the bridge terminal itself.

### 1. Start the Bridge
For standard topics (`/keyboard_control`) using the binary install:

```bash
source /opt/ros/noetic/setup.bash
source /opt/ros/foxy/setup.bash
ros2 run ros1_bridge dynamic_bridge
```

### 2. Start the ROS 2 Listener Node
In a ROS 2-only terminal:

```bash
source /opt/ros/foxy/setup.bash
source ros2_ws/install/setup.bash
ros2 run robot_info2 robot_info2_node
```

### 3. Record and Inspect the ROS 2 Bag
In another ROS 2-only terminal:

```bash
source /opt/ros/foxy/setup.bash
cd ros2_ws/src/robot_info2/bag_files
ros2 bag record -o robot_info2.bag /keyboard_control
```

Press `Ctrl+C` when finished playing. You can inspect or replay the bag with:

```bash
ros2 bag info robot_info2.bag
ros2 bag play robot_info2.bag
```

---

## Extra: Bridging Custom Messages and Services from Source

To bridge `GameUserMsg`, `GetUserScore`, and `SetGameDifficulty` (not supported by the binary `ros1_bridge`), we created the ROS 2 interface package `robot_info_msgs` with `mapping_rules.yaml` to pair ROS 1 `robotinfo_msgs` with ROS 2 `robot_info_msgs`.

To build and run `ros1_bridge` from source in a separate workspace (`~/bridge_ws`):

```bash
mkdir -p ~/bridge_ws/src
cd ~/bridge_ws/src
git clone -b foxy https://github.com/ros2/ros1_bridge.git

source /opt/ros/noetic/setup.bash
source /path/to/RP_Lundquist_Pruchnik_deGraaf/catkin_ws/devel/setup.bash
source /opt/ros/foxy/setup.bash
source /path/to/RP_Lundquist_Pruchnik_deGraaf/ros2_ws/install/setup.bash

cd ~/bridge_ws
MAKEFLAGS="-j2" colcon build --symlink-install --packages-select ros1_bridge --cmake-force-configure
source install/setup.bash
```

Run the source-built bridge:

```bash
ros2 run ros1_bridge dynamic_bridge --bridge-all-topics
```

With the source-built bridge running, `robot_info2_node` receives `/user_information` (`GameUserMsg`) and `/result_information` (`Int64`) in addition to `/keyboard_control`, and the ROS 1 services can be called directly from ROS 2:

```bash
ros2 service call /difficulty robot_info_msgs/srv/SetGameDifficulty "{change_difficulty: 'hard'}"
ros2 service call /user_score robot_info_msgs/srv/GetUserScore "{username: 'your_username'}"
```
