# -*- coding: utf-8 -*-
"""f28 WP1 · 能力语义与幂等策略自测（机制层）。

运行：
    ``python -m pytest modules/模块3_控制面闸门/test_capability_semantics.py -q``
红先证：
    ``$env:F28_SEMANTICS_RED="1"; python -m pytest ... -k red_first -q``

测试内交叉核对说明
    本测试会 import ``模块0_核适配层.u0_session_capability_bridge`` 与
    ``u0_capability_ledger``，只为核对能力集合 / 本地能力路由 / C6 回放集合，
    属**测试交叉核对**；生产代码（``capability_semantics``）**不跨模块 import
    模块0**（I4 / 红线 5）。
"""

import dataclasses
import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块3_控制面闸门.capability_keys as keys  # noqa: E402
import 模块3_控制面闸门.capability_semantics as semantics  # noqa: E402
from 模块3_控制面闸门.capability_semantics import (  # noqa: E402
    IDEMPOTENCY_KINDS,
    KEY_SOURCE,
    SEMANTIC_VERSION,
    SEMANTICS,
)

# 测试交叉核对：生产不跨模块（仅测试读取桥层路由表 + C6 回放集合）。
import 模块0_核适配层.u0_session_capability_bridge as cap_bridge  # noqa: E402
import 模块0_核适配层.u0_capability_ledger as cap_ledger  # noqa: E402

RED = os.environ.get("F28_SEMANTICS_RED") == "1"

#: 分类快照（防静默改类；与 capability_keys 的 creative/target 断言互补）。
EXPECTED_KINDS = {
    "revert": "convergent",
    "unrevert": "natural",
    "compact": "replay",
    "fork": "creative",
    "title.update": "natural",
    "session.delete": "terminal",
    "message.delete": "terminal",
    "part.delete": "terminal",
    "part.update": "natural",
    "regenerate": "creative",
    "branch": "creative",
    "export": "local",
}


def _params_for(cap):
    """为某能力构造一组合法键参数（创造型带 requestID）。"""
    sem = semantics.semantics_for(cap)
    targets = ["t1", "t2"] if sem.requires_target else []
    request_id = "req_1" if sem.idempotency == "creative" else None
    return targets, request_id


class TestCoverage(unittest.TestCase):
    def test_exactly_twelve_no_missing_no_extra(self):
        table = {s.capability for s in semantics.all_capabilities()}
        self.assertEqual(len(semantics.all_capabilities()), 12)
        self.assertEqual(table, set(keys.CAPABILITIES))
        self.assertEqual(set(SEMANTICS), set(keys.CAPABILITIES))
        self.assertFalse(table - set(keys.CAPABILITIES))
        self.assertFalse(set(keys.CAPABILITIES) - table)

    def test_all_capabilities_order_matches_keys(self):
        order = tuple(s.capability for s in semantics.all_capabilities())
        self.assertEqual(order, keys.CAPABILITIES)

    def test_semantic_version_present(self):
        self.assertIsInstance(SEMANTIC_VERSION, str)
        self.assertRegex(SEMANTIC_VERSION, r"^\d+\.\d+\.\d+$")

    def test_semantics_for_each_and_unknown(self):
        for cap in keys.CAPABILITIES:
            sem = semantics.semantics_for(cap)
            self.assertEqual(sem.capability, cap)
            self.assertTrue(sem.eureka_semantic.strip())
            self.assertEqual(sem.key_source, KEY_SOURCE)
        with self.assertRaises(keys.UnknownCapabilityError):
            semantics.semantics_for("drop_database")


