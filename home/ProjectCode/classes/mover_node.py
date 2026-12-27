
import time
import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool
from ros_robot_controller_msgs.msg import ServosPosition, ServoPosition
from attributes import *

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