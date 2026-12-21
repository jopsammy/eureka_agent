"""W5/W6（2026-12-15）execution 读面预算 / closed 轻量过滤 / adopt 自动续跑套件。

契约：`.trae/documents/20261215_模块i_核读面与死亡语义根治批.md`
  - 分叉1=A：shard 真 dead 写 interrupted(resumable=True) → adopt 后自动入 resume 队列续跑；
  - 分叉2=A：陈旧 busy 只收口不续跑；
  - W6：`_fetch_session_events_full` 逐会话事件预算 + `_reconcile_orphan_one` closed 轻量过滤。
"""

from __future__ import annotations

import os
import sys
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from event_port import Envelope  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_LEASE_TTL_MS = 30000
_WAIT_S = 10.0
_ORIGINAL_TEXT = "mid-stream-work"


class _ClockPort(FakeEventPort):
    def __init__(self) -> None:
        super().__init__()
        self._now = int(time.time() * 1000)

    def now_ms(self) -> int:
        return int(self._now)

    def advance(self, delta_ms: int) -> None:
        self._now += int(delta_ms)


class _LatestSpyPort(_ClockPort):
    """带廉价 latest_event + fetch_events 调用计数的端口双。"""

    def __init__(self) -> None:
        super().__init__()
        self.latest_calls = 0
        self.fetch_calls = 0

    def latest_event(self, session_id: str):
        self.latest_calls += 1
        rows = self.events_for(session_id)
        return rows[-1] if rows else None

    def fetch_events(self, **kwargs):
        self.fetch_calls += 1
        return super().fetch_events(**kwargs)


class _NoLatestPort(_ClockPort):
    """模拟旧 fake（无 latest_event）→ 必须静默回退全量路径。"""

    latest_event = None


class _OkRunner:
    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        return ModelResponse(text="w5-adopt-resumed-done", tool_calls=[],
                             usage={"prompt_tokens": 1}, latency_ms=1,
                             http_status=200, model="scripted")


def _make_service(port, *, executor_id: str = "exec", runner=None,
                  auto_resume: bool = False):
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id=executor_id, pool=pool,
                               lease_ttl_ms=_LEASE_TTL_MS)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "4", "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": f"w5w6-{executor_id}",
    })
    service = ExecutionService(port=port, pool=pool, controller=controller,
                               config=config, runner=runner,
                               auto_resume=auto_resume)
    return service, pool, controller


def _rows(port: FakeEventPort, sid: str, etype: str) -> list[dict]:
    return [row for row in port.events_for(sid) if row.get("type") == etype]


def _seed_closed_interrupted(port: _ClockPort, sid: str, *,
                             resumable: bool = True) -> None:
    """播 closed interrupted 账本：created + user + terminal(interrupted, resumable)。"""
    svc_seed, _pool, controller = _make_service(port, executor_id="seed")
    try:
        shard = svc_seed._placement_for(sid) or "shard_1"
        lease = controller.acquire(sid, shard)
        token = int(lease.fencing_token)
        for etype, data in (
            ("session.created", {"session_id": sid, "agent": "eureka",
                                 "model_provider": "p", "model_id": "m"}),
            ("message.user", {"message_id": "msg_orig", "role": "user",
                              "text": _ORIGINAL_TEXT}),
        ):
            port.append(Envelope(aggregate_id=sid, type=etype, data=data,
                                 fencing_token=token))
        port.request_terminal(
            session_id=sid, fencing_token=token, reason="interrupted",
            resumable=resumable, run_opener_seq=1)
        # FakeEventPort.release 不接受 shard_id；直接经由端口释放租约供 adopt 接手。
        port.release(session_id=sid, executor_id=lease.executor_id,
                     fencing_token=token)
    finally:
        svc_seed.shutdown()


def _assert_seq_contiguous(port: FakeEventPort, sid: str) -> None:
    seqs = [int(row["seq"]) for row in port.events_for(sid)]
    assert seqs == list(range(seqs[0], seqs[0] + len(seqs))), seqs


