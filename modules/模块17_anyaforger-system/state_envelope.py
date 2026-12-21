# -*- coding: utf-8 -*-
"""模块17 anyaforger-system · canonical 策略/信封/阈值/传输统一承接层。

公开契约：``public/interface_stub/anyaforger_api.pyi`` 1.0.0
状态信封：``public/schema/module17/state_envelope.schema.json`` 1.0.0
canonical 四轴：``lifecycle`` / ``liveness`` / ``suspend_kind`` / ``transport``
+ ``terminal_resumable`` 三态（true/false/null）。

承重不变量：
- unknown≠dead / slow≠dead / transport-never-terminal / closed≠dead
- dead 只来自独立死亡证据；``lease_expired`` 只是 fencing（非死亡）
- ``terminal_resumable`` 仅 interrupted 有意义；legacy 未回填为 null，不臆测
- 读路径只观察：build/decide/transport 不产生 reclaim/终态副作用
- 模块17 不 import 核/模块0 实现：传输经注入 ``KernelClientPort``

装载入口（消费者把本模块目录加入 sys.path 后）::

    sys.path.insert(0, "<repo>/modules/模块17_anyaforger-system")
    from anyaforger_public import create_provider, AnyAForgerProvider
    # 或等价地：from state_envelope import create_provider

策略证据键（``decide`` 的 ``evidence`` 映射，均可选）：
- ``observer_health`` / ``coverage_status``：覆盖信封观测健康/覆盖度
- ``progress_age_ms`` / ``wall_clock_elapsed_ms`` / ``rss_mb`` / ``avail_mb``：
  阈值判定输入（未给时尽量读信封 progress.age_ms）
- ``safety_valve``：``V1`` / ``V2`` / ``V3`` 提示（仍以阈值单点为准）
- ``lease_expired`` / ``lease_fenced``：fencing 信号（永不判死）
- ``independent_death_evidence`` / ``death_evidence``：独立死亡证据
  （``death_evidence={"independent": true, "reason": "..."}`` 等价）
- ``command_digest``：与 Exemption.command_digest 对账（防错豁免）

Decision 语义：
- ``terminal``：本次决策是否授权一次终态/中断收口（独立死亡 reclaim 或安全阀
  mark_interrupted 为 true；observe/wait/escalate/fence/no_op/allow_resume 为 false）
- ``evidence.allow_terminate`` / ``evidence.allow_restart``：仅独立死亡证据分支为 true
- 可续中断（interrupted + terminal_resumable=true）→ ``allow_resume``（auto_resume 建议）
- 豁免 wall 名：``safety_progress`` / ``safety_wall_clock`` / ``safety_resource``
  （也接受 ``safety`` / ``*`` 通配），须具名、有期限、授权人非空、指纹一致。
"""

from __future__ import annotations

import copy
import os
import sys
import threading
import time
from collections.abc import Mapping, Sequence
from typing import Any, Literal, Optional, Protocol, TypedDict

__version__ = "1.0.0"

# ---------------------------------------------------------------- 冻结枚举
Lifecycle = Literal["starting", "running", "completed", "failed", "interrupted"]
Liveness = Literal["active", "suspended", "stalled"]
SuspendKind = Literal["task", "question", "io", "phase"]
TransportHealth = Literal[
    "normal", "reconnecting", "abnormal", "disconnected_confirmed"
]
Isolation = Literal["attached", "isolated", "superseded"]
ObserverHealth = Literal["healthy", "degraded", "stalled", "unknown"]
CoverageStatus = Literal["complete", "partial", "unavailable"]
ChildOutcomeKind = Literal["closed", "dead", "unknown", "superseded"]
LastActionKind = Literal["reclaim", "terminal", "run", "idle"]
DecisionAction = Literal[
    "observe",
    "wait",
    "escalate",
    "fence",
    "reclaim",
    "mark_interrupted",
    "allow_resume",
    "no_op",
]

LIFECYCLES = frozenset(
    {"starting", "running", "completed", "failed", "interrupted"}
)
LIVENESS_STATES = frozenset({"active", "suspended", "stalled"})
SUSPEND_KINDS = frozenset({"task", "question", "io", "phase"})
TRANSPORT_STATES = frozenset(
    {"normal", "reconnecting", "abnormal", "disconnected_confirmed"}
)
ISOLATIONS = frozenset({"attached", "isolated", "superseded"})
OBSERVER_HEALTH_STATES = frozenset({"healthy", "degraded", "stalled", "unknown"})
COVERAGE_STATUSES = frozenset({"complete", "partial", "unavailable"})
LAST_ACTION_KINDS = frozenset({"reclaim", "terminal", "run", "idle"})
TERMINAL_LIFECYCLES = frozenset({"completed", "failed", "interrupted"})
DEATH_CAUSES = frozenset({"process_exit", "panic", "oom_kill", "executor_lost"})


# ---------------------------------------------------------------- 异常
class ShadowNotAvailable(RuntimeError):
    """输入帧缺 canonical axes 事实（不可判定，不得伪造）。"""


class ProviderConfigError(ValueError):
    """provider 配置非法。"""


class TransportUnavailable(ShadowNotAvailable):
    """传输端口未配置/取帧失败/帧缺 canonical 字段（结构化错误）。"""

    def __init__(
        self,
        reason_code: str,
        *,
        session_id: Optional[str] = None,
        detail: Optional[str] = None,
    ) -> None:
        self.reason_code = str(reason_code)
        self.session_id = session_id
        self.detail = detail
        msg = self.reason_code
        if session_id is not None:
            msg += f" (session_id={session_id})"
        if detail:
            msg += f": {detail}"
        super().__init__(msg)


class StaleGenerationError(ShadowNotAvailable):
    """旧代响应/delta 拒收（generation 落后于当前代，不得覆盖新一代）。"""

    def __init__(
        self,
        *,
        session_id: Optional[str] = None,
        current_generation: int,
        delta_generation: int,
    ) -> None:
        self.reason_code = "stale_generation_rejected"
        self.session_id = session_id
        self.current_generation = int(current_generation)
        self.delta_generation = int(delta_generation)
        super().__init__(
            "stale_generation_rejected: "
            f"delta_generation={self.delta_generation} "
            f"< current_generation={self.current_generation}"
        )


# ---------------------------------------------------------------- TypedDict 契约
class ObserverRecord(TypedDict):
    health: ObserverHealth
    fault_domain: str
    source: str


class CoverageRecord(TypedDict):
    status: CoverageStatus
    observed: list[str]
    expected: Optional[list[str]]
    reason: Optional[str]


class ProgressRecord(TypedDict):
    epoch: int
    age_ms: Optional[int]
    observed_at_ms: Optional[int]


class LastActionRecord(TypedDict):
    action: Optional[LastActionKind]
    actor: Optional[str]
    reason: Optional[str]
    generation: int


class TransportHealthAxis(TypedDict):
    channel_id: str
    state: TransportHealth
    reason: Optional[str]
    channels: dict[str, TransportHealth]


class StateEnvelope(TypedDict):
    state_rev: int
    session_id: str
    generation: int
    lifecycle: Lifecycle
    liveness: Optional[Liveness]
    suspend_kind: Optional[SuspendKind]
    transport: TransportHealth
    terminal_resumable: Optional[bool]
    transport_health: TransportHealthAxis
    observer: ObserverRecord
    coverage: CoverageRecord
    progress: ProgressRecord
    isolation: Isolation
    last_action: LastActionRecord
    reason_code: Optional[str]
    terminal: Optional[dict]
    closed_cause: Optional[str]
    detail_ref: Optional[str]


class StateDelta(TypedDict):
    session_id: str
    state_rev: int
    since_rev: int
    changed: list[str]
    envelope: StateEnvelope


class ChildOutcome(TypedDict):
    outcome: ChildOutcomeKind
    envelope: StateEnvelope
    reason_code: Optional[str]


