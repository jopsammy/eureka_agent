"""红队破坏性实验批（2026-12-15）· D 陈旧 busy 自愈 + E autoscaler/pool + 新剧本。

纯进程内夹具（FakeEventPort / 逻辑 Pool / stub pool / tmp_path EventStore）；
不启动 server/dev/桥/shard，不触碰 public/** 或真实 truth 库。GAP 用例保留 RED 断言。
"""

from __future__ import annotations

import os
import sys
import threading
import time
import uuid
from types import SimpleNamespace
from urllib.parse import urlparse

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULES_DIR, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from autoscaler import AutoscaleConfig, Autoscaler, shrink_to  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from event_port import Envelope  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402


def _cfg():
    return SimpleNamespace(instance_id="redteam-de", instance_offset=0, port=0)


def _sid() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


def _seed(port, sid, spec, *, shard_id="shard-1", executor="exec-seed", release=True):
    lease = port.acquire(session_id=sid, executor_id=executor, shard_id=shard_id,
                         ttl_ms=300000)
    token = int(lease.fencing_token)
    for etype, data in spec:
        port.append(Envelope(aggregate_id=sid, type=etype, data=data, fencing_token=token))
    if release:
        port.release(session_id=sid, executor_id=executor, fencing_token=token)
    return token, executor, shard_id


# ===========================================================================
# D 陈旧 busy 自愈
# ===========================================================================
def _stale_router(port, *, busy_rows):
    router = RouterService(pool=None, port=port, config=_cfg())
    router.status_snapshot = lambda: list(busy_rows)  # type: ignore[assignment]
    router.active_session_ids = lambda deadline_s=3.0: (set(), True)  # type: ignore[assignment]
    return router


def test_r_d01_true_active_live_lease_and_live_busy_skipped():
    port = FakeEventPort()
    sid = _sid()
    _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ], release=False)  # lease active
    router = _stale_router(port, busy_rows=[{"session_id": sid, "state": "busy"}])
    try:
        # 即便 active_session_ids 漏报，活 lease 也必须跳过
        out = router.heal_stale_busy_sessions()
        assert out["healed"] == 0 and out["skipped"] == 1, out
        assert [r for r in port.events_for(sid) if r["type"] == "session.terminal"] == []
        # live busy 集合命中 → skip
        router.active_session_ids = lambda deadline_s=3.0: ({sid}, True)  # type: ignore[assignment]
        out2 = router.heal_stale_busy_sessions()
        assert out2["healed"] == 0 and out2["skipped"] == 1, out2
        assert port.terminal_count(sid) == 0
    finally:
        router.shutdown()
        port.close()


def test_r_d02_toctou_prompt_wake_before_terminal_write_skipped():
    port = FakeEventPort()
    sid = _sid()
    _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])
    router = _stale_router(port, busy_rows=[{"session_id": sid, "state": "busy"}])
    # 注入：heal 扫描后、写终态前，prompt 唤醒会话并取得 active lease
    orig_latest = port.latest_event

    def latest_with_prompt(*, session_id):
        row = orig_latest(session_id=session_id)
        port.acquire(session_id=session_id, executor_id="prompt-wake",
                     shard_id="shard-1", ttl_ms=300000)
        return row

    port.latest_event = latest_with_prompt  # type: ignore[method-assign]
    try:
        out = router.heal_stale_busy_sessions()
        assert out["healed"] == 0, out
        terms = [r for r in port.events_for(sid) if r["type"] == "session.terminal"]
        assert terms == [], f"TOCTOU：会话被唤醒后仍被 heal 写终态: {terms}"
        lease = port.get_lease(sid)
        assert lease is not None and lease.state == "active"
        assert lease.executor_id == "prompt-wake"
    finally:
        router.shutdown()
        port.close()


