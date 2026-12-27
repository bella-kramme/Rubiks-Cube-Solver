#!/usr/bin/env python3
"""

"""

import os
import time
import json
import cv2
import pathlib
import rclpy
import numpy as np
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from rcl_interfaces.msg import Parameter, ParameterType
from rcl_interfaces.srv import SetParameters
from sensor_msgs.msg import Image, CameraInfo
from std_msgs.msg import Bool
from ros_robot_controller_msgs.msg import ServosPosition, ServoPosition
from cv_bridge import CvBridge
from datetime import datetime

# -------------------------------------------------------------------
# --- Config / Tunables
# -------------------------------------------------------------------

# --- Tunables ---
ROS_DOMAIN = os.environ.get("ROS_DOMAIN_ID", "5")
SET_POS = "/ros_robot_controller/bus_servo/set_position"
ENABLE  = "/ros_robot_controller/enable_reception"
COLOR_TOPIC = "/depth_cam/rgb/image_raw"
INFO_TOPIC  = "/depth_cam/rgb/camera_info"

OUTDIR         = pathlib.Path("./rgb_out2").expanduser()
SAVE_DIR       = './images'
# INTERVAL_S     = 0.0          # delay between saves (seconds)
MAX_RUNTIME_S  = 15.0         # hard timeout to avoid hanging
REQUIRE_INFO   = False        # if True, wait for CameraInfo before saving




RELIABLE_QOS = QoSProfile(
    depth=20,
    reliability=ReliabilityPolicy.RELIABLE,
    history=HistoryPolicy.KEEP_LAST,
)

# --- Set Arm Positions
POSES = {

    "start":            [(1, 500),(2, 650),(3, 150),(4, 200),(5, 500), (10, 0)],
    "arm_img":          [(1, 500), (2, 480), (3, 200), (4, 100)],
    "out_of_way":       [(1, 500), (2, 505), (3, 280), (4, 10)],
    "bottom_img":       [(2, 685), (3, 70), (4, 360)],
}


# -------------------------------------------------------------------
# --- Mover Node
# -------------------------------------------------------------------
class Mover(Node):
    def __init__(self):
        super().__init__("jetarm_pickup")
        self.pub_en  = self.create_publisher(Bool, ENABLE, qos_profile=RELIABLE_QOS)
        self.pub_set = self.create_publisher(ServosPosition, SET_POS, qos_profile=RELIABLE_QOS)

    def wait_for_subscriber(self, topic: str, timeout_s: float = 5.0):
        t0 = time.time()
        while time.time() - t0 < timeout_s:
            if self.count_subscribers(topic) > 0:
                return True
            rclpy.spin_once(self, timeout_sec=0.05)
        return False

    def enable_reception(self, repeats: int = 5):
        msg = Bool(); msg.data = True
        for _ in range(repeats):
            self.pub_en.publish(msg)
            rclpy.spin_once(self, timeout_sec=0.05)
            time.sleep(0.05)

    def send_positions(self, duration_s: float, pairs, retries: int = 2, stagger_ms: int = 15):
        norm = []
        for sid, p in pairs:
            sid = int(sid); p = max(0, min(1000, int(p)))
            norm.append((sid, p))

        def publish_once():
            for sid, p in norm:
                msg = ServosPosition()
                msg.duration = float(duration_s)
                msg.position = [ServoPosition(id=sid, position=p)]
                self.pub_set.publish(msg)
                rclpy.spin_once(self, timeout_sec=0.0)
                time.sleep(stagger_ms / 1000.0)

        for attempt in range(retries + 1):
            publish_once()
            time.sleep(0.04)

        time.sleep(max(0.3, duration_s + 0.2))
    
