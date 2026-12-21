"""WPD/WFTS：杜绝假 ABSENT + 可续扫契约（红先证）。

红先证（改前）：把 ``_apply_claim`` 还原为旧行为（返回 ``ok=True``、``truncated=False``、
无 ``state``）时，本文件的「零命中+预算耗尽不得 ABSENT」等断言必红；实现后转绿。
反事实演示命令见变更档「红先证记录」段。

全部用例把 ``builtin_tools.REPO_ROOT`` 注入临时根，不触碰真实 public/。
"""

from __future__ import annotations

import json
import os
import sys
import threading
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools as bt  # noqa: E402

_ENVS = (
    "EUREKA_SEARCH_EXCLUDE", "EUREKA_SEARCH_MAX_FILES", "EUREKA_SEARCH_TIMEOUT_S",
    "EUREKA_SEARCH_MAX_FILE_BYTES", "EUREKA_SEARCH_RG", "EUREKA_RG_PATH",
    "EUREKA_SEARCH_MANIFEST", "EUREKA_SEARCH_PARALLEL", "EUREKA_SEARCH_CLAIM",
)


def _dot(name, args, agent="eureka"):
    return bt.dispatch_tool(name, args,
                            context={"session": SimpleNamespace(agent=agent)})


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for key in _ENVS:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture()
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(bt, "REPO_ROOT", str(tmp_path))
    return tmp_path


