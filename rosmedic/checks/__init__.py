"""Check registry. Third parties can add checks via the `rosmedic.checks` entry-point group."""
from typing import Callable, Dict, Tuple

_REGISTRY: Dict[str, Tuple[Callable, bool]] = {}
ORDER = ['env', 'topics', 'qos', 'simtime', 'tf']


def register(name: str, needs_ros: bool = True):
    def deco(fn):
        _REGISTRY[name] = (fn, needs_ros)
        return fn
    return deco


def get_checks() -> Dict[str, Tuple[Callable, bool]]:
    from rosmedic.checks import env, qos, simtime, tf, topics  # noqa: F401
    reg = dict(_REGISTRY)
    try:
        from importlib.metadata import entry_points
        try:
            eps = entry_points(group='rosmedic.checks')
        except TypeError:  # Python < 3.10
            eps = entry_points().get('rosmedic.checks', [])
        for ep in eps:
            try:
                reg[ep.name] = (ep.load(), True)
            except Exception:  # a broken plugin must never break the tool
                pass
    except Exception:
        pass
    return reg
