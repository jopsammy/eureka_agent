"""模块i · anyaforger Phase0 核止血：K1 锁解耦 / K2 读无副作用 / K3 回收终态暴露。

红先证（popper-sword-coding）：
- K1：改前 reclaim 在持 ``sess.lock`` 时发 ``controller.lease``（10s 网络）；改后放锁发网络。
  对照：网络调用阻塞期间，另一线程能否取得 ``sess.lock``。改前 = 不能（RED），改后 = 能（GREEN）。
- K2：改前 ``state()`` 触发 reclaim（读带生命周期副作用 + 抢锁）；改后读只观察、不调 lease、
  不落回收事实。对照：读后是否出现回收终态事实 / 是否调 controller.lease。
- K3：组级包 v2：回收落 ``terminal(interrupted, resumable=true)``，rebuild 可还原。

时间墙：``conftest.py``（单案 ≤30s / 整轮 ≤120s，代码级 Timer + os._exit）。
窗口常量标定：所有 ``timeout`` / ``Event.wait`` 都是**上界护栏**（非概率等待），触发均由
显式 Event / Barrier 确定性同步；上界取「本机线程调度实测量级（<50ms）× ~10 安全系数」，
仅用于防止挂死，不用于判定先后。
"""

from __future__ import annotations

import os
import sys
import threading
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
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_LEASE_TTL_MS = 30000
# K2（module17 policy）：lease_expired 单证 = fencing 非死亡；仅独立死亡证据才允许 reclaim。
_DEATH_EV = {"independent": True, "reason": "process_exit"}
# 锁获取 / 阻塞等待的上界护栏（见模块 docstring 标定说明）。
_LOCK_PROBE_TIMEOUT_S = 0.5
_BLOCK_WAIT_TIMEOUT_S = 5.0
_JOIN_TIMEOUT_S = 10.0


class _ClockPort(FakeEventPort):
    """FakeEventPort + 可控时钟（lease 过期用 fake clock 推进，不 sleep）。"""

    def __init__(self, clock: dict) -> None:
        super().__init__()
        self._clock = clock

    def now_ms(self) -> int:
        return int(self._clock["t"])


class _BlockingLeaseController(AepController):
    """``lease()`` 首次调用阻塞，用以观测网络调用期间 ``sess.lock`` 是否被持有。

    ``armed`` 前不阻塞：避免建会话 / prompt / 心跳续租期间误触。（测试在启动 reclaim 前 arm）
    """

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.entered = threading.Event()
        self.release = threading.Event()
        self.armed = False
        self._block_next = False

    def arm(self) -> None:
        self._block_next = True
        self.armed = True

    def lease(self, session_id):  # type: ignore[override]
        if self.armed and self._block_next:
            self._block_next = False
            self.entered.set()
            self.release.wait(timeout=_BLOCK_WAIT_TIMEOUT_S)
        return super().lease(session_id)


class _CountingLeaseController(AepController):
    """统计 ``lease()`` 调用次数（K2：读路径不得触发 lease 网络）。"""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.lease_calls = 0
        self._lock = threading.Lock()

    def lease(self, session_id):  # type: ignore[override]
        with self._lock:
            self.lease_calls += 1
        return super().lease(session_id)


class _BarrierLeaseController(AepController):
    """两路 reclaim 同时进入资格判定（``lease`` 处 Barrier 同步），确定性制造抢占竞争。

    ``armed`` 前不参与 Barrier；测试在启动两路 reclaim 前 arm。
    """

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.barrier = threading.Barrier(2, timeout=_BLOCK_WAIT_TIMEOUT_S)
        self.armed = False
        self.acquire_calls = 0
        self._lock = threading.Lock()

    def arm(self) -> None:
        self.armed = True

    def lease(self, session_id):  # type: ignore[override]
        if self.armed:
            self.barrier.wait()
        return super().lease(session_id)

    def acquire(self, session_id, shard_id=None):  # type: ignore[override]
        with self._lock:
            self.acquire_calls += 1
        return super().acquire(session_id, shard_id)


