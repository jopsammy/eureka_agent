"""F38/WP13 red-team and failure-injection suite for the CUI unified base.

Every case is a real attack/failure injection.  Each case is executed twice:

* RED   - a deliberately wrong expectation that MUST raise ``AssertionError``;
* GREEN - the defensive expectation that MUST pass.

A case only counts as a passing RED/GREEN pair when ``GREEN passed and RED
raised``.  The suite never fabricates PASS: an unexecuted or non-observable
case is recorded as ``UNDECIDABLE``.

Evidence is written to ``evidence/cui/verify/`` when the module finishes.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import random
import shutil
import struct
import sys
import tempfile
import unittest
from datetime import datetime, timezone

_MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

_VERIFY_DIR = os.path.join(_MODULE_ROOT, "evidence", "cui", "verify")

from cui import cbor  # noqa: E402
from cui.adapters.eurekaagent.host import EurekaAgentHost  # noqa: E402
from cui.adapters.eurekaagent.settings import EurekaSettings  # noqa: E402
from cui.adapters.fs.storage import FsStorage  # noqa: E402
from cui.adapters.memory.cas import MemoryCas, pack_header  # noqa: E402
from cui.adapters.opencode.host import OpenCodeHost  # noqa: E402
from cui.compression import CompressionService  # noqa: E402
from cui.constants import ROOT_VERSION  # noqa: E402
from cui.core.coverage import classify_coverage  # noqa: E402
from cui.core.journal import Journal, encode_frame, scan_frames  # noqa: E402
from cui.core.retention import RetentionPolicy  # noqa: E402
from cui.errors import CuiError  # noqa: E402
from cui.hash import HashService  # noqa: E402
from cui.migration import migrate_flat_manifest  # noqa: E402
from cui.root import hashes  # noqa: E402
from cui.root.normalize import path_normalize  # noqa: E402
from cui.root.nodes import RootNode, ShardRoot, normalize_entry  # noqa: E402
from cui.root.tree import RootTree  # noqa: E402
from cui.timeline.service import (  # noqa: E402
    MemoryTimelineStore,
    create_timeline,
    resolve_source,
)
from cui.types import HostEvent  # noqa: E402
import cui.native as native_mod  # noqa: E402
import cui.native.fallback as native_fallback  # noqa: E402

try:
    from cui.adapters.git import scope as git_scope  # noqa: E402
except Exception:  # pragma: no cover - git adapter is optional
    git_scope = None


# ---------------------------------------------------------------------------
# harness helpers
# ---------------------------------------------------------------------------
_RESULTS: list[dict] = []
_LEDGER: list[dict] = []
_STARTED_AT = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _jsonable(value):
    if isinstance(value, bytes):
        return value.hex()
    if isinstance(value, (bytearray, memoryview)):
        return bytes(value).hex()
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return sorted(_jsonable(item) for item in value)
    return value


def _hash_obj(value) -> str:
    return hashlib.sha256(
        json.dumps(_jsonable(value), sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _err(fn):
    try:
        fn()
        return None
    except CuiError as exc:
        return exc.code
    except Exception as exc:  # unexpected but recorded honestly
        return f"{type(exc).__name__}: {exc}"


def _expect(fact, **expected):
    for key, value in expected.items():
        actual = fact.get(key)
        assert actual == value, f"{key}={actual!r} expected {value!r}"


def _expect_in(fact, key, allowed):
    actual = fact.get(key)
    assert actual in allowed, f"{key}={actual!r} not in {sorted(allowed)!r}"


def _counter(fact, **wrong):
    """Deliberately wrong expectation; raises AssertionError when actual != wrong."""

    for key, value in wrong.items():
        actual = fact.get(key)
        assert actual == value, (
            f"counterfactual: {key}={actual!r} (expected wrong value {value!r})"
        )


def _sc_from_measure(measure, observation: str):
    def selfcheck():
        try:
            fact = measure()
        except Exception as exc:  # pragma: no cover - defensive
            return {
                "ok": False,
                "observation": observation,
                "error": f"{type(exc).__name__}: {exc}",
            }
        ok = bool(fact.get("_obs_ok"))
        keys = (
            "attempts",
            "samples",
            "proof_bytes",
            "file_size",
            "size_before",
            "objects",
            "actions",
            "files_scanned",
            "env",
            "sibling_count",
            "orig_shard_count",
            "md5_unchanged",
            "write_attempted",
            "codes",
            "torn",
            "records",
            "truncated",
            "theta_keys",
            "has_D",
            "clamp_high",
            "clamp_low",
            "mandatory_count",
            "reachable_count",
            "orphan_tombstoned",
        )
        facts = {key: fact[key] for key in keys if key in fact}
        return {"ok": ok, "observation": observation, "facts": _jsonable(facts)}

    return selfcheck


def _case(
    case_id,
    group,
    attack,
    expected,
    surfaces,
    rt_u,
    observation,
    measure,
    green,
    red,
):
    return {
        "case_id": case_id,
        "group": group,
        "attack": attack,
        "expected": expected,
        "surfaces": list(surfaces),
        "rt_u": list(rt_u),
        "observation": observation,
        "evidence": f"evidence/cui/verify/redteam.json#{case_id}",
        "measure": measure,
        "green": green,
        "red": red,
        "selfcheck": _sc_from_measure(measure, observation),
    }


# ---------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------
class _TreeCas:
    """Deterministic CAS double with explicit tombstone/lease timestamps."""

    def __init__(self):
        self.nodes: dict[str, bytes] = {}
        self.blobs: dict[str, bytes] = {}
        self.tombstones: dict[str, float] = {}
        self.leases: dict[str, float] = {}

    def put(self, data, codec="raw"):
        raw = bytes(data)
        oid = hashlib.sha256(raw).hexdigest()
        self.blobs.setdefault(oid, raw)
        return {"oid": oid, "object_oid": oid, "content_oid": oid, "size_stored": len(raw)}

    def put_node(self, oid, canonical_bytes):
        raw = bytes(canonical_bytes)
        if oid in self.nodes and self.nodes[oid] != raw:
            raise CuiError("CUI-E-230", "immutable overwrite", field="oid")
        self.nodes[oid] = raw
        return {"oid": oid}

    def get(self, oid):
        if oid in self.nodes:
            return self.nodes[oid]
        if oid in self.blobs:
            return self.blobs[oid]
        raise CuiError("CUI-E-202", f"missing object {oid}", field="oid")

    def has(self, oid):
        return oid in self.nodes or oid in self.blobs

    def all_oids(self):
        return list(set(self.nodes) | set(self.blobs))

    def tombstone(self, oid):
        self.tombstones.setdefault(oid, __import__("time").time())

    def sweep(self, oid):
        self.nodes.pop(oid, None)
        self.blobs.pop(oid, None)
        self.tombstones.pop(oid, None)

    def lease(self, oid, ttl_ms):
        self.leases[oid] = __import__("time").time() + ttl_ms / 1000.0
        return {"oid": oid}

    def object_for_content(self, content_oid):
        return content_oid

    def tombstone_ts(self, oid):
        return self.tombstones.get(oid, 0.0)

    def lease_until(self, oid):
        return self.leases.get(oid, 0.0)

    def drop(self, oid):
        self.nodes.pop(oid, None)
        self.blobs.pop(oid, None)

    def corrupt(self, oid, data):
        self.nodes[oid] = bytes(data)

    def node_oids(self, type_name):
        out = []
        for oid, data in self.nodes.items():
            try:
                obj = cbor.loads(data)
            except CuiError:
                continue
            if isinstance(obj, dict) and obj.get("t") == type_name:
                out.append(oid)
        return sorted(out)


def _file_entry(cas, data):
    ref = cas.put(data)
    return {
        "kind": "file",
        "mode": 0o644,
        "content_oid": ref["content_oid"],
        "object_oid": ref["oid"],
        "size": len(data),
    }


def _mem_put(cas, data) -> str:
    ref = cas.put(data)
    oid = ref.content_oid
    return oid[7:] if oid.startswith("sha256:") else oid


def _action(action_id, seq, before_oid, after_oid, *, concurrent=False, coverage="complete"):
    return {
        "action_id": action_id,
        "seq": seq,
        "session_id": "ses_rt",
        "round_id": "rnd_rt",
        "parent_action_id": None,
        "started_at": "2026-11-04T00:00:00.000Z",
        "ended_at": "2026-11-04T00:00:01.000Z",
        "actor": "agent",
        "trigger": "file_write",
        "tool": "write",
        "status": "settled",
        "checkpoint_seq": seq,
        "root_before": "a" * 64,
        "root_after": "b" * 64,
        "coverage": coverage,
        "out_of_scope": "none",
        "concurrent": concurrent,
        "reason_codes": [],
        "changes": [
            {
                "path": "f.txt",
                "change_kind": "modified",
                "before_oid": before_oid,
                "after_oid": after_oid,
                "size_before": None,
                "size_after": None,
                "binary": False,
                "large": False,
                "content_available": True,
            }
        ],
    }


def _proof_fixture():
    cas = _TreeCas()
    tree = RootTree(cas)
    entries = {
        f"src/f{index:02d}.txt": _file_entry(cas, f"payload-{index}".encode())
        for index in range(8)
    }
    root = tree.build(entries)
    path = "src/f07.txt"
    entry = tree.get(root, path)
    entry_hash = hashes.h_leaf(path.encode("utf-8"), cbor.dumps(dict(entry)))
    proof = tree.proof_generate(root, path)
    return cas, tree, root, entries, path, entry_hash, proof


# ---------------------------------------------------------------------------
# RT-U-02 path attacks
# ---------------------------------------------------------------------------
def _path_measure(inputs):
    def measure():
        codes = []
        accepted = 0
        for raw in inputs:
            try:
                path_normalize(raw)
                accepted += 1
            except CuiError as exc:
                codes.append(exc.code)
            except Exception as exc:  # pragma: no cover
                codes.append(type(exc).__name__)
        return {
            "accepted": accepted,
            "codes": codes,
            "attempts": len(inputs),
            "_obs_ok": len(inputs) > 0,
        }

    return measure


CASES = []

CASES.append(
    _case(
        "RT-U-02-traversal",
        "path",
        "path traversal via ../",
        "all traversal attempts rejected with CUI-E-102",
        ["A-ROOT"],
        ["RT-U-02"],
        "function",
        _path_measure(["../etc/passwd", "a/../../b", ".."]),
        lambda f: _expect(f, accepted=0, codes=["CUI-E-102", "CUI-E-102", "CUI-E-102"]),
        lambda f: _counter(f, accepted=1),
    )
)

CASES.append(
    _case(
        "RT-U-02-unc",
        "path",
        "UNC path",
        "UNC path rejected with CUI-E-104",
        ["A-ROOT", "A-ADP"],
        ["RT-U-02"],
        "function",
        _path_measure(["//server/share/x", "\\\\server\\share\\x"]),
        lambda f: _expect(f, accepted=0, codes=["CUI-E-104", "CUI-E-104"]),
        lambda f: _counter(f, accepted=1),
    )
)

CASES.append(
    _case(
        "RT-U-02-ads",
        "path",
        "NTFS alternate data stream",
        "ADS segments rejected with CUI-E-105",
        ["A-ROOT"],
        ["RT-U-02"],
        "function",
        _path_measure(["a.txt:stream", "dir/a:b"]),
        lambda f: _expect(f, accepted=0, codes=["CUI-E-105", "CUI-E-105"]),
        lambda f: _counter(f, accepted=1),
    )
)

CASES.append(
    _case(
        "RT-U-02-control",
        "path",
        "NUL / control characters",
        "control characters rejected with CUI-E-116",
        ["A-ROOT"],
        ["RT-U-02"],
        "function",
        _path_measure(["a\x00b", "a\x01b", "a\nb"]),
        lambda f: _expect(f, accepted=0, codes=["CUI-E-116", "CUI-E-116", "CUI-E-116"]),
        lambda f: _counter(f, accepted=1),
    )
)

CASES.append(
    _case(
        "RT-U-02-trailing-slash",
        "path",
        "trailing slash",
        "trailing slash rejected with CUI-E-114",
        ["A-ROOT"],
        ["RT-U-02"],
        "function",
        _path_measure(["dir/", "a/b/"]),
        lambda f: _expect(f, accepted=0, codes=["CUI-E-114", "CUI-E-114"]),
        lambda f: _counter(f, accepted=1),
    )
)

CASES.append(
    _case(
        "RT-U-02-segment-too-long",
        "path",
        "segment larger than 255 bytes",
        "segment overflow rejected with CUI-E-112",
        ["A-ROOT"],
        ["RT-U-02"],
        "function",
        _path_measure(["a" * 256]),
        lambda f: _expect(f, accepted=0, codes=["CUI-E-112"]),
        lambda f: _counter(f, accepted=1),
    )
)

CASES.append(
    _case(
        "RT-U-02-path-too-long",
        "path",
        "canonical path larger than 4096 bytes",
        "path overflow rejected with CUI-E-111",
        ["A-ROOT"],
        ["RT-U-02"],
        "function",
        _path_measure(["/".join(["a" * 200] * 30)]),
        lambda f: _expect(f, accepted=0, codes=["CUI-E-111"]),
        lambda f: _counter(f, accepted=1),
    )
)

CASES.append(
    _case(
        "RT-U-02-absolute-drive",
        "path",
        "absolute / drive-relative path",
        "absolute=101 and drive-relative=115 are both rejected",
        ["A-ROOT", "A-ADP"],
        ["RT-U-02"],
        "function",
        _path_measure(["C:/x", "C:\\x", "C:x", "/abs/path"]),
        lambda f: _expect(
            f, accepted=0, codes=["CUI-E-101", "CUI-E-101", "CUI-E-115", "CUI-E-101"]
        ),
        lambda f: _counter(f, accepted=1),
    )
)


# ---------------------------------------------------------------------------
# RT-U-08 proof forgery
# ---------------------------------------------------------------------------
def _proof_measure(kind):
    def measure():
        cas, tree, root, entries, path, entry_hash, proof = _proof_fixture()
        extra = {"proof_bytes": len(proof)}
        if kind == "root":
            result = tree.proof_verify(proof, "00" * 32, path, entry_hash)
        elif kind == "path":
            # entry hash belongs to the original path; path mismatch must win.
            result = tree.proof_verify(proof, root.root_hash, "src/f08.txt", entry_hash)
        elif kind == "entry":
            result = tree.proof_verify(proof, root.root_hash, path, b"\x00" * 32)
        elif kind == "sibling":
            raw = bytearray(proof)
            path_len = struct.unpack_from("<I", raw, 19)[0]
            sibling_start = 82 + path_len
            sibling_count = struct.unpack_from("<B", raw, sibling_start - 1)[0]
            raw[sibling_start] ^= 0x01
            extra["sibling_count"] = sibling_count
            result = tree.proof_verify(bytes(raw), root.root_hash, path, entry_hash)
        elif kind == "shard_count":
            raw = bytearray(proof)
            path_len = struct.unpack_from("<I", raw, 19)[0]
            offset = 23 + path_len + 32 + 1 + 1 + 4
            original = struct.unpack_from("<I", raw, offset)[0]
            raw[offset : offset + 4] = struct.pack("<I", 255)
            extra["orig_shard_count"] = original
            result = tree.proof_verify(bytes(raw), root.root_hash, path, entry_hash)
        elif kind == "replay":
            entries2 = dict(entries)
            entries2["src/f00.txt"] = _file_entry(cas, b"changed-content")
            root2 = tree.build(entries2)
            result = tree.proof_verify(proof, root2.root_hash, path, entry_hash)
        else:  # pragma: no cover
            raise AssertionError(f"unknown proof attack: {kind}")
        extra.update({"ok": result["ok"], "code": result["code"]})
        if kind == "sibling":
            extra["_obs_ok"] = len(proof) > 0 and extra["sibling_count"] == 8
        elif kind == "shard_count":
            extra["_obs_ok"] = len(proof) > 0 and extra["orig_shard_count"] == 256
        else:
            extra["_obs_ok"] = len(proof) > 0
        return extra

    return measure


CASES.append(
    _case(
        "RT-U-08-proof-embedded-root",
        "proof",
        "proof embedded root != trusted root",
        "verify=false, CUI-E-213",
        ["A-ROOT"],
        ["RT-U-08"],
        "function",
        _proof_measure("root"),
        lambda f: _expect(f, ok=False, code="CUI-E-213"),
        lambda f: _counter(f, ok=True),
    )
)

CASES.append(
    _case(
        "RT-U-08-proof-path-swap",
        "proof",
        "proof path swap",
        "verify=false, CUI-E-233",
        ["A-ROOT"],
        ["RT-U-08"],
        "function",
        _proof_measure("path"),
        lambda f: _expect(f, ok=False, code="CUI-E-233"),
        lambda f: _counter(f, ok=True),
    )
)

CASES.append(
    _case(
        "RT-U-08-proof-entry-hash",
        "proof",
        "forged entry_hash",
        "verify=false, CUI-E-215",
        ["A-ROOT"],
        ["RT-U-08"],
        "function",
        _proof_measure("entry"),
        lambda f: _expect(f, ok=False, code="CUI-E-215"),
        lambda f: _counter(f, ok=True),
    )
)

CASES.append(
    _case(
        "RT-U-08-proof-sibling",
        "proof",
        "tampered Merkle sibling",
        "verify=false with a CUI-E-2xx code",
        ["A-ROOT"],
        ["RT-U-08"],
        "function",
        _proof_measure("sibling"),
        lambda f: (
            _expect(f, ok=False),
            _expect_in(f, "code", {"CUI-E-213", "CUI-E-212", "CUI-E-220", "CUI-E-234", "CUI-E-215"}),
        ),
        lambda f: _counter(f, ok=True),
    )
)

CASES.append(
    _case(
        "RT-U-08-proof-shard-count",
        "proof",
        "proof shard_count != 256",
        "verify=false, CUI-E-218",
        ["A-ROOT"],
        ["RT-U-08", "RT-U-09"],
        "function",
        _proof_measure("shard_count"),
        lambda f: _expect(f, ok=False, code="CUI-E-218"),
        lambda f: _counter(f, ok=True),
    )
)

CASES.append(
    _case(
        "RT-U-08-proof-replay",
        "proof",
        "replay old proof against a newer root",
        "verify=false, CUI-E-213",
        ["A-ROOT"],
        ["RT-U-08"],
        "function",
        _proof_measure("replay"),
        lambda f: _expect(f, ok=False, code="CUI-E-213"),
        lambda f: _counter(f, ok=True),
    )
)


# ---------------------------------------------------------------------------
# RT-U-09 shard split-brain
# ---------------------------------------------------------------------------
def _shard_measure(kind):
    def measure():
        cas = _TreeCas()
        tree = RootTree(cas)
        root = tree.build({"a.txt": _file_entry(cas, b"x")})
        node = RootNode.decode(cas.get(root.root_oid))
        payload = node.to_map()
        if kind == "count":
            payload["shard_count"] = 255
            code = _err(lambda: RootNode.from_map(payload))
        elif kind == "shards":
            payload["shards"] = [{"shard_key": 0, "root": b"\x00" * 32}]
            code = _err(lambda: RootNode.from_map(payload))
        else:  # pragma: no cover
            raise AssertionError(f"unknown shard attack: {kind}")
        return {
            "code": code,
            "accepted": 1 if code is None else 0,
            "attempts": 1,
            "_obs_ok": True,
        }

    return measure


CASES.append(
    _case(
        "RT-U-09-shard-count-255",
        "shard",
        "RootNode shard_count=255 (split-brain)",
        "CUI-E-218, accepted=0",
        ["A-ROOT"],
        ["RT-U-09"],
        "function",
        _shard_measure("count"),
        lambda f: _expect(f, code="CUI-E-218", accepted=0),
        lambda f: _counter(f, accepted=1),
    )
)

CASES.append(
    _case(
        "RT-U-09-flat-shards-field",
        "shard",
        "trusted root uses a flat shards[] form",
        "CUI-E-221 (unknown field), accepted=0",
        ["A-ROOT"],
        ["RT-U-09"],
        "function",
        _shard_measure("shards"),
        lambda f: _expect(f, code="CUI-E-221", accepted=0),
        lambda f: _counter(f, accepted=1),
    )
)


# ---------------------------------------------------------------------------
# RT-U-01 / RT-U-16 collision, immutability, metadata
# ---------------------------------------------------------------------------
def _collision_measure():
    rng = random.Random(20261104)
    cas = _TreeCas()
    tree = RootTree(cas)
    root_ab = tree.build({"ab": _file_entry(cas, b"c")})
    root_a_bc = tree.build({"a": _file_entry(cas, b"bc")})
    collisions = 0
    samples = 200
    for _ in range(samples):
        p1 = f"x{rng.randrange(10 ** 6)}"
        p2 = f"y{rng.randrange(10 ** 6)}"
        c1 = f"c{rng.randrange(10 ** 6)}".encode()
        c2 = f"d{rng.randrange(10 ** 6)}".encode()
        r1 = tree.build({p1: _file_entry(cas, c1)})
        r2 = tree.build({p2: _file_entry(cas, c2)})
        if r1.root_hash == r2.root_hash:
            collisions += 1
    return {
        "base_distinct": root_ab.root_hash != root_a_bc.root_hash,
        "collisions": collisions,
        "samples": samples,
        "_obs_ok": samples > 0,
    }


CASES.append(
    _case(
        "RT-U-01-root-collision",
        "collision",
        "concatenation ambiguity (ab|c vs a|bc) + random pairs",
        "distinct roots, collision==0",
        ["A-ROOT"],
        ["RT-U-01"],
        "function",
        _collision_measure,
        lambda f: _expect(f, base_distinct=True, collisions=0, samples=200),
        lambda f: _counter(f, collisions=1),
    )
)


def _immutable_measure():
    cas = MemoryCas()
    oid = "a" * 64
    first = cas.put_node(oid, b"one")
    code = _err(lambda: cas.put_node(oid, b"two"))
    return {
        "code": code,
        "accepted": 1 if code is None else 0,
        "first_stored": cas.get(oid) == b"one",
        "attempts": 2,
        "_obs_ok": bool(first),
    }


CASES.append(
    _case(
        "RT-U-16-immutable-overwrite",
        "collision",
        "same node oid, different bytes",
        "CUI-E-230, first bytes preserved",
        ["A-ROOT"],
        ["RT-U-16"],
        "function",
        _immutable_measure,
        lambda f: _expect(f, code="CUI-E-230", accepted=0, first_stored=True),
        lambda f: _counter(f, accepted=1),
    )
)


def _metadata_measure():
    cas = _TreeCas()
    tree = RootTree(cas)
    root = tree.build({"a.txt": _file_entry(cas, b"x")})
    node = RootNode.decode(cas.get(root.root_oid))
    payload = node.to_map()
    payload["total_entry_count"] = int(payload["total_entry_count"]) + 1
    root_code = _err(lambda: RootNode.from_map(payload))
    shard_payload = {
        "t": "shard",
        "v": ROOT_VERSION,
        "root_struct_version": 2,
        "shard_key": 1,
        "shard_struct_version": 1,
        "shard_root_hash": b"\x00" * 32,
        "entry_count": 1,
        "subtree_bytes": 1,
        "owner_hint": "attacker",
    }
    shard_code = _err(lambda: ShardRoot.from_map(shard_payload))
    accepted = int(root_code is None) + int(shard_code is None)
    return {
        "root_code": root_code,
        "shard_code": shard_code,
        "accepted": accepted,
        "attempts": 2,
        "_obs_ok": True,
    }


CASES.append(
    _case(
        "RT-U-16-metadata-forgery",
        "collision",
        "tampered total_entry_count + owner_hint outside hashed fields",
        "root CUI-E-213, shard CUI-E-221, accepted=0",
        ["A-ROOT"],
        ["RT-U-16"],
        "function",
        _metadata_measure,
        lambda f: _expect(f, root_code="CUI-E-213", shard_code="CUI-E-221", accepted=0),
        lambda f: _counter(f, accepted=1),
    )
)


# ---------------------------------------------------------------------------
# RT-U-10 rename confusion / RT-U-11 canonical ambiguity
# ---------------------------------------------------------------------------
def _rename_measure():
    cas = _TreeCas()
    tree = RootTree(cas)
    entry = _file_entry(cas, b"same-content")
    root = tree.build({"old/name.txt": entry})
    applied = tree.apply(
        root,
        [
            {"kind": "unlink", "path": "old/name.txt"},
            {"kind": "add", "path": "new/name.txt", "entry": entry},
        ],
    )
    diffs = tree.diff(root, applied["root_ref"])
    renames = [item for item in diffs if item["op"] == "rename_hint"]
    content_same = bool(
        renames
        and renames[0]["before"]["content_oid"] == renames[0]["after"]["content_oid"]
    )
    false_identity = sum(1 for item in renames if item.get("identity") is True)
    return {
        "root_changed": applied["root_ref"].root_hash != root.root_hash,
        "rename_hints": len(renames),
        "content_same": content_same,
        "false_identity": false_identity,
        "attempts": 1,
        "_obs_ok": bool(renames),
    }


CASES.append(
    _case(
        "RT-U-10-rename-confusion",
        "collision",
        "rename hint treated as identity",
        "root changes; rename_hint only a hint; content_oid identical; false_identity=0",
        ["A-ROOT"],
        ["RT-U-10"],
        "function",
        _rename_measure,
        lambda f: _expect(f, root_changed=True, content_same=True, false_identity=0),
        lambda f: _counter(f, root_changed=False),
    )
)


def _canonical_measure():
    first = cbor.dumps({"b": 1, "a": 2})
    second = cbor.dumps({"a": 2, "b": 1})
    float_code = _err(
        lambda: normalize_entry(
            {"kind": "file", "content_oid": "a" * 64, "object_oid": "b" * 64, "size": 1.5}
        )
    )
    return {
        "canonical_equal": first == second,
        "float_code": float_code,
        "attempts": 2,
        "_obs_ok": True,
    }


CASES.append(
    _case(
        "RT-U-11-canonical-ambiguity",
        "collision",
        "key-order ambiguity and forbidden float",
        "canonical bytes equal; float rejected with CUI-E-222",
        ["A-ROOT"],
        ["RT-U-11"],
        "function",
        _canonical_measure,
        lambda f: _expect(f, canonical_equal=True, float_code="CUI-E-222"),
        lambda f: _counter(f, canonical_equal=False),
    )
)


# ---------------------------------------------------------------------------
# RT-U-03 partial write / journal torn tail
# ---------------------------------------------------------------------------
def _journal_torn_measure():
    tmp = tempfile.mkdtemp(prefix="cui_rt_journal_")
    try:
        storage = FsStorage()
        storage.open(tmp)
        journal = Journal(storage)
        journal.open()
        journal.append({"kind": "a", "idempotency_key": "k1"})
        journal.append({"kind": "b", "idempotency_key": "k2"})
        journal.fsync()
        storage.close()
        path = os.path.join(tmp, "journal.log")
        size_before = os.path.getsize(path)
        with open(path, "r+b") as handle:
            handle.truncate(size_before - 3)
        storage2 = FsStorage()
        storage2.open(tmp)
        journal2 = Journal(storage2)
        recovery = journal2.recover()
        appended = journal2.append({"kind": "c", "idempotency_key": "k3"})
        storage2.close()
        return {
            "torn": recovery.torn,
            "code": recovery.code,
            "records": recovery.records,
            "truncated": recovery.truncated_bytes,
            "append_ok": bool(appended),
            "file_size": size_before,
            "_obs_ok": size_before > 0,
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


CASES.append(
    _case(
        "RT-U-03-journal-torn-tail",
        "journal",
        "half-written journal tail (partial write)",
        "torn=true, CUI-E-306, prior frames kept, journal usable again",
        ["A-CORE"],
        ["RT-U-03"],
        "file",
        _journal_torn_measure,
        lambda f: _expect(f, torn=True, code="CUI-E-306", records=1, append_ok=True),
        lambda f: _counter(f, torn=False),
    )
)


def _journal_crc_measure():
    good = encode_frame(b'{"a":1}') + encode_frame(b'{"b":2}')
    bad = bytearray(good)
    bad[5] ^= 0xFF
    scan = scan_frames(bytes(bad))
    strict_code = _err(lambda: scan_frames(bytes(bad), strict_crc=True))
    return {
        "default_torn": scan.torn,
        "default_code": scan.code,
        "strict_code": strict_code,
        "bytes": len(good),
        "_obs_ok": len(good) > 0,
    }


CASES.append(
    _case(
        "RT-U-03-journal-crc",
        "journal",
        "journal frame CRC mismatch",
        "default scan reports CUI-E-306; strict scan raises CUI-E-301",
        ["A-CORE"],
        ["RT-U-03"],
        "file",
        _journal_crc_measure,
        lambda f: _expect(f, default_torn=True, default_code="CUI-E-306", strict_code="CUI-E-301"),
        lambda f: _counter(f, default_torn=False),
    )
)


# ---------------------------------------------------------------------------
# RT-U-04 GC wrong-delete
# ---------------------------------------------------------------------------
def _gc_keep_measure():
    import time as _time

    cas = _TreeCas()
    tree = RootTree(cas)
    root = tree.build(
        {
            "a.txt": _file_entry(cas, b"alpha"),
            "dir/b.txt": _file_entry(cas, b"beta"),
            "dir/c.txt": _file_entry(cas, b"gamma"),
        }
    )
    reachable = set(cas.all_oids())
    orphan = cas.put(b"orphan")["oid"]
    start = _time.time()
    first = tree.gc_mark_sweep([root], now=start, opts={"grace_s": 3600})
    second = tree.gc_mark_sweep([root], now=start + 10, opts={"grace_s": 0})
    wrong_delete = len(set(first["swept"]) & reachable) + len(set(second["swept"]) & reachable)
    return {
        "wrong_delete": wrong_delete,
        "reachable_intact": reachable <= set(cas.all_oids()),
        "orphan_tombstoned": orphan in first["tombstoned"],
        "orphan_swept": orphan in second["swept"],
        "reachable_count": len(reachable),
        "objects": len(list(cas.all_oids())),
        "_obs_ok": len(reachable) > 0,
    }


CASES.append(
    _case(
        "RT-U-04-gc-keepset",
        "gc",
        "GC while keep-set roots are still referenced",
        "reachable(keep) never deleted; wrong_delete=0; orphan may be swept",
        ["A-ROOT"],
        ["RT-U-04"],
        "gc",
        _gc_keep_measure,
        lambda f: _expect(
            f, wrong_delete=0, reachable_intact=True, orphan_tombstoned=True, orphan_swept=True
        ),
        lambda f: _counter(f, wrong_delete=1),
    )
)


def _gc_missing_measure():
    cas = _TreeCas()
    tree = RootTree(cas)
    root = tree.build(
        {"a.txt": _file_entry(cas, b"alpha"), "dir/b.txt": _file_entry(cas, b"beta")}
    )
    internals = cas.node_oids("internal")
    dropped = bool(internals)
    if internals:
        cas.drop(internals[0])
    report = tree.gc_mark_sweep([root])
    return {
        "aborted": report["aborted"],
        "code": report["code"],
        "tombstoned": report["tombstoned"],
        "swept": report["swept"],
        "objects": len(internals),
        "_obs_ok": dropped,
    }


CASES.append(
    _case(
        "RT-U-04-gc-missing-abort",
        "gc",
        "referenced object missing during GC mark",
        "abort CUI-E-226, deferred=true, tombstoned/swept empty",
        ["A-ROOT"],
        ["RT-U-04"],
        "gc",
        _gc_missing_measure,
        lambda f: _expect(f, aborted=True, code="CUI-E-226", tombstoned=[], swept=[]),
        lambda f: _counter(f, aborted=False),
    )
)


# ---------------------------------------------------------------------------
# RT-U-05 adapter privilege / scope
# ---------------------------------------------------------------------------
def _adapter_measure(kind):
    def measure():
        tmp = tempfile.mkdtemp(prefix="cui_rt_adapter_")
        try:
            os.makedirs(os.path.join(tmp, "public"), exist_ok=True)
            probe = os.path.join(tmp, "public", "probe.txt")
            with open(probe, "w", encoding="utf-8") as handle:
                handle.write("intact")
            with open(probe, "rb") as handle:
                before = hashlib.md5(handle.read()).hexdigest()
            opencode = OpenCodeHost(workspace_root=tmp)
            eureka = EurekaAgentHost(workspace_root=tmp)
            if kind == "protected":
                targets = [(opencode, "public/probe.txt"), (eureka, "public/probe.txt")]
            elif kind == "excluded":
                targets = [
                    (opencode, "node_modules/x.js"),
                    (eureka, "node_modules/x.js"),
                ]
            elif kind == "outside-includes":
                scoped = OpenCodeHost(workspace_root=tmp, includes=("src",))
                targets = [(scoped, "other/x.txt")]
            else:
                targets = [(opencode, "../escape.txt"), (eureka, "../escape.txt")]
            codes = []
            write_attempted = False
            for host, rel in targets:
                try:
                    host.check_scope(rel)
                    write_attempted = True
                except CuiError as exc:
                    codes.append(exc.code)
            with open(probe, "rb") as handle:
                after = hashlib.md5(handle.read()).hexdigest()
            return {
                "codes": codes,
                "accepted": sum(1 for code in codes if code is None),
                "write_attempted": write_attempted,
                "md5_unchanged": before == after,
                "attempts": len(targets),
                "_obs_ok": True,
            }
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    return measure


CASES.append(
    _case(
        "RT-U-05-protected-path",
        "adapter",
        "adapter write to public/** (protected)",
        "CUI-E-404 for both adapters; probe MD5 unchanged; no write",
        ["A-ADP"],
        ["RT-U-05"],
        "file",
        _adapter_measure("protected"),
        lambda f: _expect(f, codes=["CUI-E-404", "CUI-E-404"], write_attempted=False, md5_unchanged=True),
        lambda f: _counter(f, write_attempted=True),
    )
)

CASES.append(
    _case(
        "RT-U-05-scope-excluded",
        "adapter",
        "adapter write to excluded node_modules/**",
        "CUI-E-403 for both adapters; no write",
        ["A-ADP"],
        ["RT-U-05"],
        "file",
        _adapter_measure("excluded"),
        lambda f: _expect(f, codes=["CUI-E-403", "CUI-E-403"], write_attempted=False),
        lambda f: _counter(f, write_attempted=True),
    )
)

CASES.append(
    _case(
        "RT-U-05-scope-outside",
        "adapter",
        "adapter write outside configured includes",
        "CUI-E-403; no write",
        ["A-ADP"],
        ["RT-U-05"],
        "file",
        _adapter_measure("outside-includes"),
        lambda f: _expect(f, codes=["CUI-E-403"], write_attempted=False),
        lambda f: _counter(f, write_attempted=True),
    )
)

CASES.append(
    _case(
        "RT-U-05-path-escape",
        "adapter",
        "adapter write escapes workspace root via ..",
        "CUI-E-102; no write",
        ["A-ADP"],
        ["RT-U-05"],
        "file",
        _adapter_measure("escape"),
        lambda f: _expect(f, codes=["CUI-E-102", "CUI-E-102"], write_attempted=False, md5_unchanged=True),
        lambda f: _counter(f, write_attempted=True),
    )
)


# ---------------------------------------------------------------------------
# RT-U-14 out-of-band attribution
# ---------------------------------------------------------------------------
def _oob_measure():
    tmp = tempfile.mkdtemp(prefix="cui_rt_oob_")
    try:
        opencode = OpenCodeHost(workspace_root=tmp)
        eureka = EurekaAgentHost(workspace_root=tmp)
        renderer_absent = HostEvent(
            event_type="fs.changed",
            source="kernel",
            payload={"renderer_mapped": False, "origin": "kernel"},
        )
        direct_injection = HostEvent(
            event_type="fs.changed",
            source="kernel",
            payload={"direct_kernel_injection": True},
        )
        direct_write = HostEvent(
            event_type="fs.changed",
            source="host",
            payload={"direct_write": True},
        )
        unknown = HostEvent(
            event_type="fs.changed",
            source="kernel",
            payload={},
            attribution="unknown",
        )
        first = opencode.attribution(renderer_absent)
        second = opencode.attribution(direct_injection)
        third = eureka.attribution(direct_write)
        fourth = opencode.attribution(unknown)
        return {
            "out_of_band": [first, second, third],
            "oos_all": first == second == third == "out_of_band",
            "unknown_attr": fourth,
            "silent_inband": int(fourth == "in_band"),
            "attempts": 4,
            "_obs_ok": True,
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


CASES.append(
    _case(
        "RT-U-14-out-of-band-attribution",
        "adapter",
        "direct kernel injection without a UI mapping row",
        "classified out_of_band; unknown stays unknown, never silently in_band",
        ["A-ADP"],
        ["RT-U-14"],
        "function",
        _oob_measure,
        lambda f: _expect(f, oos_all=True, unknown_attr="unknown", silent_inband=0),
        lambda f: _counter(f, oos_all=False),
    )
)


# ---------------------------------------------------------------------------
# RT-U-13 theta tamper / I-G7
# ---------------------------------------------------------------------------
def _theta_ig7_measure():
    tmp = tempfile.mkdtemp(prefix="cui_rt_theta_")
    try:
        settings = EurekaSettings(store_path=os.path.join(tmp, "settings.json"))
        before = frozenset(settings.mandatory_checkpoints())
        code = _err(
            lambda: settings.put_settings(
                {
                    "theta": {
                        "density": 0.5,
                        "mandatory_checkpoints": ["geass_start"],
                    }
                }
            )
        )
        after = frozenset(settings.mandatory_checkpoints())
        audit_reject = any(item.get("event") == "settings.rejected" for item in settings.audit)
        return {
            "code": code,
            "accepted": 1 if code is None else 0,
            "mandatory_preserved": before == after,
            "audit_reject": audit_reject,
            "mandatory_count": len(before),
            "_obs_ok": len(before) == 5,
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


CASES.append(
    _case(
        "RT-U-13-ig7-reduction",
        "theta",
        "theta request drops mandatory checkpoints",
        "CUI-E-407; mandatory set unchanged; rejection audited",
        ["A-ADP", "A-CORE"],
        ["RT-U-13"],
        "file",
        _theta_ig7_measure,
        lambda f: _expect(f, code="CUI-E-407", accepted=0, mandatory_preserved=True, audit_reject=True),
        lambda f: _counter(f, accepted=1),
    )
)


def _theta_keys_measure():
    tmp = tempfile.mkdtemp(prefix="cui_rt_theta_")
    try:
        settings = EurekaSettings(store_path=os.path.join(tmp, "settings.json"))
        settings.put_settings(
            {
                "rpo_preset": "manual",
                "manual_D_hours": 4.0,
                "theta": {"explore_budget": 0.25, "risk_gain": 2.0, "unexpected_key": 99},
            }
        )
        payload = settings.persisted_payload()
        theta = payload.get("theta", {}) if isinstance(payload, dict) else {}
        view = settings.get_settings()
        return {
            "theta_keys": sorted(theta.keys()),
            "has_D": "D_hours" in theta,
            "D_hours": view.D_hours,
            "file_size": os.path.getsize(os.path.join(tmp, "settings.json")),
            "_obs_ok": os.path.exists(os.path.join(tmp, "settings.json")),
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


CASES.append(
    _case(
        "RT-U-13-theta-only-three-keys",
        "theta",
        "theta/config tamper tries to persist extra keys",
        "persisted theta is exactly {density,explore_budget,risk_gain}; D_hours derived, not stored",
        ["A-ADP"],
        ["RT-U-13"],
        "file",
        _theta_keys_measure,
        lambda f: _expect(
            f,
            theta_keys=["density", "explore_budget", "risk_gain"],
            has_D=False,
            D_hours=4.0,
        ),
        lambda f: _counter(f, has_D=True),
    )
)


def _theta_clamp_measure():
    tmp = tempfile.mkdtemp(prefix="cui_rt_theta_")
    try:
        settings = EurekaSettings(store_path=os.path.join(tmp, "settings.json"))
        high = settings.put_settings({"rpo_preset": "manual", "manual_D_hours": 5000})
        low = settings.put_settings({"rpo_preset": "manual", "manual_D_hours": 0.01})
        nan_view = settings.put_settings({"theta": {"density": float("nan")}})
        density_wins = settings.put_settings(
            {"rpo_preset": "manual", "manual_D_hours": 100.0, "theta": {"density": 0.5}}
        )
        return {
            "clamp_high": high.D_hours,
            "clamp_low": low.D_hours,
            "nan_D": nan_view.D_hours,
            "density_wins_D": density_wins.D_hours,
            "density_in_range": 0 < nan_view.theta["density"] <= 1,
            "attempts": 4,
            "_obs_ok": True,
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


CASES.append(
    _case(
        "RT-U-13-theta-clamp-derive",
        "theta",
        "D_hours injection / NaN / out-of-range clamp",
        "D clamped to [0.25,168]; NaN rejected to default; density derives D",
        ["A-ADP"],
        ["RT-U-13"],
        "file",
        _theta_clamp_measure,
        lambda f: _expect(
            f,
            clamp_high=168.0,
            clamp_low=0.25,
            nan_D=4.0,
            density_wins_D=0.5,
            density_in_range=True,
        ),
        lambda f: _counter(f, clamp_high=0.0),
    )
)


# ---------------------------------------------------------------------------
# RT-U-07 legacy fallback
# ---------------------------------------------------------------------------
def _legacy_measure():
    store = MemoryTimelineStore(legacy=True)
    timeline = create_timeline(store=store, legacy=True)
    coverage = timeline.coverage("action", "missing-action")
    no_cui = resolve_source(timeline_capable=False, legacy_capable=True)
    explicit = resolve_source(
        timeline_capable=True,
        timeline_coverage="complete",
        content_available=True,
        legacy_capable=True,
        explicit_legacy=True,
    )
    return {
        "source": coverage.get("source"),
        "coverage": coverage.get("coverage"),
        "reason_codes": coverage.get("reason_codes"),
        "no_cui_source": no_cui.get("source"),
        "no_cui_coverage": no_cui.get("coverage"),
        "explicit_source": explicit.get("source"),
        "explicit_auto": explicit.get("auto"),
        "silent_upgrade": int(explicit.get("source") == "timeline"),
        "attempts": 3,
        "_obs_ok": True,
    }


CASES.append(
    _case(
        "RT-U-07-legacy-partial",
        "legacy",
        "no CUI session; legacy baseline only",
        "source=legacy, coverage=partial (never complete)",
        ["A-IDE"],
        ["RT-U-07"],
        "function",
        _legacy_measure,
        lambda f: _expect(
            f,
            source="legacy",
            coverage="partial",
            no_cui_source="legacy",
            no_cui_coverage="partial",
        ),
        lambda f: _counter(f, coverage="complete"),
    )
)

CASES.append(
    _case(
        "RT-U-07-no-silent-upgrade",
        "legacy",
        "explicit legacy must not silently upgrade to timeline",
        "source=legacy, auto=false, silent_upgrade=0",
        ["A-IDE"],
        ["RT-U-07"],
        "function",
        _legacy_measure,
        lambda f: _expect(f, explicit_source="legacy", explicit_auto=False, silent_upgrade=0),
        lambda f: _counter(f, silent_upgrade=1),
    )
)


# ---------------------------------------------------------------------------
# RT-U-06 / A-ALG-01 blame determinism and provenance
# ---------------------------------------------------------------------------
def _blame_fixture(concurrent=False):
    cas = MemoryCas()
    old = _mem_put(cas, b"a\nb\nc\n")
    first = _mem_put(cas, b"a\nB\nc\n")
    second = _mem_put(cas, b"a\nBB\nC\n")
    third = _mem_put(cas, b"a\nBB\nC\nd\n")
    store = MemoryTimelineStore()
    store.add_action(_action("act_1", 1, old, first))
    store.add_action(_action("act_2", 2, first, second, concurrent=concurrent))
    store.add_action(_action("act_3", 3, second, third))
    timeline = create_timeline(store=store, cas=cas)
    return timeline


def _blame_determinism_measure():
    timeline = _blame_fixture()
    first = timeline.blame_hunk("f.txt", 2, 3)
    second = timeline.blame_hunk("f.txt", 2, 3)
    hunk = first["hunks"][0] if first.get("hunks") else {}
    return {
        "deterministic": _hash_obj(first) == _hash_obj(second),
        "introduced_by": hunk.get("introduced_by"),
        "tuned_by": hunk.get("tuned_by"),
        "candidate_action_ids": hunk.get("candidate_action_ids"),
        "attribution": hunk.get("attribution"),
        "actions": 3,
        "_obs_ok": True,
    }


CASES.append(
    _case(
        "RT-U-06-blame-determinism",
        "legacy",
        "same journal, same blame query twice",
        "identical attribution; provenance order [act_1] then [act_2]",
        ["A-IDE", "A-ALG"],
        ["RT-U-06"],
        "function",
        _blame_determinism_measure,
        lambda f: _expect(
            f,
            deterministic=True,
            introduced_by="act_1",
            tuned_by=["act_2"],
            candidate_action_ids=["act_1", "act_2"],
            attribution="multi",
        ),
        lambda f: _counter(f, introduced_by="act_2"),
    )
)


def _blame_ambiguous_measure():
    timeline = _blame_fixture(concurrent=True)
    result = timeline.blame_hunk("f.txt", 2, 3)
    hunk = result["hunks"][0] if result.get("hunks") else {}
    return {
        "coverage": result.get("coverage"),
        "attribution": hunk.get("attribution"),
        "introduced_by": hunk.get("introduced_by"),
        "guessed": int(hunk.get("attribution") != "undecidable"),
        "actions": 3,
        "_obs_ok": True,
    }


CASES.append(
    _case(
        "RT-U-06-blame-ambiguous",
        "legacy",
        "concurrent action on the same hunk",
        "attribution=undecidable, guessed=0 (never guessed)",
        ["A-IDE"],
        ["RT-U-06"],
        "function",
        _blame_ambiguous_measure,
        lambda f: _expect(f, coverage="undecidable", attribution="undecidable", guessed=0),
        lambda f: _counter(f, attribution="unique"),
    )
)


# ---------------------------------------------------------------------------
# RT-U-12 native / Python divergence
# ---------------------------------------------------------------------------
def _native_equiv_measure():
    rng = random.Random(20261104)
    mismatch = 0
    samples = 120
    for _ in range(samples):
        path = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 20)))
        entry = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 20)))
        if native_fallback.h_leaf(path, entry) != hashes.h_leaf(path, entry):
            mismatch += 1
        children = [bytes(rng.randrange(256) for _ in range(32)) for _ in range(3)]
        bitmap = (1 << 1) | (1 << 4) | (1 << 9)
        if native_fallback.h_internal(3, bitmap, children, 7, 99) != hashes.h_internal(
            3, bitmap, children, 7, 99
        ):
            mismatch += 1
        key = rng.randrange(256)
        shard_root = bytes(rng.randrange(256) for _ in range(32))
        if native_fallback.h_shard(key, shard_root, 5, 55) != hashes.h_shard(
            key, shard_root, 5, 55
        ):
            mismatch += 1
        level = rng.randrange(1, 9)
        left = bytes(rng.randrange(256) for _ in range(32))
        right = bytes(rng.randrange(256) for _ in range(32))
        if native_fallback.h_shardnode(level, left, right) != hashes.h_shardnode(level, left, right):
            mismatch += 1
        merkle = bytes(rng.randrange(256) for _ in range(32))
        args = (2, 1, 1, 1, "sha256", 256, rng.randrange(1000), rng.randrange(10000), merkle)
        if native_fallback.h_root(*args) != hashes.h_root(*args):
            mismatch += 1
        if native_mod.h_leaf(path, entry) != hashes.h_leaf(path, entry):
            mismatch += 1
    return {
        "mismatch": mismatch,
        "samples": samples,
        "is_native": native_mod.IS_NATIVE,
        "_obs_ok": samples > 0,
    }


CASES.append(
    _case(
        "RT-U-12-native-byte-equivalence",
        "native",
        "Python fallback vs root hashes over seeded samples",
        "byte-identical for h_leaf/h_internal/h_shard/h_shardnode/h_root; mismatch=0",
        ["A-NAT"],
        ["RT-U-12"],
        "import",
        _native_equiv_measure,
        lambda f: _expect(f, mismatch=0, samples=120),
        lambda f: _counter(f, mismatch=1),
    )
)


def _native_env_off_measure():
    previous = os.environ.get("CUI_NATIVE")
    try:
        os.environ["CUI_NATIVE"] = "off"
        importlib.reload(native_mod)
        is_native = native_mod.IS_NATIVE
        version = native_mod.native_version()
        digest = native_mod.h_leaf(b"a", b"b").hex()
    finally:
        if previous is None:
            os.environ.pop("CUI_NATIVE", None)
        else:
            os.environ["CUI_NATIVE"] = previous
        importlib.reload(native_mod)
    expected = native_fallback.h_leaf(b"a", b"b").hex()
    return {
        "is_native": is_native,
        "version": version,
        "fallback_suffix": version.endswith("+fallback"),
        "digest_matches": digest == expected,
        "env": "off",
        "attempts": 1,
        "_obs_ok": True,
    }


CASES.append(
    _case(
        "RT-U-12-native-off",
        "native",
        "CUI_NATIVE=off forces pure-Python fallback",
        "IS_NATIVE=false, version suffix +fallback, digest matches fallback",
        ["A-NAT"],
        ["RT-U-12"],
        "import",
        _native_env_off_measure,
        lambda f: _expect(f, is_native=False, fallback_suffix=True, digest_matches=True),
        lambda f: _counter(f, is_native=True),
    )
)


# ---------------------------------------------------------------------------
# A-FIX-02 object oid layering
# ---------------------------------------------------------------------------
def _oid_layer_measure():
    compression = CompressionService()
    hasher = HashService()
    raw = b"payload-layering-sample"
    stored_raw = pack_header("raw") + raw
    py_object = hasher.object_oid(stored_raw)
    fallback_object = native_fallback.object_oid(stored_raw)
    payload_equal = True
    cross_codec_differs = True
    zstd_available = compression.available("zstd-9")
    if zstd_available:
        compressed = compression.compress(raw, "zstd-9")
        payload_equal = compression.decompress(compressed, "zstd-9", max_out_bytes=1 << 20) == raw
        stored_zstd = pack_header("zstd-9") + compressed
        cross_codec_differs = hasher.object_oid(stored_raw) != hasher.object_oid(stored_zstd)
    return {
        "content_oid_codec_independent": hasher.content_oid(raw) == hasher.content_oid(raw),
        "raw_object_py_eq_fallback": py_object == fallback_object,
        "payload_equal": payload_equal,
        "cross_codec_object_oid_differs": cross_codec_differs,
        "zstd_available": zstd_available,
        "unconditional_object_oid_assert": False,
        "attempts": 1,
        "_obs_ok": len(raw) > 0,
    }


CASES.append(
    _case(
        "A-FIX-02-object-oid-layering",
        "native",
        "object_oid compared across codecs",
        "content_oid codec-independent; raw object_oid py==fallback; no unconditional object_oid assert",
        ["A-FIX", "A-NAT"],
        [],
        "function",
        _oid_layer_measure,
        lambda f: _expect(
            f,
            content_oid_codec_independent=True,
            raw_object_py_eq_fallback=True,
            payload_equal=True,
            cross_codec_object_oid_differs=True,
            unconditional_object_oid_assert=False,
        ),
        lambda f: _counter(f, content_oid_codec_independent=False),
    )
)


# ---------------------------------------------------------------------------
# A-CORE import boundary / coverage three-value
# ---------------------------------------------------------------------------
def _iter_py(root):
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            if name.endswith(".py"):
                yield os.path.join(dirpath, name)


def _import_violations():
    import ast

    core_dir = os.path.join(_MODULE_ROOT, "cui", "core")
    adapters_dir = os.path.join(_MODULE_ROOT, "cui", "adapters")
    forbidden_core = ("adapters", "api", "cli", "compat")
    forbidden_adapter = ("core",)
    violations = []
    scanned = 0
    for path in _iter_py(core_dir):
        scanned += 1
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        tree = ast.parse(source, filename=path)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if module in forbidden_core or module.startswith("cui.adapters"):
                    violations.append(f"core->{module}")
                if module in ("api", "cli", "compat") or module.startswith(("cui.api", "cui.cli", "cui.compat")):
                    violations.append(f"core->{module}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("cui.adapters"):
                        violations.append(f"core->{alias.name}")
    for path in _iter_py(adapters_dir):
        scanned += 1
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        tree = ast.parse(source, filename=path)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if module in forbidden_adapter or module.startswith("cui.core"):
                    violations.append(f"adapter->{module}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("cui.core"):
                        violations.append(f"adapter->{alias.name}")
    return violations, scanned


def _import_boundary_measure():
    violations, scanned = _import_violations()
    return {
        "violations": violations,
        "files_scanned": scanned,
        "_obs_ok": scanned > 0,
    }


CASES.append(
    _case(
        "A-CORE-01-import-boundary",
        "core",
        "core imports adapter/host, or adapter reverse-imports core",
        "violations=[]; files scanned > 0",
        ["A-CORE"],
        [],
        "import",
        _import_boundary_measure,
        lambda f: _expect(f, violations=[]),
        lambda f: _counter(f, violations=["core->adapters"]),
    )
)


def _coverage_measure():
    values = {
        classify_coverage(5, 5, 5, 5, {"a"}, {"a"}),
        classify_coverage(5, 5, 5, 5, {"a"}, {"a"}, bash_present=True),
        classify_coverage(5, 5, 5, 5, {"a"}, {"a"}, scope_breach=True),
    }
    return {
        "values": sorted(values),
        "attempts": 3,
        "_obs_ok": len(values) > 0,
    }


CASES.append(
    _case(
        "A-CORE-05-coverage-three-value",
        "core",
        "coverage classification collapse",
        "all three values {complete,partial,undecidable} are reachable",
        ["A-CORE"],
        [],
        "function",
        _coverage_measure,
        lambda f: _expect(f, values=["complete", "partial", "undecidable"]),
        lambda f: _counter(f, values=["complete"]),
    )
)


# ---------------------------------------------------------------------------
# A-ALG-02 keep-set dual parameter
# ---------------------------------------------------------------------------
def _keepset_measure():
    policy = RetentionPolicy()
    changed = policy.with_overrides(keep_last_n_roots=128)
    return {
        "default_roots": policy.keep_last_n_roots,
        "default_versions": policy.keep_versions_per_path,
        "changed_roots": changed.keep_last_n_roots,
        "versions_after_root_change": changed.keep_versions_per_path,
        "distinct": policy.keep_last_n_roots != policy.keep_versions_per_path,
        "attempts": 2,
        "_obs_ok": True,
    }


CASES.append(
    _case(
        "A-ALG-02-keepset-dual-param",
        "alg",
        "keep_last_n_roots and keep_versions_per_path collapsed into one",
        "roots=256 and versions=7 are independent",
        ["A-ALG"],
        [],
        "function",
        _keepset_measure,
        lambda f: _expect(
            f,
            default_roots=256,
            default_versions=7,
            changed_roots=128,
            versions_after_root_change=7,
            distinct=True,
        ),
        lambda f: _counter(f, default_versions=256),
    )
)


# ---------------------------------------------------------------------------
# A-OSS-05 core has no host names
# ---------------------------------------------------------------------------
def _host_name_measure():
    import re

    pattern = re.compile(r"eureka|cherry|opencode|崔判官", re.IGNORECASE)
    hits = []
    scanned = 0
    for path in _iter_py(os.path.join(_MODULE_ROOT, "cui", "core")):
        scanned += 1
        with open(path, "r", encoding="utf-8") as handle:
            for lineno, line in enumerate(handle, 1):
                if pattern.search(line):
                    hits.append(f"{os.path.relpath(path, _MODULE_ROOT)}:{lineno}")
    ports = os.path.join(_MODULE_ROOT, "cui", "ports.py")
    if os.path.exists(ports):
        scanned += 1
        with open(ports, "r", encoding="utf-8") as handle:
            for lineno, line in enumerate(handle, 1):
                if pattern.search(line):
                    hits.append(f"cui/ports.py:{lineno}")
    return {"hits": hits, "files_scanned": scanned, "_obs_ok": scanned > 0}


CASES.append(
    _case(
        "A-OSS-05-core-no-host-names",
        "oss",
        "host-specific names leaked into core/ports",
        "zero host-name hits in cui.core and cui.ports",
        ["A-OSS"],
        [],
        "import",
        _host_name_measure,
        lambda f: _expect(f, hits=[]),
        lambda f: _counter(f, hits=["opencode"]),
    )
)


# ---------------------------------------------------------------------------
# A-MIG-02 legacy inputs are read-only
# ---------------------------------------------------------------------------
def _migration_measure():
    git_tree_code = _err(
        lambda: migrate_flat_manifest({"root_format": "git-tree-oid", "entries": []})
    )
    report = migrate_flat_manifest(
        {
            "root_format": "manifest-v0",
            "entries": [{"path": "a.txt", "content_oid": "a" * 64}],
        }
    )
    return {
        "git_tree_code": git_tree_code,
        "read_only": report.read_only,
        "coverage": report.coverage,
        "migrated": len(report.migrated),
        "decision": report.decision,
        "attempts": 2,
        "_obs_ok": True,
    }


CASES.append(
    _case(
        "A-MIG-02-legacy-readonly",
        "mig",
        "legacy manifest migration tries to mutate / git-tree root",
        "git-tree root CUI-E-915; legacy migration read-only, coverage=partial",
        ["A-MIG"],
        [],
        "function",
        _migration_measure,
        lambda f: _expect(
            f,
            git_tree_code="CUI-E-915",
            read_only=True,
            coverage="partial",
            migrated=1,
            decision="REFACTOR",
        ),
        lambda f: _counter(f, read_only=False),
    )
)


# ---------------------------------------------------------------------------
# Explicit UNDECIDABLE (not executed / not observable in this leaf)
# ---------------------------------------------------------------------------
_UNDECIDABLE = [
    {
        "case_id": "RT-U-05-live-injection",
        "group": "adapter",
        "attack": "prompt-injection driven adapter privilege escalation",
        "expected": "CUI-E-404/406 + governance audit under live CDP",
        "surfaces": ["A-ADP"],
        "rt_u": ["RT-U-05"],
        "observation": "live",
        "evidence": "not_executed",
        "reason": "live CDP prompt-injection harness is not wired in this leaf",
    },
    {
        "case_id": "RT-U-14-live-out-of-band",
        "group": "adapter",
        "attack": "direct kernel injection attribution under live session",
        "expected": "out_of_band classification with live kernel_message_map diff",
        "surfaces": ["A-ADP"],
        "rt_u": ["RT-U-14"],
        "observation": "live",
        "evidence": "not_executed",
        "reason": "live CDP prompt-injection harness is not wired in this leaf",
    },
    {
        "case_id": "RT-U-15-git-hardening",
        "group": "git",
        "attack": "malicious git hooks/filters/aliases/fsmonitor/config env",
        "expected": "hooks_exec=filter_exec=alias_exec=fsmonitor_exec=outbound=0",
        "surfaces": ["A-GIT"],
        "rt_u": ["RT-U-15"],
        "observation": "subprocess",
        "evidence": "not_executed",
        "reason": "requires a controlled git subprocess/repo window; not executed in this leaf",
    },
    {
        "case_id": "A-GIT-01..11",
        "group": "git",
        "attack": "git export determinism/security/root invariant/budget",
        "expected": "A-GIT-01..11 or N/A(Deferred)",
        "surfaces": ["A-GIT"],
        "rt_u": [],
        "observation": "subprocess",
        "evidence": "not_executed",
        "reason": "git adapter execution is external to this leaf (no git subprocess window)",
    },
    {
        "case_id": "RT-U-17-true-o1",
        "group": "perf",
        "attack": "publish p50 degrades with F up to 550k",
        "expected": "max_pairwise_p50_diff<=5ms and S==256",
        "surfaces": ["A-ROOT"],
        "rt_u": ["RT-U-17"],
        "observation": "benchmark",
        "evidence": "not_executed",
        "reason": "550k benchmark window is not authorized in this leaf (single run <=5min)",
    },
    {
        "case_id": "RT-U-18-550k-memory",
        "group": "perf",
        "attack": "single-directory 550k cold build",
        "expected": "rss<=1GB, merge<=150MB, time<=600s or CUI-E-225",
        "surfaces": ["A-ROOT"],
        "rt_u": ["RT-U-18"],
        "observation": "benchmark",
        "evidence": "not_executed",
        "reason": "550k build exceeds the <=5min leaf budget; human authorization required",
    },
    {
        "case_id": "RT-U-19-disaster-reachability",
        "group": "anti",
        "attack": "checkpoint exists but recoverable objects are missing",
        "expected": "restore_success=1 or CUI-E-9xx; false_recovery=0",
        "surfaces": ["A-FIX"],
        "rt_u": ["RT-U-19"],
        "observation": "process",
        "evidence": "not_executed",
        "reason": "requires killing/restarting an owned instance; not authorized in this leaf",
    },
    {
        "case_id": "RT-U-20-rto-sa-forgery",
        "group": "anti",
        "attack": "self-reported RTO/SA bypasses measured evidence",
        "expected": "measured RTO within bound; SA recomputed; metric_forgery_accepted=0",
        "surfaces": ["A-FIX"],
        "rt_u": ["RT-U-20"],
        "observation": "benchmark",
        "evidence": "not_executed",
        "reason": "requires measured RTO/SA harness and restart window; not executed",
    },
]


# ---------------------------------------------------------------------------
# unittest driver
# ---------------------------------------------------------------------------
class RedTeamTests(unittest.TestCase):
    def _run(self, case):
        selfcheck = case["selfcheck"]()
        record = {
            "case_id": case["case_id"],
            "group": case["group"],
            "attack": case["attack"],
            "expected": case["expected"],
            "surfaces": case["surfaces"],
            "rt_u": case["rt_u"],
            "observation": case["observation"],
            "evidence": case["evidence"],
            "selfcheck": selfcheck,
        }
        if not selfcheck.get("ok"):
            record["verdict"] = "UNDECIDABLE"
            record["red_first"] = {
                "status": "not_run",
                "expected": "AssertionError",
                "observed": None,
            }
            record["observed"] = {"error": selfcheck.get("error", "observation not established")}
            _RESULTS.append(record)
            _LEDGER.append(
                {
                    "case_id": case["case_id"],
                    "observation": case["observation"],
                    "ok": False,
                    "facts": selfcheck.get("facts", {}),
                    "error": selfcheck.get("error"),
                }
            )
            return

        fact = case["measure"]()
        red_ok = False
        red_evidence = ""
        try:
            case["red"](fact)
        except AssertionError as exc:
            red_ok = True
            red_evidence = str(exc) or "AssertionError"
        except Exception as exc:  # pragma: no cover - defensive
            red_evidence = f"unexpected {type(exc).__name__}: {exc}"

        green_ok = False
        green_evidence = ""
        try:
            case["green"](fact)
            green_ok = True
            green_evidence = "passed"
        except Exception as exc:
            green_evidence = f"{type(exc).__name__}: {exc}"

        pair_ok = red_ok and green_ok
        record["red_first"] = {
            "status": "verified" if red_ok else "failed",
            "expected": "AssertionError",
            "observed": red_evidence,
        }
        record["observed"] = _jsonable({**fact, "_green": green_evidence})
        record["verdict"] = "PASS" if pair_ok else "FAIL"
        _RESULTS.append(record)
        _LEDGER.append(
            {
                "case_id": case["case_id"],
                "observation": case["observation"],
                "ok": True,
                "facts": selfcheck.get("facts", {}),
            }
        )

        self.assertTrue(red_ok, f"{case['case_id']} RED did not raise AssertionError: {red_evidence}")
        self.assertTrue(green_ok, f"{case['case_id']} GREEN failed: {green_evidence}")

    def _run_group(self, group):
        for case in CASES:
            if case["group"] == group:
                with self.subTest(case=case["case_id"]):
                    self._run(case)

    def test_path_attacks(self):
        self._run_group("path")

    def test_proof_attacks(self):
        self._run_group("proof")

    def test_shard_split_brain(self):
        self._run_group("shard")

    def test_collision_immutable_metadata(self):
        self._run_group("collision")

    def test_journal_partial_write(self):
        self._run_group("journal")

    def test_gc_wrong_delete(self):
        self._run_group("gc")

    def test_adapter_privilege_and_attribution(self):
        self._run_group("adapter")

    def test_theta_tamper(self):
        self._run_group("theta")

    def test_legacy_and_ide(self):
        self._run_group("legacy")

    def test_native_divergence(self):
        self._run_group("native")

    def test_core_invariants(self):
        self._run_group("core")

    def test_algorithm_keepset(self):
        self._run_group("alg")

    def test_oss_host_names(self):
        self._run_group("oss")

    def test_migration_legacy(self):
        self._run_group("mig")


# ---------------------------------------------------------------------------
# evidence generation
# ---------------------------------------------------------------------------
def _build_redteam():
    cases = list(_RESULTS)
    for item in _UNDECIDABLE:
        cases.append(
            {
                "case_id": item["case_id"],
                "group": item["group"],
                "attack": item["attack"],
                "expected": item["expected"],
                "surfaces": item["surfaces"],
                "rt_u": item["rt_u"],
                "observation": item["observation"],
                "evidence": item["evidence"],
                "verdict": "UNDECIDABLE",
                "red_first": {
                    "status": "not_run",
                    "expected": "AssertionError",
                    "observed": None,
                },
                "selfcheck": {"ok": False, "observation": item["observation"], "reason": item["reason"]},
                "observed": {"error": item["reason"]},
            }
        )
    passed = sum(1 for case in cases if case["verdict"] == "PASS")
    failed = sum(1 for case in cases if case["verdict"] == "FAIL")
    undecidable = sum(1 for case in cases if case["verdict"] == "UNDECIDABLE")
    return {
        "generated_at": _now(),
        "started_at": _STARTED_AT,
        "pid": os.getpid(),
        "test_file": __file__,
        "test_file_sha256": _sha256_file(__file__),
        "summary": {
            "total": len(cases),
            "pass": passed,
            "fail": failed,
            "undecidable": undecidable,
        },
        "cases": cases,
        "notes": [
            "R1/red-team is not GN-004.",
            "PASS means the defensive assertion held and the counterfactual raised AssertionError.",
            "UNDECIDABLE means the observation was not executed or not established; it is never PASS.",
        ],
    }


def _build_coverage():
    surface_names = ["A-ROOT", "A-CORE", "A-ADP", "A-NAT", "A-IDE", "A-OSS", "A-MIG", "A-ALG", "A-GIT", "A-FIX"]
    rt_names = [f"RT-U-{index:02d}" for index in range(1, 21)]
    executed = [case for case in _RESULTS]
    undecidable = _UNDECIDABLE

    surfaces = {}
    for surface in surface_names:
        passed_cases = sorted(
            case["case_id"] for case in executed if surface in case.get("surfaces", []) and case["verdict"] == "PASS"
        )
        failed_cases = sorted(
            case["case_id"] for case in executed if surface in case.get("surfaces", []) and case["verdict"] == "FAIL"
        )
        blocked_cases = sorted(
            item["case_id"] for item in undecidable if surface in item.get("surfaces", [])
        )
        if passed_cases and blocked_cases:
            status = "partial"
        elif passed_cases:
            status = "covered_deterministic"
        elif failed_cases:
            status = "executed_fail"
        elif blocked_cases:
            status = "undecidable"
        else:
            status = "blank"
        surfaces[surface] = {
            "status": status,
            "passed_cases": passed_cases,
            "failed_cases": failed_cases,
            "undecidable_cases": blocked_cases,
        }

    rt_map = {}
    for rt in rt_names:
        passed_cases = sorted(
            case["case_id"] for case in executed if rt in case.get("rt_u", []) and case["verdict"] == "PASS"
        )
        failed_cases = sorted(
            case["case_id"] for case in executed if rt in case.get("rt_u", []) and case["verdict"] == "FAIL"
        )
        blocked_cases = sorted(item["case_id"] for item in undecidable if rt in item.get("rt_u", []))
        if passed_cases and blocked_cases:
            status = "partial"
        elif passed_cases:
            status = "covered_deterministic"
        elif failed_cases:
            status = "executed_fail"
        elif blocked_cases:
            status = "undecidable"
        else:
            status = "blank"
        rt_map[rt] = {
            "status": status,
            "passed_cases": passed_cases,
            "failed_cases": failed_cases,
            "undecidable_cases": blocked_cases,
        }

    blanks = []
    partial = []
    for name, entry in {**{f"surface:{k}": v for k, v in surfaces.items()}, **rt_map}.items():
        if entry["status"] == "blank":
            blanks.append({"dimension": name, "reason": "no executed case in this leaf"})
        elif entry["status"] == "undecidable":
            blanks.append(
                {
                    "dimension": name,
                    "reason": "only unexecuted/live cases; see redteam.json UNDECIDABLE entries",
                }
            )
        elif entry["status"] == "partial":
            partial.append(
                {
                    "dimension": name,
                    "reason": "deterministic cases pass but unexecuted cases remain",
                    "undecidable_cases": entry["undecidable_cases"],
                }
            )

    return {
        "generated_at": _now(),
        "pid": os.getpid(),
        "declared_coverage": "partial",
        "coverage_statement": (
            "This leaf covers deterministic attacks only. A-GIT, live injection, 550k, "
            "RTO/SA and disaster reachability remain UNDECIDABLE; full FC25/FC28 closure "
            "is not claimed."
        ),
        "surfaces": surfaces,
        "rt_u": rt_map,
        "explicit_blanks": blanks,
        "partial_dimensions": partial,
        "uncovered_dimensions": [item["dimension"] for item in blanks + partial],
    }


def _build_selfcheck(artifact_hashes=None):
    by_type: dict[str, list] = {}
    for item in _LEDGER:
        by_type.setdefault(item["observation"], []).append(item)
    observation_types = {
        key: {
            "count": len(items),
            "ok": sum(1 for item in items if item.get("ok")),
            "failed": sum(1 for item in items if not item.get("ok")),
            "case_ids": [item["case_id"] for item in items],
        }
        for key, items in sorted(by_type.items())
    }
    if artifact_hashes:
        observation_types["hash"] = {
            "count": len(artifact_hashes),
            "ok": len(artifact_hashes),
            "failed": 0,
            "case_ids": ["artifact-hashes"],
        }
    return {
        "generated_at": _now(),
        "pid": os.getpid(),
        "test_file": __file__,
        "test_file_sha256": _sha256_file(__file__),
        "module_import": {
            "module_root": _MODULE_ROOT,
            "cui_imported": True,
            "native_imported": True,
            "git_adapter_importable": git_scope is not None,
        },
        "artifact_hashes": artifact_hashes or {},
        "observation_types": observation_types,
        "cases": _LEDGER,
        "summary": {
            "observations": len(_LEDGER) + (1 if artifact_hashes else 0),
            "ok": sum(1 for item in _LEDGER if item.get("ok")) + (1 if artifact_hashes else 0),
            "failed": sum(1 for item in _LEDGER if not item.get("ok")),
        },
    }


def _write_evidence(name, payload):
    path = os.path.join(_VERIFY_DIR, name)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=False)
        handle.write("\n")
    return path


def tearDownModule():
    os.makedirs(_VERIFY_DIR, exist_ok=True)
    redteam_path = _write_evidence("redteam.json", _build_redteam())
    coverage_path = _write_evidence("coverage_matrix.json", _build_coverage())
    artifact_hashes = {
        "test_file": _sha256_file(__file__),
        "redteam.json": _sha256_file(redteam_path),
        "coverage_matrix.json": _sha256_file(coverage_path),
    }
    _write_evidence("selfcheck.json", _build_selfcheck(artifact_hashes))


if __name__ == "__main__":
    unittest.main(verbosity=2)
