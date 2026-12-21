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
        for h in ["#/settings/provider", "#/settings/model", "#/settings"]:
            await page.evaluate("(h)=>{location.hash=h}", h)
            await asyncio.sleep(2.0)
            info = await page.evaluate("""() => {
              const btns = Array.from(document.querySelectorAll('button')).filter(e=>e.offsetParent!==null)
                 .map(e=>({text:(e.innerText||'').trim().slice(0,30), cls:(e.className||'').toString().slice(0,40)}));
              return { hash: location.hash, text: (document.body.innerText||'').slice(0,900), buttons: btns.slice(0,60) };
            }""")
            print("=" * 25, h)
            print(json.dumps(info, ensure_ascii=False, indent=2)[:3000])


asyncio.run(main())
