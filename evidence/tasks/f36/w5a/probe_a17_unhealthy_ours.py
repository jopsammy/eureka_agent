# -*- coding: utf-8 -*-
"""f36 · W5a · A-17 分支探针：lease ready + kernel pid 存活 + 端口仍监听 + healthz 失败。

目的：只读观测 `startup_decision()` 在该分支的实际行为，判断是否满足 C-f36-8
「lease pid 死 / healthz 失败 → guardian 回收并重建，不产生第二核」。

本探针不改产品代码，不启真实核/端口；结果写 `probe_a17_unhealthy_ours.json`。
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for path in (_ROOT, os.path.join(_ROOT, "modules"),
             os.path.join(_ROOT, "modules", "模块0_核适配层")):
    if path not in sys.path:
        sys.path.insert(0, path)

import kernel_guardian as kg  # noqa: E402
import test_f36_w5a_gaps as gaps  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a17probe-") as tmp:
        # 本工程核 pid 5001 仍存活、仍监听 4096，但 /api/health 失败
        h = gaps.Harness(
            Path(tmp),
            scan=[{"port": 4096, "pid": 5001}],
            ownership=gaps.FakeOwnership({5001: kg.OWNER_OURS}),
            health_map={4096: False},
            alive={5001},
        )
        old = gaps.write_lease(h.paths, pid=5001, port=4096,
                               lease_id="lease-unhealthy-ours", guard_pid=111)
        decision = h.guard.startup_decision()
        applied = h.guard.apply_decision(decision)
        events = [e["event"] for e in gaps.read_events(h.paths.events)]
        lease_after = kg.read_lease(h.paths.lease)
        payload = {
            "case": "A-17-unhealthy-ours-branch",
            "observedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
            "input": {
                "kernelPid": 5001,
                "listeningPort": 4096,
                "healthz": "fail",
                "leaseId": old["leaseId"],
            },
            "decision": decision,
            "applied": applied,
            "spawnCalls": h.spawn_calls,
            "killed": h.stopped,
            "leaseAfter": {
                "present": lease_after is not None,
                "leaseId": (lease_after or {}).get("leaseId"),
                "actualPort": (lease_after or {}).get("actualPort"),
            },
            "events": events,
            "expectedByCriterion": "reclaim_and_rebuild_without_second_kernel",
            "observed": (
                "fail_loud:ours_unhealthy (no kill, no respawn, lease removed)"
                if decision.get("reason") == "ours_unhealthy" else decision.get("action")
            ),
            "verdict": ("GAP" if decision.get("reason") == "ours_unhealthy" else "OK"),
            "note": (
                "C-f36-8 要求 healthz 失败即回收并重建；实现在「本工程核仍占口但 healthz 失败」"
                "分支返回 fail_loud，不执行回收/重建。按纪律未改产品代码，登记为产品问题。"
            ),
        }
        out = os.path.join(HERE, "probe_a17_unhealthy_ours.json")
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
