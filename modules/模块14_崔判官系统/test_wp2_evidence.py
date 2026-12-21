"""WP2 evidence aggregator: runs the three Track A suites in one process.

Usage:  python test_wp2_evidence.py
Writes: evidence/wp2_redgreen.json, evidence/wp2_selfcheck.json
        (individual suites also write wp2_journal_cas/md5/five_tp/scope/g8_coexist)
"""

from __future__ import annotations

import importlib
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from track_a.evidence import (  # noqa: E402
    EVIDENCE_DIR,
    GLOBAL_REDGREEN,
    avail_mb,
    file_meta,
    now_iso,
    rss_mb,
    write_evidence,
)

SUITES = ("test_wp2_journal_cas", "test_wp2_checkpoint_rollback", "test_wp2_scope_coexist")
EXPECTED_EVIDENCE = ("wp2_journal_cas", "wp2_md5", "wp2_five_tp", "wp2_scope", "wp2_g8_coexist")


def _run_suite(module_name: str) -> dict[str, object]:
    module = importlib.import_module(module_name)
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    stream = io.StringIO()
    result = unittest.TextTestRunner(verbosity=2, stream=stream).run(suite)
    sys.stderr.write(stream.getvalue())
    writer = getattr(module, "tearDownModule", None)
    if callable(writer):
        writer()
    return {
        "module": module_name,
        "tests_run": int(result.testsRun),
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "pass": bool(result.wasSuccessful()),
        "duration_note": "see unittest output",
    }


def main() -> int:
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    started = now_iso()
    suite_results = [_run_suite(name) for name in SUITES]

    evidence_meta = []
    for name in EXPECTED_EVIDENCE:
        path = os.path.join(EVIDENCE_DIR, name + ".json")
        evidence_meta.append(file_meta(path) if os.path.exists(path) else {"path": path, "exists": False})

    redgreen_cases = len(GLOBAL_REDGREEN)
    pair_ok = sum(1 for rec in GLOBAL_REDGREEN if rec.get("pair_ok"))
    tests_run = sum(int(item["tests_run"]) for item in suite_results)
    all_suites_pass = all(bool(item["pass"]) for item in suite_results)
    all_pair_ok = bool(redgreen_cases > 0 and pair_ok == redgreen_cases)

    redgreen_payload = {
        "suite": "wp2_redgreen",
        "generated_at": now_iso(),
        "started_at": started,
        "pid": os.getpid(),
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "cwd": os.getcwd(),
        "totals": {
            "suites": len(suite_results),
            "tests_run": tests_run,
            "redgreen_cases": redgreen_cases,
            "redgreen_pair_ok": pair_ok,
            "redgreen_all_pair_ok": all_pair_ok,
            "all_suites_pass": all_suites_pass,
        },
        "suites": {item["module"]: item for item in suite_results},
        "records": GLOBAL_REDGREEN,
        "evidence_files": evidence_meta,
        "selfcheck": {
            "tests_executed": tests_run > 0,
            "redgreen_recorded": redgreen_cases > 0,
            "observation_succeeded": tests_run > 0 and redgreen_cases > 0,
            "pid": os.getpid(),
            "rss_mb": round(rss_mb(), 3),
            "avail_mb": round(avail_mb(), 3),
            "tempdir": os.environ.get("TEMP") or os.environ.get("TMPDIR"),
        },
        "undecidable": [],
    }
    out = write_evidence("wp2_redgreen", redgreen_payload)

    selfcheck_payload = {
        "suite": "wp2_selfcheck",
        "generated_at": now_iso(),
        "pid": os.getpid(),
        "rss_mb": round(rss_mb(), 3),
        "avail_mb": round(avail_mb(), 3),
        "resource_gate": {
            "avail_min_mb": 6144,
            "rss_max_mb": 1024,
            "avail_ok": avail_mb() >= 6144,
            "rss_ok": rss_mb() <= 1024,
        },
        "evidence_files": evidence_meta,
        "suites": suite_results,
        "redgreen_summary": {
            "cases": redgreen_cases,
            "pair_ok": pair_ok,
            "all_pair_ok": all_pair_ok,
        },
        "observation_succeeded": bool(tests_run > 0 and redgreen_cases > 0 and all(item["pass"] for item in suite_results)),
    }
    write_evidence("wp2_selfcheck", selfcheck_payload)

    sys.stderr.write(f"\nWROTE {out}\n")
    sys.stderr.write(
        f"totals: suites={len(suite_results)} tests_run={tests_run} "
        f"redgreen={pair_ok}/{redgreen_cases} all_pass={all_suites_pass}\n"
    )
    return 0 if (all_suites_pass and all_pair_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
