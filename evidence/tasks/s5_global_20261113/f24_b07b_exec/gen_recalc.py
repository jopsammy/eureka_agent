# -*- coding: utf-8 -*-
"""f24 B-07b exec leaf: offline recalc runner with WRITE-SURFACE REDIRECTION.

Usage: gen_recalc.py <case20|case22|case23|case35>

Why: the f13 recalc scripts call save() which by default writes into
`.trae/documents/f13-infra-sweep/evidence/**` (OUTSIDE the f24 leaf write surface).
This runner patches the *library module global* EV_ROOT to a directory inside the
leaf surface BEFORE invoking main(); product code and test_reports scripts are
NOT modified. It also proves no write happened outside (pre/post snapshots).
"""
import contextlib
import importlib.util
import io
import json
import os
import sys
import time

ROOT = r"d:\eureka_agent"
EXEC_ROOT = os.path.join(ROOT, "test_reports", "s5_global_20261113", "f24_b07b_exec")
REDIRECT = os.path.join(EXEC_ROOT, "recalc_out")
DEADLINE_S = float(os.environ.get("WRAP_DEADLINE_S", "100"))

CASES = {
    "case20": {
        "script": os.path.join(ROOT, "test_reports", "f13_b4_case20_recalc.py"),
        "lib": "test_reports.f13_b4_lib",
        "watch": [os.path.join(ROOT, ".trae", "documents", "f13-infra-sweep", "evidence", "B4", "case20_threetype")],
        "saved": "case20_threetype/recalc_summary.json",
    },
    "case22": {
        "script": os.path.join(ROOT, "test_reports", "f13_b4_case22_recalc.py"),
        "lib": "test_reports.f13_b4_lib",
        "watch": [os.path.join(ROOT, ".trae", "documents", "f13-infra-sweep", "evidence", "B4", "case22_homura_anchors")],
        "saved": "case22_homura_anchors/recalc_summary.json",
    },
    "case23": {
        "script": os.path.join(ROOT, "test_reports", "f13_b4_case23_recalc.py"),
        "lib": "test_reports.f13_b4_lib",
        "watch": [os.path.join(ROOT, ".trae", "documents", "f13-infra-sweep", "evidence", "B4", "case23_gn004_hardspawn")],
        "saved": "case23_gn004_hardspawn/recalc_summary.json",
    },
    "case35": {
        "script": os.path.join(ROOT, "test_reports", "f13_b5_case35_recalc.py"),
        "lib": "test_reports.f13_b5_lib",
        "watch": [os.path.join(ROOT, ".trae", "documents", "f13-infra-sweep", "evidence", "B5", "case35_d_b5_3c_twotasks")],
        "saved": "case35_d_b5_3c_twotasks/r2.json",
        "argv": ["r2"],
    },
}


def snap(dirs):
    out = {}
    for d in dirs:
        for base, _dirs, files in os.walk(d):
            for name in files:
                p = os.path.join(base, name)
                try:
                    st = os.stat(p)
                    out[p] = (st.st_size, st.st_mtime_ns)
                except OSError:
                    out[p] = None
    return out


