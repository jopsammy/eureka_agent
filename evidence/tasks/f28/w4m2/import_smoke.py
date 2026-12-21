# -*- coding: utf-8 -*-
"""f28 W4-M2 C8 · import smoke（静态；不跑 live、不连核/桥）。

目的：C8 typecheck/smoke 的 smoke 半项——证明模块0 U0 桥导入链在当前工作区可加载，
且本批改动的关键符号存在（Q3/Q6/madoka token）。不是行为测试，不替代通道 A/B。

运行（正式经 F40 唯一入口）：
    python test_reports/f28/w4m2/import_smoke.py
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MODULES_ROOT = os.path.join(ROOT, "modules")
for _p in (ROOT, MODULES_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_capability_ledger as ledger  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_session_capability_bridge as cap_bridge  # noqa: E402

checks = []
checks.append(("u0_http_bridge imported", hasattr(bridge, "_BridgeHandler")))
checks.append(("Q3 _capability_error_payload", callable(bridge._capability_error_payload)))
checks.append(("Q6 compact_boundary_targets", callable(bridge.compact_boundary_targets)))
checks.append(("Q6 COMPACT_KEY_VERSION v2", bridge.COMPACT_KEY_VERSION == "v2"))
checks.append(("Q6 interprocess_key_lock", callable(ledger.interprocess_key_lock)))
checks.append(("Q6 migrate_legacy_compact_keys", callable(ledger.migrate_legacy_compact_keys)))
checks.append(("map_error present", callable(cap_bridge.map_error)))
checks.append(("madoka gate consumer", callable(bridge._madoka_gate.is_madoka_enabled)))

failed = [name for name, ok in checks if not ok]
for name, ok in checks:
    print(("PASS " if ok else "FAIL ") + name)
if failed:
    print("SMOKE_FAIL", failed)
    sys.exit(1)
print("SMOKE_PASS", len(checks))
