# -*- coding: utf-8 -*-
"""加固项红先证（两跑制）：#1 reap / #2 suspend / #3 ward 身份 / #4 核身份。

每项：RED = 反事实（禁用被测行为）期望 AssertionError；GREEN = 恢复后正向通过。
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
import 模块0_核适配层.u0_cui_standalone as cui  # noqa: E402
import 模块0_核适配层.test_u0_aux_guardian as T_aux  # noqa: E402
import 模块0_核适配层.test_u0_cui_standalone as T_cui  # noqa: E402


def run(name, fn, target, attr, broken):
    print("\n=== %s ===" % name)
    real = getattr(target, attr)
    setattr(target, attr, broken)
    red = False
    try:
        fn()
        print("RED: no exception (tautological -> FAILED)")
    except AssertionError:
        red = True
        print("RED: AssertionError (can go red) [OK]")
    except Exception:
        print("RED: unexpected exception")
        traceback.print_exc()
    finally:
        setattr(target, attr, real)
    green = False
    try:
        fn()
        green = True
        print("GREEN: passed (can go green) [OK]")
    except Exception:
        traceback.print_exc()
    return red and green


def main():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        results = [
            run("#1 CUI reap 孙进程",
                T_cui.test_h1_reap_orphan_children_kills_live_child,
                cui, "reap_orphan_children", lambda pid: []),
            run("#2 suspend→assign→resume",
                lambda: T_aux.test_h2_suspended_spawn_assign_then_resume(tmp),
                aux.AuxGuardian, "_bind_job", lambda self, pid: False),
            run("#3 stop_flow ward 身份",
                lambda: T_aux.test_h3_stop_flow_ward_identity_mismatch_not_killed(tmp),
                aux, "looks_like_ward", lambda pid, marker: True),
            run("#4 核身份 fail-closed",
                T_aux.test_h4_kernel_identity_external_200_service_false,
                aux, "kernel_identity_ok", lambda *a, **k: True),
        ]
    print("\n=== summary ===")
    for i, ok in enumerate(results, 1):
        print("case%d: %s" % (i, "RED+GREEN ok" if ok else "FAILED"))
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
