"""WP3 O(Delta) benchmark for DJCT checkpoint.

Measures, for a warm tree of F files:

* Delta=0   -> publish only
* Delta=10  -> apply 10 changes + publish
* Delta=100 -> apply 100 changes + publish

and the flatness check ``|p50_70k - p50_2k|`` at Delta=10.

The CAS is in-memory so the measurement isolates the tree/registry path; disk
CAS writes are O(Delta) anyway (only changed blobs), never O(F).  Thresholds
are the preregistered ones from ``03_实验预注册.md §2.1``.
"""

from __future__ import annotations

import datetime as _dt
import os
import statistics
import sys
import tempfile
import time
from typing import Any

MODULE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_DIR not in sys.path:
    sys.path.insert(0, MODULE_DIR)

from track_b.cas import MemoryCAS  # noqa: E402
from track_b.manifest import Registry, make_manifest  # noqa: E402
from track_b.tree import TreeStore  # noqa: E402
from track_b.wp3_evidence import EVIDENCE_DIR, RedGreenRecorder, rss_mb, write_evidence  # noqa: E402


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _build(files: int, workdir: str) -> tuple[MemoryCAS, TreeStore, Registry, str]:
    cas = MemoryCAS()
    tree = TreeStore(cas)
    deltas = [
        {"path": f"dir{i % 512}/file{i}.txt", "kind": "add", "data": f"payload-{i}".encode()}
        for i in range(files)
    ]
    root = tree.apply(None, deltas)["root_oid"]
    registry = Registry(os.path.join(workdir, f"registry-{files}"), cas)
    return cas, tree, registry, root


def _measure(tree: TreeStore, registry: Registry, root: str, delta: int, reps: int = 7) -> dict[str, Any]:
    samples: list[dict[str, float]] = []
    for rep in range(reps):
        deltas = [
            {"path": f"hot/r{rep}-{i}.txt", "kind": "add", "data": f"hot-{rep}-{i}".encode()}
            for i in range(delta)
        ]
        t0 = time.perf_counter()
        applied = tree.apply(root, deltas)
        t1 = time.perf_counter()
        manifest = make_manifest(registry.next_seq(), applied["root_oid"], None, trigger="interval", coverage="complete")
        registry.publish(manifest)
        t2 = time.perf_counter()
        root = str(applied["root_oid"])
        samples.append(
            {
                "apply_ms": (t1 - t0) * 1000.0,
                "publish_ms": (t2 - t1) * 1000.0,
                "total_ms": (t2 - t0) * 1000.0,
            }
        )
    return {
        "delta": delta,
        "reps": reps,
        "samples": samples,
        "p50_total_ms": statistics.median([s["total_ms"] for s in samples]),
        "p50_apply_ms": statistics.median([s["apply_ms"] for s in samples]),
        "p50_publish_ms": statistics.median([s["publish_ms"] for s in samples]),
        "max_total_ms": max(s["total_ms"] for s in samples),
    }


def run(files_2k: int = 2000, files_70k: int = 70000) -> dict[str, Any]:
    workdir = tempfile.mkdtemp(prefix="wp3-od-", dir=os.path.join(MODULE_DIR, "data"))
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    recorder = RedGreenRecorder()
    started = time.perf_counter()
    try:
        cas2, tree2, reg2, root2 = _build(files_2k, workdir)
        t2k = time.perf_counter()
        cas70, tree70, reg70, root70 = _build(files_70k, workdir)
        t70k = time.perf_counter()

        results_2k = {delta: _measure(tree2, reg2, root2, delta) for delta in (0, 10, 100)}
        results_70k = {delta: _measure(tree70, reg70, root70, delta) for delta in (0, 10, 100)}

        thresholds = {0: 10.0, 10: 50.0, 100: 300.0}
        checks: dict[str, bool] = {}
        for delta, limit in thresholds.items():
            value = results_70k[delta]["p50_total_ms"]
            checks[f"DJCT-D{delta}"] = bool(value <= limit)

            def red(_value=value):
                assert _value <= 0.001, "counterfactual: 1us checkpoint threshold must fail"

            def green(_value=value, _limit=limit):
                assert _value <= _limit, f"p50={_value:.3f}ms exceeds {_limit}ms"

            recorder.case(f"DJCT-D{delta}-THRESHOLD", red, green, f"p50<= {limit}ms")

        flat = abs(results_70k[10]["p50_total_ms"] - results_2k[10]["p50_total_ms"])
        checks["DJCT-FLAT"] = bool(flat <= 5.0)

        def red_flat():
            assert flat <= 0.0001, "counterfactual: zero flatness tolerance must fail"

        def green_flat():
            assert flat <= 5.0, f"2k vs 70k Delta=10 gap={flat:.3f}ms exceeds 5ms"

        recorder.case("DJCT-FLAT-THRESHOLD", red_flat, green_flat, "|p50_70k-p50_2k| <= 5ms")
        recorder.assert_all_pairs()

        payload: dict[str, Any] = {
            "suite": "wp3_od",
            "generated_at": _now(),
            "pid": os.getpid(),
            "python": sys.version.split()[0],
            "duration_s": round(time.perf_counter() - started, 3),
            "build_2k_s": round(t2k - started, 3),
            "build_70k_s": round(t70k - t2k, 3),
            "files_2k": files_2k,
            "files_70k": files_70k,
            "results_2k": results_2k,
            "results_70k": results_70k,
            "flatness_ms": flat,
            "thresholds_ms": {"D0": 10.0, "D10": 50.0, "D100": 300.0, "FLAT": 5.0},
            "checks": checks,
            "verdict": "PASS" if all(checks.values()) else "FAIL",
            "redgreen": recorder.records,
            "redgreen_summary": recorder.summary(),
            "rss_mb": rss_mb(),
            "objects_2k": cas2.count_objects(),
            "objects_70k": cas70.count_objects(),
            "tracemetrics": {
                "p50_D0_ms": results_70k[0]["p50_total_ms"],
                "p50_D10_ms": results_70k[10]["p50_total_ms"],
                "p50_D100_ms": results_70k[100]["p50_total_ms"],
                "p50_D10_2k_ms": results_2k[10]["p50_total_ms"],
                "p50_D10_70k_ms": results_70k[10]["p50_total_ms"],
            },
            "method": "warm tree + in-memory CAS; time = tree.apply(Delta) + manifest CAS put + registry append + latest atomic write",
            "undecidable": [
                "Disk CAS fsync/rename overhead is excluded; it is O(Delta) but adds wall-clock (WP4 cold-cache).",
                "This benchmark uses generated files; it is not a production workload replay.",
            ],
            "notes": "FC7: O(Delta) checkpoint publish + 2k/70k flatness; prereg thresholds.",
        }
        write_evidence("od", payload)
        return payload
    finally:
        import shutil

        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    result = run()
    print(f"verdict={result['verdict']}")
    for key, value in result["tracemetrics"].items():
        print(f"{key}={value:.4f}")
    print(f"flatness_ms={result['flatness_ms']:.4f}")
    print(f"checks={result['checks']}")
    sys.exit(0 if result["verdict"] == "PASS" else 1)
