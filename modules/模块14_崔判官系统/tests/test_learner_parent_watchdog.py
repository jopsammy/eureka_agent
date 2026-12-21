# -*- coding: utf-8 -*-
"""S1b：B4 learner 侧「父死即自退」看门狗单测（确定性，不真杀进程）。

覆盖：
- 父死 → 触发 exit；
- 父活 → 不 exit；
- parent_pid 非法（0 / 自身）→ 不启用（fail-open）；
- module0 import 失败 → 内联回退仍生效。
"""
from __future__ import annotations

import builtins
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_ROOT = os.path.dirname(_MODULES_DIR)
for _p in (_MODULE_DIR, _MODULES_DIR, _ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cui.f1.concurrency.b4.learner_process import (  # noqa: E402
    start_learner_parent_watchdog,
)


def _wait_for(pred, timeout_s=2.0):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if pred():
            return True
        time.sleep(0.02)
    return bool(pred())


def test_parent_dead_triggers_exit():
    calls = []
    thread = start_learner_parent_watchdog(
        12345, use_module0=False, interval_s=0.05,
        alive_fn=lambda _pid: False,
        exit_fn=lambda code: calls.append(code),
        kill_children_fn=lambda: [])
    assert thread is not None
    assert _wait_for(lambda: bool(calls)) is True
    assert calls == [0]


def test_parent_alive_does_not_exit():
    calls = []
    start_learner_parent_watchdog(
        12345, use_module0=False, interval_s=0.05,
        alive_fn=lambda _pid: True,
        exit_fn=lambda code: calls.append(code),
        kill_children_fn=lambda: [])
    time.sleep(0.3)
    assert calls == []


def test_fail_open_on_invalid_parent_pid():
    assert start_learner_parent_watchdog(0, use_module0=False) is None
    assert start_learner_parent_watchdog(os.getpid(), use_module0=False) is None
    assert start_learner_parent_watchdog(-1, use_module0=False) is None


def test_module0_import_failure_falls_back_to_inline(monkeypatch):
    calls = []
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name.startswith("模块0_核适配层"):
            raise ImportError("simulated module0 missing")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    thread = start_learner_parent_watchdog(
        12345, use_module0=True, interval_s=0.05,
        alive_fn=lambda _pid: False,
        exit_fn=lambda code: calls.append(code),
        kill_children_fn=lambda: [])
    assert thread is not None
    assert _wait_for(lambda: bool(calls)) is True
    assert calls == [0]
