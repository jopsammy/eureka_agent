"""执行面单测 + 真实链路 e2e。

单元层（FakeEventPort）：创建 / prompt / interrupt / 终态 / 无 post-terminal / 状态帧 /
错误码 / SSE / healthz / 启动守卫。
e2e 层（真实 gateway + 真进程分片）：roundtrip / 真实 pid / kill 一分为二隔离 / token 轮换。

时间墙：conftest.py（单例 ≤30s、整轮 ≤120s，代码级 Timer + os._exit）。
"""

from __future__ import annotations

import http.client
import json
import os
import sys
import threading
import time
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
from e2e_harness import (http as e2e_http, pid_alive, start_exec, start_gateway,  # noqa: E402
                         stop_exec, temp_db, wait as e2e_wait)
from errors import EventPlaneUnavailable, ExecutionError  # noqa: E402
from event_port import Envelope, load_event_port  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from guards import assert_no_local_sqlite_write, scan_for_sqlite_write_handles  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from ids import new_interrupt_id, new_message_id, new_session_id  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from router import RouterService  # noqa: E402


# ============================================================ 单元层（fake）
def _make_runtime(*, steps: int = 1000, step_ms: int = 20, heartbeat_ms: int = 120) -> SimpleNamespace:
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=2, max_shards=2), manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": str(steps),
        "EUREKA_TURN_STEP_MS": str(step_ms),
        "EUREKA_SSE_HEARTBEAT_MS": str(heartbeat_ms),
        "EUREKA_SSE_MAX_BACKLOG": "64",
        "EUREKA_INSTANCE_ID": "inst-test",
        "EUREKA_AEP_CONTROL": "1",
    })
    service = ExecutionService(port=event_port, pool=pool, controller=controller, config=config)
    app = ExecutionApp(service=service, controller=controller, pool=pool, config=config)
    server = make_server(app, "127.0.0.1", 0)
    config.port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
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


@pytest.fixture
def short_runtime():
    rt = _make_runtime(steps=1, step_ms=5)
    try:
        yield rt
    finally:
        rt.app.stop()
        rt.server.shutdown()
        rt.server.server_close()
        rt.thread.join(timeout=5)


