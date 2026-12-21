"""2026-12-15 内核 /healthz 池快照 ↔ Autoscaler ABBA 自死锁回归测试。

锁序契约（唯一合法嵌套方向）：``autoscaler._lock -> pool._lock``。
禁止持有 ``pool._lock`` 时再取 ``autoscaler._lock``。

仅纯逻辑 Pool（manage_processes=False）+ 不启停任何进程 / 不触网络 / 不碰真实 DB。
"""

from __future__ import annotations

import os
import sys
import threading
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_SESSION_DIR = os.path.join(os.path.dirname(_HERE), "session")
for _path in (_HERE, _SESSION_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from autoscaler import Autoscaler, AutoscaleConfig  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_AUTOSCALER_KEYS = ("desired", "current", "last_action", "cooldown_remaining_ms")
_POOL_KEYS = ("mode", "n_current", "n_target", "shards")


def _make_pool_scaler(*, apply: bool = False):
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=3,
                     target_shards=1, target_sessions_per_shard=4,
                     scale_cooldown_ms=0).normalize()
    pool = Pool(cfg, manage_processes=False)
    scaler = Autoscaler(
        pool,
        AutoscaleConfig(mode="adaptive", min_shards=1, max_shards=3,
                        target_sessions_per_shard=4, high_watermark=0.75,
                        low_watermark=0.25, cooldown_ms=0),
        apply=apply, avail_probe=lambda: 20000,
    )
    pool.autoscaler = scaler
    return pool, scaler


def _assert_snapshot_fields(snap: dict) -> None:
    assert isinstance(snap, dict)
    for key in _POOL_KEYS:
        assert key in snap, f"pool 快照缺字段 {key}: {sorted(snap)}"
    for key in _AUTOSCALER_KEYS:
        assert key in snap, f"快照缺 autoscaler 字段 {key}: {sorted(snap)}"
    assert isinstance(snap["shards"], list)
    assert isinstance(snap["last_action"], dict)
    assert isinstance(snap["desired"], int)
    assert isinstance(snap["current"], int)
    assert isinstance(snap["cooldown_remaining_ms"], int)
    assert isinstance(snap.get("autoscaler_status_stale"), bool), (
        f"快照缺 autoscaler_status_stale 布尔标记: {sorted(snap)}")
    assert snap["desired"] is not True and snap["desired"] is not False
    assert snap["current"] is not True and snap["current"] is not False


