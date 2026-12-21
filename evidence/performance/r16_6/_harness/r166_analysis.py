# -*- coding: utf-8 -*-
"""R16.6 pure analysis layer (no IO, no live instance, no product code).

Every function here is a deterministic transform over `case.json`-shaped dicts so that
BOTH the live aggregator (`run_r166.py --aggregate`) and the synthetic self-test
(`selftest_r166.py`) exercise the SAME code. That is the anti-tautology device for the
aggregation/stratification/paint/identity/paired faces.

Missing data contract (enforced by red-first): a missing face is `None` + an explicit
`null_reason`. It is NEVER coerced to 0 / False, and it never counts as a denominator.
"""
from __future__ import annotations

IDENTITY_TOL_MS = 2.0          # guidance §5.1 item 4 (hard per-sample gate)
OBSERVER_DIFF_MS = 15.0       # guidance §2 item 5 / §5.1 item 1
C2_TOTAL_GAIN_MS = 90.0       # guidance §5.2 item 2
C2_DDOM_GAIN_MS = 45.0        # guidance §5.2 item 2
PAINT_ABS_MS = 15.0           # guidance §5.3 (<=15ms)
PAINT_REL = 0.05              # guidance §5.3 (<=5%)
PAINT_HIT_RATE = 0.90         # guidance §5.3 (>=90%)
REP_MIN_NODES = 10            # R16.6 H-T representative-tree gate
REP_MIN_LABELS = 2            # fullscreen labels (depth-1 branches)


def representative_tree_gate(node_count, label_count):
    """H-T gate: representative tree must have >=10 nodes and >=2 fullscreen labels."""
    n = num(node_count)
    l = num(label_count)
    ok = (n is not None and l is not None
          and n >= REP_MIN_NODES and l >= REP_MIN_LABELS)
    return {"ok": bool(ok), "node_count": node_count, "label_count": label_count,
            "min_nodes": REP_MIN_NODES, "min_labels": REP_MIN_LABELS,
            "reason": (None if ok else
                       "representative_tree_gate:node_count=%s,label_count=%s"
                       % (node_count, label_count))}


def root_mode_decision(root_mode, root_session_id):
    """`--root-mode new` MUST ignore --root-session-id (legacy path byte-identical)."""
    mode = str(root_mode or "new").strip().lower()
    sid = str(root_session_id or "").strip()
    if mode != "existing":
        return {"mode": "new", "existing": False, "root_session_id": None,
                "ignored_root_session_id": (sid or None), "blocked": None}
    if not sid:
        return {"mode": "existing", "existing": False, "root_session_id": None,
                "ignored_root_session_id": None,
                "blocked": "root_session_id_required_for_existing"}
    return {"mode": "existing", "existing": True, "root_session_id": sid,
            "ignored_root_session_id": None, "blocked": None}


def existing_root_activation_verdict(item_present, clicked, aria_selected=None,
                                     selected_class=None, root_node_present=None):
    """Two independent activation witnesses: sidebar item state OR cluster root node."""
    if item_present is not True:
        return {"ok": False, "blocked": "root_session_not_in_sidebar",
                "witness": "item_absent"}
    if clicked is not True:
        return {"ok": False, "blocked": "root_session_click_failed",
                "witness": "click_failed"}
    aria = str(aria_selected or "").strip().lower() in ("true", "page", "1")
    active = bool(aria or selected_class is True or root_node_present is True)
    return {"ok": bool(active),
            "blocked": (None if active else "root_session_activate_timeout"),
            "witness": ("aside_selected" if (aria or selected_class is True)
                        else ("cluster_root_node" if root_node_present is True else "none"))}


def num(v):
    """Numeric or None. Booleans are never numbers here (they would fake 0/1)."""
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def percentile(values, q):
    """Linear-interpolation percentile (same convention as the R16.5 harness)."""
    vs = sorted(float(v) for v in values if num(v) is not None)
    if not vs:
        return None
    if len(vs) == 1:
        return vs[0]
    k = (len(vs) - 1) * (float(q) / 100.0)
    lo = int(k)
    hi = min(lo + 1, len(vs) - 1)
    frac = k - lo
    return vs[lo] + (vs[hi] - vs[lo]) * frac


def mean(values):
    vs = [float(v) for v in values if num(v) is not None]
    return (sum(vs) / len(vs)) if vs else None


def metric(case, path, default=None):
    """Dotted lookup; returns (value, null_reason) where null_reason may be None."""
    cur = case
    for part in str(path).split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return default, "missing_" + str(path)
    return cur, None


def cell_value(cell):
    if isinstance(cell, dict):
        return num(cell.get("value"))
    return num(cell)


def case_metric(case, name):
    return cell_value((case.get("metrics") or {}).get(name))


