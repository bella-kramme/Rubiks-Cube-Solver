# CSC 450 Capstone Project - Solving a Rubik's Cube With Two Hiwonder JetArms

** Edits begin here **

### IMPORTANT NOTE:
#### This repo is copied over from another private for-school repo in which the original work was done. If that repo ever becomes public, I will paste the link here. I worked on this project with two other classmates from August-December of 2025.

This project is currently being used as a basis for research at Missouri State University. If that research ever becomes public, I will link it here.

### Full-length solving video: https://youtu.be/e04R63EDk0U
[![Solver Video](https://img.youtube.com/vi/e04R63EDk0U/0.jpg)](https://www.youtube.com/watch?v=e04R63EDk0U)

In this video, we randomly scrambled a Rubik's cube and placed it in starting position before launching the solver algorithm. While the arms worked in parallel to rotate the cube, the primary arm took images of each cube face and fed them into a solver algorithm which returned a sequence of moves. Then, the arms performed that sequence of moves and ended on a solved cube.

** Edits end here **

### Overview
In this project, we instructed two Hiwonder JetArms to solve a Rubik's Cube together.
The two arms run on ROS2, and all programs in this repository are written using a combination of ROS2 and python and its extended libraries. Some example programs shipped with the arms themselves can be found on the arms' repositories under home/ubuntu/ros2_ws. The programs created for this project can be found under home/ubuntu/ProjectCode on both arms.
Setup: In order to use the project, both arms must be plugged into a power source, and then connected via Ethernet cable to a router or switch. The user then connects via Wi-Fi or Ethernet to that router, and may ssh into either arm from there, or execute one of several programs that automatically ssh's into the arm(s) via the paramiko python library. Detailed instructions are seen below.

### Documentation
- Hiwonder JetArm documentation: https://docs.hiwonder.com/projects/JetArm/en/jetarm-orin-nano/docs/1.Getting_Ready.html 
- OpenCV tutorials: https://www.geeksforgeeks.org/python/opencv-python-tutorial/
- Kociemba documentation: https://pypi.org/project/kociemba/

### Servo IDs guide: 
<img src="images/servos_picture.png" alt="Servo IDs" width="300">
The servos move the arm at different joints. The range of movement is 1-1000 for each servo.

### Important ROS2 topics:
- Movement:
- `/ros_robot_controller/enable_reception` - publish to this topic to enable reception for moving servos; published after running ros2 launch sdk jetarm_sdk.launch.py
- `/ros_robot_controller/bus_servo/set_position` - publish to this topic to set position of certain servo; published after running ros2 launch sdk jetarm_sdk.launch.py
- Camera:
- `/depth_cam/rgb/image_raw` - subscribe to this topic to use color vision functions; published after running ros2 launch example camera_topic_invoke.launch.py
- `/depth_cam/rgb/camera_info` - subscribe to this toipc to receive camera information; published after running ros2 launch example camera_topic_invoke.launch.py

### Usage

#### How to connect to arm using the terminal on linux/Mac or MobaXTerm on Windows:
1. Make sure both arms are plugged in to a power source (with both plugs), turned on, and connected via Ethernet cable to the router.
2. Connect to router wi-fi network.
- Option 1: Direct connection to arms - this must be done to turn on arm ROS2 topics necessary for movement/camera functions
3. `ssh ubuntu@192.168.254.67` (for arm 1), `ssh ubuntu@192.168.254.64` (for arm 2).
- Option 2: Using files on this GitHub repo under home/ProjectCode/ParamikoFiles to run programs via ssh connection created by paramiko library
3. You must install paramiko on your local machine using `pip install paramiko`, then you can run any program via `python3 [program_name]`.

#### How to use any program:
1. Check if vendor apps are running: `systemctl is-active start_app_node.service`
2. If active, disable: `sudo systemctl disable start_app_node.service`
3. (If program moves arm) Keep this running on a separate tab: `ros2 launch sdk jetarm_sdk.launch.py`
4. (If program uses camera topics) Keep this running on a separate tab: `ros2 launch example camera_topic_invoke.launch.py`
- Note: once the above steps are complete, you may execute any program on the arm directly or off the arm using paramiko to create an ssh connection.
5. `python3 [name of program]`

### The main solution:
1. First, do `pip install paramiko` in your terminal to install the paramiko python library on your local machine.
2. Download `paramiko_images.py` and `arm_movement_instructions.py` from `home/ParamikoFiles/` to the same directory on your local machine.
3. Make sure all arm setup is complete (see above: "how to connect to arm using the terminal on linux/Mac or MobaXTerm on Windows" and "How to use any program")
4. Execute `python3 paramiko_images.py` in the terminal, which does:
- Calls programs to run on the arm which first take pictures of all 6 sides of the cube in a sequence
- Then calls the color classifier on all images, which converts all pictures to 3x3 color arrays
- Then these arrays of colors are converted into one string containing all the colors of the cube as a kociemba string, and then the kociemba solver algorithm is called on this. The solver sequence is output as a string
- Calls `arm_movement_instructions.py` with the solver string as command line arguments, which calls moves e.g. U, D2, L', etc. sequentially, solving the cube.

##### Example programs that move the arm:
1. `home/ProjectCode/pickUpCubeStarter.py` - hardcoded, picks up cube from fixed location
3. `home/test_programs/jetarm_move.py` - allows for calling the arm to move a certain servo to a certain position, from 1-1000
- usage: `python3 jetarm_move.py [servo_id] [position from 1-1000]`

##### Example programs that access the camera:
1. `home/ProjectCode/openCamera.py` - opens camera; press q or Ctrl+c to quit
2. `home/ProjectCode/open_camera_save_img.py` - opens camera and allows for saving images by pressing s; press q or Ctrl+c to quit
3. `home/ProjectCode/capture_color.py` - saves image immediately after opening; uses camera topics /depth_cam/rgb/image_raw and /depth_cam/rgb/camera_info
- NOTE: this program has three outputs (a .jpg image file, a [#]_color.npy file, and a [#]_K.npy file). The .npy files record the colors of the cube in the image.
4. `home/ProjectCode/new_images/save_many_images.py` - saves as many images as user wants each time a key is pressed 3x to rgb_out directory, until user presses Ctrl+c to quit

##### Other example programs:
1. `home/ProjectCode/img_analyzer.py` - component of pickUpCubeStarter2.py and pickUpCubeStarter3.py, contains functions that crop cube and convert to array of colors.
3. `home/ProjectCode/rgb_out/load_npy.py` - loads and prints out the .npy file given in command line arguments
4. `home/ProjectCode/rgb_out/make_gray.py` - makes an image gray, given in command line arguments

### Troubleshooting
1. If the camera isn't taking pictures (no camera node found), or the program is sending movements but no physical movement is made, try:
- Make sure the arm is turned on
- Run: `ros2 topic info [topic_name]` (e.g. `/ros_robot_controller/bus_servo/set_position` for movement, or `/depth_cam/rgb/image_raw` for camera). If the topic shows 0 publishers, then it shouldn't run correctly. Make sure the corresponding ros2 launch file is running in a separate tab (e.g. `jetarm_sdk.launch.py` for `/ros_robot_controller/bus_servo/set_position`).
- Close out of all connected terminals, then turn arm off, wait 5 seconds, and turn arm back on again. Make sure to re-launch the corresponding launch files again. You may need to do this multiple times.

### About the solver algorithm
- This project uses the Kociemba python library to solve the cube. You may place the cube in any orientation and the solver algorithm will still work the same.
- Orientations and mappings: U:White, R:Red, F:Green D:Yellow, L:Orange, B:Blue
- Kociemba solved order: `UUUUUUUUURRRRRRRRRFFFFFFFFFDDDDDDDDDLLLLLLLLLBBBBBBBBB`
<img src="images/kociemba_states_layout.jpeg" alt="Kociemba States Layout" width="300">