class TestClassificationConsistency(unittest.TestCase):
    def test_kind_values_are_controlled(self):
        for sem in semantics.all_capabilities():
            self.assertIn(sem.idempotency, IDEMPOTENCY_KINDS)
            self.assertEqual(sem.idempotency, EXPECTED_KINDS[sem.capability])

    def test_creative_matches_capability_keys(self):
        creative = {
            sem.capability
            for sem in semantics.all_capabilities()
            if sem.idempotency == "creative"
        }
        self.assertEqual(creative, set(keys.CREATIVE_CAPABILITIES))

    def test_requires_target_matches_capability_keys(self):
        required = {
            sem.capability
            for sem in semantics.all_capabilities()
            if sem.requires_target
        }
        self.assertEqual(required, set(keys._TARGET_REQUIRED))  # noqa: SLF001

    def test_replay_matches_c6_ledger(self):
        """C6 实现核对：replay 类 == 账本可回放集合 − 创造型（当前 = {compact}）。"""
        replay = {
            sem.capability
            for sem in semantics.all_capabilities()
            if sem.idempotency == "replay"
        }
        expected = set(cap_ledger.REPLAYABLE_CAPABILITIES) - set(
            keys.CREATIVE_CAPABILITIES
        )
        self.assertEqual(replay, expected)
        self.assertEqual(replay, {"compact"})
        self.assertIn("compact", cap_ledger.REPLAYABLE_CAPABILITIES)

    def test_revert_is_not_replayed_but_convergent(self):
        """C6 核对：revert 走核语义收敛，不纳入账本回放集合。"""
        sem = semantics.semantics_for("revert")
        self.assertEqual(sem.idempotency, "convergent")
        self.assertNotIn("revert", cap_ledger.REPLAYABLE_CAPABILITIES)

    def test_key_source_is_single_source(self):
        for sem in semantics.all_capabilities():
            self.assertEqual(sem.key_source, KEY_SOURCE)
            self.assertEqual(sem.key_source, semantics.KEY_SOURCE)

    def test_validate_semantics_green(self):
        self.assertIsNone(semantics.validate_semantics())


class TestBridgeCrossCheck(unittest.TestCase):
    """测试交叉核对：语义集合 == 桥层 ``CAPABILITY_ROUTES``（生产不跨模块）。"""

    def test_capability_set_equals_bridge_routes(self):
        self.assertEqual(
            {s.capability for s in semantics.all_capabilities()},
            set(cap_bridge.CAPABILITY_ROUTES),
        )
        self.assertEqual(set(cap_bridge.CAPABILITY_ROUTES), set(keys.CAPABILITIES))

    def test_local_capability_iff_no_kernel_route(self):
        for sem in semantics.all_capabilities():
            route = cap_bridge.CAPABILITY_ROUTES[sem.capability]
            self.assertEqual(
                sem.idempotency == "local",
                route["path"] is None,
                msg=f"{sem.capability}: local 分类与桥层无核路由不一致",
            )

    def test_export_is_the_only_local(self):
        local = {
            sem.capability
            for sem in semantics.all_capabilities()
            if sem.idempotency == "local"
        }
        self.assertEqual(local, {"export"})


