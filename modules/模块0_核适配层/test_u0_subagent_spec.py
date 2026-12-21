# -*- coding: utf-8 -*-
"""U0 桥侧子会话四轴语义模型套件（f14 SB1 / E53）。

变更文档：.trae/documents/20261001_模块0_子会话四轴语义模型.md
依据：spec §四 I7~I12 + M1/M2/M3；§五 IV2；plans/01 §2（四轴）/§2.3（封闭枚举+unknown）/§2.4（元规则）/§9（遗留迁移）/§11（元规则自证三断言）。

钉住的消费方契约（桥侧 Spec 模型 = 契约 subagent_role_registry.schema.json 的唯一消费口）：
- R1（红主断言·修前红）：`u0_subagent_spec` 模块不存在 → ImportError；非法 role/authority/origin 无封闭校验（静默）。
- R2（红主断言·修前红）：缺省载荷被冒充为已知类别（渲染侧 `?? Homura/governance` 同源病灶）；
  本模型须给出「unknown 一等值 + 语义真空」，禁止冒充。
- R3（红主断言·修前红）：name 集合判类（现状 ≥5 处）须改为查表（role/authority）。

用例族：
- C 封闭枚举：合法四轴通过；非法 role/authority/origin / 越权组合 / 未登记组合 = fail-loud；
- U unknown 语义真空：可登记为合法降级态，但不享治理视觉/权限，必须中性标记；
- M 遗留迁移：kind∈{task,governance,authority,independent}→(origin,role,authority)；source→origin；name 仅 displayName；
- K 元规则自证三断言（plans/01 §11）；
- I10 抽象隔离（新 role + 新 authority 组合，不改判定代码，四层全生效）；
- I11 安全容错（未知 role / 畸形 parentId → 降级只读 + 局部 unknown，不崩溃、不冒充）；
- IV2 归属唯一（四轴非空且合法）；
- E 信封最小化（legacy 投影只含不可派生字段）。

mock 手法（popper-sword-coding 手法 #5/#7）：注册表 fixture 从**真实契约**
`public/config_template/subagent_role_registry.schema.json` 的 `defaults` 段派生（非手写镜像）。

窗口常量：本套件为纯函数单测（同步查表），无时间窗。

运行方式：`python modules/模块0_核适配层/test_u0_subagent_spec.py`（或 pytest）。
"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _spec():
    """延迟导入（修前 ImportError = R1 红）。"""
    import 模块0_核适配层.u0_subagent_spec as m  # noqa: N813

    return m


class C_Closure(unittest.TestCase):
    """C 注册表封闭性（非法值 fail-loud）。"""

    def test_c1_legal_axes_pass_and_meta_derived(self):
        m = _spec()
        s = m.build_spec(id="ses_c1", parent_id="ses_parent", origin="governance",
                         role="governor", authority="advisory")
        self.assertEqual(s["origin"], "governance")
        self.assertEqual(s["role"], "governor")
        self.assertEqual(s["authority"], "advisory")
        self.assertTrue(s["meta"]["visualMark"].startswith("mark:"), s["meta"])
        self.assertTrue(s["meta"]["displayName"])

    def test_c2_illegal_role_fail_loud(self):
        m = _spec()
        with self.assertRaises(m.SubagentSpecError):
            m.build_spec(id="ses", parent_id=None, origin="subagent",
                         role="bogus_role", authority="none")

    def test_c3_illegal_authority_fail_loud(self):
        m = _spec()
        with self.assertRaises(m.SubagentSpecError):
            m.build_spec(id="ses", parent_id=None, origin="governance",
                         role="reviewer", authority="root")

    def test_c4_illegal_origin_fail_loud(self):
        m = _spec()
        with self.assertRaises(m.SubagentSpecError):
            m.build_spec(id="ses", parent_id=None, origin="hacker",
                         role="worker", authority="none")

    def test_c5_unregistered_combination_fail_loud(self):
        """越权组合反例：(user, reviewer, adjudicative) 用户会话不得充当治理审查节点。"""
        m = _spec()
        with self.assertRaises(m.SubagentSpecError):
            m.build_spec(id="ses", parent_id="p", origin="user",
                         role="reviewer", authority="adjudicative")

    def test_c6_illegal_legacy_kind_fail_loud(self):
        m = _spec()
        with self.assertRaises(m.SubagentSpecError):
            m.resolve_legacy_kind("bogus_kind")

    def test_c7_empty_and_none_rejected(self):
        m = _spec()
        for bad in ("", None, 123):
            with self.assertRaises(m.SubagentSpecError):
                m.build_spec(id="ses", parent_id=None, origin="subagent",
                             role=bad, authority="none")


class U_UnknownSemantics(unittest.TestCase):
    """U unknown 一等值 + 语义真空。"""

    def test_u1_unknown_is_first_class_degraded(self):
        m = _spec()
        s = m.build_spec(id="ses_u", parent_id="p", origin="unknown",
                         role="unknown", authority="unknown")
        self.assertEqual(s["role"], "unknown")
        self.assertEqual(s["authority"], "unknown")

    def test_u2_unknown_no_governance_visual(self):
        """unknown 不享治理视觉：中性标记，且不得冒充已知类别。"""
        m = _spec()
        s = m.build_spec(id="ses_u", parent_id="p", origin="unknown",
                         role="unknown", authority="unknown")
        self.assertEqual(s["meta"]["visualMark"], "mark:neutral", s["meta"])
        self.assertNotIn("governance", s["meta"]["visualMark"])

    def test_u3_unknown_no_governance_authority(self):
        """unknown 不享治理权限：门控默认 route 不得升级到治理链；只读。"""
        m = _spec()
        self.assertEqual(m.authority_route("unknown"), "local")
        self.assertTrue(m.is_read_only_authority("unknown"))

    def test_u4_unknown_not_impersonates_known(self):
        """unknown 不得被默认映射为已知 role / authority。"""
        m = _spec()
        origin, role, auth = m.resolve_legacy_kind("unknown")
        self.assertEqual(origin, "unknown")
        self.assertEqual(role, "unknown")
        self.assertEqual(auth, "unknown")


class M_LegacyMigration(unittest.TestCase):
    """M 遗留迁移（plans/01 §9 表）。"""

    def test_m1_kind_mapping(self):
        m = _spec()
        self.assertEqual(m.resolve_legacy_kind("task"), ("subagent", "worker", "none"))
        self.assertEqual(m.resolve_legacy_kind("governance"), ("governance", "governor", "advisory"))
        self.assertEqual(m.resolve_legacy_kind("authority"), ("governance", "authorizer", "contract-writer"))
        self.assertEqual(m.resolve_legacy_kind("independent"), ("governance", "reviewer", "adjudicative"))

    def test_m2_kind_roundtrip(self):
        m = _spec()
        for kind in ("task", "governance", "authority", "independent"):
            o, r, a = m.resolve_legacy_kind(kind)
            self.assertEqual(m.legacy_kind_for(o, r, a), kind, "往返必须稳定（向后兼容）")

    def test_m3_source_to_origin(self):
        m = _spec()
        self.assertEqual(m.resolve_origin("user"), "user")
        self.assertEqual(m.resolve_origin("delegation"), "subagent")
        self.assertEqual(m.resolve_origin("governance"), "governance")
        self.assertEqual(m.resolve_origin("channel"), "channel")
        self.assertEqual(m.resolve_origin("test-bridge"), "internal")
        with self.assertRaises(m.SubagentSpecError):
            m.resolve_origin("hacker")

    def test_m4_name_is_display_only(self):
        """name 仅作 displayName：治理名不参与 role 判定（role 由 governance_type/kind 查表）。"""
        m = _spec()
        s = m.resolve_identity(name="Homura", governance_type="homura")
        self.assertEqual(s["role"], "governor")
        self.assertEqual(s["meta"]["displayName"], "Homura")
        # 反例：name 冒充——名字叫 GN-004 但无治理类型 ⇒ 不得判为 reviewer
        s2 = m.resolve_identity(name="GN-004")
        self.assertNotEqual(s2["role"], "reviewer")


class K_MetaRuleThreeAssertions(unittest.TestCase):
    """K 元规则自证三断言（plans/01 §11）。"""

    def test_k1_no_judgment_code_change_required(self):
        """断言1：新增 role 所需改动 = 纯数据（注册表）；判定函数族不新增 role 字面量分支。

        结构性证据：本模型四层访问口均由注册表数据驱动；构造扩展模型仅传数据，
        调用语法/函数体完全一致。
        """
        m = _spec()
        ext = m.SubagentModel(roles=m.DEFAULT_ROLES_WITH_FEDERATION,
                              legal_combinations=m.DEFAULT_COMBOS_WITH_FEDERATION,
                              authorities=m.DEFAULT_AUTHORITIES_WITH_FEDERATED,
                              origins=m.DEFAULT_ORIGINS)
        # 同一函数、同一调用形态 —— 仅数据不同
        self.assertIs(type(ext).derive_meta, type(m.DEFAULT_MODEL).derive_meta)

    def test_k2_four_layers_effective_for_new_role(self):
        """断言2：注册表加入新 role 后，四层（呈现/门控/审计/聚合）均生效。"""
        m = _spec()
        ext = m.SubagentModel(roles=m.DEFAULT_ROLES_WITH_FEDERATION,
                              legal_combinations=m.DEFAULT_COMBOS_WITH_FEDERATION,
                              authorities=m.DEFAULT_AUTHORITIES_WITH_FEDERATED,
                              origins=m.DEFAULT_ORIGINS)
        # 呈现层
        meta = ext.derive_meta("federation", "federated")
        self.assertEqual(meta["visualMark"], "mark:federation")
        # 门控层（放行/拒绝：合法组合矩阵求值）
        self.assertTrue(ext.is_legal_combination("internal", "federation", "federated"))
        # 审计层（审计投影：四轴全部来自注册表派生，无 name 判类）
        rec = ext.audit_record({"id": "ses", "origin": "internal", "role": "federation",
                                "authority": "federated", "depth": 1})
        self.assertEqual(rec["role"], "federation")
        self.assertEqual(rec["authority"], "federated")
        # 聚合层
        self.assertEqual(ext.aggregate_key({"role": "federation"}), "federation")

    def test_k3_closure_on_removal(self):
        """断言3：移除该 role 后，系统对该 role 的实例 fail-loud（封闭性）。"""
        m = _spec()
        with self.assertRaises(m.SubagentSpecError):
            m.build_spec(id="ses", parent_id="p", origin="internal",
                         role="federation", authority="federated")


class I10_AbstractIsolation(unittest.TestCase):
    """I10 元完备性自证（抽象隔离验证）。"""

    def test_i10_red_when_unregistered(self):
        """红侧：默认模型（未注册 federation）对新组合 fail-loud。"""
        m = _spec()
        with self.assertRaises(m.SubagentSpecError):
            m.DEFAULT_MODEL.build_spec(id="ses", parent_id="p", origin="internal",
                                       role="federation", authority="federated")

    def test_i10_green_when_registered_data_only(self):
        """绿侧：仅注册数据（不改判定代码）后，四层全部生效。"""
        m = _spec()
        ext = m.SubagentModel(roles=m.DEFAULT_ROLES_WITH_FEDERATION,
                              legal_combinations=m.DEFAULT_COMBOS_WITH_FEDERATION,
                              authorities=m.DEFAULT_AUTHORITIES_WITH_FEDERATED,
                              origins=m.DEFAULT_ORIGINS)
        s = ext.build_spec(id="ses_fed", parent_id="p", origin="internal",
                           role="federation", authority="federated")
        self.assertEqual(s["role"], "federation")
        self.assertTrue(ext.derive_meta("federation", "federated")["visualMark"])
        self.assertTrue(ext.is_legal_combination("internal", "federation", "federated"))
        self.assertEqual(ext.audit_record(s)["role"], "federation")
        self.assertEqual(ext.aggregate_key(s), "federation")


class I11_SafeDegradation(unittest.TestCase):
    """I11 安全容错边界（未知 role / 畸形 parentId）。"""

    def test_i11_unknown_role_no_crash_readonly(self):
        m = _spec()
        s = m.safe_resolve({"id": "ses", "parentId": "p", "role": "nonexistent_role",
                            "authority": "none", "origin": "subagent"})
        self.assertEqual(s["role"], "unknown")
        self.assertTrue(s["readOnly"])
        self.assertTrue(s["degraded"])

    def test_i11_malformed_parent_id_no_crash(self):
        m = _spec()
        for bad in (123, {"x": 1}, "  "):
            s = m.safe_resolve({"id": "ses", "parentId": bad, "role": "worker",
                                "authority": "none", "origin": "subagent"})
            self.assertTrue(s["degraded"], f"畸形 parentId={bad!r} 应显式降级")
            self.assertTrue(s["readOnly"])

    def test_i11_never_impersonates_on_missing_payload(self):
        m = _spec()
        s = m.safe_resolve({})
        self.assertEqual(s["role"], "unknown")
        self.assertEqual(s["authority"], "unknown")
        self.assertEqual(s["meta"]["visualMark"], "mark:neutral")

    def test_i11_no_global_crash_on_illegal(self):
        """safe_resolve 对任意垃圾输入都不抛异常（局部 unknown，不扩散）。"""
        m = _spec()
        for junk in (None, 42, [], {"role": object()}, {"origin": "x"}):
            m.safe_resolve(junk)  # 不得抛


class IV2_OwnershipUnique(unittest.TestCase):
    """IV2 归属唯一（四轴非空且合法）。"""

    def test_iv2_legal_spec_ok(self):
        m = _spec()
        s = m.build_spec(id="ses", parent_id="p", origin="subagent",
                         role="worker", authority="none")
        ok, reasons = m.ownership_ok(s)
        self.assertTrue(ok, reasons)

    def test_iv2_missing_axis_not_ok(self):
        m = _spec()
        ok, reasons = m.ownership_ok({"id": "", "parentId": None, "origin": "subagent",
                                      "role": "", "authority": "bogus"})
        self.assertFalse(ok)
        self.assertTrue(reasons)

    def test_iv2_sample_roles_with_legal_combo_are_legal(self):
        """采样：凡有合法组合登记的 role，四轴非空且合法（IV2 成立）。"""
        m = _spec()
        covered = {r for (_o, r, _a) in m.DEFAULT_MODEL.legal}
        for (o, r, a) in sorted(m.DEFAULT_MODEL.legal):
            spec = m.build_spec(id="ses", parent_id="p", origin=o, role=r, authority=a)
            ok, reasons = m.ownership_ok(spec)
            self.assertTrue(ok, f"{o}/{r}/{a} -> {reasons}")
        self.assertTrue(covered, "合法组合矩阵不得为空")

    def test_iv2_known_role_without_legal_combo_is_closed(self):
        """封闭性：已登记但无合法组合的 role（契约首轮 legalCombinations 未覆盖者，如 recorder/explorer）
        其 spawn 必须 fail-loud —— 这是契约封闭性的正确行为，非静默兜底。"""
        m = _spec()
        covered = {r for (_o, r, _a) in m.DEFAULT_MODEL.legal}
        uncovered = [r for r in m.DEFAULT_ROLES if r not in covered and r != "unknown"]
        for role in uncovered:
            entry = m.DEFAULT_ROLES[role]
            with self.assertRaises(m.SubagentSpecError):
                m.build_spec(id="ses", parent_id="p", origin=entry["allowedOrigins"][0],
                             role=role, authority=entry["defaultAuthority"])


class E_EnvelopeMinimization(unittest.TestCase):
    """E 信封最小化（legacy 投影只含不可派生字段，四轴不内联）。"""

    def test_e1_legacy_projection_only_unpersistable_fields(self):
        m = _spec()
        s = m.build_spec(id="ses", parent_id="p", origin="governance",
                         role="governor", authority="advisory")
        legacy = m.to_legacy_wire(s, name="Homura")
        self.assertEqual(set(legacy.keys()), {"name", "kind"})

    def test_e2_derive_only_no_io(self):
        """O(1) 查表：多次查表无副作用、无 IO（结构性断言 = 同输入同输出）。"""
        m = _spec()
        a = m.derive_meta("worker", "none")
        b = m.derive_meta("worker", "none")
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main(verbosity=2)
