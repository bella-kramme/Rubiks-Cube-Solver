#!/usr/bin/env python3
# encoding: utf-8
# Camera Invocation 摄像头调用
import cv2
import rclpy
import queue
import threading
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import numpy as np
import signal

class Camera(Node):
    def __init__(self, name):
        rclpy.init()
        super().__init__(name)
        self.name = name
        self.image = None
        self.running = True
        self.image_sub = None

        self.image_queue = queue.Queue(maxsize=2)
        
        # Create a CvBridge object to convert ROS Image to OpenCV format. CvBridge， ROS Image OpenCV
        self.bridge = CvBridge()

        # Register Ctrl+C interrupt signal handler. Ctrl+C 
        signal.signal(signal.SIGINT, self.shutdown)

        # Image subscriber
        self.image_sub = self.create_subscription(Image, '/depth_cam/rgb/image_raw', self.image_callback, 1)
        threading.Thread(target=self.image_processing, daemon=True).start()
    def image_processing(self):
        while self.running:
            self.image = self.image_queue.get()
            if self.running and self.image is not None:
            # Display image 
                cv2.imshow('image', self.image)
                cv2.waitKey(1)

    def shutdown(self, signum, frame):
        self.get_logger().info("Shutting down...")
        self.running = False
        rclpy.shutdown()

    # Process ROS Image messages and convert to OpenCV format. ROS Image OpenCV
    def image_callback(self, ros_image):
        try:
            # Convert ROS Image message to OpenCV image. ROS Image OpenCV 
            self.image = self.bridge.imgmsg_to_cv2(ros_image, "bgr8")

            if self.image_queue.full():
            # If the queue is full, discard the oldest image
                self.image_queue.get()
        # Put the image into the queue. 
            self.image_queue.put(self.image)

            # if self.running and self.image is not None:
                # Display image
                # cv2.imshow('image', self.image)
                # cv2.waitKey(1)
        except Exception as e:
            self.get_logger().error(f"Error converting image: {e}")

   

def main():
    camera_node = Camera('camera_topic_invoke')
    rclpy.spin(camera_node)
    camera_node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
