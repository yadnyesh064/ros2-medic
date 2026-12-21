"""YAML rules engine: turns a bare rule_id into title / cause / fix text."""
import os
from pathlib import Path
from typing import Dict, Iterable

import yaml

from rosmedic.models import Finding


def load_rules(extra_dirs: Iterable[str] = ()) -> Dict[str, dict]:
    dirs = [Path(__file__).parent / 'rules']
    dirs += [Path(d) for d in extra_dirs]
    env_dir = os.environ.get('ROSMEDIC_RULES_DIR')
    if env_dir:
        dirs += [Path(d) for d in env_dir.split(os.pathsep) if d]
    rules: Dict[str, dict] = {}
    for d in dirs:
        if not d.is_dir():
            continue
        for f in sorted(list(d.glob('*.yaml')) + list(d.glob('*.yml'))):
            data = yaml.safe_load(f.read_text(encoding='utf-8')) or []
            for r in data:
                if isinstance(r, dict) and 'id' in r:
                    rules[r['id']] = r  # later dirs override earlier ones
    return rules


def explain(finding: Finding, rules: Dict[str, dict] = None) -> Finding:
    rules = rules if rules is not None else load_rules()
    r = rules.get(finding.rule_id)
    if r:
        finding.title = finding.title or r.get('title', '')
        finding.cause = finding.cause or r.get('cause', '')
        finding.fix_hint = finding.fix_hint or r.get('fix', '')
        finding.docs = finding.docs or r.get('docs', '')
    return finding
