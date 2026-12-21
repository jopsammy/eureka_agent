# -*- coding: utf-8 -*-
"""U4 契约与校验器——A1 契约冻结/版本化 + A2 契约遵从投影 + C3/B4/B5 校验器（S3a Task 1 填肉）。

契约来源: public/interface_stub/U4_contract_validator.pyi（实现必须严格匹配签名）。

A1 契约冻结与版本化（``freeze_contract``）:
- 语义版本 MAJOR/MINOR/PATCH 递增（对齐 rules-3 §六：MAJOR=字段删除/类型变更/必填
  反转、MINOR=新增可选字段/新增接口方法、PATCH=描述修正/默认值调整）；
- 冻结动作落 U1 治理事件日志（**F-5 定案**）：event_type=permission_裁决、
  source=系统自动、decision 描述冻结动作——不新增事件枚举、不改 schema；
- 契约冻结后变更须走 s0601（本模块不实现变更语义，仅冻结 + 版本化 + 落账）。

A2 契约遵从投影（``validate_compliance``）:
- 以 U2 状态断面（cross_section）为比对落脚点（断面经 ``set_cross_section_provider``
  注入，编排层接 U2 query_current_cross_section）；产出违规清单（violations）。
- contract_ref 无对应冻结版本 → ContractNotFoundError。

C3 顺序约束校验（内置校验器）: actions 序列中的有序对，严格偏序（strict=True）违规 →
阻断级 violation；非严格依赖（strict=False）违规 → 警示级 violation。

B4 闭合判据实体校验（内置校验器）: 文件存在 / 测试通过 / 审查记录三类实体存在性校验，
判据随契约声明（closure_criteria 扩展字段）。

B5 三段交接校验（内置校验器）: handover_sections v2.0.0 完整锚点（三段交接 + 语义标注
七字段 + 软回滚可追溯性 + 契约版本 + 闭合判据实体 + 证据链引用 + 依赖标注，共 16 必填
字段）按 stage_seam_contract.schema.json 校验。复用方式：读取 S2 模块2
u2_closure_validation.validate_handover_sections 的校验语义，在本模块内自包含实现
同构逻辑（missing/empty/invalid_status/errors 分位一致）——模块边界禁止跨模块
import 内部实现（rules-4 §4.3），故不复用 S2 函数本体。

U4→U3 接线（F-1 定案）: DecisionRule 适配器 ``ContractProtectionRule``
（decide(context) → deny/allow/None），由外部编排层经 U3 register_decision_rule()
注册进裁决链路；本模块不 import U3。G-1 定案：decide 只做路径级契约文件保护
（对 public/ 契约文件路径的写入操作做保护判定），contract_ref 语义校验走
validate_compliance 独立路径。禁止直接调 U3 register_validator（不在 U3 冻结契约内）。

严格禁止跨模块导入——本包只依赖 public/interface_stub/ 契约（类型标注）、
public/schema 契约文件（jsonschema 对齐校验）与标准库；U1 落账经 set_ledger
注入的 ledger append（鸭子类型，与 U2/U3 惯例一致）。
"""

from __future__ import annotations

import json
import logging
import os
import re
import uuid
from datetime import datetime
from typing import Callable, Dict, List, Literal, Optional, Protocol, TypedDict

import jsonschema

logger = logging.getLogger("u4.contract_validator")

# ---- 路径解析（rules-0 §三 file_pathing：以 __file__ 为基座，禁止相对路径） ------

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))  # modules/ 上一级即项目根
_SEAM_SCHEMA_PATH = os.path.join(
    _PROJECT_ROOT, "public", "schema", "stage_seam_contract.schema.json"
)

# 受保护契约目录（路径级契约文件保护：G-1 定案 decide 只做路径级保护）
_DEFAULT_PROTECTED_PREFIX = "public/"

# ---- 类型定义（与 public/interface_stub/U4_contract_validator.pyi 对齐） ---------

VersionBump = Literal["major", "minor", "patch"]
Severity = Literal["阻断", "警示"]
ReplyStrategy = Literal["allow", "ask", "deny"]
ClosureStatus = Literal["已闭合", "未闭合", "当前不可判定"]


