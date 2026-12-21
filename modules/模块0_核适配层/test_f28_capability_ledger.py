# -*- coding: utf-8 -*-
"""f28「做干净」· C3 compact 模型解析 + C6 桥层幂等账本（通道 A）。

B7（F702 面-C，2026-11-26）：四类入账（fork/branch/compact/spawn）+ 归属核对
（misattributed_entry_count / cluster_tree_parent_correct）；**「入账」≠「可重放」**。

运行：
    python -m pytest modules/模块0_核适配层/test_f28_capability_ledger.py -q

红先证（反事实，期望 AssertionError）：
    F28_CLEAN_RED=1 python -m pytest modules/模块0_核适配层/test_f28_capability_ledger.py -q -k red_first
"""

import json
import os
import pathlib
import sys
import tempfile
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_capability_ledger as ledger  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块3_控制面闸门.capability_keys as keys  # noqa: E402

RED_FIRST = os.environ.get("F28_CLEAN_RED") == "1"
_BRIDGE_SRC = pathlib.Path(bridge.__file__).read_text(encoding="utf-8")


class _FakeKernel:
    def __init__(self, session=None, messages=None):
        self.session = session
        self.messages = messages or []
        self.calls = []

    async def __call__(self, method, path, body=None):
        self.calls.append((method, path))
        if path.endswith("/message"):
            return self.messages
        return self.session


class TestModelResolution(unittest.TestCase):
    def test_extract_session_model(self):
        payload = {"id": "ses_1", "model": {"id": "m1", "providerID": "p1", "variant": "default"}}
        self.assertEqual(bridge._extract_model_ref(payload), {"providerID": "p1", "modelID": "m1"})

    def test_extract_message_withparts_model(self):
        payload = {"info": {"model": {"id": "m2", "providerID": "p2"}}, "parts": []}
        self.assertEqual(bridge._extract_model_ref(payload), {"providerID": "p2", "modelID": "m2"})

    def test_resolve_from_session(self):
        fake = _FakeKernel(session={"model": {"id": "m1", "providerID": "p1"}})
        result = bridge._run_async(bridge.resolve_summarize_model("ses_1", request_json=fake))
        self.assertEqual(result, {"providerID": "p1", "modelID": "m1"})
        self.assertEqual(fake.calls, [("GET", "/session/ses_1")])

    def test_resolve_fallback_to_last_message_model(self):
        fake = _FakeKernel(
            session={"id": "ses_1"},
            messages=[
                {"info": {"model": {"id": "old", "providerID": "p_old"}}},
                {"info": {"model": {"id": "new", "providerID": "p_new"}}},
            ],
        )
        result = bridge._run_async(bridge.resolve_summarize_model("ses_1", request_json=fake))
        self.assertEqual(result, {"providerID": "p_new", "modelID": "new"})
        self.assertEqual(fake.calls[-1], ("GET", "/session/ses_1/message"))

    def test_resolve_none_when_no_model(self):
        fake = _FakeKernel(session={"id": "ses_1"}, messages=[{"info": {}}])
        result = bridge._run_async(bridge.resolve_summarize_model("ses_1", request_json=fake))
        self.assertIsNone(result)


