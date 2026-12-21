"""降级回退：rg 缺失 / manifest 损坏或过期 / 并行失败 → 回退 walk 且结果正确、不抛错。

红先证：旧实现根本没有 rg/manifest/parallel 快路，也无「失败回退」语义；这些用例以
「快路失败但结果仍正确」为断言，属新增行为。实现后转绿。
"""

from __future__ import annotations

import concurrent.futures
import os
import sys
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402
import search_engine  # noqa: E402
import search_manifest  # noqa: E402

_ENVS = ("EUREKA_SEARCH_RG", "EUREKA_RG_PATH", "EUREKA_SEARCH_MANIFEST",
         "EUREKA_SEARCH_PARALLEL", "EUREKA_SEARCH_EXCLUDE",
         "EUREKA_SEARCH_MAX_FILES", "EUREKA_SEARCH_TIMEOUT_S")


def _dot(name, args):
    return builtin_tools.dispatch_tool(
        name, args, context={"session": SimpleNamespace(agent="eureka")})


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for key in _ENVS:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture()
def root(tmp_path, monkeypatch):
    src = tmp_path / "src"
    src.mkdir()
    (src / "app.py").write_text("def build():\n    needle here\n", encoding="utf-8")
    (src / "notes.md").write_text("needle md\n", encoding="utf-8")
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))
    return tmp_path


