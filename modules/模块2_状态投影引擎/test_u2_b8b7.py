# -*- coding: utf-8 -*-
"""U2 不可判定升级（B8）+ 锚点三方对账（B7）自测（S2 Task 4 填肉）。

运行方式：在模块目录下执行 `python test_u2_b8b7.py`。

验证范围（对应 tasks.md Task 4 闭合判据）：
1. check_undecidable_upgrade（B8 不可判定升级）：
   - 同一 task 连续 2 个 checkpoint 仍"当前不可判定"→ 触发升级信号
     （mock gateway 断言 notify("L2", "task {id} 连续 2 次不可判定，请关注")
     被调用且参数正确）+ **升级后计数器重置**（不累积：第三次调用不触发）；
   - 状态非"当前不可判定"（已闭合/未闭合）→ 连续中断，计数清零；
   - 显式 task_id 控制计数归属；无 gateway → 降级为日志记录不阻断；
   - checkpoint 非法 → ValueError；set_gateway 注入非法对象 → 异常。
2. reconcile_anchors（B7 锚点三方对账）：
   - 模拟"人类手动改了 current-note.md 的闭合状态"（源 A=已闭合、源 B 投影
     =当前不可判定、源 C 无治理决策支撑）→ 检测到差异且**不阻断**（不抛异常/
     不返回阻断），U1 日志落账（mock ledger append 事件 rationale 含
     "疑似人类介入或外部变更"）；
   - 源 C 有治理决策支撑变更时（事件序列存在 closure_status=锚点状态 的
     记录）→ 视为合法变更，不标记人类介入，不落账；
   - 源 C 无记录（replay 抛 CheckpointNotFoundError / 返回空列表）→ 视为
     无治理决策支撑 → 人类介入标记；
   - 源 A == 源 B 一致 → 无动作；ledger 未注入 → ProjectionNotReadyError；
     锚点状态非三值 → ValueError。
3. 公开 API 导出：B8/B7 新增 API 均经 __init__.py 导出。
"""

import os
import sys
import unittest
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# 以包方式导入（保证包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块2_状态投影引擎 as u2  # noqa: E402
import 模块2_状态投影引擎.u2_state_projection as projection  # noqa: E402
import 模块2_状态投影引擎.u2_upgrade_reconcile as upgrade_reconcile  # noqa: E402


# ---- Mock gateway / Mock ledger（满足鸭子类型，禁止跨模块导入） -------------


class _MockGateway:
    """满足 notify(level, content) 鸭子类型的 U6 信号网关 mock：记录全部调用。"""

    def __init__(self) -> None:
        self.calls: List[Tuple[str, str]] = []

    def notify(self, level: str, content: str) -> None:
        self.calls.append((level, content))


class _NoNotifyGateway:
    """故意不实现 notify 的非法 gateway（用于类型校验测试）。"""


class _MockLedger:
    """满足 Ledger 协议（replay + append）的 mock：可预设回放事件 + 记录 append。

    Args:
        events: checkpoint_ref -> 治理事件序列（缺省空）。
        raise_not_found: replay 对无记录 checkpoint 抛 CheckpointNotFoundError
            （对齐 U1 行为）；False 时返回空列表（对齐 U1 replay 的另一种归一）。
    """

    def __init__(
        self,
        events: Optional[Dict[str, List[u2.GovernanceEvent]]] = None,
        raise_not_found: bool = True,
    ) -> None:
        self._events: Dict[str, List[u2.GovernanceEvent]] = dict(events or {})
        self.appended: List[u2.GovernanceEvent] = []
        self.raise_not_found = raise_not_found

    def replay(self, checkpoint_ref: str) -> List[u2.GovernanceEvent]:
        if checkpoint_ref not in self._events:
            if self.raise_not_found:
                raise u2.CheckpointNotFoundError(
                    f"目标 checkpoint 无记录: {checkpoint_ref!r}"
                )
            return []
        return list(self._events[checkpoint_ref])

    def append(self, event: u2.GovernanceEvent) -> None:
        self.appended.append(event)


# ---- 工具 -----------------------------------------------------------------------