# ---------------------------------------------------------------- RED/GREEN core
def test_orchestrated_snapshot_nonblocking_vs_evaluate_no_abba_deadlock():
    """确定性编排：autoscaler 持自锁后等 pool 锁；snapshot 持 pool 锁时不得再要
    autoscaler 锁（旧实现会 ABBA 永久死锁，线程 join 超时 → 红；新实现通过）。
    """
    pool, scaler = _make_pool_scaler(apply=False)
    a_in_snapshot = threading.Event()
    b_holding_autoscaler_then_pool = threading.Event()
    done_a = threading.Event()
    done_b = threading.Event()
    result: dict = {}
    errors: list[BaseException] = []
    errors_lock = threading.Lock()

    orig_alive = pool.alive_shards
    orig_snapshot_locked = pool._snapshot_locked

    def hooked_alive():
        # B 已在 evaluate 内持有 autoscaler._lock，先等 A 进入 pool 锁内快照；
        # 旧实现 A 会在 _snapshot_locked 内等 autoscaler 锁 → 互锁。
        b_holding_autoscaler_then_pool.set()
        a_in_snapshot.wait(timeout=2.0)
        return orig_alive()

    def hooked_snapshot_locked():
        # A 此时已持有 pool._lock（调用方 snapshot_nonblocking 已 acquire）。
        a_in_snapshot.set()
        return orig_snapshot_locked()

    pool.alive_shards = hooked_alive  # type: ignore[method-assign]
    pool._snapshot_locked = hooked_snapshot_locked  # type: ignore[method-assign]

    def run_b() -> None:
        try:
            decision = scaler.evaluate(active_sessions=0, avail_mb=20000, now_ms=1000)
            result["decision"] = decision
        except BaseException as exc:  # noqa: BLE001
            with errors_lock:
                errors.append(exc)
        finally:
            done_b.set()

    def run_a() -> None:
        try:
            result["snap"] = pool.snapshot_nonblocking()
        except BaseException as exc:  # noqa: BLE001
            with errors_lock:
                errors.append(exc)
        finally:
            done_a.set()

    tb = threading.Thread(target=run_b, name="redteam-autoscaler", daemon=True)
    ta = threading.Thread(target=run_a, name="redteam-healthz-snapshot", daemon=True)
    try:
        tb.start()
        assert b_holding_autoscaler_then_pool.wait(timeout=2.0), (
            "编排未就位：autoscaler 未进入 evaluate 的 pool 读取点")
        ta.start()
        ta.join(timeout=2.0)
        tb.join(timeout=2.0)
        assert done_a.is_set(), "snapshot_nonblocking 死锁/超时（线程未返回）"
        assert done_b.is_set(), "autoscaler.evaluate 死锁/超时（线程未返回）"
        assert not errors, f"并发路径抛出异常: {errors}"
        snap = result.get("snap")
        assert isinstance(snap, dict)
        for key in _POOL_KEYS:
            assert key in snap, f"编排路径 pool 快照缺字段 {key}"
        decision = result.get("decision")
        assert decision is not None and decision.action == "hold"
        assert int(decision.current) == 1
    finally:
        # 只清理实例属性，绝不在此处抢 pool/autoscaler 锁（旧实现可能仍阻塞）。
        pool.__dict__.pop("alive_shards", None)
        pool.__dict__.pop("_snapshot_locked", None)
        a_in_snapshot.set()
        if done_a.is_set() and done_b.is_set():
            # 无竞争下再取一次：autoscaler 字段完整且与 status() 一致。
            fresh = pool.snapshot_nonblocking()
            _assert_snapshot_fields(fresh)
            st = scaler.status()
            for key in _AUTOSCALER_KEYS:
                assert fresh[key] == st[key], (
                    f"无竞争快照 {key}={fresh[key]!r} != status {st[key]!r}")


def test_concurrent_snapshot_and_autoscaler_rounds_no_deadlock_fields_complete():
    """并发 50 轮：snapshot_nonblocking + snapshot + evaluate 均无死锁且字段完整。"""
    pool, scaler = _make_pool_scaler(apply=False)
    rounds = 50
    barrier = threading.Barrier(3)
    errors: list[BaseException] = []
    errors_lock = threading.Lock()
    counts = {"nb": 0, "sync": 0, "eval": 0}

    def run_nb() -> None:
        try:
            barrier.wait(timeout=3.0)
            for _ in range(rounds):
                snap = pool.snapshot_nonblocking()
                _assert_snapshot_fields(snap)
                counts["nb"] += 1
        except BaseException as exc:  # noqa: BLE001
            with errors_lock:
                errors.append(exc)

    def run_sync() -> None:
        try:
            barrier.wait(timeout=3.0)
            for _ in range(rounds):
                snap = pool.snapshot()
                _assert_snapshot_fields(snap)
                counts["sync"] += 1
        except BaseException as exc:  # noqa: BLE001
            with errors_lock:
                errors.append(exc)

    def run_eval() -> None:
        try:
            barrier.wait(timeout=3.0)
            for i in range(rounds):
                decision = scaler.evaluate(active_sessions=0, avail_mb=20000,
                                           now_ms=1000 + i)
                assert decision.action == "hold", decision
                assert int(decision.current) == 1, decision
                counts["eval"] += 1
        except BaseException as exc:  # noqa: BLE001
            with errors_lock:
                errors.append(exc)

    threads = [
        threading.Thread(target=run_nb, name="snap-nb", daemon=True),
        threading.Thread(target=run_sync, name="snap-sync", daemon=True),
        threading.Thread(target=run_eval, name="autoscaler-eval", daemon=True),
    ]
    try:
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=5.0)
        assert all(not t.is_alive() for t in threads), (
            "并发 50 轮存在未返回线程（疑似死锁）")
        assert not errors, f"并发 50 轮抛出异常: {errors}"
        assert counts == {"nb": rounds, "sync": rounds, "eval": rounds}, counts
        fresh = pool.snapshot_nonblocking()
        _assert_snapshot_fields(fresh)
        st = scaler.status()
        for key in _AUTOSCALER_KEYS:
            assert fresh[key] == st[key], (
                f"autoscaler 字段 {key}={fresh[key]!r} != status {st[key]!r}")
        assert fresh["current"] == fresh["n_current"] == 1
    finally:
        pool.shutdown()


