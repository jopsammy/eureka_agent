#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lead post-restart BURST smoke. Back-to-back turns so kernel never idles >~25s
(avoids pre-existing guardian idle-flap). Robust per-turn; records delivery quant,
first_visible_client, streaming, terminal, usage. Read-only.
"""
import time, json, ctypes, sys
import requests

KERNEL = "http://127.0.0.1:23336"
PROVIDER, MODEL = "Cherry-deepseek", "deepseek-flash"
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


def pct(v, p):
    s = sorted(v)
    if not s: return None
    if len(s) == 1: return float(s[0])
    k = (len(s) - 1) * p / 100.0; f = int(k); c = min(f + 1, len(s) - 1)
    return round(s[f] if f == c else s[f] + (s[c] - s[f]) * (k - f), 1)


def one(prompt, tag, turn_deadline):
    t_send = time.time() * 1000.0
    sid = requests.post(KERNEL + "/session", json={"agent": "eureka", "model": {"provider": PROVIDER, "model_id": MODEL}, "title": "lead_burst_" + tag}, timeout=(6, 20)).json()
    sid = sid.get("session_id") or sid.get("id") or (sid.get("data") or {}).get("session_id")
    requests.post(KERNEL + "/session/%s/prompt" % sid, json={"text": prompt}, timeout=(6, 25))
    frames, cur = [], {}
    r = requests.get(KERNEL + "/api/event?session_id=%s&after_seq=-1" % sid, stream=True, timeout=(6, 30))
    try:
        for raw in r.iter_lines(decode_unicode=False):
            t_recv = time.time() * 1000.0
            if time.time() * 1000.0 > turn_deadline:
                break
            if raw is None: continue
            line = raw.decode("utf-8", "replace").rstrip("\r")
            if line == "":
                if cur:
                    fr = _parse(cur, t_recv); 
                    if fr: frames.append(fr)
                    cur = {}
                    if fr and fr["type"] == "session.terminal": break
                continue
            if line.startswith("event:"): cur["type"] = line[6:].strip()
            elif line.startswith("data:"): cur["data"] = line[5:].strip()
    finally:
        r.close()
    typ = [f["type"] for f in frames]
    dv = [f["quant"] for f in frames if isinstance(f.get("quant"), (int, float)) and f["type"].startswith("part.")]
    fv = [f["recv"] - t_send for f in frames if f["type"].startswith("part.text") or f["type"].startswith("part.reasoning")]
    term = [f for f in frames if f["type"] == "session.terminal"]
    asst = [f for f in frames if f["type"] == "message.assistant"]
    return {
        "tag": tag, "sid": sid, "n_frames": len(frames),
        "delta_events": sum(1 for t in typ if t.endswith(".delta")),
        "streaming": any(t.endswith(".delta") or t.endswith(".started") for t in typ),
        "first_visible_client_ms": round(min(fv), 1) if fv else None,
        "delivery_quant_p50": pct(dv, 50), "delivery_quant_p95": pct(dv, 95), "n_deliv": len(dv),
        "tool_call": "tool.call" in typ, "tool_result": "tool.result" in typ,
        "terminal_reason": (term[-1]["data"].get("reason") if term and isinstance(term[-1].get("data"), dict) else None) if term else "NO_TERMINAL",
        "usage": (asst[-1]["data"].get("usage") if asst and isinstance(asst[-1]["data"], dict) else None),
    }


def _parse(cur, t_recv):
    try: row = json.loads(cur.get("data") or "{}")
    except Exception: row = {}
    fr = {"type": cur.get("type"), "recv": t_recv, "appended": row.get("appended_at_ms"), "data": row.get("data") or row}
    if isinstance(fr.get("appended"), (int, float)): fr["quant"] = t_recv - fr["appended"]
    return fr


if __name__ == "__main__":
    n_long = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    runs = []
    overall = time.monotonic() + 110
    plan = [("long", LONG)] * n_long + [("tool", TOOL)]
    for tag, pr in plan:
        if time.monotonic() > overall or avail_mb() < 6144:
            runs.append({"tag": tag, "aborted": "deadline_or_avail"}); break
        try:
            runs.append(one(pr, tag, time.time() * 1000.0 + 30000))
        except Exception as e:
            runs.append({"tag": tag, "error": repr(e)[:160]})
    # aggregate
    longs = [r for r in runs if r.get("tag") == "long" and "error" not in r and "aborted" not in r]
    agg = {
        "n_long_ok": len(longs),
        "dv_p50": pct([x for r in longs for x in [r["delivery_quant_p50"]] if isinstance(x, (int, float))], 50),
        "first_visible_p50": pct([r["first_visible_client_ms"] for r in longs if r.get("first_visible_client_ms")], 50),
        "delta_events_mean": round(sum(r["delta_events"] for r in longs) / len(longs), 1) if longs else None,
        "streaming_all": all(r["streaming"] for r in longs) if longs else None,
        "terminal_all": all(r["terminal_reason"] == "completed" for r in longs) if longs else None,
        "prompt_tokens": (longs[0]["usage"] or {}).get("prompt_tokens") if longs else None,
    }
    print(json.dumps({"avail_mb": avail_mb(), "aggregate": agg, "runs": runs}, ensure_ascii=False, indent=2))
