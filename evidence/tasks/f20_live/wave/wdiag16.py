# -*- coding: utf-8 -*-
"""diag16b: 页面 reload 自举恢复试验（简化版）"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev, GET_ACTIVE_JS

async def main():
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        before = await ev(page, "performance.timeOrigin")
        await page.reload(timeout=60000, wait_until="domcontentloaded")
        await asyncio.sleep(8)
        after_t0 = await ev(page, "performance.timeOrigin")
        print("timeOrigin before/after:", before, "/", after_t0, "changed:", before != after_t0)
        for i in range(10):
            await asyncio.sleep(2)
            a = await ev(page, GET_ACTIVE_JS)
            ta = await ev(page, "document.querySelectorAll('textarea').length")
            print(f"t+{(i+1)*2}s:", json.dumps(a), "textarea:", ta)
            if a.get("sessionId"):
                break

asyncio.run(main())
