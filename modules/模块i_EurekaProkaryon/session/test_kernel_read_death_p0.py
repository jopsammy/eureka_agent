"""W8 门禁测试（2026-12-15 内核热读缺陷与误判死亡级联根治批）。

五组门禁（对应共享基线 §W8）：
1. scale 夹具（S≈1000–2000 / H≈5000 + 陈旧 busy）：/state、/session/status 延迟上限 +
   调用预算断言（读 handler 不出现 fetch_events(limit>200) / 不扫历史）；
2. 慢注入（1s/2s/5s/超时）→ 0 条 session.terminal 写入、0 次 mark_dead、返回可重试错误；
3. kill shard 注入 → interrupted(resumable=True) → adopt 自动 resume 同一会话（新 run、
   seq 连续、无重复 run、无 failed/TX_UNAVAILABLE）；
4. 陈旧 busy → 收口 interrupted(resumable=true) 且未入 resume 队列 / 未自动开新 run；
5. 控制器不变量：无 0→1/2→1 乒乓、被引用/刚 adopt 分片不成为 victim、shard_id 不悬空。

全部纯进程内夹具（FakeEventPort / 逻辑 Pool / 脚本 runner）；不启动 dev/shard/桥/真实库。
"""

from __future__ import annotations

import os
import sys
import time
import uuid
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import http_api  # noqa: E402
from autoscaler import AutoscaleConfig, Autoscaler, shrink_to  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from event_port import Envelope  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402


def _cfg():
    return SimpleNamespace(instance_id="w8-gate", instance_offset=0, port=0)


def _sid() -> str:
    return "ses_" + uuid.uuid4().hex[:20]


class _OkRunner:
    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        return ModelResponse(text="w8-done", tool_calls=[], usage={"prompt_tokens": 1},
                             latency_ms=1, http_status=200, model="scripted")


