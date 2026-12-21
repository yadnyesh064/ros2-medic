from rosmedic.checks.tf import TfEdge, analyze_tf, no_path_finding, tf_path


def ids(fs):
    return {f.rule_id for f in fs}


def test_clean_tree():
    e = [TfEdge('map', 'odom'), TfEdge('odom', 'base_link'), TfEdge('base_link', 'laser', static=True)]
    assert analyze_tf(e) == []


def test_multiple_parents():
    e = [TfEdge('a', 'c'), TfEdge('b', 'c')]
    assert 'TF_MULTIPLE_PARENTS' in ids(analyze_tf(e))


def test_loop():
    e = [TfEdge('a', 'b'), TfEdge('b', 'c'), TfEdge('c', 'a')]
    assert 'TF_LOOP' in ids(analyze_tf(e))


def test_multiple_roots():
    e = [TfEdge('map', 'odom'), TfEdge('x', 'y')]
    assert 'TF_MULTIPLE_ROOTS' in ids(analyze_tf(e))


def test_stale():
    e = [TfEdge('a', 'b', stamp=100.0), TfEdge('b', 'c', stamp=90.0)]
    assert 'TF_STALE' in ids(analyze_tf(e))


def test_path_and_no_path():
    e = [TfEdge('map', 'odom'), TfEdge('odom', 'base'), TfEdge('x', 'y')]
    assert tf_path(e, 'map', 'base') == ['map', 'odom', 'base']
    assert tf_path(e, 'map', 'y') is None
    f = no_path_finding(e, 'map', 'y')
    assert 'static_transform_publisher' in f.fix.advice


def test_missing_frame_suggests_typo_fix():
    e = [TfEdge('map', 'odom'), TfEdge('odom', 'base_link')]
    f = no_path_finding(e, 'map', 'base_lnk')
    assert 'base_link' in f.detail
