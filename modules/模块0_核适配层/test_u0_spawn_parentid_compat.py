# -*- coding: utf-8 -*-
"""F701 补洞：prokaryon 下 `spawn_subagent` 的 parentID 兼容（Cherry session id 不发）。

背景：治理 spawn（Geass/Homura/GN-004）把 governance event 的 **Cherry session id**
（`session_...`）作为 parentID 传入；prokaryon `POST /session` 只接受 kernel id（`ses_...`）
→ 400 `EUREKA_BAD_REQUEST "parentID 格式非法"`。旧 opencode 容忍。

约束（time_wall，代码级）：
- 单 case ≤ 30s（autouse 夹具 teardown 断言）
- 整轮 ≤ 120s（模块级 watchdog：threading.Timer 到点 os._exit(3)）
- 资源：本进程 RSS < 1024MB、系统 avail ≥ 6144MB（autouse 夹具断言）
- 不 spawn 进程、不联网：monkeypatch 模块内 `_request_json` 捕获 payload。

先红后绿（popper-sword-coding）：
- RED 主断言 = prokaryon 收到 `session_...` parentID 时 payload **不得**含 parentID；
  改前实现只要非空 str 就原样发送 ⇒ AssertionError。
- 其他用例为「保留语义」反例（ses_ 原样 / opencode 逐字 / 非 str/空 不发 / 与默认 model 组合）。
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
    assert len(captured) == 1
    req = captured[0]
    assert req["method"] == "POST" and req["path"] == "/session"
    return req["json_payload"]


# ------------------------------------------------------------------ 主例（RED→GREEN）
def test_prokaryon_omits_cherry_session_parent(monkeypatch):
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, None)

    payload = _run_spawn(monkeypatch, {"id": "Geass", "parentID": "session_abc123"})

    assert "parentID" not in payload, (
        "prokaryon 下 Cherry session id（session_...）不得作为 parentID 发送；实际 payload=%r"
        % (payload,))


# ---------------------------------------------------------------- 保留语义
def test_prokaryon_keeps_kernel_parent(monkeypatch):
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, None)
    valid_kernel_id = "ses_" + "a1" * 10  # prokaryon SESSION_RE: ^ses_[a-z0-9]{20,32}$

    payload = _run_spawn(monkeypatch, {"id": "Geass", "parentID": valid_kernel_id})

    assert payload.get("parentID") == valid_kernel_id, "prokaryon 合法 kernel id（ses_+20-32 小写字母数字）必须原样发送"


def test_prokaryon_omits_legacy_opencode_style_ses_parent(monkeypatch):
    """实测契约（dev-58，2026-11-17）：`ses_` 前缀不等于合法——
    prokaryon `session/ids.py::SESSION_RE = ^ses_[a-z0-9]{20,32}$` 拒绝大写旧式 id
    （如 `ses_e18fd0690ffeS4ELh6us3M0Qsk` → 400 parentID 格式非法）。故按契约形状判定。"""
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, None)

    payload = _run_spawn(monkeypatch, {"id": "Geass",
                                       "parentID": "ses_e18fd0690ffeS4ELh6us3M0Qsk"})

    assert "parentID" not in payload, (
        "prokaryon 下仅接受 ^ses_[a-z0-9]{20,32}$；旧式 opencode id 必须省略；实际 payload=%r"
        % (payload,))


@pytest.mark.parametrize("backend", [None, "opencode"])
def test_opencode_keeps_cherry_parent_verbatim(monkeypatch, backend):
    _set_backend(monkeypatch, backend)
    _set_default_model(monkeypatch, None)

    payload = _run_spawn(monkeypatch, {"id": "Homura", "parentID": "session_abc123"})

    assert payload.get("parentID") == "session_abc123", (
        "opencode 路径必须逐字保留 parentID（不裁剪）；backend=%r" % (backend,))


def test_opencode_keeps_kernel_parent_verbatim(monkeypatch):
    _set_backend(monkeypatch, "opencode")
    _set_default_model(monkeypatch, None)

    payload = _run_spawn(monkeypatch, {"id": "Homura", "parentID": "ses_abc123"})

    assert payload.get("parentID") == "ses_abc123"


@pytest.mark.parametrize("backend", ["prokaryon", "opencode", None])
@pytest.mark.parametrize("bad", [123, {"id": "x"}, ["a"], "", None])
def test_non_str_or_empty_parent_not_sent(monkeypatch, backend, bad):
    _set_backend(monkeypatch, backend)
    _set_default_model(monkeypatch, None)

    payload = _run_spawn(monkeypatch, {"id": "GN-004", "parentID": bad})

    assert "parentID" not in payload, "非 str / 空 parentID 不得发送（bad=%r）" % (bad,)


# ------------------------------------------------- 与 model 缺省注入不互斥
def test_prokaryon_combo_default_model_and_parent_omission(monkeypatch):
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, "deepseek:deepseek-flash")

    payload = _run_spawn(monkeypatch, {"id": "Geass", "parentID": "session_abc123"})

    assert payload.get("model") == {"provider": "deepseek", "model_id": "deepseek-flash"}, (
        "默认 model 注入仍须生效；实际 payload=%r" % (payload,))
    assert "parentID" not in payload, "同一 payload 中 Cherry parentID 仍须省略"


# --------------------------------------- FIX 2026-11-18：父 Cherry 锚随核 session 持久化
def test_prokaryon_cherry_parent_persisted_as_metadata(monkeypatch):
    """RED（修前）：省略 parentID 后父锚无处承载 → 核 session 无父锚、SSE 丢弃即永久丢失。
    GREEN：parentCherryId 经 metadata 持久化（不伪造 kernel parentID）。"""
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, None)

    payload = _run_spawn(monkeypatch, {"id": "Homura", "parentID": "session_abc123"})

    assert "parentID" not in payload, "Cherry id 不得作为 kernel parentID 发送"
    assert payload.get("metadata") == {"parentCherryId": "session_abc123"}, (
        "Cherry 父锚必须经 metadata.parentCherryId 持久化；实际 payload=%r" % (payload,))


def test_prokaryon_legacy_ses_parent_persisted_as_metadata(monkeypatch):
    """旧式 opencode `ses_`（大写）同样非 prokaryon 合法 id → 走 Cherry 父锚通道。"""
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, None)

    payload = _run_spawn(monkeypatch, {"id": "Geass",
                                       "parentID": "ses_e18fd0690ffeS4ELh6us3M0Qsk"})

    assert "parentID" not in payload
    assert payload.get("metadata") == {"parentCherryId": "ses_e18fd0690ffeS4ELh6us3M0Qsk"}


def test_prokaryon_kernel_parent_has_no_parent_cherry_metadata(monkeypatch):
    """合法 kernel 形 parentID 原样发送，不注入 parentCherryId（不伪造第二父锚）。"""
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, None)
    valid_kernel_id = "ses_" + "a1" * 10

    payload = _run_spawn(monkeypatch, {"id": "Geass", "parentID": valid_kernel_id})

    assert payload.get("parentID") == valid_kernel_id
    assert "metadata" not in payload, "kernel 形 parentID 不注入 parentCherryId；实际 payload=%r" % (payload,)


@pytest.mark.parametrize("backend", [None, "opencode"])
def test_opencode_cherry_parent_unchanged_no_metadata(monkeypatch, backend):
    """opencode 路径逐字不变：parentID 原样保留，不注入 metadata。"""
    _set_backend(monkeypatch, backend)
    _set_default_model(monkeypatch, None)

    payload = _run_spawn(monkeypatch, {"id": "Homura", "parentID": "session_abc123"})

    assert payload.get("parentID") == "session_abc123"
    assert "metadata" not in payload


def test_prokaryon_merges_existing_metadata(monkeypatch):
    """既有 metadata 与 parentCherryId 合并，不覆盖调用方字段。"""
    _set_backend(monkeypatch, "prokaryon")
    _set_default_model(monkeypatch, None)

    payload = _run_spawn(monkeypatch, {
        "id": "Geass",
        "parentID": "session_abc123",
        "metadata": {"trace": "t-1"},
    })

    assert payload.get("metadata") == {"trace": "t-1", "parentCherryId": "session_abc123"}, (
        "既有 metadata 必须合并保留；实际 payload=%r" % (payload,))
