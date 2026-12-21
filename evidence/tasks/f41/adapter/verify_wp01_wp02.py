"""F41 / G-A leaf: independent 红先证两跑 harness for WP-0.1 + WP-0.2.

Independent主体 evidence for FC1 (metering fields / phases.jsonl / legacy untouched)
and FC2 (rc vs four-value split: conflict -> UNDECIDABLE, BLOCKED never product FAIL).

The adapter under test (test_reports/_harness/test_entry_adapter.py) is READ-ONLY here:
this harness only invokes it as a subprocess and imports it for pure-function checks.
It never edits it.

Modes
  --mode green : positive assertions on real runs; prints CHECK <id> PASS per check,
                 then GREEN: ALL PASS + GREEN_TOTAL_WALL_S=<s>; exit 0.
  --mode red   : counterfactual assertions (must raise AssertionError) on the SAME
                 evidence; prints RED <id> CONFIRMED (...); exit 0 only if all confirmed.

Walls: code-level (poll + deadline, no unbounded wait). Per subprocess wait is bounded by
--case-timeout-s; whole round by --whole-timeout-s; no-progress 30s -> STALL.
Cleanup: only this harness' own Popen PID tree (taskkill /PID <pid> /T /F).
"""

from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(r"D:\eureka_agent")
ADAPTER = REPO / "test_reports" / "_harness" / "test_entry_adapter.py"
OUT_ROOT = REPO / "test_reports" / "f41" / "adapter"
RUNS_ROOT = OUT_ROOT / "runs"

LEGACY_PRIMARY = (
    REPO
    / "test_reports"
    / "f40_test_adapter"
    / "self_test"
    / "20261120T044744Z_30200"
    / "S1_fast_pass"
    / "evidence"
    / "01_python.exe"
    / "result.json"
)
LEGACY_FALLBACK_ROOT = REPO / "test_reports" / "f40_test_adapter" / "runs"

NEW_KEYS = ("phases", "run_id", "runbook_version", "adapter_status", "case_verdict", "verdict_conflict")
STAGES = ("preflight", "drive", "judge", "closeout")
STALL_S = 30.0

IS_WINDOWS = os.name == "nt"
CREATE_NO_WINDOW = 0x08000000 if IS_WINDOWS else 0
DEVNULL = subprocess.DEVNULL


# --------------------------------------------------------------------------- io

def utc_now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def utc_stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def ensure_dir(path):
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_json(path, obj):
    p = Path(path)
    ensure_dir(p.parent)
    tmp = p.with_name(p.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


class Tee:
    def __init__(self, log_path):
        self.path = Path(log_path)
        ensure_dir(self.path.parent)

    def log(self, msg):
        line = "%s %s" % (utc_now_iso(), msg)
        sys.stdout.write(line + "\n")
        sys.stdout.flush()
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line + "\n")


# ---------------------------------------------------------------- adapter util

def import_adapter():
    spec = importlib.util.spec_from_file_location("f40_test_entry_adapter", str(ADAPTER))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def kill_tree(pid, log):
    if pid is None:
        return
    try:
        if IS_WINDOWS:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/T", "/F"],
                stdin=DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW,
                timeout=15,
            )
        else:
            os.kill(pid, 9)
    except Exception as exc:  # noqa: BLE001
        log.log("kill_tree(%s) error: %s" % (pid, exc))


