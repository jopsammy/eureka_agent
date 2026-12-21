# -*- coding: utf-8 -*-
"""f37 W4（B7 语义 / 发射 / span / 12 条）自测。

运行：``python -X utf8 -m pytest modules/模块2_状态投影引擎/test_u2_b7_w4.py -q``

覆盖（spec §七 W4-CUT = G1-C + G2-A；checklist A-L1-03/04、A-L3-03/04、
A-L7-01/03/04、C-f37-5/6）：

1. **basis / anchor hash（W4-00）**：`basis_key` 规范化与稳定；`anchor_basis_hash`
   优先 `final_result.content_fingerprint`、缺失回退规范 JSON、**不用 mtime/updated_at**；
   同状态重写不产生新 key；`[b7:<basis_key>]` 标记往返。
2. **fold 求值（W4-02 / W4-02b）**：四值证据态 + 四值 reason_code；`consistent`
   保持 bool；五字段与 legacy 全量 replay 在无证据子集逐字一致；**不消费 GN-004**
   （`审查_结论` 不置证据位、不调用 `evaluate_closure`）；陈旧 fold fail-closed。
3. **basis 发射（W4-03 / W4-05）**：第二趟 append=0；basis 变 = 1 解除 + 1 开放；
   ref 消失 → 解除 1 条；`[b7:<key>]` 内嵌 rationale；span 计数；per_trip 需 W≥300 s。
4. **未决诚实（W4-04 / C-f37-6）**：12 条 = UNVERIFIED；`persistentInconsistencies=12`、
   `supportedCount=0` 显式；gauge 不是常数（有支持时会动）。
5. **红先证 + 器械自检**：每条关键判据先证「能红」再判绿（两跑制）；自注记不得
   自我支撑（B7_SEMANTICS §4.1 的假绿路径）。
6. **legacy 兼容**：`reconcile_anchors` 原样可用（u0 现网消费者不破）。
"""

import os
import sys
import unittest
import uuid
from datetime import datetime
from typing import Dict, List, Mapping, Optional

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块2_状态投影引擎 as u2  # noqa: E402
import 模块2_状态投影引擎.u2_annotation_span as span_mod  # noqa: E402
import 模块2_状态投影引擎.u2_state_projection as projection  # noqa: E402
import 模块2_状态投影引擎.u2_upgrade_reconcile as wr  # noqa: E402

POLICY = "b7-policy/test"

#: CONTRACT §6 的 12 个永久不一致 ref（W4 只读输入）
TWELVE_REFS: tuple[str, ...] = (
    "F24:CG:C1:B03-D08-3835538",
    "F24:CG:C1:V04-a-3669199",
    "F24:CG:C1:V04-a-6535524",
    "S2:probe",
    "S3a:Case6:步1",
    "S3a:Case8:anchor-01",
    "S3a:Debug:submit-entry-01",
    "S5:test:anchor-01",
    "Sandbox:CosmologyDoc:anchor-02",
    "T16:4d:probe-homura-boundary-r2-20260905",
    "T16:4d:probe-homura-boundary-r2",
    "sandbox:sanguo-demo:anchor-01",
)

CLOSED = "已闭合"
OPEN = "未闭合"
UND = "当前不可判定"


# ---- 工具 -----------------------------------------------------------------------


