"""模块17 · 四轴 execution 事件语义（红先证套件：task 豁免 / reasoning-only / 瞬态 / 用户 stop）。

对应设计档 `.trae/documents/20261213_模块17_会话状态机四轴reducer设计.md`
  §六-4 suspended≠stalled / §六-5 completed=真完成 / §六-6 瞬态≠硬失败 /
  §八 终态判定口径 / §十一 3·4·5·6。

两跑制（同文件 RED+GREEN，确定性复算，不依赖环境开关）：

3. ``suspended(task)`` + 活子叶 → reconcile 判合法等待（skipped=task_wait），不写 terminal；
   RED 覆写 ``_session_in_task_wait`` 返回 False，证明会误写 interrupted。
4. reasoning-only turn → ``terminal(interrupted, resumable=true)``，不是 completed；
   RED 覆写 ``_is_reasoning_only_response`` 返回 False（旧阈值），证明会误判 completed。
5. 瞬态模型码 / ``TX_UNAVAILABLE`` → ``terminal(interrupted, resumable=true)``、无 error_code；
   RED 用改前 ``_fail_model``（无瞬态分支）证明会误写 failed。
6. 用户 ``interrupt()`` → ``terminal(interrupted, resumable=false)``，不续跑；
   RED 覆写 ``_terminate_locked`` 丢弃 resumable，证明会误落可续。

时间墙：session/conftest.py（单案 ≤30s / 整轮 ≤120s，代码级）；本文件只走内存 FakeEventPort，
不 spawn UI / 不建长循环。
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
    _BUSY,
    _TERMINAL,
    LIVENESS_SUSPENDED,
    SUSPEND_KIND_TASK,
)
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_LEASE_TTL_MS = 30000


class _ClockPort(FakeEventPort):
    """FakeEventPort + 可控时钟（lease 过期用 fake clock 推进，不 sleep）。"""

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


class _ReasoningOnlyRunner:
    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        return ModelResponse(text="thinking about the plan...", tool_calls=[],
                             usage={"prompt_tokens": 1}, latency_ms=1,
                             http_status=200, model="scripted",
                             reasoning="thinking about the plan...")


class _NoReasoningGuardService(ExecutionService):
    """反事实（模拟旧阈值）：关闭 reasoning-only 守卫 → 半成品被当 completed。"""

    @staticmethod
    def _is_reasoning_only_response(response) -> bool:  # noqa: ANN001 - 反事实桩
        return False


class _LegacyFailModelService(ExecutionService):
    """反事实（改前）：``_fail_model`` 无瞬态分支，一律写 failed。"""

    def _fail_model(self, sess, error_code, *, http_status=None, latency_ms=None,
                    ttft_ms=None, error_details=None):  # noqa: ANN001 - 反事实桩
        with sess.lock:
            if sess.state == _TERMINAL:
                return
            sess.last_error = error_code
            self._terminate_locked(sess, "failed", error_code=error_code,
                                   error_details=error_details)


class _DropResumableService(ExecutionService):
    """反事实（改前）：``_terminate_locked`` 丢弃 resumable → 用户 stop 被误判可续。"""

    def _terminate_locked(self, sess, reason, interrupt_id=None, error_code=None,
                          error_details=None, resumable=None):  # noqa: ANN001 - 反事实桩
        return super()._terminate_locked(
            sess, reason, interrupt_id, error_code=error_code,
            error_details=error_details, resumable=None)


class _NoTaskWaitService(ExecutionService):
    """反事实：关闭 task 等待豁免 → reconcile 把「父等子」误写成 interrupted。"""

    def _session_in_task_wait(self, session_id, *, events=None, _seen=None):  # noqa: ANN001
        return False


class _LegacyReclaimService(ExecutionService):
    """反事实（组级包 v2 之前）：reclaim 写 ``status(idle, lease_expired)``、不写终态、不入队。"""

    def _reclaim_locked(self, sess, lease, now):  # noqa: ANN001 - 反事实桩（旧行为）
        with sess.lock:
            old_token = int(sess.fencing_token)
        self.port.append(Envelope(
            aggregate_id=sess.session_id,
            type="session.status",
            data={"sessionID": sess.session_id, "status": "idle",
                  "reason": "lease_expired"},
            fencing_token=old_token,
        ))
        with sess.lock:
            sess.state = "idle"
            sess.last_status_reason = "lease_expired"
            sess.interrupted_resumable = False
        if self.pool is not None:
            self.pool.mark_state(sess.session_id, "idle")
        return {"session_id": sess.session_id, "reclaimed": True,
                "reason": "lease_expired", "state": "idle"}


def _make_service(port, runner, *, eid: str = "fa", service_cls=ExecutionService):
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(port, executor_id=eid, pool=pool, lease_ttl_ms=_LEASE_TTL_MS)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1", "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": f"fa-{eid}",
    })
    service = service_cls(port=port, pool=pool, controller=controller,
                          config=config, runner=runner, auto_resume=False)
    return service, pool, controller


def _create(service, sid: str, parent: str | None = None):
    body = {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}, "session_id": sid}
    if parent:
        body["parentID"] = parent
    status, frame = service.create_session(body)
    assert status == 201, frame
    return service._sessions[sid]


def _create_busy(service, sid: str):
    sess = _create(service, sid)
    with sess.lock:
        sess.state = _BUSY
    return sess


def _run_turn(service):
    sid = new_session_id()
    sess = _create(service, sid)
    status, body = service.prompt(sid, {"text": "go"})
    assert status == 202, body
    if sess.worker is not None:
        sess.worker.join(timeout=10)
    return sess


def _terminal_rows(port: FakeEventPort, sid: str) -> list[dict]:
    return [row for row in port.events_for(sid) if row.get("type") == "session.terminal"]


def _assert_task_wait_exempt(summary: dict, port: FakeEventPort, sid: str) -> None:
    """判据（GREEN）：合法 task 等待 → skipped=task_wait、无 terminal。"""
    assert summary["interrupted"] == 0, summary
    assert summary["sessions"][0].get("skipped") == "task_wait", summary
    assert _terminal_rows(port, sid) == [], "task 等待不得写终态"


def _assert_reasoning_only_interrupted(rows: list[dict]) -> None:
    """判据（GREEN）：reasoning-only → interrupted + resumable=true（非 completed）。"""
    assert len(rows) == 1, rows
    data = rows[0]["data"]
    assert data.get("reason") == "interrupted", data
    assert data.get("resumable") is True, data
    assert data.get("error_code") is None, data


def _assert_transient_interrupted(rows: list[dict]) -> None:
    """判据（GREEN）：瞬态 → interrupted + resumable=true + 无 error_code（非 failed）。"""
    assert len(rows) == 1, rows
    data = rows[0]["data"]
    assert data.get("reason") == "interrupted", data
    assert data.get("resumable") is True, data
    assert data.get("error_code") is None, data


def _assert_user_stop_not_resumable(rows: list[dict], sess) -> None:
    """判据（GREEN）：用户 stop → interrupted + resumable=false（永久终态）。"""
    assert len(rows) == 1, rows
    data = rows[0]["data"]
    assert data.get("reason") == "interrupted", data
    assert data.get("resumable") is False, data
    assert sess.interrupted_resumable is False, sess.interrupted_resumable


def _legacy_reclaim_status_rows(port: FakeEventPort, sid: str) -> list[dict]:
    return [
        row for row in port.events_for(sid)
        if row.get("type") == "session.status"
        and (row.get("data") or {}).get("status") == "idle"
        and (row.get("data") or {}).get("reason") == "lease_expired"
    ]


def _assert_reclaim_resumable(port: FakeEventPort, svc, sid: str, sess) -> None:
    """判据（GREEN）：reclaim = 恰一条 interrupted(resumable=true) 终态 + P3 入队，无 legacy idle。"""
    terminals = _terminal_rows(port, sid)
    assert len(terminals) == 1, terminals
    data = terminals[0]["data"]
    assert data.get("reason") == "interrupted", data
    assert data.get("resumable") is True, data
    assert _legacy_reclaim_status_rows(port, sid) == [], "reclaim 不得再写 status(idle, lease_expired)"
    assert sess.state == _TERMINAL, sess.state
    assert sess.interrupted_resumable is True, sess.interrupted_resumable
    assert sid in svc._resume_queued, "可续中断落账后应入 P3 requeue"
    assert svc._resumable_state_locked(sess)[0] is True, "应可被 P3 续跑"


# ---------------------------------------------------------------------------
# 3. suspended(task) 豁免
# ---------------------------------------------------------------------------
def _seed_task_wait_parent(port: _ClockPort, svc, parent_sid: str, child_sid: str):
    parent = _create(svc, parent_sid)
    _create(svc, child_sid, parent_sid)
    with parent.lock:
        parent.liveness_state = LIVENESS_SUSPENDED
        parent.suspend_kind = SUSPEND_KIND_TASK
    token = int(parent.fencing_token)
    for etype, data in (
        ("message.user", {"message_id": "msg_task_wait", "role": "user", "text": "delegate"}),
        ("session.status", {"sessionID": parent_sid, "status": "busy"}),
    ):
        port.append(Envelope(aggregate_id=parent_sid, type=etype, data=data,
                             fencing_token=token))
    return parent


def test_green_task_wait_reconcile_is_exempt():
    """GREEN：父 suspended(task) + 活子叶 → reconcile 判合法等待，不写 terminal。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _OkRunner())
    try:
        parent_sid = new_session_id()
        child_sid = new_session_id()
        _seed_task_wait_parent(port, svc, parent_sid, child_sid)
        summary = svc.reconcile_startup_orphans(session_ids=[parent_sid])
        _assert_task_wait_exempt(summary, port, parent_sid)
    finally:
        svc.shutdown()


