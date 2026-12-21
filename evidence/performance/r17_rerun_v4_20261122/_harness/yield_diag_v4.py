# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf YIELD — Phase 1 READ-ONLY diagnosis.

Aggregates the V8 sample set (runs/R17_ROOT_N21V8) into:
  * per-case phase timing (inject / gate / terminal / flip / bind / total)
  * tree_short sub-classification from kernel truth DB (tool.call fanout vs
    partial fanout vs model no-response vs DOM projection stall)
  * injection-failure phase breakdown
  * candidate root causes (labelled `candidate`; never conclusions)

No stack is started; the truth DB is opened read-only (mode=ro). Writes only
`yield_diag.json` next to this file.
"""
import json
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(os.path.dirname(HERE), "runs", "R17_ROOT_N21V8")
DB = os.path.join(os.path.dirname(os.path.dirname(HERE)), "r17", "arms", "clean",
                  "kernel-data-70", "truth_eureka.db")
OUT = os.path.join(HERE, "yield_diag.json")


def _ro_connect():
    if not os.path.exists(DB):
        return None
    return sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)


def _truth_fanout(con, rk):
    """Return {assistant_msgs, total_task_calls, first_turn_task, child_sessions,
    first_task_after_root_s} from the kernel truth DB for root kernel id `rk`."""
    if con is None or not rk:
        return None
    rows = con.execute(
        "select seq, type, data, appended_at_ms from event where aggregate_id=? "
        "order by seq", (rk,)).fetchall()
    msg_order = []
    calls_by_msg = {}
    total_task = 0
    first_task_ts = None
    root_create_ts = None
    for seq, typ, data, ts in rows:
        d = json.loads(data)
        if typ == "session.created" and root_create_ts is None:
            root_create_ts = ts
        elif typ == "message.assistant":
            mid = d.get("message_id")
            msg_order.append(mid)
            calls_by_msg.setdefault(mid, [])
        elif typ == "tool.call":
            mid = d.get("message_id")
            calls_by_msg.setdefault(mid, []).append(d.get("name"))
            if d.get("name") == "task":
                total_task += 1
                if first_task_ts is None:
                    first_task_ts = ts
    first_turn_task = 0
    for mid in msg_order:
        n = sum(1 for x in (calls_by_msg.get(mid) or []) if x == "task")
        first_turn_task = n
        break
    kids = con.execute(
        "select data from event where type='session.created'").fetchall()
    child_n = 0
    for (data,) in kids:
        try:
            if json.loads(data).get("parentID") == rk:
                child_n += 1
        except Exception:
            pass
    return {
        "assistant_msgs": len(msg_order),
        "total_task_calls": total_task,
        "first_turn_task": first_turn_task,
        "child_sessions": child_n,
        "first_task_after_root_s": (round((first_task_ts - root_create_ts) / 1000.0, 1)
                                    if first_task_ts and root_create_ts else None),
    }


def _tree_short_subclass(fan, sp):
    """Turn the raw truth-DB fan-out into an evidence-derived sub-class.
    Returns (subclass, evidence). Pure label; no conclusion."""
    pts = sp.get("poll_trace_summary") or {}
    pt = sp.get("poll_trace") or []
    dom_errs = sum(1 for p in sp.get("poll_errors") or [] if p.get("outcome") == "dom_error")
    max_node = pts.get("max_node") or 0
    root = sp.get("root") or {}
    if not root.get("kernel"):
        return "root_k_pending", {"root_kernel": None, "max_node": max_node}
    if fan is None:
        return "unknown_no_truth", {}
    if fan["assistant_msgs"] == 0:
        return "model_no_response", {"assistant_msgs": 0, "busy_polls":
                                     pts.get("busy_polls")}
    if fan["first_turn_task"] >= 3 and fan["child_sessions"] >= fan["first_turn_task"]:
        # full fan-out materialised in kernel but the DOM gate exited early / stalled
        return "dom_projection_stall", {
            "first_turn_task": fan["first_turn_task"],
            "child_sessions": fan["child_sessions"],
            "max_node": max_node, "dom_errors": dom_errs}
    if fan["first_turn_task"] >= 3 and fan["child_sessions"] < fan["first_turn_task"]:
        return "partial_fanout", {
            "first_turn_task": fan["first_turn_task"],
            "child_sessions": fan["child_sessions"], "max_node": max_node}
    if fan["first_turn_task"] <= 1:
        return "model_no_fanout", {"first_turn_task": fan["first_turn_task"],
                                   "max_node": max_node}
    return "other", dict(fan)


def main():
    con = _ro_connect()
    cases = []
    dirs = [d for d in os.listdir(BASE) if d.startswith("R17ROOTV4-")
            and os.path.isdir(os.path.join(BASE, d))]
    for d in sorted(dirs):
        cdir = os.path.join(BASE, d)
        sp_path = os.path.join(cdir, "run", "stop_pilot.json")
        try:
            s = json.load(open(os.path.join(cdir, "sample.json"), encoding="utf-8"))
        except Exception:
            s = {}
        try:
            sp = json.load(open(sp_path, encoding="utf-8"))
        except Exception:
            sp = {}
        steps = {e.get("step"): e.get("elapsed_ms")
                 for e in (sp.get("step_events") or [])}
        pt = sp.get("poll_trace") or []
        gate_ms = int(pt[-1]["t_s"] * 1000) if pt else None
        root_k = (sp.get("root") or {}).get("kernel")
        fan = _truth_fanout(con, root_k) if root_k else None
        inj = sp.get("inject") or {}
        inj_steps = ((inj.get("detail") or {}).get("steps") or [])
        failed_inj_phase = None
        for st in inj_steps:
            if st.get("ok") is False:
                failed_inj_phase = st.get("step")
                break
        invalid_reason = s.get("invalid_reason")
        rec = {
            "case": d,
            "verdict": s.get("verdict"),
            "valid": s.get("valid"),
            "invalid_reason": invalid_reason,
            "invalid_class": s.get("invalid_class"),
            "natural_completion": s.get("natural_completion"),
            "wall_ms": (round(s.get("wall_actual_s") * 1000) if s.get("wall_actual_s")
                        else None),
            "bind_ms": steps.get("bind_active_root"),
            "inject_ms": steps.get("inject_prompt"),
            "gate_ms": gate_ms,
            "terminal_wait_ms": (sp.get("terminal") or {}).get("waited_ms"),
            "flip_observe_s": sp.get("flip_observe_elapsed_s"),
            "max_node": (sp.get("poll_trace_summary") or {}).get("max_node"),
            "max_label": (sp.get("poll_trace_summary") or {}).get("max_label"),
            "fs_entered": bool(sp.get("fs_entered")),
            "polls": sp.get("polls"),
            "poll_stats": sp.get("poll_stats"),
            "dom_errors": sum(1 for p in (sp.get("poll_errors") or [])
                              if p.get("outcome") == "dom_error"),
            "inject_ok": inj.get("ok"),
            "inject_submitted": inj.get("submitted"),
            "inject_phase": inj.get("phase"),
            "inject_failed_phase": failed_inj_phase,
            "inject_attempt_n": inj.get("attempts"),
            "gate_budget_s": sp.get("gate_budget_s"),
            "gate_window_end_s": sp.get("gate_window_end_s"),
            "fail_reason": sp.get("reason"),
        }
        if invalid_reason in ("tree_short_model", "gate_not_reached_while_busy"):
            sub, ev = _tree_short_subclass(fan, sp)
            rec["tree_sub"] = sub
            rec["tree_evidence"] = ev
            rec["truth_fanout"] = fan
        cases.append(rec)

    # aggregate
    walls = [c["wall_ms"] for c in cases if c["wall_ms"]]
    valid_n = sum(1 for c in cases if c["valid"])
    invalid_by_reason = {}
    for c in cases:
        if not c["valid"]:
            r = c["invalid_reason"] or "unknown"
            invalid_by_reason[r] = invalid_by_reason.get(r, 0) + 1
    # phase means over cases that reached each phase
    def mean(vals):
        vals = [v for v in vals if v is not None]
        return round(sum(vals) / len(vals), 1) if vals else None

    summary = {
        "n": len(cases),
        "valid_n": valid_n,
        "natural_completion_n": sum(1 for c in cases if c["natural_completion"]),
        "invalid_by_reason": invalid_by_reason,
        "wall_ms_mean": mean([c["wall_ms"] for c in cases]),
        "wall_ms_median": (sorted(walls)[len(walls) // 2] if walls else None),
        "phase_means_ms": {
            "bind": mean([c["bind_ms"] for c in cases]),
            "inject": mean([c["inject_ms"] for c in cases]),
            "gate": mean([c["gate_ms"] for c in cases]),
            "terminal_wait": mean([c["terminal_wait_ms"] for c in cases]),
        },
        "tree_short_sub": {},
        "injection_failed_phases": {},
    }
    for c in cases:
        if c.get("tree_sub"):
            summary["tree_short_sub"][c["tree_sub"]] = \
                summary["tree_short_sub"].get(c["tree_sub"], 0) + 1
        if c["invalid_reason"] and "injection" in str(c["invalid_reason"]) \
                or c["invalid_reason"] == "step_timeout:inject_prompt":
            ph = c["inject_failed_phase"] or "outer_step_timeout"
            summary["injection_failed_phases"][ph] = \
                summary["injection_failed_phases"].get(ph, 0) + 1

    out = {"schema": "r17rerunv4.yield_diag.v1",
           "source": BASE, "truth_db": DB,
           "summary": summary, "cases": cases}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