def _anchor(
    ref: str,
    status: str = OPEN,
    *,
    fingerprint: Optional[str] = "fp-0001",
    updated_at: str = "2026-10-01T00:00:00+08:00",
    content: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """构造与 ``.anchors/*.json`` 同形的锚点文档（源 A）。"""
    doc: Dict[str, object] = {
        "id": ref,
        "status": status,
        "handover_sections": {"process": "test", "final_result": {}},
        "updated_at": updated_at,
    }
    if fingerprint is not None:
        doc["handover_sections"]["final_result"]["content_fingerprint"] = fingerprint  # type: ignore[index]
    if content:
        doc.update(content)
    return doc


def _fold(
    ref: str,
    mask: int = 0,
    *,
    anchor_hash: str = "fp-0001",
    policy_version: str = POLICY,
) -> Dict[str, object]:
    """构造 W2 ``FoldSnapshot`` 形状的 fold。"""
    return {
        "ref": ref,
        "last_seq": 1,
        "support_mask": mask,
        "gn004_argmax": None,
        "anchor_hash": anchor_hash,
        "policy_version": policy_version,
        "event_count": 1,
    }


def _event(
    ref: str = "S2:步1",
    *,
    event_type: str = "状态_标注",
    decision: str = "标注",
    source: str = "系统自动",
    closure_status: str = UND,
    rationale: str = "【锚点域】test",
    event_id: Optional[str] = None,
    timestamp: Optional[str] = None,
) -> u2.GovernanceEvent:
    return u2.GovernanceEvent(
        event_type=event_type,
        checkpoint_ref=ref,
        decision=decision,
        rationale=rationale,
        source=source,
        closure_status=closure_status,
        id=event_id or str(uuid.uuid4()),
        timestamp=timestamp or datetime.now().astimezone().isoformat(),
    )


class _MockLedger:
    """满足 Ledger 协议的 mock（记录 append；replay 可预设）。"""

    def __init__(self, events: Optional[Mapping[str, List[u2.GovernanceEvent]]] = None) -> None:
        self._events: Dict[str, List[u2.GovernanceEvent]] = dict(events or {})
        self.appended: List[u2.GovernanceEvent] = []

    def replay(self, checkpoint_ref: str) -> List[u2.GovernanceEvent]:
        if checkpoint_ref not in self._events:
            raise u2.CheckpointNotFoundError(f"无记录: {checkpoint_ref!r}")
        return list(self._events[checkpoint_ref])

    def append(self, event: u2.GovernanceEvent) -> None:
        self.appended.append(event)


def _three_refs() -> Dict[str, object]:
    """三个锚点：已闭合 / 未闭合 / 当前不可判定（四值全覆盖的最小集合）。"""
    return {
        "S2:步1": _anchor("S2:步1", CLOSED),
        "S2:步2": _anchor("S2:步2", OPEN),
        "S2:步3": _anchor("S2:步3", UND),
    }


class _LedgerIsolation(unittest.TestCase):
    """统一隔离注入点（避免跨用例污染）。"""

    def setUp(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()

    def tearDown(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()

    # ---- 红先证（两跑制） ------------------------------------------------------

    def red_then_green(self, actual: object, wrong: object, right: object, label: str) -> None:
        """两跑制：RED（对错误期望必须 AssertionError）+ GREEN（正向断言通过）。"""
        red_raised = False
        try:
            self.assertEqual(actual, wrong)
        except AssertionError:
            red_raised = True
        self.assertTrue(
            red_raised,
            f"[红先证失败] 判据恒真：{label} 的实际值 {actual!r} 等于错误期望 {wrong!r}",
        )
        self.assertEqual(actual, right, f"[绿断言失败] {label}")


# ---- 1. basis / anchor hash（W4-00，A-L1-03） -----------------------------------


class TestBasisAndAnchorHash(unittest.TestCase):
    """basis_key 规范化；anchor_basis_hash 取值优先级；同状态重写稳定。"""

    def test_basis_key_deterministic_and_key_order_insensitive(self) -> None:
        fields = span_mod.basis_fields_for(
            ref="S2:步1",
            anchor_status=CLOSED,
            projected_status=UND,
            evidence_state=span_mod.EVIDENCE_UNVERIFIED,
            reason_code=span_mod.REASON_UNVERIFIED,
            anchor_hash="fp-0001",
            policy_version=POLICY,
        )
        key = span_mod.basis_key(fields)
        reversed_fields = dict(reversed(list(fields.items())))
        self.assertEqual(key, span_mod.basis_key(reversed_fields), "字典序不得影响 basis")
        self.assertTrue(span_mod.is_basis_key(key), f"basis 形状非法：{key}")
        self.assertEqual(span_mod.basis_key(fields), key, "同输入必得同 key")

    def test_basis_key_includes_evidence_state(self) -> None:
        """evidence_state 必须在 key 内（否则 UNVERIFIED→SUPPORTED 碰撞，漏发注记）。"""
        base = span_mod.basis_fields_for(
            ref="S2:步1",
            anchor_status=CLOSED,
            projected_status=UND,
            evidence_state=span_mod.EVIDENCE_UNVERIFIED,
            reason_code=span_mod.REASON_UNVERIFIED,
            anchor_hash="fp-0001",
            policy_version=POLICY,
        )
        supported = dict(base)
        supported["evidence_state"] = span_mod.EVIDENCE_SUPPORTED
        supported["reason_code"] = span_mod.REASON_SUPPORTED
        supported["projected_status"] = CLOSED
        self.assertNotEqual(span_mod.basis_key(base), span_mod.basis_key(supported))

    def test_same_status_rewrite_keeps_basis(self) -> None:
        """同状态重写（只动 updated_at）不得产生新 key（W4-00 闭合判据）。"""
        before = _anchor("S2:步1", CLOSED, updated_at="2026-09-01T00:00:00+08:00")
        after = _anchor(
            "S2:步1",
            CLOSED,
            updated_at="2026-10-15T12:00:00+08:00",
            content={"mtime": 123456, "mtime_ns": 999, "size": 42},
        )
        self.assertEqual(
            span_mod.anchor_basis_hash(before),
            span_mod.anchor_basis_hash(after),
            "updated_at / mtime / size 不得进入锚点依据",
        )
        self.assertEqual(
            wr.reconcile_from_fold({}, {"S2:步1": before}, POLICY)["S2:步1"]["basis_key"],
            wr.reconcile_from_fold({}, {"S2:步1": after}, POLICY)["S2:步1"]["basis_key"],
        )

    def test_anchor_basis_hash_prefers_content_fingerprint(self) -> None:
        anchor = _anchor("S2:步1", CLOSED, fingerprint="abc123")
        self.assertEqual(span_mod.anchor_basis_hash(anchor), "abc123")

    def test_anchor_basis_hash_fallback_is_canonical_json_sha256(self) -> None:
        no_fp = _anchor("S2:步1", CLOSED, fingerprint=None)
        value = span_mod.anchor_basis_hash(no_fp)
        self.assertTrue(value.startswith("sha256:"), f"回退哈希须显式前缀：{value}")
        self.assertEqual(len(value), len("sha256:") + 64)
        # 同一内容（不同 updated_at）→ 同一回退哈希
        other = _anchor(
            "S2:步1", CLOSED, fingerprint=None, updated_at="2027-01-01T00:00:00+08:00"
        )
        self.assertEqual(value, span_mod.anchor_basis_hash(other))
        # 内容变化 → 哈希变化（判据不是恒真）
        changed = _anchor("S2:步1", OPEN, fingerprint=None)
        self.assertNotEqual(value, span_mod.anchor_basis_hash(changed))

    def test_basis_field_validation(self) -> None:
        with self.assertRaises(ValueError):
            span_mod.basis_key({"ref": "S2:步1"})
        with self.assertRaises(ValueError):
            span_mod.basis_key(
                {
                    "ref": "S2:步1",
                    "anchor_status": CLOSED,
                    "projected_status": UND,
                    "evidence_state": span_mod.EVIDENCE_UNVERIFIED,
                    "reason_code": span_mod.REASON_UNVERIFIED,
                    "anchor_hash": 123,  # 非字符串
                    "policy_version": POLICY,
                }
            )
        with self.assertRaises(ValueError):
            span_mod.render_basis_marker("b7:not-a-hash")

    def test_basis_marker_roundtrip(self) -> None:
        fields = span_mod.basis_fields_for(
            ref="S2:步1",
            anchor_status=OPEN,
            projected_status=UND,
            evidence_state=span_mod.EVIDENCE_UNVERIFIED,
            reason_code=span_mod.REASON_UNVERIFIED,
            anchor_hash="fp-0001",
            policy_version=POLICY,
        )
        key = span_mod.basis_key(fields)
        marker = span_mod.render_basis_marker(key)
        self.assertEqual(marker, f"[{key}]")
        self.assertEqual(span_mod.extract_basis_key(f"前文{marker}后文"), key)
        self.assertIsNone(span_mod.extract_basis_key("无标记"))

    def test_span_model_roundtrip_and_observe(self) -> None:
        fields = span_mod.basis_fields_for(
            ref="S2:步1",
            anchor_status=OPEN,
            projected_status=UND,
            evidence_state=span_mod.EVIDENCE_UNVERIFIED,
            reason_code=span_mod.REASON_UNVERIFIED,
            anchor_hash="fp-0001",
            policy_version=POLICY,
        )
        key = span_mod.basis_key(fields)
        span = span_mod.new_span(
            basis_key=key,
            ref="S2:步1",
            evidence_state=span_mod.EVIDENCE_UNVERIFIED,
            reason_code=span_mod.REASON_UNVERIFIED,
            count_ledger=1,
            count_observed=0,
            first_event_id="evt-1",
            opened_at="2026-10-20T00:00:00+08:00",
        )
        span_mod.observe_span(span)
        self.assertEqual(span["count_observed"], 1)
        self.assertEqual(span["count_ledger"], 1, "观测不得改变账本条数")
        row = span_mod.span_to_row(span)
        self.assertEqual(row["open"], 1)
        restored = span_mod.span_from_row(row)
        self.assertEqual(restored, span)
        span_mod.close_span(restored, close_event_id="evt-2", closed_at="2026-10-21T00:00:00+08:00")
        self.assertFalse(restored["open"])
        self.assertEqual(restored["close_event_id"], "evt-2")
        with self.assertRaises(ValueError):
            span_mod.observe_span(restored)  # 已解除区间不得继续观测


# ---- 2. fold 求值（W4-02 / W4-02b） ----------------------------------------------


class TestReconcileFromFold(_LedgerIsolation):
    """四值证据态；consistent 保持 bool；五字段兼容；不消费 GN-004。"""

    def test_four_value_mapping(self) -> None:
        """四值映射（9 bit 口径）：bit0=人类裁决+已闭合（支持）/ 对 未闭合 声明即矛盾。"""
        anchors = _three_refs()
        folds = {
            # S2:步1 声明=已闭合，bit0（人类裁决+已闭合）→ 支持
            "S2:步1": _fold("S2:步1", span_mod.mask_bit(0, CLOSED)),
            # S2:步2 声明=未闭合，bit0（人类裁决+已闭合）→ 矛盾（status_index 不同）
            "S2:步2": _fold("S2:步2", span_mod.mask_bit(0, CLOSED)),
        }
        results = wr.reconcile_from_fold(folds, anchors, POLICY)

        supported = results["S2:步1"]
        self.assertEqual(supported["evidence_state"], span_mod.EVIDENCE_SUPPORTED)
        self.assertEqual(supported["reason_code"], span_mod.REASON_SUPPORTED)
        self.assertTrue(supported["consistent"])
        self.assertEqual(supported["projected_status"], CLOSED)
        self.assertEqual(supported["support_mask"], 1, "bit0 = source0 × status0")

        contradicted = results["S2:步2"]
        self.assertEqual(contradicted["evidence_state"], span_mod.EVIDENCE_CONTRADICTED)
        self.assertEqual(contradicted["reason_code"], span_mod.REASON_CONTRADICTED)
        self.assertFalse(contradicted["consistent"])
        self.assertEqual(contradicted["projected_status"], UND, "矛盾不得推出「可信投影」")
        self.assertFalse(contradicted["has_governance_record"], "矛盾证据不算「支撑」")

        no_claim = results["S2:步3"]
        self.assertEqual(no_claim["evidence_state"], span_mod.EVIDENCE_NO_CLAIM)
        self.assertEqual(no_claim["reason_code"], span_mod.REASON_NO_CLAIM)
        self.assertFalse(no_claim["consistent"], "NO_CLAIM 不是「一致」")

    def test_unverified_is_not_consistent(self) -> None:
        results = wr.reconcile_from_fold({}, _three_refs(), POLICY)
        unverified = results["S2:步1"]
        self.assertEqual(unverified["evidence_state"], span_mod.EVIDENCE_UNVERIFIED)
        self.assertEqual(unverified["reason_code"], span_mod.REASON_UNVERIFIED)
        self.assertFalse(unverified["consistent"], "有声明无证据不得判「一致」")
        self.assertEqual(unverified["projected_status"], UND)
        self.assertTrue(unverified["human_intervention"], "legacy 公式保持（未验证需人看）")

    def test_consistent_stays_bool(self) -> None:
        """consistent 必须是 bool（CONTRACT §4：不得改成字符串，破坏现有消费者）。"""
        results = wr.reconcile_from_fold(
            {"S2:步1": _fold("S2:步1", span_mod.mask_bit(0, CLOSED))},
            _three_refs(),
            POLICY,
        )
        for result in results.values():
            self.assertIsInstance(result["consistent"], bool)
        self.assertNotIsInstance(results["S2:步1"]["consistent"], str)

    def test_five_fields_match_legacy_replay_without_evidence(self) -> None:
        """无证据的**有声明**子集：五字段与 legacy 全量 replay 逐字一致（C-f37-5）。

        口径说明（诚实边界）：legacy `consistent` 对「无声明」的 74 个锚点恒 True
        （锚点=UND、投影=UND 的空洞一致，`spec §1.2`）。G1-C 明确 ``consistent =
        (evidence_state == SUPPORTED)`` ⇒ ``NO_CLAIM`` **不再**算一致——这是**被批准的
        语义变更**，故差分口径限定在「有声明但无证据」（UNVERIFIED）子集。
        """
        anchors = _three_refs()
        events = {
            "S2:步1": [_event("S2:步1", closure_status=CLOSED)],
            "S2:步2": [_event("S2:步2", closure_status=OPEN)],
            # S2:步3 无事件（NO_CLAIM）
        }
        u2.set_ledger(_MockLedger(events))
        legacy = u2.reconcile_anchors(
            {ref: doc["status"] for ref, doc in anchors.items()}  # type: ignore[index]
        )
        reference = {
            ref: doc["status"] for ref, doc in anchors.items()  # type: ignore[index]
        }
        folds = {
            ref: _fold(ref, wr.evidence_mask_from_events(events.get(ref, []), status))
            for ref, status in reference.items()
        }
        public = wr.reconcile_from_fold(folds, anchors, POLICY)
        for ref in ("S2:步1", "S2:步2"):
            new_result = public[ref]
            self.assertEqual(new_result["evidence_state"], span_mod.EVIDENCE_UNVERIFIED)
            for field in (
                "checkpoint_ref",
                "anchor_status",
                "projected_status",
                "consistent",
                "has_governance_record",
                "human_intervention",
            ):
                self.assertEqual(
                    new_result[field],
                    legacy[ref][field],
                    f"字段 {field} 与 legacy replay 不一致（ref={ref}）",
                )
        # 被批准的偏差面：NO_CLAIM 的「空洞一致」被移除（G1-C / spec §1.2）
        self.assertTrue(legacy["S2:步3"]["consistent"], "legacy 对 NO_CLAIM 恒报一致")
        self.assertFalse(public["S2:步3"]["consistent"], "NO_CLAIM 不得算一致")

    def test_gn004_review_conclusion_is_not_evidence(self) -> None:
        """G1-C：GN-004 的位**存而不算**（bit6 = GN-004 × 已闭合），不得 SUPPORTED。"""
        events = [
            _event(
                "S2:步1",
                event_type="审查_结论",
                decision="通过",
                source="GN-004",
                closure_status=CLOSED,
                rationale="【锚点域】GN-004 审查通过",
            )
        ]
        mask = wr.evidence_mask_from_events(events, CLOSED)
        self.assertEqual(mask, 0, "2026-11-16：GN-004 不再置 bit6（语义切薄）")
        self.assertEqual(
            mask & span_mod.SUPPORT_MASK_EVIDENCE_BITS,
            0,
            "GN-004 位不属于证据位（source 0/1 之外）",
        )
        assessment = span_mod.assess_evidence(CLOSED, mask)
        self.assertFalse(assessment["support"], "GN-004 不得支撑（G1-C）")
        self.assertFalse(assessment["contradiction"], "GN-004 也不得构成矛盾")
        self.assertFalse(assessment["has_evidence"])
        self.assertEqual(assessment["gn004_mask"], 0, "2026-11-16：GN-004 不再置位")
        result = wr.reconcile_from_fold(
            {"S2:步1": _fold("S2:步1", mask)}, {"S2:步1": _anchor("S2:步1", CLOSED)}, POLICY
        )["S2:步1"]
        self.assertEqual(result["evidence_state"], span_mod.EVIDENCE_UNVERIFIED)
        self.assertFalse(result["consistent"])
        # 无声明锚点 + 同样的 GN-004 位 → NO_CLAIM（不被证据"点亮"）
        und = wr.reconcile_from_fold(
            {"S2:步1": _fold("S2:步1", mask)}, {"S2:步1": _anchor("S2:步1", UND)}, POLICY
        )["S2:步1"]
        self.assertEqual(und["evidence_state"], span_mod.EVIDENCE_NO_CLAIM)

    def test_human_adjudication_is_evidence(self) -> None:
        """正面对照：人类裁决 + 已闭合（bit0）→ SUPPORTED（判定有区分力）。"""
        events = [
            _event(
                "S2:步1",
                event_type="permission_裁决",
                decision="allow",
                source="人类裁决",
                closure_status=CLOSED,
                rationale="【锚点域】人类批准闭合",
            )
        ]
        mask = wr.evidence_mask_from_events(events, CLOSED)
        self.assertEqual(mask, 1, "bit0 = source0(人类裁决) × status0(已闭合)")
        result = wr.reconcile_from_fold(
            {"S2:步1": _fold("S2:步1", mask)}, {"S2:步1": _anchor("S2:步1", CLOSED)}, POLICY
        )["S2:步1"]
        self.assertEqual(result["evidence_state"], span_mod.EVIDENCE_SUPPORTED)
        self.assertTrue(result["consistent"])

    def test_no_gn004_code_path(self) -> None:
        """求值路径不调用 `evaluate_closure`（GN-004 投影源已移除）。"""

        def _boom(*args: object, **kwargs: object) -> str:
            raise AssertionError("reconcile_from_fold 不得调用 evaluate_closure（G1-C）")

        original = wr.evaluate_closure
        wr.evaluate_closure = _boom  # type: ignore[assignment]
        try:
            results = wr.reconcile_from_fold(
                {"S2:步1": _fold("S2:步1", 0)}, _three_refs(), POLICY
            )
        finally:
            wr.evaluate_closure = original  # type: ignore[assignment]
        self.assertEqual(len(results), 3)

    def test_fold_with_gn004_argmax_is_ignored(self) -> None:
        """`gn004_argmax` 有值也不得改变结论（G1-C 不消费）。"""
        fold = _fold("S2:步2", 0)
        fold["gn004_argmax"] = "通过"
        with_argmax = wr.reconcile_from_fold(
            {"S2:步2": fold}, {"S2:步2": _anchor("S2:步2", OPEN)}, POLICY
        )["S2:步2"]
        without = wr.reconcile_from_fold({}, {"S2:步2": _anchor("S2:步2", OPEN)}, POLICY)[
            "S2:步2"
        ]
        for field in ("evidence_state", "reason_code", "basis_key", "consistent"):
            self.assertEqual(with_argmax[field], without[field])

    def test_stale_fold_fail_closed(self) -> None:
        """policy_version / anchor_hash 不一致 → 证据按 0 处理（不得输出「一致」）。"""
        anchors = {"S2:步1": _anchor("S2:步1", CLOSED)}
        stale_policy = _fold(
            "S2:步1", span_mod.mask_bit(0, CLOSED), policy_version="b7-policy/0"
        )
        stale_hash = _fold(
            "S2:步1", span_mod.mask_bit(0, CLOSED), anchor_hash="fp-old"
        )
        for fold in (stale_policy, stale_hash):
            result = wr.reconcile_from_fold({"S2:步1": fold}, anchors, POLICY)["S2:步1"]
            self.assertEqual(result["evidence_state"], span_mod.EVIDENCE_UNVERIFIED)
            self.assertFalse(result["consistent"], "陈旧索引不得输出「一致」")

    def test_differential_60_groups_no_evidence(self) -> None:
        """差分 60 组（W4-02 判据）：无证据子集五字段与 legacy 全量 replay 逐字一致。

        生成方式：固定种子（可复算）；状态覆盖三值；证据面只放「自注记 / 无事件」
        （**不含** GN-004 审查结论——G1-C 已将其切出，属被批准的偏差面）。
        """
        import random

        rng = random.Random(20261029)
        anchors: Dict[str, object] = {}
        events: Dict[str, List[u2.GovernanceEvent]] = {}
        statuses = (CLOSED, OPEN, UND)
        for index in range(60):
            ref = f"Diff:case-{index:02d}"
            anchors[ref] = _anchor(ref, statuses[index % 3])
            mix = rng.choice((0, 0, 1, 2))
            events[ref] = [
                _event(ref, closure_status=paths_status)
                for paths_status in (
                    rng.choice(statuses) for _ in range(mix)
                )
            ]
        u2.set_ledger(_MockLedger(events))
        legacy = u2.reconcile_anchors(
            {ref: doc["status"] for ref, doc in anchors.items()}  # type: ignore[index]
        )
        folds = {
            ref: _fold(
                ref,
                wr.evidence_mask_from_events(events.get(ref, []), doc["status"]),  # type: ignore[index]
                anchor_hash=span_mod.anchor_basis_hash(doc),
            )
            for ref, doc in anchors.items()
        }
        public = wr.reconcile_from_fold(folds, anchors, POLICY)
        self.assertEqual(len(public), 60)
        compared = 0
        no_claim = 0
        for ref, legacy_result in legacy.items():
            new_result = public[ref]
            state = new_result["evidence_state"]
            self.assertIn(
                state, (span_mod.EVIDENCE_UNVERIFIED, span_mod.EVIDENCE_NO_CLAIM)
            )
            fields = [
                "checkpoint_ref",
                "anchor_status",
                "projected_status",
                "consistent",
                "has_governance_record",
                "human_intervention",
            ]
            if state == span_mod.EVIDENCE_NO_CLAIM:
                no_claim += 1
                # 被批准偏差：NO_CLAIM 不再算「空洞一致」（其余五字段仍逐字一致）
                self.assertTrue(legacy_result["consistent"])
                self.assertFalse(new_result["consistent"])
                fields.remove("consistent")
            for field in fields:
                self.assertEqual(
                    new_result[field], legacy_result[field], f"{ref}.{field} 差分不一致"
                )
            compared += 1
        self.assertEqual(compared, 60)
        self.assertGreater(no_claim, 0, "[器械自检] 差分样本未覆盖 NO_CLAIM 路径")

    def test_prior_span_links_basis_and_first_event(self) -> None:
        anchors = {"S2:步1": _anchor("S2:步1", OPEN)}
        first = wr.reconcile_from_fold({}, anchors, POLICY)["S2:步1"]
        span = span_mod.new_span(
            basis_key=first["basis_key"],
            ref="S2:步1",
            evidence_state=span_mod.EVIDENCE_UNVERIFIED,
            reason_code=span_mod.REASON_UNVERIFIED,
            count_ledger=1,
            first_event_id="evt-first",
        )
        second = wr.reconcile_from_fold({}, anchors, POLICY, prior_spans=[span])["S2:步1"]
        self.assertEqual(second["annotation_span_id"], first["basis_key"])
        self.assertEqual(second["logged_event_id"], "evt-first", "N6：改为区间首条")
        self.assertIsNone(first["annotation_span_id"], "无区间时为 None")

    def test_invalid_inputs_raise(self) -> None:
        with self.assertRaises(ValueError):
            wr.reconcile_from_fold([], {}, POLICY)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            wr.reconcile_from_fold({}, [], POLICY)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            wr.reconcile_from_fold({}, {"r": _anchor("r")}, "")
        with self.assertRaises(ValueError):
            wr.reconcile_from_fold({}, {"r": {"id": "r", "status": "已完成"}}, POLICY)


# ---- 3. 发射（W4-03 / W4-05） ---------------------------------------------------


class TestAnnotationEmission(_LedgerIsolation):
    """basis 不变 append=0；basis 变 1 解除 + 1 开放；解除；per_trip 门槛。"""

    def _run(self, anchors: Mapping[str, object], folds: Mapping[str, object], store: "wr.AnnotationStore") -> Dict[str, object]:
        results = wr.reconcile_from_fold(folds, anchors, POLICY, prior_spans=store.to_rows())
        return results

    def test_second_trip_appends_nothing(self) -> None:
        """A-L7-01：第二趟 append=0，且 count_observed 递增、count_ledger 不变。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        anchors = {"S2:步1": _anchor("S2:步1", OPEN)}
        store = wr.AnnotationStore()
        first = wr.emit_annotations(self._run(anchors, {}, store), store)
        self.assertEqual(first["appendCount"], 1, "首趟恰好 1 条开放证据")
        self.assertEqual(len(ledger.appended), 1)
        second = wr.emit_annotations(self._run(anchors, {}, store), store)
        self.assertEqual(second["appendCount"], 0, "basis 不变 → 第二趟 append=0")
        self.assertEqual(len(ledger.appended), 1, "账本不得被重复观测放大")
        span = store.open_span_for("S2:步1")
        assert span is not None
        self.assertEqual(span["count_ledger"], 1)
        self.assertEqual(span["count_observed"], 2, "count_observed 每趟 +1（off-ledger）")

    def test_basis_change_closes_one_opens_one(self) -> None:
        """A-L3-03：basis 变（仍在注记范围内）→ 1 条解除 + 1 条开放证据（append 2）。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        anchors = {"S2:步1": _anchor("S2:步1", OPEN, fingerprint="fp-old")}
        store = wr.AnnotationStore()
        wr.emit_annotations(self._run(anchors, {}, store), store)
        old_basis = store.open_span_for("S2:步1")["basis_key"]  # type: ignore[index]

        # 依据变化但结论仍是 UNVERIFIED（锚点内容/指纹变）→ 换 basis，仍应开区间
        changed_anchors = {"S2:步1": _anchor("S2:步1", OPEN, fingerprint="fp-new")}
        results = self._run(changed_anchors, {}, store)
        self.assertEqual(
            results["S2:步1"]["evidence_state"], span_mod.EVIDENCE_UNVERIFIED
        )
        outcome = wr.emit_annotations(results, store)
        self.assertEqual(outcome["appendCount"], 2, "1 条解除 + 1 条开放")
        self.assertEqual(len(outcome["closed"]), 1)
        self.assertEqual(outcome["closed"][0], old_basis)
        self.assertEqual(len(outcome["opened"]), 1)
        new_basis = outcome["opened"][0]
        self.assertNotEqual(new_basis, old_basis, "依据变化必须换 basis")
        self.assertFalse(store.get(old_basis)["open"], "旧区间应已解除")
        self.assertTrue(store.get(new_basis)["open"])

    def test_unverified_to_supported_closes_without_open(self) -> None:
        """UNVERIFIED → SUPPORTED：1 条解除（reason=recovered）、**0 条开放**。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        anchors = {"S2:步1": _anchor("S2:步1", CLOSED)}
        store = wr.AnnotationStore()
        first = wr.emit_annotations(self._run(anchors, {}, store), store)
        self.assertEqual(first["appendCount"], 1, "首趟 UNVERIFIED → 1 条开放")
        old_basis = store.open_span_for("S2:步1")["basis_key"]  # type: ignore[index]

        support = wr.evidence_mask_from_events(
            [
                _event(
                    "S2:步1",
                    event_type="permission_裁决",
                    decision="allow",
                    source="人类裁决",
                    closure_status=CLOSED,
                    rationale="【锚点域】人类批准闭合",
                )
            ],
            CLOSED,
        )
        results = wr.reconcile_from_fold(
            {"S2:步1": _fold("S2:步1", support)}, anchors, POLICY, prior_spans=store.to_rows()
        )
        self.assertEqual(results["S2:步1"]["evidence_state"], span_mod.EVIDENCE_SUPPORTED)
        outcome = wr.emit_annotations(results, store)
        self.assertEqual(outcome["appendCount"], 1, "只解除，不得开新区间")
        self.assertEqual(outcome["closed"], [old_basis])
        self.assertEqual(outcome["opened"], [])
        self.assertFalse(store.get(old_basis)["open"])
        self.assertIsNone(store.open_span_for("S2:步1"), "SUPPORTED 不得有开放区间")
        close_event = outcome["events"][0]
        self.assertIn("B7 依据解除", close_event["decision"])
        self.assertIn("recovered", close_event["decision"])

    def test_supported_to_unverified_opens_one(self) -> None:
        """SUPPORTED → UNVERIFIED：0 条解除（本就无区间）、恰好 1 条开放。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        anchors = {"S2:步1": _anchor("S2:步1", CLOSED)}
        store = wr.AnnotationStore()
        support = wr.evidence_mask_from_events(
            [
                _event(
                    "S2:步1",
                    event_type="permission_裁决",
                    decision="allow",
                    source="人类裁决",
                    closure_status=CLOSED,
                    rationale="【锚点域】人类批准闭合",
                )
            ],
            CLOSED,
        )
        first = wr.emit_annotations(
            wr.reconcile_from_fold({"S2:步1": _fold("S2:步1", support)}, anchors, POLICY),
            store,
        )
        self.assertEqual(first["appendCount"], 0, "SUPPORTED 不发射")
        self.assertEqual(first["suppressed"], ["S2:步1"])
        self.assertTrue(store.spans() == [], "SUPPORTED 不得开区间")

        outcome = wr.emit_annotations(self._run(anchors, {}, store), store)
        self.assertEqual(outcome["appendCount"], 1, "恢复为非一致 → 开 1 条")
        self.assertEqual(outcome["closed"], [])
        self.assertEqual(len(outcome["opened"]), 1)
        self.assertIsNotNone(store.open_span_for("S2:步1"))

    def test_contradicted_opens_span(self) -> None:
        """CONTRADICTED 仍属注记范围 → 开 1 条（矛盾必须可审计）。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        anchors = {"S2:步1": _anchor("S2:步1", CLOSED)}
        store = wr.AnnotationStore()
        contradicting = wr.evidence_mask_from_events(
            [
                _event(
                    "S2:步1",
                    event_type="permission_裁决",
                    decision="allow",
                    source="规则引擎",
                    closure_status=OPEN,
                    rationale="【锚点域】规则引擎裁决",
                )
            ],
            OPEN,
        )
        results = wr.reconcile_from_fold(
            {"S2:步1": _fold("S2:步1", contradicting)}, anchors, POLICY
        )
        self.assertEqual(results["S2:步1"]["evidence_state"], span_mod.EVIDENCE_CONTRADICTED)
        outcome = wr.emit_annotations(results, store)
        self.assertEqual(outcome["appendCount"], 1)
        self.assertEqual(len(outcome["opened"]), 1)
        self.assertEqual(outcome["suppressed"], [])
        self.assertIsNotNone(store.open_span_for("S2:步1"))

    def test_no_claim_with_legacy_span_closes_with_no_claim_reason(self) -> None:
        """NO_CLAIM 且已有开放区间（历史遗留/状态回退）→ 1 条解除（reason=no_claim）。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        store = wr.AnnotationStore()
        open_results = wr.reconcile_from_fold(
            {}, {"S2:步1": _anchor("S2:步1", OPEN)}, POLICY
        )
        wr.emit_annotations(open_results, store)
        self.assertIsNotNone(store.open_span_for("S2:步1"))

        no_claim_results = wr.reconcile_from_fold(
            {}, {"S2:步1": _anchor("S2:步1", UND)}, POLICY
        )
        self.assertEqual(
            no_claim_results["S2:步1"]["evidence_state"], span_mod.EVIDENCE_NO_CLAIM
        )
        outcome = wr.emit_annotations(no_claim_results, store)
        self.assertEqual(outcome["appendCount"], 1)
        self.assertEqual(outcome["opened"], [])
        self.assertIn("no_claim", outcome["events"][0]["decision"])

    def test_rationale_embeds_basis_marker(self) -> None:
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        store = wr.AnnotationStore()
        anchors = {"S2:步1": _anchor("S2:步1", OPEN)}
        outcome = wr.emit_annotations(self._run(anchors, {}, store), store)
        event = outcome["events"][0]
        basis = outcome["opened"][0]
        self.assertIn(f"[{basis}]", event["rationale"])
        self.assertEqual(span_mod.extract_basis_key(event["rationale"]), basis)
        self.assertEqual(event["event_type"], "状态_标注")
        self.assertEqual(event["source"], "系统自动")

    def test_ref_gone_closes_span(self) -> None:
        """A-L3-04：basis 关闭（ref 移出对账范围）→ 1 条解除事件，span.open=False。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        store = wr.AnnotationStore()
        anchors = {"S2:步1": _anchor("S2:步1", OPEN), "S2:步2": _anchor("S2:步2", OPEN)}
        wr.emit_annotations(self._run(anchors, {}, store), store)
        basis = store.open_span_for("S2:步2")["basis_key"]  # type: ignore[index]
        shrunk = {"S2:步1": anchors["S2:步1"]}
        outcome = wr.emit_annotations(self._run(shrunk, {}, store), store)
        self.assertEqual(outcome["closed"], [basis])
        self.assertFalse(store.get(basis)["open"])
        self.assertIsNotNone(store.get(basis)["closed_at"])
        closing_events = [e for e in outcome["events"] if "解除" in e["decision"]]
        self.assertEqual(len(closing_events), 1)

    def test_per_trip_requires_window(self) -> None:
        """W4-05：per_trip 必须 W≥300 s，否则回退 per_basis 并显式告警。"""
        fallback = wr.resolve_emit_mode({"EUREKA_B7_EMIT": "per_trip"}, None)
        self.assertEqual(fallback["mode"], "per_basis")
        self.assertTrue(fallback["warnings"], "回退必须显式告警")

        below = wr.resolve_emit_mode({"EUREKA_B7_EMIT": "per_trip"}, 299)
        self.assertEqual(below["mode"], "per_basis")

        allowed = wr.resolve_emit_mode({"EUREKA_B7_EMIT": "per_trip"}, 300)
        self.assertEqual(allowed["mode"], "per_trip")
        self.assertTrue(
            any("[WARN]" in w for w in allowed["warnings"]),  # type: ignore[union-attr]
            "启用 per_trip 也必须显式告警（语义回退）",
        )

        illegal = wr.resolve_emit_mode({"EUREKA_B7_EMIT": "whatever"}, None)
        self.assertEqual(illegal["mode"], "per_basis")
        self.assertTrue(illegal["warnings"])

        default = wr.resolve_emit_mode({}, None)
        self.assertEqual(default["mode"], "per_basis")
        self.assertEqual(default["warnings"], [])

        # 显式开关也不得绕过门槛
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        store = wr.AnnotationStore()
        anchors = {"S2:步1": _anchor("S2:步1", OPEN)}
        results = wr.reconcile_from_fold({}, anchors, POLICY)
        forced = wr.emit_annotations(results, store, mode="per_trip", env={}, window_s=None)
        self.assertEqual(forced["mode"], "per_basis", "显式 per_trip 也必须满足 W≥300 s")
        self.assertTrue(forced["warnings"])

    def test_per_trip_appends_every_trip(self) -> None:
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        store = wr.AnnotationStore()
        anchors = {"S2:步1": _anchor("S2:步1", OPEN)}
        results = self._run(anchors, {}, store)
        first = wr.emit_annotations(results, store, env={"EUREKA_B7_EMIT": "per_trip"}, window_s=300)
        second = wr.emit_annotations(
            self._run(anchors, {}, store), store, env={"EUREKA_B7_EMIT": "per_trip"}, window_s=300
        )
        self.assertEqual(first["mode"], "per_trip")
        self.assertEqual(first["appendCount"], 1)
        self.assertEqual(second["appendCount"], 1, "per_trip = 旧口径，每趟一条")
        self.assertEqual(len(ledger.appended), 2)

    def test_own_annotation_cannot_self_support(self) -> None:
        """假绿路径红先证（B7_SEMANTICS §4.1）：自注记不得变证据、不得翻绿。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        store = wr.AnnotationStore()
        anchors = {"S2:步1": _anchor("S2:步1", CLOSED)}
        outcome = wr.emit_annotations(self._run(anchors, {}, store), store)
        self.assertEqual(outcome["appendCount"], 1)
        # 把刚落的注记当作事件流重算证据位：9 bit 布局里自注记**不置任何位**
        mask = wr.evidence_mask_from_events(outcome["events"], CLOSED)
        self.assertEqual(mask, 0, "自注记不满足肯定裁决谓词 ⇒ mask 必须为 0")
        assessment = span_mod.assess_evidence(CLOSED, mask)
        self.assertFalse(assessment["support"])
        self.assertFalse(assessment["contradiction"])
        self.assertFalse(assessment["has_evidence"])
        self.assertFalse(assessment["self_annotation"], "9 bit 布局无自注记位（恒 False）")
        result = wr.reconcile_from_fold(
            {"S2:步1": _fold("S2:步1", mask)}, anchors, POLICY
        )["S2:步1"]
        self.assertFalse(result["consistent"], "自注记不得把未验证翻成「一致」")


# ---- 3b. 9 bit 契约（与 W2 `b7_readmodel` 同序同位） ----------------------------


def _load_w2_readmodel():
    """按文件路径加载 W2 `b7_readmodel`（避免触发模块0 包级重依赖导入）。"""
    import importlib.util

    path = os.path.join(_PACKAGE_ROOT, "模块0_核适配层", "b7_readmodel.py")
    if not os.path.exists(path):
        return None
    spec = importlib.util.spec_from_file_location("f37_w2_readmodel_parity", path)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestNineBitMaskContract(_LedgerIsolation):
    """9 bit 位布局；G1-C 只消费 source 0/1；GN-004 位存而不算；自注记不置位。"""

    SOURCES = ("人类裁决", "规则引擎", "GN-004")
    STATUSES = ("已闭合", "未闭合", "当前不可判定")

    def test_bit_layout_matches_contract(self) -> None:
        expected = 0
        for source_index, source in enumerate(self.SOURCES):
            for status_index, status in enumerate(self.STATUSES):
                bit = span_mod.mask_bit(source_index, status)
                self.assertEqual(bit, 1 << (source_index * 3 + status_index))
                expected |= bit
        self.assertEqual(expected, span_mod.SUPPORT_MASK_MAX, "9 bit 全布局")
        self.assertEqual(expected, 0b111111111)
        self.assertEqual(span_mod.SUPPORT_MASK_EVIDENCE_BITS, 0b000111111, "source 0/1")
        self.assertEqual(span_mod.SUPPORT_MASK_GN004_BITS, 0b111000000, "source 2")
        self.assertEqual(span_mod.SUPPORT_SOURCES, self.SOURCES, "来源顺序与 W2 同序")
        self.assertEqual(span_mod.SUPPORT_STATUSES, self.STATUSES, "状态顺序与 W2 同序")
        with self.assertRaises(ValueError):
            span_mod.mask_bit(3, "已闭合")
        with self.assertRaises(ValueError):
            span_mod.mask_bit(0, "已完成")

    def test_human_closed_bit0_supports_closed_claim(self) -> None:
        """红先证：人类裁决+已闭合（bit0）→ SUPPORTED（且不得被判成 CONTRADICTED）。"""
        assessment = span_mod.assess_evidence(CLOSED, span_mod.mask_bit(0, CLOSED))
        self.red_then_green(
            assessment["evidence_state"],
            span_mod.EVIDENCE_CONTRADICTED,
            span_mod.EVIDENCE_SUPPORTED,
            "bit0 → SUPPORTED",
        )
        self.assertTrue(assessment["support"])
        self.assertFalse(assessment["contradiction"])
        self.assertEqual(assessment["projected_status"], CLOSED)

    def test_rule_engine_open_bit4_contradicts_closed_claim(self) -> None:
        """红先证：规则引擎+未闭合（bit4）对 **已闭合** 声明 → CONTRADICTED。"""
        bit = span_mod.mask_bit(1, OPEN)
        self.assertEqual(bit, 1 << 4, "规则引擎(source1) × 未闭合(status1) = bit4")
        assessment = span_mod.assess_evidence(CLOSED, bit)
        self.red_then_green(
            assessment["evidence_state"],
            span_mod.EVIDENCE_UNVERIFIED,
            span_mod.EVIDENCE_CONTRADICTED,
            "bit4 对已闭合声明 → CONTRADICTED",
        )
        self.assertFalse(assessment["support"])
        self.assertTrue(assessment["contradiction"])
        self.assertFalse(assessment["has_evidence"] is False, "矛盾也是证据")

    def test_rule_engine_open_bit4_supports_open_claim(self) -> None:
        """同一 bit4 对 **未闭合** 声明 → SUPPORTED（判定随 claim 改变，非恒真）。"""
        assessment = span_mod.assess_evidence(OPEN, span_mod.mask_bit(1, OPEN))
        self.assertEqual(assessment["evidence_state"], span_mod.EVIDENCE_SUPPORTED)

    def test_gn004_bits_ignored_for_every_claim(self) -> None:
        """GN-004 三态位（bit6..8）对任意 claim 都不得支撑/矛盾（G1-C）。"""
        for status_index, status in enumerate(self.STATUSES):
            bit = span_mod.mask_bit(2, status)
            for claim, expected in (
                (CLOSED, span_mod.EVIDENCE_UNVERIFIED),
                (OPEN, span_mod.EVIDENCE_UNVERIFIED),
                (UND, span_mod.EVIDENCE_NO_CLAIM),
            ):
                assessment = span_mod.assess_evidence(claim, bit)
                self.assertEqual(
                    assessment["evidence_state"],
                    expected,
                    f"GN-004 位 bit{6 + status_index} 不得影响 claim={claim}",
                )
                self.assertFalse(assessment["support"])
                self.assertFalse(assessment["contradiction"])
                self.assertEqual(assessment["gn004_mask"], bit)
                self.assertEqual(assessment["evidence_mask"], 0)

    def test_self_annotation_sets_no_bit(self) -> None:
        """自注记（状态_标注 / 系统自动）不满足肯定裁决谓词 ⇒ mask 恒 0。"""
        events = [
            _event(
                "S2:步1",
                event_type="状态_标注",
                decision="B7 依据注记：UNVERIFIED",
                source="系统自动",
                closure_status=CLOSED,
                rationale="B7 依据注记（依据区间身份）；[b7:" + "0" * 64 + "]",
            )
        ]
        self.assertEqual(wr.evidence_mask_from_events(events, CLOSED), 0)
        self.assertIsNone(span_mod.support_bit_index(events[0]), "自注记无位索引")

    def test_source_alias_normalization(self) -> None:
        """旧 source 名 `gn004` 读时归一到 GN-004（bit6），仍被语义忽略。"""
        event = _event(
            "S2:步1",
            event_type="审查_结论",
            decision="通过",
            source="gn004",
            closure_status=CLOSED,
            rationale="【锚点域】旧名",
        )
        self.assertIsNone(span_mod.support_bit_index(event), "2026-11-16：GN-004 不再置位")
        self.assertEqual(
            span_mod.assess_evidence(CLOSED, 1 << 6)["evidence_state"],
            span_mod.EVIDENCE_UNVERIFIED,
        )

    def test_mask_parity_with_w2_readmodel(self) -> None:
        """跨模块同一性：同一组事件经 **W2 fold** 与 **W4 mask_from_events** mask 相等。"""
        rm = _load_w2_readmodel()
        if rm is None:  # pragma: no cover —— W2 不在树内时跳过（不伪造绿）
            raise unittest.SkipTest("W2 b7_readmodel 不在树内，无法做同一性校验")

        events: List[u2.GovernanceEvent] = []
        for source_index, source in enumerate(self.SOURCES):
            for status_index, status in enumerate(self.STATUSES):
                ref = f"Parity:{source_index}{status_index}"
                is_gn004 = source == "GN-004"
                events.append(
                    _event(
                        ref,
                        event_type="审查_结论" if is_gn004 else "permission_裁决",
                        decision="通过" if is_gn004 else "allow",
                        source=source,
                        closure_status=status,
                        rationale="【锚点域】parity",
                    )
                )
        # 非证据事件（自注记 / 无锚点域 / 非肯定裁决）也必须两侧同为 0
        events.append(_event("Parity:none", closure_status=CLOSED))
        events.append(
            _event(
                "Parity:none",
                event_type="permission_裁决",
                decision="deny",
                source="人类裁决",
                closure_status=CLOSED,
                rationale="【锚点域】deny 不是肯定裁决",
            )
        )
        events.append(
            _event(
                "Parity:none",
                event_type="permission_裁决",
                decision="allow",
                source="人类裁决",
                closure_status=CLOSED,
                rationale="无锚点域标记",
            )
        )

        tuples = [(index, 0, 0, event) for index, event in enumerate(events)]
        w2_folds = rm.fold_events(tuples, POLICY)
        w4_masks: Dict[str, int] = {}
        for event in events:
            ref = str(event["checkpoint_ref"])
            w4_masks.setdefault(ref, 0)
            w4_masks[ref] = wr.evidence_mask_from_events([event], CLOSED) | w4_masks[ref]

        # 器械自检：9 个证据 ref 的 bit 都必须非 0（否则「全 0 相等」是假绿）
        self.assertGreaterEqual(len(w2_folds), 9)
        self.assertEqual(len(w2_folds), len(w4_masks))
        seen_bits = set()
        for ref, fold in w2_folds.items():
            self.assertEqual(
                fold["support_mask"],
                w4_masks[ref],
                f"W2 fold 与 W4 mask 不一致（ref={ref}）",
            )
            if ref != "Parity:none" and not ref.startswith("Parity:2"):
                self.assertNotEqual(fold["support_mask"], 0, "证据位不得为空（器械自检）")
                seen_bits.add(fold["support_mask"])
        # 2026-11-16：仅人类裁决 / 规则引擎 2 源 × 3 状态 = 6 个有效位；GN-004 位不置位。
        self.assertEqual(len(seen_bits), 6, "6 个有效 (source,status) 组合位应各不相同")
        self.assertEqual(w2_folds["Parity:none"]["support_mask"], 0, "非证据事件不得置位")

        # 红先证：故意把 W4 mask 改一位，比较必须失败（判据非恒真）
        flipped = dict(w4_masks)
        flipped["Parity:00"] ^= 0b10
        self.assertNotEqual(w2_folds["Parity:00"]["support_mask"], flipped["Parity:00"])

    def test_mask_parity_on_real_ledger_refs(self) -> None:
        """真账本逐事件同一性：W2 `support_bit_index` 与 W4 谓词结果必须一致（只读）。

        诚实边界：当前全账本 **0 条 `【锚点域】`** 事件（`B7_SEMANTICS §1.1`），因此本用例
        的观测动作 = 「逐事件比较位索引（两侧同为 None 也算一致）」；器械自检要求
        **实际扫描到 >0 条事件**，而不是要求存在证据（否则会把「没有证据」伪装成绿）。
        证据位的语义同一性由合成用例 `test_mask_parity_with_w2_readmodel` 覆盖。
        """
        rm = _load_w2_readmodel()
        if rm is None:  # pragma: no cover
            raise unittest.SkipTest("W2 b7_readmodel 不在树内")
        ledger = os.path.join(_PACKAGE_ROOT, "模块1_治理事件日志", "data", "events.jsonl")
        if not os.path.exists(ledger):  # pragma: no cover
            raise unittest.SkipTest("账本不在树内")
        import json

        scanned = 0
        anchor_domain = 0
        with open(ledger, encoding="utf-8") as fh:
            for line in fh:
                text = line.strip()
                if not text:
                    continue
                event = json.loads(text)
                self.assertEqual(
                    span_mod.support_bit_index(event),
                    rm.support_bit_index(event),
                    "同一事件的位索引两侧必须一致",
                )
                scanned += 1
                if span_mod.ANCHOR_DOMAIN_MARKER in str(event.get("rationale") or ""):
                    anchor_domain += 1
                if scanned >= 2000:
                    break
        self.assertGreater(scanned, 0, "[器械自检] 未扫描到任何事件 → 观测未发生")
        self.assertEqual(
            anchor_domain,
            0,
            "当前账本应为 0 条锚点域事件（若变为 >0，需重跑证据脚本并更新 B7_SEMANTICS 口径）",
        )


# ---- 4. 12 条未决诚实（W4-04 / C-f37-6） ----------------------------------------


class TestTwelvePersistentInconsistencies(_LedgerIsolation):
    """12 条 = UNVERIFIED；persistentInconsistencies=12；supportedCount=0 显式。"""

    def _universe(self) -> Dict[str, object]:
        anchors: Dict[str, object] = {
            ref: _anchor(ref, OPEN if index % 2 == 0 else CLOSED)
            for index, ref in enumerate(TWELVE_REFS)
        }
        for index in range(74):
            ref = f"Synthetic:und-{index:02d}"
            anchors[ref] = _anchor(ref, UND)
        return anchors

    def test_twelve_unverified_and_gauge_explicit(self) -> None:
        anchors = self._universe()
        results = wr.reconcile_from_fold({}, anchors, POLICY)
        gauge = wr.reconcile_gauge(results, policy_version=POLICY)
        for ref in TWELVE_REFS:
            self.assertEqual(
                results[ref]["evidence_state"],
                span_mod.EVIDENCE_UNVERIFIED,
                f"12 条之一必须为 UNVERIFIED：{ref}",
            )
            self.assertFalse(results[ref]["consistent"], f"12 条不得静默变「一致」：{ref}")
        self.assertEqual(gauge["unverifiedCount"], 12)
        self.assertEqual(gauge["persistentInconsistencies"], 12, "persistentInconsistencies=12 显式")
        self.assertEqual(gauge["supportedCount"], 0, "supportedCount=0 必须显式（0 是响亮信号）")
        self.assertEqual(gauge["noClaimCount"], 74)
        self.assertEqual(gauge["anchorCount"], 86)
        self.assertEqual(gauge["unknownCount"], 0)

    def test_gauge_is_not_constant(self) -> None:
        """gauge 判据不得恒真：出现支持证据时 supportedCount 必须动。

        `F24:CG:C1:B03-D08-3835538` 的声明是「未闭合」⇒ 支持位 = source0 × status1 = bit1。
        """
        anchors = self._universe()
        folds = {
            "S2:probe": _fold("S2:probe", 0),
            "F24:CG:C1:B03-D08-3835538": _fold(
                "F24:CG:C1:B03-D08-3835538",
                span_mod.mask_bit(0, OPEN),
                anchor_hash=span_mod.anchor_basis_hash(anchors["F24:CG:C1:B03-D08-3835538"]),
            ),
        }
        gauge = wr.reconcile_gauge(wr.reconcile_from_fold(folds, anchors, POLICY))
        self.assertEqual(gauge["supportedCount"], 1)
        self.assertEqual(gauge["persistentInconsistencies"], 11)

    def test_twelve_refs_marked_by_contract(self) -> None:
        self.assertEqual(len(TWELVE_REFS), 12)
        self.assertEqual(len(set(TWELVE_REFS)), 12, "12 个 ref 不得重复")

    def test_emission_scope_twelve_spans_no_claim_zero(self) -> None:
        """发射范围（C-f37-6/G2-A）：12 个 UNVERIFIED → 12 open span；74 NO_CLAIM → 0。

        并验证首趟 append = **12**（≤ outbox 12 行/趟 ⇒ 单趟收敛，W7「第二趟 append=0」可成立）。
        """
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        anchors = self._universe()
        results = wr.reconcile_from_fold({}, anchors, POLICY)
        gauge = wr.reconcile_gauge(results, policy_version=POLICY)
        # gauge 仍统计全量 86
        self.assertEqual(gauge["anchorCount"], 86)
        self.assertEqual(gauge["unverifiedCount"], 12)
        self.assertEqual(gauge["noClaimCount"], 74)

        store = wr.AnnotationStore()
        first = wr.emit_annotations(results, store)
        open_spans = [span for span in store.spans() if span.get("open")]
        self.assertEqual(len(open_spans), 12, "只为 12 个非一致结论开区间")
        self.assertEqual({span["ref"] for span in open_spans}, set(TWELVE_REFS))
        self.assertEqual(first["appendCount"], 12, "首趟恰好 12 条（单趟 outbox 内）")
        self.assertEqual(len(first["opened"]), 12)
        self.assertEqual(len(first["suppressed"]), 74, "74 个 NO_CLAIM 被抑制（不写账本）")
        self.assertEqual(len(ledger.appended), 12)

        # 第二趟同输入：append=0（W7 门前提）
        second = wr.emit_annotations(
            wr.reconcile_from_fold({}, anchors, POLICY, prior_spans=store.to_rows()), store
        )
        self.assertEqual(second["appendCount"], 0, "第二趟 append=0")
        self.assertEqual(len(ledger.appended), 12, "账本不得被重复观测放大")
        self.assertEqual(
            len([span for span in store.spans() if span.get("open")]), 12
        )
        for span in store.spans():
            self.assertEqual(span["count_ledger"], 1)
            self.assertEqual(span["count_observed"], 2, "count_observed 每趟 +1")
        # 某个 NO_CLAIM ref 始终无区间
        no_claim_ref = "Synthetic:und-00"
        self.assertIsNone(store.open_span_for(no_claim_ref))

    def test_red_first_no_claim_must_not_open(self) -> None:
        """红先证：若把 NO_CLAIM 也开 span，判据必红（证明范围收窄非恒真）。"""
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        anchors = self._universe()
        store = wr.AnnotationStore()
        wr.emit_annotations(wr.reconcile_from_fold({}, anchors, POLICY), store)
        no_claim_ref = "Synthetic:und-00"
        self.red_then_green(
            store.open_span_for(no_claim_ref) is not None,
            True,
            False,
            "NO_CLAIM 不得开 span",
        )
        # 同一判据的另一侧：12 条必须开（否则「全不开」也会绿）
        self.red_then_green(
            store.open_span_for(TWELVE_REFS[0]) is not None,
            False,
            True,
            "UNVERIFIED 必须开 span",
        )
        self.assertEqual(len(ledger.appended), 12)


class TestHistorySpanReadonly(_LedgerIsolation):
    """W4-01：历史折 span 只读（以合成账本验证算法；真实 6,486 行证据见 w4 证据）。"""

    def test_history_spans_group_by_basis_and_keep_one_open(self) -> None:
        legacy_rationale = (
            span_mod.B7_LEGACY_ANNOTATION_PHRASE + span_mod.B7_LEGACY_ANNOTATION_TAG
        )
        events = [
            _event("S2:probe", closure_status=CLOSED, rationale=legacy_rationale, timestamp="2026-10-01T00:00:00+08:00"),
            _event("S2:probe", closure_status=CLOSED, rationale=legacy_rationale, timestamp="2026-10-02T00:00:00+08:00"),
            _event("S2:probe", closure_status=CLOSED, rationale=legacy_rationale, timestamp="2026-10-03T00:00:00+08:00"),
            _event(
                "S2:probe",
                event_type="permission_裁决",
                decision="allow",
                source="人类裁决",
                closure_status=CLOSED,
                rationale="【锚点域】普通裁决（非 B7 注记，不得入 span）",
            ),
        ]
        anchors = {"S2:probe": _anchor("S2:probe", CLOSED)}
        spans = span_mod.build_history_spans(events, anchors, policy_version=POLICY)
        self.assertEqual(len(spans), 1)
        span = spans[0]
        self.assertEqual(span["count_ledger"], 3, "只统计 B7 注记")
        self.assertEqual(span["count_observed"], 0, "历史观测趟数不可伪造")
        self.assertTrue(span["open"])
        self.assertEqual(span["opened_at"], "2026-10-01T00:00:00+08:00")
        self.assertEqual(span["evidence_state"], span_mod.EVIDENCE_UNVERIFIED)
        self.assertTrue(span_mod.is_basis_key(span["basis_key"]))


# ---- 5. 红先证汇总（两跑制） ----------------------------------------------------


class TestRedFirst(_LedgerIsolation):
    """关键判据先证能红：错误期望必 AssertionError，正向断言必通过。"""

    def test_red_first_criteria(self) -> None:
        results = wr.reconcile_from_fold({}, {"S2:步1": _anchor("S2:步1", OPEN)}, POLICY)
        result = results["S2:步1"]

        # ① consistent（UNVERIFIED 不得为真）
        self.red_then_green(result["consistent"], True, False, "UNVERIFIED.consistent")
        # ② evidence_state
        self.red_then_green(
            result["evidence_state"],
            span_mod.EVIDENCE_SUPPORTED,
            span_mod.EVIDENCE_UNVERIFIED,
            "UNVERIFIED.evidence_state",
        )
        # ③ section id 不得误报为一致
        gauge = wr.reconcile_gauge(results)
        self.red_then_green(gauge["supportedCount"], 1, 0, "gauge.supportedCount")
        self.red_then_green(
            gauge["persistentInconsistencies"], 0, 1, "gauge.persistentInconsistencies"
        )
        # ④ 幂等：第二趟 append 数
        ledger = _MockLedger()
        u2.set_ledger(ledger)
        store = wr.AnnotationStore()
        wr.emit_annotations(results, store)
        again = wr.emit_annotations(
            wr.reconcile_from_fold({}, {"S2:步1": _anchor("S2:步1", OPEN)}, POLICY), store
        )
        self.red_then_green(again["appendCount"], 1, 0, "第二趟 appendCount")
        # ⑤ 自检：观测动作确实发生（span 表非空、账本确有 1 条）
        self.assertTrue(store.spans(), "[器械自检] span 表为空 → 本轮观测未发生")
        self.assertEqual(len(ledger.appended), 1, "[器械自检] 首趟未落账 → 观测未发生")
        self.assertEqual(
            sum(1 for e in ledger.appended if span_mod.is_b7_annotation_event(e)),
            1,
            "[器械自检] 落账事件未被识别为 B7 注记",
        )


# ---- 6. legacy 兼容 -------------------------------------------------------------


class TestLegacyCompatibility(_LedgerIsolation):
    """旧 reconcile_anchors 原样可用（u0 现网消费者不破），且新字段不污染 legacy 形状。"""

    def test_legacy_still_logs_intervention(self) -> None:
        ledger = _MockLedger({"S2:步1": [_event("S2:步1", closure_status=UND)]})
        u2.set_ledger(ledger)
        result = u2.reconcile_anchors({"S2:步1": CLOSED})["S2:步1"]
        self.assertTrue(result["human_intervention"])
        self.assertIsNotNone(result["logged_event_id"])
        self.assertEqual(len(ledger.appended), 1)
        self.assertIn(
            span_mod.B7_LEGACY_ANNOTATION_PHRASE,
            ledger.appended[0]["rationale"],
            "legacy 落账口径不得被 W4 改动",
        )

    def test_legacy_result_has_no_new_fields(self) -> None:
        ledger = _MockLedger({"S2:步1": [_event("S2:步1", closure_status=UND)]})
        u2.set_ledger(ledger)
        result = u2.reconcile_anchors({"S2:步1": UND})["S2:步1"]
        for field in ("evidence_state", "reason_code", "basis_key", "annotation_span_id"):
            self.assertNotIn(field, result, "legacy 结论形状不变（add-only 只在新路径）")


if __name__ == "__main__":
    unittest.main(verbosity=2)
