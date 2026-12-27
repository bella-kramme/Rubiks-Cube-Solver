import paramiko
import threading
import time


def run_command_realtime(client, command, label):
    """
    Runs a remote command and streams output in real time.
    Each line is prefixed with the client label.
    """
    transport = client.get_transport()
    channel = transport.open_session()
    channel.get_pty()                          # needed for real-time output
    channel.exec_command(command)

    # Loop until command finishes
    while True:
        if channel.recv_ready():
            out = channel.recv(1024).decode(errors="ignore")
            for line in out.splitlines():
                print(f"[{label}][STDOUT] {line}")

        if channel.recv_stderr_ready():
            err = channel.recv_stderr(1024).decode(errors="ignore")
            for line in err.splitlines():
                print(f"[{label}][STDERR] {line}")

        if channel.exit_status_ready():
            break

        time.sleep(0.05)

    exitcode = channel.recv_exit_status()
    print(f"[{label}] Command finished with exit code {exitcode}")


# Arm IPs and username & pasword
host_1 = "192.168.254.67"
host_2 = "192.168.254.64"
username = "ubuntu"
password = "ubuntu"

def make_client(host):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(host, username=username, password=password)
    return c

def main():

    client1 = make_client(host_1)
    client2 = make_client(host_2)


    cmd1 = '''bash -lc "
    source /opt/ros/humble/setup.bash &&
    source ~/ros2_ws/install/setup.bash &&
    python3 ~/ProjectCode/rgb_out2/pick_up_cube_pictures_sequence.py
    "'''

    cmd2 = '''bash -lc "
    source /opt/ros/humble/setup.bash &&
    source ~/ros2_ws/install/setup.bash &&
    python3 ~/ProjectCode/arm2wMovement.py
    "'''

    cmd3 = '''bash -lc "
    source /opt/ros/humble/setup.bash &&
    source ~/ros2_ws/install/setup.bash &&
    python3 ~/ProjectCode/predict_cube_face_color.py
    "'''



    # ======================================================
    #              START THREADS (PARALLEL)
    # ======================================================
    t1 = threading.Thread(target=run_command_realtime, args=(client1, cmd1, "CLIENT1"))
    t2 = threading.Thread(target=run_command_realtime, args=(client2, cmd2, "CLIENT2"))
    t3 = threading.Thread(target=run_command_realtime, args=(client2, cmd3, "CLIENT2-COLORPREDICT"))

    t1.start()
    t2.start()

    # Wait for both to finish
    t1.join()
    t2.join()

    # Start color prediction after movement and image capture are done
    t3.start()
    t3.join()



    client1.close()
    client2.close()

if __name__ == "__main__":
    main()
