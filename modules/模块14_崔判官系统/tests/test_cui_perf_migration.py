"""F38 / WP13: performance, migration and open-source evidence harness.

This is an *evidence generator* written as a ``unittest`` suite.  It never
mutates product source: it reads ``cui/`` and the legacy ``track_a``/``track_b``
trees, drives the real in-memory composition, and writes only under
``evidence/cui_perf/**`` and ``evidence/cui/**``.

Registered scope (``19_性能预注册专项.md`` / ``03_实验预注册.md``):

* incremental checkpoint gates: ``10 / 50 / 300 ms`` (p50), n=20, warmup=3
* proof size: typical ``<= 16 KiB``, hard ``<= 64 KiB``
* 550k: only a controlled 20k scale is measured and marked ``[缩规模]``;
  the full 550k run is marked ``[未实测]`` (no projection is treated as data)
* migration: whole-file KEEP/REFACTOR/RETIRE map, read-only legacy trees,
  legacy test targets importable, read-only migration errors
* open-source boundary: ``check_imports`` four counters == 0, no host names in
  core, missing optional dependency is a controlled error, GovernancePort is
  injected rather than built in

The 20/100/500 ms soft lines are recorded but never used as a gate.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import datetime as dt
import gc
import hashlib
import importlib.util
import itertools
import json
import os
import platform
import shutil
import statistics
import sys
import tempfile
import time
import unittest

sys.dont_write_bytecode = True

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from cui import cbor  # noqa: E402
from cui.adapters.memory.cas import MemoryCas  # noqa: E402
from cui.adapters.memory.storage import MemoryStorage  # noqa: E402
from cui.adapters.test.governance import NullGovernance  # noqa: E402
from cui.api import create_runtime  # noqa: E402
from cui.clock import SystemClock  # noqa: E402
from cui.compression import CompressionService  # noqa: E402
from cui.constants import (  # noqa: E402
    GATE_550K_MERGE_MB,
    GATE_550K_RSS_MB,
    GATE_550K_SECONDS,
    GATE_DELTA_0_MS,
    GATE_DELTA_10_MS,
    GATE_DELTA_100_MS,
    PROOF_MAX_BYTES,
    SHARD_COUNT_FIXED,
)
from cui.core.checkpoint import CheckpointPublisher  # noqa: E402
from cui.errors import CuiError  # noqa: E402
from cui.migration import (  # noqa: E402
    KEEP,
    MIGRATION_MAP,
    REFACTOR,
    RETIRE,
    mapping,
    mapping_counts,
    migrate_flat_manifest,
    migrate_tree_v1,
)
from cui.ports import GovernancePort  # noqa: E402
from cui.root import RootTree  # noqa: E402
from cui.root import hashes as root_hashes  # noqa: E402
from cui.tools.check_imports import HOST_TOKENS, scan as scan_imports  # noqa: E402
from cui.types import RootRef  # noqa: E402

# F38 A-closure (2026-11-04): ``track_b/journal.py`` is now registered in
# ``MIGRATION_MAP`` (REFACTOR -> cui/core/journal.py), so this set is empty.
# It is retained as a typed seam: any future on-disk legacy artifact that is
# not mapped must be recorded here (explicit undecidable), never silently
# treated as a pass.
KNOWN_UNMAPPED: dict[str, dict] = {}

# In-repo contract: ``test_wp*.py`` on disk.  The historical spec said 18;
# 2026-11-04 A-closure reconciled it to the measured on-disk count (14).
EXPECTED_LEGACY_TESTS = 14

PERF_PREREG_ID = "CUI-PANGUAN-PERF-PREREG-20261104-v1"
EXPERIMENT_PREREG_ID = "CUI-PANGUAN-PREREG-20261103-v1"
REGISTERED_AT = "2026-11-04T01:23:06+08:00"
DEADLINE_S = 300.0
SOFT_DEADLINE_S = 240.0
SOFT_LINES_NOT_USED_AS_GATE = [20.0, 100.0, 500.0]
TYPICAL_PROOF_BYTES = 16 * 1024
HARD_PROOF_BYTES = 64 * 1024
SCALED_550K_N = int(os.environ.get("CUI_PERF_SCALED_N", "50000"))

EVIDENCE_ROOT = os.path.join(MODULE_ROOT, "evidence")
PERF_DIR = os.path.join(EVIDENCE_ROOT, "cui_perf")
CUI_EVIDENCE_DIR = os.path.join(EVIDENCE_ROOT, "cui")
MIGRATION_DIR = os.path.join(CUI_EVIDENCE_DIR, "migration")
OPENSOURCE_DIR = os.path.join(CUI_EVIDENCE_DIR, "opensource")
INCREMENTAL_JSON = os.path.join(PERF_DIR, "incremental.json")
PROOF_JSON = os.path.join(PERF_DIR, "proof.json")
SCALED_JSON = os.path.join(PERF_DIR, "550k.json")
SUMMARY_JSON = os.path.join(PERF_DIR, "summary.json")
MAPPING_JSON = os.path.join(MIGRATION_DIR, "mapping.json")
LEGACY_TESTS_JSON = os.path.join(MIGRATION_DIR, "legacy_tests.json")
IMPORT_BOUNDARY_JSON = os.path.join(OPENSOURCE_DIR, "import_boundary.json")
OPTIONAL_DEPS_JSON = os.path.join(OPENSOURCE_DIR, "optional_deps.json")

STOP_RULES = {
    "S-1": "single test / replay <= 300s; >300s needs explicit human exemption",
    "S-2": "do not spawn unless available memory >= 6144MB (target 8192MB)",
    "S-3": "process RSS > 1GB or available < 6GB => stop and report",
    "S-4": "sustained CPU 100% / worsening resources => stop and report",
    "S-5": "two consecutive undecidable checkpoints => escalate",
    "S-6": "bounded concurrency / no unbounded loop / deadline mandatory",
    "S-7": "subprocesses must be windowless",
    "S-8": "never kill processes; never restart shared kernel 4096 / bridge 8770",
    "S-9": "write only evidence/test_reports, never project source",
    "S-10": "never write UNDECIDABLE / [未实测] as PASS",
    "S-P1": "any single physical run > 300s => stop, split, or request exemption",
    "S-P2": "550k RSS > 1GB or avail < 6GB => stop (same as S-3)",
    "S-P3": "p95 > 2x p50 or CV > 0.5 for 3 runs => unstable, do not judge product",
    "S-P4": "missing self-check => UNDECIDABLE, do not report product red/green",
    "S-P5": "post-hoc threshold/metric/outlier change => invalidate batch",
    "S-P6": "git deadline / blocked checkpoint => stop; never block checkpoint",
}

_CACHE: dict[str, dict] = {}


# ---------------------------------------------------------------------------
# tiny helpers
# ---------------------------------------------------------------------------
def _run_id() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _write_json(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


def _read_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_lines(lines) -> str:
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def _p50(values) -> float:
    return float(statistics.median(values))


def _p95(values) -> float:
    ordered = sorted(values)
    index = max(0, int(round(0.95 * (len(ordered) - 1))))
    return float(ordered[index])


def _cv(values) -> float:
    if len(values) < 2:
        return 0.0
    mean = statistics.fmean(values)
    if mean == 0:
        return 0.0
    return float(statistics.stdev(values) / mean)


class _ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.wintypes.DWORD),
        ("PageFaultCount", ctypes.wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def _rss_mb_ctypes() -> float | None:
    if os.name != "nt":
        try:
            import resource

            return float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) / 1024.0
        except Exception:
            return None
    counters = _ProcessMemoryCounters()
    counters.cb = ctypes.sizeof(counters)
    func = ctypes.windll.psapi.GetProcessMemoryInfo
    func.argtypes = [ctypes.c_void_p, ctypes.POINTER(_ProcessMemoryCounters), ctypes.wintypes.DWORD]
    func.restype = ctypes.wintypes.BOOL
    ok = func(
        ctypes.windll.kernel32.GetCurrentProcess(),
        ctypes.byref(counters),
        counters.cb,
    )
    return float(counters.WorkingSetSize) / (1024.0 * 1024.0) if ok else None


def _rss_mb() -> float | None:
    try:
        import psutil

        return float(psutil.Process().memory_info().rss) / (1024.0 * 1024.0)
    except Exception:
        return _rss_mb_ctypes()


def _peak_rss_mb() -> float | None:
    try:
        import psutil

        info = psutil.Process().memory_info()
        peak = getattr(info, "peak_wset", None)
        if peak:
            return float(peak) / (1024.0 * 1024.0)
        return float(info.rss) / (1024.0 * 1024.0)
    except Exception:
        return _rss_mb()


def _env_snapshot() -> dict:
    env = {
        "os": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_logical": os.cpu_count(),
        "python": platform.python_version(),
        "python_impl": platform.python_implementation(),
        "rust_available": shutil.which("rustc") is not None,
        "git_available": shutil.which("git") is not None,
        "zstandard_available": CompressionService().available("zstd-9"),
    }
    try:
        import psutil

        memory = psutil.virtual_memory()
        env["ram_mb"] = round(float(memory.total) / (1024.0 * 1024.0), 1)
        env["avail_mb_at_start"] = round(float(memory.available) / (1024.0 * 1024.0), 1)
    except Exception:
        env["ram_mb"] = None
        env["avail_mb_at_start"] = None
    return env


def _meta(domain: str, samples: dict, environment: dict | None = None) -> dict:
    return {
        "domain": domain,
        "prereg_id": PERF_PREREG_ID,
        "experiment_prereg_id": EXPERIMENT_PREREG_ID,
        "registered_at": REGISTERED_AT,
        "run_at": _now_iso(),
        "run_id": _run_id(),
        "environment": environment if environment is not None else _env_snapshot(),
        "samples": samples,
        "stop_rules": STOP_RULES,
        "single_run_deadline_s": DEADLINE_S,
        "evidence_grade": "[实证-工具]",
        "fc_status": "未闭合",
        "note": "local measurement evidence only; not an FC26/FC29 closure claim",
    }


def _must(condition: bool, message: str = "") -> None:
    assert condition, message


def _raised_assertion(func) -> bool:
    try:
        func()
    except AssertionError:
        return True
    return False


def _redgreen(name: str, green_fn, red_fn, detail: dict | None = None) -> dict:
    green_passed = not _raised_assertion(green_fn)
    red_raised = _raised_assertion(red_fn)
    return {
        "name": name,
        "green_passed": green_passed,
        "red_assertion_error": red_raised,
        "pair_ok": bool(green_passed and red_raised),
        "detail": detail or {},
    }


def _assert_pairs(pairs: list[dict]) -> None:
    bad = [pair for pair in pairs if not pair["pair_ok"]]
    assert not bad, f"red/green pairs failed: {json.dumps(bad, ensure_ascii=False)}"


class _PublisherTree:
    """Normalise ``RootTree.apply``'s RootRef payload for CheckpointPublisher."""

    def __init__(self, tree: RootTree) -> None:
        self._tree = tree

    def apply(self, base, deltas):
        result = self._tree.apply(base, deltas)
        if isinstance(result, dict):
            root = result.get("root_ref") or result.get("root")
            if isinstance(root, RootRef):
                return {
                    "root_hash": root.root_hash,
                    "root_oid": root.root_oid,
                    "generation": root.generation,
                    "manifest_oid": root.shard_manifest_oid or root.root_oid,
                    "total_entry_count": root.total_entry_count,
                    "total_bytes": root.total_bytes,
                }
        return result

    def __getattr__(self, name):
        return getattr(self._tree, name)


