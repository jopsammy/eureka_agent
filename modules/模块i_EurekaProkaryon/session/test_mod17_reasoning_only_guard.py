"""模块17 · reasoning-only 守卫（红先证套件）：只思考没行动的 stop 不得判 completed。

对应契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`
  §二 B（不假绿 / unknown≠completed）；§九 INV-4 resume-not-redo。

判据（两跑制 RED/GREEN）：
1. `_is_reasoning_only_response`：text==reasoning 或 text 空 → True；实质答复 → False。
2. 只 reasoning 的轮次 → 终态 `interrupted`（可续、requeue），**不是** completed。
3. 有实质最终答复的轮次 → 终态 `completed`（正向对照，证明守卫不是把一切都判中断）。
"""

from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_LEASE_TTL_MS = 30000


class _ClockPort(FakeEventPort):
    def __init__(self) -> None:
        super().__init__()
        self._now = 1_800_000_000_000

    def now_ms(self) -> int:
        return int(self._now)


class _ReasoningOnlyRunner:
    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        return ModelResponse(text="thinking about the plan...", tool_calls=[],
                             usage={"prompt_tokens": 1}, latency_ms=1,
                             http_status=200, model="scripted",
                             reasoning="thinking about the plan...")


class _AnswerRunner:
    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        return ModelResponse(text="here is the final answer", tool_calls=[],
                             usage={"prompt_tokens": 1}, latency_ms=1,
                             http_status=200, model="scripted")


def _make_service(port, runner, *, eid: str):
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(port, executor_id=eid, pool=pool, lease_ttl_ms=_LEASE_TTL_MS)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1", "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": f"ro-{eid}",
    })
    service = ExecutionService(port=port, pool=pool, controller=controller,
                               config=config, runner=runner, auto_resume=False)
    return service, pool, controller


def _run_turn(service):
    sid = new_session_id()
    st, frame = service.create_session(
        {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}, "session_id": sid})
    assert st == 201, frame
    st2, body = service.prompt(sid, {"text": "go"})
    assert st2 == 202, body
    sess = service._sessions[sid]
    if sess.worker is not None:
        sess.worker.join(timeout=10)
    return sess


class _NS:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def test_is_reasoning_only_unit():
    assert ExecutionService._is_reasoning_only_response(_NS(reasoning="CoT", text="CoT")) is True
    assert ExecutionService._is_reasoning_only_response(_NS(reasoning="CoT", text="")) is True
    assert ExecutionService._is_reasoning_only_response(_NS(reasoning="CoT", text="CoT and more")) is True
    assert ExecutionService._is_reasoning_only_response(_NS(reasoning="CoT", text="answer")) is False
    assert ExecutionService._is_reasoning_only_response(_NS(reasoning="", text="answer")) is False


def test_reasoning_only_turn_is_interrupted_not_completed():
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _ReasoningOnlyRunner(), eid="ro-1")
    try:
        sess = _run_turn(svc)
        assert sess.terminal_reason == "interrupted", \
            f"reasoning-only 应中断(可续)，实为 {sess.terminal_reason}"
        assert sess.interrupted_resumable is True
        assert sess.session_id in svc._resume_queued
    finally:
        svc.shutdown()


def test_answering_turn_is_completed():
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _AnswerRunner(), eid="ro-2")
    try:
        sess = _run_turn(svc)
        assert sess.terminal_reason == "completed", \
            f"实质答复应完成，实为 {sess.terminal_reason}"
    finally:
        svc.shutdown()
