# -*- coding: utf-8 -*-
"""U4 契约与校验器自测脚本（S3a Task 1 闭合判据验证）。

运行方式：在模块目录下执行 `python test_u4.py`（标准库 unittest，无需第三方依赖），
或 `python -m pytest modules/模块4_契约与校验器/test_u4.py -v`。

验证范围（对应 tasks.md Task 1 闭合判据）：
1. A1 契约冻结与版本化（freeze_contract）：
   - 初始冻结 → 1.0.0；MAJOR/MINOR/PATCH 递增各一例；
   - 冻结动作落 U1 治理事件日志（F-5 定案：event_type=permission_裁决、
     source=系统自动、decision 描述冻结动作——不新增事件枚举）；
   - 同名二次冻结 → ContractFreezeError；缺 contract_id / 版本号非法 → 抛错。
2. A2 契约遵从投影（validate_compliance）：
   - 契约写入保护：write 动作命中冻结契约 schema_ref → 阻断级 violation；
   - 断面闭合断言：status=已闭合 但 evidence_ref 为空 → 阻断级 violation；
   - 无违规 → compliant=True；contract_ref 未冻结 → ContractNotFoundError；
     actions 非 list → ComplianceCheckError。
3. C3 顺序约束：严格偏序违规 → 阻断；非严格依赖违规 → 警示；顺序正确 → 无违规。
4. B4 闭合判据实体校验：文件存在判据通过 / 实体缺失 → 阻断 / 判据类型非法 → 阻断。
5. B5 三段交接校验：交接不完整 → 阻断级 violation；完整 → 通过。
6. U4→U3 接线（F-1 定案）：ContractProtectionRule 注册进 U3 register_decision_rule
   后 evaluate 通路生效——写 public/ 契约路径 → deny；非保护路径 → allow；
   deny 落 U1（source=规则引擎，O-1 门槛①机械化证据）。
"""

import os
import sys
import unittest
import uuid
from datetime import datetime
from typing import Dict, List, Optional

# 以包方式导入（保证包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块4_契约与校验器 as u4  # noqa: E402
import 模块4_契约与校验器.u4_contract_validator as validator_mod  # noqa: E402
import 模块3_控制面闸门 as u3  # noqa: E402
import 模块3_控制面闸门.u3_control_plane_gate as gate  # noqa: E402


# ---- Mock ledger（满足 Ledger 协议：append） --------------------------------------


class _MockLedger:
    """满足 Ledger 协议的 mock：记录 append 收到的全部事件。"""

    def __init__(self) -> None:
        self.events: List[u4.GovernanceEvent] = []

    def append(self, event: u4.GovernanceEvent) -> None:
        self.events.append(event)


# ---- 工具 -------------------------------------------------------------------------


def _contract(**overrides: object) -> Dict[str, object]:
    """构造契约对象（A1 冻结对象；默认首次冻结形状）。"""
    base: Dict[str, object] = {
        "contract_id": "governance_event_log",
        "schema_ref": "public/schema/governance_event_log/governance_event_log.schema.json",
        "title": "治理事件日志条目",
    }
    base.update(overrides)
    return base


def _action(**overrides: object) -> Dict[str, object]:
    """构造执行动作（对齐核 permission 三元组）。"""
    base: Dict[str, object] = {
        "agent": "eureka",
        "action": "write",
        "resource": "public/schema/governance_event_log/governance_event_log.schema.json",
        "effect": "deny",
    }
    base.update(overrides)
    return base


def _checkpoint(**overrides: object) -> Dict[str, object]:
    """构造 checkpoint（对齐 cross_section_query_result.checkpoints[] 条目形状）。"""
    base: Dict[str, object] = {
        "id": "S3a:checkpoint-1",
        "status": "已闭合",
        "evidence_ref": "d:/eureka_agent/modules/模块4_契约与校验器/test_u4.py",
        "handover_sections": _handover(),
    }
    base.update(overrides)
    return base


