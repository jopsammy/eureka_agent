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
from .u0_eureka_mask import (
    ENFORCEMENT_CONFIG_ONLY as MASK_ENFORCEMENT_CONFIG_ONLY,
    ENFORCEMENT_KERNEL_CHANGE as MASK_ENFORCEMENT_KERNEL_CHANGE,
    ENFORCEMENT_LAUNCH_ENV as MASK_ENFORCEMENT_LAUNCH_ENV,
    MASK_MODES,
    build_mask_plan,
    resolve_mask,
)
from .u0_eureka_settings import (
    DEFAULT_SETTINGS,
    PAIRS as PAIRS_EUREKA,
    SOURCES as SOURCES_EUREKA,
    SettingsInvalid,
    apply_env_markers as apply_eureka_env_markers,
    build_manifest as build_load_manifest,
    load_effective as load_effective_settings,
    resolve as resolve_eureka_settings,
    resolve_layers as resolve_settings_layers,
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
    kernel_backend,
    kernel_backend_info,
    kernel_timing_snapshot,
    list_skills,
    prewarm,
    reply_permission,
    reply_question,
    reply_question_answers,
    reject_question,
    reload_config,
    reload_config_heavy,
    reload_config_light,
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
    "reload_config",
    "reload_config_light",
    "reload_config_heavy",
    "list_skills",
    # F701 R13.5 P2：显式 kernel backend 读回 + A_main_kernel 观测
    "kernel_backend",
    "kernel_backend_info",
    "kernel_timing_snapshot",
    # eureka 运行时设置解析（f29 WP5 / E6）
    "DEFAULT_SETTINGS",
    "PAIRS_EUREKA",
    "SOURCES_EUREKA",
    "SettingsInvalid",
    "build_load_manifest",
    "load_effective_settings",
    "apply_eureka_env_markers",
    "resolve_eureka_settings",
    "resolve_settings_layers",
    # eureka 源配置 mask 计划（f29 WP4 / FC4）
    "MASK_MODES",
    "MASK_ENFORCEMENT_CONFIG_ONLY",
    "MASK_ENFORCEMENT_LAUNCH_ENV",
    "MASK_ENFORCEMENT_KERNEL_CHANGE",
    "build_mask_plan",
    "resolve_mask",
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
