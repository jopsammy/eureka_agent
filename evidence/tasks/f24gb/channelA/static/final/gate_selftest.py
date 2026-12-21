# -*- coding: utf-8 -*-
"""Gate self-check (red-before-green for the reuse write-set exclusion predicate).
RED cases must be flagged as overlap; GREEN cases must not. Proves the predicate
is discriminating, not constant-false."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_final as bf  # noqa: E402

cases = [
    ("RED-contract-dir", ["tests/contract/blackbox/test_snapshot.py"], True),
    ("RED-u0-blackbox", ["modules/模块0_核适配层/test_u0_blackbox.py"], True),
    ("RED-r9bus", ["cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.R9BusContract.test.ts"], True),
    ("RED-f27", ["cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.f27ClusterActions.test.ts"], True),
    ("GREEN-bridge", ["modules/模块0_核适配层/test_u0_http_bridge.py"], False),
    ("GREEN-scripts", ["cherry-studio-v1.9/scripts"], False),
    ("GREEN-renderer-hook", ["cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/__tests__/Other.test.tsx"], False),
]

out = []
ok = True
for name, scope, expect_hit in cases:
    hit, pair = bf.overlaps(scope)
    good = (hit == expect_hit)
    ok = ok and good
    out.append({"case": name, "scope": scope, "expected_hit": expect_hit, "actual_hit": hit, "pair": pair, "ok": good})

res = {"selfcheck": "reuse_gate.write_set_exclusion red-before-green", "all_ok": ok, "cases": out}
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate_selftest.json")
json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
sys.exit(0 if ok else 1)
