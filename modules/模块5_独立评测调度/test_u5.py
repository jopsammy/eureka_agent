# -*- coding: utf-8 -*-
"""U5 独立评测调度自测（S3b Task 3.4 闭合判据：三函数 + 3 异常类 + 四值路由 + 去身份化断言）。

运行方式：模块5 目录下 `python -m pytest test_u5.py -q`。

验证范围（对齐 tasks.md Task 3 四项子任务 + checklist §二 第三层）：
1. detect_trigger：检测 submission_type=gn004 第三类上交返回 Trigger（boundary_type
   固定 plan_step_complete，stage_id/step_id 由 target/trace_id 派生）；无 gn004 返回
   None；事件流中断 / 解析失败抛 TriggerDetectionError。
2. assemble_review_context：正常组装 ReviewContext（产出物引用/契约锚点对照/闭合信号
   证据/功能描述）；材料缺失（stage_id/step_id 空、trigger 非 dict）抛
   ReviewContextAssemblyError；输出静态断言无身份字段（initiator/执行者标识/执行轨迹/
   交互历史三类移除项）。
3. route_conclusion：四值（HARD_BLOCK/SOFT_BLOCK/警示放行/通过）各一条路由分支，全部
   仅回传申请方（sink），不再落 U1（ledger）；无机械行为；回传目标未注入 / 执行失败 /
   结论结构非法抛 ConclusionRoutingError。
4. 3 异常类齐备且继承 Exception；set_ledger / set_conclusion_sink 注入校验。
"""

import inspect
import os
import sys

# 模块5 目录无 __init__.py，直接注入本目录后 import 单文件（不依赖包导入）
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
if _MODULE_DIR not in sys.path:
    sys.path.insert(0, _MODULE_DIR)

import pytest

import u5_review_scheduler as u5  # noqa: E402


# ---- Mock 注入目标 ----------------------------------------------------------------


class _MockLedger:
    """满足 U1 append 协议的 mock：记录全部落账事件。"""

    def __init__(self) -> None:
        self.events: list = []

    def append(self, event: dict) -> None:
        self.events.append(event)


class _MockSink:
    """结论回传 mock：记录全部回传的结论。"""

    def __init__(self) -> None:
        self.received: list = []

    def __call__(self, conclusion: dict) -> None:
        self.received.append(conclusion)


class _NoAppend:
    """故意不实现 append 的非法 ledger（注入校验用）。"""


# ---- 测试数据 ---------------------------------------------------------------------


def _gn004_event(**overrides) -> dict:
    """构造一个第三类上交事件（submission_type=GN-004，含 target/trace_id）。"""
    event = {
        "submission_type": "GN-004",
        "submission_id": "sub-001",
        "initiator": "eureka",
        "target": "S3b:Task3",
        "trace_id": "S3b:Task3",
        "what": "完成了 U5 薄实现",
        "why": "S3b Task 3",
        "timestamp": "2026-08-21T10:00:00+08:00",
    }
    event.update(overrides)
    return event


def _valid_conclusion(value: str) -> dict:
    """构造一个结构合法的四值结论。"""
    return {
        "conclusion": value,
        "evidence": ["evidence-1", "evidence-2"],
        "affected_items": ["S3b:Task3"],
    }


def _serialize_context(ctx: u5.ReviewContext) -> str:
    """将 ReviewContext 全部字段值拼接为一个字符串（供去身份化静态断言）。"""
    parts = [ctx.target_checkpoint_ref, ctx.anonymized_context]
    parts.extend(ctx.evidence_refs)
    parts.extend(ctx.review_scope)
    return "\n".join(parts)


# ---- 3 异常类 ---------------------------------------------------------------------


def test_exception_classes_exist_and_inherit_exception() -> None:
    assert issubclass(u5.TriggerDetectionError, Exception)
    assert issubclass(u5.ReviewContextAssemblyError, Exception)
    assert issubclass(u5.ConclusionRoutingError, Exception)


# ---- detect_trigger ---------------------------------------------------------------


