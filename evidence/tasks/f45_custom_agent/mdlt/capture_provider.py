#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""f45 B7c · local capture / fake OpenAI-compatible provider.

Purpose
-------
The prokaryon kernel resolves a model ref through a provider contract.  Points a
test provider (``f45-capture``) at this local server and every model request is
dumped verbatim (system text, tools array, model id, variant options) before a
scripted response is returned.  This gives MDLT drivers a deterministic read face
for three otherwise-unobservable behaviours:

  * prompt assembly  -> marker count / position in the assembled system text;
  * model lock       -> the *effective* upstream model id of each bound turn;
  * tool / task      -> the exact ``tools`` subset plus a scripted tool call that
                        is executed by the real kernel dispatch layer.

Protocol (deliberately small, OpenAI-compatible)
------------------------------------------------
POST ``/v1/chat/completions`` with JSON body.  The handler stores the request and
streams an SSE response:

  * if the last user message contains ``F45SCRIPT_TOOLCALL=<json>`` and the
    conversation has no ``role=tool`` message yet, one tool_call is streamed;
    the ``<json>`` is ``{"name": "...", "arguments": {...}}``;
  * otherwise a text delta is streamed.  If the system text contains a codeword
    ``F45T-XXXXXXXX`` it is echoed (child self-prompt proof), else ``F45CAP-OK``.

All writes stay under the run-scoped capture dir.  No product writes, no keys.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_PORT = int(os.environ.get("F45_CAPTURE_PORT") or 24680)
_SCRIPT_RE = re.compile(r"F45SCRIPT_TOOLCALL=(\{.*\})\s*$", re.S)
_CODEWORD_RE = re.compile(r"F45T-[A-Z0-9]+")
# f45 B7e: deterministic busy window — the last user text may carry
# ``F45SCRIPT_HANG=<ms>`` (capped) to hold the model response open so a driver can
# observe the V3 "turn in progress" freeze / kernel busy 409 against a live turn.
_HANG_RE = re.compile(r"F45SCRIPT_HANG=(\d+)")
_HANG_MAX_MS = 15000
_MAX_BODY = 8 * 1024 * 1024


class CaptureStore:
    def __init__(self, directory):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._seq = 0

    def add(self, path, body, headers):
        with self._lock:
            self._seq += 1
            seq = self._seq
        record = {
            "seq": seq,
            "ts": round(time.time(), 6),
            "path": path,
            "auth_present": bool(headers.get("Authorization")),
            "body": body,
        }
        target = self.dir / ("req-%04d-%d.json" % (seq, int(time.time() * 1000)))
        target.write_text(json.dumps(record, ensure_ascii=False, indent=2),
                          encoding="utf-8")
        return seq


def _messages(body):
    raw = body.get("messages") if isinstance(body, dict) else None
    return raw if isinstance(raw, list) else []


def _text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out = []
        for part in content:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                out.append(part["text"])
            elif isinstance(part, str):
                out.append(part)
        return "\n".join(out)
    return ""


def _system_text(messages):
    for m in messages:
        if isinstance(m, dict) and str(m.get("role")).lower() == "system":
            return _text_of(m.get("content"))
    return ""


def _last_user_text(messages):
    for m in reversed(messages):
        if isinstance(m, dict) and str(m.get("role")).lower() == "user":
            return _text_of(m.get("content"))
    return ""


def _has_tool_result(messages):
    return any(isinstance(m, dict) and str(m.get("role")).lower() == "tool"
               for m in messages)


def _scripted_call(messages):
    if _has_tool_result(messages):
        return None
    text = _last_user_text(messages)
    m = _SCRIPT_RE.search(text or "")
    if not m:
        return None
    try:
        payload = json.loads(m.group(1))
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    name = payload.get("name")
    if not isinstance(name, str) or not name:
        return None
    args = payload.get("arguments")
    if not isinstance(args, dict):
        args = {}
    return name, json.dumps(args, ensure_ascii=False)


def _response_text(messages, fallback="F45CAP-OK"):
    system = _system_text(messages)
    m = _CODEWORD_RE.search(system or "")
    if m:
        return m.group(0)
    return fallback


def _sse_chunk(obj):
    return ("data: " + json.dumps(obj, ensure_ascii=False) + "\n\n").encode("utf-8")


