#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W70 runner — fold + weight vs whole-class exclusion vs full signal set.

Companion to ``cui/f1/signal_fold.py``.  Read-only offline analysis over the
kernel sqlite trace (``~/.local/share/opencode/opencode-dev.db``).  Compares three
signal strategies on **the same dataset, the same features, the same model**:

* **X — exclude**  : Tier-1 only (S2 ∪ S6).  [status quo / W65]
* **Y — fold+weight**: Tier-1 + Tier-2 folded per-type by (n, m); folded bursts
  weight ``w_fold`` (Tier-1 / non-folded = 1.0).
* **Z — full**     : every signal (S2 ∪ S6 ∪ S3 ∪ S5), unweighted.  [W63 union]

Sweep (minimum set): ``n ∈ {3,5,10}``, ``m ∈ {2,3,5}``, ``w_fold ∈ {1.0,1.5,2.0}``.

Writes run-scoped evidence:
    run_meta.json, counts.json, selftests.json, anchors.json,
    eval_grid.json  (all 27 Y combos + X + Z, full metric bundle),
    budget_grid.json (structure-table domination per combo),
    val_predictions_w70.jsonl  (recommended combo for independent verify).

Claim ceiling ``model-conditional``.  Run:  python w70_fold_weight.py --out <dir>
Formal取证: test_reports/_harness/test_entry_adapter.py --mdlt-gate off.
"""

from __future__ import annotations

import argparse
import bisect
import datetime as _dt
import json
import os
import sys
import time
from collections import OrderedDict

MODROOT = r"D:\eureka_agent\modules\模块14_崔判官系统"
if MODROOT not in sys.path:
    sys.path.insert(0, MODROOT)

from cui_validation import CuiError, auroc  # noqa: E402

from cui.f1.calibration import brier, ece, forward_slope  # noqa: E402
from cui.f1.dataset import DEFAULT_DB  # noqa: E402
from cui.f1.evaluate import split_by_session  # noqa: E402
from cui.f1.policy import F1Policy  # noqa: E402
from cui.f1 import signal_fold as SF  # noqa: E402

D_GRID = (1, 2, 3, 5, 10)
# reference numbers from prior reports (model-conditional, same canvas)
W65_TIER1_REF = {"pos_rate_val": 0.0502, "auc": 0.6669, "E_p": 0.0638}
W63_UNION_REF = {"pos_rate_val": 0.4636, "auc": 0.6433, "E_p": 0.4755}
RECOMMENDED = (3, 2, 1.0)  # (n, m, w_fold) — tight-window fold, no sparsity-harming up-weight


# ---------------------------------------------------------------------------
# small helpers (verbatim W65 budget口径)
# ---------------------------------------------------------------------------
def _utc() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _progress(msg: str) -> None:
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


def _train_predict_weighted(train, val, kappa, lam):
    """Broken weighting variant: duplicate positive observations ceil(w_future)
    times (leaks weight into training).  Used only to show AUC invariance is a
    real, checkable property of the frozen binary pipeline (raw-first)."""
    policy = F1Policy(kappa=kappa, lam=lam)
    order: dict[str, list[dict]] = {}
    for s in train:
        order.setdefault(s["session_id"], []).append(s)
    for sess in order.values():
        for s in sorted(sess, key=lambda x: x["step"]):
            reps = max(1, int(round(s["w_future"]))) if s["y_bin"] else 1
            for _ in range(reps):
                policy.observe(s["features"], bool(s["y_bin"]))
    return [policy.p(s["features"]) for s in val]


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


def _points_structural(steps_by_session, s):
    out = {}
    for sid, steps in steps_by_session.items():
        top = max(steps) if steps else 0
        out[sid] = list(range(0, top + 1, s))
    return out


def _points_top_budget(val_samples, qhat, rho):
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


def _protection(crashes_val, points, d):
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


def _density(points, n_steps):
    return (sum(len(v) for v in points.values()) / n_steps) if n_steps else 0.0


# ---------------------------------------------------------------------------
# build samples for one combo
# ---------------------------------------------------------------------------
def build_combo_samples(sessions, strategy, n, m, w):
    samples = []
    crashes_all: dict[str, list[int]] = {}
    ledger = OrderedDict(raw=0, emitted=0, n_folded=0, n_single=0, absorbed=0)
    for sess in sessions:
        events = SF.strategy_events(sess, strategy, n, m)
        y, fw = SF.labels_for_session(sess, events, w)
        for k in range(sess["n_steps"]):
            samples.append({
                "session_id": sess["sid"], "step": k,
                "features": sess["features"][k],
                "y_bin": int(y[k]), "w_future": float(fw[k]),
            })
        cr = SF.crash_step_orders(sess, events)
        if cr:
            crashes_all[sess["sid"]] = cr
        if strategy == "Y":
            for typ in SF.FOLDABLE_TYPES:
                ev = [(p, bisect.bisect_right(sess["step_parts"], p) - 1) for p in sess["ev"][typ]]
                fc = SF.fold_counts(ev, n, m)
                ledger["raw"] += fc["raw"]
                ledger["emitted"] += fc["emitted"]
                ledger["n_folded"] += fc["n_folded_signals"]
                ledger["n_single"] += fc["n_single_signals"]
                ledger["absorbed"] += fc["absorbed"]
        elif strategy == "Z":
            for typ in ("s2", "s6", "s3", "s5"):
                ledger["raw"] += len(sess["ev"][typ])
            ledger["emitted"] = ledger["raw"]
        else:  # X
            for typ in SF.TIER1_TYPES:
                ledger["raw"] += len(sess["ev"][typ])
            ledger["emitted"] = ledger["raw"]
    return samples, crashes_all, ledger


# ---------------------------------------------------------------------------
# evaluate one combo (metrics + sparsity + budget)
# ---------------------------------------------------------------------------
def eval_combo(sessions, strategy, n, m, w, *, val_frac, seed, kappa, lam):
    samples, crashes_all, ledger = build_combo_samples(sessions, strategy, n, m, w)
    train, val = split_by_session(samples, val_frac=val_frac, seed=seed)
    y_train = [s["y_bin"] for s in train]
    y_val = [s["y_bin"] for s in val]
    w_val = [s["w_future"] for s in val]
    policy, p_val = _train_predict(train, val, "y_bin", kappa, lam)
    metrics = _metrics(p_val, y_val, y_train)
    metrics["weighted_base_rate_val"] = (sum(w_val) / len(w_val)) if w_val else 0.0
    metrics["weighted_load_val"] = metrics["weighted_base_rate_val"]  # per-step expected future mass
    metrics["n_buckets_seen"] = policy.n_buckets()

    # sparsity: E[p] vs 1.2/(d+1)
    e_p = metrics["E_p"]
    not_sparse_d = [d for d in D_GRID if not (e_p < 1.2 / (d + 1.0))]
    metrics["sparse_all_d"] = (len(not_sparse_d) == 0)
    metrics["not_sparse_d"] = not_sparse_d

    # budget / structure domination (W65口径)
    val_steps_by_session: dict[str, list[int]] = {}
    for s in val:
        val_steps_by_session.setdefault(s["session_id"], []).append(s["step"])
    for sid in val_steps_by_session:
        val_steps_by_session[sid] = sorted(set(val_steps_by_session[sid]))
    n_val_steps = len(val)
    val_sids = set(val_steps_by_session)
    crashes_val = {sid: crashes_all[sid] for sid in val_sids if sid in crashes_all}

    budget_rows = []
    strictly_worse_d, tie_d = [], []
    for d in D_GRID:
        s = d + 1
        pts_struct = _points_structural(val_steps_by_session, s)
        dens_struct = _density(pts_struct, n_val_steps)
        prot_struct = _protection(crashes_val, pts_struct, d)
        pts_b = _points_top_budget(val, p_val, dens_struct)
        prot_b = _protection(crashes_val, pts_b, d)
        pb, ps = prot_b["P_L_le_d"], prot_struct["P_L_le_d"]
        strictly_worse = (pb is not None and ps is not None and pb < ps - 1e-12)
        tie = (pb is not None and ps is not None and abs(pb - ps) <= 1e-12)
        if strictly_worse:
            strictly_worse_d.append(d)
        if tie:
            tie_d.append(d)
        budget_rows.append(OrderedDict(
            d=d, structural_density=dens_struct, structural_P=ps,
            budget_density=dens_struct, budget_P=pb,
            structural_strictly_better=strictly_worse, tie=tie,
        ))
    dominated = not any(
        r["budget_P"] is not None and r["structural_P"] is not None
        and r["budget_P"] > r["structural_P"] + 1e-12 for r in budget_rows)
    budget = OrderedDict(
        n_val_steps=n_val_steps,
        n_crash_events_val=sum(len(v) for v in crashes_val.values()),
        n_crash_sessions_val=len(crashes_val),
        rows=budget_rows,
        strictly_worse_d=strictly_worse_d,
        tie_d=tie_d,
        f1_dominated_by_structure=dominated,
    )
    return OrderedDict(
        strategy=strategy, n=n, m=m, w_fold=w,
        ledger=ledger, metrics=metrics, budget=budget,
        train=len(train), val=len(val),
        _val=val, _p_val=p_val,
    )


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--val-frac", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=20261201)
    ap.add_argument("--kappa", type=float, default=20.0)
    ap.add_argument("--lam", type=float, default=1.0)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    t0 = time.time()

    # ---- red-first self-checks ----------------------------------------
    _progress("selftest")
    st = SF.selftest()
    if not all(c["passed"] for c in st):
        with open(os.path.join(args.out, "selftests.json"), "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False, indent=2)
        raise SystemExit("RED-FIRST FAILURE: not all fold self-checks passed")

    # ---- single DB scan ------------------------------------------------
    _progress("build_sessions")
    sessions, counts = SF.build_sessions(args.db)
    n_steps_total = sum(s["n_steps"] for s in sessions)

    # ---- X and Z (param-free) -----------------------------------------
    _progress("eval X")
    x = eval_combo(sessions, "X", None, None, 1.0, val_frac=args.val_frac,
                   seed=args.seed, kappa=args.kappa, lam=args.lam)
    _progress("eval Z")
    z = eval_combo(sessions, "Z", None, None, 1.0, val_frac=args.val_frac,
                   seed=args.seed, kappa=args.kappa, lam=args.lam)

    # ---- Y grid (27 combos) -------------------------------------------
    y_grid = []
    for n in SF.FOLD_GRID_N:
        for m in SF.FOLD_GRID_M:
            for w in SF.W_FOLD_GRID:
                _progress("eval Y n=%d m=%d w=%.1f" % (n, m, w))
                y_grid.append(eval_combo(sessions, "Y", n, m, w, val_frac=args.val_frac,
                                         seed=args.seed, kappa=args.kappa, lam=args.lam))

    # ---- anchors: reproduce W65 (X) and W63 (Z) -----------------------
    xm = x["metrics"]
    zm = z["metrics"]
    anchor_checks = [
        OrderedDict(
            name="X_reproduces_W65_tier1",
            green_ok=abs(xm["pos_rate_val"] - W65_TIER1_REF["pos_rate_val"]) < 0.01
            and (xm["auc"] is not None and abs(xm["auc"] - W65_TIER1_REF["auc"]) < 0.02)
            and abs(xm["E_p"] - W65_TIER1_REF["E_p"]) < 0.01,
            observed=OrderedDict(pos_rate_val=xm["pos_rate_val"], auc=xm["auc"], E_p=xm["E_p"]),
            reference=W65_TIER1_REF,
        ),
        OrderedDict(
            name="Z_reproduces_W63_union",
            green_ok=abs(zm["pos_rate_val"] - W63_UNION_REF["pos_rate_val"]) < 0.02
            and (zm["auc"] is not None and abs(zm["auc"] - W63_UNION_REF["auc"]) < 0.02)
            and abs(zm["E_p"] - W63_UNION_REF["E_p"]) < 0.02,
            observed=OrderedDict(pos_rate_val=zm["pos_rate_val"], auc=zm["auc"], E_p=zm["E_p"]),
            reference=W63_UNION_REF,
        ),
    ]
    anchors_ok = all(a["green_ok"] for a in anchor_checks)

    # ---- red-first: AUC invariance to w_fold at fixed (n,m) -----------
    # pick (n,m) = RECOMMENDED[:2]; compare w=1.5 vs w=2.0 (pure label-set equal)
    rn, rm, _rw = RECOMMENDED
    def _combo(n, m, w):
        for c in y_grid:
            if c["n"] == n and c["m"] == m and abs(c["w_fold"] - w) < 1e-9:
                return c
        raise KeyError((n, m, w))
    y_a = _combo(rn, rm, 1.5)
    y_b = _combo(rn, rm, 2.0)
    inv_auc_ok = (y_a["metrics"]["auc"] is not None and y_b["metrics"]["auc"] is not None
                  and abs(y_a["metrics"]["auc"] - y_b["metrics"]["auc"]) < 1e-9)
    inv_pos_ok = abs(y_a["metrics"]["pos_rate_val"] - y_b["metrics"]["pos_rate_val"]) < 1e-12
    # broken: leak weight into training -> AUC SHOULD differ (proves the guard bites)
    samples, _cr, _lg = build_combo_samples(sessions, "Y", rn, rm, 2.0)
    train, val = split_by_session(samples, val_frac=args.val_frac, seed=args.seed)
    y_train = [s["y_bin"] for s in train]
    y_val = [s["y_bin"] for s in val]
    p_broken = _train_predict_weighted(train, val, args.kappa, args.lam)
    broken_auc = _safe_auc(p_broken, y_val)
    invariance_check = OrderedDict(
        name="auc_invariant_to_wfold_at_fixed_nm",
        green_ok=bool(inv_auc_ok and inv_pos_ok),
        auc_w1_5=y_a["metrics"]["auc"], auc_w2_0=y_b["metrics"]["auc"],
        pos_w1_5=y_a["metrics"]["pos_rate_val"], pos_w2_0=y_b["metrics"]["pos_rate_val"],
        weighted_br_w1_5=y_a["metrics"]["weighted_base_rate_val"],
        weighted_br_w2_0=y_b["metrics"]["weighted_base_rate_val"],
        red_broken_weighted_training_auc=broken_auc,
        red_ok=bool(broken_auc is not None and y_a["metrics"]["auc"] is not None
                    and abs(broken_auc - y_a["metrics"]["auc"]) > 1e-6),
        note="frozen binary pipeline ignores weight ⇒ binary AUC/pos invariant to w; "
             "only weighted_base_rate moves. A weight-leaking trainer changes AUC (red).",
    )

    # ---- assemble evidence --------------------------------------------
    def _strip(c):
        return OrderedDict(
            strategy=c["strategy"], n=c["n"], m=c["m"], w_fold=c["w_fold"],
            ledger=c["ledger"], metrics=c["metrics"], budget=c["budget"],
            train=c["train"], val=c["val"],
        )

    eval_grid = OrderedDict(
        X=_strip(x),
        Z=_strip(z),
        Y=[_strip(c) for c in y_grid],
    )
    # recommended combo (for headline + indep verify predictions)
    rec = _combo(rn, rm, _rw)
    with open(os.path.join(args.out, "val_predictions_w70.jsonl"), "w", encoding="utf-8") as fh:
        for s, p in zip(rec["_val"], rec["_p_val"]):
            fh.write(json.dumps({
                "session_id": s["session_id"], "step": s["step"], "p": p,
                "y_bin": s["y_bin"], "w_future": s["w_future"],
            }, ensure_ascii=False) + "\n")

    # derive Y aggregate ranges (for the report)
    def _rng(key, f=(lambda v: v)):
        vals = [f(c["metrics"][key]) for c in y_grid if c["metrics"][key] is not None]
        return [min(vals), max(vals)] if vals else None
    y_summary = OrderedDict(
        pos_rate_val_range=_rng("pos_rate_val"),
        auc_range=_rng("auc"),
        ece_range=_rng("ece"),
        E_p_range=_rng("E_p"),
        weighted_base_rate_val_range=_rng("weighted_base_rate_val"),
        any_sparse_combo=any(c["metrics"]["sparse_all_d"] for c in y_grid),
        all_dominated=all(c["budget"]["f1_dominated_by_structure"] for c in y_grid),
        recommended=OrderedDict(n=rn, m=rm, w_fold=_rw,
                                metrics=rec["metrics"],
                                f1_dominated=rec["budget"]["f1_dominated_by_structure"]),
    )

    selftests = OrderedDict(
        fold_selftests=st,
        anchor_checks=anchor_checks,
        anchors_ok=bool(anchors_ok),
        invariance_check=invariance_check,
        all_red_first_ok=bool(all(c["passed"] for c in st) and anchors_ok
                              and invariance_check["green_ok"] and invariance_check["red_ok"]),
    )

    run_meta = OrderedDict(
        generated_at=_utc(),
        db=args.db, db_exists=os.path.exists(args.db),
        db_size_bytes=os.path.getsize(args.db) if os.path.exists(args.db) else None,
        args=OrderedDict(val_frac=args.val_frac, seed=args.seed, kappa=args.kappa, lam=args.lam),
        n_sessions=len(sessions), n_steps=n_steps_total,
        grids=OrderedDict(n=list(SF.FOLD_GRID_N), m=list(SF.FOLD_GRID_M),
                          w_fold=list(SF.W_FOLD_GRID)),
        recommended=OrderedDict(n=rn, m=rm, w_fold=_rw),
        claim="model-conditional",
        timing_s=OrderedDict(total=round(time.time() - t0, 3)),
    )

    _write(os.path.join(args.out, "run_meta.json"), run_meta)
    _write(os.path.join(args.out, "counts.json"), counts)
    _write(os.path.join(args.out, "selftests.json"), selftests)
    _write(os.path.join(args.out, "anchors.json"), OrderedDict(checks=anchor_checks, ok=anchors_ok))
    _write(os.path.join(args.out, "eval_grid.json"), eval_grid)
    _write(os.path.join(args.out, "budget_grid.json"),
           OrderedDict(X=x["budget"], Z=z["budget"],
                       **{"Y_n%d_m%d_w%.1f" % (c["n"], c["m"], c["w_fold"]): c["budget"]
                          for c in y_grid}))
    _write(os.path.join(args.out, "y_summary.json"), y_summary)

    print(json.dumps(OrderedDict(
        counts=counts,
        X=OrderedDict(metrics=_brief(x["metrics"]), dominated=x["budget"]["f1_dominated_by_structure"]),
        Z=OrderedDict(metrics=_brief(z["metrics"]), dominated=z["budget"]["f1_dominated_by_structure"]),
        Y_recommended=OrderedDict(
            n=rn, m=rm, w_fold=_rw,
            metrics=_brief(rec["metrics"]),
            dominated=rec["budget"]["f1_dominated_by_structure"],
        ),
        y_summary=y_summary,
        selftests_ok=selftests["all_red_first_ok"],
        rare=OrderedDict(
            X_pos=x["metrics"]["pos_rate_val"], X_auc=x["metrics"]["auc"],
            Z_pos=z["metrics"]["pos_rate_val"], Z_auc=z["metrics"]["auc"]),
        runtime_s=run_meta["timing_s"]["total"],
    ), ensure_ascii=False, indent=2))
    print("\nWROTE", args.out)


def _brief(m):
    return OrderedDict(
        pos_rate_val=round(m["pos_rate_val"], 6),
        weighted_base_rate_val=round(m["weighted_base_rate_val"], 6),
        auc=(round(m["auc"], 6) if m["auc"] is not None else None),
        ece=round(m["ece"], 6), brier=round(m["brier"], 6),
        slope=round(m["forward_slope"], 6), E_p=round(m["E_p"], 6),
        sparse_all_d=m["sparse_all_d"], not_sparse_d=m["not_sparse_d"],
    )


def _write(path, payload):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, default=str)


if __name__ == "__main__":
    main()
