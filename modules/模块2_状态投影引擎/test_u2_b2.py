# -*- coding: utf-8 -*-
"""U2 checkpoint 边界显式检测自测（S2 Task 2 填肉：B2）。

运行方式：在模块目录下执行 `python test_u2_b2.py`。

验证范围（对应 tasks.md Task 2 闭合判据）：
1. detect_spec_plan_start：模式标记（spec / plan / spec_plan 及变体）→
   spec_plan_start 信号；非 spec/plan 标记 / 空标记 / 非字符串 → 无信号
2. detect_plan_step_complete：text.ended / step.ended 载荷含步骤完成声明
   （"步骤 N 已完成" / "第 N 步完成" / "第1/5步完成" / 中文数字"第一步已完成"）
   → plan_step_complete 信号；事件类型不匹配 / 无完成声明 / 空载荷 → 无信号
3. signal_to_event：信号 → 治理事件字段正确（event_type=状态_标注、
   source=系统自动、closure_status=当前不可判定、checkpoint_ref 从信号
   step_id 推导、id 为 UUID、timestamp 透传）
4. emit_checkpoint_signal：信号 → 投影管线（注册的 StateProjectionProjector
   出现新 checkpoint 条目）+ U1 日志（mock ledger append 被调用且事件字段正确）；
   ledger 未注入 / 缺 append 时降级不阻断
5. 信号格式对齐 stage_seam_contract.schema.json 的 checkpoint_signal definition
   （jsonschema 校验，含 date-time format 检查）
"""

import json
import os
import sys
import unittest
import uuid
from datetime import datetime
from typing import Dict, List, Optional

from jsonschema import Draft7Validator, FormatChecker


def _is_iso_datetime(value: object) -> bool:
    """ISO 8601 date-time 格式检查（datetime.fromisoformat 兼容，须含时区）。

    注：jsonschema 4.19+ 的默认 FormatChecker 已移除 date-time 格式检查
    （实现与 rfc3339 兼容性争议），S2 测试在此显式注册以确保
    checkpoint_signal definition 的 timestamp format 约束可被校验。
    """
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return False
    return parsed.tzinfo is not None

# 以包方式导入（保证包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块2_状态投影引擎 as u2  # noqa: E402
import 模块2_状态投影引擎.u2_checkpoint_detection as detection  # noqa: E402
import 模块2_状态投影引擎.u2_state_projection as projection  # noqa: E402


# ---- Mock ledger（满足 Ledger 协议：replay + append） ---------------------------


class _MockAppendingLedger:
    """满足 Ledger 协议（replay + append）的 mock：记录 append 收到的全部事件。"""

    def __init__(self) -> None:
        self.appended: List[u2.GovernanceEvent] = []

    def replay(self, checkpoint_ref: str) -> List[u2.GovernanceEvent]:
        return []

    def append(self, event: u2.GovernanceEvent) -> None:
        self.appended.append(event)


class _ReplayOnlyLedger:
    """仅回放的 ledger（B1 阶段注入形态，缺 append）：验证 B2 落账降级不阻断。"""

    def __init__(self) -> None:
        self.replayed: List[str] = []

    def replay(self, checkpoint_ref: str) -> List[u2.GovernanceEvent]:
        self.replayed.append(checkpoint_ref)
        return []


# ---- 工具 ---------------------------------------------------------------------


def _step_end_event(event_type: str, text: Optional[str] = None) -> dict:
    """构造 U0 事件流形状的 step-end 事件载荷（type + data）。"""
    data: Dict[str, str] = {}
    if text is not None:
        data["text"] = text
    return {"type": event_type, "data": data}


# ---- 1. detect_spec_plan_start --------------------------------------------------