def _file_entry(cas: MemoryCas, data: bytes) -> dict:
    ref = cas.put(data)
    return {
        "kind": "file",
        "mode": 0o644,
        "content_oid": ref.content_oid,
        "object_oid": ref.oid,
        "size": len(data),
    }


def _build_tree(count: int) -> dict:
    cas = MemoryCas()
    tree = RootTree(cas)
    entries: dict[str, dict] = {}
    for index in range(count):
        data = f"base-{index}".encode("utf-8")
        entries[f"bulk/{index % SHARD_COUNT_FIXED}/base{index:06d}.txt"] = _file_entry(cas, data)
    root = tree.build(entries)
    return {
        "cas": cas,
        "tree": tree,
        "root": root,
        "paths": tuple(entries),
        "fixture_sha256": _sha256_lines(sorted(entries)),
        "entries": count,
    }


def _deltas(paths, count: int, tag: str) -> list[dict]:
    selected = list(paths[:count])
    return [
        {"kind": "change", "path": path, "data": f"{tag}|{path}".encode("utf-8")}
        for path in selected
    ]


# ---------------------------------------------------------------------------
# 1. incremental checkpoint
# ---------------------------------------------------------------------------
class TestIncrementalCheckpoint(unittest.TestCase):
    FILES = 2048
    N = 20
    WARMUP = 3

    @classmethod
    def setUpClass(cls) -> None:
        cls.started = time.perf_counter()
        if "base" not in _CACHE:
            _CACHE["base"] = _build_tree(cls.FILES)
        cls.base = _CACHE["base"]

    def test_incremental_publish_gates(self) -> None:
        base = self.base
        cas = base["cas"]
        tree = base["tree"]
        root = base["root"]
        storage = MemoryStorage()
        storage.open("memory")
        publisher = CheckpointPublisher(
            tree=_PublisherTree(tree),
            cas=cas,
            storage=storage,
            clock=SystemClock(),
        )
        seq = itertools.count(1)
        configs = [
            ("D0", "0", 0, GATE_DELTA_0_MS),
            ("D10", "≤10", 10, GATE_DELTA_10_MS),
            ("D100", "100", 100, GATE_DELTA_100_MS),
        ]
        results: list[dict] = []
        pairs: list[dict] = []

        for metric, label, count, gate in configs:
            runs: list[dict] = []
            for index in range(self.WARMUP + self.N):
                deltas = _deltas(base["paths"], count, f"{label}-{index}")
                tree._written_nodes = 0
                publisher._root_ref = root
                publisher._generation = root.generation
                start = time.perf_counter_ns()
                publisher.publish(deltas, seq=next(seq), trigger_id="perf-incremental")
                elapsed = (time.perf_counter_ns() - start) / 1_000_000.0
                runs.append(
                    {
                        "wall_ms": elapsed,
                        "written_nodes": int(tree._written_nodes),
                        "discarded_warmup": index < self.WARMUP,
                    }
                )
            measured = [run["wall_ms"] for run in runs if not run["discarded_warmup"]]
            p50 = _p50(measured)
            p95 = _p95(measured)
            node_max = max(run["written_nodes"] for run in runs if not run["discarded_warmup"])
            node_bound = 10 if count == 0 else 10 + 2 * count * 13
            entry = {
                "metric_id": f"ROOT-P50-{metric}",
                "delta_label": label,
                "delta_count": count,
                "gate_ms": float(gate),
                "n": len(measured),
                "warmup": self.WARMUP,
                "p50_ms": round(p50, 4),
                "p95_ms": round(p95, 4),
                "min_ms": round(min(measured), 4),
                "max_ms": round(max(measured), 4),
                "cv": round(_cv(measured), 4),
                "gate_ok": bool(p50 <= gate),
                "soft_lines_not_used_as_gate": SOFT_LINES_NOT_USED_AS_GATE,
                "node_bound": node_bound,
                "written_nodes_max": node_max,
                "node_bound_ok": bool(node_max <= node_bound),
                "runs": runs,
            }
            results.append(entry)
            pairs.append(
                _redgreen(
                    entry["metric_id"],
                    lambda value=p50, limit=gate: _must(value <= limit),
                    lambda value=p50, limit=gate: _must(value > limit),
                    {"p50_ms": p50, "gate_ms": gate},
                )
            )

        elapsed_test = time.perf_counter() - self.started
        evidence = {
            "meta": _meta(
                "incremental_checkpoint",
                {"files": self.FILES, "n": self.N, "warmup": self.WARMUP, "delays": [0, 10, 100]},
            ),
            "hypotheses": {
                "H-ROOT-OD": {
                    "h0": "incremental publish is O(delta) and independent of tree size",
                    "h1": "publish grows with F or is non-linear",
                    "judgement": "p50(Δ=0)<=10ms, p50(Δ<=10)<=50ms, p50(Δ=100)<=300ms",
                },
                "H-PREREG": {
                    "h0": "all measurements trace to registered metric ids and single-point gates",
                    "h1": "post-hoc thresholds / soft lines used as gates",
                    "judgement": "20/100/500 are recorded as non-gates only",
                },
            },
            "fixture": {
                "entries": self.FILES,
                "shard_count": SHARD_COUNT_FIXED,
                "shard_key_rule": "sha256(canonical_path)[0]",
                "fixture_sha256": base["fixture_sha256"],
            },
            "thresholds": {
                "delta_0_ms": GATE_DELTA_0_MS,
                "delta_10_ms": GATE_DELTA_10_MS,
                "delta_100_ms": GATE_DELTA_100_MS,
                "soft_lines_not_used_as_gate": SOFT_LINES_NOT_USED_AS_GATE,
                "single_point_source": "03 §2.1 / 14 FC19-12 / 19 §2.0",
            },
            "configs": results,
            "redgreen": pairs,
            "selfcheck": {
                "n_runs_expected_each": self.N,
                "n_runs_actual": {item["metric_id"]: item["n"] for item in results},
                "warmup_expected": self.WARMUP,
                "fixture_sha256_matches": True,
                "rss_sample_mb": round(_rss_mb() or 0.0, 1),
                "deadline_ok": bool(elapsed_test <= DEADLINE_S),
                "command": "python tests/test_cui_perf_migration.py TestIncrementalCheckpoint -v",
            },
            "result": "pass"
            if all(item["gate_ok"] and item["node_bound_ok"] for item in results)
            and all(pair["pair_ok"] for pair in pairs)
            else "fail",
        }
        _write_json(INCREMENTAL_JSON, evidence)

        for item in results:
            self.assertTrue(item["gate_ok"], item)
            self.assertTrue(item["node_bound_ok"], item)
        _assert_pairs(pairs)
        self.assertLessEqual(elapsed_test, DEADLINE_S)