# --------------------------------------------------------------- 零命中+预算耗尽
def test_grep_zero_match_budget_not_absent(root, monkeypatch):
    many = root / "many"
    many.mkdir()
    for i in range(20):
        (many / f"f{i:02d}.txt").write_text("filler line\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "5")
    r = _dot("grep", {"pattern": "zzz_absent_zzz", "path": "many", "page_size": 10})
    c = r["content"]
    assert c["state"] != "ABSENT", c
    assert c["state"] == "INCOMPLETE", c
    assert c["claim"] == "no_match_not_proven", c
    assert c["truncated"] is True, c
    assert r["ok"] is False and r["error_code"] == "search_incomplete", r
    assert c["resume"] or c["next_action"] == "narrow", c


def test_glob_zero_match_budget_not_absent(root, monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "0")
    many = root / "many"
    many.mkdir()
    for i in range(20):
        (many / f"f{i:02d}.txt").write_text("filler\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "5")
    r = _dot("glob", {"pattern": "**/*.nomatch", "path": "many", "page_size": 10})
    c = r["content"]
    assert c["state"] != "ABSENT", c
    assert c["state"] == "INCOMPLETE", c
    assert c["truncated"] is True, c
    assert r["ok"] is False and r["error_code"] == "search_incomplete", r
    assert c["resume"] or c["next_action"] == "narrow", c


# ------------------------------------------------------------------ stale manifest
def _mock_manifest(monkeypatch, payload):
    monkeypatch.setattr(bt, "_manifest_glob_page", lambda *a, **k: dict(payload))


def test_stale_manifest_empty_not_absent(root, monkeypatch):
    many = root / "many"
    many.mkdir()
    for i in range(20):
        (many / f"f{i:02d}.txt").write_text("filler\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "5")
    _mock_manifest(monkeypatch, {
        "available": True, "stale": True, "generation": "g1", "paths": [],
        "paths_complete": False, "holes": [], "has_more": False,
        "source": "manifest"})
    r = _dot("glob", {"pattern": "**/*.nope", "path": "many"})
    c = r["content"]
    # stale 空 → H2 回落 walk；walk 亦不完备（预算）→ 必须 INCOMPLETE，绝不由 stale 构造 ABSENT。
    assert c["state"] != "ABSENT", c
    assert c["state"] == "INCOMPLETE", c
    assert r["ok"] is False and r["error_code"] == "search_incomplete", r


def test_stale_manifest_empty_only_absent_via_fresh_walk(root, monkeypatch):
    """stale 空 + walk 完备证实无匹配 → ABSENT 必须来自 walk（fresh proof），不得来自 stale。"""
    (root / "many").mkdir()
    (root / "many" / "a.txt").write_text("filler\n", encoding="utf-8")
    _mock_manifest(monkeypatch, {
        "available": True, "stale": True, "generation": "g1", "paths": [],
        "paths_complete": False, "holes": [], "has_more": False,
        "source": "manifest"})
    r = _dot("glob", {"pattern": "**/*.nope", "path": "many"})
    c = r["content"]
    if c["state"] == "ABSENT":
        assert c["source"] == "walk", c
    else:
        assert c["state"] == "INCOMPLETE", c


def test_manifest_holes_not_absent(root, monkeypatch):
    many = root / "many"
    many.mkdir()
    for i in range(20):
        (many / f"f{i:02d}.txt").write_text("filler\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "5")
    _mock_manifest(monkeypatch, {
        "available": True, "stale": False, "generation": "g1", "paths": [],
        "paths_complete": True, "holes": ["shard:big:over_budget"],
        "has_more": False, "source": "manifest"})
    r = _dot("glob", {"pattern": "**/*.nope", "path": "many"})
    c = r["content"]
    assert c["state"] != "ABSENT", c
    assert c["state"] == "INCOMPLETE", c


def test_no_generation_not_absent(root, monkeypatch):
    many = root / "many"
    many.mkdir()
    for i in range(20):
        (many / f"f{i:02d}.txt").write_text("filler\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "5")
    _mock_manifest(monkeypatch, {
        "available": True, "stale": False, "generation": None, "paths": [],
        "paths_complete": True, "holes": [], "has_more": False,
        "source": "manifest"})
    r = _dot("glob", {"pattern": "**/*.nope", "path": "many"})
    c = r["content"]
    assert c["state"] != "ABSENT", c
    assert c["state"] == "INCOMPLETE", c


# ------------------------------------------------------------------- rg 零命中
def test_rg_zero_match_never_absent(root, monkeypatch):
    (root / "src").mkdir()
    (root / "src" / "hit.txt").write_text("needle here\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_RG", "1")
    import search_engine
    monkeypatch.setattr(search_engine, "rg_search", lambda *a, **k: {
        "engine": "rg", "truncated": False, "scanned_files": 9, "matches": []})
    r = _dot("grep", {"pattern": "needle", "path": "."})
    c = r["content"]
    # 快层只证有：rg 零命中不得直接 ABSENT，必须由慢层 walk 见证到命中。
    assert c["state"] == "FOUND", c
    assert c["match_count"] >= 1, c
    assert c["engine"] == "walk", c


# ------------------------------------------------------------ 跨代 cursor / 续扫
def test_cross_gen_cursor_rejected(root, monkeypatch):
    _mock_manifest(monkeypatch, {
        "available": True, "stale": False, "generation": "g2", "paths": ["a.py"],
        "paths_complete": True, "holes": [], "has_more": False,
        "source": "manifest"})
    stale_cursor = bt._cursor_encode(
        {"v": bt.SEARCH_CURSOR_VERSION, "last_rel": "a", "gen": "g1"})
    r = _dot("glob", {"pattern": "**/*.py", "path": ".", "cursor": stale_cursor})
    assert r["ok"] is False and r["error_code"] == "glob_cursor_stale", r


def test_grep_resume_continues_to_found(root, monkeypatch):
    d = root / "d"
    d.mkdir()
    for i in range(30):
        (d / f"a{i:02d}.txt").write_text("filler\n", encoding="utf-8")
    (d / "z_target.txt").write_text("needle found\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "10")
    cursor = None
    saw_incomplete = False
    found = False
    for _ in range(60):
        args = {"pattern": "needle", "path": "d", "page_size": 50}
        if cursor:
            args["cursor"] = cursor
        r = _dot("grep", args)
        c = r["content"]
        if c["state"] == "INCOMPLETE":
            saw_incomplete = True
        if c["matches"]:
            found = True
        cursor = c.get("next_cursor") or c.get("resume")
        if not cursor:
            break
    assert saw_incomplete, "预算耗尽首屏应为 INCOMPLETE"
    assert found, "resume 续扫必须最终见证到目标命中"


# ------------------------------------------------------------ FOUND partial / 门
def test_found_partial_still_ok_true(root, monkeypatch):
    many = root / "many"
    many.mkdir()
    for i in range(12):
        (many / f"f{i:02d}.txt").write_text("needle\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "3")
    r = _dot("grep", {"pattern": "needle", "path": "many", "page_size": 100})
    c = r["content"]
    assert c["state"] == "FOUND", c
    assert r["ok"] is True, r
    assert c["truncated"] is True, c
    assert c["match_count"] >= 1, c


def test_ok_false_consumer_gate_preserves_content():
    """D2 消费者门：execution 回放把 {ok:false, content} 原样带给模型（不丢 content、
    不判 turn failed）。"""
    import execution

    content = {"state": "INCOMPLETE", "claim": "no_match_not_proven",
               "resume": "tok-xyz", "coverage": {"path_complete": False}}
    node = SimpleNamespace(
        seq=2, role="assistant",
        parts=[{"type": "text", "data": {"text": "calling grep"}}],
        tool_calls=[{"tool_call_id": "c1", "name": "grep", "arguments": "{}"}],
        tool_results=[{"tool_call_id": "c1", "name": "grep", "content": content,
                       "ok": False, "error_code": "search_incomplete"}],
    )
    sess = SimpleNamespace(messages=[node], messages_evicted_upto_seq=-1,
                           lock=threading.Lock(), pending_attachments=[],
                           session_id="ses_consumer_gate")
    msgs = execution.ExecutionService._model_messages(
        object.__new__(execution.ExecutionService), sess)
    tool_msgs = [m for m in msgs if m.get("role") == "tool"]
    assert tool_msgs, msgs
    payload = json.loads(tool_msgs[0]["content"])
    assert payload["ok"] is False
    assert payload["error_code"] == "search_incomplete"
    assert payload["content"]["resume"] == "tok-xyz"
    assert payload["content"]["state"] == "INCOMPLETE"


# ---------------------------------------------------------------------- 回滚
def test_claim_rollback_keeps_truncation(root, monkeypatch):
    many = root / "many"
    many.mkdir()
    for i in range(20):
        (many / f"f{i:02d}.txt").write_text("filler\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "5")
    monkeypatch.setenv("EUREKA_SEARCH_CLAIM", "0")
    r = _dot("grep", {"pattern": "zzz_absent_zzz", "path": "many", "page_size": 10})
    c = r["content"]
    assert r["ok"] is True, r
    assert "state" not in c, c
    # 回滚只关优化：不得恢复旧伪否定——真实截断仍如实标注。
    assert c["truncated"] is True, c


# ------------------------------------------------------ 默认排除登记（.eureka-self-iteration）
def test_default_exclude_self_iteration_registered(root, monkeypatch):
    """默认排除 .eureka-self-iteration（语义变更登记）：coverage.universe.exclude 可见，
    且 env 覆写可纳入（manifest / walk 共用同一 _search_exclude_names 签名）。"""
    assert ".eureka-self-iteration" in bt.DEFAULT_SEARCH_EXCLUDE
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text("needle\n", encoding="utf-8")
    r = _dot("glob", {"pattern": "**/*.py", "path": "."})
    c = r["content"]
    assert ".eureka-self-iteration" in c["coverage"]["universe"]["exclude"], c["coverage"]
    # env 覆写签名一致：显式给名单后 self-iteration 不再默认排除
    monkeypatch.setenv("EUREKA_SEARCH_EXCLUDE", "node_modules")
    assert ".eureka-self-iteration" not in bt._search_exclude_names()

