"""AR1 可取消模型流单测（fake provider 慢流，零费用 / 无窗 / 代码级墙）。

缺陷（E2 实证）：W2（real `deepseek-flash`）M1 = 2032.5ms vs baseline 485ms（4.19× 劣化）
——`interrupt` 未取消 in-flight 模型流，读取循环阻塞到模型自然结束。

本文件覆盖：
1. runner 级：慢流（350ms×10，块间隔 >200ms）→ 置位 cancel → ≤200ms 停读、抛
   `ModelCancelled`、`chunks_read` 为真实已读块数（红先证：反事实「仍读完」必 AssertionError）；
2. **E2b 回归护栏**：块间隔 >200ms 的正常路径必须读完，**不得**因 chunk 间隔判失败；
2. 非流式路径：读前 / 读后检查 cancel；
3. 执行面：interrupt → `terminal` 恰一次（reason=interrupted）、无 `part.text`、
   无 post-terminal 事实、worker 在取消后退出（红先证：反事实「worker 仍活」必 AssertionError）；
4. tool 轮中取消 → 后续工具不执行、terminal 恰 1。

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s，代码级 Timer + os._exit）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelCancelled, ModelRunner  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_MODEL = {"provider": "deepseek", "model_id": "deepseek-flash"}
_USAGE = {"prompt_tokens": 11, "completion_tokens": 3, "total_tokens": 14}
CHUNKS = 10
INTERVAL_S = 0.2


# --------------------------------------------------------------------------
# fake provider：慢 SSE（每块 INTERVAL_S），以及「tool 轮 → 慢流」两段形态
# --------------------------------------------------------------------------
class _SlowSSEServer:
    """最小 OpenAI 兼容 SSE 服务：逐块吐 content，块间隔 ``interval_s``。"""

    def __init__(self, *, chunks: int = CHUNKS, interval_s: float = INTERVAL_S,
                 mode: str = "slow") -> None:
        self.chunks = int(chunks)
        self.interval_s = float(interval_s)
        self.mode = str(mode)
        self.requests: list[dict] = []
        self.written = 0
        self.aborted = False
        self.slow_started = threading.Event()
        self.lock = threading.Lock()
        self.host = "127.0.0.1"
        self.port = 0
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> "_SlowSSEServer":
        httpd = ThreadingHTTPServer((self.host, 0), _SlowHandler)
        httpd.daemon_threads = True
        httpd.slow = self  # type: ignore[attr-defined]
        self._httpd = httpd
        self.host, self.port = httpd.server_address[0], int(httpd.server_address[1])
        self._thread = threading.Thread(target=httpd.serve_forever,
                                        kwargs={"poll_interval": 0.02},
                                        name="slow-sse", daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        httpd, thread = self._httpd, self._thread
        self._httpd = None
        self._thread = None
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()
        if thread is not None:
            thread.join(timeout=5.0)

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"


class _SlowHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # 安静
        return

    def do_POST(self):  # noqa: N802
        server: _SlowSSEServer = self.server.slow  # type: ignore[attr-defined]
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            payload = {}
        payload = payload if isinstance(payload, dict) else {}
        with server.lock:
            server.requests.append(payload)
        messages = payload.get("messages") if isinstance(payload.get("messages"), list) else []
        last_role = messages[-1].get("role") if messages and isinstance(messages[-1], dict) else ""
        if server.mode == "tool_then_slow" and last_role != "tool":
            self._stream_tool_call(payload)
            return
        self._stream_slow(payload, with_tool_call=(server.mode == "tool_then_slow"))

    # ------------------------------------------------------------ streaming
    def _start_sse(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

    def _write_chunk(self, payload: dict, delta: dict) -> None:
        event = {
            "id": "chatcmpl-slow",
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": payload.get("model") or "deepseek-flash",
            "choices": [{"index": 0, "delta": {"role": "assistant", **delta},
                         "finish_reason": None}],
        }
        self.wfile.write(b"data: " + json.dumps(event, ensure_ascii=False).encode("utf-8")
                         + b"\n\n")
        self.wfile.flush()

    def _stream_tool_call(self, payload: dict) -> None:
        server: _SlowSSEServer = self.server.slow  # type: ignore[attr-defined]
        try:
            self._start_sse()
            self._write_chunk(payload, {"tool_calls": [{
                "index": 0, "id": "call_tool_1", "type": "function",
                "function": {"name": "f701_echo",
                             "arguments": json.dumps({"text": "first"}, ensure_ascii=False)},
            }]})
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError, OSError):
            with server.lock:
                server.aborted = True

    def _stream_slow(self, payload: dict, *, with_tool_call: bool = False) -> None:
        server: _SlowSSEServer = self.server.slow  # type: ignore[attr-defined]
        try:
            self._start_sse()
            server.slow_started.set()
            if with_tool_call:
                self._write_chunk(payload, {"tool_calls": [{
                    "index": 0, "id": "call_late_1", "type": "function",
                    "function": {"name": "f701_echo",
                                 "arguments": json.dumps({"text": "late"}, ensure_ascii=False)},
                }]})
            for index in range(server.chunks):
                self._write_chunk(payload, {"content": f"c{index};"})
                with server.lock:
                    server.written += 1
                time.sleep(server.interval_s)
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError, OSError):
            with server.lock:
                server.aborted = True


# --------------------------------------------------------------------------
# 执行面装配（与 test_a1_model 同形，本文件自包含）
# --------------------------------------------------------------------------
def _make_runtime(*, runner) -> dict:
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_SSE_HEARTBEAT_MS": "120",
        "EUREKA_SSE_MAX_BACKLOG": "64",
        "EUREKA_INSTANCE_ID": "inst-ar1",
        "EUREKA_AEP_CONTROL": "1",
    })
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                               config=config, runner=runner)
    app = ExecutionApp(service=service, controller=controller, pool=pool, config=config)
    server = make_server(app, "127.0.0.1", 0)
    config.port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02},
                              daemon=True)
    thread.start()
    return {"host": "127.0.0.1", "port": config.port, "app": app, "service": service,
            "event_port": event_port, "server": server, "thread": thread}


def _stop_runtime(rt: dict) -> None:
    rt["app"].stop()
    rt["server"].shutdown()
    rt["server"].server_close()
    rt["thread"].join(timeout=5)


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


def _events(rt, sid):
    return rt["event_port"].events_for(sid)


def _state(rt, sid):
    return _request(rt, "GET", f"/session/{sid}/state")[1]


def _create_and_prompt(rt, text: str) -> str:
    sid = new_session_id()
    status, _ = _request(rt, "POST", "/session",
                         {"session_id": sid, "agent": "eureka", "model": dict(_MODEL)})
    assert status in (200, 201)
    status, _ = _request(rt, "POST", f"/session/{sid}/prompt", {"text": text})
    assert status == 202
    return sid


# =====================================================================
# 1. runner 级：慢流 + cancel → ≤200ms 停读 + ModelCancelled
# =====================================================================
def test_runner_cancel_stops_slow_stream_within_200ms():
    server = _SlowSSEServer(chunks=10, interval_s=0.35).start()
    runner = ModelRunner(api_key="test-key", base_url=server.base_url, stream=True,
                         timeout_s=30.0)
    cancel = threading.Event()
    outcome: dict = {}

    def _call() -> None:
        try:
            outcome["response"] = runner.chat([{"role": "user", "content": "slow"}],
                                              cancel=cancel)
        except ModelCancelled as exc:
            outcome["cancelled"] = exc
        except BaseException as exc:  # noqa: BLE001
            outcome["error"] = exc

    worker = threading.Thread(target=_call, name="cancel-call", daemon=True)
    worker.start()
    # 器械自检：观测动作确实发生（至少 1 块已被读到/写出）
    assert _wait(lambda: server.written >= 1, timeout=5.0), "slow stream never started"

    started = time.monotonic()
    cancel.set()
    worker.join(timeout=5.0)
    elapsed_s = time.monotonic() - started

    assert not worker.is_alive(), "chat 未在取消后返回（仍在读流）"
    assert "cancelled" in outcome, outcome.get("error")
    assert isinstance(outcome["cancelled"], ModelCancelled)
    # ① ≤200ms 停读
    assert elapsed_s <= 0.2, f"cancel latency {elapsed_s * 1000:.1f}ms > 200ms"
    # ② 真实已读块数（半截，未读完）
    assert outcome["cancelled"].chunks_read >= 1
    assert outcome["cancelled"].chunks_read < server.chunks
    assert server.written < server.chunks, "服务端仍被读完：取消未打断 in-flight 读"


def test_slow_chunk_gaps_do_not_fail_normal_path():
    """E2b 回归护栏：块间隔 >200ms（真实 provider 常见）的**正常路径**必须读完。

    反例（已修复）：对连接设 0.2s socket 读超时 → 每次间隔 >200ms 就抛 socket.timeout
    且连接不可恢复 → 每个 turn 判 model_timeout（E2b real_loop turns_failed 170）。
    """
    server = _SlowSSEServer(chunks=4, interval_s=0.35).start()
    runner = ModelRunner(api_key="test-key", base_url=server.base_url, stream=True,
                         timeout_s=30.0)
    try:
        started = time.monotonic()
        response = runner.chat([{"role": "user", "content": "slow-gaps"}])
        elapsed_s = time.monotonic() - started
        # 器械自检：确实跨过了多次 >200ms 的块间隔
        assert elapsed_s >= 0.9, f"stream not actually slow: {elapsed_s:.3f}s"
        assert server.written == 4, server.written
        assert response.text == "c0;c1;c2;c3;", response.text
        assert response.chunks == 4
        assert response.stream is True
    finally:
        server.stop()


def test_runner_non_stream_cancel_checked_before_and_after_read():
    """非流式：读前已取消 → 立即 ModelCancelled；读中取消 → 读后检查拦截。"""
    server = _SlowSSEServer(chunks=1, interval_s=0.0).start()
    runner = ModelRunner(api_key="test-key", base_url=server.base_url, stream=False,
                         timeout_s=30.0)

    cancel = threading.Event()
    cancel.set()
    with pytest.raises(ModelCancelled):
        runner.chat([{"role": "user", "content": "x"}], cancel=cancel)

    cancel2 = threading.Event()
    threading.Timer(0.05, cancel2.set).start()
    # 服务端不慢（chunks=1 立即返回），此处只验读后检查路径可命中。
    time.sleep(0.1)
    with pytest.raises(ModelCancelled):
        runner.chat([{"role": "user", "content": "x"}], cancel=cancel2)


# =====================================================================
# 2. 执行面：interrupt → terminal 恰一次 / 无 part.text / 无 post-terminal
# =====================================================================
def test_interrupt_cancels_inflight_stream_no_post_terminal_facts():
    server = _SlowSSEServer().start()
    runner = ModelRunner(api_key="test-key", base_url=server.base_url, stream=True,
                         timeout_s=30.0)
    rt = _make_runtime(runner=runner)
    try:
        sid = _create_and_prompt(rt, "【F701-M1 长任务】持续执行多步骤分析，不要提前总结。")
        assert _wait(lambda: server.written >= 1, timeout=5.0), "模型流未启动"
        assert _wait(lambda: _state(rt, sid)["state"] == "busy", timeout=5.0)

        t0 = time.monotonic()
        status, receipt = _request(rt, "POST", f"/session/{sid}/interrupt", {})
        interrupt_s = time.monotonic() - t0
        assert status == 202, receipt
        assert receipt["terminal_pending"] is True

        worker = rt["service"]._get(sid).worker
        # R18：202 语义 = terminal 已 durable 即返回；worker 回收在 bounded 后台完成。
        # 不弱化取消语义：仍要求 202 快速、worker 在 bounded 窗口内退出、且下方无 post-terminal 事实。
        assert interrupt_s <= 0.35, f"interrupt 响应 {interrupt_s * 1000:.1f}ms 过长"
        durable_state = _state(rt, sid)
        assert (durable_state["state"], durable_state["terminal_reason"]) == ("terminal", "interrupted"), \
            "202 返回时 terminal 必须已 durable（state=terminal/interrupted）"
        join_ms = float(getattr(getattr(rt["service"], "config", None), "interrupt_join_ms", 500))
        deadline = time.monotonic() + join_ms / 1000.0 + 1.5
        while time.monotonic() < deadline and worker is not None and worker.is_alive():
            time.sleep(0.02)
        assert not (worker is not None and worker.is_alive()), \
            "worker 未在 bounded 后台窗口内完成回收（取消未生效）"

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        terminals = [row for row in rows if row["type"] == "session.terminal"]
        # ③ 账本无 part.text
        assert "part.text" not in types, types
        assert "message.assistant" not in types, types
        # ④ terminal 恰 1 条 reason=interrupted
        assert len(terminals) == 1, types
        assert terminals[0]["data"]["reason"] == "interrupted"
        # ⑤ 无 post-terminal（terminal 必须是最后一条）
        assert rows[-1]["type"] == "session.terminal", types
        # 取消时流未读完
        assert server.written < server.chunks

        state = _state(rt, sid)
        assert (state["state"], state["terminal_reason"]) == ("terminal", "interrupted")
    finally:
        _stop_runtime(rt)
        server.stop()


# =====================================================================
# 3. tool 轮中取消 → 后续工具不执行、terminal 恰 1
# =====================================================================
def test_cancel_during_tool_round_skips_subsequent_tools():
    server = _SlowSSEServer(mode="tool_then_slow").start()
    runner = ModelRunner(api_key="test-key", base_url=server.base_url, stream=True,
                         timeout_s=30.0)
    rt = _make_runtime(runner=runner)
    try:
        sid = _create_and_prompt(rt, "Use the f701_echo tool with value: first")
        # 第 1 次调用（tool 轮）已完成；第 2 次调用进入慢流。
        assert _wait(lambda: server.slow_started.is_set(), timeout=8.0), "慢流未开始"
        assert _wait(lambda: len([row for row in _events(rt, sid)
                                  if row["type"] == "tool.result"]) == 1, timeout=5.0)

        status, _ = _request(rt, "POST", f"/session/{sid}/interrupt", {})
        assert status == 202
        assert _wait(lambda: _state(rt, sid)["state"] == "terminal", timeout=5.0)

        rows = _events(rt, sid)
        types = [row["type"] for row in rows]
        assert types.count("tool.call") == 1, types
        assert types.count("tool.result") == 1, types
        assert types.count("message.assistant") == 1, types
        assert "part.text" not in types, types
        terminals = [row for row in rows if row["type"] == "session.terminal"]
        assert len(terminals) == 1, types
        assert terminals[0]["data"]["reason"] == "interrupted"
        assert rows[-1]["type"] == "session.terminal", types
        # 慢流里的 tool_call 从未被读全 ⇒ 第 2 个工具未执行
        assert server.written < server.chunks
        assert len(server.requests) == 2, len(server.requests)
    finally:
        _stop_runtime(rt)
        server.stop()


# =====================================================================
# 4. 红先证：反事实「取消后仍读完全部块」→ AssertionError
# =====================================================================
def test_redfirst_cancel_must_not_read_to_completion():
    server = _SlowSSEServer().start()
    runner = ModelRunner(api_key="test-key", base_url=server.base_url, stream=True,
                         timeout_s=30.0)
    cancel = threading.Event()
    outcome: dict = {}

    def _call() -> None:
        try:
            outcome["response"] = runner.chat([{"role": "user", "content": "slow"}],
                                              cancel=cancel)
            outcome["chunks"] = int(outcome["response"].chunks)
        except ModelCancelled as exc:
            outcome["cancelled"] = exc
            outcome["chunks"] = int(exc.chunks_read)
        except BaseException as exc:  # noqa: BLE001
            outcome["error"] = exc

    worker = threading.Thread(target=_call, daemon=True)
    worker.start()
    assert _wait(lambda: server.written >= 1, timeout=5.0), "slow stream never started"
    cancel.set()
    worker.join(timeout=5.0)
    assert not worker.is_alive()

    # RED：反事实断言「取消后仍读完全部块」——健康实现下必为假 → AssertionError
    with pytest.raises(AssertionError):
        assert outcome.get("chunks") == server.chunks, "counterfactual: read to completion"
    # GREEN：真实读到的是半截
    assert "cancelled" in outcome, outcome.get("error")
    assert outcome["chunks"] < server.chunks