def test_red_without_task_wait_guard_interrupts_parent():
    """RED：关闭 task 等待豁免 → 父等子被误写 interrupted（判据实际 AssertionError）。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _OkRunner(), eid="fa-notask",
                                            service_cls=_NoTaskWaitService)
    try:
        parent_sid = new_session_id()
        child_sid = new_session_id()
        _seed_task_wait_parent(port, svc, parent_sid, child_sid)
        port.advance(_LEASE_TTL_MS + 1000)  # 租约过期，去掉「活租约」跳过分支
        summary = svc.reconcile_startup_orphans(session_ids=[parent_sid])
        terminals = _terminal_rows(port, parent_sid)
        assert summary["interrupted"] == 1, summary
        assert len(terminals) == 1, terminals
        assert (terminals[0].get("data") or {}).get("reason") == "interrupted", terminals
        with pytest.raises(AssertionError):
            _assert_task_wait_exempt(summary, port, parent_sid)
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 4. reasoning-only → 可续中断
# ---------------------------------------------------------------------------
def test_green_reasoning_only_is_resumable_interrupted():
    """GREEN：只思考没行动的 stop → interrupted(event resumable=true)，非 completed。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _ReasoningOnlyRunner(), eid="fa-ro")
    try:
        sess = _run_turn(svc)
        _assert_reasoning_only_interrupted(_terminal_rows(port, sess.session_id))
        assert sess.terminal_reason == "interrupted", sess.terminal_reason
        assert sess.interrupted_resumable is True
    finally:
        svc.shutdown()


