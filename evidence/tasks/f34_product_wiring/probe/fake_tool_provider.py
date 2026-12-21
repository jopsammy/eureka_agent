# -*- coding: utf-8 -*-
"""受控假 provider（stdlib，OpenAI 兼容，非流式）——长墙 B 的确定性路径。

用途：让内核**直接收到 bash tool_call**，绕过模型策略/治理桥（DUT 在强授权下仍拒跑 1200s）。
- 首请求返回 `tool_calls=[{name:"bash", arguments:{"command": <command>}}]`, finish_reason=tool_calls。
- 后续请求返回普通 completion。
- 记录请求/响应到 `fake_provider.log`（JSONL）；有界线程；Ctrl-C/超时退出。

用法：
  python fake_tool_provider.py --port 0 --log <dir>/fake_provider.log [--command ...] [--once] [--timeout 1800]

启动后 stdout 打印 {"port": <实际端口>}（--port 0 = 临时端口）。
仅 test 装置，不进产品；不改产品代码。
"""
from __future__ import annotations

import argparse
import json
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_COMMAND = 'python -c "import time; time.sleep(1200)"'
MAX_CONCURRENCY = 8


class _State:
    def __init__(self, command: str, model: str, log_path: str, once: bool):
        self.command = command
        self.model = model
        self.log_path = log_path
        self.once = once
        self.chat_count = 0
        self.served_count = 0
        self.lock = threading.Lock()
        self.sem = threading.BoundedSemaphore(MAX_CONCURRENCY)

    def log(self, record: dict) -> None:
        record.setdefault("ts", time.strftime("%Y-%m-%dT%H:%M:%S"))
        try:
            with open(self.log_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception:  # noqa: BLE001 - 日志失败不阻断
            pass


def _completion(model: str, *, tool_calls=None, content=None) -> dict:
    if tool_calls:
        message = {"role": "assistant", "content": None, "tool_calls": tool_calls}
        finish = "tool_calls"
    else:
        message = {"role": "assistant", "content": content or "fake-provider: turn complete"}
        finish = "stop"
    return {
        "id": "chatcmpl-fake-%d" % int(time.time() * 1000),
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [{"index": 0, "message": message, "finish_reason": finish}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    }


class _Handler(BaseHTTPRequestHandler):
    server_version = "FakeToolProvider/1.0"

    def log_message(self, fmt, *args):  # noqa: A003 - 静默默认 stderr 日志
        return

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:  # noqa: BLE001 - 客户端断开
            pass

    def _send_sse(self, st: "_State", first: bool) -> None:
        """SSE 流式：首请求 tool_calls + finish=tool_calls；后续 text delta + finish=stop；末端 [DONE]。"""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()

        def _emit(obj: dict) -> None:
            self.wfile.write(("data: " + json.dumps(obj, ensure_ascii=False) + "\n\n").encode("utf-8"))
            self.wfile.flush()

        if first:
            args = json.dumps({"command": st.command}, ensure_ascii=False)
            chunk1 = {"id": "fake", "object": "chat.completion.chunk",
                      "choices": [{"index": 0,
                                   "delta": {"role": "assistant",
                                             "tool_calls": [{"index": 0, "id": "call_fake",
                                                             "type": "function",
                                                             "function": {"name": "bash", "arguments": args}}]},
                                   "finish_reason": None}]}
            chunk2 = {"id": "fake", "object": "chat.completion.chunk",
                      "choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}]}
        else:
            chunk1 = {"id": "fake", "object": "chat.completion.chunk",
                      "choices": [{"index": 0,
                                   "delta": {"role": "assistant", "content": "fake-provider: turn complete"},
                                   "finish_reason": None}]}
            chunk2 = {"id": "fake", "object": "chat.completion.chunk",
                      "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]}
        try:
            _emit(chunk1)
            _emit(chunk2)
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except Exception:  # noqa: BLE001 - 客户端断开
            pass

    def do_GET(self):  # noqa: N802
        st: _State = self.server.state
        path = self.path.split("?", 1)[0]
        if path in ("/healthz", "/health"):
            self._send_json(200, {"ok": True, "provider": "fake", "model": st.model})
        elif path in ("/v1/models", "/models"):
            self._send_json(200, {"object": "list", "data": [{"id": st.model, "object": "model"}]})
        else:
            self._send_json(200, {"ok": True})

    def do_POST(self):  # noqa: N802
        st: _State = self.server.state
        if not st.sem.acquire(blocking=False):
            self._send_json(503, {"error": {"message": "fake provider busy"}})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            try:
                body = json.loads(raw.decode("utf-8", "replace")) if raw else {}
            except Exception:  # noqa: BLE001
                body = {}
            with st.lock:
                seq = st.chat_count
                st.chat_count += 1
            first = seq == 0
            stream_flag = body.get("stream")
            stream = bool(stream_flag) if isinstance(stream_flag, bool) else str(stream_flag).lower() == "true"
            st.log({"dir": "req", "seq": seq, "path": self.path, "model": body.get("model"),
                    "stream": stream,
                    "tools": [t.get("function", {}).get("name") for t in (body.get("tools") or []) if isinstance(t, dict)],
                    "first": first})
            if stream:
                self._send_sse(st, first)
                finish = "tool_calls" if first else "stop"
            else:
                if first:
                    args = json.dumps({"command": st.command}, ensure_ascii=False)
                    tool_calls = [{"id": "call_fake_%d" % seq, "type": "function",
                                   "function": {"name": "bash", "arguments": args}}]
                    payload = _completion(st.model, tool_calls=tool_calls)
                else:
                    payload = _completion(st.model, content="fake-provider: turn complete")
                finish = payload["choices"][0]["finish_reason"]
                self._send_json(200, payload)
            st.log({"dir": "resp", "seq": seq, "finish_reason": finish, "stream": stream,
                    "tool": "bash" if first else None})
            with st.lock:
                st.served_count += 1
            if st.once:
                threading.Thread(target=self.server.shutdown, daemon=True).start()
        finally:
            st.sem.release()


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="controlled fake OpenAI tool-call provider")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--model", default="deepseek-flash")
    ap.add_argument("--command", default=DEFAULT_COMMAND)
    ap.add_argument("--log", default="fake_provider.log")
    ap.add_argument("--once", action="store_true", help="serve one chat completion then shutdown")
    ap.add_argument("--timeout", type=float, default=0.0, help="0 = no overall timeout")
    ns = ap.parse_args(argv)

    state = _State(command=ns.command, model=ns.model, log_path=ns.log, once=ns.once)
    server = _Server((ns.host, ns.port), _Handler)
    server.state = state
    actual_port = server.server_address[1]

    stop = threading.Event()

    def _shutdown(*_a):
        if not stop.is_set():
            stop.set()
            threading.Thread(target=server.shutdown, daemon=True).start()

    try:
        signal.signal(signal.SIGINT, _shutdown)
        signal.signal(signal.SIGTERM, _shutdown)
    except Exception:  # noqa: BLE001
        pass
    if ns.timeout and ns.timeout > 0:
        threading.Timer(float(ns.timeout), _shutdown).start()

    sys.stdout.write(json.dumps({"port": actual_port, "host": ns.host,
                                 "model": ns.model, "command": ns.command,
                                 "once": ns.once}, ensure_ascii=False) + "\n")
    sys.stdout.flush()
    state.log({"dir": "start", "port": actual_port, "command": ns.command,
               "model": ns.model, "once": ns.once})
    try:
        server.serve_forever(poll_interval=0.2)
    finally:
        state.log({"dir": "stop", "served": state.served_count})
        try:
            server.server_close()
        except Exception:  # noqa: BLE001
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
