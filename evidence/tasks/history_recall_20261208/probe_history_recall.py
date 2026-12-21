# -*- coding: utf-8 -*-
"""Read-only reconnaissance probe for history-recall defect (2026-12-08).

Hypotheses H1-H6. Does NOT modify product code, does not write DBs (mode=ro).
Writes only JSON evidence into this evidence dir.

Run:
  python test_reports/history_recall_20261208/probe_history_recall.py
"""
import json
import os
import re
import sqlite3
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = {}

TRUTH_DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
AGENTS_DB = r"C:\Users\jopsa\AppData\Roaming\EurekaAgentDev\Data\agents.db"
APP_LOGS_DIR = r"C:\Users\jopsa\AppData\Roaming\EurekaAgentDev\logs"
BRIDGE_LOG = r"D:\eureka_agent\test_reports\logs\relaunch_bridge.log"
KERNEL_LOG = r"D:\eureka_agent\test_reports\logs\prokaryon_kernel_dev-default.log"


def ro_conn(path):
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5.0)
    conn.row_factory = sqlite3.Row
    return conn


def tables(conn):
    return [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]


def probe_truth():
    out = {"db": TRUTH_DB, "exists": os.path.exists(TRUTH_DB)}
    if not out["exists"]:
        return out
    c = ro_conn(TRUTH_DB)
    try:
        out["tables"] = tables(c)
        # event table shape
        cols = [r["name"] for r in c.execute("PRAGMA table_info(event)")]
        out["event_columns"] = cols
        out["event_count"] = c.execute("SELECT COUNT(*) FROM event").fetchone()[0]
        out["distinct_sessions_in_event"] = c.execute(
            "SELECT COUNT(DISTINCT aggregate_id) FROM event"
        ).fetchone()[0] if "aggregate_id" in cols else None
        # event type distribution
        out["event_type_counts"] = {
            r[0]: r[1]
            for r in c.execute("SELECT type, COUNT(*) FROM event GROUP BY type ORDER BY 2 DESC LIMIT 20")
        }
        # rm_* presence
        rm_tabs = [t for t in out["tables"] if t.startswith("rm_")]
        out["rm_tables"] = rm_tabs
        if "rm_message" in rm_tabs:
            out["rm_message_count"] = c.execute("SELECT COUNT(*) FROM rm_message").fetchone()[0]
            out["rm_message_cols"] = [r["name"] for r in c.execute("PRAGMA table_info(rm_message)")]
        if "rm_part" in rm_tabs:
            out["rm_part_count"] = c.execute("SELECT COUNT(*) FROM rm_part").fetchone()[0]
            out["rm_part_type_counts"] = {
                r[0]: r[1] for r in c.execute("SELECT type, COUNT(*) FROM rm_part GROUP BY type ORDER BY 2 DESC")
            }
        # per-session message counts (top 8)
        agg_col = "aggregate_id" if "aggregate_id" in cols else "session_id"
        if "rm_message" in rm_tabs:
            out["top_sessions_by_rm_message"] = [
                {"session_id": r[0], "msgs": r[1]}
                for r in c.execute(
                    "SELECT session_id, COUNT(*) c FROM rm_message GROUP BY session_id ORDER BY c DESC LIMIT 8"
                )
            ]
        out["agg_col_used"] = agg_col
    finally:
        c.close()
    return out


