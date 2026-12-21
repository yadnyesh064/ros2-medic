from pathlib import Path

import pytest

from rosmedic import fixer
from rosmedic.lint import insert_deps, lint_path

PKG_XML = """<?xml version="1.0"?>
<package format="3">
  <name>my_robot</name>
  <version>0.1.0</version>
  <description>x</description>
  <maintainer email="a@b.c">me</maintainer>
  <license>MIT</license>

  <exec_depend>rclpy</exec_depend>

  <export>
    <build_type>ament_python</build_type>
  </export>
</package>
"""


@pytest.fixture
def ws(tmp_path, monkeypatch):
    monkeypatch.setenv('ROSMEDIC_HOME', str(tmp_path / 'home'))
    pkg = tmp_path / 'src' / 'my_robot'
    (pkg / 'my_robot').mkdir(parents=True)
    (pkg / 'package.xml').write_text(PKG_XML)
    (pkg / 'my_robot' / '__init__.py').write_text('')
    (pkg / 'my_robot' / 'node.py').write_text(
        'import rclpy\nfrom sensor_msgs.msg import Image\nfrom my_robot import helpers\nimport os\n')
    (pkg / 'my_robot' / 'helpers.py').write_text('import geometry_msgs.msg\n')
    return tmp_path / 'src'


def test_lint_finds_missing(ws):
    fs = lint_path(str(ws))
    assert len(fs) == 1 and fs[0].rule_id == 'PKG_MISSING_DEPEND'
    assert fs[0].context['missing'] == ['geometry_msgs', 'sensor_msgs']  # rclpy declared, os/my_robot ignored
    assert '<exec_depend>sensor_msgs</exec_depend>' in fs[0].fix.new_content


def test_cpp_include_becomes_depend(ws):
    (ws / 'my_robot' / 'src').mkdir()
    (ws / 'my_robot' / 'src' / 'a.cpp').write_text('#include <tf2_ros/buffer.h>\n#include <vector>\n')
    f = lint_path(str(ws))[0]
    assert '<depend>tf2_ros</depend>' in f.fix.new_content


def test_dry_run_changes_nothing_apply_and_undo(ws):
    xml = ws / 'my_robot' / 'package.xml'
    fs = lint_path(str(ws))
    fixer.run_fixes(fs, apply=False, out=lambda *_: None)
    assert xml.read_text() == PKG_XML
    stats = fixer.run_fixes(fs, apply=True, assume_yes=True, out=lambda *_: None)
    assert stats['applied'] == 1 and 'sensor_msgs' in xml.read_text()
    assert lint_path(str(ws)) == []          # fixed
    assert fixer.undo(out=lambda *_: None)
    assert xml.read_text() == PKG_XML        # restored byte-for-byte
    assert not fixer.undo(out=lambda *_: None)  # nothing left to undo


def test_confirmation_is_respected(ws):
    xml = ws / 'my_robot' / 'package.xml'
    fixer.run_fixes(lint_path(str(ws)), apply=True, ask=lambda _: 'n', out=lambda *_: None)
    assert xml.read_text() == PKG_XML


def test_unsafe_commands_are_refused():
    from rosmedic.models import Finding, Fix
    f = Finding('X', 'warn', fix=Fix('bad', kind='command', command=['ros2', 'topic', 'pub', '/cmd_vel']))
    lines = []
    stats = fixer.run_fixes([f], apply=True, assume_yes=True, out=lines.append)
    assert stats['skipped'] == 1 and stats['applied'] == 0


def test_insert_deps_without_existing_depends():
    xml = '<package>\n  <name>a</name>\n</package>\n'
    assert '<depend>x</depend>' in insert_deps(xml, [('depend', 'x')])
