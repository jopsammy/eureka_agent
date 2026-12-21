# -*- coding: utf-8 -*-
"""模块6_人机信号网关（U6）——治理输出的唯一出口：EC-6/EC-7 信号 stub。

S2 Task 6 填肉：notify / ask_user stub + 信号格式校验 + set_ledger U1 日志注入点。
S4 升级为真 IDE 结构化裁决界面（NotifyUser / AskUserQuestionCard），本包仅保留
信号出口与格式校验。

对外导出与 public/interface_stub/U6_human_signal_gateway.pyi 一致的接口：
notify / ask_user / SignalLevel / Ec7Option / Ec7Question / UserDecision /
SignalFormatError / SignalDeliveryError，另含 set_ledger（U1 日志注入点）。

严格禁止跨模块导入——本包只依赖 public/interface_stub/ 契约（类型标注）与标准库。
"""

from .u6_human_signal_gateway import (
    Ec7Option,
    Ec7Question,
    SignalDeliveryError,
    SignalFormatError,
    SignalLevel,
    UserDecision,
    ask_user,
    notify,
    set_ledger,
)

__all__ = [
    # 类型
    "SignalLevel",
    "Ec7Option",
    "Ec7Question",
    "UserDecision",
    # 异常
    "SignalFormatError",
    "SignalDeliveryError",
    # 公开 API
    "notify",
    "ask_user",
    "set_ledger",
]
