# -*- coding: utf-8 -*-
import asyncio, json, sys, os, time
sys.path.insert(0, r'D:\eureka_agent\test_reports\gui116')
import recon_dev96 as R
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

OUT = r'D:\eureka_agent\test_reports\gui116'
runs = sorted([d for d in os.listdir(OUT) if d.startswith('run-')])
RUNDIR = os.path.join(OUT, runs[-1]) if runs else OUT

CLICK = r"""(()=>{const e=document.querySelector('[data-testid="ide-panel-session-diff"]');if(!e)return{found:false};const r=e.getBoundingClientRect();for(const t of ['pointerdown','mousedown','pointerup','mouseup','click']){try{e.dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,view:window,clientX:r.x+r.width/2,clientY:r.y+r.height/2,button:0}))}catch(x){}}return{found:true}})()"""

CLICK_ITEM = r"""(()=>{
  const items=[...document.querySelectorAll('[data-testid="ide-panel-diff-list"] [data-kind]')];
  const wantKind=%s, wantPath=%s;
  const e=items.find(x=>(x.getAttribute('data-kind')===wantKind)&&(x.textContent||'').includes(wantPath));
  if(!e)return{found:false,count:items.length,all:items.map(x=>(x.textContent||'').replace(/\s+/g,' ').trim())};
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
    diffView:!!document.querySelector('[data-testid="ide-panel-diff-view"]'),
    listCount:(document.querySelector('[data-testid="ide-panel-diff-list"]')||{}).getAttribute&&document.querySelector('[data-testid="ide-panel-diff-list"]').getAttribute('data-count')};
})()"""

async def main():
    cdp, ws, tgt = await R.connect()
    print('click diff', json.dumps(await cdp.ev(CLICK), ensure_ascii=False))
    await asyncio.sleep(4)
    c = await cdp.ev(CLICK_ITEM % (json.dumps('modified'), json.dumps('D:/eureka_agent/modules/模块8_IDE协同面/gui116_probe.txt')))
    print('click item', json.dumps(c, ensure_ascii=False)[:2000])
    await asyncio.sleep(3)
    m = await cdp.ev(MEASURE)
    await cdp.shot(os.path.join(RUNDIR, 'diff_modified_probe.png'))
    print(json.dumps(m, ensure_ascii=False, indent=1))
    open(os.path.join(RUNDIR, 'measure_modified_probe.json'), 'w', encoding='utf-8').write(json.dumps(m, ensure_ascii=False, indent=1))
    await ws.close()

asyncio.run(main())
