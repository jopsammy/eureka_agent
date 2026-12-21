# -*- coding: utf-8 -*-
"""W1e：桥 ``GET /api/providers/catalog`` 代理核端点单测。

覆盖：
1. 路由登记（add-only 独立表；冻结表 `_ROUTES` 42 / `_BP2_NATIVE_ROUTES` 15 不变）；
2. handler 只代理核 ``GET /api/provider/catalog``，不自读契约 / 不复制方言；
3. 核 2xx 原样转发（含未知 provider 的 supported=false）；
4. 核不可达 -> 503，不伪造空 catalog。

运行：
    python -m pytest modules/模块0_核适配层/test_u0_provider_catalog_route.py -q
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


def _capture_handler():
    handler = object.__new__(bridge._BridgeHandler)
    captured = []
    handler._send_json = lambda status, payload, *a, **k: captured.append(
        (status, payload))
    return handler, captured


def test_route_registered():
    routes = bridge._BridgeHandler._PROVIDER_CATALOG_ROUTES
    matched = [
        (method, handler) for pattern, method, handler in routes
        if method == "GET" and pattern.match("/api/providers/catalog")
    ]
    assert matched == [("GET", "_handle_provider_catalog")]


def test_frozen_tables_unchanged():
    assert len(bridge._BridgeHandler._ROUTES) == 42
    assert len(bridge._BridgeHandler._BP2_NATIVE_ROUTES) == 15


def test_handler_delegates_to_kernel_catalog():
    handler = object.__new__(bridge._BridgeHandler)
    calls = []
    handler._proxy_kernel_json = lambda method, path, **kwargs: calls.append(
        (method, path, kwargs))

    handler._handle_provider_catalog({})

    assert calls == [("GET", "/api/provider/catalog", {})]


def test_handler_never_reads_contract_locally():
    handler = object.__new__(bridge._BridgeHandler)
    handler._proxy_kernel_json = lambda *a, **k: None
    with mock.patch.object(catalog_mod, "load_provider_contract",
                           side_effect=AssertionError("must not read")):
        handler._handle_provider_catalog({})


def test_proxy_forwards_kernel_body_unchanged():
    handler, captured = _capture_handler()
    body = {
        "providers": {
            "custom": {
                "models": ["ref-one"],
                "variants": [],
                "default_variant": None,
                "unknown_variant_policy": "fallback",
                "model_variants": {},
                "model_default_variant": {},
                "model_capabilities": {
                    "ref-one": {
                        "supported": False,
                        "levels": ["auto"],
                        "closable": False,
                        "approximate": {},
                        "source": "unknown",
                    },
                },
            },
        },
    }
    with mock.patch.object(
            bridge, "_run_async",
            side_effect=lambda coro: (coro.close(), (200, body))[1]):
        handler._proxy_kernel_json("GET", "/api/provider/catalog")

    assert captured == [(200, body)]


def test_proxy_maps_kernel_unreachable_to_503():
    handler, captured = _capture_handler()

    def _fail(coro):
        coro.close()
        raise bridge.KernelConnectionError("down")

    with mock.patch.object(bridge, "_run_async", side_effect=_fail):
        handler._proxy_kernel_json("GET", "/api/provider/catalog")

    assert len(captured) == 1
    status, payload = captured[0]
    assert status == 503
    assert payload
    assert status != 200
