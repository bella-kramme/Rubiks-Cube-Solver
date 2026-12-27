#!/usr/bin/env python3


import numpy as np
import cv2
from cv_bridge import CvBridge
from sensor_msgs.msg import Image, CameraInfo

class SharedColorSaver:
    def __init__(self, node, color_topic, info_topic, outdir):
        self.node = node
        self.bridge = CvBridge()
        self.K = None
        self.latestframe = None
        self.outdir = outdir
        outdir.mkdir(parents=True, exist_ok=True)
        node.create_subscription(CameraInfo, info_topic, self.cbinfo, 10)
        node.create_subscription(Image, color_topic, self.cbcolor, 10)
    
    def cbinfo(self, msg):
        self.K = np.array(msg.k, dtype=np.float64).reshape(3, 3)

    def cbcolor(self, msg):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            self.latestframe = frame
        except Exception as e:
            self.node.get_logger().warn(f"Image conversion failed: {e}")
    
    def capture_image(self, label):
        if self.latestframe is None:
            self.node.get_logger().warn("No frame to capture.")
            return
        filename = self.outdir / f"{label}.png"
        cv2.imwrite(str(filename), self.latestframe)
        self.node.get_logger().info(f"Saved image {filename}")
