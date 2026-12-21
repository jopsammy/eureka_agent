"""Leaf K · readmodel part/message order contract (RED -> GREEN).

2026-12-18 TUI 渲染错位与历史顺序修复（K2 内核侧）。

缺陷（RED）：
1. ``projector._upsert_part`` 冲突更新覆盖 ``seq = excluded.seq``：流式 part 的每次
   增量更新都把排序位置推到最新事件 seq，``query.list_parts`` 按 seq 排序后顺序错乱
   （文字 part 被推到 tool_call / tool_result 之后）。
2. ``projector._on_message_created`` / ``_on_conversation_message`` 冲突更新同样覆盖
   ``seq`` / ``created_at_ms``：流式 assistant 先经 ``_ensure_message_stub`` 建骨架，
   晚到的 ``message.assistant`` 把 seq 改到轮末事件 seq；若期间有别的消息事件（排队
   user 消息）落在两者之间，消息顺序被颠倒。
3. 存量库兼容：旧库已有被覆盖的 rm_part.seq；读面应以稳定首次创建序（SQLite rowid）
   尽量恢复 parts 顺序。

修复后期望（GREEN）：
- 消息内 parts 按首次创建序返回（新库 = 首事件 seq 升序；存量库 = 插入 rowid 升序）；
- 消息按内核消息创建 seq 升序返回；重复 upsert 不改变首次创建 seq / created_at_ms；
- 既有 ``after_seq`` 分页与 seq 升序契约不破坏。
"""

from __future__ import annotations

