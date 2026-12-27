import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import numpy as np
import cv2
import time
import sys

# Import JetArm servo message
from ros_robot_controller_msgs.msg import ServosPosition, ServoPosition

class CubeScanner(Node):
    def __init__(self):
        super().__init__('cube_scanner')

        # Bridge for ROS <-> OpenCV
        self.bridge = CvBridge()
        self.latest_image = None

        # Subscribe to JetArm camera feed
        self.create_subscription(
            Image,
            '/depth_cam/rgb/image_raw',
            self.image_callback,
            1
        )

        # Publisher for moving arm servos
        self.servo_pub = self.create_publisher(
            ServosPosition,
            '/ros_robot_controller/bus_servo/set_position',
            10
        )

    def image_callback(self, msg):
        """Store the latest camera image"""
        try:
            self.latest_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except Exception as e:
            self.get_logger().error(f"Image conversion failed: {e}")

    def move_arm(self, servo_configs, duration_ms=1000):
        """Send a multi-servo movement command"""
        
        msg = ServosPosition()
        
        # Set the overall duration in seconds (ServosPosition requires a float in seconds)
        msg.duration = float(duration_ms) / 1000.0  
        
        servo_list = []
        for config in servo_configs:
            # Create a ServoPosition object for each servo
            servo_msg = ServoPosition()
            servo_msg.id = config["id"]
            servo_msg.position = config["position"]
            servo_list.append(servo_msg)
            
        # Set the 'position' (singular) attribute with the list of ServoPosition objects
        msg.position = servo_list
        
        self.servo_pub.publish(msg)
        
        # Wait for move to finish
        time.sleep(msg.duration + 0.5) 

    def scan_face(self, face_name):
        """Capture the current frame and classify into a 3x3 face"""
        if self.latest_image is None:
            self.get_logger().warn("No image available yet! Check camera connection.")
            return None

        image = self.latest_image.copy()
        h, w, _ = image.shape
        step_h, step_w = h // 3, w // 3
        face = []

        for i in range(3):
            row = []
            for j in range(3):
                y1, y2 = i * step_h, (i + 1) * step_h
                x1, x2 = j * step_w, (j + 1) * step_w
                region = image[y1:y2, x1:x2]
                avg_color = np.mean(region.reshape(-1, 3), axis=0)
                row.append(self.classify_color(avg_color))
            face.append(row)

        self.get_logger().info(f"{face_name} face scanned: {face}")
        return face

    def classify_color(self, avg_color):
        """Map average BGR values to cube color labels"""
        b, g, r = avg_color
        # These thresholds may need fine-tuning for your specific camera/lighting
        if r > 200 and g > 200 and b > 200: return "W"   # White
        if r > 200 and g < 80 and b < 80: return "R"     # Red
        if r > 200 and g > 180 and b < 80: return "Y"    # Yellow (High R and G)
        if g > 200 and r < 80 and b < 80: return "G"     # Green
        if b > 200 and r < 80 and g < 80: return "B"     # Blue
        if r > 200 and g > 100 and b < 80: return "O"    # Orange (High R, moderate G)
        return "?"

    def run_scan(self):
        """Main sequence: move arm, scan top + front faces"""
        cube = {"U": None, "F": None}

        # === Move to TOP view ===
        self.get_logger().info("Moving arm to TOP view...")
        self.move_arm([
            {"id": 1, "position": 500},
            {"id": 2, "position": 400},
            {"id": 3, "position": 250},
            {"id": 4, "position": 200},
            {"id": 5, "position": 512},
            {"id": 10, "position": 0}
        ], duration_ms=1000)
        time.sleep(1)
        cube["U"] = self.scan_face("Top (U)")

        # === Move to FRONT view ===
        self.get_logger().info("Moving arm to FRONT view...")
        self.move_arm([
            {"id": 1, "position": 500},
            {"id": 2, "position": 600},
            {"id": 3, "position": 700},
            {"id": 4, "position": 400},
            {"id": 5, "position": 512},
            {"id": 10, "position": 700}
        ], duration_ms=1000)
        time.sleep(1)
        cube["F"] = self.scan_face("Front (F)")

        self.get_logger().info(f"Cube data collected: {cube}")
        return cube


def main():
    rclpy.init()
    node = CubeScanner()
    
    # --- Robustly wait for the first camera image ---
    timeout_s = 10.0
    start_time = time.time()
    node.get_logger().info("Waiting for first camera image on /depth_cam/rgb/image_raw...")
    
    # Loop, spinning to process messages, until an image is received or timeout is hit
    while node.latest_image is None and time.time() - start_time < timeout_s:
        rclpy.spin_once(node, timeout_sec=0.1) 
        time.sleep(0.1)
        
    if node.latest_image is None:
        node.get_logger().error(f"Timeout reached ({timeout_s}s). No image received. Check camera node.")
        node.destroy_node()
        rclpy.shutdown()
        sys.exit(1) # Exit with an error code

    node.get_logger().info("First image received. Starting arm scan sequence...")
    
    try:
        cube = node.run_scan()
        print("\n===============================")
        print("Final cube scan result:")
        print(cube)
        print("===============================\n")
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()