# -*- coding: utf-8 -*-
"""B4 decision-side handle: spawn / guard the learner process, read its q.

Architecture (f38-b W81, human ruling: **B4 = independent learning process**)::

    [decision process]                         [learner process]
      per kernel step: q-bucket read (O(1))       consume feature events (IPC)
      hot path: lock-free ring push               update Beta-Bernoulli / Hawkes
      write feature event -> shared ring          publish q snapshot (version+ptr)

This module owns the decision-side view.  :class:`ProcessLearner` manages the
child lifecycle (spawn, heartbeat, crash restart, graceful close) and exposes the
q snapshot through a version-fenced reader.  :class:`B4PolicyView` is a
frozen-interface-shaped policy whose ``p()`` reads that snapshot, so the existing
``F1Arm`` / ``decide_f1`` chain runs unchanged.

Crash / fail-closed semantics
-----------------------------
* child alive              -> decision reads the current (freshest) q;
* child dead + a **learner-produced** snapshot exists -> decision keeps serving the
  last published snapshot ("回退到最近快照"), health marked degraded;
* child dead + **no** learner-produced snapshot -> :meth:`ProcessLearner.is_ready`
  is ``False`` and reads raise :class:`LearnerUnavailable`; the producer treats
  this as fail-closed **S0** (no step points, fixed points untouched).

Claim ceiling ``model-conditional`` (f38-b W81).
"""

from __future__ import annotations

import multiprocessing as mp
import os
import time
from typing import Any, Mapping, Optional

from .codec import BUCKET_SPACE, bucket_id_from_features, encode_observation
from .learner_process import compute_q_table, run_learner
from .q_snapshot import QSnapshot, TornSnapshotError
from .shared_ring import SharedRing
from .snapshot_guard import (
    InvalidSnapshot,
    load_checkpoint,
    quarantine_checkpoint,
)

VERSION = "f1-b4-process-learner/1.0.0"
B4_ARM_VERSION = "f1-policy-v2/2.0.0+b4-q"

#: W85 / GN-004 H1 — staleness upper bound for a **frozen** q snapshot.  Once the
#: learner is dead (``max_restarts`` exhausted) the last published q is still
#: readable forever; serving it without bound is a silent long-term downgrade.
#:
#: W92 calibration (derived default = ``max(60, heartbeat_timeout × (max_restarts + 2))``):
#:   A transient crash is re-detected every ``heartbeat_timeout_s`` (``_ensure_alive``)
#:   and may recover on attempt ``k ∈ [1, max_restarts]`` at wall-clock ``k·h``.  If
#:   ``STALE_MAX < k·h`` for the attempt that *would* have recovered, the gate fires
#:   ``f1_stale_q`` and downgrades to S0 **before** the recoverable restart completes
#:   (a false downgrade).  That gives
#:       false_downgrade_rate(s) ≈ #{k ∈ 1..r : k·h > s} / r,
#:   which is 1 when ``s < h`` (every transient looks stale on the first try), and
#:   falls to 0 once ``s ≥ r·h`` (the whole restart budget is absorbed).  The ``+2``
#:   margin buys scheduler-jitter headroom past ``r·h``; the ``60s`` floor keeps a
#:   permanently-dead learner surfacing within ~a minute for the default ``h=10, r=3``.
#:   Trade-off: increasing ``s`` lowers false downgrades but serves frozen q longer.
#:   Configurable via the ``stale_max_s`` argument or ``EUREKA_B4_STALE_MAX_S``.
DEFAULT_STALE_MAX_S = 60.0
STALE_MAX_ENV = "EUREKA_B4_STALE_MAX_S"
STALE_MAX_DERIVED_MARGIN = 2


def _resolve_stale_max_s(
    explicit: Optional[float],
    wake_interval_s: float,
    heartbeat_timeout_s: float,
    max_restarts: int,
) -> float:
    """Resolve the staleness bound (explicit > env > derived default, wall-clock).

    Derived default = ``max(DEFAULT_STALE_MAX_S, h × (r + STALE_MAX_DERIVED_MARGIN))``
    (see the calibration note above): enough to absorb the full crash/restart
    detection budget so recoverable crashes are not falsely downgraded, yet short
    enough that a permanently dead learner surfaces promptly.
    """

    if explicit is not None:
        return max(0.0, float(explicit))
    env = os.environ.get(STALE_MAX_ENV)
    if env:
        try:
            return max(0.0, float(env))
        except (TypeError, ValueError):
            pass
    derived = max(
        DEFAULT_STALE_MAX_S,
        float(heartbeat_timeout_s) * (int(max_restarts) + STALE_MAX_DERIVED_MARGIN),
    )
    return max(float(wake_interval_s), derived)


