#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lead post-restart smoke: stream SSE from kernel 23336 with CLIENT recv timestamps.
Reports first_visible_client, delivery quantization (recv_epoch - appended_at_ms),
n_delta, streaming, terminal reason, and usage prompt_tokens. Read-only. No key print.
Code-level deadline per turn; avail gate.
"""
import time, json, sys, ctypes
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
    return float(s[f]) if f == c else s[f] + (s[c] - s[f]) * (k - f)


def one(prompt, tag, deadline):
    t_send = time.time() * 1000.0
    body = {"agent": "eureka", "model": {"provider": PROVIDER, "model_id": MODEL}, "title": "lead_smoke_" + tag}
    sid = requests.post(KERNEL + "/session", json=body, timeout=(8, 20)).json()
    sid = sid.get("session_id") or sid.get("id") or (sid.get("data") or {}).get("session_id")
    requests.post(KERNEL + "/session/%s/prompt" % sid, json={"text": prompt}, timeout=(8, 25))
    frames, cur, t0 = [], {}, time.monotonic()
    r = requests.get(KERNEL + "/api/event?session_id=%s&after_seq=-1" % sid, stream=True, timeout=(8, 30))
    rec = {"tag": tag, "sid": sid}
    for raw in r.iter_lines(decode_unicode=False):
        t_recv = time.time() * 1000.0
        if time.monotonic() - t0 > 28 or time.monotonic() > deadline:
            rec["aborted"] = "deadline"; break
        if raw is None: continue
        line = raw.decode("utf-8", "replace").rstrip("\r")
        if line == "":
            if cur:
                fr = _parse(cur, t_recv)
                if fr: frames.append(fr)
                cur = {}
                if fr and fr["type"] == "session.terminal": break
            continue
        if line.startswith("event:"): cur["type"] = line[6:].strip()
        elif line.startswith("data:"): cur["data"] = line[5:].strip()
    r.close()
    types = [f["type"] for f in frames]
    dv = [f["quant"] for f in frames if isinstance(f.get("quant"), (int, float)) and f["type"].startswith("part.")]
    fv = [f["recv"] - t_send for f in frames if f["type"].startswith("part.text") or f["type"].startswith("part.reasoning")]
    term = [f for f in frames if f["type"] == "session.terminal"]
    asst = [f for f in frames if f["type"] == "message.assistant"]
    rec.update({
        "n_frames": len(frames),
        "delta_events": sum(1 for t in types if t.endswith(".delta")),
        "streaming": any(t.endswith(".delta") or t.endswith(".started") for t in types),
        "first_visible_client_ms": round(min(fv), 1) if fv else None,
        "delivery_quant_p50": round(pct(dv, 50), 1) if dv else None,
        "delivery_quant_p95": round(pct(dv, 95), 1) if dv else None,
        "tool_call": "tool.call" in types, "tool_result": "tool.result" in types,
        "terminal_reason": (term[-1]["data"].get("reason") if term and isinstance(term[-1].get("data"), dict) else None) if term else "NO_TERMINAL",
        "usage": (asst[-1]["data"].get("usage") if asst and isinstance(asst[-1].get("data"), dict) else None),
    })
    return rec


def _parse(cur, t_recv):
    try: row = json.loads(cur.get("data") or "{}")
    except Exception: row = {}
    fr = {"type": cur.get("type"), "recv": t_recv, "appended": row.get("appended_at_ms"), "data": row.get("data") or row}
    if isinstance(fr.get("appended"), (int, float)): fr["quant"] = round(t_recv - fr["appended"], 1)
    return fr


if __name__ == "__main__":
    deadline = time.monotonic() + 110
    out = {"avail_mb": avail_mb(), "runs": []}
    for tag, pr in (("long", LONG), ("tool", TOOL)):
        if avail_mb() < 6144: out["runs"].append({"tag": tag, "aborted": "avail"}); continue
        try: out["runs"].append(one(pr, tag, deadline))
        except Exception as e: out["runs"].append({"tag": tag, "error": repr(e)[:200]})
    print(json.dumps(out, ensure_ascii=False, indent=2))
