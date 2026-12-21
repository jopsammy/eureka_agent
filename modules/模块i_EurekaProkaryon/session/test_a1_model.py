"""A1 增量单测：session.created durable 事件 + 模型执行面（本地 fake OpenAI，零费用）。

覆盖（对应任务测试清单）：
1. session.created 恰一次（含 10 线程并发同 id）
2. 事件顺序 session.created → message.user → message.assistant → part.text → session.terminal
3. 幂等重复 create / 重复 prompt
4. 模型调用失败：瞬态（retryable 闭集 / TX_UNAVAILABLE）→ interrupted(resumable=true)；
   真实错误 / blocked → terminal failed + error_code
5. tool 循环（f701_echo 白名单）→ tool.call / tool.result → 第二次模型调用
6. 无密钥 → BLOCKED(model_credential_missing) 且不写假事件
7. session.created 落账失败 → fail-closed（会话不进入可用态）

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s，代码级 Timer + os._exit）。
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_ARMS_DIR = os.path.join(_MODULE_DIR, "arms")
for _path in (_HERE, _MODULE_DIR, _AEP_DIR, _ARMS_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from builtin_tools import TOOL_SPECS  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from fake_openai_server import (  # noqa: E402
    FakeOpenAIServer, REASONING_CONTENT, REASONING_TEXT,
)
from http_api import ExecutionApp, make_server  # noqa: E402
from ids import new_message_id, new_session_id  # noqa: E402
from model_runner import DEFAULT_MODEL, ModelCancelled, ModelResponse, ModelRunner  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from readmodel.projector import ReadModelProjector  # noqa: E402
from unittest import mock  # noqa: E402

_MODEL = {"provider": "deepseek", "model_id": "deepseek-v4-pro"}


@pytest.fixture(autouse=True)
def _f701_test_tool(monkeypatch):
    """f701_echo 已移出生产面（G-TOOL-1）；本文件的工具循环样本经测试开关启用。"""
    monkeypatch.setenv("EUREKA_TEST_TOOL_F701", "1")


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


def _make_runtime(*, runner=None, event_port=None, config_env=None,
                  delta_sink=None, delta_cfg=None) -> dict:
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

    svc_kwargs = dict(port=event_port, pool=pool, controller=controller,
                      config=config, runner=runner)
    if delta_sink is not None:
        svc_kwargs["delta_sink"] = delta_sink
    if delta_cfg is not None:
        svc_kwargs["delta_cfg"] = delta_cfg
    service = ExecutionService(**svc_kwargs)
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
    assert types == ["session.created", "message.user", "session.status",
                     "message.assistant", "part.text", "session.terminal"], types
    assert [row["seq"] for row in rows] == [0, 1, 2, 3, 4, 5]

    assistant = rows[3]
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

    # 双形分支（默认单条形态）：不引入逐 token churn / 生命周期
    _assert_single_form(rows)

    status, state = _request(runtime, "GET", f"/session/{sid}/state")
    assert (status, state["state"], state["terminal_reason"]) == (200, "terminal", "completed")
    assert state["seq"] == 5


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


def test_model_timeout_emits_terminal_interrupted():
    server = FakeOpenAIServer(mode="slow", slow_seconds=0.8).start()
    rt = _make_runtime(runner=ModelRunner(api_key="test-key", base_url=server.base_url,
                                          timeout_s=0.25))
    try:
        sid = new_session_id()
        _create(rt, sid)
        _prompt(rt, sid, "slow")
        assert _wait_terminal(rt, sid, timeout=8.0)
        terminal = [row for row in _events(rt, sid) if row["type"] == "session.terminal"][0]
        # 模块17 §0.4-5：model_timeout（重试耗尽）属瞬态 → interrupted(resumable=true)。
        assert terminal["data"]["reason"] == "interrupted"
        assert terminal["data"]["error_code"] is None
        assert terminal["data"]["resumable"] is True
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
        assert types == ["session.created", "message.user", "session.status",
                         "message.assistant", "part.text", "session.terminal"], types
        assert events[3]["data"]["text"] == "A1-OK"
        assert events[3]["data"]["usage"]["total_tokens"] == 14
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
        assert types == ["session.created", "message.user", "session.status",
                         "session.terminal"], types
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
def test_legacy_pure_text_prompt_requests_without_tools(text, monkeypatch):
    """集成（fake provider，零费用）：**legacy 策略** 下纯文本 ⇒ 请求 payload 无 tools。

    V5=A 起默认策略改为「默认给工具」；本用例用 `EUREKA_TOOL_POLICY=legacy` 显式
    回退旧硬门，校验 legacy 分支逐字保持旧行为（对照与事故回退）。
    """
    monkeypatch.setenv("EUREKA_TOOL_POLICY", "legacy")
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
    "Reply with exactly: OK",
    "What is 2+2?",
])
def test_default_policy_offers_tools_for_pure_text(text, monkeypatch):
    """V5=A 默认策略：纯文本也提供工具（payload 含 tools），但模型不调用则无 tool.*。

    `tool_intent` 字段仍为 False（词表未命中＝观测事实），证明「工具可见」与
    「词表意图」已解耦（默认给工具，诊断字段不丢）。
    """
    monkeypatch.delenv("EUREKA_TOOL_POLICY", raising=False)
    server = FakeOpenAIServer(mode="tool").start()
    rt = _make_runtime(runner=ModelRunner(api_key="test-key", base_url=server.base_url))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, text)[0] == 202
        assert _wait_terminal(rt, sid)

        assert len(server.requests) == 1, server.requests
        payload = server.requests[0]
        assert payload.get("tools") == TOOL_SPECS, "V5=A：默认给工具"
        assert payload.get("tool_choice") == "auto", payload.keys()

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert "tool.call" not in types, types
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
        assert types == ["session.created", "message.user", "session.status",
                         "message.assistant", "part.text", "session.terminal"], types
        # 双形分支（默认单条形态）：不逐 token churn
        _assert_single_form(rows)

        assistant = rows[3]["data"]
        assert assistant["text"] == "A1-OK"
        assert assistant["stream"] is True
        assert isinstance(assistant["ttft_ms"], int) and assistant["ttft_ms"] >= 0
        assert assistant["chunks"] >= 3, assistant

        assert rows[4]["data"]["text"] == "A1-OK"
        assert rows[-1]["data"]["reason"] == "completed"
        assert rows[-1]["data"]["error_code"] is None
    finally:
        _stop_runtime(rt)
        server.stop()


def test_streaming_midstream_break_interrupts_without_part_text(monkeypatch):
    """Mid-stream break（已 reasoning/未 text）→ 不重试、不写半截文本，单次收口 interrupted。

    wave-8a：默认总尝试次数 3→7，而流中断属可重试错误——本用例只验**收口语义**
    （5s 窗口内收口、不落半截文本），不验重试轮数；显式固定 attempts=1 隔离重试策略。
    模块17 §0.4-5：provider 流断是瞬态 → interrupted(resumable=true)，非 failed。
    """
    monkeypatch.setenv("EUREKA_MODEL_RETRY_ATTEMPTS", "1")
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
        # 模块17 §0.4-5：流断（model_stream_incomplete）属瞬态 → interrupted(resumable=true)；
        # ttft 等明细留在 probe（terminal.classify）/last_error，不进 interrupted 终态。
        assert terminal["data"]["reason"] == "interrupted"
        assert terminal["data"]["error_code"] is None
        assert terminal["data"]["resumable"] is True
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
        # F701-a: all tool.call first, then execute/append results -> results after both calls.
        assert calls[0]["seq"] + 1 == calls[1]["seq"], [r["seq"] for r in calls]
        # 模块17 §0.4-8：工具执行前后会落 suspend `session.status` 观测帧，故 result 不再
        # 紧邻 calls[1]；语义仍为「结果按同序回填」+ 全局 seq 连续（见下方断言）。
        assert results[0]["seq"] < results[1]["seq"], [r["seq"] for r in results]
        for call, result in zip(calls, results):
            assert result["causation_id"] == call["event_id"]

        assert [row["seq"] for row in rows] == list(range(len(rows)))
        assert assistants[-1]["data"]["text"] == "F701-MULTI-TOOL-OK"
        assert rows[-1]["data"]["reason"] == "completed"
        assert len(server.requests) == 2
    finally:
        _stop_runtime(rt)
        server.stop()


def test_three_parallel_task_calls_all_recorded_and_terminal(monkeypatch):
    """F701-a: one response with 3 task tool_calls -> 3 tool.call (all before any result) + 3 results + terminal."""
    # V5=A 默认给工具会让 task 子会话（prompt "reply ok"，无词表意图）也拿到工具，
    # 与多轮 fake provider 相互作用产生递归；本用例专测「N 个 task 调用录制」，
    # 故显式走 legacy（父 prompt 含 task/tool 词表→仍给工具；子 prompt 无意图→不给）。
    monkeypatch.setenv("EUREKA_TOOL_POLICY", "legacy")
    server = FakeOpenAIServer(mode="multi_task").start()
    rt = _make_runtime(runner=_streaming_runner(server))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "call the task tool three times")[0] == 202
        assert _wait_terminal(rt, sid, timeout=30.0)

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        calls = [r for r in rows if r["type"] == "tool.call"]
        results = [r for r in rows if r["type"] == "tool.result"]
        assert len(calls) == 3, types
        assert len(results) == 3, types
        last_call_idx = max(i for i, r in enumerate(rows) if r["type"] == "tool.call")
        first_result_idx = min(i for i, r in enumerate(rows) if r["type"] == "tool.result")
        assert last_call_idx < first_result_idx, "all tool.call must precede results (record-before-execute)"
        assert [r["data"]["tool_call_id"] for r in calls] == ["call_task_0", "call_task_1", "call_task_2"]
        assert all(r["data"]["ok"] is True for r in results), results
        assert rows[-1]["type"] == "session.terminal"
        assert rows[-1]["data"]["reason"] == "completed"
    finally:
        _stop_runtime(rt)
        server.stop()


def test_six_parallel_task_calls_all_recorded_and_terminal(monkeypatch):
    """F701-a: one response with 6 task tool_calls -> 6 tool.call + 6 results + terminal (none dropped)."""
    monkeypatch.setenv("EUREKA_TOOL_POLICY", "legacy")
    server = FakeOpenAIServer(mode="multi_task", task_calls=6).start()
    rt = _make_runtime(runner=_streaming_runner(server))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "call the task tool six times")[0] == 202
        assert _wait_terminal(rt, sid, timeout=60.0)

        rows = _events(rt, sid)
        calls = [r for r in rows if r["type"] == "tool.call"]
        results = [r for r in rows if r["type"] == "tool.result"]
        assert len(calls) == 6, [r["type"] for r in rows]
        assert len(results) == 6, [r["type"] for r in rows]
        assert [c["data"]["tool_call_id"] for c in calls] == [f"call_task_{i}" for i in range(6)]
        assert all(r["data"]["ok"] is True for r in results), results
        assert rows[-1]["type"] == "session.terminal"
        assert rows[-1]["data"]["reason"] == "completed"
    finally:
        _stop_runtime(rt)
        server.stop()


def test_eight_parallel_task_calls_all_recorded(monkeypatch):
    """F701-a: 8 task tool_calls in one response -> 8 tool.call + 8 results + terminal (no cap/drop)."""
    monkeypatch.setenv("EUREKA_TOOL_POLICY", "legacy")
    server = FakeOpenAIServer(mode="multi_task", task_calls=8).start()
    rt = _make_runtime(runner=_streaming_runner(server))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "call the task tool eight times")[0] == 202
        assert _wait_terminal(rt, sid, timeout=90.0)
        rows = _events(rt, sid)
        calls = [r for r in rows if r["type"] == "tool.call"]
        results = [r for r in rows if r["type"] == "tool.result"]
        assert len(calls) == 8, [r["type"] for r in rows]
        assert len(results) == 8, [r["type"] for r in rows]
        assert all(r["data"]["ok"] is True for r in results), results
        assert rows[-1]["type"] == "session.terminal"
        assert rows[-1]["data"]["reason"] == "completed"
    finally:
        _stop_runtime(rt)
        server.stop()


class _FailSecondCallPort(FakeEventPort):
    """在第 2 个 tool.call 的 append 上注入 ExecutionError，验证 fail-closed（不静默丢）。"""

    def __init__(self) -> None:
        super().__init__()
        self._tool_calls = 0

    def append(self, env):
        if getattr(env, "type", None) == "tool.call":
            self._tool_calls += 1
            if self._tool_calls >= 2:
                raise ExecutionError("EUREKA_SHARD_DOWN", "injected tool.call append failure")
        return super().append(env)


def test_tool_call_append_failure_fails_closed(monkeypatch):
    """F701-a: tool.call append 失败必须 fail-closed —— 写 terminal(failed)，不得停在无声 busy。"""
    monkeypatch.setenv("EUREKA_TOOL_POLICY", "legacy")
    server = FakeOpenAIServer(mode="multi_task", task_calls=6).start()
    port = _FailSecondCallPort()
    rt = _make_runtime(event_port=port, runner=_streaming_runner(server))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "call the task tool six times")[0] == 202
        assert _wait_terminal(rt, sid, timeout=30.0)
        rows = _events(rt, sid)
        calls = [r for r in rows if r["type"] == "tool.call"]
        terms = [r for r in rows if r["type"] == "session.terminal"]
        assert len(calls) == 1, [r["type"] for r in rows]
        assert len(terms) == 1, [r["type"] for r in rows]
        assert terms[0]["data"]["reason"] == "failed", terms[0]
    finally:
        _stop_runtime(rt)
        server.stop()


def test_multi_round_no_default_tool_round_limit():
    """F701-a: default has NO tool/model round limit -- 6 tool rounds not rejected, completes."""
    server = FakeOpenAIServer(mode="multi_round", max_rounds=6).start()
    rt = _make_runtime(runner=_streaming_runner(server))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "调用 f701_echo 工具反复执行")[0] == 202
        assert _wait_terminal(rt, sid)

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert types.count("tool.call") == 6, types
        assert types.count("tool.result") == 6, types
        terminal = rows[-1]
        assert terminal["type"] == "session.terminal"
        assert terminal["data"]["reason"] == "completed", terminal
        assert terminal["data"].get("error_code") != "TOOL_ROUND_LIMIT"
        assert len(server.requests) == 7, "6 tool rounds + 1 final text"
    finally:
        _stop_runtime(rt)
        server.stop()


def test_env_limit_keys_do_not_reject_tools():
    """F701-a: even if legacy env limit keys are set, tools are not rejected (caps disabled)."""
    server = FakeOpenAIServer(mode="multi_round", max_rounds=5).start()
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
        assert types.count("tool.call") == 5, types
        assert rows[-1]["data"]["reason"] == "completed"
        assert rows[-1]["data"].get("error_code") != "TOOL_ROUND_LIMIT"
    finally:
        _stop_runtime(rt)
        server.stop()


def test_tool_call_appended_before_dispatch():
    """F701-a (red-first): at dispatch time the matching tool.call MUST already be in the stream."""
    server = FakeOpenAIServer(mode="tool").start()
    rt = _make_runtime(runner=_streaming_runner(server))
    import execution as _execution

    seen = {"calls_at_dispatch": None}
    real = _execution.dispatch_tool

    def _spy(name, arguments, context=None):
        sid = context["session"].session_id
        rows = rt["event_port"].events_for(sid)
        seen["calls_at_dispatch"] = [r for r in rows if r["type"] == "tool.call"]
        return real(name, arguments, context=context)

    try:
        sid = new_session_id()
        _create(rt, sid)
        with mock.patch.object(_execution, "dispatch_tool", side_effect=_spy):
            assert _prompt(rt, sid, "Use the f701_echo tool with value: hello")[0] == 202
            assert _wait_terminal(rt, sid)
        calls = seen["calls_at_dispatch"]
        assert calls, "no tool.call present at dispatch time (record-after-execute = counterfactual)"
        assert len(calls) == 1 and calls[0]["data"]["name"] == "f701_echo"
    finally:
        _stop_runtime(rt)
        server.stop()


def test_tool_dispatch_exception_writes_failed_result_and_terminal():
    """F701-a: a dispatch exception must NOT drop the call -- tool.call + ok=false result + terminal."""
    server = FakeOpenAIServer(mode="tool").start()
    rt = _make_runtime(runner=_streaming_runner(server))
    import execution as _execution

    def _boom(name, arguments, context=None):
        raise RuntimeError("dispatch exploded")

    try:
        sid = new_session_id()
        _create(rt, sid)
        with mock.patch.object(_execution, "dispatch_tool", side_effect=_boom):
            assert _prompt(rt, sid, "Use the f701_echo tool with value: hello")[0] == 202
            assert _wait_terminal(rt, sid)
        rows = _events(rt, sid)
        calls = [r for r in rows if r["type"] == "tool.call"]
        results = [r for r in rows if r["type"] == "tool.result"]
        assert len(calls) == 1, [r["type"] for r in rows]
        assert len(results) == 1, [r["type"] for r in rows]
        assert results[0]["data"]["ok"] is False
        assert results[0]["data"]["error_code"] == "tool_dispatch_exception"
        assert rows[-1]["type"] == "session.terminal"
    finally:
        _stop_runtime(rt)
        server.stop()


def test_ensure_turn_terminal_fallback_no_idle_without_terminal():
    """F701-a: terminal fallback -- writes real terminal when missing; idempotent when present."""
    server = FakeOpenAIServer(mode="ok").start()
    rt = _make_runtime(runner=_streaming_runner(server))
    try:
        sid = new_session_id()
        _create(rt, sid)
        svc = rt["service"]
        sess = svc._sessions[sid]
        with sess.lock:
            sess.state = "busy"
            sess.active_message_id = "msg_fallback"
        svc._ensure_turn_terminal(sess, "msg_fallback")
        terms = [r for r in rt["event_port"].events_for(sid)
                 if r["type"] == "session.terminal"]
        assert len(terms) == 1 and terms[0]["data"]["reason"] == "completed", terms
        svc._ensure_turn_terminal(sess, "msg_fallback")  # idempotent
        terms2 = [r for r in rt["event_port"].events_for(sid)
                  if r["type"] == "session.terminal"]
        assert len(terms2) == 1, "already-terminal must not be rewritten"
    finally:
        _stop_runtime(rt)
        server.stop()


# ====================================================== F. E2 delta_sink（G06）
LIFECYCLE_TYPES = ("part.text.started", "part.text.delta", "part.text.ended")


def _assert_single_form(rows):
    """默认单条形态：无任何 delta 生命周期事件（双形之一）。"""
    types = [r["type"] for r in rows]
    assert not any(t in types for t in LIFECYCLE_TYPES), types
    assert types.count("part.text") <= 1, types
    return types


def _assert_lifecycle_form(rows, expected_text):
    """生命周期形态：started -> delta* -> ended；双形互斥（不发单条 part.text）。"""
    types = [r["type"] for r in rows]
    assert "part.text.started" in types and "part.text.ended" in types, types
    assert "part.text.delta" in types, types
    assert types.count("part.text.started") == 1, types
    assert types.count("part.text.ended") == 1, types
    assert "part.text" not in types, "双形互斥：生命周期形不得再发单条 part.text"
    assert types.index("part.text.started") < types.index("part.text.ended"), types
    ended = [r for r in rows if r["type"] == "part.text.ended"][0]
    assert ended["data"]["text"] == expected_text, ended["data"]
    return types


class _DeltaStubRunner:
    """确定性流式 stub：逐片同步回调 on_delta，返回 ModelResponse（零网络）。"""

    stream = True

    def __init__(self, pieces, interval_s: float = 0.0):
        self._pieces = list(pieces)
        self._interval = float(interval_s)

    def status(self):
        return {"mode": "active", "blocked_reason": None, "stream": True}

    def chat(self, messages, *, tools=None, tool_choice=None, cancel=None, on_delta=None):
        started = time.monotonic()
        for piece in self._pieces:
            if self._interval:
                time.sleep(self._interval)
            if cancel is not None and cancel.is_set():
                raise ModelCancelled(0, None)
            if on_delta is not None:
                on_delta(piece)
        text = "".join(self._pieces)
        return ModelResponse(
            text=text, tool_calls=[],
            usage={"prompt_tokens": 1, "completion_tokens": len(text),
                   "total_tokens": 1 + len(text)},
            latency_ms=int((time.monotonic() - started) * 1000), http_status=200,
            model="deepseek-flash", ttft_ms=0, stream=True, chunks=len(self._pieces))


class _DualDeltaStubRunner:
    """确定性流式 stub：先逐片去 reasoning、再逐片去 text（零网络）。

    ``on_reasoning`` 形参必须显式存在，``_runner_accepts_on_reasoning`` 按签名探测。
    """

    stream = True

    def __init__(self, reasoning_pieces, text_pieces):
        self._reasoning = list(reasoning_pieces)
        self._text = list(text_pieces)

    def status(self):
        return {"mode": "active", "blocked_reason": None, "stream": True}

    def chat(self, messages, *, tools=None, tool_choice=None, cancel=None,
             on_delta=None, on_reasoning=None):
        started = time.monotonic()
        for piece in self._reasoning:
            if cancel is not None and cancel.is_set():
                raise ModelCancelled(0, None)
            if on_reasoning is not None:
                on_reasoning(piece)
        for piece in self._text:
            if cancel is not None and cancel.is_set():
                raise ModelCancelled(0, None)
            if on_delta is not None:
                on_delta(piece)
        text = "".join(self._text)
        return ModelResponse(
            text=text, tool_calls=[],
            usage={"prompt_tokens": 1, "completion_tokens": len(text),
                   "total_tokens": 1 + len(text)},
            latency_ms=int((time.monotonic() - started) * 1000), http_status=200,
            model="deepseek-flash", ttft_ms=0, stream=True,
            chunks=len(self._reasoning) + len(self._text))


def _run_delta_turn(runner, *, delta_sink, delta_cfg=None):
    rt = _make_runtime(runner=runner, delta_sink=delta_sink, delta_cfg=delta_cfg)
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "stream this")[0] == 202
        assert _wait_terminal(rt, sid)
        return rt["event_port"].events_for(sid)
    finally:
        _stop_runtime(rt)


def test_delta_sink_lifecycle_events_and_ordering():
    runner = _DeltaStubRunner(["Hello ", "world ", "from ", "delta ", "sink ", "ok."])
    rows = _run_delta_turn(runner, delta_sink=True,
                           delta_cfg={"start_ms": 0, "start_chars": 4,
                                      "flush_ms": 0, "flush_chars": 4})
    full = "Hello world from delta sink ok."
    types = _assert_lifecycle_form(rows, full)
    ai = types.index("message.assistant")
    assert types.index("part.text.started") < ai, "lifecycle parts precede message.assistant"
    assert types.index("part.text.ended") < ai, types
    assert types[-1] == "session.terminal", types
    assistant = [r for r in rows if r["type"] == "message.assistant"][0]
    assert assistant["data"]["text"] == full


def test_delta_sink_short_reply_single_form_zero_delta():
    """短回复：默认起始窗口内完成 => 不提交生命周期 => 单条 part.text（≈0 额外写）。"""
    runner = _DeltaStubRunner(["ok"])
    rows = _run_delta_turn(runner, delta_sink=True)  # 默认窗口 start_ms=180/start_chars=48
    types = _assert_single_form(rows)
    assert types.count("part.text") == 1, types


def test_delta_sink_off_preserves_legacy_single_form():
    """RED 反事实：delta_sink=False（回退）=> 无生命周期事件（逐字旧行为）。"""
    runner = _DeltaStubRunner(["Hello ", "world ", "again ", "and ", "again"])
    rows = _run_delta_turn(runner, delta_sink=False,
                           delta_cfg={"start_ms": 0, "start_chars": 1,
                                      "flush_ms": 0, "flush_chars": 1})
    types = _assert_single_form(rows)
    assert types.count("part.text") == 1, types


def test_delta_sink_projects_to_readmodel_with_stub_and_idempotency():
    """S9：真实 delta-on 回合 -> readmodel 投影（parts 先于 message.assistant -> 骨架行）。"""
    runner = _DeltaStubRunner(["ab", "cd", "ef"])
    rows = _run_delta_turn(runner, delta_sink=True,
                           delta_cfg={"start_ms": 0, "start_chars": 1,
                                      "flush_ms": 0, "flush_chars": 1})
    tmp = tempfile.mkdtemp(prefix="e2_rm_")
    projector = ReadModelProjector(os.path.join(tmp, "rm.db"))
    try:
        counts = projector.apply_many(rows)
        assert counts["skipped_out_of_order"] == 0, counts
        snap = projector.snapshot()
        text_parts = [p for p in snap["rm_part"] if p["type"] == "text"]
        assert len(text_parts) == 1, text_parts
        payload = json.loads(text_parts[0]["data"])
        assert payload["text"] == "abcdef", payload
        assert payload.get("ended") is True, payload
        asst_msgs = [m for m in snap["rm_message"] if m["role"] == "assistant"]
        assert len(asst_msgs) == 1, "message.assistant 晚到须并入骨架行，不得重复"
        assert json.loads(asst_msgs[0]["data"])["chunks"] >= 1
        # 追加合成事件：重复 started / ended 后 delta => 幂等 + 互斥（文本不变）
        base_seq = max(int(r["seq"]) for r in rows)
        mid = text_parts[0]["message_id"]
        pid = text_parts[0]["part_id"]
        agg = text_parts[0]["session_id"]
        extra = [
            {"event_id": "evt_dup000000000000000000", "aggregate_id": agg,
             "seq": base_seq + 1, "type": "part.text.started",
             "data": {"message_id": mid, "part_id": pid}},
            {"event_id": "evt_dup000000000000000001", "aggregate_id": agg,
             "seq": base_seq + 2, "type": "part.text.delta",
             "data": {"message_id": mid, "part_id": pid, "text": "ZZZ", "index": 0}},
            {"event_id": "evt_dup000000000000000002", "aggregate_id": agg,
             "seq": base_seq + 3, "type": "part.text.ended",
             "data": {"message_id": mid, "part_id": pid}},
        ]
        projector.apply_many(extra)
        snap2 = projector.snapshot()
        p2 = [p for p in snap2["rm_part"] if p["part_id"] == pid][0]
        assert json.loads(p2["data"])["text"] == "abcdef", p2
    finally:
        projector.close()
        shutil.rmtree(tmp, ignore_errors=True)

# ====================================================== G. R-9 / R-1-b（残差叶 C）
def test_delta_sink_byte_budget_reduces_delta_rows():
    """R-9：字节预算（>=256B 或 >=120ms 才 flush）显著少于固定字符触发。"""
    pieces = ["ab"] * 200  # 400 UTF-8 bytes
    byte_rows = _run_delta_turn(
        _DeltaStubRunner(pieces), delta_sink=True,
        delta_cfg={"start_ms": 0, "start_chars": 4, "flush_ms": 0,
                   "flush_chars": 0, "flush_bytes": 256, "max_delta_rows": 8})
    byte_deltas = [r for r in byte_rows if r["type"] == "part.text.delta"]
    char_rows = _run_delta_turn(
        _DeltaStubRunner(list(pieces)), delta_sink=True,
        delta_cfg={"start_ms": 0, "start_chars": 4, "flush_ms": 0,
                   "flush_chars": 4})
    char_deltas = [r for r in char_rows if r["type"] == "part.text.delta"]
    assert len(byte_deltas) >= 2, [r["type"] for r in byte_rows]
    assert len(byte_deltas) < len(char_deltas), (len(byte_deltas), len(char_deltas))
    ended = [r for r in byte_rows if r["type"] == "part.text.ended"][0]
    assert ended["data"]["text"] == "ab" * 200, len(ended["data"]["text"])


def test_delta_sink_row_budget_caps_delta_rows():
    """R-9（2026-12-07 修订）：行预算不再是硬上限——达到后按时间放宽节奏（永不停流）。

    无间隔突发（片间 ~0ms）在阈值达到后因 interval>0 被合并，最终随 finalize 一次落账
    ⇒ 突发仍 <=预算+1；且全文不丢字（下方 ended 断言）。
    """
    rows = _run_delta_turn(
        _DeltaStubRunner(["xy"] * 30), delta_sink=True,
        delta_cfg={"start_ms": 0, "start_chars": 1, "flush_ms": 20,
                   "flush_chars": 0, "flush_bytes": 1, "max_delta_rows": 3})
    deltas = [r for r in rows if r["type"] == "part.text.delta"]
    assert len(deltas) <= 4, len(deltas)  # 突发合并：max_delta_rows(3) + finalize 1
    ended = [r for r in rows if r["type"] == "part.text.ended"][0]
    assert ended["data"]["text"] == "xy" * 30



def _create_with_metadata(rt, metadata, session_id):
    body = {"agent": "eureka", "model": dict(_MODEL), "session_id": session_id}
    if metadata is not None:
        body["metadata"] = metadata
    return _request(rt, "POST", "/session", body)


def _created_data(rt, sid):
    rows = [r for r in _events(rt, sid) if r["type"] == "session.created"]
    assert len(rows) == 1, [r["type"] for r in rows]
    data = rows[0]["data"]
    if isinstance(data, str):
        data = json.loads(data)
    return data


def test_session_kind_projected_to_info_and_data_when_spawn():
    rt = _make_runtime(runner=_DeltaStubRunner(["ok"]))
    try:
        sid = new_session_id()
        st, _body = _create_with_metadata(rt, {"session_kind": "spawn", "title": "t"}, sid)
        assert st in (200, 201), st
        data = _created_data(rt, sid)
        assert data.get("session_kind") == "spawn", data
        assert data["info"].get("session_kind") == "spawn", data["info"]
        # 不塞进父子锚白名单 metadata
        assert "session_kind" not in (data["info"].get("metadata") or {}), data["info"]
    finally:
        _stop_runtime(rt)


def test_session_kind_absent_when_missing_or_unknown():
    rt = _make_runtime(runner=_DeltaStubRunner(["ok"]))
    try:
        sid_absent = new_session_id()
        assert _create_with_metadata(rt, None, sid_absent)[0] in (200, 201)
        data_absent = _created_data(rt, sid_absent)
        assert "session_kind" not in data_absent, data_absent
        assert "session_kind" not in data_absent["info"], data_absent["info"]

        sid_unknown = new_session_id()
        assert _create_with_metadata(
            rt, {"session_kind": "bogus"}, sid_unknown)[0] in (200, 201)
        data_unknown = _created_data(rt, sid_unknown)
        assert "session_kind" not in data_unknown, data_unknown
        assert "session_kind" not in data_unknown["info"], data_unknown["info"]
    finally:
        _stop_runtime(rt)


# ====================================================== H. 思考链（reasoning）
def test_reasoning_nonstream_single_part_and_usage():
    """非流式：单条 part.reasoning；message.assistant.reasoning；usage.reasoning_tokens 透传。"""
    server = FakeOpenAIServer(mode="reasoning").start()
    rt = _make_runtime(runner=ModelRunner(api_key="test-key", base_url=server.base_url,
                                          stream=False))
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "think then answer")[0] == 202
        assert _wait_terminal(rt, sid)

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        reasoning_rows = [row for row in rows if row["type"] == "part.reasoning"]
        assert len(reasoning_rows) == 1, types
        assert reasoning_rows[0]["data"]["type"] == "reasoning", reasoning_rows[0]
        assert reasoning_rows[0]["data"]["text"] == REASONING_CONTENT, reasoning_rows[0]
        assert types.count("part.text") == 1, types

        assistant = [row for row in rows if row["type"] == "message.assistant"][0]
        assert assistant["data"]["text"] == REASONING_TEXT, assistant["data"]
        assert assistant["data"]["reasoning"] == REASONING_CONTENT, assistant["data"]
        assert assistant["data"]["usage"]["reasoning_tokens"] == 7, assistant["data"]["usage"]
        assert assistant["data"]["usage"]["cache"] == {"read": 5}, assistant["data"]["usage"]

        # reasoning part 不进入 node.parts 投影（对外 message 只投影 text part）。
        page = rt["service"].messages(sid, -1, 200)
        assistant_nodes = [m for m in page["messages"] if m["role"] == "assistant"]
        assert assistant_nodes, page
        parts = assistant_nodes[0]["parts"]
        assert all(part.get("type") != "reasoning" for part in parts), parts
        assert types[-1] == "session.terminal", types
    finally:
        _stop_runtime(rt)
        server.stop()


def test_reasoning_stream_lifecycle_and_independent_part_id():
    """流式：part.reasoning.started/delta/ended；ended 全文；与 text 各自 part_id。"""
    server = FakeOpenAIServer(mode="reasoning").start()
    rt = _make_runtime(runner=_streaming_runner(server), delta_sink=True,
                       delta_cfg={"start_ms": 0, "start_chars": 1,
                                  "flush_ms": 0, "flush_chars": 1})
    try:
        sid = new_session_id()
        _create(rt, sid)
        assert _prompt(rt, sid, "think then answer")[0] == 202
        assert _wait_terminal(rt, sid)

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert "part.reasoning.started" in types, types
        assert "part.reasoning.delta" in types, types
        assert "part.reasoning.ended" in types, types
        assert types.count("part.reasoning.started") == 1, types
        assert types.count("part.reasoning.ended") == 1, types

        started = [row for row in rows if row["type"] == "part.reasoning.started"][0]
        reasoning_pid = started["data"]["part_id"]
        assert started["data"]["type"] == "reasoning", started
        ended = [row for row in rows if row["type"] == "part.reasoning.ended"][0]
        assert ended["data"]["text"] == REASONING_CONTENT, ended["data"]
        assert ended["data"]["part_id"] == reasoning_pid, ended
        reason_rows = [row for row in rows if row["type"].startswith("part.reasoning.")]
        assert all(row["data"]["part_id"] == reasoning_pid for row in reason_rows), reason_rows

        # 与 text part 各自独立：text 生命周期 part_id 必须不同。
        text_started = [row for row in rows if row["type"] == "part.text.started"]
        if text_started:
            assert text_started[0]["data"]["part_id"] != reasoning_pid, text_started[0]
        # 无 part.text 混入 reasoning：reasoning 携带的文本不含最终答案。
        assert all(REASONING_TEXT not in row["data"].get("text", "")
                   for row in reason_rows), reason_rows

        assistant = [row for row in rows if row["type"] == "message.assistant"][0]
        assert assistant["data"]["text"] == REASONING_TEXT, assistant["data"]
        assert assistant["data"]["reasoning"] == REASONING_CONTENT, assistant["data"]

        page = rt["service"].messages(sid, -1, 200)
        assistant_nodes = [m for m in page["messages"] if m["role"] == "assistant"]
        assert assistant_nodes, page
        assert all(part.get("type") != "reasoning"
                   for part in assistant_nodes[0]["parts"]), assistant_nodes[0]["parts"]
    finally:
        _stop_runtime(rt)
        server.stop()


# ====================================================== I. 思考链尾部乱序（leafK）
def test_reasoning_before_text_tail_full_budget():
    """R-9（2026-12-07 修订）：行阈值达到后 reasoning 尾部被放宽节奏缓冲（不再停流），
    但首条 text 增量到达时必须先把 reasoning 尾部收口（ended 先于 text.started）。"""
    runner = _DualDeltaStubRunner(["R"] * 20, ["T"] * 5)
    rows = _run_delta_turn(runner, delta_sink=True,
                           delta_cfg={"start_ms": 0, "start_chars": 1,
                                      "flush_ms": 30, "flush_chars": 1,
                                      "max_delta_rows": 2})
    types = [r["type"] for r in rows]
    ended_idx = types.index("part.reasoning.ended")
    text_started_idx = types.index("part.text.started")
    assert ended_idx < text_started_idx, (
        f"reasoning.ended 必须在 text.started 之前：{types}")
    ended = rows[ended_idx]
    assert ended["data"]["text"] == "R" * 20, ended["data"]


def test_reasoning_before_text_short_reasoning():
    """短 reasoning（<默认 start_chars）尾部也不得晚于本 step text。"""
    runner = _DualDeltaStubRunner(["R"] * 20, ["T" * 60])
    rows = _run_delta_turn(runner, delta_sink=True)  # 默认阈值
    types = [r["type"] for r in rows]
    ended_idx = types.index("part.reasoning.ended")
    text_started_idx = types.index("part.text.started")
    assert ended_idx < text_started_idx, (
        f"reasoning.ended 必须在 text.started 之前：{types}")
    ended = rows[ended_idx]
    assert ended["data"]["text"] == "R" * 20, ended["data"]