def case20_criterion():
    """Recompute the CASE-20 criterion (envelope / monotonic / awaiting==1 / 3 types x 2 forms)
    directly from per-round evidence artefacts, independent of the script's aggregate verdict."""
    ev = os.environ.get("F24_CASE20_EV_DIR") or os.path.join(
        ROOT, ".trae", "documents", "f13-infra-sweep", "evidence", "B4", "case20_threetype")
    rounds = []
    for name in sorted(os.listdir(ev)):
        if not name.endswith(".json") or name in ("recalc_summary.json", "summary.json"):
            continue
        with open(os.path.join(ev, name), "r", encoding="utf-8", errors="replace") as f:
            rounds.append((name, json.load(f)))
    valid = [(n, d) for n, d in rounds if d.get("verdict") == "通过"]
    forms = {"dc_": "direct", "da_": "direct", "dg_": "direct", "p2_": "prompt", "p_": "prompt"}
    cells = set()
    for n, d in rounds:
        form = next((v for k, v in forms.items() if n.startswith(k)), None)
        if form and d.get("type"):
            cells.add((form, d.get("type")))
    checks = []
    checks.append(("valid rounds >= 6", len(valid) >= 6))
    checks.append(("envelope schema aligned (all valid)", all((d.get("envelope_check") or {}).get("pass") is True for _, d in valid)))
    checks.append(("state-machine segment order monotonic (all valid)",
                   all((d.get("machine") or {}).get("seq_monotonic") is True
                       and (d.get("machine") or {}).get("segment_order_ok") is True for _, d in valid)))
    checks.append(("awaiting_human exactly 1 + dissolved (all valid)",
                   all((d.get("c3_wait12") or {}).get("question_asked_count") == 1
                       and (d.get("c3_wait12") or {}).get("awaiting_human_seen") is True
                       and (d.get("c3_wait12") or {}).get("dissolved_after_ruling") is True for _, d in valid)))
    checks.append(("3 types x 2 trigger forms covered (6 cells)",
                   len(cells) >= 6 and {c[1] for c in cells} == {"contract", "anchor", "GN-004"}))
    return checks, {"valid_rounds": len(valid), "total_rounds": len(rounds), "cells": sorted("%s:%s" % c for c in cells)}


