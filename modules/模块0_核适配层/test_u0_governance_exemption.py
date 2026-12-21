# -*- coding: utf-8 -*-
"""WP-D exemption 治理链单测（consumer 侧：受理 → 裁决 → grant → 回传）。

覆盖：
- 常规/指挥档：exemption 必经人类裁决（投请示卡），未裁决前无 grant（RED clamp）；
- approve → issue grant（GREEN，单次消费）；deny → 不发放（执行侧 clamp）；
- skip_human_review=true 对 exemption 硬拒；
- 狂奔档显式规则：人类预授权 → 免裁决自动批准 + 发 grant；
- request_id(=submission_id) 幂等：重复裁决同 grant、账本只迁移一次；
- 重启持久：grant 落 JSON 索引，重新读取仍在。

红先证（两跑制，见 test_reports/f34_product_wiring/red_first/G4_red_first.py）：
- RED：把 `_validate_exemption_payload` 还原为「旧 schema 不认识 exemption」→ 提交
  被拒（断言 ok=False 形态）；
- GREEN：真实实现下提交受理、批准后 grant 命中。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块0_核适配层.time_wall_grant as twg  # noqa: E402


class _FakeU6Gateway:
    def __init__(self) -> None:
        self.published = []
        self._seq = 0

    def publish(self, signal: dict) -> None:
        import copy

        signal = copy.deepcopy(signal)
        self._seq += 1
        signal.setdefault("signal_id", "sig_%d" % self._seq)
        if signal.get("signal_type") == "question_card":
            q = signal.setdefault("payload", {}).setdefault("question", {})
            q.setdefault("question_id", "q_%d" % self._seq)
        self.published.append(signal)

    def question_cards(self):
        return [s for s in self.published if s.get("signal_type") == "question_card"]


class _FakeLedger:
    def __init__(self) -> None:
        self.events = []

    def append(self, event: dict) -> None:
        self.events.append(event)


def _exemption_payload(**overrides) -> dict:
    base = {
        "submission_type": "exemption",
        "submission_id": "sub_exempt_1",
        "initiator": "eureka",
        "target": "bash",
        "what": "执行长静默同步命令",
        "why": "数据同步需要约 900s，默认 300s 会被误杀",
        "excluded_alternatives": ["保持默认 300s：否决——任务无法完成"],
        "exemption": {
            "wall": "bash",
            "command": "python long_task.py",
            "timeout_s": 900,
            "ttl_ms": 600000,
        },
    }
    base.update(overrides)
    return base


class ExemptionConsumerTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.u6 = _FakeU6Gateway()

        async def _spawn(config):
            raise AssertionError("exemption 不得拉起 subagent")

        async def _prompt(*_a, **_k):
            return None

        gov.configure(
            stage_id="S3a",
            homura_mode="real",
            spawn_fn=_spawn,
            send_prompt_fn=_prompt,
            signal_gateway=self.u6,
        )
        self._tmp = tempfile.TemporaryDirectory()
        self.events_path = os.path.join(self._tmp.name, "submission_events.jsonl")
        gov.reset_submission_store(self.events_path)
        self._old_grant_env = os.environ.get(twg.GRANT_PATH_ENV)
        self.grant_path = os.path.join(self._tmp.name, "time_wall_grants.json")
        os.environ[twg.GRANT_PATH_ENV] = self.grant_path

    def tearDown(self) -> None:
        if self._old_grant_env is None:
            os.environ.pop(twg.GRANT_PATH_ENV, None)
        else:
            os.environ[twg.GRANT_PATH_ENV] = self._old_grant_env
        self._tmp.cleanup()
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov._STATE["signal_gateway"] = None
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")

    def _events(self):
        if not os.path.isfile(self.events_path):
            return []
        with open(self.events_path, encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]

    def _digest(self):
        return twg.command_digest("python long_task.py")

    # ---- 常规档：必经裁决 + 未裁决 clamp + 批准发 grant ----------------------

    def test_normal_requires_human_and_grants_on_approve(self) -> None:
        r = gov.submit_governance(_exemption_payload(), session_id="sess_main")
        self.assertTrue(r["ok"], r.get("message"))
        self.assertEqual(len(self.u6.question_cards()), 1, "exemption 常规档必须投裁决卡")
        self.assertEqual(
            self.u6.question_cards()[0]["payload"]["question"].get("submission_type"),
            "exemption",
        )
        # RED 侧：未裁决前无 grant → 执行侧 clamp
        self.assertIsNone(
            twg.consume_grant(session_id="sess_main", wall=twg.WALL_BASH,
                              command_digest=self._digest())
        )
        resolved = gov.resolve_submission_decision("sub_exempt_1", "allow", "批准 900s")
        self.assertTrue(resolved["ok"], resolved.get("message"))
        self.assertEqual(resolved["verdict"], "grant")
        self.assertEqual(resolved["grant"]["wall"], twg.WALL_BASH)
        # GREEN 侧：批准后按同一命令指纹消费命中，且单次
        hit = twg.consume_grant(session_id="sess_main", wall=twg.WALL_BASH,
                                command_digest=self._digest())
        self.assertIsNotNone(hit)
        self.assertIsNone(
            twg.consume_grant(session_id="sess_main", wall=twg.WALL_BASH,
                              command_digest=self._digest())
        )
        self.assertEqual(
            gov.query_submission_status("sub_exempt_1")["status"], "execution_succeeded"
        )
        types = [e["event_type"] for e in self._events()]
        self.assertIn("grant_issued", types)
        self.assertEqual(self.u6.question_cards()[0]["payload"]["question"].get("submission_type"),
                         "exemption")

    def test_deny_issues_no_grant(self) -> None:
        gov.submit_governance(_exemption_payload(), session_id="sess_main")
        resolved = gov.resolve_submission_decision("sub_exempt_1", "deny", "不需要")
        self.assertTrue(resolved["ok"])
        self.assertEqual(resolved["verdict"], "reject")
        self.assertIsNone(resolved.get("grant"))
        self.assertIsNone(
            twg.consume_grant(session_id="sess_main", wall=twg.WALL_BASH,
                              command_digest=self._digest()),
            "deny 后必须无 grant（执行侧 clamp）",
        )
        status = gov.query_submission_status("sub_exempt_1")["status"]
        self.assertEqual(status, "rejected")

    def test_repeat_allow_is_idempotent(self) -> None:
        gov.submit_governance(_exemption_payload(), session_id="sess_main")
        first = gov.resolve_submission_decision("sub_exempt_1", "allow", "ok")
        second = gov.resolve_submission_decision("sub_exempt_1", "allow", "ok")
        self.assertEqual(first["grant"]["grant_id"], second["grant"]["grant_id"])
        self.assertEqual(
            sum(1 for e in self._events() if e["event_type"] == "grant_issued"), 1,
            "重复裁决不得重复迁移/重复发放",
        )

    # ---- skip 硬拒 -----------------------------------------------------------

    def test_skip_human_review_hard_rejected(self) -> None:
        payload = _exemption_payload(skip_human_review=True)
        r = gov.submit_governance(payload, session_id="sess_main")
        self.assertFalse(r["ok"], "exemption+skip 必须信封层硬拒")
        self.assertEqual(self.u6.question_cards(), [])
        self.assertIsNone(
            twg.consume_grant(session_id="sess_main", wall=twg.WALL_BASH,
                              command_digest=self._digest())
        )

    # ---- 信封校验：命令/指纹/时长 -------------------------------------------

    def test_command_digest_mismatch_rejected(self) -> None:
        payload = _exemption_payload()
        payload["exemption"]["command_digest"] = "deadbeef"
        r = gov.submit_governance(payload, session_id="sess_main")
        self.assertFalse(r["ok"])

    def test_bash_requires_command(self) -> None:
        payload = _exemption_payload()
        payload["exemption"].pop("command")
        r = gov.submit_governance(payload, session_id="sess_main")
        self.assertFalse(r["ok"])

    # ---- 狂奔档显式规则：人类预授权 → 免裁决自动批准 + 发 grant -------------

    def test_madness_auto_approves_without_human(self) -> None:
        with mock.patch.object(gov, "_active_mode_name", return_value="狂奔档"), \
                mock.patch.object(gov, "_active_strategy", return_value=None):
            r = gov.submit_governance(_exemption_payload(), session_id="sess_main")
        self.assertTrue(r["ok"], r.get("message"))
        self.assertEqual(self.u6.question_cards(), [], "狂奔档免人类裁决")
        self.assertEqual(r["verdict"], "grant")
        approved = [e for e in self._events() if e["event_type"] == "human_approved"]
        self.assertEqual(len(approved), 1)
        self.assertEqual(approved[0]["source"], "madness_preauthorized")
        self.assertIsNotNone(
            twg.consume_grant(session_id="sess_main", wall=twg.WALL_BASH,
                              command_digest=self._digest()),
            "狂奔档预授权后 grant 必须可消费",
        )

    # ---- U1 审计镜像 ---------------------------------------------------------

    def test_grant_issued_mirrors_u1_ledger(self) -> None:
        ledger = _FakeLedger()
        gov._STATE["ledger"] = ledger
        gov.submit_governance(_exemption_payload(), session_id="sess_main")
        gov.resolve_submission_decision("sub_exempt_1", "allow", "ok")
        self.assertTrue(
            any("grant_issued" in str(e.get("decision") or "") for e in ledger.events),
            "grant 发放必须镜像落 U1（_mirror_submission_event）: %s" % ledger.events,
        )

    # ---- 重启持久：grant 索引落盘 -------------------------------------------

    def test_grant_persisted_to_json_index(self) -> None:
        gov.submit_governance(_exemption_payload(), session_id="sess_main")
        gov.resolve_submission_decision("sub_exempt_1", "allow", "ok")
        self.assertTrue(os.path.isfile(self.grant_path), "grant 索引必须落盘")
        with open(self.grant_path, encoding="utf-8") as fh:
            index = json.load(fh)
        records = list(index.values())
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["request_id"], "sub_exempt_1")
        self.assertGreater(records[0]["expires_at_ms"], records[0]["issued_at_ms"])


if __name__ == "__main__":
    unittest.main()
