# `U0_kernel_adapter.pyi` 签名 diff 提案（TX-1 草案 · **不落 public**）

> 现状：`public/interface_stub/U0_kernel_adapter.pyi` `@version 2.0.0`（见文件头 2.0.0 变更说明）。
> 本提案**只描述 diff**；写入须 V2 批准 + s0601，且由 **Geass**（唯一 `public/` 写者）执行。
> 判定：**MINOR（2.0.0 → 2.1.0）** —— 仅新增类型与新增函数，不改任何既有签名/字段类型/异常基类。

## 一、新增类型（追加到 `AgentHandle` 之后、异常段之前）

```python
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
```

## 二、新增函数（追加到 `interrupt_session` 之后）

```python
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


async def fetch_terminal(session_id: str) -> Optional[dict]:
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
```

## 三、既有符号处理（零破坏）

| 符号 | 处理 | 版本影响 |
|---|---|---|
| `interrupt_session(session_id) -> None` | **签名不变**；docstring 补一句"仅受理回执语义，不等价于终止；终止须经 request_termination + fetch_session_state 确认" | 注释级 → 计入 MINOR 批次 |
| `Event` / `KernelMessage` / `Session` / `AgentConfig` / `SubagentSpec` / `AgentHandle` | 零改动 | — |
| 既有异常类 | 零改动；新增 `TerminationError` 独立 | MINOR |

## 四、可选/必选决策点（V2）

| # | 问题 | 提案 |
|---|---|---|
| D1 | `TerminationRequest` 各字段用 `total=False` + `Required[]`（PEP 655），还是全必填 + `Optional` | 建议 PEP 655（与 `TypedDict` 现代写法一致；需确认 Python 目标版本 ≥3.11） |
| D2 | 是否同时提供 `request_termination_sync`（线程内用法） | 建议**不提供**（U0 全异步；避免第二路径） |
| D3 | `fetch_terminal` 返回 `Optional[dict]` 还是新 `TerminalView` 类型 | 建议定义 `TerminalView` 类型（强类型），本提案暂以 dict 占位 |
| D4 | 是否把 `interrupt_session` 标记 deprecated | 建议**不弃用**（旧消费者兼容，P2 优先） |

---

## 五、V2=A 后定稿补充（2026-11-15）

> 本节覆盖 §四 的写法待决项；**不改变既有符号**，仅补类型以对齐 schema（尤其 D6 `scope.targets[]`）。

**写法收口**：PEP 655（`total=False` + `Required/NotRequired`）；不提供 `_sync` 变体；`interrupt_session` 不弃用。

```python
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
```

**签名收口（替换 §二 的 dict 占位）**：

```python
async def fetch_terminal(session_id: str) -> Optional[TerminalView]: ...
```

**V2 裁决在 pyi 的对应**：

| 裁决 | pyi 落点 |
|---|---|
| D1=256 | `TerminationScope` docstring 注明 `set.ids ≤ 256`（TypedDict 无法表达长度，属运行期校验） |
| D2=关闭 | `TerminationCascade.on_missing: Literal["fail_closed"]`（**去掉 best_effort**；注释说明 reserved） |
| D3=600000 | `TerminationRequest.deadline_ms` 注释注明上限 |
| D4=可选 | `TerminationResult.conflict_scope: Optional[...]` |
| D5 | 全部字段 `Required[...]`（含 `Optional[...]`） |
| D6 | `ScopeSummary.targets: list[ScopeTarget]`（Required） |
| D7 | 不新增成功码；`TerminationResult.code` 仍为 `TX_*` 全集（`TX_ACCEPTED` 偏 accepted） |