class TestDetectSpecPlanStart(unittest.TestCase):
    """闭合判据 2.1：模式标记指示 spec/plan 模式 → spec_plan_start 信号。"""

    def test_mode_spec_triggers_signal(self) -> None:
        """mode_marker="spec" → 信号产生，字段对齐 checkpoint_signal definition。"""
        signal = u2.detect_spec_plan_start("S2", "spec")
        self.assertIsNotNone(signal)
        self.assertEqual(signal["stage_id"], "S2")
        self.assertEqual(signal["step_id"], "start")
        self.assertEqual(signal["boundary_type"], "spec_plan_start")

    def test_mode_plan_triggers_signal(self) -> None:
        """mode_marker="plan" → 信号产生。"""
        signal = u2.detect_spec_plan_start("S2", "plan")
        self.assertIsNotNone(signal)
        self.assertEqual(signal["boundary_type"], "spec_plan_start")

    def test_mode_spec_plan_triggers_signal(self) -> None:
        """mode_marker="spec_plan" → 信号产生。"""
        signal = u2.detect_spec_plan_start("S2", "spec_plan")
        self.assertIsNotNone(signal)
        self.assertEqual(signal["step_id"], "start")

    def test_mode_normalized_variants_trigger_signal(self) -> None:
        """标记变体（大小写/空格/横线）规范化后命中 → 信号产生。"""
        for marker in ("SPEC", "Plan", "spec plan", "spec-plan", "specplan"):
            signal = u2.detect_spec_plan_start("S2", marker)
            self.assertIsNotNone(signal, f"标记 {marker!r} 应触发信号")

    def test_non_spec_plan_mode_no_signal(self) -> None:
        """非 spec/plan 模式标记 → 无信号（None）。"""
        for marker in ("code", "debug", "review", "execution"):
            self.assertIsNone(u2.detect_spec_plan_start("S2", marker))

    def test_empty_or_non_string_marker_no_signal(self) -> None:
        """空 / None / 非字符串标记 → 无信号。"""
        self.assertIsNone(u2.detect_spec_plan_start("S2", ""))
        self.assertIsNone(u2.detect_spec_plan_start("S2", "  "))
        self.assertIsNone(u2.detect_spec_plan_start("S2", None))  # type: ignore[arg-type]
        self.assertIsNone(u2.detect_spec_plan_start("S2", 123))  # type: ignore[arg-type]

    def test_empty_stage_id_no_signal(self) -> None:
        """stage_id 为空 → 无信号。"""
        self.assertIsNone(u2.detect_spec_plan_start("", "spec"))
        self.assertIsNone(u2.detect_spec_plan_start("  ", "spec"))

    def test_timestamp_default_is_iso8601(self) -> None:
        """timestamp 缺省 → 自动生成 ISO 8601（含时区）当前时间。"""
        signal = u2.detect_spec_plan_start("S2", "spec")
        parsed = datetime.fromisoformat(signal["timestamp"])
        self.assertIsNotNone(parsed.tzinfo, "timestamp 应含时区")

    def test_timestamp_explicit_passthrough(self) -> None:
        """timestamp 显式传入 → 原样透传。"""
        ts = "2026-08-11T10:00:00+08:00"
        signal = u2.detect_spec_plan_start("S2", "spec", timestamp=ts)
        self.assertEqual(signal["timestamp"], ts)

    def test_invalid_timestamp_raises_value_error(self) -> None:
        """显式传入非 ISO 8601 / 缺时区 timestamp → ValueError（信号格式契约）。"""
        with self.assertRaises(ValueError):
            u2.detect_spec_plan_start("S2", "spec", timestamp="not-a-datetime")
        with self.assertRaises(ValueError):
            # 缺时区（jsonschema date-time 与信号契约均要求含时区）
            u2.detect_spec_plan_start("S2", "spec", timestamp="2026-08-11T10:00:00")


# ---- 2. detect_plan_step_complete ----------------------------------------------


