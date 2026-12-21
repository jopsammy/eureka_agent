"""WP8 storage + WP10 fallback tests (unittest, stdlib only).

Run directly::

    python tests/test_cui_storage_native.py

Every negative assertion goes through :func:`expect_error`; the red-first class
proves that helper (and byte equality) can actually fail, so a passing run is
not vacuous.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_ROOT = os.path.dirname(_HERE)
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from cui.cbor import dumps as cbor_dumps  # noqa: E402
from cui.compression import CompressionService  # noqa: E402
from cui.errors import CuiError  # noqa: E402
from cui.hash import HashService, crc32c  # noqa: E402
from cui.root import hashes as ref_hashes  # noqa: E402
from cui.types import HostEvent  # noqa: E402

from cui.adapters.fs.cas import FsCas  # noqa: E402
from cui.adapters.fs.storage import FsStorage  # noqa: E402
from cui.adapters.memory.cas import MemoryCas, pack_header, unpack_header  # noqa: E402
from cui.adapters.memory.storage import MemoryStorage  # noqa: E402
from cui.adapters.sqlite.storage import SqliteStorage  # noqa: E402
from cui.adapters.test.clock import FixedClock  # noqa: E402
from cui.adapters.test.event_source import ScriptedEventSource  # noqa: E402
from cui.adapters.test.governance import NullGovernance  # noqa: E402
from cui.adapters.test.telemetry import NullTelemetry  # noqa: E402
from cui import native  # noqa: E402
from cui.native import fallback as native_fallback  # noqa: E402


def expect_error(testcase: unittest.TestCase, fn, code: str) -> CuiError:
    try:
        fn()
    except CuiError as exc:
        testcase.assertEqual(exc.code, code)
        return exc
    raise AssertionError(f"expected CuiError {code}, but no error was raised")


class RedFirstProofTests(unittest.TestCase):
    def test_expected_error_helper_is_not_vacuous(self) -> None:
        with self.assertRaises(AssertionError):
            expect_error(self, lambda: 1 + 1, "CUI-E-230")

    def test_expected_error_code_is_not_vacuous(self) -> None:
        def boom() -> None:
            raise CuiError("CUI-E-202", "boom")

        with self.assertRaises(AssertionError):
            expect_error(self, boom, "CUI-E-230")

    def test_byte_equality_is_not_vacuous(self) -> None:
        with self.assertRaises(AssertionError):
            self.assertEqual(b"left", b"right")


class HashServiceTests(unittest.TestCase):
    def test_dual_key_helpers(self) -> None:
        service = HashService()
        data = b"payload"
        self.assertEqual(service.sha256(data), hashlib.sha256(data).digest())
        self.assertEqual(service.sha256_hex(data), hashlib.sha256(data).hexdigest())
        self.assertEqual(service.content_oid(data), "sha256:" + hashlib.sha256(data).hexdigest())
        stored = pack_header("raw") + data
        self.assertEqual(service.object_oid(stored), "sha256:" + hashlib.sha256(stored).hexdigest())
        self.assertEqual(service.md5_hex(data), hashlib.md5(data).hexdigest())

    def test_crc32c_known_vector(self) -> None:
        # CRC-32C("123456789") = 0xE3069283
        self.assertEqual(crc32c(b"123456789"), 0xE3069283)


class CompressionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = CompressionService()

    def test_raw_roundtrip(self) -> None:
        data = bytes(range(256)) * 4
        self.assertTrue(self.service.available("raw"))
        self.assertEqual(self.service.compress(data, "raw"), data)
        self.assertEqual(self.service.decompress(data, "raw", max_out_bytes=len(data)), data)

    def test_zstd_roundtrip(self) -> None:
        for codec in ("zstd-9", "zstd-19"):
            with self.subTest(codec=codec):
                self.assertTrue(self.service.available(codec))
                data = b"compress me " * 500
                stored = self.service.compress(data, codec)
                self.assertNotEqual(stored, data)
                self.assertEqual(
                    self.service.decompress(stored, codec, max_out_bytes=len(data) + 1),
                    data,
                )

    def test_missing_zstd_raises_906(self) -> None:
        service = CompressionService(enable_zstd=False)
        self.assertFalse(service.available("zstd-9"))
        expect_error(self, lambda: service.compress(b"x", "zstd-9"), "CUI-E-906")
        expect_error(
            self,
            lambda: service.decompress(b"x", "zstd-9", max_out_bytes=10),
            "CUI-E-906",
        )

    def test_unknown_codec_raises_108(self) -> None:
        expect_error(self, lambda: self.service.compress(b"x", "brotli"), "CUI-E-108")

    def test_max_out_bytes_guard(self) -> None:
        stored = self.service.compress(b"a" * 4096, "zstd-9")
        expect_error(
            self,
            lambda: self.service.decompress(stored, "zstd-9", max_out_bytes=16),
            "CUI-E-204",
        )


class MemoryCasTests(unittest.TestCase):
    def test_raw_dual_keys_and_dedup(self) -> None:
        cas = MemoryCas()
        data = b"hello dual key"
        result = cas.put(data)
        self.assertFalse(result.dedup)
        self.assertEqual(result.content_oid, "sha256:" + hashlib.sha256(data).hexdigest())
        stored = pack_header("raw") + data
        self.assertEqual(result.oid, "sha256:" + hashlib.sha256(stored).hexdigest())
        self.assertEqual(cas.get(result.oid), data)
        self.assertEqual(cas.object_for_content(result.content_oid), result.oid)
        stat = cas.stat(result.oid)
        self.assertEqual(stat.codec, "raw")
        self.assertFalse(stat.tombstoned)
        again = cas.put(data)
        self.assertTrue(again.dedup)
        self.assertEqual(again.oid, result.oid)

    def test_zstd_dual_key_shares_content_oid(self) -> None:
        cas = MemoryCas()
        data = b"zstd dual key " * 64
        raw = cas.put(data, codec="raw")
        packed = cas.put(data, codec="zstd-9")
        self.assertEqual(packed.content_oid, raw.content_oid)
        self.assertNotEqual(packed.oid, raw.oid)
        self.assertEqual(cas.get(packed.oid), data)
        codec, flags, payload = unpack_header(cas._objects[packed.oid].stored)
        self.assertEqual(codec, "zstd-9")
        self.assertLess(len(payload), len(data))
        self.assertEqual(flags, 0)

    def test_put_node_plain_oid_and_immutability(self) -> None:
        cas = MemoryCas()
        raw = b"canonical node bytes"
        oid = "sha256:" + hashlib.sha256(raw).hexdigest()
        result = cas.put_node(oid, raw)
        self.assertEqual(result.content_oid, oid)
        self.assertEqual(cas.get(oid), raw)
        expect_error(self, lambda: cas.put_node(oid, b"different bytes"), "CUI-E-230")

    def test_put_node_trusts_domain_separated_oid(self) -> None:
        # The root layer stores HAMT/shard nodes under their H_* hash, which is
        # not sha256(canonical_bytes).  The CAS must trust that oid but still
        # bind content_oid = sha256(canonical bytes).
        cas = MemoryCas()
        node_bytes = cbor_dumps({"t": "leaf", "v": "cui.root/1.0.0", "path": "a", "entry": {}})
        node_oid = "sha256:" + ref_hashes.h_leaf(b"a", cbor_dumps({})).hex()
        cas.put_node(node_oid, node_bytes)
        self.assertEqual(cas.get(node_oid), node_bytes)
        stat = cas.stat(node_oid)
        self.assertEqual(stat.content_oid, "sha256:" + hashlib.sha256(node_bytes).hexdigest())
        self.assertNotEqual(stat.content_oid, stat.oid)

    def test_tombstone_sweep_and_lease(self) -> None:
        cas = MemoryCas()
        result = cas.put(b"collect me")
        cas.tombstone(result.oid)
        self.assertTrue(cas.stat(result.oid).tombstoned)
        cas.sweep(result.oid)
        expect_error(self, lambda: cas.get(result.oid), "CUI-E-202")

        leased = cas.put(b"leased")
        cas.lease(leased.oid, 60_000)
        cas.tombstone(leased.oid)
        expect_error(self, lambda: cas.sweep(leased.oid), "CUI-E-508")

    def test_missing_and_live_sweep_errors(self) -> None:
        cas = MemoryCas()
        expect_error(self, lambda: cas.get("sha256:" + "0" * 64), "CUI-E-202")
        live = cas.put(b"live")
        expect_error(self, lambda: cas.sweep(live.oid), "CUI-E-226")


class FsCasTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        self.cas = FsCas(self.root)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _object_path(self, oid: str) -> str:
        hex_oid = oid[7:] if oid.startswith("sha256:") else oid
        return os.path.join(self.root, "objects", hex_oid[:2], hex_oid)

    def test_put_get_dedup_and_layout(self) -> None:
        data = b"filesystem object"
        result = self.cas.put(data)
        self.assertTrue(os.path.isfile(self._object_path(result.oid)))
        self.assertEqual(self.cas.get(result.oid), data)
        again = self.cas.put(data)
        self.assertTrue(again.dedup)
        self.assertEqual(again.oid, result.oid)
        self.assertEqual(self.cas.object_for_content(result.content_oid), result.oid)
        with open(self._object_path(result.oid), "rb") as handle:
            stored = handle.read()
        self.assertEqual(stored[:3], b"CUI")
        self.assertEqual(self.cas.stat(result.oid).codec, "raw")

    def test_zstd_object(self) -> None:
        data = b"filesystem zstd " * 100
        result = self.cas.put(data, codec="zstd-9")
        self.assertEqual(self.cas.get(result.oid), data)
        self.assertEqual(self.cas.stat(result.oid).codec, "zstd-9")

    def test_corrupt_object_raises_203(self) -> None:
        result = self.cas.put(b"tamper me")
        path = self._object_path(result.oid)
        with open(path, "r+b") as handle:
            handle.seek(8)
            first = handle.read(1)
            handle.seek(8)
            handle.write(bytes([first[0] ^ 0xFF]))
        expect_error(self, lambda: self.cas.get(result.oid), "CUI-E-203")

    def test_put_node_and_overwrite(self) -> None:
        raw = b"fs node"
        oid = "sha256:" + hashlib.sha256(raw).hexdigest()
        self.cas.put_node(oid, raw)
        self.assertEqual(self.cas.get(oid), raw)
        expect_error(self, lambda: self.cas.put_node(oid, b"other"), "CUI-E-230")

    def test_put_node_trusts_domain_separated_oid(self) -> None:
        node_bytes = cbor_dumps({"t": "internal", "depth": 0, "bitmap": 0, "children": []})
        node_oid = "sha256:" + ref_hashes.h_internal(0, 0, [], 0, 0).hex()
        self.cas.put_node(node_oid, node_bytes)
        self.assertEqual(self.cas.get(node_oid), node_bytes)
        stat = self.cas.stat(node_oid)
        self.assertEqual(stat.content_oid, "sha256:" + hashlib.sha256(node_bytes).hexdigest())

    def test_tombstone_sweep_lease(self) -> None:
        result = self.cas.put(b"fs gc")
        self.cas.lease(result.oid, 60_000)
        self.cas.tombstone(result.oid)
        expect_error(self, lambda: self.cas.sweep(result.oid), "CUI-E-508")
        self.cas.sweep(result.oid) if False else None
        # A fresh unleased copy can be swept.
        fresh = self.cas.put(b"fs gc two")
        self.cas.tombstone(fresh.oid)
        self.cas.sweep(fresh.oid)
        expect_error(self, lambda: self.cas.get(fresh.oid), "CUI-E-202")


class StorageContractTests(unittest.TestCase):
    def _open(self, kind: str, root: str, *, read_only: bool = False):
        if kind == "memory":
            storage = MemoryStorage()
        elif kind == "fs":
            storage = FsStorage()
        else:
            storage = SqliteStorage()
        storage.open(root, read_only=read_only)
        return storage

    def test_common_storage_contract(self) -> None:
        for kind in ("memory", "fs", "sqlite"):
            with self.subTest(kind=kind):
                with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as root:
                    storage = self._open(kind, root)
                    first = storage.append_journal({"seq": 1, "kind": "signal", "payload": {"n": 1}})
                    second = storage.append_journal({"seq": 2, "kind": "delta", "payload": {"n": 2}})
                    third = storage.append_journal(
                        {"seq": 3, "kind": "checkpoint", "payload": {"n": 3}, "idempotency_key": "k3"}
                    )
                    self.assertEqual((first.seq, second.seq, third.seq), (1, 2, 3))
                    self.assertFalse(third.idempotent)
                    replay = list(storage.replay_journal())
                    self.assertEqual([item["seq"] for item in replay], [1, 2, 3])
                    replay_after = list(storage.replay_journal(after_seq=1))
                    self.assertEqual([item["seq"] for item in replay_after], [2, 3])

                    duplicate = storage.append_journal(
                        {"seq": 3, "kind": "checkpoint", "payload": {"n": 3}, "idempotency_key": "k3"}
                    )
                    self.assertTrue(duplicate.idempotent)
                    self.assertEqual(duplicate.seq, 3)
                    expect_error(
                        self,
                        lambda: storage.append_journal(
                            {"seq": 4, "kind": "delta", "payload": {"n": 9}, "idempotency_key": "k3"}
                        ),
                        "CUI-E-303",
                    )

                    storage.truncate_journal(third.offset)
                    self.assertEqual([item["seq"] for item in storage.replay_journal()], [1, 2])
                    fourth = storage.append_journal({"kind": "delta", "payload": {"n": 4}})
                    self.assertEqual(fourth.seq, 3)

                    checkpoint = storage.publish_checkpoint({"seq": 7, "root": "aa", "coverage": "complete"})
                    self.assertIn("digest", checkpoint)
                    self.assertEqual(storage.publish_checkpoint({"seq": 7, "root": "aa", "coverage": "complete"})["digest"], checkpoint["digest"])
                    expect_error(
                        self,
                        lambda: storage.publish_checkpoint({"seq": 7, "root": "bb", "coverage": "complete"}),
                        "CUI-E-303",
                    )
                    self.assertEqual([item["seq"] for item in storage.read_checkpoints()], [7])

                    digest = bytes(range(32))
                    self.assertIsNone(storage.read_root())
                    storage.write_root(digest)
                    self.assertEqual(storage.read_root(), digest)
                    expect_error(self, lambda: storage.write_root(b"short"), "CUI-E-108")

                    blob = storage.put_blob(b"blob payload")
                    self.assertTrue(storage.has_blob(blob.oid))
                    self.assertEqual(storage.get_blob(blob.oid), b"blob payload")
                    self.assertEqual(storage.stat_blob(blob.oid).content_oid, blob.content_oid)
                    self.assertIn(blob.oid, list(storage.iter_oids()))

                    storage.close()
                    storage.open(root, read_only=True)
                    self.assertEqual(list(storage.replay_journal())[-1]["seq"], 3)
                    expect_error(self, lambda: storage.write_root(bytes(32)), "CUI-E-400")
                    expect_error(
                        self,
                        lambda: storage.append_journal({"kind": "signal", "payload": {}}),
                        "CUI-E-400",
                    )
                    storage.close()

    def test_fs_torn_tail_truncate(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as root:
            storage = self._open("fs", root)
            storage.append_journal({"seq": 1, "kind": "signal", "payload": {}})
            storage.append_journal({"seq": 2, "kind": "signal", "payload": {}})
            storage.close()
            journal_path = os.path.join(root, "journal.log")
            valid_offset = os.path.getsize(journal_path)
            with open(journal_path, "ab") as handle:
                handle.write(b"\xde\xad")
            reopened = self._open("fs", root)
            with self.assertRaises(CuiError) as caught:
                list(reopened.replay_journal())
            self.assertEqual(caught.exception.code, "CUI-E-306")
            self.assertEqual(caught.exception.details["valid_offset"], valid_offset)
            self.assertEqual(caught.exception.details["truncated_bytes"], 2)
            reopened.truncate_journal(caught.exception.details["valid_offset"])
            self.assertEqual([item["seq"] for item in reopened.replay_journal()], [1, 2])
            reopened.append_journal({"kind": "signal", "payload": {}})
            self.assertEqual([item["seq"] for item in reopened.replay_journal()], [1, 2, 3])
            reopened.close()

    def test_fs_crc_mismatch_reports_301(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as root:
            storage = self._open("fs", root)
            first = storage.append_journal({"seq": 1, "kind": "signal", "payload": {}})
            storage.append_journal({"seq": 2, "kind": "signal", "payload": {}})
            storage.close()
            journal_path = os.path.join(root, "journal.log")
            with open(journal_path, "r+b") as handle:
                handle.seek(first.offset + 4 + 2)
                value = handle.read(1)
                handle.seek(first.offset + 4 + 2)
                handle.write(bytes([value[0] ^ 0xFF]))
            reopened = self._open("fs", root)
            with self.assertRaises(CuiError) as caught:
                list(reopened.replay_journal())
            self.assertEqual(caught.exception.code, "CUI-E-301")
            self.assertEqual(caught.exception.details["valid_offset"], first.offset)
            reopened.close()

    def test_sqlite_corrupt_database_raises_207(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as root:
            with open(os.path.join(root, "cui.db"), "wb") as handle:
                handle.write(b"this is not a sqlite database")
            storage = SqliteStorage()
            expect_error(self, lambda: storage.open(root), "CUI-E-207")


class TestAdapterTests(unittest.TestCase):
    def test_fixed_clock(self) -> None:
        clock = FixedClock(monotonic_ns=100)
        self.assertEqual(clock.monotonic_ns(), 100)
        clock.wait(250)
        self.assertEqual(clock.monotonic_ns(), 250)
        clock.advance(50)
        self.assertEqual(clock.monotonic_ns(), 300)

    def test_scripted_event_source(self) -> None:
        events = [
            HostEvent(event_id="a", source_seq=1),
            HostEvent(event_id="b", source_seq=2),
            HostEvent(event_id="c", source_seq=3),
        ]
        source = ScriptedEventSource(events)
        self.assertEqual(source.open(after=None)["last_source_seq"], 0)
        self.assertEqual([e.event_id for e in source.replay(from_seq=2)], ["b", "c"])
        self.assertEqual(source.status()["last_source_seq"], 3)
        source.close()
        self.assertEqual(source.status()["state"], "stopped")

    def test_null_governance_and_telemetry(self) -> None:
        governance = NullGovernance()
        self.assertEqual(governance.authorize_rollback({"x": 1}), "ALLOW")
        governance.on_checkpoint({"seq": 1})
        governance.on_degrade("degraded", ["r"])
        self.assertEqual(len(governance.audit), 3)

        telemetry = NullTelemetry()
        telemetry.event("e", {}, trace_id="t")
        telemetry.metric("m", 1.0, {})
        self.assertEqual(telemetry.dropped, {"events": 1, "metrics": 1})
        self.assertEqual(telemetry.healthz()["telemetry_dropped"], 2)


class NativeFallbackTests(unittest.TestCase):
    def test_ten_functions_match_reference_bytes(self) -> None:
        data = b"native equivalence payload"
        stored = pack_header("raw") + data
        path = b"src/a.ts"
        entry = cbor_dumps({"content_oid": "x", "kind": "file", "mode": 420})
        children = [hashlib.sha256(b"a").digest(), hashlib.sha256(b"b").digest()]
        shard_root = hashlib.sha256(b"shard").digest()
        merkle = hashlib.sha256(b"merkle").digest()

        self.assertEqual(native_fallback.sha256_hex(data), HashService().sha256_hex(data))
        self.assertEqual(native_fallback.content_oid(data), HashService().content_oid(data))
        self.assertEqual(native_fallback.object_oid(stored), HashService().object_oid(stored))
        self.assertEqual(native_fallback.h_leaf(path, entry), ref_hashes.h_leaf(path, entry))
        self.assertEqual(
            native_fallback.h_internal(3, 0b101, children, 7, 99),
            ref_hashes.h_internal(3, 0b101, children, 7, 99),
        )
        self.assertEqual(
            native_fallback.h_shard(42, shard_root, 12, 3456, 1),
            ref_hashes.h_shard(42, shard_root, 12, 3456, 1),
        )
        self.assertEqual(
            native_fallback.h_shardnode(4, children[0], children[1]),
            ref_hashes.h_shardnode(4, children[0], children[1]),
        )
        self.assertEqual(
            native_fallback.h_root(2, 1, 1, 1, "sha256", 256, 550000, 734003200, merkle),
            ref_hashes.h_root(2, 1, 1, 1, "sha256", 256, 550000, 734003200, merkle),
        )
        self.assertEqual(
            native_fallback.batch_content_oid([b"x", b"y"]),
            [HashService().content_oid(b"x"), HashService().content_oid(b"y")],
        )
        node = {"t": "leaf", "path": "a", "entry": b"\x01"}
        self.assertEqual(native_fallback.canonical_node_bytes(node), cbor_dumps(node))

    def test_selected_native_module_uses_fallback(self) -> None:
        self.assertFalse(native.IS_NATIVE)
        self.assertTrue(native.native_version().endswith("+fallback"))
        self.assertEqual(native.content_oid(b"x"), native_fallback.content_oid(b"x"))
        self.assertEqual(native.h_leaf(b"p", b"e"), native_fallback.h_leaf(b"p", b"e"))

    def test_cui_native_off_subprocess(self) -> None:
        code = (
            "import cui.native as n;"
            "assert n.native_version().endswith('+fallback');"
            "assert n.content_oid(b'x').startswith('sha256:');"
            "print('ok')"
        )
        env = dict(os.environ)
        env["CUI_NATIVE"] = "off"
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=_MODULE_ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ok", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
