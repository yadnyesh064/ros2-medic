from rosmedic.checks import register
from rosmedic.models import ERROR, Finding, Fix

_RELIABILITY_ADVICE = """\
Pick ONE side to change (sensor data is normally BEST_EFFORT, so change the subscriber):
  Python:  from rclpy.qos import qos_profile_sensor_data
           node.create_subscription(Msg, '{topic}', cb, qos_profile_sensor_data)
  C++:     create_subscription<Msg>("{topic}", rclcpp::SensorDataQoS(), cb);
Or make the publisher RELIABLE:
  Python:  QoSProfile(depth=10, reliability=QoSReliabilityPolicy.RELIABLE)
  C++:     rclcpp::QoS(10).reliable()"""

_DURABILITY_ADVICE = """\
Pick ONE side to change:
  Subscriber -> VOLATILE:
    Python:  QoSProfile(depth=10, durability=QoSDurabilityPolicy.VOLATILE)
    C++:     rclcpp::QoS(10).durability_volatile()
  Publisher -> TRANSIENT_LOCAL (maps, static data):
    Python:  QoSProfile(depth=1, durability=QoSDurabilityPolicy.TRANSIENT_LOCAL)
    C++:     rclcpp::QoS(1).transient_local()"""

_UNKNOWN = {'SYSTEM_DEFAULT', 'UNKNOWN'}


def compare(pub: dict, sub: dict):
    """Return the rule ids of incompatible QoS policies for one pub/sub pair."""
    ids = []
    pr, sr = pub.get('reliability'), sub.get('reliability')
    if pr not in _UNKNOWN and sr not in _UNKNOWN and pr == 'BEST_EFFORT' and sr == 'RELIABLE':
        ids.append('QOS_RELIABILITY_MISMATCH')
    pd, sd = pub.get('durability'), sub.get('durability')
    if pd not in _UNKNOWN and sd not in _UNKNOWN and pd == 'VOLATILE' and sd == 'TRANSIENT_LOCAL':
        ids.append('QOS_DURABILITY_MISMATCH')
    return ids


def _qos(info):
    q = info.qos_profile
    return {'reliability': q.reliability.name, 'durability': q.durability.name}


def _internal(name):
    return name.startswith(('_ros2cli', 'rosmedic', '_rosmedic'))


def qos_findings(node, only_topics=None):
    findings = []
    for topic, _types in node.get_topic_names_and_types():
        if only_topics and topic not in only_topics:
            continue
        pubs = [p for p in node.get_publishers_info_by_topic(topic) if not _internal(p.node_name)]
        subs = [s for s in node.get_subscriptions_info_by_topic(topic) if not _internal(s.node_name)]
        for p in pubs:
            for s in subs:
                pq, sq = _qos(p), _qos(s)
                for rid in compare(pq, sq):
                    rel = rid == 'QOS_RELIABILITY_MISMATCH'
                    field = 'reliability' if rel else 'durability'
                    advice = (_RELIABILITY_ADVICE if rel else _DURABILITY_ADVICE).format(topic=topic)
                    findings.append(Finding(
                        rid, ERROR,
                        detail=f'{topic}: {p.node_name} publishes {pq[field]}, '
                               f'{s.node_name} requests {sq[field]} -> no data will flow',
                        context={'topic': topic, 'publisher': p.node_name, 'subscriber': s.node_name},
                        fix=Fix('Change one side\'s QoS (needs your decision: only you know which)',
                                advice=advice)))
    return findings


@register('qos')
def check(ctx):
    return qos_findings(ctx.node)
