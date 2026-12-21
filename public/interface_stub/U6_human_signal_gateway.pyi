# U6 人机信号网关——接口存根
# @version 2.2.0
# 治理输出的唯一出口：结构化 EC-6/EC-7 信号 + 四类 UI 信号（S4.5 统一人机信号网关）。
# 契约来源：S2 冻结 1.0.0（六稿 §4.2 U6）→ S4.5 T1 契约升级 2.0.0
# （2026-09-01 人类批准冻结；设计定稿与迁移面见
#   .trae/documents/20260901_模块6_U6契约升级设计与迁移面勘察.md）。
#
# 2.2.0 变更（s0601 MINOR，2026-10-01 f14 支线 SB0① 契约冻结，人类 H3′ 授权）：
# - 变更内容：UiSignal 增四轴身份字段 origin / role / authority / depth（信号精确寻址）。
# - 变更原因：现状渲染层硬编码 parent_session_id: null（设计 §6「人机信号寻址」）——信号
#   缺四轴身份无法精确寻址到发起层；须携带四轴身份（对齐设计 §六「人机信号寻址」与 §7.2）。
# - 版本判定依据（rules-3 §六）：新增字段属 add-only ⇒ MINOR（2.1.0 -> 2.2.0）；
#   既有字段类型与语义不变。
# - 影响范围：MINOR（add-only）。字段对齐关系：与 public/schema/subagent/
#   subagent_signal.schema.json 的 SignalEnvelope 字段对齐——SignalEnvelope.originatorSessionId
#   ↔ UiSignal.session_id（发起会话寻址键）、SignalEnvelope.routeTrace ↔ 本存根四轴身份
#   （origin/role/authority/depth）展开的途经层身份；SignalEnvelope.signalType ↔ UiSignal.signal_type。
#   变更档：.trae/documents/20261001_模块0_子会话契约冻结.md。
#
# 2.1.0 变更（s0601 MINOR，2026-09-29 人类 D12 裁决 E22 落地）：
# - 治理上交信封 submission_type 枚举扩展第四值 advisory（咨询型：悬空=仅裁决留痕
#   并回传主线程；绑定单值=批准后直拉该治理族），见 governance_submission.schema.json
#   2.1.0（权威载体）；U6 网关接口面零变化——advisory 上交仍经 question_card
#   source=governance_submission 分形投递（submission_id 非空），
#   SubmissionQuestion 超集字段（submission_type/bind_agent）按 2.0.0 超集语义透传。
#
# 2.0.0 变更（s0601 MAJOR，GN-004 两轮审查 + 人类批准）：
# - 新增 SignalType 四类枚举（question_card / awaiting_human / notification / governance_status）
#   与 UiSignal 结构化信号单元（signal_id 幂等键 + session_id 寻址键）；
# - 新增 publish / resolve / set_delivery 接口；
# - Ec7Question 新增寻址字段（question_id / session_id 必填；submission_id 条件必填——
#   governance_submission 场景非空、permission_ask 场景 None，键路由见下方三键映射）；
# - ask_user 语义升级为真阻塞（阻塞等待 resolve 唤醒；超时退化 deferred，
#   对齐 SUBMISSION_PENDING_TIMEOUT 结构化超时）；
# - notify 签名兼容扩展（可选 session_id=None：缺省行为=1.0.0 仅落账，无键不投 UI）；
# - SSE 投递信封帧类型：u6_signal.v2.published（data=UiSignal JSON）。
#
# 三键映射（回传路由）：question_id（U6 ask_user/publish 入口生成，uuid4，唯一回传主键/
# 唤醒键，调用方不负责生成）↔ submission_id（治理上交账本结算寻址）↔ request_id（per_ 前缀，
# 核 permission 回传寻址）。渲染卡与决策回传永远同键（question_id），不存在半迁移断链形态。

from typing import Callable, Literal, Optional, TypedDict

SignalLevel = Literal["L1", "L2", "L3"]

SignalType = Literal[
    "question_card",      # 请示卡：阻塞式结构化裁决（期待 resolve 回执）
    "awaiting_human",     # 等待人类状态变迁（enter/clear）
    "notification",       # 通知（L2 级，角标/横幅，无需回执）
    "governance_status",  # 治理状态变迁（状态面板数据源）
]


class Ec7Option(TypedDict):
    """EC-7 请示的结构化选项（对齐 stage_seam_contract.schema.json 的 EC-7 选项格式）。"""

    label: str
    impact: str
    risk: str


class Ec7Question(TypedDict):
    """EC-7 结构化选择题（禁止抛回开放填空题，须 2-4 个选项）。

    2.0.0 新增寻址字段：question_id / session_id 必填；submission_id 条件必填
    （governance_submission 场景非空；permission_ask 场景 None——寻址由
    question_card payload 级 request_id 承载）。
    """

    options: list[Ec7Option]
    context_summary: str
    deadline_if_any: Optional[str]
    question_id: str
    session_id: str
    submission_id: Optional[str]


