#!/usr/bin/env python3

import os, time, threading, signal, cv2, pathlib
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from std_msgs.msg import Bool, String
from ros_robot_controller_msgs.msg import ServosPosition, ServoPosition
from sensor_msgs.msg import Image, CameraInfo
from cv_bridge import CvBridge
import subprocess
from shared_color_capture import SharedColorSaver
import kociemba
from predict_cube_face_color import predict_cube_face_color
#from img_analyzer import *
from kociemba_solver import validate_cube_faces, cube_string_from_faces
import path



# --- Tunables ---
ROS_DOMAIN = os.environ.get("ROS_DOMAIN_ID", "5")
SET_POS = "/ros_robot_controller/bus_servo/set_position"
ENABLE  = "/ros_robot_controller/enable_reception"
COLOR_TOPIC = "/depth_cam/rgb/image_raw"
INFO_TOPIC  = "/depth_cam/rgb/camera_info"

OUTDIR         = pathlib.Path("./images").expanduser()
SAVE_DIR       = './images'
# --- Must update location of trained model ---
MODEL_PATH = pathlib.Path("model/color_classifier.pkl")  
INTERVAL_S     = 0.0          # delay between saves (seconds)
MAX_RUNTIME_S  = 15.0         # hard timeout to avoid hanging
REQUIRE_INFO   = False        # if True, wait for CameraInfo before saving

RELIABLE_QOS = QoSProfile(
    depth=20,
    reliability=ReliabilityPolicy.RELIABLE,
    history=HistoryPolicy.KEEP_LAST,
)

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

face_labels = ['U', 'R', 'F', 'D', 'L', 'B']
cube_faces = {}

color_to_face = {
    'white': 'U',
    'red': 'R',
    'green': 'F',
    'yellow': 'D',
    'orange': 'L',
    'blue': 'B'
}

# --- Global Flags ---
running = True
# frame_lock = threading.Lock()
latest_frame = None

# --- Signal Handler ---
def signal_handler(sig, frame):
    global running
    print("\nGracefully shutting down...")
    running = False

signal.signal(signal.SIGINT, signal_handler)

# --- ROS Node ---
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
    
class SignalNode(Node):
    def __init__(self):
        super().__init__("arm1_signal")
        self.get_logger().info('Signal node created on Arm1.')
        self.pub_ready = self.create_publisher(Bool, "/arm1/ready_for_image", 10)
        self.sub_done = self.create_subscription(Bool, "/arm2/image_done", self._cb_done, 10)
        self.image_done = False

    def _cb_done(self, msg: Bool):
        if msg.data:
            self.image_done = True
            self.get_logger().info("Arm2 confirmed image captured.")

    def send_ready_signal(self):
        msg = Bool(); msg.data = True
        self.image_done = False
        self.pub_ready.publish(msg)
        self.get_logger().info("Sent signal to Arm2 to capture image.")

    def wait_for_done(self, timeout=10.0):
        t0 = time.time()
        while not self.image_done and (time.time() - t0 < timeout):
            rclpy.spin_once(self, timeout_sec=0.1)
        if not self.image_done:
            self.get_logger().warn("Timed out waiting for Arm2.")



class ColorSaver(Node):
    def __init__(self):
        super().__init__("color_arm1")
        self.saver = SharedColorSaver(self, COLOR_TOPIC, INFO_TOPIC, SAVE_DIR)
        self.enable_pub = self.create_publisher(Bool, "arm2/camera_enable", 10)
        self.password_sub = self.create_subscription(String, "arm2/start_password", self.on_password, 10)
        self.ready_pub = self.create_publisher(Bool, "arm1readyforimage", 10)
        self.done_sub = self.create_subscription(Bool, "arm2imagedone", self.on_arm2_done, 10)
        self.password_needed = False

    def capture_sequence(self, label: str):
        self.saver.capture_image(label)
        # Send signal to Arm2 to enable
        self.enable_pub.publish(Bool(data=True))
        # Wait for password from Arm2
        self.password_needed = True
        self.get_logger().info("Waiting for Arm2 password to sync...")

    def on_password(self, msg):
        if self.password_needed:
            self.get_logger().info(f"Received password: {msg.data}")
            self.ready_pub.publish(Bool(data=True)) # Signal Arm2 to start
            self.password_needed = False

    def on_arm2_done(self, msg):
        if msg.data:
            self.get_logger().info("Arm2 finished its capture.")

    def destroy_camera(self):
        self.destroy_node()
        # Add code to explicitly destroy subscriptions/resources
         # ROS2 usually cleans on node destroy but add custom destructor if needed

"""
class ColorSaver(Node):
    def __init__(self):
        super().__init__("color_saver")
        self.bridge = CvBridge()
        self.K = None
        self.latest_frame = None
        self.last_saved_label = None

        OUTDIR.mkdir(parents=True, exist_ok=True)
        self.create_subscription(CameraInfo, INFO_TOPIC,  self._cb_info,  10)
        self.create_subscription(Image,      COLOR_TOPIC, self._cb_color, 10)

        self.get_logger().info(
            f"ColorSaver initialized. Images will be saved to {OUTDIR}"
        )

    def _cb_info(self, msg: CameraInfo):
        self.K = np.array(msg.k, dtype=np.float64).reshape(3, 3)

    def _cb_color(self, msg: Image):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
            self.latest_frame = frame
        except Exception as e:
            self.get_logger().warn(f"Image conversion failed: {e}")

    def capture_image(self, label: str):
        # Save the most recent frame to disk with the given label.
        if self.latest_frame is None:
            self.get_logger().warn("No image available to capture.")
            return

        ts = int(time.time() * 1000)
        filename = OUTDIR / f"{label}.png"
        cv2.imwrite(str(filename), self.latest_frame)
        self.get_logger().info(f"Saved image: {filename}")
        self.last_saved_label = label
"""
    
