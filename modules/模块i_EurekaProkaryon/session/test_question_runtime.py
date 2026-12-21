"""question_runtime 单元 / 集成测试（W3 prokaryon 原生 question）。

覆盖：reply / reject / timeout / halt 取消 / 重复 reply / 未知请求 / 参数校验 /
事件契约（question.v2.asked/replied/rejected 载荷与 tool.callID）/ registry 不泄漏 /
builtin_tools.dispatch_tool 端到端。

铁律：不依赖真实核 / 桥；fake service 记录事件，fake session 提供 halt/cancel_event。
"""

from __future__ import annotations

import os
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402
import question_runtime as qr  # noqa: E402


class _FakeService:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict]] = []
        self._lock = threading.Lock()

    def emit_question_event(self, session, event_type, data):
        with self._lock:
            self.events.append((event_type, dict(data)))
        return {"ok": True}

    def types(self) -> list[str]:
        with self._lock:
            return [etype for etype, _ in self.events]

    def of_type(self, event_type: str) -> list[dict]:
        with self._lock:
            return [data for etype, data in self.events if etype == event_type]


class _FakeSession:
    def __init__(self, session_id: str = "ses_questiontest0123456789ab") -> None:
        self.session_id = session_id
        self.state = "busy"
        self.halt = threading.Event()
        self.cancel_event = threading.Event()


def _wait_for(cond, timeout: float = 2.0, label: str = "condition") -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if cond():
            return
        time.sleep(0.01)
    raise AssertionError(f"timed out waiting for {label}")


def _start_ask(service, session, questions, timeout_s=None, extra=None):
    context = {"service": service, "session": session}
    if extra:
        context.update(extra)
    out: dict = {}

    def _run() -> None:
        try:
            out["result"] = qr.ask(context, questions, timeout_s=timeout_s)
        except qr.QuestionError as exc:  # noqa: BLE001 - 测试断言用
            out["error"] = exc

    thread = threading.Thread(target=_run, name="question-ask", daemon=True)
    thread.start()
    _wait_for(lambda: bool(service.of_type("question.v2.asked")), label="asked event")
    request_id = service.of_type("question.v2.asked")[0]["id"]
    return thread, out, request_id


@pytest.fixture(autouse=True)
def _clean_registry():
    qr.clear()
    yield
    qr.clear()


def test_reply_roundtrip_and_event_contract():
    service, session = _FakeService(), _FakeSession()
    questions = [{"question": "继续？", "header": "确认",
                  "options": [{"label": "继续", "description": "d"}], "multiple": False}]
    thread, out, rid = _start_ask(service, session, questions,
                                  extra={"tool_call_id": "call_1", "message_id": "msg_1"})
    asked = service.of_type("question.v2.asked")[0]
    assert rid.startswith("que_")
    assert asked["id"] == rid
    assert asked["sessionID"] == session.session_id
    assert asked["questions"][0]["question"] == "继续？"
    assert asked["tool"] == {"callID": "call_1", "messageID": "msg_1"}

    qr.reply(rid, [["继续"]])
    thread.join(timeout=3)
    assert not thread.is_alive()
    assert out["result"] == {"answers": [["继续"]]}
    assert service.types() == ["question.v2.asked", "question.v2.replied"]
    replied = service.of_type("question.v2.replied")[0]
    assert replied == {"sessionID": session.session_id, "requestID": rid,
                       "answers": [["继续"]]}
    assert qr.pending_count() == 0


def test_reject_typed_error_and_event():
    service, session = _FakeService(), _FakeSession()
    thread, out, rid = _start_ask(service, session, [{"question": "?"}])
    qr.reject(rid)
    thread.join(timeout=3)
    assert not thread.is_alive()
    assert out["error"].error_code == qr.QUESTION_REJECTED
    assert "dismissed" in out["error"].message
    rejected = service.of_type("question.v2.rejected")[0]
    assert rejected["requestID"] == rid and rejected["reason"] == "rejected"
    assert qr.pending_count() == 0


