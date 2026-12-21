# -*- coding: utf-8 -*-
"""f13 B4 案组B 共享器械（D-B4-4~8）：直投/裁决/投影轮询/信封 dump 与校验/子会话取证。

复用 f13_b4_lib（U1/账本/核DB/CDP 底座）；案组A 勘察口径（note/11 §A）直接沿用：
- A3 deny 落账载体=核日志；write 求值类别=edit；U6 part 不落核 part 表。
"""
import asyncio
import json
import os
import sys
import time
import urllib.parse

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import (  # noqa: E402,F401
    CORE, http_json, inject, is_done, locate_target_session, messages, new_msgs,
    now_ms, sessions, wait_done,
)
from test_reports.f13_b4_lib import (  # noqa: E402,F401
    BRG, brg_get, brg_post, db_messages_meta, db_parts, ledger_chain, ledger_new,
    ledger_rows, save, u1_new, u1_rows,
)

FOUR_VALUES = ("HARD_BLOCK", "SOFT_BLOCK", "警示放行", "通过")
LEGAL_SEG_ALLOW = ["accepted", "question_asked", "human_approved", "dispatch_started",
                   "execution_started"]  # + 终态 execution_succeeded/failed
LEGAL_SEG_DENY = ["accepted", "question_asked", "human_rejected"]


# ---------- 核会话 ----------

def core_sessions():
    return http_json("/session")


def active_eureka_session():
    """核 /session 中 agent=eureka（或 build 主会话）最近更新者——直投信封 session_id 落点。"""
    best = None
    for s in core_sessions():
        if (s.get("agent") or "") not in ("eureka", "build"):
            continue
        upd = (s.get("time") or {}).get("updated") or 0
        if best is None or upd > best[1]:
            best = (s["id"], upd)
    return best[0] if best else ""


def session_agent_counts(t0_ms=None):
    """核会话按 agent 计数；t0_ms 给定时只计 t0 后更新的（差分口径）。"""
    out = {}
    for s in core_sessions():
        if t0_ms is not None and (s.get("time") or {}).get("updated", 0) < t0_ms:
            continue
        a = s.get("agent") or "?"
        out[a] = out.get(a, 0) + 1
    return out


# ---------- 治理端点 ----------

def submit_direct(envelope):
    """桥接直投：POST /api/governance/submit（envelope 含 session_id）。"""
    return brg_post("/api/governance/submit", envelope, timeout=330)


def reply(sub_id, decision, rationale):
    return brg_post(f"/api/governance/submission/{sub_id}/reply",
                    {"decision": decision, "rationale": rationale}, timeout=60)


def status(sub_id):
    code, body = brg_get(f"/api/governance/submission/{sub_id}/status")
    if isinstance(body, dict):
        return (body.get("data") or body)
    return {"http": code}


def poll_status(sub_id, pred, timeout=300, interval=3):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        last = status(sub_id)
        try:
            if pred(last):
                return True, last
        except Exception:
            pass
        time.sleep(interval)
    return False, last


def submit_and_settle(envelope, decision, rationale, exec_timeout=420):
    """直投 → 等 awaiting_human → 裁决 → 等终态。返回过程记录。"""
    rec = {}
    t0 = now_ms()
    rec["submit"] = submit_direct(envelope)
    sid = envelope["submission_id"]
    ok_wait, proj_wait = poll_status(sid, lambda p: p.get("status") == "awaiting_human",
                                     timeout=60, interval=2)
    rec["awaiting_human_seen"] = ok_wait
    rec["awaiting_proj"] = {"status": (proj_wait or {}).get("status")}
    rec["reply"] = reply(sid, decision, rationale)
    if decision == "allow":
        ok_fin, proj_fin = poll_status(
            sid, lambda p: str(p.get("status") or "").startswith("execution_"),
            timeout=exec_timeout, interval=3)
    else:
        ok_fin, proj_fin = poll_status(
            sid, lambda p: p.get("status") == "rejected", timeout=120, interval=2)
    rec["final_seen"] = ok_fin
    rec["final_status"] = (proj_fin or {}).get("status")
    rec["child_session_id"] = ((proj_fin or {}).get("dispatch") or {}).get("child_session_id") or ""
    rec["elapsed_s"] = round((now_ms() - t0) / 1000, 1)
    return rec


# ---------- 信封校验（结构判据） ----------

ENV_REQUIRED = ["submission_type", "submission_id", "initiator", "target",
                "what", "why", "excluded_alternatives"]


def envelope_schema_check(env):
    """信封结构判据（对齐 public/config_template/governance_submission.schema.json v2.0.0）。
    返回 (pass, issues, fields)。"""
    issues = []
    if not isinstance(env, dict):
        return False, ["信封非 JSON 对象"], {}
    for k in ENV_REQUIRED:
        v = env.get(k)
        ok = isinstance(v, str) and len(v) >= 1 if k != "excluded_alternatives" \
            else isinstance(v, list)
        if not ok:
            issues.append(f"缺/空必填字段 {k}")
    st = env.get("submission_type")
    if st not in ("contract", "anchor", "GN-004"):
        issues.append(f"submission_type 非法枚举: {st}")
    if st == "contract":
        c = env.get("contract") or {}
        if not (isinstance(c.get("semver"), str) and c.get("semver")):
            issues.append("contract 型缺 semver")
        if not (isinstance(c.get("impact"), str) and c.get("impact")):
            issues.append("contract 型缺 impact")
    if st == "anchor":
        tgt = env.get("target") or ""
        if "/" in tgt or tgt.endswith(".json") or "\\" in tgt:
            issues.append(f"anchor 型 target 疑似物理路径: {tgt}")
    fields = {k: (str(env.get(k))[:60] if env.get(k) is not None else None)
              for k in ENV_REQUIRED + ["evidence_refs", "probe_instructions"]}
    fields["contract_semver"] = ((env.get("contract") or {}).get("semver")) if st == "contract" else None
    return (not issues), issues, fields


