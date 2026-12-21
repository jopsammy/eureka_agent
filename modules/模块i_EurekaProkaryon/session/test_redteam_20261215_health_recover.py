"""红队破坏性实验批（2026-12-15）· B 健康/判死 + C `_recover`/续跑。

纯进程内夹具（FakeEventPort / 逻辑 Pool / 脚本 runner / stub pool）；不启动 server/dev/桥/shard。
GAP 用例保留 RED 断言（加固波转 GREEN）。
"""

from __future__ import annotations

import os
import sys
import threading
import time
import uuid
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULES_DIR, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from autoscaler import AutoscaleConfig, Autoscaler  # noqa: E402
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
    return SimpleNamespace(instance_id="redteam-bc", instance_offset=0, port=0)


def _sid() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


class _OkRunner:
    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        return ModelResponse(text="ok", tool_calls=[], usage={"prompt_tokens": 1},
                             latency_ms=1, http_status=200, model="scripted")


def _seed(port, sid, spec, *, shard_id="shard-1", executor="exec-seed"):
    lease = port.acquire(session_id=sid, executor_id=executor, shard_id=shard_id,
                         ttl_ms=300000)
    token = int(lease.fencing_token)
    for etype, data in spec:
        port.append(Envelope(aggregate_id=sid, type=etype, data=data, fencing_token=token))
    return token, executor, shard_id


def _release(port, sid, token, executor="exec-seed"):
    port.release(session_id=sid, executor_id=executor, fencing_token=token)


# ===========================================================================
# B 健康 / 判死（Pool 三态 + 探活去抖 + 并发 + healthz 锁）
# ===========================================================================
def _probe_pool(mono):
    cfg = PoolConfig(mode="fixed", min_shards=1, max_shards=1).normalize()
    pool = Pool(cfg, manage_processes=False, mono_clock=lambda: mono[0])
    pool.set_local_port("shard-1", 18080)
    return pool


def test_r_b01_flapping_probe_never_dead_and_bounded():
    mono = [0.0]
    pool = _probe_pool(mono)
    health = {"ok": False}
    pool._probe_healthz = lambda port, timeout_s=1.0: health["ok"]  # type: ignore[method-assign]
    try:
        for i in range(10):
            health["ok"] = (i % 2 == 1)
            mono[0] = float(i * 2)
            state = pool.probe_shard("shard-1")
            assert state != "dead", f"flapping 在第 {i} 次判 dead"
            assert pool.health_state("shard-1") != "dead"
        assert pool.mark_dead_total == 0
        health["ok"] = True
        mono[0] = 100.0
        assert pool.probe_shard("shard-1") == "healthy"
        assert pool.health_state("shard-1") == "healthy"
    finally:
        pool.shutdown()


def test_r_b02_three_failures_under_6s_vs_at_least_6s():
    # <6s: 3 次失败但跨度 <6s → suspect，不 dead
    mono = [0.0]
    pool = _probe_pool(mono)
    pool._probe_healthz = lambda port, timeout_s=1.0: False  # type: ignore[method-assign]
    try:
        assert pool.probe_shard("shard-1") == "suspect"
        mono[0] = 3.0
        assert pool.probe_shard("shard-1") == "suspect"
        mono[0] = 5.999
        assert pool.probe_shard("shard-1") == "suspect", "3 次跨 <6s 不得 dead"
        assert pool.health_state("shard-1") == "suspect"
        assert pool.mark_dead_total == 0
        # >=6s：跨度到 6.0 → dead
        mono[0] = 6.0
        assert pool.probe_shard("shard-1") == "dead", "3 次跨 >=6s 必须 dead"
        assert pool.health_state("shard-1") == "dead"
        assert pool.mark_dead_total == 1
    finally:
        pool.shutdown()

    # 正好 3 次失败且跨度 >=6s（第 3 次即 dead）
    mono2 = [10.0]
    pool2 = _probe_pool(mono2)
    pool2._probe_healthz = lambda port, timeout_s=1.0: False  # type: ignore[method-assign]
    try:
        assert pool2.probe_shard("shard-1") == "suspect"
        mono2[0] = 13.0
        assert pool2.probe_shard("shard-1") == "suspect"
        mono2[0] = 16.0
        assert pool2.probe_shard("shard-1") == "dead"
        assert pool2.mark_dead_total == 1
    finally:
        pool2.shutdown()


