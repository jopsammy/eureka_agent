# -*- coding: utf-8 -*-
"""L-R deterministic local OpenAI-compatible stub provider (no real model, no secret).

Serves chat completions (stream + non-stream) with a fixed short reply so that the
full isolated dev stack can run real turns without cost. Also exposes /stats for
evidence (request count, last model). Windowless when launched with creationflags.
"""
from __future__ import annotations

import json
import threading
import time
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPLY = "SOAK-ACK: turn acknowledged."


class State:
    def __init__(self):
        self.lock = threading.Lock()
        self.requests = 0
        self.models = {}
        self.last_user = ""

    def record(self, payload):
        with self.lock:
            self.requests += 1
            m = payload.get("model") or "unknown"
            self.models[m] = self.models.get(m, 0) + 1
            msgs = payload.get("messages")
            if isinstance(msgs, list):
                for item in reversed(msgs):
                    if isinstance(item, dict) and item.get("role") == "user":
                        c = item.get("content")
                        self.last_user = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
                        break

    def snapshot(self):
        with self.lock:
            return {"requests": self.requests, "models": dict(self.models),
                    "last_user": self.last_user[:200]}


STATE = State()
DELAY_MS = 400


def _chunk(content, finish=None):
    return {
        "id": "chatcmpl-soak", "object": "chat.completion.chunk",
        "created": int(time.time()), "model": "deepseek-flash",
        "choices": [{"index": 0, "delta": ({"content": content} if content else {}),
                     "finish_reason": finish}],
    }


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        return

    def _body(self):
        try:
            n = int(self.headers.get("Content-Length", "0") or 0)
            raw = self.rfile.read(n) if n else b"{}"
            return json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            return {}

    def do_GET(self):  # noqa: N802
        payload = json.dumps(STATE.snapshot()).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        try:
            self.wfile.write(payload)
        except Exception:
            pass

    def do_POST(self):  # noqa: N802
        payload = self._body()
        STATE.record(payload)
        if not isinstance(payload, dict):
            payload = {}
        stream = bool(payload.get("stream"))
        time.sleep(max(0.0, DELAY_MS / 1000.0))
        if stream:
            self._stream()
        else:
            body = json.dumps({
                "id": "chatcmpl-soak", "object": "chat.completion",
                "created": int(time.time()), "model": payload.get("model") or "deepseek-flash",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": REPLY},
                             "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except Exception:
                pass

    def _stream(self):
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            parts = ["SOAK-ACK", ": turn", " acknowledged", "."]
            for p in parts:
                self.wfile.write(b"data: " + json.dumps(_chunk(p)).encode("utf-8") + b"\n\n")
                self.wfile.flush()
                time.sleep(0.001)
            final = _chunk("", "stop")
            final["usage"] = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
            self.wfile.write(b"data: " + json.dumps(final).encode("utf-8") + b"\n\n")
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except Exception:
            pass


def main():
    global DELAY_MS
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=26991)
    ap.add_argument("--delay-ms", type=int, default=400)
    args = ap.parse_args()
    DELAY_MS = max(0, int(args.delay_ms))
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    srv.daemon_threads = True
    srv.allow_reuse_address = True
    print(json.dumps({"event": "stub_provider_ready", "base_url": f"http://{args.host}:{args.port}"}), flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