# ---------------------------------------------------------------------------
# W5 · adopt 显式 flag → 自动入队并续跑同一会话
# ---------------------------------------------------------------------------
def test_adopt_auto_resume_interrupted_enqueues_and_resumes(monkeypatch):
    monkeypatch.setenv("EUREKA_RESUME_DRAIN_INTERVAL_MS", "20")
    monkeypatch.setenv("EUREKA_RESUME_DRAIN_BATCH", "1")
    port = _ClockPort()
    sid = new_session_id()
    _seed_closed_interrupted(port, sid, resumable=True)
    assert len(_rows(port, sid, "session.terminal")) == 1
    assert len(_rows(port, sid, "message.user")) == 1

    svc, _pool, _controller = _make_service(port, executor_id="adopt",
                                            runner=_OkRunner(), auto_resume=True)
    try:
        status, frame = svc.adopt_session(
            {"session_id": sid, "auto_resume_interrupted": True})
        assert status == 200, frame
        assert frame["session_id"] == sid, frame

        deadline = time.monotonic() + 8.0
        while time.monotonic() < deadline:
            cur = svc.state(sid)
            if cur.get("terminal_reason") == "completed":
                break
            time.sleep(0.05)
        final = svc.state(sid)
        assert final["state"] == "terminal", final
        assert final["terminal_reason"] == "completed", final

        assert len(_rows(port, sid, "session.created")) == 1, "不得出现第二次 session.created"
        users = _rows(port, sid, "message.user")
        assert len(users) == 2, "续跑 = 原始 user + 一条续跑指令"
        assert sum(1 for r in users
                   if (r.get("data") or {}).get("text") == _ORIGINAL_TEXT) == 1, \
            "原始 message.user 不得重复"
        reasons = [(r.get("data") or {}).get("reason")
                   for r in _rows(port, sid, "session.terminal")]
        assert reasons == ["interrupted", "completed"], reasons
        _assert_seq_contiguous(port, sid)
        assert svc._counters["resume_started_total"] >= 1
        health = svc.healthz()["counters"]
        for key in ("history_fetch_events_total", "history_fetch_over_budget_total",
                    "resume_queue_len", "resume_active_len"):
            assert key in health, key
    finally:
        svc.shutdown()


def test_adopt_default_flag_does_not_enqueue():
    port = _ClockPort()
    sid = new_session_id()
    _seed_closed_interrupted(port, sid, resumable=True)
    svc, _pool, _controller = _make_service(port, executor_id="adopt-default",
                                            runner=_OkRunner(), auto_resume=True)
    try:
        status, frame = svc.adopt_session({"session_id": sid})
        assert status == 200, frame
        cur = svc.state(sid)
        assert cur["state"] == "terminal"
        assert cur.get("terminal_reason") == "interrupted", cur
        time.sleep(0.2)
        assert sid not in svc._resume_queued
        assert svc.healthz()["counters"]["resume_queue_len"] == 0
        assert len(_rows(port, sid, "session.created")) == 1
        assert len(_rows(port, sid, "message.user")) == 1
        assert len(_rows(port, sid, "session.terminal")) == 1
        # 已驻留会话再带 flag adopt：提前 return，不得补入队。
        status2, frame2 = svc.adopt_session(
            {"session_id": sid, "auto_resume_interrupted": True})
        assert status2 == 200, frame2
        assert sid not in svc._resume_queued
        assert len(_rows(port, sid, "message.user")) == 1
    finally:
        svc.shutdown()


def test_adopt_nonresumable_interrupted_does_not_enqueue():
    port = _ClockPort()
    sid = new_session_id()
    _seed_closed_interrupted(port, sid, resumable=False)
    svc, _pool, _controller = _make_service(port, executor_id="adopt-nores",
                                            runner=_OkRunner(), auto_resume=True)
    try:
        status, frame = svc.adopt_session(
            {"session_id": sid, "auto_resume_interrupted": True})
        assert status == 200, frame
        cur = svc.state(sid)
        assert cur["state"] == "terminal", cur
        assert cur.get("terminal_reason") == "interrupted", cur
        assert cur.get("resumable") is False, cur
        time.sleep(0.2)
        assert sid not in svc._resume_queued
        assert svc.healthz()["counters"]["resume_queue_len"] == 0
        assert len(_rows(port, sid, "message.user")) == 1
        assert len(_rows(port, sid, "session.terminal")) == 1
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# W6 · closed 轻量过滤（latest_event） + 无 latest_event 回退全量
# ---------------------------------------------------------------------------
def test_reconcile_closed_skips_full_history_scan():
    port = _LatestSpyPort()
    sid = new_session_id()
    _seed_closed_interrupted(port, sid, resumable=True)
    svc, _pool, _controller = _make_service(port, executor_id="reconcile-closed")
    try:
        summary = svc.reconcile_startup_orphans(session_ids=[sid])
        assert summary["interrupted"] == 0, summary
        outcome = summary["sessions"][0]
        assert outcome.get("skipped") == "closed", outcome
        assert port.latest_calls == 1, port.latest_calls
        assert port.fetch_calls == 0, "closed 会话不得再扫全史: %d" % port.fetch_calls
        assert len(_rows(port, sid, "session.terminal")) == 1
        assert sid not in svc._resume_queued
    finally:
        svc.shutdown()


