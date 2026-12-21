"""TOOL_SPECS 可发现性补口（防回归）：schema / description 必须与现实行为对齐。

背景：``_BASE_TOOL_SPECS`` 曾把 write 的参数 schema 只声明 path/content 且
``additionalProperties: false``，导致实现已支持的 ``force`` / ``encoding`` 对模型不可达；
多条 description 仍是旧文案（"UTF-8 text file"），与已修行为（EOL 保真 / 二进制拒绝 /
path_not_a_directory / 截断信号 / 置信度）不符。本文件纯只读断言 spec 文案与 schema，
不改任何行为逻辑。
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools as bt  # noqa: E402


def _specs_by_name() -> dict[str, dict]:
    mapping: dict[str, dict] = {}
    for spec in bt._BASE_TOOL_SPECS:
        fn = spec.get("function") or {}
        name = fn.get("name")
        if name:
            mapping[name] = fn
    return mapping


def _desc(name: str) -> str:
    return _specs_by_name()[name].get("description", "")


# --------------------------------------------------------------- write schema


def test_write_schema_exposes_force_and_encoding():
    fn = _specs_by_name()["write"]
    params = fn["parameters"]
    props = params["properties"]
    assert "force" in props, "write.parameters.properties 缺少 force"
    assert props["force"]["type"] == "boolean"
    assert "encoding" in props, "write.parameters.properties 缺少 encoding"
    assert props["encoding"]["type"] == "string"
    assert params["required"] == ["path", "content"]
    assert params["additionalProperties"] is False


# --------------------------------------------------------- description 关键语义


def test_write_description_covers_preserve_and_binary_refusal():
    text = _desc("write").lower()
    assert "preserve" in text
    assert ("binary_overwrite_refused" in text) or ("force" in text)


def test_edit_description_covers_eol_crlf_and_version():
    text = _desc("edit").lower()
    assert "eol" in text
    assert "crlf" in text
    assert "tool_impl_version" in text


def test_read_description_covers_confidence_utf16_and_encoding_used():
    text = _desc("read").lower()
    assert "confidence" in text
    assert "utf-16" in text
    assert "encoding_used" in text


def test_search_tools_description_covers_path_not_a_directory():
    for name in ("grep", "glob", "list"):
        assert "path_not_a_directory" in _desc(name).lower(), name


def test_grep_description_covers_include():
    assert "include" in _desc("grep").lower()


def test_grep_and_glob_default_exclude_mentions_self_iteration():
    for name in ("grep", "glob"):
        assert ".eureka-self-iteration" in _desc(name).lower(), name


def test_bash_description_covers_capture_stderr_and_failure_class():
    text = _desc("bash").lower() if "bash" in _specs_by_name() else (
        bt._bash_tool_description().lower())
    assert "capture_stderr" in text
    assert "failure_class" in text


# --------------------------------------------------- task 并行 fan-out 文案（C1）
# 批④ C1：多个「独立」子任务应放在同一条 assistant 消息里一次发出以触发真并发，
# 只有后一个依赖前一个结果时才串行。文案为英文以稳定断言。


def test_task_base_description_covers_fanout_concurrency():
    text = _desc("task").lower()
    assert "assistant message" in text, text
    assert ("concurrent" in text) or ("并发" in text), text
    assert ("depend" in text) or ("serial" in text), text


def test_task_dynamic_description_covers_fanout_concurrency():
    function = bt._task_tool_spec(["general", "GN-004", "Geass", "Homura"])["function"]
    text = function["description"].lower()
    assert "assistant message" in text, text
    assert ("concurrent" in text) or ("并发" in text), text
    assert ("depend" in text) or ("serial" in text), text


# ======================================================================
# 2026-12-12（P4 知识/行为层）：task 文案必须让模型看到「终态（含失败/超时）
# child 仍可经 task_id 续接 → 开新 run、保留前序、不被拒；已推进优先续接」。
# 红先证：改前静态/动态 task description 缺 "terminal"/"new run" → 断言失败（红）。
# ======================================================================


def _assert_task_spec_teaches_terminal_resume(text: str) -> None:
    low = text.lower()
    assert "terminal" in low, text
    assert "new run" in low, text
    assert ("resume" in low) or ("resumed" in low), text


def test_task_base_description_covers_terminal_resume():
    _assert_task_spec_teaches_terminal_resume(_desc("task"))


def test_task_dynamic_description_covers_terminal_resume():
    function = bt._task_tool_spec(["general", "GN-004", "Geass", "Homura"])["function"]
    _assert_task_spec_teaches_terminal_resume(function["description"])


# ======================================================================
# 2026-12-12（P3 工具层）：只读工具 task_status 可发现性。
# 红先证：改前 _BASE_TOOL_SPECS 无 task_status → KeyError（红）。
# ======================================================================


def test_task_status_spec_registered_and_readonly_resume():
    fn = _specs_by_name()["task_status"]
    text = fn["description"].lower()
    assert "read-only" in text, fn["description"]
    assert "resume" in text, fn["description"]
    props = fn["parameters"]["properties"]
    assert "task_id" in props, props
    assert props["task_id"]["type"] == "string"
    assert fn["parameters"]["required"] == ["task_id"]
    assert fn["parameters"]["additionalProperties"] is False
