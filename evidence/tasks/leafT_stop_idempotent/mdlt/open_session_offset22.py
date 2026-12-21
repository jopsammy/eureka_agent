# -*- coding: utf-8 -*-
"""offset-22: click 添加会话 (new session) then recon input bar + model (read-only-ish UI action)."""
import asyncio, json, os, sys
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")
import pw_prewarm
from playwright.async_api import async_playwright

ENDPOINT = "http://127.0.0.1:9355"

CLICK_ADDSESSION = r"""(() => {
  const els = Array.from(document.querySelectorAll('button,[role="button"],a,div'));
  const hit = els.find(e => ((e.textContent||'').replace(/\s+/g,'').trim() === '添加会话'));
  if (!hit) return {clicked:false, reason:'addsession_not_found'};
  hit.scrollIntoView({block:'center'}); hit.click();
  return {clicked:true, tag:hit.tagName, text:(hit.textContent||'').trim()};
})()"""

STATE = r"""(() => {
  const qa=(s)=>Array.from(document.querySelectorAll(s));
  const txt=(el)=>((el&&el.textContent)||'').replace(/\s+/g,' ').trim();
  const ta=qa('textarea');
  const ce=qa('[contenteditable="true"]');
  const modelTexts=qa('*').map(e=>txt(e)).filter(t=>/deepseek|gpt|claude|flash|model|模型/i.test(t) && t.length<60).slice(0,20);
  return {
    hash: location.hash,
    textarea: ta.length,
    textarea_placeholder: ta[0] ? ta[0].getAttribute('placeholder') : null,
    contenteditable: ce.length,
    pause: qa('svg.lucide-circle-pause').length, send: qa('svg.lucide-send').length,
    model_hints: Array.from(new Set(modelTexts)),
    innerText_len: (document.body?.innerText||'').length,
    innerText_sample: (document.body?.innerText||'').replace(/\s+/g,' ').slice(0,260),
  };
})()"""

async def main():
    await pw_prewarm.prewarm(endpoint=ENDPOINT)
    pw = await async_playwright().start()
    try:
        browser = await pw.chromium.connect_over_cdp(ENDPOINT, timeout=15000)
        pages = [p for ctx in browser.contexts for p in ctx.pages]
        page = next((p for p in pages if "5195" in (p.url or "")), pages[0])
        before = await asyncio.wait_for(page.evaluate(STATE), timeout=10)
        click = await asyncio.wait_for(page.evaluate(CLICK_ADDSESSION), timeout=10)
        await asyncio.sleep(3.0)
        after = await asyncio.wait_for(page.evaluate(STATE), timeout=10)
        out = {"before": before, "click_addsession": click, "after": after}
        txt = json.dumps(out, ensure_ascii=False, indent=2)
        print(txt)
        open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "open_session_offset22.json"), "w", encoding="utf-8").write(txt)
        await browser.close()
    finally:
        await pw.stop()

asyncio.run(main())