# ---------------------------------------------------- cache / nonblocking semantics
class _ExplodingAutoscaler:
    """任何请求 autoscaler 状态/取锁的动作都记账；缓存回退路径必须零调用。"""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.lock = threading.Lock()

    def status(self, *args, **kwargs):
        self.calls.append("status")
        raise AssertionError("缓存回退路径不得调用 autoscaler.status()")

    def status_snapshot(self, *args, **kwargs):
        self.calls.append("status_snapshot")
        raise AssertionError("缓存回退路径不得调用 autoscaler.status_snapshot()")


def test_pool_lock_unavailable_cache_path_never_touches_autoscaler_lock():
    """pool 锁被占：缓存回退 / 最小块路径不得调用 autoscaler 或取 autoscaler 锁。"""
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=3,
                     target_shards=1, target_sessions_per_shard=4).normalize()
    pool = Pool(cfg, manage_processes=False)
    fake = _ExplodingAutoscaler()
    pool.autoscaler = fake
    pool._snapshot_cache = {
        "mode": "adaptive", "n_current": 1, "n_target": 1,
        "desired": 1, "current": 1,
        "last_action": {"action": "none", "reason": "init", "ts_ms": 0},
        "cooldown_remaining_ms": 0, "shards": [],
    }
    held = threading.Event()
    release = threading.Event()

    def hold_pool_lock() -> None:
        with pool._lock:
            held.set()
            release.wait(timeout=2.0)

    holder = threading.Thread(target=hold_pool_lock, daemon=True)
    try:
        holder.start()
        assert held.wait(timeout=2.0)
        t0 = time.perf_counter()
        cached = pool.snapshot_nonblocking()
        elapsed = time.perf_counter() - t0
        assert elapsed < 0.3, f"pool 锁被占时 snapshot_nonblocking 阻塞 {elapsed:.2f}s"
        assert cached.get("snapshot_stale") is True
        assert cached["desired"] == 1 and cached["current"] == 1
        assert fake.calls == [], f"缓存回退路径触碰 autoscaler: {fake.calls}"
        assert not fake.lock.locked()
    finally:
        release.set()
        holder.join(timeout=2.0)

    # 无缓存的最小静态块路径同样不得触碰 autoscaler。
    pool._snapshot_cache = None
    held2 = threading.Event()
    release2 = threading.Event()

    def hold_pool_lock2() -> None:
        with pool._lock:
            held2.set()
            release2.wait(timeout=2.0)

    holder2 = threading.Thread(target=hold_pool_lock2, daemon=True)
    try:
        holder2.start()
        assert held2.wait(timeout=2.0)
        t0 = time.perf_counter()
        minimal = pool.snapshot_nonblocking()
        elapsed = time.perf_counter() - t0
        assert elapsed < 0.3, f"pool 锁被占时最小块路径阻塞 {elapsed:.2f}s"
        assert minimal.get("snapshot_stale") is True
        assert minimal.get("shards") == []
        assert fake.calls == [], f"最小块路径触碰 autoscaler: {fake.calls}"
    finally:
        release2.set()
        holder2.join(timeout=2.0)
        pool.shutdown()