class Contract(TypedDict, total=False):
    """契约对象（引用 public/schema/ 下的契约文件）。

    除 pyi 既有字段外，允许扩展字段（运行时 dict 不受 TypedDict 键约束）：
    - version_bump: 本次冻结的变更级别声明（major/minor/patch），对齐 rules-3 §六；
      首冻结（无 version 字段）忽略，默认 1.0.0。
    - sequence_constraints: C3 顺序约束声明（before/after/strict）。
    - closure_criteria: B4 闭合判据实体声明（criterion_type/target）。
    """

    contract_id: str
    version: str
    schema_ref: str
    title: str


class Version(TypedDict):
    """语义版本号（对齐 rules-3 §六：MAJOR.MINOR.PATCH + 变更记录）。"""

    major: int
    minor: int
    patch: int
    contract_id: str
    change_log: str


class Action(TypedDict):
    """执行动作（对齐核 permission 三元组，供遵从校验）。"""

    agent: str
    action: str
    resource: str
    effect: Literal["allow", "ask", "deny"]


class Violation(TypedDict):
    """契约违规条目。"""

    rule_ref: str
    message: str
    severity: Literal["阻断", "警示"]


class ComplianceResult(TypedDict):
    """遵从校验结果。"""

    compliant: bool
    verified_version: str
    violations: List[Violation]


class ActionContext(TypedDict, total=False):
    """执行动作上下文（对齐核 permission 三元组 + 会话上下文，U4 侧自包含定义）。"""

    agent: str
    action: str
    resource: str
    message: str
    session_id: str
    request_id: str


class GovernanceEvent(TypedDict):
    """治理事件日志条目（字段与 governance_event_log.schema.json 一致，8 个必含字段）。"""

    event_type: Literal["permission_裁决", "状态_标注", "审查_结论", "档位_切换", "契约_违规"]
    checkpoint_ref: str
    decision: str
    rationale: str
    source: Literal["人类裁决", "规则引擎", "GN-004", "系统自动"]
    closure_status: Literal["已闭合", "未闭合", "当前不可判定"]
    id: str
    timestamp: str  # ISO 8601


class Ledger(Protocol):
    """U1 治理事件日志协议（鸭子类型，禁止跨模块导入 U1；对齐 U2/U3 惯例）。"""

    def append(self, event: GovernanceEvent) -> None:
        ...


class Validator(Protocol):
    """校验器：对单个动作做契约遵从校验，返回违规条目或 None（放行）。

    扩展协议：实现 ``validate_batch(actions, contract_ref) -> List[Violation]``
    的校验器可做序列/整体粒度校验（C3 顺序约束 / B4 实体 / B5 三段交接），
    由 validate_compliance 识别并调用（鸭式分发）。
    """

    def validate(self, action: Action, contract_ref: str) -> Optional[Violation]:
        ...


# ---- 异常（与 public/interface_stub/U4_contract_validator.pyi 声明一致） ---------


class ContractFreezeError(Exception):
    """契约冻结失败（已冻结同名契约/契约字段不满足 schema）。"""


class ContractNotFoundError(Exception):
    """契约引用不存在（contract_ref 无对应冻结版本）。"""


class ComplianceCheckError(Exception):
    """遵从校验执行失败。"""


class ValidatorRegistrationError(Exception):
    """校验器注册失败（重名/不合法）。"""


# ---- 模块级状态（进程级单例，S3b 可演进为持久化配置） ---------------------------
# 冻结注册表：contract_id -> {"contract": Contract, "version": str}

_FREEZE_REGISTRY: Dict[str, Dict[str, object]] = {}
_VALIDATOR_REGISTRY: List[Validator] = []
_LEDGER: Optional[Ledger] = None
_CROSS_SECTION_PROVIDER: Optional[Callable[[], Dict[str, object]]] = None


def _registry_key(validator: Validator) -> str:
    """解析校验器唯一标识：优先取实例 name 属性，缺省回退到类名。"""
    name = getattr(validator, "name", None)
    if isinstance(name, str) and name:
        return name
    return type(validator).__name__


# ---- 内部工具 -------------------------------------------------------------------


def _bump_version(previous: str, bump: VersionBump) -> str:
    """语义版本递增（对齐 rules-3 §六）：major/minor/patch 各自 +1 并清零低位。"""
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", previous)
    if not match:
        raise ContractFreezeError(
            f"上一版本号格式非法: {previous!r}（须为 MAJOR.MINOR.PATCH 语义版本号）"
        )
    major, minor, patch = (int(part) for part in match.groups())
    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def _freeze_version(contract: Contract) -> str:
    """由契约计算冻结版本号：首次冻结 → 1.0.0；续冻结 → 基于 version 递增。"""
    version = contract.get("version")
    if not version:
        return "1.0.0"
    bump = contract.get("version_bump", "patch")
    if bump not in ("major", "minor", "patch"):
        raise ContractFreezeError(
            f"变更级别声明非法: {bump!r}（须为 major/minor/patch 之一）"
        )
    return _bump_version(str(version), bump)


