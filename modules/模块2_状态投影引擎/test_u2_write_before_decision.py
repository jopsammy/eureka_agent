# -*- coding: utf-8 -*-
"""U2 写入前判定（Task 5 填肉）自测。

运行方式：在模块目录下执行 `python test_u2_write_before_decision.py`。

验证范围（对应 tasks.md Task 5 5.4/5.5 闭合判据）：
1. produce_write_before_decision 有事件支撑：
   - 治理性来源事件（人类裁决 / 规则引擎；GN-004 `审查_结论` 自
     2026-11-16 语义切薄起不再构成支撑）且其
     closure_status == claimed_state → supported=True、decision="通过"、
     evidence_refs 收集全部支撑事件 id；
2. 无事件支撑（replay 无记录 / 返回空列表 / 仅系统自动标注事件 /
   claimed_state 与事件状态不匹配）→ supported=False、decision="不通过"、
   evidence_refs=[]，**不阻断**（不抛阻断类异常）；
3. 边界：claimed_state 非三值枚举 / checkpoint_ref 为空 → ValueError；
   ledger 未注入 → ProjectionNotReadyError；
4. 判定记录结构字段齐全（checkpoint_ref/claimed_state/supported/
   evidence_refs/decision）；
5. 公开 API 导出：produce_write_before_decision / WriteBeforeDecision 经
   __init__.py 导出。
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

import 模块2_状态投影引擎 as u2  # noqa: E402
import 模块2_状态投影引擎.u2_state_projection as projection  # noqa: E402


# ---- Mock ledger（满足 Ledger 协议 replay + append，禁止跨模块导入） ----------


class _MockLedger:
    """满足 Ledger 协议（replay + append）的 mock：可预设回放事件。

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
        pass  # 写入前判定不落账，append 仅用于满足 Ledger 协议


# ---- 工具 -----------------------------------------------------------------------


def _event(
    checkpoint_ref: str = "S2:步1",
    closure_status: str = "当前不可判定",
    source: str = "系统自动",
    decision: str = "决策",
    rationale: str = "依据",
    event_type: str = "状态_标注",
    anchor_domain: bool = True,
) -> u2.GovernanceEvent:
    """构造满足 GovernanceEvent 形状的治理事件（默认带锚点域标记）。"""
    return u2.GovernanceEvent(
        event_type=event_type,
        checkpoint_ref=checkpoint_ref,
        decision=decision,
        rationale=("【锚点域】" + rationale) if anchor_domain else rationale,
        source=source,
        closure_status=closure_status,
        id=str(uuid.uuid4()),
        timestamp=datetime.now().astimezone().isoformat(),
    )


# ---- 1/2. 写入前判定：支撑 / 不支撑 --------------------------------------------