# --------------------------------------------------------------------- rg 快路
def test_rg_unavailable_falls_back_to_walk(root, monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_RG", "1")
    monkeypatch.setattr(search_engine, "rg_search",
                        lambda *a, **k: {"engine": "unavailable", "reason": "test"})
    r = _dot("grep", {"pattern": "needle", "path": "."})
    assert r["ok"] is True, r
    assert r["content"]["engine"] == "walk"
    assert {m["path"] for m in r["content"]["matches"]} == {"src/app.py", "src/notes.md"}


def test_rg_complete_fast_path(root, monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_RG", "1")
    abs_app = str((root / "src" / "app.py").resolve())
    monkeypatch.setattr(search_engine, "rg_search", lambda *a, **k: {
        "engine": "rg", "truncated": False, "scanned_files": 1,
        "matches": [{"abs": abs_app, "line": 2, "text": "    needle here"}]})
    r = _dot("grep", {"pattern": "needle", "path": "."})
    assert r["ok"] is True, r
    assert r["content"]["engine"] == "rg"
    assert {m["path"] for m in r["content"]["matches"]} == {"src/app.py"}


def test_rg_truncated_is_discarded_for_walk(root, monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_RG", "1")
    monkeypatch.setattr(search_engine, "rg_search", lambda *a, **k: {
        "engine": "rg", "truncated": True, "scanned_files": 5,
        "matches": [{"abs": str((root / "src" / "app.py").resolve()),
                     "line": 2, "text": "    needle here"}]})
    r = _dot("grep", {"pattern": "needle", "path": "."})
    assert r["ok"] is True, r
    # truncated 的 rg 结果被丢弃，改用 walk 保证分页顺序一致
    assert r["content"]["engine"] == "walk"
    assert {m["path"] for m in r["content"]["matches"]} == {"src/app.py", "src/notes.md"}


# ----------------------------------------------------------------- manifest
def test_manifest_error_falls_back_to_walk(root, monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "1")

    def _boom(*a, **k):
        raise RuntimeError("manifest corrupted")

    monkeypatch.setattr(search_manifest, "glob_page", _boom)
    r = _dot("glob", {"pattern": "**/*.py", "path": "."})
    assert r["ok"] is True, r
    assert r["content"]["source"] == "walk"
    assert set(r["content"]["paths"]) == {"src/app.py"}


def test_manifest_unavailable_falls_back_to_walk(root, monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "1")
    monkeypatch.setattr(search_manifest, "glob_page",
                        lambda *a, **k: {"available": False, "reason": "test"})
    r = _dot("glob", {"pattern": "**/*.py", "path": "."})
    assert r["ok"] is True, r
    assert r["content"]["source"] == "walk"
    assert set(r["content"]["paths"]) == {"src/app.py"}


def test_manifest_available_used(root, monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "1")
    monkeypatch.setattr(search_manifest, "glob_page",
                        lambda *a, **k: {"available": True, "paths": ["src/app.py"],
                                         "has_more": False, "source": "manifest"})
    r = _dot("glob", {"pattern": "**/*.py", "path": "."})
    assert r["ok"] is True, r
    assert r["content"]["source"] == "manifest"
    assert set(r["content"]["paths"]) == {"src/app.py"}


# --------------------------------------------------------------- 并行失败回退
def test_parallel_failure_falls_back_to_walk(tmp_path, monkeypatch):
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))
    many = tmp_path / "many"
    many.mkdir()
    for i in range(builtin_tools.SEARCH_PARALLEL_MIN_FILES + 5):
        (many / f"p{i:04d}.txt").write_text("needle\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_PARALLEL", "1")

    class _BoomExecutor:
        def __init__(self, *a, **k):
            raise RuntimeError("pool refused to start")

    monkeypatch.setattr(concurrent.futures, "ProcessPoolExecutor", _BoomExecutor)
    r = _dot("grep", {"pattern": "needle", "path": "many", "page_size": 500})
    assert r["ok"] is True, r
    assert r["content"]["engine"] == "walk"
    assert r["content"]["match_count"] == builtin_tools.SEARCH_PARALLEL_MIN_FILES + 5


# ------------------------------------------------- 并行快路不丢结果（回归 ①）
def _serial_executor_factory():
    class _SerialExecutor:
        def __init__(self, *a, **k):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def map(self, fn, iterable):
            for item in iterable:
                yield fn(item)

    return _SerialExecutor


def test_parallel_collects_all_files_no_gap(tmp_path, monkeypatch):
    """并行 opt-in 必须收集全部文件（不得按遍历序早停截断）+ 分页无空洞。"""
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))
    a = tmp_path / "a"
    a.mkdir()
    for i in range(builtin_tools.SEARCH_PARALLEL_MIN_FILES + 5):
        (a / f"s{i:04d}.txt").write_text("needle\n", encoding="utf-8")
    b = tmp_path / "b"
    b.mkdir()
    (b / "d.txt").write_text("needle\n", encoding="utf-8")  # 位于另一子目录
    monkeypatch.setenv("EUREKA_SEARCH_PARALLEL", "1")
    monkeypatch.setattr(concurrent.futures, "ProcessPoolExecutor",
                        _serial_executor_factory())
    total = builtin_tools.SEARCH_PARALLEL_MIN_FILES + 6
    got = []
    cursor = None
    first_engine = None
    for _ in range(200):
        args = {"pattern": "needle", "path": ".", "page_size": 50}
        if cursor:
            args["cursor"] = cursor
        r = _dot("grep", args)
        assert r["ok"] is True, r
        c = r["content"]
        if first_engine is None:
            first_engine = c["engine"]
        got.extend((m["path"], m["line"]) for m in c["matches"])
        cursor = c["next_cursor"]
        if not cursor:
            break
    assert first_engine == "parallel"
    assert len(got) == len(set(got)), "并行分页出现重复"
    assert len(got) == total, ("并行漏结果", len(got), total)
    assert ("b/d.txt", 1) in got, "另一子目录文件不得丢失"


# ------------------------------------------------- manifest 收窄到请求 base（回归 ②）
def test_manifest_respects_requested_base(root, monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "1")
    # glob_page 负责按 base 收窄；此处以假实现模拟「base=src 只返回 src/a.py」。
    monkeypatch.setattr(search_manifest, "glob_page",
                        lambda *a, **k: {"available": True, "paths": ["src/a.py"],
                                         "has_more": False, "source": "manifest"})
    r = _dot("glob", {"pattern": "**/*.py", "path": "src"})
    assert r["ok"] is True, r
    assert set(r["content"]["paths"]) == {"src/a.py"}, "manifest 快路不得越出请求 base"
