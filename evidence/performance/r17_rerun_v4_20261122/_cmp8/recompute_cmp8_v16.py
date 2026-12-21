import json, math, os, hashlib

BASE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(BASE, "runs", "R17_ROOT_N21V16")

def load_jsonl(p):
    out = []
    with open(p, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out

samples = load_jsonl(os.path.join(RUN, "samples.jsonl"))
segments = load_jsonl(os.path.join(RUN, "segments.jsonl"))
summary = json.load(open(os.path.join(RUN, "SUMMARY.json"), encoding="utf-8"))

def nearest_rank(sorted_vals, pct):
    n = len(sorted_vals)
    if n == 0:
        return None
    k = max(1, math.ceil(pct / 100.0 * n))
    return sorted_vals[k - 1]

def stats(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return {"n": 0}
    s = sorted(vals)
    return {
        "n": len(s),
        "min": s[0], "max": s[-1],
        "p50": nearest_rank(s, 50), "p95": nearest_rank(s, 95),
        "mean": round(sum(s) / len(s), 4),
    }

# --- independent recompute ---
attempts = len(samples)
valid = [s for s in samples if s.get("valid") is True]
valid_n = len(valid)
invalid = [s for s in samples if s.get("valid") is not True]
natural = [s for s in samples if s.get("natural_completion") is True]
dom_succ = [s for s in samples if s.get("dom_succeeded_vs_interrupted") is True]

# invalid classes: prefer invalid_class field else invalid_reason
inv_class = {}
inv_reason = {}
for s in invalid:
    c = s.get("invalid_class") or ("other:" + str(s.get("invalid_reason")))
    inv_class[c] = inv_class.get(c, 0) + 1
    r = s.get("invalid_reason") or "none"
    inv_reason[r] = inv_reason.get(r, 0) + 1

D = [s.get("D_total") for s in valid]
Dstats = stats(D)
id_ms = [s.get("identity_ms") for s in valid]
idstats = stats(id_ms)
maxn = [s.get("max_node") for s in valid]
maxnstats = stats(maxn)
wall = [s.get("wall_actual_s") for s in samples]
wallstats = stats(wall)

# --- per-sample §5 check ---
CHECK_FIELDS = {
    "verdict_PASS": lambda s: s.get("verdict") == "PASS",
    "pointer_mode_real": lambda s: s.get("pointer_mode") == "real",
    "dom_click_used_false": lambda s: s.get("dom_click_used") is False,
    "trusted_n_ge2": lambda s: (s.get("trusted_n") or 0) >= 2,
    "hit_inAnchor_true": lambda s: s.get("hit_inAnchor") is True,
    "t_stop_from_trusted_true": lambda s: s.get("t_stop_from_trusted") is True,
    "terminal_count_eq1": lambda s: s.get("terminal_count") == 1,
    "D_total_not_none": lambda s: s.get("D_total") is not None,
    "max_node_ge10": lambda s: (s.get("max_node") or 0) >= 10,
    "identity_le2": lambda s: s.get("identity_ms") is not None and s.get("identity_ms") <= 2,
}
valid_checks = {}
for s in valid:
    fails = [k for k, fn in CHECK_FIELDS.items() if not fn(s)]
    valid_checks[s["case_id"]] = {"pass_all": len(fails) == 0, "fails": fails}

def true_count(field):
    return sum(1 for s in samples if s.get(field) is True)

# valid terminal interrupted check
valid_term = {}
for s in valid:
    tr = s.get("terminal_reason")
    valid_term[tr] = valid_term.get(tr, 0) + 1

# real-pointer aggregate over all attempts
real_counts = {
    "pointer_mode_real": sum(1 for s in samples if s.get("pointer_mode") == "real"),
    "trusted_n_ge2": sum(1 for s in samples if (s.get("trusted_n") or 0) >= 2),
    "hit_inAnchor_true": sum(1 for s in samples if s.get("hit_inAnchor") is True),
    "dom_click_used_false": sum(1 for s in samples if s.get("dom_click_used") is False),
    "all_four": sum(1 for s in samples if s.get("pointer_mode")=="real" and (s.get("trusted_n") or 0)>=2 and s.get("hit_inAnchor") is True and s.get("dom_click_used") is False),
    "dom_click_used_true": sum(1 for s in samples if s.get("dom_click_used") is True),
}

out = {
    "source": "independent recompute from samples.jsonl",
    "attempts": attempts,
    "valid_n": valid_n,
    "invalid_n": len(invalid),
    "natural_n": len(natural),
    "natural_cases": [s["case_id"] for s in natural],
    "dom_succeeded_vs_interrupted_n": len(dom_succ),
    "dom_succeeded_vs_interrupted_cases": [s["case_id"] for s in dom_succ],
    "invalid_by_class": inv_class,
    "invalid_by_reason": inv_reason,
    "D_total_stats": Dstats,
    "identity_stats": idstats,
    "max_node_stats": maxnstats,
    "case_seconds_stats_all_attempts": wallstats,
    "valid_terminal_reason": valid_term,
    "valid_all_interrupted": all(s.get("terminal_reason") == "interrupted" for s in valid),
    "pointer_counts_all_attempts": real_counts,
    "valid_checks_fail_count": sum(1 for v in valid_checks.values() if not v["pass_all"]),
    "valid_checks_fails": {k: v for k, v in valid_checks.items() if not v["pass_all"]},
    "per_case": [
        {
            "case_id": s["case_id"], "seg": s.get("segment"),
            "verdict": s.get("verdict"), "valid": s.get("valid"),
            "invalid_class": s.get("invalid_class"), "invalid_reason": s.get("invalid_reason"),
            "D_total": s.get("D_total"), "identity_ms": s.get("identity_ms"),
            "max_node": s.get("max_node"), "terminal_count": s.get("terminal_count"),
            "terminal_reason": s.get("terminal_reason"),
            "wall_s": s.get("wall_actual_s"), "t_ui_basis": s.get("t_ui_basis"),
            "root_dom_state_at_flip": s.get("root_dom_state_at_flip"),
            "dom_succeeded_vs_interrupted": s.get("dom_succeeded_vs_interrupted"),
            "natural_completion": s.get("natural_completion"),
        } for s in samples
    ],
    "segments_recomputed": [
        {"segment": seg.get("segment"), "cases": seg.get("case_ids"),
         "valid_n": seg.get("valid_n"), "invalid_by_class": seg.get("invalid_by_class"),
         "stop_reason": seg.get("stop_reason")} for seg in segments
    ],
}

# --- compare to SUMMARY ---
cmp = {}
def cmp_field(name, mine, theirs):
    cmp[name] = {"mine": mine, "summary": theirs, "match": mine == theirs}

cmp_field("count_attempted", attempts, summary.get("count_attempted"))
cmp_field("valid_n", valid_n, summary.get("valid_n"))
cmp_field("invalid_n", len(invalid), summary.get("invalid_n"))
cmp_field("invalid_by_class", inv_class, summary.get("invalid_by_class"))
cmp_field("invalid_raw_by_reason", inv_reason, summary.get("invalid_raw_by_reason"))
cmp_field("natural_completion_n", len(natural), summary.get("natural_completion_n"))
cmp_field("dom_succeeded_vs_interrupted_n", len(dom_succ), summary.get("dom_succeeded_vs_interrupted_n"))
cmp_field("D_total_ms", Dstats, summary.get("D_total_ms"))
cmp_field("identity_ms", idstats, summary.get("identity_ms"))
cmp_field("max_node_ms", maxnstats, summary.get("max_node_ms"))
cmp_field("case_seconds", wallstats, summary.get("case_seconds"))
cmp_field("segments_n", len(segments), summary.get("segments_n"))
out["compare_to_summary"] = cmp
out["compare_mismatches"] = [k for k, v in cmp.items() if not v["match"]]

# case_id set
out["case_id_count"] = len(set(s["case_id"] for s in samples))
out["case_ids"] = sorted(set(s["case_id"] for s in samples))

# sha of inputs
def sha(p):
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return h
for fn in ["samples.jsonl", "segments.jsonl", "SUMMARY.json"]:
    out["sha256_" + fn] = sha(os.path.join(RUN, fn))

print(json.dumps(out, ensure_ascii=False, indent=1))
with open(os.path.join(BASE, "_cmp8_recompute_v16.out.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
