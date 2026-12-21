"""Safe auto-fixer: dry-run by default, backups for every change, full undo.

Safety rules:
  1. Nothing is changed without --apply (and a confirmation unless --yes).
  2. Every file is backed up before it is touched; commands record an undo command.
  3. Only allow-listed commands may run (currently: `ros2 param set`).
  4. Nothing that can move a robot is ever executed.
"""
import difflib
import json
import os
import shlex
import shutil
import subprocess
import textwrap
import time
from pathlib import Path
from typing import Callable, List, Optional

from rosmedic.models import Finding

ALLOWED_COMMAND_PREFIXES = (['ros2', 'param', 'set'],)


def home() -> Path:
    return Path(os.environ.get('ROSMEDIC_HOME', str(Path.home() / '.rosmedic')))


def backups_dir() -> Path:
    return home() / 'backups'


def command_allowed(cmd: Optional[List[str]]) -> bool:
    return bool(cmd) and any(cmd[:len(p)] == p for p in ALLOWED_COMMAND_PREFIXES)


def diff_text(path: str, new: str) -> str:
    p = Path(path)
    old = p.read_text(encoding='utf-8').splitlines(keepends=True) if p.exists() else []
    d = difflib.unified_diff(old, new.splitlines(keepends=True), f'a/{path.lstrip("/")}', f'b/{path.lstrip("/")}')
    return ''.join(d) or '    (no change)\n'


class Session:
    def __init__(self, directory: Path):
        self.dir = directory
        self.manifest = {'created': time.time(), 'undone': False, 'entries': []}

    @classmethod
    def new(cls) -> 'Session':
        base = backups_dir()
        base.mkdir(parents=True, exist_ok=True)
        name = time.strftime('%Y%m%d-%H%M%S')
        d, i = base / name, 1
        while d.exists():
            d, i = base / f'{name}-{i}', i + 1
        (d / 'files').mkdir(parents=True)
        return cls(d)

    def save(self):
        (self.dir / 'manifest.json').write_text(json.dumps(self.manifest, indent=2))

    def apply(self, fix, out: Callable = print) -> bool:
        entries = self.manifest['entries']
        if fix.kind == 'file':
            p = Path(fix.path).resolve()
            entry = {'type': 'file', 'path': str(p), 'existed': p.exists()}
            if p.exists():
                rel = f'files/{len(entries)}.bak'
                shutil.copy2(p, self.dir / rel)
                entry['backup'] = rel
            entries.append(entry)
            self.save()  # record BEFORE writing so a crash is still undoable
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(fix.new_content, encoding='utf-8')
            return True
        if fix.kind == 'command':
            try:
                r = subprocess.run(fix.command, capture_output=True, text=True, timeout=20)
            except (OSError, subprocess.SubprocessError) as e:
                out(f'    failed: {e}')
                return False
            if r.returncode != 0 or 'fail' in (r.stdout + r.stderr).lower():
                out(f'    failed: {(r.stderr or r.stdout).strip()}')
                return False
            entries.append({'type': 'command', 'undo': fix.undo_command})
            self.save()
            return True
        return False


def run_fixes(findings: List[Finding], apply: bool = False, assume_yes: bool = False,
              out: Callable = print, ask: Callable = input) -> dict:
    stats = {'applied': 0, 'previewed': 0, 'advice': 0, 'skipped': 0, 'failed': 0}
    session: Optional[Session] = None
    for f in findings:
        fix = f.fix
        if fix is None:
            continue
        out(f'\n── [{f.rule_id}] {fix.description}')
        if fix.kind == 'advice':
            out(textwrap.indent(fix.advice or '', '    '))
            stats['advice'] += 1
            continue
        if fix.kind == 'file':
            out(diff_text(fix.path, fix.new_content))
        elif fix.kind == 'command':
            if not command_allowed(fix.command):
                out('    refused: command is not on the safe list')
                stats['skipped'] += 1
                continue
            out('    $ ' + shlex.join(fix.command))
        if not apply:
            stats['previewed'] += 1
            continue
        if not assume_yes and ask('Apply this fix? [y/N] ').strip().lower() not in ('y', 'yes'):
            stats['skipped'] += 1
            continue
        session = session or Session.new()
        if session.apply(fix, out):
            stats['applied'] += 1
            out('    ✔ applied')
        else:
            stats['failed'] += 1
    if stats['previewed']:
        out('\nDry run only. Re-run with --apply to make these changes '
            '(undo anytime with `ros2 medic undo`).')
    if session:
        out(f'\nBackup saved in {session.dir}\nUndo with: ros2 medic undo')
    return stats


def list_sessions() -> List[dict]:
    base = backups_dir()
    res = []
    if base.is_dir():
        for d in sorted(base.iterdir()):
            m = d / 'manifest.json'
            if m.is_file():
                data = json.loads(m.read_text())
                res.append({'id': d.name, 'undone': data.get('undone', False),
                            'entries': len(data.get('entries', []))})
    return res


def undo(session_id: Optional[str] = None, out: Callable = print) -> bool:
    sessions = [s for s in list_sessions() if not s['undone']]
    if session_id:
        sessions = [s for s in list_sessions() if s['id'] == session_id]
    if not sessions:
        out('Nothing to undo.')
        return False
    d = backups_dir() / sessions[-1]['id']
    manifest = json.loads((d / 'manifest.json').read_text())
    for e in reversed(manifest['entries']):
        if e['type'] == 'file':
            p = Path(e['path'])
            if e.get('existed'):
                shutil.copy2(d / e['backup'], p)
                out(f'restored {p}')
            elif p.exists():
                p.unlink()
                out(f'removed {p}')
        elif e['type'] == 'command' and e.get('undo') and command_allowed(e['undo']):
            r = subprocess.run(e['undo'], capture_output=True, text=True, timeout=20)
            out(f'ran {shlex.join(e["undo"])} (rc={r.returncode})')
    manifest['undone'] = True
    (d / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    out(f'Undid session {d.name}.')
    return True
