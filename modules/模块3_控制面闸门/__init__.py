# -*- coding: utf-8 -*-
"""模块3_控制面闸门——U3 控制面主权 + provider 一键映射器（Task 2 交付物）。

对外暴露：
- U3：reply 通道决策入口（register_decision_rule / evaluate 透传档）+ 五类挂载点
  + 2 个异常类与类型定义（与 public/interface_stub/U3_control_plane_gate.pyi 对齐）
- provider_mapper：provider 配置透传映射（Task 2 交付，功能上独立于 U3，仅同目录寄放）

严格禁止跨模块导入——本包只依赖 public/interface_stub/ 契约（类型标注）与标准库。
"""

from .exceptions import EvaluationError, RuleRegistrationError
from .provider_mapper import (
    backup_config,
    build_opencode_config,
    get_default_config_path,
    map_provider,
    restore_config,
    validate_opencode_config,
)
from .u3_control_plane_gate import (
    ActionContext,
    DecisionRule,
    GovernanceEvent,
    Ledger,
    ReplyStrategy,
    evaluate,
    register_decision_rule,
    register_event_handler,
    register_signal_handler,
    register_subagent_handler,
    register_validator,
    set_ledger,
)
from .a3_declaration import (
    AgentRuleset,
    BoundaryDeclaration,
    DEFAULT_DECLARATIONS,
    compile_declarations,
    install_declarations,
    install_default_declarations,
    load_declarations,
    validate_declaration,
)

__all__ = [
    # U3 类型
    "ReplyStrategy",
    "ActionContext",
    "DecisionRule",
    "GovernanceEvent",
    "Ledger",
    # U3 异常
    "RuleRegistrationError",
    "EvaluationError",
    # U3 公开 API（五类挂载点 + 决策通道）
    "register_decision_rule",
    "evaluate",
    "register_event_handler",
    "set_ledger",
    "register_validator",
    "register_subagent_handler",
    "register_signal_handler",
    # provider_mapper（Task 2 交付物，保持导出不破坏）
    "map_provider",
    "backup_config",
    "restore_config",
    "validate_opencode_config",
    "build_opencode_config",
    "get_default_config_path",
    # A3 资源边界声明层（Task 8 交付物；evaluate/set_ledger 复用 U3 版本，不重复导出）
    "BoundaryDeclaration",
    "AgentRuleset",
    "DEFAULT_DECLARATIONS",
    "validate_declaration",
    "compile_declarations",
    "install_declarations",
    "install_default_declarations",
    "load_declarations",
]
