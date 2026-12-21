# Contributing

The easiest contribution is a **rule**: see `rosmedic/rules/core.yaml`. If you lost an hour to a ROS 2
problem, add it so nobody else does.

## Dev setup
```bash
python3 -m pytest -q          # pure-Python tests, no ROS needed
colcon build --packages-select rosmedic && colcon test --packages-select rosmedic
```
## Guidelines
- Keep detection logic in pure functions (see `analyze_tf`, `compare`) so it can be tested without ROS.
- Every new `rule_id` used in code needs an entry in `rules/*.yaml` (a test enforces it).
- Auto-fixes must be reversible and must never run commands that move hardware.