def case_c3_metric(case, name):
    return cell_value((case.get("c3") or {}).get(name))


# ------------------------------------------------------------------ identity
def identity_row(case):
    d_total = case_metric(case, "D_total")
    a_main = case_metric(case, "A_main")
    b_render = case_metric(case, "B_render")
    row = {"case": case.get("case"), "observer_mode": case.get("observer_mode"),
           "variant": case.get("variant"), "order_index": case.get("order_index"),
           "D_total": d_total, "A_main": a_main, "B_render": b_render,
           "sum_ms": None, "abs_err": None, "ok": None, "rel_ok": None,
           "null_reason": None}
    missing = [n for n, v in (("D_total", d_total), ("A_main", a_main),
                              ("B_render", b_render)) if v is None]
    if missing:
        row["null_reason"] = "missing_fields:" + ",".join(missing)
        return row
    s = round(a_main + b_render, 1)
    err = abs(s - d_total)
    row.update(sum_ms=s, abs_err=round(err, 1), ok=bool(err <= IDENTITY_TOL_MS),
               rel_ok=bool(err <= max(0.02 * abs(d_total), 1e-9)))
    return row


def identity_report(cases):
    rows = [identity_row(c) for c in cases]
    evaluable = [r for r in rows if r["ok"] is not None]
    return {"tol_ms": IDENTITY_TOL_MS, "n_cases": len(rows), "n_evaluable": len(evaluable),
            "n_failed": sum(1 for r in evaluable if not r["ok"]),
            "n_rel_failed": sum(1 for r in evaluable if not r["rel_ok"]),
            "max_abs_err": (max(r["abs_err"] for r in evaluable) if evaluable else None),
            "ok": (all(r["ok"] for r in evaluable) if evaluable else None),
            "rows": rows,
            "note": "2ms is the hard gate (spec §5.1-4); rel_ok is reported for reference only"}


# ------------------------------------------------------------------ validity / strata
def is_valid(case):
    return bool(case.get("valid"))


def reason_category(reason):
    r = str(reason or "").lower()
    if not r:
        return "no_reason"
    if "route_mismatch" in r:
        return "route_mismatch"
    if "ui_anchor_zero" in r or "fallback_target_not_in_window" in r or "observer_not_established" in r:
        return "ui_anchor_zero"
    if "resource" in r or "avail" in r or "rss" in r:
        return "resource"
    if "timeout" in r or "stall" in r or "wall" in r:
        return "timeout_stall"
    if "face" in r or "early" in r:
        return "face_early"
    if ("child_cherry_map_missing" in r or "no_fresh_busy_child" in r
            or "root_not_idle" in r or "inject_failed" in r
            or "modal" in r or "confirm_click" in r or "binding" in r):
        return "instrument_or_setup"
    return "other"


def strata_report(cases):
    buckets = {}
    for c in cases:
        if is_valid(c):
            continue
        cat = reason_category(c.get("sample_reason"))
        b = buckets.setdefault(cat, {"n": 0, "cases": [], "d_total": [], "d_dom_mo": [],
                                     "reasons": {}})
        b["n"] += 1
        b["cases"].append(c.get("case"))
        raw = str(c.get("sample_reason") or "none")
        b["reasons"][raw] = b["reasons"].get(raw, 0) + 1
        dt = case_metric(c, "D_total")
        if dt is not None:
            b["d_total"].append(dt)
        mo = case_c3_metric(c, "D_DOM_MO")
        if mo is not None:
            b["d_dom_mo"].append(mo)
    out = {}
    for cat, b in sorted(buckets.items()):
        out[cat] = {"n": b["n"], "cases": b["cases"], "reasons": b["reasons"],
                    "d_total_mean": (round(mean(b["d_total"]), 1)
                                     if b["d_total"] else None),
                    "d_total_n": len(b["d_total"]),
                    "d_dom_mo_mean": (round(mean(b["d_dom_mo"]), 1)
                                      if b["d_dom_mo"] else None),
                    "d_dom_mo_n": len(b["d_dom_mo"]),
                    "null_note": ("invalid samples carry no metrics by definition; "
                                  "means are null unless a partial metric survived")}
    valid = [c for c in cases if is_valid(c)]
    return {"attempted": len(cases), "valid": len(valid), "invalid": len(cases) - len(valid),
            "strata": out,
            "valid_d_total_mean": (round(mean([case_metric(c, "D_total") for c in valid
                                               if case_metric(c, "D_total") is not None]), 1)
                                   if valid else None),
            "note": "invalid samples are never counted in the denominator"}


