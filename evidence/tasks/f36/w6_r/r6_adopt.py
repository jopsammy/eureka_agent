# -*- coding: utf-8 -*-
"""f36 W6-R · R6 C-f36-8/C-f36-10 回退 4097 + guard 重启收养（B-12）＋ R2 同态消费方复核。"""
from __future__ import annotations

import os
import time

import w6r_common as c

OUT_R6 = os.path.join(c.OUT_DIR, "R6_adopt_fallback.json")
OUT_R2 = os.path.join(c.OUT_DIR, "R2_fallback_consumer.json")
HARD = 100.0


def _consumer_resolve() -> dict:
    try:
        import importlib
        sd = importlib.import_module("start_dev")
        port, source = sd.resolve_live_shared_kernel_port()
        return {"port": port, "source": source}
    except Exception as exc:  # noqa: BLE001
        return {"error": repr(exc)}


def main() -> int:
    t0 = time.monotonic()
    dl = c.Deadline(HARD, "R6")
    res = c.result_base("R6", HARD)
    r2 = c.result_base("R2", HARD)
    dummy = None
    kernel_pid = None
    guard2_pid = None
    guard3_pid = None
    adopted_lease = None
    try:
        c.progress("R6 start")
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
        res["selfcheck"]["stop_observed"] = c.owners(4096) == []

        dummy = c.start_dummy(4096, "R6")
        res["detail"]["dummy"] = {"pid": dummy["pid"], "owners4096": c.owners(4096),
                                  "log": dummy["log"]}
        res["selfcheck"]["dummy_owner_hit"] = c.owners(4096) == [dummy["pid"]]

        c.start_guard(wait_ready=30, timeout=55)
        fallback = c.wait_lease(4097, 65, dl)
        guard2 = c.read_json(c.GUARD) or {}
        guard2_pid = guard2.get("pid")
        kernel_pid = fallback.get("pid")
        res["detail"]["fallback"] = {
            "lease": fallback, "guard": guard2,
            "owners4096": c.owners(4096), "owners4097": c.owners(4097),
            "owners4098": c.owners(4098), "kernels": c.eureka_kernels(),
        }
        res["selfcheck"]["fallback_kernel_owner_hit"] = c.owners(4097) == [kernel_pid]
        res["selfcheck"]["guard_alive_after_start"] = bool(guard2_pid) and c.alive(guard2_pid)

        # ---- R2：同一回退态（dummy 4096 / 核 4097）消费方复核 ----
        r2["detail"]["state"] = res["detail"]["fallback"]
        r2_consumer = _consumer_resolve()
        r2["detail"]["consumer_resolve"] = r2_consumer
        r2["selfcheck"] = {
            "dummy_owner_hit": c.owners(4096) == [dummy["pid"]],
            "kernel_owner_hit": c.owners(4097) == [kernel_pid],
            "consumer_resolver_readable": "error" not in r2_consumer,
        }
        r2["red_first"] = {
            "lease_actual_4096": c.red_first(fallback.get("actualPort") == 4096),
            "consumer_port_4096": c.red_first(r2_consumer.get("port") == 4096),
        }
        r2["red_all"] = all(r2["red_first"].values())
        fb = fallback.get("fallback") or {}
        r2["checks"] = {
            "owners_4096_is_dummy": c.owners(4096) == [dummy["pid"]],
            "owners_4097_is_kernel": c.owners(4097) == [kernel_pid],
            "lease_actual_4097": fallback.get("actualPort") == 4097,
            "fallback_used_true": fb.get("used") is True,
            "fallback_reason_ok": fb.get("reason") == "canonical_occupied_by_non_kernel",
            "consumer_port_4097": r2_consumer.get("port") == 4097,
            "consumer_source_lease": r2_consumer.get("source") == "lease",
            "kernel_count_1": c.kernel_count() == 1,
            "health_4097": c.health(4097),
            "owners_4098_empty": c.owners(4098) == [],
        }
        if not all(r2["selfcheck"].values()):
            r2["value"] = "UNDECIDABLE"
            r2["reason"] = "r2_selfcheck_failed"
        elif not r2["red_all"]:
            r2["value"] = "FAIL"
            r2["reason"] = "red_first_not_triggered"
        elif not all(r2["checks"].values()):
            r2["value"] = "FAIL"
            r2["reason"] = "checks_failed"
        else:
            r2["value"] = "PASS"
        c.finalize_result(r2, OUT_R2, t0)

        # ---- R6 收养：单杀 guard（核保持存活）+ 删 lease + 重启 guard ----
        ev_off = c.events_offset()
        killed = c.kill_pid(guard2_pid)
        c.wait(lambda: not c.alive(guard2_pid), 10, "guard2_dead", deadline=dl)
        res["selfcheck"]["guard_kill_observed"] = not c.alive(guard2_pid)
        res["selfcheck"]["kernel_survived_guard_kill"] = c.alive(kernel_pid)
        res["detail"]["guard_killed"] = {
            "guardPid": guard2_pid, "kill_ok": killed,
            "guardAlive": c.alive(guard2_pid),
            "kernelAlive": c.alive(kernel_pid),
            "owners4097": c.owners(4097),
            "leaseExists": os.path.isfile(c.LEASE),
        }
        if not c.alive(kernel_pid):
            res["value"] = "FAIL"
            res["reason"] = "kernel_died_with_guard (adoption impossible)"
            raise RuntimeError("kernel_died_with_guard")

        lease_removed = c.remove_file(c.LEASE)
        res["detail"]["lease_removed"] = lease_removed

        c.start_guard(wait_ready=30, timeout=55)
        adopted = c.wait_lease(4097, 65, dl)
        adopted_lease = adopted
        guard3 = c.read_json(c.GUARD) or {}
        guard3_pid = guard3.get("pid")
        events = c.events_since(ev_off)
        res["detail"]["adopted"] = {
            "lease": adopted, "guard": guard3,
            "owners4096": c.owners(4096), "owners4097": c.owners(4097),
            "owners4098": c.owners(4098), "kernels": c.eureka_kernels(),
            "events": events[-100:],
        }
        res["selfcheck"]["adopt_lease_observed"] = adopted.get("pid") == kernel_pid

        res["red_first"] = {
            "adopted_false": c.red_first(adopted.get("adopted") is False),
            "actual_4096": c.red_first(adopted.get("actualPort") == 4096),
            "kernel_pid_changed": c.red_first(adopted.get("pid") != kernel_pid),
        }
        res["red_all"] = all(res["red_first"].values())

        checks = {
            "adopted_true": adopted.get("adopted") is True,
            "actual_4097": adopted.get("actualPort") == 4097,
            "pid_same_as_pre_guard_kill": adopted.get("pid") == kernel_pid,
            "kernel_pid_alive": c.alive(kernel_pid),
            "owner_4097_is_kernel": c.owners(4097) == [kernel_pid],
            "owner_4098_empty": c.owners(4098) == [],
            "kernel_count_1": c.kernel_count() == 1,
            "health_4097": c.health(4097),
            "guard_pid_changed": guard3_pid != guard2_pid,
            "new_leaseId_differs": adopted.get("leaseId") != fallback.get("leaseId"),
            "lease_ready": adopted.get("state") == "ready",
            "events_show_adopt": any(e.get("event") == "adopt" for e in events),
        }
        res["checks"] = checks

        if not res["selfcheck"].get("guard_kill_observed") or not res["selfcheck"].get("kernel_survived_guard_kill"):
            res["value"] = "UNDECIDABLE"
            res["reason"] = "guard_kill_or_kernel_survival_not_observed"
        elif not res["red_all"]:
            res["value"] = "FAIL"
            res["reason"] = "red_first_not_triggered"
        elif not all(checks.values()):
            res["value"] = "FAIL"
            res["reason"] = "checks_failed"
        else:
            res["value"] = "PASS"
        c.progress("R6 measured %s (R2=%s)" % (res["value"], r2["value"]))
    except Exception as exc:  # noqa: BLE001
        res["detail"]["exception"] = repr(exc)
        if not res.get("checks"):
            if (res["selfcheck"].get("guard_kill_observed")
                    and res["selfcheck"].get("kernel_survived_guard_kill")):
                # 已确认 guard 死亡且核存活；收养未成立 = 产品红（非环境不可判定）
                res["value"] = "FAIL"
                res["reason"] = "adoption_failed_after_guard_kill:%r" % (exc,)
            else:
                res["value"] = "UNDECIDABLE"
                res["reason"] = res.get("reason") or "exception:%r" % (exc,)
        if not os.path.isfile(OUT_R2):
            if not r2.get("checks"):
                r2["value"] = "UNDECIDABLE"
                r2["reason"] = "r2_not_reached:%r" % (exc,)
            c.finalize_result(r2, OUT_R2, t0)
    finally:
        try:
            if dummy:
                res["detail"]["dummy_stop"] = c.stop_dummy(dummy)
            res["restore"] = c.ensure_canonical(
                extra_pids=[kernel_pid, guard2_pid, guard3_pid], budget_s=50)
        except Exception as exc:  # noqa: BLE001
            res.setdefault("recovery_errors", []).append("restore:%r" % (exc,))
        c.progress("R6 cleanup done")
    res["r2_ref"] = OUT_R2
    return c.finalize_result(res, OUT_R6, t0)


if __name__ == "__main__":
    raise SystemExit(main())
