# -*- coding: utf-8 -*-
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright
from pw_prewarm import prewarm

CDP=9391; VITE="5231"
async def main():
    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d"%CDP), timeout=15)
    except Exception: pass
    async with async_playwright() as pw:
        b=await pw.chromium.connect_over_cdp("http://127.0.0.1:%d"%CDP, timeout=10000)
        pages=[p for ctx in b.contexts for p in ctx.pages]
        page=next((p for p in pages if VITE in p.url), pages[0])
        await page.bring_to_front()
        await page.evaluate("()=>{location.hash='#/agents'}")
        await asyncio.sleep(2.0)
        dump=await page.evaluate("""() => {
          const vis=e=>e&&e.offsetParent!==null;
          const hits=[];
          for (const e of document.querySelectorAll('*')) {
            if (!vis(e)) continue;
            const t=(e.innerText||'').trim();
            if (t.includes('集群树') && t.length<120) hits.push({tag:e.tagName, cls:String(e.className||'').slice(0,60), role:e.getAttribute('role'), title:e.getAttribute('title'), path:e.getAttribute('data-insp-path'), text:t.slice(0,100)});
          }
          return {hits:hits.slice(0,20), govMembers:document.querySelectorAll('[data-gov-member]').length, body:(document.body.innerText||'').slice(0,900)};
        }""")
        print(json.dumps(dump, ensure_ascii=False, indent=2)[:6000])
asyncio.run(main())
