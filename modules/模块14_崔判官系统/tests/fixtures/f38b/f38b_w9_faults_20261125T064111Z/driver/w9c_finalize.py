# -*- coding: utf-8 -*-
"""W9-C finalize: aggregate 6 class reports + preflight/selfcheck/cleanup into
evidence/injection_report.json + run_manifest.json."""
from __future__ import annotations

import hashlib
import json
import os
import sys

REPO = r"D:\eureka_agent"
CLASSES = ["crash", "write_interrupt", "storage_window", "silent_corruption",
           "event_loss", "total_loss"]
KERNEL_FILES = [
    r"modules\模块i_EurekaProkaryon\session\server.py",
    r"modules\模块i_EurekaProkaryon\session\model_runner.py",
    r"modules\模块i_EurekaProkaryon\session\builtin_tools.py",
    r"modules\模块i_EurekaProkaryon\session\execution.py",
    r"modules\模块i_EurekaProkaryon\contracts\provider_contract.json",
]
BRIDGE_FILES = [
    r"modules\模块0_核适配层\u0_bridge_standalone.py",
    r"modules\模块0_核适配层\u0_http_bridge.py",
    r"modules\模块0_核适配层\u0_kernel_adapter.py",
]


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return "sha256:" + h.hexdigest()


def _read_json(p):
    try:
        with open(p, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def main():
    rd = os.path.abspath(sys.argv[1])
    drv = os.path.join(rd, "driver")
    code_sha = {}
    for fn in sorted(os.listdir(drv)):
        if fn.endswith(".py"):
            code_sha["driver/" + fn] = sha256_file(os.path.join(drv, fn))
    for rel in KERNEL_FILES:
        code_sha["kernel/" + os.path.basename(rel)] = sha256_file(os.path.join(REPO, rel))
    for rel in BRIDGE_FILES:
        code_sha["bridge/" + os.path.basename(rel)] = sha256_file(os.path.join(REPO, rel))

    classes = {}
    for cls in CLASSES:
        rep = _read_json(os.path.join(rd, "evidence", cls, "inject_report.json"))
        if not rep:
            classes[cls] = {"verdict": "MISSING"}; continue
        classes[cls] = {"verdict": rep.get("verdict"), "trials_attempted": rep.get("trials_attempted"),
                        "trials_pass": rep.get("trials_pass"), "trials_blocked": rep.get("trials_blocked"),
                        "in_coverage_numerator": rep.get("in_coverage_numerator"),
                        "aligned_to_holdout": rep.get("aligned_to_holdout"),
                        "elapsed_s": rep.get("elapsed_s"),
                        "report": os.path.join("evidence", cls, "inject_report.json"),
                        "trials": rep.get("trials")}
    idx = _read_json(os.path.join(rd, "holdout_index.json")) or {}
    pf = _read_json(os.path.join(rd, "evidence", "preflight.json")) or {}
    sc = _read_json(os.path.join(rd, "evidence", "selfcheck.json")) or {}
    cl = _read_json(os.path.join(rd, "evidence", "cleanup_report.json")) or {}

    injection_report = {
        "schema_version": "w9c-injection-report-1.0.0",
        "run_dir": rd, "aligned_to_w9b_holdout": True,
        "holdout_windows": idx.get("window_count"),
        "holdout_session_ids": idx.get("holdout_session_ids"),
        "classes": classes,
        "class_verdict_summary": {c: classes[c].get("verdict") for c in CLASSES},
        "classes_pass": sum(1 for c in CLASSES if classes[c].get("verdict") == "PASS"),
        "classes_blocked": sum(1 for c in CLASSES if classes[c].get("verdict") == "BLOCKED"),
        "taxonomy_note": {"total_loss": "single-listed fail-closed; NOT in coverage numerator",
                          "event_loss": "honest-partial class (real seq jump on holdout session events)"},
    }
    with open(os.path.join(rd, "evidence", "injection_report.json"), "w", encoding="utf-8") as fh:
        json.dump(injection_report, fh, ensure_ascii=False, indent=2)

    manifest = dict(injection_report)
    manifest.update({
        "wave": "W9-C", "eureka_agent_task": "f38-b W9-C fault injection aligned to W9-B holdout windows",
        "ports": {"kernel": 24816, "bridge": 24817, "reserved_avoided": [23333, 4096, 8770]},
        "provider": {"ref": "Cherry-deepseek/deepseek-v4-flash", "actual_model": "deepseek-flash"},
        "w9b_source": "test_reports/f38/f38b_w9_arms_step_20261125T062000Z",
        "recipe": {"recipe_id": "f38b_fault_inject", "version": "0.1.0", "gate": "mdlt hard (mdlt_runner)"},
        "preflight": {"status": pf.get("status"), "checks": pf.get("checks"), "avail_mb": pf.get("avail_mb")},
        "isolation": {"isolation_ok_shared_unchanged": sc.get("isolation_ok_shared_unchanged"),
                      "compare": sc.get("compare")},
        "cleanup": {"kernel_port_free": cl.get("kernel_port_free"), "bridge_port_free": cl.get("bridge_port_free"),
                    "cherry_23333_owner_pids_untouched": cl.get("cherry_23333_owner_pids_untouched"),
                    "killed_pids": [k.get("pid") for k in (cl.get("killed") or []) if k.get("killed")]},
        "code_sha": code_sha,
        "evidence_root": rd,
    })
    with open(os.path.join(rd, "run_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"classes_pass": manifest["classes_pass"], "classes_blocked": manifest["classes_blocked"],
                      "verdicts": manifest["class_verdict_summary"],
                      "isolation_ok": manifest["isolation"]["isolation_ok_shared_unchanged"],
                      "cleanup": manifest["cleanup"], "preflight": manifest["preflight"]["status"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
