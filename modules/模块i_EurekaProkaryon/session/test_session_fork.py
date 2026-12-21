"""会话分叉（POST /session/:sid/fork）单元测试。

覆盖：
- shard 级 ``ExecutionService.fork_session``：部分 fork（messageID 边界）/ 全量 fork /
  未知 messageID 拒绝且不建子会话 / 子会话可继续 prompt。
- router 级 ``RouterService.fork_session``：转发路径/body 携带 child session_id、子 meta
  登记（monkeypatch ``_http``，不依赖外部服务）。

纪律：FakeEventPort + 单进程 ExecutionApp；时间墙由 conftest 承担。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from event_port import Envelope  # noqa: E402
from execution import (  # noqa: E402
    EVENT_MODEL_SELECTED,
    ExecutionService,
    _is_child_session,
    _strip_question_for_child,
)
from builtin_tools import TOOL_SPECS  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from ids import SESSION_RE, new_message_id, new_part_id, new_session_id  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402


# ------------------------------------------------------------------ fixture
def _make_runtime(*, steps: int = 1000, step_ms: int = 20) -> SimpleNamespace:
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=2, max_shards=2), manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": str(steps),
        "EUREKA_TURN_STEP_MS": str(step_ms),
        "EUREKA_SSE_HEARTBEAT_MS": "120",
        "EUREKA_SSE_MAX_BACKLOG": "64",
        "EUREKA_INSTANCE_ID": "inst-fork-test",
        "EUREKA_AEP_CONTROL": "1",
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


@pytest.fixture
def runtime():
    rt = _make_runtime()
    try:
        yield rt
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        rt.thread.join(timeout=5)


def _request(rt: SimpleNamespace, method: str, path: str, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"http://{rt.host}:{rt.port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read()
            return int(resp.status), json.loads(raw.decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return int(exc.code), json.loads(raw.decode("utf-8") or "{}")


def _create(rt: SimpleNamespace, session_id=None) -> tuple[int, dict]:
    body = {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}}
    if session_id is not None:
        body["session_id"] = session_id
    return _request(rt, "POST", "/session", body)


def _append(rt: SimpleNamespace, sid: str, token: int, etype: str, data: dict):
    return rt.event_port.append(Envelope(
        aggregate_id=sid, type=etype, data=data, fencing_token=token))


def _seed_pair_history(rt: SimpleNamespace, sid: str, token: int) -> tuple[str, str]:
    """写入两组 user+assistant 历史事件（durable），返回 (第一条 user mid, 第二条 user mid)。"""
    mid1, aid1 = new_message_id(), new_message_id()
    mid2, aid2 = new_message_id(), new_message_id()
    _append(rt, sid, token, "message.user", {
        "message_id": mid1, "role": "user", "text": "first", "parts": [], "delivery": "steer"})
    _append(rt, sid, token, "message.assistant", {
        "message_id": aid1, "role": "assistant", "text": "answer1", "model": "m",
        "usage": {}, "latency_ms": 0, "http_status": 200, "tool_calls": []})
    _append(rt, sid, token, "part.text", {
        "message_id": aid1, "part_id": new_part_id(), "text": "answer1"})
    _append(rt, sid, token, "message.user", {
        "message_id": mid2, "role": "user", "text": "second", "parts": [], "delivery": "steer"})
    _append(rt, sid, token, "message.assistant", {
        "message_id": aid2, "role": "assistant", "text": "answer2", "model": "m",
        "usage": {}, "latency_ms": 0, "http_status": 200, "tool_calls": []})
    _append(rt, sid, token, "part.text", {
        "message_id": aid2, "part_id": new_part_id(), "text": "answer2"})
    return mid1, mid2


def _count_created(rt: SimpleNamespace) -> int:
    rows = rt.event_port.fetch_events(session_id=None, after_seq=-1, limit=100000)
    return sum(1 for row in rows if row.get("type") == "session.created")


def _texts(messages: list[dict]) -> list[str]:
    out: list[str] = []
    for message in messages:
        for part in message.get("parts") or []:
            data = part.get("data") or {}
            text = data.get("text")
            if isinstance(text, str):
                out.append(text)
    return out


# ------------------------------------------------------------------- shard 级
def test_fork_before_message_boundary(runtime):
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _, mid2 = _seed_pair_history(runtime, sid, int(frame["fencing_token"]))

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {"messageID": mid2})
    assert status in (200, 201), payload
    child_id = payload.get("session_id") or payload.get("id")
    assert isinstance(child_id, str) and SESSION_RE.match(child_id)
    assert child_id != sid

    status, history = _request(runtime, "GET", f"/session/{child_id}/message?after_seq=-1&limit=50")
    assert status == 200, history
    messages = history["messages"]
    assert len(messages) == 2, [m.get("role") for m in messages]
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"
    texts = _texts(messages)
    assert "first" in texts
    assert "answer1" in texts
    # 目标消息及其后续一律不得复制。
    assert "second" not in texts
    assert "answer2" not in texts


def test_fork_full_history_matches_parent(runtime):
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    parent_nodes = runtime.service._full_history_nodes(sid)
    assert len(parent_nodes) == 4

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status in (200, 201), payload
    child_id = payload.get("session_id") or payload.get("id")
    assert isinstance(child_id, str) and SESSION_RE.match(child_id)

    status, history = _request(runtime, "GET", f"/session/{child_id}/message?after_seq=-1&limit=50")
    assert status == 200, history
    assert len(history["messages"]) == len(parent_nodes)


def test_fork_unknown_message_id_rejected_without_child(runtime):
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    before = _count_created(runtime)
    unknown_mid = "msg_" + "z" * 24

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork",
                               {"messageID": unknown_mid})
    assert status == 400, payload
    assert payload.get("code") == "EUREKA_BAD_REQUEST"
    details = payload.get("details") or {}
    assert details.get("message_id") == unknown_mid, payload
    assert _count_created(runtime) == before, "拒绝的 fork 不得创建子会话"


def test_fork_round_prefixed_message_id_succeeds(runtime):
    """服务端兼容 `round_<kernel msg id>` 前缀（渲染层回合键）。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _, mid2 = _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    child = new_session_id()

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork",
                               {"messageID": "round_" + mid2, "session_id": child})
    assert status in (200, 201), payload
    assert (payload.get("session_id") or payload.get("id")) == child
    # 取第二条 user 之前的历史：first user + answer1 = 2 条消息。
    assert len(runtime.service._full_history_nodes(child)) == 2
    texts = _texts([m.to_dict() for m in runtime.service._full_history_nodes(child)])
    assert "first" in texts and "answer1" in texts
    assert "second" not in texts


