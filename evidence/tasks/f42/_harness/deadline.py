#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Code-level time-wall helpers for f42 scripts (2026-11-27 incident follow-up).

Discipline (test_reports/f42/_ledger/SCRIPT_DISCIPLINE.md):
  - every script must have an *internal* watchdog (thread/timer), interruptible
    waiting, a per-iteration ``check()`` and ``finally`` cleanup;
  - external ``subprocess.run(timeout=)`` is only a second layer, never the wall;
  - any ``while``/retry/poll must have an explicit iteration cap;
  - summary must carry ``deadline_s`` / ``iterations`` / ``wall_ms``.

This module is pure standard library and Windows friendly: it never relies on
SIGALRM. The hard wall is a ``threading.Timer`` that, on expiry, flushes and
``os._exit(124)`` — this is the only way to stop a call that blocks in native
code (e.g. an unbounded server loop) on Windows.

Public API
----------
Deadline(seconds, label="", iterations_cap=None)
    Cooperative deadline. Interruptible ``sleep()``, per-step ``check()``,
    ``tick()`` iteration counter, ``add_finalizer(fn)`` cleanup run on exit,
    ``remaining()`` / ``expired()`` / ``wall_ms()`` / ``summary()``.
watchdog(seconds, on_timeout)
    Fire a callback once at ``seconds`` (daemon timer); returns a handle with
    ``.cancel()``. Never raises into other threads.
run_with_wall(fn, seconds, *, hard_exit=True, exit_code=124, on_timeout=None)
    Run ``fn()`` with a hard ceiling. On timeout: optional ``on_timeout`` then
    (hard_exit) flush + ``os._exit(exit_code)``; else raise ``DeadlineExceeded``.
supervise(argv, timeout, ...)
    subprocess.run-like call that additionally kills the child on timeout and
    reports ``timed_out`` (code-level kill, no orphan).

Self-test (red-first):
    python deadline.py            # green + cooperative-red + hard-red child
    python deadline.py --child-hang   # internal: blocks; parent expects 124