def _handover(**overrides: object) -> Dict[str, object]:
    """构造 handover_sections v2.0.0 完整锚点（B5 校验对象）；传 None 表示缺该字段。"""
    defaults: Dict[str, object] = {
        "process": "已完成 Task 1",
        "handover_status": "已闭合",
        "final_result": {
            "verification_conclusion": "test_u4.py 全绿",
            "artifact_list": ["test_u4.py"],
            "content_fingerprint": "0" * 32,
        },
        "progress": "U4 契约层",
        "rationale": "B5 按新 schema 校验",
        "closed_items": ["契约冻结"],
        "open_items": ["S3b GN-004"],
        "undecided_items": ["闭合状态待审"],
        "next_steps": "S3b 接入",
        "fallback_points": ["S2 闭合点"],
        "decision_basis": "B5 格式对齐",
        "excluded_alternatives": ["二值状态降级"],
        "contract_version": "2.0.0",
        "closure_criteria": {
            "file_exists": ["test_u4.py"],
            "tests_passed": ["test_u4.py"],
            "review_records": ["GN-004 审查"],
        },
        "evidence_refs": ["evt_1"],
        "dependency_notes": "无前置依赖",
    }
    result: Dict[str, object] = {}
    for field, default in defaults.items():
        value = overrides.get(field, default)
        if value is not None:
            result[field] = value
    return result


def _set_cross_section(checkpoints: List[Dict[str, object]]) -> None:
    """注入 U2 断面提供器（A2/B5 比对落脚点）。"""
    u4.set_cross_section_provider(lambda: {"checkpoints": checkpoints})


def _is_iso_datetime_with_tz(value: object) -> bool:
    """timestamp 是否为 ISO 8601（可解析且含时区）。"""
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return False
    return parsed.utcoffset() is not None


def _is_uuid(value: object) -> bool:
    """id 是否为 RFC 4122 UUID 字符串。"""
    if not isinstance(value, str):
        return False
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True


# ---- 1. A1 契约冻结与版本化 --------------------------------------------------------


class TestFreezeContract(unittest.TestCase):
    """闭合判据：初始 1.0.0 + MAJOR/MINOR/PATCH 递增 + 冻结落 U1 + 抛错。"""

    def setUp(self) -> None:
        validator_mod._FREEZE_REGISTRY.clear()
        validator_mod._LEDGER = None
        validator_mod._CROSS_SECTION_PROVIDER = None

    def test_initial_freeze_returns_1_0_0(self) -> None:
        version = u4.freeze_contract(_contract())
        self.assertEqual(
            version,
            {"major": 1, "minor": 0, "patch": 0, "contract_id": "governance_event_log", "change_log": "initial"},
        )

    def test_major_bump(self) -> None:
        version = u4.freeze_contract(
            _contract(version="1.2.3", version_bump="major", title="字段删除/类型变更")
        )
        self.assertEqual(version["major"], 2)
        self.assertEqual(version["minor"], 0)
        self.assertEqual(version["patch"], 0)
        self.assertEqual(version["change_log"], "major")

    def test_minor_bump(self) -> None:
        version = u4.freeze_contract(
            _contract(version="1.2.3", version_bump="minor", title="新增可选字段")
        )
        self.assertEqual((version["major"], version["minor"], version["patch"]), (1, 3, 0))
        self.assertEqual(version["change_log"], "minor")

    def test_patch_bump(self) -> None:
        version = u4.freeze_contract(
            _contract(version="1.2.3", version_bump="patch", title="描述修正")
        )
        self.assertEqual((version["major"], version["minor"], version["patch"]), (1, 2, 4))
        self.assertEqual(version["change_log"], "patch")

    def test_freeze_events_land_in_u1(self) -> None:
        """F-5 定案：冻结动作落 U1——event_type=permission_裁决, source=系统自动。"""
        ledger = _MockLedger()
        u4.set_ledger(ledger)
        u4.freeze_contract(_contract(title="治理事件日志条目"))
        self.assertEqual(len(ledger.events), 1)
        event = ledger.events[0]
        self.assertEqual(event["event_type"], "permission_裁决")
        self.assertEqual(event["source"], "系统自动")
        self.assertIn("契约冻结", event["decision"])
        self.assertIn("1.0.0", event["decision"])
        self.assertEqual(event["checkpoint_ref"], "governance_event_log")
        self.assertEqual(event["closure_status"], "已闭合")
        self.assertTrue(_is_uuid(event["id"]))
        self.assertTrue(_is_iso_datetime_with_tz(event["timestamp"]))

    def test_freeze_without_ledger_does_not_raise(self) -> None:
        """ledger 未注入 → 冻结仍成功（仅告警不阻断，对齐 U2/U3 惯例）。"""
        version = u4.freeze_contract(_contract())
        self.assertEqual(version["major"], 1)

    def test_duplicate_freeze_raises(self) -> None:
        u4.freeze_contract(_contract())
        with self.assertRaises(u4.ContractFreezeError):
            u4.freeze_contract(_contract(version="1.0.0", version_bump="patch"))

    def test_missing_contract_id_raises(self) -> None:
        with self.assertRaises(u4.ContractFreezeError):
            u4.freeze_contract({"title": "无 id"})  # type: ignore[arg-type]

    def test_non_dict_contract_raises(self) -> None:
        with self.assertRaises(u4.ContractFreezeError):
            u4.freeze_contract("not-a-dict")  # type: ignore[arg-type]

    def test_invalid_version_raises(self) -> None:
        with self.assertRaises(u4.ContractFreezeError):
            u4.freeze_contract(_contract(version="abc", version_bump="patch"))

    def test_invalid_version_bump_raises(self) -> None:
        with self.assertRaises(u4.ContractFreezeError):
            u4.freeze_contract(_contract(version="1.0.0", version_bump="huge"))  # type: ignore[arg-type]


