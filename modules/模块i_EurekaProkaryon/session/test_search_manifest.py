"""仓外路径 manifest（``search_manifest``）单测：懒构建 / 新鲜度 / 降级 / 不写仓库。

红先证（RED）：本文件先于 ``search_manifest.py`` 存在时运行，``import search_manifest``
在收集期抛 ``ModuleNotFoundError``，整份文件 collection error（红）。实现模块后转绿。
红输出原文（逐字）::

    test_search_manifest.py:27: in <module>
        import search_manifest as sm  # noqa: E402
    E   ModuleNotFoundError: No module named 'search_manifest'
    ERROR test_search_manifest.py
    !!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
    1 error in 0.49s

同类摘要亦见本文件末尾「红先证记录」段。

测试只经公开 API（``index_root_dir`` / ``query_paths`` / ``invalidate`` /
``_reset_failure_state``）以及内部计数钩子 ``_build_manifest``（仅用于记录构建次数）。
索引根一律经 ``EUREKA_INDEX_DIR`` 指向 ``tmp_path_factory`` 下的独立基目录，
不碰真实 LOCALAPPDATA，也不在被测仓库根内落任何文件。
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import search_manifest as sm  # noqa: E402

EXPECTED_RELS = {
    "src",
    "src/app.py",
    "src/pkg",
    "src/pkg/mod.py",
    "docs",
    "docs/readme.md",
    "data.bin",
    "node_modules",
    "node_modules/dep.js",
}


# ------------------------------------------------------------------ helpers
def _is_within(child, parent) -> bool:
    c = os.path.normcase(os.path.realpath(str(child)))
    p = os.path.normcase(os.path.realpath(str(parent)))
    return c == p or c.startswith(p + os.sep)


def _make_tree(root: Path) -> None:
    (root / "src").mkdir()
    (root / "src" / "app.py").write_text("print('hi')\n", encoding="utf-8")
    (root / "src" / "pkg").mkdir()
    (root / "src" / "pkg" / "mod.py").write_text("x = 1\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "readme.md").write_text("# r\n", encoding="utf-8")
    (root / "data.bin").write_bytes(b"\x00\x01\x02")
    # 「排除不了但无妨」的目录：manifest 应原样收录，由上层过滤。
    (root / "node_modules").mkdir()
    (root / "node_modules" / "dep.js").write_text("// dep\n", encoding="utf-8")


def _make_junction(link: Path, target: Path) -> bool:
    if os.name != "nt":
        try:
            link.symlink_to(target, target_is_directory=True)
            return True
        except OSError:
            return False
    completed = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        capture_output=True,
        text=True,
        creationflags=0x08000000,
    )
    return completed.returncode == 0 and link.exists()


def _drop_junction(link: Path) -> None:
    try:
        if link.is_dir() and not link.is_symlink():
            os.rmdir(link)
        elif link.exists() or link.is_symlink():
            link.unlink()
    except OSError:
        pass


# ----------------------------------------------------------------- fixtures
@pytest.fixture(autouse=True)
def _env(monkeypatch, tmp_path_factory):
    sm._reset_failure_state()
    base = tmp_path_factory.mktemp("eureka_index_base")
    monkeypatch.setenv("EUREKA_INDEX_DIR", str(base))
    yield
    sm._reset_failure_state()


@pytest.fixture()
def root(tmp_path):
    _make_tree(tmp_path)
    return tmp_path


# -------------------------------------------------------------------- tests
def test_index_dir_outside_root_and_db_lands_there(root):
    mdir = Path(sm.index_root_dir(root))
    assert mdir.is_dir() is False  # 只解析，不建库
    assert not _is_within(mdir, root), (mdir, root)

    result = sm.query_paths(root)
    assert result["available"] is True, result
    assert (mdir / "manifest.db").is_file()
    # 被测仓库根内不得出现 manifest 或锁文件
    for name in ("manifest.db", "manifest.db.tmp", "manifest.lock"):
        assert not (root / name).exists()


def test_first_query_builds_full_entries(root):
    result = sm.query_paths(root)
    assert result["available"] is True, result
    assert result["source"] == "manifest"
    assert result["stale"] is False
    assert result["reason"] is None
    entries = result["entries"]
    assert isinstance(entries, list)

    rels = {entry["rel"] for entry in entries}
    assert rels == EXPECTED_RELS, rels

    for entry in entries:
        assert set(entry) == {"rel", "mtime_ns", "size", "is_dir"}
        assert "\\" not in entry["rel"]
        assert isinstance(entry["mtime_ns"], int)
        assert isinstance(entry["size"], int)
        assert isinstance(entry["is_dir"], bool)

    by_rel = {entry["rel"]: entry for entry in entries}
    for rel, is_dir in (
        ("src", True),
        ("src/pkg", True),
        ("src/app.py", False),
        ("node_modules", True),
    ):
        assert by_rel[rel]["is_dir"] == is_dir, rel

    stat_result = (root / "src" / "app.py").stat()
    assert by_rel["src/app.py"]["size"] == stat_result.st_size
    assert by_rel["src/app.py"]["mtime_ns"] == stat_result.st_mtime_ns

    # 表结构 + meta 关键字段落盘
    db_path = Path(sm.index_root_dir(root)) / "manifest.db"
    conn = sqlite3.connect(str(db_path))
    try:
        keys = {row[0] for row in conn.execute("SELECT key FROM meta")}
        assert {"schema_version", "root_realpath", "built_at", "builder_version"} <= keys
        cols = [row[1] for row in conn.execute("PRAGMA table_info(files)")]
        assert cols == ["path", "name", "mtime_ns", "size", "is_dir", "shard"]
    finally:
        conn.close()


def test_second_call_within_ttl_does_not_rebuild(root, monkeypatch):
    calls = {"n": 0}
    real_build = sm._build_manifest

    def counting(*args, **kwargs):
        calls["n"] += 1
        return real_build(*args, **kwargs)

    monkeypatch.setattr(sm, "_build_manifest", counting)

    first = sm.query_paths(root, ttl_s=1000.0)
    assert first["available"] is True and first["source"] == "manifest"
    second = sm.query_paths(root, ttl_s=1000.0)
    assert second["available"] is True and second["source"] == "manifest"
    assert second["stale"] is False
    assert calls["n"] == 1, calls


def test_expired_with_changes_rebuilds_and_reflects(root):
    first = sm.query_paths(root, ttl_s=1000.0)
    assert "src/new_file.py" not in {entry["rel"] for entry in first["entries"]}

    (root / "src" / "new_file.py").write_text("new = True\n", encoding="utf-8")

    # ttl=0 强制过期分支 -> stale=True 并重建
    result = sm.query_paths(root, ttl_s=0.0)
    assert result["stale"] is True, result
    assert result["available"] is True, result
    assert result["source"] == "manifest"
    rels = {entry["rel"] for entry in result["entries"]}
    assert "src/new_file.py" in rels


def test_enabled_false_is_disabled_without_building(root):
    mdir = Path(sm.index_root_dir(root))
    result = sm.query_paths(root, enabled=False)
    assert result["available"] is False
    assert result["source"] == "disabled"
    assert result["entries"] is None
    assert not (mdir / "manifest.db").exists()


def test_corrupt_db_falls_back_without_crash(root):
    built = sm.query_paths(root)
    assert built["available"] is True
    db_path = Path(sm.index_root_dir(root)) / "manifest.db"
    db_path.write_bytes(b"\x00\x01garbage-not-a-sqlite-db\xff")

    result = sm.query_paths(root)
    assert result["available"] is False, result
    assert result["source"] == "walk", result
    assert result["entries"] is None
    # 再次调用仍不得抛错
    again = sm.query_paths(root)
    assert again["available"] is False and again["entries"] is None


def test_env_index_inside_root_relocates(root, monkeypatch, tmp_path_factory):
    injected = root / "injected_index"
    monkeypatch.setenv("EUREKA_INDEX_DIR", str(injected))

    mdir = Path(sm.index_root_dir(root))
    assert not _is_within(mdir, root), (mdir, root)

    try:
        result = sm.query_paths(root)
        assert result["available"] is True, result
        assert (mdir / "manifest.db").is_file()
        # 注入到 root 内的 base 不得收到任何索引产物
        assert not (injected / "eureka").exists()
    finally:
        sm.invalidate(root)


def test_budget_exceeded_falls_back(root):
    # v2 分片：超预算分片被标记 over_budget，但已建 ok 分片会持久化（供子 base 用）；
    # 根级 query_paths 因「非全部 shard 就绪」返回 walk（available False）。
    result = sm.query_paths(root, max_files=2)
    assert result["available"] is False
    assert result["source"] == "walk"
    assert result["entries"] is None
    mdir = Path(sm.index_root_dir(root))
    assert not (mdir / "manifest.db.tmp").exists()  # 不留半成品临时库

    result_bytes = sm.query_paths(root, max_db_bytes=16)
    assert result_bytes["available"] is False
    assert result_bytes["source"] == "walk"


def test_lock_held_falls_back(root):
    mdir = Path(sm.index_root_dir(root))
    mdir.mkdir(parents=True, exist_ok=True)
    lock_path = mdir / "manifest.lock"
    lock_path.write_text("held", encoding="utf-8")
    try:
        result = sm.query_paths(root)
        assert result["available"] is False
        assert result["source"] == "walk"
        assert result["reason"] == "manifest_locked"
        assert not (mdir / "manifest.db").exists()
    finally:
        try:
            lock_path.unlink()
        except OSError:
            pass


def test_two_consecutive_failures_disable(root):
    first = sm.query_paths(root, max_files=1)
    assert first["source"] == "walk"
    second = sm.query_paths(root, max_files=1)
    assert second["source"] == "walk"

    # 已 disable：即便预算充足也直接 walk，不再尝试构建
    third = sm.query_paths(root)
    assert third["available"] is False
    assert third["source"] == "walk"
    assert third["reason"] == "manifest_disabled"

    sm._reset_failure_state()
    recovered = sm.query_paths(root)
    assert recovered["available"] is True and recovered["source"] == "manifest"


def test_junction_not_followed(root):
    outside = root.parent / (root.name + "_manifest_secret")
    outside.mkdir()
    link = root / "node_modules" / "link"
    try:
        (outside / "evil.txt").write_text("out_of_root\n", encoding="utf-8")
        if not _make_junction(link, outside):
            pytest.skip("无法创建目录 junction/symlink（权限或平台限制）")

        result = sm.query_paths(root)
        assert result["available"] is True, result
        rels = {entry["rel"] for entry in result["entries"]}
        assert "node_modules/link" not in rels
        assert not any(rel.startswith("node_modules/link/") for rel in rels)
    finally:
        _drop_junction(link)
        try:
            evil = outside / "evil.txt"
            if evil.exists():
                evil.unlink()
            outside.rmdir()
        except OSError:
            pass


# --------------------------------------------------------------- 红先证记录
# （RED，模块缺失时逐字摘要）
#   E   ModuleNotFoundError: No module named 'search_manifest'
#   ERROR test_search_manifest.py - ModuleNotFoundError: No module named 'search_manifest'
#   collected 0 items / 1 error
# （完整原文见回报；实现后转绿。）
