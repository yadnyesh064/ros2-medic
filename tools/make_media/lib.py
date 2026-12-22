import html, json
import os
HERE = os.path.dirname(os.path.abspath(__file__))
S = HERE + '/_build'
os.makedirs(S, exist_ok=True)
scenes = json.load(open(S + '/scenes.json'))
CSS = """
:root{--bg:#0a1020;--panel:#0e1a2f;--line:#1d2c4a;--fg:#d7e2f5;--dim:#7d8ca8;--teal:#2dd4bf;--red:#ff6b6b;--yel:#f5c451;--grn:#4ade80;--cyn:#67e8f9}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--fg);font-family:'Inter',sans-serif}
.mono{font-family:'DejaVu Sans Mono',monospace}
.win{background:#0b1426;border:1px solid var(--line);border-radius:12px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.45)}
.bar{display:flex;align-items:center;gap:8px;padding:11px 14px;background:#101e38;border-bottom:1px solid var(--line)}
.dot{width:12px;height:12px;border-radius:50%}
.bar .t{margin-left:10px;color:var(--dim);font:13px 'DejaVu Sans Mono',monospace}
.badge{margin-left:auto;font:600 12px Inter;padding:3px 10px;border-radius:99px;background:#2a2410;color:var(--yel);border:1px solid #5a4a14}
.badge.real{background:#0f2a22;color:var(--grn);border-color:#1d5a42}
pre.term{font:15px/1.5 'DejaVu Sans Mono',monospace;white-space:pre-wrap;word-break:break-word;padding:16px 20px}
.r{color:var(--red);font-weight:700}.y{color:var(--yel);font-weight:700}.g{color:var(--grn)}.c{color:var(--cyn)}.d{color:var(--dim)}.p{color:var(--teal)}
.add{color:var(--grn)}.del{color:var(--red)}.hunk{color:var(--cyn)}.hd{color:var(--fg);font-weight:700}
"""
def colorize(line):
    e = html.escape(line)
    s = line.lstrip()
    if line.startswith('✖'): return f'<span class="r">{e}</span>'
    if line.startswith('▲'): return f'<span class="y">{e}</span>'
    if line.startswith('✔'): return f'<span class="g">{e}</span>'
    if s.startswith('✔'): return f'<span class="g">{e}</span>'
    if s.startswith('→'): return f'<span class="g">{e}</span>'
    if line.startswith('── '): return f'<span class="p">{e}</span>'
    if line.startswith('+++') or line.startswith('---'): return f'<span class="hd">{e}</span>'
    if line.startswith('@@'): return f'<span class="hunk">{e}</span>'
    if line.startswith('+'): return f'<span class="add">{e}</span>'
    if line.startswith('-') and not line.startswith('--help'): return f'<span class="del">{e}</span>'
    for k in ('why:', 'fix:', 'docs:'):
        if s.startswith(k):
            i = e.index(k); return e[:i] + f'<span class="d">{k}</span>' + e[i+len(k):]
    if line.startswith(('restored','Undid','Backup','Undo with','Dry run')): return f'<span class="g">{e}</span>' if not line.startswith('Dry') else f'<span class="y">{e}</span>'
    if 'error(s)' in line: return f'<span class="d">{e}</span>'
    return e
def prompt(cmd): return f'<span class="p">$</span> {html.escape(cmd)}'
def block(sc):
    return prompt(sc['cmd']) + '\n' + '\n'.join(colorize(l) for l in sc['out'].split('\n'))