def test_r_d03_multiple_healer_and_concurrent_heal_idempotent():
    port = FakeEventPort()
    sid = _sid()
    _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "stale"}),
    ])
    router = _stale_router(port, busy_rows=[{"session_id": sid, "state": "busy"}])
    try:
        router.ensure_stale_busy_healer()
        t1 = router._stale_heal_thread
        router.ensure_stale_busy_healer()
        assert router._stale_heal_thread is t1, "ensure_stale_busy_healer 非单线程"
        assert t1 is not None and t1.is_alive()
        barrier = threading.Barrier(5)
        errors: list[BaseException] = []

        def worker():
            try:
                barrier.wait(timeout=5.0)
                router.heal_stale_busy_sessions()
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        threads = [threading.Thread(target=worker, daemon=True) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=5.0)
        assert not errors, errors
        assert port.terminal_count(sid) == 1, port.terminal_count(sid)
        assert router._metrics["stale_busy_healed_total"] == 1
    finally:
        router.shutdown()
        port.close()


def test_r_d04_incomplete_busy_scan_skips_whole_round():
    port = FakeEventPort()
    sid = _sid()
    _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "stale"}),
    ])

    class _BadPool:
        def alive_shards(self):
            raise RuntimeError("shard scan down")

        def dead_shards(self):
            return set()

        def shard_of(self, session_id):
            return None

        def mark_state(self, session_id, state):
            return None

    router = RouterService(pool=_BadPool(), port=port, config=_cfg())
    router.status_snapshot = lambda: [{"session_id": sid, "state": "busy"}]  # type: ignore[assignment]
    try:
        out = router.heal_stale_busy_sessions()
        assert out.get("reason") == "active_scan_incomplete", out
        assert out["healed"] == 0 and out["skipped"] == 1, out
        assert port.terminal_count(sid) == 0
    finally:
        router.shutdown()
        port.close()


def test_r_d05_gap_inconsistent_busy_rows_created_only_gets_terminal():
    """GAP：仅 created（无 run）的会话被 stale busy 行标 busy → heal 写 interrupted 终态；
    已 closed 会话被 skip（正确）。"""
    port = FakeEventPort()
    s_created = _sid()
    _seed(port, s_created, [("session.created", {"session_id": s_created, "agent": "eureka"})])
    s_closed = _sid()
    token, ex, _sh = _seed(port, s_closed, [
        ("session.created", {"session_id": s_closed, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "done"}),
    ], release=False)
    port.request_terminal(session_id=s_closed, fencing_token=token, reason="completed",
                          resumable=None)
    port.release(session_id=s_closed, executor_id=ex, fencing_token=token)
    router = _stale_router(port, busy_rows=[
        {"session_id": s_created, "state": "busy"},
        {"session_id": s_closed, "state": "busy"},
    ])
    try:
        out = router.heal_stale_busy_sessions()
        assert port.terminal_count(s_closed) == 1, "已 closed 会话不得追加终态"
        assert port.terminal_count(s_created) == 0, (
            "仅 created（无 run）会话被写无意义 terminal: "
            f"{[r['data'] for r in port.events_for(s_created) if r['type']=='session.terminal']} "
            f"(summary={out})")
    finally:
        router.shutdown()
        port.close()


def test_r_d06_large_stale_busy_bounded_batch_no_resume_no_new_run():
    port = FakeEventPort()
    rows = [{"session_id": f"ses_stale_{i:04d}", "state": "busy"} for i in range(1000)]
    router = _stale_router(port, busy_rows=rows)
    calls: list[str] = []
    router._heal_one_stale_busy = lambda sid, now_ms: (  # type: ignore[assignment]
        calls.append(sid) or {"session_id": sid, "healed": True})
    adopted: list = []
    router._adopt = lambda *a, **k: adopted.append((a, k)) or {}  # type: ignore[assignment]
    try:
        t0 = time.perf_counter()
        out = router.heal_stale_busy_sessions()
        elapsed = time.perf_counter() - t0
        assert elapsed < 1.0, elapsed
        assert out["scanned"] == 50 and out["healed"] == 50, out
        assert len(calls) == 50
        out2 = router.heal_stale_busy_sessions(max_sessions=10)
        assert out2["scanned"] == 10
        assert adopted == [], "陈旧 busy 收口不得触发 adopt/续跑"
    finally:
        router.shutdown()
        port.close()


