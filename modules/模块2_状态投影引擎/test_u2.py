# -*- coding: utf-8 -*-
"""U2 状态投影引擎自测脚本（S2 Task 1 填肉：B1 状态断面投影）。

运行方式：在模块目录下执行 `python test_u2.py`。

验证范围（对应 tasks.md Task 1 闭合判据）：
1. 投影器注册（S1 骨架，保留）：注册成功入表 / 重名抛错 / 类型不合法抛错
2. feed_event 调用链（S1 骨架，保留）：分发到全部投影器 consume
3. StateProjectionProjector（B1 填肉）：事件→checkpoint 映射规则
   （状态_标注 更新状态、审查_结论 更新闭合证据、其余类型不映射、
    checkpoint_ref 为空忽略、同 checkpoint 后者覆盖、顺序保持）
4. query_current_cross_section（S2 行为）：注册表为空抛 ProjectionNotReadyError；
   投影器已注册但未消费事件 → checkpoints 空数组【非异常】；多投影器聚合
5. rebuild_history（S2 行为）：ledger 未注入抛 ProjectionNotReadyError；
   checkpoint 无记录抛 CheckpointNotFoundError；正常回放重建历史断面
6. CrossSection 格式与 stage_seam_contract.schema.json 的
   cross_section_query_result definition 对齐校验（jsonschema）
"""

import copy
import json
import os
import sys
import unittest
from typing import Dict, List, Optional

from jsonschema import Draft7Validator

# 以包方式导入（保证包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块2_状态投影引擎 as u2  # noqa: E402
import 模块2_状态投影引擎.u2_state_projection as projection  # noqa: E402


# ---- Mock 投影器 / Mock Ledger ---------------------------------------------------


class _MockProjector:
    """满足 Projector 协议的 mock：记录 consume 收到的全部事件（无 checkpoints 视图）。"""

    def __init__(self, name: Optional[str] = None) -> None:
        self.name = name
        self.consumed: List[u2.GovernanceEvent] = []

    def consume(self, event: u2.GovernanceEvent) -> None:
        self.consumed.append(event)


class _NoConsume:
    """故意不实现 consume 的非法投影器（用于类型校验测试）。"""

    def __init__(self) -> None:
        self.name = "broken"


class _MockLedger:
    """满足 Ledger 协议（replay）的 mock：按 checkpoint_ref 返回事件列表。

    模拟 U1 的两种"无记录"表现（rebuild_history 均须归一为 CheckpointNotFoundError）：
    - raise_on_missing=True（默认）：抛类名为 CheckpointNotFoundError 的异常（模拟 U1 行为）；
    - raise_on_missing=False：返回空列表。
    """

    def __init__(
        self,
        events_map: Optional[Dict[str, List[u2.GovernanceEvent]]] = None,
        raise_on_missing: bool = True,
    ) -> None:
        self._events_map = dict(events_map or {})
        self._raise_on_missing = raise_on_missing

    def replay(self, checkpoint_ref: str) -> List[u2.GovernanceEvent]:
        if checkpoint_ref not in self._events_map:
            if self._raise_on_missing:
                raise u2.CheckpointNotFoundError(
                    f"目标 checkpoint 无记录: {checkpoint_ref!r}"
                )
            return []
        return list(self._events_map[checkpoint_ref])


# ---- 工具 ----------------------------------------------------------------------


def _event(
    event_id: str = "evt_1",
    checkpoint_ref: str = "ck_1",
    event_type: str = "状态_标注",
    closure_status: str = "未闭合",
    decision: str = "继续",
    rationale: str = "测试事件",
    source: str = "系统自动",
    timestamp: str = "2026-08-07T00:00:00",
) -> u2.GovernanceEvent:
    """构造符合 GovernanceEvent 形状的治理事件。"""
    return u2.GovernanceEvent(
        event_type=event_type,
        checkpoint_ref=checkpoint_ref,
        decision=decision,
        rationale=rationale,
        source=source,
        closure_status=closure_status,
        id=event_id,
        timestamp=timestamp,
    )