import os
import sqlite3
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_REPO_ROOT = os.path.dirname(_MODULE_DIR)
for _path in (_REPO_ROOT, os.path.dirname(_REPO_ROOT)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from modules.模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # noqa: E402
from modules.模块i_EurekaProkaryon.readmodel.query import ReadModelQuery  # noqa: E402

BASE_MS = 1_700_912_345_000
SID = "ses_leafK_part_order_0001"


def _ev(seq: int, typ: str, data: dict, *, appended: int | None = None) -> dict:
    return {
        "event_id": f"evt_{SID}_{seq}",
        "aggregate_id": SID,
        "seq": int(seq),
        "type": typ,
        "data": data,
        "appended_at_ms": BASE_MS + seq if appended is None else int(appended),
    }


def _session_created() -> dict:
    return _ev(0, "session.created", {"session_id": SID, "agent": "eureka",
                                     "created_at_ms": BASE_MS})


def test_streaming_part_updates_keep_first_creation_order(tmp_path):
    """流式 text part 更新不得改变排序位置；parts 按首次创建序返回。"""
    db = str(tmp_path / "rm.db")
    projector = ReadModelProjector(db)
    try:
        mid = "msg_assistant_1"
        events = [
            _session_created(),
            _ev(1, "message.user", {"message_id": "msg_user_1", "role": "user",
                                    "text": "hi"}),
            _ev(2, "message.assistant", {"message_id": mid, "role": "assistant",
                                         "text": ""}),
            _ev(3, "part.text.started", {"message_id": mid, "part_id": "p_text",
                                         "type": "text"}),
            _ev(4, "tool.call", {"message_id": mid, "tool_call_id": "call_1",
                                 "name": "f701_echo", "arguments": "{}"}),
            _ev(5, "tool.result", {"message_id": mid, "tool_call_id": "call_1",
                                   "name": "f701_echo", "ok": True,
                                   "content": {"text": "ok"}, "error_code": None}),
            _ev(6, "part.text.delta", {"message_id": mid, "part_id": "p_text",
                                       "text": "hel", "index": 0}),
            _ev(7, "part.text.ended", {"message_id": mid, "part_id": "p_text",
                                       "type": "text", "text": "hello", "chunks": 1}),
            _ev(8, "part.text", {"message_id": mid, "part_id": "p_tail",
                                 "type": "text", "text": "tail"}),
        ]
        for event in events:
            assert projector.apply(event) == "applied"
    finally:
        projector.close()

    query = ReadModelQuery(db)
    try:
        parts = query.list_parts(mid)
    finally:
        query.close()

    assert [p["part_id"] for p in parts] == [
        "p_text", f"{mid}:tool_call:call_1", f"{mid}:tool_result:call_1", "p_tail"
    ], "parts 必须按首次创建序返回（text 不得因流式更新被推到 tools 之后）"
    assert [p["seq"] for p in parts] == [3, 4, 5, 8], "冲突更新不得改写首次创建 seq"
    assert parts[0]["data"]["text"] == "hello"
    assert parts[0]["data"]["ended"] is True


def test_streaming_message_stub_upsert_keeps_creation_seq_and_order(tmp_path):
    """流式 assistant 骨架被 message.assistant 合并后仍保持首次创建 seq/顺序。"""
    db = str(tmp_path / "rm.db")
    projector = ReadModelProjector(db)
    try:
        a_mid = "msg_a1"
        events = [
            _session_created(),
            _ev(1, "message.user", {"message_id": "msg_u1", "role": "user",
                                    "text": "one"}, appended=BASE_MS + 1),
            _ev(2, "part.text.started", {"message_id": a_mid, "part_id": "p_a1",
                                         "type": "text"}, appended=BASE_MS + 2),
            _ev(3, "part.text.delta", {"message_id": a_mid, "part_id": "p_a1",
                                       "text": "a", "index": 0}, appended=BASE_MS + 3),
            # 流式期间排队的 user 消息先落账（内核 pending 队列语义）
            _ev(4, "message.user", {"message_id": "msg_u2", "role": "user",
                                    "text": "two"}, appended=BASE_MS + 4),
            _ev(5, "part.text.delta", {"message_id": a_mid, "part_id": "p_a1",
                                       "text": "b", "index": 1}, appended=BASE_MS + 5),
            _ev(6, "message.assistant", {"message_id": a_mid, "role": "assistant",
                                         "text": "ab",
                                         "created_at_ms": BASE_MS + 6},
                appended=BASE_MS + 6),
        ]
        for event in events:
            assert projector.apply(event) == "applied"
    finally:
        projector.close()

    query = ReadModelQuery(db)
    try:
        page = query.list_messages(SID)
    finally:
        query.close()

    messages = page["messages"]
    assert [m["message_id"] for m in messages] == ["msg_u1", a_mid, "msg_u2"], (
        "消息按创建顺序：assistant 不得因轮末 message.assistant 跳过/排到后到 user 之后"
    )
    assistant = messages[1]
    assert assistant["seq"] == 2, "message.assistant 合并不得改写首次创建 seq"
    assert assistant["created_at_ms"] == BASE_MS + 2, (
        "message.assistant 合并不得改写首次创建 created_at_ms"
    )
    assert assistant["content"] == "ab"
    assert [p["part_id"] for p in assistant["parts"]] == ["p_a1"]
    assert assistant["parts"][0]["seq"] == 2
    assert assistant["parts"][0]["data"]["text"] == "ab"


def test_message_created_replay_preserves_first_seq_and_created(tmp_path):
    """legacy message.created 重复投影不得改写首次 seq / created_at_ms。"""
    db = str(tmp_path / "rm.db")
    projector = ReadModelProjector(db)
    try:
        events = [
            _session_created(),
            _ev(1, "message.created", {"message_id": "msg_legacy", "role": "user",
                                       "seq": 0, "created_at_ms": BASE_MS + 10}),
            _ev(2, "message.created", {"message_id": "msg_legacy", "role": "user",
                                       "seq": 5, "created_at_ms": BASE_MS + 99}),
        ]
        for event in events:
            assert projector.apply(event) == "applied"
    finally:
        projector.close()

    query = ReadModelQuery(db)
    try:
        page = query.list_messages(SID)
    finally:
        query.close()

    assert len(page["messages"]) == 1
    assert page["messages"][0]["seq"] == 0
    assert page["messages"][0]["created_at_ms"] == BASE_MS + 10


def test_legacy_overwritten_seq_parts_order_recovers_via_rowid(tmp_path):
    """存量库：旧库 rm_part.seq 已被更新覆盖，读面仍按首次插入/创建序返回。"""
    db = str(tmp_path / "rm_legacy.db")
    projector = ReadModelProjector(db)
    projector.close()

    conn = sqlite3.connect(db)
    try:
        conn.execute(
            "INSERT INTO rm_session (session_id, state, version, seq, agent,"
            " created_at_ms, updated_at_ms) VALUES (?, 'idle', 0, -1, NULL, ?, ?)",
            (SID, BASE_MS, BASE_MS),
        )
        conn.execute(
            "INSERT INTO rm_message (message_id, session_id, role, seq, created_at_ms)"
            " VALUES (?, ?, 'assistant', 5, ?)",
            ("msg_old", SID, BASE_MS + 5),
        )
        # 插入顺序 = 首次创建序（text -> tool_call -> tool_result）；
        # seq 列为旧缺陷覆盖后的值（text 被推到最大）。
        conn.execute(
            "INSERT INTO rm_part (part_id, message_id, session_id, seq, type, data)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            ("p_text", "msg_old", SID, 70, "text",
             '{"text":"old streaming"}'),
        )
        conn.execute(
            "INSERT INTO rm_part (part_id, message_id, session_id, seq, type, data)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            ("p_call", "msg_old", SID, 60, "tool_call",
             '{"name":"f701_echo","arguments":"{}","tool_call_id":"c1"}'),
        )
        conn.execute(
            "INSERT INTO rm_part (part_id, message_id, session_id, seq, type, data)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            ("p_result", "msg_old", SID, 65, "tool_result",
             '{"ok":true,"content":{"text":"ok"},"tool_call_id":"c1"}'),
        )
        conn.commit()
    finally:
        conn.close()

    query = ReadModelQuery(db)
    try:
        parts = query.list_parts("msg_old")
    finally:
        query.close()

    assert [p["part_id"] for p in parts] == ["p_text", "p_call", "p_result"], (
        "存量库须按稳定 rowid/首次创建序恢复 parts 顺序"
    )