def _make_service(port, controller, *, instance_id: str = "phase0"):
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1000",
        "EUREKA_TURN_STEP_MS": "20",
        "EUREKA_INSTANCE_ID": instance_id,
    })
    return ExecutionService(port=port, pool=pool, controller=controller, config=config,
                            auto_resume=False), pool


def _make_controller(port, cls=AepController, *, executor_id="exec"):
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = cls(port, executor_id=executor_id, pool=pool, lease_ttl_ms=_LEASE_TTL_MS)
    return controller, pool


def _create_and_freeze_busy(svc, pool):
    """建会话 + prompt → busy；停 worker（模拟卡死）但**不写终态**，busy 恒定。"""
    sid = new_session_id()
    status, frame = svc.create_session(
        {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}, "session_id": sid}
    )
    assert status == 201, frame
    status, body = svc.prompt(sid, {"text": "stuck-turn"})
    assert status == 202, body
    sess = svc._sessions[sid]
    sess.cancel_event.set()
    sess.halt.set()
    if sess.worker is not None and sess.worker is not threading.current_thread():
        sess.worker.join(timeout=3.0)
    assert sess.state == "busy", sess.state
    return sid, sess


def _reclaim_terminal_events(port: FakeEventPort, sid: str) -> list[dict]:
    """reclaim 的 durable 事实：`session.terminal(interrupted, resumable=true)`。"""
    return [
        row for row in port.events_for(sid)
        if row.get("type") == "session.terminal"
        and (row.get("data") or {}).get("reason") == "interrupted"
        and (row.get("data") or {}).get("resumable") is True
    ]


# ---------------------------------------------------------------------------
# K1：reclaim 网络段不持 sess.lock（RED: 改前=False / GREEN: 改后=True）
# ---------------------------------------------------------------------------
def test_reclaim_network_does_not_hold_session_lock():
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    controller, pool = _make_controller(port, _BlockingLeaseController)
    svc, _pool2 = _make_service(port, controller, instance_id="p0-lock")
    try:
        sid, sess = _create_and_freeze_busy(svc, pool)
        clock["t"] += _LEASE_TTL_MS + 1000

        results: list[dict] = []

        def _run() -> None:
            results.append(svc.reclaim_expired_leases(
                session_ids=[sid], death_evidence=_DEATH_EV))

        controller.arm()  # 建会话/prompt 已完成，此后阻塞第一处 lease 网络
        thread = threading.Thread(target=_run, name="phase0-reclaim")
        thread.start()
        # 器械自检：网络调用确实发生（进入阻塞的 controller.lease）。
        assert controller.entered.wait(_BLOCK_WAIT_TIMEOUT_S), "器械自检失败：reclaim 未进入 lease 网络调用"

        # 观测：网络调用进行中，另一线程能否取得 sess.lock。
        lock_free_during_network = sess.lock.acquire(timeout=_LOCK_PROBE_TIMEOUT_S)
        if lock_free_during_network:
            sess.lock.release()

        controller.release.set()
        thread.join(timeout=_JOIN_TIMEOUT_S)
        assert not thread.is_alive(), "reclaim 线程未在护栏内结束"

        assert lock_free_during_network is True, (
            "RED：reclaim 在网络调用期间仍持有 sess.lock（核卡时串行冻结写平面）")
        assert sess.state == "terminal"
        assert sess.terminal_reason == "interrupted"
        assert len(_reclaim_terminal_events(port, sid)) == 1
        assert results and results[0]["reclaimed"] == 1, results
    finally:
        controller.release.set()
        svc.shutdown()


