import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import asyncio
from playwright.async_api import async_playwright
OUT = os.path.abspath(HERE + '/../../assets')
import os; os.makedirs(OUT, exist_ok=True)

def shot_html(title, parts, simulated, width):
    badge = '<span class="badge">simulated robot graph</span>' if simulated else '<span class="badge real">real run</span>'
    body = '\n\n'.join(parts)
    return f"""<html><head><style>{CSS} body{{padding:28px;background:linear-gradient(135deg,#0a1020,#0d1b33)}}</style></head><body>
<div class="win" id="w" style="width:{width}px"><div class="bar"><span class="dot" style="background:#ff5f57"></span><span class="dot" style="background:#febc2e"></span><span class="dot" style="background:#28c840"></span><span class="t">{title}</span>{badge}</div>
<pre class="term">{body}</pre></div></body></html>"""

HERO = """<html><head><style>%s
body{width:1600px;height:520px;overflow:hidden;position:relative;background:radial-gradient(1100px 500px at 78%% 40%%,#12305a 0%%,#0a1020 62%%)}
.grid{position:absolute;inset:0;background-image:linear-gradient(#ffffff08 1px,transparent 1px),linear-gradient(90deg,#ffffff08 1px,transparent 1px);background-size:40px 40px}
.l{position:absolute;left:90px;top:84px}
.logo{display:flex;align-items:center;gap:26px}
.mark{width:120px;height:120px;border-radius:30px;background:linear-gradient(145deg,#14e0c4,#0a8f9c);display:grid;place-items:center;box-shadow:0 0 60px #2dd4bf66}
h1{font:800 112px/1 Inter;letter-spacing:-4px}
h1 span{color:var(--teal)}
.tag{font:500 34px/1.35 Inter;color:#b6c6e3;margin-top:34px;max-width:740px;font-size:32px}
.pills{display:flex;gap:12px;margin-top:34px}
.pill{font:600 18px Inter;padding:9px 18px;border-radius:99px;border:1px solid #2b4470;background:#0e1d38;color:#cfe0ff}
.pill b{color:var(--teal)}
.card{position:absolute;right:80px;top:70px;width:640px}
.ecg{position:absolute;left:0;right:0;bottom:6px;height:70px}
</style></head><body><div class="grid"></div>
<svg class="ecg" viewBox="0 0 1600 120" preserveAspectRatio="none"><defs><filter id="g"><feGaussianBlur stdDeviation="5"/></filter></defs>
<path id="e" d="M0 70 H260 l20 0 l16 -12 l16 12 H480 l14 8 l16 -64 l18 100 l14 -44 H700 l24 -16 l24 16 H1000 l14 8 l16 -64 l18 100 l14 -44 H1250 l24 -16 l24 16 H1600" fill="none" stroke="#2dd4bf" stroke-width="3" opacity=".9"/>
<use href="#e" stroke="#2dd4bf" stroke-width="8" filter="url(#g)" opacity=".7"/></svg>
<div class="l"><div class="logo"><div class="mark"><svg width="74" height="74" viewBox="0 0 74 74"><path d="M27 4h20v23h23v20H47v23H27V47H4V27h23z" fill="#06202b"/><path d="M8 37h14l6-10 8 20 6-10h24" fill="none" stroke="#2dd4bf" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
<h1>ros2-<span>medic</span></h1></div>
<div class="tag">Find out why your ROS&nbsp;2 robot is silent&nbsp;&mdash; then fix it safely.</div>
<div class="pills"><div class="pill">ROS 2 <b>Humble</b> · <b>Jazzy</b></div><div class="pill">QoS · TF · sim time</div><div class="pill"><b>dry-run</b> by default</div></div></div>
<div class="card"><div class="win"><div class="bar"><span class="dot" style="background:#ff5f57"></span><span class="dot" style="background:#febc2e"></span><span class="dot" style="background:#28c840"></span><span class="t">ros2 medic tf base_link laser_frmae</span></div>
<pre class="term" style="font-size:17px">%s</pre></div></div></body></html>"""