def test_r_b03_exited_process_dead_even_if_port_answers():
    cfg = PoolConfig(mode="fixed", min_shards=1, max_shards=1).normalize()
    pool = Pool(cfg, manage_processes=True, shard_ids=["shard-1"])
    handle = pool.shards[0]
    handle.port = 18080
    handle.proc = SimpleNamespace(poll=lambda: 1)  # 进程已退出
    pool._probe_healthz = lambda port, timeout_s=1.0: True  # type: ignore[method-assign]
    try:
        assert pool.probe_shard("shard-1") == "dead", "进程确死必须 dead（即使端口仍应答）"
        assert pool.health_state("shard-1") == "dead"
        # 健康返回异常（500 → _probe_healthz=False）但进程仍活 → suspect 非 dead
        handle.proc = SimpleNamespace(poll=lambda: None)
        pool._probe_healthz = lambda port, timeout_s=1.0: False  # type: ignore[method-assign]
        assert pool.probe_shard("shard-1") == "suspect"
        # 进程存活 + 端口 0 → suspect（不判死）
        handle.port = 0
        assert pool.probe_shard("shard-1") == "suspect"
    finally:
        pool.shutdown()


def test_r_b04_concurrent_probe_dead_idempotent_count():
    mono = [0.0]
    pool = _probe_pool(mono)
    pool._probe_healthz = lambda port, timeout_s=1.0: False  # type: ignore[method-assign]
    # 预置 2 次失败（count=2, first_fail=0），推进时钟到 10s
    assert pool.probe_shard("shard-1") == "suspect"
    mono[0] = 10.0
    assert pool.probe_shard("shard-1") == "suspect"
    barrier = threading.Barrier(12)
    results: list[str] = []
    errors: list[BaseException] = []
    lock = threading.Lock()

    def worker():
        try:
            barrier.wait(timeout=5.0)
            r = pool.probe_shard("shard-1")
            with lock:
                results.append(r)
        except BaseException as exc:  # noqa: BLE001
            with lock:
                errors.append(exc)

    try:
        threads = [threading.Thread(target=worker, daemon=True) for _ in range(12)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=5.0)
        assert not errors, errors
        assert results.count("dead") == 12, results
        assert pool.mark_dead_total == 1, (
            f"并发探活判死 mark_dead_total 应恰 1（幂等），实际 {pool.mark_dead_total}")
    finally:
        pool.shutdown()


def test_r_b05_suspect_state_concurrent_state_and_recover_no_terminal():
    mono = [0.0]
    pool = _probe_pool(mono)
    pool._probe_healthz = lambda port, timeout_s=1.0: False  # type: ignore[method-assign]
    assert pool.probe_shard("shard-1") == "suspect"
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "in-flight"}),
    ])
    meta = SessionMeta(session_id=sid, agent="eureka",
                       model={"provider": "p", "model_id": "m"}, created_at_ms=0,
                       shard_id="shard-1", state="busy", fencing_token=token)
    router = RouterService(pool=pool, port=port, config=_cfg())
    router._readmodel_enabled = False
    router._meta[sid] = meta
    errors: list[BaseException] = []

    def caller(kind):
        try:
            for _ in range(8):
                if kind == "state":
                    try:
                        router.state(sid)
                    except ExecutionError as exc:
                        assert exc.code == "EUREKA_NOT_READY", exc.code
                        assert exc.status == 503
                else:
                    router._recover(meta)
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    try:
        threads = [threading.Thread(target=caller, args=(k,), daemon=True)
                   for k in ("state", "recover", "state", "recover")]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=5.0)
        assert not errors, errors
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert terms == [], f"suspect 下不得写终态: {terms}"
        assert meta.state == "busy"
        assert pool.mark_dead_total == 0
    finally:
        router.shutdown()
        pool.shutdown()
        port.close()


