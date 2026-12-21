# -*- coding: utf-8 -*-
"""Signal-layer **v2** observable features for ``F1(q)`` (W74).

What changed vs v1 (W72-B pruning verdict)
------------------------------------------
* **Keep** the loss-precursor (Tier-1) signals: ``S2`` (validation / command
  failure — a completed tool part with ``metadata.exit != 0``) and ``S6`` (a
  non-Geass touch of ``public/`` denied by the governance rule).  ``S1``
  (rollback) stays a side source and is not step-alignable here.
* **Drop** ``S3`` (ordinary tool error — anti-precursor, AUC .4625 / lift 0.60×),
  ``S4`` (retry storm — redundant with S3, r=0.928) and ``S5`` (user interrupt —
  a terminal marker, not a precursor).  The v2 feature extractor **never** derives
  anything from S3/S4/S5; feeding such a key raises
  :class:`S3FeatureForbiddenError` (the "RED = uses an S3 feature" guard).
* **Add** two mechanically-assertable precursor signals as *predictors*:
    - ``dur_anom``   — tool duration ``> per-tool p95`` **and** ``>= 1000 ms``.
    - ``deny_retry`` — a tool retried with the *same name* right after an ``S6``
                       ``public/`` deny.

Representation: the kept + new events drive a **Hawkes intensity** (see
:mod:`cui.f1.hawkes`); the per-step feature dict exposes ``hawkes_lambda`` plus the
past-only kept-failure / retry-window statistics that feed the calibration bucket.

Label target (separate, in the dataset builder): the loss-precursor arrival
``S2 ∪ S6`` in a **bounded ``H=3`` step window** (W72-B recommended bounded
strength window instead of the position-driven ``W_win`` accumulation).

Claim ceiling ``model-conditional``.  Past-only; no value quantity; leakage guard
reused from :mod:`cui.f1.features`.
"""

from __future__ import annotations

import math
from typing import Any, Mapping

from .features import assert_no_leakage
from .hawkes import HawkesIntensity, squash_lambda

VERSION = "f1-features-v2/1.0.0"

#: past-only feature keys produced by :class:`FeatureAccumulatorV2`.
F1_V2_FEATURE_KEYS = frozenset(
    {
        "hist_len",             # int   >= 0 : prior part count (progress proxy)
        "n_prior_tool",         # int   >= 0 : prior tool calls seen
        "kept_fail_rate",       # float [0,1]: past S2∪S6 failure rate over tools
        "kept_trailing_run",    # int   >= 0 : consecutive trailing S2∪S6 failures
        "deny_retry_recent",    # int   >= 0 : deny_retry in the last `recent_window` tools
        "dur_anom_recent",      # int   >= 0 : dur_anom in the last `recent_window` tools
        "hawkes_lambda",        # float >= 0 : recursive Hawkes intensity over v2 events
    }
)


class S3FeatureForbiddenError(AssertionError):
    """A v2 feature payload carried an S3/S4/S5-derived key (forbidden anti-precursor).

    Subclasses ``AssertionError`` so the red-first guard is a ``pytest.raises`` on
    an assertion, mirroring the leakage guard style.
    """


#: normalised key tokens that mark an S3/S4/S5-derived (anti-precursor) feature.
_FORBIDDEN_V2_TOKENS = (
    "s3",             # S3 tool-error derived
    "s4",             # S4 retry-storm derived
    "s5",             # S5 user-interrupt derived
    "refail",         # S3 same-tool re-fail proxy
    "retry_storm",    # S4 alias
    "tool_error",     # S3 alias
    "hist_fail_rate",  # v1 S2∪S3 contaminated failure rate
    "trailing_fail_run",  # v1 S2∪S3 contaminated trailing run
)


def _normalize_key(key: Any) -> str:
    return str(key).strip().lower().replace("-", "_")


def assert_no_s3_features(features: Mapping[str, Any]) -> None:
    """Raise if a v2 feature payload uses an S3/S4/S5-derived key; then leak-check.

    This is the **must-raise** red-first guard: the v2 signal layer forbids the
    anti-precursor signals, so any attempt to feed them is rejected rather than
    silently improving a score in the wrong direction.
    """

    if not isinstance(features, Mapping):
        raise S3FeatureForbiddenError("v2 features must be a mapping")
    for key in features:
        norm = _normalize_key(key)
        for token in _FORBIDDEN_V2_TOKENS:
            if token in norm:
                raise S3FeatureForbiddenError(
                    "v2 forbids S3/S4/S5-derived feature key: %r (matched %r)" % (key, token)
                )
    assert_no_leakage(features)


