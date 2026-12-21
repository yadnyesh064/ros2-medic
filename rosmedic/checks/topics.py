import difflib

from rosmedic.checks import register
from rosmedic.models import ERROR, INFO, WARN, Finding, Fix

SKIP_TOPICS = {'/rosout', '/parameter_events', '/clock', '/tf', '/tf_static'}


def _internal(name):
    return name.startswith(('_ros2cli', 'rosmedic', '_rosmedic', 'transform_listener_impl'))


def suggest_topics(wanted, candidates, limit=3):
    """'Did you mean...?' for topic and frame names."""
    base = wanted.rsplit('/', 1)[-1]
    scored = []
    for c in candidates:
        if c == wanted:
            continue
        r = difflib.SequenceMatcher(None, wanted, c).ratio()
        if c.rsplit('/', 1)[-1] == base:
            r = max(r, 0.9)
        if r >= 0.6:
            scored.append((r, c))
    return [c for _, c in sorted(scored, key=lambda x: (-x[0], x[1]))[:limit]]


def sample_silent(ctx, types, topics):
    from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
    from rosidl_runtime_py.utilities import get_message
    qos = QoSProfile(depth=1, history=HistoryPolicy.KEEP_LAST, reliability=ReliabilityPolicy.BEST_EFFORT)
    counts, subs = {}, []
    for t in topics:
        try:
            cls = get_message(types[t][0])
        except Exception:
            continue
        counts[t] = 0
        subs.append(ctx.node.create_subscription(
            cls, t, (lambda _m, t=t: counts.__setitem__(t, counts[t] + 1)), qos))
    ctx.spin_for(ctx.sample)
    for s in subs:
        ctx.node.destroy_subscription(s)
    return sorted(t for t, c in counts.items() if c == 0)


@register('topics')
def check(ctx):
    node = ctx.node
    types = dict(node.get_topic_names_and_types())
    pubs_by, subs_by = {}, {}
    for t in types:
        if t in SKIP_TOPICS or t.startswith('/_'):
            continue
        pubs_by[t] = [i for i in node.get_publishers_info_by_topic(t) if not _internal(i.node_name)]
        subs_by[t] = [i for i in node.get_subscriptions_info_by_topic(t) if not _internal(i.node_name)]
    live = [t for t, p in pubs_by.items() if p]
    findings = []
    for t in sorted(pubs_by):
        pubs, subs = pubs_by[t], subs_by[t]
        seen_types = {i.topic_type for i in pubs + subs}
        if len(seen_types) > 1:
            findings.append(Finding(
                'TOPIC_TYPE_MISMATCH', ERROR,
                detail=f'{t} is used with types: {", ".join(sorted(seen_types))}',
                fix=Fix('Use one message type on both sides',
                        advice='Check which node uses the wrong type: ros2 topic info -v ' + t)))
        if subs and not pubs:
            stype = subs[0].topic_type
            cands = [c for c in live if any(i.topic_type == stype for i in pubs_by[c])]
            sug = suggest_topics(t, cands)
            who = ', '.join(sorted({s.node_name for s in subs}))
            detail = f'{who} subscribe(s) to {t} [{stype}] but nobody publishes it.'
            if sug:
                detail += f' Did you mean: {", ".join(sug)}?'
                advice = (f'Remap at launch:\n  ros2 run <pkg> <exe> --ros-args -r {t}:={sug[0]}\n'
                          f'or in a launch file:\n  remappings=[("{t}", "{sug[0]}")]')
            else:
                advice = 'Start the node that publishes this topic, or check namespaces/remaps.'
            findings.append(Finding('TOPIC_NO_PUBLISHER', WARN, detail=detail,
                                    fix=Fix('Remap or start the publisher', advice=advice),
                                    context={'topic': t, 'suggestions': sug}))
    if getattr(ctx, 'sample', 0) > 0 and live:
        silent = sample_silent(ctx, types, live)
        if silent:
            shown = ', '.join(silent[:10]) + (' ...' if len(silent) > 10 else '')
            findings.append(Finding('TOPIC_SILENT', INFO,
                                    detail=f'No messages in {ctx.sample:g}s on: {shown}'))
    return findings
