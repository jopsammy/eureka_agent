# -*- coding: utf-8 -*-
"""W5-C5 restore: real UI toggle back to eureka and verify eureka surfaces return.

Exit 0 = PASS, 1 = FAIL, 4 = UNDECIDABLE.
"""
import asyncio
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c5lib as L  # noqa: E402

OUT = L.OUTROOT / "restore_eureka"
OUT.mkdir(parents=True, exist_ok=True)


async def main():
    res = {"phase": "restore_eureka", "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "owners_before": L.owners()}
    c = None
    ws = None
    rc = 4
    try:
        c, ws = await asyncio.wait_for(L.connect(), timeout=20)
        st = await L.ensure_eureka(c, res)
        for _ in range(15):
            await asyncio.sleep(1.0)
            inv = await c.js(L.INVENTORY_EXPR)
            if inv.get("hash", "").find("/agents") >= 0 and (inv.get("counts") or {}).get("agentSidePanel", 0) > 0:
                break
        inv = await c.js(L.INVENTORY_EXPR)
        res["inventory"] = inv
        res["state"] = await c.js(L.STATE_EXPR)
        counts = inv.get("counts") or {}
        legs = {
            "madoka_eureka": inv.get("madoka") == "eureka",
            "route_agents": "/agents" in (inv.get("hash") or ""),
            "mode_tool_present": counts.get("modeTool", 0) > 0,
            "u6_global_mount_on": counts.get("u6MountOn", 0) > 0,
            "instance_badge_present": counts.get("instanceBadge", 0) > 0,
            "cluster_tree_present": counts.get("clusterTreeTrigger", 0) > 0,
            "spawn_button_present": counts.get("spawnBtn", 0) > 0,
        }
        res["legs"] = legs
        res["red_first"] = [L.red_first("mode_tool_present", legs["mode_tool_present"]),
                            L.red_first("u6_global_mount_on", legs["u6_global_mount_on"])]
        failed = [k for k, v in legs.items() if not v]
        if failed:
            res["three_value"] = "FAIL"
            res["reason"] = "restore failed legs: " + ",".join(failed)
            rc = 1
        else:
            res["three_value"] = "PASS"
            rc = 0
        await c.shot(OUT / "restore_eureka.png")
    finally:
        res["owners_after"] = L.owners()
        res["elapsed_s"] = L.el()
        (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print("VERDICT", json.dumps({"case": "restore_eureka", "three_value": res.get("three_value"),
                                     "reason": res.get("reason"),
                                     "legs_failed": [k for k, v in (res.get("legs") or {}).items() if not v],
                                     "elapsed": res.get("elapsed_s")}, ensure_ascii=False), flush=True)
        if c:
            await c.close()
        if ws:
            try:
                await ws.close()
            except Exception:
                pass
    raise SystemExit(rc)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        print("RESTORE_EXCEPTION", type(e).__name__, str(e)[:2000])
        raise SystemExit(4)