"""
from __future__ import annotations

import os
import subprocess
import sys
import threading
import time

__all__ = [
    "Deadline",
    "DeadlineExceeded",
    "Watchdog",
    "watchdog",
    "run_with_wall",
    "supervise",
    "ProcResult",
    "elapsed_ms",
]


class DeadlineExceeded(TimeoutError):
    """Raised by ``Deadline.check()`` / ``Deadline.sleep()`` on expiry."""


def elapsed_ms(t0):
    return round((time.time() - t0) * 1000.0, 1)


class Deadline:
    def __init__(self, seconds, label="", iterations_cap=None):
        self.seconds = float(seconds)
        self.label = label
        self.iterations_cap = iterations_cap
        self._t0 = time.time()
        self._end = self._t0 + self.seconds
        self.iterations = 0
        self._finalizers = []
        self.exceeded = False

    # -- state -----------------------------------------------------------
    def remaining(self):
        return max(0.0, self._end - time.time())

    def expired(self):
        return time.time() >= self._end

    def wall_ms(self):
        return elapsed_ms(self._t0)

    # -- cooperative gates ----------------------------------------------
    def check(self):
        """Raise DeadlineExceeded if past the wall (call every iteration)."""
        if self.expired():
            self.exceeded = True
            raise DeadlineExceeded("%s deadline exceeded (%.3fs)"
                                   % (self.label or "deadline", self.seconds))
        return True

    def tick(self):
        """Count one iteration and enforce the optional iteration cap."""
        self.iterations += 1
        if self.iterations_cap is not None and self.iterations > self.iterations_cap:
            raise DeadlineExceeded("%s iteration cap exceeded (%d)"
                                   % (self.label or "loop", self.iterations_cap))
        return self.iterations

    def sleep(self, seconds):
        """Interruptible sleep: slices at <=50ms and checks the wall each slice."""
        end = time.time() + max(0.0, float(seconds))
        while time.time() < end:
            self.check()
            time.sleep(min(0.05, max(0.0, end - time.time())))

    # -- cleanup ---------------------------------------------------------
    def add_finalizer(self, fn):
        self._finalizers.append(fn)

    def _run_finalizers(self):
        for fn in self._finalizers:
            try:
                fn()
            except Exception:
                pass

    def summary(self):
        return {
            "label": self.label,
            "deadline_s": self.seconds,
            "iterations": self.iterations,
            "wall_ms": self.wall_ms(),
            "exceeded": self.exceeded,
        }

    # -- context manager --------------------------------------------------
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self._run_finalizers()
        return False


class Watchdog:
    """Daemon timer that fires ``on_timeout`` exactly once at the deadline."""

    def __init__(self, seconds, on_timeout):
        self.seconds = float(seconds)
        self.fired = threading.Event()
        self._cb = on_timeout
        self._timer = threading.Timer(max(0.0, self.seconds), self._fire)
        self._timer.daemon = True

    def _fire(self):
        if self.fired.is_set():
            return
        self.fired.set()
        if self._cb is not None:
            try:
                self._cb()
            except Exception:
                pass

    def start(self):
        self._timer.start()
        return self

    def cancel(self):
        try:
            self._timer.cancel()
        except Exception:
            pass


def watchdog(seconds, on_timeout):
    """Start and return a :class:`Watchdog` (daemon timer)."""
    return Watchdog(seconds, on_timeout).start()


def run_with_wall(fn, seconds, *, hard_exit=True, exit_code=124,
                  label="run_with_wall", on_timeout=None):
    """Run ``fn()`` under a hard ceiling enforced by a daemon timer thread.

    hard_exit=True (default): on expiry flush and ``os._exit(exit_code)`` — the
    only Windows-safe way to stop a native-blocked call. Children spawned via
    :func:`supervise` / ``subprocess.run(timeout=)`` self-terminate, so the wall
    is a *third* layer over an already-bounded child.
    hard_exit=False: on expiry raise ``DeadlineExceeded`` in the caller (only
    useful when ``fn`` itself returns; cannot interrupt a blocked call).
    """
    fired = threading.Event()

    def _fire():
        if fired.is_set():
            return
        fired.set()
        try:
            if on_timeout is not None:
                on_timeout()
        except Exception:
            pass
        if hard_exit:
            try:
                sys.stderr.write("\n[wall] %s exceeded %.3fs -> hard exit(%d)\n"
                                 % (label, seconds, exit_code))
                sys.stderr.flush()
                sys.stdout.flush()
            except Exception:
                pass
            os._exit(exit_code)

    wd = Watchdog(seconds, _fire)
    wd.start()
    try:
        result = fn()
    finally:
        wd.cancel()
    if fired.is_set() and not hard_exit:
        raise DeadlineExceeded("%s deadline exceeded (%.3fs)" % (label, seconds))
    return result


class ProcResult:
    __slots__ = ("returncode", "stdout", "stderr", "timed_out", "elapsed_ms")

    def __init__(self, returncode, stdout, stderr, timed_out, elapsed_ms_):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.timed_out = timed_out
        self.elapsed_ms = elapsed_ms_


def supervise(argv, timeout=120.0, cwd=None, env=None, encoding="utf-8"):
    """subprocess.run-like with a code-level kill timer (no orphaned child).

    On timeout the child is killed (``kill()`` then ``wait``) and
    ``ProcResult.timed_out`` is True with ``returncode == 'timeout'``.
    """
    t0 = time.time()
    p = subprocess.Popen(
        argv, cwd=cwd, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding=encoding, errors="replace",
    )
    timed = threading.Event()

    def _kill():
        timed.set()
        try:
            p.kill()
        except Exception:
            pass

    wd = Watchdog(timeout, _kill)
    wd.start()
    try:
        out, err = p.communicate()
    finally:
        wd.cancel()
    if timed.is_set() and not p.returncode:
        try:
            p.wait(timeout=3)
        except Exception:
            pass
    rc = "timeout" if timed.is_set() else p.returncode
    return ProcResult(rc, out or "", err or "", timed.is_set(), elapsed_ms(t0))


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------
def _selftest():
    t0 = time.time()
    ok = True

    # GREEN: generous deadline, quick cooperative loop -> no raise.
    d = Deadline(5.0, label="green", iterations_cap=100)
    for _ in range(3):
        d.tick()
        d.sleep(0.01)
    print("[green] no false raise: iterations=%d wall_ms=%.1f"
          % (d.iterations, d.wall_ms()))

    # RED (cooperative): tiny deadline + busy check -> must raise fast.
    d2 = Deadline(0.05, label="red-coop")
    raised = False
    try:
        while True:
            d2.check()
            time.sleep(0.005)
    except DeadlineExceeded:
        raised = True
    assert raised, "cooperative deadline did not raise"
    print("[red-coop] DeadlineExceeded after wall_ms=%.1f" % d2.wall_ms())

    # RED (hard): a child that blocks 10s under a 2s hard wall must exit 124.
    child = [sys.executable, os.path.abspath(__file__), "--child-hang"]
    t1 = time.time()
    try:
        cp = subprocess.run(child, timeout=9, capture_output=True, text=True)
        code = cp.returncode
    except subprocess.TimeoutExpired:
        code = "PARENT_TIMEOUT"
    child_el = elapsed_ms(t1)
    hard_ok = (code == 124) and (child_el < 6000)
    print("[red-hard] child rc=%s wall_ms=%.1f -> %s"
          % (code, child_el, "OK" if hard_ok else "FAIL"))
    ok = ok and hard_ok

    total = elapsed_ms(t0)
    print(json_dumps({"selftest": "PASS" if ok else "FAIL",
                      "wall_ms": total, "deadline_s": 5.0}))
    return 0 if ok else 1


def _child_hang():
    run_with_wall(lambda: time.sleep(10), 2.0, hard_exit=True, exit_code=124,
                  label="child-hang")
    print("child: should not reach here")


def json_dumps(obj):
    import json
    return json.dumps(obj, ensure_ascii=False)


if __name__ == "__main__":
    if "--child-hang" in sys.argv:
        _child_hang()
    else:
        raise SystemExit(_selftest())
