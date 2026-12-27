#!/usr/bin/env python3
import os, sys, time
import rclpy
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

class Mover(Node):
    def __init__(self):
        super().__init__("jetarm_move")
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
        """
        pairs: list[(id:int, pos:int)] with pos in 0..1000
        Sends the same command 'retries'+1 times, spacing frames to avoid overruns.
        """
        
        norm = []
        for sid, p in pairs:
            sid = int(sid); p = max(0, min(1000, int(p)))
            norm.append((sid, p))

        # Optional stagger: break into single-servo frames to reduce UART bursts
        def publish_once():
            # If many servos at once occasionally fails, publish one-by-one with tiny gaps
            for sid, p in norm:
                msg = ServosPosition()
                msg.duration = float(duration_s)
                msg.position = [ServoPosition(id=sid, position=p)]
                self.pub_set.publish(msg)
                rclpy.spin_once(self, timeout_sec=0.0)
                time.sleep(stagger_ms / 1000.0)

        for attempt in range(retries + 1):
            publish_once()
            # small gap before potential resend
            time.sleep(0.04)

        # keep node alive until motion completes
        time.sleep(max(0.3, duration_s + 0.2))

def parse_args(argv):
    dur = 0.6
    pairs = []
    warmup = False
    retries = 2
    stagger = 15
    for a in argv:
        if a.startswith("t="):
            dur = float(a.split("=",1)[1]); continue
        if a == "--warmup1":
            warmup = True; continue
        if a.startswith("--retries="):
            retries = int(a.split("=",1)[1]); continue
        if a.startswith("--stagger-ms="):
            stagger = int(a.split("=",1)[1]); continue
        sid, pos = a.split(":"); pairs.append((int(sid), int(pos)))
    return dur, pairs, warmup, retries, stagger

def main():
    os.environ.setdefault("ROS_DOMAIN_ID", ROS_DOMAIN)

    dur, pairs, warmup, retries, stagger = parse_args(sys.argv[1:])
    if not pairs:
        pairs = [(1, 500)] 

    rclpy.init()
    node = Mover()

    if not node.wait_for_subscriber(ENABLE, 5.0):
        node.get_logger().warn(f"No subscriber on {ENABLE} after 5s; continuing anyway.")
    if not node.wait_for_subscriber(SET_POS, 5.0):
        node.get_logger().warn(f"No subscriber on {SET_POS} after 5s; continuing anyway.")

    node.enable_reception(repeats=8)

    if warmup:
        for p in (520, 480):
            node.send_positions(0.25, [(1, p)], retries=1, stagger_ms=stagger)

    node.get_logger().info(f"Sending t={dur}s -> {pairs} (retries={retries}, stagger={stagger}ms)")
    node.send_positions(dur, pairs, retries=retries, stagger_ms=stagger)

    node.destroy_node()
    rclpy.shutdown()

if __name__ == "__main__":
    main()
