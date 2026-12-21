# -*- coding: utf-8 -*-
"""f36 W6-R · R8 复原 + 对账（canonical 4096 / 桥 8770 / 23333 / 核数 / 资源）。"""
from __future__ import annotations

import os
import time

import w6r_common as c

OUT = os.path.join(c.OUT_DIR, "R8_restore.json")
BASELINE = os.path.join(c.OUT_DIR, "R0_baseline.json")
HARD = 85.0


def _is_dummy(pid) -> bool:
    info = c.proc_info(pid) or {}
    return "http.server" in (info.get("cmdline") or "")


def main() -> int:
    t0 = time.monotonic()
    dl = c.Deadline(HARD, "R8")
    res = c.result_base("R8", HARD)
    try:
        c.progress("R8 start")
        before = c.canonical_state()
        res["detail"]["before"] = before
        if not before.get("ok"):
            res["detail"]["restore_before"] = c.ensure_canonical(budget_s=45)
        # guard anomaly 残留最多等一个短窗；不清除也不影响 lease/port 判据
        g = c.read_json(c.GUARD) or {}
        if g.get("anomaly"):
            end = time.monotonic() + 20.0
            while time.monotonic() < end and (c.read_json(c.GUARD) or {}).get("anomaly"):
                dl.check("anomaly_clear_wait")
                time.sleep(1.0)
        res["detail"]["guard_anomaly_after_wait"] = (c.read_json(c.GUARD) or {}).get("anomaly")

        base = c.read_json(BASELINE)
        snap = c.snapshot()
        res["detail"]["snapshot"] = snap
        if not base:
            res["value"] = "UNDECIDABLE"
            res["reason"] = "baseline_R0_missing"
            raise RuntimeError("baseline_R0_missing")
        base_owners = (base.get("detail", {}).get("snapshot", {}) or {}).get("owners", {})
        owners = snap["owners"]
        lease = snap["lease"]
        guard = snap["guard"]
        lp = lease.get("pid")
        gp = guard.get("pid") or lease.get("guardPid")
        kproc = snap["kernel"] or {}
        bridge = snap.get("bridge") or {}
        bdata = bridge.get("data") or {}

        dummies = []
        for port in (4096, 4097, 4098):
            for pid in owners.get(str(port), []):
                if _is_dummy(pid):
                    dummies.append({"port": port, "pid": pid})

        freshness = None
        if c.kg:
            try:
                freshness = c.kg.classify_freshness(
                    int(time.time() * 1000), guard.get("heartbeatAtMs"),
                    int(guard.get("pollIntervalMs") or 5000))
            except Exception as exc:  # noqa: BLE001
                freshness = "error:%r" % (exc,)

        res["selfcheck"] = {
            "owners_4096_hit": len(owners.get("4096", [])) > 0,
            "owners_8770_hit": len(owners.get("8770", [])) > 0,
            "owners_23333_hit": len(owners.get("23333", [])) > 0,
            "baseline_owners_8770_readable": "8770" in base_owners,
            "baseline_owners_23333_readable": "23333" in base_owners,
            "guard_record_readable": bool(gp),
            "events_readable": snap.get("events_size") is not None,
        }

        res["red_first"] = {
            "owners_4096_empty": c.red_first(owners.get("4096", []) == []),
            "bridge_owner_changed": c.red_first(
                owners.get("8770", []) != base_owners.get("8770")),
            "human_23333_changed": c.red_first(
                owners.get("23333", []) != base_owners.get("23333")),
        }
        res["red_all"] = all(res["red_first"].values())

        res["checks"] = {
            "lease_kind": lease.get("kind") == "kernel_lease",
            "lease_state_ready": lease.get("state") == "ready",
            "lease_actual_4096": lease.get("actualPort") == 4096,
            "lease_canonical_4096": lease.get("canonicalPort") == 4096,
            "lease_fallback_unused": (lease.get("fallback") or {}).get("used") is False,
            "guard_alive": bool(gp) and c.alive(gp) and c.is_guard(gp),
            "lease_guard_matches": bool(gp) and lease.get("guardPid") == gp,
            "kernel_alive": bool(lp) and c.alive(lp),
            "owner_4096_is_lease_pid": owners.get("4096", []) == [lp] if lp else False,
            "kernel_parent_is_guard": kproc.get("ppid") == gp if (kproc and gp) else False,
            "health_4096": c.health(4096),
            "owner_4097_empty": owners.get("4097", []) == [],
            "owner_4098_empty": owners.get("4098", []) == [],
            "kernel_count_1": c.kernel_count() == 1,
            "kernel_is_lease_pid": c.kernel_count() == 1 and (c.eureka_kernels()[0].get("pid") == lp),
            "bridge_healthz_200": bridge.get("code") == 200,
            "bridge_kernelChannel_up": bdata.get("kernelChannel") == "up",
            "bridge_kernelBaseUrl_4096": bdata.get("kernelBaseUrl") == "http://127.0.0.1:4096",
            "owners_8770_matches_baseline": owners.get("8770", []) == base_owners.get("8770"),
            "owners_23333_matches_baseline": owners.get("23333", []) == base_owners.get("23333"),
            "avail_ge_6144": (snap.get("avail_mb") or 0) >= 6144,
            "no_test_dummies": len(dummies) == 0,
            "only_one_guard_process": len(c.guard_processes()) == 1,
            "guard_freshness_fresh": freshness == "fresh",
        }
        res["detail"]["dummies"] = dummies
        res["detail"]["guard_freshness"] = freshness
        res["detail"]["baseline_owners"] = {"8770": base_owners.get("8770"),
                                             "23333": base_owners.get("23333")}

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
        c.progress("R8 measured %s" % res["value"])
    except Exception as exc:  # noqa: BLE001
        res["detail"]["exception"] = repr(exc)
        if res.get("value") == "UNDECIDABLE" and not res.get("reason"):
            res["reason"] = "exception:%r" % (exc,)
        if not res.get("checks") and res.get("value") != "UNDECIDABLE":
            res["value"] = "UNDECIDABLE"
    finally:
        # 最后一道保险：若仍未 canonical，再尝试一次恢复（不静默离场）
        try:
            st = c.canonical_state()
            if not st.get("ok"):
                res["restore_final"] = c.ensure_canonical(budget_s=30)
        except Exception as exc:  # noqa: BLE001
            res.setdefault("recovery_errors", []).append("final_restore:%r" % (exc,))
        c.progress("R8 cleanup done")
    return c.finalize_result(res, OUT, t0)


if __name__ == "__main__":
    raise SystemExit(main())