def test_red_without_reasoning_guard_marks_completed():
    """RED：旧阈值（无 reasoning-only 守卫）→ 半成品被判 completed（判据实际 AssertionError）。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _ReasoningOnlyRunner(), eid="fa-ro-red",
                                            service_cls=_NoReasoningGuardService)
    try:
        sess = _run_turn(svc)
        rows = _terminal_rows(port, sess.session_id)
        assert len(rows) == 1, rows
        assert (rows[0].get("data") or {}).get("reason") == "completed", rows
        with pytest.raises(AssertionError):
            _assert_reasoning_only_interrupted(rows)
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 5. 瞬态 → 可续非 failed
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("code", ["model_stream_interrupted", "TX_UNAVAILABLE"])
def test_green_transient_model_failure_is_resumable_interrupted(code):
    """GREEN：瞬态模型码 / TX_UNAVAILABLE → interrupted(resumable=true)，无 error_code。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _OkRunner(), eid=f"fa-tx-{code}")
    try:
        sess = _create_busy(svc, new_session_id())
        svc._fail_model(sess, code)
        _assert_transient_interrupted(_terminal_rows(port, sess.session_id))
        assert sess.terminal_reason == "interrupted", sess.terminal_reason
        assert sess.interrupted_resumable is True
    finally:
        svc.shutdown()


