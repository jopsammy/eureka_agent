# -*- coding: utf-8 -*-
"""Offline dataset construction for ``F1(q)`` (W63).

Label / window contract (F1_SPEC §3)
------------------------------------
* **Unit** — one kernel loop step = one ``step-start`` part of a session.  The
  feature state at a step uses only the parts *strictly before* it (past only).
* **Window** — ``W_win``: from the step to its window close.  The kernel DB used
  here exposes no intermediate ``session.idle`` frame per session, so the only
  observable close is the session terminal; we therefore take ``W_win`` = the
  **rest of the same session** (a valid, coarser ``session.terminal`` close per
  F1_SPEC §3.3).  ``K_type = "W_win"`` is recorded on every sample.  This choice
  makes ``y_t`` monotone non-increasing within a session — disclosed honestly in
  the report (part of the AUC is position-driven; a position-only ablation is
  reported).
* **Signal** — ``y_t = 1`` iff a proxy signal falls in ``(t, session-end]``.  The
  step-alignable, replayable signals (W62B §3) used here are:
    - ``tool_fail``  : S2 (bash exit != 0) union S3 (tool ``state.status == error``)
    - ``abort``      : S5 (``MessageAbortedError`` message), marked at the last
                       part of that message.
  S1 (rollback journal) and S6 (public-deny) are replayable but **not
  step-alignable** to the kernel session timeline, so they are excluded from the
  per-step dataset (honest boundary, not a silent drop).

Data source (read only): ``~/.local/share/opencode/opencode-dev.db``
(``session`` / ``message`` / ``part`` tables).  No writes, no network.
"""

from __future__ import annotations

import bisect
import json
import os
import sqlite3
from typing import Any

from .features import FeatureAccumulator

DEFAULT_DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
ABORT_ERROR_NAMES = frozenset({"MessageAbortedError"})
K_TYPE = "W_win"


def _parse_json(text: Any) -> dict:
    try:
        value = json.loads(text)
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _part_signal(part: dict) -> tuple[str | None, bool]:
    """Return ``(kind, is_tool_fail)`` for one parsed part."""

    kind = part.get("type")
    if kind != "tool":
        return kind, False
    state = part.get("state") or {}
    status = state.get("status")
    meta = state.get("metadata") or {}
    exit_code = meta.get("exit")
    failed = status == "error" or (exit_code is not None and exit_code != 0)
    return kind, bool(failed)


def _load_abort_messages(conn: sqlite3.Connection) -> set[str]:
    aborts: set[str] = set()
    for row in conn.execute("SELECT id, data FROM message"):
        data = _parse_json(row[1])
        err = data.get("error")
        if isinstance(err, dict) and err.get("name") in ABORT_ERROR_NAMES:
            aborts.add(row[0])
    return aborts


def iter_session_parts(conn: sqlite3.Connection):
    """Yield ``(session_id, [part_rows...])`` in chronological order per session."""

    cur = conn.execute(
        "SELECT session_id, id, message_id, time_created, data "
        "FROM part ORDER BY session_id, time_created, rowid"
    )
    current_sid = None
    bucket: list[tuple] = []
    for sid, pid, mid, ts, data in cur:
        if sid != current_sid:
            if current_sid is not None:
                yield current_sid, bucket
            current_sid = sid
            bucket = []
        bucket.append((pid, mid, ts, data))
    if current_sid is not None:
        yield current_sid, bucket


