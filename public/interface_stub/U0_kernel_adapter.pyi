# U0 核适配层——接口存根
# @version 2.1.0
# 唯一碰核的 Unit：封装一切对 OpenCode 核（`opencode serve` HTTP API）的调用，把核重构风险收敛到一处。
# 契约来源：六稿 §4.2 U0 / S0引导文档 §步2.2 / S0 spec「接口契约冻结」Requirement「接口契约冻结」。
#
# ⚠️ 本存根签名面向 `opencode serve` HTTP API 的源码真实路径（源码锚点：opencode/packages/opencode/src/server/routes/instance/httpapi/）。
#    opencode CLI 终端 spawn（subprocess / spawn('opencode') / CLI 终端）为已知歧路，禁止以 CLI 替代本接口。
#
# 端点核实（2026-08-15 迁移：旧 /api/session/... protocol SDK 不扫描 custom tool；
# 新 /session/... experimental HttpApi 经 SessionTools.resolve → registry.tools() 扫描 tool/*.ts）：
#   POST /session                              -> groups/session.ts   (session.create；CreateInput 无 id；裸 Session.Info)
#   POST /session/:sessionID/prompt_async      -> promptAsync（PromptPayload {parts:[{type:"text",text}]}；成功 204）
#   POST /permission/:requestID/reply          -> groups/permission.ts (permission.reply，带 message；成功 Boolean；URL 无 sessionID)
#   POST /question/:requestID/reply            -> groups/question.ts   (question.reply，{answers:[[decision]]}；成功 Boolean；URL 无 sessionID)
#   POST /session/:sessionID/abort             -> session.abort（成功 Boolean）
#   GET  /session/:sessionID/message           -> session.messages（直接数组 Array({info, parts})）
#   GET  /session/:sessionID                   -> session.get（会话复用探测，404=不存在）
#   GET  /event                                -> groups/event.ts      (event SSE；{id, type, properties}；10s heartbeat)
#   GET  /config                               -> groups/config.ts     (get；ConfigV1.Info.model "provider/model" 兼容)
#
# 事件归一：{id, type, properties} -> {id, type, data: properties}；server.heartbeat 过滤不产出。
# 消息投影归一：Array({info, parts}) -> [{id, type, content, time, model}]，最新在前（倒序）。
#
# 2.0.0 变更（s0601 MAJOR，2026-10-01 f14 支线 SB0① 契约冻结，人类 H3′ 授权）：
# - 变更内容：新增 SubagentSpec（四轴身份 id/parentId/depth/origin/role/authority/meta，
#   字段逐字对齐 public/schema/subagent/subagent_spec.schema.json 1.0.0）；AgentConfig 增
#   role/authority 两可选字段；spawn_subagent 签名 AgentConfig -> SubagentSpec；send_prompt
#   补齐 agent 可选参数；AgentHandle.status 由 Literal["running","idle","error"] 改为唯一
#   状态机 9 值（requested/spawning/running/blocked/settling/succeeded/failed/cancelled/
#   unknown，对齐 public/schema/subagent/subagent_state.schema.json 1.0.0）。
# - 变更原因：收敛现状 ≥11 套状态枚举与 7 类「是否运行中」判定源（AgentHandle.status 为其一）；
#   修复 send_prompt 现状契约漂移（设计 §7.2）；四轴语义模型需唯一真相源。
# - 版本判定依据（rules-3 §六）：AgentHandle.status 类型变更 + spawn_subagent 参数类型变更
#   均属「类型变更」⇒ MAJOR（1.1.0 -> 2.0.0）。
# - 影响范围：MAJOR，所有依赖方须适配（U5' / U6 存根同批对齐；运行期记录引用状态机契约）。
#   变更档：.trae/documents/20261001_模块0_子会话契约冻结.md。
#
# 2.1.0 变更（s0601，F701-a TX 终止事务契约族 1.0.0）：
# - 新增终止事务类型与 4 个函数（request_termination / fetch_session_state / fetch_terminal /
#   replay_session_events）与 TerminationError；既有符号签名不变。
# - on_missing 仅 fail_closed（D2）；causation_id/correlation_id 键必须存在、值可为 null（E-9）。