def _request(rt: SimpleNamespace, method: str, path: str, body=None, headers=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    merged = {"Content-Type": "application/json; charset=utf-8"}
    merged.update(headers or {})
    req = urllib.request.Request(f"http://{rt.host}:{rt.port}{path}", data=data,
                                 method=method, headers=merged)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read()
            return int(resp.status), json.loads(raw.decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return int(exc.code), json.loads(raw.decode("utf-8") or "{}")


def _create(rt, session_id=None, agent="eureka", model=None):
    body = {"agent": agent, "model": model or {"provider": "p", "model_id": "m"}}
    if session_id is not None:
        body["session_id"] = session_id
    return _request(rt, "POST", "/session", body)


def _wait(predicate, timeout: float = 2.0, interval: float = 0.01):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


def test_create_session_and_idempotent_replay(runtime):
    sid = new_session_id()
    status, frame = _create(runtime, sid)
    assert status == 201
    assert frame["session_id"] == sid
    assert frame["state"] == "idle"
    assert frame["version"] == 0
    assert frame["seq"] == 0, "session.created 必须已被账本分配 seq=0"
    assert frame["fencing_token"] >= 1
    assert frame["executor_shard_id"] is None

    status, replay = _create(runtime, sid)
    assert status == 200
    assert replay["fencing_token"] == frame["fencing_token"]

    status, conflict = _create(runtime, sid, model={"provider": "p", "model_id": "OTHER"})
    assert status == 409
    assert conflict["code"] == "EUREKA_SESSION_CONFLICT"

    # f45 P6 规格：缺 agent 缺省为 eureka → 201（不再 400）；出生帧读面带 agent。
    status, defaulted = _request(runtime, "POST", "/session", {"model": {"provider": "p", "model_id": "m"}})
    assert status == 201, "缺 agent 必须缺省 eureka → 201（f45 P6）"
    assert defaulted["agent"] == "eureka", "缺 agent 时出生帧 agent 应为 eureka"


def test_create_session_projects_metadata_parent_cherry_id(runtime):
    """FIX（2026-11-18）：治理 spawn 的 metadata.parentCherryId 随核 session 持久化——
    session.created.info.metadata / creation_frame / state 读面均可获取；白名单不投影内部键。"""
    sid = new_session_id()
    status, frame = _request(runtime, "POST", "/session", {
        "agent": "Homura",
        "model": {"provider": "p", "model_id": "m"},
        "session_id": sid,
        "metadata": {"parentCherryId": "session_root_1", "secret_internal": "drop"},
    })
    assert status == 201
    assert frame["metadata"] == {"parentCherryId": "session_root_1"}, (
        "creation_frame 只投影安全白名单 metadata；实际=%r" % (frame.get("metadata"),))

    created = [row for row in runtime.event_port.events_for(sid) if row["type"] == "session.created"][0]
    info = created["data"]["info"]
    assert info["metadata"] == {"parentCherryId": "session_root_1"}
    assert info["parentID"] is None, "非 kernel parentID 不得伪造"

    status, state = _request(runtime, "GET", f"/session/{sid}/state")
    assert status == 200
    assert state["metadata"] == {"parentCherryId": "session_root_1"}


def test_prompt_produces_events_and_busy_state(runtime):
    sid = new_session_id()
    _create(runtime, sid)
    mid = new_message_id()
    status, body = _request(runtime, "POST", f"/session/{sid}/prompt",
                            {"message_id": mid, "text": "hi", "delivery": "steer"})
    assert status == 202
    assert body["state"] == "busy"
    assert body["version"] == 1
    assert body["admitted_seq"] == 1, "session.created 占 seq=0，message.user = seq=1"

    # P11：多了一条 `session.status(busy)`，故"≥3 条"不再等价于"已出现 delta"——
    # 直接等目标事实出现（等待对象不变，未放宽任何断言）。
    assert _wait(lambda: any(row["type"] == "part.text.delta"
                             for row in runtime.event_port.events_for(sid)))
    types = [row["type"] for row in runtime.event_port.events_for(sid)]
    assert types[0] == "session.created"
    assert "message.user" in types
    assert "session.status" in types
    assert "part.text.delta" in types

    status, state = _request(runtime, "GET", f"/session/{sid}/state")
    assert status == 200
    assert state["state"] == "busy"
    assert state["seq"] >= 1
    assert state["executor_shard_id"] is not None
    assert state["executor_pid"] == os.getpid()

    status, messages = _request(runtime, "GET", f"/session/{sid}/message?after_seq=-1&limit=50")
    assert status == 200
    assert messages["messages"], "messages 投影为空"
    assert messages["messages"][0]["role"] == "user"

    status, replay = _request(runtime, "POST", f"/session/{sid}/prompt",
                              {"message_id": mid, "text": "hi", "delivery": "steer"})
    assert status == 200
    assert replay["admitted_seq"] == body["admitted_seq"]
    user_messages = [row for row in runtime.event_port.events_for(sid) if row["type"] == "message.user"]
    assert len(user_messages) == 1, "幂等重放不得重复入队"


def test_interrupt_stops_emitting_facts(runtime):
    sid = new_session_id()
    _create(runtime, sid)
    _request(runtime, "POST", f"/session/{sid}/prompt", {"text": "run"})
    assert _wait(lambda: len(runtime.event_port.events_for(sid)) >= 2)

    status, receipt = _request(runtime, "POST", f"/session/{sid}/interrupt",
                               {"interrupt_id": new_interrupt_id(), "reason": "user"})
    assert status == 202
    assert receipt["state_at_accept"] == "busy"
    assert receipt["terminal_pending"] is True
    t0 = receipt["accepted_at_ms"]

    time.sleep(0.15)
    rows = runtime.event_port.events_for(sid)
    after_t0_facts = [row for row in rows
                      if row["type"] != "session.terminal" and row["appended_at_ms"] > t0]
    assert after_t0_facts == [], f"interrupt 后仍有执行事实: {after_t0_facts}"

    terminals = [row for row in rows if row["type"] == "session.terminal"]
    assert len(terminals) == 1
    assert terminals[0]["data"]["reason"] == "interrupted"

    status, state = _request(runtime, "GET", f"/session/{sid}/state")
    assert status == 200
    assert state["state"] == "terminal"
    assert state["terminal_reason"] == "interrupted"
    assert state["version"] == 2
    assert state["seq"] == terminals[0]["seq"]


def test_interrupt_cascade_failure_writes_failed_terminal(runtime):
    """TX4-EXEC：内部 cascade 失败可携带 terminal_reason=failed + error_code。

    terminal 仍由 executor（本服务）唯一写；外部只能指定**语义**，不能绕过写路径。
    """
    sid = new_session_id()
    _create(runtime, sid)
    _request(runtime, "POST", f"/session/{sid}/prompt", {"text": "run"})
    assert _wait(lambda: len(runtime.event_port.events_for(sid)) >= 2)

    status, receipt = _request(
        runtime,
        "POST",
        f"/session/{sid}/interrupt",
        {
            "interrupt_id": new_interrupt_id(),
            "terminal_reason": "failed",
            "error_code": "TX_CASCADE_CHILD_FAILED",
            "error_details": {"cause": "cascade_child_failed"},
        },
    )
    assert status == 202
    assert receipt["terminal_reason"] == "failed"
    terminals = [row for row in runtime.event_port.events_for(sid)
                 if row["type"] == "session.terminal"]
    assert len(terminals) == 1
    data = terminals[0]["data"]
    assert data["reason"] == "failed"
    assert data["error_code"] == "TX_CASCADE_CHILD_FAILED"
    assert data["error_details"] == {"cause": "cascade_child_failed"}


def test_interrupt_rejects_invalid_terminal_reason(runtime):
    sid = new_session_id()
    _create(runtime, sid)
    status, payload = _request(runtime, "POST", f"/session/{sid}/interrupt",
                               {"terminal_reason": "exploded"})
    assert status == 400
    assert payload["code"] == "EUREKA_BAD_REQUEST"
    assert runtime.event_port.terminal_count(sid) == 0

    status, payload = _request(runtime, "POST", f"/session/{sid}/interrupt",
                               {"terminal_reason": "failed", "error_code": 7})
    assert status == 400
    assert payload["code"] == "EUREKA_BAD_REQUEST"
    assert runtime.event_port.terminal_count(sid) == 0


def test_interrupt_override_contract_violations_rejected(runtime):
    """HARD-1/2：override 只允许 interrupted|failed；failed⇔error_code（目录内）；禁 completed。

    terminal 不得被外部 override 伪造成 `completed`，也不得产生 `failed` 无因 /
    非 failed 带码 / 目录外码的非法 terminal。拒绝必须发生在写 terminal 之前。
    """
    cases = [
        {"terminal_reason": "completed"},
        {"terminal_reason": "failed"},
        {"terminal_reason": "failed", "error_code": "NOT_IN_CATALOG"},
        {"terminal_reason": "failed", "error_code": ""},
        {"terminal_reason": "interrupted", "error_code": "TX_CASCADE_CHILD_FAILED"},
        {"error_code": "TX_CASCADE_CHILD_FAILED"},
        {"terminal_reason": "interrupted", "error_details": {"cause": "x"}},
    ]
    for index, overrides in enumerate(cases):
        sid = new_session_id()
        _create(runtime, sid)
        _request(runtime, "POST", f"/session/{sid}/prompt", {"text": "run"})
        assert _wait(lambda: len(runtime.event_port.events_for(sid)) >= 2)
        body = dict(overrides)
        body["interrupt_id"] = new_interrupt_id()
        status, payload = _request(runtime, "POST", f"/session/{sid}/interrupt", body)
        assert status == 400, f"case#{index} 未被拒: {overrides} -> {status} {payload}"
        assert payload["code"] == "EUREKA_BAD_REQUEST", f"case#{index}: {payload}"
        assert runtime.event_port.terminal_count(sid) == 0, \
            f"case#{index} 拒绝了请求却写了 terminal: {overrides}"


def test_terminal_fact_exactly_once(runtime):
    sid = new_session_id()
    _create(runtime, sid)
    _request(runtime, "POST", f"/session/{sid}/prompt", {"text": "run"})
    assert _wait(lambda: len(runtime.event_port.events_for(sid)) >= 1)

    status, first = _request(runtime, "POST", f"/session/{sid}/interrupt", {})
    assert status == 202
    count_after_first = len(runtime.event_port.events_for(sid))

    status, second = _request(runtime, "POST", f"/session/{sid}/interrupt",
                              {"interrupt_id": new_interrupt_id()})
    assert status == 200
    assert second["noop"] is True
    assert second["state_at_accept"] == "terminal"
    assert runtime.event_port.terminal_count(sid) == 1
    assert len(runtime.event_port.events_for(sid)) == count_after_first

    token = first["fencing_token"]
    dedupe = runtime.event_port.request_terminal(session_id=sid, fencing_token=token,
                                                 reason="interrupted",
                                                 interrupt_id=first["interrupt_id"])
    assert dedupe.deduped is True
    assert runtime.event_port.terminal_count(sid) == 1


def test_no_post_terminal_events(runtime):
    """R15 W1-E7（run 级；U-1）：同 run 的迟到事实仍 409；新 prompt = 新 run。

    Guardrail ⑥ 必然连带：旧断言把「run 内禁止追加」写成「session 永久禁止 prompt」；
    U-1 明确同 child 可复活。run 内封口判据**保留且更强**（迟到写入仍拒绝）。
    """
    sid = new_session_id()
    _create(runtime, sid)
    _request(runtime, "POST", f"/session/{sid}/prompt", {"text": "run"})
    assert _wait(lambda: len(runtime.event_port.events_for(sid)) >= 1)
    _, receipt = _request(runtime, "POST", f"/session/{sid}/interrupt", {})
    before = len(runtime.event_port.events_for(sid))

    # ① 同 run 的迟到执行事实：仍 409（run 级封口不放宽）
    with pytest.raises(ExecutionError) as excinfo:
        runtime.event_port.append(Envelope(aggregate_id=sid, type="part.text.delta",
                                           data={"text": "late"},
                                           fencing_token=receipt["fencing_token"]))
    assert excinfo.value.code == "EUREKA_SESSION_TERMINAL"
    assert len(runtime.event_port.events_for(sid)) == before

    # ② 新 prompt：受理为新 run（run 身份不同；旧 run terminal 不变）
    status, body = _request(runtime, "POST", f"/session/{sid}/prompt", {"text": "again"})
    assert status == 202, body
    old_terminals = [row for row in runtime.event_port.events_for(sid)
                     if row["type"] == "session.terminal"]
    assert len(old_terminals) == 1, "旧 run terminal 必须恰好一条且不被改写"
    assert runtime.event_port.terminal_count(sid) == 1
    _, state = _request(runtime, "GET", f"/session/{sid}/state")
    assert state["state"] == "busy"
    assert state.get("run_start_seq") == int(old_terminals[0]["seq"]), state
    # run 2 收尾（避免 worker 悬挂；另证每 run 各恰一条 terminal）
    _request(runtime, "POST", f"/session/{sid}/interrupt", {})
    assert runtime.event_port.terminal_count(sid) == 2


def test_state_frame_idle_busy_terminal(short_runtime):
    rt = short_runtime
    sid = new_session_id()
    _, created = _create(rt, sid)
    assert (created["state"], created["version"]) == ("idle", 0)

    _, admitted = _request(rt, "POST", f"/session/{sid}/prompt", {"text": "go"})
    assert (admitted["state"], admitted["version"]) == ("busy", 1)

    assert _wait(lambda: _request(rt, "GET", f"/session/{sid}/state")[1]["state"] == "terminal", 3.0)
    _, frame = _request(rt, "GET", f"/session/{sid}/state")
    assert frame["state"] == "terminal"
    assert frame["version"] == 2
    assert frame["terminal_reason"] == "completed"
    assert frame["terminal_event_id"].startswith("evt_")
    assert frame["active_message_id"] is None


def test_error_codes_404_and_409(runtime):
    unknown = new_session_id()
    status, body = _request(runtime, "GET", f"/session/{unknown}/state")
    assert (status, body["code"]) == (404, "EUREKA_SESSION_NOT_FOUND")

    status, body = _request(runtime, "POST", f"/session/{unknown}/prompt", {"text": "x"})
    assert (status, body["code"]) == (404, "EUREKA_SESSION_NOT_FOUND")

    status, body = _request(runtime, "GET", f"/session/{unknown}/message")
    assert (status, body["code"]) == (404, "EUREKA_SESSION_NOT_FOUND")

    sid = new_session_id()
    _create(runtime, sid)
    status, body = _request(runtime, "POST", f"/session/{sid}/prompt",
                            {"text": "a", "parts": [{"type": "text", "text": "b"}]})
    assert (status, body["code"]) == (400, "EUREKA_BAD_REQUEST")
    status, body = _request(runtime, "POST", f"/session/{sid}/prompt", {"delivery": "steer"})
    assert (status, body["code"]) == (400, "EUREKA_BAD_REQUEST")

    mid = new_message_id()
    status, _ = _request(runtime, "POST", f"/session/{sid}/prompt", {"message_id": mid, "text": "a"})
    assert status == 202
    status, body = _request(runtime, "POST", f"/session/{sid}/prompt",
                            {"message_id": mid, "text": "DIFFERENT"})
    assert (status, body["code"]) == (409, "EUREKA_PROMPT_CONFLICT")

    status, body = _request(runtime, "GET", "/session?limit=0")
    assert (status, body["code"]) == (400, "EUREKA_BAD_REQUEST")


def test_event_plane_unavailable_is_fail_closed():
    def _missing(name: str):
        raise ImportError(f"cannot import {name}")

    with pytest.raises(EventPlaneUnavailable) as excinfo:
        load_event_port(env={}, importer=_missing)
    assert "写通道" in str(excinfo.value) or "event" in str(excinfo.value)

    with pytest.raises(EventPlaneUnavailable):
        load_event_port(env={"EUREKA_EVENT_PLANE": "disabled"}, importer=_missing)

    with pytest.raises(EventPlaneUnavailable):
        load_event_port(env={"EUREKA_GATEWAY_WRITE_URL": "http://127.0.0.1:1"}, importer=_missing)

    config = ExecConfig.from_env(env={"EUREKA_INSTANCE_ID": "inst-notready"})
    app = ExecutionApp(controller=None, pool=None, config=config,
                       not_ready_reason="event plane package missing")
    server = make_server(app, "127.0.0.1", 0)
    config.port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    rt = SimpleNamespace(host="127.0.0.1", port=config.port)
    try:
        status, body = _request(rt, "POST", "/session", {"agent": "eureka",
                                                         "model": {"provider": "p", "model_id": "m"}})
        assert status == 503
        assert body["code"] == "EUREKA_NOT_READY"
        status, body = _request(rt, "GET", "/healthz")
        assert status == 503
        assert body["ok"] is False and body["code"] == "EUREKA_NOT_READY"
    finally:
        app.stop()
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_healthz_fields_and_dual_queue_face(runtime):
    status, body = _request(runtime, "GET", "/healthz")
    assert status == 200
    for key in ("ok", "role", "instance_id", "pid", "uptime_ms", "ready", "now_ms",
                "pool", "counters", "instance"):
        assert key in body, f"healthz 缺字段 {key}"
    pool = body["pool"]
    for key in ("mode", "n_current", "n_target", "min_shards", "max_shards",
                "target_sessions_per_shard", "shards"):
        assert key in pool, f"healthz.pool 缺字段 {key}"
    for shard in pool["shards"]:
        for key in ("shard_id", "pid", "port", "sessions_active", "rss_bytes"):
            assert key in shard, f"healthz.pool.shards[] 缺字段 {key}"
    counts = body["counters"]
    for key in ("events_appended_total", "queue_depth", "queue_depth_max",
                "rejected_total", "terminal_total"):
        assert key in counts, f"healthz.counters 缺字段 {key}"
    assert body["instance"]["http_port"] == runtime.port
    assert body["instance"]["pid"] == os.getpid()

    runtime.pool.scale(runtime.pool.config.min_shards)
    router = RouterService(pool=runtime.pool, port=runtime.event_port,
                           config=runtime.config, controller=runtime.controller)
    counts = router.healthz()["counters"]
    assert "scale_events_total" in counts, "healthz.counters 缺字段 scale_events_total"
    assert isinstance(counts["scale_events_total"], int)
    assert counts["scale_events_total"] == runtime.pool.scale_events_total
    assert counts["scale_events_total"] == len(runtime.pool.scale_events())
    assert counts["scale_events_total"] >= 1


def _read_until(resp, predicate, timeout: float = 3.0) -> list[str]:
    lines: list[str] = []
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        line = resp.readline()
        if not line:
            break
        text = line.decode("utf-8").rstrip("\r\n")
        lines.append(text)
        if predicate(text):
            return lines
    return lines


def test_sse_frames_and_heartbeat(short_runtime):
    rt = short_runtime
    sid = new_session_id()
    _create(rt, sid)
    _request(rt, "POST", f"/session/{sid}/prompt", {"text": "stream"})
    assert _wait(lambda: _request(rt, "GET", f"/session/{sid}/state")[1]["state"] == "terminal", 3.0)
    assert _wait(lambda: len(rt.event_port.events_for(sid)) >= 2)

    conn = http.client.HTTPConnection(rt.host, rt.port, timeout=5)
    try:
        conn.request("GET", f"/api/event?session_id={sid}&after_seq=-1")
        resp = conn.getresponse()
        assert resp.status == 200
        lines = _read_until(resp, lambda text: text.startswith("data: "), timeout=3.0)
        data_lines = [text for text in lines if text.startswith("data: ")]
        assert data_lines, f"SSE 无 data 帧: {lines}"
        envelope = json.loads(data_lines[0][len("data: "):])
        for key in ("event_id", "aggregate_id", "seq", "type", "data", "durable",
                    "causation_id", "correlation_id", "fencing_token", "schema_version",
                    "appended_at_ms"):
            assert key in envelope, f"SSE envelope 缺字段 {key}"
        assert envelope["aggregate_id"] == sid
        assert envelope["durable"] is True

        hb_lines = _read_until(resp, lambda text: text.startswith(": hb"), timeout=3.0)
        assert any(text.startswith(": hb") for text in hb_lines), f"无心跳: {hb_lines[-5:]}"
    finally:
        conn.close()


def test_sse_unknown_session_404(runtime):
    conn = http.client.HTTPConnection(runtime.host, runtime.port, timeout=5)
    try:
        conn.request("GET", f"/api/event?session_id={new_session_id()}")
        resp = conn.getresponse()
        assert resp.status == 404
        body = json.loads(resp.read().decode("utf-8"))
        assert body["code"] == "EUREKA_SESSION_NOT_FOUND"
    finally:
        conn.close()


def test_exec_plane_has_no_sqlite_write_handle(tmp_path):
    # 默认执行面（真实 session/ + aep/）不得存在真相账本写句柄。
    assert_no_local_sqlite_write()
    assert scan_for_sqlite_write_handles() == []

    # 合成真实违规（非测试、非辅助索引库）仍应 REJECT。
    offender = tmp_path / "bad_shard.py"
    offender.write_text("import sqlite" + "3\nhandle = sqlite" + "3.connect('truth.db')\n",
                        encoding="utf-8")
    hits = scan_for_sqlite_write_handles([str(tmp_path)])
    assert len(hits) == 1
    with pytest.raises(RuntimeError):
        assert_no_local_sqlite_write([str(tmp_path)])

    # 测试文件不属于执行面（test_*.py / *_test.py）→ 跳过，不计违规。
    _write_sqlite_connect(tmp_path / "test_bad.py")
    _write_sqlite_connect(tmp_path / "bad_test.py")
    # 独立辅助索引库（search_manifest）→ 显式 allowlist，不误报。
    _write_sqlite_connect(tmp_path / "search_manifest.py")

    hits = scan_for_sqlite_write_handles([str(tmp_path)])
    assert [os.path.basename(path) for path, _ in hits] == ["bad_shard.py"]
    with pytest.raises(RuntimeError):
        assert_no_local_sqlite_write([str(tmp_path)])

    # 仅剩被测分片（去掉真实违规）时，跳过项不应导致拒绝。
    offender.unlink()
    assert scan_for_sqlite_write_handles([str(tmp_path)]) == []
    assert_no_local_sqlite_write([str(tmp_path)])


def _write_sqlite_connect(path):
    path.write_text("import sqlite" + "3\nhandle = sqlite" + "3.connect('db.sqlite3')\n",
                    encoding="utf-8")


# ============================================================ e2e（真进程）
@pytest.fixture
def e2e_factory(tmp_path):
    created: list[tuple[object, dict, str]] = []

    def _make(shards: int = 1, **kwargs) -> dict:
        db_path = temp_db("e2e_truth")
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


def _e2e_create(stack: dict, sid: str | None = None) -> dict:
    body = {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}}
    if sid is not None:
        body["session_id"] = sid
    status, frame = e2e_http(stack["host"], stack["http_port"], "POST", "/session", body)
    assert status == 201, frame
    return frame


def test_e2e_gateway_roundtrip(e2e_factory):
    stack = e2e_factory(shards=1, turn_steps=1000, turn_step_ms=20)
    port = stack["port"]
    sid = _e2e_create(stack)["session_id"]
    assert stack["pool"].shard_of(sid) == "shard-1"

    status, admitted = e2e_http(stack["host"], stack["http_port"], "POST",
                                f"/session/{sid}/prompt", {"text": "e2e"})
    assert status == 202

    assert e2e_wait(lambda: len(port.fetch_events(session_id=sid, after_seq=-1, limit=100)) >= 2)
    status, receipt = e2e_http(stack["host"], stack["http_port"], "POST",
                               f"/session/{sid}/interrupt", {"reason": "user"})
    assert status == 202
    t0 = int(receipt["accepted_at_ms"])

    assert e2e_wait(lambda: e2e_http(stack["host"], stack["http_port"], "GET",
                                     f"/session/{sid}/state")[1].get("state") == "terminal")
    events = port.fetch_events(session_id=sid, after_seq=-1, limit=5000)
    terminals = [row for row in events if row["type"] == "session.terminal"]
    assert len(terminals) == 1
    assert terminals[0]["data"]["reason"] == "interrupted"
    leaked = [row for row in events
              if row["type"] != "session.terminal" and int(row["appended_at_ms"]) > t0]
    assert leaked == []
    seqs = [int(row["seq"]) for row in events]
    assert all(b == a + 1 for a, b in zip(seqs, seqs[1:]))

    status, state = e2e_http(stack["host"], stack["http_port"], "GET", f"/session/{sid}/state")
    assert (status, state["state"], state["terminal_reason"]) == (200, "terminal", "interrupted")
    status, listing = e2e_http(stack["host"], stack["http_port"], "GET", "/session?limit=10")
    assert status == 200 and any(row["session_id"] == sid for row in listing["sessions"])


def test_healthz_reports_real_shard_pids(e2e_factory):
    stack = e2e_factory(shards=2)
    status, body = e2e_http(stack["host"], stack["http_port"], "GET", "/healthz")
    assert status == 200
    shards = body["pool"]["shards"]
    assert len(shards) == 2
    for shard in shards:
        assert shard["pid"] != os.getpid(), "分片必须是独立 OS 子进程"
        assert pid_alive(shard["pid"]), f"分片 PID 不存在: {shard['pid']}"
        assert shard["port"] > 0
        assert shard["rss_bytes"] >= 0
    assert body["instance"]["pid"] == os.getpid()
    assert body["instance"]["http_port"] == stack["http_port"]


def test_kill_one_shard_fail_closed_and_isolated(e2e_factory):
    stack = e2e_factory(shards=2, turn_steps=1000, turn_step_ms=20)
    port = stack["port"]
    pool = stack["pool"]

    chosen: dict[str, str] = {}
    for _ in range(20):
        sid = _e2e_create(stack)["session_id"]
        shard = pool.shard_of(sid)
        if shard and shard not in chosen:
            chosen[shard] = sid
        if len(chosen) == 2:
            break
    assert len(chosen) == 2
    shard_a, sid_a = next(iter(chosen.items()))
    shard_b, sid_b = next((s, v) for s, v in chosen.items() if s != shard_a)

    assert pool.kill_shard(shard_a) is True
    assert e2e_wait(lambda: shard_a in pool.dead_shards(), timeout=3.0)

    status, body = e2e_http(stack["host"], stack["http_port"], "POST",
                            f"/session/{sid_a}/prompt", {"text": "after-kill"})
    assert status == 409, body
    assert body["code"] == "EUREKA_SHARD_DOWN", body

    status, state_a = e2e_http(stack["host"], stack["http_port"], "GET",
                               f"/session/{sid_a}/state")
    assert status == 200, state_a
    # W5（2026-12-15 分叉1=A）：该会话从未开过 run（仅 created，无 message/status busy）
    # → 确认 shard 真 dead 后「无在飞 run 只迁移不写终态」，且已重放置到存活分片。
    assert state_a["state"] == "idle", state_a
    assert state_a.get("terminal_reason") is None, state_a
    assert state_a.get("executor_shard_id") in pool.alive_shards(), state_a
    assert pool.shard_of(sid_a) in pool.alive_shards()

    events_a = port.fetch_events(session_id=sid_a, after_seq=-1, limit=5000)
    terminals_a = [row for row in events_a if row["type"] == "session.terminal"]
    assert len(terminals_a) == 0, terminals_a
    seqs = [int(row["seq"]) for row in events_a]
    assert all(b == a + 1 for a, b in zip(seqs, seqs[1:]))
    assert state_a["seq"] == max(seqs)

    status, admitted_b = e2e_http(stack["host"], stack["http_port"], "POST",
                                  f"/session/{sid_b}/prompt", {"text": "isolated"})
    assert status == 202, admitted_b
    status, state_b = e2e_http(stack["host"], stack["http_port"], "GET",
                               f"/session/{sid_b}/state")
    assert (status, state_b["state"]) == (200, "busy")
    assert pool.shard_of(sid_b) == shard_b


def test_renew_rotates_token_and_old_token_rejected(e2e_factory):
    stack = e2e_factory(shards=1)
    port = stack["port"]
    sid = new_session_id()
    lease = port.acquire(session_id=sid, executor_id="exec-probe", shard_id="shard-probe",
                         ttl_ms=30000)
    assert lease.fencing_token == 1
    first = port.append(Envelope(sid, "part.text.delta", {"text": "a"}, lease.fencing_token))
    assert first.seq == 0

    renewed = port.renew(session_id=sid, executor_id="exec-probe", shard_id="shard-probe",
                         fencing_token=lease.fencing_token)
    assert renewed.fencing_token == lease.fencing_token + 1, "renew 必须轮换 token"

    count_before = len(port.fetch_events(session_id=sid, after_seq=-1, limit=100))
    with pytest.raises(ExecutionError) as excinfo:
        port.append(Envelope(sid, "part.text.delta", {"text": "stale"}, lease.fencing_token))
    assert excinfo.value.code == "EUREKA_FENCING_STALE"
    assert len(port.fetch_events(session_id=sid, after_seq=-1, limit=100)) == count_before

    fresh = port.append(Envelope(sid, "part.text.delta", {"text": "fresh"},
                                 renewed.fencing_token))
    assert fresh.seq == 1


def test_emit_question_event_durable_and_terminal_guard(runtime):
    """W3：ExecutionService.emit_question_event 落 durable；halt 后不再发射。"""
    status, body = _create(runtime)
    assert status == 201, body
    sid = body["session_id"]
    sess = runtime.service._sessions[sid]
    lease = runtime.controller.acquire(sid, sess.shard_id)
    sess.fencing_token = int(lease.fencing_token)
    sess.lease_expires_at_ms = int(lease.expires_at_ms)

    result = runtime.service.emit_question_event(
        sess, "question.v2.asked",
        {"id": "que_1", "sessionID": sid, "questions": [{"question": "?"}]})
    assert result is not None
    rows = [row for row in runtime.event_port.events_for(sid)
            if row["type"] == "question.v2.asked"]
    assert len(rows) == 1
    assert rows[0]["data"]["id"] == "que_1"
    assert rows[0]["data"]["sessionID"] == sid

    sess.halt.set()
    assert runtime.service.emit_question_event(
        sess, "question.v2.replied",
        {"sessionID": sid, "requestID": "que_1", "answers": [["A"]]}) is None
