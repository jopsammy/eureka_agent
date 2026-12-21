# -*- coding: utf-8 -*-
"""F702 面-E / S2-后端补测叶：核面「黄」10 条功能语义补测 / 口径对齐。

覆盖（id = `sem_kernel.md` 状态=黄的条目）：
- KRN-023 `GET /aep/leases` HTTP 行为（受理 / 序列化 / 键面）。
- KRN-033 prompt `delivery` 非法枚举 -> 400（text/parts 互斥已有测）。
- KRN-049 interrupt holder-lease 校验：holder 缺失 / token 不符 / 非 active 均 409
  SHARD_DOWN（不静默成功）；有效 holder 才 202。
- KRN-057 reclaim 失败（takeover_failed / idle_append_failed）**不得中止在飞回合**
  （halt/cancel 不置位、状态保持 busy）。
- KRN-059 淘汰后读面账本回落 `_rebuild_readonly`（不取 lease、不落缓存、不伪造存在）。
- KRN-061 shutdown 收口（置 halt/cancel、回收 worker）。
- KRN-091 `aep_control` 关闭态 `/aep/*` -> 404（不暴露管理面）。
- KRN-112 `discover_shard_sessions`：发现未知会话并入元表 + bind；strict 失败显式
  TX_UNAVAILABLE（不静默窄化）。
- KRN-116 全局订阅轮询单轮刷新 + 去重（`_refresh_global_round` / `_append_global`）。
- KRN-124 prewarm 就绪闸门（disabled / strict 未就绪 incomplete / 有界等待 / healthz 块）。

只读产品行为；不改产品代码。红先证：每个判据含消融/反事实臂。
进程内 FakeEventPort + 临时端口（127.0.0.1:0）；不连外部核/桥、不跑 dev。

跑法（仓库根）：
    python -m pytest "modules/模块i_EurekaProkaryon/session/test_f702_yellow_kernel_semantics.py" -q
"""

from __future__ import annotations

import asyncio
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from types import SimpleNamespace
from unittest import mock

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, _AEP_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from event_port import Envelope  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from ids import new_session_id  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from router import RouterService, TxnError  # noqa: E402


# --------------------------------------------------------------------- harness
def _make_runtime(*, steps: int = 1000, step_ms: int = 20, aep_control: bool = True):
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=2, max_shards=2),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": str(steps),
        "EUREKA_TURN_STEP_MS": str(step_ms),
        "EUREKA_SSE_HEARTBEAT_MS": "120",
        "EUREKA_SSE_MAX_BACKLOG": "64",
        "EUREKA_INSTANCE_ID": "inst-f702-yellow",
        "EUREKA_AEP_CONTROL": "1" if aep_control else "0",
    })
    service = ExecutionService(port=event_port, pool=pool, controller=controller, config=config)
    app = ExecutionApp(service=service, controller=controller, pool=pool, config=config)
    server = make_server(app, "127.0.0.1", 0)
    config.port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    return SimpleNamespace(host="127.0.0.1", port=config.port, app=app, service=service,
                           event_port=event_port, pool=pool, controller=controller,
                           config=config, server=server, thread=thread)


@contextmanager
def _runtime(**kw):
    rt = _make_runtime(**kw)
    try:
        yield rt
    finally:
        try:
            rt.app.stop()
        finally:
            rt.server.shutdown()
            rt.server.server_close()
            rt.thread.join(timeout=5)