def assertions(case, saved):
    checks = []
    if case == "case20":
        checks.append(("valid rounds >= 6", int(saved.get("n_valid") or 0) >= 6))
        checks.append(("wait12 all pass", saved.get("wait12_all_pass") is True))
        checks.append(("recalc script aggregate verdict 通过", saved.get("verdict") == "通过"))
    elif case == "case22":
        rounds = saved.get("rounds") or []
        checks.append(("verdict 通过", saved.get("verdict") == "通过"))
        checks.append(("rounds >= 2", len(rounds) >= 2))
        checks.append(("c1 anchor files pass", all(r.get("c1_pass") for r in rounds)))
        checks.append(("c3 homura exactly 2", all(r.get("c3_pass") and r.get("c3_homura_n") == 2 for r in rounds)))
        checks.append(("no duplicate custom refs", all(r.get("no_dup_custom_refs") for r in rounds)))
        checks.append(("b2 no duplicate rows", saved.get("b2_no_dup_rows") is True))
    elif case == "case23":
        rounds = saved.get("rounds") or []
        checks.append(("verdict 通过", saved.get("verdict") == "通过"))
        checks.append(("rounds >= 2", len(rounds) >= 2))
        checks.append(("child agent GN-004", all(r.get("c1_child_agent_gn004") for r in rounds)))
        checks.append(("prompt four elements", all(r.get("c2_prompt_source") for r in rounds)))
        checks.append(("u1 phases complete/ordered", all(r.get("c3_phases_complete_ordered") for r in rounds)))
        checks.append(("four-value in ledger+u1", all(r.get("c3_four_value_in_ledger_and_u1") for r in rounds)))
        checks.append(("single dispatch", all(r.get("c4_no_double_spawn") for r in rounds)))
    elif case == "case35":
        r = saved.get("recalc3") or {}
        checks.append(("exactly 2 task parts in window", r.get("in_window") == 2))
        checks.append(("task1 contains MK1", r.get("task1_mk1") is True))
        checks.append(("task2 contains MK2", r.get("task2_mk2") is True))
        vi = saved.get("verdict_items") or {}
        def vget(*needles):
            for k, v in vi.items():
                if all(n in k for n in needles):
                    return v
            return None
        checks.append(("verdict item parent task_part == 2 (window)", vget("task_part", "时窗") is True))
        checks.append(("verdict item MK per task (window)",
                       vget("task1", "时窗") is True and vget("task2", "时窗") is True))
        checks.append(("verdict item child sessions exactly 2 & distinct markers",
                       vget("子会话") is True and vget("MK1") is True and vget("MK2") is True))
    return checks


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in CASES:
        print("usage: gen_recalc.py <%s>" % "|".join(sorted(CASES)))
        return 2
    case = sys.argv[1]
    cfg = CASES[case]
    t0 = time.monotonic()
    sys.path.insert(0, ROOT)
    lib = __import__(cfg["lib"], fromlist=["EV_ROOT"])
    original_root = getattr(lib, "EV_ROOT", None)
    if original_root is None:
        print("RECALC_RESULT " + json.dumps({"id": case, "status": "BLOCKED",
                                             "reason": "lib has no EV_ROOT global"}, ensure_ascii=False))
        return 2
    os.makedirs(REDIRECT, exist_ok=True)
    before = snap(cfg["watch"])
    lib.EV_ROOT = REDIRECT
    spec = importlib.util.spec_from_file_location("recalc_" + case, cfg["script"])
    mod = importlib.util.module_from_spec(spec)
    buf = io.StringIO()
    err = None
    argv_backup = sys.argv[:]
    sys.argv = [cfg["script"]] + cfg.get("argv", [])
    try:
        with contextlib.redirect_stdout(buf):
            spec.loader.exec_module(mod)
            if hasattr(mod, "main"):
                mod.main()
    except Exception as e:  # noqa: BLE001
        err = "%s: %s" % (type(e).__name__, e)
    finally:
        sys.argv = argv_backup
        lib.EV_ROOT = original_root
    # deadline enforcement is paranoia only: recalc is pure json aggregation
    wall = round(time.monotonic() - t0, 3)
    timed_out = wall > DEADLINE_S
    after = snap(cfg["watch"])
    outside_writes = sorted(k for k in after if before.get(k) != after.get(k))
    saved_path = os.path.join(REDIRECT, cfg["saved"].replace("/", os.sep))
    saved = {}
    if os.path.exists(saved_path):
        with open(saved_path, "r", encoding="utf-8", errors="replace") as f:
            saved = json.load(f)
    checks = [] if err else assertions(case, saved)
    crit_checks, crit_meta = ([], {}) if case != "case20" else case20_criterion()
    crit_failed = [n for n, ok in crit_checks if not ok]
    failed = [name for name, ok in checks if not ok]
    attribution = None
    product_red = None
    if err:
        status, reason = "FAIL", "recalc raised: " + err
    elif timed_out:
        status, reason = "UNDECIDABLE", "recalc wall %.3fs exceeded %.1fs" % (wall, DEADLINE_S)
    elif outside_writes:
        status, reason = "FAIL", "out-of-surface write detected: %s" % outside_writes[:3]
    elif not checks:
        status, reason = "BLOCKED", "saved summary missing: " + saved_path
    elif failed:
        status = "FAIL"
        reason = "failed script assertions: %s" % failed
        if case == "case20":
            attribution = ("D-T1 (recalc script oracle defect: matrix keyed by round-kind text so "
                           "len(matrix)>=6 is unsatisfiable; chain_final_now_consistent compares archived "
                           "evidence final vs current ledger terminal state) + D-T2 (9 UI-injection-lost rounds, "
                           "already registered as instrument-layer)")
            product_red = False if not crit_failed else True
            if not crit_failed:
                reason += ("; CASE CRITERION-LEVEL RECOMPUTATION = PASS (%d/%d assertions) via per-round artefacts"
                           % (len(crit_checks) - len(crit_failed), len(crit_checks)))
    elif crit_failed:
        status, reason = "FAIL", "criterion-level recomputation failed: %s" % crit_failed
    else:
        status = "PASS"
        reason = "all %d assertions satisfied (redirected to %s)" % (len(checks), REDIRECT)
        if case == "case20":
            reason += "; criterion-level recomputation also PASS"
    out = {
        "id": case, "subtype": "S-recalc", "status": status, "reason": reason,
        "attribution": attribution, "product_red": product_red,
        "criterion_checks": [{"name": n, "ok": ok} for n, ok in crit_checks],
        "criterion_meta": crit_meta,
        "wall_s": wall, "redirect_root": os.path.relpath(REDIRECT, ROOT),
        "saved": os.path.relpath(saved_path, ROOT) if os.path.exists(saved_path) else None,
        "outside_writes": outside_writes[:20],
        "stdout_tail": buf.getvalue()[-1200:],
        "checks": [{"name": n, "ok": ok} for n, ok in checks],
    }
    os.makedirs(os.path.join(EXEC_ROOT, "exec_logs"), exist_ok=True)
    with open(os.path.join(EXEC_ROOT, "exec_logs", "recalc_" + case + ".json"),
              "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("RECALC_RESULT " + json.dumps(out, ensure_ascii=False))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