def test_detect_trigger_returns_trigger_for_gn004_submission() -> None:
    trigger = u5.detect_trigger([_gn004_event()])
    assert trigger is not None
    # I-3：boundary_type 固定填 plan_step_complete
    assert trigger["boundary_type"] == "plan_step_complete"
    # I-3：stage_id/step_id 由 trace_id/target 派生（trace_id 优先）
    assert trigger["stage_id"] == "S3b"
    assert trigger["step_id"] == "Task3"
    assert trigger["timestamp"] == "2026-08-21T10:00:00+08:00"


def test_detect_trigger_derives_from_target_when_trace_id_absent() -> None:
    trigger = u5.detect_trigger([_gn004_event(trace_id="", target="S2:步1")])
    assert trigger is not None
    assert trigger["stage_id"] == "S2"
    assert trigger["step_id"] == "步1"


def test_detect_trigger_no_separator_uses_source_for_both() -> None:
    trigger = u5.detect_trigger([_gn004_event(trace_id="", target="checkpoint-7")])
    assert trigger is not None
    assert trigger["stage_id"] == "checkpoint-7"
    assert trigger["step_id"] == "checkpoint-7"


def test_detect_trigger_fullwidth_colon_split() -> None:
    trigger = u5.detect_trigger([_gn004_event(trace_id="", target="S3b：步3")])
    assert trigger is not None
    assert trigger["stage_id"] == "S3b"
    assert trigger["step_id"] == "步3"


def test_detect_trigger_normalizes_legacy_submission_type_on_read() -> None:
    """读时归一（2026-08-28 影响面 9）：历史账本中统一前的旧 submission_type
    （gn004 / gn-004）不回填，detect_trigger 读取时归一到标准名 GN-004 再
    比对——旧名事件必须同样触发（双形态共存期查询侧容忍）。"""
    for legacy in ("gn004", "gn-004"):
        trigger = u5.detect_trigger([_gn004_event(submission_type=legacy)])
        assert trigger is not None, f"历史旧名 submission_type={legacy!r} 应触发"
        assert trigger["boundary_type"] == "plan_step_complete"
        assert trigger["stage_id"] == "S3b"
        assert trigger["step_id"] == "Task3"

def test_detect_trigger_returns_none_when_no_gn004() -> None:
    stream = [
        {"submission_type": "contract"},
        {"submission_type": "anchor"},
    ]
    assert u5.detect_trigger(stream) is None


def test_detect_trigger_returns_none_on_empty_stream() -> None:
    assert u5.detect_trigger([]) is None


def test_detect_trigger_detects_nested_payload_submission_type() -> None:
    # submission_type 位于 payload 嵌套（兼容 SubmissionStore 事件形状）
    event = {"event_type": "accepted", "payload": _gn004_event()}
    trigger = u5.detect_trigger([event])
    assert trigger is not None
    assert trigger["boundary_type"] == "plan_step_complete"


def test_detect_trigger_non_dict_event_raises() -> None:
    with pytest.raises(u5.TriggerDetectionError):
        u5.detect_trigger(["not-a-dict"])


def test_detect_trigger_invalid_submission_type_type_raises() -> None:
    with pytest.raises(u5.TriggerDetectionError):
        u5.detect_trigger([{"submission_type": 123}])


def test_detect_trigger_stream_interruption_raises() -> None:
    def broken_stream():
        yield _gn004_event()
        raise RuntimeError("流中断")

    with pytest.raises(u5.TriggerDetectionError):
        u5.detect_trigger(broken_stream())


def test_detect_trigger_consumes_async_iterator() -> None:
    async def async_stream():
        yield _gn004_event()

    trigger = u5.detect_trigger(async_stream())
    assert trigger is not None
    assert trigger["boundary_type"] == "plan_step_complete"


# ---- assemble_review_context ------------------------------------------------------