def test_r_b06_gap_healthz_blocks_on_pool_lock():
    cfg = PoolConfig(mode="fixed", min_shards=1, max_shards=1).normalize()
    pool = Pool(cfg, manage_processes=False)
    port = FakeEventPort()
    router = RouterService(pool=pool, port=port, config=_cfg())
    held = threading.Event()
    release = threading.Event()

    def hold_lock():
        with pool._lock:  # 模拟慢 spawn/缩容持锁
            held.set()
            release.wait(timeout=1.0)

    t = threading.Thread(target=hold_lock, daemon=True)
    try:
        t.start()
        assert held.wait(timeout=2.0)
        t0 = time.perf_counter()
        router.healthz()
        elapsed = time.perf_counter() - t0
        assert elapsed < 0.3, (
            f"/healthz 被 pool 长锁阻塞 {elapsed:.2f}s（观测变相死）")
    finally:
        release.set()
        t.join(timeout=2.0)
        router.shutdown()
        pool.shutdown()
        port.close()


def test_r_b07_dead_revive_autoscaler_no_pingpong_within_cooldown():
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=3,
                     target_shards=1, target_sessions_per_shard=5,
                     scale_cooldown_ms=5000).normalize()
    now = [100_000]
    pool = Pool(cfg, manage_processes=False, clock=lambda: now[0])
    pool.set_local_port("shard-1", 18080)
    health = {"ok": False}
    pool._probe_healthz = lambda port, timeout_s=1.0: health["ok"]  # type: ignore[method-assign]
    scaler = Autoscaler(
        pool,
        AutoscaleConfig(mode="adaptive", min_shards=1, max_shards=3,
                        target_sessions_per_shard=5, high_watermark=0.75,
                        low_watermark=0.25, cooldown_ms=5000),
        clock=lambda: now[0], avail_probe=lambda: 20000)
    try:
        # 判定 shard-1 dead → alive=0；autoscaler active=1 → scale_up 0→1
        pool.mark_dead("shard-1")
        up = scaler.run_once(active_sessions=1, avail_mb=20000, now_ms=now[0])
        assert up.action == "scale_up", up
        assert len(pool.alive_shards()) == 1, pool.alive_shards()
        # revive：探活成功清 dead → alive=2
        health["ok"] = True
        now[0] += 100
        mono = [0.0]
        pool._mono_clock = lambda: mono[0]
        assert pool.probe_shard("shard-1") == "healthy"
        assert len(pool.alive_shards()) == 2
        # 冷却窗内：不得因 revive 触发 2→1 抖动
        hold = scaler.run_once(active_sessions=0, avail_mb=20000, now_ms=now[0])
        assert hold.action == "hold" and hold.cooldown_hit is True, hold
        pairs = [(e["from_n"], e["to_n"]) for e in pool.scale_events()]
        assert (2, 1) not in pairs, f"revive 触发 2→1 乒乓: {pairs}"
        assert len(pool.alive_shards()) == 2
    finally:
        pool.shutdown()


def test_r_b08_gap_mark_dead_metric_double_count_and_health_snapshot():
    mono = [0.0]
    pool = _probe_pool(mono)
    pool._probe_healthz = lambda port, timeout_s=1.0: False  # type: ignore[method-assign]
    port = FakeEventPort()
    router = RouterService(pool=pool, port=port, config=_cfg())
    try:
        pool.probe_shard("shard-1")
        mono[0] = 3.0
        pool.probe_shard("shard-1")
        mono[0] = 6.0
        assert pool.probe_shard("shard-1") == "dead"
        assert pool.mark_dead_total == 1
        snap = pool.health_snapshot()
        assert snap["dead"] == ["shard-1"], snap
        hz = router.healthz()
        assert hz["shards_health"]["dead"] == ["shard-1"]
        assert hz["counters"]["mark_dead_total"] == 1
        # 已 dead 再次 mark_dead（非转换）→ 指标应与真实转换一致（不重复计数）
        pool.mark_dead("shard-1")
        assert pool.mark_dead_total == 1, (
            f"重复 mark_dead 使 mark_dead_total={pool.mark_dead_total}（与真实转换不一致）")
    finally:
        router.shutdown()
        pool.shutdown()
        port.close()


