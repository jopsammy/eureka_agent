"""AEP-1..5 **跨进程版**（真实 gateway + 真进程分片）+ 池模式入口。

每条不变量都含**反例断言**（构造第二 active / 有活跃 session 时移除 / 旧 token 写 /
越界 n_target / 重放 token 漂移），并断言“违规路径”被显式拒绝。

时间墙：conftest.py（单例 ≤30s、整轮 ≤120s，代码级 Timer + os._exit）。
"""

from __future__ import annotations

import os
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SESSION_DIR = os.path.join(os.path.dirname(_HERE), "session")
for _path in (_HERE, _SESSION_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from controller import AepController, AepError  # noqa: E402
from e2e_harness import (http as h_http, pid_alive, start_exec, start_gateway,  # noqa: E402
                         stop_exec, temp_db, wait as h_wait)
from errors import ExecutionError  # noqa: E402
from event_port import Envelope, load_event_port  # noqa: E402
from ids import new_session_id  # noqa: E402
from pool import Pool, PoolConfig, PoolStats, read_avail_mb, read_rss_bytes  # noqa: E402


def _lease_of(port, session_id: str):
    return port.get_lease(session_id)


@pytest.fixture
def e2e_factory(tmp_path):
    created: list[tuple[object, dict, str]] = []

    def _make(shards: int = 2, **kwargs) -> dict:
        db_path = temp_db("aep_truth")
        gateway, token = start_gateway(db_path)
        stack = start_exec(gateway_url=gateway.write_url, token=token, shards=shards, **kwargs)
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


def _create(stack: dict, sid: str | None = None) -> dict:
    body = {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}}
    if sid is not None:
        body["session_id"] = sid
    status, frame = h_http(stack["host"], stack["http_port"], "POST", "/session", body)
    assert status == 201, frame
    return frame


# ------------------------------------------------------------------ AEP-1
def test_aep1_one_session_one_active_executor_across_processes(e2e_factory):
    stack = e2e_factory(shards=2)
    port = stack["port"]
    shards = stack["pool"].alive_shards()
    assert len(shards) == 2
    sid = new_session_id()
    body = {"session_id": sid, "agent": "eureka",
            "model": {"provider": "p", "model_id": "m"}}

    barrier = threading.Barrier(2)
    results: list[tuple[int, dict]] = []
    lock = threading.Lock()

    def _hit(shard_id: str) -> None:
        barrier.wait(timeout=5)
        status, payload = h_http("127.0.0.1", stack["pool"].shard_port(shard_id),
                                 "POST", "/session", body)
        with lock:
            results.append((status, payload))

    threads = [threading.Thread(target=_hit, args=(sid_,), daemon=True) for sid_ in shards]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)

    statuses = sorted(status for status, _ in results)
    assert statuses == [201, 409], f"反例：并发抢占出现 {statuses}"
    loser = next(payload for status, payload in results if status == 409)
    assert loser["code"] == "EUREKA_LEASE_HELD", "冲突必须显式失败（不得静默成功）"

    active = [lease for lease in port.list_leases()
              if lease.session_id == sid and lease.state == "active"]
    assert len(active) == 1, f"反例：同 session 出现 {len(active)} 个 active executor"


# ------------------------------------------------------------------ AEP-2
def test_aep2_shrink_keeps_all_sessions_across_processes(e2e_factory):
    stack = e2e_factory(shards=2, mode="manual", min_shards=1, max_shards=2,
                        target_shards=2, turn_steps=1000, turn_step_ms=20)
    pool, router, port = stack["pool"], stack["router"], stack["port"]
    sessions = [_create(stack)["session_id"] for _ in range(2)]
    before = set(sessions)
    assert pool.all_sessions() == before

    from_shard = pool.shard_of(sessions[0])
    to_shard = next(sid for sid in pool.alive_shards() if sid != from_shard)
    for session_id in sessions:
        result = router.drain(session_id, target_shard_id=to_shard)
        assert result["state"] == "draining"
        assert result["to_shard_id"] == to_shard
    assert pool.all_sessions() == before, "反例：交接后 session 集合变化"
    assert pool.sessions_on(from_shard) == []

    result = pool.scale(1, "shrink")
    assert result["n_current"] == 1
    assert pool.alive_shards() == [to_shard]
    assert pool.all_sessions() == before, "反例：缩容后 session 丢失"
    for session_id in sessions:
        status, state = h_http(stack["host"], stack["http_port"], "GET",
                               f"/session/{session_id}/state")
        assert status == 200, state
        assert state["state"] == "idle"

    status, _ = h_http(stack["host"], stack["http_port"], "POST",
                       f"/session/{sessions[0]}/prompt", {"text": "after-shrink"})
    assert status == 202, "缩容/交接后 session 必须仍可执行"


