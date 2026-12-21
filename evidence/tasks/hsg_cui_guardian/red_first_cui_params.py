# -*- coding: utf-8 -*-
"""红先证（回归修复）：CUI 旧三参数（--baseline-prefix / --seed / --report）非恒真。

RED：把 build_ward_argv 包成「丢掉 seed/report」→ 期望 AssertionError；
GREEN：恢复真实实现 → 正向断言通过。
"""
from __future__ import annotations

import os
import sys
import tempfile
import traceback
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # noqa: BLE001
    pass

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_MODULES = os.path.join(_ROOT, "modules")
_MODULE_DIR = os.path.join(_MODULES, "模块0_核适配层")
for _p in (_ROOT, _MODULES, _MODULE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_cui_standalone as cui  # noqa: E402
import 模块0_核适配层.test_u0_cui_standalone as T  # noqa: E402


def main() -> int:
    real = cui.build_ward_argv

    def broken(**kwargs):
        argv = real(**kwargs)
        out = list(argv)
        for flag, wrong in (("--seed", "999"), ("--report", "WRONG")):
            if flag in out:
                out[out.index(flag) + 1] = wrong
        return out

    cui.build_ward_argv = broken
    red_ok = False
    try:
        T.test_t1_build_ward_argv_optionals()
        print("RED: no exception (tautological -> FAILED)")
    except AssertionError:
        red_ok = True
        print("RED: AssertionError (can go red) [OK]")
    finally:
        cui.build_ward_argv = real

    green_ok = False
    try:
        T.test_t1_build_ward_argv_optionals()
        green_ok = True
        print("GREEN: passed (can go green) [OK]")
    except Exception:
        traceback.print_exc()
    print("summary:", "RED+GREEN ok" if red_ok and green_ok else "FAILED")
    return 0 if red_ok and green_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
