#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Leaf-V read-only DB recon on truth_eureka.db (mode=ro).
- recent sessions with activity after cut
- per-session: types, terminal reason, usage.prompt_tokens, tool.call/tool.result timing delta
- find freshest tool turn to judge V4 (write-side vs replay artifact)
Deadline-bounded. No writes.
"""
import sqlite3, json, os, time, datetime

DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
OUT = r"D:\eureka_agent\test_reports\perf_resp_20261130\wave2\leafV\db_recon_out.json"
CUT = datetime.datetime(2026, 12, 1, 17, 26, 0).timestamp() * 1000.0  # local +08 epoch ms


def ro():
    return sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True, timeout=8)


def main():
    deadline = time.monotonic() + 90
    con = ro()
    try:
        # recent aggregates by max appended_at_ms
        rows = con.execute(
            "SELECT aggregate_id, MAX(appended_at_ms) mx, COUNT(*) n, MIN(appended_at_ms) mn "
            "FROM event GROUP BY aggregate_id ORDER BY mx DESC LIMIT 40").fetchall()
    finally:
        con.close()
    recent = []
    for agg, mx, n, mn in rows:
        recent.append({"agg": agg, "max_ms": mx,
                       "max_iso": datetime.datetime.fromtimestamp(mx / 1000.0).isoformat(),
                       "n": n, "after_cut": mx >= CUT})
    # analyze sessions after cut, plus freshest tool turns overall
    sessions = []
    tool_turns = []
    con = ro()
    try:
        examined = 0
        for agg, mx, n, mn in rows:
            if time.monotonic() > deadline:
                break
            if mx < CUT and len(sessions) >= 8:
                break
            evs = con.execute(
                "SELECT type, data, appended_at_ms, seq FROM event WHERE aggregate_id=? ORDER BY seq",
                (agg,)).fetchall()
            types = [e[0] for e in evs]
            term = None
            usage = None
            tcalls = []  # (seq, appended)
            tresults = []
            for t, d, ap, seq in evs:
                try:
                    j = json.loads(d) if isinstance(d, str) else (d or {})
                except Exception:
                    j = {}
                if t == "session.terminal":
                    term = j.get("reason") or j.get("cause") or j.get("error_code")
                if t == "message.assistant":
                    usage = j.get("usage") or usage
                if t == "tool.call":
                    tcalls.append((seq, ap, j.get("tool") or j.get("name")))
                if t == "tool.result":
                    tresults.append((seq, ap))
            ptok = (usage or {}).get("prompt_tokens")
            has_stream = any(x.endswith(".started") or x.endswith(".delta") for x in types)
            info = {
                "agg": agg, "n_events": len(evs),
                "max_iso": datetime.datetime.fromtimestamp(mx / 1000.0).isoformat(),
                "terminal": term, "prompt_tokens": ptok,
                "has_stream": has_stream,
                "tool_call": len(tcalls), "tool_result": len(tresults),
                "types_head": types[:12],
            }
            if mx >= CUT:
                sessions.append(info)
            # tool timing analysis per turn (paired by order)
            for i, (cseq, cap, ctool) in enumerate(tcalls):
                if i < len(tresults):
                    rseq, rap = tresults[i]
                    tool_turns.append({
                        "agg": agg, "tool": ctool,
                        "call_appended_ms": cap, "result_appended_ms": rap,
                        "write_delta_ms": round(rap - cap, 1),
                        "call_iso": datetime.datetime.fromtimestamp(cap / 1000.0).isoformat(),
                    })
            examined += 1
    finally:
        con.close()
    # pick freshest tool turn
    tool_turns.sort(key=lambda x: x["call_appended_ms"], reverse=True)
    out = {
        "cut_iso": datetime.datetime.fromtimestamp(CUT / 1000.0).isoformat(),
        "recent_aggregates": recent[:20],
        "sessions_after_cut": sessions,
        "n_tool_turns_total": len(tool_turns),
        "tool_turns_freshest_15": tool_turns[:15],
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