def _event(
    checkpoint_ref: str = "S2:步1",
    event_type: str = "状态_标注",
    closure_status: str = "当前不可判定",
    source: str = "系统自动",
    decision: str = "决策",
    rationale: str = "【锚点域】依据",
) -> u2.GovernanceEvent:
    """构造满足 GovernanceEvent 形状的治理事件（默认带锚点域标记）。"""
    return u2.GovernanceEvent(
        event_type=event_type,
        checkpoint_ref=checkpoint_ref,
        decision=decision,
        rationale=rationale,
        source=source,
        closure_status=closure_status,
        id=str(uuid.uuid4()),
        timestamp=datetime.now().astimezone().isoformat(),
    )


def _checkpoint(
    checkpoint_id: str = "S2:步1", status: str = "当前不可判定"
) -> u2.CheckpointStatus:
    """构造满足 CheckpointStatus 形状的 checkpoint（B8 被检查对象）。"""
    return u2.CheckpointStatus(
        id=checkpoint_id,
        status=status,
        evidence_ref="evt_1",
        handover_sections=u2.HandoverSections(
            process="p", handover_status=status, final_result="r"
        ),
    )


def _is_iso_datetime_with_tz(value: object) -> bool:
    """timestamp 是否为 ISO 8601（可解析且含时区）。"""
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return False
    return parsed.tzinfo is not None


# ---- 1. check_undecidable_upgrade（B8 不可判定升级） ----------------------------


