import time, pathlib
import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo
from cv_bridge import CvBridge
import cv2
import sys

# ----- FIXED TOPICS (from your topic list) -----
COLOR_TOPIC = "/depth_cam/rgb/image_raw"
INFO_TOPIC  = "/depth_cam/rgb/camera_info"

# ----- SETTINGS -----
OUTDIR         = pathlib.Path("./rgb_out").expanduser()
INTERVAL_S     = 0.0          # delay between saves (seconds)
MAX_RUNTIME_S  = 15.0         # hard timeout to avoid hanging
REQUIRE_INFO   = False        # if True, wait for CameraInfo before saving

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
            f"Saving color frame(s) to {OUTDIR}\n"
            f"timeout: {MAX_RUNTIME_S}s, require_info={REQUIRE_INFO}"    
        )
    
    def _cb_info(self, msg: CameraInfo):
        self.K = np.array(msg.k, dtype=np.float64).reshape(3, 3)
        
    def _cb_color(self, msg: Image):
        if self.done:
            return
        if REQUIRE_INFO and self.K is None:
            return
        
        # Convert to RGB (8-bit)
        try:
            rgb = self.bridge.imgmsg_to_cv2(msg, desired_encoding="rgb8") # converts img to message; encoding of image data
        except Exception:
            mat = self.bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough") # passthrough - returned img same format as img_msg
            enc = msg.encoding.lower()
            if enc == "bgr8":
                rgb = cv2.cvtColor(mat, cv2.COLOR_BGR2RGB)
            elif enc == "rgb8":
                rgb = mat
            elif len(mat.shape) == 3 and mat.shape[2] == 3:
                rgb = cv2.cvtColor(mat, cv2.COLOR_BGR2RGB)
            else:
                rgb = mat  # mono/other

        ts_ms = msg.header.stamp.sec * 1000 + int(msg.header.stamp.nanosec / 1e6) # just creates a timestamp for file name
        base  = OUTDIR / f"{ts_ms}"
        png_p = base.with_name(f"{base.name}_color.png")

        # Write PNG (OpenCV expects BGR)
        if rgb.ndim == 3 and rgb.shape[2] == 3:
            bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        else:
            bgr = rgb
        cv2.imwrite(str(png_p), bgr)
        print(f'Saved {png_p} to {OUTDIR}')
        
        key = 't'
        input(key)
        if key == 'q':
            return
        
    def timed_out(self) -> bool:
        return (time.time() - self.t0) >= MAX_RUNTIME_S

def main():
    rclpy.init()
    node = ColorSaver()
    try:
        while rclpy.ok():
            key = 's'
            while key != ord('q'):
                rclpy.spin_once(node, timeout_sec=0.1)
                input(key)
            if node.done:
                node.get_logger().info("Done.")
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == "__main__":
    main()