"""确定性本地 fake OpenAI 兼容服务（零费用模型面单测 / 冒烟替代）。

用法（测试，进程内）：
    server = FakeOpenAIServer(mode="ok").start()
    runner = ModelRunner(api_key="test-key", base_url=server.base_url)
    ...
    server.stop()

模式：
- ``ok``      → 返回 ``{"text": "A1-OK"}``
- ``tool``    → 请求**携带 tools** 且用户文本含 ``echo`` 时先返回 ``f701_echo`` tool_call；
                第二次调用（已含 role=tool 消息）返回 ``"F701-TOOL-OK"``。
                未携带 tools 时**绝不**返回 tool_calls（与真实 provider 对齐：
                没提供工具就没有工具可调）。
- ``http500`` → 500（模拟 provider 失败）
- ``slow``    → 延迟 ``slow_seconds`` 后返回 ok（模拟超时）
- ``multi_tool``   → 首次返回 2 个 ``f701_echo`` tool_calls（同一 assistant 一轮）；
                     含 role=tool 后返回 ``"F701-MULTI-TOOL-OK"``
- ``multi_round``  → 每次调用都返回一个新的 tool_call（用于验证轮次上限）
- ``stream_break`` → 流式请求：发 2 段文本后断开、不发 ``[DONE]``（模拟流内失败）
- ``reasoning`` → 返回 ``reasoning_content`` + 文本，流式先发 reasoning 分片；usage 带
                  ``reasoning_tokens`` 与 ``prompt_tokens_details.cached_tokens``

流式（请求体 ``stream=true``）：把同一次逻辑响应转换成确定性 SSE chunk 序列
（文本切成多段 ``delta.content``；tool_calls 按 index 分片累积），末 chunk 带 ``usage``，
最后发 ``data: [DONE]``。

确定性：usage 固定 ``prompt_tokens=11 / completion_tokens=3 / total_tokens=14``。
不读取任何真实密钥；``Authorization`` 头从不回显。
"""

from __future__ import annotations

import argparse
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_TEXT = "A1-OK"
TOOL_TEXT = "F701-TOOL-OK"
MULTI_TOOL_TEXT = "F701-MULTI-TOOL-OK"
MULTI_ROUND_TEXT = "F701-MULTI-ROUND-DONE"
MULTI_TASK_TEXT = "F701-MULTI-TASK-OK"
REASONING_TEXT = "REASONED-ANSWER"
REASONING_CONTENT = "step one; step two; final"
REASONING_USAGE = {"prompt_tokens": 11, "completion_tokens": 3, "total_tokens": 14,
                   "reasoning_tokens": 7,
                   "prompt_tokens_details": {"cached_tokens": 5}}
USAGE = {"prompt_tokens": 11, "completion_tokens": 3, "total_tokens": 14}