class TestCheckUndecidableUpgrade(unittest.TestCase):
    """闭合判据 4.1：连续 2 次不可判定触发升级信号 + 计数器重置；U6 注入降级。"""

    def setUp(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()
        upgrade_reconcile._GATEWAY = None
        upgrade_reconcile._UNDECIDED_COUNTS.clear()

    def tearDown(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()
        upgrade_reconcile._GATEWAY = None
        upgrade_reconcile._UNDECIDED_COUNTS.clear()

    def test_single_undecided_no_upgrade(self) -> None:
        """单次不可判定 → 不触发升级（无 notify）。"""
        gateway = _MockGateway()
        u2.set_gateway(gateway)
        result = u2.check_undecidable_upgrade(_checkpoint("S2:步1"))
        self.assertIsNone(result)
        self.assertEqual(gateway.calls, [], "单次不可判定不应触发升级信号")

    def test_two_consecutive_triggers_upgrade_with_correct_params(self) -> None:
        """同一 task（"S2:步1"、"S2:步2" 共享缺省 task_id="S2"）连续 2 次不可判定
        → 触发升级：mock gateway notify 被调用且参数正确（L2 + 指定内容）。"""
        gateway = _MockGateway()
        u2.set_gateway(gateway)
        first = u2.check_undecidable_upgrade(_checkpoint("S2:步1"))
        self.assertIsNone(first, "首次不可判定不触发升级")
        second = u2.check_undecidable_upgrade(_checkpoint("S2:步2"))
        self.assertIsNotNone(second, "连续第 2 次不可判定应触发升级")
        self.assertEqual(
            gateway.calls,
            [("L2", "task S2 连续 2 次不可判定，请关注")],
            "升级信号应为 U6 L2 且内容符合 tasks.md 指定格式",
        )
        # 升级事件字段：checkpoint_ref 为触发时的 checkpoint
        self.assertEqual(second["checkpoint_ref"], "S2:步2")
        self.assertEqual(second["event_type"], "状态_标注")
        self.assertEqual(second["closure_status"], "当前不可判定")

    def test_upgrade_resets_counter(self) -> None:
        """升级后计数器重置（不累积）：触发后再调用（仍不可判定）不再触发。"""
        gateway = _MockGateway()
        u2.set_gateway(gateway)
        u2.check_undecidable_upgrade(_checkpoint("S2:步1"))
        u2.check_undecidable_upgrade(_checkpoint("S2:步2"))  # 触发 + 重置
        self.assertEqual(len(gateway.calls), 1)
        third = u2.check_undecidable_upgrade(_checkpoint("S2:步3"))
        self.assertIsNone(third, "升级后计数器已重置，第 3 次不应再次触发")
        self.assertEqual(len(gateway.calls), 1, "重置后重新计数，未达阈值不升级")

    def test_non_undecided_resets_counter(self) -> None:
        """连续不可判定中断：不可判定一次 → 已闭合一次（清零）→ 再不可判定一次
        → 不触发（需连续 2 次）。"""
        gateway = _MockGateway()
        u2.set_gateway(gateway)
        u2.check_undecidable_upgrade(_checkpoint("S2:步1"))
        u2.check_undecidable_upgrade(_checkpoint("S2:步1", status="已闭合"))  # 清零
        again = u2.check_undecidable_upgrade(_checkpoint("S2:步2"))
        self.assertIsNone(again, "中断后重新计数，仅 1 次不可判定不应触发")
        self.assertEqual(gateway.calls, [])

    def test_explicit_task_id_controls_count(self) -> None:
        """显式 task_id 控制计数归属：两个不同 checkpoint 但同一显式 task_id
        → 触发升级，notify 内容使用显式 task_id。"""
        gateway = _MockGateway()
        u2.set_gateway(gateway)
        u2.check_undecidable_upgrade(
            _checkpoint("S2:步1"), task_id="Task 4"
        )
        result = u2.check_undecidable_upgrade(
            _checkpoint("S2:步2"), task_id="Task 4"
        )
        self.assertIsNotNone(result)
        self.assertEqual(
            gateway.calls,
            [("L2", "task Task 4 连续 2 次不可判定，请关注")],
        )

    def test_no_gateway_degrades_to_warning(self) -> None:
        """无 gateway（未调用 set_gateway）→ 升级信号降级为日志记录，不阻断
        （不抛错，仍返回升级事件）。"""
        first = u2.check_undecidable_upgrade(_checkpoint("S2:步1"))
        second = u2.check_undecidable_upgrade(_checkpoint("S2:步2"))
        self.assertIsNone(first)
        self.assertIsNotNone(second, "无 gateway 时升级不阻断，仍返回升级事件")

    def test_missing_status_treated_as_interruption(self) -> None:
        """checkpoint 缺 status 字段 → 视为非"当前不可判定"，连续中断清零。"""
        gateway = _MockGateway()
        u2.set_gateway(gateway)
        u2.check_undecidable_upgrade(_checkpoint("S2:步1"))
        checkpoint_no_status = {"id": "S2:步2"}  # 无 status 字段
        result = u2.check_undecidable_upgrade(checkpoint_no_status)  # type: ignore[arg-type]
        self.assertIsNone(result, "缺 status 视为连续中断，不计数不触发")
        self.assertEqual(gateway.calls, [])

    def test_invalid_checkpoint_raises(self) -> None:
        """checkpoint 非 dict / 空 dict / 缺非空 id → ValueError。"""
        with self.assertRaises(ValueError):
            u2.check_undecidable_upgrade(None)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            u2.check_undecidable_upgrade({})
        with self.assertRaises(ValueError):
            u2.check_undecidable_upgrade({"status": "当前不可判定"})
        with self.assertRaises(ValueError):
            u2.check_undecidable_upgrade("S2:步1")  # type: ignore[arg-type]

    def test_upgrade_event_well_formed(self) -> None:
        """升级事件结构良好：id 为 UUID、timestamp 为 ISO 8601 含时区、8 字段齐全。"""
        gateway = _MockGateway()
        u2.set_gateway(gateway)
        u2.check_undecidable_upgrade(_checkpoint("S2:步1"))
        event = u2.check_undecidable_upgrade(_checkpoint("S2:步2"))
        self.assertIsNotNone(event)
        assert event is not None  # 类型收窄
        self.assertEqual(uuid.UUID(event["id"]).version, 4)
        self.assertTrue(_is_iso_datetime_with_tz(event["timestamp"]))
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
            self.assertIn(field, event)
        self.assertIn("连续 2", event["decision"])
        self.assertIn("task_id=S2", event["rationale"])

    def test_set_gateway_invalid_raises(self) -> None:
        """set_gateway 注入缺少 notify 的对象 → ProjectorRegistrationError。"""
        with self.assertRaises(u2.ProjectorRegistrationError):
            u2.set_gateway(_NoNotifyGateway())
        with self.assertRaises(u2.ProjectorRegistrationError):
            u2.set_gateway(None)  # type: ignore[arg-type]


# ---- 2. reconcile_anchors（B7 锚点三方对账） ------------------------------------


class TestReconcileAnchors(unittest.TestCase):
    """闭合判据 4.2/4.3：三方比对；人类介入标记不阻断 + U1 落账。"""

    def setUp(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()
        upgrade_reconcile._UNDECIDED_COUNTS.clear()

    def tearDown(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()
        upgrade_reconcile._UNDECIDED_COUNTS.clear()

    def test_consistent_no_intervention(self) -> None:
        """源 A == 源 B（锚点=当前不可判定，投影=当前不可判定）→ 一致，无动作
        （consistent=True 优先，无论源 C 支撑与否均不标记人类介入）。"""
        ledger = _MockLedger(
            events={"S2:步1": [_event(closure_status="当前不可判定")]}
        )
        u2.set_ledger(ledger)
        results = u2.reconcile_anchors({"S2:步1": "当前不可判定"})
        result = results["S2:步1"]
        self.assertTrue(result["consistent"])
        self.assertFalse(result["human_intervention"])
        # 源 C 仅有 source=系统自动 的标注记录——P5/R6 自掩蔽修复（2026-10-19）：
        # 系统自动不是治理决策，不得充当支撑（信息性字段由此前 True 更正为 False）。
        self.assertFalse(result["has_governance_record"])
        self.assertIsNone(result["logged_event_id"])
        self.assertEqual(ledger.appended, [], "一致时不落账")

    def test_human_modified_anchor_detected_not_blocked(self) -> None:
        """模拟"人类手动改了 current-note.md 的闭合状态"：源 A=已闭合、源 B
        投影=当前不可判定、源 C 仅有系统自动不可判定事件（无治理决策支撑）
        → 检测到差异且**不阻断**（不抛异常/不返回阻断），U1 日志落账
        （rationale 含"疑似人类介入或外部变更"）。"""
        ledger = _MockLedger(
            events={"S2:步1": [_event(closure_status="当前不可判定")]}
        )
        u2.set_ledger(ledger)
        results = u2.reconcile_anchors({"S2:步1": "已闭合"})  # 人类手动改锚点
        result = results["S2:步1"]
        self.assertFalse(result["consistent"], "锚点状态与投影不一致")
        self.assertTrue(result["human_intervention"], "应标记人类直接介入")
        self.assertIsNotNone(result["logged_event_id"], "人类介入应落账留痕")
        # 落账事件：event_type=状态_标注、rationale 含指定短语
        self.assertEqual(len(ledger.appended), 1)
        appended = ledger.appended[0]
        self.assertEqual(appended["event_type"], "状态_标注")
        self.assertEqual(appended["checkpoint_ref"], "S2:步1")
        self.assertIn("疑似人类介入或外部变更", appended["rationale"])
        self.assertIn("锚点变更检测", appended["rationale"])
        self.assertEqual(appended["closure_status"], "已闭合")

    def test_governance_record_supports_legitimate_change(self) -> None:
        """源 C 有治理决策支撑变更（事件序列存在 closure_status=已闭合 的
        source=人类裁决 记录）→ 视为合法变更，不标记人类介入，不落账。"""
        ledger = _MockLedger(
            events={
                "S2:步1": [
                    _event(closure_status="当前不可判定"),
                    _event(
                        closure_status="已闭合",
                        source="人类裁决",
                        decision="allow",
                        event_type="permission_裁决",
                    ),
                ]
            }
        )
        u2.set_ledger(ledger)
        results = u2.reconcile_anchors({"S2:步1": "已闭合"})
        result = results["S2:步1"]
        self.assertFalse(result["consistent"], "投影（B3 保守语义）仍为不可判定")
        self.assertTrue(result["has_governance_record"], "源 C 有治理决策支撑")
        self.assertFalse(result["human_intervention"], "合法变更不标记人类介入")
        self.assertIsNone(result["logged_event_id"])
        self.assertEqual(ledger.appended, [], "合法变更不落账")

    def test_no_record_raised_as_intervention(self) -> None:
        """源 C 无记录（U1 replay 抛 CheckpointNotFoundError）→ 视为无治理
        决策支撑 → 人类介入标记（不阻断）。"""
        ledger = _MockLedger()  # 无预设事件 → replay 抛 CheckpointNotFoundError
        u2.set_ledger(ledger)
        results = u2.reconcile_anchors({"S2:步1": "已闭合"})
        result = results["S2:步1"]
        self.assertTrue(result["human_intervention"])
        self.assertFalse(result["has_governance_record"])
        self.assertEqual(len(ledger.appended), 1)

    def test_empty_replay_treated_as_no_record(self) -> None:
        """源 C 返回空列表（replay 无记录归一为空）→ 无治理决策支撑 → 人类介入。"""
        ledger = _MockLedger(raise_not_found=False)  # replay 返回空列表
        u2.set_ledger(ledger)
        results = u2.reconcile_anchors({"S2:步1": "未闭合"})
        result = results["S2:步1"]
        self.assertTrue(result["human_intervention"])
        self.assertFalse(result["has_governance_record"])
        self.assertEqual(len(ledger.appended), 1)

    def test_ledger_not_injected_raises(self) -> None:
        """ledger 未注入（未调用 set_ledger）→ ProjectionNotReadyError（素材
        不足，非阻断场景）。"""
        with self.assertRaises(u2.ProjectionNotReadyError):
            u2.reconcile_anchors({"S2:步1": "当前不可判定"})

    def test_explicit_checkpoint_refs(self) -> None:
        """显式传入 checkpoint_refs 子集 → 仅对账指定范围。"""
        ledger = _MockLedger(
            events={
                "S2:步1": [_event(closure_status="当前不可判定")],
                "S2:步2": [_event(closure_status="当前不可判定")],
            }
        )
        u2.set_ledger(ledger)
        results = u2.reconcile_anchors(
            {"S2:步1": "当前不可判定", "S2:步2": "当前不可判定"},
            checkpoint_refs=["S2:步1"],
        )
        self.assertEqual(list(results.keys()), ["S2:步1"])
        self.assertTrue(results["S2:步1"]["consistent"])

    def test_result_shape(self) -> None:
        """对账结论字段完整（checkpoint_ref/anchor_status/projected_status/
        consistent/has_governance_record/human_intervention/logged_event_id）。"""
        ledger = _MockLedger(
            events={"S2:步1": [_event(closure_status="当前不可判定")]}
        )
        u2.set_ledger(ledger)
        result = u2.reconcile_anchors({"S2:步1": "已闭合"})["S2:步1"]
        self.assertEqual(result["checkpoint_ref"], "S2:步1")
        self.assertEqual(result["anchor_status"], "已闭合")
        self.assertEqual(result["projected_status"], "当前不可判定")
        for field in (
            "consistent",
            "has_governance_record",
            "human_intervention",
            "logged_event_id",
        ):
            self.assertIn(field, result)

    def test_invalid_anchor_state_raises(self) -> None:
        """锚点状态非三值枚举（如"已完成"二值降级）→ ValueError。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        with self.assertRaises(ValueError):
            u2.reconcile_anchors({"S2:步1": "已完成"})

    def test_invalid_anchor_states_raises(self) -> None:
        """anchor_states 非 dict → ValueError。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        with self.assertRaises(ValueError):
            u2.reconcile_anchors(["S2:步1"])  # type: ignore[arg-type]

    def test_ref_not_in_anchor_states_skipped(self) -> None:
        """checkpoint_refs 中不在 anchor_states 的 ref → 跳过（warning），不抛错。"""
        ledger = _MockLedger(
            events={"S2:步1": [_event(closure_status="当前不可判定")]}
        )
        u2.set_ledger(ledger)
        results = u2.reconcile_anchors(
            {"S2:步1": "当前不可判定"}, checkpoint_refs=["S2:步1", "S2:步2"]
        )
        self.assertEqual(list(results.keys()), ["S2:步1"])


# ---- 3. 公开 API 导出 ------------------------------------------------------------


class TestPublicApiExport(unittest.TestCase):
    """Task 4 新增 API 均经 __init__.py 公开导出。"""

    def test_b8b7_public_api_exported(self) -> None:
        for name in (
            "set_gateway",
            "check_undecidable_upgrade",
            "reconcile_anchors",
            "ReconcileResult",
        ):
            self.assertTrue(hasattr(u2, name), f"公开 API 缺失：{name}")

    def test_b8b7_names_in_all(self) -> None:
        """新增 API 出现在 __all__ 中。"""
        for name in (
            "set_gateway",
            "check_undecidable_upgrade",
            "reconcile_anchors",
            "ReconcileResult",
        ):
            self.assertIn(name, u2.__all__)


# ---- 入口 -----------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main(verbosity=2)
