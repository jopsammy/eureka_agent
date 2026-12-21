# -*- coding: utf-8 -*-
import asyncio, json, sys, os, time
sys.path.insert(0, r'D:\eureka_agent\test_reports\gui116')
import recon_dev96 as R
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

OUT = r'D:\eureka_agent\test_reports\gui116'
# reuse latest run dir
runs = sorted([d for d in os.listdir(OUT) if d.startswith('run-')])
RUNDIR = os.path.join(OUT, runs[-1]) if runs else OUT
os.makedirs(RUNDIR, exist_ok=True)

CLICK_ITEM = r"""(()=>{
  const items=[...document.querySelectorAll('[data-testid="ide-panel-diff-list"] [data-kind]')];
  const target=%s;
  const e=items.find(x=>(x.textContent||'').includes(target));
  if(!e)return{found:false,count:items.length};
  const r=e.getBoundingClientRect();
  for(const t of ['pointerdown','mousedown','pointerup','mouseup','click']){try{e.dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,view:window,clientX:r.x+r.width/2,clientY:r.y+r.height/2,button:0}))}catch(x){}}
  return{found:true,text:(e.textContent||'').replace(/\s+/g,' ').trim()};
})()"""

MEASURE = r"""(()=>{
  const diffMain=document.querySelector('[data-testid="ide-panel-diff"]');
  const stats=document.querySelector('[data-testid="ide-panel-diff-stats"]');
  return {diffNodes:document.querySelectorAll('[data-testid*="ide-panel-diff"]').length,
    hasDiffPanel:!!diffMain, diffPath:diffMain&&diffMain.getAttribute('data-path'),
    insertions:stats&&stats.getAttribute('data-insertions'), deletions:stats&&stats.getAttribute('data-deletions'), changes:stats&&stats.getAttribute('data-changes'),
    monacoDiffLines:document.querySelectorAll('.monaco-diff-editor .line-insert,.monaco-diff-editor .line-delete').length,
    diffView:!!document.querySelector('[data-testid="ide-panel-diff-view"]')};
})()"""

async def main():
    cdp, ws, tgt = await R.connect()
    c = await cdp.ev(CLICK_ITEM % json.dumps('gui116_probe.txt'))
    print('click item', json.dumps(c, ensure_ascii=False))
    await asyncio.sleep(3)
    for i in range(10):
        m = await cdp.ev(MEASURE)
        if m.get('diffPath') and 'gui116_probe.txt' in m.get('diffPath',''):
            break
        await asyncio.sleep(1)
    m = await cdp.ev(MEASURE)
    await cdp.shot(os.path.join(RUNDIR, 'diff_probe_open.png'))
    print(json.dumps(m, ensure_ascii=False, indent=1))
    open(os.path.join(RUNDIR, 'measure_probe.json'), 'w', encoding='utf-8').write(json.dumps(m, ensure_ascii=False, indent=1))
    await ws.close()

asyncio.run(main())
