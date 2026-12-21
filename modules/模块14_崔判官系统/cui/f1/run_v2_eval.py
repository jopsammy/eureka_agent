#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W74 signal-layer-v2 evaluation runner (real trace AUC/ECE/slope/E[p] + v5 O5).

What it does
------------
1. Builds a per-step labeled dataset from the kernel sqlite trace with **both**
   feature sets on each step:
     * ``features_v1`` — the W63 ``FeatureAccumulator`` (S2∪S3 failure history).
     * ``features_v2`` — the W74 ``FeatureAccumulatorV2`` (S2∪S6 kept failures +
       dur_anom/deny_retry + recursive Hawkes intensity; **no** S3/S4/S5).
   Labels (bounded ``H=3`` step window, W72-B recommendation):
     * ``y_tier1`` — future arrival of a Tier-1 kept signal (S2∪S6).
     * ``y_union`` — future arrival of the union signal (S2∪S6∪S3∪S5), v1 reference.
2. Trains/evaluates three arms (session split, online learning):
     * ``v1_native``  = F1Policy on v1 features vs union label (W63 reference).
     * ``v1_tier1``   = F1Policy on v1 features vs tier-1 label (fair baseline).
     * ``v2_tier1``   = F1PolicyV2 on v2 features vs tier-1 label (proposed).
   Reports AUC / ECE / Brier / forward-slope / E[p] for each.
3. Runs the W73 integrated v5 generator for ``L in {1e4, 1e5}`` and reports the
   **O5 regret** (d=5) of qhat-DP variants vs S-DP vs oracle, plus the direct
   ``v2 vs v1`` O5 advantage.
4. Red-first (>=5 pairs incl. "RED = uses an S3 feature" must raise) + apparatus
   self-check.  Writes a four-value ``case_result.json`` for the adapter.

Claim ceiling ``model-conditional``: single-machine kernel-DB snapshot; synthetic
v5 generator.  NOT product / NOT closure.

Run directly::

    python modules/模块14_崔判官系统/cui/f1/run_v2_eval.py --out <dir>
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import sys
import time
import traceback

_PKG_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(os.path.dirname(_PKG_DIR))
_REPO_ROOT = os.path.dirname(_MODULE_DIR)
if _MODULE_DIR not in sys.path:
    sys.path.insert(0, _MODULE_DIR)

from cui.f1 import hawkes as HK  # noqa: E402
from cui.f1 import features_v2 as FV2  # noqa: E402
from cui.f1 import policy_v2 as PV2  # noqa: E402
from cui.f1.calibration import brier, ece, forward_slope  # noqa: E402
from cui.f1.dataset import (  # noqa: E402
    ABORT_ERROR_NAMES,
    DEFAULT_DB,
    _parse_json,
    iter_session_parts,
)
from cui.f1.evaluate import split_by_session  # noqa: E402
from cui.f1.features import FeatureAccumulator  # noqa: E402
from cui.f1.policy import F1Policy  # noqa: E402
from cui.f1.signal_tier import _classify_tool  # noqa: E402
from cui.f1.signal_v2 import threshold_prescan  # noqa: E402
from cui_validation import CuiError, auroc  # noqa: E402

DEFAULT_HORIZON = 3
DEFAULT_VAL_FRAC = 0.2
DEFAULT_SEED = 20261201


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _utc_stamp() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _mean(xs):
    return (sum(xs) / len(xs)) if xs else 0.0


def _safe_auc(scores, labels):
    try:
        return float(auroc(scores, labels))
    except CuiError:
        return None


def _write_json(path: str, payload) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, default=_jdef)


def _jdef(o):
    if isinstance(o, (set, frozenset)):
        return sorted(o)
    return str(o)


