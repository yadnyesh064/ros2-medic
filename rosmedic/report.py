import os
import sys
from typing import Callable, List

from rosmedic.models import ERROR, INFO, SEVERITY_ORDER, WARN, Finding

_COLORS = {ERROR: '31', WARN: '33', INFO: '36'}
_ICONS = {ERROR: '✖', WARN: '▲', INFO: 'ℹ'}


def paint(code: str, text: str) -> str:
    if sys.stdout.isatty() and 'NO_COLOR' not in os.environ:
        return f'\033[{code}m{text}\033[0m'
    return text


def print_report(findings: List[Finding], out: Callable = print) -> None:
    if not findings:
        out(paint('32', '✔ No problems found.'))
        return
    for f in sorted(findings, key=lambda x: SEVERITY_ORDER.get(x.severity, 9)):
        out(paint(_COLORS[f.severity], f'{_ICONS[f.severity]} [{f.rule_id}] {f.title}'))
        if f.detail:
            out(f'    {f.detail}')
        if f.cause:
            out(f'    why: {f.cause}')
        if f.fix_hint:
            out(f'    fix: {f.fix_hint}')
        if f.fix:
            tag = 'auto-fix available' if f.fix.automatic else 'suggestion'
            out(paint('32', f'    → {tag}: {f.fix.description}'))
        out('')
    n = {s: sum(1 for f in findings if f.severity == s) for s in (ERROR, WARN, INFO)}
    out(f'{n[ERROR]} error(s), {n[WARN]} warning(s), {n[INFO]} note(s)')
    if any(f.fix for f in findings):
        out('Run `ros2 medic fix` to preview fixes (nothing changes without --apply).')