def test_autoscaler_lock_busy_snapshot_nonblocking_does_not_block():
    """G7：autoscaler 锁被 evaluate 长操作持有时，snapshot_nonblocking 不阻塞。"""
    pool, scaler = _make_pool_scaler(apply=False)
    held = threading.Event()
    release = threading.Event()
    result: dict = {}
    errors: list[BaseException] = []

    def hold_autoscaler_lock() -> None:
        with scaler._lock:
            held.set()
            release.wait(timeout=2.0)

    def call_snapshot() -> None:
        try:
            t0 = time.perf_counter()
            result["snap"] = pool.snapshot_nonblocking()
            result["elapsed"] = time.perf_counter() - t0
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    holder = threading.Thread(target=hold_autoscaler_lock, daemon=True)
    caller = threading.Thread(target=call_snapshot, name="snap-nb-busy", daemon=True)
    try:
        holder.start()
        assert held.wait(timeout=2.0)
        caller.start()
        caller.join(timeout=1.5)
        assert not caller.is_alive(), "snapshot_nonblocking 被 autoscaler 锁阻塞（G7 破坏）"
        assert not errors, errors
        elapsed = result.get("elapsed", 99.0)
        assert elapsed < 0.3, f"snapshot_nonblocking 在 autoscaler 锁忙时耗时 {elapsed:.2f}s"
        _assert_snapshot_fields(result["snap"])
    finally:
        release.set()
        holder.join(timeout=2.0)
        if caller.is_alive():
            caller.join(timeout=2.0)
        pool.shutdown()


# --------------------------------------------- GAP-1 / GAP-2 robustness (HK)
class _RaisingStatusAutoscaler:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def status(self, *args, **kwargs):
        self.calls.append("status")
        raise RuntimeError("injected autoscaler.status failure")

    def status_snapshot(self, *args, **kwargs):
        self.calls.append("status_snapshot")
        raise RuntimeError("injected autoscaler.status_snapshot failure")


class _PartialStatusAutoscaler:
    """返回缺键/类型不完整的状态字典，验证字段归一化与诚实降级。"""

    def __init__(self, sync_payload: dict, snapshot_payload: dict) -> None:
        self._sync = sync_payload
        self._snapshot = snapshot_payload

    def status(self, *args, **kwargs):
        return dict(self._sync)

    def status_snapshot(self, *args, **kwargs):
        return dict(self._snapshot)


def test_gap1_snapshot_sync_autoscaler_failure_has_complete_honest_fields():
    """GAP-1：autoscaler 状态异常时四字段恒在，类型与正常路径一致，值为诚实降级。"""
    pool, _scaler = _make_pool_scaler(apply=False)
    pool.autoscaler = _RaisingStatusAutoscaler()
    try:
        snap = pool.snapshot()
        _assert_snapshot_fields(snap)
        assert snap["desired"] == snap["n_target"] == 1
        assert snap["current"] == snap["n_current"] == 1
        assert snap["cooldown_remaining_ms"] == 0
        assert snap["last_action"]["action"] == "none"
        assert snap["last_action"]["reason"] == "autoscaler_status_unavailable"
        assert snap["autoscaler_status_stale"] is True

        nb = pool.snapshot_nonblocking()
        _assert_snapshot_fields(nb)
        assert nb["desired"] == nb["n_target"] == 1
        assert nb["current"] == nb["n_current"] == 1
        assert nb["cooldown_remaining_ms"] == 0
        assert nb["last_action"]["reason"] == "autoscaler_status_unavailable"
        assert nb["autoscaler_status_stale"] is True
    finally:
        pool.shutdown()


def test_gap1_snapshot_without_autoscaler_has_complete_honest_fields():
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=3,
                     target_shards=1, target_sessions_per_shard=4).normalize()
    pool = Pool(cfg, manage_processes=False)
    try:
        for snap in (pool.snapshot(), pool.snapshot_nonblocking()):
            _assert_snapshot_fields(snap)
            assert snap["desired"] == snap["n_target"] == 1
            assert snap["current"] == snap["n_current"] == 1
            assert snap["cooldown_remaining_ms"] == 0
            assert snap["last_action"]["action"] == "none"
            assert snap["last_action"]["reason"] == "autoscaler_unavailable"
            assert snap["autoscaler_status_stale"] is True
    finally:
        pool.shutdown()


