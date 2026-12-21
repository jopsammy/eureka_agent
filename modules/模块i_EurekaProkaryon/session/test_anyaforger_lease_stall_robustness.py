"""模块17 anyaforger · 写平面鲁棒化（stall-aware 租约 / fencing≠死亡）红先证套件。

设计（承重）：
- ① 波动感知租约：续租失败先分类 —— ``stall``（不可达/超时/网关未就绪/分片暂时下线）
  = 写平面整体卡，**不得据此判死**；改为有界顺延（保回合、标 fenced/unknown、恢复后重取租约）。
  ``stale``（``EUREKA_FENCING_STALE``）= 丢了 fencing（可能仍活着）→ 先重取所有权。
- ② 租约 = fencing，非死亡：只挡写 + 标 unknown/fenced + 保回合；真死只认独立证据或
  「观察者健康 + 有界宽限 + 回合零进展」（安全阀 V1/V2）。
- 不变式：``unknown ≠ dead``；``closed ≠ dead``；``heartbeat ≠ progress``。

四组判据（两跑制：改前 RED → 改后 GREEN）：
1. 全局卡顿 → 不判死；恢复后重取租约继续（改前：`_terminate_locked(failed)`）。
2. 真死 → 仍切：写平面健康 + 回合零进展 → 安全阀收口写 terminal（不得因改动漏切）。
3. 有界：自身静默 + 健康 + 宽限零进展 → 切（有界不死等）；顺延越 B_def 转 unknown+升级。
4. fencing 不破：卡顿/过期窗口内旧 token 写被拒（不双写）；三轴反事实（unknown/closed/heartbeat）。

窗口常量标定：
- ``_STALL_CALLS=5`` = ``LEASE_RENEW_MAX_ATTEMPTS``（一个到期窗口内退避重试上限，见
  ``execution.LEASE_RENEW_MAX_ATTEMPTS``）；取 5 次即可确定性耗尽该窗口 → 顺延。
- 安全阀断言窗口 ``_SAFETY_PROGRESS_S=0.25``（远小于生产 300s），轮询 ≤5s：标定依据 =
  「单测确定性缩短，只验证『零进展会切』，不验证生产时长」。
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
    classify_renew_failure,
    lease_heartbeat_interval_s,
)
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelCancelled, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from state_axes_shadow import (  # noqa: E402
    LIVENESS_ALIVE,
    LIVENESS_DEAD,
    LIVENESS_UNKNOWN,
    compute_axes,
)

_TTL_MS = 18000
_INTERVAL_S = 0.5
_STALL_CALLS = 5
_SAFETY_PROGRESS_S = 0.25
_PHASE = os.environ.get("EUREKA_ANYAFORGER_PHASE", "green")
_LOGS_DIR = os.path.join(_REPO_ROOT, "evidence", "tasks", "anyaforger", "write_plane_robustness", _PHASE)


def _evidence(name: str, payload: dict) -> None:
    try:
        os.makedirs(_LOGS_DIR, exist_ok=True)
        with open(os.path.join(_LOGS_DIR, name), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True, default=str)
    except OSError:
        pass


def _lease_view(lease) -> dict | None:
    return None if lease is None else lease.to_dict()


def _response(text: str = "anya-done") -> ModelResponse:
    return ModelResponse(text=text, tool_calls=[], usage={}, latency_ms=1,
                         http_status=200, model="scripted")


class _LeaseStorePort(FakeEventPort):
    """事件面 = FakeEventPort；租约权威 = 真实 LeaseStore（同库同行，真实 token 轮换 + 过期拒绝）。"""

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


class _EventDrivenRunner:
    """阻塞至 cancel 的 runner（显式 ``entered`` 事件消除时间原点竞态）。"""

    def __init__(self, safety_s: float = 60.0, text: str = "anya-done") -> None:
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


class _StallThenRecoverController:
    """前 ``stall_calls`` 次 renew 抛写平面卡顿（EUREKA_NOT_READY），之后委托真实。"""

    def __init__(self, inner, stall_calls: int) -> None:
        self._inner = inner
        self._stall_calls = max(0, int(stall_calls))
        self._lock = threading.Lock()
        self.calls = 0
        self.stalled = 0

    def renew(self, session_id: str, fencing_token: int):
        with self._lock:
            self.calls += 1
            if self.stalled < self._stall_calls:
                self.stalled += 1
                raise ExecutionError("EUREKA_NOT_READY", "injected gateway stall (unreachable/timeout)",
                                     session_id, {"injected": True})
        return self._inner.renew(session_id, fencing_token)

    def __getattr__(self, name):
        return getattr(self._inner, name)


class _AlwaysStallController:
    def __init__(self, inner) -> None:
        self._inner = inner
        self.calls = 0

    def renew(self, session_id: str, fencing_token: int):
        self.calls += 1
        raise ExecutionError("EUREKA_NOT_READY", "injected gateway stall", session_id,
                             {"injected": True})

    def __getattr__(self, name):
        return getattr(self._inner, name)


class _NoAutoHeartbeatService(ExecutionService):
    def _start_lease_heartbeat(self, sess):
        return None


def _make_runtime(runner, *, wrap_controller=None, clock=None,
                  no_auto_heartbeat: bool = True, env_extra=None):
    from 模块i_EurekaProkaryon.event.lease import LeaseStore
    from 模块i_EurekaProkaryon.event.store import EventStore

    tmpdir = tempfile.mkdtemp(prefix="anya_wp_")
    db_path = os.path.join(tmpdir, "truth.db")
    store = EventStore(db_path)
    clock_fn = clock.now_ms if clock is not None else None
    lease_store = LeaseStore(store, ttl_ms=_TTL_MS, clock_ms=clock_fn)
    port = _LeaseStorePort(lease_store, clock_ms=clock_fn)
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    inner = AepController(port, executor_id="exec-anya", pool=pool, lease_ttl_ms=_TTL_MS)
    controller = wrap_controller(inner) if wrap_controller is not None else inner
    env = {"EUREKA_LEASE_TTL_MS": str(_TTL_MS), "EUREKA_INSTANCE_ID": "anya-wp"}
    if env_extra:
        env.update(env_extra)
    config = ExecConfig.from_env(env=env)
    cls = _NoAutoHeartbeatService if no_auto_heartbeat else ExecutionService
    service = cls(port=port, pool=pool, controller=controller, config=config, runner=runner)
    return SimpleNamespace(service=service, port=port, pool=pool, controller=controller,
                           inner=inner, lease_store=lease_store, store=store, tmpdir=tmpdir,
                           db_path=db_path, clock=clock)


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


def _sleep_advancing(clock: _ManualClock):
    def _fn(seconds: float) -> None:
        clock.advance(int(round(float(seconds) * 1000.0)))
    return _fn


def _terminal_rows(port: FakeEventPort, sid: str) -> list[dict]:
    return [row for row in port.events_for(sid) if row.get("type") == "session.terminal"]


# =========================================================================== 组 1
def test_group1_global_stall_does_not_kill_and_recovers():
    """① 全局卡顿→不判死：注入 gateway 在 TTL 窗口内持续不可达/超时。

    RED（改前）：耗尽 → `_renew_exhausted` → cancel/halt/last_error → 回合作废 / terminal(failed)。
    GREEN（改后）：顺延（保回合、fenced、无终态）；恢复后重取租约（token 前进）并 completed。
    """
    clock = _ManualClock(int(time.time() * 1000))
    runner = _EventDrivenRunner(safety_s=60.0)
    rt = _make_runtime(runner, wrap_controller=lambda inner: _StallThenRecoverController(
        inner, _STALL_CALLS), clock=clock)
    probes: list[tuple[str, dict]] = []
    rt.service._probe = lambda event, sess, **fields: probes.append((event, dict(fields)))
    try:
        sid = _create(rt.service)
        status, body = rt.service.prompt(sid, {"text": "g1-stall"})
        assert status == 202, body
        assert runner.entered.wait(10.0), "器械自检失败：turn 未进入阻塞段"
        sess = rt.service._sessions[sid]
        lease0 = rt.controller.lease(sid)
        token0 = int(lease0.fencing_token)
        clock.set(int(lease0.expires_at_ms) - LEASE_RENEW_MARGIN_MS)

        outcome1 = rt.service._renew_with_backoff(
            sess, margin_ms=LEASE_RENEW_MARGIN_MS, interval_s=_INTERVAL_S,
            stop=threading.Event(), sleep_fn=_sleep_advancing(clock))
        worker = sess.worker
        alive_after = bool(worker is not None and worker.is_alive())
        terminals = _terminal_rows(rt.port, sid)
        _evidence("g1_stall.json", {
            "phase": _PHASE, "outcome1": outcome1,
            "lease_fenced": bool(sess.lease_fenced),
            "last_status_reason": getattr(sess, "last_status_reason", None),
            "state": sess.state, "halt": sess.halt.is_set(), "cancel": sess.cancel_event.is_set(),
            "lease_lost_reason": getattr(sess, "lease_lost_reason", None),
            "worker_alive": alive_after,
            "terminal_reasons": [(r.get("data") or {}).get("reason") for r in terminals],
            "probe_events": [e for e, _ in probes],
        })
        assert outcome1 == "deferred", f"stall 应顺延（不判死），实得 {outcome1}"
        assert sess.state == "busy", f"stall 误杀回合：state={sess.state}"
        assert not sess.halt.is_set() and not sess.cancel_event.is_set(), "stall 误置 cancel/halt"
        assert getattr(sess, "lease_lost_reason", None) is None
        assert sess.lease_fenced is True
        assert alive_after, "顺延期间 worker 不应被杀"
        assert terminals == [], f"顺延路径不得写终态：{terminals}"

        # 恢复：注入耗尽 → 下一次 backoff 续租成功（重取租约继续）。
        outcome2 = rt.service._renew_with_backoff(
            sess, margin_ms=LEASE_RENEW_MARGIN_MS, interval_s=_INTERVAL_S,
            stop=threading.Event(), sleep_fn=_sleep_advancing(clock))
        assert outcome2 == "renewed", f"恢复后应续租成功，实得 {outcome2}"
        assert int(sess.fencing_token) > token0
        assert sess.lease_fenced is False
        runner.release()
        reached = _wait(lambda: sess.state == "terminal", timeout=12.0)
        assert reached and sess.terminal_reason == "completed", (
            f"恢复后未 completed：state={sess.state} reason={sess.terminal_reason}")
    finally:
        _close_runtime(rt)


# =========================================================================== 组 2
def test_group2_true_death_still_switches():
    """② 真死→仍切：写平面健康 + 回合零进展（无 delta）→ 安全阀 V1 收口写 terminal。

    证明改动没有把「真死」也漏掉：放弃 lease 路径判死后，安全阀（观察者健康 + 有界宽限）
    仍是承重的切换机制。
    """
    runner = _EventDrivenRunner(safety_s=60.0)
    rt = _make_runtime(runner, no_auto_heartbeat=False, env_extra={
        "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": str(_SAFETY_PROGRESS_S),
        "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05",
        "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
    })
    try:
        sid = _create(rt.service)
        status, body = rt.service.prompt(sid, {"text": "g2-true-death"})
        assert status == 202, body
        assert runner.entered.wait(10.0), "器械自检失败：turn 未进入阻塞段"
        sess = rt.service._sessions[sid]
        started = time.monotonic()
        reached = _wait(lambda: sess.state == "terminal", timeout=6.0)
        elapsed = time.monotonic() - started
        worker = sess.worker
        if worker is not None and worker is not threading.current_thread():
            worker.join(timeout=5.0)
        terminals = _terminal_rows(rt.port, sid)
        _evidence("g2_true_death.json", {
            "phase": _PHASE, "elapsed_s": round(elapsed, 3),
            "state": sess.state, "terminal_reason": sess.terminal_reason,
            "terminal_error_code": sess.terminal_error_code,
            "safety_valve": sess.safety_valve,
            "terminal_reasons": [(r.get("data") or {}).get("reason") for r in terminals],
        })
        assert reached, "零进展真死未在界内切（安全阀未收口）"
        # 模块17 四轴：V1 无进展 = 进度停滞 → interrupted(resumable=true)，非 failed。
        assert sess.terminal_reason == "interrupted", sess.terminal_reason
        assert sess.interrupted_resumable is True, "V1 中断应可续（P3 续跑）"
        assert sess.terminal_error_code is None, sess.terminal_error_code
        assert sess.safety_valve == "no_progress", sess.safety_valve
        # 有界：不立即死（> 进度阈值附近），也不死等（≤ 阈值 + 余量）。
        assert elapsed >= _SAFETY_PROGRESS_S * 0.8, f"过早判死：{elapsed}"
        assert elapsed <= _SAFETY_PROGRESS_S + 4.0, f"死等超界：{elapsed}"
        assert any((r.get("data") or {}).get("reason") == "interrupted" for r in terminals), terminals
        assert all((r.get("data") or {}).get("error_code") is None for r in terminals), terminals
    finally:
        _close_runtime(rt)


# =========================================================================== 组 3
def test_group3_deferral_bounded_turns_unknown_not_death():
    """③ 有界：顺延误 B_def 到顶 → 转 ``unknown`` + 升级（不无限续命），仍**不**伪造死亡。

    自身静默 + 写平面持续卡（_AlwaysStall）→ 越过很小的 defer_max 后 ``last_status_reason``
    变 ``lease_unknown`` 且发出 ``lease.defer_exhausted`` probe；但回合仍在（unknown ≠ dead）。
    """
    clock = _ManualClock(int(time.time() * 1000))
    runner = _EventDrivenRunner(safety_s=60.0)
    rt = _make_runtime(runner, wrap_controller=_AlwaysStallController, clock=clock,
                       env_extra={"EUREKA_LEASE_DEFER_MAX_S": "0.2"})
    probes: list[tuple[str, dict]] = []
    rt.service._probe = lambda event, sess, **fields: probes.append((event, dict(fields)))
    try:
        sid = _create(rt.service)
        status, body = rt.service.prompt(sid, {"text": "g3-bounded"})
        assert status == 202, body
        assert runner.entered.wait(10.0), "器械自检失败：turn 未进入阻塞段"
        sess = rt.service._sessions[sid]
        clock.set(int(sess.lease_expires_at_ms) + 1000)

        outcome1 = rt.service._renew_with_backoff(
            sess, margin_ms=LEASE_RENEW_MARGIN_MS, interval_s=0.1,
            stop=threading.Event(), sleep_fn=lambda s: None)
        assert outcome1 == "deferred"
        assert sess.last_status_reason == "lease_fenced"
        # 越过 B_def（真实时间等待 > 0.2s）后再来一拍 → unknown + 升级，但仍无终态。
        time.sleep(0.25)
        outcome2 = rt.service._renew_with_backoff(
            sess, margin_ms=LEASE_RENEW_MARGIN_MS, interval_s=0.1,
            stop=threading.Event(), sleep_fn=lambda s: None)
        terminals = _terminal_rows(rt.port, sid)
        _evidence("g3_bounded.json", {
            "phase": _PHASE, "outcome1": outcome1, "outcome2": outcome2,
            "last_status_reason": sess.last_status_reason,
            "lease_fenced": bool(sess.lease_fenced), "state": sess.state,
            "halt": sess.halt.is_set(), "terminal_reasons": len(terminals),
            "probe_events": [e for e, _ in probes],
        })
        assert outcome2 == "deferred", outcome2
        assert sess.last_status_reason == "lease_unknown", sess.last_status_reason
        assert sess.lease_fenced is True
        assert any(e == "lease.defer_exhausted" for e, _ in probes), probes
        # unknown ≠ dead：不写终态、不 halt。
        assert sess.state == "busy", sess.state
        assert not sess.halt.is_set(), "unknown 被误当 dead（halt 被置）"
        assert terminals == [], "unknown 不得伪造终态"
    finally:
        _close_runtime(rt)


# =========================================================================== 组 4
def test_group4_classifier_axes_and_fencing():
    """④ 分类 + 三轴反事实 + fencing 不破。

    (a) classify：stall / stale / other。
    (b) 三轴：unknown≠dead / closed≠dead / heartbeat≠progress。
    (c) fencing：过期后旧 token 写被拒；重取（+1）后旧 token 仍拒、新 token 可写（单写者）。
    """
    from 模块i_EurekaProkaryon.event.lease import LeaseStore
    from 模块i_EurekaProkaryon.event.store import EventStore, new_event_id

    # (a) 分类
    assert classify_renew_failure(ExecutionError("EUREKA_NOT_READY", "x")) == "stall"
    assert classify_renew_failure(ExecutionError("EUREKA_SHARD_DOWN", "x")) == "stall"
    assert classify_renew_failure(ExecutionError("EUREKA_FENCING_STALE", "x")) == "stale"
    assert classify_renew_failure(TimeoutError("t")) == "stall"
    assert classify_renew_failure(RuntimeError("biz")) == "other"

    # (b) 三轴反事实（纯函数）
    def _axes(**kw):
        facts = {"state": "busy", "last_status_reason": None, "terminal_reason": None,
                 "terminal_error_code": None, "liveness_state": "active",
                 "activity_epoch": 0, "last_progress_mono": 0.0, "now_mono": 100.0,
                 "updated_at_ms": 1000, "fencing_token": 3}
        facts.update(kw)
        return compute_axes(facts)

    fenced = _axes(last_status_reason="lease_fenced")
    assert fenced["liveness"] == LIVENESS_UNKNOWN, fenced["liveness"]
    unknown = _axes(last_status_reason="lease_unknown")
    assert unknown["liveness"] == LIVENESS_UNKNOWN
    failed = _axes(state="terminal", terminal_reason="failed")
    assert failed["liveness"] == LIVENESS_UNKNOWN, "failed 终态不得判 dead（无独立死亡证据）"
    completed = _axes(state="terminal", terminal_reason="completed")
    assert completed["liveness"] == LIVENESS_ALIVE, "closed 必须 ≠ dead"
    dead = _axes(state="terminal", terminal_reason="process_exit")
    assert dead["liveness"] == LIVENESS_DEAD, "独立死亡原因才 dead"
    # heartbeat ≠ progress：updated_at_ms 走、last_progress_mono 不动 → age 未知、epoch 不动。
    hb = _axes(updated_at_ms=999_999, last_progress_mono=0.0, activity_epoch=7)
    assert hb["progress"]["epoch"] == 7
    assert hb["progress"]["age_ms"] is None, "无真实进展时刻不得用 updated_at_ms 冒充进展龄"

    # (c) fencing：过期后旧 token 被拒；重取后旧 token 仍拒、新 token 可写。
    # 注：``EventStore._assert_lease_active`` 用**真实墙钟**判过期，故本节 LeaseStore 不注入
    # 时钟，过期用直接 UPDATE expires_at_ms 到过去（与 test_r15_e12 同法），避免双时钟错配。
    tmpdir = tempfile.mkdtemp(prefix="anya_fence_")
    db_path = os.path.join(tmpdir, "truth.db")
    store = EventStore(db_path)
    lease = LeaseStore(store, ttl_ms=30000)
    sid = new_session_id()
    old_token = None
    new_token = None
    old_after_reacquire = None
    new_write_ok = None
    old_before = None
    try:
        acquired = lease.acquire(sid, "exec-anya", "shard_1")
        old_token = int(acquired["fencing_token"])
        store.append({
            "event_id": new_event_id(), "aggregate_id": sid, "type": "session.created",
            "data": {"session_id": sid}, "durable": True, "fencing_token": old_token,
            "schema_version": 1,
        })
        # 过期：把 expires_at_ms 推到真实时钟之前（等价 TTL 过后）。
        past = int(time.time() * 1000) - 1000
        with store._lock:
            store._conn.execute(
                "UPDATE aep_lease SET expires_at_ms = ? WHERE session_id = ?", (past, sid))
            store._conn.commit()
        # 旧 token 写（超时后）→ STALE。
        try:
            store.append({
                "event_id": new_event_id(), "aggregate_id": sid, "type": "message.user",
                "data": {"message_id": "m1", "role": "user", "text": "x"},
                "durable": True, "fencing_token": old_token, "schema_version": 1,
            })
        except Exception as exc:  # noqa: BLE001
            old_before = getattr(exc, "code", type(exc).__name__)
        # 重取所有权（token+1）。
        takeover = lease.acquire(sid, "exec-anya", "shard_1")
        new_token = int(takeover["fencing_token"])
        # 旧 token 仍被拒。
        try:
            store.append({
                "event_id": new_event_id(), "aggregate_id": sid, "type": "message.user",
                "data": {"message_id": "m2", "role": "user", "text": "y"},
                "durable": True, "fencing_token": old_token, "schema_version": 1,
            })
        except Exception as exc:  # noqa: BLE001
            old_after_reacquire = getattr(exc, "code", type(exc).__name__)
        # 新 token 可写（单写者）。
        try:
            store.append({
                "event_id": new_event_id(), "aggregate_id": sid, "type": "message.user",
                "data": {"message_id": "m3", "role": "user", "text": "z"},
                "durable": True, "fencing_token": new_token, "schema_version": 1,
            })
            new_write_ok = True
        except Exception as exc:  # noqa: BLE001
            new_write_ok = getattr(exc, "code", type(exc).__name__)
        _evidence("g4_fencing.json", {
            "phase": _PHASE, "old_token": old_token, "new_token": new_token,
            "old_before": old_before, "old_after_reacquire": old_after_reacquire,
            "new_write_ok": new_write_ok,
        })
        assert old_before == "EUREKA_FENCING_STALE", old_before
        assert new_token > old_token
        assert old_after_reacquire == "EUREKA_FENCING_STALE", old_after_reacquire
        assert new_write_ok is True, new_write_ok
    finally:
        try:
            store.close()
        except Exception:  # noqa: BLE001
            pass
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
