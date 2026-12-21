from rosmedic.checks.env import check_env
from rosmedic.checks.qos import compare
from rosmedic.checks.simtime import simtime_findings
from rosmedic.checks.topics import suggest_topics


def test_qos_reliability():
    assert compare({'reliability': 'BEST_EFFORT'}, {'reliability': 'RELIABLE'}) == ['QOS_RELIABILITY_MISMATCH']
    assert compare({'reliability': 'RELIABLE'}, {'reliability': 'BEST_EFFORT'}) == []


def test_qos_durability_and_unknown():
    assert compare({'durability': 'VOLATILE'}, {'durability': 'TRANSIENT_LOCAL'}) == ['QOS_DURABILITY_MISMATCH']
    assert compare({'reliability': 'UNKNOWN'}, {'reliability': 'RELIABLE'}) == []


def test_simtime_mismatch_has_undoable_fix():
    f = simtime_findings({'/a': True, '/b': False}, clock_published=True)
    assert [x.rule_id for x in f] == ['SIMTIME_MISMATCH']
    assert f[0].fix.command == ['ros2', 'param', 'set', '/b', 'use_sim_time', 'true']
    assert f[0].fix.undo_command[-1] == 'false'


def test_simtime_no_clock():
    f = simtime_findings({'/a': True, '/b': True}, clock_published=False)
    assert {x.rule_id for x in f} == {'SIMTIME_NO_CLOCK'} and len(f) == 2


def test_simtime_all_wall_time_is_fine():
    assert simtime_findings({'/a': False}, clock_published=True) == []


def test_env():
    ok = {'ROS_DISTRO': 'humble', 'AMENT_PREFIX_PATH': '/opt/ros/humble'}
    assert check_env(ok) == []
    assert [f.rule_id for f in check_env({})] == ['ENV_NOT_SOURCED']
    assert 'ENV_DOMAIN_ID_INVALID' in [f.rule_id for f in check_env({**ok, 'ROS_DOMAIN_ID': 'abc'})]
    assert 'ENV_DOMAIN_ID_RANGE' in [f.rule_id for f in check_env({**ok, 'ROS_DOMAIN_ID': '150'})]


def test_suggest_topics():
    assert suggest_topics('/scna', ['/scan', '/odom']) == ['/scan']
    assert suggest_topics('/robot1/scan', ['/scan', '/odom']) == ['/scan']
    assert suggest_topics('/x', ['/odom']) == []
