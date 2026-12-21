# -*- coding: utf-8 -*-
"""Phase B（核）· 上下文用量展示：provider 契约 models 值 string|object 读兼容单测。

覆盖（红先证两跑制）：
1. `model_runner.ModelRunner.from_provider_contract` 接受对象形状并取正确模型名；
2. 仍接受旧字符串形状（向后兼容）；
3. 对象缺稳定模型名 → `provider_contract_model_missing`（fail-closed）；
4. `provider_runner_pool._parse_provider_specs` 同接受 string|object。

运行：
    python -m pytest modules/模块i_EurekaProkaryon/session/test_context_usage_model_contract.py -q
"""

from __future__ import annotations

import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep"),
              os.path.join(_MODULE_DIR, "arms")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from model_runner import ModelRunner, ProviderContractError  # noqa: E402
from provider_runner_pool import _parse_provider_specs  # noqa: E402


def _write_contract(path, models):
    contract = {
        "providers": {
            "deepseek": {
                "base_url": "http://127.0.0.1:9",
                "api_key_env": "DEEPSEEK_API_KEY",
                "models": models,
            }
        }
    }
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(contract, handle, ensure_ascii=False)
    return str(path)


def test_from_contract_accepts_object_model(tmp_path):
    path = _write_contract(
        tmp_path / "contract.json",
        {"deepseek-v4-flash": {"model": "deepseek-flash",
                               "limit": {"context": 128000}}})
    runner = ModelRunner.from_provider_contract(
        path, "deepseek/deepseek-v4-flash", {"DEEPSEEK_API_KEY": "k"})
    assert runner.model == "deepseek-flash"
    assert runner.provider == "deepseek"


def test_from_contract_still_accepts_string(tmp_path):
    path = _write_contract(
        tmp_path / "contract.json",
        {"deepseek-v4-flash": "deepseek-flash"})
    runner = ModelRunner.from_provider_contract(
        path, "deepseek/deepseek-v4-flash", {"DEEPSEEK_API_KEY": "k"})
    assert runner.model == "deepseek-flash"


def test_from_contract_object_without_model_is_missing(tmp_path):
    path = _write_contract(
        tmp_path / "contract.json",
        {"deepseek-v4-flash": {"limit": {"context": 1}}})
    with pytest.raises(ProviderContractError) as excinfo:
        ModelRunner.from_provider_contract(
            path, "deepseek/deepseek-v4-flash", {"DEEPSEEK_API_KEY": "k"})
    assert excinfo.value.code == "provider_contract_model_missing"


def test_runner_pool_parses_object_model():
    specs = _parse_provider_specs({
        "providers": {"deepseek": {
            "base_url": "http://127.0.0.1:9",
            "api_key_env": "DEEPSEEK_API_KEY",
            "models": {"deepseek-v4-flash": {
                "model": "deepseek-flash",
                "limit": {"context": 128000}}},
        }}
    })
    assert specs["deepseek"].models["deepseek-v4-flash"] == "deepseek-flash"


def test_runner_pool_still_parses_string_model():
    specs = _parse_provider_specs({
        "providers": {"deepseek": {
            "base_url": "http://127.0.0.1:9",
            "api_key_env": "DEEPSEEK_API_KEY",
            "models": {"deepseek-v4-flash": "deepseek-flash"},
        }}
    })
    assert specs["deepseek"].models["deepseek-v4-flash"] == "deepseek-flash"
