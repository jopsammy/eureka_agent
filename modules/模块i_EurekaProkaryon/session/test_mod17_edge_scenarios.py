"""模块17 · 边缘剧本（edge scenarios：嵌套等待 / 重启 / 边界 / 争用 / 竞态）。

依据（唯一契约）
---------------
- `.trae/documents/20261213_模块17_会话状态机四轴reducer设计.md`
  §六-4 suspended≠stalled / §六-8 恢复=事件产生者 / §八 终态判定口径 / §十一；
- `.trae/documents/20261213_模块17_状态机联动点与接线改造.md` §四「路1」；
- `public/schema/session/session_lifecycle.schema.json` 1.0.2。

剧本（全部为「边缘」路径；GREEN 证据 + 等价的账本/内存反事实标注）
----------------------------------------------------------------
ED-1 `task` 嵌套 N 层 suspend → 递归判活（GREEN）。
ED-2 `question` 等待中重启 → 孤儿对账（观察：非 task 豁免，收口为可续中断）。
ED-3 lease 过期「瞬间」边界（expires<=now 收，expires-1 不收）。
ED-4 reasoning+answer 真跑不得被误判 reasoning-only（GREEN 防过宽）。
ED-5 provider 半包 / 断流（真跑 ModelCallError）→ interrupted(resumable=true)。
ED-6 并发 resume 同会话 → 单飞（恰一次续跑，无重复 user / created）。
ED-7 resume 与 interrupt 交叠后状态自洽（不出现自相矛盾帧）。

时间墙：session/conftest.py（单案 ≤30s / 整轮 ≤120s，代码级 os._exit 兜底）。本文件所有
等待均有界：worker.join(timeout≤10s)；无长循环。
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

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from event_port import Envelope  # noqa: E402
from execution import (  # noqa: E402
    ExecutionService,
    LIVENESS_SUSPENDED,
    SUSPEND_KIND_TASK,
    _BUSY,
    _TERMINAL,
)
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelCallError, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_LEASE_TTL_MS = 30000
_WAIT_S = 10.0


class _ClockPort(FakeEventPort):
    """FakeEventPort + 可控时钟（lease 过期用 fake clock 推进，不 sleep）。"""

    def __init__(self) -> None:
        super().__init__()
        self._now = 1_800_000_000_000

    def now_ms(self) -> int:
        return int(self._now)

    def advance(self, delta_ms: int) -> None:
        self._now += int(delta_ms)


class _OkRunner:
    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        return ModelResponse(text="ok", tool_calls=[], usage={"prompt_tokens": 1},
                             latency_ms=1, http_status=200, model="scripted")


class _ReasoningPlusAnswerRunner:
    """reasoning（前缀 distinct）+ 实质答复 → 不得判 reasoning-only。"""

    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        return ModelResponse(text="ANSWER: done", tool_calls=[], usage={"prompt_tokens": 1},
                             latency_ms=1, http_status=200, model="scripted",
                             reasoning="THINKING: planning the steps")


class _MidStreamBreakRunner:
    """真实 turn 中 provider 断流（半包）→ 瞬态可续中断。"""

    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None):
        raise ModelCallError("model_stream_interrupted", "mid-stream break after partial body")


def _make_service(port, runner=None, *, eid: str = "edge", auto_resume: bool = False,
                  extra_env: dict | None = None):
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(port, executor_id=eid, pool=pool, lease_ttl_ms=_LEASE_TTL_MS)
    env = {
        "EUREKA_TURN_STEPS": "1", "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": f"edge-{eid}",
    }
    if extra_env:
        env.update(extra_env)
    config = ExecConfig.from_env(env=env)
    service = ExecutionService(port=port, pool=pool, controller=controller,
                               config=config, runner=runner, auto_resume=auto_resume)
    return service, pool, controller


def _create(service, sid: str, parent: str | None = None):
    body = {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}, "session_id": sid}
    if parent:
        body["parentID"] = parent
    status, frame = service.create_session(body)
    assert status == 201, frame
    return service._sessions[sid]


def _events(port: FakeEventPort, sid: str, etype: str) -> list[dict]:
    return [row for row in port.events_for(sid) if row.get("type") == etype]


def _seed_open_run(port: _ClockPort, controller: AepController, sid: str,
                   text: str = "mid-stream-work", shard: str = "shard_1") -> int:
    lease = controller.acquire(sid, shard)
    token = int(lease.fencing_token)
    for etype, data in (
        ("session.created", {"session_id": sid, "agent": "eureka",
                             "model_provider": "p", "model_id": "m"}),
        ("message.user", {"message_id": f"msg_{sid}", "role": "user", "text": text}),
        ("session.status", {"sessionID": sid, "status": "busy"}),
    ):
        port.append(Envelope(aggregate_id=sid, type=etype, data=data, fencing_token=token))
    return token


def _prepare_interrupted():
    """硬杀残留 → 重启对账 → 「中断(可续)」驻留会话（resumable=True）。"""
    port = _ClockPort()
    sid = new_session_id()
    svc_a, _pool_a, controller_a = _make_service(port, eid="edge-a")
    try:
        shard = svc_a._placement_for(sid) or "shard_1"
        _seed_open_run(port, controller_a, sid, shard=shard)
    finally:
        svc_a.shutdown()
    port.advance(_LEASE_TTL_MS + 1000)
    svc_b, _pool_b, _controller_b = _make_service(port, _OkRunner(), eid="edge-b")
    summary = svc_b.reconcile_startup_orphans(session_ids=[sid])
    assert summary["interrupted"] == 1, summary
    return svc_b, sid


# ===========================================================================
# ED-1 · nested task suspend 递归判活
# ===========================================================================
def test_edge_task_wait_recursion_three_layers_is_exempt():
    """GREEN：g0(susp task)→g1(terminal 但 susp task)→g2(active) 递归回溯到活子叶 → 豁免。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _OkRunner(), eid="edge-rec")
    try:
        g0, g1, g2 = new_session_id(), new_session_id(), new_session_id()
        s0 = _create(svc, g0)
        s1 = _create(svc, g1, g0)
        s2 = _create(svc, g2, g1)
        for s in (s0, s1):
            with s.lock:
                s.liveness_state = LIVENESS_SUSPENDED
                s.suspend_kind = SUSPEND_KIND_TASK
        with s1.lock:
            s1.state = _TERMINAL  # 迫使递归穿过 g1 到 g2
        with s2.lock:
            s2.state = _BUSY
        assert svc._session_in_task_wait(g0) is True, "三层嵌套等待应递归判活"
        assert svc._session_in_task_wait(g1) is True
    finally:
        svc.shutdown()