def set_down(node: Mover):
    node.get_logger().info("Setting down cube")
    node.send_positions(0.4, POSES["arm_down"])
    node.send_positions(0.4, POSES["gripper_open"])
    node.send_positions(0.4, POSES["arm_up"])
    
def lift_cube(node: Mover):
    node.get_logger().info("Lifting cube")
    node.send_positions(0.4, POSES["arm_down"])
    node.send_positions(0.4, POSES["gripper_close"])
    node.send_positions(0.4, POSES["arm_up"])

# --- Cube Pickup Sequence ---
def pickup_cube(node: Mover, camera_node: ColorSaver, signal_node: SignalNode):
    node.get_logger().info("Start Position")
    node.send_positions(0.3, POSES["start"])
      
    node.get_logger().info("Moving arm to search")
    node.send_positions(0.3, POSES["arm_img"])
    
    # Capture Top cam 1
    print("Capture Top Image")
    camera_node.capture_sequence("U")
    camera_node.destroy_camera()
    lift_cube(node)

    # Capture Back with cam 2
    print("Capture Back Image")
    signal_node.send_ready_signal()
    signal_node.wait_for_done()
    

    # Capture bottom with cam 2
    node.send_positions(.3, POSES["bottom_img"])
    print("Capture Bottom Image")
    signal_node.send_ready_signal()
    signal_node.wait_for_done()

    set_down(node)    
    node.get_logger().info("Gripper twist right")
    node.send_positions(0.3, POSES["twist_right"])
    lift_cube(node)
    node.send_positions(0.3, POSES["gripper_straight"])


    # Capture Left with cam 2
    ## double check which side is which
    print("Capture Left Image")
    signal_node.send_ready_signal()
    signal_node.wait_for_done()

    set_down(node)     
    node.get_logger().info("Gripper twist right")
    node.send_positions(0.3, POSES["twist_right"])
    lift_cube(node)
    node.send_positions(0.3, POSES["gripper_straight"])

    # Capture Front with cam 2
    print("Capture Front Image")
    signal_node.send_ready_signal()
    signal_node.wait_for_done()
    
    set_down(node)
    node.get_logger().info("Gripper twist right")
    node.send_positions(0.3, POSES["twist_right"])
    lift_cube(node)
    node.send_positions(0.3, POSES["gripper_straight"])

    # Capture Right with cam 2
    print("Capture Right Image")
    signal_node.send_ready_signal()
    signal_node.wait_for_done()
    
    set_down(node)       
    node.get_logger().info("Sequence complete, returning to start")
    node.send_positions(.5, POSES["start"])

    sync_arm2_images()


# --- Sync Function --- UPDATE IP HERE
def sync_arm2_images(remote_user="ubuntu", remote_ip="192.168.254.64"):
    """Pull images from Arm 2 after capture is complete."""
    src_path = f"{remote_user}@{remote_ip}:~/ProjectCode/arm2_images/"
    dest_path = str(pathlib.Path("~/ProjectCode/images").expanduser())
    cmd = ["rsync", "-avz", src_path, dest_path]

    print(f"\n[SYNC] Copying images from Arm 2 ({remote_ip}) to {dest_path}...\n")
    try:
        result = subprocess.run(cmd, check=True, text=True, capture_output=True)
        print(result.stdout)
        print("[SYNC] ? Arm 2 images successfully copied.")
    except subprocess.CalledProcessError as e:
        print("[SYNC] ? Sync failed.")
        print(e.stderr)


# --- Cube Solving Functions ---
def classify_and_solve_cube(node, image_dir: path, model_path: path):
    # Step 1: Predict all face color grids and label by center color
    predicted_faces = {}
    for img_path in sorted(image_dir.glob("*.png")):
        grid = predict_cube_face_color(img_path, model_path=model_path)
        # Rename arrays based on center color
        center_color = grid[1][1]
        # Map center color to face label
        face_label = color_to_face.get(center_color)
        node.get_logger().info(f"Predicted center color for {img_path.name}: {center_color} -> face {face_label}")
        if face_label is None:
            raise ValueError(f"Unknown center color '{center_color}' in {img_path}")
        predicted_faces[face_label] = grid
        print(f"{img_path.name}: assigned to {face_label}, grid:")
        # Print grid
        for row in grid: 
            print(row)
    
    # Step 2: Validation
    validate_cube_faces(predicted_faces)  # Raises exception if cube is misread

    # Step 3: Build kociemba string and solve
    cube_string = cube_string_from_faces(predicted_faces)  # Ensures order U R F D L B
    print("Cube string for solver:", cube_string)

    solution = kociemba.solve(cube_string)
    print("Solution sequence:", solution)
    return solution


    solution = kociemba.solve(cube_string)
    print("Solution sequence:", solution)
    return solution

'''
# --- Main ---
def main():
    os.environ.setdefault("ROS_DOMAIN_ID", ROS_DOMAIN)
    rclpy.init()
    mover_node = Mover()
    camera_node = ColorSaver()
    signal_node = SignalNode()

    if not mover_node.wait_for_subscriber(ENABLE, 5.0):
        mover_node.get_logger().warn(f"No subscriber on {ENABLE}")
    if not mover_node.wait_for_subscriber(SET_POS, 5.0):
        mover_node.get_logger().warn(f"No subscriber on {SET_POS}")
    mover_node.enable_reception(repeats=8)

    try:
        pickup_cube(mover_node, camera_node, signal_node)
        solution_moves = classify_and_solve_cube(SAVE_DIR, MODEL_PATH)
    finally:
        global running
        running = False
        mover_node.destroy_node()

        rclpy.shutdown()
                        
        print()

if __name__ == "__main__":
    main()