def test_assemble_review_context_builds_four_fields() -> None:
    trigger: u5.Trigger = {
        "stage_id": "S3b",
        "step_id": "Task3",
        "boundary_type": "plan_step_complete",
        "timestamp": "2026-08-21T10:00:00+08:00",
    }
    ctx = u5.assemble_review_context(trigger)
    assert isinstance(ctx, u5.ReviewContext)
    # 产出物引用
    assert ctx.target_checkpoint_ref == "S3b:Task3"
    # 功能描述（中性化转述，非空）
    assert ctx.anonymized_context
    # 闭合信号证据
    assert ctx.evidence_refs == ["S3b:Task3"]
    # 契约锚点对照
    assert ctx.review_scope


def test_assemble_review_context_missing_material_raises() -> None:
    # stage_id 空
    with pytest.raises(u5.ReviewContextAssemblyError):
        u5.assemble_review_context(
            {"stage_id": "", "step_id": "Task3", "boundary_type": "plan_step_complete", "timestamp": "t"}
        )
    # step_id 空
    with pytest.raises(u5.ReviewContextAssemblyError):
        u5.assemble_review_context(
            {"stage_id": "S3b", "step_id": "", "boundary_type": "plan_step_complete", "timestamp": "t"}
        )


def test_assemble_review_context_non_dict_raises() -> None:
    with pytest.raises(u5.ReviewContextAssemblyError):
        u5.assemble_review_context("not-a-trigger")  # type: ignore[arg-type]


def test_assemble_review_context_strips_identity_fields() -> None:
    """无知之幕第三层：输出静态断言无身份字段（三类移除项）。"""
    trigger: u5.Trigger = {
        "stage_id": "S3b",
        "step_id": "Task3",
        "boundary_type": "plan_step_complete",
        "timestamp": "2026-08-21T10:00:00+08:00",
    }
    ctx = u5.assemble_review_context(trigger)
    text = _serialize_context(ctx)

    forbidden = (
        "initiator",
        "执行者",
        "执行轨迹",
        "交互历史",
        "轨迹",
        "重试",
        "耗时",
        "工具序列",
        "会话记录",
    )
    for word in forbidden:
        assert word not in text, f"去身份化上下文泄漏身份字段词：{word!r}"


def test_assemble_review_context_retains_required_items() -> None:
    """无知之幕第三层保留项：产出物引用 / 契约锚点对照 / 闭合信号证据 / 功能描述。"""
    trigger: u5.Trigger = {
        "stage_id": "S3b",
        "step_id": "Task3",
        "boundary_type": "plan_step_complete",
        "timestamp": "2026-08-21T10:00:00+08:00",
    }
    ctx = u5.assemble_review_context(trigger)
    # 保留项非空（四类保留项齐备）
    assert ctx.target_checkpoint_ref
    assert ctx.anonymized_context
    assert ctx.evidence_refs
    assert ctx.review_scope


def test_assemble_review_context_anonymized_context_neutral_paraphrase() -> None:
    """I-7：功能描述为中性化转述，非 what/why 原文透传（不含原文片段）。"""
    trigger: u5.Trigger = {
        "stage_id": "S3b",
        "step_id": "Task3",
        "boundary_type": "plan_step_complete",
        "timestamp": "2026-08-21T10:00:00+08:00",
    }
    ctx = u5.assemble_review_context(trigger)
    # what/why 原文未进入 trigger，故输出不可能含原文；此处断言转述形态
    assert "针对" in ctx.anonymized_context
    assert "独立核验" in ctx.anonymized_context


# ---- route_conclusion（四值路由 + 无机械行为） ------------------------------------


@pytest.fixture(autouse=True)
def _reset_injection() -> None:
    """每个测试前后重置注入，避免模块级状态泄漏。"""
    u5.set_ledger(None)
    u5.set_conclusion_sink(None)
    yield
    u5.set_ledger(None)
    u5.set_conclusion_sink(None)


