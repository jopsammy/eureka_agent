"""session.rewind · 内核撤回（撤回 user 消息及其后全部）执行面测试。

覆盖（W1 开发期验证）：
- 撤回边界（HTTP 200）+ 被删消息从 /message 消失；
- 模型上下文失效（``_model_messages`` 不含被删文本）+ 8 个执行态字段复位；
- 撤回后再次 prompt 不冲突（seq 续接）；
- busy 409 ``EUREKA_REWIND_BUSY``；目标非法 409 ``EUREKA_REWIND_FORBIDDEN_TARGET``；
  非法请求 400；会话不存在 404。

时间墙由 session/conftest.py 提供（单例 ≤30s / 整轮 ≤120s）。
"""

from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from test_execution import _create, _make_runtime, _request, _wait  # noqa: E402

from ids import new_message_id, new_session_id  # noqa: E402


@pytest.fixture
def fast_runtime():
    rt = _make_runtime(steps=2, step_ms=1)
    try:
        yield rt
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        rt.thread.join(timeout=5)


@pytest.fixture
def busy_runtime():
    rt = _make_runtime(steps=60, step_ms=10)
    try:
        yield rt
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        rt.thread.join(timeout=5)


def _events(rt, sid):
    return rt.event_port.events_for(sid)


def _terminals(rt, sid):
    return [row for row in _events(rt, sid) if row["type"] == "session.terminal"]


def _user_seq(rt, sid, message_id):
    for row in _events(rt, sid):
        if row["type"] == "message.user" and \
                (row.get("data") or {}).get("message_id") == message_id:
            return int(row["seq"])
    raise AssertionError("user message not found")


def _drive_turn(rt, sid, text, terminal_count):
    mid = new_message_id()
    status, body = _request(rt, "POST", f"/session/{sid}/prompt",
                            {"message_id": mid, "text": text, "delivery": "steer"})
    assert status == 202, (status, body)
    assert _wait(lambda: len(_terminals(rt, sid)) >= terminal_count, timeout=10), \
        "turn did not reach terminal"
    return mid


def test_rewind_boundary_context_and_reappend(fast_runtime):
    rt = fast_runtime
    sid = new_session_id()
    assert _create(rt, sid)[0] == 201
    m1 = _drive_turn(rt, sid, "hello-1", 1)
    m2 = _drive_turn(rt, sid, "hello-2", 2)

    before_seq = _user_seq(rt, sid, m2)
    total_before = len(_events(rt, sid))

    # 用 before_message_id 触发（执行面解析到 message.user.seq）
    status, body = _request(rt, "POST", f"/session/{sid}/rewind",
                            {"before_message_id": m2})
    assert status == 200, (status, body)
    assert body["ok"] is True
    assert body["session_id"] == sid
    assert body["before_seq"] == before_seq
    assert body["new_head_seq"] == before_seq - 1
    assert body["removed_events"] == total_before - before_seq

    # 事件表截断
    assert all(int(row["seq"]) < before_seq for row in _events(rt, sid))
    assert max(int(row["seq"]) for row in _events(rt, sid)) == before_seq - 1

    # /message：被删消息及其后不可见
    status, view = _request(rt, "GET", f"/session/{sid}/message?after_seq=-1&limit=50")
    assert status == 200
    texts = []
    for msg in view["messages"]:
        assert int(msg["seq"]) < before_seq
        for part in msg.get("parts") or []:
            texts.append(str((part.get("data") or {}).get("text") or ""))
        if isinstance(msg.get("content"), str):
            texts.append(msg["content"])
    joined = " ".join(texts)
    assert "hello-2" not in joined
    assert "hello-1" in joined

    # 模型上下文 + 8 字段复位
    sess = rt.service._sessions[sid]
    model_items = rt.service._model_messages(sess)
    model_text = " ".join(
        str(item.get("content")) for item in model_items if isinstance(item, dict))
    assert "hello-2" not in model_text
    assert sess.seq == before_seq - 1
    assert sess.expected_next_seq is None
    assert sess.active_message_id is None
    assert sess.assistant_message_id is None
    assert sess.messages_evicted_upto_seq == -1
    assert not sess.pending
    assert not sess.prompts
    assert sess.run_start_seq >= 0

    # 撤回后再次 prompt：seq 续接到 new_head+1，不冲突
    status, body = _request(rt, "POST", f"/session/{sid}/prompt",
                            {"message_id": new_message_id(), "text": "after",
                             "delivery": "steer"})
    assert status == 202, (status, body)
    assert body["admitted_seq"] == before_seq


def test_rewind_busy_is_409(busy_runtime):
    rt = busy_runtime
    sid = new_session_id()
    assert _create(rt, sid)[0] == 201
    busy_mid = new_message_id()
    status, body = _request(rt, "POST", f"/session/{sid}/prompt",
                            {"message_id": busy_mid, "text": "long", "delivery": "steer"})
    assert status == 202, (status, body)
    before_seq = _user_seq(rt, sid, busy_mid)
    status, body = _request(rt, "POST", f"/session/{sid}/rewind",
                            {"before_seq": before_seq})
    assert status == 409, (status, body)
    assert body["error"]["code"] == "EUREKA_REWIND_BUSY"


def test_rewind_forbidden_target_is_409(fast_runtime):
    rt = fast_runtime
    sid = new_session_id()
    assert _create(rt, sid)[0] == 201
    _drive_turn(rt, sid, "hello-x", 1)

    created_seq = int(_events(rt, sid)[0]["seq"])
    max_seq = max(int(row["seq"]) for row in _events(rt, sid))

    # <= session.created.seq
    status, body = _request(rt, "POST", f"/session/{sid}/rewind",
                            {"before_seq": created_seq})
    assert (status, body["error"]["code"]) == (409, "EUREKA_REWIND_FORBIDDEN_TARGET")
    # 越界
    status, body = _request(rt, "POST", f"/session/{sid}/rewind",
                            {"before_seq": max_seq + 5})
    assert (status, body["error"]["code"]) == (409, "EUREKA_REWIND_FORBIDDEN_TARGET")
    # 指向非 user 事件（first non-message.user seq）
    non_user = next(int(row["seq"]) for row in _events(rt, sid)
                    if row["type"] not in ("message.user", "session.created")
                    and int(row["seq"]) > created_seq)
    status, body = _request(rt, "POST", f"/session/{sid}/rewind",
                            {"before_seq": non_user})
    assert (status, body["error"]["code"]) == (409, "EUREKA_REWIND_FORBIDDEN_TARGET")


def test_rewind_invalid_request_is_400(fast_runtime):
    rt = fast_runtime
    sid = new_session_id()
    assert _create(rt, sid)[0] == 201
    # 两个都给 / 都不给
    status, body = _request(rt, "POST", f"/session/{sid}/rewind",
                            {"before_seq": 1, "before_message_id": "msg_x"})
    assert (status, body["error"]["code"]) == (400, "EUREKA_BAD_REQUEST")
    status, body = _request(rt, "POST", f"/session/{sid}/rewind", {})
    assert (status, body["error"]["code"]) == (400, "EUREKA_BAD_REQUEST")


def test_rewind_unknown_session_is_404(fast_runtime):
    rt = fast_runtime
    sid = new_session_id()
    status, body = _request(rt, "POST", f"/session/{sid}/rewind", {"before_seq": 1})
    assert status == 404, (status, body)
    assert body["error"]["code"] == "EUREKA_SESSION_NOT_FOUND"
