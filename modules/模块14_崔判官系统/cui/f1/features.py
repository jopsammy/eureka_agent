# -*- coding: utf-8 -*-
"""Observable feature extraction for ``F1(q)`` (W63).

Design constraints (F1_SPEC §4 / §11, W62B §3)
----------------------------------------------
* **Past only** — every feature is computed from the session's history strictly
  before the current kernel step. No future signal / truth field may enter.
* **Signal-derived only** — features are derived from the proxy signals that
  W62B §3 marks "replayable now" and that are *step-alignable* in the kernel DB:
  tool failure (S2 validation-fail / S3 tool-error) and retry (S4). S1 (rollback
  journal) and S6 (public-deny) are replayable but are NOT step-alignable to the
  kernel session timeline, so they are out of scope for the per-step dataset
  (recorded as an honest boundary in the report).
* **No value quantity** — bytes / edit size / cost are forbidden features
  (task hard constraint; value does not enter the target, F1_SPEC §10.1).
* **Leakage guard** — feeding a truth/value/future key raises ``LeakageError``
  (an ``AssertionError``), reusing ``cui_validation``'s forbidden-key set.

The four *raw* features below feed the logistic / ablation contrasts; the three
dimensions in :data:`BUCKET_FEATURES` are the discrete inputs of the layered
Beta-Bernoulli posterior (spec §5 candidate A: "2-3 discrete features").  The
bin edges are frozen constants so a snapshot stays reproducible.
"""

from __future__ import annotations

import math
from typing import Any, Mapping

from cui_validation import FORBIDDEN_POLICY_KEYS, LeakageError

#: Raw observable feature keys produced by :class:`FeatureAccumulator`.
F1_FEATURE_KEYS = frozenset(
    {
        "hist_fail_rate",          # float in [0, 1]  : past tool-failure rate (S2/S3)
        "trailing_fail_run",       # int   >= 0      : consecutive trailing failures (S4)
        "recent_retry_count",      # int   >= 0      : repeats of the last tool in the last 3 (S4)
        "prior_step_failed",       # 0/1             : immediately preceding tool failed (S3)
        "hist_len",                # int   >= 0      : prior part count (progress proxy)
        "n_prior_tool",            # int   >= 0      : prior tool calls seen
        "time_since_last_fail_s",  # float >= 0 or -1: seconds since last failure (-1 = none)
    }
)

#: Extra keys forbidden on top of ``cui_validation.FORBIDDEN_POLICY_KEYS``:
#: value-quantity keys (task: 禁止价值量当特征) and future/leak-shaped keys.
_EXTRA_FORBIDDEN_KEYS = frozenset(
    {
        # value quantities (never features)
        "value",
        "value_weight",
        "bytes",
        "bytes_delta",
        "n_bytes",
        "edit_size",
        "size",
        "loss_value",
        "cost_value",
        # future / leak-shaped keys
        "future",
        "future_signal",
        "future_signal_type",
        "next_signal",
        "signal_ahead",
        "y",
        "outcome",
    }
)


def _normalize_key(key: Any) -> str:
    return str(key).strip().lower().replace("-", "_")


_FORBIDDEN_NORMALIZED = frozenset(
    _normalize_key(k) for k in (set(FORBIDDEN_POLICY_KEYS) | _EXTRA_FORBIDDEN_KEYS)
)


def assert_no_leakage(features: Mapping[str, Any]) -> None:
    """Raise :class:`LeakageError` if a truth / value / future key is present.

    ``LeakageError`` subclasses ``AssertionError`` so ``pytest.raises`` on the
    assertion is the red-first guard.  Nested mappings are scanned recursively.
    """

    if not isinstance(features, Mapping):
        raise LeakageError("features must be a mapping")

    def _walk(node: Any) -> None:
        if isinstance(node, Mapping):
            for key, value in node.items():
                if _normalize_key(key) in _FORBIDDEN_NORMALIZED:
                    raise LeakageError(
                        "feature path reads forbidden truth/value/future key: %r" % (key,)
                    )
                _walk(value)

    _walk(features)


def validate_features(features: Mapping[str, Any]) -> dict[str, Any]:
    """Leakage-check and return a shallow copy (unknown non-forbidden keys kept)."""

    assert_no_leakage(features)
    return {str(k): v for k, v in features.items()}


# ---------------------------------------------------------------------------
# Discretisation (frozen bin edges).  Only these three dimensions form the
# Beta-Bernoulli bucket key; they are all failure-history / retry signals.
# ---------------------------------------------------------------------------

#: Dimensions of the layered Beta-Bernoulli bucket (spec §5 candidate A).
BUCKET_FEATURES = ("hist_fail_rate", "trailing_fail_run", "recent_retry_count")

