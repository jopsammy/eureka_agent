# -*- coding: utf-8 -*-
"""f26 WP3 · 自压缩工具暴露过滤 hook（fail-closed）。

定位
    「自压缩暴露门控」在 U0 侧的**唯一过滤点**：由 f26 WP1 的
    ``self_compaction_gate(mode_name) -> bool``（模块7）注入判定，本模块**不**
    复制档位语义（不判断哪些档位该暴露，只消费门控结果）。

语义
    - 门控返回 True  → 全部工具保留（顺序不变）。
    - 门控返回 False → 移除 ``COMPACTION_TOOL_NAMES``（compact / summarize）。
    - **无门控**或门控抛错 → **fail-closed**：移除压缩工具，其余工具保留。
    - ``last_gate_status()`` 可观测上次判定路径：``"injected"``（门控给出裁决）
      或 ``"fail_closed"``（无门控 / 门控不可用）。

输入输出
    输入 ``tools`` 元素支持**字符串**或含 ``name`` / ``id`` 的 **dict**；
    输出保持原对象与原顺序（不去重、不重排、不改变类型）。
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, List, Optional

#: 自压缩工具名（暴露过滤的受控清单）
COMPACTION_TOOL_NAMES = frozenset({"compact", "summarize"})

_gate: Optional[Callable[[str], bool]] = None
_last_status: Optional[str] = None


def register_compaction_gate(fn: Callable[[str], bool]) -> None:
    """注入门控函数 ``fn(mode_name) -> bool``（f26 WP1 为唯一判定源）。"""
    global _gate
    if not callable(fn):
        raise TypeError("压缩门控必须可调用：fn(mode_name) -> bool")
    _gate = fn


def get_compaction_gate() -> Optional[Callable[[str], bool]]:
    return _gate


def reset_gate() -> None:
    """清除门控与上次状态（测试隔离 / 未接线时回到 fail-closed）。"""
    global _gate, _last_status
    _gate = None
    _last_status = None


def last_gate_status() -> Optional[str]:
    """上次过滤的判定路径：``"injected"`` / ``"fail_closed"``（未调用过为 None）。"""
    return _last_status


def _tool_name(tool: Any) -> Optional[str]:
    if isinstance(tool, str):
        return tool
    if isinstance(tool, dict):
        name = tool.get("name")
        if isinstance(name, str):
            return name
        identifier = tool.get("id")
        if isinstance(identifier, str):
            return identifier
    return None


def _gate_verdict(mode_name: str, gate: Optional[Callable[[str], bool]]) -> bool:
    global _last_status
    if gate is None:
        _last_status = "fail_closed"
        return False
    try:
        verdict = bool(gate(mode_name))
    except Exception:
        _last_status = "fail_closed"
        return False
    _last_status = "injected"
    return verdict


def filter_exposed_tools(
    tools: Iterable[Any],
    mode_name: str,
    gate: Optional[Callable[[str], bool]] = None,
) -> List[Any]:
    """按模式过滤工具暴露清单（fail-closed；保持原顺序与原对象）。"""
    effective_gate = gate if gate is not None else _gate
    allowed = _gate_verdict(mode_name, effective_gate)
    materialized = list(tools)
    if allowed:
        return materialized
    return [tool for tool in materialized if _tool_name(tool) not in COMPACTION_TOOL_NAMES]


def is_tool_exposed(
    tool: Any,
    mode_name: str,
    gate: Optional[Callable[[str], bool]] = None,
) -> bool:
    """单个工具是否暴露；非压缩工具不受门控影响（恒 True）。"""
    if _tool_name(tool) not in COMPACTION_TOOL_NAMES:
        return True
    effective_gate = gate if gate is not None else _gate
    return _gate_verdict(mode_name, effective_gate)


def is_compaction_exposed(
    mode_name: str,
    gate: Optional[Callable[[str], bool]] = None,
) -> bool:
    """自压缩能力是否暴露（f26 WP3 桥准入的唯一调用入口；fail-closed）。

    - 与 U7 `self_compaction_gate` 同源（gate 注入；无 gate / gate 抛错 → False）。
    - 桥层在 `summarize` 端点准入前调用本函数，**不得**内联复制档位判定。
    """
    effective_gate = gate if gate is not None else _gate
    return _gate_verdict(mode_name, effective_gate)