# ---------------------------------------------------------------------------
# Discretisation (frozen bin edges).  The v2 bucket embeds the Hawkes intensity.
# ---------------------------------------------------------------------------
BUCKET_FEATURES_V2 = ("kept_fail_rate", "dur_anom_recent", "hawkes_lambda")

#: kept_fail_rate: 4 bins -> 0.10 / 0.30 / 0.55
KEPT_FAIL_RATE_EDGES = (0.10, 0.30, 0.55)
#: dur_anom_recent: 3 bins -> 0 / 1 / >=2  (dur_anom is the densest new signal)
DUR_ANOM_EDGES = (1, 2)
#: deny_retry: kept as a Hawkes-driving signal (tiny support per W72-B "confirmator"),
#: not a bucket dimension.
#: hawkes intensity, discretised on squash(lambda) in [0,1): 5 bins.
HAWKES_SQUASH_EDGES = (0.02, 0.06, 0.15, 0.35)

BUCKET_SPACE_V2 = (
    (len(KEPT_FAIL_RATE_EDGES) + 1)
    * (len(DUR_ANOM_EDGES) + 1)
    * (len(HAWKES_SQUASH_EDGES) + 1)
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


def bucket_key_v2(features: Mapping[str, Any]) -> tuple[int, int, int]:
    """Map the three v2 bucketable features to integer bucket indices (pure, O(1))."""

    rate = min(max(_as_float(features.get("kept_fail_rate"), 0.0), 0.0), 1.0)
    dur = _as_float(features.get("dur_anom_recent"), 0.0)
    lam = _as_float(features.get("hawkes_lambda"), 0.0)
    return (
        _bin_index(rate, KEPT_FAIL_RATE_EDGES),
        _bin_index(dur, DUR_ANOM_EDGES),
        _bin_index(squash_lambda(lam), HAWKES_SQUASH_EDGES),
    )


def bucket_key_str_v2(features: Mapping[str, Any]) -> str:
    return "|".join(str(i) for i in bucket_key_v2(features))


class FeatureAccumulatorV2:
    """Incremental past-only v2 feature state for one session.

    Feed every part of the session in chronological order with
    :meth:`observe_part`; call :meth:`features` **exactly once per kernel
    ``step-start`` part, in order** (it advances the Hawkes intensity one step
    using the v2 events accumulated since the previous call — the causal
    ``n_t`` of the previous inter-step interval).  Returned features never include
    the current or any future step.

    ``observe_part`` signals
    ------------------------
    ``kept_fail``  : part is a Tier-1 kept failure (S2 or S6).
    ``dur_anom``   : part is a tool-duration anomaly (per-tool p95 & >= 1 s).
    ``deny_retry`` : part is a same-tool retry immediately after an S6 deny.
    """

    __slots__ = (
        "_hist_len",
        "_n_tool",
        "_n_kept_fail",
        "_kept_trailing_run",
        "_recent_window",
        "_deny_flags",     # list[int] 0/1 per tool part (deny_retry)
        "_dur_flags",      # list[int] 0/1 per tool part (dur_anom)
        "_pending_events", # v2 events since last features() (drives Hawkes)
        "_hawkes",
    )

    def __init__(self, recent_window: int = 3, hawkes: HawkesIntensity | None = None) -> None:
        self._hist_len = 0
        self._n_tool = 0
        self._n_kept_fail = 0
        self._kept_trailing_run = 0
        self._recent_window = max(2, int(recent_window))
        self._deny_flags: list[int] = []
        self._dur_flags: list[int] = []
        self._pending_events = 0
        self._hawkes = hawkes if hawkes is not None else HawkesIntensity()

    def observe_part(
        self,
        part_kind: str,
        tool_name: str | None = None,
        *,
        kept_fail: bool = False,
        dur_anom: bool = False,
        deny_retry: bool = False,
        ts: float = 0.0,
    ) -> None:
        """Advance the state by one part (all part kinds count toward ``hist_len``)."""

        self._hist_len += 1
        if part_kind != "tool":
            return
        self._n_tool += 1
        if kept_fail:
            self._n_kept_fail += 1
            self._kept_trailing_run += 1
            self._pending_events += 1
        else:
            self._kept_trailing_run = 0
        self._deny_flags.append(1 if deny_retry else 0)
        self._dur_flags.append(1 if dur_anom else 0)
        if deny_retry:
            self._pending_events += 1
        if dur_anom:
            self._pending_events += 1

    def _recent_sum(self, flags: list[int]) -> int:
        if not flags:
            return 0
        return int(sum(flags[-self._recent_window:]))

    def features(self, *, now_ts: float = 0.0) -> dict[str, float]:
        """Advance the Hawkes one step and return the current v2 feature dict."""

        lam = self._hawkes.step(self._pending_events)
        self._pending_events = 0
        rate = (self._n_kept_fail / self._n_tool) if self._n_tool else 0.0
        return {
            "hist_len": int(self._hist_len),
            "n_prior_tool": int(self._n_tool),
            "kept_fail_rate": float(rate),
            "kept_trailing_run": int(self._kept_trailing_run),
            "deny_retry_recent": int(self._recent_sum(self._deny_flags)),
            "dur_anom_recent": int(self._recent_sum(self._dur_flags)),
            "hawkes_lambda": float(lam),
        }

    def hawkes_snapshot(self) -> dict:
        return self._hawkes.snapshot()


def selftest() -> list[dict]:
    """Red-first self-checks for the v2 feature layer (pure, no DB)."""

    checks: list[dict] = []

    def add(name, red_ok, green_ok, detail):
        checks.append(
            {
                "name": name,
                "red_ok": bool(red_ok),
                "green_ok": bool(green_ok),
                "passed": bool(red_ok and green_ok),
                "detail": detail,
            }
        )

    # 1) S3 feature must raise (RED) / clean v2 features pass (GREEN).
    clean = {
        "hist_len": 3, "n_prior_tool": 2, "kept_fail_rate": 0.5,
        "kept_trailing_run": 1, "deny_retry_recent": 0, "dur_anom_recent": 0,
        "hawkes_lambda": 0.2,
    }
    red_raised = False
    try:
        assert_no_s3_features({"s3_fail_rate": 0.2, "hawkes_lambda": 0.1})
    except S3FeatureForbiddenError:
        red_raised = True
    green_ok = True
    try:
        assert_no_s3_features(clean)
    except AssertionError:
        green_ok = False
    add("s3_feature_forbidden",
        red_ok=red_raised, green_ok=green_ok,
        detail="s3 key raised=%s; clean passed=%s" % (red_raised, green_ok))

    # 2) Hawkes recursion self-excites after an event then decays (no event).
    acc = FeatureAccumulatorV2(hawkes=HawkesIntensity(mu=0.01, alpha=1.0, beta=0.5))
    acc.observe_part("tool", "bash", kept_fail=False)  # step 0 (no prior event)
    l0 = acc.features()["hawkes_lambda"]
    acc.observe_part("tool", "bash", kept_fail=True)   # an event during step 0
    l1 = acc.features()["hawkes_lambda"]               # intensity at step 1 rises
    acc.features()                                     # no event -> decay
    l2 = acc.features()["hawkes_lambda"]
    add("hawkes_self_excites_then_decays",
        red_ok=(l1 > l0), green_ok=(l2 < l1),
        detail="l0=%.4f l1=%.4f l2=%.4f" % (l0, l1, l2))

    # 3) kept_fail_rate ignores S3: a plain (non-kept) tool error does not raise it.
    acc2 = FeatureAccumulatorV2()
    for _ in range(3):
        acc2.observe_part("tool", "bash", kept_fail=False)
    acc2.observe_part("tool", "bash", kept_fail=True)
    f = acc2.features()
    add("kept_rate_counts_only_kept",
        red_ok=(f["kept_fail_rate"] < 1.0),     # not everything counted as fail
        green_ok=(f["kept_fail_rate"] > 0.0),   # the one kept fail is counted
        detail="kept_fail_rate=%.4f" % f["kept_fail_rate"])

    # 4) deny_retry / dur_anom counted only inside the recent window.
    acc3 = FeatureAccumulatorV2(recent_window=2)
    acc3.observe_part("tool", "a", deny_retry=True)
    acc3.observe_part("tool", "b")
    acc3.observe_part("tool", "c")
    acc3.observe_part("tool", "d")
    f3 = acc3.features()
    add("recent_window_bounded",
        red_ok=(f3["deny_retry_recent"] == 0),  # old event pushed out of window
        green_ok=(f3["dur_anom_recent"] == 0),
        detail="deny_recent=%d dur_recent=%d" % (f3["deny_retry_recent"], f3["dur_anom_recent"]))

    return checks


__all__ = [
    "VERSION",
    "F1_V2_FEATURE_KEYS",
    "BUCKET_FEATURES_V2",
    "BUCKET_SPACE_V2",
    "KEPT_FAIL_RATE_EDGES",
    "DUR_ANOM_EDGES",
    "HAWKES_SQUASH_EDGES",
    "S3FeatureForbiddenError",
    "assert_no_s3_features",
    "bucket_key_v2",
    "bucket_key_str_v2",
    "FeatureAccumulatorV2",
    "selftest",
]