def run_bounded(argv, cwd, out_path, err_path, timeout_s, log, label):
    """Code-level wall: poll + deadline + 30s no-progress stall. Never unbounded wait."""
    ensure_dir(Path(out_path).parent)
    start = time.monotonic()
    with open(out_path, "wb") as out_f, open(err_path, "wb") as err_f:
        proc = subprocess.Popen(
            argv,
            cwd=cwd,
            stdin=DEVNULL,
            stdout=out_f,
            stderr=err_f,
            creationflags=CREATE_NO_WINDOW,
        )
        last_progress = start
        last_sizes = (0, 0)
        timed_out = False
        stalled = False
        rc = None
        while True:
            rc = proc.poll()
            if rc is not None:
                break
            now = time.monotonic()
            sizes = (Path(out_path).stat().st_size, Path(err_path).stat().st_size)
            if sizes != last_sizes:
                last_sizes = sizes
                last_progress = now
            if now - start > timeout_s:
                timed_out = True
                kill_tree(proc.pid, log)
                break
            if now - last_progress > STALL_S:
                stalled = True
                kill_tree(proc.pid, log)
                break
            time.sleep(0.05)
        if timed_out or stalled:
            try:
                kill_tree(proc.pid, log)
                proc.wait(timeout=10)
            except Exception:  # noqa: BLE001
                pass
        wall = round(time.monotonic() - start, 3)
        rc = proc.returncode
        rc = -1 if rc is None else rc
    log.log(
        "run %s rc=%s wall=%ss timed_out=%s stalled=%s"
        % (label, rc, wall, timed_out, stalled)
    )
    return {"rc": rc, "wall": wall, "timed_out": timed_out, "stalled": stalled}


def find_case_result(evidence_dir):
    hits = sorted(Path(evidence_dir).glob("*/result.json"))
    return hits[0] if hits else None


def run_adapter_case(label, script_name, script_src, case_timeout_s, run_dir, log, deadline):
    """One independent adapter invocation, one case."""
    remaining = deadline - time.monotonic()
    if remaining <= 5.0:
        raise RuntimeError("whole_deadline_exceeded_before_run:%s" % label)
    scripts_dir = ensure_dir(run_dir / "scripts")
    script_path = scripts_dir / script_name
    script_path.write_text(script_src, encoding="utf-8")
    case_dir = ensure_dir(run_dir / label)
    evidence = ensure_dir(case_dir / "evidence")
    out_path = case_dir / "adapter_stdout.log"
    err_path = case_dir / "adapter_stderr.log"
    whole_for_case = max(10.0, min(float(case_timeout_s), max(6.0, remaining - 2.0)))
    argv = [
        sys.executable,
        str(ADAPTER),
        "--script",
        str(script_path),
        "--case-timeout-s",
        str(float(case_timeout_s)),
        "--whole-timeout-s",
        str(whole_for_case),
        "--evidence-dir",
        str(evidence),
        "--no-window",
    ]
    log.log("adapter argv[%s]=%s" % (label, argv))
    proc_info = run_bounded(
        argv, str(REPO), out_path, err_path, float(case_timeout_s), log, label
    )
    result_path = find_case_result(evidence)
    result = None
    if result_path is not None:
        try:
            result = read_json(result_path)
        except Exception as exc:  # noqa: BLE001
            log.log("run %s result.json unreadable: %s" % (label, exc))
    return {
        "label": label,
        "argv": argv,
        "evidence": str(evidence),
        "result_path": None if result_path is None else str(result_path),
        "rc": proc_info["rc"],
        "adapter_wall": proc_info["wall"],
        "timed_out": proc_info["timed_out"],
        "stalled": proc_info["stalled"],
        "result": result,
    }


# ------------------------------------------------------------------- scripts

def script_pass(tag):
    payload = json.dumps({"tag": tag})
    return "\n".join(
        [
            "import os",
            "p = os.environ.get('TEST_WALL_PROGRESS_FILE')",
            "if p:",
            "    with open(p, 'a', encoding='utf-8') as f:",
            "        f.write('PROGRESS ' + %r + '\\n')" % payload,
            "print('ok %s')" % tag,
            "",
        ]
    )


SCRIPT_FC2A = (
    "import json, os, sys\n"
    "p = os.environ.get('TEST_WALL_CASE_RESULT_FILE')\n"
    "if p:\n"
    "    with open(p, 'w', encoding='utf-8') as f:\n"
    "        f.write(json.dumps({'status': 'BLOCKED'}))\n"
    "print('declared BLOCKED, exiting 0')\n"
    "sys.exit(0)\n"
)