def _write_case_result(status: str, reason: str, extra: dict | None = None) -> None:
    path = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if not path:
        return
    payload = {"status": status, "reason": reason}
    if extra:
        payload.update(extra)
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2, default=_jdef)
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# dataset construction (single scan; both feature sets + bounded-H labels)
# ---------------------------------------------------------------------------
def _load_aborts(conn) -> set:
    aborts = set()
    for row in conn.execute("SELECT id, data FROM message"):
        data = _parse_json(row[1])
        err = data.get("error")
        if isinstance(err, dict) and err.get("name") in ABORT_ERROR_NAMES:
            aborts.add(row[0])
    return aborts


def build_labeled_samples(
    db: str = DEFAULT_DB,
    *,
    horizon: int = DEFAULT_HORIZON,
    min_steps: int = 1,
    limit_sessions: int | None = None,
) -> tuple[list[dict], dict]:
    """One scan -> per-step samples carrying v1 & v2 features + bounded labels."""

    import sqlite3

    if int(horizon) < 1:
        raise ValueError("horizon must be >= 1")
    prescan = threshold_prescan(db)
    dur_p95 = prescan.get("dur_p95") or {}
    edit_p95 = prescan.get("edit_p95")

    own = isinstance(db, str)
    conn = sqlite3.connect(db) if own else db
    conn.row_factory = sqlite3.Row
    try:
        aborts = _load_aborts(conn)
        samples: list[dict] = []
        counts = {
            "sessions_total": 0, "sessions_with_steps": 0,
            "n_parts": 0, "n_steps": 0,
            "kept_fail_events": 0, "s3_events": 0, "s5_events": 0,
            "dur_anom_events": 0, "deny_retry_events": 0,
        }
        n_sessions = 0
        for sid, rows in iter_session_parts(conn):
            n_sessions += 1
            if limit_sessions is not None and n_sessions > limit_sessions:
                break
            counts["sessions_total"] += 1
            sess_samples, sess_counts = _build_session(
                sid, rows, aborts, dur_p95, edit_p95, horizon, min_steps
            )
            if sess_samples:
                counts["sessions_with_steps"] += 1
            for k, v in sess_counts.items():
                counts[k] += v
            samples.extend(sess_samples)
        return samples, {"counts": counts, "prescan_edit_p95": edit_p95}
    finally:
        if own:
            conn.close()


def _is_dur_anom(part: dict, dur_p95: dict) -> bool:
    st = part.get("state") or {}
    tool = part.get("tool") or "?"
    tm = st.get("time") or {}
    s, e = tm.get("start"), tm.get("end")
    if not (isinstance(s, (int, float)) and isinstance(e, (int, float)) and e >= s):
        return False
    d = int(e - s)
    thr = dur_p95.get(tool)
    return bool(thr is not None and d > thr and d >= 1000)


