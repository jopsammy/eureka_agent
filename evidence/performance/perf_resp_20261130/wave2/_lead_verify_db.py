#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lead post-restart verifier: back-to-back turns (keep kernel active <30s idle),
poll /session state (bounded), then read truth DB (read-only) per session for
frame types / terminal reason / usage. No live SSE (avoids read-block). Read-only.
"""
import time, json, ctypes, sys, sqlite3, os
import requests

KERNEL = "http://127.0.0.1:23336"
PROVIDER, MODEL = "Cherry-deepseek", "deepseek-flash"
DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
LONG = "请用大约120个字，简明介绍光合作用的原理与两个阶段。"
TOOL = "请用 bash 工具执行命令 `echo hi`，拿到输出后只回复 ok。"


def avail_mb():
    class M(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = M(); m.dwLength = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return int(m.ullAvailPhys // (1024 * 1024))


def wait_terminal(sid, deadline):
    while time.monotonic() < deadline:
        try:
            st = requests.get(KERNEL + "/session/" + sid, timeout=(4, 6)).json().get("state")
            if st in ("terminal", "idle"):
                return st
        except Exception:
            pass
        time.sleep(0.12)
    return None


def read_db(sid):
    con = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True, timeout=5)
    try:
        rows = con.execute("SELECT type, data FROM event WHERE aggregate_id=? ORDER BY seq", (sid,)).fetchall()
    finally:
        con.close()
    types = [r[0] for r in rows]
    term = None
    usage = None
    tool_in = 0
    for t, d in rows:
        try: j = json.loads(d) if isinstance(d, str) else (d or {})
        except Exception: j = {}
        if t == "session.terminal":
            term = j.get("reason") or j.get("cause") or j.get("error_code")
        if t == "message.assistant":
            usage = j.get("usage") or usage
        if t == "tool.result":
            tool_in += 1
    return {
        "n_events": len(rows),
        "has_started_or_delta": any(x.endswith(".started") or x.endswith(".delta") for x in types),
        "n_delta": sum(1 for x in types if x.endswith(".delta")),
        "tool_call": types.count("tool.call"), "tool_result": tool_in,
        "terminal": term, "prompt_tokens": (usage or {}).get("prompt_tokens"),
    }


def one(prompt, tag):
    t0 = time.time()
    sid = requests.post(KERNEL + "/session", json={"agent": "eureka", "model": {"provider": PROVIDER, "model_id": MODEL}, "title": "lead_vdb_" + tag}, timeout=(4, 15)).json()
    sid = sid.get("session_id") or sid.get("id") or (sid.get("data") or {}).get("session_id")
    requests.post(KERNEL + "/session/%s/prompt" % sid, json={"text": prompt}, timeout=(4, 20))
    st = wait_terminal(sid, time.monotonic() + 28)
    time.sleep(0.3)
    info = read_db(sid)
    info.update({"tag": tag, "sid": sid, "state": st, "wall_s": round(time.time() - t0, 1)})
    return info


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    out = []
    overall = time.monotonic() + 110
    for tag, pr in [("long", LONG)] * n + [("tool", TOOL)]:
        if time.monotonic() > overall or avail_mb() < 6144:
            out.append({"tag": tag, "aborted": "deadline_or_avail"}); break
        try:
            out.append(one(pr, tag))
        except Exception as e:
            out.append({"tag": tag, "error": repr(e)[:160]})
    print(json.dumps({"avail_mb": avail_mb(), "runs": out}, ensure_ascii=False, indent=2))