class Decision(TypedDict):
    action: DecisionAction
    reason_code: str
    terminal: bool
    resumable: Optional[bool]
    evidence: dict[str, Any]
    threshold_version: str
    exemption_id: Optional[str]


class Exemption(TypedDict, total=False):
    exemption_id: str
    wall: str
    reason: str
    granted_by: str
    expires_at_ms: Optional[int]
    command_digest: Optional[str]


class ThresholdSet(TypedDict):
    threshold_version: str
    lease_ttl_ms: int
    lease_defer_max_s: float
    safety_progress_timeout_s: float
    safety_run_wall_clock_s: float
    safety_rss_limit_mb: int
    safety_avail_floor_mb: int
    safety_check_interval_s: float
    comm_sample_ttl_ms: int


class PaceContract(TypedDict):
    contract_version: str
    policy_version: str
    threshold_version: str
    guardian_pacing_retry_attempts: int
    guardian_pacing_retry_interval_s: float
    f34_guard_window_ms: int
    root_repacing_requires: list[str]


class ProviderConfig(TypedDict, total=False):
    policy_version: str
    threshold_version: str
    transport_health_view: Optional[Mapping[str, object]]
    transport_channel: Optional[str]
    kernel_client: object


class KernelClientPort(Protocol):
    def fetch_session_state(self, session_id: str) -> Mapping[str, object]: ...

    def fetch_child_frame(self, session_id: str) -> Mapping[str, object]: ...


class AnyAForgerProvider(Protocol):
    def policy_version(self) -> str: ...

    def threshold_version(self) -> str: ...

    def thresholds(self) -> ThresholdSet: ...

    def build_envelope(
        self,
        frame: Mapping[str, object],
        *,
        state_rev: int = 0,
        transport_health_view: Optional[Mapping[str, object]] = None,
        transport_channel: Optional[str] = None,
    ) -> StateEnvelope: ...

    def axes_payload(self, envelope: StateEnvelope) -> dict[str, object]: ...

    def decide(
        self,
        *,
        envelope: StateEnvelope,
        evidence: Mapping[str, object],
        now_ms: int,
        exemptions: Sequence[Exemption] = ...,
    ) -> Decision: ...

    def is_exempt(
        self,
        exemption: Exemption,
        *,
        wall: str,
        now_ms: int,
        command_digest: Optional[str] = None,
    ) -> bool: ...

    def map_transport_health(
        self,
        view: Optional[Mapping[str, object]],
        *,
        channel_id: Optional[str] = None,
    ) -> TransportHealthAxis: ...

    def get_child_state(self, session_id: str) -> StateEnvelope: ...

    def subscribe_child_state(self, session_id: str, since_rev: int) -> StateDelta: ...

    def await_child_outcome(self, session_id: str, timeout_ms: int) -> ChildOutcome: ...


# ---------------------------------------------------------------- 阈值单点
DEFAULT_POLICY_VERSION = "anyaforger-policy/1"
DEFAULT_THRESHOLD_VERSION = "anyaforger-thresholds/1"
THRESHOLD_VERSION = DEFAULT_THRESHOLD_VERSION
PACE_CONTRACT_VERSION = "pace/1"

_THRESHOLD_SETS: dict[str, dict[str, Any]] = {
    DEFAULT_THRESHOLD_VERSION: {
        "threshold_version": DEFAULT_THRESHOLD_VERSION,
        "lease_ttl_ms": 30000,
        "lease_defer_max_s": 120.0,
        "safety_progress_timeout_s": 300.0,
        "safety_run_wall_clock_s": 7200.0,
        "safety_rss_limit_mb": 4096,
        "safety_avail_floor_mb": 1024,
        "safety_check_interval_s": 5.0,
        "comm_sample_ttl_ms": 5000,
    }
}

# 扩展策略阈值表（f34 / guardian 相关；与 kernel config / comm_health /
# guardian_config / f34_hang_guard 的既有缺省对齐，供 G2/Cherry/K2 单点读取）。
_POLICY_THRESHOLDS: dict[str, Any] = {
    "f34_guard_window_ms": 900000,
    "f34_transport_observe_log_interval_ms": 60000,
    "f34_transport_escalate_interval_ms": 300000,
    "guardian_kernel_miss_threshold": 3,
    "guardian_bridge_miss_threshold": 2,
    "guardian_poll_interval_s": 5.0,
    "guardian_pacing_retry_attempts": 7,
    "guardian_pacing_retry_interval_s": 1.0,
    "guardian_aux_miss_threshold": 3,
    "guardian_aux_max_restarts_per_window": 5,
    "guardian_aux_restart_window_s": 3600.0,
}

_ROOT_REPACING_REQUIRES = [
    "observer_healthy",
    "coverage_complete",
    "root_stalled",
    "no_terminal",
    "not_global_stall",
]


def get_thresholds(threshold_version: Optional[str] = None) -> ThresholdSet:
    version = DEFAULT_THRESHOLD_VERSION if threshold_version is None else threshold_version
    if not isinstance(version, str) or version not in _THRESHOLD_SETS:
        raise ProviderConfigError(f"unknown threshold_version: {version!r}")
    return ThresholdSet(**copy.deepcopy(_THRESHOLD_SETS[version]))


def get_policy_thresholds(threshold_version: Optional[str] = None) -> dict[str, Any]:
    out: dict[str, Any] = dict(get_thresholds(threshold_version))
    out.update(copy.deepcopy(_POLICY_THRESHOLDS))
    return out


def get_pace_contract(threshold_version: Optional[str] = None) -> PaceContract:
    ths = get_thresholds(threshold_version)
    pol = get_policy_thresholds(ths["threshold_version"])
    return PaceContract(
        contract_version=PACE_CONTRACT_VERSION,
        policy_version=DEFAULT_POLICY_VERSION,
        threshold_version=ths["threshold_version"],
        guardian_pacing_retry_attempts=int(pol["guardian_pacing_retry_attempts"]),
        guardian_pacing_retry_interval_s=float(
            pol["guardian_pacing_retry_interval_s"]
        ),
        f34_guard_window_ms=int(pol["f34_guard_window_ms"]),
        root_repacing_requires=list(_ROOT_REPACING_REQUIRES),
    )