def test_aep2_shrink_refused_while_live_sessions_remain(e2e_factory):
    stack = e2e_factory(shards=2, mode="manual", min_shards=1, max_shards=2, target_shards=2)
    pool = stack["pool"]
    sid = _create(stack)["session_id"]
    shard = pool.shard_of(sid)
    assert pool.active_sessions(shard) == 1
    assert pool.remove_shard(shard) is False, "反例：有 live session 仍移除分片"
    assert sid in pool.all_sessions()
    assert shard in pool.alive_shards()


# ------------------------------------------------------------------ AEP-3
def test_aep3_no_split_brain_stale_token_rejected_across_processes(e2e_factory):
    stack = e2e_factory(shards=2)
    port, controller = stack["port"], stack["controller"]
    sid = _create(stack)["session_id"]
    from_shard = stack["pool"].shard_of(sid)
    to_shard = next(sid_ for sid_ in stack["pool"].alive_shards() if sid_ != from_shard)
    lease = _lease_of(port, sid)
    old_token = lease.fencing_token

    moved = controller.handoff(sid, from_shard, to_shard, seq_watermark=-1,
                               target_token=old_token + 1)
    assert moved["fencing_token"] > old_token, "token 必须单调"

    with pytest.raises(ExecutionError) as excinfo:
        port.append(Envelope(sid, "part.text.delta", {"text": "stale"}, old_token))
    assert excinfo.value.code == "EUREKA_FENCING_STALE"
    events = port.fetch_events(session_id=sid, after_seq=-1, limit=100)
    assert [row["type"] for row in events] == ["session.created"], \
        "反例：旧 token 写入落账（split-brain）"
    assert all(row["type"] != "part.text.delta" for row in events)

    fresh = port.append(Envelope(sid, "part.text.delta", {"text": "new"},
                                 moved["fencing_token"]))
    assert fresh.seq == 1


# ------------------------------------------------------------------ AEP-4
def test_aep4_oom_guard_real_processes(e2e_factory):
    stack = e2e_factory(shards=1, mode="adaptive", min_shards=1, max_shards=2,
                        target_shards=1, target_sessions_per_shard=2,
                        scale_cooldown_ms=0)
    pool = stack["pool"]
    assert len(pool.alive_shards()) == 1
    pid_one = pool.shard_pid(pool.alive_shards()[0])
    assert pid_one and pid_one != os.getpid() and pid_alive(pid_one)

    decision = pool.decide(PoolStats(session_active=999, avail_mb=20000, total_rss_mb=500))
    assert 1 <= decision.n_target <= 2, "反例：n_target 越界（OOM 护栏）"

    decision = pool.decide(PoolStats(session_active=999, avail_mb=100, total_rss_mb=500))
    assert decision.n_target == 1, "反例：资源门失效（应缩到 min）"
    assert decision.fallback_fixed is True

    pool.scale(2, "watermark")
    alive = pool.alive_shards()
    assert len(alive) == 2
    pids = {pool.shard_pid(shard) for shard in alive}
    assert len(pids) == 2 and all(pid != os.getpid() for pid in pids)
    assert all(pid_alive(pid) for pid in pids)

    for bad in (0, 3):
        with pytest.raises(ExecutionError) as excinfo:
            pool.scale(bad, "bad")
        assert excinfo.value.code == "EUREKA_BAD_REQUEST"
    assert len(pool.alive_shards()) == 2

    pool.scale(1, "idle-shrink")
    assert len(pool.alive_shards()) == 1


