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
        errors = []
        try:
            loc = page.get_by_text("深度求索", exact=True)
            n = await loc.count()
            await loc.first.click(timeout=5000)
            errors.append("clicked n=%d" % n)
        except Exception as e:
            errors.append("click_err:%s" % str(e)[:120])
        await asyncio.sleep(1.5)
        dump = await page.evaluate("""() => {
          const vis = e => e && e.offsetParent !== null;
          const inputs = Array.from(document.querySelectorAll('input')).filter(vis).map(e=>({type:e.type, ph:e.getAttribute('placeholder')||''}));
          const btns = Array.from(document.querySelectorAll('button')).filter(vis).map(e=>(e.innerText||'').trim()).filter(Boolean);
          return { body:(document.body.innerText||'').slice(0,600), inputs, btns };
        }""")
        print(json.dumps({"log": errors, "after": dump}, ensure_ascii=False, indent=2)[:3500])


asyncio.run(main())
