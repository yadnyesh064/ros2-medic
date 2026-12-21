import argparse
import json
import sys

from rosmedic import __version__
from rosmedic.bundle import make_bundle
from rosmedic.checks.qos import qos_findings
from rosmedic.checks.tf import analyze_tf, collect_tf, no_path_finding, tf_path
from rosmedic.fixer import list_sessions, run_fixes, undo
from rosmedic.lint import lint_path
from rosmedic.models import ERROR
from rosmedic.report import print_report
from rosmedic.rules import explain, load_rules
from rosmedic.runner import Context, RosUnavailable, run_checks


def _split(v):
    return [x.strip() for x in v.split(',') if x.strip()] if v else None


def _exit_code(findings):
    return 1 if any(f.severity == ERROR for f in findings) else 0


def cmd_check(args):
    ctx = Context(sample=args.sample)
    try:
        findings = run_checks(ctx, _split(args.only))
    finally:
        ctx.close()
    if args.json:
        print(json.dumps([f.to_dict() for f in findings], indent=2))
    else:
        print_report(findings)
    return _exit_code(findings)


def cmd_fix(args):
    ctx = Context(sample=args.sample)
    try:
        findings = run_checks(ctx, _split(args.only))
    finally:
        ctx.close()
    if args.path:
        findings += lint_path(args.path)
    print_report(findings)
    run_fixes(findings, apply=args.apply, assume_yes=args.yes)
    return 0


def cmd_lint(args):
    findings = lint_path(args.path)
    print_report(findings)
    if args.fix:
        run_fixes(findings, apply=args.apply, assume_yes=args.yes)
    return 1 if findings and not args.fix else 0


def cmd_undo(args):
    if args.list:
        for s in list_sessions():
            print(f'{s["id"]}  {s["entries"]} change(s)  {"(undone)" if s["undone"] else ""}')
        return 0
    return 0 if undo(args.session) else 1


def cmd_qos(args):
    ctx = Context()
    try:
        node = ctx.node
        pubs = node.get_publishers_info_by_topic(args.topic)
        subs = node.get_subscriptions_info_by_topic(args.topic)
        if not pubs and not subs:
            print(f'Topic {args.topic} not found. Known topics:')
            for name, _ in sorted(node.get_topic_names_and_types()):
                print('  ' + name)
            return 1
        print(f'{"ROLE":<5} {"NODE":<28} {"TYPE":<32} {"RELIABILITY":<12} {"DURABILITY":<16}')
        for role, infos in (('pub', pubs), ('sub', subs)):
            for i in infos:
                q = i.qos_profile
                print(f'{role:<5} {i.node_name:<28} {i.topic_type:<32} '
                      f'{q.reliability.name:<12} {q.durability.name:<16}')
        print()
        findings = [explain(f, load_rules()) for f in qos_findings(node, [args.topic])]
        print_report(findings)
        return _exit_code(findings)
    finally:
        ctx.close()


def cmd_tf(args):
    ctx = Context(tf_seconds=args.seconds)
    try:
        edges = collect_tf(ctx, args.seconds)
    finally:
        ctx.close()
    if args.src and args.dst:
        path = tf_path(edges, args.src, args.dst)
        if path:
            print(f'✔ {args.src} → {args.dst}: ' + ' ↔ '.join(path))
            return 0
        findings = [no_path_finding(edges, args.src, args.dst)]
    else:
        findings = analyze_tf(edges)
    findings = [explain(f, load_rules()) for f in findings]
    print_report(findings)
    return _exit_code(findings)


def cmd_bundle(args):
    findings = None
    if not args.no_checks:
        ctx = Context()
        try:
            findings = run_checks(ctx)
        except Exception:
            findings = None
        finally:
            ctx.close()
    path = make_bundle(args.output, args.bag, findings)
    print(f'Bundle written to {path}\nAttach it to your bug report. It contains ROS-related env vars, '
          f'graph info and logs. Review it before sharing.')
    return 0


def cmd_rules(args):
    for rid, r in sorted(load_rules().items()):
        print(f'{rid:<28} {r.get("title", "")}')
    return 0


def cmd_explain(args):
    r = load_rules().get(args.rule_id)
    if not r:
        print(f'Unknown rule {args.rule_id}. Try `ros2 medic rules`.')
        return 1
    print(f'{r["id"]}: {r.get("title", "")}\n\nwhy: {r.get("cause", "")}\nfix: {r.get("fix", "")}')
    if r.get('docs'):
        print(f'docs: {r["docs"]}')
    return 0


def add_subcommands(parser):
    sub = parser.add_subparsers(dest='cmd', metavar='COMMAND')

    def fix_flags(p):
        p.add_argument('--apply', action='store_true', help='actually apply fixes (default: dry run)')
        p.add_argument('-y', '--yes', action='store_true', help='do not ask for confirmation')

    p = sub.add_parser('check', help='run all health checks')
    p.add_argument('--only', help='comma list: env,topics,qos,simtime,tf')
    p.add_argument('--json', action='store_true')
    p.add_argument('--sample', type=float, default=0.0, metavar='SEC',
                   help='also listen SEC seconds to find silent topics')
    p.set_defaults(func=cmd_check)

    p = sub.add_parser('fix', help='preview / apply automatic fixes')
    p.add_argument('--only')
    p.add_argument('--sample', type=float, default=0.0)
    p.add_argument('--path', help='also lint this workspace/package and fix package.xml')
    fix_flags(p)
    p.set_defaults(func=cmd_fix)

    p = sub.add_parser('lint', help='static check of package.xml dependencies')
    p.add_argument('path', nargs='?', default='.')
    p.add_argument('--fix', action='store_true')
    fix_flags(p)
    p.set_defaults(func=cmd_lint)

    p = sub.add_parser('undo', help='revert the last applied fixes')
    p.add_argument('session', nargs='?')
    p.add_argument('--list', action='store_true')
    p.set_defaults(func=cmd_undo)

    p = sub.add_parser('qos', help='why is this topic not delivering data?')
    p.add_argument('topic')
    p.set_defaults(func=cmd_qos)

    p = sub.add_parser('tf', help='validate the TF tree, or explain why SRC→DST fails')
    p.add_argument('src', nargs='?')
    p.add_argument('dst', nargs='?')
    p.add_argument('--seconds', type=float, default=3.0)
    p.set_defaults(func=cmd_tf)

    p = sub.add_parser('bundle', help='collect a shareable bug-report archive')
    p.add_argument('-o', '--output')
    p.add_argument('--bag', type=float, default=0, metavar='SEC', help='also record a bag for SEC seconds')
    p.add_argument('--no-checks', action='store_true')
    p.set_defaults(func=cmd_bundle)

    sub.add_parser('rules', help='list knowledge-base rules').set_defaults(func=cmd_rules)
    p = sub.add_parser('explain', help='explain a rule id')
    p.add_argument('rule_id')
    p.set_defaults(func=cmd_explain)


def dispatch(args, parser):
    if not getattr(args, 'func', None):
        parser.print_help()
        return 0
    try:
        return args.func(args)
    except RosUnavailable as e:
        print(f'✖ {e}', file=sys.stderr)
        return 2
    except ValueError as e:
        print(f'✖ {e}', file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


def main(argv=None):
    parser = argparse.ArgumentParser(prog='rosmedic', description='Find, explain and fix ROS 2 problems.')
    parser.add_argument('--version', action='version', version=__version__)
    add_subcommands(parser)
    return dispatch(parser.parse_args(argv), parser)
