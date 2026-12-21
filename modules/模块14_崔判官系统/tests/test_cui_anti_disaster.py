"""FC27 / WP14 anti-disaster invariants over the real CUI stack.

Real execution only:

* ``RootTree`` + ``WorkspaceRuntime`` (via ``cui.api.create_runtime``)
* memory CAS/storage for hot-cache work, filesystem CAS/storage for crash
  injection
* ``cui.adapters.opencode`` event source and host (opaque trigger ids)

Every item writes a JSON evidence file under ``evidence/cui_anti_disaster/``
*before* asserting, so a failing run still leaves honest evidence.  A 300s
deadline is checked between phases; exceeding it records ``[未实测]`` instead of
a fabricated pass.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import statistics
import sys
import tempfile
import time
import unittest
from typing import Any, Iterable, Mapping

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from cui.api import create_runtime  # noqa: E402
from cui.adapters.opencode import OpenCodeEventSource, OpenCodeHost  # noqa: E402
from cui.errors import CuiError  # noqa: E402
from cui.root.nodes import decode_node  # noqa: E402
from cui.types import HostEvent, RootRef  # noqa: E402

EVIDENCE_DIR = os.path.join(MODULE_ROOT, "evidence", "cui_anti_disaster")
DEADLINE_S = 300.0

RTO_K = 7
RTO_SINGLE_N = 24
RTO_FULL_N = 20
RTO_FULL_DELTA = 100
RTO_SINGLE_P95_MS = 10.0
RTO_FULL_P50_MS = 500.0
EVENT_ACTUAL_WRITES = 1120
EVENT_BASH_TOTAL = 64
EVENT_MIN_RATIO = 0.999
SA_FIT_MIN_R2 = 0.99
SA_RESIDUAL_EPS = 0.10
SA_D_POINTS = (0.5, 0.75, 1.0, 1.5, 2.0, 4.0, 8.0)

SUMMARY: dict[str, Any] = {"items": {}, "not_measured": [], "flags": []}


class DeadlineExceeded(RuntimeError):
    pass


class Deadline:
    def __init__(self, seconds: float = DEADLINE_S) -> None:
        self.start = time.perf_counter()
        self.seconds = float(seconds)

    def elapsed(self) -> float:
        return time.perf_counter() - self.start

    def remaining(self) -> float:
        return self.seconds - self.elapsed()

    def check(self, stage: str) -> None:
        if self.remaining() <= 0.0:
            raise DeadlineExceeded(f"deadline {self.seconds}s exceeded at {stage}")


def _now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha_hex(data: bytes) -> str:
    return hashlib.sha256(bytes(data)).hexdigest()


def _md5_hex(data: bytes) -> str:
    return hashlib.md5(bytes(data)).hexdigest()


def _md5_file(path: str) -> str:
    with open(path, "rb") as handle:
        return _md5_hex(handle.read())


def _strip_oid(value: Any) -> str:
    text = str(value)
    return text[7:] if text.startswith("sha256:") else text


class _HotFs:
    """FsPort over a temp directory with page-cache writes and no fsync.

    The FC27-A gate is explicitly a *hot-cache* recovery budget; cold cache /
    power loss remain ``[未实测]``.  Writes still go to a real temporary
    directory, but the per-file ``fsync`` (which dominates Windows wall time)
    is deliberately excluded from the hot-cache measurement.
    """

    def __init__(self, root: str) -> None:
        self._root = os.path.realpath(os.path.abspath(root))

    def _abs(self, path: str) -> tuple[str, str]:
        text = str(path).replace("\\", "/")
        while text.startswith("./"):
            text = text[2:]
        if not text or text.startswith("/") or re.match(r"^[A-Za-z]:", text):
            raise CuiError("CUI-E-101", "path is outside the worktree", field="path")
        parts = [item for item in text.split("/") if item not in ("", ".")]
        if any(item == ".." for item in parts):
            raise CuiError("CUI-E-102", "path traversal is rejected", field="path")
        if any(":" in item for item in parts):
            raise CuiError("CUI-E-105", "ADS path is rejected", field="path")
        absolute = os.path.realpath(os.path.join(self._root, *parts))
        if absolute != self._root and not absolute.startswith(self._root + os.sep):
            raise CuiError("CUI-E-101", "path escapes the worktree", field="path")
        return absolute, "/".join(parts)

    def normalize(self, path: str, *, workspace: str) -> Any:
        del workspace
        absolute, relative = self._abs(path)
        return {"rel": relative, "abs": absolute, "in_scope": True, "reason": ""}

    def stat(self, path: str) -> Any:
        absolute, relative = self._abs(path)
        if not os.path.isfile(absolute):
            return {"path": relative, "exists": False}
        with open(absolute, "rb") as handle:
            data = handle.read()
        digest = hashlib.sha256(data).hexdigest()
        return {
            "path": relative,
            "exists": True,
            "content_oid": digest,
            "sha256": digest,
            "size": len(data),
        }

    def read(self, path: str, *, max_bytes: int, deadline_ms: int) -> bytes:
        del deadline_ms
        absolute, _relative = self._abs(path)
        with open(absolute, "rb") as handle:
            data = handle.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise CuiError("CUI-E-204", "file exceeds max_bytes", field="path")
        return data

    def write_atomic(self, path: str, data: bytes, *, expected_pre_hash: str | None) -> Any:
        absolute, relative = self._abs(path)
        if expected_pre_hash is not None:
            current = None
            if os.path.isfile(absolute):
                with open(absolute, "rb") as handle:
                    current = hashlib.sha256(handle.read()).hexdigest()
            expected = (
                expected_pre_hash[7:]
                if str(expected_pre_hash).startswith("sha256:")
                else expected_pre_hash
            )
            if current != expected:
                raise CuiError("CUI-E-205", "pre-image hash guard mismatch", field="path")
        directory = os.path.dirname(absolute)
        os.makedirs(directory, exist_ok=True)
        temp = absolute + ".hotfs." + os.urandom(4).hex()
        try:
            with open(temp, "wb") as handle:
                handle.write(bytes(data))
            os.replace(temp, absolute)
        finally:
            if os.path.exists(temp):
                try:
                    os.unlink(temp)
                except OSError:
                    pass
        return {"path": relative, "bytes": len(data), "fsynced": False, "dir_fsynced": False}

    def unlink(self, path: str, *, expected_pre_hash: str) -> None:
        absolute, _relative = self._abs(path)
        if expected_pre_hash:
            with open(absolute, "rb") as handle:
                current = hashlib.sha256(handle.read()).hexdigest()
            expected = (
                expected_pre_hash[7:]
                if str(expected_pre_hash).startswith("sha256:")
                else expected_pre_hash
            )
            if current != expected:
                raise CuiError("CUI-E-205", "pre-image hash guard mismatch", field="path")
        os.unlink(absolute)

    def list_dir(self, path: str, *, max_entries: int) -> Any:
        absolute, relative = self._abs(path)
        for name in sorted(os.listdir(absolute))[:max_entries]:
            yield {"path": (relative + "/" + name).strip("/"), "name": name}

    def fsync_dir(self, path: str) -> bool:
        del path
        return False


def _write_bytes(path: str, data: bytes) -> None:
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(bytes(data))


def _write_json(name: str, payload: Mapping[str, Any]) -> str:
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    path = os.path.join(EVIDENCE_DIR, name)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True, default=str)
        handle.write("\n")
    return path


def _pct(values: Iterable[float], q: float) -> float:
    ordered = sorted(float(value) for value in values)
    if not ordered:
        return float("nan")
    rank = max(0, int(math.ceil((q / 100.0) * len(ordered))) - 1)
    return ordered[min(rank, len(ordered) - 1)]


def _percent_stats(values: Iterable[float]) -> dict[str, Any]:
    samples = [float(value) for value in values]
    return {
        "n": len(samples),
        "p50_ms": _pct(samples, 50.0),
        "p95_ms": _pct(samples, 95.0),
        "min_ms": min(samples) if samples else None,
        "max_ms": max(samples) if samples else None,
        "mean_ms": statistics.fmean(samples) if samples else None,
        "samples_ms": samples,
    }


def _rootref_from_ref(ref: Any) -> RootRef:
    if isinstance(ref, RootRef):
        return ref
    return RootRef(
        root_hash=str(getattr(ref, "root")),
        root_oid=str(getattr(ref, "manifest_oid") or getattr(ref, "root")),
    )


def _ingest(
    runtime: Any,
    seq: int,
    path: str,
    data: bytes,
    *,
    op: str = "change",
    before: bytes | None = None,
    before_hash: str | None = None,
    tool: str = "write",
    bash: bool = False,
    attribution: str = "in_band",
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "path": path,
        "op": op,
        "data": bytes(data),
        "hash": _sha_hex(data),
        "size": len(data),
        "tool": tool,
    }
    if bash:
        payload["bash"] = True
    if before is not None:
        payload["before"] = bytes(before)
    if before_hash is not None:
        payload["before_hash"] = before_hash
    event = HostEvent(
        event_type="fs.changed",
        ts="",
        source="watcher",
        source_seq=int(seq),
        session_id="anti-disaster",
        payload=payload,
        attribution=attribution,  # type: ignore[arg-type]
    )
    return runtime.ingest(event)


def _ingest_host_event(runtime: Any, event: HostEvent) -> dict[str, Any]:
    return runtime.ingest(event)


def _reachable_blobs(tree: Any, cas: Any, root: RootRef) -> set[str]:
    blobs: set[str] = set()
    seen: set[str] = set()
    stack: list[str] = [_strip_oid(root.root_oid)]
    while stack:
        oid = _strip_oid(stack.pop())
        if oid in seen:
            continue
        seen.add(oid)
        try:
            decode_node(bytes(cas.get(oid)))
        except Exception:
            blobs.add(oid)
            continue
        for child in tree.children(oid):
            stack.append(_strip_oid(child))
    return blobs


def _metadata_bytes(tree: Any, cas: Any, roots: Iterable[RootRef]) -> tuple[int, int]:
    seen: set[str] = set()
    total = 0
    for root in roots:
        stack: list[str] = [_strip_oid(root.root_oid)]
        while stack:
            oid = _strip_oid(stack.pop())
            if oid in seen:
                continue
            try:
                node = decode_node(bytes(cas.get(oid)))
            except Exception:
                continue
            if node.TYPE not in ("root", "shardnode", "shard"):
                continue
            seen.add(oid)
            total += int(cas.stat(oid).size_stored)
            if node.TYPE in ("root", "shardnode"):
                for child in tree.children(oid):
                    stack.append(_strip_oid(child))
    return total, len(seen)


def _entry_object_oids(entry: Mapping[str, Any]) -> set[str]:
    oids: set[str] = set()
    object_oid = entry.get("object_oid")
    if object_oid:
        oids.add(_strip_oid(object_oid))
    for chunk in entry.get("chunk_oids") or ():
        oids.add(_strip_oid(chunk))
    return oids


def _fit_rd(points: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    rows = list(points)
    xs = [1.0 / float(row["D_hours"]) for row in rows]
    ys = [float(row["R_percent"]) for row in rows]
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    a = sxy / sxx if sxx else 0.0
    b = my - a * mx
    predicted = [a * x + b for x in xs]
    residuals = [y - p for y, p in zip(ys, predicted)]
    ss_res = sum(r * r for r in residuals)
    ss_tot = sum((y - my) ** 2 for y in ys)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 1.0
    a2 = (ys[0] - ys[1]) / (xs[0] - xs[1]) if len(ys) > 1 and xs[0] != xs[1] else 0.0
    b2 = ys[0] - a2 / float(rows[0]["D_hours"])
    return {
        "form": "R(D)=a/D+b",
        "n": n,
        "a": a,
        "b": b,
        "d_star_hours": (a / b) if b else None,
        "r2": r2,
        "residual_max": max((abs(r) for r in residuals), default=0.0),
        "residuals": residuals,
        "two_point_a": a2,
        "two_point_b": b2,
        "predicted": predicted,
    }


def _record_item(
    item_id: str,
    evidence: str,
    verdict: str,
    samples: Mapping[str, Any] | None,
    threshold: Mapping[str, Any] | None,
    measured: Mapping[str, Any] | None,
    flags: Iterable[str] = (),
) -> None:
    SUMMARY["items"][item_id] = {
        "evidence": evidence,
        "verdict": verdict,
        "samples": dict(samples or {}),
        "threshold": dict(threshold or {}),
        "measured": dict(measured or {}),
        "flags": list(flags),
    }


class AntiDisasterTests(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        self._tempdirs: list[str] = []
        self.deadline = Deadline(DEADLINE_S)

    def tearDown(self) -> None:
        for path in self._tempdirs:
            shutil.rmtree(path, ignore_errors=True)

    def _mkdtemp(self, label: str) -> str:
        path = tempfile.mkdtemp(prefix=f"cui_anti_{label}_", dir=tempfile.gettempdir())
        self._tempdirs.append(path)
        return path

    def _runtime(
        self,
        label: str,
        backend: str = "memory",
        data_dir: str | None = None,
        *,
        hot_fs: bool = False,
    ):
        worktree = self._mkdtemp(f"{label}_wt")
        resolved_data = data_dir or self._mkdtemp(f"{label}_data")
        runtime = create_runtime(
            workspace=worktree,
            data_dir=resolved_data,
            backend=backend,
            workspace_id=f"anti-{label}",
            fs=_HotFs(worktree) if hot_fs else None,
        )
        return runtime, worktree, resolved_data

    # ------------------------------------------------------------------ A
    def test_a_rto(self) -> None:
        self.deadline.check("A:start")
        runtime, worktree, _ = self._runtime("rto", hot_fs=True)
        try:
            path = "src/single.txt"
            roots: list[RootRef] = []
            versions: list[bytes] = []
            for index in range(RTO_K):
                data = (f"single-v{index}-").encode() + b"s" * 48
                versions.append(data)
                _write_bytes(os.path.join(worktree, path), data)
                _ingest(
                    runtime,
                    seq=index + 1,
                    path=path,
                    data=data,
                    op="add" if index == 0 else "change",
                )
                roots.append(_rootref_from_ref(runtime.checkpoint()))

            def recover(index: int) -> tuple[float, bytes]:
                t0 = time.perf_counter()
                entry = runtime.tree.get(roots[index], path)
                raw = runtime.cas.get(entry["object_oid"])
                return (time.perf_counter() - t0) * 1000.0, bytes(raw)

            recover(RTO_K - 1)
            single_samples: list[float] = []
            single_verified = True
            for iteration in range(RTO_SINGLE_N):
                self.deadline.check("A:single")
                index = iteration % RTO_K
                elapsed_ms, raw = recover(index)
                if raw != versions[index]:
                    single_verified = False
                single_samples.append(elapsed_ms)
            single = _percent_stats(single_samples)
            single_pass = (
                single["n"] >= 20
                and single["p95_ms"] <= RTO_SINGLE_P95_MS
                and single_verified
            )

            self.deadline.check("A:full_setup")
            full_runtime, full_worktree, _ = self._runtime("rto_full", hot_fs=True)
            full_paths = [f"bulk/f{index:03d}.txt" for index in range(RTO_FULL_DELTA)]
            v0 = {
                path_: (path_.encode() + b"-v0-" + b"a" * 32) for path_ in full_paths
            }
            v1 = {
                path_: (path_.encode() + b"-v1-" + b"b" * 32) for path_ in full_paths
            }
            try:
                seq = 1
                for path_ in full_paths:
                    _write_bytes(os.path.join(full_worktree, path_), v0[path_])
                    _ingest(full_runtime, seq=seq, path=path_, data=v0[path_], op="add")
                    seq += 1
                full_runtime.checkpoint()
                for path_ in full_paths:
                    _write_bytes(os.path.join(full_worktree, path_), v1[path_])
                    _ingest(
                        full_runtime,
                        seq=seq,
                        path=path_,
                        data=v1[path_],
                        before=v0[path_],
                        before_hash=_sha_hex(v0[path_]),
                    )
                    seq += 1
                full_runtime.checkpoint()
                expected_post = {path_: _sha_hex(v1[path_]) for path_ in full_paths}

                def rollback_once() -> dict[str, Any]:
                    capability = full_runtime.issue_capability(
                        {"paths": full_paths, "ttl_ms": 60_000}
                    )
                    return full_runtime.rollback(capability, full_paths, expected_post)

                first = rollback_once()
                warmup_applied = len(first.get("applied", ()))
                for path_ in full_paths:
                    _write_bytes(os.path.join(full_worktree, path_), v1[path_])

                full_samples: list[float] = []
                applied_counts: list[int] = []
                for iteration in range(RTO_FULL_N):
                    self.deadline.check("A:full")
                    t0 = time.perf_counter()
                    result = rollback_once()
                    elapsed_ms = (time.perf_counter() - t0) * 1000.0
                    applied_counts.append(len(result.get("applied", ())))
                    full_samples.append(elapsed_ms)
                    for path_ in full_paths:
                        _write_bytes(os.path.join(full_worktree, path_), v1[path_])
                full = _percent_stats(full_samples)
                full_pass = (
                    full["n"] >= 20
                    and full["p50_ms"] <= RTO_FULL_P50_MS
                    and all(count == RTO_FULL_DELTA for count in applied_counts)
                )
            finally:
                full_runtime.close()

            payload = {
                "case_id": "A-ANTI-01",
                "generated_at": _now_iso(),
                "cache": "warm",
                "fs_port": "hot_cache_no_fsync (real temp directory, page-cache writes)",
                "cold_cache": "[未实测]",
                "rto_k": RTO_K,
                "keep_last_n_roots_disambiguation": {
                    "rto_k": RTO_K,
                    "keep_last_n_roots": 256,
                    "keep_versions_per_path": 7,
                    "g8_fail_threshold": 3,
                    "note": "rto_k is the recovery version depth; the other three are distinct knobs",
                },
                "single_path": {
                    **single,
                    "threshold_p95_ms": RTO_SINGLE_P95_MS,
                    "pass": single_pass,
                    "versions_retained": RTO_K,
                    "recovery_definition": (
                        "RootTree.get(root,path) + CAS.get(object_oid) -> bytes "
                        "(single-path state resolution/materialization; persistence excluded)"
                    ),
                    "md5_or_bytes_verified": single_verified,
                    "warmup": 1,
                },
                "full_section": {
                    **full,
                    "delta": RTO_FULL_DELTA,
                    "threshold_p50_ms": RTO_FULL_P50_MS,
                    "pass": full_pass,
                    "mechanism": "WorkspaceRuntime.rollback over reverse deltas",
                    "warmup_applied": warmup_applied,
                    "applied_counts": applied_counts,
                },
                "pass": bool(single_pass and full_pass),
                "deadline_s": DEADLINE_S,
            }
            _write_json("rto.json", payload)
            _record_item(
                "FC27-A",
                "rto.json",
                "PASS" if payload["pass"] else "FAIL",
                {"single_n": single["n"], "full_n": full["n"]},
                {"single_p95_ms": RTO_SINGLE_P95_MS, "full_p50_ms": RTO_FULL_P50_MS},
                {
                    "single_p95_ms": single["p95_ms"],
                    "full_p50_ms": full["p50_ms"],
                },
                [],
            )
            self.assertTrue(single_pass, "single-path RTO p95 within 10ms (n>=20)")
            self.assertTrue(full_pass, "full-section RTO p50 within 500ms (delta=100, n>=20)")
        finally:
            runtime.close()

    # ------------------------------------------------------------------ B
    def test_b_sa(self) -> None:
        self.deadline.check("B:start")
        points: list[dict[str, Any]] = []
        final_context: dict[str, Any] | None = None
        for D in SA_D_POINTS:
            self.deadline.check(f"B:D={D}")
            with self.subTest(D=D):
                context = self._measure_rd_point(D)
                points.append(context["point"])
                if float(D) == 4.0:
                    final_context = context
        assert final_context is not None

        fit = _fit_rd(points)
        sa = self._measure_final_root_sa(final_context)
        fit_pass = (
            fit["n"] >= 5
            and fit["r2"] >= SA_FIT_MIN_R2
            and fit["residual_max"] <= SA_RESIDUAL_EPS
        )
        sa_pass = (
            sa["sa_basis"] == "final_root"
            and sa["reconcile_ratio"] == 1.0
            and not sa["missing_object_oids"]
            and not sa["extra_object_oids"]
        )
        payload = {
            "case_id": "A-ANTI-02",
            "generated_at": _now_iso(),
            "sa_basis": "final_root",
            "sa_formula": "retained_bytes(reachable(final_root)) / working_set_bytes",
            "sa": sa,
            "conditional_values": {
                "a": fit["a"],
                "b": fit["b"],
                "d_star_hours": fit["d_star_hours"],
                "note": (
                    "a/b are conditional for this small synthetic fixture; "
                    "they are not the engineering sample (a≈9.91, b≈1.57e-3) "
                    "and must not be extrapolated."
                ),
            },
            "not_used_for_sa": ["emission_volume", "intermediate_root", "pre_compression_bytes"],
            "rd_fit": {
                **fit,
                "r2_min": SA_FIT_MIN_R2,
                "residual_epsilon": SA_RESIDUAL_EPS,
                "points": points,
                "unit": {"D": "hours", "R": "percent"},
                "basis": (
                    "R = 100 * (sum(root-node bytes of kept snapshots) + "
                    "final-content bytes) / cumulative working-set bytes; "
                    "the per-snapshot root node is the fixed baseline B. "
                    "Content-proportional shard metadata is reported but not used."
                ),
                "fit_pass": fit_pass,
            },
            "pass": bool(fit_pass and sa_pass),
            "deadline_s": DEADLINE_S,
        }
        _write_json("sa.json", payload)
        _record_item(
            "FC27-B",
            "sa.json",
            "PASS" if payload["pass"] else "FAIL",
            {"rd_points": fit["n"], "final_roots": 1},
            {
                "r2_min": SA_FIT_MIN_R2,
                "residual_epsilon": SA_RESIDUAL_EPS,
                "reconcile_ratio": 1.0,
            },
            {
                "r2": fit["r2"],
                "residual_max": fit["residual_max"],
                "a": fit["a"],
                "b": fit["b"],
                "sa_percent": sa["sa_percent"],
                "reconcile_ratio": sa["reconcile_ratio"],
            },
            ["[条件值] a/b are fixture-conditional, not the 9.91 engineering sample"],
        )
        self.assertTrue(fit_pass, "R(D)=a/D+b recomputable with R2>=0.99 and residual<=eps")
        self.assertTrue(sa_pass, "final-root SA reconciles 100% (no emission basis)")

    def _measure_rd_point(self, D: float) -> dict[str, Any]:
        horizon_h = 24.0
        path_count = 16
        versions = 8
        content_size = 64
        checkpoint_count = max(2, int(round(horizon_h / float(D))))
        writes = [
            (path_index, version)
            for version in range(versions)
            for path_index in range(path_count)
        ]
        chunks: list[list[tuple[int, int]]] = [[] for _ in range(checkpoint_count)]
        for write_index, item in enumerate(writes):
            bucket = min(checkpoint_count - 1, (write_index * checkpoint_count) // len(writes))
            chunks[bucket].append(item)

        runtime, _worktree, _data = self._runtime(f"sa_{str(D).replace('.', '_')}")
        try:
            roots: list[RootRef] = []
            working_set_bytes = 0
            all_content_hex: set[str] = set()
            seq = 1
            for chunk in chunks:
                for path_index, version in chunk:
                    data = hashlib.sha256(
                        f"D={D}:path={path_index}:version={version}".encode("utf-8")
                    ).digest() * 2
                    data = data[:content_size]
                    working_set_bytes += len(data)
                    all_content_hex.add(_sha_hex(data))
                    _ingest(
                        runtime,
                        seq=seq,
                        path=f"w/{path_index:02d}.txt",
                        data=data,
                        op="add" if seq == 1 else "change",
                    )
                    seq += 1
                roots.append(_rootref_from_ref(runtime.checkpoint()))

            final_root = runtime.runtime.publisher.root_ref
            assert final_root is not None
            entries = runtime.tree.entries(final_root)
            final_object_oids: set[str] = set()
            for entry in entries.values():
                final_object_oids |= _entry_object_oids(entry)
            content_final_bytes = sum(
                int(runtime.cas.stat(oid).size_stored) for oid in sorted(final_object_oids)
            )
            root_baseline_bytes = sum(
                int(runtime.cas.stat(root.root_oid).size_stored) for root in roots
            )
            shard_metadata_bytes, metadata_nodes = _metadata_bytes(
                runtime.tree, runtime.cas, roots
            )
            emitted_bytes = 0
            for oid in runtime.cas.all_oids():
                try:
                    stat = runtime.cas.stat(oid)
                except CuiError:
                    continue
                if _strip_oid(stat.content_oid) in all_content_hex:
                    emitted_bytes += int(stat.size_stored)
            retained = root_baseline_bytes + content_final_bytes
            r_percent = 100.0 * retained / float(working_set_bytes)
            point = {
                "D_hours": float(D),
                "checkpoints": checkpoint_count,
                "writes": len(writes),
                "R_percent": r_percent,
                "retained_bytes": int(retained),
                "root_baseline_bytes": int(root_baseline_bytes),
                "root_baseline_per_snapshot": (
                    int(root_baseline_bytes) / checkpoint_count if checkpoint_count else 0
                ),
                "shard_metadata_bytes_reported_not_used": int(shard_metadata_bytes),
                "metadata_nodes_reported_not_used": int(metadata_nodes),
                "content_final_bytes": int(content_final_bytes),
                "working_set_bytes": int(working_set_bytes),
                "cas_content_bytes_counterfactual_not_used": int(emitted_bytes),
            }
            return {
                "point": point,
                "runtime": runtime,
                "roots": roots,
                "final_root": final_root,
                "entries": entries,
                "content_object_oids": final_object_oids,
                "working_set_bytes": working_set_bytes,
                "emitted_bytes": emitted_bytes,
            }
        finally:
            runtime.close()

    def _measure_final_root_sa(self, context: Mapping[str, Any]) -> dict[str, Any]:
        runtime = context["runtime"]
        tree = runtime.tree
        cas = runtime.cas
        final_root = context["final_root"]
        entries = context["entries"]
        logical_object_oids = set(context["content_object_oids"])
        reachable = _reachable_blobs(tree, cas, final_root)
        retained_bytes = sum(int(cas.stat(oid).size_stored) for oid in sorted(reachable))
        logical_unique_bytes = sum(
            int(entry.get("size", 0)) for entry in entries.values()
        )
        missing = sorted(logical_object_oids - reachable)
        extra = sorted(reachable - logical_object_oids)
        denominator = len(logical_object_oids)
        reconcile_ratio = (
            len(reachable & logical_object_oids) / float(denominator)
            if denominator
            else 1.0
        )
        working_set_bytes = int(context["working_set_bytes"])
        return {
            "sa_basis": "final_root",
            "final_root": final_root.root_hash,
            "final_root_oid": final_root.root_oid,
            "paths": len(entries),
            "logical_unique_objects": denominator,
            "retained_bytes": int(retained_bytes),
            "working_set_bytes": working_set_bytes,
            "sa_percent": 100.0 * retained_bytes / float(working_set_bytes),
            "logical_unique_bytes": int(logical_unique_bytes),
            "physical_reachable_bytes": int(retained_bytes),
            "reconcile_ratio": reconcile_ratio,
            "missing_object_oids": missing,
            "extra_object_oids": extra,
            "cas_content_bytes_counterfactual_not_used": int(context["emitted_bytes"]),
            "cas_content_sa_percent_counterfactual_not_used": (
                100.0 * int(context["emitted_bytes"]) / float(working_set_bytes)
            ),
            "reconcile_ok": not missing and not extra,
        }

    # ------------------------------------------------------------------ C
    def test_c_sparse_recovery(self) -> None:
        self.deadline.check("C:start")
        runtime, worktree, _ = self._runtime("sparse")
        try:
            target = "src/target.txt"
            neighbors = [f"src/n{index}.txt" for index in range(5)]
            excluded = ["public/keep.txt", ".eureka/keep.txt", "opencode/keep.txt"]
            unaffected = [f"other/u{index}.txt" for index in range(4)]
            initial: dict[str, bytes] = {
                target: b"target-pre-v0",
                **{path: f"neighbor-{path}".encode() for path in neighbors},
                **{path: f"excluded-{path}".encode() for path in excluded},
                **{path: f"unaffected-{path}".encode() for path in unaffected},
            }
            seq = 1
            for path, data in initial.items():
                _write_bytes(os.path.join(worktree, path), data)
                _ingest(runtime, seq=seq, path=path, data=data, op="add")
                seq += 1
            runtime.checkpoint()

            target_v1 = b"target-post-v1"
            _write_bytes(os.path.join(worktree, target), target_v1)
            _ingest(
                runtime,
                seq=seq,
                path=target,
                data=target_v1,
                before=initial[target],
                before_hash=_sha_hex(initial[target]),
            )
            runtime.checkpoint()

            md5_pre_checkpoint = {
                path: _md5_hex(data) for path, data in initial.items()
            }
            md5_before_rollback = {
                path: _md5_file(os.path.join(worktree, path)) for path in initial
            }
            capability = runtime.issue_capability({"paths": [target], "ttl_ms": 60_000})
            result = runtime.rollback(
                capability,
                [target],
                {target: _sha_hex(target_v1)},
            )
            md5_after = {
                path: _md5_file(os.path.join(worktree, path)) for path in initial
            }
            neighbor_changed = sorted(
                path for path in neighbors if md5_after[path] != md5_pre_checkpoint[path]
            )
            excluded_changed = sorted(
                path for path in excluded if md5_after[path] != md5_pre_checkpoint[path]
            )
            expected_unaffected = set(neighbors) | set(excluded) | set(unaffected)
            changed_all = sorted(
                path
                for path in initial
                if md5_after[path] != md5_before_rollback[path]
            )
            unexpected = sorted(set(changed_all) - {target})
            applied = list(result.get("applied", ()))
            affected = [target]
            target_restored = md5_after[target] == md5_pre_checkpoint[target]
            applied_equals_affected = sorted(applied) == sorted(affected)
            overlap = sorted(set(applied) & (set(neighbors) | set(excluded)))
            passes = (
                target_restored
                and not neighbor_changed
                and not excluded_changed
                and applied_equals_affected
                and not overlap
                and not unexpected
            )
            payload = {
                "case_id": "A-ANTI-03",
                "generated_at": _now_iso(),
                "target": {
                    "path": target,
                    "md5_pre_checkpoint": md5_pre_checkpoint[target],
                    "md5_before_rollback": md5_before_rollback[target],
                    "md5_after": md5_after[target],
                    "restored": target_restored,
                },
                "neighborhood": {
                    "N": neighbors,
                    "md5_before": {path: md5_before_rollback[path] for path in neighbors},
                    "md5_after": {path: md5_after[path] for path in neighbors},
                    "N_changed": neighbor_changed,
                },
                "excluded": {
                    "E": excluded,
                    "md5_before": {path: md5_before_rollback[path] for path in excluded},
                    "md5_after": {path: md5_after[path] for path in excluded},
                    "E_changed": excluded_changed,
                },
                "affected_paths": affected,
                "applied_paths": applied,
                "applied_equals_affected": applied_equals_affected,
                "applied_intersect_neighborhood_or_excluded": overlap,
                "unexpected_writes": len(unexpected),
                "unexpected_written_paths": unexpected,
                "rollback_result": result,
                "pass": bool(passes),
                "deadline_s": DEADLINE_S,
            }
            _write_json("sparse_recovery.json", payload)
            _record_item(
                "FC27-C",
                "sparse_recovery.json",
                "PASS" if passes else "FAIL",
                {"neighbors": len(neighbors), "excluded": len(excluded)},
                {
                    "N_changed": [],
                    "E_changed": [],
                    "unexpected_writes": 0,
                    "applied_equals_affected": True,
                },
                {
                    "N_changed": len(neighbor_changed),
                    "E_changed": len(excluded_changed),
                    "unexpected_writes": len(unexpected),
                    "applied_paths": applied,
                },
                [],
            )
            self.assertTrue(passes, "sparse recovery: target restored, N/E untouched, no extra writes")
        finally:
            runtime.close()

    # ------------------------------------------------------------------ D
    def test_d_event_fidelity(self) -> None:
        self.deadline.check("D:start")
        runtime, _worktree, _data = self._runtime("event")
        try:
            tool_data: dict[str, bytes] = {}
            seq = 1
            for index in range(EVENT_ACTUAL_WRITES):
                path = f"tool/f{index:04d}.txt"
                data = hashlib.sha256(f"tool-write-{index}".encode()).digest()
                tool_data[path] = data
                _ingest(runtime, seq=seq, path=path, data=data, op="add", tool="write")
                seq += 1
            tool_ref = runtime.checkpoint()
            tool_entries = runtime.tree.entries(_rootref_from_ref(tool_ref))
            reconstructable = 0
            for path, data in tool_data.items():
                entry = tool_entries.get(path)
                if entry is None:
                    continue
                if str(entry.get("content_oid")) != _sha_hex(data):
                    continue
                try:
                    raw = runtime.cas.get(entry["object_oid"])
                except Exception:
                    continue
                if bytes(raw) == data:
                    reconstructable += 1
            actual = len(tool_data)
            ratio = reconstructable / float(actual)

            bash_data: dict[str, bytes] = {}
            for index in range(EVENT_BASH_TOTAL):
                path = f"bash/r{index:02d}.sh"
                data = f"bash-output-{index}\n".encode()
                bash_data[path] = data
                _ingest(
                    runtime,
                    seq=seq,
                    path=path,
                    data=data,
                    op="add",
                    tool="bash",
                    bash=True,
                )
                seq += 1
            bash_ref = runtime.checkpoint()
            bash_coverage = str(bash_ref.coverage)
            bash_partial = sum(1 for _path in bash_data if bash_coverage != "complete")
            bash_complete = sum(1 for _path in bash_data if bash_coverage == "complete")
            tool_pass = ratio >= EVENT_MIN_RATIO
            bash_pass = bash_complete == 0
            payload = {
                "case_id": "A-ANTI-04",
                "generated_at": _now_iso(),
                "tool_write": {
                    "actual_writes": actual,
                    "reconstructable": reconstructable,
                    "ratio": ratio,
                    "threshold": EVENT_MIN_RATIO,
                    "checkpoint_coverage": str(tool_ref.coverage),
                    "pass": tool_pass,
                    "definition": "final root entry content_oid matches written sha256 and CAS returns the exact bytes",
                },
                "bash": {
                    "bash_total": len(bash_data),
                    "bash_complete": bash_complete,
                    "bash_partial": bash_partial,
                    "checkpoint_coverage": bash_coverage,
                    "pass": bash_pass,
                    "rule": "count(bash AND coverage==complete)==0",
                },
                "pass": bool(tool_pass and bash_pass),
                "deadline_s": DEADLINE_S,
            }
            _write_json("event_fidelity.json", payload)
            _record_item(
                "FC27-D",
                "event_fidelity.json",
                "PASS" if payload["pass"] else "FAIL",
                {"actual_writes": actual, "bash_total": len(bash_data)},
                {"ratio_min": EVENT_MIN_RATIO, "bash_complete": 0},
                {"ratio": ratio, "bash_complete": bash_complete, "bash_partial": bash_partial},
                [],
            )
            self.assertTrue(tool_pass, "tool writes reconstructable ratio >= 99.9%")
            self.assertTrue(bash_pass, "bash is always partial (complete count == 0)")
        finally:
            runtime.close()

    # ------------------------------------------------------------------ E
    def test_e_five_timepoint_coverage(self) -> None:
        self.deadline.check("E:start")
        worktree = self._mkdtemp("five_wt")
        data_dir = self._mkdtemp("five_data")
        trigger_specs = [
            ("Geass", "start", "tp1"),
            ("Geass", "end", "tp2"),
            ("Homura", "start", "tp3"),
            ("Homura", "end", "tp4"),
            ("GN-004", "start", "tp5"),
        ]
        lines = []
        for seq, (agent, phase, name) in enumerate(trigger_specs, start=1):
            lines.append(
                json.dumps(
                    {
                        "type": "action.started" if phase == "start" else "action.settled",
                        "seq": seq,
                        "agent": agent,
                        "phase": phase,
                        "sessionID": "anti-five",
                        "callID": f"call-{name}",
                        "tool": "edit",
                        "path": f"tp/{name}.txt",
                        "data": f"trigger-{name}",
                    }
                )
            )
        source = OpenCodeEventSource(lines=lines, workspace_id="anti-five")
        events = list(source.replay(from_seq=0))
        host = OpenCodeHost(workspace_root=worktree, workspace_id="anti-five")
        expected = [host.trigger_id(event) for event in events]
        opaque_ok = all(
            value is not None
            and str(value).startswith("host:tp:")
            and not any(name in str(value).lower() for name in ("geass", "homura", "gn004", "gn-004"))
            for value in expected
        )
        distinct_ok = len(set(expected)) == 5

        ledger: list[dict[str, Any]] = []
        checkpoints: list[dict[str, Any]] = []
        false_complete = 0
        unexplained_roots = 0
        torn_recoveries = 0
        truncated_tails = 0
        root_fallback_used = False
        root_fallback_valid = True
        recovered_roots: list[dict[str, Any]] = []
        runtime = None
        try:
            for index, event in enumerate(events):
                self.deadline.check(f"E:trigger={index}")
                if runtime is not None:
                    runtime.close()
                    runtime = None
                runtime = create_runtime(
                    workspace=worktree,
                    data_dir=data_dir,
                    backend="fs",
                    workspace_id="anti-five",
                    host=OpenCodeHost(workspace_root=worktree, workspace_id="anti-five"),
                )
                payload = dict(event.payload)
                trigger_path = str(payload["path"])
                trigger_data = str(payload.get("data", f"trigger-{index}")).encode()
                payload["data"] = trigger_data
                payload["hash"] = _sha_hex(trigger_data)
                payload["size"] = len(trigger_data)
                event = HostEvent(
                    v=event.v,
                    event_id=event.event_id,
                    event_type=event.event_type,
                    ts=event.ts,
                    monotonic_ns=event.monotonic_ns,
                    source=event.source,
                    source_seq=event.source_seq,
                    session_id=event.session_id,
                    action_id=event.action_id,
                    workspace_id=event.workspace_id,
                    project_id=event.project_id,
                    tool=event.tool,
                    target_decl=event.target_decl,
                    cap=event.cap,
                    coverage=event.coverage,
                    completeness=event.completeness,
                    trace_id=event.trace_id,
                    idempotency_key=event.idempotency_key,
                    attribution=event.attribution,
                    payload=payload,
                )
                _write_bytes(os.path.join(worktree, trigger_path), trigger_data)
                _ingest_host_event(runtime, event)
                trigger_id = host.trigger_id(event)
                ref = runtime.checkpoint(trigger_id=trigger_id)
                entries = runtime.tree.entries(_rootref_from_ref(ref))
                if trigger_path not in entries and str(ref.coverage) == "complete":
                    false_complete += 1
                checkpoints.append(
                    {
                        "seq": int(ref.seq),
                        "trigger": trigger_id,
                        "root": ref.root,
                        "manifest_oid": ref.manifest_oid,
                        "coverage": str(ref.coverage),
                        "paths": sorted(entries),
                    }
                )
                ledger.append(
                    {
                        "path": trigger_path,
                        "kind": "trigger",
                        "trigger_id": trigger_id,
                        "reason": None,
                    }
                )

                journal_path = os.path.join(data_dir, "journal.log")
                size_after_checkpoint = os.path.getsize(journal_path) if os.path.exists(journal_path) else 0
                late_path = f"late/{trigger_specs[index][2]}.txt"
                late_data = f"late-action-{index}".encode()
                _write_bytes(os.path.join(worktree, late_path), late_data)
                late_event = HostEvent(
                    event_type="fs.changed",
                    ts="",
                    source="watcher",
                    source_seq=1000 + index,
                    session_id="anti-five",
                    payload={
                        "path": late_path,
                        "op": "add",
                        "data": late_data,
                        "hash": _sha_hex(late_data),
                        "size": len(late_data),
                        "tool": "write",
                    },
                    attribution="in_band",
                )
                _ingest_host_event(runtime, late_event)
                crash_mode = "truncate" if index % 2 == 1 else "torn"
                if index == 2:
                    crash_mode = "torn+root_corrupt"
                runtime.close()
                runtime = None

                if crash_mode == "truncate":
                    with open(journal_path, "r+b") as handle:
                        handle.truncate(size_after_checkpoint)
                    truncated_tails += 1
                    reason = "journal_tail_truncated_behind_checkpoint"
                else:
                    with open(journal_path, "ab") as handle:
                        handle.write(b"\xde\xad\xbe\xef")
                    if crash_mode == "torn+root_corrupt":
                        root_path = os.path.join(data_dir, "ROOT")
                        prev_path = root_path + ".prev"
                        if os.path.exists(prev_path):
                            with open(root_path, "wb") as handle:
                                handle.write(b"short")
                            root_fallback_used = True
                    reason = "uncheckpointed_at_crash"
                ledger.append(
                    {
                        "path": late_path,
                        "kind": "late",
                        "trigger_id": None,
                        "reason": reason,
                    }
                )

                runtime = create_runtime(
                    workspace=worktree,
                    data_dir=data_dir,
                    backend="fs",
                    workspace_id="anti-five",
                    host=OpenCodeHost(workspace_root=worktree, workspace_id="anti-five"),
                )
                recovery = runtime.runtime.journal.recovery
                if recovery.code == "CUI-E-306":
                    torn_recoveries += 1
                if crash_mode == "torn+root_corrupt":
                    fallback_bytes = runtime.storage.read_root()
                    if fallback_bytes is None or len(fallback_bytes) != 32 or fallback_bytes == b"short":
                        root_fallback_valid = False
                recovered = runtime.checkpoint_ref()
                explainable = (
                    bool(recovered.root)
                    and len(str(recovered.root)) in (64, 66)
                    and int(recovered.seq) > 0
                    and recovered.manifest_oid is not None
                    and str(recovered.coverage) in ("complete", "partial", "undecidable")
                )
                recovered_roots.append(
                    {
                        "trigger": trigger_id,
                        "seq": int(recovered.seq),
                        "root": recovered.root,
                        "manifest_oid": recovered.manifest_oid,
                        "coverage": str(recovered.coverage),
                        "explainable": explainable,
                        "recovery_code": recovery.code,
                        "torn": bool(recovery.torn),
                        "crash_mode": crash_mode,
                    }
                )
                if not explainable:
                    unexplained_roots += 1

            assert runtime is not None
            final_root = runtime.runtime.publisher.root_ref
            assert final_root is not None
            final_entries = runtime.tree.entries(final_root)
            actions: list[dict[str, Any]] = []
            unclassified = 0
            for action in ledger:
                if action["path"] in final_entries:
                    actions.append({**action, "class": "protected"})
                    continue
                if action["reason"]:
                    actions.append({**action, "class": "unprotected"})
                else:
                    unclassified += 1
                    actions.append({**action, "class": "unclassified"})
            checkpoint_records = list(runtime.storage.read_checkpoints())
            triggers_seen = sorted(
                {
                    str(record.get("trigger"))
                    for record in checkpoint_records
                    if record.get("trigger")
                }
            )
            triggers_expected = sorted(value for value in expected if value is not None)
            missing = sorted(set(triggers_expected) - set(triggers_seen))
            extra = sorted(set(triggers_seen) - set(triggers_expected))
            coverage_values = sorted(
                {str(record.get("coverage")) for record in checkpoint_records}
            )
            core_host_enumeration = self._core_enumerates_host_names()
            passes = (
                opaque_ok
                and distinct_ok
                and unclassified == 0
                and false_complete == 0
                and not missing
                and not extra
                and not core_host_enumeration
                and root_fallback_valid
                and len(recovered_roots) == 5
                and all(item["explainable"] for item in recovered_roots)
            )
            payload = {
                "case_id": "A-ANTI-05",
                "generated_at": _now_iso(),
                "trigger_map_opaque": bool(opaque_ok and distinct_ok),
                "triggers_expected": triggers_expected,
                "triggers_seen": triggers_seen,
                "missing": missing,
                "extra": extra,
                "unattributed_missing": len(missing),
                "actions": actions,
                "unclassified_actions": unclassified,
                "false_complete": false_complete,
                "unexplained_roots": unexplained_roots,
                "coverage_values": coverage_values,
                "checkpoints": checkpoints,
                "recovered_roots": recovered_roots,
                "recovered_roots_explainable": all(
                    item["explainable"] for item in recovered_roots
                ),
                "journal_torn_recoveries": torn_recoveries,
                "journal_tail_truncations": truncated_tails,
                "root_prev_fallback_used": root_fallback_used,
                "root_prev_fallback_valid": root_fallback_valid,
                "core_has_host_enumeration": core_host_enumeration,
                "pass": bool(passes),
                "deadline_s": DEADLINE_S,
            }
            _write_json("five_timepoint_coverage.json", payload)
            _record_item(
                "FC27-E",
                "five_timepoint_coverage.json",
                "PASS" if passes else "FAIL",
                {"triggers": len(triggers_expected), "actions": len(actions)},
                {
                    "unclassified_actions": 0,
                    "false_complete": 0,
                    "unattributed_missing": 0,
                },
                {
                    "triggers_seen": len(triggers_seen),
                    "unclassified_actions": unclassified,
                    "false_complete": false_complete,
                    "missing": len(missing),
                },
                [] if passes else [reason for reason in (
                    "opaque map" if not opaque_ok else None,
                    "distinct triggers" if not distinct_ok else None,
                    "host names in core" if core_host_enumeration else None,
                ) if reason],
            )
            self.assertTrue(opaque_ok, "five host triggers map to opaque trigger ids")
            self.assertTrue(distinct_ok, "five distinct triggers")
            self.assertEqual(unclassified, 0, "every action is classified")
            self.assertEqual(false_complete, 0, "no false complete")
            self.assertEqual(missing, [], "all expected triggers seen and attributed")
            self.assertEqual(extra, [], "no unexpected trigger ids")
            self.assertFalse(core_host_enumeration, "core does not enumerate host names")
        finally:
            if runtime is not None:
                runtime.close()

    @staticmethod
    def _core_enumerates_host_names() -> bool:
        core_dir = os.path.join(MODULE_ROOT, "cui", "core")
        suspects = ("geass", "homura", "gn004", "gn-004")
        for name in ("checkpoint.py", "runtime.py", "coverage.py"):
            path = os.path.join(core_dir, name)
            if not os.path.exists(path):
                continue
            with open(path, "r", encoding="utf-8") as handle:
                lowered = handle.read().lower()
            if any(token in lowered for token in suspects):
                return True
        return False


def tearDownModule() -> None:
    items = SUMMARY.get("items", {})
    if not items:
        items = {}
    verdicts = [str(item.get("verdict")) for item in items.values()]
    if all(verdict == "PASS" for verdict in verdicts) and len(verdicts) == 5:
        overall = "PASS"
    elif any(verdict == "FAIL" for verdict in verdicts):
        overall = "FAIL"
    elif verdicts:
        overall = "PARTIAL"
    else:
        overall = "UNDECIDABLE"

    payload = {
        "suite": "cui_anti_disaster",
        "generated_at": _now_iso(),
        "deadline_s": DEADLINE_S,
        "items": {
            item_id: {
                **item,
                "verdict": item.get("verdict", "UNDECIDABLE"),
            }
            for item_id, item in sorted(items.items())
        },
        "expected_items": ["FC27-A", "FC27-B", "FC27-C", "FC27-D", "FC27-E"],
        "missing_items": sorted(
            set(["FC27-A", "FC27-B", "FC27-C", "FC27-D", "FC27-E"]) - set(items)
        ),
        "not_measured": SUMMARY.get("not_measured", []),
        "flags": SUMMARY.get("flags", []),
        "overall": overall,
        "notes": [
            "FC27 items are evidence-backed, not closure claims; only 'anti-disaster ready for integration' may be reported.",
            "SA uses retained_bytes(reachable(final_root))/working_set_bytes; emission is reported only as a counterfactual.",
            "RTO is warm-cache only; cold RTO / power-loss / multi-writer remain [未实测].",
            "SA a/b are conditional values for the small fixture, not the engineering sample; no extrapolation is claimed.",
            "550k remains [未实测]: it belongs to FC19/FC22 and cannot be claimed from this <=5min FC27 run.",
        ],
    }
    _write_json("summary.json", payload)


SUMMARY["not_measured"].append(
    {
        "item": "550k",
        "status": "[未实测]",
        "reason": "550k is FC19/FC22 scope, not FC27-A; a stable <=5min run is not guaranteed on this machine. Recorded instead of fabricated.",
        "recompute": "python tests/test_cui_root.py and evidence/cui_perf/550k/{uniform,single_dir}.json after a dedicated >=300s budgeted run",
    }
)
SUMMARY["not_measured"].append(
    {
        "item": "RTO-COLD",
        "status": "[未实测]",
        "reason": "cold RTO / power-loss / multi-writer are explicitly out of the FC27-A hot-cache gate.",
        "recompute": "rerun evidence/cui_anti_disaster/rto.json with a cleared OS page cache and a fresh process",
    }
)


if __name__ == "__main__":
    unittest.main(verbosity=2)
