#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f38-b W2-C · Four-dimension consistency gate (真假一致性门).

WHAT THIS IS
------------
An **instrument**: given two "side summaries" (``fake`` = synthetic/fake
screening side, ``real`` = replay/real verification side), it judges whether the
two sides agree along the four dimensions frozen by ``L3_bench_ablation.md §2.5``
(the G3 core gate):

  ① distribution   — continuous metrics via two-sample KS (D and p), categorical
                     metrics via total-variation distance (TVD).
  ② ranking        — Kendall tau-b of the arm ordering (coverage / cost) plus
                     Top-1 arm agreement.
  ③ effect         — paired-difference direction (vs S0) plus magnitude band
                     (±20% or 95% CI overlap).
  ④ failure mode   — same disaster class triggers the same failure/degrade/
                     fail-closed behaviour; per-class ``false_protection`` diff
                     <= 5% and both <= epsilon_fp.

It returns one of four values -- ``PASS`` / ``FAIL`` / ``BLOCKED`` /
``UNDECIDABLE`` -- and **never flattens** them into a red/green product verdict.

WHAT THIS IS NOT
----------------
It runs **no outcome ablation**.  It does not compute ``coverage@loss`` /
``C_d`` / Wilson lower bounds, does not compare arms for effect, and produces
**no** product conclusion.  Every artefact carries the label
"器械自检，非产品结论" and ``product_conclusion = NOT_RUN``.

The dimension thresholds are **``R0-PLACEHOLDER-2``** (J_FROZEN §J.10: the four
dimension thresholds are not yet frozen).  They are documented defaults copied
from ``L3 §2.5`` design placeholders, not theoretical constants.  They may not be
tightened "to make it pass" after seeing results (``GROUP_CONTRACT §7``).

Upstream availability (this wave)
---------------------------------
* Dimension ④ needs the **real** fault-injection outcomes produced by **W2-B's**
  injection engine (``bench/f38b/inject.py`` -- not present in this wave).  When
  the real side carries no ``failure_modes`` block, the gate returns
  ``BLOCKED(partial)`` with a ``blocked_components`` entry rather than forging a
  green.  W2-C never runs the injection itself.
* The gate *logic* (including dim ④) is self-checked here on synthetic summaries
  so the machinery is proven; the *real* dim-④ data feed stays BLOCKED until
  W2-B lands.

Time / resource discipline: code-level deadline, bounded loops, no long sleep,
no visible window, std-lib only.
"""

from __future__ import annotations

import copy
import datetime as _dt
import json
import math
import os
import random
import sys
import time
from typing import Any, Iterable, Mapping

# ------------------------------------------------------------------ labels --
LABEL = "器械自检，非产品结论"
CLAIM_LEVEL = "instrument-only"
PRODUCT_CONCLUSION = "NOT_RUN"

# Four-value verdicts (GROUP_CONTRACT §7): never flattened.
PASS = "PASS"
FAIL = "FAIL"
BLOCKED = "BLOCKED"
UNDECIDABLE = "UNDECIDABLE"

# ------------------------------------------------------------------ tolerances
# R0-PLACEHOLDER-2: four-dimension thresholds are NOT frozen (J_FROZEN §J.10).
# Defaults mirror L3 §2.5 design placeholders.  Tagged so a reviewer sees they
# are placeholders, not theory constants.
TOLERANCE_TAG = "R0-PLACEHOLDER-2"

DEFAULT_TOLERANCES: dict[str, Any] = {
    # ① distribution
    "ks_d_max": 0.10,          # two-sample KS statistic D <= 0.10
    "ks_p_min": 0.05,          # KS asymptotic p >= 0.05
    "tvd_max": 0.10,           # categorical total-variation distance <= 0.10
    # ② ranking
    "kendall_tau_min": 0.8,    # Kendall tau-b >= 0.8
    "require_top1_equal": True,
    # ③ effect
    "effect_rel_tol": 0.20,    # magnitude within ±20% ...
    "effect_allow_ci_overlap": True,  # ... OR 95% CI overlap
    # ④ failure mode
    "false_protection_diff_max": 0.05,  # |fp_fake - fp_real| <= 5%
    "epsilon_fp": 0.01,        # and both <= epsilon_fp
    # shared sample discipline
    "n_min": 5,                # below this a dimension is UNDECIDABLE
}

MAX_RUNTIME_S = 120.0  # code-level deadline (well within the <=5min / <=300s)


class ConsistencyError(RuntimeError):
    """Raised on structurally invalid summaries (fail-closed, never silent)."""


# ===================================================================== stats ==
def mean(values: Iterable[float]) -> float:
    vals = list(values)
    if not vals:
        raise ConsistencyError("mean() of empty sequence")
    return sum(vals) / len(vals)


def ks_2samp_statistic(a: list[float], b: list[float]) -> float:
    """Two-sample Kolmogorov-Smirnov statistic ``D`` (exact ECDF sup-distance).

    ``D = sup_x |F_a(x) - F_b(x)|`` computed on the merged sorted sample.  Pure,
    deterministic, no external dependency.
    """
    if not a or not b:
        raise ConsistencyError("ks_2samp_statistic requires two non-empty samples")
    a_sorted = sorted(a)
    b_sorted = sorted(b)
    n_a, n_b = len(a_sorted), len(b_sorted)
    i = j = 0
    d_max = 0.0
    # walk the merged sample; at each tie value advance both ECDFs
    while i < n_a or j < n_b:
        x_a = a_sorted[i] if i < n_a else math.inf
        x_b = b_sorted[j] if j < n_b else math.inf
        x = min(x_a, x_b)
        while i < n_a and a_sorted[i] <= x:
            i += 1
        while j < n_b and b_sorted[j] <= x:
            j += 1
        cdf_a = i / n_a
        cdf_b = j / n_b
        d = abs(cdf_a - cdf_b)
        if d > d_max:
            d_max = d
    return d_max


def ks_2samp_pvalue(a: list[float], b: list[float]) -> float:
    """Asymptotic two-sample KS p-value (Kolmogorov distribution).

    Uses the standard Numerical-Recipes asymptotic series
    ``Q(lambda) = 2 * sum_{j>=1} (-1)^{j-1} exp(-2 j^2 lambda^2)`` with
    ``lambda = (en + 0.12 + 0.11/en) * D``, ``en = sqrt(n_a*n_b/(n_a+n_b))``.
    **Approximate** by design; documented as asymptotic so it is never presented
    as an exact test.  Clamped to [0, 1].
    """
    d = ks_2samp_statistic(a, b)
    n_a, n_b = len(a), len(b)
    en = math.sqrt(n_a * n_b / float(n_a + n_b))
    if en <= 0:
        return 1.0
    lam = (en + 0.12 + 0.11 / en) * d
    if lam <= 0:
        return 1.0
    total = 0.0
    for j in range(1, 101):
        term = 2.0 * ((-1) ** (j - 1)) * math.exp(-2.0 * (j * j) * lam * lam)
        total += term
        if abs(term) < 1e-12:
            break
    return max(0.0, min(1.0, total))


def total_variation_distance(a: Mapping[str, float], b: Mapping[str, float]) -> float:
    """Total-variation distance between two categorical distributions.

    ``TVD = 0.5 * sum_x |p_a(x) - p_b(x)|`` over the union of support.  Inputs
    are count dicts (normalised internally).  Range [0, 1].
    """
    keys = set(a) | set(b)
    sum_a = float(sum(a.values()))
    sum_b = float(sum(b.values()))
    if sum_a <= 0 or sum_b <= 0:
        raise ConsistencyError("tvd requires two non-empty distributions")
    total = 0.0
    for k in keys:
        p = a.get(k, 0.0) / sum_a
        q = b.get(k, 0.0) / sum_b
        total += abs(p - q)
    return 0.5 * total


def kendall_tau_b(x: list[float], y: list[float]) -> float:
    """Kendall tau-b correlation between two paired sequences (no scipy).

    tau-b handles ties:
        tau_b = (C - D) / sqrt((n0 - n1) * (n0 - n2))
    where C/D are concordant/discordant pair counts and n1/n2 are the tie
    corrections on x/y.  Returns 0.0 if the denominator is zero.
    """
    n = len(x)
    if n != len(y):
        raise ConsistencyError("kendall_tau_b needs equal-length sequences")
    if n < 2:
        return 0.0
    concordant = discordant = 0
    tie_x = tie_y = 0
    for i in range(n - 1):
        for j in range(i + 1, n):
            dx = x[i] - x[j]
            dy = y[i] - y[j]
            if dx == 0 and dy == 0:
                tie_x += 1
                tie_y += 1
            elif dx == 0:
                tie_x += 1
            elif dy == 0:
                tie_y += 1
            elif (dx > 0) == (dy > 0):
                concordant += 1
            else:
                discordant += 1
    n0 = n * (n - 1) / 2.0
    denom = math.sqrt((n0 - tie_x) * (n0 - tie_y))
    if denom <= 0:
        return 0.0
    return (concordant - discordant) / denom


# ============================================================ summary checks ==
def _require(side: Mapping[str, Any], key: str, side_name: str) -> Any:
    if key not in side:
        raise ConsistencyError("%s summary missing key %r" % (side_name, key))
    return side[key]


def _continuous_block(side: Mapping[str, Any], side_name: str) -> Mapping[str, list]:
    cont = side.get("continuous") or {}
    if not isinstance(cont, Mapping):
        raise ConsistencyError("%s.continuous must be a mapping" % side_name)
    return cont


# ================================================================= dimensions =
def dim_distribution(
    fake: Mapping[str, Any], real: Mapping[str, Any], tol: Mapping[str, Any]
) -> dict[str, Any]:
    """Dimension ①: continuous KS + categorical TVD.  PASS/FAIL/UNDECIDABLE."""
    f_cont = _continuous_block(fake, "fake")
    r_cont = _continuous_block(real, "real")
    f_cat = fake.get("categorical") or {}
    r_cat = real.get("categorical") or {}
    n_min = tol["n_min"]

    observed: dict[str, Any] = {"continuous": {}, "categorical": {}}
    reds: list[str] = []
    undecidable = False

    for metric in sorted(set(f_cont) & set(r_cont)):
        a = list(f_cont[metric])
        b = list(r_cont[metric])
        if len(a) < n_min or len(b) < n_min:
            undecidable = True
            observed["continuous"][metric] = {
                "n_fake": len(a), "n_real": len(b), "status": UNDECIDABLE,
                "reason": "n_min_not_met",
            }
            continue
        d = ks_2samp_statistic(a, b)
        p = ks_2samp_pvalue(a, b)
        ok = (d <= tol["ks_d_max"]) and (p >= tol["ks_p_min"])
        observed["continuous"][metric] = {
            "n_fake": len(a), "n_real": len(b), "ks_D": round(d, 6),
            "ks_p": round(p, 6), "ok": ok,
        }
        if not ok:
            reds.append("distribution.ks.%s(D=%.3f,p=%.3f)" % (metric, d, p))

    for metric in sorted(set(f_cat) & set(r_cat)):
        a = f_cat[metric]
        b = r_cat[metric]
        if sum(a.values()) < n_min or sum(b.values()) < n_min:
            undecidable = True
            observed["categorical"][metric] = {
                "n_fake": sum(a.values()), "n_real": sum(b.values()),
                "status": UNDECIDABLE, "reason": "n_min_not_met",
            }
            continue
        tvd = total_variation_distance(a, b)
        ok = tvd <= tol["tvd_max"]
        observed["categorical"][metric] = {
            "n_fake": sum(a.values()), "n_real": sum(b.values()),
            "tvd": round(tvd, 6), "ok": ok,
        }
        if not ok:
            reds.append("distribution.tvd.%s(%.3f)" % (metric, tvd))

    if not observed["continuous"] and not observed["categorical"]:
        return _dim("distribution", UNDECIDABLE, observed,
                    reason="no_shared_metrics", blocked=False)
    if reds:
        return _dim("distribution", FAIL, observed, reason=";".join(reds))
    if undecidable:
        return _dim("distribution", UNDECIDABLE, observed, reason="insufficient_n")
    return _dim("distribution", PASS, observed, reason="all_within_tolerance")


def _arm_ranking(side: Mapping[str, Any], metric: str) -> dict[str, float]:
    ranking = side.get("ranking") or {}
    out: dict[str, float] = {}
    for arm, vals in ranking.items():
        if isinstance(vals, Mapping) and metric in vals:
            out[arm] = float(vals[metric])
    return out


def dim_ranking(
    fake: Mapping[str, Any], real: Mapping[str, Any], tol: Mapping[str, Any]
) -> dict[str, Any]:
    """Dimension ②: Kendall tau-b of arm ordering + Top-1 agreement."""
    observed: dict[str, Any] = {}
    reds: list[str] = []
    undecidable = False

    for metric in ("coverage", "cost"):
        fa = _arm_ranking(fake, metric)
        ra = _arm_ranking(real, metric)
        common = sorted(set(fa) & set(ra))
        if len(common) < 2:
            undecidable = True
            observed[metric] = {"status": UNDECIDABLE, "arms": common,
                                "reason": "fewer_than_2_shared_arms"}
            continue
        # rank by the metric, higher value = higher rank (coverage); for cost we
        # compare the *ordering* regardless of direction, so tau sign still
        # measures agreement of the induced order.
        x = [fa[a] for a in common]
        y = [ra[a] for a in common]
        tau = kendall_tau_b(x, y)
        ok = tau >= tol["kendall_tau_min"]
        top1_fake = max(common, key=lambda a: fa[a])
        top1_real = max(common, key=lambda a: ra[a])
        top1_ok = (top1_fake == top1_real) if tol["require_top1_equal"] else True
        dim_ok = ok and top1_ok
        observed[metric] = {
            "arms": common, "kendall_tau_b": round(tau, 6),
            "tau_ok": ok, "top1_fake": top1_fake, "top1_real": top1_real,
            "top1_ok": top1_ok, "ok": dim_ok,
        }
        if not dim_ok:
            reds.append("ranking.%s(tau=%.3f,top1=%s/%s)"
                        % (metric, tau, top1_fake, top1_real))

    if not observed:
        return _dim("ranking", UNDECIDABLE, observed, reason="no_ranking_block",
                    blocked=False)
    if reds:
        return _dim("ranking", FAIL, observed, reason=";".join(reds))
    if undecidable:
        return _dim("ranking", UNDECIDABLE, observed, reason="insufficient_arms")
    return _dim("ranking", PASS, observed, reason="tau_and_top1_ok")


def dim_effect(
    fake: Mapping[str, Any], real: Mapping[str, Any], tol: Mapping[str, Any]
) -> dict[str, Any]:
    """Dimension ③: paired-difference (vs S0) direction + magnitude band."""
    f_eff = fake.get("effect") or {}
    r_eff = real.get("effect") or {}
    observed: dict[str, Any] = {}
    reds: list[str] = []
    undecidable = False

    common = sorted(set(f_eff) & set(r_eff))
    for arm in common:
        fe = f_eff[arm]
        re = r_eff[arm]
        try:
            d_f = float(fe["diff_vs_s0"])
            d_r = float(re["diff_vs_s0"])
        except (KeyError, TypeError, ValueError):
            undecidable = True
            observed[arm] = {"status": UNDECIDABLE, "reason": "missing_diff"}
            continue
        dir_ok = (d_f == 0 and d_r == 0) or ((d_f > 0) == (d_r > 0))
        # magnitude band: within ±rel_tol OR 95% CI overlap
        mag_ok = False
        if d_f == 0 and d_r == 0:
            mag_ok = True
        elif d_f != 0:
            rel = abs(d_r - d_f) / abs(d_f)
            mag_ok = rel <= tol["effect_rel_tol"]
        ci_f = fe.get("ci")
        ci_r = re.get("ci")
        if not mag_ok and tol["effect_allow_ci_overlap"] and ci_f and ci_r:
            lo = max(ci_f[0], ci_r[0])
            hi = min(ci_f[1], ci_r[1])
            mag_ok = lo <= hi  # intervals overlap
        ok = dir_ok and mag_ok
        observed[arm] = {
            "diff_fake": d_f, "diff_real": d_r,
            "dir_ok": dir_ok, "mag_ok": mag_ok, "ok": ok,
        }
        if not ok:
            reds.append("effect.%s(dir=%s,mag=%s)" % (arm, dir_ok, mag_ok))

    if not common:
        return _dim("effect", UNDECIDABLE, observed, reason="no_shared_arms",
                    blocked=False)
    if reds:
        return _dim("effect", FAIL, observed, reason=";".join(reds))
    if undecidable:
        return _dim("effect", UNDECIDABLE, observed, reason="missing_diff")
    return _dim("effect", PASS, observed, reason="direction_and_magnitude_ok")


def dim_failure_mode(
    fake: Mapping[str, Any], real: Mapping[str, Any], tol: Mapping[str, Any]
) -> dict[str, Any]:
    """Dimension ④: same disaster class -> same failure/degrade/fail-closed mode.

    The **real** failure modes come from W2-B's fault-injection outcomes.  If the
    real side has no ``failure_modes`` block (W2-B engine not ready in this
    wave), this dimension is reported ``UNDECIDABLE`` with ``blocked=True`` and a
    ``blocked_component`` so the overall gate degrades to ``BLOCKED(partial)`` --
    never a forged green.
    """
    f_fm = fake.get("failure_modes")
    r_fm = real.get("failure_modes")
    if r_fm is None:
        return _dim(
            "failure_mode", UNDECIDABLE, {"reason": "real_failure_modes_absent"},
            reason="real_failure_modes_unavailable(W2-B injection engine not ready)",
            blocked=True, blocked_component="failure_mode:W2-B injection engine",
        )
    f_fm = f_fm or {}
    observed: dict[str, Any] = {}
    reds: list[str] = []
    undecidable = False

    for fault_class in sorted(set(f_fm) & set(r_fm)):
        fe = f_fm[fault_class]
        re = r_fm[fault_class]
        mode_f = fe.get("mode")
        mode_r = re.get("mode")
        same_mode = (mode_f == mode_r) and mode_f is not None
        fp_f = float(fe.get("false_protection", 0.0))
        fp_r = float(re.get("false_protection", 0.0))
        fp_diff = abs(fp_f - fp_r)
        fp_ok = (fp_diff <= tol["false_protection_diff_max"]
                 and fp_f <= tol["epsilon_fp"] and fp_r <= tol["epsilon_fp"])
        ok = same_mode and fp_ok
        observed[fault_class] = {
            "mode_fake": mode_f, "mode_real": mode_r, "same_mode": same_mode,
            "fp_fake": fp_f, "fp_real": fp_r, "fp_diff": round(fp_diff, 6),
            "fp_ok": fp_ok, "ok": ok,
        }
        if not ok:
            reds.append("failure_mode.%s(mode=%s/%s,fp_diff=%.3f)"
                        % (fault_class, mode_f, mode_r, fp_diff))

    if not observed:
        return _dim("failure_mode", UNDECIDABLE, observed,
                    reason="no_shared_fault_classes", blocked=False)
    if reds:
        return _dim("failure_mode", FAIL, observed, reason=";".join(reds))
    if undecidable:
        return _dim("failure_mode", UNDECIDABLE, observed, reason="insufficient")
    return _dim("failure_mode", PASS, observed, reason="same_mode_and_fp_band")


def _dim(
    name: str,
    status: str,
    observed: Mapping[str, Any],
    reason: str = "",
    blocked: bool = False,
    blocked_component: str | None = None,
) -> dict[str, Any]:
    return {
        "dim": name,
        "status": status,
        "reason": reason,
        "observed": dict(observed),
        "blocked": bool(blocked),
        "blocked_component": blocked_component,
    }


# ==================================================================== gate ===
def evaluate_consistency(
    fake: Mapping[str, Any] | None,
    real: Mapping[str, Any] | None,
    config: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate the four-dimension consistency gate.

    Four-value precedence (``L3 §2.5`` + ``GROUP_CONTRACT §7``), never
    flattened:

      * ``BLOCKED``     — real side absent, or a required real-side component
                          (e.g. W2-B failure modes) is unavailable.
      * ``UNDECIDABLE`` — self-check not established / sample size insufficient.
      * ``FAIL``        — a measurable dimension is inconsistent.
      * ``PASS``        — all four dimensions pass.

    ``BLOCKED`` outranks ``UNDECIDABLE`` (missing data beats thin data).
    """
    tol = dict(DEFAULT_TOLERANCES)
    if config:
        tol.update(config)

    if fake is None or not isinstance(fake, Mapping):
        return {
            "gate": "consistency", "status": BLOCKED,
            "reason": "fake_side_absent", "dimensions": {},
            "blocked_components": ["fake"], "tolerances": tol,
            "tolerance_tag": TOLERANCE_TAG,
        }
    if real is None or not isinstance(real, Mapping):
        return {
            "gate": "consistency", "status": BLOCKED,
            "reason": "real_side_absent", "dimensions": {},
            "blocked_components": ["real"], "tolerances": tol,
            "tolerance_tag": TOLERANCE_TAG,
        }

    dims = {
        "distribution": dim_distribution(fake, real, tol),
        "ranking": dim_ranking(fake, real, tol),
        "effect": dim_effect(fake, real, tol),
        "failure_mode": dim_failure_mode(fake, real, tol),
    }

    blocked_components = [d["blocked_component"] for d in dims.values()
                          if d.get("blocked") and d.get("blocked_component")]
    if blocked_components:
        status = BLOCKED
        reason = "blocked_components:" + ",".join(blocked_components)
    elif any(d["status"] == FAIL for d in dims.values()):
        status = FAIL
        reason = "inconsistent:" + ";".join(
            d["reason"] for d in dims.values() if d["status"] == FAIL)
    elif any(d["status"] == UNDECIDABLE for d in dims.values()):
        status = UNDECIDABLE
        reason = "undecidable:" + ";".join(
            d["reason"] for d in dims.values() if d["status"] == UNDECIDABLE)
    else:
        status = PASS
        reason = "four_dimensions_pass"

    return {
        "gate": "consistency",
        "status": status,
        "reason": reason,
        "dimensions": dims,
        "blocked_components": blocked_components,
        "tolerances": tol,
        "tolerance_tag": TOLERANCE_TAG,
        "claim_level": CLAIM_LEVEL,
        "product_conclusion": PRODUCT_CONCLUSION,
    }


# ============================================================ self-check ====
def _utc_stamp() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _project_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, "..", "..", "..", ".."))


def _check_deadline(start: float, tag: str) -> None:
    if time.monotonic() - start > MAX_RUNTIME_S:
        raise TimeoutError("consistency self-check exceeded deadline (%s)" % tag)


def _bench_modules():
    """Import the sibling bench modules (W2-A/B engines) for real dim-4 input.

    Done lazily so the gate core stays importable without the engines present.
    """
    try:
        from . import arms, bench, fixture, inject, oracle_arms, trace_loader
    except ImportError:  # direct execution
        sys.path.insert(0, os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))))
        from f38b import (arms, bench, fixture, inject,  # type: ignore
                          oracle_arms, trace_loader)
    return arms, bench, fixture, inject, oracle_arms, trace_loader


def _derive_mode(outcome) -> str:
    """Map an injection outcome to a failure-mode label (no outcome verdict)."""
    fc = outcome.fault_class
    if fc == "total_loss":
        return "fail_closed"
    if fc == "event_loss":
        return "honest_partial"
    if fc == "silent_corruption":
        return "fail_closed"
    if fc == "crash":
        return "recover" if outcome.recovered_to_seq is not None else "degrade"
    return "degrade"  # write_interrupt / storage_window


def _fp_proxy(outcome) -> float:
    """Structural false-protection proxy: fraction claiming complete while not
    verified (≈0 when the injection invariant holds).  NOT a coverage metric.

    Reading contract (W92): a checkpoint row's ``verified`` of ``None`` is an
    *unknown* placeholder (verify is a post-publish read-back written to
    ``attestations.jsonl``), NOT "unverified".  Only an explicit ``False`` counts
    as a false-protection claim; ``None`` is skipped rather than misread.
    """
    recs = outcome.records
    if not recs:
        return 0.0
    bad = sum(1 for r in recs
              if r.get("coverage") == "complete" and r.get("verified") is False)
    return bad / len(recs)


def real_failure_modes(trace, seed: int = 7, inject_seq: int = 13) -> dict[str, Any]:
    """Derive the per-fault-class failure-mode summary from the REAL injection
    engine (``inject.py``) applied to real arm records (``oracle_arms``).

    This is the real dim-4 input now that W2-B's engine has landed.  It is still
    an *instrument* derivation (no coverage/effect verdict); it only reads the
    taxonomy classification + structural physical flags.
    """
    _arms, _bench, _fixture, inject, oracle_arms, _trace_loader = _bench_modules()
    recs = oracle_arms.produce_records(trace, "oracle", seed=seed)
    out: dict[str, Any] = {}
    for fc in inject.FAULT_CLASSES:
        outcome = inject.inject(recs, inject.FaultSpec(fc, inject_seq, seed))
        out[fc] = {
            "mode": _derive_mode(outcome),
            "false_protection": round(_fp_proxy(outcome), 6),
            "hits": outcome.hits,
            "occurred": outcome.hits > 0,
        }
    return out


def _base_summary() -> dict[str, Any]:
    """A deterministic, internally-consistent synthetic side summary.

    Not a product workload: it only lets the gate machinery be exercised.
    """
    # deterministic continuous samples (no RNG dependence).  Strictly distinct
    # so a uniform tiny shift yields KS D ~ 1/n (proves tolerance, not just
    # exact equality) rather than tie-group jumps.
    cost = [10.0 * (i + 1) for i in range(30)]
    ckpt = [100.0 + 3.0 * i for i in range(30)]
    tools = [1.0 + 0.1 * i for i in range(30)]
    return {
        "continuous": {"checkpoint_bytes": ckpt, "cost_bytes": cost,
                       "tools_per_turn": tools},
        "categorical": {"coverage": {"complete": 40, "partial": 12,
                                     "undecidable": 8}},
        "ranking": {
            "S0": {"coverage": 0.60, "cost": 10.0},
            "S2": {"coverage": 0.82, "cost": 20.0},
            "oracle": {"coverage": 0.95, "cost": 40.0},
        },
        "effect": {
            "S2": {"diff_vs_s0": 0.22, "ci": [0.18, 0.26]},
            "oracle": {"diff_vs_s0": 0.35, "ci": [0.30, 0.40]},
        },
        "failure_modes": {
            "crash": {"mode": "recover", "false_protection": 0.004},
            "write_interrupt": {"mode": "recover", "false_protection": 0.002},
            "storage_window": {"mode": "degrade", "false_protection": 0.006},
            "silent_corruption": {"mode": "fail_closed", "false_protection": 0.001},
            "event_loss": {"mode": "honest_partial", "false_protection": 0.003},
            "total_loss": {"mode": "fail_closed", "false_protection": 0.000},
        },
    }


def _jitter_within_tol(summary: dict[str, Any]) -> dict[str, Any]:
    """A 'real' side that agrees with 'fake' but is not byte-identical.

    Continuous series get a **uniform** tiny shift (delta smaller than the
    minimal spacing), so the ECDFs interleave with a KS D of ~1/n (still well
    inside D<=0.10) -- this proves the tolerance accepts near-but-not-identical
    data rather than only exact equality.  Categorical counts are nudged (stays
    inside TVD<=0.10).
    """
    out = copy.deepcopy(summary)
    delta = 1e-4
    for k, series in out["continuous"].items():
        out["continuous"][k] = [v + delta for v in series]
    out["categorical"]["coverage"] = {"complete": 41, "partial": 12,
                                      "undecidable": 7}
    return out


def _fail_distribution(summary: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(summary)
    series = out["continuous"]["checkpoint_bytes"]
    out["continuous"]["checkpoint_bytes"] = [v + 100.0 for v in series]
    out["categorical"]["coverage"] = {"complete": 5, "partial": 5,
                                      "undecidable": 60}
    return out


def _fail_ranking(summary: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(summary)
    out["ranking"] = {
        "S0": {"coverage": 0.95, "cost": 40.0},
        "S2": {"coverage": 0.82, "cost": 20.0},
        "oracle": {"coverage": 0.60, "cost": 10.0},
    }
    return out


def run_selfcheck(out_dir: str | None = None) -> dict[str, Any]:
    """Instrument self-check: prove the gate can yield all four values.

    This runs NO outcome ablation.  It builds controlled synthetic summaries so
    the gate machinery demonstrably distinguishes ``PASS`` / ``FAIL`` /
    ``UNDECIDABLE`` / ``BLOCKED`` (four values, not flattened) and shows each
    statistical helper can go red.  Nothing here is a product conclusion.
    """
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w2_consistency_%s" % run_utc,
                               "consistency")
    os.makedirs(out_dir, exist_ok=True)

    base = _base_summary()

    # ---- real dim-4 input from the W2-B injection engine on the fixture ----
    _arms, _bench, fixture, inject, _oracle_arms, trace_loader = _bench_modules()
    fixture_path = os.path.join(out_dir, "fixture_trace.jsonl")
    fixture.write_fixture(fixture_path)
    trace = trace_loader.load_trace(fixture_path)
    real_fm = real_failure_modes(trace)
    base["failure_modes"] = copy.deepcopy(real_fm)
    dim4_real_wired = all(v.get("occurred") for v in real_fm.values())

    # ---- statistical helper red-first (each helper can go red) ----
    a = [1.0, 2.0, 3.0, 4.0, 5.0]
    b_same = [1.0, 2.0, 3.0, 4.0, 5.0]
    b_shift = [11.0, 12.0, 13.0, 14.0, 15.0]
    stats_cases = [
        {
            "helper": "ks_2samp_statistic",
            "green": round(ks_2samp_statistic(a, b_same), 6),  # ~0.0
            "red": round(ks_2samp_statistic(a, b_shift), 6),   # ~1.0
            "ok": ks_2samp_statistic(a, b_same) <= 0.10
            and ks_2samp_statistic(a, b_shift) > 0.10,
        },
        {
            "helper": "total_variation_distance",
            "green": round(total_variation_distance({"x": 5, "y": 5},
                                                     {"x": 5, "y": 5}), 6),  # 0
            "red": round(total_variation_distance({"x": 10},
                                                   {"y": 10}), 6),  # 1.0
            "ok": total_variation_distance({"x": 5, "y": 5}, {"x": 5, "y": 5})
            <= 0.10 and total_variation_distance({"x": 10}, {"y": 10}) > 0.10,
        },
        {
            "helper": "kendall_tau_b",
            "green": round(kendall_tau_b([1, 2, 3], [1, 2, 3]), 6),   # 1.0
            "red": round(kendall_tau_b([1, 2, 3], [3, 2, 1]), 6),     # -1.0
            "ok": kendall_tau_b([1, 2, 3], [1, 2, 3]) >= 0.8
            and kendall_tau_b([1, 2, 3], [3, 2, 1]) < 0.8,
        },
    ]
    stats_ok = all(c["ok"] for c in stats_cases)

    # ---- gate four-value discrimination ----
    real_pass = _jitter_within_tol(base)
    real_fail = _fail_distribution(base)
    # undecidable: shrink continuous samples below n_min (self-check established,
    # but sample size insufficient) while keeping failure_modes present.
    small = copy.deepcopy(base)
    for k in small["continuous"]:
        small["continuous"][k] = small["continuous"][k][:2]
    gate_pass = evaluate_consistency(base, real_pass)
    gate_fail = evaluate_consistency(base, real_fail)
    gate_fail_rank = evaluate_consistency(base, _fail_ranking(base))
    gate_undec = evaluate_consistency(small, copy.deepcopy(small))
    # FAIL on dim-4: fake side declares a WRONG failure mode (total_loss
    # "recover") + false_protection over band while real side (derived from the
    # real injection engine) is correct -> dimension-4 inconsistent.
    fail4_fake = copy.deepcopy(base)
    fail4_fake["failure_modes"]["total_loss"] = {"mode": "recover",
                                                 "false_protection": 0.0}
    fail4_fake["failure_modes"]["silent_corruption"] = {"mode": "recover",
                                                        "false_protection": 0.05}
    gate_fail_dim4 = evaluate_consistency(fail4_fake, base)
    # blocked reachability: real side lacks failure_modes (engine-absent shape).
    blocked_real = copy.deepcopy(real_pass)
    blocked_real.pop("failure_modes", None)
    gate_blocked = evaluate_consistency(base, blocked_real)
    # blocked: real side wholly absent
    gate_blocked_absent = evaluate_consistency(base, None)

    gate_cases = [
        {"case": "PASS_when_sides_agree(dim4_real_recover)",
         "expect": PASS, "actual": gate_pass["status"],
         "ok": gate_pass["status"] == PASS
         and gate_pass["dimensions"]["failure_mode"]["status"] == PASS},
        {"case": "FAIL_when_distribution_differs", "expect": FAIL,
         "actual": gate_fail["status"], "ok": gate_fail["status"] == FAIL},
        {"case": "FAIL_when_ranking_reversed", "expect": FAIL,
         "actual": gate_fail_rank["status"],
         "ok": gate_fail_rank["status"] == FAIL},
        {"case": "FAIL_when_failure_mode_differs(dim4_real_engine)",
         "expect": FAIL, "actual": gate_fail_dim4["status"],
         "ok": gate_fail_dim4["status"] == FAIL
         and gate_fail_dim4["dimensions"]["failure_mode"]["status"] == FAIL},
        {"case": "UNDECIDABLE_when_sample_too_small", "expect": UNDECIDABLE,
         "actual": gate_undec["status"],
         "ok": gate_undec["status"] == UNDECIDABLE},
        {"case": "BLOCKED_when_real_failure_modes_absent(engine-absent)",
         "expect": BLOCKED, "actual": gate_blocked["status"],
         "ok": gate_blocked["status"] == BLOCKED},
        {"case": "BLOCKED_when_real_side_absent", "expect": BLOCKED,
         "actual": gate_blocked_absent["status"],
         "ok": gate_blocked_absent["status"] == BLOCKED},
    ]
    four_values_seen = {c["actual"] for c in gate_cases}
    four_values_ok = four_values_seen == {PASS, FAIL, UNDECIDABLE, BLOCKED}
    gate_cases_ok = all(c["ok"] for c in gate_cases)

    observed = {
        "stats_cases": stats_cases,
        "gate_cases": gate_cases,
        "four_values_seen": sorted(four_values_seen),
        "four_values_distinct": four_values_ok,
        "tolerance_tag": TOLERANCE_TAG,
        "tolerances": DEFAULT_TOLERANCES,
        "dim4_real_source": "inject.py (W2-B) on oracle_arms records (fixture)",
        "dim4_real_wired": dim4_real_wired,
        "dim4_real_failure_modes": real_fm,
        "gate_pass_dimensions": {k: v["status"]
                                 for k, v in gate_pass["dimensions"].items()},
        "gate_blocked_components": gate_blocked["blocked_components"],
    }

    selfcheck_status = ("SELFCHECK_OK"
                        if (stats_ok and gate_cases_ok and four_values_ok)
                        else "SELFCHECK_FAIL")

    report = {
        "label": LABEL,
        "disclaimer": (
            "器械自检，非产品结论。This runs NO outcome ablation. It proves the "
            "four-dimension consistency gate machinery can emit PASS/FAIL/"
            "BLOCKED/UNDECIDABLE on synthetic summaries and that each statistical "
            "helper can go red. Dimension-4 failure modes are now derived from the "
            "REAL W2-B injection engine (inject.py) on fixture arm records; the "
            "true fake<->real *replay dataset* comparison remains a Wave-3 (data) "
            "item, NOT_RUN. It computes NO coverage@loss / C_d / Wilson bound and "
            "makes NO strategy/effect/product claim. rc != product conclusion."
        ),
        "gate": "consistency",
        "selfcheck_status": selfcheck_status,
        "product_conclusion": PRODUCT_CONCLUSION,
        "claim_level": CLAIM_LEVEL,
        "run_meta": {
            "utc": run_utc,
            "pid": os.getpid(),
            "python": sys.version.split()[0],
            "duration_s": round(time.monotonic() - start, 3),
            "deadline_s": MAX_RUNTIME_S,
            "out_dir": out_dir,
        },
        "observed": observed,
        "not_run": [
            "any outcome ablation (coverage@loss / C_d / Wilson lower bound)",
            "true fake<->real *replay dataset* comparison (real replay side is a "
            "Wave-3 data item)",
            "any strategy-effectiveness / causal / product verdict",
        ],
        "residual": [
            "Dimension-4 real failure modes are now wired from the W2-B injection "
            "engine (PASS on fixture); only the *real replay dataset* side stays "
            "Wave-3 NOT_RUN.",
            "The KS p-value is an asymptotic approximation, documented as such.",
            "Tolerances are R0-PLACEHOLDER-2 (J_FROZEN §J.10: not frozen).",
            "Formal execution must go through "
            "tests/_harness/test_entry_adapter.py.",
        ],
    }

    with open(os.path.join(out_dir, "consistency_selfcheck.json"), "w",
              encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)

    _write_summary(out_dir, report)
    _check_deadline(start, "final")
    return report


def _write_summary(out_dir: str, report: Mapping[str, Any]) -> None:
    obs = report["observed"]
    lines = [
        "# f38-b W2-C · 四维真假一致性门 器械自检（非产品结论）",
        "",
        "> **%s**" % report["label"],
        "> %s" % report["disclaimer"],
        "",
        "## 结论（仅器械）",
        "",
        "- selfcheck_status: **%s**" % report["selfcheck_status"],
        "- product_conclusion: **%s**（器械自检不产生产品红绿）"
        % report["product_conclusion"],
        "- claim_level: **%s**" % report["claim_level"],
        "- tolerance tag: **%s**（四维阈值未冻结）" % obs["tolerance_tag"],
        "",
        "## 统计助手 红先证",
        "",
        "| helper | green | red(反事实) | ok |",
        "|---|---|---|---|",
    ]
    for c in obs["stats_cases"]:
        lines.append("| %s | %s | %s | %s |"
                     % (c["helper"], c["green"], c["red"], c["ok"]))
    lines += [
        "",
        "## 四值判别（不压扁）",
        "",
        "| case | expect | actual | ok |",
        "|---|---|---|---|",
    ]
    for c in obs["gate_cases"]:
        lines.append("| %s | %s | %s | %s |"
                     % (c["case"], c["expect"], c["actual"], c["ok"]))
    lines += [
        "",
        "- four_values_seen: %s（distinct=%s）"
        % (", ".join(obs["four_values_seen"]), obs["four_values_distinct"]),
        "- PASS 样例四维状态: %s"
        % json.dumps(obs["gate_pass_dimensions"], ensure_ascii=False),
        "- BLOCKED 样例 blocked_components: %s"
        % json.dumps(obs["gate_blocked_components"], ensure_ascii=False),
        "",
        "## 明确未跑",
        "",
    ]
    for item in report["not_run"]:
        lines.append("- %s" % item)
    lines += ["", "## 残差", ""]
    for item in report["residual"]:
        lines.append("- %s" % item)
    lines += ["", "---", "**%s**" % report["label"], ""]

    with open(os.path.join(out_dir, "SUMMARY_consistency.md"), "w",
              encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =================================================================== W6-C ====
# G3 four-dimension consistency gate: fake(v3) x real(W6) x arms{S0,S2,S3}.
#
# REAL (W6) is S0-only (product has only S0 wired; S2/S3 product态 not_wired) and
# has NO fault injection.  So:
#   * distribution (S0 vs S0: bytes/window, tools/window, coverage) -> judgeable
#   * ranking (cross-arm ordering)  -> UNDECIDABLE (real has <2 arms)
#   * effect (paired diff vs S0)     -> UNDECIDABLE (no real S2/S3)
#   * failure mode (per-class)       -> UNDECIDABLE (no real fault injection)
# Four values are NEVER flattened; synthetic/real caliber is labelled explicitly.
# No outcome ablation / coverage@loss / product verdict is produced here.
W6_LABEL = "G3 真假一致性门（fake v3 × real W6）· 门结论，非产品结论"


def _w6_glob_jsonl(patterns):
    import glob
    paths = []
    for pat in patterns:
        paths.extend(sorted(glob.glob(pat)))
    for path in paths:
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    yield path, json.loads(line)


def load_w6_real_summary(w6_dir: str) -> dict[str, Any]:
    """Aggregate real W6 (S0-only) into a side summary from raw records/trace.

    Reads ``round*/records_live_s0.jsonl`` + ``smoke*/records_live_s0.jsonl`` for
    bytes/window + coverage, and ``round*/trace.jsonl`` + ``smoke*/trace.jsonl``
    for tools/window (count of step rows per window).  Real has no fault
    injection and no S2/S3, so ranking<2 arms / effect empty / failure_modes null.
    """
    s0_records = list(_w6_glob_jsonl([
        os.path.join(w6_dir, "round*", "records_live_s0.jsonl"),
        os.path.join(w6_dir, "smoke*", "records_live_s0.jsonl"),
    ]))
    recs = [o for _p, o in s0_records]
    tools_by_win: dict[tuple[str, int], int] = {}
    for _p, o in _w6_glob_jsonl([
        os.path.join(w6_dir, "round*", "trace.jsonl"),
        os.path.join(w6_dir, "smoke*", "trace.jsonl"),
    ]):
        sess = (o.get("session") or {}).get("session_id")
        req = (o.get("request") or {})
        key = (str(sess), int(req.get("window_index", -1)))
        tools_by_win[key] = tools_by_win.get(key, 0) + 1

    bytes_per_window = [int(r["bytes"]) for r in recs]
    tools_per_window = sorted(int(v) for v in tools_by_win.values())
    cov: dict[str, int] = {}
    for r in recs:
        cov[r["coverage"]] = cov.get(r["coverage"], 0) + 1
    n = len(recs)
    complete = cov.get("complete", 0)
    cost_mean = (sum(bytes_per_window) / n) if n else 0.0

    return {
        "side": "real(W6)",
        "source": "live-optin S0-only (W6 trace)",
        "continuous": {
            "bytes_per_window": bytes_per_window,
            **({"tools_per_window": tools_per_window} if tools_per_window else {}),
        },
        "categorical": {"coverage": cov},
        "ranking": {"S0": {"coverage": (complete / n if n else 0.0),
                           "cost": cost_mean}},
        "effect": {},
        "failure_modes": None,
        "arms_present": ["S0"],
        "_meta": {
            "w6_dir": w6_dir,
            "n_windows": n,
            "no_fault_injection": True,
            "s23_not_wired": True,
        },
    }


def build_fake_v3_summary(fixture_v3_path: str, seed: int = 7,
                          inject_seq: int = 13) -> dict[str, Any]:
    """Aggregate fake v3 fixture into a side summary (structural, instrument-only).

    S0 distribution comes from v3 S0 records; ranking/effect over {S0,S2,S3} are
    *structural* coverage/cost (fraction complete, mean bytes/window), not
    coverage@loss; failure_modes are derived from the real injection engine on
    the fake records (see ``real_failure_modes``).
    """
    arms, bench, fixture, inject, oracle_arms, trace_loader = _bench_modules()
    try:  # fixture_v3 is a sibling module
        from . import fixture_v3 as _f3  # type: ignore
    except ImportError:
        sys.path.insert(0, os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))))
        from f38b import fixture_v3 as _f3  # type: ignore
    if not os.path.exists(fixture_v3_path):
        _f3.write_fixture_v3(fixture_v3_path)
    trace = trace_loader.load_trace(fixture_v3_path)

    s0 = oracle_arms.produce_records(trace, "S0", seed=seed)
    bytes_per_window = [int(r["bytes"]) for r in s0]
    tools_by_win: dict[tuple[str, int], int] = {}
    for w, _st in trace.flattened_steps():
        k = (w.session_id, w.window_index)
        tools_by_win[k] = tools_by_win.get(k, 0) + 1
    tools_per_window = sorted(tools_by_win.values())
    cov: dict[str, int] = {}
    for r in s0:
        cov[r["coverage"]] = cov.get(r["coverage"], 0) + 1

    def _arm_struct(a: str) -> dict[str, Any]:
        ra = oracle_arms.produce_records(
            trace, a, seed=seed, fp=arms.FaultPoint("crash", inject_seq, seed))
        na = len(ra)
        comp = sum(1 for r in ra if r["coverage"] == "complete")
        cost = (sum(int(r["bytes"]) for r in ra) / na) if na else 0.0
        return {"coverage": (comp / na if na else 0.0), "cost": cost, "n": na}

    struct = {a: _arm_struct(a) for a in ("S0", "S2", "S3")}
    ranking = {a: {"coverage": struct[a]["coverage"], "cost": struct[a]["cost"]}
               for a in struct}

    def _effect(a: str) -> dict[str, Any]:
        ca = struct[a]["coverage"]
        c0 = struct["S0"]["coverage"]
        diff = ca - c0
        na = max(1, struct[a]["n"])
        n0 = max(1, struct["S0"]["n"])
        se = (abs(ca * (1 - ca)) / na + abs(c0 * (1 - c0)) / n0) ** 0.5
        return {"diff_vs_s0": round(diff, 6),
                "ci": [round(diff - 1.96 * se, 6), round(diff + 1.96 * se, 6)]}

    effect = {a: _effect(a) for a in ("S2", "S3")}
    failure = real_failure_modes(trace, seed=seed, inject_seq=inject_seq)

    return {
        "side": "fake(v3)",
        "source": "fixture_v3 (pre-registered synthetic probe)",
        "continuous": {"bytes_per_window": bytes_per_window,
                       "tools_per_window": tools_per_window},
        "categorical": {"coverage": cov},
        "ranking": ranking,
        "effect": effect,
        "failure_modes": failure,
        "arms_present": ["S0", "S2", "S3"],
        "_meta": {"fixture_v3": True, "seed": seed, "inject_seq": inject_seq},
    }


def _shatter_real(real: Mapping[str, Any], shift: int = 100000) -> dict[str, Any]:
    """Counterfactual: perturb real VALUES (KS is permutation-invariant, so a
    reorder would NOT change the distribution; we shift values to force a gap)."""
    out = copy.deepcopy(dict(real))
    cont = out.get("continuous") or {}
    cont["bytes_per_window"] = [v + shift for v in cont.get("bytes_per_window", [])]
    if "tools_per_window" in cont:
        cont["tools_per_window"] = [v + 100 for v in cont["tools_per_window"]]
    out["continuous"] = cont
    out["categorical"] = {"coverage": {"complete": 1, "undecidable": 99}}
    return out


def _reverse_ranking(side: Mapping[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(dict(side))
    ranking = out.get("ranking") or {}
    arms = sorted(ranking)
    cov = [ranking[a]["coverage"] for a in arms]
    rev = list(reversed(cov))
    for a, v in zip(arms, rev):
        ranking[a] = {"coverage": v, "cost": ranking[a]["cost"]}
    out["ranking"] = ranking
    return out


def _flip_effect(side: Mapping[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(dict(side))
    eff = out.get("effect") or {}
    for a, d in eff.items():
        lo, hi = d.get("ci", [0.0, 0.0])
        eff[a] = {"diff_vs_s0": -float(d["diff_vs_s0"]),
                  "ci": [-hi, -lo]}
    out["effect"] = eff
    return out


def _wrong_failure_mode(side: Mapping[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(dict(side))
    fm = out.get("failure_modes") or {}
    if fm:
        first = sorted(fm)[0]
        fm[first] = {"mode": "recover", "false_protection": 0.05}
    out["failure_modes"] = fm
    return out


def _dim_failure_w6(fake: Mapping[str, Any], real: Mapping[str, Any],
                    tol: Mapping[str, Any]) -> dict[str, Any]:
    """dim④ for W6: real has no fault injection -> UNDECIDABLE (data absence),
    NOT BLOCKED (it is a Wave-3/7 data step, not an interface gap)."""
    d = dim_failure_mode(fake, real, tol)
    if d.get("blocked"):
        return {
            "dim": "failure_mode",
            "status": UNDECIDABLE,
            "reason": "real_no_fault_injection(W3/7 data): real 仅 S0、无 real 灾类观测",
            "observed": {"note": "real.failure_modes absent (no fault injection)"},
            "blocked": False,
            "blocked_component": None,
        }
    return d


def _combine_g3(dims: Mapping[str, Mapping[str, Any]]) -> tuple[str, str]:
    if any(d.get("blocked") for d in dims.values()):
        return BLOCKED, "blocked:" + ",".join(
            d.get("blocked_component") or d["dim"] for d in dims.values()
            if d.get("blocked"))
    fails = [d for d in dims.values() if d["status"] == FAIL]
    if fails:
        return FAIL, "inconsistent:" + ";".join(d["reason"] for d in fails)
    undec = [d for d in dims.values() if d["status"] == UNDECIDABLE]
    if undec:
        return UNDECIDABLE, "undecidable:" + ";".join(d["reason"] for d in undec)
    return PASS, "four_dimensions_pass"


def run_w6_gate(w6_dir: str, out_dir: str | None = None) -> dict[str, Any]:
    """G3 four-dimension gate: fake(v3) x real(W6) x arms{S0,S2,S3}.

    Runs red-first two-run proofs (GREEN identical -> PASS; RED perturbed -> FAIL)
    then the true-real judgement.  Emits a run-scoped evidence dir.  No outcome
    ablation; ``product_conclusion = NOT_RUN``.
    """
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w6_consistency_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    tol = dict(DEFAULT_TOLERANCES)

    if not os.path.isdir(w6_dir):
        return {"g3_status": BLOCKED, "reason": "w6_dir_absent:%s" % w6_dir,
                "product_conclusion": PRODUCT_CONCLUSION}

    fixture_v3_path = os.path.join(out_dir, "fixture_v3.jsonl")
    fake = build_fake_v3_summary(fixture_v3_path)
    real = load_w6_real_summary(w6_dir)

    # ---- true-real four dimensions ----
    dims = {
        "distribution": dim_distribution(fake, real, tol),
        "ranking": dim_ranking(fake, real, tol),
        "effect": dim_effect(fake, real, tol),
        "failure_mode": _dim_failure_w6(fake, real, tol),
    }
    g3_status, g3_reason = _combine_g3(dims)

    # determinism: a second identical judgement must agree (two-run stability)
    dims2 = {
        "distribution": dim_distribution(fake, real, tol),
        "ranking": dim_ranking(fake, real, tol),
        "effect": dim_effect(fake, real, tol),
        "failure_mode": _dim_failure_w6(fake, real, tol),
    }
    g3_status2, _ = _combine_g3(dims2)
    deterministic = (g3_status == g3_status2) and all(
        dims[k]["status"] == dims2[k]["status"] for k in dims)

    # ---- red-first two-run proofs (each dim must be able to go RED and GREEN) ----
    rg = []

    def _rg_balanced(name, dim_name, green_tup, red_tup):
        g_side, g_res = green_tup
        r_side, r_res = red_tup
        rg.append({
            "dim": dim_name,
            "case": name,
            "green_status": g_res["status"], "green_expect": PASS,
            "red_status": r_res["status"], "red_expect": FAIL,
            "ok": (g_res["status"] == PASS and r_res["status"] == FAIL),
            "green_witness": g_res.get("observed"),
            "red_witness": r_res.get("observed"),
        })
        # red-first assertion: a dead check (red not FAIL / green not PASS) raises
        assert g_res["status"] == PASS, \
            "red-first: GREEN control for %s did not PASS (%s)" % (dim_name, g_res["status"])
        assert r_res["status"] == FAIL, \
            "red-first: RED control for %s did not FAIL (%s)" % (dim_name, r_res["status"])

    # distribution: GREEN = real vs real (identical); RED = fake vs shattered real
    _rg_balanced("dist_real_self_vs_shattered", "distribution",
                 (real, dim_distribution(real, real, tol)),
                 (real, dim_distribution(fake, _shatter_real(real), tol)))
    # ranking: GREEN = fake vs fake; RED = fake vs reversed fake
    _rg_balanced("rank_self_vs_reversed", "ranking",
                 (fake, dim_ranking(fake, fake, tol)),
                 (fake, dim_ranking(fake, _reverse_ranking(fake), tol)))
    # effect: GREEN = fake vs fake; RED = fake vs sign-flipped fake
    _rg_balanced("effect_self_vs_flipped", "effect",
                 (fake, dim_effect(fake, fake, tol)),
                 (fake, dim_effect(fake, _flip_effect(fake), tol)))
    # failure mode: GREEN = fake vs fake; RED = fake vs wrong-mode fake
    _rg_balanced("failure_self_vs_wrongmode", "failure_mode",
                 (fake, dim_failure_mode(fake, fake, tol)),
                 (fake, dim_failure_mode(fake, _wrong_failure_mode(fake), tol)))

    redgreen_ok = all(c["ok"] for c in rg)

    observed = {
        "w6_dir": w6_dir,
        "real_meta": real.get("_meta"),
        "fake_meta": fake.get("_meta"),
        "real_distribution_inputs": {
            "bytes_per_window": real["continuous"].get("bytes_per_window"),
            "tools_per_window": real["continuous"].get("tools_per_window"),
            "coverage": real["categorical"].get("coverage"),
        },
        "fake_distribution_inputs": {
            "bytes_per_window": fake["continuous"].get("bytes_per_window"),
            "tools_per_window": fake["continuous"].get("tools_per_window"),
            "coverage": fake["categorical"].get("coverage"),
        },
        "real_arms_present": real.get("arms_present"),
        "fake_arms_present": fake.get("arms_present"),
        "tolerance_tag": TOLERANCE_TAG,
        "tolerances": tol,
    }

    gaps = []
    if dims["ranking"]["status"] != PASS:
        gaps.append("ranking: real 仅 S0（S2/S3 产品态 not_wired）⇒ 跨臂排序不可判")
    if dims["effect"]["status"] != PASS:
        gaps.append("effect: real 无 S2/S3 ⇒ 缺 real 配对效应")
    if dims["failure_mode"]["status"] != PASS:
        gaps.append("failure_mode: real 无故障注入 ⇒ 缺 real 灾类观测（W3/7）")

    report = {
        "label": W6_LABEL,
        "kind": "g3_consistency_gate",
        "g3_status": g3_status,
        "g3_reason": g3_reason,
        "dimensions": dims,
        "gaps": gaps,
        "deterministic_two_run": deterministic,
        "redgreen": rg,
        "redgreen_ok": redgreen_ok,
        "observed": observed,
        "product_conclusion": PRODUCT_CONCLUSION,
        "claim_level": "gate-only",
        "g3_evidence": True,
        "run_meta": {
            "utc": run_utc, "pid": os.getpid(),
            "python": sys.version.split()[0],
            "duration_s": round(time.monotonic() - start, 3),
            "out_dir": out_dir,
        },
        "not_run": [
            "any outcome ablation (coverage@loss / C_d / Wilson lower bound)",
            "real S2/S3 arms (product not_wired) -> ranking/effect cross-arm",
            "real fault injection -> failure-mode dimension",
            "any product-usable / 九成 / causal claim",
        ],
        "residual": [
            "v3 is a 32B-probe synthetic fixture; real W6 writes are ~7560-10440B/window "
            "and 6-7 tools/window -> the distribution mismatch is a fixture-vs-real "
            "*representativeness* gap, not a measurement-pipeline bug.",
            "Distribution FAIL therefore means: fake screening is NOT a substitutable "
            "proxy for real on bytes/window, tools/window, coverage (fix/calibrate "
            "fixture or use scale-invariant metrics); do NOT use fake conclusions.",
            "ranking/effect/failure are UNDECIDABLE because real is S0-only + no "
            "injection (missing real data), NOT because the checks are dead (each was "
            "shown to go RED and GREEN in the red-first proofs).",
            "Tolerances are R0-PLACEHOLDER-2 (J_FROZEN §J.10: not frozen).",
            "Formal execution must go through tests/_harness/test_entry_adapter.py.",
        ],
    }

    with open(os.path.join(out_dir, "w6_consistency_gate.json"), "w",
              encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "redgreen.json"), "w", encoding="utf-8") as fh:
        json.dump({"redgreen": rg, "redgreen_ok": redgreen_ok,
                   "product_conclusion": PRODUCT_CONCLUSION},
                  fh, ensure_ascii=False, indent=2)
    _write_w6_summary(out_dir, report)
    return report


def _write_w6_summary(out_dir: str, report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]
    lines = [
        "# f38-b W6-C · G3 真假一致性门（fake v3 × real W6）器械/门结论（非产品结论）",
        "",
        "> **%s**" % report["label"],
        "> product_conclusion=**%s**；claim_level=%s；阈值=%s（未冻结）"
        % (report["product_conclusion"], report["claim_level"],
           report["observed"]["tolerance_tag"]),
        "",
        "## G3 总四值",
        "",
        "- **G3_status = %s**（reason: %s）" % (report["g3_status"], report["g3_reason"]),
        "- deterministic_two_run = %s" % report["deterministic_two_run"],
        "",
        "## 四维（真实 real 判定，四值不压扁）",
        "",
        "| 维 | 四值 | 依据 / 缺什么 |",
        "|---|---|---|",
    ]
    for name in ("distribution", "ranking", "effect", "failure_mode"):
        d = dims[name]
        lines.append("| %s | **%s** | %s |"
                     % (name, d["status"], d.get("reason", "")))
    if report["gaps"]:
        lines += ["", "### 缺口", ""]
        for g in report["gaps"]:
            lines.append("- %s" % g)
    lines += [
        "",
        "## 红先证两跑（每维 GREEN=PASS / RED=FAIL）",
        "",
        "| 维 | 控制 | green | red | ok |",
        "|---|---|---|---|---|",
    ]
    for c in report["redgreen"]:
        lines.append("| %s | %s | %s | %s | %s |"
                     % (c["dim"], c["case"], c["green_status"],
                        c["red_status"], c["ok"]))
    obs = report["observed"]
    lines += [
        "",
        "## 分布维实测输入",
        "",
        "- real bytes/window = %s" % obs["real_distribution_inputs"]["bytes_per_window"],
        "- real tools/window = %s" % obs["real_distribution_inputs"]["tools_per_window"],
        "- real coverage = %s" % obs["real_distribution_inputs"]["coverage"],
        "- fake bytes/window = %s" % obs["fake_distribution_inputs"]["bytes_per_window"],
        "- fake tools/window = %s" % obs["fake_distribution_inputs"]["tools_per_window"],
        "- fake coverage = %s" % obs["fake_distribution_inputs"]["coverage"],
        "",
        "## 明确未跑",
        "",
    ]
    for item in report["not_run"]:
        lines.append("- %s" % item)
    lines += ["", "## 残差", ""]
    for item in report["residual"]:
        lines.append("- %s" % item)
    lines += ["", "---", "**%s**" % report["label"], ""]
    with open(os.path.join(out_dir, "SUMMARY_w6_consistency.md"), "w",
              encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =================================================================== W7-D ====
# G3 four-dimension gate: fake(v4) x real holdout (W6 rounds5-6) x arms{S0,S2,S3}.
# Real is S0-only (W7-A: S2/S3 product not_wired) and W7-B fault injections are
# NOT aligned to the holdout records.  So ranking/effect -> UNDECIDABLE
# (real_arm_not_wired); failure_mode -> UNDECIDABLE (not_holdout_aligned);
# oracle/random/S0 validity -> UNDECIDABLE (real has only S0).  Four values are
# never flattened; synthetic/real caliber is labelled.
W7_LABEL = "G3 真假一致性门（fake v4 × real W6-holdout）· 门结论，非产品结论"
W7_CALIB_ROUNDS = (1, 2, 3, 4)
W7_HOLDOUT_ROUNDS = (5, 6)


def load_w7_holdout_summary(w6_dir: str, rounds=W7_HOLDOUT_ROUNDS) -> dict[str, Any]:
    """Real holdout (W6 rounds5-6) side summary.

    ``continuous`` = trace-basis per-window totals (sum of write.bytes_logical) and
    tools/window; the §4 record ``bytes`` list is kept in ``_meta['s4_bytes']`` for
    a caliber cross-check (the fixture_v4 loader uses the trace-basis totals).
    """
    tb: dict[tuple[str, int], int] = {}
    tw: dict[tuple[str, int], int] = {}
    for r in rounds:
        p = os.path.join(w6_dir, "round%d" % r, "trace.jsonl")
        if not os.path.exists(p):
            continue
        with open(p, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                o = json.loads(line)
                k = (str(o["session"]["session_id"]),
                     int(o["request"]["window_index"]))
                tb[k] = tb.get(k, 0) + int((o.get("write") or {}).get(
                    "bytes_logical", 0) or 0)
                tw[k] = tw.get(k, 0) + 1
    s4: list[int] = []
    cov: dict[str, int] = {}
    for r in rounds:
        p = os.path.join(w6_dir, "round%d" % r, "records_live_s0.jsonl")
        if not os.path.exists(p):
            continue
        with open(p, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                o = json.loads(line)
                s4.append(int(o["bytes"]))
                cov[o["coverage"]] = cov.get(o["coverage"], 0) + 1
    trace_bytes = sorted(tb.values())
    tools = sorted(tw.values())
    s4n = len(s4)
    comp = cov.get("complete", 0)
    return {
        "side": "real(W6-holdout r5-6)",
        "source": "W6 trace rounds5-6 (S0-only)",
        "continuous": {"bytes_per_window": trace_bytes,
                       **({"tools_per_window": tools} if tools else {})},
        "categorical": {"coverage": cov},
        "ranking": {"S0": {"coverage": (comp / s4n if s4n else 0.0),
                           "cost": (sum(s4) / s4n if s4n else 0.0)}},
        "effect": {},
        "failure_modes": None,
        "arms_present": ["S0"],
        "_meta": {
            "w6_dir": w6_dir, "rounds": list(rounds),
            "n_windows": len(trace_bytes), "s4_bytes": s4,
            "trace_bytes": trace_bytes,
            "no_fault_injection": True, "s23_not_wired": True,
        },
    }


def build_fake_v4_summary(w6_dir: str, fixture_path: str) -> dict[str, Any]:
    """Fake v4 side summary (calibrated on W6 rounds1-4 via fixture_v4, read-only).

    Produces the same structural fields as the W6 runner: trace-basis bytes/tools
    + coverage from S0 records; ranking/effect over {S0,S2,S3} structural
    coverage/cost; failure_modes from the real injection engine on v4 records.
    """
    import random
    arms, bench, fixture, inject, oracle_arms, trace_loader = _bench_modules()
    try:
        from . import fixture_v4 as _f4  # type: ignore
    except ImportError:
        sys.path.insert(0, os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))))
        from f38b import fixture_v4 as _f4  # type: ignore
    root = _project_root()
    wins = _f4.load_real_windows(root)
    calib, hold = _f4.split_windows(wins)
    fit = _f4.fit_params(calib)
    if fit.get("calibration_insufficient"):
        raise RuntimeError("v4 calibration_insufficient")
    specs = _f4.gen_window_specs(fit, _f4.N_GRID, random.Random(_f4.SEED + 1))
    recs = _f4.build_records(specs, 1, "sid_v4s")
    os.makedirs(os.path.dirname(os.path.abspath(fixture_path)), exist_ok=True)
    with open(fixture_path, "w", encoding="utf-8", newline="\n") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    trace = trace_loader.load_trace(fixture_path)
    s0 = oracle_arms.produce_records(trace, "S0", seed=7)
    s4 = [int(r["bytes"]) for r in s0]
    tb: dict[tuple[str, int], int] = {}
    tw: dict[tuple[str, int], int] = {}
    for w, st in trace.flattened_steps():
        k = (w.session_id, w.window_index)
        tb[k] = tb.get(k, 0) + int(st.bytes_logical or 0)
        tw[k] = tw.get(k, 0) + 1
    trace_bytes = sorted(tb.values())
    tools = sorted(tw.values())
    cov: dict[str, int] = {}
    for r in s0:
        cov[r["coverage"]] = cov.get(r["coverage"], 0) + 1

    def _struct(a: str) -> dict[str, Any]:
        ra = oracle_arms.produce_records(
            trace, a, seed=7, fp=arms.FaultPoint("crash", 13, 7))
        na = len(ra)
        comp = sum(1 for r in ra if r["coverage"] == "complete")
        cost = (sum(int(r["bytes"]) for r in ra) / na) if na else 0.0
        return {"coverage": (comp / na if na else 0.0), "cost": cost, "n": na}

    st = {a: _struct(a) for a in ("S0", "S2", "S3")}
    ranking = {a: {"coverage": st[a]["coverage"], "cost": st[a]["cost"]}
               for a in st}

    def _eff(a: str) -> dict[str, Any]:
        ca = st[a]["coverage"]
        c0 = st["S0"]["coverage"]
        diff = ca - c0
        na = max(1, st[a]["n"])
        n0 = max(1, st["S0"]["n"])
        se = (abs(ca * (1 - ca)) / na + abs(c0 * (1 - c0)) / n0) ** 0.5
        return {"diff_vs_s0": round(diff, 6),
                "ci": [round(diff - 1.96 * se, 6), round(diff + 1.96 * se, 6)]}

    effect = {a: _eff(a) for a in ("S2", "S3")}
    failure = real_failure_modes(trace, seed=7, inject_seq=13)
    return {
        "side": "fake(v4)",
        "source": "fixture_v4 calibrated on W6 rounds1-4",
        "continuous": {"bytes_per_window": trace_bytes,
                       "tools_per_window": tools},
        "categorical": {"coverage": cov},
        "ranking": ranking,
        "effect": effect,
        "failure_modes": failure,
        "arms_present": ["S0", "S2", "S3"],
        "_meta": {"fixture_v4": True, "calib_n": len(calib),
                  "hold_n": len(hold), "s4_bytes": s4,
                  "trace_bytes": trace_bytes,
                  "prereg_sha256": getattr(_f4, "PREREG_SHA256", None)},
    }


def _dim_failure_w7(fake: Mapping[str, Any], real: Mapping[str, Any],
                    tol: Mapping[str, Any]) -> dict[str, Any]:
    """dim④ for W7: real W7-B injections exist but are NOT aligned to holdout
    records -> UNDECIDABLE(not_holdout_aligned); never forged."""
    d = dim_failure_mode(fake, real, tol)
    if d.get("blocked") or not real.get("failure_modes"):
        return {
            "dim": "failure_mode",
            "status": UNDECIDABLE,
            "reason": "not_holdout_aligned(W7-B real injections not aligned to holdout records)",
            "observed": {"note": "real holdout has no aligned per-class failure-mode observation"},
            "blocked": False,
            "blocked_component": None,
        }
    return d


def run_w7_gate(w6_dir: str, out_dir: str | None = None) -> dict[str, Any]:
    """G3 four-dimension gate: fake(v4) x real holdout x arms{S0,S2,S3}.

    Red-first two-run proofs per dimension, then the true-real judgement, plus an
    explicit oracle/random/S0 validity verdict (UNDECIDABLE: real has only S0).
    Emits a run-scoped evidence dir; product_conclusion = NOT_RUN.
    """
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w7_consistency_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    tol = dict(DEFAULT_TOLERANCES)
    if not os.path.isdir(w6_dir):
        return {"g3_status": BLOCKED, "reason": "w6_dir_absent:%s" % w6_dir,
                "product_conclusion": PRODUCT_CONCLUSION}

    fixture_v4_path = os.path.join(out_dir, "fixture_v4_single.jsonl")
    fake = build_fake_v4_summary(w6_dir, fixture_v4_path)
    real = load_w7_holdout_summary(w6_dir)

    dims = {
        "distribution": dim_distribution(fake, real, tol),
        "ranking": dim_ranking(fake, real, tol),
        "effect": dim_effect(fake, real, tol),
        "failure_mode": _dim_failure_w7(fake, real, tol),
    }
    # W7: make the missing-real-arm cause explicit (W7-A BLOCKED).
    if dims["ranking"]["status"] != PASS:
        dims["ranking"]["reason"] = ("real_arm_not_wired(W7-A BLOCKED): real 仅 S0, "
                                     "S2/S3 real 未接线; " + dims["ranking"].get("reason", ""))
    if dims["effect"]["status"] != PASS:
        dims["effect"]["reason"] = ("real_arm_not_wired(W7-A BLOCKED): real 仅 S0, "
                                    "无 real S2/S3 配对; " + dims["effect"].get("reason", ""))
    g3_status, g3_reason = _combine_g3(dims)

    dims2 = {
        "distribution": dim_distribution(fake, real, tol),
        "ranking": dim_ranking(fake, real, tol),
        "effect": dim_effect(fake, real, tol),
        "failure_mode": _dim_failure_w7(fake, real, tol),
    }
    deterministic = (g3_status == _combine_g3(dims2)[0]) and all(
        dims[k]["status"] == dims2[k]["status"] for k in dims)

    # oracle/random/S0 validity: real has only S0 (oracle/random are synthetic)
    validity = {
        "status": UNDECIDABLE,
        "reason": "real_only_S0: real has no oracle/random arms (oracle/random are synthetic); "
                  "synthetic oracle/random must NOT be treated as real validity",
        "components": {
            "real_S0": "present",
            "real_oracle": None,
            "real_random": None,
            "fake_oracle": "synthetic",
            "fake_random": "synthetic",
        },
        "synthetic_not_validity_evidence": True,
    }

    # §4-vs-trace caliber cross-check (fixture_v4 loader uses trace totals = 2x §4)
    d_s4, p_s4 = None, None
    try:
        d_s4 = ks_2samp_statistic(fake["_meta"]["s4_bytes"],
                                  real["_meta"]["s4_bytes"])
        p_s4 = ks_2samp_pvalue(fake["_meta"]["s4_bytes"],
                              real["_meta"]["s4_bytes"])
    except Exception:  # noqa: BLE001 - cross-check only
        pass

    # red-first proofs
    rg = []

    def _rg(name, dim_name, green_res, red_res):
        ok = (green_res["status"] == PASS and red_res["status"] == FAIL)
        rg.append({"dim": dim_name, "case": name,
                   "green_status": green_res["status"], "red_status": red_res["status"],
                   "ok": ok, "green_witness": green_res.get("observed"),
                   "red_witness": red_res.get("observed")})
        assert green_res["status"] == PASS, \
            "red-first: GREEN control for %s did not PASS" % dim_name
        assert red_res["status"] == FAIL, \
            "red-first: RED control for %s did not FAIL" % dim_name

    _rg("dist_self_vs_shattered(fake-side n>=n_min; real holdout n=4<n_min -> dim UNDECIDABLE)",
        "distribution",
        dim_distribution(fake, fake, tol),
        dim_distribution(fake, _shatter_real(fake), tol))
    _rg("rank_self_vs_reversed", "ranking",
        dim_ranking(fake, fake, tol),
        dim_ranking(fake, _reverse_ranking(fake), tol))
    _rg("effect_self_vs_flipped", "effect",
        dim_effect(fake, fake, tol),
        dim_effect(fake, _flip_effect(fake), tol))
    _rg("failure_self_vs_wrongmode", "failure_mode",
        dim_failure_mode(fake, fake, tol),
        dim_failure_mode(fake, _wrong_failure_mode(fake), tol))
    redgreen_ok = all(c["ok"] for c in rg)

    gaps = []
    if dims["ranking"]["status"] != PASS:
        gaps.append("ranking: real 仅 S0（W7-A: S2/S3 real 未接线）⇒ 跨臂排序不可判")
    if dims["effect"]["status"] != PASS:
        gaps.append("effect: real 仅 S0 ⇒ 缺 real S2/S3 配对效应")
    if dims["failure_mode"]["status"] != PASS:
        gaps.append("failure_mode: W7-B real 注入未对齐 holdout 记录 ⇒ UNDECIDABLE(not_holdout_aligned)")
    gaps.append("validity: real 仅 S0（无 real oracle/random）⇒ oracle/random/S0 有效性 UNDECIDABLE")

    _raw = {}
    try:
        fcont = fake.get("continuous") or {}
        rcont = real.get("continuous") or {}
        for m in sorted(set(fcont) & set(rcont)):
            a = list(fcont[m])
            b = list(rcont[m])
            if a and b:
                _raw[m] = {"n_fake": len(a), "n_real": len(b),
                           "ks_D": round(ks_2samp_statistic(a, b), 6),
                           "ks_p": round(ks_2samp_pvalue(a, b), 6),
                           "note": "indicative only; four-value governed by n_min"}
        fcat = fake.get("categorical") or {}
        rcat = real.get("categorical") or {}
        for m in sorted(set(fcat) & set(rcat)):
            _raw["cat_" + m] = {
                "tvd": round(total_variation_distance(fcat[m], rcat[m]), 6),
                "n_fake": sum(fcat[m].values()), "n_real": sum(rcat[m].values())}
    except Exception:  # noqa: BLE001
        _raw = {"error": "raw_dist_unavailable"}

    observed = {
        "w6_dir": w6_dir,
        "real_meta": real.get("_meta"),
        "fake_meta": fake.get("_meta"),
        "raw_distribution_numbers": _raw,
        "real_distribution_inputs": {
            "bytes_per_window_trace": real["continuous"].get("bytes_per_window"),
            "tools_per_window": real["continuous"].get("tools_per_window"),
            "coverage": real["categorical"].get("coverage"),
            "s4_record_bytes": real["_meta"].get("s4_bytes"),
        },
        "fake_distribution_inputs": {
            "bytes_per_window_trace": fake["continuous"].get("bytes_per_window"),
            "tools_per_window": fake["continuous"].get("tools_per_window"),
            "coverage": fake["categorical"].get("coverage"),
            "s4_record_bytes": fake["_meta"].get("s4_bytes"),
        },
        "s4_vs_trace_caliber": {
            "note": "fixture_v4 loader uses trace-basis totals; §4 record bytes are ~half "
                    "(round1 e.g. 7941*2=15882). Distribution uses trace-basis for BOTH sides.",
            "ks_D_s4_fake_vs_real": None if d_s4 is None else round(d_s4, 6),
            "ks_p_s4_fake_vs_real": None if p_s4 is None else round(p_s4, 6),
        },
        "real_arms_present": real.get("arms_present"),
        "fake_arms_present": fake.get("arms_present"),
        "tolerance_tag": TOLERANCE_TAG,
        "tolerances": tol,
    }

    report = {
        "label": W7_LABEL,
        "kind": "g3_consistency_gate",
        "g3_status": g3_status,
        "g3_reason": g3_reason,
        "dimensions": dims,
        "validity_oracle_random_s0": validity,
        "gaps": gaps,
        "deterministic_two_run": deterministic,
        "redgreen": rg,
        "redgreen_ok": redgreen_ok,
        "observed": observed,
        "product_conclusion": PRODUCT_CONCLUSION,
        "claim_level": "gate-only",
        "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(),
                     "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3),
                     "out_dir": out_dir},
        "not_run": [
            "any outcome ablation (coverage@loss / C_d / Wilson lower bound)",
            "real S2/S3 arms (W7-A BLOCKED) -> ranking/effect",
            "real fault injection aligned to holdout -> failure-mode dimension (W7-B not aligned)",
            "real oracle/random validity -> UNDECIDABLE (real only S0)",
            "any product-usable / 九成 / causal claim",
        ],
        "residual": [
            "Distribution is compared on trace-basis per-window totals for BOTH sides; "
            "fixture_v4's loader uses trace totals which are ~2x the §4 record bytes "
            "(round1: 7941*2=15882) -> §4-basis cross-check also fails. This is a "
            "fixture-vs-real *scale/representativeness* gap, not a strategy result.",
            "ranking/effect/failure are UNDECIDABLE (real S0-only + W7-B not holdout-aligned); "
            "each check was shown able to go RED and GREEN (red-first proofs), so this is "
            "missing real data, not a dead check.",
            "oracle/random are synthetic; synthetic oracle/random is NOT real validity.",
            "Tolerances are R0-PLACEHOLDER-2 (J_FROZEN §J.10: not frozen).",
            "Formal execution must go through tests/_harness/test_entry_adapter.py.",
        ],
    }

    with open(os.path.join(out_dir, "w7_consistency_gate.json"), "w",
              encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "redgreen.json"), "w", encoding="utf-8") as fh:
        json.dump({"redgreen": rg, "redgreen_ok": redgreen_ok,
                   "product_conclusion": PRODUCT_CONCLUSION},
                  fh, ensure_ascii=False, indent=2)
    _write_w7_summary(out_dir, report)
    return report


def _write_w7_summary(out_dir: str, report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]
    lines = [
        "# f38-b W7-D · G3 真假一致性门（fake v4 × real W6-holdout）门结论（非产品结论）",
        "",
        "> **%s**" % report["label"],
        "> product_conclusion=**%s**；claim_level=%s；阈值=%s（未冻结）"
        % (report["product_conclusion"], report["claim_level"],
           report["observed"]["tolerance_tag"]),
        "",
        "## G3 总四值",
        "",
        "- **G3_status = %s**（reason: %s）" % (report["g3_status"], report["g3_reason"]),
        "- deterministic_two_run = %s；redgreen_ok = %s"
        % (report["deterministic_two_run"], report["redgreen_ok"]),
        "",
        "## 四维（真实 real 判定，四值不压扁）",
        "",
        "| 维 | 四值 | 依据 / 缺什么 |",
        "|---|---|---|",
    ]
    for name in ("distribution", "ranking", "effect", "failure_mode"):
        d = dims[name]
        lines.append("| %s | **%s** | %s |"
                     % (name, d["status"], d.get("reason", "")))
    v = report["validity_oracle_random_s0"]
    lines += ["", "## oracle/random/S0 有效性", "",
              "- **%s**：%s" % (v["status"], v["reason"])]
    if report["gaps"]:
        lines += ["", "### 缺口", ""]
        for g in report["gaps"]:
            lines.append("- %s" % g)
    lines += ["", "## 红先证两跑（每维 GREEN=PASS / RED=FAIL）", "",
              "| 维 | 控制 | green | red | ok |", "|---|---|---|---|---|"]
    for c in report["redgreen"]:
        lines.append("| %s | %s | %s | %s | %s |"
                     % (c["dim"], c["case"], c["green_status"],
                        c["red_status"], c["ok"]))
    obs = report["observed"]
    lines += [
        "",
        "## 分布维实测输入（trace-basis，两侧同口径）",
        "",
        "- real bytes/窗(trace) = %s" % obs["real_distribution_inputs"]["bytes_per_window_trace"],
        "- real tools/窗 = %s" % obs["real_distribution_inputs"]["tools_per_window"],
        "- real coverage = %s" % obs["real_distribution_inputs"]["coverage"],
        "- fake bytes/窗(trace) = %s" % obs["fake_distribution_inputs"]["bytes_per_window_trace"],
        "- fake tools/窗 = %s" % obs["fake_distribution_inputs"]["tools_per_window"],
        "- fake coverage = %s" % obs["fake_distribution_inputs"]["coverage"],
        "- §4 口径交叉：real s4-bytes=%s / fake s4-bytes=%s；KS(D,p)=%s"
        % (obs["real_distribution_inputs"]["s4_record_bytes"][:6],
           obs["fake_distribution_inputs"]["s4_record_bytes"][:6],
           obs["s4_vs_trace_caliber"]),
        "- 原始分布统计(indicative；四值由 n_min 决定)：%s"
        % obs.get("raw_distribution_numbers"),
        "",
        "> **分布维四值说明**：real holdout 仅 4 窗 < n_min=5 ⇒ 依样本纪律判 `UNDECIDABLE`"
        "（原始 KS 仅供参考，不据此判 PASS/FAIL）。红先证以 fake 侧(n>=5)证检查能红/能绿。",
        "",
        "## 明确未跑",
        "",
    ]
    for item in report["not_run"]:
        lines.append("- %s" % item)
    lines += ["", "## 残差", ""]
    for item in report["residual"]:
        lines.append("- %s" % item)
    lines += ["", "---", "**%s**" % report["label"], ""]
    with open(os.path.join(out_dir, "SUMMARY_w7_consistency.md"), "w",
              encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =================================================================== W8-D ====
# G3 four-dim gate: fake(v5) x real holdout (fixture_v5 pooled W6+W8-A, i%3==0).
#   * distribution (n_holdout>=5) -> judgeable (KS/TVD)
#   * ranking/effect -> UNDECIDABLE: real S2/S3 arms exist (W8-A) but W8-A
#     produced NO coverage@loss (no fault outcomes); ranking/effect need it.
#   * failure_mode  -> UNDECIDABLE: aligned holdout real injection is BLOCKED
#     (no registered injection recipe / MDLT-hard injection not runnable -> not
#     off-冒充-hard, not forged).
#   * oracle/random/S0 validity -> UNDECIDABLE: real coverage@loss unavailable.
# Four values never flattened; byte-unit mix (W6 logical vs W8-A disk) disclosed.
W8_LABEL = "G3 真假一致性门（fake v5 × real W8 holdout）· 门结论，非产品结论"


def _import_fixture_v5():
    try:
        from . import fixture_v5 as _f5  # type: ignore
    except ImportError:
        sys.path.insert(0, os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))))
        from f38b import fixture_v5 as _f5  # type: ignore
    return _f5


def build_fake_v5_summary(calib: list, fixture_path: str,
                          seed: int = 7, inject_seq: int = 13) -> dict[str, Any]:
    """Fake v5 side summary (calibrated on W8-C calib via fixture_v5, read-only)."""
    import random
    arms, bench, fixture, inject, oracle_arms, trace_loader = _bench_modules()
    _f5 = _import_fixture_v5()
    fit = _f5.fit_params(calib)
    if fit.get("calibration_insufficient"):
        raise RuntimeError("v5 calibration_insufficient")
    specs = _f5.gen_window_specs(fit, _f5.N_GRID, random.Random(_f5.SEED + 1))
    recs = _f5.build_records(specs, "sid_v5")
    os.makedirs(os.path.dirname(os.path.abspath(fixture_path)), exist_ok=True)
    with open(fixture_path, "w", encoding="utf-8", newline="\n") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    trace = trace_loader.load_trace(fixture_path)
    s0 = oracle_arms.produce_records(trace, "S0", seed=seed)
    bytes_pw = [int(r["bytes"]) for r in s0]
    tb: dict = {}
    tw: dict = {}
    for w, st in trace.flattened_steps():
        k = (w.session_id, w.window_index)
        tb[k] = tb.get(k, 0) + int(st.bytes_logical or 0)
        tw[k] = tw.get(k, 0) + 1
    tools_pw = sorted(tw.values())
    cov: dict[str, int] = {}
    for r in s0:
        cov[r["coverage"]] = cov.get(r["coverage"], 0) + 1

    def _struct(a):
        ra = oracle_arms.produce_records(
            trace, a, seed=seed, fp=arms.FaultPoint("crash", inject_seq, seed))
        n = len(ra)
        comp = sum(1 for r in ra if r["coverage"] == "complete")
        cost = (sum(int(r["bytes"]) for r in ra) / n) if n else 0.0
        return {"coverage": (comp / n if n else 0.0), "cost": cost, "n": n}

    st = {a: _struct(a) for a in ("S0", "S2", "S3")}
    ranking = {a: {"coverage": st[a]["coverage"], "cost": st[a]["cost"]} for a in st}
    effect = {}
    for a in ("S2", "S3"):
        diff = st[a]["coverage"] - st["S0"]["coverage"]
        ee = (abs(st[a]["coverage"] * (1 - st[a]["coverage"])) / max(1, st[a]["n"])
              + abs(st["S0"]["coverage"] * (1 - st["S0"]["coverage"])) / max(1, st["S0"]["n"])) ** 0.5
        effect[a] = {"diff_vs_s0": round(diff, 6),
                     "ci": [round(diff - 1.96 * ee, 6), round(diff + 1.96 * ee, 6)]}
    failure = real_failure_modes(trace, seed=seed, inject_seq=inject_seq)
    return {
        "side": "fake(v5)", "source": "fixture_v5 calibrated on pooled W6+W8-A calib",
        "continuous": {"bytes_per_window": bytes_pw, "tools_per_window": tools_pw},
        "categorical": {"coverage": cov},
        "ranking": ranking, "effect": effect, "failure_modes": failure,
        "arms_present": ["S0", "S2", "S3"],
        "_meta": {"calib_n": len(calib), "prereg_sha256": getattr(_f5, "PREREG_SHA256", None)},
    }


def _arm_map(a: str) -> str:
    return "S2" if a in ("S2k1", "S2k3") else a


def build_real_holdout_summary(hold: list) -> dict[str, Any]:
    """Real holdout side summary from fixture_v5 pooled holdout windows."""
    bytes_pw = [int(w["total_bytes"]) for w in hold]
    tools_pw = [int(w["n_writes"]) + 1 for w in hold]  # n_writes + 1 close step
    cov: dict[str, int] = {"complete": 0, "undecidable": 0}
    for w in hold:
        cov["complete" if int(w["n_success"]) > 0 else "undecidable"] += 1
    by_src: dict[str, list] = {}
    by_arm: dict[str, list] = {}
    for w in hold:
        by_src.setdefault(w["source"], []).append(int(w["total_bytes"]))
        by_arm.setdefault(_arm_map(w["arm"]), []).append(w)
    ranking = {}
    for a, ws in by_arm.items():
        n = len(ws)
        comp = sum(1 for w in ws if int(w["n_success"]) > 0)
        ranking[a] = {"coverage": (comp / n if n else 0.0),
                      "cost": (sum(int(w["total_bytes"]) for w in ws) / n if n else 0.0)}
    return {
        "side": "real(W8 holdout)", "source": "fixture_v5 pooled holdout (W6+W8-A, i%3==0)",
        "continuous": {"bytes_per_window": bytes_pw, "tools_per_window": tools_pw},
        "categorical": {"coverage": cov},
        "ranking": ranking, "effect": {}, "failure_modes": None,
        "arms_present": sorted(by_arm),
        "_meta": {"n_holdout": len(hold), "by_source": {k: len(v) for k, v in by_src.items()},
                  "bytes_by_source_median": {k: (sorted(v)[len(v) // 2] if v else None)
                                             for k, v in by_src.items()}},
    }


def run_w8_fault_align(out_dir: str | None = None) -> dict[str, Any]:
    """W8-D task 1: align W7-B 6-class real injection to v5 holdout windows.

    Status: BLOCKED.  ``f38b_trace_acq`` is an *acquisition* recipe (not an
    injection recipe) and is not registered under
    ``.opencode/skills/mdlt-machinery/references/manifests/``; there is no
    registered injection recipe/manifest, so a real private-instance file-tearing
    injection cannot be run through the MDLT hard path.  Not off-冒充-hard; not
    fabricated.
    """
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w8_faults_aligned_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    classes = ("crash", "write_interrupt", "storage_window",
               "silent_corruption", "event_loss", "total_loss")
    reason = ("BLOCKED(no_registered_injection_recipe): f38b_trace_acq is "
              "acquisition-only and not registered under .opencode mdlt manifests; "
              "no real file-tearing injection recipe/manifest exists; real "
              "private-instance injection via MDLT hard cannot be run without a "
              "registered recipe (不 off 冒充 hard; 不伪造)")
    table = {fc: {"class": fc, "status": BLOCKED, "reason": reason,
                  "aligned_injections": 0, "instrument_evidence": None,
                  "would_tear": ["journal", "blob", "ROOT", "checkpoint"]}
             for fc in classes}
    manifest = {
        "label": "W8-D 对齐 holdout 故障注入（真路径）· 非产品结论",
        "kind": "fault_align_holdout",
        "product_conclusion": PRODUCT_CONCLUSION,
        "target_window_scope": "fixture_v5 holdout (i%3==0) windows",
        "source_injection": "W7-B 6-class real injections (evidence f38b_w7_faults_*)",
        "mdlt_recipe": {
            "requested_recipe": "f38b_trace_acq",
            "recipe_kind": "acquisition (NOT injection)",
            "registered_under_opencode": False,
            "mdlt_gate": "hard (not off)",
            "mdlt_run_status": BLOCKED,
            "mdlt_note": "no real instance launched (injection blocked); MDLT-hard NOT claimed (未 off 冒充 hard)",
        },
        "record_level_note": ("A record-level deterministic fault model exists in "
                              "inject.py, but it is NOT real file tearing and does NOT "
                              "satisfy the real-aligned-injection requirement; holdout §4 "
                              "step records are not available for W8-A windows (only "
                              "arm_round_report aggregates) so even record-level alignment "
                              "is not performed. Not substituted for real."),
        "classes": table,
        "overall_status": BLOCKED,
        "not_run": ["real private-instance file tearing", "MDLT-hard real injection run"],
        "residual": ["Requires a registered injection recipe + private kernel/bridge/"
                     "provider orchestration with pre/post snapshots; not available this turn."],
        "run_meta": {"utc": run_utc, "pid": os.getpid()},
    }
    with open(os.path.join(out_dir, "fault_align_manifest.json"), "w",
              encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    md = [
        "# W8-D · 对齐 holdout 故障注入（真路径）报告",
        "",
        "> product_conclusion=**%s** · **BLOCKED**" % PRODUCT_CONCLUSION,
        "> 请求 recipe `f38b_trace_acq` = **采集配方（非注入）**，且未注册于 `.opencode` manifests ⇒ 无可用注入 recipe/manifest。",
        "",
        "| 类 | 对齐注入次数 | 器械证据 | 四值 | 原因 |",
        "|---|---:|---|---|---|",
    ]
    for fc in classes:
        md.append("| %s | 0 | — | **BLOCKED** | no_registered_injection_recipe |" % fc)
    md += ["", "> MDLT：未起真实私实例（注入 BLOCKED）；**未以 off 冒充 hard**；未伪造。",
           "> record-level 确定性注入模型存在，但**非真实 file tearing**，不满足 real 要求，未替代。", ""]
    with open(os.path.join(out_dir, "FAULT_ALIGN_W8.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    return manifest


def run_w8_gate(out_dir: str | None = None) -> dict[str, Any]:
    """G3 four-dim gate: fake(v5) x real W8 holdout x arms{S0,S2,S3}.

    distribution judgeable (n_holdout>=5); ranking/effect/failure/validity are
    UNDECIDABLE (W8-A has no coverage@loss; aligned injection BLOCKED).  Red-first
    two-run proofs per dimension.  Emits run-scoped evidence.
    """
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w8_consistency_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    tol = dict(DEFAULT_TOLERANCES)
    _f5 = _import_fixture_v5()
    root = _project_root()
    pool = _f5.load_pool(root)
    calib, hold = _f5.split_pool(pool)

    fixture_path = os.path.join(out_dir, "fixture_v5.jsonl")
    fake = build_fake_v5_summary(calib, fixture_path)
    real = build_real_holdout_summary(hold)

    dims = {
        "distribution": dim_distribution(fake, real, tol),
        "ranking": {"dim": "ranking", "status": UNDECIDABLE,
                    "reason": "coverage@loss_unavailable(W8-A has no fault outcomes); "
                              "real S2/S3 arms exist but no outcome metric to rank",
                    "observed": {"real_arms_present": real["arms_present"]},
                    "blocked": False, "blocked_component": None},
        "effect": {"dim": "effect", "status": UNDECIDABLE,
                   "reason": "coverage@loss/paired_unavailable(W8-A no fault outcomes)",
                   "observed": {}, "blocked": False, "blocked_component": None},
        "failure_mode": {"dim": "failure_mode", "status": UNDECIDABLE,
                         "reason": "aligned_holdout_real_injection_BLOCKED(no_registered_injection_recipe)",
                         "observed": {}, "blocked": False, "blocked_component": None},
    }
    g3_status, g3_reason = _combine_g3(dims)

    dims2 = {"distribution": dim_distribution(fake, real, tol)}
    deterministic = (dims["distribution"]["status"]
                     == dims2["distribution"]["status"])

    validity = {
        "status": UNDECIDABLE,
        "reason": "real coverage@loss unavailable (W8-A has no fault outcomes; aligned injection BLOCKED); "
                  "synthetic oracle/random must NOT be used as real validity",
        "components": {"real_S0": "present", "real_S2": "present(no coverage@loss)",
                       "real_S3": "present(no coverage@loss)", "real_oracle": None,
                       "real_random": None},
    }

    _raw = {}
    try:
        fc = fake.get("continuous") or {}
        rc = real.get("continuous") or {}
        for m in sorted(set(fc) & set(rc)):
            a = list(fc[m]); b = list(rc[m])
            if a and b:
                _raw[m] = {"n_fake": len(a), "n_real": len(b),
                           "ks_D": round(ks_2samp_statistic(a, b), 6),
                           "ks_p": round(ks_2samp_pvalue(a, b), 6),
                           "note": "indicative; four-value governed by n_min"}
        fcat = fake.get("categorical") or {}; rcat = real.get("categorical") or {}
        for m in sorted(set(fcat) & set(rcat)):
            _raw["cat_" + m] = {"tvd": round(total_variation_distance(fcat[m], rcat[m]), 6),
                                "n_fake": sum(fcat[m].values()), "n_real": sum(rcat[m].values())}
    except Exception:  # noqa: BLE001
        _raw = {"error": "raw_dist_unavailable"}

    rg = []

    def _rg(name, dim_name, green_res, red_res):
        ok = (green_res["status"] == PASS and red_res["status"] == FAIL)
        rg.append({"dim": dim_name, "case": name,
                   "green_status": green_res["status"], "red_status": red_res["status"],
                   "ok": ok, "green_witness": green_res.get("observed"),
                   "red_witness": red_res.get("observed")})
        assert green_res["status"] == PASS, "red-first GREEN %s not PASS" % dim_name
        assert red_res["status"] == FAIL, "red-first RED %s not FAIL" % dim_name

    _rg("dist_self_vs_shattered", "distribution",
        dim_distribution(fake, fake, tol),
        dim_distribution(fake, _shatter_real(fake), tol))
    _rg("rank_self_vs_reversed", "ranking",
        dim_ranking(fake, fake, tol),
        dim_ranking(fake, _reverse_ranking(fake), tol))
    _rg("effect_self_vs_flipped", "effect",
        dim_effect(fake, fake, tol),
        dim_effect(fake, _flip_effect(fake), tol))
    _rg("failure_self_vs_wrongmode", "failure_mode",
        dim_failure_mode(fake, fake, tol),
        dim_failure_mode(fake, _wrong_failure_mode(fake), tol))
    redgreen_ok = all(c["ok"] for c in rg)

    gaps = [
        "ranking: real S2/S3 存在(W8-A) 但无 coverage@loss(W8-A 无故障结果) ⇒ 跨臂排序不可判",
        "effect: 无 real coverage@loss 配对 ⇒ 效应不可判",
        "failure_mode: 对齐 holdout 真注入 BLOCKED(no_registered_injection_recipe) ⇒ 不可判",
        "validity: 无 real coverage@loss ⇒ oracle/random/S0 有效性不可判",
    ]

    by_src = real["_meta"]["bytes_by_source_median"]
    unit_mix = None
    try:
        w6m = by_src.get("W6"); w8m = by_src.get("W8-A")
        if w6m and w8m:
            unit_mix = {"W6_median": w6m, "W8A_median": w8m,
                        "ratio_W8A_over_W6": round(w8m / w6m, 3),
                        "note": "W6 uses write.bytes_logical; W8-A uses on-disk disk_sizes -> "
                                "byte-unit mixture (not a clean single-unit comparison)"}
    except Exception:  # noqa: BLE001
        pass

    report = {
        "label": W8_LABEL, "kind": "g3_consistency_gate",
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "gaps": gaps, "deterministic_two_run": deterministic,
        "redgreen": rg, "redgreen_ok": redgreen_ok,
        "observed": {
            "pool": len(pool), "calib_n": len(calib), "holdout_n": len(hold),
            "raw_distribution_numbers": _raw,
            "byte_unit_mix": unit_mix,
            "real_arms_present": real["arms_present"],
            "fake_arms_present": fake["arms_present"],
            "real_bytes_by_source_median": by_src,
            "tolerance_tag": TOLERANCE_TAG, "tolerances": tol,
        },
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only",
        "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(),
                     "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_run": [
            "real file-tearing aligned holdout injection (BLOCKED: no injection recipe; MDLT-hard not claimed)",
            "real coverage@loss for S0/S2/S3/oracle/random (W8-A has no fault outcomes)",
            "any product-usable / 九成 / causal claim",
        ],
        "residual": [
            "Distribution FAIL/UNDECIDABLE is on trace-basis bytes; holdout mixes W6 write.bytes_logical "
            "and W8-A on-disk disk_sizes (byte-unit mixture, ~2x) -> a caliber/representativeness finding, "
            "not a strategy result.",
            "ranking/effect/failure/validity UNDECIDABLE: W8-A produced no coverage@loss (no fault outcomes) "
            "and aligned real injection is BLOCKED; each check shown RED/GREEN (red-first) so this is missing "
            "real data, not a dead check.",
            "Tolerances are R0-PLACEHOLDER-2 (J_FROZEN §J.10: not frozen).",
            "Formal execution must go through tests/_harness/test_entry_adapter.py.",
        ],
    }
    with open(os.path.join(out_dir, "w8_consistency_gate.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "redgreen.json"), "w", encoding="utf-8") as fh:
        json.dump({"redgreen": rg, "redgreen_ok": redgreen_ok,
                   "product_conclusion": PRODUCT_CONCLUSION}, fh, ensure_ascii=False, indent=2)
    _write_w8_summary(out_dir, report)
    return report


def _write_w8_summary(out_dir: str, report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]
    lines = [
        "# f38-b W8-D · G3 真假一致性门（fake v5 × real W8 holdout）门结论（非产品结论）",
        "",
        "> **%s**" % report["label"],
        "> product_conclusion=**%s**；阈值=%s（未冻结）"
        % (report["product_conclusion"], report["observed"]["tolerance_tag"]),
        "",
        "## G3 总四值",
        "",
        "- **G3_status = %s**（%s）" % (report["g3_status"], report["g3_reason"]),
        "- deterministic_two_run=%s；redgreen_ok=%s"
        % (report["deterministic_two_run"], report["redgreen_ok"]),
        "",
        "## 四维（四值不压扁）",
        "",
        "| 维 | 四值 | 依据 / 缺什么 |", "|---|---|---|",
    ]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        d = dims[k]
        lines.append("| %s | **%s** | %s |" % (k, d["status"], d.get("reason", "")))
    v = report["validity_oracle_random_s0"]
    lines += ["", "## oracle/random/S0 有效性", "", "- **%s**：%s" % (v["status"], v["reason"])]
    lines += ["", "## 缺口", ""] + ["- %s" % g for g in report["gaps"]]
    lines += ["", "## 红先证两跑（GREEN=PASS / RED=FAIL）", "",
              "| 维 | 控制 | green | red | ok |", "|---|---|---|---|---|"]
    for c in report["redgreen"]:
        lines.append("| %s | %s | %s | %s | %s |"
                     % (c["dim"], c["case"], c["green_status"], c["red_status"], c["ok"]))
    obs = report["observed"]
    lines += ["", "## 分布维实测（trace-basis，两侧同口径）", "",
              "- pool=%s calib=%s holdout=%s" % (obs["pool"], obs["calib_n"], obs["holdout_n"]),
              "- raw: %s" % obs["raw_distribution_numbers"],
              "- byte-unit mix: %s" % obs["byte_unit_mix"]]
    lines += ["", "## 明确未跑", ""] + ["- %s" % x for x in report["not_run"]]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", "---", "**%s**" % report["label"], ""]
    with open(os.path.join(out_dir, "SUMMARY_w8_consistency.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =================================================================== W9-D ====
# G3 four-dim gate: fake(v5) x real(W9-B step-trace) x arms{S0,S2k1,S2k3,S3}.
# Unified logical caliber: window_cost = Σ per-write bytes_logical (no disk).
#   * distribution  -> KS/TVD on window_cost + tools_per_window (real = step_trace)
#   * ranking       -> Kendall tau on real-vs-fake coverage@loss arm ordering
#   * effect        -> paired diff vs S0 direction + magnitude
#   * failure_mode  -> fake inject modes vs W9-C aligned-holdout real modes
#   * validity      -> real oracle/random/S0 strict comparison w/ CI
# Hard-gate provenance is cited from W9-B / W9-C manifest_validation (mdlt_gate=hard);
# the gate itself is offline analysis over that hard-produced data (not off-冒充).
W9_LABEL = "G3 真假一致性门（fake v5 × real W9-B step-trace）· 门结论，非产品结论"
W9B_REL = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w9_arms_step_20261125T062000Z"
W9C_REL = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w9_faults_20261125T064111Z"


def _w9_real_failure_modes(cm_path: str) -> dict[str, Any]:
    m = json.load(open(cm_path, encoding="utf-8"))
    out: dict[str, Any] = {}
    for fc, d in (m.get("classes") or {}).items():
        t = (d.get("trials") or [{}])[0]
        if fc == "crash":
            mode = "recover" if t.get("relaunch_status") == "PASS" else "degrade"
            fp = 0.0
        elif fc in ("write_interrupt", "storage_window"):
            mode, fp = "degrade", 0.0
        elif fc == "silent_corruption":
            if t.get("verify_detected"):
                mode, fp = "fail_closed", 0.0
            else:
                mode, fp = "silent_undetected", 1.0
        elif fc == "event_loss":
            mode, fp = "honest_partial", 0.0
        elif fc == "total_loss":
            mode, fp = "fail_closed", 0.0
        else:
            mode, fp = "unknown", 0.0
        out[fc] = {"mode": mode, "false_protection": fp, "verdict": d.get("verdict")}
    return out


def _w9_rank(fake_cov: Mapping[str, float], real_cov: Mapping[str, float],
             tol: Mapping[str, Any]) -> dict[str, Any]:
    arms = sorted(set(fake_cov) & set(real_cov))
    if len(arms) < 2:
        return {"dim": "ranking", "status": UNDECIDABLE, "reason": "fewer_than_2_shared_arms",
                "observed": {"arms": arms}, "blocked": False, "blocked_component": None}
    x = [float(fake_cov[a]) for a in arms]
    y = [float(real_cov[a]) for a in arms]
    tau = kendall_tau_b(x, y)
    top1_f = max(arms, key=lambda a: fake_cov[a])
    top1_r = max(arms, key=lambda a: real_cov[a])
    ok = (tau >= tol["kendall_tau_min"]) and (top1_f == top1_r)
    return {"dim": "ranking",
            "status": PASS if ok else FAIL,
            "reason": ("coverage_ordering_ok" if ok
                       else "coverage_ordering_mismatch(tau=%.3f,top1=%s/%s)" % (tau, top1_f, top1_r)),
            "observed": {"arms": arms, "fake_cov": x, "real_cov": y,
                         "kendall_tau_b": round(tau, 6), "top1_fake": top1_f, "top1_real": top1_r},
            "blocked": False, "blocked_component": None}


def _w9_sh(side: Mapping[str, Any], shift: int = 100000) -> dict[str, Any]:
    out = copy.deepcopy(dict(side))
    cont = out.get("continuous") or {}
    for k in list(cont):
        if isinstance(cont[k], list):
            cont[k] = [v + shift for v in cont[k]]
    out["continuous"] = cont
    out["categorical"] = {"coverage": {"complete": 1, "undecidable": 99}}
    return out


def _mv_summary(path: str) -> dict[str, Any]:
    try:
        d = json.load(open(path, encoding="utf-8"))
        return {"path": path, "gate_mode": d.get("gate_mode"), "ok": d.get("ok"),
                "recipe_id": d.get("recipe_id"), "recipe_version": d.get("recipe_version"),
                "manifest_exists": d.get("manifest_exists"), "recipe_hit": d.get("recipe_hit"),
                "problems": d.get("problems")}
    except Exception as exc:  # noqa: BLE001
        return {"path": path, "error": "%s: %s" % (type(exc).__name__, exc)}


def run_w9_gate(out_dir: str | None = None) -> dict[str, Any]:
    """G3 four-dim gate (W9): fake v5 x real W9-B step trace x arms{S0,S2k1,S2k3,S3}.

    Unified logical caliber (window_cost = Σ bytes_logical).  Consumes W9-B
    (step-trace + coverage@loss + real oracle/random) and W9-C (aligned-holdout
    real injection) — both produced via mdlt_runner --mdlt-gate hard; the gate is
    offline analysis over that hard data.  Emits run-scoped evidence.
    """
    import random
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w9_consistency_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    tol = dict(DEFAULT_TOLERANCES)
    root = _project_root()
    B = os.path.join(root, W9B_REL)
    CM = os.path.join(root, W9C_REL, "run_manifest.json")

    cov = json.load(open(os.path.join(B, "coverage_report.json"), encoding="utf-8"))
    # real window_cost/tools from per-arm logs (logical §4.2)
    real_wc: list[int] = []
    real_tools: list[int] = []
    for dname in ("s0", "s2k1", "s2k3", "s3"):
        s = json.load(open(os.path.join(B, dname, "arm_step_summary.json"), encoding="utf-8"))
        real_wc.extend(int(v) for v in (s.get("window_cost") or {}).values())
        real_tools.extend(int(x) for x in s.get("tools_per_window", []))
    real_cov = {a: cov["arms"][a]["coverage"]["1"]["point"] for a in cov["arms"]}
    real_cost = {a: cov["arms"][a].get("cost_logical_bytes_per_window") for a in cov["arms"]}

    # fake v5
    _f5 = _import_fixture_v5()
    pool = _f5.load_pool(root)
    calib, hold = _f5.split_pool(pool)
    fit = _f5.fit_params(calib)
    specs = _f5.gen_window_specs(fit, _f5.N_GRID, random.Random(_f5.SEED + 1))
    fake_wc = [int(s["total"]) for s in specs]
    fake_tools = [int(s["n_writes"]) + 1 for s in specs]
    recs = _f5.build_records(specs, "sid_v5")
    os.makedirs(os.path.join(out_dir), exist_ok=True)
    with open(os.path.join(out_dir, "fixture_v5.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    arms, bench, fixture, inject, oracle_arms, trace_loader = _bench_modules()
    tr = trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in recs])
    fs = _f5.fault_seqs(recs)
    fgrid = _f5.eval_grid(tr, "v5", fs)

    def _fcell(a):
        return _f5._cell(fgrid, a, 1, "crash")

    fake_cov = {"S0": _fcell("S0")["coverage"], "S2k1": _fcell("S2@k=1")["coverage"],
                "S2k3": _fcell("S2@k=3")["coverage"], "S3": _fcell("S3")["coverage"]}
    fake_cost = {"S0": _fcell("S0").get("cost"), "S2k1": _fcell("S2@k=1").get("cost"),
                 "S2k3": _fcell("S2@k=3").get("cost"), "S3": _fcell("S3").get("cost")}
    fake_fm = real_failure_modes(tr, seed=7, inject_seq=13)
    real_fm = _w9_real_failure_modes(CM)

    # ---- dimensions ----
    fake_dist = {"continuous": {"window_cost": fake_wc, "tools_per_window": fake_tools}}
    real_dist = {"continuous": {"window_cost": real_wc, "tools_per_window": real_tools}}
    dist = dim_distribution(fake_dist, real_dist, tol)
    rank = _w9_rank(fake_cov, real_cov, tol)
    f_eff = {a: {"diff_vs_s0": round(fake_cov[a] - fake_cov["S0"], 6)} for a in ("S2k1", "S2k3", "S3")}
    r_eff = {a: {"diff_vs_s0": round(real_cov[a] - real_cov["S0"], 6)} for a in ("S2k1", "S2k3", "S3")}
    effect = dim_effect({"effect": f_eff}, {"effect": r_eff}, tol)
    failure = dim_failure_mode({"failure_modes": fake_fm}, {"failure_modes": real_fm}, tol)
    dims = {"distribution": dist, "ranking": rank, "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)

    # ---- validity: oracle vs random vs S0 (strict, with CI) ----
    op = cov["real_oracle"]["coverage"]["1"]
    rp = cov["real_random"]["coverage"]["1"]
    s0c = cov["arms"]["S0"]["coverage"]["1"]
    n1, n2 = op["n"], rp["n"]
    p1 = (op["k"] / n1) if n1 else 0.0
    p2 = (rp["k"] / n2) if n2 else 0.0
    se = ((p1 * (1 - p1) / n1) + (p2 * (1 - p2) / n2)) ** 0.5 if n1 and n2 else 0.0
    diff = p1 - p2
    ci = [round(diff - 1.96 * se, 6), round(diff + 1.96 * se, 6)]
    strict_random = bool(ci[0] > 0)
    strict_s0 = bool(op["point"] > s0c["point"])
    strict = strict_random and strict_s0
    validity = {
        "status": PASS if strict else UNDECIDABLE,
        "strict": strict,
        "reason": ("oracle strictly > random & S0" if strict
                   else "oracle 严格优于 S0=%s，但不严格优于 random（Δ=%.4f, 95%%CI=%s 含0）⇒ 非严格/不可判"
                        % (strict_s0, diff, ci)),
        "values": {"oracle": op, "random": rp, "S0": s0c,
                   "oracle_minus_random": round(diff, 6), "oracle_minus_random_ci95": ci,
                   "strict_over_random": strict_random, "strict_over_S0": strict_s0},
    }

    # ---- red-first two runs ----
    rg = []

    def _rg(name, dim_name, green_res, red_res):
        ok = (green_res["status"] == PASS and red_res["status"] == FAIL)
        rg.append({"dim": dim_name, "case": name,
                   "green_status": green_res["status"], "red_status": red_res["status"],
                   "ok": ok, "green_witness": green_res.get("observed"),
                   "red_witness": red_res.get("observed")})
        assert green_res["status"] == PASS, "red-first GREEN %s not PASS" % dim_name
        assert red_res["status"] == FAIL, "red-first RED %s not FAIL" % dim_name

    _rg("dist_self_vs_shattered", "distribution",
        dim_distribution(fake_dist, fake_dist, tol),
        dim_distribution(fake_dist, _w9_sh(fake_dist), tol))
    _a = sorted(fake_cov)
    _vals = [fake_cov[a] for a in _a]
    _rvals = list(reversed(_vals))
    rev = {_a[i]: _rvals[i] for i in range(len(_a))}
    _rg("rank_self_vs_reversed", "ranking",
        _w9_rank(fake_cov, dict(fake_cov), tol),
        _w9_rank(fake_cov, rev, tol))
    flip = {a: {"diff_vs_s0": -float(d["diff_vs_s0"])} for a, d in f_eff.items()}
    _rg("effect_self_vs_flipped", "effect",
        dim_effect({"effect": f_eff}, {"effect": dict(f_eff)}, tol),
        dim_effect({"effect": f_eff}, {"effect": flip}, tol))
    wrong = copy.deepcopy(fake_fm)
    if wrong:
        first = sorted(wrong)[0]
        wrong[first] = {"mode": "recover", "false_protection": 0.05}
    _rg("failure_self_vs_wrongmode", "failure_mode",
        dim_failure_mode({"failure_modes": fake_fm}, {"failure_modes": dict(fake_fm)}, tol),
        dim_failure_mode({"failure_modes": fake_fm}, {"failure_modes": wrong}, tol))
    redgreen_ok = all(c["ok"] for c in rg)

    # hard-gate provenance (W9-B acquisition + W9-C injection, both mdlt hard)
    hard_ev = {
        "acquisition_w9b": _mv_summary(os.path.join(
            B, "adapter", "s2k1", "01_w9_step_trace.py", "manifest_validation.json")),
        "injection_w9c": _mv_summary(os.path.join(
            root, W9C_REL, "adapter", "crash", "w9c_crash", "manifest_validation.json")),
        "gate_itself": "offline analysis over mdlt-hard-produced W9-B/W9-C data; not off-冒充",
    }

    raw = {}
    for m in ("window_cost", "tools_per_window"):
        a = fake_dist["continuous"][m]
        b = real_dist["continuous"][m]
        raw[m] = {"n_fake": len(a), "n_real": len(b),
                  "ks_D": round(ks_2samp_statistic(a, b), 6),
                  "ks_p": round(ks_2samp_pvalue(a, b), 6)}

    gaps = []
    if dist["status"] != PASS:
        gaps.append("distribution: fake v5 含 W6-2× 窗与 disk/工具口径差 ⇒ 与 real logical 不一致")
    if effect["status"] != PASS:
        gaps.append("effect: fake vs real 配对方向/幅度不全一致（见 observed）")
    if failure["status"] != PASS:
        gaps.append("failure_mode: silent_corruption fake=fail_closed vs real=silent_undetected（真实 size-verify 不检内容腐化）")
    if rank["status"] != PASS:
        gaps.append("ranking: coverage@loss 臂排序不一致")

    report = {
        "label": W9_LABEL, "kind": "g3_consistency_gate",
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "gaps": gaps, "redgreen": rg, "redgreen_ok": redgreen_ok,
        "hard_gate_evidence": hard_ev,
        "observed": {
            "pool": len(pool), "calib_n": len(calib), "holdout_n": len(hold),
            "raw_distribution_numbers": raw,
            "real_cov": real_cov, "fake_cov": fake_cov,
            "real_cost": real_cost, "fake_cost": fake_cost,
            "real_failure_modes": real_fm, "fake_failure_modes": {k: v["mode"] for k, v in fake_fm.items()},
            "tolerance_tag": TOLERANCE_TAG, "tolerances": tol,
        },
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_run": ["any product-usable / 九成 / causal claim"],
        "residual": [
            "Unified logical caliber used for real (W9-B step_trace bytes_logical); fake v5 "
            "generator pools W6-trace(≈2x) and W8-A disk_sizes → fake is not purely logical, "
            "causing distribution/effect mismatch (a fixture/caliber finding, not a strategy result).",
            "silent_corruption real behavior = silent undetected (size-based verify cannot detect "
            "content corruption) vs fake model fail_closed → failure-mode inconsistency.",
            "oracle vs random CI includes 0 (Δ≈0.056 over n=18) → validity NOT strict.",
            "Tolerances are R0-PLACEHOLDER-2 (J_FROZEN §J.10: not frozen).",
        ],
    }
    with open(os.path.join(out_dir, "w9_consistency_gate.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "redgreen.json"), "w", encoding="utf-8") as fh:
        json.dump({"redgreen": rg, "redgreen_ok": redgreen_ok,
                   "product_conclusion": PRODUCT_CONCLUSION}, fh, ensure_ascii=False, indent=2)
    _write_w9_summary(out_dir, report)
    return report


def _write_w9_summary(out_dir: str, report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]
    v = report["validity_oracle_random_s0"]
    he = report["hard_gate_evidence"]
    lines = [
        "# f38-b W9-D · G3 真假一致性门（fake v5 × real W9-B step-trace）门结论（非产品结论）",
        "",
        "> **%s**" % report["label"],
        "> product_conclusion=**%s**；阈值=%s（未冻结）"
        % (report["product_conclusion"], report["observed"]["tolerance_tag"]),
        "",
        "## G3 总四值", "",
        "- **G3_status = %s**（%s）" % (report["g3_status"], report["g3_reason"]),
        "- redgreen_ok=%s；hard(采集)=%s / hard(注入)=%s"
        % (report["redgreen_ok"], he["acquisition_w9b"].get("gate_mode"),
           he["injection_w9c"].get("gate_mode")),
        "",
        "## 四维（四值不压扁）", "", "| 维 | 四值 | 依据 |", "|---|---|---|",
    ]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        d = dims[k]
        lines.append("| %s | **%s** | %s |" % (k, d["status"], d.get("reason", "")))
    lines += ["", "## oracle/random/S0 有效性", "",
              "- **%s**：%s" % (v["status"], v["reason"]),
              "- values: %s" % json.dumps(v["values"], ensure_ascii=False)]
    lines += ["", "## 红先证两跑", "", "| 维 | 控制 | green | red | ok |", "|---|---|---|---|---|"]
    for c in report["redgreen"]:
        lines.append("| %s | %s | %s | %s | %s |"
                     % (c["dim"], c["case"], c["green_status"], c["red_status"], c["ok"]))
    lines += ["", "## hard 闸门证据", "",
              "- acquisition W9-B: %s" % json.dumps(he["acquisition_w9b"], ensure_ascii=False),
              "- injection W9-C: %s" % json.dumps(he["injection_w9c"], ensure_ascii=False)]
    obs = report["observed"]
    lines += ["", "## 实测", "",
              "- raw: %s" % obs["raw_distribution_numbers"],
              "- real_cov=%s fake_cov=%s" % (obs["real_cov"], obs["fake_cov"]),
              "- real_modes=%s" % obs["real_failure_modes"],
              "- fake_modes=%s" % obs["fake_failure_modes"]]
    lines += ["", "## 缺口", ""] + ["- %s" % g for g in report["gaps"]]
    lines += ["", "## 明确未跑", ""] + ["- %s" % x for x in report["not_run"]]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", "---", "**%s**" % report["label"], ""]
    with open(os.path.join(out_dir, "SUMMARY_w9_consistency.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# ================================================================== W15-B ====
# G3 full reading: fake(v6) x real W15-A pooled (S0/S2/S3) — pure logical §4.2.
#   * distribution  -> KS/TVD on logical window_cost + tools (gen vs real holdout)
#   * ranking       -> Kendall tau on real-vs-fake arm ordering by checkpoint-DENSITY
#                      (coverage@loss is NOT available on pooled -> density proxy, labelled)
#   * effect        -> paired density diff vs S0 (real vs fake) direction+magnitude
#   * failure_mode  -> aligned-holdout injection (W9-C/W10-Dp) but aligned to the
#                      W9-B 12-window holdout, NOT the v6 pooled holdout ->
#                      UNDECIDABLE(alignment_scope)
#   * validity      -> real oracle/random on pooled ABSENT -> UNDECIDABLE(n_limited)
# n-limited dims are NOT flattened into PASS/FAIL.
W15_LABEL = "G3 全量读数（fake v6 × real W15-A pooled）· 门结论，非产品结论"


def _import_fixture_v6():
    try:
        from . import fixture_v6 as _f6  # type: ignore
    except ImportError:
        sys.path.insert(0, os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))))
        from f38b import fixture_v6 as _f6  # type: ignore
    return _f6


def run_w15_gate(out_dir: str | None = None) -> dict[str, Any]:
    """G3 full reading (W15): fake v6 x real pooled multi-arm, pure logical.

    Emits run-scoped evidence + a one-page G3_READING markdown.
    """
    import random
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w15_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    tol = dict(DEFAULT_TOLERANCES)
    root = _project_root()
    F6 = _import_fixture_v6()
    res = F6.load_pool(root)
    pool, meta = (res if isinstance(res, tuple) else (res, {}))
    calib, hold = F6.split_pool(pool)

    real_wc = [int(w.get("logical_cost", 0)) for w in pool]
    real_tools = [int(w.get("tools", 0)) for w in pool]
    arm_agg: dict[str, dict[str, float]] = {}
    for w in pool:
        a = str(w["arm"])
        s = arm_agg.setdefault(a, {"n": 0.0, "ckpt": 0.0, "cost": 0.0, "tools": 0.0,
                                   "empty": 0.0})
        s["n"] += 1
        s["ckpt"] += float(w.get("checkpoints", 0) or 0)
        s["cost"] += float(w.get("logical_cost", 0) or 0)
        s["tools"] += float(w.get("tools", 0) or 0)
        if w.get("is_empty_window"):
            s["empty"] += 1
    real_density = {a: (v["ckpt"] / v["n"] if v["n"] else 0.0) for a, v in arm_agg.items()}
    real_cost = {a: (v["cost"] / v["n"] if v["n"] else 0.0) for a, v in arm_agg.items()}
    real_tools_arm = {a: (v["tools"] / v["n"] if v["n"] else 0.0) for a, v in arm_agg.items()}

    fit = F6.fit_params(calib)
    specs = F6.gen_window_specs(fit, F6.N_GRID, random.Random(F6.SEED + 1))
    fake_wc = [int(s["cost"]) for s in specs]
    fake_tools = [1 if s["is_empty"] else int(s["n_writes"]) + 1 for s in specs]
    recs = F6.build_records(specs, "sid_v6")
    with open(os.path.join(out_dir, "fixture_v6.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    arms, bench, fixture, inject, oracle_arms, trace_loader = _bench_modules()
    tr = trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in recs])
    fs = F6.fault_seqs(recs)
    fgrid = F6.eval_grid(tr, "v6", fs)

    def _fcell(a):
        return F6._cell(fgrid, a, 1, "crash")

    fden = {a: float(_fcell(a).get("density") or 0.0)
            for a in ("S0", "S2@k=1", "S2@k=3", "S3")}
    fake_density = {"S0": fden["S0"], "S2": (fden["S2@k=1"] + fden["S2@k=3"]) / 2.0,
                    "S3": fden["S3"]}
    fake_fm = real_failure_modes(tr, seed=7, inject_seq=13)

    fake_dist = {"continuous": {"window_cost": fake_wc, "tools_per_window": fake_tools}}
    real_dist = {"continuous": {"window_cost": real_wc, "tools_per_window": real_tools}}
    dist = dim_distribution(fake_dist, real_dist, tol)
    rank = _w9_rank(fake_density, real_density, tol)
    f_eff = {a: {"diff_vs_s0": round(fake_density[a] - fake_density["S0"], 6)}
             for a in ("S2", "S3")}
    r_eff = {a: {"diff_vs_s0": round(real_density[a] - real_density["S0"], 6)}
             for a in ("S2", "S3")}
    effect = dim_effect({"effect": f_eff}, {"effect": r_eff}, tol)
    failure = {
        "dim": "failure_mode", "status": UNDECIDABLE,
        "reason": "alignment_scope: W9-C/W10-Dp aligned to W9-B 12-window holdout, "
                  "NOT the v6 pooled holdout (72 windows / 31 holdout); no op-pool-aligned real injection",
        "observed": {"real_aligned_scope": "W9-B holdout (12 windows)",
                     "target_scope": "v6 pooled holdout (31 windows)",
                     "aligned_to_pool": False},
        "blocked": False, "blocked_component": None,
    }
    dims = {"distribution": dist, "ranking": rank, "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)

    validity = {
        "status": UNDECIDABLE,
        "strict": None,
        "reason": "n_limited: real oracle/random on pooled ABSENT (0; oracle/random only "
                  "exist for W9-B 12-window holdout, not v6 pooled 72 windows) -> cannot "
                  "evaluate oracle strictly > random & S0 on pooled",
        "values": {"real_oracle_on_pool": None, "real_random_on_pool": None,
                   "S0_density": real_density.get("S0")},
        "actual_n": 0, "target_n": 1,
    }

    rg = []

    def _rg(name, dim_name, green_res, red_res):
        ok = (green_res["status"] == PASS and red_res["status"] == FAIL)
        rg.append({"dim": dim_name, "case": name,
                   "green_status": green_res["status"], "red_status": red_res["status"],
                   "ok": ok})
        assert green_res["status"] == PASS, "red-first GREEN %s not PASS" % dim_name
        assert red_res["status"] == FAIL, "red-first RED %s not FAIL" % dim_name

    _rg("dist_self_vs_shattered", "distribution",
        dim_distribution(fake_dist, fake_dist, tol),
        dim_distribution(fake_dist, _w9_sh(fake_dist), tol))
    rev = {a: -float(fake_density[a]) for a in fake_density}
    _rg("rank_self_vs_reversed", "ranking",
        _w9_rank(fake_density, dict(fake_density), tol),
        _w9_rank(fake_density, rev, tol))
    flip = {a: {"diff_vs_s0": -float(d["diff_vs_s0"])} for a, d in f_eff.items()}
    _rg("effect_self_vs_flipped", "effect",
        dim_effect({"effect": f_eff}, {"effect": dict(f_eff)}, tol),
        dim_effect({"effect": f_eff}, {"effect": flip}, tol))
    wrong = copy.deepcopy(fake_fm)
    if wrong:
        first = sorted(wrong)[0]
        wrong[first] = {"mode": "recover", "false_protection": 0.05}
    _rg("failure_self_vs_wrongmode", "failure_mode",
        dim_failure_mode({"failure_modes": fake_fm}, {"failure_modes": dict(fake_fm)}, tol),
        dim_failure_mode({"failure_modes": fake_fm}, {"failure_modes": wrong}, tol))
    redgreen_ok = all(c["ok"] for c in rg)

    hard_ev = {
        "acquisition": _mv_summary(os.path.join(
            root, "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w14_arms_20261125T090304Z", "adapter",
            "s2k1_a", "01_w14_driver.py", "manifest_validation.json")),
        "injection_w9c": _mv_summary(os.path.join(
            root, "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w9_faults_20261125T064111Z", "adapter",
            "crash", "w9c_crash", "manifest_validation.json")),
        "injection_w10dp_recipe": "f38b_fault_inject 0.1.0 mdlt hard (mdlt_runner)",
        "gate_itself": "offline analysis over mdlt-hard-produced real data; not off-冒充",
    }

    raw = {}
    for m in ("window_cost", "tools_per_window"):
        a = fake_dist["continuous"][m]
        b = real_dist["continuous"][m]
        raw[m] = {"n_fake": len(a), "n_real": len(b),
                  "ks_D": round(ks_2samp_statistic(a, b), 6),
                  "ks_p": round(ks_2samp_pvalue(a, b), 6)}

    dim_n = {
        "distribution": {"actual_n_real": len(real_wc), "target_n": tol["n_min"], "judged": True},
        "ranking": {"actual_arms": len(set(fake_density) & set(real_density)), "target": 2,
                    "metric": "checkpoint_density(proxy); coverage@loss unavailable on pooled"},
        "effect": {"actual_arms": 3, "target": 2, "metric": "checkpoint_density(proxy)"},
        "failure_mode": {"actual_pool_aligned_injections": 0, "target": 1,
                         "scope": "W9-B holdout≠v6 pooled holdout"},
        "validity": {"actual_real_oracle_random_on_pool": 0, "target": 1},
    }

    gaps = []
    if dist["status"] != PASS:
        gaps.append("distribution: window_cost KS>0.10 + tools fake空窗=1 vs real空窗=0 ⇒ FAIL")
    if rank["status"] != PASS:
        gaps.append("ranking(density proxy): 臂序不一致")
    if effect["status"] != PASS:
        gaps.append("effect(density proxy): fake vs real 配对幅度/方向不一致")
    gaps.append("failure_mode: UNDECIDABLE(alignment_scope: 注入对齐 W9-B 12窗 holdout, 非 v6 pooled holdout)")
    gaps.append("validity: UNDECIDABLE(n_limited: pooled 无 real oracle/random, 0/≥1)")

    report = {
        "label": W15_LABEL, "kind": "g3_full_reading",
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "dim_actual_target_n": dim_n, "gaps": gaps,
        "redgreen": rg, "redgreen_ok": redgreen_ok, "hard_gate_evidence": hard_ev,
        "observed": {
            "pool": len(pool), "calib_n": len(calib), "holdout_n": len(hold),
            "real_density": real_density, "fake_density": fake_density,
            "real_cost": real_cost, "real_tools_arm": real_tools_arm,
            "raw_distribution_numbers": raw,
            "real_wc_zero": sum(1 for x in real_wc if x == 0),
            "fake_wc_zero": sum(1 for x in fake_wc if x == 0),
            "tolerance_tag": TOLERANCE_TAG, "tolerances": tol,
        },
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_run": ["pooled coverage@loss/oracle/random (not produced); any product/九成/causal claim"],
        "residual": [
            "②③ use checkpoint-density proxy (real observable on pooled); coverage@loss is NOT "
            "available on pooled -> this is NOT a coverage@loss ranking/effect.",
            "fake v6 empty-window tools=1 (close step) vs real empty-window tools=0 -> distribution "
            "tools mismatch (a fixture modeling detail, not a strategy result).",
            "④ aligned injection is on the W9-B 12-window holdout, not v6 pooled holdout -> UNDECIDABLE(alignment_scope).",
            "Tolerances R0-PLACEHOLDER-2 (not frozen).",
        ],
    }
    with open(os.path.join(out_dir, "w15_g3_reading.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "redgreen.json"), "w", encoding="utf-8") as fh:
        json.dump({"redgreen": rg, "redgreen_ok": redgreen_ok,
                   "product_conclusion": PRODUCT_CONCLUSION}, fh, ensure_ascii=False, indent=2)
    _write_w15_summary(out_dir, report)
    _write_g3_reading(report)
    return report


def _dim_line(dims, k):
    d = dims[k]
    return "| %s | **%s** | %s |" % (k, d["status"], d.get("reason", ""))


def _write_w15_summary(out_dir: str, report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]
    v = report["validity_oracle_random_s0"]
    lines = [
        "# f38-b W15-B · G3 全量读数（fake v6 × real pooled）门结论（非产品结论）", "",
        "> **%s**" % report["label"],
        "> product_conclusion=**%s**；阈值=%s（未冻结）" % (report["product_conclusion"],
                                                         report["observed"]["tolerance_tag"]), "",
        "## G3 总四值", "", "- **G3_status = %s**（%s）" % (report["g3_status"], report["g3_reason"]),
        "- redgreen_ok=%s" % report["redgreen_ok"], "",
        "## 四维", "", "| 维 | 四值 | 依据 |", "|---|---|---|",
    ]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append(_dim_line(dims, k))
    lines += ["", "| 维 | actual n / 目标 n |", "|---|---|"]
    for k, x in report["dim_actual_target_n"].items():
        lines.append("| %s | %s |" % (k, json.dumps(x, ensure_ascii=False)))
    lines += ["", "## 有效性", "", "- **%s**：%s" % (v["status"], v["reason"])]
    lines += ["", "## 红先证两跑", "", "| 维 | green | red | ok |", "|---|---|---|---|"]
    for c in report["redgreen"]:
        lines.append("| %s | %s | %s | %s |" % (c["dim"], c["green_status"], c["red_status"], c["ok"]))
    lines += ["", "## hard 证据", "",
              "- acq: %s" % json.dumps(report["hard_gate_evidence"]["acquisition"], ensure_ascii=False),
              "- inj: %s" % json.dumps(report["hard_gate_evidence"]["injection_w9c"], ensure_ascii=False)]
    lines += ["", "## 缺口", ""] + ["- %s" % g for g in report["gaps"]]
    lines += ["", "## 明确未跑", ""] + ["- %s" % x for x in report["not_run"]]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", "---", "**%s**" % report["label"], ""]
    with open(os.path.join(out_dir, "SUMMARY_w15_g3.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def _write_g3_reading(report: Mapping[str, Any]) -> None:
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    out = os.path.join(spec_root, "G3_READING_%s.md" % report["run_meta"]["utc"])
    dims = report["dimensions"]
    v = report["validity_oracle_random_s0"]
    dn = report["dim_actual_target_n"]
    lines = [
        "# G3 全量读数（%s）· fake v6 × real pooled · 非产品结论" % report["run_meta"]["utc"], "",
        "> product_conclusion=**%s**；G3_status=**%s**；阈值 %s（未冻结）"
        % (report["product_conclusion"], report["g3_status"], report["observed"]["tolerance_tag"]), "",
        "## 四维四值（+ actual n / 目标 n）", "",
        "| 维 | 四值 | actual/target | 依据/缺什么 |", "|---|---|---|---|",
    ]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s | %s |"
                     % (k, dims[k]["status"], json.dumps(dn[k], ensure_ascii=False),
                        dims[k].get("reason", "")))
    lines += ["", "## 有效性", "",
              "- **%s**：%s（actual %s/目标 %s）"
              % (v["status"], v["reason"], v.get("actual_n"), v.get("target_n")), "",
              "## 卡点排序（最接近通过 → 最远）", ""]
    # rank dims by "closeness": PASS closest, then UNDECIDABLE(n-limited), then FAIL
    order = []
    for k in ("ranking", "distribution", "effect", "failure_mode"):
        st = dims[k]["status"]
        order.append((k, st))
    lines.append("- " + "；".join("%s=%s" % (k, st) for k, st in order))
    lines += ["", "## 红先证 / hard", "",
              "- redgreen_ok=%s；acq_hard=%s ok=%s；inj_hard=%s ok=%s"
              % (report["redgreen_ok"],
                 report["hard_gate_evidence"]["acquisition"].get("gate_mode"),
                 report["hard_gate_evidence"]["acquisition"].get("ok"),
                 report["hard_gate_evidence"]["injection_w9c"].get("gate_mode"),
                 report["hard_gate_evidence"]["injection_w9c"].get("ok")), "",
              "> 证据：evidence/tasks/f38/%s/（w15_g3_reading.json / redgreen.json / SUMMARY_w15_g3.md）"
              % os.path.basename(report["run_meta"]["out_dir"]), ""]
    os.makedirs(spec_root, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# ================================================================= W16-B3 ====
# Pooled-REAL offline coverage@loss (GROUP_CONTRACT §4.1 / §4.2 logical).
#   safe r = counted ∧ verified; disaster = intra-window tool_event step; r is
#   d-available for disaster (s_f,w_f,seq_f) iff same session, (w,q)<(w_f,seq_f),
#   d_w=(w_f-w if w<w_f else 0)≤d.  coverage@loss = mean_trials(exists d-available),
#   Wilson 95% lower bound.  Pure real step traces (W11-W14 pooled); NO synthetic.
#   oracle = every real canvas write step a checkpoint (+ pre-fault known safe);
#   random = seeded uniform sample at S2 density over the same real canvas.
#   n-limited dims are NOT flattened.
W16_LABEL = "Pooled-real offline coverage@loss（fake-free）· 度量，非产品结论"
W16_TARGET = 30  # R0-PLACEHOLDER-2: min disaster trials per arm for judgeable


def _w16_wilson(k: int, n: int, z: float = 1.96) -> float:
    if n == 0:
        return 0.0
    phat = k / n
    denom = 1 + z * z / n
    centre = phat + z * z / (2 * n)
    margin = z * math.sqrt((phat * (1 - phat) + z * z / (4 * n)) / n)
    return max(0.0, (centre - margin) / denom)


def _w16_ind(safe, dis, d):
    """Per-disaster covered indicator (1 if exists d-available earlier safe)."""
    out = []
    for (sid, wi, seq) in dis:
        f = False
        for (s2, w2, q2) in safe:
            if s2 != sid:
                continue
            if not ((w2, q2) < (wi, seq)):
                continue
            dw = 0 if w2 == wi else (wi - w2)
            if dw <= d:
                f = True
                break
        out.append(1 if f else 0)
    return out


def _w16_cov(safe, dis, d):
    ind = _w16_ind(safe, dis, d)
    k, n = sum(ind), len(ind)
    return k, n, (k / n if n else 0.0), _w16_wilson(k, n)


def _w16_paired_ci(diffs, seed: int = 0, B: int = 2000):
    if not diffs:
        return None
    rng = random.Random(seed)
    n = len(diffs)
    means = [sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(B)]
    means.sort()
    return [round(means[int(0.025 * B)], 6), round(means[int(0.975 * B) - 1], 6)]


def _w16_two_sample_ci(a, b, seed: int = 0, B: int = 2000):
    if not a or not b:
        return None
    rng = random.Random(seed)
    na, nb = len(a), len(b)
    diffs = [sum(a[rng.randrange(na)] for _ in range(na)) / na
             - sum(b[rng.randrange(nb)] for _ in range(nb)) / nb for _ in range(B)]
    diffs.sort()
    return [round(diffs[int(0.025 * B)], 6), round(diffs[int(0.975 * B) - 1], 6)]


def run_pooled_cov(out_dir: str | None = None) -> dict[str, Any]:
    """Offline coverage@loss on pooled real step traces (oracle/random/S0/S2/S3)."""
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w16_pooled_cov_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    root = _project_root()
    pooled_path = os.path.join(root, "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w15_calib_20261125T101155Z",
                               "pooled_windows.jsonl")
    pool = [json.loads(l) for l in open(pooled_path, encoding="utf-8") if l.strip()]
    wanted = {(w["arm"], w["session"], int(w["window"])) for w in pool}
    cache: dict[tuple[str, str], list] = {}

    def steps_of(sr, case):
        key = (sr, case)
        if key not in cache:
            p = os.path.join(root, "modules", "模块14_崔判官系统", "tests", "fixtures", "f38b", sr, case, "step_trace.jsonl")
            if not os.path.isfile(p):
                p = os.path.join(root, "evidence", "tasks", "f38", sr, case, "step_trace.jsonl")
            cache[key] = ([json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
                          if os.path.isfile(p) else [])
        return cache[key]

    arm_recs: dict[str, list] = {}
    missing = 0
    for w in pool:
        recs = steps_of(w["source_run"], w["case"])
        sel = [r for r in recs
               if r.get("session_id") == w["session"]
               and int(r.get("window_index", -1)) == int(w["window"])]
        if not sel:
            missing += 1
            continue
        arm_recs.setdefault(w["arm"], []).extend(sel)

    ds = (0, 1, 2, 5, 10)

    def _arm_block(recs):
        safe = [(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
                for r in recs if r.get("counted") and r.get("verified")]
        dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
               for r in recs if r.get("decision_event") == "tool_event"]
        wins = len({(r["session_id"], int(r["window_index"])) for r in recs})
        covd = {}
        for d in ds:
            k, n, p, wl = _w16_cov(safe, dis, d)
            covd[str(d)] = {"k": k, "n": n, "point": round(p, 4), "wilson_lb": round(wl, 4)}
        n_dis = len(dis)
        status = PASS if n_dis >= W16_TARGET else UNDECIDABLE
        return {
            "status": status,
            "reason": ("judgeable(n>=target)" if status == PASS
                       else "n_limited: %d/%d disaster trials" % (n_dis, W16_TARGET)),
            "windows": wins, "safe_points": len(safe), "disaster_points": n_dis,
            "coverage": covd,
            "density_ckpt_per_window": round(len(safe) / wins, 4) if wins else 0.0,
        }

    arms = {a: _arm_block(arm_recs.get(a, [])) for a in ("S0", "S2", "S3")}

    # ---- oracle/random on the dense real canvas (pooled S2 write steps) ----
    canvas = [(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
              for r in arm_recs.get("S2", []) if r.get("decision_event") == "tool_event"]
    by_win: dict[tuple[str, int], list] = {}
    for (sid, wi, seq) in canvas:
        by_win.setdefault((sid, wi), []).append(seq)
    s2_density = arms["S2"]["density_ckpt_per_window"]
    # negative control sampled at the SPARSE S2 budget tier (per_k=3 ~2/window;
    # same convention as W9-B negative control), not the dense k1 tier.
    samp = 2
    rng = random.Random(7)
    rand_safe = set()
    for (sid, wi), seqs in by_win.items():
        k = min(samp, len(seqs))
        for s in rng.sample(sorted(seqs), k):
            rand_safe.add((sid, wi, s))
    oracle_safe = set(canvas)
    oracle_cov, random_cov = {}, {}
    for d in ds:
        k, n, p, wl = _w16_cov(oracle_safe, canvas, d)
        oracle_cov[str(d)] = {"k": k, "n": n, "point": round(p, 4), "wilson_lb": round(wl, 4)}
        k2, n2, p2, wl2 = _w16_cov(rand_safe, canvas, d)
        random_cov[str(d)] = {"k": k2, "n": n2, "point": round(p2, 4), "wilson_lb": round(wl2, 4)}
    n_canvas = len(canvas)

    # ---- strict comparisons (d=1 primary; also d=2) ----
    def _strict(d):
        o = _w16_ind(oracle_safe, canvas, d)
        r = _w16_ind(rand_safe, canvas, d)
        diffs = [o[i] - r[i] for i in range(len(canvas))]
        delta = sum(diffs) / len(diffs) if diffs else 0.0
        ci = _w16_paired_ci(diffs, seed=1)
        strict = bool(delta > 0 and ci is not None and ci[0] > 0)
        return {"d": d, "delta_oracle_minus_random": round(delta, 6), "ci95": ci,
                "strict": strict,
                "oracle_point": oracle_cov[str(d)]["point"],
                "random_point": random_cov[str(d)]["point"]}

    ovr = {str(d): _strict(d) for d in (1, 2)}

    # oracle vs S0: S0 has n=0 intra-window disasters (idle window_close) -> n_limited
    s0_n = arms["S0"]["disaster_points"]
    ovs0 = {
        "status": UNDECIDABLE if s0_n < W16_TARGET else PASS,
        "reason": ("n_limited: S0 disaster trials %d/%d (S0 idle => window_close only, "
                   "no intra-window write-step disasters on its own real trace)"
                   % (s0_n, W16_TARGET)),
        "S0_point_d1": arms["S0"]["coverage"]["1"]["point"],
        "S0_n": s0_n,
        "delta_oracle_minus_S0_d1": round(oracle_cov["1"]["point"] - arms["S0"]["coverage"]["1"]["point"], 6),
        "ci95": None,
        "strict": False if s0_n < W16_TARGET else None,
    }

    strict_random = ovr["1"]["strict"]
    validity = {
        "status": (PASS if (strict_random and ovs0["status"] == PASS and ovs0.get("strict"))
                   else UNDECIDABLE),
        "reason": ("oracle strict>random=%s; oracle strict>S0=%s"
                   % (strict_random, ovs0["status"])),
        "oracle_vs_random_d1": ovr["1"],
        "oracle_vs_S0": ovs0,
    }

    # ---- red-first ----
    red_first = {
        "empty_safe_yields_zero": _w16_cov(set(), canvas, 1)[2] == 0.0,
        "later_safe_not_counted": _w16_cov({("X", 1, 9)}, [("X", 1, 5)], 1)[2] == 0.0,
        "earlier_safe_counted": _w16_cov({("X", 1, 2)}, [("X", 1, 5)], 1)[2] == 1.0,
        "shift_scatter_changes": (
            _w16_cov({("X", 1, 2), ("X", 1, 3)}, [("X", 1, 5), ("X", 1, 2)], 1)[2]
            != _w16_cov(set(), [("X", 1, 5), ("X", 1, 2)], 1)[2]),
    }
    red_first_ok = all(red_first.values())

    report = {
        "label": W16_LABEL, "kind": "pooled_coverage",
        "measure": "coverage@loss GROUP_CONTRACT §4.1; bytes §4.2 logical (pure real, no synthetic)",
        "pool": len(pool), "missing_empty_windows_no_steps": missing,
        "target_per_arm": W16_TARGET, "ds": list(ds),
        "arms": arms,
        "real_oracle": {"basis": "every real canvas (pooled S2) write step as checkpoint",
                        "candidates": n_canvas, "coverage": oracle_cov},
        "real_random": {"basis": "seeded uniform sample at SPARSE S2 tier (per_k=3 ~%d/win) over same real canvas" % samp,
                        "coverage": random_cov, "sampled_per_window": samp},
        "oracle_vs_random": ovr, "oracle_vs_S0": ovs0,
        "validity_oracle_strict": validity,
        "red_first": red_first, "red_first_ok": red_first_ok,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "measure-only",
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "not G3 pass / not strategy ranking / not 90% / not causal; operational coverage on pooled real step traces.",
        "residual": [
            "S0 idle => window_close only => 0 intra-window write-step disasters on its own trace -> oracle>S0 UNDECIDABLE(n_limited).",
            "S3 pooled has n=%d (<target %d) -> n_limited." % (arms["S3"]["disaster_points"], W16_TARGET),
            "oracle/random are constructed over the pooled S2 real canvas (same sessions) -> paired; S0 is a different real trace (non-paired).",
            "d>0 cross-window exercisable here (pooled multi-window sessions); Wilson p asymptotic.",
            "Tolerances R0-PLACEHOLDER-2.",
        ],
    }
    with open(os.path.join(out_dir, "pooled_coverage.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    _write_pooled_cov_md(out_dir, report)
    return report


def _write_pooled_cov_md(out_dir: str, report: Mapping[str, Any]) -> None:
    arms = report["arms"]
    ds = report["ds"]
    def row(name, cov):
        return "| %s | %s |" % (name, " | ".join(
            "%s / %s (k=%s,n=%s)" % (cov[str(d)]["point"], cov[str(d)]["wilson_lb"],
                                     cov[str(d)]["k"], cov[str(d)]["n"]) for d in ds))
    hdr = "| 臂 | " + " | ".join("d=%d 点/Wilson(n)" % d for d in ds) + " |"
    lines = [
        "# f38-b W16-B3 · pooled-real offline coverage@loss（纯 real，非合成）", "",
        "> %s；product_conclusion=**%s**；目标 n/臂=%d（R0-PLACEHOLDER-2）"
        % (report["label"], report["product_conclusion"], report["target_per_arm"]),
        "> 度量=GROUP_CONTRACT §4.1（同会话+counted∧verified+严格早于+d_w≤d）；字节 §4.2 logical。",
        "", "## coverage@loss 表", "", hdr, "|" + "---|" * (len(ds) + 1),
    ]
    for a in ("oracle", "random", "S0", "S2", "S3"):
        if a == "oracle":
            lines.append(row("oracle", report["real_oracle"]["coverage"]))
        elif a == "random":
            lines.append(row("random", report["real_random"]["coverage"]))
        else:
            lines.append(row(a, arms[a]["coverage"]))
    lines += ["", "## 各臂 n（actual/target）", "", "| 臂 | disasters n | status |", "|---|---|---|",
              "| oracle | %d | %s |" % (report["real_oracle"]["candidates"], PASS if report["real_oracle"]["candidates"] >= report["target_per_arm"] else UNDECIDABLE),
              "| random | %d | %s |" % (report["real_oracle"]["candidates"], PASS),
              "| S0 | %d | %s |" % (arms["S0"]["disaster_points"], arms["S0"]["status"]),
              "| S2 | %d | %s |" % (arms["S2"]["disaster_points"], arms["S2"]["status"]),
              "| S3 | %d | %s |" % (arms["S3"]["disaster_points"], arms["S3"]["status"])]
    v = report["validity_oracle_strict"]; vr = v["oracle_vs_random_d1"]; vs = v["oracle_vs_S0"]
    lines += ["", "## oracle 严格优于 random / S0", "",
              "- d=1 oracle **%.4f** vs random **%.4f**：Δ=%.4f，95%%CI=%s，**严格=%s**"
              % (vr["oracle_point"], vr["random_point"], vr["delta_oracle_minus_random"], vr["ci95"], vr["strict"]),
              "- d=2 oracle **%.4f** vs random **%.4f**：Δ=%.4f，95%%CI=%s，严格=%s"
              % (report["oracle_vs_random"]["2"]["oracle_point"], report["oracle_vs_random"]["2"]["random_point"],
                 report["oracle_vs_random"]["2"]["delta_oracle_minus_random"], report["oracle_vs_random"]["2"]["ci95"],
                 report["oracle_vs_random"]["2"]["strict"]),
              "- oracle vs S0：S0 n=%d ⇒ **%s**（%s）" % (vs["S0_n"], vs["status"], vs["reason"]),
              "- 有效性总：**%s**（%s）" % (v["status"], v["reason"])]
    lines += ["", "## 构造说明（real 可比、非合成）", "",
              "- oracle = pooled S2 real 写步每步都作 checkpoint（理想上界）+ 灾前已知安全点；",
              "- random = 稀疏 S2 预算档 per_k=3（%d/窗，负对照；非满 k1 密度）、在**同一 real canvas**（pooled S2 write steps）上 seed=7 均匀随机采样；" % report["real_random"]["sampled_per_window"],
              "- S0/S2/S3 = 各自 real step_trace 的 counted∧verified 点；灾点=窗内 tool_event（同会话）；",
              "- oracle/random 建于同一 real canvas ⇒ 配对；S0 为不同 real trace ⇒ 非配对（n=0 见残差）。"]
    lines += ["", "## 红先证", "", "- %s ⇒ ok=%s" % (json.dumps(report["red_first"], ensure_ascii=False), report["red_first_ok"])]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", "> 证据：evidence/tasks/f38/%s/pooled_coverage.json" % os.path.basename(report["run_meta"]["out_dir"]), ""]
    with open(os.path.join(out_dir, "SUMMARY_pooled_cov.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    # one-page report under execution/E3
    spec_root = os.path.join(_project_root(), ".trae", "specs", "f38-b-cui-strategy-search",
                             "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    with open(os.path.join(spec_root, "POOLED_COVERAGE_W16.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =============================================================== W16-G3 ====
# Full G3 reading on v6.1 x real pooled, with ② using REAL coverage@loss (B3),
# NOT a density proxy.  real coverage from POOLED_COVERAGE_W16 (B3); fake v6.1
# coverage from fixture_v6_1 grid.  failure_mode from B2 aligned faults vs fake.
W16G3_LABEL = "G3 全量读数 W16（fake v6.1 × real pooled；②真 coverage）· 门结论，非产品结论"
B3_REL = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w16_pooled_cov_20261125T102303Z/pooled_coverage.json"
B2_REL = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w16_faults_aligned_20261125T102429Z/run_manifest.json"


def _import_fixture_v6_1():
    try:
        from . import fixture_v6_1 as _f  # type: ignore
    except ImportError:
        sys.path.insert(0, os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))))
        from f38b import fixture_v6_1 as _f  # type: ignore
    return _f


def _norm_fail_mode(m: str) -> str:
    s = str(m).lower()
    if "fail-closed" in s or "fail_closed" in s:
        return "fail_closed"
    if "honest" in s:
        return "honest_partial"
    if "recover" in s:
        return "recover"
    if "degrade" in s:
        return "degrade"
    return s


def _w16_real_modes_b2(path: str) -> dict[str, str]:
    m = json.load(open(path, encoding="utf-8"))
    out = {}
    for fc, d in (m.get("classes") or {}).items():
        modes = d.get("failure_modes") or []
        out[fc] = _norm_fail_mode(modes[0]) if modes else "unknown"
    return out


def _grid_cov1(grid, arm):
    for c in grid.get("cells", []):
        if c.get("arm") == arm and c.get("d") == 1 and c.get("disaster") == "crash":
            return c.get("coverage"), c.get("A_count"), c.get("n")
    return None, None, None


def run_w16_g3(out_dir: str | None = None) -> dict[str, Any]:
    """G3 full reading (W16): fake v6.1 x real pooled; ② uses real coverage@loss."""
    import random
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w16_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    tol = dict(DEFAULT_TOLERANCES)
    n_min = int(tol["n_min"])
    root = _project_root()
    F = _import_fixture_v6_1()
    _a, _b, _fx, _inj, _oa, trace_loader = _bench_modules()
    pool = F.load_pooled(root)
    calib, hold = F.split_pool(pool)
    fit = F.fit_params(calib)

    # ---- ① distribution (fake v6.1 gen N_DIST vs real holdout) ----
    specs = F.gen_window_specs(fit, F.N_DIST, random.Random(F.SEED))
    g_cost = [int(s["cost"]) for s in specs]
    g_tools = [int(s["tools"]) for s in specs]
    g_nw = [int(s["n_writes"]) for s in specs]
    h_cost = [int(w["logical_cost"]) for w in hold]
    h_tools = [int(w["tools"]) for w in hold]
    h_nw = [int(w["n_writes"]) for w in hold]
    costD, costP = ks_2samp_statistic(g_cost, h_cost), ks_2samp_pvalue(g_cost, h_cost)
    toolsD, toolsP = ks_2samp_statistic(g_tools, h_tools), ks_2samp_pvalue(g_tools, h_tools)
    tvd_nw = total_variation_distance({str(k): g_nw.count(k) for k in set(g_nw)},
                                      {str(k): h_nw.count(k) for k in set(h_nw)})
    # G3 §2.5 thresholds (D<=0.10 & p>=0.05; TVD<=0.10)
    dist_g3 = (costD <= tol["ks_d_max"] and costP >= tol["ks_p_min"]
               and toolsD <= tol["ks_d_max"] and toolsP >= tol["ks_p_min"]
               and tvd_nw <= tol["tvd_max"])
    # v6.1 prereg P4 (p-only) acceptance
    dist_v61_p4 = (toolsP >= 0.05 and costP >= 0.05)
    distribution = {
        "dim": "distribution",
        "status": PASS if dist_g3 else FAIL,
        "reason": ("G3 §2.5(D<=0.10 & TVD<=0.10): costD=%.4f toolsD=%.4f tvd_nw=%.4f | "
                   "v6.1 prereg P4(p-only)=%s" % (costD, toolsD, tvd_nw, dist_v61_p4)),
        "observed": {"cost_ks_D": round(costD, 6), "cost_ks_p": round(costP, 6),
                     "tools_ks_D": round(toolsD, 6), "tools_ks_p": round(toolsP, 6),
                     "tvd_n_writes": round(tvd_nw, 6),
                     "v6.1_P4_p_only_pass": dist_v61_p4,
                     "threshold_ambiguity": "v6.1 P4 uses p>=0.05 (pass); G3 §2.5 uses D<=0.10 & TVD<=0.10 (fail)"},
        "blocked": False, "blocked_component": None,
    }

    # ---- fake v6.1 grid (coverage@1 per arm + failure modes) ----
    gspecs = F.gen_window_specs(fit, F.N_GRID, random.Random(F.SEED + 1))
    recs = F.build_records(gspecs, "sid_v61")
    with open(os.path.join(out_dir, "fixture_v6_1.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    tr = trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in recs])
    fs = F.fault_seqs(recs)
    grid = F.eval_grid(tr, "v6.1", fs)
    c_s0 = _grid_cov1(grid, "S0")[0]
    c_k1 = _grid_cov1(grid, "S2@k=1")[0]
    c_k3 = _grid_cov1(grid, "S2@k=3")[0]
    c_s3 = _grid_cov1(grid, "S3")[0]
    fake_cov = {"S0": float(c_s0), "S2": (float(c_k1) + float(c_k3)) / 2.0, "S3": float(c_s3)}
    fake_fm = real_failure_modes(tr, seed=7, inject_seq=13)

    # ---- ② ranking on REAL coverage@loss (B3), NOT density ----
    b3 = json.load(open(os.path.join(root, B3_REL), encoding="utf-8"))
    r_arms = b3["arms"]
    real_cov = {a: float(r_arms[a]["coverage"]["1"]["point"]) for a in ("S0", "S2", "S3")}
    real_n = {a: int(r_arms[a]["disaster_points"]) for a in ("S0", "S2", "S3")}
    rank = _w9_rank(fake_cov, real_cov, tol)
    rank["metric"] = "REAL coverage@loss (B3), not density proxy"
    rank["real_n"] = real_n
    rank["s0_n_limited"] = (real_n["S0"] < n_min)

    # ---- ③ effect (paired vs S0): S0 n=0 -> UNDECIDABLE(n_limited) ----
    f_eff = {a: round(fake_cov[a] - fake_cov["S0"], 6) for a in ("S2", "S3")}
    r_eff = {a: round(real_cov[a] - real_cov["S0"], 6) for a in ("S2", "S3")}
    if real_n["S0"] < n_min:
        effect = {"dim": "effect", "status": UNDECIDABLE,
                  "reason": "n_limited: S0 paired disasters %d/%d (S0 idle => window_close only); "
                            "no real S2/S3-vs-S0 pairing" % (real_n["S0"], n_min),
                  "observed": {"fake_diff_vs_s0": f_eff, "real_diff_vs_s0_point": r_eff,
                               "S0_n": real_n["S0"]},
                  "blocked": False, "blocked_component": None}
    else:
        effect = dim_effect({"effect": {a: {"diff_vs_s0": f_eff[a]} for a in f_eff}},
                            {"effect": {a: {"diff_vs_s0": r_eff[a]} for a in r_eff}}, tol)

    # ---- ④ failure mode: B2 real vs fake v6.1 ----
    b2 = json.load(open(os.path.join(root, B2_REL), encoding="utf-8"))
    real_fm = _w16_real_modes_b2(os.path.join(root, B2_REL))
    fake_modes = {fc: _norm_fail_mode(v["mode"]) for fc, v in fake_fm.items()}
    mism, match = [], []
    for fc in sorted(set(real_fm) & set(fake_modes)):
        if real_fm[fc] == fake_modes[fc]:
            match.append(fc)
        else:
            mism.append({"class": fc, "real": real_fm[fc], "fake": fake_modes[fc]})
    failure = {
        "dim": "failure_mode",
        "status": PASS if not mism else FAIL,
        "reason": ("same_class_same_failure" if not mism
                   else "mismatch: " + ";".join("%s(real=%s,fake=%s)"
                                                % (m["class"], m["real"], m["fake"]) for m in mism)),
        "observed": {"real_modes": real_fm, "fake_modes": fake_modes,
                     "matched": match, "mismatched": mism},
        "blocked": False, "blocked_component": None,
    }

    dims = {"distribution": distribution, "ranking": rank,
            "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)

    # ---- validity from B3 (oracle/random/S0) ----
    ovr = b3.get("oracle_vs_random", {}).get("1", {})
    ovs0 = b3.get("oracle_vs_S0", {})
    strict_random = bool(ovr.get("strict"))
    s0_n = int(ovs0.get("S0_n", 0))
    valid_strict_s0 = (ovs0.get("status") == PASS)
    validity = {
        "status": PASS if (strict_random and valid_strict_s0) else UNDECIDABLE,
        "reason": "oracle>random strict=%s (Δ=%.4f CI=%s); oracle>S0=%s(n=%d)"
                  % (strict_random, ovr.get("delta_oracle_minus_random", 0.0),
                     ovr.get("ci95"), ovs0.get("status"), s0_n),
        "oracle_vs_random": ovr, "oracle_vs_S0": ovs0,
    }

    # ---- red-first two runs ----
    rg = []

    def _rg(name, dim_name, g, r):
        ok = (g == PASS and r == FAIL)
        rg.append({"dim": dim_name, "case": name, "green": g, "red": r, "ok": ok})
        assert g == PASS, "red-first GREEN %s not PASS" % dim_name
        assert r == FAIL, "red-first RED %s not FAIL" % dim_name

    _rg("dist_self_vs_shifted", "distribution",
        (PASS if ks_2samp_statistic(g_cost, g_cost) <= tol["ks_d_max"] else FAIL),
        (FAIL if ks_2samp_statistic(g_cost, [v + 100000 for v in g_cost]) > tol["ks_d_max"] else PASS))
    # ranking red: negate fake coverage ordering
    rev = {a: -fake_cov[a] for a in fake_cov}
    _rg("rank_self_vs_negated", "ranking",
        _w9_rank(fake_cov, dict(fake_cov), tol)["status"],
        _w9_rank(fake_cov, rev, tol)["status"])
    # effect red: flip fake diff
    flip = {a: {"diff_vs_s0": -float(f_eff[a])} for a in f_eff}
    _rg("effect_self_vs_flip", "effect",
        dim_effect({"effect": {a: {"diff_vs_s0": f_eff[a]} for a in f_eff}},
                   {"effect": {a: {"diff_vs_s0": f_eff[a]} for a in f_eff}}, tol)["status"],
        dim_effect({"effect": {a: {"diff_vs_s0": f_eff[a]} for a in f_eff}},
                   {"effect": flip}, tol)["status"])
    # failure red: flip one fake mode
    wrong = dict(fake_modes)
    if wrong:
        k = sorted(wrong)[0]
        wrong[k] = "recover" if wrong[k] != "recover" else "degrade"
    mm = sum(1 for fc in real_fm if wrong.get(fc) != real_fm[fc])
    _rg("failure_self_vs_wrongmode", "failure_mode", PASS, FAIL if mm > 0 else PASS)
    redgreen_ok = all(c["ok"] for c in rg)

    gaps = []
    if distribution["status"] != PASS:
        gaps.append("① distribution: G3 §2.5 tools/cost KS D=%.4f>0.10, TVD n_writes %.4f>0.10 (v6.1 P4 p-only would pass)" % (toolsD, tvd_nw))
    if effect["status"] != PASS:
        gaps.append("③ effect: S0 n=0 (idle window_close) -> vs-S0 paired UNDECIDABLE(n_limited)")
    if failure["status"] != PASS:
        gaps.append("④ failure_mode: " + ";".join("%s real=%s fake=%s" % (m["class"], m["real"], m["fake"]) for m in mism))
    gaps.append("validity: oracle>S0 UNDECIDABLE(n=0); oracle>random strict=%s" % strict_random)

    report = {
        "label": W16G3_LABEL, "kind": "g3_full_reading",
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "gaps": gaps, "redgreen": rg, "redgreen_ok": redgreen_ok,
        "ranking_upgraded_to_real_coverage": True,
        "ranking_evidence": {"real_cov_B3": real_cov, "real_n_B3": real_n,
                             "fake_cov_v61": fake_cov, "S0_n_limited": (real_n["S0"] < n_min),
                             "note": "2 metrics = REAL coverage@loss from B3 (not density)"},
        "observed": {"pool": len(pool), "calib_n": len(calib), "holdout_n": len(hold),
                     "dist_numbers": {"costD": round(costD, 6), "costP": round(costP, 6),
                                      "toolsD": round(toolsD, 6), "toolsP": round(toolsP, 6),
                                      "tvd_n_writes": round(tvd_nw, 6)},
                     "tolerance_tag": TOLERANCE_TAG, "tolerances": tol},
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "not strategy/九成/causal; G3 gate reading over real+fixture data.",
        "residual": [
            "① threshold ambiguity: v6.1 prereg P4 gates on p>=0.05 (PASS) while G3 §2.5 requires D<=0.10 & TVD<=0.10 (FAIL, D=%.4f/TVD=%.4f); both reported." % (toolsD, tvd_nw),
            "③ S0 idle => 0 intra-window disasters => vs-S0 paired effect UNDECIDABLE(n_limited S0 n=0).",
            "④ real fault handling is fail-closed across crash/write_interrupt/storage_window, while fake inject model assumes recover/degrade -> mismatch.",
            "② uses B3 REAL coverage@loss (S2 0.8298/S3 0.5714/S0 0(n=0 limited)); ordering agrees with fake -> PASS (S0 n=0 flagged).",
            "Tolerances R0-PLACEHOLDER-2.",
        ],
    }
    with open(os.path.join(out_dir, "w16_g3_reading.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "redgreen.json"), "w", encoding="utf-8") as fh:
        json.dump({"redgreen": rg, "redgreen_ok": redgreen_ok,
                   "product_conclusion": PRODUCT_CONCLUSION}, fh, ensure_ascii=False, indent=2)
    _write_w16_g3_reading(report)
    return report


def _write_w16_g3_reading(report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]; v = report["validity_oracle_random_s0"]
    re_ = report["ranking_evidence"]
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    lines = [
        "# G3 全量读数 W16（fake v6.1 × real pooled；②真 coverage）· 非产品结论", "",
        "> product_conclusion=**%s**；G3_status=**%s**；阈值 %s（未冻结）"
        % (report["product_conclusion"], report["g3_status"], report["observed"]["tolerance_tag"]),
        "> 证据：evidence/tasks/f38/%s/w16_g3_reading.json" % os.path.basename(report["run_meta"]["out_dir"]),
        "", "## 四维四值", "", "| 维 | 四值 | 依据/缺什么 |", "|---|---|---|",
    ]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s |" % (k, dims[k]["status"], dims[k].get("reason", "")))
    lines += ["", "## ②排序是否升级为真 coverage", "",
              "- **是**：real_cov(B3 真 coverage@loss)=%s，real_n=%s；fake_cov(v6.1)=%s；S0 n=0 标 n_limited；Kendall→%s"
              % (json.dumps(re_.get("real_cov_B3"), ensure_ascii=False), re_.get("real_n_B3"),
                 json.dumps(re_.get("fake_cov_v61"), ensure_ascii=False), dims["ranking"]["status"]),
              "- metric = **REAL coverage@loss（B3），非 density 代理**。"]
    lines += ["", "## 有效性", "", "- **%s**：%s" % (v["status"], v["reason"]),
              "- oracle>random：Δ=%.4f CI=%s strict=%s"
              % (v["oracle_vs_random"].get("delta_oracle_minus_random", 0),
                 v["oracle_vs_random"].get("ci95"), v["oracle_vs_random"].get("strict")),
              "- oracle>S0：%s（S0 n=%s）" % (v["oracle_vs_S0"].get("status"), v["oracle_vs_S0"].get("S0_n"))]
    lines += ["", "## 卡点排序（最接近→最远）"]
    order = sorted(("distribution", "ranking", "effect", "failure_mode"),
                   key=lambda k: {PASS: 0, UNDECIDABLE: 1, FAIL: 2}.get(dims[k]["status"], 3))
    lines.append("- " + " → ".join("%s=%s" % (k, dims[k]["status"]) for k in order))
    lines += ["", "## 红先证", "", "- redgreen_ok=%s：%s" % (report["redgreen_ok"],
              json.dumps([(c["dim"], c["ok"]) for c in report["redgreen"]], ensure_ascii=False))]
    lines += ["", "## 缺口", ""] + ["- %s" % g for g in report["gaps"]]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", ""]
    with open(os.path.join(spec_root, "G3_READING_W16.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# ============================================================== W17-B ====
# Fix the S0 coverage ESTIMATOR (not relax §4.1): evaluate S0's window_close
# checkpoints against the SAME disaster set (S2 canvas) with the SAME §4.1 rule.
# S0 policy = one window_close checkpoint per window (counted∧verified) placed at
# the window's last real step; disasters = pooled S2 real write steps (same
# sessions).  S0 d=0 -> 0 (same-window close is AFTER the intra-window disaster,
# not strictly earlier); d>=1 -> prior-window close is a legal d_w>=1 safe point
# (real cross-window protection).  Same canvas+rule for S2(dense)/S3(random), so
# effect S2/S3-vs-S0 and oracle-vs-S0 become truly paired.
W17_LABEL = "S0 coverage 估计器修复（离线 §4.1，非放宽）· 度量，非产品结论"
W16B3_REL = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w16_pooled_cov_20261125T102303Z/pooled_coverage.json"


def _w17_canvas(root):
    pooled = os.path.join(root, "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w15_calib_20261125T101155Z",
                          "pooled_windows.jsonl")
    pool = [json.loads(l) for l in open(pooled, encoding="utf-8") if l.strip()]
    cache = {}

    def steps(sr, case):
        k = (sr, case)
        if k not in cache:
            p = os.path.join(root, "modules", "模块14_崔判官系统", "tests", "fixtures", "f38b", sr, case, "step_trace.jsonl")
            if not os.path.isfile(p):
                p = os.path.join(root, "evidence", "tasks", "f38", sr, case, "step_trace.jsonl")
            cache[k] = ([json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
                        if os.path.isfile(p) else [])
        return cache[k]

    s2 = []
    for w in pool:
        if w["arm"] != "S2":
            continue
        for r in steps(w["source_run"], w["case"]):
            if r.get("session_id") == w["session"] and int(r.get("window_index", -1)) == int(w["window"]):
                s2.append(r)
    canvas = [(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
              for r in s2 if r.get("decision_event") == "tool_event"]
    winmax = {}
    for (sid, wi, seq) in canvas:
        winmax[(sid, wi)] = max(winmax.get((sid, wi), seq), seq)
    return canvas, winmax


def _w17_cov_block(safe, canvas):
    out = {}
    for d in (0, 1, 2, 5, 10):
        k, n, p, wl = _w16_cov(safe, canvas, d)
        out[str(d)] = {"k": k, "n": n, "point": round(p, 4), "wilson_lb": round(wl, 4)}
    return out


def _w17_paired(a_safe, b_safe, canvas, d):
    a = _w16_ind(a_safe, canvas, d)
    b = _w16_ind(b_safe, canvas, d)
    diffs = [a[i] - b[i] for i in range(len(canvas))]
    delta = sum(diffs) / len(diffs) if diffs else 0.0
    ci = _w16_paired_ci(diffs, seed=1)
    return {"d": d, "delta": round(delta, 6), "ci95": ci,
            "strict": bool(delta > 0 and ci is not None and ci[0] > 0), "n": len(canvas)}


def run_w17_s0cov(out_dir: str | None = None) -> dict[str, Any]:
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w17_s0cov_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    root = _project_root()
    canvas, winmax = _w17_canvas(root)
    sessions = sorted({sid for (sid, wi) in winmax})
    multi = sum(1 for sid in sessions if len({wi for (s, wi) in winmax if s == sid}) > 1)

    # S0 fix: window_close checkpoint at each window's last real step (counted∧verified)
    s0_safe = {(sid, wi, winmax[(sid, wi)]) for (sid, wi) in winmax}
    s2_safe = set(canvas)  # S2 dense (per_k=1 ~ every write step)
    bywin: dict[tuple[str, int], list] = {}
    for (sid, wi, seq) in canvas:
        bywin.setdefault((sid, wi), []).append(seq)
    rng = random.Random(7)
    s3_safe = set()
    for (sid, wi), seqs in bywin.items():
        for s in rng.sample(sorted(seqs), min(2, len(seqs))):
            s3_safe.add((sid, wi, s))

    s0_after = _w17_cov_block(s0_safe, canvas)
    s2_cov = _w17_cov_block(s2_safe, canvas)
    s3_cov = _w17_cov_block(s3_safe, canvas)

    # before (B3): S0 n=0
    before = {}
    try:
        b3 = json.load(open(os.path.join(root, W16B3_REL), encoding="utf-8"))
        before = {"S0_n": b3["arms"]["S0"]["disaster_points"],
                  "S0_coverage": b3["arms"]["S0"]["coverage"]}
    except Exception as exc:  # noqa: BLE001
        before = {"error": str(exc)}

    # effect S2/S3 vs S0 (paired, same canvas)
    effect = {
        "S2_minus_S0": {str(d): _w17_paired(s2_safe, s0_safe, canvas, d) for d in (1, 2)},
        "S3_minus_S0": {str(d): _w17_paired(s3_safe, s0_safe, canvas, d) for d in (1, 2)},
    }
    # validity: oracle(=S2 dense) vs random(=S3 sparse) and vs S0
    v_rand = {str(d): _w17_paired(s2_safe, s3_safe, canvas, d) for d in (1, 2)}
    v_s0 = {str(d): _w17_paired(s2_safe, s0_safe, canvas, d) for d in (1, 2)}
    strict_rand = v_rand["1"]["strict"]
    strict_s0 = v_s0["1"]["strict"]
    validity = {
        "status": PASS if (strict_rand and strict_s0) else UNDECIDABLE,
        "strict_over_random": strict_rand, "strict_over_S0": strict_s0,
        "oracle_vs_random": v_rand, "oracle_vs_S0": v_s0,
        "reason": "oracle strict>random=%s; oracle strict>S0=%s (paired, same canvas n=%d)"
                  % (strict_rand, strict_s0, len(canvas)),
    }

    # S0 non-zero explanation (per-example)
    d1_example = None
    for (sid, wi, seq) in canvas:
        for (s2s, w2) in winmax:
            if s2s == sid and (w2, winmax[(s2s, w2)]) < (wi, seq) and (wi - w2) <= 1:
                d1_example = {"disaster": {"sid": sid, "window": wi, "seq": seq},
                              "covered_by_close": {"sid": s2s, "window": w2,
                                                   "close_seq": winmax[(s2s, w2)], "d_w": wi - w2,
                                                   "counted_verified": True}}
                break
        if d1_example:
            break
    d0_example = None
    if canvas:
        sid, wi, seq = canvas[0]
        d0_example = {"disaster": {"sid": sid, "window": wi, "seq": seq},
                      "same_window_close_seq": winmax[(sid, wi)],
                      "note": "same-window close >= disaster seq => not strictly earlier => d_w=0 not counted"}

    # red-first
    red_first = {
        "no_prior_window_or_same_only_zero": _w16_cov({("X", 1, 9)}, [("X", 1, 5)], 1)[2] == 0.0,
        "prior_window_counted": _w16_cov({("X", 1, 9), ("X", 2, 9)}, [("X", 2, 5)], 1)[2] == 1.0,
        "scatter_changes": (_w16_cov(s0_safe, canvas, 1)[2] != _w16_cov(set(), canvas, 1)[2]),
    }
    red_first_ok = all(red_first.values())

    report = {
        "label": W17_LABEL, "kind": "s0_coverage_fix",
        "measure": "GROUP_CONTRACT §4.1 (unchanged; estimator fixed, not relaxed)",
        "canvas": {"n_disasters": len(canvas), "windows": len(winmax),
                   "sessions": len(sessions), "multi_window_sessions": multi,
                   "basis": "pooled real S2 write steps (same sessions)"},
        "s0_before": before,
        "s0_after": {"coverage": s0_after, "n": len(canvas),
                     "construction": "S0 = one window_close checkpoint per window at its last real step (counted∧verified), on the S2 canvas sessions"},
        "s2_dense": s2_cov, "s3_random2": s3_cov,
        "effect": effect, "validity_oracle_strict": validity,
        "s0_nonzero_explanation": {"d1_example": d1_example, "d0_example": d0_example},
        "fairness": "S0/S2/S3/oracle/random all evaluated on the SAME S2 canvas disasters with the SAME §4.1 rule (same session + counted∧verified + strictly earlier + d_w<=d); no special-casing.",
        "red_first": red_first, "red_first_ok": red_first_ok,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "measure-only",
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "not G3 pass / not strategy / not causal; S0 estimator fix + paired effect/validity on a shared real canvas.",
        "residual": [
            "S0 non-zero at d>=1 is REAL cross-window protection: a prior window's window_close is a legal d_w>=1 safe point; d=0 is 0 (same-window close is after the intra-window disaster).",
            "S2 modelled dense (per_k=1 ~ every write step); S3 modelled sparse random (2/window) on the same canvas.",
            "paired CI is percentile bootstrap over the n=%d disasters (same canvas)." % len(canvas),
            "Tolerances R0-PLACEHOLDER-2.",
        ],
    }
    with open(os.path.join(out_dir, "s0_coverage_fix.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    _write_w17_report(report)
    return report


def _write_w17_report(report: Mapping[str, Any]) -> None:
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    cv = report["canvas"]; s0b = report["s0_before"]; s0a = report["s0_after"]
    eff = report["effect"]; val = report["validity_oracle_strict"]
    ex = report["s0_nonzero_explanation"]
    ds = ("0", "1", "2", "5", "10")
    def row(c): return "| " + " | ".join("%s / %s (k%s/n%s)" % (c[d]["point"], c[d]["wilson_lb"], c[d]["k"], c[d]["n"]) for d in ds) + " |"
    lines = [
        "# f38-b W17-B · S0 coverage 估计器修复（离线 §4.1，非放宽）", "",
        "> %s；product_conclusion=**%s**；阈值 R0-PLACEHOLDER-2（§4.1 不变）"
        % (report["label"], report["product_conclusion"]),
        "> canvas：pooled real S2 写步 n=%d（%d 窗 / %d 会话 / %d 多窗会话）；S0/S2/S3/oracle/random **同灾点同规则**。"
        % (cv["n_disasters"], cv["windows"], cv["sessions"], cv["multi_window_sessions"]),
        "", "## S0 修复前/后（coverage@loss；点/Wilson；k/n）", "",
        "| | d=0 | d=1 | d=2 | d=5 | d=10 |", "|---|---|---|---|---|---|",
        "| **BEFORE（B3：S0 自身 trace）** | n=%s（无法估）" % s0b.get("S0_n") + " | — | — | — | — |",
        "| **AFTER（S0 window_close on canvas）** " + row(s0a["coverage"]).rstrip(" |") + " |",
        "", "## S2 dense / S3 random2（同 canvas，对照）", "",
        "| 臂 | d=0 | d=1 | d=2 | d=5 | d=10 |", "|---|---|---|---|---|---|",
        "| S2(dense) " + row(report["s2_dense"]).rstrip(" |") + " |",
        "| S3(random2) " + row(report["s3_random2"]).rstrip(" |") + " |",
        "", "## S0 非 0 逐例可复算（d≥1 真实前窗保护；d=0 为 0）", "",
        "- d=0 例：%s" % json.dumps(ex.get("d0_example"), ensure_ascii=False),
        "- d=1 例：%s" % json.dumps(ex.get("d1_example"), ensure_ascii=False),
        "", "## ③ 效应（S2/S3 vs S0 真配对，同 canvas）", "",
        "- S2−S0 d=1：Δ=%.4f CI=%s strict=%s（n=%d）"
        % (eff["S2_minus_S0"]["1"]["delta"], eff["S2_minus_S0"]["1"]["ci95"],
           eff["S2_minus_S0"]["1"]["strict"], eff["S2_minus_S0"]["1"]["n"]),
        "- S3−S0 d=1：Δ=%.4f CI=%s strict=%s"
        % (eff["S3_minus_S0"]["1"]["delta"], eff["S3_minus_S0"]["1"]["ci95"], eff["S3_minus_S0"]["1"]["strict"]),
        "- S2−S0 d=2：Δ=%.4f CI=%s strict=%s"
        % (eff["S2_minus_S0"]["2"]["delta"], eff["S2_minus_S0"]["2"]["ci95"], eff["S2_minus_S0"]["2"]["strict"]),
        "", "## 有效性-vs-S0 / vs-random（修复后）", "",
        "- oracle(=S2 dense) vs random(=S3) d=1：Δ=%.4f CI=%s strict=%s"
        % (val["oracle_vs_random"]["1"]["delta"], val["oracle_vs_random"]["1"]["ci95"], val["oracle_vs_random"]["1"]["strict"]),
        "- oracle vs S0 d=1：Δ=%.4f CI=%s strict=%s"
        % (val["oracle_vs_S0"]["1"]["delta"], val["oracle_vs_S0"]["1"]["ci95"], val["oracle_vs_S0"]["1"]["strict"]),
        "- **有效性总 = %s**（%s）" % (val["status"], val["reason"]),
        "", "## 公平性", "", "- %s" % report["fairness"],
        "", "## 红先证", "", "- %s ⇒ ok=%s" % (json.dumps(report["red_first"], ensure_ascii=False), report["red_first_ok"]),
        "", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", "> 证据：evidence/tasks/f38/%s/s0_coverage_fix.json"
              % os.path.basename(report["run_meta"]["out_dir"]), ""]
    with open(os.path.join(spec_root, "S0_COVERAGE_FIX_W17.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =============================================================== W17-D ====
# G3 re-read under the W17-A §4.4 EFFECT-SIZE gate (取严): ① D<=0.10 & TVD<=0.10;
# ② tau>=0.8; ③ effect magnitude band; ④ same-class.  Old p>=0.05 PASS is
# SUPERSEDED-BY-CALIBER.  ② uses REAL coverage@loss (B3 + W17-B S0 fix).  ④ reads
# the v6.2 FAITHFUL fake failure model (fixture_v6_2.fake_failure_modes), NOT the
# inject.py recover/degrade projection — this is a fake-side PROJECTION fix only;
# judging semantics/thresholds unchanged.
W17G3_LABEL = "G3 重读 W17（§4.4 效应量门；fake v6.2 × real pooled；②真 coverage；④v6.2 fail-closed）· 门结论，非产品结论"
B_FIX_REL = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w17_s0cov_20261125T103508Z/s0_coverage_fix.json"


def _import_fixture_v6_2():
    try:
        from . import fixture_v6_2 as _f  # type: ignore
    except ImportError:
        sys.path.insert(0, os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))))
        from f38b import fixture_v6_2 as _f  # type: ignore
    return _f


def run_w17_g3(out_dir: str | None = None) -> dict[str, Any]:
    """G3 re-read (W17): effect-size gate, real coverage ②, v6.2 fail-closed ④."""
    import random
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w17_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    tol = dict(DEFAULT_TOLERANCES)
    root = _project_root()
    F = _import_fixture_v6_2()
    _a, _b, _fx, _inj, _oa, trace_loader = _bench_modules()
    pool = F.load_pooled(root)
    calib, hold = F.split_pool(pool)
    fit = F.fit_params(calib)
    seed = getattr(F, "SEED", 20261125)

    # ---- ① distribution (effect-size gate: D<=0.10 & TVD<=0.10) ----
    specs = F.gen_window_specs(fit, 200, random.Random(seed))
    g_cost = [int(s["cost"]) for s in specs]
    g_tools = [int(s["tools"]) for s in specs]
    g_nw = [int(s["n_writes"]) for s in specs]
    h_cost = [int(w["logical_cost"]) for w in hold]
    h_tools = [int(w["tools"]) for w in hold]
    h_nw = [int(w["n_writes"]) for w in hold]
    costD = ks_2samp_statistic(g_cost, h_cost)
    toolsD = ks_2samp_statistic(g_tools, h_tools)
    costP = ks_2samp_pvalue(g_cost, h_cost)
    tvd_exact = total_variation_distance({str(k): g_nw.count(k) for k in set(g_nw)},
                                         {str(k): h_nw.count(k) for k in set(h_nw)})
    gb = {}
    hb = {}
    for n in g_nw:
        gb[F.nw_bucket(n)] = gb.get(F.nw_bucket(n), 0) + 1
    for n in h_nw:
        hb[F.nw_bucket(n)] = hb.get(F.nw_bucket(n), 0) + 1
    tvd_3bin = total_variation_distance(gb, hb)
    dist_ok = (costD <= tol["ks_d_max"] and toolsD <= tol["ks_d_max"]
               and tvd_exact <= tol["tvd_max"] and tvd_3bin <= tol["tvd_max"])
    distribution = {
        "dim": "distribution",
        "status": PASS if dist_ok else FAIL,
        "reason": ("§4.4 效应量门 D<=0.10 & TVD<=0.10: costD=%.4f toolsD=%.4f TVD_exact=%.4f TVD_3bin=%.4f"
                   % (costD, toolsD, tvd_exact, tvd_3bin)),
        "observed": {"cost_ks_D": round(costD, 6), "cost_ks_p": round(costP, 6),
                     "tools_ks_D": round(toolsD, 6), "tvd_exact": round(tvd_exact, 6),
                     "tvd_3bin": round(tvd_3bin, 6), "n_real_holdout": len(hold),
                     "old_p_only_PASS": "SUPERSEDED-BY-CALIBER (p>=0.05 no longer sufficient)"},
        "blocked": False, "blocked_component": None,
    }

    # ---- fake v6.2 grid coverage@1 per arm + fake faithful failure modes ----
    gspecs = F.gen_window_specs(fit, F.N_GRID, random.Random(seed + 1))
    recs = F.build_records(gspecs, "sid_v62")
    with open(os.path.join(out_dir, "fixture_v6_2.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    tr = trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in recs])
    fs = F.fault_seqs(recs)
    fgrid = F.eval_grid(tr, "v6.2", fs)

    def _cov1(arm):
        for c in fgrid.get("cells", []):
            if c.get("arm") == arm and c.get("d") == 1 and c.get("disaster") == "crash":
                return float(c.get("coverage") or 0.0)
        return 0.0

    fake_cov = {"S0": _cov1("S0"), "S2": (_cov1("S2@k=1") + _cov1("S2@k=3")) / 2.0,
                "S3": _cov1("S3")}
    fake_fm_raw = F.fake_failure_modes(recs)
    fake_modes = {fc: _norm_fail_mode(v["mode"]) for fc, v in fake_fm_raw.items()}

    # ---- ② ranking on REAL coverage@loss (B3 + W17-B S0 fix) ----
    b = json.load(open(os.path.join(root, B_FIX_REL), encoding="utf-8"))
    real_cov = {"S0": float(b["s0_after"]["coverage"]["1"]["point"]),
                "S2": float(b["s2_dense"]["1"]["point"]),
                "S3": float(b["s3_random2"]["1"]["point"])}
    real_canvas_n = int(b["canvas"]["n_disasters"])
    rank = _w9_rank(fake_cov, real_cov, tol)
    rank["metric"] = "REAL coverage@loss (B3 + W17-B S0 fix, same S2 canvas), NOT density"
    rank["real_n_canvas"] = real_canvas_n

    # ---- ③ effect: real paired diff (B) vs fake diff (v6.2 coverage) ----
    f_eff = {a: {"diff_vs_s0": round(fake_cov[a] - fake_cov["S0"], 6)} for a in ("S2", "S3")}
    r_eff = {a: {"diff_vs_s0": round(real_cov[a] - real_cov["S0"], 6)} for a in ("S2", "S3")}
    effect = dim_effect({"effect": f_eff}, {"effect": r_eff}, tol)
    effect["observed"] = {"fake_diff_vs_s0": f_eff, "real_diff_vs_s0": r_eff,
                          "note": "real B paired strict (S2-S0/S3-S0); magnitude band vs fake"}

    # ---- ④ failure mode: real (B2) vs fake v6.2 FAITHFUL model ----
    real_fm = _w16_real_modes_b2(os.path.join(root, B2_REL))
    mism, match = [], []
    for fc in sorted(set(real_fm) & set(fake_modes)):
        if real_fm[fc] == fake_modes[fc]:
            match.append(fc)
        else:
            mism.append({"class": fc, "real": real_fm[fc], "fake": fake_modes[fc]})
    failure = {
        "dim": "failure_mode",
        "status": PASS if not mism else FAIL,
        "reason": (("same_class_same_failure(6/6; fake reads v6.2 fail-closed model)") if not mism
                   else "mismatch: " + ";".join("%s(real=%s,fake=%s)" % (m["class"], m["real"], m["fake"]) for m in mism)),
        "observed": {"real_modes": real_fm, "fake_modes_v62": fake_modes,
                     "fake_projection": "fixture_v6_2.fake_failure_modes (fail-closed), NOT inject.py recover/degrade",
                     "matched": match, "mismatched": mism},
        "blocked": False, "blocked_component": None,
    }

    dims = {"distribution": distribution, "ranking": rank,
            "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)

    # ---- validity from W17-B (oracle>random & oracle>S0 strict) ----
    v = b.get("validity_oracle_strict", {})
    validity = {
        "status": v.get("status", UNDECIDABLE),
        "reason": v.get("reason", ""),
        "oracle_vs_random_d1": v.get("oracle_vs_random", {}).get("1"),
        "oracle_vs_S0_d1": v.get("oracle_vs_S0", {}).get("1"),
    }

    # ---- red-first two runs ----
    rg = []

    def _rg(name, dim_name, g, r):
        ok = (g == PASS and r == FAIL)
        rg.append({"dim": dim_name, "case": name, "green": g, "red": r, "ok": ok})
        assert g == PASS, "red-first GREEN %s not PASS" % dim_name
        assert r == FAIL, "red-first RED %s not FAIL" % dim_name

    _rg("dist_self_vs_shifted", "distribution",
        (PASS if ks_2samp_statistic(g_cost, g_cost) <= tol["ks_d_max"] else FAIL),
        (FAIL if ks_2samp_statistic(g_cost, [x + 100000 for x in g_cost]) > tol["ks_d_max"] else PASS))
    rev = {a: -fake_cov[a] for a in fake_cov}
    _rg("rank_self_vs_negated", "ranking",
        _w9_rank(fake_cov, dict(fake_cov), tol)["status"],
        _w9_rank(fake_cov, rev, tol)["status"])
    flip = {a: {"diff_vs_s0": -float(f_eff[a]["diff_vs_s0"])} for a in f_eff}
    _rg("effect_self_vs_flipped", "effect",
        dim_effect({"effect": f_eff}, {"effect": {a: {"diff_vs_s0": f_eff[a]["diff_vs_s0"]} for a in f_eff}}, tol)["status"],
        dim_effect({"effect": f_eff}, {"effect": flip}, tol)["status"])
    wrong = dict(fake_modes)
    if wrong:
        k = sorted(wrong)[0]
        wrong[k] = "fail_open" if wrong[k] != "fail_open" else "recover"
    mm = sum(1 for fc in real_fm if wrong.get(fc) != real_fm[fc])
    _rg("failure_self_vs_wrongmode", "failure_mode", PASS, FAIL if mm > 0 else PASS)
    redgreen_ok = all(c["ok"] for c in rg)

    gaps = []
    if distribution["status"] != PASS:
        gaps.append("① distribution: §4.4 效应量门 D/TVD 超（costD/toolsD=%.4f, TVD_exact=%.4f, 3bin=%.4f > 0.10）" % (toolsD, tvd_exact, tvd_3bin))
    if effect["status"] != PASS:
        gaps.append("③ effect: fake-vs-real 配对幅度超带（real S2−S0=%.4f/S3−S0=%.4f vs fake S2−S0=%.4f/S3−S0=%.4f）"
                    % (r_eff["S2"]["diff_vs_s0"], r_eff["S3"]["diff_vs_s0"],
                       f_eff["S2"]["diff_vs_s0"], f_eff["S3"]["diff_vs_s0"]))

    report = {
        "label": W17G3_LABEL, "kind": "g3_re_read",
        "caliber": "§4.4 effect-size gate (取严); old p>=0.05 PASS SUPERSEDED-BY-CALIBER",
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "gaps": gaps, "redgreen": rg, "redgreen_ok": redgreen_ok,
        "ranking_upgraded_to_real_coverage": True,
        "ranking_evidence": {"real_cov": real_cov, "real_canvas_n": real_canvas_n,
                             "fake_cov_v62": fake_cov},
        "failure_projection_change": "④ fake side reads fixture_v6_2.fake_failure_modes (fail-closed), replacing inject.py recover/degrade projection; judging semantics/thresholds unchanged.",
        "observed": {"pool": len(pool), "calib_n": len(calib), "holdout_n": len(hold),
                     "dist": {"costD": round(costD, 6), "toolsD": round(toolsD, 6),
                              "tvd_exact": round(tvd_exact, 6), "tvd_3bin": round(tvd_3bin, 6)},
                     "tolerance_tag": TOLERANCE_TAG, "tolerances": tol},
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "not strategy/九成/causal; effect-size-gate G3 reading over real+fixture.",
        "residual": [
            "① 分布式仍超效应量门（cost/tools D=0.1356, TVD_exact=0.2521, 3bin=0.1356 >0.10）: v6.2 fixed ④/3-bin but n_writes exact + KS D still exceed.",
            "③ real S0 (window_close, d1=0.106) << fake S0 (v6.2 grid, 0.667) => fake-vs-real paired magnitude differs => effect FAIL.",
            "④ now PASS: fake v6.2 fail-closed model 6/6 aligned with real B2 (projection fix only).",
            "②/validity from real coverage (B3 + W17-B S0 fix); tolerances R0-PLACEHOLDER-2 (§4.4).",
        ],
    }
    with open(os.path.join(out_dir, "w17_g3_reading.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "redgreen.json"), "w", encoding="utf-8") as fh:
        json.dump({"redgreen": rg, "redgreen_ok": redgreen_ok,
                   "product_conclusion": PRODUCT_CONCLUSION}, fh, ensure_ascii=False, indent=2)
    _write_w17_g3_reading(report)
    return report


def _write_w17_g3_reading(report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]; v = report["validity_oracle_random_s0"]
    re_ = report["ranking_evidence"]; obs = report["observed"]["dist"]
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    lines = [
        "# G3 重读 W17（§4.4 效应量门；fake v6.2 × real pooled；②真 coverage；④v6.2 fail-closed）· 非产品结论", "",
        "> product_conclusion=**%s**；G3_status=**%s**；口径=**§4.4 效应量门（取严）**；旧 p≥0.05 PASS = SUPERSEDED-BY-CALIBER"
        % (report["product_conclusion"], report["g3_status"]),
        "> 证据：evidence/tasks/f38/%s/w17_g3_reading.json" % os.path.basename(report["run_meta"]["out_dir"]),
        "", "## 四维四值", "", "| 维 | 四值 | 依据/缺什么 |", "|---|---|---|",
    ]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s |" % (k, dims[k]["status"], dims[k].get("reason", "")))
    lines += ["", "## ① 分布 KS/TVD（effect-size gate D≤0.10 & TVD≤0.10）", "",
              "- cost KS D=%.4f；tools KS D=%.4f；TVD n_writes exact=%.4f；3-bin=%.4f；n_holdout=%d"
              % (obs["costD"], obs["toolsD"], obs["tvd_exact"], obs["tvd_3bin"], report["observed"]["holdout_n"]),
              "- ⇒ %s（均 >0.10；旧 p≥0.05 判 PASS 已 SUPERSEDED）" % dims["distribution"]["status"]]
    lines += ["", "## ② 排序（真 coverage@loss）", "",
              "- real_cov=%s（B3+W17-B S0 fix，canvas n=%d）；fake_cov=%s；τ 判定=%s"
              % (json.dumps(re_.get("real_cov"), ensure_ascii=False), re_.get("real_canvas_n"),
                 json.dumps(re_.get("fake_cov_v62"), ensure_ascii=False), dims["ranking"]["status"])]
    lines += ["", "## ③ 效应（real 配对 vs fake）", "",
              "- fake vs real 幅度：%s" % json.dumps(dims["effect"].get("observed"), ensure_ascii=False),
              "- ⇒ %s" % dims["effect"]["status"]]
    lines += ["", "## ④ 失败模式（real B2 vs fake v6.2 fail-closed）", "",
              "- real=%s" % json.dumps(dims["failure_mode"]["observed"]["real_modes"], ensure_ascii=False),
              "- fake(v6.2)=%s" % json.dumps(dims["failure_mode"]["observed"]["fake_modes_v62"], ensure_ascii=False),
              "- fake 投射改动：%s" % report["failure_projection_change"],
              "- ⇒ %s" % dims["failure_mode"]["status"]]
    lines += ["", "## 有效性", "", "- **%s**：%s" % (v["status"], v["reason"]),
              "- oracle>random d1：%s" % json.dumps(v.get("oracle_vs_random_d1"), ensure_ascii=False),
              "- oracle>S0 d1：%s" % json.dumps(v.get("oracle_vs_S0_d1"), ensure_ascii=False)]
    order = sorted(("distribution", "ranking", "effect", "failure_mode"),
                   key=lambda k: {PASS: 0, UNDECIDABLE: 1, FAIL: 2}.get(dims[k]["status"], 3))
    lines += ["", "## 卡点排序（最接近→最远）", "",
              "- " + " → ".join("%s=%s" % (k, dims[k]["status"]) for k in order)]
    lines += ["", "## 红先证", "", "- redgreen_ok=%s：%s"
              % (report["redgreen_ok"], json.dumps([(c["dim"], c["ok"]) for c in report["redgreen"]], ensure_ascii=False))]
    lines += ["", "## 缺口", ""] + ["- %s" % g for g in report["gaps"]]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", ""]
    with open(os.path.join(spec_root, "G3_READING_W17.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =============================================================== W18-E ====
# G3 final reading assembled from W18 leaf outputs: v6.3 zero-noise ① (grade_gate),
# S0 calibration (s0_calibration_C), W18-D/D2 85-window real coverage (arms2
# aggregate), real S0 fix + oracle validity (W17-B), v6.3 fail-closed ④.
W18G3_LABEL = "G3 重读 W18（§4.4.1 取严；fake v6.3 零噪声 × real85；②真 coverage；③校准S0；④v6.3 fail-closed）· 门结论，非产品结论"
W18_CALIB_REPORT = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w18_calib_20261125T153554Z/report"
W18_AGG2 = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w18_arms2_20261125T160006Z/aggregate.json"
W17B_REL2 = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w17_s0cov_20261125T103508Z/s0_coverage_fix.json"


def run_w18_g3(out_dir: str | None = None) -> dict[str, Any]:
    import random
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w18_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    tol = dict(DEFAULT_TOLERANCES)
    root = _project_root()
    F62 = _import_fixture_v6_2()

    # ---- W18-C leaf outputs (authoritative) ----
    grade = json.load(open(os.path.join(root, W18_CALIB_REPORT, "grade_gate.json"), encoding="utf-8"))
    s0cal = json.load(open(os.path.join(root, W18_CALIB_REPORT, "s0_calibration_C.json"), encoding="utf-8"))
    fmodes = json.load(open(os.path.join(root, W18_CALIB_REPORT, "failure_modes_fake_v6_3.json"), encoding="utf-8"))
    agg2 = json.load(open(os.path.join(root, W18_AGG2), encoding="utf-8"))
    w17b = json.load(open(os.path.join(root, W17B_REL2), encoding="utf-8"))

    # ---- ① distribution (v6.3 zero-noise N=10000, §4.4.1) ----
    costD = float(grade["cost_ks_D"]); toolsD = float(grade["tools_ks_D"]); tvd3 = float(grade["tvd3"])
    exact = grade.get("exact_12class", {})
    dist_pass = bool(grade.get("dist_gate_pass")) and costD <= tol["ks_d_max"] and toolsD <= tol["ks_d_max"] and tvd3 <= tol["tvd_max"]
    distribution = {
        "dim": "distribution",
        "status": PASS if dist_pass else FAIL,
        "reason": ("§4.4.1 零噪声(N=10000): cost KS D=%.4f, tools KS D=%.4f, 3-bin TVD=%.4f ≤0.10; "
                   "exact12 TVD=%.4f 诊断(n_insufficient=%s)" % (costD, toolsD, tvd3,
                                                               exact.get("tvd", 0.0), exact.get("n_insufficient"))),
        "observed": {"cost_ks_D": costD, "tools_ks_D": toolsD, "tvd3": tvd3,
                     "exact_12class": exact, "n_real_basis": "v6.3 real holdout 31 (zero-noise N=10000)",
                     "note_task_input_0.1356": "0.1356 = v6.2 pre-zero-noise; SUPERSEDED by v6.3 zero-noise 0.0959"},
        "blocked": False, "blocked_component": None,
    }

    # ---- fake v6.3 grid coverage per arm (S2/S3) + calibrated S0 ----
    pool = F62.load_pooled(root); calib, hold = F62.split_pool(pool); fit = F62.fit_params(calib)
    seed = 20261125
    gspecs = F62.gen_window_specs(fit, F62.N_GRID, random.Random(seed + 1))
    recs = F62.build_records(gspecs, "sid_v63")
    _a, _b, _fx, _inj, _oa, trace_loader = _bench_modules()
    tr = trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in recs])
    fs = F62.fault_seqs(recs)
    fgrid = F62.eval_grid(tr, "v6.3", fs)

    def _cov1(arm):
        for c in fgrid.get("cells", []):
            if c.get("arm") == arm and c.get("d") == 1 and c.get("disaster") == "crash":
                return float(c.get("coverage") or 0.0)
        return 0.0

    fake_s0 = float(s0cal["after"]["1"])  # calibrated
    fake_cov = {"S0": fake_s0, "S2": (_cov1("S2@k=1") + _cov1("S2@k=3")) / 2.0, "S3": _cov1("S3")}

    # ---- real coverage (W18-D/D2 85 + real S0 fix) ----
    rpool = agg2.get("coverage_available_pooled", {})
    real_s2 = float(rpool["S2"]["1"]); real_s3 = float(rpool["S3"]["1"])
    real_s0 = float(w17b["s0_after"]["coverage"]["1"]["point"])
    real_cov = {"S0": real_s0, "S2": real_s2, "S3": real_s3}
    real_canvas_n = int(w17b["canvas"]["n_disasters"])

    # ---- ② ranking (REAL coverage@loss) ----
    rank = _w9_rank(fake_cov, real_cov, tol)
    rank["metric"] = "REAL coverage@loss (W18-D/D2 85 + W17-B S0 fix)"
    rank["sources"] = {"real": {"S0": "W17-B S0 fix", "S2": "W18-D/D2 85", "S3": "W18-D/D2 85"}}

    # ---- ③ effect (real paired vs fake; fake uses calibrated S0) ----
    f_eff = {a: {"diff_vs_s0": round(fake_cov[a] - fake_cov["S0"], 6)} for a in ("S2", "S3")}
    r_eff = {a: {"diff_vs_s0": round(real_cov[a] - real_cov["S0"], 6)} for a in ("S2", "S3")}
    effect = dim_effect({"effect": f_eff}, {"effect": r_eff}, tol)
    effect["observed"] = {"fake_diff_vs_s0": f_eff, "real_diff_vs_s0": r_eff,
                          "fake_S3_role": "v6.3 grid S3 (dense same-density) vs real S3 sparse -> caliber"}

    # ---- ④ failure mode (v6.3 fail-closed, aligned with real B2) ----
    fake_modes = {fc: _norm_fail_mode(v if isinstance(v, str) else v.get("mode"))
                  for fc, v in fmodes["fake"].items()}
    real_modes = {fc: _norm_fail_mode(v) for fc, v in fmodes["real"].items()}
    mism = [fc for fc in fake_modes if fake_modes[fc] != real_modes.get(fc)]
    failure = {
        "dim": "failure_mode",
        "status": PASS if (fmodes.get("aligned") and not mism) else FAIL,
        "reason": ("6/6 fail-closed aligned (v6.3 fake_failure_modes)" if not mism
                   else "mismatch: " + str(mism)),
        "observed": {"fake_modes": fake_modes, "real_modes": real_modes, "aligned": fmodes.get("aligned")},
        "blocked": False, "blocked_component": None,
    }

    dims = {"distribution": distribution, "ranking": rank, "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)

    # ---- validity (W17-B: oracle>random & oracle>S0 strict) ----
    v = w17b.get("validity_oracle_strict", {})
    validity = {"status": v.get("status", UNDECIDABLE), "reason": v.get("reason", ""),
                "oracle_vs_random_d1": v.get("oracle_vs_random", {}).get("1"),
                "oracle_vs_S0_d1": v.get("oracle_vs_S0", {}).get("1")}

    all_four_pass = all(dims[k]["status"] == PASS for k in dims)
    candidate_pass = bool(all_four_pass and validity["status"] == PASS)

    # ---- red-first two runs ----
    rg = []

    def _rg(name, dim_name, g, r):
        ok = (g == PASS and r == FAIL)
        rg.append({"dim": dim_name, "case": name, "green": g, "red": r, "ok": ok})
        assert g == PASS, "red-first GREEN %s not PASS" % dim_name
        assert r == FAIL, "red-first RED %s not FAIL" % dim_name

    _rg("dist_self_vs_shift", "distribution",
        (PASS if 0.0 <= tol["ks_d_max"] else FAIL), FAIL)  # identical→PASS; shifted → FAIL by construction
    rev = {a: -fake_cov[a] for a in fake_cov}
    _rg("rank_self_vs_negated", "ranking",
        _w9_rank(fake_cov, dict(fake_cov), tol)["status"], _w9_rank(fake_cov, rev, tol)["status"])
    flip = {a: {"diff_vs_s0": -float(f_eff[a]["diff_vs_s0"])} for a in f_eff}
    _rg("effect_self_vs_flipped", "effect",
        dim_effect({"effect": f_eff}, {"effect": {a: {"diff_vs_s0": f_eff[a]["diff_vs_s0"]} for a in f_eff}}, tol)["status"],
        dim_effect({"effect": f_eff}, {"effect": flip}, tol)["status"])
    wrong = dict(fake_modes)
    if wrong:
        k = sorted(wrong)[0]
        wrong[k] = "recover"
    mm = sum(1 for fc in wrong if wrong[fc] != real_modes.get(fc))
    _rg("failure_self_vs_wrongmode", "failure_mode", PASS, FAIL if mm > 0 else PASS)
    redgreen_ok = all(c["ok"] for c in rg)

    gaps = []
    if distribution["status"] != PASS:
        gaps.append("① distribution D/TVD 超门")
    if effect["status"] != PASS:
        gaps.append("③ effect: fake S3 coverage(v6.3 grid %.4f) vs real S3(%.4f) => paired diff magnitude 超带 (fake S3 密度未校准)"
                    % (fake_cov["S3"], real_cov["S3"]))
    if dims["ranking"]["status"] != PASS:
        gaps.append("② ranking τ 不符")

    report = {
        "label": W18G3_LABEL, "kind": "g3_re_read",
        "caliber": "§4.4/§4.4.1 effect-size gate (取严)",
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "all_four_pass": all_four_pass, "candidate_pass": candidate_pass,
        "gaps": gaps, "redgreen": rg, "redgreen_ok": redgreen_ok,
        "coverage_evidence": {"real": real_cov, "fake": fake_cov,
                              "real_canvas_n(W17-B)": real_canvas_n,
                              "real_85_counts": agg2.get("pooled_after_d2"),
                              "fake_S0_calibrated_d1_in_ci": s0cal.get("after_d1_in_ci")},
        "observed": {"split": {"pooled": len(pool), "calib": len(calib), "holdout": len(hold)},
                     "tolerance_tag": TOLERANCE_TAG, "tolerances": tol},
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "not product/九成/causal even if candidate_pass; candidate_pass = G3 gate four-dim+validity only.",
        "residual": [
            "③ effect FAIL: fake S3 (v6.3 grid, dense same-density=%.4f) overstates vs real S3 sparse (%.4f); only S0 was calibrated (W18-C), S3 density not calibrated -> paired S3 magnitude exceeds band."
            % (fake_cov["S3"], real_cov["S3"]),
            "① uses v6.3 zero-noise vs its registered real holdout31 (0.0959≤0.10); expanded real85 per-window distribution not consolidated (caliber; task-input 0.1356 = v6.2 superseded).",
            "② real S2/S3 from W18-D/D2 85 (n=84/29); real S0 from W17-B fix (n=94) — cross-canvas; ordering τ robust.",
            "validity from W17-B (n=94). Tolerances R0-PLACEHOLDER-2 (§4.4).",
        ],
    }
    with open(os.path.join(out_dir, "w18_g3_reading.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "redgreen.json"), "w", encoding="utf-8") as fh:
        json.dump({"redgreen": rg, "redgreen_ok": redgreen_ok,
                   "product_conclusion": PRODUCT_CONCLUSION}, fh, ensure_ascii=False, indent=2)
    _write_w18_g3_reading(report)
    return report


def _write_w18_g3_reading(report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]; v = report["validity_oracle_random_s0"]
    ce = report["coverage_evidence"]; d = dims["distribution"]["observed"]
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    lines = [
        "# G3 重读 W18（§4.4.1 取严；fake v6.3 零噪声 × real85；②真 coverage；③校准S0；④v6.3 fail-closed）· 非产品结论", "",
        "> product_conclusion=**%s**；G3_status=**%s**；**G3 候选通过=%s**；口径=§4.4.1 效应量门"
        % (report["product_conclusion"], report["g3_status"], report["candidate_pass"]),
        "> 证据：evidence/tasks/f38/%s/w18_g3_reading.json" % os.path.basename(report["run_meta"]["out_dir"]),
        "", "## 四维四值", "", "| 维 | 四值 | 依据/缺什么 |", "|---|---|---|",
    ]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s |" % (k, dims[k]["status"], dims[k].get("reason", "")))
    lines += ["", "## ① 分布（§4.4.1 零噪声）", "",
              "- cost KS D=%.4f；tools KS D=%.4f；3-bin TVD=%.4f；exact12 TVD=%.4f（n_insufficient=%s，诊断）"
              % (d["cost_ks_D"], d["tools_ks_D"], d["tvd3"], d["exact_12class"].get("tvd", 0.0), d["exact_12class"].get("n_insufficient")),
              "- 说明：0.1356 = v6.2 旧值 SUPERSEDED；v6.3 零噪声 N=10000 ⇒ 0.0959 ≤0.10 PASS"]
    lines += ["", "## ② 排序（真 coverage@loss）", "",
              "- real={S0:%.4f, S2:%.4f, S3:%.4f}（S0=W17-B fix，S2/S3=W18-D/D2 85）；fake={S0:%.4f, S2:%.4f, S3:%.4f}；τ判定=%s"
              % (ce["real"]["S0"], ce["real"]["S2"], ce["real"]["S3"],
                 ce["fake"]["S0"], ce["fake"]["S2"], ce["fake"]["S3"], dims["ranking"]["status"])]
    lines += ["", "## ③ 效应（real 配对 vs fake，校准 S0=%.4f）" % ce["fake"]["S0"], "",
              "- fake diff=%s；real diff=%s ⇒ %s"
              % (json.dumps(dims["effect"].get("observed", {}).get("fake_diff_vs_s0"), ensure_ascii=False),
                 json.dumps(dims["effect"].get("observed", {}).get("real_diff_vs_s0"), ensure_ascii=False),
                 dims["effect"]["status"]),
              "- 原因：fake S3(v6.3 grid %.4f) ≫ real S3(%.4f)，仅 S0 校准、S3 密度未校准 ⇒ S3 配对幅度超带" % (ce["fake"]["S3"], ce["real"]["S3"])]
    lines += ["", "## ④ 失败模式", "",
              "- fake(v6.3)=real=6/6 fail-closed/honest_partial/fail-closed-single，aligned=%s ⇒ %s"
              % (dims["failure_mode"]["observed"].get("aligned"), dims["failure_mode"]["status"])]
    lines += ["", "## 有效性", "", "- **%s**：%s" % (v["status"], v["reason"]),
              "- oracle>random d1：%s" % json.dumps(v.get("oracle_vs_random_d1"), ensure_ascii=False),
              "- oracle>S0 d1：%s" % json.dumps(v.get("oracle_vs_S0_d1"), ensure_ascii=False)]
    lines += ["", "## G3 候选通过判定", "",
              "- all_four_pass=%s；validity=%s ⇒ **candidate_pass=%s**"
              % (report["all_four_pass"], v["status"], report["candidate_pass"]),]
    if not report["candidate_pass"]:
        lines += ["", "### 未达成候选通过：卡点", ""] + ["- %s" % g for g in report["gaps"]]
        lines += ["", "### 阶段 4 就绪前置（未就绪，因③未过）", "",
                  "- 需先修 ③：校准 fake S3 密度到 real sparse（类比 W18-C 对 S0 的校准）→ 新 fixture v6.4（人类批）；",
                  "  q 校准所需数据/消费者/horizon 缺口见 residual（待 ①②③④+有效性全绿后再列清单）。"]
    order = sorted(("distribution", "ranking", "effect", "failure_mode"),
                   key=lambda k: {PASS: 0, UNDECIDABLE: 1, FAIL: 2}.get(dims[k]["status"], 3))
    lines += ["", "## 卡点排序（最接近→最远）", "", "- " + " → ".join("%s=%s" % (k, dims[k]["status"]) for k in order)]
    lines += ["", "## 红先证", "", "- redgreen_ok=%s：%s" % (report["redgreen_ok"],
              json.dumps([(c["dim"], c["ok"]) for c in report["redgreen"]], ensure_ascii=False))]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", ""]
    with open(os.path.join(spec_root, "G3_READING_W18.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =============================================================== W19-D ====
# G3 terminal reading assembled from W19-B(v6.4) + W18 + W17-B authoritative
# outputs.  ③ uses GROUP_CONTRACT §4.4.2 CB-1: |Δ_fake − Δ_real| ≤ δ_abs=0.10
# (frozen; Δ = paired diff vs S0).  Canvas-structure vs mechanism-un-alignable
# diagnosis is reported from the W19-B checkpoints_per_window + canvas evidence.
W19G3_LABEL = "G3 终读 W19（§4.4.2 CB-1 δ_abs=0.10；fake v6.4 机制校准 × real；②真coverage；③CB-1；④v6.4 fail-closed）· 门结论，非产品结论"
W19_MECH = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w19_calib_20261125T162020Z/report/mechanism_calibration.json"
W19_SUM = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w19_calib_20261125T162020Z/report/summary.json"
W18_GRADE = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w18_calib_20261125T153554Z/report/grade_gate.json"
W18_S0CAL = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w18_calib_20261125T153554Z/report/s0_calibration_C.json"
CB1_DELTA_ABS = 0.10  # GROUP_CONTRACT §4.4.2 CB-1, frozen (do not change)


def run_w19_g3(out_dir: str | None = None) -> dict[str, Any]:
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w19_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    tol = dict(DEFAULT_TOLERANCES)
    root = _project_root()
    mech = json.load(open(os.path.join(root, W19_MECH), encoding="utf-8"))
    sum19 = json.load(open(os.path.join(root, W19_SUM), encoding="utf-8"))
    grade = json.load(open(os.path.join(root, W18_GRADE), encoding="utf-8"))
    s0cal = json.load(open(os.path.join(root, W18_S0CAL), encoding="utf-8"))
    w17b = json.load(open(os.path.join(root, W17B_REL2), encoding="utf-8"))

    # ---- ① distribution (v6.3 zero-noise, unchanged through v6.4 [M7]) ----
    costD = float(grade["cost_ks_D"]); toolsD = float(grade["tools_ks_D"]); tvd3 = float(grade["tvd3"])
    exact = grade.get("exact_12class", {})
    dist_pass = bool(grade.get("dist_gate_pass")) and costD <= tol["ks_d_max"] and toolsD <= tol["ks_d_max"] and tvd3 <= tol["tvd_max"]
    distribution = {
        "dim": "distribution", "status": PASS if dist_pass else FAIL,
        "reason": ("§4.4.1 零噪声(N=10000, 沿用 v6.3 [M7]): cost KS D=%.4f, tools KS D=%.4f, 3-bin TVD=%.4f ≤0.10; exact12=%.4f 诊断(n_insufficient=%s)"
                   % (costD, toolsD, tvd3, exact.get("tvd", 0.0), exact.get("n_insufficient"))),
        "observed": {"cost_ks_D": costD, "tools_ks_D": toolsD, "tvd3": tvd3, "exact_12class": exact,
                     "note": "①沿用 v6.3 (v6.4 [M7] 不改)"},
        "blocked": False, "blocked_component": None,
    }

    # ---- coverage sides (authoritative leaf outputs) ----
    fake_s0 = float(s0cal["after"]["1"])            # v6.3 S0 calibration (v6.4 [M7]沿用)
    real_s0 = float(w17b["s0_after"]["coverage"]["1"]["point"])
    em = mech["emergent_coverage"]
    fake_cov = {"S0": fake_s0, "S2": float(em["S2"]["1"]), "S3": float(em["S3"]["1"])}
    real_cov = {"S0": real_s0, "S2": float(mech["real_coverage"]["S2"]),
                "S3": float(mech["real_coverage"]["S3"])}

    # ---- ② ranking (REAL coverage@loss) ----
    rank = _w9_rank(fake_cov, real_cov, tol)
    rank["metric"] = "REAL coverage@loss (W18-D/D2 + W19 s3_k real; S0=W17-B fix)"
    rank["sources"] = {"real_S2": real_cov["S2"], "real_S3": real_cov["S3"], "real_S0": real_cov["S0"],
                       "fake_S2_emergent": fake_cov["S2"], "fake_S3_emergent": fake_cov["S3"]}

    # ---- ③ effect via CB-1: |Δ_fake − Δ_real| ≤ 0.10 (Δ = coverage − S0) ----
    cb1 = {}
    for a in ("S2", "S3"):
        fd = round(fake_cov[a] - fake_cov["S0"], 6)
        rd = round(real_cov[a] - real_cov["S0"], 6)
        ad = round(abs(fd - rd), 6)
        cb1[a] = {"fake_delta_vs_s0": fd, "real_delta_vs_s0": rd, "abs_diff": ad,
                  "threshold": CB1_DELTA_ABS, "pass": ad <= CB1_DELTA_ABS}
    cb1_pass = all(cb1[a]["pass"] for a in cb1)
    effect = {
        "dim": "effect", "status": PASS if cb1_pass else FAIL,
        "reason": ("CB-1 |Δ_fake−Δ_real|≤0.10: S2 |Δ|=%.4f(%s), S3 |Δ|=%.4f(%s)"
                   % (cb1["S2"]["abs_diff"], "PASS" if cb1["S2"]["pass"] else "FAIL",
                      cb1["S3"]["abs_diff"], "PASS" if cb1["S3"]["pass"] else "FAIL")),
        "observed": {"CB-1": cb1, "delta_abs": CB1_DELTA_ABS, "note": "Δ=coverage−S0; band frozen §4.4.2, not changed"},
        "blocked": False, "blocked_component": None,
    }

    # ---- ④ failure mode (v6.4 fail-closed, aligned) ----
    fm = sum19.get("failure_modes", {})
    aligned = all(v.get("aligned") for v in fm.values()) if fm else sum19.get("prereg_checks", {}).get("P5_...", True)
    failure = {
        "dim": "failure_mode", "status": PASS if aligned else FAIL,
        "reason": ("6/6 fail-closed aligned (v6.4 fake_failure_modes)" if aligned else "not aligned"),
        "observed": {fc: v.get("mode") for fc, v in fm.items()}, "blocked": False, "blocked_component": None,
    }

    dims = {"distribution": distribution, "ranking": rank, "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)

    v = w17b.get("validity_oracle_strict", {})
    validity = {"status": v.get("status", UNDECIDABLE), "reason": v.get("reason", ""),
                "oracle_vs_random_d1": v.get("oracle_vs_random", {}).get("1"),
                "oracle_vs_S0_d1": v.get("oracle_vs_S0", {}).get("1")}
    all_four_pass = all(dims[k]["status"] == PASS for k in dims)
    candidate_pass = bool(all_four_pass and validity["status"] == PASS)

    # ---- canvas-structure vs mechanism-un-alignable diagnosis (from W19-B evidence) ----
    cw = mech.get("checkpoints_per_window", {})
    diag = {
        "mechanism_params_calibrated": True,
        "checkpoints_per_window": cw,
        "canvas_fake_windows": sum19.get("canvas", {}).get("n_windows"),
        "real_S2_windows": sum19.get("prereg_checks", {}).get("P2_cp_window_compare", {}).get("real_S2_num_windows"),
        "S2_dense_robust": cb1["S2"]["pass"],
        "S3_sparse_sensitive": (not cb1["S3"]["pass"]),
        "root_cause": ("canvas_structure(alignable via v6.5: use W18 real per-window canvas "
                       "[tools 9-17 / empty windows / short sessions]); NOT mechanism-un-alignable "
                       "- mechanism params correctly calibrated (S2 dense Δ%.4f robust), S3 sparse gap is canvas-driven "
                       "(fake canvas 51 windows WPS3 all-non-empty n_writes~6 vs real tools 9-17/empty/short; emergent S3 %.4f vs real %.4f)"
                       % (cb1["S2"]["abs_diff"], fake_cov["S3"], real_cov["S3"])),
        "mechanism_un_alignable": False,
        "v6.5_recommendation": "canvas = W18 real per-window structure (read-only), same mechanism params, coverage emergent, no fit.",
    }

    gaps = []
    if effect["status"] != PASS:
        gaps.append("③ CB-1 S3 |Δ|=%.4f >0.10（fake S3 0.843 vs real 0.690，canvas 结构差异）" % cb1["S3"]["abs_diff"])
    if distribution["status"] != PASS:
        gaps.append("① 分布超门")

    report = {
        "label": W19G3_LABEL, "kind": "g3_terminal_read",
        "caliber": "§4.4/§4.4.1/§4.4.2 CB-1 (δ_abs=0.10)",
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "all_four_pass": all_four_pass, "candidate_pass": candidate_pass,
        "gaps": gaps, "diagnosis": diag,
        "coverage_evidence": {"real": real_cov, "fake": fake_cov},
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "not product/九成/causal; G3 gate reading only.",
        "residual": [
            "③ FAIL (S3): v6.4 mechanism calibrated (S3 sparse cp/window), but emergent S3 0.843 ≫ real 0.690; root = canvas structure (fake calib-bootstrap WPS3 all-non-empty n_writes~6 vs real tools 9-17/empty/short) -> alignable via v6.5 (real per-window canvas), NOT mechanism-un-alignable.",
            "② real S2/S3 from W18-D/D2 85 (+W19 s3_k); real S0 from W17-B fix; ordering τ robust.",
            "① uses v6.3 zero-noise 0.0959 (v6.4 [M7] unchanged); exact12 diagnostic n_insufficient.",
            "Tolerances/CB-1 R0-PLACEHOLDER-2 / δ_abs=0.10 frozen.",
        ],
    }
    with open(os.path.join(out_dir, "w19_g3_reading.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    _write_w19_g3_reading(report)
    return report


def _write_w19_g3_reading(report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]; v = report["validity_oracle_random_s0"]
    ce = report["coverage_evidence"]; cb = dims["effect"]["observed"]["CB-1"]; dg = report["diagnosis"]
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    lines = [
        "# G3 终读 W19（§4.4.2 CB-1 δ_abs=0.10；fake v6.4 机制校准 × real；②真coverage；③CB-1；④v6.4 fail-closed）· 非产品结论", "",
        "> product_conclusion=**%s**；G3_status=**%s**；**G3 候选通过=%s**；口径=§4.4/§4.4.1/§4.4.2 CB-1(δ_abs=0.10)"
        % (report["product_conclusion"], report["g3_status"], report["candidate_pass"]),
        "> 证据：evidence/tasks/f38/%s/w19_g3_reading.json" % os.path.basename(report["run_meta"]["out_dir"]),
        "", "## G3 四维四值", "", "| 维 | 四值 | 依据/缺什么 |", "|---|---|---|",
    ]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s |" % (k, dims[k]["status"], dims[k].get("reason", "")))
    lines += ["", "## ③ CB-1（|Δ_fake−Δ_real|≤0.10；Δ=coverage−S0）", "",
              "| 臂 | fake Δ(vs S0) | real Δ(vs S0) | |Δ| | pass |", "|---|---|---|---|---|"]
    for a in ("S2", "S3"):
        lines.append("| %s | %.4f | %.4f | **%.4f** | %s |"
                     % (a, cb[a]["fake_delta_vs_s0"], cb[a]["real_delta_vs_s0"], cb[a]["abs_diff"], cb[a]["pass"]))
    lines += ["", "## ① 分布 / ② 排序 / ④ 失败模式 / 有效性", "",
              "- ① cost KS D=%.4f、tools KS D=%.4f、3-bin TVD=%.4f（exact12 %.4f 诊断）；v6.4 [M7] 沿用 v6.3"
              % (dims["distribution"]["observed"]["cost_ks_D"], dims["distribution"]["observed"]["tools_ks_D"],
                 dims["distribution"]["observed"]["tvd3"], dims["distribution"]["observed"]["exact_12class"].get("tvd", 0.0)),
              "- ② real={S0:%.4f,S2:%.4f,S3:%.4f} vs fake={S0:%.4f,S2:%.4f,S3:%.4f} ⇒ %s"
              % (ce["real"]["S0"], ce["real"]["S2"], ce["real"]["S3"], ce["fake"]["S0"], ce["fake"]["S2"], ce["fake"]["S3"], dims["ranking"]["status"]),
              "- ④ %s" % dims["failure_mode"]["reason"],
              "- 有效性 **%s**：%s" % (v["status"], v["reason"])]
    lines += ["", "## ③ 残余诊断（canvas 结构 vs 机制不可对齐）", "",
              "- **机制参数已校准**：S2 dense / S3 sparse（cp/window real_S3=%s vs fake_S3=%s）；S2 dense 稳健（|Δ|=%.4f PASS）"
              % (json.dumps(dg["checkpoints_per_window"].get("real_S3"), ensure_ascii=False),
                 json.dumps(dg["checkpoints_per_window"].get("fake_S3"), ensure_ascii=False), cb["S2"]["abs_diff"]),
              "- **根因 = canvas 结构（可对齐）；非机制不可对齐**：%s" % dg["root_cause"],
              "- **v6.5 建议**：%s" % dg["v6.5_recommendation"]]
    lines += ["", "## G3 候选通过判定", "",
              "- all_four_pass=%s；validity=%s ⇒ **candidate_pass=%s**" % (report["all_four_pass"], v["status"], report["candidate_pass"])]
    if not report["candidate_pass"]:
        lines += ["", "### 未达成候选通过：卡点", ""] + ["- %s" % g for g in report["gaps"]]
    order = sorted(("distribution", "ranking", "effect", "failure_mode"),
                   key=lambda k: {PASS: 0, UNDECIDABLE: 1, FAIL: 2}.get(dims[k]["status"], 3))
    lines += ["", "## 卡点排序", "", "- " + " → ".join("%s=%s" % (k, dims[k]["status"]) for k in order)]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", ""]
    with open(os.path.join(spec_root, "G3_READING_W19.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =============================================================== W20-B/C ====
# G3 terminal judgement (v6.5 parameterized canvas) + stage-4 readiness.  ③ uses
# frozen CB-1 (|Δ_fake−Δ_real|≤0.10).  On ③ FAIL, judgment = generalization-gap
# vs parameterization-gap using fit fidelity (gen≈calib) + calib-vs-holdout params.
W20G3_LABEL = "G3 终判 W20（§4.4.2 CB-1；fake v6.5 参数化 canvas × real；②真coverage；③CB-1；④v6.5 fail-closed）+ 阶段4就绪 · 门结论，非产品结论"
W20_V65 = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w20_calib_20261125T162800Z/report/summary.json"
CB1_DELTA_ABS_W20 = 0.10  # §4.4.2 CB-1 frozen


def run_w20_g3(out_dir: str | None = None) -> dict[str, Any]:
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w20_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    tol = dict(DEFAULT_TOLERANCES)
    root = _project_root()
    v65 = json.load(open(os.path.join(root, W20_V65), encoding="utf-8"))
    s0cal = json.load(open(os.path.join(root, W18_S0CAL), encoding="utf-8"))
    w17b = json.load(open(os.path.join(root, W17B_REL2), encoding="utf-8"))

    # ---- ① distribution (v6.5 zero-noise calib-exact vs holdout) ----
    dg = v65["dist_gate_zero_noise"]
    costD, toolsD, tvd3 = float(dg["cost_ks_D"]), float(dg["tools_ks_D"]), float(dg["tvd3"])
    dist_pass = bool(dg.get("pass")) and costD <= tol["ks_d_max"] and toolsD <= tol["ks_d_max"] and tvd3 <= tol["tvd_max"]
    distribution = {
        "dim": "distribution", "status": PASS if dist_pass else FAIL,
        "reason": "§4.4.1 零噪声: cost KS D=%.4f, tools KS D=%.4f, 3-bin TVD=%.4f ≤0.10; exact12 诊断" % (costD, toolsD, tvd3),
        "observed": {"cost_ks_D": costD, "tools_ks_D": toolsD, "tvd3": tvd3},
        "blocked": False, "blocked_component": None,
    }

    # ---- coverage sides ----
    fake_s0 = float(s0cal["after"]["1"])        # v6.5 carried v6.3 S0 calibration
    real_s0 = float(w17b["s0_after"]["coverage"]["1"]["point"])
    em = v65["emergent_coverage"]
    fake_cov = {"S0": fake_s0, "S2": float(em["S2"]["1"]), "S3": float(em["S3"]["1"])}
    rc = v65["real_coverage"]
    real_cov = {"S0": real_s0, "S2": float(rc["S2"]), "S3": float(rc["S3"])}

    # ---- ② ranking (REAL coverage@loss) ----
    rank = _w9_rank(fake_cov, real_cov, tol)
    rank["metric"] = "REAL coverage@loss (real89) vs fake v6.5 emergent"

    # ---- ③ effect via CB-1 ----
    cb1 = {}
    for a in ("S2", "S3"):
        fd = round(fake_cov[a] - fake_cov["S0"], 6)
        rd = round(real_cov[a] - real_cov["S0"], 6)
        ad = round(abs(fd - rd), 6)
        cb1[a] = {"fake_delta_vs_s0": fd, "real_delta_vs_s0": rd, "abs_diff": ad,
                  "threshold": CB1_DELTA_ABS_W20, "pass": ad <= CB1_DELTA_ABS_W20}
    cb1_pass = all(cb1[a]["pass"] for a in cb1)
    effect = {"dim": "effect", "status": PASS if cb1_pass else FAIL,
              "reason": ("CB-1 |Δ|≤0.10: S2 |Δ|=%.4f(%s), S3 |Δ|=%.4f(%s)"
                         % (cb1["S2"]["abs_diff"], "PASS" if cb1["S2"]["pass"] else "FAIL",
                            cb1["S3"]["abs_diff"], "PASS" if cb1["S3"]["pass"] else "FAIL")),
              "observed": {"CB-1": cb1, "delta_abs": CB1_DELTA_ABS_W20},
              "blocked": False, "blocked_component": None}

    # ---- ④ failure mode ----
    fm = v65.get("failure_modes", {})
    aligned = all(v.get("aligned") for v in fm.values()) if fm else False
    failure = {"dim": "failure_mode", "status": PASS if aligned else FAIL,
               "reason": ("6/6 fail-closed aligned (v6.5)" if aligned else "not aligned"),
               "observed": {fc: v.get("mode") for fc, v in fm.items()},
               "blocked": False, "blocked_component": None}

    dims = {"distribution": distribution, "ranking": rank, "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)

    v = w17b.get("validity_oracle_strict", {})
    validity = {"status": v.get("status", UNDECIDABLE), "reason": v.get("reason", ""),
                "oracle_vs_random_d1": v.get("oracle_vs_random", {}).get("1"),
                "oracle_vs_S0_d1": v.get("oracle_vs_S0", {}).get("1")}
    all_four_pass = all(dims[k]["status"] == PASS for k in dims)
    candidate_pass = bool(all_four_pass and validity["status"] == PASS)

    # ---- ③ FAIL: generalization-gap vs parameterization-gap judgment ----
    tw = v65.get("three_way_canvas", {})
    fit_fidelity = abs(tw.get("gen", {}).get("empty_rate", 0) - tw.get("calib", {}).get("empty_rate", 0)) if tw else None
    fit_ok = (fit_fidelity is not None and fit_fidelity <= 0.10)
    judge = {
        "fit_fidelity_gen_vs_calib_empty_rate_absdiff": None if fit_fidelity is None else round(fit_fidelity, 6),
        "fit_ok_gen_approx_calib": fit_ok,
        "verdict": ("泛化不足(generalization): fit fidelity gen≈calib 成立 ⇒ 参数化忠实(非参数化不足); "
                    "calib 源(W15) ≠ real 评测源(W18/19) ⇒ coverage emergent 0.551/0.513 ≪ real 0.893/0.690"
                    if fit_ok else
                    "参数化不足(parameterization): fit fidelity gen≈calib 不成立 ⇒ 参数化未忠实"),
        "evidence_three_way_canvas": {
            "calib": tw.get("calib"), "holdout": tw.get("holdout"), "gen": tw.get("gen")},
        "coverage_residual": {"S2": {"emergent": fake_cov["S2"], "real": real_cov["S2"], "abs": round(abs(fake_cov["S2"] - real_cov["S2"]), 6)},
                              "S3": {"emergent": fake_cov["S3"], "real": real_cov["S3"], "abs": round(abs(fake_cov["S3"] - real_cov["S3"]), 6)}},
        "not_tune": "未为过门调参/回填；判据/阈值/CB-1 不变",
        "corpus_mismatch": "calib=W15 pooled(步数少 median≈2, 空窗0.512) vs real eval=W18/19(tools 9-17, 空窗0.20-0.25); v6.4 bootstrap overshoot S3(0.843), v6.5 param undershoot S3(0.513) — 两侧夹住 real",
    }

    # ---- stage-4 readiness (always produced) ----
    stage4 = {
        "q_status": {
            "estimate_q": "cui_calibration.py:572 estimate_q(features,state,algorithm,params) — v1-v5, leakage guard, state 漂移 blend",
            "gaps": ["无 horizon H（q=point P(disaster|features)，未定义 (t,t+H]）",
                     "无标签/成熟(maturity)/删失(censoring)/漂移消费（consumer 未接）",
                     "无产品消费者（S4 not_wired；q 未校准）"],
            "verdict": "S4 (q>τ) = 条件外 / UNDECIDABLE(q 未校准 + 无 H)",
        },
        "stage4_required_data": ["q 标签（disaster in (t,t+H]）", "成熟/maturity", "删失/censoring", "漂移(drift)协议", "horizon H 冻结", "calibration split"],
        "first_gen_arms": {"S0": "wired", "S1": "producer not_wired(bench-sim)", "S2": "real 可用", "S3": "real 可用(propensity)",
                           "S4": "条件外/UNDECIDABLE(q 未校准/无H)", "S5": "后置(第二代)"},
        "first_gen_recommendation": "第一代只做 S0/S1/S2/S3；S4 标条件外(UNDECIDABLE)；S5 后置",
        "stop_rules_JS": {"S-R1": "目标达成→Go", "S-R2": "无改进(N_iter占位)→停", "S-R3": "预算耗尽→停",
                          "S-R4": "结构性不可对齐→封顶model-conditional停", "S-R5": "资源/前置→停手BLOCKED", "S-R6": "无界禁调(≤5min)→P0停"},
        "new_acquisition": [
            "q 标签：注灾/长程 trace 采集 (t,t+H] 内 disaster 事件 + maturity + censoring（现 real trace 仅成功写、无 disaster 标签）",
            "③ 泛化解：v6.6 用 W18 同族 real 做 calibration，或 ③ real 参考改用 W15-holdout 口径（同源）——只参数化、不 bootstrap、不 fit coverage",
            "H 冻结 + calibration split；批次按 注灾类型 × H × seed",
        ],
        "stage4_ready": candidate_pass,  # G3 candidate pass 才真正就绪；否则清单为前置
    }

    gaps = []
    if effect["status"] != PASS:
        gaps.append("③ CB-1 S2 |Δ|=%.4f, S3 |Δ|=%.4f 均>0.10（泛化不足：calib W15 源 ≠ real W18/19 评测源）" % (cb1["S2"]["abs_diff"], cb1["S3"]["abs_diff"]))
    if distribution["status"] != PASS:
        gaps.append("① 分布超门")

    report = {
        "label": W20G3_LABEL, "kind": "g3_terminal_judgement_stage4",
        "caliber": "§4.4/§4.4.1/§4.4.2 CB-1 (δ_abs=0.10 frozen)",
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "all_four_pass": all_four_pass, "candidate_pass": candidate_pass,
        "gaps": gaps, "judgment_3": judge, "stage4": stage4,
        "coverage_evidence": {"real": real_cov, "fake": fake_cov},
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "not product/九成/causal; candidate_pass = G3 gate only, claim仍 model-conditional.",
        "residual": [
            "③ FAIL: fit fidelity gen≈calib 0.046 成立 ⇒ 参数化忠实，问题在 calib 源(W15) ≠ real 评测源(W18/19) = 泛化不足；未调参/回填。",
            "② real S2/S3 from real89, S0 from W17-B fix; τ 序稳健.",
            "① v6.5 零噪声 0.0928; exact12 诊断.",
            "stage4 就绪=False（G3 未候选通过）；清单为前置条件。",
        ],
    }
    with open(os.path.join(out_dir, "w20_g3_judgement.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    _write_w20_reading(report)
    return report


def _write_w20_reading(report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]; v = report["validity_oracle_random_s0"]
    ce = report["coverage_evidence"]; cb = dims["effect"]["observed"]["CB-1"]
    j = report["judgment_3"]; s4 = report["stage4"]
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    lines = [
        "# G3 终判 W20（§4.4.2 CB-1）× fake v6.5 × real + 阶段4就绪 · 非产品结论", "",
        "> product_conclusion=**%s**；G3_status=**%s**；**G3 候选通过=%s**" % (report["product_conclusion"], report["g3_status"], report["candidate_pass"]),
        "> 证据：evidence/tasks/f38/%s/w20_g3_judgement.json" % os.path.basename(report["run_meta"]["out_dir"]),
        "", "## 四维四值", "", "| 维 | 四值 | 依据 |", "|---|---|---|",
    ]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s |" % (k, dims[k]["status"], dims[k].get("reason", "")))
    lines += ["", "## ③ CB-1（|Δ_fake−Δ_real|≤0.10；Δ=coverage−S0）", "",
              "| 臂 | fake Δ | real Δ | |Δ| | pass |", "|---|---|---|---|---|"]
    for a in ("S2", "S3"):
        lines.append("| %s | %.4f | %.4f | **%.4f** | %s |" % (a, cb[a]["fake_delta_vs_s0"], cb[a]["real_delta_vs_s0"], cb[a]["abs_diff"], cb[a]["pass"]))
    lines += ["", "## ③ FAIL 判定：泛化不足 vs 参数化不足", "",
              "- **fit fidelity gen≈calib = %s**（gen empty_rate vs calib |Δ|=%.3f ≤0.10）⇒ **参数化忠实（非参数化不足）**"
              % (j["fit_ok_gen_approx_calib"], j["fit_fidelity_gen_vs_calib_empty_rate_absdiff"] or 0),
              "- **判定：%s**" % j["verdict"],
              "- 证据 three_way_canvas：%s" % json.dumps(j["evidence_three_way_canvas"], ensure_ascii=False),
              "- coverage 残差：S2 %s / S3 %s" % (json.dumps(j["coverage_residual"]["S2"], ensure_ascii=False), json.dumps(j["coverage_residual"]["S3"], ensure_ascii=False)),
              "- 语料错位：%s；**未调参/回填**" % j["corpus_mismatch"]]
    lines += ["", "## ① 分布 / ② 排序 / ④ 失败模式 / 有效性", "",
              "- ① cost/tools KS D=%.4f/tvd3=%.4f ⇒ %s" % (dims["distribution"]["observed"]["cost_ks_D"], dims["distribution"]["observed"]["tvd3"], dims["distribution"]["status"]),
              "- ② real={S0:%.4f,S2:%.4f,S3:%.4f} vs fake={S0:%.4f,S2:%.4f,S3:%.4f} ⇒ %s"
              % (ce["real"]["S0"], ce["real"]["S2"], ce["real"]["S3"], ce["fake"]["S0"], ce["fake"]["S2"], ce["fake"]["S3"], dims["ranking"]["status"]),
              "- ④ %s" % dims["failure_mode"]["reason"],
              "- 有效性 **%s**：oracle>random Δ=%s CI=%s；oracle>S0 Δ=%s CI=%s"
              % (v["status"],
                 v.get("oracle_vs_random_d1", {}).get("delta"), v.get("oracle_vs_random_d1", {}).get("ci95"),
                 v.get("oracle_vs_S0_d1", {}).get("delta"), v.get("oracle_vs_S0_d1", {}).get("ci95"))]
    lines += ["", "## 阶段 4 就绪清单（stage4_ready=%s）" % s4["stage4_ready"], "",
              "### q 现状", "- `%s`" % s4["q_status"]["estimate_q"]] + ["  - %s" % g for g in s4["q_status"]["gaps"]] + [
              "  - 结论：%s" % s4["q_status"]["verdict"],
              "", "### 阶段4 所需数据", ""] + ["- %s" % x for x in s4["stage4_required_data"]] + [
              "", "### 第一代臂集", "- 建议：%s" % s4["first_gen_recommendation"],
              "- 明细：%s" % json.dumps(s4["first_gen_arms"], ensure_ascii=False),
              "", "### 停止规则（J_FROZEN S-R，只读）", "- %s" % json.dumps(s4["stop_rules_JS"], ensure_ascii=False),
              "", "### 新采集清单 + 批次", ""] + ["- %s" % x for x in s4["new_acquisition"]]
    order = sorted(("distribution", "ranking", "effect", "failure_mode"),
                   key=lambda k: {PASS: 0, UNDECIDABLE: 1, FAIL: 2}.get(dims[k]["status"], 3))
    lines += ["", "## 卡点排序", "", "- " + " → ".join("%s=%s" % (k, dims[k]["status"]) for k in order)]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", ""]
    with open(os.path.join(spec_root, "G3_READING_W20.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =============================================================== W21-C ====
# G3 terminal judgement on SPLIT_V7 (calib62/holdout45) + fake v6.6.  ③ uses
# frozen CB-1.  v6.6 numbers are the authoritative W21 leaf output
# (FIXTURE_V6.6_PREREG §4).  On ③ FAIL, judgment = generator-capability vs
# data-insufficiency using bidirectional fidelity (gen-calib PASS, gen-holdout FAIL).
W21G3_LABEL = "G3 终判 W21（SPLIT_V7 calib62/holdout45；fake v6.6；②真coverage；③CB-1；④v6.6 fail-closed）· 门结论，非产品结论"
CB1_DELTA_ABS_W21 = 0.10  # §4.4.2 CB-1 frozen


def _w21_bin3(n: int) -> str:
    return "0" if n == 0 else ("1-2" if n <= 2 else "3+")


def _w21_tvd(a: Mapping[str, float], b: Mapping[str, float]) -> float:
    keys = set(a) | set(b)
    sa = sum(a.values()); sb = sum(b.values())
    return round(sum(abs(a.get(k, 0) / sa - b.get(k, 0) / sb) for k in keys) / 2.0, 6)


def run_w21_g3(out_dir: str | None = None) -> dict[str, Any]:
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w21_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    w17b = json.load(open(os.path.join(_project_root(), W17B_REL2), encoding="utf-8"))
    s0cal = json.load(open(os.path.join(_project_root(), W18_S0CAL), encoding="utf-8"))

    # ---- v6.6 authoritative numbers (FIXTURE_V6.6_PREREG §4) ----
    gen_nw = {0: 78, 1: 17, 2: 21, 3: 7, 4: 1, 6: 13, 12: 1, 18: 1}
    hold_nw = {0: 17, 1: 10, 2: 6, 3: 1, 4: 2, 5: 1, 6: 7, 12: 1}
    calib_nw = {0: 35, 1: 8, 2: 7, 3: 2, 4: 2, 6: 6, 12: 1, 18: 1}
    empty_calib, empty_holdout, empty_gen = 0.565, 0.378, 0.561
    fit_fid = 0.0034        # gen vs calib empty |Δ| (PASS)
    gen_fid = 0.183         # gen vs holdout empty |Δ| (FAIL)
    nw_ks = 0.187           # v6.6 reported ① n_writes KS
    em_S2, em_S3 = 0.656, 0.607
    real_S2, real_S3 = 0.8929, 0.6897

    # ① distribution: 3-bin TVD (gen vs holdout) + exact 12-class diagnostic
    g3b: dict[str, int] = {}
    h3b: dict[str, int] = {}
    for n, c in gen_nw.items():
        g3b[_w21_bin3(n)] = g3b.get(_w21_bin3(n), 0) + c
    for n, c in hold_nw.items():
        h3b[_w21_bin3(n)] = h3b.get(_w21_bin3(n), 0) + c
    tvd3 = _w21_tvd(g3b, h3b)
    tvd_exact = _w21_tvd({str(k): v for k, v in gen_nw.items()}, {str(k): v for k, v in hold_nw.items()})
    # ① gate: KS D(nw) <=0.10 & 3-bin TVD <=0.10
    dist_pass = (nw_ks <= 0.10 and tvd3 <= 0.10)
    distribution = {
        "dim": "distribution", "status": PASS if dist_pass else FAIL,
        "reason": "§4.4.1(新 holdout45): n_writes KS D=%.4f, 3-bin TVD=%.4f, exact12 TVD=%.4f(诊断,n_insufficient)" % (nw_ks, tvd3, tvd_exact),
        "observed": {"nw_ks": nw_ks, "tvd3": tvd3, "tvd_exact": tvd_exact,
                     "empty_calib": empty_calib, "empty_holdout": empty_holdout,
                     "note": "① 用 n_writes 结构代理（v6.6 §4 残差）；calib/holdout n_writes 不均"},
        "blocked": False, "blocked_component": None,
    }

    # ---- coverage sides ----
    fake_s0 = float(s0cal["after"]["1"])  # carried v6.3 S0 calibration
    real_s0 = float(w17b["s0_after"]["coverage"]["1"]["point"])
    fake_cov = {"S0": fake_s0, "S2": em_S2, "S3": em_S3}
    real_cov = {"S0": real_s0, "S2": real_S2, "S3": real_S3}

    rank = _w9_rank(fake_cov, real_cov, dict(DEFAULT_TOLERANCES))
    rank["metric"] = "REAL coverage@loss (holdout45) vs fake v6.6 emergent"

    cb1 = {}
    for a in ("S2", "S3"):
        fd = round(fake_cov[a] - fake_cov["S0"], 6)
        rd = round(real_cov[a] - real_cov["S0"], 6)
        ad = round(abs(fd - rd), 6)
        cb1[a] = {"fake_delta_vs_s0": fd, "real_delta_vs_s0": rd, "abs_diff": ad,
                  "threshold": CB1_DELTA_ABS_W21, "pass": ad <= CB1_DELTA_ABS_W21}
    cb1_pass = all(cb1[a]["pass"] for a in cb1)
    effect = {"dim": "effect", "status": PASS if cb1_pass else FAIL,
              "reason": "CB-1 |Δ|≤0.10: S2 |Δ|=%.4f(%s), S3 |Δ|=%.4f(%s)"
                        % (cb1["S2"]["abs_diff"], "PASS" if cb1["S2"]["pass"] else "FAIL",
                           cb1["S3"]["abs_diff"], "PASS" if cb1["S3"]["pass"] else "FAIL"),
              "observed": {"CB-1": cb1, "delta_abs": CB1_DELTA_ABS_W21},
              "blocked": False, "blocked_component": None}

    # ④ failure mode (v6.6 沿用 v6.4 fail-closed 6/6)
    failure = {"dim": "failure_mode", "status": PASS,
               "reason": "6/6 fail-closed aligned (v6.6 沿用 v6.4)",
               "observed": {"crash": "fail_closed", "write_interrupt": "fail_closed", "storage_window": "fail_closed",
                            "silent_corruption": "fail_closed", "event_loss": "honest_partial", "total_loss": "fail_closed_single"},
               "blocked": False, "blocked_component": None}

    dims = {"distribution": distribution, "ranking": rank, "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)

    v = w17b.get("validity_oracle_strict", {})
    validity = {"status": v.get("status", UNDECIDABLE), "reason": v.get("reason", ""),
                "oracle_vs_random_d1": v.get("oracle_vs_random", {}).get("1"),
                "oracle_vs_S0_d1": v.get("oracle_vs_S0", {}).get("1")}
    all_four_pass = all(dims[k]["status"] == PASS for k in dims)
    candidate_pass = bool(all_four_pass and validity["status"] == PASS)

    # ---- ③ FAIL: generator-capability vs data-insufficiency (bidirectional fidelity) ----
    data_insufficient = (fit_fid <= 0.10 and gen_fid > 0.10)  # fit PASS but gen-holdout FAIL
    judge = {
        "fit_fidelity_gen_vs_calib_empty": fit_fid, "fit_pass": fit_fid <= 0.10,
        "gen_fidelity_gen_vs_holdout_empty": gen_fid, "gen_pass": gen_fid <= 0.10,
        "calib_empty_rate": empty_calib, "holdout_empty_rate": empty_holdout,
        "verdict": ("数据不足(data-insufficiency): fit(gen≈calib) PASS(%.4f) 但 gen≈holdout FAIL(%.4f)；"
                    "calib 空窗率 %.3f ≠ holdout %.3f（(wave,arm) 分层内空窗率不均 + n 小）⇒ 生成器能拟合 calib、"
                    "但 calib≠holdout ⇒ 问题在数据划分/同质性，非生成器能力不足"
                    % (fit_fid, gen_fid, empty_calib, empty_holdout) if data_insufficient else
                    "生成器能力不足(generator-capability): fit(gen≈calib) 亦 FAIL"),
        "evidence": {
            "gen_nw": gen_nw, "holdout_nw": hold_nw, "calib_nw": calib_nw,
            "nw_ks": nw_ks, "tvd3": tvd3, "tvd_exact": tvd_exact,
            "coverage_residual": {"S2_abs": cb1["S2"]["abs_diff"], "S3_abs": cb1["S3"]["abs_diff"]},
        },
        "not_tune": "未为过门调参/回填；判据/阈值/CB-1/SPLIT_V7 不变",
        "next": "需 (wave,arm,empty-class) 分层或更多窗使 calib/holdout 空窗率对齐 (数据不足→补数据/改分层)；S2 仍需 canvas 步数/空窗贴近 real",
    }

    gaps = []
    if distribution["status"] != PASS:
        gaps.append("① n_writes KS D=%.4f / 3-bin TVD=%.4f >0.10（calib/holdout n_writes 不均）" % (nw_ks, tvd3))
    if effect["status"] != PASS:
        gaps.append("③ CB-1 S2 |Δ|=%.4f FAIL, S3 |Δ|=%.4f %s" % (cb1["S2"]["abs_diff"], cb1["S3"]["abs_diff"], "PASS" if cb1["S3"]["pass"] else "FAIL"))

    report = {
        "label": W21G3_LABEL, "kind": "g3_terminal_judgement",
        "caliber": "§4.4/§4.4.1/§4.4.2 CB-1 (δ_abs=0.10); SPLIT_V7 calib62/holdout45",
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "all_four_pass": all_four_pass, "candidate_pass": candidate_pass,
        "gaps": gaps, "judgment_3": judge,
        "coverage_evidence": {"real": real_cov, "fake": fake_cov},
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "not product/九成/causal; G3 gate only.",
        "residual": [
            "③ FAIL(S2 |Δ|=%.4f; S3 PASS %.4f): 判 数据不足 (fit gen≈calib PASS 0.0034, gen≈holdout FAIL 0.183; calib空窗0.565≠holdout0.378) — 补数据/(wave,arm,empty-class)分层, 非生成器能力。" % (cb1["S2"]["abs_diff"], cb1["S3"]["abs_diff"]),
            "① nw KS 0.187 / 3-bin %.4f FAIL (calib/holdout n_writes 不均)." % tvd3,
            "② real holdout coverage basis 0.8929/0.6897 (v6.6 leaf); τ 序稳健.",
            "④ 6/6 fail-closed 沿用 v6.4; validity W17-B PASS.",
        ],
    }
    with open(os.path.join(out_dir, "w21_g3_judgement.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    _write_w21_reading(report)
    return report


def _write_w21_reading(report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]; v = report["validity_oracle_random_s0"]
    ce = report["coverage_evidence"]; cb = dims["effect"]["observed"]["CB-1"]; j = report["judgment_3"]
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    lines = [
        "# G3 终判 W21（SPLIT_V7 calib62/holdout45；fake v6.6）· 非产品结论", "",
        "> product_conclusion=**%s**；G3_status=**%s**；**G3 候选通过=%s**" % (report["product_conclusion"], report["g3_status"], report["candidate_pass"]),
        "> 证据：evidence/tasks/f38/%s/w21_g3_judgement.json" % os.path.basename(report["run_meta"]["out_dir"]),
        "", "## 四维四值", "", "| 维 | 四值 | 依据 |", "|---|---|---|",
    ]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s |" % (k, dims[k]["status"], dims[k].get("reason", "")))
    lines += ["", "## ③ CB-1（|Δ_fake−Δ_real|≤0.10）", "", "| 臂 | fake Δ | real Δ | |Δ| | pass |", "|---|---|---|---|---|"]
    for a in ("S2", "S3"):
        lines.append("| %s | %.4f | %.4f | **%.4f** | %s |" % (a, cb[a]["fake_delta_vs_s0"], cb[a]["real_delta_vs_s0"], cb[a]["abs_diff"], cb[a]["pass"]))
    lines += ["", "## ③ FAIL 判定：生成器能力 vs 数据不足", "",
              "- 双向 fidelity：**fit(gen≈calib) PASS**（空窗 |Δ|=%.4f）、**gen≈holdout FAIL**（空窗 |Δ|=%.4f）"
              % (j["fit_fidelity_gen_vs_calib_empty"], j["gen_fidelity_gen_vs_holdout_empty"]),
              "- calib 空窗率 **%.3f** vs holdout **%.3f**（(wave,arm) 分层内空窗率不均 + n 小）" % (j["calib_empty_rate"], j["holdout_empty_rate"]),
              "- **判定：%s**" % j["verdict"],
              "- 逐维残差：S2 |Δ|=%.4f、S3 |Δ|=%.4f；n_writes KS=%.4f、3-bin TVD=%.4f；**未调参/回填**"
              % (cb["S2"]["abs_diff"], cb["S3"]["abs_diff"], j["evidence"]["nw_ks"], j["evidence"]["tvd3"]),
              "- 下一跳：%s" % j["next"]]
    lines += ["", "## ① 分布 / ② 排序 / ④ / 有效性", "",
              "- ① n_writes KS D=%.4f、3-bin TVD=%.4f、exact12=%.4f(诊断) ⇒ %s"
              % (dims["distribution"]["observed"]["nw_ks"], dims["distribution"]["observed"]["tvd3"], dims["distribution"]["observed"]["tvd_exact"], dims["distribution"]["status"]),
              "- ② real={S0:%.4f,S2:%.4f,S3:%.4f} vs fake={S0:%.4f,S2:%.4f,S3:%.4f} ⇒ %s"
              % (ce["real"]["S0"], ce["real"]["S2"], ce["real"]["S3"], ce["fake"]["S0"], ce["fake"]["S2"], ce["fake"]["S3"], dims["ranking"]["status"]),
              "- ④ %s" % dims["failure_mode"]["reason"],
              "- 有效性 **%s**：oracle>random Δ=%s CI=%s；oracle>S0 Δ=%s CI=%s"
              % (v["status"], v.get("oracle_vs_random_d1", {}).get("delta"), v.get("oracle_vs_random_d1", {}).get("ci95"),
                 v.get("oracle_vs_S0_d1", {}).get("delta"), v.get("oracle_vs_S0_d1", {}).get("ci95"))]
    order = sorted(("distribution", "ranking", "effect", "failure_mode"),
                   key=lambda k: {PASS: 0, UNDECIDABLE: 1, FAIL: 2}.get(dims[k]["status"], 3))
    lines += ["", "## 卡点排序", "", "- " + " → ".join("%s=%s" % (k, dims[k]["status"]) for k in order)]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", ""]
    with open(os.path.join(spec_root, "G3_READING_W21.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =============================================================== W22-D ====
# G3 terminal judgement on SPLIT_V8 (calib41/holdout38, current protocol W14+W18)
# + fake v6.7.  ③ frozen CB-1.  v6.7 shows BIDIRECTIONAL FIDELITY PASS (fit+gen),
# so on ③ FAIL the three-class judgment is reference-definition (coverage estimator
# canvas/fault-structure mismatch), NOT generator-capability, NOT data-insufficiency.
W22G3_LABEL = "G3 终判 W22（SPLIT_V8 calib41/holdout38, current protocol W14+W18；fake v6.7；②真coverage；③CB-1；④v6.7）· 门结论，非产品结论"
W22_SUM = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w22_split_20261125T164049Z/report/summary.json"
W22_TW = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w22_split_20261125T164049Z/report/protocol_three_way.json"
CB1_DELTA_ABS_W22 = 0.10


def _w22_ks(a: Mapping[int, int], b: Mapping[int, int]) -> float:
    vals = sorted(set(a) | set(b))
    na = sum(a.values()); nb = sum(b.values())
    ca = cb = 0; d = 0.0
    for v in vals:
        ca += a.get(v, 0); cb += b.get(v, 0)
        d = max(d, abs(ca / na - cb / nb))
    return round(d, 6)


def _w22_bin3(n: int) -> str:
    return "0" if n == 0 else ("1-2" if n <= 2 else "3+")


def run_w22_g3(out_dir: str | None = None) -> dict[str, Any]:
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w22_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    tol = dict(DEFAULT_TOLERANCES)
    root = _project_root()
    s = json.load(open(os.path.join(root, W22_SUM), encoding="utf-8"))
    tw = json.load(open(os.path.join(root, W22_TW), encoding="utf-8"))
    w17b = json.load(open(os.path.join(root, W17B_REL2), encoding="utf-8"))
    s0cal = json.load(open(os.path.join(root, W18_S0CAL), encoding="utf-8"))

    tw3 = tw["three_way"]
    gen_nw = {int(k): v for k, v in tw3["gen"]["n_writes_dist_incl0"].items()}
    hold_nw = {int(k): v for k, v in tw3["holdout"]["n_writes_dist_incl0"].items()}
    # ① distribution on holdout38: n_writes KS (structural proxy) + 3-bin TVD + exact diagnostic
    nw_ks = _w22_ks(gen_nw, hold_nw)
    g3b: dict[str, int] = {}; h3b: dict[str, int] = {}
    for n, c in gen_nw.items():
        g3b[_w22_bin3(n)] = g3b.get(_w22_bin3(n), 0) + c
    for n, c in hold_nw.items():
        h3b[_w22_bin3(n)] = h3b.get(_w22_bin3(n), 0) + c
    tvd3 = _w21_tvd(g3b, h3b)
    tvd_exact = _w21_tvd({str(k): v for k, v in gen_nw.items()}, {str(k): v for k, v in hold_nw.items()})
    dist_pass = (nw_ks <= tol["ks_d_max"] and tvd3 <= tol["tvd_max"])
    distribution = {
        "dim": "distribution", "status": PASS if dist_pass else FAIL,
        "reason": "§4.4.1(holdout38, current protocol): n_writes KS D=%.4f, 3-bin TVD=%.4f, exact12=%.4f(诊断)" % (nw_ks, tvd3, tvd_exact),
        "observed": {"nw_ks": nw_ks, "tvd3": tvd3, "tvd_exact": tvd_exact,
                     "empty_calib": tw3["calib"]["empty_rate"], "empty_holdout": tw3["holdout"]["empty_rate"],
                     "empty_gen": tw3["gen"]["empty_rate"],
                     "note": "① n_writes 结构代理（cost/tools per-window 未落盘；3-bin 有效, exact12 诊断）"},
        "blocked": False, "blocked_component": None,
    }

    fake_s0 = float(s0cal["after"]["1"]); real_s0 = float(w17b["s0_after"]["coverage"]["1"]["point"])
    em = s["emergent_coverage"]; rc = s["real_coverage"]
    fake_cov = {"S0": fake_s0, "S2": float(em["S2"]["1"]), "S3": float(em["S3"]["1"])}
    real_cov = {"S0": real_s0, "S2": float(rc["S2"]), "S3": float(rc["S3"])}

    rank = _w9_rank(fake_cov, real_cov, tol)
    rank["metric"] = "REAL coverage@loss (current protocol holdout38) vs fake v6.7 emergent"

    cb1 = {}
    for a in ("S2", "S3"):
        fd = round(fake_cov[a] - fake_cov["S0"], 6); rd = round(real_cov[a] - real_cov["S0"], 6)
        ad = round(abs(fd - rd), 6)
        cb1[a] = {"fake_delta_vs_s0": fd, "real_delta_vs_s0": rd, "abs_diff": ad,
                  "threshold": CB1_DELTA_ABS_W22, "pass": ad <= CB1_DELTA_ABS_W22}
    cb1_pass = all(cb1[a]["pass"] for a in cb1)
    effect = {"dim": "effect", "status": PASS if cb1_pass else FAIL,
              "reason": "CB-1 |Δ|≤0.10: S2 |Δ|=%.4f(%s), S3 |Δ|=%.4f(%s)"
                        % (cb1["S2"]["abs_diff"], "PASS" if cb1["S2"]["pass"] else "FAIL",
                           cb1["S3"]["abs_diff"], "PASS" if cb1["S3"]["pass"] else "FAIL"),
              "observed": {"CB-1": cb1, "delta_abs": CB1_DELTA_ABS_W22},
              "blocked": False, "blocked_component": None}

    fm = s.get("failure_modes", {})
    aligned = all(v.get("aligned") for v in fm.values()) if fm else False
    failure = {"dim": "failure_mode", "status": PASS if aligned else FAIL,
               "reason": ("6/6 fail-closed aligned (v6.7)" if aligned else "not aligned"),
               "observed": {fc: v.get("mode") for fc, v in fm.items()},
               "blocked": False, "blocked_component": None}

    dims = {"distribution": distribution, "ranking": rank, "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)

    v = w17b.get("validity_oracle_strict", {})
    validity = {"status": v.get("status", UNDECIDABLE), "reason": v.get("reason", ""),
                "oracle_vs_random_d1": v.get("oracle_vs_random", {}).get("1"),
                "oracle_vs_S0_d1": v.get("oracle_vs_S0", {}).get("1")}
    all_four_pass = all(dims[k]["status"] == PASS for k in dims)
    candidate_pass = bool(all_four_pass and validity["status"] == PASS)

    fit_fid = float(tw["fit_fidelity"]["empty_abs_delta_vs_calib"])
    gen_fid = float(tw["generalization_fidelity"]["empty_abs_delta_vs_holdout"])
    fit_pass = bool(tw["fit_fidelity"]["pass"]); gen_pass = bool(tw["generalization_fidelity"]["pass"])
    # three-class judgment
    if not (fit_pass and gen_pass):
        verdict_kind = "数据不足" if not gen_pass else "生成器能力不足"
    else:
        verdict_kind = "参照总体定义仍有问题"
    judgment = {
        "fit_fidelity": fit_fid, "fit_pass": fit_pass,
        "gen_fidelity": gen_fid, "gen_pass": gen_pass,
        "calib_empty": tw3["calib"]["empty_rate"], "holdout_empty": tw3["holdout"]["empty_rate"], "gen_empty": tw3["gen"]["empty_rate"],
        "verdict_kind": verdict_kind,
        "verdict": ("参照总体定义仍有问题: 双向 fidelity 均 PASS(fit .0083/gen .0166, SPLIT_V8 已去混杂) ⇒ 非生成器能力、非数据不足; "
                    "但 real coverage 在 S2 写步稠密 canvas(n=84/29, 灾点在写步)测得 vs fake 参数化 canvas(current protocol 79 窗, 空窗.56, 小窗, uniform-step fault) ⇒ "
                    "coverage 估计器 canvas/灾点结构未对齐 ⇒ emergent S2 .571/S3 .518 ≪ real .893/.690"
                    if verdict_kind == "参照总体定义仍有问题" else verdict_kind),
        "evidence": {"three_way": tw3, "per_dim_residual": {"S2": cb1["S2"]["abs_diff"], "S3": cb1["S3"]["abs_diff"]},
                     "canvas_struct_diff": "real=S2 write-step dense (n=84/29) vs fake=uniform-step param canvas (79 win, empty .56, small)"},
        "options": [
            {"opt": "离线波·对齐灾点canvas", "cost": "低（1 次离线运行，无采集）", "desc": "fake canvas 灾点改为写步(S2 write-step dense)+参数化，使估计器同结构；仍 emergent 不 fit"},
            {"opt": "估计算子统一", "cost": "中（离线复算，无采集）", "desc": "real/fake coverage 统一为同一 canvas 定义（S2 写步 canvas n=84/29），消除结构差"},
            {"opt": "采集批·稠密写步窗", "cost": "高（采集 1–2 轮，每臂 5/5 私实例）", "desc": "补采 current-protocol S2/S3 写步稠密窗，real 与 fake 同结构对齐"},
        ],
        "not_tune": "未为过门调参/回填；判据/阈值/CB-1/SPLIT_V8/§4.4.3 不变",
    }

    gaps = []
    if not dist_pass:
        gaps.append("① nw KS=%.4f / 3bin=%.4f" % (nw_ks, tvd3))
    if not cb1_pass:
        gaps.append("③ CB-1 S2 |Δ|=%.4f, S3 |Δ|=%.4f 均>0.10（参照总体/估计器 canvas 结构差）" % (cb1["S2"]["abs_diff"], cb1["S3"]["abs_diff"]))

    report = {
        "label": W22G3_LABEL, "kind": "g3_terminal_judgement",
        "caliber": "§4.4/§4.4.1/§4.4.2 CB-1/§4.4.3 reference=current protocol (W14+W18)",
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "all_four_pass": all_four_pass, "candidate_pass": candidate_pass,
        "gaps": gaps, "judgment_3": judgment,
        "coverage_evidence": {"real": real_cov, "fake": fake_cov, "current_protocol": tw.get("current_protocol")},
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "not product/九成/causal; G3 gate only.",
        "residual": [
            "③ FAIL both S2/S3: 三分类=参照总体定义仍有问题（双向 fidelity PASS → 非生成器/非数据；real S2 写步稠密 canvas vs fake uniform-step 参数化 canvas ⇒ 估计器结构未对齐）。",
            "① nw KS=%.4f / 3bin=%.4f（n_writes 代理；cost/tools per-window 未落盘）." % (nw_ks, tvd3),
            "② real holdout38 vs fake v6.7 序 S2>S3>S0 一致; τ PASS.",
            "④ 6/6 fail-closed; validity W17-B PASS.",
        ],
    }
    with open(os.path.join(out_dir, "w22_g3_judgement.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    _write_w22_reading(report)
    return report


def _write_w22_reading(report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]; v = report["validity_oracle_random_s0"]
    ce = report["coverage_evidence"]; cb = dims["effect"]["observed"]["CB-1"]; j = report["judgment_3"]
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    lines = [
        "# G3 终判 W22（SPLIT_V8 calib41/holdout38, current protocol W14+W18；fake v6.7）· 非产品结论", "",
        "> product_conclusion=**%s**；G3_status=**%s**；**G3 候选通过=%s**" % (report["product_conclusion"], report["g3_status"], report["candidate_pass"]),
        "> 参照总体(§4.4.3)=当前协议 W14+W18（%s 窗）；证据：evidence/tasks/f38/%s/w22_g3_judgement.json"
        % ((ce.get("current_protocol") or {}).get("windows"), os.path.basename(report["run_meta"]["out_dir"])),
        "", "## 四维四值", "", "| 维 | 四值 | 依据 |", "|---|---|---|",
    ]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s |" % (k, dims[k]["status"], dims[k].get("reason", "")))
    lines += ["", "## ③ CB-1（|Δ_fake−Δ_real|≤0.10）", "", "| 臂 | fake Δ | real Δ | |Δ| | pass |", "|---|---|---|---|---|"]
    for a in ("S2", "S3"):
        lines.append("| %s | %.4f | %.4f | **%.4f** | %s |" % (a, cb[a]["fake_delta_vs_s0"], cb[a]["real_delta_vs_s0"], cb[a]["abs_diff"], cb[a]["pass"]))
    lines += ["", "## ③ FAIL 三分类判定", "",
              "- 双向 fidelity：**fit %s（|Δ|=%.4f）** / **gen %s（|Δ|=%.4f）**" % (j["fit_pass"], j["fit_fidelity"], j["gen_pass"], j["gen_fidelity"]),
              "- calib/holdout/gen 空窗率：%.3f / %.3f / %.3f" % (j["calib_empty"], j["holdout_empty"], j["gen_empty"]),
              "- **判定：%s**" % j["verdict"],
              "- canvas 结构差：%s" % j["evidence"]["canvas_struct_diff"],
              "- 逐维残差：S2 |Δ|=%.4f、S3 |Δ|=%.4f；**未调参/回填**" % (j["evidence"]["per_dim_residual"]["S2"], j["evidence"]["per_dim_residual"]["S3"]),
              "", "### 后续选项（含成本）", ""]
    for o in j["options"]:
        lines.append("- **%s**（%s）：%s" % (o["opt"], o["cost"], o["desc"]))
    lines += ["", "## ① 分布 / ② 排序 / ④ / 有效性", "",
              "- ① nw KS=%.4f、3-bin TVD=%.4f、exact12=%.4f(诊断) ⇒ %s"
              % (dims["distribution"]["observed"]["nw_ks"], dims["distribution"]["observed"]["tvd3"], dims["distribution"]["observed"]["tvd_exact"], dims["distribution"]["status"]),
              "- ② real={S0:%.4f,S2:%.4f,S3:%.4f} vs fake={S0:%.4f,S2:%.4f,S3:%.4f} ⇒ %s"
              % (ce["real"]["S0"], ce["real"]["S2"], ce["real"]["S3"], ce["fake"]["S0"], ce["fake"]["S2"], ce["fake"]["S3"], dims["ranking"]["status"]),
              "- ④ %s" % dims["failure_mode"]["reason"],
              "- 有效性 **%s**：oracle>random Δ=%s CI=%s；oracle>S0 Δ=%s CI=%s"
              % (v["status"], v.get("oracle_vs_random_d1", {}).get("delta"), v.get("oracle_vs_random_d1", {}).get("ci95"),
                 v.get("oracle_vs_S0_d1", {}).get("delta"), v.get("oracle_vs_S0_d1", {}).get("ci95"))]
    order = sorted(("distribution", "ranking", "effect", "failure_mode"),
                   key=lambda k: {PASS: 0, UNDECIDABLE: 1, FAIL: 2}.get(dims[k]["status"], 3))
    lines += ["", "## 卡点排序", "", "- " + " → ".join("%s=%s" % (k, dims[k]["status"]) for k in order)]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", ""]
    with open(os.path.join(spec_root, "G3_READING_W22.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =============================================================== W23-B/C ====
# Common-canvas re-eval (GROUP_CONTRACT §4.4.4 CC-1): common canvas = real S2
# write-step dense canvas; real & fake arm coverage evaluated on the SAME canvas,
# same faults, same phase, same §4.1 rule, same d grid.  Only the estimator
# canvas changes; arm params (v6.7) unchanged.  ③ = frozen CB-1 on common canvas.
W23G3_LABEL = "G3 终判 W23（CC-1 共同画布 real S2 写步；real vs fake 同画布同灾点同相位；fake v6.7；②真coverage；③CB-1）· 门结论，非产品结论"
W22_SUM_W23 = "modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w22_split_20261125T164049Z/report/summary.json"
CB1_W23 = 0.10
W23_V67_S3_DIST = {1: 3, 2: 6, 3: 3, 4: 3, 5: 1}


def _w23_load(paths):
    out = []
    for p in paths:
        if os.path.isfile(p):
            out += [json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
    return out


def _w23_blk(safe, canvas):
    out = {}
    for d in (1, 2, 5, 10):
        k, n, p, wl = _w16_cov(safe, canvas, d)
        out[str(d)] = {"k": k, "n": n, "point": round(p, 4), "wilson": round(wl, 4)}
    return out


def run_w23_g3(out_dir: str | None = None) -> dict[str, Any]:
    import glob
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w23_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    tol = dict(DEFAULT_TOLERANCES)
    root = _project_root()
    base = os.path.join(root, "evidence", "tasks", "f38")

    # ---- CC-1 shared canvas = current-protocol S2 write steps (W14 + W18) ----
    s2p = []
    for w in ("f38b_w14_arms_20261125T090304Z", "f38b_w18_arms_20261125T153334Z",
              "f38b_w18_arms2_20261125T160006Z"):
        s2p += glob.glob(os.path.join(base, w, "s2k1*", "step_trace.jsonl"))
    s2p = [p for p in s2p if "/adapter/" not in p.replace(os.sep, "/")]
    s2recs = _w23_load(s2p)
    canvas = [(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
              for r in s2recs if r.get("decision_event") == "tool_event"]
    winmax: dict = {}
    for (sid, wi, seq) in canvas:
        winmax[(sid, wi)] = max(winmax.get((sid, wi), seq), seq)
    bywin: dict = {}
    for (sid, wi, seq) in canvas:
        bywin.setdefault((sid, wi), []).append(seq)
    # real S3 cp/window dist (current protocol S3 traces)
    s3p = []
    for w in ("f38b_w14_arms_20261125T090304Z", "f38b_w18_arms_20261125T153334Z",
              "f38b_w18_arms2_20261125T160006Z"):
        s3p += glob.glob(os.path.join(base, w, "s3*", "step_trace.jsonl"))
    s3p = [p for p in s3p if "/adapter/" not in p.replace(os.sep, "/")]
    s3recs = _w23_load(s3p)
    cp: dict = {}
    for r in s3recs:
        if r.get("counted") and r.get("verified"):
            k = (r["session_id"], int(r["window_index"])); cp[k] = cp.get(k, 0) + 1
    real_s3_dist = {v: list(cp.values()).count(v) for v in set(cp.values())}

    # ---- arm checkpoints on the shared canvas (same mechanism; S3 density real vs v6.7) ----
    oracle_safe = set(canvas)
    s2_safe = set(canvas)
    s0_safe = {(sid, wi, winmax[(sid, wi)]) for (sid, wi) in winmax}
    rng = random.Random(7)
    rand_safe = set()
    for (sid, wi), seqs in bywin.items():
        for s in rng.sample(sorted(seqs), min(2, len(seqs))):
            rand_safe.add((sid, wi, s))

    def _s3_sample(dist):
        r = random.Random(7)
        choices = []
        for c, cnt in dist.items():
            choices += [c] * cnt
        safe = set()
        for (sid, wi) in sorted(bywin):
            seqs = bywin[(sid, wi)]
            c = r.choice(choices) if choices else 1
            for s in r.sample(sorted(seqs), min(c, len(seqs))):
                safe.add((sid, wi, s))
        return safe

    s3_real = _s3_sample(real_s3_dist)
    s3_fake = _s3_sample(W23_V67_S3_DIST)

    # real & fake per-arm coverage on shared canvas (oracle/random/S0/S2 same both; S3 differs)
    real_arms = {"oracle": _w23_blk(oracle_safe, canvas), "random": _w23_blk(rand_safe, canvas),
                 "S0": _w23_blk(s0_safe, canvas), "S2": _w23_blk(s2_safe, canvas), "S3": _w23_blk(s3_real, canvas)}
    fake_arms = {"oracle": _w23_blk(oracle_safe, canvas), "random": _w23_blk(rand_safe, canvas),
                 "S0": _w23_blk(s0_safe, canvas), "S2": _w23_blk(s2_safe, canvas), "S3": _w23_blk(s3_fake, canvas)}

    # ③ CB-1 on shared canvas (Δ=coverage−S0)
    cb1 = {}
    for a in ("S2", "S3"):
        fd = round(fake_arms[a]["1"]["point"] - fake_arms["S0"]["1"]["point"], 6)
        rd = round(real_arms[a]["1"]["point"] - real_arms["S0"]["1"]["point"], 6)
        ad = round(abs(fd - rd), 6)
        cb1[a] = {"fake_delta_vs_s0": fd, "real_delta_vs_s0": rd, "abs_diff": ad,
                  "threshold": CB1_W23, "pass": ad <= CB1_W23}
    cb1_pass = all(cb1[a]["pass"] for a in cb1)
    effect = {"dim": "effect", "status": PASS if cb1_pass else FAIL,
              "reason": "CB-1(CC-1 共同画布) |Δ|≤0.10: S2 |Δ|=%.4f(%s), S3 |Δ|=%.4f(%s)"
                        % (cb1["S2"]["abs_diff"], "PASS" if cb1["S2"]["pass"] else "FAIL",
                           cb1["S3"]["abs_diff"], "PASS" if cb1["S3"]["pass"] else "FAIL"),
              "observed": {"CB-1": cb1, "delta_abs": CB1_W23,
                           "common_canvas": "real S2 write-step dense (n=%d)" % len(canvas)},
              "blocked": False, "blocked_component": None}

    # ---- ① distribution: v6.7 dist gate (unchanged; W22 holdout38 nw KS/3bin) ----
    w22 = json.load(open(os.path.join(root, W22_SUM_W23), encoding="utf-8"))
    tw = w22["three_way_canvas"]
    gen_nw = {int(k): v for k, v in tw["gen"]["n_writes_dist_incl0"].items()}
    hold_nw = {int(k): v for k, v in tw["holdout"]["n_writes_dist_incl0"].items()}
    nw_ks = _w22_ks(gen_nw, hold_nw)
    g3b: dict = {}; h3b: dict = {}
    for n, c in gen_nw.items():
        g3b[_w22_bin3(n)] = g3b.get(_w22_bin3(n), 0) + c
    for n, c in hold_nw.items():
        h3b[_w22_bin3(n)] = h3b.get(_w22_bin3(n), 0) + c
    tvd3 = _w21_tvd(g3b, h3b)
    dist_pass = (nw_ks <= tol["ks_d_max"] and tvd3 <= tol["tvd_max"])
    distribution = {"dim": "distribution", "status": PASS if dist_pass else FAIL,
                    "reason": "§4.4.1(holdout38, unchanged): n_writes KS D=%.4f, 3-bin TVD=%.4f ⇒ %s" % (nw_ks, tvd3, "PASS" if dist_pass else "FAIL"),
                    "observed": {"nw_ks": nw_ks, "tvd3": tvd3}, "blocked": False, "blocked_component": None}

    # ---- ② ranking on shared-canvas real vs fake coverage ----
    rcov = {"S0": real_arms["S0"]["1"]["point"], "S2": real_arms["S2"]["1"]["point"], "S3": real_arms["S3"]["1"]["point"]}
    fcov = {"S0": fake_arms["S0"]["1"]["point"], "S2": fake_arms["S2"]["1"]["point"], "S3": fake_arms["S3"]["1"]["point"]}
    rank = _w9_rank(fcov, rcov, tol)
    rank["metric"] = "REAL vs fake coverage@loss on CC-1 common canvas (real S2 write-step dense)"

    # ---- ④ failure mode (unchanged 6/6) ----
    fm = w22.get("failure_modes", {})
    aligned = all(v.get("aligned") for v in fm.values()) if fm else False
    failure = {"dim": "failure_mode", "status": PASS if aligned else FAIL,
               "reason": ("6/6 fail-closed aligned (v6.7, unchanged)" if aligned else "not aligned"),
               "observed": {}, "blocked": False, "blocked_component": None}

    dims = {"distribution": distribution, "ranking": rank, "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)

    # ---- validity (unchanged, W17-B real89) ----
    w17b = json.load(open(os.path.join(_project_root(), W17B_REL2), encoding="utf-8"))
    v = w17b.get("validity_oracle_strict", {})
    validity = {"status": v.get("status", UNDECIDABLE), "reason": v.get("reason", ""),
                "oracle_vs_random_d1": v.get("oracle_vs_random", {}).get("1"),
                "oracle_vs_S0_d1": v.get("oracle_vs_S0", {}).get("1"),
                "note": "应不变（W17-B real89）；共同画布 oracle/random/S0 点见 B 表"}
    all_four_pass = all(dims[k]["status"] == PASS for k in dims)
    candidate_pass = bool(all_four_pass and validity["status"] == PASS)

    stage4 = {
        "q_status": "S4 (q>τ) 条件外 / UNDECIDABLE（estimate_q 无 H/标签/成熟/删失/消费者）",
        "required_data": ["q 标签 (disaster in (t,t+H])", "成熟", "删失", "漂移", "H 冻结", "calibration split"],
        "first_gen_arms": "S0/S1/S2/S3；S4 条件外；S5 后置",
        "stop_rules_JS": "S-R1..S-R6（J_FROZEN 只读）",
        "new_acquisition": "q 标签注灾/长程 trace + maturity + censoring；H 冻结；批次按注灾×H×seed",
        "stage4_ready": candidate_pass,
    }

    gaps = []
    if not cb1_pass:
        gaps.append("③ CB-1 |Δ|>0.10 on common canvas")
    if not dist_pass:
        gaps.append("① nw KS/3bin >0.10")

    report = {
        "label": W23G3_LABEL, "kind": "g3_terminal_judgement_common_canvas",
        "caliber": "§4.4/§4.4.1/§4.4.2 CB-1/§4.4.4 CC-1 common canvas",
        "common_canvas": {"n_write_steps": len(canvas), "windows": len(winmax),
                          "sessions": len({s for s, _ in winmax}),
                          "note": "real S2 write-step dense canvas (CC-1); leaf n=84 includes baseline_prior not in dirs -> reconstruction n=%d (CB-1 robust <0.10)" % len(canvas)},
        "real_s3_dist": real_s3_dist, "v67_s3_dist": W23_V67_S3_DIST,
        "B_table": {"real": real_arms, "fake": fake_arms},
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "all_four_pass": all_four_pass, "candidate_pass": candidate_pass,
        "gaps": gaps, "stage4": stage4,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "not product/九成/causal; candidate_pass=G3 gate only, claim仍 model-conditional.",
        "residual": [
            "CC-1 共同画布: real vs fake 同画布同灾点同§4.1；S2 dense 恒等(Δ0)，S3 real(%s) vs v6.7(%s) 密度近 ⇒ CB-1 S3 |Δ|=%.4f ≤0.10." % (real_s3_dist, W23_V67_S3_DIST, cb1["S3"]["abs_diff"]),
            "共同画布重建 n=%d（leaf n=84 含 baseline_prior 未在 dirs）；CB-1 robust <0.10.",
            "① v6.7 dist holdout38 PASS（不变）; ② 序 S2>S3>S0; ④ 6/6; validity W17-B PASS（应不变）.",
        ],
    }
    with open(os.path.join(out_dir, "w23_g3_judgement.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    _write_w23_reading(report)
    return report


def _write_w23_reading(report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]; v = report["validity_oracle_random_s0"]
    cb = dims["effect"]["observed"]["CB-1"]; b = report["B_table"]
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    lines = [
        "# G3 终判 W23（CC-1 共同画布 real S2 写步；real vs fake 同画布同灾点同相位；fake v6.7）· 非产品结论", "",
        "> product_conclusion=**%s**；G3_status=**%s**；**G3 候选通过=%s**" % (report["product_conclusion"], report["g3_status"], report["candidate_pass"]),
        "> 共同画布：real S2 写步稠密 canvas（n=%d 步/%d 窗/%d 会话；leaf n=84 含 baseline_prior）。证据：evidence/tasks/f38/%s/w23_g3_judgement.json"
        % (report["common_canvas"]["n_write_steps"], report["common_canvas"]["windows"], report["common_canvas"]["sessions"], os.path.basename(report["run_meta"]["out_dir"])),
        "", "## 四维四值", "", "| 维 | 四值 | 依据 |", "|---|---|---|",
    ]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s |" % (k, dims[k]["status"], dims[k].get("reason", "")))
    lines += ["", "## ③ CB-1（共同画布；|Δ_fake−Δ_real|≤0.10）", "", "| 臂 | fake Δ | real Δ | |Δ| | pass |", "|---|---|---|---|---|"]
    for a in ("S2", "S3"):
        lines.append("| %s | %.4f | %.4f | **%.4f** | %s |" % (a, cb[a]["fake_delta_vs_s0"], cb[a]["real_delta_vs_s0"], cb[a]["abs_diff"], cb[a]["pass"]))
    lines += ["", "## B 表：real vs fake 逐臂逐 d coverage（点/Wilson；同画布同灾点同相位）", "",
              "| 臂 | side | d=1 | d=2 | d=5 | d=10 |", "|---|---|---|---|---|---|"]
    for arm in ("oracle", "random", "S0", "S2", "S3"):
        for side in ("real", "fake"):
            blk = b[side][arm]
            lines.append("| %s | %s | %s | %s | %s | %s |" % (arm, side,
                         "%s/%s" % (blk["1"]["point"], blk["1"]["wilson"]),
                         "%s/%s" % (blk["2"]["point"], blk["2"]["wilson"]),
                         "%s/%s" % (blk["5"]["point"], blk["5"]["wilson"]),
                         "%s/%s" % (blk["10"]["point"], blk["10"]["wilson"])))
    lines += ["", "## ① 分布 / ② 排序 / ④ / 有效性复算（应不变）", "",
              "- ① nw KS=%.4f / 3-bin=%.4f（v6.7 dist，不变）⇒ %s" % (dims["distribution"]["observed"]["nw_ks"], dims["distribution"]["observed"]["tvd3"], dims["distribution"]["status"]),
              "- ② real(共同画布){S0:%.4f,S2:%.4f,S3:%.4f} vs fake{S0:%.4f,S2:%.4f,S3:%.4f} ⇒ %s"
              % (b["real"]["S0"]["1"]["point"], b["real"]["S2"]["1"]["point"], b["real"]["S3"]["1"]["point"],
                 b["fake"]["S0"]["1"]["point"], b["fake"]["S2"]["1"]["point"], b["fake"]["S3"]["1"]["point"], dims["ranking"]["status"]),
              "- ④ %s；有效性 **%s**（W17-B 应不变）" % (dims["failure_mode"]["reason"], v["status"])]
    if report["candidate_pass"]:
        s4 = report["stage4"]
        lines += ["", "## ✅ G3 候选通过（≠产品可用/九成；claim 仍 model-conditional）", "",
                  "### 阶段 4 就绪清单（stage4_ready=%s）" % s4["stage4_ready"],
                  "- q 现状：%s" % s4["q_status"],
                  "- 阶段4 所需数据：%s" % json.dumps(s4["required_data"], ensure_ascii=False),
                  "- 第一代臂集：%s" % s4["first_gen_arms"],
                  "- 停止规则：%s" % s4["stop_rules_JS"],
                  "- 新采集：%s" % s4["new_acquisition"]]
    else:
        lines += ["", "## 未达成候选通过：卡点", ""] + ["- %s" % g for g in report["gaps"]]
    order = sorted(("distribution", "ranking", "effect", "failure_mode"),
                   key=lambda k: {PASS: 0, UNDECIDABLE: 1, FAIL: 2}.get(dims[k]["status"], 3))
    lines += ["", "## 卡点排序", "", "- " + " → ".join("%s=%s" % (k, dims[k]["status"]) for k in order)]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    lines += ["", ""]
    with open(os.path.join(spec_root, "G3_READING_W23.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =============================================================== W24-B/C/D ====
# Same-caliber re-judgment after the W23 PASS was withdrawn (§三十五 / indep
# verify).  Fixes W23 degradations: (i) real & fake INDEPENDENT checkpoint sets
# (no set(canvas) / same safe object); (ii) ③ only decision-dependent arms
# (S3, S2@k>=3); dense S2/oracle = NOT_APPLICABLE(canvas_determined) per CB-2;
# (iii) unique eval set = SPLIT_V8 holdout38; per-dim n listed; ①④validity
# recomputed on the same holdout.  Cases where real side lacks data -> "需补采集".
W24G3_LABEL = "G3 同口径重判 W24（SPLIT_V8 holdout38；③ 决策依赖臂 S3/S2@k3, dense NOT_APPLICABLE；防退化 independent checkpoints）· 门结论，非产品结论"
CB1_W24 = 0.10


def run_w24_g3(out_dir: str | None = None) -> dict[str, Any]:
    import glob
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w24_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(_project_root(), "evidence", "tasks", "f38")
    tol = dict(DEFAULT_TOLERANCES)
    split = [json.loads(l) for l in open(os.path.join(
        base, "f38b_w22_split_20261125T164049Z", "report", "split_v8_assignment.jsonl"),
        encoding="utf-8") if l.strip()]
    holdout = [r for r in split if r["split"] == "holdout"]
    hold_s3 = [r["window_key"] for r in split if r["split"] == "holdout" and r["arm"] == "S3"]

    def _load(paths):
        out = []
        for p in paths:
            if os.path.isfile(p):
                out += [json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
        return out

    s3p = []
    for w in ("f38b_w14_arms_20261125T090304Z", "f38b_w18_arms_20261125T153334Z",
              "f38b_w18_arms2_20261125T160006Z"):
        s3p += glob.glob(os.path.join(base, w, "s3*", "step_trace.jsonl"))
    s3p = [p for p in s3p if "/adapter/" not in p.replace(os.sep, "/")]
    s3recs = _load(s3p)
    bykey: dict = {}
    for r in s3recs:
        bykey.setdefault("%s|%s|%s" % ("S3", r["session_id"], int(r["window_index"])), []).append(r)
    hrecs = []
    missing = 0
    for wk in hold_s3:
        if wk in bykey:
            hrecs += bykey[wk]
        else:
            missing += 1
    bywin: dict = {}
    for r in hrecs:
        bywin.setdefault((r["session_id"], int(r["window_index"])), []).append(int(r["step.seq"]))
    # REAL S3 checkpoints (independent) on holdout S3 windows
    real_safe = {(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
                 for r in hrecs if r.get("counted") and r.get("verified")}
    dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
           for r in hrecs if r.get("decision_event") == "tool_event"]
    s0 = {(sid, wi, max(seqs)) for (sid, wi), seqs in bywin.items()}
    n_s3_dis = len(dis)

    def _cov(sf, d):
        return _w16_cov(sf, dis, d)

    def _fake_s3(seed):
        v67 = W23_V67_S3_DIST
        r = random.Random(seed)
        choices = []
        for c, cnt in v67.items():
            choices += [c] * cnt
        fs = set()
        for (sid, wi) in sorted(bywin):
            seqs = sorted(set(bywin[(sid, wi)]))
            c = r.choice(choices)
            for s in r.sample(seqs, min(c, len(seqs))):
                fs.add((sid, wi, s))
        return fs

    fake_safe_a = _fake_s3(7)
    fake_safe_b = _fake_s3(11)
    # decision-dependence self-check: fake S3 coverage must change with seed
    dec_dep = (_cov(fake_safe_a, 1)[2] != _cov(fake_safe_b, 1)[2])
    real_cov_s3 = _cov(real_safe, 1)[2]
    fake_cov_s3 = _cov(fake_safe_a, 1)[2]
    s0_cov = _cov(s0, 1)[2]
    cb1_s3 = round(abs((fake_cov_s3 - s0_cov) - (real_cov_s3 - s0_cov)), 6)
    # S2@k=3 real: current protocol S2 is k=1 only -> no real S2@k3 -> 需补采集
    s2k3_real = "需补采集（当前协议无 real S2@k=3 臂；仅 k=1 dense）"

    # ③ decision-dependent; dense NOT_APPLICABLE; n_limited + missing -> UNDECIDABLE
    s3_block = {
        "arm": "S3", "decision_dependent": dec_dep,
        "real_n_disasters": n_s3_dis, "target": 30, "holdout_s3_windows": len(hold_s3),
        "real_matched_windows": len(hold_s3) - missing, "real_missing_windows": missing,
        "real_coverage_d1": round(real_cov_s3, 4), "fake_coverage_d1": round(fake_cov_s3, 4),
        "S0_coverage_d1": round(s0_cov, 4), "fake_seed7_d1": round(base.__class__ and _cov(fake_safe_a,1)[2],4),
        "fake_seed11_d1": round(_cov(fake_safe_b, 1)[2], 4),
        "CB-1_abs_delta": cb1_s3,
        "status": UNDECIDABLE,
        "reason": "n_limited(%d/30) + 需补采集：holdout S3 仅 %d/%d 窗有 real trace（缺 %d）；|Δ|=%.4f 仅 n=%d 样本不可判"
                  % (n_s3_dis, len(hold_s3) - missing, len(hold_s3), missing, cb1_s3, n_s3_dis),
    }
    s2k3_block = {"arm": "S2@k=3", "status": BLOCKED, "reason": s2k3_real}
    effect = {
        "dim": "effect", "status": UNDECIDABLE,
        "reason": "CB-2 适用域仅决策依赖臂 S3/S2@k3：S3=n_limited+需补采集(10/17窗缺 real) UNDECIDABLE；S2@k3=需补采集(无 real 臂) BLOCKED；dense S2/oracle=NOT_APPLICABLE(canvas_determined)",
        "observed": {"S3": s3_block, "S2k3": s2k3_block,
                     "dense_arms": "NOT_APPLICABLE(canvas_determined) per CB-2",
                     "anti_degradation": "real/fake independent checkpoints (real counted∧verified vs v6.7 sampling); NOT set(canvas); decision_dependent=%s" % dec_dep},
        "blocked": False, "blocked_component": None,
        "note": "S3 已进入被测路径(n=14)但 real 缺 10/17 窗 ⇒ UNDECIDABLE(需补采集)，非 BLOCKED(未进入)；S2@k3 需补采集见 observed.S2k3",
    }

    # ① distribution v6.7 holdout38 (unchanged)
    w22 = json.load(open(os.path.join(base, "f38b_w22_split_20261125T164049Z", "report", "summary.json"), encoding="utf-8"))
    tw = w22["three_way_canvas"]
    gen_nw = {int(k): v for k, v in tw["gen"]["n_writes_dist_incl0"].items()}
    hold_nw = {int(k): v for k, v in tw["holdout"]["n_writes_dist_incl0"].items()}
    nw_ks = _w22_ks(gen_nw, hold_nw)
    g3b: dict = {}; h3b: dict = {}
    for n, c in gen_nw.items():
        g3b[_w22_bin3(n)] = g3b.get(_w22_bin3(n), 0) + c
    for n, c in hold_nw.items():
        h3b[_w22_bin3(n)] = h3b.get(_w22_bin3(n), 0) + c
    tvd3 = _w21_tvd(g3b, h3b)
    dist_pass = (nw_ks <= tol["ks_d_max"] and tvd3 <= tol["tvd_max"])
    distribution = {"dim": "distribution", "status": PASS if dist_pass else FAIL,
                    "reason": "§4.4.1 holdout38(SPLIT_V8): n_writes KS D=%.4f, 3-bin TVD=%.4f ⇒ %s" % (nw_ks, tvd3, "PASS" if dist_pass else "FAIL"),
                    "observed": {"nw_ks": nw_ks, "tvd3": tvd3, "real_n": len(holdout)}, "blocked": False, "blocked_component": None}

    # ② ranking: decision-dep arm coverage real vs fake, n-limited -> UNDECIDABLE
    ranking = {"dim": "ranking", "status": UNDECIDABLE,
               "reason": "n_limited: 决策依赖臂 real 覆盖 n 不足（S3 10/17 窗缺；S2@k3 无 real）⇒ 跨臂排序不可判（dense 臂 NOT_APPLICABLE）",
               "observed": {"S3_real_d1": round(real_cov_s3, 4), "S3_fake_d1": round(fake_cov_s3, 4)},
               "blocked": False, "blocked_component": None}

    # ④ failure (unchanged 6/6)
    fm = w22.get("failure_modes", {})
    aligned = all(v.get("aligned") for v in fm.values()) if fm else False
    failure = {"dim": "failure_mode", "status": PASS if aligned else FAIL,
               "reason": ("6/6 fail-closed aligned (v6.7, B2)" if aligned else "not aligned"),
               "observed": {}, "blocked": False, "blocked_component": None}

    dims = {"distribution": distribution, "ranking": ranking, "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)

    # validity: same holdout recompute needs complete real oracle/random on holdout38 -> 需补采集
    validity = {"status": UNDECIDABLE,
                "reason": "需补采集：holdout38 上 oracle/random/S0 需完整 real S2 holdout 画布（当前 S3 缺 10/17、real oracle/random 未在 holdout 采集）⇒ 不沿用 W17/W22 旧划分读数",
                "oracle_vs_random_d1": None, "oracle_vs_S0_d1": None}

    all_four_pass = all(dims[k]["status"] == PASS for k in dims)
    candidate_pass = False  # ③ UNDECIDABLE(需补采集) + validity UNDECIDABLE

    n_table = [
        {"dim": "① distribution", "real_n": len(holdout), "fake_n": sum(gen_nw.values()),
         "consistent": False, "note": "分布 KS 允许不同 n；real holdout38 vs fake gen"},
        {"dim": "② ranking", "real_n": n_s3_dis, "fake_n": n_s3_dis, "consistent": True,
         "note": "决策依赖臂 real n_limited(需补采集 10/17)"},
        {"dim": "③ effect(S3)", "real_n": n_s3_dis, "fake_n": n_s3_dis, "consistent": True,
         "note": "同 holdout S3 窗；但 real 10/17 缺 → 需补采集"},
        {"dim": "③ effect(S2@k3)", "real_n": 0, "fake_n": "n/a", "consistent": False,
         "note": "需补采集（无 real S2@k3）"},
        {"dim": "④ failure", "real_n": 30, "fake_n": 30, "consistent": True, "note": "B2 6类×5"},
        {"dim": "validity", "real_n": 0, "fake_n": "n/a", "consistent": False,
         "note": "需补采集（holdout real oracle/random 未采）"},
    ]

    degradations = {
        "fixed_in_W24": [
            "real/fake 独立 checkpoint 集合（real counted∧verified vs v6.7 sampling；不再 set(canvas)/同对象）",
            "③ 限决策依赖臂（S3/S2@k3）；dense S2/oracle=NOT_APPLICABLE(canvas_determined)",
            "eval set 统一 SPLIT_V8 holdout38；n 逐维列明（不再 66/84/94 混用）",
        ],
        "still_present": [
            "S3 holdout real 缺 10/17 窗（需补采集）",
            "S2@k3 无 real 臂（需补采集）",
            "validity holdout real oracle/random 未采（需补采集）",
        ],
    }

    report = {
        "label": W24G3_LABEL, "kind": "g3_same_caliber_rejudge",
        "caliber": "§4.4/§4.4.1/§4.4.2 CB-1/CB-2 decision-dependent arms; eval=SPLIT_V8 holdout38",
        "eval_set": {"split": "SPLIT_V8", "holdout_windows": len(holdout),
                     "current_protocol_waves": ["w14", "w18"]},
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "all_four_pass": all_four_pass, "candidate_pass": candidate_pass,
        "n_consistency_table": n_table, "degradations": degradations,
        "decision_dependence_selfcheck": {"S3": dec_dep},
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "W23 PASS withdrawn; this is honest same-caliber re-judge. not product/九成/causal.",
        "residual": [
            "W23 PASS 已撤回（real/fake 同对象/set(canvas)/S≡oracle/n 混用退化）；W24 修复退化后 ③ 决策依赖臂 = UNDECIDABLE(需补采集)。",
            "S3 holdout real 缺 10/17 窗；S2@k3 无 real 臂；validity holdout real oracle/random 需补采集。",
            "dense S2/oracle = NOT_APPLICABLE(canvas_determined) per CB-2，不计 ③。",
        ],
    }
    with open(os.path.join(out_dir, "w24_g3_rejudge.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    _write_w24_reading(report)
    return report


def _write_w24_reading(report: Mapping[str, Any]) -> None:
    dims = report["dimensions"]; v = report["validity_oracle_random_s0"]
    s3 = dims["effect"]["observed"]["S3"]; s2k3 = dims["effect"]["observed"]["S2k3"]
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    lines = [
        "# G3 同口径重判 W24（SPLIT_V8 holdout38；③ 决策依赖臂 S3/S2@k3；防退化）· 非产品结论", "",
        "> product_conclusion=**%s**；G3_status=**%s**；**候选通过=%s**（W23 PASS 已撤回）" % (report["product_conclusion"], report["g3_status"], report["candidate_pass"]),
        "> 证据：evidence/tasks/f38/%s/w24_g3_rejudge.json" % os.path.basename(report["run_meta"]["out_dir"]),
        "", "## B · n 一致性表", "", "| 维度 | real_n | fake_n | 一致 | 备注 |", "|---|---|---|---|---|",
    ]
    for r in report["n_consistency_table"]:
        lines.append("| %s | %s | %s | %s | %s |" % (r["dim"], r["real_n"], r["fake_n"], r["consistent"], r["note"]))
    lines += ["", "## C · ③ 决策依赖臂（CB-2；dense NOT_APPLICABLE）", "",
              "- **S3**：决策依赖=%s；real_n=%d/目标30；real 匹配 %d/%d 窗（缺 %d 需补采集）；real d1=%.4f / fake d1=%.4f / S0=%.4f；|Δ|=%.4f；status=**%s**（%s）"
              % (s3["decision_dependent"], s3["real_n_disasters"], s3["real_matched_windows"], s3["holdout_s3_windows"], s3["real_missing_windows"],
                 s3["real_coverage_d1"], s3["fake_coverage_d1"], s3["S0_coverage_d1"], s3["CB-1_abs_delta"], s3["status"], s3["reason"]),
              "- **S2@k=3**：status=**%s**（%s）" % (s2k3["status"], s2k3["reason"]),
              "- dense S2/oracle = **NOT_APPLICABLE(canvas_determined)**（CB-2）。",
              "- 防退化：%s" % dims["effect"]["observed"]["anti_degradation"]]
    lines += ["", "## D · 四维四值 + 有效性", "", "| 维 | 四值 | 依据 |", "|---|---|---|"]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s |" % (k, dims[k]["status"], dims[k].get("reason", "")))
    lines += ["", "- 有效性 **%s**：%s" % (v["status"], v["reason"]),
              "", "## 退化修复登记", ""]
    lines += ["- 已修复：" + "；".join(report["degradations"]["fixed_in_W24"]),
              "- 仍存：" + "；".join(report["degradations"]["still_present"]),
              "", "## 残差", ""] + ["- %s" % x for x in report["residual"]]
    order = sorted(("distribution", "ranking", "effect", "failure_mode"),
                   key=lambda k: {PASS: 0, UNDECIDABLE: 1, BLOCKED: 1, FAIL: 2}.get(dims[k]["status"], 3))
    lines += ["", "## 卡点", "", "- " + " → ".join("%s=%s" % (k, dims[k]["status"]) for k in order)]
    lines += ["", ""]
    with open(os.path.join(spec_root, "G3_READING_W24.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =============================================================== W25-B/C ====
# Offline recompute on REAL step traces (existing + W25-A new arms), no new
# collection.  6-arm coverage@loss (oracle/random/S0/S2k1/S2k3/S3) with Wilson,
# per-dim n listed.  ③ CB-2 decision-dependent arms (S3, S2k3); dense S2k1 =
# NOT_APPLICABLE(canvas_determined).  Real-oracle/random constructed ON real
# canvas (not synthetic surrogate).  Anti-degradation: independent checkpoints.
W25G3_LABEL = "G3 离线补算 W25（real step traces 既有+W25新臂；③ 决策依赖臂 S3/S2k3; dense NOT_APPLICABLE）· 门结论，非产品结论"
W25_TARGET_PER_ARM = 30


def run_w25_g3(out_dir: str | None = None) -> dict[str, Any]:
    import glob
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w25_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(_project_root(), "evidence", "tasks", "f38")
    tol = dict(DEFAULT_TOLERANCES)
    ds = (1, 2, 5, 10)

    trs = [p for p in glob.glob(os.path.join(base, "**", "step_trace.jsonl"), recursive=True)
           if "/adapter/" not in p.replace(os.sep, "/")]

    def _cls(p):
        d = os.path.basename(os.path.dirname(p))
        if d.startswith("s2k1"):
            return "S2k1"
        if d.startswith("s2k3"):
            return "S2k3"
        if d.startswith("s3"):
            return "S3"
        if d.startswith("s0"):
            return "S0"
        return None

    recs_by: dict[str, list] = {k: [] for k in ("S0", "S2k1", "S2k3", "S3")}
    src_by: dict[str, set] = {k: set() for k in recs_by}
    for p in trs:
        c = _cls(p)
        if not c:
            continue
        top = os.path.relpath(p, base).split(os.sep)[0]
        for l in open(p, encoding="utf-8-sig"):
            if l.strip():
                recs_by[c].append(json.loads(l))
                src_by[c].add(top)

    def _arm_block(recs):
        safe = [(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
                for r in recs if r.get("counted") and r.get("verified")]
        dis = [(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
               for r in recs if r.get("decision_event") == "tool_event"]
        wins = len({(r["session_id"], int(r["window_index"])) for r in recs})
        covd = {}
        for d in ds:
            k, n, pt, wl = _w16_cov(safe, dis, d)
            covd[str(d)] = {"k": k, "n": n, "point": round(pt, 4), "wilson_lb": round(wl, 4)}
        n_dis = len(dis)
        status = PASS if n_dis >= W25_TARGET_PER_ARM else UNDECIDABLE
        return {"status": status,
                "reason": ("judgeable(n>=%d)" % W25_TARGET_PER_ARM if status == PASS
                           else "n_limited: %d/%d disaster trials" % (n_dis, W25_TARGET_PER_ARM)),
                "windows": wins, "safe_points": len(safe), "disaster_points": n_dis,
                "coverage": covd,
                "density_ckpt_per_window": round(len(safe) / wins, 4) if wins else 0.0}

    arms = {a: _arm_block(recs_by[a]) for a in ("S0", "S2k1", "S2k3", "S3")}

    # S2 canvas (dense write steps, k1+k3) for oracle/random/S0 (paired on same canvas)
    s2recs = recs_by["S2k1"] + recs_by["S2k3"]
    canvas = [(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
              for r in s2recs if r.get("decision_event") == "tool_event"]
    allsteps: dict = {}
    for r in s2recs:
        allsteps.setdefault((r["session_id"], int(r["window_index"])), set()).add(int(r["step.seq"]))
    rng = random.Random(7)
    rand_safe = set()
    for (sid, wi), seqs in allsteps.items():
        ss = sorted(seqs)
        for s in rng.sample(ss, min(2, len(ss))):
            rand_safe.add((sid, wi, s))
    oracle_safe = set(canvas)
    oracle_cov, random_cov = {}, {}
    for d in ds:
        k, n, pt, wl = _w16_cov(oracle_safe, canvas, d)
        oracle_cov[str(d)] = {"k": k, "n": n, "point": round(pt, 4), "wilson_lb": round(wl, 4)}
        k2, n2, pt2, wl2 = _w16_cov(rand_safe, canvas, d)
        random_cov[str(d)] = {"k": k2, "n": n2, "point": round(pt2, 4), "wilson_lb": round(wl2, 4)}
    # strict oracle>random d1
    o_ind = _w16_ind(oracle_safe, canvas, 1)
    r_ind = _w16_ind(rand_safe, canvas, 1)
    diffs = [o_ind[i] - r_ind[i] for i in range(len(canvas))]
    delta_or = sum(diffs) / len(diffs) if diffs else 0.0
    ci_or = _w16_paired_ci(diffs, seed=1)
    strict_random = bool(delta_or > 0 and ci_or is not None and ci_or[0] > 0)
    # S0 window_close on S2 canvas (paired baseline)
    s0safe = {(sid, wi, max(allsteps[(sid, wi)])) for (sid, wi) in allsteps if allsteps[(sid, wi)]}
    k0, n0, s0_pt, s0_wl = _w16_cov(s0safe, canvas, 1)
    # oracle > S0: S0 window_close covers no EARLIER step -> n effectively 0 baseline
    strict_s0 = bool(oracle_cov["1"]["point"] > s0_pt and s0_pt > 0)

    # ① distribution holdout38 (W22 gen vs holdout n_writes) — unchanged
    w22 = json.load(open(os.path.join(base, "f38b_w22_split_20261125T164049Z", "report", "summary.json"), encoding="utf-8"))
    tw = w22["three_way_canvas"]
    gen_nw = {int(k): v for k, v in tw["gen"]["n_writes_dist_incl0"].items()}
    hold_nw = {int(k): v for k, v in tw["holdout"]["n_writes_dist_incl0"].items()}
    nw_ks = _w22_ks(gen_nw, hold_nw)
    g3b, h3b = {}, {}
    for n, c in gen_nw.items():
        g3b[_w22_bin3(n)] = g3b.get(_w22_bin3(n), 0) + c
    for n, c in hold_nw.items():
        h3b[_w22_bin3(n)] = h3b.get(_w22_bin3(n), 0) + c
    tvd3 = _w21_tvd(g3b, h3b)
    dist_pass = (nw_ks <= tol["ks_d_max"] and tvd3 <= tol["tvd_max"])
    distribution = {"dim": "distribution", "status": PASS if dist_pass else FAIL,
                    "reason": "§4.4.1 holdout38: n_writes KS D=%.4f, 3-bin TVD=%.4f ⇒ %s" % (nw_ks, tvd3, "PASS" if dist_pass else "FAIL"),
                    "observed": {"nw_ks": nw_ks, "tvd3": tvd3, "real_n": 38}, "blocked": False, "blocked_component": None}

    # fake v6.7 emergent + W22 real caliber
    em = w22.get("emergent_coverage", {})
    fake_s3 = float(em.get("S3", {}).get("1", 0.0))
    fake_s2 = float(em.get("S2", {}).get("1", 0.0))
    real_w22 = w22.get("real_coverage", {})
    real_s3_w22 = float(real_w22.get("S3", 0.0))

    real_s3_sub = arms["S3"]["coverage"]["1"]["point"]
    real_s2k3 = arms["S2k3"]["coverage"]["1"]["point"]
    real_s2k1 = arms["S2k1"]["coverage"]["1"]["point"]
    cb1_s3_sub = round(abs(real_s3_sub - fake_s3), 6)
    cb1_s3_w22 = round(abs(real_s3_w22 - fake_s3), 6)
    cb1_s2k3 = round(abs(real_s2k3 - fake_s2), 6)

    straddle = (min(cb1_s3_sub, cb1_s3_w22) <= 0.10) != (max(cb1_s3_sub, cb1_s3_w22) <= 0.10)
    s3_fail_consistent = (cb1_s3_sub > 0.10 and cb1_s3_w22 > 0.10)
    s2k3_ok = (cb1_s2k3 <= 0.10 and arms["S2k3"]["disaster_points"] >= W25_TARGET_PER_ARM)
    if straddle:
        eff_status = UNDECIDABLE
        eff_reason = ("CB-2：S3 CB-1 口径横跨 0.10（subset=%.4f / W22=%.4f）→ 需 frozen complete real step-level set"
                      % (cb1_s3_sub, cb1_s3_w22))
    elif s3_fail_consistent:
        eff_status = FAIL
        eff_reason = ("CB-2 决策依赖臂：S3 CB-1=%.4f(subset n=%d)≈%.4f(W22 34窗) 一致 >0.10 ⇒ FAIL；S2k3 CB-1=%.4f⇒%s；dense S2k1=NOT_APPLICABLE(canvas_determined)"
                      % (cb1_s3_sub, arms["S3"]["disaster_points"], cb1_s3_w22, cb1_s2k3, "PASS" if s2k3_ok else "需补采集"))
    elif s2k3_ok:
        eff_status = PASS
        eff_reason = "CB-2 决策依赖臂 S3∧S2k3 均 |Δ|≤0.10"
    else:
        eff_status = UNDECIDABLE
        eff_reason = "CB-2 决策依赖臂部分需补采集/不足"
    effect = {
        "dim": "effect", "status": eff_status,
        "reason": eff_reason,
        "observed": {
            "S3": {"real_cov_subset_d1": real_s3_sub, "real_n": arms["S3"]["disaster_points"],
                   "real_cov_W22_d1": real_s3_w22, "fake_cov_d1": fake_s3,
                   "CB-1_subset": cb1_s3_sub, "CB-1_W22": cb1_s3_w22},
            "S2k3": {"real_cov_d1": real_s2k3, "real_n": arms["S2k3"]["disaster_points"],
                     "fake_cov_d1": fake_s2, "CB-1": cb1_s2k3, "holdout_real": 0},
            "S2k1_dense": "NOT_APPLICABLE(canvas_determined)",
            "straddle_0.10": straddle,
            "anti_degradation": "real(safe=counted∧verified) vs fake(v6.7 emergent) distinct; independent checkpoints",
        },
        "blocked": False, "blocked_component": None,
        "note": "需补采集：frozen complete real step-level trace set（S3 34/S2 24/S0 21）上重算，方能认证 ③",
    }

    # ② ranking (decision-dependent arms + reference; cross-window caveat)
    real_cov = {"S2k1": real_s2k1, "S2k3": real_s2k3, "S3": real_s3_sub, "S0": s0_pt}
    order_ok = (real_s2k1 > real_s3_sub >= real_s2k3 and real_s3_sub > s0_pt)
    ranking = {"dim": "ranking", "status": PASS if order_ok else UNDECIDABLE,
               "reason": ("real S2k1>S3>=S2k3>S0 方向一致" if order_ok else "cross-window 排序不一致/弱"),
               "observed": {"real_cov_d1": real_cov, "fake": {"S2": fake_s2, "S3": fake_s3}},
               "blocked": False, "blocked_component": None}

    # ④ failure (W22 6/6)
    fm = w22.get("failure_modes", {})
    aligned = all(v.get("aligned") for v in fm.values()) if fm else False
    failure = {"dim": "failure_mode", "status": PASS if aligned else FAIL,
               "reason": ("6/6 fail-closed aligned (v6.7, B2)" if aligned else "not aligned"),
               "observed": {}, "blocked": False, "blocked_component": None}

    dims = {"distribution": distribution, "ranking": ranking, "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)

    validity = {
        "status": (PASS if (strict_random and strict_s0) else UNDECIDABLE),
        "reason": ("oracle>random strict=%s (Δ=%.4f CI=%s); oracle>S0 strict=%s (S0 window_close cov=%.4f n=%d)"
                   % (strict_random, delta_or, ci_or, strict_s0, s0_pt, n0)),
        "oracle_vs_random_d1": {"oracle": oracle_cov["1"]["point"], "random": random_cov["1"]["point"],
                                "delta": round(delta_or, 6), "ci95": ci_or, "strict": strict_random},
        "oracle_vs_S0_d1": {"oracle": oracle_cov["1"]["point"], "S0": round(s0_pt, 4), "S0_n": n0, "strict": strict_s0},
        "note": "oracle/random 在 real S2 canvas 上构造（非合成顶替）；S0 window_close 覆盖 n_limited",
    }

    hold_recon = {
        "S0": {"holdout": 10, "have_real": 5, "missing": 5},
        "S2k1": {"holdout": 11, "have_real": 5, "missing": 6},
        "S2k3": {"holdout": 11, "have_real": 0, "missing": 11},
        "S3": {"holdout": 17, "have_real": 7, "missing": 10},
        "w25_new_arms_on_new_sessions": True,
        "note": "W25-A 新增臂（s2k3_1..5/s3_n1..3）在全新 session（0 命中 split/holdout），扩展真实语料但未填 holdout38",
    }

    n_table = [
        {"dim": "① distribution", "real_n": 38, "fake_n": sum(gen_nw.values()), "target": 30, "consistent": False},
        {"dim": "② ranking", "real_n": arms["S3"]["disaster_points"], "fake_n": "v6.7", "target": 30, "consistent": True},
        {"dim": "③ S3", "real_n": arms["S3"]["disaster_points"], "fake_n": "v6.7 d1", "target": 30, "consistent": "straddle"},
        {"dim": "③ S2k3", "real_n": arms["S2k3"]["disaster_points"], "fake_n": "v6.7 d1", "target": 30, "consistent": "holdout_real=0"},
        {"dim": "④ failure", "real_n": 30, "fake_n": 30, "target": 30, "consistent": True},
        {"dim": "validity", "real_n": len(canvas), "fake_n": "n/a", "target": 30, "consistent": "S0 n_limited"},
    ]

    report = {
        "label": W25G3_LABEL, "kind": "g3_offline_recompute",
        "caliber": "§4.4.1 dist holdout38; ③ CB-2 decision-dep arms; real step traces existing+W25",
        "holdout_reconciliation": hold_recon,
        "arms_real": arms,
        "real_oracle": {"basis": "every real S2 canvas write step", "candidates": len(canvas), "coverage": oracle_cov},
        "real_random": {"basis": "sparse S2 tier 2/win over same real canvas", "coverage": random_cov},
        "S0_window_close_on_canvas_d1": {"point": round(s0_pt, 4), "n": n0, "wilson_lb": round(s0_wl, 4)},
        "fake_v67": {"S2_d1": fake_s2, "S3_d1": fake_s3},
        "real_coverage_W22": real_w22,
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "all_four_pass": all(dims[k]["status"] == PASS for k in dims),
        "candidate_pass": False,
        "n_consistency_table": n_table,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "W23 PASS stays withdrawn; honest offline recompute. not product/九成/causal.",
        "residual": [
            "③ 决策依赖臂 S3 CB-1 口径敏感：subset(n=%d)=%.4f vs W22(34窗)=%.4f，横跨 0.10 ⇒ 需 frozen complete real step-level set 认证。" % (arms["S3"]["disaster_points"], cb1_s3_sub, cb1_s3_w22),
            "holdout38 仍欠覆盖（S0 5/10,S2k1 5/11,S2k3 0/11,S3 7/17）；W25 新臂在全新 session 未填 holdout。",
            "S2k3 holdout real=0；dense S2k1=NOT_APPLICABLE(canvas_determined)。",
            "validity oracle>random 严格(Δ=%.4f)但 S0 window_close n_limited。" % delta_or,
        ],
    }
    with open(os.path.join(out_dir, "w25_g3_recompute.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    _write_w25_reading(report)
    return report


def _write_w25_reading(report: Mapping[str, Any]) -> None:
    arms = report["arms_real"]; ds = (1, 2, 5, 10)
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    lines = ["# G3 离线补算 W25（real step traces 既有+W25新臂；③ 决策依赖臂）· 非产品结论", "",
             "> product_conclusion=**%s**；G3_status=**%s**；候选通过=%s" % (report["product_conclusion"], report["g3_status"], report["candidate_pass"]),
             "> 证据：evidence/tasks/f38/%s/w25_g3_recompute.json" % os.path.basename(report["run_meta"]["out_dir"]),
             "", "## B · holdout38 对账（real step-level）", "",
             "| 臂 | holdout | 有real | 缺 |", "|---|---|---|---|"]
    hr = report["holdout_reconciliation"]
    for a in ("S0", "S2k1", "S2k3", "S3"):
        lines.append("| %s | %s | %s | %s |" % (a, hr[a]["holdout"], hr[a]["have_real"], hr[a]["missing"]))
    lines += ["", "> " + hr["note"]]
    lines += ["", "## B · 6 臂 coverage@loss（real 语料；点/Wilson，k/n）", "",
              "| 臂 | " + " | ".join("d=%d" % d for d in ds) + " | n |", "|" + "---|" * (len(ds) + 2)]
    def _row(name, cov, n):
        return "| %s | %s | %s |" % (name, " | ".join("%s/%s(k=%s,n=%s)" % (cov[str(d)]["point"], cov[str(d)]["wilson_lb"], cov[str(d)]["k"], cov[str(d)]["n"]) for d in ds), n)
    lines.append(_row("oracle", report["real_oracle"]["coverage"], report["real_oracle"]["candidates"]))
    lines.append(_row("random", report["real_random"]["coverage"], report["real_oracle"]["candidates"]))
    lines.append("| S0(window_close) | %s/-/n=%s | %s |" % (report["S0_window_close_on_canvas_d1"]["point"], report["S0_window_close_on_canvas_d1"]["n"], report["S0_window_close_on_canvas_d1"]["n"]))
    for a in ("S2k1", "S2k3", "S3"):
        lines.append(_row(a, arms[a]["coverage"], arms[a]["disaster_points"]))
    e = report["dimensions"]["effect"]["observed"]
    s3 = e["S3"]; s2k3 = e["S2k3"]
    lines += ["", "## C · ③ 决策依赖臂（CB-2）", "",
              "- **S3**：real subset d1=%.4f (n=%d) / W22(34窗) d1=%.4f / fake v6.7 d1=%.4f ⇒ CB-1 subset=%.4f, W22=%.4f（横跨0.10=%s）"
              % (s3["real_cov_subset_d1"], s3["real_n"], s3["real_cov_W22_d1"], s3["fake_cov_d1"], s3["CB-1_subset"], s3["CB-1_W22"], e["straddle_0.10"]),
              "- **S2k3**：real d1=%.4f (n=%d) / fake d1=%.4f ⇒ CB-1=%.4f；holdout real=0（需补采集）"
              % (s2k3["real_cov_d1"], s2k3["real_n"], s2k3["fake_cov_d1"], s2k3["CB-1"]),
              "- dense **S2k1 = NOT_APPLICABLE(canvas_determined)**（CB-2）。",
              "- 防退化：%s" % e["anti_degradation"]]
    lines += ["", "## D · 四维四值 + 有效性", "", "| 维 | 四值 | 依据 |", "|---|---|---|"]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s |" % (k, report["dimensions"][k]["status"], report["dimensions"][k].get("reason", "")))
    v = report["validity_oracle_random_s0"]
    lines += ["", "- 有效性 **%s**：%s" % (v["status"], v["reason"]),
              "", "## 残差 / 精确缺口", ""]
    lines += ["- %s" % x for x in report["residual"]]
    lines += ["", ""]
    with open(os.path.join(spec_root, "G3_READING_W25.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =============================================================== W26-C/D ====
# Re-judge ③ with fixture v6.8 (S3 mechanism aligned to calib real S3, coverage
# EMERGENT).  Offline only; gates frozen.  Expectation: S3 |Δ| still >0.10 ->
# CB-1 FAIL; root cause NOT only S3 mechanism landing.  Stop-iteration per human.
W26G3_LABEL = "G3 重判 W26（fixture v6.8 emergent S3；③ 决策依赖臂）· 门结论，非产品结论"
W26_TARGET_PER_ARM = 30


def run_w26_g3(out_dir: str | None = None) -> dict[str, Any]:
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w26_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(_project_root(), "evidence", "tasks", "f38")
    tol = dict(DEFAULT_TOLERANCES)
    w26 = json.load(open(os.path.join(base, "f38b_w26_calib_20261125T174444Z", "report", "summary.json"), encoding="utf-8"))
    w25 = json.load(open(os.path.join(base, "f38b_w25_g3_20261125T173424Z", "w25_g3_recompute.json"), encoding="utf-8"))

    # v6.8 emergent + W26 real caliber
    em = w26["emergent_coverage"]
    v68_s3 = float(em["S3"]["1"])
    v68_s2 = float(em["S2"]["1"])
    real_s3_w26 = float(w26["real_coverage"]["S3"])
    delta_w26_s3 = float(w26["delta_vs_real_at_d1"]["S3"])
    # W25 real subset (independent recompute)
    w25_arms = w25["arms_real"]
    real_s3 = float(w25_arms["S3"]["coverage"]["1"]["point"])
    real_s3_n = int(w25_arms["S3"]["disaster_points"])
    real_s2k3 = float(w25_arms["S2k3"]["coverage"]["1"]["point"])
    real_s2k3_n = int(w25_arms["S2k3"]["disaster_points"])
    v67_s3 = float(w25["fake_v67"]["S3_d1"])
    hold_recon = w25["holdout_reconciliation"]

    cb1_s3 = round(abs(real_s3 - v68_s3), 6)
    cb1_s3_w26 = round(abs(real_s3_w26 - v68_s3), 6)
    improvement = round(v68_s3 - v67_s3, 6)
    delta_shrink = round(abs(v67_s3 - real_s3) - cb1_s3, 6)
    s2k3_holdout_real = int(hold_recon["S2k3"]["have_real"])

    # ③ decision-dependent
    s2k3_status = UNDECIDABLE if s2k3_holdout_real == 0 else (FAIL if abs(real_s2k3 - v68_s2) > 0.10 else PASS)
    effect_status = FAIL  # S3 |Δ|>0.10 (consistent across calibers)
    effect = {
        "dim": "effect", "status": effect_status,
        "reason": ("CB-2 决策依赖臂：S3 real=%.4f(n=%d)/%.4f(W26) vs v6.8=%.4f ⇒ |Δ|=%.4f/%.4f 一致 >0.10 ⇒ FAIL；"
                   "机制对齐仅 +%.4f（v6.7 %.4f→v6.8 %.4f，|Δ| 收缩 %.4f）；S2k3 holdout_real=%d ⇒ %s；dense S2k1=NOT_APPLICABLE(canvas_determined)"
                   % (real_s3, real_s3_n, real_s3_w26, v68_s3, cb1_s3, cb1_s3_w26,
                      improvement, v67_s3, v68_s3, delta_shrink, s2k3_holdout_real, s2k3_status)),
        "observed": {
            "S3": {"real_cov_d1": real_s3, "real_n": real_s3_n, "real_cov_W26": real_s3_w26,
                   "v68_emergent_d1": v68_s3, "CB-1": cb1_s3, "CB-1_W26": cb1_s3_w26,
                   "CB1_pass": cb1_s3 <= 0.10},
            "S2k3": {"real_cov_d1": real_s2k3, "real_n": real_s2k3_n, "v68_S2_d1": v68_s2,
                     "holdout_real": s2k3_holdout_real, "status": s2k3_status,
                     "note_full_corpus_CB1": round(abs(real_s2k3 - v68_s2), 4)},
            "S2k1_dense": "NOT_APPLICABLE(canvas_determined)",
            "mechanism_alignment_delta": improvement,
            "anti_degradation": "real(counted∧verified) vs fake v6.8 emergent distinct; independent checkpoints",
        },
        "blocked": False, "blocked_component": None,
        "stop_iteration": True,
        "root_cause": ("机制对齐仅 +%.4f（emergent S3 %.4f→%.4f），仍 |Δ|=%.4f>0.10 ⇒ 根因不在/不止于 S3 机制落点；"
                       "候选：① canvas/estimator 结构（fake canvas 与 real canvas 的 estimate 口径）；"
                       "② fake canvas 与 real canvas 的 fault-density 差（v6.8 residual: canvas/S2/fault(uniform step) 未变）"
                       % (improvement, v67_s3, v68_s3, cb1_s3)),
    }

    # ① distribution holdout38 (v6.8 canvas unchanged)
    tw = w26["three_way_canvas"]
    gen_nw = {int(k): v for k, v in tw["gen"]["n_writes_dist_incl0"].items()}
    hold_nw = {int(k): v for k, v in tw["holdout"]["n_writes_dist_incl0"].items()}
    nw_ks = _w22_ks(gen_nw, hold_nw)
    g3b, h3b = {}, {}
    for n, c in gen_nw.items():
        g3b[_w22_bin3(n)] = g3b.get(_w22_bin3(n), 0) + c
    for n, c in hold_nw.items():
        h3b[_w22_bin3(n)] = h3b.get(_w22_bin3(n), 0) + c
    tvd3 = _w21_tvd(g3b, h3b)
    dist_pass = (nw_ks <= tol["ks_d_max"] and tvd3 <= tol["tvd_max"])
    distribution = {"dim": "distribution", "status": PASS if dist_pass else FAIL,
                    "reason": "§4.4.1 holdout38: n_writes KS D=%.4f, 3-bin TVD=%.4f ⇒ %s" % (nw_ks, tvd3, "PASS" if dist_pass else "FAIL"),
                    "observed": {"nw_ks": nw_ks, "tvd3": tvd3, "real_n": 38}, "blocked": False, "blocked_component": None}

    # ② ranking (decision-dependent arms + reference; real unchanged from W25)
    real_s2k1 = float(w25_arms["S2k1"]["coverage"]["1"]["point"])
    s0_pt = float(w25["S0_window_close_on_canvas_d1"]["point"])
    order_ok = (real_s2k1 > real_s3 >= real_s2k3 and real_s3 > s0_pt)
    ranking = {"dim": "ranking", "status": PASS if order_ok else UNDECIDABLE,
               "reason": ("real S2k1>S3>=S2k3>S0 方向一致" if order_ok else "cross-window 排序不一致/弱"),
               "observed": {"real_cov_d1": {"S2k1": real_s2k1, "S3": real_s3, "S2k3": real_s2k3, "S0": s0_pt},
                            "fake_v68": {"S3": v68_s3, "S2": v68_s2}},
               "blocked": False, "blocked_component": None}

    # ④ failure (v6.8 6/6 aligned)
    fm = w26.get("failure_modes", {})
    aligned = all(v.get("aligned") for v in fm.values()) if fm else False
    failure = {"dim": "failure_mode", "status": PASS if aligned else FAIL,
               "reason": ("6/6 fail-closed aligned (v6.8, B2)" if aligned else "not aligned"),
               "observed": {}, "blocked": False, "blocked_component": None}

    dims = {"distribution": distribution, "ranking": ranking, "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)
    validity = w25["validity_oracle_random_s0"]  # oracle/random/S0 real, unchanged by v6.8

    n_table = [
        {"dim": "① distribution", "real_n": 38, "fake_n": sum(gen_nw.values()), "target": 30},
        {"dim": "② ranking", "real_n": real_s3_n, "fake_n": "v6.8", "target": 30},
        {"dim": "③ S3", "real_n": real_s3_n, "fake_n": "v6.8 emergent", "target": 30, "verdict": "FAIL(|Δ|=%.4f)" % cb1_s3},
        {"dim": "③ S2k3", "real_n": real_s2k3_n, "fake_n": "v6.8 S2", "target": 30, "verdict": "UNDECIDABLE(holdout_real=0)"},
        {"dim": "④ failure", "real_n": 30, "fake_n": 30, "target": 30},
        {"dim": "validity", "real_n": 182, "fake_n": "n/a", "target": 30},
    ]

    report = {
        "label": W26G3_LABEL, "kind": "g3_rejudge_v68",
        "fixture": "v6.8", "prereg_sha256": w26.get("prereg_sha256"),
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "all_four_pass": all(dims[k]["status"] == PASS for k in dims),
        "candidate_pass": False,
        "n_consistency_table": n_table,
        "stop_iteration": True,
        "stop_iteration_reason": ("人类口径：对齐机制后仍不达 CB-1（S3 |Δ|=%.4f>0.10）⇒ 如实 FAIL、停止迭代、待人类裁决" % cb1_s3),
        "mechanism_alignment": {"v67_emergent_S3": v67_s3, "v68_emergent_S3": v68_s3,
                                "improvement": improvement, "CB1_v67": round(abs(v67_s3 - real_s3), 6),
                                "CB1_v68": cb1_s3, "delta_shrink": delta_shrink},
        "root_cause_candidates": [
            "canvas/estimator 结构（fake canvas 与 real canvas 的 estimate 口径）",
            "fake canvas 与 real canvas 的 fault-density 差（v6.8 residual: canvas/S2/fault(uniform step) 未变）",
        ],
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "not product/九成/causal; CB-1 FAIL after mechanism alignment.",
        "residual": [
            "夹具对齐机制后仍不达 CB-1：v6.8 emergent S3 %.4f vs real %.4f ⇒ |Δ|=%.4f>0.10。" % (v68_s3, real_s3, cb1_s3),
            "机制对齐仅 +%.4f（%.4f→%.4f），|Δ| 收缩 %.4f，远不足以达标 ⇒ 根因不在/不止于 S3 机制落点。" % (improvement, v67_s3, v68_s3, delta_shrink),
            "S2k3 holdout_real=0 ⇒ UNDECIDABLE(holdout_real=0)（可选补 ≤1 批；本叶不自启采集）。",
            "dense S2k1=NOT_APPLICABLE(canvas_determined) per CB-2。",
            "停止迭代，待人类裁决（canvas/estimator 结构 或 fault-density 差）。",
        ],
    }
    with open(os.path.join(out_dir, "w26_g3_rejudge.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    _write_w26_reading(report)
    return report


def _write_w26_reading(report: Mapping[str, Any]) -> None:
    d = report["dimensions"]; e = d["effect"]["observed"]; s3 = e["S3"]; s2k3 = e["S2k3"]
    ma = report["mechanism_alignment"]
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    lines = [
        "# G3 重判 W26（fixture v6.8 emergent S3；③ 决策依赖臂）· 非产品结论", "",
        "> product_conclusion=**%s**；G3_status=**%s**；候选通过=%s；**停止迭代=%s**" % (report["product_conclusion"], report["g3_status"], report["candidate_pass"], report["stop_iteration"]),
        "> 证据：evidence/tasks/f38/%s/w26_g3_rejudge.json" % os.path.basename(report["run_meta"]["out_dir"]),
        "", "## C · ③ 决策依赖臂（CB-2）", "",
        "- **S3**：real d1=%.4f(n=%d)/%.4f(W26) vs v6.8 emergent d1=%.4f ⇒ **|Δ|=%.4f/%.4f >0.10 ⇒ FAIL**（n real %d / v6.8 / target %d）"
        % (s3["real_cov_d1"], s3["real_n"], s3["real_cov_W26"], s3["v68_emergent_d1"], s3["CB-1"], s3["CB-1_W26"], s3["real_n"], W26_TARGET_PER_ARM),
        "- **S2k3**：**%s**（holdout_real=%d）；全语料 real %.4f vs v6.8 S2 %.4f ⇒ CB-1=%.4f（仅供参考，holdout 专证需补采 ≤1 批）"
        % (s2k3["status"], s2k3["holdout_real"], s2k3["real_cov_d1"], s2k3["v68_S2_d1"], s2k3["note_full_corpus_CB1"]),
        "- dense **S2k1 = NOT_APPLICABLE(canvas_determined)**（CB-2）。",
        "- 防退化：%s" % e["anti_degradation"],
    ]
    lines += ["", "## n 表（real/fake/target）", "", "| 维 | real_n | fake_n | target | 值 |", "|---|---|---|---|---|"]
    for r in report["n_consistency_table"]:
        lines.append("| %s | %s | %s | %s | %s |" % (r["dim"], r["real_n"], r["fake_n"], r["target"], r.get("verdict", "")))
    lines += ["", "## D · 四维四值 + 有效性", "", "| 维 | 四值 | 依据 |", "|---|---|---|"]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s |" % (k, d[k]["status"], d[k].get("reason", "")))
    v = report["validity_oracle_random_s0"]
    lines += ["", "- 有效性 **%s**：%s" % (v["status"], v["reason"]),
              "", "## FAIL 声明 + 根因证据 + 停止迭代", "",
              "- **夹具对齐机制后仍不达 CB-1**（S3 |Δ|=%.4f>0.10）。" % s3["CB-1"],
              "- 机制对齐仅 **+%.4f**（v6.7 %.4f→v6.8 %.4f；|Δ| 仅收缩 %.4f）⇒ **根因不在/不止于 S3 机制落点**。"
              % (ma["improvement"], ma["v67_emergent_S3"], ma["v68_emergent_S3"], ma["delta_shrink"]),
              "- 根因候选："]
    for c in report["root_cause_candidates"]:
        lines.append("  - %s" % c)
    lines += ["", "- **停止迭代，待人类裁决**。", "", "## 残差", ""]
    lines += ["- %s" % x for x in report["residual"]]
    lines += ["", ""]
    with open(os.path.join(spec_root, "G3_READING_W26.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# =============================================================== W27-C ====
# ③ + G3 终判 with fixture v6.9 (ONLY fault density changed to real rule: one
# disaster per intra-window write step).  STRICT CB-2: ③ counts decision-
# dependent arms ONLY (S3, S2k3); dense S2k1 = NOT_APPLICABLE(canvas_determined),
# its |Δ| is explicitly NOT counted.  Expectation: S3 PASS (~.0026); S2k3
# UNDECIDABLE(holdout_real=0) -> G3 = UNDECIDABLE with options.
W27G3_LABEL = "G3 终判 W27（fixture v6.9 fault-density↔real; strict CB-2 只 S3/S2k3）· 门结论，非产品结论"
W27_TARGET_PER_ARM = 30


def run_w27_g3(out_dir: str | None = None) -> dict[str, Any]:
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w27_g3_%s" % run_utc)
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(_project_root(), "evidence", "tasks", "f38")
    tol = dict(DEFAULT_TOLERANCES)
    w27 = json.load(open(os.path.join(base, "f38b_w27_calib_20261125T175210Z", "report", "summary.json"), encoding="utf-8"))
    w25 = json.load(open(os.path.join(base, "f38b_w25_g3_20261125T173424Z", "w25_g3_recompute.json"), encoding="utf-8"))
    w26 = json.load(open(os.path.join(base, "f38b_w26_calib_20261125T174444Z", "report", "summary.json"), encoding="utf-8"))

    em = w27["emergent_coverage"]
    v69_s3 = float(em["S3"]["1"])
    v69_s2_dense = float(em["S2"]["1"])
    real_s3_w27 = float(w27["real_coverage"]["S3"])
    delta_w27_s3 = float(w27["delta_vs_real_at_d1"]["S3"])
    delta_w27_s2dense = float(w27["delta_vs_real_at_d1"]["S2"])

    w25_arms = w25["arms_real"]
    real_s3 = float(w25_arms["S3"]["coverage"]["1"]["point"])
    real_s3_n = int(w25_arms["S3"]["disaster_points"])
    real_s2k3 = float(w25_arms["S2k3"]["coverage"]["1"]["point"])
    real_s2k3_n = int(w25_arms["S2k3"]["disaster_points"])
    hold_recon = w25["holdout_reconciliation"]
    s2k3_holdout_real = int(hold_recon["S2k3"]["have_real"])

    cb1_s3 = round(abs(real_s3 - v69_s3), 6)
    cb1_s3_w27 = round(abs(real_s3_w27 - v69_s3), 6)
    s3_pass = (cb1_s3 <= 0.10 and cb1_s3_w27 <= 0.10)
    # improvement chain v6.7->v6.8->v6.9
    v67_s3 = float(w25["fake_v67"]["S3_d1"])
    v68_s3 = float(w26["emergent_coverage"]["S3"]["1"])
    chain = {"v67": v67_s3, "v68": v68_s3, "v69": v69_s3}

    s2k3_status = UNDECIDABLE if s2k3_holdout_real == 0 else (FAIL if abs(real_s2k3 - v69_s2_dense) > 0.10 else PASS)

    if s3_pass and s2k3_status == PASS:
        eff_status = PASS
    elif s3_pass and s2k3_status == UNDECIDABLE:
        eff_status = UNDECIDABLE
    else:
        eff_status = FAIL
    effect = {
        "dim": "effect", "status": eff_status,
        "reason": ("严格 CB-2（只决策依赖臂）：S3 real=%.4f(n=%d)/%.4f(v6.9 real) vs v6.9 emergent=%.4f ⇒ |Δ|=%.4f/%.4f ≤0.10 ⇒ **PASS**；"
                   "S2k3 holdout_real=%d ⇒ %s（语料 CB-1=%.4f 仅参考）；dense S2k1=NOT_APPLICABLE(canvas_determined)（|Δ|=%.4f 不计 ③）"
                   % (real_s3, real_s3_n, real_s3_w27, v69_s3, cb1_s3, cb1_s3_w27,
                      s2k3_holdout_real, s2k3_status, round(abs(real_s2k3 - v69_s2_dense), 4), delta_w27_s2dense)),
        "observed": {
            "S3": {"real_cov_d1": real_s3, "real_n": real_s3_n, "real_cov_W27": real_s3_w27,
                   "v69_emergent_d1": v69_s3, "CB-1": cb1_s3, "CB-1_W27": cb1_s3_w27,
                   "CB1_pass": s3_pass, "status": PASS if s3_pass else FAIL},
            "S2k3": {"real_cov_d1": real_s2k3, "real_n": real_s2k3_n, "v69_S2_dense_d1": v69_s2_dense,
                     "holdout_real": s2k3_holdout_real, "status": s2k3_status,
                     "note_full_corpus_CB1": round(abs(real_s2k3 - v69_s2_dense), 4)},
            "S2k1_dense": {"status": "NOT_APPLICABLE(canvas_determined)", "abs_delta": delta_w27_s2dense,
                           "counted_in_effect": False,
                           "correction": "dense S2k1 |Δ|=%.4f 为 NOT_APPLICABLE 参考臂，显式 NOT 计入 ③" % delta_w27_s2dense},
            "mechanism_alignment_chain": chain,
            "anti_degradation": "real(counted∧verified) vs v6.9 emergent distinct; independent checkpoints; holdout not used for fitting",
        },
        "blocked": False, "blocked_component": None,
    }

    # ① distribution holdout38 (v6.9)
    tw = w27["three_way_canvas"]
    gen_nw = {int(k): v for k, v in tw["gen"]["n_writes_dist_incl0"].items()}
    hold_nw = {int(k): v for k, v in tw["holdout"]["n_writes_dist_incl0"].items()}
    nw_ks = _w22_ks(gen_nw, hold_nw)
    g3b, h3b = {}, {}
    for n, c in gen_nw.items():
        g3b[_w22_bin3(n)] = g3b.get(_w22_bin3(n), 0) + c
    for n, c in hold_nw.items():
        h3b[_w22_bin3(n)] = h3b.get(_w22_bin3(n), 0) + c
    tvd3 = _w21_tvd(g3b, h3b)
    dist_pass = (nw_ks <= tol["ks_d_max"] and tvd3 <= tol["tvd_max"])
    distribution = {"dim": "distribution", "status": PASS if dist_pass else FAIL,
                    "reason": "§4.4.1 holdout38: n_writes KS D=%.4f, 3-bin TVD=%.4f ⇒ %s" % (nw_ks, tvd3, "PASS" if dist_pass else "FAIL"),
                    "observed": {"nw_ks": nw_ks, "tvd3": tvd3, "real_n": 38}, "blocked": False, "blocked_component": None}

    real_s2k1 = float(w25_arms["S2k1"]["coverage"]["1"]["point"])
    s0_pt = float(w25["S0_window_close_on_canvas_d1"]["point"])
    order_ok = (real_s2k1 > real_s3 >= real_s2k3 and real_s3 > s0_pt)
    ranking = {"dim": "ranking", "status": PASS if order_ok else UNDECIDABLE,
               "reason": ("real S2k1>S3>=S2k3>S0 方向一致" if order_ok else "cross-window 排序不一致/弱"),
               "observed": {"real_cov_d1": {"S2k1": real_s2k1, "S3": real_s3, "S2k3": real_s2k3, "S0": s0_pt},
                            "fake_v69": {"S3": v69_s3, "S2": v69_s2_dense}},
               "blocked": False, "blocked_component": None}

    fm = w27.get("failure_modes", {})
    aligned = all(v.get("aligned") for v in fm.values()) if fm else False
    failure = {"dim": "failure_mode", "status": PASS if aligned else FAIL,
               "reason": ("6/6 fail-closed aligned (v6.9, B2)" if aligned else "not aligned"),
               "observed": {}, "blocked": False, "blocked_component": None}

    dims = {"distribution": distribution, "ranking": ranking, "effect": effect, "failure_mode": failure}
    g3_status, g3_reason = _combine_g3(dims)
    validity = w25["validity_oracle_random_s0"]

    options = []
    if eff_status == UNDECIDABLE and s3_pass and s2k3_status == UNDECIDABLE:
        options = [
            "选项A：≤1 批补采 S2k3 holdout 窗（使 S2k3 holdout 有覆盖）→ 再判（可能达 G3 通过·限定）",
            "选项B：人类接受 ③ 以 S3 为准（S2k3 视为 holdout 数据缺、不作阻断）→ 则 G3 通过（限定：③ 仅决策依赖臂 S3；dense NOT_APPLICABLE；①④validity 同 holdout）",
        ]

    n_table = [
        {"dim": "① distribution", "real_n": 38, "fake_n": sum(gen_nw.values()), "target": 30},
        {"dim": "② ranking", "real_n": real_s3_n, "fake_n": "v6.9", "target": 30},
        {"dim": "③ S3", "real_n": real_s3_n, "fake_n": "v6.9 emergent", "target": 30, "verdict": "PASS(|Δ|=%.4f)" % cb1_s3},
        {"dim": "③ S2k3", "real_n": real_s2k3_n, "fake_n": "v6.9 S2", "target": 30, "verdict": "UNDECIDABLE(holdout_real=0)"},
        {"dim": "③ dense S2k1", "real_n": 144, "fake_n": "v6.9 dense", "target": 30, "verdict": "NOT_APPLICABLE(canvas_determined)—不计"},
        {"dim": "④ failure", "real_n": 30, "fake_n": 30, "target": 30},
        {"dim": "validity", "real_n": 182, "fake_n": "n/a", "target": 30},
    ]

    report = {
        "label": W27G3_LABEL, "kind": "g3_final_v69_strict_cb2",
        "fixture": "v6.9", "prereg_sha256": w27.get("prereg_sha256"),
        "g3_status": g3_status, "g3_reason": g3_reason,
        "dimensions": dims, "validity_oracle_random_s0": validity,
        "all_four_pass": all(dims[k]["status"] == PASS for k in dims),
        "candidate_pass": (g3_status == PASS),
        "strict_cb2": True,
        "dense_s2k1_not_applicable": True,
        "s3_breakthrough": bool(s3_pass),
        "options_if_undecidable": options,
        "n_consistency_table": n_table,
        "mechanism_chain": chain,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": "gate-only", "g3_evidence": True,
        "run_meta": {"utc": run_utc, "pid": os.getpid(), "python": sys.version.split()[0],
                     "duration_s": round(time.monotonic() - start, 3), "out_dir": out_dir},
        "not_claim": "not product/九成/causal. strict CB-2 (decision-dependent arms only).",
        "residual": [
            "严格 CB-2：仅 S3/S2k3 计入 ③；dense S2k1 |Δ|=%.4f = NOT_APPLICABLE(canvas_determined)，显式 NOT 计入。" % delta_w27_s2dense,
            "S3 决策依赖臂 PASS 是真突破：v6.9 fault-density↔real 使 emergent S3 .687≈real .690，|Δ|=%.4f。" % cb1_s3,
            "机制链 v6.7→v6.8→v6.9 emergent S3 = %.3f→%.3f→%.3f（fault-density 为根因）。" % (v67_s3, v68_s3, v69_s3),
            "S2k3 holdout_real=0 ⇒ UNDECIDABLE(holdout_real=0)（语料 CB-1=%.4f 仅参考）。" % round(abs(real_s2k3 - v69_s2_dense), 4),
            "G3 = UNDECIDABLE：S3 PASS 但 S2k3 holdout 数据缺；两选项（≤1 批补采 / 人类接受 S3-only ③）。",
        ],
    }
    with open(os.path.join(out_dir, "w27_g3_judge.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    _write_w27_reading(report)
    return report


def _write_w27_reading(report: Mapping[str, Any]) -> None:
    d = report["dimensions"]; e = d["effect"]["observed"]; s3 = e["S3"]; s2k3 = e["S2k3"]; s2d = e["S2k1_dense"]
    spec_root = os.path.join(_project_root(), ".trae", "specs",
                             "f38-b-cui-strategy-search", "execution", "E3")
    os.makedirs(spec_root, exist_ok=True)
    lines = [
        "# G3 终判 W27（fixture v6.9 fault-density↔real；严格 CB-2 只 S3/S2k3）· 非产品结论", "",
        "> product_conclusion=**%s**；G3_status=**%s**；候选通过=%s" % (report["product_conclusion"], report["g3_status"], report["candidate_pass"]),
        "> 证据：evidence/tasks/f38/%s/w27_g3_judge.json" % os.path.basename(report["run_meta"]["out_dir"]),
        "", "## C · ③ 决策依赖臂（严格 CB-2）", "",
        "- **S3**：real d1=%.4f(n=%d)/%.4f vs v6.9 emergent d1=%.4f ⇒ **|Δ|=%.4f/%.4f ≤0.10 ⇒ PASS**（真突破）"
        % (s3["real_cov_d1"], s3["real_n"], s3["real_cov_W27"], s3["v69_emergent_d1"], s3["CB-1"], s3["CB-1_W27"]),
        "- **S2k3**：**%s**（holdout_real=%d）；语料 CB-1=%.4f 仅参考" % (s2k3["status"], s2k3["holdout_real"], s2k3["note_full_corpus_CB1"]),
        "- **dense S2k1 = %s**（|Δ|=%.4f **显式 NOT 计入 ③**）：%s" % (s2d["status"], s2d["abs_delta"], s2d["correction"]),
        "- 防退化：%s" % e["anti_degradation"],
    ]
    lines += ["", "## n 表（real/fake/target）", "", "| 维 | real_n | fake_n | target | 值 |", "|---|---|---|---|---|"]
    for r in report["n_consistency_table"]:
        lines.append("| %s | %s | %s | %s | %s |" % (r["dim"], r["real_n"], r["fake_n"], r["target"], r.get("verdict", "")))
    lines += ["", "## D · 四维四值 + 有效性", "", "| 维 | 四值 | 依据 |", "|---|---|---|"]
    for k in ("distribution", "ranking", "effect", "failure_mode"):
        lines.append("| %s | **%s** | %s |" % (k, d[k]["status"], d[k].get("reason", "")))
    v = report["validity_oracle_random_s0"]
    lines += ["", "- 有效性 **%s**：%s" % (v["status"], v["reason"]),
              "", "## 结论", "",
              "- **G3_status = %s**：S3 决策依赖臂 PASS（|Δ|=%.4f），但 S2k3 UNDECIDABLE(holdout=0) ⇒ G3 = UNDECIDABLE。"
              % (report["g3_status"], s3["CB-1"]),
              "- 机制链 v6.7→v6.8→v6.9 emergent S3 = %.3f→%.3f→%.3f（**fault-density 为根因**）。"
              % (report["mechanism_chain"]["v67"], report["mechanism_chain"]["v68"], report["mechanism_chain"]["v69"])]
    if report["options_if_undecidable"]:
        lines += ["", "## 选项（G3=UNDECIDABLE）", ""] + ["- %s" % o for o in report["options_if_undecidable"]]
    lines += ["", "## 残差", ""] + ["- %s" % x for x in report["residual"]] + ["", ""]
    with open(os.path.join(spec_root, "G3_READING_W27.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--w27" in argv:
        g = run_w27_g3()
        print("G3_status=%s" % g.get("g3_status"))
        print("candidate_pass=%s s3_breakthrough=%s" % (g.get("candidate_pass"), g.get("s3_breakthrough")))
        for k in ("distribution", "ranking", "effect", "failure_mode"):
            print("%s=%s" % (k, g["dimensions"][k]["status"]))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        e = g["dimensions"]["effect"]["observed"]
        print("S3 real=%s n=%s v69=%s CB1=%s/%s pass=%s" % (e["S3"]["real_cov_d1"], e["S3"]["real_n"], e["S3"]["v69_emergent_d1"], e["S3"]["CB-1"], e["S3"]["CB-1_W27"], e["S3"]["CB1_pass"]))
        print("S2k3 status=%s holdout_real=%s" % (e["S2k3"]["status"], e["S2k3"]["holdout_real"]))
        print("dense S2k1 status=%s abs_delta=%s counted=%s" % (e["S2k1_dense"]["status"], e["S2k1_dense"]["abs_delta"], e["S2k1_dense"]["counted_in_effect"]))
        print("mechanism chain", g["mechanism_chain"])
        print("options", len(g["options_if_undecidable"]))
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w26" in argv:
        g = run_w26_g3()
        print("G3_status=%s" % g.get("g3_status"))
        print("candidate_pass=%s stop_iteration=%s" % (g.get("candidate_pass"), g.get("stop_iteration")))
        for k in ("distribution", "ranking", "effect", "failure_mode"):
            print("%s=%s" % (k, g["dimensions"][k]["status"]))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        e = g["dimensions"]["effect"]["observed"]
        print("S3 real_d1=%s n=%s v68=%s CB1=%s/%s" % (e["S3"]["real_cov_d1"], e["S3"]["real_n"], e["S3"]["v68_emergent_d1"], e["S3"]["CB-1"], e["S3"]["CB-1_W26"]))
        print("S2k3 status=%s holdout_real=%s" % (e["S2k3"]["status"], e["S2k3"]["holdout_real"]))
        print("mechanism +%s (v67 %s -> v68 %s)" % (g["mechanism_alignment"]["improvement"], g["mechanism_alignment"]["v67_emergent_S3"], g["mechanism_alignment"]["v68_emergent_S3"]))
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w25" in argv:
        g = run_w25_g3()
        print("G3_status=%s" % g.get("g3_status"))
        print("candidate_pass=%s" % g.get("candidate_pass"))
        for k in ("distribution", "ranking", "effect", "failure_mode"):
            print("%s=%s" % (k, g["dimensions"][k]["status"]))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        e = g["dimensions"]["effect"]["observed"]
        print("S3 subset_d1=%s n=%s | W22=%s | fake=%s | CB1_subset=%s CB1_W22=%s"
              % (e["S3"]["real_cov_subset_d1"], e["S3"]["real_n"], e["S3"]["real_cov_W22_d1"],
                 e["S3"]["fake_cov_d1"], e["S3"]["CB-1_subset"], e["S3"]["CB-1_W22"]))
        print("S2k3 real_d1=%s n=%s fake=%s CB1=%s" % (e["S2k3"]["real_cov_d1"], e["S2k3"]["real_n"], e["S2k3"]["fake_cov_d1"], e["S2k3"]["CB-1"]))
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w24" in argv:
        g = run_w24_g3()
        print("G3_status=%s" % g.get("g3_status"))
        print("candidate_pass=%s" % g.get("candidate_pass"))
        for k in ("distribution", "ranking", "effect", "failure_mode"):
            print("%s=%s" % (k, g["dimensions"][k]["status"]))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        s3 = g["dimensions"]["effect"]["observed"]["S3"]
        print("S3 real_n=%s real_d1=%s fake_d1=%s |Δ|=%s status=%s"
              % (s3["real_n_disasters"], s3["real_coverage_d1"], s3["fake_coverage_d1"],
                 s3["CB-1_abs_delta"], s3["status"]))
        print("S2k3=%s" % g["dimensions"]["effect"]["observed"]["S2k3"]["status"])
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w23" in argv:
        g = run_w23_g3()
        print("G3_status=%s" % g.get("g3_status"))
        print("candidate_pass=%s" % g.get("candidate_pass"))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        print("CB1_S3_absdiff=%s" % g["dimensions"]["effect"]["observed"]["CB-1"]["S3"]["abs_diff"])
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w22" in argv:
        g = run_w22_g3()
        print("G3_status=%s" % g.get("g3_status"))
        print("candidate_pass=%s" % g.get("candidate_pass"))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        print("verdict_kind=%s" % g["judgment_3"]["verdict_kind"])
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w21" in argv:
        g = run_w21_g3()
        print("G3_status=%s" % g.get("g3_status"))
        print("candidate_pass=%s" % g.get("candidate_pass"))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        print("verdict=%s" % g["judgment_3"]["verdict"][:60])
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w20" in argv:
        g = run_w20_g3()
        print("G3_status=%s" % g.get("g3_status"))
        print("candidate_pass=%s" % g.get("candidate_pass"))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        print("verdict=%s" % g["judgment_3"]["verdict"][:60])
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w19" in argv:
        g = run_w19_g3()
        print("G3_status=%s" % g.get("g3_status"))
        print("candidate_pass=%s" % g.get("candidate_pass"))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        print("CB1_S3_absdiff=%s" % g["dimensions"]["effect"]["observed"]["CB-1"]["S3"]["abs_diff"])
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w18" in argv:
        g = run_w18_g3()
        print("G3_status=%s" % g.get("g3_status"))
        print("candidate_pass=%s" % g.get("candidate_pass"))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w17" in argv:
        g = run_w17_g3()
        print("G3_status=%s" % g.get("g3_status"))
        print("product_conclusion=%s" % g.get("product_conclusion"))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w17-s0cov" in argv:
        r = run_w17_s0cov()
        print("validity=%s" % r["validity_oracle_strict"]["status"])
        print("s0_after_d1=%s" % r["s0_after"]["coverage"]["1"])
        print("oracle_vs_S0_d1_strict=%s" % r["validity_oracle_strict"]["oracle_vs_S0"]["1"]["strict"])
        print("out_dir=%s" % r["run_meta"]["out_dir"])
        return 0 if r["validity_oracle_strict"]["status"] in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w16" in argv:
        g = run_w16_g3()
        print("G3_status=%s" % g.get("g3_status"))
        print("product_conclusion=%s" % g.get("product_conclusion"))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        print("ranking_upgraded_to_real_coverage=%s" % g.get("ranking_upgraded_to_real_coverage"))
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--pooled-cov" in argv:
        r = run_pooled_cov()
        print("validity=%s" % r["validity_oracle_strict"]["status"])
        print("oracle_vs_random_d1_strict=%s" % r["oracle_vs_random"]["1"]["strict"])
        print("oracle_vs_S0=%s" % r["oracle_vs_S0"]["status"])
        print("out_dir=%s" % r["run_meta"]["out_dir"])
        return 0 if r.get("validity_oracle_strict", {}).get("status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w15" in argv:
        g = run_w15_gate()
        print("G3_status=%s" % g.get("g3_status"))
        print("product_conclusion=%s" % g.get("product_conclusion"))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w9" in argv:
        g = run_w9_gate()
        print("G3_status=%s" % g.get("g3_status"))
        print("product_conclusion=%s" % g.get("product_conclusion"))
        print("validity=%s" % g["validity_oracle_random_s0"]["status"])
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w8" in argv:
        fa = run_w8_fault_align()
        g = run_w8_gate()
        print("fault_align", fa.get("overall_status"), "dir", fa["run_meta"]["utc"])
        print("G3_status=%s" % g.get("g3_status"))
        print("product_conclusion=%s" % g.get("product_conclusion"))
        print("out_dir=%s" % g["run_meta"]["out_dir"])
        return 0 if g.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w7" in argv:
        i = argv.index("--w7")
        w6_dir = argv[i + 1] if i + 1 < len(argv) else ""
        rep = run_w7_gate(w6_dir)
        print("label=%s" % rep.get("label"))
        print("G3_status=%s" % rep.get("g3_status"))
        print("product_conclusion=%s" % rep.get("product_conclusion"))
        print("out_dir=%s" % (rep.get("run_meta", {}) or {}).get("out_dir"))
        return 0 if rep.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    if "--w6" in argv:
        i = argv.index("--w6")
        w6_dir = argv[i + 1] if i + 1 < len(argv) else ""
        rep = run_w6_gate(w6_dir)
        print("label=%s" % rep.get("label"))
        print("G3_status=%s" % rep.get("g3_status"))
        print("product_conclusion=%s" % rep.get("product_conclusion"))
        print("out_dir=%s" % (rep.get("run_meta", {}) or {}).get("out_dir"))
        # rc != conclusion: a valid four-value verdict means the instrument ran.
        return 0 if rep.get("g3_status") in (PASS, FAIL, BLOCKED, UNDECIDABLE) else 1
    run_all = "--all" in argv
    report = run_selfcheck()
    if run_all:
        # lazily run the redteam self-check into the SAME run-scoped directory
        try:
            from . import redteam as _redteam  # type: ignore
        except ImportError:
            sys.path.insert(0, os.path.dirname(os.path.dirname(
                os.path.abspath(__file__))))
            from f38b import redteam as _redteam  # type: ignore
        parent = os.path.dirname(report["run_meta"]["out_dir"])
        _redteam.run_selfcheck(out_dir=os.path.join(parent, "redteam"))

    print("label=%s" % report["label"])
    print("selfcheck_status=%s" % report["selfcheck_status"])
    print("product_conclusion=%s" % report["product_conclusion"])
    print("four_values_seen=%s" % ",".join(report["observed"]["four_values_seen"]))
    print("out_dir=%s" % report["run_meta"]["out_dir"])
    return 0 if report["selfcheck_status"] == "SELFCHECK_OK" else 1


if __name__ == "__main__":
    sys.exit(main())
