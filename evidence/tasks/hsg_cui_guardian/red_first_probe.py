# -*- coding: utf-8 -*-
"""红先证（两跑制）——u0_aux_guardian 判据非恒真证明。

对同一判据做两跑：
- RED：反事实断言（故意禁用被测行为）→ 期望 AssertionError（判据能红）；
- GREEN：恢复真实行为 → 正向断言通过（判据能绿）。
两跑同时成立 ⇒ 判据非恒真。

运行：python test_reports/hsg_cui_guardian/red_first_probe.py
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

import 模块0_核适配层.u0_aux_guardian as aux  # noqa: E402
import 模块0_核适配层.test_u0_aux_guardian as T  # noqa: E402


def run_case(name, test_fn, attr, broken):
    print("\n=== %s ===" % name)
    real = getattr(aux.AuxGuardian, attr)
    setattr(aux.AuxGuardian, attr, broken)
    red_ok = False
    try:
        with tempfile.TemporaryDirectory() as td:
            test_fn(Path(td))
        print("RED: no exception (judgement tautological -> red-first FAILED)")
    except AssertionError:
        red_ok = True
        print("RED: AssertionError (judgement can go red) [OK]")
    finally:
        setattr(aux.AuxGuardian, attr, real)
    green_ok = False
    try:
        with tempfile.TemporaryDirectory() as td:
            test_fn(Path(td))
        green_ok = True
        print("GREEN: positive assertion passed (can go green) [OK]")
    except Exception:
        print("GREEN: FAILED")
        traceback.print_exc()
    return red_ok and green_ok


def _noop(self, *a, **k):
    return None


def main():
    results = [
        run_case("FC1 kernel_dead -> kill ward + exit",
                 T.test_fc1_kernel_dead_kills_ward_and_stops, "_kernel_dead", _noop),
        run_case("FC2 budget exhausted -> restart_exhausted",
                 T.test_fc2_restart_budget_exhausted_emits_event, "_exhaust", _noop),
    ]
    print("\n=== summary ===")
    for i, ok in enumerate(results, 1):
        print("case%d: %s" % (i, "RED+GREEN ok" if ok else "FAILED"))
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
