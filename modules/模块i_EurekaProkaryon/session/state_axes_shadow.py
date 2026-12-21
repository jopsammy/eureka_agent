# -*- coding: utf-8 -*-
"""DEPRECATED 兼容投影（非 canonical）：legacy 三轴 shadow 纯计算。

定位（承重，K1a 2026-12-15 退役）
--------------------------------
- **canonical 状态真相 = 核内四轴**：``lifecycle``(starting/running/completed/failed/
  interrupted) × ``liveness``(active/suspended/stalled) × ``suspend_kind``(task/question/
  io/phase) + ``terminal_resumable`` 三态；由 ``execution.SessionState.frame()`` /
  ``list_row()`` 直接产出，并经模块17 公开契约映射为 canonical ``axes``。
- 本文件旧「三轴」字段（``liveness`` alive/unknown/dead、``lifecycle`` active/closed）
  属 **legacy 兼容投影（非 canonical）**，**不再由 frame()/list_row() 产出**
  （``axes_shadow`` additive 字段已退役，避免与四轴同名异义并列判死）。
- ``compute_axes`` 仅保留给历史兼容测试与离线迁移对照，输出显式带
  ``canonical=False / deprecated=True``；任何判死 / 回收 / 终止 / 读面决策**不得**消费本模块。
- ``EUREKA_STATE_AXES_SHADOW`` 开关随之退役（保留常量仅兼容旧测试引用）；打开也不会再产出
  ``axes_shadow``。

为什么在核（模块i）而不是 U2
---------------------------
U2 (``模块2_状态投影引擎/u2_state_projection.py``) 投影的是**治理 checkpoint 闭合状态**
（``checkpoint_ref -> CheckpointStatus``），其输入是 ``GovernanceEvent``，**不含**
会话 liveness/lifecycle 运行时事实。会话运行时的唯一真相源 = 核 ``SessionState``（被
``/session/:id/state`` 直接返回；对外读模型 ``public/schema/terminal/session_state_view``
由桥 U0 从该帧投影）。三轴属**会话运行时**语义，故落在核帧；模块17 是策略/契约层，
不反向 import 本文件。

真实不变量（在代码里落实，非注释口号）
-------------------------------------
1. **unknown 不压扁**：liveness 只会显式产出 alive/unknown/dead；无正向证据时返回
   unknown，绝不把未知强判为 alive 或 dead。
2. **heartbeat ≠ progress**：progress 的 ``epoch`` 只取 ``activity_epoch``（真实产出推进），
   ``age_ms`` 只按 ``last_progress_mono``（真实进展时刻）计算；**绝不**用 ``updated_at_ms``
   （含心跳 / 状态刷新）冒充进展，无进展时刻则 ``age_ms=None``（未知，不伪造成 0）。
3. **closed ≠ dead**：``state=terminal`` 且非死亡原因 → ``lifecycle=closed``，绝不判 dead。
4. **dead 仅死亡原因终态**：仅当 ``terminal_reason`` / ``terminal_error_code`` 命中
   ``DEATH_CAUSES``（独立死亡原因终态）才置 dead；``lease_expired`` 是 fencing 事件，
   只令 liveness=unknown（可能活着，只是丢了租约），**绝不进 dead**；同样地
   ``lease_fenced`` / ``lease_unknown``（续租顺延，2026-12-11）也只令 unknown。
"""

from __future__ import annotations

import os

#: Phase1 shadow 开关（默认关闭 = 不产出三轴字段，旧行为逐字不变）。
ENV_STATE_AXES_SHADOW = "EUREKA_STATE_AXES_SHADOW"

#: 显式死亡原因终态（带死亡原因的终态 = 独立死亡证据的一种，可直接判 dead）。
#: 保守：只列显式进程级死亡原因；``failed`` / ``model_*`` 等不属于此集合。
DEATH_CAUSES = frozenset({"process_exit", "panic", "oom_kill", "executor_lost"})

#: 正常闭合（只关 run、不判死）的终态原因。
CLOSED_CAUSES = frozenset({"completed", "cancelled"})

LIVENESS_ALIVE = "alive"
LIVENESS_UNKNOWN = "unknown"
LIVENESS_DEAD = "dead"

LIFECYCLE_ACTIVE = "active"
LIFECYCLE_CLOSED = "closed"

ISOLATION_ATTACHED = "attached"
ISOLATION_ISOLATED = "isolated"
ISOLATION_SUPERSEDED = "superseded"

OBSERVER_HEALTHY = "healthy"
OBSERVER_DEGRADED = "degraded"
OBSERVER_STALLED = "stalled"
OBSERVER_UNKNOWN = "unknown"

