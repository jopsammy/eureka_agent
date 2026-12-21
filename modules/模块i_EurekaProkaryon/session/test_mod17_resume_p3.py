"""模块17 P3 · 续跑（resume-not-redo，红先证套件）。

契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`
  §三 P3「续（异常→恢复→继续；绝不弃子/整任务重来）」
  §九 INV-4 resume-not-redo / INV-2 联动（对账中断→续跑→终态）。

四组判据（两跑制：RED 反事实 → GREEN 正向）：
1. RED 反事实（遗弃）：对账标「中断(可续)」后若无续跑入口，会话停在 terminal+resumable，
   永久无人接管 = 原缺口（RED 基线，可在改前代码复现）。
2. GREEN（同会话续跑，不重来）：`resume_interrupted_session` 复用同一 session / 子代 open 新代 run，
   seq 从断点连续 +1，**无第二次 session.created、无重复 message.user（原始消息恰一次）**，
   旧代 fencing token 作废（superseded），续跑后到达终态（INV-2 联动）。
3. GREEN（幂等/防重投）：重复 resume 不追加第二条续跑消息、不双跑（无重复副作用）。
4. GREEN（子会话）：`await_child_terminal` 遇 child「中断(可续)」→ 续推**同一 child（同 task_id）**，
   不 kill 重 spawn、不整任务重来。

窗口标定：`_LEASE_TTL_MS=30000`（可控时钟推进，不 sleep）；`_WAIT_S=10`（pacing 7×1s + slack）。
时间墙：session/conftest.py（单案 ≤30s / 整轮 ≤120s，代码级）。
"""

from __future__ import annotations

import os
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from builtin_tools import await_child_terminal  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from event_port import Envelope  # noqa: E402
from execution import TASK_RESUME_PROMPT, ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_LEASE_TTL_MS = 30000
_WAIT_S = 10.0
_ORIGINAL_TEXT = "mid-stream-work"


class _ClockPort(FakeEventPort):
    """FakeEventPort + 可控时钟（lease 过期用 fake clock 推进，不 sleep）。"""

    def __init__(self) -> None:
        super().__init__()
        self._now = int(time.time() * 1000)

    def now_ms(self) -> int:
        return int(self._now)

    def advance(self, delta_ms: int) -> None:
        self._now += int(delta_ms)


class _OkRunner:
    """立即返回一条 assistant 响应的脚本 runner（无工具调用，副作用不可重放）。"""

    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        return ModelResponse(text="mod17-resumed-done", tool_calls=[],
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
        "EUREKA_INSTANCE_ID": f"mod17p3-{executor_id}",
    })
    service = ExecutionService(port=port, pool=pool, controller=controller,
                               config=config, runner=runner,
                               auto_resume=auto_resume)
    return service, pool, controller


def _seed_open_run(port: _ClockPort, controller: AepController, sid: str,
                   shard: str = "shard_1") -> int:
    """手工构造「mid-stream 硬杀」残留账本：created + user + status(busy)，无 terminal。"""
    lease = controller.acquire(sid, shard)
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
    return token


def _rows(port: FakeEventPort, sid: str, etype: str) -> list[dict]:
    return [row for row in port.events_for(sid) if row.get("type") == etype]


def _assert_seq_contiguous(port: FakeEventPort, sid: str) -> None:
    seqs = [int(row["seq"]) for row in port.events_for(sid)]
    assert seqs, "no events"
    assert seqs == list(range(seqs[0], seqs[0] + len(seqs))), \
        f"seq 必须从断点连续 +1（无空洞/无回退）: {seqs}"