class TestIdempotencyMechanism(unittest.TestCase):
    def test_same_input_twice_same_key(self):
        for cap in keys.CAPABILITIES:
            targets, request_id = _params_for(cap)
            first = semantics.derive_key(cap, "ses_1", targets, request_id)
            second = semantics.derive_key(cap, "ses_1", targets, request_id)
            self.assertEqual(first, second, msg=f"{cap}: 同输入两次键不一致")

    def test_derive_key_delegates_to_capability_keys(self):
        for cap in keys.CAPABILITIES:
            targets, request_id = _params_for(cap)
            self.assertEqual(
                semantics.derive_key(cap, "ses_1", targets, request_id),
                keys.idempotency_key(cap, "ses_1", targets, request_id),
                msg=f"{cap}: 键来源与 capability_keys 不一致（出现第二套拼串）",
            )

    def test_creative_different_request_id_different_key(self):
        for cap in keys.CREATIVE_CAPABILITIES:
            targets, _ = _params_for(cap)
            a = semantics.derive_key(cap, "ses_1", targets, "req_a")
            b = semantics.derive_key(cap, "ses_1", targets, "req_b")
            self.assertNotEqual(a, b, msg=f"{cap}: 不同 requestID 键相同")
            same = semantics.derive_key(cap, "ses_1", targets, "req_a")
            self.assertEqual(a, same, msg=f"{cap}: 同 requestID 未收敛")

    def test_missing_target_fail_closed_stable(self):
        for cap in sorted(keys._TARGET_REQUIRED):  # noqa: SLF001
            errors = []
            for _ in range(2):
                with self.assertRaises(ValueError) as ctx:
                    semantics.derive_key(cap, "ses_1", [], None)
                errors.append(str(ctx.exception))
            self.assertEqual(errors[0], errors[1], msg=f"{cap}: 报错不稳定")
            self.assertTrue(errors[0].strip(), msg=f"{cap}: 报错为空")

    def test_missing_request_id_fail_closed_stable(self):
        for cap in sorted(keys.CREATIVE_CAPABILITIES):
            targets, _ = _params_for(cap)
            errors = []
            for _ in range(2):
                with self.assertRaises(ValueError) as ctx:
                    semantics.derive_key(cap, "ses_1", targets, None)
                errors.append(str(ctx.exception))
            self.assertEqual(errors[0], errors[1], msg=f"{cap}: 报错不稳定")
            self.assertIn("request_id", errors[0])

    def test_non_creative_rejects_request_id(self):
        for cap in sorted(set(keys.CAPABILITIES) - set(keys.CREATIVE_CAPABILITIES)):
            targets, _ = _params_for(cap)
            with self.assertRaises(ValueError):
                semantics.derive_key(cap, "ses_1", targets, "req_x")

    def test_empty_session_rejected(self):
        with self.assertRaises(ValueError):
            semantics.derive_key("unrevert", "", [], None)


class TestValidateDetectsCorruption(unittest.TestCase):
    """绿跑内的判据区分力自查（红先证的反侧）。"""

    def _broken(self, mutate):
        table = dict(SEMANTICS)
        mutate(table)
        return table

    def test_missing_capability_raises(self):
        broken = {k: v for k, v in SEMANTICS.items() if k != "export"}
        with self.assertRaises(AssertionError):
            semantics.validate_semantics(broken)

    def test_extra_capability_raises(self):
        broken = dict(SEMANTICS)
        broken["drop_database"] = broken["export"]
        with self.assertRaises(AssertionError):
            semantics.validate_semantics(broken)

    def test_misclassified_creative_raises(self):
        def mutate(table):
            table["fork"] = dataclasses.replace(table["fork"], idempotency="natural")

        with self.assertRaises(AssertionError):
            semantics.validate_semantics(self._broken(mutate))

    def test_wrong_target_flag_raises(self):
        def mutate(table):
            table["compact"] = dataclasses.replace(
                table["compact"], requires_target=False
            )

        with self.assertRaises(AssertionError):
            semantics.validate_semantics(self._broken(mutate))

    def test_wrong_key_source_raises(self):
        def mutate(table):
            table["revert"] = dataclasses.replace(
                table["revert"], key_source="cap.revert:{sid}"
            )

        with self.assertRaises(AssertionError):
            semantics.validate_semantics(self._broken(mutate))


class TestRedFirst(unittest.TestCase):
    """两跑制 RED：注入语义缺失/分类错误后，故意断言「能通过」→ 期望 AssertionError。"""

    def test_red_first_missing_semantic(self):
        if not RED:
            self.skipTest("仅红先证跑")
        broken = {k: v for k, v in SEMANTICS.items() if k != "export"}
        # 反事实断言：坏语义若也能通过校验，说明判据无区分力。
        self.assertIsNone(semantics.validate_semantics(broken))

    def test_red_first_misclassification(self):
        if not RED:
            self.skipTest("仅红先证跑")
        broken = dict(SEMANTICS)
        broken["fork"] = dataclasses.replace(broken["fork"], idempotency="natural")
        # 反事实断言：分类错误必须被 validate_semantics 判红（AssertionError）。
        self.assertIsNone(semantics.validate_semantics(broken))


if __name__ == "__main__":
    unittest.main()
