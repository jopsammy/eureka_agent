"""W3/W4：shard 三态健康去抖 + adopt 保护 + 缩容会话不变量。

用纯逻辑 Pool（manage_processes=False）+ 受控 `_probe_healthz` + 注入时钟，
不启动真实 shard / 不触网络 / 不碰 dev。
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_SESSION_DIR = os.path.join(os.path.dirname(_HERE), "session")
for _path in (_HERE, _SESSION_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from autoscaler import shrink_to  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


class _ProbePool(Pool):
    """受控 /healthz 替身：记录探活超时预算，结果由 healthy 控制。"""

    def __init__(self, *args, healthy=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.healthy = healthy
        self.probe_timeouts: list[float] = []
        self.healthz_calls = 0

    def _probe_healthz(self, port, timeout_s=1.0):  # noqa: ANN001
        self.healthz_calls += 1
        self.probe_timeouts.append(float(timeout_s))
        if callable(self.healthy):
            return bool(self.healthy(port))
        return bool(self.healthy)


def _probe_pool(shards: int = 1, *, healthy=True, mono=None, now=None) -> _ProbePool:
    cfg = PoolConfig(mode="fixed", min_shards=shards, max_shards=shards).normalize()
    ids = [f"shard-{i}" for i in range(1, shards + 1)]
    pool = _ProbePool(
        cfg, manage_processes=False, shard_ids=ids, healthy=healthy,
        mono_clock=(lambda: mono[0]) if mono is not None else None,
        clock=(lambda: now[0]) if now is not None else None,
    )
    for index, shard_id in enumerate(ids, 1):
        pool._shards[shard_id].port = 20000 + index
    return pool


def _manual_pool(target_shards: int, *, now=None) -> Pool:
    cfg = PoolConfig(mode="manual", min_shards=1, max_shards=max(4, target_shards),
                     target_shards=target_shards, scale_cooldown_ms=0).normalize()
    return Pool(cfg, manage_processes=False,
                clock=(lambda: now[0]) if now is not None else None)


def _migrator(pool: Pool, moves: list[tuple[str, str]]):
    def _move(session_id: str, target: str) -> None:
        moves.append((session_id, target))
        pool.migrate_session(session_id, target)
    return _move


# --------------------------------------------------------- W3 三态 + 去抖
def test_probe_failures_need_three_and_span_six_seconds_before_dead():
    mono = [100.0]
    pool = _probe_pool(1, healthy=False, mono=mono)
    sid = "shard-1"
    assert pool.health_state(sid) == "healthy"

    assert pool.probe_shard(sid) == "suspect"
    assert pool._shards[sid].dead is False
    assert pool.mark_dead_total == 0
    assert pool.health_state(sid) == "suspect"

    mono[0] += 1.0
    assert pool.probe_shard(sid) == "suspect"
    assert pool._shards[sid].dead is False
    assert pool.mark_dead_total == 0

    # 第 3 次失败但距首败仅 5.9s：仍不得 dead（span 不足）。
    mono[0] = 105.9
    assert pool.probe_shard(sid) == "suspect"
    assert pool._shards[sid].dead is False
    assert pool.mark_dead_total == 0
    assert pool.health_state(sid) == "suspect"

    # 跨 >=6.0s 的第 4 次连续失败：才 debounced dead（并计入 mark_dead_total）。
    mono[0] = 106.1
    assert pool.probe_shard(sid) == "dead"
    handle = pool._shards[sid]
    assert handle.dead is True
    assert handle.suspect is False
    assert pool.health_state(sid) == "dead"
    assert pool.mark_dead_total == 1


def test_three_failures_within_span_stay_suspect():
    mono = [0.0]
    pool = _probe_pool(1, healthy=False, mono=mono)
    for t in (0.0, 1.0, 2.0):
        mono[0] = t
        assert pool.probe_shard("shard-1") == "suspect"
    assert pool._shards["shard-1"].dead is False
    assert pool.mark_dead_total == 0


def test_probe_success_recovers_healthy_and_clears_dead():
    mono = [0.0]
    pool = _probe_pool(1, healthy=False, mono=mono)
    sid = "shard-1"
    for t in (0.0, 3.0, 6.0):
        mono[0] = t
        pool.probe_shard(sid, timeout_s=0.01)
    assert pool.health_state(sid) == "dead"
    marks_after_debounce = pool.mark_dead_total

    pool.healthy = True
    assert pool.probe_shard(sid, timeout_s=0.01) == "healthy"
    handle = pool._shards[sid]
    assert handle.dead is False and handle.suspect is False
    assert handle.probe_fail_count == 0 and handle.probe_first_fail_mono is None
    assert pool.health_state(sid) == "healthy"
    assert pool.mark_dead_total == marks_after_debounce
    assert min(pool.probe_timeouts) >= 2.0, "探活 timeout 预算必须 clamp 到 >=2.0s"

    # 去粘性：显式 mark_dead 后探活成功仍可复活并清 dead。
    pool.mark_dead(sid)
    assert pool.health_state(sid) == "dead"
    assert pool.shard_serviceable(sid, timeout_s=0.01) is True
    assert pool._shards[sid].dead is False
    assert pool.probe_timeouts[-1] >= 2.0

    pool.mark_dead(sid)
    assert pool.reprobe(sid, timeout_s=0.01) is True
    assert pool._shards[sid].dead is False


def test_suspect_health_snapshot_and_snapshot_health_key():
    state = {"ok": True}
    pool = _probe_pool(3, healthy=lambda _port: state["ok"])
    assert pool.probe_shard("shard-1") == "healthy"
    state["ok"] = False
    assert pool.probe_shard("shard-2") == "suspect"
    pool.mark_dead("shard-3")

    assert pool.health_snapshot() == {
        "healthy": ["shard-1"],
        "suspect": ["shard-2"],
        "dead": ["shard-3"],
    }
    snap = pool.snapshot()
    by_id = {item["shard_id"]: item for item in snap["shards"]}
    for key in ("shard_id", "pid", "port", "sessions_active", "rss_bytes",
                "sessions_total", "draining", "dead", "started_at_ms"):
        assert key in by_id["shard-1"], f"snapshot 既有键缺失: {key}"
    assert by_id["shard-1"]["health"] == "healthy"
    assert by_id["shard-2"]["health"] == "suspect"
    assert by_id["shard-3"]["health"] == "dead"


def test_managed_process_exit_reports_dead_and_clears_suspect():
    class _FakeProc:
        def __init__(self, rc=None):
            self.rc = rc
            self.stdout = None
            self.stderr = None

        def poll(self):
            return self.rc

    pool = _probe_pool(1, healthy=True)
    sid = "shard-1"
    pool.manage_processes = True
    handle = pool._shards[sid]
    handle.proc = _FakeProc(None)
    assert pool.health_state(sid) == "healthy"
    assert pool.probe_shard(sid) == "healthy"

    handle.proc = _FakeProc(1)
    handle.dead = False
    handle.suspect = True
    assert pool.health_state(sid) == "dead"
    before = pool.mark_dead_total
    assert pool.probe_shard(sid) == "dead"
    assert handle.dead is True and handle.suspect is False
    assert pool.mark_dead_total == before + 1

    handle.proc = None
    handle.dead = False
    assert pool.health_state(sid) == "dead"


# --------------------------------------------------- W4 Pool 不变量
def test_remove_shard_refuses_any_session_and_force_overrides():
    pool = _manual_pool(2)
    pool.bind_session("s-term", "shard-2", "terminal")
    assert pool.remove_shard("shard-2") is False, "有 terminal 会话也不得非 force 移除"
    assert "s-term" in pool.all_sessions()
    assert "shard-2" in [h.shard_id for h in pool.shards]
    assert pool.remove_shard("shard-2", force=True) is True
    assert "shard-2" not in [h.shard_id for h in pool.shards]


def test_scale_does_not_remove_shard_with_terminal_session():
    pool = _manual_pool(3)
    pool.bind_session("s-term", "shard-1", "terminal")
    result = pool.scale(2, "shrink")
    assert result["n_current"] == 2
    assert pool.alive_shards() == ["shard-1", "shard-3"]
    assert "s-term" in pool.all_sessions(), "terminal 会话不得随分片被直接移除"


def test_is_recently_adopted_window(monkeypatch):
    now = [5000]
    pool = _manual_pool(2, now=now)
    assert pool.is_recently_adopted("shard-1") is False
    assert pool.is_recently_adopted("missing") is False

    pool.mark_adopted("shard-1")
    assert pool.is_recently_adopted("shard-1") is True
    assert pool.is_recently_adopted("shard-1", window_ms=100) is True

    now[0] += 101
    assert pool.is_recently_adopted("shard-1", window_ms=100) is False
    assert pool.is_recently_adopted("shard-1") is True

    monkeypatch.setenv("EUREKA_POOL_ADOPT_PROTECT_MS", "50")
    assert pool.is_recently_adopted("shard-1") is False

    now[0] += 30000
    monkeypatch.delenv("EUREKA_POOL_ADOPT_PROTECT_MS", raising=False)
    assert pool.is_recently_adopted("shard-1") is False


# ------------------------------------------------- W4 Autoscaler shrink_to
def test_shrink_protects_recently_adopted_by_swapping_keep():
    pool = _manual_pool(3)
    pool.bind_session("s1", "shard-3", "idle")
    pool.mark_adopted("shard-3")
    moves: list[tuple[str, str]] = []
    result = shrink_to(pool, 1, migrator=_migrator(pool, moves), reason="test:shrink")

    assert result["suppressed"] is False, result
    assert pool.alive_shards() == ["shard-3"], pool.alive_shards()
    assert moves == [], "protected shard 成为 keep，无需迁移其会话"
    assert pool.shard_of("s1") == "shard-3"
    assert sorted(pool.all_sessions()) == ["s1"]


def test_shrink_defers_when_recently_adopted_cannot_swap():
    pool = _manual_pool(2)
    pool.mark_adopted("shard-1")
    pool.mark_adopted("shard-2")
    moves: list[tuple[str, str]] = []
    result = shrink_to(pool, 1, migrator=_migrator(pool, moves), reason="test:shrink")

    assert result["suppressed"] is True, result
    assert result["reason"] == "shrink_deferred:recent_adopt", result
    assert moves == []
    assert pool.alive_shards() == ["shard-1", "shard-2"]
    assert pool.snapshot()["n_current"] == 2


def test_shrink_migrates_sessions_before_removing_victim():
    pool = _manual_pool(3)
    pool.bind_session("idle1", "shard-2", "idle")
    pool.bind_session("term1", "shard-3", "terminal")
    moves: list[tuple[str, str]] = []
    result = shrink_to(pool, 1, migrator=_migrator(pool, moves), reason="test:shrink")

    assert result["suppressed"] is False, result
    assert pool.alive_shards() == ["shard-1"]
    assert pool.all_sessions() == {"idle1", "term1"}
    assert pool.shard_of("idle1") == "shard-1"
    assert pool.shard_of("term1") == "shard-1"
    assert moves == [("idle1", "shard-1")]
    assert result["removed"] == 2