def _append_to_ledger(event: GovernanceEvent) -> None:
    """将事件写入注入的 U1 ledger；ledger 未注入/写入失败仅告警，不阻断主流程。"""
    if _LEDGER is None:
        logger.warning(
            "U1 ledger 未注入，治理事件未落账：event_type=%s checkpoint_ref=%s",
            event.get("event_type"),
            event.get("checkpoint_ref"),
        )
        return
    try:
        _LEDGER.append(event)
    except Exception as exc:  # ledger 记录失败不应影响契约冻结/校验本身
        logger.warning(
            "U1 ledger 写入失败（事件未落账）：%s：%s", event.get("event_type"), exc
        )


def _build_freeze_event(
    contract: Contract, new_version: str, change_log: str
) -> GovernanceEvent:
    """构造契约冻结事件（F-5 定案：event_type=permission_裁决, source=系统自动）。"""
    title = str(contract.get("title") or contract["contract_id"])
    return GovernanceEvent(
        event_type="permission_裁决",
        checkpoint_ref=contract["contract_id"],
        decision=f"契约冻结：{title}（{contract['contract_id']}）冻结为版本 {new_version}",
        rationale=(
            f"A1 契约冻结（变更级别={change_log}，对齐 rules-3 §六 语义版本规则："
            "MAJOR=字段删除/类型变更/必填反转，MINOR=新增可选字段/新增接口方法，"
            "PATCH=描述修正/默认值调整）"
        ),
        source="系统自动",
        closure_status="已闭合",
        id=str(uuid.uuid4()),
        timestamp=datetime.now().astimezone().isoformat(),
    )


def _get_cross_section() -> Dict[str, object]:
    """获取 U2 状态断面（A2 比对落脚点）；provider 未注入 → 空断面（checkpoints=[]）。"""
    if _CROSS_SECTION_PROVIDER is None:
        return {"checkpoints": []}
    try:
        section = _CROSS_SECTION_PROVIDER()
    except Exception as exc:
        logger.warning("U2 断面获取失败，按空断面继续：%s", exc)
        return {"checkpoints": []}
    if not isinstance(section, dict) or not isinstance(section.get("checkpoints"), list):
        logger.warning("U2 断面结构异常（非 cross_section_query_result 形状），按空断面继续")
        return {"checkpoints": []}
    return section


def _is_protected_contract_path(resource: str) -> bool:
    """词法级判定 resource 是否命中受保护契约路径（public/ 前缀，对齐 spec §五-6 务实边界）。"""
    if not isinstance(resource, str) or not resource.strip():
        return False
    normalized = resource.strip().replace("\\", "/").lstrip("/")
    return normalized.startswith(_DEFAULT_PROTECTED_PREFIX)


def _normalize_path(path: str) -> str:
    """路径规范化（反斜杠转正斜杠、去前导 /、去 ./），供词法级路径比对。"""
    normalized = path.strip().replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized.lstrip("/")


def _resource_matches_contract(resource: str, schema_ref: str) -> bool:
    """词法级判定 action.resource 是否命中契约承载文件（schema_ref）。

    兼容相对/绝对路径表示差异：规范化后比较——精确相等，或一方是另一方的
    路径后缀（如 resource 为绝对路径时以 schema_ref 结尾）。契约文件本身命中
    视为命中（如 schema_ref 是文件路径时精确匹配）。
    """
    if not resource.strip() or not schema_ref.strip():
        return False
    norm_resource = _normalize_path(resource)
    norm_ref = _normalize_path(schema_ref)
    if norm_resource == norm_ref:
        return True
    if norm_resource.endswith("/" + norm_ref):
        return True
    if norm_ref.endswith("/" + norm_resource):
        return True
    return False


# ---- (A1) 契约冻结与版本化 --------------------------------------------------------


