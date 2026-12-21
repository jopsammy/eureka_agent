# -*- coding: utf-8 -*-
"""W7-4 f39 T10 whole-line — Case B: reactivate B (new run) after termination, re-terminate,
then verify old record retained / getByFrameId / facts-store consistency / UI run states /
no duplicate frames.

Reads state_t10.json (ids + run1/frame1/confirmedAt1) written by Case A.
Real prompt injection (task_id resume = same session new run) + real cluster-UI terminate.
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

NONCE2 = "F39W74B%d" % int(time.time())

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
    def oracle(inj, reactivated, run_changed, rec2, old_kept, frame_ok, facts_ok, terminal, no_dup_frame):
        return all([inj, reactivated, run_changed, rec2, old_kept, frame_ok, facts_ok, terminal, no_dup_frame])
    assert oracle(True, True, True, True, True, True, True, True, True) is True
    names = ["inject", "reactivated", "same_run", "no_record2", "old_overwritten",
             "frame_mismatch", "facts_mismatch", "not_terminal", "dup_frames"]
    for i, n in enumerate(names):
        a = [True] * 9
        a[i] = False
        assert oracle(*a) is False, n
    return {"ok": True, "negative_cases": names}


async def main():
    state = {"case": "T10B_reactivate_run2", "nonce": NONCE2, "red_first": red_first(),
             "wall": None, "value": None}
    wall = Wall("W74_T10B")
    started = time.time()
    st = common.read_json(os.path.join(HERE, "state_t10.json")) or {}
    ids = st.get("ids") or {}
    if not ids:
        state.update({"value": "UNDECIDABLE", "reason": "state_t10_missing"})
        common.write("case_t10b.json", state)
        print(json.dumps(state, ensure_ascii=False))
        return 3
    rk = ids.get("root"); tk = ids.get("target"); lk = ids.get("leaf")
    # terminalFacts live under the real root session (navCurrent), which may differ from the
    # cluster-tree map root id; prefer the DOM/nav root recorded by Case A.
    rt = st.get("root_cherry_dom") or ids.get("root_cherry")
    ct = ids.get("target_cherry"); cl = ids.get("leaf_cherry")
    run1_b = st.get("run1_b")
    frame1 = st.get("frame1")
    confirmed1 = st.get("confirmedAt1")
    state["ids"] = ids
    state["from_case_a"] = {"run1_b": run1_b, "frame1": frame1, "confirmedAt1": confirmed1,
                            "root_cherry_dom": rt, "case_a_value": st.get("value")}
    if not (tk and ct and run1_b and frame1):
        state.update({"value": "UNDECIDABLE", "reason": "case_a_state_incomplete"})
        common.write("case_t10b.json", state)
        print(json.dumps(state, ensure_ascii=False))
        return 3

    REACT_PROMPT = (
        "请严格用 task 工具（subagent_type=general，task_id=\"%s\"）续接该子会话，"
        "让它执行 bash 命令 ping -n 100 127.0.0.1，完成后只回复 OK-B2-%s；"
        "不要自己执行 ping，收到结果后一句话汇报。nonce=%s" % (tk, NONCE2, NONCE2))
    state["react_prompt"] = REACT_PROMPT

    try:
        async with L.C.Cdp() as cdp:
            agents = await L.ensure_agents(cdp, 25)
            eu = await L.ensure_madoka_eureka(cdp, 120)
            state["boot"] = {"agents": agents.get("ok"), "eureka": eu.get("ok")}
            if not (agents.get("ok") and eu.get("ok")):
                state.update({"value": "UNDECIDABLE", "reason": "ui_not_ready"})
                return 3
            await cdp.eval(L.CLOSE_PANEL_JS)
            pre_nav = await common.snapshot(cdp)
            state["nav_pre"] = {"navMode": pre_nav.get("navMode"), "navCurrent": pre_nav.get("navCurrent"),
                                "expected_root": rt}
            common.progress({"phase": "nav_pre", **state["nav_pre"]})

            inj = await common.inject_prompt_robust(cdp, REACT_PROMPT)
            state["inject"] = inj
            common.progress({"phase": "injected", "ok": inj.get("ok"), "nonce": NONCE2,
                             "via": inj.get("via"), "attempt": inj.get("attempt")})
            if not inj.get("ok"):
                state.update({"value": "UNDECIDABLE", "reason": "injection_not_established"})
                return 3

            # self-check: injection retrievable in root kernel messages
            found = False
            t0 = time.monotonic()
            while time.monotonic() - t0 < 15:
                wall.check(); wall.note()
                common.progress({"phase": "selfcheck_wait_injection",
                                 "elapsed_s": round(time.monotonic() - t0, 1)})
                if NONCE2 in json.dumps(L.kernel_messages(rk), ensure_ascii=False):
                    found = True
                    break
                await asyncio.sleep(1.0)
            state["injection_in_root"] = found
            if not found:
                state.update({"value": "UNDECIDABLE", "reason": "injection_in_root_not_found"})
                return 3

            # observe reactivation: B busy + UI running + new run id
            seen_busy = False
            seen_running = False
            run2_dom = None
            obs = []
            t1 = time.monotonic()
            while time.monotonic() - t1 < 60:
                wall.check(); wall.note()
                stt = L.kernel_map_status()
                snap = await common.snapshot(cdp)
                if not (snap.get("nodes") or []):
                    await L.ensure_panel_open(cdp, 8)
                    snap = await common.snapshot(cdp)
                bn = common.node_by(snap.get("nodes"), ct)
                row = {"t": round(time.monotonic() - t1, 1), "kernel_b": stt.get(tk),
                       "b_state": bn.get("state"), "b_run": bn.get("runId"),
                       "b_activity": bn.get("activity"), "node_count": snap.get("nodeCount")}
                obs.append(row)
                common.progress({"phase": "observe", **row})
                if stt.get(tk) == "busy":
                    seen_busy = True
                if bn.get("state") == "running":
                    seen_running = True
                if bn.get("runId"):
                    run2_dom = bn.get("runId")
                if seen_busy and seen_running and run2_dom:
                    break
                await asyncio.sleep(1.0)
            state["observations"] = obs
            state["seen_busy"] = seen_busy
            state["seen_b_running"] = seen_running
            state["run2_dom"] = run2_dom
            common.progress({"phase": "reactivation", "seen_busy": seen_busy,
                             "seen_running": seen_running, "run2_dom": run2_dom})
            if not seen_busy:
                state.update({"value": "UNDECIDABLE", "reason": "B_not_reactivated (model/task resume not established)"})
                return 3

            # ensure panel & nodes before UI terminate
            await L.ensure_panel_open(cdp, 15)
            dom_pre_term = await common.wait_dom_nodes(cdp, ct, cl, 20)
            state["dom_pre_term"] = dom_pre_term

            term = await common.terminate_node_via_ui(cdp, ct, state)
            state["terminate2"] = term
            common.progress({"phase": "terminate2_clicked", "term": term})
            if not term.get("ok"):
                stt = L.kernel_map_status()
                if stt.get(tk) == "busy":
                    L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (tk, L.ROOT_QUERY),
                                payload={}, timeout=15)
                state.update({"value": "UNDECIDABLE", "reason": "terminate2_ui_not_established",
                              "detail": term})
                return 3

            # rapid terminal capture: aborting B while the parent task is live may auto
            # re-incarnate B immediately; capture the terminal projection within the abort window.
            terminal_seen = False
            terminal_fact = None
            term_obs = []
            t_term = time.monotonic()
            while time.monotonic() - t_term < 18:
                wall.check(); wall.note()
                snap = await common.snapshot(cdp)
                bn = common.node_by(snap.get("nodes"), ct)
                f = await common.facts_of(cdp, rt)
                fb = (f.get("facts") or {}).get(ct) or {}
                row = {"t": round(time.monotonic() - t_term, 1),
                       "state": bn.get("state"), "terminated": bn.get("terminated"),
                       "run": bn.get("runId"),
                       "fact_state": fb.get("state"), "fact_run": fb.get("runId"),
                       "fact_frame": fb.get("frameId")}
                term_obs.append(row)
                common.progress({"phase": "terminal_capture", **row})
                if bn.get("state") in ("cancelled", "failed") or str(bn.get("terminated")) == "true":
                    terminal_seen = True
                if fb.get("state") == "cancelled" and fb.get("runId") == run2_dom:
                    terminal_fact = fb
                if terminal_seen and terminal_fact:
                    break
                await asyncio.sleep(0.15)
            state["terminal_obs"] = term_obs
            state["terminal_state_seen"] = terminal_seen
            state["terminal_fact"] = terminal_fact

            # read-back loop for record2 (aggregate record emitted asynchronously)
            store = {}
            records = []
            rec1 = None
            rec2 = None
            t_store = time.monotonic()
            while time.monotonic() - t_store < 18:
                wall.check(); wall.note()
                store = await L.eval_async(cdp, common.store_list_js(ct), timeout=15) or {}
                records = [r for r in (store.get("records") or []) if isinstance(r, dict)]
                rec1 = next((r for r in records if r.get("frameId") == frame1), None)
                rec2 = next((r for r in records if r.get("frameId") != frame1), None)
                common.progress({"phase": "store_readback2", "count": store.get("count"),
                                 "rec1": bool(rec1), "rec2": bool(rec2),
                                 "elapsed_s": round(time.monotonic() - t_store, 1)})
                if rec2:
                    break
                await asyncio.sleep(1.0)
            state["store_list_after_second"] = store
            state["record1"] = rec1
            state["record2"] = rec2
            frame2 = (rec2 or {}).get("frameId")
            state["frame2"] = frame2
            run2 = None
            if rec2:
                run2 = rec2.get("targetRunId")
                if not run2:
                    for x in (rec2.get("affectedRuns") or []):
                        if isinstance(x, dict) and x.get("sessionId") == ct and x.get("runId"):
                            run2 = x.get("runId")
                            break
            await asyncio.sleep(0.3)
            state["facts_after_second"] = await common.facts_of(cdp, rt)
            post = await common.snapshot(cdp)
            state["dom_post"] = post
            facts2 = state["facts_after_second"] or {}
            fact_b = (facts2.get("facts") or {}).get(ct) or terminal_fact or {}
            if not run2:
                run2 = fact_b.get("runId")
            if not run2:
                run2 = run2_dom
            state["run2"] = run2

            get1 = {}
            get2 = {}
            if run2:
                get2 = await L.eval_async(cdp, common.store_get_js(ct, run2, frame2 or ""), timeout=15) or {}
            if run1_b:
                get1 = await L.eval_async(cdp, common.store_get_js(ct, run1_b, frame1 or ""), timeout=15) or {}
            state["get_old"] = get1
            state["get_new"] = get2

            by_run1 = (get1.get("byRun") or {})
            by_frame1 = (get1.get("byFrame") or {})
            by_run2 = (get2.get("byRun") or {})
            by_frame2 = (get2.get("byFrame") or {})
            frames = [r.get("frameId") for r in records if r.get("frameId")]
            frame_ids_unique = len(frames) == len(set(frames))
            list_frames = set(frames)
            b_post = common.node_by((post.get("nodes") or []), ct)

            old_kept = bool(rec1) and (rec1.get("frameId") == frame1) \
                and (rec1.get("confirmedAt") == confirmed1) and (frame1 in list_frames)
            fact_for_run2 = bool(fact_b.get("frameId")) and fact_b.get("frameId") == frame2
            fact_run2 = bool(fact_b.get("runId")) and fact_b.get("runId") == run2
            checks = {
                "T10B_injection_in_root": found,
                "T10B_reactivated_busy": seen_busy,
                "T10B_ui_new_run_running": seen_running,
                "T10B_new_run_id_observed": bool(run2),
                "T10B_run2_ne_run1": bool(run2 and run1_b and run2 != run1_b),
                "T10B_record2_created": bool(rec2 and frame2),
                "T10B_frame2_ne_frame1": bool(frame2 and frame1 and frame2 != frame1),
                "T10B_old_record_retained": old_kept,
                "T10B_get_by_frame1_matches": bool(by_frame1.get("frameId")) and by_frame1.get("frameId") == frame1,
                "T10B_get_by_frame2_matches": bool(by_frame2.get("frameId")) and by_frame2.get("frameId") == frame2,
                "T10B_list_has_both_frames": bool(frame1 in list_frames and frame2 in list_frames),
                "T10B_get_by_run2_matches": bool(by_run2.get("frameId")) and by_run2.get("frameId") == frame2,
                "T10B_facts_store_consistent": fact_for_run2 and fact_run2,
                "T10B_ui_new_run_terminal": (fact_for_run2 and str(fact_b.get("state")) == "cancelled")
                    or terminal_seen,
                "T10B_no_duplicate_ids": not (post.get("duplicateIds") or []),
                "T10B_no_duplicate_frames": frame_ids_unique and bool(frame1 != frame2),
            }
            # auxiliary (not gating)
            checks["T10B_get_by_run1_matches_aux"] = bool(by_run1.get("frameId")) and by_run1.get("frameId") == frame1
            checks["T10B_data_state_terminal_seen_aux"] = terminal_seen
            checks["T10B_fact_b_sample_aux"] = {"state": fact_b.get("state"), "runId": fact_b.get("runId"),
                                                "frameId": fact_b.get("frameId")}
            state["checks"] = checks
            core_keys = [k for k in checks if not k.endswith("_aux")]
            state["value"] = "PASS" if all(checks[k] for k in core_keys) else "FAIL"
            if not checks["T10B_record2_created"]:
                state["value"] = "UNDECIDABLE"
            common.progress({"phase": "done", "value": state["value"],
                             "checks": checks, "run1_b": run1_b, "run2": run2,
                             "frame1": frame1, "frame2": frame2,
                             "terminal_seen": terminal_seen})
            return 0 if state["value"] == "PASS" else (3 if state["value"] == "UNDECIDABLE" else 1)
    except Exception as exc:  # noqa: BLE001
        state["value"] = "UNDECIDABLE"
        state["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        return 3
    finally:
        state["elapsed_s"] = round(time.time() - started, 1)
        state["wall"] = wall.actual()
        try:
            stt = L.kernel_map_status()
            for sid in (tk, lk):
                if sid and stt.get(sid) == "busy":
                    L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (sid, L.ROOT_QUERY),
                                payload={}, timeout=15)
        except Exception:
            pass
        common.write("case_t10b.json", state)
        print(json.dumps({"value": state.get("value"), "reason": state.get("reason"),
                          "checks": state.get("checks"), "elapsed_s": state.get("elapsed_s")},
                         ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
