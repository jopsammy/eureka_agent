# -*- coding: utf-8 -*-
"""F1 arm adapter (f38-b W64 product wiring of the first-generation ``ℱ₁(q)``).

This module is **only** the thin product-side adapter between the frozen W63
``F1Policy`` interface and the checkpoint producer.  It does **not** implement
the learning policy itself.

Frozen policy interface (W63, consumed here verbatim)::

    class F1Policy:
        def p(self, features: dict) -> float
        def observe(self, features: dict, hit: bool) -> None
        def snapshot(self) -> dict
        def load(self, snap: dict) -> None
        VERSION: str

Per-kernel-step contract (see ``execution/E12/F1_SPEC.md`` §5/§10):

* ``F1Arm.p(features)`` is **O(1)** and performs **no IO** — it is a single
  policy query plus a clamp.  A thread-local IO tripwire turns any ``open()``
  inside ``p()`` into :class:`F1IOViolation` (red-first proven; see the W64
  test suite).  Learning happens in :meth:`observe` (a separate thread), never
  in ``p()``.
* ``features`` must be a dict of scalars only (:func:`assert_scalar_features`)
  so a single step can never degrade into traversing a collection.

Fail-closed: if the policy cannot be loaded the producer must fall back to
``S0`` (byte-for-byte idle baseline) with a recorded warning — this module
raises :class:`F1Unavailable` and lets the caller decide.
"""

from __future__ import annotations

import builtins
import contextlib
import importlib
import io
import json
import math
import os
import threading
from typing import Any, Callable, Mapping, Optional

_BUILTINS_OPEN = builtins.open
_IO_GUARD = threading.local()
_GUARD_LOCK = threading.Lock()
_GUARD_INSTALLED = False

#: features values allowed in a single per-step decision (scalars only → O(1)).
_SCALAR_TYPES = (bool, int, float, str, type(None))

#: modules probed for a v1 ``F1Policy`` implementation when none is injected.
_DEFAULT_POLICY_MODULES = ("cui.f1_policy", "cui.f1", "cui_calibration")

#: modules probed for the signal-layer-**v2** ``F1PolicyV2`` implementation.
_V2_POLICY_MODULES = ("cui.f1.policy_v2",)
#: attribute name carrying the v2 policy class inside those modules.
_V2_POLICY_ATTR = "F1PolicyV2"

#: environment switch for the v2 signal layer (default **off** = v1 ``F1Policy``).
V2_ENV = "EUREKA_F1_V2"

#: one-key kill switch (W76): truthy value forces the producer back to ``S0``
#: (idle baseline) regardless of the requested arm — never silent (a warning is
#: recorded as ``f1_disabled_by_env``).
F1_DISABLE_ENV = "EUREKA_F1_DISABLE"

#: committed cold-start v2 snapshot (so "F1-v2 default-on" can actually load).
DEFAULT_V2_SNAPSHOT_FILENAME = "cold_start_v2.json"

#: live-learner architecture selector (W81).  ``b4`` = independent learning
#: process (product default), ``b3`` = in-process SPSC ring + event thread (the
#: W75 hand-off), ``inline`` = apply observations synchronously on the decision
#: thread (no decoupling; rollback / low-risk path).
F1_ARCH_ENV = "EUREKA_F1_ARCH"
F1_ARCH_B4 = "b4"
F1_ARCH_B3 = "b3"
F1_ARCH_INLINE = "inline"
F1_ARCHES = (F1_ARCH_B4, F1_ARCH_B3, F1_ARCH_INLINE)
#: canonical **product** default architecture (``start_dev`` passes ``b4``).
#: ``CheckpointProducer`` keeps its own library default ``b3`` so that library /
#: regression callers never spawn a learner process unexpectedly; the product
#: entry point (``u0_cui_producer`` / ``start_dev``) opts into ``b4`` explicitly.
#: (Before W99 this comment wrongly said the product default was ``b3`` while
#: the constant was already ``b4`` — comment-only correction, no semantics change.)
DEFAULT_F1_ARCH = F1_ARCH_B4