def freeze_contract(contract: Contract) -> Version:
    """冻结契约并产出语义版本号（契约冻结后变更须走 s0601）。

    Args:
        contract: 契约对象（contract_id 必填非空）。首次冻结（无 version 字段）
            → "1.0.0"；续冻结基于 version + version_bump（major/minor/patch）
            按 rules-3 §六 递增。冻结动作落 U1 治理事件日志
            （event_type=permission_裁决, source=系统自动）。

    Returns:
        Version（major/minor/patch/contract_id/change_log）。

    Raises:
        ContractFreezeError: 冻结失败（非 dict / 缺 contract_id / 同名已冻结 /
            版本号非法 / 变更级别声明非法）。
    """
    if not isinstance(contract, dict):
        raise ContractFreezeError(f"契约对象必须是 dict（实际类型: {type(contract).__name__}）")
    contract_id = contract.get("contract_id")
    if not isinstance(contract_id, str) or not contract_id.strip():
        raise ContractFreezeError("契约对象必须含非空 contract_id")
    if contract_id in _FREEZE_REGISTRY:
        raise ContractFreezeError(
            f"契约冻结失败：contract_id {contract_id!r} 已冻结"
            "（同名契约二次冻结被拒绝，变更须走 s0601）"
        )

    new_version = _freeze_version(contract)
    bump = contract.get("version_bump")
    change_log = str(bump) if bump in ("major", "minor", "patch") else "initial"

    _FREEZE_REGISTRY[contract_id] = {"contract": contract, "version": new_version}
    _append_to_ledger(_build_freeze_event(contract, new_version, change_log))
    logger.info(
        "契约已冻结：%s -> %s（变更级别=%s）", contract_id, new_version, change_log
    )

    return Version(
        major=int(new_version.split(".")[0]),
        minor=int(new_version.split(".")[1]),
        patch=int(new_version.split(".")[2]),
        contract_id=contract_id,
        change_log=change_log,
    )


# ---- (A2) 契约遵从投影 ------------------------------------------------------------


def _compliance_check(
    contract_id: str,
    contract: Contract,
    verified_version: str,
    actions: list,
) -> List[Violation]:
    """A2 核心比对：以 U2 断面为落脚点，产出遵从违规清单。

    比对规则：
    (a) 契约写入保护——actions 中任何 write 动作命中冻结契约的 schema_ref
        （该契约的承载文件路径）→ 阻断级 violation（"契约已冻结，变更须走 s0601"）；
    (b) 断面闭合断言——断面中 status="已闭合" 的 checkpoint 若 evidence_ref
        为空字符串 → 阻断级 violation（假闭合嫌疑，对齐 rules-5 §二：
        已完成但缺验证结论 = 假闭合）。
    """
    violations: List[Violation] = []
    schema_ref = str(contract.get("schema_ref") or "").strip()
    if schema_ref:
        for action in actions:
            if not isinstance(action, dict):
                continue
            if str(action.get("action", "")).strip() != "write":
                continue
            if _resource_matches_contract(str(action.get("resource", "")), schema_ref):
                violations.append(
                    Violation(
                        rule_ref=f"A2:{contract_id}:contract-immutable",
                        message=(
                            f"契约 {contract_id} 已冻结（版本 {verified_version}），"
                            f"其承载文件 {schema_ref} 受保护，"
                            "直接写入变更须走 s0601"
                        ),
                        severity="阻断",
                    )
                )

    for checkpoint in _get_cross_section().get("checkpoints", []):
        if not isinstance(checkpoint, dict):
            continue
        if checkpoint.get("status") == "已闭合" and not str(
            checkpoint.get("evidence_ref", "")
        ).strip():
            violations.append(
                Violation(
                    rule_ref=f"A2:{contract_id}:evidence-required",
                    message=(
                        f"checkpoint {checkpoint.get('id', '<无 id>')!r} 声称已闭合"
                        "但 evidence_ref 为空——假闭合嫌疑（已完成须附可验证证据链）"
                    ),
                    severity="阻断",
                )
            )
    return violations


