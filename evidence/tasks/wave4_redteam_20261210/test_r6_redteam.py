# -*- coding: utf-8 -*-
"""wave-4B red-team · R6 激活/版本握手（独立对抗用例，红先证/可证伪）。

被测真相源：
  modules/模块i_EurekaProkaryon/session/activation.py
    - compute_build(loaded, current, started_at)  纯函数；stale = current_max > loaded_max
    - augment_healthz(body)                       add-only setdefault，不覆盖既有键

红队要点（超出 happy-path）：
  - stale 双向判别（100<200 → True；200>100 → False；相等 → False）；
  - 空输入不崩、边界 mtime 0 / 缺失 mtime 键；
  - 变异体（stale 恒 False）证明 stale=True 断言能红；
  - augment_healthz 不覆盖既有同名键（含已有 contract_version / contracts）；
  - 非 dict 原样返回。

运行（工程根）：
  python -m pytest test_reports/wave4_redteam_20261210/test_r6_redteam.py -q
"""
from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
_MODULES = os.path.join(_REPO, "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

from 模块i_EurekaProkaryon.session import activation  # noqa: E402


def _e(mtime, path="m.py", size=1):
    return {"path": path, "mtime_ms": mtime, "size": size}


# ---------------------------------------------------------------------------
# GREEN：stale 双向 + 边界
# ---------------------------------------------------------------------------
def test_stale_true_when_disk_newer():
    """skew 攻击：current(200) > loaded(100) → stale=True（源码比进程新）。"""
    out = activation.compute_build([_e(100)], [_e(200)], 42)
    assert out["stale"] is True
    assert out["loaded_mtime_max_ms"] == 100
    assert out["current_mtime_max_ms"] == 200


def test_stale_false_when_loaded_newer():
    """反向：loaded(200) > current(100) → 不应误报 stale。"""
    out = activation.compute_build([_e(200)], [_e(100)], 42)
    assert out["stale"] is False
    assert out["loaded_mtime_max_ms"] == 200
    assert out["current_mtime_max_ms"] == 100


def test_stale_false_when_equal():
    out = activation.compute_build([_e(150)], [_e(150)], 42)
    assert out["stale"] is False


def test_stale_uses_max_across_multiple_modules():
    """多模块取 max：任一磁盘文件更新即 stale。"""
    loaded = [_e(100, "a.py"), _e(300, "b.py")]
    current = [_e(100, "a.py"), _e(301, "b.py")]
    out = activation.compute_build(loaded, current, 42)
    assert out["stale"] is True
    assert out["loaded_mtime_max_ms"] == 300
    assert out["current_mtime_max_ms"] == 301


@pytest.mark.parametrize("loaded,current", [([], []), ([_e(0)], []), ([], [_e(0)])])
def test_empty_or_zero_input_does_not_crash(loaded, current):
    """空输入 / mtime 0 不崩，且 stale 合理（空=0，不误报 True）。"""
    out = activation.compute_build(loaded, current, 42)
    assert out["stale"] is False
    assert out["started_at_ms"] == 42
    assert isinstance(out["loaded_fingerprint"], str) and out["loaded_fingerprint"]


def test_missing_mtime_key_defaults_to_zero():
    """mtime_ms 键缺失 → 视为 0，不抛 KeyError。"""
    out = activation.compute_build([{"path": "x.py"}], [_e(5)], 42)
    assert out["loaded_mtime_max_ms"] == 0
    assert out["stale"] is True


# ---------------------------------------------------------------------------
# 红先证：变异体 stale 恒 False → 证明 stale=True 断言能红
# ---------------------------------------------------------------------------
def test_red_first_stale_mutant_always_false():
    """变异体（stale 恒 False）对同一 (100,200) 返回 False，而现实现返回 True
    —— 直接证明 test_stale_true_when_disk_newer 的断言非恒真。"""
    def mutant(loaded_entries, current_entries, started_at_ms):
        loaded_max = max((int(e.get("mtime_ms") or 0) for e in loaded_entries), default=0)
        current_max = max((int(e.get("mtime_ms") or 0) for e in current_entries), default=0)
        return {"stale": False,  # 变异：永远不报 skew
                "loaded_mtime_max_ms": loaded_max,
                "current_mtime_max_ms": current_max}

    assert mutant([_e(100)], [_e(200)], 42)["stale"] is False
    assert activation.compute_build([_e(100)], [_e(200)], 42)["stale"] is True


# ---------------------------------------------------------------------------
# augment_healthz：add-only，不覆盖既有同名键
# ---------------------------------------------------------------------------
def test_augment_healthz_adds_when_absent():
    body = {"ok": True}
    out = activation.augment_healthz(body)
    assert set(activation.TERMINAL_CONTRACTS).issubset(out["contracts"].keys())
    assert out["contract_version"] == activation.KERNEL_CONTRACT_VERSION
    assert isinstance(out["build"], dict) and "stale" in out["build"]


def test_augment_healthz_does_not_overwrite_existing_keys():
    """攻击：既有同名字段不得被覆盖（setdefault 语义）。"""
    original = {
        "ok": 1,
        "contract_version": "custom@9.9.9",
        "contracts": {"terminal_event": "9.9.9"},
        "build": {"stale": "keep-me"},
    }
    out = activation.augment_healthz(original)
    assert out["contract_version"] == "custom@9.9.9", "既有 contract_version 不得被覆盖"
    assert out["contracts"] == {"terminal_event": "9.9.9"}
    assert out["build"] == {"stale": "keep-me"}
    assert out["ok"] == 1


@pytest.mark.parametrize("value", [None, [], "x", 123])
def test_augment_healthz_non_dict_passthrough(value):
    assert activation.augment_healthz(value) == value