def test_fork_message_id_missing_then_appears(runtime, monkeypatch):
    """目标消息首读未命中、重读命中 → 成功（模拟 durable 落账短窗）。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _, mid2 = _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    child = new_session_id()

    real_fetch = runtime.service._fetch_session_events_full
    calls = {"n": 0}

    def _first_missing_fetch(session_id, *, strict=False):
        calls["n"] += 1
        rows = real_fetch(session_id, strict=strict)
        if calls["n"] == 1:
            return [row for row in rows
                    if (row.get("data") or {}).get("message_id") != mid2]
        return rows

    monkeypatch.setattr(runtime.service, "_fetch_session_events_full", _first_missing_fetch)

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork",
                               {"messageID": mid2, "session_id": child})
    assert status in (200, 201), payload
    assert calls["n"] >= 2, "未命中应触发重读"
    assert len(runtime.service._full_history_nodes(child)) == 2


def test_fork_message_id_never_appears_returns_400(runtime, monkeypatch):
    """连续 3 次重读仍未命中 → 400，details.message_id 正确，且不建子会话。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _, mid2 = _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    child = new_session_id()
    before = _count_created(runtime)

    real_fetch = runtime.service._fetch_session_events_full
    calls = {"n": 0}

    def _always_missing_fetch(session_id, *, strict=False):
        calls["n"] += 1
        rows = real_fetch(session_id, strict=strict)
        return [row for row in rows
                if (row.get("data") or {}).get("message_id") != mid2]

    monkeypatch.setattr(runtime.service, "_fetch_session_events_full", _always_missing_fetch)

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork",
                               {"messageID": mid2, "session_id": child})
    assert status == 400, payload
    details = payload.get("details") or {}
    assert details.get("message_id") == mid2, payload
    assert calls["n"] == 4, ("初始 1 次 + 重读 3 次", calls["n"])
    assert _count_created(runtime) == before, "未命中不得创建子会话"


def test_forked_session_can_continue_prompt(runtime):
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status in (200, 201), payload
    child_id = payload.get("session_id") or payload.get("id")

    status, body = _request(runtime, "POST", f"/session/{child_id}/prompt",
                            {"text": "continue after fork"})
    assert status == 202, body
    assert body.get("state") == "busy"
    new_mid = body.get("message_id")
    assert isinstance(new_mid, str) and new_mid

    status, state = _request(runtime, "GET", f"/session/{child_id}/state")
    assert status == 200
    assert state.get("state") in ("busy", "idle", "terminal")

    rows = runtime.event_port.events_for(child_id)
    assert any(row.get("type") == "message.user"
               and (row.get("data") or {}).get("message_id") == new_mid for row in rows)


def test_fork_renews_child_lease_during_copy(monkeypatch):
    """复制循环必须在 lease 接近过期时续租（防长历史复制期间 lease 过期 → FENCING_STALE）。

    受控构造：包装 ``create_session``，把 fork 新建子会话的 ``lease_expires_at_ms`` 置为
    接近过期（now+500ms；小于续租 margin 5000ms，但仍 > now ⇒ 续租可成功）；用 spy 记录
    ``controller.renew`` 是否被调用。未续租的实现会在第二次 append 时 STALE / 或 spy 为空。
    """
    rt = _make_runtime()
    try:
        sid = new_session_id()
        status, frame = _create(rt, sid)
        assert status == 201
        _seed_pair_history(rt, sid, int(frame["fencing_token"]))

        original_create = rt.service.create_session

        def _create_near_expiry(body):
            status_, created = original_create(body)
            child = rt.service._sessions.get(created.get("session_id"))
            if child is not None:
                child.lease_expires_at_ms = rt.service.port.now_ms() + 500
            return status_, created

        monkeypatch.setattr(rt.service, "create_session", _create_near_expiry)

        renew_calls: list[str] = []
        original_renew = rt.controller.renew

        def _spy_renew(session_id, fencing_token):
            renew_calls.append(session_id)
            return original_renew(session_id, fencing_token)

        monkeypatch.setattr(rt.controller, "renew", _spy_renew)

        # 既有 FakeEventPort.renew 的签名（ttl_ms / 无 shard_id）与 EventPort 抽象契约
        # 不一致（预存问题，不在本叶写面内）；此处本地桥接，使真实 controller.renew 可成功。
        original_port_renew = rt.event_port.renew

        def _compat_renew(*, session_id, executor_id, shard_id, fencing_token):
            return original_port_renew(
                session_id=session_id, executor_id=executor_id,
                fencing_token=fencing_token, ttl_ms=rt.controller.lease_ttl_ms)

        monkeypatch.setattr(rt.event_port, "renew", _compat_renew)

        status, payload = _request(rt, "POST", f"/session/{sid}/fork", {})
        assert status in (200, 201), payload
        child_id = payload.get("session_id") or payload.get("id")
        assert child_id in renew_calls, ("fork 复制路径未续租子会话", renew_calls)

        child = rt.service._sessions[child_id]
        lease = rt.event_port.get_lease(child_id)
        assert lease is not None
        # 续租后 child 的 fencing_token 与随后所有 append 使用的 token 一致。
        assert child.fencing_token == int(lease.fencing_token)
        assert int(payload["fencing_token"]) == child.fencing_token
        rows = rt.event_port.events_for(child_id)
        assert rows
        assert all(int(row["fencing_token"]) == child.fencing_token for row in rows)
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        rt.thread.join(timeout=5)


