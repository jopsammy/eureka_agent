# -*- coding: utf-8 -*-
"""Independent blind-recompute probe for Wave5 U5p (subagent terminal eviction / periodic care).

Re-derives assertions from GOVERNANCE_POLICY §3 + source. Temp/global registry in
this process only (isolated from the running shared bridge). Hard watchdog.

Checks:
 A terminal count bound (2050 -> <=2000), LRU oldest archived
 B tombstone: get(evicted) -> unknown/archived, NOT requested (no revive); priorState kept
 C non-terminal never evicted even over a tiny terminal_max
 D TTL eviction via evict_terminal
 E periodic_maintenance = reconcile_stale + evict_terminal (module-level)
 F EUREKA_SUBAGENT_EVICTION=0 disables eviction
 G bridge wiring: _bridge_periodic_tick calls periodic_maintenance, bounded exception capture
 H static: no NEW timer/thread added for maintenance
"""

from __future__ import annotations

import json
import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
MODULES_DIR = os.path.join(REPO_ROOT, "modules")
if MODULES_DIR not in sys.path:
    sys.path.insert(0, MODULES_DIR)
BRIDGE_PATH = os.path.join(MODULES_DIR, "模块0_核适配层", "u0_http_bridge.py")


def _start_watchdog(seconds: float) -> None:
    def _boom():
        sys.stderr.write("WATCHDOG exceeded %.0fs\n" % seconds)
        sys.stderr.flush()
        os._exit(7)

    t = threading.Timer(seconds, _boom)
    t.daemon = True
    t.start()


def case_a_b(SubagentStateRegistry) -> dict:
    reg = SubagentStateRegistry(now=lambda: 1000, terminal_max=2000,
                                terminal_ttl_ms=86400000, eviction_enabled=True)
    for i in range(2050):
        reg.drive_to("c%05d" % i, "succeeded", at=1000)
    oldest = reg.get("c00000")
    newest = reg.get("c02049")
    return {
        "terminal_count": reg.terminal_count(),
        "size": reg.size(),
        "oldest": {"state": oldest.get("state"), "archived": oldest.get("archived"),
                   "priorState": oldest.get("priorState")},
        "oldest_is_requested": oldest.get("state") == "requested",
        "oldest_is_archived": reg.is_archived("c00000"),
        "newest": {"state": newest.get("state")},
    }


def case_c_nonterminal(SubagentStateRegistry) -> dict:
    reg = SubagentStateRegistry(now=lambda: 1000, terminal_max=2,
                                terminal_ttl_ms=86400000, eviction_enabled=True)
    for i in range(10):
        reg.drive_to("run%02d" % i, "running", at=1000)
    before = reg.size()
    evicted = reg.evict_terminal(at=1000)
    still = sum(1 for i in range(10) if reg.get("run%02d" % i).get("state") == "running")
    return {"before": before, "evicted": evicted, "still_running": still,
            "terminal_count": reg.terminal_count()}


def case_d_ttl(SubagentStateRegistry) -> dict:
    reg = SubagentStateRegistry(now=lambda: 0, terminal_max=2000,
                                terminal_ttl_ms=1000, eviction_enabled=True)
    reg.drive_to("old", "succeeded", at=1000)
    reg.drive_to("new", "succeeded", at=5000)
    evicted = reg.evict_terminal(at=6000)  # old terminalAt=1000 (>1000ms old) evicted; new 5000 fresh
    return {"evicted": evicted, "old_state": reg.get("old").get("state"),
            "old_archived": reg.is_archived("old"), "new_state": reg.get("new").get("state"),
            "terminal_count": reg.terminal_count()}


def case_e_periodic(m) -> dict:
    prod = m.production_registry()
    prod.clear()
    try:
        now = m.now_ms()
        prod.drive_to("stale-run", "running", at=now - m.DEFAULT_STALE_MAX_AGE_MS - 5000)
        prod.drive_to("term-keep", "succeeded", at=now)
        stats = m.periodic_maintenance()
        stale_state = prod.get("stale-run").get("state")
        keep_state = prod.get("term-keep").get("state")
    finally:
        prod.clear()
    return {"stats": stats, "stale_state_after": stale_state, "term_keep_state": keep_state,
            "has_swept_key": "swept" in stats, "has_evicted_key": "evicted" in stats}


def case_f_disabled(SubagentStateRegistry) -> dict:
    reg = SubagentStateRegistry(now=lambda: 1000, terminal_max=2000,
                                terminal_ttl_ms=86400000, eviction_enabled=False)
    for i in range(2050):
        reg.drive_to("d%05d" % i, "succeeded", at=1000)
    return {"terminal_count": reg.terminal_count(), "size": reg.size()}