def test_timeout_typed_error_event_and_no_leak():
    service, session = _FakeService(), _FakeSession()
    start = time.monotonic()
    with pytest.raises(qr.QuestionError) as excinfo:
        qr.ask({"service": service, "session": session},
               [{"question": "?"}], timeout_s=0.35)
    elapsed = time.monotonic() - start
    assert excinfo.value.error_code == qr.QUESTION_TIMEOUT
    assert 0.3 <= elapsed < 3.0
    rejected = service.of_type("question.v2.rejected")[0]
    assert rejected["reason"] == "timeout"
    assert qr.pending_count() == 0


def test_cancel_on_halt():
    service, session = _FakeService(), _FakeSession()
    thread, out, _rid = _start_ask(service, session, [{"question": "?"}], timeout_s=5.0)
    session.halt.set()
    thread.join(timeout=3)
    assert not thread.is_alive()
    assert out["error"].error_code == qr.QUESTION_CANCELLED
    assert service.of_type("question.v2.rejected")[0]["reason"] == "cancelled"
    assert qr.pending_count() == 0


class _BlockingService(_FakeService):
    """question.v2.replied 发射时阻塞，制造「已答复但 registry 尚未清」的确定性窗口。"""

    def __init__(self) -> None:
        super().__init__()
        self.reply_started = threading.Event()
        self.release = threading.Event()

    def emit_question_event(self, session, event_type, data):
        result = super().emit_question_event(session, event_type, data)
        if event_type == "question.v2.replied":
            self.reply_started.set()
            self.release.wait(5.0)
        return result


def test_duplicate_reply_is_conflict_and_single_wakeup():
    service, session = _BlockingService(), _FakeSession()
    thread, out, rid = _start_ask(service, session, [{"question": "?"}])
    qr.reply(rid, [["A"]])
    _wait_for(service.reply_started.is_set, label="reply emit")
    with pytest.raises(qr.QuestionError) as excinfo:
        qr.reply(rid, [["B"]])
    assert excinfo.value.error_code == qr.QUESTION_CONFLICT
    service.release.set()
    thread.join(timeout=3)
    assert out["result"] == {"answers": [["A"]]}
    # 只发射一次 replied（不二次唤醒 / 不双帧）。
    assert service.types().count("question.v2.replied") == 1
    assert qr.pending_count() == 0


def test_reply_unknown_request_not_found():
    with pytest.raises(qr.QuestionError) as excinfo:
        qr.reply("que_missing", [["A"]])
    assert excinfo.value.error_code == qr.QUESTION_NOT_FOUND


@pytest.mark.parametrize("bad", [None, [], "x", [{"header": "x"}], [{"question": " "}]])
def test_bad_questions_rejected(bad):
    service, session = _FakeService(), _FakeSession()
    with pytest.raises(qr.QuestionError) as excinfo:
        qr.ask({"service": service, "session": session}, bad)
    assert excinfo.value.error_code == qr.QUESTION_BAD_ARGUMENTS


def test_reply_bad_answers_rejected():
    service, session = _FakeService(), _FakeSession()
    thread, out, rid = _start_ask(service, session, [{"question": "?"}])
    with pytest.raises(qr.QuestionError) as excinfo:
        qr.reply(rid, ["not-a-matrix"])
    assert excinfo.value.error_code == qr.QUESTION_BAD_ARGUMENTS
    qr.reject(rid)
    thread.join(timeout=3)
    assert out["error"].error_code == qr.QUESTION_REJECTED


def test_builtin_dispatch_question_roundtrip(monkeypatch):
    """builtin_tools.dispatch_tool('question') → ask → reply → tool 结果回填。"""
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", os.getcwd())
    service, session = _FakeService(), _FakeSession()
    context = {"service": service, "session": session,
               "tool_call_id": "call_9", "message_id": "msg_9"}
    out: dict = {}

    def _run() -> None:
        out["result"] = builtin_tools.dispatch_tool(
            "question",
            {"questions": [{"question": "继续？", "header": "确认",
                            "options": [{"label": "继续"}, {"label": "停止"}]}]},
            context=context,
        )

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    _wait_for(lambda: bool(service.of_type("question.v2.asked")), label="asked")
    rid = service.of_type("question.v2.asked")[0]["id"]
    assert service.of_type("question.v2.asked")[0]["tool"]["callID"] == "call_9"
    qr.reply(rid, [["继续"]])
    thread.join(timeout=3)
    assert not thread.is_alive()
    result = out["result"]
    assert result["ok"] is True
    assert result["content"] == {"answers": [["继续"]]}
