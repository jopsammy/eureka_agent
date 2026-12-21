# -*- coding: utf-8 -*-
"""W7-4 forensic (read-only): query live terminalRecordStore for the Case-A tree."""
import asyncio, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common
import live_common as L

B = sys.argv[1] if len(sys.argv) > 1 else "session_1794095205536_i34slfz9e"
C = sys.argv[2] if len(sys.argv) > 2 else "session_1794095207507_j3xfx6pcf"
FRAME = sys.argv[3] if len(sys.argv) > 3 else "trm_764255a2-1bce-43c6-b595-260f8a2f53ec"
RUN1 = sys.argv[4] if len(sys.argv) > 4 else "run:session_1794095205536_i34slfz9e:1794095210702:1"


async def main():
    async with L.C.Cdp() as cdp:
        await L.ensure_agents(cdp, 20)
        g = await L.eval_async(cdp, common.store_get_js(B, RUN1, FRAME), timeout=15)
        print("get(B,run1,frame):", json.dumps(g, ensure_ascii=False)[:2500])
        lb = await L.eval_async(cdp, common.store_list_js(B), timeout=15)
        print("list(B):", json.dumps(lb, ensure_ascii=False)[:2500])
        lc = await L.eval_async(cdp, common.store_list_js(C), timeout=15)
        print("list(C):", json.dumps(lc, ensure_ascii=False)[:2500])
        introspect = r"""
        (() => { try { return { keys: Object.keys(window.api.agentSessionStream || {}) }; }
                 catch(e){ return {err:String(e)}; } })()
        """
        print("agentSessionStream keys:", json.dumps(await L.eval_async(cdp, introspect, timeout=10), ensure_ascii=False)[:800])
        facts = await common.facts_of(cdp, "session_1794095201235_xc0x6jtws")
        print("facts:", json.dumps(facts, ensure_ascii=False)[:2000])


asyncio.run(main())