# ===========================================================================
# C `_recover` / 续跑
# ===========================================================================
class _DeadPool:
    def __init__(self, *, health="dead", alive=None):
        self.health = health
        self.alive = list(alive if alive is not None else (["shard-2"] if health == "dead"
                                                           else ["shard-1", "shard-2"]))
        self.bound: dict[str, str] = {}
        self.marked: list[tuple[str, str]] = []
        self.adopted: list[str] = []
        self.mark_dead_total = 0

    def refresh(self):
        return []

    def dead_shards(self):
        return {"shard-1"} if self.health == "dead" else set()

    def alive_shards(self):
        return list(self.alive)

    def health_state(self, shard_id):
        if shard_id == "shard-1" and self.health in ("dead", "suspect"):
            return self.health
        return "healthy"

    def probe_shard(self, shard_id, *, timeout_s=2.0):
        return self.health if shard_id == "shard-1" else "healthy"

    def shard_port(self, shard_id):
        return 0 if shard_id == "shard-1" and self.health == "dead" else 18082

    def shard_of(self, session_id):
        return self.bound.get(session_id)

    def place(self, session_id):
        return "shard-2"

    def bind_session(self, session_id, shard_id, state="idle"):
        self.bound[session_id] = shard_id

    def mark_state(self, session_id, state):
        self.marked.append((session_id, state))

    def mark_adopted(self, shard_id):
        self.adopted.append(shard_id)

    def mark_dead(self, shard_id):
        self.mark_dead_total += 1
        self.health = "dead"

    def health_snapshot(self):
        return {"healthy": list(self.alive), "suspect": [], "dead": ["shard-1"]}

    @property
    def shards(self):
        return [SimpleNamespace(shard_id="shard-1"), SimpleNamespace(shard_id="shard-2")]


def _router_with_adopt_capture(pool, port):
    router = RouterService(pool=pool, port=port, config=_cfg())
    router._readmodel_enabled = False
    adopted: list[tuple] = []

    def fake_adopt(meta, shard_id, *, auto_resume_interrupted=False, mark_adopted=False):
        adopted.append((meta.session_id, shard_id, auto_resume_interrupted, mark_adopted))
        meta.shard_id = shard_id
        pool.bind_session(meta.session_id, shard_id, meta.state)
        return {}

    router._adopt = fake_adopt  # type: ignore[assignment]
    return router, adopted


def _meta(sid, *, state="busy", shard="shard-1", token=1, terminal_reason=None):
    return SessionMeta(session_id=sid, agent="eureka",
                       model={"provider": "p", "model_id": "m"}, created_at_ms=0,
                       shard_id=shard, state=state, fencing_token=token,
                       terminal_reason=terminal_reason)


def test_r_c01_closed_terminal_recover_no_new_terminal_and_no_readopt():
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "x"}),
    ])
    port.request_terminal(session_id=sid, fencing_token=token, reason="completed",
                          resumable=None)
    _release(port, sid, token)
    pool = _DeadPool(health="dead")
    router, adopted = _router_with_adopt_capture(pool, port)
    meta = _meta(sid, state="terminal", terminal_reason="completed", token=token)
    router._meta[sid] = meta
    try:
        router._recover(meta)
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert len(terms) == 1 and terms[0]["data"]["reason"] == "completed"
        assert adopted == [], f"已 closed terminal 会话被 _recover 重复 adopt: {adopted}"
    finally:
        router.shutdown()
        port.close()


def test_r_c02_created_only_recover_migrates_without_terminal():
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
    ])
    _release(port, sid, token)
    pool = _DeadPool(health="dead")
    router, adopted = _router_with_adopt_capture(pool, port)
    meta = _meta(sid, state="idle", token=token)
    router._meta[sid] = meta
    try:
        router._recover(meta)
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert terms == [], f"仅 created 会话不得写 terminal: {terms}"
        assert len(adopted) == 1 and adopted[0][2] is False, adopted
        assert meta.state == "idle"
    finally:
        router.shutdown()
        port.close()


def test_r_c02_gap_created_plus_binding_event_writes_interrupted():
    """GAP：head 非 session.created 即 opened=True；仅 created+binding 无 run 也写 interrupted。"""
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("session.model.selected", {"provider": "p", "model_id": "m"}),
    ])
    _release(port, sid, token)
    pool = _DeadPool(health="dead")
    router, adopted = _router_with_adopt_capture(pool, port)
    meta = _meta(sid, state="idle", token=token)
    router._meta[sid] = meta
    try:
        router._recover(meta)
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert terms == [], (
            f"仅 created+binding（无 run）被误写 terminal: "
            f"{[t['data'] for t in terms]}")
    finally:
        router.shutdown()
        port.close()


