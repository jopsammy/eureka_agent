# -*- coding: utf-8 -*-
"""W7-4 forensic: read terminalFacts for the real root + store records for B."""
import asyncio, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common
import live_common as L

ROOT = sys.argv[1] if len(sys.argv) > 1 else "session_1794095262542_b268i1w2b"
B = sys.argv[2] if len(sys.argv) > 2 else "session_1794095269493_p4yymowmo"


async def main():
    async with L.C.Cdp() as cdp:
        await L.ensure_agents(cdp, 20)
        f = await common.facts_of(cdp, ROOT)
        print("facts:", json.dumps(f, ensure_ascii=False, indent=1)[:3000])
        s = await L.eval_async(cdp, common.store_list_js(B), timeout=15)
        recs = (s or {}).get("records") or []
        print("store count:", (s or {}).get("count"))
        for r in recs:
            print(" rec:", r.get("frameId"), "targetRunId=", r.get("targetRunId"),
                  "affected=", r.get("affected"),
                  "confirmedAt=", r.get("confirmedAt"))


asyncio.run(main())
