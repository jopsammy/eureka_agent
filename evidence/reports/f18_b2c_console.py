# -*- coding: utf-8 -*-
import asyncio
import json
import os
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))

from e1_cdp_lib import connect_page, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402


async def main():
    # vite 探活
    try:
        r = urllib.request.urlopen("http://127.0.0.1:5173/", timeout=8)
        log(f"vite http {r.status} bytes={len(r.read())}")
    except Exception as e:
        log(f"vite http err {e}")
    lock = cdp_lock("f18_b2c_console", expected_seconds=60)
    await asyncio.wait_for(lock.__aenter__(), timeout=60)
    try:
        async with connect_page() as cdp:
            logs = []
            q_console = cdp.listen("Runtime.consoleAPICalled")
            q_exc = cdp.listen("Runtime.exceptionThrown")
            q_log = cdp.listen("Log.entryAdded")
            await cdp.send("Runtime.enable", timeout=8)
            await cdp.send("Log.enable", timeout=8)
            await asyncio.sleep(3.0)
            for q, tag in ((q_console, "console"), (q_exc, "exc"), (q_log, "log")):
                while not q.empty():
                    m = q.get_nowait()
                    logs.append({"kind": tag, "data": json.dumps(m, ensure_ascii=False)[:300]})
            for l in logs[-25:]:
                print(json.dumps(l, ensure_ascii=False))
            print("n_logs =", len(logs))
    finally:
        await lock.__aexit__(None, None, None)


asyncio.run(main())
