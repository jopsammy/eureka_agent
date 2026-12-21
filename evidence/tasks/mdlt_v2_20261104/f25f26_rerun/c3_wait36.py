# -*- coding: utf-8 -*-
"""Wait for C3 GN-004 execution terminal, then patch c3_gn004_madness.json (v2 re-judge)."""
import json
import os
import pathlib
import sqlite3
import time
import urllib.request

BASE = pathlib.Path(r"D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun")
SUB = pathlib.Path(r"D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl")
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"
HARD_S = 240


def read_jsonl(p):
    out = []
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def child_state(sid):
    try:
        rows = list(sqlite3.connect(str(KDB)).execute(
            "SELECT data FROM part WHERE session_id=? ORDER BY time_created", (sid,)))
    except Exception:
        rows = []
    finish = None
    texts = []
    tools = []
    for (d,) in rows:
        try:
            p = json.loads(d)
        except Exception:
            continue
        if p.get("type") == "tool":
            tools.append(p.get("tool"))
        if p.get("type") == "text":
            texts.append(p.get("text") or "")
    try:
        ms = list(sqlite3.connect(str(KDB)).execute(
            "SELECT data FROM message WHERE session_id=? ORDER BY time_created", (sid,)))
        for (d,) in ms:
            try:
                info = json.loads(d)
            except Exception:
                continue
            if info.get("role") == "assistant" and info.get("finish"):
                finish = info.get("finish")
    except Exception:
        pass
    return {"finish": finish, "text_len": len("".join(texts)), "text": "".join(texts)[:2000], "tools": tools}


def main():
    path = BASE / "c3_gn004_madness.json"
    d = json.load(open(path, encoding="utf-8"))
    nonce = d["nonce"]
    child = d.get("gn004_child_session")
    t0 = time.time()
    final_types = []
    while time.time() - t0 < HARD_S:
        evs = [e for e in read_jsonl(SUB) if e.get("submission_id") == nonce]
        types = [e.get("event_type") for e in evs]
        if "execution_succeeded" in types or "execution_failed" in types:
            final_types = types
            d["submission_events"] = evs
            break
        time.sleep(4)
    evs = [e for e in read_jsonl(SUB) if e.get("submission_id") == nonce]
    types = [e.get("event_type") for e in evs]
    wait_s = round(time.time() - t0, 1)
    cs = child_state(child) if child else {"finish": None, "text": "", "text_len": 0, "tools": []}
    d["submission_events"] = evs
    d["execution_wait"] = {"waited_s": wait_s, "event_types": types, "child_finish": cs["finish"],
                           "soft_120_exempt": wait_s > 120,
                           "hard_cap_s": HARD_S}
    d["gn004_child_conclusion"] = cs["text"]
    v = d.get("verdict") or {}
    v["event_types"] = types
    v["execution_terminal_ok"] = any(t in ("execution_succeeded", "execution_failed") for t in types)
    v["gn004_child_finish"] = cs["finish"]
    v["gn004_child_text_len"] = cs["text_len"]
    if any(t == "execution_succeeded" for t in types):
        v["three_value"] = "已闭合" if d.get("red_counterfactual_absent", True) else "当前不可判定（红先证不成立）"
    elif any(t == "execution_failed" for t in types):
        v["three_value"] = "未闭合（execution_failed）"
    else:
        v["three_value"] = "当前不可判定（等待 %ss 后仍无 execution 终态；child_finish=%s）" % (wait_s, cs["finish"])
    v["elapsed_s"] = round((d.get("verdict") or {}).get("elapsed_s", 0) + wait_s, 1)
    d["verdict"] = v
    json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps({"nonce": nonce, "types": types, "wait_s": wait_s,
                      "child_finish": cs["finish"], "child_text_len": cs["text_len"],
                      "verdict": v.get("three_value")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
