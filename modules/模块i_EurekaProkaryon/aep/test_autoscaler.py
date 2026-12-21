"""F701 AEP 自适应扩缩器测试（决策 / 滞后 / 冷却 / 安全缩容 / 真进程冒烟）。

时间墙：conftest.py（单例 ≤30s、整轮 ≤120s，代码级 Timer + os._exit）。
"""

from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SESSION_DIR = os.path.join(os.path.dirname(_HERE), "session")
for _path in (_HERE, _SESSION_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from autoscaler import Autoscaler, AutoscaleConfig, shrink_to  # noqa: E402
from e2e_harness import (http as h_http, pid_alive, start_exec, start_gateway,  # noqa: E402
                         stop_exec, temp_db, wait as h_wait)
from errors import ExecutionError  # noqa: E402
from ids import new_session_id  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


def _logical_pool(**kwargs) -> Pool:
    cfg = PoolConfig(**kwargs).normalize()
    return Pool(cfg, manage_processes=False)


def _cfg(**kwargs) -> AutoscaleConfig:
    base = dict(mode="adaptive", min_shards=1, max_shards=5,
                target_sessions_per_shard=2, high_watermark=0.75,
                low_watermark=0.25, cooldown_ms=0)
    base.update(kwargs)
    return AutoscaleConfig(**base).validate()


def _create(stack: dict, sid: str) -> dict:
    status, frame = h_http(stack["host"], stack["http_port"], "POST", "/session",
                           {"session_id": sid, "agent": "eureka",
                            "model": {"provider": "p", "model_id": "m"}})
    assert status == 201, frame
    return frame


# ---------------------------------------------------------------- core decision
def test_scale_up_by_active_sessions_and_real_shards():
    pool = _logical_pool(mode="adaptive", min_shards=1, max_shards=5,
                         target_shards=1, target_sessions_per_shard=2)
    scaler = Autoscaler(pool, _cfg(max_shards=5, target_sessions_per_shard=2),
                        avail_probe=lambda: 20000)
    assert len(pool.alive_shards()) == 1

    decision = scaler.run_once(active_sessions=5, avail_mb=20000)
    assert decision.action == "scale_up" and decision.applied
    assert decision.reason == "high_watermark"
    assert len(pool.alive_shards()) == 3, "扩容必须产生真实 shard（不得假 shard）"
    assert pool.snapshot()["n_current"] == 3
    assert scaler.status()["last_action"]["from_n"] == 1

    event = pool.scale_events()[-1]
    assert event["event"] == "app_scale_event"
    assert (event["from_n"], event["to_n"]) == (1, 3)
    assert event["reason"].startswith("autoscale:")


def test_scale_up_clamped_to_max_and_down_to_min():
    pool = _logical_pool(mode="adaptive", min_shards=1, max_shards=4,
                         target_shards=1, target_sessions_per_shard=1)
    scaler = Autoscaler(pool, _cfg(min_shards=1, max_shards=4,
                                   target_sessions_per_shard=1),
                        avail_probe=lambda: 20000)
    up = scaler.run_once(active_sessions=999, avail_mb=20000)
    assert up.desired == 4 and len(pool.alive_shards()) == 4

    down = scaler.run_once(active_sessions=0, avail_mb=20000)
    assert down.action == "scale_down" and down.applied
    assert len(pool.alive_shards()) == 1
    assert scaler.status()["current"] == 1


def test_hysteresis_holds_between_watermarks():
    pool = _logical_pool(mode="adaptive", min_shards=1, max_shards=4,
                         target_shards=2, target_sessions_per_shard=4)
    scaler = Autoscaler(pool, _cfg(max_shards=4, target_sessions_per_shard=4,
                                   high_watermark=0.75, low_watermark=0.25),
                        avail_probe=lambda: 20000)
    assert len(pool.alive_shards()) == 2

    up = scaler.run_once(active_sessions=7, avail_mb=20000)
    assert up.action == "scale_up" and up.reason == "high_watermark"
    assert len(pool.alive_shards()) == 3

    hold = scaler.run_once(active_sessions=5, avail_mb=20000)
    assert hold.action == "hold" and hold.reason == "above_low_watermark"
    assert len(pool.alive_shards()) == 3, "水位之间不得抖动"

    down = scaler.run_once(active_sessions=1, avail_mb=20000)
    assert down.action == "scale_down" and down.reason == "low_watermark"
    assert len(pool.alive_shards()) == 1


def test_cooldown_blocks_and_reports_remaining():
    now = [100_000]
    pool = _logical_pool(mode="adaptive", min_shards=1, max_shards=3,
                         target_shards=1, target_sessions_per_shard=1)
    scaler = Autoscaler(pool, _cfg(max_shards=3, target_sessions_per_shard=1,
                                   cooldown_ms=5000),
                        clock=lambda: now[0], avail_probe=lambda: 20000)

    scaler.run_once(active_sessions=10, avail_mb=20000, now_ms=now[0])
    assert len(pool.alive_shards()) == 3

    now[0] += 100
    blocked = scaler.run_once(active_sessions=0, avail_mb=20000, now_ms=now[0])
    assert blocked.action == "hold" and blocked.cooldown_hit is True
    assert blocked.cooldown_remaining_ms == 4900
    assert len(pool.alive_shards()) == 3, "冷却窗内不得动作"

    now[0] += 5000
    allowed = scaler.run_once(active_sessions=0, avail_mb=20000, now_ms=now[0])
    assert allowed.action == "scale_down" and allowed.applied
    assert len(pool.alive_shards()) == 1


def test_manual_and_fixed_do_not_intervene():
    manual = _logical_pool(mode="manual", min_shards=1, max_shards=3, target_shards=2)
    scaler = Autoscaler(manual, _cfg(mode="manual", max_shards=3),
                        avail_probe=lambda: 20000)
    before = manual.alive_shards()
    decision = scaler.run_once(active_sessions=999, avail_mb=20000)
    assert decision.action == "hold" and decision.reason == "manual"
    assert manual.alive_shards() == before

    fixed = _logical_pool(mode="fixed", min_shards=2, max_shards=2)
    fixed_scaler = Autoscaler(fixed, _cfg(mode="fixed"), avail_probe=lambda: 20000)
    before_fixed = fixed.alive_shards()
    decision = fixed_scaler.run_once(active_sessions=999, avail_mb=20000)
    assert decision.action == "hold" and decision.reason == "fixed"
    assert fixed.alive_shards() == before_fixed


def test_resource_guard_shrinks_to_min():
    pool = _logical_pool(mode="adaptive", min_shards=1, max_shards=4,
                         target_shards=2, target_sessions_per_shard=4)
    scaler = Autoscaler(pool, _cfg(max_shards=4, target_sessions_per_shard=4),
                        avail_probe=lambda: 100)
    assert len(pool.alive_shards()) == 2
    decision = scaler.run_once(active_sessions=0, avail_mb=100)
    assert decision.action == "scale_down" and decision.applied
    assert decision.reason == "resource_guard:avail"
    assert len(pool.alive_shards()) == 1


# -------------------------------------------------------------- safe shrinking
def test_shrink_drains_and_migrates_sessions():
    pool = _logical_pool(mode="adaptive", min_shards=1, max_shards=4,
                         target_shards=3, target_sessions_per_shard=4)
    assert pool.alive_shards() == ["shard-1", "shard-2", "shard-3"]
    pool.bind_session("s1", "shard-3", "idle")
    pool.bind_session("s2", "shard-2", "idle")
    moves: list[tuple[str, str]] = []

    def migrator(session_id: str, target: str) -> None:
        moves.append((session_id, target))
        pool.migrate_session(session_id, target)

    scaler = Autoscaler(pool, _cfg(max_shards=4, target_sessions_per_shard=4,
                                   low_watermark=0.5),
                        migrator=migrator, avail_probe=lambda: 20000)
    decision = scaler.run_once(active_sessions=2, avail_mb=20000)
    assert decision.action == "scale_down" and decision.applied, decision
    assert sorted(pool.alive_shards()) == ["shard-1"]
    assert pool.all_sessions() == {"s1", "s2"}, "缩容不得丢 session"
    assert all(pool.shard_of(sid) == "shard-1" for sid in ("s1", "s2"))
    assert len(moves) == 2
    assert decision.result["migration_count"] == 2
    assert pool.scale_events()[-1]["migration_count"] == 2


def test_shrink_blocked_without_migrator_keeps_sessions():
    pool = _logical_pool(mode="adaptive", min_shards=1, max_shards=4,
                         target_shards=3, target_sessions_per_shard=4)
    pool.bind_session("s1", "shard-3", "idle")
    scaler = Autoscaler(pool, _cfg(max_shards=4, target_sessions_per_shard=4,
                                   low_watermark=0.5),
                        avail_probe=lambda: 20000)
    decision = scaler.run_once(active_sessions=1, avail_mb=20000)
    assert decision.action == "hold"
    assert decision.result["reason"] == "shrink_blocked:no_migrator"
    assert sorted(pool.alive_shards()) == ["shard-1", "shard-2", "shard-3"]
    assert "s1" in pool.all_sessions()


def test_shrink_to_clamps_at_min_bound():
    pool = _logical_pool(mode="adaptive", min_shards=2, max_shards=3, target_shards=3)
    result = shrink_to(pool, 1, migrator=None)
    assert result["n_current"] == 2
    assert len(pool.alive_shards()) == 2, "不得缩到 min 以下"


# --------------------------------------------------- busy-defer (A: 不打断在飞 turn)
def test_shrink_defers_when_busy_session_on_victim():
    """红先证：victim 分片有在飞 turn 时，缩容必须 defer（不调 migrator/不 interrupt）。

    旧码（无 busy-defer）：busy 被当普通 session 交给 migrator 迁移（router.drain 会
    立即 /interrupt → user_interrupt），本用例 assert migrator 未被调用 → 旧码 RED。
    """
    pool = _logical_pool(mode="adaptive", min_shards=1, max_shards=4,
                         target_shards=3, target_sessions_per_shard=4)
    assert pool.alive_shards() == ["shard-1", "shard-2", "shard-3"]
    pool.bind_session("busy1", "shard-3", "busy")  # 在飞 turn 落在 victim(shard-3)
    moves: list[tuple[str, str]] = []

    def migrator(session_id: str, target: str) -> None:
        moves.append((session_id, target))
        pool.migrate_session(session_id, target)

    scaler = Autoscaler(pool, _cfg(max_shards=4, target_sessions_per_shard=4,
                                   low_watermark=0.5),
                        migrator=migrator, avail_probe=lambda: 20000)
    decision = scaler.run_once(active_sessions=1, avail_mb=20000)

    assert decision.action == "hold", decision
    assert decision.result["reason"] == "shrink_deferred:busy_session", decision.result
    assert moves == [], "busy-defer：migrator 不得被调用（不得 drain/interrupt 在飞 turn）"
    assert sorted(pool.alive_shards()) == ["shard-1", "shard-2", "shard-3"], \
        "busy 期间不得缩容"
    assert pool.shard_of("busy1") == "shard-3", "busy session 必须留在原分片"
    assert decision.result["busy_sessions"] == ["busy1"]
    assert scaler.status()["defer_total"] == 1


def test_shrink_proceeds_when_busy_session_on_kept_shard():
    """busy 落在被保留分片时，缩容仍可移除空 victim（不误 defer）。"""
    pool = _logical_pool(mode="adaptive", min_shards=1, max_shards=4,
                         target_shards=3, target_sessions_per_shard=4)
    pool.bind_session("busy1", "shard-1", "busy")  # busy 在 kept(shard-1)
    moves: list[tuple[str, str]] = []

    def migrator(session_id: str, target: str) -> None:
        moves.append((session_id, target))
        pool.migrate_session(session_id, target)

    scaler = Autoscaler(pool, _cfg(max_shards=4, target_sessions_per_shard=4,
                                   low_watermark=0.5),
                        migrator=migrator, avail_probe=lambda: 20000)
    decision = scaler.run_once(active_sessions=1, avail_mb=20000)

    assert decision.action == "scale_down" and decision.applied, decision
    assert sorted(pool.alive_shards()) == ["shard-1"]
    assert pool.shard_of("busy1") == "shard-1", "kept 分片上的 busy session 不动"
    assert moves == [], "空 victim 无需迁移"
    assert scaler.status()["defer_total"] == 0


def test_shrink_resumes_after_busy_clears():
    """busy 时 defer；turn 结束后（idle）下一 tick 缩容正常。"""
    pool = _logical_pool(mode="adaptive", min_shards=1, max_shards=4,
                         target_shards=3, target_sessions_per_shard=4)
    pool.bind_session("s1", "shard-3", "busy")
    moves: list[tuple[str, str]] = []

    def migrator(session_id: str, target: str) -> None:
        moves.append((session_id, target))
        pool.migrate_session(session_id, target)

    scaler = Autoscaler(pool, _cfg(max_shards=4, target_sessions_per_shard=4,
                                   low_watermark=0.5),
                        migrator=migrator, avail_probe=lambda: 20000)

    deferred = scaler.run_once(active_sessions=1, avail_mb=20000)
    assert deferred.action == "hold"
    assert deferred.result["reason"] == "shrink_deferred:busy_session"
    assert sorted(pool.alive_shards()) == ["shard-1", "shard-2", "shard-3"]

    pool.mark_state("s1", "idle")  # turn 结束
    resumed = scaler.run_once(active_sessions=1, avail_mb=20000)
    assert resumed.action == "scale_down" and resumed.applied, resumed
    assert sorted(pool.alive_shards()) == ["shard-1"]
    assert pool.shard_of("s1") == "shard-1"
    assert moves == [("s1", "shard-1")]
    assert scaler.status()["defer_total"] == 1


def test_config_validation_rejects_bad_watermarks():
    with pytest.raises(ExecutionError) as excinfo:
        _cfg(high_watermark=0.2, low_watermark=0.4)
    assert excinfo.value.code == "EUREKA_BAD_CONFIG"
    with pytest.raises(ExecutionError):
        _cfg(min_shards=3, max_shards=2)
    with pytest.raises(ExecutionError):
        _cfg(target_sessions_per_shard=0)


# ------------------------------------------------------- real process smoke
@pytest.fixture
def stack_factory():
    created: list[tuple[object, dict, str]] = []

    def _make(shards: int = 1, **kwargs) -> dict:
        db_path = temp_db("f701_autoscaler")
        gateway, token = start_gateway(db_path)
        stack = start_exec(gateway_url=gateway.write_url, token=token,
                           shards=shards, **kwargs)
        created.append((gateway, stack, db_path))
        return {"gateway": gateway, "token": token, "db_path": db_path, **stack}

    try:
        yield _make
    finally:
        for gateway, stack, db_path in reversed(created):
            stop_exec(stack)
            try:
                gateway.stop()
            except Exception:  # noqa: BLE001
                pass
            for suffix in ("", "-wal", "-shm"):
                try:
                    os.remove(db_path + suffix)
                except OSError:
                    pass


def test_real_process_scale_up_then_shrink_with_migration(stack_factory):
    stack = stack_factory(shards=1, mode="adaptive", min_shards=1, max_shards=3,
                          target_shards=1, target_sessions_per_shard=1,
                          scale_cooldown_ms=0)
    pool, router, port = stack["pool"], stack["router"], stack["port"]
    scaler = Autoscaler(
        pool, _cfg(min_shards=1, max_shards=3, target_sessions_per_shard=1,
                   high_watermark=0.75, low_watermark=0.5, cooldown_ms=0),
        migrator=router.drain, avail_probe=lambda: 20000,
        rss_probe=lambda _pid: 10 * 1024 * 1024)
    pool.autoscaler = scaler

    sid = new_session_id()
    _create(stack, sid)
    token_before = port.get_lease(sid).fencing_token
    assert len(pool.alive_shards()) == 1

    up = scaler.run_once(active_sessions=3, avail_mb=20000)
    assert up.action == "scale_up" and up.applied, up
    assert len(pool.alive_shards()) == 3
    for shard_id in pool.alive_shards():
        pid = pool.shard_pid(shard_id)
        assert pid and pid != os.getpid() and pid_alive(pid)
    assert port.get_lease(sid).fencing_token == token_before, \
        "扩容不得破坏 lease/fencing"

    alive = pool.alive_shards()
    from_shard = pool.shard_of(sid)
    to_shard = next(sid_ for sid_ in alive if sid_ != from_shard)
    router.drain(sid, target_shard_id=to_shard)
    token_after_move = port.get_lease(sid).fencing_token
    assert token_after_move > token_before

    down = scaler.run_once(active_sessions=1, avail_mb=20000)
    assert down.action == "scale_down" and down.applied, down
    assert down.result["migration_count"] >= 1
    assert pool.alive_shards() == ["shard-1"], pool.alive_shards()
    assert pool.shard_of(sid) == "shard-1"
    assert port.get_lease(sid).fencing_token >= token_after_move
    active_leases = [lease for lease in port.list_leases()
                     if lease.session_id == sid and lease.state == "active"]
    assert len(active_leases) == 1, "一 session 一 active executor"

    status, health = h_http(stack["host"], stack["http_port"], "GET", "/healthz")
    assert status == 200
    block = health["pool"]
    for key in ("desired", "current", "last_action", "cooldown_remaining_ms"):
        assert key in block, f"/healthz.pool 缺 {key}"
    assert block["current"] == 1
    seqs = [int(row["seq"]) for row in port.fetch_events(session_id=sid,
                                                         after_seq=-1, limit=100)]
    assert all(b == a + 1 for a, b in zip(seqs, seqs[1:])), "缩容迁移后 seq 空洞"



# ------------------------------------------- busy-defer fail-closed（04:04 缩容误判）
class _FlakyPool(Pool):
    """受控注入 sessions_on / session_state 读取失败（模拟元数据读不可用）。"""

    def __init__(self, *args, sessions_on_raise_at=(), state_raise=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._so_raise_at = set(int(x) for x in sessions_on_raise_at)
        self._so_calls = 0
        self._state_raise = {k: int(v) for k, v in (state_raise or {}).items()}

    def sessions_on(self, shard_id):
        self._so_calls += 1
        if self._so_calls in self._so_raise_at:
            raise RuntimeError("injected sessions_on failure")
        return super().sessions_on(shard_id)

    def session_state(self, session_id):
        left = self._state_raise.get(session_id, 0)
        if left > 0:
            self._state_raise[session_id] = left - 1
            raise RuntimeError("injected session_state failure")
        return super().session_state(session_id)


def _flaky_pool(**kwargs):
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=4, target_shards=3,
                     target_sessions_per_shard=4).normalize()
    return _FlakyPool(cfg, manage_processes=False, **kwargs)


def test_shrink_defers_when_sessions_on_unreadable_fail_closed():
    """A：sessions_on 抛异常 → 修前 fail-open 误缩容/stop（RED）；修后 busy_unknown defer。"""
    pool = _flaky_pool(sessions_on_raise_at={1})
    pool.bind_session("s1", "shard-3", "idle")
    moves: list[tuple[str, str]] = []

    def migrator(session_id: str, target: str) -> None:
        moves.append((session_id, target))
        pool.migrate_session(session_id, target)

    result = shrink_to(pool, 1, migrator=migrator, reason="test:shrink")

    assert result["reason"] == "shrink_deferred:busy_unknown", result
    assert result["migration_count"] == 0
    assert moves == [], "读取不可读时不得迁移（会 drain/interrupt 在飞 turn）"
    assert sorted(pool.alive_shards()) == ["shard-1", "shard-2", "shard-3"], \
        "元数据读不可读时必须 defer，不得 stop shard"


def test_shrink_defers_when_session_state_unreadable_fail_closed():
    """B：某 session state_of 抛异常 → 修前漏 busy 误缩容（RED）；修后 defer。"""
    pool = _flaky_pool(state_raise={"busy1": 1})
    pool.bind_session("busy1", "shard-3", "busy")
    moves: list[tuple[str, str]] = []

    def migrator(session_id: str, target: str) -> None:
        moves.append((session_id, target))
        pool.migrate_session(session_id, target)

    result = shrink_to(pool, 1, migrator=migrator, reason="test:shrink")

    assert result["reason"] == "shrink_deferred:busy_unknown", result
    assert moves == [], "状态不可判定时不得把 session 迁移/打断"
    assert pool.shard_of("busy1") == "shard-3", "busy session 必须留在原分片"
    assert sorted(pool.alive_shards()) == ["shard-1", "shard-2", "shard-3"]


def test_shrink_defers_when_sessions_on_fails_in_migration_phase():
    """迁移阶段 sessions_on 抛错 → defer，不得吞成无 session 后 stop。"""
    # 探测阶段（victim shard-2/shard-3 各 1 次）成功，迁移阶段 shard-2 读取（第 3 次）抛错。
    pool = _flaky_pool(sessions_on_raise_at={3})
    moves: list[tuple[str, str]] = []

    def migrator(session_id: str, target: str) -> None:
        moves.append((session_id, target))
        pool.migrate_session(session_id, target)

    result = shrink_to(pool, 1, migrator=migrator, reason="test:shrink")

    assert result["reason"] == "shrink_deferred:busy_unknown", result
    assert sorted(pool.alive_shards()) == ["shard-1", "shard-2", "shard-3"], \
        "迁移阶段读取失败不得 stop"


def test_shrink_still_defers_true_busy_session():
    """C：真 busy session → 仍 defer（既有正语义不变）。"""
    pool = _logical_pool(mode="adaptive", min_shards=1, max_shards=4,
                         target_shards=3, target_sessions_per_shard=4)
    pool.bind_session("busy1", "shard-3", "busy")
    moves: list[tuple[str, str]] = []

    def migrator(session_id: str, target: str) -> None:
        moves.append((session_id, target))
        pool.migrate_session(session_id, target)

    result = shrink_to(pool, 1, migrator=migrator, reason="test:shrink")

    assert result["reason"] == "shrink_deferred:busy_session", result
    assert result["busy_sessions"] == ["busy1"]
    assert moves == []


def test_shrink_proceeds_when_all_idle():
    """D：全 idle → 正常缩容（不误挡）。"""
    pool = _logical_pool(mode="adaptive", min_shards=1, max_shards=4,
                         target_shards=3, target_sessions_per_shard=4)
    pool.bind_session("s1", "shard-3", "idle")
    moves: list[tuple[str, str]] = []

    def migrator(session_id: str, target: str) -> None:
        moves.append((session_id, target))
        pool.migrate_session(session_id, target)

    result = shrink_to(pool, 1, migrator=migrator, reason="test:shrink")

    assert result["suppressed"] is False, result
    assert sorted(pool.alive_shards()) == ["shard-1"], pool.alive_shards()
    assert pool.shard_of("s1") == "shard-1"
    assert moves == [("s1", "shard-1")]