# ------------------------------------------------------------------ AEP-5
def test_aep5_migration_idempotent_across_processes(e2e_factory):
    stack = e2e_factory(shards=2, mode="manual", min_shards=1, max_shards=2,
                        target_shards=2, turn_steps=1000, turn_step_ms=20)
    pool, router, port = stack["pool"], stack["router"], stack["port"]
    sid = _create(stack)["session_id"]
    from_shard = pool.shard_of(sid)
    to_shard = next(sid_ for sid_ in pool.alive_shards() if sid_ != from_shard)

    first = router.drain(sid, target_shard_id=to_shard)
    token_after_first = _lease_of(port, sid).fencing_token
    assert first["to_shard_id"] == to_shard

    replay = router.drain(sid, target_shard_id=to_shard)
    assert replay.get("idempotent") is True, "反例：重放未幂等"
    assert _lease_of(port, sid).fencing_token == token_after_first, \
        "反例：重放使 token 漂移"

    status, _ = h_http(stack["host"], stack["http_port"], "POST",
                       f"/session/{sid}/prompt", {"text": "post-migration"})
    assert status == 202
    assert h_wait(lambda: len(port.fetch_events(session_id=sid, after_seq=-1, limit=100)) >= 2)

    status, receipt = h_http(stack["host"], stack["http_port"], "POST",
                             f"/session/{sid}/interrupt", {})
    assert status == 202
    events = port.fetch_events(session_id=sid, after_seq=-1, limit=5000)
    seqs = [int(row["seq"]) for row in events]
    assert all(b == a + 1 for a, b in zip(seqs, seqs[1:])), "反例：seq 空洞"
    terminals = [row for row in events if row["type"] == "session.terminal"]
    assert len(terminals) == 1


# ---------------------------------------------------------------- 池模式入口
def test_pool_fixed_mode_equivalence():
    explicit = PoolConfig(mode="fixed", min_shards=3, max_shards=3).normalize()
    manual_pinned = PoolConfig(mode="manual", min_shards=3, max_shards=3,
                               target_shards=3).normalize()
    normalized = PoolConfig(mode="fixed", min_shards=1, max_shards=8,
                            target_shards=2).normalize()
    flexible = PoolConfig(mode="manual", min_shards=1, max_shards=4,
                          target_shards=2).normalize()

    assert explicit.effective_mode == "fixed"
    assert manual_pinned.effective_mode == "fixed"
    assert explicit.signature == manual_pinned.signature, "fixed ⇔ manual ∧ min=max=target"
    assert normalized.effective_mode == "fixed"
    assert (normalized.min_shards, normalized.max_shards, normalized.target_shards) == (2, 2, 2)
    assert flexible.effective_mode == "manual"

    from_env = PoolConfig.from_env(env={"AEP_MODE": "fixed", "AEP_MIN": "2", "AEP_MAX": "2"})
    assert from_env.effective_mode == "fixed"

    tuned = PoolConfig.from_env(env={"AEP_MODE": "adaptive", "AEP_MIN": "1", "AEP_MAX": "6",
                                     "AEP_TARGET": "3", "AEP_WATERMARK": "4096",
                                     "AEP_COOLDOWN_MS": "1234"})
    assert tuned.effective_mode == "adaptive"
    assert (tuned.min_shards, tuned.max_shards, tuned.target_shards) == (1, 6, 3)
    assert tuned.mem_watermark_mb == 4096
    assert tuned.scale_cooldown_ms == 1234

    logical = Pool(explicit, manage_processes=False)
    with pytest.raises(ExecutionError) as excinfo:
        logical.scale(4, "should-fail")
    assert excinfo.value.code == "EUREKA_BAD_REQUEST"


def test_read_rss_bytes_is_non_negative():
    value = read_rss_bytes(os.getpid())
    assert isinstance(value, int) and value >= 0