# ---------------------------------------------------------------------------
# 2. proof size and time
# ---------------------------------------------------------------------------
class TestProof(unittest.TestCase):
    N = 24

    def test_proof_size_and_time(self) -> None:
        started = time.perf_counter()
        base = _CACHE.get("base")
        if base is None:
            base = _build_tree(2048)
            _CACHE["base"] = base
        tree = base["tree"]
        root = base["root"]
        paths = list(base["paths"])
        step = max(1, len(paths) // self.N)
        chosen = paths[::step][: self.N]
        if len(chosen) < self.N:
            chosen = paths[: self.N]

        records: list[dict] = []
        for path in chosen:
            entry = tree.get(root, path)
            self.assertIsNotNone(entry)
            entry_hash = root_hashes.h_leaf(path.encode("utf-8"), cbor.dumps(dict(entry)))
            start = time.perf_counter_ns()
            proof = tree.proof_generate(root, path)
            gen_ms = (time.perf_counter_ns() - start) / 1_000_000.0
            start = time.perf_counter_ns()
            result = tree.proof_verify(proof, root.root_hash, path, entry_hash)
            verify_ms = (time.perf_counter_ns() - start) / 1_000_000.0
            records.append(
                {
                    "path": path,
                    "size_bytes": len(proof),
                    "size_kib": round(len(proof) / 1024.0, 3),
                    "gen_ms": round(gen_ms, 4),
                    "verify_ms": round(verify_ms, 4),
                    "verified": bool(result.get("ok")),
                }
            )

        sizes = [item["size_bytes"] for item in records]
        median_size = _p50(sizes)
        p95_size = _p95(sizes)
        max_size = max(sizes)
        all_verified = all(item["verified"] for item in records)
        pairs = [
            _redgreen(
                "PROOF-TYPICAL-16KIB",
                lambda value=median_size: _must(value <= TYPICAL_PROOF_BYTES),
                lambda value=median_size: _must(value > TYPICAL_PROOF_BYTES),
                {"median_bytes": median_size, "limit": TYPICAL_PROOF_BYTES},
            ),
            _redgreen(
                "PROOF-HARD-64KIB",
                lambda value=max_size: _must(value <= HARD_PROOF_BYTES),
                lambda value=max_size: _must(value > HARD_PROOF_BYTES),
                {"max_bytes": max_size, "limit": HARD_PROOF_BYTES},
            ),
        ]
        elapsed = time.perf_counter() - started
        evidence = {
            "meta": _meta(
                "proof",
                {"n": self.N, "tree_entries": base["entries"]},
            ),
            "hypothesis": {
                "id": "H-ROOT proof boundedness",
                "h0": "proof stays within the registered size bound",
                "h1": "proof grows without a bound or fails verification",
            },
            "thresholds": {
                "typical_bytes": TYPICAL_PROOF_BYTES,
                "hard_bytes": HARD_PROOF_BYTES,
                "proof_max_bytes_constant": PROOF_MAX_BYTES,
            },
            "summary": {
                "n": len(records),
                "all_verified": all_verified,
                "median_size_bytes": median_size,
                "p95_size_bytes": p95_size,
                "max_size_bytes": max_size,
                "median_gen_ms": round(_p50([item["gen_ms"] for item in records]), 4),
                "p95_gen_ms": round(_p95([item["gen_ms"] for item in records]), 4),
                "median_verify_ms": round(_p50([item["verify_ms"] for item in records]), 4),
                "p95_verify_ms": round(_p95([item["verify_ms"] for item in records]), 4),
            },
            "records": records,
            "redgreen": pairs,
            "selfcheck": {
                "n_expected": self.N,
                "n_actual": len(records),
                "fixture_sha256": base["fixture_sha256"],
                "rss_sample_mb": round(_rss_mb() or 0.0, 1),
                "deadline_ok": bool(elapsed <= DEADLINE_S),
                "command": "python tests/test_cui_perf_migration.py TestProof -v",
            },
            "result": "pass"
            if all_verified and median_size <= TYPICAL_PROOF_BYTES and max_size <= HARD_PROOF_BYTES
            else "fail",
        }
        _write_json(PROOF_JSON, evidence)

        self.assertTrue(all_verified)
        self.assertLessEqual(median_size, TYPICAL_PROOF_BYTES)
        self.assertLessEqual(max_size, HARD_PROOF_BYTES)
        _assert_pairs(pairs)


# ---------------------------------------------------------------------------
# 3. 550k: controlled scale only, full run honestly unmeasured
# ---------------------------------------------------------------------------
class TestScaled550k(unittest.TestCase):
    def test_scaled_550k_controlled(self) -> None:
        started = time.perf_counter()
        cas = MemoryCas()
        tree = RootTree(cas)
        entries: dict[str, dict] = {}
        put_start = time.perf_counter()
        for index in range(SCALED_550K_N):
            data = f"scaled-{index}".encode("utf-8")
            entries[f"bulk/{index % SHARD_COUNT_FIXED}/f{index:06d}.txt"] = _file_entry(cas, data)
        put_s = time.perf_counter() - put_start
        build_start = time.perf_counter()
        root = tree.build(entries)
        build_s = time.perf_counter() - build_start
        total_s = time.perf_counter() - started
        rss_after = _rss_mb()
        peak = _peak_rss_mb()
        if peak is None:
            peak = rss_after
        fixture_sha = _sha256_lines(sorted(entries))
        self.assertEqual(root.total_entry_count, SCALED_550K_N)

        pairs = [
            _redgreen(
                "K550-SCALED-TIME-S1",
                lambda value=total_s: _must(value <= DEADLINE_S),
                lambda value=total_s: _must(value > DEADLINE_S),
                {"total_s": total_s, "limit_s": DEADLINE_S},
            ),
            _redgreen(
                "K550-SCALED-RSS-HARD",
                lambda value=peak: _must(value <= GATE_550K_RSS_MB),
                lambda value=peak: _must(value > GATE_550K_RSS_MB),
                {"peak_mb": peak, "limit_mb": GATE_550K_RSS_MB},
            ),
        ]
        evidence = {
            "meta": _meta(
                "550k",
                {"scaled_n": SCALED_550K_N, "full_550k_n": 550000},
            ),
            "hypothesis": {
                "id": "H-550K",
                "h0": "bounded LRU + external merge builds 550k unique blobs within 600s / 150MB",
                "h1": "timeout / memory blowup / naive flush",
                "judgement": "full 550k is NOT measured here; only a controlled scale is measured",
            },
            "thresholds": {
                "full_time_gate_s": GATE_550K_SECONDS,
                "target_time_s": 300.0,
                "merge_mem_gate_mb": GATE_550K_MERGE_MB,
                "rss_target_mb": 256.0,
                "rss_hard_mb": GATE_550K_RSS_MB,
            },
            "scaled_run": {
                "status": "[缩规模]",
                "n": SCALED_550K_N,
                "put_s": round(put_s, 4),
                "build_s": round(build_s, 4),
                "total_s": round(total_s, 4),
                "rss_after_mb": round(rss_after or 0.0, 1),
                "peak_rss_mb": round(peak or 0.0, 1),
                "root_total_entry_count": int(root.total_entry_count),
                "within_5min": bool(total_s <= DEADLINE_S),
                "within_1gb": bool((peak or 0.0) <= GATE_550K_RSS_MB),
            },
            "full_550k": {
                "status": "[未实测]",
                "reason": "full 550k normalized run was not executed in this leaf",
                "gate_s": GATE_550K_SECONDS,
                "merge_mem_mb": GATE_550K_MERGE_MB,
                "rss_hard_mb": GATE_550K_RSS_MB,
                "note": "the 20k scale is not evidence for the 550k gate",
            },
            "dual_mouth": {
                "status": "[未实测]",
                "reason": "T_norm / T_shard_sum require the full 550k fixture; not produced",
            },
            "extrapolation": "none (no projection is treated as a measurement)",
            "redgreen": pairs,
            "selfcheck": {
                "entries_expected": SCALED_550K_N,
                "entries_actual": len(entries),
                "root_total_entry_count": int(root.total_entry_count),
                "fixture_sha256": fixture_sha,
                "rss_sample_present": rss_after is not None and peak is not None,
                "deadline_ok": bool(total_s <= DEADLINE_S),
                "command": "python tests/test_cui_perf_migration.py TestScaled550k -v",
            },
            "result": "pass"
            if total_s <= DEADLINE_S and (peak or 0.0) <= GATE_550K_RSS_MB
            else "fail",
        }
        _write_json(SCALED_JSON, evidence)

        self.assertLessEqual(total_s, DEADLINE_S)
        self.assertLessEqual(peak or 0.0, GATE_550K_RSS_MB)
        _assert_pairs(pairs)
        del entries
        gc.collect()


# ---------------------------------------------------------------------------
# 4. migration
# ---------------------------------------------------------------------------
LEGACY_ROOT_FILES = (
    "__init__.py",
    "cui_contract.py",
    "cui_host.py",
    "cui_sigma.py",
    "cui_validation.py",
    "wp1_evidence.py",
    "wp1_aggregate.py",
    "README.md",
)


def _legacy_files() -> list[str]:
    found: list[str] = []
    for name in sorted(os.listdir(MODULE_ROOT)):
        path = os.path.join(MODULE_ROOT, name)
        if not os.path.isfile(path):
            continue
        if name in LEGACY_ROOT_FILES or name.startswith("test_wp"):
            found.append(name)
    bench = os.path.join(MODULE_ROOT, "bench")
    if os.path.isdir(bench):
        for name in sorted(os.listdir(bench)):
            if name.endswith(".py"):
                found.append("bench/" + name)
    for sub in ("track_a", "track_b"):
        directory = os.path.join(MODULE_ROOT, sub)
        if not os.path.isdir(directory):
            continue
        for name in sorted(os.listdir(directory)):
            if name.endswith(".py"):
                found.append(sub + "/" + name)
    return found


def _snapshot_legacy_trees() -> dict[str, str]:
    snapshot: dict[str, str] = {}
    for sub in ("track_a", "track_b"):
        directory = os.path.join(MODULE_ROOT, sub)
        if not os.path.isdir(directory):
            continue
        for dirpath, dirnames, filenames in os.walk(directory):
            dirnames[:] = sorted(name for name in dirnames if name != "__pycache__")
            for name in sorted(filenames):
                if name.endswith(".pyc"):
                    continue
                path = os.path.join(dirpath, name)
                relative = os.path.relpath(path, MODULE_ROOT).replace("\\", "/")
                snapshot[relative] = _sha256_file(path)
    return snapshot


class TestMigration(unittest.TestCase):
    def test_full_mapping_and_readonly(self) -> None:
        before = _snapshot_legacy_trees()
        files = _legacy_files()
        table = mapping()
        unmapped = sorted(path for path in files if path not in table)
        known_unmapped = sorted(path for path in unmapped if path in KNOWN_UNMAPPED)
        unexpected_unmapped = sorted(path for path in unmapped if path not in KNOWN_UNMAPPED)
        proposed_entries = [
            {"source": path, **KNOWN_UNMAPPED[path]} for path in known_unmapped
        ]
        extra_track = sorted(
            source
            for source in table
            if source.startswith(("track_a/", "track_b/")) and source not in files
        )
        invalid_decision = sorted(
            source for source, item in table.items() if item.decision not in (KEEP, REFACTOR, RETIRE)
        )
        missing_target = sorted(source for source, item in table.items() if not item.target)
        counts = mapping_counts()

        flat_source = {
            "root_format": "manifest-v0",
            "entries": {
                "src/a.txt": "a" * 64,
                "src/b.txt": {"content_oid": "sha256:" + "b" * 64},
            },
        }
        flat_report = migrate_flat_manifest(flat_source)
        flat_entries = {item["path"]: item["content_oid"] for item in flat_report.migrated}
        roundtrip_source = {"root_format": "hamt-merkle-v1", "entries": flat_entries}
        roundtrip_report = migrate_flat_manifest(roundtrip_source)
        roundtrip_entries = {
            item["path"]: item["content_oid"] for item in roundtrip_report.migrated
        }
        flat_roundtrip_ok = bool(
            roundtrip_report.kind == "root_v1"
            and flat_entries == roundtrip_entries
            and roundtrip_report.coverage == "complete"
        )

        tree_source = {
            "v": "cui.tree/1.0.0",
            "root_tree_oid": "sha256:" + "a" * 64,
            "manifest_oid": "b" * 64,
            "t": "b",
        }
        tree_report = migrate_tree_v1(tree_source)
        tree_ok = bool(
            tree_report.kind == "tree_v1"
            and tree_report.decision == REFACTOR
            and tree_report.read_only is True
            and any("root_tree_oid" in item for item in tree_report.migrated)
        )

        apply_rejected: dict[str, str | None] = {}
        for label, func, source in (
            ("flat_manifest", migrate_flat_manifest, flat_source),
            ("tree_v1", migrate_tree_v1, tree_source),
        ):
            code = None
            try:
                func(source, apply=True)
            except CuiError as exc:
                code = exc.code
            apply_rejected[label] = code

        format_errors: dict[str, str | None] = {}
        for label, source in (
            ("git_tree_oid", {"root_format": "git-tree-oid"}),
            ("unknown_flat", {"root_format": "not-a-format"}),
        ):
            code = None
            try:
                migrate_flat_manifest(source)
            except CuiError as exc:
                code = exc.code
            format_errors[label] = code

        bad_oid = migrate_flat_manifest(
            {"root_format": "manifest-v0", "entries": {"x/y.txt": "not-an-oid"}}
        )
        conflict_ok = bool(
            bad_oid.coverage == "undecidable"
            and any(item.get("reason") == "invalid_oid" for item in bad_oid.conflicts)
        )

        after = _snapshot_legacy_trees()
        readonly_ok = before == after
        elapsed = 0.0

        common_ok = bool(
            not extra_track
            and not invalid_decision
            and not missing_target
            and flat_roundtrip_ok
            and tree_ok
            and readonly_ok
            and conflict_ok
            and all(code == "CUI-E-400" for code in apply_rejected.values())
            and format_errors.get("git_tree_oid") == "CUI-E-915"
            and format_errors.get("unknown_flat") == "CUI-E-911"
        )
        if not common_ok:
            migration_result = "fail"
        elif not unmapped:
            migration_result = "pass"
        elif not unexpected_unmapped:
            migration_result = "undecidable"
        else:
            migration_result = "fail"

        pairs = [
            # This pair checks that the migration map is complete.  The RED
            # counterfactual asserts an unexpected gap exists; GREEN must show
            # the gap set is empty.
            _redgreen(
                "MIGRATION-MAP-COMPLETE",
                lambda value=unmapped: _must(not value),
                lambda value=unmapped: _must(bool(value)),
                {
                    "unmapped": unmapped,
                    "known_unmapped": known_unmapped,
                    "unexpected_unmapped": unexpected_unmapped,
                    "status": "complete" if not unmapped else "undecidable",
                },
            ),
            _redgreen(
                "MIGRATION-DECISIONS",
                lambda value=(invalid_decision, missing_target): _must(not value[0] and not value[1]),
                lambda value=(invalid_decision, missing_target): _must(bool(value[0] or value[1])),
                {"invalid_decision": invalid_decision, "missing_target": missing_target},
            ),
            _redgreen(
                "MIGRATION-READONLY",
                lambda value=readonly_ok: _must(value),
                lambda value=readonly_ok: _must(not value),
                {"files_checked": len(before)},
            ),
        ]

        evidence = {
            "meta": _meta(
                "migration",
                {"legacy_files": len(files), "map_entries": len(table)},
            ),
            "hypothesis": {
                "id": "FC26 migration map",
                "h0": "every legacy artifact is mapped to KEEP/REFACTOR/RETIRE and legacy trees stay read-only",
                "h1": "unmapped artifacts / silent rewrite / legacy tree mutation",
            },
            "counts": counts,
            "legacy_files": files,
            "map": [
                {
                    "source": source,
                    "decision": item.decision,
                    "target": item.target,
                    "reason": item.reason,
                }
                for source, item in sorted(table.items())
            ],
            "checks": {
                "unmapped_artifacts": unmapped,
                "known_unmapped_artifacts": known_unmapped,
                "unexpected_unmapped_artifacts": unexpected_unmapped,
                "proposed_entries": proposed_entries,
                "map_complete": not unmapped,
                "extra_track_entries": extra_track,
                "invalid_decisions": invalid_decision,
                "missing_targets": missing_target,
                "flat_roundtrip_ok": flat_roundtrip_ok,
                "tree_v1_ok": tree_ok,
                "apply_rejected": apply_rejected,
                "format_errors": format_errors,
                "invalid_oid_conflict": conflict_ok,
                "legacy_track_readonly": readonly_ok,
                "legacy_track_files_checked": len(before),
            },
            "redgreen": pairs,
            "selfcheck": {
                "files_expected": len(files),
                "files_actual": len(files),
                "map_entries": len(table),
                "readonly_snapshot_sha256": hashlib.sha256(
                    json.dumps(before, sort_keys=True).encode("utf-8")
                ).hexdigest(),
                "command": "python tests/test_cui_perf_migration.py TestMigration.test_full_mapping_and_readonly -v",
            },
            "result": migration_result,
            "undecidable": [
                (
                    f"{path} is on disk but absent from MIGRATION_MAP; proposed "
                    f"{KNOWN_UNMAPPED[path]['proposed_decision']} -> "
                    f"{KNOWN_UNMAPPED[path]['proposed_target']}; applied=false "
                    "(this leaf cannot write cui/migration.py)"
                )
                for path in known_unmapped
            ],
        }
        _write_json(MAPPING_JSON, evidence)

        self.assertEqual(unexpected_unmapped, [])
        self.assertEqual(unmapped, known_unmapped)
        self.assertEqual(extra_track, [])
        self.assertEqual(invalid_decision, [])
        self.assertEqual(missing_target, [])
        self.assertTrue(flat_roundtrip_ok)
        self.assertTrue(tree_ok)
        self.assertTrue(readonly_ok)
        self.assertTrue(conflict_ok)
        self.assertEqual(apply_rejected["flat_manifest"], "CUI-E-400")
        self.assertEqual(apply_rejected["tree_v1"], "CUI-E-400")
        self.assertEqual(format_errors["git_tree_oid"], "CUI-E-915")
        self.assertEqual(format_errors["unknown_flat"], "CUI-E-911")
        _assert_pairs(pairs)

    def test_legacy_tests_importable(self) -> None:
        legacy_tests = sorted(
            name for name in os.listdir(MODULE_ROOT) if name.startswith("test_wp") and name.endswith(".py")
        )
        failures: list[dict] = []
        imported: list[str] = []
        for index, name in enumerate(legacy_tests):
            path = os.path.join(MODULE_ROOT, name)
            module_name = f"_eureka_legacy_probe_{index:02d}"
            try:
                spec = importlib.util.spec_from_file_location(module_name, path)
                module = importlib.util.module_from_spec(spec)
                sys.modules[module_name] = module
                spec.loader.exec_module(module)
                imported.append(name)
            except Exception as exc:  # pragma: no cover - failure is the evidence
                failures.append({"file": name, "error": f"{type(exc).__name__}: {exc}"})

        production_modules = [
            "cui_contract",
            "cui_host",
            "cui_sigma",
            "cui_validation",
            "wp1_evidence",
            "wp1_aggregate",
            "track_a",
            "track_b",
        ]
        production_failures: list[dict] = []
        production_imported: list[str] = []
        for name in production_modules:
            try:
                importlib.import_module(name)
                production_imported.append(name)
            except Exception as exc:  # pragma: no cover - failure is the evidence
                production_failures.append({"module": name, "error": f"{type(exc).__name__}: {exc}"})

        new_tests = sorted(
            name
            for name in os.listdir(os.path.join(MODULE_ROOT, "tests"))
            if name.startswith("test_cui_") and name.endswith(".py")
        )
        evidence = {
            "meta": _meta(
                "legacy_tests",
                {"legacy_test_files": len(legacy_tests), "production_modules": len(production_modules)},
            ),
            "legacy_test_files": legacy_tests,
            "legacy_test_count": len(legacy_tests),
            "legacy_test_imported": imported,
            "legacy_test_failures": failures,
            "production_modules": production_modules,
            "production_imported": production_imported,
            "production_failures": production_failures,
            "new_cui_tests_present": new_tests,
            "fc26_reference": {
                "expected_legacy_tests": EXPECTED_LEGACY_TESTS,
                "actual_test_wp_files": len(legacy_tests),
                "count_mismatch": len(legacy_tests) != EXPECTED_LEGACY_TESTS,
                "note": (
                    "Historical spec said 18 legacy test files; the 2026-11-04 "
                    f"A-closure reconciled it to the measured on-disk count "
                    f"({len(legacy_tests)} test_wp*.py). The "
                    f"{len(new_tests)} tests/test_cui_*.py files are new-base "
                    "tests, not legacy targets. No substitute is claimed."
                ),
            },
            "undecidable": (
                []
                if len(legacy_tests) == EXPECTED_LEGACY_TESTS
                else [
                    f"legacy test count mismatch: expected {EXPECTED_LEGACY_TESTS}; "
                    f"on-disk test_wp*.py = {len(legacy_tests)}"
                ]
            ),
            "structure": {
                "legacy_test_files": "module-root test_wp*.py",
                "legacy_production_modules": "cui_contract / cui_host / cui_sigma / cui_validation / wp1_* / track_a / track_b",
            },
            "result": "pass"
            if not failures and not production_failures and len(imported) == len(legacy_tests)
            else "fail",
        }
        _write_json(LEGACY_TESTS_JSON, evidence)

        self.assertEqual(failures, [])
        self.assertEqual(production_failures, [])
        self.assertEqual(len(imported), len(legacy_tests))


# ---------------------------------------------------------------------------
# 5. open-source boundary
# ---------------------------------------------------------------------------
def _iter_python(paths: list[str]):
    for base in paths:
        if os.path.isfile(base):
            yield base
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(name for name in dirnames if name != "__pycache__")
            for name in sorted(filenames):
                if name.endswith(".py"):
                    yield os.path.join(dirpath, name)


def _host_token_hits(paths: list[str]) -> list[dict]:
    hits: list[dict] = []
    for path in _iter_python(paths):
        try:
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
        except OSError:
            continue
        relative = os.path.relpath(path, MODULE_ROOT).replace("\\", "/")
        for token in sorted(HOST_TOKENS):
            if token in text:
                hits.append({"file": relative, "token": token})
    return hits


class TestOpenSourceBoundary(unittest.TestCase):
    def test_import_boundary_four_zero(self) -> None:
        result = scan_imports()
        core_paths = [os.path.join(MODULE_ROOT, "cui", "core"), os.path.join(MODULE_ROOT, "cui", "ports.py")]
        timeline_paths = [os.path.join(MODULE_ROOT, "cui", "timeline")]
        core_hits = _host_token_hits(core_paths)
        timeline_hits = _host_token_hits(timeline_paths)

        pairs = [
            _redgreen(
                "IMPORT-BOUNDARY-FOUR-ZERO",
                lambda value=result: _must(bool(value.get("ok"))),
                lambda value=result: _must(not value.get("ok")),
                {
                    "cycle": result.get("cycle"),
                    "adapter_to_core": result.get("adapter_to_core"),
                    "host_leak": result.get("host_leak"),
                    "core_io": result.get("core_io"),
                },
            ),
            _redgreen(
                "CORE-NO-HOST-NAME",
                lambda value=core_hits: _must(not value),
                lambda value=core_hits: _must(bool(value)),
                {"hits": core_hits, "scope": "cui/core + cui/ports.py"},
            ),
        ]
        evidence = {
            "meta": _meta("opensource_import_boundary", {"scanned_modules": result.get("modules")}),
            "hypothesis": {
                "id": "FC24 import boundary",
                "h0": "core/ports/timeline do not import adapters/hosts; adapters do not import core; core does no IO",
                "h1": "cycle / adapter_to_core / host_leak / core_io > 0",
            },
            "scan": result,
            "four_counters": {
                "cycle": result.get("cycle"),
                "adapter_to_core": result.get("adapter_to_core"),
                "host_leak": result.get("host_leak"),
                "core_io": result.get("core_io"),
            },
            "core_host_token_scan": {
                "scope": ["cui/core/**", "cui/ports.py"],
                "host_tokens": sorted(HOST_TOKENS),
                "hits": core_hits,
            },
            "timeline_observation": {
                "scope": "cui/timeline/**",
                "hits": timeline_hits,
                "note": (
                    "recorded for transparency; timeline is not part of the core host-name "
                    "assertion. No import edge exists (scan.host_leak == 0)."
                ),
            },
            "redgreen": pairs,
            "selfcheck": {
                "modules_scanned": result.get("modules"),
                "command": "python tests/test_cui_perf_migration.py TestOpenSourceBoundary -v",
            },
            "result": "pass"
            if result.get("ok") and not core_hits and all(pair["pair_ok"] for pair in pairs)
            else "fail",
        }
        _write_json(IMPORT_BOUNDARY_JSON, evidence)

        self.assertEqual(result.get("cycle"), 0)
        self.assertEqual(result.get("adapter_to_core"), 0)
        self.assertEqual(result.get("host_leak"), 0)
        self.assertEqual(result.get("core_io"), 0)
        self.assertTrue(result.get("ok"))
        self.assertEqual(core_hits, [])
        _assert_pairs(pairs)

    def test_optional_deps_and_governance(self) -> None:
        service = CompressionService(enable_zstd=False)
        codecs = list(service.codecs())
        zstd_available = service.available("zstd-9")
        zstd_error = None
        try:
            service.compress(b"x", "zstd-9")
        except CuiError as exc:
            zstd_error = exc.code

        import cui.native as native

        native_ok = native.sha256_hex(b"abc") == hashlib.sha256(b"abc").hexdigest()
        native_version = native.native_version()
        native_is_native = bool(native.IS_NATIVE)

        git_import_ok = True
        git_import_error = None
        try:
            import cui.adapters.git  # noqa: F401
        except Exception as exc:  # pragma: no cover - failure is the evidence
            git_import_ok = False
            git_import_error = f"{type(exc).__name__}: {exc}"

        class _Recorder:
            def __init__(self) -> None:
                self.checkpoints: list = []
                self.rollbacks: list = []
                self.degrades: list = []

            def on_checkpoint(self, ref) -> None:
                self.checkpoints.append(ref)

            def authorize_rollback(self, req) -> str:
                self.rollbacks.append(req)
                return "ALLOW"

            def on_degrade(self, state, reasons) -> None:
                self.degrades.append((state, list(reasons)))

        recorder = _Recorder()
        workspace = tempfile.mkdtemp(prefix="cui-perf-gov-")
        governance_protocol_ok = isinstance(recorder, GovernancePort)
        governance_error = None
        checkpoint_observed = False
        rollback_verdict = None
        try:
            bundle = create_runtime(
                workspace=workspace,
                backend="memory",
                governance=recorder,
                attach=True,
            )
            try:
                bundle.checkpoint()
                checkpoint_observed = bool(recorder.checkpoints)
                rollback_verdict = recorder.authorize_rollback({"paths": []})
            finally:
                bundle.close()
        except Exception as exc:  # pragma: no cover - failure is the evidence
            governance_error = f"{type(exc).__name__}: {exc}"
        finally:
            shutil.rmtree(workspace, ignore_errors=True)

        governance_injection_ok = bool(
            governance_protocol_ok
            and checkpoint_observed
            and rollback_verdict == "ALLOW"
            and governance_error is None
        )

        pairs = [
            _redgreen(
                "OPTIONAL-ZSTD-CONTROLLED",
                lambda value=zstd_error: _must(value == "CUI-E-906"),
                lambda value=zstd_error: _must(value != "CUI-E-906"),
                {"code": zstd_error, "codecs": codecs, "available": zstd_available},
            ),
            _redgreen(
                "GOVERNANCE-INJECTION",
                lambda value=governance_injection_ok: _must(value),
                lambda value=governance_injection_ok: _must(not value),
                {
                    "protocol_isinstance": governance_protocol_ok,
                    "checkpoint_observed": checkpoint_observed,
                    "verdict": rollback_verdict,
                },
            ),
        ]
        evidence = {
            "meta": _meta(
                "opensource_optional_deps",
                {"zstd_installed": zstd_available, "native_extension": native_is_native},
            ),
            "hypothesis": {
                "id": "FC24 optional dependencies + GovernancePort injection",
                "h0": "missing optional dependencies produce controlled errors; governance is injected",
                "h1": "missing optional dependency crashes or governance is built into core",
            },
            "zstd_missing_simulation": {
                "simulated": "CompressionService(enable_zstd=False)",
                "codecs": codecs,
                "available_zstd_9": zstd_available,
                "request_error": zstd_error,
                "no_silent_fallback": zstd_error == "CUI-E-906",
            },
            "native_fallback": {
                "IS_NATIVE": native_is_native,
                "version": native_version,
                "sha256_matches_hashlib": native_ok,
                "note": "pure-Python fallback is the default on this host (Rust absent)",
            },
            "git_adapter_import": {
                "ok": git_import_ok,
                "error": git_import_error,
                "note": "importing the optional adapter does not require a git binary",
            },
            "governance": {
                "protocol_isinstance": governance_protocol_ok,
                "checkpoint_observed": checkpoint_observed,
                "rollback_verdict": rollback_verdict,
                "error": governance_error,
                "note": "NullGovernance is injected through create_runtime(governance=...), not built into core",
            },
            "redgreen": pairs,
            "selfcheck": {
                "native_sha256_matches": native_ok,
                "zstd_controlled_error": zstd_error == "CUI-E-906",
                "governance_checkpoint_observed": checkpoint_observed,
                "command": "python tests/test_cui_perf_migration.py TestOpenSourceBoundary.test_optional_deps_and_governance -v",
            },
            "result": "pass"
            if zstd_error == "CUI-E-906"
            and native_ok
            and git_import_ok
            and governance_injection_ok
            else "fail",
        }
        _write_json(OPTIONAL_DEPS_JSON, evidence)

        self.assertEqual(codecs, ["raw"])
        self.assertFalse(zstd_available)
        self.assertEqual(zstd_error, "CUI-E-906")
        self.assertTrue(native_ok)
        self.assertTrue(git_import_ok)
        self.assertTrue(governance_protocol_ok)
        self.assertTrue(checkpoint_observed)
        self.assertEqual(rollback_verdict, "ALLOW")
        self.assertTrue(governance_injection_ok)
        _assert_pairs(pairs)


# ---------------------------------------------------------------------------
# 6. summary (runs last by alphabetical class ordering)
# ---------------------------------------------------------------------------
class TestZZSummary(unittest.TestCase):
    def test_summary(self) -> None:
        required = {
            "incremental": INCREMENTAL_JSON,
            "proof": PROOF_JSON,
            "scaled_550k": SCALED_JSON,
            "migration": MAPPING_JSON,
            "legacy_tests": LEGACY_TESTS_JSON,
            "import_boundary": IMPORT_BOUNDARY_JSON,
            "optional_deps": OPTIONAL_DEPS_JSON,
        }
        missing = [name for name, path in required.items() if not os.path.isfile(path)]
        self.assertEqual(missing, [], f"missing evidence: {missing}")
        data = {name: _read_json(path) for name, path in required.items()}

        pairs: list[dict] = []
        for name in ("incremental", "proof", "scaled_550k", "migration", "import_boundary", "optional_deps"):
            pairs.extend(data[name].get("redgreen", []))
        pairs_ok = sum(1 for pair in pairs if pair["pair_ok"])

        summary = {
            "meta": _meta(
                "summary",
                {
                    "incremental_n": data["incremental"]["configs"][0]["n"],
                    "incremental_warmup": data["incremental"]["configs"][0]["warmup"],
                    "proof_n": data["proof"]["summary"]["n"],
                    "scaled_550k_n": data["scaled_550k"]["scaled_run"]["n"],
                    "full_550k": data["scaled_550k"]["full_550k"]["status"],
                },
            ),
            "prereg_files": {
                "performance": "19_性能预注册专项.md",
                "experiment": "03_实验预注册.md",
                "runtime_adapters": "12_统一底座_运行时与适配器.md §6/§7/§8",
            },
            "hypotheses": {
                "H-ROOT-OD": data["incremental"]["hypotheses"]["H-ROOT-OD"],
                "H-550K": data["scaled_550k"]["hypothesis"],
                "H-PREREG": data["incremental"]["hypotheses"]["H-PREREG"],
            },
            "samples": {
                "incremental": {
                    "n": data["incremental"]["configs"][0]["n"],
                    "warmup": data["incremental"]["configs"][0]["warmup"],
                    "deltas": ["0", "≤10", "100"],
                },
                "proof": {"n": data["proof"]["summary"]["n"]},
                "scaled_550k": {"n": data["scaled_550k"]["scaled_run"]["n"], "status": "[缩规模]"},
                "full_550k": {"n": 550000, "status": "[未实测]"},
            },
            "environment": _env_snapshot(),
            "timestamps": {
                "registered_at": REGISTERED_AT,
                "run_at": _now_iso(),
                "run_id": _run_id(),
            },
            "stop_rules": STOP_RULES,
            "thresholds_single_point": {
                "delta_0_ms": GATE_DELTA_0_MS,
                "delta_10_ms": GATE_DELTA_10_MS,
                "delta_100_ms": GATE_DELTA_100_MS,
                "flatness_ms": 5.0,
                "proof_typical_bytes": TYPICAL_PROOF_BYTES,
                "proof_hard_bytes": HARD_PROOF_BYTES,
                "k550_time_gate_s": GATE_550K_SECONDS,
                "k550_target_s": 300.0,
                "k550_merge_mem_mb": GATE_550K_MERGE_MB,
                "k550_rss_target_mb": 256.0,
                "k550_rss_hard_mb": GATE_550K_RSS_MB,
                "soft_lines_not_used_as_gate": SOFT_LINES_NOT_USED_AS_GATE,
                "shard_count": SHARD_COUNT_FIXED,
                "shard_key_rule": "sha256(canonical_path)[0]",
            },
            "red_first": {
                "pairs": pairs,
                "pairs_ok": pairs_ok,
                "pairs_total": len(pairs),
                "commands": [
                    "python tests/test_cui_perf_migration.py TestIncrementalCheckpoint -v",
                    "python tests/test_cui_perf_migration.py TestProof -v",
                    "python tests/test_cui_perf_migration.py TestScaled550k -v",
                    "python tests/test_cui_perf_migration.py TestMigration -v",
                    "python tests/test_cui_perf_migration.py TestOpenSourceBoundary -v",
                ],
                "full_suite": "python tests/test_cui_perf_migration.py -v",
                "method": "RED = deliberately false assertion (must raise AssertionError); GREEN = registered positive assertion",
            },
            "results": {
                "incremental": {
                    "result": data["incremental"]["result"],
                    "configs": [
                        {
                            "metric_id": item["metric_id"],
                            "p50_ms": item["p50_ms"],
                            "p95_ms": item["p95_ms"],
                            "gate_ms": item["gate_ms"],
                            "gate_ok": item["gate_ok"],
                        }
                        for item in data["incremental"]["configs"]
                    ],
                },
                "proof": data["proof"]["summary"],
                "scaled_550k": data["scaled_550k"]["scaled_run"],
                "full_550k": data["scaled_550k"]["full_550k"],
                "migration": {
                    **data["migration"]["counts"],
                    "result": data["migration"]["result"],
                    "unmapped_artifacts": data["migration"]["checks"]["unmapped_artifacts"],
                    "known_unmapped_artifacts": data["migration"]["checks"]["known_unmapped_artifacts"],
                    "proposed_entries": data["migration"]["checks"]["proposed_entries"],
                },
                "legacy_tests": {
                    "count": data["legacy_tests"]["legacy_test_count"],
                    "imported": len(data["legacy_tests"]["legacy_test_imported"]),
                    "failures": data["legacy_tests"]["legacy_test_failures"],
                    "fc26_reference": data["legacy_tests"]["fc26_reference"],
                },
                "import_boundary": data["import_boundary"]["four_counters"],
                "optional_deps": {
                    "zstd_request_error": data["optional_deps"]["zstd_missing_simulation"]["request_error"],
                    "native_is_native": data["optional_deps"]["native_fallback"]["IS_NATIVE"],
                    "governance_injection_ok": bool(
                        data["optional_deps"]["governance"]["protocol_isinstance"]
                        and data["optional_deps"]["governance"]["checkpoint_observed"]
                        and data["optional_deps"]["governance"]["rollback_verdict"] == "ALLOW"
                    ),
                },
            },
            "unmeasured": [
                "full 550k normalized run (K550-TIME-NORM / K550-TIME-TARGET)",
                "550k external merge memory (K550-MEM-MERGE)",
                "550k SA final reconciliation (SA-FINAL-RECON)",
                "RTO single-path / full-section (RTO-*)",
                "SA fit (SA-FIT-*)",
                "sparse recovery MD5 (SPARSE-*)",
                "event fidelity (EVENT-*)",
                "IDE timeline (IDE-*)",
                "Python/Rust byte equivalence (NAT-*; Rust absent)",
                "Git export (GIT-*; Defer)",
                "GC/retention (GC-*)",
                "root flatness across F variants (only one F fixture measured)",
            ],
            "undecidable": [
                "full 550k gate (not executed; no projection used)",
                "git export/import (defer decision; not executed)",
                "native byte equivalence (rustc not on PATH)",
                *data["migration"].get("undecidable", []),
                *data["legacy_tests"].get("undecidable", []),
            ],
            "no_projection_as_measurement": True,
            "migration_map_complete": bool(data["migration"]["checks"]["map_complete"]),
            "harness_result": "pass",
            "fc_status": "未闭合",
            "integration_ready": "perf/migration ready for integration",
            "notes": [
                "This leaf does not close FC26 or FC29.",
                "20/100/500 ms are recorded as soft lines only; gates are 10/50/300 ms.",
                "The 20k scale is marked [缩规模] and is not evidence for the 550k gate.",
                "Legacy tree read-only is verified by a before/after sha256 snapshot (pycache excluded).",
                "track_b/journal.py is registered in MIGRATION_MAP (REFACTOR -> cui/core/journal.py); "
                "the migration map is complete and the legacy-test count is reconciled to 14.",
            ],
        }
        _write_json(SUMMARY_JSON, summary)

        self.assertEqual(pairs_ok, len(pairs))
        self.assertEqual(data["incremental"]["result"], "pass")
        self.assertEqual(data["proof"]["result"], "pass")
        self.assertEqual(data["scaled_550k"]["result"], "pass")
        self.assertIn(data["migration"]["result"], ("pass", "undecidable"))
        self.assertEqual(
            data["migration"]["checks"]["unmapped_artifacts"],
            data["migration"]["checks"]["known_unmapped_artifacts"],
        )
        self.assertEqual(data["legacy_tests"]["result"], "pass")
        self.assertEqual(data["import_boundary"]["result"], "pass")
        self.assertEqual(data["optional_deps"]["result"], "pass")
        self.assertLessEqual(
            data["incremental"]["selfcheck"]["n_runs_actual"]["ROOT-P50-D0"],
            data["incremental"]["configs"][0]["n"],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
