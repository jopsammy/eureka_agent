"""F701 本地 deterministic fake provider（OpenAI 兼容；stdlib only；无窗；无密钥）。

用途：给基线臂（opencode）提供**确定性、零成本、零网络**的模型响应，
使 M1–M4 可在单轮 ≤5min 内重复测量。**不用于语义等价判定**（E0-SEM 因此记 BLOCKED/UNDECIDABLE）。

端点：
  GET  /v1/models                → {data:[{id:"fake-1",...}]}
  POST /v1/chat/completions      → 流式（SSE）或非流式；chunk 数与间隔可控

环境变量：
  FAKE_PORT             监听端口（默认 0 = 随机，启动后打印实际端口）
  FAKE_CHUNKS           流式 chunk 数（默认 12）
  FAKE_CHUNK_DELAY_MS   每 chunk 间隔毫秒（默认 40 → 总时长 ~480ms，足以被 interrupt 命中）
  FAKE_TEXT             基础文本（默认 "f701-fake-ok"）
  FAKE_EMIT_TOOL        1 = 额外输出一个 tool_call（默认 0）

输出（stdout 单行 JSON，便于拉起方捕获）：
  {"ok":true,"port":<int>,"pid":<int>,"base_url":"http://127.0.0.1:<port>/v1"}
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CHUNKS = int(os.environ.get("FAKE_CHUNKS", "12"))
DELAY_MS = int(os.environ.get("FAKE_CHUNK_DELAY_MS", "40"))
# 标题生成（opencode small_model）用独立短响应：实测「中断 title 流」之后，下一会话的
# title 流不再推进（全局 title 通路被卡）。让 title 极短 → M1 中断只落在主 turn 上。
TITLE_CHUNKS = int(os.environ.get("FAKE_TITLE_CHUNKS", "2"))
TITLE_DELAY_MS = int(os.environ.get("FAKE_TITLE_DELAY_MS", "5"))
BASE_TEXT = os.environ.get("FAKE_TEXT", "f701-fake-ok")
EMIT_TOOL = os.environ.get("FAKE_EMIT_TOOL", "0") == "1"
MODEL_ID = os.environ.get("FAKE_MODEL_ID", "fake-1")


def _sse(payload: dict) -> bytes:
    return ("data: " + json.dumps(payload, ensure_ascii=False) + "\n\n").encode("utf-8")


def _chunk(delta: dict, finish: str | None = None) -> dict:
    return {
        "id": "chatcmpl-f701",
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": MODEL_ID,
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
    }


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # 静默：不写 stderr，避免污染证据
        return

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(raw.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            return {}

    def _json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        if self.path.rstrip("/").endswith("/models"):
            self._json(200, {
                "object": "list",
                "data": [{"id": MODEL_ID, "object": "model", "created": int(time.time()), "owned_by": "f701"}],
            })
            return
        if self.path.rstrip("/").endswith("/healthz"):
            self._json(200, {"ok": True, "chunks": CHUNKS, "delay_ms": DELAY_MS})
            return
        self._json(404, {"error": {"message": "not found", "type": "not_found"}})

    def do_POST(self):  # noqa: N802
        if not self.path.rstrip("/").endswith("/chat/completions"):
            self._json(404, {"error": {"message": "not found", "type": "not_found"}})
            return
        body = self._read_body()
        stream = bool(body.get("stream"))
        model_name = str(body.get("model") or "").lower()
        req_chunks, req_delay = (
            (TITLE_CHUNKS, TITLE_DELAY_MS) if "title" in model_name else (CHUNKS, DELAY_MS)
        )
        if not stream:
            self._json(200, {
                "id": "chatcmpl-f701",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": MODEL_ID,
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": BASE_TEXT * req_chunks},
                    "finish_reason": "stop",
                }],
                "usage": {"prompt_tokens": 1, "completion_tokens": req_chunks, "total_tokens": req_chunks + 1},
            })
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        # 关键：流式响应一律 **close**，避免客户端 abort 后 keep-alive 连接残留未读 body，
        # 导致下一次请求复用该连接时错位/挂起（M1 中断后第二样本卡死即此因）。
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        try:
            self.wfile.write(_sse(_chunk({"role": "assistant", "content": ""})))
            self.wfile.flush()
            for i in range(req_chunks):
                if req_delay:
                    time.sleep(req_delay / 1000.0)
                self.wfile.write(_sse(_chunk({"content": f"{BASE_TEXT}-{i};"})))
                self.wfile.flush()
            if EMIT_TOOL:
                self.wfile.write(_sse(_chunk({
                    "tool_calls": [{
                        "index": 0,
                        "id": "call_f701",
                        "type": "function",
                        "function": {"name": "bash", "arguments": json.dumps({"command": "echo f701"})},
                    }]
                })))
                self.wfile.flush()
            self.wfile.write(_sse(_chunk({}, finish="stop")))
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            return
        finally:
            try:
                self.close_connection = True
            except Exception:  # pragma: no cover
                pass


def main() -> int:
    port = int(os.environ.get("FAKE_PORT", "0"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    actual = server.server_address[1]
    print(json.dumps({
        "ok": True,
        "port": actual,
        "pid": os.getpid(),
        "base_url": f"http://127.0.0.1:{actual}/v1",
        "chunks": CHUNKS,
        "delay_ms": DELAY_MS,
    }, ensure_ascii=False), flush=True)
    try:
        server.serve_forever(poll_interval=0.05)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