class TestProduceWriteBeforeDecision(unittest.TestCase):
    """闭合判据 5.4：事件流支撑比对；无支撑不阻断（仅返回判定记录）。"""

    def setUp(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()

    def tearDown(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()

    def test_human_decision_supports_write(self) -> None:
        """事件流有 source=人类裁决 + closure_status=已闭合 的事件，claimed_state=
        已闭合 → supported=True、decision="通过"、evidence_refs 含该事件 id。"""
        supporting = _event(
            closure_status="已闭合", source="人类裁决", decision="allow",
            event_type="permission_裁决",
        )
        ledger = _MockLedger(
            events={
                "S2:步1": [_event(closure_status="当前不可判定"), supporting]
            }
        )
        u2.set_ledger(ledger)
        result = u2.produce_write_before_decision("S2:步1", "已闭合")
        self.assertTrue(result["supported"], "人类裁决事件应支撑'已闭合'写入")
        self.assertEqual(result["decision"], "通过")
        self.assertEqual(result["evidence_refs"], [supporting["id"]])
        self.assertEqual(result["checkpoint_ref"], "S2:步1")
        self.assertEqual(result["claimed_state"], "已闭合")

    def test_gn004_review_supports_write(self) -> None:
        """source=GN-004 的审查_结论事件（2026-11-16 语义切薄）→ supported=False。

        GN-004 `审查_结论` 不再作为闭合支持来源（`_SUPPORTING_SOURCES` 仅人类裁决 /
        规则引擎；`_AFFIRMATIVE_DECISIONS` 仅 permission_裁决 的 allow）→ 不构成
        支撑：decision="不通过"、evidence_refs=[]（事件构造与 checkpoint 引用保留）。
        """
        review = u2.GovernanceEvent(
            event_type="审查_结论",
            checkpoint_ref="S2:步2",
            decision="通过",
            rationale="【锚点域】GN-004 审查结论：通过",
            source="GN-004",
            closure_status="已闭合",
            id=str(uuid.uuid4()),
            timestamp=datetime.now().astimezone().isoformat(),
        )
        ledger = _MockLedger(events={"S2:步2": [review]})
        u2.set_ledger(ledger)
        result = u2.produce_write_before_decision("S2:步2", "已闭合")
        self.assertFalse(
            result["supported"], "GN-004 审查_结论 已非肯定性裁决，不得支撑写入"
        )
        self.assertEqual(result["decision"], "不通过")
        self.assertEqual(result["evidence_refs"], [])

    def test_legacy_gn004_source_no_longer_supports_write(self) -> None:
        """2026-11-16 切薄：历史旧 source 名（gn004 / gn-004）归一后仍不赋予支撑力。

        事件类型 `审查_结论` 已非肯定性裁决（`_AFFIRMATIVE_DECISIONS` 不含该类型），
        source 归一不再使该事件成为支撑来源 → supported=False、evidence_refs=[]。
        """
        for legacy_source in ("gn004", "gn-004"):
            review = u2.GovernanceEvent(
                event_type="审查_结论",
                checkpoint_ref="S2:步-legacy",
                decision="通过",
                rationale=f"【锚点域】历史旧名 {legacy_source} 审查结论",
                source=legacy_source,
                closure_status="已闭合",
                id=str(uuid.uuid4()),
                timestamp=datetime.now().astimezone().isoformat(),
            )
            ledger = _MockLedger(events={"S2:步-legacy": [review]})
            u2.set_ledger(ledger)
            result = u2.produce_write_before_decision("S2:步-legacy", "已闭合")
            self.assertFalse(
                result["supported"],
                f"历史旧名 source={legacy_source!r} 归一后仍不得支撑写入",
            )
            self.assertEqual(result["evidence_refs"], [])

    def test_rule_engine_supports_write(self) -> None:
        """source=规则引擎的**肯定性裁决**（allow）→ 治理性来源，支撑对应状态写入。

        N2（2026-10-20 GN-004 复审）：非裁决事件类型 / deny 裁决不得 fail-open；
        本用例仅覆盖 allow 形态（deny 形态见 H1 用例）。
        """
        ruling = _event(
            closure_status="未闭合", source="规则引擎", decision="allow",
            event_type="permission_裁决",
        )
        ledger = _MockLedger(events={"S2:步3": [ruling]})
        u2.set_ledger(ledger)
        result = u2.produce_write_before_decision("S2:步3", "未闭合")
        self.assertTrue(result["supported"])
        self.assertEqual(result["decision"], "通过")

    def test_no_events_unsupported_not_blocked(self) -> None:
        """replay 返回空列表（无任何事件）→ supported=False、decision="不通过"、
        evidence_refs=[]，**不阻断**（不抛异常）。"""
        ledger = _MockLedger(raise_not_found=False)
        u2.set_ledger(ledger)
        result = u2.produce_write_before_decision("S2:步1", "已闭合")
        self.assertFalse(result["supported"], "无事件支撑 → supported=False")
        self.assertEqual(result["decision"], "不通过")
        self.assertEqual(result["evidence_refs"], [])

    def test_not_found_align_record_allowed_not_blocked(self) -> None:
        """replay 抛 CheckpointNotFoundError（U1 无记录归一）→ 无同源证据
        （supported=False），但「未闭合」相对现状属对齐现状（T0 记录级）
        → allow / decision="通过"，不阻断。

        2026-10-19 人类裁定 EC-7 ④（分级锚点闸门）：旧「所有写入恒需支撑」语义
        由「对齐现状可写 / 声明级按需支撑 / 关键级必人类」替代。
        """
        ledger = _MockLedger()  # 无预设事件 → replay 抛 CheckpointNotFoundError
        u2.set_ledger(ledger)
        result = u2.produce_write_before_decision("S2:步1", "未闭合")
        self.assertFalse(result["supported"], "无同源证据：supported 为 False")
        self.assertEqual(result["tier"], "T0")
        self.assertEqual(result["exit"], "allow")
        self.assertEqual(result["decision"], "通过")
        self.assertEqual(result["evidence_refs"], [])

    def test_system_auto_not_supporting(self) -> None:
        """仅 source=系统自动 的标注事件（U2 自身诊断）→ 不算外部 agent 操作
        → supported=False（即便其 closure_status 与 claimed_state 一致）。"""
        ledger = _MockLedger(
            events={"S2:步1": [_event(closure_status="已闭合", source="系统自动")]}
        )
        u2.set_ledger(ledger)
        result = u2.produce_write_before_decision("S2:步1", "已闭合")
        self.assertFalse(
            result["supported"], "系统自动标注事件不构成对应 agent 操作支撑"
        )
        self.assertEqual(result["decision"], "不通过")
        self.assertEqual(result["evidence_refs"], [])

    def test_wrong_claimed_state_closed_fact_denies(self) -> None:
        """账本已有已闭合事实（显式治理裁决 allow）而声称未闭合 → 解离 deny。

        2026-10-19 人类裁定 EC-7 ④ + 2026-10-20 H3-A（账本事实口径）：
        闸门按「写入方向 + 权重」分级；已有已闭合事实时无支撑下撤 = 解离，
        不得写入（不得无据撤销已闭合事实）。
        """
        ledger = _MockLedger(
            events={
                "S2:步1": [
                    _event(
                        closure_status="已闭合", source="人类裁决",
                        decision="allow", event_type="permission_裁决",
                    )
                ]
            }
        )
        u2.set_ledger(ledger)
        result = u2.produce_write_before_decision("S2:步1", "未闭合")
        self.assertFalse(result["supported"])
        self.assertEqual(result["direction"], "diverge")
        self.assertEqual(result["exit"], "deny")
        self.assertEqual(result["decision"], "不通过")

    def test_result_shape(self) -> None:
        """判定记录字段完整（checkpoint_ref/claimed_state/supported/
        evidence_refs/decision）。"""
        ledger = _MockLedger(
            events={
                "S2:步1": [_event(closure_status="当前不可判定", source="人类裁决")]
            }
        )
        u2.set_ledger(ledger)
        result = u2.produce_write_before_decision("S2:步1", "当前不可判定")
        for field in (
            "checkpoint_ref",
            "claimed_state",
            "supported",
            "evidence_refs",
            "decision",
        ):
            self.assertIn(field, result)
        self.assertIsInstance(result["supported"], bool)
        self.assertIsInstance(result["evidence_refs"], list)
        self.assertIn(result["decision"], ("通过", "不通过"))

    def test_invalid_claimed_state_raises(self) -> None:
        """claimed_state 非三值枚举（如"已完成"二值降级）→ ValueError。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        with self.assertRaises(ValueError):
            u2.produce_write_before_decision("S2:步1", "已完成")
        with self.assertRaises(ValueError):
            u2.produce_write_before_decision("S2:步1", "")

    def test_empty_checkpoint_ref_raises(self) -> None:
        """checkpoint_ref 为空 / 非字符串 → ValueError。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        with self.assertRaises(ValueError):
            u2.produce_write_before_decision("", "已闭合")
        with self.assertRaises(ValueError):
            u2.produce_write_before_decision(None, "已闭合")  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            u2.produce_write_before_decision("  ", "已闭合")

    def test_ledger_not_injected_raises(self) -> None:
        """ledger 未注入（未调用 set_ledger）→ ProjectionNotReadyError（素材
        不足，非阻断场景）。"""
        with self.assertRaises(u2.ProjectionNotReadyError):
            u2.produce_write_before_decision("S2:步1", "已闭合")


# ---- 3. 公开 API 导出 ------------------------------------------------------------


class TestPublicApiExport(unittest.TestCase):
    """Task 5 新增 API 均经 __init__.py 公开导出。"""

    def test_write_before_decision_public_api_exported(self) -> None:
        for name in ("produce_write_before_decision", "WriteBeforeDecision"):
            self.assertTrue(hasattr(u2, name), f"公开 API 缺失：{name}")

    def test_write_before_decision_names_in_all(self) -> None:
        for name in ("produce_write_before_decision", "WriteBeforeDecision"):
            self.assertIn(name, u2.__all__)


# ---- 入口 -----------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main(verbosity=2)