# ============================================================ AEP 扩缩覆盖（AR0-3）
def test_adaptive_starts_below_max():
    """AR0-3：adaptive 起始 N 必须 < max（至少留 1 个 headroom）。"""
    adaptive = PoolConfig(mode="adaptive", min_shards=1, max_shards=4).normalize()
    assert adaptive.initial_n() == 3, "adaptive 起始必须低于 max"
    assert adaptive.max_shards - adaptive.initial_n() >= 1

    pool = Pool(adaptive, manage_processes=False)
    snap = pool.snapshot()
    assert snap["n_target"] == 3 and snap["n_current"] == 3
    assert snap["initial_n"] == 3 and snap["headroom"] == 1

    pinned = PoolConfig(mode="adaptive", min_shards=2, max_shards=2).normalize()
    assert pinned.initial_n() == 2
    assert pinned.max_shards - pinned.initial_n() == 0, "min==max 时无法有 headroom（合法）"

    below = PoolConfig(mode="adaptive", min_shards=1, max_shards=5,
                       target_shards=2).normalize()
    assert below.initial_n() == 2
    assert below.max_shards - below.initial_n() >= 1

    manual = PoolConfig(mode="manual", min_shards=1, max_shards=4,
                        target_shards=3).normalize()
    assert manual.initial_n() == 3, "manual 按 min/max/target"

    fixed = PoolConfig(mode="fixed", min_shards=3, max_shards=8,
                       target_shards=3).normalize()
    assert fixed.initial_n() == 3
    assert (fixed.min_shards, fixed.max_shards) == (3, 3), "fixed 钉死 min=max=target"


def test_adaptive_scale_trigger_by_session_count():
    """adaptive 触发条件（会话数 / 水位）可被夹具触发。"""
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=3, target_shards=3,
                     target_sessions_per_shard=1, watermark_pct=0.75,
                     scale_deadband_pct=0.0, scale_cooldown_ms=0).normalize()
    pool = Pool(cfg, manage_processes=False)
    assert pool.snapshot()["n_current"] == 2

    stats = PoolStats(session_active=3, avail_mb=20000, total_rss_mb=100)
    decision = pool.decide(stats)
    assert decision.n_target == 3 and decision.reason == "sessions"
    pool.apply(stats)
    assert pool.snapshot()["n_current"] == 3
    assert pool.directional_events_total >= 1


def test_scale_up_down_directional_events(e2e_factory):
    """2→3→2：directional_events≥2；scale/lease 事件契约齐备；seq / lease 不破。"""
    stack = e2e_factory(shards=2, mode="adaptive", min_shards=1, max_shards=3,
                        target_shards=3, scale_cooldown_ms=0)
    pool, port = stack["pool"], stack["port"]
    assert len(pool.alive_shards()) == 2, "adaptive 起始 N 必须 < max（2 < 3）"

    sid = _create(stack)["session_id"]
    lease_before = _lease_of(port, sid).fencing_token
    seqs_before = [int(row["seq"]) for row in
                   port.fetch_events(session_id=sid, after_seq=-1, limit=100)]

    status, up = h_http(stack["host"], stack["http_port"], "POST",
                        "/aep/shards/scale", {"n": 3, "reason": "e1-up"})
    assert status == 202, up
    assert up["n_current"] == 3 and up["n_target"] == 3

    status, down = h_http(stack["host"], stack["http_port"], "POST",
                          "/aep/shards/scale", {"n": 2, "reason": "e1-down"})
    assert status == 202, down
    assert down["n_current"] == 2, down

    status, events = h_http(stack["host"], stack["http_port"], "GET", "/aep/scale-events")
    assert status == 200
    for row in events:
        for key in ("from_n", "to_n", "reason", "ts"):
            assert key in row, f"scale event 缺字段 {key}: {row}"
    pairs = [(int(row["from_n"]), int(row["to_n"])) for row in events
             if int(row["from_n"]) != int(row["to_n"])]
    assert (2, 3) in pairs and (3, 2) in pairs, pairs
    assert len(pairs) >= 2, pairs

    assert _lease_of(port, sid).fencing_token == lease_before, "扩缩不得破坏 lease/fencing"
    seqs_after = [int(row["seq"]) for row in
                  port.fetch_events(session_id=sid, after_seq=-1, limit=100)]
    assert seqs_after == seqs_before, "扩缩不得改写/重排事件 seq"
    assert all(b == a + 1 for a, b in zip(seqs_after, seqs_after[1:])), "seq 空洞"


