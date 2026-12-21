"""F38/WP10 — measured PyO3 native extension tests (stdlib only).

This file has two jobs:

1. Prove the *built* Rust extension is byte-identical to the pure-Python
   fallback / reference paths (contract §16.7), with >= 1000 random inputs
   per function plus >= 1000 fuzz iterations.
2. Prove the ``CUI_NATIVE`` selector semantics (``1`` / ``off`` / ``require``)
   on the real host.

If the extension is not importable, every native test is **skipped** and the
evidence files are marked ``[未实测]``.  A skip is never turned into a pass.

Run directly::

    python tests/test_cui_native_built.py

Emit measured evidence::

    set CUI_NATIVE_EVIDENCE_DIR=<module>/evidence/cui/native
    python tests/test_cui_native_built.py

Byte scope (contract §16.7):

* byte-equal: ``content_oid``, canonical node bytes, ``global_root_hash``
  (``h_root``), ``h_leaf`` / ``h_internal`` / ``h_shard`` / ``h_shardnode``
  (the proof/shard preimages), ``sha256_hex``, ``batch_content_oid``.
* ``object_oid`` is compared **only** for ``codec="raw"`` stored bytes; the
  cross-codec case is deliberately *not* asserted equal.
"""

from __future__ import annotations

import glob
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from collections import defaultdict
from typing import Any
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_ROOT = os.path.dirname(_HERE)
_NATIVE_DIR = os.path.join(_MODULE_ROOT, "cui", "native")
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from cui import cbor  # noqa: E402
from cui import native as native_selector  # noqa: E402
from cui.hash import HashService  # noqa: E402
from cui.native import fallback as fb  # noqa: E402
from cui.adapters.memory.cas import MemoryCas  # noqa: E402
from cui.root import hashes as ref_hashes  # noqa: E402
from cui.root.tree import RootTree  # noqa: E402

try:  # the built extension itself, independent of the selector's env choice
    from cui.native import _cui_native as nat  # type: ignore

    NATIVE_AVAILABLE = True
    NATIVE_IMPORT_ERROR = None
except Exception as exc:  # pragma: no cover - only when not built
    nat = None  # type: ignore
    NATIVE_AVAILABLE = False
    NATIVE_IMPORT_ERROR = f"{type(exc).__name__}: {exc}"

SAMPLES = 1200
FUZZ_ITERATIONS = 1200
SEED = 20261104
TEN_FUNCTIONS = (
    "sha256_hex",
    "content_oid",
    "object_oid",
    "h_leaf",
    "h_internal",
    "h_shard",
    "h_shardnode",
    "h_root",
    "batch_content_oid",
    "canonical_node_bytes",
)

_FAILED_TESTS: list[str] = []

_EVIDENCE: dict[str, Any] = {
    "build": {
        "schema": "cui.native.build/1",
        "native_available": NATIVE_AVAILABLE,
        "import_error": NATIVE_IMPORT_ERROR,
        "status": "NOT_RUN",
    },
    "equivalence": {
        "schema": "cui.native.equivalence/1",
        "native_available": NATIVE_AVAILABLE,
        "samples_per_function": SAMPLES,
        "functions": {},
        "status": "NOT_RUN",
    },
    "fuzz": {
        "schema": "cui.native.fuzz/1",
        "native_available": NATIVE_AVAILABLE,
        "iterations": FUZZ_ITERATIONS,
        "seed": SEED,
        "checks": {},
        "status": "NOT_RUN",
    },
    "packaging": {
        "schema": "cui.native.packaging/1",
        "native_available": NATIVE_AVAILABLE,
        "selectors": {},
        "status": "NOT_RUN",
    },
}


def _evidence_dir() -> str | None:
    value = os.environ.get("CUI_NATIVE_EVIDENCE_DIR")
    if not value:
        return None
    return os.path.abspath(value)


