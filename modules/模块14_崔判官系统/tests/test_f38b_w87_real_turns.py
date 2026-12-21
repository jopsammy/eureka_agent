# -*- coding: utf-8 -*-
"""f38-b W87 — real execution-layer turn-start probe (3 real turns).

Drives the **real** prokaryon ``ExecutionService`` (real ``prompt`` →
``_admit_locked`` → ``_start_worker`` → ``session.terminal`` path) against a local
fake OpenAI server, over 3 sequential human prompts. The real durable rows are
then fed into the CUI ``CheckpointProducer`` to prove every turn start fixed
point is present, pre-action, and one-per-turn.

This is a real execution-layer harness (L1/L2); it does **not** touch the shared
kernel/bridge or CDP (read-only constraint for this branch). Formal MDLT bridge/
CDP liveness is out of scope here and recorded as such in the W87 doc.

Time wall (code-level): 120 s hard timer + per-step waits; no unbounded loops.
"""

from __future__ import annotations

import os
import sys
import threading
import tempfile
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_PROK_SESSION = os.path.join(_MODULES_DIR, "模块i_EurekaProkaryon", "session")
_PROK_MODULE = os.path.dirname(_PROK_SESSION)
_PROK_AEP = os.path.join(_PROK_MODULE, "aep")
_PROK_ARMS = os.path.join(_PROK_MODULE, "arms")
for _p in (_MODULE_DIR, _MODULES_DIR, _PROK_SESSION, _PROK_MODULE, _PROK_AEP, _PROK_ARMS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cui.producer import CheckpointProducer  # noqa: E402

_WALL = threading.Timer(120.0, lambda: os._exit(2))
_WALL.daemon = True


@unittest.skipUnless(
    os.path.isdir(_PROK_SESSION),
    "prokaryon session dir not found (treat as BLOCKED, not FAIL)",
)
class TestRealTurns(unittest.TestCase):
    def _run(self):
        # Imported lazily so a missing prokaryon harness is a skip, not an error.
        from test_a1_model import (
            _make_runtime,
            _stop_runtime,
            _create,
            _prompt,
            _events,
            _wait_terminal,
        )
        from fake_openai_server import FakeOpenAIServer
        from model_runner import ModelRunner
        from ids import new_session_id

        server = FakeOpenAIServer(mode="ok").start()
        rt = _make_runtime(runner=ModelRunner(api_key="test-key", base_url=server.base_url))
        ws = tempfile.mkdtemp(prefix="w87_real_ws_")
        dd = tempfile.mkdtemp(prefix="w87_real_dd_")
        try:
            sid = new_session_id()
            status, _ = _create(rt, sid)
            self.assertIn(status, (200, 201))
            for i in range(3):
                st, admitted = _prompt(rt, sid, "turn-%d" % i)
                self.assertEqual(st, 202, admitted)
                self.assertTrue(_wait_terminal(rt, sid, timeout=8.0), "turn %d did not terminate" % i)

            rows = _events(rt, sid)
            users = [r for r in rows if r.get("type") == "message.user"]
            terminals = [r for r in rows if r.get("type") == "session.terminal"]
            self.assertEqual(len(users), 3, "expected 3 real message.user admissions")
            self.assertEqual(len(terminals), 3, "expected 3 real turn terminals")

            prod = CheckpointProducer(ws, dd)
            for row in rows:
                prod.feed(row)
            starts = prod.turn_starts
            self.assertEqual(len(starts), 3, "one turn-start point per real turn")
            self.assertEqual(
                [s["durable_seq"] for s in starts],
                [u["seq"] for u in users],
                "each turn start must coincide with its admission seq (pre-action)",
            )
            for s in starts:
                self.assertTrue(s["pre_exec"])
                self.assertEqual(s["decision_rule"], "turn_start")
            # Each start is strictly before that turn's terminal (pre-action).
            for s, t in zip(starts, terminals):
                self.assertLess(s["durable_seq"], t["seq"])
            return {
                "turns": len(users),
                "turn_starts": len(starts),
                "user_seqs": [u["seq"] for u in users],
                "terminal_seqs": [t["seq"] for t in terminals],
            }
        finally:
            _stop_runtime(rt)
            server.stop()

    def test_three_real_turns_have_turn_start_each(self):
        result = self._run()
        self.assertEqual(result["turns"], 3)
        self.assertEqual(result["turn_starts"], 3)
        print("W87_REAL_TURNS", result)


if __name__ == "__main__":
    _WALL.start()
    try:
        unittest.main(verbosity=2)
    finally:
        _WALL.cancel()