def test_r_c03_open_without_terminal_writes_interrupted_resumable():
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])
    _release(port, sid, token)
    pool = _DeadPool(health="dead")
    router, adopted = _router_with_adopt_capture(pool, port)
    meta = _meta(sid, state="busy", token=token)
    router._meta[sid] = meta
    try:
        router._recover(meta)
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert len(terms) == 1, terms
        data = terms[0]["data"]
        assert data["reason"] == "interrupted"
        assert data.get("resumable") is True
        assert data.get("error_code") is None
        assert "failed" not in [data["reason"]]
        assert meta.state == "terminal" and meta.terminal_reason == "interrupted"
        assert len(adopted) == 1
        _s, target, auto_resume, mark_adopted = adopted[0]
        assert target == "shard-2" and auto_resume is True and mark_adopted is True
        assert router._metrics["recover_total"] == 1
    finally:
        router.shutdown()
        port.close()


def test_r_c04_concurrent_recover_terminal_once_and_no_spurious_error():
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])
    _release(port, sid, token)
    # 注入并发竞态：A 取得 lease 后在 request_terminal 前暂停；B 复用同一 token
    # 先写 terminal 并 release；A 醒来后旧 lease 已 released → FENCING_STALE。
    orig_terminal = port.request_terminal
    orig_release = port.release
    in_terminal = threading.Event()
    release_done = threading.Event()
    state = {"n": 0}
    lk = threading.Lock()

    def wrapped_terminal(**kw):
        with lk:
            state["n"] += 1
            first = state["n"] == 1
        if first:
            in_terminal.set()
            assert release_done.wait(timeout=3.0), "race orchestration timeout"
        return orig_terminal(**kw)

    def wrapped_release(**kw):
        res = orig_release(**kw)
        release_done.set()
        return res

    port.request_terminal = wrapped_terminal  # type: ignore[method-assign]
    port.release = wrapped_release  # type: ignore[method-assign]
    pool = _DeadPool(health="dead")
    router, adopted = _router_with_adopt_capture(pool, port)
    meta = _meta(sid, state="busy", token=token)
    router._meta[sid] = meta
    errors: list[BaseException] = []

    def run_recover(tag):
        try:
            router._recover(meta)
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    ta = threading.Thread(target=run_recover, args=("A",), daemon=True)
    tb = threading.Thread(target=run_recover, args=("B",), daemon=True)
    try:
        ta.start()
        assert in_terminal.wait(timeout=3.0), "A 未进入 request_terminal"
        tb.start()
        ta.join(timeout=5.0)
        tb.join(timeout=5.0)
        assert port.terminal_count(sid) == 1, port.events_for(sid)
        assert len(adopted) == 1, adopted
        assert not errors, f"并发 _recover 一方抛出意外错误: {errors}"
    finally:
        router.shutdown()
        port.close()


# ---------------------------------------------------------------- execution helpers
def _exec_service(port, *, auto_resume=False):
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id="exec-redteam", pool=pool,
                               lease_ttl_ms=30000)
    cfg = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "2", "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": "redteam-exec",
    })
    svc = ExecutionService(port=port, pool=pool, controller=controller,
                           config=cfg, runner=_OkRunner(), auto_resume=auto_resume)
    return svc, pool, controller


def test_r_c05_user_stop_resumable_false_not_auto_resumed():
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])
    port.request_terminal(session_id=sid, fencing_token=token, reason="interrupted",
                          resumable=False)
    _release(port, sid, token)
    svc, pool, controller = _exec_service(port, auto_resume=False)
    try:
        status, body = svc.adopt_session({"session_id": sid,
                                          "auto_resume_interrupted": True})
        assert status == 200
        frame = svc.state(sid)
        assert frame.get("resumable") is False, frame
        assert frame.get("terminal_resumable") is False, frame
        assert sid not in svc._resume_queued and sid not in svc._resume_requeue, (
            "用户 stop(resumable=false) 被自动入续跑队列")
        assert len(svc._resume_requeue) == 0
    finally:
        svc.shutdown()
        pool.shutdown()