SCRIPT_FC2B = (
    "import json, os, sys\n"
    "p = os.environ.get('TEST_WALL_CASE_RESULT_FILE')\n"
    "if p:\n"
    "    with open(p, 'w', encoding='utf-8') as f:\n"
    "        f.write(json.dumps({'status': 'BLOCKED'}))\n"
    "print('declared BLOCKED, exiting 1')\n"
    "sys.exit(1)\n"
)


# -------------------------------------------------------------- metering check

def parse_ts(value):
    text = str(value or "").strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    return datetime.datetime.fromisoformat(text)


def check_metering(result, problems):
    if not isinstance(result, dict):
        problems.append("result_not_object")
        return
    for key in NEW_KEYS:
        if key not in result:
            problems.append("missing_key:%s" % key)
    phases = result.get("phases")
    if not isinstance(phases, list):
        problems.append("phases_not_list")
    else:
        if len(phases) != 4:
            problems.append("phases_len:%d" % len(phases))
        stages = [p.get("stage") for p in phases if isinstance(p, dict)]
        if stages != list(STAGES):
            problems.append("phase_stage_order:%s" % (stages,))
        for idx, row in enumerate(phases):
            if not isinstance(row, dict):
                problems.append("phase_row_not_object:%d" % idx)
                continue
            missing = [k for k in ("stage", "ts", "status", "detail") if k not in row]
            if missing:
                problems.append("phase_row_missing:%d:%s" % (idx, ",".join(missing)))
    rv = result.get("runbook_version")
    if not isinstance(rv, str) or not rv.strip():
        problems.append("empty_runbook_version")
    if not isinstance(result.get("verdict_conflict"), bool):
        problems.append("verdict_conflict_not_bool")
    # phases.jsonl side
    jsonl_path = None
    evidence = result.get("evidence") or {}
    for cand in (result.get("phases_jsonl"), evidence.get("phases")):
        if cand and Path(str(cand)).is_file():
            jsonl_path = Path(str(cand))
            break
    if jsonl_path is None:
        problems.append("phases_jsonl_missing")
        return
    lines = [ln for ln in jsonl_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if len(lines) != 4:
        problems.append("phases_jsonl_lines:%d" % len(lines))
    for idx, line in enumerate(lines):
        try:
            row = json.loads(line)
        except Exception as exc:  # noqa: BLE001
            problems.append("phases_jsonl_parse:%d:%s" % (idx, type(exc).__name__))
            continue
        if not isinstance(row, dict):
            problems.append("phases_jsonl_not_object:%d" % idx)
            continue
        missing = [k for k in ("stage", "ts", "status", "detail") if k not in row]
        if missing:
            problems.append("phases_jsonl_missing:%d:%s" % (idx, ",".join(missing)))
            continue
        try:
            parse_ts(row.get("ts"))
        except Exception:  # noqa: BLE001
            problems.append("phases_jsonl_ts_unparsable:%d" % idx)


# ------------------------------------------------------------------ legacy

def find_legacy_result(log):
    if LEGACY_PRIMARY.is_file():
        return LEGACY_PRIMARY, "primary"
    candidates = []
    if LEGACY_FALLBACK_ROOT.exists():
        for path in LEGACY_FALLBACK_ROOT.glob("*/*/*/result.json"):
            try:
                data = read_json(path)
            except Exception:  # noqa: BLE001
                continue
            if isinstance(data, dict) and not any(k in data for k in NEW_KEYS):
                candidates.append((path.stat().st_mtime, path))
    if not candidates:
        return None, "missing"
    candidates.sort(key=lambda item: item[0])
    log.log("legacy primary missing; fallback=%s" % candidates[-1][1])
    return candidates[-1][1], "fallback"


# --------------------------------------------------------------------- main

def main(argv=None):
    parser = argparse.ArgumentParser(description="F41 G-A 红先证两跑 harness (WP-0.1 / WP-0.2)")
    parser.add_argument("--mode", choices=("green", "red"), required=True)
    parser.add_argument("--whole-timeout-s", type=float, default=300.0)
    parser.add_argument("--case-timeout-s", type=float, default=120.0)
    ns = parser.parse_args(argv)

    run_dir = ensure_dir(RUNS_ROOT / ("%s_%d" % (utc_stamp(), os.getpid())))
    log_name = "GREEN_verify.log" if ns.mode == "green" else "RED_verify.log"
    log = Tee(OUT_ROOT / log_name)
    log.log("=== verify_wp01_wp02 mode=%s run_dir=%s ===" % (ns.mode, run_dir))
    log.log("adapter=%s case_timeout_s=%s whole_timeout_s=%s" % (ADAPTER, ns.case_timeout_s, ns.whole_timeout_s))

    t_start = time.monotonic()
    deadline = t_start + float(ns.whole_timeout_s)

    adapter = import_adapter()

    avail = adapter.read_avail_mb()
    rss = adapter.self_rss_mb()
    log.log("resource gate before runs: avail_mb=%s rss_mb=%s" % (avail, rss))
    if avail is not None and avail < 6144.0:
        log.log("STOP resource_avail_low avail_mb=%s < 6144" % avail)
        return 1
    if rss is not None and rss > 1024.0:
        log.log("STOP adapter_rss_high rss_mb=%s > 1024" % rss)
        return 1

    runs = {}
    collection_error = None
    try:
        for idx, tag in enumerate(("a1", "a2", "a3"), start=1):
            label = "fc1_a%d" % idx
            runs[label] = run_adapter_case(
                label,
                "fc1_%s.py" % tag,
                script_pass("fc1-" + tag),
                ns.case_timeout_s,
                run_dir,
                log,
                deadline,
            )
        runs["fc2_a"] = run_adapter_case(
            "fc2_a", "fc2a_rc0_blocked.py", SCRIPT_FC2A, ns.case_timeout_s, run_dir, log, deadline
        )
        runs["fc2_b"] = run_adapter_case(
            "fc2_b", "fc2b_rc1_blocked.py", SCRIPT_FC2B, ns.case_timeout_s, run_dir, log, deadline
        )
    except Exception as exc:  # noqa: BLE001
        collection_error = "%s: %s" % (type(exc).__name__, exc)
        log.log("collection error: %s" % collection_error)

    total_wall = round(time.monotonic() - t_start, 3)

    if collection_error:
        log.log("STALL/UNDECIDABLE: collection incomplete -> %s" % collection_error)
        write_json(
            run_dir / "summary.json",
            {
                "mode": ns.mode,
                "started_at": utc_now_iso(),
                "total_wall_s": total_wall,
                "run_dir": str(run_dir),
                "collection_error": collection_error,
                "adapter_runs": {k: {kk: vv for kk, vv in v.items() if kk != "result"} for k, v in runs.items()},
                "checks": [],
            },
        )
        print("%s: UNDECIDABLE (collection_error: %s)" % (ns.mode.upper(), collection_error))
        return 1

    # ---- base evidence sanity (器械自检): abort as UNDECIDABLE, never as product red/green
    sanity_problems = []
    for label, info in runs.items():
        if info["result"] is None:
            sanity_problems.append("%s:no_result_json" % label)
    if sanity_problems:
        log.log("STALL/UNDECIDABLE: %s" % "; ".join(sanity_problems))
        write_json(
            run_dir / "summary.json",
            {
                "mode": ns.mode,
                "total_wall_s": total_wall,
                "run_dir": str(run_dir),
                "sanity_problems": sanity_problems,
                "adapter_runs": {k: {kk: vv for kk, vv in v.items() if kk != "result"} for k, v in runs.items()},
                "checks": [],
            },
        )
        print("%s: UNDECIDABLE (no case result.json)" % ns.mode.upper())
        return 1

    legacy_path, legacy_origin = find_legacy_result(log)
    legacy = None
    if legacy_path is not None:
        try:
            legacy = read_json(legacy_path)
        except Exception as exc:  # noqa: BLE001
            log.log("legacy result unreadable: %s" % exc)

    checks = []

    if ns.mode == "green":
        def check(cid, ok, detail):
            checks.append({"id": cid, "ok": bool(ok), "detail": detail, "wall_s": round(time.monotonic() - t_start, 3)})
            if ok:
                log.log("CHECK %s PASS" % cid)
            else:
                log.log("CHECK %s FAIL %s" % (cid, json.dumps(detail, ensure_ascii=False)))
            return bool(ok)

        for idx in (1, 2, 3):
            label = "fc1_a%d" % idx
            info = runs[label]
            problems = []
            check_metering(info["result"], problems)
            detail = {
                "rc": info["rc"],
                "status": (info["result"] or {}).get("status"),
                "wall_actual": (info["result"] or {}).get("wall_actual"),
                "run_id": (info["result"] or {}).get("run_id"),
                "runbook_version": (info["result"] or {}).get("runbook_version"),
                "problems": problems,
                "evidence": info["evidence"],
                "result_path": info["result_path"],
            }
            check("FC1-A.run%d" % idx, info["rc"] == 0 and not problems, detail)

        legacy_ok = False
        schema_ok = False
        legacy_detail = {
            "path": str(legacy_path) if legacy_path else None,
            "origin": legacy_origin,
            "keys_present": sorted(legacy.keys()) if isinstance(legacy, dict) else None,
        }
        if isinstance(legacy, dict):
            legacy_ok = all(k not in legacy for k in NEW_KEYS)
            try:
                schema_ok = adapter._validate_result_schema(legacy) == []
            except Exception as exc:  # noqa: BLE001
                legacy_detail["schema_error"] = "%s: %s" % (type(exc).__name__, exc)
        check("FC1-B.old_case_no_new_keys", legacy_ok, legacy_detail)
        check(
            "FC1-B.old_case_schema_still_valid",
            schema_ok,
            legacy_detail,
        )

        res_a = runs["fc2_a"]["result"]
        a_detail = {
            "exit_code": runs["fc2_a"]["rc"],
            "status": res_a.get("status"),
            "adapter_status": res_a.get("adapter_status"),
            "case_verdict": res_a.get("case_verdict"),
            "verdict_conflict": res_a.get("verdict_conflict"),
            "reason": res_a.get("reason"),
            "wall_actual": res_a.get("wall_actual"),
            "evidence": runs["fc2_a"]["evidence"],
        }
        a_ok = (
            runs["fc2_a"]["rc"] == 4
            and res_a.get("status") == "UNDECIDABLE"
            and res_a.get("adapter_status") == "PASS"
            and res_a.get("case_verdict") == "BLOCKED"
            and res_a.get("verdict_conflict") is True
            and "verdict_conflict" in str(res_a.get("reason") or "")
        )
        check("FC2-A.rc0_conflict", a_ok, a_detail)

        res_b = runs["fc2_b"]["result"]
        b_detail = {
            "exit_code": runs["fc2_b"]["rc"],
            "status": res_b.get("status"),
            "adapter_status": res_b.get("adapter_status"),
            "case_verdict": res_b.get("case_verdict"),
            "verdict_conflict": res_b.get("verdict_conflict"),
            "reason": res_b.get("reason"),
            "wall_actual": res_b.get("wall_actual"),
            "evidence": runs["fc2_b"]["evidence"],
        }
        b_ok = (
            runs["fc2_b"]["rc"] == 1
            and res_b.get("status") == "BLOCKED"
            and res_b.get("adapter_status") == "FAIL"
            and res_b.get("verdict_conflict") is False
        )
        check("FC2-B.blocked_not_product_fail", b_ok, b_detail)

        overlay_a = adapter.evidence_write_overlay("PASS", ["time_wall.json"])
        overlay_b = adapter.evidence_write_overlay("BLOCKED", [])
        check(
            "U7.overlay_time_wall",
            overlay_a == ("UNDECIDABLE", "evidence_write_failed:time_wall.json"),
            {"got": list(overlay_a)},
        )
        check("U7.overlay_no_failure", overlay_b == ("BLOCKED", ""), {"got": list(overlay_b)})

        failed = [c for c in checks if not c["ok"]]
        summary = {
            "mode": "green",
            "run_dir": str(run_dir),
            "finished_at": utc_now_iso(),
            "total_wall_s": total_wall,
            "adapter_runs": {
                k: {
                    "rc": v["rc"],
                    "adapter_wall_s": v["adapter_wall"],
                    "evidence": v["evidence"],
                    "result_path": v["result_path"],
                    "run_id": (v["result"] or {}).get("run_id"),
                    "status": (v["result"] or {}).get("status"),
                    "wall_actual": (v["result"] or {}).get("wall_actual"),
                    "runbook_version": (v["result"] or {}).get("runbook_version"),
                }
                for k, v in runs.items()
            },
            "legacy": {"path": str(legacy_path) if legacy_path else None, "origin": legacy_origin},
            "checks": checks,
            "failed": [c["id"] for c in failed],
        }
        write_json(run_dir / "summary.json", summary)
        log.log("GREEN_TOTAL_WALL_S=%s run_dir=%s" % (total_wall, run_dir))
        if failed:
            log.log("GREEN: NOT ALL PASS failed=%s" % ",".join(c["id"] for c in failed))
            print("GREEN: NOT ALL PASS")
            return 1
        log.log("GREEN: ALL PASS checks=%d" % len(checks))
        print("GREEN: ALL PASS")
        return 0

    # ------------------------------------------------------------- red mode
    def guard_ok(cid, cond, why):
        if not cond:
            log.log("RED %s UNDECIDABLE (%s)" % (cid, why))
            checks.append({"id": cid, "confirmed": None, "reason": "base_evidence_missing:%s" % why})
            return False
        return True

    def expect_assertion(cid, fn, detail):
        try:
            fn()
        except AssertionError as exc:
            msg = str(exc) or "assertion_failed"
            checks.append({"id": cid, "confirmed": True, "detail": detail, "assertion": msg})
            log.log("RED %s CONFIRMED (AssertionError: %s)" % (cid, msg))
            return True
        except Exception as exc:  # noqa: BLE001
            checks.append({"id": cid, "confirmed": False, "detail": detail, "error": repr(exc)})
            log.log("RED %s NOT CONFIRMED (unexpected %s: %s)" % (cid, type(exc).__name__, exc))
            print("RED: NOT CONFIRMED %s" % cid)
            return False
        checks.append({"id": cid, "confirmed": False, "detail": detail})
        log.log("RED %s NOT CONFIRMED (counterfactual assertion passed)" % cid)
        print("RED: NOT CONFIRMED %s" % cid)
        return False

    all_confirmed = True

    # FC1-A: phases length is 4 -> asserting 3 must fail
    info1 = runs["fc1_a1"]
    phases1 = (info1["result"] or {}).get("phases") or []
    if guard_ok("FC1-A", isinstance(phases1, list) and len(phases1) == 4, "phases_len=%s" % len(phases1)):
        def _fc1a():
            assert len(phases1) == 3, "counterfactual_phases_len_is_not_3 (actual=%d)" % len(phases1)

        all_confirmed &= expect_assertion("FC1-A", _fc1a, {"actual_phases_len": len(phases1)})
    else:
        all_confirmed = False

    # FC1-B: legacy has no new keys -> asserting it has 'phases' must fail
    if guard_ok(
        "FC1-B",
        isinstance(legacy, dict) and all(k not in legacy for k in NEW_KEYS),
        "legacy=%s" % (legacy_path,),
    ):
        def _fc1b():
            assert "phases" in legacy, "counterfactual_legacy_has_metering_key (legacy has no F41 keys)"

        all_confirmed &= expect_assertion("FC1-B", _fc1b, {"legacy": str(legacy_path)})
    else:
        all_confirmed = False

    # FC2-A: adapter_status is PASS -> asserting FAIL must fail
    res_a = (runs["fc2_a"]["result"] or {})
    if guard_ok(
        "FC2-A",
        res_a.get("adapter_status") == "PASS" and res_a.get("verdict_conflict") is True,
        "adapter_status=%s" % res_a.get("adapter_status"),
    ):
        def _fc2a():
            assert res_a.get("adapter_status") == "FAIL", "counterfactual_adapter_status_is_not_FAIL (actual=PASS)"

        all_confirmed &= expect_assertion(
            "FC2-A",
            _fc2a,
            {
                "rc": runs["fc2_a"]["rc"],
                "status": res_a.get("status"),
                "adapter_status": res_a.get("adapter_status"),
                "case_verdict": res_a.get("case_verdict"),
                "verdict_conflict": res_a.get("verdict_conflict"),
                "reason": res_a.get("reason"),
            },
        )
    else:
        all_confirmed = False

    # FC2-B: status is BLOCKED -> asserting product FAIL must fail
    res_b = (runs["fc2_b"]["result"] or {})
    if guard_ok(
        "FC2-B",
        res_b.get("status") == "BLOCKED" and res_b.get("adapter_status") == "FAIL",
        "status=%s adapter_status=%s" % (res_b.get("status"), res_b.get("adapter_status")),
    ):
        def _fc2b():
            assert res_b.get("status") == "FAIL", "counterfactual_blocked_is_not_product_fail (actual=BLOCKED)"

        all_confirmed &= expect_assertion(
            "FC2-B",
            _fc2b,
            {
                "rc": runs["fc2_b"]["rc"],
                "status": res_b.get("status"),
                "adapter_status": res_b.get("adapter_status"),
                "case_verdict": res_b.get("case_verdict"),
                "verdict_conflict": res_b.get("verdict_conflict"),
                "reason": res_b.get("reason"),
            },
        )
    else:
        all_confirmed = False

    # U7: failed core write overlays to UNDECIDABLE -> asserting unchanged PASS must fail
    got_overlay = adapter.evidence_write_overlay("PASS", ["time_wall.json"])
    if guard_ok(
        "U7",
        got_overlay == ("UNDECIDABLE", "evidence_write_failed:time_wall.json"),
        "overlay=%s" % (list(got_overlay),),
    ):
        def _u7():
            assert adapter.evidence_write_overlay("PASS", ["time_wall.json"]) == ("PASS", ""), (
                "counterfactual_overlay_keeps_PASS (actual=UNDECIDABLE)"
            )

        all_confirmed &= expect_assertion("U7", _u7, {"actual": list(got_overlay)})
    else:
        all_confirmed = False

    total_wall = round(time.monotonic() - t_start, 3)
    summary = {
        "mode": "red",
        "run_dir": str(run_dir),
        "finished_at": utc_now_iso(),
        "total_wall_s": total_wall,
        "adapter_runs": {
            k: {
                "rc": v["rc"],
                "adapter_wall_s": v["adapter_wall"],
                "evidence": v["evidence"],
                "result_path": v["result_path"],
                "status": (v["result"] or {}).get("status"),
                "wall_actual": (v["result"] or {}).get("wall_actual"),
            }
            for k, v in runs.items()
        },
        "legacy": {"path": str(legacy_path) if legacy_path else None, "origin": legacy_origin},
        "checks": checks,
        "confirmed": sum(1 for c in checks if c.get("confirmed") is True),
        "undecidable": [c["id"] for c in checks if c.get("confirmed") is None],
    }
    write_json(run_dir / "summary.json", summary)
    log.log("RED_TOTAL_WALL_S=%s confirmed=%d run_dir=%s" % (total_wall, summary["confirmed"], run_dir))
    if not all_confirmed:
        log.log("RED: NOT ALL CONFIRMED")
        return 1
    log.log("RED: ALL CONFIRMED")
    print("RED: ALL CONFIRMED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