def test_fork_same_child_id_is_idempotent(runtime):
    """同一显式 child session_id 的重复 fork → 幂等成功返回同一 child，历史不翻倍。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    child = new_session_id()

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {"session_id": child})
    assert status in (200, 201), payload
    assert (payload.get("session_id") or payload.get("id")) == child
    before_events = len(runtime.event_port.events_for(child))
    assert len(runtime.service._full_history_nodes(child)) == 4
    assert before_events > 0

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {"session_id": child})
    assert status in (200, 201), payload
    assert (payload.get("session_id") or payload.get("id")) == child
    assert len(runtime.event_port.events_for(child)) == before_events, "重复 fork 不得追加/翻倍历史"
    assert len(runtime.service._full_history_nodes(child)) == 4


def test_fork_nonresident_same_child_id_is_idempotent(runtime):
    """durable 已存在但进程内非驻留（等价重启）时，重复 fork 仍幂等成功且不双写。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    child = new_session_id()

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {"session_id": child})
    assert status in (200, 201), payload
    before_events = len(runtime.event_port.events_for(child))
    assert len(runtime.service._full_history_nodes(child)) == 4  # 2 user + 2 assistant

    # 模拟重启/非驻留：仅移除内存驻留，durable 事件仍在。
    with runtime.service._lock:
        runtime.service._sessions.pop(child, None)
    assert runtime.service.exists(child) is False

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {"session_id": child})
    assert status in (200, 201), payload
    assert (payload.get("session_id") or payload.get("id")) == child
    assert len(runtime.event_port.events_for(child)) == before_events, "非驻留重复 fork 不得双写"
    assert len(runtime.service._full_history_nodes(child)) == 4