def _build_session(sid, rows, aborts, dur_p95, edit_p95, horizon, min_steps):
    parsed = []
    for idx, (_pid, mid, ts, data) in enumerate(rows):
        part = _parse_json(data)
        parsed.append((idx, part.get("type") or "?", part, mid, float(ts or 0)))
    n = len(parsed)
    n_parts = n

    counts = {
        "n_parts": n, "n_steps": 0, "kept_fail_events": 0, "s3_events": 0,
        "s5_events": 0, "dur_anom_events": 0, "deny_retry_events": 0,
    }

    # abort marking (last part of each aborted message)
    last_index_by_msg = {}
    for idx, (_i, _k, _p, mid, _t) in enumerate(parsed):
        if mid is not None:
            last_index_by_msg[mid] = idx
    abort_parts = set()
    for mid in aborts:
        j = last_index_by_msg.get(mid)
        if j is not None:
            abort_parts.add(j)

    # per-part signals
    kept = [0] * n      # S2 ∪ S6
    s3v = [0] * n
    s5v = [0] * n
    dur = [0] * n
    deny = [0] * n
    tool_positions = []  # (idx, tool, cls)
    for idx, (_i, kind, part, _m, _t) in enumerate(parsed):
        if kind != "tool":
            continue
        s2, s6, s3 = _classify_tool(part)
        cls = "s2" if s2 else ("s6" if s6 else ("s3" if s3 else None))
        tool = part.get("tool") or "?"
        tool_positions.append((idx, tool, cls))
        if s2 or s6:
            kept[idx] = 1
        elif s3:
            s3v[idx] = 1
        if _is_dur_anom(part, dur_p95):
            dur[idx] = 1
    for p in abort_parts:
        if 0 <= p < n:
            s5v[p] = 1
    # deny_retry: S6 tool whose immediately-next tool part is the same tool
    for i, (idx, tool, cls) in enumerate(tool_positions):
        if cls == "s6" and i + 1 < len(tool_positions):
            nidx, ntool, _ncls = tool_positions[i + 1]
            if ntool == tool:
                deny[nidx] = 1

    counts["kept_fail_events"] = sum(kept)
    counts["s3_events"] = sum(s3v)
    counts["s5_events"] = sum(s5v)
    counts["dur_anom_events"] = sum(dur)
    counts["deny_retry_events"] = sum(deny)

    step_indices = [i for i in range(n) if parsed[i][1] == "step-start"]
    counts["n_steps"] = len(step_indices)
    if len(step_indices) < int(min_steps):
        return [], counts

    # prefix sums over parts for the bounded-window labels
    union = [1 if (kept[i] or s3v[i] or s5v[i]) else 0 for i in range(n)]
    pre_kept = [0] * (n + 1)
    pre_union = [0] * (n + 1)
    for i in range(n):
        pre_kept[i + 1] = pre_kept[i] + kept[i]
        pre_union[i + 1] = pre_union[i] + union[i]

    def _cnt(pre, lo, hi):
        if hi <= lo:
            return 0
        return pre[hi + 1] - pre[lo + 1]

    v1_acc = FeatureAccumulator()
    v2_acc = FV2.FeatureAccumulatorV2()
    out: list[dict] = []
    cursor = 0
    for k, step_i in enumerate(step_indices):
        while cursor < step_i:
            _idx, kind, part, _m, ts = parsed[cursor]
            tool_name = part.get("tool") if kind == "tool" else None
            if kind == "tool":
                s2, s6, s3 = _classify_tool(part)
                v1_failed = bool(s2 or s3)   # v1 (W63) semantics: S2∪S3
                v1_acc.observe_part(kind, tool_name=tool_name, failed=v1_failed, ts=ts)
                v2_acc.observe_part(
                    kind, tool_name=tool_name,
                    kept_fail=bool(kept[_idx]),
                    dur_anom=bool(dur[_idx]),
                    deny_retry=bool(deny[_idx]),
                    ts=ts,
                )
            else:
                v1_acc.observe_part(kind, ts=ts)
                v2_acc.observe_part(kind, ts=ts)
            cursor += 1
        f1 = v1_acc.features(now_ts=parsed[step_i][4])
        f2 = v2_acc.features(now_ts=parsed[step_i][4])
        ahead = k + int(horizon)
        cutoff = step_indices[ahead] if ahead < len(step_indices) else n_parts - 1
        out.append(
            {
                "session_id": sid,
                "step": k,
                "part_index": step_i,
                "features_v1": f1,
                "features_v2": f2,
                "y_tier1": 1 if _cnt(pre_kept, step_i, cutoff) > 0 else 0,
                "y_union": 1 if _cnt(pre_union, step_i, cutoff) > 0 else 0,
            }
        )
    return out, counts


# ---------------------------------------------------------------------------
# training / evaluation (generic over feature & label key)
# ---------------------------------------------------------------------------
def _train_online(policy, samples, fkey, ykey):
    order: dict[str, list[dict]] = {}
    for s in samples:
        order.setdefault(s["session_id"], []).append(s)
    for sess in order.values():
        for s in sorted(sess, key=lambda x: x["step"]):
            policy.observe(s[fkey], bool(s[ykey]))
    return policy