def validate_compliance(actions: list[Action], contract_ref: str) -> ComplianceResult:
    """对动作清单做契约遵从校验（含顺序约束校验 C3、闭合判据实体校验 B4、
    三段交接 schema 校验 B5）。

    Args:
        actions: 执行动作清单（对齐核 permission 三元组）。
        contract_ref: 冻结契约引用（contract_id，须已经 freeze_contract 冻结）。

    Returns:
        ComplianceResult（compliant / verified_version / violations）。

    Raises:
        ContractNotFoundError: 契约引用不存在。
        ComplianceCheckError: 校验执行失败（actions 非 list / 校验器执行异常）。
    """
    if not isinstance(actions, list):
        raise ComplianceCheckError(f"actions 必须是 list（实际类型: {type(actions).__name__}）")
    record = _FREEZE_REGISTRY.get(contract_ref)
    if record is None:
        raise ContractNotFoundError(
            f"契约引用不存在: {contract_ref!r}（无对应冻结版本，须先 freeze_contract 冻结）"
        )
    contract = record["contract"]
    verified_version = str(record["version"])

    violations: List[Violation] = []
    for action in actions:
        if not isinstance(action, dict):
            raise ComplianceCheckError(
                f"actions 中的动作必须是 dict（实际类型: {type(action).__name__}）"
            )
        for validator in tuple(_VALIDATOR_REGISTRY):
            outcome = validator.validate(action, contract_ref)  # type: ignore[arg-type]
            if outcome is not None:
                violations.append(outcome)

    for validator in tuple(_VALIDATOR_REGISTRY):
        batch_fn = getattr(validator, "validate_batch", None)
        if callable(batch_fn):
            violations.extend(batch_fn(actions, contract_ref))  # type: ignore[arg-type]

    violations.extend(_compliance_check(contract_ref, contract, verified_version, actions))
    return ComplianceResult(
        compliant=not violations,
        verified_version=verified_version,
        violations=violations,
    )


# ---- 校验器注册位 -----------------------------------------------------------------


def register_validator(validator: Validator) -> None:
    """注册契约校验器（追加到校验器清单；内置 C3/B4/B5 校验器在模块导入时预装）。

    Args:
        validator: 满足 Validator 协议（含可调用 validate 方法）的校验器实例。

    Raises:
        ValidatorRegistrationError: 注册失败（缺 validate 方法 / 同名二次注册）。
    """
    if not callable(getattr(validator, "validate", None)):
        raise ValidatorRegistrationError(
            f"校验器类型不合法: '{type(validator).__name__}' 缺少可调用的 validate 方法，"
            "不满足 Validator 协议"
        )
    key = _registry_key(validator)
    for existing in _VALIDATOR_REGISTRY:
        if _registry_key(existing) == key:
            raise ValidatorRegistrationError(
                f"校验器重名注册被拒绝: '{key}' 已存在于校验器清单"
            )
    _VALIDATOR_REGISTRY.append(validator)
    logger.info("校验器已注册：%s（当前共 %d 个）", key, len(_VALIDATOR_REGISTRY))


# ---- 注入点 ----------------------------------------------------------------------


def set_ledger(ledger: Optional[Ledger]) -> None:
    """注入 U1 治理事件日志实现（冻结事件落账通道）。

    本模块不导入 U1 实现（禁止跨模块导入），由外部编排层将 U1 实例注入本接口
    （对齐 U2/U3 set_ledger 惯例）。传 None 可解除注入。

    Args:
        ledger: 满足 Ledger 协议（含 append(event) 方法）的 U1 实现实例，或 None。

    Raises:
        ValidatorRegistrationError: 注入对象缺少可调用的 append 方法。
    """
    global _LEDGER
    if ledger is not None and not callable(getattr(ledger, "append", None)):
        raise ValidatorRegistrationError(
            f"ledger 类型不合法: '{type(ledger).__name__}' 缺少可调用的 append 方法，"
            "不满足 U1 Ledger 协议"
        )
    _LEDGER = ledger
    logger.info("U1 ledger 已注入：%s", type(ledger).__name__ if ledger is not None else "None")


def set_cross_section_provider(provider: Optional[Callable[[], Dict[str, object]]]) -> None:
    """注入 U2 状态断面提供器（A2 比对落脚点；编排层接 U2 query_current_cross_section）。

    本模块不导入 U2 实现（禁止跨模块导入），由外部编排层将断面查询函数注入本接口。
    传 None 可解除注入（校验时按空断面处理）。

    Args:
        provider: 无参可调用，返回 cross_section_query_result 形状的 dict
            （{"checkpoints": [...]}），或 None。

    Raises:
        ValidatorRegistrationError: 注入对象不是可调用对象。
    """
    global _CROSS_SECTION_PROVIDER
    if provider is not None and not callable(provider):
        raise ValidatorRegistrationError(
            f"cross_section provider 类型不合法: '{type(provider).__name__}' 不可调用"
        )
    _CROSS_SECTION_PROVIDER = provider
    logger.info("U2 断面提供器已注入：%s", getattr(provider, "__name__", type(provider).__name__) if provider is not None else "None")


# ---- C3 顺序约束校验器 ------------------------------------------------------------