def _write_json(path: str, payload: dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


def _run(cmd: list[str], *, cwd: str | None = None, env: dict[str, str] | None = None) -> str | None:
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except Exception:
        return None
    if result.returncode != 0:
        return None
    return (result.stdout or "").strip()


def _cargo_bin(name: str) -> str:
    candidate = os.path.expanduser(os.path.join("~", ".cargo", "bin", name))
    if os.path.isfile(candidate):
        return candidate
    return name


def _sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _build_elapsed() -> float | None:
    log_path = os.path.join(_NATIVE_DIR, "build.log")
    if not os.path.isfile(log_path):
        return None
    try:
        with open(log_path, "rb") as handle:
            raw = handle.read()
    except OSError:
        return None
    # PowerShell's Tee-Object writes UTF-16LE with a BOM on this host.
    if raw.startswith(b"\xff\xfe"):
        text = raw.decode("utf-16-le", errors="replace")
    elif raw.startswith(b"\xfe\xff"):
        text = raw.decode("utf-16-be", errors="replace")
    else:
        text = raw.decode("utf-8", errors="replace")
    for line in reversed(text.splitlines()):
        if "ELAPSED_SEC=" in line:
            try:
                return float(line.split("ELAPSED_SEC=", 1)[1].strip())
            except ValueError:
                pass
    # maturin pipes cargo output; fall back to cargo's own build duration.
    import re

    matches = re.findall(r"Finished .*? in ([0-9.]+)s", text)
    if matches:
        try:
            return float(matches[-1])
        except ValueError:
            return None
    return None


def _collect_build_metadata() -> dict[str, Any]:
    wheels = sorted(glob.glob(os.path.join(_NATIVE_DIR, "dist", "*.whl")))
    pyds = sorted(glob.glob(os.path.join(_NATIVE_DIR, "_cui_native*.pyd")))
    wheel = wheels[-1] if wheels else None
    pyd = pyds[0] if pyds else None
    cargo_version = _run([_cargo_bin("cargo.exe"), "--version"])
    rustc_version = _run([_cargo_bin("rustc.exe"), "--version"])
    cargo_verbose = _run([_cargo_bin("cargo.exe"), "-Vv"]) or ""
    host = None
    for line in cargo_verbose.splitlines():
        if line.startswith("host:"):
            host = line.split(":", 1)[1].strip()
    maturin_version = _run([sys.executable, "-m", "maturin", "--version"])
    return {
        "schema": "cui.native.build/1",
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
        "native_available": NATIVE_AVAILABLE,
        "native_version": nat.native_version() if NATIVE_AVAILABLE else None,
        "import_error": NATIVE_IMPORT_ERROR,
        "test_output": "evidence/cui/native/test_output.txt",
        "python_version": sys.version.split()[0],
        "python_executable": sys.executable,
        "python_architecture": "64-bit" if sys.maxsize > (1 << 32) else "32-bit",
        "rustc_version": rustc_version,
        "cargo_version": cargo_version,
        "cargo_host": host,
        "maturin_version": maturin_version,
        "build_command": "python -m maturin build --release --out dist",
        "build_elapsed_sec": _build_elapsed(),
        "wheel": os.path.relpath(wheel, _MODULE_ROOT) if wheel else None,
        "wheel_absolute_path": wheel,
        "wheel_sha256": _sha256_file(wheel) if wheel else None,
        "extension": os.path.relpath(pyd, _MODULE_ROOT) if pyd else None,
        "extension_absolute_path": pyd,
        "extension_sha256": _sha256_file(pyd) if pyd else None,
        "status": "MEASURED" if NATIVE_AVAILABLE else "[未实测] native extension not importable",
    }


def _apply_failure_status() -> None:
    sections = ("equivalence", "fuzz", "packaging")
    if not NATIVE_AVAILABLE:
        for section in sections:
            _EVIDENCE[section]["status"] = "[未实测] native extension not importable"
        return
    class_to_section = {
        "NativeByteEquivalenceTests": "equivalence",
        "NativeFuzzTests": "fuzz",
        "NativeSelectorTests": "packaging",
    }
    for test_id in _FAILED_TESTS:
        for class_name, section in class_to_section.items():
            if f".{class_name}." in test_id:
                _EVIDENCE[section]["status"] = "FAIL"


def tearDownModule() -> None:  # noqa: N802 - unittest hook
    target = _evidence_dir()
    if not target:
        return
    _apply_failure_status()
    _EVIDENCE["build"] = _collect_build_metadata()
    _write_json(os.path.join(target, "build.json"), _EVIDENCE["build"])
    _write_json(os.path.join(target, "equivalence.json"), _EVIDENCE["equivalence"])
    _write_json(os.path.join(target, "fuzz.json"), _EVIDENCE["fuzz"])
    _write_json(os.path.join(target, "packaging.json"), _EVIDENCE["packaging"])


class _EvidenceTest(unittest.TestCase):
    """Records failures so evidence status can never be a false PASS.

    Must work under both ``unittest`` (result is a ``TestResult``) and
    ``pytest`` (result is a ``TestCaseFunction`` without ``failures``).
    """

    def run(self, result=None):  # type: ignore[override]
        outcome = super().run(result)
        failed = False
        for attr in ("failures", "errors"):
            for test, _ in getattr(outcome, attr, ()) or ():
                if test is self:
                    failed = True
                    break
        # pytest's unittest adapter attaches the failure on the item itself.
        if getattr(outcome, "_excinfo", None):
            failed = True
        if failed:
            _FAILED_TESTS.append(self.id())
        return outcome


# ---------------------------------------------------------------------------
# pure-Python reference (independent of cui.native.fallback)
# ---------------------------------------------------------------------------


def ref_sha256_hex(data: bytes) -> str:
    return hashlib.sha256(bytes(data)).hexdigest()


def ref_content_oid(data: bytes) -> str:
    return "sha256:" + ref_sha256_hex(data)


def ref_object_oid_raw(stored: bytes) -> str:
    # §16.7: cross-implementation object_oid is only comparable for codec=raw.
    return HashService().object_oid(stored)


def ref_batch_content_oid(items: list[bytes]) -> list[str]:
    return [ref_content_oid(item) for item in items]


def ref_canonical_node_bytes(node: Any) -> bytes:
    if isinstance(node, (bytes, bytearray, memoryview)):
        return bytes(node)
    return cbor.dumps(node)


# ---------------------------------------------------------------------------
# random input generators (canonical, range-safe)
# ---------------------------------------------------------------------------


def _rand_alg(rng: random.Random) -> str:
    length = rng.randrange(0, 33)
    return "".join(chr(rng.randrange(32, 127)) for _ in range(length))


def _rand_children(rng: random.Random) -> tuple[list[bytes], int]:
    count = rng.randrange(0, 33)
    slots = sorted(rng.sample(range(32), count))
    bitmap = 0
    for slot in slots:
        bitmap |= 1 << slot
    children = [rng.randbytes(32) for _ in range(count)]
    return children, bitmap


def _rand_scalar(rng: random.Random) -> Any:
    kind = rng.randrange(8)
    if kind == 0:
        return None
    if kind == 1:
        return rng.choice([True, False])
    if kind == 2:
        return rng.randrange(-(1 << 63), 1 << 63)
    if kind == 3:
        return rng.randbytes(rng.randrange(0, 65))
    if kind == 4:
        return "s" + "".join(chr(rng.randrange(32, 127)) for _ in range(rng.randrange(0, 24)))
    if kind == 5:
        return [rng.randrange(0, 1 << 20) for _ in range(rng.randrange(0, 6))]
    if kind == 6:
        return {"k": rng.randrange(0, 1 << 32), "b": rng.randbytes(rng.randrange(0, 16))}
    return "cui.root/1.0.0"


def _rand_node(rng: random.Random, depth: int = 0) -> Any:
    if depth >= 3:
        return _rand_scalar(rng)
    kind = rng.randrange(5)
    if kind == 0:
        return {f"k{i}": _rand_node(rng, depth + 1) for i in range(rng.randrange(0, 5))}
    if kind == 1:
        return [_rand_node(rng, depth + 1) for _ in range(rng.randrange(0, 5))]
    if kind == 2:
        return rng.randbytes(rng.randrange(0, 65))
    if kind == 3:
        return {
            "t": "leaf",
            "v": "cui.root/1.0.0",
            "root_struct_version": 2,
            "path": "src/a.ts",
            "entry": {
                "kind": "file",
                "mode": 420,
                "content_oid": "0" * 64,
                "object_oid": "1" * 64,
                "size": rng.randrange(0, 1 << 40),
            },
        }
    return _rand_scalar(rng)


def _case(rng: random.Random) -> dict[str, Any]:
    children, bitmap = _rand_children(rng)
    path = rng.randbytes(rng.randrange(0, 128))
    entry = rng.randbytes(rng.randrange(0, 256))
    data = rng.randbytes(rng.randrange(0, 512))
    stored_raw = b"CUI" + bytes([1, 0, 0, 0, 4, 0, 0, 0]) + data
    return {
        "data": data,
        "stored_raw": stored_raw,
        "path": path,
        "entry": entry,
        "children": children,
        "bitmap": bitmap,
        "depth": rng.randrange(0, 13),
        "subtree_count": rng.getrandbits(64),
        "subtree_bytes": rng.getrandbits(64),
        "shard_key": rng.randrange(0, 256),
        "shard_root": rng.randbytes(32),
        "shard_version": rng.randrange(0, 1 << 16),
        "shard_level": rng.randrange(1, 9),
        "shard_left": rng.randbytes(32),
        "shard_right": rng.randbytes(32),
        "root_struct_version": rng.randrange(0, 1 << 16),
        "shard_tree_format_version": rng.randrange(0, 256),
        "serialization_version": rng.randrange(0, 256),
        "shard_scheme_version": rng.randrange(0, 256),
        "hash_alg_id": _rand_alg(rng),
        "shard_count": rng.randrange(0, 1 << 32),
        "total_entry_count": rng.getrandbits(64),
        "total_bytes": rng.getrandbits(64),
        "merkle": rng.randbytes(32),
        "node": _rand_node(rng),
        "items": [rng.randbytes(rng.randrange(0, 128)) for _ in range(rng.randrange(0, 8))],
    }


def _native_tuple(c: dict[str, Any]) -> dict[str, Any]:
    """The 10 native calls for one case (object_oid gets codec=raw bytes)."""
    return {
        "sha256_hex": (c["data"],),
        "content_oid": (c["data"],),
        "object_oid": (c["stored_raw"],),
        "h_leaf": (c["path"], c["entry"]),
        "h_internal": (c["depth"], c["bitmap"], c["children"], c["subtree_count"], c["subtree_bytes"]),
        "h_shard": (c["shard_key"], c["shard_root"], c["subtree_count"], c["subtree_bytes"], c["shard_version"]),
        "h_shardnode": (c["shard_level"], c["shard_left"], c["shard_right"]),
        "h_root": (
            c["root_struct_version"],
            c["shard_tree_format_version"],
            c["serialization_version"],
            c["shard_scheme_version"],
            c["hash_alg_id"],
            c["shard_count"],
            c["total_entry_count"],
            c["total_bytes"],
            c["merkle"],
        ),
        "batch_content_oid": (c["items"],),
        "canonical_node_bytes": (c["node"],),
    }


def _fallback_tuple(c: dict[str, Any]) -> dict[str, Any]:
    return {
        "sha256_hex": fb.sha256_hex(c["data"]),
        "content_oid": fb.content_oid(c["data"]),
        "object_oid": fb.object_oid(c["stored_raw"]),
        "h_leaf": fb.h_leaf(c["path"], c["entry"]),
        "h_internal": fb.h_internal(
            c["depth"], c["bitmap"], c["children"], c["subtree_count"], c["subtree_bytes"]
        ),
        "h_shard": fb.h_shard(
            c["shard_key"], c["shard_root"], c["subtree_count"], c["subtree_bytes"], c["shard_version"]
        ),
        "h_shardnode": fb.h_shardnode(c["shard_level"], c["shard_left"], c["shard_right"]),
        "h_root": fb.h_root(
            c["root_struct_version"],
            c["shard_tree_format_version"],
            c["serialization_version"],
            c["shard_scheme_version"],
            c["hash_alg_id"],
            c["shard_count"],
            c["total_entry_count"],
            c["total_bytes"],
            c["merkle"],
        ),
        "batch_content_oid": fb.batch_content_oid(c["items"]),
        "canonical_node_bytes": fb.canonical_node_bytes(c["node"]),
    }


def _reference_tuple(c: dict[str, Any]) -> dict[str, Any]:
    return {
        "sha256_hex": ref_sha256_hex(c["data"]),
        "content_oid": ref_content_oid(c["data"]),
        "object_oid": ref_object_oid_raw(c["stored_raw"]),
        "h_leaf": ref_hashes.h_leaf(c["path"], c["entry"]),
        "h_internal": ref_hashes.h_internal(
            c["depth"], c["bitmap"], c["children"], c["subtree_count"], c["subtree_bytes"]
        ),
        "h_shard": ref_hashes.h_shard(
            c["shard_key"], c["shard_root"], c["subtree_count"], c["subtree_bytes"], c["shard_version"]
        ),
        "h_shardnode": ref_hashes.h_shardnode(c["shard_level"], c["shard_left"], c["shard_right"]),
        "h_root": ref_hashes.h_root(
            c["root_struct_version"],
            c["shard_tree_format_version"],
            c["serialization_version"],
            c["shard_scheme_version"],
            c["hash_alg_id"],
            c["shard_count"],
            c["total_entry_count"],
            c["total_bytes"],
            c["merkle"],
        ),
        "batch_content_oid": ref_batch_content_oid(c["items"]),
        "canonical_node_bytes": ref_canonical_node_bytes(c["node"]),
    }


# ---------------------------------------------------------------------------
# tests
# ---------------------------------------------------------------------------


@unittest.skipUnless(NATIVE_AVAILABLE, "[未实测] native extension not built/importable")
class NativeByteEquivalenceTests(_EvidenceTest):
    def test_ten_functions_random_equivalence(self) -> None:
        rng = random.Random(SEED)
        counts = {name: 0 for name in TEN_FUNCTIONS}
        for _ in range(SAMPLES):
            case = _case(rng)
            native_vals = {name: getattr(nat, name)(*args) for name, args in _native_tuple(case).items()}
            fb_vals = _fallback_tuple(case)
            ref_vals = _reference_tuple(case)
            for name in TEN_FUNCTIONS:
                self.assertEqual(native_vals[name], fb_vals[name], f"{name}: native != fallback")
                self.assertEqual(native_vals[name], ref_vals[name], f"{name}: native != reference")
                counts[name] += 1
        _EVIDENCE["equivalence"]["functions"] = {
            name: {
                "samples": counts[name],
                "equal": counts[name],
                "compared_against": ["cui.native.fallback", "cui.hash.HashService/cui.root.hashes/cui.cbor"],
                "status": "PASS",
            }
            for name in TEN_FUNCTIONS
        }
        _EVIDENCE["equivalence"]["object_oid_scope"] = "codec=raw only"
        _EVIDENCE["equivalence"]["seed"] = SEED
        _EVIDENCE["equivalence"]["status"] = "PASS"

    def test_fixed_edge_cases(self) -> None:
        cases = [
            (b"", b"", [], 0),
            (b"\x00", b"\xff", [b"\x00" * 32], 1),
            (b"a" * 4096, b"e" * 4096, [bytes([i]) * 32 for i in range(5)], 5),
        ]
        for index, (data, path, children, bitmap) in enumerate(cases):
            with self.subTest(index=index):
                self.assertEqual(nat.sha256_hex(data), ref_sha256_hex(data))
                self.assertEqual(nat.content_oid(data), ref_content_oid(data))
                self.assertEqual(nat.h_leaf(path, data), ref_hashes.h_leaf(path, data))
                self.assertEqual(
                    nat.h_internal(0, bitmap, children, 0, len(data)),
                    ref_hashes.h_internal(0, bitmap, children, 0, len(data)),
                )
                blob = bytes(data)
                self.assertEqual(nat.canonical_node_bytes(blob), blob)
                self.assertEqual(nat.canonical_node_bytes(bytearray(blob)), blob)
                self.assertEqual(nat.canonical_node_bytes(memoryview(blob)), blob)

    def test_h_internal_rejects_non_32_byte_child(self) -> None:
        with self.assertRaises(ValueError):
            nat.h_internal(0, 1, [b"short"], 0, 0)
        with self.assertRaises(ValueError):
            fb.h_internal(0, 1, [b"short"], 0, 0)

    def test_proof_bytes_equal_with_native_hash_injection(self) -> None:
        buckets: dict[int, list[str]] = defaultdict(list)
        for index in range(400):
            path = f"dir{index % 13}/file{index}.txt"
            buckets[hashlib.sha256(path.encode("utf-8")).digest()[0]].append(path)
        shard_key = max(buckets, key=lambda key: len(buckets[key]))
        paths = buckets[shard_key][:8]
        self.assertGreaterEqual(len(paths), 2)
        entry = {
            "kind": "file",
            "mode": 0o644,
            "content_oid": "0" * 64,
            "object_oid": "1" * 64,
            "size": 3,
        }
        entries = {path: dict(entry) for path in paths}

        def build_and_prove() -> tuple[str, bytes]:
            tree = RootTree(MemoryCas())
            ref = tree.build(entries, generation=1)
            proof = tree.proof_generate(ref, paths[0])
            entry_hash = ref_hashes.h_leaf(paths[0].encode("utf-8"), cbor.dumps(dict(entry)))
            self.assertTrue(tree.proof_verify(proof, ref.root_hash, paths[0], entry_hash)["ok"])
            return ref.root_hash, proof

        ref_hash, ref_proof = build_and_prove()
        with mock.patch.multiple(
            ref_hashes,
            h_leaf=nat.h_leaf,
            h_internal=nat.h_internal,
            h_shard=nat.h_shard,
            h_shardnode=nat.h_shardnode,
            h_root=nat.h_root,
        ):
            nat_hash, nat_proof = build_and_prove()
        self.assertEqual(nat_hash, ref_hash)
        self.assertEqual(nat_proof, ref_proof)
        _EVIDENCE["equivalence"]["proof_bytes"] = {
            "shard_entries": len(paths),
            "proof_bytes": len(ref_proof),
            "status": "PASS",
        }

    def test_object_oid_scope_is_codec_raw(self) -> None:
        payload = b"same logical payload"
        raw_stored = b"CUI" + bytes([1, 0, 0, 0, 4, 0, 0, 0]) + payload
        # A different physical encoding (e.g. zstd) is intentionally not
        # expected to share object_oid; only content_oid is codec-independent.
        other_stored = b"CUI" + bytes([1, 0, 0, 0, 5, 0, 0, 0]) + payload + b"zstd-marker"
        self.assertEqual(nat.object_oid(raw_stored), ref_object_oid_raw(raw_stored))
        self.assertEqual(nat.content_oid(payload), ref_content_oid(payload))
        self.assertNotEqual(nat.object_oid(other_stored), ref_object_oid_raw(raw_stored))


@unittest.skipUnless(NATIVE_AVAILABLE, "[未实测] native extension not built/importable")
class NativeFuzzTests(_EvidenceTest):
    def test_fuzz_random_bytes(self) -> None:
        rng = random.Random(SEED ^ 0xF00D)
        checks = {name: 0 for name in ("sha256_hex", "content_oid", "object_oid", "h_leaf", "canonical_node_bytes")}
        for _ in range(FUZZ_ITERATIONS):
            length = rng.choice([0, 1, 2, 3, 7, 15, 31, 32, 63, 64, 255, 256, 1024, 2048])
            blob = rng.randbytes(length)
            self.assertEqual(nat.sha256_hex(blob), ref_sha256_hex(blob))
            checks["sha256_hex"] += 1
            self.assertEqual(nat.content_oid(blob), ref_content_oid(blob))
            checks["content_oid"] += 1
            stored = b"CUI" + bytes([1, 0, 0, 0, 4, 0, 0, 0]) + blob
            self.assertEqual(nat.object_oid(stored), ref_object_oid_raw(stored))
            checks["object_oid"] += 1
            self.assertEqual(nat.h_leaf(blob, blob[::-1]), ref_hashes.h_leaf(blob, blob[::-1]))
            checks["h_leaf"] += 1
            self.assertEqual(nat.canonical_node_bytes(blob), blob)
            checks["canonical_node_bytes"] += 1
        _EVIDENCE["fuzz"]["checks"] = {
            name: {"iterations": count, "status": "PASS"} for name, count in checks.items()
        }
        _EVIDENCE["fuzz"]["status"] = "PASS"

    def test_fuzz_random_root_params(self) -> None:
        rng = random.Random(SEED ^ 0xBEEF)
        for _ in range(FUZZ_ITERATIONS):
            args = (
                rng.randrange(0, 1 << 16),
                rng.randrange(0, 256),
                rng.randrange(0, 256),
                rng.randrange(0, 256),
                _rand_alg(rng),
                rng.randrange(0, 1 << 32),
                rng.getrandbits(64),
                rng.getrandbits(64),
                rng.randbytes(32),
            )
            self.assertEqual(nat.h_root(*args), ref_hashes.h_root(*args))
        _EVIDENCE["fuzz"]["h_root_iterations"] = FUZZ_ITERATIONS
        _EVIDENCE["fuzz"]["h_root_status"] = "PASS"


@unittest.skipUnless(NATIVE_AVAILABLE, "[未实测] native extension not built/importable")
class NativeSelectorTests(_EvidenceTest):
    def _run_py(self, code: str, env_extra: dict[str, str], *, cwd: str | None = None) -> subprocess.CompletedProcess:
        env = dict(os.environ)
        env["PYTHONPATH"] = cwd or _MODULE_ROOT
        env.update(env_extra)
        return subprocess.run(
            [sys.executable, "-c", code],
            cwd=cwd or _MODULE_ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )

    def test_selector_native_1(self) -> None:
        result = self._run_py(
            "import cui.native as n;"
            "assert n.IS_NATIVE, 'expected native';"
            "print(n.native_version())",
            {"CUI_NATIVE": "1"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "cui.native/1.0.0")
        _EVIDENCE["packaging"]["selectors"]["1"] = {"is_native": True, "version": result.stdout.strip()}

    def test_selector_auto_defaults_to_native(self) -> None:
        result = self._run_py(
            "import cui.native as n; assert n.IS_NATIVE; print(n.native_version())",
            {"CUI_NATIVE": "auto"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "cui.native/1.0.0")
        _EVIDENCE["packaging"]["selectors"]["auto"] = {"is_native": True, "version": result.stdout.strip()}

    def test_selector_off_uses_fallback(self) -> None:
        result = self._run_py(
            "import cui.native as n;"
            "assert not n.IS_NATIVE, 'off must not import native';"
            "assert n.native_version().endswith('+fallback');"
            "print(n.native_version())",
            {"CUI_NATIVE": "off"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.strip().endswith("+fallback"))
        _EVIDENCE["packaging"]["selectors"]["off"] = {
            "is_native": False,
            "version": result.stdout.strip(),
        }

    def test_selector_require_present_ok(self) -> None:
        result = self._run_py(
            "import cui.native as n; assert n.IS_NATIVE; print(n.native_version())",
            {"CUI_NATIVE": "require"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        _EVIDENCE["packaging"]["selectors"]["require_present"] = {
            "is_native": True,
            "version": result.stdout.strip(),
        }
        _EVIDENCE["packaging"]["status"] = "PASS"

    def test_selector_require_missing_raises_906(self) -> None:
        temp_root = tempfile.mkdtemp(prefix="cui_require_missing_")
        try:
            dst = os.path.join(temp_root, "cui")
            shutil.copytree(
                os.path.join(_MODULE_ROOT, "cui"),
                dst,
                ignore=shutil.ignore_patterns(
                    "__pycache__",
                    "*.pyc",
                    "_cui_native*.pyd",
                    "dist",
                    "target",
                    "build.log",
                    "*.whl",
                ),
            )
            result = self._run_py(
                "import cui.native",
                {"CUI_NATIVE": "require"},
                cwd=temp_root,
            )
            self.assertNotEqual(result.returncode, 0, "require must fail without the extension")
            self.assertIn("CUI-E-906", result.stderr)
            _EVIDENCE["packaging"]["selectors"]["require_missing"] = {
                "returncode": result.returncode,
                "cui_e_906": True,
            }
        finally:
            shutil.rmtree(temp_root, ignore_errors=True)

    def test_selector_module_state_matches_environment(self) -> None:
        # ``cui/native/__init__.py`` documents native as opt-in: unset / off
        # family -> pure-Python fallback; 1/true/on/auto/native/require -> native.
        mode = os.environ.get("CUI_NATIVE", "").strip().lower()
        if mode in ("", "off", "0", "false", "no"):
            self.assertFalse(native_selector.IS_NATIVE)
            self.assertTrue(native_selector.native_version().endswith("+fallback"))
        else:
            self.assertTrue(native_selector.IS_NATIVE)
            self.assertEqual(native_selector.native_version(), "cui.native/1.0.0")


class NativeAvailabilityTests(_EvidenceTest):
    def test_extension_surface(self) -> None:
        if not NATIVE_AVAILABLE:
            self.skipTest(f"[未实测] {NATIVE_IMPORT_ERROR}")
        for name in (*TEN_FUNCTIONS, "native_version"):
            self.assertTrue(hasattr(nat, name), f"missing native export: {name}")
        self.assertEqual(nat.native_version(), "cui.native/1.0.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
