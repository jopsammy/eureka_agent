# -*- coding: utf-8 -*-
"""Offline evaluation CLI for ``F1(q)`` (W63).

Builds the kernel-DB dataset, computes statistics, trains/evaluates the layered
Beta-Bernoulli policy on a session split, and writes a **run-scoped** evidence
directory::

    <out>/
        run_meta.json        # db path, counts, args, timestamp, timings
        method.json          # K_type / signal set / feature keys / honest note
        dataset_stats.json   # positive rate, by-type, per-session distribution
        eval.json            # AUC/ECE/Brier/slope, baselines, ablations, sparsity
        samples_head.jsonl   # first N val samples (features + labels only)
        val_predictions.jsonl  # full val (p, y, features) for independent recompute

This is a **development run**, not formal MDLT evidence (formal取证 must go
through ``tests/_harness/test_entry_adapter.py``).  Claim ceiling:
``model-conditional``.

Run directly::

    python modules/模块14_崔判官系统/cui/f1/run_offline_eval.py --out <dir>

or import :func:`run` from tests.
"""

from __future__ import annotations

import argparse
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

from cui.f1.dataset import DEFAULT_DB, K_TYPE, build_dataset, dataset_stats  # noqa: E402
from cui.f1.evaluate import evaluate, predict, split_by_session, train_online  # noqa: E402
from cui.f1.features import BUCKET_FEATURES, BUCKET_SPACE, F1_FEATURE_KEYS  # noqa: E402
from cui.f1.policy import F1Policy  # noqa: E402


def _utc_stamp() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _default_out() -> str:
    return os.path.join(_REPO_ROOT, "evidence", "tasks", "f38", "f38b_w63_f1core", _utc_stamp())