def test_red_without_transient_branch_marks_failed():
    """RED：改前无瞬态分支的 ``_fail_model`` → 瞬态码被误写 failed（判据实际 AssertionError）。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _OkRunner(), eid="fa-tx-red",
                                            service_cls=_LegacyFailModelService)
    try:
        sess = _create_busy(svc, new_session_id())
        svc._fail_model(sess, "model_stream_interrupted")
        rows = _terminal_rows(port, sess.session_id)
        assert len(rows) == 1, rows
        assert (rows[0].get("data") or {}).get("reason") == "failed", rows
        with pytest.raises(AssertionError):
            _assert_transient_interrupted(rows)
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 6. 用户 stop 不可续
# ---------------------------------------------------------------------------
def test_green_user_interrupt_is_not_resumable():
    """GREEN：用户显式 stop → interrupted(resumable=false)，不续跑。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _OkRunner(), eid="fa-stop")
    try:
        sess = _create_busy(svc, new_session_id())
        status, body = svc.interrupt(sess.session_id, {})
        assert status == 202, body
        _assert_user_stop_not_resumable(_terminal_rows(port, sess.session_id), sess)
        assert sess.session_id not in svc._resume_queued, "用户 stop 不得入 requeue"
    finally:
        svc.shutdown()


def test_red_dropped_resumable_marks_user_stop_resumable():
    """RED：``_terminate_locked`` 丢弃 resumable → 用户 stop 误落 resumable=true（判据能红）。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _OkRunner(), eid="fa-stop-red",
                                            service_cls=_DropResumableService)
    try:
        sess = _create_busy(svc, new_session_id())
        status, body = svc.interrupt(sess.session_id, {})
        assert status == 202, body
        rows = _terminal_rows(port, sess.session_id)
        assert len(rows) == 1, rows
        data = rows[0].get("data") or {}
        assert data.get("reason") == "interrupted", data
        assert data.get("resumable") is True, data  # 反事实：resumable 被丢弃 → 缺省可续
        assert sess.interrupted_resumable is True
        with pytest.raises(AssertionError):
            _assert_user_stop_not_resumable(rows, sess)
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 7. reclaim（租约过期）= 可续终态 + P3 唤醒（组级包 v2 人类裁决）
# ---------------------------------------------------------------------------
def test_green_reclaim_writes_resumable_terminal_and_requeues():
    """GREEN：过期租约 reclaim → interrupted(resumable=true) 终态 + P3 入队，无 legacy idle。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _OkRunner(), eid="fa-reclaim")
    try:
        sess = _create_busy(svc, new_session_id())
        port.advance(_LEASE_TTL_MS + 1000)  # 可控时钟：lease 过期（不 sleep）
        # K2：lease_expired 单证只 fence；仅独立死亡证据才允许 reclaim（本用例验证后者可续终态+入队）。
        assert svc.reclaim_expired_leases(session_ids=[sess.session_id])["reclaimed"] == 0
        summary = svc.reclaim_expired_leases(
            session_ids=[sess.session_id],
            death_evidence={"independent": True, "reason": "process_exit"})
        assert summary["reclaimed"] == 1, summary
        _assert_reclaim_resumable(port, svc, sess.session_id, sess)
    finally:
        svc.shutdown()


def test_red_legacy_reclaim_leaves_idle_without_terminal():
    """RED：旧 reclaim（status idle / 不写终态 / 不入队）→ GREEN 判据实际 AssertionError。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _OkRunner(), eid="fa-reclaim-red",
                                            service_cls=_LegacyReclaimService)
    try:
        sess = _create_busy(svc, new_session_id())
        port.advance(_LEASE_TTL_MS + 1000)
        summary = svc.reclaim_expired_leases(
            session_ids=[sess.session_id],
            death_evidence={"independent": True, "reason": "process_exit"})
        assert summary["reclaimed"] == 1, summary
        # 缺陷本体：无终态、写 legacy idle、内存 idle、未入队。
        assert _terminal_rows(port, sess.session_id) == [], "旧 reclaim 不应写终态"
        assert len(_legacy_reclaim_status_rows(port, sess.session_id)) == 1
        assert sess.state == "idle", sess.state
        assert sess.interrupted_resumable is False
        assert sess.session_id not in svc._resume_queued
        with pytest.raises(AssertionError):
            _assert_reclaim_resumable(port, svc, sess.session_id, sess)
    finally:
        svc.shutdown()


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
