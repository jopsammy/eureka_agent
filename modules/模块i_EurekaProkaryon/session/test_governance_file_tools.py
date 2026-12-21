"""治理文件工具（read / write）权限矩阵与原子写回归（永久资产）。

对应变更档：`.trae/documents/20261117_模块i_EurekaProkaryon_治理文件工具.md`。
红先证：改前 `read`/`write` 未登记，Geass 写 public 返回 ``tool_not_allowed``
（证据 `test_reports/f45_file_tools/evidence/red_pre_fix/**`）。

全部用例把 ``builtin_tools.REPO_ROOT`` 注入临时根，**不触碰真实 public/**。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402
import tool_intent  # noqa: E402


def _ctx(agent):
    return {"session": SimpleNamespace(agent=agent)}


@pytest.fixture()
def root(tmp_path, monkeypatch):
    (tmp_path / "public").mkdir()
    (tmp_path / ".anchors").mkdir()
    (tmp_path / ".eureka" / ".anchors").mkdir(parents=True)
    (tmp_path / ".eureka" / "documents").mkdir(parents=True)
    (tmp_path / ".eureka" / "specs" / "demo").mkdir(parents=True)
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "code.txt").write_text("hello-src", encoding="utf-8")
    (tmp_path / "public" / "target.json").write_text('{"a":1}', encoding="utf-8")
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))
    return tmp_path


def _dot(name, args, agent):
    return builtin_tools.dispatch_tool(name, args, context=_ctx(agent))


def test_tools_registered():
    names = [s["function"]["name"] for s in builtin_tools.TOOL_SPECS]
    for tool in ("read", "write", "edit", "patch", "question"):
        assert tool in names
        assert tool in builtin_tools.ALLOWED_TOOL_NAMES


def test_f701_echo_absent_from_production_surface(monkeypatch):
    """G-TOOL-1 / D5：f701_echo 不在生产 ALLOWED / TOOL_SPECS，也不可 dispatch。"""
    monkeypatch.delenv("EUREKA_TEST_TOOL_F701", raising=False)
    names = [s["function"]["name"] for s in builtin_tools.TOOL_SPECS]
    assert "f701_echo" not in names
    assert "f701_echo" not in builtin_tools.ALLOWED_TOOL_NAMES
    res = builtin_tools.dispatch_tool("f701_echo", {"text": "x"}, context=None)
    assert res["ok"] is False and res["error_code"] == "tool_not_allowed"


def test_geass_full_write_and_read(root):
    """G-TOOL-1 / D4：Geass 全仓可写可读（public/ 之外也允许）。"""
    assert _dot("write", {"path": ".anchors/x.json", "content": "{}"}, "Geass")["ok"] is True
    assert _dot("write", {"path": "src/x.txt", "content": "x"}, "Geass")["ok"] is True
    assert _dot("read", {"path": "src/code.txt"}, "Geass")["ok"] is True
    assert _dot("write", {"path": "public/new.json", "content": '{"k":"v"}'}, "Geass")["ok"] is True
    assert _dot("read", {"path": "public/target.json"}, "Geass")["ok"] is True


def test_homura_write_anywhere_but_public(root):
    assert _dot("write", {"path": ".anchors/state.json", "content": "{}"}, "Homura")["ok"] is True
    assert _dot("write", {"path": ".eureka/.anchors/s.json", "content": "{}"}, "Homura")["ok"] is True
    assert _dot("write", {"path": "src/h.txt", "content": "h"}, "Homura")["ok"] is True
    assert _dot("read", {"path": ".anchors/state.json"}, "Homura")["ok"] is True
    assert _dot("read", {"path": "public/target.json"}, "Homura")["ok"] is True
    assert _dot("write", {"path": "public/x.json", "content": "{}"}, "Homura")["error_code"] == "path_not_allowed"


@pytest.mark.parametrize("agent", ["eureka", "general"])
def test_eureka_can_write_workspace_paths(root, agent):
    """G-TOOL-1：eureka 可写 .eureka/documents、.eureka/specs、current-note.md、根 AGENTS.md。"""
    assert _dot("write", {"path": ".eureka/documents/d.md", "content": "x"}, agent)["ok"] is True
    assert _dot("write", {"path": ".eureka/specs/demo/spec.md", "content": "x"}, agent)["ok"] is True
    assert _dot("write", {"path": "current-note.md", "content": "x"}, agent)["ok"] is True
    assert _dot("write", {"path": "AGENTS.md", "content": "x"}, agent)["ok"] is True


@pytest.mark.parametrize("agent", ["GN-004", "eureka", "general"])
def test_read_only_agents(root, agent):
    assert _dot("read", {"path": "src/code.txt"}, agent)["ok"] is True
    w = _dot("write", {"path": "public/x.json", "content": "{}"}, agent)
    # Blocked is what matters; code varies by agent capability (tool_* vs path_*).
    assert w["ok"] is False and w["error_code"] in ("tool_not_allowed", "path_not_allowed")


@pytest.mark.parametrize("agent", ["eureka", "general", "GN-004", "Homura"])
def test_public_write_rejected_guides_to_geass(root, agent):
    """F702 B2（人类 2026-11-26 裁决）：**所有非 Geass** 直写 public/ → 工具写入无效 + 拒绝 + 可行动反馈「经 Geass(s0601)」。
    设计意图是「指明正路」而非彻底封死所有路（不靠 OS 硬只读）。"""
    w = _dot("write", {"path": "public/x.json", "content": "{}"}, agent)
    assert w["ok"] is False and w["error_code"] == "path_not_allowed"
    detail = (w.get("content") or {}).get("detail", "")
    assert "Geass" in detail and "s0601" in detail
    # 写入实际无效：新文件未产生
    assert not (root / "public" / "x.json").exists()


@pytest.mark.parametrize("bad_ctx", [
    None,
    {},
    {"session": None},
    {"session": SimpleNamespace(agent="")},
    {"session": SimpleNamespace(agent=None)},
])
def test_missing_agent_denied(bad_ctx):
    w = builtin_tools.dispatch_tool("write", {"path": "public/x", "content": "x"}, context=bad_ctx)
    r = builtin_tools.dispatch_tool("read", {"path": "public/target.json"}, context=bad_ctx)
    assert w["ok"] is False and w["error_code"] == "tool_not_allowed"
    assert r["ok"] is False and r["error_code"] == "tool_not_allowed"


def test_traversal_and_absolute_escape_denied(root):
    assert _dot("write", {"path": "../escape.txt", "content": "x"}, "Geass")["error_code"] == "path_not_allowed"
    assert _dot("read", {"path": "..\\..\\windows\\win.ini"}, "eureka")["error_code"] == "path_not_allowed"
    assert _dot("read", {"path": "C:\\Windows\\win.ini"}, "eureka")["error_code"] == "path_not_allowed"
    outside = str(root.parent / "outside.txt")
    assert _dot("write", {"path": outside, "content": "x"}, "Geass")["error_code"] == "path_not_allowed"


def test_write_size_cap(root):
    big = "a" * (builtin_tools.MAX_WRITE_BYTES + 1)
    assert _dot("write", {"path": "public/big.txt", "content": big}, "Geass")["error_code"] == "file_too_large"


def test_write_directory_and_missing_parent(root):
    assert _dot("write", {"path": "public", "content": "x"}, "Geass")["error_code"] == "path_not_allowed"
    assert _dot("write", {"path": "public/nope/x.txt", "content": "x"}, "Geass")["error_code"] == "path_not_allowed"


def test_read_missing_and_directory(root):
    assert _dot("read", {"path": "public/missing.json"}, "Geass")["error_code"] == "file_not_found"
    assert _dot("read", {"path": "public"}, "Geass")["error_code"] == "path_not_allowed"


def test_atomic_write_failure_preserves_original(root, monkeypatch):
    keep = root / "public" / "keep.json"
    keep.write_text("ORIGINAL", encoding="utf-8")

    def boom(*_a, **_k):
        raise OSError("injected")

    monkeypatch.setattr(builtin_tools, "_os_replace", boom)
    w = _dot("write", {"path": "public/keep.json", "content": "NEW"}, "Geass")
    assert w["ok"] is False and w["error_code"] == "write_failed"
    assert keep.read_text(encoding="utf-8") == "ORIGINAL"
    assert not [p for p in (root / "public").iterdir() if p.name.startswith(".eureka_write_")]


def test_tool_intent_auto_extracts_new_tools():
    assert tool_intent.has_tool_intent("请用 Write 工具写入目标文件") is True
    assert tool_intent.has_tool_intent("use the read tool to inspect the file") is True
    assert tool_intent.has_tool_intent("今天天气不错") is False


# --------------------------------------------------------------- edit（G-TOOL-1）
def test_edit_single_and_replace_all(root):
    target = root / "src" / "edit.txt"
    target.write_text("one two two\n", encoding="utf-8")
    res = _dot("edit", {"path": "src/edit.txt", "oldString": "one", "newString": "ONE"}, "eureka")
    assert res["ok"] is True and res["content"]["replacements"] == 1
    assert target.read_text(encoding="utf-8") == "ONE two two\n"

    res = _dot("edit", {"path": "src/edit.txt", "oldString": "two", "newString": "2",
                        "replaceAll": True}, "eureka")
    assert res["ok"] is True and res["content"]["replacements"] == 2
    assert target.read_text(encoding="utf-8") == "ONE 2 2\n"


def test_edit_no_match_and_multiple_matches(root):
    target = root / "src" / "edit.txt"
    target.write_text("a a\n", encoding="utf-8")
    assert _dot("edit", {"path": "src/edit.txt", "oldString": "zz", "newString": "x"},
                "eureka")["error_code"] == "edit_no_match"
    assert _dot("edit", {"path": "src/edit.txt", "oldString": "a", "newString": "x"},
                "eureka")["error_code"] == "edit_multiple_matches"
    assert target.read_text(encoding="utf-8") == "a a\n"


def test_edit_public_denied_for_non_geass(root):
    target = root / "public" / "e.json"
    target.write_text("old", encoding="utf-8")
    res = _dot("edit", {"path": "public/e.json", "oldString": "old", "newString": "new"}, "eureka")
    assert res["ok"] is False and res["error_code"] == "path_not_allowed"
    detail = (res.get("content") or {}).get("detail", "")
    assert "Geass" in detail and "s0601" in detail
    assert target.read_text(encoding="utf-8") == "old"


def test_edit_atomic_failure_preserves_original(root, monkeypatch):
    target = root / "src" / "keep.txt"
    target.write_text("ORIGINAL", encoding="utf-8")

    def boom(*_a, **_k):
        raise OSError("injected")

    monkeypatch.setattr(builtin_tools, "_os_replace", boom)
    res = _dot("edit", {"path": "src/keep.txt", "oldString": "ORIGINAL", "newString": "NEW"},
               "eureka")
    assert res["ok"] is False and res["error_code"] == "write_failed"
    assert target.read_text(encoding="utf-8") == "ORIGINAL"
    assert not [p for p in (root / "src").iterdir() if p.name.startswith(".eureka_write_")]


# -------------------------------------------------------------- patch（G-TOOL-1）
def test_patch_applies_unified_diff(root):
    target = root / "src" / "p.txt"
    target.write_text("a\nb\nc\n", encoding="utf-8")
    diff = ("--- a/src/p.txt\n+++ b/src/p.txt\n@@ -1,3 +1,3 @@\n a\n-b\n+B\n c\n")
    res = _dot("patch", {"path": "src/p.txt", "patch": diff}, "eureka")
    assert res["ok"] is True and res["content"]["hunks"] == 1
    assert target.read_text(encoding="utf-8") == "a\nB\nc\n"


def test_patch_parse_and_apply_failures(root):
    target = root / "src" / "p.txt"
    target.write_text("a\n", encoding="utf-8")
    assert _dot("patch", {"path": "src/p.txt", "patch": "not a diff"},
                "eureka")["error_code"] == "patch_parse_error"
    bad = "--- a/src/p.txt\n+++ b/src/p.txt\n@@ -1 +1 @@\n-zzz\n+y\n"
    assert _dot("patch", {"path": "src/p.txt", "patch": bad},
                "eureka")["error_code"] == "patch_apply_failed"
    assert target.read_text(encoding="utf-8") == "a\n"


def test_patch_public_denied_for_non_geass(root):
    target = root / "public" / "p.json"
    target.write_text("{}\n", encoding="utf-8")
    diff = ('--- a/public/p.json\n+++ b/public/p.json\n@@ -1 +1 @@\n-{}\n+{"a":1}\n')
    res = _dot("patch", {"patch": diff}, "eureka")
    assert res["ok"] is False and res["error_code"] == "path_not_allowed"
    detail = (res.get("content") or {}).get("detail", "")
    assert "Geass" in detail and "s0601" in detail
    assert target.read_text(encoding="utf-8") == "{}\n"


# ------------------------------------------------------------- question（W2 hook / W3 运行时）
def test_question_requires_execution_context(root):
    """W3：question_runtime 已就绪；缺 service/session 上下文 → typed question_failed。"""
    res = _dot("question", {"questions": [{"question": "继续否？",
                                           "options": [{"label": "继续"}]}]}, "eureka")
    assert res["ok"] is False and res["error_code"] == "question_failed"


def test_question_bad_arguments(root):
    assert _dot("question", {"questions": []}, "eureka")["error_code"] == "tool_bad_arguments"
    assert _dot("question", {"questions": [{"header": "x"}]},
                "eureka")["error_code"] == "tool_bad_arguments"
