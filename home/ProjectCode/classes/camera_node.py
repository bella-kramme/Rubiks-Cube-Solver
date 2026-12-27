
import time
import cv2
import numpy as np
from sensor_msgs.msg import Image, CameraInfo
from cv_bridge import CvBridge
from rclpy.node import Node
from attributes import *

# INTERVAL_S     = 0.0          # delay between saves (seconds)
MAX_RUNTIME_S  = 15.0         # hard timeout to avoid hanging
REQUIRE_INFO   = False        # if True, wait for CameraInfo before saving

class ColorSaver(Node):
    def __init__(self):
        super().__init__("color_saver")
        self.bridge = CvBridge() # converts between ROS2 and OpenCV images
        self.K = None 
        self.saved = 0
        self.done = False
        self.t0 = time.time()
        self.img_idx = 1

        OUTDIR.mkdir(parents=True, exist_ok=True)
        self.create_subscription(CameraInfo, INFO_TOPIC,  self._cb_info,  10)
        self.create_subscription(Image,      COLOR_TOPIC, self._cb_color, 10)

        self.get_logger().info(
            f"Initializing new camera node."    
        )
    
    def _cb_info(self, msg: CameraInfo):
        self.K = np.array(msg.k, dtype=np.float64).reshape(3, 3)
        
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


        png_p = OUTDIR / f"{self.img_idx}.png"
        
        cv2.imwrite(str(png_p), bgr)
        
        self.img_idx += 1
        self.saved += 1
        self.get_logger().info(f"Saved {png_p}")
        self.done = True
        
    def timed_out(self) -> bool:
        return (time.time() - self.t0) >= MAX_RUNTIME_S