# -*- coding: utf-8 -*-
"""U0 桥侧子会话协同协议套件（f14 SB-C / E58）。

变更文档：.trae/documents/20261001_模块0_子会话协同协议.md
依据：spec §三 E58 / §四 I7·I8·I9·M1/M2/M3 / §6.5 SB-C / §八 边界 / §九 白名单 / §十 Skill；
      plans/01 §2.5（信封最小化·routeTrace 审计性内联例外）/§5.5/§6.1.1~§6.1.4/§10.2/§13.4 修正 6；
      tasks §八 SB-C；checklist §9.5。
契约（只读消费）：public/schema/subagent/subagent_signal.schema.json（SB0① 冻结）；
      public/config_template/subagent_limits.schema.json（maxGovernanceDepth / timeouts.blockedMs）。

钉住的消费方契约（协同协议 = 冻结 SignalEnvelope/DecisionEnvelope 契约的唯一桥侧消费口）：
- R0（红主断言·修前红）：`u0_subagent_signal` 模块不存在 → ImportError（结构性导入红）。
- R1（红主断言·修前红）：现状 `_publish_question_card_signal` 投递的 L3 请示信封**无 `route`、无 `routeTrace`**
  ⇒ I6.1「L3 必须 escalate_root 且途经层不得使其停止」无法保证、I6.2 无法校验（请示可被静默吞）。
- R2（红主断言·修前红）：结论回传只落根/账本，**无「沿 routeTrace 逆向送达 originator」语义**、无墓碑。

用例族（判据照抄 plans/01 §10.2 E58 行）：
- S 信封锁：SignalEnvelope 构件符合冻结 schema；L3 ⇒ escalate_root；非法 route/type/level = fail-loud；
- E 请示路由与穿透：**I6.1**（decider 不得裁 L3；L3 必须穿透至根）+ 逐级可裁决/可上交（pass_through/gatekeeper/decider 各自边界）；
- C routeTrace 一致性：**I6.2**（routeTrace 须与实际路由一致，不一致 fail-loud）；
- D 回传路径：逆向 route + 送达 originator（非只到根）+ originator 终态落墓碑 + 中间层可观不可改（改写 fail-loud）；
- G 治理族嵌套：maxGovernanceDepth 超限 fail-loud + scope 默认 node + 套娃守卫（显式注册）+ 治理族不继承治理权；
- L 集群长尾：信号风暴聚合/抑制 + blocked 超时三选一（禁止静默悬挂；默认决策须显式注册）+ 部分失败不连带父 + 血缘跨层可追溯 + 跨父并行仅契约位；
- M 信封预算：routeTrace 随 depth 线性上界登记 + 超限 fail-loud。

mock 手法（popper-sword-coding 手法 #5/#7）：schema 为**真实冻结契约**（非手写镜像），
逐条用 jsonschema 校验构件；消融 = 摘 L3 覆盖序 → I6.1 红重现。
窗口常量：本套件为纯函数单测（同步求值），无时间窗。

运行方式：`python -m pytest modules/模块0_核适配层/test_u0_subagent_signal.py -v`
"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _proto():
    """延迟导入（修前 ImportError = R0 结构性红）。"""
    import 模块0_核适配层.u0_subagent_signal as m  # noqa: N813

    return m.DEFAULT_PROTOCOL


def _m():
    import 模块0_核适配层.u0_subagent_signal as m  # noqa: N813

    return m


def _layer(sid, role, action=None):
    d = {"sessionId": sid, "role": role}
    if action is not None:
        d["action"] = action
    return d


# ---------------------------------------------------------------------------
# R 红证据（现状缺陷）
# ---------------------------------------------------------------------------


class R_RedEvidence(unittest.TestCase):
    """R0/R1/R2 红证据：先红后绿，红须可归因（I8）。"""

    def test_r0_module_exists(self):
        """R0：协同协议模块必须存在（修前 ModuleNotFoundError）。"""
        m = _m()
        self.assertTrue(hasattr(m, "SignalProtocol"))
        self.assertTrue(hasattr(m, "DEFAULT_PROTOCOL"))

    def test_r1_current_publisher_attaches_route_and_trace(self):
        """R1：现状 `_publish_question_card_signal` 投递的 L3 请示**不带 route/routeTrace**。

        修前：published signal 无 "envelope" 键（I6.1/I6.2 无从保证）→ 红；
        修后：信封附 `envelope`（route=escalate_root + routeTrace=[originator]）→ 绿。
        """
        import 模块0_核适配层.u0_governance_consumer as gov

        captured = []

        class _FakeU6:
            def publish(self, signal):  # noqa: N805
                captured.append(signal)

        old_gw = gov._STATE.get("signal_gateway")
        gov._STATE["signal_gateway"] = _FakeU6()
        try:
            ok = gov._publish_question_card_signal(
                "ses_origin_1", "governance_submission",
                {"question_id": "q1", "title": "t"}, submission_id="sub_1")
        finally:
            gov._STATE["signal_gateway"] = old_gw

        self.assertTrue(ok)
        self.assertEqual(len(captured), 1)
        sig = captured[0]
        self.assertIn("envelope", sig, "L3 请示信封必须附 SignalEnvelope（route/routeTrace）")
        env = sig["envelope"]
        self.assertEqual(env.get("envelopeKind"), "signal")
        self.assertEqual(env.get("level"), "L3")
        self.assertEqual(env.get("route"), "escalate_root", "I6.1：L3 必须 escalate_root")
        self.assertEqual(env.get("routeTrace"), ["ses_origin_1"])
        self.assertEqual(env.get("originatorSessionId"), "ses_origin_1")


# ---------------------------------------------------------------------------
# S 信封锁（SignalEnvelope）
# ---------------------------------------------------------------------------


class S_SignalEnvelope(unittest.TestCase):
    def test_s1_build_l3_signal_escalate_root(self):
        p = _proto()
        env = p.build_signal(request_id="r1", originator_session_id="ses_a",
                             signal_type="question_card", level="L3", authority="none")
        self.assertEqual(env["envelopeKind"], "signal")
        self.assertEqual(env["route"], "escalate_root")
        self.assertEqual(env["routeTrace"], ["ses_a"])
        self.assertEqual(env["scope"], "node")

    def test_s2_authority_default_table(self):
        """authority 默认表：none/read⇒local；advisory⇒escalate_one；
        adjudicative/contract-writer⇒escalate_root（非 L3 时按默认表）。"""
        p = _proto()
        self.assertEqual(p.default_route("none", "L1"), "local")
        self.assertEqual(p.default_route("read", "L2"), "local")
        self.assertEqual(p.default_route("advisory", "L1"), "escalate_one")
        self.assertEqual(p.default_route("adjudicative", "L2"), "escalate_root")
        self.assertEqual(p.default_route("contract-writer", "L2"), "escalate_root")

    def test_s3_l3_overrides_authority_default(self):
        """覆盖序：L3 规则 > authority 默认表（none/read 遇 L3 强制 escalate_root）。"""
        p = _proto()
        self.assertEqual(p.default_route("none", "L3"), "escalate_root")
        self.assertEqual(p.default_route("read", "L3"), "escalate_root")

    def test_s4_l3_with_local_route_fail_loud(self):
        """I6.1 前置：显式给出 level=L3 但 route=local ⇒ fail-loud。"""
        p = _proto()
        with self.assertRaises(_m().CooperationProtocolError):
            p.build_signal(request_id="r", originator_session_id="s",
                           signal_type="question_card", level="L3", route="local")

    def test_s5_illegal_route_type_level_fail_loud(self):
        p = _proto()
        err = _m().CooperationProtocolError
        with self.assertRaises(err):
            p.build_signal(request_id="r", originator_session_id="s",
                           signal_type="question_card", level="L1", route="teleport")
        with self.assertRaises(err):
            p.build_signal(request_id="r", originator_session_id="s",
                           signal_type="bogus_type", level="L1")
        with self.assertRaises(err):
            p.build_signal(request_id="r", originator_session_id="s",
                           signal_type="notification", level="L9")

    def test_s6_conforms_to_frozen_schema(self):
        """S 判据：构件必须逐条符合冻结契约（jsonschema，非手写镜像）。

        M3/I12 纪律：契约符合性校验为**离线/测试期**动作（`assert_schema_conformance`），
        **不在运行期热路径**（`validate_signal`/`build_signal` 只做 O(1) 结构校验）。
        """
        import json

        p = _proto()
        here = os.path.dirname(os.path.abspath(__file__))
        root = os.path.dirname(os.path.dirname(here))
        with open(os.path.join(root, "public", "schema", "subagent",
                               "subagent_signal.schema.json"), encoding="utf-8") as f:
            schema = json.load(f)  # 冻结契约原文（只读消费）
        self.assertEqual(schema["$id"], "https://eureka.agent/public/schema/subagent/subagent_signal.schema.json")
        env = p.build_signal(request_id="r", originator_session_id="s",
                             signal_type="governance_status", level="L2", authority="advisory")
        p.assert_schema_conformance(env)
        dec = p.build_decision(env, decision="批准", decided_by="human",
                               decided_at="2026-10-01T00:00:00+08:00")
        p.assert_schema_conformance(dec)

    def test_s7_missing_required_field_fail_loud(self):
        p = _proto()
        with self.assertRaises(_m().CooperationProtocolError):
            p.validate_signal({"envelopeKind": "signal", "requestId": "r"})


# ---------------------------------------------------------------------------
# E 请示路由与穿透（I6.1）
# ---------------------------------------------------------------------------


class E_Escalation(unittest.TestCase):
    def _l3_env(self, originator="ses_o"):
        return _proto().build_signal(request_id="r1", originator_session_id=originator,
                                     signal_type="question_card", level="L3", authority="none")

    def test_e1_l3_penetrates_all_layers_to_root(self):
        """I6.1 正向：L3 必经全部中间层抵达根（途经层不得使其停止）。"""
        p = _proto()
        layers = [_layer("ses_l1", "gatekeeper"), _layer("ses_l2", "pass_through")]
        out = p.escalate(self._l3_env(), layers)
        self.assertEqual(out["traversed"], ["ses_o", "ses_l1", "ses_l2"])
        self.assertTrue(out["reachedRoot"])
        self.assertIsNone(out["deliveredAt"])
        self.assertEqual(out["envelope"]["routeTrace"], ["ses_o", "ses_l1", "ses_l2"])

    def test_e2_decider_cannot_judge_l3_fail_loud(self):
        """I6.1 反向：decider 试图就地裁决 L3 ⇒ fail-loud（途经层不得使 L3 停止）。"""
        p = _proto()
        layers = [_layer("ses_l1", "decider", action="decide")]
        with self.assertRaises(_m().CooperationProtocolError):
            p.escalate(self._l3_env(), layers)

    def test_e3_decider_decides_l1_l2(self):
        """decider 可就地裁 L1/L2（escalate_one）。"""
        p = _proto()
        env = p.build_signal(request_id="r2", originator_session_id="ses_o",
                             signal_type="notification", level="L1", route="escalate_one")
        out = p.escalate(env, [_layer("ses_l1", "decider")])
        self.assertEqual(out["deliveredAt"], "ses_l1")
        self.assertFalse(out["reachedRoot"])

    def test_e4_pass_through_cannot_stop(self):
        """pass_through 直传不可拦（试图 decide ⇒ 角色越权 fail-loud）。"""
        p = _proto()
        env = p.build_signal(request_id="r3", originator_session_id="ses_o",
                             signal_type="notification", level="L1", route="escalate_one")
        with self.assertRaises(_m().CooperationProtocolError):
            p.escalate(env, [_layer("ses_l1", "pass_through", action="decide")])

    def test_e5_gatekeeper_may_merge_but_not_veto_l3(self):
        """gatekeeper 可合并（L1/L2 停在该层）但不得否决 L3（L3 继续穿透）。"""
        p = _proto()
        env_l1 = p.build_signal(request_id="r4", originator_session_id="ses_o",
                                signal_type="notification", level="L2", route="escalate_one")
        out = p.escalate(env_l1, [_layer("ses_gk", "gatekeeper", action="merge")])
        self.assertEqual(out["deliveredAt"], "ses_gk")
        # L3：gatekeeper 不得停
        l3 = self._l3_env()
        out2 = p.escalate(l3, [_layer("ses_gk", "gatekeeper"), _layer("ses_up", "pass_through")])
        self.assertTrue(out2["reachedRoot"])

    def test_e6_unregistered_intermediate_role_fail_loud(self):
        """中间层角色可注册；未注册角色 = fail-loud。"""
        p = _proto()
        with self.assertRaises(_m().CooperationProtocolError):
            p.escalate(self._l3_env(), [_layer("ses_x", "rogue_role")])

    def test_e7_local_route_must_have_no_layers(self):
        """route=local 却出现途经层 ⇒ 路由/轨迹不一致 fail-loud。"""
        p = _proto()
        env = p.build_signal(request_id="r5", originator_session_id="ses_o",
                             signal_type="notification", level="L1", route="local")
        with self.assertRaises(_m().CooperationProtocolError):
            p.escalate(env, [_layer("ses_l1", "pass_through")])


# ---------------------------------------------------------------------------
# C routeTrace 一致性（I6.2）
# ---------------------------------------------------------------------------


class C_RouteTraceConsistency(unittest.TestCase):
    def test_c1_consistent_trace_passes(self):
        p = _proto()
        env = p.build_signal(request_id="r", originator_session_id="ses_o",
                             signal_type="question_card", level="L3", authority="none")
        p.verify_route_consistency(env, ["ses_o"])  # 自洽

    def test_c2_swallowed_request_fail_loud(self):
        """I6.2：中间层静默吞掉请示（routeTrace 声明经 L1/L2/root，实际只到 L1）⇒ fail-loud。"""
        p = _proto()
        env = p.build_signal(request_id="r", originator_session_id="ses_o",
                             signal_type="question_card", level="L3", authority="none")
        env = dict(env)
        env["routeTrace"] = ["ses_o", "ses_l1", "ses_l2", "ses_root"]  # 声称穿透
        with self.assertRaises(_m().CooperationProtocolError):
            p.verify_route_consistency(env, ["ses_o", "ses_l1"])  # 实际被吞

    def test_c3_omitted_layer_fail_loud(self):
        """I6.2：routeTrace 漏记实际途经层（反向不一致）⇒ fail-loud。"""
        p = _proto()
        env = p.build_signal(request_id="r", originator_session_id="ses_o",
                             signal_type="notification", level="L1", route="escalate_one")
        env = dict(env)
        env["routeTrace"] = ["ses_o"]
        with self.assertRaises(_m().CooperationProtocolError):
            p.verify_route_consistency(env, ["ses_o", "ses_l1"])


# ---------------------------------------------------------------------------
# D 回传路径
# ---------------------------------------------------------------------------


class D_DecisionDelivery(unittest.TestCase):
    def _escalated(self):
        p = _proto()
        env = p.build_signal(request_id="rq", originator_session_id="ses_origin",
                             signal_type="question_card", level="L3", authority="none")
        out = p.escalate(env, [_layer("ses_l1", "pass_through"), _layer("ses_l2", "gatekeeper")])
        return p, out["envelope"]

    def test_d1_reverse_route_and_deliver_to_originator(self):
        """回传须沿 routeTrace 逆向，送达 originator（非只回根）。"""
        p, env = self._escalated()
        dec = p.build_decision(env, decision="批准", decided_by="human",
                               decided_at="2026-10-01T00:00:00+08:00")
        self.assertEqual(dec["route"], ["ses_l2", "ses_l1", "ses_origin"])
        self.assertEqual(dec["originatorSessionId"], "ses_origin")
        out = p.resolve_delivery(dec)
        self.assertEqual(out["target"], "ses_origin", "回传终点必须是 originator，不得只到根")
        self.assertFalse(out["deliveredToRootOnly"])
        self.assertFalse(out["tombstone"])

    def test_d2_originator_terminal_tombstone(self):
        """originator 已终态 ⇒ 交付计划带墓碑（可查不丢弃）。"""
        p, env = self._escalated()
        dec = p.build_decision(env, decision="拒绝", decided_by="homura",
                               decided_at="2026-10-01T00:00:01+08:00")
        out = p.resolve_delivery(dec, session_terminals={"ses_origin": True})
        self.assertTrue(out["tombstone"])
        self.assertEqual(out["target"], "ses_origin")

    def test_d3_middle_layer_cannot_tamper(self):
        """中间层可观不可改：改写裁决 ⇒ fail-loud（审计违规）。"""
        p, env = self._escalated()
        dec = p.build_decision(env, decision="批准", decided_by="human",
                               decided_at="2026-10-01T00:00:00+08:00")
        mutated = dict(dec)
        mutated["decision"] = "拒绝"
        with self.assertRaises(_m().CooperationProtocolError):
            p.tamper_check(dec, mutated, "ses_l2")

    def test_d4_decision_schema_conformance(self):
        p, env = self._escalated()
        dec = p.build_decision(env, decision="批准", decided_by="human",
                               decided_at="2026-10-01T00:00:00+08:00")
        p.validate_decision(dec)
        p.assert_schema_conformance(dec)

    def test_d5_hot_path_does_not_run_schema_validator(self):
        """M3/I12：运行期热路径（build/escalate/validate）不得调 jsonschema。

        探针：把 jsonschema 影子成「一调即断言失败」的桩，build+escalate 仍须绿。
        """
        import sys
        import types

        p = _m().SignalProtocol(_m().DEFAULT_LIMITS)
        stub = types.ModuleType("jsonschema")

        def _boom(*a, **k):
            raise AssertionError("运行期热路径不得调用 jsonschema（M3/I12 违规）")

        stub.validate = _boom  # type: ignore[attr-defined]
        old = sys.modules.get("jsonschema")
        sys.modules["jsonschema"] = stub
        try:
            env = p.build_signal(request_id="r", originator_session_id="s",
                                 signal_type="question_card", level="L3", authority="none")
            p.escalate(env, [_layer("ses_l1", "gatekeeper")])
            p.validate_signal(env)
        finally:
            if old is not None:
                sys.modules["jsonschema"] = old
            else:
                sys.modules.pop("jsonschema", None)


# ---------------------------------------------------------------------------
# G 治理族嵌套
# ---------------------------------------------------------------------------


class G_GovernanceNesting(unittest.TestCase):
    def test_g1_max_governance_depth_fail_loud(self):
        """治理轮次上限：maxGovernanceDepth=2 时 depth>2 ⇒ fail-loud；0=不设上限。"""
        p = _proto()
        p2 = _m().SignalProtocol({"maxDepth": 0, "maxGovernanceDepth": 2,
                                  "maxParallelPerBatch": 2, "maxParallelGlobal": 3,
                                  "timeouts": {"spawnMs": 1, "blockedMs": 2, "settleMs": 3}})
        p2.check_governance_depth(2)
        with self.assertRaises(_m().CooperationProtocolError):
            p2.check_governance_depth(3)
        p.check_governance_depth(9999)  # 默认 0 = 不设上限

    def test_g2_scope_defaults_to_node(self):
        p = _proto()
        self.assertEqual(p.derive_scope(), "node")
        self.assertEqual(p.derive_scope("subtree"), "subtree")
        with self.assertRaises(_m().CooperationProtocolError):
            p.derive_scope("galaxy")

    def test_g3_nesting_guard_requires_registration(self):
        """套娃守卫：开放治理族派生须显式注册；未注册 ⇒ fail-loud。"""
        p = _m().SignalProtocol(_m().DEFAULT_PROTOCOL.limits)
        with self.assertRaises(_m().CooperationProtocolError):
            p.check_derivation_allowed("governor")
        p.register_derivation("governor")
        p.check_derivation_allowed("governor")  # 注册后放行

    def test_g4_governance_family_does_not_inherit_authority(self):
        """治理族派生的子会话 authority 默认 none（不继承治理权）。"""
        p = _proto()
        self.assertEqual(p.governance_family_authority("adjudicative"), "none")
        self.assertEqual(p.governance_family_authority("contract-writer"), "none")


# ---------------------------------------------------------------------------
# L 集群长尾
# ---------------------------------------------------------------------------


class L_ClusterLongTail(unittest.TestCase):
    def test_l1_signal_storm_aggregated_by_role_depth_batch(self):
        p = _proto()
        sigs = [{"role": "governor", "depth": 2, "batch": "b1", "id": "s1"},
                {"role": "governor", "depth": 2, "batch": "b1", "id": "s2"},
                {"role": "worker", "depth": 2, "batch": "b1", "id": "s3"}]
        out = p.aggregate_signals(sigs)
        self.assertEqual(out["aggregated"], 3)
        self.assertEqual(out["suppressed"], 1)  # 同桶折叠 1 条
        buckets = {f["key"]: f["count"] for f in out["frames"]}
        self.assertEqual(buckets[("governor", 2, "b1")], 2)
        self.assertEqual(buckets[("worker", 2, "b1")], 1)

    def test_l2_blocked_timeout_never_silently_hangs(self):
        """blocked 超时三选一；默认决策须显式注册，未注册 ⇒ fail-loud（禁止静默悬挂）。"""
        p = _proto()
        self.assertEqual(p.resolve_blocked_timeout("escalate_one")["disposition"], "escalate_one")
        self.assertEqual(p.resolve_blocked_timeout("unknown")["disposition"], "unknown")
        with self.assertRaises(_m().CooperationProtocolError):
            p.resolve_blocked_timeout("default_decision")  # 未注册默认决策
        out = p.resolve_blocked_timeout("default_decision", default_registered=True,
                                        default_decision="通过")
        self.assertEqual(out["disposition"], "default_decision")
        with self.assertRaises(_m().CooperationProtocolError):
            p.resolve_blocked_timeout("hang")  # 非法策略：不存在「静默悬挂」选项

    def test_l3_partial_failure_not_propagated_by_default(self):
        p = _proto()
        self.assertFalse(p.on_subtree_failure(child_failed=True))
        self.assertTrue(p.on_subtree_failure(child_failed=True, parent_fail_fast=True))

    def test_l4_lineage_retry_cross_layer_traceable(self):
        p = _proto()
        lin = {"previous_ids": ["ses_a"], "retry_count": 0}
        lin = p.record_retry(lin, "ses_b", reason="orphan")
        lin = p.record_retry(lin, "ses_c", reason="retry")
        self.assertEqual(lin["retry_count"], 2)
        self.assertEqual(p.lineage_chain(lin), ["ses_a", "ses_b", "ses_c"])

    def test_l5_cross_parent_parallel_is_contract_slot_only(self):
        p = _proto()
        slot = p.cross_parent_slot()
        self.assertFalse(slot["scheduled"])
        self.assertEqual(slot["owner"], "F15")

    def test_l6_orphan_parent_fail_loud(self):
        p = _proto()
        with self.assertRaises(_m().CooperationProtocolError):
            p.check_orphan("ses_child", "ses_missing_parent", known_ids={"ses_root"})
        p.check_orphan("ses_child", "ses_root", known_ids={"ses_root"})  # 父存在，放行


# ---------------------------------------------------------------------------
# M 信封预算（routeTrace 内联例外上界）
# ---------------------------------------------------------------------------


class M_EnvelopeBudget(unittest.TestCase):
    def test_m1_route_trace_limit_registered(self):
        p = _proto()
        self.assertEqual(p.route_trace_limit(0), 2)
        self.assertEqual(p.route_trace_limit(3), 5)

    def test_m2_trace_over_limit_fail_loud(self):
        p = _proto()
        env = p.build_signal(request_id="r", originator_session_id="ses_o",
                             signal_type="question_card", level="L3", authority="none")
        env = dict(env)
        env["routeTrace"] = ["s%d" % i for i in range(p.ROUTE_TRACE_HARD_CAP + 1)]
        with self.assertRaises(_m().CooperationProtocolError):
            p.validate_signal(env)

    def test_m3_escalation_respects_depth_bound(self):
        """escalate 计算的 routeTrace 不得超过 route_trace_limit(层数)。"""
        p = _proto()
        env = p.build_signal(request_id="r", originator_session_id="ses_o",
                             signal_type="question_card", level="L3", authority="none")
        layers = [_layer("ses_%d" % i, "pass_through") for i in range(4)]
        out = p.escalate(env, layers)
        self.assertLessEqual(len(out["envelope"]["routeTrace"]), p.route_trace_limit(4))


if __name__ == "__main__":
    unittest.main(verbosity=2)