def case_g_bridge_wiring() -> dict:
    result = {"import_ok": False}
    try:
        from 模块0_核适配层 import u0_http_bridge as bridge  # noqa: E402
        result["import_ok"] = True
        result["has_tick"] = hasattr(bridge, "_bridge_periodic_tick")
        result["has_maint"] = hasattr(bridge, "_bridge_subagent_maintenance")
        seen = []
        orig_main = bridge._subagent_state.periodic_maintenance
        orig_reconcile = getattr(bridge, "_sidecar_kernel_reconcile_once", None)
        try:
            bridge._subagent_state.periodic_maintenance = lambda *a, **k: seen.append(1)
            if orig_reconcile is not None:
                bridge._sidecar_kernel_reconcile_once = lambda *a, **k: None
            bridge._bridge_periodic_tick(12345)
        finally:
            bridge._subagent_state.periodic_maintenance = orig_main
            if orig_reconcile is not None:
                bridge._sidecar_kernel_reconcile_once = orig_reconcile
        result["tick_called_maintenance"] = len(seen) == 1

        # exception must be bounded (no raise) + counter increments
        before = bridge._SUBAGENT_MAINT_ERR[0]

        def _boom(*a, **k):
            raise RuntimeError("inject verify")

        try:
            bridge._subagent_state.periodic_maintenance = _boom
            if orig_reconcile is not None:
                bridge._sidecar_kernel_reconcile_once = lambda *a, **k: None
            raised = False
            try:
                bridge._bridge_periodic_tick(12345)
            except Exception:  # noqa: BLE001
                raised = True
        finally:
            bridge._subagent_state.periodic_maintenance = orig_main
            if orig_reconcile is not None:
                bridge._sidecar_kernel_reconcile_once = orig_reconcile
        result["exception_raised"] = raised
        result["maint_err_delta"] = bridge._SUBAGENT_MAINT_ERR[0] - before
    except Exception as exc:  # noqa: BLE001
        result["error"] = "%s: %s" % (type(exc).__name__, exc)
    return result


def case_h_static() -> dict:
    src = open(BRIDGE_PATH, encoding="utf-8").read()
    n_reconciler_thread = src.count("threading.Thread(target=_sidecar_kernel_reconciler")
    n_timer = src.count("threading.Timer(") + src.count("Timer(")
    return {"reconciler_thread_starts": n_reconciler_thread, "timer_constructs": n_timer}


def main(argv) -> int:
    _start_watchdog(200)
    from 模块0_核适配层 import u0_subagent_state as m  # noqa: E402

    a = case_a_b(m.SubagentStateRegistry)
    c = case_c_nonterminal(m.SubagentStateRegistry)
    d = case_d_ttl(m.SubagentStateRegistry)
    e = case_e_periodic(m)
    f = case_f_disabled(m.SubagentStateRegistry)
    g = case_g_bridge_wiring()
    h = case_h_static()

    verdict = {}
    verdict["A_bound_tombstone"] = "PASS" if (
        a["terminal_count"] == 2000 and a["size"] == 2000
        and a["oldest"]["state"] == "unknown" and a["oldest"]["archived"] is True
        and a["oldest_is_archived"] and not a["oldest_is_requested"]
        and a["oldest"]["priorState"] == "succeeded"
        and a["newest"]["state"] == "succeeded") else "FAIL"
    verdict["B_no_revive"] = "PASS" if (not a["oldest_is_requested"] and a["oldest"]["state"] == "unknown") else "FAIL"
    verdict["C_nonterminal_kept"] = "PASS" if (c["before"] == 10 and c["still_running"] == 10 and c["terminal_count"] == 0) else "FAIL"
    verdict["D_ttl"] = "PASS" if (d["old_state"] == "unknown" and d["old_archived"] and d["new_state"] == "succeeded") else "FAIL"
    verdict["E_periodic"] = "PASS" if (
        e["has_swept_key"] and e["has_evicted_key"] and e["stale_state_after"] == "unknown"
        and e["term_keep_state"] == "succeeded" and e["stats"].get("swept", 0) >= 1) else "FAIL"
    verdict["F_eviction_disabled"] = "PASS" if (f["terminal_count"] == 2050 and f["size"] == 2050) else "FAIL"
    verdict["G_bridge_wiring"] = "PASS" if (
        g.get("import_ok") and g.get("has_tick") and g.get("has_maint")
        and g.get("tick_called_maintenance") and not g.get("exception_raised")
        and g.get("maint_err_delta", 0) >= 1) else ("UNDECIDABLE" if not g.get("import_ok") else "FAIL")
    verdict["H_static_no_new_timer"] = "PASS" if (
        h["reconciler_thread_starts"] == 1 and h["timer_constructs"] == 0) else "FAIL"

    summary = {"A_bound": a, "C_nonterminal": c, "D_ttl": d, "E_periodic": e,
               "F_disabled": f, "G_bridge": g, "H_static": h, "VERDICT": verdict}
    print(json.dumps(summary, ensure_ascii=False))
    with open(os.path.join(HERE, "probe_u5p.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    return 0 if all(v == "PASS" for v in verdict.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