def _prepare_interrupted(port: _ClockPort, *, executor_id: str = "exec-a",
                         auto_resume: bool = False):
    """硬杀残留 → 重启对账 → 「中断(可续)」；返回 (svc_b, summary, sid, seeded_token)。"""
    sid = new_session_id()
    svc_a, _pool_a, controller_a = _make_service(port, executor_id=executor_id + "-a")
    try:
        shard = svc_a._placement_for(sid) or "shard_1"
        seeded_token = _seed_open_run(port, controller_a, sid, shard=shard)
    finally:
        svc_a.shutdown()
    port.advance(_LEASE_TTL_MS + 1000)
    svc_b, _pool_b, _controller_b = _make_service(port, executor_id=executor_id + "-b",
                                                  runner=_OkRunner(),
                                                  auto_resume=auto_resume)
    summary = svc_b.reconcile_startup_orphans(session_ids=[sid])
    return svc_b, summary, sid, seeded_token


# ---------------------------------------------------------------------------
# 1. RED 反事实：无续跑 → 可续会话被遗弃（原缺口）
# ---------------------------------------------------------------------------
def test_inv4_red_resumable_is_abandoned_without_resume():
    port = _ClockPort()
    svc, summary, sid, _tok = _prepare_interrupted(port)
    try:
        assert summary["interrupted"] == 1, summary
        assert summary["requeued"] == 1, "对账应登记 requeue（不弃子）"
        frame = svc.state(sid)
        # RED 基线：被标「中断(可续)」但无人续跑（改前代码即停在此处，永不复活）。
        assert frame["state"] == "terminal", frame
        assert frame["resumable"] is True, frame
        assert len(_rows(port, sid, "message.user")) == 1, "RED：无续跑即无新 user 消息"
        # 自动续跑关闭时，会话不会被遗弃——队列里等待消费（可显式 drain）。
        assert svc.drain_resume_queue(max_items=0)["drained"] == 0
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 2. GREEN：同会话续跑，seq 连续、无重复 created / 无重复原始消息、旧代 superseded
# ---------------------------------------------------------------------------
def test_inv4_green_resume_same_session_not_redo():
    port = _ClockPort()
    svc, summary, sid, seeded_token = _prepare_interrupted(port)
    try:
        pre = svc.state(sid)
        pre_seq = int(pre["seq"])
        term_rows = _rows(port, sid, "session.terminal")
        assert len(term_rows) == 1 and term_rows[0]["data"]["reason"] == "interrupted"
        released_token = int(summary["sessions"][0]["fencing_token"])

        outcome = svc.resume_interrupted_session(sid)
        assert outcome["resumed"] is True, outcome
        # 同会话：原 message.user 仍恰一次；续跑是**独立指令**（非原始文本重放）。
        users = _rows(port, sid, "message.user")
        assert len(_rows(port, sid, "session.created")) == 1, "不得出现第二次 session.created"
        assert sum(1 for r in users
                   if (r.get("data") or {}).get("text") == _ORIGINAL_TEXT) == 1, \
            "原始 message.user 不得重复"
        assert len(users) == 2, "续跑 = 原始 user + 一条续跑指令"
        assert (users[-1].get("data") or {}).get("text") == TASK_RESUME_PROMPT
        assert users[-1]["seq"] == pre_seq + 1, "续跑 seq 必须从断点连续 +1"
        # 新代 fencing：被中断 run 的旧代 token 写入被拒 = superseded。
        assert int(outcome["fencing_token"]) >= released_token, outcome
        with pytest.raises(ExecutionError) as ei:
            port.append(Envelope(aggregate_id=sid, type="message.user",
                                 data={"message_id": "msg_oldgen", "role": "user",
                                       "text": "old-generation-write"},
                                 fencing_token=seeded_token))
        assert ei.value.code == "EUREKA_FENCING_STALE"

        # INV-2 联动：续跑后到达终态（同会话 worker 收口）。
        sess = svc._sessions[sid]
        if sess.worker is not None:
            sess.worker.join(timeout=_WAIT_S)
        final = svc.state(sid)
        assert final["state"] == "terminal", final
        assert final["terminal_reason"] == "completed", final
        reasons = [(r.get("data") or {}).get("reason")
                   for r in _rows(port, sid, "session.terminal")]
        assert reasons == ["interrupted", "completed"], reasons
        _assert_seq_contiguous(port, sid)
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 3. GREEN：幂等 / 防重投（重复 resume 不追加消息、不双跑）
# ---------------------------------------------------------------------------
def test_resume_is_idempotent_no_duplicate_side_effects():
    port = _ClockPort()
    svc, _summary, sid, _tok = _prepare_interrupted(port)
    try:
        assert svc.resume_interrupted_session(sid)["resumed"] is True
        # 立即再次 resume：此时已 busy（或已 completed）→ 幂等跳过。
        again = svc.resume_interrupted_session(sid)
        assert again["resumed"] is False, again
        assert again.get("skipped") in ("busy", "not_resumable", "worker_alive"), again
        users = _rows(port, sid, "message.user")
        assert len(users) == 2, "重复 resume 不得追加第三条 user 消息"
        assert len(_rows(port, sid, "session.created")) == 1
        sess = svc._sessions[sid]
        if sess.worker is not None:
            sess.worker.join(timeout=_WAIT_S)
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 4. GREEN：requeue 消费者（显式 drain）自动续跑
# ---------------------------------------------------------------------------
def test_requeue_consumer_drains_and_resumes():
    port = _ClockPort()
    svc, summary, sid, _tok = _prepare_interrupted(port)
    try:
        assert summary["requeued"] == 1, summary
        out = svc.drain_resume_queue(max_items=1)
        assert out["drained"] == 1, out
        assert out["started"][0]["session_id"] == sid
        sess = svc._sessions[sid]
        if sess.worker is not None:
            sess.worker.join(timeout=_WAIT_S)
        final = svc.state(sid)
        assert final["terminal_reason"] == "completed", final
        assert len(_rows(port, sid, "session.created")) == 1
        assert len(_rows(port, sid, "message.user")) == 2
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 5. GREEN：启动对账后自动续跑（requeue 消费者节奏线程）
# ---------------------------------------------------------------------------
def test_auto_consumer_resumes_after_startup_reconcile(monkeypatch):
    monkeypatch.setenv("EUREKA_RESUME_DRAIN_INTERVAL_MS", "20")
    monkeypatch.setenv("EUREKA_RESUME_DRAIN_BATCH", "1")
    port = _ClockPort()
    svc, summary, sid, _tok = _prepare_interrupted(port, executor_id="auto",
                                                   auto_resume=True)
    try:
        assert summary["interrupted"] == 1 and summary["requeued"] == 1, summary
        deadline = time.monotonic() + 8.0
        while time.monotonic() < deadline:
            frame = svc.state(sid)
            if frame.get("terminal_reason") == "completed":
                break
            time.sleep(0.05)
        final = svc.state(sid)
        assert final["terminal_reason"] == "completed", final
        assert len(_rows(port, sid, "session.created")) == 1
        assert len(_rows(port, sid, "message.user")) == 2
        assert svc._counters["resume_started_total"] >= 1
    finally:
        svc.shutdown()


# ---------------------------------------------------------------------------
# 6. GREEN：子会话 awaiting —— child「中断(可续)」→ 续推同一 child（同 task_id）
# ---------------------------------------------------------------------------
def test_await_child_terminal_resumes_interrupted_child_same_task_id():
    port = _ClockPort()
    svc, _summary, child_sid, _tok = _prepare_interrupted(port, executor_id="child")
    try:
        result = await_child_terminal(svc, child_sid, halt=threading.Event(),
                                      name="task", subagent_type="general",
                                      timeout_s=_WAIT_S)
        assert result.get("ok") is True, result
        assert result["content"]["task_id"] == child_sid, "必须续接同一 child（task_id 不变）"
        assert result["content"]["child_session_id"] == child_sid
        assert result["content"]["text"] == "mod17-resumed-done"
        # 不弃子重来：无第二次 session.created；原始消息恰一次。
        assert len(_rows(port, child_sid, "session.created")) == 1
        assert sum(1 for r in _rows(port, child_sid, "message.user")
                   if (r.get("data") or {}).get("text") == _ORIGINAL_TEXT) == 1
        assert len(_rows(port, child_sid, "message.user")) == 2
        _assert_seq_contiguous(port, child_sid)
    finally:
        svc.shutdown()


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
