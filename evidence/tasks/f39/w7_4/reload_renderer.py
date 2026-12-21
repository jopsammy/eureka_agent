# -*- coding: utf-8 -*-
"""W7-4 environment: reload the dev-47 renderer to release leaked renderer memory.
terminalRecordStore lives in the main process; terminalFacts persist in localStorage,
so both survive a renderer reload. Not a test assertion; bounded.
"""
import asyncio, json, os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common
import live_common as L


async def main():
    before = L.free_mb()
    async with L.C.Cdp() as cdp:
        # confirm current nav
        st = await common.snapshot(cdp)
        print("nav_before", st.get("navMode"), st.get("navCurrent"))
        await cdp.cmd("Page.reload", {"ignoreCache": False}, timeout=15)
    # wait for page ready + agents route
    ok = False
    t0 = time.monotonic()
    while time.monotonic() - t0 < 40:
        try:
            async with L.C.Cdp() as cdp:
                a = await L.ensure_agents(cdp, 15)
                if a.get("ok"):
                    ok = True
                    break
        except Exception:
            pass
        await asyncio.sleep(2)
    after = L.free_mb()
    print(json.dumps({"reloaded": ok, "avail_before_mb": before, "avail_after_mb": after,
                      "waited_s": round(time.monotonic() - t0, 1)}, ensure_ascii=False))


asyncio.run(main())
