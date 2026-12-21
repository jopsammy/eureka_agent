# -*- coding: utf-8 -*-
"""W65 runner: signal-tier relabel + tiered evaluation + sparsity + budget.

Read-only offline analysis.  Writes a **run-scoped** evidence directory:

    <out>/
        run_meta.json          # db, args, counts, timings
        method.json            # tier definitions / window / claim ceiling
        event_counts.json      # raw signal-event frequencies on the DB
        eval_by_window.json    # {window: {label_set: metrics}} incl union replay
        sparsity.json          # E[p] vs 1/(d+1) + density decomposition + verdict
        budget.json            # min-cap density + top-q protection vs structural
        val_predictions_tier1_wwin.jsonl  # p, y_tier1, session, step for indep verify

Formal取证 goes through ``tests/_harness/test_entry_adapter.py``; this
script is the case payload.  Claim ceiling ``model-conditional``.
"""

from __future__ import annotations

import argparse
import bisect
import datetime as _dt
import json
import os
import sys
import time

_PKG_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(os.path.dirname(_PKG_DIR))
_REPO_ROOT = os.path.dirname(_MODULE_DIR)
if _MODULE_DIR not in sys.path:
    sys.path.insert(0, _MODULE_DIR)

from cui_validation import CuiError, auroc  # noqa: E402

from cui.f1.calibration import brier, ece, forward_slope  # noqa: E402
from cui.f1.dataset import DEFAULT_DB  # noqa: E402
from cui.f1.evaluate import split_by_session  # noqa: E402
from cui.f1.policy import F1Policy  # noqa: E402
from cui.f1.signal_tier import build_tiered_dataset  # noqa: E402

WINDOWS = (("W_win", None), ("H1", 1), ("H3", 3), ("H5", 5))
LABEL_SETS = ("union", "tier1", "tier2")
LABEL_KEY = {"union": "y_union", "tier1": "y_tier1", "tier2": "y_tier2"}
D_GRID = (1, 2, 3, 5, 10)


def _utc_stamp() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _progress(msg: str) -> None:
    """Best-effort heartbeat for the F40 adapter (env TEST_WALL_PROGRESS_FILE)."""
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS %s %s\n" % (_dt.datetime.now(_dt.timezone.utc).isoformat(), msg))
    except Exception:
        pass


def _safe_auc(scores, labels):
    try:
        return float(auroc(scores, labels))
    except CuiError:
        return None


def _train_predict(train, val, label_key, kappa, lam):
    policy = F1Policy(kappa=kappa, lam=lam)
    order: dict[str, list[dict]] = {}
    for s in train:
        order.setdefault(s["session_id"], []).append(s)
    for sess in order.values():
        for s in sorted(sess, key=lambda x: x["step"]):
            policy.observe(s["features"], bool(s[label_key]))
    p_val = [policy.p(s["features"]) for s in val]
    return policy, p_val


def _metrics(p_val, y_val, y_train):
    base = (sum(y_train) / len(y_train)) if y_train else 0.0
    pos = (sum(y_val) / len(y_val)) if y_val else 0.0
    return {
        "n_val": len(y_val),
        "pos_rate_val": pos,
        "base_rate_train": base,
        "auc": _safe_auc(p_val, y_val),
        "ece": ece(p_val, y_val),
        "brier": brier(p_val, y_val),
        "forward_slope": forward_slope(p_val, y_val),
        "E_p": (sum(p_val) / len(p_val)) if p_val else 0.0,
    }


def _points_structural(step_counts: dict[str, list[int]], s: int) -> dict[str, list[int]]:
    out = {}
    for sid, steps in step_counts.items():
        top = max(steps) if steps else 0
        out[sid] = list(range(0, top + 1, s))
    return out


