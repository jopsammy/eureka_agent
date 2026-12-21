# -*- coding: utf-8 -*-
import asyncio, json, sys, os, time
sys.path.insert(0, r'D:\eureka_agent\test_reports\gui116')
import recon_dev96 as R
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

OUT = r'D:\eureka_agent\test_reports\gui116\run-' + time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
os.makedirs(OUT, exist_ok=True)

CLICK = r"""(()=>{const sel=%s;const e=document.querySelector(sel);if(!e)return{found:false};const r=e.getBoundingClientRect();for(const t of ['pointerdown','mousedown','pointerup','mouseup','click']){try{e.dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,view:window,clientX:r.x+r.width/2,clientY:r.y+r.height/2,button:0}))}catch(x){}}return{found:true}})()"""

MEASURE = r"""(()=>{
  const diffNodes=document.querySelectorAll('[data-testid*="ide-panel-diff"]').length;
  const diffMain=document.querySelector('[data-testid="ide-panel-diff"]');
  const stats=document.querySelector('[data-testid="ide-panel-diff-stats"]');
  const list=document.querySelector('[data-testid="ide-panel-diff-list"]');
  const items=[...document.querySelectorAll('[data-testid="ide-panel-diff-list"] [data-kind]')].slice(0,30).map(e=>({kind:e.getAttribute('data-kind'),diffable:e.getAttribute('data-diffable'),text:(e.textContent||'').replace(/\s+/g,' ').trim()}));
  return {diffNodes, hasDiffPanel:!!diffMain, diffPath:diffMain&&diffMain.getAttribute('data-path'),
    insertions:stats&&stats.getAttribute('data-insertions'), deletions:stats&&stats.getAttribute('data-deletions'),
    changes:stats&&stats.getAttribute('data-changes'), listCount:list&&list.getAttribute('data-count'),
    title:(document.querySelector('[data-testid="ide-panel-diff-list-title"]')||{}).textContent||'', items,
    monacoDiffLines:document.querySelectorAll('.monaco-diff-editor .line-insert,.monaco-diff-editor .line-delete').length,
    diffView:!!document.querySelector('[data-testid="ide-panel-diff-view"]'),
    editor:!!document.querySelector('[data-testid="ide-panel-diff-editor"]')};
})()"""

async def main():
    cdp, ws, tgt = await R.connect()
    # ensure panel open
    pn = await cdp.ev("(()=>document.querySelectorAll('[data-testid^=\"ide-panel-\"]').length)()")
    print('panel nodes before', pn)
    if not await cdp.ev("(()=>!!document.querySelector('[data-testid=\"ide-panel-session-diff\"]'))()"):
        print('toggle', json.dumps(await cdp.ev(CLICK % json.dumps('[data-testid="ide-panel-toggle"]')), ensure_ascii=False))
        await asyncio.sleep(1.5)
    print('click diff', json.dumps(await cdp.ev(CLICK % json.dumps('[data-testid="ide-panel-session-diff"]')), ensure_ascii=False))
    await asyncio.sleep(1)
    for i in range(20):
        await asyncio.sleep(1)
        m = await cdp.ev(MEASURE)
        if m.get('hasDiffPanel') or (m.get('listCount') not in (None, '0')):
            break
    m = await cdp.ev(MEASURE)
    m['panelNodesBefore'] = pn
    m['ts'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    await cdp.shot(os.path.join(OUT, 'diff_click.png'))
    print(json.dumps(m, ensure_ascii=False, indent=1))
    open(os.path.join(OUT, 'measure.json'), 'w', encoding='utf-8').write(json.dumps(m, ensure_ascii=False, indent=1))
    await ws.close()

asyncio.run(main())
