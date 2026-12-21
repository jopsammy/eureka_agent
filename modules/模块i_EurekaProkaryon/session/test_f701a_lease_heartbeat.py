"""F701-a · turn 级租约心跳（红先证 / 反事实消融 / 失败不静默停跳）。

缺陷假设（H1）：
- 心跳间隔 ``interval = max(0.5, min(10.0, ttl_ms/3000))``，默认 TTL=30s ⇒ 10s；
- ``_maybe_renew_locked`` 默认 ``margin_ms=5000``，只在 ``now + margin >= expires_at`` 时续租；
- 故 ttl > 15s 时 ``ttl/3 > margin``，beat 序列为 10s/20s/30s，续租窗口 [25s,30s) 内
  **没有** beat；第 3 个 beat 落在到期时刻，``event/lease.py::_assert_holder_token`` 以
  ``expires_at_ms <= now`` 判过期 ⇒ renew 必 ``EUREKA_FENCING_STALE`` ⇒ 心跳线程
  ``except`` 后 `return`，永久停跳（且 `_probe` 默认关闭 ⇒ 静默）。
- 推导（默认 TTL=30000ms）：interval=10s，窗口 [25000,30000)，beats={10000,20000,30000}，
  无一落入窗口 ⇒ 默认 TTL 同样失效。参数化 ``ttl-30s-default`` 臂为实证慢用例（默认跳过）。
- 为了让缺陷在单次 ≤5min 墙内显现，快臂用 TTL=18000ms（interval=6s > margin=5s）：
  beats={6s,12s,18s}，窗口 [13s,18s) 无 beat；第 3 beat 在 18s 到期时刻 → STALE。
  该臂等价于默认 TTL 的同一失效机制（仅把 10s 缩为 6s），不是另一套语义。

器械与边界：
- 真实 ``AepController`` + 真实 ``event/lease.py::LeaseStore``（同一 sqlite 行、真实
  token 轮换 + ``expires_at_ms <= now`` 过期拒绝）；事件面沿用既有 ``FakeEventPort``
  测试双（不另造事件面；仅把 lease 三方法委托真实 LeaseStore 并镜像给事件双做 fencing）。
- 时钟用真实时间（心跳依赖真实等待）；单案 ≤30s（默认），slow 臂须显式开启并使用更宽墙。
- 判定值：本文件只输出 pytest 红/绿；产品结论四值（FIXED/PARTIAL/...）由中层归并。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_REPO_ROOT = os.path.dirname(_MODULES_DIR)
for _path in (_HERE, _AEP_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from event_port import Lease  # noqa: E402
from execution import (  # noqa: E402
    LEASE_RENEW_MARGIN_MS,
    ExecutionService,
    lease_heartbeat_interval_s,
)
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelCancelled, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_LOGS_DIR = os.path.join(
    _REPO_ROOT, "evidence", "tasks", "f701a", "lease_heartbeat_review_20261126T161950Z", "logs")
_PHASE = os.environ.get("EUREKA_F701A_PHASE", "green")

# 缺陷显现阈值：ttl/3 > margin(5000) ⇒ ttl > 15000。快臂取 18000ms（interval=6s）。
_TTL_MS = 18000
_BLOCK_S = 19.0
_MID_S = 18.4  # 已越过 18s 到期点，仍处于单个阻塞段内


def _evidence(name: str, payload: dict) -> None:
    """先落证据再断言：RED 期断言失败也保留可复核的原始观察。"""
    try:
        os.makedirs(_LOGS_DIR, exist_ok=True)
        with open(os.path.join(_LOGS_DIR, name), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True, default=str)
    except OSError:
        pass


def _write_text_log(name: str, payload: dict) -> None:
    """RED/GREEN 两跑原文落盘（纯文本，独立于 pytest 红绿）。"""
    try:
        os.makedirs(_LOGS_DIR, exist_ok=True)
        with open(os.path.join(_LOGS_DIR, name), "w", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False, indent=2,
                                    sort_keys=True, default=str))
            handle.write("\n")
    except OSError:
        pass


def _lease_view(lease) -> dict | None:
    return None if lease is None else lease.to_dict()


def _response(text: str = "hb-done") -> ModelResponse:
    return ModelResponse(text=text, tool_calls=[], usage={}, latency_ms=1,
                         http_status=200, model="scripted")


# --------------------------------------------------------------------------- harness
class _LeaseStorePort(FakeEventPort):
    """事件面 = 既有 FakeEventPort；租约权威 = 真实 ``LeaseStore``（同库同行）。

    FakeEventPort 的内存租约不轮换 token，与生产 ``LeaseStore`` 语义有差异；本测试把
    lease 三方法委托给真实 LeaseStore，并把真实行镜像进 ``_leases`` 以复用事件双的
    fencing 校验（append 前仍要求 state=active + token 相等）。这不是第二套事件面。
    """

    def __init__(self, lease_store, clock_ms=None) -> None:
        super().__init__()
        self._lease_store = lease_store
        self._clock_ms = clock_ms

    def now_ms(self) -> int:
        # 可注入时钟：让 ``_maybe_renew_locked`` 的「近到期」判据与真实 LeaseStore 的
        # 过期判据共享同一时间原点（deterministic；未注入时沿用既有真实时钟）。
        if self._clock_ms is not None:
            return int(self._clock_ms())
        return super().now_ms()

    def _mirror(self, session_id: str):
        raw = self._lease_store.get_lease(session_id)
        if raw is None:
            self._leases.pop(session_id, None)
            return None
        lease = Lease.from_dict(raw)
        self._leases[session_id] = lease
        return lease

    def acquire(self, *, session_id: str, executor_id: str, shard_id: str,
                ttl_ms: int | None = None) -> Lease:
        self._lease_store.acquire(session_id, executor_id, shard_id)
        with self._lock:
            return self._mirror(session_id)

    def renew(self, *, session_id: str, executor_id: str, shard_id: str,
              fencing_token: int) -> Lease:
        self._lease_store.renew(session_id, executor_id, shard_id, int(fencing_token))
        with self._lock:
            return self._mirror(session_id)

    def release(self, *, session_id: str, executor_id: str, shard_id: str,
                fencing_token: int) -> Lease:
        self._lease_store.release(session_id, executor_id, shard_id, int(fencing_token))
        with self._lock:
            return self._mirror(session_id)

    def get_lease(self, session_id: str) -> Lease | None:
        with self._lock:
            return self._mirror(session_id)

    def list_leases(self) -> list[Lease]:
        return [Lease.from_dict(row) for row in self._lease_store.list_leases()]


class _BlockingRunner:
    """单轮阻塞 runner：在 ``chat`` 内阻塞 hold_s，期间响应 cancel（被 reclaim 时退出）。"""

    def __init__(self, hold_s: float, text: str = "hb-done") -> None:
        self.hold_s = float(hold_s)
        self.text = text
        self.calls = 0

    def status(self) -> dict:
        return {"mode": "blocking", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages: list[dict], *, tools=None, cancel=None) -> ModelResponse:
        self.calls += 1
        deadline = time.monotonic() + self.hold_s
        while time.monotonic() < deadline:
            if cancel is not None and cancel.is_set():
                raise ModelCancelled(0, None)
            time.sleep(0.02)
        return _response(self.text)


class _ManualClock:
    """可控时钟（毫秒；仅供确定性测试，不进生产）。"""

    def __init__(self, start_ms: int) -> None:
        self._now = int(start_ms)
        self._lock = threading.Lock()

    def now_ms(self) -> int:
        with self._lock:
            return self._now

    def set(self, value_ms: int) -> None:
        with self._lock:
            self._now = int(value_ms)

    def advance(self, delta_ms: int) -> None:
        with self._lock:
            self._now += int(delta_ms)


class _EventDrivenRunner:
    """显式事件驱动 runner：阻塞至 cancel（被 reclaim 触发）→ ModelCancelled。

    与 ``_BlockingRunner``（固定 hold_s）不同，它不依赖真实时长；测试用 ``entered``
    Event 确认 turn 已进入阻塞段，再推进时钟 / 触发 reclaim，从而消除时间原点竞态。
    """

    def __init__(self, safety_s: float = 60.0, text: str = "hb-done") -> None:
        self.safety_s = float(safety_s)
        self.text = text
        self.calls = 0
        self.entered = threading.Event()
        self.cancel_seen = threading.Event()
        self._release = threading.Event()

    def status(self) -> dict:
        return {"mode": "event", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None) -> ModelResponse:
        self.calls += 1
        self.entered.set()
        deadline = time.monotonic() + self.safety_s
        while True:
            if cancel is not None and cancel.is_set():
                self.cancel_seen.set()
                raise ModelCancelled(0, None)
            if self._release.wait(0.02):
                return _response(self.text)
            if time.monotonic() > deadline:
                return _response(self.text)

    def release(self) -> None:
        self._release.set()


class _NoHeartbeatService(ExecutionService):
    """反事实消融臂：摘除心跳（等价「心跳从未起」），其余路径不变。"""

    def _start_lease_heartbeat(self, sess):
        return None


class _NoReacquireController:
    """禁用「stale→重取所有权」以隔离 cadence 探针（2026-12-11）。

    旧 cadence 探针的意图是：旧心跳间隔 ``ttl/3`` 在续租窗口 [ttl-margin, ttl) 内无 beat，
    到期点的 beat 必 STALE。修复后 stale 会先重取所有权（与 cadence 正交），会让到期 beat
    「成功」而掩盖 cadence 缺陷；本包装令 ``acquire`` 显式失败，使探针继续只量 cadence。
    这是对探针的**正交隔离**（非放宽）：断言仍是「旧 cadence 在窗口内 0 次续租」。
    """

    def __init__(self, inner) -> None:
        self._inner = inner

    def acquire(self, *args, **kwargs):
        raise ExecutionError("EUREKA_FENCING_STALE",
                             "reacquire disabled for cadence probe",
                             kwargs.get("session_id") or (args[0] if args else None))

    def __getattr__(self, name):
        return getattr(self._inner, name)


class _FailFirstRenewController:
    """注入一次「瞬时」renew 失败（首次调用抛错，之后委托真实 AepController）。

    注意：注入码必须是**瞬时**码（非 ``EUREKA_FENCING_STALE``）。R1 已定义
    ``EUREKA_FENCING_STALE`` = **终态 fail-closed**（租约真过期 / token 不符 / 非 active），
    其行为由 ``test_f701a_lease_hardening.py`` 覆盖；本用例只验证「一次瞬时失败后下一拍恢复」。
    """

    def __init__(self, inner) -> None:
        self._inner = inner
        self._failed = False
        self._lock = threading.Lock()

    @property
    def failed(self) -> bool:
        return self._failed

    def renew(self, session_id: str, fencing_token: int):
        with self._lock:
            if not self._failed:
                self._failed = True
                raise ExecutionError("EUREKA_SHARD_DOWN", "injected one-shot renew failure",
                                     session_id, {"injected": True})
        return self._inner.renew(session_id, fencing_token)

    def __getattr__(self, name):
        return getattr(self._inner, name)


def _make_runtime(ttl_ms: int, runner, *, heartbeat: bool = True,
                  inject_renew_failure: bool = False,
                  clock_ms=None) -> SimpleNamespace:
    from 模块i_EurekaProkaryon.event.lease import LeaseStore
    from 模块i_EurekaProkaryon.event.store import EventStore

    tmpdir = tempfile.mkdtemp(prefix="f701a_lease_")
    db_path = os.path.join(tmpdir, "truth.db")
    store = EventStore(db_path)
    lease_store = LeaseStore(store, ttl_ms=int(ttl_ms), clock_ms=clock_ms)
    port = _LeaseStorePort(lease_store, clock_ms=clock_ms)
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(port, executor_id="exec-f701a", pool=pool,
                               lease_ttl_ms=int(ttl_ms))
    if inject_renew_failure:
        controller = _FailFirstRenewController(controller)
    config = ExecConfig.from_env(env={
        "EUREKA_LEASE_TTL_MS": str(int(ttl_ms)),
        "EUREKA_INSTANCE_ID": f"f701a-{ttl_ms}",
    })
    service_cls = ExecutionService if heartbeat else _NoHeartbeatService
    service = service_cls(port=port, pool=pool, controller=controller, config=config,
                          runner=runner)
    return SimpleNamespace(service=service, port=port, pool=pool, controller=controller,
                           lease_store=lease_store, store=store, tmpdir=tmpdir,
                           db_path=db_path, clock_ms=clock_ms,
                           inner_controller=getattr(controller, "_inner", controller))


def _close_runtime(rt: SimpleNamespace) -> None:
    try:
        rt.service.shutdown()
    except Exception:  # noqa: BLE001
        pass
    deadline = time.monotonic() + 5.0
    for sess in list(getattr(rt.service, "_sessions", {}).values()):
        worker = sess.worker
        if worker is not None and worker is not threading.current_thread():
            worker.join(timeout=max(0.0, deadline - time.monotonic()))
    try:
        rt.store.close()
    except Exception:  # noqa: BLE001
        pass
    for suffix in ("", "-wal", "-shm"):
        try:
            os.remove(rt.db_path + suffix)
        except OSError:
            pass
    try:
        os.rmdir(rt.tmpdir)
    except OSError:
        pass


def _create(service: ExecutionService) -> str:
    sid = new_session_id()
    status, frame = service.create_session({
        "agent": "eureka", "model": {"provider": "p", "model_id": "m"}, "session_id": sid,
    })
    assert status == 201, frame
    return sid


def _wait(predicate, timeout: float, interval: float = 0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


def _wait_terminal(service: ExecutionService, sid: str, timeout: float) -> dict:
    frame = _wait(lambda: service.state(sid) if service.state(sid).get("state") == "terminal"
                  else None, timeout)
    assert frame is not None, f"turn 未在 {timeout}s 内终态"
    return frame


def _idle_reclaim_events(port: FakeEventPort, sid: str) -> list[dict]:
    """旧口径（idle status）保留给「不得再产生」的反向断言；恒为空 = 达标。"""
    return [
        row for row in port.events_for(sid)
        if row.get("type") == "session.status"
        and (row.get("data") or {}).get("status") == "idle"
        and (row.get("data") or {}).get("reason") == "lease_expired"
    ]


def _reclaim_terminal_events(port: FakeEventPort, sid: str) -> list[dict]:
    """组级包 v2：reclaim 的 durable 事实 = `session.terminal(interrupted, resumable=true)`。"""
    return [
        row for row in port.events_for(sid)
        if row.get("type") == "session.terminal"
        and (row.get("data") or {}).get("reason") == "interrupted"
        and (row.get("data") or {}).get("resumable") is True
    ]


def _now_ms() -> int:
    return int(time.time() * 1000)


# --------------------------------------------------------------------------- case 1
@pytest.mark.parametrize("ttl_ms,block_s,mid_s", [
    pytest.param(_TTL_MS, _BLOCK_S, _MID_S, id="ttl-18s"),
    pytest.param(30000, 32.0, 30.6, id="ttl-30s-default",
                 marks=pytest.mark.skipif(
                     os.environ.get("EUREKA_F701A_SLOW_DEFAULT_TTL") != "1",
                     reason="默认 TTL=30s 慢用例需显式开启（单案 >30s 默认墙）")),
])
def test_heartbeat_keeps_lease_alive_during_long_block(ttl_ms, block_s, mid_s):
    """RED（当前代码）：长阻塞段越过 TTL ⇒ 心跳 beat 落在到期时刻 ⇒ renew STALE 停跳。

    GREEN（修复后）：turn 正常 completed；lease 在整段内保持未过期、token 递增；
    读路径不产生 ``lease_expired`` 回收事实。
    """
    runner = _BlockingRunner(block_s)
    rt = _make_runtime(ttl_ms, runner)
    try:
        sid = _create(rt.service)
        started = time.monotonic()
        status, body = rt.service.prompt(sid, {"text": "heartbeat-long-block"})
        assert status == 202, body
        # 基线取在 prompt 准入租约之后：prompt 的 _ensure_lease_locked 会 acquire(+1)，
        # 必须与心跳续租区分，否则 token 自检会把准入误判为心跳。
        lease0 = rt.controller.lease(sid)
        time.sleep(max(0.0, mid_s - (time.monotonic() - started)))

        now = _now_ms()
        lease_mid = rt.controller.lease(sid)
        state_mid = rt.service.state(sid)  # 生产读路径（GET /session/{id}）会触发 reclaim
        frame = _wait_terminal(rt.service, sid, timeout=block_s + 15.0)
        reclaims = _idle_reclaim_events(rt.port, sid)
        _evidence(f"case1_{'slow30' if ttl_ms == 30000 else 'ttl18'}_{_PHASE}.json", {
            "phase": _PHASE, "ttl_ms": int(ttl_ms), "block_s": block_s, "mid_s": mid_s,
            "lease_initial": _lease_view(lease0),
            "lease_at_mid": _lease_view(lease_mid),
            "now_at_mid_ms": now,
            "state_at_mid": state_mid.get("state"),
            "terminal_reason": frame.get("terminal_reason"),
            "idle_reclaim_events": len(reclaims),
            "runner_calls": runner.calls,
        })

        assert lease_mid is not None, "器械自检失败：读不到 lease 行"
        assert int(lease_mid.expires_at_ms) > now, (
            "长阻塞段内 lease 已过期（心跳未续租 ⇒ RED）："
            f"expires_at={lease_mid.expires_at_ms} now={now}")
        # 器械自检：观测动作确实发生（真实 LeaseStore 续租会 +1 token / 推后 expires）
        assert int(lease_mid.fencing_token) > int(lease0.fencing_token), (
            f"lease token 未轮换（心跳未真实续租）：{lease0.fencing_token} -> {lease_mid.fencing_token}")
        assert int(lease_mid.expires_at_ms) > int(lease0.expires_at_ms), (
            f"lease expires_at 未推后：{lease0.expires_at_ms} -> {lease_mid.expires_at_ms}")
        assert state_mid.get("state") == "busy", (
            f"活跃 turn 被读路径回收（RED）：state={state_mid.get('state')}")
        assert frame.get("terminal_reason") == "completed", (
            f"turn 未正常完成（RED）：terminal_reason={frame.get('terminal_reason')}")
        assert reclaims == [], f"产生了 lease_expired 回收事实（RED）：{len(reclaims)} 条"
    finally:
        _close_runtime(rt)


# --------------------------------------------------------------------------- case 2
def test_ablation_without_heartbeat_expires_and_is_reclaimed():
    """反事实消融（确定性，无墙钟/终态竞态）：摘除心跳 ⇒ 租约到期 ⇒ reclaim ⇒ 在飞 turn 被中止。

    去 flaky（两根因，均已实测定位）：
    - **时间原点竞态**：旧实现用相对 ``started``（prompt 之前）的固定 ``sleep``，而租约在
      prompt 内 ``acquire``；负载下 prompt 侧延迟 > ``mid_s-ttl`` 时到点租约尚未过期 ⇒
      ``reclaimed==0``。改为**可控时钟**（注入 ``LeaseStore`` + 端口 ``now_ms``），过期不再
      依赖真实 sleep，也不受 prompt 延迟影响。
    - **终态竞态**：reclaim 现在直接写 ``terminal(interrupted, resumable=true)`` 并 cancel/halt，
      随后 worker 观测到 cancel → ``ModelCancelled`` → ``_on_model_cancelled`` 见已终态即 no-op。
      旧断言在 reclaim 返回瞬间读瞬时内存值，与 worker 抢 ``sess.lock`` ⇒ 间歇失败；
      改为 reclaim 后**有界 join** worker，再断言终态；不再用瞬时内存值当判据。

    仍严格断言：reclaim 确发生（reclaimed==1、恰一条 interrupted/resumable 终态）、lease 确过期、
    token 未因心跳前进、在飞 turn 被中止且未 completed。
    """
    clock = _ManualClock(int(time.time() * 1000))
    runner = _EventDrivenRunner()
    rt = _make_runtime(_TTL_MS, runner, heartbeat=False, clock_ms=clock.now_ms)
    try:
        sid = _create(rt.service)
        status, body = rt.service.prompt(sid, {"text": "ablation-no-heartbeat"})
        assert status == 202, body
        # 基线取在 prompt 准入租约之后（准入 acquire 会 +1，不属于心跳）。
        lease0 = rt.controller.lease(sid)
        assert lease0 is not None, "器械自检失败：prompt 后读不到 lease 行"
        # 确认 turn 已进入 runner.chat 阻塞段：此后才推进时钟，避免与其它检查点续租判断交错。
        assert runner.entered.wait(10.0), "器械自检失败：turn 未进入 runner.chat 阻塞段"

        # 确定性地把时钟推进到默认 TTL 之后（无心跳 ⇒ 租约必过期，与 prompt 延迟无关）。
        clock.advance(int(_TTL_MS) + 1000)
        now = clock.now_ms()
        lease_mid = rt.controller.lease(sid)
        lease_expired = lease_mid is not None and int(lease_mid.expires_at_ms) <= now
        token_unchanged = (lease_mid is not None
                           and int(lease_mid.fencing_token) == int(lease0.fencing_token))

        result = rt.service.reclaim_expired_leases(
            session_ids=[sid],
            death_evidence={"independent": True, "reason": "process_exit"})
        reclaims = _reclaim_terminal_events(rt.port, sid)
        idle_reclaims = _idle_reclaim_events(rt.port, sid)
        sess = rt.service._sessions[sid]
        # reclaim 已置 cancel/halt；有界 join 等 worker 走 ModelCancelled → 终态收口。
        worker = sess.worker
        if worker is not None and worker is not threading.current_thread():
            worker.join(timeout=10.0)
        worker_alive = bool(worker is not None and worker.is_alive())
        state_after_join = sess.state
        terminal_reason = sess.terminal_reason
        _evidence(f"case2_ablation_{_PHASE}.json", {
            "phase": _PHASE, "ttl_ms": _TTL_MS,
            "lease_initial": _lease_view(lease0),
            "lease_at_mid": _lease_view(lease_mid),
            "now_at_mid_ms": now,
            "lease_expired": lease_expired,
            "token_unchanged": token_unchanged,
            "reclaim_result": result,
            "reclaim_terminal_events": len(reclaims),
            "idle_reclaim_events": len(idle_reclaims),
            "worker_alive_after_join": worker_alive,
            "state_after_join": state_after_join,
            "terminal_reason": terminal_reason,
            "runner_calls": runner.calls,
        })

        assert lease_mid is not None, "器械自检失败：读不到 lease 行"
        assert lease_expired, (
            "消融臂器械自检失败：无心跳时 lease 竟未过期 "
            f"(expires_at={lease_mid.expires_at_ms} now={now})")
        assert token_unchanged, (
            "消融臂器械自检失败：无心跳时 token 不应轮换 "
            f"({lease0.fencing_token} -> {lease_mid.fencing_token})")
        assert int(result.get("reclaimed", 0)) == 1, result
        outcome = (result.get("sessions") or [{}])[0]
        assert outcome.get("reason") == "interrupted" and outcome.get("resumable") is True, outcome
        assert outcome.get("state") == "terminal" and outcome.get("terminal_event_id"), outcome
        assert len(reclaims) == 1, reclaims
        assert idle_reclaims == [], "不得再写 status(idle, lease_expired) 作为回收事实"
        # 在飞 turn 被中止、未 completed（终态由 reclaim 写，不依赖瞬时 idle）。
        assert not worker_alive, "reclaim 后 worker 未在界内退出（cancel 未打断在飞 turn）"
        assert terminal_reason == "interrupted", (
            f"reclaim 后 turn 应为可续中断：terminal_reason={terminal_reason}")
        assert runner.cancel_seen.is_set(), "器械自检失败：runner 未观测到 cancel（未真正打断）"
        assert state_after_join == "terminal", state_after_join
    finally:
        _close_runtime(rt)


# --------------------------------------------------------------------------- case 3
def test_single_renew_failure_does_not_permanently_stop_heartbeat():
    """RED（修复前）：renew 失败一次即 ``return`` 永久停跳且静默。

    修复后：瞬时失败被计数/probe，下一 beat 续租成功（token 前进、expires 推后），
    turn 正常 completed。注入的失败点在修复后被真实命中（wrapper.failed=True）。

    注入码为**瞬时** ``EUREKA_SHARD_DOWN``（非终态 ``EUREKA_FENCING_STALE``）；
    「``EUREKA_FENCING_STALE`` = 终态 fail-closed」由 ``test_f701a_lease_hardening.py``
    （R1）覆盖。
    """
    runner = _BlockingRunner(_BLOCK_S)
    rt = _make_runtime(_TTL_MS, runner, inject_renew_failure=True)
    try:
        sid = _create(rt.service)
        started = time.monotonic()
        status, body = rt.service.prompt(sid, {"text": "renew-fail-once"})
        assert status == 202, body
        # 基线取在 prompt 准入租约之后（准入 acquire 会 +1，不属于心跳）。
        lease0 = rt.controller.lease(sid)
        time.sleep(max(0.0, _MID_S - (time.monotonic() - started)))

        now = _now_ms()
        lease_mid = rt.controller.lease(sid)
        frame = _wait_terminal(rt.service, sid, timeout=_BLOCK_S + 15.0)
        reclaims = _idle_reclaim_events(rt.port, sid)
        failed = bool(getattr(rt.controller, "failed", False))
        _evidence(f"case3_renew_fail_once_{_PHASE}.json", {
            "phase": _PHASE, "ttl_ms": _TTL_MS,
            "lease_initial": _lease_view(lease0),
            "lease_at_mid": _lease_view(lease_mid),
            "now_at_mid_ms": now,
            "injected_failure_hit": failed,
            "terminal_reason": frame.get("terminal_reason"),
            "idle_reclaim_events": len(reclaims),
        })

        assert failed, "器械自检失败：注入的 renew 失败未被命中（心跳节奏未到续租窗口）"
        assert lease_mid is not None, "器械自检失败：读不到 lease 行"
        assert int(lease_mid.expires_at_ms) > now, (
            "一次 renew 失败后心跳永久停跳（RED）："
            f"expires_at={lease_mid.expires_at_ms} now={now}")
        assert int(lease_mid.fencing_token) > int(lease0.fencing_token), (
            "一次 renew 失败后 token 未再前进（心跳永久停跳 ⇒ RED）")
        assert frame.get("terminal_reason") == "completed", frame.get("terminal_reason")
        assert reclaims == [], reclaims
    finally:
        _close_runtime(rt)


# --------------------------------------------------------------------------- cadence RED/GREEN
def _cadence_runtime(ttl_ms: int, clock: _ManualClock) -> SimpleNamespace:
    return _make_runtime(ttl_ms, runner=None, heartbeat=False, clock_ms=clock.now_ms)


def _prepare_fenced_session(rt: SimpleNamespace, sid: str):
    sess = rt.service._sessions[sid]
    rt.service._ensure_lease_locked(sess)
    return sess


def test_old_cadence_never_renews_at_default_ttl():
    """RED 判据（旧 cadence 必败）：默认 TTL=30000 下按旧 ``ttl/3`` beat 推进 ⇒ 0 次成功续租。

    用**现源码**的 ``ExecutionService._maybe_renew_locked`` + 真实 ``LeaseStore`` + 真实
    ``AepController``，仅以可控时钟把 beat 推进到旧 cadence 时刻（10s/20s/30s）。旧 cadence
    在 [25s,30s) 续租窗口内无 beat，30s 的 beat 恰落在到期点 ⇒ renew 必 STALE。
    """
    ttl = 30000
    clock = _ManualClock(1_700_000_000_000)
    rt = _cadence_runtime(ttl, clock)
    try:
        sid = _create(rt.service)
        sess = _prepare_fenced_session(rt, sid)
        # 隔离 cadence：禁用 stale→重取所有权（见 _NoReacquireController；须在 acquire 之后装）。
        rt.service.controller = _NoReacquireController(rt.service.controller)
        token0 = int(sess.fencing_token)
        expires0 = int(sess.lease_expires_at_ms)
        base_ms = expires0 - ttl  # 租约 acquire 的时钟原点
        old_interval_s = max(0.5, min(10.0, ttl / 3000.0))  # 旧 cadence 等价路径
        assert old_interval_s == 10.0

        successes = 0
        failures = 0
        skips = 0
        beats: list[dict] = []
        beat_s = old_interval_s
        while beat_s <= ttl / 1000.0 + 1e-9:
            clock.set(base_ms + int(round(beat_s * 1000)))
            before_token = int(sess.fencing_token)
            try:
                rt.service._maybe_renew_locked(sess, margin_ms=LEASE_RENEW_MARGIN_MS)
                if int(sess.fencing_token) > before_token:
                    successes += 1
                    beats.append({"at_s": beat_s, "outcome": "renewed",
                                  "token": int(sess.fencing_token)})
                else:
                    # 未到续租窗口（近到期判据 return）：旧 cadence 在此 beat 空转。
                    skips += 1
                    beats.append({"at_s": beat_s, "outcome": "skipped_outside_window",
                                  "token": int(sess.fencing_token)})
            except Exception as exc:  # noqa: BLE001 - STALE 即旧 cadence 的必败证据
                failures += 1
                beats.append({"at_s": beat_s, "outcome": "raised",
                              "error": getattr(exc, "code", type(exc).__name__)})
            beat_s += old_interval_s

        now = clock.now_ms()
        lease = rt.controller.lease(sid)
        expired = lease is not None and int(lease.expires_at_ms) <= now
        _write_text_log("red_cadence_old.txt", {
            "case": "old_cadence_never_renews_at_default_ttl",
            "ttl_ms": ttl,
            "old_interval_s": old_interval_s,
            "beats": beats,
            "successful_renews": successes,
            "skipped_beats": skips,
            "failed_beats": failures,
            "token_initial": token0,
            "token_final": int(sess.fencing_token),
            "expires_initial": expires0,
            "expires_final": None if lease is None else int(lease.expires_at_ms),
            "now_ms": now,
            "lease_expired_at_default_ttl": expired,
        })

        assert successes == 0, f"旧 cadence 竟成功续租 {successes} 次（判据不可红？）"
        assert failures >= 1, "旧 cadence 未在到期点触发 STALE（判据未覆盖失效路径）"
        assert int(sess.fencing_token) == token0, (
            f"旧 cadence 下 token 竟前进：{token0} -> {sess.fencing_token}")
        assert expired, "默认 TTL 到期时租约未过期（时间推进错误）"
        assert lease is not None and int(lease.expires_at_ms) == expires0, (
            "旧 cadence 下 expires_at 竟被推后（不应发生）")
    finally:
        _close_runtime(rt)


def test_production_cadence_renews_before_expiry_at_default_ttl():
    """GREEN 判据（现源码）：默认 TTL=30000 下按生产 cadence（margin/2=2.5s）beat 推进，
    到期前至少 1 次成功续租（token 前进、expires 推后）。"""
    ttl = 30000
    clock = _ManualClock(1_700_000_000_000)
    rt = _cadence_runtime(ttl, clock)
    try:
        sid = _create(rt.service)
        sess = _prepare_fenced_session(rt, sid)
        token0 = int(sess.fencing_token)
        expires0 = int(sess.lease_expires_at_ms)
        base_ms = expires0 - ttl
        interval_s = lease_heartbeat_interval_s(ttl, LEASE_RENEW_MARGIN_MS)
        assert interval_s == 2.5
        assert interval_s <= LEASE_RENEW_MARGIN_MS / 2000.0

        successes = 0
        beats: list[dict] = []
        last_success: dict | None = None
        beat_ms = int(round(interval_s * 1000))
        t_ms = beat_ms
        while t_ms <= ttl:
            clock.set(base_ms + t_ms)
            before_token = int(sess.fencing_token)
            before_expires = int(sess.lease_expires_at_ms)
            rt.service._maybe_renew_locked(sess, margin_ms=LEASE_RENEW_MARGIN_MS)
            renewed = int(sess.fencing_token) > before_token
            beats.append({"at_s": t_ms / 1000.0, "renewed": renewed,
                          "token": int(sess.fencing_token),
                          "expires_at_ms": int(sess.lease_expires_at_ms)})
            if renewed:
                successes += 1
                last_success = {"at_s": t_ms / 1000.0, "token_before": before_token,
                                "token_after": int(sess.fencing_token),
                                "expires_before": before_expires,
                                "expires_after": int(sess.lease_expires_at_ms)}
                break
            t_ms += beat_ms

        now = clock.now_ms()
        lease = rt.controller.lease(sid)
        _write_text_log("green_cadence_prod.txt", {
            "case": "production_cadence_renews_before_expiry_at_default_ttl",
            "ttl_ms": ttl,
            "production_interval_s": interval_s,
            "margin_ms": LEASE_RENEW_MARGIN_MS,
            "beats": beats,
            "successful_renews": successes,
            "last_success": last_success,
            "token_initial": token0,
            "token_final": int(sess.fencing_token),
            "expires_initial": expires0,
            "expires_final": None if lease is None else int(lease.expires_at_ms),
            "now_ms": now,
        })

        assert successes >= 1, "生产 cadence 到期前未成功续租（GREEN 失败）"
        assert int(sess.fencing_token) > token0, "生产 cadence 下 token 未前进"
        assert lease is not None and int(lease.expires_at_ms) > expires0, (
            "生产 cadence 下 expires_at 未推后")
        assert lease is not None and int(lease.expires_at_ms) > now, (
            "生产 cadence 续租后租约仍已过期（时序错误）")
    finally:
        _close_runtime(rt)


if __name__ == "__main__":
    # F40 唯一入口以「python <script>」运行本文件；内嵌 pytest 主入口使套件可直接执行。
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