# ---- 2. A2 契约遵从投影 ------------------------------------------------------------


class TestValidateCompliance(unittest.TestCase):
    """闭合判据：遵从违规清单（契约写入保护 + 断面假闭合）/ 无违规 compliant。"""

    def setUp(self) -> None:
        validator_mod._FREEZE_REGISTRY.clear()
        validator_mod._LEDGER = None
        validator_mod._CROSS_SECTION_PROVIDER = None

    def test_contract_write_protection_violation(self) -> None:
        """A2 写入保护：write 命中冻结契约 schema_ref → 阻断级 violation。"""
        u4.freeze_contract(_contract())
        result = u4.validate_compliance(
            [_action()],  # write public/schema/governance_event_log/governance_event_log.schema.json
            "governance_event_log",
        )
        self.assertFalse(result["compliant"])
        self.assertEqual(result["verified_version"], "1.0.0")
        rule_refs = [v["rule_ref"] for v in result["violations"]]
        self.assertTrue(
            any(r.startswith("A2:governance_event_log:contract-immutable") for r in rule_refs),
            rule_refs,
        )
        block_violations = [v for v in result["violations"] if v["severity"] == "阻断"]
        self.assertTrue(block_violations)

    def test_absolute_resource_matches_schema_ref(self) -> None:
        """词法级匹配兼容绝对路径 resource（以 schema_ref 结尾）。"""
        u4.freeze_contract(_contract())
        result = u4.validate_compliance(
            [_action(resource="d:/eureka_agent/public/schema/governance_event_log/governance_event_log.schema.json")],
            "governance_event_log",
        )
        self.assertFalse(result["compliant"])

    def test_unrelated_write_no_violation(self) -> None:
        """写非契约承载文件 → 无 A2 违规（不干预其他路径）。"""
        u4.freeze_contract(_contract())
        result = u4.validate_compliance(
            [_action(resource="modules/模块4_契约与校验器/u4_contract_validator.py")],
            "governance_event_log",
        )
        self.assertTrue(result["compliant"])

    def test_cross_section_fake_closure_violation(self) -> None:
        """断面闭合断言：status=已闭合 但 evidence_ref 为空 → 阻断级 violation。"""
        u4.freeze_contract(_contract())
        _set_cross_section([_checkpoint(evidence_ref="")])
        result = u4.validate_compliance([], "governance_event_log")
        self.assertFalse(result["compliant"])
        self.assertTrue(
            any(
                v["rule_ref"].endswith("evidence-required")
                and v["severity"] == "阻断"
                for v in result["violations"]
            )
        )

    def test_compliant_when_no_violation(self) -> None:
        u4.freeze_contract(_contract())
        _set_cross_section([_checkpoint()])
        result = u4.validate_compliance(
            [_action(resource="modules/模块4_契约与校验器/u4_contract_validator.py")],
            "governance_event_log",
        )
        self.assertTrue(result["compliant"])
        self.assertEqual(result["violations"], [])

    def test_unknown_contract_ref_raises(self) -> None:
        with self.assertRaises(u4.ContractNotFoundError):
            u4.validate_compliance([], "no-such-contract")

    def test_non_list_actions_raises(self) -> None:
        u4.freeze_contract(_contract())
        with self.assertRaises(u4.ComplianceCheckError):
            u4.validate_compliance("not-a-list", "governance_event_log")  # type: ignore[arg-type]


