#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Float32MultiArray
import cv2
from cv_bridge import CvBridge

class CubeDetector(Node):
    def __init__(self):
        super().__init__('cube_detector')
        self.subscription = self.create_subscription(
            Image,
            '/camera/image_raw',   # adjust if your camera publishes on a different topic
            self.listener_callback,
            10)
        self.publisher = self.create_publisher(Float32MultiArray, '/cube/position', 10)
        self.bridge = CvBridge()

    def listener_callback(self, msg):
        # Convert ROS image to OpenCV format
        frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")

        # Convert to HSV for color detection
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # Example mask for detecting bright colors (tune later for Rubik's cube)
        lower = (30, 40, 40)   # adjust ranges
        upper = (90, 255, 255)
        mask = cv2.inRange(hsv, lower, upper)

        # Find contours
        contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            c = max(contours, key=cv2.contourArea)
            (x, y, w, h) = cv2.boundingRect(c)

            # Estimate cube center
            cx = x + w // 2
            cy = y + h // 2

            # Publish cube position
            pos_msg = Float32MultiArray()
            pos_msg.data = [float(cx), float(cy)]
            self.publisher.publish(pos_msg)

            self.get_logger().info(f"Cube detected at ({cx}, {cy})")

            # Debug display (optional, requires monitor)
            cv2.rectangle(frame, (x,y), (x+w, y+h), (0,255,0), 2)
            cv2.imshow("Cube Detection", frame)
            cv2.waitKey(1)


def main(args=None):
    rclpy.init(args=args)
    node = CubeDetector()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
