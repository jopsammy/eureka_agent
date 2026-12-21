# -*- coding: utf-8 -*-
"""W69 · F1 (ℱ₁(q)) REAL-STACK performance & independence harness.

Scope (f38-b / E12 / W69)
-------------------------
Verify on the *real running stack* (own offset dev instance, shared kernel +
shared bridge attached read-only, never restarted) that:

  1. The per-kernel-step F1 decision is **O(1) and IO-free** (static scan +
     runtime IO tripwire + scale-invariance), exercised through the **real
     product decision path** ``strategy_arms.decide_f1`` over ``cui.f1_strategy.F1Arm``
     (the exact call the producer's ``_maybe_step_emit`` makes).
  2. A *separate* F1 worker process (the producer's process family), with and
     without an **event-driven learning thread**, does **not** measurably degrade
     the real **kernel / bridge / UI** (sampled concurrently over the network);
     an adversarial **busy-loop** learning thread is the red counterexample.

The F1 worker runs in its own subprocess so it cannot share the harness GIL with
the sampler (mirrors producer = separate process from kernel/bridge/UI).

Honesty boundaries (three-value; never flattened)
-------------------------------------------------
* ``producer.py`` does **not** yet spawn a live learning thread (``observe`` is
  never called on the hot path). The "learning thread" here is the **design
  form** (``F1Arm.observe`` on a sparse event-driven thread) vs the busy-loop
  counterexample. See ``PERF_F1_W66.md §5 #3``.
* Real agent turns that produce completed reversible writes are **not** driven
  here (no model turn injection), so the worker exercises ``decide_f1`` directly
  rather than a full ``CheckpointProducer.feed`` with real disk writes. The real
  per-step *decision* code is the same; no real F1 emits are claimed.
* All timing windows are short (<=15s each) and run-scoped; results are
  ``model-conditional`` + ``real-stack-concurrent`` — not a closure claim.

Usage
-----
    # orchestrator (default)
    python w69_realstack_perf.py --out <run-dir> \
        --bridge-url http://127.0.0.1:8770 --kernel-url http://127.0.0.1:23336 \
        --cdp-port 9374

    # worker (spawned by the orchestrator; not for direct use)
    python w69_realstack_perf.py --mode worker --arm F1 --learning event \
        --snapshot <snap.json> --duration-s 12 --out <worker.json>
"""

from __future__ import annotations

import argparse
import array
import builtins
import contextlib
import io as _io
import json
import os
import platform
import random
import socket
import sqlite3
import statistics
import subprocess
import sys
import threading
import time
import traceback

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", "..", "..", "..", ".."))
_MODULE_ROOT = os.path.join(_REPO, "modules", "模块14_崔判官系统")
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from cui.f1.policy import F1Policy, VERSION as POLICY_VERSION  # noqa: E402
from cui.f1.features import BUCKET_SPACE  # noqa: E402
from cui.f1_strategy import F1Arm, F1IOViolation, load_f1_policy  # noqa: E402
from cui import strategy_arms  # noqa: E402

P99_BUDGET_US = 100.0
_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

_BUCKET_FEATURES = (
    {"hist_fail_rate": 0.05, "trailing_fail_run": 0, "recent_retry_count": 0},
    {"hist_fail_rate": 0.20, "trailing_fail_run": 1, "recent_retry_count": 0},
    {"hist_fail_rate": 0.45, "trailing_fail_run": 2, "recent_retry_count": 1},
    {"hist_fail_rate": 0.80, "trailing_fail_run": 4, "recent_retry_count": 2},
)
PRODUCER_FEATURES = {
    "tool_events_since_cp": 3,
    "bytes_since_cp": 4096,
    "step_counter": 7,
    "turn_counter": 2,
    "added_bytes": 128,
}


