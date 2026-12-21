# -*- coding: utf-8 -*-
"""分级锚点闸门（2026-10-19 人类裁定 EC-7 ④ = 分级，非二元）自测。

运行方式：在模块目录下执行 `python -m pytest test_u2_anchor_gate_tiers.py`。

覆盖（对齐 `20261019_模块0_P5_锚点批准留痕对齐.md §八/§九`）：
1. T0 记录级 / 对齐现状（无外部支撑）→ allow；
2. T1 声明级：无同源支撑 → escalate；有同源支撑 → allow；
3. T2 关键级（AGENTS.md / public 契约 / 支线级·阶段级整体闭合）→ 必人类：
   无支撑 escalate（must_human=True）；有支撑 allow；
4. 解离：试图无支撑撤销已闭合事实 → deny；
5. B7 自掩蔽修复：`_governance_record_supports` 排除 source=系统自动。

红先证：本文件在旧实现（无 tier/exit 字段）上以 KeyError 失败，实现后转绿。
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
import 模块2_状态投影引擎.u2_upgrade_reconcile as upgrade_reconcile  # noqa: E402


class _MockLedger:
    """满足 Ledger 协议（replay + append）的 mock。"""

    def __init__(
        self,
        events: Optional[Dict[str, List[u2.GovernanceEvent]]] = None,
        raise_not_found: bool = False,
    ) -> None:
        self._events: Dict[str, List[u2.GovernanceEvent]] = dict(events or {})
        self.raise_not_found = raise_not_found
        self.appended: List[u2.GovernanceEvent] = []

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
        self._events.setdefault(event["checkpoint_ref"], []).append(event)


def _event(
    checkpoint_ref: str = "S2:步1",
    closure_status: str = "当前不可判定",
    source: str = "系统自动",
    decision: str = "决策",
    event_type: str = "状态_标注",
    anchor_domain: bool = True,
) -> u2.GovernanceEvent:
    return u2.GovernanceEvent(
        event_type=event_type,
        checkpoint_ref=checkpoint_ref,
        decision=decision,
        rationale="【锚点域】依据" if anchor_domain else "依据",
        source=source,
        closure_status=closure_status,
        id=str(uuid.uuid4()),
        timestamp=datetime.now().astimezone().isoformat(),
    )


class AnchorGateTierTestCase(unittest.TestCase):
    """分级闸门三值出口（allow / deny / escalate）+ 权重分级。"""

    def setUp(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()

    def tearDown(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()

    def _gate(self, ledger: _MockLedger, ref: str, claimed: str) -> dict:
        u2.set_ledger(ledger)
        return u2.produce_write_before_decision(ref, claimed)

    # ---- T0：对齐现状 / 记录级 → allow（免外部支撑） -------------------------

    def test_t0_align_undecided_without_support_allows(self) -> None:
        """新建锚点（当前不可判定，无任何事件）→ 对齐现状，T0 allow。"""
        result = self._gate(_MockLedger(), "S2:步1", "当前不可判定")
        self.assertEqual(result["tier"], "T0")
        self.assertEqual(result["direction"], "align")
        self.assertEqual(result["exit"], "allow")
        self.assertEqual(result["decision"], "通过")
        self.assertFalse(result["must_human"])

    def test_t0_align_unclosed_refresh_allows(self) -> None:
        """进展刷新写「未闭合」（现状为当前不可判定）→ 保守对齐，T0 allow。"""
        result = self._gate(_MockLedger(), "S2:步1", "未闭合")
        self.assertEqual(result["tier"], "T0")
        self.assertEqual(result["exit"], "allow")

    # ---- T1：声明级 → 无支撑 escalate / 有支撑 allow ------------------------

    def test_t1_closure_claim_without_support_escalates(self) -> None:
        """声称「已闭合」但无同源治理支撑 → T1 escalate（不静默放行）。"""
        result = self._gate(_MockLedger(), "S2:步1", "已闭合")
        self.assertEqual(result["tier"], "T1")
        self.assertEqual(result["direction"], "diverge")
        self.assertEqual(result["exit"], "escalate")
        self.assertEqual(result["decision"], "不通过")
        self.assertFalse(result["must_human"])

    def test_t1_closure_claim_with_human_support_allows(self) -> None:
        """人类裁决同源支撑（closure=已闭合）→ T1 allow。"""
        ledger = _MockLedger(events={"S2:步1": [
            _event(
                closure_status="已闭合", source="人类裁决", decision="allow",
                event_type="permission_裁决",
            ),
        ]})
        result = self._gate(ledger, "S2:步1", "已闭合")
        self.assertEqual(result["tier"], "T0")
        self.assertEqual(result["direction"], "align", "已有已闭合事实 → 重复声明")
        self.assertEqual(result["exit"], "allow")
        self.assertTrue(result["supported"])

    def test_t1_closure_claim_with_rule_engine_support_allows(self) -> None:
        """③=A：madoka/skip 自动批准落 source=规则引擎，同源支撑同样放行。"""
        ledger = _MockLedger(events={"S2:步1": [
            _event(
                closure_status="已闭合", source="规则引擎", decision="allow",
                event_type="permission_裁决",
            ),
        ]})
        result = self._gate(ledger, "S2:步1", "已闭合")
        self.assertEqual(result["exit"], "allow")
        self.assertEqual(result["evidence_refs"], [ledger._events["S2:步1"][0]["id"]])

    def test_anchor_approved_unclosed_supports_homura_write(self) -> None:
        """B02-V03 式：批准 anchor（handover_status=未闭合）→ Homura 写「未闭合」
        有同源支撑且方向对齐 → allow（合规路径不再恒失败）。"""
        ledger = _MockLedger(events={"F24:CG:C2:V03": [
            _event(
                closure_status="未闭合", source="人类裁决", decision="allow",
                event_type="permission_裁决",
            ),
        ]})
        result = self._gate(ledger, "F24:CG:C2:V03", "未闭合")
        self.assertEqual(result["direction"], "align")
        self.assertEqual(result["exit"], "allow")
        self.assertTrue(result["supported"])

    # ---- T2：关键级 → 必人类 ------------------------------------------------

    def test_t2_agents_md_without_support_escalates_must_human(self) -> None:
        """AGENTS.md 关键级无人类支撑 → escalate + must_human=True。"""
        result = self._gate(_MockLedger(), "AGENTS.md:规则更新", "已闭合")
        self.assertEqual(result["tier"], "T2")
        self.assertEqual(result["exit"], "escalate")
        self.assertTrue(result["must_human"])

    def test_t2_public_contract_even_align_requires_human(self) -> None:
        """public 契约关键级：即便对齐现状，无支撑也必人类（不得静默放行）。"""
        result = self._gate(
            _MockLedger(), "public/schema/example.schema.json", "当前不可判定"
        )
        self.assertEqual(result["tier"], "T2")
        self.assertTrue(result["must_human"])
        self.assertEqual(result["exit"], "escalate")

    def test_t2_branch_closeout_requires_human(self) -> None:
        """支线级整体闭合 → T2 必人类。"""
        result = self._gate(_MockLedger(), "f24 支线级整体闭合", "已闭合")
        self.assertEqual(result["tier"], "T2")
        self.assertTrue(result["must_human"])

    def test_t2_with_human_support_allows(self) -> None:
        """关键级有同源人类裁决支撑 → allow。"""
        ledger = _MockLedger(events={"AGENTS.md": [
            _event(
                closure_status="已闭合", source="人类裁决", decision="allow",
                event_type="permission_裁决",
            ),
        ]})
        result = self._gate(ledger, "AGENTS.md", "已闭合")
        self.assertEqual(result["tier"], "T2")
        self.assertEqual(result["exit"], "allow")
        self.assertTrue(result["supported"])
        self.assertFalse(result["must_human"])

    def test_t2_rule_engine_support_still_requires_human(self) -> None:
        """关键级「必人类」：仅规则引擎（含 madoka/skip 免裁决）支撑仍 escalate。"""
        ledger = _MockLedger(events={"AGENTS.md": [
            _event(
                closure_status="已闭合", source="规则引擎", decision="allow",
                event_type="permission_裁决",
            ),
        ]})
        result = self._gate(ledger, "AGENTS.md", "已闭合")
        self.assertEqual(result["tier"], "T2")
        self.assertTrue(result["supported"], "有同源证据")
        self.assertEqual(result["exit"], "escalate", "但关键级必须人类裁决")
        self.assertTrue(result["must_human"])

    # ---- 解离（H3-A 账本事实）：无支撑撤销已闭合事实 → deny ----------------

    def _closed_fact_event(self, **kwargs) -> u2.GovernanceEvent:
        return _event(
            closure_status="已闭合", source="人类裁决", decision="allow",
            event_type="permission_裁决",
            **kwargs,
        )

    def test_downward_from_closed_without_support_denies(self) -> None:
        """账本已有已闭合事实（anchor 批准 allow），无支撑地写「未闭合」→ deny。"""
        ledger = _MockLedger(events={"S2:步1": [self._closed_fact_event()]})
        result = self._gate(ledger, "S2:步1", "未闭合")
        self.assertEqual(result["direction"], "diverge")
        self.assertEqual(result["exit"], "deny")
        self.assertEqual(result["decision"], "不通过")

    def test_downward_from_closed_with_support_allows(self) -> None:
        """受支持下撤后，当前态=未闭合（D1-b 最近一次裁决）→ 写未闭合为 align。

        下撤本身已是最后一条显式裁决，故写同一状态属记录级对齐（allow）。
        """
        ledger = _MockLedger(events={"S2:步1": [
            self._closed_fact_event(),
            _event(
                closure_status="未闭合", source="人类裁决", decision="allow",
                event_type="permission_裁决",
            ),
        ]})
        result = self._gate(ledger, "S2:步1", "未闭合")
        self.assertEqual(result["direction"], "align")
        self.assertEqual(result["exit"], "allow")
        self.assertTrue(result["supported"])

    def test_reclose_after_retraction_requires_new_support(self) -> None:
        """D1-b：受支持下撤后再声称「已闭合」，旧闭合事件不得自动授权。"""
        ledger = _MockLedger(events={"S2:步1": [
            self._closed_fact_event(),
            _event(
                closure_status="未闭合", source="人类裁决", decision="allow",
                event_type="permission_裁决",
            ),
        ]})
        result = self._gate(ledger, "S2:步1", "已闭合")
        self.assertFalse(result["supported"], "最近一次裁决是未闭合 → 旧闭合不支撑")
        self.assertEqual(result["direction"], "diverge")
        self.assertEqual(result["exit"], "escalate")

    def test_unmarked_permission_allow_not_anchor_domain(self) -> None:
        """D2-a：普通 permission allow（无锚点域标记）不得建立事实/支撑。"""
        ledger = _MockLedger(events={"per_1": [_event(
            checkpoint_ref="per_1", closure_status="已闭合", source="人类裁决",
            decision="allow", event_type="permission_裁决", anchor_domain=False,
        )]})
        result = self._gate(ledger, "per_1", "已闭合")
        self.assertFalse(result["supported"])
        self.assertEqual(result["exit"], "escalate")

    def test_status_annotation_does_not_establish_closed_fact(self) -> None:
        """状态_标注（U2 诊断/简单锚点）不建立已闭合事实 → 写「未闭合」为 align。

        H3-A 防污染口径：只有显式治理裁决事件可建立事实，避免单次标注
        导致状态认知被无穷传递污染。
        """
        ledger = _MockLedger(events={"S2:步1": [
            _event(closure_status="已闭合", source="人类裁决", decision="标注"),
        ]})
        result = self._gate(ledger, "S2:步1", "未闭合")
        self.assertEqual(result["direction"], "align")
        self.assertEqual(result["exit"], "allow")

    def test_deny_event_does_not_establish_closed_fact(self) -> None:
        """deny 裁决不建立已闭合事实（H1 同一口径）。"""
        ledger = _MockLedger(events={"S2:步1": [
            _event(
                closure_status="已闭合", source="人类裁决", decision="deny",
                event_type="permission_裁决",
            ),
        ]})
        result = self._gate(ledger, "S2:步1", "未闭合")
        self.assertFalse(result["supported"])
        self.assertEqual(result["direction"], "align")
        self.assertEqual(result["exit"], "allow")


class DenyNeverSupportsTestCase(unittest.TestCase):
    """H1（2026-10-20 GN-004 复审阻断）：deny 记录不得充当闭合支撑。"""

    def setUp(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()

    def tearDown(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()

    def test_permission_deny_not_supporting(self) -> None:
        events = [_event(
            closure_status="已闭合", source="人类裁决", decision="deny",
            event_type="permission_裁决",
        )]
        self.assertFalse(
            upgrade_reconcile._governance_record_supports(events, "已闭合"),
            "deny 裁决不得充当治理支撑（H1）",
        )

    def test_permission_allow_supporting(self) -> None:
        events = [_event(
            closure_status="已闭合", source="人类裁决", decision="allow",
            event_type="permission_裁决",
        )]
        self.assertTrue(
            upgrade_reconcile._governance_record_supports(events, "已闭合")
        )

    def test_gate_deny_event_does_not_support_closure(self) -> None:
        """真实形态：人类 deny 的上交事件（closure 缺省已闭合）→ 不能支撑「已闭合」。"""
        ledger = _MockLedger(events={"S2:步1": [_event(
            closure_status="已闭合", source="人类裁决", decision="deny",
            event_type="permission_裁决",
        )]})
        u2.set_ledger(ledger)
        result = u2.produce_write_before_decision("S2:步1", "已闭合")
        self.assertFalse(result["supported"], "deny 事件不得计入 evidence_refs")
        self.assertEqual(result["evidence_refs"], [])
        self.assertEqual(result["exit"], "escalate")


class GovernanceRecordSupportsFilterTestCase(unittest.TestCase):
    """R6 自掩蔽修复：U2 自身「状态_标注」（系统自动）不得被当治理支撑。"""

    def test_system_auto_annotation_not_supporting(self) -> None:
        events = [_event(closure_status="已闭合", source="系统自动")]
        self.assertFalse(
            upgrade_reconcile._governance_record_supports(events, "已闭合"),
            "系统自动标注不得充当治理支撑（否则 B7 二次对账自掩蔽）",
        )

    def test_human_decision_still_supporting(self) -> None:
        events = [_event(
            closure_status="已闭合", source="人类裁决", decision="allow",
            event_type="permission_裁决",
        )]
        self.assertTrue(
            upgrade_reconcile._governance_record_supports(events, "已闭合")
        )

    def test_rule_engine_still_supporting(self) -> None:
        events = [_event(
            closure_status="未闭合", source="规则引擎", decision="allow",
            event_type="permission_裁决",
        )]
        self.assertTrue(
            upgrade_reconcile._governance_record_supports(events, "未闭合")
        )

    def test_non_decision_event_type_not_supporting(self) -> None:
        """N2：未列举事件类型（状态_标注/契约_违规）不得 fail-open 成支撑。"""
        for event_type in ("状态_标注", "契约_违规", "未知类型"):
            events = [_event(
                closure_status="已闭合", source="人类裁决", decision="allow",
                event_type=event_type,
            )]
            self.assertFalse(
                upgrade_reconcile._governance_record_supports(events, "已闭合"),
                f"{event_type} 不属显式裁决事件，不得充当支撑",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
