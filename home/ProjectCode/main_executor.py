import paramiko
from arm_movement_instructions import *

# Arm IPs and username & pasword
host_1 = "192.168.254.67"
host_2 = "192.168.254.64"
username = "ubuntu"
password = "ubuntu"
global stdout_result


def exec_initial(command, client):
    global stdout_result
    _stdin, _stdout, _stderr = client.exec_command(command)
    print(_stdout.read().decode())
    stdout_result = _stdout.read().decode()
    print(_stderr.read().decode())
    
def exec(command, client):
    _stdin, _stdout, _stderr = client.exec_command(command)
    print(_stdout.read().decode())
    print(_stderr.read().decode())
    
def parse_kociemba_output(stdout):
    """
    Takes the _stdout output given by exec containing all logs for pick_up_cube_pictures_sequence and predict_cube_face_color,
    as well as the kociemba string output given by predict_cube_face_color, and parses that output to get only the long string
    representing the solver algorithm given by the kociemba algorithm.
    """
    sequence_identification_phrase = "Solved Kociemba sequence"
    index = stdout.find(sequence_identification_phrase)
    
    # slices _stdout to the Kociemba sequence until end of string.
    return stdout[(index + len(sequence_identification_phrase)):]

def instruct_arms(solver_alg):
    """
    Takes the parsed kociemba solver string and calls U, D', R2, etc. functions given that sequenced order.
    Functions taken from arm_movement_instructions.py.
    """
    i = 0
    while i < len(solver_alg):
        if solver_alg[i+1] != '\'2':
            # It's just a regular U, D, L, R, etc. Call U, R, etc.
            match solver_alg[i]:
                case 'U':
                    U()
                case 'D':
                    D()
                case 'F':
                    F()
                case 'B':
                    B()
                case 'R':
                    R()
                case 'L':
                    L()
                case _:
                    print('Error: Unsupported move in solver sequence.')
                    
        elif solver_alg[i+1] == '\'':
            # call U', R', etc.
            match solver_alg[i]:
                case 'U':
                    Uprime()
                case 'D':
                    Dprime()
                case 'F':
                    Fprime()
                case 'B':
                    Bprime()
                case 'R':
                    Rprime()
                case 'L':
                    Lprime()
                case _:
                    print('Error: Unsupported move in solver sequence.')
            i = i + 1     # make sure next index is not "'"
    
        elif solver_alg[i+1] == '2':
            # it's U2, R2
            match solver_alg[i]:
                case 'U':
                    U2()
                case 'D':
                    D2()
                case 'F':
                    F2()
                case 'B':
                    B2()
                case 'R':
                    R2()
                case 'L':
                    L2()
                case _:
                    print('Error: Unsupported move in solver sequence.')
            i = i + 1     # make sure next index is not "2"
        i = i + 1
        
    print('Solver sequence has finished.')


client1 = paramiko.client.SSHClient()
client1.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client1.connect(host_1, username=username, password=password)

client2 = paramiko.client.SSHClient()
client2.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client2.connect(host_2, username=username, password=password)

exec_initial('bash -lc "source /opt/ros/humble/setup.bash && \
        source ~/ros2_ws/install/setup.bash && \
        python3 ~/ProjectCode/pick_up_cube_pictures_sequence.py \
        python3 ~/ProjectCode/predict_cube_face_color.py \
        ', client1)

solver_alg = parse_kociemba_output(stdout_result)
instruct_arms(solver_alg)

client1.close()
client2.close()