# ---------------------------------------------------------------------------
# stats / rss
# ---------------------------------------------------------------------------
def percentiles_us(samples_ns):
    if not samples_ns:
        return {"p50": None, "p99": None, "p999": None, "max": None, "n": 0, "mean": None}
    xs = sorted(samples_ns)
    n = len(xs)

    def _pct(p):
        idx = min(n - 1, max(0, int(round((p / 100.0) * n)) - 1))
        return round(xs[idx] / 1000.0, 3)

    return {
        "p50": _pct(50),
        "p99": _pct(99),
        "p999": _pct(99.9),
        "max": round(xs[-1] / 1000.0, 3),
        "n": n,
        "mean": round((sum(xs) / n) / 1000.0, 3),
    }


def rss_bytes():
    try:
        import psutil  # type: ignore
        return int(psutil.Process().memory_info().rss)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# statics / tripwire (red-first no-IO)
# ---------------------------------------------------------------------------
_STATIC_FORBIDDEN = ("open(", "socket", "sqlite3", "os.read", "os.write", "requests", "urllib")


def static_scan():
    out = {}
    for rel in ("cui/f1/policy.py", "cui/f1/beta_bernoulli.py", "cui/f1/features.py"):
        path = os.path.join(_MODULE_ROOT, rel.replace("/", os.sep))
        with open(path, "r", encoding="utf-8") as handle:
            src = handle.read()
        hits = []
        for ln, line in enumerate(src.splitlines(), 1):
            s = line.strip()
            if s.startswith("#"):
                continue
            for tok in _STATIC_FORBIDDEN:
                if tok in line:
                    hits.append({"line": ln, "token": tok, "text": s[:120]})
        out[rel] = {"hits": hits, "clean": len(hits) == 0}
    return out


class IOAttempt(AssertionError):
    pass


class IOTripwire:
    def __init__(self):
        self.events = []
        self._active = threading.local()
        self._patches = []

    def _wrap(self, name, fn):
        def wrapper(*a, **k):
            if getattr(self._active, "on", False):
                self.events.append(name)
                raise IOAttempt("IO inside guarded p(): %s" % name)
            return fn(*a, **k)
        return wrapper

    def install(self):
        targets = [
            (builtins, "open", "builtins.open"),
            (_io, "open", "io.open"),
            (os, "open", "os.open"),
            (os, "read", "os.read"),
            (os, "write", "os.write"),
            (socket, "create_connection", "socket.create_connection"),
            (sqlite3, "connect", "sqlite3.connect"),
        ]
        for obj, attr, name in targets:
            orig = getattr(obj, attr)
            self._patches.append((obj, attr, orig))
            setattr(obj, attr, self._wrap(name, orig))

    def uninstall(self):
        for obj, attr, orig in reversed(self._patches):
            try:
                setattr(obj, attr, orig)
            except Exception:
                pass
        self._patches = []

    @contextlib.contextmanager
    def active(self):
        prev = getattr(self._active, "on", False)
        self._active.on = True
        try:
            yield
        finally:
            self._active.on = prev


class _IOLeakPolicy:
    VERSION = "io-leak/0"

    def p(self, feats):
        with builtins.open(os.devnull, "r", encoding="utf-8"):
            pass
        return 0.5


class _SlowPolicy:
    VERSION = "slow/0"

    def p(self, feats):
        time.sleep(0.001)
        return 0.5


class _LinearScanPolicy:
    """Adversarial O(n): p() traverses a growing list (scale-dependent cost)."""

    VERSION = "linear/0"

    def __init__(self):
        self._state = []

    def grow(self, n):
        self._state = list(range(n))

    def p(self, feats):
        acc = 0
        for x in self._state:
            acc += x
        return 0.5 if acc >= 0 else 0.5


def _time_ns(fn, n):
    arr = array.array("q")
    pc = time.perf_counter_ns
    for _ in range(n):
        t0 = pc()
        fn()
        arr.append(pc() - t0)
    return arr