class UiSignal(TypedDict):
    """U6 结构化 UI 信号（唯一人机信号网关的投递单元；SSE 信封 u6_signal.v2.published）。

    payload 按 signal_type 分形（TS 侧 discriminated union 对齐）：
    - question_card：source="governance_submission" → {source, question}
      （question.submission_id 非空）；source="permission_ask" →
      {source, request_id, question}（request_id=per_ 前缀核请求 id；
      question.submission_id=None）
    - awaiting_human → {state: "enter"|"clear", submission_id: str, reason: str}
    - notification → {content: str}
    - governance_status → {status: str, detail: str}

    2.2.0 新增四轴身份字段（信号精确寻址）：origin / role / authority / depth。四轴语义
    对齐 public/schema/subagent/subagent_spec.schema.json；取值域以 public/config_template/
    subagent_role_registry.schema.json 为唯一真相源，非法值 fail-loud。depth 为派生字段
    （由宿主按 parentId 链注入），深度 ≥1 表示信号来自子会话层级，修正现状硬编码
    parent_session_id: null 的寻址缺陷（设计 §六「人机信号寻址」）。
    """

    signal_id: str
    signal_type: SignalType
    level: SignalLevel
    session_id: str
    parent_session_id: Optional[str]
    origin: str
    role: str
    authority: str
    depth: int
    payload: dict
    created_at: str


class UserDecision:
    """人类裁决结果。"""

    decision: str
    selected_option: Optional[str]
    comment: Optional[str]


class SignalDeliveryError(Exception):
    """信号投递失败（通道不可达/渲染失败）。question_card 投递失败必须上浮（fail-closed）。"""


class SignalFormatError(Exception):
    """信号格式不合法（如 Ec7Question 选项数超出 2-4 或 L3 降级为 L1）。"""


def set_ledger(ledger: object) -> None:
    """注入 U1 治理事件日志（鸭子类型 append(event) -> None）。保留 1.0.0 语义。

    Raises:
        ValueError: 注入对象缺少可调用的 append 方法。
    """
    ...


def set_delivery(deliver: Callable[[dict], None]) -> None:
    """注入 UI 投递通道（鸭子类型 deliver(signal_dict) -> None；run_bridge 注入 SSE bus 包装）。

    Raises:
        ValueError: 注入对象不可调用。
    """
    ...


def publish(signal: UiSignal) -> None:
    """发布结构化 UI 信号（格式校验 + U1 落账 + 投递；非阻塞发布，入队即返）。

    错误分级（失败关闭分级）：question_card 投递失败抛 SignalDeliveryError（fail-closed，
    丢失裁决卡=agent 永久悬挂）；awaiting_human 投递失败至少重试一次后降级 warn 落账；
    notification / governance_status 投递失败降级 warn 落账（仍落 U1）。

    Raises:
        SignalFormatError: 信号结构/枚举/source 分形字段不合法（含 submission_id 条件必填校验）。
        SignalDeliveryError: question_card 投递失败。
    """
    ...


def notify(level: SignalLevel, content: str, session_id: Optional[str] = None) -> None:
    """发出 EC-6 层信号（L1 静默记录 / L2 判断题）。

    2.0.0 兼容扩展：session_id 提供且 level∈{L2,L3} 时构造 notification 信号经投递通道
    呈现 UI；session_id=None 时行为=1.0.0（仅落账 + debug 日志，无键不投 UI——永不产生
    缺键信号）。完整结构化形态（含类型化载荷）由 publish() 承载。

    Raises:
        SignalFormatError: 层级不合法或内容为空。
    """
    ...


def ask_user(question: Ec7Question) -> UserDecision:
    """发出 EC-7 选择题（[V] 双重闸门的人类裁决入口）并阻塞等待裁决。

    2.0.0 真阻塞：publish(question_card) → 阻塞等待 resolve(question_id) 唤醒。
    线程约束：仅允许在请求处理线程（如 governance_submit wait=true）中调用，严禁在
    SSE 事件泵/转发线程同步调用。超时（deadline_if_any 优先，默认 300s）返回
    UserDecision(decision="deferred", comment="SUBMISSION_PENDING_TIMEOUT")，不抛裸异常。

    Raises:
        SignalFormatError: 选项数/结构/寻址字段不合法。
        SignalDeliveryError: question_card 投递失败（fail-closed 上浮）。
    """
    ...


def resolve(question_id: str, decision: UserDecision) -> bool:
    """投递人类裁决回执，唤醒阻塞中的 ask_user（决策回传链路终点之一）。

    幂等：question_id 无匹配或重复 resolve 返回 False（warn 落账），不抛异常。
    三键路由：governance_submission 场景由桥接 reply 端点调用；permission_ask 场景由
    ask_ 分支转发后调用——渲染卡与回传永远同键（question_id）。
    """
    ...