# ===========================================================================
# 1) scale 夹具 + 调用预算
# ===========================================================================
def test_w8_1_state_durable_read_call_budget_and_latency():
    """H≈5000 深会话：/state 不扫历史（无 fetch_events(limit>200)）、耗时受限；
    第二次读命中合成 meta 缓存（rm seq 未前进 / TTL 内）不再重取 binding/created。
    """
    port = FakeEventPort()
    sid = _sid()
    lease = port.acquire(session_id=sid, executor_id="exec-deep", shard_id="shard-1",
                         ttl_ms=300000)
    token = int(lease.fencing_token)
    port.append(Envelope(aggregate_id=sid, type="session.created",
                         data={"session_id": sid, "agent": "eureka",
                               "model_provider": "p0", "model_id": "m0", "title": "deep"},
                         fencing_token=token))
    port.append(Envelope(aggregate_id=sid, type="session.agent.bound",
                         data={"agent": "eureka"}, fencing_token=token))
    port.append(Envelope(aggregate_id=sid, type="session.model.selected",
                         data={"provider": "p", "model_id": "m"}, fencing_token=token))
    for i in range(4996):
        port.append(Envelope(aggregate_id=sid, type="part.text.delta",
                             data={"message_id": "msg_h", "text": str(i)},
                             fencing_token=token))
    port.append(Envelope(aggregate_id=sid, type="session.model.selected",
                         data={"provider": "p2", "model_id": "m2", "variant": "high"},
                         fencing_token=token))
    assert len(port.events_for(sid)) == 5000

    fetch_calls: list[tuple[int, int]] = []
    real_fetch = port.fetch_events

    def counting_fetch(*, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        rows = real_fetch(session_id=session_id, after_seq=after_seq,
                          after_event_id=after_event_id, limit=limit)
        fetch_calls.append((int(limit), len(rows)))
        return rows

    port.fetch_events = counting_fetch  # type: ignore[method-assign]

    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    router.readmodel_state = lambda _sid: {}  # 无 rm_* → 走 head+类型索引最小 frame
    try:
        start = time.perf_counter()
        frame = router.state(sid)
        elapsed = time.perf_counter() - start
        assert frame["session_id"] == sid
        assert frame["state"] == "idle"
        assert frame["model"]["provider"] == "p2"
        assert frame["model"]["model_id"] == "m2"
        assert frame["variant"] == "high"
        assert elapsed < 2.0, f"/state durable 读耗时超限: {elapsed:.3f}s"
        assert all(limit <= 200 for limit, _rows in fetch_calls), (
            f"读 handler 出现 fetch_events(limit>200): {fetch_calls}")
        assert sum(rows for _limit, rows in fetch_calls) <= 10, (
            f"读 handler 触碰事件行超预算（疑似扫史）: {fetch_calls}")
        calls_after_first = len(fetch_calls)

        # 第二次读（缓存有效）：不重拉 created/binding，不新增 fetch_events 调用。
        frame2 = router.state(sid)
        assert frame2["session_id"] == sid and frame2["variant"] == "high"
        assert len(fetch_calls) == calls_after_first, (
            f"合成 meta 缓存未生效（重复取数）: {fetch_calls}")
    finally:
        router.shutdown()
        port.close()


def test_w8_1_durable_meta_cache_invalidated_on_rm_seq_advance_and_ttl():
    """合成 meta 缓存失效：rm seq 前进 → 重取 binding/状态；TTL 到期 → 即使 seq 不变也刷新。"""
    port = FakeEventPort()
    sid = _sid()
    lease = port.acquire(session_id=sid, executor_id="exec-cache", shard_id="shard-1",
                         ttl_ms=300000)
    token = int(lease.fencing_token)
    port.append(Envelope(aggregate_id=sid, type="session.created",
                         data={"session_id": sid, "agent": "eureka", "title": "cache"},
                         fencing_token=token))
    port.append(Envelope(aggregate_id=sid, type="session.model.selected",
                         data={"provider": "p1", "model_id": "m1"},
                         fencing_token=token))
    view = {"session_id": sid, "state": "idle", "version": 0, "seq": 1,
            "updated_at_ms": 1}
    router = RouterService(pool=None, port=port, config=_cfg())
    router._readmodel_enabled = True
    router.readmodel_state = lambda _sid: dict(view)
    try:
        frame1 = router.state(sid)
        assert frame1["state"] == "idle" and frame1["model"]["model_id"] == "m1"

        # rm seq 前进 + 绑定更新：不得返回陈旧 binding/状态。
        port.append(Envelope(aggregate_id=sid, type="session.model.selected",
                             data={"provider": "p2", "model_id": "m2"},
                             fencing_token=token))
        view.update(state="busy", version=1, seq=2, updated_at_ms=2)
        frame2 = router.state(sid)
        assert frame2["state"] == "busy", frame2
        assert frame2["model"]["provider"] == "p2"
        assert frame2["model"]["model_id"] == "m2"
        assert frame2["seq"] == 2

        # TTL 到期（seq 不变）：仍刷新状态视图，不得长期陈旧。
        router._read_meta_ttl_s = 0.0
        view.update(state="idle")
        frame3 = router.state(sid)
        assert frame3["state"] == "idle", frame3
        assert frame3["model"]["model_id"] == "m2"
    finally:
        router.shutdown()
        port.close()


class _NoShardPool:
    mark_dead_total = 0

    def alive_shards(self):
        return []

    def dead_shards(self):
        return set()

    def refresh(self):
        return []

    def shard_of(self, session_id):
        return None

    def shard_port(self, shard_id):
        return 0

    def bind_session(self, session_id, shard_id, state="idle"):
        return None

    def mark_state(self, session_id, state):
        return None


def test_w8_4b_reconcile_startup_runs_stale_busy_heal_once_and_starts_beater():
    port = FakeEventPort()
    sid = _sid()
    lease = port.acquire(session_id=sid, executor_id="exec-old", shard_id="shard-1",
                         ttl_ms=300000)
    token = int(lease.fencing_token)
    port.append(Envelope(aggregate_id=sid, type="session.created",
                         data={"session_id": sid, "agent": "eureka"},
                         fencing_token=token))
    port.append(Envelope(aggregate_id=sid, type="message.user",
                         data={"message_id": "m1", "text": "stale-boot"},
                         fencing_token=token))
    port.release(session_id=sid, executor_id="exec-old", fencing_token=token)
    router = RouterService(pool=_NoShardPool(), port=port, config=_cfg())
    router.status_snapshot = lambda: [{"session_id": sid, "state": "busy"}]  # type: ignore[assignment]
    try:
        out = router.reconcile_startup_orphans(timeout_s=0.1)
        assert out["shard_count"] == 0
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert len(terms) == 1 and terms[0]["data"]["reason"] == "interrupted"
        assert router._metrics["stale_busy_heal_rounds_total"] >= 1
        thread = router._stale_heal_thread
        assert thread is not None and thread.is_alive(), "周期自愈节拍未启动"
    finally:
        router.shutdown()
        port.close()


class _BudgetStatusService:
    """S=1200 会话 + 若干 live busy + 陈旧 busy 行（读模型行）的 status 预算桩。"""

    def __init__(self, total: int = 1200, live_busy=("ses_live_0", "ses_live_1",
                                                     "ses_live_2", "ses_live_3",
                                                     "ses_live_4")):
        self.rows = [{"session_id": f"ses_s{i}", "state": "idle"} for i in range(total)]
        self.rows.extend({"session_id": f"ses_stale_{i}", "state": "busy"} for i in range(3))
        self.live_busy = set(live_busy)
        self.state_calls: list[str] = []

    def status_snapshot(self):
        return list(self.rows)

    def active_session_ids(self):
        return set(self.live_busy), True

    def state(self, session_id):
        self.state_calls.append(session_id)
        return {"session_id": session_id,
                "state": "busy" if session_id in self.live_busy else "idle"}

    def note_rejection(self):
        return None

    def note_sse_drop(self):
        return None

    def shutdown(self):
        return None


def test_w8_1_session_status_scale_and_candidate_budget():
    http_api._clear_session_status_cache()
    svc = _BudgetStatusService(total=1200)
    start = time.perf_counter()
    result = http_api._opencode_session_status(svc)
    elapsed = time.perf_counter() - start
    assert elapsed < 1.0, f"/session/status 耗时超限: {elapsed:.3f}s"
    assert len(result) == 1200 + 3 + len(svc.live_busy)
    assert len(svc.state_calls) == len(svc.live_busy), (
        f"state() 必须只对 live busy 候选调用: {svc.state_calls}")
    for sid in svc.live_busy:
        assert result[sid]["type"] == "busy"
    for i in range(3):
        assert result[f"ses_stale_{i}"]["type"] == "idle", "陈旧 busy 行不得当权威 busy"
    # W7：行快照短 TTL 缓存，但 busy 判定必须新鲜（不得把 stale busy 当权威）。
    calls_before = len(svc.state_calls)
    svc.live_busy = set()  # run 结束（TTL 内）：必须立即反映 idle，不返回缓存 busy。
    result2 = http_api._opencode_session_status(svc)
    assert all(info["type"] == "idle" for info in result2.values()), result2
    assert len(svc.state_calls) == calls_before  # 无 live busy → 无需 state() 确认
    http_api._clear_session_status_cache()


# ===========================================================================
# 2) 慢注入：0 terminal / 0 mark_dead / 可重试错误
# ===========================================================================
class _SlowPool:
    def __init__(self, *, health="suspect"):
        self.health = health
        self.mark_dead_calls = 0
        self.mark_dead_total = 0
        self.probe_timeouts: list[float] = []

    def refresh(self):
        return []

    def dead_shards(self):
        return {"shard-1"} if self.health == "dead" else set()

    def alive_shards(self):
        return ["shard-1"]

    def health_state(self, shard_id):
        return self.health

    def probe_shard(self, shard_id, *, timeout_s=2.0):
        self.probe_timeouts.append(float(timeout_s))
        if self.health == "timeout":
            return "suspect"
        return self.health

    def mark_dead(self, shard_id):
        self.mark_dead_calls += 1
        self.mark_dead_total += 1

    def shard_port(self, shard_id):
        return 18080

    def shard_of(self, session_id):
        return "shard-1"

    def bind_session(self, session_id, shard_id, state="idle"):
        return None

    def mark_state(self, session_id, state):
        return None


class _SlowHttpPool:
    def __init__(self):
        self.timeouts: list[float] = []

    def request(self, host, port, method, path, body=None, timeout=None):
        self.timeouts.append(float(timeout or 0.0))
        raise TimeoutError("injected slow shard")


@pytest.mark.parametrize("delay", ["1s", "2s", "5s", "timeout"])
def test_w8_2_slow_injection_never_terminates_or_marks_dead_on_suspect(delay):
    health = "timeout" if delay == "timeout" else "suspect"
    port = FakeEventPort()
    sid = _sid()
    lease = port.acquire(session_id=sid, executor_id="exec-1", shard_id="shard-1",
                         ttl_ms=300000)
    port.append(Envelope(aggregate_id=sid, type="session.created",
                         data={"session_id": sid, "agent": "eureka"},
                         fencing_token=lease.fencing_token))
    port.append(Envelope(aggregate_id=sid, type="message.user",
                         data={"message_id": "m1", "text": "hi"},
                         fencing_token=lease.fencing_token))
    meta = SessionMeta(session_id=sid, agent="eureka",
                       model={"provider": "p", "model_id": "m"}, created_at_ms=0,
                       shard_id="shard-1", state="busy",
                       fencing_token=int(lease.fencing_token))
    pool = _SlowPool(health=health)
    router = RouterService(pool=pool, port=port, config=_cfg())
    router._readmodel_enabled = False
    router._meta[sid] = meta
    router._http_pool = _SlowHttpPool()
    try:
        with pytest.raises(ExecutionError) as ei:
            router.state(sid)
        assert ei.value.code == "EUREKA_NOT_READY", ei.value.code
        assert ei.value.status == 503
        with pytest.raises(ExecutionError) as ei2:
            router._http("shard-1", "GET", f"/session/{sid}/state")
        assert ei2.value.code == "EUREKA_NOT_READY"
        assert ei2.value.status == 503, "suspect 必须返回可重试 503"
        assert pool.mark_dead_calls == 0, "suspect/timeout 不得 mark_dead"
        assert meta.state != "terminal"
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert terms == [], f"slow 注入下不得写终态: {terms}"
        assert all(t >= 2.0 for t in pool.probe_timeouts), (
            f"探活超时预算必须 >=2s: {pool.probe_timeouts}")
    finally:
        router.shutdown()
        port.close()


# ===========================================================================
# 3) kill shard → interrupted(resumable) → adopt 自动 resume 同一会话
# ===========================================================================
class _KillPool:
    def __init__(self):
        self.dead = {"shard-1"}
        self.sessions: dict[str, str] = {}
        self.mark_state_calls: list[tuple[str, str]] = []
        self.adopted: list[str] = []
        self.mark_dead_total = 0

    def refresh(self):
        return []

    def dead_shards(self):
        return set(self.dead)

    def alive_shards(self):
        return ["shard-2"]

    def health_state(self, shard_id):
        return "dead" if shard_id in self.dead else "healthy"

    def probe_shard(self, shard_id, *, timeout_s=2.0):
        return "dead" if shard_id in self.dead else "healthy"

    def mark_dead(self, shard_id):
        self.mark_dead_total += 1
        self.dead.add(shard_id)

    def shard_port(self, shard_id):
        return 18082 if shard_id == "shard-2" else 0

    def shard_serviceable(self, shard_id, timeout_s=1.0):
        return shard_id not in self.dead

    def place(self, session_id):
        return "shard-2"

    def shard_of(self, session_id):
        return self.sessions.get(session_id)

    def bind_session(self, session_id, shard_id, state="idle"):
        self.sessions[session_id] = shard_id

    def mark_state(self, session_id, state):
        self.mark_state_calls.append((session_id, state))

    def mark_adopted(self, shard_id):
        self.adopted.append(shard_id)

    def health_snapshot(self):
        return {"healthy": ["shard-2"], "suspect": [], "dead": ["shard-1"]}


def test_w8_3_kill_shard_writes_interrupted_then_auto_resumes_same_session(monkeypatch):
    monkeypatch.setenv("EUREKA_RESUME_DRAIN_INTERVAL_MS", "20")
    monkeypatch.setenv("EUREKA_RESUME_DRAIN_BATCH", "1")
    monkeypatch.setenv("EUREKA_RESUME_MAX_CONCURRENT", "1")
    port = FakeEventPort()
    sid = _sid()
    lease = port.acquire(session_id=sid, executor_id="exec-shard-1", shard_id="shard-1",
                         ttl_ms=300000)
    token = int(lease.fencing_token)
    port.append(Envelope(aggregate_id=sid, type="session.created",
                         data={"session_id": sid, "agent": "eureka",
                               "model_provider": "p", "model_id": "m"},
                         fencing_token=token))
    port.append(Envelope(aggregate_id=sid, type="message.user",
                         data={"message_id": "msg_orig", "text": "original-work"},
                         fencing_token=token))

    exec_pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                     manage_processes=False)
    controller = AepController(port, executor_id="exec-shard-2", pool=exec_pool,
                               lease_ttl_ms=30000)
    cfg = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "4", "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": "w8-exec",
    })
    execution = ExecutionService(port=port, pool=exec_pool, controller=controller,
                                 config=cfg, runner=_OkRunner(), auto_resume=True)
    pool = _KillPool()
    router = RouterService(pool=pool, port=port, config=_cfg())
    router._readmodel_enabled = False
    meta = SessionMeta(session_id=sid, agent="eureka",
                       model={"provider": "p", "model_id": "m"}, created_at_ms=0,
                       shard_id="shard-1", state="busy", fencing_token=token)
    router._meta[sid] = meta

    def fake_http(shard_id, method, path, body=None, timeout=8.0):
        assert shard_id == "shard-2", (shard_id, path)
        if method == "POST" and path == "/session/adopt":
            assert body.get("auto_resume_interrupted") is True
            return execution.adopt_session(body)
        raise AssertionError(f"unexpected shard call: {method} {path}")

    router._http = fake_http  # type: ignore[assignment]
    try:
        frame = router.state(sid)
        assert frame["state"] == "terminal"
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert len(terms) == 1 and terms[0]["data"]["reason"] == "interrupted"
        assert terms[0]["data"]["resumable"] is True
        assert "error_code" not in terms[0]["data"] or terms[0]["data"]["error_code"] is None

        # 自动 resume：等待同一会话新 run 完成（scripted runner）。
        deadline = time.monotonic() + 8.0
        reasons: list[str] = []
        while time.monotonic() < deadline:
            terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
            reasons = [(r.get("data") or {}).get("reason") for r in terms]
            if reasons and reasons[-1] == "completed":
                break
            time.sleep(0.05)
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        reasons = [(r.get("data") or {}).get("reason") for r in terms]
        assert reasons == ["interrupted", "completed"], reasons
        assert "failed" not in reasons
        events = port.events_for(sid)
        assert sum(1 for r in events if r.get("type") == "session.created") == 1, \
            "resume 不得新建 session"
        events_sorted = sorted(events, key=lambda r: int(r["seq"]))
        assert [int(r["seq"]) for r in events_sorted] == list(range(len(events_sorted))), \
            "seq 必须连续（无重复/空洞）"
        user_texts = [(r.get("data") or {}).get("text") for r in events
                      if r.get("type") == "message.user"]
        assert user_texts.count("original-work") == 1, user_texts
        assert len(user_texts) == 2, "原 user + 一条续跑指令"
        # 确为自动续跑（未手工 drain）：两次 terminal 同会话，run 起点连续。
        assert router._metrics["recover_total"] >= 1
        assert pool.adopted == ["shard-2"]
    finally:
        router.shutdown()
        execution.shutdown()
        port.close()


