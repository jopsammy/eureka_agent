"""第二批①路由强化：工具描述发现性 + 递归 bash 短墙/hint + prompt 文件发现路由 hint。

红先证：
- 递归 bash 超时分支旧实现无 hint/next_action → 本文件 timeout 断言必红；修复后转绿。
- prompt 注入在 agent=eureka 分支新增；此前无 → 断言必红。
"""

from __future__ import annotations

import os
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools as bt  # noqa: E402
import prompt_assembly as pa  # noqa: E402


def _ctx():
    return {"service": object(),
            "session": SimpleNamespace(halt=threading.Event())}


# ---------------------------------------------------- 工具描述发现性
def test_bash_description_warns_against_recursive_listing():
    d = bt._bash_tool_description().lower()
    assert "recursive" in d
    assert "glob" in d and "list" in d
    assert "dir /s" in d or "get-childitem -recurse" in d


def test_glob_list_read_descriptions_have_discovery_hint():
    specs = {s["function"]["name"]: s["function"] for s in bt._BASE_TOOL_SPECS}
    for name in ("glob", "list", "read"):
        assert "file discovery" in specs[name]["description"].lower(), name


# ---------------------------------------------------- 递归 bash 短墙/hint
def test_default_recursive_wall_is_short():
    assert bt.DEFAULT_BASH_LIST_TIMEOUT_S == 10.0


def test_kill_error_recursive_adds_hint_and_next_action():
    err = bt._bash_kill_error("bash", "bash_timeout", "x", {},
                              recursive_listing=True)
    assert err["ok"] is False and err["error_code"] == "bash_timeout"
    assert err["content"]["hint"] == bt.BASH_RECURSIVE_HINT
    assert err["content"]["next_action"] == bt.BASH_RECURSIVE_NEXT_ACTION


def test_kill_error_non_recursive_has_no_hint():
    err = bt._bash_kill_error("bash", "bash_timeout", "x", {},
                              recursive_listing=False)
    assert "hint" not in err["content"]


def test_recursive_timeout_carries_hint_and_next_action(tmp_path, monkeypatch):
    """递归标记 + 短墙：超时结果必须带 hint + next_action（旧超时分支无 → 红）。"""
    monkeypatch.setenv("EUREKA_BASH_LIST_TIMEOUT_S", "0.3")
    script = "# find helper\nimport time\ntime.sleep(5)\n"
    result = bt.dispatch_tool(
        "bash", {"script": script, "interpreter": "python", "cwd": str(tmp_path)},
        context=_ctx())
    assert result["ok"] is False, result
    assert result["error_code"] == "bash_timeout", result
    assert result["content"].get("hint") == bt.BASH_RECURSIVE_HINT, result
    assert result["content"].get("next_action") == bt.BASH_RECURSIVE_NEXT_ACTION, result


def test_normal_command_not_throttled_by_list_wall(tmp_path, monkeypatch):
    """普通（非递归）命令不受递归短墙影响：list 墙=0.3 时 1s 脚本仍正常完成。"""
    monkeypatch.setenv("EUREKA_BASH_LIST_TIMEOUT_S", "0.3")
    script = "import time\ntime.sleep(1)\n"
    result = bt.dispatch_tool(
        "bash", {"script": script, "interpreter": "python", "cwd": str(tmp_path)},
        context=_ctx())
    assert result["ok"] is True, result
    assert "hint" not in result["content"]


def test_env_override_recursive_wall(tmp_path, monkeypatch):
    """env 覆写有效：0.3 覆写默认 10 → 递归 sleep 5 在 <5s 内超时。"""
    import time
    monkeypatch.setenv("EUREKA_BASH_LIST_TIMEOUT_S", "0.3")
    script = "# find\nimport time\ntime.sleep(5)\n"
    t0 = time.monotonic()
    result = bt.dispatch_tool(
        "bash", {"script": script, "interpreter": "python", "cwd": str(tmp_path)},
        context=_ctx())
    elapsed = time.monotonic() - t0
    assert result["error_code"] == "bash_timeout", result
    assert elapsed < 5.0, elapsed


# ---------------------------------------------------- prompt 文件发现路由 hint
def _system_text(agent, monkeypatch):
    monkeypatch.setattr(pa, "_persona_parts", lambda *a, **k: ("PREFIX", ""))
    monkeypatch.setattr(pa, "_repo_root", lambda cfg: Path("."))
    monkeypatch.setattr(pa, "_workspace_root", lambda *a, **k: Path("."))
    monkeypatch.setattr(pa, "_project_doc_text", lambda *a, **k: None)
    monkeypatch.setattr(pa, "_instructions_text", lambda *a, **k: [])
    monkeypatch.setattr(pa, "_segment_text", lambda *a, **k: None)
    monkeypatch.setattr(pa._skills, "discover_skills", lambda *a, **k: [])
    monkeypatch.setattr(pa._skills, "format_available_skills", lambda *a, **k: "")
    monkeypatch.setattr(pa, "_system_hint_text", lambda *a, **k: None)
    monkeypatch.setattr(pa, "_file_display_hint_text", lambda *a, **k: None)
    sess = SimpleNamespace(agent=agent, repo_root="")
    return pa._build_system_text_uncached(sess, SimpleNamespace())


def test_file_discovery_hint_constant_short():
    assert isinstance(pa.FILE_DISCOVERY_HINT, str)
    assert 0 < len(pa.FILE_DISCOVERY_HINT) <= 200, len(pa.FILE_DISCOVERY_HINT)
    low = pa.FILE_DISCOVERY_HINT.lower()
    assert "glob" in low and "list" in low


def test_file_discovery_hint_injected_for_eureka_only(monkeypatch):
    eureka_text = _system_text("eureka", monkeypatch)
    assert eureka_text and pa.FILE_DISCOVERY_HINT in eureka_text
    for agent in ("general", "Geass", "my-agent"):
        text = _system_text(agent, monkeypatch)
        assert pa.FILE_DISCOVERY_HINT not in (text or ""), agent
