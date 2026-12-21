# -*- coding: utf-8 -*-
"""W99 observability red-first tests.

Covers the runtime gap found by W99: F1 alerts (f1_load_failed / f1_stale_q /
f1_b4_failclosed) were only kept in memory and surfaced on a clean exit report;
the long-running product producer may never write that report.  These tests pin
the new live sinks (`f1_events.jsonl` alert ledger + `f1_status.json` payload).
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

_MODULE_DIR = Path(__file__).resolve().parents[1]
if str(_MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(_MODULE_DIR))
_MODULES_DIR = _MODULE_DIR.parent
if str(_MODULES_DIR) not in sys.path:
    sys.path.insert(0, str(_MODULES_DIR))

from cui.producer import CheckpointProducer  # noqa: E402


def _make_producer(**kwargs):
    ws = tempfile.mkdtemp(prefix="w99_ws_")
    dd = tempfile.mkdtemp(prefix="w99_dd_")
    kwargs.setdefault("f1_arch", "inline")
    kwargs.setdefault("live_learning", False)
    kwargs.setdefault("strategy_enabled", True)
    return CheckpointProducer(ws, dd, **kwargs), ws, dd


class TestW99StatusPayload(unittest.TestCase):
    def test_status_payload_has_arm_and_learner(self):
        p, ws, dd = _make_producer(arm="F1-v2")
        try:
            payload = p.status_payload()
            for key in (
                "v", "ts", "arm", "f1_v2", "f1_arch", "disabled",
                "f1_learner", "published_count", "turn_start_count",
                "recent_alerts",
            ):
                self.assertIn(key, payload)
            self.assertEqual(payload["arm"], "F1-v2")
            self.assertEqual(payload["v"], "eureka.cui.f1.status/1")
        finally:
            p.close_learner(timeout=1.0)

    def test_bad_snapshot_is_in_recent_alerts(self):
        p, ws, dd = _make_producer(
            arm="F1-v2",
            f1_snapshot_path=os.path.join(tempfile.gettempdir(), "w99_missing_snap.json"),
        )
        try:
            kinds = [a["kind"] for a in p.status_payload()["recent_alerts"]]
            self.assertIn("f1_load_failed", kinds)
            self.assertEqual(p.status_payload()["arm"], "S0")
        finally:
            p.close_learner(timeout=1.0)


class TestW99LiveSinks(unittest.TestCase):
    def setUp(self):
        from 模块0_核适配层 import u0_cui_producer as u0p

        self.u0p = u0p

    def test_alert_ledger_persists_alerts_only(self):
        _, _, dd = _make_producer(arm="F1-v2")
        events = os.path.join(dd, "f1_events.jsonl")
        p, ws, dd2 = _make_producer(
            arm="F1-v2",
            f1_snapshot_path=os.path.join(tempfile.gettempdir(), "w99_missing_snap2.json"),
            on_event=lambda entry: self.u0p._append_alert(events, entry),
        )
        try:
            # non-alert record must NOT be persisted
            self.u0p._append_alert(events, {"kind": "turn_start", "ts": 1})
            with open(events, encoding="utf-8") as fh:
                rows = [json.loads(line) for line in fh if line.strip()]
            kinds = [r.get("kind") for r in rows]
            self.assertIn("f1_load_failed", kinds)
            self.assertNotIn("turn_start", kinds)
        finally:
            p.close_learner(timeout=1.0)

    def test_write_status_file_atomic(self):
        p, ws, dd = _make_producer(arm="F1-v2")
        try:
            path = os.path.join(dd, "f1_status.json")
            self.u0p._write_status(path, p)
            with open(path, encoding="utf-8") as fh:
                payload = json.load(fh)
            self.assertEqual(payload["arm"], "F1-v2")
            self.assertEqual(payload["v"], "eureka.cui.f1.status/1")
            self.assertFalse(os.path.exists(path + ".tmp"))
        finally:
            p.close_learner(timeout=1.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