_STRICT_SEVERITY: Severity = "阻断"
_LOOSE_SEVERITY: Severity = "警示"


class SequenceOrderValidator:
    """C3 顺序约束校验器：actions 序列中的有序对按顺序约束比对。

    约束随契约声明（Contract.sequence_constraints 扩展字段）：
        {"before": "A", "after": "B", "strict": true}
    表示 A 必须先于 B 出现；若 B 在 A 前 → 违规。strict=True → 阻断级；
    strict=False（非严格依赖）→ 警示级。单 action 粒度（Validator 协议）不做
    判定（返回 None），序列粒度经 validate_batch 由 validate_compliance 分发调用。
    """

    name = "u4-sequence-order"

    def validate(self, action: Action, contract_ref: str) -> Optional[Violation]:
        return None  # 顺序约束是序列级校验，单 action 粒度不做判定

    def validate_batch(self, actions: list, contract_ref: str) -> List[Violation]:
        record = _FREEZE_REGISTRY.get(contract_ref)
        if record is None:
            return []
        constraints = record["contract"].get("sequence_constraints", [])
        if not isinstance(constraints, list):
            return []

        violations: List[Violation] = []
        for idx, constraint in enumerate(constraints):
            if not isinstance(constraint, dict):
                continue
            before = constraint.get("before")
            after = constraint.get("after")
            strict = bool(constraint.get("strict", False))
            if not isinstance(before, str) or not isinstance(after, str):
                continue
            idx_before = _first_action_index(actions, before)
            idx_after = _first_action_index(actions, after)
            if idx_before is None or idx_after is None:
                continue  # 约束涉及的动作为空/未参与本次比对，不适用
            if idx_after < idx_before:  # after 先于 before 出现 → 顺序违规
                severity = _STRICT_SEVERITY if strict else _LOOSE_SEVERITY
                violations.append(
                    Violation(
                        rule_ref=f"C3:{contract_ref}:seq-{idx}",
                        message=(
                            f"顺序约束违规: {after} 先于 {before} 出现"
                            f"（{'严格偏序' if strict else '非严格依赖'}，"
                            f"before={before!r} after={after!r}）"
                        ),
                        severity=severity,
                    )
                )
        return violations


def _norm_resource(resource: object) -> str:
    """规范化 action.resource（反斜杠转正斜杠、去前导 /），供规格匹配。"""
    return _normalize_path(str(resource or ""))


def _matches_spec(action: dict, spec: str) -> bool:
    """动作是否匹配规格声明。

    支持两种声明形式：
    - "action:resource"（如 "write:public/schema/x.json"）——action 精确匹配 +
      resource 规范化后以声明的 resource 结尾（兼容相对/绝对路径差异）；
    - 裸路径（如 "public/schema/x.json"）——resource 规范化后以该路径结尾。
    """
    spec_norm = spec.strip().replace("\\", "/")
    if ":" in spec_norm:
        act, _, res = spec_norm.partition(":")
        act = act.strip()
        res = res.strip().lstrip("/")
        if not act or not res:
            return False
        if str(action.get("action", "")).strip() != act:
            return False
        return _norm_resource(action.get("resource")).endswith(res)
    res = spec_norm.lstrip("/")
    if not res:
        return False
    return _norm_resource(action.get("resource")).endswith(res)


def _first_action_index(actions: list, spec: str) -> Optional[int]:
    """返回 actions 中第一个匹配规格的动作下标；无匹配返回 None。"""
    for idx, action in enumerate(actions):
        if isinstance(action, dict) and _matches_spec(action, spec):
            return idx
    return None


# ---- B4 闭合判据实体校验器 --------------------------------------------------------


