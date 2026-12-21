<div align="center">

# 🩺 ros2-medic

**`ros2 medic` finds, explains, and *fixes* the ROS 2 problems that normally cost you hours.**

No data on your topic? Missing transform? `sim_time` mismatch? Undeclared dependency?
Run one command and get the cause, the fix, and (for config problems) an **undoable auto-fix**.

[![CI](https://github.com/yadnyesh064/ros2-medic/actions/workflows/ci.yml/badge.svg)](https://github.com/yadnyesh064/ros2-medic/actions)
![ROS 2](https://img.shields.io/badge/ROS%202-Humble%20%7C%20Jazzy-22314E)
![License](https://img.shields.io/badge/license-MIT-green)

</div>

<!-- Add your demo GIF here: record docs/demo.tape with https://github.com/charmbracelet/vhs -->
<!-- ![demo](docs/demo.gif) -->

## Why

ROS 2 fails **silently**. Two nodes with incompatible QoS just... don't talk. A typo in a
topic name gives no error. Your package builds on your laptop and breaks in CI because
`package.xml` is missing a dependency. `ros2 doctor` checks your install; **ros2-medic checks
your running system and your code, and can repair what it finds.**

## Install

```bash
cd ~/ros2_ws/src
git clone https://github.com/yadnyesh064/ros2-medic.git
cd .. && rosdep install --from-paths src -y --ignore-src
colcon build --packages-select rosmedic && source install/setup.bash
```

## 30-second tour

```bash
ros2 medic check              # health report of the live system
ros2 medic qos /scan          # why is /scan not delivering data?
ros2 medic tf map base_link   # why can't I transform this?
ros2 medic fix --path ./src   # preview auto-fixes (dry run, changes nothing)
ros2 medic fix --path ./src --apply   # apply them (backed up)
ros2 medic undo               # revert the last applied fixes
ros2 medic bundle --bag 30    # bug-report archive: graph, env, logs, 30 s bag
```

Real output (from the included linter):

```text
▲ [PKG_MISSING_DEPEND] package.xml is missing dependencies that the code uses
    my_robot/package.xml: missing geometry_msgs, sensor_msgs
    why: The code imports/includes ROS packages that are not declared. It builds on your machine but breaks in CI...
    → auto-fix available: Add geometry_msgs, sensor_msgs to package.xml

── [PKG_MISSING_DEPEND] Add geometry_msgs, sensor_msgs to package.xml
   <exec_depend>rclpy</exec_depend>
+  <exec_depend>geometry_msgs</exec_depend>
+  <exec_depend>sensor_msgs</exec_depend>

Dry run only. Re-run with --apply to make these changes (undo anytime with `ros2 medic undo`).
```

## What it detects

| Area | Problem | Fix |
|---|---|---|
| **QoS** | Reliability / durability mismatch (silent no-data) | Exact code change for Python + C++ (you choose the side) |
| **Topics** | Subscriber with no publisher, *"did you mean /scan?"*, type mismatch, silent topics (`--sample`) | Remap command |
| **TF** | Multiple parents, loops, disconnected trees, lagging stamps, no path A→B | Static-transform command |
| **Sim time** | Mixed `use_sim_time`; `use_sim_time:=true` with no `/clock` | **Auto-fix** via `ros2 param set` (undoable) |
| **Environment** | Not sourced, bad `ROS_DOMAIN_ID`, localhost-only discovery | Exact `export` line |
| **Packages** | Imports / `#include`s missing from `package.xml` | **Auto-fix** (file edit, undoable) |

## Auto-fix safety

1. **Dry run by default.** Nothing changes without `--apply` (plus a confirmation, or `-y`).
2. **Every change is backed up** in `~/.rosmedic/backups`; `ros2 medic undo` restores it exactly.
3. **Allow-listed commands only** (currently `ros2 param set`). Anything that could move a robot is never run.
4. **Code, hardware and network problems get suggestions, not edits.**

## Extend it (contributions welcome!)

**Add knowledge, no Python needed**: edit `rosmedic/rules/*.yaml`:

```yaml
- id: MY_RULE
  title: Short symptom
  cause: Why it happens
  fix: What to do
```

**Add a check**: any package can register one via an entry point:

```python
# my_pkg/checks.py
from rosmedic.models import Finding, WARN

def check(ctx):                      # ctx.node is a ready rclpy node
    return [Finding('MY_RULE', WARN, detail='something odd on /foo')]

# setup.py -> entry_points={'rosmedic.checks': ['my_check = my_pkg.checks:check']}
```

Set `ROSMEDIC_RULES_DIR` to load your team's private rules too.

## CI usage

`ros2 medic check --json` exits non-zero on errors, so you can gate a launch test or a pipeline on it.
`ros2 medic lint ./src` needs no running ROS and is fast enough for pre-commit.

## Roadmap

- [ ] Rolling "black box" bag that auto-saves on a `/diagnostics` ERROR or node crash
- [ ] Topic-rate / jitter / latency monitor (`ros2 medic watch`)
- [ ] Launch-file and parameter linter (undeclared params, wrong types)
- [ ] DDS / multicast network diagnostics across machines
- [ ] Mock sensors and package templates
- [ ] Web dashboard (Foxglove layout)

## Status

Early (v0.1). The detection logic, linter and fixer are unit-tested; runtime checks use the
standard `rclpy` graph APIs and have been written for Humble/Jazzy. Please report anything odd on
your robot via an issue and attach `ros2 medic bundle`.

## License

MIT
