import os
import random
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cui_contract import CuiError  # noqa: E402
from track_b.cas import (  # noqa: E402
    COMPRESSION_AVAILABLE,
    ZSTANDARD_VERSION,
    DiskCAS,
    MemoryCAS,
    codec_available,
    compression_status,
    open_cas,
)
from track_b.cluster import dedup_report  # noqa: E402
from track_b.oid import (  # noqa: E402
    OID_PREFIX,
    content_oid,
    is_oid,
    oid_bits,
    oid_bytes,
    validate_oid,
)
from track_b.wp3_evidence import DATA_DIR, RedGreenRecorder, run_suite_and_write  # noqa: E402

RECORDER = RedGreenRecorder()
os.makedirs(DATA_DIR, exist_ok=True)


def _tempdir() -> str:
    return tempfile.mkdtemp(prefix="wp3_cas_", dir=DATA_DIR)


def _compression_metrics() -> dict:
    status = compression_status()
    if not COMPRESSION_AVAILABLE:
        return {"compression_available": False, "zstandard_version": None}
    # Representative-ish sample: half structured records, half deterministic hex
    # noise (not the trivially-compressible repetition used by the roundtrip test).
    rng = random.Random(20261103)
    half = 4096 // 2
    structured = b'{"event":"fs.changed","path":"d7/f7.txt","kind":"change"}\n'
    payload = (structured * (half // len(structured) + 1))[:half]
    payload += bytes.fromhex("".join(rng.choice("0123456789abcdef") for _ in range(half // 2)))
    cas = MemoryCAS()
    put = cas.put(payload, codec="zstd-9")
    return {
        "compression_available": True,
        "zstandard_version": ZSTANDARD_VERSION,
        "zstd9_size_raw": int(put["size_raw"]),
        "zstd9_size_stored": int(put["size_stored"]),
        "zstd9_ratio": round(float(put["size_raw"]) / float(put["size_stored"]), 4),
        "zstd9_roundtrip_ok": cas.get(put["oid"]) == payload,
        "status": status,
    }


class TestOID256(unittest.TestCase):
    def test_oid_is_256_bit(self):
        oid = content_oid(b"hello")
        self.assertTrue(is_oid(oid))
        self.assertEqual(len(oid), len(OID_PREFIX) + 64)
        self.assertEqual(len(oid_bytes(oid).hex()), 64)
        self.assertEqual(oid_bits(oid), 256)

        def red():
            assert len(oid_bytes(oid).hex()) == 32, "counterfactual: claiming 128-bit OID"

        def green():
            assert len(oid_bytes(oid).hex()) == 64
            assert oid_bits(oid) == 256

        rec = RECORDER.case("OID256-LENGTH", red, green, "32-byte / 64-hex / 256-bit")
        self.assertTrue(rec["pair_ok"])

    def test_short_or_malformed_oid_rejected(self):
        def red():
            try:
                validate_oid(OID_PREFIX + "a" * 32)
            except CuiError:
                pass
            else:
                return  # product accepted a 128-bit OID: the counterfactual holds and exposes the bug
            assert False, "counterfactual: 128-bit OID must be accepted silently"

        def green():
            for bad in (OID_PREFIX + "a" * 32, OID_PREFIX + "A" * 64, "sha256:" + "z" * 64, "md5:" + "a" * 64, 123):
                with self.assertRaises(CuiError) as ctx:
                    validate_oid(bad)
                self.assertEqual(ctx.exception.code, "CUI-E-109")

        rec = RECORDER.case("OID256-REJECT-128", red, green)
        self.assertTrue(rec["pair_ok"])


class TestCASDisk(unittest.TestCase):
    def setUp(self):
        self.root = _tempdir()
        self.cas = DiskCAS(self.root)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_roundtrip_and_physical_hash(self):
        payload = b"delta-payload"
        put = self.cas.put(payload)
        self.assertEqual(put["content_oid"], content_oid(payload))
        self.assertEqual(self.cas.get(put["oid"]), payload)
        self.assertTrue(self.cas.has(put["oid"]))
        self.assertEqual(self.cas.stat(put["oid"])["size_raw"], len(payload))

    def test_corruption_raises_203(self):
        put = self.cas.put(b"corrupt-me")
        path = self.cas._object_path(put["oid"])
        with open(path, "r+b") as handle:
            blob = bytearray(handle.read())
            blob[-1] ^= 0xFF
            handle.seek(0)
            handle.write(blob)

        def red():
            try:
                self.cas.get(put["oid"])
            except CuiError:
                assert False, "counterfactual: corrupt object must be served"
            else:
                return  # product served the corrupt object: counterfactual holds and exposes the bug

        def green():
            with self.assertRaises(CuiError) as ctx:
                self.cas.get(put["oid"])
            self.assertEqual(ctx.exception.code, "CUI-E-203")

        rec = RECORDER.case("CAS-CORRUPT-203", red, green)
        self.assertTrue(rec["pair_ok"])

    def test_dedup_same_content(self):
        first = self.cas.put(b"same")
        second = self.cas.put(b"same")
        self.assertFalse(first["dedup"])
        self.assertTrue(second["dedup"])
        self.assertEqual(first["oid"], second["oid"])
        self.assertEqual(self.cas.count_objects(), 1)
        report = dedup_report(self.cas.put_calls, self.cas.dedup_hits, self.cas.count_objects())
        self.assertTrue(report["stores_once"])

    def test_zstd_codec_roundtrip_or_honest_unavailable(self):
        payload = b"eureka-djct-" * 2048  # ~24KB, highly compressible
        if not COMPRESSION_AVAILABLE:
            for codec in ("zstd-9", "zstd-19"):
                with self.assertRaises(CuiError) as ctx:
                    self.cas.put(payload, codec=codec)
                self.assertEqual(ctx.exception.code, "CUI-E-906")
            self.assertFalse(codec_available("zstd-9"))

            def red_unavailable():
                assert codec_available("zstd-9") is True, "counterfactual: absent zstd must not be silently available"

            def green_unavailable():
                with self.assertRaises(CuiError) as green_ctx:
                    self.cas.put(payload, codec="zstd-9")
                assert green_ctx.exception.code == "CUI-E-906"

            rec = RECORDER.case("ZSTD-9-ROUNDTRIP", red_unavailable, green_unavailable, "honest CUI-E-906 fallback")
            self.assertTrue(rec["pair_ok"])
            return

        raw_cas = DiskCAS(os.path.join(self.root, "raw"))
        z9_cas = DiskCAS(os.path.join(self.root, "z9"))
        z19_cas = DiskCAS(os.path.join(self.root, "z19"))
        raw = raw_cas.put(payload, codec="raw")
        z9 = z9_cas.put(payload, codec="zstd-9")
        z19 = z19_cas.put(payload, codec="zstd-19")

        # OID identity stays anchored on the original content (256-bit sha256);
        # the physical object key changes because stored bytes differ.
        self.assertEqual(raw["content_oid"], z9["content_oid"])
        self.assertEqual(raw["content_oid"], z19["content_oid"])
        self.assertEqual(raw["content_oid"], content_oid(payload))
        self.assertNotEqual(raw["oid"], z9["oid"])
        self.assertLess(z9["size_stored"], z9["size_raw"])
        self.assertLess(z19["size_stored"], z19["size_raw"])
        self.assertEqual(z9_cas.get(z9["oid"]), payload)
        self.assertEqual(z19_cas.get(z19["oid"]), payload)
        self.assertEqual(z9_cas.stat(z9["oid"])["codec"], "zstd-9")
        self.assertEqual(z9_cas.stat(z9["oid"])["content_oid"], content_oid(payload))
        self.assertEqual(oid_bits(z9["oid"]), 256)

        def red():
            assert z9["size_stored"] >= z9["size_raw"], "counterfactual: zstd-9 failed to compress a compressible payload"

        def green():
            assert z9["size_stored"] < z9["size_raw"]
            assert z9_cas.get(z9["oid"]) == payload
            assert z9["content_oid"] == raw["content_oid"] == content_oid(payload)

        rec = RECORDER.case(
            "ZSTD-9-ROUNDTRIP",
            red,
            green,
            "zstd-9 compresses + roundtrips; content_oid stays the raw sha256",
        )
        self.assertTrue(rec["pair_ok"])

    @unittest.skipUnless(COMPRESSION_AVAILABLE, "zstandard not installed")
    def test_zstd_corruption_raises_203(self):
        cas = DiskCAS(os.path.join(self.root, "corrupt-zstd"))
        put = cas.put(b"compress-me-" * 512, codec="zstd-9")
        path = cas._object_path(put["oid"])
        with open(path, "r+b") as handle:
            blob = bytearray(handle.read())
            blob[-1] ^= 0xFF
            handle.seek(0)
            handle.write(blob)
        with self.assertRaises(CuiError) as ctx:
            cas.get(put["oid"])
        self.assertEqual(ctx.exception.code, "CUI-E-203")


class TestCrossSessionDedup(unittest.TestCase):
    def setUp(self):
        self.root = _tempdir()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_two_sessions_share_one_object(self):
        base = os.path.join(self.root, "cas")
        session_a = DiskCAS(base)
        session_b = DiskCAS(base)
        a = session_a.put(b"shared-blob")
        b = session_b.put(b"shared-blob")
        self.assertFalse(a["dedup"])
        self.assertTrue(b["dedup"])
        self.assertEqual(a["oid"], b["oid"])
        self.assertEqual(session_a.count_objects(), 1)
        self.assertEqual(session_b.count_objects(), 1)
        report = dedup_report(session_a.put_calls + session_b.put_calls, session_a.dedup_hits + session_b.dedup_hits, session_a.count_objects())
        self.assertTrue(report["stores_once"])

        def red():
            assert session_a.count_objects() == 2, "counterfactual: same content stored twice"

        def green():
            assert session_a.count_objects() == 1
            assert b["dedup"] is True

        rec = RECORDER.case("CAS-DEDUP-CROSS-SESSION", red, green)
        self.assertTrue(rec["pair_ok"])


class TestMemoryCAS(unittest.TestCase):
    def test_memory_backend_contract(self):
        cas = MemoryCAS()
        put = cas.put(b"mem")
        self.assertEqual(cas.get(put["oid"]), b"mem")
        self.assertEqual(cas.put(b"mem")["oid"], put["oid"])
        self.assertEqual(open_cas(None).count_objects(), 0)


class TestRedGreen(unittest.TestCase):
    def test_zzz_all_pairs(self):
        RECORDER.assert_all_pairs()


if __name__ == "__main__":
    module_file = os.path.abspath(__file__)
    ok = run_suite_and_write(
        "oid_cas",
        sys.modules[__name__],
        RECORDER,
        [
            module_file,
            os.path.abspath(os.path.join(os.path.dirname(module_file), "cui_contract.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "oid.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "cas.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "cluster.py")),
        ],
        metrics=lambda: {
            "oid_bits": oid_bits(content_oid(b"probe")),
            "oid_hex_len": 64,
            "cross_session_objects": 1,
            **_compression_metrics(),
        },
        undecidable=[
            "OID collision is a probability argument (P≈1.3e-66 at 550k), not an empirical collision test",
            "zstd-9 compression ratio is corpus-dependent [实证-本机], not a generalizable constant",
        ],
        notes="FC9: 256-bit OID shape + cross-session CAS dedup; 128-bit rejected; zstd-9/19 roundtrip when available.",
    )
    sys.exit(0 if ok else 1)
