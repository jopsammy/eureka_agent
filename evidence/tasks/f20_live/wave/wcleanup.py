# -*- coding: utf-8 -*-
"""cleanup: keeper off + marker 清理"""
import asyncio, sys, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f20_live\wave")
from wlib import pw_connect, ev, keeper_off


async def main():
    async with pw_connect(do_prewarm=False) as w:
        print("keeper off:", await keeper_off(w.page))
        n = await ev(w.page, """(() => { document.querySelectorAll('[id^="__f20w"]').forEach(e => e.remove()); return document.querySelectorAll('[id^="__f20w"]').length; })()""")
        print("markers left after clean:", n)

asyncio.run(main())