def test_r_c06_gap_legacy_interrupted_without_resumable_field_auto_resumed():
    """GAP：旧账本 interrupted 无 resumable 字段 + message.user → derive=True，
    adopt(auto_resume_interrupted=True) 会自动入续跑队列（可能误复活旧用户中断）。"""
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])
    port.request_terminal(session_id=sid, fencing_token=token, reason="interrupted",
                          resumable=None)
    # 确认账本无 resumable 字段
    term = [r for r in port.events_for(sid) if r["type"] == "session.terminal"][0]
    assert "resumable" not in term["data"]
    _release(port, sid, token)
    svc, pool, controller = _exec_service(port, auto_resume=False)
    try:
        status, _body = svc.adopt_session({"session_id": sid,
                                           "auto_resume_interrupted": True})
        assert status == 200
        assert sid not in svc._resume_queued, (
            "无 resumable 字段的旧 interrupted 会话被自动入续跑队列（可能误复活用户中断）")
    finally:
        svc.shutdown()
        pool.shutdown()


def test_r_c07_repeated_kill_resume_bounded_by_max_attempts(monkeypatch):
    monkeypatch.setenv("EUREKA_RESUME_MAX_ATTEMPTS", "2")
    monkeypatch.setenv("EUREKA_RESUME_DRAIN_BATCH", "5")
    monkeypatch.setenv("EUREKA_RESUME_MAX_CONCURRENT", "2")
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])
    port.request_terminal(session_id=sid, fencing_token=token, reason="interrupted",
                          resumable=True)
    _release(port, sid, token)
    svc, pool, controller = _exec_service(port, auto_resume=False)
    calls: list[str] = []

    def fake_resume(session_id, **kw):
        calls.append(session_id)
        return {"session_id": session_id, "resumed": True, "reason": "resume",
                "message_id": "msg_" + uuid.uuid4().hex[:8]}

    svc.resume_interrupted_session = fake_resume  # type: ignore[method-assign]
    try:
        status, _ = svc.adopt_session({"session_id": sid})
        assert status == 200
        skips: list[dict] = []
        for _round in range(4):
            svc.drain_resume_queue()  # 清空/推进 active（空队列时仅刷新 live 槽位）
            assert svc.enqueue_resume(sid) is True
            out = svc.drain_resume_queue()
            skips.extend(out.get("skipped") or [])
        assert len(calls) <= 2, f"超 max_attempts 仍继续续跑: {calls}"
        assert any(s.get("skipped") == "attempts_exhausted" for s in skips), skips
        assert svc._resume_attempts.get(sid) == 2, svc._resume_attempts
    finally:
        svc.shutdown()
        pool.shutdown()


def test_r_c08_multi_session_resume_queue_bounded_batch_and_concurrency(monkeypatch):
    monkeypatch.setenv("EUREKA_RESUME_DRAIN_BATCH", "5")
    monkeypatch.setenv("EUREKA_RESUME_MAX_CONCURRENT", "2")
    monkeypatch.setenv("EUREKA_RESUME_MAX_ATTEMPTS", "3")
    port = FakeEventPort()
    svc, pool, controller = _exec_service(port, auto_resume=False)
    calls: list[str] = []

    def fake_resume(session_id, **kw):
        calls.append(session_id)
        svc._sessions[session_id] = SimpleNamespace(state="busy", worker=None,
                                                    session_id=session_id)
        return {"session_id": session_id, "resumed": True, "reason": "resume"}

    svc.resume_interrupted_session = fake_resume  # type: ignore[method-assign]
    ids = [f"ses_bulk_{i:03d}" for i in range(50)]
    try:
        for sid in ids:
            assert svc.enqueue_resume(sid) is True
        out = svc.drain_resume_queue()
        assert len(out["started"]) <= 5
        assert len(out["started"]) <= 2, (
            f"并发上限 2 被突破: started={len(out['started'])}")
        assert out["active"] <= 2, out
        assert len(calls) == len(out["started"])
        assert len(svc._resume_requeue) == 50 - len(out["started"])
        # FIFO 不饿死
        assert calls == ids[:len(calls)]
    finally:
        svc._sessions.clear()
        svc.shutdown()
        pool.shutdown()


