# -*- coding: utf-8 -*-
"""L-R2 deterministic local OpenAI-compatible stub provider (no real model, no secret).

Serves chat completions (stream + non-stream) with a fixed short reply so the isolated
full dev stack can run real turns without cost. Exposes /stats for evidence.
Default port 26993 (offset-342 instance). Optionally emits an OpenAI tool_call when the
last user message contains TOOLCALL:<name> (for bounded governance/subagent probing).
"""
from __future__ import annotations

import argparse
import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPLY = "SOAK-ACK: turn acknowledged."
_TURN_RE = re.compile(r"turn\s+(\d+)")
_UID_RE = re.compile(r"uid=([A-Za-z0-9_\-]+)")
_TOOL_RE = re.compile(r"TOOLCALL:([A-Za-z0-9_\-]+)")


def _reply_for(last_user: str) -> str:
    m = _TURN_RE.search(last_user or "")
    u = _UID_RE.search(last_user or "")
    if m and u:
        return "SOAK-ACK:%s-T%s: turn acknowledged." % (u.group(1), m.group(1))
    if m:
        return "SOAK-ACK-T%s: turn acknowledged." % m.group(1)
    return REPLY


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
PART_DELAY_MS = 1
HANG_MARKER = ""
HANG_SLEEP_S = 0.0


def _chunk(content, finish=None):
    return {
        "id": "chatcmpl-soak", "object": "chat.completion.chunk",
        "created": int(time.time()), "model": "deepseek-flash",
        "choices": [{"index": 0, "delta": ({"content": content} if content else {}),
                     "finish_reason": finish}],
    }


def _tool_chunk(name, args_obj):
    return {
        "id": "chatcmpl-soak", "object": "chat.completion.chunk",
        "created": int(time.time()), "model": "deepseek-flash",
        "choices": [{"index": 0, "delta": {"tool_calls": [{
            "index": 0, "id": "call_soak_1", "type": "function",
            "function": {"name": name, "arguments": json.dumps(args_obj, ensure_ascii=False)}}]},
            "finish_reason": None}],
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
        reply = _reply_for(STATE.last_user)
        tool = _TOOL_RE.search(STATE.last_user or "")
        if HANG_MARKER and HANG_MARKER in (STATE.last_user or ""):
            time.sleep(max(0.0, HANG_SLEEP_S))
        time.sleep(max(0.0, DELAY_MS / 1000.0))
        if tool:
            self._stream_tool(tool.group(1))
        elif stream:
            self._stream(reply)
        else:
            body = json.dumps({
                "id": "chatcmpl-soak", "object": "chat.completion",
                "created": int(time.time()), "model": payload.get("model") or "deepseek-flash",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": reply},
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

    def _stream(self, reply: str):
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            parts = re.findall(r"\S+\s*", reply) or [reply]
            for p in parts:
                self.wfile.write(b"data: " + json.dumps(_chunk(p)).encode("utf-8") + b"\n\n")
                self.wfile.flush()
                time.sleep(max(0.0, PART_DELAY_MS / 1000.0))
            final = _chunk("", "stop")
            final["usage"] = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
            self.wfile.write(b"data: " + json.dumps(final).encode("utf-8") + b"\n\n")
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except Exception:
            pass

    def _stream_tool(self, name):
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            args = {"description": "soak subagent probe", "prompt": "reply with ack",
                    "subagent_type": "general"} if name == "task" else {"path": "."}
            self.wfile.write(b"data: " + json.dumps(_tool_chunk(name, args)).encode("utf-8") + b"\n\n")
            self.wfile.flush()
            final = _chunk("", "tool-calls")
            self.wfile.write(b"data: " + json.dumps(final).encode("utf-8") + b"\n\n")
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except Exception:
            pass


def main():
    global DELAY_MS, PART_DELAY_MS, HANG_MARKER, HANG_SLEEP_S
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=26993)
    ap.add_argument("--delay-ms", type=int, default=400)
    ap.add_argument("--part-delay-ms", type=int, default=1)
    ap.add_argument("--hang-marker", default="")
    ap.add_argument("--hang-sleep-s", type=float, default=0.0)
    args = ap.parse_args()
    DELAY_MS = max(0, int(args.delay_ms))
    PART_DELAY_MS = max(0, int(args.part_delay_ms))
    HANG_MARKER = args.hang_marker or ""
    HANG_SLEEP_S = max(0.0, float(args.hang_sleep_s))
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    srv.daemon_threads = True
    srv.allow_reuse_address = True
    print(json.dumps({"event": "stub_provider_ready", "base_url": f"http://{args.host}:{args.port}"}), flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
