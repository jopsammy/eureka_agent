"""bash 递归列举软护栏：识别 + 短墙 + hint（不硬禁 bash）。

红先证：旧实现无递归列举识别、无 hint；``content["hint"]`` 断言在旧实现上必红。
"""

from __future__ import annotations

import os
import sys
import threading
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402


def _ctx():
    return {"service": object(),
            "session": SimpleNamespace(halt=threading.Event())}


@pytest.mark.parametrize("command", [
    "Get-ChildItem -Recurse",
    "dir /s",
    "dir /s /b",
    "find . -name x",
    "ls -R",
    "ls -lR",
    "gci -Recurse",
])
def test_detector_flags_recursive_listing(command):
    assert builtin_tools._bash_is_recursive_listing(command) is True, command


@pytest.mark.parametrize("command", [
    "echo hi", "git status", "python run.py", "cat file.txt",
    "ls", "dir", "grep -rn foo .",
])
def test_detector_ignores_normal_commands(command):
    assert builtin_tools._bash_is_recursive_listing(command) is False, command


@pytest.mark.skipif(os.name != "nt", reason="dir /s 为 Windows 命令")
def test_bash_recursive_command_carries_hint(tmp_path):
    (tmp_path / "sample.txt").write_text("hello\n", encoding="utf-8")
    result = builtin_tools.dispatch_tool(
        "bash", {"command": "dir /s", "cwd": str(tmp_path)}, context=_ctx())
    assert "content" in result
    assert result["content"].get("hint") == builtin_tools.BASH_RECURSIVE_HINT


def test_bash_normal_command_has_no_hint(tmp_path):
    result = builtin_tools.dispatch_tool(
        "bash", {"command": "echo hi", "cwd": str(tmp_path)}, context=_ctx())
    assert result["ok"] is True, result
    assert "hint" not in result["content"]
