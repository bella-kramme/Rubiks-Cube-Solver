
import os, pathlib
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

RELIABLE_QOS = QoSProfile(
    depth=20,
    reliability=ReliabilityPolicy.RELIABLE,
    history=HistoryPolicy.KEEP_LAST,
)

POSES = {
    "gripper_open":  [(10, 0)],
    "gripper_loose": [(10, 250)],
    "gripper_close": [(10, 290)],
    "arm_up":        [(1, 500), (2, 440), (3, 250), (4, 500)],
    "lift_cube":     [(2,440),(3,250),(4,200)],
    "arm_down":      [(1, 500), (2, 400), (3, 165), (4, 200)],
    "arm_img":       [(1, 500), (2, 500), (3, 150), (4, 100)],
    "twist_left":    [(5, 1000)],
    "twist_right":   [(5, 100)],
    "gripper_straight": [(5, 500)],
    "armTest":        [(1, 500), (2, 200), (3, 500), (4, 500)]
}

ROS_DOMAIN = os.environ.get("ROS_DOMAIN_ID", "5")
SET_POS = "/ros_robot_controller/bus_servo/set_position"
ENABLE  = "/ros_robot_controller/enable_reception"
COLOR_TOPIC = "/depth_cam/rgb/image_raw"
INFO_TOPIC  = "/depth_cam/rgb/camera_info"

OUTDIR         = pathlib.Path("./rgb_out2").expanduser()
SAVE_DIR       = './images'
