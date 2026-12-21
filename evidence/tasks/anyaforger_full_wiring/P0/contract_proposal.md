# P0 契约变更提案（anyaforger-full-wiring）

> **状态（2026-12-15 追加）：已落盘（Geass 2026-12-15）** —— 7 项契约经 s0601/Geass 落盘 `public/**` 并经 V1 FC1 独立核验 PASS（`verify.md` §2；`public/schema/CHANGELOG.md`）；本提案正文保留为提案时原文。

- 角色：执行叶 P0（契约提案与写面授权）
- 日期：2026-12-15
- 召回：已显式加载 `G0-zero-mask-meta-discipline-ritual`（Zero / lelouch 别名）
- 边界：本提案只写 `test_reports/anyaforger_full_wiring/P0/**`、`cherry-write-surface.md`、`.trae/documents/20261215_模块17_anyaforger契约与写面.md`；**未写 `public/**`，未调用 `governance_submit`**（落盘由 Geass / s0601 执行，V5 人类裁决）
- 草案目录：`test_reports/anyaforger_full_wiring/P0/drafts/`
- 自检：`drafts/_validate_drafts.py` 已运行 —— 3 份新 schema Draft-07 meta PASS；`state_envelope` 合法样例 PASS、非法（suspended 携 suspend_kind/task；completed + terminal_resumable=true）REJECT；B04 regex `^rs[0-9]+$(?!\n)` 实测 `rs3` true / `rs3\n` false（Python `re.search`；ECMA 非 multiline 下等价 `^rs[0-9]+$`）。

## 0. 变更摘要表

| # | 目标文件 | 当前版本 | 新版本 | 语义 | 草案文件 |
|---|---|---|---|---|---|
| 1 | `public/schema/terminal/session_state_view.schema.json` | 1.3.0 | **1.4.0** | MINOR（新增 optional `axes`；`run_id.pattern` 收紧修 B04） | `drafts/session_state_view.1.4.0.delta.json` |
| 2 | `public/schema/module17/state_envelope.schema.json` | —（不存在） | **1.0.0 NEW** | 模块17 canonical StateEnvelope 公共契约（四轴+terminal_resumable 三态+A 轴+观测四问/generation/last_action/reason_code/terminal ref） | `drafts/state_envelope.1.0.0.schema.json` |
| 3 | `public/interface_stub/anyaforger_api.pyi` | —（不存在） | **1.0.0 NEW** | 模块17 公开接口：`AnyAForgerProvider` 协议、`create_provider(config)`、canonical envelope/decision/exemption/threshold/transport 函数签名 | `drafts/anyaforger_api.pyi` |
| 4 | `public/schema/session/rm_session_columns.schema.json` | 1.1.0 | **1.2.0** | MINOR（新增 optional `run_start_seq` 补齐 L1 漂移；不加入 required） | `drafts/rm_session_columns.1.2.0.delta.json` |
| 5 | `public/schema/session/rm_terminal_columns.schema.json` | 1.0.0 | **2.0.0** | MAJOR（对齐 projector 实际 7 列：删失实 required 的 `resumable/error_code/fencing_token`，补 `terminal_event_id/interrupt_id`） | `drafts/rm_terminal_columns.2.0.0.schema.json`（完整新文件） |
| 6 | `public/schema/session/rm_terminal_quarantine_columns.schema.json` | —（不存在） | **1.0.0 NEW** | 补齐 12-14 L1 读模型隔离表列契约（对齐 projector DDL/INSERT 6 列） | `drafts/rm_terminal_quarantine_columns.1.0.0.schema.json`（完整新文件） |
| 7 | `public/schema/prokaryon/event_envelope.schema.json` | 1.3.0 | **1.4.0** | MINOR（补 `session.status` 事件类型+data；`session_terminal_data` 补 `resumable`/`run_opener_seq`；不发明 `run_start_seq`/quarantine 信封字段） | `drafts/event_envelope.1.4.0.delta.json` |
| 8 | `public/schema/session/session_lifecycle.schema.json` | 2.0.0 | **2.0.0（no-change）** | 已支持 `terminal_resumable` 三态/null 语义（见 §8 结论） | 无 |