def test_legacy_message_seq_pagination_contract_unchanged(tmp_path):
    """存量消息读面仍保持 seq 升序 + after_seq 分页契约（不破坏既有读面）。"""
    db = str(tmp_path / "rm_legacy_msg.db")
    projector = ReadModelProjector(db)
    projector.close()

    conn = sqlite3.connect(db)
    try:
        conn.execute(
            "INSERT INTO rm_session (session_id, state, version, seq, agent,"
            " created_at_ms, updated_at_ms) VALUES (?, 'idle', 0, 5, NULL, ?, ?)",
            (SID, BASE_MS, BASE_MS),
        )
        conn.executemany(
            "INSERT INTO rm_message (message_id, session_id, role, seq, created_at_ms)"
            " VALUES (?, ?, ?, ?, ?)",
            [
                ("m1", SID, "user", 0, BASE_MS + 1),
                ("m2", SID, "assistant", 5, BASE_MS + 5),
            ],
        )
        conn.commit()
    finally:
        conn.close()

    query = ReadModelQuery(db)
    try:
        page1 = query.list_messages(SID, limit=1)
        assert [m["message_id"] for m in page1["messages"]] == ["m1"]
        assert page1["next_cursor"] == 0
        page2 = query.list_messages(SID, after_seq=page1["next_cursor"], limit=1)
        assert [m["message_id"] for m in page2["messages"]] == ["m2"]
        assert page2["next_cursor"] == 5
        page3 = query.list_messages(SID, after_seq=page2["next_cursor"], limit=1)
        assert page3["messages"] == []
        assert page3["next_cursor"] is None
    finally:
        query.close()
