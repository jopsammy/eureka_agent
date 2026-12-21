# -*- coding: utf-8 -*-
"""模块3 运行时路径重定向（madoka 状态 / 编译器根）定向测试。"""
from __future__ import annotations

import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_MODULES_DIR = os.path.dirname(_MODULE_ROOT)
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块3_控制面闸门 import madoka_compiler  # noqa: E402
from 模块3_控制面闸门 import madoka_state as ms  # noqa: E402


def test_madoka_audit_derives_from_state_path(monkeypatch, tmp_path):
    state = tmp_path / "state" / "madoka_state.json"
    monkeypatch.setenv("EUREKA_MADOKA_STATE_PATH", str(state))
    monkeypatch.delenv("EUREKA_MADOKA_AUDIT_PATH", raising=False)
    monkeypatch.delenv("EUREKA_USER_DATA_DIR", raising=False)
    assert ms._resolve_audit_path() == state.parent / "madoka_state_events.jsonl"


def test_madoka_state_and_audit_use_user_data(monkeypatch, tmp_path):
    monkeypatch.delenv("EUREKA_MADOKA_STATE_PATH", raising=False)
    monkeypatch.delenv("EUREKA_MADOKA_AUDIT_PATH", raising=False)
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    assert ms._resolve_state_path() == tmp_path / "madoka_state.json"
    assert ms._resolve_audit_path() == tmp_path / "madoka_state_events.jsonl"


def test_madoka_compiler_default_root_is_partable():
    expected = os.path.dirname(os.path.dirname(_MODULE_ROOT))
    assert os.path.abspath(madoka_compiler._DEFAULT_PROJECT_ROOT) == expected
