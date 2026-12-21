# -*- coding: utf-8 -*-
"""W65 signal tiering + tiered-label dataset (READ-ONLY analysis, new module).

Purpose
-------
W63 evaluated ``F1(q)`` on the **union** signal set (S2 ∪ S3 ∪ S5) and found it
**not sparse** (``E[p] ≈ 0.476 ≈ base rate``).  W65 asks the positive question:
if we keep only the **loss-related** (Tier-1) signals and drop the everyday
self-correction signals (Tier-2), does the signal-probability point process
become sparse?

Signal tiers (handwritten notes §115 + W62B §1/§4)
---------------------------------------------------
* **Tier-1 (loss / contamination precursors — should be rare)**
  - ``S1`` rollback execution  — *side source only* (module14 journal); **not
    step-alignable** to a kernel session, so excluded from the per-step dataset
    (honest boundary, reported separately).
  - ``S2`` validation / test / command failure — kernel DB: a **``tool`` part that
    completed with a non-zero exit** (``state.status != "error"`` ∧
    ``metadata.exit != 0``).  This is the classic "command ran, exited non-zero"
    signal.
  - ``S6`` non-Geass touch of ``public/`` denied — kernel DB: a ``tool`` part with
    ``state.status == "error"`` whose error is the permission-block rule *and*
    whose command targets ``public/``.  (U1 ``events.jsonl`` is a side count.)
* **Tier-2 (daily self-correction / not by itself loss)**
  - ``S3`` ordinary tool error — ``state.status == "error"`` (excluding S6).
  - ``S4`` retry storm — not directly observable per step here (not modelled).
  - ``S5`` user interrupt — ``MessageAbortedError`` on a message (marked like W63
    at the last part of the aborted message).

Disjointness: S2 (completed, exit≠0) and S3/S6 (status==error) are disjoint by
construction.  S6 is peeled out of ``status==error`` so S3 and S6 never overlap.
Union (W63 replication) = S2 ∪ S3 ∪ S6 ∪ S5 = (status==error) ∪ (completed exit≠0) ∪ abort.

``W_win`` window and the ``(t, cutoff]`` label rule are copied verbatim from
``dataset.py`` so the union numbers reproduce W63 exactly (sanity anchor).

Claim ceiling ``model-conditional``.  No writes to product code / frozen objects.
"""

from __future__ import annotations

import bisect
import os
import sqlite3
from typing import Any

from .dataset import ABORT_ERROR_NAMES, K_TYPE, _parse_json, iter_session_parts
from .features import FeatureAccumulator

#: tools whose permission-block error is the governance rule text
_PERMISSION_BLOCK_SENTINEL = "rule which prevents"
#: sub-path markers that identify a touch of the protected contract area
_PUBLIC_MARKER = "public"


def _classify_tool(part: dict) -> tuple[bool, bool, bool]:
    """Return ``(is_s2, is_s6, is_s3)`` for one parsed ``tool`` part.

    * ``is_s2`` — completed (status != error) with ``metadata.exit != 0``.
    * ``is_s6`` — status error whose message is the permission-block rule and
      whose command references ``public/``.
    * ``is_s3`` — any other status==error (ordinary tool error / abort-as-error).
    These three are mutually exclusive.
    """

    state = part.get("state") or {}
    status = state.get("status")
    if status == "error":
        err = str(state.get("error") or "")
        inp = state.get("input") or {}
        cmd = str(inp.get("command") or "") if isinstance(inp, dict) else ""
        if _PERMISSION_BLOCK_SENTINEL in err and _PUBLIC_MARKER in cmd.lower():
            return (False, True, False)
        return (False, False, True)
    meta = state.get("metadata") or {}
    exit_code = meta.get("exit")
    if exit_code is not None and exit_code != 0:
        return (True, False, False)
    return (False, False, False)


