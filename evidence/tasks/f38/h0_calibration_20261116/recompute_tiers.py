"""Read-only tier-calibration recompute from existing five_r data.

No experiment is re-run, no algorithm/criterion is changed. This script only
aggregates already-produced ``*_data_round*.npz`` (heldout_q / heldout_p /
heldout_y) into per-tier calibration statistics and a p_true=0.7 interpolation.

Owner: main thread (script scaffolding, read-only audit + report).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import pearsonr, spearmanr

BASE = Path(__file__).resolve().parent / "experiment" / "five_r"
TIERS = (0.01, 0.05, 0.10, 0.20, 0.40, 0.80)
SEEDS = (20261118, 20261201, 20261202, 20261203, 20261204)
OUT = Path(__file__).resolve().parent / "tier_calibration.json"


def _load(lane: str, r: int):
    name = f"data_round{r}.npz" if lane == "baseline" else f"{lane}_data_round{r}.npz"
    d = np.load(BASE / name)
    q = d["heldout_q"] if "heldout_q" in d else d["q"]
    p = d["heldout_p"] if "heldout_p" in d else d["p"]
    y = d["heldout_y"] if "heldout_y" in d else d["y"]
    return q.astype(float), p.astype(float), y.astype(int)


def _ece(q: np.ndarray, y: np.ndarray, n_bins: int = 10) -> float:
    if len(q) == 0:
        return float("nan")
    idx = np.clip((q * n_bins).astype(int), 0, n_bins - 1)
    total = 0.0
    for b in range(n_bins):
        m = idx == b
        if m.sum() == 0:
            continue
        total += abs(q[m].mean() - y[m].mean()) * m.sum() / len(q)
    return float(total)


def _brier(q: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((q - y) ** 2)) if len(q) else float("nan")


def _per_tier(q: np.ndarray, p: np.ndarray, y: np.ndarray) -> list[dict]:
    rows = []
    for t in TIERS:
        m = np.isclose(p, t)
        qt, yt = q[m], y[m]
        if len(qt) == 0:
            rows.append({"p_true": t, "n": 0})
            continue
        mean_q = float(qt.mean())
        rows.append(
            {
                "p_true": float(t),
                "n": int(m.sum()),
                "mean_q": mean_q,
                "median_q": float(np.median(qt)),
                "sd_q": float(qt.std(ddof=0)),
                "mae": float(np.mean(np.abs(qt - t))),
                "bias": mean_q - float(t),
                "calibration_gap": abs(mean_q - float(t)),
                "brier": _brier(qt, yt),
                "ece_tier": _ece(qt, yt),
            }
        )
    return rows


def _pooled(lane: str, rounds: int = 5) -> dict:
    Q, P, Y = [], [], []
    per_round = []
    for r in range(1, rounds + 1):
        q, p, y = _load(lane, r)
        Q.append(q)
        P.append(p)
        Y.append(y)
        pr = float(pearsonr(q, p)[0])
        sp = float(spearmanr(q, p)[0])
        tm = _per_tier(q, p, y)
        means = [row["mean_q"] for row in tm]
        per_round.append(
            {
                "round": r,
                "seed": SEEDS[r - 1],
                "pearson": pr,
                "spearman": sp,
                "ece10": _ece(q, y),
                "brier": _brier(q, y),
                "tier_monotone": all(means[i + 1] >= means[i] - 1e-9 for i in range(len(means) - 1)),
                "tiers": tm,
            }
        )
    qa, pa, ya = np.concatenate(Q), np.concatenate(P), np.concatenate(Y)
    tm = _per_tier(qa, pa, ya)
    means = [row["mean_q"] for row in tm]
    return {
        "lane": lane,
        "n_pooled": int(len(qa)),
        "pearson": float(pearsonr(qa, pa)[0]),
        "spearman": float(spearmanr(qa, pa)[0]),
        "ece10": _ece(qa, ya),
        "brier": _brier(qa, ya),
        "tier_monotone": all(means[i + 1] >= means[i] - 1e-9 for i in range(len(means) - 1)),
        "tiers": tm,
        "per_round": per_round,
    }


def _p07(pooled: dict) -> dict:
    """Linear interpolation of tier-mean q between the two nearest tiers to 0.7."""
    by_t = {row["p_true"]: row for row in pooled["tiers"]}
    lo, hi = 0.40, 0.80
    if lo not in by_t or hi not in by_t:
        return {"available": False, "reason": "nearest tiers missing"}
    m0, m1 = by_t[lo]["mean_q"], by_t[hi]["mean_q"]
    frac = (0.70 - lo) / (hi - lo)
    interp = m0 + frac * (m1 - m0)
    return {
        "available_observed_tier": False,
        "reason": "p_true=0.70 is NOT a generated tier; no samples in [0.65,0.75]",
        "nearest_tiers": [lo, hi],
        "obs_mean_q_at_0.40": m0,
        "obs_mean_q_at_0.80": m1,
        "linear_interp_mean_q_at_0.70": interp,
        "linear_interp_bias_at_0.70": interp - 0.70,
        "linear_interp_abs_err_at_0.70": abs(interp - 0.70),
        "note": (
            "Interpolation only. The forward conditional E[q|p_true=0.70] cannot be "
            "measured from current data (no 0.70 tier). To answer it directly, add a "
            "0.70 (and/or continuous 0.65-0.75) tier and re-run."
        ),
    }


def _coverage(D_hours: float, mu: float = 7.20, sigma: float = 1.90) -> float:
    z = (math.log(D_hours * 3600.0) - mu) / sigma
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def main() -> None:
    baseline = _pooled("baseline")
    adj1 = _pooled("adj1")
    adj2 = _pooled("adj2")
    out = {
        "generated_by": "recompute_tiers.py (read-only; no re-run)",
        "data_source": "experiment/five_r/{data,adj1_data,adj2_data}_round1..5.npz",
        "tiers": list(TIERS),
        "heldout_seeds": list(SEEDS),
        "baseline_v3": baseline,
        "adj1_v4_pooled": {k: adj1[k] for k in ("pearson", "spearman", "ece10", "brier", "tier_monotone", "tiers")},
        "adj2_v5_pooled": {k: adj2[k] for k in ("pearson", "spearman", "ece10", "brier", "tier_monotone", "tiers")},
        "p_true_0p70": _p07(baseline),
        "slider_alignment": {
            "product_slider_axis": "D_hours (preset 1h/4h/1d) + theta(density); D_hours = 0.25/density, clamp [0.25h,168h]",
            "slider_coverage_probability": {
                "1h": _coverage(1.0),
                "4h": _coverage(4.0),
                "24h": _coverage(24.0),
            },
            "calibration_axis": "p_true = latent disaster probability tier (0.01..0.80)",
            "aligned": False,
            "note": (
                "Slider is over review-interval D (hours) -> coverage probability; the "
                "calibration ladder is over disaster probability p_true. Different axes. "
                "There is no 1:1 mapping and the experiment does not measure the slider's "
                "actual output (D / coverage). This is a design gap (suggestion only)."
            ),
        },
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # compact console summary
    print("== baseline v3 pooled ==")
    print("pearson=%.6f spearman=%.6f ece10=%.4f brier=%.4f" % (
        baseline["pearson"], baseline["spearman"], baseline["ece10"], baseline["brier"]))
    print("tier  n   meanq   median   sd     MAE    bias    gap    brier  eceT")
    for row in baseline["tiers"]:
        print("%.2f %4d  %.4f  %.4f  %.4f  %.4f  %+.4f  %.4f  %.4f  %.4f" % (
            row["p_true"], row["n"], row["mean_q"], row["median_q"], row["sd_q"],
            row["mae"], row["bias"], row["calibration_gap"], row["brier"], row["ece_tier"]))
    print("\n== per-round pearson ==")
    for rr in baseline["per_round"]:
        tm = rr["tiers"]
        print("R%d seed=%d P=%.4f S=%.4f  meanq=%s" % (
            rr["round"], rr["seed"], rr["pearson"], rr["spearman"],
            [round(x["mean_q"], 4) for x in tm]))
    print("\n== p_true=0.70 ==")
    print(json.dumps(out["p_true_0p70"], ensure_ascii=False))
    print("\n== slider coverage ==")
    print(json.dumps(out["slider_alignment"]["slider_coverage_probability"], ensure_ascii=False))
    print("\nwrote", OUT)


if __name__ == "__main__":
    main()