class ClosureCriterionValidator:
    """B4 闭合判据实体校验器：文件存在 / 测试通过 / 审查记录三类实体存在性校验。

    判据随契约声明（Contract.closure_criteria 扩展字段）：
        {"criterion_type": "文件存在"|"测试通过"|"审查记录", "target": "<路径>"}
    实体存在性：
    - 文件存在：target 相对项目根解析后 os.path.isfile；
    - 测试通过：target 测试脚本文件存在（测试脚本实体存在即判据实体存在，通过状态
      由测试运行证据承载，B4 只校验实体存在性）；
    - 审查记录：target 指向 archive/epoch-1-trae/documents/（原 .trae/documents/，W4 归档迁移）下的审查/变更文档，文件存在。
    实体缺失 → 阻断级 violation（闭合判据不满足，禁止声称闭合）。
    """

    name = "u4-closure-criterion"

    def validate(self, action: Action, contract_ref: str) -> Optional[Violation]:
        return None  # 实体校验与单个 action 无关，经 validate_batch 分发

    def validate_batch(self, actions: list, contract_ref: str) -> List[Violation]:
        record = _FREEZE_REGISTRY.get(contract_ref)
        if record is None:
            return []
        criteria = record["contract"].get("closure_criteria", [])
        if not isinstance(criteria, list):
            return []

        violations: List[Violation] = []
        for idx, criterion in enumerate(criteria):
            if not isinstance(criterion, dict):
                continue
            criterion_type = criterion.get("criterion_type")
            target = criterion.get("target")
            if criterion_type not in ("文件存在", "测试通过", "审查记录"):
                violations.append(
                    Violation(
                        rule_ref=f"B4:{contract_ref}:criteria-{idx}",
                        message=f"闭合判据类型非法: {criterion_type!r}（须为 文件存在/测试通过/审查记录）",
                        severity="阻断",
                    )
                )
                continue
            if not isinstance(target, str) or not target.strip():
                violations.append(
                    Violation(
                        rule_ref=f"B4:{contract_ref}:criteria-{idx}",
                        message=f"闭合判据（{criterion_type}）缺少 target 路径",
                        severity="阻断",
                    )
                )
                continue
            entity_path = _resolve_entity_path(target)
            if not os.path.isfile(entity_path):
                violations.append(
                    Violation(
                        rule_ref=f"B4:{contract_ref}:criteria-{idx}",
                        message=(
                            f"闭合判据实体缺失（{criterion_type}）: "
                            f"{entity_path} 不存在——闭合信号不满足，禁止声称闭合"
                        ),
                        severity="阻断",
                    )
                )
        return violations


def _resolve_entity_path(target: str) -> str:
    """解析判据实体路径：绝对路径直用；相对路径以项目根为基座。"""
    if os.path.isabs(target):
        return target
    return os.path.join(_PROJECT_ROOT, target)


# ---- B5 三段交接校验器 -------------------------------------------------------------