---

## 1. `public/schema/terminal/session_state_view.schema.json` 1.3.0 → 1.4.0（MINOR）

### 1.1 变更内容（精确操作见 `drafts/session_state_view.1.4.0.delta.json`）

1. `$id` → `urn:eureka:terminal:session-state-view:1.4.0`；更新 `description` 登记 1.4.0。
2. `properties` 新增 **optional** `axes`（不入 `required`，`additionalProperties:false` 保持）：
   - canonical 四轴：`lifecycle`（starting/running/completed/failed/interrupted）、`liveness`（active/suspended/stalled|null）、`suspend_kind`（task/question/io/phase|null）、`transport`（normal/reconnecting/abnormal/disconnected_confirmed）；
   - `terminal_resumable`（boolean|null 三态；仅 interrupted 可 true/false/null，其余 null）；
   - `transport_health`（optional A 轴记录：`channel_id/state/reason/channels`）；
   - `observer`（health healthy/degraded/stalled/unknown + fault_domain + source）；
   - `coverage`（status complete/partial/unavailable + observed + expected + reason）；
   - `progress`（epoch/age_ms/observed_at_ms）；
   - `isolation`（attached/isolated/superseded）；
   - `generation`（integer ≥ 1）；
   - `last_action`（action reclaim/terminal/run/idle|null + actor + reason + generation）；
   - `reason_code`（string|null）；
   - `terminal`（`$ref` `urn:eureka:terminal:terminal-view:1.2.0` 或 null；单一源）。
   - `axes` 内嵌 `allOf` 不变量：running ⇔ liveness 非空；suspended ⇔ suspend_kind 非空；interrupted ⇒ terminal_resumable ∈ {true,false,null}，其余 ⇒ null；transport 与 lifecycle 正交（描述，不强制交叉）。
3. `properties.run_id.pattern`：`^rs[0-9]+$` → **`^rs[0-9]+$(?!\n)`**（JSON 文件写作 `"^rs[0-9]+$(?!\\n)"`）。
   - 解决 B04：Python `jsonschema` 用 `re.search`，原 `$` 放行尾随 `\n`；新 pattern 实测拒绝 `rs3\n`，接受 `rs0/rs01/rs3/rs123`。
   - ECMA-262 非 multiline 下 `$` 只匹配输入末尾，`(?!\n)` 恒真，等价 `^rs[0-9]+$`，双环境兼容；`^...$` 加负向前瞻为无 `\Z`（ECMA 不支持）的折中写法。
4. 顶层 6 个 optional 轴键（1.3.0 的 `lifecycle/liveness/suspend_kind/terminal_resumable/run_id/resumable`）**保持不变**；`required` 不新增；既有 1.3.0/1.2.0 载荷仍合法。

### 1.2 CHANGELOG（`public/schema/CHANGELOG.md` + `public/schema/terminal/CHANGELOG.md` 顶部新增条目）

> ## 2026-12-15（续）—— `/state` 读模型新增 optional canonical `axes` + `run_id` pattern 收紧（`schema/terminal/session_state_view` 1.3.0 → **1.4.0（MINOR）**；s0601/Geass）
>
> | 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
> |---|---|---|---|---|
> | `schema/terminal/session_state_view.schema.json` | 1.3.0 → **1.4.0（MINOR）** | `$id` 1.4.0；新增 optional `axes`（canonical 四轴 lifecycle/liveness/suspend_kind/transport + terminal_resumable 三态 + A 轴 transport_health + observer/coverage/progress/isolation/generation/last_action/reason_code/terminal `$ref` terminal-view 1.2.0；内嵌不变量）；`run_id.pattern` `^rs[0-9]+$` → `^rs[0-9]+$(?!\n)`（拒绝尾随换行，B04） | 模块17 全面接线需 canonical 结构化轴契约（与 session_lifecycle 2.0.0 / module17 state_envelope 1.0.0 一致）；B04 schema 侧残余（adapter 已 fullmatch，schema 仍放行） | MINOR（新增 optional 字段）→ 旧载荷合法；`required`/`additionalProperties:false` 语义不变；pattern 收紧只拒绝非法尾随换行。消费侧：U0 白名单/校验、桥 compat 映射、G1 契约测试同步；`session_state_view` version pin 1.3.0 → 1.4.0（见 §9） |

