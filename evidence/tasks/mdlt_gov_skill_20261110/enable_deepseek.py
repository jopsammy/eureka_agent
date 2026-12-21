# -*- coding: utf-8 -*-
import asyncio, json, re, sys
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

        before = await page.evaluate("""() => { const s=window.store.getState(); const p=(s.llm.providers||[]).find(x=>x.id==='deepseek'); return p?{enabled:p.enabled, apiKey:!!p.apiKey, models:(p.models||[]).map(m=>m.id)}:null; }""")
        res = await page.evaluate("""() => {
          const items = Array.from(document.querySelectorAll('.draggable-item'));
          const it = items.find(e => (e.innerText||'').includes('深度求索'));
          if (!it) return {found:false};
          const sw = it.querySelector('.ant-switch, button[role="switch"]');
          if (!sw) return {found:true, switch:false, html: it.innerHTML.slice(0,300)};
          return {found:true, switch:true, cls:(sw.className||'').toString().slice(0,80)};
        }""")
        if res.get("switch"):
            # real click on the switch element inside that item
            loc = page.locator(".draggable-item").filter(has_text="深度求索").locator(".ant-switch, button[role='switch']").first
            try:
                await loc.click(timeout=5000)
            except Exception as e:
                print("switch_click_err", str(e)[:120])
        await asyncio.sleep(2.0)
        after = await page.evaluate("""() => { const s=window.store.getState(); const p=(s.llm.providers||[]).find(x=>x.id==='deepseek'); return p?{enabled:p.enabled, apiKey:!!p.apiKey, models:(p.models||[]).map(m=>m.id)}:null; }""")
        print(json.dumps({"res": res, "before": before, "after": after}, ensure_ascii=False, indent=2))


asyncio.run(main())
