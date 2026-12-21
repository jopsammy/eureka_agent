# -*- coding: utf-8 -*-
"""f38-b W92 — shared-path hardening self-checks (red-first).

Four hardening items from ``execution/E15/HARDENING_W92.md``:

1. **Shared-path turn_start** — live shared-bridge evidence is in
   ``modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w92_hardening/`` (not a unit test; cannot import a live
   kernel here).  Covered end-to-end by the W92 live probe.
2. **verified/counted null trap** — a checkpoint row's ``verified=None`` is an
   *unknown* placeholder, not "unverified".  The bench consistency proxy is fixed
   to only count an explicit ``False``.
3. **S6 structured fields** — real prokaryon denies carry ``error_code`` (not
   ``decision/resource/target``); the target is recovered from the preceding
   ``tool.call``.  Detector is structured-first with a ``detector_basis`` label.
4. **STALE_MAX calibration** — derived default ``max(60, h*(r+2))``; zero false
   downgrades once ``STALE_MAX >= r*h``.

Claim ceiling ``model-conditional`` self-check; not a product/closed claim.
Run directly (``python tests/test_f38b_w92_hardening.py``) or via pytest.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_BENCH_DIR = os.path.join(_MODULE_DIR, "bench")
for _p in (_MODULE_DIR, _MODULES_DIR, _BENCH_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cui.producer import CheckpointProducer, classify_public_deny, normalize_event  # noqa: E402
from cui.f1.concurrency.b4.process_learner import (  # noqa: E402
    DEFAULT_STALE_MAX_S,
    STALE_MAX_DERIVED_MARGIN,
    _resolve_stale_max_s,
)


# ---------------------------------------------------------------------------
# helpers: real prokaryon tool.call/tool.result envelope (captured shape)
# ---------------------------------------------------------------------------
def _call(tcid, path, seq=0):
    return {
        "id": "evt_c_%s" % tcid, "type": "tool.call", "durable": True, "seq": seq,
        "aggregate_id": "ses_w92",
        "data": {"message_id": "msg_w92", "tool_call_id": tcid, "name": "write",
                 "arguments": json.dumps({"path": path, "content": "{}"})},
    }


def _result(tcid, error_code, detail, seq=1):
    return {
        "id": "evt_r_%s" % tcid, "type": "tool.result", "durable": True, "seq": seq,
        "aggregate_id": "ses_w92",
        "data": {"message_id": "msg_w92", "tool_call_id": tcid, "name": "write",
                 "ok": False, "content": {"detail": detail}, "error_code": error_code},
    }


def _v2_producer(ws, dd):
    return CheckpointProducer(ws, dd, strategy_enabled=True, arm="F1-v2", seed=7)


def _s6(prod):
    return [h for h in prod.history
            if h.get("kind") == "f1_v2_signal" and h.get("signal_type") == "S6_public_deny"]


def _assert_structured(signals):
    """RED checker: every public-deny S6 must be structured, basis=error_code."""
    if not signals:
        raise AssertionError("no S6 signal produced")
    for s in signals:
        if s.get("detector") != "structured":
            raise AssertionError("S6 detector is %r, expected 'structured'" % s.get("detector"))
        if s.get("detector_basis") != "error_code":
            raise AssertionError("S6 basis is %r, expected 'error_code'" % s.get("detector_basis"))
        if not str(s.get("target_path") or "").startswith("public/"):
            raise AssertionError("S6 target_path not public: %r" % s.get("target_path"))


class TestW92StructuredS6(unittest.TestCase):
    def test_prokaryon_error_code_public_deny_is_structured(self):
        tmp = tempfile.mkdtemp(prefix="w92_s6_")
        ws = os.path.join(tmp, "ws"); dd = os.path.join(tmp, "dd")
        os.makedirs(ws); os.makedirs(dd)
        prod = _v2_producer(ws, dd)
        # real shape: prokaryon emits error_code + content.detail, no decision/resource/target
        prod.feed(_call("t1", "public/schema/x.json", seq=0))
        prod.feed(_result("t1", "path_not_allowed",
                          "public/ 是受保护契约目录，写入须经 Geass（s0601 流程）", seq=1))
        signals = _s6(prod)
        _assert_structured(signals)  # GREEN
        s = signals[0]
        self.assertIsNone(s.get("decision"))  # kernel has no decision field
        self.assertEqual(s.get("error_code"), "path_not_allowed")
        self.assertEqual(s.get("target_path"), "public/schema/x.json")

    def test_red_result_frame_only_is_not_structured(self):
        """Counterfactual: classify the result frame alone (no call-state target),
        as the pre-W92 code did -> detector is 'text', so the RED checker raises."""
        result_frame = _result("t9", "path_not_allowed",
                               "public/ 是受保护契约目录", seq=1)
        norm = normalize_event(result_frame)
        ok, det = classify_public_deny(norm, norm.get("status"), norm.get("error_text") or "")
        self.assertTrue(ok)
        self.assertEqual(det, "text")  # old behaviour
        fake_signal = {"detector": det, "detector_basis": "text", "target_path": None}
        with self.assertRaises(AssertionError):
            _assert_structured([fake_signal])  # must be red

    def test_nonpublic_path_not_allowed_is_not_s6(self):
        tmp = tempfile.mkdtemp(prefix="w92_s6np_")
        ws = os.path.join(tmp, "ws"); dd = os.path.join(tmp, "dd")
        os.makedirs(ws); os.makedirs(dd)
        prod = _v2_producer(ws, dd)
        prod.feed(_call("t2", "modules/模块14_崔判官系统/data/x.txt", seq=0))
        prod.feed(_result("t2", "path_not_allowed", "agent=eureka 无权写入 modules/...", seq=1))
        self.assertEqual(_s6(prod), [], "non-public deny must not raise S6")


class TestW92NullTrap(unittest.TestCase):
    class _Outcome:
        def __init__(self, records):
            self.records = records

    def _fp(self, records):
        from f38b.consistency import _fp_proxy  # noqa: E402
        return _fp_proxy(self._Outcome(records))

    def test_red_null_verified_not_counted_as_unverified(self):
        # None == unknown placeholder -> NOT a false-protection claim.
        self.assertEqual(self._fp([{"coverage": "complete", "verified": None}]), 0.0)
        # Counterfactual red: if None were treated as "unverified" it would be 1.0.
        self.assertNotEqual(self._fp([{"coverage": "complete", "verified": None}]), 1.0)

    def test_explicit_false_still_counted(self):
        self.assertEqual(self._fp([{"coverage": "complete", "verified": False}]), 1.0)


class TestW92StaleCalibration(unittest.TestCase):
    def _rate(self, s, h, r):
        return sum(1 for k in range(1, r + 1) if k * h > s) / r

    def test_derived_default_formula_and_floor(self):
        self.assertEqual(_resolve_stale_max_s(None, 0.05, 10.0, 3), DEFAULT_STALE_MAX_S)
        self.assertEqual(_resolve_stale_max_s(None, 0.05, 30.0, 5),
                         30.0 * (5 + STALE_MAX_DERIVED_MARGIN))
        # floor dominates for small h
        self.assertEqual(_resolve_stale_max_s(None, 0.05, 2.0, 1), DEFAULT_STALE_MAX_S)

    def test_red_zero_false_downgrade_at_or_above_r_times_h(self):
        self.assertEqual(self._rate(3 * 10, 10, 3), 0.0)   # s >= r*h -> zero
        self.assertEqual(self._rate(2, 10, 3), 1.0)         # s < h -> all false
        # RED counterfactual: a too-small derived (h) would falsely downgrade.
        if self._rate(10, 10, 3) == 0.0:
            raise AssertionError("too-small STALE_MAX must show false downgrades")


if __name__ == "__main__":
    unittest.main(verbosity=2)