def test_edge_task_wait_all_descendants_terminal_not_exempt():
    """GREEN：所有子叶终态且自身非 susp task → 不豁免（真孤儿）。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _OkRunner(), eid="edge-rec-neg")
    try:
        g0, g1 = new_session_id(), new_session_id()
        s0 = _create(svc, g0)
        s1 = _create(svc, g1, g0)
        with s0.lock:
            s0.liveness_state = LIVENESS_SUSPENDED
            s0.suspend_kind = SUSPEND_KIND_TASK
        with s1.lock:
            s1.state = _TERMINAL
        assert svc._session_in_task_wait(g0) is False
    finally:
        svc.shutdown()


# ===========================================================================
# ED-2 · question 等待中重启（非 task 豁免 → 可续中断）
# ===========================================================================
def test_edge_question_wait_restart_recovers_as_resumable_interrupted():
    """观察：question 等待中硬重启 → 对账不判 task 豁免，收口 interrupted(resumable=true)。

    这与 task 等待（`tools=["task"]` 豁免）不同：question 的答复是进程内事实，重启后无法
    续接，故按「可续中断」让 P3 重跑并重问——记录当前语义，供主线程确认是否期望。
    """
    port = _ClockPort()
    svc, _pool, controller = _make_service(port, _OkRunner(), eid="edge-q")
    try:
        sid = new_session_id()
        lease = controller.acquire(sid, "shard_1")
        token = int(lease.fencing_token)
        for etype, data in (
            ("session.created", {"session_id": sid, "agent": "eureka"}),
            ("message.user", {"message_id": "msg_q", "role": "user", "text": "ask"}),
            ("session.status", {"sessionID": sid, "status": "busy",
                                "liveness": "suspended", "suspend_kind": "question"}),
        ):
            port.append(Envelope(aggregate_id=sid, type=etype, data=data, fencing_token=token))
        port.advance(_LEASE_TTL_MS + 1000)
        summary = svc.reconcile_startup_orphans(session_ids=[sid])
        assert summary["interrupted"] == 1, summary
        terminals = _events(port, sid, "session.terminal")
        assert len(terminals) == 1, terminals
        data = terminals[0]["data"]
        assert data.get("reason") == "interrupted", data
        assert data.get("resumable") is True, data
        # 对照：task 等待同账本形态会被判 task_wait 豁免（防止本用例成为空断言）。
        exempt_sid = new_session_id()
        lease2 = controller.acquire(exempt_sid, "shard_1")
        tok2 = int(lease2.fencing_token)
        for etype, data in (
            ("session.created", {"session_id": exempt_sid, "agent": "eureka"}),
            ("message.user", {"message_id": "msg_t", "role": "user", "text": "delegate"}),
            ("session.status", {"sessionID": exempt_sid, "status": "busy", "tools": ["task"]}),
        ):
            port.append(Envelope(aggregate_id=exempt_sid, type=etype, data=data, fencing_token=tok2))
        port.advance(_LEASE_TTL_MS + 1000)
        summary2 = svc.reconcile_startup_orphans(session_ids=[exempt_sid])
        assert summary2["sessions"][0].get("skipped") == "task_wait", summary2
    finally:
        svc.shutdown()


# ===========================================================================
# ED-3 · lease 过期「瞬间」边界
# ===========================================================================
def test_edge_lease_expiry_exact_boundary_reclaims():
    """GREEN：now == expires_at_ms（inclusive 边界）→ 无独立证据先 fence；带独立死亡证据才回收可续中断。"""
    port = _ClockPort()
    svc, _pool, controller = _make_service(port, _OkRunner(), eid="edge-lease-eq")
    try:
        sid = new_session_id()
        _create(svc, sid)  # create_session 已持有一份 active lease
        with svc._sessions[sid].lock:
            svc._sessions[sid].state = _BUSY
        lease = controller.lease(sid)
        assert lease is not None
        expires = int(lease.expires_at_ms)
        # K2：lease_expired = fencing 非死亡（module17 policy fence，不写终态）
        fenced = svc.reclaim_expired_leases(now_ms=expires, session_ids=[sid])
        assert fenced["reclaimed"] == 0 and fenced["fenced"] == 1, fenced
        assert _events(port, sid, "session.terminal") == []
        assert svc._sessions[sid].lease_fenced is True
        # 仅独立死亡证据才允许 reclaim（边界仍 inclusive）。
        summary = svc.reclaim_expired_leases(
            now_ms=expires, session_ids=[sid],
            death_evidence={"independent": True, "reason": "process_exit"})
        assert summary["reclaimed"] == 1, summary
        terminals = _events(port, sid, "session.terminal")
        assert len(terminals) == 1 and terminals[0]["data"].get("resumable") is True, terminals
    finally:
        svc.shutdown()


def test_edge_lease_one_ms_before_expiry_not_reclaimed():
    """GREEN：now == expires_at_ms - 1 → 不回收（边界前一毫秒仍归活执行者）。"""
    port = _ClockPort()
    svc, _pool, controller = _make_service(port, _OkRunner(), eid="edge-lease-pre")
    try:
        sid = new_session_id()
        _create(svc, sid)  # create_session 已持有一份 active lease
        with svc._sessions[sid].lock:
            svc._sessions[sid].state = _BUSY
        lease = controller.lease(sid)
        assert lease is not None
        expires = int(lease.expires_at_ms)
        summary = svc.reclaim_expired_leases(now_ms=expires - 1, session_ids=[sid])
        assert summary["reclaimed"] == 0, summary
        assert _events(port, sid, "session.terminal") == []
    finally:
        svc.shutdown()


# ===========================================================================
# ED-4 · reasoning+answer 真跑 → completed（防 reasoning-only 判据过宽）
# ===========================================================================
def test_edge_reasoning_plus_answer_is_completed():
    """GREEN：带 reasoning 但含实质答复 → completed（不得被误判可续中断）。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(port, _ReasoningPlusAnswerRunner(), eid="edge-ro-ok")
    try:
        sid = new_session_id()
        sess = _create(svc, sid)
        status, body = svc.prompt(sid, {"text": "go"})
        assert status == 202, body
        if sess.worker is not None:
            sess.worker.join(timeout=_WAIT_S)
        terminals = _events(port, sid, "session.terminal")
        assert len(terminals) == 1, terminals
        assert terminals[0]["data"].get("reason") == "completed", terminals
    finally:
        svc.shutdown()


