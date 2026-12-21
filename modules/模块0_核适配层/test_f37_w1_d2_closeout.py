# -*- coding: utf-8 -*-
"""f37 W1 · L5 · D2 收口 (W1-C7 / C8 / C9 / C10).

Covers:
  a) public default path: default-on flag -> one schema-valid ChangeRecord
     (validated against the landed public 1.1.0 schema); explicit =0 -> none;
  b) change_record_schema_path() default = public path; env -> missing path
     => D2-E-SCHEMA (fail closed);
  c) pending ack / TTL / master switch: ack-before blocking=1, ack-after
     blocking=0, duplicate ack stays 0, ``until`` expiry re-blocks, TTL expiry
     does NOT unblock (expired=True), missing id/key -> ValueError, no store ->
     ValueError;
  d) total switch EUREKA_ANCHOR_PENDING=0 -> default_pending_dir()=="" and
     pending_status()["disabled"] == True, no store built; restore works;
  e) relations capture from a v2 claim (1 legal edge -> relation_rows() == 1),
     illegal type/target/self-reference and a v1 header carrying relations all
     fail closed as D2-E-SCHEMA; delete removes the captured relation.

Run (direct, unittest):
    python test_f37_w1_d2_closeout.py --mode green
    python test_f37_w1_d2_closeout.py --mode red

Red mode = "两跑制" red-before-green proof: every test asserts its *wrong*
expectation and must end in AssertionError; all tests raising => exit 0.

Official execution goes through the F40 adapter (single test entry).

Boundaries: no dev/live/kernel/bridge/model; temp dirs only; code-level wall
(120s) + resource assertion + finally cleanup; real Prokaryon event shapes
(GROUP_CONTRACT §0); never writes public/.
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

SID = "ses_prok_l5"
ANCHOR_BODY = "# T\n\nbody text\n"
ANCHOR_HASH = "sha256:" + hashlib.sha256(ANCHOR_BODY.encode("utf-8")).hexdigest()
PAST_ISO = "2000-01-01T00:00:00Z"


# --------------------------------------------------------------------- helpers


def _clamp() -> None:
    elapsed = time.monotonic() - _STARTED
    if elapsed > WALL_S:
        raise AssertionError("code-level wall exceeded (%.1fs >= %.0fs)" % (elapsed, WALL_S))


def _rss_mb() -> float | None:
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
        ok = ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        if not ok:
            return None
        return counters.WorkingSetSize / (1024.0 * 1024.0)
    except Exception:  # noqa: BLE001 - best effort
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


def _claim(claim_id: str, *, relations=None) -> dict:
    claim = {
        "id": claim_id,
        "subject": {"kind": "document", "id": "docs/v2.md"},
        "claim_type": "custom",
        "asserted_status": "declared",
        "asserted_by": {"kind": "agent", "actor": "t"},
        "asserted_at": "2026-11-19T00:00:00Z",
        "generation": 1,
        "supersedes": None,
        "status": "declared",
        "body_hash": ANCHOR_HASH,
        "evidence": [],
        "authority": {"kind": "none", "actor": "t", "decided_at": "2026-11-19T00:00:00Z"},
        "valid_until": {"seq": 0},
        "provenance": "declared",
    }
    if relations is not None:
        claim["relations"] = relations
    return claim


def _doc(schema: str = "anchor-header/v1", *, claim_id: str = "A-1",
         relations=None) -> str:
    header = json.dumps(
        {"schema": schema, "scope": "s1", "claims": [_claim(claim_id, relations=relations)]},
        indent=2,
    )
    return "# T\n\n```anchor-header\n" + header + "\n```\n\n" + ANCHOR_BODY


def _public(change: dict) -> dict:
    return {k: v for k, v in (change or {}).items() if not str(k).startswith("_")}


def _public_change_validator():
    import jsonschema

    schema = json.loads(
        pathlib.Path(d2.PUBLIC_CHANGE_RECORD_SCHEMA).read_text(encoding="utf-8")
    )
    return jsonschema.Draft7Validator(schema)


def _prok() -> dict:
    return d2.wire_status()["prokaryon_tool"]


def _raised_code(fn):
    try:
        fn()
    except BaseException as exc:  # noqa: BLE001 - assertion target
        return getattr(exc, "code", type(exc).__name__)
    return None


def _raised_type(fn):
    try:
        fn()
    except BaseException as exc:  # noqa: BLE001 - assertion target
        return exc
    return None


class _Case(unittest.TestCase):
    def setUp(self) -> None:
        _clamp()
        _assert_resources()
        self.tmp = tempfile.mkdtemp(prefix="f37_l5_")
        os.environ["EUREKA_ANCHOR_D2"] = "1"
        os.environ.pop(d2.PROKARYON_TOOL_ENV, None)
        os.environ.pop(d2.CHANGE_RECORD_SCHEMA_ENV, None)
        os.environ.pop(d2.PENDING_DIR_ENV, None)
        os.environ.pop(d2.PENDING_ENV, None)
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
            d2._DRAFT_VALIDATORS.clear()
            d2._PROK_CLOCK = time.monotonic
            for key in (d2.PROKARYON_TOOL_ENV, d2.CHANGE_RECORD_SCHEMA_ENV,
                        d2.PENDING_DIR_ENV, d2.PENDING_ENV):
                os.environ.pop(key, None)
            os.environ.pop("EUREKA_ANCHOR_D2", None)
        finally:
            shutil.rmtree(self.tmp, ignore_errors=True)


# ----------------------------------------------------------------------- tests


class D01DefaultOn(_Case):
    def test_default_on_one_public_valid_record(self) -> None:
        # (a) unset flag => enabled, and a successful write yields exactly one
        # ChangeRecord that validates against the landed public 1.1.0 schema.
        check(d2.prokaryon_tool_enabled() is True, d2.prokaryon_tool_enabled() is False,
              "unset flag must default to enabled (W1-C8)")
        call = d2.change_from_kernel_event(_tool_call(path="docs/a.md", content=ANCHOR_BODY))
        record = d2.change_from_kernel_event(_tool_result(ok=True, seq=7))
        _public_change_validator().validate(_public(record or {}))
        green = (
            call is None
            and isinstance(record, dict)
            and record.get("source") == "prokaryon_tool"
            and record.get("version") == "1.1.0"
            and record.get("op") == "add"
            and record.get("seq") == 7
        )
        check(green, not green, "default-on must emit one public-valid prokaryon_tool record")

        # (a) explicit =0 => the tool path produces nothing.
        os.environ[d2.PROKARYON_TOOL_ENV] = "0"
        d2.reset_prokaryon_tool()
        call_off = d2.change_from_kernel_event(_tool_call(path="docs/b.md", content="x", call_id="c2"))
        result_off = d2.change_from_kernel_event(_tool_result(ok=True, call_id="c2"))
        check(
            d2.prokaryon_tool_enabled() is False and call_off is None and result_off is None,
            d2.prokaryon_tool_enabled() is True or call_off is not None or result_off is not None,
            "explicit 0 must disable the tool path",
        )


class D02SchemaPath(_Case):
    def test_schema_path_default_and_missing(self) -> None:
        # (b) default == public; public_schema_paths is complete.
        default_path = pathlib.Path(d2.change_record_schema_path())
        paths = d2.public_schema_paths()
        green = (
            default_path == pathlib.Path(d2.PUBLIC_CHANGE_RECORD_SCHEMA)
            and paths.get("change_record") == str(d2.PUBLIC_CHANGE_RECORD_SCHEMA)
            and paths.get("header_v1", "").endswith("anchor_header.schema.json")
            and paths.get("header_v2", "").endswith("anchor_header_v2.schema.json")
            and paths.get("relations", "").endswith("anchor_relations.schema.json")
        )
        check(green, not green, "default ChangeRecord schema path must be the public schema")

        # (b) env -> missing path => D2-E-SCHEMA (never a silent skip).
        os.environ[d2.CHANGE_RECORD_SCHEMA_ENV] = os.path.join(self.tmp, "missing.json")
        d2._DRAFT_VALIDATORS.clear()
        d2.change_from_kernel_event(_tool_call(path="docs/a.md", content=ANCHOR_BODY))
        code = _raised_code(lambda: d2.change_from_kernel_event(_tool_result(ok=True)))
        check(code == d2.D2_E_SCHEMA, code != d2.D2_E_SCHEMA,
              "unreadable schema path must be D2-E-SCHEMA")


class D03PendingAck(_Case):
    def test_ack_ttl_and_errors(self) -> None:
        # c) ack before -> blocking 1; ack after -> blocking 0; duplicate ack
        # still 0; ack log observable.
        dir1 = os.path.join(self.tmp, "d1")
        d2.configure_default_engine(pending_dir=dir1)
        row1 = d2.pending_row(
            path="docs/a.md", anchor_id="A-1", body_hash=ANCHOR_HASH,
            content_oid=None, claim_type="custom", generation=1, scope="s1",
        )
        d2.default_engine().pending.append(row1)
        before = d2.pending_blocking_rows()
        d2.ack_pending(candidate_id=row1["candidate_id"], actor="t")
        after = d2.pending_blocking_rows()
        d2.ack_pending(candidate_id=row1["candidate_id"], actor="t", reason="dup")
        dup = d2.pending_blocking_rows()
        ack_rows = d2.pending_ack_rows()
        sub_green = (
            len(before) == 1 and len(after) == 0 and len(dup) == 0 and len(ack_rows) == 2
        )

        # c) until expiry re-blocks (fresh store).
        dir2 = os.path.join(self.tmp, "d2")
        d2.configure_default_engine(pending_dir=dir2)
        row2 = d2.pending_row(
            path="docs/b.md", anchor_id="A-2", body_hash=ANCHOR_HASH,
            content_oid=None, claim_type="custom", generation=1, scope="s1",
        )
        d2.default_engine().pending.append(row2)
        d2.ack_pending(candidate_id=row2["candidate_id"], until=PAST_ISO)
        expired_ack_blocking = d2.pending_blocking_rows()

        # c) hard TTL expiry does NOT unblock; row marked expired=True.
        dir3 = os.path.join(self.tmp, "d3")
        d2.configure_default_engine(pending_dir=dir3)
        row3 = d2.pending_row(
            path="docs/c.md", anchor_id="A-3", body_hash=ANCHOR_HASH,
            content_oid=None, claim_type="custom", generation=1, scope="s1",
        )
        row3["hard_ttl_at"] = PAST_ISO
        d2.default_engine().pending.append(row3)
        ttl_blocking = d2.pending_blocking_rows()

        # c) missing identifiers / unconfigured store -> ValueError.
        no_ids = _raised_type(lambda: d2.ack_pending(actor="t"))
        d2.configure_default_engine()
        no_store = _raised_type(lambda: d2.ack_pending(candidate_id="PC-x"))

        green = (
            sub_green
            and len(expired_ack_blocking) == 1
            and len(ttl_blocking) == 1
            and ttl_blocking[0].get("expired") is True
            and isinstance(no_ids, ValueError)
            and isinstance(no_store, ValueError)
        )
        check(green, not green,
              "pending ack/TTL must be append-only, TTL-sticky, and fail closed")


class D04MasterSwitch(_Case):
    def test_master_switch(self) -> None:
        # d) EUREKA_ANCHOR_PENDING=0 -> default dir "" and no store.
        os.environ[d2.PENDING_ENV] = "0"
        disabled_dir = d2.default_pending_dir()
        d2.configure_default_engine(pending_dir=disabled_dir)
        status = d2.pending_status()
        off_green = (
            disabled_dir == ""
            and d2.pending_available() is False
            and status.get("disabled") is True
        )
        # d) restore -> default dir and store work again.
        os.environ.pop(d2.PENDING_ENV, None)
        restored_dir = d2.default_pending_dir()
        d2.configure_default_engine(pending_dir=self.tmp)
        on_green = (
            restored_dir.endswith(os.path.join("data", "anchor_pending"))
            and d2.pending_available() is True
            and d2.pending_status().get("disabled") is False
        )
        green = off_green and on_green
        check(green, not green, "master switch must disable pending write surface, then restore")


class D05Relations(_Case):
    def test_relations_capture_and_delete(self) -> None:
        # e) a v2 claim with 1 legal relation is captured exactly once.
        engine = d2.AnchorD2()
        doc = _doc("anchor-header/v2", claim_id="A-2",
                   relations=[{"type": "refines", "target": "A-9"}])
        result = engine.extract(doc.encode("utf-8"), "docs/v2.md")
        rows = engine.relation_rows()
        green = (
            result.status == d2.STATUS_CLAIMED
            and len(result.relations) == 1
            and len(rows) == 1
            and rows[0]["anchor_id"] == "A-2"
            and rows[0]["path"] == "docs/v2.md"
            and rows[0]["relations"][0]["type"] == "refines"
            and rows[0]["relations"][0]["target"] == "A-9"
        )
        check(green, not green, "v2 claim relation must be captured with exact fields")

        # e) delete removes the captured relation.
        engine.apply_change({
            "op": "delete", "path": "docs/v2.md", "before_hash": result.body_hash,
        })
        after = engine.relation_rows()
        check(len(after) == 0, len(after) != 0, "delete must drop captured relations")


class D06RelationsRejection(_Case):
    def test_invalid_relations_fail_closed(self) -> None:
        bad_type = _doc("anchor-header/v2", claim_id="A-3",
                        relations=[{"type": "part_of", "target": "A-9"}])
        bad_target = _doc("anchor-header/v2", claim_id="A-4",
                          relations=[{"type": "refines", "target": "docs/a.md"}])
        self_ref = _doc("anchor-header/v2", claim_id="A-5",
                        relations=[{"type": "refines", "target": "A-5"}])
        v1_relations = _doc("anchor-header/v1", claim_id="A-6",
                            relations=[{"type": "refines", "target": "A-9"}])
        codes = [
            _raised_code(lambda: d2.extract_from_bytes(d.encode("utf-8"), "docs/x.md"))
            for d in (bad_type, bad_target, self_ref, v1_relations)
        ]
        green = all(code == d2.D2_E_SCHEMA for code in codes)
        check(green, not green,
              "illegal type/target/self-reference/v1 relations must all be D2-E-SCHEMA")


# ----------------------------------------------------------------------- runner


def _hard_stop() -> None:
    sys.stderr.write("WALL: hard stop after %.0fs\n" % WALL_S)
    sys.stderr.flush()
    os._exit(4)


def _suite() -> unittest.TestSuite:
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for case in (D01DefaultOn, D02SchemaPath, D03PendingAck, D04MasterSwitch,
                 D05Relations, D06RelationsRejection):
        suite.addTests(loader.loadTestsFromTestCase(case))
    return suite


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="f37 W1 L5 D2 closeout")
    parser.add_argument("--mode", choices=("green", "red"), default="green")
    parser.add_argument("--evidence", default="", help="write a JSON summary here")
    args, _rest = parser.parse_known_args(argv)

    global RED
    RED = args.mode == "red"

    watchdog = threading.Timer(WALL_S, _hard_stop)
    watchdog.daemon = True
    watchdog.start()

    runner = unittest.TextTestRunner(stream=sys.stdout, verbosity=2)
    result = runner.run(_suite())
    watchdog.cancel()

    problems = list(result.failures) + list(result.errors)
    if RED:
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