def _iter_part_signals(rows: list[tuple], aborts: set[str]):
    """Yield per-part ``(kind, is_s2, is_s6, is_s3, is_s5, ts, mid)``.

    ``is_s5`` (abort) is only marked at the last part of each aborted message,
    matching ``dataset.py``.
    """

    seq = []
    for _pid, mid, ts, data in rows:
        part = _parse_json(data)
        kind = part.get("type") or "?"
        s2 = s6 = s3 = False
        if kind == "tool":
            s2, s6, s3 = _classify_tool(part)
        seq.append((kind, s2, s6, s3, float(ts or 0), mid))

    last_index_by_msg: dict[str, int] = {}
    for idx, (_k, _a, _b, _c, _ts, mid) in enumerate(seq):
        if mid is not None:
            last_index_by_msg[mid] = idx
    s5 = [False] * len(seq)
    for mid in aborts:
        idx = last_index_by_msg.get(mid)
        if idx is not None:
            s5[idx] = True
    out = []
    for idx, (kind, s2, s6, s3, ts, mid) in enumerate(seq):
        out.append((kind, s2, s6, s3, s5[idx], ts, mid))
    return out


def _prefix(arr: list[int]) -> list[int]:
    pre = [0] * (len(arr) + 1)
    for i, v in enumerate(arr):
        pre[i + 1] = pre[i] + v
    return pre


def build_tiered_dataset(
    db: str | sqlite3.Connection,
    *,
    min_steps: int = 1,
    limit_sessions: int | None = None,
    horizon_steps: int | None = None,
) -> tuple[list[dict], dict]:
    """Build per-step samples with tier labels + event-frequency meta.

    Every sample carries ``y_union`` / ``y_tier1`` / ``y_tier2`` and the
    per-signal breakouts ``y_s2`` / ``y_s6`` / ``y_s3`` / ``y_s5`` for the chosen
    window.  ``meta`` holds event-level counts and per-session Tier-1 crash
    step-orders (for the W55 loss metric).
    """

    own = isinstance(db, str)
    conn = sqlite3.connect(db) if own else db
    conn.row_factory = sqlite3.Row
    try:
        aborts = _load_abort_messages(conn)
        samples: list[dict] = []
        crashes: dict[str, list[int]] = {}
        event_counts = {
            "S1_rollback": "side-source-only (module14 journal; not step-alignable)",
            "S2_exit_nonzero": 0,
            "S3_tool_error": 0,
            "S5_abort_aligned": 0,
            "S6_public_deny": 0,
            "sessions_with_s2": set(),
            "sessions_with_s6": set(),
            "sessions_with_s3": set(),
            "sessions_with_s5": set(),
            "sessions_with_tier1": set(),
            "sessions_with_tier2": set(),
        }
        n_sessions = 0
        for sid, rows in iter_session_parts(conn):
            n_sessions += 1
            if limit_sessions is not None and n_sessions > limit_sessions:
                break
            sess_samples, sess_crashes, sess_events = _build_session(
                sid, rows, aborts, min_steps, horizon_steps
            )
            samples.extend(sess_samples)
            if sess_crashes:
                crashes[sid] = sess_crashes
            for k, v in sess_events.items():
                if k.startswith("sessions_with_"):
                    event_counts[k] |= v
                else:
                    event_counts[k] += v
        # freeze session sets to counts
        for k in list(event_counts):
            if k.startswith("sessions_with_"):
                event_counts[k] = len(event_counts[k])
        return samples, {"event_counts": event_counts, "crashes": crashes}
    finally:
        if own:
            conn.close()


def _load_abort_messages(conn: sqlite3.Connection) -> set[str]:
    aborts: set[str] = set()
    for row in conn.execute("SELECT id, data FROM message"):
        data = _parse_json(row[1])
        err = data.get("error")
        if isinstance(err, dict) and err.get("name") in ABORT_ERROR_NAMES:
            aborts.add(row[0])
    return aborts


