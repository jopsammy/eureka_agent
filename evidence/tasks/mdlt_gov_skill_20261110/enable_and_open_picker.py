# -*- coding: utf-8 -*-
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright
from pw_prewarm import prewarm

CDP = 9382


async def close_modals(page):
    for _ in range(3):
        n = await page.evaluate("() => document.querySelectorAll('.ant-modal-content').length")
        if not n:
            return
        try:
            await page.keyboard.press("Escape")
        except Exception:
            pass
        await asyncio.sleep(0.6)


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
        out = {}
        await page.evaluate("()=>{location.hash='#/settings/provider'}")
        await asyncio.sleep(1.5)
        await close_modals(page)
        # enable provider switch
        sw = page.locator(".ant-switch").first
        out["switch_count"] = await page.locator(".ant-switch").count()
        out["switch_before"] = await page.evaluate("""() => { const s=window.store.getState(); const p=(s.llm.providers||[]).find(x=>x.id==='deepseek'); return p?p.enabled:null; }""")
        try:
            await sw.click(timeout=5000)
        except Exception as e:
            out["switch_err"] = str(e)[:120]
        await asyncio.sleep(1.5)
        out["switch_after"] = await page.evaluate("""() => { const s=window.store.getState(); const p=(s.llm.providers||[]).find(x=>x.id==='deepseek'); return p?{enabled:p.enabled,models:(p.models||[]).map(m=>m.id)}:null; }""")

        # go to agents, open model picker
        await page.evaluate("()=>{location.hash='#/agents'}")
        await asyncio.sleep(2.5)
        try:
            await page.get_by_role("button", name="选择模型").first.click(timeout=5000)
            out["picker_clicked"] = True
        except Exception as e:
            out["picker_clicked"] = "err:" + str(e)[:100]
        await asyncio.sleep(1.5)
        dump = await page.evaluate("""() => {
          const vis = e => e && e.offsetParent !== null;
          const panels = Array.from(document.querySelectorAll('.ant-dropdown, .ant-popover, [role="dialog"], .ant-modal'))
            .filter(vis);
          const items = [];
          for (const p of panels) for (const el of p.querySelectorAll('*')) {
            const t=(el.innerText||'').trim();
            if (t && t.length<50 && el.children.length===0) items.push(t);
          }
          return {texts:[...new Set(items)].slice(0,80), body:(document.body.innerText||'').slice(0,700)};
        }""")
        out["picker"] = dump
        print(json.dumps(out, ensure_ascii=False, indent=2)[:5000])


asyncio.run(main())
