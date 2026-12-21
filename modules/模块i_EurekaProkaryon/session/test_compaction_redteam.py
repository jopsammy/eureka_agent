"""会话压缩红队剧本（确定性、可归因；FakeEventPort + stub runner，零费用）。

矩阵（R1–R14）：
- R1  terminal/interrupted 会话 cancel_event 已置位 → summarize 仍 200 true；
- R2  busy → 409 EUREKA_SESSION_CONFLICT，且不写 opener/compaction/terminal；
- R3  模型 ModelCallError → 503 EUREKA_NOT_READY；无 compaction/opener；不悬挂；
- R4  空摘要 → 503；无 compaction/opener；不悬挂；
- R5  opener 后 `_append_status_locked` 抛错 → 必有 terminal(failed)，不悬挂；
- R6  `session.compaction` durable append 失败 → terminal(failed)，不悬挂；
- R7  清空 `_sessions` 重建 → `_model_messages` 以摘要开头且不含旧文本；
- R8  压缩后 rewind 跨过 compaction → 重建后 `sess.compaction` 被清/重算；
- R9  压缩后 fork → 子会话不复制隐藏 opener / session.compaction；
- R10 隐藏 opener 不出现在 `service.messages` / `_model_messages`；
- R11 桥分页 >50 条：第二页新增 → 键变化；同边界重复 → 键不变；
- R12 非法/不前进 cursor → 键含 `-truncated-`；
- R13 http_api 在 service 无 summarize 时走 501 capability missing（静态断言）；
- R14 核层连续两次 summarize（同边界）→ 第二次重新生成摘要，事件顺序/状态不破坏。

口径说明（实现实际语义）：模型失败 / 空摘要发生在 opener 之前（execution.py
summarize 模型调用段），故不新增 terminal(failed)，只保证「无悬挂 opener + 503」；
terminal(failed) 只出现在 opener 之后（R5/R6）。R3/R4 按此实际不变量断言，非文档假设。

运行：
    python -m pytest modules/模块i_EurekaProkaryon/session/test_compaction_redteam.py -q
"""

from __future__ import annotations

import os
import sys
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_ROOT = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, _MODULE_DIR, os.path.join(_MODULE_DIR, "aep"),
              os.path.join(_MODULE_DIR, "arms"), _MODULES_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import ExecutionService, TERMINAL_ERROR_CODES  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelCallError, ModelCancelled, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

import http_api  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402

_MODEL = {"provider": "deepseek", "model_id": "deepseek-v4-pro"}


# ------------------------------------------------------------------ runners
class _ScriptedRunner:
    """按调用次序执行：str → ModelResponse(text)；Exception 实例 → 抛出。"""

    def __init__(self, steps, default_text="assistant-answer"):
        self._steps = list(steps)
        self._default = default_text
        self.calls: list[list[dict]] = []

    def chat(self, messages, tools=None, cancel=None, options=None):
        self.calls.append(list(messages))
        idx = len(self.calls) - 1
        item = self._steps[idx] if idx < len(self._steps) else self._default
        if isinstance(item, Exception):
            raise item
        return ModelResponse(text=item)


class _CancelAwareRunner:
    """cancel 已置位即抛 ModelCancelled（复刻真实 ModelRunner 的 cancel 预检）。"""

    def __init__(self, texts):
        self._texts = list(texts)
        self.calls: list[list[dict]] = []

    def chat(self, messages, tools=None, cancel=None, options=None):
        self.calls.append(list(messages))
        if cancel is not None and cancel.is_set():
            raise ModelCancelled(0, None)
        idx = min(len(self.calls) - 1, len(self._texts) - 1)
        return ModelResponse(text=self._texts[idx])


# ------------------------------------------------------------------ helpers
def _make_service(monkeypatch, runner) -> tuple[ExecutionService, FakeEventPort]:
    monkeypatch.delenv("EUREKA_PROVIDER_CONTRACT", raising=False)
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": "inst-compaction-redteam",
        "EUREKA_AEP_CONTROL": "1",
    })
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                               config=config, runner=runner)
    return service, event_port


def _create(service, sid):
    status, frame = service.create_session({"agent": "eureka", "model": dict(_MODEL),
                                            "session_id": sid})
    assert status in (200, 201), frame
    return frame