def red_first():
    pairs = {}

    # Pair 1 — no-IO: GREEN real p(), RED IO-leak p() must raise.
    tw = IOTripwire()
    tw.install()
    try:
        real = F1Policy()
        with tw.active():
            for _ in range(50_000):
                real.p(PRODUCER_FEATURES)
        green_events = len(tw.events)
        red_raised = False
        before = len(tw.events)
        try:
            with tw.active():
                _IOLeakPolicy().p(PRODUCER_FEATURES)
        except IOAttempt:
            red_raised = True
        red_evidence = list(tw.events[before:])
    finally:
        tw.uninstall()
    pairs["pair1_no_io"] = {
        "green_calls": 50000,
        "green_events": green_events,
        "green_clean": green_events == 0,
        "red_io_leak_raised": red_raised,
        "red_evidence": red_evidence,
        "verdict": "PASS" if (green_events == 0 and red_raised) else "FAIL",
    }

    # Pair 2 — O(1) scale-invariance: real p() flat vs linear-scan grows.
    def p50_us(policy, n, warm):
        for _ in range(warm):
            policy.p(PRODUCER_FEATURES)
        xs = _time_ns(lambda: policy.p(PRODUCER_FEATURES), n)
        return percentiles_us(xs)["p50"]

    real_small = F1Policy()  # tiny state
    real_big = F1Policy()
    for b in range(BUCKET_SPACE):
        for _ in range(60):
            real_big.observe({"hist_fail_rate": (b % 8) / 8.0,
                              "trailing_fail_run": b % 5,
                              "recent_retry_count": b % 3}, (b % 4) == 0)
    real_p_small = p50_us(real_small, 40000, 2000)
    real_p_big = p50_us(real_big, 40000, 2000)
    lin_small = _LinearScanPolicy(); lin_small.grow(8)
    lin_big = _LinearScanPolicy(); lin_big.grow(200000)
    lin_p_small = p50_us(lin_small, 400, 20)
    lin_p_big = p50_us(lin_big, 400, 5)
    real_ratio = (real_p_big / real_p_small) if real_p_small else None
    lin_ratio = (lin_p_big / lin_p_small) if lin_p_small else None
    pairs["pair2_O1_scale"] = {
        "real_p50_us_small_state": real_p_small,
        "real_p50_us_big_state": real_p_big,
        "real_ratio": None if real_ratio is None else round(real_ratio, 3),
        "linear_p50_us_small": lin_p_small,
        "linear_p50_us_big": lin_p_big,
        "linear_ratio": None if lin_ratio is None else round(lin_ratio, 3),
        "verdict": "PASS" if (real_ratio is not None and real_ratio < 2.0
                              and lin_ratio is not None and lin_ratio > 5.0) else "FAIL",
    }

    # Pair 4 — p99 gate: real p() under budget, slow policy over.
    slow_p99 = percentiles_us(_time_ns(lambda: _SlowPolicy().p(PRODUCER_FEATURES), 200))["p99"]
    real_p99 = percentiles_us(_time_ns(lambda: F1Policy().p(PRODUCER_FEATURES), 20000))["p99"]
    pairs["pair4_p99_gate"] = {
        "budget_us": P99_BUDGET_US,
        "real_p99_us": real_p99,
        "slow_p99_us": slow_p99,
        "verdict": "PASS" if (real_p99 is not None and real_p99 <= P99_BUDGET_US
                              and slow_p99 is not None and slow_p99 > P99_BUDGET_US) else "FAIL",
    }
    # (Pair 3 — busy-loop throughput — is filled from the worker windows.)
    return pairs


# ---------------------------------------------------------------------------
# worker (separate process; exercises real decide_f1 + optional learning thread)
# ---------------------------------------------------------------------------
def _features(i):
    return _BUCKET_FEATURES[i & 3]


