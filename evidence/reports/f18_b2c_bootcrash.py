# -*- coding: utf-8 -*-
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))

from e1_cdp_lib import connect_page, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402


async def main():
    ev = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "case": "boot_crash_attribution"}
    lock = cdp_lock("f18_b2c_bootcrash", expected_seconds=60)
    await asyncio.wait_for(lock.__aenter__(), timeout=60)
    try:
        async with connect_page() as cdp:
            q_exc = cdp.listen("Runtime.exceptionThrown")
            await cdp.send("Runtime.enable", timeout=8)
            await cdp.send("Page.enable", timeout=8)
            await cdp.send("Page.reload", {"ignoreCache": False}, timeout=10)
            await asyncio.sleep(6.0)
            excs = []
            while not q_exc.empty():
                m = q_exc.get_nowait()
                d = m.get("exceptionDetails", {})
                exc = d.get("exception") or {}
                frames = (d.get("stackTrace") or {}).get("callFrames", [])
                excs.append({
                    "text": d.get("text"),
                    "description": (exc.get("description") or "")[:600],
                    "top_frames": [{"f": fr.get("functionName"), "url": (fr.get("url") or "")[-90:],
                                    "line": fr.get("lineNumber")} for fr in frames[:6]],
                })
            ev["exceptions"] = excs
            ev["react_probe"] = await cdp.eval_js(r"""(() => ({
              rootChildren: document.getElementById('root') ? document.getElementById('root').children.length : -1,
              bodyText: (document.body.innerText || '').length,
              scripts: Array.from(document.scripts).length
            }))()""")
    finally:
        await lock.__aexit__(None, None, None)
    path = os.path.join(HERE, "f18_b2c_bootcrash.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)
    print(json.dumps(ev, ensure_ascii=False, indent=1))


asyncio.run(main())