# ===========================================================================
# 4) 陈旧 busy：只收口不续跑
# ===========================================================================
def test_w8_4_stale_busy_heals_interrupted_without_resume_or_new_run():
    port = FakeEventPort()
    sid = _sid()
    lease = port.acquire(session_id=sid, executor_id="exec-old", shard_id="shard-1",
                         ttl_ms=300000)
    token = int(lease.fencing_token)
    port.append(Envelope(aggregate_id=sid, type="session.created",
                         data={"session_id": sid, "agent": "eureka"},
                         fencing_token=token))
    port.append(Envelope(aggregate_id=sid, type="message.user",
                         data={"message_id": "m1", "text": "stale"},
                         fencing_token=token))
    port.release(session_id=sid, executor_id="exec-old", fencing_token=token)
    assert port.get_lease(sid).state == "released"

    router = RouterService(pool=None, port=port, config=_cfg())
    router.status_snapshot = lambda: [{"session_id": sid, "state": "busy"}]  # type: ignore[assignment]
    adopted: list = []
    router._adopt = lambda *a, **k: adopted.append((a, k))  # type: ignore[assignment]
    try:
        summary = router.heal_stale_busy_sessions()
        assert summary["scanned"] == 1 and summary["healed"] == 1, summary
        terms = [r for r in port.events_for(sid) if r.get("type") == "session.terminal"]
        assert len(terms) == 1, terms
        assert terms[0]["data"]["reason"] == "interrupted"
        assert terms[0]["data"]["resumable"] is True
        assert terms[0]["data"].get("error_code") is None
        assert adopted == [], "陈旧 busy 只收口，不得 adopt/触发续跑"
        # 未自动开新 run：原始 user 恰一条、无续跑指令、事件总数不变（仅加 terminal）。
        events = port.events_for(sid)
        users = [r for r in events if r.get("type") == "message.user"]
        assert len(users) == 1 and (users[0].get("data") or {})["text"] == "stale"
        assert len(events) == 3, [r.get("type") for r in events]
        # 幂等（run 级恰一次）：再次自愈命中 already_terminal，不重复写。
        summary2 = router.heal_stale_busy_sessions()
        assert summary2["healed"] == 0, summary2
        assert len([r for r in port.events_for(sid)
                    if r.get("type") == "session.terminal"]) == 1
        assert router._metrics["stale_busy_healed_total"] == 1
    finally:
        router.shutdown()
        port.close()


