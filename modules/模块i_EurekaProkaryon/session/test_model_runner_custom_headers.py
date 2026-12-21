"""叶 B：自定义请求头（provider_contract.headers）内核消费侧回归（RED 先证）。

覆盖：
a) contract ``headers`` 经 ``ProviderRunnerPool.resolve`` → chat 到本地 fake server 收到；
b) 保留头（Authorization / Content-Type / Host 等）被丢，基础头保持；
c) 自定义 ``x-opencode-session`` 覆盖自动头；opencode 默认仍带自动头；非 opencode 不带自动头但自定义头照常；
d) 自定义 ``User-Agent`` 覆盖默认 UA；
e) 非法 contract headers 形状抛 ``ProviderContractError(provider_contract_invalid_shape)``；
   非法名 / CRLF / NUL / 保留名被丢弃；
f) 契约 headers 变化后 Pool 按 mtime/size 重载生效；
g) ``ModelRunner.from_provider_contract`` 同样带 headers（含过滤与非法形状抛错）；
h) ``ProviderRunnerPool.status()`` 与 ``ModelRunner.status()`` 不泄漏 header 值；
j) responses / streaming 路径共用 ``_build_request``，自定义头同样出现。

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
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_ARMS_DIR = os.path.join(_MODULE_DIR, "arms")
for _path in (_HERE, _AEP_DIR, _ARMS_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import model_runner as mr  # noqa: E402
from model_runner import ModelRunner, ProviderContractError  # noqa: E402
from provider_runner_pool import ProviderRunnerPool, _parse_provider_specs  # noqa: E402

KEY_ENV = "LEAFB_HEADERS_API_KEY"
TEST_KEY = "test-key-leafb"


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
        headers = {key.lower(): value for key, value in self.headers.items()}
        record = {"path": self.path, "headers": headers, "payload": payload}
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
            name="fake-custom-header-server", daemon=True)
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


def _write_contract(path: str, base_url: str, *, headers=None,
                    provider: str = "pa", extra: dict | None = None,
                    api: str | None = None) -> str:
    entry: dict = {
        "base_url": base_url,
        "api_key_env": KEY_ENV,
        "models": {"ref-one": "mapped-one"},
    }
    if headers is not None:
        entry["headers"] = headers
    if api is not None:
        entry["api"] = api
    if extra:
        entry.update(extra)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"providers": {provider: entry}}, handle, ensure_ascii=False)
    return path


def _pool(path: str, **env) -> ProviderRunnerPool:
    return ProviderRunnerPool(path, env={
        KEY_ENV: TEST_KEY,
        "EUREKA_PROVIDER_KEYS_PATH": os.path.join(
            os.path.dirname(path), "absent_keys_overlay.json"),
        "F701_MODEL_STREAM": "0",
        **env,
    })


def _bump_mtime(path: str) -> None:
    stat = os.stat(path)
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 10_000_000_000))


def _msgs() -> list[dict]:
    return [{"role": "user", "content": "hi"}]


def _request_header(req, name: str) -> str | None:
    lower = name.lower()
    for key, value in req.header_items():
        if key.lower() == lower:
            return value
    for key, value in getattr(req, "headers", {}).items():
        if key.lower() == lower:
            return value
    return None


# ------------------------------------------------------- a) contract -> headers
def test_contract_headers_reach_fake_server(tmp_path, server):
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url,
        headers={"x-custom": "hello-leafb", "X-Api-Key": "user-key-123"})
    pool = _pool(contract)
    resolved = pool.resolve("pa", "ref-one")
    response = resolved.runner.chat(_msgs())
    assert response.http_status == 200
    headers = server.last_request()["headers"]
    assert headers.get("x-custom") == "hello-leafb"
    assert headers.get("x-api-key") == "user-key-123"


# --------------------------------------------- b) reserved headers are dropped
def test_reserved_headers_dropped_and_core_headers_preserved(tmp_path, server):
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url,
        headers={
            "Authorization": "Bearer evil",
            "Proxy-Authorization": "Basic evil",
            "Host": "evil.example",
            "Content-Length": "999",
            "Content-Type": "text/plain",
            "Transfer-Encoding": "chunked",
            "Connection": "close",
            "Upgrade": "websocket",
            "TE": "trailers",
            "Trailer": "Expires",
            "X-Keep": "yes",
        })
    pool = _pool(contract)
    response = pool.resolve("pa", "ref-one").runner.chat(_msgs())
    assert response.http_status == 200
    headers = server.last_request()["headers"]
    assert headers.get("authorization") == f"Bearer {TEST_KEY}"
    assert headers.get("content-type", "").startswith("application/json")
    assert headers.get("host") != "evil.example"
    assert headers.get("x-keep") == "yes"
    for banned in ("proxy-authorization", "upgrade", "te", "trailer"):
        assert banned not in headers, f"保留头 {banned} 不得透传"


# --------------------------------------- c) x-opencode-session override/default
def test_custom_opencode_session_header_overrides_auto(tmp_path, server):
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url,
        provider="opencode-go",
        headers={"x-opencode-session": "eureka-custom-override"})
    pool = _pool(contract)
    response = pool.resolve("opencode-go", "ref-one").runner.chat(_msgs())
    assert response.http_status == 200
    assert server.last_request()["headers"].get("x-opencode-session") == \
        "eureka-custom-override"


def test_opencode_family_without_custom_still_has_auto_session(tmp_path, server):
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url, provider="opencode-go")
    pool = _pool(contract)
    response = pool.resolve("opencode-go", "ref-one").runner.chat(_msgs())
    assert response.http_status == 200
    auto = server.last_request()["headers"].get("x-opencode-session")
    assert isinstance(auto, str) and auto.strip()


def test_non_opencode_provider_no_auto_session_but_custom_headers_sent(tmp_path, server):
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url,
        provider="deepseek", headers={"x-custom": "non-opencode"})
    pool = _pool(contract)
    response = pool.resolve("deepseek", "ref-one").runner.chat(_msgs())
    assert response.http_status == 200
    headers = server.last_request()["headers"]
    assert "x-opencode-session" not in headers
    assert headers.get("x-custom") == "non-opencode"


# ----------------------------------------------------- d) User-Agent override
def test_custom_user_agent_overrides_default(tmp_path, server):
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url,
        headers={"User-Agent": "custom-eureka-agent/9.9"})
    pool = _pool(contract)
    response = pool.resolve("pa", "ref-one").runner.chat(_msgs())
    assert response.http_status == 200
    assert server.last_request()["headers"].get("user-agent") == \
        "custom-eureka-agent/9.9"
    assert mr.DEFAULT_USER_AGENT != "custom-eureka-agent/9.9"


# ---------------------------------------- e) invalid shapes / invalid entries
@pytest.mark.parametrize("bad_headers", [
    "not-an-object",
    ["x-a", "b"],
    123,
    {"x-num": 42},
    {"x-null": None},
    {"x-list": ["a"]},
])
def test_invalid_contract_headers_shape_raises_typed(tmp_path, server, bad_headers):
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url, headers=bad_headers)
    pool = _pool(contract)
    with pytest.raises(ProviderContractError) as excinfo:
        pool.resolve("pa", "ref-one")
    assert excinfo.value.code == "provider_contract_invalid_shape"
    assert server.state.requests == []


def test_non_string_key_raises_in_spec_parser():
    raw_contract = {"providers": {"pa": {
        "base_url": "http://127.0.0.1:9",
        "api_key_env": KEY_ENV,
        "models": {"ref-one": "mapped-one"},
        "headers": {1: "v"},
    }}}
    with pytest.raises(ProviderContractError) as excinfo:
        _parse_provider_specs(raw_contract)
    assert excinfo.value.code == "provider_contract_invalid_shape"
    assert str(excinfo.value).find("v") == -1 or "headers" in str(excinfo.value)


def test_invalid_names_crlf_nul_dropped_valid_kept(tmp_path, server):
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url,
        headers={
            "bad name": "space-in-name",
            "x-crlf": "a\r\nX-Injected: 1",
            "x-lf": "a\nb",
            "x-nul": "a\x00b",
            "\u00e9x-bad": "non-ascii-name",
            "X-Valid": "kept",
            "x-empty": "",
        })
    pool = _pool(contract)
    response = pool.resolve("pa", "ref-one").runner.chat(_msgs())
    assert response.http_status == 200
    headers = server.last_request()["headers"]
    assert headers.get("x-valid") == "kept"
    assert headers.get("x-empty") == ""
    assert "bad name" not in headers
    assert "x-crlf" not in headers
    assert "x-lf" not in headers
    assert "x-nul" not in headers
    assert "x-injected" not in headers


def test_trailing_lf_header_name_dropped(tmp_path, server):
    # Python ``$`` 会匹配末尾 \n 之前：header 名须 fullmatch/\\Z 校验，trailing-LF 名必须丢弃。
    from model_runner import sanitize_custom_headers
    cleaned = sanitize_custom_headers({"X-Bad\n": "v", "X-Ok": "1"})
    assert cleaned == {"X-Ok": "1"}
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url,
        headers={"X-Bad\n": "v", "X-Ok": "1"})
    pool = _pool(contract)
    response = pool.resolve("pa", "ref-one").runner.chat(_msgs())
    assert response.http_status == 200
    headers = server.last_request()["headers"]
    assert headers.get("x-ok") == "1"
    assert "x-bad\n" not in headers and "x-bad" not in headers


# ---------------------------------------------------- f) hot reload of headers
def test_contract_headers_hot_reload(tmp_path, server):
    path = str(tmp_path / "contract.json")
    _write_contract(path, server.base_url, headers={"x-custom": "first"})
    pool = _pool(path)
    assert pool.resolve("pa", "ref-one").runner.chat(_msgs()).http_status == 200
    assert server.last_request()["headers"].get("x-custom") == "first"

    _write_contract(path, server.base_url, headers={"x-custom": "second-longer"})
    _bump_mtime(path)
    resolved = pool.resolve("pa", "ref-one")
    assert resolved.runner.chat(_msgs()).http_status == 200
    assert server.last_request()["headers"].get("x-custom") == "second-longer"
    assert pool.status()["generation"] == 2


# ---------------------------------------------- g) ModelRunner.from_provider_contract
def test_from_provider_contract_carries_and_filters_headers(tmp_path, server):
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url,
        headers={"x-custom": "from-contract", "Content-Type": "text/plain",
                 "bad name": "drop", "x-crlf": "a\r\nb"})
    runner = ModelRunner.from_provider_contract(
        contract, "pa/ref-one", env={KEY_ENV: TEST_KEY, "F701_MODEL_STREAM": "0"})
    response = runner.chat(_msgs())
    assert response.http_status == 200
    headers = server.last_request()["headers"]
    assert headers.get("x-custom") == "from-contract"
    assert headers.get("content-type", "").startswith("application/json")
    assert "bad name" not in headers and "x-crlf" not in headers


def test_from_provider_contract_invalid_headers_shape_raises(tmp_path, server):
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url, headers="bad-shape")
    with pytest.raises(ProviderContractError) as excinfo:
        ModelRunner.from_provider_contract(
            contract, "pa/ref-one", env={KEY_ENV: TEST_KEY})
    assert excinfo.value.code == "provider_contract_invalid_shape"


# --------------------------------------------------- h) status never leaks headers
def test_status_does_not_leak_header_values(tmp_path, server):
    secret_value = "leafb-header-secret-sentinel-7d1f"
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url,
        headers={"x-api-key": secret_value, "x-custom": "visible-should-not-leak"})
    pool = _pool(contract)
    resolved = pool.resolve("pa", "ref-one")
    pool_status = json.dumps(pool.status(), ensure_ascii=False)
    runner_status = json.dumps(resolved.runner.status(), ensure_ascii=False)
    for text in (pool_status, runner_status):
        assert secret_value not in text
        assert "visible-should-not-leak" not in text


# --------------------------- j) responses / streaming paths carry headers too
def test_responses_path_request_carries_custom_headers():
    runner = ModelRunner(
        api_key=TEST_KEY, base_url="https://api.example.com/v1", model="m",
        provider="pa", api="responses",
        headers={"x-custom": "responses-path", "Authorization": "evil"})
    req = runner._build_request({"model": "m", "input": [], "stream": True},
                                session_id="sess-1")
    assert _request_header(req, "x-custom") == "responses-path"
    assert _request_header(req, "authorization") == f"Bearer {TEST_KEY}"


def test_responses_chat_path_carries_custom_headers(monkeypatch):
    runner = ModelRunner(
        api_key=TEST_KEY, base_url="https://api.example.com/v1", model="m",
        provider="pa", api="responses", headers={"x-custom": "responses-chat"})
    captured: list = []

    def _fake_chat_stream(request, *args, **kwargs):
        captured.append(request)
        return "SENTINEL"

    monkeypatch.setattr(runner, "_chat_stream", _fake_chat_stream)
    result = runner.chat(_msgs())
    assert result == "SENTINEL"
    assert captured, "responses chat 未进入 _chat_stream（器械自检失败）"
    assert _request_header(captured[0], "x-custom") == "responses-chat"


def test_streaming_path_carries_custom_headers(tmp_path, server):
    contract = _write_contract(
        str(tmp_path / "contract.json"), server.base_url,
        headers={"x-custom": "stream-path"})
    pool = _pool(contract, F701_MODEL_STREAM="1")
    response = pool.resolve("pa", "ref-one").runner.chat(_msgs())
    assert response.http_status == 200
    assert response.stream is True and response.text == "OK"
    assert server.last_request()["headers"].get("x-custom") == "stream-path"


# ----------------------------------- constructor defense-in-depth / compat
def test_constructor_filters_headers_defense_in_depth():
    runner = ModelRunner(
        api_key=TEST_KEY, base_url="https://api.example.com/v1", model="m",
        headers={"x-ok": "1", "Authorization": "Bearer evil",
                 "Content-Type": "text/plain", 42: "non-string-key",
                 "x-num": 7, "x-crlf": "a\r\nb"})
    req = runner._build_request({"model": "m", "messages": []})
    assert _request_header(req, "x-ok") == "1"
    assert _request_header(req, "authorization") == f"Bearer {TEST_KEY}"
    assert _request_header(req, "content-type").startswith("application/json")
    for name in ("x-num", "x-crlf"):
        assert _request_header(req, name) is None


def test_default_constructor_without_headers_unchanged():
    runner = ModelRunner(api_key=TEST_KEY, base_url="http://127.0.0.1:9/v1",
                         model="m")
    req = runner._build_request({"model": "m", "messages": []})
    assert _request_header(req, "user-agent") == mr.DEFAULT_USER_AGENT