### 1.3 Pin / 引用点（grep 实测）

- `modules/模块0_核适配层/u0_http_bridge.py:4668` `BRIDGE_TERMINAL_CONTRACTS["session_state_view"] = "1.3.0"` → 待 G1 升 `1.4.0`
- `modules/模块i_EurekaProkaryon/session/activation.py:31` `TERMINAL_CONTRACTS["session_state_view"] = "1.3.0"` → 待 K1a/G1 升 `1.4.0`
- 测试 pin/断言：`modules/模块0_核适配层/test_state_idempotency_redteam.py:518,625,1045,1050-1057`（`$id:1.3.0` 断言、expected dict、B04 xfail 残余）；`modules/模块i_EurekaProkaryon/session/test_activation_handshake.py:158`；`modules/模块0_核适配层/test_activation_handshake_bridge.py:84`；`modules/模块0_核适配层/test_state_idempotency_redteam.py:516-575`（1.3.0 optional keys 测试应仍通过，但 $id 断言需升级）
- `modules/模块0_核适配层/u0_kernel_adapter.py:4077-4078` 版本注释；（`_TERMINAL_STATE_VIEW_OPTIONAL_KEYS` 需 G1 增 `axes` 白名单并校验/映射）；`modules/模块0_核适配层/test_u0_terminal_consumer_contract.py`、`test_u0_bridge_run_start_seq.py`、`test_u0_terminal_adapter.py` 加载 schema（应仍通过，Geass 落盘后需复跑）

### 1.4 兼容与风险

- 纯 add-only；旧载荷零破坏。
- pattern 收紧后 `test_residual_rd05_schema_validator_run_id_trailing_newline`（xfail strict=False）将 XPASS——下游 G1 应移除 xfail 并纳入回归（P0 不改测试）。
- 顶层与 `axes` 同时存在时 schema 不做交叉校验（保留 1.3.0 测试载荷兼容，如 idle+`liveness=active` 的既有夹具）；一致性由模块17/G1 投影与测试保证，文档注明。
- `terminal_view` 引用仍为 1.2.0（本次不升级）。

---

## 2. 新增 `public/schema/module17/state_envelope.schema.json` 1.0.0

- 完整草案：`drafts/state_envelope.1.0.0.schema.json`
- `$id = urn:eureka:module17:state-envelope:1.0.0`；root = StateEnvelope；`additionalProperties:false`；字段与枚举与 §1 `axes` 及 `session_lifecycle` 2.0.0 一致：
  - `state_rev` / `session_id` / `generation`（integer≥1）
  - canonical 四轴 `lifecycle` / `liveness` / `suspend_kind` / `transport` + `terminal_resumable` 三态（仅 interrupted 可 true/false/null；其余 null）
  - `transport_health`（A 轴记录：channel_id/state/reason/channels）
  - `observer` / `coverage` / `progress` / `isolation` / `last_action` / `reason_code` / `terminal`（`$ref` terminal-view 1.2.0 或 null）/ `closed_cause` / `detail_ref`
  - `definitions.state_delta`（session_id/state_rev/since_rev/changed/envelope `$ref` root）、`definitions.child_outcome`（outcome closed/dead/unknown/superseded + envelope + reason_code）
  - 不恢复 12-12 已退役的 `SessionLifecycle.abnormal` 枚举（`abnormal` 仅出现在 `transport` 轴）