# ---------------------------------------------------------------------------
# K2：state() 只观察、不回收、不调 lease（RED: 改前会调 / 回收）
# ---------------------------------------------------------------------------
def test_read_path_is_side_effect_free():
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    controller, pool = _make_controller(port, _CountingLeaseController)
    svc, _pool2 = _make_service(port, controller, instance_id="p0-read")
    try:
        sid, sess = _create_and_freeze_busy(svc, pool)
        clock["t"] += _LEASE_TTL_MS + 1000

        # 基线：冻结后（建会话/prompt 期间）不重置计数；读前归零，只观测本次读。
        controller.lease_calls = 0
        frame = svc.state(sid)  # GET /session/{id}
        read_lease_calls = controller.lease_calls
        read_events = len(_reclaim_terminal_events(port, sid))

        assert frame["state"] == "busy", (
            f"读路径必须只观察、不回收（Phase0 K2），实际={frame['state']}")
        assert read_lease_calls == 0, (
            f"RED：读路径触发了 controller.lease 网络调用（次数={read_lease_calls}）")
        assert read_events == 0, "读路径不得落回收终态事实"
        assert sess.state == "busy"

        # 独立扫描仍然回收（证明 K2 不是把回收整体关掉；仅独立死亡证据允许 reclaim）。
        summary = svc.reclaim_expired_leases(session_ids=[sid], death_evidence=_DEATH_EV)
        assert summary["reclaimed"] == 1, summary
        frame2 = svc.state(sid)
        assert frame2["state"] == "terminal", frame2
        assert frame2.get("terminal_reason") == "interrupted", frame2
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# K1 并发：两路 reclaim 同时通过资格判定 → 仍只 apply / 只 acquire 一次
# ---------------------------------------------------------------------------
def test_concurrent_reclaim_single_apply_and_single_acquire():
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    controller, pool = _make_controller(port, _BarrierLeaseController)
    svc, _pool2 = _make_service(port, controller, instance_id="p0-conc")
    try:
        sid, sess = _create_and_freeze_busy(svc, pool)
        clock["t"] += _LEASE_TTL_MS + 1000

        results: list[dict] = []

        def _run() -> None:
            results.append(svc.reclaim_expired_leases(
                session_ids=[sid], death_evidence=_DEATH_EV))

        controller.arm()  # 两路 reclaim 一起进入资格判定 Barrier
        with controller._lock:
            controller.acquire_calls = 0  # 只统计回收阶段的接管（排除 prompt 的准入 acquire）
        threads = [threading.Thread(target=_run, name=f"phase0-conc-{i}") for i in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=_JOIN_TIMEOUT_S)
        assert all(not thread.is_alive() for thread in threads), "并发 reclaim 线程未在护栏内结束"

        assert len(results) == 2, results
        assert sum(int(r.get("reclaimed", 0)) for r in results) == 1, results
        assert len(_reclaim_terminal_events(port, sid)) == 1
        assert controller.acquire_calls == 1, (
            f"并发 reclaim 只应 single-flight 接管一次，实际 acquire={controller.acquire_calls}")
        assert sess.state == "terminal"
        assert sess.terminal_reason == "interrupted"
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# K3：回收终态（interrupted/resumable）暴露且 rebuild 可还原；新会话无终态
# ---------------------------------------------------------------------------
def test_reclaim_terminal_exposed_and_rebuilt():
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    controller, pool = _make_controller(port, executor_id="exec-k3")
    svc, _pool2 = _make_service(port, controller, instance_id="p0-k3")
    svc2 = None
    try:
        sid, _sess = _create_and_freeze_busy(svc, pool)
        assert svc.state(sid)["last_status_reason"] is None, "新会话不得伪造 last_status_reason"

        clock["t"] += _LEASE_TTL_MS + 1000
        summary = svc.reclaim_expired_leases(session_ids=[sid], death_evidence=_DEATH_EV)
        assert summary["reclaimed"] == 1, summary

        frame = svc.state(sid)
        assert frame["state"] == "terminal", frame
        assert frame["terminal_reason"] == "interrupted", frame
        assert frame.get("resumable") is True, frame

        # rebuild（读面回落 durable 账本）也必须还原可续中断。
        controller2, pool2 = _make_controller(port, executor_id="exec-k3b")
        svc2, _ = _make_service(port, controller2, instance_id="p0-k3b")
        rebuilt = svc2.state(sid)
        assert rebuilt["state"] == "terminal", rebuilt
        assert rebuilt["terminal_reason"] == "interrupted", rebuilt
        assert rebuilt.get("resumable") is True, rebuilt
    finally:
        if svc2 is not None:
            svc2.shutdown()
        svc.shutdown()