# ===========================================================================
# ED-5 · provider 半包 / 断流 → interrupted(resumable=true)（真跑）
# ===========================================================================
def test_edge_provider_midstream_break_is_resumable_interrupted():
    """GREEN：跑真实 turn，chat 抛 model_stream_interrupted → interrupted(resumable=true)。"""
    port = _ClockPort()
    svc, _pool, _controller = _make_service(
        port, _MidStreamBreakRunner(), eid="edge-break",
        extra_env={"EUREKA_MODEL_RETRY_ATTEMPTS": "1", "EUREKA_MODEL_RETRY_BACKOFF_MS": "0,0"})
    try:
        sid = new_session_id()
        sess = _create(svc, sid)
        status, body = svc.prompt(sid, {"text": "go"})
        assert status == 202, body
        if sess.worker is not None:
            sess.worker.join(timeout=_WAIT_S)
        terminals = _events(port, sid, "session.terminal")
        assert len(terminals) == 1, terminals
        data = terminals[0]["data"]
        assert data.get("reason") == "interrupted", data
        assert data.get("resumable") is True, data
        assert data.get("error_code") in (None, ""), data  # 瞬态不带硬失败码
    finally:
        svc.shutdown()


# ===========================================================================
# ED-6 · 并发 resume 同会话 → 单飞（恰一次续跑）
# ===========================================================================
def test_edge_concurrent_resume_same_session_single_start():
    """GREEN：N 线程同时 resume 同一「中断(可续)」会话 → 恰一次 resumed=True，无重复副作用。"""
    svc, sid = _prepare_interrupted()
    try:
        results: list[dict] = []
        lock = threading.Lock()

        def _do():
            out = svc.resume_interrupted_session(sid)
            with lock:
                results.append(out)

        threads = [threading.Thread(target=_do, name=f"resume-{i}") for i in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=_WAIT_S)
        assert all(not t.is_alive() for t in threads), "resume 线程未在时限内收敛"

        resumed = [r for r in results if r.get("resumed") is True]
        assert len(resumed) == 1, results
        # 无重复副作用：原始 user + 恰一条续跑指令；无第二次 created。
        assert len(_events(svc.port, sid, "session.created")) == 1
        assert len(_events(svc.port, sid, "message.user")) == 2
        sess = svc._sessions[sid]
        if sess.worker is not None:
            sess.worker.join(timeout=_WAIT_S)
    finally:
        svc.shutdown()