from typing import AsyncIterator, Literal, Optional, TypedDict


class Event(TypedDict, total=False):
    """opencode 核事件（`GET /api/event` SSE 载荷）。完整字段以 opencode 源码为准。"""

    type: str
    sessionID: str
    requestID: str


class Session(TypedDict, total=False):
    """opencode 会话对象（`POST /api/session` 返回）。完整字段以 opencode 源码为准。"""

    id: str
    agent: str
    model: str


class KernelMessage(TypedDict, total=False):
    """opencode 会话历史消息条目（`GET /api/session/:sessionID/message` 投影载荷）。

    字段子集对齐 opencode 消息投影端点（id/type/content/time/model）与 TS
    fetchKernelSessionMessages 消费形态（record.id/type/content/time.created/model.id）。
    完整字段以 opencode 源码为准。
    """

    id: str
    type: str
    content: list[dict]
    time: dict
    model: dict


class PermissionRule(TypedDict):
    """permission 三元组规则（对齐核 permission 模型：{agent, action, resource, effect}）。"""

    agent: str
    action: str
    resource: str
    effect: Literal["allow", "ask", "deny"]


class AgentConfig(TypedDict, total=False):
    """治理 agent 配置（对齐核 CreateInput，支持 parentID 子会话归属）。

    2.0.0：新增 role / authority 两可选字段——决定默认 permission 档（查
    public/config_template/subagent_role_registry.schema.json 的 defaultAuthority）；
    具体工具权限仍归内核 permission（PermissionRule），本处仅提供默认档位来源。
    身份承载自 2.0.0 起移交 SubagentSpec，本类型退为内核参数载体。
    """

    id: str
    permissions: list[PermissionRule]
    tools: list[str]
    model: str
    parentID: str
    role: Optional[str]
    authority: Optional[str]


class SubagentSpec(TypedDict):
    """子会话身份规格（f14 四轴语义模型；字段逐字对齐
    public/schema/subagent/subagent_spec.schema.json 1.0.0，四轴均必填）。

    - origin（谁派生）/ role（干什么）/ authority（权限位势）三轴取值域以
      public/config_template/subagent_role_registry.schema.json 为唯一真相源，
      非法值 fail-loud（禁止缺省兜底/静默冒充）；
    - depth 为派生字段（由宿主按 parentId 链注入，agent 侧零填写）；
    - meta 为派生字段（{displayName, visualMark}，由 role×authority 查表得出）。
    """

    id: str
    parentId: Optional[str]
    depth: int
    origin: str
    role: str
    authority: str
    meta: dict


class AgentHandle:
    """subagent 拉起后的运行时句柄。"""

    agent_id: str
    session_id: str
    status: Literal[
        "requested",
        "spawning",
        "running",
        "blocked",
        "settling",
        "succeeded",
        "failed",
        "cancelled",
        "unknown",
    ]


class KernelConnectionError(Exception):
    """与 `opencode serve` 的连接建立/保持失败（含断连重连失败）。"""


class KernelTimeoutError(Exception):
    """调用核 HTTP API 超时。"""


class EventStreamHandle:
    """核 SSE 订阅句柄：connect_event_stream 建立（response 已含核 200 响应头 = 订阅就绪）。

    就绪屏障语义：调用方必须先完成 connect_event_stream 再让对端发送 prompt，
    否则核事件会在订阅建立前产生并丢失（SSE 实时流不重放）。
    """

    async def aiter(self) -> AsyncIterator[Event]:
        """迭代核事件（轻量 SSE 帧解析，与 subscribe_events 同构）。"""
        ...

    async def aclose(self) -> None:
        """关闭底层连接（幂等安全）。"""
        ...


