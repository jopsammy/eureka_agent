from __future__ import annotations

import datetime as _dt
import json
import os
import sys
from typing import Any

from wp1_evidence import EVIDENCE_DIR, MODULE_DIR, file_meta, sha256_file

SUITES = ("validation", "host", "sigma")

AGENTS = {
    "lead": "f38-cui-panguan-system WP1 group lead (general; launched by main thread; no own task_id in task result)",
    "validation": "ses_e5e546441ffeIqxcBiqlAiR0mo",
    "host": "ses_e5e544290ffejRhWpQOLXjyUtu",
    "sigma": "ses_e5e54107affeGEZJs25ktkcnBH",
}


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _load(suite: str) -> dict[str, Any] | None:
    path = os.path.join(EVIDENCE_DIR, f"wp1_{suite}.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _run_log_tests(suite: str) -> int | None:
    path = os.path.join(EVIDENCE_DIR, f"wp1_{suite}_run.log")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("tests_run="):
                return int(line.split("=", 1)[1].split()[0])
    return None


def _check_suite(suite: str) -> tuple[dict[str, Any], list[str]]:
    checks: list[str] = []
    data = _load(suite)
    if data is None:
        return {"suite": suite, "present": False}, [f"{suite}: evidence json missing"]
    if not data.get("executed") or int(data.get("tests_run", 0)) <= 0:
        checks.append(f"{suite}: tests did not execute")
    if not data.get("pass"):
        checks.append(f"{suite}: unit tests did not pass")
    if int(data.get("failures", 0)) or int(data.get("errors", 0)):
        checks.append(f"{suite}: failures/errors present")
    rg = data.get("redgreen_summary", {})
    if not rg.get("all_pair_ok"):
        checks.append(f"{suite}: red/green pairs not all ok")
    if int(rg.get("cases", 0)) <= 0:
        checks.append(f"{suite}: no red/green cases")
    selfcheck = data.get("selfcheck", {})
    if not selfcheck.get("tests_executed"):
        checks.append(f"{suite}: selfcheck.tests_executed false")
    if not selfcheck.get("module_files_present"):
        checks.append(f"{suite}: module files missing")
    for meta in selfcheck.get("module_files", []):
        path = meta.get("path", "")
        if not os.path.exists(path):
            checks.append(f"{suite}: module file missing on disk: {path}")
            continue
        if sha256_file(path) != meta.get("sha256"):
            checks.append(f"{suite}: module file hash drifted since run: {path}")
    run_log_meta = selfcheck.get("run_log") or {}
    run_log_path = run_log_meta.get("path", "")
    if not run_log_path or not os.path.exists(run_log_path):
        checks.append(f"{suite}: run log missing")
    else:
        if sha256_file(run_log_path) != run_log_meta.get("sha256"):
            checks.append(f"{suite}: run log hash mismatch")
    logged = _run_log_tests(suite)
    if logged is None or logged != int(data.get("tests_run", -1)):
        checks.append(f"{suite}: run log test count mismatch ({logged} vs {data.get('tests_run')})")
    record = {
        "suite": suite,
        "present": True,
        "pid": data.get("pid"),
        "tests_run": data.get("tests_run"),
        "pass": data.get("pass"),
        "redgreen": rg,
        "records": data.get("redgreen", []),
        "metrics": data.get("metrics", {}),
        "undecidable": data.get("undecidable", []),
        "evidence": os.path.join(EVIDENCE_DIR, f"wp1_{suite}.json"),
        "evidence_meta": file_meta(os.path.join(EVIDENCE_DIR, f"wp1_{suite}.json")),
    }
    return record, checks


def main() -> int:
    generated = _now()
    suite_records = {}
    all_checks: list[str] = []
    for suite in SUITES:
        rec, checks = _check_suite(suite)
        suite_records[suite] = rec
        all_checks.extend(checks)

    total_cases = sum(int(r.get("redgreen", {}).get("cases", 0)) for r in suite_records.values())
    total_pairs = sum(int(r.get("redgreen", {}).get("pair_ok", 0)) for r in suite_records.values())
    redgreen_all = bool(total_cases > 0 and total_cases == total_pairs)
    if not redgreen_all:
        all_checks.append("aggregate: red/green pairs not all ok")
    total_tests = sum(int(r.get("tests_run") or 0) for r in suite_records.values())
    all_pass = all(bool(r.get("pass")) for r in suite_records.values())

    redgreen_payload = {
        "generated_at": generated,
        "pid": os.getpid(),
        "agents": AGENTS,
        "totals": {
            "suites": len(SUITES),
            "tests_run": total_tests,
            "redgreen_cases": total_cases,
            "redgreen_pair_ok": total_pairs,
            "redgreen_all_pair_ok": redgreen_all,
            "all_suites_pass": all_pass,
        },
        "suites": {
            k: {
                "pid": v.get("pid"),
                "tests_run": v.get("tests_run"),
                "pass": v.get("pass"),
                "redgreen": v.get("redgreen"),
                "records": v.get("records"),
                "metrics": v.get("metrics"),
                "undecidable": v.get("undecidable"),
                "evidence": v.get("evidence"),
            }
            for k, v in suite_records.items()
        },
        "verdict": "GREEN" if (redgreen_all and all_pass and not all_checks) else "UNDECIDABLE",
        "checks": all_checks,
    }
    with open(os.path.join(EVIDENCE_DIR, "wp1_redgreen.json"), "w", encoding="utf-8") as f:
        json.dump(redgreen_payload, f, ensure_ascii=False, indent=2)

    selfcheck_payload = {
        "generated_at": generated,
        "pid": os.getpid(),
        "module_dir": MODULE_DIR,
        "suites": suite_records,
        "checks": all_checks,
        "all_ok": not all_checks,
        "measurement": {
            "tests_executed": total_tests > 0,
            "total_tests_run": total_tests,
            "redgreen_cases": total_cases,
            "redgreen_all_pair_ok": redgreen_all,
            "all_suites_pass": all_pass,
        },
        "verdict": "PASS" if not all_checks else "UNDECIDABLE",
        "note": "UNDECIDABLE means the observation did not fully hold; it is not a product red/green verdict.",
    }
    with open(os.path.join(EVIDENCE_DIR, "wp1_selfcheck.json"), "w", encoding="utf-8") as f:
        json.dump(selfcheck_payload, f, ensure_ascii=False, indent=2)

    print(json.dumps({"redgreen_verdict": redgreen_payload["verdict"], "selfcheck_verdict": selfcheck_payload["verdict"], "checks": all_checks}, ensure_ascii=False))
    return 0 if not all_checks else 2


if __name__ == "__main__":
    sys.exit(main())