# ---- 1. 导入与类型 -------------------------------------------------------------


class TestImportsAndTypes(unittest.TestCase):
    """闭合判据：公开 API 可导入、异常类完整、TypedDict 结构可构造。"""

    def test_public_api_importable(self) -> None:
        for name in (
            "register_projector",
            "feed_event",
            "query_current_cross_section",
            "rebuild_history",
            "set_ledger",
            "StateProjectionProjector",
            "Projector",
            "Ledger",
            "ProjectorRegistrationError",
            "CheckpointNotFoundError",
            "ProjectionNotReadyError",
        ):
            self.assertTrue(hasattr(u2, name), f"公开 API 缺失：{name}")

    def test_exceptions_are_exception_subclasses(self) -> None:
        for exc in (
            u2.ProjectorRegistrationError,
            u2.CheckpointNotFoundError,
            u2.ProjectionNotReadyError,
        ):
            self.assertTrue(issubclass(exc, Exception))

    def test_cross_section_shape(self) -> None:
        """CrossSection 结构：{"checkpoints": list[CheckpointStatus]}。"""
        cs: u2.CrossSection = {"checkpoints": []}
        self.assertEqual(cs, {"checkpoints": []})
        cs["checkpoints"].append(
            u2.CheckpointStatus(
                id="ck_1",
                status="未闭合",
                evidence_ref="evt_1",
                handover_sections=u2.HandoverSections(
                    process="p",
                    handover_status="未闭合",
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
        )
        self.assertEqual(len(cs["checkpoints"]), 1)


# ---- 2. 注册表（S1 骨架保留） ----------------------------------------------------


class TestRegister(unittest.TestCase):
    """闭合判据：注册成功入表、重名抛错、类型不合法抛错。"""

    def setUp(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()

    def tearDown(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()

    def test_register_success_enters_registry(self) -> None:
        """判据 1：register_projector 成功后投影器加入注册表。"""
        proj = _MockProjector(name="proj_a")
        u2.register_projector(proj)
        self.assertIn("proj_a", projection._PROJECTOR_REGISTRY)
        self.assertIs(projection._PROJECTOR_REGISTRY["proj_a"], proj)

    def test_register_duplicate_name_raises(self) -> None:
        """同名投影器二次注册抛出 ProjectorRegistrationError。"""
        u2.register_projector(_MockProjector(name="proj_a"))
        with self.assertRaises(u2.ProjectorRegistrationError):
            u2.register_projector(_MockProjector(name="proj_a"))
        # 注册表保持第一个实例不变
        self.assertEqual(len(projection._PROJECTOR_REGISTRY), 1)

    def test_register_duplicate_class_name_raises(self) -> None:
        """缺 name 时以类名判重，同类二次注册同样抛错。"""
        u2.register_projector(_MockProjector())
        with self.assertRaises(u2.ProjectorRegistrationError):
            u2.register_projector(_MockProjector())

    def test_register_distinct_names_ok(self) -> None:
        """不同名投影器可共存于注册表。"""
        u2.register_projector(_MockProjector(name="proj_a"))
        u2.register_projector(_MockProjector(name="proj_b"))
        self.assertEqual(set(projection._PROJECTOR_REGISTRY), {"proj_a", "proj_b"})

    def test_register_without_consume_raises(self) -> None:
        """缺 consume 方法的对象注册抛 ProjectorRegistrationError。"""
        with self.assertRaises(u2.ProjectorRegistrationError):
            u2.register_projector(_NoConsume())  # type: ignore[arg-type]


# ---- 3. feed_event 调用链（S1 骨架保留） ----------------------------------------


class TestFeedEvent(unittest.TestCase):
    """闭合判据：feed_event 触发全部已注册投影器的 consume。"""

    def setUp(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()

    def tearDown(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()

    def test_feed_event_triggers_all_consumers(self) -> None:
        """注册的投影器 consume 在 feed_event 时被调用，且收到同一事件对象。"""
        p_a = _MockProjector(name="proj_a")
        p_b = _MockProjector(name="proj_b")
        u2.register_projector(p_a)
        u2.register_projector(p_b)

        evt = _event(event_id="evt_42")
        u2.feed_event(evt)

        self.assertEqual(len(p_a.consumed), 1, "proj_a 的 consume 应被调用一次")
        self.assertEqual(len(p_b.consumed), 1, "proj_b 的 consume 应被调用一次")
        self.assertIs(p_a.consumed[0], evt, "consume 应收到同一个事件对象")
        self.assertIs(p_b.consumed[0], evt, "consume 应收到同一个事件对象")

    def test_feed_event_fanout_order_preserved(self) -> None:
        """多事件按注册顺序依次分发给每个投影器。"""
        p_a = _MockProjector(name="proj_a")
        u2.register_projector(p_a)
        e1, e2 = _event("evt_1"), _event("evt_2")
        u2.feed_event(e1)
        u2.feed_event(e2)
        self.assertEqual([e["id"] for e in p_a.consumed], ["evt_1", "evt_2"])

    def test_feed_event_no_projectors_no_error(self) -> None:
        """注册表为空时 feed_event 静默返回，不抛错。"""
        u2.feed_event(_event())

    def test_feed_event_reaches_state_projector(self) -> None:
        """feed_event 驱动 StateProjectionProjector：消费后断面非空（1.1 完整通路起点）。"""
        proj = projection.StateProjectionProjector(name="proj_b1")
        u2.register_projector(proj)
        u2.feed_event(_event(event_id="evt_9", checkpoint_ref="ck_9"))
        self.assertEqual(len(proj.checkpoints), 1)
        self.assertEqual(proj.checkpoints[0]["id"], "ck_9")


# ---- 4. StateProjectionProjector 映射规则（B1 填肉） ----------------------------


class TestStateProjectionProjector(unittest.TestCase):
    """闭合判据 1.1/1.4：投影器消费事件 → checkpoint 状态条目（映射规则）。"""

    def test_status_event_upserts_checkpoint_entry(self) -> None:
        """判据 1.1：状态_标注 事件 → checkpoint 条目含 id/status/evidence_ref/handover_sections。"""
        proj = projection.StateProjectionProjector(name="proj_b1")
        proj.consume(
            _event(
                event_id="evt_ck1",
                checkpoint_ref="ck_1",
                closure_status="未闭合",
                decision="继续",
                rationale="检查点 1 推进中",
            )
        )

        cps = proj.checkpoints
        self.assertEqual(len(cps), 1)
        entry = cps[0]
        self.assertEqual(entry["id"], "ck_1")
        self.assertEqual(entry["status"], "未闭合")
        self.assertEqual(entry["evidence_ref"], "evt_ck1")
        hs = entry["handover_sections"]
        self.assertEqual(hs["process"], "检查点 1 推进中")  # 三段交接从事件字段推导
        self.assertEqual(hs["handover_status"], "未闭合")
        self.assertEqual(hs["final_result"]["verification_conclusion"], "继续")
        self.assertEqual(hs["contract_version"], "2.0.0")
        self.assertEqual(len(hs["final_result"]["content_fingerprint"]), 32)

    def test_review_event_updates_closure_evidence(self) -> None:
        """判据 1.4：审查_结论 事件 → 闭合证据更新（映射逻辑预留）。"""
        proj = projection.StateProjectionProjector(name="proj_b1")
        proj.consume(
            _event(event_id="evt_mark", checkpoint_ref="ck_2", closure_status="未闭合")
        )
        proj.consume(
            _event(
                event_id="evt_review",
                checkpoint_ref="ck_2",
                event_type="审查_结论",
                closure_status="已闭合",
                decision="审查通过",
                rationale="GN-004 结论（S3b 后接入）",
            )
        )
        entry = proj.checkpoints[0]
        self.assertEqual(entry["status"], "已闭合")
        self.assertEqual(entry["evidence_ref"], "evt_review")
        self.assertEqual(entry["handover_sections"]["final_result"]["verification_conclusion"], "审查通过")

    def test_later_event_overrides_earlier(self) -> None:
        """同一 checkpoint 多条事件：后者覆盖前者（取最新状态）。"""
        proj = projection.StateProjectionProjector(name="proj_b1")
        proj.consume(_event(event_id="evt_1", checkpoint_ref="ck_1", closure_status="未闭合"))
        proj.consume(
            _event(
                event_id="evt_2",
                checkpoint_ref="ck_1",
                closure_status="当前不可判定",
            )
        )
        entry = proj.checkpoints[0]
        self.assertEqual(entry["status"], "当前不可判定")
        self.assertEqual(entry["evidence_ref"], "evt_2")

    def test_event_without_checkpoint_ref_ignored(self) -> None:
        """checkpoint_ref 为空字符串（事件不指向 checkpoint）→ 忽略，不产生条目。"""
        proj = projection.StateProjectionProjector(name="proj_b1")
        proj.consume(_event(event_id="evt_0", checkpoint_ref=""))
        self.assertEqual(proj.checkpoints, [])

    def test_non_mapped_event_types_ignored(self) -> None:
        """permission_裁决/档位_切换/契约_违规 → B1 不映射，不产生 checkpoint 条目。"""
        proj = projection.StateProjectionProjector(name="proj_b1")
        for etype in ("permission_裁决", "档位_切换", "契约_违规"):
            proj.consume(
                _event(event_id=f"evt_{etype}", checkpoint_ref="ck_x", event_type=etype)
            )
        self.assertEqual(proj.checkpoints, [])

    def test_checkpoint_order_preserved(self) -> None:
        """checkpoint 列表顺序保持首次出现顺序。"""
        proj = projection.StateProjectionProjector(name="proj_b1")
        proj.consume(_event(event_id="evt_1", checkpoint_ref="ck_a"))
        proj.consume(_event(event_id="evt_2", checkpoint_ref="ck_b"))
        proj.consume(_event(event_id="evt_3", checkpoint_ref="ck_a"))
        self.assertEqual([c["id"] for c in proj.checkpoints], ["ck_a", "ck_b"])

    def test_current_cross_section_empty_before_events(self) -> None:
        """投影器未消费任何事件 → 断面 checkpoints 为空数组（合法）。"""
        proj = projection.StateProjectionProjector(name="proj_b1")
        self.assertEqual(proj.current_cross_section(), {"checkpoints": []})


# ---- 5. query_current_cross_section（S2 行为） -----------------------------------


class TestQueryCurrentCrossSection(unittest.TestCase):
    """闭合判据 1.2：query_current_cross_section 的 S2 行为。"""

    def setUp(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()

    def tearDown(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()

    def test_query_without_registered_projector_raises(self) -> None:
        """没有任何投影器注册 → 抛 ProjectionNotReadyError（对齐 pyi）。"""
        with self.assertRaises(u2.ProjectionNotReadyError) as ctx:
            u2.query_current_cross_section()
        self.assertIn("未注册任何投影器", str(ctx.exception))

    def test_query_registered_but_no_event_returns_empty(self) -> None:
        """投影器已注册但未消费任何事件 → checkpoints 为空数组【非异常】。"""
        u2.register_projector(projection.StateProjectionProjector(name="proj_b1"))
        cs = u2.query_current_cross_section()
        self.assertEqual(cs, {"checkpoints": []})

    def test_query_after_events_returns_non_empty(self) -> None:
        """消费事件后查询 → checkpoints 非空（1.5 完整通路）。"""
        proj = projection.StateProjectionProjector(name="proj_b1")
        u2.register_projector(proj)
        proj.consume(_event(event_id="evt_1", checkpoint_ref="ck_1"))
        cs = u2.query_current_cross_section()
        self.assertEqual(len(cs["checkpoints"]), 1)
        self.assertEqual(cs["checkpoints"][0]["id"], "ck_1")

    def test_query_merges_multiple_projectors(self) -> None:
        """多投影器聚合：同 id 由后注册投影器覆盖，顺序保持首次出现。"""
        p1 = projection.StateProjectionProjector(name="proj_a")
        p2 = projection.StateProjectionProjector(name="proj_b")
        u2.register_projector(p1)
        u2.register_projector(p2)
        p1.consume(_event(event_id="evt_1", checkpoint_ref="ck_a", closure_status="未闭合"))
        p1.consume(_event(event_id="evt_2", checkpoint_ref="ck_b", closure_status="未闭合"))
        p2.consume(_event(event_id="evt_3", checkpoint_ref="ck_a", closure_status="已闭合"))

        cs = u2.query_current_cross_section()
        self.assertEqual([c["id"] for c in cs["checkpoints"]], ["ck_a", "ck_b"])
        status_by_id = {c["id"]: c["status"] for c in cs["checkpoints"]}
        self.assertEqual(status_by_id["ck_a"], "已闭合")  # 后注册 p2 覆盖 p1

    def test_query_skips_projector_without_view(self) -> None:
        """未暴露 checkpoints 视图的投影器（协议 mock）被跳过，不抛错。"""
        u2.register_projector(_MockProjector(name="plain_mock"))
        u2.register_projector(projection.StateProjectionProjector(name="proj_b1"))
        # plain_mock 无 checkpoints 视图 → 跳过；proj_b1 无事件 → 空数组
        self.assertEqual(u2.query_current_cross_section(), {"checkpoints": []})


# ---- 6. set_ledger / rebuild_history（S2 行为） ----------------------------------


class TestRebuildHistory(unittest.TestCase):
    """闭合判据 1.3：rebuild_history 从 U1 日志回放重建历史断面。"""

    def setUp(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()
        projection._LEDGER = None

    def tearDown(self) -> None:
        projection._LEDGER = None
        projection._PROJECTOR_REGISTRY.clear()

    def test_rebuild_without_ledger_raises_not_ready(self) -> None:
        """ledger 未注入 → ProjectionNotReadyError（素材不足）。"""
        with self.assertRaises(u2.ProjectionNotReadyError) as ctx:
            u2.rebuild_history("ck_1")
        self.assertIn("未注入", str(ctx.exception))

    def test_rebuild_missing_checkpoint_raises_not_found(self) -> None:
        """目标 checkpoint 无记录（U1 抛 CheckpointNotFoundError）→ 归一为 U2 异常。"""
        u2.set_ledger(_MockLedger(events_map={}, raise_on_missing=True))
        with self.assertRaises(u2.CheckpointNotFoundError):
            u2.rebuild_history("ck_ghost")

    def test_rebuild_missing_checkpoint_empty_replay(self) -> None:
        """目标 checkpoint 无记录（ledger 返回空列表）→ CheckpointNotFoundError。"""
        u2.set_ledger(_MockLedger(events_map={}, raise_on_missing=False))
        with self.assertRaises(u2.CheckpointNotFoundError):
            u2.rebuild_history("ck_ghost")

    def test_rebuild_success_returns_reconstructed_section(self) -> None:
        """正常回放重建：按事件序列重建 checkpoint 断面（1.5 完整通路）。"""
        events = [
            _event(
                event_id="evt_1",
                checkpoint_ref="ck_1",
                closure_status="未闭合",
                timestamp="2026-08-07T00:00:00+08:00",
            ),
            _event(
                event_id="evt_2",
                checkpoint_ref="ck_1",
                closure_status="当前不可判定",
                timestamp="2026-08-07T00:01:00+08:00",
            ),
        ]
        u2.set_ledger(_MockLedger(events_map={"ck_1": events}))

        cs = u2.rebuild_history("ck_1")
        self.assertEqual(len(cs["checkpoints"]), 1)
        entry = cs["checkpoints"][0]
        self.assertEqual(entry["id"], "ck_1")
        self.assertEqual(entry["status"], "当前不可判定")  # 后者覆盖
        self.assertEqual(entry["evidence_ref"], "evt_2")

    def test_rebuild_does_not_pollute_registry(self) -> None:
        """重建使用的临时投影器不写入注册表。"""
        u2.set_ledger(
            _MockLedger(
                events_map={"ck_1": [_event(event_id="evt_1", checkpoint_ref="ck_1")]}
            )
        )
        u2.rebuild_history("ck_1")
        self.assertEqual(projection._PROJECTOR_REGISTRY, {})

    def test_set_ledger_invalid_object_raises(self) -> None:
        """缺 replay 方法的对象注入 → ProjectorRegistrationError。"""

        class _NoReplay:
            pass

        with self.assertRaises(u2.ProjectorRegistrationError):
            u2.set_ledger(_NoReplay())  # type: ignore[arg-type]

    def test_set_ledger_success_injected(self) -> None:
        """合法 ledger 注入成功（set_ledger 后 rebuild 可用）。"""
        ledger = _MockLedger(
            events_map={"ck_1": [_event(event_id="evt_1", checkpoint_ref="ck_1")]}
        )
        u2.set_ledger(ledger)
        self.assertIs(projection._LEDGER, ledger)


# ---- 7. CrossSection 格式与 schema 对齐校验（1.5） --------------------------------


class TestSchemaAlignment(unittest.TestCase):
    """闭合判据 1.5：CrossSection 格式与 stage_seam_contract.schema.json 对齐校验。"""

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
        # cross_section_query_result 内部以 $ref 引用同文档 definitions.handover_sections；
        # 提取为独立 schema 时须内联该引用（同文档 JSON 指针在子 schema 上无法解析）
        schema = copy.deepcopy(contract["definitions"]["cross_section_query_result"])
        handover = copy.deepcopy(contract["definitions"]["handover_sections"])
        schema["properties"]["checkpoints"]["items"]["properties"][
            "handover_sections"
        ] = handover
        cls.validator = Draft7Validator(schema)

    def setUp(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()

    def tearDown(self) -> None:
        projection._PROJECTOR_REGISTRY.clear()

    def test_query_result_matches_schema(self) -> None:
        """query 结果整体通过 cross_section_query_result 校验（含三段交接 $ref）。"""
        proj = projection.StateProjectionProjector(name="proj_schema")
        u2.register_projector(proj)
        proj.consume(
            _event(event_id="evt_a", checkpoint_ref="ck_a", closure_status="未闭合")
        )
        proj.consume(
            _event(
                event_id="evt_b",
                checkpoint_ref="ck_b",
                closure_status="当前不可判定",
            )
        )
        cross_section = u2.query_current_cross_section()
        self.assertEqual(list(self.validator.iter_errors(cross_section)), [])
        self.assertEqual(len(cross_section["checkpoints"]), 2)

    def test_empty_section_matches_schema(self) -> None:
        """空断面（checkpoints=[]）也满足 schema（array 允许空）。"""
        u2.register_projector(projection.StateProjectionProjector(name="proj_schema"))
        cross_section = u2.query_current_cross_section()
        self.assertEqual(list(self.validator.iter_errors(cross_section)), [])

    def test_status_three_value_enum(self) -> None:
        """status 三值枚举校验：非三值触发 schema 校验错误（禁止降级为二值）。"""
        proj = projection.StateProjectionProjector(name="proj_schema")
        u2.register_projector(proj)
        proj.consume(
            _event(
                event_id="evt_bad",
                checkpoint_ref="ck_bad",
                closure_status="已完成",  # 非三值枚举
            )
        )
        cross_section = u2.query_current_cross_section()
        errors = list(self.validator.iter_errors(cross_section))
        self.assertTrue(errors, "非三值 status 应触发 schema 校验错误")


# ---- 入口 ----------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main(verbosity=2)