def build_dataset(
    db: str | sqlite3.Connection = DEFAULT_DB,
    *,
    include_abort: bool = True,
    min_steps: int = 1,
    limit_sessions: int | None = None,
    horizon_steps: int | None = None,
) -> list[dict]:
    """Build the ``(features_t, y_t)`` sample list from the kernel DB.

    Parameters
    ----------
    db:
        SQLite path or an open connection (the latter is used by the in-memory
        unit tests).
    include_abort:
        Include ``MessageAbortedError`` (S5) as a future signal (default).  When
        ``False`` only tool-failure (S2/S3) is used — reported as a variant.
    min_steps:
        Skip sessions with fewer than this many ``step-start`` steps.
    limit_sessions:
        Optional cap (dev/debug only).
    horizon_steps:
        ``None`` (default, spec) = ``W_win`` rest-of-session (session.terminal
        close).  An integer ``H`` = an **offline-evaluation-only** bounded window
        of the next ``H`` step boundaries (F1_SPEC §3.2 allows a numeric horizon
        for offline evaluation only; it is NOT the product ``K``).  Non-degenerate
        and sparser than rest-of-session; labelled ``K_type=W_win_boundedH{H}``.
    """

    own = isinstance(db, str)
    conn = sqlite3.connect(db) if own else db
    conn.row_factory = sqlite3.Row
    try:
        aborts = _load_abort_messages(conn)
        samples: list[dict] = []
        n_sessions = 0
        for sid, rows in iter_session_parts(conn):
            n_sessions += 1
            if limit_sessions is not None and n_sessions > limit_sessions:
                break
            samples.extend(
                _build_session_samples(
                    sid, rows, aborts, include_abort, min_steps, horizon_steps
                )
            )
        return samples
    finally:
        if own:
            conn.close()


def _build_session_samples(
    sid: str,
    rows: list[tuple],
    aborts: set[str],
    include_abort: bool,
    min_steps: int,
    horizon_steps: int | None = None,
) -> list[dict]:
    seq: list[tuple[str, bool, float, str]] = []  # (kind, is_tool_fail, ts, mid)
    for _pid, mid, ts, data in rows:
        part = _parse_json(data)
        kind, failed = _part_signal(part)
        seq.append((kind or "?", failed, float(ts or 0), mid))
    n = len(seq)

    # abort indices = last part index of each aborted message
    last_index_by_msg: dict[str, int] = {}
    for idx, (_kind, _fail, _ts, mid) in enumerate(seq):
        if mid is not None:
            last_index_by_msg[mid] = idx

    sig_tool = [1 if seq[i][1] else 0 for i in range(n)]
    sig_abort = [0] * n
    if include_abort:
        for mid in aborts:
            idx = last_index_by_msg.get(mid)
            if idx is not None:
                sig_abort[idx] = 1
    sig_any = [1 if (sig_tool[i] or sig_abort[i]) else 0 for i in range(n)]

    # prefix sums (prefix[j] = number of signals among indices [0, j-1])
    pre_any = [0] * (n + 1)
    pre_tool = [0] * (n + 1)
    pre_abort = [0] * (n + 1)
    for i in range(n):
        pre_any[i + 1] = pre_any[i] + sig_any[i]
        pre_tool[i + 1] = pre_tool[i] + sig_tool[i]
        pre_abort[i + 1] = pre_abort[i] + sig_abort[i]

    step_indices = [i for i in range(n) if seq[i][0] == "step-start"]
    if len(step_indices) < min_steps:
        return []
    if horizon_steps is not None and int(horizon_steps) < 1:
        raise ValueError("horizon_steps must be >= 1 when set")

    k_type = K_TYPE if horizon_steps is None else "W_win_boundedH%d" % int(horizon_steps)

    # nearest future signal type lookup (for stats)
    sig_positions = [i for i in range(n) if sig_any[i]]
    sig_types = ["abort" if (sig_abort[i] and not sig_tool[i]) else "tool_fail" for i in sig_positions]

    def _nearest_type(after_idx: int) -> str | None:
        pos = bisect.bisect_right(sig_positions, after_idx)
        if pos >= len(sig_positions):
            return None
        return sig_types[pos]

    def _window_count(pre: list[int], step_i: int, cutoff: int) -> int:
        # number of signals in the inclusive range (step_i, cutoff]
        if cutoff <= step_i:
            return 0
        return pre[cutoff + 1] - pre[step_i + 1]

    acc = FeatureAccumulator()
    out: list[dict] = []
    step_counter = 0
    part_cursor = 0
    for k, step_i in enumerate(step_indices):
        # window cutoff: rest-of-session (None) or the H-th following step boundary
        if horizon_steps is None:
            cutoff = n - 1
        else:
            ahead = k + int(horizon_steps)
            cutoff = step_indices[ahead] if ahead < len(step_indices) else n - 1
        # advance accumulator up to (but not including) the current step-start
        while part_cursor < step_i:
            kind, _fail, ts, _mid = seq[part_cursor]
            tool_name = None
            failed = False
            if kind == "tool":
                failed = bool(seq[part_cursor][1])
                tool_name = _tool_name_of(rows[part_cursor])
            acc.observe_part(kind, tool_name=tool_name, failed=failed, ts=ts)
            part_cursor += 1
        feats = acc.features(now_ts=seq[step_i][2])
        y_any = 1 if _window_count(pre_any, step_i, cutoff) > 0 else 0
        y_tool = 1 if _window_count(pre_tool, step_i, cutoff) > 0 else 0
        y_abort = 1 if _window_count(pre_abort, step_i, cutoff) > 0 else 0
        out.append(
            {
                "session_id": sid,
                "step": step_counter,
                "part_index": step_i,
                "ts": seq[step_i][2],
                "features": feats,
                "y": int(y_any),
                "y_tool": int(y_tool),
                "y_abort": int(y_abort),
                "earliest_future_type": _nearest_type(step_i),
                "K_type": k_type,
                "window_steps": horizon_steps,
            }
        )
        step_counter += 1
    return out