def _truthy(value: Any) -> bool:
    return str(value).strip().lower() in ("1", "true", "yes", "on", "v2")


def f1_disabled(env: Optional[Mapping[str, Any]] = None) -> bool:
    """True when ``EUREKA_F1_DISABLE`` is truthy (one-key off → S0)."""

    source = os.environ if env is None else env
    return _truthy(source.get(F1_DISABLE_ENV, ""))


def default_v2_snapshot_path() -> str:
    """Absolute path of the committed cold-start v2 snapshot shipped with cui.f1."""

    here = os.path.dirname(os.path.abspath(__file__))  # .../cui
    return os.path.join(here, "f1", "snapshots", DEFAULT_V2_SNAPSHOT_FILENAME)


def normalize_f1_arch(arch: Any) -> Optional[str]:
    """Normalise a live-learner architecture selector (case-insensitive).

    Unknown values are returned as-is (trimmed/lower-cased) so the caller can warn;
    empty -> ``None``.
    """

    text = str(arch or "").strip().lower().replace("_", "-")
    if not text:
        return None
    if text in ("b4", "process", "proc", "b-4"):
        return F1_ARCH_B4
    if text in ("b3", "thread", "ring", "b-3"):
        return F1_ARCH_B3
    if text in ("inline", "sync", "none", "off", "b0"):
        return F1_ARCH_INLINE
    return text


def resolve_f1_arch(
    arch: Any = None,
    *,
    env: Optional[Mapping[str, Any]] = None,
    default: Optional[str] = None,
) -> Optional[str]:
    """Resolve the architecture: explicit arg > ``EUREKA_F1_ARCH`` > ``default``."""

    normalized = normalize_f1_arch(arch)
    if normalized:
        return normalized
    source = os.environ if env is None else env
    normalized = normalize_f1_arch(source.get(F1_ARCH_ENV))
    if normalized:
        return normalized
    return normalize_f1_arch(default) or default


class F1Error(RuntimeError):
    """Base class for F1 adapter failures."""


class F1Unavailable(F1Error):
    """The F1 policy could not be resolved/loaded (caller must fall back to S0)."""


class F1PolicyError(F1Error):
    """The F1 policy returned an invalid probability / is malformed."""


class F1InvariantError(F1Error):
    """An F1 structural invariant was violated (fixed points / scalar features)."""


class F1IOViolation(F1Error):
    """``F1Arm.p()`` attempted IO; the O(1)-no-IO contract is violated."""


def _guarded_open(file: Any, *args: Any, **kwargs: Any):  # noqa: ANN001
    if getattr(_IO_GUARD, "active", False):
        raise F1IOViolation(
            "F1Arm.p() must be pure O(1): file IO detected inside p()"
        )
    return _BUILTINS_OPEN(file, *args, **kwargs)


def _install_io_guard() -> None:
    """Install the thread-local ``open`` tripwire exactly once (lazy).

    The replacement is transparent for every thread that is not inside
    ``F1Arm.p()`` (the active flag is thread-local), so an independent learning
    thread doing real IO is unaffected.
    """

    global _GUARD_INSTALLED
    with _GUARD_LOCK:
        if _GUARD_INSTALLED:
            return
        builtins.open = _guarded_open  # type: ignore[assignment]
        io.open = _guarded_open  # type: ignore[assignment]
        _GUARD_INSTALLED = True


@contextlib.contextmanager
def _no_io():
    _install_io_guard()
    previous = getattr(_IO_GUARD, "active", False)
    _IO_GUARD.active = True
    try:
        yield
    finally:
        _IO_GUARD.active = previous