#: hist_fail_rate: 4 bins -> 0.15 / 0.35 / 0.60
HIST_FAIL_RATE_EDGES = (0.15, 0.35, 0.60)
#: trailing_fail_run: 4 bins -> 0 / 1 / 2 / >=3
TRAILING_FAIL_RUN_EDGES = (1, 2, 3)
#: recent_retry_count: 3 bins -> 0 / 1 / >=2
RECENT_RETRY_EDGES = (1, 2)

#: Number of buckets produced by the product of the three dimensions.
BUCKET_SPACE = (
    (len(HIST_FAIL_RATE_EDGES) + 1)
    * (len(TRAILING_FAIL_RUN_EDGES) + 1)
    * (len(RECENT_RETRY_EDGES) + 1)
)


def _bin_index(value: float, edges: tuple[float, ...]) -> int:
    idx = 0
    for edge in edges:
        if value < edge:
            break
        idx += 1
    return idx


def _as_float(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)) and math.isfinite(float(value)):
        return float(value)
    return default


def bucket_key(features: Mapping[str, Any]) -> tuple[int, int, int]:
    """Map the three bucketable features to integer bucket indices (pure, O(1))."""

    rate = _as_float(features.get("hist_fail_rate"), 0.0)
    rate = min(max(rate, 0.0), 1.0)
    run = _as_float(features.get("trailing_fail_run"), 0.0)
    retry = _as_float(features.get("recent_retry_count"), 0.0)
    return (
        _bin_index(rate, HIST_FAIL_RATE_EDGES),
        _bin_index(run, TRAILING_FAIL_RUN_EDGES),
        _bin_index(retry, RECENT_RETRY_EDGES),
    )


def bucket_key_str(features: Mapping[str, Any]) -> str:
    return "|".join(str(i) for i in bucket_key(features))


class FeatureAccumulator:
    """Incremental past-only feature state for one session.

    Feed every part of the session in chronological order.  ``features()`` is
    called *at* a kernel ``step-start`` part **before** observing that part, so
    the returned features never include the current (or any future) step.  A tool
    part updates the failure / retry statistics only on the step *after* it.
    """

    __slots__ = (
        "_hist_len",
        "_n_tool",
        "_n_fail",
        "_trailing_run",
        "_last_failed",
        "_tool_names",
        "_last_fail_ts",
        "_recent_window",
    )

    def __init__(self, recent_window: int = 3) -> None:
        self._hist_len = 0
        self._n_tool = 0
        self._n_fail = 0
        self._trailing_run = 0
        self._last_failed = 0
        self._tool_names: list[str] = []
        self._last_fail_ts: float | None = None
        self._recent_window = max(2, int(recent_window))

    def observe_part(
        self,
        part_kind: str,
        *,
        tool_name: str | None = None,
        failed: bool = False,
        ts: float = 0.0,
    ) -> None:
        """Advance the state by one part (all part kinds count toward hist_len)."""

        self._hist_len += 1
        if part_kind != "tool":
            return
        self._n_tool += 1
        name = tool_name or "?"
        self._tool_names.append(name)
        if failed:
            self._n_fail += 1
            self._trailing_run += 1
            self._last_failed = 1
            self._last_fail_ts = float(ts)
        else:
            self._trailing_run = 0
            self._last_failed = 0

    def _recent_retry_count(self) -> int:
        names = self._tool_names
        if len(names) < 2:
            return 0
        last = names[-1]
        window = names[-(self._recent_window + 1):-1]
        return sum(1 for n in window if n == last)

    def features(self, *, now_ts: float = 0.0) -> dict[str, float]:
        """Return the raw observable feature dict at the current position."""

        rate = (self._n_fail / self._n_tool) if self._n_tool else 0.0
        if self._last_fail_ts is None:
            since = -1.0
        else:
            since = max(0.0, (float(now_ts) - self._last_fail_ts) / 1000.0)
        return {
            "hist_fail_rate": rate,
            "trailing_fail_run": int(self._trailing_run),
            "recent_retry_count": int(self._recent_retry_count()),
            "prior_step_failed": int(self._last_failed),
            "hist_len": int(self._hist_len),
            "n_prior_tool": int(self._n_tool),
            "time_since_last_fail_s": float(since),
        }


__all__ = [
    "F1_FEATURE_KEYS",
    "BUCKET_FEATURES",
    "BUCKET_SPACE",
    "HIST_FAIL_RATE_EDGES",
    "TRAILING_FAIL_RUN_EDGES",
    "RECENT_RETRY_EDGES",
    "assert_no_leakage",
    "validate_features",
    "bucket_key",
    "bucket_key_str",
    "FeatureAccumulator",
]
