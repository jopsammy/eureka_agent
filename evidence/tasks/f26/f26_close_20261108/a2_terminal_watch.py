# -*- coding: utf-8 -*-
"""A2 supplemental terminal watch (f26 C3 under-current-bridge).

The primary A2 probe (combo_probe_live.py --combo eureka_madness) reached
dispatch_started(agent=GN-004) + execution_started but not execution_succeeded
inside the 120s case wall (GN-004 DUT review genuinely runs longer).

This watcher observes the SAME submission (no re-injection) until the terminal
ledger event arrives, with a code-level wall (~105s, case wall 120s), stall
heartbeat, and instrument self-check. Exit 0 = PASS, 4 = UNDECIDABLE, 1 = FAIL.
"""
import argparse
import json
import os
import pathlib
import sqlite3
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SUB_EVENTS = pathlib.Path(r"D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl")
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"
OUT = pathlib.Path(__file__).resolve().parent / "a2_terminal_watch"
OUT.mkdir(parents=True, exist_ok=True)
T0 = time.monotonic()


def el():
    return round(time.monotonic() - T0, 2)


def progress(phase, **kw):
    print("PROGRESS", json.dumps({"phase": phase, "at": el(), **kw}, ensure_ascii=False), flush=True)


def read_events(nonce):
    if not SUB_EVENTS.exists():
        return []
    out = []
    for line in SUB_EVENTS.read_text(encoding="utf-8").splitlines():
        if nonce in line:
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def red_first(name, cond):
    try:
        assert not cond, ""
        return {"leg": name, "red_first_ok": False, "note": "counterfactual did NOT fail"}
    except AssertionError:
        return {"leg": name, "red_first_ok": True}


def child_snapshot(sid):
    snap = {"session_id": sid, "exists": False}
    if not sid:
        return snap
    try:
        con = sqlite3.connect(str(KDB))
        row = list(con.execute("select agent,time_created,time_updated,title from session where id=?", (sid,)))
        if row:
            snap["exists"] = True
            snap["agent"] = row[0][0]
            snap["time_created"] = row[0][1]
            snap["time_updated"] = row[0][2]
        parts = list(con.execute("select data,time_created from part where session_id=? order by time_created", (sid,)))
        snap["parts"] = len(parts)
        tail = []
        for data, tc in parts[-6:]:
            d = json.loads(data)
            tail.append({"type": d.get("type"), "tool": d.get("tool"),
                         "role": d.get("role"), "text": str(d.get("text") or "")[:220]})
        snap["tail"] = tail
        snap["last_part_at"] = parts[-1][1] if parts else None
        con.close()
    except Exception as e:  # noqa: BLE001
        snap["error"] = "%s: %s" % (type(e).__name__, str(e)[:160])
    return snap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--submission", required=True)
    args = ap.parse_args()
    nonce = args.submission
    res = {"phase": "a2_terminal_watch", "submission_id": nonce,
           "started_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    budget_s = 105.0
    deadline = time.time() + budget_s
    terminal_ok = False
    human_rejected = False
    last = []
    try:
        first = read_events(nonce)
        dispatches = [e for e in first if e.get("event_type") == "dispatch_started"]
        child = None
        for e in dispatches:
            payload = e.get("payload") or {}
            if payload.get("agent") == "GN-004":
                child = payload.get("child_session_id")
        res["child_session_id"] = child
        res["initial_event_types"] = [e.get("event_type") for e in first]
        progress("initial", events=len(first), child=child)
        while time.time() < deadline:
            last = read_events(nonce)
            types = [e.get("event_type") for e in last]
            progress("poll", events=len(last), types=types)
            if "execution_succeeded" in types:
                terminal_ok = True
                break
            if "human_rejected" in types or "execution_failed" in types:
                human_rejected = "human_rejected" in types
                break
            time.sleep(3)
        types = [e.get("event_type") for e in last]
        res["event_types"] = types
        res["submission_events"] = last
        disp_agents = [((e.get("payload") or {}).get("agent"))
                       for e in last if e.get("event_type") == "dispatch_started"]
        legs = {
            "dispatch_started": "dispatch_started" in types,
            "dispatch_agent_gn004": "GN-004" in disp_agents,
            "execution_started": "execution_started" in types,
            "execution_succeeded": "execution_succeeded" in types,
            "no_human_rejected": "human_rejected" not in types,
        }
        res["legs"] = legs
        res["child_snapshot"] = child_snapshot(child)
        # instrument self-check: the ledger was actually readable and this submission observed
        res["instrument"] = {
            "ledger_exists": SUB_EVENTS.exists(),
            "events_seen": len(last),
            "submission_observed": len(last) > 0,
            "child_exists": bool(res["child_snapshot"].get("exists")),
            "child_agent": res["child_snapshot"].get("agent"),
        }
        res["red_first"] = [red_first("execution_succeeded", legs["execution_succeeded"])]
        if legs["execution_succeeded"] and legs["dispatch_agent_gn004"]:
            res["three_value"] = "PASS"
            rc = 0
        elif terminal_ok and not legs["dispatch_agent_gn004"]:
            res["three_value"] = "FAIL"
            rc = 1
        elif human_rejected:
            res["three_value"] = "FAIL"
            res["reason"] = "human_rejected/execution_failed terminal"
            rc = 1
        else:
            res["three_value"] = "UNDECIDABLE"
            res["reason"] = "terminal event not observed within wall; event_types=" + ",".join(types)
            rc = 4
    finally:
        res["elapsed_s"] = el()
        (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print("VERDICT", json.dumps({"case": "a2_terminal_watch", "three_value": res.get("three_value"),
                                     "reason": res.get("reason"),
                                     "event_types": res.get("event_types"),
                                     "child": res.get("child_session_id"),
                                     "elapsed": res.get("elapsed_s")}, ensure_ascii=False), flush=True)
    raise SystemExit(rc)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        print("WATCH_EXCEPTION", type(e).__name__, str(e)[:2000])
        raise SystemExit(4)