def _points_top_budget(val_samples, qhat, rho) -> dict[str, list[int]]:
    n = len(val_samples)
    if n == 0 or rho <= 0:
        return {}
    k = max(1, int(round(rho * n))) if rho * n >= 1 else int(rho * n)
    idx = sorted(range(n), key=lambda i: qhat[i], reverse=True)[:k]
    pts: dict[str, list[int]] = {}
    for i in idx:
        s = val_samples[i]
        pts.setdefault(s["session_id"], []).append(s["step"])
    for sid in pts:
        pts[sid] = sorted(set(pts[sid]))
    return pts


def _protection(crashes_val: dict[str, list[int]], points: dict[str, list[int]], d: int) -> dict:
    Ls = []
    for sid, orders in crashes_val.items():
        pts = points.get(sid, [])
        for co in orders:
            j = bisect.bisect_right(pts, co) - 1
            last = pts[j] if j >= 0 else None
            L = co - (last if last is not None else 0)
            Ls.append(L)
    if not Ls:
        return {"n_crash": 0, "P_L_le_d": None}
    return {"n_crash": len(Ls), "P_L_le_d": sum(1 for L in Ls if L <= d) / len(Ls)}


def _density(points: dict[str, list[int]], n_steps: int) -> float:
    return (sum(len(v) for v in points.values()) / n_steps) if n_steps else 0.0


