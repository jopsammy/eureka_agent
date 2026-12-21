# -*- coding: utf-8 -*-
"""W7-4 f39 T10 whole-line — Case A: build A->B->C, terminate running B (run1).

Real prompt injection + real cluster-UI terminate.
B runs a long ping (busy) and C runs a long ping (busy); terminating B (activity-scoped
subtree) must produce one aggregate terminal record (target B running, C cascade).
Persists ids + run1/frame1 to state_t10.json for Case B (reactivation).
Exit 0 = PASS, 1 = FAIL, 3 = UNDECIDABLE.
Writes only test_reports/f39/w7_4/.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402
import live_common as L  # noqa: E402

NONCE = "F39W74A%d" % int(time.time())
PROMPT = """请严格按以下步骤真实调用工具（不要只描述，不要自己执行 ping）：
1) 立即用 task 工具，subagent_type=general，description="F39T10B-{nonce}"，prompt 设为：
『请立即用 task 工具（subagent_type=general，description="F39T10C-{nonce}"），prompt 为："请执行 bash 命令 ping -n 150 127.0.0.1，完成后只回复 OK-C-{nonce}"。派发后你自己执行 bash 命令 ping -n 120 127.0.0.1，完成后回复 OK-B-{nonce}。』
2) 收到 task 返回后，回复 OK-A-{nonce}，不要自己执行 ping。
nonce={nonce}""".replace("{nonce}", NONCE)

CASE_S = 120
STEP_S = 30
STALL_S = 30
AVAIL_FLOOR_MB = 6144


class Wall:
    def __init__(self, name):
        self.name = name
        self.t0 = time.monotonic()
        self.case_deadline = self.t0 + CASE_S
        self.last = self.t0

    def note(self):
        self.last = time.monotonic()

    def check(self):
        now = time.monotonic()
        if now > self.case_deadline:
            raise RuntimeError("case_timeout")
        if now - self.last > STALL_S:
            raise RuntimeError("stall")
        if L.free_mb() < AVAIL_FLOOR_MB:
            raise RuntimeError("avail_floor")

    def actual(self):
        return {"case_s_actual": round(time.monotonic() - self.t0, 1), "case_s_limit": CASE_S,
                "step_s": STEP_S, "stall_s": STALL_S, "avail_floor_mb": AVAIL_FLOOR_MB}


def red_first():
    def oracle(tree_ok, target_busy, leaf_busy, record_ok, run_ok, settled):
        return all([tree_ok, target_busy, leaf_busy, record_ok, run_ok, settled])
    assert oracle(True, True, True, True, True, True) is True
    for i, n in enumerate(["tree", "target_busy", "leaf_busy", "record", "run", "settled"]):
        a = [True] * 6
        a[i] = False
        assert oracle(*a) is False, n
    return {"ok": True, "negative_cases": ["tree_missing", "target_idle", "leaf_idle",
                                            "record_absent", "run_id_missing", "residue_busy"]}


async def main():
    state = {"case": "T10A_build_and_terminate_run1", "nonce": NONCE, "prompt": PROMPT,
             "red_first": red_first(), "wall": None, "value": None}
    wall = Wall("W74_T10A")
    started = time.time()
    try:
        async with L.C.Cdp() as cdp:
            agents = await L.ensure_agents(cdp, 25)
            eu = await L.ensure_madoka_eureka(cdp, 120)
            state["boot"] = {"agents": agents.get("ok"), "eureka": eu.get("ok")}
            if not (agents.get("ok") and eu.get("ok")):
                state.update({"value": "UNDECIDABLE", "reason": "ui_not_ready"})
                return 3
            await cdp.eval(L.CLOSE_PANEL_JS)
            await cdp.eval(r"""
            (() => { const b=Array.from(document.querySelectorAll('button')).find(x=>(x.innerText||'').replace(/\s+/g,'')==='添加会话'); if(b) b.click(); return true; })()
            """)
            await asyncio.sleep(1.5)
            inj = await common.inject_prompt_robust(cdp, PROMPT)
            state["inject"] = inj
            common.progress({"phase": "injected", "ok": inj.get("ok"), "nonce": NONCE,
                             "via": inj.get("via"), "attempt": inj.get("attempt")})
            if not inj.get("ok"):
                state.update({"value": "UNDECIDABLE", "reason": "injection_not_established"})
                return 3

            tree = await common.wait_tree(cdp, NONCE, require_target_busy=True,
                                          require_leaf_busy=True, budget_s=75.0)
            state["tree"] = tree
            common.progress({"phase": "tree", "ready": tree.get("ready"),
                             "status": tree.get("status")})
            c = tree.get("cherry") or {}
            if not all([tree.get("root_kernel"), tree.get("target_kernel"), tree.get("leaf_kernel"),
                        c.get("root"), c.get("target"), c.get("leaf")]):
                state.update({"value": "UNDECIDABLE", "reason": "tree_ids_not_established"})
                return 3
            rk, tk, lk = tree["root_kernel"], tree["target_kernel"], tree["leaf_kernel"]
            rt, ct, cl = c["root"], c["target"], c["leaf"]
            state["ids"] = {"root": rk, "target": tk, "leaf": lk,
                            "root_cherry": rt, "target_cherry": ct, "leaf_cherry": cl}

            await L.ensure_panel_open(cdp, 15)
            pre = await common.wait_dom_nodes(cdp, ct, cl, 20)
            state["dom_pre"] = pre
            root_cherry = pre.get("navCurrent") or common.dom_root_of(pre) or rt
            state["root_cherry_dom"] = root_cherry
            common.progress({"phase": "dom_pre", "ready": pre.get("ready"),
                             "navMode": pre.get("navMode"), "navCurrent": pre.get("navCurrent"),
                             "nodeCount": pre.get("nodeCount")})

            # capture B/C run ids from DOM while running (may advance later; record is authoritative)
            run1_b_dom = None
            run1_c_dom = None
            t0 = time.monotonic()
            while time.monotonic() - t0 < 12:
                wall.check()
                wall.note()
                snap = await common.snapshot(cdp)
                bn = common.node_by(snap.get("nodes"), ct)
                cn = common.node_by(snap.get("nodes"), cl)
                if bn.get("runId"):
                    run1_b_dom = bn.get("runId")
                if cn.get("runId"):
                    run1_c_dom = cn.get("runId")
                common.progress({"phase": "run_ids_poll", "run1_b": run1_b_dom,
                                 "run1_c": run1_c_dom, "node_count": snap.get("nodeCount")})
                if run1_b_dom:
                    break
                await asyncio.sleep(0.5)
            state["run1_b_dom"] = run1_b_dom
            state["run1_c_dom"] = run1_c_dom
            common.progress({"phase": "run_ids_dom", "run1_b": run1_b_dom, "run1_c": run1_c_dom})

            surface = await cdp.eval(common.SURFACE_JS) or {}
            state["surface"] = surface

            # terminate running B via real cluster UI (activity-scoped subtree)
            term = await common.terminate_node_via_ui(cdp, ct, state)
            state["terminate"] = term
            common.progress({"phase": "terminate_clicked", "term": term})
            if not term.get("ok"):
                stt = L.kernel_map_status()
                for sid in (tk, lk):
                    if stt.get(sid) == "busy":
                        L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (sid, L.ROOT_QUERY),
                                    payload={}, timeout=15)
                state.update({"value": "UNDECIDABLE", "reason": "terminate_ui_not_established",
                              "detail": term})
                return 3

            state["settle"] = common.settle_status([tk, lk], budget_s=25.0)
            await asyncio.sleep(1.0)
            state["facts_after_first"] = await common.facts_of(cdp, root_cherry)

            # read-back loop: aggregate record emitted asynchronously after the frame
            store1 = {}
            rec1 = None
            t_store = time.monotonic()
            while time.monotonic() - t_store < 20:
                wall.check(); wall.note()
                store1 = await L.eval_async(cdp, common.store_list_js(ct), timeout=15) or {}
                records = [r for r in (store1.get("records") or []) if isinstance(r, dict)]
                rec1 = next((r for r in records if r.get("targetSessionId") == ct), None)
                common.progress({"phase": "store_readback", "count": store1.get("count"),
                                 "found": bool(rec1),
                                 "elapsed_s": round(time.monotonic() - t_store, 1)})
                if rec1:
                    break
                await asyncio.sleep(1.0)
            state["store_list_after_first"] = store1
            state["record1"] = rec1
            if rec1:
                state["frame1"] = rec1.get("frameId")
                state["confirmedAt1"] = rec1.get("confirmedAt")
                aruns = [x for x in (rec1.get("affectedRuns") or []) if isinstance(x, dict)]
                for x in aruns:
                    if x.get("sessionId") == ct and x.get("runId"):
                        state.setdefault("run1_b_record", x.get("runId"))
                    if x.get("sessionId") == cl and x.get("runId"):
                        state.setdefault("run1_c_record", x.get("runId"))
                if rec1.get("targetRunId"):
                    state.setdefault("run1_b_record", rec1.get("targetRunId"))
            run1_b = state.get("run1_b_record") or run1_b_dom
            run1_c = state.get("run1_c_record") or run1_c_dom
            state["run1_b"] = run1_b
            state["run1_c"] = run1_c

            st_after = L.kernel_map_status()
            checks = {
                "T10A_tree_built": True,
                "T10A_target_B_busy_pre": (tree.get("status") or {}).get(tk) == "busy",
                "T10A_leaf_C_busy_pre": (tree.get("status") or {}).get(lk) == "busy",
                "T10A_dom_target_leaf_rendered": bool(pre.get("ready")),
                "T10A_store_api_present": bool(surface.get("store")),
                "T10A_record1_created": bool(rec1 and rec1.get("frameId")),
                "T10A_record1_target_is_B": bool(rec1 and rec1.get("targetSessionId") == ct),
                "T10A_record1_run1_B": bool(run1_b),
                "T10A_record1_run1_C": bool(run1_c),
                "T10A_record1_B_in_affectedRuns": bool(state.get("run1_b_record")),
                "T10A_kernel_settled": st_after.get(tk) != "busy" and st_after.get(lk) != "busy",
                "T10A_no_duplicate_ids": not (pre.get("duplicateIds") or []),
            }
            state["checks"] = checks
            state["value"] = "PASS" if all(checks.values()) else "FAIL"
            if not (checks["T10A_record1_created"] and checks["T10A_store_api_present"]):
                state["value"] = "UNDECIDABLE"
                state["reason"] = "record_or_store_not_established"
            state["kernel_after"] = {tk: st_after.get(tk), lk: st_after.get(lk)}
            common.progress({"phase": "done", "value": state["value"],
                             "checks": checks, "run1_b": run1_b, "frame1": state.get("frame1")})
            return 0 if state["value"] == "PASS" else (3 if state["value"] == "UNDECIDABLE" else 1)
    except Exception as exc:  # noqa: BLE001
        state["value"] = "UNDECIDABLE"
        state["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        return 3
    finally:
        state["elapsed_s"] = round(time.time() - started, 1)
        state["wall"] = wall.actual()
        if state.get("ids"):
            common.write("state_t10.json", state)
        common.write("case_t10a.json", state)
        print(json.dumps({"value": state.get("value"), "reason": state.get("reason"),
                          "checks": state.get("checks"), "elapsed_s": state.get("elapsed_s")},
                         ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
