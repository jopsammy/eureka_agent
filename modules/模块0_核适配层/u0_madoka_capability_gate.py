# -*- coding: utf-8 -*-
"""f26 W4-M1b · WP7 桥面 madoka 能力门控（bridge/process + bridge/prompt）。

定位
----
本模块是 **bridge 层** 30 项 open 门控的收敛点：把「该 bridge 端点承载的
eureka 特有面」映射到模块3 单一状态源（`madoka_state`）的可达性判定，并在
chat 态返回统一的结构化拒绝。

它**不复制状态**（启闭）也不**复制档位语义**：
- 启闭 / 能力可达性 → `u0_madoka_gate.capability_available` → 模块3 `madoka_state`；
- 自压缩暴露 → `u0_madoka_gate.compaction_available`（组合模块7 门控）。

边界
----
- 只承载 bridge 层可达点的门控语义与拒绝载荷形状；**不改 cherry 主进程 / 核**。
- cherry 主进程 / 核配置面（20 项 main + 5 项 kernel）不属本模块：本模块只提供
  bridge 面可复算的门控，其余项按 WP7 open 账本登记为「依赖 token / 核配置面」。
- 拒绝不是「感知不到 madoka」，而是带理由的 fail-closed（`madoka_inactive`），
  调用方据此判断或换策略（对齐 AGENTS §〇「拒绝必须带理由」）。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from . import u0_madoka_gate as _madoka_gate

__all__ = [
    "MADOKA_INACTIVE_CODE",
    "BRIDGE_CAPABILITY_IDS",
    "bridge_capability_available",
    "bridge_rejection",
    "segment_mode_for_write",
]

#: chat 态 bridge 面统一拒绝码（不是失败、不是空值，而是可区分的「madoka 未生效」）。
MADOKA_INACTIVE_CODE = "madoka_inactive"

#: 本模块实际承载门控的 bridge 层能力 id（⊂ 模块3 `MADOKA_CAPABILITY_IDS`）。
#: 与 WP7 `madoka_manifest.json` 对齐；其余能力项由各自实现点 / 后续写面承载。
BRIDGE_CAPABILITY_IDS = frozenset(
    {
        "u0-bridge-spawn",  # 治理通路（submit / checkpoint）惰性
        "bridge-checkpoint-prompt",  # checkpoint 上报通道
        "blackbox-capability",  # 黑盒观测端点（bridge 面）
        "u6-signal-gateway",  # HSG / U6 信号端点（bridge 面）
        "self-compaction-discipline",  # 压缩点纪律段（prompt 面）
        "command-mode-discipline",  # 指挥/疯狂纪律段（prompt 面）
    }
)


def bridge_capability_available(capability_id: str) -> bool:
    """bridge 端点承载的 eureka 能力在 chat 态不可达；未知 id fail-closed。"""
    return _madoka_gate.capability_available(capability_id)


def bridge_rejection(capability_id: str) -> Optional[Dict[str, Any]]:
    """chat 态返回结构化拒绝载荷；eureka 态返回 None（放行）。

    - 未知能力 id：按 fail-closed 一律拒绝（不把未知面当可用）。
    - 拒绝载荷保留 `capability` 字段，便于调用方与 WP7 清单逐项对账。
    """
    if bridge_capability_available(capability_id):
        return None
    return {
        "error": {
            "code": MADOKA_INACTIVE_CODE,
            "capability": capability_id,
            "message": (
                "madoka 未生效（chatbox）：该 eureka 特有面不可达；"
                "请先在 UI 拨到 eureka 再重试"
            ),
        }
    }


def segment_mode_for_write(mode_name: str, madoka_enabled: bool) -> str:
    """写入 active 提示段时应使用的档位：chat 态恒空段（纪律段不注入）。

    - eureka 态：原样返回档位（模块7 段库据档位产出纪律段）；
    - chat 态：返回空串 ⇒ `collect_segments("")` 产出空文本 ⇒ 纪律段不注入。
    """
    return mode_name if madoka_enabled else ""
