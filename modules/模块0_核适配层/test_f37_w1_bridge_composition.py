# -*- coding: utf-8 -*-
"""f37 W1 · L3 · Bridge composition (50 号叶) tests.

Covers the GROUP_CONTRACT §4 + §6 implementation surface:

(a) ``error_status`` upstream-501 fallback + add-only ``error.status`` /
    ``error.retryable`` payload fields;
(b) pending activation / ``EUREKA_ANCHOR_PENDING=0`` off (fake D2 module);
(c) persistent index enabled → D2 adapter upsert, plus ``IDX-E-BUSY``
    degradation that never raises into the governance consumer;
(d) ``/api/hsg/injection/segment`` projection three states
    (200 available / 503 unavailable / 400 out of range);
(e) HSG leaf-provider composition and missing-factory degradation.

Run (direct, unittest):
    python test_f37_w1_bridge_composition.py --mode green
    python test_f37_w1_bridge_composition.py --mode red

Red mode = “红先证” red-before-green proof: every test asserts its *wrong*
expectation, so every test must end in ``AssertionError``.  All tests raising
=> exit 0 (judgement is non-tautological); any test not raising => exit 1.

Official execution goes through the F40 adapter (single test entry):
    python test_reports/_harness/test_entry_adapter.py \\
        --script <abs test path> --script-arg --mode --script-arg green

Boundaries: no dev/live/kernel/bridge/model; no real port/process; fake
objects only (does not require L1/L4 symbols); code-level wall (120s) +
resource assertion + finally cleanup.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import pathlib
import sys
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

_ENV_KEYS = (
    "EUREKA_ANCHOR_PENDING",
    "EUREKA_ANCHOR_INDEX_DIR",
    "EUREKA_ANCHOR_INDEX_N_HINT",
    "EUREKA_HSG_LEAF_PROVIDER",
    "EUREKA_ANCHOR_D2",
)

VALID_ROW = {
    "anchor_id": "f37/w1::bridge",
    "path": "docs/bridge.md",
    "scope": "unscoped",
    "claim_type": "custom",
    "status": "declared",
    "body_hash": "sha256:" + hashlib.sha256(b"bridge-body").hexdigest(),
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


class _Err(Exception):
    def __init__(self, message: str, *, code: str | None = None,
                 http_status: int | None = None) -> None:
        super().__init__(message)
        if code is not None:
            self.code = code
            self.error_code = code
        if http_status is not None:
            self.http_status = http_status


class _FakeD2:
    """Minimal L1-shaped module (only the frozen W1-C2 surface)."""

    def __init__(self, *, pending: str | None = "/tmp/fake_anchor_pending",
                 disabled: bool = False, has_api: bool = True) -> None:
        self._pending = pending
        self._disabled = disabled
        self._has_api = has_api
        self.calls: list[dict] = []

    def wire_status(self) -> dict:
        return {"wired": True, "disabled": self._disabled}

    def default_pending_dir(self) -> str:
        if self._pending is None:
            raise RuntimeError("no pending dir")
        return self._pending

    def configure_default_engine(self, *, pending_dir=None, root=None, index=None) -> None:
        if not self._has_api:
            raise AttributeError("configure_default_engine")
        self.calls.append({"pending_dir": pending_dir, "index": index})


class _LegacyD2(_FakeD2):
    """Pre-W1 engine API: no `index=` keyword (TypeError fallback path)."""

    def configure_default_engine(self, *, pending_dir=None):  # noqa: D401
        self.calls.append({"pending_dir": pending_dir, "index": None})


class _FakeBackend:
    """AnchorRecord-shaped backend double (no disk)."""

    def __init__(self) -> None:
        self.written: list[dict] = []
        self.deleted: list[str] = []
        self.fail: BaseException | None = None

    def upsert(self, row: dict, *, validate: bool = True) -> None:
        if self.fail is not None:
            raise self.fail
        self.written.append(dict(row))

    def delete(self, anchor_id: str) -> bool:
        if self.fail is not None:
            raise self.fail
        self.deleted.append(str(anchor_id))
        return True

    def get_path(self, path: str):
        for row in self.written:
            if row.get("path") == path:
                return dict(row)
        return None


class _FakeSignal:
    def __init__(self, *, factory=None) -> None:
        self.calls: list[dict] = []
        if factory is not None:
            self.make_d2_leaf_provider = factory

    def configure(self, **kwargs) -> None:
        self.calls.append(dict(kwargs))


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
        rss = _rss_mb()
        if rss is not None and rss > RSS_LIMIT_MB:
            raise AssertionError("resource wall: own RSS %.1fMB > %dMB" % (rss, RSS_LIMIT_MB))


# ------------------------------------------------------------------- (a) 501


class T01ErrorStatus501(_Base):
    def test_upstream_501_fallback_and_payload(self) -> None:
        exc = _Err("capability missing at the kernel", http_status=501)
        check(
            bridge.error_status(exc) == 501,
            bridge.error_status(exc) == 502,
            "upstream http_status=501 must map to 501 (not the generic 502 branch)",
        )
        payload = bridge._error_payload(exc)["error"]
        check(
            payload.get("status") == 501 and payload.get("retryable") is False,
            payload.get("status") == 200 or payload.get("retryable") is True,
            "501 payload must carry status=501 and retryable=False",
        )

        legacy = _Err("legacy code", code="EUREKA_CAPABILITY_MISSING")
        check(
            bridge.error_status(legacy) == 501 and bridge._error_payload(legacy)["error"].get("code")
            == "EUREKA_CAPABILITY_MISSING",
            bridge.error_status(legacy) == 400,
            "existing error_code branch must be preserved",
        )

        gateway = _Err("bad gateway", http_status=502)
        p502 = bridge._error_payload(gateway)["error"]
        check(
            p502.get("status") == 502 and p502.get("retryable") is True,
            p502.get("retryable") is False,
            "502 must be marked retryable",
        )

        timeout = _Err("gateway timeout", http_status=504)
        p504 = bridge._error_payload(timeout)["error"]
        check(
            p504.get("status") == 504 and p504.get("retryable") is True,
            p504.get("retryable") is False,
            "504 must be marked retryable",
        )

        plain = bridge._error_payload(_Err("no status"))["error"]
        check(
            "status" not in plain and "retryable" not in plain,
            "status" in plain or "retryable" in plain,
            "add-only fields must stay absent when the exception has no http_status",
        )


# ------------------------------------------------------- (b) pending activation


class T02PendingActivation(_Base):
    def test_pending_on_by_default(self) -> None:
        fake = _FakeD2(pending="/tmp/fake_anchor_pending")
        result = bridge._compose_anchor_runtime(module=fake)
        check(
            result["pending"] is True
            and len(fake.calls) == 1
            and fake.calls[0]["pending_dir"] == "/tmp/fake_anchor_pending",
            result["pending"] is False or not fake.calls,
            "pending must be activated by default via default_pending_dir()",
        )

    def test_pending_disabled_by_env(self) -> None:
        os.environ["EUREKA_ANCHOR_PENDING"] = "0"
        fake = _FakeD2()
        result = bridge._compose_anchor_runtime(module=fake)
        check(
            result["pending"] is False
            and fake.calls
            and fake.calls[0]["pending_dir"] is None,
            result["pending"] is True or fake.calls[0]["pending_dir"] is not None,
            "EUREKA_ANCHOR_PENDING=0 must keep pending=None",
        )

    def test_legacy_engine_signature_falls_back_to_pending(self) -> None:
        os.environ["EUREKA_ANCHOR_INDEX_DIR"] = "fake-index-dir"
        os.environ["EUREKA_ANCHOR_PENDING"] = "1"
        legacy = _LegacyD2()
        result = bridge._compose_anchor_runtime(
            module=legacy, index_opener=lambda _d: _FakeBackend()
        )
        check(
            result["configured"] is True and result["pending"] is True
            and legacy.calls and legacy.calls[-1]["pending_dir"] is not None,
            result["configured"] is False or not legacy.calls,
            "legacy engine signature must still activate pending (index degraded)",
        )
        check(
            bridge.anchor_index_status()["degraded"] is True,
            bridge.anchor_index_status()["degraded"] is False,
            "unsupported index= kwarg must be reported as degraded, not silently dropped",
        )

    def test_missing_engine_api_keeps_legacy(self) -> None:
        # object() has no configure_default_engine attribute at all
        result = bridge._compose_anchor_runtime(module=object())
        check(
            result["skipped"] == "engine_api_missing" and result["configured"] is False,
            result["skipped"] == "configured",
            "missing configure_default_engine must skip without raising",
        )
        # disabled D2 stays untouched
        disabled = _FakeD2(disabled=True)
        result2 = bridge._compose_anchor_runtime(module=disabled)
        check(
            result2["skipped"] == "d2_disabled" and not disabled.calls,
            result2["skipped"] == "configured" or bool(disabled.calls),
            "EUREKA_ANCHOR_D2=0 (wire_status.disabled) must skip composition",
        )


# ---------------------------------------------- (c) persistent index + BUSY


class T03PersistentIndex(_Base):
    def test_enabled_upsert_degraded_on_busy(self) -> None:
        os.environ["EUREKA_ANCHOR_INDEX_DIR"] = "fake-index-dir"
        os.environ["EUREKA_ANCHOR_PENDING"] = "0"
        backend = _FakeBackend()
        fake = _FakeD2()
        result = bridge._compose_anchor_runtime(
            module=fake, index_opener=lambda _d: backend
        )
        adapter = bridge._ANCHOR_INDEX_ADAPTER
        check(
            result["index"] is True and adapter is not None
            and fake.calls and fake.calls[0]["index"] is adapter,
            result["index"] is False or adapter is None,
            "enabled index must be injected via configure_default_engine(index=…)",
        )
        check(
            bridge.anchor_index_status()["enabled"] is True
            and bridge.anchor_index_status()["degraded"] is False,
            bridge.anchor_index_status()["degraded"] is True,
            "fresh index must report enabled and not degraded",
        )
        adapter.upsert(dict(VALID_ROW, _d2_status="claimed"))
        written = backend.written[-1] if backend.written else {}
        check(
            written.get("anchor_id") == VALID_ROW["anchor_id"]
            and "_d2_status" not in written,
            "_d2_status" in written,
            "adapter must project the D2 row onto the frozen AnchorRecord fields",
        )
        check(
            adapter.watermark()["q_write"] >= 1,
            adapter.watermark()["q_write"] == 0,
            "adapter watermark must count successful writes (formatter input)",
        )

        backend.fail = _Err("another writer holds the index", code="IDX-E-BUSY")
        raised = False
        try:
            adapter.upsert(dict(VALID_ROW, body_hash="sha256:" + "b" * 64))
        except Exception:  # noqa: BLE001
            raised = True
        status = bridge.anchor_index_status()
        check(
            raised is False and status["degraded"] is True
            and "IDX-E-BUSY" in str(status["last_error"] or ""),
            raised is True or status["degraded"] is False,
            "IDX-E-BUSY must degrade observability without raising into the consumer",
        )

    def test_open_failure_falls_back_to_memory(self) -> None:
        os.environ["EUREKA_ANCHOR_INDEX_DIR"] = "fake-index-dir"
        os.environ["EUREKA_ANCHOR_PENDING"] = "0"
        fake = _FakeD2()

        def _boom(_dir):
            raise _Err("shard open failed", code="IDX-E-SHARD")

        result = bridge._compose_anchor_runtime(module=fake, index_opener=_boom)
        check(
            result["index"] is False
            and fake.calls
            and fake.calls[0]["index"] is None
            and bridge.anchor_index_status()["degraded"] is True,
            result["index"] is True or not bridge.anchor_index_status()["degraded"],
            "index open failure must degrade and keep the in-memory path",
        )

    def test_index_disabled_keeps_legacy(self) -> None:
        fake = _FakeD2()
        result = bridge._compose_anchor_runtime(module=fake, index_opener=lambda _d: _FakeBackend())
        check(
            result["index"] is False and fake.calls and fake.calls[0]["index"] is None
            and bridge._ANCHOR_INDEX_BACKEND is None,
            result["index"] is True,
            "unset EUREKA_ANCHOR_INDEX_DIR must not enable the persistent index",
        )

    def test_mirror_is_idempotent_when_engine_uses_adapter(self) -> None:
        backend = _FakeBackend()
        adapter = bridge._install_anchor_index_runtime(backend)

        class _Engine:
            index = adapter

        class _Module:
            def default_engine(self):
                return _Engine()

            def candidate_rows(self):
                return [dict(VALID_ROW)]

        module = _Module()
        bridge._mirror_anchor_row(module, {"anchor_id": VALID_ROW["anchor_id"]})
        first = len(backend.written)
        check(
            first == 0,
            first == 1,
            "engine already writes through the adapter; the post-hook must not double-write",
        )

        class _Module2(_Module):
            class _E2:
                index = object()

            def default_engine(self):
                return self._E2()

        bridge._mirror_anchor_row(_Module2(), {"anchor_id": VALID_ROW["anchor_id"]})
        check(
            len(backend.written) == 1,
            len(backend.written) == 0,
            "foreign engine index must be mirrored exactly once after observation",
        )


# ------------------------------------------- (d) segment projection 3 states


class T04SegmentEndpoint(_Base):
    def _install_memory_index(self) -> None:
        backend = idx.MemoryIndex()
        adapter = bridge._install_anchor_index_runtime(backend)
        adapter.upsert(dict(VALID_ROW))

    def test_200_with_index(self) -> None:
        self._install_memory_index()
        orig = bridge._get_anchor_d2
        bridge._get_anchor_d2 = lambda: type(
            "_D2", (), {"candidate_rows": staticmethod(lambda: [dict(VALID_ROW)])}
        )()
        try:
            _clamp()
            status, payload = bridge.hsg_injection_segment_payload(
                {"session_id": "ses_w1", "max_items": "5"}
            )
        finally:
            bridge._get_anchor_d2 = orig
        segment = payload.get("data", {}).get("segment", {})
        check(
            status == 200
            and payload["data"]["session_id"] == "ses_w1"
            and len(segment.get("items", [])) == 1
            and segment["items"][0]["anchor_id"] == VALID_ROW["anchor_id"],
            status == 503 or not segment.get("items"),
            "available index must return a schema-valid non-empty segment (200)",
        )
        check(
            segment.get("coverage", {}).get("state") == "complete",
            segment.get("coverage", {}).get("state") == "partial",
            "schema-valid segment must carry a complete coverage projection",
        )

    def test_503_without_index(self) -> None:
        bridge._install_anchor_index_runtime(None)
        status, payload = bridge.hsg_injection_segment_payload({"session_id": "ses_w1"})
        check(
            status == 503
            and payload["error"]["code"] == "hsg_injection_unavailable",
            status == 200 or payload.get("error", {}).get("code") == "ok",
            "no index must fail explicitly (503), never a fake empty segment",
        )

    def test_400_out_of_range(self) -> None:
        self._install_memory_index()
        for raw in ("0", "9999", "abc"):
            raised = False
            try:
                bridge.hsg_injection_segment_payload({"max_items": raw})
            except ValueError:
                raised = True
            check(
                raised,
                not raised,
                "max_items=%r must raise ValueError (→ 400 at the handler)" % raw,
            )

    def test_route_registered_add_only(self) -> None:
        routes = [pattern.pattern for pattern, _m, _h in bridge._BridgeHandler._BP2_NATIVE_ROUTES]
        check(
            "^/api/hsg/injection/segment$" in routes,
            "^/api/hsg/injection/segment$" not in routes,
            "segment route must be registered in the add-only BP2 route table",
        )
        handlers = [h for _p, _m, h in bridge._BridgeHandler._BP2_NATIVE_ROUTES
                    if _p.pattern == "^/api/hsg/injection/segment$"]
        check(
            handlers == ["_handle_hsg_injection_segment"],
            handlers == ["_handle_hsg_signal_log"],
            "segment route must bind its own handler",
        )


# ---------------------------------------------- (e) leaf provider composition


class T05LeafProvider(_Base):
    def test_factory_wired_in_same_call(self) -> None:
        sentinel = object()
        fake = _FakeSignal(factory=lambda: (lambda: ("leaf",)))
        publisher = lambda *_a: None
        status = bridge._compose_hsg_signal(True, publisher, signal_module=fake)
        call = fake.calls[-1] if fake.calls else {}
        check(
            status == "wired"
            and callable(call.get("leaf_provider"))
            and call.get("enabled") is True
            and call.get("publisher") is publisher,
            status == "unavailable" or "leaf_provider" not in call,
            "factory present → leaf_provider wired with enabled/publisher in one call",
        )
        _ = sentinel

    def test_factory_missing_keeps_empty_leaf(self) -> None:
        fake = _FakeSignal()  # no make_d2_leaf_provider
        status = bridge._compose_hsg_signal(True, None, signal_module=fake)
        call = fake.calls[-1] if fake.calls else {}
        check(
            status == "unavailable" and "leaf_provider" not in call,
            status == "wired" or "leaf_provider" in call,
            "missing factory must fail closed (empty leaf) and report unavailable",
        )

    def test_env_off_and_disabled(self) -> None:
        os.environ["EUREKA_HSG_LEAF_PROVIDER"] = "0"
        fake = _FakeSignal(factory=lambda: (lambda: ("leaf",)))
        status = bridge._compose_hsg_signal(True, None, signal_module=fake)
        check(
            status == "empty" and "leaf_provider" not in fake.calls[-1],
            status == "wired" or "leaf_provider" in fake.calls[-1],
            "EUREKA_HSG_LEAF_PROVIDER=0 must fall back to the empty leaf",
        )

        fake2 = _FakeSignal(factory=lambda: (lambda: ("leaf",)))
        status2 = bridge._compose_hsg_signal(False, None, signal_module=fake2)
        check(
            status2 == "disabled" and fake2.calls[-1].get("enabled") is False,
            status2 == "wired",
            "EUREKA_HSG_SIGNAL=0 must disable without wiring a provider",
        )

    def test_factory_raises_degrades(self) -> None:
        def _boom():
            raise RuntimeError("d2 unavailable")

        fake = _FakeSignal(factory=_boom)
        status = bridge._compose_hsg_signal(True, None, signal_module=fake)
        check(
            status == "unavailable" and "leaf_provider" not in fake.calls[-1],
            status == "wired" or "leaf_provider" in fake.calls[-1],
            "factory exception must degrade to the empty leaf",
        )


# ----------------------------------------------------------------------- runner


def _hard_stop() -> None:
    sys.stderr.write("WALL: hard stop after %.0fs\n" % WALL_S)
    sys.stderr.flush()
    os._exit(4)


def _suite() -> unittest.TestSuite:
    loader = unittest.TestLoader()
    tests = [
        T01ErrorStatus501,
        T02PendingActivation,
        T03PersistentIndex,
        T04SegmentEndpoint,
        T05LeafProvider,
    ]
    suite = unittest.TestSuite()
    for case in tests:
        suite.addTests(loader.loadTestsFromTestCase(case))
    return suite


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="f37 W1 L3 bridge composition")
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
