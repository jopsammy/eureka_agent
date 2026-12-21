# -*- coding: utf-8 -*-
"""独立验证 B：真实运行栈只读（kernel 23336 / bridge 8770），root + child。
并与 truth DB 的 rm_message/rm_part 计数对拍。只读，不重启、不杀进程。
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = r"D:\eureka_agent"
MODULES = os.path.join(PROJ, "modules")
if MODULES not in sys.path:
    sys.path.insert(0, MODULES)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from 模块i_EurekaProkaryon.readmodel.query import ReadModelQuery  # noqa: E402

TRUTH_DB = os.path.join(MODULES, "模块i_EurekaProkaryon", "data", "truth_eureka.db")
KERNEL = "http://127.0.0.1:23336"
BRIDGE = "http://127.0.0.1:8770"
ROOT = "ses_4vqws52bmd7ukgpynv3xbjlh"
CHILD = "ses_k5vb244ak6ipmdpngnffkhyy"


def get_json(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, json.loads(r.read().decode("utf-8", "replace"))


def nonempty_text(t):
    return isinstance(t, str) and bool(t.strip())


def analyze_kernel_view(obj):
    msgs = obj.get("messages") if isinstance(obj, dict) else None
    msgs = msgs if isinstance(msgs, list) else []
    user_total = user_text = 0
    tool = reasoning = text = 0
    for m in msgs:
        if not isinstance(m, dict):
            continue
        role = m.get("role")
        parts = m.get("parts") or []
        has_text = False
        for p in parts:
            if not isinstance(p, dict):
                continue
            pt = p.get("type")
            if pt == "text":
                text += 1
                d = p.get("data") if isinstance(p.get("data"), dict) else {}
                if nonempty_text(d.get("text")):
                    has_text = True
            elif pt in ("tool_call", "tool_result", "tool"):
                tool += 1
            elif pt == "reasoning":
                reasoning += 1
        if role == "user":
            user_total += 1
            if has_text:
                user_text += 1
    nc = obj.get("next_cursor") if isinstance(obj, dict) else "NO_DICT"
    return {
        "messages_total": len(msgs),
        "user_total": user_total,
        "user_with_text": user_text,
        "text_parts": text,
        "tool_parts": tool,
        "reasoning_parts": reasoning,
        "next_cursor": nc,
        "next_cursor_type": type(nc).__name__,
    }


def analyze_bridge_data(obj):
    data = obj.get("data") if isinstance(obj, dict) else obj
    data = data if isinstance(data, list) else []
    user_total = user_text = 0
    tool = reasoning = text = 0
    for m in data:
        if not isinstance(m, dict):
            continue
        mtype = m.get("type")
        content = m.get("content") or []
        has_text = False
        for c in content:
            if not isinstance(c, dict):
                continue
            ct = c.get("type")
            if ct == "text":
                text += 1
                if nonempty_text(c.get("text")):
                    has_text = True
            elif ct == "tool":
                tool += 1
            elif ct == "reasoning":
                reasoning += 1
        if mtype == "user":
            user_total += 1
            if has_text:
                user_text += 1
    return {
        "messages_total": len(data),
        "user_total": user_total,
        "user_with_text": user_text,
        "text_parts": text,
        "tool_parts": tool,
        "reasoning_parts": reasoning,
    }


def truth_counts(sid):
    q = ReadModelQuery(TRUTH_DB)
    try:
        view = q.list_messages(sid, after_seq=-1, limit=200)
        if view is None:
            return {"exists": False}
        msgs = view.get("messages") or []
        user = sum(1 for m in msgs if m.get("role") == "user")
        asst = sum(1 for m in msgs if m.get("role") == "assistant")
        tc = tr = rs = tx = 0
        for m in msgs:
            for p in m.get("parts") or []:
                t = p.get("type")
                if t == "tool_call":
                    tc += 1
                elif t == "tool_result":
                    tr += 1
                elif t == "reasoning":
                    rs += 1
                elif t == "text":
                    tx += 1
        return {
            "exists": True,
            "rm_message_total": len(msgs),
            "user": user,
            "assistant": asst,
            "rm_part_tool_call": tc,
            "rm_part_tool_result": tr,
            "rm_part_reasoning": rs,
            "rm_part_text": tx,
            "next_cursor": view.get("next_cursor"),
        }
    finally:
        q.close()


def main():
    report = {"kernel": KERNEL, "bridge": BRIDGE, "sessions": {}}
    ok = True
    for label, sid in (("root", ROOT), ("child", CHILD)):
        entry = {"session_id": sid, "label": label}
        try:
            st, kobj = get_json(f"{KERNEL}/session/{sid}/message?after_seq=-1&limit=200")
            entry["kernel_status"] = st
            entry["kernel"] = analyze_kernel_view(kobj)
        except Exception as e:
            entry["kernel_error"] = f"{type(e).__name__}: {e}"
            ok = False
        try:
            st, bobj = get_json(f"{BRIDGE}/api/session/{sid}/message")
            entry["bridge_status"] = st
            entry["bridge"] = analyze_bridge_data(bobj)
        except Exception as e:
            entry["bridge_error"] = f"{type(e).__name__}: {e}"
            ok = False
        try:
            entry["truth"] = truth_counts(sid)
        except Exception as e:
            entry["truth_error"] = f"{type(e).__name__}: {e}"
            ok = False
        report["sessions"][label] = entry
    report["ok"] = ok
    path = os.path.join(HERE, "verify_B_live.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print("WROTE", path)
    for label, e in report["sessions"].items():
        print("==", label, e["session_id"])
        for k in ("kernel", "bridge", "truth"):
            if k in e:
                print("  ", k, json.dumps(e[k], ensure_ascii=False))


if __name__ == "__main__":
    main()
