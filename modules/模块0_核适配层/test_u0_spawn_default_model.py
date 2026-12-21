# -*- coding: utf-8 -*-
"""F701 补洞：prokaryon 下 `spawn_subagent` 缺省 model 注入（治理 subagent）。

约束（time_wall，代码级）：
- 单 case ≤ 30s（autouse 夹具 teardown 断言实际耗时）
- 整轮 ≤ 120s（模块级 watchdog：threading.Timer 到点 os._exit(3)，不静默）
- 资源：本进程 RSS < 1024MB、系统 avail ≥ 6144MB（autouse 夹具断言）
- 不 spawn 进程、不联网：monkeypatch 模块内 `_request_json` 捕获 payload。

先红后绿（popper-sword-coding）：
- RED 主断言 = prokaryon 缺省/非法类型 model 时应注入 `EUREKA_KERNEL_DEFAULT_MODEL`
  解析出的 `{"provider","model_id"}`；改前实现只透传 `{"agent": id}` ⇒ AssertionError。
- 反例（opencode 不注入 / 显式 model 优先 / 无默认值不伪造）改前即应通过，
  用于证明修复未放宽既有语义。
"""

from __future__ import annotations

import asyncio
import os
import sys
import threading
import time

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

# 导入期避免 opencode 启动锚做 lease/canonical 探测：临时以 prokaryon+显式 base 导入，
# 导入后恢复（被测函数 `kernel_backend()` 动态读 env，不受影响）。
_IMPORT_ENV = ("EUREKA_KERNEL_BACKEND", "EUREKA_KERNEL_BASE_URL")
_saved = {k: os.environ.get(k) for k in _IMPORT_ENV}
os.environ["EUREKA_KERNEL_BACKEND"] = "prokaryon"
os.environ["EUREKA_KERNEL_BASE_URL"] = "http://127.0.0.1:9"
try:
    import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
finally:
    for _k, _v in _saved.items():
        if _v is None:
            os.environ.pop(_k, None)
        else:
            os.environ[_k] = _v

_CASE_WALL_S = 30.0
_WHOLE_WALL_S = 120.0
_watchdog = None


def _hard_abort():
    sys.stderr.write("TIME_WALL_ABORT: pytest whole-run exceeded %ss\n" % _WHOLE_WALL_S)
    sys.stderr.flush()
    os._exit(3)


def setup_module(module):  # noqa: ARG001
    global _watchdog
    _watchdog = threading.Timer(_WHOLE_WALL_S, _hard_abort)
    _watchdog.daemon = True
    _watchdog.start()


def teardown_module(module):  # noqa: ARG001
    if _watchdog is not None:
        _watchdog.cancel()


@pytest.fixture(autouse=True)
def _case_wall_and_resource():
    import psutil

    mem = psutil.virtual_memory()
    assert mem.available / 1048576.0 >= 6144, "资源门：系统 avail < 6144MB"
    proc = psutil.Process(os.getpid())
    assert proc.memory_info().rss < 1024 * 1024 * 1024, "资源门：本进程 RSS ≥ 1GB"
    started = time.monotonic()
    yield
    elapsed = time.monotonic() - started
    assert elapsed <= _CASE_WALL_S, "单 case 超墙：%.1fs > %.1fs" % (elapsed, _CASE_WALL_S)


def _set_backend(monkeypatch, backend):
    if backend is None:
        monkeypatch.delenv("EUREKA_KERNEL_BACKEND", raising=False)
    else:
        monkeypatch.setenv("EUREKA_KERNEL_BACKEND", backend)