class _Handler(BaseHTTPRequestHandler):
    server_version = "f45-capture/1.0"

    def log_message(self, fmt, *args):  # silence default stderr chatter
        return

    def _read_body(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > _MAX_BODY:
            return None
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = {"_raw": raw[:4000].decode("utf-8", "replace")}
        return body

    def do_POST(self):
        path = urlparse(self.path).path
        body = self._read_body()
        store = self.server.capture_store
        if store is None:
            self.send_error(503, "capture store missing")
            return
        body = body if isinstance(body, dict) else {}
        seq = store.add(path, body, self.headers)
        messages = _messages(body)
        model = str(body.get("model") or "")
        scripted = _scripted_call(messages)
        hang_ms = 0
        hm = _HANG_RE.search(_last_user_text(messages) or "")
        if hm:
            try:
                hang_ms = max(0, min(int(hm.group(1)), _HANG_MAX_MS))
            except ValueError:
                hang_ms = 0
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            if hang_ms:
                # Keep the turn busy: headers are out, body is held for ``hang_ms``.
                time.sleep(hang_ms / 1000.0)
            if scripted is not None:
                name, arguments = scripted
                call = {
                    "choices": [{
                        "index": 0,
                        "delta": {
                            "tool_calls": [{
                                "index": 0,
                                "id": "f45call-%d" % seq,
                                "type": "function",
                                "function": {"name": name, "arguments": arguments},
                            }]
                        },
                        "finish_reason": None,
                    }],
                    "model": model,
                }
                self.wfile.write(_sse_chunk(call))
                self.wfile.write(_sse_chunk({
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
                    "model": model,
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
                }))
            else:
                text = _response_text(messages)
                self.wfile.write(_sse_chunk({
                    "choices": [{"index": 0, "delta": {"content": text}, "finish_reason": None}],
                    "model": model,
                }))
                self.wfile.write(_sse_chunk({
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                    "model": model,
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
                }))
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    def do_GET(self):
        if urlparse(self.path).path in ("/healthz", "/v1/healthz", "/"):
            payload = b'{"ok":true,"service":"f45-capture"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        self.send_error(404, "not found")


class CaptureServer:
    def __init__(self, directory, port=DEFAULT_PORT, host="127.0.0.1"):
        self.store = CaptureStore(directory)
        self.port = int(port)
        self.host = host
        self._httpd = None
        self._thread = None

    def start(self):
        self._httpd = ThreadingHTTPServer((self.host, self.port), _Handler)
        self._httpd.daemon_threads = True
        self._httpd.capture_store = self.store
        self._thread = threading.Thread(target=self._httpd.serve_forever,
                                        kwargs={"poll_interval": 0.05},
                                        name="f45-capture", daemon=True)
        self._thread.start()
        return {"host": self.host, "port": self.port, "dir": str(self.store.dir)}

    def stop(self):
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
            except Exception:
                pass
            try:
                self._httpd.server_close()
            except Exception:
                pass
        if self._thread is not None:
            try:
                self._thread.join(timeout=2.0)
            except Exception:
                pass


def load_requests(directory):
    rows = []
    root = Path(directory)
    if not root.exists():
        return rows
    for path in sorted(root.glob("req-*.json")):
        try:
            rows.append(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            continue
    return rows


def find_turn(requests, token):
    """Return requests whose user messages contain ``token`` (newest first)."""
    hits = []
    for rec in requests:
        body = rec.get("body") or {}
        text = _last_user_text(_messages(body))
        if token and token in (text or ""):
            hits.append(rec)
    return list(reversed(hits))


def system_of(rec):
    body = rec.get("body") or {}
    return _system_text(_messages(body))


def tools_of(rec):
    body = rec.get("body") or {}
    tools = body.get("tools")
    names = []
    if isinstance(tools, list):
        for item in tools:
            fn = item.get("function") if isinstance(item, dict) else None
            name = fn.get("name") if isinstance(fn, dict) else None
            if isinstance(name, str):
                names.append(name)
    return names


def tool_results_of(rec):
    """Return the text of every role=tool message in a captured request."""
    out = []
    for m in _messages((rec or {}).get("body") or {}):
        if isinstance(m, dict) and str(m.get("role")).lower() == "tool":
            out.append(_text_of(m.get("content")))
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ns = ap.parse_args()
    srv = CaptureServer(ns.dir, ns.port)
    print(json.dumps(srv.start(), ensure_ascii=False))
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        srv.stop()