def test_fork_same_child_id_concurrent_is_idempotent(runtime):
    """并发两个线程用同一显式 child id 同时 fork → 都成功返回同一 child，只复制一次。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    child = new_session_id()

    barrier = threading.Barrier(2)
    results: list[tuple[int, dict]] = []

    def _worker():
        barrier.wait()
        results.append(_request(runtime, "POST", f"/session/{sid}/fork",
                                {"session_id": child}))

    threads = [threading.Thread(target=_worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert len(results) == 2, results
    for status, payload in results:
        assert status in (200, 201), payload
        assert (payload.get("session_id") or payload.get("id")) == child

    rows = runtime.event_port.events_for(child)
    assert sum(1 for row in rows if row.get("type") == "session.created") == 1, "并发 fork 只建一次"
    assert len(runtime.service._full_history_nodes(child)) == 4, "并发 fork 不得重复复制"


def test_fork_existing_non_fork_child_rejected(runtime):
    """显式 child id 指向一个非 fork 的已存在会话 → 409（防误传任意会话）。"""
    parent = new_session_id()
    status, frame = _create(runtime, parent)
    assert status == 201
    _seed_pair_history(runtime, parent, int(frame["fencing_token"]))

    other = new_session_id()
    status, _ = _create(runtime, other)
    assert status == 201

    status, payload = _request(runtime, "POST", f"/session/{parent}/fork",
                               {"session_id": other})
    assert status == 409, payload
    assert payload.get("code") == "EUREKA_SESSION_CONFLICT"


def test_fork_existing_failed_child_rejected(monkeypatch):
    """显式 child id 指向 terminal failed 的 fork 子会话 → 409（不伪装成功）。"""
    rt = _make_runtime()
    try:
        sid = new_session_id()
        status, frame = _create(rt, sid)
        assert status == 201
        _seed_pair_history(rt, sid, int(frame["fencing_token"]))
        child = new_session_id()

        original_append = rt.event_port.append
        ctl = {"fail": True, "copy": 0}

        def _flaky_append(env):
            if ctl["fail"] and env.aggregate_id != sid and env.type != "session.created":
                ctl["copy"] += 1
                if ctl["copy"] == 2:
                    raise ExecutionError("EUREKA_NOT_READY", "injected append failure")
            return original_append(env)

        monkeypatch.setattr(rt.service.port, "append", _flaky_append)
        status, _ = _request(rt, "POST", f"/session/{sid}/fork", {"session_id": child})
        assert status == 503
        assert rt.service.state(child).get("state") == "terminal"

        ctl["fail"] = False
        status, payload = _request(rt, "POST", f"/session/{sid}/fork", {"session_id": child})
        assert status == 409, payload
        assert payload.get("code") == "EUREKA_SESSION_CONFLICT"
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        rt.thread.join(timeout=5)


def test_fork_precheck_read_failure_fail_closed(monkeypatch):
    """N1：fork durable 预检读失败必须 fail-closed（503），不得吞错后 201 双写。"""
    rt = _make_runtime()
    try:
        sid = new_session_id()
        status, frame = _create(rt, sid)
        assert status == 201
        _seed_pair_history(rt, sid, int(frame["fencing_token"]))
        child = new_session_id()
        before = _count_created(rt)

        original_precheck = rt.service._existing_created_event
        seen: list[tuple[str, object]] = []

        def _spy_precheck(session_id, *args, **kwargs):
            seen.append((session_id, kwargs.get("strict")))
            return original_precheck(session_id, *args, **kwargs)

        monkeypatch.setattr(rt.service, "_existing_created_event", _spy_precheck)

        original_fetch = rt.event_port.fetch_events
        state = {"raised": False}

        def _flaky_fetch(*, session_id=None, after_seq=-1, after_event_id=None, limit=200):
            # 只对「预检 child 的第一次 fetch」注入失败；其余（父历史 / 后续）放行。
            if session_id == child and not state["raised"]:
                state["raised"] = True
                raise RuntimeError("injected precheck fetch failure")
            return original_fetch(session_id=session_id, after_seq=after_seq,
                                  after_event_id=after_event_id, limit=limit)

        monkeypatch.setattr(rt.service.port, "fetch_events", _flaky_fetch)

        status, payload = _request(rt, "POST", f"/session/{sid}/fork", {"session_id": child})
        assert status == 503, payload
        assert payload.get("code") == "EUREKA_NOT_READY"
        assert _count_created(rt) == before, "预检读失败不得创建子会话（避免 201 双写）"
        assert (child, True) in seen, ("fork 预检未走 strict 分支", seen)
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        rt.thread.join(timeout=5)


def test_fork_copy_failure_terminates_child(monkeypatch):
    """D2：复制中途 append 失败 → 子会话收口为 terminal(failed)，不伪装 idle。"""
    rt = _make_runtime()
    try:
        sid = new_session_id()
        status, frame = _create(rt, sid)
        assert status == 201
        _seed_pair_history(rt, sid, int(frame["fencing_token"]))
        before_sessions = set(rt.service._sessions)

        original_append = rt.event_port.append
        counter = {"copy": 0}

        def _flaky_append(env):
            # 子会话的 session.created 由 create_session 落账（放行）；仅对复制事件注入失败。
            if env.aggregate_id != sid and env.type != "session.created":
                counter["copy"] += 1
                if counter["copy"] == 2:
                    raise ExecutionError("EUREKA_NOT_READY", "injected append failure")
            return original_append(env)

        monkeypatch.setattr(rt.service.port, "append", _flaky_append)

        status, payload = _request(rt, "POST", f"/session/{sid}/fork", {})
        assert status == 503, payload

        new_ids = set(rt.service._sessions) - before_sessions
        assert len(new_ids) == 1, new_ids
        child_id = next(iter(new_ids))
        state = rt.service.state(child_id)
        assert state.get("state") == "terminal", state
        assert state.get("terminal_reason") == "failed"

        types = [row["type"] for row in rt.event_port.events_for(child_id)]
        assert "session.created" in types
        assert any(t in ("message.user", "message.assistant", "part.text") for t in types)
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        rt.thread.join(timeout=5)


def test_fork_read_failure_returns_503_without_child(monkeypatch):
    """D3：strict 读取父历史失败 → 503，且不创建子会话（不静默截断成 201）。"""
    rt = _make_runtime()
    try:
        sid = new_session_id()
        status, frame = _create(rt, sid)
        assert status == 201
        _seed_pair_history(rt, sid, int(frame["fencing_token"]))
        before = _count_created(rt)

        original_fetch = rt.event_port.fetch_events

        def _boom(*, session_id=None, after_seq=-1, after_event_id=None, limit=200):
            if session_id == sid:
                raise RuntimeError("injected fetch failure")
            return original_fetch(session_id=session_id, after_seq=after_seq,
                                  after_event_id=after_event_id, limit=limit)

        monkeypatch.setattr(rt.service.port, "fetch_events", _boom)

        status, payload = _request(rt, "POST", f"/session/{sid}/fork", {})
        assert status == 503, payload
        assert payload.get("code") == "EUREKA_NOT_READY"
        assert _count_created(rt) == before, "读父历史失败不得创建子会话"
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        rt.thread.join(timeout=5)


# -------------------------------------- fork 语义加固（2026-12-11 用户裁决）
def _seq_of(rt: SimpleNamespace, sid: str, etype: str, message_id: str) -> int:
    for row in rt.event_port.events_for(sid):
        if row.get("type") != etype:
            continue
        data = row.get("data") or {}
        if data.get("message_id") == message_id:
            return int(row["seq"])
    raise AssertionError(f"未找到 {etype} / {message_id}")


def test_fork_empty_history_rejected_without_child(runtime):
    """空历史 bare fork → 400 fork target has no copyable history；不得创建 child。"""
    sid = new_session_id()
    status, _frame = _create(runtime, sid)
    assert status == 201
    before = _count_created(runtime)

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status == 400, payload
    assert payload.get("code") == "EUREKA_BAD_REQUEST"
    assert "no copyable history" in str(payload.get("message") or "")
    assert _count_created(runtime) == before, "空历史 fork 不得创建子会话"


def test_fork_first_user_rejected_without_child(runtime):
    """fork 到首条 user（边界之前无内容）→ 400，且不建 child。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    mid1, _ = _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    before = _count_created(runtime)

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork",
                               {"messageID": mid1})
    assert status == 400, payload
    assert _count_created(runtime) == before, "首条 user fork 不得创建子会话"


