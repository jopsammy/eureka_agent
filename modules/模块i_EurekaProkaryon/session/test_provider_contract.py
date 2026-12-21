"""P4：prokaryon 显式 provider 契约（无密钥）单测。

覆盖：
1. ``from_env`` 默认行为逐字不变（base/model/stream/blocked）；
2. ``from_provider_contract`` 两形 ref（``provider/model`` 与 ``provider:model``）；
3. 模型映射 ``deepseek-v4-flash -> deepseek-flash``（请求体真实 model 名）；
4. 契约缺 provider / 缺模型 / 缺 base / 坏 JSON / 坏形状 / 坏 ref / 文件不可读 → typed error（fail-closed）；
5. key 缺失 → ``ModelBlockedError(model_credential_missing)`` 且零 provider 请求；
6. 密钥只从 env 读取（契约中的 decoy key 被忽略），日志/异常/状态文本不含 key；
7. ``shard_worker.build_runner``：有 ``EUREKA_PROVIDER_CONTRACT`` 走契约，否则回落 ``from_env``；
   启动日志仅 ``provider/model/model_ref/base_url/skipped``，绝不打 key。

红先证（改前）：``from_provider_contract`` 与 ``ProviderContractError`` 尚不存在 →
本文件相关用例以断言失败/导入守卫失败呈红；``from_env`` 对照用例仍绿（判据非恒真）。
时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import json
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
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    ModelBlockedError,
    ModelRunner,
)

try:  # RED 期（实现前）该符号不存在：保留控制用例可绿
    from model_runner import ProviderContractError  # type: ignore[attr-defined]
except ImportError:  # pragma: no cover - 仅 RED 期走到
    ProviderContractError = None  # type: ignore[assignment]

import shard_worker  # noqa: E402

SECRET = "sk-REDACTED"
REF = "deepseek/deepseek-v4-flash"
REF_COLON = "deepseek:deepseek-v4-flash"


# ------------------------------------------------------------------ helpers
def _write_contract(path: str, base_url: str, *, models: dict | None = None,
                    api_key_env: str | None = "DEEPSEEK_API_KEY",
                    provider: str = "deepseek",
                    entry_extra: dict | None = None) -> str:
    entry: dict = {"models": models if models is not None
                   else {"deepseek-v4-flash": "deepseek-flash"}}
    if base_url is not None:
        entry["base_url"] = base_url
    if api_key_env is not None:
        entry["api_key_env"] = api_key_env
    if entry_extra:
        entry.update(entry_extra)
    contract = {"providers": {provider: entry}}
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(contract, handle, ensure_ascii=False)
    return path


def _write_raw(path: str, text: str) -> str:
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def _require_contract_error():
    assert ProviderContractError is not None, \
        "model_runner.ProviderContractError 未实现（RED：显式契约通道缺失）"
    return ProviderContractError


def _from_contract(contract_path: str, model_ref: str, env: dict | None = None):
    method = getattr(ModelRunner, "from_provider_contract", None)
    assert callable(method), \
        "ModelRunner.from_provider_contract 未实现（RED：显式契约通道缺失）"
    return method(contract_path, model_ref, env)


@pytest.fixture
def fake_openai():
    server = FakeOpenAIServer(mode="ok").start()
    try:
        yield server
    finally:
        server.stop()


# ------------------------------------------------------ 1. from_env unchanged
def test_from_env_default_unchanged():
    runner = ModelRunner.from_env({"DEEPSEEK_API_KEY": "k"})
    assert runner.base_url == DEFAULT_BASE_URL
    assert runner.model == DEFAULT_MODEL
    assert runner.enabled is True
    assert runner.stream is True
    assert runner.blocked_reason is None

    blocked = ModelRunner.from_env({})
    assert blocked.blocked_reason == "model_credential_missing"


def test_from_env_honors_explicit_base_and_model():
    runner = ModelRunner.from_env({
        "DEEPSEEK_API_KEY": "k",
        "F701_MODEL_BASE": "http://127.0.0.1:7777",
        "F701_MODEL": "deepseek-flash",
        "F701_MODEL_STREAM": "0",
    })
    assert runner.base_url == "http://127.0.0.1:7777"
    assert runner.model == "deepseek-flash"
    assert runner.stream is False


# ------------------------------------------------- 2. two ref forms + mapping
@pytest.mark.parametrize("model_ref", [REF, REF_COLON])
def test_contract_accepts_both_ref_forms(tmp_path, fake_openai, model_ref):
    contract = _write_contract(str(tmp_path / "contract.json"), fake_openai.base_url)
    runner = _from_contract(contract, model_ref, {"DEEPSEEK_API_KEY": "k"})
    assert runner.base_url == fake_openai.base_url.rstrip("/")
    assert runner.model == "deepseek-flash", "映射必须 deepseek-v4-flash -> deepseek-flash"
    assert getattr(runner, "provider", None) == "deepseek"
    assert runner.blocked_reason is None


def test_contract_chat_returns_200_and_mapped_model(tmp_path, fake_openai):
    contract = _write_contract(str(tmp_path / "contract.json"), fake_openai.base_url)
    runner = _from_contract(contract, REF, {"DEEPSEEK_API_KEY": "test-key"})
    response = runner.chat([{"role": "user", "content": "Reply: A1-OK"}])

    assert response.http_status == 200
    assert response.text == "A1-OK"
    assert len(fake_openai.requests) == 1
    assert fake_openai.requests[0]["model"] == "deepseek-flash"


# ------------------------------------------------------ 3. typed fail-closed
def test_missing_provider_typed_error(tmp_path):
    error_cls = _require_contract_error()
    contract = _write_contract(str(tmp_path / "contract.json"), "http://127.0.0.1:9",
                               provider="Other-provider")
    with pytest.raises(error_cls) as excinfo:
        _from_contract(contract, REF, {"DEEPSEEK_API_KEY": "k"})
    assert excinfo.value.code == "provider_contract_provider_missing"
    assert "deepseek" in str(excinfo.value)


def test_missing_model_mapping_typed_error(tmp_path):
    error_cls = _require_contract_error()
    contract = _write_contract(str(tmp_path / "contract.json"), "http://127.0.0.1:9",
                               models={"deepseek-v4-pro": "deepseek-v4-pro"})
    with pytest.raises(error_cls) as excinfo:
        _from_contract(contract, REF, {"DEEPSEEK_API_KEY": "k"})
    assert excinfo.value.code == "provider_contract_model_missing"


def test_missing_base_url_typed_error(tmp_path):
    error_cls = _require_contract_error()
    contract = _write_contract(str(tmp_path / "contract.json"), None)
    with pytest.raises(error_cls) as excinfo:
        _from_contract(contract, REF, {"DEEPSEEK_API_KEY": "k"})
    assert excinfo.value.code == "provider_contract_base_missing"


def test_bad_json_typed_error(tmp_path):
    error_cls = _require_contract_error()
    contract = _write_raw(str(tmp_path / "contract.json"), "{not-json")
    with pytest.raises(error_cls) as excinfo:
        _from_contract(contract, REF, {"DEEPSEEK_API_KEY": "k"})
    assert excinfo.value.code == "provider_contract_invalid_json"


def test_invalid_shape_typed_error(tmp_path):
    error_cls = _require_contract_error()
    contract = _write_raw(str(tmp_path / "contract.json"), '{"providers": []}')
    with pytest.raises(error_cls) as excinfo:
        _from_contract(contract, REF, {"DEEPSEEK_API_KEY": "k"})
    assert excinfo.value.code == "provider_contract_invalid_shape"


def test_unreadable_contract_typed_error(tmp_path):
    error_cls = _require_contract_error()
    with pytest.raises(error_cls) as excinfo:
        _from_contract(str(tmp_path / "does-not-exist.json"), REF,
                       {"DEEPSEEK_API_KEY": "k"})
    assert excinfo.value.code == "provider_contract_unreadable"


def test_invalid_model_ref_typed_error(tmp_path):
    error_cls = _require_contract_error()
    contract = _write_contract(str(tmp_path / "contract.json"), "http://127.0.0.1:9")
    with pytest.raises(error_cls) as excinfo:
        _from_contract(contract, "no-separator-here", {"DEEPSEEK_API_KEY": "k"})
    assert excinfo.value.code == "provider_contract_ref_invalid"


def test_missing_api_key_env_name_typed_error(tmp_path):
    error_cls = _require_contract_error()
    contract = _write_contract(str(tmp_path / "contract.json"), "http://127.0.0.1:9",
                               api_key_env=None)
    with pytest.raises(error_cls) as excinfo:
        _from_contract(contract, REF, {"DEEPSEEK_API_KEY": "k"})
    assert excinfo.value.code == "provider_contract_key_env_missing"


# -------------------------------------------- 4. credential missing -> blocked
def test_missing_credential_blocks_without_provider_request(tmp_path, fake_openai):
    contract = _write_contract(str(tmp_path / "contract.json"), fake_openai.base_url)
    runner = _from_contract(contract, REF, {})
    assert runner.blocked_reason == "model_credential_missing"
    with pytest.raises(ModelBlockedError) as excinfo:
        runner.chat([{"role": "user", "content": "hi"}])
    assert excinfo.value.code == "model_credential_missing"
    assert fake_openai.requests == [], "无密钥时不得发起任何 provider 调用"


# ----------------------------------------------------- 5. key never leaks
def test_key_reads_only_from_env_and_never_leaks(tmp_path):
    error_cls = _require_contract_error()
    contract = _write_contract(
        str(tmp_path / "contract.json"), "http://127.0.0.1:9",
        entry_extra={"api_key": SECRET + "-CONTRACT-DECOY"},
    )
    runner = _from_contract(contract, REF, {"DEEPSEEK_API_KEY": SECRET})
    assert runner._api_key == SECRET, "密钥必须只来自 env，契约里的 api_key 必须被忽略"

    status_text = json.dumps(runner.status(), ensure_ascii=False)
    assert SECRET not in status_text
    assert "api_key" not in runner.status()

    with pytest.raises(error_cls) as excinfo:
        _from_contract(contract, "Unknown/x", {"DEEPSEEK_API_KEY": SECRET})
    leaked = f"{excinfo.value!s}|{excinfo.value!r}|{getattr(excinfo.value, 'message', '')}"
    assert SECRET not in leaked, "异常文本不得包含密钥"


# ------------------------------------------ 6. shard_worker build_runner wiring
def test_build_runner_uses_provider_contract_when_configured(tmp_path, fake_openai, capsys):
    contract = _write_contract(str(tmp_path / "contract.json"), fake_openai.base_url)
    env = {
        "EUREKA_MODEL_RUNNER": "active",
        "EUREKA_PROVIDER_CONTRACT": contract,
        "EUREKA_MODEL_REF": REF,
        "DEEPSEEK_API_KEY": SECRET,
    }
    runner = shard_worker.build_runner(env)
    assert runner is not None
    assert runner.model == "deepseek-flash"
    assert runner.base_url == fake_openai.base_url.rstrip("/")
    assert getattr(runner, "provider", None) == "deepseek"

    captured = capsys.readouterr()
    assert SECRET not in captured.out and SECRET not in captured.err, "启动日志不得含 key"
    lines = [line for line in captured.err.splitlines() if line.strip()]
    assert lines, captured.err
    payload = json.loads(lines[-1])
    assert payload["event"] == "model_runner"
    assert payload["provider"] == "deepseek"
    assert payload["model"] == "deepseek-flash"
    assert payload["model_ref"] == REF
    assert payload["base_url"] == fake_openai.base_url.rstrip("/")
    assert payload["skipped"] is False
    assert "key" not in json.dumps(payload, ensure_ascii=False).lower()


def test_build_runner_defaults_model_ref_when_absent(tmp_path, fake_openai):
    contract = _write_contract(str(tmp_path / "contract.json"), fake_openai.base_url)
    env = {
        "EUREKA_MODEL_RUNNER": "active",
        "EUREKA_PROVIDER_CONTRACT": contract,
        "DEEPSEEK_API_KEY": "test-key",
    }
    runner = shard_worker.build_runner(env)
    assert runner is not None
    assert runner.model == "deepseek-flash"
    assert runner.base_url == fake_openai.base_url.rstrip("/")


def test_build_runner_falls_back_to_from_env_without_contract(capsys):
    env = {
        "EUREKA_MODEL_RUNNER": "active",
        "DEEPSEEK_API_KEY": "k",
        "F701_MODEL_BASE": "http://127.0.0.1:7777",
        "F701_MODEL": "deepseek-flash",
        "F701_MODEL_STREAM": "0",
    }
    runner = shard_worker.build_runner(env)
    assert runner is not None
    assert runner.base_url == "http://127.0.0.1:7777"
    assert runner.model == "deepseek-flash"
    assert runner.stream is False

    payload = json.loads(capsys.readouterr().err.strip().splitlines()[-1])
    assert payload["skipped"] is True
    assert payload["provider"] is None
    assert payload["model_ref"] is None


def test_build_runner_legacy_still_returns_none():
    assert shard_worker.build_runner({"EUREKA_MODEL_RUNNER": "legacy"}) is None
