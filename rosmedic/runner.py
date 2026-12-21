import time
from typing import List, Optional

from rosmedic.checks import ORDER, get_checks
from rosmedic.models import ERROR, WARN, Finding
from rosmedic.rules import explain, load_rules


class RosUnavailable(Exception):
    pass


class Context:
    """Lazily creates one rclpy node shared by all checks."""

    def __init__(self, sample: float = 0.0, tf_seconds: float = 3.0, discovery: float = 1.5):
        self.sample, self.tf_seconds, self.discovery = sample, tf_seconds, discovery
        self._node = None
        self._rclpy = None

    @property
    def node(self):
        if self._node is None:
            try:
                import rclpy
            except ImportError as e:
                raise RosUnavailable(f'cannot import rclpy ({e}). Did you source ROS 2?')
            if not rclpy.ok():
                rclpy.init(args=[])
            self._rclpy = rclpy
            self._node = rclpy.create_node('rosmedic', enable_rosout=False,
                                           start_parameter_services=False)
            self.spin_for(self.discovery)  # let DDS discovery populate the graph
        return self._node

    def spin_for(self, seconds: float):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self._rclpy.spin_once(self._node, timeout_sec=0.1)

    def close(self):
        if self._node is not None:
            self._node.destroy_node()
            if self._rclpy.ok():
                self._rclpy.shutdown()
            self._node = None


def run_checks(ctx: Context, only: Optional[List[str]] = None) -> List[Finding]:
    reg = get_checks()
    if only:
        unknown = set(only) - set(reg)
        if unknown:
            raise ValueError(f'unknown check(s): {", ".join(sorted(unknown))}. Available: {", ".join(sorted(reg))}')
    names = [n for n in ORDER if n in reg] + sorted(n for n in reg if n not in ORDER)
    findings, ros_ok = [], True
    for n in names:
        if only and n not in only:
            continue
        fn, needs_ros = reg[n]
        if needs_ros and not ros_ok:
            continue
        try:
            findings += fn(ctx) or []
        except RosUnavailable as e:
            ros_ok = False
            if not any(f.rule_id == 'ENV_NOT_SOURCED' for f in findings):
                findings.append(Finding('ENV_NOT_SOURCED', ERROR, detail=str(e)))
        except Exception as e:  # never let one check kill the report
            findings.append(Finding('CHECK_ERROR', WARN, detail=f'{n}: {type(e).__name__}: {e}'))
    rules = load_rules()
    return [explain(f, rules) for f in findings]