COVERAGE_COMPLETE = "complete"
COVERAGE_PARTIAL = "partial"
COVERAGE_UNAVAILABLE = "unavailable"


def axes_shadow_enabled() -> bool:
    """[DEPRECATED] 旧 shadow 开关读取（仅兼容历史测试；生产已不消费）。

    K1a 起 ``axes_shadow`` additive 字段退役（canonical = 四轴），本函数保留只为
    旧测试/迁移脚本不 ImportError；不得据此产出或判定会话状态。
    """
    return str(os.environ.get(ENV_STATE_AXES_SHADOW, "")).strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


def _derive_liveness(
    *,
    state: str,
    last_status_reason: str | None,
    terminal_reason: str | None,
    terminal_error_code: str | None,
) -> str:
    """三轴之 liveness（alive/unknown/dead）——**不压扁、不误判**。

    判定顺序（先终态后进展，避免 lease_expired 被 idle 误判 alive）：
    1. 终态命中死亡原因 → dead（唯一判死路径）；
    2. 终态命中正常闭合（completed/cancelled）→ alive（closed≠dead）；
    3. 其它终态（如 failed/model_*，非死亡原因）→ unknown（保守，不声称 alive，也不判死）；
    4. 非终态但 ``last_status_reason=lease_expired`` → unknown（fencing，可能活着）；
    5. idle/busy → alive；其余 → unknown。
    """
    reason = terminal_error_code or terminal_reason
    if state == "terminal":
        if terminal_reason in DEATH_CAUSES or terminal_error_code in DEATH_CAUSES:
            return LIVENESS_DEAD
        if terminal_reason in CLOSED_CAUSES:
            return LIVENESS_ALIVE
        # 非死亡原因的终态（failed / model_* / 未知 reason）：保守 unknown，绝不 dead。
        return LIVENESS_UNKNOWN
    if last_status_reason == "lease_expired":
        # 被租约回收：丢了 fencing，但无独立死亡证据——unknown，不是 dead。
        return LIVENESS_UNKNOWN
    if last_status_reason in ("lease_fenced", "lease_unknown"):
        # 2026-12-11（stall-aware）：续租失败顺延（写权限被挡 / 到顶 unknown）——丢了 fencing，
        # 但回合仍保留、无独立死亡证据——unknown，不是 dead。
        return LIVENESS_UNKNOWN
    if state in ("idle", "busy"):
        return LIVENESS_ALIVE
    _ = reason  # 保留变量语义（终态错误原因来源），不参与本分支判断
    return LIVENESS_UNKNOWN


def _derive_lifecycle(state: str) -> str:
    """三轴之 lifecycle：终态 → closed；其余 → active（回收不关 run，仍是 active）。"""
    return LIFECYCLE_CLOSED if state == "terminal" else LIFECYCLE_ACTIVE


def _derive_isolation() -> str:
    """三轴之 isolation：Phase1 shadow 恒 attached（隔离/换代属 Phase2 quarantine_requeue）。

    返回**置信默认**而非猜测：本阶段核帧内不存在 isolated/superseded 事实，按 attached
    如实上报，并在变更档登记为 Phase2 待补的 generation/requeue 数据源。
    """
    return ISOLATION_ATTACHED


def _derive_observer_health(liveness_state: str) -> str:
    """observer.health：由核侧看护投影 ``liveness_state`` 映射（观察者能不能看）。"""
    if liveness_state == "active":
        return OBSERVER_HEALTHY
    if liveness_state == "suspended":
        return OBSERVER_DEGRADED
    if liveness_state == "stalled":
        return OBSERVER_STALLED
    return OBSERVER_UNKNOWN


def _derive_last_action(
    *,
    state: str,
    last_status_reason: str | None,
    terminal_reason: str | None,
    terminal_error_code: str | None,
    fencing_token: int,
) -> dict:
    """last_action{action,actor,reason,generation}：最近一次生命周期动作的只读投影。

    只从既有事实派生，不新增事实源。``generation`` = ``fencing_token``（换代/回收时递增）。
    """
    if last_status_reason == "lease_expired":
        action = "reclaim"
    elif state == "terminal":
        action = "terminal"
    elif state == "busy":
        action = "run"
    elif state == "idle":
        action = "idle"
    else:
        action = None
    reason = last_status_reason or terminal_error_code or terminal_reason
    return {
        "action": action,
        "actor": "kernel",
        "reason": reason,
        "generation": int(fencing_token),
    }


