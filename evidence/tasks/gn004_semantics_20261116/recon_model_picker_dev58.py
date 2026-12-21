# -*- coding: utf-8 -*-
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright
from pw_prewarm import prewarm

CDP = 9391


async def main():
    try:
        await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=15)
    except Exception:
        pass
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=10000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if "5231" in p.url), pages[0])
        await page.bring_to_front()
        clicked = await page.evaluate("""() => {
          const b = Array.from(document.querySelectorAll('button')).find(e=>e.offsetParent!==null && (e.innerText||'').includes('选择模型'));
          if (!b) return {found:false};
          b.click(); return {found:true};
        }""")
        await asyncio.sleep(1.5)
        dump = await page.evaluate("""() => {
          const panel = Array.from(document.querySelectorAll('.ant-dropdown, .ant-popover, [role="dialog"], .ant-modal'))
            .filter(e=>e.offsetParent!==null);
          const items = [];
          for (const p of panel) {
            for (const el of p.querySelectorAll('*')) {
              const t = (el.innerText||'').trim();
              if (t && t.length < 60 && el.children.length === 0) items.push({tag:el.tagName, cls:(el.className||'').toString().slice(0,40), text:t});
            }
          }
          return {panels: panel.length, items: items.slice(0, 120), text: document.body.innerText.slice(0,600)};
        }""")
        print(json.dumps({"clicked": clicked, "dump": dump}, ensure_ascii=False, indent=2)[:6000])


asyncio.run(main())
