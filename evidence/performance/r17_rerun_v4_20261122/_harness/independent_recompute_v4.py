"""Independent comparison-leaf recompute (read-only over samples.jsonl).

Writes JSON to _harness/independent_recompute_v4.json. Does not mutate samples,
SUMMARY, or any product/public/current-note/dev-77/shared face.

Nearest-rank percentile: rank = ceil(q/100 * n), index = rank - 1.
valid_n is taken from the frozen per-sample `valid` flag (never re-derived into it);
a separate audit compares the flag against CONTRACT_V4 §5 without modifying it.
"""
import json
import math
import statistics
import collections
import hashlib
from pathlib import Path

ROOT = Path(r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122")
RUNS = ROOT / "runs"
GROUPS = {
    "R17_ROOT_N21V4": RUNS / "R17_ROOT_N21V4" / "samples.jsonl",
    "R17_ROOT_N21_PROBE": RUNS / "R17_ROOT_N21_PROBE" / "samples.jsonl",
    "P5_SS_N21V4": RUNS / "P5_SS_N21V4" / "samples.jsonl",
}


def pctl(vals, q):
    s = sorted(vals)
    if not s:
        return None
    k = max(1, math.ceil(q / 100.0 * len(s)))
    return s[k - 1]


def dist(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return {"n": 0}
    return {
        "n": len(vals),
        "p50": pctl(vals, 50),
        "p95": pctl(vals, 95),
        "min": min(vals),
        "max": max(vals),
        "mean": round(statistics.fmean(vals), 6),
    }


def contract_valid(r):
    """CONTRACT_V4 §5. For root arm max_node>=10; child arm same field is used
    by the harness (the contract notes the child arm does not require the >=10
    representativeness gate, but the frozen samples carry the same field)."""
    return (
        r.get("verdict") == "PASS"
        and r.get("pointer_mode") == "real"
        and r.get("dom_click_used") is False
        and (r.get("trusted_n") or 0) >= 2
        and r.get("hit_inAnchor") is True
        and r.get("t_stop_from_trusted") is True
        and r.get("terminal_count") == 1
        and r.get("D_total") is not None
        and (r.get("max_node") is not None and r.get("max_node") >= 10)
        and (r.get("identity_ms") is not None and r.get("identity_ms") <= 2)
    )


out = {
    "schema": "r17.rerun_v4.independent_recompute.v1",
    "role": "independent comparison leaf CMP (V4)",
    "percentile_method": "nearest-rank: rank=ceil(q/100*n), index=rank-1",
    "groups": {},
}

for gname, path in GROUPS.items():
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    valid = [r for r in rows if r.get("valid") is True]
    d = dist([r.get("D_total") for r in valid])
    ident_vals = [r.get("identity_ms") for r in valid if r.get("identity_ms") is not None]
    identity = dist(ident_vals)
    identity["le_2ms_count"] = sum(1 for v in ident_vals if v is not None and v <= 2)
    ptr = {
        "pointer_mode_real": sum(1 for r in rows if r.get("pointer_mode") == "real"),
        "trusted_n_ge_2": sum(1 for r in rows if (r.get("trusted_n") or 0) >= 2),
        "hit_inAnchor_true": sum(1 for r in rows if r.get("hit_inAnchor") is True),
        "dom_click_used_false": sum(1 for r in rows if r.get("dom_click_used") is False),
        "pointer_not_real": sum(1 for r in rows if r.get("pointer_mode") != "real"),
    }
    ptr_valid = {
        "pointer_mode_real": sum(1 for r in valid if r.get("pointer_mode") == "real"),
        "trusted_n_ge_2": sum(1 for r in valid if (r.get("trusted_n") or 0) >= 2),
        "hit_inAnchor_true": sum(1 for r in valid if r.get("hit_inAnchor") is True),
        "dom_click_used_false": sum(1 for r in valid if r.get("dom_click_used") is False),
        "pointer_not_real": sum(1 for r in valid if r.get("pointer_mode") != "real"),
    }
    mism = [
        {"case_id": r.get("case_id"), "valid_flag": r.get("valid"), "contract_valid": contract_valid(r)}
        for r in rows
        if bool(r.get("valid")) != bool(contract_valid(r))
    ]
    invalid_rows = [r for r in rows if r.get("valid") is not True]
    out["groups"][gname] = {
        "samples_path": str(path),
        "samples_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "attempts": len(rows),
        "valid_n": len(valid),
        "invalid_n": len(invalid_rows),
        "verdict_counts": dict(collections.Counter(str(r.get("verdict")) for r in rows)),
        "invalid_by_reason": dict(
            collections.Counter(
                str(r.get("invalid_reason") or r.get("reason") or "<none>") for r in invalid_rows
            )
        ),
        "invalid_by_class": dict(
            collections.Counter(str(r.get("invalid_class")) for r in invalid_rows)
        ),
        "D_total_ms": d,
        "identity_ms": identity,
        "pointer_audit_all_attempts": ptr,
        "pointer_audit_valid_samples": ptr_valid,
        "valid_flag_vs_contract_5_mismatches": mism,
        "valid_case_ids": [r.get("case_id") for r in valid],
        "valid_target_sessions": sorted({str(r.get("target_session")) for r in valid}),
    }

target = ROOT / "_harness" / "independent_recompute_v4.json"
target.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: {"attempts": v["attempts"], "valid_n": v["valid_n"],
                      "D_total_ms": v["D_total_ms"], "identity_ms": v["identity_ms"],
                      "mismatches": len(v["valid_flag_vs_contract_5_mismatches"])}
                  for k, v in out["groups"].items()}, ensure_ascii=False, indent=1))
print("wrote", target)
