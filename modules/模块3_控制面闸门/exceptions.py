# -*- coding: utf-8 -*-
"""U3 控制面闸门——异常类型。

与 public/interface_stub/U3_control_plane_gate.pyi 声明完全一致（2 个异常类），
仅承载语义，不含额外逻辑。所有与裁决相关的失败均从本模块抛出，
供上层（U0 事件流驱动、reply 通道调用方）按异常类型分流处理。
"""


class RuleRegistrationError(Exception):
    """决策规则注册失败（重名/优先级冲突/规则不合法）。

    触发场景：
    - 同名决策规则（name 属性或类名相同）二次注册
    - 注册对象缺少可调用的 decide 方法，不满足 DecisionRule 协议
    - 注入 ledger / 挂载点 handler 缺少协议要求的方法
    """


class EvaluationError(Exception):
    """裁决求值失败（规则执行异常/无可用规则）。

    触发场景：
    - 已注册决策规则在 decide() 执行过程中抛出未捕获异常
    - 规则返回了 ReplyStrategy 枚举（allow/ask/deny）之外的非法策略值
    （无匹配规则时 S1 透传档按 "allow" 兜底，不属于求值失败）
    """