# ===========================================================================
# ED-7 · resume 与 interrupt 交叠后状态自洽
# ===========================================================================
def _assert_frame_consistent(frame: dict) -> None:
    """不变量：终态⇔有 reason；interrupted⇒resumable 是 bool；非终态不携带终态列。"""
    state = frame["state"]
    reason = frame.get("terminal_reason")
    if state == _TERMINAL:
        assert reason in ("completed", "failed", "interrupted"), frame
        if reason == "interrupted":
            assert isinstance(frame.get("resumable"), bool), frame
    else:
        assert reason is None, frame
        assert frame.get("lifecycle") in ("starting", "running"), frame
    # 禁止 idle + terminal_reason 并存。
    assert not (state == "idle" and reason is not None), frame


def test_edge_resume_then_interrupt_stays_consistent():
    """GREEN：resume 后立刻 interrupt（交叠）→ 帧自洽，无自相矛盾终态/状态。"""
    svc, sid = _prepare_interrupted()
    try:
        resume_out = svc.resume_interrupted_session(sid)
        assert resume_out.get("resumed") is True, resume_out
        try:
            status, body = svc.interrupt(sid, {})
            assert status in (200, 202), body
        except Exception as exc:  # noqa: BLE001 - 已被 worker 抢先收口等竞争可接受
            assert hasattr(exc, "code"), exc
        sess = svc._sessions[sid]
        if sess.worker is not None:
            sess.worker.join(timeout=_WAIT_S)
        # 有界稳定化读：吸收 worker 收口与 interrupt 的良性收敛窗口（≤2s，不 sleep 长循环）。
        deadline = time.monotonic() + 2.0
        frame = svc.state(sid)
        while frame["state"] != _TERMINAL and time.monotonic() < deadline:
            sess = svc._sessions.get(sid)
            if sess is not None and sess.worker is not None:
                sess.worker.join(timeout=0.1)
            time.sleep(0.01)
            frame = svc.state(sid)
        _assert_frame_consistent(frame)
    finally:
        svc.shutdown()


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
