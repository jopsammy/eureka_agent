# -*- coding: utf-8 -*-
"""R17-RERUN-V4 / leaf ORACLE -- case driver (fresh evidence root per case).

Every case goes through the F40 single entry (test_entry_adapter.py) with
--mdlt-gate hard + manifest r17add_ui_normal_stop.md, and inherits the audited V4
runner env (R._case_env()) so the dev-70 kernel / agents.db / CDP cache bind correctly.

Modes:
  --diag  <n>   run n oracle_diag_v4.py samples (root DOM attribute evidence)
  --smoke <n>   run n stop_pilot_r17.py root-stop samples (post-fix KPI smoke)

Budgets: case 120s, adapter whole 120s for diag (single case per root); smoke uses the
runner's 120/300 with --approved-overrun (approval ref R17-RERUN-V4-ORACLE).

Retry policy: <=2 retries per case, only for infrastructure invalids (adapter timeout /
CDP cache), never to "fish" for PASS.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
HARNESS = os.path.dirname(os.path.abspath(__file__))
if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)

import run_r17_root_n21_v4 as R  # noqa: E402
import v4_common as V4  # noqa: E402  (identity/valid semantics, single source)

DIAG_SCRIPT = os.path.join(HARNESS, "oracle_diag_v4.py")
SMOKE_SCRIPT = os.path.join(ROOT, "test_reports", "r17", "_harness", "stop_pilot_r17.py")
ADAPTER = R.ADAPTER
MANIFEST = R.MANIFEST
RUNS = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "runs")
DIAG_ROOT = os.path.join(RUNS, "ORACLE_DIAG")
SMOKE_ROOT = os.path.join(RUNS, "ORACLE_SMOKE")
APPROVAL_REF = "R17-RERUN-V4-ORACLE"
CREATE_NO_WINDOW = 0x08000000


def _utc():
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


def _adapter_cmd(script, case_id, ev_root, script_args, whole_s, case_s, approve):
    cmd = [sys.executable, ADAPTER, "--script", script]
    for a in script_args:
        cmd += ["--script-arg", a]
    cmd += ["--case-id", case_id,
            "--evidence-dir", ev_root,
            "--mdlt-gate", "hard", "--manifest", MANIFEST,
            "--case-timeout-s", str(case_s),
            "--whole-timeout-s", str(whole_s),
            "--step-timeout-s", "30", "--stall-s", "30"]
    if approve:
        cmd += ["--approved-overrun", "--approval-ref", APPROVAL_REF]
    return cmd


def _run(cmd, log_path, timeout_s):
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    t0 = time.monotonic()
    with open(log_path, "ab") as fh:
        p = subprocess.Popen(cmd, cwd=ROOT, env=R._case_env(), stdin=subprocess.DEVNULL,
                             stdout=fh, stderr=subprocess.STDOUT,
                             creationflags=CREATE_NO_WINDOW)
        try:
            rc = p.wait(timeout=timeout_s)
            timed_out = False
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"],
                               capture_output=True, timeout=20, creationflags=CREATE_NO_WINDOW)
            except Exception:  # noqa: BLE001
                pass
            rc = None
    return {"rc": rc, "timed_out": timed_out, "wall_s": round(time.monotonic() - t0, 2)}


def _read(path, default=None):
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def run_diag(n, modes=None):
    R.configure_run("ORACLE_V4")
    os.makedirs(DIAG_ROOT, exist_ok=True)
    modes = modes or ["root_only", "tree4"]
    cases = []
    tag = time.strftime("%H%M%S")
    for i in range(1, n + 1):
        cid = "OD-%s-%02d" % (tag, i)
        mode = modes[(i - 1) % len(modes)]
        ev_root = os.path.join(DIAG_ROOT, "%s_%s" % (cid, _utc()))
        run_dir = os.path.join(ev_root, cid, "run")
        cmd = _adapter_cmd(DIAG_SCRIPT, cid, ev_root,
                           ["--case-id", cid, "--out-dir", run_dir, "--mode", mode],
                           whole_s=120, case_s=120, approve=False)
        # NOTE: ev_root must NOT exist (adapter refuses a non-empty evidence dir); the driver
        # log therefore lives under ORACLE_DIAG/_driver_logs, outside the evidence root.
        log = os.path.join(DIAG_ROOT, "_driver_logs", "%s_%s.log" % (cid, _utc()))
        res = _run(cmd, log, timeout_s=190)
        rec = {"case_id": cid, "mode": mode, "evidence_root": ev_root,
               "driver": res,
               "adapt_result": _read(os.path.join(ev_root, cid, "result.json")) or {},
               "diag": _read(os.path.join(run_dir, "%s.oracle_diag.json" % cid)) or {}}
        cases.append(rec)
        d = rec["diag"]
        print(json.dumps({"case_id": cid, "mode": mode,
                          "adapter": rec["adapt_result"].get("status"),
                          "verdict": d.get("verdict"), "reason": d.get("reason"),
                          "root_terminal_seen": d.get("root_terminal_seen"),
                          "align": (d.get("root_id_alignment") or {}).get("same"),
                          "wall_s": d.get("wall_actual_s")}, ensure_ascii=True))
    out = os.path.join(DIAG_ROOT, "DIAG_CASES.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "n": n, "cases": cases},
                  fh, ensure_ascii=False, indent=1)
    print(json.dumps({"cases_file": out, "n": n}, ensure_ascii=True))
    return 0


def _smoke_flags(rec):
    """Per-case boolean row for the smoke summary (frozen, computed from raw records)."""
    d = rec.get("diag") or {}
    pause = d.get("pause") or {}
    t_ui = d.get("t_ui")
    ident = V4.identity_from_record(d)  # same basis the runner/VALID uses
    return {
        "case_id": rec.get("case_id"),
        "verdict": d.get("verdict"),
        "reason": d.get("reason"),
        "trusted_n": int(pause.get("trusted_n") or 0),
        "hit_inAnchor": (pause.get("hit") or {}).get("inAnchor"),
        "dom_click": pause.get("dom_click_used"),
        "t_ui": t_ui,
        "t_ui_non_null": t_ui is not None,
        "t_ui_basis": d.get("t_ui_basis"),
        "t_ui_basis_non_empty": bool(d.get("t_ui_basis")),
        "identity_ms": ident["identity_ms"],
        "identity_basis": ident["basis"],
        "identity_le_2ms": (ident["identity_ms"] is not None
                            and abs(float(ident["identity_ms"])) <= 2.0),
        "terminal_count": (d.get("terminal") or {}).get("count"),
        "terminal_count_eq_1": (d.get("terminal") or {}).get("count") == 1,
        "D_total": d.get("D_total"),
    }


def run_smoke(n, allow_retry=2):
    R.configure_run("ORACLE_V4")
    os.makedirs(SMOKE_ROOT, exist_ok=True)
    rows = []
    tag = time.strftime("%H%M%S")
    for i in range(1, n + 1):
        cid = "SMOKE-%s-%02d" % (tag, i)
        attempt = 0
        rec = None
        while attempt <= allow_retry:
            attempt += 1
            ev_root = os.path.join(SMOKE_ROOT, "%s_a%d_%s" % (cid, attempt, _utc()))
            run_dir = os.path.join(ev_root, cid, "run")
            cmd = _adapter_cmd(SMOKE_SCRIPT, cid, ev_root,
                               ["--arm", "clean", "--mode", "root-stop",
                                "--case-id", cid, "--out-dir", run_dir],
                               whole_s=300, case_s=120, approve=True)
            log = os.path.join(SMOKE_ROOT, "_driver_logs",
                               "%s_a%d_%s.log" % (cid, attempt, _utc()))
            res = _run(cmd, log, timeout_s=340)
            sp = _read(os.path.join(run_dir, "stop_pilot.json")) or {}
            rec = {"case_id": cid, "attempt": attempt, "evidence_root": ev_root,
                   "driver": res,
                   "adapt_result": _read(os.path.join(ev_root, cid, "result.json")) or {},
                   "diag": sp}
            # Retry ONLY for infrastructure invalids (not to fish for PASS).
            reason = str(sp.get("reason") or "")
            infra = (res.get("timed_out")
                     or reason.startswith("probe_total_wall_exceeded")
                     or rec["adapt_result"].get("status") == "BLOCKED")
            row = _smoke_flags(rec)
            row["attempt"] = attempt
            print(json.dumps(row, ensure_ascii=True))
            if not infra or attempt > allow_retry:
                break
        rows.append(rec)

    flags = [_smoke_flags(r) for r in rows]
    ok_fields = ["t_ui_non_null", "t_ui_basis_non_empty", "identity_le_2ms", "terminal_count_eq_1"]
    for f in flags:
        f["pause_trusted_ok"] = bool(f["trusted_n"] >= 2 and f["hit_inAnchor"] is True
                                     and f["dom_click"] is False)
        f["real_pause"] = bool(f["pause_trusted_ok"])
        f["case_ok"] = bool(f["pause_trusted_ok"] and all(f[k] for k in ok_fields)
                            and f["verdict"] == "PASS")
    # cumulative merge across invocations (same summary file, append-by-case_id)
    out = os.path.join(SMOKE_ROOT, "ORACLE_SMOKE_SUMMARY.json")
    prev = _read(out) or {}
    by_case = {f["case_id"]: f for f in (prev.get("rows") or [])}
    for f in flags:
        by_case[f["case_id"]] = f
    merged = list(by_case.values())
    real = [f for f in merged if f.get("real_pause")]
    first5 = real[:5]
    summary = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "n_requested": len(merged),
        "n_attempts": len(merged),
        "n_real_pause": len(real),
        "n_smoke_samples": len(first5),
        "pass_n": sum(1 for f in merged if f["case_ok"]),
        "pass_n_first5_real_pause": sum(1 for f in first5 if f["case_ok"]),
        "failed_real_pause": [{"case_id": f["case_id"], "reason": f["reason"],
                               "t_ui": f["t_ui"], "terminal_count": f["terminal_count"]}
                              for f in first5 if not f["case_ok"]],
        "fields": ok_fields + ["pause_trusted_ok", "verdict_PASS"],
        "rows": merged,
        "cases": [{"case_id": r["case_id"], "attempt": r["attempt"],
                   "evidence_root": r["evidence_root"],
                   "adapter_status": (r["adapt_result"] or {}).get("status"),
                   "driver": r["driver"]} for r in rows],
    }
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"pass_n": summary["pass_n"], "n": summary["n_requested"],
                      "out": out}, ensure_ascii=True))
    return 0 if summary["pass_n"] >= 3 else 1


def rebuild_smoke_summary():
    """Rebuild ORACLE_SMOKE_SUMMARY.json from every stop_pilot.json (source of truth)."""
    import glob
    ok_fields = ["t_ui_non_null", "t_ui_basis_non_empty", "identity_le_2ms", "terminal_count_eq_1"]
    rows = []
    for p in sorted(glob.glob(os.path.join(SMOKE_ROOT, "**", "stop_pilot.json"), recursive=True)):
        d = _read(p) or {}
        rec = {"case_id": d.get("case_id"), "evidence_root": os.path.dirname(p), "diag": d}
        rec["adapt_result"] = _read(os.path.join(os.path.dirname(p), "..", "..", "result.json")) or {}
        f = _smoke_flags(rec)
        f["pause_trusted_ok"] = bool(f["trusted_n"] >= 2 and f["hit_inAnchor"] is True
                                     and f["dom_click"] is False)
        f["real_pause"] = bool(f["pause_trusted_ok"])
        f["case_ok"] = bool(f["pause_trusted_ok"] and all(f[k] for k in ok_fields)
                            and f["verdict"] == "PASS")
        f["evidence_path"] = os.path.relpath(p, ROOT).replace("\\", "/")
        rows.append(f)
    rows = [r for r in rows if r.get("case_id")]
    # first occurrence per case_id (attempt 1 preferred over retries)
    seen = {}
    for r in rows:
        seen.setdefault(r["case_id"], r)
    rows = list(seen.values())
    real = [r for r in rows if r["real_pause"]]
    first5 = real[:5]
    summary = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "n_attempts": len(rows),
        "n_real_pause": len(real),
        "n_smoke_samples": len(first5),
        "pass_n": sum(1 for r in rows if r["case_ok"]),
        "pass_n_first5_real_pause": sum(1 for r in first5 if r["case_ok"]),
        "fields": ok_fields + ["pause_trusted_ok", "verdict_PASS"],
        "rows_all": rows,
        "rows": first5,
        "failed_real_pause": [{"case_id": r["case_id"], "reason": r["reason"],
                               "t_ui": r["t_ui"], "terminal_count": r["terminal_count"],
                               "t_ui_basis": r["t_ui_basis"],
                               "evidence_path": r["evidence_path"]}
                              for r in first5 if not r["case_ok"]],
        "invalid_attempts": [{"case_id": r["case_id"], "reason": r["reason"]}
                             for r in rows if not r["real_pause"]],
    }
    out = os.path.join(SMOKE_ROOT, "ORACLE_SMOKE_SUMMARY.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"n_attempts": summary["n_attempts"],
                      "n_real_pause": summary["n_real_pause"],
                      "n_smoke_samples": summary["n_smoke_samples"],
                      "pass_n": summary["pass_n"],
                      "pass_n_first5": summary["pass_n_first5_real_pause"],
                      "out": out}, ensure_ascii=True))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--diag", type=int, default=0)
    ap.add_argument("--diag-modes", default="root_only,tree4",
                    help="comma list cycled across --diag cases")
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--smoke-summary", action="store_true",
                    help="rebuild ORACLE_SMOKE_SUMMARY.json from all stop_pilot.json")
    a = ap.parse_args()
    if a.diag:
        return run_diag(a.diag, [m.strip() for m in a.diag_modes.split(",") if m.strip()])
    if a.smoke:
        return run_smoke(a.smoke)
    if a.smoke_summary:
        return rebuild_smoke_summary()
    ap.error("one of --diag N / --smoke N / --smoke-summary is required")


if __name__ == "__main__":
    raise SystemExit(main())