def test_r_c09_adopt_duplicate_and_busy_resume_idempotent():
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])
    port.request_terminal(session_id=sid, fencing_token=token, reason="interrupted",
                          resumable=True)
    _release(port, sid, token)
    svc, pool, controller = _exec_service(port, auto_resume=False)
    try:
        assert svc.enqueue_resume(sid) is True
        assert svc.enqueue_resume(sid) is False
        assert len(svc._resume_requeue) == 1
        # 清空队列再验证 adopt 幂等（避免与上一步重复叠加）
        with svc._resume_state_lock:
            svc._resume_requeue.clear()
            svc._resume_queued.clear()
        st1, _ = svc.adopt_session({"session_id": sid, "auto_resume_interrupted": True})
        st2, _ = svc.adopt_session({"session_id": sid, "auto_resume_interrupted": True})
        assert st1 == 200 and st2 == 200
        assert len(svc._resume_requeue) == 1, (
            f"重复 adopt auto_resume 触发重复入队: {svc._resume_requeue}")
        assert sid in svc._resume_queued
        # 续跑已在忙 → skipped busy，不双跑
        sess = svc._sessions[sid]
        with sess.lock:
            sess.state = "busy"
        out = svc.resume_interrupted_session(sid)
        assert out["resumed"] is False and out["skipped"] == "busy", out
    finally:
        svc.shutdown()
        pool.shutdown()


def test_r_c10_stale_fencing_token_write_rejected_no_duplicate():
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])
    _release(port, sid, token)
    lease2 = port.acquire(session_id=sid, executor_id="exec-new", shard_id="shard-2",
                          ttl_ms=300000)
    token2 = int(lease2.fencing_token)
    assert token2 > token
    # 旧 token 写 append / terminal 均被拒
    with pytest.raises(ExecutionError) as e1:
        port.append(Envelope(aggregate_id=sid, type="part.text.delta",
                             data={"message_id": "m1", "text": "stale"},
                             fencing_token=token))
    assert e1.value.code == "EUREKA_FENCING_STALE"
    with pytest.raises(ExecutionError) as e2:
        port.request_terminal(session_id=sid, fencing_token=token, reason="interrupted",
                              resumable=True)
    assert e2.value.code == "EUREKA_FENCING_STALE"
    # 新 token 正常写终态一次
    port.request_terminal(session_id=sid, fencing_token=token2, reason="interrupted",
                          resumable=True)
    assert port.terminal_count(sid) == 1
    before = len(port.events_for(sid))
    # 同载荷重放 → 幂等 dedupe（不新增事件）
    dup = port.request_terminal(session_id=sid, fencing_token=token2, reason="interrupted",
                                resumable=True)
    assert dup.deduped is True
    assert len(port.events_for(sid)) == before
    # 异载荷第二终态（不同 interrupt_id）→ 拒绝
    with pytest.raises(ExecutionError) as e3:
        port.request_terminal(session_id=sid, fencing_token=token2, reason="interrupted",
                              resumable=True, interrupt_id="other")
    assert e3.value.code == "EUREKA_SESSION_TERMINAL"
    assert len(port.events_for(sid)) == before
    assert port.terminal_count(sid) == 1


def test_r_c11_task_wait_parent_recover_exempt():
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "delegate"}),
        ("session.status", {"status": "busy", "tools": ["task"]}),
    ])
    _release(port, sid, token)
    pool = _DeadPool(health="dead")
    router, adopted = _router_with_adopt_capture(pool, port)
    meta = _meta(sid, state="busy", token=token)
    router._meta[sid] = meta
    try:
        router._recover(meta)
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert terms == [], f"task 等待豁免父会话被误写 terminal: {terms}"
        assert len(adopted) == 1 and adopted[0][2] is False, adopted
    finally:
        router.shutdown()
        port.close()


def test_r_c11_gap_task_wait_trailing_tool_event_not_exempt():
    """GAP：task_wait 只在 head==session.status 时判定；其后若有 tool/part 事件即失去豁免。"""
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "delegate"}),
        ("session.status", {"status": "busy", "tools": ["task"]}),
        ("tool.call", {"name": "task", "tool_call_id": "tc_1", "arguments": {}}),
    ])
    _release(port, sid, token)
    pool = _DeadPool(health="dead")
    router, adopted = _router_with_adopt_capture(pool, port)
    meta = _meta(sid, state="busy", token=token)
    router._meta[sid] = meta
    try:
        router._recover(meta)
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert terms == [], (
            f"task 等待中（尾随 tool.call）父会话被误判并写 terminal: {terms}")
    finally:
        router.shutdown()
        port.close()


