"""发现类工具分页：无重叠 / 无空洞（grep / glob / list / read）。

红先证：这些用例针对「旧实现无 cursor/offset 续页」而写；在旧实现上
``next_cursor``/``next_offset`` 恒为 None，逐页取只能拿到第一页 → 覆盖全集断言失败。
实现后转绿。

全部用例把 ``builtin_tools.REPO_ROOT`` 注入临时根，强制走 walk（rg/manifest/parallel
默认关闭），不触碰真实 public/。
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402

_SEARCH_ENVS = (
    "EUREKA_SEARCH_EXCLUDE", "EUREKA_SEARCH_MAX_FILES", "EUREKA_SEARCH_TIMEOUT_S",
    "EUREKA_SEARCH_MAX_FILE_BYTES", "EUREKA_SEARCH_RG", "EUREKA_RG_PATH",
    "EUREKA_SEARCH_MANIFEST", "EUREKA_SEARCH_PARALLEL",
)


def _ctx(agent="eureka"):
    return {"session": SimpleNamespace(agent=agent)}


def _dot(name, args, agent="eureka"):
    return builtin_tools.dispatch_tool(name, args, context=_ctx(agent))


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for key in _SEARCH_ENVS:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture()
def root(tmp_path, monkeypatch):
    (tmp_path / "public").mkdir()
    many = tmp_path / "many"
    many.mkdir()
    for i in range(7):
        (many / f"f{i}.txt").write_text("needle one\nneedle two\n", encoding="utf-8")
    sub = tmp_path / "pkg" / "sub"
    sub.mkdir(parents=True)
    (tmp_path / "pkg" / "a.py").write_text("x\nneedle a\n", encoding="utf-8")
    (sub / "b.py").write_text("needle b\n", encoding="utf-8")
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))
    return tmp_path


def _grep_all(root, args, page_size):
    got = []
    cursor = None
    pages = 0
    last = None
    while True:
        a = dict(args)
        a["page_size"] = page_size
        if cursor:
            a["cursor"] = cursor
        r = _dot("grep", a)
        assert r["ok"] is True, r
        content = r["content"]
        assert len(content["matches"]) <= page_size
        for m in content["matches"]:
            key = (m["path"], m["line"])
            if last is not None:
                assert key > last, ("must strictly increase (no overlap)", key, last)
            last = key
            got.append(key)
        cursor = content["next_cursor"]
        pages += 1
        assert pages < 200
        if not cursor:
            assert content["has_more"] is False
            break
        assert content["has_more"] is True
    return got, pages


def _expected_grep():
    expected = set()
    for i in range(7):
        expected.add((f"many/f{i}.txt", 1))
        expected.add((f"many/f{i}.txt", 2))
    expected.add(("pkg/a.py", 2))
    expected.add(("pkg/sub/b.py", 1))
    return expected


def test_grep_pagination_no_overlap_no_gap(root):
    got, pages = _grep_all(root, {"pattern": "needle", "path": "."}, page_size=3)
    assert len(got) == len(set(got)), "duplicate across pages (overlap)"
    assert set(got) == _expected_grep(), "gap or extra match across pages"
    assert pages >= 2


def test_grep_pagination_last_page_cursor_none(root):
    got, _pages = _grep_all(root, {"pattern": "needle", "path": "."}, page_size=50)
    content = _dot("grep", {"pattern": "needle", "path": ".", "page_size": 50})["content"]
    assert content["next_cursor"] is None
    assert content["has_more"] is False
    assert set(got) == _expected_grep()


def test_grep_invalid_cursor_rejected(root):
    r = _dot("grep", {"pattern": "needle", "path": ".", "cursor": "not-a-cursor"})
    assert r["ok"] is False and r["error_code"] == "tool_bad_arguments", r


def _glob_all(root, args, page_size):
    got = []
    cursor = None
    pages = 0
    while True:
        a = dict(args)
        a["page_size"] = page_size
        if cursor:
            a["cursor"] = cursor
        r = _dot("glob", a)
        assert r["ok"] is True, r
        content = r["content"]
        assert len(content["paths"]) <= page_size
        got.extend(content["paths"])
        cursor = content["next_cursor"]
        pages += 1
        assert pages < 200
        if not cursor:
            break
    return got, pages


def test_glob_pagination_no_overlap_no_gap(root):
    full = _dot("glob", {"pattern": "**/*.txt", "path": "."})["content"]["paths"]
    got, pages = _glob_all(root, {"pattern": "**/*.txt", "path": "."}, page_size=2)
    assert len(got) == len(set(got))
    assert got == sorted(got), "glob output must stay globally sorted"
    assert set(got) == set(full)
    assert pages >= 2


def _list_all(root, path, page_size):
    got = []
    cursor = None
    pages = 0
    while True:
        a = {"path": path, "page_size": page_size}
        if cursor:
            a["cursor"] = cursor
        r = _dot("list", a)
        assert r["ok"] is True, r
        content = r["content"]
        assert len(content["entries"]) <= page_size
        got.extend(e["name"] for e in content["entries"])
        cursor = content["next_cursor"]
        pages += 1
        assert pages < 200
        if not cursor:
            break
    return got, pages


def test_list_pagination_no_overlap_no_gap(root):
    full = [e["name"] for e in _dot("list", {"path": "."})["content"]["entries"]]
    got, pages = _list_all(root, ".", page_size=2)
    assert len(got) == len(set(got))
    assert got == full, "list pagination must cover full set in order"
    assert pages >= 2


def test_list_depth_and_summary(root):
    deep = _dot("list", {"path": ".", "depth": 2})
    assert deep["ok"] is True, deep
    paths = {e["path"] for e in deep["content"]["entries"]}
    assert "pkg/sub" in paths and "pkg/a.py" in paths
    summary = _dot("list", {"path": ".", "summary": True, "depth": 2})
    assert summary["ok"] is True, summary
    content = summary["content"]
    assert content["summary"]["files"] >= 8
    assert content["summary"]["dirs"] >= 2
    assert "summary_mode" in content and content["next_cursor"] is None


def test_read_offset_limit_no_overlap_no_gap(root):
    f = root / "big.txt"
    lines = [f"line{i}" for i in range(10)]
    f.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    seen = []
    offset = 0
    pages = 0
    while offset is not None:
        r = _dot("read", {"path": "big.txt", "offset": offset, "limit": 3})
        assert r["ok"] is True, r
        content = r["content"]
        got = content["text"].splitlines() if content["text"] else []
        seen.extend(got)
        offset = content["next_offset"]
        pages += 1
        assert pages < 50
    assert seen == lines, "read pagination must have no overlap or gap"
    assert pages >= 2


def test_read_small_file_full_text_backward_compat(root):
    f = root / "small.txt"
    f.write_bytes(b"alpha\nbeta\n")
    content = _dot("read", {"path": "small.txt"})["content"]
    assert content["text"] == "alpha\nbeta\n"
    assert content["truncated"] is False
    assert content.get("next_offset") is None


def test_glob_byte_fit_keeps_cursor_no_gap(root, monkeypatch):
    """字节兜底裁剪后必须保留游标续页（回归：list 别名导致的漏页）。"""
    d = root / "list"
    d.mkdir()
    for i in range(30):
        (d / f"f{i:02d}.txt").write_text("x", encoding="utf-8")
    # 空 content 约 300 字节；360 只容得下少量路径 → 触发父层 fit 裁剪。
    monkeypatch.setattr(builtin_tools, "SEARCH_RESULT_MAX_BYTES", 360)
    got = []
    cursor = None
    pages = 0
    while True:
        args = {"pattern": "**/*.txt", "path": "list", "page_size": 30}
        if cursor:
            args["cursor"] = cursor
        r = _dot("glob", args)
        assert r["ok"] is True, r
        c = r["content"]
        # 字段保真：returned/count 必须等于实际返回条数
        assert c["returned"] == len(c["paths"])
        assert c["count"] == len(c["paths"])
        got.extend(c["paths"])
        cursor = c["next_cursor"]
        pages += 1
        if pages > 1:
            assert c["has_more"] is False or cursor is not None
        if not cursor:
            break
        assert pages < 200
    oracle = {f"list/f{i:02d}.txt" for i in range(30)}
    assert len(got) == len(set(got)), "duplicate after byte fit"
    assert set(got) == oracle, ("gap after byte fit", set(oracle) - set(got))
    assert pages >= 2


def test_grep_small_budget_with_cursor_still_progresses(root, monkeypatch):
    """小 EUREKA_SEARCH_MAX_FILES 下续页仍可推进（游标前缀不计入预算，回归静默卡死）。"""
    m = root / "m"
    m.mkdir()
    for i in range(60):
        (m / f"g{i:02d}.txt").write_text("needle\n", encoding="utf-8")
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "10")
    got = []
    cursor = None
    pages = 0
    while True:
        args = {"pattern": "needle", "path": "m", "page_size": 10}
        if cursor:
            args["cursor"] = cursor
        r = _dot("grep", args)
        assert r["ok"] is True, r
        c = r["content"]
        got.extend((x["path"], x["line"]) for x in c["matches"])
        cursor = c["next_cursor"]
        pages += 1
        assert pages < 200
        if not cursor:
            break
    assert len(got) == len(set(got)), "duplicate"
    assert len(got) == 60, ("budget+cursor lost matches", len(got))