def assert_scalar_features(features: Mapping[str, Any]) -> None:
    """Reject non-scalar feature payloads so one step stays O(1)."""

    if not isinstance(features, Mapping):
        raise F1InvariantError("F1 features must be a mapping, got %r" % (type(features).__name__,))
    for key, value in features.items():
        if isinstance(value, _SCALAR_TYPES):
            continue
        raise F1InvariantError(
            "F1 feature %r must be scalar (O(1)); got %s"
            % (key, type(value).__name__)
        )


def assert_fixed_points_not_reduced(
    required: Any, candidate: Any
) -> None:
    """I-G7 guard: ``candidate`` must still contain every ``required`` fixed point.

    F1 is **additive** — probability points are appended on top of the three
    families' five timepoints + turn starts.  Any reduction raises.
    """

    missing = sorted(set(map(str, required)) - set(map(str, candidate)))
    if missing:
        raise F1InvariantError(
            "I-G7 violation: F1 arm reduced fixed points: missing %r" % (missing,)
        )


def _clamp_probability(value: Any) -> float:
    try:
        prob = float(value)
    except (TypeError, ValueError) as exc:
        raise F1PolicyError("F1 policy.p() must return a float, got %r" % (value,)) from exc
    if not math.isfinite(prob):
        raise F1PolicyError("F1 policy.p() returned a non-finite value %r" % (value,))
    if prob < 0.0:
        return 0.0
    if prob > 1.0:
        return 1.0
    return prob


class F1Arm:
    """Thin O(1)/no-IO adapter over a frozen-interface ``F1Policy``."""

    def __init__(self, policy: Any, *, enforce_no_io: bool = True) -> None:
        for attr in ("p", "observe", "snapshot", "load"):
            if not callable(getattr(policy, attr, None)):
                raise F1Unavailable(
                    "F1 policy is missing callable %r (frozen interface not satisfied)" % attr
                )
        if not hasattr(policy, "VERSION"):
            raise F1Unavailable("F1 policy is missing VERSION (frozen interface not satisfied)")
        self._policy = policy
        self._enforce_no_io = bool(enforce_no_io)
        #: instrumentation: number of per-step p() queries (must be O(1) each).
        self.p_calls = 0

    @property
    def VERSION(self) -> str:
        return str(getattr(self._policy, "VERSION", "unknown"))

    def p(self, features: Mapping[str, Any]) -> float:
        """Per-step sampling probability — O(1), no IO."""

        assert_scalar_features(features)
        self.p_calls += 1
        if self._enforce_no_io:
            with _no_io():
                raw = self._policy.p(features)
        else:
            raw = self._policy.p(features)
        return _clamp_probability(raw)

    def observe(self, features: Mapping[str, Any], hit: bool) -> None:
        """Signal-arrival update (learning thread); never on the hot path."""

        self._policy.observe(features, bool(hit))

    def snapshot(self) -> dict:
        return dict(self._policy.snapshot())

    def load(self, snap: Mapping[str, Any]) -> None:
        self._policy.load(dict(snap))


def _discover_policy_factory(use_v2: bool = False) -> Optional[Callable[[], Any]]:
    """Find an ``F1Policy`` (v1) or ``F1PolicyV2`` implementation.

    ``use_v2`` selects the signal-layer-v2 policy (``cui.f1.policy_v2.F1PolicyV2``);
    the ``EUREKA_F1_POLICY_MODULE`` env override always wins and is probed first.
    """

    override = os.environ.get("EUREKA_F1_POLICY_MODULE", "").strip()
    attr = _V2_POLICY_ATTR if use_v2 else "F1Policy"
    # Resolve candidates relative to THIS module's package so the producer
    # subprocess (cwd=repo, PYTHONPATH=modules, package="模块14_崔判官系统.cui")
    # finds the policy exactly as in-process callers do.  Bare "cui.*" is kept
    # for the cwd=module-dir invocation used by the W63/W74 dev harnesses.
    pkg = __package__ or ""
    candidates: list[str] = []
    if override:
        candidates.append(override)
    if use_v2:
        if pkg:
            candidates.append(pkg + ".f1.policy_v2")
        candidates.extend(_V2_POLICY_MODULES)
    else:
        if pkg:
            candidates.extend((pkg + ".f1_policy", pkg + ".f1", pkg.rsplit(".", 1)[0] + ".cui_calibration"))
        candidates.extend(_DEFAULT_POLICY_MODULES)
    for module_name in candidates:
        try:
            module = importlib.import_module(module_name)
        except Exception:  # noqa: BLE001 — absent/incompatible candidates are skipped
            continue
        policy_cls = getattr(module, attr, None)
        if policy_cls is not None:
            return policy_cls
    return None