ARCH = """<html><head><style>%s
body{width:1600px;height:640px;padding:40px 50px;background:radial-gradient(900px 500px at 50%% 0%%,#12284a,#0a1020 70%%)}
h2{font:700 34px Inter;margin-bottom:6px} .sub{color:var(--dim);font:18px Inter;margin-bottom:26px}
.row{display:flex;align-items:stretch;gap:0}
.box{flex:1;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:20px 20px 18px}
.box h3{font:700 22px Inter;margin-bottom:4px} .box .n{font:600 13px Inter;color:var(--teal);letter-spacing:2px;text-transform:uppercase;margin-bottom:6px}
.box p{color:#9fb0cc;font:16px/1.4 Inter;margin-bottom:12px}
.chips{display:flex;flex-wrap:wrap;gap:7px}.chip{font:13px 'DejaVu Sans Mono';background:#13264a;border:1px solid #29467d;border-radius:8px;padding:5px 9px;color:#cfe0ff}
.chip.t{background:#0f2f33;border-color:#1f6b6c;color:#a6f3e8}
.chip.r{background:#331519;border-color:#7a2f38;color:#ffb3b3;font-weight:400}
.arrow{width:52px;display:grid;place-items:center;color:var(--teal);font-size:34px}
.safe{margin-top:24px;display:flex;gap:16px}
.s{flex:1;background:#0d2230;border:1px solid #1d5a5a;border-radius:14px;padding:14px 18px;font:600 17px/1.35 Inter;color:#bff4ea}
.s small{display:block;font:400 14px/1.4 Inter;color:#86b9b5;margin-top:3px}
.steps{display:flex;flex-direction:column;gap:7px}.st{font:14px 'DejaVu Sans Mono';background:#13264a;border:1px solid #29467d;border-radius:8px;padding:6px 10px}
</style></head><body>
<h2>How ros2-medic works</h2><div class="sub">Read-only diagnosis first. Changes only when you ask, and every change can be undone.</div>
<div class="row">
 <div class="box"><div class="n">1 · Observe</div><h3>Your ROS 2 system</h3><p>One short-lived <span class="mono">rclpy</span> node reads the live graph. Nothing is published.</p>
 <div class="chips"><span class="chip">DDS graph</span><span class="chip">/tf · /tf_static</span><span class="chip">node params</span><span class="chip">env vars</span><span class="chip">source tree</span></div></div>
 <div class="arrow">→</div>
 <div class="box"><div class="n">2 · Check</div><h3>Checks</h3><p>Small plugin functions. Each returns findings, not prints.</p>
 <div class="chips"><span class="chip t">env</span><span class="chip t">topics</span><span class="chip t">qos</span><span class="chip t">tf</span><span class="chip t">simtime</span><span class="chip t">lint</span></div></div>
 <div class="arrow">→</div>
 <div class="box"><div class="n">3 · Explain</div><h3>Rule book</h3><p>17 rules in YAML: title, <i>why</i>, <i>fix</i>, docs link. Add your own without code.</p>
 <div class="chips"><span class="chip">rules/core.yaml</span><span class="chip">ROSMEDIC_RULES_DIR</span></div></div>
 <div class="arrow">→</div>
 <div class="box"><div class="n">4 · Report</div><h3>Report</h3><p>Plain text or <span class="mono">--json</span>. Exit code 1 on any error, so CI can gate on it.</p>
 <div class="chips"><span class="chip r">✖ error</span><span class="chip" style="color:#f5c451;border-color:#6b5a1e;background:#2a2410">▲ warn</span><span class="chip">ℹ note</span></div></div>
 <div class="arrow">→</div>
 <div class="box" style="flex:1.15"><div class="n">5 · Fix</div><h3>Safe fixer</h3><div class="steps"><div class="st">1  dry-run diff (default)</div><div class="st">2  --apply  → backup first</div><div class="st">3  ros2 medic undo</div></div></div>
</div>
<div class="safe"><div class="s">Dry run by default<small>nothing changes without <span class="mono">--apply</span></small></div>
<div class="s">Command allow-list<small>the only command it may run is <span class="mono">ros2 param set</span></small></div>
<div class="s">Backups for every change<small>stored under <span class="mono">~/.rosmedic/backups</span></small></div>
<div class="s">Judgement calls stay yours<small>QoS and TF problems get advice, not silent edits</small></div></div>
</body></html>"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def snap(name, html_, sel, dsf=2, vw=1700, vh=900):
            pg = await b.new_page(viewport={'width': vw, 'height': vh}, device_scale_factor=dsf)
            await pg.set_content(html_); await pg.wait_for_timeout(300)
            await (pg.locator(sel) if sel else pg).screenshot(path=f'{OUT}/{name}.png'); await pg.close()
        sc = scenes
        await snap('check', shot_html('ros2 medic check', [block(sc['check'])], True, 1240), '#w')
        await snap('tf', shot_html('ros2 medic tf', [block(sc['tf'])], True, 1240), '#w')
        await snap('lint-fix-undo', shot_html('ros2 medic lint --fix  →  --apply  →  undo',
            [block(sc[k]) for k in ('lint', 'fix', 'apply', 'undo')], False, 1240), '#w')
        await snap('explain', shot_html('ros2 medic explain', [block(sc['explain'])], False, 1240), '#w')
        await snap('hero', HERO % (CSS, block(sc['tf']).replace('\n    why:', '\n    why:')) , None, vw=1600, vh=520)
        await snap('how-it-works', ARCH % CSS, None, vw=1600, vh=640)
        await b.close()
asyncio.run(main())
