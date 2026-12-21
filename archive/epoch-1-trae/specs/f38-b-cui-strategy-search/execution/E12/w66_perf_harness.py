# -*- coding: utf-8 -*-
"""W66 · F1 (ℱ₁(q)) performance & independence harness (model-level, no real stack).

Proves two things (handnote §124-§125):

  1. Each kernel-step decision is **O(1) and IO-free** — microbenchmark of
     ``F1Policy.p()`` (p50/p99/p999 µs, memory, throughput @1e5) with a hard
     ``p99 <= 100 µs`` gate, plus a static source scan and a runtime tripwire
     (open/read/write/network/sqlite) that makes IO inside ``p()`` raise.
  2. The **learning thread does not affect kernel/bridge/UI** — controlled mock
     replay: a kernel step loop measured with NO learning thread vs a *realistic
     event-driven* learning thread vs an *adversarial busy-loop* learning thread.
     No shared kernel/bridge/Cherry is started; ports are not touched.  The
     real-stack claim is therefore explicitly marked 未在真实栈验证.

It also quantifies **sparsity**: per-kernel-step roll hit rate and actual
points/step (probabilistic + modelled fixed-point cadence), for several signal
arrival rates, with a cold-start boundary.

Nothing here writes outside the caller-supplied ``--out`` run directory.  It
does not import the producer, does not open sockets except through the tripwire
(which patches and restores them), and does not spawn child processes.

Usage::

    python w66_perf_harness.py --out <run-dir>
"""

from __future__ import annotations

import argparse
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
import sys
import threading
import time
import traceback

# Module root (…/modules/模块14_崔判官系统) must be importable.
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", "..", "..", "..", ".."))
_MODULE_ROOT = os.path.join(_REPO, "modules", "模块14_崔判官系统")
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from cui.f1.policy import F1Policy, VERSION as POLICY_VERSION  # noqa: E402
from cui.f1.features import BUCKET_SPACE  # noqa: E402
from cui.f1_strategy import F1Arm, F1IOViolation  # noqa: E402
from cui import strategy_arms  # noqa: E402

# ---------------------------------------------------------------------------
# feature fixtures
# ---------------------------------------------------------------------------
# Policy-native bucket features (what the W63 estimator was designed against).
NATIVE_FEATURES = {"hist_fail_rate": 0.5, "trailing_fail_run": 1, "recent_retry_count": 0}
# Producer's actual t-visible feature vector (W64 producer._f1_features).
PRODUCER_FEATURES = {
    "tool_events_since_cp": 3,
    "bytes_since_cp": 4096,
    "step_counter": 7,
    "turn_counter": 2,
    "added_bytes": 128,
}

_BUCKET_FEATURES = (
    {"hist_fail_rate": 0.05, "trailing_fail_run": 0, "recent_retry_count": 0},
    {"hist_fail_rate": 0.20, "trailing_fail_run": 1, "recent_retry_count": 0},
    {"hist_fail_rate": 0.45, "trailing_fail_run": 2, "recent_retry_count": 1},
    {"hist_fail_rate": 0.80, "trailing_fail_run": 4, "recent_retry_count": 2},
)

P99_BUDGET_US = 100.0


# ---------------------------------------------------------------------------
# utilities
# ---------------------------------------------------------------------------
def percentiles_us(samples_ns):
    if not samples_ns:
        return {"p50": None, "p99": None, "p999": None, "max": None, "n": 0}
    xs = sorted(samples_ns)
    n = len(xs)

    def _pct(p):
        # nearest-rank
        idx = min(n - 1, max(0, int(round((p / 100.0) * n)) - 1))
        return xs[idx] / 1000.0

    return {
        "p50": round(_pct(50), 3),
        "p99": round(_pct(99), 3),
        "p999": round(_pct(99.9), 3),
        "max": round(xs[-1] / 1000.0, 3),
        "n": n,
        "mean": round((sum(xs) / n) / 1000.0, 3),
    }