def run(
    *,
    db: str = DEFAULT_DB,
    out: str | None = None,
    val_frac: float = 0.2,
    seed: int = 20261201,
    kappa: float = 20.0,
    lam: float = 1.0,
    include_abort: bool = True,
    min_steps: int = 1,
    limit_sessions: int | None = None,
    horizon_steps: int | None = None,
    samples_head: int = 50,
) -> dict:
    """Execute the full offline pipeline and persist a run-scoped evidence dir."""

    out_dir = out or _default_out()
    os.makedirs(out_dir, exist_ok=True)

    t0 = time.time()
    samples = build_dataset(
        db,
        include_abort=include_abort,
        min_steps=min_steps,
        limit_sessions=limit_sessions,
        horizon_steps=horizon_steps,
    )
    t_build = time.time() - t0
    if not samples:
        raise RuntimeError("empty dataset (no step-start samples found)")

    stats = dataset_stats(samples)
    train, val = split_by_session(samples, val_frac=val_frac, seed=seed)
    t1 = time.time()
    result = evaluate(
        train,
        val,
        policy_factory=lambda: F1Policy(kappa=kappa, lam=lam),
    )
    t_eval = time.time() - t1

    method = {
        "task": "W63 / F1 core",
        "claim_ceiling": "model-conditional",
        "unit": "kernel step-start part",
        "window": (
            "W_win (rest of session; session.terminal close)"
            if horizon_steps is None
            else "W_win_boundedH%d (OFFLINE-ONLY numeric horizon, not product K)" % int(horizon_steps)
        ),
        "K_type": K_TYPE if horizon_steps is None else "W_win_boundedH%d" % int(horizon_steps),
        "signals": {
            "tool_fail": "S2 (bash exit!=0) ∪ S3 (tool state.status==error)",
            "abort": "S5 (MessageAbortedError), only if include_abort",
            "excluded_not_step_alignable": ["S1 rollback journal", "S6 public-deny"],
        },
        "feature_keys": sorted(F1_FEATURE_KEYS),
        "bucket_features": list(BUCKET_FEATURES),
        "bucket_space": BUCKET_SPACE,
        "forbidden_feature_rationale": "no truth/value/future keys (LeakageError)",
        "honest_note": (
            "W_win=rest-of-session makes y monotone non-increasing within a session; "
            "part of AUC is position-driven (see ablations.hist_len_position_auc). "
            "Dev run, not formal MDLT evidence."
        ),
    }
    run_meta = {
        "generated_at": _utc_stamp(),
        "db": db,
        "db_exists": os.path.exists(db),
        "db_size_bytes": os.path.getsize(db) if os.path.exists(db) else None,
        "args": {
            "val_frac": val_frac,
            "seed": seed,
            "kappa": kappa,
            "lam": lam,
            "include_abort": include_abort,
            "min_steps": min_steps,
            "limit_sessions": limit_sessions,
            "horizon_steps": horizon_steps,
        },
        "timing_s": {"build": t_build, "evaluate": t_eval, "total": time.time() - t0},
        "n_samples": len(samples),
        "n_train": len(train),
        "n_val": len(val),
    }

    _write_json(os.path.join(out_dir, "run_meta.json"), run_meta)
    _write_json(os.path.join(out_dir, "method.json"), method)
    _write_json(os.path.join(out_dir, "dataset_stats.json"), stats)
    _write_json(os.path.join(out_dir, "eval.json"), result)
    with open(os.path.join(out_dir, "samples_head.jsonl"), "w", encoding="utf-8") as fh:
        for sample in val[:samples_head]:
            fh.write(json.dumps(sample, ensure_ascii=False) + "\n")

    # full val predictions for independent recomputation (same train, fresh policy)
    _policy = train_online(F1Policy(kappa=kappa, lam=lam), train)
    _p_val = predict(_policy, val)
    with open(os.path.join(out_dir, "val_predictions.jsonl"), "w", encoding="utf-8") as fh:
        for sample, prob in zip(val, _p_val):
            fh.write(
                json.dumps(
                    {
                        "session_id": sample["session_id"],
                        "step": sample["step"],
                        "p": prob,
                        "y": sample["y"],
                        "y_tool": sample["y_tool"],
                        "y_abort": sample["y_abort"],
                        "hist_len": sample["features"]["hist_len"],
                        "features": sample["features"],
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    summary = {"out_dir": out_dir, "run_meta": run_meta, "stats": stats, "eval": result}
    return summary


def _write_json(path: str, payload: dict) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="F1(q) offline evaluation (W63)")
    p.add_argument("--db", default=DEFAULT_DB)
    p.add_argument("--out", default=None)
    p.add_argument("--val-frac", type=float, default=0.2)
    p.add_argument("--seed", type=int, default=20261201)
    p.add_argument("--kappa", type=float, default=20.0)
    p.add_argument("--lam", type=float, default=1.0)
    p.add_argument("--no-abort", action="store_true")
    p.add_argument("--min-steps", type=int, default=1)
    p.add_argument("--limit-sessions", type=int, default=None)
    p.add_argument(
        "--horizon-steps",
        type=int,
        default=None,
        help="OFFLINE-ONLY bounded window (H steps). Omit for spec default W_win rest-of-session.",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    summary = run(
        db=args.db,
        out=args.out,
        val_frac=args.val_frac,
        seed=args.seed,
        kappa=args.kappa,
        lam=args.lam,
        include_abort=not args.no_abort,
        min_steps=args.min_steps,
        limit_sessions=args.limit_sessions,
        horizon_steps=args.horizon_steps,
    )
    m = summary["eval"]["metrics"]
    s = summary["stats"]
    print("out_dir:", summary["out_dir"])
    print(
        "samples=%d sessions=%d pos_rate=%.4f"
        % (s["n_samples"], s["n_sessions"], s["pos_rate_union"])
    )
    print(
        "AUC=%s ECE=%.4f Brier=%.4f slope=%.3f E[p]=%.4f"
        % (
            m["auc"],
            m["ece"],
            m["brier"],
            m["forward_slope"],
            summary["eval"]["sparsity"]["E_p_f1"],
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
