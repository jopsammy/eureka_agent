# -*- coding: utf-8 -*-
"""f38-b W2-A product-side wiring self-checks — S0 regression (flag off = S0).

Anchor: the decision trace captured from ``cui/producer.py`` **before** this
leaf's wiring (same scripted event stream: write a.txt -> idle -> write b.txt +
bash -> idle -> empty idle). With the strategy flag off (the default) the wired
producer must reproduce that trace byte-for-byte: identical trigger ids, coverage
and change sets. S0 records must carry ``arm_id="S0"`` / ``decision_rule="idle"``
/ ``propensity=None`` (non-random arm never fabricates propensity).

Run: ``python -m unittest`` from this directory (self-check, not formal evidence).
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui.producer import CheckpointProducer  # noqa: E402

SESSION = "ses_cap"

# Frozen pre-wiring S0 baseline (captured 2026-11-24 from the unchanged producer).
S0_BASELINE_TRACE = [
    {"trigger_id": "turn:ses_cap:1", "coverage": "complete", "paths": ["a.txt"], "n_changes": 1},
    {"trigger_id": "turn:ses_cap:2", "coverage": "partial", "paths": ["b.txt"], "n_changes": 1},
]
S0_BASELINE_SEQS = [1, 2]
S0_BASELINE_HISTORY_KINDS = ["published", "published", "skipped"]


def tool_frame(session, tool, call_id, status, input_map, seq):
    part = {
        "id": "prt_%s" % call_id, "sessionID": session, "messageID": "m",
        "type": "tool", "callID": call_id, "tool": tool,
        "state": {"status": status, "input": dict(input_map), "time": {"start": 1}},
    }
    return {
        "id": "e_%s_%d" % (session, seq), "type": "message.part.updated",
        "data": {"sessionID": session, "part": part, "time": seq},
        "durable": {"aggregateID": session, "seq": seq, "version": 1},
    }


def idle_frame(session, seq):
    return {
        "id": "i_%s_%d" % (session, seq), "type": "session.idle",
        "data": {"sessionID": session},
        "durable": {"aggregateID": session, "seq": seq, "version": 1},
    }


def _run_baseline(producer_kwargs):
    root = tempfile.mkdtemp(prefix="f38b-s0reg-")
    ws = os.path.join(root, "ws")
    dd = os.path.join(root, "cui")
    os.makedirs(ws)
    os.makedirs(dd)
    try:
        def write(rel, data):
            path = os.path.join(ws, rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(data)

        producer = CheckpointProducer(ws, dd, **producer_kwargs)
        write("a.txt", b"a0\n")
        producer.feed(tool_frame(SESSION, "write", "ca", "running",
                                {"filePath": os.path.join(ws, "a.txt"), "content": "a1\n"}, 1))
        write("a.txt", b"a1\n")
        producer.feed(tool_frame(SESSION, "write", "ca", "completed",
                                {"filePath": os.path.join(ws, "a.txt"), "content": "a1\n"}, 2))
        producer.feed(idle_frame(SESSION, 3))
        write("b.txt", b"b0\n")
        producer.feed(tool_frame(SESSION, "write", "cb", "running",
                                {"filePath": os.path.join(ws, "b.txt"), "content": "b1\n"}, 4))
        write("b.txt", b"b1\n")
        producer.feed(tool_frame(SESSION, "write", "cb", "completed",
                                {"filePath": os.path.join(ws, "b.txt"), "content": "b1\n"}, 5))
        producer.feed(tool_frame(SESSION, "bash", "csh", "completed", {"command": "echo hi"}, 6))
        producer.feed(idle_frame(SESSION, 7))
        producer.feed(idle_frame(SESSION, 8))

        trace = [
            {
                "trigger_id": item.trigger_id,
                "coverage": item.coverage,
                "paths": sorted(change["path"] for change in item.changes),
                "n_changes": len(item.changes),
            }
            for item in producer.published
        ]
        return {
            "trace": trace,
            "seqs": [item.seq for item in producer.published],
            "history_kinds": [entry.get("kind") for entry in producer.history],
            "records": [item.to_dict() for item in producer.published],
        }
    finally:
        shutil.rmtree(root, ignore_errors=True)


class S0Regression(unittest.TestCase):
    def test_flag_off_matches_pre_wiring_baseline(self):
        result = _run_baseline({})  # default constructor: flag off, arm S0
        self.assertEqual(result["trace"], S0_BASELINE_TRACE, "S0 decision trace drifted")
        self.assertEqual(result["seqs"], S0_BASELINE_SEQS)
        self.assertEqual(result["history_kinds"], S0_BASELINE_HISTORY_KINDS)

    def test_explicit_s0_equals_default(self):
        default = _run_baseline({})
        explicit = _run_baseline({"strategy_enabled": False, "arm": "S0"})
        self.assertEqual(default["trace"], explicit["trace"])
        self.assertEqual(default["seqs"], explicit["seqs"])

    def test_s0_trace_metadata(self):
        result = _run_baseline({})
        for record in result["records"]:
            self.assertEqual(record["arm_id"], "S0")
            self.assertEqual(record["decision_rule"], "idle")
            self.assertIsNone(record["propensity"], "S0 must not fabricate propensity")
            self.assertNotIn("step:", record["trigger_id"])
            self.assertIn("verified", record)


if __name__ == "__main__":
    unittest.main(verbosity=2)
