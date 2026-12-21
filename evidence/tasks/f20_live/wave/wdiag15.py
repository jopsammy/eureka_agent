# -*- coding: utf-8 -*-
"""diag15: agent 激活后会话自举观察"""
import asyncio, json, sys
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev, GET_ACTIVE_JS

async def main():
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        for i in range(8):
            await asyncio.sleep(2)
            a = await ev(page, GET_ACTIVE_JS)
            ta = await ev(page, "document.querySelectorAll('textarea').length")
            print(f"t+{(i+1)*2}s:", json.dumps(a), "textarea:", ta)
            if a.get("sessionId"):
                break

asyncio.run(main())
