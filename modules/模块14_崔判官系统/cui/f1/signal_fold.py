# -*- coding: utf-8 -*-
"""W70 signal FOLD + WEIGHT analysis (READ-ONLY, new module; no interface change).

Motivation (human plain understanding)
--------------------------------------
W65/W67 handled the "tool-error / retry" class by **whole-class exclusion** (keep
only Tier-1 = S2 validation/command-failure + S6 public-deny).  The human rejected
that as counter-intuitive.  The proposed strategy is **high folding + weighting**:

    within ``n`` steps, if the **same type** (retry / tool-error) fires ``>= m``
    times, fold the burst into **ONE** signal weighted ``w_fold`` (a hair above a
    normal signal, because super-repetition is genuinely stronger than a normal
    signal); everything else stays weight 1.0.

This module implements that folding on the kernel-DB trace, builds three signal
sets and their per-step labels, so a runner can compare:

* **X — exclude**  : Tier-1 only (S2 ∪ S6), weight 1.0.  [status quo]
* **Y — fold+weight**: Tier-1 (weight 1.0) + Tier-2 folded per-type (folded bursts
  weight ``w_fold``, non-folded weight 1.0).
* **Z — full**     : every signal (S2 ∪ S6 ∪ S3 ∪ S5), weight 1.0, no folding.
  [W63 union]

Design decisions (honest, documented)
-------------------------------------
1. **Foldable Tier-2 types.**  The human's target is the *retry / tool-error*
   class.  The kernel has two step-alignable Tier-2 types (W65): ``S3`` ordinary
   tool error and ``S5`` user interrupt / abort.  Folding is applied **per type**
   (``同一类型``): ``S3`` bursts collapse among ``S3``; ``S5`` bursts collapse among
   ``S5``.  (S5 mostly no-ops because an abort usually terminates the session.)
2. **Window unit = "step".**  A "step" is a kernel ``step-start`` part.  Events are
   mapped to their **step-order** (``bisect_right(step_indices, part) - 1``, the
   in-progress step at which the part fires — identical to W65 ``crashes``).  The
   fold window of width ``n`` steps is ``[step_order, step_order + n - 1]``.
3. **Representative part.**  A folded burst is represented at the **first event's
   part index** so the W65 part-index label window ``(step_part, last]`` is kept
   verbatim — this makes X reproduce W65 Tier-1 (all events kept, no fold) and Z
   reproduce W63 union (all events kept) *exactly*.
4. **Weighting enters the density / load accounting, not the frozen binary
   policy.**  ``F1Policy.observe(hit: bool)`` is a frozen binary Bernoulli update;
   injecting fractional weights would need an interface change (forbidden).  So
   ``w_fold`` scales the **event-mass ledger** (weighted base rate / weighted load)
   while the per-step **dot probability** (binary presence) and its AUC/ECE are
   governed by the folded event *set* ``(n, m)``.  ⇒ binary AUC is invariant to
   ``w_fold`` at fixed ``(n, m)`` — this is a *feature of the frozen binary
   interface*, verified red-first, not a bug.

Claim ceiling ``model-conditional``.  Read-only: no writes to product / frozen
objects / ``public/**``.  Reuses ``signal_tier`` classification + ``dataset``
iteration so the Tier-1 / union event sets match W65/W63.
"""

from __future__ import annotations

import bisect
import sqlite3
from collections import OrderedDict
from typing import Any

from .dataset import ABORT_ERROR_NAMES, _parse_json, iter_session_parts
from .features import FeatureAccumulator
from .signal_tier import _classify_tool

# Parameter grids (task minimum set — do not expand).
FOLD_GRID_N = (3, 5, 10)
FOLD_GRID_M = (2, 3, 5)
W_FOLD_GRID = (1.0, 1.5, 2.0)

#: Tier-2 types that are folded per-type in strategy Y.
FOLDABLE_TYPES = ("s3", "s5")
#: Tier-1 (loss precursors, never folded).
TIER1_TYPES = ("s2", "s6")

STRATEGIES = ("X", "Y", "Z")


