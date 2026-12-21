"""模块17 #4 · projector 消费真实 `session.status`（红先证套件）。

对应契约：`20261212_模块17_波动非死亡_连接韧性架构.md` §八 #4 / §二 2.2 轴 B。

两跑制（同文件 RED+GREEN，确定性复算）：
- RED：模拟改前投影器（只认 `session.state_changed`，全库 0 条）→ 喂 `session.status` 后
  `rm_session.state` 冻结为 idle、`updated_at_ms` 停在其出生时刻（C3 缺陷）。
- GREEN：改后投影器消费 `session.status`（busy→running / idle→idle / reason 保留），
  `updated_at_ms` 随事件前进；`session.terminal` 仍独占终态；legacy `state_changed` 保留兼容。

时间墙：本文件纯 DB 操作（无进程/网络），由 session/conftest.py 兜底。
"""

from __future__ import annotations

import os
import sys
import tempfile

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # noqa: E402

_SID = "ses_mod17_readmodel"


def _ev(seq, etype, data, appended_at_ms):
    return {
        "event_id": f"evt_mod17_{seq}",
        "aggregate_id": _SID,
        "seq": int(seq),
        "type": etype,
        "data": data,
        "appended_at_ms": int(appended_at_ms),
    }


def _lifecycle_events():
    return [
        _ev(0, "session.created",
            {"agent": "eureka", "created_at_ms": 1000}, 1000),
        _ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000),
        _ev(2, "session.status",
            {"sessionID": _SID, "status": "idle", "reason": "lease_expired"}, 3000),
        _ev(3, "session.status", {"sessionID": _SID, "status": "busy"}, 4000),
        _ev(4, "session.terminal",
            {"reason": "interrupted", "terminal_seq": 4}, 5000),
    ]


class _LegacyProjector(ReadModelProjector):
    """模拟改前投影器：忽略 `session.status`（只认 legacy `session.state_changed`）。"""

    def _on_session_status(self, event):  # noqa: ANN001 - 反事实桩
        return None


def _session_row(projector: ReadModelProjector) -> dict:
    rows = projector.snapshot()["rm_session"]
    return next(row for row in rows if row["session_id"] == _SID)


def test_red_legacy_projector_freezes_state_and_updated_at():
    """RED：改前实现下 session.status 不被消费 → state/updated_at 冻结（C3）。"""
    tmpdir = tempfile.mkdtemp(prefix="mod17_proj_red_")
    db_path = os.path.join(tmpdir, "rm.db")
    projector = _LegacyProjector(db_path)
    try:
        # 只喂 created + 两条 status（不含 terminal），聚焦 C3「status 不被消费」缺陷。
        for event in _lifecycle_events()[:3]:
            projector.apply(event)
        row = _session_row(projector)
        assert row["state"] == "idle", row           # busy 未投影 → 冻结 idle
        assert int(row["version"]) == 0, row         # 无 version 前进
        assert int(row["updated_at_ms"]) == 1000, row  # 停在出生时刻（冻结）
    finally:
        projector.close()
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass


def test_green_projector_consumes_session_status():
    """GREEN：真实投影器消费 session.status → state/updated_at 前进、终态仍独占。"""
    tmpdir = tempfile.mkdtemp(prefix="mod17_proj_green_")
    db_path = os.path.join(tmpdir, "rm.db")
    projector = ReadModelProjector(db_path)
    try:
        events = _lifecycle_events()
        # 逐步投影，逐点断言真实生命周期。
        for event in events[:2]:
            projector.apply(event)
        row = _session_row(projector)
        assert row["state"] == "busy", row
        assert int(row["version"]) == 1 and int(row["updated_at_ms"]) == 2000, row

        projector.apply(events[2])  # status idle + reason=lease_expired（回收，非终态）
        row = _session_row(projector)
        assert row["state"] == "idle", row
        assert int(row["version"]) == 2 and int(row["updated_at_ms"]) == 3000, row
        # B1：回收不写终态。
        assert row["terminal_reason"] is None, row
        assert projector.snapshot()["rm_terminal"] == [], "lease 回收不得投影终态"

        projector.apply(events[3])  # 再次 busy
        projector.apply(events[4])  # terminal interrupted 独占终态
        row = _session_row(projector)
        assert row["state"] == "terminal", row
        assert row["terminal_reason"] == "interrupted", row
        assert int(row["updated_at_ms"]) == 5000, row
        terminals = projector.snapshot()["rm_terminal"]
        assert len(terminals) == 1 and terminals[0]["reason"] == "interrupted", terminals
    finally:
        projector.close()
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass


def test_legacy_state_changed_still_supported():
    """`session.state_changed`（全库 0 条 legacy）保留兼容，不被新处理器破坏。"""
    tmpdir = tempfile.mkdtemp(prefix="mod17_proj_legacy_")
    db_path = os.path.join(tmpdir, "rm.db")
    projector = ReadModelProjector(db_path)
    try:
        projector.apply(_ev(0, "session.created", {"agent": "eureka"}, 1000))
        projector.apply(_ev(1, "session.state_changed", {"state": "busy", "version": 1}, 2000))
        row = _session_row(projector)
        assert row["state"] == "busy" and int(row["version"]) == 1, row
        assert int(row["updated_at_ms"]) == 2000, row
    finally:
        projector.close()
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
