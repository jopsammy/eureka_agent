"""CMP2 independent recompute for R17_ROOT_N21V6 (read-only over samples).

Role: independent comparison leaf CMP2 (does not audit its own execution; only
reads frozen evidence and writes the V4 test-domain report artifacts).

Writes _harness/cmp2_recompute_v6.json. Does not mutate samples, SUMMARY,
RECOMPUTE, product, public, current-note, dev-77, shared faces, or Cherry.
Does not start/stop any stack.

Nearest-rank percentile: rank = ceil(q/100*n), index = rank-1.
valid_n is taken from the frozen per-sample `valid` flag; a separate audit
re-derives the CONTRACT_V4 §5 predicate WITHOUT modifying the stored flag.
"""
import json
import math
import statistics
import collections
import hashlib
from pathlib import Path

ROOT = Path(r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122")
RUN = ROOT / "runs" / "R17_ROOT_N21V6"


def load_jsonl(p):
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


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


def contract_valid_root(r):
    """CONTRACT_V4 §5 for the root arm (R17)."""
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


rows = load_jsonl(RUN / "samples.jsonl")
valid = [r for r in rows if r.get("valid") is True]
invalid = [r for r in rows if r.get("valid") is not True]

d = dist([r.get("D_total") for r in valid])
ident_vals = [r.get("identity_ms") for r in valid if r.get("identity_ms") is not None]
identity = dist(ident_vals)
identity["le_2ms_count"] = sum(1 for v in ident_vals if v is not None and v <= 2)
identity["identity_basis"] = sorted({str(r.get("identity_basis")) for r in valid})
identity["identity_scope"] = sorted({str(r.get("identity_scope")) for r in valid})

max_node_all = [r.get("max_node") for r in rows if r.get("max_node") is not None]
max_node_valid = [r.get("max_node") for r in valid if r.get("max_node") is not None]

pointer_all = {
    "pointer_mode_real": sum(1 for r in rows if r.get("pointer_mode") == "real"),
    "trusted_n_ge_2": sum(1 for r in rows if (r.get("trusted_n") or 0) >= 2),
    "hit_inAnchor_true": sum(1 for r in rows if r.get("hit_inAnchor") is True),
    "dom_click_used_false": sum(1 for r in rows if r.get("dom_click_used") is False),
    "pointer_not_real": sum(1 for r in rows if r.get("pointer_mode") != "real"),
}
pointer_valid = {
    "pointer_mode_real": sum(1 for r in valid if r.get("pointer_mode") == "real"),
    "trusted_n_ge_2": sum(1 for r in valid if (r.get("trusted_n") or 0) >= 2),
    "hit_inAnchor_true": sum(1 for r in valid if r.get("hit_inAnchor") is True),
    "dom_click_used_false": sum(1 for r in valid if r.get("dom_click_used") is False),
    "pointer_not_real": sum(1 for r in valid if r.get("pointer_mode") != "real"),
}

mism = [
    {
        "case_id": r.get("case_id"),
        "valid_flag": r.get("valid"),
        "contract_valid": contract_valid_root(r),
        "verdict": r.get("verdict"),
        "invalid_class": r.get("invalid_class"),
        "invalid_reason": r.get("invalid_reason"),
    }
    for r in rows
    if bool(r.get("valid")) != bool(contract_valid_root(r))
]

invalid_by_class = collections.Counter(str(r.get("invalid_class")) for r in invalid)
invalid_by_reason = collections.Counter(
    str(r.get("invalid_reason") or r.get("reason") or "<none>") for r in invalid
)

# t_ui_basis distribution (oracle version isolation evidence)
tuib_all = collections.Counter(str(r.get("t_ui_basis")) for r in rows)
tuib_valid = collections.Counter(str(r.get("t_ui_basis")) for r in valid)

# dom_flip_missing subclasses
domflip = {}
for r in invalid:
    if r.get("invalid_class") == "invalid(dom_flip_missing)":
        key = "root_dom_no_flip=%s|root_dom_state=%s|target_terminal_count=%s" % (
            r.get("root_dom_no_flip"),
            r.get("root_dom_state_at_flip"),
            r.get("target_terminal_count"),
        )
        domflip[key] = domflip.get(key, 0) + 1

# Per-sample audit table
per_sample = []
for r in rows:
    per_sample.append(
        {
            "case_id": r.get("case_id"),
            "segment": r.get("segment"),
            "verdict": r.get("verdict"),
            "valid": r.get("valid"),
            "contract_valid": contract_valid_root(r),
            "invalid_class": r.get("invalid_class"),
            "invalid_reason": r.get("invalid_reason"),
            "D_total": r.get("D_total"),
            "identity_ms": r.get("identity_ms"),
            "identity_basis": r.get("identity_basis"),
            "max_node": r.get("max_node"),
            "terminal_count": r.get("terminal_count"),
            "terminal_reason": r.get("terminal_reason"),
            "t_ui_basis": r.get("t_ui_basis"),
            "root_dom_state_at_flip": r.get("root_dom_state_at_flip"),
            "root_dom_no_flip": r.get("root_dom_no_flip"),
            "target_terminal_count": r.get("target_terminal_count"),
            "pointer_mode": r.get("pointer_mode"),
            "trusted_n": r.get("trusted_n"),
            "hit_inAnchor": r.get("hit_inAnchor"),
            "dom_click_used": r.get("dom_click_used"),
            "t_stop_from_trusted": r.get("t_stop_from_trusted"),
        }
    )

out = {
    "schema": "r17.rerun_v4.cmp2_recompute_v6.v1",
    "role": "independent comparison leaf CMP2 (V6 root-stop)",
    "oracle_version_label": "v4b",
    "percentile_method": "nearest-rank: rank=ceil(q/100*n), index=rank-1",
    "samples_path": str(RUN / "samples.jsonl"),
    "samples_sha256": hashlib.sha256((RUN / "samples.jsonl").read_bytes()).hexdigest(),
    "attempts": len(rows),
    "valid_n": len(valid),
    "invalid_n": len(invalid),
    "verdict_counts": dict(collections.Counter(str(r.get("verdict")) for r in rows)),
    "invalid_by_class": dict(invalid_by_class),
    "invalid_by_reason": dict(invalid_by_reason),
    "dom_flip_missing_subclasses": domflip,
    "D_total_ms": d,
    "D_total_values": sorted(r.get("D_total") for r in valid),
    "identity_ms": identity,
    "max_node_all": dict(collections.Counter(str(v) for v in max_node_all)),
    "max_node_valid": dict(collections.Counter(str(v) for v in max_node_valid)),
    "max_node_dist_all": dist(max_node_all),
    "max_node_dist_valid": dist(max_node_valid),
    "t_ui_basis_all": dict(tuib_all),
    "t_ui_basis_valid": dict(tuib_valid),
    "pointer_audit_all_attempts": pointer_all,
    "pointer_audit_valid_samples": pointer_valid,
    "valid_flag_vs_contract_5_mismatches": mism,
    "valid_case_ids": [r.get("case_id") for r in valid],
    "invalid_case_ids": [r.get("case_id") for r in invalid],
    "per_sample_audit": per_sample,
}

target = ROOT / "_harness" / "cmp2_recompute_v6.json"
target.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(
    {
        "attempts": out["attempts"],
        "valid_n": out["valid_n"],
        "invalid_by_class": out["invalid_by_class"],
        "D_total_ms": out["D_total_ms"],
        "identity_ms": {k: out["identity_ms"][k] for k in ("n", "p50", "max", "le_2ms_count")},
        "max_node_all": out["max_node_all"],
        "max_node_valid": out["max_node_valid"],
        "t_ui_basis_valid": out["t_ui_basis_valid"],
        "pointer_all": out["pointer_audit_all_attempts"],
        "pointer_valid": out["pointer_audit_valid_samples"],
        "mismatches": len(mism),
    },
    ensure_ascii=False, indent=1,
))
print("wrote", target)
