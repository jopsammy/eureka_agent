# -*- coding: utf-8 -*-
"""模块14 CUI 数据目录重定向定向测试。"""
from __future__ import annotations

import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MODULES_DIR = os.path.dirname(_MODULE_ROOT)
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块14_崔判官系统.cui.api import _default_data_dir  # noqa: E402


def test_cui_data_dir_uses_explicit_env(monkeypatch, tmp_path):
    monkeypatch.setenv("EUREKA_CUI_DATA_DIR", str(tmp_path / "cui"))
    resolved = _default_data_dir(str(tmp_path / "workspace"))
    assert resolved.startswith(str(tmp_path / "cui" / ""))


def test_cui_data_dir_uses_user_data(monkeypatch, tmp_path):
    monkeypatch.delenv("EUREKA_CUI_DATA_DIR", raising=False)
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    resolved = _default_data_dir(str(tmp_path / "workspace"))
    assert resolved.startswith(str(tmp_path / "cui" / ""))
