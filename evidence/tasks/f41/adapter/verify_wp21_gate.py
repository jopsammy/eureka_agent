#!/usr/bin/env python
"""F41 WP-2.1 independent gate verification (G-A leaf deliverable).

Invokes the real adapter (``test_reports/_harness/test_entry_adapter.py``) as an
independent child process and machine-checks the ``--mdlt-gate`` contract
(G1-G7), then proves each check can go red (counterfactual assertions must raise
``AssertionError``).

Usage:
    python verify_wp21_gate.py --mode green
    python verify_wp21_gate.py --mode red

Never modifies the adapter or README. Evidence is written to a run-scoped
directory under ``runs_gate/<utc>_<pid>/``; fixed-name summary logs are
``GREEN_gate.log`` / ``RED_gate.log`` next to this file.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

REPO = Path(r"D:\eureka_agent")
ADAPTER = REPO / "test_reports" / "_harness" / "test_entry_adapter.py"
RECIPES = REPO / ".opencode" / "skills" / "mdlt-machinery" / "references" / "recipes.yaml"
RUNBOOK = REPO / ".opencode" / "skills" / "mdlt-machinery" / "references" / "runbook.md"
OUT_ROOT = REPO / "test_reports" / "f41" / "adapter"
RUNS_ROOT = OUT_ROOT / "runs_gate"

IS_WINDOWS = os.name == "nt"
CREATE_NO_WINDOW = 0x08000000 if IS_WINDOWS else 0
DEVNULL = subprocess.DEVNULL

CASE_TIMEOUT_S = 10.0
WHOLE_TIMEOUT_S = 60.0
STALL_S = 30.0
SUB_WALL_S = 120.0
WHOLE_DEADLINE_S = 280.0
AVAIL_FLOOR_MB = 6144.0
RSS_LIMIT_MB = 1024.0


class Stop(Exception):
    pass


class Logger:
    def __init__(self):
        self.lines = []

    def log(self, msg):
        line = "%s %s" % (utc_now_iso(), msg)
        self.lines.append(line)
        print(line, flush=True)

    def dump(self, path):
        Path(path).write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def utc_now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def ensure_dir(path):
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_json(path, obj):
    ensure_dir(Path(path).parent)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def file_size(path):
    try:
        return Path(path).stat().st_size
    except Exception:
        return -1


def import_adapter():
    spec = importlib.util.spec_from_file_location("f40_test_entry_adapter", str(ADAPTER))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def registry_entry():
    mod = import_adapter()
    index, problems = mod.load_recipes_index()
    if problems or not index:
        raise Stop("recipes_registry_unusable:%s" % (problems or "empty"))
    recipe_id = sorted(index.keys())[0]
    version = (index.get(recipe_id) or {}).get("version")
    if not isinstance(version, str) or not version:
        raise Stop("recipes_registry_version_missing:%s" % recipe_id)
    return recipe_id, version


def avail_mb():
    try:
        return import_adapter().read_avail_mb()
    except Exception:
        return None


def self_rss_mb():
    try:
        import psutil

        return psutil.Process(os.getpid()).memory_info().rss / (1024.0 * 1024.0)
    except Exception:
        return None


def resource_gate(tag):
    avail = avail_mb()
    if avail is None:
        return {"avail_mb": None, "ok": None}
    ok = avail >= AVAIL_FLOOR_MB
    if not ok:
        raise Stop("resource_gate_avail_low:%s:%.1fMB<%dMB" % (tag, avail, AVAIL_FLOOR_MB))
    return {"avail_mb": round(avail, 1), "ok": True}


def kill_tree(pid, logger):
    if pid is None:
        return
    try:
        if IS_WINDOWS:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/T", "/F"],
                stdin=DEVNULL,
                stdout=DEVNULL,
                stderr=DEVNULL,
                creationflags=CREATE_NO_WINDOW,
                timeout=15,
            )
        else:
            os.kill(pid, 9)
    except Exception as exc:
        logger.log("kill_tree(%s) error: %s" % (pid, exc))


def run_bounded(argv, cwd, out_path, err_path, timeout_s, logger, label):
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
        try:
            while True:
                if proc.poll() is not None:
                    break
                now = time.monotonic()
                sizes = (file_size(out_path), file_size(err_path))
                if sizes != last_sizes:
                    last_sizes = sizes
                    last_progress = now
                if now - start > timeout_s:
                    timed_out = True
                    kill_tree(proc.pid, logger)
                    break
                if now - last_progress > STALL_S:
                    stalled = True
                    kill_tree(proc.pid, logger)
                    break
                time.sleep(0.05)
        finally:
            if timed_out or stalled:
                kill_tree(proc.pid, logger)
                try:
                    proc.wait(timeout=10)
                except Exception:
                    pass
        wall = round(time.monotonic() - start, 3)
        rc = proc.returncode
        rc = -1 if rc is None else rc
    logger.log(
        "run %s rc=%s wall=%ss timed_out=%s stalled=%s" % (label, rc, wall, timed_out, stalled)
    )
    return {"rc": rc, "wall": wall, "timed_out": timed_out, "stalled": stalled}


def phase_block():
    return {"steps": ["one step"], "evidence": ["result.json"], "pass_criteria": ["ok == true"]}


def manifest_doc(recipe_id, version):
    return {
        "manifest": {
            "recipe_id": recipe_id,
            "version": version,
            "applies_to": "F41 WP-2.1 independent structural gate verification",
            "phases": {name: phase_block() for name in ("P0", "P1", "P2", "P3")},
            "evidence": {"result.json": {"phase": "P2", "purpose": "gate verification"}},
        }
    }


def build_specs(run_dir):
    recipe_id, version = registry_entry()
    scripts_dir = ensure_dir(run_dir / "scripts")
    quick = scripts_dir / "quick_ok.py"
    quick.write_text("print('quick-ok')\n", encoding="utf-8")
    fixtures = ensure_dir(run_dir / "fixtures")

    valid_obj = manifest_doc(recipe_id, version)
    valid_path = fixtures / "valid_manifest.json"
    write_json(valid_path, valid_obj)

    unknown_obj = manifest_doc("zz_not_registered_recipe_zz", version)
    unknown_path = fixtures / "unknown_recipe_manifest.json"
    write_json(unknown_path, unknown_obj)

    missing_obj = manifest_doc(recipe_id, version)
    del missing_obj["manifest"]["phases"]["P2"]
    missing_path = fixtures / "missing_p2_manifest.json"
    write_json(missing_path, missing_obj)

    ghost_obj = manifest_doc(recipe_id, version)
    ghost_obj["manifest"]["phases"]["P0"]["evidence"] = ["result.json", "ghost.json"]
    ghost_path = fixtures / "ghost_evidence_manifest.json"
    write_json(ghost_path, ghost_obj)

    base = [
        "--script",
        str(quick),
        "--case-timeout-s",
        str(CASE_TIMEOUT_S),
        "--whole-timeout-s",
        str(WHOLE_TIMEOUT_S),
        "--stall-s",
        "10",
    ]
    specs = {
        "G1": {"tail": base + ["--mdlt-gate", "hard"], "manifest": None, "kind": "hard_no_manifest"},
        "G2": {"tail": base + ["--mdlt-gate", "hard", "--manifest", str(unknown_path)],
               "manifest": "unknown", "kind": "hard_unknown_recipe"},
        "G3": {"tail": base + ["--mdlt-gate", "hard", "--manifest", str(missing_path)],
               "manifest": "missing_p2", "kind": "hard_missing_phase"},
        "G4": {"tail": base + ["--mdlt-gate", "hard", "--manifest", str(ghost_path)],
               "manifest": "ghost", "kind": "hard_undefined_evidence"},
        "G5": {"tail": base + ["--mdlt-gate", "warn", "--manifest", str(missing_path)],
               "manifest": "missing_p2", "kind": "warn_invalid_manifest"},
        "G6": {"tail": base + ["--mdlt-gate", "hard", "--manifest", str(RUNBOOK)],
               "manifest": "runbook", "kind": "hard_valid_manifest"},
        "G7": {"tail": base + ["--mdlt-gate", "off", "--manifest", str(missing_path)],
               "manifest": "missing_p2", "kind": "off_invalid_manifest"},
    }
    meta = {
        "recipe_id": recipe_id,
        "recipe_version": version,
        "adapter": str(ADAPTER),
        "adapter_sha256": hashlib.sha256(ADAPTER.read_bytes()).hexdigest(),
        "adapter_mtime": datetime.datetime.fromtimestamp(ADAPTER.stat().st_mtime).isoformat(timespec="seconds"),
        "fixtures": {
            "valid": str(valid_path),
            "unknown": str(unknown_path),
            "missing_p2": str(missing_path),
            "ghost": str(ghost_path),
            "runbook": str(RUNBOOK),
        },
        "quick_script": str(quick),
    }
    return specs, meta


def find_case_dir(evidence_root):
    hits = sorted(Path(evidence_root).glob("*/result.json"))
    return hits[0].parent if hits else None


def collect_case(gid, spec, run_dir, logger, deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 10.0:
        raise Stop("whole_deadline_exceeded_before_%s" % gid)
    case_root = ensure_dir(run_dir / gid)
    evidence = ensure_dir(case_root / "evidence")
    out_path = case_root / "adapter_stdout.log"
    err_path = case_root / "adapter_stderr.log"
    argv = [sys.executable, str(ADAPTER)] + list(spec["tail"]) + [
        "--evidence-dir",
        str(evidence),
        "--no-window",
    ]
    logger.log("adapter argv[%s]=%s" % (gid, argv))
    wall_budget = min(SUB_WALL_S, max(10.0, remaining - 5.0))
    proc = run_bounded(argv, str(REPO), out_path, err_path, wall_budget, logger, gid)
    case_dir = find_case_dir(evidence)
    facts = {
        "id": gid,
        "kind": spec["kind"],
        "rc": proc["rc"],
        "timed_out": proc["timed_out"],
        "stalled": proc["stalled"],
        "wall_s": proc["wall"],
        "evidence_dir": str(evidence),
        "case_dir": None if case_dir is None else str(case_dir),
        "status": None,
        "reason": None,
        "wall_trigger": None,
        "pid": None,
        "stdout_size": None,
        "manifest_present": False,
        "manifest_ok": None,
        "manifest_reason": None,
        "manifest_problems": [],
        "summary_mdlt_gate": None,
        "result_path": None,
    }
    if case_dir is not None:
        result_path = case_dir / "result.json"
        facts["result_path"] = str(result_path)
        try:
            result = read_json(result_path)
        except Exception as exc:
            facts["parse_error"] = "result:%s" % exc
            result = {}
        facts["status"] = result.get("status")
        facts["reason"] = result.get("reason")
        facts["wall_trigger"] = result.get("wall_trigger")
        try:
            facts["pid"] = read_json(case_dir / "cmd.json").get("pid")
        except Exception:
            facts["pid"] = None
        facts["stdout_size"] = file_size(case_dir / "stdout.log")
        mv_path = case_dir / "manifest_validation.json"
        facts["manifest_present"] = mv_path.exists()
        if facts["manifest_present"]:
            try:
                mv = read_json(mv_path)
                facts["manifest_ok"] = mv.get("ok")
                facts["manifest_reason"] = mv.get("reason")
                facts["manifest_problems"] = list(mv.get("problems") or [])
            except Exception as exc:
                facts["manifest_parse_error"] = str(exc)
    try:
        summary = read_json(evidence / "summary.json")
        facts["summary_mdlt_gate"] = summary.get("mdlt_gate")
        facts["summary_exit_code"] = summary.get("exit_code")
    except Exception:
        facts["summary_mdlt_gate"] = None
    return facts


def problems_for(gid, f):
    p = []
    if f.get("timed_out"):
        p.append("adapter_timed_out")
    if f.get("stalled"):
        p.append("adapter_stalled")
    if f.get("parse_error"):
        p.append(f["parse_error"])
    if gid == "G1":
        if f["rc"] != 2:
            p.append("rc=%s!=2" % f["rc"])
        if f["status"] != "BLOCKED":
            p.append("status=%s!=BLOCKED" % f["status"])
        if not str(f["reason"] or "").startswith("manifest_missing"):
            p.append("reason=%s!^manifest_missing" % f["reason"])
        if f["wall_trigger"] != "preflight":
            p.append("wall_trigger=%s!=preflight" % f["wall_trigger"])
        if f["pid"] is not None:
            p.append("spawned_pid=%s" % f["pid"])
        if f["stdout_size"] != 0:
            p.append("stdout_size=%s!=0" % f["stdout_size"])
        if f["manifest_ok"] is not False:
            p.append("manifest_ok=%s!=False" % f["manifest_ok"])
    elif gid == "G2":
        if f["rc"] != 2:
            p.append("rc=%s!=2" % f["rc"])
        if f["status"] != "BLOCKED":
            p.append("status=%s!=BLOCKED" % f["status"])
        if not str(f["reason"] or "").startswith("recipe_unknown"):
            p.append("reason=%s!^recipe_unknown" % f["reason"])
        if f["wall_trigger"] != "preflight":
            p.append("wall_trigger=%s!=preflight" % f["wall_trigger"])
        if f["pid"] is not None:
            p.append("spawned_pid=%s" % f["pid"])
    elif gid == "G3":
        if f["rc"] != 2:
            p.append("rc=%s!=2" % f["rc"])
        if f["status"] != "BLOCKED":
            p.append("status=%s!=BLOCKED" % f["status"])
        if not str(f["reason"] or "").startswith("manifest_invalid"):
            p.append("reason=%s!^manifest_invalid" % f["reason"])
        if f["pid"] is not None:
            p.append("spawned_pid=%s" % f["pid"])
    elif gid == "G4":
        if f["rc"] != 2:
            p.append("rc=%s!=2" % f["rc"])
        if f["status"] != "BLOCKED":
            p.append("status=%s!=BLOCKED" % f["status"])
        if not str(f["reason"] or "").startswith("manifest_invalid"):
            p.append("reason=%s!^manifest_invalid" % f["reason"])
        if not any("evidence_undefined" in str(x) for x in f["manifest_problems"]):
            p.append("problems_missing_evidence_undefined=%s" % (f["manifest_problems"],))
    elif gid == "G5":
        if f["rc"] != 0:
            p.append("rc=%s!=0" % f["rc"])
        if f["status"] != "PASS":
            p.append("status=%s!=PASS" % f["status"])
        if f["manifest_present"] is not True:
            p.append("manifest_validation_missing")
        if f["manifest_ok"] is not False:
            p.append("manifest_ok=%s!=False" % f["manifest_ok"])
        if not f["manifest_problems"]:
            p.append("manifest_problems_empty")
        if f["summary_mdlt_gate"] != "warn":
            p.append("summary_mdlt_gate=%s!=warn" % f["summary_mdlt_gate"])
        if f["pid"] is None:
            p.append("pid_is_null_despite_pass")
    elif gid == "G6":
        if f["rc"] != 0:
            p.append("rc=%s!=0" % f["rc"])
        if f["status"] != "PASS":
            p.append("status=%s!=PASS" % f["status"])
        if f["manifest_present"] is not True:
            p.append("manifest_validation_missing")
        if f["manifest_ok"] is not True:
            p.append("manifest_ok=%s!=True" % f["manifest_ok"])
        if f["pid"] is None:
            p.append("pid_is_null_despite_pass")
    elif gid == "G7":
        if f["rc"] != 0:
            p.append("rc=%s!=0" % f["rc"])
        if f["status"] != "PASS":
            p.append("status=%s!=PASS" % f["status"])
        if f["manifest_present"] is not False:
            p.append("manifest_validation_written_under_off")
        if f["summary_mdlt_gate"] != "off":
            p.append("summary_mdlt_gate=%s!=off" % f["summary_mdlt_gate"])
    return p


def unique_run_dir(kind):
    base = "%s_%d" % (utc_stamp(), os.getpid())
    stamp = "%s_%s" % (base, kind)
    candidate = RUNS_ROOT / stamp
    counter = 1
    while candidate.exists():
        candidate = RUNS_ROOT / ("%s_%d" % (stamp, counter))
        counter += 1
    return ensure_dir(candidate)


def green_mode(logger):
    started = time.monotonic()
    overall = None
    run_dir = unique_run_dir("green")
    logger.log("mode=green run_dir=%s" % run_dir)
    logger.log("resource_before=%s" % (resource_gate("start"),))
    deadline = started + WHOLE_DEADLINE_S
    specs, meta = build_specs(run_dir)
    logger.log("registry recipe_id=%s version=%s" % (meta["recipe_id"], meta["recipe_version"]))
    all_facts = {}
    failures = []
    for gid in ("G1", "G2", "G3", "G4", "G5", "G6", "G7"):
        resource_gate(gid)
        facts = collect_case(gid, specs[gid], run_dir, logger, deadline)
        all_facts[gid] = facts
        problems = problems_for(gid, facts)
        if problems:
            failures.append({"id": gid, "problems": problems})
            print("CHECK %s FAIL: %s" % (gid, "; ".join(problems)), flush=True)
            logger.log("CHECK %s FAIL: %s" % (gid, "; ".join(problems)))
        else:
            print(
                "CHECK %s PASS (rc=%s status=%s reason=%s ok=%s)"
                % (gid, facts["rc"], facts["status"], facts["reason"], facts["manifest_ok"]),
                flush=True,
            )
            logger.log(
                "CHECK %s PASS rc=%s status=%s reason=%s wall_trigger=%s manifest_ok=%s"
                % (gid, facts["rc"], facts["status"], facts["reason"],
                   facts["wall_trigger"], facts["manifest_ok"])
            )
        rss = self_rss_mb()
        if rss is not None and rss > RSS_LIMIT_MB:
            raise Stop("resource_rss_high:%.1fMB>%.0fMB" % (rss, RSS_LIMIT_MB))
        overall = time.monotonic() - started
        if overall > WHOLE_DEADLINE_S:
            raise Stop("whole_deadline_exceeded_after_%s" % gid)
    total = round(time.monotonic() - started, 3)
    write_json(run_dir / "facts.json", all_facts)
    write_json(run_dir / "meta.json", meta)
    write_json(
        run_dir / "summary.json",
        {
            "mode": "green",
            "run_dir": str(run_dir),
            "total_wall_s": total,
            "checks": {gid: {"ok": not problems_for(gid, all_facts[gid]),
                             "problems": problems_for(gid, all_facts[gid])} for gid in all_facts},
            "failures": failures,
            "rss_mb": None if self_rss_mb() is None else round(self_rss_mb(), 1),
        },
    )
    if failures:
        logger.log("GREEN: FAILED")
        logger.dump(OUT_ROOT / "GREEN_gate.log")
        print("GREEN_TOTAL_WALL_S=%s" % total, flush=True)
        return 1
    logger.log("GREEN: ALL PASS")
    logger.dump(OUT_ROOT / "GREEN_gate.log")
    print("GREEN: ALL PASS", flush=True)
    print("GREEN_TOTAL_WALL_S=%s" % total, flush=True)
    print("GREEN_RUN_DIR=%s" % run_dir, flush=True)
    return 0


def red_mode(logger):
    started = time.monotonic()
    run_dir = unique_run_dir("red")
    logger.log("mode=red run_dir=%s" % run_dir)
    logger.log("resource_before=%s" % (resource_gate("start"),))
    deadline = started + WHOLE_DEADLINE_S
    specs, meta = build_specs(run_dir)
    needed = ("G1", "G2", "G3", "G4", "G5", "G6", "G7")
    facts = {}
    for gid in needed:
        resource_gate(gid)
        facts[gid] = collect_case(gid, specs[gid], run_dir, logger, deadline)
        rss = self_rss_mb()
        if rss is not None and rss > RSS_LIMIT_MB:
            raise Stop("resource_rss_high:%.1fMB>%.0fMB" % (rss, RSS_LIMIT_MB))

    checks = []

    def expect_assertion(cid, fn, label):
        try:
            fn()
        except AssertionError as exc:
            checks.append({"id": cid, "confirmed": True, "assertion": str(exc)})
            logger.log("RED %s CONFIRMED (AssertionError: %s)" % (cid, exc))
            print("RED %s CONFIRMED (%s)" % (cid, exc), flush=True)
            return True
        except Exception as exc:
            checks.append({"id": cid, "confirmed": None, "error": repr(exc)})
            logger.log("RED %s NOT CONFIRMED (unexpected %s: %s)" % (cid, type(exc).__name__, exc))
            print("RED: NOT CONFIRMED %s" % cid, flush=True)
            return False
        checks.append({"id": cid, "confirmed": False, "label": label})
        logger.log("RED %s NOT CONFIRMED (counterfactual assertion passed)" % cid)
        print("RED: NOT CONFIRMED %s" % cid, flush=True)
        return False

    def r1():
        assert facts["G1"]["rc"] == 0, (
            "counterfactual rc==0 for hard+no-manifest held; observed rc=%s" % facts["G1"]["rc"]
        )

    def r2():
        assert facts["G2"]["status"] == "FAIL", (
            "counterfactual status==FAIL held; observed status=%s (product FAIL must not be "
            "written for a BLOCKED gate case)" % facts["G2"]["status"]
        )

    def r3():
        assert facts["G1"]["reason"] == "manifest_invalid", (
            "counterfactual reason==manifest_invalid held; observed reason=%s"
            % facts["G1"]["reason"]
        )

    def r4():
        assert facts["G5"]["rc"] != 0 or facts["G5"]["status"] == "BLOCKED", (
            "counterfactual 'warn blocks' held; observed rc=%s status=%s"
            % (facts["G5"]["rc"], facts["G5"]["status"])
        )

    def r5():
        assert facts["G6"]["status"] == "BLOCKED" or facts["G6"]["rc"] != 0, (
            "counterfactual 'hard+valid manifest blocks' held; observed rc=%s status=%s"
            % (facts["G6"]["rc"], facts["G6"]["status"])
        )

    def r6():
        assert facts["G7"]["manifest_present"] is True, (
            "counterfactual 'off writes manifest_validation.json' held; observed present=%s"
            % facts["G7"]["manifest_present"]
        )

    def r7():
        joined = " ".join(str(x) for x in facts["G4"]["manifest_problems"])
        assert "evidence_undefined" not in joined, (
            "counterfactual 'G4 problems omit evidence_undefined' held; observed problems=%s"
            % joined
        )

    def r8():
        assert facts["G3"]["rc"] == 0, (
            "counterfactual 'G3 missing-P2 accepted' held; observed rc=%s reason=%s"
            % (facts["G3"]["rc"], facts["G3"].get("reason"))
        )

    ok = True
    ok &= expect_assertion("R1_G1_rc_zero", r1, "G1 rc == 0")
    ok &= expect_assertion("R2_G2_status_FAIL", r2, "G2 status == FAIL")
    ok &= expect_assertion("R3_G1_reason_invalid", r3, "G1 reason == manifest_invalid")
    ok &= expect_assertion("R4_G5_warn_blocks", r4, "G5 warn blocks")
    ok &= expect_assertion("R5_G6_valid_blocks", r5, "G6 hard+valid blocks")
    ok &= expect_assertion("R6_G7_off_writes_report", r6, "G7 off writes manifest_validation.json")
    ok &= expect_assertion("R7_G4_no_undefined", r7, "G4 problems omit evidence_undefined")
    ok &= expect_assertion("R8_G3_missing_p2_accepted", r8, "G3 missing-P2 accepted")

    total = round(time.monotonic() - started, 3)
    write_json(run_dir / "facts.json", facts)
    write_json(run_dir / "meta.json", meta)
    confirmed = sum(1 for c in checks if c.get("confirmed") is True)
    write_json(
        run_dir / "summary.json",
        {
            "mode": "red",
            "run_dir": str(run_dir),
            "total_wall_s": total,
            "checks": checks,
            "confirmed": confirmed,
            "total": len(checks),
            "rss_mb": None if self_rss_mb() is None else round(self_rss_mb(), 1),
        },
    )
    logger.log("RED_TOTAL_WALL_S=%s confirmed=%d/%d run_dir=%s"
               % (total, confirmed, len(checks), run_dir))
    if not ok or confirmed != len(checks):
        logger.log("RED: NOT ALL CONFIRMED")
        logger.dump(OUT_ROOT / "RED_gate.log")
        print("RED_TOTAL_WALL_S=%s" % total, flush=True)
        return 1
    logger.log("RED: ALL CONFIRMED")
    logger.dump(OUT_ROOT / "RED_gate.log")
    print("RED: ALL CONFIRMED", flush=True)
    print("RED_TOTAL_WALL_S=%s" % total, flush=True)
    print("RED_RUN_DIR=%s" % run_dir, flush=True)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="F41 WP-2.1 independent gate verification")
    parser.add_argument("--mode", choices=("green", "red"), required=True)
    ns = parser.parse_args(argv)
    logger = Logger()
    try:
        if ns.mode == "green":
            return green_mode(logger)
        return red_mode(logger)
    except Stop as exc:
        logger.log("STOP: %s" % exc)
        print("BLOCKED: %s" % exc, flush=True)
        return 2
    except KeyboardInterrupt:
        logger.log("interrupted")
        return 130


if __name__ == "__main__":
    sys.exit(main())
