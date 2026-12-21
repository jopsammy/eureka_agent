"""C2 · 中断/终态收口：terminal 关闭仍 streaming 的 text/reasoning part。

事故：中断后 read model 的 text part 永久 ``streaming:true``，history API 原样返回，
消费方继续显示「正在输入」（2026-12-09）。本用例钉两条路径：

1. ``ReadModelProjector._on_terminal``：写 rm_terminal/rm_session 后，把该会话所有仍
   ``streaming==true`` 且 ``type∈{text,reasoning}`` 的 rm_part 行收口为
   ``streaming:false`` / ``aborted=(reason!='completed')`` / ``closed_by_terminal:true``，
   保留已累积文本；幂等（重复 terminal / 已闭合 part 不重复改）；已 ended part 不动。
2. ``ReadModelQuery.list_messages`` 读时防御归一：兼容「修复前已投影」的旧会话
   （rm_part 仍 streaming:true + terminal 已落），读面亦返回收口后的 part。

红先证：改前 terminal 后 rm_part / query 返回仍 ``streaming:true`` → 断言失败。
时间墙：pytest 默认；本文件确定性、零真实账本（直接 ``projector.apply``）。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import shutil

import pytest

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
_MODULES_DIR = os.path.join(_REPO_ROOT, "modules")
for _path in (_REPO_ROOT, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from modules.模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # noqa: E402
from modules.模块i_EurekaProkaryon.readmodel.query import ReadModelQuery  # noqa: E402

BASE_MS = 1_700_900_000_000
SID = "ses_c2_terminal00000000000001"


def _ev(seq: int, typ: str, data: dict) -> dict:
    return {
        "event_id": f"evt_{SID}_{seq}",
        "aggregate_id": SID,
        "seq": seq,
        "type": typ,
        "data": data,
        "appended_at_ms": BASE_MS + seq,
    }


def _stream_then_terminal(reason: str, *, partial_id: str = "prt_t1",
                          message_id: str = "msg_t1"):
    """session.created + streaming text part + terminal。"""
    return [
        _ev(0, "session.created", {"session_id": SID, "agent": "eureka",
                                   "created_at_ms": BASE_MS}),
        _ev(1, "part.text.started", {"message_id": message_id, "part_id": partial_id,
                                      "type": "text"}),
        _ev(2, "part.text.delta", {"message_id": message_id, "part_id": partial_id,
                                   "text": "Hello ", "index": 0}),
        _ev(3, "part.text.delta", {"message_id": message_id, "part_id": partial_id,
                                   "text": "world", "index": 1}),
        _ev(4, "session.terminal", {"session_id": SID, "reason": reason,
                                    "terminal_seq": 4}),
    ]


@pytest.fixture
def rm(tmp_path):
    db = str(tmp_path / "rm.db")
    projector = ReadModelProjector(db)
    query = ReadModelQuery(db)
    try:
        yield projector, query
    finally:
        query.close()
        projector.close()


def _part(projector, part_id: str) -> dict:
    row = projector.connection.execute(
        "SELECT type, data FROM rm_part WHERE part_id = ?", (part_id,)
    ).fetchone()
    assert row is not None, part_id
    return {"type": row["type"], "data": json.loads(row["data"])}


# ---------------------------------------------------------------------
# 1. interrupted → streaming 收口为 aborted
# ---------------------------------------------------------------------
def test_terminal_interrupted_closes_streaming_text_part(rm):
    projector, query = rm
    for event in _stream_then_terminal("interrupted"):
        assert projector.apply(event) == "applied"

    part = _part(projector, "prt_t1")
    assert part["type"] == "text"
    assert part["data"]["text"] == "Hello world", part  # 保留已累积文本
    assert part["data"]["streaming"] is False, part
    assert part["data"]["aborted"] is True, part
    assert part["data"]["closed_by_terminal"] is True, part

    page = query.list_messages(SID)
    got = page["messages"][0]["parts"][0]["data"]
    assert got["streaming"] is False and got["aborted"] is True, got
    assert got["text"] == "Hello world", got


# ---------------------------------------------------------------------
# 2. completed → streaming 收口但 aborted=False
# ---------------------------------------------------------------------
def test_terminal_completed_closes_part_without_aborted(rm):
    projector, _query = rm
    for event in _stream_then_terminal("completed"):
        assert projector.apply(event) == "applied"

    data = _part(projector, "prt_t1")["data"]
    assert data["streaming"] is False and data["aborted"] is False, data
    assert data["closed_by_terminal"] is True, data


# ---------------------------------------------------------------------
# 3. reasoning part 同样收口
# ---------------------------------------------------------------------
def test_terminal_closes_streaming_reasoning_part(rm):
    projector, _query = rm
    events = [
        _ev(0, "session.created", {"session_id": SID, "agent": "eureka",
                                   "created_at_ms": BASE_MS}),
        _ev(1, "part.reasoning.started", {"message_id": "msg_r1", "part_id": "prt_r1",
                                          "type": "reasoning"}),
        _ev(2, "part.reasoning.delta", {"message_id": "msg_r1", "part_id": "prt_r1",
                                        "text": "think", "index": 0}),
        _ev(3, "session.terminal", {"session_id": SID, "reason": "interrupted",
                                    "terminal_seq": 3}),
    ]
    for event in events:
        assert projector.apply(event) == "applied"

    part = _part(projector, "prt_r1")
    assert part["type"] == "reasoning"
    assert part["data"]["streaming"] is False and part["data"]["aborted"] is True, part
    assert part["data"]["closed_by_terminal"] is True, part
    assert part["data"]["text"] == "think", part


# ---------------------------------------------------------------------
# 4. 已 ended part 不被改动（不改非流式 / 已完成 part）
# ---------------------------------------------------------------------
def test_terminal_does_not_touch_ended_part(rm):
    projector, _query = rm
    events = [
        _ev(0, "session.created", {"session_id": SID, "agent": "eureka",
                                   "created_at_ms": BASE_MS}),
        _ev(1, "part.text.started", {"message_id": "msg_e1", "part_id": "prt_e1",
                                     "type": "text"}),
        _ev(2, "part.text.ended", {"message_id": "msg_e1", "part_id": "prt_e1",
                                   "type": "text", "text": "done", "chunks": 1}),
        _ev(3, "session.terminal", {"session_id": SID, "reason": "interrupted",
                                    "terminal_seq": 3}),
    ]
    for event in events:
        assert projector.apply(event) == "applied"

    data = _part(projector, "prt_e1")["data"]
    assert data["streaming"] is False and data.get("ended") is True, data
    # 终态收口只动仍 streaming 的行：已 ended 行不得追加终态收口标记。
    assert "closed_by_terminal" not in data, data
    assert "aborted" not in data, data


# ---------------------------------------------------------------------
# 5. 幂等：重复 terminal（同 seq）被跳过，收口结果不变
# ---------------------------------------------------------------------
def test_repeat_terminal_is_idempotent(rm):
    projector, _query = rm
    events = _stream_then_terminal("interrupted")
    for event in events:
        projector.apply(event)
    before = projector.snapshot()["rm_part"]
    # 同 seq 重放 → 乱序跳过，收口结果不重复变。
    assert projector.apply(events[-1]) == "skipped_out_of_order"
    assert projector.snapshot()["rm_part"] == before


# ---------------------------------------------------------------------
# 6. 修复前旧会话（rm_part 仍 streaming:true + terminal 已落）→ 读时归一
# ---------------------------------------------------------------------
def test_query_closes_legacy_streaming_part_at_read(rm):
    projector, query = rm
    for event in _stream_then_terminal("interrupted"):
        projector.apply(event)
    # 模拟「修复前已投影」：把已收口的行改回 streaming:true（无 closed_by_terminal）。
    legacy = {"text": "Hello world", "streaming": True, "deltas": 2}
    projector.connection.execute(
        "UPDATE rm_part SET data = ? WHERE part_id = ?",
        (json.dumps(legacy), "prt_t1"),
    )
    # 存储层仍是旧形（streaming:true）。
    assert _part(projector, "prt_t1")["data"]["streaming"] is True

    page = query.list_messages(SID)
    got = page["messages"][0]["parts"][0]["data"]
    # 读面防御归一：旧会话也收敛为 streaming:false / aborted:true / closed。
    assert got["streaming"] is False and got["aborted"] is True, got
    assert got["closed_by_terminal"] is True, got
    assert got["text"] == "Hello world", got


def test_query_keeps_streaming_part_open_for_non_terminal_session(rm):
    projector, query = rm
    events = [
        _ev(0, "session.created", {"session_id": SID, "agent": "eureka",
                                   "created_at_ms": BASE_MS}),
        _ev(1, "part.text.started", {"message_id": "msg_live", "part_id": "prt_live",
                                     "type": "text"}),
        _ev(2, "part.text.delta", {"message_id": "msg_live", "part_id": "prt_live",
                                   "text": "partial", "index": 0}),
    ]
    for event in events:
        projector.apply(event)

    page = query.list_messages(SID)
    got = page["messages"][0]["parts"][0]["data"]
    # 非终态会话：流式 part 保持开放（读面不得收口活动会话）。
    assert got["streaming"] is True, got
    assert "closed_by_terminal" not in got, got