async def prewarm() -> None:
    """预热共享 HTTP client（性能辅助，非契约功能）。

    Windows 下 httpx.AsyncClient 构造约 1.85s，首个请求承担冷启动。桥接启动时
    调用本函数提前构造并缓存，让用户首次请求无冷启动延迟。
    """
    ...


async def get_default_model() -> Optional[dict]:
    """读取核默认 model（/config 的 model 字段），解析为 Model.Ref {id, providerID}。

    subagent 会话（如 Homura）创建时不应用 agent 配置的字符串 model、不继承主会话
    默认——须显式传 Model.Ref。本函数从核配置读取当前默认模型，跟随用户配置。

    Returns:
        {"id": "<model>", "providerID": "<provider>"}；读取失败/格式非法返回 None。
    """
    ...


async def connect_event_stream() -> EventStreamHandle:
    """建立核 SSE 订阅连接并等待响应头（= 核订阅就绪）。

    对应 HTTP 路径：GET /event（源码锚点：groups/event.ts，experimental HttpApi）
    Raises:
        KernelConnectionError: 核不可达或连接失败。
        KernelTimeoutError: 连接或首帧超时（不重连）。
    """
    ...


class PermissionReplyError(Exception):
    """permission 裁决 reply 投递失败。"""


class QuestionReplyError(Exception):
    """question reply 投递失败。"""


class SubagentSpawnError(Exception):
    """经核 Task 机制拉起 subagent 失败。"""


async def subscribe_events() -> AsyncIterator[Event]:
    """订阅核事件流（SSE）。

    对应 HTTP 路径：GET /event（源码锚点：groups/event.ts，experimental HttpApi）
    Raises:
        KernelConnectionError: SSE 连接建立或断连重连失败。
        KernelTimeoutError: 连接或首帧超时。
    """
    ...


async def create_session(
    session_id: Optional[str] = None,
    agent: Optional[str] = None,
    model: Optional[dict] = None,
) -> Session:
    """创建会话。

    对应 HTTP 路径：POST /session（源码锚点：groups/session.ts，CreateInput 无 id 字段，
    payload: {agent?, model?, ...}；成功返回裸 Session.Info）。
    会话复用语义：session_id 非空 -> 先 GET /session/:id 探测（200 复用；404 新建）。
    model 对齐核 Model.Ref 结构：{"id": "<modelId>", "providerID": "<providerId>", "variant"?: ...}。
    Raises:
        KernelConnectionError: 核不可达。
        KernelTimeoutError: 请求超时。
    """
    ...


async def send_prompt(session_id: str, prompt: str, agent: Optional[str] = None) -> Session:
    """向会话下发 prompt。

    对应 HTTP 路径：POST /session/:sessionID/prompt_async（源码锚点：groups/session.ts
    promptAsync；payload PromptPayload {parts:[{type:"text",text}]}；成功 204）
    2.0.0：补齐 agent 可选参数（现状契约漂移修复，对齐设计 §7.2）——非空时按核 agent 名
    归属下发；缺省 None 时行为与 1.x 一致（不指定 agent）。
    Raises:
        KernelConnectionError: 核不可达。
        KernelTimeoutError: 请求超时。
    """
    ...


async def reply_permission(session_id: str, request_id: str, decision: str, message: Optional[str] = None) -> None:
    """对核的 permission 请求作出裁决（控制面主权所在）。

    对应 HTTP 路径：POST /permission/:requestID/reply（源码锚点：groups/permission.ts；
    URL 无 sessionID，按 requestID 全局寻址）
    decision 取值以核契约为准（如 "allow" / "deny"）。
    Raises:
        PermissionReplyError: 裁决投递失败。
        KernelTimeoutError: 请求超时。
    """
    ...


