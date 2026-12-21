# -*- coding: utf-8 -*-
"""WP-C 锚点契约统一（`.eureka/.anchors/state/` 按会话工程仓解析）单测。"""

import asyncio
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块2_状态投影引擎.u2_checkpoint_detection as u2_detection  # noqa: E402


class _MemoryLedger:
    def __init__(self):
        self.events = []

    def replay(self, checkpoint_ref):
        return [e for e in self.events if e.get("checkpoint_ref") == checkpoint_ref]

    def append(self, event):
        self.events.append(event)


class AnchorContractUnificationTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="gov_anchor_repo_")
        self.repo = os.path.join(self.tmpdir, "repo_a")
        os.makedirs(self.repo, exist_ok=True)
        self.fallback = os.path.join(self.tmpdir, "fallback_state")
        self.ledger = _MemoryLedger()
        self._prev = {
            "anchors_dir": gov._STATE.get("anchors_dir"),
            "lookup": gov._STATE.get("session_repo_lookup_fn"),
            "default_anchors": gov.DEFAULT_ANCHORS_DIR,
            "ready": gov._STATE.get("ready"),
            "ledger": gov._STATE.get("ledger"),
            "homura_mode": gov._STATE.get("homura_mode"),
            "spawn_fn": gov._STATE.get("spawn_fn"),
            "send_prompt_fn": gov._STATE.get("send_prompt_fn"),
        }
        gov._STATE["anchors_dir"] = None
        gov._STATE["session_repo_lookup_fn"] = (
            lambda sid: self.repo if sid == "ses_repo" else None
        )
        gov.configure(stage_id="S2", homura_mode="direct")
        gov._STATE["ledger"] = self.ledger
        gov._STATE["ready"] = False
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()
        gov._SEEN_EVENT_IDS.clear()
        gov._SESSION_REPO_ROOTS.clear()
        u2_detection.reset_checkpoint_round()
        self.assertTrue(gov._ensure_ready())

    def tearDown(self):
        gov._STATE["anchors_dir"] = self._prev["anchors_dir"]
        gov._STATE["session_repo_lookup_fn"] = self._prev["lookup"]
        gov.DEFAULT_ANCHORS_DIR = self._prev["default_anchors"]
        gov._STATE["ready"] = self._prev["ready"]
        gov._STATE["ledger"] = self._prev["ledger"]
        gov._STATE["homura_mode"] = self._prev["homura_mode"]
        gov._STATE["spawn_fn"] = self._prev["spawn_fn"]
        gov._STATE["send_prompt_fn"] = self._prev["send_prompt_fn"]
        gov._PENDING_ANCHORS.clear()
        gov._AWAIT_OWNERSHIP_BACKFILL.clear()
        gov._SEEN_EVENT_IDS.clear()
        gov._SESSION_REPO_ROOTS.clear()
        u2_detection.reset_checkpoint_round()
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _state_dir(self, repo):
        return os.path.join(repo, ".eureka", ".anchors", "state")

    def test_resolve_anchors_dir_uses_session_repo(self):
        event = {"parent_session_id": "ses_repo"}
        self.assertEqual(gov._resolve_anchors_dir(event), self._state_dir(self.repo))

    def test_extract_repo_root_from_session_metadata(self):
        frame = {"session_id": "ses_repo", "metadata": {"workspace_root": self.repo}}
        self.assertEqual(gov._extract_repo_root(frame), self.repo)

    def test_observe_session_created_caches_repo_root(self):
        gov._observe_session_repo_root({
            "type": "session.created",
            "data": {
                "session_id": "ses_event",
                "workspace_root": self.repo,
                "info": {"metadata": {"workspace_root": self.repo}},
            },
        })
        self.assertEqual(
            gov._resolve_anchors_dir({"parent_session_id": "ses_event"}),
            self._state_dir(self.repo),
        )

    def test_direct_write_writes_into_repo_state_dir(self):
        gov._write_checkpoint_anchor({
            "checkpoint_ref": "S2:步1",
            "closure_status": "当前不可判定",
            "rationale": "工程过程p",
            "decision": "判定d",
            "id": "evt_repo_1",
            "parent_session_id": "ses_repo",
        })
        path = os.path.join(self._state_dir(self.repo), gov._safe_ref("S2:步1") + ".json")
        self.assertTrue(os.path.isfile(path), path)
        with open(path, encoding="utf-8") as fh:
            payload = json.load(fh)
        self.assertEqual(payload["id"], "S2:步1")
        # 不再写旧根 .anchors/（历史兼容只读归档）
        legacy = os.path.join(self.repo, ".anchors", gov._safe_ref("S2:步1") + ".json")
        self.assertFalse(os.path.isfile(legacy))

    def test_homura_write_prompt_targets_repo_state_dir(self):
        event = {
            "checkpoint_ref": "S2:步2",
            "closure_status": "当前不可判定",
            "rationale": "工程过程p",
            "decision": "判定d",
            "id": "evt_repo_2",
            "parent_session_id": "ses_repo",
        }
        prompt = gov._homura_write_prompt(event)
        expected = os.path.join(self._state_dir(self.repo), gov._safe_ref("S2:步2") + ".json")
        self.assertIn(expected, prompt)
        self.assertIn(".eureka/.anchors/state/", prompt)

    def test_spawn_homura_real_mode_uses_repo_state_dir(self):
        prompts = []

        async def _spawn(config):
            return type("H", (), {"session_id": "ses_homura_repo", "agent_id": "Homura"})()

        async def _prompt(session_id, prompt, agent=""):
            prompts.append((session_id, prompt))

        gov.configure(stage_id="S2", homura_mode="real",
                      spawn_fn=_spawn, send_prompt_fn=_prompt)
        gov._STATE["anchors_dir"] = None
        gov._STATE["session_repo_lookup_fn"] = (
            lambda sid: self.repo if sid == "ses_repo" else None
        )
        event = {
            "checkpoint_ref": "S2:步3",
            "closure_status": "当前不可判定",
            "rationale": "工程过程p",
            "decision": "判定d",
            "id": "evt_repo_3",
            "parent_session_id": "ses_repo",
        }
        asyncio.run(gov._spawn_homura(event))
        self.assertEqual(len(prompts), 1)
        expected = os.path.join(self._state_dir(self.repo), gov._safe_ref("S2:步3") + ".json")
        self.assertIn(expected, prompts[0][1])

    def test_settle_pending_anchors_uses_repo_state_dir(self):
        gov._PENDING_ANCHORS["S2:步4"] = {
            "time": time.time(),
            "event": {
                "checkpoint_ref": "S2:步4",
                "closure_status": "当前不可判定",
                "rationale": "工程过程p",
                "decision": "判定d",
                "id": "evt_repo_4",
                "parent_session_id": "ses_repo",
            },
            "in_flight": False,
        }
        gov._settle_pending_anchors()
        path = os.path.join(self._state_dir(self.repo), gov._safe_ref("S2:步4") + ".json")
        self.assertTrue(os.path.isfile(path), path)

    def test_request_checkpoint_anchor_explicit_session_uses_repo_state_dir(self):
        result = asyncio.run(gov.request_checkpoint_anchor(
            "S2:步5", process="工程过程p", decision="判定d", session_id="ses_repo",
        ))
        self.assertTrue(result["ok"], result)
        path = os.path.join(self._state_dir(self.repo), gov._safe_ref("S2:步5") + ".json")
        self.assertTrue(os.path.isfile(path), path)

    def test_capture_execution_baseline_anchor_target_uses_repo_state_dir(self):
        baseline = gov._capture_execution_baseline(
            {"submission_type": "anchor", "target": "S2:步6"},
            session_id="ses_repo",
        )
        expected = os.path.join(self._state_dir(self.repo), gov._safe_ref("S2:步6") + ".json")
        self.assertEqual(baseline["target"], expected)

    def test_no_session_falls_back_safely_without_polluting_repo(self):
        gov.DEFAULT_ANCHORS_DIR = self.fallback
        self.assertEqual(gov._resolve_anchors_dir({}), self.fallback)
        gov._write_checkpoint_anchor({
            "checkpoint_ref": "S2:步7",
            "closure_status": "当前不可判定",
            "rationale": "工程过程p",
            "decision": "判定d",
            "id": "evt_repo_7",
        })
        self.assertTrue(os.path.isfile(
            os.path.join(self.fallback, gov._safe_ref("S2:步7") + ".json")
        ))
        self.assertFalse(os.path.isdir(self._state_dir(self.repo)))

    def test_explicit_configured_anchors_dir_still_wins(self):
        explicit = os.path.join(self.tmpdir, "explicit_anchors")
        gov.configure(stage_id="S2", anchors_dir=explicit, homura_mode="direct")
        self.assertEqual(
            gov._resolve_anchors_dir({"parent_session_id": "ses_repo"}),
            explicit,
        )

    def test_bridge_checkpoint_endpoint_passes_session_id_to_governance(self):
        import 模块0_核适配层.u0_http_bridge as bridge

        captured = {}
        sent = []

        class _Dummy:
            path = (
                "/api/governance/checkpoint?ref=S2:步10&process=p&decision=d"
                "&session=ses_repo"
            )

            def _reject_if_madoka_off(self, _reason):
                return False

            def _send_success(self, result):
                sent.append(result)

        async def _fake_request(ref, process, decision, session_id=""):
            captured.update({
                "ref": ref, "process": process,
                "decision": decision, "session_id": session_id,
            })
            return {"ok": True}

        orig_req = bridge.governance_request_checkpoint
        orig_run = bridge._run_async
        bridge.governance_request_checkpoint = _fake_request
        bridge._run_async = lambda coro: asyncio.run(coro)
        try:
            bridge._BridgeHandler._handle_checkpoint(_Dummy(), {})
        finally:
            bridge.governance_request_checkpoint = orig_req
            bridge._run_async = orig_run
        self.assertEqual(captured.get("ref"), "S2:步10")
        self.assertEqual(captured.get("session_id"), "ses_repo")
        self.assertEqual(sent, [{"ok": True}])


if __name__ == "__main__":
    unittest.main(verbosity=2)