def _resolve_use_v2(use_v2: Optional[bool]) -> bool:
    """Resolve the v2 switch: explicit arg wins, else the ``EUREKA_F1_V2`` env."""

    if use_v2 is not None:
        return bool(use_v2)
    return _truthy(os.environ.get(V2_ENV, ""))


def load_f1_policy(
    snapshot_path: str,
    *,
    policy_factory: Optional[Callable[[], Any]] = None,
    enforce_no_io: bool = True,
    use_v2: Optional[bool] = None,
) -> F1Arm:
    """Load an :class:`F1Arm` from a snapshot JSON file.

    IO happens here (load time), never inside ``p()``.  Any failure raises
    :class:`F1Unavailable` so the producer can fail-closed to ``S0``.

    ``use_v2`` selects the signal-layer-v2 policy (default: ``EUREKA_F1_V2`` env,
    which is **off** unless set).  v1 (the frozen W63 ``F1Policy``) remains the
    default and the rollback target; both implement the identical frozen surface.
    """

    if not snapshot_path:
        raise F1Unavailable("f1 snapshot path is empty")
    path = os.path.abspath(str(snapshot_path))
    if not os.path.isfile(path):
        raise F1Unavailable("f1 snapshot not found: %r" % (path,))
    try:
        with open(path, "r", encoding="utf-8") as handle:
            snap = json.load(handle)
    except (OSError, ValueError) as exc:
        raise F1Unavailable("f1 snapshot unreadable: %s: %s" % (type(exc).__name__, exc)) from exc
    if not isinstance(snap, dict):
        raise F1Unavailable("f1 snapshot must be a JSON object, got %r" % (type(snap).__name__,))

    if policy_factory is not None:
        factory: Optional[Callable[[], Any]] = policy_factory
        use_v2_eff = False
    else:
        use_v2_eff = _resolve_use_v2(use_v2)
        factory = _discover_policy_factory(use_v2_eff)
    if factory is None:
        raise F1Unavailable(
            "no F1Policy implementation available (use_v2=%s; set %s or install %s)"
            % (use_v2_eff, V2_ENV, _V2_POLICY_ATTR if use_v2_eff else "F1Policy")
        )
    try:
        policy = factory()
    except Exception as exc:  # noqa: BLE001
        raise F1Unavailable("F1Policy factory failed: %s: %s" % (type(exc).__name__, exc)) from exc
    try:
        policy.load(snap)
    except Exception as exc:  # noqa: BLE001
        raise F1Unavailable("F1Policy.load failed: %s: %s" % (type(exc).__name__, exc)) from exc
    return F1Arm(policy, enforce_no_io=enforce_no_io)


__all__ = [
    "F1Error",
    "F1Unavailable",
    "F1PolicyError",
    "F1InvariantError",
    "F1IOViolation",
    "F1Arm",
    "assert_scalar_features",
    "assert_fixed_points_not_reduced",
    "load_f1_policy",
    "V2_ENV",
    "F1_DISABLE_ENV",
    "DEFAULT_V2_SNAPSHOT_FILENAME",
    "f1_disabled",
    "default_v2_snapshot_path",
    "F1_ARCH_ENV",
    "F1_ARCH_B4",
    "F1_ARCH_B3",
    "F1_ARCH_INLINE",
    "F1_ARCHES",
    "DEFAULT_F1_ARCH",
    "normalize_f1_arch",
    "resolve_f1_arch",
]