class TestDetectPlanStepComplete(unittest.TestCase):
    """闭合判据 2.2：text.ended / step.ended 载荷含步骤完成声明 → plan_step_complete 信号。"""

    def test_text_ended_step_complete_signal(self) -> None:
        """text.ended 载荷含"步骤 2.1 已完成" → 信号，step_id=步2.1。"""
        event = _step_end_event("session.next.text.ended", "步骤 2.1 已完成")
        signal = u2.detect_plan_step_complete("S2", event)
        self.assertIsNotNone(signal)
        self.assertEqual(signal["stage_id"], "S2")
        self.assertEqual(signal["step_id"], "步2.1")
        self.assertEqual(signal["boundary_type"], "plan_step_complete")

    def test_step_ended_step_complete_signal(self) -> None:
        """step.ended 载荷含"第 3 步完成" → 信号，step_id=步3。"""
        event = _step_end_event("session.next.step.ended", "第 3 步完成")
        signal = u2.detect_plan_step_complete("S2", event)
        self.assertIsNotNone(signal)
        self.assertEqual(signal["step_id"], "步3")

    def test_fraction_step_complete_signal(self) -> None:
        """"第1/5步完成"（分子/分母形式）→ 信号，step_id=步1（S2 Case 2 压测）。"""
        event = _step_end_event("session.next.text.ended", "第1/5步完成")
        signal = u2.detect_plan_step_complete("S2", event)
        self.assertIsNotNone(signal)
        self.assertEqual(signal["step_id"], "步1")

    def test_chinese_numeral_step_complete_signal(self) -> None:
        """中文数字"第一步已完成"/"第二步已完成" → step_id=步1/步2（S2 Case 1 压测）。"""
        for marker, expected in (("第一步已完成", "步1"), ("第二步已完成", "步2")):
            event = _step_end_event("session.next.text.ended", marker)
            signal = u2.detect_plan_step_complete("S2", event)
            self.assertIsNotNone(signal, f"{marker!r} 应触发信号")
            self.assertEqual(signal["step_id"], expected)

    def test_no_space_step_complete_signal(self) -> None:
        """无空格形式"步骤2已完成" → 信号，step_id=步2。"""
        event = _step_end_event("session.next.text.ended", "步骤2已完成")
        signal = u2.detect_plan_step_complete("S2", event)
        self.assertIsNotNone(signal)
        self.assertEqual(signal["step_id"], "步2")

    def test_non_step_end_type_no_signal(self) -> None:
        """事件类型不是 text.ended / step.ended → 无信号（即使文本含完成声明）。"""
        event = {"type": "session.next.text.delta", "data": {"text": "步骤 2 已完成"}}
        self.assertIsNone(u2.detect_plan_step_complete("S2", event))

    def test_no_completion_declaration_no_signal(self) -> None:
        """text.ended 但无完成声明 → 无信号。"""
        event = _step_end_event("session.next.text.ended", "正在处理步骤 2")
        self.assertIsNone(u2.detect_plan_step_complete("S2", event))

    def test_empty_text_no_signal(self) -> None:
        """载荷无文本（data 无 text/delta，顶层无 text）→ 无信号。"""
        event = {"type": "session.next.text.ended", "data": {}}
        self.assertIsNone(u2.detect_plan_step_complete("S2", event))

    def test_non_dict_event_no_signal(self) -> None:
        """事件非 dict（None / str）→ 无信号。"""
        self.assertIsNone(u2.detect_plan_step_complete("S2", None))  # type: ignore[arg-type]
        self.assertIsNone(u2.detect_plan_step_complete("S2", "text"))  # type: ignore[arg-type]

    def test_empty_stage_id_no_signal(self) -> None:
        """stage_id 为空 → 无信号。"""
        event = _step_end_event("session.next.text.ended", "步骤 2 已完成")
        self.assertIsNone(u2.detect_plan_step_complete("", event))


# ---- 3. signal_to_event：信号 → 治理事件 ----------------------------------------