# --- Camera Saver Node ---
class ColorSaver(Node):
    def __init__(self):
        super().__init__("color_saver")
        self.bridge = CvBridge() # converts between ROS2 and OpenCV images
        self.K = None # ???
        self.saved = 0
        self.done = False
        self.t0 = time.time()

        OUTDIR.mkdir(parents=True, exist_ok=True)
        self.create_subscription(CameraInfo, INFO_TOPIC,  self._cb_info,  10)
        self.create_subscription(Image,      COLOR_TOPIC, self._cb_color, 10)

        self.get_logger().info(
            f"Initializing new camera node."    
        )
    
    def _cb_info(self, msg: CameraInfo):
        self.K = np.array(msg.k, dtype=np.float64).reshape(3, 3)

    def rotate_image(self, image, degrees):
        # Get dimensions
        h, w = image.shape[:2]
        center = (w // 2, h // 2)

        # Rotation matrix
        M = cv2.getRotationMatrix2D(center, degrees, 1.0)
       
        # Perform the rotation
        rotated = cv2.warpAffine(image, M, (w, h), flags = cv2.INTER_LINEAR)
        return rotated

    def _cb_color(self, msg: Image):
        if self.done:
            return
        if REQUIRE_INFO and self.K is None:
            return

        try:
            rgb = self.bridge.imgmsg_to_cv2(msg, desired_encoding="rgb8")
        except Exception:
            rgb = self.bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")

        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR) if rgb.ndim == 3 else rgb

        # Write PNG (OpenCV expects BGR)
        if rgb.ndim == 3 and rgb.shape[2] == 3:
            bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        else:
            bgr = rgb

        if img_idx == 1:
            bgr = self.rotate_image(bgr, degrees = 89)
            x_start, y_start = 170, 70
            x_end, y_end     = 390, 290
            # Crop the image
            bgr = bgr[y_start:y_end, x_start:x_end]
        if img_idx in (2, 3, 4, 5): 
            #bgr = self.rotate_image(bgr, degrees = -3)
            x_start, y_start = 100, 57
            x_end, y_end     = 590, 460
            # Crop the image
            bgr = bgr[y_start:y_end, x_start:x_end]
        if img_idx == 6:
            bgr = self.rotate_image(bgr, degrees = 180)
            x_start, y_start = 140, 55
            x_end, y_end     = 430, 310
            # Crop the image
            bgr = bgr[y_start:y_end, x_start:x_end]

        png_p = OUTDIR / f"{img_idx}.png"
        cv2.imwrite(str(png_p), bgr)
        self.saved += 1
        self.get_logger().info(f"Saved {png_p}")
        self.done = True
        
    def timed_out(self) -> bool:
        return (time.time() - self.t0) >= MAX_RUNTIME_S


# -- Take Images ---
def spin_camera(duration_s: float = 2.0):
    
    node = ColorSaver()
    t0 = time.time()
    try:
        while rclpy.ok() and (time.time() - t0 < duration_s):
            rclpy.spin_once(node, timeout_sec=0.1)
            if node.saved > 0:
                node.get_logger().info(f"Captured {node.saved} frame(s).")
                break
        else:
            node.get_logger().warn("No image received before timeout.")
    finally:
        node.destroy_node()
        print("Destroyed camera node.")
    
    pass
    

# -- Function that does all the movements and signals images to be taken  ---
def take_images(node: Mover):
    global img_idx 
    img_idx = 1
    node.get_logger().info("Moving arm to start position")
    node.send_positions(.75, POSES["start"])
    node.send_positions(.75, POSES["arm_img"])
    print("taking top img 1")
    spin_camera()
    node.send_positions(.65, POSES["out_of_way"])
    img_idx +=1
    time.sleep(7.5)
    print("taking back img 2")
    spin_camera()
    time.sleep(14.5)
    img_idx +=1
    print("taking left img 3")
    spin_camera()
    img_idx +=1
    time.sleep(17.5)
    print("taking front img 4")
    spin_camera()
    time.sleep(16.5)
    img_idx +=1
    print("taking right img 5")
    spin_camera()
    time.sleep(2)
    img_idx +=1
    print("taking bottom img 6")
    node.send_positions(.75, POSES["bottom_img"])
    time.sleep(4)
    spin_camera()
    time.sleep(2.5)
    
    node.send_positions(.5, POSES["start"])

    return

    

# -------------------------------------------------------------------
# --- Main
# -------------------------------------------------------------------
def main():
    os.environ.setdefault("ROS_DOMAIN_ID", ROS_DOMAIN)
    rclpy.init()
    mover = Mover()
    mover.enable_reception(repeats=2)
    try:
        take_images(mover)
        #rclpy.spin(node)
    finally:
        mover.destroy_node()
        rclpy.shutdown()

if __name__ == "__main__":
    main()