- 不变量（allOf）：running ⇔ liveness 非空；suspended ⇔ suspend_kind 非空；interrupted ⇒ terminal_resumable boolean|null，其余 ⇒ null。
- `x-invariants`：unknown≠dead / slow≠dead / transport-never-terminal / closed≠dead / 旧代 delta 拒收 / await 超时=unknown+最后完整信封。
- 位置与 CHANGELOG：新增目录 `public/schema/module17/`；需登记 `public/schema/CHANGELOG.md`；可选同目录 `CHANGELOG.md`（建议建，风格同族）。

**CHANGELOG 条目草案（根）**：
> ## 2026-12-15（续 2）—— 模块17 canonical 信封契约首发（`schema/module17/state_envelope` **1.0.0 NEW**；`interface_stub/anyaforger_api.pyi` **1.0.0 NEW**；s0601/Geass）
> | 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
> |---|---|---|---|---|
> | `schema/module17/state_envelope.schema.json` | **1.0.0 NEW** | Draft-07；`$id=urn:eureka:module17:state-envelope:1.0.0`；canonical 四轴+terminal_resumable 三态+transport_health+observer/coverage/progress/isolation/generation/last_action/reason_code/terminal/closed_cause/detail_ref；definitions state_delta/child_outcome；不变量 allOf | 模块17 从旁路桩接为生产 canonical 状态/策略层；公共契约单一真相（AGENTS §4.12） | 新增契约，零存量破坏；M1 实现按此 schema；K1a/K2/G1 消费 |
> | `interface_stub/anyaforger_api.pyi` | **1.0.0 NEW** | 公开 `AnyAForgerProvider` 协议、`create_provider(config)` 工厂、canonical envelope/decision/exemption/threshold/transport 函数与类型 | 核/模块0 经公开契约+provider 注入消费，禁止 import 私有实现 | 新增接口；下游按 stub 注入 provider |

---

## 3. 新增 `public/interface_stub/anyaforger_api.pyi` 1.0.0

- 完整草案：`drafts/anyaforger_api.pyi`（`@version 1.0.0`）
- 导出面：
  - 类型别名：`Lifecycle/Liveness/SuspendKind/TransportHealth/Isolation/ObserverHealth/CoverageStatus/ChildOutcomeKind/LastActionKind/DecisionAction`
  - TypedDict：`ObserverRecord/CoverageRecord/ProgressRecord/LastActionRecord/TransportHealthAxis/StateEnvelope/StateDelta/ChildOutcome/Decision/Exemption/ThresholdSet/ProviderConfig`
  - 异常：`ShadowNotAvailable`、`ProviderConfigError`
  - 协议：`KernelClientPort`（注入端口 `fetch_session_state`/`fetch_child_frame`，模块17 不反向 import 核/模块0）、`AnyAForgerProvider`（`policy_version`/`threshold_version`/`thresholds`/`build_envelope`/`axes_payload`/`decide`/`is_exempt`/`map_transport_health`/`get_child_state`/`subscribe_child_state`/`await_child_outcome`）
  - 工厂：`create_provider(config: ProviderConfig) -> AnyAForgerProvider`
  - 公开函数：`build_envelope`、`canonical_axes`、`decide`、`is_exempt`、`get_thresholds`、`map_transport_health`、`get_child_state`、`subscribe_child_state`、`await_child_outcome`
- 消费约定：K1a/K2（`session/execution.py`、`builtin_tools.py`）与 G1（`u0_kernel_adapter.py`、`u0_http_bridge.py`、`comm_health.py`）只经 `create_provider` 构造或公开纯函数调用；禁止 import 模块17 私有实现。M1 必须实现该公开工厂与协议方法且无生产 `NotImplementedError`。

---

## 4. `public/schema/session/rm_session_columns.schema.json` 1.1.0 → 1.2.0（MINOR）

