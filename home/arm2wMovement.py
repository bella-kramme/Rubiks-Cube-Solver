#!/usr/bin/env python3
"""
Arm 2 — Vision centering + multi-variation dataset capture with metadata + live debug UI.

Behavior:
- Waits for /arm1/ready_for_image
- Tracks & centers the Rubik’s cube using the RGB camera topic
- Optionally adjusts camera exposure/WB (best-effort via OpenCV)
- Captures N lighting/exposure variations per face
- Saves images + JSON metadata to ./arm2_images/session_<timestamp>/
- Displays a live OpenCV debug window with bounding boxes & centroids
- Publishes /arm2/image_done when each face’s captures finish
"""

import os
import time
import json
import cv2
import pathlib
import rclpy
import numpy as np
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo
from std_msgs.msg import Bool, String
from ros_robot_controller_msgs.msg import ServosPosition, ServoPosition
from cv_bridge import CvBridge
from datetime import datetime
from shared_color_capture import SharedColorSaver

# -------------------------------------------------------------------
# --- Config / Tunables
# -------------------------------------------------------------------
SHOW_DEBUG_UI = True        # show OpenCV window with overlays
DEBUG_VERBOSE = True        # detailed logs to console

OUTBASE = pathlib.Path("./arm2_images").expanduser()
OUTBASE.mkdir(parents=True, exist_ok=True)
SESSION_TS = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
OUTDIR = OUTBASE / f"session_{SESSION_TS}"
OUTDIR.mkdir(parents=True, exist_ok=True)


COLOR_TOPIC = "/depth_cam/rgb/image_raw"
INFO_TOPIC  = "/depth_cam/rgb/camera_info"
SET_POS = "/ros_robot_controller/bus_servo/set_position"
ENABLE  = "/ros_robot_controller/enable_reception"
ROS_DOMAIN = os.environ.get("ROS_DOMAIN_ID", "5")

TRACK_TIMEOUT = 6.0

SERVO_PAN_ID = 1
SERVO_TILT_ID = 2
INITIAL_PAN = 500
INITIAL_TILT = 500

COLOR_RANGES = {
    "red":   [(0, 120, 70), (10, 255, 255)],
    "blue":  [(90, 80, 70), (130, 255, 255)],
    "green": [(40, 40, 70), (85, 255, 255)],
    "yellow":[(20, 80, 100), (40, 255, 255)],
    "orange":[(5,  80, 100), (20, 255, 255)],
    "white": [(0, 0, 120),   (180, 60, 255)]
}

POSES = {
    "gripper_open":     [(10, 0)],
    "gripper_close":    [(10, 290)],
    "gripper_straight": [(5, 500)],
    "start":            [(1, 500),(2, 600),(3, 150),(4, 200),(5, 500), (10, 0)],
    "arm_up":           [(1, 500), (2, 600), (3, 150), (4, 200)],
    "arm_down":         [(1, 500), (2, 400), (3, 165), (4, 200)],
    "arm_img":          [(1, 500), (2, 500), (3, 150), (4, 100)],
    "twist_right":      [(5, 125)],
    "bottom_img":       [(2,500),(3,150),(4,500),(5,500)]
}


FACE_ORDER = ["B", "D", "L", "F", "R"]



# -------------------------------------------------------------------
# --- Mover Node
# -------------------------------------------------------------------
class Mover(Node):
    def __init__(self):
        super().__init__("arm2_mover")
        self.pub_en  = self.create_publisher(Bool, ENABLE, 10)
        self.pub_pos = self.create_publisher(ServosPosition, SET_POS, 10)


    def enable_reception(self, repeats=1):
        msg = Bool(); msg.data = True
        for _ in range(repeats):
            self.pub_en.publish(msg)
            rclpy.spin_once(self, timeout_sec=0.02)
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
                self.pub_pos.publish(msg)  # ← fixed here
                rclpy.spin_once(self, timeout_sec=0.0)
                time.sleep(stagger_ms / 1000.0)

        for attempt in range(retries + 1):
            publish_once()
            time.sleep(0.04)

        time.sleep(max(0.3, duration_s + 0.2))


# -------------------------------------------------------------------
# --- Arm2Capture Node
# -------------------------------------------------------------------
class ColorSaver(Node):
    def __init__(self, mover):
        super().__init__("color_arm2")
        self.saver = None
        self.mover = mover
        self.enable_sub = self.create_subscription(Bool, "arm2/camera_enable", self.on_enable, 10)
        self.password_pub = self.create_publisher(String, "arm2/start_password", 10)
        self.signal_sub = self.create_subscription(Bool, "arm1readyforimage", self.on_ready_signal, 10)
        self.done_pub = self.create_publisher(Bool, "arm2imagedone", 10)
        self.camera_enabled = False
        self.ready_to_capture = False
        self.face_index = 0

    def on_enable(self, msg: Bool):
        if msg.data and not self.camera_enabled:
            self.get_logger().info("Camera enable received — starting SharedColorSaver")
            self.saver = SharedColorSaver(self, COLOR_TOPIC, INFO_TOPIC, OUTDIR)
            self.camera_enabled = True

            # Generate a random password and send it to Arm 1 to confirm ready
            password = str(random.randint(1000, 9999))
            self.password_pub.publish(String(data=password))
            self.get_logger().info(f"Sent password '{password}' to Arm 1 — waiting for ready signal")
        elif not msg.data and self.camera_enabled:
            self.get_logger().info("Camera disable received — cleaning up")
            self.saver = None
            self.camera_enabled = False

    # ----------------------------------------------------
    # Called when Arm 1 says it's ready for the image
    # ----------------------------------------------------
    def on_ready_signal(self, msg: Bool):
        if not msg.data or not self.camera_enabled or self.saver is None:
            return

        if self.face_index >= len(FACE_ORDER):
            self.get_logger().warn("All faces captured — ignoring signal.")
            return

        label = FACE_ORDER[self.face_index]
        self.get_logger().info(f"Ready signal received — capturing cube face '{label}'")

        # Here SharedColorSaver handles the capture internally
        try:
            self.saver.capture_image(label)
            self.get_logger().info(f"✅ Captured image for face '{label}'")
        except Exception as e:
            self.get_logger().error(f"Error capturing image: {e}")
            return

        # Publish completion signal
        self.done_pub.publish(Bool(data=True))
        self.face_index += 1

        if self.face_index == len(FACE_ORDER):
            self.get_logger().info("All faces captured — disabling camera")
            self.saver = None
            self.camera_enabled = False


    #def move_for_face(self, face_label):
        # Optional: customize pose per face or just use 'arm_img'
        #self.mover.send_positions(1.0, POSES["arm_img"])
        #time.sleep(0.5)

    def destroy_camera(self):
        # Explicit unsubscribe logic if needed; ROS2 usually handles on node shutdown.
        self.saver = None  # Release capture object/resources
        self.camera_enabled = False

    