def test_r_c12_adopt_session_derives_interrupted_resumable():
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])
    port.request_terminal(session_id=sid, fencing_token=token, reason="interrupted",
                          resumable=True)
    _release(port, sid, token)
    svc, pool, controller = _exec_service(port, auto_resume=False)
    try:
        st, _ = svc.adopt_session({"session_id": sid})
        assert st == 200
        frame = svc.state(sid)
        assert frame["state"] == "terminal"
        assert frame["terminal_reason"] == "interrupted"
        assert frame.get("resumable") is not False, frame
        assert frame.get("resumable") is True, frame
        assert frame.get("terminal_resumable") is True, frame
        assert svc._sessions[sid].interrupted_resumable is True
    finally:
        svc.shutdown()
        pool.shutdown()


def test_r_c12_gap_router_frame_omits_resumable_after_recover():
    """GAP：RouterSessionMeta.frame() 无 resumable/terminal_resumable 键；HTTP 层
    /session/{id} 的 terminal_resumable 只能落到 null（与 interrupted(resumable=True) 不一致）。"""
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])
    _release(port, sid, token)
    pool = _DeadPool(health="dead")
    router, adopted = _router_with_adopt_capture(pool, port)
    meta = _meta(sid, state="busy", token=token)
    router._meta[sid] = meta
    try:
        router._recover(meta)
        assert meta.state == "terminal" and meta.terminal_reason == "interrupted"
        frame = meta.frame()
        assert frame.get("resumable") is True or frame.get("terminal_resumable") is True, (
            f"router frame 丢失 resumable 读面: keys={sorted(frame)}")
    finally:
        router.shutdown()
        port.close()


def test_r_c12_gap_durable_frame_drops_rm_terminal_resumable():
    """GAP：_durable_state_frame 未透传 rm get_state 的 lifecycle/terminal_resumable；
    读面把 interrupted(resumable=true) 报成 terminal_resumable=None。"""
    port = FakeEventPort()
    sid = _sid()
    _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])
    view = {"session_id": sid, "state": "terminal", "version": 2, "seq": 2,
            "terminal_reason": "interrupted", "terminal_event_id": "evt_x",
            "terminal_error_code": None, "updated_at_ms": 10,
            "lifecycle": "interrupted", "terminal_resumable": 1,
            "terminal_locked": 1, "liveness": None, "suspend_kind": None}
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    router.readmodel_state = lambda _sid: dict(view)
    try:
        frame = router._durable_state_frame(sid)
        assert frame.get("terminal_resumable") in (1, True), (
            f"durable frame 丢失 terminal_resumable: {frame}")
        assert frame.get("lifecycle") == "interrupted", frame
    finally:
        router.shutdown()
        port.close()


def test_new_c_recover_swallows_terminal_write_failure():
    """新增 GAP 候选：_recover 写终态抛非 ExecutionError 异常被 except 吞掉，
    随后仍 adopt（auto_resume=false），会话无 terminal、无错误上浮。"""
    port = FakeEventPort()
    sid = _sid()
    token, ex, _sh = _seed(port, sid, [
        ("session.created", {"session_id": sid, "agent": "eureka"}),
        ("message.user", {"message_id": "m1", "text": "work"}),
    ])
    _release(port, sid, token)

    def boom(**kw):
        raise RuntimeError("gateway write transient")

    port.request_terminal = boom  # type: ignore[method-assign]
    pool = _DeadPool(health="dead")
    router, adopted = _router_with_adopt_capture(pool, port)
    meta = _meta(sid, state="busy", token=token)
    router._meta[sid] = meta
    try:
        # G16 修复后预期：终态写失败显式上浮（不静默吞并 adopt）；无 terminal 属事实、
        # 不得假在飞/重复 adopt；审计字段 recover_error 留痕且 recover_failed_total 记数。
        with pytest.raises(ExecutionError) as ei:
            router._recover(meta)
        assert ei.value.code == "EUREKA_NOT_READY", ei.value.code
        assert meta.recover_error and "gateway write transient" in meta.recover_error
        assert adopted == [], f"终态写失败后仍 adopt（假在飞）: {adopted}"
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert terms == []
        assert meta.state == "busy"
        assert router._metrics["recover_failed_total"] == 1
    finally:
        router.shutdown()
        port.close()
