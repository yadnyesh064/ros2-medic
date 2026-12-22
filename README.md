<div align="center">

<img src="assets/hero.png" alt="ros2-medic: find out why your ROS 2 robot is silent, then fix it safely" width="100%">

<br>

[![CI](https://github.com/yadnyesh064/ros2-medic/actions/workflows/ci.yml/badge.svg)](https://github.com/yadnyesh064/ros2-medic/actions)
![ROS 2](https://img.shields.io/badge/ROS%202-Humble%20%7C%20Jazzy-22314E?logo=ros&logoColor=white)
![Auto-fix](https://img.shields.io/badge/auto--fix-dry--run%20%2B%20undo-2dd4bf)
![License](https://img.shields.io/badge/license-MIT-green)

**`ros2 medic` finds, explains and *fixes* the ROS 2 problems that normally cost you hours.**

[Demo](#-demo) · [Install](#-install) · [What it detects](#-what-it-detects) · [How it works](#-how-it-works) · [Auto-fix safety](#-auto-fix-safety) · [Extend](#-extend-it) · [Roadmap](#-roadmap)

</div>

---

## 🎬 Demo

<div align="center">

<a href="assets/demo.mp4"><img src="assets/demo.gif" alt="ros2-medic demo: check, tf typo suggestion, lint fix with dry run, apply and undo" width="860"></a>

<sub>40-second walkthrough · <a href="assets/demo.mp4">watch the MP4</a> · the replay is rendered from the tool's real output (see <a href="#-about-the-pictures">about the pictures</a>)</sub>

</div>

## 🤔 Why

ROS 2 fails **silently**. Two nodes with incompatible QoS just don't talk. A typo in a frame
name gives no error. Your package builds on your laptop and breaks in CI because `package.xml`
is missing a dependency. `ros2 doctor` checks your install; **ros2-medic checks your running
system and your code, and can repair what it finds.**

## 📸 See it work

<table>
<tr>
<td width="50%" valign="top">

**One command, every silent failure**

`ros2 medic check` reports QoS, TF, sim-time and environment problems with the cause and the fix.

<a href="assets/check.png"><img src="assets/check.png" alt="ros2 medic check output"></a>

</td>
<td width="50%" valign="top">

**Typos get a "did you mean?"**

`ros2 medic tf` tells you which frame is missing and suggests the one you probably meant.

<a href="assets/tf.png"><img src="assets/tf.png" alt="ros2 medic tf output with did-you-mean suggestion"></a>

<br>

**Every rule explains itself**

`ros2 medic explain RULE_ID` prints the cause, the fix and a docs link.

<a href="assets/explain.png"><img src="assets/explain.png" alt="ros2 medic explain output"></a>

</td>
</tr>
</table>

### Preview, apply, undo

Fixes are a **dry run by default**. You see the exact diff, apply it with a backup, and can undo it in one command.

<div align="center">
<a href="assets/lint-fix-undo.png"><img src="assets/lint-fix-undo.png" alt="lint, dry-run diff, apply and undo" width="860"></a>
</div>

## 🧠 How it works

<div align="center">
<img src="assets/how-it-works.png" alt="Pipeline: observe the system, run checks, explain with YAML rules, report, safe fixer" width="100%">
</div>

## 📦 Install

```bash
cd ~/ros2_ws/src
git clone https://github.com/yadnyesh064/ros2-medic.git
cd .. && rosdep install --from-paths src -y --ignore-src
colcon build --packages-select rosmedic && source install/setup.bash
```

## ⚡ 30-second tour

```bash
ros2 medic check                       # health report of the live system
ros2 medic qos /scan                   # why is /scan not delivering data?
ros2 medic tf map base_link            # why can't I transform this?
ros2 medic lint ./src                  # find undeclared dependencies (no running ROS needed)
ros2 medic fix --path ./src            # preview auto-fixes (dry run, changes nothing)
ros2 medic fix --path ./src --apply    # apply them (backed up)
ros2 medic undo                        # revert the last applied fixes
ros2 medic rules                       # list every rule it knows
ros2 medic explain QOS_RELIABILITY_MISMATCH
ros2 medic bundle --bag 30             # bug-report archive: graph, env, logs, 30 s bag
```

## 🔍 What it detects

| Area | Problem | Fix |
|---|---|---|
| **QoS** | Reliability / durability mismatch (silent no-data) | Exact code change for Python + C++ (you choose the side) |
| **Topics** | Subscriber with no publisher, *"did you mean /scan?"*, type mismatch, silent topics (`--sample`) | Remap command |
| **TF** | Multiple parents, loops, disconnected trees, lagging stamps, no path A→B | Static-transform command |
| **Sim time** | Mixed `use_sim_time`; `use_sim_time:=true` with no `/clock` | **Auto-fix** via `ros2 param set` (undoable) |
| **Environment** | Not sourced, bad `ROS_DOMAIN_ID`, localhost-only discovery | Exact `export` line |
| **Packages** | Imports / `#include`s missing from `package.xml` | **Auto-fix** (file edit, undoable) |

## 🛡️ Auto-fix safety

| | |
|---|---|
| 🧪 **Dry run by default** | Nothing changes without `--apply` (plus a confirmation, or `-y`). |
| 💾 **Every change is backed up** | Saved in `~/.rosmedic/backups`; `ros2 medic undo` restores it exactly. |
| 🔒 **Allow-listed commands only** | Currently `ros2 param set`. Anything that could move a robot is never run. |
| 🧭 **Judgement calls stay yours** | Code, hardware and network problems get suggestions, not edits. |

## 🧩 Extend it (contributions welcome!)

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

## 🚦 CI usage

`ros2 medic check --json` exits non-zero on errors, so you can gate a launch test or a pipeline on it.
`ros2 medic lint ./src` needs no running ROS and is fast enough for pre-commit.

## 🗺️ Roadmap

- [ ] Rolling "black box" bag that auto-saves on a `/diagnostics` ERROR or node crash
- [ ] Topic-rate / jitter / latency monitor (`ros2 medic watch`)
- [ ] Launch-file and parameter linter (undeclared params, wrong types)
- [ ] DDS / multicast network diagnostics across machines
- [ ] Mock sensors and package templates
- [ ] Web dashboard (Foxglove layout)

## 🖼️ About the pictures

Being upfront about where the visuals come from:

| Picture | Source |
|---|---|
| `lint-fix-undo.png`, `explain.png`, the lint / fix / undo part of the demo | **Real runs** of the CLI on a small sample package (`package.xml` missing `geometry_msgs`, `sensor_msgs`, `tf2_ros`, `launch_ros`). |
| `check.png`, `tf.png`, the first two chapters of the demo | The **real check code and report printer**, fed a **simulated robot graph**. They are labelled *simulated robot graph*. They are not a recording of a live robot. |
| `hero.png`, `how-it-works.png` | Original illustrations. |

The images and videos are rebuilt by scripts in [`tools/make_media`](tools/make_media), so they can be regenerated after the output format changes.

## 📌 Status

Early (v0.1). The detection logic, linter and fixer are unit-tested. The runtime checks use the
standard `rclpy` graph APIs and were written for Humble/Jazzy, but **have not yet been verified on a live robot**.
Please report anything odd on your robot via an issue and attach `ros2 medic bundle`.

## 📄 License

MIT. Built by [Yadnyesh Pardeshi](https://github.com/yadnyesh064).
