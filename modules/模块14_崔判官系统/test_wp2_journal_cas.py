"""WP2 Track A tests: journal frames / torn-tail recovery / CAS / event ingest."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cui_contract import CuiError  # noqa: E402
from track_a.cas import Cas  # noqa: E402
from track_a.crc32c import crc32c  # noqa: E402
from track_a.events import EventIngest, classify_coverage  # noqa: E402
from track_a.evidence import RedGreenRecorder, now_iso, selfcheck, write_evidence  # noqa: E402
from track_a.journal import Journal, decode_frames, encode_frame  # noqa: E402

REC = RedGreenRecorder()
DATA: dict[str, object] = {"tempdirs": [], "metrics": {}}


def _intent(signal_id: str, seq: int) -> dict:
    return {
        "v": "cui.trackA/1.0.0",
        "signal_id": signal_id,
        "kind": "intent",
        "source": "sse",
        "source_seq": seq,
        "session_id": "ses_wp2",
        "action_id": f"call_{seq}",
        "ts": "2026-11-03T12:00:00Z",
        "payload": {"tool": "write", "input_digest": f"sha256:{seq:064x}"},
    }


def _settle(signal_id: str, seq: int) -> dict:
    return {
        "v": "cui.trackA/1.0.0",
        "signal_id": signal_id,
        "kind": "settle",
        "source": "sse",
        "source_seq": seq,
        "session_id": "ses_wp2",
        "action_id": f"call_{seq - 1}",
        "ts": "2026-11-03T12:00:01Z",
        "payload": {"status": "ok", "exit_code": 0, "fs_events": [{"path": "a.txt", "op": "change"}]},
    }


class JournalCasTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        DATA["tempdirs"].append(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_crc32c_vector(self) -> None:
        def red() -> None:
            assert crc32c(b"123456789") != 0xE3069283, "counterfactual: vector must differ"

        def green() -> None:
            assert crc32c(b"123456789") == 0xE3069283

        REC.case("crc32c_castagnoli_vector", red, green, "Ref vector 123456789 = 0xE3069283")
        green()

    def test_frame_roundtrip(self) -> None:
        records = [{"seq": 1, "kind": "intent"}, {"seq": 2, "kind": "settle"}]
        data = b"".join(encode_frame(__import__("json").dumps(r).encode()) for r in records)
        parsed, offset, torn = decode_frames(data)
        self.assertFalse(torn)
        self.assertEqual(offset, len(data))
        self.assertEqual([r["seq"] for r in parsed], [1, 2])

    def test_torn_tail_recovery(self) -> None:
        path = os.path.join(self._tmp.name, "journal.jsonl")
        j = Journal(path)
        j.open()
        j.append(_intent("sig-1", 1), sync=True)
        j.append(_intent("sig-2", 2), sync=True)
        j.close()
        with open(path, "ab") as f:
            f.write(b"\x40\x00\x00\x00broken-half-frame")

        j2 = Journal(path)
        recovery = j2.open()
        self.assertTrue(recovery.torn)
        self.assertEqual(recovery.code, "CUI-E-306")
        self.assertEqual(len(j2.records), 2)
        self.assertEqual(os.path.getsize(path), recovery.valid_offset)
        j2.close()

        def red() -> None:
            assert not recovery.torn, "counterfactual: torn tail must be reported"

        def green() -> None:
            assert recovery.torn and recovery.code == "CUI-E-306" and len(j2.records) == 2

        REC.case("journal_torn_tail_truncated", red, green, "valid prefix preserved, CUI-E-306")
        green()

    def test_cas_dedup_and_mismatch(self) -> None:
        cas = Cas(os.path.join(self._tmp.name, "blobs"))
        oid1 = cas.put_bytes(b"hello track A")
        oid2 = cas.put_bytes(b"hello track A")
        self.assertEqual(oid1, oid2)
        self.assertEqual(cas.get_bytes(oid1), b"hello track A")

        path = cas.blob_path(oid1)
        with open(path, "wb") as f:
            f.write(b"corrupted")

        def red() -> None:
            try:
                cas.get_bytes(oid1)
                ok = True
            except CuiError:
                ok = False
            assert ok, "counterfactual: corrupted blob must be readable"

        def green() -> None:
            try:
                cas.get_bytes(oid1)
            except CuiError as exc:
                assert exc.code == "CUI-E-203"
                return
            assert False, "corrupted blob must raise CUI-E-203"

        REC.case("cas_oid_mismatch_rejected", red, green, "existing blob hash mismatch -> CUI-E-203")
        green()

    def test_event_ingest_dedup_and_watermark(self) -> None:
        path = os.path.join(self._tmp.name, "journal.jsonl")
        j = Journal(path)
        j.open()
        ingest = EventIngest(j, self._tmp.name)
        first = ingest.ingest(_intent("sig-1", 1), sync=True)
        second = ingest.ingest(_intent("sig-1", 1), sync=True)
        self.assertTrue(first["accepted"])
        self.assertFalse(first["dedup"])
        self.assertTrue(second["dedup"])
        self.assertEqual(first["q_event"], 1)
        self.assertEqual(len(j.records), 1)

        regression = ingest.ingest(_intent("sig-x", 0), sync=True)
        self.assertEqual(regression["code"], "CUI-E-307")
        self.assertEqual(len(j.records), 1)

        def red() -> None:
            assert len(j.records) == 2, "counterfactual: duplicate must have been appended"

        def green() -> None:
            assert len(j.records) == 1 and second["dedup"] and regression["code"] == "CUI-E-307"

        REC.case("ingest_dedup_and_watermark_regression", red, green, "signal_id dedup + CUI-E-307")
        j.close()

    def test_event_fidelity_small_corpus(self) -> None:
        path = os.path.join(self._tmp.name, "journal.jsonl")
        j = Journal(path)
        j.open()
        ingest = EventIngest(j, self._tmp.name)
        unique = 100
        duplicates = 20
        for i in range(unique):
            ingest.ingest(_intent(f"sig-{i}", i + 1), sync=False)
        for i in range(duplicates):
            ingest.ingest(_intent(f"sig-{i}", i + 1), sync=False)
        j.flush(force=True)
        stored = [r for r in j.records if r.get("kind") == "intent"]
        fidelity = len(stored) / float(unique)
        DATA["fidelity"] = {
            "unique_signals": unique,
            "duplicate_signals": duplicates,
            "stored_intent_records": len(stored),
            "fidelity": fidelity,
            "q_event": j.q_event(),
        }
        self.assertEqual(len(stored), unique)
        self.assertEqual(fidelity, 1.0)
        self.assertEqual(j.q_event(), unique)

        def red() -> None:
            assert len(stored) == unique + duplicates, "counterfactual: duplicates must be stored"

        def green() -> None:
            assert len(stored) == unique and fidelity == 1.0 and j.q_event() == unique

        REC.case("event_fidelity_small_corpus", red, green, "100 unique signals stored once (dedup of 20 duplicates)")
        j.close()

    def test_intent_settle_ingest(self) -> None:
        path = os.path.join(self._tmp.name, "journal.jsonl")
        j = Journal(path)
        j.open()
        ingest = EventIngest(j, self._tmp.name)
        first = ingest.ingest(_intent("sig-1", 1), sync=True)
        second = ingest.ingest(_settle("sig-2", 2), sync=True)
        self.assertTrue(first["accepted"])
        self.assertTrue(second["accepted"])
        self.assertEqual(second["q_event"], 2)
        kinds = [r.get("kind") for r in j.records]
        self.assertEqual(kinds, ["intent", "settle"])
        j.close()

    def test_observed_scope_rejected(self) -> None:
        path = os.path.join(self._tmp.name, "journal.jsonl")
        j = Journal(path)
        j.open()
        ingest = EventIngest(j, self._tmp.name)
        result = ingest.ingest(
            {
                "kind": "observed",
                "source": "watcher",
                "source_seq": 7,
                "session_id": None,
                "action_id": None,
                "ts": "2026-11-03T12:00:07Z",
                "payload": {"path": "node_modules/pkg/a.js", "op": "change", "hash": "x", "watcher_coverage": "full"},
                "signal_id": "obs-excluded",
            },
            sync=True,
        )
        self.assertFalse(result["accepted"])
        self.assertEqual(result["code"], "CUI-E-403")
        self.assertTrue(any(r.get("kind") == "error" for r in j.records))
        j.close()

    def test_classify_coverage(self) -> None:
        self.assertEqual(classify_coverage(5, 5, 5, 5, set(), set()), "complete")
        self.assertEqual(classify_coverage(5, 5, 5, 5, set(), set(), bash_present=True), "partial")
        self.assertEqual(classify_coverage(5, 5, 5, 5, {"a"}, {"a"}, scope_breach=True), "undecidable")


def tearDownModule() -> None:
    if DATA.get("_written"):
        return
    DATA["_written"] = True
    tempdirs = list(DATA.get("tempdirs", []))
    payload = {
        "suite": "wp2_journal_cas",
        "generated_at": now_iso(),
        "pid": os.getpid(),
        "tests": {
            "crc32c_vector": "0xE3069283",
            "frame_format": "u32_le(len) || payload || u32_le(crc32c)",
            "torn_recovery_code": "CUI-E-306",
            "cas_split": "tmp -> fsync -> rename -> dir fsync",
            "dedup_key": "signal_id",
        },
        "redgreen": REC.records,
        "redgreen_summary": REC.summary(),
        "event_fidelity": DATA.get("fidelity"),
        "selfcheck": selfcheck(
            paths=[
                os.path.abspath(__file__),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "track_a", "journal.py"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "track_a", "cas.py"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "track_a", "crc32c.py"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "track_a", "events.py"),
            ],
            tempdir=tempfile.gettempdir(),
            extra={"tempdirs_seen": len(tempdirs), "tempdirs_cleaned": True},
        ),
    }
    write_evidence("wp2_journal_cas", payload)


if __name__ == "__main__":
    unittest.main()