def start_pose(mover: Mover):
    mover.send_positions(1.0, POSES["start"])
    time.sleep(0.5)
    mover.send_positions(1.0, POSES["arm_up"])
    time.sleep(0.5)

# -------------------------------------------------------------------
# --- Main
# -------------------------------------------------------------------
def main():
    os.environ.setdefault("ROS_DOMAIN_ID", ROS_DOMAIN)
    rclpy.init()
    mover = Mover()
    start_pose(mover)
    mover.enable_reception(repeats=2)
    node = ColorSaver(mover)
    try:
        rclpy.spin(node)
    finally:
        if SHOW_DEBUG_UI:
            cv2.destroyAllWindows()
        node.destroy_node()
        mover.destroy_node()
        rclpy.shutdown()

if __name__ == "__main__":
    main()


'''
class Arm2Capture(Node):
    def __init__(self, mover: Mover):
        super().__init__("arm2_capture")
        self.bridge = CvBridge()
        self.K = None
        self.last_frame = None
        self.face_index = 0
        self.mover = mover

        self.create_subscription(Image, COLOR_TOPIC, self._cb_image, 10)
        self.create_subscription(CameraInfo, INFO_TOPIC, self._cb_info, 10)
        self.sub_signal = self.create_subscription(Bool, "/arm1/ready_for_image", self._cb_signal, 10)
        self.pub_done = self.create_publisher(Bool, "/arm2/image_done", 10)

        self.get_logger().info(f"Arm 2 dataset node ready — session={SESSION_TS}")

    def _cb_info(self, msg: CameraInfo):
        try:
            self.K = np.array(msg.k).reshape(3, 3)
        except Exception:
            self.K = None

    def _cb_image(self, msg: Image):
        try:
            self.last_frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        except Exception as e:
            self.get_logger().warn(f"Image conversion failed: {e}")
            self.last_frame = None

    def _cb_signal(self, msg: Bool):
        if not msg.data:
            return
        if self.face_index >= len(FACE_ORDER):
            self.get_logger().warn("All faces already captured; ignoring signal.")
            return
        face = FACE_ORDER[self.face_index]
        self.get_logger().info(f"Signal received — starting tracking for '{face}'")
        ok = self.track_and_capture(face_label=face)
        if ok:
            self.face_index += 1
        done = Bool(); done.data = True
        self.pub_done.publish(done)
        self.get_logger().info(f"→ Published /arm2/image_done for '{face}'")

    # ---------- Vision helpers ----------
    def find_cube(self,frame):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask_total = None
        for _, (lower, upper) in COLOR_RANGES.items():
            mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
            mask_total = mask if mask_total is None else (mask_total | mask)
        print("Finding contours...")
        contours, _ = cv2.findContours(mask_total, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    

        if contours:
            largest = max(contours, key=cv2.contourArea)
            if cv2.contourArea(largest) > 200:
                x, y, w, h = cv2.boundingRect(largest)
                return (x, y, w, h)
        return None

    # ---------- Tracking & capture ----------
    def track_and_capture(self, label: str, timeout=TRACK_TIMEOUT):
        # Track cube in camera, center above it, then capture image.
        global latest_frame
        t0 = time.time()
        cube_found = False
        while time.time() - t0 < timeout:
        
            with frame_lock:
                frame = None if latest_frame is None else latest_frame.copy()
            if frame is not None:
                box = find_cube(frame)
                if box:
                    x, y, w, h = box
                    cx, cy = x + w//2, y + h//2

                    h_frame, w_frame = frame.shape[:2]
                    dx = cx - w_frame//2
                    dy = cy - h_frame//2
            
            # uncomment & tab next block to have camera track the cube
                    adjust = []
                    if abs(dx) > 30:
                        adjust.append((1, 500 - dx//5))
                    if abs(dy) > 30:
                        adjust.append((2, 440 + dy//5))
                    if adjust:
                        node.send_positions(0.3, adjust)
                    else:
                        auto_capture_image(label=label, count=count)
                        node.get_logger().info(f"Captured image: {label}.jpg")
                        cube_found = True
                        break
                
            rclpy.spin_once(node, timeout_sec=0.05)

        if not cube_found:
            node.get_logger().warn(f"Cube not found for {label}")
'''