def test_fork_at_assistant_keeps_prior_context(runtime):
    """assistant 边界 exclusive：复制前序 user，不复制目标 assistant 及其后。

    目标 assistant 的 streaming part 先于 message.assistant 落账；boundary 必须取
    message.assistant 事件 seq，不得取 part 的 min seq，并跳过目标 message_id 的全部行。
    """
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    token = int(frame["fencing_token"])
    mid1, aid1 = new_message_id(), new_message_id()
    mid2, aid2 = new_message_id(), new_message_id()

    _append(runtime, sid, token, "message.user", {
        "message_id": mid1, "role": "user", "text": "first", "parts": [], "delivery": "steer"})
    # 流式顺序：assistant 的 part 先于 message.assistant 落账。
    _append(runtime, sid, token, "part.text", {
        "message_id": aid1, "part_id": new_part_id(), "text": "answer1"})
    _append(runtime, sid, token, "message.assistant", {
        "message_id": aid1, "role": "assistant", "text": "answer1", "model": "m",
        "usage": {}, "latency_ms": 0, "http_status": 200, "tool_calls": []})
    _append(runtime, sid, token, "message.user", {
        "message_id": mid2, "role": "user", "text": "second", "parts": [], "delivery": "steer"})
    _append(runtime, sid, token, "message.assistant", {
        "message_id": aid2, "role": "assistant", "text": "answer2", "model": "m",
        "usage": {}, "latency_ms": 0, "http_status": 200, "tool_calls": []})
    child = new_session_id()

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork",
                               {"messageID": aid1, "session_id": child})
    assert status in (200, 201), payload
    nodes = runtime.service._full_history_nodes(child)
    texts = _texts([m.to_dict() for m in nodes])
    assert "first" in texts
    assert "answer1" not in texts, "目标 assistant 本身不得复制（exclusive）"
    assert "second" not in texts
    sess = runtime.service._get_for_write(child)
    assert sess.metadata.get("fork_boundary_seq") == _seq_of(
        runtime, sid, "message.assistant", aid1), "boundary 必须取 message.assistant 事件 seq"
    assert sess.metadata.get("fork_mode") == "raw"


def test_fork_child_can_fork_again(runtime):
    """child 再 bare fork → 201，复制 child 的全部历史。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status in (200, 201), payload
    child = payload.get("session_id") or payload.get("id")
    assert runtime.service._full_history_nodes(child)

    status, payload2 = _request(runtime, "POST", f"/session/{child}/fork", {})
    assert status in (200, 201), payload2
    grandchild = payload2.get("session_id") or payload2.get("id")
    assert grandchild and grandchild != child
    assert len(runtime.service._full_history_nodes(grandchild)) == \
        len(runtime.service._full_history_nodes(child))


def test_fork_same_child_different_message_conflict(runtime):
    """同 explicit child + 同 messageID → 201 幂等；不同 messageID → 409。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    mid1, mid2 = _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    child = new_session_id()

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork",
                               {"messageID": mid2, "session_id": child})
    assert status in (200, 201), payload

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork",
                               {"messageID": mid2, "session_id": child})
    assert status in (200, 201), payload
    assert (payload.get("session_id") or payload.get("id")) == child

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork",
                               {"messageID": mid1, "session_id": child})
    assert status == 409, payload
    assert payload.get("code") == "EUREKA_SESSION_CONFLICT"


def test_fork_busy_parent_conflict(runtime):
    """父会话 busy → 409，且不创建 child。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    sess = runtime.service._get_for_write(sid)
    with sess.lock:
        sess.state = "busy"
    before = _count_created(runtime)

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status == 409, payload
    assert payload.get("code") == "EUREKA_SESSION_CONFLICT"
    assert _count_created(runtime) == before


def test_fork_compacting_parent_conflict(runtime):
    """父会话 compaction_state==compacting → 409，且不创建 child。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    sess = runtime.service._get_for_write(sid)
    with sess.lock:
        sess.compaction_state = "compacting"
    before = _count_created(runtime)

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status == 409, payload
    assert payload.get("code") == "EUREKA_SESSION_CONFLICT"
    assert _count_created(runtime) == before


def test_fork_lineage_metadata_durable(runtime):
    """fork child 是**根对话分支**：session.created.parentID=None，lineage 由 metadata 承载。

    旧表述引文：「child parentID=parent；metadata 三项；重建（非驻留）后仍成立。」
    改理由（2026-12-11 用户裁决）：fork 是根对话分支、不是委派子会话——kernel parentID
    非空会让 Cherry `classifySessionSource` 判 delegation、`rootRowFromSession` 返回 null，
    fork child 不进左侧 root 列表；且核 `_is_child_session` 会剥离 question 工具。
    故 parentID 必须为空，改为 metadata.fork_parent_session_id 承载父锚。
    """
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _mid1, mid2 = _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    child = new_session_id()

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork",
                               {"messageID": mid2, "session_id": child})
    assert status in (200, 201), payload

    sess = runtime.service._get_for_write(child)
    assert sess.parent_id == "", "fork child 必须是根会话（parent_id 空）"
    assert sess.metadata.get("fork_parent_session_id") == sid
    assert sess.metadata.get("fork_source_message_id") == mid2
    assert sess.metadata.get("fork_boundary_seq") == _seq_of(
        runtime, sid, "message.user", mid2)
    assert sess.metadata.get("fork_mode") == "raw"
    created = next(row for row in runtime.event_port.events_for(child)
                   if row.get("type") == "session.created")
    assert created["data"].get("parentID") is None, "durable session.created.parentID 必须为 None"

    with runtime.service._lock:
        runtime.service._sessions.pop(child, None)
    assert runtime.service.exists(child) is False
    rebuilt = runtime.service._get_for_write(child)
    assert rebuilt.parent_id == ""
    assert rebuilt.metadata.get("fork_parent_session_id") == sid
    assert rebuilt.metadata.get("fork_source_message_id") == mid2
    assert rebuilt.metadata.get("fork_boundary_seq") == _seq_of(
        runtime, sid, "message.user", mid2)
    assert rebuilt.metadata.get("fork_mode") == "raw"


