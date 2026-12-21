"""phase_id <-> UI label / narration / actionable hint (single mapping table).

This module is pure data + pure functions.  It never invents phases: it only
projects a *real* bringup event into human wording.  Unknown phase ids fall back
to the raw id with an explicit "unknown phase" marker (never silently guessed).
"""

from __future__ import annotations

from typing import Any, Mapping

# The run-level meta event id.  Not part of the progress denominator.
RUN_PHASE = "run"

# The 13 real phases, in canonical order.  ``run started`` carries its own
# ``phase_order``; this list is the fallback/validation baseline.
PHASE_ORDER: list[str] = [
    "boot",
    "config_seed",
    "preflight",
    "disk_gate",
    "kernel",
    "bridge",
    "dev_spawn",
    "vite",
    "api",
    "runtime_ports",
    "hsg",
    "ports_ready",
    "renderer_interactive",
]

PHASE_SET = set(PHASE_ORDER)

# f43 robustness2：chatbox+prebuilt 的 run 会动态携带 `prebuilt_build`（不在全局分母内，
# 故不加入 PHASE_ORDER；此处仅让 label/is_known 回退路径认识它）。
PREBUILT_BUILD_PHASE = "prebuilt_build"
PHASE_SET.add(PREBUILT_BUILD_PHASE)

PHASE_LABELS: dict[str, str] = {
    RUN_PHASE: "启动会话",
    "boot": "唤醒启动器",
    "config_seed": "播种配置",
    "preflight": "预检模型凭据",
    "disk_gate": "检查磁盘余量",
    "kernel": "唤醒/复用内核",
    "bridge": "接通事件桥",
    "dev_spawn": "拉起桌面端",
    "vite": "启动渲染层服务",
    "api": "启动 API 服务",
    "runtime_ports": "对齐运行端口",
    "hsg": "点亮星轨",
    "ports_ready": "三端口贯通",
    "renderer_interactive": "首屏可交互",
    PREBUILT_BUILD_PHASE: "准备预构建 UI",
}

# Actionable next step per error_code (UI static table, not progress truth).
ERROR_HINTS: dict[str, str] = {
    "provider_absent": "补全 ~/.config/opencode/opencode.json 的 apiKey；仅诊断可加 --allow-no-provider",
    "provider_invalid": "检查 provider 配置是否有效；补全 apiKey 或显式诊断模式",
    "provider_absent_by_opt_in": "已按 opt-in 允许无 provider 启动（降级运行）",
    "disk_full": "清理 runtime/ 历史日志/archive/构建缓存，释放到硬门以上",
    "disk_warn": "磁盘余量偏低，建议清理历史日志",
    "disk_unknown": "磁盘余量未知，请检查 runtime 所在分区",
    "kernel_unavailable": "查看核日志/侧车；补 provider 或换可用核后端；勿杀共享核",
    "kernel_contract_missing": "检查核后端与契约版本，必要时重启核",
    "bridge_unavailable": "查看 bridge_instance.json 与桥日志；检查桥口占用/假死",
    "bridge_unhealthy": "桥健康屏障失败；查看桥口与桥日志",
    "dev_bringup": "查看 start_dev_<tag>.log 与 detached_child.err.log 尾窗；常见端口/依赖",
    "dev_exit_nonzero": "查看 start_dev_<tag>.log 与 detached_child.err.log 尾窗",
    "vite_timeout": "检查渲染层端口 owner 与 dev 日志；确认无外部进程占口",
    "api_timeout": "检查 API 端口 owner 与 dev 日志；确认无外部进程占口",
    "ports_not_ready": "检查 vite/api/bridge 三端口 owner；确认无外部进程占口",
    "runtime_ports_write_failed": "诊断面降级；检查 runtime/runtime_ports_<tag>.json 可写性",
    "hsg_unavailable": "可 EUREKA_HSG_DISABLE=1 先继续；星轨功能降级",
    "hsg_disabled": "已显式禁用星轨；无需处理",
    "renderer_interactive_timeout": "渲染层未出首屏；查看 dev 日志/DevTools；端口就绪不等于可交互",
    "prebuilt_missing": "预构建产物缺失；允许自动构建（EUREKA_PREBUILT_AUTO_BUILD=1）或手动 build",
    "prebuilt_stale": "预构建产物比源旧；允许自动构建或 EUREKA_PREBUILT_STALENESS=warn 仅做旧包冒烟",
    "prebuilt_build_failed": "prebuilt 构建失败，已降级 dev（较慢）；查看 f43/robustness2 构建日志",
    "prebuilt_build_timeout": "prebuilt 构建超时，已降级 dev（较慢）；查看构建日志或手动 build",
    "config_seed_skipped": "自动播种未完成（fail-open）；检查 userData 权限/provider 配置",
    "internal_error": "内部错误；查看启动日志与事件流",
    # wave-9：模型 provider 错误分类（终态 error_code）。属明确失败，不入 DEGRADED。
    "model_http_429": "provider 限流（429）；核已自动退避重试，若仍出现请稍后再试或降低并发",
    "model_generation_interrupted": "provider 生成被中断（资源不足/中止）；核已自动重试，若仍出现请稍后再试",
    "model_content_filtered": "provider 安全策略拦截（内容审核）；请调整输入/上下文后重试",
    "model_provider_error": "provider 业务错误；查看错误详情（认证/余额/参数）并按提示处理后重试",
}