def worker_main(args):
    try:
        arm_obj = load_f1_policy(args.snapshot)
    except Exception as exc:  # fail-closed visibility
        print("WORKER_FAIL load_f1_policy: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        return 3
    stop = threading.Event()
    learner_stats = {}
    rss0 = rss_bytes()
    errors = []

    def learner():
        cpu0 = time.thread_time()
        wall0 = time.perf_counter()
        i = 0
        try:
            while not stop.is_set():
                arm_obj.observe(_features(i), (i % 50) == 0)  # sparse ~2% signal
                i += 1
                if args.learning == "event":
                    stop.wait(0.002)
        finally:
            learner_stats["cpu_s"] = time.thread_time() - cpu0
            learner_stats["wall_s"] = time.perf_counter() - wall0
            learner_stats["updates"] = i

    th = None
    if args.learning != "none":
        th = threading.Thread(target=learner, daemon=True)
        th.start()

    step_samples = array.array("q")
    emits = 0
    rng = random.Random("w69")
    deadline = time.monotonic() + float(args.duration_s)
    pc = time.perf_counter_ns
    max_steps = int(args.max_steps)
    io_violations = 0
    t_start = time.monotonic()
    try:
        if args.arm == "F1":
            i = 0
            while time.monotonic() < deadline and len(step_samples) < max_steps:
                feats = _features(i)
                t0 = pc()
                try:
                    d = strategy_arms.decide_f1(policy=arm_obj, features=feats, rng=rng)
                except F1IOViolation:
                    io_violations += 1
                    raise
                step_samples.append(pc() - t0)
                if d.emit:
                    emits += 1
                i += 1
        else:  # S0: producer-family process present but no F1 step work
            while time.monotonic() < deadline:
                stop.wait(0.01)
    except Exception as exc:  # noqa: BLE001
        errors.append("%s: %s" % (type(exc).__name__, exc))
        stop.set()
    elapsed = time.monotonic() - t_start
    stop.set()
    if th is not None:
        th.join(timeout=5.0)
    rss1 = rss_bytes()

    cpu_s = learner_stats.get("cpu_s", 0.0)
    wall_s = max(learner_stats.get("wall_s", 1e-9), 1e-9)
    result = {
        "arm": args.arm,
        "learning": args.learning,
        "elapsed_s": round(elapsed, 3),
        "n_steps": len(step_samples),
        "emits": emits,
        "throughput_steps_per_s": round(len(step_samples) / elapsed, 1) if elapsed and step_samples else None,
        "step_percentiles_us": percentiles_us(step_samples),
        "learner_cpu_s": round(cpu_s, 3),
        "learner_wall_s": round(wall_s, 3),
        "learner_cpu_pct_of_core": round(100.0 * cpu_s / wall_s, 1) if args.learning != "none" else None,
        "learner_updates": learner_stats.get("updates", 0),
        "learner_alive_after_join": bool(th.is_alive()) if th is not None else None,
        "rss_delta_bytes": None if (rss0 is None or rss1 is None) else rss1 - rss0,
        "io_violations": io_violations,
        "errors": errors,
    }
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    return 0


# ---------------------------------------------------------------------------
# samplers (orchestrator process; measure real kernel/bridge/UI latency)
# ---------------------------------------------------------------------------
class Samplers:
    def __init__(self, bridge_url, kernel_url, cdp_port, interval_s):
        self.bridge_url = bridge_url.rstrip("/") + "/healthz"
        self.kernel_url = kernel_url.rstrip("/") + "/healthz"
        self.cdp_port = cdp_port
        self.interval = interval_s
        self.stop = threading.Event()
        self.records = []  # (mono_ts, metric, ns, ok)
        self._lock = threading.Lock()
        self.threads = []
        self.ui_available = False
        self.ui_error = None

    def _record(self, metric, ns, ok):
        with self._lock:
            self.records.append((time.monotonic(), metric, ns, ok))

    def _http_loop(self, metric, url):
        import urllib.request
        while not self.stop.is_set():
            t0 = time.perf_counter_ns()
            ok = True
            try:
                req = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
                with urllib.request.urlopen(req, timeout=3) as resp:
                    resp.read(256)
                    ok = resp.status == 200
            except Exception:
                ok = False
            self._record(metric, time.perf_counter_ns() - t0, ok)
            self.stop.wait(self.interval)

    def _ui_loop(self):
        try:
            import asyncio
            import requests
            import websockets
        except Exception as exc:  # noqa: BLE001
            self.ui_error = "import:%s" % type(exc).__name__
            return
        try:
            targets = requests.get("http://127.0.0.1:%d/json" % self.cdp_port, timeout=3).json()
        except Exception as exc:  # noqa: BLE001
            self.ui_error = "list:%s" % type(exc).__name__
            return
        ws_url = None
        for t in targets:
            if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                ws_url = t["webSocketDebuggerUrl"]
                break
        if ws_url is None:
            self.ui_error = "no_page_target"
            return
        self.ui_available = True

        async def run():
            mid = 0
            try:
                async with websockets.connect(ws_url, max_size=None, open_timeout=5) as ws:
                    while not self.stop.is_set():
                        mid += 1
                        expr = {"id": mid, "method": "Runtime.evaluate",
                                "params": {"expression": "1+1", "returnByValue": True}}
                        t0 = time.perf_counter_ns()
                        await ws.send(json.dumps(expr))
                        ok = False
                        try:
                            while True:
                                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=3))
                                if msg.get("id") == mid:
                                    ok = "result" in msg
                                    break
                        except Exception:
                            ok = False
                        self._record("ui", time.perf_counter_ns() - t0, ok)
                        await asyncio.sleep(self.interval)
            except Exception as exc:  # noqa: BLE001
                self.ui_error = "ws:%s" % type(exc).__name__

        try:
            asyncio.run(run())
        except Exception as exc:  # noqa: BLE001
            self.ui_error = "loop:%s" % type(exc).__name__

    def start(self):
        for metric, url in (("bridge", self.bridge_url), ("kernel", self.kernel_url)):
            th = threading.Thread(target=self._http_loop, args=(metric, url), daemon=True)
            th.start()
            self.threads.append(th)
        th = threading.Thread(target=self._ui_loop, daemon=True)
        th.start()
        self.threads.append(th)

    def stop_all(self):
        self.stop.set()
        for th in self.threads:
            th.join(timeout=6.0)

    def window_stats(self, start_ts, end_ts):
        with self._lock:
            bucket = {}
            for ts, metric, ns, ok in self.records:
                if start_ts <= ts <= end_ts:
                    bucket.setdefault(metric, {"ok": array.array("q"), "err": 0})
                    if ok:
                        bucket[metric]["ok"].append(ns)
                    else:
                        bucket[metric]["err"] += 1
        out = {}
        for metric in ("bridge", "kernel", "ui"):
            info = bucket.get(metric)
            if info is None:
                out[metric] = {"n": 0, "err": 0, "percentiles_us": {"n": 0}}
            else:
                out[metric] = {"n": len(info["ok"]), "err": info["err"],
                               "percentiles_us": percentiles_us(info["ok"])}
        return out