def probe_one_session(session_id=None):
    """Pick the session with the most user messages in the raw ledger and dissect it.

    For each of the last 3 user messages, show:
      - raw event (message.user) text present?
      - rm_message.content present?
      - rm_part rows for that message (type counts)
      - what adapter projects WITHOUT F1 fallback (i.e. only from parts)
    """
    out = {"db": TRUTH_DB}
    c = ro_conn(TRUTH_DB)
    try:
        cols = [r["name"] for r in c.execute("PRAGMA table_info(event)")]
        agg = "aggregate_id" if "aggregate_id" in cols else "session_id"
        if session_id is None:
            row = c.execute(
                f"SELECT {agg}, COUNT(*) c FROM event WHERE type='message.user' "
                f"GROUP BY {agg} ORDER BY c DESC LIMIT 1"
            ).fetchone()
            if row is None:
                out["error"] = "no message.user events"
                return out
            session_id = row[0]
        out["session_id"] = session_id
        # total rounds
        out["user_event_count"] = c.execute(
            f"SELECT COUNT(*) FROM event WHERE {agg}=? AND type='message.user'", (session_id,)
        ).fetchone()[0]
        out["event_type_counts"] = {
            r[0]: r[1]
            for r in c.execute(
                f"SELECT type, COUNT(*) FROM event WHERE {agg}=? GROUP BY type", (session_id,)
            )
        }
        # last 3 user events raw
        rows = list(c.execute(
            f"SELECT seq, data FROM event WHERE {agg}=? AND type='message.user' ORDER BY seq DESC LIMIT 3",
            (session_id,),
        ))
        last_users = []
        for r in rows:
            data = json.loads(r["data"]) if isinstance(r["data"], str) else (r["data"] or {})
            last_users.append({
                "seq": r["seq"],
                "message_id": data.get("message_id"),
                "raw_text_present": bool(isinstance(data.get("text"), str) and data.get("text").strip()),
                "raw_text_len": len(data.get("text") or "") if isinstance(data.get("text"), str) else 0,
            })
        out["last_user_events_raw"] = last_users
        # rm_message / rm_part for those messages
        if "rm_message" in tables(c):
            for u in last_users:
                mid = u.get("message_id")
                if not mid:
                    continue
                mrow = c.execute(
                    "SELECT * FROM rm_message WHERE message_id=?", (mid,)
                ).fetchone()
                u["rm_message"] = (
                    {k: mrow[k] for k in mrow.keys()} if mrow is not None else None
                )
                prows = list(c.execute(
                    "SELECT part_id, type, data FROM rm_part WHERE message_id=? ORDER BY seq", (mid,)
                ))
                u["rm_part_types"] = Counter(p["type"] for p in prows)
                u["rm_part_types"] = dict(u["rm_part_types"])
                u["rm_part_count"] = len(prows)
                # simulate adapter WITHOUT F1: parts only -> text parts?
                text_from_parts = []
                for p in prows:
                    if p["type"] in ("text",):
                        try:
                            d = json.loads(p["data"]) if isinstance(p["data"], str) else (p["data"] or {})
                        except Exception:
                            d = {}
                        text_from_parts.append(d.get("text"))
                u["adapter_text_from_parts"] = text_from_parts
                u["adapter_would_be_empty_without_F1"] = (len(text_from_parts) == 0)
        # also assistant message count / rm_part tool/reasoning presence
        out["rm_part_type_counts_session"] = {
            r[0]: r[1]
            for r in c.execute(
                "SELECT p.type, COUNT(*) FROM rm_part p JOIN rm_message m "
                "ON p.message_id=m.message_id WHERE m.session_id=? GROUP BY p.type",
                (session_id,),
            )
        } if "rm_part" in tables(c) and "rm_message" in tables(c) else None
    finally:
        c.close()
    return out


def probe_agents():
    out = {"db": AGENTS_DB, "exists": os.path.exists(AGENTS_DB)}
    if not out["exists"]:
        return out
    c = ro_conn(AGENTS_DB)
    try:
        out["tables"] = tables(c)
        if "sessions" in out["tables"]:
            cols = [r["name"] for r in c.execute("PRAGMA table_info(sessions)")]
            out["sessions_columns"] = cols
            out["sessions_count"] = c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
            if "agent_session_id" in cols:
                out["sessions_with_null_agent_session_id"] = c.execute(
                    "SELECT COUNT(*) FROM sessions WHERE agent_session_id IS NULL OR agent_session_id=''"
                ).fetchone()[0]
            # recent sessions
            order = "updated_at" if "updated_at" in cols else ("created_at" if "created_at" in cols else "rowid")
            sel = [x for x in ("id", "agent_id", "agent_session_id", "name", "updated_at", "created_at") if x in cols]
            out["recent_sessions"] = [
                {k: r[k] for k in sel}
                for r in c.execute(f"SELECT {','.join(sel)} FROM sessions ORDER BY {order} DESC LIMIT 8")
            ]
    finally:
        c.close()
    return out