async def reply_question(session_id: str, request_id: str, decision: str) -> None:
    """对核的 question 请求作出答复。

    对应 HTTP 路径：POST /question/:requestID/reply（源码锚点：groups/question.ts；
    URL 无 sessionID，按 requestID 全局寻址）
    Raises:
        QuestionReplyError: 答复投递失败。
        KernelTimeoutError: 请求超时。
    """
    ...


async def interrupt_session(session_id: str) -> None:
    """中断会话执行（用户取消路径）。

    仅受理回执语义，不等价于终止；终止须经 request_termination + fetch_session_state 确认。

    对应 HTTP 路径：POST /session/:sessionID/abort（源码锚点：groups/session.ts
    abort，成功 Boolean；空闲会话中断为 no-op）。
    Raises:
        ValueError: session_id 为空。
        KernelConnectionError: 核不可达或核返回非 2xx。
        KernelTimeoutError: 请求超时。
    """
    ...


async def fetch_session_messages(session_id: str) -> list[KernelMessage]:
    """读取会话历史消息（opencode 是消息唯一真相源，Cherry 不存副本）。

    对应 HTTP 路径：GET /session/:sessionID/message（源码锚点：groups/session.ts
    messages；直接数组 Array({info, parts})，U0 归一为旧投影 [{id,type,content,time,model}]，
    最新在前倒序）。
    Raises:
        ValueError: session_id 为空。
        KernelConnectionError: 核不可达或核返回非 2xx。
        KernelTimeoutError: 请求超时。
    """
    ...


async def spawn_subagent(spec: SubagentSpec) -> AgentHandle:
    """经核 Task 机制拉起带治理配置的 subagent（⚠️ 非 CLI/终端 spawn——CLI spawn 为已知歧路）。

    通过核内 subagent 调度通道创建 subagent（对齐六稿 §3.2 / U5' 三族权限差异化）。
    2.0.0：签名由 AgentConfig 改为 SubagentSpec（对齐设计 §7.2）——spec 承载四轴身份
    （id/parentId/depth/origin/role/authority/meta），AgentConfig 退为内核参数载体
    （model/tools/permissions/parentID 等核 CreateInput 参数）。
    Raises:
        SubagentSpawnError: 拉起失败。
        KernelTimeoutError: 拉起超时。
    """
    ...


# ---------------------------------------------------------------------------
# 2.1.0 新增（s0601，F701-a TX 终止事务契约族 1.0.0）
# 来源：test_reports/f701a/tx/contract/pyi_diff_proposal.md §一/§二/§五（§五优先）
# 零删除、零改写既有符号；interrupt_session 仅 docstring 补句（受理 ≠ 终止）。
# ---------------------------------------------------------------------------
from typing import NotRequired, Required


class TerminationScope(TypedDict):
    """终止目标选择集。

    kind=node     -> 仅本对象（不得带 root_id/ids）
    kind=subtree  -> root_id 必填；目标集 = 根 + 解析时全部后代
    kind=set      -> ids 必填（去重、排序）
    """

    kind: Literal["node", "subtree", "set"]
    root_id: NotRequired[str]
    ids: NotRequired[list[str]]


class TerminationCascade(TypedDict):
    """cascade 四字段（全部必填：禁止隐式默认语义）。

    `on_missing` 仅 `fail_closed`：**V2 D2=A 已关闭 `best_effort`**（见 §五）。
    若未来启用需人类 V 批准 + MINOR（schema 侧保留为 `x-reserved-values`）。
    """

    policy: Literal["none", "all_in_scope"]
    ordering: Literal["independent", "children_first"]
    on_missing: Literal["fail_closed"]
    on_late_child: Literal["report_only", "inherit_and_block_parent_confirm"]


