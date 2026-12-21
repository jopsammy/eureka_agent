# -*- coding: utf-8 -*-
"""f37 W1 · L1 · D2 Prokaryon ``tool.call``/``tool.result`` pairing (W1-C1) +
default-engine / pending API (W1-C2).

Run (direct, unittest):
    python test_f37_w1_d2_prokaryon_tool.py --mode green
    python test_f37_w1_d2_prokaryon_tool.py --mode red

Red mode = "两跑制" red-before-green proof: every test asserts its *wrong*
expectation, so every test must end in ``AssertionError``.  All tests raising
=> exit 0 (judgement is non-tautological); any test not raising => exit 1.

Official execution goes through the F40 adapter (single test entry):
    python test_reports/_harness/test_entry_adapter.py \
        --script <abs test path> --script-arg --mode --script-arg green

Boundaries: no dev/live/kernel/bridge/model; only temp dirs; code-level wall
(120s) + resource assertion + finally cleanup; real Prokaryon event shapes
(GROUP_CONTRACT §0).
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import time
import traceback
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_anchor_d2 as d2  # noqa: E402

WALL_S = 120.0
RSS_LIMIT_MB = 1024
_STARTED = time.monotonic()
RED = False

SID = "ses_prok_w1"
ANCHOR_BODY = "# T\n\nbody text\n"
ANCHOR_HASH = "sha256:" + hashlib.sha256(ANCHOR_BODY.encode("utf-8")).hexdigest()


# --------------------------------------------------------------------- helpers


def _clamp() -> None:
    """Single-step deadline check (code-level wall companion)."""
    elapsed = time.monotonic() - _STARTED
    if elapsed > WALL_S:
        raise AssertionError("code-level wall exceeded (%.1fs >= %.0fs)" % (elapsed, WALL_S))


def _rss_mb() -> float | None:
    """Best-effort own-process RSS (MB); None when unavailable."""
    try:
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

        counters = _PMC()
        counters.cb = ctypes.sizeof(_PMC)
        handle = ctypes.windll.kernel32.GetCurrentProcess()
        ok = ctypes.windll.psapi.GetProcessMemoryInfo(
            handle, ctypes.byref(counters), counters.cb
        )
        if not ok:
            return None
        return counters.WorkingSetSize / (1024.0 * 1024.0)
    except Exception:  # noqa: BLE001 - resource probe is best-effort
        return None


def _assert_resources() -> None:
    rss = _rss_mb()
    if rss is not None and rss > RSS_LIMIT_MB:
        raise AssertionError("own RSS %.1fMB > %dMB" % (rss, RSS_LIMIT_MB))


def check(green: bool, red: bool, msg: str) -> None:
    """Two-run assertion: green asserts ``green``; red asserts the wrong ``red``."""
    if RED:
        assert red, "RED-PROOF(wrong expectation unexpectedly true): " + msg
        return
    if not green:
        raise AssertionError(msg)


def _tool_call(tool: str = "write", *, path=None, content=None, call_id="call_1",
               arguments=None) -> dict:
    """Real Prokaryon ``tool.call`` shape (GROUP_CONTRACT §0)."""
    if arguments is None:
        arguments = json.dumps({"path": path, "content": content}, ensure_ascii=False)
    return {
        "id": "evt_call_1",
        "type": "tool.call",
        "data": {
            "sessionID": SID,
            "message_id": "msg_1",
            "tool_call_id": call_id,
            "name": tool,
            "arguments": arguments,
        },
    }


def _tool_result(tool: str = "write", *, ok=True, call_id="call_1", error_code=None,
                 seq=None) -> dict:
    """Real Prokaryon ``tool.result`` shape (GROUP_CONTRACT §0)."""
    data = {
        "sessionID": SID,
        "message_id": "msg_1",
        "tool_call_id": call_id,
        "name": tool,
        "ok": ok,
        "content": {"path": "docs/a.md", "bytes": len(ANCHOR_BODY)} if ok else {
            "detail": error_code or "write_failed"
        },
        "error_code": error_code,
    }
    if seq is not None:
        data["seq"] = seq
    return {"id": "evt_result_1", "type": "tool.result", "data": data}


def _anchored_doc() -> str:
    claim = {
        "id": "A-1",
        "subject": {"kind": "document", "id": "docs/a.md"},
        "claim_type": "custom",
        "asserted_status": "declared",
        "asserted_by": {"kind": "agent", "actor": "t"},
        "asserted_at": "2026-11-19T00:00:00Z",
        "generation": 1,
        "supersedes": None,
        "status": "declared",
        "body_hash": ANCHOR_HASH,
        "evidence": [],
        "authority": {"kind": "none", "actor": None, "decided_at": None},
        "valid_until": {"seq": 0},
        "provenance": "declared",
    }
    header = json.dumps(
        {"schema": "anchor-header/v1", "scope": "s1", "claims": [claim]}, indent=2
    )
    return "# T\n\n```anchor-header\n" + header + "\n```\n\n" + ANCHOR_BODY


_SCHEMA_VALIDATOR = None


def _draft_validator():
    """Independent validator built from the draft schema file (contract truth)."""
    global _SCHEMA_VALIDATOR
    if _SCHEMA_VALIDATOR is None:
        import jsonschema

        schema_path = pathlib.Path(d2.DEFAULT_CHANGE_RECORD_SCHEMA)
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        _SCHEMA_VALIDATOR = jsonschema.Draft7Validator(schema)
    return _SCHEMA_VALIDATOR


def _public(change: dict) -> dict:
    return {k: v for k, v in (change or {}).items() if not str(k).startswith("_")}


def _prok() -> dict:
    return d2.wire_status()["prokaryon_tool"]


class _D2Case(unittest.TestCase):
    def setUp(self) -> None:
        _clamp()
        _assert_resources()
        self.tmp = tempfile.mkdtemp(prefix="f37_w1_d2_")
        os.environ["EUREKA_ANCHOR_D2"] = "1"
        os.environ[d2.PROKARYON_TOOL_ENV] = "1"
        os.environ.pop(d2.CHANGE_RECORD_SCHEMA_ENV, None)
        os.environ.pop(d2.PENDING_DIR_ENV, None)
        d2._DRAFT_VALIDATORS.clear()
        d2._PROK_CLOCK = time.monotonic
        d2.reset_default_engine()
        d2.reset_wire()
        d2.reset_counters()
        d2.set_wired(True)

    def tearDown(self) -> None:
        try:
            d2.reset_default_engine()
            d2.reset_wire()
            d2._PROK_CLOCK = time.monotonic
            os.environ.pop(d2.CHANGE_RECORD_SCHEMA_ENV, None)
            os.environ.pop(d2.PENDING_DIR_ENV, None)
            os.environ.pop(d2.PROKARYON_TOOL_ENV, None)
            os.environ.pop("EUREKA_ANCHOR_D2", None)
        finally:
            shutil.rmtree(self.tmp, ignore_errors=True)

    # -- helpers ---------------------------------------------------------
    def observe(self, event: dict):
        return d2.observe_kernel_event(event)

    def raised(self, fn) -> BaseException | None:
        try:
            fn()
        except BaseException as exc:  # noqa: BLE001 - assertion target
            return exc
        return None


# ----------------------------------------------------------------------- tests


class T01FlagOff(_D2Case):
    def test_flag_off_is_unchanged(self) -> None:
        # W1-C8: the tool path is ON by default; only an explicit off disables it.
        os.environ[d2.PROKARYON_TOOL_ENV] = "0"
        call = d2.change_from_kernel_event(_tool_call(path="docs/a.md", content="x"))
        result = d2.change_from_kernel_event(_tool_result(ok=True))
        existing = d2.change_from_kernel_event(
            {"id": "e", "type": "file.written", "data": {"path": "docs/a.md", "content": "hi"}}
        )
        check(
            call is None and result is None and isinstance(existing, dict)
            and existing.get("op") == "add",
            call is not None or result is not None or existing is None,
            "flag off must return None for tool.* and leave file.written intact",
        )
        status = _prok()
        check(
            status["enabled"] is False and status["calls"] == 0 and status["results"] == 0,
            status["enabled"] is True or status["calls"] > 0,
            "flag off must not count tool events",
        )
        # The pre-existing recognized set stays intact when the flag is off.
        legacy_tool = d2.change_from_kernel_event({
            "id": "e2", "type": "session.next.tool.success",
            "data": {"tool": "write", "input": {"filePath": "docs/legacy.md",
                                                "content": "legacy"}},
        })
        check(
            isinstance(legacy_tool, dict) and legacy_tool.get("op") == "add"
            and legacy_tool.get("path") == "docs/legacy.md",
            legacy_tool is None,
            "session.next.tool.success recognition must be unchanged",
        )


class T02GlobalDisable(_D2Case):
    def test_d2_disable_env_still_wins(self) -> None:
        os.environ["EUREKA_ANCHOR_D2"] = "0"
        d2.reset_wire()
        out = self.observe(_tool_call(path="docs/a.md", content="x"))
        out2 = self.observe(_tool_result(ok=True))
        check(
            out is None and out2 is None and _prok()["change_records"] == 0,
            out is not None or out2 is not None,
            "EUREKA_ANCHOR_D2=0 must disable the whole D2 wire",
        )


class T03WriteSuccess(_D2Case):
    def test_write_success_one_schema_valid_record(self) -> None:
        self.observe(_tool_call(path="docs/a.md", content=ANCHOR_BODY, call_id="c1"))
        check(
            _prok()["change_records"] == 0 and _prok()["pending_calls"] == 1,
            _prok()["change_records"] == 1,
            "tool.call alone must not produce a ChangeRecord",
        )
        # (a) record shape, validated against the draft schema file itself
        record = d2.change_from_kernel_event(_tool_result(ok=True, call_id="c1", seq=11))
        _draft_validator().validate(_public(record))
        check(
            record.get("source") == "prokaryon_tool"
            and record.get("version") == "1.1.0"
            and record.get("op") == "add"
            and isinstance(record.get("seq"), int) and record["seq"] == 11
            and isinstance(record.get("ts"), int) and record["ts"] >= 0,
            record.get("source") != "prokaryon_tool" or record.get("seq") != 11,
            "record must be schema-valid prokaryon_tool/1.1.0 with int seq>=0 and ts",
        )
        # (b) end-to-end: the wire applies exactly one record per successful write
        self.observe(_tool_call(path="docs/b.md", content=_anchored_doc(), call_id="c2"))
        applied = self.observe(_tool_result(ok=True, call_id="c2"))
        status = _prok()
        check(
            status["change_records"] == 1 and status["paired"] == 2
            and applied is not None and applied.get("status") == "claimed",
            status["change_records"] == 0 or applied is None,
            "successful write result must yield exactly one applied change",
        )


class T04ModifyBeforeHash(_D2Case):
    def test_modify_carries_index_before_hash(self) -> None:
        self.observe(_tool_call(path="docs/a.md", content=_anchored_doc(), call_id="c1"))
        self.observe(_tool_result(ok=True, call_id="c1"))
        row = d2.default_engine().index.by_path("docs/a.md")
        before = (row or {}).get("body_hash")
        check(
            before == ANCHOR_HASH,
            before != ANCHOR_HASH,
            "first write must index the anchor body_hash",
        )
        self.observe(_tool_call(path="docs/a.md", content=_anchored_doc(), call_id="c2"))
        change = d2.change_from_kernel_event(_tool_result(ok=True, call_id="c2"))
        check(
            isinstance(change, dict) and change.get("op") == "modify"
            and change.get("before_hash") == before,
            change is None or change.get("before_hash") != before,
            "modify must carry before_hash from the index row",
        )
        _draft_validator().validate(_public(change))
        self.observe(_tool_call(path="docs/a.md", content=_anchored_doc(), call_id="c3"))
        self.observe(_tool_result(ok=True, call_id="c3"))
        check(
            _prok()["change_records"] == 2,
            _prok()["change_records"] == 1,
            "add + modify must both be applied",
        )


class T05FailedWrite(_D2Case):
    def test_failed_write_zero_records(self) -> None:
        self.observe(_tool_call(path="docs/a.md", content=ANCHOR_BODY, call_id="c1"))
        out = self.observe(_tool_result(ok=False, call_id="c1", error_code="write_failed"))
        status = _prok()
        check(
            out is None and status["change_records"] == 0 and status["failed_writes"] == 1
            and status["paired"] == 1,
            status["change_records"] == 1 or status["failed_writes"] == 0,
            "failed write must produce zero records and bump failed_writes",
        )


class T06OrphanResult(_D2Case):
    def test_orphan_result_zero_records(self) -> None:
        out = self.observe(_tool_result(ok=True, call_id="never-seen"))
        status = _prok()
        check(
            out is None and status["change_records"] == 0 and status["orphan_results"] == 1
            and status["degraded"] >= 1,
            status["orphan_results"] == 0,
            "unpaired result must be an explicit orphan, never a record",
        )


class T07Replay(_D2Case):
    def test_duplicate_result_is_idempotent(self) -> None:
        self.observe(_tool_call(path="docs/a.md", content=ANCHOR_BODY, call_id="c1"))
        self.observe(_tool_result(ok=True, call_id="c1"))
        out = self.observe(_tool_result(ok=True, call_id="c1"))
        status = _prok()
        check(
            out is None and status["change_records"] == 1 and status["replays"] == 1,
            status["change_records"] == 2,
            "duplicate result must replay-idempotent (no second record)",
        )


class T08UnsupportedDelete(_D2Case):
    def test_delete_rename_degraded_not_absence(self) -> None:
        d2.default_engine().index.upsert({
            "path": "docs/a.md", "anchor_id": "A-1", "body_hash": ANCHOR_HASH,
        })
        self.observe(_tool_call(tool="delete", path="docs/a.md", call_id="d1"))
        self.observe(_tool_result(tool="delete", ok=False, call_id="d1",
                                  error_code="tool_not_allowed"))
        self.observe(_tool_call(tool="rename", path="docs/a.md", call_id="r1"))
        status = _prok()
        kept = d2.default_engine().index.by_path("docs/a.md") is not None
        check(
            status["unsupported_tools"] == 2 and status["change_records"] == 0
            and kept and status["degraded"] >= 2,
            status["unsupported_tools"] == 0 or kept is False,
            "delete/rename must be explicit DEGRADED, never a record or an absence",
        )


class T09ModifyWithoutBeforeHash(_D2Case):
    def test_modify_without_body_hash_fails_closed(self) -> None:
        d2.default_engine().index.upsert({
            "path": "docs/a.md", "anchor_id": "A-1", "body_hash": None,
        })
        self.observe(_tool_call(path="docs/a.md", content=ANCHOR_BODY, call_id="c1"))
        exc = self.raised(lambda: self.observe(_tool_result(ok=True, call_id="c1")))
        status = _prok()
        check(
            exc is not None and getattr(exc, "code", None) == d2.D2_E_BEFORE
            and status["change_records"] == 0,
            status["change_records"] == 1,
            "modify without index body_hash must be D2-E-BEFORE fail-closed",
        )


class T10SchemaUnreadable(_D2Case):
    def test_schema_unreadable_fails_closed(self) -> None:
        os.environ[d2.CHANGE_RECORD_SCHEMA_ENV] = os.path.join(self.tmp, "missing.json")
        d2._DRAFT_VALIDATORS.clear()
        self.observe(_tool_call(path="docs/a.md", content=ANCHOR_BODY, call_id="c1"))
        exc = self.raised(lambda: self.observe(_tool_result(ok=True, call_id="c1")))
        status = _prok()
        check(
            exc is not None and getattr(exc, "code", None) == d2.D2_E_SCHEMA
            and status["change_records"] == 0,
            status["change_records"] == 1,
            "unreadable draft schema must be D2-E-SCHEMA, never a silent skip",
        )


class T11WireStatusBlock(_D2Case):
    def test_wire_status_block_complete_add_only(self) -> None:
        status = d2.wire_status()
        block = status.get("prokaryon_tool")
        required = {
            "enabled", "calls", "results", "paired", "change_records", "failed_writes",
            "orphan_results", "unsupported_tools", "replays", "degraded", "last_error",
        }
        legacy = {"wired", "disabled", "events_seen", "ingested", "failed", "last_error",
                  "reason", "rows", "blind"}
        check(
            isinstance(block, dict) and required <= set(block) and legacy <= set(status)
            and block["enabled"] is True,
            block is None or "paired" not in block,
            "wire_status must carry the complete prokaryon_tool block (add-only)",
        )


class T12PendingApi(_D2Case):
    def test_pending_api_contract(self) -> None:
        default_dir = d2.default_pending_dir()
        check(
            default_dir.endswith(os.path.join("data", "anchor_pending")),
            not default_dir.endswith("anchor_pending"),
            "default pending dir must be module0 data/anchor_pending",
        )
        os.environ[d2.PENDING_DIR_ENV] = self.tmp
        check(
            d2.default_pending_dir() == self.tmp,
            d2.default_pending_dir() != self.tmp,
            "EUREKA_ANCHOR_PENDING_DIR must win",
        )
        os.environ.pop(d2.PENDING_DIR_ENV, None)
        d2.reset_default_engine()
        check(
            d2.pending_available() is False and d2.pending_rows() == [],
            d2.pending_available() is True,
            "unconfigured store must be [] + pending_available() False",
        )
        d2.configure_default_engine(pending_dir=self.tmp)
        check(
            d2.pending_available() is True and d2.pending_rows() == [],
            d2.pending_available() is False,
            "configured empty store must be available with no rows",
        )
        row = d2.pending_row(
            path="docs/a.md", anchor_id="A-1", body_hash=ANCHOR_HASH,
            content_oid=None, claim_type="custom", generation=1, scope="s1",
        )
        d2.default_engine().pending.append(row)
        rows = d2.pending_rows()
        check(
            len(rows) == 1 and rows[0]["state"] == "pending"
            and rows[0]["closure_relevant"] is None,
            len(rows) != 1,
            "pending rows must stay state=pending / closure_relevant=null",
        )


class T13PairingBounds(_D2Case):
    def test_pairing_bounded_and_ttl(self) -> None:
        for index in range(600):
            if index % 100 == 0:
                _clamp()
                _assert_resources()
            self.observe(_tool_call(path="docs/f%d.md" % index, content="x",
                                    call_id="c%d" % index))
        size = _prok()["pending_calls"]
        check(
            size <= d2.PROKARYON_PENDING_MAX,
            size > d2.PROKARYON_PENDING_MAX,
            "pending pairing table must stay bounded (<=512)",
        )
        base = 10.0
        d2._PROK_CLOCK = lambda: base
        d2.reset_prokaryon_tool()
        self.observe(_tool_call(path="docs/old.md", content="x", call_id="old"))
        d2._PROK_CLOCK = lambda: base + d2.PROKARYON_CALL_TTL_S + 5.0
        out = self.observe(_tool_result(ok=True, call_id="old"))
        status = _prok()
        check(
            out is None and status["orphan_results"] == 1 and status["change_records"] == 0,
            status["orphan_results"] == 0,
            "a result after the 300s call TTL must be an explicit orphan",
        )


class T14BytesInternal(_D2Case):
    def test_bytes_key_never_persisted(self) -> None:
        self.observe(_tool_call(path="docs/a.md", content=_anchored_doc(), call_id="c1"))
        change = d2.change_from_kernel_event(_tool_result(ok=True, call_id="c1"))
        check(
            "_bytes" in (change or {}) and "_bytes" not in _public(change),
            "_bytes" not in (change or {}),
            "_bytes must be internal (not part of the validated record)",
        )
        d2.configure_default_engine(pending_dir=self.tmp)
        self.observe(_tool_call(path="docs/a.md", content=_anchored_doc(), call_id="c2"))
        applied = self.observe(_tool_result(ok=True, call_id="c2"))
        index_rows = d2.default_engine().index.rows()
        pending = d2.default_engine().pending
        pending_rows = [dict(row) for row in (pending.records if pending else [])]
        check(
            applied is not None and len(index_rows) == 1
            and all("_bytes" not in row for row in index_rows)
            and all("_bytes" not in row for row in pending_rows),
            all("_bytes" in row for row in index_rows),
            "_bytes must never reach index rows or pending records",
        )


class T15BadArguments(_D2Case):
    def test_unparsable_arguments_degraded_no_record(self) -> None:
        self.observe(_tool_call(call_id="bad", arguments="{not json"))
        status = _prok()
        check(
            status["degraded"] >= 1 and status["change_records"] == 0
            and status["last_error"] is not None,
            status["degraded"] == 0,
            "unparsable write arguments must be explicit DEGRADED, no guessing",
        )
        self.observe(_tool_result(ok=False, call_id="bad",
                                  error_code="tool_bad_arguments"))
        status = _prok()
        check(
            status["failed_writes"] == 1 and status["orphan_results"] == 0,
            status["orphan_results"] == 1,
            "the paired failed result must not be double-counted as an orphan",
        )


# ----------------------------------------------------------------------- runner


def _hard_stop() -> None:
    sys.stderr.write("WALL: hard stop after %.0fs\n" % WALL_S)
    sys.stderr.flush()
    os._exit(4)


def _suite() -> unittest.TestSuite:
    loader = unittest.TestLoader()
    tests = [
        T01FlagOff, T02GlobalDisable, T03WriteSuccess, T04ModifyBeforeHash,
        T05FailedWrite, T06OrphanResult, T07Replay, T08UnsupportedDelete,
        T09ModifyWithoutBeforeHash, T10SchemaUnreadable, T11WireStatusBlock,
        T12PendingApi, T13PairingBounds, T14BytesInternal, T15BadArguments,
    ]
    suite = unittest.TestSuite()
    for case in tests:
        suite.addTests(loader.loadTestsFromTestCase(case))
    return suite


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="f37 W1 L1 D2 prokaryon tool pairing")
    parser.add_argument("--mode", choices=("green", "red"), default="green")
    parser.add_argument("--evidence", default="", help="write a JSON summary here")
    args, _rest = parser.parse_known_args(argv)

    global RED
    RED = args.mode == "red"

    watchdog = threading.Timer(WALL_S, _hard_stop)
    watchdog.daemon = True
    watchdog.start()

    stream = sys.stdout
    runner = unittest.TextTestRunner(stream=stream, verbosity=2)
    result = runner.run(_suite())
    watchdog.cancel()

    problems = list(result.failures) + list(result.errors)
    if RED:
        # Every case must trip an AssertionError (judgement is not tautological).
        ok = (
            result.testsRun > 0
            and len(problems) == result.testsRun
            and all("AssertionError" in tb for _test, tb in problems)
        )
        verdict = "RED_PROOF_OK" if ok else "RED_PROOF_FAILED"
    else:
        ok = result.wasSuccessful()
        verdict = "GREEN_OK" if ok else "GREEN_FAILED"

    summary = {
        "mode": args.mode,
        "verdict": verdict,
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "passed": result.testsRun - len(problems),
        "rss_mb": _rss_mb(),
        "wall_s": round(time.monotonic() - _STARTED, 3),
        "problem_tests": [
            {"test": str(test), "assertion": "AssertionError" in tb}
            for test, tb in problems
        ],
        "red_rule": "every test must raise AssertionError",
    }

    print("\nVERDICT %s (%s, %d tests, %.3fs)" % (
        verdict, args.mode, result.testsRun, summary["wall_s"]))
    if args.evidence:
        path = pathlib.Path(args.evidence)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
        print("EVIDENCE %s" % path)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
