from rosmedic.checks import register
from rosmedic.models import ERROR, WARN, Finding, Fix


def _fix(node, value, old):
    return Fix(f'ros2 param set {node} use_sim_time {value}', kind='command',
               command=['ros2', 'param', 'set', node, 'use_sim_time', value],
               undo_command=['ros2', 'param', 'set', node, 'use_sim_time', old])


def simtime_findings(nodes, clock_published):
    """nodes: {full_node_name: True/False/None(unknown)}."""
    known = {n: v for n, v in nodes.items() if v is not None}
    findings = []
    if clock_published and any(known.values()) and not all(known.values()):
        for n, v in sorted(known.items()):
            if not v:
                findings.append(Finding(
                    'SIMTIME_MISMATCH', WARN,
                    detail=f'{n} uses wall time while other nodes use /clock.',
                    fix=_fix(n, 'true', 'false'), context={'node': n}))
    if not clock_published:
        for n, v in sorted(known.items()):
            if v:
                findings.append(Finding(
                    'SIMTIME_NO_CLOCK', ERROR,
                    detail=f'{n} has use_sim_time=true but nothing publishes /clock.',
                    fix=_fix(n, 'false', 'true'), context={'node': n}))
    return findings


def _full(name, ns):
    return (ns.rstrip('/') + '/' + name) if ns != '/' else '/' + name


@register('simtime')
def check(ctx):
    import rclpy
    from rcl_interfaces.srv import GetParameters
    node = ctx.node
    nodes = {}
    for name, ns in node.get_node_names_and_namespaces():
        full = _full(name, ns)
        if name.startswith(('_ros2cli', 'rosmedic', '_rosmedic')):
            continue
        cli = node.create_client(GetParameters, f'{full}/get_parameters')
        value = None
        if cli.wait_for_service(timeout_sec=0.5):
            req = GetParameters.Request()
            req.names = ['use_sim_time']
            fut = cli.call_async(req)
            rclpy.spin_until_future_complete(node, fut, timeout_sec=1.0)
            if fut.done() and fut.result() and fut.result().values:
                v = fut.result().values[0]
                if v.type == 1:  # PARAMETER_BOOL
                    value = v.bool_value
        node.destroy_client(cli)
        nodes[full] = value
    clock = bool(node.get_publishers_info_by_topic('/clock'))
    return simtime_findings(nodes, clock)
