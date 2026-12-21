"""A1 增量单测：session.created durable 事件 + 模型执行面（本地 fake OpenAI，零费用）。

覆盖（对应任务测试清单）：
1. session.created 恰一次（含 10 线程并发同 id）
2. 事件顺序 session.created → message.user → message.assistant → part.text → session.terminal
3. 幂等重复 create / 重复 prompt
4. 模型调用失败 → terminal failed + error_code
5. tool 循环（f701_echo 白名单）→ tool.call / tool.result → 第二次模型调用
6. 无密钥 → BLOCKED(model_credential_missing) 且不写假事件
7. session.created 落账失败 → fail-closed（会话不进入可用态）

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s，代码级 Timer + os._exit）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_ARMS_DIR = os.path.join(_MODULE_DIR, "arms")
for _path in (_HERE, _AEP_DIR, _ARMS_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from builtin_tools import TOOL_SPECS  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from fake_openai_server import FakeOpenAIServer  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from ids import new_message_id, new_session_id  # noqa: E402
from model_runner import DEFAULT_MODEL, ModelRunner  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_MODEL = {"provider": "deepseek", "model_id": "deepseek-v4-pro"}


def _request(rt, method: str, path: str, body=None, timeout: float = 8.0):
    import urllib.error
    import urllib.request

    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(f"http://{rt['host']}:{rt['port']}{path}", data=data,
                                 method=method,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        return int(exc.code), json.loads(exc.read().decode("utf-8") or "{}")


def _wait(predicate, timeout: float = 5.0, interval: float = 0.01):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


class _BrokenCreatedPort(FakeEventPort):
    """模拟网关不可用：session.created 追加失败。"""

    def append(self, env):
        if env.type == "session.created":
            raise ExecutionError("EUREKA_NOT_READY", "ledger unavailable (injected)")
        return super().append(env)


def _make_runtime(*, runner=None, event_port=None, config_env=None) -> dict:
    event_port = event_port or FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    env = {
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_SSE_HEARTBEAT_MS": "120",
        "EUREKA_SSE_MAX_BACKLOG": "64",
        "EUREKA_INSTANCE_ID": "inst-a1",
        "EUREKA_AEP_CONTROL": "1",
    }
    if config_env:
        env.update(config_env)
    config = ExecConfig.from_env(env=env)

    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                              config=config, runner=runner)
    app = ExecutionApp(service=service, controller=controller, pool=pool, config=config)
    server = make_server(app, "127.0.0.1", 0)
    config.port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02},
                              daemon=True)
    thread.start()
    return {"host": "127.0.0.1", "port": config.port, "app": app, "service": service,
            "event_port": event_port, "pool": pool, "controller": controller,
            "config": config, "server": server, "thread": thread}


def _stop_runtime(rt: dict) -> None:
    rt["app"].stop()
    rt["server"].shutdown()
    rt["server"].server_close()
    rt["thread"].join(timeout=5)


@pytest.fixture
def fake_openai():
    server = FakeOpenAIServer(mode="ok").start()
    try:
        yield server
    finally:
        server.stop()


@pytest.fixture
def runtime(fake_openai):
    runner = ModelRunner(api_key="test-key", base_url=fake_openai.base_url)
    rt = _make_runtime(runner=runner)
    try:
        yield rt
    finally:
        _stop_runtime(rt)


def _create(rt, session_id=None, model=None):
    body = {"agent": "eureka", "model": model or dict(_MODEL)}
    if session_id is not None:
        body["session_id"] = session_id
    return _request(rt, "POST", "/session", body)


def _prompt(rt, sid, text, message_id=None):
    body = {"text": text}
    if message_id is not None:
        body["message_id"] = message_id
    return _request(rt, "POST", f"/session/{sid}/prompt", body)


def _events(rt, sid):
    return rt["event_port"].events_for(sid)


def _wait_terminal(rt, sid, timeout: float = 5.0):
    def _is_terminal():
        return _request(rt, "GET", f"/session/{sid}/state")[1].get("state") == "terminal"
    return _wait(_is_terminal, timeout=timeout)


# ================================================================ A. created
def test_session_created_exactly_once_under_concurrency(fake_openai):
    rt = _make_runtime(runner=ModelRunner(api_key="test-key", base_url=fake_openai.base_url))
    try:
        sid = new_session_id()
        statuses: list[int] = []
        lock = threading.Lock()

        def _worker():
            status, _body = _create(rt, sid)
            with lock:
                statuses.append(status)

        threads = [threading.Thread(target=_worker) for _ in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)

        created = [row for row in _events(rt, sid) if row["type"] == "session.created"]
        assert len(created) == 1, f"session.created 必须恰一次，实际 {len(created)}"
        assert created[0]["seq"] == 0
        assert created[0]["data"]["session_id"] == sid
        assert created[0]["data"]["agent"] == "eureka"
        assert created[0]["data"]["model_provider"] == "deepseek"
        assert created[0]["data"]["model_id"] == "deepseek-v4-pro"
        assert isinstance(created[0]["data"]["created_at_ms"], int)
        assert sorted(statuses) == [200] * 9 + [201]
        assert rt["service"].healthz()["model"]["mode"] == "active"
    finally:
        _stop_runtime(rt)


def test_create_idempotent_and_no_second_created(fake_openai):
    rt = _make_runtime(runner=ModelRunner(api_key="test-key", base_url=fake_openai.base_url))
    try:
        sid = new_session_id()
        status, first = _create(rt, sid)
        assert status == 201 and first["seq"] == 0
        status, replay = _create(rt, sid)
        assert status == 200
        assert replay["fencing_token"] == first["fencing_token"]

        # 模拟进程重启（本地状态丢失）：账本已含 session.created → 不得再追加第二条
        with rt["service"]._lock:
            rt["service"]._sessions.pop(sid, None)
        status, again = _create(rt, sid)
        assert status == 201, again
        assert again["seq"] == 0
        created = [row for row in _events(rt, sid) if row["type"] == "session.created"]
        assert len(created) == 1
    finally:
        _stop_runtime(rt)


def test_create_fail_closed_when_created_append_fails():
    rt = _make_runtime(event_port=_BrokenCreatedPort())
    try:
        sid = new_session_id()
        status, body = _create(rt, sid)
        assert status == 503, body
        assert body["code"] == "EUREKA_NOT_READY"
        assert rt["service"].exists(sid) is False, "落账失败时会话不得进入可用态"
        assert _events(rt, sid) == []
    finally:
        _stop_runtime(rt)


# ================================================================ B. model
def test_event_order_model_turn(runtime):
    sid = new_session_id()
    _create(runtime, sid)
    status, admitted = _prompt(runtime, sid, "Reply with exactly: A1-OK")
    assert status == 202
    assert _wait_terminal(runtime, sid)

    rows = _events(runtime, sid)
    types = [row["type"] for row in rows]
    assert types == ["session.created", "message.user", "message.assistant",
                     "part.text", "session.terminal"], types
    assert [row["seq"] for row in rows] == [0, 1, 2, 3, 4]

    assistant = rows[2]
    assert assistant["data"]["text"] == "A1-OK"
    assert assistant["data"]["usage"]["prompt_tokens"] == 11
    assert assistant["data"]["usage"]["completion_tokens"] == 3
    assert assistant["data"]["http_status"] == 200
    assert assistant["data"]["model"] == DEFAULT_MODEL
    assert assistant["data"]["tool_intent"] is False
    assert isinstance(assistant["data"]["latency_ms"], int)

    terminal = rows[-1]
    assert terminal["data"]["reason"] == "completed"
    assert terminal["data"]["error_code"] is None

    # 不引入逐 token churn
    assert "part.text.delta" not in types

    status, state = _request(runtime, "GET", f"/session/{sid}/state")
    assert (status, state["state"], state["terminal_reason"]) == (200, "terminal", "completed")
    assert state["seq"] == 4


def test_prompt_idempotent(runtime):
    sid = new_session_id()
    _create(runtime, sid)
    mid = new_message_id()
    first_status, first = _prompt(runtime, sid, "hi", message_id=mid)
    second_status, second = _prompt(runtime, sid, "hi", message_id=mid)
    assert (first_status, second_status) == (202, 200)
    assert first["admitted_seq"] == second["admitted_seq"] == 1
    assert _wait_terminal(runtime, sid)
    users = [row for row in _events(runtime, sid) if row["type"] == "message.user"]
    assert len(users) == 1


def test_model_http_failure_emits_terminal_failed():
    server = FakeOpenAIServer(mode="http500").start()
    rt = _make_runtime(runner=ModelRunner(api_key="test-key", base_url=server.base_url))
    try:
        sid = new_session_id()
        _create(rt, sid)
        status, _ = _prompt(rt, sid, "boom")
        assert status == 202
        assert _wait_terminal(rt, sid)
        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert "message.assistant" not in types
        terminal = rows[-1]
        assert terminal["type"] == "session.terminal"
        assert terminal["data"]["reason"] == "failed"
        assert terminal["data"]["error_code"] == "model_http_500"
        assert terminal["data"]["error_details"]["http_status"] == 500
        assert rt["service"].healthz()["counters"]["model_failures_total"] == 1
    finally:
        _stop_runtime(rt)
        server.stop()


def test_model_timeout_emits_terminal_failed():
    server = FakeOpenAIServer(mode="slow", slow_seconds=0.8).start()
    rt = _make_runtime(runner=ModelRunner(api_key="test-key", base_url=server.base_url,
                                          timeout_s=0.25))
    try:
        sid = new_session_id()
        _create(rt, sid)
        _prompt(rt, sid, "slow")
        assert _wait_terminal(rt, sid, timeout=8.0)
        terminal = [row for row in _events(rt, sid) if row["type"] == "session.terminal"][0]
        assert terminal["data"]["reason"] == "failed"
        assert terminal["data"]["error_code"] == "model_timeout"
    finally:
        _stop_runtime(rt)
        server.stop()


def test_tool_loop_whitelisted_echo():
    server = FakeOpenAIServer(mode="tool").start()
    rt = _make_runtime(runner=ModelRunner(api_key="test-key", base_url=server.base_url))
    try:
        sid = new_session_id()
        _create(rt, sid)
        # 显式工具意图（新硬门：无意图不提供工具，provider 因此不会再返回 tool_calls）
        _prompt(rt, sid, "Use the f701_echo tool with value: hello")
        assert _wait_terminal(rt, sid)

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert types[0] == "session.created"
        assert types.count("message.assistant") == 2, types
        assert types.count("part.text") == 1, types
        assert types.count("tool.call") == 1
        assert types.count("tool.result") == 1
        assert types[-1] == "session.terminal"

        tool_call = [row for row in rows if row["type"] == "tool.call"][0]
        assert tool_call["data"]["name"] == "f701_echo"
        tool_result = [row for row in rows if row["type"] == "tool.result"][0]
        assert tool_result["data"]["ok"] is True
        assert tool_result["data"]["content"] == {"text": "Use the f701_echo tool with value: hello"}

        assistants = [row for row in rows if row["type"] == "message.assistant"]
        assert assistants[-1]["data"]["text"] == "F701-TOOL-OK"
        terminal = rows[-1]
        assert terminal["data"]["reason"] == "completed"
        assert len(server.requests) == 2, "tool 轮 + 最终回答 = 2 次模型调用"
    finally:
        _stop_runtime(rt)
        server.stop()


def test_interrupt_during_model_call_no_post_terminal_facts():
    server = FakeOpenAIServer(mode="slow", slow_seconds=0.8).start()
    rt = _make_runtime(runner=ModelRunner(api_key="test-key", base_url=server.base_url,
                                          timeout_s=10.0))
    try:
        sid = new_session_id()
        _create(rt, sid)
        _prompt(rt, sid, "slow-call")
        assert _wait(lambda: _request(rt, "GET", f"/session/{sid}/state")[1]["state"] == "busy")
        # 账本时钟单调递增（同 ms 调用也 +1），用账本时钟取 t0 才与 appended_at_ms 可比。
        t0_ms = int(rt["event_port"].now_ms())
        status, receipt = _request(rt, "POST", f"/session/{sid}/interrupt", {})
        assert status == 202
        assert receipt["terminal_pending"] is True

        # 等模型线程返回后复核：不得有 post-terminal 执行事实
        time.sleep(1.2)
        rows = _events(rt, sid)
        terminals = [row for row in rows if row["type"] == "session.terminal"]
        assert len(terminals) == 1
        assert terminals[0]["data"]["reason"] == "interrupted"
        assert all(row["type"] != "message.assistant" for row in rows)
        assert all(row["type"] != "part.text" for row in rows)
        post = [row for row in rows
                if row["type"] != "session.terminal" and int(row["appended_at_ms"]) > t0_ms]
        assert post == [], post
        status, state = _request(rt, "GET", f"/session/{sid}/state")
        assert (status, state["state"], state["terminal_reason"]) == (200, "terminal", "interrupted")
    finally:
        _stop_runtime(rt)
        server.stop()


def test_e2e_real_shard_model_path(fake_openai):
    """真 gateway + 真分片子进程（EUREKA_MODEL_RUNNER=active）+ 本地 fake provider。"""
    from e2e_harness import (http as h_http, start_exec, start_gateway, stop_exec, temp_db,
                             wait as h_wait)

    db_path = temp_db("a1_e2e")
    gateway, token = start_gateway(db_path)
    stack = start_exec(
        gateway_url=gateway.write_url, token=token, shards=1,
        worker_env={
            "EUREKA_MODEL_RUNNER": "active",
            "DEEPSEEK_API_KEY": "test-key",
            "F701_MODEL": "deepseek-v4-pro",
            "F701_MODEL_BASE": fake_openai.base_url,
            "F701_MODEL_TIMEOUT_S": "10",
        },
    )
    try:
        host, port = stack["host"], stack["http_port"]
        status, frame = h_http(host, port, "POST", "/session",
                               {"agent": "eureka", "model": dict(_MODEL)})
        assert status == 201, frame
        sid = frame["session_id"]
        status, _ = h_http(host, port, "POST", f"/session/{sid}/prompt",
                           {"text": "Reply with exactly: A1-OK"})
        assert status == 202

        def _terminal():
            return h_http(host, port, "GET", f"/session/{sid}/state")[1].get("state") == "terminal"

        assert h_wait(_terminal, timeout=20.0), "真实分片模型路径未在时限内终态"
        events = stack["port"].fetch_events(session_id=sid, after_seq=-1, limit=5000)
        types = [row["type"] for row in events]
        assert types == ["session.created", "message.user", "message.assistant",
                         "part.text", "session.terminal"], types
        assert events[2]["data"]["text"] == "A1-OK"
        assert events[2]["data"]["usage"]["total_tokens"] == 14
        shard_pid = stack["pool"].shard_pid(stack["pool"].shard_of(sid))
        assert shard_pid and shard_pid != os.getpid()
    finally:
        stop_exec(stack)
        gateway.stop()
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass


def test_missing_credential_blocked_without_fake_events():
    server = FakeOpenAIServer(mode="ok").start()
    rt = _make_runtime(runner=ModelRunner(api_key="", base_url=server.base_url))
    try:
        sid = new_session_id()
        _create(rt, sid)
        status, _ = _prompt(rt, sid, "hello")
        assert status == 202
        assert _wait_terminal(rt, sid)

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert types == ["session.created", "message.user", "session.terminal"], types
        terminal = rows[-1]
        assert terminal["data"]["reason"] == "failed"
        assert terminal["data"]["error_code"] == "model_credential_missing"
        assert server.requests == [], "无密钥时不得发起任何 provider 调用"
        model_status = rt["service"].healthz()["model"]
        assert model_status["blocked_reason"] == "model_credential_missing"
        assert "api_key" not in model_status
    finally:
        _stop_runtime(rt)
        server.stop()


# ====================================================== C. tool intent gate
class _StubHTTPResponse:
    """``urllib.request.urlopen`` 的替身：记录请求体、返回确定性响应（零网络）。"""

    def __init__(self, payload: dict) -> None:
        self.status = 200
        self._body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_StubHTTPResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


def _stub_provider_body() -> dict:
    return {
        "id": "chatcmpl-stub",
        "object": "chat.completion",
        "model": DEFAULT_MODEL,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": "OK"},
                     "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    }


def _capture_payload(monkeypatch) -> dict:
    captured: dict = {}

    def _fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["payload"] = json.loads(request.data.decode("utf-8") or "{}")
        return _StubHTTPResponse(_stub_provider_body())

    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)
    return captured


def test_chat_without_tools_omits_tools_keys(monkeypatch):
    """传输层：``tools=None`` ⇒ payload 不含 ``tools`` / ``tool_choice``（零网络 stub）。"""
    captured = _capture_payload(monkeypatch)
    runner = ModelRunner(api_key="test-key", base_url="http://127.0.0.1:9")
    response = runner.chat([{"role": "user", "content": "OK"}])

    assert response.text == "OK"
    assert captured["url"].endswith("/chat/completions")
    assert "tools" not in captured["payload"], captured["payload"].keys()
    assert "tool_choice" not in captured["payload"], captured["payload"].keys()


def test_chat_with_tools_sends_tools_and_auto_choice(monkeypatch):
    """传输层：``tools=TOOL_SPECS`` ⇒ payload 含 tools 且 tool_choice="auto"。"""
    captured = _capture_payload(monkeypatch)
    runner = ModelRunner(api_key="test-key", base_url="http://127.0.0.1:9")
    runner.chat([{"role": "user", "content": "use the f701_echo tool"}], tools=TOOL_SPECS)

    payload = captured["payload"]
    assert payload["tools"] == TOOL_SPECS
    assert payload["tool_choice"] == "auto"


def test_chat_tool_choice_override_is_test_only(monkeypatch):
    """``tool_choice`` 可选参数（仅测试用）可覆盖默认 "auto"。"""
    captured = _capture_payload(monkeypatch)
    runner = ModelRunner(api_key="test-key", base_url="http://127.0.0.1:9")
    runner.chat([{"role": "user", "content": "use the f701_echo tool"}],
                tools=TOOL_SPECS, tool_choice="none")
    assert captured["payload"]["tool_choice"] == "none"
    assert captured["payload"]["tools"] == TOOL_SPECS


@pytest.mark.parametrize("text", [
    "Reply with exactly: OK",
    "Say the single word: ECHO",
    "What is 2+2?",
])
def test_pure_text_prompt_requests_without_tools(text):
    """集成（fake provider，零费用）：纯文本 ⇒ 请求 payload 无 tools，且无 tool.* 事件。"""
    server = FakeOpenAIServer(mode="tool").start()
    rt = _make_runtime(runner=ModelRunner(api_key="test-key", base_url=server.base_url))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, text)[0] == 202
        assert _wait_terminal(rt, sid)

        assert len(server.requests) == 1, server.requests
        payload = server.requests[0]
        assert "tools" not in payload, f"无工具意图不得提供工具: {sorted(payload)}"
        assert "tool_choice" not in payload, sorted(payload)

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert "tool.call" not in types, types
        assert "tool.result" not in types, types
        assistant = [row for row in rows if row["type"] == "message.assistant"][0]
        assert assistant["data"]["tool_intent"] is False
        assert rows[-1]["data"]["reason"] == "completed"
    finally:
        _stop_runtime(rt)
        server.stop()


@pytest.mark.parametrize("text", [
    'Use the f701_echo tool with value "ping"',
    "调用 f701_echo 工具",
])
def test_tool_intent_prompt_offers_tools_and_runs_tool_call(text):
    """集成（fake provider，零费用）：有工具意图 ⇒ payload 有 tools，tool.call/result 闭环。"""
    server = FakeOpenAIServer(mode="tool").start()
    rt = _make_runtime(runner=ModelRunner(api_key="test-key", base_url=server.base_url))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, text)[0] == 202
        assert _wait_terminal(rt, sid)

        assert len(server.requests) == 2, "tool 轮 + 最终回答 = 2 次模型调用"
        first = server.requests[0]
        assert first["tools"] == TOOL_SPECS
        assert first["tool_choice"] == "auto"

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert types.count("tool.call") == 1, types
        assert types.count("tool.result") == 1, types
        tool_call = [row for row in rows if row["type"] == "tool.call"][0]
        assert tool_call["data"]["name"] == "f701_echo"
        tool_result = [row for row in rows if row["type"] == "tool.result"][0]
        assert tool_result["data"]["ok"] is True

        assistants = [row for row in rows if row["type"] == "message.assistant"]
        assert all(row["data"]["tool_intent"] is True for row in assistants)
        assert assistants[-1]["data"]["text"] == "F701-TOOL-OK"
        assert rows[-1]["data"]["reason"] == "completed"
    finally:
        _stop_runtime(rt)
        server.stop()


# ====================================================== D. AR0-1 流式
def _streaming_runner(server, **kwargs):
    return ModelRunner(api_key="test-key", base_url=server.base_url, stream=True, **kwargs)


def test_streaming_emits_single_part_text_with_metrics():
    """流式：3 段 delta → 仍只 1 条 part.text；assistant 带 ttft_ms/stream/chunks。"""
    server = FakeOpenAIServer(mode="ok").start()
    rt = _make_runtime(runner=_streaming_runner(server))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "Reply with exactly: A1-OK")[0] == 202
        assert _wait_terminal(rt, sid)

        assert server.requests[0]["stream"] is True
        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert types == ["session.created", "message.user", "message.assistant",
                         "part.text", "session.terminal"], types
        # 事件粒度不变：不逐 token churn
        assert types.count("part.text") == 1, types
        assert "part.text.delta" not in types

        assistant = rows[2]["data"]
        assert assistant["text"] == "A1-OK"
        assert assistant["stream"] is True
        assert isinstance(assistant["ttft_ms"], int) and assistant["ttft_ms"] >= 0
        assert assistant["chunks"] >= 3, assistant

        assert rows[3]["data"]["text"] == "A1-OK"
        assert rows[-1]["data"]["reason"] == "completed"
        assert rows[-1]["data"]["error_code"] is None
    finally:
        _stop_runtime(rt)
        server.stop()


def test_streaming_midstream_break_fails_without_part_text():
    """流式中途断开（无 [DONE]）→ terminal failed；不得半截文本入库。"""
    server = FakeOpenAIServer(mode="stream_break").start()
    rt = _make_runtime(runner=_streaming_runner(server))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "Reply with exactly: A1-OK")[0] == 202
        assert _wait_terminal(rt, sid)

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert "part.text" not in types, types
        assert "message.assistant" not in types, types
        terminal = rows[-1]
        assert terminal["type"] == "session.terminal"
        assert terminal["data"]["reason"] == "failed"
        assert terminal["data"]["error_code"] == "model_stream_incomplete"
        details = terminal["data"]["error_details"]
        assert isinstance(details.get("ttft_ms"), int)
        assert details["ttft_ms"] >= 0
    finally:
        _stop_runtime(rt)
        server.stop()


# ====================================================== E. AR0-2 多 tool 轮
def test_multi_tool_single_round_ordered_with_causation():
    """一轮 2 个 tool_calls：按返回顺序执行，tool.call/tool.result 同序、seq 无洞。"""
    server = FakeOpenAIServer(mode="multi_tool").start()
    rt = _make_runtime(runner=_streaming_runner(server))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "Use the f701_echo tool twice")[0] == 202
        assert _wait_terminal(rt, sid)

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert types.count("tool.call") == 2, types
        assert types.count("tool.result") == 2, types
        assert types.count("part.text") == 1, types

        calls = [row for row in rows if row["type"] == "tool.call"]
        results = [row for row in rows if row["type"] == "tool.result"]
        expected_ids = ["call_fake_multi_1", "call_fake_multi_2"]
        assert [row["data"]["tool_call_id"] for row in calls] == expected_ids
        assert [row["data"]["tool_call_id"] for row in results] == expected_ids
        assert [row["data"]["content"] for row in results] == [
            {"text": "first"}, {"text": "second"}]

        assistants = [row for row in rows if row["type"] == "message.assistant"]
        assert all(row["causation_id"] == assistants[0]["event_id"] for row in calls)
        for call, result in zip(calls, results):
            assert result["causation_id"] == call["event_id"]
            assert result["seq"] == call["seq"] + 1

        assert [row["seq"] for row in rows] == list(range(len(rows)))
        assert assistants[-1]["data"]["text"] == "F701-MULTI-TOOL-OK"
        assert rows[-1]["data"]["reason"] == "completed"
        assert len(server.requests) == 2
    finally:
        _stop_runtime(rt)
        server.stop()


def test_multi_round_hits_default_tool_round_limit():
    """默认 MAX_TOOL_ROUNDS=3 / MAX_MODEL_CALLS=4：第 4 轮 tool_calls → TOOL_ROUND_LIMIT。"""
    server = FakeOpenAIServer(mode="multi_round").start()
    rt = _make_runtime(runner=_streaming_runner(server))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "调用 f701_echo 工具反复执行")[0] == 202
        assert _wait_terminal(rt, sid)

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert types.count("tool.call") == 3, types
        assert types.count("tool.result") == 3, types
        assert len(server.requests) == 4, "总 model calls 必须 ≤ MAX_MODEL_CALLS=4"
        terminal = rows[-1]
        assert terminal["data"]["reason"] == "failed"
        assert terminal["data"]["error_code"] == "TOOL_ROUND_LIMIT"
    finally:
        _stop_runtime(rt)
        server.stop()


def test_tool_round_limits_read_from_env():
    """env 覆盖：EUREKA_MAX_TOOL_ROUNDS / EUREKA_MAX_MODEL_CALLS 生效。"""
    server = FakeOpenAIServer(mode="multi_round").start()
    rt = _make_runtime(
        runner=_streaming_runner(server),
        config_env={"EUREKA_MAX_TOOL_ROUNDS": "1", "EUREKA_MAX_MODEL_CALLS": "2"},
    )
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "调用 f701_echo 工具反复执行")[0] == 202
        assert _wait_terminal(rt, sid)

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert types.count("tool.call") == 1, types
        assert len(server.requests) == 2
        assert rows[-1]["data"]["error_code"] == "TOOL_ROUND_LIMIT"
    finally:
        _stop_runtime(rt)
        server.stop()

