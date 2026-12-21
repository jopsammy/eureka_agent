"""manifest 默认开（非阻塞）+ glob/list-summary 走 manifest 的集成测试。

人类裁决（2026-12-07）：manifest 默认开启；查询主链路**从不等待** manifest
（新鲜->manifest，否则立即 walk + 后台构建）。本文件钉：
1. 默认 enabled=True，显式 =0 关闭；
2. 非阻塞：db 缺失时 `query_paths_nonblocking` 立即返回 walk 且**不内联构建**；后台完成后可用；
3. glob / list --summary 在 manifest ready 时命中快路径（source=manifest 且结果与 walk 一致）。
"""

from __future__ import annotations

import os
import sys
import time
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools as bt  # noqa: E402
import search_manifest as sm  # noqa: E402


def _ctx():
    return {"session": SimpleNamespace(agent="eureka")}


def _dot(name, args):
    return bt.dispatch_tool(name, args, context=_ctx())


def _exclude():
    return tuple(bt._search_exclude_names())


@pytest.fixture(autouse=True)
def _env(monkeypatch, tmp_path_factory):
    monkeypatch.delenv("EUREKA_SEARCH_MANIFEST", raising=False)
    monkeypatch.delenv("EUREKA_SEARCH_RG", raising=False)
    monkeypatch.delenv("EUREKA_RG_PATH", raising=False)
    monkeypatch.setenv("EUREKA_INDEX_DIR", str(tmp_path_factory.mktemp("manidx")))
    sm._reset_failure_state()
    yield
    sm._reset_failure_state()


@pytest.fixture()
def root(tmp_path, monkeypatch):
    src = tmp_path / "src"
    src.mkdir()
    (src / "app.py").write_text("x = 1\n", encoding="utf-8")
    (src / "notes.md").write_text("# n\n", encoding="utf-8")
    (tmp_path / "top.py").write_text("y = 2\n", encoding="utf-8")
    monkeypatch.setattr(bt, "REPO_ROOT", str(tmp_path))
    return tmp_path


def test_manifest_default_enabled_and_can_disable(monkeypatch):
    assert bt._search_manifest_enabled() is True
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "0")
    assert bt._search_manifest_enabled() is False


def test_nonblocking_does_not_build_inline(root):
    db = os.path.join(sm.index_root_dir(str(root)), "manifest.db")
    assert not os.path.isfile(db)
    res = sm.query_paths_nonblocking(str(root), exclude=_exclude())
    assert res["available"] is False
    assert res["source"] == "walk"
    # 关键：非阻塞查询不得内联构建（db 仍不存在）
    assert not os.path.isfile(db), "query_paths_nonblocking must not build inline"
    ok = False
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if sm.query_paths_nonblocking(str(root), exclude=_exclude())["available"]:
            ok = True
            break
        time.sleep(0.05)
    assert ok, "background build did not become ready"


def test_glob_uses_manifest_when_ready(root):
    m = sm.query_paths(str(root), exclude=_exclude())
    assert m["available"] is True, m
    r = _dot("glob", {"pattern": "**/*.py", "path": "."})
    assert r["ok"] is True, r
    assert r["content"]["source"] == "manifest", r["content"]
    assert set(r["content"]["paths"]) == {"src/app.py", "top.py"}


def test_glob_manifest_matches_walk(root, monkeypatch):
    m = sm.query_paths(str(root), exclude=_exclude())
    assert m["available"] is True
    r_manifest = _dot("glob", {"pattern": "**/*.py", "path": "."})["content"]
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "0")
    r_walk = _dot("glob", {"pattern": "**/*.py", "path": "."})["content"]
    assert r_manifest["source"] == "manifest"
    assert r_walk["source"] == "walk"
    assert set(r_manifest["paths"]) == set(r_walk["paths"]) == {"src/app.py", "top.py"}


def test_list_summary_uses_manifest_and_matches_walk(root, monkeypatch):
    m = sm.query_paths(str(root), exclude=_exclude())
    assert m["available"] is True
    man = _dot("list", {"path": ".", "summary": True, "depth": 2})["content"]
    assert man["source"] == "manifest", man
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "0")
    walk = _dot("list", {"path": ".", "summary": True, "depth": 2})["content"]
    assert walk.get("source") in (None, "walk")
    assert man["summary"]["files"] == walk["summary"]["files"]
    assert man["summary"]["dirs"] == walk["summary"]["dirs"]
    assert man["summary"]["bytes"] == walk["summary"]["bytes"]


def test_glob_base_inside_excluded_falls_back_to_walk(tmp_path, monkeypatch):
    """请求 base 位于被排除目录内 -> manifest（构建已裁）必须回退 walk，行为与旧语义一致。"""
    nm = tmp_path / "node_modules"
    nm.mkdir()
    (nm / "dep.py").write_text("z = 1\n", encoding="utf-8")
    monkeypatch.setattr(bt, "REPO_ROOT", str(tmp_path))
    m = sm.query_paths(str(tmp_path), exclude=_exclude())
    assert m["available"] is True
    r = _dot("glob", {"pattern": "**/*.py", "path": "node_modules"})
    assert r["ok"] is True, r
    assert r["content"]["source"] == "walk", r["content"]
    assert set(r["content"]["paths"]) == {"node_modules/dep.py"}


