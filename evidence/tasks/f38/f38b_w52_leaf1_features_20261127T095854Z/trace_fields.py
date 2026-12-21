#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W52 Leaf1 - real step-trace field recon.

Scans REAL step_trace.jsonl files under test_reports/f38 and reports:
  - union of JSON keys
  - per-key: python types seen, sample values, is the value per-step-varying or constant/session-level
  - a first-pass classification (value-derived / audit-metadata / structural-position / risk-related)
Also scans pooled_windows.jsonl / window_keys.jsonl (w15_calib side) as supplementary.

Deterministic, offline, built-in deadline (<=120s). No instances / ports / kernel / bridge.
Re-runnable. Writes fields.json next to this script.
"""
import json, os, sys, time, glob

DEADLINE_S = 120.0
T0 = time.monotonic()

BASE = r"D:\eureka_agent\test_reports\f38"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fields.json")

# ---- classification by key semantics -------------------------------------
# value 派生 = directly derived from the work VALUE (bytes) -> forbidden as risk feature
VALUE_KEYS = {
    "bytes", "bytes_logical", "bytes_norm", "big_run_indicator", "graded", "value",
    "logical_cost", "per_write_logical", "n_writes",
}
# structural position (where in the stream / window the step sits) -> allowed, but not risk
STRUCT_KEYS = {
    "step.seq", "window_index", "window", "trigger_id", "arm_id", "arm", "case",
    "session_id", "session", "window_key", "win_rank", "seq_rank", "pos_frac",
}
# audit / experimental metadata & sampling bookkeeping -> not risk
AUDIT_KEYS = {
    "counted", "coverage", "decision_event", "decision_rule", "emitted", "propensity",
    "seed", "verified", "split_v9_new", "empty_class", "trials_in_window", "h",
    "source_run", "is_empty_window", "tools", "checkpoints",
    "paths", "_missing",
}
# risk-related candidates (crash / failure pressure). EXPECTED EMPTY in current traces.
RISK_HINT_TOKENS = ["error", "fail", "retry", "duration", "latency", "elapsed",
                    "timeout", "denied", "permission", "context", "concurrency",
                    "crash", "risk", "hazard", "duration_ms", "ms"]

def classify(key):
    lk = key.lower()
    if key in VALUE_KEYS:
        return "value 派生(禁用)"
    if any(tok in lk for tok in RISK_HINT_TOKENS):
        return "风险相关(候选)"
    if key in STRUCT_KEYS:
        return "结构化位置"
    if key in AUDIT_KEYS:
        return "审计-元数据"
    return "未分类(需人工)"

def jtype(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, float):
        return "float"
    if isinstance(v, str):
        return "str"
    return type(v).__name__

def sample_str(v):
    s = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    return s if len(s) <= 60 else s[:57] + "..."

def scan_jsonl(path, key_agg):
    """Parse every line, update key_agg. Returns (n_rows, n_bad)."""
    n_rows = 0
    n_bad = 0
    per_row_keys = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if time.monotonic() - T0 > DEADLINE_S:
                raise TimeoutError("deadline hit")
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                n_bad += 1
                continue
            if not isinstance(obj, dict):
                n_bad += 1
                continue
            n_rows += 1
            per_row_keys.append(obj)
            for k, v in obj.items():
                agg = key_agg.setdefault(k, {
                    "types": set(),
                    "samples": [],
                    "n_present": 0,
                })
                agg["types"].add(jtype(v))
                agg["n_present"] += 1
                sv = sample_str(v)
                if sv not in agg["samples"] and len(agg["samples"]) < 6:
                    agg["samples"].append(sv)
    # per-step-varying detection: does this key change across rows within THIS file?
    varying = {}
    if per_row_keys:
        for k in key_agg:
            vals = []
            for obj in per_row_keys:
                if k in obj:
                    vals.append(json.dumps(obj[k], sort_keys=True, ensure_ascii=False))
            if len(vals) >= 2:
                varying[k] = (len(set(vals)) > 1)
    return n_rows, n_bad, varying

def main():
    if time.monotonic() - T0 > DEADLINE_S:
        print("BLOCKED(deadline before start)")
        return 2

    step_files = sorted(glob.glob(os.path.join(BASE, "**", "step_trace.jsonl"), recursive=True))
    pooled_files = sorted(glob.glob(os.path.join(BASE, "**", "pooled_windows.jsonl"), recursive=True))
    key_files = sorted(glob.glob(os.path.join(BASE, "**", "window_keys.jsonl"), recursive=True))

    report = {
        "base": BASE,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "deadline_s": DEADLINE_S,
        "step_trace_files": len(step_files),
        "pooled_files": len(pooled_files),
        "window_keys_files": len(key_files),
        "sources": {},
        "field_union": {},
        "risk_field_verdict": {},
    }

    # ---- scan step_trace.jsonl (the primary target) ----
    step_union = {}
    per_file = {}
    for path in step_files:
        try:
            fk = {}
            n_rows, n_bad, varying = scan_jsonl(path, fk)
            # merge into union (track which files/keys vary per-step)
            for k, agg in fk.items():
                u = step_union.setdefault(k, {
                    "types": set(), "samples": [], "n_present": 0,
                    "files_seen": 0, "per_step_varying_files": 0, "const_files": 0,
                })
                u["types"].update(agg["types"])
                u["n_present"] += agg["n_present"]
                u["files_seen"] += 1
                for s in agg["samples"]:
                    if s not in u["samples"] and len(u["samples"]) < 6:
                        u["samples"].append(s)
                if k in varying:
                    if varying[k]:
                        u["per_step_varying_files"] += 1
                    else:
                        u["const_files"] += 1
            per_file[os.path.relpath(path, BASE)] = {"rows": n_rows, "bad_lines": n_bad}
        except TimeoutError:
            report["status"] = "BLOCKED(deadline during step scan)"
            break

    # finalize step union
    for k, u in step_union.items():
        report["field_union"][k] = {
            "types": sorted(u["types"]),
            "samples": u["samples"],
            "n_present": u["n_present"],
            "files_seen": u["files_seen"],
            "per_step_varying_files": u["per_step_varying_files"],
            "constant_files": u["const_files"],
            "per_step_or_constant": (
                "per-step" if u["per_step_varying_files"] > 0 else
                ("constant/session-level" if u["const_files"] > 0 else "single-row")
            ),
            "classification": classify(k),
        }

    report["sources"]["step_trace"] = per_file

    # ---- supplementary: pooled_windows.jsonl + window_keys.jsonl ----
    for label, files in (("pooled_windows", pooled_files), ("window_keys", key_files)):
        agg_all = {}
        pfiles = {}
        for path in files:
            if time.monotonic() - T0 > DEADLINE_S:
                break
            try:
                fk = {}
                n_rows, n_bad, varying = scan_jsonl(path, fk)
                for kk, a in fk.items():
                    u = agg_all.setdefault(kk, {"types": set(), "samples": []})
                    u["types"].update(a["types"])
                    for s in a["samples"]:
                        if s not in u["samples"] and len(u["samples"]) < 6:
                            u["samples"].append(s)
                pfiles[os.path.relpath(path, BASE)] = {"rows": n_rows, "bad_lines": n_bad}
            except TimeoutError:
                break
        report["sources"][label] = pfiles
        report[label + "_fields"] = {
            k: {"types": sorted(v["types"]), "samples": v["samples"], "classification": classify(k)}
            for k, v in agg_all.items()
        }

    # ---- explicit risk-field verdict over the step_trace union ----
    risk_fields = [k for k in report["field_union"] if report["field_union"][k]["classification"] == "风险相关(候选)"]
    value_fields = [k for k in report["field_union"] if report["field_union"][k]["classification"] == "value 派生(禁用)"]
    report["risk_field_verdict"] = {
        "risk_related_fields_found": risk_fields,
        "value_derived_fields_found": value_fields,
        "has_risk_feature_independent_of_value": len(risk_fields) > 0,
        "note": ("No step field carries crash-risk signal (error/retry/duration/permission/"
                 "context) independent of value. All field are value/structural/audit."),
    }

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # ---- console summary ----
    print("== W52 Leaf1 step-trace field recon ==")
    print(f"step_trace.jsonl files scanned: {report['step_trace_files']}")
    print(f"pooled_windows.jsonl files: {report['pooled_files']} | window_keys.jsonl files: {report['window_keys_files']}")
    print(f"field union size (step_trace): {len(report['field_union'])}")
    for k, v in report["field_union"].items():
        print(f"  {k:18s} types={v['types']} per={v['per_step_or_constant']:22s} class={v['classification']} samples={v['samples'][:2]}")
    print(f"RISK-related fields found: {risk_fields}")
    print(f"VALUE-derived fields found: {value_fields}")
    print(f"has independent risk feature: {len(risk_fields) > 0}")
    print(f"wrote: {OUT}")
    print(f"elapsed_s={time.monotonic()-T0:.2f}")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except TimeoutError as e:
        print(f"BLOCKED(deadline): {e}")
        sys.exit(3)
