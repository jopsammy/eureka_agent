# -*- coding: utf-8 -*-
"""diag12: tab 点击激活试验（智能体 / 会话）"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev, GET_ACTIVE_JS

async def click_div_text(page, text):
    idx = await ev(page, f"""(() => {{
      const els = Array.from(document.querySelectorAll('div,button'));
      const hit = els.find(e => (e.textContent || '').trim() === {json.dumps(text)} && (e.offsetWidth || e.offsetHeight));
      if (!hit) return -1;
      return els.indexOf(hit);
    }})()""")
    if isinstance(idx, int) and idx >= 0:
        await page.locator("div,button").nth(idx).click(timeout=8000)
        return True
    return False

async def main():
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        for tab in ("智能体", "会话"):
            ok = await click_div_text(page, tab)
            await asyncio.sleep(2.5)
            act = await ev(page, GET_ACTIVE_JS)
            print(f"after '{tab}' click (ok={ok}):", json.dumps(act))
        # 添加会话按钮（若在）
        ok = await click_div_text(page, "添加会话")
        await asyncio.sleep(2.5)
        print(f"after 添加会话 click (ok={ok}):", json.dumps(await ev(page, GET_ACTIVE_JS)))
        print("textarea:", await ev(page, "document.querySelectorAll('textarea').length"))

asyncio.run(main())