def test_reconcile_without_latest_event_falls_back_to_full_scan():
    port = _NoLatestPort()
    sid = new_session_id()
    svc_seed, _pool_a, controller_a = _make_service(port, executor_id="fallback-a")
    try:
        shard = svc_seed._placement_for(sid) or "shard_1"
        lease = controller_a.acquire(sid, shard)
        token = int(lease.fencing_token)
        for etype, data in (
            ("session.created", {"session_id": sid, "agent": "eureka",
                                 "model_provider": "p", "model_id": "m"}),
            ("message.user", {"message_id": "msg_orphan", "role": "user",
                              "text": _ORIGINAL_TEXT}),
            ("session.status", {"sessionID": sid, "status": "busy"}),
        ):
            port.append(Envelope(aggregate_id=sid, type=etype, data=data,
                                 fencing_token=token))
    finally:
        svc_seed.shutdown()
    port.advance(_LEASE_TTL_MS + 1000)
    svc, _pool, _controller = _make_service(port, executor_id="fallback-b")
    try:
        summary = svc.reconcile_startup_orphans(session_ids=[sid])
        assert summary["interrupted"] == 1, summary
        terminals = _rows(port, sid, "session.terminal")
        assert len(terminals) == 1
        assert terminals[0]["data"]["reason"] == "interrupted"
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# W6 · 逐会话读预算 + counters + healthz
# ---------------------------------------------------------------------------
def test_history_fetch_budget_stops_and_counts(monkeypatch):
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, executor_id="budget")
    try:
        sid = new_session_id()
        status, frame = svc.create_session(
            {"agent": "eureka", "model": {"provider": "p", "model_id": "m"},
             "session_id": sid})
        assert status == 201, frame
        token = int(svc._sessions[sid].fencing_token)
        for i in range(10):
            port.append(Envelope(
                aggregate_id=sid, type="message.user",
                data={"message_id": f"m{i}", "role": "user", "text": f"t{i}"},
                fencing_token=token))
        total = len(port.events_for(sid))
        assert total > 5

        monkeypatch.setenv("EUREKA_HISTORY_FETCH_MAX_EVENTS", "5")
        rows = svc._fetch_session_events_full(sid)
        assert len(rows) == 5, "预算应封顶返回行数: %d" % len(rows)
        assert svc._counters["history_fetch_events_total"] == 5
        assert svc._counters["history_fetch_over_budget_total"] == 1

        with pytest.raises(ExecutionError) as ei:
            svc._fetch_session_events_full(sid, strict=True)
        assert ei.value.code == "EUREKA_NOT_READY", ei.value
        assert svc._counters["history_fetch_over_budget_total"] == 2

        health = svc.healthz()["counters"]
        assert health["history_fetch_events_total"] == 10
        assert health["history_fetch_over_budget_total"] == 2
        assert health["resume_queue_len"] == 0
        assert health["resume_active_len"] == 0
    finally:
        svc.shutdown()


def test_healthz_resume_queue_len_reflects_queued():
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, executor_id="healthz-q",
                                            auto_resume=False)
    try:
        sid = new_session_id()
        assert svc.enqueue_resume(sid) is True
        health = svc.healthz()["counters"]
        assert health["resume_queue_len"] == 1
        assert health["history_fetch_events_total"] == 0
        assert health["history_fetch_over_budget_total"] == 0
    finally:
        svc.shutdown()


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
