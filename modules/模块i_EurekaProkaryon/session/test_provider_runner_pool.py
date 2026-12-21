"""P5：provider runner 池 + ``ModelRunner.chat(options=...)`` 单测（fake provider，零费用）。

覆盖（FC4）：
1. 多 provider 隔离（各自 base_url / model / 池化实例）；
2. variant → options 映射（显式 variant / 空 variant → default_variant）；
3. 缺件 typed：provider / model / base / key_env / variant / ref / 缺钥 → 不回落；
4. 契约文件 mtime/size 热更新；在途调用方保留旧 runner；
5. options 不覆盖受保护字段（model/messages/tools/tool_choice/stream）；
6. 密钥只从 env 读取，状态/异常不回显。

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import json
import logging
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_ARMS_DIR = os.path.join(_MODULE_DIR, "arms")
for _path in (_HERE, _AEP_DIR, _ARMS_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from fake_openai_server import FakeOpenAIServer  # noqa: E402
from model_runner import (  # noqa: E402
    DEFAULT_MODEL,
    ModelBlockedError,
    ProviderContractError,
    PROTECTED_PAYLOAD_KEYS,
)
from provider_runner_pool import ProviderRunnerPool  # noqa: E402

SECRET = "sk-REDACTED"
KEY_ENV = "P5_TEST_API_KEY"


# ------------------------------------------------------------------ helpers
def _write_contract(path: str, providers: dict) -> str:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"providers": providers}, handle, ensure_ascii=False)
    return path


def _provider(base_url: str, models: dict, *, api_key_env: str = KEY_ENV,
              variants: dict | None = None, default_variant: str | None = None,
              extra: dict | None = None) -> dict:
    entry: dict = {"base_url": base_url, "api_key_env": api_key_env, "models": models}
    if variants is not None:
        entry["variants"] = variants
    if default_variant is not None:
        entry["default_variant"] = default_variant
    if extra:
        entry.update(extra)
    return entry


@pytest.fixture
def server_a():
    server = FakeOpenAIServer(mode="ok").start()
    try:
        yield server
    finally:
        server.stop()


@pytest.fixture
def server_b():
    server = FakeOpenAIServer(mode="ok").start()
    try:
        yield server
    finally:
        server.stop()


def _pool(path: str, **env) -> ProviderRunnerPool:
    return ProviderRunnerPool(path, env={KEY_ENV: "test-key", **env})


# ------------------------------------------------- 1. multi-provider isolation
def test_multi_provider_isolation_and_pooling(tmp_path, server_a, server_b):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"shared-ref": "pa-model"}),
        "pb": _provider(server_b.base_url, {"shared-ref": "pb-model"}),
    })
    pool = _pool(contract)

    resolved_a = pool.resolve("pa", "shared-ref")
    resolved_b = pool.resolve("pb", "shared-ref")

    assert resolved_a.runner.base_url == server_a.base_url.rstrip("/")
    assert resolved_b.runner.base_url == server_b.base_url.rstrip("/")
    assert resolved_a.runner.model == "pa-model"
    assert resolved_b.runner.model == "pb-model"
    assert resolved_a.runner.provider == "pa"
    assert resolved_b.runner.provider == "pb"
    assert resolved_a.runner is not resolved_b.runner

    # 同 provider/ref 复用同一 runner（池化）
    assert pool.resolve("pa", "shared-ref").runner is resolved_a.runner

    response = resolved_a.runner.chat([{"role": "user", "content": "hi"}])
    assert response.http_status == 200
    assert len(server_a.requests) == 1
    assert server_b.requests == [], "provider 隔离：不得串到另一个 provider"
    assert server_a.requests[0]["model"] == "pa-model"


def test_full_model_ref_form_and_prefix_mismatch(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"}),
    })
    pool = _pool(contract)

    for ref in ("pa/ref-one", "pa:ref-one"):
        resolved = pool.resolve("pa", ref)
        assert resolved.runner.model == "mapped-one"
        assert resolved.model_ref == "ref-one"

    with pytest.raises(ProviderContractError) as excinfo:
        pool.resolve("pa", "pb/ref-one")
    assert excinfo.value.code == "provider_contract_ref_invalid"


# ------------------------------------------------------ 2. variant -> options
def test_variant_maps_to_options_and_default(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(
            server_a.base_url, {"ref-one": "mapped-one"},
            variants={
                "fast": {"temperature": 0.1, "max_tokens": 32},
                "deep": {"reasoning_effort": "high"},
            },
            default_variant="fast",
        ),
    })
    pool = _pool(contract)

    fast = pool.resolve("pa", "ref-one", "fast")
    deep = pool.resolve("pa", "ref-one", "deep")
    default = pool.resolve("pa", "ref-one", None)
    empty = pool.resolve("pa", "ref-one", "")

    assert fast.options == {"temperature": 0.1, "max_tokens": 32}
    assert fast.variant == "fast"
    assert deep.options == {"reasoning_effort": "high"}
    assert deep.variant == "deep"
    assert default.options == {"temperature": 0.1, "max_tokens": 32}
    assert default.variant == "fast"
    assert empty.options == default.options

    # options 不改变 runner 身份（同一 provider/ref 共享）
    assert fast.runner is deep.runner is default.runner
    # 返回对象可解包为 (runner, options)
    runner, options = deep
    assert runner is deep.runner and options == {"reasoning_effort": "high"}


def test_empty_variant_without_default_yields_no_options(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"}),
    })
    pool = _pool(contract)
    resolved = pool.resolve("pa", "ref-one")
    assert resolved.options == {}
    assert resolved.variant is None


# --------------------------------------------------------- 3. typed fail-closed
def test_missing_provider_typed(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"}),
    })
    pool = _pool(contract)
    with pytest.raises(ProviderContractError) as excinfo:
        pool.resolve("pb", "ref-one")
    assert excinfo.value.code == "provider_contract_provider_missing"


def test_missing_model_mapping_typed(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"}),
    })
    pool = _pool(contract)
    with pytest.raises(ProviderContractError) as excinfo:
        pool.resolve("pa", "ref-absent")
    assert excinfo.value.code == "provider_contract_model_missing"


def test_missing_base_url_typed(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": {"api_key_env": KEY_ENV, "models": {"ref-one": "mapped-one"}},
    })
    pool = _pool(contract)
    with pytest.raises(ProviderContractError) as excinfo:
        pool.resolve("pa", "ref-one")
    assert excinfo.value.code == "provider_contract_base_missing"


def test_missing_key_env_typed(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": {"base_url": server_a.base_url, "models": {"ref-one": "mapped-one"}},
    })
    pool = _pool(contract)
    with pytest.raises(ProviderContractError) as excinfo:
        pool.resolve("pa", "ref-one")
    assert excinfo.value.code == "provider_contract_key_env_missing"


def test_unknown_variant_strict_typed(tmp_path, server_a):
    # 默认策略已改为 fallback；strict 需显式声明以保留「未知 variant 即失败」语义。
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"},
                        variants={"fast": {"temperature": 0.1}},
                        extra={"unknown_variant_policy": "strict"}),
    })
    pool = _pool(contract)
    with pytest.raises(ProviderContractError) as excinfo:
        pool.resolve("pa", "ref-one", "absent")
    assert excinfo.value.code == "provider_contract_variant_missing"


def test_unknown_variant_fallback_default_uses_default_variant(tmp_path, server_a):
    # 无 unknown_variant_policy = 默认 fallback；未知 variant 不抛错，降级到 default_variant。
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"},
                        variants={"fast": {"temperature": 0.1, "max_tokens": 32}},
                        default_variant="fast"),
    })
    pool = _pool(contract)
    resolved = pool.resolve("pa", "ref-one", "max")
    assert resolved.options == {"temperature": 0.1, "max_tokens": 32}
    assert resolved.variant == "fast"            # 向后兼容 = applied
    assert resolved.variant_applied == "fast"
    assert resolved.variant_requested == "max"
    assert resolved.variant_fallback == {"requested": "max", "applied": "fast",
                                         "policy": "fallback"}


def test_unknown_variant_fallback_logs_warning(tmp_path, server_a, caplog):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"},
                        variants={"fast": {"temperature": 0.1}},
                        default_variant="fast"),
    })
    pool = _pool(contract)
    with caplog.at_level(logging.WARNING):
        pool.resolve("pa", "ref-one", "max")
    records = [r for r in caplog.records if "provider variant fallback" in r.getMessage()]
    assert records, "fallback 必须留下可观测 warning 痕迹"
    assert "test-key" not in caplog.text, "日志不得泄漏 key"


def test_unknown_variant_fallback_without_default_yields_no_options(tmp_path, server_a):
    # fallback 但无 default_variant → applied=None、options 为空，仍留痕。
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"}),
    })
    pool = _pool(contract)
    resolved = pool.resolve("pa", "ref-one", "max")
    assert resolved.options == {}
    assert resolved.variant is None
    assert resolved.variant_applied is None
    assert resolved.variant_requested == "max"
    assert resolved.variant_fallback == {"requested": "max", "applied": None,
                                         "policy": "fallback"}


def test_unknown_variant_ignore_yields_no_options(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"},
                        variants={"fast": {"temperature": 0.1}},
                        default_variant="fast",
                        extra={"unknown_variant_policy": "ignore"}),
    })
    pool = _pool(contract)
    resolved = pool.resolve("pa", "ref-one", "max")
    assert resolved.options == {}
    assert resolved.variant_applied is None
    assert resolved.variant_fallback == {"requested": "max", "applied": None,
                                         "policy": "ignore"}


def test_unknown_variant_invalid_policy_typed(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"},
                        extra={"unknown_variant_policy": "weird"}),
    })
    pool = _pool(contract)
    with pytest.raises(ProviderContractError) as excinfo:
        pool.resolve("pa", "ref-one")
    assert excinfo.value.code == "provider_contract_invalid_shape"


def test_status_reports_unknown_variant_policy(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"}),
        "pb": _provider(server_a.base_url, {"ref-two": "mapped-two"},
                        extra={"unknown_variant_policy": "strict"}),
    })
    pool = _pool(contract)
    providers = pool.status()["providers"]
    assert providers["pa"]["unknown_variant_policy"] == "fallback"
    assert providers["pb"]["unknown_variant_policy"] == "strict"


def test_default_variant_must_exist_typed(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"},
                        variants={"fast": {"temperature": 0.1}},
                        default_variant="absent"),
    })
    pool = _pool(contract)
    with pytest.raises(ProviderContractError) as excinfo:
        pool.resolve("pa", "ref-one")
    assert excinfo.value.code == "provider_contract_variant_missing"


def test_missing_credential_typed_without_request(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"}),
    })
    pool = ProviderRunnerPool(contract, env={})  # 无 KEY_ENV
    with pytest.raises(ModelBlockedError) as excinfo:
        pool.resolve("pa", "ref-one")
    assert excinfo.value.code == "model_credential_missing"
    assert server_a.requests == [], "缺钥时不得发起任何 provider 请求"


# ------------------------------------------------------------- 4. hot reload
def test_hot_reload_swaps_runner_and_keeps_inflight(tmp_path, server_a):
    path = str(tmp_path / "contract.json")
    _write_contract(path, {
        "pa": _provider(server_a.base_url, {"ref-one": "model-v1"},
                        variants={"fast": {"temperature": 0.1}},
                        default_variant="fast"),
    })
    pool = _pool(path)
    first = pool.resolve("pa", "ref-one")
    assert first.runner.model == "model-v1"
    assert pool.status()["generation"] == 1

    _write_contract(path, {
        "pa": _provider(server_a.base_url, {"ref-one": "model-v2-longer"},
                        variants={"fast": {"temperature": 0.9, "top_p": 0.5}},
                        default_variant="fast"),
    })
    # 强制 mtime 变化（即使文件系统时间粒度较粗）
    stat = os.stat(path)
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 10_000_000_000))

    second = pool.resolve("pa", "ref-one")
    assert second.runner.model == "model-v2-longer"
    assert second.runner is not first.runner
    assert second.options == {"temperature": 0.9, "top_p": 0.5}
    # 在途调用方持有的旧 runner 不被原地修改
    assert first.runner.model == "model-v1"
    assert first.options == {"temperature": 0.1}
    assert pool.status()["generation"] == 2

    # 旧 runner 仍可完成自己的调用（不受热更新影响）
    assert first.runner.chat([{"role": "user", "content": "old"}]).http_status == 200
    assert server_a.requests[0]["model"] == "model-v1"


# --------------------------------------------- 5. options protected + applied
class _StubResponse:
    status = 200

    def __init__(self, payload: dict | None = None) -> None:
        self._body = json.dumps(payload or {
            "model": DEFAULT_MODEL,
            "choices": [{"index": 0,
                         "message": {"role": "assistant", "content": "OK"},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }, ensure_ascii=False).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_StubResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


def test_chat_options_applied_but_protected_fields_win(tmp_path, monkeypatch):
    captured: dict = {}

    def _fake_urlopen(request, timeout=None):
        captured["payload"] = json.loads(request.data.decode("utf-8") or "{}")
        return _StubResponse()

    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)

    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider("http://127.0.0.1:9", {"ref-one": "mapped-one"},
                        variants={"fast": {
                            "temperature": 0.3,
                            "model": "hijack-model",
                            "messages": [],
                            "tools": [],
                            "tool_choice": "none",
                            "stream": True,
                            "stream_options": {"include_usage": False},
                        }},
                        default_variant="fast"),
    })
    pool = _pool(contract, F701_MODEL_STREAM="0")
    resolved = pool.resolve("pa", "ref-one")
    assert resolved.options["temperature"] == 0.3
    assert set(resolved.options) & PROTECTED_PAYLOAD_KEYS, "用例需覆盖受保护键"

    messages = [{"role": "user", "content": "hello"}]
    tools = [{"type": "function", "function": {"name": "f701_echo",
                                               "parameters": {"type": "object"}}}]
    resolved.runner.chat(messages, tools=tools, options=resolved.options)

    payload = captured["payload"]
    assert payload["model"] == "mapped-one", "options 不得覆盖 model"
    assert payload["messages"] == messages, "options 不得覆盖 messages"
    assert payload["tools"] == tools, "options 不得覆盖 tools"
    assert payload["tool_choice"] == "auto", "options 不得覆盖 tool_choice"
    assert payload["stream"] is False, "options 不得覆盖 stream"
    assert "stream_options" not in payload, "options 不得注入受保护键"
    assert payload["temperature"] == 0.3, "非保护字段必须透传"


def test_chat_options_none_preserves_legacy_payload(tmp_path, monkeypatch):
    captured: dict = {}

    def _fake_urlopen(request, timeout=None):
        captured["payload"] = json.loads(request.data.decode("utf-8") or "{}")
        return _StubResponse()

    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)

    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider("http://127.0.0.1:9", {"ref-one": "mapped-one"}),
    })
    pool = _pool(contract, F701_MODEL_STREAM="0")
    runner = pool.resolve("pa", "ref-one").runner
    runner.chat([{"role": "user", "content": "hello"}])

    payload = captured["payload"]
    assert set(payload) == {"model", "messages", "stream"}
    assert payload["model"] == "mapped-one"
    assert payload["stream"] is False


# ---------------------------------------------------------- 6. key never leaks
def _write_keys(path: str, mapping: dict) -> str:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(mapping, handle, ensure_ascii=False)
    return path


def _bump_mtime(path: str) -> None:
    stat = os.stat(path)
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 10_000_000_000))


# ------------------------------------------------- 7. key overlay hot reload
def test_key_file_overlay_hot_reload_red_green(tmp_path, server_a):
    """key 文件变化前 RED（缺钥）→ 写入新 key（不改契约/不重建 pool）→ 下一次 resolve GREEN。"""
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"}),
    })
    keys = str(tmp_path / "keys.json")
    pool = ProviderRunnerPool(contract, env={"EUREKA_PROVIDER_KEYS_PATH": keys})

    # RED：无 env key、无 key 文件 → 缺钥阻断（零请求）。
    with pytest.raises(ModelBlockedError) as excinfo:
        pool.resolve("pa", "ref-one")
    assert excinfo.value.code == "model_credential_missing"
    assert server_a.requests == []

    # GREEN：仅写 key 覆盖文件（契约不变、pool 不重建）→ 下一次 resolve 用新 key。
    _write_keys(keys, {KEY_ENV: SECRET})
    resolved = pool.resolve("pa", "ref-one")
    assert resolved.runner._api_key == SECRET

    # 轮换 key：再次变化 → 下一次 resolve 用新 key（签名重建 runner）。
    rotated = SECRET + "-ROTATED"
    _write_keys(keys, {KEY_ENV: rotated})
    _bump_mtime(keys)
    rotated_runner = pool.resolve("pa", "ref-one")
    assert rotated_runner.runner._api_key == rotated
    assert rotated_runner.runner is not resolved.runner
    # 初始快照 + 首次写 key + 轮换 key = 3 代（每次签名变化重建 runner）。
    assert pool.status()["generation"] == 3


def test_key_file_overrides_env_and_never_leaks(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"}),
    })
    keys = _write_keys(str(tmp_path / "keys.json"), {KEY_ENV: SECRET})
    pool = ProviderRunnerPool(contract, env={
        KEY_ENV: "env-key",
        "EUREKA_PROVIDER_KEYS_PATH": keys,
    })

    resolved = pool.resolve("pa", "ref-one")
    assert resolved.runner._api_key == SECRET, "key 文件 overlay 必须覆盖 env 原值"
    status_text = json.dumps(pool.status(), ensure_ascii=False)
    assert SECRET not in status_text


def test_key_file_bad_json_and_missing_fail_open(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"}),
    })
    keys = str(tmp_path / "keys.json")
    with open(keys, "w", encoding="utf-8") as handle:
        handle.write("{ not valid json")

    pool = ProviderRunnerPool(contract, env={
        KEY_ENV: "env-key",
        "EUREKA_PROVIDER_KEYS_PATH": keys,
    })
    # 坏 JSON → 忽略 overlay，保留 env 原值（不抛）。
    assert pool.resolve("pa", "ref-one").runner._api_key == "env-key"

    # 文件缺失 → 同样 fail-open 保留 env。
    pool2 = ProviderRunnerPool(contract, env={
        KEY_ENV: "env-key",
        "EUREKA_PROVIDER_KEYS_PATH": str(tmp_path / "absent.json"),
    })
    assert pool2.resolve("pa", "ref-one").runner._api_key == "env-key"


def test_key_only_from_env_and_never_leaks(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(server_a.base_url, {"ref-one": "mapped-one"},
                        extra={"api_key": SECRET + "-CONTRACT-DECOY"}),
    })
    pool = ProviderRunnerPool(contract, env={KEY_ENV: SECRET})
    resolved = pool.resolve("pa", "ref-one")
    assert resolved.runner._api_key == SECRET, "密钥必须只来自 env（契约 decoy 被忽略）"

    status_text = json.dumps(pool.status(), ensure_ascii=False)
    assert SECRET not in status_text
    assert "api_key" not in status_text
    assert "credential_present" in pool.status()["providers"]["pa"]

    with pytest.raises(ProviderContractError) as excinfo:
        pool.resolve("absent", "ref-one")
    leaked = f"{excinfo.value!s}|{getattr(excinfo.value, 'message', '')}"
    assert SECRET not in leaked, "异常文本不得包含密钥"


# --------------------------------- 7. 思考档位：model > provider > dialect > auto
def test_model_level_variants_win_over_provider_level(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(
            server_a.base_url,
            {"ref-one": {
                "model": "mapped-one",
                "variants": {"high": {"reasoning_effort": "model-high"}},
            }},
            variants={"high": {"reasoning_effort": "provider-high"}},
        ),
    })
    pool = _pool(contract)
    resolved = pool.resolve("pa", "ref-one", "high")
    assert resolved.options == {"reasoning_effort": "model-high"}
    assert resolved.variant_source == "model"


def test_model_variant_overlays_provider_union(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(
            server_a.base_url,
            {"ref-one": {
                "model": "mapped-one",
                "variants": {"high": {"reasoning_effort": "model-high"}},
            }},
            variants={"low": {"reasoning_effort": "provider-low"}},
        ),
    })
    pool = _pool(contract)
    assert pool.resolve("pa", "ref-one", "high").options == {
        "reasoning_effort": "model-high"}
    low = pool.resolve("pa", "ref-one", "low")
    assert low.options == {"reasoning_effort": "provider-low"}
    assert low.variant_source == "provider"


def test_dialect_fills_canonical_level_when_contract_has_none(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "deepseek": _provider(
            server_a.base_url, {"deepseek-flash": "deepseek-v4-flash"}),
    })
    pool = _pool(contract)
    resolved = pool.resolve("deepseek", "deepseek-flash", "high")
    assert resolved.options == {
        "thinking": {"type": "enabled"}, "reasoning_effort": "high"}
    assert resolved.variant_source == "dialect"
    assert resolved.capabilities["supported"] is True
    assert resolved.capabilities["levels"][0] == "auto"


def test_explicit_auto_emits_no_options_and_bypasses_default_variant(
        tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(
            server_a.base_url, {"ref-one": "mapped-one"},
            variants={"fast": {"temperature": 0.1}},
            default_variant="fast"),
    })
    pool = _pool(contract)

    auto = pool.resolve("pa", "ref-one", "auto")
    assert auto.options == {}
    assert auto.variant == "auto"
    assert auto.variant_source == "auto"

    empty = pool.resolve("pa", "ref-one", None)
    assert empty.options == {"temperature": 0.1}
    assert empty.variant == "fast"


def test_model_default_variant_wins_and_validates(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(
            server_a.base_url,
            {"ref-one": {
                "model": "mapped-one",
                "variants": {"high": {"reasoning_effort": "high"}},
                "default_variant": "high",
            }},
            variants={"fast": {"temperature": 0.1}},
            default_variant="fast",
        ),
    })
    pool = _pool(contract)
    resolved = pool.resolve("pa", "ref-one", None)
    assert resolved.options == {"reasoning_effort": "high"}
    assert resolved.variant == "high"

    bad_contract = _write_contract(str(tmp_path / "bad.json"), {
        "pa": _provider(
            server_a.base_url,
            {"ref-one": {
                "model": "mapped-one",
                "default_variant": "absent",
            }},
        ),
    })
    with pytest.raises(ProviderContractError) as excinfo:
        _pool(bad_contract).status()
    assert excinfo.value.code == "provider_contract_variant_missing"


def test_model_capabilities_override_and_status_names_only(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(
            server_a.base_url,
            {"ref-one": {
                "model": "mapped-one",
                "variants": {"high": {"reasoning_effort": "high"}},
                "capabilities": {
                    "supported": True,
                    "levels": ["auto", "high"],
                    "closable": True,
                    "approximate": {"high": "contract-approx"},
                    "source": "contract:pa",
                },
            }},
        ),
    })
    pool = _pool(contract)
    status = pool.status()["providers"]["pa"]
    assert status["model_variants"] == {"ref-one": ["high"]}
    caps = status["model_capabilities"]["ref-one"]
    assert set(caps) == {
        "supported", "levels", "closable", "approximate", "source"}
    assert caps["source"] == "contract:pa"
    assert caps["approximate"] == {"high": "contract-approx"}

    text = json.dumps(status, ensure_ascii=False)
    assert "reasoning_effort" not in text
    assert "options" not in text


def test_unknown_family_known_provider_uses_policy(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "custom": _provider(server_a.base_url, {"ref-one": "mapped-one"}),
    })
    pool = _pool(contract)
    resolved = pool.resolve("custom", "ref-one", "high")
    assert resolved.options == {}
    assert resolved.variant_source == "fallback"
    assert resolved.variant_fallback == {
        "requested": "high", "applied": None, "policy": "fallback"}
    assert resolved.capabilities["supported"] is False
    assert resolved.capabilities["levels"] == ["auto"]


def test_dialect_disabled_preserves_old_behavior(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "deepseek": _provider(
            server_a.base_url, {"deepseek-flash": "deepseek-v4-flash"},
            extra={"dialect": False}),
    })
    pool = _pool(contract)
    resolved = pool.resolve("deepseek", "deepseek-flash", "high")
    assert resolved.options == {}
    assert resolved.variant_source == "fallback"
    assert resolved.capabilities["supported"] is False
    assert pool.status()["providers"]["deepseek"]["dialect_enabled"] is False


def test_strict_model_level_unknown_raises_typed(tmp_path, server_a):
    contract = _write_contract(str(tmp_path / "contract.json"), {
        "pa": _provider(
            server_a.base_url,
            {"ref-one": {"model": "mapped-one"}},
            extra={"unknown_variant_policy": "strict"},
        ),
    })
    pool = _pool(contract)
    with pytest.raises(ProviderContractError) as excinfo:
        pool.resolve("pa", "ref-one", "high")
    assert excinfo.value.code == "provider_contract_variant_missing"