# ---------------------------------------------------------------------------
# Fold primitive (pure)
# ---------------------------------------------------------------------------
def fold_events(events: list[tuple[int, int]], n: int, m: int) -> list[tuple[int, int, bool]]:
    """Fold same-type burst events.

    Parameters
    ----------
    events:
        ``[(part_index, step_order), ...]`` sorted ascending by ``part_index``
        (thus non-decreasing ``step_order``).  Same-type only.
    n, m:
        fold window width in **steps** and the burst threshold.

    Returns
    -------
    ``[(part_index, step_order, is_folded), ...]`` — one entry per emitted signal.
    A maximal ``n``-step window holding ``>= m`` events emits **one** folded entry
    at the window's first event; otherwise the single event is emitted unfolded.
    """
    if n < 1:
        raise ValueError("fold window n must be >= 1")
    if m < 2:
        raise ValueError("fold threshold m must be >= 2 (a fold needs repeats)")
    k = len(events)
    out: list[tuple[int, int, bool]] = []
    i = 0
    while i < k:
        w_lo = events[i][1]
        w_hi = w_lo + n - 1  # inclusive n-step window
        j = i
        while j < k and events[j][1] <= w_hi:
            j += 1
        count = j - i
        if count >= m:
            out.append((events[i][0], events[i][1], True))
            i = j
        else:
            out.append((events[i][0], events[i][1], False))
            i += 1
    return out


def fold_counts(events: list[tuple[int, int]], n: int, m: int) -> dict:
    folded = fold_events(events, n, m)
    n_fold = sum(1 for e in folded if e[2])
    n_single = len(folded) - n_fold
    return OrderedDict(
        raw=len(events),
        emitted=len(folded),
        n_folded_signals=n_fold,
        n_single_signals=n_single,
        # number of raw events absorbed into folded signals
        absorbed=len(events) - len(folded),
    )


# ---------------------------------------------------------------------------
# Single DB scan → per-session store (features + per-type event part indices)
# ---------------------------------------------------------------------------
def _load_abort_messages(conn: sqlite3.Connection) -> set[str]:
    aborts: set[str] = set()
    for row in conn.execute("SELECT id, data FROM message"):
        data = _parse_json(row[1])
        err = data.get("error")
        if isinstance(err, dict) and err.get("name") in ABORT_ERROR_NAMES:
            aborts.add(row[0])
    return aborts


def build_sessions(db: str | sqlite3.Connection) -> tuple[list[dict], dict]:
    """Scan the kernel DB once; return per-session store + event-frequency meta.

    Each session dict:
        sid, step_parts (list[int]), n_steps,
        features (list[dict] past-only at each step, W63 FeatureAccumulator),
        ev (dict type -> list[int] of event part indices) for s2/s6/s3/s5.
    Only sessions with >= 1 step-start are kept (so strategy splits coincide).
    """
    own = isinstance(db, str)
    conn = sqlite3.connect(db) if own else db
    conn.row_factory = sqlite3.Row
    try:
        aborts = _load_abort_messages(conn)
        sessions: list[dict] = []
        counts = OrderedDict(
            S2_exit_nonzero=0, S6_public_deny=0, S3_tool_error=0, S5_abort_aligned=0,
            sessions_total=0, sessions_with_tier1=0, sessions_with_tier2=0,
        )
        for sid, rows in iter_session_parts(conn):
            sess = _build_one_session(sid, rows, aborts)
            if sess is None:
                continue
            sessions.append(sess)
            counts["S2_exit_nonzero"] += len(sess["ev"]["s2"])
            counts["S6_public_deny"] += len(sess["ev"]["s6"])
            counts["S3_tool_error"] += len(sess["ev"]["s3"])
            counts["S5_abort_aligned"] += len(sess["ev"]["s5"])
            counts["sessions_total"] += 1
            if sess["ev"]["s2"] or sess["ev"]["s6"]:
                counts["sessions_with_tier1"] += 1
            if sess["ev"]["s3"] or sess["ev"]["s5"]:
                counts["sessions_with_tier2"] += 1
        return sessions, counts
    finally:
        if own:
            conn.close()