def scan_app_logs():
    out = {"dir": APP_LOGS_DIR}
    files = []
    if os.path.isdir(APP_LOGS_DIR):
        for name in os.listdir(APP_LOGS_DIR):
            if re.match(r"app.*\.log$", name):
                files.append(os.path.join(APP_LOGS_DIR, name))
    files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    per_file = []
    persisted = Counter()
    reasons = Counter()
    unavailable_samples = []
    for path in files:
        counts = Counter()
        gh = []
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    if "GetHistory" in line:
                        counts["GetHistory"] += 1
                        m = re.search(r'"persistedCount":(\d+)', line)
                        if m:
                            persisted[int(m.group(1))] += 1
                        m2 = re.search(r'"status":"([^"]+)"', line)
                        if m2:
                            counts["status:" + m2.group(1)] += 1
                        if '"messageCount":0' in line and '"status":"ok"' in line:
                            counts["ok_zero"] += 1
                    if "session-gone" in line:
                        counts["session-gone"] += 1
                        if len(unavailable_samples) < 10:
                            unavailable_samples.append(line.strip()[:220])
                    if "mapping-missing" in line:
                        counts["mapping-missing"] += 1
                    if "kernel fetch failed" in line:
                        counts["kernel-fetch-failed"] += 1
                        if len(unavailable_samples) < 10:
                            unavailable_samples.append(line.strip()[:220])
                    if "mapping not ready" in line:
                        counts["mapping-not-ready"] += 1
        except Exception as e:  # noqa
            counts["read_error"] += 1
        if counts:
            per_file.append({"file": os.path.basename(path), "counts": dict(counts)})
    out["per_file"] = per_file
    out["persistedCount_histogram"] = dict(sorted(persisted.items()))
    out["reasons_or_errors_samples"] = unavailable_samples
    return out


def scan_bridge():
    out = {"log": BRIDGE_LOG, "exists": os.path.exists(BRIDGE_LOG)}
    if not out["exists"]:
        return out
    per_second = Counter()
    session_hits = Counter()
    pat = re.compile(r"GET http://127\.0\.0\.1:\d+/session/([^/]+)/(message|state)")
    lines = 0
    try:
        with open(BRIDGE_LOG, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                lines += 1
                m = pat.search(line)
                if m:
                    sid, kind = m.group(1), m.group(2)
                    session_hits[sid] += 1
                    ts = line[:19]
                    per_second[ts] += 1
    except Exception as e:  # noqa
        out["error"] = str(e)
    out["lines"] = lines
    out["top_sessions_by_message_state_GET"] = session_hits.most_common(10)
    out["total_message_state_GET"] = sum(session_hits.values())
    # densest seconds (polling cadence)
    out["densest_seconds"] = per_second.most_common(8)
    return out


def scan_kernel_readmodel_errors():
    out = {"log": KERNEL_LOG, "exists": os.path.exists(KERNEL_LOG)}
    if not out["exists"]:
        return out
    pats = {
        "readmodel": 0,
        "catch_up": 0,
        "catch_up_error": 0,
        "messages": 0,
        "session_not_found": 0,
        "Traceback": 0,
    }
    samples = []
    try:
        with open(KERNEL_LOG, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                low = line.lower()
                if "readmodel" in low:
                    pats["readmodel"] += 1
                if "catch_up" in low:
                    pats["catch_up"] += 1
                if "catch_up" in low and ("error" in low or "exception" in low):
                    pats["catch_up_error"] += 1
                    if len(samples) < 8:
                        samples.append(line.strip()[:220])
                if "session_not_found" in low:
                    pats["session_not_found"] += 1
                if "traceback" in low:
                    pats["Traceback"] += 1
    except Exception as e:  # noqa
        out["error"] = str(e)
    out["counts"] = pats
    out["samples"] = samples
    return out


def main():
    OUT["H_truth"] = probe_truth()
    OUT["H5_one_session_dissect"] = probe_one_session()
    OUT["H_agents"] = probe_agents()
    OUT["H3_app_logs"] = scan_app_logs()
    OUT["H4_bridge"] = scan_bridge()
    OUT["H2_kernel_readmodel"] = scan_kernel_readmodel_errors()
    dst = os.path.join(HERE, "probe_output.json")
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(OUT, f, ensure_ascii=False, indent=2)
    print("WROTE", dst)
    # compact console summary
    print("truth event_count=", OUT["H_truth"].get("event_count"))
    print("rm_message_count=", OUT["H_truth"].get("rm_message_count"))
    print("agents sessions_count=", OUT["H_agents"].get("sessions_count"))
    print("app per_file=", json.dumps(OUT["H3_app_logs"]["per_file"], ensure_ascii=False))
    print("persisted histogram=", OUT["H3_app_logs"]["persistedCount_histogram"])
    print("bridge top sessions=", OUT["H4_bridge"].get("top_sessions_by_message_state_GET"))


if __name__ == "__main__":
    main()
