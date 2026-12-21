# -*- coding: utf-8 -*-
"""R17-RERUN-V3 / WP-1 continuation — truth-DB path fix evidence (read-only).

Produces:
  * fix/truthdb_path_check.json  -- L.KDB, kernel_sessions rows, nonce hits, override check
  * fix/truthdb_red_first.json   -- RED (legacy path empty) / GREEN (per-offset has rows)

No full sample run; no product/kernel/bridge writes. The kernel is only read (sqlite ro).
"""
import json
import os
import py_compile
import sqlite3
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
FIX = os.path.join(ROOT, "test_reports", "r17_rerun_v3_20261122", "fix")
BUILD = os.path.join(HARNESS, "build_tree_r17.py")
STOP = os.path.join(HARNESS, "stop_pilot_r17.py")
NONCE = "R17STOP-1795319249"


def count_rows(path):
    """Return {exists, event_total, rows(session.created), size, mtime, tables, error}."""
    out = {"path": path, "exists": os.path.isfile(path)}
    if out["exists"]:
        try:
            out["size"] = os.path.getsize(path)
            out["mtime"] = time.strftime(
                "%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(path)))
        except OSError:
            pass
    if not out["exists"]:
        out.update(rows=None, event_total=None, error="db_missing")
        return out
    try:
        con = sqlite3.connect("file:%s?mode=ro" % path.replace("\\", "/"), uri=True)
        try:
            tabs = [r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")]
            out["tables"] = tabs
            if "event" not in tabs:
                out.update(rows=0, event_total=0, error="no_event_table")
                return out
            out["event_total"] = con.execute("SELECT count(*) FROM event").fetchone()[0]
            out["rows"] = con.execute(
                "SELECT count(*) FROM event WHERE type='session.created'").fetchone()[0]
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        out.update(rows=None, event_total=None,
                   error="%s:%s" % (type(exc).__name__, str(exc)[:200]))
    return out


def raw_nonce_scan(path):
    """Independent sqlite probe (bypasses truth_db_session_has_text) for diagnostics."""
    if not os.path.isfile(path):
        return {"path": path, "found": False, "error": "db_missing"}
    try:
        con = sqlite3.connect("file:%s?mode=ro" % path.replace("\\", "/"), uri=True)
        try:
            tabs = [r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")]
            if "event" not in tabs:
                return {"path": path, "found": False, "error": "no_event_table"}
            n = con.execute("SELECT count(*) FROM event WHERE data LIKE ?",
                            ("%" + NONCE + "%",)).fetchone()[0]
            ids = [r[0] for r in con.execute(
                "SELECT DISTINCT aggregate_id FROM event WHERE data LIKE ? LIMIT 10",
                ("%" + NONCE + "%",))]
            return {"path": path, "found": bool(n), "rows_containing_nonce": n,
                    "aggregate_ids": ids}
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        return {"path": path, "found": False,
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:200])}


def main():
    os.makedirs(FIX, exist_ok=True)
    prior_kdb = os.environ.pop("F34_KERNEL_DB", None)      # emulate default path
    prior_backend = os.environ.pop("F34_KERNEL_BACKEND", None)

    if HARNESS not in sys.path:
        sys.path.insert(0, HARNESS)
    import build_tree_r17 as B  # noqa: E402  (sets env -> imports L)
    import f02deep_common_r17 as L  # noqa: E402

    # py_compile both files
    comp = {}
    all_ok = True
    for f in (BUILD, STOP):
        try:
            py_compile.compile(f, doraise=True)
            comp[os.path.basename(f)] = "OK"
        except Exception as exc:  # noqa: BLE001
            all_ok = False
            comp[os.path.basename(f)] = "FAIL:%s" % exc

    old_path = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                            "kernel-data", "truth_eureka.db")
    new_path = B.TRUTH_DB
    oldc = count_rows(old_path)
    newc = count_rows(new_path)

    # ---- RED / GREEN on the DB row counts ----
    red_text = ('assert (old_rows or 0) >= 1, "RED: legacy '
                'kernel-data/truth_eureka.db must have >=1 session.created row '
                '(expected stale/empty)"')
    green_text = ('assert (new_rows or 0) >= 1, "GREEN: per-offset '
                  'kernel-data-70/truth_eureka.db must have >=1 session.created row (live kernel)"')
    red_raised = False
    try:
        assert (oldc.get("rows") or 0) >= 1, "RED counterfactual: legacy DB must have >=1 row"
    except AssertionError:
        red_raised = True
    green_passed = False
    try:
        assert (newc.get("rows") or 0) >= 1, "GREEN: per-offset DB must have >=1 row"
        green_passed = True
    except AssertionError:
        green_passed = False

    red = {
        "note": "instrument-level truth-DB path red-first; NOT a product verdict",
        "defect_context": {
            "file_line": "build_tree_r17.py:55 TRUTH_DB = arms/<arm>/kernel-data/truth_eureka.db (offset-less)",
            "injected_at": "build_tree_r17.py:63 os.environ.setdefault('F34_KERNEL_DB', TRUTH_DB)",
            "consumed_at": "f02deep_common_r17.py:54 KDB = env F34_KERNEL_DB",
            "symptom": "root_mapping.kernel=null / wait_nonce_sessions 0 hits -> "
                       "statuses.get(None) != busy -> invalid(root_idle_before_gate)",
        },
        "red_assert": red_text,
        "green_assert": green_text,
        "red_raised": red_raised,
        "green_passed": green_passed,
        "pair_ok": bool(red_raised and green_passed),
        "old_path": oldc,
        "new_path": newc,
        "recompute_cmd": r"python test_reports\r17_rerun_v3_20261122\fix\_truthdb_check.py",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    with open(os.path.join(FIX, "truthdb_red_first.json"), "w",
              encoding="utf-8", newline="") as fh:
        json.dump(red, fh, ensure_ascii=False, indent=1)

    # ---- path check: L.KDB + sessions + nonce hits ----
    sessions = []
    sess_err = None
    try:
        sessions = L.kernel_sessions(50) or []
    except Exception as exc:  # noqa: BLE001
        sess_err = "%s:%s" % (type(exc).__name__, str(exc)[:200])
    recent = []
    for s in sessions[:5]:
        t = s.get("time") or {}
        recent.append({"id": s.get("id"), "created": t.get("created"),
                       "updated": t.get("updated"), "parentID": s.get("parentID")})
    nonce_res = {}
    nonce_err = None
    try:
        nonce_res = L.find_nonce_sessions(NONCE, 0) or {}
    except Exception as exc:  # noqa: BLE001
        nonce_err = "%s:%s" % (type(exc).__name__, str(exc)[:200])

    # ---- override respected (subprocess with explicit F34_KERNEL_DB) ----
    override_path = os.path.join(FIX, "__override_truth.db")
    child_code = ("import sys;sys.path.insert(0,r'%s');"
                  "import build_tree_r17 as B;import f02deep_common_r17 as L;"
                  "print(L.KDB)" % HARNESS)
    env = dict(os.environ)
    env["F34_KERNEL_DB"] = override_path
    proc = subprocess.run([sys.executable, "-c", child_code], env=env,
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=60)
    override_value = (proc.stdout or "").strip()

    path_check = {
        "note": "read-only verification of truth DB path after offset fix",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "prior_env": {"F34_KERNEL_DB": prior_kdb, "F34_KERNEL_BACKEND": prior_backend,
                      "note": "popped before import to exercise the DEFAULT path"},
        "R17_OFFSET_env": os.environ.get("R17_OFFSET"),
        "TRUTH_DB": B.TRUTH_DB,
        "L_KDB": L.KDB,
        "L_KDB_matches_per_offset": (os.path.normcase(os.path.abspath(L.KDB))
                                     == os.path.normcase(os.path.abspath(new_path))),
        "L_KDB_expected_suffix": os.path.join("kernel-data-70", "truth_eureka.db"),
        "kernel_sessions_count": len(sessions),
        "kernel_sessions_recent5": recent,
        "kernel_sessions_error": sess_err,
        "nonce": NONCE,
        "nonce_find_nonce_sessions": {
            "found": nonce_res.get("found"),
            "scanned": nonce_res.get("scanned"),
            "hits": nonce_res.get("hits"),
            "hit_count": len(nonce_res.get("hits") or []),
            "error": nonce_err,
        },
        "nonce_raw_sqlite_scan_new_db": raw_nonce_scan(new_path),
        "nonce_raw_sqlite_scan_old_db": raw_nonce_scan(old_path),
        "override_test": {
            "env_F34_KERNEL_DB": override_path,
            "child_L_KDB": override_value,
            "respected": (os.path.normcase(os.path.abspath(override_value))
                          == os.path.normcase(os.path.abspath(override_path))),
            "rc": proc.returncode,
        },
        "py_compile": comp,
        "py_compile_all_ok": all_ok,
        "commands": {
            "py_compile": "python -m py_compile build_tree_r17.py stop_pilot_r17.py",
            "import_check": ("python -c \"import sys;sys.path.insert(0,r'%s');"
                             "import build_tree_r17 as B;import f02deep_common_r17 as L;"
                             "print(L.KDB);print(len(L.kernel_sessions(50)))\"" % HARNESS),
            "nonce_check": ("python -c \"... L.find_nonce_sessions('%s',0)\"" % NONCE),
        },
    }
    with open(os.path.join(FIX, "truthdb_path_check.json"), "w",
              encoding="utf-8", newline="") as fh:
        json.dump(path_check, fh, ensure_ascii=False, indent=1)

    summary = {
        "L_KDB": L.KDB,
        "L_KDB_ok": path_check["L_KDB_matches_per_offset"],
        "kernel_sessions_count": len(sessions),
        "nonce_found": nonce_res.get("found"),
        "nonce_hits": len(nonce_res.get("hits") or []),
        "override_respected": path_check["override_test"]["respected"],
        "red_raised": red_raised,
        "green_passed": green_passed,
        "pair_ok": red["pair_ok"],
        "py_compile_all_ok": all_ok,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    ok = (path_check["L_KDB_matches_per_offset"] and red["pair_ok"]
          and all_ok and path_check["override_test"]["respected"])
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
