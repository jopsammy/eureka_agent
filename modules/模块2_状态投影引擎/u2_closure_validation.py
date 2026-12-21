# -*- coding: utf-8 -*-
"""U2 三值闭合判定（B3）+ 三段交接校验（B5）（S2 Task 3 填肉）。

在 B1（投影）/ B2（检测）之上实现两种治理行为（治理行为清册 B 组）：

1. B3 三值闭合判定（``evaluate_closure``）——基于 GN-004 审查结论判定
   checkpoint 的闭合状态。S2 阶段 GN-004 未立起：无审查结论时所有 checkpoint
   判定为"当前不可判定"——这是**正确行为**（不是 bug）。判定逻辑预留
   GN-004 审查结论输入位（``gn004_conclusion``，格式对齐
   stage_seam_contract.schema.json 的 gn004_review_conclusion definition），
   S3b 接入后三值可推进为"已闭合"或"未闭合"。三值枚举：
   已闭合 | 未闭合 | 当前不可判定，禁止降级为二值。

2. B5 三段交接校验（``validate_handover_sections``）——校验锚点文档是否包含
   handover_sections v2.0.0 完整锚点格式（三段交接 + 语义标注七字段 + 软回滚
   可追溯性 + 契约版本 + 闭合判据实体 + 证据链引用 + 依赖标注，共 16 必填字段），
   格式对齐 handover_sections definition。校验不完整 → 标记为"交接不完整"，
   经 set_ledger 注入的 ledger append 落入 U1 日志（event_type=状态_标注，
   禁止跨模块导入 U1）。

3. B3×B5 联动（``evaluate_and_validate``）——当 checkpoint 信号触发闭合判定
   时，同步校验该 checkpoint 对应锚点的三段交接结构（独立联动入口函数，
   不改动 B2 emit 链路；锚点读取由集成层负责，本函数接收已读取的三段交接）。

严格禁止跨模块导入——本包只依赖 public/interface_stub/ 契约（类型标注）、
public/schema 契约文件（jsonschema 对齐校验）与标准库；U1 落账经 set_ledger
注入的 ledger append（鸭子类型）。GN-004 审查语义（如何产生审查结论）属 S3b
范围，本模块只消费结论输入位，不实现审查逻辑本身。
"""

import json
import logging
import os
import uuid
from datetime import datetime
from typing import List, Optional, TypedDict

import jsonschema

from .u2_state_projection import GovernanceEvent, append_event_to_ledger

logger = logging.getLogger("u2.closure_validation")

# ---- 类型定义（与 stage_seam_contract.schema.json 的 definitions 对齐） ---------


class Gn004ReviewConclusion(TypedDict):
    """GN-004 审查结论（格式对齐 gn004_review_conclusion definition）。

    required 字段：conclusion / evidence / affected_items；conclusion 取值仅
    HARD_BLOCK / SOFT_BLOCK / 警示放行 / 通过 四值枚举之一。S3b 接入后由审查
    方填充，本模块仅消费该输入位（不实现审查语义本身）。
    """

    conclusion: str
    evidence: List[str]
    affected_items: List[str]


class HandoverValidationResult(TypedDict):
    """三段交接校验结果（B5）。

    - valid：是否通过全部校验（三段存在且非空 + handover_status 三值枚举 +
      strict_schema 对齐）；
    - missing_fields：缺失的三段字段名列表；
    - empty_fields：存在但非字符串或 strip 后为空的字段名列表；
    - invalid_status：handover_status 存在但非三值枚举（禁止降级为二值）；
    - errors：jsonschema 对齐校验错误详情（strict_schema=True 时）。
    """

    valid: bool
    missing_fields: List[str]
    empty_fields: List[str]
    invalid_status: bool
    errors: List[str]


class ClosureValidationResult(TypedDict):
    """B3×B5 联动结果：闭合判定 + 三段交接校验（落账标记已发生）。"""

    checkpoint_ref: str
    closure_status: str
    validation: HandoverValidationResult


# ---- 常量：三值闭合枚举 / GN-004 结论四值枚举 / 三段字段 -------------------------

CLOSURE_CLOSED: str = "已闭合"
CLOSURE_OPEN: str = "未闭合"
CLOSURE_UNDECIDED: str = "当前不可判定"

CLOSURE_STATUSES: frozenset[str] = frozenset(
    {CLOSURE_CLOSED, CLOSURE_OPEN, CLOSURE_UNDECIDED}
)

GN004_HARD_BLOCK: str = "HARD_BLOCK"
GN004_SOFT_BLOCK: str = "SOFT_BLOCK"
GN004_WARN_PASS: str = "警示放行"
GN004_PASS: str = "通过"

_GN004_CONCLUSION_VALUES: frozenset[str] = frozenset(
    {GN004_HARD_BLOCK, GN004_SOFT_BLOCK, GN004_WARN_PASS, GN004_PASS}
)