# ===========================================================================
# E autoscaler / pool
# ===========================================================================
def _pool_two(**overrides):
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=3,
                     target_shards=2, target_sessions_per_shard=5,
                     scale_cooldown_ms=5000, **overrides).normalize()
    return Pool(cfg, manage_processes=False, shard_ids=["shard-1", "shard-2"])


def test_r_e01_recent_adopt_ttl_expiry_reference_recoverable():
    now = [100_000]
    pool = _pool_two()
    pool._clock = lambda: now[0]
    port = FakeEventPort()
    router = RouterService(pool=pool, port=port, config=_cfg())
    router._readmodel_enabled = False
    sid = _sid()
    meta = SessionMeta(session_id=sid, agent="eureka",
                       model={"provider": "p", "model_id": "m"}, created_at_ms=0,
                       shard_id="shard-2", state="terminal")
    router._meta[sid] = meta
    try:
        pool.mark_adopted("shard-2")
        assert pool.is_recently_adopted("shard-2") is True
        now[0] += 30_001
        assert pool.is_recently_adopted("shard-2") is False
        res = shrink_to(pool, 1, migrator=lambda s, t: None, reason="test:e01")
        assert "shard-2" not in pool.alive_shards(), res
        # W4：缺 handle shard 视为 dead/可恢复（不再永久 409 悬空）
        assert router._shard_dead(meta) is True
        assert pool.health_state("shard-2") == "dead"
    finally:
        router.shutdown()
        pool.shutdown()
        port.close()


def test_r_e02_gap_shrink_evicts_shard_referenced_by_router_meta_only():
    """GAP：shrink_to 只查 pool sessions，不查 router meta 引用；meta 引用 shard-2
    但 pool 无会话记录时 shard-2 被驱逐，meta.shard_id 悬空。"""
    pool = _pool_two()
    port = FakeEventPort()
    router = RouterService(pool=pool, port=port, config=_cfg())
    router._readmodel_enabled = False
    sid = _sid()
    meta = SessionMeta(session_id=sid, agent="eureka",
                       model={"provider": "p", "model_id": "m"}, created_at_ms=0,
                       shard_id="shard-2", state="idle")
    router._meta[sid] = meta
    try:
        res = shrink_to(pool, 1, migrator=lambda s, t: None, reason="test:e02")
        assert "shard-2" in pool.alive_shards(), (
            f"仍被 router meta 引用的 shard-2 被驱逐: res={res}, "
            f"alive={pool.alive_shards()}, meta.shard_id={meta.shard_id}")
    finally:
        router.shutdown()
        pool.shutdown()
        port.close()


def test_r_e03_terminal_sessions_do_not_leak_shrink_or_lose_sessions():
    pool = _pool_two()
    try:
        pool.bind_session("t1", "shard-2", "terminal")
        # 直接 remove_shard 非 force 拒绝（安全）
        assert pool.remove_shard("shard-2") is False
        assert "shard-2" in pool.alive_shards()
        res = shrink_to(pool, 1, migrator=None, reason="test:e03")
        assert res.get("suppressed") is False, res
        assert "shard-2" not in pool.alive_shards()
        assert pool.shard_of("t1") in pool.alive_shards()
        assert pool.all_sessions() == {"t1"}
    finally:
        pool.shutdown()


def test_r_e04_migrator_failure_aborts_shrink_without_losing_sessions():
    pool = _pool_two()
    pool.bind_session("s1", "shard-2", "idle")
    pool.bind_session("s2", "shard-2", "idle")

    def failing(session_id, target):
        raise RuntimeError("drain failed")

    try:
        res = shrink_to(pool, 1, migrator=failing, reason="test:e04")
        assert res.get("suppressed") is True, res
        assert "shrink_blocked:migration_failed" in str(res.get("reason")), res
        assert "shard-2" in pool.alive_shards()
        assert pool.all_sessions() == {"s1", "s2"}
        assert pool.shard_of("s1") == "shard-2" and pool.shard_of("s2") == "shard-2"
    finally:
        pool.shutdown()


