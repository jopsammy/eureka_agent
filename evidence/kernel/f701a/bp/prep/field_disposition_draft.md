# BP prep · TX 契约 → BP 投影字段处置**草案**（单一映射表；未冻结）

> **产出者**：F701-a-BP prep 叶（只读审计；**不实现投影、不改契约、不写 public/**）
> **日期**：2026-11-15
> **地位**：**草案**（V3 前只有草案；`spec.md §13.5 F-2` 禁止把草案当已冻结契约）。BP-1 才把它冻结为 `bp/mapping/table.json`。
> **权威口径**：核=真相（J-BP-1）；TX 为 `TerminalEvent`/`TerminalView`/`SessionStateView` 唯一生产者（I-01/I-02）；BP 只投影。**TX 草案未冻结（V2 `BLOCKED`）**，本表对 TX 的引用一律标注"TX 草案 1.0.0（V2 待批）"。
> **处置词表**：严格用 BP `spec.md §3.1` 七值（`preserve / rename / alias / derive / drop-with-null+reason / reject / unsupported`）。本表额外标 `unsupported_by_kernel`（= `unsupported` + reason `kernel_contract_absent`），供 BP-1 归一。

## 〇、结论与计数（可复算）

| 契约面 | 字段数（TX 草案） | `preserve` | `rename` | `alias` | `derive` | `drop-with-null+reason` | `unsupported` | `reject` | `UNCLASSIFIED` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `TerminalEvent`（事件） | 27 | 20 | 1 | 2 | 4 | 0 | 0 | 0 | **0** |
| `TerminalView`（`/state.terminal`） | 22 | 22 | 0 | 0 | 0 | 0 | 0 | 0 | **0** |
| `SessionStateView`（`/state`） | 18 | 15 | 1 | 1 | 1 | 0 | 0 | 0 | **0** |
| **BP 期望但 TX 草案无**（§3.2/§3.4.2 字段） | 13 | — | — | — | — | — | **13** | — | 0 |
| **message / part（BP §3.4.3）** | 10 | — | — | — | — | — | — | — | **10** |

**判定**：
- 三个 TX 对象的字段处置**可全覆盖（UNCLASSIFIED=0）**——**但前提是先解 M-1..M-13**（BP 期望字段无 TX 来源）。
- **message/part 10 项 = `UNCLASSIFIED`**：TX V2 包只冻结 `terminal` 族（`V2_PACKAGE.md` 十项交付），**不含 message/part 契约**。按 BP `spec §3.1`「出现 `UNCLASSIFIED` = FC-BP-1 不通过」，**BP-1 当前不能 PASS**，须先决定 message/part 的权威来源（核读模型契约 / BP 自定 + s0601）。
- 本表**不写**"字段不丢已证明"——只写"有处置覆盖"。

---

## 一、`TerminalEvent` → 原生信封 + 兼容 additive（27 字段）

> TX 草案形状：**27 个字段全为顶层键、全 `required`、`additionalProperties:false`（`data` 包裹会被 schema 拒绝）**，可空字段显式 `null`。见 `test_reports/f701a/tx/contract/schema/terminal_event.schema.json:6-42`（`required` 27 项；已由独立复核叶 `ses_e219c3044ffe3umMFSuM67CbZk` 以 JSON 解析机械确证）。
> ⚠️ **BP spec §3.2/§3.4.2 假设的是 `{data:{...}}` 信封 + `appended_at_ms`**——与 TX 草案**不一致**（见 M-1/M-2）。下表按 **TX 为准**（TX→BP 适配，主 spec §16.3）。

| # | TX 字段（草案） | 原生面 | 兼容面（`session.idle` + `terminal` additive） | 处置 | 证据要求 |
|---|---|---|---|---|---|
| 1 | `schema_version` | `schema_version` | additive 同名 | `preserve` | 样例 + major 不匹配 → `BRIDGE_PROTOCOL_MISMATCH` |
| 2 | `event_id` | `event_id` | `id`（同值，禁另生成） | `alias` | 两键同值断言 |
| 3 | `aggregate_id` | `aggregate_id` | `sessionID`（同值） | `alias` | 两键同值断言 |
| 4 | `seq` | `seq` | `terminal.seq` + additive `seq` | `preserve` | `seq == terminal_seq`（若并存） |
| 5 | `type` | `session.terminal`（原值） | `session.idle` | `rename` | compat 只发一次；原 type 存 `source_type` |
| 6 | `terminal_id` | `terminal_id` | `terminal.terminal_id` | `preserve` | 与 `TerminalView.terminal_id` 一致 |
| 7 | `transaction_id` | `transaction_id` | `terminal.transaction_id` | `preserve` | 与 TX 事务一致（对账用） |
| 8 | `idempotency_key` | `idempotency_key` | additive | `preserve` | 只读；不暴露为可操作键 |
| 9 | `reason` | `reason` | `terminal.reason` + `terminal_reason` | `preserve` | ∈ `completed|interrupted|failed` |
| 10 | `cause` | `cause` | `terminal.cause` | `preserve` | 不得改写为 reason |
| 11 | `error_code` | `error_code` | `error.code` | `preserve` | `reason=failed` 必非空 |
| 12 | `forced` | `forced` | `terminal.forced` | `preserve` | 布尔原值 |
| 13 | `scope_kind` | `scope.kind`（视图侧） | `terminal.scope.kind` | `derive` | 与 `TerminalView.scope.kind` 一致 |
| 14 | `scope_digest` | `scope.digest` | `terminal.scope.digest` | `derive` | sha 前缀原样 |
| 15 | `cascade_policy` | `cascade.policy` | `terminal.cascade.policy` | `derive` | — |
| 16 | `cascade_ordering` | `cascade.ordering` | `terminal.cascade.ordering` | `derive` | — |
| 17 | `accepted_at` | `accepted_at` | `terminal.accepted_at` | `preserve` | **不得**当 `confirmed_at`（J-BP-4b） |
| 18 | `terminal_at` | `terminal_at` | `terminal.terminal_at` | `preserve` | 时序单调 |
| 19 | `committed_at` | `committed_at` | additive | `preserve` | 供 INT 对账（不对外主展示） |
| 20 | `confirmed_at` | `confirmed_at` | `terminal.confirmed_at` + `confirmed_at` | `preserve` | **唯一确认时刻来源**；禁由桥派生 |
| 21 | `fencing_token` | `fencing_token` | `terminal.fencing_token`（可 `null`） | `preserve` | 只读；`D-1` 兼容可 null + reason |
| 22 | `lease_id` | `lease_id` | additive | `preserve` | 不暴露为可操作 lease |
| 23 | `executor_shard_id` | `executor_shard_id` | additive | `preserve` | 不含 agent 身份 |
| 24 | `causation_id` | `causation_id` | additive | `preserve` | 缺失=null，不猜 |
| 25 | `correlation_id` | `correlation_id` | additive | `preserve` | 缺失=null，不猜 |
| 26 | `durable` | `durable`（必须 `true`） | additive | `preserve` | 易失帧 `false` 不得伪装 |
| 27 | `payload` | `payload` | **不投影**（或原样） | `preserve` | 仅非语义扩展；发现第二真相 → `reject` 并升级 |

**计数**：`preserve`=20（1,4,6,7,8,9,10,11,12,17,18,19,20,21,22,23,24,25,26,27）· `rename`=1（5）· `alias`=2（2,3）· `derive`=4（13-16）。合计 27 ✔

---

## 二、`TerminalView` → `/state.terminal`（22 字段）

> TX 草案：`terminal_view.schema.json:20-43`（全 `required`，其中 `transaction_id/terminal_id/terminal_event_id/reason/cause/error_code/forced/accepted_at/terminal_at/confirmed_at/seq/fencing_token` 可为 `null`）。
> BP `spec §3.4.1` 要求的最小集 = `status/integrity/confirmed/confirmed_at/reason/terminal_event_id/scope/cascade` — **是 TX 22 字段的子集** ✔

| # | TX 字段 | BP 面 | 处置 | 备注 |
|---|---|---|---|---|
| 1 | `schema_version` | `terminal.schema_version` | `preserve` | — |
| 2 | `session_id` | `terminal.session_id` | `preserve` | 与 `/state.session_id` 一致 |
| 3 | `status` | `terminal.status` | `preserve` | 五态 `none/pending/confirmed/failed/aborted` |
| 4 | `transaction_id` | `terminal.transaction_id` | `preserve` | 可 null |
| 5 | `terminal_id` | `terminal.terminal_id` | `preserve` | 仅 confirmed 必有 |
| 6 | `terminal_event_id` | `terminal.terminal_event_id` | `preserve` | 仅 confirmed 有；= event_id |
| 7 | `reason` | `terminal.reason` | `preserve` | 仅 confirmed 有 |
| 8 | `cause` | `terminal.cause` | `preserve` | failed 可来自事务 cause |
| 9 | `error_code` | `terminal.error_code` | `preserve` | failed 时 |
| 10 | `forced` | `terminal.forced` | `preserve` | 仅 confirmed 有 |
| 11 | `accepted_at` | `terminal.accepted_at` | `preserve` | 不得当确认 |
| 12 | `terminal_at` | `terminal.terminal_at` | `preserve` | — |
| 13 | `confirmed_at` | `terminal.confirmed_at` | `preserve` | **仅 confirmed+verified 非空**（BP 示例须改） |
| 14 | `seq` | `terminal.seq` | `preserve` | 与事件 seq 一致 |
| 15 | `fencing_token` | `terminal.fencing_token` | `preserve` | 可 null |
| 16 | `scope` | `terminal.scope` | `preserve` | `{kind,digest,targets_total,confirmed,failed,missing}`（D6 批后含 `targets[]`） |
| 17 | `cascade` | `terminal.cascade` | `preserve` | `{policy,ordering,complete}` |
| 18 | `integrity` | `terminal.integrity` | `preserve` | 非 verified 不得 confirmed |
| 19 | `confirmed` | `terminal.confirmed` | `preserve` | 桥**不得自推**（= status∧integrity） |
| 20 | `source` | `terminal.source` | `preserve` | 兼容侧不得冒充 `kernel` confirmed |
| 21 | `stale` | `terminal.stale` | `preserve` | 落后于 `last_event_seq` |
| 22 | `observed_at` | `terminal.observed_at` | `preserve` | 读取时刻 |

**计数**：`preserve`=22，其它 0。**风险**：BP `spec §3.4.1` 把 `terminal.confirmed_at` 写成必填非空——与 TX「仅 confirmed+verified 非空」冲突，**BP-1 必须按 TX 改为 nullable**（见 M-4）。

---

## 三、`SessionStateView` → `/state`（18 字段 + BP 期望的 9 项派生）

> TX 草案：`session_state_view.schema.json:8-27` 全 `required`；无 `title`/`parentID`/`active_message_id`/`updated_at_ms`/顶层 `terminal_reason`/`terminal_event_id`/`executor_*`。

| # | TX 字段 | BP 面（`spec §3.4.1`） | 处置 | 备注 |
|---|---|---|---|---|
| 1 | `schema_version` | `schema_version` | `preserve` | — |
| 2 | `session_id` | `session_id`（+`id`/`sessionID` 别名） | `preserve` | 别名在 `alias` 子项登记 |
| 3 | `state_seq` | `version` / `state_seq` | `alias` | 单调；回退即错误 |
| 4 | `state` | `state` | `preserve` | 五值；兼容归一 `terminal→idle`、`running/stopping→busy` |
| 5 | `active` | `active` | `preserve` | — |
| 6 | `active_executor` | `executor_shard_id` / `executor_pid` | `derive` | 可 null（idle/terminal） |
| 7 | `last_event_seq` | `seq` | `rename` | 「已见最大 durable seq」 |
| 8 | `last_event_id` | additive `last_event_id` | `preserve` | — |
| 9 | `terminal` | `terminal` | `preserve` | 唯一生产者 TX |
| 10 | `terminal_confirmed` | `terminal_confirmed` | `preserve` | = `terminal.confirmed`；不得自推 |
| 11 | `accepted_at` | additive | `preserve` | — |
| 12 | `confirmed_at` | `confirmed_at` | `preserve` | 仅 confirmed 时非空 |
| 13 | `fencing_token` | `fencing_token` | `preserve` | 只读 |
| 14 | `lease_valid` | additive | `preserve` | 仅 `unavailable` 有意义 |
| 15 | `unavailable_reason` | additive | `preserve` | — |
| 16 | `source` | `source` | `preserve` | `kernel|bridge_compat` |
| 17 | `stale` | `stale` | `preserve` | — |
| 18 | `observed_at` | `observed_at` + 派生 `updated_at_ms` | `preserve` + `derive` | BP 的 `updated_at_ms`（epoch ms）由 `observed_at` 解析派生；解析失败 → `null+reason` |

**BP 期望但 TX 草案无的 5 项**：

| BP 字段 | TX 有无 | 处置草案 | reason / 升级路径 |
|---|---|---|---|
| `terminal_reason`（顶层） | 无（仅 `terminal.reason`） | `derive` | 从 `terminal.reason` 派生；`status != confirmed` → `null` |
| `terminal_event_id`（顶层） | 无（仅 `terminal.terminal_event_id`） | `derive` | 同上 |
| `executor_shard_id`/`executor_pid`（顶层） | 隐含于 `active_executor` | `derive` | `active_executor = null` → `null` |
| `active_message_id` | **无** | `unsupported`（`kernel_contract_absent`） | `null` + reason；**或** V2 additive 申请（M-10） |
| `title` / `parentID` | **无** | `unsupported`（`kernel_contract_absent`） | `null` + reason；**或** V2 additive / 由 `GET /session` 读模型补（M-11/M-12） |

**计数**：`preserve`=15 · `alias`=1 · `rename`=1 · `derive`=1（+ 3 个 BP-only 派生项单列）· `unsupported`=3（BP-only 字段，不计入 TX 18）✔

---

## 四、message / part → 原生面（**UNCLASSIFIED=10**，阻断 BP-1）

BP `spec §3.4.3` 期望 10 项，但 **TX V2 包无 message/part 契约**（`V2_PACKAGE.md §二` 十项交付全为 terminal 族）：

| # | BP 期望字段 | TX V2 契约 | 处置 | 说明 |
|---|---|---|---|---|
| 1 | `message_id` | 无 | `UNCLASSIFIED(no_v2_contract)` | 现行旧投影 `id`（`u0_kernel_adapter.py:1445-1489`） |
| 2 | `role` | 无 | `UNCLASSIFIED` | 现行 `type`（同处） |
| 3 | `seq`（消息级） | 无 | `UNCLASSIFIED` | 现行投影**无 seq**（仅 `time`） |
| 4 | `created_at_ms` | 无 | `UNCLASSIFIED` | 现行 `time`（`info.time`）原样透传 |
| 5 | `parts[].part_id` | 无 | `UNCLASSIFIED` | 现行 `content[]` 元素无统一 `part_id` |
| 6 | `parts[].seq` | 无 | `UNCLASSIFIED` | 同上 |
| 7 | `parts[].type` | 无 | `UNCLASSIFIED` | 现行 `content[].type` |
| 8 | `parts[].data` | 无 | `UNCLASSIFIED` | 现行 `content[]` 各字段平铺 |
| 9 | 未知 part type | 无 | `UNCLASSIFIED` | 现行无 `unmapped_parts` 计数 |
| 10 | `next_cursor` | 无 | `UNCLASSIFIED` | 现行无游标（全量） |

**结论**：BP-5 的"原生 messages/parts + after_seq"**没有冻结契约可依**。三条合法路径（须 PL/V2 选择，BP prep 不裁）：
- (a) 以核读模型 `/session/{id}/message` 的现有形状为权威，BP 只加 `after_seq/limit` 与 `next_cursor`（需核契约记录）；
- (b) BP 自定 native 形状 → 走 s0601 新增契约（V2/V3 扩展）；
- (c) 原生面暂缺，`/api/session/{id}/message` 维持旧数组 + additive `seq`（`degraded=no_native_message`）——**须显式降级，不得假绿**。

---

## 五、事件类型级映射（跨字段，供 BP-1 §3.6 表）

| 核原生 type | 兼容 type | 原生面 | 现有 U0 行为 | 处置 |
|---|---|---|---|---|
| `session.created` | 同名 | 保留 | 原样透传（含 `info`） | `preserve` ✔ |
| `session.status` | 同名 | 保留 | 重建为 `{sessionID,status}`（`u0_kernel_adapter.py:2375-2384`） | `preserve` + additive `version/seq`（待补） |
| `session.idle` | `session.status(idle)` | 保留 | 重建，仅 `sessionID/status`（`:2365-2374`） | `rename` + additive `terminal`（BP-3） |
| `session.terminal` | `session.idle` + `terminal` | 保留 | **无处理**（`return [event]`，`:2389`） | `rename` + additive（BP-3） |
| `message.user` | 同名 | 保留 | 透传 | `preserve` |
| `message.assistant` | `session.next.step.ended` | 保留 | 由 `step-finish` part 派生（`:2284-2299`） | `derive`（已存在，需核对字段） |
| `part.text` / `part.text.delta` | `session.next.text.*` | 保留 | 已映射（`:2143-2167`、`:2317-2343`） | `preserve` |
| `tool.call` / `tool.result` | `session.next.tool.*` | 保留 | 由 tool part state 派生（`:2194-2262`） | `derive`（已存在） |
| `permission.asked`/`question.asked` | `*.v2.asked` | 保留（旧核） | 已映射（`:2103-2140`） | `preserve`；新核 501 |
| 未知 type | 原样 | 原样 | `return [event]` | `preserve` + `unknown_type` 计数（BP-1） |

> ⚠️ **双收口风险**：若新核同时发 `session.idle` 与 `session.terminal`，兼容面会出现两次"回合完成"（`session.status(idle)` ×1 + `session.idle` ×1）。BP-3 必须显式择一（建议：**有 terminal 时不再由 `session.idle` 收口**，并在 `checklist` 加断言）。

---

## 六、不一致登记（M-1..M-13，交 PL / V2 / V3）

> 这些是 **TX 草案 vs BP spec v2 的契约漂移**，不是实现缺陷。按主 spec §16.3「TX 契约 → BP 适配；若兼容要求迫使 TX 泄漏投影细节 ⇒ 升级 V3」。

| id | 不一致 | 证据 | 影响 | 建议处置（不代裁） |
|---|---|---|---|---|
| **M-1** | TX `TerminalEvent` 的 27 字段全为**顶层键**且 `additionalProperties:false`（`data` 包裹会被拒），BP 假设 `{data:{...}}` 信封 | `terminal_event.schema.json:6-7,14-42`；BP `spec §3.2/§3.4.2` | BP 无法同时满足两种形状 | BP 按 TX 顶层形状投影；native SSE `data:` 行内即 TX 对象；**V3-D4.1 记录** |
| **M-2** | TX 无 `appended_at_ms` | `terminal_event.schema.json` required 列表（27 项，无该字段） | BP `confirmed_at = appended_at_ms` 的公式**失效** | 改用 TX `confirmed_at`（本来就是落账确认时刻）；删 BP 派生公式 |
| **M-3** | TX 无 `terminal_seq` / `interrupt_id` / `final_message_id` / `failed_shard_id` / `error_details` | 同上 | BP `spec §3.4.2` 示例中 5 字段**不可投影** | `unsupported` + `null` + reason；**或** V2 additive 申请（D6 已开 additive 先例） |
| **M-4** | TX `TerminalView.confirmed_at` nullable（仅 confirmed+verified 非空）；BP 示例写死为必有 | `terminal_view.schema.json:20-43` + TX `spec §4.8.4` | BP 契约测试若按示例断言 → 恒红/假绿 | BP-1 按 TX nullable 改写；断言用"status=confirmed ⇒ 非空" |
| **M-5** | TX 无 message/part 契约 | `V2_PACKAGE.md §二` | 10 项 `UNCLASSIFIED` → **BP-1 门不过** | 见 §四 (a)(b)(c) 三选一 |
| **M-6** | TX `SessionStateView` 无 `active_message_id` | `session_state_view.schema.json:8-27` | BP `/state` 字段缺一项 | `null+reason` 或 V2 additive |
| **M-7** | TX `SessionStateView` 无 `title`/`parentID` | 同上 | BP `/state` 缺两项（集群树需要） | `null+reason`，或由 `GET /session` 读模型补（**不得桥自造**） |
| **M-8** | BP 期望 `updated_at_ms`（epoch），TX 给 `observed_at`（ISO 字符串） | 同上 | 单位/格式不一致 | `derive`（解析 ISO）+ 失败 `null+reason`；或 V2 加 `updated_at_ms` |
| **M-9** | BP 期望顶层 `terminal_reason`/`terminal_event_id`/`executor_*`，TX 仅嵌套 | TX `terminal`/`active_executor` | 易在桥侧复制粘贴成第二真相 | 只在投影层 `derive`，**不得持久化**；谓"投影派生非真值" |
| **M-10** | BP `spec §3.4.2` 的 `actor/state`（归因）无 TX 来源 | TX `TerminalEvent` 无 actor/state | BP 无法给 `attribution_unavailable` 之外的答案 | `null + attribution_unavailable:true`（BP spec 已允许）；不猜 |
| **M-11** | BP `spec §3.4.2` 的 Event 级 `scope{counts}`/`cascade{complete}` 不在 TX Event（只在 View） | TX Event 仅 `scope_kind/scope_digest/cascade_policy/cascade_ordering` | 事件面无法独立给计数 | 事件面 `unsupported` + reason「counts only in TerminalView」；读出 `/state` 取 |
| **M-12** | TX `TerminalEvent.payload` 语义边界「仅非语义扩展」但 schema 无约束 | `terminal_event.schema.json:323` 对应 spec 行 | 有第二真相入口风险 | BP 投影时对 `payload` 做**保留名黑名单**检查（同 TX 校验器思路） |
| **M-13** | BP `spec §3.2` 的 `type` 版本后缀剥离（`.vN`）在 TX 草案无版本后缀 | TX `type` 为 literal `session.terminal` | 规则冗余但不冲突 | `preserve`；`source_type` 仅当出现后缀才写 |

---

## 七、风险项（会丢字段 / 不可投影 / 假绿）

| # | 风险 | 依据 | 必须显式化 |
|---|---|---|---|
| R-1 | **信封整体丢失**（seq/durable/fencing/schema_version） | `u0_kernel_adapter.py:2098-2100` | BP-1 必须先补信封保留，否则原生面"字段不丢"无法成立 |
| R-2 | **`confirmed_at` 来源漂移**（abort `confirmedAt` / busy 轮询 vs 核 terminal `confirmed_at`） | `u0_kernel_adapter.py:1399-1425`；`u0_governance_consumer.py:2685-2716` | BP-3 断言"`confirmed_at` 只来自 terminal 事件"；否则是 L-2 乐观终止 |
| R-3 | **形状假设错位**（扁平 vs `data.*`） | M-1 | BP-1 冻结前不做实现 |
| R-4 | **nullable 误用** | M-4 | 契约测试按 TX nullable 写 |
| R-5 | **桥侧缓存无 source 标签**（message 5s TTL；读合流 500ms） | `u0_http_bridge.py:2972-2973, 4077-4089, 3273-3278`；`u0_capacity_params.py:149` | J-BP-1 要求 `source=kernel`+TTL；BP-5/6 需标 `stale` |
| R-6 | **delta 有界丢弃** vs "无漏" | `u0_http_bridge.py:1969-1984` | 原生面 replays 与 drop 语义分开登记（`dropped_deltas`） |
| R-7 | **message/part 无契约** | M-5 | BP-1 门 |
| R-8 | **双收口**（idle + terminal 同时到达） | §五 注 | BP-3 断言"只收口一次" |
| R-9 | **`UNCLASSIFIED` 现任=10** | §四 | 按 `spec §3.1`：BP-1 `FAIL` 直到消除 |

---

## 八、本草案的边界（不得误读）

1. **不是**"兼容已不破"：本表只做字段处置，兼容回归属 BP-7。
2. **不是**"字段不丢已证明"：处置覆盖 ≠ 运行期不丢（无运行期观测）。
3. **不是**契约冻结：TX V2 `BLOCKED`，本表随 TX 冻结回填。
4. **不写 public/**：本表只提案；落地须 s0601 + V2/V3 + Geass。
5. **独立复核**：字段计数与 TX required 集合由独立盲复核叶 `ses_e219c3044ffe3umMFSuM67CbZk` 机械复算（27/22/18 与 `additionalProperties:false` 均 SUPPORTED）；**复核不覆盖**"处置选择是否正确"（那属 BP-1 设计 + GN-004 审查）。

---

## 九、裁决后状态（2026-11-15 追加，不改上文）

- **V3-D4.1 = A（人类已批）**：信封按 **TX 顶层对象 + 桥只加帧头**。→ 本文件 **M-1 / M-2 的"BP 假设 `{data}`"部分作废**（历史保留）；`confirmed_at` 仍只能取 TX `confirmed_at`（该结论不变）。
- **V3-D2 = A**：`fencing_token` 允许 `null + reason=not_projected`（M 系列不改）。
- **落地版本**：字段处置与计数已固化进 `../mapping/mapping_table.json`（v1.0.0，单一真源）；本文件转为**过程证据**。
- **仍未解**：M-5（message/part 无契约 → B-3）、B-5（`status=none` 仍要求 `scope.targets>=1`）——见 `../v3/decision_record.md §八`。

---

## 十、V3 裁决后的风险重判（2026-11-15 追加；不改上文）

> 口径：V3 = A（人类已批）；V2 = `awaiting_human`（public 零写入）。逐条判 **已消除 / 部分缓解 / 仍在**，并给下一步归属。

| # | 原风险 | 重判 | 理由 / 下一步 |
|---|---|---|---|
| **R-1** | 信封整体丢失（seq/durable/fencing/schema_version） | **仍在** | V3-D4.1 只定"顶层 + 帧头"，**未**恢复信封；BP-3 必须新增 `_mk_native_event`（禁改 `_mk_mapped_event`） |
| **R-2** | `confirmed_at` 来源漂移（abort/busy-poll vs TX） | **仍在** | V3 未裁该来源；`C-12` 标"待定"；BP-3 断言"只取 TX `confirmed_at`" |
| **R-3** | 形状假设错位（`{data}` vs 顶层） | **已消除（裁决层）** | V3-D4.1=A：SSE `data:` 内 = TX 顶层对象；BP spec 的 `{data}` 假设作废（历史保留）。实现仍须按此写 |
| **R-4** | nullable 误用 | **部分缓解** | V2-D5「全 required + 可空显式 null」+ golden 已按 TX nullable 构造/校验；但实现侧仍可能补默认值 → BP-2 契约测试守住 |
| **R-5** | 桥侧缓存无 `source` 标签（message 5s / 读合流 500ms） | **仍在** | V3-D4 只定路由，未涉缓存；BP-5/6 需加 `source=kernel`+`cached_at_ms` 或旁路 |
| **R-6** | delta 有界丢弃 vs "无漏" | **仍在** | V3 未改丢弃策略；native replay 必须显式 `dropped_deltas`，不得把丢弃说成"无漏" |
| **R-7** | message/part 无契约 | **仍在** | V2=`awaiting_human` 且只含 terminal 族；B-3（10 项 `unsupported`）未解 |
| **R-8** | 双收口（idle + terminal 同时到） | **仍在** | V3-D4.1 只定信封，未定收口择一；BP-3 须断言"只收口一次"（RF-12） |
| **R-9** | `UNCLASSIFIED` 现任 = 10 | **已消除（表级）** | 映射表把 10 项记 `unsupported`+`reason`，`unclassified=0`；**但能力缺口仍在**（=B-3），不得把"有处置"读成"可投影" |
| **R-10（新）** | `status=none` 仍要求 `scope.targets>=1`（M-14/B-5） | **新增** | TX schema 事实（已由 golden 触发）；`/state` 无终止时如何填 scope 需 TX/V2 澄清；不得自造 scope |

**汇总**：已消除 **2**（R-3、R-9）；部分缓解 **1**（R-4）；仍在 **6**（R-1/R-2/R-5/R-6/R-7/R-8）；新增 **1**（R-10）。

**红线**：以上"已消除"均指**裁决层**，不等于实现已正确；任何产品级结论仍 `未证明`。
