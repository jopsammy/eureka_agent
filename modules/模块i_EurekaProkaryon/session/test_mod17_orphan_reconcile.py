"""模块17 #3 · execution 孤儿对账 / 可续中断 / 不吞错（红先证套件）。

对应契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`
  §二 2.2 轴 B（B1 transport-never-terminal / B2 异常非终态 / B4 终态恰一次）
  §六-4 never-orphan；§八 #3；§九 INV-2 no-orphan / INV-3 transport-never-terminal。

四组判据（两跑制：RED 反事实 → GREEN 正向）：
1. INV-2 no-orphan：mid-stream 硬杀后账本「opened run 无 terminal」真实存在（RED 计数 > 0），
   `reconcile_startup_orphans` 后每条均有 `session.terminal(interrupted)`（可续）→ 计数 = 0。
2. #3.2 不吞错：`request_terminal` 注入非 SESSION_TERMINAL 失败 → 置 `terminal_pending`、保持
   非 terminal、发出 probe（不静默假绿）；不得伪造 completed/failed。
3. #3.3 reclaim 可续中断（组级包 v2）：`lease_expired` 回收落
   `session.terminal(interrupted, resumable=true)`，读面 `resumable=True`，并 `enqueue_resume`
   唤醒 P3；不再写 `session.status(idle, lease_expired)`。
4. #3.4 work⊥connection：worker 独立于 SSE/HTTP 连接——无任何订阅者时回合仍收口 completed。

窗口常量标定：`_LEASE_TTL_MS=30000`（与生产 ExecConfig 默认 TTL 同量级，用可控时钟推进过期，
仅验证「过期后可接管」，不验证真实时长）；`_WAIT_S=10`（pacing 7×1s + slack ≈ 10s）。
时间墙：session/conftest.py（单案 ≤30s / 整轮 ≤120s，代码级）。
"""

from __future__ import annotations

import os
import sys
import time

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
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_LEASE_TTL_MS = 30000
_WAIT_S = 10.0


class _ClockPort(FakeEventPort):
    """FakeEventPort + 可控时钟（lease 过期用 fake clock 推进，不 sleep）。"""

    def __init__(self) -> None:
        super().__init__()
        self._now = int(time.time() * 1000)

    def now_ms(self) -> int:
        return int(self._now)

    def advance(self, delta_ms: int) -> None:
        self._now += int(delta_ms)


class _FailTerminalPort(_ClockPort):
    """`request_terminal` 恒定失败（模拟 fence / append 写不进）。"""

    def request_terminal(self, **_kwargs):
        from errors import ExecutionError
        raise ExecutionError("EUREKA_NOT_READY", "injected terminal write failure")


class _OkRunner:
    """立即返回一条 assistant 响应的脚本 runner（无工具调用）。"""

    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        return ModelResponse(text="mod17-done", tool_calls=[], usage={"prompt_tokens": 1},
                             latency_ms=1, http_status=200, model="scripted")


def _make_service(port, *, executor_id: str = "exec", runner=None):
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(port, executor_id=executor_id, pool=pool,
                               lease_ttl_ms=_LEASE_TTL_MS)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "4", "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": f"mod17-{executor_id}",
    })
    service = ExecutionService(port=port, pool=pool, controller=controller,
                               config=config, runner=runner, auto_resume=False)
    return service, pool, controller


def _terminal_rows(port: FakeEventPort, sid: str) -> list[dict]:
    return [row for row in port.events_for(sid) if row.get("type") == "session.terminal"]


def _seed_open_run(port: _ClockPort, controller: AepController, sid: str) -> int:
    """手工构造「mid-stream 硬杀」残留账本：created + user + status(busy)，无 terminal。"""
    lease = controller.acquire(sid, "shard_1")
    token = int(lease.fencing_token)
    for etype, data in (
        ("session.created", {"session_id": sid, "agent": "eureka",
                             "model_provider": "p", "model_id": "m"}),
        ("message.user", {"message_id": "msg_orphan", "role": "user", "text": "mid-stream"}),
        ("session.status", {"sessionID": sid, "status": "busy"}),
    ):
        port.append(Envelope(aggregate_id=sid, type=etype, data=data, fencing_token=token))
    return token