# error codes that mean "degraded but run may still be ok".
# wave-9：model_http_429 / model_generation_interrupted 属瞬态（核已自动重试；以终态呈现
# 说明重试已耗尽），model_content_filtered / model_provider_error 属明确失败——四码均**不**
# 归为「降级但可继续启动」，故不入本集合。
DEGRADED_ERROR_CODES: set[str] = {
    "provider_absent_by_opt_in",
    "disk_warn",
    "disk_unknown",
    "runtime_ports_write_failed",
    "hsg_unavailable",
    "hsg_disabled",
    "config_seed_skipped",
    "bridge_unhealthy",
    "prebuilt_build_failed",
    "prebuilt_build_timeout",
}

# status glyphs used by the renderer (pure text, no GUI dependency).
STATUS_GLYPH: dict[str, str] = {
    "pending": "\u25cb",   # ○
    "started": "\u25d0",   # ◐
    "ok": "\u2713",        # ✓
    "fail": "\u2717",      # ✗
    "skip": "\u2298",      # ⊘
    "unknown": "!",
}


def phase_label(phase_id: str) -> str:
    """Return the human label for a phase id (raw id + marker if unknown)."""
    label = PHASE_LABELS.get(phase_id)
    if label is None:
        return f"{phase_id}（未知阶段/不可判定）"
    return label


def is_known_phase(phase_id: str, phase_order: list[str] | None = None) -> bool:
    if phase_id == RUN_PHASE:
        return True
    if phase_order is not None:
        return phase_id in phase_order
    return phase_id in PHASE_SET


def error_hint(error_code: str | None) -> str:
    if not error_code:
        return ""
    return ERROR_HINTS.get(error_code, "未知错误码；查看启动日志与事件流")


def say_for_event(ev: Mapping[str, Any]) -> str:
    """Project a real event's ``detail`` into a spoken-style line.

    The text is derived *only* from fields carried by the event; this function
    never fabricates a phase, percentage or timing.
    """
    phase_id = str(ev.get("phase_id", ""))
    status = str(ev.get("status", ""))
    detail = str(ev.get("detail", "")).strip()
    label = phase_label(phase_id)
    if status == "started":
        return f"{label}：{detail}" if detail else label
    glyph = STATUS_GLYPH.get(status, STATUS_GLYPH["unknown"])
    if detail:
        return f"{glyph} {label}：{detail}"
    return f"{glyph} {label}"
