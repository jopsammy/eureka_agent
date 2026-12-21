# -*- coding: utf-8 -*-
"""W53 — canvas-scaling shared instrument (group-level contract).

This module is the **group-level baseline** consumed by leaf1 / leaf2 / leaf3 of
W53.  It is *not* a full experiment; it only provides the instrument:

* a synthetic-canvas builder that grows the ~19-step S3 canvas to ``n`` steps by
  independent resampling of real session templates (fresh session ids -> fresh
  v3 ``risk_latent`` hashes; bytes resampled i.i.d. from the pooled empirical
  distribution).  No sample is reused across canvases.
* torch-free value engines (``SessionValue``) + exact-``C`` DP placement
  (``dp_exact``) reused from W50.
* vectorised ``P(V_lost <= d)`` evaluation over pooled crash events.
* a random-weight **null distribution** (>= N_NULL draws) of ``Delta = P(place) -
  P(value_oracle)`` on the *same* crash events (frozen W52 protocol).
* event-level bootstrap CI of ``Delta_clean = P(full_oracle) - P(value_oracle)``.
* a hazard-permutation control (red-first "known no-effect" counterfactual).

Design notes / honest boundaries
--------------------------------
* model-conditional: everything is relative to the frozen v3 crash model.  No
  real-world / product / causal claim.
* ``n`` = number of recorded write-step *points* on the canvas (matches the
  ~19 real S3 points).
* only the instrument lives here; each leaf owns its own n / rho / arm choices.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass

import numpy as np

from .. import crash_model, crash_model_v3, trace_source
from ..w48.equal_budget import budget_count
from ..w50.value_loss import SessionValue, seq_of_nearest_earlier, dp_exact

TIER = "high"
ARMS = ("bytes", "graded")


# ---------------------------------------------------------------------------
# deterministic seeding
# ---------------------------------------------------------------------------
def stable_seed(*parts) -> int:
    key = "|".join(str(p) for p in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big") % (2 ** 63)


def _rng(*parts) -> np.random.Generator:
    return np.random.default_rng(stable_seed(*parts))


# ---------------------------------------------------------------------------
# session data model (mirrors W52's _session_build)
# ---------------------------------------------------------------------------
@dataclass
class SessionInfo:
    sid: str
    feats: list
    points: list
    seq_order: list
    n: int
    feats_by_seq: dict
    sv: dict
    C1: int


# ---------------------------------------------------------------------------
# template loading (real S3 structure + pooled byte distribution)
# ---------------------------------------------------------------------------
def load_templates(base: str, arm: str = "S3"):
    """Return ``(templates, bytes_pool)`` from the real W40b canvas.

    ``templates`` = list of per-session step lists ``[(window_index,
    bytes_logical), ...]`` in (window, seq) order.  ``bytes_pool`` = every real
    recorded ``bytes_logical`` (the empirical value distribution to resample).
    """
    ds = trace_source.load_w40b(base, arm)
    templates: list[list[tuple[int, int]]] = []
    bytes_pool: list[int] = []
    for sid in sorted(ds.sessions):
        feats = ds.sessions[sid].features()
        if not feats:
            continue
        tmpl = [(int(f.window_index), int(f.bytes_logical))
                for f in sorted(feats, key=lambda x: (x.window_index, x.seq))]
        templates.append(tmpl)
        bytes_pool.extend(int(f.bytes_logical) for f in feats)
    if not templates:
        raise FileNotFoundError("no usable templates under %r arm=%r" % (base, arm))
    return templates, bytes_pool


def real_canvas(base: str, arm: str = "S3") -> dict:
    """The real (un-scaled) S3 canvas as ``{sid: SessionInfo}`` (n = 19)."""
    ds = trace_source.load_w40b(base, arm)
    out = {}
    for sid in sorted(ds.sessions):
        feats = ds.sessions[sid].features()
        if not feats:
            continue
        out[sid] = _build_session_info(str(sid), feats)
    return out


# ---------------------------------------------------------------------------
# build a synthetic session from (window_index, bytes) steps
# ---------------------------------------------------------------------------
def _build_session_info(sid: str, feats: list) -> SessionInfo:
    from ..loss_metric import Point
    feats = sorted(feats, key=lambda x: (x.window_index, x.seq))
    points = [Point(sid, int(f.window_index), int(f.seq), int(f.bytes_logical)) for f in feats]
    seq_order = sorted(int(f.seq) for f in feats)
    return SessionInfo(
        sid=sid,
        feats=feats,
        points=points,
        seq_order=seq_order,
        n=len(seq_order),
        feats_by_seq={int(f.seq): f for f in feats},
        sv={a: SessionValue(points, a) for a in ("bytes", "graded")},
        C1=budget_count(feats, 1),
    )


def _make_step_features(sid: str, steps: list[tuple[int, int]]) -> list:
    """Build StepFeature list from ``(window_index, bytes_logical)`` steps.

    ``seq`` is assigned contiguous 1..m in (window, position) order; per-session
    ``bytes_norm`` / ``big_run_indicator`` recomputed exactly like
    ``trace_source.Session.features``.
    """
    # group by window preserving given order
    by_win: dict[int, list[int]] = {}
    for wi, bts in steps:
        by_win.setdefault(int(wi), []).append(int(bts))
    max_bytes = max((b for _, b in steps), default=0) or 1
    feats = []
    seq = 0
    for wi in sorted(by_win):
        arr = by_win[wi]
        size = len(arr)
        large = [(b / float(max_bytes)) >= 0.5 for b in arr]
        for pos, bts in enumerate(arr):
            seq += 1
            run = 0.0
            left = large[pos] and pos > 0 and large[pos - 1]
            right = large[pos] and pos + 1 < size and large[pos + 1]
            if large[pos] and (left or right):
                run = 1.0
            feats.append(crash_model.StepFeature(
                session_id=sid,
                window_index=int(wi),
                seq=seq,
                pos_in_window=pos,
                window_size=size,
                bytes_logical=int(bts),
                bytes_norm=bts / float(max_bytes),
                big_run_indicator=run,
            ))
    return feats


def make_canvas(n_target: int, canvas_seed: int, templates, bytes_pool) -> dict:
    """Build a synthetic canvas of **exactly** ``n_target`` steps.

    Sessions are drawn (with replacement) from the real templates; each gets a
    fresh unique ``session_id`` (so the v3 hash risk stream is fresh) and every
    step's ``bytes_logical`` is an independent draw from ``bytes_pool``.  No
    sample (session / bytes row) is reused across different ``canvas_seed``.
    """
    if n_target <= 0:
        raise ValueError("n_target must be positive")
    rng = _rng("w53canvas", n_target, canvas_seed)
    out: dict[str, SessionInfo] = {}
    total = 0
    k = 0
    while total < n_target:
        tmpl = templates[int(rng.integers(len(templates)))]
        remaining = n_target - total
        if len(tmpl) > remaining:
            tmpl = tmpl[:remaining]
        steps = [(wi, int(bytes_pool[int(rng.integers(len(bytes_pool)))])) for (wi, _b) in tmpl]
        sid = "syn%d_%d_%d" % (n_target, canvas_seed, k)
        feats = _make_step_features(sid, steps)
        out[sid] = _build_session_info(sid, feats)
        total += len(feats)
        k += 1
    assert total == n_target, (total, n_target)
    return out


# ---------------------------------------------------------------------------
# hazard maps + placement
# ---------------------------------------------------------------------------
def hazard_map(info: SessionInfo, tier: str, rho: float) -> dict:
    return {int(f.seq): float(crash_model_v3.hazard_v3(f, tier, rho)) for f in info.feats}


def place_by_weights(info: SessionInfo, arm: str, k: int, d: int, weight_by_seq: dict) -> list:
    so = info["seq_order"] if isinstance(info, dict) else info.seq_order
    sv = info["sv"][arm] if isinstance(info, dict) else info.sv[arm]
    C = info["C1"] if isinstance(info, dict) else info.C1
    ew = np.asarray([float(weight_by_seq.get(s, 0.0)) for s in so], dtype=float)
    if float(ew.sum()) <= 0.0:
        ew = np.ones(len(so), dtype=float)
    _, sel = dp_exact(sv.step_cum, ew, len(so), C, d)
    return sorted(so[i] for i in sel)


def place_value_oracle(info: SessionInfo, arm: str, k: int, d: int) -> list:
    so = info.seq_order
    return place_by_weights(info, arm, k, d, {s: 1.0 for s in so})


# ---------------------------------------------------------------------------
# event pool + vectorised P(V_lost <= d)
# ---------------------------------------------------------------------------
def crash_events(sessions: dict, tier: str, rho: float, n_seeds: int,
                 seed_tag: str = "", legacy_seed: bool = False) -> dict:
    """Pool crash events as ``{sid: np.array(sorted crash seqs)}``.

    ``legacy_seed=True`` reproduces W51's draw exactly (per-session seed ``s``,
    0..n_seeds-1, identical across sessions) so the n=19 slice can be compared
    against the frozen W51/W52 numbers.  Default: per-``(sid, seed, rho, tag)``
    stable seeds (sessions independent).  Duplicate seqs across seeds are kept
    (they are MC samples).
    """
    out: dict[str, list[int]] = {}
    for sid, info in sessions.items():
        acc: list[int] = []
        for s in range(n_seeds):
            if legacy_seed:
                sd = int(s)
            else:
                sd = stable_seed("w53crash", tier, rho, sid, s, seed_tag) % (2 ** 31)
            cs = crash_model_v3.generate_crashes_v3(info.feats, "risk_conditioned", tier, rho, sd)
            acc.extend(int(f.seq) for f in cs.y_phys)
        out[sid] = acc
    return {sid: np.asarray(sorted(v), dtype=np.int64) for sid, v in out.items() if v}


def _cum_le_vec(sv: SessionValue, seqs: np.ndarray) -> np.ndarray:
    if sv.n == 0:
        return np.zeros_like(seqs, dtype=float)
    mn, mx = sv.min_seq, sv.max_seq
    cum = np.asarray(sv.cum, dtype=float)
    x = np.clip(seqs, mn - 1, mx)
    return cum[(x - mn + 1)]


def count_le(sessions: dict, arm: str, safe_map: dict, events_by_sid: dict, d: int):
    """Return ``(hits, total)`` of ``P(V_lost <= d)`` over pooled crash events."""
    hits = 0
    total = 0
    for sid, cs in events_by_sid.items():
        if cs.size == 0:
            continue
        sv = sessions[sid].sv[arm]
        safe = np.asarray(sorted(safe_map.get(sid, [])), dtype=np.int64)
        total += int(cs.size)
        if safe.size == 0:
            vl = _cum_le_vec(sv, cs)
        else:
            j = np.searchsorted(safe, cs, side="left") - 1
            valid = j >= 0
            prev = np.where(valid, safe[np.clip(j, 0, None)], sv.min_seq - 1)
            vl = _cum_le_vec(sv, cs) - _cum_le_vec(sv, prev)
        hits += int(np.count_nonzero(vl <= int(d)))
    return hits, total


def p_le(sessions: dict, arm: str, safe_map: dict, events_by_sid: dict, d: int) -> float:
    hits, total = count_le(sessions, arm, safe_map, events_by_sid, d)
    return (hits / total) if total else 0.0


# ---------------------------------------------------------------------------
# Delta_clean (full_oracle - value_oracle) + bootstrap CI
# ---------------------------------------------------------------------------
def delta_clean(sessions: dict, arm: str, k: int, d: int, tier: str, rho: float,
                events_by_sid: dict) -> dict:
    vo = {sid: place_value_oracle(info, arm, k, d) for sid, info in sessions.items()}
    fo = {sid: place_by_weights(info, arm, k, d, hazard_map(info, tier, rho))
          for sid, info in sessions.items()}
    p_vo = p_le(sessions, arm, vo, events_by_sid, d)
    p_fo = p_le(sessions, arm, fo, events_by_sid, d)
    return {
        "p_value_oracle": p_vo,
        "p_full_oracle": p_fo,
        "delta_clean_pp": (p_fo - p_vo) * 100.0,
        "safe_value_oracle": vo,
        "safe_full_oracle": fo,
    }


def _per_event_flags(sessions, arm, safe_map, events_by_sid, d) -> dict:
    """``{sid: bool array of (V_lost <= d)}`` per pooled event (order preserved)."""
    out = {}
    for sid, cs in events_by_sid.items():
        if cs.size == 0:
            continue
        sv = sessions[sid].sv[arm]
        safe = np.asarray(sorted(safe_map.get(sid, [])), dtype=np.int64)
        if safe.size == 0:
            vl = _cum_le_vec(sv, cs)
        else:
            j = np.searchsorted(safe, cs, side="left") - 1
            valid = j >= 0
            prev = np.where(valid, safe[np.clip(j, 0, None)], sv.min_seq - 1)
            vl = _cum_le_vec(sv, cs) - _cum_le_vec(sv, prev)
        out[sid] = (vl <= int(d))
    return out


def bootstrap_delta_ci(sessions, arm, safe_fo, safe_vo, events_by_sid, d,
                       n_boot: int = 500, seed_tag: str = "") -> dict:
    """Event-level bootstrap 95% CI of ``Delta_clean`` (placements held fixed)."""
    f_fo = _per_event_flags(sessions, arm, safe_fo, events_by_sid, d)
    f_vo = _per_event_flags(sessions, arm, safe_vo, events_by_sid, d)
    # concatenate in a stable sid order
    sids = sorted(f_fo)
    a_fo = np.concatenate([f_fo[s] for s in sids]) if sids else np.zeros(0, dtype=bool)
    a_vo = np.concatenate([f_vo[s] for s in sids]) if sids else np.zeros(0, dtype=bool)
    n = int(a_fo.size)
    if n == 0:
        return {"ci95_pp": [0.0, 0.0], "n_events": 0}
    rng = _rng("w53boot", seed_tag, arm, d, n)
    idx = rng.integers(0, n, size=(int(n_boot), n))
    d_boot = (a_fo[idx].mean(axis=1) - a_vo[idx].mean(axis=1)) * 100.0
    return {
        "delta_clean_mean_pp": float(d_boot.mean()),
        "ci95_pp": [float(np.percentile(d_boot, 2.5)), float(np.percentile(d_boot, 97.5))],
        "n_events": n,
        "n_boot": int(n_boot),
    }


# ---------------------------------------------------------------------------
# random-weight null distribution (frozen W52 protocol)
# ---------------------------------------------------------------------------
def null_distribution(sessions: dict, arm: str, k: int, d: int,
                      events_by_sid: dict, p_vo: float,
                      n_null: int = 500, seed_tag: str = "") -> dict:
    """Random-weight null of ``Delta = P(place) - P(value_oracle)`` in pp.

    A DP fed with i.i.d. uniform random per-step weights can still beat
    ``value_oracle`` on a small clustered canvas.  This returns the null
    distribution (mean / p95 / p99 / max) at the *same* crash events.
    """
    rng = _rng("w53null", seed_tag, arm, k, d)
    out = np.empty(int(n_null), dtype=float)
    for t in range(int(n_null)):
        safe = {}
        for sid, info in sessions.items():
            w = {s: float(rng.random()) for s in info.seq_order}
            safe[sid] = place_by_weights(info, arm, k, d, w)
        out[t] = (p_le(sessions, arm, safe, events_by_sid, d) - p_vo) * 100.0
    return {
        "n_null": int(n_null),
        "mean_pp": float(out.mean()),
        "sd_pp": float(out.std(ddof=1)) if out.size > 1 else 0.0,
        "p95_pp": float(np.percentile(out, 95)),
        "p99_pp": float(np.percentile(out, 99)),
        "max_pp": float(out.max()),
        "samples_pp": [round(float(x), 4) for x in out[:20]],
    }


# ---------------------------------------------------------------------------
# hazard-permutation control (red-first "known no-effect")
# ---------------------------------------------------------------------------
def permuted_hazard_maps(sessions: dict, hazard_by_sid: dict, seed_tag: str = "") -> dict:
    """Permute hazard values **within each session** (destroys spatial alignment)."""
    out = {}
    for sid, info in sessions.items():
        rng = _rng("w53perm", seed_tag, sid)
        seqs = list(info.seq_order)
        vals = np.asarray([hazard_by_sid[sid][s] for s in seqs], dtype=float)
        perm = rng.permutation(vals)
        out[sid] = {s: float(perm[i]) for i, s in enumerate(seqs)}
    return out


__all__ = [
    "TIER", "ARMS", "SessionInfo",
    "stable_seed", "load_templates", "real_canvas", "make_canvas",
    "hazard_map", "permuted_hazard_maps", "place_by_weights", "place_value_oracle",
    "crash_events", "count_le", "p_le",
    "delta_clean", "bootstrap_delta_ci", "null_distribution",
]
