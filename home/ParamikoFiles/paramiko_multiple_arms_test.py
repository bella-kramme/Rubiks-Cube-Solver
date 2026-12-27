import paramiko

# Arm IPs and username & pasword
host_1 = "192.168.254.67"
host_2 = "192.168.254.64"
username = "ubuntu"
password = "ubuntu"

def exec(command, client):
    _stdin, _stdout, _stderr = client.exec_command(command)
    print(_stdout.read().decode())
    print(_stderr.read().decode())

client1 = paramiko.client.SSHClient()
client1.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client1.connect(host_1, username=username, password=password)

client2 = paramiko.client.SSHClient()
client2.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client2.connect(host_2, username=username, password=password)


"""
Edit the third line to change to whatever command you want.
The first two lines sourcing the setup.bash are necessary when using ROS2 in the program
being executed in the third line.
If you want to repeat executions you must include the first two lines each time.
"""
exec('bash -lc "source /opt/ros/humble/setup.bash && \
        source ~/ros2_ws/install/setup.bash && \
        python3 ~/ProjectCode/jetarm_move.py 3:300"', client1)
exec('bash -lc "source /opt/ros/humble/setup.bash && \
        source ~/ros2_ws/install/setup.bash && \
        python3 ~/ProjectCode/jetarm_move.py 3:300"', client2)


client1.close()
client2.close()