def _predict(policy, samples, fkey):
    return [policy.p(s[fkey]) for s in samples]


def _metrics(p, y) -> dict:
    return {
        "n": len(y),
        "pos_rate": _mean([float(v) for v in y]),
        "auc": _safe_auc(p, y),
        "ece": ece(p, y),
        "brier": brier(p, y),
        "forward_slope": forward_slope(p, y),
        "E_p": _mean(p),
    }


def evaluate_arm(policy_factory, train, val, fkey, ykey) -> dict:
    policy = _train_online(policy_factory(), train, fkey, ykey)
    p = _predict(policy, val, fkey)
    y = [int(s[ykey]) for s in val]
    m = _metrics(p, y)
    m["policy_version"] = getattr(policy, "VERSION", "?")
    m["n_buckets_seen"] = policy.n_buckets() if hasattr(policy, "n_buckets") else None
    return m


# ---------------------------------------------------------------------------
# v5 O5 regret (reuse the frozen W73 integrated engine, read-only)
# ---------------------------------------------------------------------------
def _load_w73():
    w73 = os.path.join(_MODULE_DIR, "bench", "f38b", "v5", "w73")
    if w73 not in sys.path:
        sys.path.insert(0, w73)
    import integrated_w73 as W73  # type: ignore

    return W73


def o5_eval(deadline_mono, scales=(10 ** 4, 10 ** 5), seeds_by_L=None):
    W73 = _load_w73()
    cfg = dict(W73.DEFAULT_CFG)
    if seeds_by_L is None:
        seeds_by_L = {10 ** 4: 24, 10 ** 5: 14}
    out = {"scales": [], "per_L": {}, "config": {"mu": cfg["mu"], "kappa": cfg["kappa"], "d": cfg["d"]}}

    for L in scales:
        if time.monotonic() >= deadline_mono:
            out["truncated"] = True
            break
        ns = seeds_by_L.get(L, 12)
        sd = list(range(ns))
        main = W73.mc(L, cfg, sd)
        frontier = W73.oracle_frontier_realized(L, cfg, sd[: min(ns, 8)])
        o5 = {s: W73.regret_vc(main[s]["O_cov5"], main[s]["density"], frontier, key="V5")
              for s in W73.STRATEGIES}
        o5_19 = {s: W73.regret_vc(main[s]["O_cov19"], main[s]["density"], frontier, key="V19")
                 for s in W73.STRATEGIES}

        def adv(a, b):
            return (float(a) - float(b)) / float(a) if a else 0.0

        sd_o5 = o5["S-DP"]
        sd_exp = main["S-DP"]["O_exp"]
        rec = {
            "n_seeds": ns,
            "o5_d5": o5,
            "o5_d19": o5_19,
            "E_exp": {s: main[s]["O_exp"] for s in W73.STRATEGIES},
            "E_p": {s: main[s].get("E_p") for s in W73.STRATEGIES},
            "density": {s: main[s]["density"] for s in W73.STRATEGIES},
            "adv_O5_vs_SDP": {s: adv(sd_o5, o5[s]) for s in W73.STRATEGIES},
            "adv_exp_vs_SDP": {s: adv(sd_exp, main[s]["O_exp"]) for s in W73.STRATEGIES},
        }
        # direct v2 vs v1 (v2 = qhat-v2-anom "v2 signals + dur/deny"; v1 = qhat-v1)
        v2k, v1k = "qhat-v2-anom", "qhat-v1"
        rec["v2_vs_v1_O5_improvement"] = adv(o5[v1k], o5[v2k]) if o5[v1k] else None
        rec["v2_vs_v1_Eexp_improvement"] = adv(main[v1k]["O_exp"], main[v2k]["O_exp"])
        out["scales"].append(L)
        out["per_L"][str(L)] = rec
    return out