class FakeOpenAIServer:
    def __init__(self, *, mode: str = "ok", slow_seconds: float = 0.8,
                 host: str = "127.0.0.1", port: int = 0,
                 max_rounds: int | None = None, task_calls: int = 3) -> None:
        self.mode = str(mode)
        self.slow_seconds = float(slow_seconds)
        self.host = host
        self.port = int(port)
        # multi_round 有界模式：请求数达到 max_rounds 后返回最终文本（默认 None=无限）。
        self.max_rounds = max_rounds
        # multi_task 一次响应里的 task tool_calls 数（默认 3）。
        self.task_calls = int(task_calls)
        self.requests: list[dict] = []
        self.paths: list[str] = []
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    # ------------------------------------------------------------ lifecycle
    def start(self) -> "FakeOpenAIServer":
        httpd = None
        last_exc: Exception | None = None
        for _attempt in range(8):  # 快速起停多实例时规避瞬时 WinError 10048（端口复用竞态）
            try:
                httpd = ThreadingHTTPServer((self.host, self.port), _Handler)
                break
            except OSError as exc:
                last_exc = exc
                time.sleep(0.05)
        if httpd is None:
            raise last_exc if last_exc is not None else RuntimeError("fake server bind failed")
        httpd.daemon_threads = True
        httpd.allow_reuse_address = True
        httpd.fake = self  # type: ignore[attr-defined]
        self._httpd = httpd
        self.host, self.port = httpd.server_address[0], int(httpd.server_address[1])
        self._thread = threading.Thread(target=httpd.serve_forever,
                                        kwargs={"poll_interval": 0.02},
                                        name="fake-openai", daemon=True)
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

    def __enter__(self) -> "FakeOpenAIServer":
        return self.start()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.stop()

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    # --------------------------------------------------------------- payload
    def record(self, path: str, payload: dict) -> None:
        with self._lock:
            self.paths.append(path)
            self.requests.append(payload)

    def decide(self, payload: dict) -> dict:
        model = payload.get("model") or "deepseek-v4-pro"
        messages = payload.get("messages") if isinstance(payload.get("messages"), list) else []
        last_role = messages[-1].get("role") if messages and isinstance(messages[-1], dict) else ""
        if self.mode == "multi_tool":
            if last_role == "tool":
                return _message_response(model, MULTI_TOOL_TEXT, None)
            tools = payload.get("tools")
            if isinstance(tools, list) and tools:
                calls = [
                    {"id": "call_fake_multi_1", "type": "function",
                     "function": {"name": "f701_echo",
                                  "arguments": json.dumps({"text": "first"}, ensure_ascii=False)}},
                    {"id": "call_fake_multi_2", "type": "function",
                     "function": {"name": "f701_echo",
                                  "arguments": json.dumps({"text": "second"}, ensure_ascii=False)}},
                ]
                return _message_response(model, None, calls)
            return _message_response(model, DEFAULT_TEXT, None)
        if self.mode == "multi_task":
            if last_role == "tool":
                return _message_response(model, MULTI_TASK_TEXT, None)
            tools = payload.get("tools")
            if isinstance(tools, list) and tools and last_role == "user":
                calls = [
                    {"id": f"call_task_{i}", "type": "function",
                     "function": {"name": "task",
                                  "arguments": json.dumps(
                                      {"prompt": "reply ok", "subagent_type": "general",
                                       "description": f"t{i}"}, ensure_ascii=False)}}
                    for i in range(self.task_calls)
                ]
                return _message_response(model, None, calls)
            return _message_response(model, DEFAULT_TEXT, None)
        if self.mode == "multi_round":
            round_index = len(self.requests)  # 当前请求已计入 -> 1-based
            if self.max_rounds is not None and round_index > self.max_rounds:
                return _message_response(model, MULTI_ROUND_TEXT, None)
            call = {"id": f"call_fake_round_{round_index}", "type": "function",
                    "function": {"name": "f701_echo",
                                 "arguments": json.dumps({"text": f"round-{round_index}"},
                                                         ensure_ascii=False)}}
            return _message_response(model, None, [call])
        if self.mode == "tool":
            if last_role == "tool":
                return _message_response(model, TOOL_TEXT, None)
            tools = payload.get("tools")
            user_text = _last_user_text(messages)
            if isinstance(tools, list) and tools and "echo" in user_text.lower():
                tool_call = {
                    "id": "call_fake_echo_1",
                    "type": "function",
                    "function": {"name": "f701_echo",
                                 "arguments": json.dumps({"text": user_text}, ensure_ascii=False)},
                }
                return _message_response(model, None, [tool_call])
            return _message_response(model, DEFAULT_TEXT, None)
        if self.mode == "reasoning":
            return _message_response(model, REASONING_TEXT, None,
                                     reasoning_content=REASONING_CONTENT,
                                     usage=REASONING_USAGE)
        return _message_response(model, DEFAULT_TEXT, None)


def _split_text(text: str, parts: int = 3) -> list[str]:
    """把文本切成至多 ``parts`` 段非空片段（流式多 chunk 证据用）。"""
    if not text:
        return []
    count = min(max(1, parts), len(text))
    if count == 1:
        return [text]
    size = len(text) // count
    out: list[str] = []
    start = 0
    for _ in range(count - 1):
        end = start + max(1, size)
        out.append(text[start:end])
        start = end
    out.append(text[start:])
    return [piece for piece in out if piece]


def _chunk_event(response: dict, delta: dict) -> dict:
    return {
        "id": response.get("id") or "chatcmpl-fake",
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": response.get("model") or "deepseek-v4-pro",
        "choices": [{"index": 0, "delta": {"role": "assistant", **delta},
                     "finish_reason": None}],
    }