def _build_session(
    sid: str,
    rows: list[tuple],
    aborts: set[str],
    min_steps: int,
    horizon_steps: int | None,
) -> tuple[list[dict], list[int], dict]:
    seq = _iter_part_signals(rows, aborts)
    n = len(seq)

    s2 = [1 if seq[i][1] else 0 for i in range(n)]
    s6 = [1 if seq[i][2] else 0 for i in range(n)]
    s3 = [1 if seq[i][3] else 0 for i in range(n)]
    s5 = [1 if seq[i][4] else 0 for i in range(n)]
    tier1 = [1 if (s2[i] or s6[i]) else 0 for i in range(n)]
    tier2 = [1 if (s3[i] or s5[i]) else 0 for i in range(n)]
    union = [1 if (tier1[i] or tier2[i]) else 0 for i in range(n)]

    pre = {name: _prefix(arr) for name, arr in
           (("union", union), ("tier1", tier1), ("tier2", tier2),
            ("s2", s2), ("s6", s6), ("s3", s3), ("s5", s5))}

    step_indices = [i for i in range(n) if seq[i][0] == "step-start"]
    events = {
        "S2_exit_nonzero": sum(s2),
        "S6_public_deny": sum(s6),
        "S3_tool_error": sum(s3),
        "S5_abort_aligned": sum(s5),
        "sessions_with_s2": {sid} if any(s2) else set(),
        "sessions_with_s6": {sid} if any(s6) else set(),
        "sessions_with_s3": {sid} if any(s3) else set(),
        "sessions_with_s5": {sid} if any(s5) else set(),
        "sessions_with_tier1": {sid} if any(tier1) else set(),
        "sessions_with_tier2": {sid} if any(tier2) else set(),
    }
    if len(step_indices) < min_steps:
        return [], [], events

    if horizon_steps is not None and int(horizon_steps) < 1:
        raise ValueError("horizon_steps must be >= 1 when set")
    k_type = K_TYPE if horizon_steps is None else "W_win_boundedH%d" % int(horizon_steps)

    def _count(pre_key: str, step_i: int, cutoff: int) -> int:
        if cutoff <= step_i:
            return 0
        p = pre[pre_key]
        return p[cutoff + 1] - p[step_i + 1]

    # Tier-1 crash step-orders: the in-progress step (last step-start <= signal
    # part index) at which a Tier-1 signal fires.
    crashes: list[int] = []
    for i in range(n):
        if tier1[i]:
            pos = bisect.bisect_right(step_indices, i) - 1
            if pos >= 0:
                crashes.append(pos)

    acc = FeatureAccumulator()
    out: list[dict] = []
    step_counter = 0
    part_cursor = 0
    for k, step_i in enumerate(step_indices):
        if horizon_steps is None:
            cutoff = n - 1
        else:
            ahead = k + int(horizon_steps)
            cutoff = step_indices[ahead] if ahead < len(step_indices) else n - 1
        while part_cursor < step_i:
            kind, _a, _b, _c, _d, ts, _m = seq[part_cursor]
            tool_name = None
            failed = False
            if kind == "tool":
                # match dataset.py failure notion: status error OR exit != 0
                failed = bool(seq[part_cursor][3]) or bool(seq[part_cursor][1])
                tool_name = _tool_name_of(rows[part_cursor])
            acc.observe_part(kind, tool_name=tool_name, failed=failed, ts=ts)
            part_cursor += 1
        feats = acc.features(now_ts=seq[step_i][5])
        out.append(
            {
                "session_id": sid,
                "step": step_counter,
                "part_index": step_i,
                "ts": seq[step_i][5],
                "features": feats,
                "y_union": 1 if _count("union", step_i, cutoff) > 0 else 0,
                "y_tier1": 1 if _count("tier1", step_i, cutoff) > 0 else 0,
                "y_tier2": 1 if _count("tier2", step_i, cutoff) > 0 else 0,
                "y_s2": 1 if _count("s2", step_i, cutoff) > 0 else 0,
                "y_s6": 1 if _count("s6", step_i, cutoff) > 0 else 0,
                "y_s3": 1 if _count("s3", step_i, cutoff) > 0 else 0,
                "y_s5": 1 if _count("s5", step_i, cutoff) > 0 else 0,
                "K_type": k_type,
                "window_steps": horizon_steps,
            }
        )
        step_counter += 1
    return out, crashes, events


def _tool_name_of(row: tuple) -> str | None:
    return _parse_json(row[3]).get("tool")


__all__ = ["build_tiered_dataset"]
