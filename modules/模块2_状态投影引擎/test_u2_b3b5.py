# -*- coding: utf-8 -*-
"""U2 三值闭合判定（B3）+ 三段交接校验（B5）自测（S2 Task 3 填肉）。

运行方式：在模块目录下执行 `python test_u2_b3b5.py`。

验证范围（对应 tasks.md Task 3 闭合判据）：
1. evaluate_closure（B3 三值闭合判定）：
   - 无 GN-004 审查结论 → 判定为"当前不可判定"（S2 阶段正确行为）；
   - agent 声称完成（checkpoint.status=已闭合）但无审查结论 → 仍判定
     "当前不可判定"而非"已闭合"（S2 红线验证）；
   - GN-004 结论输入位：通过/警示放行 → 已闭合；HARD_BLOCK/SOFT_BLOCK →
     未闭合；结论枚举非法 → ValueError；
   - 三值枚举禁止降级为二值。
2. validate_handover_sections（B5 三段交接校验，S3a Task 8 深化为 v2.0.0 16 字段）：
   - 完整 16 字段锚点 → 通过；各字段缺失/空值/类型不匹配 → 不完整；
   - handover_status 非三值枚举 → 标记 invalid_status（禁止二值降级）；
   - 非 dict 输入 → 不完整；strict_schema=True 时 jsonschema 对齐校验。
3. evaluate_and_validate（B3×B5 联动）：
   - 闭合判定与三段交接校验同步执行；交接不完整 → "交接不完整"标记落入
     U1 日志（mock ledger append 断言，event_type=状态_标注）。
4. log_handover_incomplete（B5 落账链路）：
   - 事件字段正确（id=UUID、timestamp=ISO 8601 含时区、source=系统自动）；
   - ledger 未注入 → 降级不抛错。
5. handover_sections v2.0.0 schema 机械化校验（jsonschema）：完整锚点通过、
   缺必填字段/枚举非法/契约版本非法/final_result 内部缺失 → 报错。
"""

import copy
import json
import os
import sys
import unittest
import uuid
from datetime import datetime
from typing import Dict, List, Optional

import jsonschema

# 以包方式导入（保证包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块2_状态投影引擎 as u2  # noqa: E402
import 模块2_状态投影引擎.u2_state_projection as projection  # noqa: E402
import 模块2_状态投影引擎.u2_closure_validation as closure_validation  # noqa: E402


# ---- Mock ledger（满足 Ledger 协议：replay + append） ---------------------------


class _MockAppendingLedger:
    """满足 Ledger 协议（replay + append）的 mock：记录 append 收到的全部事件。"""

    def __init__(self) -> None:
        self.appended: List[u2.GovernanceEvent] = []

    def replay(self, checkpoint_ref: str) -> List[u2.GovernanceEvent]:
        return []

    def append(self, event: u2.GovernanceEvent) -> None:
        self.appended.append(event)


# ---- 工具 -----------------------------------------------------------------------


def _checkpoint(
    checkpoint_id: str = "S2:start", status: str = "当前不可判定"
) -> u2.CheckpointStatus:
    """构造满足 CheckpointStatus 形状的 checkpoint（B3 被判定对象）。"""
    return u2.CheckpointStatus(
        id=checkpoint_id,
        status=status,
        evidence_ref="evt_1",
        handover_sections=u2.HandoverSections(
            process="p",
            handover_status=status,
            final_result=u2.FinalResult(
                verification_conclusion="r",
                artifact_list=["a"],
                content_fingerprint="0" * 32,
            ),
            progress="p",
            rationale="r",
            closed_items=["a"],
            open_items=["a"],
            undecided_items=["a"],
            next_steps="n",
            fallback_points=["a"],
            decision_basis="d",
            excluded_alternatives=["a"],
            contract_version="2.0.0",
            closure_criteria=u2.ClosureCriteria(
                file_exists=["f"], tests_passed=["t"], review_records=["r"]
            ),
            evidence_refs=["e"],
            dependency_notes="d",
        ),
    )


def _gn004_conclusion(
    conclusion: str = "通过",
    evidence: Optional[List[str]] = None,
    affected_items: Optional[List[str]] = None,
) -> u2.Gn004ReviewConclusion:
    """构造满足 Gn004ReviewConclusion 形状的审查结论（B3 结论输入位）。"""
    return u2.Gn004ReviewConclusion(
        conclusion=conclusion,
        evidence=list(evidence or []),
        affected_items=list(affected_items or []),
    )


