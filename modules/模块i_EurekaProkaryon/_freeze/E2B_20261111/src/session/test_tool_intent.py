"""A0 工具意图判定单测（确定性规则，对应 A1.x「纯文本 prompt 不得提供工具」缺陷）。

覆盖：
1. 纯文本（无工具意图）→ False：``OK`` / ``Say ECHO`` / ``What is 2+2?``
2. 显式工具意图 → True：英文 / 中文 / 大小写混合
3. 词边界：``toolbox`` / ``f701_echo_backup`` / ``xf701_echo`` → False
4. 工具名从 ``TOOL_SPECS`` 提取（登记表变化自动生效，不硬编码）

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s，代码级 Timer + os._exit）。
"""

from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_ARMS_DIR = os.path.join(_MODULE_DIR, "arms")
for _path in (_HERE, _AEP_DIR, _ARMS_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import builtin_tools  # noqa: E402
from builtin_tools import TOOL_SPECS  # noqa: E402
from tool_intent import has_tool_intent  # noqa: E402


# ------------------------------------------------------------ 不命中（False）
@pytest.mark.parametrize("text", [
    "OK",
    "Reply with exactly: OK",
    "Say ECHO",
    "Say the single word: ECHO",
    "What is 2+2?",
    "please echo: hello",
    "",
    "   ",
    # 词边界：子串不得误命中
    "toolbox",
    "the toolbox is open",
    "f701_echo_backup",
    "xf701_echo",
    "f701_echo2",
])
def test_no_tool_intent(text):
    assert has_tool_intent(text) is False, f"误命中工具意图: {text!r}"


# -------------------------------------------------------------- 命中（True）
@pytest.mark.parametrize("text", [
    'Use the f701_echo tool with value "ping"',
    "use the f701_echo tool",
    "call f701_echo",
    "F701_ECHO",
    "调用 f701_echo 工具",
    "调用f701_echo工具",
    "tool call",
    "Tool Calls",
    "use the tool",
    "使用工具",
    "请调用工具完成",
    "用 f701_echo 工具回显",
])
def test_tool_intent(text):
    assert has_tool_intent(text) is True, f"漏命中工具意图: {text!r}"


def test_non_string_is_false():
    assert has_tool_intent(None) is False  # type: ignore[arg-type]
    assert has_tool_intent(123) is False  # type: ignore[arg-type]


def test_tool_names_extracted_from_registry(monkeypatch):
    """工具名必须来自 TOOL_SPECS，而非硬编码。"""
    registered = [spec["function"]["name"] for spec in TOOL_SPECS]
    assert "f701_echo" in registered

    monkeypatch.setattr(builtin_tools, "TOOL_SPECS", [
        {"type": "function", "function": {"name": "z9_probe"}},
    ])
    try:
        assert has_tool_intent("call z9_probe") is True
        assert has_tool_intent("Use the z9_probe tool") is True
        # 旧名字已从登记表移除 → 不再是工具名（通用短语不覆盖它）
        assert has_tool_intent("call f701_echo") is False
    finally:
        monkeypatch.undo()
    # 复原后旧工具名重新生效
    assert has_tool_intent("call f701_echo") is True
