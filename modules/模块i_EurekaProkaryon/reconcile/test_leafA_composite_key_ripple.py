"""叶A 续接 · rm_terminal 复合键 ripple 红先证（reconcile / cold snapshot_diff + reconcile 快照排序）。

两跑制：改前 RED（多 run 行被 ``_pk`` 折叠为单键 → 漏检 / 顺序错乱）→ 改后 GREEN。
不覆盖已知既有的 ``rm_watermark`` 环境红（见续接��务登记），仅钉复合键 ripple 本身。
"""

from __future__ import annotations

import os
import sqlite3
import sys
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块i_EurekaProkaryon.reconcile.reconcile import (  # noqa: E402
    READMODEL_PRIMARY_KEYS,
    _rm_snapshot,
    snapshot_diff as reconcile_diff,
)
from 模块i_EurekaProkaryon.cold.replay import snapshot_diff as cold_diff  # noqa: E402

_DIFFS = (reconcile_diff, cold_diff)


def _multi_run_left():
    return {
        "rm_terminal": [
            {"session_id": "s", "run_id": 0, "reason": "interrupted", "terminal_seq": 2},
            {"session_id": "s", "run_id": 1, "reason": "completed", "terminal_seq": 5},
        ]
    }


def _right_missing_run0():
    return {
        "rm_terminal": [
            {"session_id": "s", "run_id": 1, "reason": "completed", "terminal_seq": 5},
        ]
    }


def test_multi_run_missing_row_detected_by_both_diffs():
    """旧 ``_pk`` 按 session_id 折叠两 run 行为一 → 漏报 run0 缺失；复合键后必须检出。"""
    for diff in _DIFFS:
        mism = diff(_multi_run_left(), _right_missing_run0())
        assert mism, (diff.__module__, "multi-run 行缺失未被检出")
        term = next(m for m in mism if m["table"] == "rm_terminal")
        assert term["missing_in_right"], (diff.__module__, term)
        assert any("0" in key for key in term["missing_in_right"]), (diff.__module__, term)


def test_single_run_unchanged_no_mismatch():
    """单 run（run=0）语义不变：同内容快照 diff 为空。"""
    one = {"rm_terminal": [
        {"session_id": "s", "run_id": 0, "reason": "completed", "terminal_seq": 4},
    ]}
    for diff in _DIFFS:
        assert diff(one, dict(one)) == [], diff.__module__


def _build_multi_run_rm_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE rm_terminal (
              session_id        TEXT NOT NULL,
              run_id            INTEGER NOT NULL DEFAULT 0,
              reason            TEXT NOT NULL,
              terminal_seq      INTEGER NOT NULL,
              terminal_event_id TEXT NOT NULL,
              interrupt_id      TEXT,
              final_message_id  TEXT,
              PRIMARY KEY (session_id, run_id)
            );
            """
        )
        # 逆序插入，验证 ORDER BY (session_id, run_id) 而非插入序。
        conn.executemany(
            "INSERT INTO rm_terminal (session_id, run_id, reason, terminal_seq,"
            " terminal_event_id) VALUES (?, ?, ?, ?, ?)",
            [
                ("s", 1, "completed", 5, "evt_t1"),
                ("s", 0, "interrupted", 2, "evt_t0"),
            ],
        )
        conn.commit()
    finally:
        conn.close()


def test_reconcile_rm_snapshot_composite_order():
    """``READMODEL_PRIMARY_KEYS`` 复合 + ``_rm_snapshot`` 按 (session_id, run_id) 确定性排序。"""
    assert READMODEL_PRIMARY_KEYS["rm_terminal"] == "session_id, run_id"
    root = tempfile.mkdtemp(prefix="leafA_ripple_")
    db_path = os.path.join(root, "rm.db")
    try:
        _build_multi_run_rm_db(db_path)
        snap = _rm_snapshot(db_path)
        assert snap is not None
        rows = snap["rm_terminal"]
        assert [(r["session_id"], r["run_id"]) for r in rows] == [("s", 0), ("s", 1)], rows
    finally:
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass
        try:
            os.rmdir(root)
        except OSError:
            pass
