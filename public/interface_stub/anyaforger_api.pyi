# 模块17 anyaforger-system —— 公开接口契约（public interface stub）
# @version 1.0.0
#
# 定位：模块17 = 会话/run canonical 状态语义 + 防呆策略/决策/豁免/阈值/传输端口的统一承接层。
# 消费者：核（session/execution.py、builtin_tools.py）、模块0（u0_kernel_adapter.py、
# u0_http_bridge.py、comm_health.py）、桥/父接口；经本公开契约 + provider 注入消费，
# 不允许 import 模块17 私有实现。
#
# 唯一真相源：
# - public/schema/module17/state_envelope.schema.json 1.0.0（本 stub 类型与该 schema 逐字段对齐）
# - public/schema/session/session_lifecycle.schema.json 2.0.0（canonical 四轴枚举）
# - public/schema/terminal/session_state_view.schema.json 1.4.0（axes optional 字段）
#
# 承重不变量：
# - unknown≠dead / slow≠dead / transport-never-terminal / closed≠dead
# - dead 只来自独立死亡证据（进程退出/独立终态）；lease_expired 只是 fencing
# - terminal_resumable 三态：仅 interrupted 有意义；true=可续 / false=用户显式 stop /
#   null=不可判定或 legacy 未回填（不得臆测）
# - 读路径只观察：不产生 reclaim/终态副作用；维护/回收走显式决策入口
#
# 1.0.0 首发（2026-12-15；模块17 全面接线 P0 提案，经 s0601/Geass 落盘）。

from typing import Any, Literal, Mapping, Optional, Protocol, Sequence, TypedDict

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


class ShadowNotAvailable(RuntimeError):
    """输入帧缺 canonical axes 事实（不可判定，不得伪造）。"""


class ProviderConfigError(ValueError):
    """provider 配置非法。"""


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
    """A 轴传输健康记录（comm_health.transport_health_view 映射；不可观测只映射 abnormal）。"""

    channel_id: str
    state: TransportHealth
    reason: Optional[str]
    channels: dict[str, TransportHealth]


class StateEnvelope(TypedDict):
    """canonical 状态信封（与 state_envelope.schema.json 1.0.0 逐字段对齐）。"""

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
    """策略层纯决策输出；执行器只按本结果处置，不自造判死。"""

    action: DecisionAction
    reason_code: str
    terminal: bool
    resumable: Optional[bool]
    evidence: dict[str, Any]
    threshold_version: str
    exemption_id: Optional[str]


class Exemption(TypedDict, total=False):
    """豁免登记项（时间墙/阈值/起搏豁免；具名、可过期、可审计）。"""

    exemption_id: str
    wall: str
    reason: str
    granted_by: str
    expires_at_ms: Optional[int]
    command_digest: Optional[str]


class ThresholdSet(TypedDict):
    """阈值单点（threshold_version 单源；执行器与守护只读消费）。"""

    threshold_version: str
    lease_ttl_ms: int
    lease_defer_max_s: float
    safety_progress_timeout_s: float
    safety_run_wall_clock_s: float
    safety_rss_limit_mb: int
    safety_avail_floor_mb: int
    safety_check_interval_s: float
    comm_sample_ttl_ms: int


class ProviderConfig(TypedDict, total=False):
    """create_provider 配置（可选键；实现按缺省策略归一）。"""

    policy_version: str
    threshold_version: str
    transport_health_view: Optional[Mapping[str, object]]
    transport_channel: Optional[str]
    kernel_client: object


class KernelClientPort(Protocol):
    """传输端口（由调用方注入；模块17 不反向 import 核/模块0 实现）。"""

    def fetch_session_state(self, session_id: str) -> Mapping[str, object]: ...

    def fetch_child_frame(self, session_id: str) -> Mapping[str, object]: ...


class AnyAForgerProvider(Protocol):
    """模块17 公开 provider 协议（适配层经 create_provider(config) 构造并注入）。"""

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


def create_provider(config: ProviderConfig) -> AnyAForgerProvider:
    """按配置构造模块17 provider（公开工厂；适配层唯一构造入口）。"""
    ...


def build_envelope(
    frame: Mapping[str, object],
    *,
    state_rev: int = 0,
    transport_health_view: Optional[Mapping[str, object]] = None,
    transport_channel: Optional[str] = None,
) -> StateEnvelope:
    """把核 `/state` 帧映射为 canonical StateEnvelope（纯派生，无副作用）。"""
    ...


def canonical_axes(envelope: StateEnvelope) -> dict[str, object]:
    """提取 public/schema/terminal/session_state_view.schema.json 1.4.0 `axes` 载荷。"""
    ...


def decide(
    envelope: StateEnvelope,
    evidence: Mapping[str, object],
    *,
    now_ms: int,
    exemptions: Sequence[Exemption] = (),
) -> Decision:
    """canonical 策略决策：只按独立证据/阈值给动作，unknown/slow/transport miss 永不判死。"""
    ...


def is_exempt(
    exemption: Exemption,
    *,
    wall: str,
    now_ms: int,
    command_digest: Optional[str] = None,
) -> bool:
    """豁免判定（wall/有效期/命令指纹一致；过期或不符即不豁免）。"""
    ...


def get_thresholds(threshold_version: Optional[str] = None) -> ThresholdSet:
    """读取阈值单点（未指定版本取默认；未知版本抛 ProviderConfigError）。"""
    ...


def map_transport_health(
    view: Optional[Mapping[str, object]],
    *,
    channel_id: Optional[str] = None,
) -> TransportHealthAxis:
    """comm_health 视图 → A 轴记录（非法/缺失 → abnormal，绝不 disconnected_confirmed）。"""
    ...


def get_child_state(provider: AnyAForgerProvider, session_id: str) -> StateEnvelope:
    """经注入 provider 读取子会话当前完整信封。"""
    ...


def subscribe_child_state(
    provider: AnyAForgerProvider, session_id: str, since_rev: int
) -> StateDelta:
    """经注入 provider 订阅子会话增量；旧代 delta 拒收，无更新不伪造变化。"""
    ...


def await_child_outcome(
    provider: AnyAForgerProvider, session_id: str, timeout_ms: int
) -> ChildOutcome:
    """经注入 provider 有界等待子代终局；超时 = unknown + 最后完整信封。"""
    ...
