import paramiko

# Arm IPs and username & pasword
host_1 = "192.168.254.67"
host_2 = "192.168.254.64"
username = "ubuntu"
password = "ubuntu"

# Necessary for executing programs on arm that require ROS2 environment configured (i.e. necessary for executing MOVE_EXEC)
SOURCE_BASH = 'bash -lc "source /opt/ros/humble/setup.bash && source ~/ros2_ws/install/setup.bash &&'

# Movement execution program of choice
MOVE_EXEC = 'python3 ~/ProjectCode/jetarm_move.py'

# ------------------------------------------------------------
# EXECUTE COMMAND HELPER
# ------------------------------------------------------------
def exec(command, client):
    _stdin, _stdout, _stderr = client.exec_command(command)
    print(_stdout.read().decode())
    print(_stderr.read().decode())

# ------------------------------------------------------------
# POSE DEFINITIONS 
# ------------------------------------------------------------
POSES = {
    # --- Movements that are the same for both arms ---
    "gripper_open":                     "10:0",
    "gripper_straight":                 "5:500",
    "gripper_close":                    "10:290",
    "rotate_clockwise":                 "5:890", # rotates wrist clockwise
    "rotate_counterclockwise":          "5:110", # rotates wrist counterclockwise
    "arm_neutral":                      "1:500 2:850 3:60 4:280 5:500", # gets arm out of the way
    
    # --- Arm 1-specific movements ---
    # For D   
    "arm1_up_holding_cube":             "1:500 2:610 3:100 4:480", # arm 1 gripping center middle cube in position
    "arm1_down_closed":                 "1:500 10:290 2:340 3:275 4:168", # arm 1 puts cube down without releasing gripper; mean to complement arm1_move_to_center_middle_mat
    "arm1_move_to_center_middle_mat":   "1:500 10:0 2:333 3:260 4:185", # arm 1 hovers over center cube on mat's middle square starting with open gripper 
    "arm1_grab_top_2":                  "1:500 2:300 3:320 4:138", # For rotated hand  
    # For U
    "arm1_cube_up":                     "1:500 2:500 3:370 4:90",  
    "arm1_grab_top":                    "1:500 2:340 3:275 4:175",
    "arm1_grab_top_3":                  "1:500 2:320 3:314 4:130", # For grabbing just the top and rotated hand
    # For R
    "arm1_side_hold":                   "1:500 2:470 3:330 4:50", 
    # For F
    "arm1_side_grab":                   "2:545 3:35 4:555",    
      
    # --- Arm 2-specific movements ---
    # For D
    # For U   
    "arm2_grab_bottom":                 "1:505 2:540 3:200 4:290",
    "arm2_up_holding_cube":             "1:500 2:650 3:60 4:456 10:0", # arm 2 gripping center middle cube in position
    # For R
    "arm2_side_hold":                   "2:545 3:35 4:518",
    # For F
    "arm2_grab_top":                    "1:500 2:370 3:200 4:210",
    "arm2_adjust":                      "3:55 4:505"
}

# ------------------------------------------------------------
#  Movement Functions
# ------------------------------------------------------------
def U(variation):

    if variation == "U":    
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_grab_top"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_cube_up"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm2_grab_bottom"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_grab_top"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]}&& \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)

    elif variation == "U'":
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_grab_top"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_cube_up"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm2_grab_bottom"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_grab_top"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)

    else:
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_3"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_cube_up"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm2_grab_bottom"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_grab_top"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)

def D(variation):

    if variation == "D":
        # Arm 1 grabs cube from mat and lifts it in the air
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_move_to_center_middle_mat"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_up_holding_cube"]} \
            "', arm1)
        # Arm 2 moves to cube in air and rotates it counterclockwise, then moves back to neutral position  
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm2_up_holding_cube"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm2)
        # Arm 1 sets cube down and moves back to neutral position
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_down_closed"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm1)
            
    elif variation == "D'":
        # Arm 1 grabs cube from mat and lifts it in the air
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_move_to_center_middle_mat"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_up_holding_cube"]} \
            "', arm1)
        # Arm 2 moves to cube in air and rotates it clockwise, then moves back to neutral position   
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm2_up_holding_cube"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm2)
        # Arm 1 sets cube down and moves back to neutral position
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_down_closed"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm1)

    else:
        # Arm 1 grabs cube from mat and lifts it in the air
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_move_to_center_middle_mat"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_up_holding_cube"]} \
            "', arm1)
        # Arm 2 moves to cube in air and rotates it clockwise, then moves back to neutral position   
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["arm2_up_holding_cube"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm2)
        # Arm 1 sets cube down and moves back to neutral position
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_down_closed"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm1)