def _set_default_model(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("EUREKA_KERNEL_DEFAULT_MODEL", raising=False)
    else:
        monkeypatch.setenv("EUREKA_KERNEL_DEFAULT_MODEL", value)


def _run_spawn(monkeypatch, config):
    captured = []

    async def fake_request_json(method, path, **kwargs):
        captured.append({"method": method, "path": path, **kwargs})
        return {"id": "ses_test_1"}

    monkeypatch.setattr(kernel, "_request_json", fake_request_json)
    handle = asyncio.run(kernel.spawn_subagent(config))
    assert handle.session_id == "ses_test_1"
    assert len(captured) == 1, "spawn_subagent 应只发一次 POST /session"
    req = captured[0]
    assert req["method"] == "POST" and req["path"] == "/session"
    return req["json_payload"]


# ---------------------------------------------------------------- 主例（RED→GREEN）
def test_prokaryon_injects_default_model_when_missing(monkeypatch):
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, "deepseek:deepseek-flash")

    payload = _run_spawn(monkeypatch, {"id": "Geass"})

    assert payload["agent"] == "Geass"
    assert payload.get("model") == {"provider": "deepseek", "model_id": "deepseek-flash"}, (
        "prokaryon 缺省 model 时应注入 EUREKA_KERNEL_DEFAULT_MODEL 解析值；"
        "实际 payload=%r" % (payload,)
    )


def test_prokaryon_injects_default_model_for_invalid_model_type(monkeypatch):
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, "deepseek:deepseek-flash")

    payload = _run_spawn(monkeypatch, {"id": "Homura", "model": 123})

    assert payload.get("model") == {"provider": "deepseek", "model_id": "deepseek-flash"}, (
        "非法类型 model 视同缺失，应注入默认；实际 payload=%r" % (payload,)
    )


# ---------------------------------------------------------------- 反例（不改语义）
def test_prokaryon_without_default_model_does_not_fabricate(monkeypatch):
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, None)

    payload = _run_spawn(monkeypatch, {"id": "Geass"})

    assert "model" not in payload, "无默认 model 时不得伪造（保留核 400 透传）"


@pytest.mark.parametrize("bad", ["deepseek", ":deepseek-flash", "deepseek:", "   ", ":"])
def test_prokaryon_invalid_default_model_does_not_inject(monkeypatch, bad):
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, bad)

    payload = _run_spawn(monkeypatch, {"id": "Geass"})

    assert "model" not in payload, "非法默认值（%r）不得注入" % (bad,)


@pytest.mark.parametrize("backend", [None, "opencode"])
def test_opencode_never_injects_default_model(monkeypatch, backend):
    _set_backend(monkeypatch, backend)
    _set_default_model(monkeypatch, "deepseek:deepseek-flash")

    payload = _run_spawn(monkeypatch, {"id": "GN-004"})

    assert "model" not in payload, "opencode 路径不得自动加 model（旧语义逐字不变）"


def test_explicit_model_str_wins(monkeypatch):
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, "deepseek:deepseek-flash")

    payload = _run_spawn(monkeypatch, {"id": "Geass", "model": "a/b"})

    # f45 P3：prokaryon 下显式 str model 补成 `{provider, model_id}`（修 400），
    # 仍优先于默认 model（未被 deepseek:deepseek-flash 覆盖）。
    assert payload.get("model") == {"provider": "a", "model_id": "b"}, (
        "显式 str model 必须优先且不被覆盖（prokaryon 补 provider/model_id 形状）")


def test_explicit_model_dict_kept_verbatim(monkeypatch):
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, "deepseek:deepseek-flash")
    explicit = {"id": "x", "provider": "p"}

    payload = _run_spawn(monkeypatch, {"id": "Geass", "model": explicit})

    assert payload.get("model") == explicit, "显式 dict model 必须原样透传"


def test_empty_agent_id_still_value_error(monkeypatch):
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, "deepseek:deepseek-flash")

    async def fake_request_json(method, path, **kwargs):  # pragma: no cover - 不应被调用
        raise AssertionError("id 为空时不得发请求")

    monkeypatch.setattr(kernel, "_request_json", fake_request_json)
    with pytest.raises(ValueError):
        asyncio.run(kernel.spawn_subagent({"id": ""}))
