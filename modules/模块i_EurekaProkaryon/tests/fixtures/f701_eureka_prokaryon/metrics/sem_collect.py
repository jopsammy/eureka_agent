"""F701 E0-SEM · 全量语义采集（完整 assistant 文本 / tool 序列 / 终止语义 / 事件类型 / seq / usage）。

定位：``run_case.py --metric SEM`` 的实现。对同一组短 prompt 逐条驱动当前臂：

    POST /session → POST /session/{id}/prompt → 等完成（baseline: busy→非 busy；
    A0: state=terminal）→ 读该 session 的 event 表（只读）→ 归一化采集。

profile（``--profile`` 或 env ``F701_SEM_PROFILE``，默认 ``extended``）：
  - ``base``     = E0c 原始 3 条纯文本 prompt（向后兼容）；
  - ``extended`` = 3 条纯文本 + 1 条 tool_call 样本（f701_echo）。

产物 ``sem_dump.json``（默认落在 ``--json-out`` 同目录）::

    {"arm","provider","model","profile","prompts":[{prompt,assistant_text,tools:[...],
      tool_ledger:{...},usage:{...},terminal:{...},event_types:[...],seqs:[...]}],
     "counts_by_type":{...}}

纪律：
  - 每 prompt 代码级墙 ≤30s；整案 ≤110s（下传 probe_lib Wall）。
  - 超时 / 缺数据 → UNDECIDABLE（绝不把超时写成空值冒充「确认空」）。
  - 只读 event 表（lib.db_events），不写任何账本。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from typing import Any, Mapping, Sequence

import probe_lib as lib

# profile = 同一组 prompt 在 baseline / fixed 两臂上逐条重放。
#   base     = E0c 原始 3 条纯文本样本（保留，向后兼容）
#   extended = 3 条纯文本 + 1 条 tool_call 样本（E0c-SEM 扩样默认）
PROFILE_PROMPTS: dict[str, list[str]] = {
    "base": [
        "Reply with exactly: OK",
        "What is 2+2? Reply with the number only.",
        "Say the single word: ECHO",
    ],
    "extended": [
        "Reply with exactly: OK",
        "What is 2+2? Reply with the number only.",
        'Use the f701_echo tool with value "ping", then reply with the single word DONE.',
        "Reply with the single word: ECHO",
    ],
}
DEFAULT_PROFILE = "extended"
DEFAULT_PROMPTS = list(PROFILE_PROMPTS[DEFAULT_PROFILE])
TOOL_PROMPT_MARKER = "f701_echo"
PROMPT_WALL_S = 30.0
CASE_WALL_S = 110.0
DUMP_NAME = "sem_dump.json"


def prompts_for_profile(profile: str) -> list[str]:
    key = str(profile or DEFAULT_PROFILE).strip().lower()
    if key not in PROFILE_PROMPTS:
        raise ValueError(f"unknown SEM profile {profile!r}; known={sorted(PROFILE_PROMPTS)}")
    return list(PROFILE_PROMPTS[key])


def _json_safe(value: Any, limit: int = 400) -> str:
    if isinstance(value, str):
        text = value
    else:
        try:
            text = json.dumps(value, ensure_ascii=False, sort_keys=True)
        except (TypeError, ValueError):
            text = str(value)
    return text if len(text) <= limit else text[:limit] + "…"


def _normalize_tool_args(value: Any) -> Any:
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


def _roles_from_events(events: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    """opencode：message.updated 的 data.info.{id,role}。"""
    roles: dict[str, str] = {}
    for row in events:
        type_ = str(row.get("type") or "")
        if not type_.startswith("message.updated"):
            continue
        data = row.get("data") if isinstance(row.get("data"), Mapping) else {}
        info = data.get("info") if isinstance(data.get("info"), Mapping) else data
        mid = info.get("id") or info.get("message_id")
        role = info.get("role")
        if isinstance(mid, str) and isinstance(role, str):
            roles[mid] = role
    return roles


def _assistant_text(arm: str, events: Sequence[Mapping[str, Any]]) -> str:
    if arm == "baseline":
        roles = _roles_from_events(events)
        parts: dict[str, tuple[int, str]] = {}
        order = 0
        for row in events:
            type_ = str(row.get("type") or "")
            if not type_.startswith("message.part.updated"):
                continue
            data = row.get("data") if isinstance(row.get("data"), Mapping) else {}
            part = data.get("part") if isinstance(data.get("part"), Mapping) else {}
            if str(part.get("type")) != "text":
                continue
            mid = part.get("messageID") or part.get("message_id")
            role = roles.get(str(mid)) if mid is not None else None
            if role == "user":
                continue
            pid = str(part.get("id") or part.get("part_id") or f"p{order}")
            text = part.get("text")
            if not isinstance(text, str):
                inner = part.get("data") if isinstance(part.get("data"), Mapping) else {}
                text = inner.get("text") if isinstance(inner.get("text"), str) else ""
            if pid not in parts:
                parts[pid] = (order, text)
                order += 1
            else:
                parts[pid] = (parts[pid][0], text)
        return "".join(text for _order, text in sorted(parts.values(), key=lambda x: x[0]))

    chunks: list[str] = []
    for row in events:
        if str(row.get("type") or "") != "message.assistant":
            continue
        data = row.get("data") if isinstance(row.get("data"), Mapping) else {}
        text = data.get("text")
        if isinstance(text, str) and text:
            chunks.append(text)
    return "".join(chunks)


def _tool_sequence(arm: str, events: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    tools: list[dict[str, Any]] = []
    if arm == "baseline":
        # opencode 对同一 part 会多次 message.part.updated（流式/状态迁移）；
        # 按 part.id 去重（保留首次出现顺序，取最后状态），否则工具序列会虚假膨胀。
        by_part: dict[str, tuple[int, dict[str, Any]]] = {}
        order = 0
        for row in events:
            type_ = str(row.get("type") or "")
            if not type_.startswith("message.part.updated"):
                continue
            data = row.get("data") if isinstance(row.get("data"), Mapping) else {}
            part = data.get("part") if isinstance(data.get("part"), Mapping) else {}
            if str(part.get("type")) != "tool":
                continue
            state = part.get("state") if isinstance(part.get("state"), Mapping) else {}
            name = part.get("tool") or part.get("name") or part.get("toolName")
            item = {
                "name": str(name) if name is not None else "",
                "arguments": _json_safe(_normalize_tool_args(state.get("input"))),
                "result": _json_safe(state.get("output")),
                "status": state.get("status"),
            }
            pid = str(part.get("id") or part.get("part_id") or f"p{order}")
            if pid not in by_part:
                by_part[pid] = (order, item)
                order += 1
            else:
                by_part[pid] = (by_part[pid][0], item)
        return [item for _order, item in sorted(by_part.values(), key=lambda x: x[0])]

    pending: dict[str, dict[str, Any]] = {}
    for row in events:
        type_ = str(row.get("type") or "")
        data = row.get("data") if isinstance(row.get("data"), Mapping) else {}
        if type_ == "tool.call":
            call_id = str(data.get("tool_call_id") or "")
            item = {
                "name": str(data.get("name") or ""),
                "arguments": _json_safe(_normalize_tool_args(data.get("arguments"))),
                "result": None,
                "ok": None,
            }
            pending[call_id] = item
            tools.append(item)
        elif type_ == "tool.result":
            call_id = str(data.get("tool_call_id") or "")
            item = pending.get(call_id)
            if item is None:
                item = {"name": str(data.get("name") or ""), "arguments": None,
                        "result": None, "ok": None}
                pending[call_id] = item
                tools.append(item)
            item["result"] = _json_safe(data.get("content"))
            item["ok"] = bool(data.get("ok"))
    return tools


def _usage(arm: str, events: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """逐 prompt 的 token 用量（两臂形状不同，统一到 prompt/completion/total）。

    - baseline：opencode ``message.updated.1`` 的 ``info.tokens``（input/output/total），
      按 message id 去重后求和；
    - A0：``message.assistant`` 的 ``data.usage``（prompt_tokens/completion_tokens/total_tokens），
      每次模型调用一条，求和。
    ``observed=False`` 表示账本里没有可判读的 usage —— 不得当作 0 token。
    """
    if arm == "baseline":
        per_message: dict[str, Mapping[str, Any]] = {}
        finish_by_message: dict[str, str] = {}
        for row in events:
            type_ = str(row.get("type") or "")
            if not type_.startswith("message.updated"):
                continue
            data = row.get("data") if isinstance(row.get("data"), Mapping) else {}
            info = data.get("info") if isinstance(data.get("info"), Mapping) else data
            if str(info.get("role")) != "assistant":
                continue
            mid = info.get("id") or info.get("message_id")
            tokens = info.get("tokens")
            if isinstance(mid, str) and isinstance(tokens, Mapping):
                per_message[mid] = tokens
            finish = info.get("finish")
            if isinstance(mid, str) and isinstance(finish, str) and finish:
                finish_by_message[mid] = finish
        finishes = list(finish_by_message.values())
        if not per_message:
            return {"observed": False, "calls": 0, "prompt_tokens": 0,
                    "completion_tokens": 0, "total_tokens": 0,
                    "source": "message.updated.1:info.tokens", "finish_reasons": finishes}
        prompt = completion = total = 0
        for tokens in per_message.values():
            prompt += int(tokens.get("input") or 0)
            completion += int(tokens.get("output") or 0)
            total += int(tokens.get("total") or 0)
        return {
            "observed": True,
            "calls": len(per_message),
            "prompt_tokens": prompt,
            "completion_tokens": completion,
            "total_tokens": total,
            "source": "message.updated.1:info.tokens",
            "finish_reasons": finishes,
        }

    calls: list[Mapping[str, Any]] = []
    for row in events:
        if str(row.get("type") or "") != "message.assistant":
            continue
        data = row.get("data") if isinstance(row.get("data"), Mapping) else {}
        usage = data.get("usage")
        if isinstance(usage, Mapping):
            calls.append(usage)
    if not calls:
        return {"observed": False, "calls": 0, "prompt_tokens": 0,
                "completion_tokens": 0, "total_tokens": 0,
                "source": "message.assistant:data.usage", "finish_reasons": []}
    prompt = sum(int(u.get("prompt_tokens") or 0) for u in calls)
    completion = sum(int(u.get("completion_tokens") or 0) for u in calls)
    total = sum(int(u.get("total_tokens") or 0) for u in calls)
    return {
        "observed": True,
        "calls": len(calls),
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_tokens": total,
        "source": "message.assistant:data.usage",
        "finish_reasons": [],
    }


def _tool_ledger(arm: str, events: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """账本侧工具证据（诚实性断言 B 的外部对照）：调用/结果事件计数 + 名称。"""
    names: list[str] = []
    call_events = 0
    result_events = 0
    statuses: list[str] = []
    if arm == "baseline":
        by_part: dict[str, Mapping[str, Any]] = {}
        order: list[str] = []
        for row in events:
            type_ = str(row.get("type") or "")
            if not type_.startswith("message.part.updated"):
                continue
            data = row.get("data") if isinstance(row.get("data"), Mapping) else {}
            part = data.get("part") if isinstance(data.get("part"), Mapping) else {}
            if str(part.get("type")) != "tool":
                continue
            pid = str(part.get("id") or part.get("part_id") or f"p{len(order)}")
            if pid not in by_part:
                order.append(pid)
            by_part[pid] = part
        for pid in order:
            part = by_part[pid]
            state = part.get("state") if isinstance(part.get("state"), Mapping) else {}
            call_events += 1
            name = part.get("tool") or part.get("name") or part.get("toolName")
            if name is not None:
                names.append(str(name))
            if state.get("output") is not None or state.get("status") in ("completed", "error"):
                result_events += 1
            status = state.get("status")
            if status is not None:
                statuses.append(str(status))
        return {
            "source": "message.part.updated.1:part(tool)",
            "call_events": call_events,
            "result_events": result_events,
            "names": names,
            "statuses": statuses,
        }

    for row in events:
        type_ = str(row.get("type") or "")
        data = row.get("data") if isinstance(row.get("data"), Mapping) else {}
        if type_ == "tool.call":
            call_events += 1
            name = data.get("name")
            if name is not None:
                names.append(str(name))
        elif type_ == "tool.result":
            result_events += 1
            name = data.get("name")
            if name is not None and str(name) not in names:
                names.append(str(name))
            statuses.append("ok" if bool(data.get("ok")) else "error")
    return {
        "source": "tool.call/tool.result",
        "call_events": call_events,
        "result_events": result_events,
        "names": names,
        "statuses": statuses,
    }


def _assistant_text_from_messages(client: lib.HttpClient, session_id: str) -> str | None:
    """HTTP /session/{id}/message 的投影 parts（两臂形状兼容）。None = 不可读。"""
    res = client.get(f"/session/{session_id}/message")
    if res.status != 200:
        return None
    body = res.body
    if isinstance(body, Mapping):
        messages = body.get("messages")
    else:
        messages = body
    if not isinstance(messages, list):
        return None
    chunks: list[str] = []
    for message in messages:
        if not isinstance(message, Mapping):
            continue
        info = message.get("info") if isinstance(message.get("info"), Mapping) else message
        if info.get("role") != "assistant":
            continue
        parts = message.get("parts") or []
        if not isinstance(parts, list):
            continue
        for part in parts:
            if not isinstance(part, Mapping) or str(part.get("type")) != "text":
                continue
            text = part.get("text")
            if not isinstance(text, str):
                inner = part.get("data") if isinstance(part.get("data"), Mapping) else {}
                text = inner.get("text") if isinstance(inner.get("text"), str) else ""
            if text:
                chunks.append(text)
    return "".join(chunks)


def _terminal(arm: str, events: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    terminals = [row for row in events if str(row.get("type") or "") == "session.terminal"]
    if not terminals:
        return {
            "reason": "none",
            "count": 0,
            "durable": False,
            "baseline_lacks_durable_terminal": arm == "baseline",
        }
    last = terminals[-1]
    data = last.get("data") if isinstance(last.get("data"), Mapping) else {}
    return {
        "reason": str(data.get("reason") or "unknown"),
        "count": len(terminals),
        "durable": True,
        "terminal_event_id": last.get("event_id"),
        "terminal_seq": last.get("seq"),
        "baseline_lacks_durable_terminal": False,
    }


def _has_assistant(events: Sequence[Mapping[str, Any]], arm: str) -> bool:
    if arm == "baseline":
        roles = _roles_from_events(events)
        for row in events:
            type_ = str(row.get("type") or "")
            if not type_.startswith("message.part.updated"):
                continue
            data = row.get("data") if isinstance(row.get("data"), Mapping) else {}
            part = data.get("part") if isinstance(data.get("part"), Mapping) else {}
            mid = part.get("messageID") or part.get("message_id")
            if roles.get(str(mid)) == "assistant" and str(part.get("type")) == "text":
                return True
        return False
    return any(str(row.get("type") or "") == "message.assistant" for row in events)


def _read_events(db_path: str, session_id: str) -> list[dict[str, Any]]:
    if not db_path or not os.path.exists(db_path):
        raise lib.ObservationUnavailable(f"db_missing path={db_path!r}")
    return lib.db_events(db_path, session_id, after_seq=-1, limit=2000)


def _wait_completion(
    client: lib.HttpClient,
    arm: str,
    session_id: str,
    db_path: str,
    wall: lib.Wall,
    timeout_s: float = PROMPT_WALL_S,
) -> dict[str, Any]:
    deadline = time.monotonic() + float(timeout_s)
    saw_busy = False
    last_state: str | None = None
    while time.monotonic() < deadline:
        wall.check()
        wall.progress(f"sem:state:{session_id[:16]}")
        res = client.get(f"/session/{session_id}/state")
        if res.status != 200:
            return {"ok": False, "reason": f"state_unreadable status={res.status}",
                    "saw_busy": saw_busy, "last_state": last_state}
        body = res.body if isinstance(res.body, Mapping) else {}
        state = body.get("state")
        last_state = str(state) if state is not None else last_state
        if state == "busy":
            saw_busy = True
        if arm == "baseline":
            if state == "terminal" and body.get("terminal_reason") == "executor_down":
                return {"ok": False, "reason": "executor_down", "saw_busy": saw_busy,
                        "last_state": last_state}
            if state in ("idle", "terminal"):
                try:
                    events = _read_events(db_path, session_id)
                except lib.ObservationUnavailable:
                    events = []
                if _has_assistant(events, arm):
                    return {"ok": True, "reason": "", "saw_busy": saw_busy,
                            "last_state": last_state, "terminal_reason": body.get("terminal_reason")}
        else:
            if state == "terminal":
                return {
                    "ok": True,
                    "reason": "",
                    "saw_busy": saw_busy,
                    "last_state": last_state,
                    "terminal_reason": body.get("terminal_reason"),
                }
        time.sleep(0.05)
    return {"ok": False, "reason": "prompt_timeout", "saw_busy": saw_busy,
            "last_state": last_state}


def _new_session_id() -> str:
    return "ses_" + os.urandom(12).hex()


def collect_prompt(
    client: lib.HttpClient,
    arm: str,
    db_path: str,
    prompt: str,
    wall: lib.Wall,
) -> dict[str, Any]:
    session_id = _new_session_id()
    created = client.post("/session", {
        "session_id": session_id,
        "agent": "eureka",
        "model": {"provider": "probe", "model_id": "probe"},
    })
    if created.status not in (200, 201):
        return {"prompt": prompt, "session_id": session_id, "status": "UNDECIDABLE",
                "reason": f"session_create_failed status={created.status} code={created.code()}",
                "assistant_text": "", "tools": [], "terminal": {}, "event_types": [], "seqs": []}

    prompted = client.post(f"/session/{session_id}/prompt", {
        "message_id": "msg_" + os.urandom(12).hex(),
        "text": prompt,
    })
    if prompted.status not in (200, 202):
        return {"prompt": prompt, "session_id": session_id, "status": "UNDECIDABLE",
                "reason": f"prompt_rejected status={prompted.status} code={prompted.code()}",
                "assistant_text": "", "tools": [], "terminal": {}, "event_types": [], "seqs": []}

    done = _wait_completion(client, arm, session_id, db_path, wall)
    try:
        events = _read_events(db_path, session_id)
    except lib.ObservationUnavailable as exc:
        return {"prompt": prompt, "session_id": session_id, "status": "UNDECIDABLE",
                "reason": f"events_unavailable: {exc}", "assistant_text": "", "tools": [],
                "terminal": {}, "event_types": [], "seqs": []}

    terminal = _terminal(arm, events)
    text_from_http = _assistant_text_from_messages(client, session_id)
    if text_from_http is None:
        assistant_text = _assistant_text(arm, events)
        text_source = "events"
    else:
        assistant_text = text_from_http
        text_source = "messages"
    record: dict[str, Any] = {
        "prompt": prompt,
        "session_id": session_id,
        "assistant_text": assistant_text,
        "text_source": text_source,
        "tools": _tool_sequence(arm, events),
        "tool_ledger": _tool_ledger(arm, events),
        "usage": _usage(arm, events),
        "terminal": terminal,
        "event_types": [str(row.get("type") or "") for row in events],
        "seqs": [int(row.get("seq", -1)) for row in events],
        "saw_busy": bool(done.get("saw_busy")),
        "last_state": done.get("last_state"),
    }
    if not done.get("ok"):
        record["status"] = "UNDECIDABLE"
        record["reason"] = str(done.get("reason") or "completion_not_observed")
        return record
    if arm != "baseline" and terminal.get("reason") != "completed":
        record["status"] = "UNDECIDABLE"
        record["reason"] = f"terminal_reason_not_completed:{terminal.get('reason')}"
        return record
    record["status"] = "COLLECTED"
    record["reason"] = ""
    return record


def _write_json(path: str, payload: Any) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, sort_keys=True)


def _dump_path(args: argparse.Namespace) -> str:
    if getattr(args, "dump_out", ""):
        return os.path.abspath(args.dump_out)
    base = os.path.dirname(os.path.abspath(args.json_out)) if args.json_out else os.getcwd()
    return os.path.join(base, DUMP_NAME)


def run(args: argparse.Namespace) -> int:
    cfg = lib.load_config(args)
    wall = lib.make_wall(args)
    client = lib.HttpClient(str(cfg.get("base_url")), wall=wall)
    profile = str(getattr(args, "profile", "") or os.environ.get("F701_SEM_PROFILE")
                  or DEFAULT_PROFILE).strip().lower()
    prompts = list(args.prompts) if args.prompts else prompts_for_profile(profile)
    db_path = str(cfg.get("db") or "")
    arm = str(args.arm)
    provider = str(getattr(args, "provider", "fake"))
    model = str(getattr(args, "provider_model", "") or "")

    records: list[dict[str, Any]] = []
    counts: dict[str, int] = {}
    try:
        for index, prompt in enumerate(prompts):
            wall.begin_step(f"sem:prompt:{index}")
            wall.progress(f"sem:prompt:{index}")
            record = collect_prompt(client, arm, db_path, prompt, wall)
            wall.end_step()
            records.append(record)
            for type_ in record.get("event_types") or []:
                counts[type_] = counts.get(type_, 0) + 1
    except (lib.WallExceeded, lib.ObservationTimeout, lib.ObservationUnavailable) as exc:
        dump = {
            "arm": arm, "provider": provider, "model": model, "profile": profile,
            "prompts": records, "counts_by_type": counts,
            "generated_at_ms": int(time.time() * 1000),
            "error": f"{type(exc).__name__}: {exc}",
        }
        path = _dump_path(args)
        _write_json(path, dump)
        result = lib.result_from_exception("SEM", arm, exc, wall)
        result.evidence = {"dump_path": path, "prompts_collected": len(records)}
        lib.emit_result(result, args.json_out)
        return 2 if result.status in ("TIMEOUT", "STALL") else 4

    dump = {
        "arm": arm,
        "provider": provider,
        "model": model,
        "profile": profile,
        "prompts": records,
        "counts_by_type": dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "generated_at_ms": int(time.time() * 1000),
    }
    path = _dump_path(args)
    _write_json(path, dump)

    undecidable = [r for r in records if r.get("status") != "COLLECTED"]
    status = "PASS" if records and not undecidable else "UNDECIDABLE"
    reason = "" if status == "PASS" else (
        "no_prompts" if not records else
        "undecidable_prompts=" + json.dumps(
            [{"index": i, "reason": r.get("reason")} for i, r in enumerate(records)
             if r.get("status") != "COLLECTED"], ensure_ascii=False)
    )
    result = lib.ProbeResult(
        metric="SEM",
        arm=arm,
        status=status,
        reason=reason,
        value={"collected": len(records) - len(undecidable), "total": len(records)},
        unit="prompt",
        samples_n=len(records),
        window_ms=None,
        judgement="met" if status == "PASS" else "undecidable",
        source_files=[db_path] if db_path else [],
        source_fingerprint=lib.fingerprint_files([db_path] if db_path else []),
        evidence={
            "dump_path": path,
            "provider": provider,
            "model": model,
            "profile": profile,
            "prompts": [
                {
                    "index": i,
                    "prompt": r.get("prompt"),
                    "is_tool_prompt": TOOL_PROMPT_MARKER in str(r.get("prompt") or ""),
                    "status": r.get("status"),
                    "reason": r.get("reason"),
                    "assistant_text": r.get("assistant_text"),
                    "assistant_text_len": len(r.get("assistant_text") or ""),
                    "tools": r.get("tools"),
                    "tool_ledger": r.get("tool_ledger"),
                    "usage": r.get("usage"),
                    "terminal": r.get("terminal"),
                    "event_types": r.get("event_types"),
                    "seqs": r.get("seqs"),
                }
                for i, r in enumerate(records)
            ],
        },
        selfcheck=[lib.selfcheck("sem_dump_written", os.path.isfile(path), path).as_dict()],
        wall=wall.as_dict(),
        unmeasured=False,
    )
    lib.emit_result(result, args.json_out)
    return 0 if status == "PASS" else 4


def build_plan(cfg: Mapping[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    profile = str(getattr(args, "profile", "") or os.environ.get("F701_SEM_PROFILE")
                  or DEFAULT_PROFILE).strip().lower()
    return {
        "metric": "SEM",
        "arm": args.arm,
        "provider": getattr(args, "provider", ""),
        "provider_model": getattr(args, "provider_model", ""),
        "profile": profile,
        "prompts": list(args.prompts) if args.prompts else prompts_for_profile(profile),
        "observation_surface": [
            "POST /session", "POST /session/{id}/prompt", "GET /session/{id}/state",
            "sqlite event 表（按 aggregate_id, seq 升序，只读）",
        ],
        "note": "[UNMEASURED] 本包未跑 live；值须由执行方在隔离实例上产出。",
    }


def selfcheck_names() -> list[tuple[str, str]]:
    return [
        ("sem_dump_written", "sem_dump.json 已落盘"),
        ("prompt_completed", "每 prompt 均观测到完成语义"),
        ("dom_na", "DOM 类自检：本探针不适用（N/A）"),
    ]


def main(argv: Sequence[str] | None = None) -> int:
    lib.configure_stdio()
    parser = lib.base_argparser("F701 SEM full semantic collector", "SEM")
    parser.add_argument("--provider", default="fake", choices=("fake", "real"))
    parser.add_argument("--provider-model", default="", help="本 case 实际模型 id（元数据）")
    parser.add_argument("--dump-out", default="", help="sem_dump.json 路径（默认 json-out 同目录）")
    parser.add_argument("--profile", default="", choices=("", *sorted(PROFILE_PROMPTS)),
                        help="prompt profile；留空则读 env F701_SEM_PROFILE，默认 extended")
    parser.add_argument("--prompts", nargs="*", default=None, help="覆盖默认 prompt 集")
    args = parser.parse_args(argv)
    if args.selfcheck:
        print(json.dumps([i.as_dict() for i in lib.dry_selfcheck(selfcheck_names())],
                         ensure_ascii=False, indent=2))
        return 0
    if args.dry_run:
        cfg = lib.load_config(args)
        print(json.dumps(lib.dry_run_payload(build_plan(cfg, args),
                                             lib.dry_selfcheck(selfcheck_names())),
                         ensure_ascii=False, indent=2))
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
