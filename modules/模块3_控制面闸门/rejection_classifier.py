# -*- coding: utf-8 -*-
"""U3 A5 拒绝理由分类登记表 + 反馈组装（Task 4 交付物，F-4 补齐）。

对齐六稿 §5.2 补注分类骨架（2026-08-08 人类裁决）：
拒绝不是单一事件——"被拒绝"可能源于不同层，不同拒绝必须给 agent 不同的反馈。
本模块以**数据驱动分类登记表**承载：拒绝源（source）→ 拒绝类别（category）
→ 内核载体（kernel_carrier）→ 反馈语义（feedback_semantics）→ 反馈模板
（feedback_template）。

核心原则：
1. 分类登记表是扩展点——新增拒绝源只需调用 register_rejection_source 向登记表
   追加一条（source_key/category/kernel_carrier/source_label/feedback_template/
   可选 match 谓词），**不改 evaluate/匹配代码**（spec §五-4：禁止为每种拒绝
   场景写 if 分支）。
2. 反馈组装是模板驱动的——build_rejection_feedback 只做占位符替换，无逐源 if。
3. 红线 4：绝不允许 "unknown errors" 这类无语义反馈——每类反馈文本必须携带
   类别语义（治理边界/权限不足/裁决来源），模板登记时即校验语义化。
4. 治理性拒绝独占裁决（F-4 补齐）：Homura/Geass 独占裁决作为独立拒绝源登记，
   U1 rationale 可区分来源（spec §三 步骤 4 / Case 3）。

四类拒绝类别（六稿 §5.2 补注）：
| 类别 | 含义 | 内核载体 | 反馈语义 |
|------|------|---------|---------|
| 机械约束 mechanical | 工具内部失败（输入不合法/stale content/schema 错误） | ToolFailure | 泛化失败信息（内核已有专门文案） |
| OS 权限 os_permission | 宿主文件系统/进程权限拒绝 | ToolFailure | 泛化失败信息 |
| 外部约束 external_a3 | 资源边界声明命中（A3 deny） | CorrectedError.feedback | **带理由**继续判断 |
| 治理性拒绝 governance | EC-7 人类裁决 / Homura/Geass 独占裁决 | CorrectedError.feedback / DeclinedError / BlockedError | **带裁决理由**，停止等待 |

严格禁止跨模块导入——本文件只依赖本包（u3_control_plane_gate 的 ActionContext /
_normalize_resource，同包内访问，与 a3_declaration 同款模式）与标准库。
U1 落账由统一 deny reply 通道（u3_control_plane_gate.deny_with_classification）
完成，本文件不导入 U1 实现。
"""

from __future__ import annotations

import logging
from typing import Callable, Dict, List, Optional, TypedDict

from .u3_control_plane_gate import ActionContext

logger = logging.getLogger("u3.rejection_classifier")


# ---- 1. 拒绝类别定义（对齐六稿 §5.2 补注分类骨架，四类） ----------------------------


class RejectionCategory(TypedDict):
    """拒绝类别元数据：label + 给 agent 的反馈语义。"""

    label: str
    feedback_semantics: str


REJECTION_CATEGORIES: Dict[str, RejectionCategory] = {
    "mechanical": {
        "label": "机械约束",
        "feedback_semantics": "泛化失败（内核已有专门文案）",
    },
    "os_permission": {
        "label": "OS 权限",
        "feedback_semantics": "泛化失败",
    },
    "external_a3": {
        "label": "外部约束",
        "feedback_semantics": "带理由继续判断",
    },
    "governance": {
        "label": "治理性拒绝",
        "feedback_semantics": "带裁决理由，停止等待",
    },
}


# ---- 2. 拒绝源登记表（数据驱动扩展点，F-4 补齐六条源） -------------------------------


class RejectionSource(TypedDict):
    """单条拒绝源登记：源 → 类别 → 内核载体 → 反馈模板。

    match 为可选谓词：供 classify_denied_context 自动归类被拒上下文（U3 求值
    deny 路径）；显式指定 source_key 的调用方（如 EC-7 人类裁决 / 独占裁决）
    可不填（match=None，仅经 deny_with_classification 显式调用）。
    fallback 标记兜底源（如 A3 外部约束）：仅当无任何具体源命中时使用——保证
    新增登记的具体源（非 fallback）总能优先于兜底源被归类（spec Case 3：
    subagent 直写 public 的 agent 反馈语义 = 外部约束 A3，带理由继续判断）。
    """

    source_key: str
    category: str
    kernel_carrier: str
    source_label: str
    feedback_template: str
    match: Optional[Callable[[ActionContext], bool]]
    fallback: bool


