# -*- coding: utf-8 -*-
import asyncio, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
HERE = r"D:\eureka_agent\test_reports\f16_live"
sys.path.insert(0, os.path.join(HERE, "pw_probe"))
sys.path.insert(0, HERE)
from pw_lib import pw_connect, ev

async def main():
    async with pw_connect() as w:
        page = w.page
        errs = []
        page.on("pageerror", lambda e: errs.append({"msg": str(e)[:300], "stack": (e.stack or "")[:1200]}))
        try:
            await page.reload(wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            errs.append({"msg": "reload " + str(e)[:200], "stack": ""})
        await asyncio.sleep(8)
        print(json.dumps(errs[:5], ensure_ascii=False, indent=1))

asyncio.run(main())