# ------------------------------------------------------------------ paint (H-8)
def paint_rows(cases):
    rows = []
    for c in cases:
        if not is_valid(c):
            continue
        pi = c.get("paint_ind") or {}
        t_commit = num(pi.get("t_commit")) or num(c.get("t_commit"))
        t_ind_abs = num(pi.get("t_paint_ind_abs"))
        t_ind_rel = num(pi.get("t_paint_ind"))
        if t_ind_abs is None and t_ind_rel is not None and t_commit is not None:
            t_ind_abs = t_commit + t_ind_rel
        t_ind = t_ind_abs
        t_ui = num(c.get("t_ui"))
        raf = case_c3_metric(c, "D_DOM_paint")
        # PAINT-IND co-collects the existing rAF mark as a REFERENCE even in observer=off
        # (the mark is a product instrument; H-8 needs it in the same case). D_DOM_paint
        # itself stays null in OFF (observer_off_paint_mark_not_read) for the product face.
        _ref_abs = num(pi.get("t_paint_raf_abs"))
        if _ref_abs is not None and t_commit is not None:
            raf = round(_ref_abs - t_commit, 1)
        selfcheck = pi.get("selfcheck") or {}
        row = {"case": c.get("case"), "t_paint_ind": t_ind, "t_commit": t_commit,
               "t_ui": t_ui, "D_DOM_paint_raf": raf,
               "ind_gap_ms": (round(t_ind - t_commit, 1)
                              if (t_ind is not None and t_commit is not None) else None),
               "diff_ms": None, "abs_diff_ms": None, "abs_diff_rel": None,
               "hit_15ms": None, "hit_5pct": None, "hit": None,
               "post_mo_ms": (round(t_ind - t_ui, 1)
                              if (t_ind is not None and t_ui is not None) else None),
               "after_ui": pi.get("after_ui"),
               "selfcheck_ok": selfcheck.get("ok"),
               "null_reason": None}
        if t_ind is None:
            row["null_reason"] = pi.get("null_reason") or "t_paint_ind_missing"
            rows.append(row)
            continue
        if selfcheck.get("ok") is not True:
            row["null_reason"] = "paint_ind_selfcheck_failed"
            rows.append(row)
            continue
        if raf is None:
            row["null_reason"] = "D_DOM_paint_raf_missing"
            rows.append(row)
            continue
        if pi.get("after_ui") is not True:
            # a first differing screenshot before t_ui is almost certainly the confirm
            # modal closing, not the terminal state becoming visible -> not judgeable.
            row["null_reason"] = ("change_before_t_ui" if pi.get("after_ui") is False
                                  else "after_ui_unknown")
            rows.append(row)
            continue
        diff = round((t_ind - t_commit) - raf, 1)
        row.update(diff_ms=diff, abs_diff_ms=round(abs(diff), 1),
                   abs_diff_rel=(round(abs(diff) / abs(raf), 4) if raf else None),
                   hit_15ms=bool(abs(diff) <= PAINT_ABS_MS),
                   hit_5pct=bool(raf and abs(diff) <= PAINT_REL * abs(raf)))
        row["hit"] = bool(row["hit_15ms"] or row["hit_5pct"])
        rows.append(row)
    return rows


def paint_gate(hit, n):
    """<=15ms OR <=5%, >=90% samples. n==0 is UNDECIDABLE (never a silent PASS)."""
    if num(n) is None or n <= 0:
        return {"verdict": "UNDECIDABLE", "reason": "no_valid_paint_samples",
                "hit_rate": None, "n": 0}
    rate = round(float(hit) / float(n), 4)
    return {"verdict": ("PASS" if rate >= PAINT_HIT_RATE else "FAIL"),
            "reason": (None if rate >= PAINT_HIT_RATE
                       else "hit_rate_below_%g" % PAINT_HIT_RATE),
            "hit_rate": rate, "n": int(n), "threshold": PAINT_HIT_RATE}


def paint_report(cases):
    rows = paint_rows(cases)
    judged = [r for r in rows if r["hit"] is not None]
    n = len(judged)
    hit = sum(1 for r in judged if r["hit"])
    ind_vals = [r["ind_gap_ms"] for r in judged if r["ind_gap_ms"] is not None]
    raf_vals = [r["D_DOM_paint_raf"] for r in judged if r["D_DOM_paint_raf"] is not None]
    post = [r["post_mo_ms"] for r in judged if r["post_mo_ms"] is not None]
    return {"thresholds": {"abs_ms": PAINT_ABS_MS, "rel": PAINT_REL,
                           "hit_rate": PAINT_HIT_RATE},
            "n_rows": len(rows), "n_judged": n,
            "n_hit": hit, "n_miss": n - hit,
            "n_null": len(rows) - n,
            "gate": paint_gate(hit, n),
            "hit_rate": (round(hit / n, 4) if n else None),
            "p50_ind_gap_ms": percentile(ind_vals, 50),
            "p50_raf_ms": percentile(raf_vals, 50),
            "p50_post_mo_ms": percentile(post, 50),
            "p50_abs_diff_ms": percentile([r["abs_diff_ms"] for r in judged
                                           if r["abs_diff_ms"] is not None], 50),
            "null_reasons": _count([r["null_reason"] for r in rows if r["null_reason"]]),
            "rows": rows,
            "note": ("t_paint_ind is the first differing independent screenshot; its "
                     "timestamp is the upper bound (capture return time), so an "
                     "uncertainty is recorded per row by the probe")}