# 三段交接 v2.0.0 的固定字段序（与 stage_seam_contract.schema.json handover_sections
# definition required 顺序一致；S3a Task 8 深化：3 字段 → 16 字段完整锚点）
_HANDOVER_FIELDS: tuple = (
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
# 字段 → 期望类型集（对齐 schema properties.<field>.type；dependency_notes 为
# string|array 双类型——O-ANCHOR-05 轻量化；与模块2 u2_closure_validation 一致）
_HANDOVER_TYPES: dict = {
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
_CLOSURE_STATUSES: frozenset = frozenset({"已闭合", "未闭合", "当前不可判定"})


class HandoverValidationResult(TypedDict):
    """三段交接校验结果（B5；与 S2 u2_closure_validation.HandoverValidationResult 同构）。"""

    valid: bool
    missing_fields: List[str]
    empty_fields: List[str]
    invalid_status: bool
    errors: List[str]


def validate_handover_sections(
    handover_sections: object, strict_schema: bool = False
) -> HandoverValidationResult:
    """校验锚点文档是否包含完整三段交接结构（B5，格式对齐 handover_sections definition）。

    复用方式：读取 S2 模块2 u2_closure_validation.validate_handover_sections
    的校验语义（u2_closure_validation.py），在本模块自包含实现同构逻辑
    （16 必填字段全部存在 + 每字段非空且类型符合期望（str strip 后非空 / 容器非空 /
    类型不在期望集视为空值）+ handover_status 三值枚举 + strict_schema
    jsonschema 对齐）——模块边界禁止跨模块 import 内部实现（rules-4 §4.3），
    故不复用 S2 函数本体。

    Args:
        handover_sections: 锚点文档的三段交接结构 dict（或任意待校验对象）。
        strict_schema: 是否执行 jsonschema 对齐校验（默认 False——纯 Python
            校验已覆盖 required + 类型 + 枚举约束）。

    Returns:
        HandoverValidationResult（valid=False 时缺失/空值/枚举非法/schema 错误
        明细分别落位）。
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
    if isinstance(status, str) and status.strip() and status not in _CLOSURE_STATUSES:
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


def _schema_alignment_errors(handover_sections: dict) -> List[str]:
    """用 jsonschema 校验 handover_sections definition（strict_schema=True 时）。

    从 stage_seam_contract.schema.json 提取 handover_sections definition（内部
    无 $ref，可直接作为独立 schema）做格式对齐校验；契约文件缺失/解析失败 →
    降级跳过并记录 warning（不阻断——纯 Python 校验已覆盖 required + 枚举约束）。
    """
    try:
        with open(_SEAM_SCHEMA_PATH, encoding="utf-8") as fh:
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


class HandoverSectionsValidator:
    """B5 三段交接校验器：从 U2 断面提取每个 checkpoint 的 handover_sections 校验。

    校验不完整 → 阻断级 violation（三段交接是锚点结构完整性强制，rules-5 §二）。
    复用 S2 validate_handover_sections 校验语义（自包含实现，见上方函数）。
    """

    name = "u4-handover-sections"

    def validate(self, action: Action, contract_ref: str) -> Optional[Violation]:
        return None  # 三段交接校验与单个 action 无关，经 validate_batch 分发

    def validate_batch(self, actions: list, contract_ref: str) -> List[Violation]:
        violations: List[Violation] = []
        for checkpoint in _get_cross_section().get("checkpoints", []):
            if not isinstance(checkpoint, dict):
                continue
            checkpoint_id = str(checkpoint.get("id", "<无 id>"))
            hs = checkpoint.get("handover_sections")
            result = validate_handover_sections(hs, strict_schema=True)
            if not result["valid"]:
                details: List[str] = []
                if result["missing_fields"]:
                    details.append("缺失字段：" + "、".join(result["missing_fields"]))
                if result["empty_fields"]:
                    details.append("空值字段：" + "、".join(result["empty_fields"]))
                if result["invalid_status"]:
                    details.append("handover_status 非三值枚举")
                if result["errors"]:
                    details.append("schema 对齐错误：" + "；".join(result["errors"]))
                violations.append(
                    Violation(
                        rule_ref=f"B5:{contract_ref}:handover-{checkpoint_id}",
                        message=(
                            f"三段交接校验不通过（B5）: checkpoint {checkpoint_id!r} "
                            + ("；".join(details) if details else "结构异常（非 dict）")
                        ),
                        severity="阻断",
                    )
                )
        return violations


# ---- U4→U3 接线：DecisionRule 适配器（F-1 定案） ---------------------------------


class ContractProtectionRule:
    """U4→U3 接线适配器：路径级契约文件保护（F-1 + G-1 定案）。

    decide(context) 只做路径级契约文件保护——对 context.resource 命中
    public/ 契约文件路径的 write 操作返回 "deny"，其余动作返回 None（放弃裁决，
    不干预）。contract_ref 语义校验（契约是否已冻结、动作是否违反冻结契约语义、
    C3/B4/B5）走 validate_compliance 独立路径（任务级接口，编排层在检查点调用）。

    接线方式：由外部编排层（集成层）执行
        u3.register_decision_rule(u4.ContractProtectionRule())
    本模块不 import U3（模块边界）；规则 name 属性供 U3 注册表重名检测与日志。
    """

    name = "u4-contract-protection"

    def __init__(self, protected_prefix: str = _DEFAULT_PROTECTED_PREFIX) -> None:
        self.protected_prefix = protected_prefix

    def decide(self, context: ActionContext) -> Optional[ReplyStrategy]:
        """对动作上下文做路径级契约文件保护判定。

        Returns:
            "deny"（写受保护契约路径）/ None（不适用，放弃裁决）。
        """
        if str(context.get("action", "")).strip() != "write":
            return None
        resource = str(context.get("resource", ""))
        if self._is_protected(resource):
            return "deny"
        return None

    def _is_protected(self, resource: str) -> bool:
        """词法级路径匹配：resource 规范化后以 protected_prefix 开头。"""
        if not resource.strip():
            return False
        normalized = resource.strip().replace("\\", "/").lstrip("/")
        prefix = self.protected_prefix.replace("\\", "/").lstrip("/")
        return normalized == prefix or normalized.startswith(prefix.rstrip("/") + "/")


# ---- 内置校验器预装（C3/B4/B5；模块导入即注册，幂等防重） -------------------------

_BUILTIN_VALIDATORS: List[Validator] = [
    SequenceOrderValidator(),
    ClosureCriterionValidator(),
    HandoverSectionsValidator(),
]

for _validator in _BUILTIN_VALIDATORS:
    try:
        register_validator(_validator)
    except ValidatorRegistrationError:
        pass  # 模块重载时已预装（幂等）
del _validator