# ---------------------------------------------------------------------------
# red-first
# ---------------------------------------------------------------------------
def _redpair(name, red_fn, green_fn):
    red_raised, red_exc = False, ""
    try:
        red_fn()
    except AssertionError as e:
        red_raised, red_exc = True, str(e)
    green_ok, green_exc = False, ""
    try:
        green_fn()
        green_ok = True
    except AssertionError as e:
        green_exc = str(e)
    return {"name": name, "red_raised": red_raised, "red_exception": red_exc,
            "green_passed": green_ok, "green_exception": green_exc,
            "ok": bool(red_raised and green_ok)}


def _assert(cond, msg="assertion failed"):
    if not cond:
        raise AssertionError(msg)


def red_first_module_checks() -> list[dict]:
    checks = []
    # hawkes: self-excitation then decay
    h = HK.HawkesIntensity(mu=0.01, alpha=1.0, beta=0.5)
    h.reset()
    l0 = h.lam
    h.step(1)          # event at prior step raises intensity
    l1 = h.lam
    h.step(0)          # no event -> decay
    l2 = h.lam
    checks.append(_redpair(
        "hawkes_self_excites_then_decays",
        lambda: _assert(not (l1 > l0), "RED: event did not raise intensity"),
        lambda: _assert(l2 < l1, "GREEN: intensity did not decay"),
    ))
    # lambda->p calibration range even cold; squash monotone bounded
    cal = HK.HawkesCalibrator()
    p_cold = cal.probability(0.3)
    checks.append(_redpair(
        "hawkes_calibration_range",
        lambda: _assert(not (0.0 < p_cold < 1.0), "RED: cold p outside (0,1)"),
        lambda: _assert(0.0 <= HK.squash_lambda(5.0) < 1.0, "GREEN: squash out of range"),
    ))
    # S3 feature must raise (RED) / clean v2 features pass (GREEN)
    clean = {"hist_len": 2, "n_prior_tool": 1, "kept_fail_rate": 0.25,
             "kept_trailing_run": 0, "deny_retry_recent": 0, "dur_anom_recent": 0,
             "hawkes_lambda": 0.1}
    checks.append(_redpair(
        "s3_feature_forbidden",
        lambda: FV2.assert_no_s3_features({"s3_fail_rate": 0.3, "hawkes_lambda": 0.1}),
        lambda: FV2.assert_no_s3_features(clean),
    ))
    # v2 policy update direction (RED inverted fails / GREEN real rises)
    def _hit_rises(policy):
        before = policy.p(clean)
        policy.observe(clean, True)
        after = policy.p(clean)
        _assert(after > before, "hit must increase q: %r -> %r" % (before, after))

    class _BrokenInverted(PV2.F1PolicyV2):
        def observe(self, features, hit):
            super().observe(features, not hit)

    checks.append(_redpair(
        "v2_update_direction",
        lambda: _hit_rises(_BrokenInverted()),
        lambda: _hit_rises(PV2.F1PolicyV2()),
    ))
    # snapshot version-mismatch guard (RED lenient loader / GREEN real rejects)
    bad = PV2.F1PolicyV2().snapshot()
    bad["version"] = "f1-policy-v2/bad"

    class _Lenient(PV2.F1PolicyV2):
        def load(self, snap):  # broken: silently accepts a bad-version snapshot
            return None

    def _must_reject_bad(policy):
        try:
            policy.load(bad)
        except ValueError:
            return
        raise AssertionError("policy did not reject a bad-version snapshot")

    checks.append(_redpair(
        "v2_snapshot_version_guard",
        lambda: _must_reject_bad(_Lenient()),
        lambda: _must_reject_bad(PV2.F1PolicyV2()),
    ))
    return checks


