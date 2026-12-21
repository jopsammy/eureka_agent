#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Old-vs-new comparison on the *same real windows*.

Three blocks, matching the W47 task:

1. ``compare_old_vs_new`` — old existence metric (``_w16_ind``, d in
   **windows**) vs new loss metric (``P(L <= d)``, d in **write steps**) on the
   same canvas and the same safe placement. Shows defect #1 concretely.
2. ``compare_reindex`` — the same safe placement scored with original
   ``window_index`` vs workload-reindexed indices. Shows defect #2.
3. ``compare_crash_placement`` — under the risk-conditioned crash model, compare
   uniform placement vs danger-front placement (the core effect the branch must
   demonstrate). Also compares against the uniform-crash baseline to show the
   instrument can tell "placement matters vs not".

Everything is offline, seeded, and read-only on the shared assets.
"""

from __future__ import annotations

import random
from typing import Iterable, Sequence

from . import crash_model, loss_metric, reindex, trace_source

# Faithful copy of the old coverage indicator (consistency.py::_w16_ind), where
# ``d`` is measured in *window-index* units.
def _w16_ind(
    safe: Sequence[tuple[str, int, int]],
    dis: Sequence[tuple[str, int, int]],
    d: int,
) -> list[int]:
    out = []
    for (sid, wi, seq) in dis:
        covered = False
        for (s2, w2, q2) in safe:
            if s2 != sid:
                continue
            if not ((w2, q2) < (wi, seq)):
                continue
            dw = 0 if w2 == wi else (wi - w2)
            if dw <= d:
                covered = True
                break
        out.append(1 if covered else 0)
    return out


def _old_coverage(safe, dis, d) -> dict:
    ind = _w16_ind(safe, dis, d)
    k, n = sum(ind), len(ind)
    return {
        "k": k,
        "n": n,
        "point": round(k / n, 4) if n else 0.0,
        "wilson_lb": round(loss_metric.wilson_lb(k, n), 4),
        "ind": ind,
    }


def _tuples(points: Iterable[loss_metric.Point]) -> list[tuple[str, int, int]]:
    return [(p.session_id, p.window_index, p.seq) for p in points]


def _session_points_map(dataset: trace_source.Dataset) -> dict[str, list[loss_metric.Point]]:
    return {sid: s.all_points() for sid, s in dataset.sessions.items()}


def _new_metrics(
    safe_points: Sequence[loss_metric.Point],
    dis_points: Sequence[loss_metric.Point],
    session_map: dict[str, list[loss_metric.Point]],
    ds: Sequence[int],
    caliber: str,
) -> dict:
    losses: list[int] = []
    for c in dis_points:
        sess_pts = session_map.get(c.session_id, [c])
        losses.append(
            loss_metric.loss_for_crash(c, safe_points, sess_pts, caliber=caliber)
        )
    summ = loss_metric.summarize_losses(losses, ds)
    summ["losses"] = losses
    return summ


# ---------------------------------------------------------------------------
# Placement builders that return Point sequences (safe points)
# ---------------------------------------------------------------------------


def _safe_from_features(feats: Sequence[crash_model.StepFeature]) -> list[loss_metric.Point]:
    return [
        loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical)
        for f in feats
    ]


def _placement_points(dataset, name: str, seed: int = 7):
    """Build a safe-point list for a named placement across the whole dataset."""
    out: list[loss_metric.Point] = []
    for sid, sess in dataset.sessions.items():
        feats = sess.features()
        if not feats:
            continue
        if name == "oracle_full":
            chosen = [
                crash_model.StepFeature(**{**f.__dict__}) for f in feats
            ]  # all working-window steps == every write is a checkpoint
        elif name == "close":
            chosen = crash_model.place_close(feats)
        elif name == "front":
            chosen = crash_model.place_front(feats, 1)
        elif name == "uniform":
            chosen = crash_model.place_uniform(feats, 1, seed)
        elif name == "danger_front":
            chosen = crash_model.place_danger_front(feats, "medium", 1)
        else:
            raise ValueError("unknown placement %r" % (name,))
        out.extend(_safe_from_features(chosen))
    return out


# ---------------------------------------------------------------------------
# Block 1: old vs new on the same canvas
# ---------------------------------------------------------------------------


def compare_old_vs_new(dataset, ds=(1, 3, 6, 12)) -> dict:
    canvas = dataset.canvas_points()
    dis = canvas
    session_map = _session_points_map(dataset)
    ds_list = list(ds)

    out = {"dataset": dataset.name, "canvas": {
        "n_windows": dataset.n_windows(),
        "n_working_windows": dataset.n_working_windows(),
        "n_empty_windows": dataset.n_empty_windows(),
        "n_disaster_points": len(dis),
        "n_sessions": len(dataset.sessions),
    }, "placements": {}}

    for name in ("oracle_full", "close", "front", "uniform"):
        seed = 7
        safe = _placement_points(dataset, name, seed)
        old = {int(d): {k: v for k, v in _old_coverage(_tuples(safe), _tuples(dis), d).items() if k != "ind"} for d in ds_list}
        new_ss = _new_metrics(safe, dis, session_map, ds_list, loss_metric.CALIBER_SESSION_START)
        new_ce = _new_metrics(safe, dis, session_map, ds_list, loss_metric.CALIBER_CEILING)
        out["placements"][name] = {
            "n_safe_points": len(safe),
            "old_coverage_window_d": old,
            "new_P_L_le_writestep_d_session_start": new_ss["p_le"],
            "new_mean_L": new_ss["mean_L"],
            "new_median_L": new_ss["median_L"],
            "new_P_L_le_writestep_d_ceiling": new_ce["p_le"],
            "new_n_no_safe_ceiling": sum(1 for L in new_ce["losses"] if L == loss_metric.L_CEILING),
        }
    return out


# ---------------------------------------------------------------------------
# Block 2: reindex before / after (same side placement)
# ---------------------------------------------------------------------------


def compare_reindex(dataset, ds=(1, 2)) -> dict:
    dis = dataset.canvas_points()
    out = {"dataset": dataset.name, "placements": {}, "gaps": {}}
    # per-session gap description
    for sid, sess in dataset.sessions.items():
        if len(sess.window_meta()) > 1:
            out["gaps"][sid] = reindex.gap_report(sess.window_meta())

    for name in ("close", "front"):
        safe = _placement_points(dataset, name)
        # old: original window_index
        old = {
            int(d): {k: v for k, v in _old_coverage(_tuples(safe), _tuples(dis), d).items() if k != "ind"}
            for d in ds
        }
        # new: reindex both safe and dis by each session's workload map
        safe_ri: list[loss_metric.Point] = []
        dis_ri: list[loss_metric.Point] = []
        for sid, sess in dataset.sessions.items():
            rmap = sess.reindex_map()
            safe_ri.extend(reindex.reindex_points([p for p in safe if p.session_id == sid], rmap))
            dis_ri.extend(reindex.reindex_points([p for p in dis if p.session_id == sid], rmap))
        new = {
            int(d): {k: v for k, v in _old_coverage(_tuples(safe_ri), _tuples(dis_ri), d).items() if k != "ind"}
            for d in ds
        }
        out["placements"][name] = {
            "old_window_index": old,
            "reindexed_workload_index": new,
        }
    return out


# ---------------------------------------------------------------------------
# Block 3: risk-conditioned crash -> uniform vs danger-front placement
# ---------------------------------------------------------------------------


def compare_crash_placement(
    dataset,
    tiers=("low", "medium", "high"),
    modes=("uniform_crash", "risk_conditioned"),
    n_seeds=40,
    ds=(1, 3, 6, 12),
) -> dict:
    ds_list = list(ds)
    out = {"dataset": dataset.name, "n_seeds": n_seeds, "blocks": {}}

    for mode in modes:
        for tier in tiers:
            acc = {"uniform": [], "danger_front": [], "front": [], "close": []}
            acc_dense = {"uniform": [], "danger_front": []}
            proxy_tp = proxy_fp = phys_total = 0
            for sid, sess in dataset.sessions.items():
                feats = sess.features()
                if not feats:
                    continue
                sess_pts = sess.all_points()
                for seed in range(n_seeds):
                    cs = crash_model.generate_crashes(feats, mode, tier, seed)
                    # Y_phys vs Y_proxy distinctness
                    phys = {(f.window_index, f.seq) for f in cs.y_phys}
                    proxy = {(f.window_index, f.seq) for f in cs.y_proxy}
                    phys_total += len(phys)
                    proxy_tp += len(phys & proxy)
                    proxy_fp += len(proxy - phys)
                    if not cs.y_phys:
                        continue
                    crash_pairs = [
                        (loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical), f)
                        for f in cs.y_phys
                    ]
                    placements = {
                        "uniform": crash_model.place_uniform(feats, 1, seed),
                        "danger_front": crash_model.place_danger_front(feats, tier, 1),
                        "front": crash_model.place_front(feats, 1),
                        "close": crash_model.place_close(feats),
                    }
                    for pname, chosen in placements.items():
                        safe = _safe_from_features(chosen)
                        for c, f in crash_pairs:
                            L = loss_metric.loss_for_crash(
                                c, safe, sess_pts, loss_metric.CALIBER_SESSION_START
                            )
                            acc[pname].append(L)
                            # placement sensitivity is concentrated in multi-step
                            # windows (W45 A3); track dense-only separately.
                            if f.window_size >= 3 and pname in acc_dense:
                                acc_dense[pname].append(L)
            block = {}
            for pname, losses in acc.items():
                block[pname] = loss_metric.summarize_losses(losses, ds_list)
                block[pname].pop("losses", None)
            dense = {}
            for pname, losses in acc_dense.items():
                dense[pname] = loss_metric.summarize_losses(losses, ds_list)
                dense[pname].pop("losses", None)
            # core effect: danger_front vs uniform
            u = acc["uniform"]
            d = acc["danger_front"]
            paired_mean_gap = (loss_metric.mean_loss(u) - loss_metric.mean_loss(d))
            gap_p = {
                int(dd): round(loss_metric.p_loss_le(d, dd) - loss_metric.p_loss_le(u, dd), 4)
                for dd in ds_list
            }
            du = acc_dense["uniform"]
            dd_ = acc_dense["danger_front"]
            dense_gap_p = {
                int(x): round(loss_metric.p_loss_le(dd_, x) - loss_metric.p_loss_le(du, x), 4)
                for x in ds_list
            }
            proxy_precision = (proxy_tp / (proxy_tp + proxy_fp)) if (proxy_tp + proxy_fp) else 0.0
            proxy_recall = (proxy_tp / phys_total) if phys_total else 0.0
            out["blocks"]["%s|%s" % (mode, tier)] = {
                "placements": block,
                "dense_window_size_ge_3": {
                    "placements": dense,
                    "core_effect_uniform_minus_dangerfront_meanL": round(
                        loss_metric.mean_loss(du) - loss_metric.mean_loss(dd_), 4
                    ),
                    "core_effect_P_le_dangerfront_minus_uniform": dense_gap_p,
                    "n_uniform_crashes": len(du),
                },
                "core_effect_uniform_minus_dangerfront_meanL": round(paired_mean_gap, 4),
                "core_effect_P_le_dangerfront_minus_uniform": gap_p,
                "y_phys_vs_y_proxy": {
                    "phys_total": phys_total,
                    "proxy_tp": proxy_tp,
                    "proxy_fp": proxy_fp,
                    "proxy_precision": round(proxy_precision, 4),
                    "proxy_recall": round(proxy_recall, 4),
                    "note": "Y_proxy is an audit signal, NOT ground truth; precision/recall < 1 by construction",
                },
            }
    return out
