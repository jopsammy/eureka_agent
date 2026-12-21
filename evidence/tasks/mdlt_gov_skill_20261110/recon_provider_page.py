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
        await asyncio.sleep(2.5)
        dump = await page.evaluate("""() => {
          const vis = e => e && e.offsetParent !== null;
          const els = Array.from(document.querySelectorAll('button,[role="button"],a,div[role="switch"],input'))
            .filter(vis)
            .map(e => ({tag:e.tagName, text:(e.innerText||'').trim().slice(0,30), title:e.getAttribute('title')||'',
                        aria:e.getAttribute('aria-label')||'', testid:e.getAttribute('data-testid')||'',
                        cls:(e.className||'').toString().slice(0,60), ph:e.getAttribute('placeholder')||''}));
          const runs = Array.from(document.querySelectorAll('.ant-empty, .ant-empty-description')).map(e=>(e.innerText||'').trim());
          return {hash:location.hash, body:(document.body.innerText||'').slice(0,1500), els: els.slice(0,120), empties:runs};
        }""")
        print(json.dumps(dump, ensure_ascii=False, indent=2)[:6000])


asyncio.run(main())