def test_scale_out_of_bounds_400(e2e_factory):
    stack = e2e_factory(shards=2, mode="manual", min_shards=1, max_shards=3,
                        target_shards=2, scale_cooldown_ms=0)
    pool = stack["pool"]
    before = pool.snapshot()["n_target"]
    for bad in (0, 4, -1):
        status, body = h_http(stack["host"], stack["http_port"], "POST",
                              "/aep/shards/scale", {"n": bad})
        assert status == 400, (bad, status, body)
        assert body["code"] == "EUREKA_BAD_REQUEST"
    status, body = h_http(stack["host"], stack["http_port"], "POST",
                          "/aep/shards/scale", {"n": "3"})
    assert status == 400 and body["code"] == "EUREKA_BAD_REQUEST"
    assert pool.snapshot()["n_target"] == before, "越界请求不得改变 N"


def test_thrash_suppressed_within_cooldown():
    """冷却窗内反向扩缩不计（thrash_total ≤1），窗后放行。"""
    now = [1_000_000]
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=3, target_shards=3,
                     scale_cooldown_ms=5000).normalize()
    pool = Pool(cfg, manage_processes=False, clock=lambda: now[0])
    assert pool.snapshot()["n_current"] == 2

    up = pool.scale(3, "up")
    assert up["suppressed"] is False and up["n_current"] == 3
    total_after_up = pool.scale_events_total

    now[0] += 100
    fast = pool.scale(2, "down-fast")
    assert fast["suppressed"] is True, "冷却窗内反向扩缩必须被抑制"
    assert fast["reason"] == "cooldown_reverse"
    assert pool.snapshot()["n_current"] == 3, "抑制后不得改变 N"
    assert pool.thrash_total == 1
    assert pool.snapshot()["thrash_total"] == 1
    assert pool.scale_events_total == total_after_up, "被抑制的请求不得计入 scale_events_total"

    now[0] += 6000
    down = pool.scale(2, "down-after-cooldown")
    assert down["suppressed"] is False and down["n_current"] == 2
    assert pool.thrash_total <= 1, "thrash 计数必须 ≤1"
    assert pool.scale_events_total == total_after_up + 1, "窗后放行必须计数"
    assert (3, 2) in [(e["from_n"], e["to_n"]) for e in pool.scale_events()]


# =============================================== AEP scale counter 契约（E2b）
def test_idempotent_scale_counts_event_and_healthz_counter(e2e_factory):
    """from==to 幂等请求必须被接受、计数，且 healthz counter 与事件流一致。"""
    stack = e2e_factory(shards=2, mode="fixed", min_shards=2, max_shards=2,
                        scale_cooldown_ms=0)
    pool = stack["pool"]
    before_total = pool.scale_events_total

    status, result = h_http(stack["host"], stack["http_port"], "POST",
                            "/aep/shards/scale", {"n": 2, "reason": "idem-e2b"})
    assert status == 202, result
    assert result["suppressed"] is False, "幂等请求必须被接受（不得被抑制）"
    assert result["n_previous"] == 2 and result["n_current"] == 2
    assert pool.scale_events_total == before_total + 1, "幂等 scale 必须递增计数"

    event = pool.scale_events()[-1]
    for key in ("from_n", "to_n", "reason", "ts", "changed"):
        assert key in event, f"scale event 缺字段 {key}: {event}"
    assert (event["from_n"], event["to_n"]) == (2, 2)
    assert event["reason"] == "idem-e2b"
    assert event["changed"] is False, "幂等事件 changed 必须为 false"

    status, health = h_http(stack["host"], stack["http_port"], "GET", "/healthz")
    assert status == 200
    assert health["counters"]["scale_events_total"] == pool.scale_events_total
    assert health["counters"]["scale_events_total"] == len(pool.scale_events())


