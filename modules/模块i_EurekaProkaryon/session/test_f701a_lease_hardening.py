"""F701-a 第三轮 · 租约心跳残余加固（R1–R4）红先证套件。

覆盖：
- R1 终态 renew-STALE → fail-closed（lease_lost_reason / cancel+halt / 不 re-acquire）+ 瞬时失败可恢复；
- R2 心跳抢 sess.lock 带超时 → 锁饿死计数 + probe（旧代码无该字段 = RED）；
- R3 legacy（runner=None）路径也起心跳（旧代码仅 runner 非 None 起 = RED）；
- R4 续租失败的 now_ms/expires_at_ms/remaining_ms 可观测（wall-clock 前跳 / 远端 TTL 错配可诊断）。

器械与边界：
- 真实 ``AepController`` + 真实 ``event/lease.py::LeaseStore``（真实 token 轮换 + ``expires_at<=now`` 过期拒绝）；
  事件面沿用既有 ``FakeEventPort`` 测试双，仅把 lease 三方法委托真实 LeaseStore 并镜像做 fencing。
- 等待一律有界轮询 / 显式事件；单案 ≤30s。
- 判定值：本文件只输出 pytest 红/绿；产品四值由中层归并。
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

_TS = os.environ.get("EUREKA_F701A_HARDENING_TS", "20261127T034139Z")
_LOGS_DIR = os.path.join(_REPO_ROOT, "evidence", "tasks", "f701a",
                         f"lease_hardening_{_TS}", "logs")
_PHASE = os.environ.get("EUREKA_F701A_HARDENING_PHASE", "green")

_TTL_MS = 18000
_TERMINAL_CODE = "EUREKA_FENCING_STALE"


def _evidence(name: str, payload: dict) -> None:
    try:
        os.makedirs(_LOGS_DIR, exist_ok=True)
        with open(os.path.join(_LOGS_DIR, name), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True, default=str)
    except OSError:
        pass


def _lease_view(lease) -> dict | None:
    return None if lease is None else lease.to_dict()


def _response(text: str = "hardening-done") -> ModelResponse:
    return ModelResponse(text=text, tool_calls=[], usage={}, latency_ms=1,
                         http_status=200, model="scripted")


class _LeaseStorePort(FakeEventPort):
    """事件面 = 既有 FakeEventPort；租约权威 = 真实 LeaseStore（同库同行）。"""

    def __init__(self, lease_store, clock_ms=None) -> None:
        super().__init__()
        self._lease_store = lease_store
        self._clock_ms = clock_ms

    def now_ms(self) -> int:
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


class _EventDrivenRunner:
    """阻塞至 cancel 的被测 runner（显式 ``entered`` 事件消除时间原点竞态）。"""

    def __init__(self, safety_s: float = 60.0, text: str = "hardening-done") -> None:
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


class _ManualClock:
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


class _TransientFailController:
    """注入一次「瞬时」renew 失败（非 FENCING_STALE），之后委托真实 AepController。"""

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
                raise ExecutionError("EUREKA_SHARD_DOWN",
                                     "injected one-shot transient renew failure",
                                     session_id, {"injected": True})
        return self._inner.renew(session_id, fencing_token)

    def __getattr__(self, name):
        return getattr(self._inner, name)


class _AlwaysStallController:
    """renew 恒抛写平面卡顿（EUREKA_NOT_READY）——模拟网关持续不可达/超时（整机在卡）。"""

    def __init__(self, inner) -> None:
        self._inner = inner
        self.calls = 0

    def renew(self, session_id: str, fencing_token: int):
        self.calls += 1
        raise ExecutionError("EUREKA_NOT_READY", "injected gateway stall", session_id,
                             {"injected": True})

    def __getattr__(self, name):
        return getattr(self._inner, name)


class _NoHeartbeatService(ExecutionService):
    """反事实消融臂：摘除心跳（等价旧行为），其余路径不变。"""

    def _start_lease_heartbeat(self, sess):
        return None


def _make_runtime(ttl_ms: int, runner, *, heartbeat: bool = True,
                  clock_ms=None, wrap_controller=None,
                  turn_steps: int | None = None,
                  turn_step_ms: int | None = None) -> SimpleNamespace:
    from 模块i_EurekaProkaryon.event.lease import LeaseStore
    from 模块i_EurekaProkaryon.event.store import EventStore

    tmpdir = tempfile.mkdtemp(prefix="f701a_hard_")
    db_path = os.path.join(tmpdir, "truth.db")
    store = EventStore(db_path)
    lease_store = LeaseStore(store, ttl_ms=int(ttl_ms), clock_ms=clock_ms)
    port = _LeaseStorePort(lease_store, clock_ms=clock_ms)
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    inner_controller = AepController(port, executor_id="exec-f701a-hard", pool=pool,
                                     lease_ttl_ms=int(ttl_ms))
    controller = (wrap_controller(inner_controller) if wrap_controller is not None
                  else inner_controller)
    env = {"EUREKA_LEASE_TTL_MS": str(int(ttl_ms)),
           "EUREKA_INSTANCE_ID": f"f701a-hard-{ttl_ms}"}
    if turn_steps is not None:
        env["EUREKA_TURN_STEPS"] = str(int(turn_steps))
    if turn_step_ms is not None:
        env["EUREKA_TURN_STEP_MS"] = str(int(turn_step_ms))
    config = ExecConfig.from_env(env=env)
    service_cls = ExecutionService if heartbeat else _NoHeartbeatService
    service = service_cls(port=port, pool=pool, controller=controller, config=config,
                          runner=runner)
    return SimpleNamespace(service=service, port=port, pool=pool, controller=controller,
                           inner_controller=inner_controller, lease_store=lease_store,
                           store=store, tmpdir=tmpdir, db_path=db_path, clock_ms=clock_ms)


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


def _wait_session_terminal(sess, timeout: float) -> None:
    """直接轮询内存会话终态（不经读路径，避免 `state()` 触发 reclaim 干扰判据）。"""
    reached = _wait(lambda: sess.state == "terminal", timeout)
    assert reached, f"turn 未在 {timeout}s 内终态"


def _idle_reclaim_events(port: FakeEventPort, sid: str) -> list[dict]:
    return [
        row for row in port.events_for(sid)
        if row.get("type") == "session.status"
        and (row.get("data") or {}).get("status") == "idle"
        and (row.get("data") or {}).get("reason") == "lease_expired"
    ]


# --------------------------------------------------------------------------- R1 终态
def test_terminal_stale_recovers_ownership_and_keeps_turn():
    """R1（2026-12-11 语义更新，Guardrail ⑥）：租约真过期 → 重取所有权、保回合，不判死。

    Guardrail ⑥ 论证（非放宽）：旧断言 ``test_terminal_stale_fails_closed_without_self_heal``
    钉的是「stale 即 fail-closed、不 re-acquire」这一**缺陷契约**——它正是事故真根
    （把 fencing 事件当死亡判决）。本次修复的**目的**就是移除它，故旧断言必须随修复更新；
    新断言**更强**：不仅要求不误死，还要求恢复后 token 前进、回合可 completed，且 fencing
    不被放宽（旧 token 仍被拒见独立 fencing 用例）。
    """
    clock = _ManualClock(int(time.time() * 1000))
    runner = _EventDrivenRunner(safety_s=20.0)
    rt = _make_runtime(_TTL_MS, runner, clock_ms=clock.now_ms)
    try:
        sid = _create(rt.service)
        status, body = rt.service.prompt(sid, {"text": "lease-terminal-stale-recover"})
        assert status == 202, body
        assert runner.entered.wait(10.0), "器械自检失败：turn 未进入阻塞段"
        sess = rt.service._sessions[sid]
        lease0 = rt.controller.lease(sid)
        assert lease0 is not None
        token0 = int(lease0.fencing_token)
        clock.advance(int(_TTL_MS) + 1000)
        now_ms = clock.now_ms()
        recovered = _wait(lambda: int(sess.fencing_token) > token0 and not sess.lease_fenced,
                          timeout=8.0)
        lease_mid = rt.controller.lease(sid)
        _evidence(f"r1_terminal_stale_recover_{_PHASE}.json", {
            "phase": _PHASE, "ttl_ms": _TTL_MS, "now_ms": now_ms,
            "lease_initial": _lease_view(lease0),
            "lease_after_recover": _lease_view(lease_mid),
            "token_advanced": int(sess.fencing_token) > token0,
            "lease_fenced": bool(sess.lease_fenced),
            "lease_lost_reason": getattr(sess, "lease_lost_reason", None),
            "halt_set": sess.halt.is_set(),
            "state": sess.state,
        })
        assert recovered, "租约过期后未在界内重取所有权（误判死 / 未恢复 ⇒ RED）"
        assert sess.state != "terminal", "租约过期后回合被误判死（RED）"
        assert not sess.halt.is_set(), "租约过期后 halt 被置（误判死 ⇒ RED）"
        assert not sess.cancel_event.is_set(), "租约过期后 cancel 被置（误判死 ⇒ RED）"
        assert getattr(sess, "lease_lost_reason", None) is None
        assert lease_mid is not None and int(lease_mid.fencing_token) > token0
        # 恢复后续写：释放 runner → 回合正常 completed（用新 token 落终态）。
        runner.release()
        frame = _wait_terminal(rt.service, sid, timeout=12.0)
        reclaims = _idle_reclaim_events(rt.port, sid)
        assert frame.get("terminal_reason") == "completed", frame.get("terminal_reason")
        assert reclaims == [], reclaims
    finally:
        _close_runtime(rt)


# --------------------------------------------------------------------------- R1 瞬时恢复
def test_transient_renew_failure_recovers_without_lease_lost():
    """R1 瞬时：一次非 STALE renew 失败被计数后下一拍成功续租，不置 lease_lost。"""
    clock = _ManualClock(int(time.time() * 1000))
    runner = _EventDrivenRunner(safety_s=20.0)
    rt = _make_runtime(_TTL_MS, runner, clock_ms=clock.now_ms,
                       wrap_controller=_TransientFailController)
    try:
        sid = _create(rt.service)
        status, body = rt.service.prompt(sid, {"text": "transient-recover"})
        assert status == 202, body
        assert runner.entered.wait(10.0), "器械自检失败：turn 未进入阻塞段"
        sess = rt.service._sessions[sid]
        lease0 = rt.controller.lease(sid)
        assert lease0 is not None
        clock.set(int(sess.lease_expires_at_ms) - 1000)  # 进入续租窗口
        hit = _wait(lambda: getattr(rt.controller, "failed", False), timeout=6.0)
        recovered = _wait(lambda: getattr(sess, "lease_renew_failures", 1) == 0
                          and int(sess.fencing_token) > int(lease0.fencing_token),
                          timeout=6.0)
        lease_mid = rt.controller.lease(sid)
        _evidence(f"r1_transient_recover_{_PHASE}.json", {
            "phase": _PHASE, "ttl_ms": _TTL_MS,
            "injected_failure_hit": bool(hit),
            "lease_initial": _lease_view(lease0),
            "lease_after_recover": _lease_view(lease_mid),
            "lease_renew_failures": getattr(sess, "lease_renew_failures", None),
            "lease_renew_last_error": getattr(sess, "lease_renew_last_error", None),
            "lease_lost_reason": getattr(sess, "lease_lost_reason", None),
            "token_advanced": int(sess.fencing_token) > int(lease0.fencing_token),
        })
        assert hit, "器械自检失败：注入的瞬时失败未被命中（节奏未到续租窗口）"
        assert recovered, "瞬时失败后心跳未恢复续租（RED）"
        assert int(getattr(sess, "lease_renew_failures", 1)) == 0
        assert getattr(sess, "lease_renew_last_error", None) is None
        assert getattr(sess, "lease_lost_reason", None) is None, "瞬时失败被误判为终态丢失"
        assert int(sess.fencing_token) > int(lease0.fencing_token)
        runner.release()
        frame = _wait_terminal(rt.service, sid, timeout=10.0)
        assert frame.get("terminal_reason") == "completed"
    finally:
        _close_runtime(rt)


# --------------------------------------------------------------------------- R2 锁超时
def test_heartbeat_lock_timeout_is_counted():
    """R2：心跳需要续租时（窗口内）主线程持 sess.lock > acquire(timeout) → 锁超时计数 ≥1。

    第四轮 B3 起，心跳只在**到期窗口内**才抢锁做 renew（窗口外直接 ``outside``，不抢锁）；
    故本用例须先把可控时钟置入窗口，再持锁，才能观测到真实锁竞争。
    """
    clock = _ManualClock(int(time.time() * 1000))
    runner = _EventDrivenRunner(safety_s=20.0)
    rt = _make_runtime(_TTL_MS, runner, clock_ms=clock.now_ms)
    try:
        sid = _create(rt.service)
        status, body = rt.service.prompt(sid, {"text": "lock-timeout"})
        assert status == 202, body
        assert runner.entered.wait(10.0), "器械自检失败：turn 未进入阻塞段"
        sess = rt.service._sessions[sid]
        interval = lease_heartbeat_interval_s(_TTL_MS, LEASE_RENEW_MARGIN_MS)
        assert interval <= 2.5
        clock.set(int(sess.lease_expires_at_ms) - 1000)  # 置于续租窗口内（否则心跳不抢锁）
        acquired = sess.lock.acquire(timeout=5.0)
        assert acquired, "器械自检失败：主线程未能取得 sess.lock"
        try:
            # 持锁 > 2*interval（首拍尝试 + 其 timeout 窗口），强制一次 acquire 超时。
            time.sleep(interval * 2.0 + 0.6)
        finally:
            sess.lock.release()
        _wait(lambda: getattr(sess, "lease_heartbeat_lock_timeouts", 0) >= 1, timeout=4.0)
        timeouts = int(getattr(sess, "lease_heartbeat_lock_timeouts", 0))
        _evidence(f"r2_lock_timeout_{_PHASE}.json", {
            "phase": _PHASE, "ttl_ms": _TTL_MS, "interval_s": interval,
            "lease_heartbeat_lock_timeouts": timeouts,
        })
        assert timeouts >= 1, (
            "心跳抢锁超时未被计数（旧代码无 lease_heartbeat_lock_timeouts 字段 ⇒ RED）")
        runner.release()
        frame = _wait_terminal(rt.service, sid, timeout=10.0)
        assert frame.get("terminal_reason") == "completed"
    finally:
        _close_runtime(rt)


# --------------------------------------------------------------------------- R3 legacy 起心跳
def test_legacy_turn_gets_heartbeat_protection():
    """R3：runner=None（legacy 合成事实）也起心跳 → 单 step 20s（TTL=18s）仍 completed。"""
    rt = _make_runtime(_TTL_MS, None, heartbeat=True, turn_steps=1, turn_step_ms=20000)
    try:
        sid = _create(rt.service)
        status, body = rt.service.prompt(sid, {"text": "legacy-heartbeat"})
        assert status == 202, body
        sess = rt.service._sessions[sid]
        _wait_session_terminal(sess, timeout=26.0)
        now_ms = int(time.time() * 1000)
        lease = rt.controller.lease(sid)
        reclaims = _idle_reclaim_events(rt.port, sid)
        _evidence(f"r3_legacy_heartbeat_{_PHASE}.json", {
            "phase": _PHASE, "ttl_ms": _TTL_MS, "turn_step_ms": 20000,
            "terminal_reason": sess.terminal_reason,
            "lease_final": _lease_view(lease), "now_ms": now_ms,
            "lease_expired": None if lease is None else int(lease.expires_at_ms) <= now_ms,
            "idle_reclaim_events": len(reclaims),
        })
        assert sess.terminal_reason == "completed", (
            f"legacy 路径无心跳保护 ⇒ 租约过期失败（RED）：{sess.terminal_reason}")
        assert lease is not None and int(lease.expires_at_ms) > now_ms, (
            "legacy 路径终态时租约已过期（心跳未覆盖阻塞段 ⇒ RED）")
        assert reclaims == [], reclaims
    finally:
        _close_runtime(rt)


def test_legacy_turn_without_heartbeat_recovers_inline():
    """R3 反事实（2026-12-11 语义更新，Guardrail ⑥）：摘除心跳的 legacy 路径在单 step 20s
    越过 TTL 后，靠**内联 `_maybe_renew_locked` 重取所有权**恢复并 completed。

    Guardrail ⑥：旧断言 ``test_legacy_turn_without_heartbeat_expires`` 钉的是「无心跳 ⇒
    step 结束时 renew-STALE ⇒ halt/非 completed」。修复后 stale 会先重取所有权（保回合），
    故旧「必死」断言不再成立；新断言改为验证**更强的鲁棒性**：无心跳时内联续租/重取仍
    能完成（且显式说明：真正长阻塞仍由心跳 + 安全阀覆盖，见 lease_heartbeat 套件）。
    """
    rt = _make_runtime(_TTL_MS, None, heartbeat=False, turn_steps=1, turn_step_ms=20000)
    try:
        sid = _create(rt.service)
        status, body = rt.service.prompt(sid, {"text": "legacy-no-heartbeat"})
        assert status == 202, body
        sess = rt.service._sessions[sid]
        reached = _wait(lambda: sess.state == "terminal", timeout=26.0)
        worker = sess.worker
        if worker is not None and worker is not threading.current_thread():
            worker.join(timeout=5.0)
        now_ms = int(time.time() * 1000)
        lease = rt.controller.lease(sid)
        reclaims = _idle_reclaim_events(rt.port, sid)
        _evidence(f"r3_legacy_no_heartbeat_{_PHASE}.json", {
            "phase": _PHASE, "ttl_ms": _TTL_MS, "turn_step_ms": 20000,
            "halt_set": sess.halt.is_set(), "state": sess.state,
            "terminal_reason": sess.terminal_reason,
            "lease_final": _lease_view(lease), "now_ms": now_ms,
            "lease_expired": lease is None or int(lease.expires_at_ms) <= now_ms,
            "idle_reclaim_events": len(reclaims),
            "last_error": sess.last_error,
        })
        assert reached, "legacy turn 未在界内收口"
        assert sess.terminal_reason == "completed", (
            f"legacy 内联重取未恢复续写（RED）：{sess.terminal_reason}")
        assert reclaims == [], "内联恢复的回合不应被回收"
        assert lease is None or lease.state == "released" or int(lease.expires_at_ms) > now_ms
    finally:
        _close_runtime(rt)


# --------------------------------------------------------------------------- R4 可观测
def test_renew_failure_observability_with_remaining_ms():
    """R4（2026-12-11 语义更新）：写平面整体卡（stall）→ 续租失败可观测 + 有界顺延，不判死。

    Guardrail ⑥：旧版本在 clock 越过 expires 后期望 ``lease.lost``（即判死）。修复后 stale
    会重取所有权（见 R1），stall 则顺延；故此处注入恒 stall（网关不可达）以覆盖
    ``remaining_ms<=0`` 的失败可观测性，并断言**不**产生 ``lease.lost`` / 终态。
    """
    clock = _ManualClock(int(time.time() * 1000))
    runner = _EventDrivenRunner(safety_s=60.0)
    rt = _make_runtime(_TTL_MS, runner, clock_ms=clock.now_ms,
                       wrap_controller=_AlwaysStallController)
    probes: list[tuple[str, dict]] = []
    rt.service._probe = lambda event, sess, **fields: probes.append((event, dict(fields)))
    try:
        sid = _create(rt.service)
        status, body = rt.service.prompt(sid, {"text": "observable-renew-stall"})
        assert status == 202, body
        assert runner.entered.wait(10.0), "器械自检失败：turn 未进入阻塞段"
        sess = rt.service._sessions[sid]
        clock.set(int(sess.lease_expires_at_ms) + 1000)
        _wait(lambda: any(event == "lease.deferring" for event, _ in probes), timeout=10.0)
        renew_failed = [fields for event, fields in probes if event == "lease.renew_failed"]
        deferring = [fields for event, fields in probes if event == "lease.deferring"]
        lost = [fields for event, fields in probes if event == "lease.lost"]
        _evidence(f"r4_observability_{_PHASE}.json", {
            "phase": _PHASE, "ttl_ms": _TTL_MS,
            "probe_events": [event for event, _ in probes],
            "lease_renew_last_error": getattr(sess, "lease_renew_last_error", None),
            "lease_renew_failures": getattr(sess, "lease_renew_failures", 0),
            "lease_fenced": bool(sess.lease_fenced),
            "renew_failed_probes": renew_failed,
            "deferring_probes": deferring or renew_failed,
            "lost_probes": lost,
        })
        assert getattr(sess, "lease_renew_last_error", None) == "EUREKA_NOT_READY"
        assert int(getattr(sess, "lease_renew_failures", 0)) >= 1
        assert renew_failed, "未收到 lease.renew_failed probe（RED）"
        assert all("remaining_ms" in fields for fields in renew_failed), renew_failed
        assert any(fields.get("kind") == "stall" for fields in renew_failed), renew_failed
        assert any(fields.get("remaining_ms") is not None and int(fields["remaining_ms"]) <= 0
                   for fields in renew_failed), renew_failed
        assert deferring, "stall 未进入有界顺延（lease.deferring probe 缺失）"
        assert lost == [], f"stall 被误判为 lost/死亡：{lost}"
        assert sess.state == "busy" and not sess.halt.is_set(), (
            f"stall 误杀回合：state={sess.state} halt={sess.halt.is_set()}")
        assert sess.lease_fenced is True
    finally:
        _close_runtime(rt)


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