def red_first_label_direction() -> dict:
    # future event labels earlier step (GREEN) / past event must NOT (RED).
    def _label(step_parts, event_parts, n_parts, horizon):
        pre = [0] * (n_parts + 1)
        for p in event_parts:
            pre[p + 1] = 1
        for i in range(n_parts):
            pre[i + 1] += pre[i]
        out = []
        for k, si in enumerate(step_parts):
            ahead = k + horizon
            cutoff = step_parts[ahead] if ahead < len(step_parts) else n_parts - 1
            cnt = pre[cutoff + 1] - pre[si + 1] if cutoff > si else 0
            out.append(1 if cnt > 0 else 0)
        return out

    y_future = _label([0, 2, 4], [3], 6, 3)
    y_past = _label([0, 2, 4], [0], 6, 3)
    return _redpair(
        "bounded_window_label_direction",
        lambda: _assert(y_past != [0, 0, 0], "RED: a past event wrongly labeled a step"),
        lambda: _assert(y_future == [1, 1, 0], "GREEN: future event not labeled"),
    )


def red_first_o5(o5: dict) -> list[dict]:
    checks = []
    per = o5.get("per_L") or {}
    if not per:
        return checks
    Lhi = str(max(int(k) for k in per))
    rec = per[Lhi]
    q_o5 = rec["o5_d5"]["qhat-hawkes-v2"]
    sd_o5 = rec["o5_d5"]["S-DP"]
    v1_o5 = rec["o5_d5"]["qhat-v1"]
    v2_o5 = rec["o5_d5"]["qhat-v2-anom"]
    q_exp = rec["E_exp"]["qhat-hawkes-v2"]
    sd_exp = rec["E_exp"]["S-DP"]
    checks.append(_redpair(
        "R1_O5_qhat_not_better_than_struct",
        lambda: _assert(q_o5 >= sd_o5, "RED#1: qhat O5 %.5f !>= struct %.5f" % (q_o5, sd_o5)),
        lambda: _assert(q_o5 < sd_o5, "GREEN#1: qhat O5 %.5f !< struct %.5f" % (q_o5, sd_o5)),
    ))
    checks.append(_redpair(
        "R3_v1_contam_better_O5_than_v2",
        lambda: _assert(v1_o5 < v2_o5, "RED#3: v1 O5 %.5f !< v2 O5 %.5f" % (v1_o5, v2_o5)),
        lambda: _assert(v1_o5 >= v2_o5, "GREEN#3: v1 O5 %.5f < v2 O5 %.5f" % (v1_o5, v2_o5)),
    ))
    checks.append(_redpair(
        "R5_Eexp_no_advantage_at_Lhi",
        lambda: _assert(q_exp >= sd_exp, "RED#5: qhat E[L] %.4f !>= struct %.4f" % (q_exp, sd_exp)),
        lambda: _assert(q_exp < sd_exp, "GREEN#5: qhat E[L] %.4f !< struct %.4f" % (q_exp, sd_exp)),
    ))
    return checks


