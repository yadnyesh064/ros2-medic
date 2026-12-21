from collections import defaultdict, deque
from dataclasses import dataclass
from typing import List, Optional

from rosmedic.checks import register
from rosmedic.checks.topics import suggest_topics
from rosmedic.models import ERROR, WARN, Finding, Fix


@dataclass
class TfEdge:
    parent: str
    child: str
    stamp: float = 0.0
    static: bool = False


def analyze_tf(edges: List[TfEdge], stale_sec: float = 2.0) -> List[Finding]:
    findings = []
    parents, graph = defaultdict(set), defaultdict(set)
    frames = set()
    for e in edges:
        parents[e.child].add(e.parent)
        graph[e.parent].add(e.child)
        frames |= {e.parent, e.child}

    for child, ps in sorted(parents.items()):
        if len(ps) > 1:
            findings.append(Finding(
                'TF_MULTIPLE_PARENTS', ERROR,
                detail=f'{child} is published with parents: {", ".join(sorted(ps))}',
                context={'frame': child, 'parents': sorted(ps)},
                fix=Fix('Keep a single publisher for this frame',
                        advice=f'Find publishers: ros2 topic echo /tf | grep -B3 "child_frame_id: {child}"')))

    # cycle detection (iterative DFS)
    color, seen_cycles = {}, set()
    for start in sorted(frames):
        if color.get(start):
            continue
        stack = [(start, iter(sorted(graph[start])))]
        path = [start]
        color[start] = 1
        while stack:
            node, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                color[node] = 2
                stack.pop()
                path.pop()
            elif color.get(nxt) == 1:
                cyc = path[path.index(nxt):]
                key = frozenset(cyc)
                if key not in seen_cycles:
                    seen_cycles.add(key)
                    findings.append(Finding(
                        'TF_LOOP', ERROR, detail=' -> '.join(cyc + [nxt]),
                        context={'cycle': cyc},
                        fix=Fix('Remove one transform from the cycle',
                                advice='Rename or stop one of the publishers in the loop.')))
            elif not color.get(nxt):
                color[nxt] = 1
                path.append(nxt)
                stack.append((nxt, iter(sorted(graph[nxt]))))

    roots = sorted(f for f in frames if f not in parents)
    if len(roots) > 1:
        findings.append(Finding('TF_MULTIPLE_ROOTS', WARN,
                                detail=f'Disconnected trees with roots: {", ".join(roots)}',
                                context={'roots': roots}))

    dyn = [e for e in edges if not e.static and e.stamp > 0]
    if len(dyn) > 1:
        newest = max(e.stamp for e in dyn)
        for e in dyn:
            if newest - e.stamp > stale_sec:
                findings.append(Finding(
                    'TF_STALE', WARN,
                    detail=f'{e.parent} -> {e.child} is {newest - e.stamp:.1f}s behind the newest transform.',
                    context={'parent': e.parent, 'child': e.child}))
    return findings


def tf_path(edges: List[TfEdge], src: str, dst: str) -> Optional[List[str]]:
    adj = defaultdict(set)
    for e in edges:
        adj[e.parent].add(e.child)
        adj[e.child].add(e.parent)
    if src not in adj or dst not in adj:
        return None
    prev, q = {src: None}, deque([src])
    while q:
        cur = q.popleft()
        if cur == dst:
            out = []
            while cur is not None:
                out.append(cur)
                cur = prev[cur]
            return out[::-1]
        for n in sorted(adj[cur]):
            if n not in prev:
                prev[n] = cur
                q.append(n)
    return None


def no_path_finding(edges: List[TfEdge], src: str, dst: str) -> Finding:
    frames = sorted({e.parent for e in edges} | {e.child for e in edges})
    missing = [f for f in (src, dst) if f not in frames]
    if missing:
        detail = ''
        for m in missing:
            sug = suggest_topics(m, frames)
            detail += f'Frame "{m}" is not published on /tf or /tf_static.'
            detail += f' Did you mean: {", ".join(sug)}?' if sug else ''
            detail += ' '
        advice = 'Check the frame name for typos and that its publisher is running.'
    else:
        detail = f'"{src}" and "{dst}" are in different trees.'
        advice = ('If the mounting is fixed, publish a static transform (ROS 2 Humble+):\n'
                  f'  ros2 run tf2_ros static_transform_publisher --x 0 --y 0 --z 0 '
                  f'--roll 0 --pitch 0 --yaw 0 --frame-id {src} --child-frame-id {dst}\n'
                  'Replace the zeros with the real offset.')
    return Finding('TF_NO_PATH', ERROR, detail=detail.strip(),
                   fix=Fix('Connect the frames', advice=advice))


def collect_tf(ctx, seconds: float = 3.0) -> List[TfEdge]:
    from rclpy.qos import QoSDurabilityPolicy, QoSProfile, QoSReliabilityPolicy
    from tf2_msgs.msg import TFMessage
    edges = {}

    def cb(msg, static):
        for t in msg.transforms:
            parent, child = t.header.frame_id.lstrip('/'), t.child_frame_id.lstrip('/')
            stamp = t.header.stamp.sec + t.header.stamp.nanosec * 1e-9
            edges[(parent, child)] = TfEdge(parent, child, stamp, static)

    dyn = QoSProfile(depth=100, reliability=QoSReliabilityPolicy.BEST_EFFORT)
    stat = QoSProfile(depth=100, reliability=QoSReliabilityPolicy.RELIABLE,
                      durability=QoSDurabilityPolicy.TRANSIENT_LOCAL)
    n = ctx.node
    subs = [n.create_subscription(TFMessage, '/tf', lambda m: cb(m, False), dyn),
            n.create_subscription(TFMessage, '/tf_static', lambda m: cb(m, True), stat)]
    ctx.spin_for(seconds)
    for s in subs:
        n.destroy_subscription(s)
    return list(edges.values())


@register('tf')
def check(ctx):
    return analyze_tf(collect_tf(ctx, ctx.tf_seconds))
