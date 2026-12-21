# -*- coding: utf-8 -*-
"""独立验证 A（真实数据机制复现）+ D（红先证敏感性）。

只读 truth_eureka.db（mode=ro + query_only）。用真实 rm_message/rm_part 行：
- 旧逻辑投影：只读 parts、不读 content（= 移除 item.content 后调用现函数，等价 pre-F1）
- 新逻辑投影：现 `_normalize_prokaryon_message` + `_project_message`
比较 user 文本块、assistant tool/reasoning 是否保留。

不改任何产品文件；只写本目录 JSON/输出。
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = r"D:\eureka_agent"
MODULES = os.path.join(PROJ, "modules")
if MODULES not in sys.path:
    sys.path.insert(0, MODULES)

# 让 module0 导入期不联网（strict 只认显式 base；不做 lease/canonical 探测）
os.environ.setdefault("EUREKA_KERNEL_BACKEND", "prokaryon")
os.environ.setdefault("EUREKA_KERNEL_BASE_URL", "http://127.0.0.1:23336")

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
from 模块i_EurekaProkaryon.readmodel.query import ReadModelQuery  # noqa: E402

TRUTH_DB = os.path.join(MODULES, "模块i_EurekaProkaryon", "data", "truth_eureka.db")
SESSIONS = [
    "ses_4vqws52bmd7ukgpynv3xbjlh",
    "ses_stoj5bnniesvawpdxjpmjhig",
    "ses_z6uxz5phaenferr5pqwld27l",
]
ROOT = "ses_4vqws52bmd7ukgpynv3xbjlh"
CHILD = "ses_k5vb244ak6ipmdpngnffkhyy"


def _texts(proj):
    if not proj:
        return []
    out = []
    for c in proj.get("content") or []:
        if isinstance(c, dict) and c.get("type") == "text":
            t = c.get("text")
            if isinstance(t, str) and t.strip():
                out.append(t)
    return out


def _part_counts(proj):
    counts = {"text": 0, "tool": 0, "reasoning": 0, "step": 0}
    for c in (proj or {}).get("content") or []:
        if not isinstance(c, dict):
            continue
        t = c.get("type")
        if t == "text":
            counts["text"] += 1
        elif t == "tool":
            counts["tool"] += 1
        elif t == "reasoning":
            counts["reasoning"] += 1
        elif t in ("step-start", "step-finish"):
            counts["step"] += 1
    return counts


def project_new(item):
    return kernel._project_message(kernel._normalize_prokaryon_message(item))


def project_old(item):
    # 旧逻辑 = 不读 message 级 content：把 content 置空后再走现函数（F1 块失效，其余逐字一致）
    stripped = dict(item)
    stripped["content"] = None
    return kernel._project_message(kernel._normalize_prokaryon_message(stripped))


def analyze(query, sid):
    view = query.list_messages(sid, after_seq=-1, limit=200)
    if view is None:
        return {"session_id": sid, "exists": False}
    msgs = view.get("messages") or []
    user_total = user_content_nonempty = 0
    new_user_with_text = old_user_with_text = 0
    new_user_empty = old_user_empty = 0
    new_user_text_chars = old_user_text_chars = 0
    asst_total = 0
    new_tool = old_tool = new_reason = old_reason = new_asst_text = 0
    empty_user_examples = []
    for item in msgs:
        role = item.get("role")
        new = project_new(item)
        old = project_old(item)
        if role == "user":
            user_total += 1
            content = item.get("content")
            if isinstance(content, str) and content.strip():
                user_content_nonempty += 1
            nt = _texts(new)
            ot = _texts(old)
            new_user_text_chars += sum(len(x) for x in nt)
            old_user_text_chars += sum(len(x) for x in ot)
            if nt:
                new_user_with_text += 1
            else:
                new_user_empty += 1
                if len(empty_user_examples) < 3:
                    empty_user_examples.append({
                        "message_id": item.get("message_id"),
                        "content_head": (content[:60] if isinstance(content, str) else None),
                        "parts_len": len(item.get("parts") or []),
                    })
            if ot:
                old_user_with_text += 1
            else:
                old_user_empty += 1
        elif role == "assistant":
            asst_total += 1
            nc = _part_counts(new)
            oc = _part_counts(old)
            new_tool += nc["tool"]
            old_tool += oc["tool"]
            new_reason += nc["reasoning"]
            old_reason += oc["reasoning"]
            new_asst_text += nc["text"]
    return {
        "session_id": sid,
        "exists": True,
        "messages_total": len(msgs),
        "next_cursor": view.get("next_cursor"),
        "user_total": user_total,
        "user_content_nonempty": user_content_nonempty,
        "user_with_text_new": new_user_with_text,
        "user_with_text_old": old_user_with_text,
        "user_empty_new": new_user_empty,
        "user_empty_old": old_user_empty,
        "user_text_chars_new": new_user_text_chars,
        "user_text_chars_old": old_user_text_chars,
        "assistant_total": asst_total,
        "assistant_tool_parts_new": new_tool,
        "assistant_tool_parts_old": old_tool,
        "assistant_reasoning_parts_new": new_reason,
        "assistant_reasoning_parts_old": old_reason,
        "assistant_text_parts_new": new_asst_text,
        "empty_user_examples": empty_user_examples,
    }


def main():
    q = ReadModelQuery(TRUTH_DB)
    try:
        ro = q.readonly_proof()
        results = [analyze(q, sid) for sid in SESSIONS]
        # child 若存在也纳入
        if CHILD not in SESSIONS:
            results.append(analyze(q, CHILD))
    finally:
        q.close()

    out = {
        "truth_db": TRUTH_DB,
        "readonly_proof": ro,
        "sessions": results,
        "verdict": {},
    }
    # D 红先证敏感性：对每个含 user 的会话，old 必须有空块、new 必须无空块
    red_ok = True
    green_ok = True
    for r in results:
        if not r.get("exists") or r.get("user_total", 0) == 0:
            continue
        if r["user_empty_old"] <= 0 and r["user_content_nonempty"] > 0:
            red_ok = False  # 旧逻辑未复现空块 => 判据不敏感
        if r["user_empty_new"] != 0 or r["user_with_text_new"] != r["user_total"]:
            green_ok = False
    out["verdict"]["RED_old_logic_produces_empty_user"] = red_ok
    out["verdict"]["GREEN_new_function_all_user_text"] = green_ok
    out["verdict"]["assistant_tool_preserved"] = all(
        r.get("assistant_tool_parts_new", 0) == r.get("assistant_tool_parts_old", 0)
        for r in results if r.get("exists")
    )
    out["verdict"]["assistant_reasoning_preserved"] = all(
        r.get("assistant_reasoning_parts_new", 0) == r.get("assistant_reasoning_parts_old", 0)
        for r in results if r.get("exists")
    )
    path = os.path.join(HERE, "verify_A_realdata.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("WROTE", path)
    print("verdict", json.dumps(out["verdict"], ensure_ascii=False))
    for r in results:
        print(json.dumps({k: r.get(k) for k in (
            "session_id", "exists", "messages_total", "next_cursor", "user_total",
            "user_content_nonempty", "user_with_text_old", "user_with_text_new",
            "user_empty_old", "user_empty_new", "assistant_total",
            "assistant_tool_parts_new", "assistant_reasoning_parts_new",
            "assistant_text_parts_new")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
