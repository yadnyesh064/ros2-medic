import os
import sys, os, json, asyncio, shutil, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from playwright.async_api import async_playwright
FPS = 20
sc = scenes
# sessions: (chapter title, caption, simulated?, [scene keys])
SESS = [
 ('1 · Find the silent problems', 'Simulated robot graph (no ROS install needed to see the idea) — QoS, TF, sim time and env, explained in plain words', True, ['check']),
 ('2 · Typo in a frame name?', 'Simulated robot graph — it even suggests the frame you probably meant', True, ['tf']),
 ('3 · Fix it safely: preview → apply → undo', 'Real run on a sample package: dry-run diff by default, backup on apply, one-command undo', False, ['lint', 'fix', 'apply', 'relint', 'undo']),
]
timeline = []  # items: dict(kind, t0, t1, ...)
t = 0.0
INTRO, OUTRO = 3.0, 3.5
t = INTRO
sessions = []
for title, cap, sim, keys in SESS:
    s = {'title': title, 'cap': cap, 'sim': sim, 't0': t, 'blocks': []}
    t += 0.5
    for k in keys:
        cmd = sc[k]['cmd']; out = sc[k]['out'].split('\n')
        b = {'cmd': cmd, 'out': [colorize(l) for l in out], 't_type0': t + 0.4}
        type_dur = len(cmd) / 24
        b['t_out0'] = b['t_type0'] + type_dur + 0.35
        out_dur = max(0.4, len(out) / 16)
        b['t_end'] = b['t_out0'] + out_dur
        t = b['t_end'] + (3.2 if k == 'check' else 2.0)
        s['blocks'].append(b)
    s['t1'] = t + 0.3; t = s['t1']
    sessions.append(s)
TOTAL = t + OUTRO
data = {'sessions': sessions, 'total': TOTAL, 'intro': INTRO, 'outro0': TOTAL - OUTRO}
HTML = """<html><head><style>%s
body{width:1280px;height:720px;overflow:hidden;background:radial-gradient(900px 500px at 70%% 0%%,#12305a,#0a1020 65%%)}
#intro,#outro{position:absolute;inset:0;display:grid;place-items:center;text-align:center;transition:none}
.big{font:800 96px Inter;letter-spacing:-3px}.big span{color:var(--teal)}
.sm{font:500 28px Inter;color:#b6c6e3;margin-top:14px}
.ecg{width:900px;height:70px;margin:26px auto 0}
#term{position:absolute;left:60px;right:60px;top:92px;bottom:96px;display:flex;flex-direction:column}
#term .win{flex:1;display:flex;flex-direction:column;min-height:0}
#body{flex:1;display:flex;flex-direction:column;justify-content:flex-end;overflow:hidden}
pre.term{font-size:15.5px;margin:0}
#chap{position:absolute;left:60px;top:28px;font:700 30px Inter}
#chap i{color:var(--teal);font-style:normal}
#cap{position:absolute;left:60px;right:60px;bottom:30px;font:500 20px/1.35 Inter;color:#cfe0ff;display:flex;gap:14px;align-items:center}
.cur{display:inline-block;width:9px;height:17px;background:var(--teal);vertical-align:-3px}
</style></head><body>
<div id="intro"><div><div class="big">ros2-<span>medic</span></div><div class="sm">Why is my robot silent?</div>
<svg class="ecg" viewBox="0 0 900 70"><path d="M0 40 H250 l12 6 l10 -34 l12 58 l10 -30 H420 l14 -10 l14 10 H640 l12 6 l10 -34 l12 58 l10 -30 H900" fill="none" stroke="#2dd4bf" stroke-width="3"/></svg></div></div>
<div id="chap"></div>
<div id="term"><div class="win"><div class="bar"><span class="dot" style="background:#ff5f57"></span><span class="dot" style="background:#febc2e"></span><span class="dot" style="background:#28c840"></span><span class="t">ros2 medic</span><span class="badge" id="bd"></span></div><div id="body"><pre class="term" id="pre"></pre></div></div></div>
<div id="cap"></div>
<div id="outro"><div><div class="big" style="font-size:64px">Diagnose. <span>Preview.</span> Undo.</div><div class="sm">github.com/yadnyesh064/ros2-medic</div></div></div>
<script>
const D=%s;
function esc(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;')}
function show(el,v){el.style.opacity=v?1:0;el.style.visibility=v?'visible':'hidden'}
function render(t){
 const intro=document.getElementById('intro'),outro=document.getElementById('outro'),term=document.getElementById('term'),chap=document.getElementById('chap'),cap=document.getElementById('cap');
 show(intro,t<D.intro);show(outro,t>=D.outro0);
 let s=null;for(const x of D.sessions){if(t>=x.t0&&t<x.t1)s=x}
 const on=!!s;show(term,on);show(chap,on);show(cap,on);
 if(on){
  chap.innerHTML='<i>'+esc(s.title.slice(0,1))+'</i>'+esc(s.title.slice(1));
  const bd=document.getElementById('bd');bd.textContent=s.sim?'simulated robot graph':'real run';bd.className='badge'+(s.sim?'':' real');
  cap.textContent=s.cap;
  let h='';
  for(const b of s.blocks){
    if(t<b.t_type0)break;
    const n=Math.min(b.cmd.length,Math.floor((t-b.t_type0)*24));
    const typing=n<b.cmd.length;
    h+='<span class="p">$</span> '+esc(b.cmd.slice(0,n))+(typing||t<b.t_out0?'<span class="cur"></span>':'')+'\\n';
    if(t>=b.t_out0){
      const k=Math.min(b.out.length,Math.floor((t-b.t_out0)*16)+1);
      h+=b.out.slice(0,k).join('\\n')+'\\n';
    }
    if(t>=b.t_end+1.6&&b!==s.blocks[s.blocks.length-1]){h+='\\n'}
  }
  document.getElementById('pre').innerHTML=h;
 }
}
</script></body></html>"""
page_html = HTML % (CSS, json.dumps(data, ensure_ascii=False))
FR = S + '/frames'
async def main():
    shutil.rmtree(FR, ignore_errors=True); os.makedirs(FR)
    n = int(TOTAL * FPS)
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1280, 'height': 720})
        await pg.set_content(page_html); await pg.wait_for_timeout(400)
        for i in range(n):
            await pg.evaluate(f'render({i / FPS})')
            await pg.screenshot(path=f'{FR}/f{i:05d}.jpg', type='jpeg', quality=92)
        await b.close()
    print('frames', n, 'seconds', TOTAL)
asyncio.run(main())
