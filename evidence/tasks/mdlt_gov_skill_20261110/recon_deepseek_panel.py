# -*- coding: utf-8 -*-
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright
from pw_prewarm import prewarm

CDP = 9382


async def main():
    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
    except Exception:
        pass
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5222" in p.url), pages[0])
        await page.bring_to_front()
        await page.evaluate("()=>{location.hash='#/settings/provider'}")
        await asyncio.sleep(2.0)
        clicked = await page.evaluate("""() => {
          const els = Array.from(document.querySelectorAll('.draggable-content, [class*="provider"]'));
          const t = els.find(e => (e.innerText||'').trim().startsWith('深度求索'));
          if (!t) return {found:false};
          t.click(); return {found:true};
        }""")
        await asyncio.sleep(1.5)
        dump = await page.evaluate("""() => {
          const vis = e => e && e.offsetParent !== null;
          const inputs = Array.from(document.querySelectorAll('input,textarea')).filter(vis)
            .map(e=>({tag:e.tagName, type:e.type||'', ph:e.getAttribute('placeholder')||'', val:(e.value||'').slice(0,12), aria:e.getAttribute('aria-label')||'',
                      cls:(e.className||'').toString().slice(0,50)}));
          const btns = Array.from(document.querySelectorAll('button')).filter(vis)
            .map(e=>({text:(e.innerText||'').trim().slice(0,20), aria:e.getAttribute('aria-label')||'', title:e.getAttribute('title')||'',
                      cls:(e.className||'').toString().slice(0,50)}));
          return {hash: location.hash, body:(document.body.innerText||'').slice(0,1200), inputs, btns};
        }""")
        print(json.dumps({"clicked": clicked, "dump": dump}, ensure_ascii=False, indent=2)[:6000])


asyncio.run(main())
