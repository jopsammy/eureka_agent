# F701-a BP-1 映射表 v1（消费者面）

> **生成器**：`build_mapping_table.py`（单一真源；本文件由脚本生成，勿手改）
> **状态**：draft-v1 · V2=awaiting_human（2026-11-15）· public 未落盘 ⇒ 契约未冻结
> **注意**：V2 = `awaiting_human`，且 `public/schema/terminal/**` **未落盘** ⇒ **契约未冻结**；本表为 **draft-v1**。

## 〇、处置词表（8 值；D-4 = `additive` 第 8 值）

| 处置 | 定义 |
|---|---|
| `preserve` | 原值搬到目标字段 |
| `rename` | 同值改键名 |
| `alias` | 同值双键（兼容窗口） |
| `derive` | 由源字段计算/重组 |
| `additive` | TX 新增、legacy 无对应字段（D-4 新增第 8 值；bridge 侧 additive 透传，不替换旧字段） |
| `drop-with-null+reason` | 兼容视图可不投影，但必须 null + reason；原生必须保留 |
| `reject` | 非法/不支持，显式错误 |
| `unsupported` | 能力/契约缺失，显式 unsupported + reason（不得假成功） |

> **D-4 登记**：`additive` 定义为「TX 新增、legacy 无对应字段」，用于 bridge 侧 additive 透传（不替换旧字段）。owner=BP，不计失败，不阻塞 CP5b（详见 `subs/F701-a-BP/checklist.md` 的 deviation 表）。

## 一、消费者面统计（`surface=consumer`）

| 指标 | 值 |
|---|---:|
| 字段行数 | 103 |
| native 有目标 | 92 |
| compat 有目标 | 89 |
| compat 置 null + reason | 14 |
| nullable | 48 |
| UNCLASSIFIED | 0 |

### 处置分布（consumer）

| 处置 | 数量 |
|---|---:|
| `additive` | 2 |
| `alias` | 7 |
| `derive` | 13 |
| `drop-with-null+reason` | 1 |
| `preserve` | 65 |
| `reject` | 0 |
| `rename` | 2 |
| `unsupported` | 13 |

### 内部面（`surface=internal`，不投影给消费者）

| 处置 | 数量 |
|---|---:|
| `drop-with-null+reason` | 38 |

> 内部面 = `TerminationRequest`（12）+ `TerminalTransaction`（26）；**不是丢字段**——它们不在桥投影面，消费者只经 `TerminalView`/`TerminalEvent` 观察。

## 二、不变量（映射断言）

| id | 不变量 | 红先证 | 依据 |
|---|---|---|---|
| INV-1 | 兼容视图不得静默丢字段：缺失必须 compat_target=null 且有 reason | RF-1 | J-BP-4 / BP §3.5 |
| INV-2 | idle 不得蕴含 terminal：session.idle / session.status(idle) 不能推出 terminal.status=confirmed | RF-2 | J-BP-4a / L-3 |
| INV-3 | accepted ≠ confirmed：confirmed_at 只取终止事件落账确认时刻 | RF-3 | J-BP-4b / TX §4.8.3 |
| INV-4 | idle_confirm（f39 product receipt）不得作为 native confirmed 依据（C-1） | RF-4 | V2-PACKAGE Q3 C-1 |
| INV-5 | 单一核真相：桥不写第二库/第二表；缓存仅 source=kernel + TTL | RF-5 | J-BP-1 / V3-D1 |
| INV-6 | terminal_event_id / terminal_id / seq 在两视图同值，不得各自生成 | RF-6 | BP §2.3 |
| INV-7 | terminal_confirmed 只能 = terminal.confirmed（=status∧integrity），桥不得自推 | RF-2 | BP §3.4.1 |
| INV-8 | after_seq 严格大于；同一 event_id 幂等 | RF-7 | J-BP-5b |
| INV-9 | 默认 compat；native opt-in；回退不改变旧语义 | RF-8 | V3-D5 |
| INV-10 | children/list 直连核；桥不建第二树路径 | RF-9 | V3-D1 |