def _handover_sections(**overrides: object) -> Dict[str, object]:
    """构造 handover_sections v2.0.0 完整锚点（B5 校验对象）；传 None 表示缺该字段。"""
    defaults: Dict[str, object] = {
        "process": "已完成 Task 1-3",
        "handover_status": "未闭合",
        "final_result": {
            "verification_conclusion": "34 例全过",
            "artifact_list": ["test_u2_b3b5.py"],
            "content_fingerprint": "0" * 32,
        },
        "progress": "Task 3 B5 校验",
        "rationale": "三段交接深化校验",
        "closed_items": ["B3 闭合判定完成"],
        "open_items": ["GN-004 未立起"],
        "undecided_items": ["闭合状态待审"],
        "next_steps": "S3b 接入 GN-004",
        "fallback_points": ["S2 闭合点"],
        "decision_basis": "B5 格式对齐",
        "excluded_alternatives": ["二值状态降级"],
        "contract_version": "2.0.0",
        "closure_criteria": {
            "file_exists": ["test_u2_b3b5.py"],
            "tests_passed": ["test_u2_b3b5.py"],
            "review_records": ["S2 闭合审查"],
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


def _is_iso_datetime_with_tz(value: object) -> bool:
    """timestamp 是否为 ISO 8601（可解析且含时区）。"""
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return False
    return parsed.tzinfo is not None


# ---- 1. evaluate_closure（B3 三值闭合判定） --------------------------------------


class TestEvaluateClosure(unittest.TestCase):
    """2026-11-16：GN-004 不再参与闭合；evaluate_closure 只做结构校验并保守返回不可判定。"""

    def test_no_gn004_defaults_undecided(self) -> None:
        result = u2.evaluate_closure(_checkpoint())
        self.assertEqual(result, "当前不可判定")

    def test_claimed_complete_stays_undecided(self) -> None:
        """agent 声称完成不构成闭合依据；GN-004 也不参与。"""
        claimed = _checkpoint(checkpoint_id="S2:步1", status="已闭合")
        result = u2.evaluate_closure(claimed)
        self.assertEqual(result, "当前不可判定")

    def test_result_within_three_values(self) -> None:
        self.assertIn(u2.evaluate_closure(_checkpoint()), {"已闭合", "未闭合", "当前不可判定"})

    def test_invalid_checkpoint_raises(self) -> None:
        """checkpoint 非 dict / 空 dict → ValueError。"""
        with self.assertRaises(ValueError):
            u2.evaluate_closure(None)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            u2.evaluate_closure({})
        with self.assertRaises(ValueError):
            u2.evaluate_closure("S2:start")  # type: ignore[arg-type]


# ---- 2. validate_handover_sections（B5 三段交接校验） -----------------------------


class TestValidateHandoverSections(unittest.TestCase):
    """闭合判据 3.2：三段必须全部非空、handover_status 必须为三值枚举、格式对齐。"""

    def test_complete_sections_valid(self) -> None:
        """完整三段（非空字符串 + 三值枚举）→ valid=True。"""
        result = u2.validate_handover_sections(_handover_sections())
        self.assertTrue(result["valid"])
        self.assertEqual(result["missing_fields"], [])
        self.assertEqual(result["empty_fields"], [])
        self.assertFalse(result["invalid_status"])

    def test_missing_process(self) -> None:
        """缺失 process → 不完整，missing 含 process。"""
        result = u2.validate_handover_sections(_handover_sections(process=None))
        self.assertFalse(result["valid"])
        self.assertIn("process", result["missing_fields"])

    def test_missing_handover_status(self) -> None:
        """缺失 handover_status → 不完整。"""
        result = u2.validate_handover_sections(_handover_sections(handover_status=None))
        self.assertFalse(result["valid"])
        self.assertIn("handover_status", result["missing_fields"])

    def test_missing_final_result(self) -> None:
        """缺失 final_result → 不完整。"""
        result = u2.validate_handover_sections(_handover_sections(final_result=None))
        self.assertFalse(result["valid"])
        self.assertIn("final_result", result["missing_fields"])

    def test_empty_string_field(self) -> None:
        """字段为空字符串 → 不完整，empty 含该字段。"""
        result = u2.validate_handover_sections(_handover_sections(process=""))
        self.assertFalse(result["valid"])
        self.assertIn("process", result["empty_fields"])

    def test_whitespace_only_field(self) -> None:
        """字段为全空白 → 视为空，不完整。"""
        result = u2.validate_handover_sections(_handover_sections(process="   "))
        self.assertFalse(result["valid"])
        self.assertIn("process", result["empty_fields"])

    def test_empty_final_result_container(self) -> None:
        """final_result 为空 dict（空容器）→ 视为空，不完整。"""
        result = u2.validate_handover_sections(_handover_sections(final_result={}))
        self.assertFalse(result["valid"])
        self.assertIn("final_result", result["empty_fields"])

    def test_non_string_field(self) -> None:
        """字段非字符串 → 不完整：None 视为字段缺失（missing），数字/list/dict
        视为非字符串空值（empty）。"""
        # None → 字段缺失
        result = u2.validate_handover_sections(_handover_sections(process=None))
        self.assertFalse(result["valid"])
        self.assertIn("process", result["missing_fields"])
        # 非字符串值（数字/list/dict）→ 非字符串，视为空值
        for bad_value in (123, ["a"], {"x": 1}):
            result = u2.validate_handover_sections(
                _handover_sections(process=bad_value)
            )
            self.assertFalse(result["valid"], f"process={bad_value!r} 应不完整")
            self.assertIn("process", result["empty_fields"])

    def test_invalid_status_enum_marks_invalid_status(self) -> None:
        """handover_status 非三值枚举（如"已完成"二值降级）→ invalid_status=True。"""
        result = u2.validate_handover_sections(_handover_sections(handover_status="已完成"))
        self.assertFalse(result["valid"])
        self.assertTrue(result["invalid_status"])

    def test_three_value_enum_all_accepted(self) -> None:
        """handover_status 三值枚举各自通过校验。"""
        for status in ("已闭合", "未闭合", "当前不可判定"):
            result = u2.validate_handover_sections(
                _handover_sections(handover_status=status)
            )
            self.assertTrue(result["valid"], f"status={status!r} 应通过校验")

    def test_non_dict_input(self) -> None:
        """输入非 dict（None/str/list）→ 不完整，missing 为全部 16 必填字段。"""
        for bad in (None, "text", ["a", "b"], 42):
            result = u2.validate_handover_sections(bad)
            self.assertFalse(result["valid"])
            self.assertEqual(
                set(result["missing_fields"]),
                set(closure_validation._HANDOVER_FIELDS),
            )

    def test_strict_schema_complete_valid(self) -> None:
        """strict_schema=True + 完整三段 → jsonschema 对齐校验无错误。"""
        result = u2.validate_handover_sections(_handover_sections(), strict_schema=True)
        self.assertTrue(result["valid"])
        self.assertEqual(result["errors"], [])

    def test_strict_schema_missing_field_reports_errors(self) -> None:
        """strict_schema=True + 缺字段 → errors 非空（对齐 handover_sections definition）。"""
        result = u2.validate_handover_sections(
            _handover_sections(final_result=None), strict_schema=True
        )
        self.assertFalse(result["valid"])
        self.assertTrue(result["errors"], "缺字段时应报告 schema 对齐错误")

    def test_strict_schema_invalid_status_reports_errors(self) -> None:
        """strict_schema=True + 枚举非法 → errors 非空（definition enum 约束）。"""
        result = u2.validate_handover_sections(
            _handover_sections(handover_status="已完成"), strict_schema=True
        )
        self.assertFalse(result["valid"])
        self.assertTrue(result["errors"], "枚举非法时应报告 schema 对齐错误")


# ---- 2.5 handover_sections v2.0.0 schema 机械化校验（S3a Task 8） -------------


class TestHandoverSchemaV2(unittest.TestCase):
    """handover_sections v2.0.0 schema 机械化校验（jsonschema，任务 8.5）。

    覆盖验证判据「锚点 schema 含全部必需字段」：完整 16 字段锚点通过；
    缺任一必填字段 / final_result 内部缺失 / closure_criteria 内部缺失 /
    枚举非法 / 契约版本非法 → 报错；dependency_notes 数组形式（O-ANCHOR-05
    轻量化）合法。
    """

    @classmethod
    def setUpClass(cls) -> None:
        schema_path = os.path.join(
            _PACKAGE_ROOT, "..", "public", "schema", "stage_seam_contract.schema.json"
        )
        with open(schema_path, encoding="utf-8") as fh:
            contract = json.load(fh)
        cls.validator = jsonschema.Draft7Validator(
            contract["definitions"]["handover_sections"]
        )

    def test_complete_anchor_valid(self) -> None:
        """完整 16 字段锚点 → 无 schema 错误。"""
        errors = list(self.validator.iter_errors(_handover_sections()))
        self.assertEqual(errors, [])

    def test_missing_required_field_reports_error(self) -> None:
        """缺任一必填字段（如 decision_basis）→ 报错。"""
        hs = _handover_sections(decision_basis=None)
        errors = list(self.validator.iter_errors(hs))
        self.assertTrue(errors)
        self.assertIn("decision_basis", str(errors[0].message))

    def test_final_result_inner_missing_reports_error(self) -> None:
        """final_result 内部缺 content_fingerprint → 报错。"""
        hs = _handover_sections()
        del hs["final_result"]["content_fingerprint"]  # type: ignore[index]
        errors = list(self.validator.iter_errors(hs))
        self.assertTrue(errors)
        self.assertIn("content_fingerprint", str(errors[0].message))

    def test_closure_criteria_inner_missing_reports_error(self) -> None:
        """closure_criteria 内部缺 tests_passed → 报错。"""
        hs = _handover_sections()
        del hs["closure_criteria"]["tests_passed"]  # type: ignore[index]
        errors = list(self.validator.iter_errors(hs))
        self.assertTrue(errors)
        self.assertIn("tests_passed", str(errors[0].message))

    def test_invalid_status_enum_reports_error(self) -> None:
        """handover_status 非三值枚举（二值降级）→ 报错。"""
        errors = list(
            self.validator.iter_errors(_handover_sections(handover_status="已完成"))
        )
        self.assertTrue(errors)

    def test_invalid_contract_version_reports_error(self) -> None:
        """contract_version 非语义版本号 → 报错。"""
        errors = list(
            self.validator.iter_errors(_handover_sections(contract_version="2"))
        )
        self.assertTrue(errors)

    def test_dependency_notes_array_form_valid(self) -> None:
        """O-ANCHOR-05 轻量化：dependency_notes 数组形式合法。"""
        errors = list(
            self.validator.iter_errors(
                _handover_sections(dependency_notes=["前置：A", "前置：B"])
            )
        )
        self.assertEqual(errors, [])


# ---- 3. evaluate_and_validate（B3×B5 联动） --------------------------------------


class TestEvaluateAndValidate(unittest.TestCase):
    """闭合判据 3.3：checkpoint 信号触发闭合判定时同步校验三段交接；不完整落 U1。"""

    def setUp(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()
        projection._LEDGER = None

    def tearDown(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()

    def test_undecided_with_complete_handover_no_append(self) -> None:
        """无审查结论 + 三段交接完整 → 当前不可判定 + valid=True + 无落账。"""
        ledger = _MockAppendingLedger()
        u2.set_ledger(ledger)
        result = u2.evaluate_and_validate(
            _checkpoint(checkpoint_id="S2:start"), _handover_sections()
        )
        self.assertEqual(result["checkpoint_ref"], "S2:start")
        self.assertEqual(result["closure_status"], "当前不可判定")
        self.assertTrue(result["validation"]["valid"])
        self.assertEqual(ledger.appended, [], "三段交接完整时不落账")

    def test_incomplete_handover_appends_ledger(self) -> None:
        """三段交接不完整（缺 final_result）→ valid=False + "交接不完整"落入 U1。"""
        ledger = _MockAppendingLedger()
        u2.set_ledger(ledger)
        result = u2.evaluate_and_validate(
            _checkpoint(checkpoint_id="S2:步1"), _handover_sections(final_result=None)
        )
        self.assertFalse(result["validation"]["valid"])
        self.assertEqual(len(ledger.appended), 1)
        appended = ledger.appended[0]
        self.assertEqual(appended["event_type"], "状态_标注")
        self.assertEqual(appended["checkpoint_ref"], "S2:步1")
        self.assertEqual(appended["closure_status"], "当前不可判定")
        self.assertEqual(appended["source"], "系统自动")
        self.assertIn("交接不完整", appended["decision"])

    def test_invalid_status_appends_ledger(self) -> None:
        """handover_status 二值降级（"已完成"）→ 不完整并落账。"""
        ledger = _MockAppendingLedger()
        u2.set_ledger(ledger)
        result = u2.evaluate_and_validate(
            _checkpoint(checkpoint_id="S2:步2"),
            _handover_sections(handover_status="已完成"),
        )
        self.assertFalse(result["validation"]["valid"])
        self.assertTrue(result["validation"]["invalid_status"])
        self.assertEqual(len(ledger.appended), 1)

    def test_complete_handover_without_gn004_stays_undecided(self) -> None:
        """2026-11-16：三段交接完整但无锚点/人类裁决输入 → 仍“当前不可判定”；GN-004 不参与。"""
        ledger = _MockAppendingLedger()
        u2.set_ledger(ledger)
        result = u2.evaluate_and_validate(
            _checkpoint(checkpoint_id="S2:步3"),
            _handover_sections(),
        )
        self.assertEqual(result["closure_status"], "当前不可判定")
        self.assertTrue(result["validation"]["valid"])
        self.assertEqual(ledger.appended, [])

    def test_incomplete_handover_without_ledger_degrades(self) -> None:
        """ledger 未注入 + 三段交接不完整 → 不抛错（落账降级不阻断）。"""
        result = u2.evaluate_and_validate(
            _checkpoint(checkpoint_id="S2:步4"), _handover_sections(process=None)
        )
        self.assertFalse(result["validation"]["valid"])

    def test_appended_event_well_formed(self) -> None:
        """落账事件结构良好：id 为 UUID、timestamp 为 ISO 8601 含时区。"""
        ledger = _MockAppendingLedger()
        u2.set_ledger(ledger)
        u2.evaluate_and_validate(
            _checkpoint(checkpoint_id="S2:步5"), _handover_sections(final_result=None)
        )
        appended = ledger.appended[0]
        self.assertEqual(uuid.UUID(appended["id"]).version, 4)
        self.assertTrue(_is_iso_datetime_with_tz(appended["timestamp"]))
        # 事件满足 governance_event_log.schema.json 的 required 字段
        for field in (
            "event_type",
            "checkpoint_ref",
            "decision",
            "rationale",
            "source",
            "closure_status",
            "id",
            "timestamp",
        ):
            self.assertIn(field, appended)

    def test_invalid_checkpoint_raises(self) -> None:
        """checkpoint 非 dict / 缺 id → ValueError。"""
        with self.assertRaises(ValueError):
            u2.evaluate_and_validate({}, _handover_sections())  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            u2.evaluate_and_validate(None, _handover_sections())  # type: ignore[arg-type]


# ---- 4. log_handover_incomplete（B5 落账链路） ------------------------------------


class TestLogHandoverIncomplete(unittest.TestCase):
    """闭合判据 3.2 落账细节：事件字段正确、ledger 未注入降级不抛错。"""

    def setUp(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()
        projection._LEDGER = None

    def tearDown(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()

    def test_event_fields_and_append(self) -> None:
        """构造事件字段正确且经注入 ledger append 落账。"""
        ledger = _MockAppendingLedger()
        u2.set_ledger(ledger)
        validation = u2.validate_handover_sections(_handover_sections(process=None))
        event = u2.log_handover_incomplete("S2:步6", validation)
        self.assertEqual(event["event_type"], "状态_标注")
        self.assertEqual(event["checkpoint_ref"], "S2:步6")
        self.assertEqual(event["source"], "系统自动")
        self.assertEqual(event["closure_status"], "当前不可判定")
        self.assertIn("交接不完整", event["decision"])
        self.assertIn("process", event["rationale"])  # rationale 记录缺失字段明细
        self.assertIs(ledger.appended[0], event)

    def test_without_ledger_degrades(self) -> None:
        """ledger 未注入 → 落账降级（warning），不抛错。"""
        validation = u2.validate_handover_sections(_handover_sections(final_result=None))
        event = u2.log_handover_incomplete("S2:start", validation)
        self.assertEqual(event["event_type"], "状态_标注")


# ---- 5. 公开 API 导出 -------------------------------------------------------------


class TestPublicApiExport(unittest.TestCase):
    """Task 3 新增 API 均经 __init__.py 公开导出。"""

    def test_b3b5_public_api_exported(self) -> None:
        for name in (
            "evaluate_closure",
            "validate_handover_sections",
            "log_handover_incomplete",
            "evaluate_and_validate",
            "Gn004ReviewConclusion",
            "HandoverValidationResult",
            "ClosureValidationResult",
            "CLOSURE_CLOSED",
            "CLOSURE_OPEN",
            "CLOSURE_UNDECIDED",
        ):
            self.assertTrue(hasattr(u2, name), f"公开 API 缺失：{name}")

    def test_b3b5_names_in_all(self) -> None:
        """新增 API 出现在 __all__ 中。"""
        for name in (
            "evaluate_closure",
            "validate_handover_sections",
            "evaluate_and_validate",
            "CLOSURE_UNDECIDED",
        ):
            self.assertIn(name, u2.__all__)


# ---- 入口 -----------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main(verbosity=2)
