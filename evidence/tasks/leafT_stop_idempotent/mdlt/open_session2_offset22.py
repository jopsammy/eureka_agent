# -*- coding: utf-8 -*-
"""offset-22: robustly open new session (添加会话) then verify textarea/model."""
import asyncio, json, os, sys
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")
import pw_prewarm
from playwright.async_api import async_playwright

ENDPOINT = "http://127.0.0.1:9355"

CLICK = r"""(() => {
  const norm=(s)=>(s||'').replace(/\s+/g,'').trim();
  const cands=Array.from(document.querySelectorAll('button,[role="button"],a'));
  let hit=cands.find(e=>norm(e.textContent)==='添加会话');
  if(!hit){ hit=cands.find(e=>/添加会话|新建会话|新会话|new session/i.test(norm(e.textContent)+(e.getAttribute('aria-label')||''))); }
  if(!hit) return {clicked:false, n:cands.length};
  (hit.closest('button')||hit).click();
  return {clicked:true, tag:hit.tagName, text:norm(hit.textContent)};
})()"""

STATE = r"""(() => {
  const qa=(s)=>Array.from(document.querySelectorAll(s));
  const txt=(el)=>((el&&el.textContent)||'').replace(/\s+/g,' ').trim();
  const ta=qa('textarea');
  const models=Array.from(new Set(qa('*').map(e=>txt(e)).filter(t=>/deepseek|flash|gpt|claude|/i.test(t)&&t.length<40&&/deepseek|flash/i.test(t)))).slice(0,10);
  return { hash: location.hash, textarea: ta.length,
    ph: ta[0]?ta[0].getAttribute('placeholder'):null,
    contenteditable: qa('[contenteditable="true"]').length,
    pause: qa('svg.lucide-circle-pause').length, send: qa('svg.lucide-send').length,
    model_hints: models,
    innerText_sample: (document.body?.innerText||'').replace(/\s+/g,' ').slice(0,240) };
})()"""

async def wait(page, js, cond, timeout, poll=0.5):
    import time
    t0=time.time()
    while time.time()-t0<timeout:
        v=await page.evaluate(js)
        if cond(v): return v
        await asyncio.sleep(poll)
    return await page.evaluate(js)

async def main():
    await pw_prewarm.prewarm(endpoint=ENDPOINT)
    pw = await async_playwright().start()
    try:
        browser = await pw.chromium.connect_over_cdp(ENDPOINT, timeout=15000)
        pages=[p for ctx in browser.contexts for p in ctx.pages]
        page=next((p for p in pages if "5195" in (p.url or "")), pages[0])
        await wait(page, "() => (document.body?.innerHTML||'').length", lambda v: v>1000, 15)
        before=await page.evaluate(STATE)
        click=await page.evaluate(CLICK)
        await asyncio.sleep(2.0)
        after=await wait(page, STATE, lambda v: v.get("textarea",0)>0 or v.get("contenteditable",0)>0, 15)
        out={"click":click,"before_textarea":before.get("textarea"),"after":after}
        txt=json.dumps(out,ensure_ascii=False,indent=2); print(txt)
        open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"open_session2_offset22.json"),"w",encoding="utf-8").write(txt)
        await browser.close()
    finally:
        await pw.stop()

asyncio.run(main())