def _derive_reason_code(
    *,
    last_status_reason: str | None,
    terminal_reason: str | None,
    terminal_error_code: str | None,
) -> str | None:
    """顶层 reason_code：机器可读的最近原因码（无 = None，不伪造）。"""
    return terminal_error_code or terminal_reason or last_status_reason or None


def compute_axes(facts: dict) -> dict:
    """[DEPRECATED / 非 canonical] legacy 三轴兼容投影纯函数。

    注意：本函数输出的 ``liveness``（alive/unknown/dead）与 ``lifecycle``（active/closed）
    是 **legacy shadow 词汇**，与 canonical 四轴的 ``liveness``（active/suspended/stalled）
    与 ``lifecycle``（starting/running/completed/failed/interrupted）**同名异义**。
    输出固定带 ``canonical=False``、``deprecated=True``；只可用于离线兼容对照，
    **不得**用于判死 / 回收 / 终止 / 读面决策（决策统一走模块17 policy + canonical 四轴）。

    Args:
        facts: 至少包含下列键（缺省按安全默认）：
            state: str                # idle/busy/terminal
            last_status_reason: str|None
            terminal_reason: str|None
            terminal_error_code: str|None
            liveness_state: str        # active/suspended/stalled
            activity_epoch: int        # 真实进展纪元（heartbeat≠progress）
            last_progress_mono: float  # 最近一次真实进展的单调时钟（<=0 = 未知）
            now_mono: float            # 观测时刻的单调时钟
            updated_at_ms: int         # 观测墙钟（仅作 observed_at_ms，不作进展龄）
            fencing_token: int

    Returns:
        含 legacy ``liveness/lifecycle/isolation/observer/coverage/progress/last_action/
        reason_code`` + ``canonical=False/deprecated=True`` 的 dict。
    """
    state = str(facts.get("state") or "")
    last_status_reason = facts.get("last_status_reason")
    terminal_reason = facts.get("terminal_reason")
    terminal_error_code = facts.get("terminal_error_code")
    liveness_state = str(facts.get("liveness_state") or "")
    activity_epoch = int(facts.get("activity_epoch") or 0)
    fencing_token = int(facts.get("fencing_token") or 1)
    try:
        last_progress_mono = float(facts.get("last_progress_mono") or 0.0)
    except (TypeError, ValueError):
        last_progress_mono = 0.0
    try:
        now_mono = float(facts.get("now_mono") or 0.0)
    except (TypeError, ValueError):
        now_mono = 0.0
    try:
        updated_at_ms = int(facts.get("updated_at_ms") or 0)
    except (TypeError, ValueError):
        updated_at_ms = 0

    if last_progress_mono > 0.0 and now_mono >= last_progress_mono:
        age_ms = int((now_mono - last_progress_mono) * 1000.0)
    else:
        # 无真实进展时刻 = 未知；绝不回落到 updated_at_ms（心跳/刷新）冒充进展龄。
        age_ms = None

    progress = {
        "epoch": activity_epoch,
        "age_ms": age_ms,
        "observed_at_ms": updated_at_ms if updated_at_ms > 0 else None,
    }

    # coverage：能给出真实进展龄才完整；进展龄未知 → partial（未覆盖 ≠ 健康/完整）。
    if age_ms is not None:
        coverage = {
            "status": COVERAGE_COMPLETE,
            "observed": ["liveness", "lifecycle", "isolation", "last_action"],
            "expected": None,
            "reason": None,
        }
    else:
        coverage = {
            "status": COVERAGE_PARTIAL,
            "observed": ["liveness", "lifecycle", "isolation", "last_action"],
            "expected": None,
            "reason": "progress_age_unknown",
        }

    return {
        # 显式非 canonical：避免与 canonical 四轴同名混淆 / 被误当判死来源。
        "canonical": False,
        "deprecated": True,
        "liveness": _derive_liveness(
            state=state,
            last_status_reason=last_status_reason,
            terminal_reason=terminal_reason,
            terminal_error_code=terminal_error_code,
        ),
        "lifecycle": _derive_lifecycle(state),
        "isolation": _derive_isolation(),
        "observer": {
            "health": _derive_observer_health(liveness_state),
            "fault_domain": "kernel_execution",
            "source": "kernel.session.frame",
        },
        "coverage": coverage,
        "progress": progress,
        "last_action": _derive_last_action(
            state=state,
            last_status_reason=last_status_reason,
            terminal_reason=terminal_reason,
            terminal_error_code=terminal_error_code,
            fencing_token=fencing_token,
        ),
        "reason_code": _derive_reason_code(
            last_status_reason=last_status_reason,
            terminal_reason=terminal_reason,
            terminal_error_code=terminal_error_code,
        ),
    }
