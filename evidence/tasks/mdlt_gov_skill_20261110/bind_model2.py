# -*- coding: utf-8 -*-
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright
from pw_prewarm import prewarm
import requests

CDP = 9382
API = 23382


async def close_modals(page):
    for _ in range(4):
        n = await page.evaluate("() => document.querySelectorAll('.ant-modal-content, .ant-message-notice').length")
        if not n:
            return
        try:
            await page.keyboard.press("Escape")
        except Exception:
            pass
        await asyncio.sleep(0.6)


async def mouse_click_locator(page, loc):
    box = await loc.bounding_box()
    if not box:
        return False
    await page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    return True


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
        await page.evaluate("()=>{location.hash='#/agents'}")
        await asyncio.sleep(2.0)
        await close_modals(page)
        await asyncio.sleep(0.5)

        btn = page.get_by_role("button", name="选择模型").first
        out["btn_visible"] = await btn.is_visible()
        out["btn_box"] = await btn.bounding_box()
        out["clicked_by_mouse"] = await mouse_click_locator(page, btn)
        await asyncio.sleep(1.2)
        items = await page.evaluate("""() => {
          const vis = e => e && e.offsetParent !== null;
          const panels = Array.from(document.querySelectorAll('.ant-dropdown, .ant-popover, [role="dialog"], .ant-modal, .ant-select-dropdown')).filter(vis);
          const texts = [];
          for (const p of panels) for (const el of p.querySelectorAll('*')) {
            const t=(el.innerText||'').trim();
            if (t && t.length<60 && el.children.length===0) texts.push(t);
          }
          return [...new Set(texts)].slice(0,60);
        }""")
        out["dropdown_texts"] = items
        target = page.get_by_text("deepseek-v4-flash", exact=True).first
        if await target.count() > 0 and await target.is_visible():
            out["picked_by_mouse"] = await mouse_click_locator(page, target)
        else:
            out["picked_by_mouse"] = "target_not_visible"
        await asyncio.sleep(2.0)

        api_key = await page.evaluate("""async () => { try { const s=await window.api.apiServer.getStatus(); return (s&&s.config&&s.config.apiKey)||''; } catch(e){ return ''; } }""")
        hdr = {"x-api-key": api_key} if api_key else {}
        r = requests.get("http://127.0.0.1:%d/v1/agents" % API, timeout=8, headers=hdr)
        data = r.json() if r.status_code == 200 else {}
        out["eureka_agents"] = [{"id": a.get("id"), "name": a.get("name"), "model": a.get("model")} for a in data.get("data", []) if a.get("type") == "eureka"]
        out["ui_tail"] = await page.evaluate("""() => (document.body.innerText||'').slice(-400)""")
        print(json.dumps(out, ensure_ascii=False, indent=2)[:4000])


asyncio.run(main())
