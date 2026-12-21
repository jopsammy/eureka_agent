# -*- coding: utf-8 -*-
"""W16-B2 finalize: aggregate 6 class reports + holdout coverage + preflight/selfcheck/cleanup
-> evidence/injection_report.json + run_manifest.json."""
from __future__ import annotations
import hashlib, json, os, sys

REPO = r"D:\eureka_agent"
CLASSES = ["crash", "write_interrupt", "storage_window", "silent_corruption", "event_loss", "total_loss"]
KERNEL_FILES = [r"modules\模块i_EurekaProkaryon\session\server.py",
                r"modules\模块i_EurekaProkaryon\session\model_runner.py",
                r"modules\模块i_EurekaProkaryon\contracts\provider_contract.json"]
BRIDGE_FILES = [r"modules\模块0_核适配层\u0_bridge_standalone.py",
                r"modules\模块0_核适配层\u0_http_bridge.py"]
UNDER_TEST = [r"modules\模块14_崔判官系统\cui\core\runtime.py",
              r"modules\模块14_崔判官系统\cui\adapters\fs\cas.py"]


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
    except Exception:
        return None


def main():
    rd = os.path.abspath(sys.argv[1]); drv = os.path.join(rd, "driver")
    code_sha = {("driver/" + fn): sha256_file(os.path.join(drv, fn)) for fn in sorted(os.listdir(drv)) if fn.endswith(".py")}
    for rel in KERNEL_FILES:
        code_sha["kernel/" + os.path.basename(rel)] = sha256_file(os.path.join(REPO, rel))
    for rel in BRIDGE_FILES:
        code_sha["bridge/" + os.path.basename(rel)] = sha256_file(os.path.join(REPO, rel))
    for rel in UNDER_TEST:
        code_sha["under_test/" + os.path.basename(rel)] = sha256_file(os.path.join(REPO, rel))
    classes = {}
    for cls in CLASSES:
        rep = _read_json(os.path.join(rd, "evidence", cls, "inject_report.json"))
        if not rep:
            classes[cls] = {"verdict": "MISSING"}; continue
        classes[cls] = {k: rep.get(k) for k in ("verdict", "trials_attempted", "trials_pass", "trials_fail",
                                                "trials_blocked", "failure_modes", "distinct_holdout_windows",
                                                "in_coverage_numerator", "elapsed_s")}
        classes[cls]["report"] = os.path.join("evidence", cls, "inject_report.json")
    idx = _read_json(os.path.join(rd, "holdout_index.json")) or {}
    holdout = idx.get("holdout", [])
    hold_keys = {(w["arm"], w["session"], w["window"]) for w in holdout}
    covered = set()
    for cls in CLASSES:
        for tup in (classes[cls].get("distinct_holdout_windows") or []):
            covered.add(tuple(tup))
    covered &= hold_keys
    pf = _read_json(os.path.join(rd, "evidence", "preflight.json")) or {}
    sc = _read_json(os.path.join(rd, "evidence", "selfcheck.json")) or {}
    cl = _read_json(os.path.join(rd, "evidence", "cleanup_report.json")) or {}
    coverage = {"holdout_n": len(holdout), "holdout_covered_n": len(covered),
                "holdout_arms": {a: sum(1 for w in holdout if w["arm"] == a) for a in ("S0", "S2", "S3")},
                "covered_arms": {a: sum(1 for k in covered if k[0] == a) for a in ("S0", "S2", "S3")},
                "holdout_empty_n": sum(1 for w in holdout if int(w.get("n_writes") or 0) == 0),
                "note": "content-corruption classes target non-empty holdout windows; crash/total_loss any holdout window"}
    inj = {"schema_version": "w16b2-injection-report-1.0.0", "run_dir": rd,
           "aligned_to": "v6.1 pooled holdout 31 windows (deterministic v6 hash split; reproduced pooled72->calib41/holdout31)",
           "judge": "REAL fixed product runtime.verify (create_runtime backend=fs)",
           "classes": classes, "class_verdict_summary": {c: classes[c].get("verdict") for c in CLASSES},
           "classes_pass": sum(1 for c in CLASSES if classes[c].get("verdict") == "PASS"),
           "classes_fail": sum(1 for c in CLASSES if classes[c].get("verdict") == "FAIL"),
           "classes_blocked": sum(1 for c in CLASSES if classes[c].get("verdict") == "BLOCKED"),
           "holdout_coverage": coverage,
           "failure_mode_summary": {c: classes[c].get("failure_modes") for c in CLASSES},
           "taxonomy_note": {"total_loss": "single-listed fail-closed; NOT in coverage numerator",
                             "event_loss": "honest-partial (seq gap/chain break)"}}
    with open(os.path.join(rd, "evidence", "injection_report.json"), "w", encoding="utf-8") as fh:
        json.dump(inj, fh, ensure_ascii=False, indent=2)
    manifest = dict(inj)
    manifest.update({"wave": "W16-B2", "ports": {"kernel": 24816, "bridge": 24817, "reserved_avoided": [23333, 4096, 8770]},
                     "provider": {"ref": "Cherry-deepseek/deepseek-v4-flash", "actual_model": "deepseek-flash"},
                     "recipe": {"recipe_id": "f38b_fault_inject", "version": "0.1.0", "gate": "mdlt hard (mdlt_runner)"},
                     "under_test": {"fix": "W10-A _content_reachable fs -> FsCas.get content-hash", "files": UNDER_TEST},
                     "preflight": {"status": pf.get("status"), "checks": pf.get("checks"), "avail_mb": pf.get("avail_mb")},
                     "isolation": {"isolation_ok_shared_unchanged": sc.get("isolation_ok_shared_unchanged")},
                     "cleanup": {"kernel_port_free": cl.get("kernel_port_free"), "bridge_port_free": cl.get("bridge_port_free"),
                                 "cherry_23333_owner_pids_untouched": cl.get("cherry_23333_owner_pids_untouched"),
                                 "killed_pids": [k.get("pid") for k in (cl.get("killed") or []) if k.get("killed")]},
                     "code_sha": code_sha, "evidence_root": rd})
    with open(os.path.join(rd, "run_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"classes_pass": manifest["classes_pass"], "classes_fail": manifest["classes_fail"],
                      "classes_blocked": manifest["classes_blocked"], "verdicts": manifest["class_verdict_summary"],
                      "holdout_coverage": coverage, "isolation_ok": manifest["isolation"]["isolation_ok_shared_unchanged"],
                      "cleanup": manifest["cleanup"], "preflight": manifest["preflight"]["status"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
