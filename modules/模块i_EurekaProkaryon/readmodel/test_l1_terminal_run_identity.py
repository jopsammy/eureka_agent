"""L1/B′ 红先证：读模型按"当前 run"归属终态（生产真实形态：终态不带 run 身份）。

变更档：.trae/documents/20261214_模块17_会话终态run维与UI复活一致性.md

背景（2026-12-14，ses_slf…）：真相库 `event/store.py:699-717` 已有 canonical run 身份 =
**边界制**（`run_start_seq` = 上一个 `session.terminal` 的 seq，每 run 恰一次，`event_run_terminal`
唯一）。读模型严格按 seq 顺序投影，故"终态到达时的当前 run"就是它所属的 run。

期望（B′）：
  - run1 终态**不带任何 run 身份**（生产真实事件）⇒ 归**当前 run**并锁存（修前被当 run0 丢弃 = RED）；
  - 显式携 `run_id` 且 != 当前 run ⇒ 隔离表（防迟到/错归）+ 水位照推；
  - 显式携 `run_id` == 当前 run ⇒ 正常锁存。
"""

from __future__ import annotations

import os
import sys
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # noqa: E402

_SID = "ses_l1_run_identity"


def _ev(seq, etype, data, appended_at_ms):
    return {
        "event_id": f"evt_l1_{seq}",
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


def _seed_run1(projector: ReadModelProjector) -> None:
    """run0 终态锁存 → user 消息开 run1 → busy。"""
    projector.apply(_ev(0, "session.created", {"agent": "eureka", "created_at_ms": 1000}, 1000))
    projector.apply(_ev(1, "session.status", {"sessionID": _SID, "status": "busy"}, 2000))
    projector.apply(_ev(2, "session.terminal",
                        {"reason": "interrupted", "resumable": True,
                         "final_message_id": "msg_r0"}, 3000))
    projector.apply(_ev(3, "message.user",
                        {"message_id": "msg_run1_opener", "role": "user", "text": "[中断] 继续"},
                        4000))
    projector.apply(_ev(4, "session.status", {"sessionID": _SID, "status": "busy"}, 5000))


def _row(projector):
    return next(r for r in projector.snapshot()["rm_session"] if r["session_id"] == _SID)


def test_run1_terminal_without_identity_is_applied():
    """生产真实形态：run1 终态不带 run 身份 ⇒ 归当前 run 并锁存（修前丢弃 = RED）。"""
    tmpdir = tempfile.mkdtemp(prefix="l1_bprime_apply_")
    db_path = os.path.join(tmpdir, "rm.db")
    projector = ReadModelProjector(db_path)
    try:
        _seed_run1(projector)
        assert int(_row(projector)["run_id"]) == 1, _row(projector)

        projector.apply(_ev(5, "session.terminal",
                            {"reason": "completed", "resumable": None,
                             "final_message_id": "msg_r1"}, 6000))

        cur = _row(projector)
        assert cur["state"] == "terminal", f"run1 终态必须锁存当前 run：{cur}"
        assert cur["lifecycle"] == "completed", cur
        assert int(cur["terminal_locked"]) == 1, cur
    finally:
        projector.close()
        _cleanup(db_path)


def test_run1_terminal_explicit_mismatched_run_id_is_quarantined():
    """显式 run_id=0 而当前 run=1 ⇒ 隔离（不静默丢），且水位照推（不回滚免毒丸）。"""
    tmpdir = tempfile.mkdtemp(prefix="l1_bprime_quar_")
    db_path = os.path.join(tmpdir, "rm.db")
    projector = ReadModelProjector(db_path)
    try:
        _seed_run1(projector)
        before_wm = next(r for r in projector.snapshot()["rm_watermark"]
                         if r["aggregate_id"] == _SID)

        projector.apply(_ev(5, "session.terminal",
                            {"reason": "interrupted", "run_id": 0,
                             "final_message_id": "msg_stale"}, 6000))

        snap = projector.snapshot()
        after_wm = next(r for r in snap["rm_watermark"] if r["aggregate_id"] == _SID)
        assert int(after_wm["projected_seq"]) > int(before_wm["projected_seq"]), (before_wm, after_wm)
        # 当前 run 不被旧 run 终态误锁
        cur = next(r for r in snap["rm_session"] if r["session_id"] == _SID)
        assert cur["state"] == "busy", f"旧 run 显式终态不得锁当前 run：{cur}"
        q = snap.get("rm_terminal_quarantine")
        assert q is not None and any(r.get("session_id") == _SID for r in q), q
    finally:
        projector.close()
        _cleanup(db_path)


def test_run1_terminal_explicit_current_run_id_is_applied():
    """显式 run_id == 当前 run ⇒ 正常锁存。"""
    tmpdir = tempfile.mkdtemp(prefix="l1_bprime_explicit_")
    db_path = os.path.join(tmpdir, "rm.db")
    projector = ReadModelProjector(db_path)
    try:
        _seed_run1(projector)
        projector.apply(_ev(5, "session.terminal",
                            {"reason": "completed", "run_id": 1,
                             "final_message_id": "msg_r1b"}, 6000))
        cur = _row(projector)
        assert cur["state"] == "terminal" and cur["lifecycle"] == "completed", cur
    finally:
        projector.close()
        _cleanup(db_path)
