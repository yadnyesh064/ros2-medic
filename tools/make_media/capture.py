import os
"""Capture terminal transcripts: real CLI runs (lint/fix/undo/explain) and real check
functions fed a SIMULATED robot graph (rclpy not available here)."""
import io, json, os, subprocess, sys, types, shutil
from contextlib import redirect_stdout
HERE = os.path.dirname(os.path.abspath(__file__))
S = HERE + '/_build'; os.makedirs(S, exist_ok=True)
REPO = os.path.abspath(HERE + '/../..')
sys.path.insert(0, REPO); os.environ['NO_COLOR'] = '1'
from rosmedic.checks.qos import qos_findings
from rosmedic.checks.tf import TfEdge, analyze_tf, no_path_finding
from rosmedic.checks.simtime import simtime_findings
from rosmedic.checks.env import check_env
from rosmedic.report import print_report
from rosmedic.rules import load_rules, explain

def Q(rel): return types.SimpleNamespace(reliability=types.SimpleNamespace(name=rel), durability=types.SimpleNamespace(name='VOLATILE'))
def I(n, rel): return types.SimpleNamespace(node_name=n, qos_profile=Q(rel))
class Node:
    def get_topic_names_and_types(self): return [('/scan', ['sensor_msgs/msg/LaserScan']), ('/odom', ['nav_msgs/msg/Odometry'])]
    def get_publishers_info_by_topic(self, t): return {'/scan': [I('lidar_driver', 'BEST_EFFORT')], '/odom': [I('base_controller', 'RELIABLE')]}[t]
    def get_subscriptions_info_by_topic(self, t): return {'/scan': [I('slam_toolbox', 'RELIABLE')], '/odom': [I('ekf_filter', 'RELIABLE')]}[t]

def render(fs):
    rules = load_rules(); fs = [explain(f, rules) for f in fs]
    b = io.StringIO()
    with redirect_stdout(b): print_report(fs)
    return b.getvalue().rstrip('\n')

edges = [TfEdge('map','odom'), TfEdge('odom','base_link'), TfEdge('base_link','laser_frame',static=True),
         TfEdge('base_link','camera_link',static=True), TfEdge('odom','camera_link')]
check = []
check += check_env({'ROS_DISTRO': 'humble', 'AMENT_PREFIX_PATH': '/opt/ros/humble', 'ROS_DOMAIN_ID': '150'})
check += qos_findings(Node())
check += simtime_findings({'/slam_toolbox': True, '/lidar_driver': False}, clock_published=True)
check += analyze_tf(edges)
scenes = {}
scenes['check'] = {'cmd': 'ros2 medic check', 'out': render(check), 'simulated': True}
tf_edges = [TfEdge('map','odom'), TfEdge('odom','base_link'), TfEdge('base_link','laser_frame',static=True)]
scenes['tf'] = {'cmd': 'ros2 medic tf base_link laser_frmae', 'out': render([no_path_finding(tf_edges, 'base_link', 'laser_frmae')]), 'simulated': True}

def run(args, env_extra=None, cwd=None):
    env = {**os.environ, 'PYTHONPATH': REPO, 'ROSMEDIC_HOME': S + '/home2', 'NO_COLOR': '1', **(env_extra or {})}
    return subprocess.run([sys.executable, '-m', 'rosmedic'] + args, cwd=cwd, env=env, capture_output=True, text=True).stdout.rstrip('\n')
shutil.rmtree(S + '/home2', ignore_errors=True)
ws = S + '/ws2'; shutil.rmtree(ws, ignore_errors=True); shutil.copytree(HERE + '/sample_ws', ws + '/my_robot')
# make sure package.xml is in original state
scenes['lint'] = {'cmd': 'ros2 medic lint my_robot', 'out': run(['lint', 'my_robot'], cwd=ws), 'simulated': False}
d = run(['lint', 'my_robot', '--fix'], cwd=ws)
scenes['fix'] = {'cmd': 'ros2 medic lint my_robot --fix', 'out': d[d.index('── ['):], 'simulated': False}
a = run(['lint', 'my_robot', '--fix', '--apply', '-y'], cwd=ws)
scenes['apply'] = {'cmd': 'ros2 medic lint my_robot --fix --apply -y', 'out': a[a.index('    ✔ applied'):].replace(S + '/home2', '~/.rosmedic'), 'simulated': False}
scenes['relint'] = {'cmd': 'ros2 medic lint my_robot', 'out': run(['lint', 'my_robot'], cwd=ws), 'simulated': False}
u = run(['undo'], cwd=ws).replace(ws + '/', '')
scenes['undo'] = {'cmd': 'ros2 medic undo', 'out': u, 'simulated': False}
scenes['explain'] = {'cmd': 'ros2 medic explain QOS_RELIABILITY_MISMATCH', 'out': run(['explain', 'QOS_RELIABILITY_MISMATCH']), 'simulated': False}
json.dump(scenes, open(S + '/scenes.json', 'w'), indent=1, ensure_ascii=False)
for k, v in scenes.items(): print('=====', k, '$', v['cmd']); print(v['out'])