# ---------------------------------------------------------------------------
# 1. INV-2 no-orphan
# ---------------------------------------------------------------------------
def test_inv2_no_orphan_after_startup_reconcile():
    port = _ClockPort()
    sid = new_session_id()
    _svc_a, _pool_a, controller_a = _make_service(port, executor_id="exec-a")
    try:
        _seed_open_run(port, controller_a, sid)
        # 硬杀：不写 terminal。模拟重启：新实例 + 账本遗留过期租约。
        port.advance(_LEASE_TTL_MS + 1000)

        # RED：重启后「opened run 无 terminal」真实存在（缺陷计数 > 0）。
        events_before = port.events_for(sid)
        kind_before, resumable_before = ExecutionService._classify_ledger_run(events_before)
        assert kind_before == "open_without_terminal", kind_before
        assert resumable_before is True
        assert len(_terminal_rows(port, sid)) == 0, "RED：硬杀残留不应已有终态"

        svc_b, _pool_b, _controller_b = _make_service(port, executor_id="exec-b")
        try:
            summary = svc_b.reconcile_startup_orphans(session_ids=[sid])
            events_after = port.events_for(sid)
            kind_after, _res = ExecutionService._classify_ledger_run(events_after)
            terminals = _terminal_rows(port, sid)
            # GREEN：对账后每条 running 均有 terminal(interrupted/可续) → 孤儿计数 = 0。
            assert summary["interrupted"] == 1, summary
            assert kind_after == "closed", kind_after
            assert len(terminals) == 1, terminals
            assert (terminals[0].get("data") or {}).get("reason") == "interrupted", terminals
            assert summary["sessions"][0].get("resumable") is True
            # 幂等：再次对账不重复写（run 级终态恰一次）。
            summary2 = svc_b.reconcile_startup_orphans(session_ids=[sid])
            assert summary2["interrupted"] == 0, summary2
            assert len(_terminal_rows(port, sid)) == 1
        finally:
            svc_b.shutdown()
    finally:
        _svc_a.shutdown()


