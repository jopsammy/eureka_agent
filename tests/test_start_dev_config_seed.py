# -*- coding: utf-8 -*-
"""start_dev.py 实例配置 seed 多 provider 构造单测（通道 A · 红先证）。

约束：完全离网、无 spawn、不触碰真实全局 config——全部经 `tmp_path` 构造 config 文件并
显式传 `path` 给 `build_config_seed_payload`。

红先证：改前 `build_config_seed_payload` 硬编码只重建 `Cherry-deepseek`，以下多 provider
用例在改前应失败（RED），改后应通过（GREEN）。

运行：
    python -m pytest tests/test_start_dev_config_seed.py -q -p no:cacheprovider
"""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES_DIR = os.path.join(ROOT, "modules")
ADAPTER_DIR = os.path.join(MODULES_DIR, "模块0_核适配层")
for _p in (ROOT, MODULES_DIR, ADAPTER_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import start_dev  # noqa: E402

SECRET_ALPHA = "sk-alpha-SECRET-0001"
SECRET_BETA = "sk-beta-SECRET-0002"


def _provider(npm, base_url, api_key, models):
    return {
        "npm": npm,
        "name": "x",
        "options": {"baseURL": base_url, "apiKey": api_key},
        "models": {mid: {"name": name} for mid, name in models.items()},
    }


def _write_config(tmp_path, provider, model=None):
    obj = {"provider": provider}
    if model is not None:
        obj["model"] = model
    path = tmp_path / "opencode.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f)
    return str(path)


def _multi_config(tmp_path):
    providers = {
        "Cherry-alpha": _provider(
            "@ai-sdk/openai-compatible", "https://alpha.example/v1", SECRET_ALPHA,
            {"alpha-large": "Alpha Large", "alpha-small": "Alpha Small"}),
        "Cherry-beta": _provider(
            "@ai-sdk/anthropic", "https://beta.example/v1/", SECRET_BETA,
            {"beta-large": "Beta Large"}),
        # 原生 `deepseek` 也应进 seed（原生优先；不再要求 Cherry-* 前缀）
        "deepseek": _provider(
            "@ai-sdk/openai-compatible", "https://deepseek.example/v1", "sk-ignored",
            {"deepseek-chat": "DeepSeek Chat"}),
    }
    return _write_config(tmp_path, providers, model="Cherry-beta/beta-large")


def test_seed_includes_all_providers_native_first(tmp_path):
    path = _multi_config(tmp_path)
    payload, meta = start_dev.build_config_seed_payload(path)

    providers = payload["llm"]["providers"]
    ids = sorted(p["id"] for p in providers)
    assert ids == ["alpha", "beta", "deepseek"], f"应重建全部 provider（原生优先），实际 {ids}"
    assert not any(i.startswith("Cherry-") for i in ids), "不得生成 Cherry- 命名"

    by_id = {p["id"]: p for p in providers}
    assert by_id["alpha"]["enabled"] is True
    assert by_id["beta"]["enabled"] is True
    assert by_id["alpha"]["apiKey"] == SECRET_ALPHA
    assert by_id["beta"]["apiKey"] == SECRET_BETA
    assert by_id["alpha"]["apiHost"] == "https://alpha.example/v1"
    assert by_id["beta"]["apiHost"] == "https://beta.example/v1"  # 尾部斜杠裁剪
    assert [m["id"] for m in by_id["alpha"]["models"]] == ["alpha-large", "alpha-small"]
    assert [m["id"] for m in by_id["beta"]["models"]] == ["beta-large"]
    assert by_id["alpha"]["type"] == "openai"
    assert by_id["beta"]["type"] == "anthropic"
    assert meta["providers_total"] == 3
    assert meta["models_total"] == 4


def test_seed_prefers_native_key_over_legacy_duplicate(tmp_path):
    providers = {
        "Cherry-deepseek": _provider(
            "@ai-sdk/openai-compatible", "https://legacy.example/v1", SECRET_ALPHA,
            {"deepseek-flash": "Legacy"}),
        "deepseek": _provider(
            "@ai-sdk/openai-compatible", "https://native.example/v1", SECRET_BETA,
            {"deepseek-flash": "Native"}),
    }
    path = _write_config(tmp_path, providers, model="Cherry-deepseek/deepseek-flash")
    payload, _meta = start_dev.build_config_seed_payload(path)

    entries = payload["llm"]["providers"]
    assert [p["id"] for p in entries] == ["deepseek"]
    assert entries[0]["apiHost"] == "https://native.example/v1", "原生 key 必须优先于 legacy"


def test_seed_default_model_resolves_from_top_level_ref(tmp_path):
    path = _multi_config(tmp_path)
    payload, _meta = start_dev.build_config_seed_payload(path)

    dm = payload["llm"]["defaultModel"]
    assert dm["provider"] == "beta"
    assert dm["id"] == "beta-large"
    # 四模型位同源
    for key in ("quickModel", "translateModel", "topicNamingModel"):
        assert payload["llm"][key]["provider"] == "beta"
        assert payload["llm"][key]["id"] == "beta-large"


def test_seed_default_model_falls_back_to_first_when_unresolved(tmp_path):
    providers = {
        "Cherry-alpha": _provider(
            "@ai-sdk/openai-compatible", "https://alpha.example/v1", SECRET_ALPHA,
            {"alpha-large": "Alpha Large"}),
        "Cherry-beta": _provider(
            "@ai-sdk/openai-compatible", "https://beta.example/v1", SECRET_BETA,
            {"beta-large": "Beta Large"}),
    }
    path = _write_config(tmp_path, providers, model="Cherry-missing/nope")
    payload, _meta = start_dev.build_config_seed_payload(path)

    dm = payload["llm"]["defaultModel"]
    # 排序后首个 Cherry-* = alpha；回落其首个 model
    assert dm["provider"] == "alpha"
    assert dm["id"] == "alpha-large"


def test_seed_no_usable_provider_raises(tmp_path):
    providers = {
        "Cherry-alpha": _provider(
            "@ai-sdk/openai-compatible", "https://alpha.example/v1", "", {"a": "A"}),
    }
    path = _write_config(tmp_path, providers)
    with pytest.raises(start_dev.ProviderConfigError):
        start_dev.build_config_seed_payload(path)


def test_seed_missing_provider_section_raises(tmp_path):
    path = tmp_path / "opencode.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"model": "x/y"}, f)
    with pytest.raises(start_dev.ProviderConfigError):
        start_dev.build_config_seed_payload(str(path))


def test_seed_skips_provider_without_key_but_keeps_usable(tmp_path):
    providers = {
        "Cherry-alpha": _provider(
            "@ai-sdk/openai-compatible", "https://alpha.example/v1", SECRET_ALPHA,
            {"alpha-large": "Alpha Large"}),
        "Cherry-beta": _provider(
            "@ai-sdk/openai-compatible", "https://beta.example/v1", "", {"beta-large": "B"}),
    }
    path = _write_config(tmp_path, providers)
    payload, meta = start_dev.build_config_seed_payload(path)

    ids = [p["id"] for p in payload["llm"]["providers"]]
    assert ids == ["alpha"]
    assert meta["skipped_providers"] == ["Cherry-beta"]


def test_seed_meta_never_leaks_key(tmp_path):
    path = _multi_config(tmp_path)
    _payload, meta = start_dev.build_config_seed_payload(path)
    blob = json.dumps(meta)
    assert SECRET_ALPHA not in blob
    assert SECRET_BETA not in blob