def _count(items):
    out = {}
    for x in items:
        out[str(x)] = out.get(str(x), 0) + 1
    return out


# ------------------------------------------------------------------ observer OFF/ON
def observer_gate(p50_diff, n):
    v = num(p50_diff)
    if v is None or not n:
        return {"verdict": "UNDECIDABLE", "reason": "no_paired_samples",
                "p50_diff_ms": None, "n": n or 0}
    within = abs(v) <= OBSERVER_DIFF_MS
    return {"verdict": ("WITHIN_15MS" if within else "EXCEEDS_15MS"),
            "off_is_product_baseline": True,
            "p50_diff_ms": v, "threshold_ms": OBSERVER_DIFF_MS, "n": n,
            "reason": (None if within else "observer_on_off_gap_exceeds_15ms_use_OFF")}


# ------------------------------------------------------------------ paired
def _variant_of(case):
    return case.get("variant") or ("obs_" + str(case.get("observer_mode") or "unknown"))


def _valid_sorted(cases, variant):
    vs = [c for c in cases if is_valid(c) and _variant_of(c) == variant]
    return sorted(vs, key=lambda c: (c.get("order_index") is None,
                                     c.get("order_index") if isinstance(c.get("order_index"), int)
                                     else 10 ** 9, c.get("idx") or 0))


def paired_report(cases, a_name=None, b_name=None, thresholds=None):
    """Interleave order is authoritative: pair i-th occurrence of A with i-th of B."""
    variants = sorted({_variant_of(c) for c in cases if is_valid(c)})
    if a_name is None or b_name is None:
        if len(variants) != 2:
            return {"pair": None, "variants": variants, "n_pairs": 0,
                    "verdict": "UNDECIDABLE",
                    "reason": "need_exactly_two_valid_variants_or_explicit_pair",
                    "pairs": []}
        a_name, b_name = variants[0], variants[1]
    a = _valid_sorted(cases, a_name)
    b = _valid_sorted(cases, b_name)
    pairs = []
    for i in range(min(len(a), len(b))):
        ca, cb = a[i], b[i]
        ta, tb = case_metric(ca, "D_total"), case_metric(cb, "D_total")
        ma, mb = case_c3_metric(ca, "D_DOM_MO"), case_c3_metric(cb, "D_DOM_MO")
        pairs.append({
            "pair_index": i,
            "a_case": ca.get("case"), "b_case": cb.get("case"),
            "order_index_a": ca.get("order_index"), "order_index_b": cb.get("order_index"),
            "D_total_a": ta, "D_total_b": tb,
            "D_total_diff": (round(tb - ta, 1)
                             if (ta is not None and tb is not None) else None),
            "D_DOM_MO_a": ma, "D_DOM_MO_b": mb,
            "D_DOM_MO_diff": (round(mb - ma, 1)
                              if (ma is not None and mb is not None) else None),
        })
    tds = [p["D_total_diff"] for p in pairs if p["D_total_diff"] is not None]
    mds = [p["D_DOM_MO_diff"] for p in pairs if p["D_DOM_MO_diff"] is not None]
    n = len(pairs)
    total_p50 = percentile(tds, 50)
    mo_p50 = percentile(mds, 50)
    thr = thresholds or {}
    total_need = num(thr.get("D_total_gain_ms"))
    mo_need = num(thr.get("D_DOM_MO_gain_ms"))
    # `diff = B - A`. A gain is negative (B faster). Compare the *gain* magnitude.
    total_gain = (-total_p50) if total_p50 is not None else None
    mo_gain = (-mo_p50) if mo_p50 is not None else None
    if n < 2:
        verdict, reason = "UNDECIDABLE", "n_pairs_lt_2"
    elif total_gain is None:
        verdict, reason = "UNDECIDABLE", "D_total_pairs_missing"
    elif total_need is not None and total_gain < total_need:
        verdict, reason = "FAIL", "D_total_gain_below_%gms" % total_need
    elif mo_need is not None and (mo_gain is None or mo_gain < mo_need):
        verdict, reason = "FAIL", "D_DOM_MO_gain_below_%gms" % mo_need
    else:
        verdict, reason = "PASS", None
    return {"pair": [a_name, b_name], "variants": variants, "n_pairs": n,
            "n_a": len(a), "n_b": len(b),
            "D_total_p50_a": percentile([case_metric(c, "D_total") for c in a], 50),
            "D_total_p50_b": percentile([case_metric(c, "D_total") for c in b], 50),
            "D_DOM_MO_p50_a": percentile([case_c3_metric(c, "D_DOM_MO") for c in a], 50),
            "D_DOM_MO_p50_b": percentile([case_c3_metric(c, "D_DOM_MO") for c in b], 50),
            "D_total_diff_p50": total_p50, "D_total_gain_p50": total_gain,
            "D_DOM_MO_diff_p50": mo_p50, "D_DOM_MO_gain_p50": mo_gain,
            "thresholds": {"D_total_gain_ms": total_need,
                           "D_DOM_MO_gain_ms": mo_need},
            "verdict": verdict, "reason": reason,
            "pairs": pairs,
            "note": "diff = B - A; gain = -(diff). Pairing is by per-variant occurrence "
                    "index (interleave order preserved); incomplete pairs are dropped."}


