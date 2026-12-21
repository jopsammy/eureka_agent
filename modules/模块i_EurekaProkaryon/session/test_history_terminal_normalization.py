"""C2（第二路径）· ``execution.messages()`` 读时防御归一。

事故会话里持久化的 ``streaming:true`` 落在 read model（``rm_part``），由
``readmodel/query.py`` 路径收口（见 ``readmodel/test_terminal_closes_streaming_parts.py``）。
本文件钉 ``ExecutionService.messages()``（hot-window / durable 事件投影路径）在 session
已 terminal 时对残留 streaming 片的**防御性归一**：

- 仍 ``streaming:true`` 的 text/reasoning part → ``streaming:false`` /
  ``aborted=(terminal_reason!='completed')`` / ``closed_by_terminal:true``，保留已累积文本；
- 非 terminal 会话保持开放（不得收口活动会话）。

诚实边界：当前 hot-window / durable 投影的 part 形状从不写 ``streaming:true``（见
``execution._project_history_nodes`` 与 ``_update_assistant_part_text_locked``），故本守卫
对真实数据形状是**防御性 no-op**；此处用构造 part 直接验证守卫逻辑本身（冻结契约 C2 要求）。

红先证：把 ``_close_streaming_history_node`` 置为恒等 → 注入的 streaming 片保持 true →
正向断言失败（RED）；恢复后通过（GREEN）。
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
for _path in (_HERE, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import test_tool_call_phase_progress as T  # noqa: E402
from execution import MessageNode, _TERMINAL  # noqa: E402


def _inject_streaming_node(service, sid, *, role="assistant", part_type="text",
                           text="partial"):
    from ids import new_message_id

    sess = service._get(sid)
    mid = new_message_id()
    sess.messages.append(MessageNode(
        message_id=mid, role=role, seq=100, created_at_ms=1,
        parts=[{"part_id": "prt_stream", "type": part_type,
                "data": {"text": text, "streaming": True}}]))
    return sess, mid


def _mark_terminal(sess, reason):
    sess.state = _TERMINAL
    sess.terminal_reason = reason


def _find_node(page, mid):
    return next(m for m in page["messages"] if m["message_id"] == mid)


def _service_with_streaming_part(*, part_type="text"):
    runner = T._ToolCallsOnlyRunner()
    service, _port = T._make_service(runner, delta_sink=True)
    sid = T._create_session(service)
    sess, mid = _inject_streaming_node(service, sid, part_type=part_type)
    return service, sid, sess, mid


def test_messages_closes_streaming_part_on_terminal_interrupted():
    service, sid, sess, mid = _service_with_streaming_part()
    _mark_terminal(sess, "interrupted")
    node = _find_node(service.messages(sid, -1, 200), mid)
    data = node["parts"][0]["data"]
    assert data["streaming"] is False, data
    assert data["aborted"] is True, data
    assert data["closed_by_terminal"] is True, data
    assert data["text"] == "partial", data  # 保留已累积文本


def test_messages_completed_terminal_not_aborted():
    service, sid, sess, mid = _service_with_streaming_part()
    _mark_terminal(sess, "completed")
    node = _find_node(service.messages(sid, -1, 200), mid)
    data = node["parts"][0]["data"]
    assert data["streaming"] is False, data
    assert data["aborted"] is False, data
    assert data["closed_by_terminal"] is True, data


def test_messages_closes_streaming_reasoning_part_on_terminal():
    service, sid, sess, mid = _service_with_streaming_part(part_type="reasoning")
    _mark_terminal(sess, "interrupted")
    node = _find_node(service.messages(sid, -1, 200), mid)
    data = node["parts"][0]["data"]
    assert data["streaming"] is False, data
    assert data["aborted"] is True, data
    assert data["closed_by_terminal"] is True, data


def test_messages_keeps_streaming_part_open_for_non_terminal():
    service, sid, _sess, mid = _service_with_streaming_part()
    node = _find_node(service.messages(sid, -1, 200), mid)
    data = node["parts"][0]["data"]
    assert data["streaming"] is True, data
    assert "closed_by_terminal" not in data, data
