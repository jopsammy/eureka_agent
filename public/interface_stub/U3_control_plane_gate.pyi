# U3 控制面闸门——接口存根
# @version 1.0.0
# 通过 reply 通道注入阻塞决策，唯一"干预执行"的 Unit（S1 主权 → S3 实拦）。
# 资源治理边界声明层的决策规则注册位寄于本接口（声明数据格式见 public/config_template/resource_boundary_declaration.schema.json）。
# 契约来源：六稿 §4.2 U3 / S0引导文档 §步2.2 / S0 spec「接口契约冻结」Requirement「接口契约冻结」。

from typing import Literal, Optional, Protocol, TypedDict


ReplyStrategy = Literal["allow", "ask", "deny"]


class ActionContext(TypedDict, total=False):
    """执行动作上下文（对齐核 permission 三元组 + 会话上下文）。"""

    agent: str
    action: str
    resource: str
    message: str
    session_id: str
    request_id: str


class DecisionRule(Protocol):
    """决策规则：给定动作上下文，返回 reply 策略或放弃裁决（None）。"""

    def decide(self, context: ActionContext) -> Optional[ReplyStrategy]:
        ...


class RuleRegistrationError(Exception):
    """决策规则注册失败（重名/优先级冲突/规则不合法）。"""


class EvaluationError(Exception):
    """裁决求值失败（规则执行异常/无可用规则）。"""


def register_decision_rule(rule: DecisionRule) -> None:
    """注册决策规则（deny > ask > allow 优先级由求值层保证）。

    Raises:
        RuleRegistrationError: 注册失败。
    """
    ...


def evaluate(action_context: ActionContext) -> ReplyStrategy:
    """对动作上下文求值，产出 reply 策略（allow/ask/deny）。

    Raises:
        EvaluationError: 求值失败（无可用规则按 deny 兜底，仍抛异常视为硬错误）。
    """
    ...