# ------------------------------------------------------------------ INSTR
INSTR_FIELDS = ("root_commit_count", "subtree_commit_count", "commit_seq",
                "instrument_seq", "runId", "terminalId")


def instr_row(case):
    ins = case.get("instr") or {}
    row = {"case": case.get("case"), "observer_mode": case.get("observer_mode")}
    for f in INSTR_FIELDS:
        cell = ins.get(f)
        if f in ("runId", "terminalId"):
            v = cell.get("value") if isinstance(cell, dict) else cell
        else:
            v = cell_value(cell) if isinstance(cell, dict) else cell
        reason = (cell.get("null_reason") if isinstance(cell, dict) else
                  (None if v is not None else "instr_missing"))
        row[f] = v
        row[f + "_null_reason"] = reason
    ns = ins.get("notify_sources") or {}
    row["notify_cluster"] = num(ns.get("cluster"))
    row["notify_session"] = num(ns.get("session"))
    row["notify_sources_null_reason"] = ns.get("null_reason")
    row["registry_listener_triggers"] = None
    row["registry_listener_null_reason"] = (ins.get("registry_listener") or {}).get("null_reason")
    row["hook_present"] = (ins.get("selfcheck") or {}).get("hook_present")
    return row


def instr_report(cases):
    rows = [instr_row(c) for c in cases if is_valid(c)]
    out = {"n_cases": len(rows), "fields": {}, "rows": rows}
    for f in INSTR_FIELDS:
        vals = [r[f] for r in rows if r[f] is not None]
        out["fields"][f] = {
            "n_values": len(vals),
            "n_null": len(rows) - len(vals),
            "p50": percentile(vals, 50),
            "values": vals,
            "null_reasons": _count([r[f + "_null_reason"] for r in rows
                                    if r[f] is None and r[f + "_null_reason"]]),
        }
    out["fields"]["notify_sources"] = {
        "cluster_values": [r["notify_cluster"] for r in rows if r["notify_cluster"] is not None],
        "session_values": [r["notify_session"] for r in rows if r["notify_session"] is not None],
        "n_null": sum(1 for r in rows if r["notify_cluster"] is None),
        "null_reasons": _count([r["notify_sources_null_reason"] for r in rows
                                if r["notify_cluster"] is None and r["notify_sources_null_reason"]]),
        "registry_listener": {"value": None,
                              "null_reason": "registry_listener_invocations_not_readonly_observable"},
    }
    out["hook_present_n"] = sum(1 for r in rows if r["hook_present"] is True)
    return out

# ------------------------------------------------------------------ red-first (R16.6)
def _mk_case(name, d_total=400.0, a_main=100.0, b_render=300.0, d_dom_mo=150.0,
             d_dom_paint=200.0, t_ui=1400.0, t_commit=1200.0, valid=True,
             reason=None, observer="off", variant="C0-OFF", order_index=0,
             paint_ind=None, instr=None):
    case = {
        "case": name, "idx": order_index, "valid": bool(valid),
        "sample_status": "OK" if valid else "UNDECIDABLE",
        "sample_reason": reason,
        "observer_mode": observer, "variant": variant, "order_index": order_index,
        "t_ui": t_ui, "t_commit": t_commit,
        "metrics": {"D_total": d_total, "A_main": a_main, "B_render": b_render,
                    "D_commit": 50.0, "D_DOM": d_dom_mo},
        "c3": {"D_DOM_MO": {"value": d_dom_mo, "null_reason": None},
               "D_DOM_paint": ({"value": d_dom_paint, "null_reason": None}
                               if d_dom_paint is not None
                               else {"value": None, "null_reason": "observer_off_paint_mark_not_read"}),
               "identity": {"evaluable": True,
                            "ok": abs((a_main + b_render) - d_total) <= IDENTITY_TOL_MS,
                            "abs_err": abs((a_main + b_render) - d_total)}},
    }
    if paint_ind is not None:
        case["paint_ind"] = paint_ind
    if instr is not None:
        case["instr"] = instr
    return case


