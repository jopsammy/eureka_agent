# -*- coding: utf-8 -*-
"""diag8: 点击 eureka 智能体卡片头部激活"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev, GET_ACTIVE_JS

async def main():
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        idx = await ev(page, """(() => {
          const cands = Array.from(document.querySelectorAll('div')).filter(e => {
            const t = (e.textContent || '').trim();
            return t.startsWith('⭐') && t.includes('eureka') && t.length < 20;
          });
          if (!cands.length) return -1;
          const all = Array.from(document.querySelectorAll('div'));
          return all.indexOf(cands[0]);
        })()""")
        print("agent header idx:", idx)
        if isinstance(idx, int) and idx >= 0:
            await page.locator("div").nth(idx).click(timeout=8000)
            await asyncio.sleep(3)
            print("after click:", json.dumps(await ev(page, GET_ACTIVE_JS)))
            print("textarea:", await ev(page, "document.querySelectorAll('textarea').length"))
            print("hash:", await ev(page, "location.hash"))
            await page.screenshot(path="wdiag8_after.png")

asyncio.run(main())