def test_out_of_bounds_400_does_not_count(e2e_factory):
    """越界 400 是拒绝，不得计入 scale_events_total，也不得改 N。"""
    stack = e2e_factory(shards=2, mode="manual", min_shards=1, max_shards=3,
                        target_shards=2, scale_cooldown_ms=0)
    pool = stack["pool"]
    before_total = pool.scale_events_total
    before_n = pool.snapshot()["n_target"]
    for bad in (0, 4, -1):
        status, body = h_http(stack["host"], stack["http_port"], "POST",
                              "/aep/shards/scale", {"n": bad})
        assert status == 400, (bad, status, body)
        assert body["code"] == "EUREKA_BAD_REQUEST"
    assert pool.scale_events_total == before_total, "越界 400 不得计数"
    assert pool.snapshot()["n_target"] == before_n


def test_directional_events_counter_matches_stream(e2e_factory):
    """directional（from!=to）与计数口径一致，且 up/down 均落账。"""
    stack = e2e_factory(shards=2, mode="adaptive", min_shards=1, max_shards=3,
                        target_shards=3, scale_cooldown_ms=0)
    pool = stack["pool"]
    status, _ = h_http(stack["host"], stack["http_port"], "POST",
                       "/aep/shards/scale", {"n": 3, "reason": "e2b-up"})
    assert status == 202
    status, _ = h_http(stack["host"], stack["http_port"], "POST",
                       "/aep/shards/scale", {"n": 2, "reason": "e2b-down"})
    assert status == 202

    events = pool.scale_events()
    directional = [e for e in events if int(e["from_n"]) != int(e["to_n"])]
    assert (2, 3) in [(e["from_n"], e["to_n"]) for e in directional]
    assert (3, 2) in [(e["from_n"], e["to_n"]) for e in directional]
    assert pool.directional_events_total == len(directional)
    assert pool.scale_events_total == len(events)

    status, health = h_http(stack["host"], stack["http_port"], "GET", "/healthz")
    assert status == 200
    assert health["counters"]["scale_events_total"] == len(events)


def test_no_oom_at_max(e2e_factory):
    """扩到 max：n==max、无 OOM、avail / RSS 可判且受资源门约束。"""
    stack = e2e_factory(shards=2, mode="adaptive", min_shards=1, max_shards=3,
                        target_shards=3, scale_cooldown_ms=0)
    pool = stack["pool"]
    avail_before = read_avail_mb()
    assert avail_before is None or avail_before >= 6144

    status, result = h_http(stack["host"], stack["http_port"], "POST",
                            "/aep/shards/scale", {"n": 3, "reason": "e1-max"})
    assert status == 202, result

    status, health = h_http(stack["host"], stack["http_port"], "GET", "/healthz")
    assert status == 200
    block = health["pool"]
    assert block["n_current"] == 3 == block["max_shards"]
    assert block["n_target"] == 3
    assert block["headroom"] == 0 or block["initial_n"] < block["max_shards"]

    self_rss = read_rss_bytes(os.getpid())
    assert self_rss > 0 and self_rss < 1024 * 1024 * 1024, "本进程 RSS 必须 <1GB"
    assert len(block["shards"]) == 3
    for shard in block["shards"]:
        assert pid_alive(shard["pid"]), f"分片 PID 不存在: {shard['pid']}"
        assert isinstance(shard["rss_bytes"], int) and shard["rss_bytes"] >= 0


def test_resource_guard_shrinks_instead_of_expanding():
    """资源越阈：不扩容，立即缩/停（事件记为 resource_guard）。"""
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=3, target_shards=3,
                     scale_cooldown_ms=0).normalize()
    pool = Pool(cfg, manage_processes=False, avail_probe=lambda: 100,
                rss_probe=lambda _pid: 50 * 1024 * 1024)
    assert pool.snapshot()["n_current"] == 2
    result = pool.scale(3, "expand")
    assert result.get("resource_guard", {}).get("kind") == "avail"
    assert result["n_current"] == 1, "越阈必须立即缩到 min"
    assert pool.snapshot()["n_target"] == 1
    assert pool.scale_events()[-1]["reason"].startswith("resource_guard:")

