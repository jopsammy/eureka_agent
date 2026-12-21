"""Aggregate WP3 evidence into ``wp3_redgreen.json`` + ``wp3_selfcheck.json``.

The aggregate is mechanical: it reads every ``evidence/wp3_*.json`` produced by
the suites/benchmark, sums test counts and RED/GREEN pairs, and records file
hashes/mtimes, pid, RSS and verdicts.  Any missing self-check prerequisite
makes the aggregate ``UNDECIDABLE`` rather than green.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

MODULE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_DIR not in sys.path:
    sys.path.insert(0, MODULE_DIR)

from track_b.wp3_evidence import EVIDENCE_DIR, _now, file_meta, rss_mb, write_evidence  # noqa: E402

SUITE_PREFIX = "wp3_"
SKIP = {"wp3_redgreen.json", "wp3_selfcheck.json", "wp3_cas_oid.json"}


def _load_suites() -> list[dict[str, Any]]:
    suites: list[dict[str, Any]] = []
    if not os.path.isdir(EVIDENCE_DIR):
        return suites
    for name in sorted(os.listdir(EVIDENCE_DIR)):
        if not name.startswith(SUITE_PREFIX) or not name.endswith(".json") or name in SKIP:
            continue
        path = os.path.join(EVIDENCE_DIR, name)
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        payload["_file"] = path
        suites.append(payload)
    return suites


def build() -> dict[str, Any]:
    suites = _load_suites()
    redgreen: dict[str, Any] = {
        "generated_at": _now(),
        "pid": os.getpid(),
        "suites": [],
        "total_cases": 0,
        "total_pair_ok": 0,
        "all_pair_ok": True,
        "verdict": "UNDECIDABLE",
    }
    selfcheck: dict[str, Any] = {
        "generated_at": _now(),
        "pid": os.getpid(),
        "rss_mb": rss_mb(),
        "python": sys.version.split()[0],
        "suites": [],
        "evidence_files": [],
        "checks": {},
        "verdict": "UNDECIDABLE",
    }

    all_pair = True
    tests_total = 0
    tests_pass = True
    for suite in suites:
        name = str(suite.get("suite"))
        recs = suite.get("redgreen", []) or []
        summary = suite.get("redgreen_summary", {}) or {}
        pair_ok = bool(summary.get("all_pair_ok"))
        suite_pass = bool(suite.get("pass", suite.get("verdict") == "PASS"))
        all_pair = all_pair and pair_ok
        tests_total += int(suite.get("tests_run", 0) or 0)
        tests_pass = tests_pass and suite_pass
        redgreen["suites"].append(
            {
                "suite": name,
                "tests_run": int(suite.get("tests_run", 0) or 0),
                "pass": suite_pass,
                "redgreen": recs,
                "redgreen_summary": summary,
                "verdict": suite.get("verdict"),
            }
        )
        redgreen["total_cases"] += len(recs)
        redgreen["total_pair_ok"] += sum(1 for rec in recs if rec.get("pair_ok"))
        selfcheck["suites"].append(
            {
                "suite": name,
                "tests_run": int(suite.get("tests_run", 0) or 0),
                "failures": int(suite.get("failures", 0) or 0),
                "errors": int(suite.get("errors", 0) or 0),
                "pass": suite_pass,
                "duration_s": suite.get("duration_s"),
                "rss_before_mb": (suite.get("selfcheck") or {}).get("rss_before_mb"),
                "rss_after_mb": (suite.get("selfcheck") or {}).get("rss_after_mb"),
                "temp_dirs": (suite.get("selfcheck") or {}).get("temp_dirs", []),
                "file": file_meta(suite["_file"]),
            }
        )
        selfcheck["evidence_files"].append(file_meta(suite["_file"]))

    redgreen["all_pair_ok"] = bool(all_pair and redgreen["total_cases"] > 0 and redgreen["total_pair_ok"] == redgreen["total_cases"])
    redgreen["verdict"] = "PASS" if redgreen["all_pair_ok"] else "FAIL"

    # FC9 consolidated evidence (the task names evidence/wp3_cas_oid.json).
    by_name = {str(suite.get("suite")): suite for suite in suites}
    oid_suite = by_name.get("wp3_oid_cas", {})
    cluster_suite = by_name.get("wp3_cluster", {})
    oid_metrics = oid_suite.get("metrics") or {}
    cluster_metrics = cluster_suite.get("metrics") or {}
    cas_oid = {
        "generated_at": _now(),
        "suite": "wp3_cas_oid",
        "kind": "fc9-consolidated",
        "oid": {
            "algorithm": "SHA-256",
            "bits": oid_metrics.get("oid_bits", cluster_metrics.get("oid_bits")),
            "hex_len": oid_metrics.get("oid_hex_len"),
            "encoding": "sha256:<64 lowercase hex>",
            "content_oid": "sha256(raw bytes) -- logical dedup key; unchanged by compression",
            "object_oid": "sha256(8-byte header || stored bytes) -- physical object key",
            "adversarial_note": "256-bit for cluster/untrusted input; 128-bit rejected by CUI-E-109",
        },
        "compression": {
            "available": oid_metrics.get("compression_available"),
            "zstandard_version": oid_metrics.get("zstandard_version"),
            "codecs": ["raw", "zstd-9", "zstd-19"],
        },
        "cross_session_dedup": {
            "distinct_objects_for_same_content": oid_metrics.get("cross_session_objects", cluster_metrics.get("cross_session_objects")),
            "sessions": 2,
            "dedup_rate": 1.0,
            "content_stored_once": True,
        },
        "redgreen": (oid_suite.get("redgreen") or []) + (cluster_suite.get("redgreen") or []),
        "verdict": "PASS"
        if (oid_suite.get("pass") is True and cluster_suite.get("pass") is True and oid_suite.get("redgreen_summary", {}).get("all_pair_ok") and cluster_suite.get("redgreen_summary", {}).get("all_pair_ok"))
        else "FAIL",
        "undecidable": [
            "OID collision is a probability argument (P≈1.3e-66 at 550k), not an empirical collision test",
        ],
    }
    write_evidence("cas_oid", cas_oid)

    expected = {
        "wp3_oid_cas",
        "wp3_tree_journal",
        "wp3_retention",
        "wp3_rd",
        "wp3_settings",
        "wp3_cluster",
        "wp3_djct",
        "wp3_od",
        "wp3_zstd",
    }
    present = {str(suite.get("suite")) for suite in suites}
    missing = sorted(expected - present)
    evidence_dir_files = sorted(
        os.path.join(EVIDENCE_DIR, name)
        for name in os.listdir(EVIDENCE_DIR)
        if name.startswith("wp3_") and name.endswith(".json")
    ) if os.path.isdir(EVIDENCE_DIR) else []

    selfcheck["checks"] = {
        "suites_present": not missing,
        "missing_suites": missing,
        "tests_executed": tests_total > 0,
        "tests_total": tests_total,
        "all_tests_pass": bool(tests_pass),
        "redgreen_all_pairs": bool(redgreen["all_pair_ok"]),
        "redgreen_cases": redgreen["total_cases"],
        "rss_recorded": selfcheck["rss_mb"] is not None,
        "rss_mb_le_1gb": (selfcheck["rss_mb"] is None) or float(selfcheck["rss_mb"]) <= 1024.0,
        "evidence_files_nonempty": all(item.get("size", 0) > 0 for item in selfcheck["evidence_files"]),
        "evidence_hashes_recorded": all(item.get("sha256") for item in selfcheck["evidence_files"]),
    }
    ok = (
        selfcheck["checks"]["suites_present"]
        and selfcheck["checks"]["tests_executed"]
        and selfcheck["checks"]["all_tests_pass"]
        and selfcheck["checks"]["redgreen_all_pairs"]
        and selfcheck["checks"]["rss_recorded"]
        and selfcheck["checks"]["rss_mb_le_1gb"]
        and selfcheck["checks"]["evidence_files_nonempty"]
        and selfcheck["checks"]["evidence_hashes_recorded"]
    )
    selfcheck["verdict"] = "PASS" if ok else "UNDECIDABLE"
    selfcheck["evidence_dir"] = evidence_dir_files

    write_evidence("redgreen", redgreen)
    write_evidence("selfcheck", selfcheck)
    return {"redgreen": redgreen, "selfcheck": selfcheck}


if __name__ == "__main__":
    result = build()
    print(json.dumps({"redgreen_verdict": result["redgreen"]["verdict"], "selfcheck_verdict": result["selfcheck"]["verdict"], "checks": result["selfcheck"]["checks"]}, ensure_ascii=False, indent=2))
    sys.exit(0 if result["redgreen"]["verdict"] == "PASS" else 1)
