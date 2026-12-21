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
        try:
            await page.reload(wait_until="domcontentloaded", timeout=15000)
            await asyncio.sleep(2.0)
        except Exception: pass
        # eureka on
        st=await page.evaluate("()=>{const s=window.store.getState(); return {m:!!(s.settings&&s.settings.madokaEnabled), h:location.hash};}")
        if not st.get("m"):
            try:
                await page.locator("[data-madoka-switch] span[role=switch]").first.click(timeout=5000)
            except Exception: pass
            await asyncio.sleep(3.0)
        await page.evaluate("()=>{location.hash='#/agents'}")
        await asyncio.sleep(2.0)
        # click cluster tree trigger by data-insp-path
        clicked=await page.evaluate("""() => {
          const els=Array.from(document.querySelectorAll('[data-insp-path*="ClusterTreeTrigger"]')).filter(e=>e.offsetParent!==null);
          const el=els[0]; if(!el) return {found:false};
          el.click(); return {found:true, tag:el.tagName, text:(el.innerText||'').slice(0,80)};
        }""")
        await asyncio.sleep(2.0)
        dump=await page.evaluate("""() => ({
          govMembers: Array.from(document.querySelectorAll('[data-gov-member]')).map(e=>({id:e.getAttribute('data-gov-member'), family:e.getAttribute('data-gov-family-of-member'), entry:e.getAttribute('data-gov-entry'), text:(e.innerText||'').slice(0,120)})),
          body:(document.body.innerText||'').slice(-1200)
        })""")
        print(json.dumps({"clicked":clicked,"dump":dump}, ensure_ascii=False, indent=2)[:6000])
asyncio.run(main())