- 精确操作：`drafts/rm_session_columns.1.2.0.delta.json`
- 内容：
  1. `$id` → `urn:eureka:session:rm-session-columns:1.2.0`；`version` → `1.2.0`；`description`/`$comment` 登记 1.2.0。
  2. `properties.run_start_seq` 新增：`{"type":"integer","minimum":0}`，**不加入 `required`**（保持 1.1.0 行载荷合法；1.1.0 既有契约测试 `test_mod17_leaf4_schema_contract.py::_row` 无需同批改；DB 实际列 `INTEGER NOT NULL DEFAULT 0`，省略 payload 按 0 解释，迁移/写库必须写入）。
  3. `x-columns.new.run_start_seq`：`sql: INTEGER NOT NULL DEFAULT 0`，`writable_by: reducer`，`default_semantics` + evidence（`projector.py:151-160,174-180,1292-1296,1635-1641`）。
  4. `x-run-start-seq`：语义对齐说明（与 `event_run_terminal.run_start_seq` / 核帧 `run_start_seq` 同源；区别于 `session_lifecycle.run_id` 整数 run 计数）。
- 若不希望 required 漂移：本提案推荐 optional；如人类要求纳入 `required`，须同批适配 `modules/模块i_EurekaProkaryon/session/test_mod17_leaf4_schema_contract.py::_row`（P0 不写 modules，列下游 K1b 适配项）。
- CHANGELOG：登记于 `public/schema/CHANGELOG.md` + `public/schema/session/CHANGELOG.md`（1.2.0 MINOR，证据同上）。

---

## 5. `public/schema/session/rm_terminal_columns.schema.json` 1.0.0 → 2.0.0（MAJOR，推荐改 schema 对齐实际最小列）

### 5.1 实际实现读取结论（projector.py）

- DDL（`:206-215` 与 `:250-261` 两处一致）：
  `session_id, run_id, reason, terminal_seq, terminal_event_id, interrupt_id, final_message_id`，PK `(session_id, run_id)`。
- INSERT（`:2094-2108`）只写上述 7 列：
  `INSERT INTO rm_terminal (session_id, run_id, reason, terminal_seq, terminal_event_id, interrupt_id, final_message_id) ... ON CONFLICT(session_id, run_id) DO NOTHING`。
- **不存在** `resumable` / `error_code` / `fencing_token` 列；`rm_terminal` 也无对应写路径。
- 反向缺列：1.0.0 schema 缺 `terminal_event_id`、`interrupt_id`（实际存在）。

### 5.2 推荐：改 schema 对齐实际 7 列（2.0.0），不补 DB 列

理由：
1. `resumable` 事实已在 `session.terminal data.resumable` 与 `rm_session.terminal_resumable` 落位；`error_code` 在 `session.terminal data.error_code`；`fencing_token` 在事件信封/租约；在 `rm_terminal` 复制会造成第二真相/双写漂移；
2. 补列方案需改 DDL、INSERT、迁移、全部读面与测试，影响面大且无消费者需求（12-13 文档明确「rm_terminal 未加 resumable 列」）；
3. 改 schema 修复反向漂移（补 `terminal_event_id/interrupt_id`）同时消除「契约测试对真实 DB 行 validate 必失败」的隐患。

- 完整新文件草案：`drafts/rm_terminal_columns.2.0.0.schema.json`
  - `$id=urn:eureka:session:rm-terminal-columns:2.0.0`；`version=2.0.0`
  - `required` = 7 列；`terminal_event_id` pattern `^evt_[a-z0-9]{20,32}$`；`interrupt_id` `^int_...$|null`；`final_message_id` `^msg_...$|null`
  - `x-columns` 列 SQL 类型；`x-derived-not-persisted` 登记三列去向；`x-drift-resolution` 逐条 evidence；保留 `x-unique-key`/`x-idempotency-key`/`x-previous-key`/`x-run-isolation`/`x-migration-rules`/`x-terminal-semantics`；`x-readmodel-quarantine` 指向新隔离表 schema。
- MAJOR 依据：删除 required 字段 `resumable/error_code/fencing_token`（字段删除/必填性变更）→ 2.0.0；下游消费该契约的迁移/读面需同步（当前 grep 无生产代码 pin；仅测试/注释引用）。
- CHANGELOG：`public/schema/CHANGELOG.md` + `public/schema/session/CHANGELOG.md`（2.0.0 MAJOR，理由/影响/回滚）。

