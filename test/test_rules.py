import re
from pathlib import Path

from rosmedic.rules import load_rules

ROOT = Path(__file__).parent.parent / 'rosmedic'


def test_every_rule_id_used_in_code_exists_in_yaml():
    rules = load_rules()
    used = set()
    for f in ROOT.rglob('*.py'):
        used |= set(re.findall(r"Finding\(\s*'([A-Z_]+)'", f.read_text()))
        used |= set(re.findall(r"'((?:QOS|TOPIC|TF|SIMTIME|ENV|PKG|CHECK)_[A-Z_]+)'", f.read_text()))
    assert used, 'no rule ids found?'
    assert used <= set(rules), f'missing rules: {used - set(rules)}'


def test_rules_have_required_fields():
    for r in load_rules().values():
        assert r.get('title') and r.get('cause') and r.get('fix'), r['id']