class TerminationRequest(TypedDict, total=False):
    """终止命令（非 durable；字段逐字对齐
    public/schema/terminal/termination_request.schema.json 1.0.0）。"""

    schema_version: Required[str]
    request_id: Required[str]          # 幂等键首选来源
    session_id: Required[str]
    scope: Required[TerminationScope]
    cascade: Required[TerminationCascade]
    reason: Required[Literal["user_cancel", "system"]]
    requested_at: Required[str]        # RFC3339 UTC
    requester: Required[dict]          # {"kind","actor_id"}
    expected_fencing_token: Optional[int]
    expected_state_seq: Optional[int]
    deadline_ms: Optional[int]
    client_meta: Optional[dict]


class TerminalRef(TypedDict):
    """既有 terminal 的只读引用（冲突回传用）。"""

    terminal_id: str
    terminal_event_id: str
    session_id: str


class TerminationResult(TypedDict, total=False):
    """受理/冲突/回放结果（字段对齐
    public/schema/terminal/terminal_error.schema.json 1.0.0，含成功语义码）。"""

    code: Required[str]                # TX_ACCEPTED / TX_IDEMPOTENT_REPLAY / ...
    message: Required[str]
    retryable: Required[bool]
    transaction_id: Required[Optional[str]]
    terminal_ref: Required[Optional[TerminalRef]]
    state: Required[Optional[Literal["accepted", "terminal_pending", "confirmed", "aborted", "failed"]]]
    conflict_scope: Optional[Literal["scope", "tree_version", "state_seq", "fencing", "scope_snapshot"]]


class SessionStateView(TypedDict, total=False):
    """`/state` 读模型（字段对齐 session_state_view.schema.json 1.0.0）。"""

    schema_version: Required[str]
    session_id: Required[str]
    state_seq: Required[int]
    state: Required[Literal["idle", "running", "stopping", "terminal", "unavailable"]]
    active: Required[bool]
    active_executor: Required[Optional[dict]]
    last_event_seq: Required[int]
    last_event_id: Required[Optional[str]]
    terminal: Required[dict]           # TerminalView
    terminal_confirmed: Required[bool]
    accepted_at: Required[Optional[str]]
    confirmed_at: Required[Optional[str]]
    fencing_token: Required[int]
    lease_valid: Required[bool]
    unavailable_reason: Required[Optional[str]]
    source: Required[Literal["kernel", "bridge_compat"]]
    stale: Required[bool]
    observed_at: Required[str]


class SessionTerminalEvent(TypedDict, total=False):
    """`session.terminal`（字段对齐 terminal_event.schema.json 1.0.0；durable 终止真相）。"""

    schema_version: Required[str]
    event_id: Required[str]
    aggregate_id: Required[str]
    seq: Required[int]
    type: Required[Literal["session.terminal"]]
    terminal_id: Required[str]
    transaction_id: Required[str]
    idempotency_key: Required[str]
    reason: Required[Literal["completed", "interrupted", "failed"]]
    cause: Required[str]
    error_code: Required[Optional[str]]
    forced: Required[bool]
    scope_kind: Required[Literal["node", "subtree", "set"]]
    scope_digest: Required[str]
    cascade_policy: Required[Literal["none", "all_in_scope"]]
    cascade_ordering: Required[Literal["independent", "children_first"]]
    accepted_at: Required[str]
    terminal_at: Required[str]
    committed_at: Required[str]
    confirmed_at: Required[str]
    fencing_token: Required[int]
    lease_id: Required[str]
    executor_shard_id: Required[Optional[str]]
    causation_id: Required[Optional[str]]   # E-9：键必须存在；值可为 null（无因果上游）
    correlation_id: Required[Optional[str]] # E-9：键必须存在；值可为 null
    durable: Required[Literal[True]]
    payload: Required[Optional[dict]]


