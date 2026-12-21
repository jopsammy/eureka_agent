"""opencode / opencode-go 内核请求头 ``x-opencode-session`` 回归。

背景：``POST https://opencode.ai/zen/go/v1/chat/completions`` 缺该头 →
HTTP 400 ``MissingSessionID``；带非空头 → HTTP 200。

判据（先 RED 后 GREEN）：
- provider 家族 ``opencode`` / ``opencode-go`` 必带非空 ``x-opencode-session``；
- base_url host 为 ``opencode.ai`` / ``*.opencode.ai`` 亦属家族；
- 非 opencode 家族不得携带该头（回归保护）；
- ``chat(session_id=...)`` 传入值优先；缺省用每 runner 稳定非空默认值；
- 流式 / 非流式 / responses 路径都带该头。

纯本地 fake HTTP server 捕获请求头，不触网、不打印密钥。
"""

from __future__ import annotations

import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import model_runner as mr  # noqa: E402

HEADER = "x-opencode-session"


class _CaptureState:
    def __init__(self) -> None:
        self.requests: list[dict] = []
        self.lock = threading.Lock()


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            payload = {}
        # 只保留判定所需字段，不保存 Authorization（即使本地测试 key 也不滞留）。
        record = {
            "path": self.path,
            "session_header": self.headers.get(HEADER),
            "payload": payload,
        }
        state: _CaptureState = self.server.capture  # type: ignore[attr-defined]
        with state.lock:
            state.requests.append(record)
        if payload.get("stream"):
            body = (
                b'data: {"choices":[{"index":0,"delta":{"content":"OK"}}]}\n\n'
                b"data: [DONE]\n\n"
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        body = json.dumps({
            "model": payload.get("model") or "m",
            "choices": [{"index": 0,
                         "message": {"role": "assistant", "content": "OK"},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class _LocalServer:
    def __init__(self) -> None:
        self.state = _CaptureState()
        self._httpd = None
        self._thread = None

    def start(self) -> "_LocalServer":
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        httpd.daemon_threads = True
        httpd.capture = self.state  # type: ignore[attr-defined]
        self._httpd = httpd
        self._thread = threading.Thread(
            target=httpd.serve_forever, kwargs={"poll_interval": 0.02},
            name="fake-opencode-header-server", daemon=True)
        self._thread.start()
        return self

    @property
    def base_url(self) -> str:
        assert self._httpd is not None
        host, port = self._httpd.server_address[0], int(self._httpd.server_address[1])
        return f"http://{host}:{port}"

    def stop(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
        if self._thread is not None:
            self._thread.join(timeout=5.0)
        self._httpd = None
        self._thread = None

    def last_request(self) -> dict:
        with self.state.lock:
            assert self.state.requests, "fake server 未收到任何请求（器械自检失败）"
            return self.state.requests[-1]


@pytest.fixture
def server():
    srv = _LocalServer().start()
    try:
        yield srv
    finally:
        srv.stop()


def _request_header(req) -> str | None:
    for key, value in req.header_items():
        if key.lower() == HEADER:
            return value
    for key, value in getattr(req, "headers", {}).items():
        if key.lower() == HEADER:
            return value
    return None


def _msgs() -> list[dict]:
    return [{"role": "user", "content": "hi"}]


@pytest.mark.parametrize("provider", ["opencode", "opencode-go", " OpenCode-Go "])
def test_opencode_family_chat_sends_non_empty_header(server, provider):
    runner = mr.ModelRunner(api_key="test-key", base_url=server.base_url,
                            model="m", provider=provider, stream=False)
    response = runner.chat(_msgs())
    assert response.http_status == 200
    assert response.text == "OK"
    header = server.last_request()["session_header"]
    assert isinstance(header, str) and header.strip(), \
        f"provider={provider!r} 必须携带非空 {HEADER}"


def test_base_url_host_rule_for_opencode_family():
    cases = [
        ("https://opencode.ai/zen/v1", True),
        ("https://opencode.ai/zen/go/v1", True),
        ("https://api.opencode.ai/zen/v1", True),
        ("https://api.openai.com/v1", False),
        ("https://notopencode.ai/v1", False),
        ("http://127.0.0.1:1234/v1", False),
    ]
    for base_url, expected in cases:
        runner = mr.ModelRunner(api_key="test-key", base_url=base_url,
                                model="m", provider="")
        req = runner._build_request({"model": "m", "messages": []})
        header = _request_header(req)
        if expected:
            assert isinstance(header, str) and header.strip(), \
                f"base_url={base_url} 应带非空 {HEADER}"
        else:
            assert header is None, f"base_url={base_url} 不应带 {HEADER}"


def test_non_opencode_family_does_not_send_header(server):
    for provider in ("deepseek", ""):
        runner = mr.ModelRunner(api_key="test-key", base_url=server.base_url,
                                model="m", provider=provider, stream=False)
        response = runner.chat(_msgs())
        assert response.http_status == 200
        assert server.last_request()["session_header"] is None, \
            f"非 opencode 家族 provider={provider!r} 不得携带 {HEADER}"


def test_chat_session_id_override_and_stable_default(server):
    runner = mr.ModelRunner(api_key="test-key", base_url=server.base_url,
                            model="m", provider="opencode-go", stream=False)

    runner.chat(_msgs(), session_id="sess-test-123")
    assert server.last_request()["session_header"] == "sess-test-123"

    runner.chat(_msgs())
    first_default = server.last_request()["session_header"]
    assert isinstance(first_default, str) and first_default.strip()

    runner.chat(_msgs())
    second_default = server.last_request()["session_header"]
    assert second_default == first_default, "同一 runner 缺省 session id 必须稳定"

    other = mr.ModelRunner(api_key="test-key", base_url=server.base_url,
                           model="m", provider="opencode-go", stream=False)
    other.chat(_msgs())
    other_default = server.last_request()["session_header"]
    assert isinstance(other_default, str) and other_default.strip()


def test_stream_chat_carries_header_and_returns_text(server):
    runner = mr.ModelRunner(api_key="test-key", base_url=server.base_url,
                            model="m", provider="opencode-go", stream=True)
    response = runner.chat(_msgs(), session_id="sess-stream-1")
    assert response.http_status == 200
    assert response.stream is True
    assert response.text == "OK"
    record = server.last_request()
    assert record["payload"]["stream"] is True
    assert record["session_header"] == "sess-stream-1"


def test_responses_build_request_and_chat_path_carry_header(monkeypatch):
    runner = mr.ModelRunner(api_key="test-key", base_url="https://opencode.ai/zen/v1",
                            model="m", provider="opencode-go", api="responses")

    req = runner._build_request({"model": "m", "input": [], "stream": True},
                                session_id="sess-resp-1")
    assert _request_header(req) == "sess-resp-1"

    req_default = runner._build_request({"model": "m", "input": [], "stream": True})
    default_header = _request_header(req_default)
    assert isinstance(default_header, str) and default_header.strip()

    captured: list = []

    def _fake_chat_stream(request, *args, **kwargs):
        captured.append(request)
        return "SENTINEL"

    monkeypatch.setattr(runner, "_chat_stream", _fake_chat_stream)
    result = runner.chat(_msgs(), session_id="sess-resp-chat")
    assert result == "SENTINEL"
    assert captured, "chat(responses) 未进入 _chat_stream（器械自检失败）"
    assert _request_header(captured[0]) == "sess-resp-chat"