# ---------------------------------------------------------------------------
# main run
# ---------------------------------------------------------------------------
def run(
    *,
    db: str = DEFAULT_DB,
    out: str | None = None,
    horizon: int = DEFAULT_HORIZON,
    val_frac: float = DEFAULT_VAL_FRAC,
    seed: int = DEFAULT_SEED,
    min_steps: int = 1,
    limit_sessions: int | None = None,
    deadline_s: float = 110.0,
    run_o5: bool = True,
) -> dict:
    t0 = time.monotonic()
    deadline = t0 + float(deadline_s)

    def over():
        return time.monotonic() > deadline

    out_dir = out or os.path.join(_REPO_ROOT, "evidence", "tasks", "f38", "f38b_w74_v2", _utc_stamp())
    os.makedirs(out_dir, exist_ok=True)

    print("stage=build_dataset")
    tb = time.time()
    samples, meta = build_labeled_samples(
        db, horizon=horizon, min_steps=min_steps, limit_sessions=limit_sessions
    )
    build_s = time.time() - tb
    if not samples:
        raise RuntimeError("empty dataset (no step-start samples found)")
    print("stage=build_done samples=%d sessions=%d %.2fs"
          % (len(samples), len({s["session_id"] for s in samples}), build_s))

    train, val = split_by_session(samples, val_frac=val_frac, seed=seed)

    print("stage=evaluate_real_trace")
    arms = {
        "v1_native_union": evaluate_arm(F1Policy, train, val, "features_v1", "y_union"),
        "v1_tier1": evaluate_arm(F1Policy, train, val, "features_v1", "y_tier1"),
        "v2_tier1": evaluate_arm(PV2.F1PolicyV2, train, val, "features_v2", "y_tier1"),
    }
    print("  v1_native_union AUC=%s ECE=%.4f E_p=%.4f"
          % (arms["v1_native_union"]["auc"], arms["v1_native_union"]["ece"], arms["v1_native_union"]["E_p"]))
    print("  v1_tier1        AUC=%s ECE=%.4f E_p=%.4f"
          % (arms["v1_tier1"]["auc"], arms["v1_tier1"]["ece"], arms["v1_tier1"]["E_p"]))
    print("  v2_tier1        AUC=%s ECE=%.4f E_p=%.4f"
          % (arms["v2_tier1"]["auc"], arms["v2_tier1"]["ece"], arms["v2_tier1"]["E_p"]))

    # ---- red-first -----------------------------------------------------
    print("stage=red_first")
    rf_checks = red_first_module_checks()
    rf_checks.append(red_first_label_direction())

    # ---- v5 O5 ---------------------------------------------------------
    o5 = {}
    if run_o5 and not over():
        print("stage=o5_eval")
        try:
            o5 = o5_eval(deadline)
            rf_checks.extend(red_first_o5(o5))
        except Exception as exc:  # noqa: BLE001
            o5 = {"error": "%s: %s" % (type(exc).__name__, exc),
                  "traceback": traceback.format_exc()}
            print("  o5_eval error: %s" % exc)

    all_rf_ok = bool(rf_checks) and all(c["ok"] for c in rf_checks)
    redfirst = {
        "checks": rf_checks,
        "n_checks": len(rf_checks),
        "n_ok": sum(1 for c in rf_checks if c["ok"]),
        "all_ok": all_rf_ok,
        "has_s3_forbidden": any(c["name"] == "s3_feature_forbidden" and c["ok"] for c in rf_checks),
    }

    o5_ok = True
    if run_o5:
        o5_ok = bool(o5.get("scales")) if isinstance(o5, dict) else False

    # ---- three-valued semantic verdict (apparatus; NOT product) ---------
    if not all_rf_ok:
        status, reason = "UNDECIDABLE", "red_first_failed"
    elif run_o5 and not o5_ok:
        status, reason = "UNDECIDABLE", "o5_eval_incomplete"
    else:
        status, reason = "PASS", "redfirst_selfcheck_ok"

    summary = {
        "label": "W74 signal-v2 · real-trace eval + v5 O5 · model-conditional · NOT product/closure",
        "claim_level": "model-conditional",
        "product_conclusion": "NOT_RUN",
        "real_stack": "kernel-sqlite-snapshot + synthetic-v5",
        "generated_at": _utc_stamp(),
        "db": db,
        "db_exists": os.path.exists(db),
        "args": {
            "horizon": horizon, "val_frac": val_frac, "seed": seed,
            "min_steps": min_steps, "limit_sessions": limit_sessions,
        },
        "dataset": {
            "n_samples": len(samples),
            "n_sessions": len({s["session_id"] for s in samples}),
            "n_train": len(train), "n_val": len(val),
            "counts": meta.get("counts"),
            "K_type_boundedH": "W_win_boundedH%d" % int(horizon),
            "build_s": round(build_s, 3),
        },
        "signal_v2": {
            "kept": ["S2", "S6", "S1(side)"],
            "deleted": ["S3", "S4", "S5"],
            "added": ["dur_anom", "deny_retry"],
            "representation": "hawkes",
        },
        "real_trace_metrics": arms,
        "primary_comparison": {
            "baseline": "v1_tier1",
            "proposed": "v2_tier1",
            "delta_AUC": _delta(arms["v2_tier1"]["auc"], arms["v1_tier1"]["auc"]),
            "delta_ECE": _delta(arms["v2_tier1"]["ece"], arms["v1_tier1"]["ece"]),
            "delta_E_p": _delta(arms["v2_tier1"]["E_p"], arms["v1_tier1"]["E_p"]),
        },
        "o5": o5,
        "redfirst": redfirst,
        "overall_status": status,
        "overall_reason": reason,
        "residual": [
            "model-conditional; single-machine kernel-DB snapshot + synthetic v5 generator.",
            "v2 label = Tier-1 (S2∪S6) arrival in bounded H=3; dur_anom/deny_retry are predictors, not label targets.",
            "v5 O5 reuses the frozen W73 integrated engine (rate-equivalent Hawkes, alpha=0 default; E[p]≈mu).",
            "Not product / not G3 / not causal / not closed.",
        ],
    }

    _write_json(os.path.join(out_dir, "run_meta.json"), {
        "generated_at": summary["generated_at"],
        "db": db,
        "counts": meta.get("counts"),
        "build_s": round(build_s, 3),
        "duration_s": round(time.monotonic() - t0, 3),
    })
    _write_json(os.path.join(out_dir, "method.json"), {
        "claim_level": "model-conditional",
        "signal_v2": summary["signal_v2"],
        "bucket_features_v2": list(FV2.BUCKET_FEATURES_V2),
        "bucket_space_v2": FV2.BUCKET_SPACE_V2,
        "hawkes_default": {"mu": HK.DEFAULT_MU, "alpha": HK.DEFAULT_ALPHA, "beta": HK.DEFAULT_BETA},
        "policy_versions": {"v1": F1Policy.VERSION, "v2": PV2.VERSION},
    })
    _write_json(os.path.join(out_dir, "real_trace_eval.json"), {
        "arms": arms,
        "primary_comparison": summary["primary_comparison"],
    })
    _write_json(os.path.join(out_dir, "o5_eval.json"), o5)
    _write_json(os.path.join(out_dir, "redfirst.json"), redfirst)
    _write_json(os.path.join(out_dir, "summary.json"), summary)

    summary["duration_s"] = round(time.monotonic() - t0, 3)
    _write_json(os.path.join(out_dir, "summary.json"), summary)

    _write_case_result(status, reason, {
        "overall_status": status,
        "primary_comparison": summary["primary_comparison"],
        "duration_s": summary["duration_s"],
    })
    print("overall_status=%s reason=%s duration_s=%s"
          % (status, reason, summary["duration_s"]))
    return summary


def _delta(a, b):
    if a is None or b is None:
        return None
    return float(a) - float(b)


def _parse_args(argv):
    p = argparse.ArgumentParser(description="W74 signal-v2 evaluation (real trace + v5 O5)")
    p.add_argument("--db", default=DEFAULT_DB)
    p.add_argument("--out", default=None)
    p.add_argument("--horizon", type=int, default=DEFAULT_HORIZON)
    p.add_argument("--val-frac", type=float, default=DEFAULT_VAL_FRAC)
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--min-steps", type=int, default=1)
    p.add_argument("--limit-sessions", type=int, default=None)
    p.add_argument("--deadline-s", type=float, default=110.0)
    p.add_argument("--no-o5", action="store_true")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    try:
        run(
            db=args.db, out=args.out, horizon=args.horizon,
            val_frac=args.val_frac, seed=args.seed, min_steps=args.min_steps,
            limit_sessions=args.limit_sessions, deadline_s=args.deadline_s,
            run_o5=not args.no_o5,
        )
    except Exception as exc:  # noqa: BLE001
        _write_case_result("UNDECIDABLE", "internal_error:%s" % exc)
        print("overall_status=UNDECIDABLE reason=internal_error error=%s" % exc)
        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