def run(
    *,
    db: str = DEFAULT_DB,
    out: str | None = None,
    val_frac: float = 0.2,
    seed: int = 20261201,
    kappa: float = 20.0,
    lam: float = 1.0,
    samples_head: int = 50,
) -> dict:
    out_dir = out or os.path.join(_REPO_ROOT, "evidence", "tasks", "f38", "f38b_w65_tier", _utc_stamp())
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()

    eval_by_window: dict[str, dict] = {}
    event_counts = None
    wwin_meta = None
    wwin_val = None
    wwin_qhat_tier1 = None
    wwin_qhat_union = None
    wwin_samples = None

    for wname, hor in WINDOWS:
        _progress("build %s" % wname)
        samples, meta = build_tiered_dataset(db, horizon_steps=hor)
        if not samples:
            raise RuntimeError("empty dataset for window %s" % wname)
        train, val = split_by_session(samples, val_frac=val_frac, seed=seed)
        if wname == "W_win":
            event_counts = meta["event_counts"]
            wwin_meta = meta
            wwin_val = val
            wwin_samples = samples
            # internal consistency: union label == tier1 OR tier2 (per step)
            bad = sum(1 for s in samples
                      if int(s["y_union"]) != (1 if (s["y_tier1"] or s["y_tier2"]) else 0))
            checks = {
                "union_equals_tier1_or_tier2_mismatches": bad,
                "union_equals_tier1_or_tier2_ok": bad == 0,
                "s2_s6_s3_s5_disjoint_by_construction": True,
            }
        per_label = {}
        for label in LABEL_SETS:
            _progress("eval %s %s" % (wname, label))
            key = LABEL_KEY[label]
            y_train = [int(s[key]) for s in train]
            y_val = [int(s[key]) for s in val]
            policy, p_val = _train_predict(train, val, key, kappa, lam)
            m = _metrics(p_val, y_val, y_train)
            m["n_buckets_seen"] = policy.n_buckets()
            per_label[label] = m
            if wname == "W_win" and label == "tier1":
                wwin_qhat_tier1 = p_val
            if wname == "W_win" and label == "union":
                wwin_qhat_union = p_val
        eval_by_window[wname] = {
            "window": wname,
            "horizon_steps": hor,
            "n_train": len(train),
            "n_val": len(val),
            "labels": per_label,
        }

    # ---- sparsity: E[p] vs 1/(d+1) (Tier-1 primary) ----
    tier1_wwin = eval_by_window["W_win"]["labels"]["tier1"]
    union_wwin = eval_by_window["W_win"]["labels"]["union"]
    e_p = tier1_wwin["E_p"]
    base = tier1_wwin["base_rate_train"]

    # fixed-point density bounds on the W_win val set (same method as W63)
    steps_by_session: dict[str, int] = {}
    for s in wwin_val:
        steps_by_session[s["session_id"]] = steps_by_session.get(s["session_id"], 0) + 1
    total_steps = sum(steps_by_session.values())
    n_sessions = len(steps_by_session)
    d_fix_low = n_sessions / total_steps if total_steps else 0.0
    d_fix_high = 5.0 * n_sessions / total_steps if total_steps else 0.0

    sparsity_rows = []
    not_sparse_d = []
    for d in D_GRID:
        line = 1.0 / (d + 1.0)
        thr = 1.2 * line
        sparse_holds = e_p < thr
        if not sparse_holds:
            not_sparse_d.append(d)
        sparsity_rows.append(
            {
                "d": d,
                "structural_line_1_over_dplus1": line,
                "threshold_1.2x": thr,
                "E_p_tier1": e_p,
                "sparse_holds": sparse_holds,
                "base_rate_upper_bound_strict": line,
                "base_rate_upper_bound_tol": thr,
            }
        )

    sparsity = {
        "E_p_tier1_wwin": e_p,
        "base_rate_train_tier1_wwin": base,
        "pos_rate_val_tier1_wwin": tier1_wwin["pos_rate_val"],
        "union_wwin_E_p": union_wwin["E_p"],
        "union_wwin_base_rate": union_wwin["base_rate_train"],
        "d_fix_low": d_fix_low,
        "d_fix_high": d_fix_high,
        "total_density_low": d_fix_low + e_p,
        "total_density_high": d_fix_high + e_p,
        "rows": sparsity_rows,
        "not_sparse_d": not_sparse_d,
        "verdict_not_sparse_holds": len(not_sparse_d) > 0,
    }

    # ---- budget + structural comparison (W55 loss metric on real trace) ----
    _progress("budget+structural")
    val_steps_by_session: dict[str, list[int]] = {}
    for s in wwin_val:
        val_steps_by_session.setdefault(s["session_id"], []).append(s["step"])
    for sid in val_steps_by_session:
        val_steps_by_session[sid] = sorted(set(val_steps_by_session[sid]))
    n_val_steps = len(wwin_val)

    crashes_all = wwin_meta["crashes"]
    val_sids = set(val_steps_by_session)
    crashes_val = {sid: crashes_all[sid] for sid in val_sids if sid in crashes_all}

    # min-cap expected density E[min(q, kappa_cap)] for a few caps
    mincap = {}
    for cap in (0.02, 0.05, 0.10, 0.20):
        dens = sum(min(q, cap) for q in wwin_qhat_tier1) / n_val_steps if n_val_steps else 0.0
        mincap[str(cap)] = dens

    # full-trace (in-sample q̂, optimistic for budgeted) robustness pass
    all_steps_by_session: dict[str, list[int]] = {}
    for s in wwin_samples:
        all_steps_by_session.setdefault(s["session_id"], []).append(s["step"])
    for sid in all_steps_by_session:
        all_steps_by_session[sid] = sorted(set(all_steps_by_session[sid]))
    n_all_steps = len(wwin_samples)
    qhat_all_policy, qhat_all = _train_predict(wwin_samples, wwin_samples, "y_tier1", kappa, lam)
    crashes_all_only = wwin_meta["crashes"]

    budget_rows = []
    strictly_worse_d = []
    tie_d = []
    for d in D_GRID:
        s = d + 1
        pts_struct = _points_structural(val_steps_by_session, s)
        dens_struct = _density(pts_struct, n_val_steps)
        prot_struct = _protection(crashes_val, pts_struct, d)
        pts_b_match = _points_top_budget(wwin_val, wwin_qhat_tier1, dens_struct)
        dens_b_match = _density(pts_b_match, n_val_steps)
        prot_b_match = _protection(crashes_val, pts_b_match, d)
        pts_b_line = _points_top_budget(wwin_val, wwin_qhat_tier1, 1.0 / s)
        dens_b_line = _density(pts_b_line, n_val_steps)
        prot_b_line = _protection(crashes_val, pts_b_line, d)
        pb = prot_b_match["P_L_le_d"]
        ps = prot_struct["P_L_le_d"]
        strictly_worse = (pb is not None and ps is not None and pb < ps - 1e-12)
        tie = (pb is not None and ps is not None and abs(pb - ps) <= 1e-12)
        if strictly_worse:
            strictly_worse_d.append(d)
        if tie:
            tie_d.append(d)
        budget_rows.append(
            {
                "d": d,
                "structural": {"stride": s, "density": dens_struct, "P_L_le_d": ps},
                "budgeted_matched_density": {"rho": dens_struct, "density": dens_b_match, "P_L_le_d": pb},
                "budgeted_at_line_density": {"rho": 1.0 / s, "density": dens_b_line,
                                             "P_L_le_d": prot_b_line["P_L_le_d"]},
                "structural_not_better_than": not (pb is not None and ps is not None and pb > ps + 1e-12),
                "structural_strictly_better": strictly_worse,
                "tie": tie,
            }
        )

    # full-trace robustness (optimistic for budgeted: in-sample q̂)
    full_rows = []
    for d in D_GRID:
        s = d + 1
        pts_struct = _points_structural(all_steps_by_session, s)
        dens_struct = _density(pts_struct, n_all_steps)
        prot_struct = _protection(crashes_all_only, pts_struct, d)
        pts_b = _points_top_budget(wwin_samples, qhat_all, dens_struct)
        prot_b = _protection(crashes_all_only, pts_b, d)
        full_rows.append({
            "d": d,
            "structural": {"density": dens_struct, "P_L_le_d": prot_struct["P_L_le_d"]},
            "budgeted_matched_density": {"density": _density(pts_b, n_all_steps),
                                         "P_L_le_d": prot_b["P_L_le_d"]},
        })

    budget = {
        "window": "W_win",
        "n_val_steps": n_val_steps,
        "n_crash_events_val": sum(len(v) for v in crashes_val.values()),
        "n_crash_sessions_val": len(crashes_val),
        "n_crash_events_all": sum(len(v) for v in crashes_all_only.values()),
        "min_cap_E_density": mincap,
        "rows": budget_rows,
        "full_trace_insample_rows": full_rows,
        "strictly_worse_d": strictly_worse_d,
        "tie_d": tie_d,
        "all_d_not_better_than_structure": len(strictly_worse_d) + len(tie_d) == len(D_GRID),
        "budgeted_ever_strictly_better": any(
            r["budgeted_matched_density"]["P_L_le_d"] is not None
            and r["structural"]["P_L_le_d"] is not None
            and r["budgeted_matched_density"]["P_L_le_d"] > r["structural"]["P_L_le_d"] + 1e-12
            for r in budget_rows
        ),
    }
    budget["verdict_f1_dominated_by_structure"] = not budget["budgeted_ever_strictly_better"]

    method = {
        "task": "W65 / F1 signal tier",
        "claim_ceiling": "model-conditional",
        "tier1": ["S1 rollback (side source, not step-alignable)",
                  "S2 completed tool exit!=0", "S6 public-deny (permission block on public)"],
        "tier2": ["S3 status==error (non-public-deny)", "S4 retry (not modelled per step)",
                  "S5 MessageAbortedError abort"],
        "union_replication": "S2 ∪ S3 ∪ S6 ∪ S5 == W63 tool_fail ∪ abort",
        "windows": [w[0] for w in WINDOWS],
        "feature_bucket_policy": "unchanged W63 F1Policy(kappa=20, lam=1)",
        "honest_note": "Dev/formal run via adapter; W_win=rest-of-session makes y monotone; short sessions.",
    }

    run_meta = {
        "generated_at": _utc_stamp(),
        "db": db,
        "db_exists": os.path.exists(db),
        "db_size_bytes": os.path.getsize(db) if os.path.exists(db) else None,
        "args": {"val_frac": val_frac, "seed": seed, "kappa": kappa, "lam": lam},
        "n_samples_wwin": len(wwin_samples) if wwin_samples else 0,
        "timing_s": {"total": time.time() - t0},
    }

    _write_json(os.path.join(out_dir, "run_meta.json"), run_meta)
    _write_json(os.path.join(out_dir, "method.json"), method)
    _write_json(os.path.join(out_dir, "event_counts.json"), event_counts)
    _write_json(os.path.join(out_dir, "eval_by_window.json"), eval_by_window)
    _write_json(os.path.join(out_dir, "sparsity.json"), sparsity)
    _write_json(os.path.join(out_dir, "budget.json"), budget)
    _write_json(os.path.join(out_dir, "checks.json"), checks)

    with open(os.path.join(out_dir, "val_predictions_tier1_wwin.jsonl"), "w", encoding="utf-8") as fh:
        for sample, prob in zip(wwin_val, wwin_qhat_tier1):
            fh.write(json.dumps({
                "session_id": sample["session_id"],
                "step": sample["step"],
                "p": prob,
                "y_tier1": sample["y_tier1"],
                "y_s2": sample["y_s2"],
                "y_s6": sample["y_s6"],
                "features": sample["features"],
            }, ensure_ascii=False) + "\n")

    _write_json(os.path.join(out_dir, "crashes_val.json"),
                {sid: crashes_val[sid] for sid in crashes_val})

    with open(os.path.join(out_dir, "val_predictions_union_wwin.jsonl"), "w", encoding="utf-8") as fh:
        for sample, prob in zip(wwin_val, wwin_qhat_union):
            fh.write(json.dumps({
                "session_id": sample["session_id"],
                "step": sample["step"],
                "p": prob,
                "y_union": sample["y_union"],
                "y_tier1": sample["y_tier1"],
                "y_tier2": sample["y_tier2"],
            }, ensure_ascii=False) + "\n")

    summary = {
        "out_dir": out_dir,
        "event_counts": event_counts,
        "eval_wwin": eval_by_window["W_win"],
        "sparsity": sparsity,
        "budget": budget,
    }
    return summary