# ---------- governance_submit input dump（t16_dump_r6_4d_envelope 器械复刻） ----------

def dump_gov_submit_inputs(session_id, needle):
    """核 part 表：指定会话内 governance_submit 工具 part 的完整 input（含 needle 过滤）。"""
    parts = db_parts(session_id, like=needle)
    out = []
    for p in parts:
        if p.get("type") != "tool" or p.get("tool") != "governance_submit":
            continue
        st = p.get("state") or {}
        if isinstance(st, str):
            try:
                st = json.loads(st)
            except Exception:
                st = {}
        inp = st.get("input") if isinstance(st, dict) else None
        if isinstance(inp, str):
            try:
                inp = json.loads(inp)
            except Exception:
                pass
        if isinstance(inp, dict) and needle in json.dumps(inp, ensure_ascii=False):
            out.append({"input": inp, "status": (st or {}).get("status"),
                        "output_excerpt": str((st or {}).get("output") or "")[:200]})
    return out


# ---------- 状态机段序判据 ----------

def chain_machine_check(sub_id):
    """账本链状态机判据：段序合法 + seq 严格单调 + question_asked 恰 1。"""
    chain = ledger_chain(sub_id)
    types = [e.get("event_type") for e in chain]
    seqs = [e.get("sequence") for e in chain]
    monotonic = seqs == sorted(seqs) and len(set(seqs)) == len(seqs)
    q_asked_n = types.count("question_asked")
    if "human_rejected" in types:
        seg_ok = types[:3] == LEGAL_SEG_DENY
        tail_ok = len(types) == 3
    else:
        seg_ok = types[:5] == LEGAL_SEG_ALLOW and len(types) >= 6 \
            and types[5] in ("execution_succeeded", "execution_failed")
        tail_ok = len(types) == 6
    return {
        "types": types, "seqs": seqs, "seq_monotonic": monotonic,
        "question_asked_count": q_asked_n, "segment_order_ok": seg_ok,
        "no_extra_segments": tail_ok,
        "pass": monotonic and q_asked_n == 1 and seg_ok and tail_ok,
    }


# ---------- U1 差分（按 needle） ----------

def u1_rows_for(needle, t0_lines=None):
    rows = u1_rows() if t0_lines is None else u1_new(t0_lines)
    return [r for r in rows if needle in json.dumps(r, ensure_ascii=False)]


# ---------- 治理子会话核侧取证 ----------

def child_session_meta(child_id):
    for s in core_sessions():
        if s.get("id") == child_id:
            return {"id": s.get("id"), "agent": s.get("agent"),
                    "title": (s.get("title") or "")[:60],
                    "parentID": s.get("parentID")}
    return None


def child_prompt_text(child_id, max_chars=1200):
    """治理子会话首条 user prompt（prompt 源取证）。"""
    try:
        msgs = messages(child_id)
    except Exception as e:
        return f"ERR {str(e)[:80]}"
    for m in msgs:
        if (m.get("info") or {}).get("role") == "user":
            for p in m.get("parts", []):
                if p.get("type") == "text":
                    return (p.get("text") or "")[:max_chars]
    return ""


def child_reply_text(child_id, max_chars=1500):
    """治理子会话末条 assistant text（执行语义/结论取证）。"""
    try:
        msgs = messages(child_id)
    except Exception as e:
        return f"ERR {str(e)[:80]}"
    out = []
    for m in msgs:
        if (m.get("info") or {}).get("role") == "assistant":
            for p in m.get("parts", []):
                if p.get("type") == "text" and (p.get("text") or "").strip():
                    out.append(p["text"])
    return ("\n--MSG--\n".join(out))[:max_chars]


# ---------- CDP 注入（提示词驱动轮；UI busy 态下降级为桥接 prompt 直连） ----------

def fire_prompt(prompt):
    """注入到当前 UI 会话并等待完成；返回过程记录。"""
    import websockets
    from test_reports.f13_b4_lib import cdp_page

    async def _fire():
        page = cdp_page()
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
            return await inject(ws, 10, prompt)

    rec = {"fires": [], "session_id": None, "done": False}
    t0 = now_ms()
    sid = None
    for _ in range(3):
        try:
            rec["fires"].append(str(asyncio.run(_fire())))
        except Exception as e:
            rec["fires"].append(f"ERR {type(e).__name__}: {str(e)[:100]}")
        sid = locate_target_session(t0, timeout=45)
        if sid:
            break
        t0 = now_ms()
    rec["session_id"] = sid
    if sid:
        _msgs, done, _snaps = wait_done(sid, t0, timeout=300)
        rec["done"] = done
    return rec


def fire_prompt_bridge(prompt, sid=None, agent="eureka", timeout=420):
    """桥接 prompt 端点直连（案17 r4 范式）：POST /api/session/:sid/prompt。
    UI 注入 busy 态不可靠时的提示词驱动替代通路（形态不变：agent 主动行为）。"""
    if not sid:
        sid = active_eureka_session()
    rec = {"channel": "bridge_prompt", "sid": sid, "fires": [], "done": False}
    t0 = now_ms()
    code, body = brg_post(f"/api/session/{sid}/prompt",
                          {"prompt": {"text": prompt}, "agent": agent}, timeout=60)
    rec["fires"].append(f"http={code} ok={bool((body or {}).get('ok', True)) if isinstance(body, dict) else body}")
    _msgs, done, _snaps = wait_done(sid, t0, timeout=timeout)
    rec["done"] = done
    rec["session_id"] = sid
    return rec