def _match_mechanical(context: ActionContext) -> bool:
    """机械约束不来自 U3 求值上下文——由工具层内核承载（S1 不动，ToolFailure）。

    登记位保留供工具层错误映射消费；U3 求值路径不会命中（返回 False）。
    """
    return False


def _match_os_permission(context: ActionContext) -> bool:
    """OS 权限拒绝由宿主文件系统/进程层承载（ToolFailure），U3 求值不判定。"""
    return False


def _match_a3_resource_boundary(context: ActionContext) -> bool:
    """A3 声明层 deny 兜底（fallback）：其余外部约束（bash run 拦截 / GN-004
    隔离 / subagent 直写 public 等）统一归此源——反馈语义"带理由继续判断"
    （spec Case 3：subagent 直写 public 反馈 = 外部约束 A3）。"""
    return True


# 登记表顺序 = 非 fallback 源的扫描顺序；fallback 源（A3 外部约束）仅在无具体源
# 命中时使用。Homura/Geass 独占裁决为显式源（match=None，F-4 归属 + BlockedError
# 载体），由 deny 路径调用方明确识别独占裁决时经 deny_with_classification 显式
# 指定——自动归类路径不将其作为 subagent 直写 public/.anchors 的反馈语义
# （spec Case 3：该场景反馈语义必须为外部约束 A3 带理由继续判断）。
REJECTION_SOURCES: List[RejectionSource] = [
    {
        "source_key": "mechanical:tool_internal",
        "category": "mechanical",
        "kernel_carrier": "ToolFailure",
        "source_label": "机械约束（工具内部失败：输入不合法/stale content/schema 错误）",
        "feedback_template": "工具执行失败（机械约束：输入不合法/stale content/schema 错误）：{reason}",
        "match": _match_mechanical,
        "fallback": False,
    },
    {
        "source_key": "os:filesystem_permission",
        "category": "os_permission",
        "kernel_carrier": "ToolFailure",
        "source_label": "OS 权限（宿主文件系统/进程权限拒绝）",
        "feedback_template": "操作执行失败（OS 权限不足：宿主文件系统/进程权限拒绝）：{reason}",
        "match": _match_os_permission,
        "fallback": False,
    },
    {
        "source_key": "a3:resource_boundary",
        "category": "external_a3",
        "kernel_carrier": "CorrectedError.feedback",
        "source_label": "外部约束（A3 资源边界声明 deny，硬拒绝）",
        "feedback_template": "该操作被治理边界拒绝（你不能直接写受保护资源）：{resources}；请通过治理上交（governance_submit）机制发起契约变更/锚点写入，经人类裁决后由治理代理执行",
        "match": _match_a3_resource_boundary,
        "fallback": True,  # 兜底源：仅无具体源命中时使用
    },
    {
        "source_key": "governance:ec7_human",
        "category": "governance",
        "kernel_carrier": "CorrectedError.feedback",
        "source_label": "EC-7 人类裁决",
        "feedback_template": "该操作被治理性拒绝（EC-7 人类裁决）：{reason}；已停止等待，不再继续尝试",
        "match": None,  # 由 record_human_decision 显式指定，不经上下文自动归类
        "fallback": False,
    },
    {
        "source_key": "governance:homura_exclusive",
        "category": "governance",
        "kernel_carrier": "BlockedError",
        "source_label": "Homura 独占裁决（状态锚点写入权唯一归属 Homura）",
        "feedback_template": "该操作被治理性拒绝（Homura 独占裁决：状态锚点写入权唯一归属 Homura，非 Homura 不可写 .anchors）：{reason}；已停止等待，不再继续尝试",
        "match": None,  # F-4 归属：由 deny 路径调用方显式指定（BlockedError 载体）
        "fallback": False,
    },
    {
        "source_key": "governance:geass_exclusive",
        "category": "governance",
        "kernel_carrier": "BlockedError",
        "source_label": "Geass 独占裁决（public 契约写入权唯一归属 Geass）",
        "feedback_template": "该操作被治理性拒绝（Geass 独占裁决：public 契约写入权唯一归属 Geass，非 Geass 不可写 public/）：{reason}；已停止等待，不再继续尝试",
        "match": None,  # F-4 归属：由 deny 路径调用方显式指定（BlockedError 载体）
        "fallback": False,
    },
]