class LearnerError(RuntimeError):
    """Base class for B4 learner failures."""


class LearnerUnavailable(LearnerError):
    """No usable q snapshot (child dead and never published) -> fail-closed to S0."""


class ProcessLearner:
    """Lifecycle + q reader for the B4 independent learning process."""

    def __init__(
        self,
        snapshot: Mapping[str, Any],
        *,
        capacity: int = 8192,
        batch: int = 32,
        wake_interval_s: float = 0.05,
        snapshot_every: int = 2048,
        max_restarts: int = 3,
        heartbeat_timeout_s: float = 10.0,
        snapshot_out_path: Optional[str] = None,
        seed_snapshot: bool = True,
        spawn: bool = True,
        stale_max_s: Optional[float] = None,
        clock: Optional[Any] = None,
    ) -> None:
        if capacity <= 0 or (capacity & (capacity - 1)) != 0:
            raise LearnerError("capacity must be a positive power of two")
        self._snapshot = dict(snapshot)
        self._capacity = int(capacity)
        self._batch = max(1, int(batch))
        self._wake_interval_s = max(0.005, float(wake_interval_s))
        self._snapshot_every = max(0, int(snapshot_every))
        self._max_restarts = max(0, int(max_restarts))
        self._heartbeat_timeout_s = max(0.5, float(heartbeat_timeout_s))
        self._snapshot_out_path = snapshot_out_path or None
        # W85 / H1: Q freshness is measured on the wall clock (monotonic), keyed
        # off the last heartbeat observed while the child was ALIVE.  ``clock`` is
        # injectable so the bound can be exercised deterministically.
        self._clock = clock if callable(clock) else time.monotonic
        self._stale_max_s = _resolve_stale_max_s(
            stale_max_s, self._wake_interval_s, self._heartbeat_timeout_s, self._max_restarts
        )
        # W85 / H2: a quarantined checkpoint is reported once, then cold-started.
        self._checkpoint_quarantined = False
        self._checkpoint_bad_path: Optional[str] = None
        self._checkpoint_quarantine_reason: Optional[str] = None

        self._ring = SharedRing.create(self._capacity)
        self._q = QSnapshot.create(self._seed_q(), seed_only=True)
        # Crash-safe wake/stop primitives: a unidirectional Pipe (OS-level, no
        # Python semaphore) + a lock-free RawValue flag.  A hard terminate() of the
        # child therefore cannot leave a semaphore held and deadlock the parent.
        self._stop_flag = mp.RawValue("b", 0)
        self._wake_r = None
        self._wake_w = None
        self._heartbeat = mp.RawValue("q", 0)
        self._errors = mp.RawValue("q", 0)

        self._proc: Optional[mp.Process] = None
        self._pid: Optional[int] = None
        self._restarts = 0
        self._crashed = False
        self._closed = False
        self._dead = False
        self._last_hb = 0
        self._last_hb_at = self._clock()
        self._spawn_count = 0
        if spawn:
            self._spawn()

    # -- init helpers ----------------------------------------------------
    def _seed_q(self) -> list:
        try:
            from ...policy_v2 import F1PolicyV2

            policy = F1PolicyV2()
            policy.load(self._snapshot)
            return compute_q_table(policy)
        except Exception:  # noqa: BLE001 — seed is best-effort; child will publish
            return [0.0] * BUCKET_SPACE

    def _initial_snapshot(self) -> dict:
        """Prefer a *validated* checkpoint from a prior child, else the S0 baseline.

        W85 / GN-004 H2: the checkpoint is validated (version + schema + content
        hash) **before** it is handed to the child.  A bad file is quarantined
        (``<path>.bad``) exactly once — so it is never re-loaded — and the learner
        cold-starts from the S0 baseline snapshot instead of crash-looping.
        """

        path = self._snapshot_out_path
        if not (path and os.path.isfile(path)):
            return dict(self._snapshot)
        try:
            from ...policy_v2 import BUCKET_SPEC, F1PolicyV2

            loaded = load_checkpoint(
                path,
                expected_version=F1PolicyV2.VERSION,
                expected_bucket_spec=BUCKET_SPEC,
            )
        except (InvalidSnapshot, OSError, ValueError) as exc:
            self._checkpoint_quarantined = True
            self._checkpoint_quarantine_reason = "%s: %s" % (type(exc).__name__, exc)
            try:
                self._checkpoint_bad_path = quarantine_checkpoint(path)
            except OSError:
                self._checkpoint_bad_path = None
            return dict(self._snapshot)
        return loaded

    def _spawn(self) -> None:
        config = {
            "capacity": self._capacity,
            "batch": self._batch,
            "wake_interval_s": self._wake_interval_s,
            "snapshot_every": self._snapshot_every,
            "snapshot_out_path": self._snapshot_out_path,
        }
        # Fresh wake pipe per child; reset the stop flag for the new incarnation.
        if self._wake_w is not None:
            try:
                self._wake_w.close()
            except Exception:  # noqa: BLE001
                pass
        self._wake_r, self._wake_w = mp.Pipe(duplex=False)
        self._stop_flag.value = 0
        proc = mp.Process(
            target=run_learner,
            args=(
                self._ring.buf,
                self._ring.head,
                self._ring.tail,
                self._q._bufs,
                self._q._versions,
                self._q._active,
                self._q._seq,
                self._q._published,
                self._heartbeat,
                self._errors,
                self._wake_r,
                self._stop_flag,
                self._initial_snapshot(),
                config,
            ),
            daemon=True,
        )
        proc.start()
        # Parent keeps only the write end; close its recv copy so a dead child
        # surfaces as a broken pipe (send raises) rather than a silent block.
        try:
            self._wake_r.close()
        except Exception:  # noqa: BLE001
            pass
        self._wake_r = None
        self._proc = proc
        self._pid = proc.pid
        self._spawn_count += 1
        self._last_hb = int(self._heartbeat.value)
        self._last_hb_at = self._clock()

    # -- hot path (decision process) ------------------------------------
    def submit(self, features: Mapping[str, Any], hit: bool) -> bool:
        """Enqueue one observation; O(1) lock-free push + coarse wake notify."""

        code = encode_observation(features, hit)
        was_empty = self._ring.available() <= 0
        ok = self._ring.try_push(code)
        if ok and was_empty:
            self._notify()
        return ok

    def _notify(self) -> None:
        """Fire-and-forget wake byte (never blocks / never raises to the caller)."""

        conn = self._wake_w
        if conn is None:
            return
        try:
            conn.send_bytes(b"\x01")
        except (BrokenPipeError, OSError, ValueError):
            pass

    # -- guard -----------------------------------------------------------
    def _refresh_heartbeat(self) -> bool:
        """Refresh heartbeat freshness from the child; returns the alive snapshot.

        Side-effect free diagnostics (no restart / no IO): only advances
        ``_last_hb`` / ``_last_hb_at`` while the child is alive and its shared
        heartbeat counter has changed.  A dead child's frozen heartbeat never
        refreshes the clock.
        """

        proc = self._proc
        if proc is None:
            return False
        alive = bool(proc.is_alive())
        if alive:
            hb = int(self._heartbeat.value)
            if hb != self._last_hb:
                self._last_hb = hb
                self._last_hb_at = self._clock()
        return alive

    def _ensure_alive(self) -> None:
        if self._closed or self._dead or self._proc is None:
            return
        now = self._clock()
        hb = int(self._heartbeat.value)
        alive = self._proc.is_alive()
        # Freshness only advances while the child is ALIVE.  If it died between
        # checks we deliberately do NOT refresh the clock (conservative: prefer
        # failing earlier over serving a frozen q longer than STALE_MAX).
        if hb != self._last_hb:
            self._last_hb = hb
            if alive:
                self._last_hb_at = now
        if alive and (now - self._last_hb_at) <= self._heartbeat_timeout_s:
            return
        # Hung (alive but heartbeat stale) or dead -> controlled restart.
        if alive:
            self._terminate_proc()
        self._crashed = True
        if self._restarts >= self._max_restarts:
            self._dead = True
            return
        self._restarts += 1
        self._spawn()

    def staleness_s(self, now: Optional[float] = None) -> float:
        """Wall-clock seconds since the last heartbeat observed while alive."""

        moment = self._clock() if now is None else float(now)
        return max(0.0, moment - self._last_hb_at)

    def _is_stale_snapshot(
        self,
        *,
        alive: bool,
        published: bool,
        now: Optional[float] = None,
    ) -> bool:
        """Staleness from a single alive snapshot (published ∧ dead ∧ past bound)."""

        if not published:
            return False
        if alive:
            return False
        return self.staleness_s(now) >= self._stale_max_s

    def is_stale(self, now: Optional[float] = None) -> bool:
        """True when serving the published q would exceed ``STALE_MAX``.

        Only a **dead** learner with a published snapshot can be stale: a live
        child keeps its heartbeat fresh, and an unpublished cold start is handled
        separately by the fail-closed check.  W85 / GN-004 H1.
        """

        proc = self._proc
        alive = bool(proc is not None and proc.is_alive())
        return self._is_stale_snapshot(
            alive=alive,
            published=bool(self._q.published()),
            now=now,
        )

    def _terminate_proc(self) -> None:
        proc = self._proc
        if proc is None:
            return
        try:
            if proc.is_alive():
                proc.terminate()
            proc.join(timeout=3.0)
        except Exception:  # noqa: BLE001 — best effort, own child only
            pass

    # -- q reads ---------------------------------------------------------
    def _ensure_readable(self) -> None:
        """Readiness check for the hot read path — **never restarts / does IO**.

        Restart / heartbeat handling happens in :meth:`is_ready` (called by the
        producer *before* the F1 no-IO ``p()`` guard), so ``p()`` stays pure.
        """

        alive = bool(self._proc is not None and self._proc.is_alive())
        if alive or self._q.published():
            # W85 / H1: a frozen q older than STALE_MAX must not be served; this
            # is defence-in-depth behind the producer gate (which downgrades S0).
            if self.is_stale():
                raise LearnerUnavailable(
                    "B4 q snapshot is stale (%.1fs >= STALE_MAX %.1fs); refusing "
                    "to serve frozen q (downgrade S0)" % (self.staleness_s(), self._stale_max_s)
                )
            return
        raise LearnerUnavailable(
            "B4 learner process is not running and no learner snapshot was "
            "ever published (fail-closed S0)"
        )

    def read_q_bucket(self, bucket_id: int) -> float:
        self._ensure_readable()
        return float(self._q.read_bucket(int(bucket_id))[1])

    def read_q(self):
        """Full snapshot read; returns ``(version, q_list)``."""

        self._ensure_readable()
        return self._q.read()

    def is_ready(self) -> bool:
        """True when a decision can be made (child alive or a fresh snapshot exists).

        W85 / GN-004 H1: a dead learner whose published q is older than
        ``STALE_MAX`` is **not** ready -> the producer fail-closes to S0 instead of
        silently serving a frozen q forever.
        """

        self._ensure_alive()
        if self.is_stale():
            return False
        if self._closed:
            return not self._dead and bool(self._q.published())
        alive = bool(self._proc is not None and self._proc.is_alive())
        return alive or bool(self._q.published())

    def published(self) -> bool:
        return bool(self._q.published())

    def version(self) -> int:
        return int(self._q.version())

    def wait_for_publish(self, min_version: int, *, timeout_s: float = 1.0) -> int:
        """Wait until a learner snapshot at ``>= min_version`` is published.

        Explicit consistency upgrade over the default ``<= 1 wake cycle`` lag
        contract; raises :class:`TimeoutError` rather than returning stale data.
        """

        version = self._q.wait_for_version(int(min_version), timeout_s=timeout_s)
        self._ensure_alive()
        return version

    def sample_publish_lag(
        self,
        *,
        after_version: Optional[int] = None,
        wake_interval_s: Optional[float] = None,
        timeout_s: float = 2.0,
    ) -> dict:
        """Runtime sample: how many wake cycles until the snapshot advances.

        Unlike the ``MAX_LAG_WAKE_CYCLES`` constant, this *measures* the actual
        publish lag on a live learner (submit observations first).  Returns a dict
        with ``lag_cycles``; raises :class:`TimeoutError` if it never advances.
        Uses the real monotonic clock (not an injected test clock).
        """

        start = self.version() if after_version is None else int(after_version)
        interval = self._wake_interval_s if wake_interval_s is None else max(1e-6, float(wake_interval_s))
        begin = time.monotonic()
        deadline = begin + max(0.0, float(timeout_s))
        poll_s = min(0.01, max(0.001, interval / 2.0))
        while time.monotonic() < deadline:
            current = self.version()
            if current > start:
                elapsed = time.monotonic() - begin
                return {
                    "start_version": start,
                    "end_version": current,
                    "elapsed_s": elapsed,
                    "wake_interval_s": interval,
                    "lag_cycles": elapsed / interval,
                }
            time.sleep(poll_s)
        raise TimeoutError(
            "snapshot version did not advance past %d within %.3fs (lag sampling)"
            % (start, timeout_s)
        )

    # -- lifecycle -------------------------------------------------------
    def close(self, timeout: float = 5.0) -> dict:
        if self._closed:
            return self.stats()
        self._closed = True
        try:
            self._stop_flag.value = 1
            self._notify()
        except Exception:  # noqa: BLE001
            pass
        proc = self._proc
        if proc is not None:
            proc.join(timeout=max(0.1, float(timeout)))
            if proc.is_alive():
                self._terminate_proc()
        return self.stats()

    # -- test / evidence hooks ------------------------------------------
    def simulate_crash(self) -> None:
        """Force-terminate the child without a graceful stop (crash simulation)."""

        self._crashed = True
        self._terminate_proc()

    def health(self) -> dict:
        # Refresh from the live child's heartbeat first (side-effect free), then
        # derive both ``alive`` and ``stale`` from the SAME alive snapshot so an
        # idle live learner cannot report ``alive=true`` + ``stale=true`` and
        # cannot accumulate false staleness while its heartbeat keeps advancing.
        alive = self._refresh_heartbeat()
        published = bool(self._q.published())
        stale = self._is_stale_snapshot(alive=alive, published=published)
        staleness = self.staleness_s()
        return {
            "form": "B4-process",
            "pid": self._pid,
            "alive": alive,
            "spawn_count": self._spawn_count,
            "restarts": self._restarts,
            "crashed": self._crashed,
            "dead": self._dead,
            "published": published,
            "snapshot_version": int(self._q.version()),
            "heartbeat": int(self._heartbeat.value),
            "errors": int(self._errors.value),
            "dropped": int(self._ring.dropped),
            "capacity": self._capacity,
            "batch": self._batch,
            "stale": stale,
            "staleness_s": round(staleness, 3),
            "heartbeat_age_s": round(staleness, 3),
            "stale_max_s": round(self._stale_max_s, 3),
            "checkpoint_quarantined": bool(self._checkpoint_quarantined),
            "checkpoint_bad_path": self._checkpoint_bad_path,
            "checkpoint_quarantine_reason": self._checkpoint_quarantine_reason,
        }

    def stats(self) -> dict:
        health = self.health()
        health.update({"version": VERSION, "closed": self._closed})
        return health

    def policy_snapshot(self) -> dict:
        path = self._snapshot_out_path
        if path and os.path.isfile(path):
            try:
                return load_checkpoint(path)
            except (InvalidSnapshot, OSError, ValueError):
                pass
        version, q = self._q.read()
        return {
            "version": B4_ARM_VERSION,
            "snapshot_version": version,
            "q": list(q),
            "note": "B4 q snapshot (not an F1PolicyV2 loadable snapshot)",
        }