# ===========================================================================
# 5) 控制器不变量
# ===========================================================================
def _adaptive_pool() -> Pool:
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=4,
                     target_shards=3, target_sessions_per_shard=2,
                     scale_cooldown_ms=5000).normalize()
    return Pool(cfg, manage_processes=False)


def _migrator(pool: Pool, moves: list[tuple[str, str]]):
    def _move(session_id: str, target: str) -> None:
        moves.append((session_id, target))
        pool.migrate_session(session_id, target)
    return _move


def test_w8_5_autoscaler_protects_adopted_shard_and_never_dangles_reference():
    pool = _adaptive_pool()
    pool.bind_session("s1", "shard-3", "idle")
    pool.mark_adopted("shard-3")
    moves: list[tuple[str, str]] = []
    result = shrink_to(pool, 1, migrator=_migrator(pool, moves), reason="test:w8")
    assert result.get("suppressed") is False or "deferred" in result["reason"], result
    assert "shard-3" in pool.alive_shards(), "刚 adopt 的分片不得成为 victim"
    # 不变量：会话引用的 shard 必须存在于 alive pool（无悬空 shard_id）。
    assert pool.shard_of("s1") in set(pool.alive_shards()), (
        pool.shard_of("s1"), pool.alive_shards())
    assert "shard-3" not in [sid for sid in ("shard-1", "shard-2", "shard-4")
                             if sid not in pool.alive_shards()
                             and pool.shard_of("s1") == sid]


