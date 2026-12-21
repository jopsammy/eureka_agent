# -*- coding: utf-8 -*-
"""U7 档位 → U3 策略注入运行时（f26 WP2）。

定位
    madoka 治理子部分内的「档位应用点」：把 U7 编译产物（`U3Strategy`）注入
    U3 控制面闸门（默认裁决 + EC-7 总开关），并对外提供
    `auto_continue` / `review_court_active` / `human_approval_required` /
    `decision_source` 的运行时读取（Q14 auto_continue 已有 U0 消费方；
    review_court_active 供在岗断言；Q1 两字段供 U0 编排消费）。

门控（f26 W4-M1 WP1）
    - madoka 关闭（chatbox）时：`is_auto_continue_enabled()` / `is_review_court_active()`
      恒 False（eureka 特有面不生效）；`is_human_approval_required()` 返回 True（保守，
      chat 无治理裁决点，不构成预授权放行）。

边界（rules-4 §4.3）
    本模块**不导入模块7 实现、不复制档位语义**。preset → strategy 的编译由
    组合根经 `register_preset_compiler()` 注入（f26 WP1 的
    `compile_to_u3_strategy`），缺省未注入时 `compile_mode()` 抛
    `ModeRuntimeError`（不静默兜底）。

不变量
    - `review_court_active` 必须为 True（I1/I12：档位不关审查庭），否则拒绝应用。
    - 重复应用同一策略幂等（只覆盖状态，不产生副作用）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional

from . import madoka_state
from . import u3_control_plane_gate as gate

_REPLY_VALUES = ("allow", "ask", "deny")
_DECISION_SOURCE_VALUES = ("human_approved", "preauthorized")
_MADNESS_MODE_NAME = "狂奔档"


class ModeRuntimeError(Exception):
    """档位策略应用失败（字段非法 / 审查庭被关 / 未注入编译器）。"""


@dataclass(frozen=True)
class U3StrategyView:
    """档位策略的应用视图（与 public/interface_stub/U7_mode_configurator.pyi 的 U3Strategy 对齐）。

    f26-Q1：`decision_source` / `human_approval_required` 与 `review_court_active`
    正交——后者表示治理在岗，前者表示决策来源与是否需人类批准。疯狂档 =
    `preauthorized` + `False` + `review_court_active=True`（治理在岗但人类裁决关闭）。
    """

    default_reply: str
    ec7_enabled: bool
    auto_continue: bool
    review_court_active: bool
    decision_source: str = "human_approved"
    human_approval_required: bool = True
    mode_name: Optional[str] = None


PresetCompiler = Callable[[str], Any]

_PRESET_COMPILER: Optional[PresetCompiler] = None
_STRATEGY: Optional[U3StrategyView] = None


def register_preset_compiler(compiler: Optional[PresetCompiler]) -> None:
    """注入 preset 编译器（组合根调用；None = 清除）。"""
    global _PRESET_COMPILER
    if compiler is not None and not callable(compiler):
        raise ModeRuntimeError("preset 编译器必须可调用")
    _PRESET_COMPILER = compiler


def get_preset_compiler() -> Optional[PresetCompiler]:
    return _PRESET_COMPILER


def _field(source: Any, name: str) -> Any:
    if isinstance(source, Mapping):
        if name not in source:
            raise ModeRuntimeError(f"策略缺少字段: {name}")
        return source[name]
    if not hasattr(source, name):
        raise ModeRuntimeError(f"策略缺少字段: {name}")
    return getattr(source, name)


def coerce_strategy(source: Any) -> U3StrategyView:
    """把 dict / dataclass / U3StrategyView 归一为 U3StrategyView 并做合法性校验。"""
    default_reply = _field(source, "default_reply")
    if default_reply not in _REPLY_VALUES:
        raise ModeRuntimeError(
            f"default_reply 非法: {default_reply!r}；允许值 {list(_REPLY_VALUES)}"
        )
    ec7_enabled = _field(source, "ec7_enabled")
    auto_continue = _field(source, "auto_continue")
    review_court_active = _field(source, "review_court_active")
    for name, value in (
        ("ec7_enabled", ec7_enabled),
        ("auto_continue", auto_continue),
        ("review_court_active", review_court_active),
    ):
        if not isinstance(value, bool):
            raise ModeRuntimeError(f"{name} 必须是布尔值，实际 {type(value).__name__}")
    if review_court_active is not True:
        raise ModeRuntimeError(
            "review_court_active 必须为 True（I1/I12：档位不得关闭 GN-004 审查庭）"
        )
    mode_name = source.get("mode_name") if isinstance(source, Mapping) else getattr(source, "mode_name", None)
    if mode_name is not None and not isinstance(mode_name, str):
        raise ModeRuntimeError("mode_name 必须是字符串或 None")

    has_source = ("decision_source" in source) if isinstance(source, Mapping) else hasattr(source, "decision_source")
    has_approval = ("human_approval_required" in source) if isinstance(source, Mapping) else hasattr(source, "human_approval_required")
    if has_source:
        decision_source = _field(source, "decision_source")
    else:
        decision_source = "preauthorized" if mode_name == _MADNESS_MODE_NAME else "human_approved"
    if decision_source not in _DECISION_SOURCE_VALUES:
        raise ModeRuntimeError(
            f"decision_source 非法: {decision_source!r}；允许值 {list(_DECISION_SOURCE_VALUES)}"
        )
    if has_approval:
        human_approval_required = _field(source, "human_approval_required")
    else:
        human_approval_required = mode_name != _MADNESS_MODE_NAME
    if not isinstance(human_approval_required, bool):
        raise ModeRuntimeError(
            f"human_approval_required 必须是布尔值，实际 {type(human_approval_required).__name__}"
        )

    return U3StrategyView(
        default_reply=default_reply,
        ec7_enabled=ec7_enabled,
        auto_continue=auto_continue,
        review_court_active=review_court_active,
        decision_source=decision_source,
        human_approval_required=human_approval_required,
        mode_name=mode_name,
    )


def apply_strategy(strategy: Any, mode_name: Optional[str] = None) -> U3StrategyView:
    """把策略注入 U3（默认裁决 + EC-7 开关）并记录；重复应用幂等。

    f26 WP3：`mode_name` 是唯一档位真相，**仅在策略成功应用后写入视图**；
    未应用时由调用方经模块7 `default_mode_name()` 取默认档（本模块不解析 presets.json）。
    """
    global _STRATEGY
    view = coerce_strategy(strategy)
    if mode_name is not None:
        if not isinstance(mode_name, str) or not mode_name:
            raise ModeRuntimeError("mode_name 必须是非空字符串")
        view = U3StrategyView(
            default_reply=view.default_reply,
            ec7_enabled=view.ec7_enabled,
            auto_continue=view.auto_continue,
            review_court_active=view.review_court_active,
            decision_source=view.decision_source,
            human_approval_required=view.human_approval_required,
            mode_name=mode_name,
        )
    gate.set_default_reply(view.default_reply)  # type: ignore[arg-type]
    gate.set_ec7_enabled(view.ec7_enabled)
    _STRATEGY = view
    return view


def compile_mode(preset_name: str) -> U3StrategyView:
    """经注入的编译器把档位编译为策略视图（不自行实现档位语义）。"""
    compiler = _PRESET_COMPILER
    if compiler is None:
        raise ModeRuntimeError(
            "未注入 preset 编译器：请在组合根 register_preset_compiler(模块7.compile_to_u3_strategy 链路)"
        )
    return coerce_strategy(compiler(preset_name))


def apply_mode(preset_name: str) -> U3StrategyView:
    """编译并应用指定档位。"""
    return apply_strategy(compile_mode(preset_name), mode_name=preset_name)


def get_mode_name() -> Optional[str]:
    """当前已应用的契约档位键（未应用 = None；调用方据此回落模块7 默认档）。"""
    return None if _STRATEGY is None else _STRATEGY.mode_name


def get_strategy() -> Optional[U3StrategyView]:
    """当前已应用的策略（未应用时为 None）。"""
    return _STRATEGY


def is_auto_continue_enabled() -> bool:
    """当前策略的 auto_continue（Q14 消费点；madoka 关闭 = chatbox 时恒 False）。"""
    if not madoka_state.is_enabled():
        return False
    return bool(_STRATEGY and _STRATEGY.auto_continue)


def is_review_court_active() -> bool:
    """治理审查庭是否在岗。

    - madoka 关闭（chatbox）：治理不发生 → False（chat 无审查庭，不是「关审查庭」）。
    - madoka 开启：`review_court_active` 恒 True（I1/I12；未应用策略时 = True 现状）。
    """
    if not madoka_state.is_enabled():
        return False
    return True if _STRATEGY is None else _STRATEGY.review_court_active


def is_human_approval_required() -> bool:
    """当前策略是否必须经人类批准（Q1）。

    - madoka 关闭（chatbox）：无治理裁决点；返回 True（保守，不构成预授权放行）。
    - 未应用策略：True（保守）。
    - 已应用：消费 `U3StrategyView.human_approval_required`（疯狂档 False）。
    """
    if not madoka_state.is_enabled():
        return True
    return True if _STRATEGY is None else bool(_STRATEGY.human_approval_required)


def get_decision_source() -> str:
    """当前策略的决策来源（`human_approved` / `preauthorized`；未应用 = human_approved）。"""
    if _STRATEGY is None:
        return "human_approved"
    return _STRATEGY.decision_source


def reset_runtime() -> None:
    """恢复默认（清除已应用策略 + U3 默认 allow/EC-7 开；编译器保留与否由调用方决定）。"""
    global _STRATEGY
    _STRATEGY = None
    gate.reset_mode_overrides()
