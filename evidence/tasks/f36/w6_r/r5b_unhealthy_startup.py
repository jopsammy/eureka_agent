# -*- coding: utf-8 -*-
"""f36 W6-R · R5b C-f36-8 ours_unhealthy 启动决策路径（suspend + 单杀 guard → 重启 guard 触发阈值 3）。

背景：R5a（保持 guard 存活、suspend 核）走的是 running 路径 `probe_miss×3 → respawn`，
不经过 `startup_decision` 的 `ours_unhealthy_confirm` 分支。R5b 用「单杀 guard（核保持
suspended 存活）→ 重启 guard」把同一故障暴露给 startup_decision，以验证阈值 3 分支。
"""
from __future__ import annotations

import os
import time

import w6r_common as c

OUT = os.path.join(c.OUT_DIR, "R5b_ours_unhealthy_startup.json")
HARD = 105.0


def _resume(pid):
    if not pid or c.psutil is None:
        return False
    try:
        c.psutil.Process(int(pid)).resume()
        return True
    except Exception:  # noqa: BLE001
        return False


def main() -> int:
    t0 = time.monotonic()
    dl = c.Deadline(HARD, "R5b")
    res = c.result_base("R5b", HARD)
    old_pid = None
    new_pid = None
    old_guard_pid = None
    suspended = False
    try:
        c.progress("R5b start")
        old = c.wait_lease(4096, 20, dl)
        guard_before = c.read_json(c.GUARD) or {}
        old_pid = old.get("pid")
        old_guard_pid = guard_before.get("pid")
        old_lease_id = old.get("leaseId")
        res["detail"]["before"] = {"lease": old, "guard": guard_before,
                                   "owners4096": c.owners(4096)}
        res["selfcheck"]["pre_owner_hit"] = c.owners(4096) == [old_pid]
        res["selfcheck"]["pre_health"] = c.health(4096)
        if not all(res["selfcheck"].values()):
            res["value"] = "UNDECIDABLE"
            res["reason"] = "precondition_selfcheck_failed"
            raise RuntimeError("precondition_selfcheck_failed")

        try:
            c.psutil.Process(int(old_pid)).suspend()
            suspended = True
        except Exception as exc:  # noqa: BLE001
            res["detail"]["suspend_error"] = repr(exc)
            res["value"] = "UNDECIDABLE"
            res["reason"] = "suspend_unavailable"
            raise RuntimeError("suspend_unavailable")
        try:
            c.wait(lambda: not c.health(4096), 10, "health_down_after_suspend", deadline=dl)
            res["selfcheck"]["suspend_effective"] = True
        except Exception as exc:  # noqa: BLE001
            res["selfcheck"]["suspend_effective"] = False
            res["detail"]["suspend_effect_error"] = repr(exc)
            _resume(old_pid)
            suspended = False
            res["value"] = "UNDECIDABLE"
            res["reason"] = "suspend_did_not_make_kernel_unhealthy"
            raise RuntimeError("suspend_ineffective")

        ev_off = c.events_offset()
        killed = c.kill_pid(old_guard_pid)
        c.wait(lambda: not c.alive(old_guard_pid), 10, "old_guard_dead", deadline=dl)
        res["selfcheck"]["guard_kill_observed"] = not c.alive(old_guard_pid)
        res["selfcheck"]["kernel_alive_after_guard_kill"] = c.alive(old_pid)
        res["detail"]["guard_killed"] = {
            "guardPid": old_guard_pid, "kill_ok": killed,
            "guardAlive": c.alive(old_guard_pid), "kernelAlive": c.alive(old_pid),
        }
        if not c.alive(old_pid):
            res["value"] = "FAIL"
            res["reason"] = "kernel_died_with_guard (ours_unhealthy path impossible)"
            raise RuntimeError("kernel_died_with_guard")

        c.start_guard(wait_ready=30, timeout=55)
        new_guard = c.read_json(c.GUARD) or {}
        res["detail"]["new_guard"] = new_guard

        confirms = []
        reclaims = []
        new = None
        end = time.monotonic() + 70.0
        while time.monotonic() < end:
            dl.check("r5b_poll")
            events = c.events_since(ev_off)
            confirms = [e for e in events
                        if e.get("event") == "ours_unhealthy_confirm"
                        and e.get("pid") == old_pid]
            reclaims = [e for e in events
                        if e.get("event") in ("reclaim_unhealthy", "reclaim_done")
                        and e.get("pid") == old_pid]
            lease = c.read_json(c.LEASE) or {}
            if (lease.get("state") == "ready"
                    and lease.get("actualPort") == 4096
                    and lease.get("pid") and lease.get("pid") != old_pid
                    and lease.get("leaseId") != old_lease_id
                    and c.alive(lease.get("pid"))
                    and c.owners(4096) == [lease.get("pid")]
                    and c.health(4096)):
                new = lease
                break
            c.progress("R5b waiting confirms=%d reclaims=%d" % (len(confirms), len(reclaims)))
            time.sleep(1.0)

        events = c.events_since(ev_off)
        res["detail"]["events"] = events[-160:]
        new_pid = (new or {}).get("pid")
        res["detail"]["confirms"] = confirms[-10:]
        res["detail"]["reclaims"] = reclaims[-10:]
        res["selfcheck"]["three_confirms_observed"] = len(confirms) >= 3
        res["selfcheck"]["reclaim_event_observed"] = bool(reclaims)
        res["selfcheck"]["new_lease_observed"] = bool(new_pid)

        first_count = None
        if confirms:
            try:
                first_count = int(confirms[0].get("confirmCount"))
            except Exception:  # noqa: BLE001
                first_count = None
        res["red_first"] = {
            "first_confirm_reached_threshold": c.red_first(
                first_count is not None and first_count >= 3),
            "new_pid_equals_old": c.red_first(new_pid == old_pid),
        }
        res["red_all"] = all(res["red_first"].values())

        guard_after = c.read_json(c.GUARD) or {}
        checks = {
            "confirm_counts_1_2_3": (
                len(confirms) >= 3
                and [int(x.get("confirmCount", -1)) for x in confirms[:3]] == [1, 2, 3]
            ),
            "reclaim_at_threshold_3": any(
                int(x.get("confirmCount", -1)) == 3 for x in reclaims
            ),
            "new_lease_ready": (new or {}).get("state") == "ready",
            "new_leaseId_differs": bool((new or {}).get("leaseId")
                                        and (new or {}).get("leaseId") != old_lease_id),
            "new_pid_differs": bool(new_pid and new_pid != old_pid),
            "new_pid_alive": bool(new_pid) and c.alive(new_pid),
            "owner_4096_new_pid": c.owners(4096) == [new_pid] if new_pid else False,
            "health_4096": c.health(4096),
            "kernel_count_1": c.kernel_count() == 1,
            "old_pid_dead": not c.alive(old_pid),
            "new_guard_alive": bool(guard_after.get("pid")) and c.alive(guard_after.get("pid")),
        }
        res["checks"] = checks
        res["detail"]["after"] = {"lease": new, "guard": guard_after,
                                  "owners4096": c.owners(4096),
                                  "kernels": c.eureka_kernels()}

        if not res["selfcheck"].get("guard_kill_observed") or not res["selfcheck"].get("kernel_alive_after_guard_kill"):
            res["value"] = "UNDECIDABLE"
            res["reason"] = "guard_kill_or_kernel_survival_not_observed"
        elif not res["selfcheck"].get("three_confirms_observed"):
            res["value"] = "UNDECIDABLE"
            res["reason"] = "three_confirm_events_not_observed"
        elif not res["selfcheck"].get("reclaim_event_observed"):
            res["value"] = "FAIL"
            res["reason"] = "threshold3_reached_but_no_reclaim"
        elif not res["red_all"]:
            res["value"] = "FAIL"
            res["reason"] = "red_first_not_triggered"
        elif not all(checks.values()):
            res["value"] = "FAIL"
            res["reason"] = "checks_failed"
        else:
            res["value"] = "PASS"
        c.progress("R5b measured %s" % res["value"])
    except Exception as exc:  # noqa: BLE001
        res["detail"]["exception"] = repr(exc)
        if not res.get("checks"):
            if res.get("value") == "FAIL":
                pass
            else:
                res["value"] = "UNDECIDABLE"
                res["reason"] = res.get("reason") or "exception:%r" % (exc,)
    finally:
        if suspended and old_pid and c.alive(old_pid):
            _resume(old_pid)
        try:
            res["restore"] = c.ensure_canonical(extra_pids=[old_pid, new_pid], budget_s=45)
        except Exception as exc:  # noqa: BLE001
            res.setdefault("recovery_errors", []).append("restore:%r" % (exc,))
        c.progress("R5b cleanup done")
    return c.finalize_result(res, OUT, t0)


if __name__ == "__main__":
    raise SystemExit(main())
