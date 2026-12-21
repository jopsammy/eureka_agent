# -*- coding: utf-8 -*-
"""SSE → TextStreamPart 映射器（Eureka U0 自建适配逻辑）。

职责：消费 `GET /api/event` 产出的 opencode SSE 事件，将 opencode event.type
转换为 AI SDK `TextStreamPart` 格式（type 字段作为 discriminator），
以对接 Cherry 1.9.13 渲染层（AiSdkToChunkAdapter 已覆盖 19 种 TextStreamPart 变体）。

映射依据：`.trae/documents/20260805_S1前置_二次刺探结论.md` §刺探3 映射矩阵
（共 15 种事件 type，本模块实现核心 9 种直接映射 + control 事件独立分流）。

关键约束：
- `permission.v2.asked` / `question.v2.asked` 绝不转换为 TextStreamPart——
  留给 U3 通道（EC-7 请示），由 `extract_control_request()` 输出独立控制事件。
- 其余事件（server.connected / session.status / tool.progress / step.started 等）
  为内部消费事件，映射器返回 None，不入 Cherry 文本流。

opencode 事件帧结构（源码锚点 opencode/packages/schema/src/event.ts）：
    {"id": "evt_*", "type": "<event.type>", "data": {...}, "durable": ...}
事件载荷字段位于 `data` 内（如 session.next.text.delta 的 data.delta）。
"""

from typing import Any, Optional

# ---- 事件分类常量 -----------------------------------------------------------

TEXT_EVENT = "text"  # 直接映射为 TextStreamPart，入 Cherry 文本流
CONTROL_EVENT = "control"  # permission/question，走 U3 通道，绝不入文本流
INTERNAL_EVENT = "internal"  # 内部消费（server.connected / session.status 等）
UNKNOWN_EVENT = "unknown"  # 未识别，安全忽略

# 核心 9 种直接映射事件 type
TEXT_STREAM_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "session.next.text.delta",
        "session.next.text.ended",
        "session.next.reasoning.delta",
        "session.next.reasoning.ended",
        "session.next.tool.called",
        "session.next.tool.success",
        "session.next.tool.failed",
        "session.next.step.ended",
        "session.next.step.failed",
    }
)

# 控制面事件（EC-7 请示来源，U3 专属通道）
CONTROL_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "permission.v2.asked",
        "question.v2.asked",
    }
)

# 内部消费事件 type 前缀（session.* 生命周期事件）
_INTERNAL_PREFIXES: tuple[str, ...] = ("session.", "server.")


def classify_event(event: Any) -> str:
    """判定事件类别：text / control / internal / unknown。

    Args:
        event: opencode SSE 事件 dict（含 type 字段）。

    Returns:
        事件类别常量，供调用方决定处理通道。
    """
    if not isinstance(event, dict):
        return UNKNOWN_EVENT
    etype = event.get("type")
    if etype in TEXT_STREAM_EVENT_TYPES:
        return TEXT_EVENT
    if etype in CONTROL_EVENT_TYPES:
        return CONTROL_EVENT
    if isinstance(etype, str) and etype.startswith(_INTERNAL_PREFIXES):
        return INTERNAL_EVENT
    return UNKNOWN_EVENT


# ---- 事件载荷字段读取 -------------------------------------------------------


def _data_of(event: Any) -> dict:
    """取事件 data 字段（容错：缺失或非 dict 时返回空 dict）。"""
    data = event.get("data") if isinstance(event, dict) else None
    return data if isinstance(data, dict) else {}


def _field(event: Any, name: str, default: Any = None) -> Any:
    """字段读取：优先 data，回退事件顶层，保证对两种载荷布局的容错。"""
    data = _data_of(event)
    if name in data:
        return data[name]
    if isinstance(event, dict) and name in event:
        return event[name]
    return default


def _normalize_error(error: Any) -> dict:
    """将核错误（UnknownError dict / str / None）规范化为 AI SDK error 结构。"""
    if isinstance(error, dict):
        name = error.get("name") or "KernelStepError"
        message = error.get("message") or str(error)
        return {"name": name, "message": message}
    message = str(error) if error is not None else "未知核错误"
    return {"name": "KernelStepError", "message": message}


def _compose_tool_result(data: dict) -> Optional[dict]:
    """tool.success 缺少 result 时，用 structured/content/outputPaths 组装结果。"""
    composed: dict[str, Any] = {}
    for key in ("structured", "content", "outputPaths"):
        if key in data:
            composed[key] = data[key]
    return composed if composed else None


