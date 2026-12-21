# -*- coding: utf-8 -*-
"""模块4_契约与校验器（U4）——契约冻结/版本化（A1）+ 契约遵从投影（A2）+ C3/B4/B5 校验器。

S3a Task 1 填肉：A1 契约冻结与版本化（freeze_contract + 语义版本 MAJOR/MINOR/PATCH，
冻结动作落 U1：event_type=permission_裁决, source=系统自动）+ A2 契约遵从投影
（validate_compliance，以 U2 断面为比对落脚点）+ C3 顺序约束校验（严格偏序阻断/
非严格风险标注）+ B4 闭合判据实体校验（文件存在/测试通过/审查记录）+ B5 三段交接
schema 校验（复用 S2 U2 validate_handover_sections 校验语义，自包含同构实现）+
U4→U3 接线适配器 ContractProtectionRule（F-1 定案，路径级契约文件保护，G-1 定案）。

严格禁止跨模块导入——本包只依赖 public/interface_stub/ 契约（类型标注）、
public/schema 契约文件（jsonschema 对齐校验）与标准库；U1 落账经 set_ledger
注入的 ledger append（鸭子类型），U2 断面经 set_cross_section_provider 注入，
U3 接线由外部编排层执行（本包不 import U3）。
"""

from .u4_contract_validator import (
    Action,
    ActionContext,
    ClosureCriterionValidator,
    ComplianceCheckError,
    ComplianceResult,
    Contract,
    ContractFreezeError,
    ContractNotFoundError,
    ContractProtectionRule,
    GovernanceEvent,
    HandoverSectionsValidator,
    HandoverValidationResult,
    Ledger,
    ReplyStrategy,
    SequenceOrderValidator,
    Validator,
    ValidatorRegistrationError,
    Version,
    Violation,
    freeze_contract,
    register_validator,
    set_cross_section_provider,
    set_ledger,
    validate_compliance,
    validate_handover_sections,
)

__all__ = [
    # 类型
    "Contract",
    "Version",
    "Action",
    "ActionContext",
    "Violation",
    "ComplianceResult",
    "GovernanceEvent",
    "HandoverValidationResult",
    "ReplyStrategy",
    "Validator",
    "Ledger",
    # 异常
    "ContractFreezeError",
    "ContractNotFoundError",
    "ComplianceCheckError",
    "ValidatorRegistrationError",
    # 公开 API（A1/A2）
    "freeze_contract",
    "validate_compliance",
    # 校验器注册与注入
    "register_validator",
    "set_ledger",
    "set_cross_section_provider",
    # B5 三段交接校验（自包含同构实现，复用 S2 校验语义）
    "validate_handover_sections",
    # U4→U3 接线适配器（F-1 定案）
    "ContractProtectionRule",
    # 内置校验器类型（C3/B4/B5）
    "SequenceOrderValidator",
    "ClosureCriterionValidator",
    "HandoverSectionsValidator",
]