def test_reconcile_skips_live_lease_and_never_started():
    """不打断活回合（未过期 active lease）+ 未启动（仅 created）不误判孤儿。"""
    port = _ClockPort()
    live_sid = new_session_id()
    created_sid = new_session_id()
    svc, _pool, controller = _make_service(port, executor_id="exec-live")
    try:
        _seed_open_run(port, controller, live_sid)  # 未过期 lease → live
        lease = controller.acquire(created_sid, "shard_1")
        port.append(Envelope(aggregate_id=created_sid, type="session.created",
                             data={"session_id": created_sid},
                             fencing_token=int(lease.fencing_token)))
        summary = svc.reconcile_startup_orphans(session_ids=[live_sid, created_sid])
        skipped = {row["session_id"]: row.get("skipped") for row in summary["sessions"]}
        assert summary["interrupted"] == 0, summary
        assert skipped.get(live_sid) == "live_lease", skipped
        assert skipped.get(created_sid) == "never_started", skipped
        assert _terminal_rows(port, live_sid) == []
        assert _terminal_rows(port, created_sid) == []
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 2. #3.2 不吞错
# ---------------------------------------------------------------------------
def test_non_terminal_error_sets_terminal_pending_not_fake_green():
    port = _FailTerminalPort()
    svc, _pool, _controller = _make_service(port, executor_id="exec-pending",
                                            runner=_OkRunner())
    try:
        sid = new_session_id()
        status, frame = svc.create_session(
            {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}, "session_id": sid})
        assert status == 201, frame
        status, body = svc.prompt(sid, {"text": "will-fail-terminal"})
        assert status == 202, body
        sess = svc._sessions[sid]
        worker = sess.worker
        if worker is not None:
            worker.join(timeout=_WAIT_S)
        # 不静默假绿：标 pending、保持非 terminal、无伪造终态。
        assert sess.terminal_pending is True, "非 SESSION_TERMINAL 失败被静默吞（应置 terminal_pending）"
        assert sess.state != "terminal", sess.state
        assert _terminal_rows(port, sid) == [], "不得伪造终态"
        assert sess.frame().get("terminal_pending") is True
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 3. #3.3 reclaim 可续标记
# ---------------------------------------------------------------------------
def test_reclaim_marks_interrupted_resumable_with_terminal():
    port = _ClockPort()
    svc, _pool, controller = _make_service(port, executor_id="exec-reclaim")
    try:
        sid = new_session_id()
        status, frame = svc.create_session(
            {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}, "session_id": sid})
        assert status == 201, frame
        status, body = svc.prompt(sid, {"text": "reclaim-me"})
        assert status == 202, body
        sess = svc._sessions[sid]
        # 冻结回合（模拟在飞 worker 失踪），busy 但 lease 过期。
        sess.cancel_event.set()
        sess.halt.set()
        if sess.worker is not None:
            sess.worker.join(timeout=3.0)
        port.advance(_LEASE_TTL_MS + 1000)
        # K2 policy：lease_expired 单证只 fence；仅独立死亡证据允许 reclaim 可续终态。
        summary = svc.reclaim_expired_leases(
            session_ids=[sid],
            death_evidence={"independent": True, "reason": "process_exit"})
        assert summary["reclaimed"] == 1, summary
        # P3 唤醒证据：可续中断落账后已登记 requeue（auto_resume=False 只入队）。
        assert sid in svc._resume_queued, "reclaim 未唤醒 P3 续跑队列"
        outcome = summary["sessions"][0]
        assert outcome["state"] == "terminal" and outcome["reason"] == "interrupted", outcome
        assert outcome["resumable"] is True and outcome.get("terminal_event_id"), outcome
        frame2 = svc.state(sid)
        # 组级包 v2：回收落可续中断终态（不再裸 idle）；读面可续。
        assert frame2["state"] == "terminal", frame2
        assert frame2.get("terminal_reason") == "interrupted", frame2
        assert frame2.get("resumable") is True, frame2
        terminals = _terminal_rows(port, sid)
        assert len(terminals) == 1, terminals
        assert terminals[0]["data"]["reason"] == "interrupted", terminals[0]
        assert terminals[0]["data"]["resumable"] is True, terminals[0]
        assert terminals[0]["data"].get("error_code") is None, terminals[0]
        # 不再写 status(idle, lease_expired) 作为回收事实。
        status_rows = [r for r in port.events_for(sid)
                       if r.get("type") == "session.status"
                       and (r.get("data") or {}).get("reason") == "lease_expired"]
        assert status_rows == [], status_rows
        # 可续中断由账本重建可还原（淘汰/重启后读面仍呈现「中断(可续)」）。
        svc2, _pool2, _c2 = _make_service(port, executor_id="exec-reclaim2")
        try:
            rebuilt = svc2.state(sid)
            assert rebuilt["state"] == "terminal", rebuilt
            assert rebuilt.get("terminal_reason") == "interrupted", rebuilt
            assert rebuilt.get("resumable") is True, rebuilt
        finally:
            svc2.shutdown()
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 4. #3.4 work⊥connection（worker 独立于连接）
# ---------------------------------------------------------------------------
def test_work_survives_without_any_connection():
    """无 SSE / HTTP 订阅者时，后台 worker 仍独立推进并收口 completed。

    这是 §五「服务端 work 与连接解耦」的承重前提：`_run_turn` 起于独立 daemon 线程，
    不持有任何连接句柄；本用例不建立任何连接，只驱动 prompt 并等待 worker 收口。
    """
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, executor_id="exec-connless",
                                            runner=_OkRunner())
    try:
        sid = new_session_id()
        status, frame = svc.create_session(
            {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}, "session_id": sid})
        assert status == 201, frame
        status, body = svc.prompt(sid, {"text": "no-connection"})
        assert status == 202, body
        sess = svc._sessions[sid]
        worker = sess.worker
        if worker is not None:
            worker.join(timeout=_WAIT_S)
        assert sess.state == "terminal", sess.state
        assert sess.terminal_reason == "completed", sess.terminal_reason
        assert len(_terminal_rows(port, sid)) == 1
    finally:
        svc.shutdown()


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