---

## 6. 新增 `public/schema/session/rm_terminal_quarantine_columns.schema.json` 1.0.0

- 完整草案：`drafts/rm_terminal_quarantine_columns.1.0.0.schema.json`
- 对齐 `projector.py:237-245` DDL 与 `:2137-2153` INSERT：`session_id / terminal_event_id / reason / run_id_raw / observed_at_ms / detail`，PK `(session_id, terminal_event_id)`；`additionalProperties:false`；`x-write-policy` 记录 ON CONFLICT DO NOTHING 与「不改 rm_session/rm_terminal、水位照常推进」。
- 12-14 L1-3 漂移补齐项：此前只有代码 DDL，无公共 schema。
- CHANGELOG：`public/schema/CHANGELOG.md` + `public/schema/session/CHANGELOG.md`（1.0.0 NEW）。

---

## 7. `public/schema/prokaryon/event_envelope.schema.json` 1.3.0 → 1.4.0（MINOR）

- 精确操作：`drafts/event_envelope.1.4.0.delta.json`
- 读取实际载荷后的结论：
  1. **`session.status` 已实际 durable 落账**（`session/execution.py:3641-3667`；`visit` tests 多处以 `session.status` 为事件类型；`projector.py:118-120,1389-1452` 消费），但 1.3.0 `type.enum` 不含 → 补 `session.status` + `definitions.session_status_data`（`status` 必填 busy|idle|running 只读别名；`liveness/suspend_kind` 可选 + 不变量；`reason/lease_expired/phase/tools/message_id/phase_started_at_ms` add-only，additionalProperties:true）。同步更新 `properties.type.description`。
  2. **`session_terminal_data` 实际载荷**（`session/event_port.py:416-439`、`event/store.py:798-836`）携带 `resumable`（仅 interrupted）与 `run_opener_seq`（L1-A 2026-12-14，开 run 的 message.user seq），而 1.3.0 schema 未列（`additionalProperties:true` 暂未拒但属契约漂移）→ 新增可选 `resumable`（boolean|null）、`run_opener_seq`（integer ≥0）。
  3. **`run_start_seq` / quarantine 判定**：
     - 实际事件载荷键名是 `run_opener_seq`，不是 `run_start_seq`；`run_start_seq` 是账本表 `event_run_terminal.run_start_seq`（由 `event/store.py:735-751` 计算 = 上一条 terminal seq / 0）与读模型 `rm_session.run_start_seq` / 核帧 `run_start_seq`。本批**不往事件信封发明 `run_start_seq` 字段**，新增 `x-run-start-seq-mapping` 说明三处同源映射（payload `run_opener_seq` / ledger `run_start_seq` / rm_session / kernel frame）。
     - `rm_terminal_quarantine` 是读模型隔离表（`projector.py:237-245,2137-2153`），不是 durable 事件；本批以 §6 独立列契约承接，并加 `x-quarantine-note` 指向，不往 `event_envelope` 塞 quarantine 字段。
- 版本语义：MINOR（新增枚举值 + 新增 data 定义与可选属性；旧 1.3.0 载荷仍合法；既有 required 不变）。
- CHANGELOG：`public/schema/CHANGELOG.md` + `public/schema/prokaryon/CHANGELOG.md`（1.4.0 MINOR）。

---

## 8. `public/schema/session/session_lifecycle.schema.json` —— 确认结论：no-change

- 已支持：顶层 `terminal_resumable` 属性 `anyOf boolean|null` + `allOf` 条件（interrupted ⇒ boolean 必带；其余 ⇒ null）；`session_terminal_payload.resumable` 同样（interrupted 必带 true|false；其余 null）；`rm_session_columns.terminal_resumable` 已支持 `0|1|NULL`（NULL=legacy 未回填/不可判定，不得解释为 true）。
- 三态语义分工（已在契约与测试锁定）：
  - **新事件/投影**（`session_lifecycle` 2.0.0 / `session.terminal` 载荷）：interrupted 必须显式 `true|false`；`null` 仅用于非 interrupted（与 `test_mod17_leaf4_schema_contract.py:124`「interrupted 缺/None 拒」一致）。
  - **持久化/legacy 迁移**（`rm_session_columns` 1.1.0/1.2.0）：interrupted 允许 `0|1|NULL`；`NULL` = legacy 未回填/不可判定；新写者必须显式 0|1。
