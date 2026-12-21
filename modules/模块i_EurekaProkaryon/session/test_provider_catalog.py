"""provider catalog 端点契约测试（通道 A，fake provider 池，零费用）。

覆盖 ``GET /api/provider/catalog``：
- 200、形状 ``{providers:{name:{models,variants,default_variant,unknown_variant_policy}}}``；
- **脱敏**：不含 base_url / api_key_env / credential_present / key；
- 无 provider 池 → 200 ``{"providers": {}}``；
- 契约非法 → 503（显式，不静默空表）。

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import urllib.error
import urllib.request

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from http_api import ExecutionApp, make_server  # noqa: E402
from provider_runner_pool import ProviderRunnerPool  # noqa: E402

SECRET = "sk-REDACTED"
KEY_ENV = "CATALOG_TEST_API_KEY"


def _write_contract(path: str, providers: dict) -> str:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"providers": providers}, handle, ensure_ascii=False)
    return path


class _Cfg:
    def __init__(self) -> None:
        self.instance_id = "catalog-test"
        self.instance_offset = 0
        self.port = 0
        self.aep_control = False
        self.sse_heartbeat_ms = 120
        self.sse_max_backlog = 64
        self.repo_root = ""
        self.agents_dir = ""


class _ServiceWithPool:
    """仅暴露 ``_runner_pool()`` 的 service 替身（catalog 唯一依赖面）。"""

    def __init__(self, pool) -> None:
        self._pool = pool

    def _runner_pool(self):
        return self._pool

    def note_rejection(self):
        return None

    def note_sse_drop(self):
        return None

    def shutdown(self):
        return None


class _ServiceNoPool:
    def note_rejection(self):
        return None

    def note_sse_drop(self):
        return None

    def shutdown(self):
        return None


def _start(app):
    server = make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    return {"app": app, "server": server, "thread": thread,
            "host": "127.0.0.1", "port": int(server.server_address[1])}


def _stop(stack) -> None:
    try:
        stack["app"].stop()
    finally:
        stack["server"].shutdown()
        stack["server"].server_close()
        stack["thread"].join(timeout=5)


def _get_json(stack, path: str, timeout: float = 8.0):
    request = urllib.request.Request(f"http://{stack['host']}:{stack['port']}{path}")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status), json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return int(exc.code), json.loads(exc.read().decode("utf-8"))


@pytest.fixture
def catalog_stack(tmp_path):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "deepseek": {
            "base_url": "https://api.deepseek.com/v1",
            "api_key_env": KEY_ENV,
            "models": {"deepseek-v4-flash": "deepseek-v4-flash",
                       "deepseek-flash": {"model": "deepseek-flash"}},
        },
        "pa": {
            "base_url": "https://example.invalid/v1",
            "api_key_env": KEY_ENV,
            "models": {"ref-one": "mapped-one"},
            "variants": {"fast": {"temperature": 0.1}},
            "default_variant": "fast",
            "unknown_variant_policy": "strict",
        },
    })
    pool = ProviderRunnerPool(contract, env={KEY_ENV: SECRET})
    app = ExecutionApp(service=_ServiceWithPool(pool), config=_Cfg())
    stack = _start(app)
    try:
        yield stack
    finally:
        _stop(stack)


def test_catalog_shape_and_sanitized(catalog_stack):
    status, body = _get_json(catalog_stack, "/api/provider/catalog")
    assert status == 200, body
    assert set(body) == {"providers"}, body
    providers = body["providers"]
    assert set(providers) == {"deepseek", "pa"}, providers

    deepseek = providers["deepseek"]
    assert set(deepseek) == {"models", "variants", "default_variant",
                             "unknown_variant_policy", "model_variants",
                             "model_default_variant", "model_capabilities"}, deepseek
    assert deepseek["models"] == ["deepseek-flash", "deepseek-v4-flash"], deepseek
    assert deepseek["variants"] == []
    assert deepseek["default_variant"] is None
    assert deepseek["unknown_variant_policy"] == "fallback"
    assert deepseek["model_variants"] == {}
    assert deepseek["model_default_variant"] == {}
    assert set(deepseek["model_capabilities"]) == {
        "deepseek-flash", "deepseek-v4-flash"}

    pa = providers["pa"]
    assert pa["models"] == ["ref-one"]
    assert pa["variants"] == ["fast"]
    assert pa["default_variant"] == "fast"
    assert pa["unknown_variant_policy"] == "strict"

    # 脱敏：整条响应不得含敏感字段 / 密钥字面量
    text = json.dumps(body, ensure_ascii=False)
    assert SECRET not in text
    for forbidden in ("base_url", "api_key_env", "credential_present",
                      "api_key", "example.invalid", "api.deepseek.com"):
        assert forbidden not in text, f"catalog 不得透出 {forbidden}"


def test_catalog_empty_without_pool(monkeypatch):
    monkeypatch.delenv("EUREKA_PROVIDER_CONTRACT", raising=False)
    app = ExecutionApp(service=_ServiceNoPool(), config=_Cfg())
    stack = _start(app)
    try:
        status, body = _get_json(stack, "/api/provider/catalog")
    finally:
        _stop(stack)
    assert status == 200, body
    assert body == {"providers": {}}, body


def test_catalog_invalid_contract_is_503(tmp_path, monkeypatch):
    monkeypatch.delenv("EUREKA_PROVIDER_CONTRACT", raising=False)
    # providers 为空 → ProviderContractError(provider_contract_invalid_shape) → 503
    contract = _write_contract(str(tmp_path / "contract.json"), {})
    pool = ProviderRunnerPool(contract, env={KEY_ENV: SECRET})
    app = ExecutionApp(service=_ServiceWithPool(pool), config=_Cfg())
    stack = _start(app)
    try:
        status, body = _get_json(stack, "/api/provider/catalog")
    finally:
        _stop(stack)
    assert status == 503, body
    assert SECRET not in json.dumps(body, ensure_ascii=False)


def _catalog_stack(tmp_path, providers: dict):
    contract = _write_contract(str(tmp_path / "contract.json"), providers)
    pool = ProviderRunnerPool(contract, env={KEY_ENV: SECRET})
    app = ExecutionApp(service=_ServiceWithPool(pool), config=_Cfg())
    return _start(app)


def test_catalog_model_levels_and_capabilities(tmp_path):
    stack = _catalog_stack(tmp_path, {
        "deepseek": {
            "base_url": "https://api.deepseek.com/v1",
            "api_key_env": KEY_ENV,
            "models": {
                "deepseek-flash": {
                    "model": "deepseek-flash",
                    "limit": {"context": 1380000},
                    "variants": {
                        "high": {
                            "thinking": {"type": "enabled"},
                            "reasoning_effort": "high",
                        },
                    },
                    "default_variant": "high",
                    "capabilities": {
                        "supported": True,
                        "levels": ["auto", "off", "low", "medium", "high", "max"],
                        "closable": True,
                        "approximate": {"medium": "folded"},
                        "source": "contract:deepseek-flash",
                    },
                },
            },
        },
    })
    try:
        status, body = _get_json(stack, "/api/provider/catalog")
    finally:
        _stop(stack)
    assert status == 200, body
    entry = body["providers"]["deepseek"]
    assert entry["model_variants"] == {"deepseek-flash": ["high"]}
    assert entry["model_default_variant"] == {"deepseek-flash": "high"}
    caps = entry["model_capabilities"]["deepseek-flash"]
    assert set(caps) == {
        "supported", "levels", "closable", "approximate", "source"}
    assert caps["levels"][0] == "auto"
    assert caps["source"] == "contract:deepseek-flash"

    text = json.dumps(body, ensure_ascii=False)
    assert "reasoning_effort" not in text
    assert "thinking" not in text
    assert '"options"' not in text


def test_catalog_unknown_family_supported_false(tmp_path):
    stack = _catalog_stack(tmp_path, {
        "custom": {
            "base_url": "https://example.invalid/v1",
            "api_key_env": KEY_ENV,
            "models": {"ref-one": "mapped-one"},
        },
    })
    try:
        status, body = _get_json(stack, "/api/provider/catalog")
    finally:
        _stop(stack)
    assert status == 200, body
    caps = body["providers"]["custom"]["model_capabilities"]["ref-one"]
    assert caps["supported"] is False
    assert caps["levels"] == ["auto"]
    assert caps["source"] == "unknown"


def test_catalog_legacy_contract_without_model_fields(catalog_stack):
    _, body = _get_json(catalog_stack, "/api/provider/catalog")
    pa = body["providers"]["pa"]
    assert pa["variants"] == ["fast"]
    assert pa["default_variant"] == "fast"
    assert pa["model_variants"] == {}
    assert pa["model_default_variant"] == {}
    assert pa["model_capabilities"]["ref-one"]["supported"] is False