def test_fork_child_state_frame_parent_id_none(runtime):
    """接口读面：fork child 的 state frame parentID 为 None（根会话）。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status in (200, 201), payload
    child = payload.get("session_id") or payload.get("id")

    status, state = _request(runtime, "GET", f"/session/{child}/state")
    assert status == 200, state
    assert state.get("parentID") is None, state
    assert runtime.service.state(child).get("parentID") is None


def test_fork_child_is_not_task_child_session(runtime):
    """fork child 不是 task 子代理：_is_child_session False，question 工具不被剥离。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status in (200, 201), payload
    child = payload.get("session_id") or payload.get("id")

    child_sess = runtime.service._get_for_write(child)
    assert _is_child_session(child_sess) is False, "fork child 不得被判为 task 子会话"
    tools = _strip_question_for_child(child_sess, TOOL_SPECS)
    names = {(spec.get("function") or {}).get("name") for spec in (tools or [])}
    assert "question" in names, "fork 根分支应保留 question 工具"


def test_fork_uses_latest_model_selected(runtime):
    """fork 采用父最新 session.model.selected（含重建后读面一致）。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))
    token = int(frame["fencing_token"])
    _append(runtime, sid, token, EVENT_MODEL_SELECTED, {
        "session_id": sid, "provider": "p2", "model_id": "m2", "variant": None,
        "source": "prompt"})

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status in (200, 201), payload
    child = payload.get("session_id") or payload.get("id")

    sess = runtime.service._get_for_write(child)
    assert sess.model == {"provider": "p2", "model_id": "m2"}

    with runtime.service._lock:
        runtime.service._sessions.pop(child, None)
    rebuilt = runtime.service._get_for_write(child)
    assert rebuilt.model == {"provider": "p2", "model_id": "m2"}


# --------------------------------------- fork durable-only 复制（2026-12-11 生产加固）
_STREAM_NOISE_SUFFIXES = (".delta", ".started", ".ended")


def _is_stream_noise(etype: str) -> bool:
    return str(etype or "").endswith(_STREAM_NOISE_SUFFIXES)


def _seed_streaming_history(rt: SimpleNamespace, sid: str, token: int):
    """流式父会话：大量 reasoning/text 流式帧 + 最终 durable 事件（真实生产形态）。"""
    mid, aid = new_message_id(), new_message_id()
    rp, tp = new_part_id(), new_part_id()
    _append(rt, sid, token, "message.user", {
        "message_id": mid, "role": "user", "text": "stream-user",
        "parts": [], "delivery": "steer"})
    _append(rt, sid, token, "part.reasoning.started", {
        "message_id": aid, "part_id": rp, "type": "reasoning"})
    for index in range(210):
        _append(rt, sid, token, "part.reasoning.delta", {
            "message_id": aid, "part_id": rp, "text": f"r{index}", "index": index})
    _append(rt, sid, token, "part.reasoning.ended", {
        "message_id": aid, "part_id": rp, "type": "reasoning",
        "text": "reasoning-full"})
    _append(rt, sid, token, "part.text.started", {
        "message_id": aid, "part_id": tp, "type": "text"})
    for index in range(5):
        _append(rt, sid, token, "part.text.delta", {
            "message_id": aid, "part_id": tp, "text": f"t{index}", "index": index})
    _append(rt, sid, token, "part.text.ended", {
        "message_id": aid, "part_id": tp, "type": "text", "text": "stream-final-answer"})
    _append(rt, sid, token, "part.text", {
        "message_id": aid, "part_id": new_part_id(), "type": "text",
        "text": "stream-final-answer"})
    _append(rt, sid, token, "message.assistant", {
        "message_id": aid, "role": "assistant", "text": "stream-final-answer",
        "reasoning": "reasoning-full", "model": "m", "usage": {}, "latency_ms": 0,
        "http_status": 200, "tool_calls": []})
    _append(rt, sid, token, "part.reasoning", {
        "message_id": aid, "part_id": new_part_id(), "type": "reasoning",
        "text": "reasoning-full"})
    _append(rt, sid, token, "tool.call", {
        "message_id": aid, "tool_call_id": "call_A", "name": "bash", "arguments": "{}"})
    _append(rt, sid, token, "tool.result", {
        "message_id": aid, "tool_call_id": "call_A", "name": "bash",
        "content": "ok", "ok": True})
    return mid, aid, rp, tp


def test_fork_copies_durable_events_only_not_streaming_frames(runtime):
    """fork 只复制 durable 事件：不复制 *.started / *.delta / *.ended 流式帧。

    旧契约原文（2026-12-11 前）：「_FORK_COPY_TYPES 含 part.text.started/delta/ended 与
    part.reasoning.started/delta/ended，全量复制父会话事件」。
    改理由（2026-12-11 用户裁决）：生产 14k 事件中 12,982 个 reasoning.delta 逐条 append
    致 fork 超过 120s 超时（EUREKA_SHARD_DOWN）；只复制 durable 终态（message.* / part.text /
    part.reasoning / tool.*），流式帧由 message.assistant.data.text 兜底回放。
    """
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    token = int(frame["fencing_token"])
    mid, aid, _rp, _tp = _seed_streaming_history(runtime, sid, token)
    parent_events = runtime.event_port.events_for(sid)
    assert len(parent_events) > 200

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status in (200, 201), payload
    child = payload.get("session_id") or payload.get("id")

    child_events = runtime.event_port.events_for(child)
    child_types = [str(e.get("type") or "") for e in child_events]
    noise = [t for t in child_types if _is_stream_noise(t)]
    assert noise == [], f"child 不得含流式帧: {sorted(set(noise))}"
    for etype in ("message.user", "message.assistant", "part.text",
                  "part.reasoning", "tool.call", "tool.result"):
        assert etype in child_types, f"child 缺 durable 事件 {etype}: {child_types}"
    assert len(child_events) <= 10, (
        f"child 事件数应随 durable 事件数（不随 delta 数）增长: {len(child_events)}")

    # message_id / part_id 重映射；tool_call_id 保持不变以维持 call/result 对齐。
    c_user = next(e for e in child_events if e.get("type") == "message.user")
    c_asst = next(e for e in child_events if e.get("type") == "message.assistant")
    c_text = next(e for e in child_events if e.get("type") == "part.text")
    c_reason = next(e for e in child_events if e.get("type") == "part.reasoning")
    c_call = next(e for e in child_events if e.get("type") == "tool.call")
    c_res = next(e for e in child_events if e.get("type") == "tool.result")
    assert c_user["data"]["message_id"] != mid
    assert c_asst["data"]["message_id"] != aid
    assert c_text["data"]["message_id"] == c_asst["data"]["message_id"]
    assert c_reason["data"]["message_id"] == c_asst["data"]["message_id"]
    assert c_text["data"]["part_id"] != _tp and str(c_text["data"]["part_id"]).startswith("prt_")
    assert c_reason["data"]["part_id"] != _rp
    assert c_call["data"]["tool_call_id"] == "call_A"
    assert c_res["data"]["tool_call_id"] == "call_A"


def _seed_streaming_only_history(rt: SimpleNamespace, sid: str, token: int):
    """只有流式 part 帧、无最终 part.text：全文只在 message.assistant.data.text。"""
    mid, aid, tp = new_message_id(), new_message_id(), new_part_id()
    chunks = ["hello ", "streamed", " assistant"]
    full = "".join(chunks)
    _append(rt, sid, token, "message.user", {
        "message_id": mid, "role": "user", "text": "stream-user",
        "parts": [], "delivery": "steer"})
    _append(rt, sid, token, "part.text.started", {
        "message_id": aid, "part_id": tp, "type": "text"})
    for index, chunk in enumerate(chunks):
        _append(rt, sid, token, "part.text.delta", {
            "message_id": aid, "part_id": tp, "text": chunk, "index": index})
    _append(rt, sid, token, "part.text.ended", {
        "message_id": aid, "part_id": tp, "type": "text", "text": full})
    _append(rt, sid, token, "message.assistant", {
        "message_id": aid, "role": "assistant", "text": full, "model": "m",
        "usage": {}, "latency_ms": 0, "http_status": 200, "tool_calls": []})
    return mid, aid, full


def test_fork_streaming_only_child_model_projection_matches_parent(runtime):
    """只有流式帧的父会话 fork 后，child 模型投影 assistant 文本与父一致（text 兜底）。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    token = int(frame["fencing_token"])
    _mid, _aid, full = _seed_streaming_only_history(runtime, sid, token)

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status in (200, 201), payload
    child = payload.get("session_id") or payload.get("id")

    child_types = [str(e.get("type") or "") for e in runtime.event_port.events_for(child)]
    assert [t for t in child_types if _is_stream_noise(t)] == [], "child 不得含流式帧"
    assert "part.text" not in child_types, "父会话本无最终 part.text，child 也不应凭空复制"

    parent_sess = runtime.service._rebuild_readonly(sid)
    child_sess = runtime.service._get_for_write(child)
    parent_asst = [m["content"] for m in runtime.service._model_messages(parent_sess)
                   if m.get("role") == "assistant"]
    child_asst = [m["content"] for m in runtime.service._model_messages(child_sess)
                  if m.get("role") == "assistant"]
    assert parent_asst == [full], parent_asst
    assert child_asst == parent_asst, (
        f"child 模型投影须与父一致（message.assistant.text 兜底）: {child_asst}")