- 结论：`session_lifecycle.schema.json` **保持 2.0.0，无需 s0601**。建议阅读侧/消费侧记录该分工（模块17 `StateEnvelope`/`axes` 允许 interrupted + `terminal_resumable=null`，见 §2/§1，承接 legacy 不可判定；M1/K1a 实现须将 legacy null 保真为 null，不得压扁为 false——C 报告 C5）。若不改 schema 而希望文档化，可另做 doc-only note（非必需，不纳入本批版本推进）。

---

## 9. 版本 pin / 引用点清单（落盘后需同步）

| 契约 | 文件:行 | 当前值 | 待同步 | 责任叶 |
|---|---|---|---|---|
| `session_state_view` | `modules/模块0_核适配层/u0_http_bridge.py:4668` | `"1.3.0"` | `"1.4.0"` | G1 |
| `session_state_view` | `modules/模块i_EurekaProkaryon/session/activation.py:31` | `"1.3.0"` | `"1.4.0"` | K1a / G1 |
| `session_state_view` | `modules/模块0_核适配层/test_state_idempotency_redteam.py:518,625,1034-1057` | 断言 `$id:1.3.0` + B04 xfail | 升 1.4.0；B04 xfail 摘除/转绿 | G1 |
| `session_state_view` | `modules/模块i_EurekaProkaryon/session/test_activation_handshake.py:158`；`modules/模块0_核适配层/test_activation_handshake_bridge.py:84` | `== "1.3.0"` | `== "1.4.0"` | K1a/G1 |
| `session_state_view` | `modules/模块0_核适配层/u0_kernel_adapter.py:4007-4078,5004-5053,5173-5250` | optional 白名单 6 键，无 `axes` | G1 增 `axes` 白名单 + canonical 校验/映射 | G1 |
| `rm_session_columns` | `modules/模块i_EurekaProkaryon/readmodel/projector.py:149,2395`（注释 1.0.0）；`session/test_mod17_leaf4_schema_contract.py`（加载/注释 1.1.0） | 1.0.0/1.1.0 注释 | 注释/契约测试版本注释升 1.2.0；如 run_start_seq 入 required 则同批改 `_row` | K1b |
| `rm_terminal_columns` | 无生产 pin；注释 `readmodel/test_mod17_redteam_reducer.py:9-10`（1.1.0/2.0.0 语境） | — | 新增契约测试校验 7 列；注释同步 | K1b |
| `rm_terminal_quarantine_columns` | 无引用 | — | 新增契约测试校验 DDL/INSERT 6 列 | K1b |
| `event_envelope` | 无版本握手 pin（`BRIDGE_CONTRACT_VERSION=terminal_event@1.1.0` 不含此契约）；`modules/模块0_核适配层/u0_http_bridge.py:3246` 注释 1.1.0 | — | 注释/消费者识别 `session.status` + resumable/run_opener_seq | K1b/G1 |
| `module17/state_envelope` + `anyaforger_api.pyi` | 无引用（新增） | — | M1 实现对齐；K1a/K2/G1 消费断言；G1 增 pin 登记（如需） | M1/K1a/K2/G1 |

> 另：`public/schema/terminal/validate_contract.py` 全量加载 schema；新 `module17/`、`session/` 新增 schema 需确认被加载器纳入（Geass 落盘时自检；若加载器白名单需更新，属 public 内同步）。

---

## 10. CHANGELOG 登记清单（Geass 落盘时写入）