class TerminationError(Exception):
    """终止接口结构化错误（fail-closed）。

    - code：`TX_*`（见 public/schema/terminal/terminal_error_codes 目录）
    - retryable：仅网络/竞态类为 True；语义失败一律 False
    - terminal_ref：已存在终止时的只读引用（不得用于覆盖写）
    """

    code: str
    message: str
    retryable: bool
    transaction_id: Optional[str]
    terminal_ref: Optional[TerminalRef]
    state: Optional[str]
    conflict_scope: Optional[str]


class ScopeTarget(TypedDict):
    id: str
    status: Literal["confirmed", "failed", "missing", "pending"]


class ScopeSummary(TypedDict):
    kind: Literal["node", "subtree", "set"]
    digest: str
    targets_total: int
    confirmed: int
    failed: int
    missing: int
    targets: list[ScopeTarget]        # D6：required；逐目标状态（计数为派生投影）


class CascadeSummary(TypedDict):
    policy: Literal["none", "all_in_scope"]
    ordering: Literal["independent", "children_first"]
    complete: bool


class TerminalView(TypedDict, total=False):
    """`/state.terminal`（对齐 terminal_view.schema.json 1.0.0）。"""

    schema_version: Required[str]
    session_id: Required[str]
    status: Required[Literal["none", "pending", "confirmed", "failed", "aborted"]]
    transaction_id: Required[Optional[str]]
    terminal_id: Required[Optional[str]]
    terminal_event_id: Required[Optional[str]]
    reason: Required[Optional[Literal["completed", "interrupted", "failed"]]]
    cause: Required[Optional[str]]
    error_code: Required[Optional[str]]
    forced: Required[Optional[bool]]
    accepted_at: Required[Optional[str]]
    terminal_at: Required[Optional[str]]
    confirmed_at: Required[Optional[str]]
    seq: Required[Optional[int]]
    fencing_token: Required[Optional[int]]
    scope: Required[ScopeSummary]
    cascade: Required[CascadeSummary]
    integrity: Required[Literal["verified", "unverified", "corrupt"]]
    confirmed: Required[bool]
    source: Required[Literal["kernel", "bridge_compat"]]
    stale: Required[bool]
    observed_at: Required[str]


async def request_termination(request: TerminationRequest) -> TerminationResult:
    """请求终止（durable 受理；**受理 ≠ 终止**）。

    语义：写 durable 控制记录 `terminal_txn`（accepted），返回 code=TX_ACCEPTED；
    同一 (session_id, idempotency_key) 重放返回 TX_IDEMPOTENT_REPLAY（不新增事件、不推进状态）。
    terminal 的提交与确认由真相热面完成，本函数**不**返回"已终止"。

    Raises:
        TerminationError: 结构化失败（TX_FENCED / TX_NOT_FOUND / TX_INVALID_SCOPE / ...）。
        KernelConnectionError: 核不可达。
        KernelTimeoutError: 请求超时。
    """
    ...


async def fetch_session_state(session_id: str) -> SessionStateView:
    """读取 `/state` 投影（含 terminal 视图与 `terminal_confirmed`）。

    唯一可信终止判据：返回值的 `terminal.confirmed is True`（蕴含 status=confirmed 且
    integrity=verified）；`accepted_at` 非空**不代表**已终止。

    Raises:
        ValueError: session_id 为空。
        TerminationError: TX_UNAVAILABLE（无法判定；不得猜测为 idle/terminal）。
        KernelConnectionError / KernelTimeoutError: 同既有约定。
    """
    ...


async def fetch_terminal(session_id: str) -> Optional[TerminalView]:
    """读取已确认终止视图（无终止返回 None；未确认返回 status=pending 的视图）。

    Raises:
        TerminationError: TX_UNAVAILABLE。
    """
    ...


async def replay_session_events(
    session_id: str,
    after_seq: Optional[int] = None,
) -> list[SessionTerminalEvent]:
    """按 `after_seq` **排他**重放事件（返回 seq > after_seq）；缺省从 0。

    Raises:
        TerminationError: TX_REPLAY_GAP（存在空洞；不得跳洞）。
    """
    ...