def test_gap1_partial_autoscaler_status_is_completed_with_types():
    """部分键合法时保留合法值、只补缺失/非法键；缺键视为降级 stale。"""
    pool, _scaler = _make_pool_scaler(apply=False)
    pool.autoscaler = _PartialStatusAutoscaler(
        sync_payload={"desired": 2, "last_action": {"action": "none", "reason": "partial"}},
        snapshot_payload={"desired": 2, "current": 3},
    )
    try:
        sync_snap = pool.snapshot()
        _assert_snapshot_fields(sync_snap)
        assert sync_snap["desired"] == 2
        assert sync_snap["current"] == sync_snap["n_current"] == 1
        assert sync_snap["cooldown_remaining_ms"] == 0
        assert sync_snap["last_action"]["action"] == "none"
        assert sync_snap["last_action"]["reason"] == "partial"
        for key in ("action", "reason", "ts_ms", "from_n", "to_n", "migration_count"):
            assert key in sync_snap["last_action"], (
                f"last_action 缺子键 {key}: {sync_snap['last_action']}")
        assert sync_snap["autoscaler_status_stale"] is True

        nb_snap = pool.snapshot_nonblocking()
        _assert_snapshot_fields(nb_snap)
        assert nb_snap["desired"] == 2
        assert nb_snap["current"] == 3
        assert nb_snap["cooldown_remaining_ms"] == 0
        assert nb_snap["last_action"]["reason"] == "autoscaler_status_unavailable"
        assert nb_snap["autoscaler_status_stale"] is True
    finally:
        pool.shutdown()


def test_gap2_status_snapshot_marks_stale_and_fresh_consistently():
    """GAP-2：status_snapshot 锁忙降级 stale=True；新鲜/status 恒 stale=False。"""
    pool, scaler = _make_pool_scaler(apply=False)
    try:
        fresh = scaler.status_snapshot(current=1)
        for key in _AUTOSCALER_KEYS:
            assert key in fresh, f"status_snapshot 缺 {key}: {sorted(fresh)}"
        assert fresh.get("stale") is False

        st = scaler.status(current=1)
        for key in _AUTOSCALER_KEYS:
            assert key in st
        assert st.get("stale") is False
        assert scaler._status_cache.get("stale") is False

        held = threading.Event()
        release = threading.Event()

        def hold_and_mutate() -> None:
            with scaler._lock:
                scaler._desired = 7
                held.set()
                release.wait(timeout=2.0)

        holder = threading.Thread(target=hold_and_mutate, daemon=True)
        try:
            holder.start()
            assert held.wait(timeout=2.0)
            busy = scaler.status_snapshot(current=1)
            for key in _AUTOSCALER_KEYS:
                assert key in busy, f"锁忙降级缺 {key}: {sorted(busy)}"
            assert busy.get("stale") is True
            assert busy["desired"] == 1, "锁忙降级应返回最近发布缓存（不是 live _desired=7）"
            assert busy["current"] == 1

            pool_nb = pool.snapshot_nonblocking()
            _assert_snapshot_fields(pool_nb)
            assert pool_nb["autoscaler_status_stale"] is True
            assert pool_nb["desired"] == 1
            assert pool_nb["current"] == pool_nb["n_current"] == 1
        finally:
            release.set()
            holder.join(timeout=2.0)

        after = pool.snapshot_nonblocking()
        _assert_snapshot_fields(after)
        assert after["autoscaler_status_stale"] is False
        assert after["desired"] == 7
    finally:
        pool.shutdown()


def test_gap2_lock_unavailable_incomplete_cache_is_completed_without_autoscaler_call():
    """pool 锁不可得且缓存缺字段时补齐完整诚实块，零 autoscaler 调用。"""
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=3,
                     target_shards=1, target_sessions_per_shard=4).normalize()
    pool = Pool(cfg, manage_processes=False)
    fake = _ExplodingAutoscaler()
    pool.autoscaler = fake
    pool._snapshot_cache = {"mode": "adaptive", "n_current": 1, "n_target": 1, "shards": []}
    held = threading.Event()
    release = threading.Event()

    def hold_pool_lock() -> None:
        with pool._lock:
            held.set()
            release.wait(timeout=2.0)

    holder = threading.Thread(target=hold_pool_lock, daemon=True)
    try:
        holder.start()
        assert held.wait(timeout=2.0)
        t0 = time.perf_counter()
        snap = pool.snapshot_nonblocking()
        elapsed = time.perf_counter() - t0
        assert elapsed < 0.3, f"缓存补齐路径阻塞 {elapsed:.2f}s"
        _assert_snapshot_fields(snap)
        assert snap.get("snapshot_stale") is True
        assert snap["desired"] == 1 and snap["current"] == 1
        assert snap["cooldown_remaining_ms"] == 0
        assert snap["last_action"]["reason"] == "pool_lock_busy"
        assert snap["autoscaler_status_stale"] is True
        assert fake.calls == [], f"缓存补齐路径不得触碰 autoscaler: {fake.calls}"
    finally:
        release.set()
        holder.join(timeout=2.0)
        pool.shutdown()