def test_r_e04_gap_partial_migration_on_second_session_failure():
    """GAP：第二会话迁移失败时第一会话已迁移且不回滚（部分迁移），虽然不丢会话。"""
    pool = _pool_two()
    pool.bind_session("s1", "shard-2", "idle")
    pool.bind_session("s2", "shard-2", "idle")
    calls: list[str] = []

    def partial(session_id, target):
        calls.append(session_id)
        if session_id == "s2":
            raise RuntimeError("drain failed on s2")
        pool.migrate_session(session_id, target)

    try:
        res = shrink_to(pool, 1, migrator=partial, reason="test:e04b")
        assert res.get("suppressed") is True, res
        assert pool.all_sessions() == {"s1", "s2"}
        assert pool.shard_of("s1") == "shard-2", (
            f"迁移中途失败导致部分迁移未回滚: s1 -> {pool.shard_of('s1')}, res={res}")
    finally:
        pool.shutdown()


def test_r_e05_concurrent_manual_scale_and_autoscaler_shrink_safe():
    pool = _pool_two()
    pool.bind_session("keep", "shard-2", "idle")
    errors: list[BaseException] = []
    now = [100_000]

    def migrator(session_id, target):
        pool.migrate_session(session_id, target)

    scaler = Autoscaler(
        pool,
        AutoscaleConfig(mode="adaptive", min_shards=1, max_shards=3,
                        target_sessions_per_shard=5, high_watermark=0.75,
                        low_watermark=0.25, cooldown_ms=0),
        migrator=migrator, clock=lambda: now[0], avail_probe=lambda: 20000)

    def scaler_thread():
        try:
            for _ in range(5):
                now[0] += 1000
                scaler.run_once(active_sessions=0, avail_mb=20000, now_ms=now[0])
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    def manual_thread():
        try:
            for i in range(5):
                pool.scale(3 if i % 2 == 0 else 1, "manual")
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    try:
        t1 = threading.Thread(target=scaler_thread, daemon=True)
        t2 = threading.Thread(target=manual_thread, daemon=True)
        t1.start()
        t2.start()
        t1.join(timeout=8.0)
        t2.join(timeout=8.0)
        assert not errors, errors
        alive = pool.alive_shards()
        assert 1 <= len(alive) <= 3, alive
        assert "keep" in pool.all_sessions(), "并发缩容丢会话"
        assert pool.shard_of("keep") in alive, (pool.shard_of("keep"), alive)
    finally:
        pool.shutdown()


def test_r_e06_adopt_http_failure_after_terminal_remains_recoverable():
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])

    class _DeadPool:
        def refresh(self):
            return []

        def dead_shards(self):
            return {"shard-1"}

        def alive_shards(self):
            return ["shard-2"]

        def health_state(self, shard_id):
            return "dead" if shard_id == "shard-1" else "healthy"

        def probe_shard(self, shard_id, *, timeout_s=2.0):
            return "dead" if shard_id == "shard-1" else "healthy"

        def shard_port(self, shard_id):
            return 0 if shard_id == "shard-1" else 18082

        def shard_of(self, session_id):
            return None

        def place(self, session_id):
            return "shard-2"

        def bind_session(self, session_id, shard_id, state="idle"):
            return None

        def mark_state(self, session_id, state):
            return None

        def mark_adopted(self, shard_id):
            return None

        def mark_dead(self, shard_id):
            return None

        @property
        def shards(self):
            return [SimpleNamespace(shard_id="shard-1"), SimpleNamespace(shard_id="shard-2")]

        def health_snapshot(self):
            return {"healthy": ["shard-2"], "suspect": [], "dead": ["shard-1"]}

    pool = _DeadPool()
    router = RouterService(pool=pool, port=port, config=_cfg())
    router._readmodel_enabled = False
    meta = SessionMeta(session_id=sid, agent="eureka",
                       model={"provider": "p", "model_id": "m"}, created_at_ms=0,
                       shard_id="shard-1", state="busy", fencing_token=token)
    router._meta[sid] = meta
    adopt_calls: list[tuple] = []

    def adopt_once_then_ok(m, shard_id, *, auto_resume_interrupted=False, mark_adopted=False):
        adopt_calls.append((shard_id, auto_resume_interrupted))
        if len(adopt_calls) == 1:
            raise ExecutionError("EUREKA_SHARD_DOWN", "adopt http down", sid)
        m.shard_id = shard_id
        return {}

    router._adopt = adopt_once_then_ok  # type: ignore[assignment]
    try:
        router._recover(meta)  # 第一次：terminal 写成功，adopt 失败被吞
        assert port.terminal_count(sid) == 1
        assert meta.state == "terminal" and meta.terminal_reason == "interrupted"
        # 可恢复：再次 _recover 重试 adopt，不重复写终态
        router._recover(meta)
        assert len(adopt_calls) == 2
        assert adopt_calls[1][0] == "shard-2"
        assert port.terminal_count(sid) == 1
        assert meta.shard_id == "shard-2"
    finally:
        router.shutdown()
        port.close()


