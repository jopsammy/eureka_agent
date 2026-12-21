"""P0 bash 硬化（INJ02 W2 后叶 P0）：cwd 默认会话根 / 输出上限 / Windows 命令长度预检 /
exit_code_known / decode_enc 记账。

红先证：改前代码上本文件应红（缺字段 / cwd 未生效 / 无预检）；改后应全绿。
覆盖 §P0 范围 a–g；b 与 g 为向后兼容控制（改前已通过，非红先证，报告如实标注）。
时间墙：session/conftest.py（单用例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import os
import re
import sys
import threading
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools as bt  # noqa: E402


def _ctx() -> dict:
    return {"service": object(),
            "session": SimpleNamespace(halt=threading.Event())}


def _python_cmd(code: str) -> str:
    """跨平台 python -c 命令（code 内不得含双引号）。"""
    return f'"{sys.executable}" -c "{code}"'


def _cwd_probe() -> str:
    return "cd" if os.name == "nt" else "pwd"


# ---------------------------------------------------------------- a) cwd 默认会话根
def test_cwd_defaults_to_session_root(monkeypatch, tmp_path):
    monkeypatch.delenv("EUREKA_BASH_CWD_DEFAULT", raising=False)
    probe = tmp_path / "p0_cwd_probe"
    probe.mkdir()
    token = bt.CURRENT_REPO_ROOT.set(str(probe))
    try:
        result = bt.dispatch_tool("bash", {"command": _cwd_probe()}, context=_ctx())
    finally:
        bt.CURRENT_REPO_ROOT.reset(token)

    assert result["ok"] is True, result
    assert "p0_cwd_probe" in result["content"]["stdout"], result["content"]["stdout"]


# ------------------------------------------------ b) EUREKA_BASH_CWD_DEFAULT=process
def test_cwd_default_process_fallback_still_executes(monkeypatch, tmp_path):
    """兼容控制：=process 回退继承旧行为（不设 cwd），命令仍可执行、不崩。"""
    monkeypatch.setenv("EUREKA_BASH_CWD_DEFAULT", "process")
    probe = tmp_path / "p0_session_root_should_be_ignored"
    probe.mkdir()
    token = bt.CURRENT_REPO_ROOT.set(str(probe))
    try:
        result = bt.dispatch_tool("bash", {"command": _cwd_probe()}, context=_ctx())
    finally:
        bt.CURRENT_REPO_ROOT.reset(token)

    assert result["ok"] is True, result
    assert result["content"]["exit_code"] == 0


# ---------------------------------------------------------------- c) 输出上限截断
def test_output_truncated_with_marker_and_totals(monkeypatch):
    cap = 4096
    monkeypatch.setenv("EUREKA_BASH_MAX_OUTPUT_BYTES", str(cap))
    command = _python_cmd("import sys; sys.stdout.write('x'*10000)")

    result = bt.dispatch_tool("bash", {"command": command}, context=_ctx())

    assert result["ok"] is True, result
    content = result["content"]
    assert content["truncated"] is True, content
    assert content["stdout_bytes_total"] > cap, content
    assert content["truncated_bytes"] > 0, content
    assert re.search(r"\[truncated \d+ bytes\]", content["stdout"]), content["stdout"]
    # 前 70% + 标记 + 后 30%：总长不超过 cap + 标记长度余量
    assert len(content["stdout"]) <= cap + 200, len(content["stdout"])


def test_output_under_cap_not_truncated(monkeypatch):
    monkeypatch.setenv("EUREKA_BASH_MAX_OUTPUT_BYTES", "1048576")
    result = bt.dispatch_tool(
        "bash", {"command": _python_cmd("import sys; sys.stdout.write('ok')")},
        context=_ctx())
    assert result["ok"] is True, result
    content = result["content"]
    assert content["truncated"] is False, content
    assert content["truncated_bytes"] == 0, content
    assert "ok" in content["stdout"]


# ---------------------------------------------------------------- d) Windows 超长命令
@pytest.mark.skipif(os.name != "nt", reason="命令长度预检仅 Windows")
def test_windows_command_too_long_preflight(monkeypatch):
    monkeypatch.setenv("EUREKA_BASH_MAX_COMMAND_CHARS", "8000")
    command = "echo " + "a" * 9000

    result = bt.dispatch_tool("bash", {"command": command}, context=_ctx())

    assert result["ok"] is False, result
    assert result["error_code"] == "bash_command_too_long", result
    detail = result["content"]["detail"]
    assert "9005" in detail or "9000" in detail, detail
    assert "8000" in detail, detail


# ---------------------------------------------------------------- e) exit_code 可见性
def test_exit_code_known_true_on_success():
    result = bt.dispatch_tool("bash", {"command": "echo hi"}, context=_ctx())
    content = result["content"]
    assert content["exit_code_known"] is True, content
    assert content["exit_code"] == 0, content
    assert isinstance(content["exit_code"], int)


def test_exit_code_known_true_on_failure():
    result = bt.dispatch_tool(
        "bash", {"command": _python_cmd("import sys; sys.exit(3)")}, context=_ctx())
    content = result["content"]
    assert result["ok"] is False, result
    assert result["error_code"] == "bash_failed", result
    assert content["exit_code_known"] is True, content
    assert content["exit_code"] == 3, content


# ---------------------------------------------------------------- f) decode 记账
def test_decode_enc_present():
    result = bt.dispatch_tool("bash", {"command": "echo enc_probe"}, context=_ctx())
    content = result["content"]
    assert isinstance(content.get("decode_enc"), str), content
    assert content["decode_enc"], content


# -------------------------------------------------------- g) 向后兼容（控制项）
def test_backward_compat_echo_stdout_exit_code():
    result = bt.dispatch_tool("bash", {"command": "echo hi"}, context=_ctx())
    assert result["ok"] is True, result
    content = result["content"]
    assert "hi" in content["stdout"], content
    assert content["exit_code"] == 0, content