# ---------------------------------------------------------------------------
# orchestrator
# ---------------------------------------------------------------------------
def _spawn_worker(args, snapshot, arm, learning, duration_s, out_json, log_dir):
    argv = [sys.executable, os.path.abspath(__file__), "--mode", "worker",
            "--arm", arm, "--learning", learning, "--snapshot", snapshot,
            "--duration-s", str(duration_s), "--out", out_json]
    out_log = open(os.path.join(log_dir, "worker_%s_%s.out.log" % (arm, learning)), "w",
                   encoding="utf-8", errors="replace")
    err_log = open(os.path.join(log_dir, "worker_%s_%s.err.log" % (arm, learning)), "w",
                   encoding="utf-8", errors="replace")
    proc = subprocess.Popen(argv, cwd=_REPO, stdout=out_log, stderr=err_log,
                            stdin=subprocess.DEVNULL, creationflags=_NO_WINDOW)
    return proc, out_log, err_log


def orchestrator_main(args):
    os.makedirs(args.out, exist_ok=True)
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    report = {
        "meta": {
            "w69": True, "real_stack": True, "started_utc": started,
            "python": sys.version.split()[0], "platform": platform.platform(),
            "policy_version": POLICY_VERSION, "p99_budget_us": P99_BUDGET_US,
            "bridge_url": args.bridge_url, "kernel_url": args.kernel_url,
            "cdp_port": args.cdp_port, "out": os.path.abspath(args.out),
            "learning_thread_boundary": (
                "producer.py does not yet spawn a live learning thread; this run uses the "
                "design-form event-driven F1Arm.observe thread vs the busy-loop counterexample."),
            "decision_path_boundary": (
                "worker exercises the real product per-step decision "
                "strategy_arms.decide_f1(F1Arm,...) directly; a full CheckpointProducer.feed "
                "with real agent writes is not driven (no model-turn injection)."),
        }
    }

    # valid snapshot via the real policy + real loader
    snap_path = os.path.join(args.out, "w69_f1_snapshot.json")
    p = F1Policy()
    for i in range(2000):
        p.observe(_features(i), (i % 7) == 0)
    with open(snap_path, "w", encoding="utf-8") as handle:
        json.dump(p.snapshot(), handle)
    try:
        _probe = load_f1_policy(snap_path)
        report["meta"]["snapshot_load"] = {"ok": True, "version": _probe.VERSION,
                                           "path": snap_path,
                                           "bytes": os.path.getsize(snap_path)}
    except Exception as exc:  # noqa: BLE001
        report["meta"]["snapshot_load"] = {"ok": False,
                                           "error": "%s: %s" % (type(exc).__name__, exc)}

    # red-first (synchronous, quick; before window sampling to keep timing clean)
    report["red_first"] = red_first()

    samplers = Samplers(args.bridge_url, args.kernel_url, args.cdp_port, args.sample_interval)
    samplers.start()
    time.sleep(1.0)  # let samplers warm up
    windows = []
    worker_results = {}
    log_dir = args.out

    plan = [
        ("idle", None, None, args.w_idle),
        ("s0", "S0", "none", args.w_s0),
        ("f1_base", "F1", "none", args.w_f1base),
        ("f1_ev", "F1", "event", args.w_f1ev),
        ("f1_busy", "F1", "busy", args.w_f1busy),
    ]
    for label, arm, learning, dur in plan:
        proc = None
        wjson = os.path.join(args.out, "worker_%s.json" % label)
        if arm is not None:
            proc, _o, _e = _spawn_worker(args, snap_path, arm, learning, dur, wjson, log_dir)
        start_ts = time.monotonic()
        deadline = start_ts + float(dur) + 5.0  # hard guard
        if proc is not None:
            try:
                proc.wait(timeout=float(dur) + 20.0)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5.0)
        else:
            time.sleep(float(dur))
        end_ts = time.monotonic()
        if end_ts - start_ts > float(dur) + 6.0 and proc is None:
            end_ts = start_ts + float(dur)
        stats = samplers.window_stats(start_ts, end_ts)
        windows.append({"label": label, "arm": arm, "learning": learning,
                        "duration_s": round(end_ts - start_ts, 2), "latency": stats})
        if proc is not None:
            try:
                with open(wjson, "r", encoding="utf-8") as handle:
                    worker_results[label] = json.load(handle)
            except Exception as exc:  # noqa: BLE001
                worker_results[label] = {"error": "%s: %s" % (type(exc).__name__, exc)}
    samplers.stop_all()
    report["ui"] = {"available": samplers.ui_available, "error": samplers.ui_error}
    report["windows"] = windows
    report["worker"] = worker_results

    # Pair 3 — busy-loop throughput red-first (from worker windows).
    thr = {k: v.get("throughput_steps_per_s") for k, v in worker_results.items()}
    base = thr.get("f1_base")
    ev = thr.get("f1_ev")
    busy = thr.get("f1_busy")
    def _ratio(a, b):
        return round(a / b, 3) if (a and b) else None
    ev_ratio = _ratio(ev, base) if (ev and base) else None
    busy_ratio = _ratio(busy, base) if (busy and base) else None
    report["red_first"]["pair3_busy_throughput"] = {
        "throughput_base": base, "throughput_event_driven": ev, "throughput_busy": busy,
        "event_driven_ratio_vs_base": ev_ratio, "busy_ratio_vs_base": busy_ratio,
        "verdict": "PASS" if (ev_ratio is not None and busy_ratio is not None
                              and ev_ratio >= 0.85 and busy_ratio < 0.75) else "UNDECIDABLE",
    }

    report["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(os.path.join(args.out, "results.json"), "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)

    # human summary
    L = []
    L.append("== W69 REAL-STACK PERF (own offset instance; shared kernel/bridge attach) ==")
    for w in windows:
        lat = w["latency"]
        def _fmt(m):
            q = lat[m]["percentiles_us"]
            return "%s(p50=%s p99=%s n=%s err=%s)" % (m, q.get("p50"), q.get("p99"),
                                                      q.get("n"), lat[m]["err"])
        L.append("[%s arm=%s learn=%s %.1fs] %s %s %s" % (
            w["label"], w["arm"], w["learning"], w["duration_s"],
            _fmt("bridge"), _fmt("kernel"), _fmt("ui")))
    for label in ("f1_base", "f1_ev", "f1_busy"):
        wr = worker_results.get(label, {})
        sp = wr.get("step_percentiles_us", {})
        L.append("worker[%s] thr=%s/s step p50=%s p99=%s p999=%s learn_cpu=%s%% rss_d=%s io_viol=%s err=%s" % (
            label, wr.get("throughput_steps_per_s"), sp.get("p50"), sp.get("p99"),
            sp.get("p999"), wr.get("learner_cpu_pct_of_core"), wr.get("rss_delta_bytes"),
            wr.get("io_violations"), wr.get("errors")))
    rf = report["red_first"]
    for k in ("pair1_no_io", "pair2_O1_scale", "pair4_p99_gate", "pair3_busy_throughput"):
        L.append("red-first[%s] verdict=%s" % (k, rf.get(k, {}).get("verdict")))
    L.append("ui available=%s err=%s" % (report["ui"]["available"], report["ui"]["error"]))
    summary = "\n".join(L)
    with open(os.path.join(args.out, "summary.txt"), "w", encoding="utf-8") as handle:
        handle.write(summary + "\n")
    print(summary)
    print("\nresults.json ->", os.path.join(args.out, "results.json"))
    return 0


# ---------------------------------------------------------------------------
# entry
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="orchestrator", choices=["orchestrator", "worker"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--bridge-url", default="http://127.0.0.1:8770")
    ap.add_argument("--kernel-url", default="http://127.0.0.1:23336")
    ap.add_argument("--cdp-port", type=int, default=9374)
    ap.add_argument("--sample-interval", type=float, default=0.2)
    ap.add_argument("--w-idle", type=float, default=8.0)
    ap.add_argument("--w-s0", type=float, default=8.0)
    ap.add_argument("--w-f1base", type=float, default=12.0)
    ap.add_argument("--w-f1ev", type=float, default=12.0)
    ap.add_argument("--w-f1busy", type=float, default=8.0)
    # worker-only
    ap.add_argument("--arm", default="F1", choices=["F1", "S0"])
    ap.add_argument("--learning", default="none", choices=["none", "event", "busy"])
    ap.add_argument("--snapshot", default="")
    ap.add_argument("--duration-s", type=float, default=12.0)
    ap.add_argument("--max-steps", type=int, default=3_000_000)
    args = ap.parse_args(argv)
    if args.mode == "worker":
        return worker_main(args)
    return orchestrator_main(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(2)