# ---- 3. C3 顺序约束校验 ------------------------------------------------------------


class TestSequenceOrder(unittest.TestCase):
    """闭合判据：严格偏序违规 → 阻断；非严格依赖违规 → 警示；顺序正确 → 无违规。"""

    def setUp(self) -> None:
        validator_mod._FREEZE_REGISTRY.clear()
        validator_mod._LEDGER = None
        validator_mod._CROSS_SECTION_PROVIDER = None

    def _freeze_with_constraints(self, constraints: List[Dict[str, object]]) -> None:
        u4.freeze_contract(_contract(sequence_constraints=constraints))

    def test_strict_partial_order_violation_blocks(self) -> None:
        """严格偏序：after 先于 before 出现 → 阻断级 violation。"""
        self._freeze_with_constraints(
            [
                {
                    "before": "write:public/schema/a.schema.json",
                    "after": "write:public/schema/b.schema.json",
                    "strict": True,
                }
            ]
        )
        result = u4.validate_compliance(
            [
                _action(resource="public/schema/b.schema.json"),
                _action(resource="public/schema/a.schema.json"),
            ],
            "governance_event_log",
        )
        seq_violations = [v for v in result["violations"] if v["rule_ref"].startswith("C3:")]
        self.assertEqual(len(seq_violations), 1)
        self.assertEqual(seq_violations[0]["severity"], "阻断")

    def test_loose_dependency_violation_warns(self) -> None:
        """非严格依赖（strict=False）：违规 → 警示级 violation（标注风险不阻断）。"""
        self._freeze_with_constraints(
            [
                {
                    "before": "freeze:public/schema/c.schema.json",
                    "after": "validate:public/schema/c.schema.json",
                    "strict": False,
                }
            ]
        )
        result = u4.validate_compliance(
            [
                _action(action="validate", resource="public/schema/c.schema.json"),
                _action(action="freeze", resource="public/schema/c.schema.json"),
            ],
            "governance_event_log",
        )
        seq_violations = [v for v in result["violations"] if v["rule_ref"].startswith("C3:")]
        self.assertEqual(len(seq_violations), 1)
        self.assertEqual(seq_violations[0]["severity"], "警示")

    def test_correct_order_no_violation(self) -> None:
        self._freeze_with_constraints(
            [
                {
                    "before": "write:public/schema/a.schema.json",
                    "after": "write:public/schema/b.schema.json",
                    "strict": True,
                }
            ]
        )
        result = u4.validate_compliance(
            [
                _action(resource="public/schema/a.schema.json"),
                _action(resource="public/schema/b.schema.json"),
            ],
            "governance_event_log",
        )
        seq_violations = [v for v in result["violations"] if v["rule_ref"].startswith("C3:")]
        self.assertEqual(seq_violations, [])

    def test_constraint_action_missing_skipped(self) -> None:
        """约束涉及的动作为空（未参与本次比对）→ 不适用不违规。"""
        self._freeze_with_constraints(
            [
                {
                    "before": "write:public/schema/a.schema.json",
                    "after": "write:public/schema/b.schema.json",
                    "strict": True,
                }
            ]
        )
        result = u4.validate_compliance(
            [_action(resource="public/schema/b.schema.json")],
            "governance_event_log",
        )
        seq_violations = [v for v in result["violations"] if v["rule_ref"].startswith("C3:")]
        self.assertEqual(seq_violations, [])


