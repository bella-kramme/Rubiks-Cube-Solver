#!/usr/bin/env python3

# Written by Bella Kramme
# 10/01/2025

import os, time, signal
import rclpy
import cv2
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from std_msgs.msg import Bool
from ros_robot_controller_msgs.msg import ServosPosition, ServoPosition

# --- Tunables ---
ROS_DOMAIN = os.environ.get("ROS_DOMAIN_ID", "5")
SET_POS = "/ros_robot_controller/bus_servo/set_position"
ENABLE  = "/ros_robot_controller/enable_reception"

RELIABLE_QOS = QoSProfile(
    depth=20,
    reliability=ReliabilityPolicy.RELIABLE,
    history=HistoryPolicy.KEEP_LAST,
)

POSES = {
    "gripper_open":  [(10, 0)],   # adjust value until fully open
    "gripper_close": [(10, 250)],   # adjust until fully closed
    "arm_up":        [(1, 500), (2, 440), (3, 250), (4, 500)],
    "arm_almost_down": [(1, 500), (2, 440), (3, 200), (4, 260)],
    "arm_down":      [(1, 500), (2, 400), (3, 165), (4, 200)],
    "twist_left":    [(5, 700)],
    "twist_right":   [(5, 300)]
}

# shutting down function if Ctrl+c
def shutdown(signum, frame):
    global running
    print("Shutting down...")
    running = False

# Register Ctrl+c signal handler
signal.signal(signal.SIGINT, shutdown)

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

# Cube pickup sequence
def pickup_cube(node: Mover):
    node.get_logger().info("Starting pickup sequence...")

    # 1. Open gripper
    node.get_logger().info("Opening gripper")
    node.send_positions(0.6, POSES["gripper_open"])

    # 2. Move arm above cube
    node.get_logger().info("Moving arm up")
    node.send_positions(1.0, POSES["arm_up"])

    node.get_logger().info("Lowering arm almost all the way")
    node.send_positions(1.0, POSES["arm_almost_down"])

    # 3. Lower arm onto cube
    node.get_logger().info("Lowering arm")
    node.send_positions(1.0, POSES["arm_down"])

    # 4. Close gripper to grab
    node.get_logger().info("Closing gripper")
    node.send_positions(0.6, POSES["gripper_close"])

    # 5. Lift cube
    node.get_logger().info("Lifting cube")
    node.send_positions(1.0, POSES["arm_up"])

    node.get_logger().info("Pickup sequence complete!")


    # 6. Lower Cube
    node.get_logger().info("lowering arm")
    node.send_positions(1.0, POSES["arm_down"])
    
    # 7. Open Gripper
    node.get_logger().info("Opening gripper")
    node.send_positions(0.6, POSES["gripper_open"])
    
    # 8. Lift cube
    node.get_logger().info("Lifting cube")
    node.send_positions(1.0, POSES["arm_up"])

    node.get_logger().info("Set down sequence complete!")
    
    
def main():
    os.environ.setdefault("ROS_DOMAIN_ID", ROS_DOMAIN)
    rclpy.init()
    node = Mover()

    if not node.wait_for_subscriber(ENABLE, 5.0):
        node.get_logger().warn(f"No subscriber on {ENABLE}")
    if not node.wait_for_subscriber(SET_POS, 5.0):
        node.get_logger().warn(f"No subscriber on {SET_POS}")

    node.enable_reception(repeats=8)
    
    pickup_cube(node)
    running = True

    try:
        while running:
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                running = False
            elif key == ord('g'):
                pickup_cube(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == "__main__":
    main()