class TestSignalToEvent(unittest.TestCase):
    """闭合判据 2.3 前半：信号转换为治理事件字段正确。"""

    def _spec_plan_start_signal(self) -> u2.CheckpointSignal:
        return u2.CheckpointSignal(
            stage_id="S2",
            step_id="start",
            boundary_type="spec_plan_start",
            timestamp="2026-08-11T10:00:00+08:00",
        )

    def test_spec_plan_start_event_fields(self) -> None:
        """spec_plan_start 信号 → 事件字段（状态_标注 / 系统自动 / 当前不可判定 / checkpoint_ref 推导）。"""
        event = u2.signal_to_event(self._spec_plan_start_signal())
        self.assertEqual(event["event_type"], "状态_标注")
        self.assertEqual(event["source"], "系统自动")
        self.assertEqual(event["closure_status"], "当前不可判定")
        # checkpoint_ref 从信号 step_id 推导
        self.assertEqual(event["checkpoint_ref"], "S2:start")
        self.assertEqual(event["timestamp"], "2026-08-11T10:00:00+08:00")

    def test_plan_step_complete_event_checkpoint_ref(self) -> None:
        """plan_step_complete 信号（step_id=步2.1）→ checkpoint_ref=S2:步2.1。"""
        signal = u2.CheckpointSignal(
            stage_id="S2",
            step_id="步2.1",
            boundary_type="plan_step_complete",
            timestamp="2026-08-11T10:01:00+08:00",
        )
        event = u2.signal_to_event(signal)
        self.assertEqual(event["event_type"], "状态_标注")
        self.assertEqual(event["source"], "系统自动")
        self.assertEqual(event["checkpoint_ref"], "S2:步2.1")
        self.assertEqual(event["closure_status"], "当前不可判定")

    def test_event_id_is_uuid(self) -> None:
        """事件 id 为 UUID（对齐 governance_event_log.schema.json 的 id 格式）。"""
        event = u2.signal_to_event(self._spec_plan_start_signal())
        self.assertEqual(uuid.UUID(event["id"]).version, 4)

    def test_event_rationale_records_boundary(self) -> None:
        """rationale 记录边界检测依据（stage_id/step_id/boundary_type）。"""
        event = u2.signal_to_event(self._spec_plan_start_signal())
        self.assertIn("S2", event["rationale"])
        self.assertIn("spec_plan_start", event["rationale"])
        self.assertIn("B2", event["rationale"])


# ---- 4. emit_checkpoint_signal：信号 → 投影管线 + U1 日志 ------------------------