1. `public/schema/CHANGELOG.md`：三条新条目（1.4.0 terminal/session_state_view；1.2.0/2.0.0/1.0.0 session 族 + module17 + pyi；1.4.0 prokaryon）。
2. `public/schema/terminal/CHANGELOG.md`：session_state_view 1.4.0 条目（含 RED/GREEN 契约测试与回滚；改前 sha256 由 Geass 落盘前记录）。
3. `public/schema/session/CHANGELOG.md`：rm_session_columns 1.2.0、rm_terminal_columns 2.0.0、rm_terminal_quarantine_columns 1.0.0；session_lifecycle no-change 说明。
4. `public/schema/prokaryon/CHANGELOG.md`：event_envelope 1.4.0。
5. 可选 `public/schema/module17/CHANGELOG.md`：state_envelope 1.0.0（建议新建，族内记录）。

---

## 11. 契约测试与红先证计划（落盘时 Geass 自检；V1 复算）

- 新 schema：JSON parse + Draft-07 meta PASS；`state_envelope` 合法载荷 ACCEPT；非法载荷 REJECT（lifecycle=running + liveness=null；liveness=active + suspend_kind=task；lifecycle=completed + terminal_resumable=true；transport 非法值；缺少 peer 字段）。
- `session_state_view` 1.4.0：旧 1.3.0/1.2.0 载荷 ACCEPT；含 `axes` 合法载荷 ACCEPT；axes 非法（running+null liveness / suspended+null suspend_kind / completed+terminal_resumable=true / 未知 axes 键）REJECT；`run_id="rs3\n"` REJECT（RED 改前 1.3.0 接受 → GREEN 1.4.0 拒绝）；`rs0/rs01/rs3` ACCEPT；`$ref terminal-view:1.2.0` 可解析。
- `rm_terminal_columns` 2.0.0：对齐 `projector.py` 实际 7 列（对真实 DDL 行/INSERT 构造的行 validate PASS）；旧 1.0.0 带 resumable 的“伪列行”被拒（或迁移映射按 x-derived 说明转换）；唯一键/幂等键检查。
- `rm_terminal_quarantine_columns` 1.0.0：6 列行 ACCEPT；缺列/多余列 REJECT。
- `event_envelope` 1.4.0：`session.status` busy/idle 合法信封 ACCEPT（含 suspended+task）；非法 status/越域 liveness/suspend_kind REJECT；`session_terminal_data` 带 `resumable`/`run_opener_seq` ACCEPT；旧 1.3.0 载荷仍 ACCEPT。
- 既有测试影响：`test_state_idempotency_redteam.py` 版本断言/xfail、`test_activation_handshake*` pin、`test_u0_terminal_consumer_contract.py` schema 加载、`test_mod17_leaf4_schema_contract.py`（rm_session_columns 可选，应仍过）、`test_mod17_axes_reducer.py` 等复跑；`validate_contract.py` 全量加载。

---

## 12. 待人类 / Geass 裁决点（V5）

1. `rm_terminal_columns` 2.0.0 MAJOR（改 schema 对齐实际 7 列）是否批准；若改选补 DB 列方案，则本提案该文件改为保留 1.0.0 并另立实现列变更（需 K1b 大改）。
2. `rm_session_columns.run_start_seq` 采用 optional（推荐，兼容既有载荷）还是 required（需同批改 `_mod17_leaf4_schema_contract.py` 夹具）。
3. `event_envelope` 1.4.0：是否接受「补 `session.status` + resumable/run_opener_seq，但不加 `run_start_seq` 字段/不加 quarantine 字段」的读实判定；`rm_terminal_quarantine_columns` 新文件是否纳入本批。
4. `state_envelope.schema.json` 中 `terminal_resumable` interrupted 允许 null（legacy 不可判定）与 `session_lifecycle` 2.0.0 新投影必须 bool 的分工是否确认（见 §8）。
5. `session_state_view` 1.4.0 pin 升版由 G1/K1a 在本批落盘后同步；若要求 Geass 同批改 modules pin（不在 public 写面）需人类裁决/由下游叶执行。
6. `public/schema/module17/CHANGELOG.md` 是否随首建目录落盘。
