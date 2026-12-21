# -*- coding: utf-8 -*-
"""f36 W6-R · R3 C-f36-7 4098 回退（4096+4097 均被非核占用）。"""
from __future__ import annotations

import os
import time

import w6r_common as c

OUT = os.path.join(c.OUT_DIR, "R3_fallback4098.json")
HARD = 95.0


def main() -> int:
    t0 = time.monotonic()
    dl = c.Deadline(HARD, "R3")
    res = c.result_base("R3", HARD)
    d1 = None
    d2 = None
    kernel_pid = None
    try:
        c.progress("R3 start")
        pre = c.wait_lease(4096, 20, dl)
        res["detail"]["pre"] = {"lease": pre, "owners4096": c.owners(4096)}
        res["selfcheck"]["pre_owner_hit"] = c.owners(4096) == [pre.get("pid")]
        if not res["selfcheck"]["pre_owner_hit"]:
            res["value"] = "UNDECIDABLE"
            res["reason"] = "precondition_selfcheck_failed"
            raise RuntimeError("precondition_selfcheck_failed")

        stopped = c.stop_all(timeout=45)
        c.wait(lambda: c.owners(4096) == [], 15, "canonical_released", deadline=dl)
        res["detail"]["stopped"] = stopped

        d1 = c.start_dummy(4096, "R3a")
        d2 = c.start_dummy(4097, "R3b")
        res["detail"]["dummies"] = {"d1": {"pid": d1["pid"], "log": d1["log"]},
                                    "d2": {"pid": d2["pid"], "log": d2["log"]},
                                    "owners4096": c.owners(4096),
                                    "owners4097": c.owners(4097)}
        res["selfcheck"]["dummy1_owner_hit"] = c.owners(4096) == [d1["pid"]]
        res["selfcheck"]["dummy2_owner_hit"] = c.owners(4097) == [d2["pid"]]

        c.start_guard(wait_ready=30, timeout=55)
        lease = c.wait_lease(4098, 65, dl)
        kernel_pid = lease.get("pid")
        guard = c.read_json(c.GUARD) or {}
        res["detail"]["fallback"] = {
            "lease": lease, "guard": guard,
            "owners4096": c.owners(4096), "owners4097": c.owners(4097),
            "owners4098": c.owners(4098), "kernels": c.eureka_kernels(),
        }
        res["selfcheck"]["kernel_owner_4098_hit"] = c.owners(4098) == [kernel_pid]

        fb = lease.get("fallback") or {}
        res["red_first"] = {
            "actual_4097": c.red_first(lease.get("actualPort") == 4097),
            "actual_4096": c.red_first(lease.get("actualPort") == 4096),
        }
        res["red_all"] = all(res["red_first"].values())

        res["checks"] = {
            "owners_4096_is_dummy1": c.owners(4096) == [d1["pid"]],
            "owners_4097_is_dummy2": c.owners(4097) == [d2["pid"]],
            "lease_actual_4098": lease.get("actualPort") == 4098,
            "fallback_used_true": fb.get("used") is True,
            "fallback_reason_ok": fb.get("reason") == "canonical_occupied_by_non_kernel",
            "owners_4098_is_lease_pid": c.owners(4098) == [kernel_pid],
            "kernel_count_1": c.kernel_count() == 1,
            "health_4098": c.health(4098),
            "lease_ready": lease.get("state") == "ready",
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
        c.progress("R3 measured %s" % res["value"])
    except Exception as exc:  # noqa: BLE001
        res["detail"]["exception"] = repr(exc)
        if not res.get("checks"):
            res["value"] = "UNDECIDABLE"
            res["reason"] = res.get("reason") or "exception:%r" % (exc,)
    finally:
        try:
            for d in (d1, d2):
                if d:
                    res["detail"].setdefault("dummy_stop", []).append(c.stop_dummy(d))
            res["restore"] = c.ensure_canonical(extra_pids=[kernel_pid], budget_s=50)
        except Exception as exc:  # noqa: BLE001
            res.setdefault("recovery_errors", []).append("restore:%r" % (exc,))
        c.progress("R3 cleanup done")
    return c.finalize_result(res, OUT, t0)


if __name__ == "__main__":
    raise SystemExit(main())