def test_list_summary_manifest_structure_matches_walk(root, monkeypatch):
    """list --summary 的 tree 顺序 / dirs 键值 / totals 必须与 walk 完全一致。"""
    m = sm.query_paths(str(root), exclude=_exclude())
    assert m["available"] is True
    man = _dot("list", {"path": ".", "summary": True, "depth": 2})["content"]
    assert man["source"] == "manifest"
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "0")
    walk = _dot("list", {"path": ".", "summary": True, "depth": 2})["content"]
    assert [n["path"] for n in man["tree"]] == [n["path"] for n in walk["tree"]]
    assert [(n["path"], n["type"], n["depth"]) for n in man["tree"]] == \
           [(n["path"], n["type"], n["depth"]) for n in walk["tree"]]
    assert man["dirs"] == walk["dirs"], (man["dirs"], walk["dirs"])
    assert man["summary"] == walk["summary"]


def test_list_summary_manifest_matches_walk_under_budget(tmp_path, monkeypatch):
    """max_files 预算截断下，manifest summary 与 walk 的 tree/dirs/totals/truncated 一致。"""
    for i in range(4):
        d = tmp_path / f"d{i}"
        d.mkdir()
        for j in range(4):
            (d / f"f{j}.txt").write_text("x\n", encoding="utf-8")
    monkeypatch.setattr(bt, "REPO_ROOT", str(tmp_path))
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "5")
    m = sm.query_paths(str(tmp_path), exclude=_exclude())
    assert m["available"] is True
    man = _dot("list", {"path": ".", "summary": True, "depth": 3})["content"]
    assert man["source"] == "manifest"
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "0")
    walk = _dot("list", {"path": ".", "summary": True, "depth": 3})["content"]
    assert [n["path"] for n in man["tree"]] == [n["path"] for n in walk["tree"]]
    assert man["dirs"] == walk["dirs"]
    assert man["summary"] == walk["summary"]
    assert man["truncated"] == walk["truncated"] is True
    assert man["scanned_files"] == walk["scanned_files"]


def _py_set(root):
    s = set()
    for dp, dn, fn in os.walk(str(root)):
        dn[:] = [d for d in dn if d not in _exclude() and not d.startswith("out-offset-")]
        for f in fn:
            if f.endswith(".py"):
                s.add(os.path.relpath(os.path.join(dp, f), str(root)).replace(os.sep, "/"))
    return s


def test_glob_manifest_sql_pagination_no_gap(tmp_path, monkeypatch):
    """manifest SQL 游标分页：逐页取完，无重复、无空洞、== os.walk 全集。"""
    for d in ("a/x", "b/y", "c"):
        (tmp_path / d).mkdir(parents=True)
    for i in range(6):
        (tmp_path / "a" / "x" / f"f{i}.py").write_text("x\n", encoding="utf-8")
    for i in range(4):
        (tmp_path / "b" / "y" / f"g{i}.py").write_text("y\n", encoding="utf-8")
    (tmp_path / "c" / "z.py").write_text("z\n", encoding="utf-8")
    (tmp_path / "top.py").write_text("t\n", encoding="utf-8")
    monkeypatch.setattr(bt, "REPO_ROOT", str(tmp_path))
    m = sm.query_paths(str(tmp_path), exclude=_exclude())
    assert m["available"] is True, m
    got, cursor, pages = [], None, 0
    while True:
        a = {"pattern": "**/*.py", "path": ".", "page_size": 2}
        if cursor:
            a["cursor"] = cursor
        r = _dot("glob", a)
        assert r["ok"] is True, r
        c = r["content"]
        assert c["source"] == "manifest", c
        got.extend(c["paths"])
        cursor = c["next_cursor"]
        pages += 1
        assert pages < 100
        if not cursor:
            break
    assert len(got) == len(set(got)), "manifest 分页重复"
    assert set(got) == _py_set(tmp_path), "manifest 分页空洞"
    assert pages >= 2


def test_glob_untranslatable_pattern_falls_back_to_walk(root, monkeypatch):
    m = sm.query_paths(str(root), exclude=_exclude())
    assert m["available"] is True
    # 含单层 '/' 的模式无法安全翻译为 SQLite GLOB -> 必须回退 walk（且结果正确）
    r = _dot("glob", {"pattern": "src/*.py", "path": "."})
    assert r["ok"] is True, r
    assert r["content"]["source"] == "walk", r["content"]
    assert "src/app.py" in r["content"]["paths"]


def test_glob_shard_over_budget_falls_back_to_walk(tmp_path, monkeypatch):
    (tmp_path / "small").mkdir()
    (tmp_path / "small" / "s.py").write_text("x\n", encoding="utf-8")
    (tmp_path / "big").mkdir()
    for i in range(12):
        (tmp_path / "big" / f"b{i}.py").write_text("y\n", encoding="utf-8")
    monkeypatch.setattr(bt, "REPO_ROOT", str(tmp_path))
    # 每片预算 3 -> small(2 entries) ok；big(13) over_budget
    m = sm.query_paths(str(tmp_path), exclude=_exclude(), max_files=3)
    assert m["available"] is False  # 根级非全部 shard 就绪
    r_ok = _dot("glob", {"pattern": "**/*.py", "path": "small"})
    assert r_ok["content"]["source"] == "manifest", r_ok["content"]
    assert set(r_ok["content"]["paths"]) == {"small/s.py"}
    r_over = _dot("glob", {"pattern": "**/*.py", "path": "big"})
    assert r_over["content"]["source"] == "walk", r_over["content"]
    assert len(r_over["content"]["paths"]) == 12