def _paint_case(name, ind_gap, raf, selfcheck_ok=True, after_ui=True):
    return _mk_case(name, d_dom_paint=raf,
                    paint_ind={"enabled": True, "t_paint_ind": ind_gap, "t_paint_ind_abs": 1200.0 + ind_gap,
                               "t_commit": 1200.0, "after_ui": after_ui,
                               "uncertainty_ms": 6.0,
                               "selfcheck": {"ok": selfcheck_ok, "bytes_ok": selfcheck_ok,
                                             "hash_ok": selfcheck_ok, "clip_ok": selfcheck_ok}})


def _instr_case(name, root=4, sub=2, cluster=3, session=2, commit_seq=1):
    return _mk_case(name, instr={
        "root_commit_count": {"value": root,
                              "null_reason": None if root is not None else "no_react_devtools_global_hook"},
        "subtree_commit_count": {"value": sub,
                                 "null_reason": None if sub is not None else "no_react_devtools_global_hook"},
        "instrument_seq": {"value": 9, "null_reason": None},
        "commit_seq": {"value": commit_seq,
                       "null_reason": None if commit_seq is not None else "f02seq_not_captured"},
        "notify_sources": {"cluster": cluster, "session": session,
                           "null_reason": (None if (cluster is not None and session is not None)
                                           else "instr_not_installed")},
        "runId": {"value": "run-1", "null_reason": None},
        "terminalId": {"value": "term-1", "null_reason": None},
        "selfcheck": {"hook_present": True},
    })