def _write_json(path: str, payload) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, default=str)


def _parse_args(argv):
    p = argparse.ArgumentParser(description="W65 signal tier eval")
    p.add_argument("--db", default=DEFAULT_DB)
    p.add_argument("--out", default=None)
    p.add_argument("--val-frac", type=float, default=0.2)
    p.add_argument("--seed", type=int, default=20261201)
    p.add_argument("--kappa", type=float, default=20.0)
    p.add_argument("--lam", type=float, default=1.0)
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    s = run(db=args.db, out=args.out, val_frac=args.val_frac, seed=args.seed,
            kappa=args.kappa, lam=args.lam)
    ec = s["event_counts"]
    print("out_dir:", s["out_dir"])
    print("events:", {k: ec[k] for k in ("S2_exit_nonzero", "S6_public_deny",
                                         "S3_tool_error", "S5_abort_aligned")})
    for lb in ("union", "tier1", "tier2"):
        m = s["eval_wwin"]["labels"][lb]
        print("%s W_win: pos=%.4f AUC=%s ECE=%.4f Brier=%.4f slope=%.3f E[p]=%.4f"
              % (lb, m["pos_rate_val"], (round(m["auc"], 4) if m["auc"] is not None else None),
                 m["ece"], m["brier"], m["forward_slope"], m["E_p"]))
    sp = s["sparsity"]
    print("E[p] tier1=%.4f vs line: not_sparse_d=%s" % (sp["E_p_tier1_wwin"], sp["not_sparse_d"]))
    b = s["budget"]
    print("budget: strictly_worse_d=%s tie_d=%s ever_better=%s dominated=%s"
          % (b["strictly_worse_d"], b["tie_d"], b["budgeted_ever_strictly_better"],
             b["verdict_f1_dominated_by_structure"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