# 三段交接 v2.0.0 的固定字段序（与 stage_seam_contract.schema.json handover_sections
# definition required 顺序一致；S3a Task 8 深化：3 字段 → 16 字段完整锚点）
_HANDOVER_FIELDS: tuple[str, ...] = (
    "process",
    "handover_status",
    "final_result",
    "progress",
    "rationale",
    "closed_items",
    "open_items",
    "undecided_items",
    "next_steps",
    "fallback_points",
    "decision_basis",
    "excluded_alternatives",
    "contract_version",
    "closure_criteria",
    "evidence_refs",
    "dependency_notes",
)

# 字段 → 期望类型集（对齐 schema properties.<field>.type；"string"/"array"/"object"；
# dependency_notes 为 string|array 双类型——O-ANCHOR-05 轻量化）
_HANDOVER_TYPES: dict[str, tuple[str, ...]] = {
    "process": ("string",),
    "handover_status": ("string",),
    "final_result": ("object",),
    "progress": ("string",),
    "rationale": ("string",),
    "closed_items": ("array",),
    "open_items": ("array",),
    "undecided_items": ("array",),
    "next_steps": ("string",),
    "fallback_points": ("array",),
    "decision_basis": ("string",),
    "excluded_alternatives": ("array",),
    "contract_version": ("string",),
    "closure_criteria": ("object",),
    "evidence_refs": ("array",),
    "dependency_notes": ("string", "array"),
}

# ---- 路径解析（rules-0 §三 file_pathing：以 __file__ 为基座，禁止相对路径） ------

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))  # modules/ 上一级即项目根
_SCHEMA_PATH = os.path.join(
    _PROJECT_ROOT, "public", "schema", "stage_seam_contract.schema.json"
)


def _schema_alignment_errors(handover_sections: dict) -> List[str]:
    """用 jsonschema 校验 handover_sections definition（strict_schema=True 时）。

    从 stage_seam_contract.schema.json 提取 handover_sections definition（内部
    无 $ref，可直接作为独立 schema）做格式对齐校验；契约文件缺失/解析失败 →
    降级跳过并记录 warning（不阻断——纯 Python 校验已覆盖 required + 枚举约束）。
    """
    try:
        with open(_SCHEMA_PATH, encoding="utf-8") as fh:
            contract = json.load(fh)
        schema = contract["definitions"]["handover_sections"]
    except (FileNotFoundError, KeyError, json.JSONDecodeError) as exc:
        logger.warning(
            "handover_sections definition 不可读，跳过 schema 对齐校验：%s", exc
        )
        return []
    validator = jsonschema.Draft7Validator(schema)
    return [
        f"{'.'.join(str(p) for p in error.absolute_path) or '<root>'}: {error.message}"
        for error in sorted(
            validator.iter_errors(handover_sections), key=lambda e: list(e.absolute_path)
        )
    ]


# ---- B3 三值闭合判定 -------------------------------------------------------------


def evaluate_closure(checkpoint: object) -> str:
    """基于锚点 / 人类裁决判定 checkpoint 的闭合状态；GN-004 不再参与。

    2026-11-16 语义切薄：GN-004 是观察者，不授权、不闭合、不生效；U2 不再读
    `审查_结论`。本函数只做 checkpoint 结构校验；闭合由锚点与人类裁决承担。
    在没有新的锚点 / 人类裁决输入前，保守返回“当前不可判定”。

    Args:
        checkpoint: 被判定 checkpoint（非空 dict，须含 id 等字段）。

    Returns:
        三值闭合状态之一（已闭合 / 未闭合 / 当前不可判定）。

    Raises:
        ValueError: checkpoint 非 dict / 为空。
    """
    if not isinstance(checkpoint, dict) or not checkpoint:
        raise ValueError("checkpoint 必须为非空 dict（含 id 等字段）")
    return CLOSURE_UNDECIDED


# ---- B5 三段交接校验 --------------------------------------------------------------


def validate_handover_sections(
    handover_sections: object,
    strict_schema: bool = False,
) -> HandoverValidationResult:
    """校验锚点文档是否包含完整三段交接结构（B5，格式对齐 handover_sections definition）。

    校验规则（S3a Task 8 深化，handover_sections v2.0.0 16 字段）：
    - 全部必填字段（三段交接 + 语义标注七字段 + 软回滚可追溯性 + 契约版本 +
      闭合判据实体 + 证据链引用 + 依赖标注）必须存在；
    - 每字段值必须非空且类型符合期望：string 字段 strip 后非空、array/object
      字段非空容器、值类型不在字段期望类型集内视为空值（保持 v1「非字符串视为
      空值」的严格性并扩展）；
    - handover_status 必须为三值枚举之一（已闭合 / 未闭合 / 当前不可判定，
      禁止降级为二值）；
    - strict_schema=True 时额外用 jsonschema 加载 handover_sections definition
      做格式对齐校验（契约文件不可读时降级跳过并记录 warning）。

    Args:
        handover_sections: 锚点文档的三段交接结构 dict（或任意待校验对象）。
        strict_schema: 是否执行 jsonschema 对齐校验（默认 False——纯 Python
            校验已覆盖 required + 类型 + 枚举约束）。

    Returns:
        HandoverValidationResult（valid=False 时缺失/空值/枚举非法/schema 错误
        明细分别落位，供调用方构造"交接不完整"标记）。
    """
    missing: List[str] = []
    empty: List[str] = []
    invalid_status = False

    if not isinstance(handover_sections, dict):
        return HandoverValidationResult(
            valid=False,
            missing_fields=list(_HANDOVER_FIELDS),
            empty_fields=[],
            invalid_status=False,
            errors=["handover_sections 非 dict，无法读取三段交接结构"],
        )

    for field in _HANDOVER_FIELDS:
        if field not in handover_sections:
            missing.append(field)
            continue
        value = handover_sections[field]
        expected = _HANDOVER_TYPES.get(field, ())
        if isinstance(value, str):
            if not value.strip() or (expected and "string" not in expected):
                empty.append(field)
        elif isinstance(value, list):
            if not value or (expected and "array" not in expected):
                empty.append(field)
        elif isinstance(value, dict):
            if not value or (expected and "object" not in expected):
                empty.append(field)
        else:
            empty.append(field)

    status = handover_sections.get("handover_status")
    if isinstance(status, str) and status.strip() and status not in CLOSURE_STATUSES:
        invalid_status = True

    errors = _schema_alignment_errors(handover_sections) if strict_schema else []
    valid = not missing and not empty and not invalid_status and not errors
    return HandoverValidationResult(
        valid=valid,
        missing_fields=missing,
        empty_fields=empty,
        invalid_status=invalid_status,
        errors=errors,
    )


