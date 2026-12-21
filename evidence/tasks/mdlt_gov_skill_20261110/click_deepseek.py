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

        res = await page.evaluate("""() => {
          const all = Array.from(document.querySelectorAll('*'));
          const hits = all.filter(e => (e.innerText||'').trim() === '深度求索');
          const deepest = hits.sort((a,b)=> (b.compareDocumentPosition(a) & 4 ? 1 : -1))[0];
          if (!deepest) return {found: false};
          const target = deepest.closest('[class*="draggable"], [class*="provider"], li, [role="listitem"], [class*="item"]') || deepest;
          for (const ev of ['mousedown','mouseup','click']) {
            target.dispatchEvent(new MouseEvent(ev, {bubbles:true, cancelable:true, view:window}));
          }
          return {found:true, targetTag:target.tagName, targetCls:(target.className||'').toString().slice(0,80)};
        }""")
        await asyncio.sleep(1.5)
        dump = await page.evaluate("""() => {
          const vis = e => e && e.offsetParent !== null;
          const inputs = Array.from(document.querySelectorAll('input')).filter(vis).map(e=>({type:e.type, ph:e.getAttribute('placeholder')||''}));
          const btns = Array.from(document.querySelectorAll('button')).filter(vis).map(e=>(e.innerText||'').trim()).filter(Boolean);
          return { body:(document.body.innerText||'').slice(0,700), inputs, btns };
        }""")
        print(json.dumps({"click": res, "after": dump}, ensure_ascii=False, indent=2)[:4000])


asyncio.run(main())
