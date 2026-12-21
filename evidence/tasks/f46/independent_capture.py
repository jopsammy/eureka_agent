"""f46 P5e 独立复核 · 通道 B 独立 capture（自起本地 OpenAI 兼容捕获服务）。

路线：自起 HTTP 捕获服务 -> 真实 ModelRunner(base_url 指向本地, stream=False)
-> 真实 ExecutionService（FakeEventPort + 自写 StubPool/StubController）发一次 prompt
-> 断言发往 /chat/completions 的 messages[0].role == "system"：
   EUREKA_SYSTEM_HINT=on 时 system 含环境提示；off 时不含。
不引用实现者 capture 文件，system 片段全部来自本脚本自己的捕获。
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import independent_common as C

HINT_RE = re.compile(r"本系统属于 (windows|mac|linux) 系统|本系统是(中文|非中文)系统")

OVERRIDE_KEYS = (
    "EUREKA_SYSTEM_HINT_SCOPE",
    "EUREKA_SYSTEM_HINT_OS",
    "EUREKA_SYSTEM_HINT_CHINESE",
    "EUREKA_SYSTEM_HINT_TEXT",
    "EUREKA_PROVIDER_CONTRACT",
)


class _CaptureHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    records: list = []
    lock = threading.Lock()

    def log_message(self, *args):  # noqa: D401 - 静默
        return

    def do_POST(self):  # noqa: N802 - http.server 协议
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = {"_unparsed": raw.decode("utf-8", "replace")}
        with self.lock:
            self.records.append({"path": self.path, "body": body})
        payload = {
            "id": "indep-capture",
            "object": "chat.completion",
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": "captured-ok"}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }
        data = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class _StubPool:
    def place(self, session_id):
        return "shard-0"

    def bind_session(self, session_id, shard_id, state=None):
        return None

    def mark_state(self, session_id, state):
        return None

    def migrate_session(self, session_id, shard_id):
        return None

    def snapshot(self):
        return {"shards": [{"shard_id": "shard-0"}], "mode": "fixed"}


class _StubController:
    def __init__(self, port, executor_id="indep-exec"):
        self.port = port
        self.executor_id = executor_id

    def acquire(self, session_id, shard_id):
        return self.port.acquire(session_id=session_id, executor_id=self.executor_id,
                                 shard_id=shard_id, ttl_ms=60000)

    def renew(self, session_id, fencing_token):
        return self.port.renew(session_id=session_id, executor_id=self.executor_id,
                               fencing_token=fencing_token, ttl_ms=60000)

    def release(self, session_id, fencing_token, *, executor_id=None, shard_id=None):
        return self.port.release(session_id=session_id,
                                 executor_id=executor_id or self.executor_id,
                                 fencing_token=fencing_token)

    def lease(self, session_id):
        return self.port.get_lease(session_id)


def _clear_overrides():
    for key in OVERRIDE_KEYS:
        os.environ.pop(key, None)


def _run_one(tag, hint_value, http_port):
    os.environ["EUREKA_SYSTEM_HINT"] = hint_value
    _clear_overrides()

    import prompt_assembly
    import system_env_hint
    from config import ExecConfig
    from execution import ExecutionService
    from fake_event_port import FakeEventPort
    from model_runner import ModelRunner

    prompt_assembly._CACHE.clear()
    system_env_hint.detect_system_env.cache_clear()
    with _CaptureHandler.lock:
        _CaptureHandler.records.clear()

    config = ExecConfig.from_env(env={})
    event_port = FakeEventPort()
    service = ExecutionService(
        port=event_port,
        pool=_StubPool(),
        controller=_StubController(event_port),
        config=config,
        runner=ModelRunner(api_key="indep-key",
                           base_url="http://127.0.0.1:%d" % http_port,
                           model="indep-model", stream=False,
                           enabled=True, timeout_s=40),
        delta_sink=False,
    )
    session_id = None
    try:
        code, created = service.create_session(
            {"agent": "eureka", "model": {"provider": "local", "model_id": "indep-model"}})
        if code not in (200, 201):
            raise C.BlockedError("create_session 非 2xx: %s %s" % (code, created))
        session_id = created["session_id"]
        C.beat("%s:prompt" % tag)
        code2, admitted = service.prompt(session_id, {"text": "ping-from-indep"})
        if code2 != 202:
            raise C.BlockedError("prompt 非 202: %s %s" % (code2, admitted))
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            C.beat("%s:wait" % tag)
            if event_port.terminal_count(session_id) >= 1:
                break
            time.sleep(0.05)
        terminal = event_port.terminal_count(session_id)
    finally:
        try:
            service.shutdown()
        except Exception:
            pass

    with _CaptureHandler.lock:
        records = list(_CaptureHandler.records)
    request_count = len(records)
    if request_count < 1:
        raise C.BlockedError("%s: 捕获服务未收到任何请求" % tag)
    if terminal < 1:
        raise C.VerificationError("%s: run 未达终态（terminal_count=%s）" % (tag, terminal))

    target = None
    for rec in records:
        if str(rec.get("path", "")).endswith("/chat/completions"):
            target = rec
    if target is None:
        raise C.VerificationError("%s: 未捕获到 /chat/completions 请求（paths=%s）"
                                  % (tag, [r.get("path") for r in records]))
    messages = (target.get("body") or {}).get("messages")
    if not isinstance(messages, list) or not messages:
        raise C.VerificationError("%s: 请求缺少 messages" % tag)
    first_role = messages[0].get("role")
    first_content = messages[0].get("content")
    if first_role != "system":
        raise C.VerificationError("%s: messages[0].role=%r（期望 system）" % (tag, first_role))

    hit = HINT_RE.search(first_content or "")
    hint_line = ""
    for line in str(first_content or "").splitlines():
        if "本系统" in line:
            hint_line = line.strip()
            break

    if hint_value == "on":
        if not hit:
            raise C.VerificationError("%s: on 时 system 未含环境提示" % tag)
    else:
        if hit:
            raise C.VerificationError("%s: off 时 system 仍含环境提示: %r"
                                      % (tag, hint_line))

    return {
        "hint_value": hint_value,
        "request_count": request_count,
        "terminal_count": terminal,
        "system_len": len(first_content or ""),
        "system_has_hint": bool(hit),
        "system_hint_line": hint_line,
    }


def main():
    C.bootstrap()
    os.environ["EUREKA_ALLOW_FAKE_EVENT_PLANE"] = "1"
    handler = _CaptureHandler
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    http_port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05},
                              daemon=True)
    thread.start()
    try:
        on = _run_one("capture-on", "on", http_port)
        off = _run_one("capture-off", "off", http_port)
    finally:
        server.shutdown()
        server.server_close()
        C.beat("capture:server-closed")

    result = {
        "http_port": http_port,
        "on": on,
        "off": off,
        "on_has_hint": on["system_has_hint"],
        "off_has_hint": off["system_has_hint"],
        "on_system_hint_line": on["system_hint_line"],
    }
    return result


if __name__ == "__main__":
    raise SystemExit(C.run_gate(main, "capture"))