@pytest.mark.parametrize(
    "value,expected_closure",
    [
        ("HARD_BLOCK", "未闭合"),
        ("SOFT_BLOCK", "未闭合"),
        ("警示放行", "当前不可判定"),
        ("通过", "已闭合"),
    ],
)
def test_route_conclusion_four_values_route_to_ledger_and_sink(
    value: str, expected_closure: str
) -> None:
    """四值各一条路由分支：全部 = 回传申请方 + 落 U1，且无机械行为（返回 None）。"""
    ledger = _MockLedger()
    sink = _MockSink()
    u5.set_ledger(ledger)
    u5.set_conclusion_sink(sink)

    result = u5.route_conclusion(_valid_conclusion(value))

    # 无机械行为：返回值为 None（不返回任何 interrupt/升级/重派指令）
    assert result is None

    # 回传申请方：sink 收到原结论
    assert len(sink.received) == 1
    assert sink.received[0]["conclusion"] == value
    assert sink.received[0]["evidence"] == ["evidence-1", "evidence-2"]

    # 2026-11-16：GN-004 只回传反馈，不再落 U1 `审查_结论`。
    assert ledger.events == []


def _strip_docstring(source: str) -> str:
    """剥离函数源码中的 docstring（三引号块），仅保留可执行代码。"""
    import re

    return re.sub(r'"""(?:.|\n)*?"""', "", source, count=1)


def test_route_conclusion_no_mechanical_behavior_in_source() -> None:
    """代码级核验：route_conclusion 可执行代码（剥离 docstring）不含 interrupt / 升级等机械行为。"""
    source = _strip_docstring(inspect.getsource(u5.route_conclusion))
    assert "interrupt" not in source.lower()
    assert "abort" not in source.lower()
    assert "升级" not in source


def test_route_conclusion_ledger_only_raises_no_sink() -> None:
    """仅注入 ledger（无 sink）→ 回传目标未注入，抛 ConclusionRoutingError；ledger 不落账。"""
    ledger = _MockLedger()
    u5.set_ledger(ledger)
    with pytest.raises(u5.ConclusionRoutingError):
        u5.route_conclusion(_valid_conclusion("通过"))
    assert ledger.events == []


def test_route_conclusion_sink_only_route() -> None:
    """仅注入 sink（未注入 ledger 不影响回传；ledger 已不参与 route_conclusion）。"""
    sink = _MockSink()
    u5.set_conclusion_sink(sink)
    u5.route_conclusion(_valid_conclusion("警示放行"))
    assert len(sink.received) == 1


def test_route_conclusion_unreachable_raises() -> None:
    """路由目标不可达（ledger 与 sink 均未注入）抛 ConclusionRoutingError。"""
    with pytest.raises(u5.ConclusionRoutingError):
        u5.route_conclusion(_valid_conclusion("通过"))


def test_route_conclusion_invalid_structure_raises() -> None:
    u5.set_ledger(_MockLedger())
    u5.set_conclusion_sink(_MockSink())

    # 非 dict
    with pytest.raises(u5.ConclusionRoutingError):
        u5.route_conclusion("not-a-conclusion")  # type: ignore[arg-type]
    # 四值越界
    with pytest.raises(u5.ConclusionRoutingError):
        u5.route_conclusion(_valid_conclusion("UNKNOWN_VALUE"))
    # evidence 非字符串列表
    with pytest.raises(u5.ConclusionRoutingError):
        u5.route_conclusion({"conclusion": "通过", "evidence": [1, 2], "affected_items": []})
    # affected_items 缺失
    with pytest.raises(u5.ConclusionRoutingError):
        u5.route_conclusion({"conclusion": "通过", "evidence": []})


def test_route_conclusion_sink_failure_raises() -> None:
    """sink 执行失败抛 ConclusionRoutingError（ledger 已不参与路由，不落账）。"""

    class _FailingSink:
        def __call__(self, conclusion: dict) -> None:
            raise RuntimeError("回传失败")

    ledger = _MockLedger()
    u5.set_ledger(ledger)
    u5.set_conclusion_sink(_FailingSink())
    with pytest.raises(u5.ConclusionRoutingError):
        u5.route_conclusion(_valid_conclusion("通过"))
    assert ledger.events == []


# ---- 注入点校验 -------------------------------------------------------------------


def test_set_ledger_rejects_invalid() -> None:
    with pytest.raises(ValueError):
        u5.set_ledger(_NoAppend())


def test_set_conclusion_sink_rejects_non_callable() -> None:
    with pytest.raises(ValueError):
        u5.set_conclusion_sink("not-callable")