def test_r_e07_gap_resume_session_locks_unbounded_growth():
    """GAP（E07 类比）：adopted 集合已改时间戳不增长，但 _resume_session_locks /
    _resume_attempts 等 per-session 字典无清理/上限（内存 DoS）。"""
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id="exec-e07", pool=pool,
                               lease_ttl_ms=30000)
    cfg = ExecConfig.from_env(env={"EUREKA_TURN_STEPS": "2", "EUREKA_TURN_STEP_MS": "5",
                                   "EUREKA_INSTANCE_ID": "redteam-e07"})
    svc = ExecutionService(port=port, pool=pool, controller=controller,
                           config=cfg, runner=SimpleNamespace(status=lambda: {}),
                           auto_resume=False)
    try:
        for i in range(600):
            svc._resume_session_lock(f"ses_{i:04d}")
        assert len(svc._resume_session_locks) <= 64, (
            f"_resume_session_locks 无界增长: len={len(svc._resume_session_locks)}")
    finally:
        svc.shutdown()
        pool.shutdown()


def test_r_e08_shrink_defer_or_fail_does_not_misreport_last_action():
    pool = _pool_two()
    pool.bind_session("busy1", "shard-2", "busy")
    now = [100_000]
    scaler = Autoscaler(
        pool,
        AutoscaleConfig(mode="adaptive", min_shards=1, max_shards=3,
                        target_sessions_per_shard=5, high_watermark=0.75,
                        low_watermark=0.25, cooldown_ms=5000),
        migrator=lambda s, t: pool.migrate_session(s, t),
        clock=lambda: now[0], avail_probe=lambda: 20000)
    try:
        before = scaler.status()["last_action"]
        out = scaler.run_once(active_sessions=0, avail_mb=20000, now_ms=now[0])
        assert out.action == "hold" and out.applied is False, out
        assert "shrink_deferred" in str((out.result or {}).get("reason")), out.result
        st = scaler.status()
        assert st["last_action"]["action"] == before["action"], st
        assert st["last_action"].get("migration_count", 0) == 0
        assert "shard-2" in pool.alive_shards()
        # 迁移失败场景同样不误报成功
        pool.mark_state("busy1", "idle")
        scaler2 = Autoscaler(
            pool,
            AutoscaleConfig(mode="adaptive", min_shards=1, max_shards=3,
                            target_sessions_per_shard=5, high_watermark=0.75,
                            low_watermark=0.25, cooldown_ms=0),
            migrator=lambda s, t: (_ for _ in ()).throw(RuntimeError("mig fail")),
            clock=lambda: now[0], avail_probe=lambda: 20000)
        out2 = scaler2.run_once(active_sessions=0, avail_mb=20000, now_ms=now[0] + 1000)
        assert out2.action == "hold" and out2.applied is False, out2
        assert scaler2.status()["last_action"]["action"] == "none"
        assert scaler2.status()["last_action"].get("migration_count", 0) == 0
        assert "shard-2" in pool.alive_shards()
    finally:
        pool.shutdown()