# ---- 4. B4 闭合判据实体校验 --------------------------------------------------------


class TestClosureCriterion(unittest.TestCase):
    """闭合判据：文件存在判据通过 / 实体缺失阻断 / 判据类型非法阻断。"""

    def setUp(self) -> None:
        validator_mod._FREEZE_REGISTRY.clear()
        validator_mod._LEDGER = None
        validator_mod._CROSS_SECTION_PROVIDER = None

    def _freeze_with_criteria(
        self, criteria: List[Dict[str, object]], contract_id: str = "governance_event_log"
    ) -> None:
        u4.freeze_contract(_contract(contract_id=contract_id, closure_criteria=criteria))

    def test_existing_file_passes(self) -> None:
        """文件存在判据 → 实体存在通过（target 相对项目根解析）。"""
        self._freeze_with_criteria(
            [
                {
                    "criterion_type": "文件存在",
                    "target": "modules/模块4_契约与校验器/u4_contract_validator.py",
                }
            ]
        )
        result = u4.validate_compliance([], "governance_event_log")
        b4_violations = [v for v in result["violations"] if v["rule_ref"].startswith("B4:")]
        self.assertEqual(b4_violations, [])

    def test_missing_entity_blocks(self) -> None:
        """实体缺失（目标文件不存在）→ 阻断级 violation。"""
        self._freeze_with_criteria(
            [{"criterion_type": "文件存在", "target": "modules/模块4_契约与校验器/no_such_file.py"}]
        )
        result = u4.validate_compliance([], "governance_event_log")
        b4_violations = [v for v in result["violations"] if v["rule_ref"].startswith("B4:")]
        self.assertEqual(len(b4_violations), 1)
        self.assertEqual(b4_violations[0]["severity"], "阻断")

    def test_test_script_and_review_record_presence(self) -> None:
        """测试通过/审查记录判据：测试脚本存在 → 通过；审查文档缺失 → 阻断。"""
        self._freeze_with_criteria(
            [
                {"criterion_type": "测试通过", "target": "modules/模块4_契约与校验器/test_u4.py"},
                {"criterion_type": "审查记录", "target": "archive/epoch-1-trae/documents/20260813_S3a_U4契约层.md"},
            ]
        )
        result = u4.validate_compliance([], "governance_event_log")
        b4_violations = [v for v in result["violations"] if v["rule_ref"].startswith("B4:")]
        self.assertEqual(b4_violations, [])

        self._freeze_with_criteria(
            [{"criterion_type": "审查记录", "target": "archive/epoch-1-trae/documents/no_such_review.md"}],
            contract_id="review_doc",
        )
        result = u4.validate_compliance([], "review_doc")
        b4_violations = [v for v in result["violations"] if v["rule_ref"].startswith("B4:")]
        self.assertEqual(len(b4_violations), 1)
        self.assertEqual(b4_violations[0]["severity"], "阻断")

    def test_invalid_criterion_type_blocks(self) -> None:
        self._freeze_with_criteria([{"criterion_type": "魔法证据", "target": "x"}])
        result = u4.validate_compliance([], "governance_event_log")
        b4_violations = [v for v in result["violations"] if v["rule_ref"].startswith("B4:")]
        self.assertEqual(len(b4_violations), 1)
        self.assertEqual(b4_violations[0]["severity"], "阻断")


