# -*- coding: utf-8 -*-
"""Phase B（契约/核/桥）· 上下文用量展示：provider limit.context 契约扩展与桥端点单测。

覆盖（红先证两跑制）：
1. `_normalize_models` 旧字符串形状仍输出字符串（向后兼容、既有路径不破）；
2. 新对象形状保留 provider 模型名 + `limit.context`；无 limit 对象仅保留 model；
3. 非法 `limit.context`（"abc" / -1 / 0 / true）→ `ProviderCatalogError`（fail-closed）；
4. 桥 `GET /api/providers/limits`：路由登记（add-only 独立表）、投影形状、
   契约不可读降级为空表且不 500；
5. add-only 红线：`_ROUTES` 42 / `_BP2_NATIVE_ROUTES` 15 冻结表不改动。

运行：
    python -m pytest modules/模块0_核适配层/test_context_usage_contract.py -q
"""

import os
import sys
from unittest import mock

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULES_ROOT = os.path.dirname(_HERE)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
if _MODULES_ROOT not in sys.path:
    sys.path.insert(0, _MODULES_ROOT)

import u0_provider_catalog as catalog_mod  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


def _catalog(models):
    return {
        "providers": [{
            "name": "P",
            "base_url": "https://api.example.com/v1",
            "api_key_env": "P_KEY",
            "models": models,
        }]
    }


# --------------------------------------------------------------- 1. 归一形状
def test_old_string_shape_stays_string():
    contract = catalog_mod.normalize_catalog(_catalog({"m1": "m1-real"}))
    assert contract["providers"]["P"]["models"] == {"m1": "m1-real"}


def test_object_shape_keeps_limit_context():
    contract = catalog_mod.normalize_catalog(
        _catalog({"m1": {"model": "m1-real", "limit": {"context": 32768}}}))
    assert contract["providers"]["P"]["models"] == {
        "m1": {"model": "m1-real", "limit": {"context": 32768}}}


def test_object_without_limit_keeps_model_only():
    contract = catalog_mod.normalize_catalog(
        _catalog({"m1": {"model": "m1-real"}}))
    assert contract["providers"]["P"]["models"] == {"m1": {"model": "m1-real"}}


def test_object_alt_model_keys():
    contract = catalog_mod.normalize_catalog(
        _catalog({"m1": {"providerModel": "m1-real"}}))
    assert contract["providers"]["P"]["models"] == {"m1": {"model": "m1-real"}}


def test_list_form_object_with_limit():
    catalog = {
        "providers": [{
            "name": "P",
            "base_url": "https://api.example.com/v1",
            "api_key_env": "P_KEY",
            "models": [{"ref": "m1", "providerModel": "m1-real",
                        "limit": {"context": 8000}}],
        }]
    }
    models = catalog_mod.normalize_catalog(catalog)["providers"]["P"]["models"]
    assert models == {"m1": {"model": "m1-real",
                             "limit": {"context": 8000}}}


@pytest.mark.parametrize("bad", ["abc", -1, 0, True])
def test_invalid_limit_context_rejected(bad):
    models = {"m1": {"model": "m1-real", "limit": {"context": bad}}}
    with pytest.raises(catalog_mod.ProviderCatalogError):
        catalog_mod.normalize_catalog(_catalog(models))


# --------------------------------------------------------- 2. 桥端点静态面
def _all_route_tables():
    handler = bridge._BridgeHandler
    tables = [
        handler._ROUTES,
        handler._BP2_NATIVE_ROUTES,
        handler._F45_AGENT_ROUTES,
        handler._COUNCIL_ROUTES,
    ]
    provider_limits = getattr(handler, "_PROVIDER_LIMITS_ROUTES", None)
    if provider_limits is not None:
        tables.append(provider_limits)
    return tables


def _matching_handler(method, path):
    for routes in _all_route_tables():
        for pattern, route_method, handler_name in routes:
            if route_method == method and pattern.match(path):
                return handler_name
    return None


def test_route_registered():
    assert _matching_handler("GET", "/api/providers/limits") == \
        "_handle_provider_limits"


def test_frozen_tables_unchanged():
    assert len(bridge._BridgeHandler._ROUTES) == 42
    assert len(bridge._BridgeHandler._BP2_NATIVE_ROUTES) == 15


def test_projection_shape_known_and_unknown():
    contract = {"providers": {"p": {"models": {
        "a": {"model": "a", "limit": {"context": 32768}},
        "b": "b-real",
    }}}}
    snap = bridge._provider_limits_projection(contract, now_ms=1234)
    assert snap == {
        "models": {"a": {"context": 32768}, "b": {"context": None}},
        "as_of": 1234,
    }


def test_projection_empty_for_bad_contract():
    assert bridge._provider_limits_projection(None, now_ms=7) == {
        "models": {}, "as_of": 7}


def _capture_handler():
    handler = object.__new__(bridge._BridgeHandler)
    captured = []
    handler._send_json = lambda status, payload, *a, **k: captured.append(
        (status, payload))
    return handler, captured


def test_handler_returns_contract_limits():
    handler, captured = _capture_handler()
    contract = {"providers": {"p": {"models": {
        "a": {"model": "a", "limit": {"context": 32768}},
    }}}}
    with mock.patch.object(bridge._provider_catalog, "load_provider_contract",
                           return_value=contract):
        handler._handle_provider_limits({})
    assert len(captured) == 1
    status, payload = captured[0]
    assert status == 200
    assert payload["models"] == {"a": {"context": 32768}}
    assert isinstance(payload["as_of"], int)


def test_handler_unreadable_contract_degrades_not_500():
    handler, captured = _capture_handler()
    with mock.patch.object(bridge._provider_catalog, "load_provider_contract",
                           side_effect=RuntimeError("boom")):
        handler._handle_provider_limits({})
    status, payload = captured[0]
    assert status == 200
    assert payload["models"] == {}
    assert isinstance(payload["as_of"], int)
