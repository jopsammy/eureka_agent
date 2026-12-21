"""批①：父侧错误透传（红先证 → 绿）。

目标（委派契约 · 批①）：
- ``await_child_terminal`` 的非 completed 分支，返回的 error content 必须透传 child
  的 ``terminal_reason`` + ``terminal_error_code``（作为 content.error_code）+
  ``error_details``（http_status / latency_ms / ttft_ms 等原值），供父代理据实归因。
- 改前（红）：content 只有 ``{"detail": "child terminal_reason=failed"}``，无
  error_code / error_details → 断言失败。
- 改后（绿）：content 带 ``terminal_reason`` / ``error_code`` / ``error_details``。

纯单元测试：用最小 fake service 合成 child 终态，不跑真实 provider、不重启核。
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from builtin_tools import await_child_terminal  # noqa: E402


class _FakeTerminalService:
    """最小 service：``state`` 返回合成终态帧，``fetch_events`` 返回 terminal 事件。"""

    def __init__(self, frame: dict, events: list[dict]) -> None:
        self._frame = frame
        self._events = events

    def state(self, child_sid: str) -> dict:
        return dict(self._frame)

    def fetch_events(self, *, session_id=None, after_seq: int = -1,
                     after_event_id=None, limit: int = 200) -> list[dict]:
        return [row for row in self._events if int(row["seq"]) > int(after_seq)][: int(limit)]


def _failed_terminal_frame(seq: int = 42, error_code: str = "model_timeout") -> dict:
    return {
        "session_id": "ses_child_err",
        "state": "terminal",
        "seq": seq,
        "terminal_reason": "failed",
        "terminal_error_code": error_code,
    }


def _terminal_event(seq: int, error_code: str, error_details: dict | None) -> dict:
    return {
        "seq": seq,
        "type": "session.terminal",
        "data": {
            "session_id": "ses_child_err",
            "reason": "failed",
            "error_code": error_code,
            "error_details": error_details,
        },
    }


def test_child_failure_passes_through_error_code_and_details():
    """child failed/model_timeout → 父 task 结果透传 error_code + error_details 原值。"""
    details = {"http_status": 200, "latency_ms": 30000, "ttft_ms": 1200}
    service = _FakeTerminalService(
        _failed_terminal_frame(seq=42, error_code="model_timeout"),
        [_terminal_event(42, "model_timeout", details)],
    )

    result = await_child_terminal(service, "ses_child_err", halt=None, name="task",
                                  subagent_type="general", timeout_s=1.0)

    assert result["ok"] is False, result
    # 顶层错误码保持 task_failed（既有契约，不改变）
    assert result["error_code"] == "task_failed", result
    content = result["content"]
    assert isinstance(content, dict), content
    # 保留 terminal_reason
    assert content["terminal_reason"] == "failed", content
    # 透传 child error_code（= terminal_error_code）
    assert content["error_code"] == "model_timeout", content
    # 透传 error_details 原值
    assert content["error_details"] == details, content
    assert content["error_details"]["http_status"] == 200
    assert content["error_details"]["latency_ms"] == 30000
    assert content["error_details"]["ttft_ms"] == 1200
    # 批④ C5：失败结果必须可映射回具体 child（add-only 身份）
    assert content["child_session_id"] == "ses_child_err", content
    assert content["subagent_type"] == "general", content


def test_child_failure_without_details_still_passes_error_code():
    """terminal 事件缺 error_details 时：error_code 仍透传，不伪造 error_details。"""
    service = _FakeTerminalService(
        _failed_terminal_frame(seq=7, error_code="model_http_500"),
        [_terminal_event(7, "model_http_500", None)],
    )

    result = await_child_terminal(service, "ses_child_err", halt=None, name="task",
                                  subagent_type="general", timeout_s=1.0)

    assert result["ok"] is False, result
    assert result["error_code"] == "task_failed", result
    content = result["content"]
    assert content["terminal_reason"] == "failed", content
    assert content["error_code"] == "model_http_500", content
    assert "error_details" not in content, content
    # 批④ C5：失败结果必须可映射回具体 child（add-only 身份）
    assert content["child_session_id"] == "ses_child_err", content
    assert content["subagent_type"] == "general", content


def test_child_failure_survives_unreadable_event_face():
    """事件面不可读（无 fetch_events / 抛错）时：frame 的 error_code 仍透传，不崩。"""

    class _NoEventsService:
        def state(self, child_sid: str) -> dict:
            return _failed_terminal_frame(seq=9, error_code="model_timeout")

    result = await_child_terminal(_NoEventsService(), "ses_child_err", halt=None,
                                  name="task", subagent_type="general", timeout_s=1.0)

    assert result["ok"] is False, result
    content = result["content"]
    assert content["terminal_reason"] == "failed", content
    assert content["error_code"] == "model_timeout", content
    assert "error_details" not in content, content
    # 批④ C5：失败结果必须可映射回具体 child（add-only 身份）
    assert content["child_session_id"] == "ses_child_err", content
    assert content["subagent_type"] == "general", content


def test_task_timeout_content_includes_identity():
    """批④ C5：timeout 分支 content 也要带 child_session_id + subagent_type（可映射回 child）。"""
    service = _FakeTerminalService(
        {"session_id": "ses_child_err", "state": "busy", "seq": 1}, [])

    result = await_child_terminal(service, "ses_child_err", halt=None, name="task",
                                  subagent_type="general", timeout_s=0.15)

    assert result["ok"] is False, result
    assert result["error_code"] == "task_timeout", result
    content = result["content"]
    assert isinstance(content, dict), content
    assert content["child_session_id"] == "ses_child_err", content
    assert content["subagent_type"] == "general", content


# ======================================================================
# 2026-12-12（P2 信息层）：失败面进度遥测（add-only）+ resumable/resume_hint。
# 背景：child 失败前已产出 26 messages / 186 parts，但失败面只带错误码，
# 父无法判断「是否已推进、该否续接」。红先证：改前 content 无 progress /
# resumable / resume_hint → 断言失败（红）；加后转绿。
# ======================================================================


class _FakeTerminalServiceWithMessages(_FakeTerminalService):
    """在 _FakeTerminalService 基础上补 messages()（有界计数进度遥测）。"""

    def __init__(self, frame: dict, events: list[dict], messages: list[dict]) -> None:
        super().__init__(frame, events)
        self._messages = messages

    def messages(self, *, session_id=None, after_seq: int = -1, limit: int = 200) -> dict:
        return {"session_id": session_id, "messages": list(self._messages),
                "next_cursor": None}


def _frame_with_times(seq: int, code: str) -> dict:
    frame = _failed_terminal_frame(seq=seq, error_code=code)
    frame["created_at_ms"] = 1000
    frame["updated_at_ms"] = 4500
    return frame


def test_failure_content_includes_progress_and_resume_hint():
    """非瞬态失败 → content 带 progress 各键 + resumable=True + resume_hint 含 task_id。"""
    messages = [
        {"role": "user", "seq": 1, "parts": [{"type": "text", "data": {"text": "go"}}]},
        {"role": "assistant", "seq": 2, "parts": [{"type": "text", "data": {"text": "step1"}}]},
        {"role": "assistant", "seq": 3, "parts": [{"type": "text", "data": {"text": "partial"}}]},
    ]
    service = _FakeTerminalServiceWithMessages(
        _frame_with_times(seq=42, code="model_content_filtered"),
        [_terminal_event(42, "model_content_filtered", None)],
        messages,
    )
    result = await_child_terminal(service, "ses_child_err", halt=None, name="task",
                                  subagent_type="general", timeout_s=1.0)

    assert result["ok"] is False, result
    assert result["error_code"] == "task_failed", result  # 顶层键语义不变
    content = result["content"]
    progress = content["progress"]
    # 各键存在
    for key in ("message_count", "assistant_text_parts", "has_final_text",
                "last_seq", "elapsed_ms"):
        assert key in progress, (key, progress)
    assert progress["message_count"] >= 1, progress
    assert progress["message_count"] == 3, progress
    assert progress["assistant_text_parts"] == 2, progress
    assert progress["has_final_text"] is True, progress
    assert progress["last_seq"] == 3, progress
    # created_at_ms/updated_at_ms 齐全 → elapsed_ms 计算正确
    assert progress["elapsed_ms"] == 3500, progress
    # 可续接提示
    assert content["resumable"] is True, content
    assert "task_id" in content["resume_hint"], content


def test_failure_progress_without_assistant_text():
    """仅 user 消息 → has_final_text=False / assistant_text_parts=0（如实，不伪造）。"""
    messages = [
        {"role": "user", "seq": 1, "parts": [{"type": "text", "data": {"text": "go"}}]},
    ]
    service = _FakeTerminalServiceWithMessages(
        _failed_terminal_frame(seq=5, error_code="model_content_filtered"),
        [_terminal_event(5, "model_content_filtered", None)],
        messages,
    )
    result = await_child_terminal(service, "ses_child_err", halt=None, name="task",
                                  subagent_type="general", timeout_s=1.0)

    content = result["content"]
    assert content["progress"]["message_count"] == 1, content["progress"]
    assert content["progress"]["assistant_text_parts"] == 0, content["progress"]
    assert content["progress"]["has_final_text"] is False, content["progress"]
    # 无 created_at_ms/updated_at_ms → elapsed_ms 降级 None（不伪造）
    assert content["progress"]["elapsed_ms"] is None, content["progress"]