def test_w8_5_no_up_down_pingpong_and_shrink_never_kills_referenced_shards():
    cfg = PoolConfig(mode="adaptive", min_shards=1, max_shards=3,
                     target_shards=1, target_sessions_per_shard=5,
                     scale_cooldown_ms=5000).normalize()
    pool = Pool(cfg, manage_processes=False)
    now = [100_000]
    scaler = Autoscaler(
        pool,
        AutoscaleConfig(mode="adaptive", min_shards=1, max_shards=3,
                        target_sessions_per_shard=5, high_watermark=0.75,
                        low_watermark=0.25, cooldown_ms=5000),
        clock=lambda: now[0], avail_probe=lambda: 20000)
    up = scaler.run_once(active_sessions=6, avail_mb=20000, now_ms=now[0])
    assert up.action == "scale_up", up
    n_after_up = len(pool.alive_shards())
    assert n_after_up == 2, pool.alive_shards()
    # 冷却窗内立刻低活跃：必须 hold（不得 0→1/2→1 乒乓直接缩回）。
    now[0] += 100
    hold = scaler.run_once(active_sessions=0, avail_mb=20000, now_ms=now[0])
    assert hold.action == "hold" and hold.cooldown_hit is True, hold
    assert len(pool.alive_shards()) == n_after_up
    pairs = [(e["from_n"], e["to_n"]) for e in pool.scale_events()]
    assert (2, 1) not in pairs, f"出现扩缩乒乓: {pairs}"
    assert pairs[-1] == (1, 2), pairs
    # 被引用/有会话分片：缩容迁移后引用仍指向活分片（不悬空）。
    victim = [sid for sid in pool.alive_shards() if sid != "shard-1"][0]
    pool.bind_session("live-ref", victim, "terminal")
    now[0] += 6000
    out = shrink_to(pool, 1, migrator=_migrator(pool, []), reason="test:w8:down")
    assert out.get("suppressed") is False, out
    assert pool.shard_of("live-ref") in set(pool.alive_shards()), (
        pool.shard_of("live-ref"), pool.alive_shards())
