# -*- coding: utf-8 -*-
"""f36 W6-R · R0 基线定格（只读）。"""
from __future__ import annotations

import os
import time

import w6r_common as c

OUT = os.path.join(c.OUT_DIR, "R0_baseline.json")
HARD = 45.0


def main() -> int:
    t0 = time.monotonic()
    dl = c.Deadline(HARD, "R0")
    res = c.result_base("R0", HARD)
    try:
        c.progress("R0 start")
        snap = c.snapshot()
        res["detail"]["snapshot"] = snap
        lease = snap["lease"]
        guard = snap["guard"]
        owners = snap["owners"]
        lp = lease.get("pid")
        gp = guard.get("pid") or lease.get("guardPid")
        kproc = snap["kernel"] or {}

        res["selfcheck"] = {
            "owners_4096_hit": len(owners.get("4096", [])) > 0,
            "owners_8770_hit": len(owners.get("8770", [])) > 0,
            "lease_readable": lease.get("kind") == "kernel_lease",
            "guard_readable": bool(gp),
        }

        res["red_first"] = {
            "lease_actual_is_4097": c.red_first(lease.get("actualPort") == 4097),
            "owners_4096_empty": c.red_first(owners.get("4096", []) == []),
            "bridge_owner_changed": c.red_first(owners.get("8770", []) != [24132]),
        }
        res["red_all"] = all(res["red_first"].values())

        bridge = snap.get("bridge") or {}
        bdata = bridge.get("data") or {}
        res["checks"] = {
            "lease_kind": lease.get("kind") == "kernel_lease",
            "lease_state_ready": lease.get("state") == "ready",
            "lease_actual_4096": lease.get("actualPort") == 4096,
            "lease_canonical_4096": lease.get("canonicalPort") == 4096,
            "lease_fallback_unused": (lease.get("fallback") or {}).get("used") is False,
            "lease_pid_alive": bool(lp) and c.alive(lp),
            "owners_4096_is_lease_pid": owners.get("4096", []) == [lp] if lp else False,
            "kernel_parent_is_guard": kproc.get("ppid") == gp if (kproc and gp) else False,
            "kernel_exe_is_project": c.is_eureka_kernel(lp) if lp else False,
            "owner_4097_empty": owners.get("4097", []) == [],
            "owner_4098_empty": owners.get("4098", []) == [],
            "eureka_kernel_count_1": c.kernel_count() == 1,
            "health_4096": c.health(4096),
            "bridge_healthz_200": bridge.get("code") == 200,
            "bridge_kernelChannel_up": bdata.get("kernelChannel") == "up",
            "bridge_kernelBaseUrl_4096": bdata.get("kernelBaseUrl") == "http://127.0.0.1:4096",
            "owners_23333_hit": len(owners.get("23333", [])) > 0,
            "avail_ge_6144": (snap.get("avail_mb") or 0) >= 6144,
        }

        if not all(res["selfcheck"].values()):
            res["value"] = "UNDECIDABLE"
            res["reason"] = "selfcheck_failed"
        elif not res["red_all"]:
            res["value"] = "FAIL"
            res["reason"] = "red_first_not_triggered"
        elif not all(res["checks"].values()):
            res["value"] = "FAIL"
            res["reason"] = "checks_failed"
        else:
            res["value"] = "PASS"
        c.progress("R0 done %s" % res["value"])
        return c.finalize_result(res, OUT, t0)
    except Exception as exc:  # noqa: BLE001
        res["value"] = "UNDECIDABLE"
        res["reason"] = "exception:%r" % (exc,)
        return c.finalize_result(res, OUT, t0)


if __name__ == "__main__":
    raise SystemExit(main())