def _build_one_session(sid: str, rows: list[tuple], aborts: set[str]) -> dict | None:
    n = len(rows)
    parsed = []
    for idx, (_pid, mid, ts, data) in enumerate(rows):
        part = _parse_json(data)
        parsed.append((idx, part.get("type") or "?", part, mid, float(ts or 0)))

    # abort marking: last part index of each aborted message (matches W63/W65).
    last_index_by_msg: dict[str, int] = {}
    for idx, (_i, _k, _p, mid, _t) in enumerate(parsed):
        if mid is not None:
            last_index_by_msg[mid] = idx
    abort_parts: set[int] = set()
    for mid in aborts:
        j = last_index_by_msg.get(mid)
        if j is not None:
            abort_parts.add(j)

    ev = {"s2": [], "s6": [], "s3": [], "s5": []}
    for idx, (_i, kind, part, _mid, _ts) in enumerate(parsed):
        if kind == "tool":
            is_s2, is_s6, is_s3 = _classify_tool(part)
            if is_s2:
                ev["s2"].append(idx)
            elif is_s6:
                ev["s6"].append(idx)
            elif is_s3:
                ev["s3"].append(idx)
        if idx in abort_parts:
            ev["s5"].append(idx)

    step_parts = [idx for idx, (_i, kind, _p, _m, _t) in enumerate(parsed) if kind == "step-start"]
    if not step_parts:
        return None

    # per-step past-only features (verbatim W63/W65 accumulator semantics).
    acc = FeatureAccumulator()
    feats: list[dict] = []
    cursor = 0
    for step_i in step_parts:
        while cursor < step_i:
            idx, kind, _p, _m, ts = parsed[cursor]
            tool_name = None
            failed = False
            if kind == "tool":
                is_s2, is_s6, is_s3 = _classify_tool(_p)
                # match W65's FeatureAccumulator feed: failed = S2 or S3 (S6 NOT failed)
                failed = bool(is_s2 or is_s3)
                tool_name = _p.get("tool")
            acc.observe_part(kind, tool_name=tool_name, failed=failed, ts=ts)
            cursor += 1
        feats.append(acc.features(now_ts=parsed[step_i][4]))

    return OrderedDict(
        sid=sid,
        step_parts=step_parts,
        n_steps=len(step_parts),
        n_parts=n,
        features=feats,
        ev=ev,
    )


# ---------------------------------------------------------------------------
# Strategy → per-session representative events (part, step_order, is_folded)
# ---------------------------------------------------------------------------
def _part_to_step_order(step_parts: list[int], part: int) -> int:
    return bisect.bisect_right(step_parts, part) - 1


def _type_events(sess: dict, typ: str) -> list[tuple[int, int]]:
    return [(p, _part_to_step_order(sess["step_parts"], p)) for p in sess["ev"][typ]]


def strategy_events(sess: dict, strategy: str, n: int | None = None, m: int | None = None):
    """Return ``[(part, step_order, is_folded), ...]`` for a strategy on a session."""
    if strategy == "X":
        out = []
        for typ in TIER1_TYPES:
            for p, so in _type_events(sess, typ):
                out.append((p, so, False))
        return sorted(out)
    if strategy == "Z":
        out = []
        for typ in ("s2", "s6", "s3", "s5"):
            for p, so in _type_events(sess, typ):
                out.append((p, so, False))
        return sorted(out)
    if strategy == "Y":
        if n is None or m is None:
            raise ValueError("strategy Y needs fold params (n, m)")
        out = []
        for typ in TIER1_TYPES:
            for p, so in _type_events(sess, typ):
                out.append((p, so, False))
        for typ in FOLDABLE_TYPES:
            out.extend(fold_events(_type_events(sess, typ), n, m))
        return sorted(out)
    raise ValueError("unknown strategy %r" % (strategy,))


# ---------------------------------------------------------------------------
# Labels (part-index window, verbatim W65 W_win; cutoff = last part)
# ---------------------------------------------------------------------------
def labels_for_session(sess: dict, events, w_fold: float):
    """Per-step ``(y_bin, w_future)`` for the W_win part-index window.

    ``y_bin[k] = 1`` iff a representative event part lies in ``(step_parts[k], last]``.
    ``w_future[k]`` = max event weight in that window (0 if none), weight =
    ``w_fold`` if folded else 1.0.  (The part-index window matches W65 exactly so
    X/Z reproduce W65/W63 when there is no folding.)
    """
    n_parts = sess["n_parts"]
    last = n_parts - 1
    # suffix max weight and suffix presence over part index (inclusive scanning)
    rep_weight: dict[int, float] = {}
    presence = [0] * n_parts
    wmax = [0.0] * n_parts
    for p, _so, is_folded in events:
        if p < 0 or p >= n_parts:
            continue
        w = float(w_fold) if is_folded else 1.0
        presence[p] = 1
        if w > wmax[p]:
            wmax[p] = w
        rep_weight[p] = max(rep_weight.get(p, 0.0), w)
    # suffix from the end: suf_bin[i] = any event in [i, last]; suf_w[i] = max in [i, last]
    suf_bin = [0] * (n_parts + 1)
    suf_w = [0.0] * (n_parts + 1)
    for i in range(n_parts - 1, -1, -1):
        suf_bin[i] = 1 if (presence[i] or suf_bin[i + 1]) else 0
        suf_w[i] = max(wmax[i], suf_w[i + 1])
    y = []
    fw = []
    for step_i in sess["step_parts"]:
        if step_i + 1 > last:
            y.append(0)
            fw.append(0.0)
        else:
            y.append(suf_bin[step_i + 1])
            fw.append(suf_w[step_i + 1])
    return y, fw