# ---------------------------------------------------------------- 小型校验工具
def _nonneg_int(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    return None


def _pos_int(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and value >= 1:
        return value
    return None


def _number(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return False


def _channel_id(value: Any) -> Optional[str]:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


# ---------------------------------------------------------------- A 轴传输映射
def map_transport_health(
    view: Optional[Mapping[str, object]],
    *,
    channel_id: Optional[str] = None,
) -> TransportHealthAxis:
    """comm_health 视图 → A 轴记录（非法/缺失 → abnormal，绝不 disconnected_confirmed）。"""
    normalized: dict[str, str] = {}
    if isinstance(view, Mapping):
        for cid, raw in view.items():
            state = raw.get("state") if isinstance(raw, Mapping) else raw
            state_str = str(state) if state is not None else ""
            normalized[str(cid)] = (
                state_str if state_str in TRANSPORT_STATES else "abnormal"
            )
    chan = _channel_id(channel_id)
    if chan is None:
        chan = next(iter(normalized), "unknown")
    state = normalized.get(chan)
    if state is None:
        state = "abnormal"
        reason: Optional[str] = "no_transport_sample"
    else:
        reason = None
    return TransportHealthAxis(
        channel_id=str(chan),
        state=state,  # type: ignore[typeddict-item]
        reason=reason,
        channels=dict(normalized),
    )


def transport_health_from_view(
    view: Optional[Mapping[str, object]],
    *,
    channel_id: Optional[str] = None,
) -> TransportHealthAxis:
    """兼容别名：等价于 ``map_transport_health``（同一 A 轴语义）。"""
    return map_transport_health(view, channel_id=channel_id)


def _looks_like_axis_record(value: Mapping[str, object]) -> bool:
    return (
        "channel_id" in value
        and "state" in value
        and "channels" in value
    )


def _axis_from_record(
    record: Mapping[str, object],
    *,
    channel_id: Optional[str],
) -> TransportHealthAxis:
    raw_state = record.get("state")
    state = str(raw_state) if raw_state in TRANSPORT_STATES else "abnormal"
    raw_channels = record.get("channels")
    channels: dict[str, str] = {}
    if isinstance(raw_channels, Mapping):
        for cid, raw in raw_channels.items():
            st = str(raw) if raw in TRANSPORT_STATES else "abnormal"
            channels[str(cid)] = st
    chan = _channel_id(channel_id) or _channel_id(record.get("channel_id")) or "unknown"
    raw_reason = record.get("reason")
    reason = str(raw_reason) if isinstance(raw_reason, str) else None
    if raw_state not in TRANSPORT_STATES:
        reason = reason or "invalid_transport_sample"
    return TransportHealthAxis(
        channel_id=chan,
        state=state,  # type: ignore[typeddict-item]
        reason=reason,
        channels=channels,
    )


def _transport_axis_for_frame(
    frame: Mapping[str, object],
    axes_src: Optional[Mapping[str, object]],
    transport_health_view: Optional[Mapping[str, object]],
    transport_channel: Optional[str],
) -> TransportHealthAxis:
    if transport_health_view is not None:
        return map_transport_health(transport_health_view, channel_id=transport_channel)

    sources: list[Mapping[str, object]] = [frame]
    if axes_src is not None:
        sources.append(axes_src)
    for src in sources:
        for key in ("transport_health_view", "transport_health"):
            candidate = src.get(key)
            if candidate is None:
                continue
            if isinstance(candidate, Mapping):
                if _looks_like_axis_record(candidate):
                    return _axis_from_record(candidate, channel_id=transport_channel)
                return map_transport_health(candidate, channel_id=transport_channel)
            return map_transport_health(None, channel_id=transport_channel)

    for src in sources:
        if "transport" in src and src.get("transport") is not None:
            raw_transport = src.get("transport")
            if isinstance(raw_transport, str) and raw_transport in TRANSPORT_STATES:
                chan = _channel_id(transport_channel) or "unknown"
                channels = {chan: raw_transport} if chan != "unknown" else {}
                return TransportHealthAxis(
                    channel_id=chan,
                    state=raw_transport,  # type: ignore[typeddict-item]
                    reason=None,
                    channels=channels,
                )
            return map_transport_health(None, channel_id=transport_channel)
    return map_transport_health(None, channel_id=transport_channel)


# ---------------------------------------------------------------- canonical envelope
_ENVELOPE_FIELDS: tuple[str, ...] = (
    "state_rev",
    "session_id",
    "generation",
    "lifecycle",
    "liveness",
    "suspend_kind",
    "transport",
    "terminal_resumable",
    "transport_health",
    "observer",
    "coverage",
    "progress",
    "isolation",
    "last_action",
    "reason_code",
    "terminal",
    "closed_cause",
    "detail_ref",
)
_DELTA_TRACKED_FIELDS: tuple[str, ...] = tuple(
    f for f in _ENVELOPE_FIELDS if f != "state_rev"
)


def _pick_axis(
    frame: Mapping[str, object],
    axes_src: Optional[Mapping[str, object]],
    key: str,
) -> tuple[Any, bool]:
    if key in frame:
        return frame.get(key), True
    if axes_src is not None and key in axes_src:
        return axes_src.get(key), True
    return None, False


def _pick_aux(
    frame: Mapping[str, object],
    axes_src: Optional[Mapping[str, object]],
    legacy_shadow: Optional[Mapping[str, object]],
    key: str,
) -> Any:
    for src in (frame, axes_src, legacy_shadow):
        if isinstance(src, Mapping) and key in src and src.get(key) is not None:
            return src.get(key)
    return None


def _default_observer() -> ObserverRecord:
    return ObserverRecord(
        health="unknown",
        fault_domain="session",
        source="module17.build_envelope",
    )


def _sanitize_observer(value: Any) -> ObserverRecord:
    if isinstance(value, Mapping):
        health = value.get("health")
        fault_domain = value.get("fault_domain")
        source = value.get("source")
        if (
            health in OBSERVER_HEALTH_STATES
            and isinstance(fault_domain, str)
            and fault_domain
            and isinstance(source, str)
            and source
        ):
            return ObserverRecord(
                health=health,  # type: ignore[typeddict-item]
                fault_domain=fault_domain,
                source=source,
            )
    return _default_observer()


def _sanitize_coverage(value: Any) -> CoverageRecord:
    if isinstance(value, Mapping):
        status = value.get("status")
        observed = value.get("observed")
        expected = value.get("expected")
        reason = value.get("reason")
        if status in COVERAGE_STATUSES and isinstance(observed, (list, tuple)):
            obs = [str(x) for x in observed]
            exp: Optional[list[str]] = None
            if isinstance(expected, (list, tuple)):
                exp = [str(x) for x in expected]
            elif expected is not None:
                exp = None
            rsn = str(reason) if isinstance(reason, str) else None
            return CoverageRecord(
                status=status,  # type: ignore[typeddict-item]
                observed=obs,
                expected=exp,
                reason=rsn,
            )
    return CoverageRecord(
        status="unavailable",
        observed=[],
        expected=None,
        reason="coverage_unavailable_in_frame",
    )


def _sanitize_progress(value: Any) -> ProgressRecord:
    if isinstance(value, Mapping):
        epoch = _nonneg_int(value.get("epoch"))
        if epoch is not None:
            age = _nonneg_int(value.get("age_ms"))
            observed_at = _nonneg_int(value.get("observed_at_ms"))
            return ProgressRecord(epoch=epoch, age_ms=age, observed_at_ms=observed_at)
    return ProgressRecord(epoch=0, age_ms=None, observed_at_ms=None)


def _sanitize_last_action(value: Any, generation: int) -> LastActionRecord:
    if isinstance(value, Mapping):
        action = value.get("action")
        if action not in LAST_ACTION_KINDS:
            action = None
        actor_raw = value.get("actor")
        actor = str(actor_raw) if actor_raw is not None else None
        reason_raw = value.get("reason")
        reason = str(reason_raw) if reason_raw is not None else None
        gen = _pos_int(value.get("generation")) or generation
        return LastActionRecord(
            action=action,  # type: ignore[typeddict-item]
            actor=actor,
            reason=reason,
            generation=gen,
        )
    return LastActionRecord(action=None, actor=None, reason=None, generation=generation)


def _resolve_generation(
    frame: Mapping[str, object],
    axes_src: Optional[Mapping[str, object]],
    legacy_shadow: Optional[Mapping[str, object]],
) -> int:
    for src in (frame, axes_src):
        if isinstance(src, Mapping):
            gen = _pos_int(src.get("generation"))
            if gen is not None:
                return gen
    gen = _pos_int(frame.get("fencing_token"))
    if gen is not None:
        return gen
    for src in (frame, axes_src, legacy_shadow):
        if isinstance(src, Mapping):
            la = src.get("last_action")
            if isinstance(la, Mapping):
                gen = _pos_int(la.get("generation"))
                if gen is not None:
                    return gen
    return 1


def build_envelope(
    frame: Mapping[str, object],
    *,
    state_rev: int = 0,
    transport_health_view: Optional[Mapping[str, object]] = None,
    transport_channel: Optional[str] = None,
) -> StateEnvelope:
    """把核 ``/state`` 帧映射为 canonical StateEnvelope（纯派生，无副作用）。

    只接受 canonical 四轴事实（顶层 ``lifecycle``/``liveness``/``suspend_kind``/
    ``terminal_resumable``，或嵌套 canonical ``axes``）；旧 shadow 三轴
    （alive/unknown/dead、active/closed）不作为 canonical 来源。缺字段/非法
    枚举 → ``ShadowNotAvailable``，不伪造。
    """
    if not isinstance(frame, Mapping):
        raise TypeError("frame must be a mapping")
    if isinstance(state_rev, bool) or not isinstance(state_rev, int) or state_rev < 0:
        raise ValueError("state_rev must be an int >= 0")

    session_id = frame.get("session_id")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ShadowNotAvailable("frame missing canonical session_id")

    axes_src = frame.get("axes")
    if not isinstance(axes_src, Mapping):
        axes_src = None
    legacy_shadow = frame.get("axes_shadow")
    if not isinstance(legacy_shadow, Mapping):
        legacy_shadow = None

    lifecycle, has_lifecycle = _pick_axis(frame, axes_src, "lifecycle")
    if not has_lifecycle or lifecycle not in LIFECYCLES:
        raise ShadowNotAvailable(
            f"frame missing/invalid canonical lifecycle: {lifecycle!r}"
        )
    lifecycle_str = str(lifecycle)

    raw_liveness, has_liveness = _pick_axis(frame, axes_src, "liveness")
    if has_liveness and raw_liveness is not None and raw_liveness not in LIVENESS_STATES:
        raise ShadowNotAvailable(
            f"frame missing/invalid canonical liveness: {raw_liveness!r}"
        )
    if lifecycle_str == "running":
        if not has_liveness or raw_liveness not in LIVENESS_STATES:
            raise ShadowNotAvailable(
                "lifecycle=running requires canonical liveness (active/suspended/stalled)"
            )
        liveness: Optional[str] = str(raw_liveness)
    else:
        liveness = None

    raw_suspend_kind, has_suspend_kind = _pick_axis(frame, axes_src, "suspend_kind")
    if (
        has_suspend_kind
        and raw_suspend_kind is not None
        and raw_suspend_kind not in SUSPEND_KINDS
    ):
        raise ShadowNotAvailable(
            f"frame missing/invalid canonical suspend_kind: {raw_suspend_kind!r}"
        )
    if liveness == "suspended":
        if not has_suspend_kind or raw_suspend_kind not in SUSPEND_KINDS:
            raise ShadowNotAvailable(
                "liveness=suspended requires canonical suspend_kind (task/question/io/phase)"
            )
        suspend_kind: Optional[str] = str(raw_suspend_kind)
    else:
        suspend_kind = None

    raw_terminal_resumable, has_terminal_resumable = _pick_axis(
        frame, axes_src, "terminal_resumable"
    )
    if (
        has_terminal_resumable
        and raw_terminal_resumable is not None
        and not isinstance(raw_terminal_resumable, bool)
    ):
        raise ShadowNotAvailable(
            f"frame invalid canonical terminal_resumable: {raw_terminal_resumable!r}"
        )
    if lifecycle_str == "interrupted":
        terminal_resumable: Optional[bool] = (
            raw_terminal_resumable
            if isinstance(raw_terminal_resumable, bool)
            else None
        )
    else:
        terminal_resumable = None

    transport_axis = _transport_axis_for_frame(
        frame, axes_src, transport_health_view, transport_channel
    )

    generation = _resolve_generation(frame, axes_src, legacy_shadow)
    observer = _sanitize_observer(
        _pick_aux(frame, axes_src, legacy_shadow, "observer")
    )
    coverage = _sanitize_coverage(
        _pick_aux(frame, axes_src, legacy_shadow, "coverage")
    )
    progress = _sanitize_progress(
        _pick_aux(frame, axes_src, legacy_shadow, "progress")
    )
    raw_isolation = _pick_aux(frame, axes_src, legacy_shadow, "isolation")
    isolation = raw_isolation if raw_isolation in ISOLATIONS else "attached"
    last_action = _sanitize_last_action(
        _pick_aux(frame, axes_src, legacy_shadow, "last_action"), generation
    )
    raw_reason = _pick_aux(frame, axes_src, legacy_shadow, "reason_code")
    reason_code = None if raw_reason is None else str(raw_reason)
    raw_terminal = _pick_aux(frame, axes_src, legacy_shadow, "terminal")
    terminal = copy.deepcopy(dict(raw_terminal)) if isinstance(raw_terminal, Mapping) else None

    closed_cause: Optional[str] = None
    if lifecycle_str in TERMINAL_LIFECYCLES:
        raw_cause = frame.get("terminal_reason")
        if raw_cause is None:
            raw_cause = _pick_aux(frame, axes_src, legacy_shadow, "closed_cause")
        if raw_cause is None and isinstance(terminal, Mapping):
            raw_cause = terminal.get("reason")
        closed_cause = None if raw_cause is None else str(raw_cause)

    return StateEnvelope(
        state_rev=int(state_rev),
        session_id=session_id,
        generation=int(generation),
        lifecycle=lifecycle_str,  # type: ignore[typeddict-item]
        liveness=liveness,  # type: ignore[typeddict-item]
        suspend_kind=suspend_kind,  # type: ignore[typeddict-item]
        transport=transport_axis["state"],
        terminal_resumable=terminal_resumable,
        transport_health=transport_axis,
        observer=observer,
        coverage=coverage,
        progress=progress,
        isolation=isolation,  # type: ignore[typeddict-item]
        last_action=last_action,
        reason_code=reason_code,
        terminal=terminal,
        closed_cause=closed_cause,
        detail_ref=f"/session/{session_id}/state",
    )


def from_frame(
    frame: Mapping[str, object],
    *,
    state_rev: int = 0,
    transport_health_view: Optional[Mapping[str, object]] = None,
    transport_channel: Optional[str] = None,
) -> StateEnvelope:
    """兼容旧名：等价于 canonical ``build_envelope``（旧 shadow 帧不再接受）。"""
    return build_envelope(
        frame,
        state_rev=state_rev,
        transport_health_view=transport_health_view,
        transport_channel=transport_channel,
    )


def _validate_canonical_envelope(envelope: Mapping[str, object]) -> None:
    if not isinstance(envelope, Mapping):
        raise ShadowNotAvailable("envelope must be a mapping")
    lifecycle = envelope.get("lifecycle")
    liveness = envelope.get("liveness")
    suspend_kind = envelope.get("suspend_kind")
    transport = envelope.get("transport")
    terminal_resumable = envelope.get("terminal_resumable")
    if lifecycle not in LIFECYCLES:
        raise ShadowNotAvailable(f"invalid canonical lifecycle: {lifecycle!r}")
    if liveness is not None and liveness not in LIVENESS_STATES:
        raise ShadowNotAvailable(f"invalid canonical liveness: {liveness!r}")
    if suspend_kind is not None and suspend_kind not in SUSPEND_KINDS:
        raise ShadowNotAvailable(f"invalid canonical suspend_kind: {suspend_kind!r}")
    if transport not in TRANSPORT_STATES:
        raise ShadowNotAvailable(f"invalid canonical transport: {transport!r}")
    if terminal_resumable is not None and not isinstance(terminal_resumable, bool):
        raise ShadowNotAvailable(
            f"invalid canonical terminal_resumable: {terminal_resumable!r}"
        )
    if lifecycle == "running":
        if liveness not in LIVENESS_STATES:
            raise ShadowNotAvailable("lifecycle=running requires liveness")
    elif liveness is not None:
        raise ShadowNotAvailable("non-running lifecycle requires liveness=null")
    if liveness == "suspended":
        if suspend_kind not in SUSPEND_KINDS:
            raise ShadowNotAvailable("liveness=suspended requires suspend_kind")
    elif suspend_kind is not None:
        raise ShadowNotAvailable("non-suspended liveness requires suspend_kind=null")
    if lifecycle != "interrupted" and terminal_resumable is not None:
        raise ShadowNotAvailable(
            "terminal_resumable only meaningful for lifecycle=interrupted"
        )


_AXES_REQUIRED: tuple[str, ...] = (
    "lifecycle",
    "liveness",
    "suspend_kind",
    "transport",
    "terminal_resumable",
    "observer",
    "coverage",
    "progress",
    "isolation",
    "generation",
    "last_action",
    "reason_code",
    "terminal",
)


def canonical_axes(envelope: StateEnvelope) -> dict[str, object]:
    """提取 ``session_state_view`` 1.4.0 ``axes`` 载荷（与 StateEnvelope 同源）。"""
    _validate_canonical_envelope(envelope)
    if not isinstance(envelope, Mapping):
        raise ShadowNotAvailable("envelope must be a mapping")
    missing = [key for key in _AXES_REQUIRED if key not in envelope]
    if missing:
        raise ShadowNotAvailable(f"envelope missing canonical axes keys: {missing}")
    payload: dict[str, object] = {}
    for key in _AXES_REQUIRED:
        if key == "generation":
            payload[key] = int(envelope[key])
        elif key == "lifecycle":
            payload[key] = envelope[key]
        else:
            payload[key] = copy.deepcopy(envelope[key])
    if "transport_health" in envelope:
        payload["transport_health"] = copy.deepcopy(envelope["transport_health"])
    return payload


def is_stale_delta(delta: StateDelta, *, current_generation: int) -> bool:
    """旧代 delta 判定：delta.envelope.generation 与当前代数不一致 → 陈旧（拒收）。"""
    try:
        envelope = delta["envelope"]
        delta_gen = int(envelope["generation"])
    except (KeyError, TypeError, ValueError):
        return True
    return delta_gen != int(current_generation)


def to_legacy_shadow_projection(envelope: StateEnvelope) -> dict[str, Any]:
    """旧 shadow 三轴兼容投影（只读投影；canonical 四轴是唯一真相）。"""
    _validate_canonical_envelope(envelope)
    if not isinstance(envelope, Mapping):
        raise ShadowNotAvailable("envelope must be a mapping")
    lifecycle = str(envelope.get("lifecycle"))
    closed = lifecycle in TERMINAL_LIFECYCLES
    closed_cause = envelope.get("closed_cause")
    observer = envelope.get("observer")
    observer_health = (
        observer.get("health") if isinstance(observer, Mapping) else "unknown"
    )
    if closed and closed_cause in DEATH_CAUSES:
        legacy_liveness = "dead"
    elif lifecycle == "interrupted" or envelope.get("liveness") == "stalled" or (
        observer_health in {"unknown", "stalled"}
    ):
        legacy_liveness = "unknown"
    else:
        legacy_liveness = "alive"
    return {
        "liveness": legacy_liveness,
        "lifecycle": "closed" if closed else "active",
        "isolation": envelope.get("isolation"),
        "observer": copy.deepcopy(observer),
        "coverage": copy.deepcopy(envelope.get("coverage")),
        "progress": copy.deepcopy(envelope.get("progress")),
        "last_action": copy.deepcopy(envelope.get("last_action")),
        "reason_code": envelope.get("reason_code"),
    }


# ---------------------------------------------------------------- 豁免 / 决策
def is_exempt(
    exemption: Exemption,
    *,
    wall: str,
    now_ms: int,
    command_digest: Optional[str] = None,
) -> bool:
    """豁免判定：wall/有效期/授权人/理由/命令指纹一致；过期或不符即不豁免。"""
    if not isinstance(exemption, Mapping):
        return False
    if not isinstance(wall, str) or not wall:
        return False
    if isinstance(now_ms, bool) or not isinstance(now_ms, int):
        return False
    for key in ("exemption_id", "wall", "reason", "granted_by"):
        val = exemption.get(key)
        if not isinstance(val, str) or not val.strip():
            return False
    if exemption.get("wall") != wall:
        return False
    expires_at = exemption.get("expires_at_ms")
    if isinstance(expires_at, bool) or not isinstance(expires_at, int):
        return False
    if now_ms >= expires_at:
        return False
    ex_digest = exemption.get("command_digest")
    if command_digest is None:
        if ex_digest is not None:
            return False
    else:
        if not isinstance(ex_digest, str) or ex_digest != command_digest:
            return False
    return True


def _normalize_evidence(evidence: Any) -> Mapping[str, object]:
    if isinstance(evidence, Mapping):
        return evidence
    return {}


def _decide_impl(
    envelope: StateEnvelope,
    evidence: Mapping[str, object],
    *,
    now_ms: int,
    exemptions: Sequence[Exemption] = (),
    threshold_version: Optional[str] = None,
) -> Decision:
    _validate_canonical_envelope(envelope)
    if isinstance(now_ms, bool) or not isinstance(now_ms, (int, float)):
        raise ValueError("now_ms must be numeric")
    now_ms_int = int(now_ms)
    ev = _normalize_evidence(evidence)
    thv = (
        DEFAULT_THRESHOLD_VERSION
        if threshold_version is None
        else threshold_version
    )
    ths = get_thresholds(thv)

    lifecycle = str(envelope["lifecycle"])
    liveness = envelope.get("liveness")
    suspend_kind = envelope.get("suspend_kind")
    transport = str(envelope["transport"])

    obs_raw = ev.get("observer_health")
    if obs_raw in OBSERVER_HEALTH_STATES:
        observer_health = str(obs_raw)
    else:
        obs_ev = ev.get("observer")
        obs_ev_health = (
            obs_ev.get("health") if isinstance(obs_ev, Mapping) else None
        )
        if obs_ev_health in OBSERVER_HEALTH_STATES:
            observer_health = str(obs_ev_health)
        else:
            obs_env = envelope.get("observer")
            obs_env_health = (
                obs_env.get("health") if isinstance(obs_env, Mapping) else None
            )
            observer_health = (
                str(obs_env_health)
                if obs_env_health in OBSERVER_HEALTH_STATES
                else "unknown"
            )

    cov_raw = ev.get("coverage_status")
    if cov_raw in COVERAGE_STATUSES:
        coverage_status = str(cov_raw)
    else:
        cov_ev = ev.get("coverage")
        cov_ev_status = (
            cov_ev.get("status") if isinstance(cov_ev, Mapping) else None
        )
        if cov_ev_status in COVERAGE_STATUSES:
            coverage_status = str(cov_ev_status)
        else:
            cov_env = envelope.get("coverage")
            cov_env_status = (
                cov_env.get("status") if isinstance(cov_env, Mapping) else None
            )
            coverage_status = (
                str(cov_env_status)
                if cov_env_status in COVERAGE_STATUSES
                else "unavailable"
            )

    death_ev = ev.get("death_evidence")
    death_independent = False
    death_reason: Optional[str] = None
    if isinstance(death_ev, Mapping):
        death_independent = (
            _truthy(death_ev.get("independent"))
            or _truthy(death_ev.get("independent_death_evidence"))
            or _truthy(death_ev.get("independent_death"))
        )
        if death_ev.get("reason") is not None:
            death_reason = str(death_ev.get("reason"))
        elif death_ev.get("kind") is not None:
            death_reason = str(death_ev.get("kind"))
    for key in ("independent_death_evidence", "independent_death"):
        raw_ind = ev.get(key)
        if isinstance(raw_ind, Mapping):
            if raw_ind and raw_ind.get("independent") is not False and (
                raw_ind.get("independent") is True
                or _truthy(raw_ind.get("independent", True))
            ):
                death_independent = True
            if raw_ind.get("reason") is not None:
                death_reason = str(raw_ind.get("reason"))
            elif raw_ind.get("kind") is not None:
                death_reason = str(raw_ind.get("kind"))
        elif _truthy(raw_ind):
            death_independent = True
    if (
        not death_independent
        and _truthy(ev.get("independent"))
        and (
            ev.get("death_reason") is not None
            or _truthy(ev.get("process_dead"))
            or _truthy(ev.get("process_exited"))
        )
    ):
        death_independent = True
    if death_independent:
        for detail_key in ("death_reason", "death_cause", "cause"):
            if ev.get(detail_key) is not None:
                death_reason = str(ev.get(detail_key))
                break
        if not death_reason:
            death_reason = "independent_death"

    lease_expired = _truthy(ev.get("lease_expired"))
    lease_fenced = _truthy(ev.get("lease_fenced"))
    if not lease_expired and not lease_fenced:
        last_action = envelope.get("last_action")
        if isinstance(last_action, Mapping) and last_action.get("action") == "reclaim":
            la_reason = str(last_action.get("reason") or "")
            if la_reason.startswith("lease_"):
                if "lease_expired" in la_reason:
                    lease_expired = True
                else:
                    lease_fenced = True
    if not lease_expired and not lease_fenced:
        env_reason = envelope.get("reason_code")
        if isinstance(env_reason, str):
            if "lease_expired" in env_reason:
                lease_expired = True
            elif "lease_fenced" in env_reason:
                lease_fenced = True

    safety_valve_raw = ev.get("safety_valve")
    safety_valve = (
        str(safety_valve_raw).upper()
        if isinstance(safety_valve_raw, str)
        and str(safety_valve_raw).upper() in {"V1", "V2", "V3"}
        else None
    )

    record: dict[str, Any] = {
        "session_id": envelope.get("session_id"),
        "lifecycle": lifecycle,
        "liveness": liveness,
        "suspend_kind": suspend_kind,
        "transport": transport,
        "observer_health": observer_health,
        "coverage_status": coverage_status,
        "independent_death_evidence": bool(death_independent),
        "lease_expired": lease_expired,
        "lease_fenced": lease_fenced,
        "safety_valve": safety_valve,
        "not_death": True,
        "allow_terminate": False,
        "allow_restart": False,
    }

    def _mk(
        action: str,
        reason_code: str,
        *,
        terminal: bool = False,
        resumable: Optional[bool] = None,
        extra: Optional[Mapping[str, Any]] = None,
        exemption_id: Optional[str] = None,
    ) -> Decision:
        ev_out = dict(record)
        if extra:
            ev_out.update(extra)
        return Decision(
            action=action,  # type: ignore[typeddict-item]
            reason_code=reason_code,
            terminal=bool(terminal),
            resumable=resumable,
            evidence=ev_out,
            threshold_version=ths["threshold_version"],
            exemption_id=exemption_id,
        )

    # 1) 已经是终态生命周期：closed≠dead；可续中断给 allow_resume 建议
    if lifecycle == "interrupted":
        tr = envelope.get("terminal_resumable")
        if tr is True:
            return _mk(
                "allow_resume",
                "interrupted_resumable",
                resumable=True,
                extra={"auto_resume": True},
            )
        if tr is False:
            return _mk(
                "no_op",
                "interrupted_non_resumable",
                resumable=False,
                extra={"auto_resume": False},
            )
        return _mk(
            "escalate",
            "interrupted_resumable_unknown",
            resumable=None,
            extra={"auto_resume": None},
        )
    if lifecycle in ("completed", "failed"):
        return _mk(
            "no_op",
            "closed_not_dead",
            extra={
                "closed_cause": envelope.get("closed_cause"),
                "auto_resume": False,
            },
        )

    # 2) 独立死亡证据：唯一允许 terminate/restart 的分支
    if death_independent:
        return _mk(
            "reclaim",
            "independent_death_evidence",
            terminal=True,
            extra={
                "independent_death_evidence": True,
                "not_death": False,
                "death_reason": death_reason or "independent_death",
                "allow_terminate": True,
                "allow_restart": True,
            },
        )

    # 3) lease_expired / lease_fenced 只是 fencing，永不当死亡
    if lease_expired or lease_fenced:
        reason = (
            "lease_expired_fencing_not_death"
            if lease_expired
            else "lease_fenced_fencing_not_death"
        )
        return _mk(
            "fence",
            reason,
            extra={
                "not_death": True,
                "fencing_only": True,
                "auto_resume_recommended": True,
                "allow_terminate": False,
                "allow_restart": False,
            },
        )

    # 4) 合法等待（suspended 有明确外部结束源）不判卡死
    if liveness == "suspended":
        kind = str(suspend_kind or "phase")
        return _mk(
            "wait",
            f"suspended_{kind}_legitimate_wait",
            extra={"legitimate_wait": True},
        )

    # 5) 安全阀阈值候选（阈值全部来自 threshold_version 单点）
    progress_age_ms = _nonneg_int(ev.get("progress_age_ms"))
    if progress_age_ms is None:
        prog_env = envelope.get("progress")
        if isinstance(prog_env, Mapping):
            progress_age_ms = _nonneg_int(prog_env.get("age_ms"))

    wall_ms = _nonneg_int(ev.get("wall_clock_elapsed_ms"))
    if wall_ms is None:
        wall_ms = _nonneg_int(ev.get("wall_elapsed_ms"))
    if wall_ms is None:
        wall_ms = _nonneg_int(ev.get("run_wall_clock_ms"))
    if wall_ms is None:
        wall_s = _number(ev.get("wall_clock_elapsed_s"))
        if wall_s is not None and wall_s >= 0:
            wall_ms = int(round(wall_s * 1000))

    rss_mb = _number(ev.get("rss_mb"))
    avail_mb = _number(ev.get("avail_mb"))

    progress_threshold_ms = int(round(ths["safety_progress_timeout_s"] * 1000))
    wall_threshold_ms = int(round(ths["safety_run_wall_clock_s"] * 1000))

    trigger: Optional[dict[str, Any]] = None
    if liveness == "stalled":
        trigger = {
            "action": "mark_interrupted",
            "reason": "stalled_progress_timeout",
            "resumable": True,
            "wall": "safety_progress",
            "extra": {
                "auto_resume": True,
                "threshold_ms": progress_threshold_ms,
            },
        }
    elif progress_age_ms is not None and progress_age_ms >= progress_threshold_ms:
        trigger = {
            "action": "mark_interrupted",
            "reason": "safety_progress_timeout",
            "resumable": True,
            "wall": "safety_progress",
            "extra": {
                "auto_resume": True,
                "progress_age_ms": progress_age_ms,
                "threshold_ms": progress_threshold_ms,
            },
        }
    elif wall_ms is not None and wall_ms >= wall_threshold_ms:
        trigger = {
            "action": "mark_interrupted",
            "reason": "safety_wall_clock_timeout",
            "resumable": True,
            "wall": "safety_wall_clock",
            "extra": {
                "auto_resume": True,
                "wall_clock_elapsed_ms": wall_ms,
                "threshold_ms": wall_threshold_ms,
            },
        }
    elif (
        rss_mb is not None and rss_mb > float(ths["safety_rss_limit_mb"])
    ) or (
        avail_mb is not None and avail_mb < float(ths["safety_avail_floor_mb"])
    ):
        trigger = {
            "action": "mark_interrupted",
            "reason": "safety_resource_limit_exceeded",
            "resumable": None,
            "wall": "safety_resource",
            "extra": {
                "proposed_terminal_lifecycle": "failed",
                "error_code": "resource",
                "rss_mb": rss_mb,
                "avail_mb": avail_mb,
                "rss_limit_mb": ths["safety_rss_limit_mb"],
                "avail_floor_mb": ths["safety_avail_floor_mb"],
            },
        }

    if trigger is None:
        if safety_valve == "V3":
            return _mk(
                "escalate",
                "resource_metrics_missing",
                extra={
                    "blocked_action": "mark_interrupted",
                    "blocked_reason": "safety_resource_limit_exceeded",
                },
            )
        if transport != "normal":
            return _mk(
                "observe",
                "transport_not_terminal",
                extra={"transport_degraded": True},
            )
        return _mk("observe", "no_action_required")

    # 6) 观察者/覆盖不可靠：禁止以无进展推定死亡/终止，转为 escalate/wait
    if observer_health in {"unknown", "stalled"}:
        return _mk(
            "escalate",
            "observer_unavailable_no_death_judgment",
            extra={
                "blocked_action": trigger["action"],
                "blocked_reason": trigger["reason"],
                "observer_health": observer_health,
            },
        )
    if coverage_status != "complete":
        return _mk(
            "escalate",
            "coverage_incomplete_no_death_judgment",
            extra={
                "blocked_action": trigger["action"],
                "blocked_reason": trigger["reason"],
                "coverage_status": coverage_status,
            },
        )
    if observer_health == "degraded":
        return _mk(
            "wait",
            "observer_degraded_defer",
            extra={
                "blocked_action": trigger["action"],
                "blocked_reason": trigger["reason"],
                "observer_health": observer_health,
            },
        )

    # 7) 豁免：具名/有界/可审计（wall 命中才抑制动作）
    ex_list = list(exemptions) if exemptions is not None else []
    cmd_digest_raw = ev.get("command_digest")
    cmd_digest = cmd_digest_raw if isinstance(cmd_digest_raw, str) else None
    trigger_wall = str(trigger["wall"])
    wall_aliases: tuple[str, ...] = (trigger_wall, "safety", "*", "threshold")
    if trigger_wall == "safety_progress":
        wall_aliases = wall_aliases + ("time_wall", "V1")
    elif trigger_wall == "safety_wall_clock":
        wall_aliases = wall_aliases + ("time_wall", "V2")
    elif trigger_wall == "safety_resource":
        wall_aliases = wall_aliases + ("V3",)
    matched_exemption: Optional[Mapping[str, object]] = None
    for ex in ex_list:
        if not isinstance(ex, Mapping):
            continue
        for candidate_wall in wall_aliases:
            if is_exempt(
                ex,  # type: ignore[arg-type]
                wall=candidate_wall,
                now_ms=now_ms_int,
                command_digest=cmd_digest,
            ):
                matched_exemption = ex
                break
        if matched_exemption is not None:
            break
    if matched_exemption is not None:
        ex_id = str(matched_exemption.get("exemption_id"))
        return _mk(
            "wait",
            "exemption_active",
            extra={
                "blocked_action": trigger["action"],
                "blocked_reason": trigger["reason"],
                "suppressed_action": trigger["action"],
                "suppressed_reason": trigger["reason"],
                "exemption_id": ex_id,
            },
            exemption_id=ex_id,
        )

    extra_out = dict(trigger["extra"])
    extra_out.update(
        {
            "allow_terminate": False,
            "allow_restart": False,
            "not_death": True,
        }
    )
    return _mk(
        trigger["action"],
        trigger["reason"],
        terminal=True,
        resumable=trigger["resumable"],
        extra=extra_out,
    )


def decide(
    envelope: StateEnvelope,
    evidence: Mapping[str, object],
    *,
    now_ms: int,
    exemptions: Sequence[Exemption] = (),
) -> Decision:
    """canonical 策略决策（纯函数）：只按独立证据/阈值给动作，unknown/slow/transport miss 永不判死。"""
    return _decide_impl(
        envelope,
        evidence,
        now_ms=now_ms,
        exemptions=exemptions,
        threshold_version=DEFAULT_THRESHOLD_VERSION,
    )


# ---------------------------------------------------------------- Provider / 传输
def _outcome_of_envelope(
    envelope: Mapping[str, object],
) -> tuple[Optional[str], Optional[str]]:
    if envelope.get("isolation") == "superseded":
        return "superseded", "isolation_superseded"
    lifecycle = envelope.get("lifecycle")
    if lifecycle in TERMINAL_LIFECYCLES:
        cause = envelope.get("closed_cause")
        if cause in DEATH_CAUSES:
            return "dead", str(cause)
        reason = cause if cause is not None else envelope.get("reason_code")
        return "closed", (None if reason is None else str(reason))
    return None, None


class _AnyaForgerProvider:
    """模块17 provider 实现（经 create_provider 构造；公开协议见 AnyAForgerProvider）。"""

    def __init__(self, config: Mapping[str, object]) -> None:
        self._policy_version = DEFAULT_POLICY_VERSION
        self._threshold_version = DEFAULT_THRESHOLD_VERSION
        self._transport_health_view: Optional[Mapping[str, object]] = None
        self._transport_channel: Optional[str] = None
        self._kernel_client: object = None
        self._lock = threading.RLock()
        self._cache: dict[str, StateEnvelope] = {}
        self._last_changed: dict[str, dict[str, Any]] = {}

        pv = config.get("policy_version", DEFAULT_POLICY_VERSION)
        if pv is None:
            pv = DEFAULT_POLICY_VERSION
        if not isinstance(pv, str) or pv != DEFAULT_POLICY_VERSION:
            raise ProviderConfigError(f"unsupported policy_version: {pv!r}")
        self._policy_version = pv

        tv = config.get("threshold_version", DEFAULT_THRESHOLD_VERSION)
        if tv is None:
            tv = DEFAULT_THRESHOLD_VERSION
        if not isinstance(tv, str):
            raise ProviderConfigError(f"threshold_version must be str: {tv!r}")
        get_thresholds(tv)
        self._threshold_version = tv

        view = config.get("transport_health_view")
        if view is not None and not isinstance(view, Mapping):
            raise ProviderConfigError("transport_health_view must be a mapping or None")
        if isinstance(view, Mapping):
            self._transport_health_view = dict(view)

        channel = config.get("transport_channel")
        if channel is not None:
            if not isinstance(channel, str):
                raise ProviderConfigError("transport_channel must be str or None")
            self._transport_channel = _channel_id(channel)

        kc = config.get("kernel_client")
        if kc is not None:
            has_fetch = callable(getattr(kc, "fetch_child_frame", None)) or callable(
                getattr(kc, "fetch_session_state", None)
            )
            if not has_fetch:
                raise ProviderConfigError(
                    "kernel_client must implement fetch_child_frame or fetch_session_state"
                )
            self._kernel_client = kc

    def policy_version(self) -> str:
        return self._policy_version

    def threshold_version(self) -> str:
        return self._threshold_version

    def thresholds(self) -> ThresholdSet:
        return get_thresholds(self._threshold_version)

    def build_envelope(
        self,
        frame: Mapping[str, object],
        *,
        state_rev: int = 0,
        transport_health_view: Optional[Mapping[str, object]] = None,
        transport_channel: Optional[str] = None,
    ) -> StateEnvelope:
        view = (
            transport_health_view
            if transport_health_view is not None
            else self._transport_health_view
        )
        channel = (
            transport_channel
            if transport_channel is not None
            else self._transport_channel
        )
        return build_envelope(
            frame,
            state_rev=state_rev,
            transport_health_view=view,
            transport_channel=channel,
        )

    def axes_payload(self, envelope: StateEnvelope) -> dict[str, object]:
        return canonical_axes(envelope)

    def decide(
        self,
        *,
        envelope: StateEnvelope,
        evidence: Mapping[str, object],
        now_ms: int,
        exemptions: Sequence[Exemption] = (),
    ) -> Decision:
        return _decide_impl(
            envelope,
            evidence,
            now_ms=now_ms,
            exemptions=exemptions,
            threshold_version=self._threshold_version,
        )

    def is_exempt(
        self,
        exemption: Exemption,
        *,
        wall: str,
        now_ms: int,
        command_digest: Optional[str] = None,
    ) -> bool:
        return is_exempt(
            exemption,
            wall=wall,
            now_ms=now_ms,
            command_digest=command_digest,
        )

    def map_transport_health(
        self,
        view: Optional[Mapping[str, object]],
        *,
        channel_id: Optional[str] = None,
    ) -> TransportHealthAxis:
        return map_transport_health(view, channel_id=channel_id)

    def _call_port(self, session_id: str) -> Mapping[str, object]:
        port = self._kernel_client
        if port is None:
            raise TransportUnavailable(
                "transport_port_not_configured", session_id=session_id
            )
        fetch_fn = getattr(port, "fetch_child_frame", None)
        if not callable(fetch_fn):
            fetch_fn = getattr(port, "fetch_session_state", None)
        if not callable(fetch_fn):
            raise TransportUnavailable(
                "transport_port_not_configured",
                session_id=session_id,
                detail="port exposes neither fetch_child_frame nor fetch_session_state",
            )
        try:
            frame = fetch_fn(session_id)
        except TransportUnavailable:
            raise
        except StaleGenerationError:
            raise
        except Exception as exc:  # noqa: BLE001 - 端口故障结构化，不外泄
            raise TransportUnavailable(
                "transport_fetch_failed",
                session_id=session_id,
                detail=f"{type(exc).__name__}: {exc}",
            ) from exc
        if not isinstance(frame, Mapping):
            raise TransportUnavailable(
                "transport_invalid_frame",
                session_id=session_id,
                detail="port returned non-mapping frame",
            )
        return frame

    def get_child_state(self, session_id: str) -> StateEnvelope:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ProviderConfigError("session_id must be a non-empty str")
        with self._lock:
            frame = self._call_port(session_id)
            try:
                candidate = self.build_envelope(frame)
            except ShadowNotAvailable as exc:
                raise TransportUnavailable(
                    "transport_invalid_frame",
                    session_id=session_id,
                    detail=str(exc),
                ) from exc
            cached = self._cache.get(session_id)
            if cached is not None:
                if int(candidate["generation"]) < int(cached["generation"]):
                    raise StaleGenerationError(
                        session_id=session_id,
                        current_generation=int(cached["generation"]),
                        delta_generation=int(candidate["generation"]),
                    )
                changed = [
                    key
                    for key in _DELTA_TRACKED_FIELDS
                    if cached.get(key) != candidate.get(key)
                ]
                if changed:
                    rev = int(cached["state_rev"]) + 1
                    new_env = StateEnvelope(**copy.deepcopy(dict(candidate)))
                    new_env["state_rev"] = rev
                    self._cache[session_id] = new_env
                    self._last_changed[session_id] = {
                        "rev": rev,
                        "prev_rev": int(cached["state_rev"]),
                        "changed": changed,
                    }
                    return new_env
                return cached
            new_env = StateEnvelope(**copy.deepcopy(dict(candidate)))
            new_env["state_rev"] = 1
            self._cache[session_id] = new_env
            self._last_changed[session_id] = {
                "rev": 1,
                "prev_rev": 0,
                "changed": list(_DELTA_TRACKED_FIELDS),
            }
            return new_env

    def subscribe_child_state(self, session_id: str, since_rev: int) -> StateDelta:
        if isinstance(since_rev, bool) or not isinstance(since_rev, int) or since_rev < 0:
            raise ProviderConfigError("since_rev must be an int >= 0")
        env = self.get_child_state(session_id)
        with self._lock:
            cur_rev = int(env["state_rev"])
            if since_rev >= cur_rev:
                changed: list[str] = []
            else:
                info = self._last_changed.get(session_id)
                if info and int(info["rev"]) == cur_rev:
                    if since_rev >= int(info["prev_rev"]):
                        changed = list(info["changed"])
                    else:
                        changed = list(_DELTA_TRACKED_FIELDS)
                else:
                    changed = list(_DELTA_TRACKED_FIELDS)
            return StateDelta(
                session_id=session_id,
                state_rev=cur_rev,
                since_rev=since_rev,
                changed=changed,
                envelope=env,
            )

    def await_child_outcome(self, session_id: str, timeout_ms: int) -> ChildOutcome:
        if isinstance(timeout_ms, bool) or not isinstance(timeout_ms, int) or timeout_ms < 0:
            raise ProviderConfigError("timeout_ms must be an int >= 0")
        if self._kernel_client is None:
            raise TransportUnavailable(
                "transport_port_not_configured", session_id=session_id
            )
        with self._lock:
            last_env: Optional[StateEnvelope] = self._cache.get(session_id)
        deadline = time.monotonic() + timeout_ms / 1000.0
        last_err: Optional[Exception] = None
        polls = 0
        max_polls = 10000
        while True:
            polls += 1
            try:
                env = self.get_child_state(session_id)
                last_env = env
                last_err = None
                outcome, reason = _outcome_of_envelope(env)
                if outcome is not None:
                    return ChildOutcome(
                        outcome=outcome,  # type: ignore[typeddict-item]
                        envelope=env,
                        reason_code=reason,
                    )
            except StaleGenerationError as exc:
                last_err = exc
            except TransportUnavailable as exc:
                last_err = exc
            now = time.monotonic()
            if now >= deadline or polls >= max_polls:
                break
            remaining = deadline - now
            time.sleep(min(0.02, max(0.0, remaining)))
        if last_env is not None:
            return ChildOutcome(
                outcome="unknown", envelope=last_env, reason_code="await_timeout"
            )
        if last_err is not None:
            raise last_err
        raise TransportUnavailable(
            "await_no_envelope_available", session_id=session_id
        )


def create_provider(config: ProviderConfig) -> AnyAForgerProvider:
    """按配置构造模块17 provider（公开工厂；适配层唯一构造入口）。"""
    if config is None:
        normalized: Mapping[str, object] = {}
    elif isinstance(config, Mapping):
        normalized = config
    else:
        raise ProviderConfigError("config must be a mapping")
    return _AnyaForgerProvider(normalized)


def _provider_call(provider: object, method: str) -> Any:
    fn = getattr(provider, method, None)
    if not callable(fn):
        raise ProviderConfigError(f"provider must expose callable {method}()")
    return fn


def get_child_state(provider: AnyAForgerProvider, session_id: str) -> StateEnvelope:
    """经注入 provider 读取子会话当前完整信封。"""
    fn = _provider_call(provider, "get_child_state")
    return fn(session_id)


def subscribe_child_state(
    provider: AnyAForgerProvider, session_id: str, since_rev: int
) -> StateDelta:
    """经注入 provider 订阅子会话增量；旧代 delta 拒收，无更新不伪造变化。"""
    fn = _provider_call(provider, "subscribe_child_state")
    return fn(session_id, since_rev)


def await_child_outcome(
    provider: AnyAForgerProvider, session_id: str, timeout_ms: int
) -> ChildOutcome:
    """经注入 provider 有界等待子代终局；超时 = unknown + 最后完整信封。"""
    fn = _provider_call(provider, "await_child_outcome")
    return fn(session_id, timeout_ms)


__all__ = [
    "__version__",
    "Lifecycle",
    "Liveness",
    "SuspendKind",
    "TransportHealth",
    "Isolation",
    "ObserverHealth",
    "CoverageStatus",
    "ChildOutcomeKind",
    "LastActionKind",
    "DecisionAction",
    "LIFECYCLES",
    "LIVENESS_STATES",
    "SUSPEND_KINDS",
    "TRANSPORT_STATES",
    "ISOLATIONS",
    "OBSERVER_HEALTH_STATES",
    "COVERAGE_STATUSES",
    "LAST_ACTION_KINDS",
    "TERMINAL_LIFECYCLES",
    "DEATH_CAUSES",
    "ShadowNotAvailable",
    "ProviderConfigError",
    "TransportUnavailable",
    "StaleGenerationError",
    "ObserverRecord",
    "CoverageRecord",
    "ProgressRecord",
    "LastActionRecord",
    "TransportHealthAxis",
    "StateEnvelope",
    "StateDelta",
    "ChildOutcome",
    "Decision",
    "Exemption",
    "ThresholdSet",
    "PaceContract",
    "ProviderConfig",
    "KernelClientPort",
    "AnyAForgerProvider",
    "DEFAULT_POLICY_VERSION",
    "DEFAULT_THRESHOLD_VERSION",
    "THRESHOLD_VERSION",
    "PACE_CONTRACT_VERSION",
    "get_thresholds",
    "get_policy_thresholds",
    "get_pace_contract",
    "map_transport_health",
    "transport_health_from_view",
    "build_envelope",
    "from_frame",
    "canonical_axes",
    "is_stale_delta",
    "to_legacy_shadow_projection",
    "is_exempt",
    "decide",
    "create_provider",
    "get_child_state",
    "subscribe_child_state",
    "await_child_outcome",
]
