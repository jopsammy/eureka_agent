"""summarize 失败路径专测（变更档 20261210_模块i_压缩对话summarize修复.md 未闭合项④）。

覆盖：
- C1-a 模型调用失败（ModelCallError）→ ExecutionError(EUREKA_NOT_READY, status=503)
  ``details.reason`` 保留模型码；**不**写 session.compaction / 不写 compaction opener；
- C1-b 开 run 之后的失败（durable 压缩事件写失败）→ 会话落 ``session.terminal
  reason=failed`` 且 ``error_code`` 非空且属 terminal 错误码目录（docstring
  execution.py:4701「失败必落 terminal(failed)」的**可执行**口径）；
- C2 空摘要（"" / 仅空白）→ 同族 503 ``details.reason=empty_summary``；不写
  session.compaction，且**不覆盖**既有有效压缩态；
- C3 失败后会话可继续（不残留 busy）：prompt 可重跑 / summarize 可重试成功 /
  rewind 不被 ``EUREKA_REWIND_BUSY`` 误拒（与 rewind 共享路径不互相污染）。

断言口径说明（实现实际语义，非文档假设）：
- 模型失败 / 空摘要发生在 **opener 之前**（execution.py:4723-4751），此时未开新 run，
  既有 terminal（上一 run 的 completed）即最新事件，故**不新增** terminal(failed)；
- ``session.terminal reason=failed`` 只出现在 opener 之后（execution.py:4798-4806）。

运行：
    python -m pytest modules/模块i_EurekaProkaryon/session/test_summarize_failure.py -q
"""

from __future__ import annotations

import os
import sys
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
for _path in (_HERE, _MODULE_DIR, os.path.join(_MODULE_DIR, "aep"),
              os.path.join(_MODULE_DIR, "arms")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import ExecutionService, TERMINAL_ERROR_CODES  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelCallError, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_MODEL = {"provider": "deepseek", "model_id": "deepseek-v4-pro"}


class _ScriptedRunner:
    """按调用次序执行脚本：str → ModelResponse(text=str)；Exception 实例 → 抛出。

    记录每次 messages，便于断言「摘要在锁外单独调用模型」。
    """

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


def _make_service(monkeypatch, runner) -> tuple[ExecutionService, FakeEventPort]:
    monkeypatch.delenv("EUREKA_PROVIDER_CONTRACT", raising=False)
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": "inst-summarize-failure",
        "EUREKA_AEP_CONTROL": "1",
    })
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                               config=config, runner=runner)
    return service, event_port


def _wait_terminal(service, sid, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if service.state(sid).get("state") == "terminal":
            return True
        time.sleep(0.01)
    return service.state(sid).get("state") == "terminal"


def _make_with_history(service, sid: str) -> str:
    status, frame = service.create_session(
        {"agent": "eureka", "model": dict(_MODEL), "session_id": sid})
    assert status in (200, 201), frame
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


# ---------------------------------------------------------------- C1-a 模型失败
def test_summarize_model_failure_is_503_and_writes_failed_event(monkeypatch):
    """模型调用失败 → 503 EUREKA_NOT_READY；写 ``session.compaction.failed``；无 committed。

    语义变更（2026-12-10 事务化，人类批准）：失败不再“什么都不写”，而是 carrier run 内落
    failed 事件并以 terminal(completed) 收口 carrier；**不** commit、不截断、旧摘要保持。
    """
    runner = _ScriptedRunner([
        "assistant-answer",                          # prompt
        ModelCallError("model_http_500", "upstream 500"),  # summarize
    ])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, "ses_" + "d" * 20)
    before_terminals = len(_terminals(service, sid))

    with pytest.raises(ExecutionError) as failed:
        service.summarize(sid, {})
    exc = failed.value
    assert exc.status == 503, f"应 503 语义，实际 {exc.status}"
    assert exc.code == "EUREKA_NOT_READY"
    assert (exc.details or {}).get("reason") == "model_http_500", exc.details

    # 无 committed；carrier opener 已落账；failed 事件可见；carrier 以 terminal 收口。
    assert _compactions(service, sid) == []
    assert _openers(service, sid), "carrier opener 应已落账"
    fails = [e for e in _events(service, sid) if e["type"] == "session.compaction.failed"]
    assert fails and fails[-1]["data"]["error_code"] == "model_http_500", fails
    assert len(_terminals(service, sid)) == before_terminals + 1, "carrier 必须以 terminal 收口"

    # 不残留 busy；旧摘要（此处 None）保持。
    sess = service._get_for_write(sid)
    assert sess.state == "terminal"
    assert sess.compaction is None
    assert service.state(sid).get("state") == "terminal"