def crash_step_orders(sess: dict, events) -> list[int]:
    """Crash (event) step-orders for the W55 loss metric (one per representative)."""
    return [so for (_p, so, _f) in events if so >= 0]


# ---------------------------------------------------------------------------
# Red-first self-checks (pure; the runner asserts every pair passes)
# ---------------------------------------------------------------------------
def _identity_fold(events, n, m):
    """Broken fold: returns input unchanged (never collapses a burst)."""
    return [(p, so, False) for (p, so) in events]


def selftest() -> list[dict]:
    """Return red-first checks; each = {name, red_ok, green_ok, detail}."""
    checks: list[dict] = []

    def add(name, red_ok, green_ok, detail):
        checks.append(OrderedDict(name=name, red_ok=bool(red_ok),
                                  green_ok=bool(green_ok),
                                  passed=bool(red_ok and green_ok), detail=detail))

    # 1) REQUIRED: folding must not leave the event count unchanged on a real burst.
    burst = [(p, so) for so, p in enumerate([0, 0, 1, 1, 2])]  # 5 events over 3 steps
    real = fold_events(burst, n=3, m=2)
    broken = _identity_fold(burst, 3, 2)
    add("fold_collapses_burst_strictly",
        red_ok=(len(broken) == len(burst)),             # broken: no reduction
        green_ok=(len(real) < len(burst)),              # real: collapses
        detail="raw=5 folded=%d (broken=%d)" % (len(real), len(broken)))

    # 2) Folding never increases event count for ANY param / any input (monotone).
    inputs = [
        [(0, 0)],
        [(0, 0), (0, 0), (0, 0)],
        sorted([(p, so) for so, p in enumerate([0, 1, 2, 3, 4, 5])]),
        burst,
    ]
    mono_ok = True
    for ev in inputs:
        for n in FOLD_GRID_N:
            for m in FOLD_GRID_M:
                if len(fold_events(ev, n, m)) > len(ev):
                    mono_ok = False
    add("folding_never_increases_count",
        red_ok=True,  # no 'broken' variant needed; this is a global invariant
        green_ok=mono_ok,
        detail="all grids len(folded)<=len(raw): %s" % mono_ok)

    # 3) A broken fold that DUPLICATES (emits raw + folded => more than input)
    #    must be detected by the "never increases count" invariant.
    def _broken_duplicate(events, n, m):
        raw_singles = [(p, so, False) for (p, so) in events]
        return raw_singles + fold_events(events, n, m)
    dup = _broken_duplicate(burst, 3, 2)
    add("rejects_duplicating_fold",
        red_ok=(len(dup) > len(burst)),
        green_ok=(len(fold_events(burst, 3, 2)) <= len(burst)),
        detail="dup=%d gt raw=%d" % (len(dup), len(burst)))

    # 4) Bad params must raise (m<2 or n<1).
    def _raises(fn):
        try:
            fn()
            return False
        except (ValueError, AssertionError):
            return True
    add("rejects_bad_params",
        red_ok=_raises(lambda: fold_events(burst, n=0, m=2)),
        green_ok=_raises(lambda: fold_events(burst, n=3, m=1)),
        detail="n<1 and m<2 both raise")

    # 5) Threshold respected: burst of exactly m folds; m-1 does not.
    three = [(p, so) for so, p in enumerate([0, 0, 0])]  # 3 events same/near step
    f_at_m3 = fold_events(three, n=3, m=3)
    f_at_m5 = fold_events(three, n=3, m=5)
    add("threshold_boundary",
        red_ok=(len(f_at_m5) == 3),                    # below threshold: no fold
        green_ok=(len(f_at_m3) == 1),                  # at threshold: single fold
        detail="m=3 ->%d, m=5 ->%d" % (len(f_at_m3), len(f_at_m5)))

    return checks


__all__ = [
    "FOLD_GRID_N", "FOLD_GRID_M", "W_FOLD_GRID", "FOLDABLE_TYPES", "TIER1_TYPES",
    "STRATEGIES", "fold_events", "fold_counts", "build_sessions", "strategy_events",
    "labels_for_session", "crash_step_orders", "selftest",
]
