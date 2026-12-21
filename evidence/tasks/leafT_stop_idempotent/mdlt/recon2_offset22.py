# -*- coding: utf-8 -*-
"""offset-22 DOM deep recon (read-only)."""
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
  const txt=(el)=>((el&&el.textContent)||'').replace(/\s+/g,' ').trim();
  const btns=qa('button,[role="button"]').map(b=>({t:txt(b).slice(0,30),title:b.getAttribute('title'),aria:b.getAttribute('aria-label')})).filter(b=>b.t||b.title||b.aria).slice(0,40);
  const links=qa('a[href]').map(a=>a.getAttribute('href')).filter(Boolean).slice(0,30);
  const sessions=qa('[data-rfd-drag-handle-draggable-id]').map(e=>e.getAttribute('data-rfd-drag-handle-draggable-id')).filter(v=>v&&/^session_/.test(v));
  return {
    title: document.title, hash: location.hash,
    body_html_len: (document.body?.innerHTML||'').length,
    innerText_len: (document.body?.innerText||'').length,
    innerText_sample: (document.body?.innerText||'').replace(/\s+/g,' ').slice(0,300),
    textarea: qa('textarea').length,
    contenteditable: qa('[contenteditable="true"]').length,
    pause: qa('svg.lucide-circle-pause').length, send: qa('svg.lucide-send').length,
    sessions, links, buttons: btns,
    newChatCandidates: btns.filter(b=>/新建|新会话|新对话|new chat|new session|创建/i.test((b.t||'')+(b.title||'')+(b.aria||''))),
  };
})()"""

async def main():
    await pw_prewarm.prewarm(endpoint=ENDPOINT)
    pw = await async_playwright().start()
    try:
        browser = await pw.chromium.connect_over_cdp(ENDPOINT, timeout=15000)
        pages = [p for ctx in browser.contexts for p in ctx.pages]
        page = next((p for p in pages if "5195" in (p.url or "")), pages[0])
        await asyncio.sleep(2.0)
        out = await asyncio.wait_for(page.evaluate(JS), timeout=12)
        txt = json.dumps(out, ensure_ascii=False, indent=2)
        print(txt)
        open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "recon2_offset22.json"), "w", encoding="utf-8").write(txt)
        await browser.close()
    finally:
        await pw.stop()

asyncio.run(main())
