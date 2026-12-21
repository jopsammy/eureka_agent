# -*- coding: utf-8 -*-
"""Freeze the CURRENT cluster tree identity (read-only) into _state/tree_state.json."""
import asyncio, json, os, sys, time
HERE = r"D:\eureka_agent\test_reports\r17_ui_falsify\_harness"
sys.path.insert(0, HERE)
import r17f_lib as L

OUT = os.path.join(L.OUTROOT, "_state", "tree_state.json")


async def main():
    async with L.C.Cdp() as cdp:
        st = await L.snap(cdp)
        if not (st.get("panel") or {}).get("open"):
            await L.click_real(cdp, "[data-cluster-tree-trigger]", "open panel")
            await L.wait_until(cdp, lambda s: (s.get("panel") or {}).get("open"), 10)
            st = await L.snap(cdp)
        root = None
        for n in st.get("nodes") or []:
            if n.get("role") == "root" or n.get("solver") == "true" or str(n.get("depth")) == "0":
                root = n
                break
        if not root:
            print(json.dumps({"ok": False, "reason": "no_root", "nodes": st.get("nodes")}))
            return
        BUSY = ("running", "busy", "writing", "working", "streaming")
        busy = [n for n in (st.get("nodes") or [])
                if n.get("id") != root.get("id")
                and str(n.get("terminated")).lower() != "true"
                and (str(n.get("state") or "").lower() in BUSY
                     or str(n.get("activity") or "").lower() in BUSY)]
        # root kernel: earliest session.created at/after the root cherry id (agents.db fallback)
        row = L.cherry_row(root.get("id"))
        kernel = (row or {}).get("kernel")
        tree = {"nonce": "FREEZE-%d" % L.now_ms(), "t_send": st.get("now"),
                "root_cherry": root.get("id"), "root_kernel": kernel,
                "root": root, "nodes": st.get("nodes") or [],
                "busy_ids": [n.get("id") for n in busy],
                "source": "freeze_current_tree",
                "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        L.write_json(OUT, tree)
        print(json.dumps({"ok": True, "node_count": st.get("nodeCount"),
                          "busy_n": len(busy), "root": root.get("id"),
                          "kids": [n.get("id") for n in busy]}, ensure_ascii=False))

asyncio.run(asyncio.wait_for(main(), 60))
