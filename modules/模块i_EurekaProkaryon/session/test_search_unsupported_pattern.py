"""报告追加（P0 漏报 / P2 完备说明 / 通讯 batching）。

红先证：
- 修复前 ``glob *{会议,纪要}*`` → 假 ABSENT + next_action=trust（brace 被当字面量）；
  本文件断言 INCOMPLETE/unsupported_pattern/narrow → 改前必红。
- 修复前 FOUND partial（content 未完备、无 cursor）→ next_action=trust 且无 message/scan_incomplete；
  本文件断言 scan_incomplete=True + narrow + message → 改前必红。
- 修复前无 DISCOVERY_BATCHING_HINT → AttributeError 红。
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

import builtin_tools as bt  # noqa: E402
import prompt_assembly as pa  # noqa: E402

_ENVS = ("EUREKA_SEARCH_EXCLUDE", "EUREKA_SEARCH_MAX_FILES", "EUREKA_SEARCH_TIMEOUT_S",
         "EUREKA_SEARCH_MAX_FILE_BYTES", "EUREKA_SEARCH_RG", "EUREKA_RG_PATH",
         "EUREKA_SEARCH_MANIFEST", "EUREKA_SEARCH_PARALLEL", "EUREKA_SEARCH_CLAIM")


def _dot(name, args, agent="eureka"):
    return bt.dispatch_tool(name, args,
                            context={"session": SimpleNamespace(agent=agent)})


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for key in _ENVS:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture()
def root(tmp_path, monkeypatch):
    (tmp_path / "彗星计划第115次会议(marp验证).md").write_text("115\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("readme\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("agents\n", encoding="utf-8")
    (tmp_path / "notes.md").write_text("needle\n", encoding="utf-8")
    monkeypatch.setattr(bt, "REPO_ROOT", str(tmp_path))
    return tmp_path


# ------------------------------------------------------ P0：花括号 → INCOMPLETE
@pytest.mark.parametrize("pattern", ["*{会议,纪要}*", "*{AGENTS,README}*"])
def test_glob_brace_unsupported_not_absent(root, pattern):
    r = _dot("glob", {"pattern": pattern, "path": "."})
    c = r["content"]
    assert r["ok"] is False, r
    assert r["error_code"] == "unsupported_pattern", r
    assert c["state"] == "INCOMPLETE", c
    assert c["claim"] == "no_match_not_proven", c
    assert c["next_action"] == "narrow", c
    assert c["coverage"]["path_complete"] is False, c["coverage"]
    assert c["coverage"]["content_complete"] is False, c["coverage"]
    assert c["scan_incomplete"] is True, c
    assert c["coverage"]["stop_reason"] == "unsupported_pattern", c["coverage"]
    assert c["message"], c


def test_glob_charclass_and_plain_still_found(root):
    r1 = _dot("glob", {"pattern": "*[AR]*.md", "path": "."})
    assert r1["content"]["state"] == "FOUND", r1["content"]
    assert r1["ok"] is True
    r2 = _dot("glob", {"pattern": "*会议*", "path": "."})
    assert r2["content"]["state"] == "FOUND", r2["content"]
    assert any("115次会议" in p for p in r2["content"]["paths"]), r2["content"]["paths"]


def test_glob_charclass_literal_braces_ok(root):
    # [{}] 仍是合法字符类（花括号在 [] 内不报 unsupported）
    assert bt._glob_unsupported_reason("[{}]") is None
    assert bt._glob_validate("[{}]") is None
    r = _dot("glob", {"pattern": "notes[.]md", "path": "."})
    assert r["content"]["state"] == "FOUND", r["content"]


@pytest.mark.parametrize("pattern", ["[", "\\"])
def test_glob_malformed_still_bad_pattern(root, pattern):
    r = _dot("glob", {"pattern": pattern, "path": "."})
    assert r["ok"] is False
    assert r["error_code"] == "glob_bad_pattern", r


def test_grep_include_brace_unsupported(root):
    r = _dot("grep", {"pattern": "needle", "path": ".", "include": "*{a,b}*"})
    c = r["content"]
    assert r["ok"] is False and r["error_code"] == "unsupported_pattern", r
    assert c["state"] == "INCOMPLETE", c
    assert c["claim"] == "no_match_not_proven", c
    assert c["match_count"] == 0 and c["matches"] == [], c
    assert c["scanned_files"] == 0, c
    assert c["next_action"] == "narrow", c
    assert c["coverage"]["stop_reason"] == "unsupported_pattern", c["coverage"]


# ------------------------------------------------------ P2：不完备说明 + next_action
def test_found_partial_no_cursor_narrow(root, monkeypatch):
    (root / "a.txt").write_text("needle\n", encoding="utf-8")
    (root / "big.txt").write_text("needle " + "x" * 400 + "\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILE_BYTES", "10")  # big.txt → too_large skipped
    r = _dot("grep", {"pattern": "needle", "path": ".", "page_size": 500})
    c = r["content"]
    assert c["state"] == "FOUND" and r["ok"] is True, c
    assert c["scan_incomplete"] is True, c
    assert c["next_action"] == "narrow", c  # 无 has_more / resume → 绝不 trust
    assert c["message"], c


def test_complete_absent_trust_and_message(root):
    r = _dot("grep", {"pattern": "zzz_absent_zzz", "path": ".", "page_size": 50})
    c = r["content"]
    assert c["state"] == "ABSENT", c
    assert c["scan_incomplete"] is False, c
    assert c["next_action"] == "trust", c
    assert c["message"], c


def test_complete_found_trust(root):
    r = _dot("grep", {"pattern": "needle", "path": ".", "page_size": 50})
    c = r["content"]
    assert c["state"] == "FOUND", c
    assert c["scan_incomplete"] is False, c
    assert c["next_action"] == "trust", c


def test_zero_match_budget_incomplete_message(root, monkeypatch):
    many = root / "many"
    many.mkdir()
    for i in range(20):
        (many / f"f{i:02d}.txt").write_text("filler\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "5")
    r = _dot("grep", {"pattern": "zzz_absent_zzz", "path": "many"})
    c = r["content"]
    assert c["state"] == "INCOMPLETE", c
    assert c["scan_incomplete"] is True, c
    assert c["message"], c


# ------------------------------------------------------ 通讯：batching hint
def test_batching_hint_constant_short():
    assert isinstance(pa.DISCOVERY_BATCHING_HINT, str)
    assert 0 < len(pa.DISCOVERY_BATCHING_HINT) <= 200, len(pa.DISCOVERY_BATCHING_HINT)
    low = pa.DISCOVERY_BATCHING_HINT
    assert ("同一条" in low) or ("assistant" in low)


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
    return pa._build_system_text_uncached(SimpleNamespace(agent=agent, repo_root=""),
                                          SimpleNamespace())


def test_batching_hint_eureka_only(monkeypatch):
    et = _system_text("eureka", monkeypatch)
    assert et and pa.DISCOVERY_BATCHING_HINT in et
    for agent in ("general", "Geass", "my-agent"):
        assert pa.DISCOVERY_BATCHING_HINT not in (_system_text(agent, monkeypatch) or ""), agent
