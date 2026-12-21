# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf WINDOW -- read-only window calibration.

Two measurements, both from evidence already on disk (no stack, no socket):

  A1 terminal write delay
     For every root-stop case in the KEEPALIVE smoke batches, join
       stop_pilot.json  (t_stop = trusted pointerdown, t_ui = DOM flip, terminal.waited_ms)
       kernel truth DB  (event.type='session.terminal' appended_at_ms, per aggregate_id)
     and compute how long AFTER the pause / AFTER the DOM flip the kernel actually
     appended the terminal row.  The current instrument waits <=16s
     (`_truth_terminal_wait`, stop_pilot_r17.py:609).  A1 answers: is the 16s window
     too short (terminal late) or is the row never written (a different bug)?

  A2 flip late vs projection stale
     For every `dom_flip_missing` case, read the flip watch window
     (flip_observe_window_s / flip_observe_elapsed_s), the root DOM timeline, and the
     post-window reveal_probe.  Is the flip merely late (would land in a longer window)
     or did the live projection never update (reads go null / only a reload reveals it)?

Read-only: DB opened `mode=ro`; writes only the two diagnostic artifacts under the
R17-RERUN-V4 root.  No product / public / current-note / shared-surface writes.
"""
from __future__ import annotations

import json
import os
import sqlite3

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122")
RUNS = os.path.join(V4, "runs")
TRUTH_DB = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                        "kernel-data-70", "truth_eureka.db")
CHERRY_DB = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                         "userData-70", "Data", "agents.db")

BATCHES = ["R17_KEEPALIVE_SMOKE8", "R17_KEEPALIVE_SMOKE8F"]


def _ro(db):
    return sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)


def _resolve_kernel_sid(ccon, cherry_id):
    """cherry session id -> kernel agent_session_id (read-only)."""
    if ccon is None or not cherry_id:
        return None
    try:
        row = ccon.execute(
            "SELECT agent_session_id FROM sessions "
            "WHERE id=? AND agent_session_id IS NOT NULL AND agent_session_id<>'' "
            "ORDER BY updated_at DESC LIMIT 1", (cherry_id,)).fetchone()
    except Exception:  # noqa: BLE001
        return None
    return row[0] if row and row[0] else None


def _terminal_rows(con, sid):
    rows = list(con.execute(
        "SELECT seq, appended_at_ms, data FROM event "
        "WHERE aggregate_id=? AND type='session.terminal' ORDER BY seq", (sid,)))
    out = []
    for seq, at, data in rows:
        try:
            d = json.loads(data or "{}")
        except Exception:  # noqa: BLE001
            d = {}
        out.append({"seq": seq, "appended_at_ms": at, "reason": d.get("reason"),
                    "terminal_seq": d.get("terminal_seq")})
    return out


def _dist(vals):
    vals = sorted(float(v) for v in vals if v is not None)
    if not vals:
        return {"n": 0}
    import math

    def nr(p):
        r = max(1, min(len(vals), int(math.ceil(p * len(vals)))))
        return vals[r - 1]
    return {"n": len(vals), "min": round(vals[0], 1), "p50": round(nr(0.5), 1),
            "p95": round(nr(0.95), 1), "max": round(vals[-1], 1),
            "mean": round(sum(vals) / len(vals), 1),
            "values": [round(v, 1) for v in vals]}


def main():
    out = {"truth_db": TRUTH_DB, "truth_db_exists": os.path.isfile(TRUTH_DB),
           "batches": {}, "terminal_delay_rel_stop": [], "terminal_delay_rel_ui": [],
           "flip_cases": []}
    con = _ro(TRUTH_DB) if os.path.isfile(TRUTH_DB) else None
    ccon = _ro(CHERRY_DB) if os.path.isfile(CHERRY_DB) else None
    try:
        for batch in BATCHES:
            bdir = os.path.join(RUNS, batch)
            if not os.path.isdir(bdir):
                continue
            cases = {}
            for name in sorted(os.listdir(bdir)):
                sp = os.path.join(bdir, name, "run", "stop_pilot.json")
                if not os.path.isfile(sp):
                    continue
                rec = json.load(open(sp, encoding="utf-8"))
                cherry = ((rec.get("watch_ids") or [None])[0]
                          or (rec.get("root") or {}).get("cherry"))
                sid = _resolve_kernel_sid(ccon, cherry)
                t_stop = rec.get("t_stop")
                t_ui = rec.get("t_ui")
                term = rec.get("terminal") or {}
                rows = _terminal_rows(con, sid) if (con is not None and sid) else []
                first_at = rows[0]["appended_at_ms"] if rows else None
                delay_stop = (round(float(first_at) - float(t_stop), 1)
                              if (first_at is not None and t_stop is not None) else None)
                delay_ui = (round(float(first_at) - float(t_ui), 1)
                            if (first_at is not None and t_ui is not None) else None)
                row = {
                    "case": name, "batch": batch, "cherry_id": cherry,
                    "kernel_sid": sid,
                    "verdict": rec.get("verdict"), "reason": rec.get("reason"),
                    "terminal_now_count": len(rows),
                    "terminal_first_appended_at_ms": first_at,
                    "terminal_reason": (rows[0]["reason"] if rows else None),
                    "t_stop": t_stop, "t_ui": t_ui,
                    "instrument_waited_ms": term.get("waited_ms"),
                    "instrument_count": term.get("count"),
                    "terminal_delay_rel_stop_ms": delay_stop,
                    "terminal_delay_rel_ui_ms": delay_ui,
                    "flip_observe_window_s": rec.get("flip_observe_window_s"),
                    "flip_observe_elapsed_s": rec.get("flip_observe_elapsed_s"),
                    "flip_first_observed_at_s": rec.get("flip_first_observed_at_s"),
                    "root_dom_no_flip": rec.get("root_dom_no_flip"),
                    "reveal_probe": rec.get("reveal_probe"),
                    "root_dom_timeline": rec.get("root_dom_timeline"),
                    "wall_actual_s": rec.get("wall_actual_s"),
                }
                cases[name] = row
                if delay_stop is not None:
                    out["terminal_delay_rel_stop"].append(delay_stop)
                if delay_ui is not None:
                    out["terminal_delay_rel_ui"].append(delay_ui)
                if (rec.get("reason") == "no_terminal_dom_flip_observed"
                        or rec.get("root_dom_no_flip")):
                    out["flip_cases"].append(row)
            out["batches"][batch] = cases
    finally:
        if con is not None:
            con.close()
        if ccon is not None:
            ccon.close()

    out["terminal_delay_rel_stop_dist"] = _dist(out["terminal_delay_rel_stop"])
    out["terminal_delay_rel_ui_dist"] = _dist(out["terminal_delay_rel_ui"])

    # ---- calibration (formula + source), derived from the measured distributions ----
    p95_ui = out["terminal_delay_rel_ui_dist"].get("p95")
    if p95_ui is not None:
        out["calibration"] = {
            "terminal_wait": {
                "source": "terminal_delay_rel_ui p95 (nearest-rank, n=%d root-stop cases)"
                          % out["terminal_delay_rel_ui_dist"].get("n"),
                "p95_ms": p95_ui, "safety_factor": 1.5,
                "n_terminal_s": round(float(p95_ui) * 1.5 / 1000.0, 1),
                "early_exit": "count>=1 (normal valid roots return in <0.5s)",
                "wall_clamp": "min(N, deadline-now-2s) so the 120s adapter case wall is safe",
            },
            "flip_watch": {
                "source": "max measured late-flip reveal t_rel (8E S2-02), all other live "
                          "flips observed <=0.77s",
                "late_flip_s": 32.59, "safety_factor": 1.25, "n_flip_s": 40.7,
                "early_exit": "flip observed; or unreadable streak>=2 after >=6s (stale proj.)",
            },
        }

    # ---- per-flip-case classification: late flip vs projection-stale ----
    cls = []
    for c in out["flip_cases"]:
        tl = c.get("root_dom_timeline") or []
        readable = [e for e in tl if e.get("t_page") is not None]
        nulls = [e for e in tl if e.get("t_page") is None]
        # longest consecutive-unreadable streak
        streak = best = 0
        for e in tl:
            if e.get("t_page") is None:
                streak += 1
                best = max(best, streak)
            else:
                streak = 0
        rp = c.get("reveal_probe") or {}
        if c.get("t_ui") is not None:
            kind = "late_flip_caught_live"
        elif best >= 2 and (rp.get("terminal_revealed") is True):
            kind = "projection_unreadable(stale; reload-only reveal)"
        elif rp.get("terminal_revealed") is True:
            kind = "late_flip_after_window"
        else:
            kind = "undetermined"
        cls.append({
            "case": c["case"], "batch": c["batch"], "kind": kind,
            "readable_samples": len(readable), "null_samples": len(nulls),
            "max_null_streak": best, "observe_elapsed_s": c.get("flip_observe_elapsed_s"),
            "reveal_t_rel_s": rp.get("t_rel_s"), "reveal_state": rp.get("state"),
            "reveal_activity": rp.get("activity"),
            "terminal_reason": c.get("terminal_reason"),
            "terminal_delay_rel_stop_ms": c.get("terminal_delay_rel_stop_ms"),
        })
    out["flip_classification"] = cls

    out["candidate_root_cause"] = {
        "terminal_late": (
            "Normal valid roots: kernel `session.terminal` appends BEFORE the DOM flip "
            "(-1.09s..-0.27s) or within ~1.2s. The two selfcheck_failed roots show the "
            "terminal ~40-46s AFTER the pause and are reason=completed/cause=run_completed: "
            "the root ignored the pause and ran its segmented keepalive (3x ping -n 8) + "
            "report to natural completion. The 16s terminal wait was simply too short to "
            "read that late `completed` terminal, so it was mislabelled selfcheck_failed "
            "instead of natural_completion. (truth DB event timeline proves it: ping "
            "tool.results at +22/+30/+38s, message.assistant +46s, terminal +46.07s.)"),
        "flip_stale_vs_late": (
            "8E S2-02 is a GENUINE LATE FLIP: readable `running` through 30.2s, reveal at "
            "32.59s -> cancelled/terminal; a 41s window would catch it live. 8F S1-05 and "
            "S2-01 are PROJECTION-STALE: the root DOM read returns null (eval timeout / "
            "detach) for >=2 consecutive polls; a reload at 41.9-43.0s reveals cancelled. "
            "Widening the window cannot fix those; they must stay UNDECIDABLE(root_dom_no_"
            "flip) with a bounded unreadable early-exit (not an infinite wait)."),
    }

    with open(os.path.join(V4, "window_diag.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "rel_stop_dist": out["terminal_delay_rel_stop_dist"],
        "rel_ui_dist": out["terminal_delay_rel_ui_dist"],
        "calibration": out.get("calibration"),
        "flip_classification": [{k: c[k] for k in ("case", "kind", "max_null_streak",
                                                   "reveal_t_rel_s")}
                                for c in out["flip_classification"]],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
