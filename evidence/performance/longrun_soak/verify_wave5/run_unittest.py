# -*- coding: utf-8 -*-
"""Robust per-file regression runner (process-isolated).

Why isolation: `test_u1_shared_write.py` injects a stub `模块0_核适配层` package
(`__path__=[]`) into sys.modules at import to block touch_unit. If the U0 suites
run later in the SAME process, their deferred `import 模块0_核适配层.u0_subagent_state`
hits that empty-path stub and fails with ModuleNotFoundError. That is a harness
artifact, not a product defect. Running each file in its own process removes it.

Modes:
  --single <path>   run one file via importlib + unittest, emit JSON line
  (default)         spawn --single per target, aggregate, write summary + log
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MODULES_DIR = os.path.join(REPO_ROOT, "modules")
for p in (MODULES_DIR, REPO_ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

TARGETS = [
    "test_u1_shared_write.py",
    "test_submission_store_retention.py",
    "test_u0_subagent_state.py",
    "test_u0_subagent_eviction.py",
]


def _find(basename: str):
    for root, _dirs, files in os.walk(MODULES_DIR):
        if basename in files:
            return os.path.join(root, basename)
    return None


def run_single(path: str) -> int:
    name = os.path.splitext(os.path.basename(path))[0]
    spec = importlib.util.spec_from_file_location("verify_" + name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    suite = unittest.defaultTestLoader.loadTestsFromModule(mod)
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
    payload = {
        "file": os.path.basename(path),
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "ok": result.wasSuccessful(),
    }
    print("RESULT_JSON " + json.dumps(payload, ensure_ascii=False))
    return 0 if result.wasSuccessful() else 1


def main(argv) -> int:
    if argv and argv[0] == "--single":
        return run_single(argv[1])

    paths = []
    missing = []
    for b in TARGETS:
        p = _find(b)
        (paths if p else missing).append(p if p else b)

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = MODULES_DIR + os.pathsep + REPO_ROOT + os.pathsep + env.get("PYTHONPATH", "")

    per_file = {}
    totals = {"run": 0, "failures": 0, "errors": 0, "skipped": 0}
    for path in paths:
        print("\n########## %s (isolated process) ##########" % os.path.basename(path))
        proc = subprocess.run([sys.executable, os.path.abspath(__file__), "--single", path],
                              capture_output=True, text=True, encoding="utf-8", env=env)
        sys.stdout.write(proc.stdout or "")
        if proc.stderr:
            sys.stdout.write(proc.stderr)
        payload = None
        for line in (proc.stdout or "").splitlines():
            if line.startswith("RESULT_JSON "):
                payload = json.loads(line[len("RESULT_JSON "):])
        if payload is None:
            payload = {"file": os.path.basename(path), "tests_run": 0, "failures": 0,
                       "errors": 1, "skipped": 0, "ok": False, "harness_error": proc.returncode}
        per_file[os.path.basename(path)] = payload
        totals["run"] += payload["tests_run"]
        totals["failures"] += payload["failures"]
        totals["errors"] += payload["errors"]
        totals["skipped"] += payload["skipped"]

    summary = {"resolved": paths, "missing": missing, "per_file": per_file, "totals": totals,
               "ok": totals["failures"] == 0 and totals["errors"] == 0 and not missing}
    print("\nSUMMARY " + json.dumps(summary, ensure_ascii=False))
    with open(os.path.join(HERE, "pytest_verify_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