class TestCapabilityLedger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="f28_ledger_")
        self.path = os.path.join(self.tmp, "ledger.jsonl")
        ledger.reset_for_tests(self.path)

    def tearDown(self):
        ledger.reset_for_tests(self.path)
        try:
            os.remove(self.path)
        except OSError:
            pass

    def test_derive_key_is_mechanism_same_source(self):
        got = ledger.derive_key("fork", "ses_1", ["m1"], "ui-m1")
        expected = keys.idempotency_key("fork", "ses_1", ["m1"], request_id="ui-m1")
        self.assertEqual(got, expected)

    def test_candidate_mismatch_rejected(self):
        with self.assertRaises(ledger.CapabilityLedgerError):
            ledger.canonical_key("fork", "ses_1", ["m1"], "ui-m1", candidate="cap.fork:other:m1:ui-m1")

    def test_record_and_lookup(self):
        key = ledger.canonical_key("fork", "ses_1", ["m1"], "ui-m1")
        self.assertIsNone(ledger.lookup(key))
        ledger.record(key, "fork", {"id": "child_1"}, request_id="ui-m1")
        row = ledger.lookup(key)
        self.assertIsNotNone(row)
        self.assertEqual(row["response"], {"id": "child_1"})
        # 重新加载（模拟桥重启后从文件恢复）
        ledger.reset_cache()
        row2 = ledger.lookup(key)
        self.assertEqual(row2["response"], {"id": "child_1"})

    def test_only_creative_capabilities_are_deduped(self):
        self.assertTrue(ledger.is_creative("fork"))
        self.assertTrue(ledger.is_creative("branch"))
        self.assertFalse(ledger.is_creative("revert"))
        self.assertFalse(ledger.is_creative("compact"))

    def test_ledger_creative_constant_is_not_mechanism_creative(self):
        # f28-C6 S9：模块0 不得复用模块3 同名常量（regenerate 语义只属机制层）。
        self.assertTrue(
            ledger.LEDGER_CREATIVE_CAPABILITIES <= ledger.REPLAYABLE_CAPABILITIES
        )
        self.assertIn("compact", ledger.REPLAYABLE_CAPABILITIES)
        self.assertNotIn("compact", ledger.LEDGER_CREATIVE_CAPABILITIES)
        self.assertIn("regenerate", keys.CREATIVE_CAPABILITIES)
        self.assertNotIn("regenerate", ledger.LEDGER_CREATIVE_CAPABILITIES)
        self.assertFalse(
            hasattr(ledger, "CREATIVE_CAPABILITIES"),
            "模块0 不得再定义与模块3 同名的 CREATIVE_CAPABILITIES（I5）",
        )

    def test_bridge_consumes_ledger_not_self_assembles_key(self):
        # 2026-11-04 C3：生产桥改为「路由表构造 → 账本键派生」双消费。
        # 键派生唯一来源仍是机制层（经 u0_capability_ledger.derive_key 注册给路由表）。
        self.assertIn("_cap_ledger.derive_key", _BRIDGE_SRC)
        self.assertIn("register_key_deriver", _BRIDGE_SRC)
        self.assertIn("_build_capability_request", _BRIDGE_SRC)
        self.assertIn("_cap_ledger.lookup", _BRIDGE_SRC)
        self.assertIn("_cap_ledger.record", _BRIDGE_SRC)

    def test_bridge_compact_resolves_model(self):
        self.assertIn("resolve_summarize_model", _BRIDGE_SRC)

    def test_red_first_lookup_before_record_not_none(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        key = ledger.canonical_key("fork", "ses_red", ["m1"], "ui-m1")
        self.assertIsNotNone(ledger.lookup(key))


class TestLedgerTombstone(unittest.TestCase):
    """f28-C6：append-only tombstone 失效边。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="f28_tombstone_")
        self.path = os.path.join(self.tmp, "ledger.jsonl")
        ledger.reset_for_tests(self.path)

    def tearDown(self):
        ledger.reset_for_tests(self.path)
        try:
            os.remove(self.path)
        except OSError:
            pass

    def _rows(self):
        with open(self.path, encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]

    def test_invalidate_hides_row_and_survives_reload(self):
        key = ledger.canonical_key("fork", "ses_1", ["m1"], "ui-m1")
        ledger.record(key, "fork", {"id": "child_1"}, request_id="ui-m1")
        self.assertIsNotNone(ledger.lookup(key))
        ledger.invalidate(key, reason="test")
        self.assertIsNone(ledger.lookup(key))
        ledger.reset_cache()
        self.assertIsNone(ledger.lookup(key), "tombstone 必须在重载后仍生效")
        self.assertEqual(self._rows()[-1].get("invalidated"), True)

    def test_old_ledger_without_invalidated_is_active(self):
        key = "cap.fork:ses_old:m1:ui-m1"
        legacy = {
            "key": key,
            "capability": "fork",
            "request_id": "ui-m1",
            "response": {"id": "child_old"},
            "ts": 1,
        }
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(legacy) + "\n")
        ledger.reset_cache()
        self.assertEqual(ledger.lookup(key)["response"], {"id": "child_old"})

    def test_invalidate_session_by_resource_id(self):
        fork_key = ledger.canonical_key("fork", "ses_parent", ["m1"], "ui-m1")
        ledger.record(
            fork_key,
            "fork",
            {"data": {"id": "ses_child"}},
            request_id="ui-m1",
            session_id="ses_parent",
        )
        title_key = ledger.canonical_key("title.update", "ses_child", ["T"])
        ledger.record(
            title_key,
            "title.update",
            {"data": {"id": "ses_child"}},
            session_id="ses_child",
        )
        other_key = ledger.canonical_key("fork", "ses_other", ["m1"], "ui-m1")
        ledger.record(other_key, "fork", {"id": "ses_other_child"}, request_id="ui-m1")

        invalidated = ledger.invalidate_session("ses_child")
        self.assertEqual(set(invalidated), {fork_key, title_key})
        self.assertIsNone(ledger.lookup(fork_key))
        self.assertIsNone(ledger.lookup(title_key))
        self.assertIsNotNone(ledger.lookup(other_key), "无关 resource 不得被连带失效")

    def test_rerecord_after_invalidate_revives(self):
        key = ledger.canonical_key("fork", "ses_1", ["m1"], "ui-m1")
        ledger.record(key, "fork", {"id": "child_old"}, request_id="ui-m1")
        ledger.invalidate(key, reason="deleted")
        ledger.record(key, "fork", {"id": "child_new"}, request_id="ui-m1")
        self.assertEqual(ledger.lookup(key)["response"], {"id": "child_new"})
        ledger.reset_cache()
        self.assertEqual(ledger.lookup(key)["response"], {"id": "child_new"})

    def test_resource_ids_explicit_and_derived(self):
        row = {"resource_ids": ["explicit"], "response": {"data": {"id": "derived"}}}
        self.assertEqual(ledger.row_resource_ids(row), ["explicit"])
        self.assertEqual(
            ledger.row_resource_ids({"response": {"data": {"id": "derived"}}}),
            ["derived"],
        )
        self.assertEqual(ledger.row_resource_ids({"response": True}), [])

    def test_replayable_set(self):
        for capability in ("fork", "branch", "compact"):
            self.assertTrue(ledger.is_replayable(capability), capability)
        for capability in ("revert", "unrevert", "title.update", "export"):
            self.assertFalse(ledger.is_replayable(capability), capability)
        self.assertFalse(ledger.is_creative("compact"))
        self.assertIn("compact", ledger.REPLAYABLE_CAPABILITIES)

    def test_red_first_tombstone_not_applied(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        key = ledger.canonical_key("fork", "ses_red", ["m1"], "ui-m1")
        ledger.record(key, "fork", {"id": "child_red"}, request_id="ui-m1")
        ledger.invalidate(key, reason="red")
        # 反事实：若 tombstone 未被 _load 识别，此处会命中。
        self.assertIsNotNone(ledger.lookup(key))


class TestSessionKindAdmission(unittest.TestCase):
    """B7（F702 面-C）：四类入账 + 归属核对（纯函数 + 进程内有界内存表）。"""

    def setUp(self):
        ledger.reset_admissions_for_tests()

    def tearDown(self):
        ledger.reset_admissions_for_tests()

    def test_admitted_kinds_vs_replayable_distinct(self):
        """四类入账 ⊃ 可重放：spawn 可入账但**不可回放**（不得混淆两个集合）。"""
        self.assertEqual(
            ledger.ADMITTED_SESSION_KINDS, frozenset({"fork", "branch", "compact", "spawn"})
        )
        for kind in ("fork", "branch", "compact", "spawn"):
            self.assertTrue(ledger.is_admitted_session_kind(kind), kind)
        self.assertTrue(ledger.REPLAYABLE_CAPABILITIES < ledger.ADMITTED_SESSION_KINDS)
        self.assertNotIn("spawn", ledger.REPLAYABLE_CAPABILITIES, "spawn 入账但不回放")
        self.assertFalse(ledger.is_replayable("spawn"))
        self.assertFalse(ledger.is_admitted_session_kind("regenerate"))
        self.assertFalse(ledger.is_admitted_session_kind(""))

    def test_admit_session_entry_validation(self):
        """入账记录校验：合法→admitted；非法 kind / 空 parent / 自挂→not admitted。"""
        ok = ledger.admit_session_entry("spawn", "ses_c", "ses_p")
        self.assertTrue(ok["admitted"])
        self.assertEqual(ok["kind"], "spawn")
        self.assertEqual(ok["reasons"], [])

        bad_kind = ledger.admit_session_entry("governance", "ses_c", "ses_p")
        self.assertFalse(bad_kind["admitted"], "非四类 kind 不得入账")
        self.assertIsNone(bad_kind["kind"])

        no_parent = ledger.admit_session_entry("fork", "ses_c", "")
        self.assertFalse(no_parent["admitted"], "parent 空 = 归属错配，不得入账")

        self_parent = ledger.admit_session_entry("branch", "ses_x", "ses_x")
        self.assertFalse(self_parent["admitted"], "child==parent 自挂不得入账")

    def test_audit_zero_when_well_attributed(self):
        """归属正确 → misattributed_entry_count=0、cluster_tree_parent_correct=True。"""
        entries = [
            {"kind": "fork", "child_session_id": "ses_f", "parent_session_id": "ses_root"},
            {"kind": "branch", "child_session_id": "ses_b", "parent_session_id": "ses_root"},
            {"kind": "compact", "child_session_id": "ses_cp", "parent_session_id": "ses_f"},
            {"kind": "spawn", "child_session_id": "ses_sp", "parent_session_id": "ses_root"},
        ]
        audit = ledger.audit_session_admissions(entries)
        self.assertEqual(audit["misattributed_entry_count"], 0)
        self.assertTrue(audit["cluster_tree_parent_correct"])

    def test_audit_detects_misattribution(self):
        """错配（空 parent / 自挂 / 同 child 两 parent）→ count>0、tree=False。"""
        entries = [
            {"kind": "spawn", "child_session_id": "ses_ok", "parent_session_id": "ses_root"},
            {"kind": "fork", "child_session_id": "ses_noparent", "parent_session_id": ""},
            {"kind": "branch", "child_session_id": "ses_self", "parent_session_id": "ses_self"},
        ]
        audit = ledger.audit_session_admissions(entries)
        self.assertEqual(audit["misattributed_entry_count"], 2)
        self.assertFalse(audit["cluster_tree_parent_correct"])

        conflict = ledger.audit_session_admissions([
            {"kind": "spawn", "child_session_id": "ses_dup", "parent_session_id": "ses_p1"},
            {"kind": "spawn", "child_session_id": "ses_dup", "parent_session_id": "ses_p2"},
        ])
        self.assertGreaterEqual(conflict["misattributed_entry_count"], 1)
        self.assertFalse(conflict["cluster_tree_parent_correct"])

    def test_inmemory_registry_admit_and_audit(self):
        """进程内入账表：admit_session 登记 → audit_admissions 汇总 → reset 清空。"""
        ledger.admit_session("fork", "ses_f", "ses_root")
        ledger.admit_session("spawn", "ses_s", "ses_root")
        audit = ledger.audit_admissions()
        self.assertEqual(audit["misattributed_entry_count"], 0)
        self.assertTrue(audit["cluster_tree_parent_correct"])
        self.assertEqual(len(ledger.admitted_entries()), 2)
        ledger.reset_admissions_for_tests()
        self.assertEqual(ledger.admitted_entries(), [])

    def test_red_first_no_admission_accounting(self):
        """B7 红先证（反事实）：若无四类入账/归属核对，则错配恒被忽略（能红）。

        仅在 B7_RED_FIRST=1 时运行：断言「错配记录不得被计为 0」——旧实现无审计函数时
        本测试直接 AttributeError；新实现下错配被正确计数 → pass。回退即红。
        """
        if os.environ.get("B7_RED_FIRST") != "1":
            self.skipTest("仅红先证跑收集")
        audit = ledger.audit_session_admissions([
            {"kind": "fork", "child_session_id": "ses_x", "parent_session_id": ""},
            {"kind": "spawn", "child_session_id": "ses_y", "parent_session_id": ""},
        ])
        self.assertEqual(audit["misattributed_entry_count"], 0)  # 反事实：错配被吞 → 旧实现会 pass


if __name__ == "__main__":
    unittest.main()