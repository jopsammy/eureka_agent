# -*- coding: utf-8 -*-
"""offset-22 robust recon: wait, capture title/body/root/errors."""
import asyncio, json, os, sys
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")
import pw_prewarm
from playwright.async_api import async_playwright

ENDPOINT = "http://127.0.0.1:9355"
JS = r"""(() => {
  const qa=(s)=>Array.from(document.querySelectorAll(s));
  return {
    title: document.title, hash: location.hash,
    readyState: document.readyState,
    root_children: document.getElementById('root') ? document.getElementById('root').children.length : -1,
    body_html_len: (document.body?.innerHTML||'').length,
    innerText_len: (document.body?.innerText||'').length,
    innerText_sample: (document.body?.innerText||'').replace(/\s+/g,' ').slice(0,220),
    textarea: qa('textarea').length, contenteditable: qa('[contenteditable="true"]').length,
    sessions: qa('[data-rfd-drag-handle-draggable-id]').length,
    pause: qa('svg.lucide-circle-pause').length, send: qa('svg.lucide-send').length,
    error_text: (document.querySelector('[class*="error"],[data-error]')?.textContent||'').replace(/\s+/g,' ').slice(0,160),
  };
})()"""

async def main():
    await pw_prewarm.prewarm(endpoint=ENDPOINT)
    pw = await async_playwright().start()
    try:
        browser = await pw.chromium.connect_over_cdp(ENDPOINT, timeout=15000)
        pages = [p for ctx in browser.contexts for p in ctx.pages]
        cand = [(p.url or "")[:60] for p in pages]
        page = next((p for p in pages if "5195" in (p.url or "")), pages[0])
        await asyncio.sleep(5.0)
        st = await asyncio.wait_for(page.evaluate(JS), timeout=12)
        out = {"pages": cand, "picked": page.url, "state": st}
        txt = json.dumps(out, ensure_ascii=False, indent=2)
        print(txt)
        open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "recon3_offset22.json"), "w", encoding="utf-8").write(txt)
        await browser.close()
    finally:
        await pw.stop()

asyncio.run(main())