# ---- 9 种核心 type 的映射实现 -------------------------------------------------


def _map_text_delta(event: Any) -> dict:
    return {"type": "text-delta", "textDelta": _field(event, "delta", "")}


def _map_text_end(event: Any) -> dict:
    return {"type": "text-end"}


def _map_reasoning_delta(event: Any) -> dict:
    return {"type": "reasoning-delta", "textDelta": _field(event, "delta", "")}


def _map_reasoning_end(event: Any) -> dict:
    return {"type": "reasoning-end"}


def _map_tool_call(event: Any) -> dict:
    return {
        "type": "tool-call",
        "toolCallId": _field(event, "callID", ""),
        "toolName": _field(event, "tool", ""),
        "input": _field(event, "input", {}) or {},
    }


def _map_tool_result(event: Any) -> dict:
    result = _field(event, "result")
    if result is None:
        result = _compose_tool_result(_data_of(event))
    return {
        "type": "tool-result",
        "toolCallId": _field(event, "callID", ""),
        "result": result,
    }


def _map_tool_failed(event: Any) -> dict:
    return {
        "type": "tool-error",
        "toolCallId": _field(event, "callID", ""),
        "error": _normalize_error(_field(event, "error")),
    }


def _map_step_ended(event: Any) -> dict:
    """step.ended → finish-step，附 token/cost 统计（Cherry LLM_RESPONSE_CREATED 用）。"""
    part: dict[str, Any] = {
        "type": "finish-step",
        "finishReason": _field(event, "finish", "unknown"),
    }
    usage: dict[str, Any] = {}
    tokens = _field(event, "tokens")
    if isinstance(tokens, dict):
        for key in ("input", "output", "reasoning", "cache"):
            if key in tokens:
                usage[key] = tokens[key]
    cost = _field(event, "cost")
    if cost is not None:
        usage["cost"] = cost
    if usage:
        part["usage"] = usage
    return part


def _map_step_failed(event: Any) -> dict:
    return {"type": "error", "error": _normalize_error(_field(event, "error"))}


# type → 映射函数分发表
_TYPE_MAPPERS: dict[str, Any] = {
    "session.next.text.delta": _map_text_delta,
    "session.next.text.ended": _map_text_end,
    "session.next.reasoning.delta": _map_reasoning_delta,
    "session.next.reasoning.ended": _map_reasoning_end,
    "session.next.tool.called": _map_tool_call,
    "session.next.tool.success": _map_tool_result,
    "session.next.tool.failed": _map_tool_failed,
    "session.next.step.ended": _map_step_ended,
    "session.next.step.failed": _map_step_failed,
}


# ---- 对外映射入口 ------------------------------------------------------------


def map_to_text_stream_part(event: Any) -> Optional[dict]:
    """将 opencode SSE 事件转换为 AI SDK `TextStreamPart`。

    Args:
        event: opencode SSE 事件 dict。

    Returns:
        TextStreamPart dict（type 为 discriminator，字段与 AI SDK 兼容）；
        control / internal / unknown 事件返回 None——其中 control 事件由
        `extract_control_request()` 单独分流，绝不进入文本流。
    """
    if not isinstance(event, dict):
        return None
    etype = event.get("type")
    if etype in CONTROL_EVENT_TYPES:
        # 关键约束：permission/question 事件不得转换为 TextStreamPart
        return None
    mapper = _TYPE_MAPPERS.get(etype)
    if mapper is None:
        return None
    return mapper(event)


def extract_control_request(event: Any) -> Optional[dict]:
    """提取 permission/question 控制事件（U3 通道专用，不入文本流）。

    仅处理 `permission.v2.asked` / `question.v2.asked`，其余事件返回 None。

    Returns:
        控制事件 dict：{"type", "sessionID", "requestID", "data"}；
        requestID 取自核载荷 data.id（per_*/que_* 前缀），供 reply 端点复用。
    """
    if not isinstance(event, dict):
        return None
    etype = event.get("type")
    if etype not in CONTROL_EVENT_TYPES:
        return None
    return {
        "type": etype,
        "sessionID": _field(event, "sessionID"),
        "requestID": _field(event, "id") or _field(event, "requestID"),
        "data": _data_of(event),
    }
