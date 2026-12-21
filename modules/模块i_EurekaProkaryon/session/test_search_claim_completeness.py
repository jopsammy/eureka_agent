"""R1 同族残余：fresh manifest + pagination 的「FOUND 却 trust」修复 + R2 grep 描述提示。

红先证：
- 修复前 `_apply_claim(path_complete=True,...,has_more=True)` → `scan_incomplete=False`/`trust`/
  message「扫描完整」；本文件断言 scan_incomplete=True/continue/非「扫描完整」→ 改前必红。
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools as bt  # noqa: E402

_ENVS = ("EUREKA_SEARCH_EXCLUDE", "EUREKA_SEARCH_MAX_FILES", "EUREKA_SEARCH_TIMEOUT_S",
         "EUREKA_SEARCH_MAX_FILE_BYTES", "EUREKA_SEARCH_RG", "EUREKA_RG_PATH",
         "EUREKA_SEARCH_MANIFEST", "EUREKA_SEARCH_PARALLEL", "EUREKA_SEARCH_CLAIM")


def _dot(name, args, agent="eureka"):
    return bt.dispatch_tool(name, args,
                            context={"session": SimpleNamespace(agent=agent)})


def _cov(path_complete=True):
    return {"path_complete": path_complete, "content_complete": True,
            "universe": {"base": ".", "include": None, "exclude": [], "policy": "t"},
            "scanned": 0, "candidates": 0,
            "skipped": {"binary": 0, "too_large": 0, "permission": 0,
                        "reparse": 0, "uncertain_encoding": 0, "unstable": 0},
            "generation": None, "stale": None, "stop_reason": None}


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for key in _ENVS:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture()
def root(tmp_path, monkeypatch):
    (tmp_path / "README.md").write_text("r\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("a\n", encoding="utf-8")
    (tmp_path / "Notes.md").write_text("n\n", encoding="utf-8")
    (tmp_path / "彗星计划第115次会议(marp验证).md").write_text("115\n", encoding="utf-8")
    monkeypatch.setattr(bt, "REPO_ROOT", str(tmp_path))
    return tmp_path


# ---------------------------------------------- 直接 _apply_claim（红先证核心）
def test_apply_claim_paged_is_incomplete_and_continue():
    content = {"has_more": True, "truncated": True, "next_cursor": "tok"}
    res = bt._apply_claim("glob", content, has_witness=True, path_complete=True,
                          content_complete=True, unstable=False,
                          resume_token=None, coverage=_cov(True))
    c = res["content"]
    assert res["ok"] is True
    assert c["scan_incomplete"] is True, c
    assert c["next_action"] == "continue", c
    assert "扫描完整" not in c["message"], c["message"]
    assert ("分页" in c["message"]) or ("截断" in c["message"]), c["message"]


def test_apply_claim_truncated_no_more_is_narrow():
    content = {"has_more": False, "truncated": True}
    res = bt._apply_claim("glob", content, has_witness=True, path_complete=True,
                          content_complete=True, unstable=False,
                          resume_token=None, coverage=_cov(True))
    c = res["content"]
    assert c["scan_incomplete"] is True, c
    assert c["next_action"] == "narrow", c


def test_apply_claim_found_partial_no_more_is_narrow():
    content = {"has_more": False, "truncated": False}
    res = bt._apply_claim("grep", content, has_witness=True, path_complete=False,
                          content_complete=False, unstable=False,
                          resume_token=None, coverage=_cov(False))
    c = res["content"]
    assert c["scan_incomplete"] is True, c
    assert c["next_action"] == "narrow", c


def test_apply_claim_absent_complete_is_trust():
    content = {"has_more": False, "truncated": False}
    res = bt._apply_claim("grep", content, has_witness=False, path_complete=True,
                          content_complete=True, unstable=False,
                          resume_token=None, coverage=_cov(True))
    c = res["content"]
    assert c["state"] == "ABSENT", c
    assert c["scan_incomplete"] is False, c
    assert c["next_action"] == "trust", c
    assert "无匹配" in c["message"], c["message"]


def test_apply_claim_incomplete_zero_has_message():
    content = {"has_more": False, "truncated": True}
    res = bt._apply_claim("grep", content, has_witness=False, path_complete=False,
                          content_complete=False, unstable=False,
                          resume_token=None, coverage=_cov(False))
    c = res["content"]
    assert res["ok"] is False and c["state"] == "INCOMPLETE", c
    assert c["scan_incomplete"] is True, c
    assert c["message"], c


# ---------------------------------------------- _run_glob fresh manifest + pagination
def test_run_glob_fresh_manifest_pagination_not_trust(root, monkeypatch):
    monkeypatch.setattr(bt, "_manifest_glob_page", lambda *a, **k: {
        "available": True, "paths": ["AGENTS.md", "README.md", "Notes.md"],
        "has_more": True, "source": "manifest", "stale": False,
        "paths_complete": True, "generation": "g1", "holes": []})
    r = _dot("glob", {"pattern": "*.md", "path": ".", "page_size": 1})
    c = r["content"]
    assert c["state"] == "FOUND", c
    assert c["source"] == "manifest", c
    assert c["scan_incomplete"] is True, c
    assert c["next_action"] == "continue", c
    assert "扫描完整" not in c["message"], c["message"]


def test_run_glob_charclass_page1_not_trust(root, monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "0")  # walk
    r = _dot("glob", {"pattern": "*[AR]*.md", "path": ".", "page_size": 1})
    c = r["content"]
    assert c["state"] == "FOUND", c
    assert c["scan_incomplete"] is True, c
    assert c["next_action"] == "continue", c
    assert "扫描完整" not in c["message"], c["message"]


# ---------------------------------------------- R2：grep regex 提示 + 语义不变
def test_grep_description_has_regex_not_glob_note():
    specs = {s["function"]["name"]: s["function"] for s in bt._BASE_TOOL_SPECS}
    d = specs["grep"]["description"].lower()
    assert "regex" in d
    assert "(a|b)" in d
    assert ("not glob brace" in d) or ("glob brace expansion" in d)


def test_grep_brace_regex_still_absent_semantics(root):
    # Python regex：{} 为量词/字面，不是 glob 花括号扩展 → 0 命中 → ABSENT（语义不变）
    r = _dot("grep", {"pattern": "{会议,纪要}", "path": ".", "page_size": 50})
    c = r["content"]
    assert c["state"] == "ABSENT", c
    assert r["ok"] is True, r