# ---- 5. B5 三段交接校验 ------------------------------------------------------------


class TestHandoverSections(unittest.TestCase):
    """闭合判据：交接不完整 → 阻断级 violation；完整 → 通过。"""

    def setUp(self) -> None:
        validator_mod._FREEZE_REGISTRY.clear()
        validator_mod._LEDGER = None
        validator_mod._CROSS_SECTION_PROVIDER = None

    def test_complete_handover_passes(self) -> None:
        u4.freeze_contract(_contract())
        _set_cross_section([_checkpoint()])
        result = u4.validate_compliance([], "governance_event_log")
        b5_violations = [v for v in result["violations"] if v["rule_ref"].startswith("B5:")]
        self.assertEqual(b5_violations, [])

    def test_missing_field_blocks(self) -> None:
        """三段缺失（process 缺）→ 阻断级 violation（B5 锚点结构完整性强制）。"""
        u4.freeze_contract(_contract())
        incomplete = _checkpoint(handover_sections=_handover(process=None))
        _set_cross_section([incomplete])
        result = u4.validate_compliance([], "governance_event_log")
        b5_violations = [v for v in result["violations"] if v["rule_ref"].startswith("B5:")]
        self.assertEqual(len(b5_violations), 1)
        self.assertEqual(b5_violations[0]["severity"], "阻断")
        self.assertIn("缺失字段", b5_violations[0]["message"])

    def test_empty_field_blocks(self) -> None:
        u4.freeze_contract(_contract())
        _set_cross_section([_checkpoint(handover_sections=_handover(final_result={}))])
        result = u4.validate_compliance([], "governance_event_log")
        b5_violations = [v for v in result["violations"] if v["rule_ref"].startswith("B5:")]
        self.assertEqual(len(b5_violations), 1)
        self.assertEqual(b5_violations[0]["severity"], "阻断")

    def test_invalid_status_blocks(self) -> None:
        """handover_status 非三值枚举（二值降级）→ 阻断。"""
        u4.freeze_contract(_contract())
        _set_cross_section([_checkpoint(handover_sections=_handover(handover_status="已完成"))])
        result = u4.validate_compliance([], "governance_event_log")
        b5_violations = [v for v in result["violations"] if v["rule_ref"].startswith("B5:")]
        self.assertEqual(len(b5_violations), 1)
        self.assertIn("非三值枚举", b5_violations[0]["message"])

    def test_validate_handover_sections_direct(self) -> None:
        """B5 函数级：完整 16 字段通过；非 dict / 缺字段不完整（复用 S2 校验语义）。"""
        self.assertTrue(u4.validate_handover_sections(_handover())["valid"])
        self.assertFalse(u4.validate_handover_sections(_handover(process=None))["valid"])
        result = u4.validate_handover_sections("not-a-dict")
        self.assertFalse(result["valid"])
        self.assertEqual(
            set(result["missing_fields"]), set(validator_mod._HANDOVER_FIELDS)
        )


# ---- 6. 校验器注册 ----------------------------------------------------------------


class TestRegisterValidator(unittest.TestCase):
    """闭合判据：注册入清单 / 缺 validate 方法抛错 / 重名抛错。"""

    def setUp(self) -> None:
        validator_mod._FREEZE_REGISTRY.clear()
        validator_mod._LEDGER = None
        validator_mod._CROSS_SECTION_PROVIDER = None
        validator_mod._VALIDATOR_REGISTRY.clear()
        validator_mod._VALIDATOR_REGISTRY.extend(validator_mod._BUILTIN_VALIDATORS)

    class _CustomValidator:
        name = "u4-test-custom"

        def validate(self, action: u4.Action, contract_ref: str) -> Optional[u4.Violation]:
            if action.get("resource") == "forbidden-resource":
                return u4.Violation(rule_ref="TEST:custom", message="自定义违规", severity="警示")
            return None

    def test_custom_validator_joined(self) -> None:
        u4.freeze_contract(_contract())
        u4.register_validator(self._CustomValidator())
        result = u4.validate_compliance(
            [_action(resource="forbidden-resource")], "governance_event_log"
        )
        self.assertTrue(
            any(v["rule_ref"] == "TEST:custom" for v in result["violations"])
        )

    def test_missing_validate_raises(self) -> None:
        with self.assertRaises(u4.ValidatorRegistrationError):
            u4.register_validator("not-a-validator")  # type: ignore[arg-type]

    def test_duplicate_name_raises(self) -> None:
        u4.register_validator(self._CustomValidator())
        with self.assertRaises(u4.ValidatorRegistrationError):
            u4.register_validator(self._CustomValidator())


