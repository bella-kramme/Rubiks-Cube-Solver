
import os, time, threading, signal, cv2, pathlib
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from std_msgs.msg import Bool
from ros_robot_controller_msgs.msg import ServosPosition, ServoPosition
from sensor_msgs.msg import Image, CameraInfo
from cv_bridge import CvBridge
from img_analyzer import *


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

# --- Global Flags ---
running = True
frame_lock = threading.Lock()
latest_frame = None
img_idx = 1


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
        
    def _cb_color(self, msg: Image):
        global img_idx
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


        png_p = OUTDIR / f"{img_idx}.png"
        
        cv2.imwrite(str(png_p), bgr)
        
        img_idx += 1
        self.saved += 1
        self.get_logger().info(f"Saved {png_p}")
        self.done = True
        
    def timed_out(self) -> bool:
        return (time.time() - self.t0) >= MAX_RUNTIME_S


def signal_handler(sig, frame):
    global running
    print("\nGracefully shutting down...")
    running = False

signal.signal(signal.SIGINT, signal_handler)
    
    
def flip(node: Mover):
    node.get_logger().info("Lowering arm")
    node.send_positions(1.0, POSES["arm_down"])
   
    node.send_positions(1.0, [(2,400),(3,125),(4,230)])
   
    node.get_logger().info("Closing gripper")
    node.send_positions(0.6, POSES["gripper_loose"])
    
    node.get_logger().info("Lifting cube")
    node.send_positions(1.0, POSES["lift_cube"])
  
    node.get_logger().info("Lowering arm")
    node.send_positions(1.0, POSES["arm_down"])
    
    node.send_positions(1.0,[(4,185)])
    
    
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

    

# --- Cube Pickup Sequence ---
def pickup_cube(node: Mover):
    node.get_logger().info("Opening gripper")
    node.send_positions(0.6, POSES["gripper_open"])
    node.send_positions(0.6, POSES["gripper_straight"])
    
    node.get_logger().info("Moving arm down to search")
    node.send_positions(1.0, POSES["arm_img"])
    
    
    # Capture 1- Top
    spin_camera()

    flip(node)
        
    node.get_logger().info("Opening gripper")
    node.send_positions(0.6, POSES["gripper_open"])
    
    node.get_logger().info("Moving arm down to search")
    node.send_positions(2.0, POSES["arm_img"])
    
    
    # capture 2 - Front
    spin_camera()

    flip(node)    
    
    node.send_positions(1.0,[(4,185)])
    
    node.get_logger().info("Opening gripper")
    node.send_positions(0.6, POSES["gripper_open"])
    
    node.get_logger().info("Moving arm down to search")
    node.send_positions(2.0, POSES["arm_img"])
    
    # capture 3 - Down
    spin_camera()
    
    flip(node)
        
   
    node.get_logger().info("Opening gripper")
    node.send_positions(0.6, POSES["gripper_open"])
    
    node.get_logger().info("Moving arm down to search")
    node.send_positions(2.0, POSES["arm_img"])
    

    # capture 4 - Back
    spin_camera()
    
    node.get_logger().info("Moving arm down")
    node.send_positions(2.0, POSES["arm_down"])
    
    node.get_logger().info("Rotate")
    node.send_positions(2.0, POSES["twist_right"])
    
    node.get_logger().info("Opening gripper")
    node.send_positions(0.6, POSES["gripper_open"])
    
    node.get_logger().info("Moving arm down to search")
    node.send_positions(2.0, POSES["arm_img"])
    
    node.send_positions(2.0, POSES["gripper_straight"])
    
    flip(node)
        
    node.send_positions(1.0,[(2,405),(3,180)])
    node.get_logger().info("Opening gripper")
    node.send_positions(0.6, POSES["gripper_open"])
    
    node.get_logger().info("Moving arm down to search")
    node.send_positions(2.0, POSES["arm_img"])
    
    
    # capture 5 - Right
    spin_camera()

    flip(node)
    node.get_logger().info("Opening gripper")
    node.send_positions(0.6, POSES["gripper_open"])
    node.get_logger().info("Moving arm up")
    node.send_positions(2.0, POSES["arm_img"])
    
    flip(node)
    node.get_logger().info("Opening gripper")
    node.send_positions(0.6, POSES["gripper_open"])
    
    node.get_logger().info("Moving arm down to search")
    node.send_positions(2.0, POSES["arm_img"])
    
    
    # capture 6- Left
    spin_camera()
    
    node.get_logger().info("Opening gripper")
    node.send_positions(0.6, POSES["gripper_open"])

    node.get_logger().info("Lifting arm")
    node.send_positions(1.0, POSES["arm_up"])

    node.get_logger().info("Set down sequence complete!")



# --- Main ---
def main():
    os.environ.setdefault("ROS_DOMAIN_ID", ROS_DOMAIN)
    rclpy.init()
    mover_node = Mover()

    if not mover_node.wait_for_subscriber(ENABLE, 5.0):
        mover_node.get_logger().warn(f"No subscriber on {ENABLE}")
    if not mover_node.wait_for_subscriber(SET_POS, 5.0):
        mover_node.get_logger().warn(f"No subscriber on {SET_POS}")

    mover_node.enable_reception(repeats=8)

    # Start camera thread
    # camera_thread = threading.Thread(target=camera_loop)
    # camera_thread.start()

    try:
        pickup_cube(mover_node)
    finally:
        global running
        running = False
        mover_node.destroy_node()
        # camera_thread.join()
        rclpy.shutdown()
        
        
        # cube_color_layout= extract_cube_colors(SAVE_DIR)
        # for image_name, color_grid in cube_color_layout.items():
        #     print(f"{image_name}:")
        #     for row in color_grid:
        #         print(row)
                
        #     print()

if __name__ == "__main__":
    main()
