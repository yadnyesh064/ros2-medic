"""`ros2 medic bundle`: one tar.gz with everything needed for a good bug report.
Only ROS-related environment variables are included (no secrets / tokens)."""
import json
import os
import platform
import signal
import subprocess
import tarfile
import tempfile
import time
from pathlib import Path
from typing import List, Optional

ENV_PREFIXES = ('ROS', 'RMW', 'AMENT', 'COLCON', 'CMAKE_PREFIX', 'FASTRTPS', 'FASTDDS',
                'CYCLONEDDS', 'ZENOH', 'LD_LIBRARY_PATH', 'PYTHONPATH', 'PATH')


def _run(cmd, timeout=20) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout + (('\n[stderr]\n' + r.stderr) if r.stderr.strip() else '')).strip()
    except Exception as e:
        return f'<failed: {type(e).__name__}: {e}>'


def _record_bag(out_dir: Path, seconds: float) -> str:
    p = subprocess.Popen(['ros2', 'bag', 'record', '-a', '-o', str(out_dir / 'bag')],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(seconds)
    p.send_signal(signal.SIGINT)
    try:
        p.wait(timeout=15)
    except subprocess.TimeoutExpired:
        p.kill()
    return 'bag/'


def make_bundle(out: Optional[str] = None, bag_seconds: float = 0, findings: Optional[List] = None) -> Path:
    stamp = time.strftime('%Y%m%d-%H%M%S')
    out_path = Path(out or f'rosmedic-bundle-{stamp}.tar.gz').resolve()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / f'rosmedic-bundle-{stamp}'
        root.mkdir()
        env = {k: v for k, v in sorted(os.environ.items()) if k.startswith(ENV_PREFIXES)}
        (root / 'env.txt').write_text('\n'.join(f'{k}={v}' for k, v in env.items()))
        (root / 'system.txt').write_text(
            f'{platform.platform()}\npython {platform.python_version()}\n'
            + _run(['bash', '-c', 'cat /etc/os-release 2>/dev/null']))
        (root / 'nodes.txt').write_text(_run(['ros2', 'node', 'list']))
        (root / 'topics.txt').write_text(_run(['ros2', 'topic', 'list', '-t']))
        (root / 'doctor.txt').write_text(_run(['ros2', 'doctor', '--report'], timeout=40))
        (root / 'ros_packages.txt').write_text(_run(['ros2', 'pkg', 'list']))
        (root / 'apt_ros_versions.txt').write_text(
            _run(['bash', '-c', 'apt list --installed 2>/dev/null | grep -i "ros-"']))
        if findings is not None:
            (root / 'findings.json').write_text(json.dumps([f.to_dict() for f in findings], indent=2))
        log_root = Path(os.environ.get('ROS_LOG_DIR', Path.home() / '.ros' / 'log'))
        latest = log_root / 'latest'
        if latest.is_dir():
            logs = root / 'logs'
            logs.mkdir()
            for f in sorted(latest.glob('*.log'))[:50]:
                data = f.read_bytes()[-200_000:]  # last 200 KB per file
                (logs / f.name).write_bytes(data)
        if bag_seconds > 0:
            _record_bag(root, bag_seconds)
        with tarfile.open(out_path, 'w:gz') as tar:
            tar.add(root, arcname=root.name)
    return out_path
