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
        await page.get_by_text("深度求索", exact=True).first.click(timeout=5000)
        await asyncio.sleep(1.0)
        dump = await page.evaluate("""() => {
          const vis = e => e && e.offsetParent !== null;
          const switches = Array.from(document.querySelectorAll('.ant-switch, [role="switch"]')).filter(vis)
            .map(e=>{ let p=e, ctx=''; for(let i=0;i<4 && p;i++){ p=p.parentElement; if(p) ctx=(p.innerText||'').slice(0,40)+'|'+ctx; }
                      return {cls:(e.className||'').toString().slice(0,80), aria:e.getAttribute('aria-label')||'', ctx: ctx.slice(0,120)}; });
          const items = Array.from(document.querySelectorAll('.draggable-item')).slice(0,6).map(e=>({text:(e.innerText||'').replace(/\\n/g,' / ').slice(0,60), html:e.innerHTML.slice(0,260)}));
          return {switches, items, body:(document.body.innerText||'').slice(0,700)};
        }""")
        print(json.dumps(dump, ensure_ascii=False, indent=2)[:5000])


asyncio.run(main())
