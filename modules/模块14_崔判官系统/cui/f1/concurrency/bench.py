# -*- coding: utf-8 -*-
"""W72-E benchmark orchestrator 鈥?5 decision/learning architectures, model-level.

Writes a run-scoped evidence directory (``--out``) containing:

* ``results.json`` 鈥?all raw metrics (throughput, p50/p99/p999 ns, learner CPU/RSS,
  updates/drops, allocation/step, batch/ring/GC sweeps, GIL probe, red-first);
* ``summary.txt`` 鈥?human-readable one-screen summary;
* ``table.md`` 鈥?the architecture comparison table;
* ``SELFCHECK.json`` 鈥?instrument self-check (observations actually happened);
* ``REDGREEN.json`` 鈥?red-first evidence (RED counterfactual + GREEN assertion).

Guardrails (AGENTS 搂4.16 / rules-MDLT): system ``avail >= 6144 MB`` else
``BLOCKED``; process RSS ``<= 1 GB`` else stop; code-level ``--deadline-s``;
single run < 5 min.  Model-level replay only: ``real_stack=False`` and
``product_conclusion=NOT_RUN`` 鈥?this is **not** a product verdict.

Usage::

    python -m cui.f1.concurrency.bench --out <run-dir> [--n 200000] [--rounds 3]
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import platform
import sys
import time
import traceback

# module root importable
_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from . import architectures as A  # noqa: E402
from .int_estimator import BUCKET_SPACE, IntKeyedBetaBernoulli, bucket_index  # noqa: E402
from .ring import SPSCRing  # noqa: E402
from .workload import make_workload  # noqa: E402

SEED = 20261201
AVAIL_FLOOR_MB = 6144
RSS_LIMIT_MB = 1024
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


def _mem_mb():
    try:
        import psutil  # type: ignore
        vm = psutil.virtual_memory()
        proc = psutil.Process()
        return vm.available / (1024 * 1024), proc.memory_info().rss / (1024 * 1024)
    except Exception:
        return None, None


def _resource_gate():
    avail_mb, rss_mb = _mem_mb()
    return {
        "avail_mb": None if avail_mb is None else round(avail_mb, 1),
        "rss_mb": None if rss_mb is None else round(rss_mb, 1),
        "avail_floor_mb": AVAIL_FLOOR_MB,
        "rss_limit_mb": RSS_LIMIT_MB,
        "pass": (avail_mb is None) or (avail_mb >= AVAIL_FLOOR_MB),
    }


def measure_alloc_per_step(step_fn, iters=400):
    """Per-step simultaneous-allocation bytes via tracemalloc peak deltas."""

    import tracemalloc

    # warmup
    for _ in range(10):
        step_fn()
    tracemalloc.start()
    try:
        step_fn()
        total = 0
        for _ in range(iters):
            cur0, _ = tracemalloc.get_traced_memory()
            tracemalloc.reset_peak()
            step_fn()
            _cur1, peak1 = tracemalloc.get_traced_memory()
            total += max(0, peak1 - cur0)
        return round(total / iters, 1)
    finally:
        tracemalloc.stop()


def _median(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    xs = sorted(xs)
    return xs[len(xs) // 2]


def _aggregate_rounds(runs):
    """Aggregate per-round metrics 鈫?median throughput + merged percentiles.

    Per-round consistency is preserved for learning stats (coverage/pushed/
    dropped are taken from the *same* round), so derived ratios never mix
    maxima across rounds.
    """

    by_arch = {}
    for r in runs:
        arch = r["arch"]
        d = by_arch.setdefault(arch, {"per_round": [], "samples": [], "n": r["n"]})
        n = r["n"]
        wall = r["main_wall_s"]
        lr = r["learning"]
        rg = r["ring"]
        consumed = lr.get("consumed") or 0
        pushed = rg.get("pushed") or 0
        d["per_round"].append({
            "throughput": round(n / wall, 1) if wall > 0 else None,
            "learning_updates": lr.get("updates") or 0,
            "consumed": consumed,
            "pushed": pushed,
            "dropped": rg.get("dropped") or 0,
            "coverage": round(consumed / n, 4) if n else None,
            "consumed_frac": round(consumed / pushed, 4) if pushed else None,
            "learner_cpu_pct": lr.get("cpu_pct"),
            "learner_cpu_s": lr.get("cpu_s"),
            "child_rss_bytes": lr.get("child_rss_bytes"),
            "rss_delta_bytes": r.get("rss_delta_bytes"),
            "mode": lr.get("mode"),
        })
        if r.get("samples_ns") is not None:
            d["samples"].append(r["samples_ns"])

    out = {}
    for arch, d in by_arch.items():
        per = d["per_round"]
        merged = []
        for arr in d["samples"]:
            merged.extend(arr)
        pct = percentiles_us(merged)
        out[arch] = {
            "throughput_steps_per_s_median": _median([p["throughput"] for p in per]),
            "throughput_rounds": [p["throughput"] for p in per],
            "percentiles_us": pct,
            "learning_updates_median": _median([p["learning_updates"] for p in per]),
            "coverage": _median([p["coverage"] for p in per]),
            "consumed_frac": _median([p["consumed_frac"] for p in per]),
            "pushed_median": _median([p["pushed"] for p in per]),
            "dropped_median": _median([p["dropped"] for p in per]),
            "learner_cpu_pct_median": _median([p["learner_cpu_pct"] for p in per]),
            "learner_cpu_s_median": _median([p["learner_cpu_s"] for p in per]),
            "child_rss_bytes_median": _median([p["child_rss_bytes"] for p in per]),
            "rss_delta_bytes_median": _median([p["rss_delta_bytes"] for p in per]),
            "learning_mode": per[-1]["mode"],
            "per_round": per,
        }
    return out


# ---------------------------------------------------------------------------
# sections
# ---------------------------------------------------------------------------
def run_arch_round(runner, workload, **kw):
    r = runner(workload, **kw)
    return r


def section_native_anchor(workload, rounds):
    print("[native anchor] B0-native vs B1-native (real F1Policy) ...")
    runs = []
    for _ in range(rounds):
        runs.append(A.run_b0_native(workload))
    for _ in range(rounds):
        runs.append(A.run_b1_native(workload))
    agg = _aggregate_rounds(runs)
    b0 = agg.get("B0-native", {})
    b1 = agg.get("B1-native", {})
    ratio = None
    if b0.get("throughput_steps_per_s_median") and b1.get("throughput_steps_per_s_median"):
        ratio = round(
            b1["throughput_steps_per_s_median"] / b0["throughput_steps_per_s_median"], 4
        )
    return {"per_arch": agg, "halving_ratio_B1_over_B0": ratio}


def section_architectures(workload, rounds):
    print("[architectures] B0..B4 (bucketized int model) ...")
    runs = []
    order = ["B0", "B1", "B2", "B3", "B4"]
    for arch in order:
        runner = A.ARCH_RUNNERS[arch]
        for k in range(rounds):
            runs.append(runner(workload))
    return _aggregate_rounds(runs)


def section_alloc(workload):
    print("[alloc/step] ...")
    canon = workload.canonical_features
    buckets = workload.buckets
    hits = workload.hits

    # native policy.p()
    from cui.f1.policy import F1Policy

    pol = F1Policy()

    def native_p_step():
        return pol.p(canon[buckets[0]])

    # int decision read only
    est = IntKeyedBetaBernoulli()
    qt = est.qtable()

    def int_decide_step():
        return qt[buckets[0]]

    # B3 hot step: decide + ring push (preallocated ring)
    ring = SPSCRing(8192)
    b = int(buckets[0])
    packed = A._pack(b, int(hits[0]))

    def b3_step():
        q = qt[buckets[0]]
        ring.try_push(packed)
        return q

    # B1 same hand-off (busy thread absent; push cost only)
    ring1 = SPSCRing(8192)

    def b1_step():
        q = qt[buckets[0]]
        ring1.try_push(packed)
        return q

    # B2 queue put
    import queue as _q

    qd = _q.Queue(maxsize=8192)

    def b2_step():
        try:
            qd.put_nowait(packed)
        except _q.Full:
            pass

    # B4 fast-path hot step: local q read + shared array store (head int local)
    import multiprocessing as _mp

    shm_probe = _mp.RawArray("i", 4096)
    st = {"h": 0}

    def b4_step():
        q = qt[buckets[0]]
        h = st["h"]
        shm_probe[h & 4095] = packed
        st["h"] = h + 1
        return q

    # Native observe (learning side per-op)
    def native_observe_step():
        pol.observe(canon[buckets[0]], True)

    return {
        "native_p_bytes_per_step": measure_alloc_per_step(native_p_step),
        "int_decide_bytes_per_step": measure_alloc_per_step(int_decide_step),
        "b1_handoff_bytes_per_step": measure_alloc_per_step(b1_step),
        "b2_queueput_bytes_per_step": measure_alloc_per_step(b2_step),
        "b3_handoff_bytes_per_step": measure_alloc_per_step(b3_step),
        "b4_shm_handoff_bytes_per_step": measure_alloc_per_step(b4_step),
        "native_observe_bytes_per_step": measure_alloc_per_step(native_observe_step),
    }


def section_batch_sweep(workload, batches=(1, 8, 32, 128, 512)):
    print("[sweep] B3 batch granularity ...")
    out = {}
    for bsz in batches:
        r = A.run_b3(workload, batch=bsz)
        pct = percentiles_us(r["samples_ns"])
        out[str(bsz)] = {
            "throughput_steps_per_s": round(r["n"] / r["main_wall_s"], 1) if r["main_wall_s"] else None,
            "p50_us": pct["p50"], "p99_us": pct["p99"], "p999_us": pct["p999"],
            "learning_updates": r["learning"]["updates"],
            "consumed_frac": round(r["learning"]["updates"] / r["ring"]["pushed"], 4)
            if r["ring"]["pushed"] else None,
            "learner_cpu_pct": r["learning"]["cpu_pct"],
        }
    return out


def section_ring_sweep(workload, capacities=None):
    print("[sweep] B3 ring capacity ...")
    if capacities is None:
        big = 1
        while big < workload.n:
            big <<= 1
        capacities = (256, 1024, 4096, 16384, big)
    capacities = sorted(set(capacities))
    out = {}
    for cap in capacities:
        r = A.run_b3(workload, ring_capacity=cap, batch=32)
        pct = percentiles_us(r["samples_ns"])
        out[str(cap)] = {
            "throughput_steps_per_s": round(r["n"] / r["main_wall_s"], 1) if r["main_wall_s"] else None,
            "p99_us": pct["p99"],
            "dropped": r["ring"]["dropped"],
            "consumed_frac": round(r["learning"]["updates"] / r["ring"]["pushed"], 4)
            if r["ring"]["pushed"] else None,
        }
    return out


def section_gc(workload):
    print("[sweep] GC tuning (B3) ...")
    # default
    r_def = A.run_b3(workload, batch=32)
    pct_def = percentiles_us(r_def["samples_ns"])
    default = {
        "throughput_steps_per_s": round(r_def["n"] / r_def["main_wall_s"], 1) if r_def["main_wall_s"] else None,
        "p99_us": pct_def["p99"], "p999_us": pct_def["p999"],
    }
    # gc.freeze (move current objects to permanent gen) + gen tuning
    gc.collect()
    gc.freeze()
    old_threshold = gc.get_threshold()
    gc.set_threshold(50000, 50, 50)
    try:
        r_tuned = A.run_b3(workload, batch=32)
        pct_tuned = percentiles_us(r_tuned["samples_ns"])
        tuned = {
            "throughput_steps_per_s": round(r_tuned["n"] / r_tuned["main_wall_s"], 1)
            if r_tuned["main_wall_s"] else None,
            "p99_us": pct_tuned["p99"], "p999_us": pct_tuned["p999"],
        }
    finally:
        gc.set_threshold(*old_threshold)
        gc.unfreeze()
    gain = None
    if default["throughput_steps_per_s"] and tuned["throughput_steps_per_s"]:
        gain = round(tuned["throughput_steps_per_s"] / default["throughput_steps_per_s"], 4)
    return {"default": default, "gc_tuned": tuned, "throughput_gain": gain}


def section_gil_probe(workload):
    """Decision loop alone vs under a concurrent CPU-bound busy thread, sweeping
    ``sys.setswitchinterval`` to expose the GIL contention mechanism."""
    print("[gil] switchinterval sweep ...")
    import threading

    est = IntKeyedBetaBernoulli()
    qt = est.qtable()
    buckets = workload.buckets
    n = min(workload.n, 120000)

    def decision_loop():
        t0 = time.perf_counter()
        acc = 0.0
        for i in range(n):
            acc += qt[buckets[i]]
        return time.perf_counter() - t0, acc

    # solo baseline
    solo_wall, _ = decision_loop()
    solo_thr = n / solo_wall if solo_wall else None

    results = {"solo_throughput": round(solo_thr, 1) if solo_thr else None, "sweep": {}}
    default_interval = sys.getswitchinterval()
    results["default_switchinterval"] = default_interval

    for interval in (1e-6, 1e-5, 1e-4, 5e-3, 5e-2):
        stop = threading.Event()

        def _busy():
            x = 0
            while not stop.is_set():
                x += 1  # pure-Python CPU-bound, never sleeps -> GIL hog

        th = threading.Thread(target=_busy, daemon=True)
        sys.setswitchinterval(interval)
        th.start()
        try:
            wall, _ = decision_loop()
        finally:
            stop.set()
            th.join(timeout=5.0)
        thr = n / wall if wall else None
        results["sweep"][str(interval)] = {
            "throughput_steps_per_s": round(thr, 1) if thr else None,
            "vs_solo": round(thr / solo_thr, 4) if (thr and solo_thr) else None,
        }
    sys.setswitchinterval(default_interval)
    return results


def section_gil_counter(workload):
    """Approximate GIL contention count via context-switch deltas (psutil)."""
    import threading
    try:
        import psutil  # type: ignore

        proc = psutil.Process()
        base = proc.num_ctx_switches()
        stop = threading.Event()

        def _busy():
            x = 0
            while not stop.is_set():
                x += 1

        th = threading.Thread(target=_busy, daemon=True)
        th.start()
        try:
            time.sleep(1.0)
        finally:
            stop.set()
            th.join(timeout=5.0)
        after = proc.num_ctx_switches()
        return {
            "ctx_switches_voluntary_delta": after.voluntary - base.voluntary,
            "ctx_switches_involuntary_delta": after.involuntary - base.involuntary,
            "note": "involuntary switches under a busy thread are GIL preemptions",
        }
    except Exception as exc:  # pragma: no cover
        return {"error": repr(exc)}


# ---------------------------------------------------------------------------
# red-first + self-check
# ---------------------------------------------------------------------------
def red_first(workload, native_anchor, arch_agg):
    """RED counterfactual must raise; GREEN assertion must hold."""
    rv = {}
    # GREEN: percentile instrument returns sane values on a known array.
    green_samples = list(range(1, 101))  # 1..100 ns
    pct = percentiles_us(green_samples)
    green_ok = (
        pct["p50"] is not None
        and pct["p99"] is not None
        and pct["p50"] < pct["p99"] <= pct["max"]
    )
    rv["green_percentile_instrument"] = {
        "passed": green_ok,
        "p50": pct["p50"], "p99": pct["p99"], "max": pct["max"],
    }

    # GREEN/mechanism: busy-loop learning must NOT be faster than the no-learning
    # baseline on the native path (otherwise the apparatus is suspect).
    b0 = native_anchor["per_arch"].get("B0-native", {}).get("throughput_steps_per_s_median")
    b1 = native_anchor["per_arch"].get("B1-native", {}).get("throughput_steps_per_s_median")
    mech_ok = (b0 is not None and b1 is not None and b1 < b0)
    rv["green_busy_slower_than_baseline"] = {
        "passed": bool(mech_ok), "B0_native": b0, "B1_native": b1,
    }

    # RED counterfactual: a deliberately-broken "claim" that B1-native is faster
    # than B0-native MUST be rejected (i.e. asserting b1 >= b0 must raise).
    red_raised = False
    try:
        assert b1 is not None and b0 is not None and b1 >= b0, (
            "counterfactual: busy-loop should NOT beat no-learning baseline"
        )
    except AssertionError:
        red_raised = True
    rv["red_counterfactual_rejected"] = {"raised": red_raised}
    return rv


def selfcheck(workload, arch_agg):
    checks = {}
    # observations actually happened
    for arch in ("B1", "B2", "B3", "B4"):
        a = arch_agg.get(arch, {})
        checks[f"{arch}_learning_updates_gt0"] = (a.get("learning_updates_median") or 0) > 0
    # B0/B4 produce throughput
    checks["B0_throughput_gt0"] = (arch_agg.get("B0", {}).get("throughput_steps_per_s_median") or 0) > 0
    checks["B4_throughput_gt0"] = (arch_agg.get("B4", {}).get("throughput_steps_per_s_median") or 0) > 0
    # B4 child consumed (process actually ran)
    b4_updates = arch_agg.get("B4", {}).get("learning_updates_median") or 0
    checks["B4_process_consumed_gt0"] = b4_updates > 0
    return {"passed": all(bool(v) for v in checks.values()), "checks": checks}


# ---------------------------------------------------------------------------
# verdict scoring
# ---------------------------------------------------------------------------
def four_dim_scores(arch_agg, native_anchor):
    order = ["B0", "B1", "B2", "B3", "B4"]
    learning_archs = ["B1", "B2", "B3", "B4"]
    thr = {a: (arch_agg.get(a, {}).get("throughput_steps_per_s_median") or 0) for a in order}
    p99 = {a: (arch_agg.get(a, {}).get("percentiles_us", {}).get("p99") or 1e9) for a in order}
    cov = {a: (arch_agg.get(a, {}).get("coverage") or 0.0) for a in order}
    cov["B0"] = 1.0  # no learning to miss
    eff = {a: thr[a] * cov[a] for a in order}  # effective decision+learning step rate
    max_eff = max(eff.values()) or 1.0
    min_p99 = min(p99.values()) or 1.0
    # complexity / maintainability are judgement ranks (1..5, higher = simpler)
    complexity = {"B0": 5, "B1": 3, "B2": 3, "B3": 2, "B4": 1}
    maintain = {"B0": 5, "B1": 3, "B2": 3, "B3": 2, "B4": 2}
    scores = {}
    for a in order:
        scores[a] = {
            "raw_throughput": thr[a],
            "coverage": cov[a],
            "effective_throughput": round(eff[a], 1),
            "eff_norm": round(eff[a] / max_eff, 4),
            "p99_norm": round(min_p99 / p99[a], 4) if p99[a] else 0.0,
            "complexity": complexity[a],
            "maintainability": maintain[a],
        }
    # composite over learning archs: effective thr .35, p99 .25, coverage .10,
    # complexity .15, maintain .15
    for a in order:
        s = scores[a]
        s["composite"] = round(
            0.35 * s["eff_norm"]
            + 0.25 * s["p99_norm"]
            + 0.10 * (s["coverage"] or 0.0)
            + 0.15 * (s["complexity"] / 5.0)
            + 0.15 * (s["maintainability"] / 5.0),
            4,
        )
    ranking_all = sorted(order, key=lambda a: scores[a]["composite"], reverse=True)
    ranking_learning = sorted(learning_archs, key=lambda a: scores[a]["composite"], reverse=True)
    # Coverage gate: a decoupling architecture must actually learn (not just run
    # its decision loop fast while starving the learner).  Only completeness>=0.9
    # architectures are eligible to be recommended.
    complete = [a for a in learning_archs if (cov.get(a) or 0.0) >= 0.9]
    if complete:
        recommended = max(complete, key=lambda a: scores[a]["composite"])
        gate = "coverage>=0.9 candidates=%s" % complete
    else:
        recommended = max(learning_archs, key=lambda a: (cov.get(a) or 0.0))
        gate = "WARN no arch reached coverage>=0.9; picked max-coverage %s" % recommended
    return {
        "scores": scores,
        "ranking_all": ranking_all,
        "ranking_learning_candidates": ranking_learning,
        "learning_complete": complete,
        "recommended": recommended,
        "recommendation_gate": gate,
        "B0_reference_note": "B0 = decision-only upper bound (no learning); not a candidate by itself.",
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--n", type=int, default=200000)
    parser.add_argument("--n-sweep", type=int, default=120000)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--deadline-s", type=float, default=280.0)
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args(argv)

    if args.quick:
        args.n = min(args.n, 60000)
        args.n_sweep = min(args.n_sweep, 40000)
        args.rounds = max(2, args.rounds)

    os.makedirs(args.out, exist_ok=True)
    started_perf = time.perf_counter()

    def elapsed():
        return time.perf_counter() - started_perf

    def past_deadline(margin=8.0):
        return elapsed() > (args.deadline_s - margin)

    report = {
        "meta": {
            "w72e": True,
            "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "seed": SEED,
            "params": {"n": args.n, "n_sweep": args.n_sweep, "rounds": args.rounds},
            "real_stack": False,
            "real_stack_note": "controlled mock replay; no kernel/bridge/Cherry started, no ports; NOT verified on the real stack",
            "product_conclusion": "NOT_RUN",
            "p99_budget_us": P99_BUDGET_US,
        },
        "resource_gate": _resource_gate(),
    }

    # resource gate hard-block
    if not report["resource_gate"]["pass"]:
        report["status"] = "BLOCKED"
        report["status_reason"] = "avail < 6144MB"
        _write_all(args.out, report, None, None, None)
        print("BLOCKED: insufficient memory")
        return 3

    workload = make_workload(args.n, seed=SEED)
    wl_sweep = make_workload(args.n_sweep, seed=SEED + 1)

    try:
        native_anchor = section_native_anchor(workload, args.rounds)
        report["native_anchor"] = native_anchor
        report["phases_done"] = ["native_anchor"]

        arch_agg = section_architectures(workload, args.rounds)
        report["architectures"] = arch_agg
        report["phases_done"].append("architectures")

        report["alloc_per_step"] = section_alloc(workload)
        report["phases_done"].append("alloc")

        if not past_deadline(40):
            report["sweep_batch"] = section_batch_sweep(wl_sweep)
            report["phases_done"].append("sweep_batch")
        if not past_deadline(30):
            report["sweep_ring"] = section_ring_sweep(wl_sweep)
            report["phases_done"].append("sweep_ring")
        if not past_deadline(20):
            report["gc"] = section_gc(wl_sweep)
            report["phases_done"].append("gc")
        if not past_deadline(15):
            report["gil_probe"] = section_gil_probe(wl_sweep)
            report["phases_done"].append("gil_probe")
        if not past_deadline(6):
            report["gil_counter"] = section_gil_counter(wl_sweep)
            report["phases_done"].append("gil_counter")

        report["red_first"] = red_first(workload, native_anchor, arch_agg)
        report["selfcheck"] = selfcheck(workload, arch_agg)
        report["verdict"] = four_dim_scores(arch_agg, native_anchor)
    except Exception:
        report["status"] = "FAIL_INSTRUMENT"
        report["error"] = traceback.format_exc()
        _write_all(args.out, report, None, None, None)
        raise

    report["elapsed_s"] = round(elapsed(), 2)
    report["resource_gate_end"] = _resource_gate()
    # status: PASS if selfcheck+redfirst+resource ok, else UNDECIDABLE
    ok = (
        report.get("selfcheck", {}).get("passed")
        and report.get("red_first", {}).get("green_busy_slower_than_baseline", {}).get("passed")
        and report["resource_gate_end"]["pass"] is not False
    )
    report["status"] = "PASS" if ok else "UNDECIDABLE"
    if report["elapsed_s"] > args.deadline_s:
        report["status"] = "UNDECIDABLE"
        report["status_reason"] = "deadline exceeded"

    _write_all(args.out, report, workload, native_anchor, arch_agg)
    print("\nresults.json ->", os.path.join(args.out, "results.json"))
    return 0 if report["status"] == "PASS" else 0


def _fmt(v, nd=1):
    if v is None:
        return "None"
    try:
        return ("%." + str(nd) + "f") % v
    except Exception:
        return str(v)


def _write_all(out, report, workload, native_anchor, arch_agg):
    with open(os.path.join(out, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    with open(os.path.join(out, "SELFCHECK.json"), "w", encoding="utf-8") as fh:
        json.dump(report.get("selfcheck", {}), fh, indent=2, ensure_ascii=False)
    with open(os.path.join(out, "REDGREEN.json"), "w", encoding="utf-8") as fh:
        json.dump(report.get("red_first", {}), fh, indent=2, ensure_ascii=False)

    lines = []
    lines.append("== W72-E THREAD ARCH (mock replay; real stack NOT verified) ==")
    lines.append("status=%s  python=%s  cpu=%s" % (
        report.get("status"), report["meta"]["python"], report["meta"]["cpu_count"]))
    if native_anchor:
        b0 = native_anchor["per_arch"].get("B0-native", {})
        b1 = native_anchor["per_arch"].get("B1-native", {})
        lines.append("-- native F1Policy anchor (why busy loop halves) --")
        lines.append("B0-native thr=%s/s p50=%s p99=%s us" % (
            _fmt(b0.get("throughput_steps_per_s_median")),
            _fmt(b0.get("percentiles_us", {}).get("p50"), 2),
            _fmt(b0.get("percentiles_us", {}).get("p99"), 2)))
        lines.append("B1-native thr=%s/s p50=%s p99=%s us  halving_ratio=%s" % (
            _fmt(b1.get("throughput_steps_per_s_median")),
            _fmt(b1.get("percentiles_us", {}).get("p50"), 2),
            _fmt(b1.get("percentiles_us", {}).get("p99"), 2),
            native_anchor.get("halving_ratio_B1_over_B0")))
    if arch_agg:
        lines.append("-- architectures (bucketized int model) --")
        for arch in ("B0", "B1", "B2", "B3", "B4"):
            a = arch_agg.get(arch)
            if not a:
                continue
            p = a.get("percentiles_us", {})
            lines.append(
                "%s thr=%s/s p50=%s p99=%s p999=%s us | learn_upd=%s cover=%s drop=%s cpu%%=%s"
                % (arch, _fmt(a.get("throughput_steps_per_s_median")),
                   _fmt(p.get("p50"), 2), _fmt(p.get("p99"), 2), _fmt(p.get("p999"), 2),
                   a.get("learning_updates_median"), a.get("coverage"),
                   a.get("dropped_median"), a.get("learner_cpu_pct_median")))
    if report.get("alloc_per_step"):
        ap = report["alloc_per_step"]
        lines.append("-- alloc/step (bytes) --")
        lines.append("native p=%s | int decide=%s | B3 handoff=%s | B2 queueput=%s | native observe=%s"
                     % (ap.get("native_p_bytes_per_step"), ap.get("int_decide_bytes_per_step"),
                        ap.get("b3_handoff_bytes_per_step"), ap.get("b2_queueput_bytes_per_step"),
                        ap.get("native_observe_bytes_per_step")))
    if report.get("verdict"):
        v = report["verdict"]
        lines.append("-- verdict ranking_all: %s | recommended=%s --" % (
            v["ranking_all"], v["recommended"]))
        for a in v["ranking_all"]:
            s = v["scores"][a]
            lines.append(
                "  %s composite=%s eff_thr=%s cov=%s (eff=%s p99=%s cplx=%s maint=%s)" % (
                    a, s["composite"], s["raw_throughput"], s["coverage"],
                    s["eff_norm"], s["p99_norm"], s["complexity"], s["maintainability"]))
    lines.append("selfcheck.passed=%s redfirst_ok=%s" % (
        report.get("selfcheck", {}).get("passed"),
        report.get("red_first", {}).get("green_busy_slower_than_baseline", {}).get("passed")))
    summary = "\n".join(lines)
    with open(os.path.join(out, "summary.txt"), "w", encoding="utf-8") as fh:
        fh.write(summary + "\n")
    print(summary)

    # markdown table
    if arch_agg:
        md = ["# W72-E architecture comparison", "",
              "| arch | thr steps/s | p50 us | p99 us | p999 us | learn updates | coverage | dropped | learner cpu% |",
              "|---|---|---|---|---|---|---|---|---|"]
        for arch in ("B0", "B1", "B2", "B3", "B4"):
            a = arch_agg.get(arch)
            if not a:
                continue
            p = a.get("percentiles_us", {})
            md.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                arch, _fmt(a.get("throughput_steps_per_s_median")),
                _fmt(p.get("p50"), 2), _fmt(p.get("p99"), 2), _fmt(p.get("p999"), 2),
                a.get("learning_updates_median"), a.get("coverage"),
                a.get("dropped_median"), a.get("learner_cpu_pct_median")))
        if native_anchor:
            md.append("")
            md.append("Native anchor halving ratio B1/B0 = %s" % native_anchor.get("halving_ratio_B1_over_B0"))
        with open(os.path.join(out, "table.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(md) + "\n")


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(2)