def _tool_name_of(row: tuple) -> str | None:
    data = _parse_json(row[3])
    return data.get("tool")


def dataset_stats(samples: list[dict]) -> dict:
    """Compute the required dataset statistics (positive rate, per-type, per-session)."""

    n = len(samples)
    if n == 0:
        return {"n_samples": 0, "n_sessions": 0}

    sessions: dict[str, list[dict]] = {}
    for s in samples:
        sessions.setdefault(s["session_id"], []).append(s)

    pos_union = sum(s["y"] for s in samples)
    pos_tool = sum(s["y_tool"] for s in samples)
    pos_abort = sum(s["y_abort"] for s in samples)

    by_type: dict[str, int] = {"tool_fail": 0, "abort": 0, "none": 0}
    for s in samples:
        if s["y"] == 1:
            t = s.get("earliest_future_type") or "tool_fail"
            by_type[t] = by_type.get(t, 0) + 1

    per_session_counts = sorted(len(v) for v in sessions.values())
    per_session_pos = sorted(sum(x["y"] for x in v) for v in sessions.values())
    sessions_with_signal = sum(1 for v in sessions.values() if any(x["y"] for x in v))

    def _pct(values: list[int], q: float) -> int:
        if not values:
            return 0
        return values[min(len(values) - 1, int(q * len(values)))]

    feats = [s["features"] for s in samples]
    mean = lambda key: sum(f[key] for f in feats) / n  # noqa: E731
    return {
        "n_samples": n,
        "n_sessions": len(sessions),
        "K_type": K_TYPE,
        "pos_rate_union": pos_union / n,
        "pos_rate_tool_only": pos_tool / n,
        "pos_rate_abort": pos_abort / n,
        "positive_by_earliest_type": by_type,
        "sessions_with_signal": sessions_with_signal,
        "sessions_without_signal": len(sessions) - sessions_with_signal,
        "samples_per_session": {
            "min": per_session_counts[0],
            "p50": _pct(per_session_counts, 0.50),
            "p90": _pct(per_session_counts, 0.90),
            "max": per_session_counts[-1],
        },
        "positives_per_session": {
            "min": per_session_pos[0],
            "p50": _pct(per_session_pos, 0.50),
            "max": per_session_pos[-1],
        },
        "feature_means": {
            "hist_fail_rate": mean("hist_fail_rate"),
            "trailing_fail_run": mean("trailing_fail_run"),
            "recent_retry_count": mean("recent_retry_count"),
            "prior_step_failed": mean("prior_step_failed"),
            "hist_len": mean("hist_len"),
        },
    }


__all__ = [
    "DEFAULT_DB",
    "K_TYPE",
    "build_dataset",
    "dataset_stats",
    "iter_session_parts",
]