def test_fork_non_streaming_text_not_duplicated(runtime):
    """非流式（message.assistant + part.text）fork 后不得产生重复 text part。"""
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    _seed_pair_history(runtime, sid, int(frame["fencing_token"]))

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status in (200, 201), payload
    child = payload.get("session_id") or payload.get("id")

    for target in (sid, child):
        nodes = runtime.service._full_history_nodes(target)
        asst = [n for n in nodes if n.role == "assistant"]
        assert len(asst) == 2
        for node in asst:
            text_parts = [p for p in node.parts
                          if p.get("type") == "text"
                          and str((p.get("data") or {}).get("text") or "")]
            assert len(text_parts) == 1, f"text part 不得重复: {node.parts}"
            assert text_parts[0]["data"]["text"] in ("answer1", "answer2")


def test_fork_preserves_message_created_at_ms(runtime, tmp_path):
    """fork 复制应为缺省 ``created_at_ms`` 的 message.* 回填源 appended_at_ms；child rm_message 无逆序。

    2026-12-16 live 复核：生产 ``message.user`` 事件 data 无 ``created_at_ms``、
    ``message.assistant`` 有；fork 后 user 落到 fork 时刻（新 appended_at_ms），assistant
    保留旧时刻 → rm_message 出现 created_at 逆序（child 45/432 处），Cherry 按 createdAt
    排序错位。修复：复制 message.user/assistant 时缺省即回填源行 appended_at_ms（已有有效
    int 不覆盖）。
    """
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    token = int(frame["fencing_token"])
    mid, aid = new_message_id(), new_message_id()
    _append(runtime, sid, token, "message.user", {
        "message_id": mid, "role": "user", "text": None,
        "parts": [{"type": "text", "text": "first-user"}], "delivery": "steer"})
    parent_events = runtime.event_port.events_for(sid)
    user_row = next(r for r in parent_events
                    if r.get("type") == "message.user"
                    and (r.get("data") or {}).get("message_id") == mid)
    t1 = int(user_row["appended_at_ms"])
    t2 = t1 + 5000
    _append(runtime, sid, token, "message.assistant", {
        "message_id": aid, "role": "assistant", "text": "answer",
        "created_at_ms": t2, "model": "m", "usage": {}, "latency_ms": 0,
        "http_status": 200, "tool_calls": []})

    status, payload = _request(runtime, "POST", f"/session/{sid}/fork", {})
    assert status in (200, 201), payload
    child = payload.get("session_id") or payload.get("id")
    child_events = runtime.event_port.events_for(child)
    c_user = next(r for r in child_events if r.get("type") == "message.user")
    c_asst = next(r for r in child_events
                  if r.get("type") == "message.assistant"
                  and (r.get("data") or {}).get("role") == "assistant")
    assert (c_user.get("data") or {}).get("created_at_ms") == t1, (
        f"copied message.user 应回填源 appended_at_ms={t1}: {c_user.get('data')}")
    assert (c_asst.get("data") or {}).get("created_at_ms") == t2, \
        "已有 created_at_ms 不得被覆盖"

    if _MODULE_DIR not in sys.path:
        sys.path.insert(0, _MODULE_DIR)
    from readmodel.projector import ReadModelProjector
    from readmodel.query import ReadModelQuery
    db = str(tmp_path / "fork_ts.db")
    projector = ReadModelProjector(db)
    try:
        counts = projector.apply_many(child_events)
        assert counts["skipped_out_of_order"] == 0, counts
        query = ReadModelQuery(db)
        try:
            rows = query.list_messages(child, after_seq=-1, limit=200)["messages"]
            got = [(m["role"], int(m["created_at_ms"])) for m in rows]
            assert got == [("user", t1), ("assistant", t2)], got
            times = [ts for _, ts in got]
            assert times == sorted(times), f"child rm_message.created_at_ms 不得逆序: {got}"
        finally:
            query.close()
    finally:
        projector.close()