## 三、阻塞与未决（B-1..B-4）

| id | 阻塞 | 影响 | 归属 |
|---|---|---|---|
| B-1 | public/schema/terminal/** 未落盘（治理不可达） | 契约冻结 / FC-BP-2..8 实现 | Geass/s0601 |
| B-2 | 核事件 seq 未证（非 terminal 事件的 replay 依赖） | FC-BP-4 全事件 replay | MB-3/TX-2 |
| B-3 | message/part 无 V2 契约（10 项 unsupported） | FC-BP-5 原生形状 / after_seq | PL/V2 |
| B-4 | readmodel 缺 fencing_token/executor_*/active_message_id（F701 note F-6） | /state 字段完整性 | F701 A0-ARCH |
| B-5 | status=none 仍要求 scope.targets>=1（M-14） | /state 无终止时的 scope 占位语义 | TX/V2 |
| B-6 | 核 children 端点有无未证（cherry 已直连 /session/{id}/children） | V3-D1 降级形态 | MB-3/核 |
| B-7 | EUREKA_BRIDGE_SEMANTICS 不存在（预期的 native 开关） | native opt-in 实现前置 | BP-2 + PL 登记 |

## 四、字段行（consumer 面）

| id | 对象 | 源字段 | native | compat | 处置 | 类型 | 可空 | 消费者 | 备注 |
|---|---|---|---|---|---|---|---|---|---|
| TE-01 | TerminalEvent | `schema_version` | `schema_version` | `terminal.schema_version` | `preserve` | string | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-02 | TerminalEvent | `event_id` | `event_id` | `id + terminal.event_id` | `alias` | string | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-03 | TerminalEvent | `aggregate_id` | `aggregate_id` | `sessionID` | `alias` | string | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-04 | TerminalEvent | `seq` | `seq` | `seq + terminal.seq` | `preserve` | integer | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-05 | TerminalEvent | `type` | `type` | `type + source_type` | `rename` | string(literal) | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-06 | TerminalEvent | `terminal_id` | `terminal_id` | `terminal.terminal_id` | `preserve` | string | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-07 | TerminalEvent | `transaction_id` | `transaction_id` | `terminal.transaction_id` | `preserve` | string | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-08 | TerminalEvent | `idempotency_key` | `idempotency_key` | `terminal.idempotency_key` | `preserve` | string | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-09 | TerminalEvent | `reason` | `reason` | `terminal.reason + terminal_reason` | `preserve` | enum | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-10 | TerminalEvent | `cause` | `cause` | `terminal.cause` | `preserve` | string | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-11 | TerminalEvent | `error_code` | `error_code` | `terminal.error_code + error.code` | `preserve` | string|null | 是 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-12 | TerminalEvent | `forced` | `forced` | `terminal.forced` | `preserve` | boolean | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-13 | TerminalEvent | `scope_kind` | `scope_kind` | `terminal.scope.kind` | `derive` | enum | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-14 | TerminalEvent | `scope_digest` | `scope_digest` | `terminal.scope.digest` | `derive` | string | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-15 | TerminalEvent | `cascade_policy` | `cascade_policy` | `terminal.cascade.policy` | `derive` | enum | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-16 | TerminalEvent | `cascade_ordering` | `cascade_ordering` | `terminal.cascade.ordering` | `derive` | enum | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-17 | TerminalEvent | `accepted_at` | `accepted_at` | `terminal.accepted_at` | `preserve` | timestamp | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-18 | TerminalEvent | `terminal_at` | `terminal_at` | `terminal.terminal_at` | `preserve` | timestamp | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-19 | TerminalEvent | `committed_at` | `committed_at` | `terminal.committed_at` | `preserve` | timestamp | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-20 | TerminalEvent | `confirmed_at` | `confirmed_at` | `terminal.confirmed_at + confirmed_at` | `preserve` | timestamp | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-21 | TerminalEvent | `fencing_token` | `fencing_token` | `terminal.fencing_token` | `preserve` | integer | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-22 | TerminalEvent | `lease_id` | `lease_id` | `terminal.lease_id` | `preserve` | string | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-23 | TerminalEvent | `executor_shard_id` | `executor_shard_id` | `terminal.executor_shard_id` | `preserve` | string | 是 | cherry:C-01,cherry:C-03,IS,INT | PATCH I-7：TX schema 允许 null（spec §4.8.3 可空=是）→ nullable=true；另见 B-4（readmodel 缺列时 null+reason=not_projected） |
| TE-24 | TerminalEvent | `causation_id` | `causation_id` | `terminal.causation_id` | `preserve` | string | 否 | cherry:C-01,cherry:C-03,IS,INT | PATCH I-7：TX schema 不可空（required+string）→ nullable=false；conflict=E-9 待 V2 裁（若核不恒提供，则该 required 过强） |
| TE-25 | TerminalEvent | `correlation_id` | `correlation_id` | `terminal.correlation_id` | `preserve` | string | 否 | cherry:C-01,cherry:C-03,IS,INT | PATCH I-7：TX schema 不可空（required+string）→ nullable=false；conflict=E-9 待 V2 裁（同上） |
| TE-26 | TerminalEvent | `durable` | `durable` | `terminal.durable` | `preserve` | boolean(true) | 否 | cherry:C-01,cherry:C-03,IS,INT | compat 侧 terminal.* 为 additive 对象；type 由 session.terminal→session.idle 并保 source_type |
| TE-27 | TerminalEvent | `payload` | `payload` | `null`+payload_not_projected_to_compat | `drop-with-null+reason` | object|null | 是 | cherry:C-01,cherry:C-03,IS,INT | payload 仅非语义扩展；兼容面不投影（原生保留）。若发现第二真相 = reject |
| TV-01 | TerminalView | `schema_version` | `schema_version` | `terminal.schema_version` | `preserve` | string | 否 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-02 | TerminalView | `session_id` | `session_id` | `terminal.session_id` | `preserve` | string | 否 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-03 | TerminalView | `status` | `status` | `terminal.status` | `preserve` | enum(none|pending|confirmed|failed|aborted) | 否 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-04 | TerminalView | `transaction_id` | `transaction_id` | `terminal.transaction_id` | `preserve` | string|null | 是 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-05 | TerminalView | `terminal_id` | `terminal_id` | `terminal.terminal_id` | `preserve` | string|null | 是 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-06 | TerminalView | `terminal_event_id` | `terminal_event_id` | `terminal.terminal_event_id` | `preserve` | string|null | 是 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-07 | TerminalView | `reason` | `reason` | `terminal.reason` | `preserve` | enum|null | 是 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-08 | TerminalView | `cause` | `cause` | `terminal.cause` | `preserve` | string|null | 是 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-09 | TerminalView | `error_code` | `error_code` | `terminal.error_code` | `preserve` | string|null | 是 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-10 | TerminalView | `forced` | `forced` | `terminal.forced` | `preserve` | boolean|null | 是 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-11 | TerminalView | `accepted_at` | `accepted_at` | `terminal.accepted_at` | `preserve` | timestamp|null | 是 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-12 | TerminalView | `terminal_at` | `terminal_at` | `terminal.terminal_at` | `preserve` | timestamp|null | 是 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-13 | TerminalView | `confirmed_at` | `confirmed_at` | `terminal.confirmed_at` | `preserve` | timestamp|null | 是 | IS,INT,new:state | 仅 status=confirmed ∧ integrity=verified 非空；不得用 accepted_at 顶替 |
| TV-14 | TerminalView | `seq` | `seq` | `terminal.seq` | `preserve` | integer|null | 是 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-15 | TerminalView | `fencing_token` | `fencing_token` | `terminal.fencing_token` | `preserve` | integer|null | 是 | IS,INT,new:state | V3-D2：核 readmodel 缺列时允许 null + reason=not_projected（原生字段仍在） |
| TV-16 | TerminalView | `scope` | `scope` | `terminal.scope` | `preserve` | object{kind,digest,targets_total,confirmed,failed,missing,targets[]} | 否 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-17 | TerminalView | `cascade` | `cascade` | `terminal.cascade` | `preserve` | object{policy,ordering,complete} | 否 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-18 | TerminalView | `integrity` | `integrity` | `terminal.integrity` | `preserve` | enum(verified|unverified|corrupt) | 否 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-19 | TerminalView | `confirmed` | `confirmed` | `terminal.confirmed` | `preserve` | boolean | 否 | IS,INT,new:state | = status==confirmed ∧ integrity==verified；桥不得自推 |
| TV-20 | TerminalView | `source` | `source` | `terminal.source` | `preserve` | enum(kernel|bridge_compat) | 否 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-21 | TerminalView | `stale` | `stale` | `terminal.stale` | `preserve` | boolean | 否 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-22 | TerminalView | `observed_at` | `observed_at` | `terminal.observed_at` | `preserve` | timestamp | 否 | IS,INT,new:state | TX 可空字段：显式 null；桥不得补造 |
| TV-S1 | TerminalView | `scope.targets[]` | `scope.targets[]` | `terminal.scope.targets[]` | `preserve` | array<{id,status}> | 否 | IS,INT | V2-D6：required（逐目标状态） |
| TV-S2 | TerminalView | `cascade.complete` | `cascade.complete` | `terminal.cascade.complete` | `preserve` | boolean | 否 | IS,INT | cascade 未完成时 confirmed 允许 failed/missing=0 |
| SS-01 | SessionStateView | `schema_version` | `schema_version` | `schema_version` | `preserve` | string | 否 | IS,INT,new:state | 同一 schema_version |
| SS-02 | SessionStateView | `session_id` | `session_id` | `session_id` | `preserve` | string | 否 | IS,INT,new:state | 兼容别名 id/sessionID（alias 子行 SS-A1/A2） |
| SS-03 | SessionStateView | `state_seq` | `state_seq` | `state_seq` | `alias` | integer | 否 | IS,INT,new:state | BP 面另名 version/state_seq |
| SS-04 | SessionStateView | `state` | `state` | `state` | `preserve` | enum(idle|running|stopping|terminal|unavailable) | 否 | IS,INT,new:state | compat 归一：terminal→idle；running/stopping→busy（只改 compat 值，不改原生） |
| SS-05 | SessionStateView | `active` | `active` | `active` | `preserve` | boolean | 否 | IS,INT,new:state | 是否有 active executor |
| SS-06 | SessionStateView | `active_executor` | `active_executor` | `active_executor` | `derive` | object|null | 是 | IS,INT,new:state | 派生 executor_shard_id/executor_pid（SS-D1/D2） |
| SS-07 | SessionStateView | `last_event_seq` | `last_event_seq` | `last_event_seq` | `rename` | integer | 否 | IS,INT,new:state | BP 面名 seq |
| SS-08 | SessionStateView | `last_event_id` | `last_event_id` | `last_event_id` | `preserve` | string|null | 是 | IS,INT,new:state | — |
| SS-09 | SessionStateView | `terminal` | `terminal` | `terminal` | `preserve` | TerminalView | 否 | IS,INT,new:state | 无终止时 status=none（不得省略） |
| SS-10 | SessionStateView | `terminal_confirmed` | `terminal_confirmed` | `terminal_confirmed` | `preserve` | boolean | 否 | IS,INT,new:state | = terminal.confirmed；桥不得自推 |
| SS-11 | SessionStateView | `accepted_at` | `accepted_at` | `accepted_at` | `preserve` | timestamp|null | 是 | IS,INT,new:state | 不得当 confirmed |
| SS-12 | SessionStateView | `confirmed_at` | `confirmed_at` | `confirmed_at` | `preserve` | timestamp|null | 是 | IS,INT,new:state | 仅 confirmed 非空 |
| SS-13 | SessionStateView | `fencing_token` | `fencing_token` | `fencing_token` | `preserve` | integer | 否 | IS,INT,new:state | V3-D2：readmodel 缺列时 null+reason=not_projected |
| SS-14 | SessionStateView | `lease_valid` | `lease_valid` | `lease_valid` | `preserve` | boolean | 否 | IS,INT,new:state | — |
| SS-15 | SessionStateView | `unavailable_reason` | `unavailable_reason` | `unavailable_reason` | `preserve` | string|null | 是 | IS,INT,new:state | — |
| SS-16 | SessionStateView | `source` | `source` | `source` | `preserve` | enum(kernel|bridge_compat) | 否 | IS,INT,new:state | 兼容视图不得冒充 kernel confirmed |
| SS-17 | SessionStateView | `stale` | `stale` | `stale` | `preserve` | boolean | 否 | IS,INT,new:state | — |
| SS-18 | SessionStateView | `observed_at` | `observed_at` | `observed_at` | `preserve` | timestamp | 否 | IS,INT,new:state | 派生 updated_at_ms（SS-D5） |
| SS-A1 | SessionStateView | `session_id` | `id` | `id` | `alias` | derived | 是 | IS,INT,new:state | 兼容旧 GET /session/{id} 形状 |
| SS-A2 | SessionStateView | `session_id` | `sessionID` | `sessionID` | `alias` | derived | 是 | IS,INT,new:state | 旧消费者键 |
| SS-D1 | SessionStateView | `active_executor` | `executor_shard_id` | `executor_shard_id` | `derive` | derived | 是 | IS,INT,new:state | active_executor 为 null → null |
| SS-D2 | SessionStateView | `active_executor` | `executor_pid` | `executor_pid` | `derive` | derived | 是 | IS,INT,new:state | 同上 |
| SS-D3 | SessionStateView | `terminal` | `terminal_reason` | `terminal_reason` | `derive` | derived | 是 | IS,INT,new:state | = terminal.reason；非 confirmed → null |
| SS-D4 | SessionStateView | `terminal` | `terminal_event_id` | `terminal_event_id` | `derive` | derived | 是 | IS,INT,new:state | = terminal.terminal_event_id |
| SS-D5 | SessionStateView | `observed_at` | `updated_at_ms` | `updated_at_ms` | `derive` | derived | 是 | IS,INT,new:state | ISO→epoch ms；解析失败 null+reason |
| SS-A3 | SessionStateView | `state_seq` | `version` | `version` | `alias` | derived | 是 | IS,INT,new:state | 旧消费者/IS 惯用名 |
| SS-U1 | SessionStateView | `active_message_id` | `active_message_id` | `null`+not_in_v2_contract | `unsupported` | any | 是 | IS,INT,new:state | V2 契约无此字段；readmodel 亦缺（F701 note F-6） |
| SS-U2 | SessionStateView | `title` | `title` | `null`+not_in_v2_contract | `unsupported` | any | 是 | IS,INT,new:state | V2 契约无；由 session.created/list 读模型提供，/state 不造 |
| SS-U3 | SessionStateView | `parentID` | `parentID` | `null`+not_in_v2_contract | `unsupported` | any | 是 | IS,INT,new:state | V2 契约无；由 session.created/list 读模型提供，/state 不造 |
| MS-01 | message | `message_id` | — | `null`+no_message_contract_in_v2 | `unsupported` | any | 是 | cherry:C-08,INT | V2 未冻结 message/part 契约；原生形状待 V2 扩展或降级（见 decision_record B-3） |
| MS-02 | message | `role` | — | `null`+no_message_contract_in_v2 | `unsupported` | any | 是 | cherry:C-08,INT | V2 未冻结 message/part 契约；原生形状待 V2 扩展或降级（见 decision_record B-3） |
| MS-03 | message | `seq` | — | `null`+no_message_contract_in_v2 | `unsupported` | any | 是 | cherry:C-08,INT | V2 未冻结 message/part 契约；原生形状待 V2 扩展或降级（见 decision_record B-3） |
| MS-04 | message | `created_at_ms` | — | `null`+no_message_contract_in_v2 | `unsupported` | any | 是 | cherry:C-08,INT | V2 未冻结 message/part 契约；原生形状待 V2 扩展或降级（见 decision_record B-3） |
| MS-05 | message | `parts[].part_id` | — | `null`+no_message_contract_in_v2 | `unsupported` | any | 是 | cherry:C-08,INT | V2 未冻结 message/part 契约；原生形状待 V2 扩展或降级（见 decision_record B-3） |
| MS-06 | message | `parts[].seq` | — | `null`+no_message_contract_in_v2 | `unsupported` | any | 是 | cherry:C-08,INT | V2 未冻结 message/part 契约；原生形状待 V2 扩展或降级（见 decision_record B-3） |
| MS-07 | message | `parts[].type` | — | `null`+no_message_contract_in_v2 | `unsupported` | any | 是 | cherry:C-08,INT | V2 未冻结 message/part 契约；原生形状待 V2 扩展或降级（见 decision_record B-3） |
| MS-08 | message | `parts[].data` | — | `null`+no_message_contract_in_v2 | `unsupported` | any | 是 | cherry:C-08,INT | V2 未冻结 message/part 契约；原生形状待 V2 扩展或降级（见 decision_record B-3） |
| MS-09 | message | `unmapped_parts` | — | `null`+no_message_contract_in_v2 | `unsupported` | any | 是 | cherry:C-08,INT | V2 未冻结 message/part 契约；原生形状待 V2 扩展或降级（见 decision_record B-3） |
| MS-10 | message | `next_cursor` | — | `null`+no_message_contract_in_v2 | `unsupported` | any | 是 | cherry:C-08,INT | V2 未冻结 message/part 契约；原生形状待 V2 扩展或降级（见 decision_record B-3） |
| BR-01 | bridge_event:session.status | `sessionID` | `sessionID` | `sessionID` | `preserve` | string | 否 | cherry:C-01,cherry:C-02,cherry:C-03 | 兼容/原生同名；status 值归一仅 compat |
| BR-02 | bridge_event:session.status | `status` | `status` | `status` | `preserve` | string | 否 | cherry:C-01,cherry:C-02,cherry:C-03 | 原生保留核原值；compat 归一 busy/idle |
| BR-03 | bridge_event:session.status | `version(可选)` | `version` | `version` | `additive` | integer | 是 | cherry:C-01,cherry:C-02,cherry:C-03 | 核提供则 additive 透传；不伪造 |
| BR-04 | bridge_event:session.idle | `sessionID` | `sessionID` | `sessionID` | `preserve` | string | 否 | cherry:C-01,cherry:C-02,cherry:C-03 | 回合终态信号；**不得**据此推断 terminal |
| BR-05 | bridge_event:session.idle | `terminal(核未提供)` | — | `terminal` | `additive` | object|null | 是 | cherry:C-01,cherry:C-02,cherry:C-03 | 只有核在 session.idle 上携带 terminal 时才 additive；当前核不携带 ⇒ null+reason |
| BR-06 | bridge_event:session.terminal | `sessionID` | `aggregate_id` | `sessionID` | `alias` | string | 否 | cherry:C-01,cherry:C-02,cherry:C-03 | 新核终止事件；compat 映射为 session.idle + terminal additive |
| BR-07 | bridge_event:session.created | `info/title/parentID` | `session.created` | `session.created` | `preserve` | object | 是 | cherry:C-01,cherry:C-02,cherry:C-03 | 出生/委派锚；info 不得丢 |
| BR-08 | bridge_event:permission.asked | `id/sessionID/permission/patterns` | `permission.v2.asked` | `permission.v2.asked` | `preserve` | object | 否 | cherry:C-01,cherry:C-02,cherry:C-03 | 新核 501 fail-closed（不合成） |
| BR-09 | bridge_event:question.asked | `id/sessionID/questions` | `question.v2.asked` | `question.v2.asked` | `preserve` | object | 否 | cherry:C-01,cherry:C-02,cherry:C-03 | 同上 |
| BR-10 | bridge_event:part.text | `text/messageID/partID` | `part.text` | `session.next.text.*` | `derive` | string | 是 | cherry:C-01,cherry:C-02,cherry:C-03 | compat 全文一次 delta；ended 不带全文 |
| BR-11 | bridge_event:tool.call | `callID/name/arguments/messageID` | `tool.call` | `session.next.tool.called` | `derive` | object | 是 | cherry:C-01,cherry:C-02,cherry:C-03 | compat 一调用一帧 |
| BR-12 | bridge_event:tool.result | `ok/content/error_code` | `tool.result` | `session.next.tool.success|failed` | `derive` | object | 是 | cherry:C-01,cherry:C-02,cherry:C-03 | compat 由 ok 分 success/failed |
| BR-13 | bridge_event:unknown | `*` | `*` | `*` | `preserve` | any | 是 | cherry:C-01,cherry:C-02,cherry:C-03 | 未知 type 原样透传并计 unknown_type；不得丢、不得报成功为已映射 |

