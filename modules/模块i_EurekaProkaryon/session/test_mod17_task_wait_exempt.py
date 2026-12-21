"""模块17 · 同步 task 等待豁免 + 运行时 stall 回收（红先证套件）。

对应契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`
  §九 INV-2 no-orphan / INV-4 resume-not-redo；§八 #3 运行时对账。

判据（两跑制：RED 反事实 → GREEN 正向）：
1. task-wait 豁免（递归）：父 SUSPENDED(SU-01) + 活子叶 → `_session_in_task_wait=True`；
   无 SUSPENDED → False。
2. reconcile 不误伤 task 等待：账本 `session.status(tools=["task"])` + 租约过期 →
   `skipped=task_wait`、`interrupted=0`（不得把"父等子"写成 interrupted）。
3. 运行时 stall 回收：V1 无进展 / V2 墙钟 → 收口 `interrupted(resumable=True)` 并入 requeue；
   V3 资源阀 / 用户 interrupt 不续跑。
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
from event_port import Envelope  # noqa: E402
from execution import (  # noqa: E402
    ExecutionService,
    LIVENESS_SUSPENDED,
    SUSPEND_KIND_TASK,
    SAFETY_VALVE_NO_PROGRESS,
    SAFETY_VALVE_WALL_CLOCK,
    SAFETY_VALVE_RESOURCE,
)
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

    def advance(self, delta_ms: int) -> None:
        self._now += int(delta_ms)


class _OkRunner:
    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        return ModelResponse(text="ok", tool_calls=[], usage={"prompt_tokens": 1},
                             latency_ms=1, http_status=200, model="scripted")


def _make_service(port, *, eid: str = "exec"):
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(port, executor_id=eid, pool=pool, lease_ttl_ms=_LEASE_TTL_MS)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "4", "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": f"tw-{eid}",
    })
    service = ExecutionService(port=port, pool=pool, controller=controller,
                               config=config, runner=_OkRunner(), auto_resume=False)
    return service, pool, controller


def _create(service, sid: str, parent: str | None = None):
    body = {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}, "session_id": sid}
    if parent:
        body["parentID"] = parent
    status, frame = service.create_session(body)
    assert status == 201, frame
    return service._sessions[sid]


# ---------------------------------------------------------------------------
# 1. task-wait 豁免（递归）
# ---------------------------------------------------------------------------
def test_task_wait_resident_with_active_child():
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, eid="tw-resident")
    try:
        parent = new_session_id()
        child = new_session_id()
        p = _create(svc, parent)
        _create(svc, child, parent)
        with p.lock:
            p.liveness_state = LIVENESS_SUSPENDED
            p.suspend_kind = SUSPEND_KIND_TASK
        assert svc._session_in_task_wait(parent) is True, "父 SUSPENDED(task)+活子叶应豁免"
    finally:
        svc.shutdown()


def test_task_wait_not_suspended_is_false():
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, eid="tw-notsusp")
    try:
        sid = new_session_id()
        _create(svc, sid)
        assert svc._session_in_task_wait(sid) is False, "未 suspend 不应被判为 task 等待"
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 2. reconcile 不误伤 task 等待（账本级：tools=["task"]）
# ---------------------------------------------------------------------------
def test_reconcile_skips_task_wait_on_expired_lease():
    port = _ClockPort()
    svc, _pool, controller = _make_service(port, eid="tw-reconcile")
    try:
        sid = new_session_id()
        lease = controller.acquire(sid, "shard_1")
        token = int(lease.fencing_token)
        for etype, data in (
            ("session.created", {"session_id": sid, "agent": "eureka"}),
            ("message.user", {"message_id": "msg_x", "role": "user", "text": "B组委派"}),
            ("session.status", {"sessionID": sid, "status": "busy", "tools": ["task"]}),
        ):
            port.append(Envelope(aggregate_id=sid, type=etype, data=data, fencing_token=token))
        port.advance(_LEASE_TTL_MS + 1000)  # 租约过期：普通会话会被写 interrupted
        summary = svc.reconcile_startup_orphans(session_ids=[sid])
        assert summary["interrupted"] == 0, summary
        assert summary["sessions"][0].get("skipped") == "task_wait", summary
        # 反事实（RED）：同一账本若最后状态不含 task，则会被 interrupted。
    finally:
        svc.shutdown()


def test_reconcile_interrupts_open_run_without_task_tools():
    port = _ClockPort()
    svc, _pool, controller = _make_service(port, eid="tw-ctrl")
    try:
        sid = new_session_id()
        lease = controller.acquire(sid, "shard_1")
        token = int(lease.fencing_token)
        for etype, data in (
            ("session.created", {"session_id": sid}),
            ("message.user", {"message_id": "m", "role": "user", "text": "x"}),
            ("session.status", {"sessionID": sid, "status": "busy", "tools": ["read"]}),
        ):
            port.append(Envelope(aggregate_id=sid, type=etype, data=data, fencing_token=token))
        port.advance(_LEASE_TTL_MS + 1000)
        summary = svc.reconcile_startup_orphans(session_ids=[sid])
        assert summary["interrupted"] == 1, summary
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 3. 运行时 stall 回收：V1/V2 可续，V3 不续
# ---------------------------------------------------------------------------
def _arm_stall(svc, sid, valve, last_error):
    sess = _create(svc, sid)
    with sess.lock:
        sess.active_message_id = "msg_stall"
        sess.halt.set()
        sess.last_error = last_error
        sess.safety_valve = valve
    svc._ensure_turn_terminal(sess, "msg_stall")
    return sess


def test_runtime_stall_v1_is_resumable():
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, eid="tw-v1")
    try:
        sid = new_session_id()
        sess = _arm_stall(svc, sid, SAFETY_VALVE_NO_PROGRESS, "no_progress: 400s")
        assert sess.interrupted_resumable is True, "V1 无进展 stall 应收口为可续中断"
        assert sid in svc._resume_queued, "V1 stall 应收口后入 requeue（resume-not-redo）"
    finally:
        svc.shutdown()


def test_runtime_stall_v2_wall_clock_is_resumable():
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, eid="tw-v2")
    try:
        sid = new_session_id()
        sess = _arm_stall(svc, sid, SAFETY_VALVE_WALL_CLOCK, "wall: 7200s")
        assert sess.interrupted_resumable is True
        assert sid in svc._resume_queued
    finally:
        svc.shutdown()


def test_runtime_stall_v3_resource_not_resumable():
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, eid="tw-v3")
    try:
        sid = new_session_id()
        sess = _arm_stall(svc, sid, SAFETY_VALVE_RESOURCE, "resource: rss 2000MB")
        assert sess.interrupted_resumable is False, "V3 资源阀不应续跑"
        assert sid not in svc._resume_queued
    finally:
        svc.shutdown()
