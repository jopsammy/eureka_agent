# -*- coding: utf-8 -*-
"""f36 W6-R · R1 C-f36-6 canonical 优先（只读）。"""
from __future__ import annotations

import os
import time

import w6r_common as c

OUT = os.path.join(c.OUT_DIR, "R1_canonical.json")
HARD = 45.0


def main() -> int:
    t0 = time.monotonic()
    dl = c.Deadline(HARD, "R1")
    res = c.result_base("R1", HARD)
    try:
        c.progress("R1 start")
        snap = c.snapshot()
        res["detail"]["snapshot"] = snap
        lease = snap["lease"]
        guard = snap["guard"]
        owners = snap["owners"]
        lp = lease.get("pid")
        gp = guard.get("pid") or lease.get("guardPid")
        kproc = snap["kernel"] or {}
        fallback = lease.get("fallback") or {}

        res["selfcheck"] = {
            "owners_4096_hit": len(owners.get("4096", [])) > 0,
            "lease_readable": lease.get("kind") == "kernel_lease",
            "kernel_proc_readable": bool(kproc),
        }

        # 4097..4115 本工程核计数
        foreign = []
        listeners = c.netstat_listeners()
        for port in range(4097, 4116):
            for pid in listeners.get(port, []):
                if c.is_eureka_kernel(pid):
                    foreign.append({"port": port, "pid": pid})
        res["detail"]["foreign_kernels_4097_4115"] = foreign

        res["red_first"] = {
            "fallback_used_true": c.red_first(fallback.get("used") is True),
            "lease_actual_4097": c.red_first(lease.get("actualPort") == 4097),
        }
        res["red_all"] = all(res["red_first"].values())

        res["checks"] = {
            "lease_actual_4096": lease.get("actualPort") == 4096,
            "lease_canonical_4096": lease.get("canonicalPort") == 4096,
            "fallback_used_false": fallback.get("used") is False,
            "fallback_reason_null": fallback.get("reason") is None,
            "owners_4096_is_lease_pid": owners.get("4096", []) == [lp] if lp else False,
            "kernel_ppid_is_guard": kproc.get("ppid") == gp if (kproc and gp) else False,
            "no_second_kernel_4097_4115": len(foreign) == 0,
            "health_4096": c.health(4096),
            "eureka_kernel_count_1": c.kernel_count() == 1,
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
        c.progress("R1 done %s" % res["value"])
        return c.finalize_result(res, OUT, t0)
    except Exception as exc:  # noqa: BLE001
        res["value"] = "UNDECIDABLE"
        res["reason"] = "exception:%r" % (exc,)
        return c.finalize_result(res, OUT, t0)


if __name__ == "__main__":
    raise SystemExit(main())