# ---- 7. U4→U3 接线（F-1 定案） ----------------------------------------------------


class TestU3Wiring(unittest.TestCase):
    """闭合判据：ContractProtectionRule 注册进 register_decision_rule 后
    evaluate 通路生效——写 public/ 契约路径 → deny；非保护路径 → allow；
    deny 落 U1（source=规则引擎，O-1 门槛①机械化证据）。"""

    def setUp(self) -> None:
        validator_mod._FREEZE_REGISTRY.clear()
        validator_mod._LEDGER = None
        validator_mod._CROSS_SECTION_PROVIDER = None
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None

    def _context(self, **overrides: str) -> u3.ActionContext:
        base: u3.ActionContext = {
            "agent": "eureka",
            "action": "write",
            "resource": "public/schema/governance_event_log/governance_event_log.schema.json",
            "message": "test",
            "session_id": "sess-1",
            "request_id": "req-1",
        }
        base.update(overrides)
        return base

    def test_rule_registration_and_evaluate_path(self) -> None:
        """适配器注册后 evaluate 通路生效：保护路径 deny，非保护路径透传 allow。"""
        gate.register_decision_rule(u4.ContractProtectionRule())
        # 主链路和非治理代理写 public/ 都是 deny；人类批准须走 governance_submit。
        self.assertEqual(gate.evaluate(self._context()), "deny")
        self.assertEqual(gate.evaluate(self._context(agent="geass")), "deny")
        # 写非保护路径 → None（放弃裁决）→ 透传 allow
        self.assertEqual(gate.evaluate(self._context(resource="modules/x.py")), "allow")
        # 非 write 动作 → None → 透传 allow
        self.assertEqual(gate.evaluate(self._context(action="read", resource="public/x")), "allow")

    def test_without_rule_passthrough_allow(self) -> None:
        """未注册规则 → 透传档 allow（保护语义由已注册规则和核 Madoka 规则承担）。"""
        self.assertEqual(
            gate.evaluate(self._context(resource="modules/x.py")), "allow"
        )
        self.assertEqual(gate.evaluate(self._context()), "allow")

    def test_deny_lands_in_u1_as_rule_engine(self) -> None:
        """O-1 门槛①机械化证据：deny 落 U1（event_type=permission_裁决, source=规则引擎）。

        非主链路 agent 写 public/ → E4 不升级，deny 保持并落 U1。
        """
        ledger = _MockLedger()
        gate.set_ledger(ledger)  # type: ignore[arg-type]
        gate.register_decision_rule(u4.ContractProtectionRule())
        outcome = gate.evaluate(self._context(agent="subagent-x"))
        self.assertEqual(outcome, "deny")
        self.assertTrue(ledger.events)
        event = ledger.events[-1]
        self.assertEqual(event["event_type"], "permission_裁决")
        self.assertEqual(event["source"], "规则引擎")
        self.assertEqual(event["decision"], "deny")

    def test_duplicate_rule_registration_raises(self) -> None:
        gate.register_decision_rule(u4.ContractProtectionRule())
        with self.assertRaises(u3.RuleRegistrationError):
            gate.register_decision_rule(u4.ContractProtectionRule())


if __name__ == "__main__":
    unittest.main(verbosity=2)