## 五、内部面字段行（不投影）

| id | 对象 | 源字段 | 处置 | reason |
|---|---|---|---|---|
| TR-01 | TerminationRequest | `schema_version` | `drop-with-null+reason` | command_inbound_not_projected |
| TR-02 | TerminationRequest | `request_id` | `drop-with-null+reason` | command_inbound_not_projected |
| TR-03 | TerminationRequest | `session_id` | `drop-with-null+reason` | command_inbound_not_projected |
| TR-04 | TerminationRequest | `scope` | `drop-with-null+reason` | command_inbound_not_projected |
| TR-05 | TerminationRequest | `cascade` | `drop-with-null+reason` | command_inbound_not_projected |
| TR-06 | TerminationRequest | `expected_fencing_token` | `drop-with-null+reason` | command_inbound_not_projected |
| TR-07 | TerminationRequest | `expected_state_seq` | `drop-with-null+reason` | command_inbound_not_projected |
| TR-08 | TerminationRequest | `deadline_ms` | `drop-with-null+reason` | command_inbound_not_projected |
| TR-09 | TerminationRequest | `reason` | `drop-with-null+reason` | command_inbound_not_projected |
| TR-10 | TerminationRequest | `requested_at` | `drop-with-null+reason` | command_inbound_not_projected |
| TR-11 | TerminationRequest | `requester` | `drop-with-null+reason` | command_inbound_not_projected |
| TR-12 | TerminationRequest | `client_meta` | `drop-with-null+reason` | command_inbound_not_projected |
| TT-01 | TerminalTransaction | `schema_version` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-02 | TerminalTransaction | `transaction_id` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-03 | TerminalTransaction | `idempotency_key` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-04 | TerminalTransaction | `request_id` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-05 | TerminalTransaction | `session_id` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-06 | TerminalTransaction | `scope_snapshot` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-07 | TerminalTransaction | `cascade` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-08 | TerminalTransaction | `state` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-09 | TerminalTransaction | `cause` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-10 | TerminalTransaction | `accepted_at` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-11 | TerminalTransaction | `pending_at` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-12 | TerminalTransaction | `terminal_at` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-13 | TerminalTransaction | `committed_at` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-14 | TerminalTransaction | `confirmed_at` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-15 | TerminalTransaction | `finished_at` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-16 | TerminalTransaction | `terminal_event_id` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-17 | TerminalTransaction | `terminal_id` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-18 | TerminalTransaction | `fencing_token_at_accept` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-19 | TerminalTransaction | `lease_id` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-20 | TerminalTransaction | `deadline_at` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-21 | TerminalTransaction | `attempts` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-22 | TerminalTransaction | `last_error` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-23 | TerminalTransaction | `cascade_report` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-24 | TerminalTransaction | `fast_path` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-25 | TerminalTransaction | `created_at` | `drop-with-null+reason` | control_record_internal_not_projected |
| TT-26 | TerminalTransaction | `updated_at` | `drop-with-null+reason` | control_record_internal_not_projected |