# ------------------------------------------------------------------ router 级
class _FakePool:
    def __init__(self) -> None:
        self.refreshed = 0
        self.dead: set[str] = set()
        self.bound: list[tuple[str, str, str]] = []

    def refresh(self) -> None:
        self.refreshed += 1

    def dead_shards(self) -> set[str]:
        return set(self.dead)

    def alive_shards(self) -> list[str]:
        return ["shard-0"]

    def mark_state(self, session_id: str, state: str) -> None:
        return None

    def bind_session(self, session_id: str, shard_id: str, state: str = "idle") -> None:
        self.bound.append((session_id, shard_id, state))


class _FakePort:
    pass


def test_router_fork_forwards_and_registers_child(monkeypatch):
    pool = _FakePool()
    router = RouterService(pool=pool, port=_FakePort(), config=SimpleNamespace())
    parent_id = new_session_id()
    router._meta[parent_id] = SessionMeta(
        session_id=parent_id, agent="eureka",
        model={"provider": "p", "model_id": "m"},
        created_at_ms=123, shard_id="shard-0")

    captured: list[dict] = []

    def _fake_http(shard_id, method, path, body=None, timeout=8.0):
        captured.append({"shard_id": shard_id, "method": method, "path": path, "body": body})
        child_id = (body or {}).get("session_id")
        return 201, {
            "session_id": child_id,
            "id": child_id,
            "created_at_ms": 456,
            "state": "idle",
            "version": 1,
            "seq": 3,
            "fencing_token": 2,
            "executor_shard_id": "shard-0",
            "title": "p (fork #1)",
            "parentID": None,
            "agent": "eureka",
            "model": {"provider": "p", "model_id": "m"},
            "metadata": {"session_kind": "fork"},
        }

    monkeypatch.setattr(router, "_http", _fake_http)

    status, payload = router.fork_session(parent_id, {"messageID": "msg_x"})

    assert status == 201
    assert len(captured) == 1
    call = captured[0]
    assert call["shard_id"] == "shard-0"
    assert call["method"] == "POST"
    assert call["path"] == f"/session/{parent_id}/fork"
    child_id = call["body"]["session_id"]
    assert isinstance(child_id, str) and SESSION_RE.match(child_id)
    assert call["body"]["messageID"] == "msg_x"

    child_meta = router._meta[child_id]
    assert child_meta.shard_id == "shard-0"
    assert child_meta.agent == "eureka"
    assert child_meta.model == {"provider": "p", "model_id": "m"}
    # fork child 是根对话分支：kernel 返回 parentID=None ⇒ router child meta parent_id 为空。
    assert child_meta.parent_id == "", "fork child 不得登记为委派子会话"
    assert pool.bound and pool.bound[-1][0] == child_id