# ------------------------------------------------- C1-b opener 之后 commit 失败
def test_summarize_commit_failure_does_not_apply_keeps_old(monkeypatch):
    """commit 落账失败 → operation failed、**不**设置 ``sess.compaction``、旧摘要保持、可重试。

    语义变更（2026-12-10）：commit 失败不再补 terminal(failed)（会话语义失败会误导）；
    carrier 以 terminal(completed) 收口，失败语义落在 ``session.compaction.failed`` 与
    operation state。成功 commit 后收尾失败也**不得**回滚摘要（见 lifecycle 用例 7）。
    """
    runner = _ScriptedRunner([
        "assistant-answer", "OLD-SUMM", "assistant-2", "NEW-ATTEMPT", "RETRY-SUM",
    ])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, "ses_" + "e" * 20)
    assert service.summarize(sid, {}) == (200, True)  # OLD-SUMM 已应用
    service.prompt(sid, {"text": "second-turn"})
    assert _wait_terminal(service, sid)

    real_append = service._durable_append_locked

    def boom(sess, event_type, data):
        if event_type == "session.compaction":
            raise OSError("durable append 故障注入")
        return real_append(sess, event_type, data)

    monkeypatch.setattr(service, "_durable_append_locked", boom)

    with pytest.raises(ExecutionError) as failed:
        service.summarize(sid, {})
    assert (failed.value.details or {}).get("reason") == "commit_failed", failed.value.details

    events = _events(service, sid)
    assert events[-1]["type"] == "session.terminal", events[-1]
    assert events[-1]["data"]["reason"] == "completed", "carrier 收口用 completed，不伪造 failed"
    assert _openers(service, sid), "失败发生前 carrier opener 应已落账"
    assert [c["data"]["summary"] for c in _compactions(service, sid)] == ["OLD-SUMM"]
    fails = [e for e in events if e["type"] == "session.compaction.failed"]
    assert fails and fails[-1]["data"]["error_code"] == "commit_failed"

    sess = service._get_for_write(sid)
    assert sess.state == "terminal"
    assert sess.compaction["summary"] == "OLD-SUMM", "commit 失败不得覆盖已应用摘要"
    assert service.state(sid).get("state") == "terminal"  # 不残留 busy

    monkeypatch.setattr(service, "_durable_append_locked", real_append)
    assert service.summarize(sid, {}) == (200, True)
    assert _compactions(service, sid)[-1]["data"]["summary"] == "RETRY-SUM"


# ------------------------------------------------------------ C2 空摘要 / 空白
@pytest.mark.parametrize("empty_text", ["", "   ", "\n\t  \r\n"])
def test_summarize_empty_summary_is_same_failure_family(monkeypatch, empty_text):
    """空摘要 → 503 empty_summary；写 failed 事件；不覆盖既有有效压缩态；可重试。"""
    runner = _ScriptedRunner([
        "assistant-answer",     # prompt 1
        "GOOD-SUMMARY",         # 第一次 summarize 成功
        "assistant-2",          # prompt 2（制造新内容，避免 only_summary）
        empty_text,             # 第二次 summarize 空摘要
        "RETRY-SUMMARY",        # 重试成功（验证无残留 busy）
    ])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, "ses_" + "f" * 20)

    status, payload = service.summarize(sid, {})
    assert status == 200 and payload is True
    assert len(_compactions(service, sid)) == 1

    service.prompt(sid, {"text": "second-turn"})
    assert _wait_terminal(service, sid)
    terminals_before_empty = len(_terminals(service, sid))

    with pytest.raises(ExecutionError) as failed:
        service.summarize(sid, {})
    exc = failed.value
    assert exc.status == 503
    assert exc.code == "EUREKA_NOT_READY"
    assert (exc.details or {}).get("reason") == "empty_summary", exc.details

    # 不写 committed、不破坏既有压缩态；carrier 以 terminal 收口（+1）。
    assert [c["data"]["summary"] for c in _compactions(service, sid)] == ["GOOD-SUMMARY"]
    assert len(_terminals(service, sid)) == terminals_before_empty + 1
    fails = [e for e in _events(service, sid) if e["type"] == "session.compaction.failed"]
    assert fails and fails[-1]["data"]["error_code"] == "empty_summary"
    assert service._get_for_write(sid).compaction["summary"] == "GOOD-SUMMARY"
    assert service.state(sid).get("state") == "terminal"

    # 失败后立即可重试成功（证明无残留 busy / 无中毒状态）。
    assert service.summarize(sid, {}) == (200, True)
    assert _compactions(service, sid)[-1]["data"]["summary"] == "RETRY-SUMMARY"


# ------------------------------------------------- C3 失败后可继续 + rewind 不污染
def test_summarize_failure_leaves_session_promptable(monkeypatch):
    """模型失败后：会话不残留 busy，新 prompt 可正常走完并落 terminal。"""
    runner = _ScriptedRunner([
        "assistant-answer",
        ModelCallError("model_timeout", "读流超时"),
        "assistant-answer-2",
    ])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, "ses_" + "a" * 19 + "1")

    with pytest.raises(ExecutionError):
        service.summarize(sid, {})
    assert service.state(sid).get("state") == "terminal"

    service.prompt(sid, {"text": "second-turn"})
    assert _wait_terminal(service, sid), "失败后新 prompt 未到终态"
    assert service.state(sid).get("state") == "terminal"
    # 新 run 的 user 消息未被隐藏 opener 污染。
    users = [e for e in _events(service, sid)
             if e["type"] == "message.user" and not (e["data"] or {}).get("compaction")]
    assert [u["data"]["text"] for u in users] == ["hello-original-goal", "second-turn"]


def test_summarize_failure_does_not_block_rewind(monkeypatch):
    """模型失败后 rewind 共享路径不被误判 busy（不互相污染）。"""
    runner = _ScriptedRunner([
        "assistant-answer",
        ModelCallError("model_blocked", "被策略阻断"),
    ])
    service, _port = _make_service(monkeypatch, runner)
    sid = _make_with_history(service, "ses_" + "b" * 19 + "1")

    with pytest.raises(ExecutionError):
        service.summarize(sid, {})
    assert service.state(sid).get("state") == "terminal"

    target = next(e["seq"] for e in _events(service, sid)
                  if e["type"] == "message.user")
    status, body = service.rewind(sid, {"before_seq": int(target)})
    assert status == 200, body
    assert body["ok"] is True and int(body["removed_events"]) > 0
    assert body.get("code") != "EUREKA_REWIND_BUSY"
    assert service.state(sid).get("state") != "busy"