# ---------------------------------------------------------------------------
# RED 消融臂（反事实，证明探针能红；与上面 GREEN 用例共用同一探针）
# ---------------------------------------------------------------------------
class _OldStyleLockService(ExecutionService):
    """把 reclaim 还原为「持 sess.lock 做 lease/acquire/append」的旧式实现（反事实）。"""

    def _reclaim_if_expired(self, sess, now, *, death_evidence=None):  # type: ignore[override]
        if self.controller is None:
            return None
        with sess.lock:
            if not self._reclaim_eligible(sess, now):
                return None
            return self._reclaim_locked(sess, None, now)


def test_red_proof_lock_probe_detects_old_holding_reclaim():
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    controller, pool = _make_controller(port, _BlockingLeaseController)
    svc = _OldStyleLockService(port=port, pool=pool, controller=controller,
                               config=ExecConfig.from_env(env={
                                   "EUREKA_TURN_STEPS": "1000", "EUREKA_TURN_STEP_MS": "20",
                                   "EUREKA_INSTANCE_ID": "p0-red-lock"}))
    try:
        sid, sess = _create_and_freeze_busy(svc, pool)
        clock["t"] += _LEASE_TTL_MS + 1000
        controller.arm()
        thread = threading.Thread(target=lambda: svc.reclaim_expired_leases(session_ids=[sid]))
        thread.start()
        assert controller.entered.wait(_BLOCK_WAIT_TIMEOUT_S), "器械自检失败：未进入 lease 网络调用"
        lock_free_during_network = sess.lock.acquire(timeout=_LOCK_PROBE_TIMEOUT_S)
        if lock_free_during_network:
            sess.lock.release()
        controller.release.set()
        thread.join(timeout=_JOIN_TIMEOUT_S)
        # RED：旧式实现持有 sess.lock 发网络 ⇒ 探针取不到锁（False）。
        assert lock_free_during_network is False, (
            "反事实证明失败：探针未观察到旧式持锁网络（应 False）")
    finally:
        controller.release.set()
        svc.shutdown()


def test_red_proof_read_side_effect_returns_when_toggle_on():
    """反事实：K2 开关置 1（旧读语义）⇒ state() 重新产生读侧副作用（触发 reclaim 扫描）。

    K2 policy：无独立死亡证据的 lease 过期只 fence（不写终态/不 halt）；读侧副作用以
    ``controller.lease`` 调用 + ``lease_fenced`` 为探针（旧回收终态由显式维护+独立证据验证）。
    """
    clock = {"t": int(time.time() * 1000)}
    port = _ClockPort(clock)
    controller, pool = _make_controller(port, _CountingLeaseController)
    svc, _pool2 = _make_service(port, controller, instance_id="p0-red-read")
    try:
        sid, sess = _create_and_freeze_busy(svc, pool)
        clock["t"] += _LEASE_TTL_MS + 1000
        svc._reclaim_on_read = True  # 旧语义（仅回退对照）
        controller.lease_calls = 0
        frame = svc.state(sid)
        assert frame["state"] == "busy", frame
        assert sess.lease_fenced is True, "开关置 1 后读应触发 reclaim 扫描（policy fence）"
        assert controller.lease_calls >= 1, "开关置 1 后读应调用 controller.lease（探针能红）"
        assert _reclaim_terminal_events(port, sid) == [], "无独立死亡证据仍不写终态"
    finally:
        svc.shutdown()


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))