class B4PolicyView:
    """Frozen-interface-shaped policy whose ``p()`` reads the B4 q snapshot."""

    VERSION = B4_ARM_VERSION

    def __init__(self, learner: ProcessLearner) -> None:
        self._learner = learner
        self.observe_submits = 0

    def p(self, features: Mapping[str, Any]) -> float:
        return self._learner.read_q_bucket(bucket_id_from_features(features))

    def observe(self, features: Mapping[str, Any], hit: bool) -> None:
        # Normally the producer submits via ``_submit_observation``; forwarding here
        # keeps the frozen interface honest without double-counting that path.
        self._learner.submit(features, hit)
        self.observe_submits += 1

    def snapshot(self) -> dict:
        return self._learner.policy_snapshot()

    def load(self, snap: Mapping[str, Any]) -> None:  # pragma: no cover - not used
        # The learner process owns the authoritative policy; the decision view is
        # read-only over the q snapshot, so there is nothing to load here.
        return None

    def health(self) -> dict:
        return self._learner.health()


__all__ = [
    "VERSION",
    "B4_ARM_VERSION",
    "DEFAULT_STALE_MAX_S",
    "STALE_MAX_ENV",
    "LearnerError",
    "LearnerUnavailable",
    "ProcessLearner",
    "B4PolicyView",
    "TornSnapshotError",
]
