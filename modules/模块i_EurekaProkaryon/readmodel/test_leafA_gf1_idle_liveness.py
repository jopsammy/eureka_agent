"""叶A 续 · GF1 收紧红先证：``status=idle`` 携非空 liveness → 按 schema allOf 拒绝。

schema ``session_status_payload``：status=idle ⇒ liveness 必须 null。改前被接受（RED），
改后 ``PROJECTION_BAD_PAYLOAD``（GREEN）；``status=busy`` 仍允许 liveness。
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

from 模块i_EurekaProkaryon.readmodel.projector import (  # noqa: E402
    ProjectionError,
    ReadModelProjector,
)

_SID = "ses_leafA_gf1_idle"


def _ev(seq, etype, data, appended_at_ms):
    return {
        "event_id": f"evt_leafA_gf1_{seq}",
        "aggregate_id": _SID,
        "seq": int(seq),
        "type": etype,
        "data": data,
        "appended_at_ms": int(appended_at_ms),
    }


def _cleanup(db_path: str) -> None:
    for suffix in ("", "-wal", "-shm"):
        try:
            os.remove(db_path + suffix)
        except OSError:
            pass
    try:
        os.rmdir(os.path.dirname(db_path))
    except OSError:
        pass


def test_gf1_idle_with_liveness_rejected():
    tmpdir = tempfile.mkdtemp(prefix="leafA_gf1_idle_")
    db_path = os.path.join(tmpdir, "rm.db")
    projector = ReadModelProjector(db_path)
    try:
        projector.apply(_ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000))
        with pytest.raises(ProjectionError) as ei:
            projector.apply(_ev(1, "session.status",
                                {"sessionID": _SID, "status": "idle", "liveness": "active"}, 2000))
        assert ei.value.code == "PROJECTION_BAD_PAYLOAD", ei.value
    finally:
        projector.close()
        _cleanup(db_path)


def test_gf1_busy_with_liveness_allowed():
    tmpdir = tempfile.mkdtemp(prefix="leafA_gf1_busy_")
    db_path = os.path.join(tmpdir, "rm.db")
    projector = ReadModelProjector(db_path)
    try:
        projector.apply(_ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000))
        projector.apply(_ev(1, "session.status",
                            {"sessionID": _SID, "status": "busy", "liveness": "active"}, 2000))
        row = next(r for r in projector.snapshot()["rm_session"] if r["session_id"] == _SID)
        assert row["state"] == "busy", row
        assert row["lifecycle"] == "running", row
        assert row["liveness"] == "active", row
    finally:
        projector.close()
        _cleanup(db_path)
