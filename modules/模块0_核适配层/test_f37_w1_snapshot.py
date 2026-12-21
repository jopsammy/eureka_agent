# -*- coding: utf-8 -*-
"""f37 W1 · L6 · Bridge 收口（snapshot / pending / segment degraded）tests.

Covers GROUP_CONTRACT §13 (W1-C11 生产只读面):

(a) ``GET /api/hsg/snapshot`` 纯投影 ``hsg_snapshot_payload``：
    index 有行 → 200（anchors 与 index 行逐字一致）；D2-only → 200 + 来源标记；
    两者皆无 → 503 ``hsg_snapshot_unavailable``；blind>0 空行 → 503
    ``hsg_snapshot_degraded``；确认空 → 200 ``confirmed_empty=true``；
    session_id 透传；relations / coverage 字段齐全（缺符号显式 unavailable）。
(b) ``GET /api/hsg/pending`` 纯投影 ``hsg_pending_payload``：
    有 store → status/rows（≤200）；无 store → 200 available=false；
    ``pending_status`` 缺符号（monkeypatch）→ 200 + state="unavailable"。
(c) segment degraded 修正：index degraded → 503 ``hsg_injection_degraded``；
    未启用 → 503 ``hsg_injection_unavailable``（回归）；200 / 400 语义回归。
(d) 路由登记：``_BP2_NATIVE_ROUTES`` 含两条新路径；``_ROUTES`` 冻结长度不变。

Run (direct, unittest):
    python test_f37_w1_snapshot.py --mode green
    python test_f37_w1_snapshot.py --mode red

Red mode = “红先证” red-before-green proof: every test asserts its *wrong*
expectation, so every test must end in ``AssertionError``.  All tests raising
=> exit 0 (judgement is non-tautological); any test not raising => exit 1.

Official execution goes through the F40 adapter (single test entry):
    python test_reports/_harness/test_entry_adapter.py \\
        --script <abs test path> --script-arg --mode --script-arg green

Boundaries: no dev/live/kernel/bridge/model; no real port/process; fake
objects only; code-level wall (120s) + resource assertion + finally cleanup.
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

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_anchor_index as idx  # noqa: E402

WALL_S = 120.0
RSS_LIMIT_MB = 1024
_STARTED = time.monotonic()
RED = False

# `_ROUTES` 为冻结表（2026-11-19 基线 42 条）；新路由只能进 `_BP2_NATIVE_ROUTES`。
FROZEN_ROUTES_LEN = 42

_ENV_KEYS = (
    "EUREKA_ANCHOR_PENDING",
    "EUREKA_ANCHOR_INDEX_DIR",
    "EUREKA_HSG_LEAF_PROVIDER",
    "EUREKA_ANCHOR_D2",
)

VALID_ROW = {
    "anchor_id": "f37/w1::snapshot",
    "path": "docs/snapshot.md",
    "scope": "unscoped",
    "claim_type": "custom",
    "status": "declared",
    "body_hash": "sha256:" + hashlib.sha256(b"snapshot-body").hexdigest(),
    "content_oid": None,
    "generation": 1,
    "origin": "declared",
    "source_state": "FRESH",
}


# --------------------------------------------------------------------- helpers


def check(green: bool, red: bool, msg: str) -> None:
    """Two-run assertion: green asserts ``green``; red asserts the wrong ``red``."""
    if RED:
        assert red, "RED-PROOF(wrong expectation unexpectedly true): " + msg
        return
    if not green:
        raise AssertionError(msg)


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
    except Exception:  # noqa: BLE001 —— 资源读面缺失时不伪造数值
        return None


class _FakeEngine:
    def __init__(self, confirmed: bool | None) -> None:
        self._confirmed = confirmed

    def is_confirmed_empty(self) -> bool:
        return bool(self._confirmed)


class _SnapD2:
    """D2 观测面最小替身（只提供 snapshot 需要的只读符号）。"""

    def __init__(
        self,
        *,
        rows: list[dict] | None = None,
        blind: int = 0,
        confirmed: bool | None = None,
        relations: list[dict] | None = None,
        has_relation_rows: bool = True,
        has_schema_paths: bool = False,
        schema_paths: dict | None = None,
        pending_status: dict | None = None,
        has_pending_status: bool = False,
    ) -> None:
        self.rows = [] if rows is None else [dict(row) for row in rows]
        self.blind = blind
        self.confirmed = confirmed
        self.relations = list(relations or [])
        self.has_relation_rows = has_relation_rows
        self.has_schema_paths = has_schema_paths
        self.schema_paths = dict(schema_paths or {})
        self._pending_status = pending_status
        self.has_pending_status = has_pending_status
        if has_relation_rows:
            self.relation_rows = self._relation_rows
        if has_schema_paths:
            self.public_schema_paths = self._public_schema_paths
        if has_pending_status:
            self.pending_status = self._pending_status_fn

    def wire_status(self) -> dict:
        return {"wired": True, "disabled": False, "blind": self.blind, "rows": len(self.rows)}

    def candidate_rows(self) -> list[dict]:
        return [dict(row) for row in self.rows]

    def default_engine(self) -> _FakeEngine:
        return _FakeEngine(self.confirmed)

    def _relation_rows(self) -> list[dict]:
        return [dict(row) for row in self.relations]

    def _public_schema_paths(self) -> dict:
        return dict(self.schema_paths)

    def _pending_status_fn(self) -> dict:
        return dict(self._pending_status or {})


class _PendingD2:
    """pending 观测面最小替身（可选择性缺符号）。"""

    def __init__(
        self,
        *,
        status: dict | None = None,
        has_status: bool = True,
        blocking_rows: list[dict] | None = None,
        legacy_rows: list[dict] | None = None,
        has_blocking: bool = True,
        store_dir: str = "",
        disabled: bool = False,
        has_disabled: bool = True,
        has_store_dir: bool = True,
    ) -> None:
        self._status = status
        self._blocking = list(blocking_rows or [])
        self._legacy = list(legacy_rows or [])
        self._store_dir = store_dir
        self._disabled = disabled
        if has_status and status is not None:
            self.pending_status = lambda: dict(self._status)
        if has_blocking:
            self.pending_blocking_rows = lambda: [dict(r) for r in self._blocking]
        if legacy_rows is not None:
            self.pending_rows = lambda: [dict(r) for r in self._legacy]
        if has_disabled:
            self.pending_disabled = lambda: self._disabled
        if has_store_dir:
            self.pending_store_dir = lambda: self._store_dir


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        _clamp()
        self._env_backup = {key: os.environ.get(key) for key in _ENV_KEYS}
        for key in _ENV_KEYS:
            os.environ.pop(key, None)
        self._state_backup = dict(bridge._ANCHOR_INDEX_STATE)
        self._backend_backup = bridge._ANCHOR_INDEX_BACKEND
        self._adapter_backup = bridge._ANCHOR_INDEX_ADAPTER
        self._leaf_backup = bridge._HSG_LEAF_PROVIDER_STATUS
        self._d2_backup = bridge._get_anchor_d2
        self._tmpdirs: list[str] = []
        self._backends: list[object] = []

    def tearDown(self) -> None:
        for key, value in self._env_backup.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        bridge._ANCHOR_INDEX_STATE.clear()
        bridge._ANCHOR_INDEX_STATE.update(self._state_backup)
        bridge._ANCHOR_INDEX_BACKEND = self._backend_backup
        bridge._ANCHOR_INDEX_ADAPTER = self._adapter_backup
        bridge._HSG_LEAF_PROVIDER_STATUS = self._leaf_backup
        bridge._get_anchor_d2 = self._d2_backup
        for backend in self._backends:
            close = getattr(backend, "close", None)
            if callable(close):
                try:
                    close()
                except Exception:  # noqa: BLE001 —— 清理失败不伪装成功
                    pass
        for tmpdir in self._tmpdirs:
            shutil.rmtree(tmpdir, ignore_errors=True)
        rss = _rss_mb()
        if rss is not None and rss > RSS_LIMIT_MB:
            raise AssertionError("resource wall: own RSS %.1fMB > %dMB" % (rss, RSS_LIMIT_MB))

    def _install_disk_index(self, *, row: dict | None = None):
        tmpdir = tempfile.mkdtemp(prefix="f37_w1_l6_")
        self._tmpdirs.append(tmpdir)
        backend = idx.open_index(idx.CACHE_LIMIT_DEFAULT + 1, tmpdir)
        self._backends.append(backend)
        adapter = bridge._install_anchor_index_runtime(backend)
        adapter.upsert(dict(row or VALID_ROW))
        return backend

    def _use_d2(self, module) -> None:
        bridge._get_anchor_d2 = lambda: module


# --------------------------------------------------- (a) snapshot projection


class T01SnapshotIndexSource(_Base):
    def test_200_index_rows_verbatim(self) -> None:
        backend = self._install_disk_index()
        self._use_d2(None)
        status, payload = bridge.hsg_snapshot_payload({"session_id": "ses_snap"})
        expected = backend.rows()
        relations = payload.get("relations") or {}
        coverage = payload.get("coverage") or {}
        status_block = payload.get("status") or {}
        check(
            status == 200
            and payload.get("schema") == "hsg-snapshot/v1"
            and payload.get("source") == "index"
            and payload.get("session_id") == "ses_snap"
            and payload.get("anchors") == expected,
            status == 503 or payload.get("anchors") != expected,
            "index rows must be returned verbatim (200) with schema/source/session_id",
        )
        check(
            payload.get("confirmed_empty") is False
            and status_block.get("total") == 1
            and status_block.get("by_status") == {"declared": 1}
            and status_block.get("by_source_state") == {"FRESH": 1}
            and status_block.get("index_degraded") is False,
            payload.get("confirmed_empty") is True or status_block.get("total") != 1,
            "non-empty snapshot must expose status counts and confirmed_empty=false",
        )
        check(
            relations.get("schema") == "anchor-relation/v2"
            and relations.get("items") == []
            and relations.get("state") == "unavailable",
            relations.get("state") == "captured",
            "missing relation_rows() must be explicit unavailable (never fake 'no relations')",
        )
        check(
            set(("index", "d2", "pending", "leaf", "schema")).issubset(coverage.keys())
            and coverage["pending"].get("state") == "unavailable"
            and coverage["schema"].get("state") == "unavailable"
            and coverage["schema"].get("change_record", "").endswith("change_record.schema.json"),
            "pending" not in coverage or coverage.get("schema", {}).get("state") == "available",
            "coverage must carry index/d2/pending/leaf/schema (unavailable + fixed public paths)",
        )


class T02SnapshotD2Only(_Base):
    def test_200_d2_source_marker_and_relations(self) -> None:
        bridge._install_anchor_index_runtime(None)
        relations = [{"anchor_id": VALID_ROW["anchor_id"], "path": VALID_ROW["path"],
                      "relations": [{"type": "references", "target": "docs/x.md"}]}]
        self._use_d2(_SnapD2(rows=[VALID_ROW], relations=relations,
                             confirmed=False, has_relation_rows=True))
        status, payload = bridge.hsg_snapshot_payload({"session_id": "ses_d2"})
        relation_block = payload.get("relations") or {}
        coverage = payload.get("coverage") or {}
        check(
            status == 200
            and payload.get("source") == "d2"
            and payload.get("anchors") == [VALID_ROW]
            and payload.get("session_id") == "ses_d2",
            status == 503 or payload.get("source") != "d2",
            "D2-only source must return 200 with an explicit source='d2' marker",
        )
        check(
            relation_block.get("state") == "captured"
            and relation_block.get("items") == relations,
            relation_block.get("state") == "none" or relation_block.get("items") != relations,
            "captured relation_rows() must be surfaced verbatim (state=captured)",
        )
        check(
            coverage["d2"].get("available") is True
            and coverage["d2"].get("rows") == 1
            and coverage["index"].get("backend") == "none",
            coverage["d2"].get("available") is not True,
            "coverage must mark the active D2 source and the absent index backend",
        )


class T03SnapshotUnavailable(_Base):
    def test_503_no_index_no_d2(self) -> None:
        bridge._install_anchor_index_runtime(None)
        self._use_d2(None)
        status, payload = bridge.hsg_snapshot_payload({})
        error = payload.get("error") or {}
        check(
            status == 503 and error.get("code") == "hsg_snapshot_unavailable",
            status == 200 or error.get("code") == "hsg_snapshot_degraded",
            "no index and no D2 must fail explicitly with hsg_snapshot_unavailable",
        )


class T04SnapshotBlindDegraded(_Base):
    def test_503_blind_empty(self) -> None:
        bridge._install_anchor_index_runtime(None)
        self._use_d2(_SnapD2(rows=[], blind=2, confirmed=False))
        status, payload = bridge.hsg_snapshot_payload({})
        error = payload.get("error") or {}
        check(
            status == 503 and error.get("code") == "hsg_snapshot_degraded",
            status == 200 or error.get("code") == "hsg_snapshot_unavailable",
            "empty rows with blind>0 must 503 hsg_snapshot_degraded (never fake empty)",
        )


class T05SnapshotConfirmedEmpty(_Base):
    def test_200_confirmed_empty(self) -> None:
        bridge._install_anchor_index_runtime(None)
        self._use_d2(_SnapD2(rows=[], blind=0, confirmed=True))
        status, payload = bridge.hsg_snapshot_payload({})
        check(
            status == 200
            and payload.get("anchors") == []
            and payload.get("confirmed_empty") is True,
            status == 503 or payload.get("confirmed_empty") is not True,
            "D2 confirmed empty must 200 with confirmed_empty=true",
        )


# ---------------------------------------------------- (b) pending projection


class T06PendingWithStore(_Base):
    def test_200_status_and_bounded_rows(self) -> None:
        rows = [{"candidate_id": "c%03d" % i, "state": "pending"} for i in range(300)]
        fake = _PendingD2(
            status={"available": True, "disabled": False, "store_dir": "data/anchor_pending",
                    "total": 300, "blocking": 300},
            blocking_rows=rows,
            store_dir="data/anchor_pending",
            disabled=False,
        )
        self._use_d2(fake)
        status, payload = bridge.hsg_pending_payload({})
        data = payload.get("data") or {}
        check(
            status == 200
            and data.get("available") is True
            and data.get("disabled") is False
            and data.get("store_dir") == "data/anchor_pending"
            and (data.get("status") or {}).get("blocking") == 300,
            status == 503 or data.get("available") is not True,
            "configured store must return 200 with status/disabled/store_dir",
        )
        check(
            len(data.get("rows") or []) == 200
            and (data.get("rows") or [{}])[0].get("candidate_id") == "c000",
            len(data.get("rows") or []) != 200,
            "pending rows must be bounded to 200",
        )


class T07PendingNoStore(_Base):
    def test_200_available_false(self) -> None:
        fake = _PendingD2(
            status={"available": False, "disabled": False, "store_dir": "",
                    "total": 0, "blocking": 0},
            blocking_rows=[],
            store_dir="",
            disabled=False,
        )
        self._use_d2(fake)
        fake.default_pending_dir = lambda: "D:/should_not_appear"
        status, payload = bridge.hsg_pending_payload({})
        data = payload.get("data") or {}
        check(
            status == 200
            and data.get("available") is False
            and data.get("rows") == []
            and data.get("store_dir") == ""
            and (data.get("status") or {}).get("available") is False,
            status == 503 or data.get("available") is not False,
            "unconfigured store must be 200 + available=false (never disguised as default dir)",
        )


class T08PendingStatusMissing(_Base):
    def test_200_state_unavailable(self) -> None:
        fake = _PendingD2(
            status=None, has_status=False, legacy_rows=[],
            has_blocking=False, store_dir="", disabled=False,
            has_disabled=False, has_store_dir=False,
        )
        self._use_d2(fake)
        status, payload = bridge.hsg_pending_payload({})
        data = payload.get("data") or {}
        check(
            status == 200
            and (data.get("status") or {}).get("state") == "unavailable"
            and data.get("rows") == [],
            status == 503 or (data.get("status") or {}).get("state") != "unavailable",
            "missing pending_status symbol must be explicit state='unavailable' (200)",
        )


# ------------------------------------------- (c) segment degraded + regressions


class T09SegmentDegraded(_Base):
    def test_503_degraded(self) -> None:
        backend = self._install_disk_index()
        bridge._ANCHOR_INDEX_STATE["degraded"] = True
        self._use_d2(None)
        status, payload = bridge.hsg_injection_segment_payload({"session_id": "ses_seg"})
        error = payload.get("error") or {}
        check(
            status == 503 and error.get("code") == "hsg_injection_degraded",
            status == 200 or error.get("code") == "hsg_injection_unavailable",
            "degraded index must 503 hsg_injection_degraded (no empty 'complete' segment)",
        )
        _ = backend


class T10SegmentUnavailableRegression(_Base):
    def test_503_unavailable(self) -> None:
        bridge._install_anchor_index_runtime(None)
        status, payload = bridge.hsg_injection_segment_payload({"session_id": "ses_seg"})
        error = payload.get("error") or {}
        check(
            status == 503 and error.get("code") == "hsg_injection_unavailable",
            status == 200 or error.get("code") == "hsg_injection_degraded",
            "no index must keep 503 hsg_injection_unavailable (regression)",
        )


class T11SegmentGreenAnd400(_Base):
    def test_200_and_400(self) -> None:
        self._install_disk_index()
        self._use_d2(_SnapD2(rows=[VALID_ROW], confirmed=False))
        status, payload = bridge.hsg_injection_segment_payload(
            {"session_id": "ses_seg", "max_items": "5"}
        )
        segment = (payload.get("data") or {}).get("segment") or {}
        check(
            status == 200
            and len(segment.get("items") or []) == 1
            and segment["items"][0]["anchor_id"] == VALID_ROW["anchor_id"],
            status == 503 or not segment.get("items"),
            "healthy index must keep 200 with a schema-valid segment (regression)",
        )
        raised = False
        try:
            bridge.hsg_injection_segment_payload({"max_items": "0"})
        except ValueError:
            raised = True
        check(raised, not raised, "max_items out of range must still raise ValueError (→400)")


# ------------------------------------------------------- (d) route registration


class T12RoutesAddOnly(_Base):
    def test_bp2_has_snapshot_and_pending(self) -> None:
        routes = [p.pattern for p, _m, _h in bridge._BridgeHandler._BP2_NATIVE_ROUTES]
        handlers = {
            p.pattern: h for p, _m, h in bridge._BridgeHandler._BP2_NATIVE_ROUTES
        }
        check(
            "^/api/hsg/snapshot$" in routes
            and "^/api/hsg/pending$" in routes
            and handlers.get("^/api/hsg/snapshot$") == "_handle_hsg_snapshot"
            and handlers.get("^/api/hsg/pending$") == "_handle_hsg_pending",
            "^/api/hsg/snapshot$" not in routes or "^/api/hsg/pending$" not in routes,
            "snapshot/pending must be registered in the add-only BP2 route table",
        )
        frozen = [p.pattern for p, _m, _h in bridge._BridgeHandler._ROUTES]
        check(
            len(frozen) == FROZEN_ROUTES_LEN
            and "^/api/hsg/snapshot$" not in frozen
            and "^/api/hsg/pending$" not in frozen,
            len(frozen) != FROZEN_ROUTES_LEN,
            "_ROUTES frozen table length must stay unchanged (add-only red line)",
        )


# ----------------------------------------------------------------------- runner


def _hard_stop() -> None:
    sys.stderr.write("WALL: hard stop after %.0fs\n" % WALL_S)
    sys.stderr.flush()
    os._exit(4)


def _suite() -> unittest.TestSuite:
    loader = unittest.TestLoader()
    tests = [
        T01SnapshotIndexSource,
        T02SnapshotD2Only,
        T03SnapshotUnavailable,
        T04SnapshotBlindDegraded,
        T05SnapshotConfirmedEmpty,
        T06PendingWithStore,
        T07PendingNoStore,
        T08PendingStatusMissing,
        T09SegmentDegraded,
        T10SegmentUnavailableRegression,
        T11SegmentGreenAnd400,
        T12RoutesAddOnly,
    ]
    suite = unittest.TestSuite()
    for case in tests:
        suite.addTests(loader.loadTestsFromTestCase(case))
    return suite


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="f37 W1 L6 snapshot/pending")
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
