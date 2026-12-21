# -*- coding: utf-8 -*-
"""模块0_核适配层（U0）——治理层中唯一允许接触 OpenCode 核的 Unit。

对外暴露：6 个 async 核交互函数、SSE 映射器、5 个异常类与类型定义。
本包核心（exceptions / sse_mapper / u0_kernel_adapter）严格禁止跨模块导入——
只依赖 public/interface_stub/ 契约（类型标注）与外部依赖 httpx。

运行时编排扩展（2026-08-11）：u0_governance_consumer.py 是桥接侧的**治理
消费者**（编排层角色，仅被 u0_http_bridge 使用，不通过本 __init__ 导出）。
它 import U1/U2 并把 S2 治理链接到桥接事件流（B2 检测/锚点写入/U1 落账/
B7 对账）——这是编排层职责，不改变 U0 核心适配层"只依赖 httpx"的约束。
"""

from .exceptions import (
    KernelConnectionError,
    KernelTimeoutError,
    PermissionReplyError,
    QuestionReplyError,
    SubagentSpawnError,
)
from .sse_mapper import (
    CONTROL_EVENT_TYPES,
    TEXT_STREAM_EVENT_TYPES,
    classify_event,
    extract_control_request,
    map_to_text_stream_part,
)
from .u0_kernel_adapter import (
    KERNEL_BASE_URL,
    MAX_RECONNECT_ATTEMPTS,
    AgentConfig,
    AgentHandle,
    Event,
    EventStreamHandle,
    KernelMessage,
    PermissionRule,
    Session,
    connect_event_stream,
    create_session,
    fetch_session_messages,
    interrupt_session,
    prewarm,
    reply_permission,
    reply_question,
    reply_question_answers,
    reject_question,
    send_prompt,
    spawn_subagent,
    subscribe_events,
)

__all__ = [
    # 类型
    "Event",
    "Session",
    "KernelMessage",
    "PermissionRule",
    "AgentConfig",
    "AgentHandle",
    "EventStreamHandle",
    # 异常
    "KernelConnectionError",
    "KernelTimeoutError",
    "PermissionReplyError",
    "QuestionReplyError",
    "SubagentSpawnError",
    # async 函数
    "subscribe_events",
    "connect_event_stream",
    "prewarm",
    "create_session",
    "send_prompt",
    "reply_permission",
    "reply_question",
    "reply_question_answers",
    "reject_question",
    "interrupt_session",
    "fetch_session_messages",
    "spawn_subagent",
    # SSE 映射器
    "classify_event",
    "map_to_text_stream_part",
    "extract_control_request",
    "TEXT_STREAM_EVENT_TYPES",
    "CONTROL_EVENT_TYPES",
    # 配置
    "KERNEL_BASE_URL",
    "MAX_RECONNECT_ATTEMPTS",
]