# ---- B5 落账：交接不完整 → U1 日志 -------------------------------------------------


def log_handover_incomplete(
    checkpoint_ref: str, validation: HandoverValidationResult
) -> GovernanceEvent:
    """将"交接不完整"标记落入 U1 治理事件日志（B5 落账链路）。

    校验不完整（validate_handover_sections 返回 valid=False）时调用：构造
    event_type=状态_标注 的治理事件（source=系统自动、closure_status=当前
    不可判定、checkpoint_ref 透传、id=UUID、timestamp=当前本地时间），经
    set_ledger 注入的 ledger append 落入 U1 日志（禁止跨模块导入 U1 实现；
    ledger 未注入/缺 append 时降级不阻断，见 append_event_to_ledger）。

    Args:
        checkpoint_ref: 被标记 checkpoint 的引用（对齐治理事件 checkpoint_ref）。
        validation: validate_handover_sections 的校验结果（缺失/空值/枚举/
            schema 错误明细写入 rationale）。

    Returns:
        已构造的治理事件（供调用方/测试断言字段）。
    """
    details: List[str] = []
    if validation["missing_fields"]:
        details.append("缺失字段：" + "、".join(validation["missing_fields"]))
    if validation["empty_fields"]:
        details.append("空值字段：" + "、".join(validation["empty_fields"]))
    if validation["invalid_status"]:
        details.append("handover_status 非三值枚举")
    if validation["errors"]:
        details.append("schema 对齐错误：" + "；".join(validation["errors"]))
    if not details:
        details.append("结构异常（非 dict 或未知原因）")
    event = GovernanceEvent(
        event_type="状态_标注",
        checkpoint_ref=checkpoint_ref,
        decision="标记'交接不完整'：锚点文档缺少完整三段交接结构",
        rationale="三段交接校验未通过（B5）：" + "；".join(details),
        source="系统自动",
        closure_status=CLOSURE_UNDECIDED,
        id=str(uuid.uuid4()),
        timestamp=datetime.now().astimezone().isoformat(),
    )
    append_event_to_ledger(event)
    return event


# ---- B3×B5 联动入口 ---------------------------------------------------------------


def evaluate_and_validate(
    checkpoint: object,
    handover_sections: object,
) -> ClosureValidationResult:
    """B3×B5 联动入口：checkpoint 信号触发闭合判定时同步校验三段交接（3.3）。

    当 checkpoint 信号触发闭合判定（B3）时，同步校验该 checkpoint 对应锚点的
    三段交接结构（B5）；校验不完整 → 标记为"交接不完整"并经
    log_handover_incomplete 落入 U1 日志。锚点读取由集成层负责（本函数接收
    已读取的三段交接结构），不改动 B2 emit 链路（emit_checkpoint_signal
    行为保持原样）。

    Args:
        checkpoint: 被判定 checkpoint（非空 dict，须含非空 id）。
        handover_sections: 该 checkpoint 对应锚点文档的三段交接结构（dict）。

    Returns:
        ClosureValidationResult（checkpoint_ref / closure_status / validation）。

    Raises:
        ValueError: checkpoint 非 dict 或缺 id。
    """
    if not isinstance(checkpoint, dict) or not str(checkpoint.get("id", "")).strip():
        raise ValueError("checkpoint 必须为非空 dict 且含非空 id")
    checkpoint_ref = str(checkpoint["id"])
    closure_status = evaluate_closure(checkpoint)
    validation = validate_handover_sections(handover_sections)
    if not validation["valid"]:
        log_handover_incomplete(checkpoint_ref, validation)
    return ClosureValidationResult(
        checkpoint_ref=checkpoint_ref,
        closure_status=closure_status,
        validation=validation,
    )
