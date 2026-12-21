# -*- coding: utf-8 -*-
"""f36 W6-R · R4 C-f36-8 陈旧租约回收（单杀 lease.pid → guard respawn）。"""
from __future__ import annotations

import os
import time

import w6r_common as c

OUT = os.path.join(c.OUT_DIR, "R4_stale_reclaim.json")
HARD = 95.0


def main() -> int:
    t0 = time.monotonic()
    dl = c.Deadline(HARD, "R4")
    res = c.result_base("R4", HARD)
    old_pid = None
    new_pid = None
    try:
        c.progress("R4 start")
        old = c.wait_lease(4096, 20, dl)
        guard_before = c.read_json(c.GUARD) or {}
        old_pid = old.get("pid")
        old_lease_id = old.get("leaseId")
        res["detail"]["before"] = {"lease": old, "guard": guard_before,
                                   "owners4096": c.owners(4096)}
        res["selfcheck"]["pre_owner_hit"] = c.owners(4096) == [old_pid]
        res["selfcheck"]["pre_health"] = c.health(4096)
        if not all(res["selfcheck"].values()):
            res["value"] = "UNDECIDABLE"
            res["reason"] = "precondition_selfcheck_failed"
            raise RuntimeError("precondition_selfcheck_failed")

        ev_off = c.events_offset()
        killed = c.kill_pid(old_pid)
        c.progress("R4 killed pid=%s ok=%s" % (old_pid, killed))
        c.wait(lambda: not c.alive(old_pid), 8, "old_pid_dead", deadline=dl)
        res["selfcheck"]["kill_action_observed"] = not c.alive(old_pid)
        res["detail"]["killed"] = {"pid": old_pid, "kill_ok": killed,
                                   "aliveAfter": c.alive(old_pid)}

        new = None
        try:
            new = c.wait(lambda: (lambda x: x if (
                x and x.get("state") == "ready" and x.get("actualPort") == 4096
                and x.get("pid") != old_pid and x.get("leaseId") != old_lease_id
                and c.alive(x.get("pid")) and c.owners(4096) == [x.get("pid")]
                and c.health(4096)) else None)(c.read_json(c.LEASE)),
                55, "respawn_new_lease", deadline=dl)
        except Exception as exc:  # noqa: BLE001
            res["detail"]["respawn_error"] = repr(exc)
            new = c.read_json(c.LEASE)

        events = c.events_since(ev_off)
        res["detail"]["events"] = events[-80:]
        new_pid = (new or {}).get("pid")
        new_lease_id = (new or {}).get("leaseId")
        res["selfcheck"]["lease_observed"] = bool(new_pid)
        res["selfcheck"]["lease_identity_changed"] = bool(
            new_lease_id and new_lease_id != old_lease_id)

        res["red_first"] = {
            "new_pid_equals_old": c.red_first(new_pid == old_pid),
            "new_leaseId_equals_old": c.red_first(new_lease_id == old_lease_id),
        }
        res["red_all"] = all(res["red_first"].values())

        guard_after = c.read_json(c.GUARD) or {}
        checks = {
            "new_lease_ready": (new or {}).get("state") == "ready",
            "new_leaseId_differs": bool(new_lease_id and new_lease_id != old_lease_id),
            "new_pid_differs": bool(new_pid and new_pid != old_pid),
            "new_pid_alive": bool(new_pid) and c.alive(new_pid),
            "owner_4096_new_pid": c.owners(4096) == [new_pid] if new_pid else False,
            "health_4096": c.health(4096),
            "kernel_count_1": c.kernel_count() == 1,
            "guard_pid_unchanged": guard_after.get("pid") == guard_before.get("pid"),
            "events_show_probe_miss": any(e.get("event") == "probe_miss" for e in events),
            "events_show_respawn": any(e.get("event") == "respawn" for e in events),
        }
        res["checks"] = checks
        res["detail"]["after"] = {"lease": new, "guard": guard_after,
                                  "owners4096": c.owners(4096),
                                  "kernels": c.eureka_kernels()}

        if not res["selfcheck"].get("kill_action_observed"):
            res["value"] = "UNDECIDABLE"
            res["reason"] = "kill_action_not_observed"
        elif not res["red_all"]:
            res["value"] = "FAIL"
            res["reason"] = "red_first_not_triggered"
        elif not all(checks.values()):
            res["value"] = "FAIL"
            res["reason"] = "checks_failed"
        else:
            res["value"] = "PASS"
        c.progress("R4 measured %s" % res["value"])
    except Exception as exc:  # noqa: BLE001
        if res.get("value") == "UNDECIDABLE" and not res.get("reason"):
            res["reason"] = "exception:%r" % (exc,)
        res["detail"]["exception"] = repr(exc)
        if not res.get("checks"):
            res["value"] = "UNDECIDABLE"
    finally:
        try:
            res["restore"] = c.ensure_canonical(extra_pids=[old_pid, new_pid],
                                                budget_s=45)
        except Exception as exc:  # noqa: BLE001
            res.setdefault("recovery_errors", []).append("restore:%r" % (exc,))
        c.progress("R4 cleanup done")
    return c.finalize_result(res, OUT, t0)


if __name__ == "__main__":
    raise SystemExit(main())
