# -*- coding: utf-8 -*-
"""F24-SHARD static verifier (8 classes, no dev / no live / no injection).

Runs only static checks:
  1. py_compile of every new artifact;
  2. shard plan schema (16 entries, modes, phases, wall <=120s);
  3. staged/bounded patched-source anchors + compile for every shard phase;
  4. state persistence / resume round-trip;
  5. new probes' built-in RED/GREEN self-check (E12/E13/E15);
  6. case override fail-closed matrix (23333 / legacy .trae / agent_id / SI bridge);
  7. CLI / parameter surface (dry-run, unknown case, not_shardable, probe default);
  8. forbidden write surface / effective baseline endpoints in new scripts.

Result is written to `test_reports/f24gb/f24_shard_static/static_verify.json`
and the console log to `static_verify.log`.

Exit 0 iff all 8 classes pass. This is a *static* verdict: it says the build is
executable and fail-closed, not that any product case passed.
"""
from __future__ import annotations

import importlib.util
import json
import os
import py_compile
import subprocess
import sys
import tempfile
import time
import traceback

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "f24gb", "f24_shard_static")
LIVE = os.path.join(ROOT, "test_reports", "f24gb", "channelB", "live")
EDGE = os.path.join(ROOT, "test_reports", "f24gb", "channelB", "edge")
for _p in (ROOT, os.path.join(ROOT, "test_reports"),
           os.path.join(ROOT, "test_reports", "f24gb", "live_window"), LIVE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

ARTIFACTS = [
    os.path.join(LIVE, "run_long_shard_offset.py"),
    os.path.join(LIVE, "case_override_v2.py"),
    os.path.join(EDGE, "b05_e12_big_file_probe.py"),
    os.path.join(EDGE, "b05_e13_ledger_burst_probe.py"),
    os.path.join(EDGE, "b05_e15_disposition_probe.py"),
    os.path.join(OUT, "static_verify.py"),
]

PROBES = [
    os.path.join(EDGE, "b05_e12_big_file_probe.py"),
    os.path.join(EDGE, "b05_e13_ledger_burst_probe.py"),
    os.path.join(EDGE, "b05_e15_disposition_probe.py"),
]


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _run(args, timeout=120):
    t0 = time.monotonic()
    p = subprocess.run([sys.executable, "-X", "utf8"] + args, cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout)
    return {"cmd": args, "rc": p.returncode, "stdout": p.stdout[-4000:],
            "stderr": p.stderr[-2000:], "wall_s": round(time.monotonic() - t0, 3)}


def class_1_compile():
    rows = []
    ok = True
    for path in ARTIFACTS:
        try:
            py_compile.compile(path, doraise=True)
            rows.append({"file": path, "ok": True})
        except Exception as exc:  # noqa: BLE001
            ok = False
            rows.append({"file": path, "ok": False, "error": str(exc)})
    return {"ok": ok, "rows": rows}


def class_2_plan(runner):
    allowed = {"staged", "bounded", "chain", "observation", "decompose",
               "delegate", "not_shardable"}
    rows = []
    ok = True
    for cid, spec in runner.CASES.items():
        row = {"case_id": cid, "mode": spec.get("mode"), "phases": spec.get("phases")}
        if spec.get("mode") not in allowed:
            ok = False
            row["error"] = "bad_mode"
        if not spec.get("mechanism") and not spec.get("reason"):
            ok = False
            row["error"] = "missing_mechanism_or_reason"
        if spec.get("mode") in ("staged", "bounded", "chain", "observation"):
            if not spec.get("phases"):
                ok = False
                row["error"] = "missing_phases"
        rows.append(row)
    if len(runner.CASES) != 16:
        ok = False
    return {"ok": ok, "count": len(runner.CASES), "rows": rows}


def class_3_patched(runner):
    rep = runner.verify_static(47)
    return {"ok": rep["ok"], "failed": [r["case_id"] for r in rep["checks"] if not r["ok"]],
            "detail": rep["checks"]}


def class_4_state(runner):
    with tempfile.TemporaryDirectory(prefix="f24_shard_state_") as td:
        old_out = runner.OUT_BASE
        old_ev = runner.EV_BASE if hasattr(runner, "EV_BASE") else None
        try:
            runner.OUT_BASE = td
            import run_shard_offset as rso
            old_ev_base = rso.EV_BASE
            rso.EV_BASE = td
            st = {"needle": "N1", "t0": 123, "children": ["a", "b"], "phase_done": ["act"]}
            rso._save_state(47, "UNIT-TEST", st)
            got = rso._load_state(47, "UNIT-TEST")
            roundtrip = got == st
            got2 = dict(got)
            got2["phase_done"] = got2["phase_done"] + ["settle"]
            rso._save_state(47, "UNIT-TEST", got2)
            resumed = rso._load_state(47, "UNIT-TEST")
            resume_ok = resumed.get("phase_done") == ["act", "settle"]
            path = rso._state_path(47, "UNIT-TEST")
            path_under_td = os.path.abspath(path).startswith(os.path.abspath(td))
        finally:
            rso.EV_BASE = old_ev_base
            runner.OUT_BASE = old_out
    return {"ok": bool(roundtrip and resume_ok and path_under_td),
            "roundtrip": roundtrip, "resume_ok": resume_ok,
            "state_under_evidence_root": path_under_td}


def class_5_probes():
    rows = []
    ok = True
    for path in PROBES:
        r = _run([path, "--selfcheck-only"], timeout=60)
        try:
            start = r["stdout"].find("{")
            data = json.loads(r["stdout"][start:]) if start >= 0 else {}
        except Exception:  # noqa: BLE001
            data = {}
        pair = data.get("pair_ok") is True
        rows.append({"probe": os.path.basename(path), "rc": r["rc"],
                     "pair_ok": pair, "stderr": r["stderr"][-400:]})
        if r["rc"] != 0 or not pair:
            ok = False
    return {"ok": ok, "rows": rows}


def class_6_override(mod):
    rep = mod.self_test()
    return {"ok": rep.get("ok") is True, "count": rep.get("count"),
            "failed": [c["name"] for c in rep.get("checks", []) if not c["ok"]],
            "checks": rep.get("checks")}


def class_7_cli():
    runner = os.path.join(LIVE, "run_long_shard_offset.py")
    checks = {}
    checks["list"] = _run([runner, "--list"], timeout=60)
    checks["dry_run"] = _run([runner, "--case-id", "B04-F01", "--phase", "act"], timeout=60)
    checks["unknown"] = _run([runner, "--case-id", "NOPE"], timeout=60)
    checks["not_shardable"] = _run([runner, "--case-id", "B03-D11"], timeout=60)
    checks["probe_default"] = _run([PROBES[0]], timeout=30)
    ok = True
    ok &= checks["list"]["rc"] == 0 and '"cases"' in checks["list"]["stdout"]
    ok &= checks["dry_run"]["rc"] == 0 and "DRY_RUN" in checks["dry_run"]["stdout"]
    ok &= checks["unknown"]["rc"] == 2 and "case_not_registered" in checks["unknown"]["stdout"]
    ok &= checks["not_shardable"]["rc"] == 2 and "not_shardable" in checks["not_shardable"]["stdout"]
    ok &= checks["probe_default"]["rc"] == 2 and "NOT_EXECUTED" in checks["probe_default"]["stdout"]
    return {"ok": bool(ok), "checks": {k: {"rc": v["rc"], "tail": v["stdout"][-300:]}
                                       for k, v in checks.items()}}


def _code_lines(source):
    in_doc = False
    quote = ""
    for _i, line in enumerate(source.splitlines(), 1):
        stripped = line.strip()
        if in_doc:
            if quote in line:
                in_doc = False
            continue
        if stripped.startswith("#"):
            continue
        for q in ('"""', "'''"):
            if q in line:
                if line.count(q) % 2 == 1:
                    in_doc = True
                    quote = q
                break
        if in_doc:
            continue
        yield line


def class_8_forbidden():
    forbidden_paths = ("public/", "public\\", ".anchors/", ".anchors\\",
                       "current-note", "DECISION_SHEET")
    write_verbs = ("open(", "write_text", "write_bytes", "json.dump", "shutil.copy",
                   "os.replace", "os.remove", "unlink", "mkdir")
    rows = []
    ok = True
    for path in ARTIFACTS:
        if os.path.basename(path) == "static_verify.py":
            # the verifier itself necessarily contains the token lists it scans for
            continue
        src = open(path, "r", encoding="utf-8").read()
        hits = []
        for line in _code_lines(src):
            for tok in forbidden_paths:
                if tok in line:
                    hits.append({"token": tok, "line": line.strip()[:160]})
        # endpoint literals are forbidden in the runner/probes (they must resolve offset params)
        if os.path.basename(path) != "case_override_v2.py":
            for line in _code_lines(src):
                for tok in ("23333", "127.0.0.1:9333", "127.0.0.1:5173"):
                    if tok in line:
                        hits.append({"token": tok, "line": line.strip()[:160]})
        # legacy .trae as an output root (v2 only mentions it as a scan marker)
        if os.path.basename(path) != "case_override_v2.py":
            for line in _code_lines(src):
                if ".trae" in line and any(v in line for v in write_verbs):
                    hits.append({"token": "legacy_trae_write", "line": line.strip()[:160]})
        rows.append({"file": os.path.basename(path), "hits": hits})
        if hits:
            ok = False
    return {"ok": ok, "rows": rows}


def main():
    os.makedirs(OUT, exist_ok=True)
    log_path = os.path.join(OUT, "static_verify.log")
    log_lines = []

    def log(msg):
        log_lines.append(msg)
        print(msg)

    results = {}
    try:
        log("[1/8] py_compile")
        results["1_compile"] = class_1_compile()
        log(json.dumps({"ok": results["1_compile"]["ok"]}, ensure_ascii=False))

        log("[2/8] shard plan schema")
        runner = _load(os.path.join(LIVE, "run_long_shard_offset.py"), "f24_long_runner")
        results["2_plan"] = class_2_plan(runner)
        log(json.dumps({"ok": results["2_plan"]["ok"], "count": results["2_plan"]["count"]},
                       ensure_ascii=False))

        log("[3/8] staged/bounded patched source anchors + compile")
        results["3_patched"] = class_3_patched(runner)
        log(json.dumps({"ok": results["3_patched"]["ok"],
                        "failed": results["3_patched"]["failed"]}, ensure_ascii=False))

        log("[4/8] state persistence / resume")
        results["4_state"] = class_4_state(runner)
        log(json.dumps(results["4_state"], ensure_ascii=False))

        log("[5/8] new probe selfcheck+redfirst")
        results["5_probes"] = class_5_probes()
        log(json.dumps({"ok": results["5_probes"]["ok"],
                        "rows": [{"probe": r["probe"], "pair_ok": r["pair_ok"]}
                                 for r in results["5_probes"]["rows"]]}, ensure_ascii=False))

        log("[6/8] override fail-closed matrix")
        ov = _load(os.path.join(LIVE, "case_override_v2.py"), "f24_override_v2")
        results["6_override"] = class_6_override(ov)
        log(json.dumps({"ok": results["6_override"]["ok"],
                        "failed": results["6_override"]["failed"]}, ensure_ascii=False))

        log("[7/8] CLI / parameter surface")
        results["7_cli"] = class_7_cli()
        log(json.dumps({"ok": results["7_cli"]["ok"]}, ensure_ascii=False))

        log("[8/8] forbidden write surface / baseline endpoints")
        results["8_forbidden"] = class_8_forbidden()
        log(json.dumps({"ok": results["8_forbidden"]["ok"],
                        "hits": [r for r in results["8_forbidden"]["rows"] if r["hits"]]},
                       ensure_ascii=False))
    except Exception as exc:  # noqa: BLE001
        results["exception"] = {"error": "%s: %s" % (type(exc).__name__, exc),
                                "traceback": traceback.format_exc()[-3000:]}
        log("EXCEPTION " + results["exception"]["error"])

    all_ok = all(v.get("ok") is True for k, v in results.items()
                 if isinstance(v, dict) and k != "exception") and "exception" not in results
    summary = {"schema": "f24gb.f24_shard_static.verify.v1",
               "verdict": "PASS" if all_ok else "FAIL",
               "classes": 8,
               "passed": sum(1 for k, v in results.items()
                             if isinstance(v, dict) and v.get("ok") is True),
               "results": results,
               "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
               "note": "static build verdict only; no product case PASS"}
    with open(os.path.join(OUT, "static_verify.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    with open(log_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(log_lines) + "\n")
    print(json.dumps({"verdict": summary["verdict"], "passed": summary["passed"],
                      "out": os.path.join(OUT, "static_verify.json")}, ensure_ascii=False))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
