import paramiko

# Arm IP & username & password
host = "192.168.254.67"
username = "ubuntu"
password = "ubuntu"

def exec(command):
    _stdin, _stdout,_stderr = client.exec_command(command)
    print(_stdout.read().decode())
    print(_stderr.read().decode())

client = paramiko.client.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(host, username=username, password=password)

# example execution
exec('bash -lc "source /opt/ros/humble/setup.bash && \
        source ~/ros2_ws/install/setup.bash && \
        python3 ~/ProjectCode/jetarm_move.py 3:300"')

client.close()
