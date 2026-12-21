# -*- coding: utf-8 -*-
"""Write-surface integrity check for Wave5.

No git baseline exists (repo has no commits), so integrity is established by:
  1. declared file -> leaf .orig diff: changes are the documented additions only
     (expected symbols present; no unexpected mass rewrite).
  2. module-dir mtime scan: within the Wave5 edit window (2026-12-05 >= 15:00)
     only the declared implementation + new test files changed.
  3. public/ scan: none modified during the Wave5 window (contract untouched).
"""

from __future__ import annotations

import datetime
import difflib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

DECLARED = {
    "U1": {
        "files": [
            ("modules/模块1_治理事件日志/u1_governance_ledger.py",
             "test_reports/longrun_soak/wave5/L-U1/u1_governance_ledger.py.orig",
             ["LedgerLockTimeoutError", "_interprocess_lock", "_shared_write_enabled",
              "_lock_path_for", "EUREKA_LEDGER_SHARED_WRITE"]),
        ],
        "must_not_change": ["modules/模块1_治理事件日志/u1_ledger_manifest.py"],
    },
    "U3": {
        "files": [
            ("modules/模块3_控制面闸门/submission_store.py",
             "test_reports/longrun_soak/wave5/L-U3/submission_store.py.orig",
             ["sweep_retention", "_evict_terminal", "_load_from_durable",
              "_durable_tail", "EUREKA_SUBMISSION_TERMINAL_MAX", "_tail_events"]),
        ],
        "must_not_change": [],
    },
    "U5p": {
        "files": [
            ("modules/模块0_核适配层/u0_subagent_state.py",
             "test_reports/longrun_soak/wave5/L-U5p/.orig/u0_subagent_state.py.orig",
             ["evict_terminal", "periodic_maintenance", "_archive_locked",
              "_terminal_order", "EUREKA_SUBAGENT_TERMINAL_MAX"]),
            ("modules/模块0_核适配层/u0_http_bridge.py",
             "test_reports/longrun_soak/wave5/L-U5p/.orig/u0_http_bridge.py.orig",
             ["_bridge_periodic_tick", "_bridge_subagent_maintenance",
              "_SUBAGENT_MAINT_ERR", "_sidecar_kernel_reconcile_once"]),
        ],
        "must_not_change": [],
    },
}

WINDOW_START = datetime.datetime(2026, 12, 5, 15, 0, 0)


def _read(p):
    with open(p, encoding="utf-8") as f:
        return f.read().splitlines()


def _diff_one(cur, orig):
    a = _read(orig)
    b = _read(cur)
    sm = difflib.SequenceMatcher(None, a, b)
    added = removed = 0
    added_lines = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("replace", "insert"):
            added += j2 - j1
            added_lines.extend(b[j1:j2])
        if tag in ("replace", "delete"):
            removed += i2 - i1
    return {"added": added, "removed": removed, "added_text": "\n".join(added_lines)}


def _mtime(p):
    return datetime.datetime.fromtimestamp(os.path.getmtime(p))


def _scan_dir(d):
    rows = []
    for n in sorted(os.listdir(d)):
        p = os.path.join(d, n)
        if os.path.isfile(p) and n.endswith((".py", ".ts", ".tsx", ".js")):
            mt = _mtime(p)
            rows.append((n, mt))
    return rows


def _scan_public():
    base = os.path.join(REPO_ROOT, "public")
    newest = None
    newest_path = None
    in_window = []
    total = 0
    for root, _dirs, files in os.walk(base):
        for n in files:
            p = os.path.join(root, n)
            total += 1
            try:
                mt = _mtime(p)
            except OSError:
                continue
            if newest is None or mt > newest:
                newest = mt
                newest_path = os.path.relpath(p, REPO_ROOT)
            if mt >= WINDOW_START:
                in_window.append((os.path.relpath(p, REPO_ROOT), mt.strftime("%Y-%m-%d %H:%M:%S")))
    return {"total_files": total,
            "newest_mtime": newest.strftime("%Y-%m-%d %H:%M:%S") if newest else None,
            "newest_path": newest_path,
            "files_modified_in_wave5_window": in_window}


def main() -> int:
    result = {"declared": {}, "module_dir_scan": {}, "public": None, "verdict": {}}

    for tag, spec in DECLARED.items():
        out = {"files": []}
        for cur, orig, expect in spec["files"]:
            cur_abs = os.path.join(REPO_ROOT, cur)
            orig_abs = os.path.join(REPO_ROOT, orig)
            entry = {"current": cur, "orig": orig, "exists": os.path.isfile(cur_abs) and os.path.isfile(orig_abs)}
            if entry["exists"]:
                d = _diff_one(cur_abs, orig_abs)
                entry.update({"added": d["added"], "removed": d["removed"]})
                entry["expected_symbols_present"] = {s: (s in d["added_text"]) for s in expect}
                entry["expected_all_present"] = all(entry["expected_symbols_present"].values())
            out["files"].append(entry)
        out["must_not_change_untouched"] = {}
        for p in spec["must_not_change"]:
            pa = os.path.join(REPO_ROOT, p)
            out["must_not_change_untouched"][p] = (_mtime(pa) < WINDOW_START) if os.path.isfile(pa) else None
        result["declared"][tag] = out

    for d in ["modules/模块1_治理事件日志", "modules/模块3_控制面闸门", "modules/模块0_核适配层"]:
        rows = _scan_dir(os.path.join(REPO_ROOT, d))
        in_win = [(n, mt.strftime("%H:%M:%S")) for n, mt in rows if mt >= WINDOW_START]
        result["module_dir_scan"][d] = {"changed_in_wave5_window": in_win}

    result["public"] = _scan_public()

    # verdicts
    def files_ok(tag):
        fs = result["declared"][tag]["files"]
        return all(f.get("exists") and f.get("expected_all_present") and f.get("removed", 1) < 400 for f in fs)

    result["verdict"]["U1_declared_scope"] = "PASS" if files_ok("U1") and all(
        result["declared"]["U1"]["must_not_change_untouched"].values()) else "FAIL"
    result["verdict"]["U3_declared_scope"] = "PASS" if files_ok("U3") else "FAIL"
    result["verdict"]["U5p_declared_scope"] = "PASS" if files_ok("U5p") else "FAIL"
    result["verdict"]["public_untouched"] = "PASS" if not result["public"]["files_modified_in_wave5_window"] else "FAIL"

    # declared-only change set in wave5 window
    expected = {
        "u1_governance_ledger.py", "test_u1_shared_write.py",
        "submission_store.py", "test_submission_store_retention.py",
        "u0_subagent_state.py", "u0_http_bridge.py", "test_u0_subagent_eviction.py",
    }
    changed = set()
    for d, info in result["module_dir_scan"].items():
        for n, _t in info["changed_in_wave5_window"]:
            changed.add(n)
    result["wave5_window_changed_files"] = sorted(changed)
    result["unexpected_changed_files"] = sorted(changed - expected)
    result["verdict"]["declared_only_changes"] = "PASS" if not result["unexpected_changed_files"] else "FAIL"

    print(json.dumps(result, ensure_ascii=False, indent=2))
    with open(os.path.join(HERE, "write_surface.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return 0 if all(v == "PASS" for v in result["verdict"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