def _sse_events(response: dict) -> list[dict]:
    """把一次性 completion 响应转换为确定性 SSE chunk 序列（含末尾 usage）。"""
    message = {}
    choices = response.get("choices")
    if isinstance(choices, list) and choices and isinstance(choices[0], dict):
        message = choices[0].get("message") if isinstance(choices[0].get("message"), dict) else {}
    events: list[dict] = []
    reasoning = message.get("reasoning_content")
    if isinstance(reasoning, str) and reasoning:
        for piece in _split_text(reasoning):
            events.append(_chunk_event(response, {"reasoning_content": piece}))
    content = message.get("content")
    if isinstance(content, str) and content:
        for piece in _split_text(content):
            events.append(_chunk_event(response, {"content": piece}))
    tool_calls = message.get("tool_calls")
    if isinstance(tool_calls, list):
        for index, call in enumerate(tool_calls):
            if not isinstance(call, dict):
                continue
            function = call.get("function") if isinstance(call.get("function"), dict) else {}
            arguments = function.get("arguments")
            if not isinstance(arguments, str):
                arguments = json.dumps(arguments if arguments is not None else {},
                                       ensure_ascii=False)
            events.append(_chunk_event(response, {"tool_calls": [{
                "index": index,
                "id": call.get("id") or f"call_{index}",
                "type": "function",
                "function": {"name": function.get("name") or "", "arguments": ""},
            }]}))
            midpoint = len(arguments) // 2
            for piece in (arguments[:midpoint], arguments[midpoint:]):
                if piece:
                    events.append(_chunk_event(response, {"tool_calls": [{
                        "index": index, "function": {"arguments": piece}}]}))
    events.append({
        "id": response.get("id") or "chatcmpl-fake",
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": response.get("model") or "deepseek-v4-pro",
        "choices": [],
        "usage": response.get("usage") or dict(USAGE),
    })
    return events


def _last_user_text(messages: list) -> str:
    for item in reversed(messages):
        if isinstance(item, dict) and item.get("role") == "user":
            content = item.get("content")
            return content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
    return ""


def _message_response(model: str, text: str | None, tool_calls: list | None,
                      *, reasoning_content: str | None = None,
                      usage: dict | None = None) -> dict:
    message: dict = {"role": "assistant", "content": text}
    if reasoning_content is not None:
        message["reasoning_content"] = reasoning_content
    if tool_calls:
        message["tool_calls"] = tool_calls
        message["content"] = None
    return {
        "id": "chatcmpl-fake",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [{"index": 0, "message": message,
                     "finish_reason": "tool_calls" if tool_calls else "stop"}],
        "usage": dict(usage) if usage is not None else dict(USAGE),
    }


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # 安静
        return

    def do_POST(self):  # noqa: N802
        fake: FakeOpenAIServer = self.server.fake  # type: ignore[attr-defined]
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            payload = {}
        payload = payload if isinstance(payload, dict) else {}
        fake.record(self.path, payload)

        if fake.mode == "http500":
            self._send(500, {"error": {"message": "fake provider failure", "type": "server_error"}})
            return
        if fake.mode == "slow":
            time.sleep(fake.slow_seconds)
        if fake.mode == "stream_break" and payload.get("stream"):
            self._send_stream_break(payload)
            return
        response = fake.decide(payload)
        if payload.get("stream"):
            self._send_stream(response)
            return
        self._send(200, response)

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            # 客户端已超时/断开（例如 timeout 用例）——fake 侧无需报错。
            self.close_connection = True

    def _start_sse(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

    def _write_event(self, event: dict) -> None:
        self.wfile.write(b"data: " +
                         json.dumps(event, ensure_ascii=False).encode("utf-8") + b"\n\n")
        self.wfile.flush()

    def _send_stream(self, response: dict) -> None:
        try:
            self._start_sse()
            for event in _sse_events(response):
                self._write_event(event)
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            self.close_connection = True

    def _send_stream_break(self, payload: dict) -> None:
        """中途断开：发 2 段文本后关闭，不发 ``[DONE]``（模拟流内失败）。"""
        try:
            self._start_sse()
            for piece in _split_text(DEFAULT_TEXT)[:2]:
                self._write_event(_chunk_event({"id": "chatcmpl-fake",
                                                "model": payload.get("model") or "deepseek-v4-pro"},
                                               {"content": piece}))
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass
        finally:
            self.close_connection = True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="deterministic fake OpenAI-compatible server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--mode", default="ok",
                        choices=("ok", "tool", "http500", "slow", "multi_tool",
                                 "multi_round", "stream_break", "reasoning"))
    parser.add_argument("--slow-seconds", type=float, default=0.8)
    args = parser.parse_args(argv)
    server = FakeOpenAIServer(mode=args.mode, slow_seconds=args.slow_seconds,
                              host=args.host, port=args.port).start()
    print(json.dumps({"event": "fake_openai_ready", "base_url": server.base_url,
                      "mode": server.mode}), flush=True)
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
