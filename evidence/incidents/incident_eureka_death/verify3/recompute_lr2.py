# -*- coding: utf-8 -*-
"""Independent recompute of L-R2 evidence (verify3). Read-only."""

import json
import os
import sqlite3

B = r"D:\eureka_agent\test_reports\longrun_soak\wave3\L-R2"
DB = r"D:\eureka_agent\test_reports\instances\dev-342\kernel-data\truth_eureka.db"
LOG = r"D:\eureka_agent\test_reports\instances\dev-342\userData\logs\app.2026-12-05.log"
OUT = os.path.join(r"D:\eureka_agent\test_reports\instances\incident_eureka_death\verify3",
                   "lr2_recompute.json")


def main():
    out = {}
    runs = ["run_smoke1", "run_h15_cap25", "run_turns2_45", "run_turns3_38",
            "run_multisess", "run_reload_2"]
    agg = {"posted": 0, "acked": 0, "conv": 0, "runs": {}}
    for run in runs:
        d = os.path.join(B, run)
        rp = os.path.join(d, "result.json")
        tp = os.path.join(d, "turns.jsonl")
        r = json.load(open(rp, encoding="utf-8")) if os.path.exists(rp) else {}
        turns = []
        if os.path.exists(tp):
            turns = [json.loads(l) for l in open(tp, encoding="utf-8") if l.strip()]
        posted = sum(1 for t in turns if t.get("posted"))
        acked = sum(1 for t in turns if t.get("acked"))
        conv = sum(1 for t in turns if t.get("conv_err"))
        agg["posted"] += posted
        agg["acked"] += acked
        agg["conv"] += conv
        agg["runs"][run] = {
            "result_turns_posted": r.get("turns_posted"),
            "result_turns_done": r.get("turns_done"),
            "result_ack_ratio": r.get("acked_live_ratio"),
            "turns_rows": len(turns), "posted": posted, "acked": acked, "conv": conv,
            "avail_start_mb": r.get("avail_start_mb"), "avail_end_mb": r.get("avail_end_mb"),
            "status": r.get("status"), "elapsed_s": r.get("elapsed_s"),
        }
    agg["ack_ratio"] = (agg["acked"] / agg["posted"]) if agg["posted"] else None
    out["turns_aggregate"] = agg

    # analysis.json: avail min + slopes
    ap = os.path.join(B, "analysis.json")
    analysis = json.load(open(ap, encoding="utf-8")) if os.path.exists(ap) else {}
    avails = []
    slopes = {}
    for run in analysis.get("runs", []):
        for key in ("avail_start_mb", "avail_end_mb"):
            if isinstance(run.get(key), (int, float)):
                avails.append((run.get("run_dir"), key, run[key]))
        first = run.get("first") or {}
        if isinstance(first.get("avail"), (int, float)):
            avails.append((run.get("run_dir"), "first.avail", first["avail"]))
        slopes[run.get("run_dir")] = run.get("slopes_per_min")
    out["avail_samples"] = avails
    out["avail_min"] = min((a[2] for a in avails), default=None)
    out["slopes"] = slopes

    # app log
    log_counts = {}
    if os.path.exists(LOG):
        lines = open(LOG, encoding="utf-8", errors="replace").read().splitlines()
        pats = {
            "stream_finished": "stream finished",
            "text_started": "session.next.text.started",
            "text_delta": "session.next.text.delta",
            "text_ended": "session.next.text.ended",
            "DROPPED_settled": "DROPPED(settled)",
            "TurnConvergenceError": "TurnConvergenceError",
            "step_ended": "session.next.step.ended",
        }
        for k, v in pats.items():
            log_counts[k] = sum(1 for ln in lines if v in ln)
        log_counts["lines"] = len(lines)
    out["app_log_counts"] = log_counts

    # DB
    db = {}
    try:
        c = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
        db["tables"] = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        db["rm_message_cols"] = [r[1] for r in c.execute("PRAGMA table_info(rm_message)")]
        # infer role/content columns
        cols = db["rm_message_cols"]
        role_col = "role" if "role" in cols else None
        cont_col = None
        for cand in ("content", "text", "body", "message"):
            if cand in cols:
                cont_col = cand
                break
        if role_col:
            db["roles_total"] = {str(r[0]): int(r[1]) for r in c.execute(
                "SELECT %s, COUNT(*) FROM rm_message GROUP BY %s" % (role_col, role_col))}
        if cont_col:
            db["assistant_soak_ack"] = int(c.execute(
                "SELECT COUNT(*) FROM rm_message WHERE %s='assistant' AND %s LIKE '%%SOAK-ACK%%'" % (role_col, cont_col)
            ).fetchone()[0]) if role_col else None
        # per key session
        if role_col and "session_id" in cols:
            db["key_session_roles"] = {str(r[0]): int(r[1]) for r in c.execute(
                "SELECT %s, COUNT(*) FROM rm_message WHERE session_id='ses_yikdlh27qe5dggv657bwkvih' GROUP BY %s" % (role_col, role_col))}
        c.close()
    except Exception as exc:  # noqa: BLE001
        db["error"] = "%s: %s" % (type(exc).__name__, exc)
    out["db"] = db

    # cleanup / reload / bringup
    for name in ("cleanup.json", "bringup_meta.json", "evidence_summary.json"):
        p = os.path.join(B, name)
        if os.path.exists(p):
            d = json.load(open(p, encoding="utf-8"))
            if name == "cleanup.json":
                out["cleanup"] = {k: d.get(k) for k in (
                    "orphans", "all_own_ports_free", "shared_before", "shared_after",
                    "shared_zero_touch", "external_untouched", "ports_after",
                    "own_ports_after_listeners")}
            elif name == "bringup_meta.json":
                st = d.get("start_dev_state") or {}
                out["bringup"] = {
                    "cdp_browser": (d.get("cdp_json") or {}).get("Browser"),
                    "state_status": st.get("status"), "state_phase": st.get("phase"),
                    "bridge": st.get("bridge"), "kernel": st.get("kernel"),
                    "hsg": st.get("hsg"), "warnings": st.get("warnings"),
                    "shared_before": d.get("shared_before"),
                }
            elif name == "evidence_summary.json":
                out["evidence_summary"] = d.get("main_log")
                out["db_roles_summary"] = (d.get("db") or {}).get("roles")
                out["surfaces_metrics"] = ((d.get("surfaces") or {}).get("metrics"))
                out["bridge_healthz_counters"] = (((d.get("bridge_healthz") or {}).get("data") or {}).get("bridgeCounters"))
    # reload result
    rp = os.path.join(B, "run_reload_2", "result.json")
    if os.path.exists(rp):
        r = json.load(open(rp, encoding="utf-8"))
        out["reload"] = {k: r.get(k) for k in ("turns_posted", "turns_done", "acked_live_ratio",
                                                "extra", "status", "avail_start_mb", "avail_end_mb")}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(OUT)


if __name__ == "__main__":
    main()