# ===========================================================================
# 新增剧本（发散）
# ===========================================================================
def test_new_e_terminal_migration_count_metric_undercount():
    """新增 GAP：terminal 会话在 shrink_to 中走 migrate_session 但不计入 migration_count。"""
    pool = _pool_two()
    pool.bind_session("t1", "shard-2", "terminal")
    try:
        res = shrink_to(pool, 1, migrator=None, reason="test:count")
        assert res.get("suppressed") is False, res
        assert res.get("removed") == 1, res
        assert res.get("migration_count") == 1, (
            f"terminal 会话已迁移但 migration_count={res.get('migration_count')}（指标失真）")
    finally:
        pool.shutdown()


def test_new_event_store_terminal_contract_and_run_reopen(tmp_path):
    from event.gateway import WriteGateway
    from event.store import EventStore, EventStoreError

    store = EventStore(str(tmp_path / "contract.db"))
    gw = WriteGateway(store=store, token="tok")
    sid = _sid()
    try:
        lease = gw.leases.acquire(sid, "exec-a", "shard-1")
        token = int(lease["fencing_token"])

        def route(method, path, body=None):
            return gw._route(method, urlparse(path), body)

        env = {
            "event_id": "evt_" + uuid.uuid4().hex[:24],
            "aggregate_id": sid, "seq": None, "type": "session.created",
            "data": {"session_id": sid}, "durable": True,
            "causation_id": None, "correlation_id": None,
            "fencing_token": token, "schema_version": 1,
        }
        assert route("POST", "/internal/event/append", {"envelope": env})[0] == 200
        # failed 无 error_code → 拒绝
        with pytest.raises(EventStoreError) as e1:
            route("POST", "/internal/event/terminal",
                  {"aggregate_id": sid, "fencing_token": token,
                   "data": {"reason": "failed"}})
        assert e1.value.code == "EUREKA_BAD_REQUEST"
        # completed 带 resumable=true → 拒绝
        with pytest.raises(EventStoreError) as e2:
            route("POST", "/internal/event/terminal",
                  {"aggregate_id": sid, "fencing_token": token,
                   "data": {"reason": "completed", "resumable": True}})
        assert e2.value.code == "EUREKA_BAD_REQUEST"
        # 合法 interrupted(resumable=True)
        st, body = route("POST", "/internal/event/terminal",
                         {"aggregate_id": sid, "fencing_token": token,
                          "data": {"reason": "interrupted", "resumable": True}})
        assert st == 200 and body["seq"] == 1
        # 关闭态：非 opener 追加拒绝；第二终态（不同 interrupt_id）拒绝
        env2 = dict(env, event_id="evt_" + uuid.uuid4().hex[:24],
                    type="part.text.delta", data={"message_id": "m", "text": "x"})
        with pytest.raises(EventStoreError) as e3:
            route("POST", "/internal/event/append", {"envelope": env2})
        assert e3.value.code == "EUREKA_SESSION_TERMINAL"
        with pytest.raises(EventStoreError) as e4:
            route("POST", "/internal/event/terminal",
                  {"aggregate_id": sid, "fencing_token": token,
                   "data": {"reason": "interrupted", "resumable": True,
                            "interrupt_id": "other"}})
        assert e4.value.code == "EUREKA_SESSION_TERMINAL"
        # 新 run opener 允许，随后新终态允许（run 级）
        env3 = dict(env, event_id="evt_" + uuid.uuid4().hex[:24],
                    type="message.user", data={"message_id": "m2", "text": "next"})
        assert route("POST", "/internal/event/append", {"envelope": env3})[0] == 200
        st2, body2 = route("POST", "/internal/event/terminal",
                           {"aggregate_id": sid, "fencing_token": token,
                            "data": {"reason": "completed"}})
        assert st2 == 200 and body2["seq"] == 3
    finally:
        store.close()