def F(variation):

    if variation == "F":
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm2_grab_top"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_side_hold"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm1_side_grab"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm2_grab_top"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm2)

    elif variation == "F'":
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm2_grab_top"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_side_hold"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm1_side_grab"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm2_grab_top"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm2)

    else:
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm2_grab_top"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_side_hold"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_side_grab"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm2_grab_top"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm2)
    
def B(variation):

    if variation == "B":
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_side_hold"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm2_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm1)

    elif variation == "B'":
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_side_hold"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm2_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm1)
    
    else:
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_side_hold"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["arm2_side_hold"]} && \
            {MOVE_EXEC} {POSES["arm2_adjust"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm1)
    
def L(variation):
    
    if variation == "L":
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm2_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)

    elif variation == "L'":
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm2_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)

    else:
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)        
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["arm2_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)
            
def R(variation):
    
    if variation == "R":
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)        
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm2_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)

    elif variation == "R'":
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm2_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_straight"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} \
            "', arm1)
            
    else:
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["arm1_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["arm2_side_hold"]} && \
            {MOVE_EXEC} {POSES["gripper_close"]} && \
            {MOVE_EXEC} {POSES["rotate_counterclockwise"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm2)
        exec(f'{SOURCE_BASH} \
            {MOVE_EXEC} {POSES["rotate_clockwise"]} && \
            {MOVE_EXEC} {POSES["arm1_grab_top_2"]} && \
            {MOVE_EXEC} {POSES["gripper_open"]} && \
            {MOVE_EXEC} {POSES["arm_neutral"]} && \
            {MOVE_EXEC} {POSES["gripper_straight"]} \
            "', arm1)
    

# ------------------------------------------------------------
# SSH CLIENT INITIALIZATION 
# ------------------------------------------------------------
arm1 = paramiko.client.SSHClient()
arm1.set_missing_host_key_policy(paramiko.AutoAddPolicy())
arm1.connect(host_1, username=username, password=password)

arm2 = paramiko.client.SSHClient()
arm2.set_missing_host_key_policy(paramiko.AutoAddPolicy())
arm2.connect(host_2, username=username, password=password)


# ------------------------------------------------------------
# MOVE FUNCTION MAPPING
# ------------------------------------------------------------
MOVE_FUNCTIONS = {
    "U": U,
    "D": D,
    "F": F,
    "B": B,
    "L": L,
    "R": R
}

# ------------------------------------------------------------
# MOVE PARSING HELPER
# ------------------------------------------------------------
def parse_move_token(token: str):
    """
        Parse a single move like:
        'U', 'U'', 'U2', 'R', 'D'', 'F2'
        
        Returns (face, modifier):
        face = 'U', 'D', 'L', 'R', 'F', 'B'
        modifier = "", "'", or "2"
    """
    if len(token) == 1:
        return token, ""       # Example: U
    elif len(token) == 2 and token[1] in ["'", "2"]:
        return token[0], token[1]  # Example: U', U2
    else:
        raise ValueError(f"Invalid move token: {token}")

# ------------------------------------------------------------
# MOVE EXECUTION HELPER
# ------------------------------------------------------------
def execute_move(face: str, modifier: str):
    """
    Call the correct function for the move.
    Handles:
        - Normal turns:   U
        - Prime turns:    U'
        - Double turns:   U2
    """

    if face not in MOVE_FUNCTIONS:
        raise ValueError(f"Unknown face: {face}")

    fn = MOVE_FUNCTIONS[face]

    if modifier == "":
        fn(face)             # U  → variation "U"
    elif modifier == "'":
        fn(face + "'")       # U' → variation "U'"
    elif modifier == "2":
        fn(face + "2")  # Pass "R2", "U2", etc. so the function can handle it
    else:
        raise ValueError(f"Unknown modifier: {modifier}")


# ------------------------------------------------------------
# MAIN ENTRYPOINT — takes whole solution string
# ------------------------------------------------------------
def execute_solution_string(solution: str):
    """
    Example input:
        'U R2 F' L D B' U2'

    Splits string, parses each token,
    and calls execute_move() for each.
    """

    # Clean and split on spaces
    tokens = solution.strip().split()

    print(f"Executing {len(tokens)} moves: {tokens}")

    for tok in tokens:
        face, modifier = parse_move_token(tok)
        print(f"Move: {face}{modifier}")
        execute_move(face, modifier)

    print("Finished executing solution.")


# ------------------------------------------------------------
# Script entrypoint
# ------------------------------------------------------------
def main():
    """
    Reads a solution string from user input.
    Example:
        python3 arm_movement_instructions.py "U R2 F' L'"
    """
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 arm_movement_instructions.py \"U R2 F' D B2\"")
        sys.exit(1)

    solution_str = sys.argv[1]
    execute_solution_string(solution_str)


if __name__ == "__main__":
    main()