# ---- 3. 注册 API（数据驱动扩展点：新增拒绝源仅追加一条，不改匹配代码） -----------------


# 反馈模板中禁止出现的无语义文本（红线 4）：登记时校验，拦截 "unknown errors" 类模板
_BANNED_FEEDBACK_FRAGMENTS = ("unknown errors", "unknown error", "未知错误")

_REQUIRED_SOURCE_FIELDS = (
    "source_key",
    "category",
    "kernel_carrier",
    "source_label",
    "feedback_template",
)


def register_rejection_source(source: dict) -> None:
    """注册新的拒绝源分类（数据驱动扩展点）。

    新增拒绝源只需调用本接口向登记表追加一条——**不改 evaluate/匹配代码**
    （spec §五-4）。类别必须已定义（REJECTION_CATEGORIES），反馈模板必须携带
    治理语义（红线 4：禁止 "unknown errors" 类无语义文本），source_key 不得重复。

    Args:
        source: 拒绝源登记条目：{source_key, category, kernel_carrier,
            source_label, feedback_template, [match], [fallback]}。

    Raises:
        ValueError: 条目缺必填字段 / 类别未定义 / source_key 重复 / 模板无语义。
    """
    if not isinstance(source, dict):
        raise ValueError(
            f"拒绝源登记必须是对象，收到 {type(source).__name__}"
        )
    for field in _REQUIRED_SOURCE_FIELDS:
        if field not in source:
            raise ValueError(f"拒绝源登记缺少必填字段 {field!r}：{source}")
    for field in ("source_key", "source_label", "feedback_template"):
        value = source[field]
        if not isinstance(value, str) or not value:
            raise ValueError(f"拒绝源登记字段 {field!r} 必须为非空字符串：{source}")
    source_key = source["source_key"]
    if any(s["source_key"] == source_key for s in REJECTION_SOURCES):
        raise ValueError(f"拒绝源分类重复登记被拒绝：{source_key!r} 已存在于登记表")
    category = source["category"]
    if category not in REJECTION_CATEGORIES:
        raise ValueError(
            f"拒绝源 {source_key!r} 的类别 {category!r} 未定义，"
            f"应为 {sorted(REJECTION_CATEGORIES)} 之一"
        )
    template = source["feedback_template"]
    lowered = template.lower()
    for banned in _BANNED_FEEDBACK_FRAGMENTS:
        if banned in lowered:
            raise ValueError(
                f"拒绝源 {source_key!r} 的反馈模板含无语义文本 {banned!r}"
                "（红线 4：禁止 'unknown errors' 类反馈）"
            )
    fallback = source.get("fallback", False)
    if not isinstance(fallback, bool):
        raise ValueError(
            f"拒绝源 {source_key!r} 的 fallback 字段必须是布尔值，"
            f"收到 {type(fallback).__name__}"
        )
    REJECTION_SOURCES.append(
        RejectionSource(
            source_key=source_key,
            category=category,
            kernel_carrier=source["kernel_carrier"],
            source_label=source["source_label"],
            feedback_template=template,
            match=source.get("match"),
            fallback=fallback,
        )
    )
    logger.info(
        "拒绝源分类已登记：%s（类别=%s，fallback=%s，当前共 %d 条）",
        source_key, category, fallback, len(REJECTION_SOURCES),
    )


# ---- 4. 分类查询与自动归类 -----------------------------------------------------------


