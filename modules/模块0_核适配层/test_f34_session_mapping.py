# -*- coding: utf-8 -*-
"""f34 核 id → Cherry 会话 id 只读映射单测（通道 A，不触真实核/dev/桥）。"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import sys
from pathlib import Path

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_session_mapping as mapping  # noqa: E402


def make_db(path: Path, rows, *, create_table: bool = True) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path))
    try:
        if create_table:
            con.execute(
                "CREATE TABLE sessions ("
                "id TEXT PRIMARY KEY NOT NULL, "
                "agent_session_id TEXT DEFAULT '', "
                "parent_session_id TEXT, "
                "updated_at TEXT)"
            )
        for cherry_id, kernel_id, parent_id in rows:
            con.execute(
                "INSERT INTO sessions (id, agent_session_id, parent_session_id, updated_at) "
                "VALUES (?, ?, ?, ?)",
                (cherry_id, kernel_id, parent_id, "2026-11-03T00:00:00.000Z"),
            )
        con.commit()
    finally:
        con.close()
    return path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_mapping_hit_child_and_parent(tmp_path):
    db = make_db(
        tmp_path / "agents.db",
        [("session_child", "ses_child", "session_parent")],
    )
    resolution = mapping.SessionMapper([str(db)]).resolve("ses_child")
    assert resolution.ok is True
    assert resolution.mapping is not None
    assert resolution.mapping.cherry_session_id == "session_child"
    assert resolution.mapping.cherry_parent_session_id == "session_parent"
    assert resolution.source_path == str(db)
    assert resolution.mapping.to_dict()["mappingSource"] == mapping.MAPPING_SOURCE


def test_mapping_root_has_no_parent(tmp_path):
    db = make_db(tmp_path / "agents.db", [("session_root", "ses_root", None)])
    resolution = mapping.SessionMapper([str(db)]).resolve("ses_root")
    assert resolution.ok is True
    assert resolution.mapping is not None
    assert resolution.mapping.cherry_parent_session_id is None


def test_mapping_miss_is_none_and_registered(tmp_path):
    db = make_db(tmp_path / "agents.db", [("session_a", "ses_a", None)])
    resolution = mapping.SessionMapper([str(db)]).resolve("ses_absent")
    assert resolution.ok is False
    assert resolution.mapping is None
    assert resolution.reason == mapping.REASON_NOT_FOUND


def test_mapping_invalid_kernel_id_not_guessed(tmp_path):
    db = make_db(tmp_path / "agents.db", [("session_a", "ses_a", None)])
    mapper = mapping.SessionMapper([str(db)])
    for bad in ("", None, "session_a", " ses_a x", "ses_"):
        resolution = mapper.resolve(bad)
        assert resolution.ok is False
        assert resolution.reason == mapping.REASON_INVALID_KERNEL_ID
        assert resolution.mapping is None


def test_mapping_no_source(tmp_path):
    resolution = mapping.SessionMapper([]).resolve("ses_anything")
    assert resolution.ok is False
    assert resolution.reason == mapping.REASON_NO_SOURCE


def test_mapping_missing_db_file_is_no_source(tmp_path):
    resolution = mapping.SessionMapper([str(tmp_path / "absent.db")]).resolve("ses_a")
    assert resolution.ok is False
    assert resolution.reason == mapping.REASON_NO_SOURCE


def test_mapping_ambiguous_returns_none(tmp_path):
    db = make_db(
        tmp_path / "agents.db",
        [
            ("session_one", "ses_dup", None),
            ("session_two", "ses_dup", None),
        ],
    )
    resolution = mapping.SessionMapper([str(db)]).resolve("ses_dup")
    assert resolution.ok is False
    assert resolution.mapping is None
    assert resolution.reason == mapping.REASON_AMBIGUOUS


def test_mapping_rejects_kernel_or_garbage_parent(tmp_path):
    db = make_db(
        tmp_path / "agents.db",
        [
            ("session_child", "ses_child", "ses_parent_kernel"),
            ("session_child2", "ses_child2", "junk-parent"),
        ],
    )
    mapper = mapping.SessionMapper([str(db)])
    for kernel_id in ("ses_child", "ses_child2"):
        resolution = mapper.resolve(kernel_id)
        assert resolution.ok is True
        assert resolution.mapping is not None
        assert resolution.mapping.cherry_parent_session_id is None
        assert resolution.mapping.parent_rejected is True


def test_mapping_skips_invalid_cherry_rows(tmp_path):
    db = make_db(tmp_path / "agents.db", [("ses_not_cherry", "ses_k", None)])
    resolution = mapping.SessionMapper([str(db)]).resolve("ses_k")
    assert resolution.ok is False
    assert resolution.reason == mapping.REASON_NOT_FOUND


def test_mapping_db_without_sessions_table_is_db_error(tmp_path):
    db = make_db(tmp_path / "agents.db", [], create_table=False)
    resolution = mapping.SessionMapper([str(db)]).resolve("ses_a")
    assert resolution.ok is False
    assert resolution.reason == mapping.REASON_DB_ERROR
    assert resolution.source_path == str(db)


def test_mapping_is_read_only(tmp_path):
    db = make_db(tmp_path / "agents.db", [("session_a", "ses_a", None)])
    before = sha256(db)
    mapper = mapping.SessionMapper([str(db)])
    assert mapper.resolve("ses_a").ok is True
    assert mapper.resolve("ses_absent").ok is False
    assert sha256(db) == before
    con = sqlite3.connect("file:%s?mode=ro" % str(db).replace("\\", "/"), uri=True)
    try:
        assert con.execute("PRAGMA query_only").fetchone() is not None
    finally:
        con.close()


def test_mapping_positive_cache_and_clear(tmp_path):
    db = make_db(tmp_path / "agents.db", [("session_a", "ses_a", None)])
    mapper = mapping.SessionMapper([str(db)])
    assert mapper.resolve("ses_a").ok is True
    os.remove(db)
    assert mapper.resolve("ses_a").ok is True, "正缓存应命中（不因库暂时不可读而伪造失败）"
    mapper.clear_cache()
    assert mapper.resolve("ses_a").ok is False


def test_mapping_miss_cache_ttl(tmp_path):
    clock = {"now": 100.0}
    db = make_db(tmp_path / "agents.db", [("session_a", "ses_a", None)])
    mapper = mapping.SessionMapper(
        [str(db)], miss_ttl_s=5.0, clock=lambda: clock["now"]
    )
    assert mapper.resolve("ses_late").ok is False
    make_db(
        tmp_path / "agents.db",
        [("session_late", "ses_late", None)],
        create_table=False,
    )
    assert mapper.resolve("ses_late").ok is False, "TTL 内负缓存应生效"
    clock["now"] += 6.0
    assert mapper.resolve("ses_late").ok is True, "TTL 过期后应重新查询"


def test_mapping_accepts_instance_directory(tmp_path):
    instance = tmp_path / "dev-99"
    db = make_db(instance / "userData" / "Data" / "agents.db", [("session_a", "ses_a", None)])
    resolution = mapping.SessionMapper([str(instance)]).resolve("ses_a")
    assert resolution.ok is True
    assert resolution.mapping is not None
    assert resolution.source_path == str(db)


def test_discovery_uses_env_and_instance_tree(tmp_path, monkeypatch):
    env_db = make_db(tmp_path / "env" / "agents.db", [("session_env", "ses_env", None)])
    tree_db = make_db(
        tmp_path / "runtime" / "instances" / "dev-7" / "userData" / "Data" / "agents.db",
        [("session_tree", "ses_tree", None)],
    )
    monkeypatch.setenv(mapping.AGENTS_DB_ENV, str(env_db))
    paths = mapping.discover_agents_db_paths(str(tmp_path))
    assert str(env_db) in paths
    assert str(tree_db) in paths


def test_discovery_bounded(tmp_path):
    for index in range(3):
        make_db(
            tmp_path
            / "runtime"
            / "instances"
            / ("dev-%d" % index)
            / "userData"
            / "Data"
            / "agents.db",
            [("session_%d" % index, "ses_%d" % index, None)],
        )
    paths = mapping.discover_agents_db_paths(str(tmp_path), max_candidates=2)
    assert len(paths) == 2


def test_resolution_to_dict_is_json_ready(tmp_path):
    db = make_db(tmp_path / "agents.db", [("session_a", "ses_a", None)])
    payload = mapping.SessionMapper([str(db)]).resolve("ses_a").to_dict()
    assert payload["ok"] is True
    assert payload["mapping"]["cherrySessionId"] == "session_a"
    assert payload["mapping"]["kernelSessionId"] == "ses_a"


def test_mapping_cross_db_conflict_is_ambiguous(tmp_path):
    db_a = make_db(tmp_path / "a" / "agents.db", [("session_a", "ses_dup", None)])
    db_b = make_db(tmp_path / "b" / "agents.db", [("session_b", "ses_dup", None)])
    resolution = mapping.SessionMapper([str(db_a), str(db_b)]).resolve("ses_dup")
    assert resolution.ok is False
    assert resolution.mapping is None
    assert resolution.reason == mapping.REASON_AMBIGUOUS
    assert resolution.candidates_checked == 2


def test_mapping_cross_db_same_row_is_not_ambiguous(tmp_path):
    db_a = make_db(tmp_path / "a" / "agents.db", [("session_a", "ses_a", None)])
    db_b = make_db(tmp_path / "b" / "agents.db", [("session_a", "ses_a", None)])
    resolution = mapping.SessionMapper([str(db_a), str(db_b)]).resolve("ses_a")
    assert resolution.ok is True
    assert resolution.mapping is not None
    assert resolution.mapping.cherry_session_id == "session_a"


def test_mapper_warn_only_on_db_error(tmp_path):
    warnings = []
    db = make_db(tmp_path / "agents.db", [], create_table=False)
    mapper = mapping.SessionMapper([str(db)], warn=warnings.append)
    mapper.resolve("ses_a")
    mapper.resolve("ses_a")
    assert len(warnings) == 1, "同一 DB 错误只 WARN 一次（有界）"
