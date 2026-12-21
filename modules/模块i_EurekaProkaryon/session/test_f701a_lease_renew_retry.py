"""F701-a 第四轮 · B3 续租容错窗（窗口内退避重试）红先证套件。

红队 B3 缺陷：默认 margin=5s / interval=2.5s ⇒ 一个到期窗口内仅约 2 拍；续租瞬时失败
k≥2 时第 3 拍落到 ``expires_at<=now`` 判 STALE → idle(lease_expired)。

本套件：
- 负例 ``test_old_two_beat_k3_expires``：旧两拍 + k=3 注入 ⇒ 租约过期/token 不动（修复前后都应通过）。
- k 矩阵：k=1/2/3/4 → ``renewed``；k=5 → ``lost``（``retry_exhausted`` + durable 非 completed）。
- healthz additive：三新键存在且 lost 后计数增。

修复前 RED：``_renew_with_backoff`` 不存在 → ``assert callable(...)`` 失败（非 import/collect）。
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
from execution import ExecutionService, LEASE_RENEW_MARGIN_MS  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelCancelled, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_TS = os.environ.get("EUREKA_F701A_ROUND4_TS", "20261127T050637Z")
_LOGS_DIR = os.path.join(_REPO_ROOT, "evidence", "tasks", "f701a",
                         f"lease_hardening_{_TS}", "round4", "logs")
_PHASE = os.environ.get("EUREKA_F701A_ROUND4_PHASE", "green")

_TTL_MS = 40000
_INTERVAL_S = 2.5
_RETRY_EXHAUSTED = "retry_exhausted"


def _evidence(name: str, payload: dict) -> None:
    try:
        os.makedirs(_LOGS_DIR, exist_ok=True)
        with open(os.path.join(_LOGS_DIR, name), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True, default=str)
    except OSError:
        pass


def _lease_view(lease) -> dict | None:
    return None if lease is None else lease.to_dict()


def _response(text: str = "r4-done") -> ModelResponse:
    return ModelResponse(text=text, tool_calls=[], usage={}, latency_ms=1,
                         http_status=200, model="scripted")


class _LeaseStorePort(FakeEventPort):
    """事件面 = FakeEventPort；租约权威 = 真实 LeaseStore（同库同行）。"""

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
    def __init__(self, safety_s: float = 30.0, text: str = "r4-done") -> None:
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


class _FailFirstNController:
    """前 k 次 renew 抛闭集内瞬时码（默认 EUREKA_SHARD_DOWN），之后委托真实。"""

    def __init__(self, inner, k: int, code: str = "EUREKA_SHARD_DOWN") -> None:
        self._inner = inner
        self._k = max(0, int(k))
        self._code = code
        self._lock = threading.Lock()
        self.calls = 0
        self.failed = 0

    def renew(self, session_id: str, fencing_token: int):
        with self._lock:
            self.calls += 1
            if self.failed < self._k:
                self.failed += 1
                raise ExecutionError(self._code, "injected transient renew failure",
                                     session_id, {"injected": True, "k": self._k})
        return self._inner.renew(session_id, fencing_token)

    def __getattr__(self, name):
        return getattr(self._inner, name)


class _NoAutoHeartbeatService(ExecutionService):
    """摘除自动心跳线程（矩阵用手动调 ``_renew_with_backoff``，避免真实时间干扰）。"""

    def _start_lease_heartbeat(self, sess):
        return None


def _make_runtime(k: int, runner, *, clock=None, no_auto_heartbeat: bool = True):
    from 模块i_EurekaProkaryon.event.lease import LeaseStore
    from 模块i_EurekaProkaryon.event.store import EventStore

    tmpdir = tempfile.mkdtemp(prefix="f701a_r4_")
    db_path = os.path.join(tmpdir, "truth.db")
    store = EventStore(db_path)
    clock_fn = clock.now_ms if clock is not None else None
    lease_store = LeaseStore(store, ttl_ms=_TTL_MS, clock_ms=clock_fn)
    port = _LeaseStorePort(lease_store, clock_ms=clock_fn)
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    inner = AepController(port, executor_id="exec-f701a-r4", pool=pool, lease_ttl_ms=_TTL_MS)
    controller = _FailFirstNController(inner, k)
    config = ExecConfig.from_env(env={"EUREKA_LEASE_TTL_MS": str(_TTL_MS),
                                      "EUREKA_INSTANCE_ID": f"f701a-r4-{k}"})
    service_cls = _NoAutoHeartbeatService if no_auto_heartbeat else ExecutionService
    service = service_cls(port=port, pool=pool, controller=controller, config=config,
                          runner=runner)
    return SimpleNamespace(service=service, port=port, pool=pool, controller=controller,
                           inner=inner, lease_store=lease_store, store=store,
                           tmpdir=tmpdir, db_path=db_path, clock=clock)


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


def _prepare_busy_session(rt: SimpleNamespace, runner: _EventDrivenRunner):
    sid = _create(rt.service)
    status, body = rt.service.prompt(sid, {"text": "r4-matrix"})
    assert status == 202, body
    assert runner.entered.wait(10.0), "器械自检失败：turn 未进入阻塞段"
    sess = rt.service._sessions[sid]
    return sid, sess


def _terminal_rows(port: FakeEventPort, sid: str) -> list[dict]:
    return [row for row in port.events_for(sid) if row.get("type") == "session.terminal"]


# --------------------------------------------------------------------------- 负例
def test_old_two_beat_k3_expires():
    """旧两拍（窗口起点 +5s/+7.5s）+ k=3 注入 ⇒ 租约过期、token 不前进（修复前后皆通过）。"""
    clock = _ManualClock(int(time.time() * 1000))
    runner = _EventDrivenRunner(safety_s=10.0)
    rt = _make_runtime(3, runner, clock=clock)
    try:
        sid, sess = _prepare_busy_session(rt, runner)
        lease0 = rt.controller.lease(sid)
        assert lease0 is not None
        token0 = int(lease0.fencing_token)
        expires0 = int(lease0.expires_at_ms)
        window_start = expires0 - LEASE_RENEW_MARGIN_MS
        failures = []
        for delta_s in (5.0, 7.5):
            clock.set(window_start + int(delta_s * 1000))
            try:
                rt.service._maybe_renew_locked(sess, margin_ms=LEASE_RENEW_MARGIN_MS)
                failures.append({"at_s": delta_s, "raised": None})
            except Exception as exc:  # noqa: BLE001
                failures.append({"at_s": delta_s, "raised": getattr(exc, "code", type(exc).__name__)})
        now_ms = clock.now_ms()
        lease1 = rt.controller.lease(sid)
        _evidence(f"neg_old_two_beat_k3_{_PHASE}.json", {
            "phase": _PHASE, "ttl_ms": _TTL_MS, "window_start_ms": window_start,
            "failures": failures,
            "token_initial": token0,
            "token_final": None if lease1 is None else int(lease1.fencing_token),
            "expires_initial": expires0,
            "now_ms": now_ms,
            "lease_expired": lease1 is not None and int(lease1.expires_at_ms) <= now_ms,
        })
        assert all(item["raised"] for item in failures), failures
        assert lease1 is not None and int(lease1.fencing_token) == token0, (
            "旧两拍 + k=3 竟成功续租（负例失效）")
        assert int(lease1.expires_at_ms) <= now_ms, "旧两拍 + k=3 租约竟未过期（负例失效）"
    finally:
        _close_runtime(rt)


# --------------------------------------------------------------------------- k 矩阵
@pytest.mark.parametrize("k", [1, 2, 3, 4])
def test_renew_with_backoff_recovers(k):
    """k=1/2/3/4 瞬时失败 → 同一窗口内退避重试恢复续租（token/expires 前进）。"""
    clock = _ManualClock(int(time.time() * 1000))
    runner = _EventDrivenRunner(safety_s=10.0)
    rt = _make_runtime(k, runner, clock=clock)
    probes: list[tuple[str, dict]] = []
    rt.service._probe = lambda event, sess, **fields: probes.append((event, dict(fields)))
    try:
        sid, sess = _prepare_busy_session(rt, runner)
        assert callable(getattr(rt.service, "_renew_with_backoff", None)), (
            "ExecutionService._renew_with_backoff 不存在（RED：无窗口内退避重试）")
        lease0 = rt.controller.lease(sid)
        token0 = int(lease0.fencing_token)
        expires0 = int(lease0.expires_at_ms)
        clock.set(expires0 - LEASE_RENEW_MARGIN_MS)
        outcome = rt.service._renew_with_backoff(
            sess, margin_ms=LEASE_RENEW_MARGIN_MS, interval_s=_INTERVAL_S,
            stop=threading.Event(), sleep_fn=_sleep_advancing(clock))
        now_ms = clock.now_ms()
        _evidence(f"matrix_k{k}_{_PHASE}.json", {
            "phase": _PHASE, "k": k, "outcome": outcome,
            "token_initial": token0, "token_final": int(sess.fencing_token),
            "expires_initial": expires0, "expires_final": int(sess.lease_expires_at_ms),
            "now_ms": now_ms,
            "lease_lost_reason": getattr(sess, "lease_lost_reason", None),
            "injected_failures": int(rt.controller.failed),
            "probe_events": [event for event, _ in probes],
        })
        assert outcome == "renewed", f"k={k} 未恢复续租：{outcome}"
        assert int(rt.controller.failed) == k, (rt.controller.failed, k)
        assert int(sess.fencing_token) > token0, "token 未前进"
        assert int(sess.lease_expires_at_ms) > now_ms, "续租后 expires 未越过 now"
        assert getattr(sess, "lease_lost_reason", None) is None
        assert not sess.halt.is_set()
        # 红队判据：恢复续租后 turn 必须最终 completed（不放宽既有断言）。
        runner.release()
        reached = _wait(lambda: sess.state == "terminal", timeout=10.0)
        terminal_reason = sess.terminal_reason
        _evidence(f"matrix_k{k}_{_PHASE}_completed.json", {
            "phase": _PHASE, "k": k, "outcome": outcome,
            "terminal_state": sess.state, "terminal_reason": terminal_reason,
            "token_final": int(sess.fencing_token),
        })
        assert reached, f"k={k} 恢复续租后 turn 未在界内终态（state={sess.state}）"
        assert terminal_reason == "completed", (
            f"k={k} 恢复续租后 turn 未 completed：terminal_reason={terminal_reason}")
    finally:
        _close_runtime(rt)


def test_renew_with_backoff_k5_defers_not_death():
    """k=5 瞬时失败耗尽 → **有界顺延**（不判死）：保回合、标 fenced、无 terminal；
    恢复后下一次 backoff 续租成功、token 前进（恢复后续写）。

    Guardrail ⑥：旧 ``test_renew_with_backoff_k5_exhausts_visible`` 钉的是
    「耗尽 → lost → _terminate_locked(failed)」这一**缺陷契约**（事故真根）。修复目的即
    移除它；新断言更强：要求不误死 + 恢复后续租 + 顺延期间 worker 不被杀 + 无终态。
    """
    clock = _ManualClock(int(time.time() * 1000))
    runner = _EventDrivenRunner(safety_s=30.0)
    rt = _make_runtime(5, runner, clock=clock)
    probes: list[tuple[str, dict]] = []
    rt.service._probe = lambda event, sess, **fields: probes.append((event, dict(fields)))
    try:
        sid, sess = _prepare_busy_session(rt, runner)
        assert callable(getattr(rt.service, "_renew_with_backoff", None)), (
            "ExecutionService._renew_with_backoff 不存在（RED）")
        lease0 = rt.controller.lease(sid)
        token0 = int(lease0.fencing_token)
        expires0 = int(lease0.expires_at_ms)
        clock.set(expires0 - LEASE_RENEW_MARGIN_MS)
        outcome = rt.service._renew_with_backoff(
            sess, margin_ms=LEASE_RENEW_MARGIN_MS, interval_s=_INTERVAL_S,
            stop=threading.Event(), sleep_fn=_sleep_advancing(clock))
        worker = sess.worker
        alive_after = bool(worker is not None and worker.is_alive())
        terminals = _terminal_rows(rt.port, sid)
        _evidence(f"matrix_k5_defer_{_PHASE}.json", {
            "phase": _PHASE, "k": 5, "outcome": outcome,
            "token_initial": token0, "token_final": int(sess.fencing_token),
            "lease_fenced": bool(sess.lease_fenced),
            "last_status_reason": getattr(sess, "last_status_reason", None),
            "lease_lost_reason": getattr(sess, "lease_lost_reason", None),
            "halt_set": sess.halt.is_set(), "cancel_set": sess.cancel_event.is_set(),
            "worker_alive": alive_after, "state": sess.state,
            "terminal_reasons": [(row.get("data") or {}).get("reason") for row in terminals],
            "probe_events": [event for event, _ in probes],
        })
        assert outcome == "deferred", f"k=5 应顺延（非判死），实得 {outcome}"
        assert getattr(sess, "lease_lost_reason", None) is None, "顺延被误判为 lease_lost"
        assert sess.lease_fenced is True, "顺延未标记 fenced"
        assert sess.last_status_reason == "lease_fenced"
        assert not sess.halt.is_set() and not sess.cancel_event.is_set(), "顺延误置 cancel/halt"
        assert sess.state == "busy", f"顺延期间回合不应结束：state={sess.state}"
        assert alive_after, "顺延期间 worker 不应被杀"
        assert terminals == [], f"顺延路径不得写终态：{terminals}"

        # 恢复：注入的 5 次失败已耗尽 → 下一次 backoff 正常续租并清 fenced（恢复后续写）。
        outcome2 = rt.service._renew_with_backoff(
            sess, margin_ms=LEASE_RENEW_MARGIN_MS, interval_s=_INTERVAL_S,
            stop=threading.Event(), sleep_fn=_sleep_advancing(clock))
        assert outcome2 == "renewed", f"恢复后应续租成功，实得 {outcome2}"
        assert int(sess.fencing_token) > token0, "恢复后 token 未前进"
        assert sess.lease_fenced is False, "恢复后 fenced 未清除"
        assert getattr(sess, "last_status_reason", None) is None
        runner.release()
        reached = _wait(lambda: sess.state == "terminal", timeout=12.0)
        assert reached and sess.terminal_reason == "completed", (
            f"恢复后续写未完成：state={sess.state} reason={sess.terminal_reason}")
    finally:
        _close_runtime(rt)


# --------------------------------------------------------------------------- healthz
def test_healthz_exposes_lease_retry_counters():
    """healthz counters 含 lease 三旧键 + 两新顺延键；stall 顺延后 renew/deferred 计数增。

    Guardrail ⑥：旧版本用「clock 越过 expires → lost」触发计数；修复后 stale 会重取所有权
    （不 lost），故改注入恒失败（k=999）以覆盖顺延计数路径，断言不判死 + 顺延计数前进。
    """
    clock = _ManualClock(int(time.time() * 1000))
    runner = _EventDrivenRunner(safety_s=30.0)
    rt = _make_runtime(999, runner, clock=clock)
    try:
        sid, sess = _prepare_busy_session(rt, runner)
        assert callable(getattr(rt.service, "_renew_with_backoff", None)), (
            "ExecutionService._renew_with_backoff 不存在（RED）")
        counters0 = rt.service.healthz()["counters"]
        for key in ("lease_renew_failures_total", "lease_heartbeat_lock_timeouts_total",
                    "lease_lost_total", "lease_deferred_total",
                    "lease_deferred_exhausted_total"):
            assert key in counters0, key
        clock.set(int(sess.lease_expires_at_ms) + 1000)
        outcome = rt.service._renew_with_backoff(
            sess, margin_ms=LEASE_RENEW_MARGIN_MS, interval_s=_INTERVAL_S,
            stop=threading.Event(), sleep_fn=_sleep_advancing(clock))
        counters1 = rt.service.healthz()["counters"]
        _evidence(f"healthz_counters_{_PHASE}.json", {
            "phase": _PHASE, "outcome": outcome,
            "counters_before": counters0, "counters_after": counters1,
        })
        assert outcome == "deferred", outcome
        assert int(counters1["lease_renew_failures_total"]) >= 1
        assert int(counters1["lease_deferred_total"]) >= 1
    finally:
        _close_runtime(rt)


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