def rss_bytes():
    try:
        import psutil  # type: ignore

        return int(psutil.Process().memory_info().rss)
    except Exception:
        pass
    try:
        import ctypes

        class _PMC(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        pmc = _PMC()
        pmc.cb = ctypes.sizeof(_PMC)
        ctypes.windll.psapi.GetProcessMemoryInfo(
            ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb
        )
        return int(pmc.WorkingSetSize)
    except Exception:
        return None


class IOAttempt(AssertionError):
    """Raised by the tripwire when IO is attempted inside a guarded window."""


class IOTripwire:
    """Thread-local tripwire over open/read/write/network/sqlite.

    Only raises on the thread whose ``active`` context is open, so a separate
    learning thread doing legitimate IO is unaffected.  Always restores the
    originals on ``uninstall``.
    """

    def __init__(self):
        self.events = []
        self._active = threading.local()
        self._patches = []

    def _wrap(self, name, fn):
        def wrapper(*args, **kwargs):
            if getattr(self._active, "on", False):
                self.events.append(name)
                raise IOAttempt("IO attempted inside guarded p(): %s" % name)
            return fn(*args, **kwargs)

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
        # socket.socket.connect is a method on a builtin type.
        try:
            orig_connect = socket.socket.connect
            self._patches.append((socket.socket, "connect", orig_connect))

            def _connect(sock, address, _orig=orig_connect):
                if getattr(self._active, "on", False):
                    self.events.append("socket.socket.connect")
                    raise IOAttempt("IO attempted inside guarded p(): socket.socket.connect")
                return _orig(sock, address)

            socket.socket.connect = _connect
        except Exception:
            pass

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


# ---------------------------------------------------------------------------
# §1 microbenchmark
# ---------------------------------------------------------------------------
def _time_calls(fn, n):
    samples = [0] * n
    pc = time.perf_counter_ns
    for i in range(n):
        t0 = pc()
        fn()
        samples[i] = pc() - t0
    return samples


def bench_p(policy, features, *, n=100_000, repeats=3, warmup=5_000):
    for _ in range(warmup):
        policy.p(features)
    per_repeat = []
    t_start = time.perf_counter()
    all_samples = []
    for _ in range(repeats):
        samples = _time_calls(lambda: policy.p(features), n)
        all_samples.extend(samples)
        per_repeat.append(percentiles_us(samples))
    elapsed = time.perf_counter() - t_start
    total = n * repeats
    return {
        "features": "native" if features is NATIVE_FEATURES else "producer",
        "n": total,
        "repeats": repeats,
        "percentiles_us": percentiles_us(all_samples),
        "per_repeat": per_repeat,
        "throughput_calls_per_s": round(total / elapsed, 1) if elapsed else None,
        "elapsed_s": round(elapsed, 3),
    }


def bench_arm(policy, features, *, n=100_000, warmup=5_000):
    arm = F1Arm(policy)
    for _ in range(warmup):
        arm.p(features)
    t0 = time.perf_counter()
    samples = _time_calls(lambda: arm.p(features), n)
    elapsed = time.perf_counter() - t0
    return {
        "features": "native" if features is NATIVE_FEATURES else "producer",
        "n": n,
        "percentiles_us": percentiles_us(samples),
        "throughput_calls_per_s": round(n / elapsed, 1) if elapsed else None,
        "elapsed_s": round(elapsed, 3),
    }


def memory_footprint():
    import tracemalloc

    base = rss_bytes()
    tracemalloc.start()
    snap0 = tracemalloc.take_snapshot()
    n_before = len(snap0.statistics("lineno"))
    # A realistic-ish loaded policy: learn across all 32 buckets.
    policy = F1Policy()
    for i in range(2000):
        policy.observe(_BUCKET_FEATURES[i % len(_BUCKET_FEATURES)], i % 7 == 0)
    snap = policy.snapshot()
    tracemalloc.stop()
    after = rss_bytes()
    # A synthetic snapshot with many populated buckets to bound snapshot memory.
    big = F1Policy()
    for b in range(32):
        for _ in range(50):
            big.observe({"hist_fail_rate": b / 32.0, "trailing_fail_run": b % 5,
                         "recent_retry_count": b % 3}, (b % 4) == 0)
    big_snap = big.snapshot()
    snap_bytes = len(json.dumps(big_snap))
    return {
        "policy_version": POLICY_VERSION,
        "n_buckets_learned": policy.n_buckets(),
        "n_buckets_full_space": BUCKET_SPACE,
        "rss_before_bytes": base,
        "rss_after_bytes": after,
        "rss_delta_bytes": None if (base is None or after is None) else after - base,
        "snapshot_json_bytes_32bucket": snap_bytes,
        "snapshot_keys": sorted(snap.keys()),
    }


# ---------------------------------------------------------------------------
# §2 no-IO proof
# ---------------------------------------------------------------------------
_STATIC_FORBIDDEN = ("open(", "socket", "sqlite3", "os.read", "os.write", "requests", "urllib")


def static_scan():
    sources = {}
    for rel in ("cui/f1/policy.py", "cui/f1/beta_bernoulli.py", "cui/f1/features.py"):
        path = os.path.join(_MODULE_ROOT, rel.replace("/", os.sep))
        with open(path, "r", encoding="utf-8") as handle:
            src = handle.read()
        hits = []
        for line_no, line in enumerate(src.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            for token in _STATIC_FORBIDDEN:
                if token in line:
                    hits.append({"line": line_no, "token": token, "text": stripped[:120]})
        sources[rel] = {"hits": hits, "clean": len(hits) == 0}
    return sources


def runtime_no_io(policy, features):
    tripwire = IOTripwire()
    tripwire.install()
    try:
        with tripwire.active():
            for _ in range(100_000):
                policy.p(features)
        # Snapshot the GREEN-only event count *before* the RED probe adds one.
        green_events = len(tripwire.events)
        # RED: a policy that does IO inside p() must be caught by the same wire.
        class _IOLeakPolicy:
            VERSION = "io-leak/0"

            def p(self, feats):
                with builtins.open(os.devnull, "r", encoding="utf-8"):
                    pass
                return 0.5

        red_raised = False
        red_evidence = []
        before_red = len(tripwire.events)
        try:
            with tripwire.active():
                _IOLeakPolicy().p(features)
        except IOAttempt:
            red_raised = True
        red_evidence = list(tripwire.events[before_red:])
        return {
            "green_calls": 100_000,
            "green_events": green_events,
            "green_clean": green_events == 0,
            "red_io_leak_raised": red_raised,
            "red_evidence": red_evidence,
        }
    finally:
        tripwire.uninstall()


# ---------------------------------------------------------------------------
# §3 learning-thread independence (controlled mock replay)
# ---------------------------------------------------------------------------
def _step_loop(policy, n, stop_event=None):
    rng = random.Random("w66-kernel")
    feats_cycle = list(_BUCKET_FEATURES)
    samples = [0] * n
    pc = time.perf_counter_ns
    emits = 0
    for i in range(n):
        feats = feats_cycle[i & 3]
        t0 = pc()
        decision = strategy_arms.decide_f1(policy=policy, features=feats, rng=rng)
        samples[i] = pc() - t0
        if decision.emit:
            emits += 1
    return samples, emits


def _learning_worker(policy, stop_event, stats, adversarial):
    """Event-driven (realistic) or busy-loop (adversarial) learning thread."""
    feats_cycle = list(_BUCKET_FEATURES)
    cpu0 = time.thread_time()
    wall0 = time.perf_counter()
    updates = 0
    i = 0
    try:
        while not stop_event.is_set():
            f = feats_cycle[i & 3]
            policy.observe(f, (i % 50) == 0)  # ~2% signal arrival
            updates += 1
            i += 1
            if not adversarial:
                # realistic: signals arrive sparsely -> mostly sleeping (no GIL hog)
                stop_event.wait(0.002)
    finally:
        stats["cpu_s"] = time.thread_time() - cpu0
        stats["wall_s"] = time.perf_counter() - wall0
        stats["updates"] = updates


def learning_thread_contrast(n=60_000):
    results = {}

    # baseline: no learning thread
    policy0 = F1Policy()
    base_samples, base_emits = _step_loop(policy0, n)
    results["baseline"] = {
        "percentiles_us": percentiles_us(base_samples),
        "throughput_steps_per_s": round(n / (sum(base_samples) / 1e9), 1)
        if sum(base_samples)
        else None,
        "emits": base_emits,
    }

    def _run_with_thread(adversarial, label):
        policy = F1Policy()
        stop = threading.Event()
        stats = {}
        rss0 = rss_bytes()
        th = threading.Thread(
            target=_learning_worker, args=(policy, stop, stats, adversarial), daemon=True
        )
        th.start()
        try:
            samples, emits = _step_loop(policy, n, stop)
        finally:
            stop.set()
            th.join(timeout=5.0)
        rss1 = rss_bytes()
        cpu = stats.get("cpu_s", 0.0)
        wall = max(stats.get("wall_s", 1e-9), 1e-9)
        pct = percentiles_us(samples)
        base_p99 = results["baseline"]["percentiles_us"]["p99"]
        return {
            "label": label,
            "percentiles_us": pct,
            "throughput_steps_per_s": round(n / (sum(samples) / 1e9), 1) if sum(samples) else None,
            "emits": emits,
            "learner_cpu_s": round(cpu, 3),
            "learner_wall_s": round(wall, 3),
            "learner_cpu_pct_of_core": round(100.0 * cpu / wall, 1),
            "learner_updates": stats.get("updates", 0),
            "rss_delta_bytes": None if (rss0 is None or rss1 is None) else rss1 - rss0,
            "main_p99_inflation_vs_baseline": (
                None if not base_p99 else round(pct["p99"] / base_p99, 3)
            ),
            "thread_alive_after_join": th.is_alive(),
        }

    results["realistic_event_driven"] = _run_with_thread(False, "realistic")


    # Adversarial busy-loop may inflate the main thread a lot (GIL). Keep it short
    # but bounded, and record honestly.
    results["adversarial_busy_loop"] = _run_with_thread(True, "adversarial")
    return results


# ---------------------------------------------------------------------------
# §4 sparsity
# ---------------------------------------------------------------------------
def sparsity(rates=(0.02, 0.05, 0.10, 0.25), learn_n=20_000, roll_n=20_000,
             fixed_period=100, seed=1234):
    out = {"cold_start": None, "per_rate": [], "fixed_period_steps": fixed_period}
    fresh = F1Policy()
    out["cold_start"] = {
        "p": round(fresh.p(NATIVE_FEATURES), 4),
        "note": "uniform prior Beta(1,1) -> p=0.5; cold start is NOT sparse (boundary)",
    }
    for r in rates:
        rng = random.Random("%s:%s" % (seed, r))
        policy = F1Policy()
        for i in range(learn_n):
            feats = _BUCKET_FEATURES[i & 3]
            policy.observe(feats, rng.random() < r)
        rng2 = random.Random("roll:%s" % r)
        emits = 0
        p_sum = 0.0
        for i in range(roll_n):
            feats = _BUCKET_FEATURES[i & 3]
            decision = strategy_arms.decide_f1(policy=policy, features=feats, rng=rng2)
            p_sum += decision.propensity
            if decision.emit:
                emits += 1
        fixed_points = roll_n // fixed_period
        total_points = emits + fixed_points
        out["per_rate"].append({
            "signal_arrival_rate": r,
            "mean_propensity_p": round(p_sum / roll_n, 4),
            "empirical_hit_rate": round(emits / roll_n, 4),
            "calibration_abs_err": round(abs(emits / roll_n - p_sum / roll_n), 4),
            "density_probabilistic": round(emits / roll_n, 4),
            "fixed_points": fixed_points,
            "points_per_step_incl_fixed": round(total_points / roll_n, 4),
            "roll_n": roll_n,
        })
    return out


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, help="run-scoped evidence directory")
    args = parser.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)

    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    report = {
        "meta": {
            "w66": True,
            "started_utc": started,
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "policy_version": POLICY_VERSION,
            "p99_budget_us": P99_BUDGET_US,
            "real_stack": False,
            "real_stack_note": "未在真实栈验证：未起核/桥/Cherry，未起端口；对照为受控 mock 回放",
        }
    }

    # §1
    policy = F1Policy()
    report["microbench"] = {
        "policy_p_native": bench_p(policy, NATIVE_FEATURES),
        "policy_p_producer_features": bench_p(policy, PRODUCER_FEATURES),
        "arm_p_native": bench_arm(policy, NATIVE_FEATURES),
        "arm_p_producer_features": bench_arm(policy, PRODUCER_FEATURES),
        "memory": memory_footprint(),
    }
    p99_native = report["microbench"]["policy_p_native"]["percentiles_us"]["p99"]
    p99_arm = report["microbench"]["arm_p_native"]["percentiles_us"]["p99"]
    report["microbench"]["p99_gate"] = {
        "budget_us": P99_BUDGET_US,
        "policy_p_p99_us": p99_native,
        "arm_p_p99_us": p99_arm,
        "policy_p_pass": p99_native is not None and p99_native <= P99_BUDGET_US,
        "arm_p_pass": p99_arm is not None and p99_arm <= P99_BUDGET_US,
    }

    # §2
    report["no_io"] = {
        "static_scan": static_scan(),
        "runtime": runtime_no_io(F1Policy(), NATIVE_FEATURES),
    }

    # §3
    report["learning_thread"] = learning_thread_contrast()

    # §4
    report["sparsity"] = sparsity()

    # §5 (boundaries are written by the .md; keep machine facts here)
    report["notes"] = {
        "producer_feature_mismatch": (
            "producer._f1_features emits tool_events_since_cp/bytes_since_cp/step_counter/"
            "turn_counter/added_bytes, but F1Policy bucket_key_str reads "
            "hist_fail_rate/trailing_fail_run/recent_retry_count -> all default to 0 -> every "
            "production step maps to bucket '0|0|0' (single-bucket). Impact: sparsity degenerates "
            "to global mean; flagged as W64 integration gap, not fixed here (write-scope)."
        ),
        "learning_thread_is_model": (
            "No live learning thread is wired in producer.py yet; observe() is the learning path. "
            "Contrast uses a modelled background thread (realistic event-driven vs adversarial busy)."
        ),
    }
    report["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    out_json = os.path.join(args.out, "results.json")
    with open(out_json, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)

    # Human-readable summary
    lines = []
    m = report["microbench"]
    lines.append("== W66 PERF (mock replay; real stack NOT verified) ==")
    lines.append("policy.p native   p50=%s p99=%s p999=%s us  thr=%s/s" % (
        m["policy_p_native"]["percentiles_us"]["p50"],
        m["policy_p_native"]["percentiles_us"]["p99"],
        m["policy_p_native"]["percentiles_us"]["p999"],
        m["policy_p_native"]["throughput_calls_per_s"]))
    lines.append("policy.p producer p50=%s p99=%s p999=%s us  thr=%s/s" % (
        m["policy_p_producer_features"]["percentiles_us"]["p50"],
        m["policy_p_producer_features"]["percentiles_us"]["p99"],
        m["policy_p_producer_features"]["percentiles_us"]["p999"],
        m["policy_p_producer_features"]["throughput_calls_per_s"]))
    lines.append("arm.p    native   p50=%s p99=%s p999=%s us  thr=%s/s" % (
        m["arm_p_native"]["percentiles_us"]["p50"],
        m["arm_p_native"]["percentiles_us"]["p99"],
        m["arm_p_native"]["percentiles_us"]["p999"],
        m["arm_p_native"]["throughput_calls_per_s"]))
    g = m["p99_gate"]
    lines.append("P99 GATE <=%sus: policy=%s(%s) arm=%s(%s)" % (
        g["budget_us"], g["policy_p_p99_us"], g["policy_p_pass"],
        g["arm_p_p99_us"], g["arm_p_pass"]))
    mem = m["memory"]
    lines.append("memory: rss_delta=%s bytes snap32=%s bytes" % (
        mem["rss_delta_bytes"], mem["snapshot_json_bytes_32bucket"]))
    ni = report["no_io"]
    static_clean = all(v["clean"] for v in ni["static_scan"].values())
    rt = ni["runtime"]
    lines.append("no-IO: static_clean=%s runtime_green_events=%s red_raised=%s" % (
        static_clean, rt["green_events"], rt["red_io_leak_raised"]))
    lt = report["learning_thread"]
    lines.append("learning-thread p99: base=%s realistic=%s(x%s) adversarial=%s(x%s)" % (
        lt["baseline"]["percentiles_us"]["p99"],
        lt["realistic_event_driven"]["percentiles_us"]["p99"],
        lt["realistic_event_driven"]["main_p99_inflation_vs_baseline"],
        lt["adversarial_busy_loop"]["percentiles_us"]["p99"],
        lt["adversarial_busy_loop"]["main_p99_inflation_vs_baseline"]))
    lines.append("learning-thread cpu%%: realistic=%s adversarial=%s" % (
        lt["realistic_event_driven"]["learner_cpu_pct_of_core"],
        lt["adversarial_busy_loop"]["learner_cpu_pct_of_core"]))
    sp = report["sparsity"]
    lines.append("cold-start p=%s (not sparse)" % sp["cold_start"]["p"])
    for row in sp["per_rate"]:
        lines.append("  rate=%s p=%s hit=%s density=%s points/step(incl fixed)=%s" % (
            row["signal_arrival_rate"], row["mean_propensity_p"], row["empirical_hit_rate"],
            row["density_probabilistic"], row["points_per_step_incl_fixed"]))
    summary = "\n".join(lines)
    with open(os.path.join(args.out, "summary.txt"), "w", encoding="utf-8") as handle:
        handle.write(summary + "\n")
    print(summary)
    print("\nresults.json ->", out_json)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(2)
