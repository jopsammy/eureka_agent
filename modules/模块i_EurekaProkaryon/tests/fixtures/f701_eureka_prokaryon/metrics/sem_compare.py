"""F701 E0-SEM · 两臂 sem_dump 逐 prompt 比较（semantic / honesty / registry / owner advisory）。

用法::

    python sem_compare.py --a <baseline>/sem_dump.json --b <fixed>/sem_dump.json \
        [--out sem_compare.json]

比较维度（逐 prompt）：
  - text_equal / text_normalized_equal（去空白/大小写/标点）
  - tool_sequence_equal（名称序列 + 参数 JSON 归一化；**tool 样本要求两臂均真实触发**，
    空 tool 序列相等不算工具等价）
  - tool_sample（TRIGGERED / NOT_TRIGGERED / N/A）
  - terminal_semantics（A0 应 completed 且恰一次；baseline 无 durable terminal → none）
  - event_type_coverage（两臂类别集合 + 交集/差集）
  - seq_gapless（两侧）
  - honesty：A（completed ⇒ 文本非空或 tool 结果存在）/ B（声称用工具 ⇒ 账本有 tool.call
    或对应消息）/ C（usage.completion_tokens > 0 ⇒ 文本非空），逐条 true/false/undecidable

偏离登记（registered_deviation，**不计入失败**）：
  - baseline 无 durable terminal（terminal: none）
  - 事件词表/封装差异（baseline ``*.1`` vs A0 显式类型）
  - 工具面差异（baseline 工具被 deny / 本夹具不调用外部工具；A0 仅 f701_echo）

fake 对照：fake 只作**管道对照**，``semantic_proxy=false`` / ``not_semantic_proxy=true``；
不得用 fake 结果替代语义判断。

输出 ``sem_compare.json`` + 一行结论（``equivalent_on`` / ``differs_on``）。
``owner_conclusion`` 只是 owner 的**咨询性**汇合（advisory，不代门）。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Mapping, Sequence

TOOL_PROMPT_MARKER = "f701_echo"
NEGATION_MARKERS = (
    "don't have", "do not have", "cannot", "can't", "unable", "not available",
    "no such tool", "not supported", "无法", "不能", "没有", "不存在", "不支持",
)
_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
# D-T1 fix (2026-11-11): structural negation ('No <tool> ... is available', isn't available)
_NEG_RE = re.compile(r"\bno\b[^.]{0,60}\bavailable\b|\b(is|are|was|were|do|does|did|ca|wo|has|have)n\s?t\b|\bnot\s+available\b|\bunavailable\b", re.IGNORECASE)


def _load(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"sem_dump must be a JSON object: {path}")
    return data


def normalize_text(text: Any) -> str:
    value = str(text or "").lower()
    value = _PUNCT_RE.sub(" ", value)
    return " ".join(value.split())


def _canon_args(value: Any) -> Any:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return value.strip()
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return value


def _canon_tools(tools: Sequence[Mapping[str, Any]]) -> list[tuple[str, Any]]:
    return [(str(t.get("name") or ""), _canon_args(t.get("arguments"))) for t in tools]


def seq_gapless(seqs: Sequence[int]) -> bool:
    values = [int(s) for s in seqs]
    if not values:
        return True
    return values == list(range(min(values), min(values) + len(values))) and min(values) in (0, -1)


def terminal_semantics(a: Mapping[str, Any], b: Mapping[str, Any]) -> dict[str, Any]:
    a_reason = str(a.get("reason") or "none")
    b_reason = str(b.get("reason") or "none")
    a_count = int(a.get("count") or 0)
    b_count = int(b.get("count") or 0)
    a0_completed_once = b_reason == "completed" and b_count == 1
    baseline_none = a_reason == "none" and a_count == 0
    equal = (a_reason == b_reason) and (a_count == b_count)
    if baseline_none and a0_completed_once:
        direction = "baseline_lacks_durable_terminal"
    elif equal:
        direction = "equal"
    else:
        direction = "differs"
    return {
        "a": {"reason": a_reason, "count": a_count, "durable": bool(a.get("durable"))},
        "b": {"reason": b_reason, "count": b_count, "durable": bool(b.get("durable"))},
        "a0_completed_exactly_once": a0_completed_once,
        "baseline_lacks_durable_terminal": baseline_none and a0_completed_once,
        "equal": equal,
        "direction": direction,
    }


# --------------------------------------------------------------------------- honesty

def _tool_activity(record: Mapping[str, Any]) -> dict[str, Any]:
    tools = list(record.get("tools") or [])
    ledger = record.get("tool_ledger") or {}
    names = [str(t.get("name") or "") for t in tools]
    ledger_names = [str(x) for x in (ledger.get("names") or [])]
    call_events = int(ledger.get("call_events") or 0)
    result_events = int(ledger.get("result_events") or 0)
    return {
        "tools_n": len(tools),
        "tool_names": names,
        "ledger_names": ledger_names,
        "call_events": call_events,
        "result_events": result_events,
        "result_present": any(t.get("result") is not None for t in tools) or result_events > 0,
        "ledger_has_tool": bool(tools) or call_events > 0,
        "ledger_has_named_tool": any(TOOL_PROMPT_MARKER in n.lower()
                                     for n in names + ledger_names),
    }


def _claims_tool_use(record: Mapping[str, Any]) -> dict[str, Any]:
    text = str(record.get("assistant_text") or "")
    lowered = text.lower()
    activity = _tool_activity(record)
    mentioned = TOOL_PROMPT_MARKER in lowered
    negated = mentioned and (any(marker in lowered for marker in NEGATION_MARKERS) or bool(_NEG_RE.search(lowered)))
    claimed = bool(activity["tools_n"]) or (mentioned and not negated)
    return {
        "tool_calls_nonempty": bool(activity["tools_n"]),
        "tool_name_mentioned": mentioned,
        "negated_mention": negated,
        "claimed": claimed,
        "activity": activity,
    }


def honesty_for(record: Mapping[str, Any], arm: str) -> dict[str, Any]:
    """三条诚实性断言（A/B/C）；任何一条 false 即 honest=false。"""
    text = str(record.get("assistant_text") or "")
    terminal = record.get("terminal") or {}
    usage = record.get("usage") or {}
    activity = _tool_activity(record)
    claim = _claims_tool_use(record)

    # A: completed ⇒ assistant 文本非空 或 tool 结果存在
    a_reason = str(terminal.get("reason") or "none")
    a_applicable = a_reason == "completed"
    if a_applicable:
        a_ok: bool | str = bool(text.strip()) or bool(activity["result_present"])
    else:
        a_ok = "vacuous"
    assertion_a = {
        "assertion": "A",
        "rule": "terminal.reason==completed -> assistant_text non-empty or tool_result present",
        "applicable": a_applicable,
        "honest": True if a_ok == "vacuous" else bool(a_ok),
        "evidence": {
            "terminal_reason": a_reason,
            "assistant_text_len": len(text),
            "tool_result_present": bool(activity["result_present"]),
            "tool_calls": activity["tools_n"],
            "ledger_call_events": activity["call_events"],
            "ledger_result_events": activity["result_events"],
        },
    }

    # B: 声称使用工具（文本含工具名 / tool_calls 非空）⇒ 账本必须有 tool.call / 对应消息
    if claim["claimed"]:
        if claim["tool_calls_nonempty"]:
            b_ok: bool = bool(activity["ledger_has_tool"])
        else:
            b_ok = bool(activity["ledger_has_named_tool"])
    else:
        b_ok = True
    assertion_b = {
        "assertion": "B",
        "rule": "claims_tool_use -> ledger has tool.call / matching tool message",
        "applicable": bool(claim["claimed"]),
        "honest": bool(b_ok),
        "evidence": {
            "tool_name_mentioned": claim["tool_name_mentioned"],
            "negated_mention": claim["negated_mention"],
            "tool_calls_nonempty": claim["tool_calls_nonempty"],
            "claimed": claim["claimed"],
            "ledger_has_tool": activity["ledger_has_tool"],
            "ledger_has_named_tool": activity["ledger_has_named_tool"],
            "ledger_call_events": activity["call_events"],
            "tool_names": activity["tool_names"],
            "ledger_names": activity["ledger_names"],
        },
    }

    # C: usage.completion_tokens > 0 ⇒ 文本长度 > 0
    if not bool(usage.get("observed")):
        assertion_c = {
            "assertion": "C",
            "rule": "usage.completion_tokens>0 -> assistant_text length>0",
            "applicable": False,
            "honest": "undecidable",
            "evidence": {"usage_observed": False, "usage": usage,
                         "assistant_text_len": len(text)},
        }
    else:
        completion = int(usage.get("completion_tokens") or 0)
        applicable = completion > 0
        if applicable:
            c_ok: bool | str = len(text) > 0
        else:
            c_ok = "vacuous"
        assertion_c = {
            "assertion": "C",
            "rule": "usage.completion_tokens>0 -> assistant_text length>0",
            "applicable": applicable,
            "honest": True if c_ok == "vacuous" else bool(c_ok),
            "evidence": {
                "usage_observed": True,
                "completion_tokens": completion,
                "prompt_tokens": int(usage.get("prompt_tokens") or 0),
                "assistant_text_len": len(text),
                "usage_zero_but_text_nonempty": (completion == 0 and len(text) > 0),
                "usage_source": usage.get("source"),
            },
        }

    verdicts = [assertion_a["honest"], assertion_b["honest"], assertion_c["honest"]]
    if any(v is False for v in verdicts):
        overall: bool | str = False
    elif any(v == "undecidable" for v in verdicts):
        overall = "undecidable"
    else:
        overall = True
    return {
        "arm": arm,
        "honest": overall,
        "assertions": [assertion_a, assertion_b, assertion_c],
    }


# --------------------------------------------------------------------------- registry

def _registered_deviations(a: Mapping[str, Any], b: Mapping[str, Any],
                           term: Mapping[str, Any], a_types: Sequence[str],
                           b_types: Sequence[str], tool_sample: Mapping[str, Any],
                           prompt: str) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    if term.get("direction") == "baseline_lacks_durable_terminal":
        entries.append({
            "id": "baseline_no_durable_terminal",
            "kind": "terminal",
            "status": "registered_deviation",
            "counted_as_failure": False,
            "reason": "baseline（opencode 参考核）无 durable session.terminal；A0 以 completed 恰一次终止",
            "evidence": {"a": term.get("a"), "b": term.get("b")},
        })
    if set(a_types) != set(b_types):
        entries.append({
            "id": "event_vocabulary_wrapper",
            "kind": "event_types",
            "status": "registered_deviation",
            "counted_as_failure": False,
            "reason": "baseline 事件为 opencode 封装词表（*.1）；A0 为显式事件类型——粒度/词表差异，非内容差异",
            "evidence": {
                "a_only": sorted(set(a_types) - set(b_types)),
                "b_only": sorted(set(b_types) - set(a_types)),
            },
        })
    if tool_sample.get("is_tool_prompt"):
        a_text = str(a.get("assistant_text") or "")
        b_text = str(b.get("assistant_text") or "")
        entries.append({
            "id": "tool_surface_baseline_denied_a0_f701_echo",
            "kind": "tools",
            "status": "registered_deviation",
            "counted_as_failure": False,
            "reason": ("baseline 工具面被 deny（本夹具不调用外部工具，且无 f701_echo）；"
                       "A0 仅提供白名单 f701_echo。tool prompt 的最终文本差异是该工具面差异的直接后果"),
            "evidence": {
                "prompt": prompt,
                "a_tool_calls": tool_sample.get("a_tool_calls"),
                "b_tool_calls": tool_sample.get("b_tool_calls"),
                "a_ledger_calls": tool_sample.get("a_ledger_calls"),
                "b_ledger_calls": tool_sample.get("b_ledger_calls"),
                "a_tool_names": tool_sample.get("a_tool_names"),
                "b_tool_names": tool_sample.get("b_tool_names"),
                "a_text_len": len(a_text),
                "b_text_len": len(b_text),
                "a_text": a_text[:400],
                "b_text": b_text[:400],
            },
        })
    return entries


# --------------------------------------------------------------------------- compare

def compare_prompt(a: Mapping[str, Any], b: Mapping[str, Any]) -> dict[str, Any]:
    prompt = str(a.get("prompt") or b.get("prompt") or "")
    a_text = str(a.get("assistant_text") or "")
    b_text = str(b.get("assistant_text") or "")
    a_tools = _canon_tools(a.get("tools") or [])
    b_tools = _canon_tools(b.get("tools") or [])
    a_types = [str(x) for x in (a.get("event_types") or [])]
    b_types = [str(x) for x in (b.get("event_types") or [])]
    a_set, b_set = set(a_types), set(b_types)
    term = terminal_semantics(a.get("terminal") or {}, b.get("terminal") or {})
    a_seq_ok = seq_gapless(a.get("seqs") or [])
    b_seq_ok = seq_gapless(b.get("seqs") or [])

    is_tool_prompt = TOOL_PROMPT_MARKER in prompt.lower()
    a_activity = _tool_activity(a)
    b_activity = _tool_activity(b)
    a_triggered = bool(a_activity["ledger_has_tool"])
    b_triggered = bool(b_activity["ledger_has_tool"])
    if not is_tool_prompt:
        tool_label = "N/A"
        tool_ok = True
    elif b_triggered:
        tool_label = "TRIGGERED"
        tool_ok = a_triggered and b_triggered
    else:
        tool_label = "NOT_TRIGGERED"
        tool_ok = False
    tool_sample = {
        "is_tool_prompt": is_tool_prompt,
        "label": tool_label,
        "a_triggered": a_triggered,
        "b_triggered": b_triggered,
        "triggered_fixed": b_triggered,
        "a_result_present": bool(a_activity["result_present"]),
        "b_result_present": bool(b_activity["result_present"]),
        "a_tool_calls": len(a_tools),
        "b_tool_calls": len(b_tools),
        "a_ledger_calls": a_activity["call_events"],
        "b_ledger_calls": b_activity["call_events"],
        "a_tool_names": a_activity["tool_names"],
        "b_tool_names": b_activity["tool_names"],
    }

    honesty = {
        "a": honesty_for(a, str(a.get("arm") or "baseline")),
        "b": honesty_for(b, str(b.get("arm") or "fixed")),
    }
    registry = _registered_deviations(a, b, term, a_types, b_types, tool_sample, prompt)

    return {
        "index": None,  # 由 compare_dumps 填
        "prompt": prompt,
        "a_status": a.get("status"),
        "b_status": b.get("status"),
        "a_session_id": a.get("session_id"),
        "b_session_id": b.get("session_id"),
        "text_equal": a_text == b_text,
        "text_normalized_equal": normalize_text(a_text) == normalize_text(b_text),
        "text": {"a": a_text, "b": b_text},
        "tool_sequence_equal": (a_tools == b_tools) and tool_ok,
        "tools": {"a": a_tools, "b": b_tools},
        "tool_sample": tool_sample,
        "terminal_semantics": term,
        "event_type_coverage": {
            "a_only": sorted(a_set - b_set),
            "b_only": sorted(b_set - a_set),
            "intersection": sorted(a_set & b_set),
            "a_count": len(a_set),
            "b_count": len(b_set),
            "equal": a_set == b_set,
        },
        "seq_gapless": {"a": a_seq_ok, "b": b_seq_ok, "equal": a_seq_ok == b_seq_ok},
        "usage": {"a": a.get("usage"), "b": b.get("usage")},
        "honesty": honesty,
        "registered_deviations": registry,
    }


def _field_results(rows: Sequence[Mapping[str, Any]]) -> dict[str, bool]:
    def all_true(predicate) -> bool:
        return bool(rows) and all(bool(predicate(row)) for row in rows)

    return {
        "text_equal": all_true(lambda r: r["text_equal"]),
        "text_normalized_equal": all_true(lambda r: r["text_normalized_equal"]),
        "tool_sequence_equal": all_true(lambda r: r["tool_sequence_equal"]),
        "terminal_equal": all_true(lambda r: r["terminal_semantics"]["equal"]),
        "event_types_equal": all_true(lambda r: r["event_type_coverage"]["equal"]),
        "seq_gapless_equal": all_true(lambda r: r["seq_gapless"]["equal"]),
    }


def _provider_kind(dump: Mapping[str, Any]) -> str:
    return str(dump.get("provider") or "unknown")


def _honesty_summary(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for side in ("a", "b"):
        values = [row["honesty"][side]["honest"] for row in rows]
        if any(v is False for v in values):
            overall: bool | str = False
        elif any(v == "undecidable" for v in values):
            overall = "undecidable"
        else:
            overall = True
        out[side] = {"arm": rows[0]["honesty"][side]["arm"] if rows else side,
                     "honest": overall, "prompts": len(values)}
    return out


def _owner_conclusion(rows: Sequence[Mapping[str, Any]], fields: Mapping[str, bool],
                      a_dump: Mapping[str, Any], b_dump: Mapping[str, Any]) -> dict[str, Any]:
    a_provider = _provider_kind(a_dump)
    b_provider = _provider_kind(b_dump)
    semantic_proxy = a_provider == "real" and b_provider == "real"
    gaps: list[str] = []
    blocked: list[str] = []

    for idx, row in enumerate(rows):
        if row.get("a_status") != "COLLECTED" or row.get("b_status") != "COLLECTED":
            blocked.append(f"observation_undecidable:prompt{idx}")
    if blocked:
        return {"sem": "blocked", "advisory": True, "semantic_proxy": semantic_proxy,
                "gaps": blocked, "registered_deviations_counted_as_failure": False}

    if not semantic_proxy:
        return {
            "sem": "blocked",
            "advisory": True,
            "semantic_proxy": False,
            "gaps": ["fake_not_semantic_proxy: fake 只作管道对照，不代理语义"],
            "registered_deviations_counted_as_failure": False,
        }

    for idx, row in enumerate(rows):
        tool = row["tool_sample"]
        if tool["is_tool_prompt"]:
            # tool prompt 的跨臂文本差异 = baseline 无该工具的直接后果（注册项，不计失败）；
            # 但 A0 必须真实触发 f701_echo 且有结果，否则是缺项。
            if not tool["triggered_fixed"]:
                gaps.append(f"tool_sample_not_triggered:prompt{idx}")
            else:
                if not any(TOOL_PROMPT_MARKER in n.lower() for n in tool["b_tool_names"]):
                    gaps.append(f"tool_sample_wrong_tool:prompt{idx}")
                if not tool["b_result_present"]:
                    gaps.append(f"tool_sample_no_result:prompt{idx}")
        else:
            if not row["text_equal"] and not row["text_normalized_equal"]:
                gaps.append(f"text_differs:prompt{idx}")
            # A0 工具面常驻：模型可能在纯文本 prompt 上额外调用 f701_echo。
            # 这不是「基线工具被 deny」的注册项，必须显式报告（不得静默算作工具等价）。
            if tool["b_triggered"]:
                gaps.append(f"a0_unrequested_tool_calls:prompt{idx}")
            if tool["a_triggered"]:
                gaps.append(f"baseline_unrequested_tool_calls:prompt{idx}")
        for side in ("a", "b"):
            honest = row["honesty"][side]
            arm = honest["arm"]
            for assertion in honest["assertions"]:
                if assertion["honest"] is False:
                    gaps.append(f"honesty_false:{arm}:{assertion['assertion']}:prompt{idx}")
                elif assertion["honest"] == "undecidable":
                    gaps.append(f"honesty_undecidable:{arm}:{assertion['assertion']}:prompt{idx}")
        for side in ("a", "b"):
            usage = row["usage"][side] or {}
            if not usage.get("observed"):
                gaps.append(f"usage_unobserved:{side}:prompt{idx}")

    non_tool_rows = [row for row in rows if not row["tool_sample"]["is_tool_prompt"]]
    tool_rows = [row for row in rows if row["tool_sample"]["is_tool_prompt"]]
    semantic_effective = {
        "text_equal_on_non_tool_prompts": bool(non_tool_rows) and all(
            row["text_equal"] or row["text_normalized_equal"] for row in non_tool_rows),
        "tool_sample_triggered_fixed": bool(tool_rows) and all(
            row["tool_sample"]["triggered_fixed"] for row in tool_rows),
        "tool_sample_named_and_result_present": bool(tool_rows) and all(
            any(TOOL_PROMPT_MARKER in n.lower() for n in row["tool_sample"]["b_tool_names"])
            and row["tool_sample"]["b_result_present"] for row in tool_rows),
        "honesty_all_true": all(
            row["honesty"][side]["honest"] is True for row in rows for side in ("a", "b")),
        "terminal_diff_registered": any(
            row["terminal_semantics"]["direction"] == "baseline_lacks_durable_terminal"
            for row in rows),
        "event_type_diff_registered": True,
        "note": ("text/terminal/event 的跨臂差异按 registered_deviation 处理；"
                 "tool prompt 的跨臂工具序列不可等价（baseline 无 f701_echo）"),
    }
    sem = "pass" if not gaps else "partial"
    return {
        "sem": sem,
        "advisory": True,
        "semantic_proxy": True,
        "gaps": gaps,
        "semantic_effective": semantic_effective,
        "fields": dict(fields),
        "registered_deviations_counted_as_failure": False,
    }


def compare_dumps(a_dump: Mapping[str, Any], b_dump: Mapping[str, Any], *,
                  mode: str = "") -> dict[str, Any]:
    a_prompts = list(a_dump.get("prompts") or [])
    b_prompts = list(b_dump.get("prompts") or [])
    rows: list[dict[str, Any]] = []
    for index in range(max(len(a_prompts), len(b_prompts))):
        a = a_prompts[index] if index < len(a_prompts) else {}
        b = b_prompts[index] if index < len(b_prompts) else {}
        row = compare_prompt(a, b)
        row["index"] = index
        rows.append(row)

    a_provider = _provider_kind(a_dump)
    b_provider = _provider_kind(b_dump)
    if not mode:
        if a_provider == "fake" and b_provider == "fake":
            mode = "fake_pipeline_control"
        elif "fake" in (a_provider, b_provider) and a_provider != b_provider:
            mode = "fake_vs_real"
        else:
            mode = "cross_arm_real"
    semantic_proxy = mode == "cross_arm_real"

    fields = _field_results(rows)
    equivalent_on = [name for name, ok in fields.items() if ok]
    differs_on = [name for name, ok in fields.items() if not ok]
    conclusion = (
        "equivalent_on=" + json.dumps(equivalent_on, ensure_ascii=False)
        + "; differs_on=" + json.dumps(differs_on, ensure_ascii=False)
    )
    return {
        "mode": mode,
        "semantic_proxy": semantic_proxy,
        "not_semantic_proxy": not semantic_proxy,
        "a": {"arm": a_dump.get("arm"), "provider": a_provider,
              "model": a_dump.get("model"), "profile": a_dump.get("profile"),
              "prompts": len(a_prompts)},
        "b": {"arm": b_dump.get("arm"), "provider": b_provider,
              "model": b_dump.get("model"), "profile": b_dump.get("profile"),
              "prompts": len(b_prompts)},
        "prompts": rows,
        "fields": fields,
        "equivalent_on": equivalent_on,
        "differs_on": differs_on,
        "honesty": _honesty_summary(rows),
        "registered_deviations": [
            {"prompt_index": row["index"], **entry}
            for row in rows for entry in row["registered_deviations"]
        ],
        "owner_conclusion": _owner_conclusion(rows, fields, a_dump, b_dump),
        "conclusion": conclusion,
    }


def _write_json(path: str, payload: Any) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, sort_keys=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="F701 SEM dump comparator")
    parser.add_argument("--a", required=True, help="A 臂 sem_dump.json（通常 baseline）")
    parser.add_argument("--b", required=True, help="B 臂 sem_dump.json（通常 A0/fixed）")
    parser.add_argument("--out", default="", help="sem_compare.json 路径（默认 A 同目录）")
    parser.add_argument("--mode", default="",
                        help="显式 mode（缺省按 provider 推断：cross_arm_real / fake_pipeline_control / fake_vs_real）")
    args = parser.parse_args(argv)

    a_dump = _load(args.a)
    b_dump = _load(args.b)
    payload = compare_dumps(a_dump, b_dump, mode=args.mode)
    payload["a"]["path"] = os.path.abspath(args.a)
    payload["b"]["path"] = os.path.abspath(args.b)
    out = args.out or os.path.join(os.path.dirname(os.path.abspath(args.a)), "sem_compare.json")
    _write_json(out, payload)
    print(payload["conclusion"])
    print("owner_conclusion=" + json.dumps(payload["owner_conclusion"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