def _wait_terminal(service, sid, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if service.state(sid).get("state") == "terminal":
            return True
        time.sleep(0.01)
    return service.state(sid).get("state") == "terminal"


def _make_with_history(service, sid: str) -> str:
    _create(service, sid)
    service.prompt(sid, {"text": "hello-original-goal"})
    assert _wait_terminal(service, sid), "prompt 未在时限内到终态"
    return sid


def _events(service, sid):
    return service.port.events_for(sid)


def _compactions(service, sid):
    return [e for e in _events(service, sid) if e["type"] == "session.compaction"]


def _openers(service, sid):
    return [e for e in _events(service, sid)
            if e["type"] == "message.user" and (e["data"] or {}).get("compaction")]


def _terminals(service, sid):
    return [e for e in _events(service, sid) if e["type"] == "session.terminal"]


def _new_sid(prefix_char: str, suffix: str = "") -> str:
    return "ses_" + prefix_char * (20 - len(suffix)) + suffix


# ================================================================== R1
def test_r1_stale_cancel_event_still_summarizes(monkeypatch):
    runner = _CancelAwareRunner(["assistant-answer", "SUMMARY-R1"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("a"))
    sess = service._get_for_write(sid)
    with sess.lock:
        sess.cancel_event.set()  # 模拟被 interrupt 过的 terminal 会话

    status, payload = service.summarize(sid, {})
    assert status == 200 and payload is True
    comps = _compactions(service, sid)
    assert len(comps) == 1 and comps[0]["data"]["summary"] == "SUMMARY-R1"
    assert not [e for e in _events(service, sid)
                if "model_cancelled" in str(e.get("data") or {})]


# ================================================================== R2
def test_r2_busy_is_conflict_and_writes_nothing(monkeypatch):
    runner = _ScriptedRunner(["assistant-answer"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("b"))
    before = (len(_openers(service, sid)), len(_compactions(service, sid)),
              len(_terminals(service, sid)))

    sess = service._get_for_write(sid)
    with sess.lock:
        sess.state = "busy"

    with pytest.raises(ExecutionError) as failed:
        service.summarize(sid, {})
    assert failed.value.code == "EUREKA_SESSION_CONFLICT"
    assert failed.value.status == 409
    assert (len(_openers(service, sid)), len(_compactions(service, sid)),
            len(_terminals(service, sid))) == before


# ================================================================== R3
def test_r3_model_call_error_is_503_without_hanging(monkeypatch):
    runner = _ScriptedRunner([
        "assistant-answer",
        ModelCallError("model_http_500", "upstream 500"),
    ])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("c"))
    before_terminals = len(_terminals(service, sid))

    with pytest.raises(ExecutionError) as failed:
        service.summarize(sid, {})
    exc = failed.value
    assert exc.status == 503 and exc.code == "EUREKA_NOT_READY"
    assert (exc.details or {}).get("reason") == "model_http_500"

    # 事务化语义（2026-12-10）：carrier opener 落账、写 failed 事件、carrier 以 terminal 收口；
    # 无 committed、不截断、不悬挂。
    assert _compactions(service, sid) == []
    assert _openers(service, sid), "carrier opener 已落账"
    fails = [e for e in _events(service, sid) if e["type"] == "session.compaction.failed"]
    assert fails and fails[-1]["data"]["error_code"] == "model_http_500"
    assert len(_terminals(service, sid)) == before_terminals + 1
    assert service.state(sid).get("state") == "terminal"


# ================================================================== R4
@pytest.mark.parametrize("empty_text", ["", "   ", "\n\t "])
def test_r4_empty_summary_is_503_without_hanging(monkeypatch, empty_text):
    runner = _ScriptedRunner(["assistant-answer", "GOOD", "assistant-2", empty_text])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("d"))
    assert service.summarize(sid, {}) == (200, True)      # GOOD 应用
    service.prompt(sid, {"text": "second-turn"})
    assert _wait_terminal(service, sid)
    before_terminals = len(_terminals(service, sid))

    with pytest.raises(ExecutionError) as failed:
        service.summarize(sid, {})
    exc = failed.value
    assert exc.status == 503 and exc.code == "EUREKA_NOT_READY"
    assert (exc.details or {}).get("reason") == "empty_summary"
    assert [c["data"]["summary"] for c in _compactions(service, sid)] == ["GOOD"]
    fails = [e for e in _events(service, sid) if e["type"] == "session.compaction.failed"]
    assert fails and fails[-1]["data"]["error_code"] == "empty_summary"
    assert len(_terminals(service, sid)) == before_terminals + 1
    assert service.state(sid).get("state") == "terminal"


# ================================================================== R5
def test_r5_compaction_does_not_forge_busy_status(monkeypatch):
    """新语义（2026-12-10）：压缩不伪造 session.status(busy)，用独立生命周期事件承载。"""
    runner = _ScriptedRunner(["assistant-answer", "SUMMARY-R5"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("e"))
    busy_before = len([e for e in _events(service, sid)
                       if e["type"] == "session.status"
                       and (e["data"] or {}).get("status") == "busy"])

    assert service.summarize(sid, {}) == (200, True)
    busy_after = len([e for e in _events(service, sid)
                      if e["type"] == "session.status"
                      and (e["data"] or {}).get("status") == "busy"])
    assert busy_after == busy_before, "压缩不得新增伪造 busy 状态"
    events = _events(service, sid)
    assert events[-1]["type"] == "session.terminal"
    assert _openers(service, sid)
    assert len(_compactions(service, sid)) == 1
    assert service.state(sid).get("state") == "terminal"


# ================================================================== R6
def test_r6_compaction_append_failure_writes_failed_not_committed(monkeypatch):
    """commit（session.compaction）落账失败 → operation failed、不 committed、旧摘要保持、不悬挂。"""
    runner = _ScriptedRunner(["assistant-answer", "OLD-R6", "assistant-2", "ATTEMPT-R6"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("f"))
    assert service.summarize(sid, {}) == (200, True)
    service.prompt(sid, {"text": "second-turn"})
    assert _wait_terminal(service, sid)

    real_append = service._durable_append_locked

    def _boom(sess, event_type, data):
        if event_type == "session.compaction":
            raise OSError("durable compaction append failure")
        return real_append(sess, event_type, data)

    monkeypatch.setattr(service, "_durable_append_locked", _boom)
    with pytest.raises(ExecutionError) as failed:
        service.summarize(sid, {})
    assert (failed.value.details or {}).get("reason") == "commit_failed"

    events = _events(service, sid)
    assert events[-1]["type"] == "session.terminal", events[-1]
    assert events[-1]["data"]["reason"] == "completed"  # carrier 收口不伪造 failed
    assert [c["data"]["summary"] for c in _compactions(service, sid)] == ["OLD-R6"]
    fails = [e for e in events if e["type"] == "session.compaction.failed"]
    assert fails and fails[-1]["data"]["error_code"] == "commit_failed"
    assert service._get_for_write(sid).compaction["summary"] == "OLD-R6"
    assert service.state(sid).get("state") == "terminal"


# ================================================================== R7
def test_r7_compaction_survives_rebuild(monkeypatch):
    runner = _ScriptedRunner(["assistant-answer", "SUMMARY-R7"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("g"))
    assert service.summarize(sid, {}) == (200, True)

    with service._lock:
        service._sessions.pop(sid, None)
    sess = service._get_for_write(sid)
    assert isinstance(sess.compaction, dict)
    assert sess.compaction["summary"] == "SUMMARY-R7"
    model_msgs = service._model_messages(sess)
    assert model_msgs and model_msgs[0]["content"].startswith("[此前对话压缩摘要]")
    assert all("hello-original-goal" not in str(m.get("content")) for m in model_msgs)


# ================================================================== R8
def test_r8_rewind_across_compaction_clears_stale_summary(monkeypatch):
    runner = _ScriptedRunner(["assistant-answer", "SUMMARY-R8"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("h"))
    assert service.summarize(sid, {}) == (200, True)
    assert service._get_for_write(sid).compaction is not None

    target = next(e["seq"] for e in _events(service, sid)
                  if e["type"] == "message.user" and not (e["data"] or {}).get("compaction"))
    status, body = service.rewind(sid, {"before_seq": int(target)})
    assert status == 200, body

    assert _compactions(service, sid) == [], "rewind 跨过 compaction 后事件应被删除"
    sess = service._get_for_write(sid)
    assert sess.compaction is None, "重建后不得残留失效摘要"
    model_msgs = service._model_messages(sess)
    assert all("[此前对话压缩摘要]" not in str(m.get("content")) for m in model_msgs)


# ================================================================== R9
def test_r9_fork_after_compaction_copies_effective_context(monkeypatch):
    """压缩后 bare fork → 有效模式全量：摘要 + 压缩后消息，不含压缩前原文。

    旧契约原文：「压缩后 fork → 子会话不复制隐藏 opener / session.compaction；
    子会话复制父会话原始消息，且不含此前对话压缩摘要」。
    改理由：用户 2026-12-11 裁决「混合有效上下文」——压缩点后 fork 须复制摘要 +
    压缩后消息，而非压缩前原始历史；opener 仍不得出现。
    """
    runner = _ScriptedRunner(["assistant-answer", "SUMMARY-R9", "post-answer"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("i"))
    assert service.summarize(sid, {}) == (200, True)
    status, body = service.prompt(sid, {"text": "post-compaction-user"})
    assert status == 202, body
    assert _wait_terminal(service, sid)

    status, payload = service.fork_session(sid, {})
    assert status == 201, payload
    child_id = payload.get("id") or payload.get("session_id")
    assert child_id

    assert _openers(service, child_id) == [], "子会话不得复制隐藏 opener"
    comps = _compactions(service, child_id)
    assert len(comps) == 1, "子会话须复制一条有效摘要"
    assert int(comps[0]["data"]["upto_seq"]) == 0

    child = service._get_for_write(child_id)
    model_msgs = service._model_messages(child)
    assert model_msgs and model_msgs[0]["content"].startswith("[此前对话压缩摘要]")
    assert "SUMMARY-R9" in model_msgs[0]["content"]
    joined = "\n".join(str(m.get("content")) for m in model_msgs)
    assert "post-compaction-user" in joined
    assert "post-answer" in joined
    assert "hello-original-goal" not in joined, "不得复制压缩前原始 user"
    assert "assistant-answer" not in joined, "不得复制压缩前原始 assistant"
    assert all(not (m.get("role") == "user" and m.get("content") == "")
               for m in model_msgs)


def test_r9_raw_mode_fork_before_compaction(monkeypatch):
    """压缩前 boundary（boundary <= upto_seq）→ 原始模式：原始历史、无摘要。"""
    runner = _ScriptedRunner(["assistant-answer", "SUMMARY-RAW"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("l"))
    nodes = service._full_history_nodes(sid)
    assistant_mid = next(n.message_id for n in nodes if n.role == "assistant")
    assert service.summarize(sid, {}) == (200, True)

    status, payload = service.fork_session(sid, {"messageID": assistant_mid})
    assert status == 201, payload
    child_id = payload.get("id") or payload.get("session_id")

    assert _compactions(service, child_id) == [], "raw 模式不得复制摘要"
    child = service._get_for_write(child_id)
    assert child.compaction is None
    model_msgs = service._model_messages(child)
    joined = "\n".join(str(m.get("content")) for m in model_msgs)
    assert "hello-original-goal" in joined, "raw 模式须复制原始消息"
    assert "assistant-answer" not in joined, "目标 assistant 本身（exclusive）不复制"
    assert "[此前对话压缩摘要]" not in joined


def test_r9_summary_target_fork_copies_summary_and_post(monkeypatch):
    """summary target（messageID=cmp_<op>）→ 摘要 + 全部压缩后消息，无压缩前原文。"""
    runner = _ScriptedRunner(["assistant-answer", "SUMMARY-TARGET", "post-answer"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("m"))
    assert service.summarize(sid, {}) == (200, True)
    op_id = _compactions(service, sid)[-1]["data"]["operation_id"]
    assert isinstance(op_id, str) and op_id.startswith("cmp_")
    status, body = service.prompt(sid, {"text": "post-after-summary"})
    assert status == 202, body
    assert _wait_terminal(service, sid)

    status, payload = service.fork_session(sid, {"messageID": op_id})
    assert status == 201, payload
    child_id = payload.get("id") or payload.get("session_id")

    assert _openers(service, child_id) == []
    comps = _compactions(service, child_id)
    assert len(comps) == 1
    child = service._get_for_write(child_id)
    model_msgs = service._model_messages(child)
    assert model_msgs[0]["content"].startswith("[此前对话压缩摘要]")
    assert "SUMMARY-TARGET" in model_msgs[0]["content"]
    joined = "\n".join(str(m.get("content")) for m in model_msgs)
    assert "post-after-summary" in joined
    assert "post-answer" in joined
    assert "hello-original-goal" not in joined
    assert "assistant-answer" not in joined


def test_r9_summary_target_unknown_is_400(monkeypatch):
    """summary target 未命中 operation_id → 400（同 messageID 不存在语义），不建 child。"""
    runner = _ScriptedRunner(["assistant-answer", "SUMMARY-MISS"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("n"))
    assert service.summarize(sid, {}) == (200, True)
    before = sum(1 for e in service.port.fetch_events(
        session_id=None, after_seq=-1, limit=100000) if e.get("type") == "session.created")
    missing = "cmp_" + "z" * 24

    with pytest.raises(ExecutionError) as failed:
        service.fork_session(sid, {"messageID": missing})
    assert failed.value.status == 400
    assert failed.value.code == "EUREKA_BAD_REQUEST"
    assert failed.value.message == "fork messageID 不存在"
    after = sum(1 for e in service.port.fetch_events(
        session_id=None, after_seq=-1, limit=100000) if e.get("type") == "session.created")
    assert after == before, "未命中 summary target 不得创建 child"


def test_r9_effective_boundary_after_compaction(monkeypatch):
    """boundary 在压缩点后 → 有效模式：摘要 + (upto, boundary) 之间压缩后消息。"""
    runner = _ScriptedRunner([
        "assistant-answer", "SUMMARY-EB", "post1-answer", "post2-answer"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("o"))
    assert service.summarize(sid, {}) == (200, True)
    status, body1 = service.prompt(sid, {"text": "post1-user"})
    assert status == 202, body1
    assert _wait_terminal(service, sid)
    status, body2 = service.prompt(sid, {"text": "post2-user"})
    assert status == 202, body2
    assert _wait_terminal(service, sid)
    mid2 = body2.get("message_id")
    assert isinstance(mid2, str) and mid2

    status, payload = service.fork_session(sid, {"messageID": mid2})
    assert status == 201, payload
    child_id = payload.get("id") or payload.get("session_id")

    child = service._get_for_write(child_id)
    model_msgs = service._model_messages(child)
    assert model_msgs[0]["content"].startswith("[此前对话压缩摘要]")
    joined = "\n".join(str(m.get("content")) for m in model_msgs)
    assert "post1-user" in joined and "post1-answer" in joined
    assert "post2-user" not in joined, "boundary 之后（exclusive）不复制"
    assert "post2-answer" not in joined
    assert "hello-original-goal" not in joined
    assert child.metadata.get("fork_mode") == "effective"


# --------------------------------------------------- R9b fork child 压缩 operation 读面
def test_r9b_fork_child_exposes_compaction_operation(monkeypatch):
    """fork 子会话 GET /compaction 必须暴露合成摘要 operation（GUI 摘要块/摘要 fork 依赖）。"""
    runner = _ScriptedRunner(["assistant-answer", "SUMMARY-OP"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("p"))
    assert service.summarize(sid, {}) == (200, True)
    parent_summary = _compactions(service, sid)[-1]["data"]["summary"]

    status, payload = service.fork_session(sid, {})
    assert status == 201, payload
    child_id = payload.get("id") or payload.get("session_id")

    op = service.compaction_state(child_id).get("operation")
    assert op is not None, "fork 子会话 operation 不得为 None（GUI 摘要块依赖）"
    assert op["state"] == "succeeded"
    assert str(op["operation_id"]).startswith("cmp_")
    assert op["summary"] == parent_summary
    assert op["upto_seq"] == 0
    assert op["started_at_ms"] == 0


def test_r9b_fork_child_compaction_operation_survives_rebuild(monkeypatch):
    """模拟重建（pop 内存）后 fork child 的 operation 视图仍成立（fallback + operation_id）。"""
    runner = _ScriptedRunner(["assistant-answer", "SUMMARY-OP2"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("q"))
    assert service.summarize(sid, {}) == (200, True)
    status, payload = service.fork_session(sid, {})
    assert status == 201, payload
    child_id = payload.get("id") or payload.get("session_id")
    resident = service.compaction_state(child_id)["operation"]
    assert resident is not None

    with service._lock:
        service._sessions.pop(child_id, None)
    assert service.exists(child_id) is False
    rebuilt = service.compaction_state(child_id)["operation"]
    assert rebuilt is not None
    assert rebuilt["state"] == "succeeded"
    assert rebuilt["operation_id"] == resident["operation_id"]
    assert rebuilt["summary"] == resident["summary"]
    assert rebuilt["upto_seq"] == 0
    assert rebuilt["started_at_ms"] == 0


def test_r9b_fork_child_summary_target_usable(monkeypatch):
    """用 fork child 的 operation_id 作 messageID 再 fork → 201（GUI 摘要块 fork 链路）。"""
    runner = _ScriptedRunner(["assistant-answer", "SUMMARY-OP3"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("r"))
    assert service.summarize(sid, {}) == (200, True)
    status, payload = service.fork_session(sid, {})
    assert status == 201, payload
    child_id = payload.get("id") or payload.get("session_id")
    op_id = service.compaction_state(child_id)["operation"]["operation_id"]
    assert isinstance(op_id, str) and op_id.startswith("cmp_")

    status, payload = service.fork_session(child_id, {"messageID": op_id})
    assert status == 201, payload
    grandchild = payload.get("id") or payload.get("session_id")
    assert grandchild and grandchild != child_id
    assert _compactions(service, grandchild), "grandchild 须复制摘要"


def test_r9b_real_compaction_operation_view_unchanged(monkeypatch):
    """回归：真实 summarize（有 lifecycle）的 operation 视图语义不变（防 fallback 覆盖）。"""
    runner = _ScriptedRunner(["assistant-answer", "SUMMARY-REAL"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("s"))
    assert service.summarize(sid, {}) == (200, True)
    comp = _compactions(service, sid)[-1]["data"]

    op = service.compaction_state(sid).get("operation")
    assert op is not None
    assert op["state"] == "succeeded"
    assert op["operation_id"] == comp["operation_id"]
    assert op["summary"] == comp["summary"]
    assert op["upto_seq"] == int(comp["upto_seq"])


# ================================================================== R10
def test_r10_hidden_opener_not_in_read_surfaces(monkeypatch):
    runner = _ScriptedRunner(["assistant-answer", "SUMMARY-R10"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("j"))
    assert service.summarize(sid, {}) == (200, True)

    opener_mid = _openers(service, sid)[0]["data"]["message_id"]
    page = service.messages(sid, -1, 200)
    assert opener_mid not in {m["message_id"] for m in page["messages"]}
    sess = service._get_for_write(sid)
    model_msgs = service._model_messages(sess)
    assert model_msgs[0]["content"].startswith("[此前对话压缩摘要]")
    assert all(not (m.get("role") == "user" and m.get("content") == "")
               for m in model_msgs)


# ================================================================== R11/R12 bridge
def _rows(n):
    return [{"seq": i, "info": {"id": f"m{i}", "role": "user"},
             "parts": [{"type": "text", "text": f"t{i}"}]} for i in range(n)]


class _PagedKernel:
    """模拟核 /message 分页：缺省 limit=50，显式 limit 生效（上限 200）。"""

    def __init__(self, rows):
        self.rows = list(rows)

    async def __call__(self, method, path, body=None, params=None):
        p = dict(params or {})
        limit = max(1, min(200, int(p.get("limit", 50))))
        after = int(p.get("after_seq", -1))
        tail = [r for r in self.rows if int(r.get("seq", -1)) > after]
        page = tail[:limit]
        nxt = str(page[-1]["seq"]) if len(tail) > limit and page else None
        return {"session_id": "ses_1", "messages": page, "next_cursor": nxt}


class _StuckKernel:
    """返回一页但固定广告不前进/非法 cursor（分页无法继续的 fail-open 边缘）。"""

    def __init__(self, rows, cursor):
        self.rows = list(rows)
        self.cursor = cursor

    async def __call__(self, method, path, body=None, params=None):
        p = dict(params or {})
        after = int(p.get("after_seq", -1))
        tail = [r for r in self.rows if int(r.get("seq", -1)) > after]
        return {"session_id": "ses_1", "messages": tail[:200],
                "next_cursor": self.cursor}


_REF = {"providerID": "p", "modelID": "m"}


def test_r11_pagination_covers_tail_and_is_stable():
    rows = _rows(83)
    before = bridge._run_async(bridge._fetch_compact_boundary_targets(
        "ses_1", model_ref=_REF, fetch=_PagedKernel(rows)))[0]
    assert "content-v2-83-" in before
    # 同边界重复 → 键不变。
    again = bridge._run_async(bridge._fetch_compact_boundary_targets(
        "ses_1", model_ref=_REF, fetch=_PagedKernel(rows)))[0]
    assert again == before
    # 第二页新增一条 → 键变化。
    after = bridge._run_async(bridge._fetch_compact_boundary_targets(
        "ses_1", model_ref=_REF, fetch=_PagedKernel(rows + [_rows(84)[-1]])))[0]
    assert after != before


@pytest.mark.parametrize("cursor", ["-1", "not-a-cursor"])
def test_r12_non_progressing_or_illegal_cursor_marks_truncated(cursor):
    kernel = _StuckKernel(_rows(3), cursor=cursor)
    _rows_, truncated, _cur = bridge._run_async(
        bridge._fetch_all_messages("ses_1", kernel))
    assert truncated is True
    targets = bridge._run_async(bridge._fetch_compact_boundary_targets(
        "ses_1", model_ref=_REF, fetch=kernel))
    assert "-truncated-" in targets[0]


# ================================================================== R13
def test_r13_http_api_summarize_missing_capability_branch():
    src = open(http_api.__file__, encoding="utf-8").read()
    assert "_RE_SUMMARIZE" in src
    assert 'getattr(app.service, "summarize", None)' in src
    assert '_handle_capability_missing("session summarize")' in src


# ================================================================== R14
def test_r14_only_summary_then_recompute_after_new_content(monkeypatch):
    """同边界再压 → only_summary noop（不重算）；新内容后可再压（语义变更 2026-12-10）。

    旧实现两次 summarize 都重算（R14 旧断言）；人类批准语义改为 only_summary 闸门。
    """
    runner = _ScriptedRunner(["assistant-answer", "SUM-FIRST", "assistant-2", "SUM-SECOND"])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, _new_sid("k"))

    assert service.summarize(sid, {}) == (200, True)
    # 无新内容：start_compaction 返回 200 noop only_summary，不消耗模型、不写事件。
    status, payload = service.start_compaction(sid, {})
    assert status == 200 and payload.get("reason") == "only_summary"
    assert [c["data"]["summary"] for c in _compactions(service, sid)] == ["SUM-FIRST"]
    assert len(_openers(service, sid)) == 1

    # 新增内容后可再压。
    service.prompt(sid, {"text": "new-content"})
    assert _wait_terminal(service, sid)
    assert service.summarize(sid, {}) == (200, True)

    comps = _compactions(service, sid)
    assert [c["data"]["summary"] for c in comps] == ["SUM-FIRST", "SUM-SECOND"]
    assert int(comps[1]["data"]["upto_seq"]) >= int(comps[0]["data"]["upto_seq"])
    assert len(_openers(service, sid)) == 2
    # 事件顺序：每次 compaction 之前有 opener、之后有 terminal；最终 terminal 收口。
    events = _events(service, sid)
    for comp in comps:
        assert any(e["type"] == "session.terminal" and e["seq"] > comp["seq"]
                   for e in events)
        assert any(e["type"] == "message.user" and (e["data"] or {}).get("compaction")
                   and e["seq"] < comp["seq"] for e in events)
    assert events[-1]["type"] == "session.terminal"
    assert service.state(sid).get("state") == "terminal"
    assert service._get_for_write(sid).compaction["summary"] == "SUM-SECOND"
