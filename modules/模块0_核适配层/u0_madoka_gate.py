# -*- coding: utf-8 -*-
"""f26 W4-M1 · U0 侧 madoka 门控消费点（只消费模块3 单一状态源）。

定位
----
U0 是 madoka 抽象层四门控层之一（bridge/process）。本模块是 U0 侧**唯一**的
madoka 门控读取面：

- **不复制状态**：启闭状态与能力清单全部来自 `模块3_控制面闸门.madoka_state`；
- **不复制档位语义**：`auto_continue` / `review_court_active` / `human_approval_required`
  全部来自 `u7_mode_runtime`；
- **不复制压缩暴露判定**：压缩工具门控来自 `u0_capability_exposure`（其 gate 由模块7 注入）。

用途
----
    桥端点 / 治理 consumer 在放行 eureka 特有面前调用本模块；chatbox 态一律不可达。
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from 模块3_控制面闸门 import madoka_state
from 模块3_控制面闸门 import u7_mode_runtime as mode_runtime

from . import u0_capability_exposure as capability_exposure

__all__ = [
    "MADOKA_GATE_OFF_REASON",
    "is_madoka_enabled",
    "snapshot",
    "set_enabled",
    "set_tier",
    "capability_available",
    "governance_available",
    "compaction_available",
    "auto_continue_available",
    "review_court_available",
    "human_approval_required",
]

MADOKA_GATE_OFF_REASON = "madoka_inactive"


def is_madoka_enabled() -> bool:
    """madoka 层当前是否生效（True = eureka；False = 纯 chatbox）。"""
    return madoka_state.is_enabled()


def set_enabled(
    enabled: bool,
    actor: str = "ui",
    session_id: Optional[str] = None,
) -> Dict[str, Any]:
    """切换 madoka 层开/关（委托单一状态源；保持同一会话上下文）。"""
    state = madoka_state.set_enabled(enabled, actor=actor, session_id=session_id)
    return {
        "enabled": state.enabled,
        "mode": state.mode,
        "phase": state.phase,
        "session_id": state.session_id,
        "revision": state.revision,
    }


def set_tier(tier: Optional[str], actor: str = "ui") -> Dict[str, Any]:
    """记录档位（chat 态接受但不生效，不报错；委托单一状态源）。"""
    state = madoka_state.set_tier(tier, actor=actor)
    return {
        "tier": state.tier,
        "effective_tier": madoka_state.effective_tier(),
        "revision": state.revision,
    }


def snapshot() -> Dict[str, Any]:
    """桥 GET / 测试消费的聚合快照（状态 + 能力逐项布尔）。"""
    data = madoka_state.snapshot()
    data["capabilities"] = madoka_state.capability_snapshot()
    data["auto_continue"] = auto_continue_available()
    data["review_court"] = review_court_available()
    data["human_approval_required"] = human_approval_required()
    return data


def capability_available(capability_id: str) -> bool:
    """eureka 特有面是否可达（chatbox 态不可达；未知 id fail-closed）。"""
    return madoka_state.is_capability_available(capability_id)


def governance_available() -> bool:
    """治理通路（U0 桥 / 三族 / 治理上交）是否可用。"""
    if not is_madoka_enabled():
        return False
    return capability_available("u0-bridge-spawn") and capability_available(
        "eureka-agent-routing"
    )


def compaction_available(
    mode_name: str,
    gate: Optional[Callable[[str], bool]] = None,
) -> bool:
    """自压缩能力是否可用：madoka 关闭时恒 False；否则消费 U0 暴露过滤 hook。"""
    if not is_madoka_enabled():
        return False
    return capability_exposure.is_compaction_exposed(mode_name, gate)


def auto_continue_available() -> bool:
    """自动续跑是否允许（Q14）：madoka 关闭时恒 False；否则消费 U3 策略字段。"""
    if not is_madoka_enabled():
        return False
    return mode_runtime.is_auto_continue_enabled()


def review_court_available() -> bool:
    """GN-004 审查庭是否在岗：chatbox 态 False；eureka 态消费策略（恒 True）。"""
    if not is_madoka_enabled():
        return False
    return mode_runtime.is_review_court_active()


def human_approval_required() -> bool:
    """当前档位是否必须经人类批准（chatbox 态保守 True，不构成预授权放行）。"""
    return mode_runtime.is_human_approval_required()