def classify_rejection(source_key: str) -> dict:
    """查询拒绝源分类信息（合并类别元数据：category_label/feedback_semantics）。

    Args:
        source_key: 拒绝源分类键（登记表内，如 "a3:resource_boundary"）。

    Returns:
        dict: {source_key, source_label, category, category_label,
            kernel_carrier, feedback_semantics, feedback_template}。

    Raises:
        ValueError: 拒绝源未登记分类。
    """
    for source in REJECTION_SOURCES:
        if source["source_key"] == source_key:
            category = REJECTION_CATEGORIES[source["category"]]
            return {
                "source_key": source_key,
                "source_label": source["source_label"],
                "category": source["category"],
                "category_label": category["label"],
                "kernel_carrier": source["kernel_carrier"],
                "feedback_semantics": category["feedback_semantics"],
                "feedback_template": source["feedback_template"],
            }
    raise ValueError(
        f"拒绝源未登记分类：{source_key!r}（拒绝源分类登记表无此条目，"
        "请先 register_rejection_source 登记）"
    )


def classify_denied_context(context: ActionContext) -> str:
    """自动归类被拒上下文 → 拒绝源 source_key（数据驱动：按登记表 match 谓词扫描）。

    供 evaluate() 的 deny 落账与统一 deny reply 通道使用：**两阶段扫描**——
    先按登记表顺序扫非 fallback 源（具体源，新增登记即优先命中），无命中时
    再扫 fallback 源（A3 外部约束兜底）。数据驱动：新增拒绝源只登记分类，
    本扫描循环代码不变（spec §五-4）。

    Args:
        context: 执行动作上下文（被 U3 求值为 deny 的上下文）。

    Returns:
        str: 命中的拒绝源 source_key（无具体源命中时回落 a3:resource_boundary）。
    """
    for source in REJECTION_SOURCES:
        if source.get("fallback"):
            continue
        match = source.get("match")
        if match is not None and match(context):
            return source["source_key"]
    for source in REJECTION_SOURCES:
        if not source.get("fallback"):
            continue
        match = source.get("match")
        if match is not None and match(context):
            return source["source_key"]
    return "a3:resource_boundary"


def describe_classification(source_key: str) -> str:
    """生成 U1 rationale 的分类标注文本（含独占裁决归属）。

    Examples:
        "拒绝分类=外部约束；拒绝源=外部约束（A3 资源边界声明 deny）"
        "拒绝分类=治理性拒绝；拒绝源=Geass 独占裁决（public 契约写入权唯一归属 Geass）"

    Args:
        source_key: 拒绝源分类键。

    Returns:
        str: "拒绝分类=<类别>；拒绝源=<源>" 标注文本。

    Raises:
        ValueError: 拒绝源未登记分类。
    """
    info = classify_rejection(source_key)
    return f"拒绝分类={info['category_label']}；拒绝源={info['source_label']}"


def list_registered_sources() -> List[dict]:
    """返回登记表快照（测试/审计用，含类别合并信息，不含 match 谓词）。"""
    return [
        {
            "source_key": s["source_key"],
            "category": s["category"],
            "category_label": REJECTION_CATEGORIES[s["category"]]["label"],
            "kernel_carrier": s["kernel_carrier"],
            "source_label": s["source_label"],
            "feedback_semantics": REJECTION_CATEGORIES[s["category"]]["feedback_semantics"],
        }
        for s in REJECTION_SOURCES
    ]


# ---- 5. 反馈组装（模板驱动，无逐源 if） -------------------------------------------------


def build_rejection_feedback(
    source_key: str,
    reason: str = "",
    resources: Optional[List[str]] = None,
) -> str:
    """按拒绝源类别组装反馈文本（带治理语义，绝不含 "unknown errors"）。

    模板驱动：仅做 {reason} / {resources} 占位符替换；reason/resources 为空时
    移除对应占位段（含前置分隔符），避免出现悬挂标点。返回值即 reply reject
    的 message（内核经 CorrectedError.feedback 透传给 agent，见内核 edit/write
    feedback 透传分支——只读参考，不修改 opencode/ 基线）。

    Args:
        source_key: 拒绝源分类键。
        reason: 拒绝/裁决理由（可选）。
        resources: 被拒资源列表（可选，外部约束类模板使用）。

    Returns:
        str: 组装好的反馈文本（含类别语义短语）。

    Raises:
        ValueError: 拒绝源未登记分类。
    """
    info = classify_rejection(source_key)
    template = info["feedback_template"]
    text = template.replace("{resources}", ", ".join(resources) if resources else "")
    if not resources:
        text = text.replace("：{resources}", "")
    if reason:
        text = text.replace("{reason}", reason)
    else:
        text = text.replace("：{reason}", "").replace("{reason}", "")
    return text
