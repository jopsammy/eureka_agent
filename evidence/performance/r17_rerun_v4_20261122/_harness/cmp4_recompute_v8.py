import json
from collections import Counter

P = r'D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V8\samples.jsonl'
rows = [json.loads(l) for l in open(P, encoding='utf-8').read().splitlines() if l.strip()]


def nearest_rank(vals, pct):
    v = sorted(vals)
    n = len(v)
    if n == 0:
        return None
    import math
    k = max(1, math.ceil(pct / 100.0 * n))
    return v[k - 1]


def stats(vals):
    vals = [x for x in vals if x is not None]
    if not vals:
        return {"n": 0}
    return {
        "n": len(vals),
        "p50": nearest_rank(vals, 50),
        "p95": nearest_rank(vals, 95),
        "min": min(vals),
        "max": max(vals),
        "mean": round(sum(vals) / len(vals), 1),
    }


print("=== ATTEMPTS ===")
print("n_lines", len(rows))

print("\n=== RAW DISTRIBUTIONS ===")
for f in ("verdict", "valid", "natural_completion", "invalid_class", "invalid_reason",
          "t_ui_basis", "pointer_mode", "dom_click_used", "trusted_n",
          "terminal_count", "hit_inAnchor", "t_stop_from_trusted", "identity_scope"):
    print(f, dict(Counter(r.get(f) for r in rows)))

# --- Independent validity per CONTRACT_V4 §5 (strict), then apply completed-bucket natural exclusion ---
def base_contract_valid(r):
    return (
        r.get('verdict') == 'PASS'
        and r.get('pointer_mode') == 'real'
        and r.get('dom_click_used') is False
        and (r.get('trusted_n') or 0) >= 2
        and r.get('hit_inAnchor') is True
        and r.get('t_stop_from_trusted') is True
        and r.get('terminal_count') == 1
        and r.get('D_total') is not None
        and (r.get('max_node') is not None and r.get('max_node') >= 10)
        and (r.get('identity_ms') is not None and r.get('identity_ms') <= 2)
    )

strict = [r for r in rows if base_contract_valid(r)]
# natural exclusion (completed bucket human ruling: natural_completion not KPI)
valid = [r for r in strict if not r.get('natural_completion')]
natural = [r for r in rows if r.get('natural_completion')]
print("\n=== VALIDITY ===")
print("strict_contract5_valid (before natural exclusion):", len(strict))
print("valid_after_natural_exclusion (KPI):", len(valid))
print("natural_completion_n:", len(natural))
print("strict_but_natural (would have been valid w/o exclusion):",
      [r['case_id'] for r in strict if r.get('natural_completion')])
print("natural cases:", [r['case_id'] for r in natural])

print("\n=== INVALID BY CLASS (stored vs recomputed) ===")
stored_invalid = dict(Counter(r.get('invalid_class') for r in rows if not r.get('natural_completion') and not r.get('valid')))
print("recomputed invalid_by_class(excl natural):", json.dumps(stored_invalid, sort_keys=True))

print("\n=== D_total / identity / max_node (KPI valid only) ===")
D = [r.get('D_total') for r in valid]
print("D_total:", stats(D))
print("D_total_values:", sorted(D))
print("identity_ms:", stats([r.get('identity_ms') for r in valid]))
print("max_node:", stats([r.get('max_node') for r in valid]))

print("\n=== F1: dom_flip_missing / interrupted t_ui_basis ===")
domflip = [r for r in rows if (r.get('invalid_class') == 'invalid(dom_flip_missing)') or (r.get('invalid_reason') == 'no_terminal_dom_flip_observed')]
print("invalid(dom_flip_missing) n:", sum(1 for r in rows if r.get('invalid_class') == 'invalid(dom_flip_missing)'))
print("raw no_terminal_dom_flip_observed n:", sum(1 for r in rows if r.get('invalid_reason') == 'no_terminal_dom_flip_observed' or r.get('root_dom_no_flip') is True))
print("root_dom_no_flip True n:", sum(1 for r in rows if r.get('root_dom_no_flip') is True))
print("root_dom_state_at_flip:", dict(Counter(r.get('root_dom_state_at_flip') for r in rows)))
print("interrupted t_ui_basis:", dict(Counter(r.get('t_ui_basis') for r in rows if r.get('invalid_reason') == 'interrupted')))

print("\n=== REAL POINTER over FULL V8 ===")
print("pointer_mode real:", sum(1 for r in rows if r.get('pointer_mode') == 'real'), "/", len(rows))
print("dom_click_used True:", sum(1 for r in rows if r.get('dom_click_used') is True))
print("pointer_not_real:", [r['case_id'] for r in rows if r.get('invalid_class') == 'invalid(pointer_not_real)'])
print("valid real/trusted>=2/inAnchor/dom_click=false/pointer__:",
      sum(1 for r in valid if r.get('pointer_mode') == 'real' and (r.get('trusted_n') or 0) >= 2 and r.get('hit_inAnchor') is True and r.get('dom_click_used') is False))

print("\n=== segment count ===")
print("segments:", dict(Counter(r.get('segment') for r in rows)))