class TestEmitCheckpointSignal(unittest.TestCase):
    """闭合判据 2.3 后半：信号落入投影管线（新 checkpoint 条目）+ U1 日志（append 落账）。"""

    def setUp(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()
        projection._LEDGER = None
        detection.reset_checkpoint_round()  # P2-2 回合幂等键集跨用例清理

    def tearDown(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()
        detection.reset_checkpoint_round()  # P2-2 回合幂等键集清理（双保险）

    def test_emit_feeds_projection_and_appends_ledger(self) -> None:
        """注册投影器 + 注入 mock ledger → emit 后投影器出现新 checkpoint、ledger append 被调用且字段正确。"""
        projector = projection.StateProjectionProjector(name="proj_b2")
        u2.register_projector(projector)
        ledger = _MockAppendingLedger()
        u2.set_ledger(ledger)

        signal = u2.detect_plan_step_complete("S2", _step_end_event("session.next.text.ended", "步骤 2 已完成"))
        event = u2.emit_checkpoint_signal(signal)

        # 投影管线：新 checkpoint 条目出现
        self.assertEqual(len(projector.checkpoints), 1)
        self.assertEqual(projector.checkpoints[0]["id"], "S2:步2")
        self.assertEqual(projector.checkpoints[0]["status"], "当前不可判定")

        # U1 日志：append 被调用且事件字段正确
        self.assertEqual(len(ledger.appended), 1)
        appended = ledger.appended[0]
        self.assertIs(appended, event)
        self.assertEqual(appended["event_type"], "状态_标注")
        self.assertEqual(appended["source"], "系统自动")
        self.assertEqual(appended["checkpoint_ref"], "S2:步2")
        self.assertEqual(appended["closure_status"], "当前不可判定")

    def test_emit_spec_plan_start_feeds_projection(self) -> None:
        """spec_plan_start 信号 emit → 投影器出现 checkpoint=S2:start。"""
        projector = projection.StateProjectionProjector(name="proj_b2")
        u2.register_projector(projector)

        signal = u2.detect_spec_plan_start("S2", "spec")
        u2.emit_checkpoint_signal(signal)

        self.assertEqual(len(projector.checkpoints), 1)
        self.assertEqual(projector.checkpoints[0]["id"], "S2:start")

    def test_emit_without_ledger_degrades_without_error(self) -> None:
        """ledger 未注入 → emit 不抛错，投影管线照常。"""
        projector = projection.StateProjectionProjector(name="proj_b2")
        u2.register_projector(projector)

        signal = u2.detect_plan_step_complete("S2", _step_end_event("session.next.text.ended", "第 3 步完成"))
        u2.emit_checkpoint_signal(signal)

        self.assertEqual(len(projector.checkpoints), 1)
        self.assertEqual(projector.checkpoints[0]["id"], "S2:步3")

    def test_emit_replay_only_ledger_degrades_without_error(self) -> None:
        """已注入仅回放 ledger（缺 append）→ emit 不抛错，落账降级。"""
        projector = projection.StateProjectionProjector(name="proj_b2")
        u2.register_projector(projector)
        u2.set_ledger(_ReplayOnlyLedger())

        signal = u2.detect_plan_step_complete("S2", _step_end_event("session.next.text.ended", "步骤 4 已完成"))
        u2.emit_checkpoint_signal(signal)

        self.assertEqual(len(projector.checkpoints), 1)
        self.assertEqual(projector.checkpoints[0]["id"], "S2:步4")


# ---- 5. 信号格式与 checkpoint_signal definition 对齐校验 -------------------------


class TestSignalSchemaAlignment(unittest.TestCase):
    """闭合判据 2.5：检测函数产出的信号通过 checkpoint_signal definition 校验。"""

    @classmethod
    def setUpClass(cls) -> None:
        schema_path = os.path.join(
            os.path.dirname(_PACKAGE_ROOT),
            "public",
            "schema",
            "stage_seam_contract.schema.json",
        )
        with open(schema_path, encoding="utf-8") as fh:
            contract = json.load(fh)
        # checkpoint_signal definition 内部无 $ref，可直接提取为独立 schema；
        # 显式注册 date-time format checker（jsonschema 默认不校验该格式）
        schema = contract["definitions"]["checkpoint_signal"]
        format_checker = FormatChecker()
        format_checker.checkers["date-time"] = (_is_iso_datetime, ())
        cls.validator = Draft7Validator(schema, format_checker=format_checker)

    def test_spec_plan_start_signal_matches_schema(self) -> None:
        """detect_spec_plan_start 产出 → 通过 checkpoint_signal 校验（含 date-time format）。"""
        signal = u2.detect_spec_plan_start("S2", "spec")
        self.assertEqual(list(self.validator.iter_errors(signal)), [])

    def test_plan_step_complete_signal_matches_schema(self) -> None:
        """detect_plan_step_complete 产出 → 通过 checkpoint_signal 校验。"""
        signal = u2.detect_plan_step_complete(
            "S2", _step_end_event("session.next.text.ended", "步骤 2.1 已完成")
        )
        self.assertEqual(list(self.validator.iter_errors(signal)), [])

    def test_validator_catches_missing_field(self) -> None:
        """validator 有效性：缺 timestamp 的信号 → 校验失败。"""
        bad = {"stage_id": "S2", "step_id": "start", "boundary_type": "spec_plan_start"}
        self.assertTrue(list(self.validator.iter_errors(bad)))

    def test_validator_catches_illegal_boundary_type(self) -> None:
        """validator 有效性：boundary_type 非枚举值 → 校验失败。"""
        bad = {
            "stage_id": "S2",
            "step_id": "start",
            "boundary_type": "plan_start",
            "timestamp": "2026-08-11T10:00:00+08:00",
        }
        self.assertTrue(list(self.validator.iter_errors(bad)))

    def test_validator_catches_non_iso_timestamp(self) -> None:
        """validator 有效性：timestamp 非 ISO 8601 → 校验失败（date-time format）。"""
        bad = {
            "stage_id": "S2",
            "step_id": "start",
            "boundary_type": "spec_plan_start",
            "timestamp": "not-a-datetime",
        }
        self.assertTrue(list(self.validator.iter_errors(bad)))


# ---- 6. P2-2：ref 级业务幂等键（同一 ref 同一回合只落账一条） ---------------------


class TestEmitCheckpointRefIdempotency(unittest.TestCase):
    """P2-2（2026-08-31 双拉起事故修复）：emit_checkpoint_signal ref 级业务幂等键。

    事故形态（bridge.log:4208-4220）：同一 ref（S2:步1）同回合内 text.ended#1/#2
    （不同事件 id，U0 事件级去重拦不住）两次检出同一步骤完成信号 → U1 落账两条 +
    投影两条。修复后：回合内首条为准，后续命中 debug 跳过；回合边界
    （step.ended → reset_checkpoint_round）后同 ref 允许重新落账。
    U1 账本层零改动（append-only 设计保留），去重放消费侧（emit 入口）。
    """

    def setUp(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()
        projection._LEDGER = None
        # 回合幂等键集跨用例清理（getattr 守卫：先红阶段该函数尚不存在）
        _reset = getattr(detection, "reset_checkpoint_round", None)
        if _reset is not None:
            _reset()

    def tearDown(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()
        _reset = getattr(detection, "reset_checkpoint_round", None)
        if _reset is not None:
            _reset()

    def test_same_ref_same_round_emitted_once(self) -> None:
        """同一 ref 同一回合重复 emit → 只落账一条 + 投影单条目（后续命中跳过）。"""
        projector = projection.StateProjectionProjector(name="proj_p2_idem")
        u2.register_projector(projector)
        ledger = _MockAppendingLedger()
        u2.set_ledger(ledger)

        signal1 = u2.detect_plan_step_complete("S2", _step_end_event("session.next.text.ended", "步骤 5 已完成"))
        event1 = u2.emit_checkpoint_signal(signal1)
        # 事故形态：回合尾部 text.ended#2（不同事件 id）再次检出同 ref 信号
        signal2 = u2.detect_plan_step_complete("S2", _step_end_event("session.next.text.ended", "步骤 5 已完成"))
        event2 = u2.emit_checkpoint_signal(signal2)

        self.assertEqual(len(ledger.appended), 1, "同一 ref 同一回合只落账一条（P2-2 ref 级幂等键）")
        self.assertEqual(len(projector.checkpoints), 1, "同一 ref 同一回合投影只增一条")
        # 去重命中仍返回治理事件（供调用方断言字段），且与首条同 ref
        self.assertEqual(event2["checkpoint_ref"], event1["checkpoint_ref"])

    def test_new_round_allows_reemit(self) -> None:
        """回合边界（step.ended → reset_checkpoint_round）后同 ref 允许重新落账。"""
        ledger = _MockAppendingLedger()
        u2.set_ledger(ledger)

        signal = u2.detect_plan_step_complete("S2", _step_end_event("session.next.text.ended", "步骤 6 已完成"))
        u2.emit_checkpoint_signal(signal)
        u2.reset_checkpoint_round()  # 回合边界：step.ended
        signal2 = u2.detect_plan_step_complete("S2", _step_end_event("session.next.text.ended", "步骤 6 已完成"))
        u2.emit_checkpoint_signal(signal2)

        self.assertEqual(len(ledger.appended), 2, "新回合同 ref 应允许重新落账")

    def test_different_refs_same_round_both_emitted(self) -> None:
        """同一回合不同 ref 不受幂等键影响，各自落账。"""
        ledger = _MockAppendingLedger()
        u2.set_ledger(ledger)

        signal1 = u2.detect_plan_step_complete("S2", _step_end_event("session.next.text.ended", "步骤 7 已完成"))
        signal2 = u2.detect_plan_step_complete("S2", _step_end_event("session.next.text.ended", "步骤 8 已完成"))
        u2.emit_checkpoint_signal(signal1)
        u2.emit_checkpoint_signal(signal2)

        self.assertEqual(len(ledger.appended), 2, "不同 ref 应各自落账")


# ---- 入口 ---------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main(verbosity=2)
