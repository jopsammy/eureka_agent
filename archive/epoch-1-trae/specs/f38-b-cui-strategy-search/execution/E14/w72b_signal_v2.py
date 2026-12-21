#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W72-B runner — signal-layer v2: pruning + new candidates + 4 strength representations.

Read-only offline analysis over the kernel sqlite trace
(``~/.local/share/opencode/opencode-dev.db``).  Companion to
``cui/f1/signal_v2.py`` (new analysis module; no frozen interface touched).

Outputs (run-scoped)::

    run_meta.json
    counts.json                 # event counts incl. new signals + S3 semantic split
    pruning.json                # six-signal keep/demote/delete + overlap + LOO
    new_signals.json            # new candidate observability + predictive power
    representations.json        # 4 "signal->strength" schemes vs y_union / y_tier1
    selftests.json              # red-first self-checks
    summary.json                # headline

Claim ceiling ``model-conditional``.  Run: ``python w72b_signal_v2.py --out <dir>``.
"""

from __future__ import annotations

import argparse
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

from cui.f1.calibration import brier, ece, fit_isotonic, isotonic_predict  # noqa: E402
from cui.f1.dataset import DEFAULT_DB  # noqa: E402
from cui.f1.evaluate import split_by_session  # noqa: E402
from cui.f1.policy import F1Policy  # noqa: E402
from cui.f1 import signal_v2 as SV  # noqa: E402

SIGNAL_KEYS = ("s2", "s3", "s5", "s6")


def _utc():
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _progress(msg):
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


def _write(path, payload):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, default=str)


def _pearson(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx <= 0 or syy <= 0:
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return sxy / math_sqrt(sxx * syy)


def math_sqrt(v):
    return v ** 0.5


def _trailing(eps, window):
    n = len(eps)
    out = []
    for t in range(n):
        lo = max(0, t - window)
        out.append(sum(eps[lo:t]))
    return out


def _jaccard(a_steps, b_steps):
    a, b = set(a_steps), set(b_steps)
    if not a and not b:
        return None
    return len(a & b) / float(len(a | b))


def _train_eval(records, label_key, *, kappa=20.0, lam=1.0, seed=20261201, val_frac=0.2):
    train, val = split_by_session(records, val_frac=val_frac, seed=seed)
    policy = F1Policy(kappa=kappa, lam=lam)
    order = {}
    for s in train:
        order.setdefault(s["session_id"], []).append(s)
    for sess in order.values():
        for s in sorted(sess, key=lambda x: x["step"]):
            policy.observe(s["features"], bool(s[label_key]))
    p_val = [policy.p(s["features"]) for s in val]
    y_val = [int(s[label_key]) for s in val]
    y_train = [int(s[label_key]) for s in train]
    base = sum(y_train) / len(y_train) if y_train else 0.0
    return OrderedDict(
        n_val=len(val), pos_rate_val=(sum(y_val) / len(y_val)) if y_val else 0.0,
        base_rate_train=base, auc=_safe_auc(p_val, y_val), ece=ece(p_val, y_val),
        brier=brier(p_val, y_val), E_p=(sum(p_val) / len(p_val)) if p_val else 0.0,
    ), (train, val)


def _domination(val_records, scores, crash_orders_val, label_key):
    """W70-口径 structural domination using ``scores`` as qhat."""
    steps_by_session = {}
    for s in val_records:
        steps_by_session.setdefault(s["session_id"], []).append(s["step"])
    for sid in steps_by_session:
        steps_by_session[sid] = sorted(set(steps_by_session[sid]))
    n_val_steps = len(val_records)
    val_sids = set(steps_by_session)
    crashes_val = {sid: crash_orders_val[sid] for sid in val_sids if sid in crash_orders_val}
    rows = []
    swd, tie = [], []
    for d in SV.D_GRID:
        s = d + 1
        pts_struct = SV.points_structural(steps_by_session, s)
        dens = SV.density(pts_struct, n_val_steps)
        prot_struct = SV.protection(crashes_val, pts_struct, d)
        pts_b = SV.points_top_budget(val_records, scores, dens)
        prot_b = SV.protection(crashes_val, pts_b, d)
        pb, ps = prot_b["P_L_le_d"], prot_struct["P_L_le_d"]
        strictly_worse = (pb is not None and ps is not None and pb < ps - 1e-12)
        is_tie = (pb is not None and ps is not None and abs(pb - ps) <= 1e-12)
        if strictly_worse:
            swd.append(d)
        if is_tie:
            tie.append(d)
        rows.append(OrderedDict(d=d, structural_density=dens, structural_P=ps,
                                budget_P=pb, structural_strictly_better=strictly_worse, tie=is_tie))
    dominated = not any(
        r["budget_P"] is not None and r["structural_P"] is not None
        and r["budget_P"] > r["structural_P"] + 1e-12 for r in rows)
    return OrderedDict(n_val_steps=n_val_steps, rows=rows, strictly_worse_d=swd,
                       tie_d=tie, f1_dominated_by_structure=dominated)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--val-frac", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=20261201)
    ap.add_argument("--window", type=int, default=SV.WINDOW_STEPS)
    ap.add_argument("--limit-sessions", type=int, default=None)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    t0 = time.time()

    # ---- red-first -----------------------------------------------------
    _progress("selftest")
    st = SV.selftest()
    _write(os.path.join(args.out, "selftests.json"), st)
    if not all(c["passed"] for c in st):
        raise SystemExit("RED-FIRST FAILURE: signal_v2 selftests not all green")

    # ---- scan ----------------------------------------------------------
    _progress("prescan")
    thr = SV.threshold_prescan(args.db)
    _progress("build_v2_sessions")
    sessions, counts = SV.build_v2_sessions(
        args.db, dur_p95=thr["dur_p95"], edit_p95=thr["edit_p95"],
        limit_sessions=args.limit_sessions)
    n_steps = sum(s["n_steps"] for s in sessions)
    # honest boundary counts (not step-alignable)
    try:
        import sqlite3
        _c = sqlite3.connect(args.db)
        counts["_revert"] = _c.execute(
            "SELECT count(*) FROM session WHERE revert IS NOT NULL AND revert!=''").fetchone()[0]
        counts["_compacting"] = _c.execute(
            "SELECT count(*) FROM session WHERE time_compacting IS NOT NULL AND time_compacting!=0").fetchone()[0]
        _c.close()
    except Exception:
        counts["_revert"] = None
        counts["_compacting"] = None

    # ---- flatten per-step records + per-signal trailing counts ----------
    _progress("flatten")
    records = []
    crash_orders_val = {}  # filled after split
    # per-session score arrays for representations (computed once)
    rep_scores = {k: [] for k in ("a_fold", "b_rate", "c_hawkes", "d_survival")}
    # survival fitted on train later; first pass fit on all then refit on train
    # We need a train/val split on sessions; do it deterministically first.
    # Build per-session objects with labels; then split sessions.
    sess_objs = []
    for sess in sessions:
        ev = sess["ev"]
        step_parts = sess["step_parts"]
        n_parts = sess["n_parts"]
        eps_union = SV.events_per_step(step_parts, SV.union_event_parts(ev), sess["n_steps"])
        eps_tier1 = SV.events_per_step(step_parts, SV.tier1_event_parts(ev), sess["n_steps"])
        eps = {k: SV.events_per_step(step_parts, ev[k], sess["n_steps"]) for k in
               ("s2", "s3", "s5", "s6", "refail", "dur_anom", "edit_anom", "files_step",
                "deny_retry", "test_fail", "wtest_fail")}
        y = {k: SV.future_label(step_parts, ev[k], n_parts) for k in
             ("s2", "s3", "s5", "s6", "refail", "dur_anom", "edit_anom", "files_step",
              "deny_retry", "test_fail", "wtest_fail")}
        y_union = [1 if (y["s2"][k] or y["s3"][k] or y["s5"][k] or y["s6"][k]) else 0
                   for k in range(sess["n_steps"])]
        y_tier1 = [1 if (y["s2"][k] or y["s6"][k]) else 0 for k in range(sess["n_steps"])]
        # intensity-consistent bounded-horizon labels (H=3)
        y_h3_union = SV.horizon_label(eps_union, 3)
        y_h3_tier1 = SV.horizon_label(eps_tier1, 3)
        sess_objs.append(OrderedDict(
            sess=sess, eps_union=eps_union, eps_tier1=eps_tier1, eps=eps, y=y,
            y_union=y_union, y_tier1=y_tier1,
            y_h3_union=y_h3_union, y_h3_tier1=y_h3_tier1,
        ))

    # deterministic session split for representations' train/val
    sess_ids = [o["sess"]["sid"] for o in sess_objs]
    import hashlib
    val_sids = set()
    cut = int(args.val_frac * 10000)
    for sid in sess_ids:
        h = int(hashlib.md5(("%d:%s" % (args.seed, sid)).encode()).hexdigest(), 16) % 10000
        if h < cut:
            val_sids.add(sid)
    train_objs = [o for o in sess_objs if o["sess"]["sid"] not in val_sids]
    val_objs = [o for o in sess_objs if o["sess"]["sid"] in val_sids]

    # survival fit on TRAIN sessions only
    surv = SV.fit_survival([o["sess"] for o in train_objs])

    # per-step records (flatten) with labels + signal future labels + rep scores
    for o in sess_objs:
        sess = o["sess"]
        eps_union = o["eps_union"]
        sa = SV.fold_mass_score(sess, window=args.window, n=3, m=2, w_fold=1.5)
        sb = SV.rate_score(sess, window=args.window)
        sc = SV.hawkes_score(sess, mu=0.05, alpha=0.8, beta=0.5)
        sd = SV.survival_score(sess, surv["table"], max_age=surv["max_age"])
        for k in range(sess["n_steps"]):
            rec = {
                "session_id": sess["sid"], "step": k, "features": sess["features"][k],
                "y_union": o["y_union"][k], "y_tier1": o["y_tier1"][k],
                "y_h3_union": o["y_h3_union"][k], "y_h3_tier1": o["y_h3_tier1"][k],
                "y_s2": o["y"]["s2"][k], "y_s3": o["y"]["s3"][k],
                "y_s5": o["y"]["s5"][k], "y_s6": o["y"]["s6"][k],
                "eps_union": eps_union[k],
                "eps_refail": o["eps"]["refail"][k],
                "eps_dur_anom": o["eps"]["dur_anom"][k],
                "eps_edit_anom": o["eps"]["edit_anom"][k],
                "eps_files_step": o["eps"]["files_step"][k],
                "eps_deny_retry": o["eps"]["deny_retry"][k],
                "eps_test_fail": o["eps"]["test_fail"][k],
                "eps_wtest_fail": o["eps"]["wtest_fail"][k],
                "sa": sa[k], "sb": sb[k], "sc": sc[k], "sd": sd[k],
            }
            records.append(rec)
        # crash orders (union events mapped to step-orders) for val domination
        if sess["sid"] in val_sids:
            crash_orders_val[sess["sid"]] = [
                so for so in range(sess["n_steps"]) if eps_union[so] > 0]

    # split records (session-level, same seed) for pruning LOO / AUC
    train_rec, val_rec = split_by_session(records, val_frac=args.val_frac, seed=args.seed)
    val_steps_by_sess = {}
    for r in val_rec:
        val_steps_by_sess.setdefault(r["session_id"], []).append(r["step"])
    for sid in val_steps_by_sess:
        val_steps_by_sess[sid] = sorted(set(val_steps_by_sess[sid]))

    # ---- §1 pruning ----------------------------------------------------
    _progress("pruning")
    # per-signal per-step trailing counts (past-only) over ALL records
    # build per-session eps for the four base signals (already in o)
    # We recompute trailing from records' eps fields for base signals via session arrays.
    # Simpler: use per-record eps_* only for new signals; for base signals build from ev.
    base_eps = {k: [] for k in SIGNAL_KEYS}
    refail_eps = []
    for o in sess_objs:
        for k in SIGNAL_KEYS:
            base_eps[k].extend(o["eps"][k])
        refail_eps.extend(o["eps"]["refail"])
    # Note: base_eps ordering follows sess_objs, but records ordering is same
    # (flattened in sess_objs order). We rely on that alignment.
    assert len(base_eps["s2"]) == len(records), "alignment broke"

    def _trailing_full(eps_all):
        # eps_all is a flat per-step array aligned to records; trailing over each session
        out = [0.0] * len(records)
        idx = 0
        for o in sess_objs:
            m = o["sess"]["n_steps"]
            seg = eps_all[idx:idx + m]
            tr = _trailing(seg, args.window)
            out[idx:idx + m] = tr
            idx += m
        return out

    trailing = {k: _trailing_full(base_eps[k]) for k in SIGNAL_KEYS}
    trailing["refail"] = _trailing_full(refail_eps)

    def _auc_on_val(score_all, label_key):
        idx_val = {id(r): None for r in val_rec}
        # align by (session, step): build map
        score_map = {(r["session_id"], r["step"]): score_all[i] for i, r in enumerate(records)}
        sc = [score_map[(r["session_id"], r["step"])] for r in val_rec]
        yv = [int(r[label_key]) for r in val_rec]
        return _safe_auc(sc, yv)

    def _lift(score_all, label_key):
        # lift = mean(label | trailing>0) / mean(label overall) on val
        score_map = {(r["session_id"], r["step"]): score_all[i] for i, r in enumerate(records)}
        fired = []
        allv = []
        for r in val_rec:
            yv = int(r[label_key])
            allv.append(yv)
            if score_map[(r["session_id"], r["step"])] > 0:
                fired.append(yv)
        base = (sum(allv) / len(allv)) if allv else 0.0
        cond = (sum(fired) / len(fired)) if fired else None
        return (cond / base if (cond is not None and base > 0) else None), len(fired)

    # overlap matrix (pearson on trailing)
    keys_for_overlap = ["s2", "s3", "s5", "s6", "refail"]
    overlap = {}
    for i, a in enumerate(keys_for_overlap):
        for b in keys_for_overlap[i + 1:]:
            overlap["%s|%s" % (a, b)] = _pearson(trailing[a], trailing[b])

    # LOO over union label (drop one base signal)
    loo = {}
    for k in SIGNAL_KEYS:
        lab = "y_union_wo_%s" % k
        for r in records:
            others = [r["y_" + j] for j in SIGNAL_KEYS if j != k]
            r[lab] = 1 if any(others) else 0
        m, _ = _train_eval(records, lab, seed=args.seed, val_frac=args.val_frac)
        loo[k] = m
    full_union, _ = _train_eval(records, "y_union", seed=args.seed, val_frac=args.val_frac)

    pruning_rows = []
    for k in SIGNAL_KEYS:
        ev_count = counts[{"s2": "S2_exit_nonzero", "s3": "S3_tool_error",
                           "s5": "S5_abort_aligned", "s6": "S6_public_deny"}[k]]
        auc_p = _auc_on_val(trailing[k], "y_h3_tier1")
        lift, n_fired = _lift(trailing[k], "y_h3_tier1")
        l = loo[k]
        pruning_rows.append(OrderedDict(
            signal={"s2": "S2 validation/cmd-fail", "s3": "S3 tool-error",
                    "s5": "S5 user-abort", "s6": "S6 public-deny"}[k],
            key=k, in_union=True, events=ev_count,
            base_rate_step=(ev_count / float(n_steps)) if n_steps else 0.0,
            precursor_auc_vs_tier1=auc_p, precursor_lift_vs_tier1=lift,
            loo_auc=l["auc"], loo_pos_rate=l["pos_rate_val"], loo_ece=l["ece"], loo_E_p=l["E_p"],
            delta_auc=(None if (l["auc"] is None or full_union["auc"] is None)
                       else l["auc"] - full_union["auc"]),
            delta_pos=l["pos_rate_val"] - full_union["pos_rate_val"],
        ))
    # S1 / S4 boundary rows
    s1_row = OrderedDict(
        signal="S1 rollback-execution", key="s1", in_union=False,
        events="side-source only (module14 journal; kernel DB revert=%d)" % counts.get("_revert", 0),
        base_rate_step=None, precursor_auc_vs_tier1=None, precursor_lift_vs_tier1=None,
        loo_auc=None, loo_pos_rate=None, loo_ece=None, loo_E_p=None, delta_auc=None, delta_pos=None,
        note="not step-alignable to kernel session -> excluded from per-step dataset (honest boundary)")
    s4_auc = _auc_on_val(trailing["refail"], "y_h3_tier1")
    s4_lift, s4_fired = _lift(trailing["refail"], "y_h3_tier1")
    s4_row = OrderedDict(
        signal="S4 retry-storm (operationalised as same-tool re-fail)", key="s4_proxy_refail",
        in_union=False, events=counts.get("refail", 0),
        base_rate_step=(counts.get("refail", 0) / float(n_steps)) if n_steps else 0.0,
        precursor_auc_vs_tier1=s4_auc, precursor_lift_vs_tier1=s4_lift,
        loo_auc=None, loo_pos_rate=None, loo_ece=None, loo_E_p=None, delta_auc=None, delta_pos=None,
        note="S4 has no native event; 'same-tool re-fail within 3 tool parts' is the mechanical proxy")

    pruning = OrderedDict(
        full_union_metrics=full_union,
        rows=pruning_rows,
        s1_boundary=s1_row, s4_proxy=s4_row,
        overlap_pearson=overlap,
        semantic_split_S3=OrderedDict(
            total=counts["S3_tool_error"], heal=counts["S3_heal"], refail=counts["S3_refail"],
            terminal=counts["S3_terminal"], switch=counts["S3_switch"],
            heal_frac=counts["S3_heal"] / max(1, counts["S3_tool_error"]),
            refail_frac=counts["S3_refail"] / max(1, counts["S3_tool_error"]),
            terminal_frac=counts["S3_terminal"] / max(1, counts["S3_tool_error"]),
        ),
    )

    # ---- §2 new candidates --------------------------------------------
    _progress("new signals")
    new_defs = [
        ("dur_anom", "tool-call duration > per-tool p95 (and >=1s)", counts.get("dur_anom", 0)),
        ("edit_anom", "single write/edit size > global p95 chars", counts.get("edit_anom", 0)),
        ("files_step", ">=3 distinct files touched in one step", counts.get("files_step", 0)),
        ("refail", "S3 tool-error followed by SAME tool failing again (<=3 tool parts)", counts.get("refail", 0)),
        ("deny_retry", "S6 public-deny followed by retry of same tool", counts.get("deny_retry", 0)),
        ("test_fail", "bash test-runner command exited non-zero", counts.get("test_fail", 0)),
        ("wtest_fail", "write/edit followed by a test failure (<=5 tool parts)", counts.get("wtest_fail", 0)),
    ]
    new_rows = []
    for key, desc, evc in new_defs:
        trail = _trailing_full([r["eps_" + key] for r in records])
        auc_t1 = _auc_on_val(trail, "y_h3_tier1")
        auc_u = _auc_on_val(trail, "y_h3_union")
        lift_t1, fired = _lift(trail, "y_h3_tier1")
        new_rows.append(OrderedDict(
            signal=key, description=desc, events=evc,
            base_rate_step=(evc / float(n_steps)) if n_steps else 0.0,
            observable=(evc > 0),
            precursor_auc_vs_tier1=auc_t1, precursor_auc_vs_union=auc_u,
            precursor_lift_vs_tier1=lift_t1, fired_steps_val=fired,
        ))
    # unobservable candidates (honest)
    unobservable = [
        OrderedDict(signal="compaction", status="当前不可判定",
                    reason="session.time_compacting all NULL in this DB (0/%d sessions)" % counts["sessions_total"]),
        OrderedDict(signal="rollback", status="not step-alignable",
                    reason="rollback lives in module14 journal (side source); kernel DB revert set on %d session(s)" % counts.get("_revert", 0)),
    ]
    # rank observable new signals by precursor AUC vs tier1
    ranked = sorted([r for r in new_rows if r["precursor_auc_vs_tier1"] is not None],
                    key=lambda r: r["precursor_auc_vs_tier1"], reverse=True)
    new_signals = OrderedDict(
        rows=new_rows, unobservable=unobservable,
        ranked_by_tier1_auc=[r["signal"] for r in ranked],
        test_runs=counts.get("test_run", 0),
    )

    # ---- §3 representations -------------------------------------------
    _progress("representations")
    def _eval_rep(score_key, target, params):
        score_map = {(r["session_id"], r["step"]): r[score_key] for r in records}
        sc_val = [score_map[(r["session_id"], r["step"])] for r in val_rec]
        sc_tr = [score_map[(r["session_id"], r["step"])] for r in train_rec]
        yv = [int(r[target]) for r in val_rec]
        ytr = [int(r[target]) for r in train_rec]
        raw_val = [min(1.0, max(0.0, float(x))) for x in sc_val]
        raw_tr = [min(1.0, max(0.0, float(x))) for x in sc_tr]
        auc = _safe_auc(sc_val, yv)
        # honest out-of-sample calibration: fit isotonic on TRAIN (session-disjoint)
        iso = fit_isotonic(raw_tr, ytr)
        cal = isotonic_predict(iso, raw_val)
        ece_oos = ece(cal, yv)
        ece_raw = ece(raw_val, yv)
        ep_raw = sum(raw_val) / len(raw_val) if raw_val else 0.0
        ep_cal = sum(cal) / len(cal) if cal else 0.0
        # sparsity vs 1.2/(d+1) using calibrated E[p]
        not_sparse = [d for d in SV.D_GRID if not (ep_cal < 1.2 / (d + 1.0))]
        # domination uses raw score as qhat
        dom = _domination(val_rec, sc_val, crash_orders_val, target)
        return OrderedDict(
            params=params, target=target,
            base_rate_val=(sum(yv) / len(yv)) if yv else 0.0,
            base_rate_train=(sum(ytr) / len(ytr)) if ytr else 0.0,
            auc=auc, ece_raw=ece_raw, ece_calibrated_oos=ece_oos,
            E_p_raw=ep_raw, E_p_calibrated=ep_cal,
            brier_calibrated=brier(cal, yv),
            sparse_all_d=(len(not_sparse) == 0), not_sparse_d=not_sparse,
            f1_dominated_by_structure=dom["f1_dominated_by_structure"],
            domination=dom,
        )

    rep_key_map = {"a_fold_weight": "sa", "b_rate": "sb",
                   "c_hawkes": "sc", "d_survival": "sd"}
    rep_params = {
        "a_fold_weight": "W=%d n=3 m=2 w_fold=1.5 (fold Tier-2 mass + tier-1 raw in trailing window)" % args.window,
        "b_rate": "W=%d sliding-window event rate" % args.window,
        "c_hawkes": "mu=0.05 alpha=0.8 beta=0.5 (per-step decay)",
        "d_survival": "empirical hazard by age since last event (prior k=1)",
    }
    # PRIMARY: intensity-consistent bounded horizon (event in next 3 steps)
    reps_h3 = OrderedDict()
    for k in rep_key_map:
        reps_h3[k] = _eval_rep(rep_key_map[k], "y_h3_union", rep_params[k])
    # SECONDARY: W_win cumulative (continuity with W63/W70; position-driven)
    reps_win = OrderedDict()
    for k in rep_key_map:
        reps_win[k] = _eval_rep(rep_key_map[k], "y_union", rep_params[k])
    # loss-aligned tier1 bounded horizon
    reps_t1 = OrderedDict()
    for k in rep_key_map:
        reps_t1[k] = _eval_rep(rep_key_map[k], "y_h3_tier1", rep_params[k])

    # online O(1) notes
    o1_notes = OrderedDict(
        a_fold_weight="O(1) bounded: trailing window <=W ring buffer; fold scan <=W (W=10 fixed) -> constant",
        b_rate="O(1): ring buffer of last W step event counts; subtract evicted, add new",
        c_hawkes="O(1): one recursive update lam = mu + (lam-mu)*exp(-beta) + alpha*n_t",
        d_survival="O(1): table lookup h(age) + integer age counter",
    )

    representations = OrderedDict(
        primary_target="y_h3_union = any union event in next 3 steps (intensity-consistent)",
        target_h3_union=reps_h3,
        target_win_union=reps_win,
        target_h3_tier1=reps_t1,
        online_feasibility=o1_notes,
        domination_note="budget P uses raw score as qhat; crashes = union events; "
                        "structural P=1.0 by construction",
    )

    # ---- summary -------------------------------------------------------
    _progress("summary")
    summary = OrderedDict(
        n_sessions=len(sessions), n_steps=n_steps,
        counts=counts,
        pruning_verdicts={
            "s2": "keep (tier-1, rare, loss-aligned)",
            "s3": "demote (broad/terminal; refine -> refail)",
            "s5": "demote (terminal, not a precursor)",
            "s6": "keep-or-demote (governance-structural; check lift)",
        },
        new_signal_ranking=new_signals["ranked_by_tier1_auc"],
        representation_auc_h3_union={k: v["auc"] for k, v in reps_h3.items()},
        representation_auc_win_union={k: v["auc"] for k, v in reps_win.items()},
        representation_dominated_h3_union={k: v["f1_dominated_by_structure"] for k, v in reps_h3.items()},
        claim="model-conditional",
        timing_s=OrderedDict(total=round(time.time() - t0, 3)),
    )

    run_meta = OrderedDict(
        generated_at=_utc(), db=args.db, db_exists=os.path.exists(args.db),
        db_size_bytes=os.path.getsize(args.db) if os.path.exists(args.db) else None,
        args=OrderedDict(val_frac=args.val_frac, seed=args.seed, window=args.window),
        n_sessions=len(sessions), n_steps=n_steps,
        thresholds=OrderedDict(dur_p95=thr["dur_p95"], edit_p95=thr["edit_p95"]),
        claim="model-conditional", timing_s=OrderedDict(total=round(time.time() - t0, 3)),
    )

    _write(os.path.join(args.out, "run_meta.json"), run_meta)
    _write(os.path.join(args.out, "counts.json"), counts)
    _write(os.path.join(args.out, "pruning.json"), pruning)
    _write(os.path.join(args.out, "new_signals.json"), new_signals)
    _write(os.path.join(args.out, "representations.json"), representations)
    _write(os.path.join(args.out, "summary.json"), summary)

    print(json.dumps(OrderedDict(
        n_sessions=len(sessions), n_steps=n_steps,
        counts=counts,
        full_union={k: (round(v, 6) if isinstance(v, float) else v)
                    for k, v in full_union.items() if k in ("pos_rate_val", "auc", "ece", "E_p")},
        pruning=[
            OrderedDict(signal=r["signal"], events=r["events"],
                        prec_auc_t1=(round(r["precursor_auc_vs_tier1"], 4)
                                     if r["precursor_auc_vs_tier1"] is not None else None),
                        prec_lift=(round(r["precursor_lift_vs_tier1"], 3)
                                   if r["precursor_lift_vs_tier1"] is not None else None),
                        delta_auc=(round(r["delta_auc"], 5) if r["delta_auc"] is not None else None),
                        delta_pos=(round(r["delta_pos"], 5) if r["delta_pos"] is not None else None))
            for r in pruning_rows],
        new_signals=[OrderedDict(signal=r["signal"], events=r["events"],
                                 auc_t1=(round(r["precursor_auc_vs_tier1"], 4)
                                         if r["precursor_auc_vs_tier1"] is not None else None),
                                 lift=(round(r["precursor_lift_vs_tier1"], 3)
                                       if r["precursor_lift_vs_tier1"] is not None else None))
                     for r in new_rows],
        reps_h3_union={k: OrderedDict(auc=(round(v["auc"], 4) if v["auc"] is not None else None),
                                   ece=round(v["ece_calibrated_oos"], 4), E_p=round(v["E_p_calibrated"], 4),
                                   dominated=v["f1_dominated_by_structure"])
                    for k, v in reps_h3.items()},
        reps_win_union={k: OrderedDict(auc=(round(v["auc"], 4) if v["auc"] is not None else None))
                        for k, v in reps_win.items()},
        selftests_ok=all(c["passed"] for c in st),
        runtime_s=run_meta["timing_s"]["total"],
    ), ensure_ascii=False, indent=2))
    print("\nWROTE", args.out)


if __name__ == "__main__":
    main()