def redfirst():
    """Two-run RED/GREEN for EVERY R16.6 analysis gate used to judge live evidence."""
    checks = []

    def run(name, fn, mode):
        try:
            fn()
            ok = (mode == "GREEN")
            detail = None if ok else "expected AssertionError in RED, none raised"
        except AssertionError as exc:
            ok = (mode == "RED")
            detail = str(exc)[:200]
        except Exception as exc:  # noqa: BLE001
            ok = False
            detail = "%s:%s" % (type(exc).__name__, str(exc)[:160])
        checks.append({"name": name, "mode": mode, "ok": bool(ok), "detail": detail})

    # ---- paint: t_paint_ind presence / 15ms / 5% / 90% gate ---------------------
    def green_paint_within_15():
        rep = paint_report([_paint_case("p1", 210.0, 200.0)])
        assert rep["n_judged"] == 1 and rep["rows"][0]["hit_15ms"] is True, rep
        assert rep["gate"]["verdict"] == "PASS", rep["gate"]

    def red_paint_missing_as_zero():
        bad = _mk_case("p0", paint_ind={"enabled": True, "t_paint_ind": None,
                                        "null_reason": "screenshot_unavailable",
                                        "selfcheck": {"ok": False}})
        rep = paint_report([bad])
        assert rep["n_judged"] == 1, "missing t_paint_ind must NOT be judged (got %r)" % rep

    def green_paint_within_5pct():
        rep = paint_report([_paint_case("p5", 2100.0, 2000.0)])
        row = rep["rows"][0]
        assert row["hit_15ms"] is False and row["hit_5pct"] is True and row["hit"] is True, row

    def green_paint_gate_90():
        cases = [_paint_case("g%d" % i, 205.0, 200.0) for i in range(9)]
        cases.append(_paint_case("gm", 400.0, 200.0))
        rep = paint_report(cases)
        assert rep["n_judged"] == 10 and rep["gate"]["verdict"] == "PASS", rep["gate"]

    def red_paint_gate_below_90():
        cases = [_paint_case("b%d" % i, 205.0, 200.0) for i in range(5)]
        cases += [_paint_case("bm%d" % i, 400.0, 200.0) for i in range(5)]
        rep = paint_report(cases)
        assert rep["gate"]["verdict"] == "PASS", "5/10 hit rate must NOT pass the 90%% gate"

    # ---- instr: root/subtree commit, notify, commit_seq ------------------------
    def green_instr_values():
        rep = instr_report([_instr_case("i1")])
        assert rep["fields"]["root_commit_count"]["p50"] == 4.0, rep["fields"]
        assert rep["fields"]["subtree_commit_count"]["p50"] == 2.0, rep["fields"]
        assert rep["fields"]["notify_sources"]["cluster_values"] == [3.0], rep["fields"]
        assert rep["fields"]["commit_seq"]["p50"] == 1.0, rep["fields"]

    def red_root_cc_missing_zero():
        rep = instr_report([_instr_case("i0", root=None)])
        assert rep["fields"]["root_commit_count"]["n_values"] == 1, \
            "missing root_commit_count must not be counted as a value"

    def red_subtree_cc_missing_zero():
        rep = instr_report([_instr_case("i0b", sub=None)])
        assert rep["fields"]["subtree_commit_count"]["n_values"] == 1, \
            "missing subtree_commit_count must not be counted as a value"

    def red_notify_missing_zero():
        rep = instr_report([_mk_case("i2", instr={})])
        assert rep["fields"]["notify_sources"]["cluster_values"], \
            "missing notify sources must not produce a 0 value"

    def red_commit_seq_missing_zero():
        rep = instr_report([_instr_case("i3", commit_seq=None)])
        assert rep["fields"]["commit_seq"]["n_values"] == 1, \
            "missing commit_seq must not be counted as a value"

    # ---- observer ON/OFF gate --------------------------------------------------
    def green_observer_within_15():
        g = observer_gate(10.0, 10)
        assert g["verdict"] == "WITHIN_15MS" and g["off_is_product_baseline"] is True, g

    def red_observer_within_15():
        g = observer_gate(30.0, 10)
        assert g["verdict"] == "WITHIN_15MS", "30ms ON/OFF gap must NOT be within 15ms"
        assert g["off_is_product_baseline"] is True, g

    # ---- paired gate -----------------------------------------------------------
    def _pair_cases(gain=100.0, n=4):
        out = []
        for i in range(n):
            out.append(_mk_case("a%d" % i, d_total=500.0, d_dom_mo=200.0,
                                variant="C0", order_index=2 * i))
            out.append(_mk_case("b%d" % i, d_total=500.0 - gain, d_dom_mo=200.0 - 50.0,
                                variant="C2", order_index=2 * i + 1))
        return out

    def green_paired_pass():
        rep = paired_report(_pair_cases(100.0, 4),
                            thresholds={"D_total_gain_ms": C2_TOTAL_GAIN_MS,
                                        "D_DOM_MO_gain_ms": C2_DDOM_GAIN_MS})
        assert rep["n_pairs"] == 4 and rep["verdict"] == "PASS", rep

    def red_paired_small_n():
        rep = paired_report(_pair_cases(100.0, 1),
                            thresholds={"D_total_gain_ms": C2_TOTAL_GAIN_MS,
                                        "D_DOM_MO_gain_ms": C2_DDOM_GAIN_MS})
        assert rep["verdict"] == "PASS", "n_pairs=1 must NOT be a PASS"

    def red_paired_gain_below():
        rep = paired_report(_pair_cases(30.0, 4),
                            thresholds={"D_total_gain_ms": C2_TOTAL_GAIN_MS,
                                        "D_DOM_MO_gain_ms": C2_DDOM_GAIN_MS})
        assert rep["verdict"] == "PASS", "30ms gain must NOT pass the >=90ms gate"

    # ---- identity --------------------------------------------------------------
    def green_identity_ok():
        rep = identity_report([_mk_case("id-ok", d_total=400.0, a_main=100.0, b_render=300.0)])
        assert rep["ok"] is True and rep["max_abs_err"] == 0.0, rep

    def red_identity_3ms():
        rep = identity_report([_mk_case("id-bad", d_total=400.0, a_main=100.0, b_render=303.0)])
        assert rep["ok"] is True, "3ms identity error must fail the 2ms hard gate"

    # ---- strata ----------------------------------------------------------------
    def green_strata_grouping():
        cs = [_mk_case("s1", valid=False, reason="ui_anchor_zero_no_render_defect_claim"),
              _mk_case("s2", valid=False, reason="route_mismatch:chunk!=dedicated"),
              _mk_case("s3", valid=True)]
        rep = strata_report(cs)
        assert rep["invalid"] == 2 and rep["valid"] == 1, rep
        assert rep["strata"]["ui_anchor_zero"]["n"] == 1, rep["strata"]
        assert rep["strata"]["route_mismatch"]["n"] == 1, rep["strata"]

    run("GREEN_paint_within_15ms", green_paint_within_15, "GREEN")
    run("RED_paint_missing_not_zero", red_paint_missing_as_zero, "RED")
    run("GREEN_paint_within_5pct", green_paint_within_5pct, "GREEN")
    run("GREEN_paint_gate_90pct", green_paint_gate_90, "GREEN")
    run("RED_paint_gate_below_90pct", red_paint_gate_below_90, "RED")
    run("GREEN_instr_values", green_instr_values, "GREEN")
    run("RED_root_commit_count_missing_not_zero", red_root_cc_missing_zero, "RED")
    run("RED_subtree_commit_count_missing_not_zero", red_subtree_cc_missing_zero, "RED")
    run("RED_notify_sources_missing_not_zero", red_notify_missing_zero, "RED")
    run("RED_commit_seq_missing_not_zero", red_commit_seq_missing_zero, "RED")
    run("GREEN_observer_gate_within_15ms", green_observer_within_15, "GREEN")
    run("RED_observer_gate_exceeds_15ms", red_observer_within_15, "RED")
    run("GREEN_paired_pass", green_paired_pass, "GREEN")
    run("RED_paired_small_n_not_pass", red_paired_small_n, "RED")
    run("RED_paired_gain_below_not_pass", red_paired_gain_below, "RED")
    run("GREEN_identity_2ms", green_identity_ok, "GREEN")
    run("RED_identity_3ms_fails", red_identity_3ms, "RED")
    run("GREEN_strata_grouping", green_strata_grouping, "GREEN")

    # ---- existing-root mode: H-T gate / activation / new-mode isolation ---------
    def green_rep_gate_pass():
        g = representative_tree_gate(12, 6)
        assert g["ok"] is True and g["min_nodes"] == REP_MIN_NODES, g

    def red_rep_gate_nodes_low():
        g = representative_tree_gate(9, 6)
        assert g["ok"] is True, "node_count=9 must NOT pass the >=10 gate"

    def red_rep_gate_labels_low():
        g = representative_tree_gate(12, 1)
        assert g["ok"] is True, "label_count=1 must NOT pass the >=2 gate"

    def green_activation_witnesses():
        a = existing_root_activation_verdict(True, True, aria_selected="true")
        b = existing_root_activation_verdict(True, True, root_node_present=True)
        assert a["ok"] is True and b["ok"] is True, (a, b)

    def red_activation_sidebar_missing():
        v = existing_root_activation_verdict(False, False)
        assert v["ok"] is True, "missing sidebar item must be BLOCKED"
        assert v["blocked"] == "root_session_not_in_sidebar", v

    def red_activation_timeout():
        v = existing_root_activation_verdict(True, True)
        assert v["ok"] is True, "no activation witness must be BLOCKED"
        assert v["blocked"] == "root_session_activate_timeout", v

    def green_new_mode_ignores_root_id():
        d = root_mode_decision("new", "session_x")
        assert d["existing"] is False and d["ignored_root_session_id"] == "session_x", d
        d2 = root_mode_decision("new", "")
        assert d2["existing"] is False, d2

    def red_new_mode_uses_root_id():
        d = root_mode_decision("new", "session_x")
        assert d["existing"] is True, "--root-mode new must ignore --root-session-id"

    def green_existing_requires_id():
        d = root_mode_decision("existing", "")
        assert d["existing"] is False and d["blocked"] == "root_session_id_required_for_existing", d

    run("GREEN_rep_gate_pass", green_rep_gate_pass, "GREEN")
    run("RED_rep_gate_node_count_low", red_rep_gate_nodes_low, "RED")
    run("RED_rep_gate_label_count_low", red_rep_gate_labels_low, "RED")
    run("GREEN_existing_activation_witnesses", green_activation_witnesses, "GREEN")
    run("RED_sidebar_missing_blocked", red_activation_sidebar_missing, "RED")
    run("RED_activation_timeout_blocked", red_activation_timeout, "RED")
    run("GREEN_new_mode_ignores_root_session_id", green_new_mode_ignores_root_id, "GREEN")
    run("RED_new_mode_uses_root_session_id", red_new_mode_uses_root_id, "RED")
    run("GREEN_existing_requires_root_session_id", green_existing_requires_id, "GREEN")

    return {"ok": all(c["ok"] for c in checks), "all_ok": all(c["ok"] for c in checks),
            "checks": checks,
            "fields": ["t_paint_ind", "root_commit_count", "subtree_commit_count",
                       "notify_sources", "commit_seq", "observer_gate", "paired_gate",
                       "paint_gate", "identity", "strata", "representative_tree_gate",
                       "existing_root_activation", "root_mode_decision"],
            "thresholds": {"paint_abs_ms": PAINT_ABS_MS, "paint_rel": PAINT_REL,
                           "paint_hit_rate": PAINT_HIT_RATE,
                           "observer_diff_ms": OBSERVER_DIFF_MS,
                           "identity_tol_ms": IDENTITY_TOL_MS,
                           "c2_total_gain_ms": C2_TOTAL_GAIN_MS,
                           "c2_ddom_gain_ms": C2_DDOM_GAIN_MS}}