def _request(rt, method: str, path: str, body=None):
    data = None if body is None else __import__("json").dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"http://{rt.host}:{rt.port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read()
            return int(resp.status), __import__("json").loads(raw.decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return int(exc.code), __import__("json").loads(raw.decode("utf-8") or "{}")


def _create(rt, sid=None, agent="eureka"):
    body = {"agent": agent, "model": {"provider": "p", "model_id": "m"}}
    if sid is not None:
        body["session_id"] = sid
    return _request(rt, "POST", "/session", body)


def _wait(predicate, timeout: float = 3.0, interval: float = 0.01):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


# ================================================================ KRN-023
def test_krn023_aep_leases_http_behavior():
    """`GET /aep/leases` 返回租约数组（LeaseView.to_dict 键面），会话在建即持 lease。"""
    with _runtime(aep_control=True) as rt:
        sid = new_session_id()
        st, _ = _create(rt, sid)
        assert st == 201
        st, body = _request(rt, "GET", "/aep/leases")
        assert st == 200 and isinstance(body, list) and body
        row = body[0]
        assert {"session_id", "executor_id", "shard_id", "fencing_token", "state",
                "acquired_at_ms", "expires_at_ms", "updated_at_ms"} <= set(row)

    # 消融臂：aep_control 关闭 -> 管理面 404（证明路由可达性依赖开关）。
    with _runtime(aep_control=False) as rt2:
        st2, body2 = _request(rt2, "GET", "/aep/leases")
        assert st2 == 404 and body2["code"] == "EUREKA_SESSION_NOT_FOUND"


# ================================================================ KRN-033
def test_krn033_prompt_delivery_enum_rejected():
    """`delivery` 只接受 steer|queue；非法值 400 且 details.field=delivery。"""
    with _runtime(steps=1, step_ms=5) as rt:
        sid = new_session_id()
        _create(rt, sid)
        st, body = _request(rt, "POST", f"/session/{sid}/prompt",
                            {"text": "hi", "delivery": "bogus"})
        assert st == 400 and body["code"] == "EUREKA_BAD_REQUEST"
        assert (body.get("details") or {}).get("field") == "delivery"

        # 反事实：合法 delivery 被受理（202），证明 400 来自枚举校验而非其它拒绝。
        st2, _ = _request(rt, "POST", f"/session/{sid}/prompt",
                          {"text": "hi", "delivery": "steer"})
        assert st2 == 202


# ================================================================ KRN-049
def test_krn049_interrupt_holder_lease_validation():
    """holder 缺失 / token 不符 / 非 active -> 409 SHARD_DOWN；有效 holder -> 202。"""
    with _runtime(steps=1000, step_ms=20) as rt:
        sid = new_session_id()
        _create(rt, sid)
        st, _ = _request(rt, "POST", f"/session/{sid}/prompt",
                         {"text": "go", "delivery": "steer"})
        assert st == 202
        assert _wait(lambda: rt.service.state(sid)["state"] == "busy")
        real = rt.controller.lease(sid)
        assert real is not None

        # holder 缺失
        with mock.patch.object(rt.controller, "lease", lambda _sid: None):
            st, body = _request(rt, "POST", f"/session/{sid}/interrupt", {})
        assert st == 409 and body["code"] == "EUREKA_SHARD_DOWN"

        # token 不符
        wrong = SimpleNamespace(fencing_token=real.fencing_token + 1, state="active",
                                shard_id=real.shard_id)
        with mock.patch.object(rt.controller, "lease", lambda _sid: wrong):
            st, body = _request(rt, "POST", f"/session/{sid}/interrupt", {})
        assert st == 409 and body["code"] == "EUREKA_SHARD_DOWN"

        # 非 active（released）
        released = SimpleNamespace(fencing_token=real.fencing_token, state="released",
                                   shard_id=real.shard_id)
        with mock.patch.object(rt.controller, "lease", lambda _sid: released):
            st, body = _request(rt, "POST", f"/session/{sid}/interrupt", {})
        assert st == 409 and body["code"] == "EUREKA_SHARD_DOWN"

        # 反事实：三次 409 均不得静默成功——会话仍 busy。
        assert rt.service.state(sid)["state"] == "busy"

        # 复原有效 holder -> 202 受理。
        st, body = _request(rt, "POST", f"/session/{sid}/interrupt", {})
        assert st == 202 and body.get("terminal_pending") is True


# ================================================================ KRN-057
def test_krn057_reclaim_failure_does_not_abort_inflight():
    """reclaim 接管失败 / 终态落账失败 -> 不改状态、不中止在飞回合（halt 不置位）。"""
    with _runtime(steps=1000, step_ms=20) as rt:
        sid = new_session_id()
        _create(rt, sid)
        _request(rt, "POST", f"/session/{sid}/prompt", {"text": "go", "delivery": "steer"})
        assert _wait(lambda: rt.service.state(sid)["state"] == "busy")
        svc = rt.service
        sess = svc._sessions[sid]

        # takeover_failed：lease 过期（None）但 acquire 抛错。
        def _takeover_boom(*_a, **_k):
            raise RuntimeError("takeover busy")

        with mock.patch.object(rt.controller, "lease", lambda _sid: None), \
             mock.patch.object(rt.controller, "acquire", _takeover_boom):
            summary = svc.reclaim_expired_leases(
                session_ids=[sid],
                death_evidence={"independent": True, "reason": "process_exit"})
        assert summary["reclaimed"] == 0 and summary.get("errors")
        assert sess.state == "busy"
        assert not sess.halt.is_set() and not sess.cancel_event.is_set()

        # terminal_append_failed：acquire 成功但 durable 终态落账抛非终态错误。
        fake_lease = SimpleNamespace(fencing_token=int(sess.fencing_token) + 1,
                                     expires_at_ms=svc.port.now_ms() + 60_000,
                                     executor_id="exec", shard_id=sess.shard_id)

        def _terminal_boom(**_kwargs):
            raise RuntimeError("terminal down")

        with mock.patch.object(rt.controller, "lease", lambda _sid: None), \
             mock.patch.object(rt.controller, "acquire", lambda *a, **k: fake_lease), \
             mock.patch.object(svc.port, "request_terminal", _terminal_boom):
            summary2 = svc.reclaim_expired_leases(
                session_ids=[sid],
                death_evidence={"independent": True, "reason": "process_exit"})
        assert summary2["reclaimed"] == 0 and summary2.get("errors")
        assert sess.state == "busy"
        assert not sess.halt.is_set() and not sess.cancel_event.is_set()

        # 消融臂（红先证）：把 _reclaim_locked 换成「先 halt 再失败」的旧式实现，
        # 判据（失败不得中止回合）必红；复原真实实现后保持绿。
        def _buggy_reclaim_locked(sess_, _lease, _now):
            sess_.halt.set()
            sess_.cancel_event.set()
            return {"session_id": sess_.session_id, "reclaimed": False, "error": "buggy"}

        with mock.patch.object(rt.controller, "lease", lambda _sid: None), \
             mock.patch.object(svc, "_reclaim_locked", _buggy_reclaim_locked):
            svc.reclaim_expired_leases(
                session_ids=[sid],
                death_evidence={"independent": True, "reason": "process_exit"})
        assert sess.halt.is_set(), "消融臂应触发 halt（证明判据能红）"
        sess.halt.clear()
        sess.cancel_event.clear()


# ================================================================ KRN-059
def test_krn059_eviction_read_fallback_rebuilds_from_ledger():
    """淘汰后读面从 durable 账本只读重建（不落缓存、不伪造存在）。"""
    with _runtime(steps=1, step_ms=5) as rt:
        sid = new_session_id()
        _create(rt, sid)
        _request(rt, "POST", f"/session/{sid}/prompt", {"text": "hi", "delivery": "steer"})
        assert _wait(lambda: rt.service.state(sid)["state"] in ("idle", "terminal"))
        svc = rt.service
        assert sid in svc._sessions
        del svc._sessions[sid]

        frame = svc.state(sid)
        assert frame["session_id"] == sid
        assert sid not in svc._sessions, "读面重建不得回写缓存（保持有界）"
        msgs = svc.messages(sid, -1, 50)
        assert msgs["session_id"] == sid and msgs["messages"]
        assert int(svc._counters["sessions_rebuilt_total"]) >= 1

        # 未知会话：不伪造存在。
        with pytest.raises(ExecutionError) as ei:
            svc.state("ses_does_not_exist")
        assert ei.value.code == "EUREKA_SESSION_NOT_FOUND"

        # 消融臂：账本读空 -> 重建失败 -> 仍如实 404（证明重建依赖 durable 账本）。
        with mock.patch.object(rt.event_port, "fetch_events", lambda **_k: []):
            with pytest.raises(ExecutionError) as ei2:
                svc.state(sid)
        assert ei2.value.code == "EUREKA_SESSION_NOT_FOUND"


# ================================================================ KRN-061
def test_krn061_shutdown_sets_halt_and_joins_workers():
    """shutdown：置 _closing、对所有会话置 halt/cancel、回收 worker。"""
    with _runtime(steps=1000, step_ms=20) as rt:
        sid = new_session_id()
        _create(rt, sid)
        _request(rt, "POST", f"/session/{sid}/prompt", {"text": "go", "delivery": "steer"})
        assert _wait(lambda: rt.service.state(sid)["state"] == "busy")
        sess = rt.service._sessions[sid]
        assert sess.worker is not None and sess.worker.is_alive()
        assert not sess.halt.is_set(), "shutdown 前不应置 halt（判据有意义）"

        rt.service.shutdown()
        assert rt.service._closing is True
        assert sess.halt.is_set() and sess.cancel_event.is_set()
        assert not sess.worker.is_alive(), "shutdown 应回收 worker"

    # 消融臂：shutdown 换成 no-op -> halt 不置位、worker 仍活（判据翻转）。
    with _runtime(steps=1000, step_ms=20) as rt2:
        sid2 = new_session_id()
        _create(rt2, sid2)
        _request(rt2, "POST", f"/session/{sid2}/prompt", {"text": "go", "delivery": "steer"})
        assert _wait(lambda: rt2.service.state(sid2)["state"] == "busy")
        sess2 = rt2.service._sessions[sid2]
        with mock.patch.object(ExecutionService, "shutdown", lambda _self: None):
            rt2.service.shutdown()
        assert not sess2.halt.is_set(), "消融臂：no-op shutdown 不得置 halt"
        sess2.halt.set()  # 让 finally 的 app.stop 能尽快收口


# ================================================================ KRN-091
def test_krn091_aep_control_off_returns_404():
    """aep_control 关闭时 `/aep/*` -> 404 EUREKA_SESSION_NOT_FOUND（不暴露管理面）。"""
    with _runtime(aep_control=False) as rt:
        st, body = _request(rt, "GET", "/aep/scale-events")
        assert st == 404 and body["code"] == "EUREKA_SESSION_NOT_FOUND"
    # 反事实：开启态可达（200），证明 404 来自开关而非路由缺失。
    with _runtime(aep_control=True) as rt2:
        st2, _ = _request(rt2, "GET", "/aep/scale-events")
        assert st2 == 200


# ================================================================ KRN-112
class _DiscPool:
    def __init__(self):
        self.bound: list[tuple] = []

    def alive_shards(self):
        return ["shard-1"]

    def shard_port(self, _shard_id):
        return 1234

    def bind_session(self, session_id, shard_id, state="idle"):
        self.bound.append((session_id, shard_id, state))

    def mark_dead(self, _shard_id):
        pass


def test_krn112_discover_shard_sessions_merges_and_strict_fails():
    """发现未知会话并入元表 + bind；重复发现 0；strict 失败显式 TX_UNAVAILABLE。"""
    cfg = ExecConfig.from_env(env={"EUREKA_INSTANCE_ID": "inst-disc"})
    pool = _DiscPool()
    router = RouterService(pool=pool, port=FakeEventPort(), config=cfg)
    payload = {"sessions": [{"session_id": "ses_disc", "agent": "eureka", "state": "idle",
                             "version": 0, "seq": 0, "created_at_ms": 1,
                             "updated_at_ms": 1}],
               "next_cursor": None}
    with mock.patch.object(router, "_http", lambda *a, **k: (200, payload)):
        n = router.discover_shard_sessions(force=True)
    assert n == 1 and "ses_disc" in router._meta
    assert router._meta["ses_disc"].shard_id == "shard-1"
    assert pool.bound and pool.bound[0][0] == "ses_disc"

    # 反事实/幂等：同会话再次发现 -> 0（已登记不重复）。
    with mock.patch.object(router, "_http", lambda *a, **k: (200, payload)):
        assert router.discover_shard_sessions(force=True) == 0

    # strict：分片读失败必须显式失败（不得用不完整树静默窄化）。
    with mock.patch.object(router, "_http", lambda *a, **k: (500, {})):
        with pytest.raises(TxnError) as ei:
            router.discover_shard_sessions(force=True, strict=True)
    assert ei.value.code == "TX_UNAVAILABLE"


# ================================================================ KRN-116
def test_krn116_global_refresh_round_and_dedup():
    """全局订阅单轮刷新：按会话游标取新行入缓冲；重复轮次去重；无事件不入缓冲。"""
    port = FakeEventPort()
    sid = "ses_global"
    lease = port.acquire(session_id=sid, executor_id="e", shard_id="s1", ttl_ms=300000)
    port.append(Envelope(aggregate_id=sid, type="session.created",
                         data={"agent": "eureka", "model_provider": "p", "model_id": "m"},
                         fencing_token=lease.fencing_token))
    port.append(Envelope(aggregate_id=sid, type="message.user",
                         data={"message_id": "m1", "text": "hi"},
                         fencing_token=lease.fencing_token))
    cfg = ExecConfig.from_env(env={"EUREKA_INSTANCE_ID": "inst-global"})
    router = RouterService(pool=None, port=port, config=cfg)

    router._refresh_global_round([sid])
    assert router._global_buffer.get(sid)
    assert int(router._global_cursor.get(sid, -1)) >= 1
    stats = router.global_subscription_stats()
    assert stats["refresh_rounds"] == 1 and stats["upstream_fetches"] >= 1

    before = len(router._global_buffer[sid])
    router._refresh_global_round([sid])  # 无新行
    assert len(router._global_buffer[sid]) == before, "重复轮次不得重复入缓冲"
    assert router.global_subscription_stats()["refresh_rounds"] == 2

    # 反事实：无事件会话 -> 不产生缓冲（证明刷新按真实事件驱动，不伪造）。
    router._refresh_global_round(["ses_empty"])
    assert "ses_empty" not in router._global_buffer


# ================================================================ KRN-124
def _reset_prewarm(ua) -> None:
    with ua._PREWARM_LOCK:
        ua._PREWARM_STATE.update(status="idle", complete=False, incomplete=False,
                                 started_at_ms=0, finished_at_ms=0, elapsed_ms=0.0,
                                 profiles={}, errors=[])
    ua._PREWARM_DONE.clear()


def test_krn124_prewarm_ready_gate():
    """prewarm disabled 直达 complete；strict 未就绪 -> incomplete（不构造 client）；
    wait_prewarm_ready 有界且 ready 恒 True；healthz 块读回 prewarm_incomplete。"""
    import 模块0_核适配层.u0_kernel_adapter as ua

    _reset_prewarm(ua)
    try:
        with mock.patch.dict(os.environ, {"EUREKA_PREWARM_DISABLE": "1"}):
            asyncio.run(ua.prewarm())
        st = ua.prewarm_state()
        assert st["status"] == "disabled" and st["complete"] is True
        w = ua.wait_prewarm_ready(0)
        assert w["ready"] is True and w["complete"] is True
    finally:
        _reset_prewarm(ua)

    async def _not_ready():
        raise ua.KernelConnectionError("strict kernel down")

    with mock.patch.object(ua, "_is_strict_backend", lambda: True), \
         mock.patch.object(ua, "_ensure_strict_ready", _not_ready):
        asyncio.run(ua.prewarm())
    st = ua.prewarm_state()
    assert st["status"] == "incomplete" and st["complete"] is False
    assert any("strict_not_ready" in e for e in st["errors"])
    block = ua.prewarm_healthz_block()
    assert block["prewarm_incomplete"] is True
    w = ua.wait_prewarm_ready(0)
    assert w["ready"] is True and w["complete"] is False and w["prewarm_incomplete"] is True

    # 消融臂：直接置 complete -> healthz 块 prewarm_incomplete 翻转（证明块读状态）。
    _reset_prewarm(ua)
    with ua._PREWARM_LOCK:
        ua._PREWARM_STATE.update(status="complete", complete=True, incomplete=False)
    ua._PREWARM_DONE.set()
    assert ua.prewarm_healthz_block()["prewarm_incomplete"] is False
    _reset_prewarm(ua)