def test_gap_stale_missing_or_nonbool_marks_true_explicit_false_fresh():
    """GAP-stale fail-closed：仅显式 stale is False 且字段完整才标新鲜。"""
    pool, _scaler = _make_pool_scaler(apply=False)
    complete = {
        "desired": 2,
        "current": 2,
        "last_action": {
            "action": "none", "reason": "init", "ts_ms": 0,
            "from_n": 1, "to_n": 2, "migration_count": 0,
        },
        "cooldown_remaining_ms": 0,
    }
    try:
        for stale_value in ("missing", None, "false", 0, 1, True):
            payload = dict(complete)
            if stale_value != "missing":
                payload["stale"] = stale_value
            pool.autoscaler = _PartialStatusAutoscaler(payload, payload)
            for snap in (pool.snapshot(), pool.snapshot_nonblocking()):
                _assert_snapshot_fields(snap)
                assert snap["autoscaler_status_stale"] is True, stale_value

        fresh_payload = dict(complete, stale=False)
        pool.autoscaler = _PartialStatusAutoscaler(fresh_payload, fresh_payload)
        for snap in (pool.snapshot(), pool.snapshot_nonblocking()):
            _assert_snapshot_fields(snap)
            assert snap["autoscaler_status_stale"] is False
            assert snap["desired"] == 2
            assert snap["current"] == 2

        partial_fresh = {
            "desired": 2, "current": 2,
            "last_action": {"action": "none"},
            "cooldown_remaining_ms": 0,
            "stale": False,
        }
        pool.autoscaler = _PartialStatusAutoscaler(partial_fresh, partial_fresh)
        for snap in (pool.snapshot(), pool.snapshot_nonblocking()):
            _assert_snapshot_fields(snap)
            assert snap["autoscaler_status_stale"] is True
            for key in ("action", "reason", "ts_ms", "from_n", "to_n", "migration_count"):
                assert key in snap["last_action"], (
                    f"last_action 缺子键 {key}: {snap['last_action']}")
    finally:
        pool.shutdown()


def test_gap_stale_pool_lock_busy_full_cache_marked_stale_no_autoscaler_call():
    """池锁忙返回完整缓存快照时，来自缓存的 autoscaler 字段不得标新鲜。"""
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=3,
                     target_shards=1, target_sessions_per_shard=4).normalize()
    pool = Pool(cfg, manage_processes=False)
    fake = _ExplodingAutoscaler()
    pool.autoscaler = fake
    pool._snapshot_cache = {
        "mode": "adaptive", "n_current": 1, "n_target": 1,
        "desired": 1, "current": 1,
        "last_action": {
            "action": "none", "reason": "init", "ts_ms": 0,
            "from_n": 1, "to_n": 1, "migration_count": 0,
        },
        "cooldown_remaining_ms": 0,
        "autoscaler_status_stale": False,
        "shards": [],
    }
    held = threading.Event()
    release = threading.Event()

    def hold_pool_lock() -> None:
        with pool._lock:
            held.set()
            release.wait(timeout=2.0)

    holder = threading.Thread(target=hold_pool_lock, daemon=True)
    try:
        holder.start()
        assert held.wait(timeout=2.0)
        cached = pool.snapshot_nonblocking()
        _assert_snapshot_fields(cached)
        assert cached["snapshot_stale"] is True
        assert cached["autoscaler_status_stale"] is True
        assert cached["desired"] == 1 and cached["current"] == 1
        assert fake.calls == [], f"缓存回退路径不得触碰 autoscaler: {fake.calls}"
    finally:
        release.set()
        holder.join(timeout=2.0)
        pool.shutdown()
