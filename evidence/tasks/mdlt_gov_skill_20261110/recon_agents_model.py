# -*- coding: utf-8 -*-
import asyncio, json, sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright
from pw_prewarm import prewarm

CDP = 9382


async def main():
    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
    except Exception as e:
        print("prewarm err", e)
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5222" in p.url), pages[0])
        await page.bring_to_front()
        info = await page.evaluate("""() => {
          const txt = document.body.innerText || '';
          const btns = Array.from(document.querySelectorAll('button,[role="button"],[role="combobox"],select')).filter(e=>e.offsetParent!==null);
          const modelish = btns.map(e=>({tag:e.tagName, text:(e.innerText||'').trim().slice(0,40), title:e.getAttribute('title')||'', cls:(e.className||'').toString().slice(0,50), sel:e.getAttribute('data-testid')||''}))
            .filter(x=>/模型|model|deepseek|选择/i.test(x.text + x.title + x.cls + x.sel));
          return { hash: location.hash, url: location.href, bodyHead: txt.slice(0,1200), modelish, selectCount: document.querySelectorAll('select').length,
                   comboboxCount: document.querySelectorAll('[role="combobox"]').length };
        }""")
        print(json.dumps(info, ensure_ascii=False, indent=2)[:4000])


asyncio.run(main())
