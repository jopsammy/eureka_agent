# readmodel · A0-READ 读模型（派生投影 · 只读 · 可重建 · **非权威**）

> **唯一依据**：`../contracts/readmodel_contract@0.md`（§二 表结构 / §三 投影规则 / §四 重建协议 /
> §五 读接口 / §六 禁止清单）+ `../contracts/authority_layers.md` §三/§四（读模型 = 派生非权威）。
> **不做**：账本写入、治理裁决、闭合/锚点写入、冷面审计（A0 冷面 `N/A`）。

## 一、文件

| 文件 | 作用 |
|---|---|
| `projector.py` | 从账本**只读侧**派生 `rm_*` 投影；增量 `apply(event)` / 补齐 `catch_up()` / 整表 `rebuild_all(source="hot"\|"cold")` |
| `query.py` | 进程内只读查询 API：`list_sessions` / `get_state` / `list_messages` / `search_min` / `watermarks` |
| `readonly.py` | 只读边界机判：`mode=ro` + `PRAGMA query_only=ON`；写尝试抛 `ReadOnlyViolation` |
| `test_readmodel.py` | pytest 契约测试（18 用例：派生正确性 / 删除后重建 / 幂等 / 乱序 / 无写回静态+运行期 / 查询语义 / A1 映射 / 只读强制 / 全类型+流式 / hot↔cold 重建 / terminal 恰一次） |

## 二、表结构（契约 §二 + additive 扩展）

`rm_session` / `rm_message` / `rm_part` / `rm_terminal` / `rm_watermark` —— DDL 见 `projector.RM_DDL`。

> **additive 扩展（2026-11-11，AR0-5 修复）**：`rm_message` 追加两个**可空列**
> `content TEXT`（消息文本摘要）与 `data TEXT`（规范化 JSON 摘要，assistant 的
> `model/usage/latency_ms/http_status/tool_calls/tool_intent`）。既有列不改、不删；
> 旧库由 `ReadModelProjector._ensure_rm_message_columns()` 就地 `ALTER TABLE ADD COLUMN`
> 补齐。`contracts/readmodel_contract@0.md` 本身未改动（不在本包写面内）——
> 契约侧是否登记该扩展待 s 流程裁定（见 §七）。

## 三、投影字段表（事件 → 读模型，契约 §三）

| 事件 `type` | 投影动作 | 字段来源 |
|---|---|---|
| `session.created` | upsert `rm_session`（`state='idle'`, `version=0`） | `seq = event.seq`；`created_at_ms = data.created_at_ms ?? event.appended_at_ms`；`agent = data.agent`；`updated_at_ms = created_at_ms` |
| `session.state_changed` | update `rm_session(state, version, seq, updated_at_ms, terminal_reason?)` | `state=data.state`；`version = data.version ?? current+1`（**回退即 `PROJECTION_VERSION_REGRESSION`**）；`updated_at_ms = event.appended_at_ms` |
| `message.created` | upsert `rm_message` | `message_id/role` 必填；`seq = data.seq ?? event.seq`；`created_at_ms = data.created_at_ms ?? event.appended_at_ms`；`session_id = event.aggregate_id` |
| `part.created` / `part.updated` | upsert `rm_part`（同 `part_id` 覆盖） | `part_id/message_id/type` 必填；`seq = data.seq ?? event.seq`；`data = 规范化 JSON 文本`（原样存） |
| `session.terminal` | upsert `rm_terminal` + update `rm_session(state='terminal', …)` | `reason/terminal_seq/interrupt_id/final_message_id`；`terminal_seq = data.terminal_seq ?? event.seq`；`terminal_event_id = event.event_id` |
| **`message.user`**（A1） | upsert `rm_message(role='user')` | `message_id/role` 来自 `data`；`seq = data.seq ?? event.seq`；`content = data.text`；`data = {parts, delivery}` |
| **`message.assistant`**（A1） | upsert `rm_message(role='assistant')` | 同上；`content = data.text`；`data = {model, usage, latency_ms, http_status, tool_calls, tool_intent}` |
| **`part.text`**（A1） | upsert `rm_part(type='text')` | `part_id = data.part_id`；`data = {'text': data.text}` |
| **`tool.call`**（A1） | upsert `rm_part(type='tool_call')` | `message_id = data.message_id ?? 最近 assistant`；`part_id = data.part_id ?? '<mid>:tool_call:<tool_call_id|seq>'`；`data = {name, arguments, tool_call_id}` |
| **`tool.result`**（A1） | upsert `rm_part(type='tool_result')` | 同上；`data = {ok, content, tool_call_id}` |
| 其它 | **只推进** `rm_watermark` | `rm_watermark(aggregate_id) = max(seq)` |

> 旧链路 `message.created` / `part.created` / `part.updated` handler **原样保留**（additive：两套
> type 同时可投影）。A1 事件序列 → `rm_message = user+assistant`、`rm_part = text+tool_call+tool_result`。

**API 字段映射（读侧）**：

| 契约字段（`execution_contract@0`） | 来源 | 备注 |
|---|---|---|
| §2.4 `state` / `version` / `seq` / `updated_at_ms` | `rm_session` | `seq` = 已见最大 seq（无事件 -1） |
| §2.4 `terminal_reason` / `terminal_event_id` | `rm_session`（终态时由 `session.terminal` 更新） | — |
| §2.4 `terminal_at`（任务口径） | `rm_session.updated_at_ms`（`state=='terminal'` 时） | 契约 §二 无独立终态时间列；终态写入即 `updated_at_ms` 刷新（§三） |
| §2.4 `terminal_seq` / `interrupt_id` / `final_message_id` | `rm_terminal` | — |
| §2.4 `fencing_token` / `executor_shard_id` / `executor_pid` / `active_message_id` | **无**（`not_projected`） | 来自 lease/执行面，读模型不承载（不臆造） |
| §2.6 `sessions[].executor_shard_id` | **无**（返回 `null`） | 同上 |
| §2.7 `messages[].parts[]` | `rm_message` + `rm_part`（`seq` 升序） | `data` 反序列化为 JSON |

## 四、重建步骤（契约 §四，`rebuild_all()`）

1. 记录 `rebuild_hash`（每张 `rm_*` 按主键排序 → 规范化 JSON → sha256）；
2. 读侧物化账本事件（`ORDER BY aggregate_id, seq`，**先读后写**，避免读在写事务内）；
3. `BEGIN IMMEDIATE` → `DELETE FROM rm_part, rm_message, rm_terminal, rm_session, rm_watermark`；
4. 按 `(aggregate_id, seq)` 升序逐条应用 §三；
5. `COMMIT`；
6. 再求 `rebuild_hash`，断言与步骤 1 相等（`equal` 字段）；
7. 追加重建记录到 `readmodel_rebuild.jsonl`（`started_at_ms` / `duration_ms` / `events_replayed` /
   `rebuild_hash_before` / `rebuild_hash_after` / `equal`）。

- **只删 `rm_*`**；对 `event` / `event_sequence` / `aep_lease` 无任何 DELETE / UPDATE / DROP。
- 重建记录路径可注入（`rebuild_log_path`），缺省 = DB 同目录 `readmodel_rebuild.jsonl`。

## 五、只读边界（I-5 / 契约 §六）

| 保障 | 实现 | 证据 |
|---|---|---|
| **运行期：账本只读** | `LedgerReadConnection` 以 `mode=ro` 打开 + `PRAGMA query_only = ON`；`ReadModelProjector.ledger_query_only()` 返回 1 | `test_no_authoritative_writeback_runtime` |
| **运行期：查询只读** | `ReadModelQuery` 以 `mode=ro` 打开 + `PRAGMA query_only = ON`；对 `rm_*` 的 INSERT/UPDATE 抛 `sqlite3.OperationalError` | 同上（T-READ-3） |
| **结构性：写守卫** | 所有写语句经 `ReadModelProjector._write`，按 SQL 词法解析目标表，非 `rm_*` → `ProjectionError(READMODEL_NON_RM_WRITE)` | 同上 |
| **静态：无写口 / 无账本 DML** | AST 扫描：无 `append` / `terminal` / lease 写方法调用；字符串常量无 `INSERT INTO|UPDATE|DELETE FROM|DROP|ALTER` + `event|event_sequence|aep_lease`；两文件均不 import `event` 包；`ReadModelQuery` 无写方法名 | `test_no_authoritative_writeback_static_scan`（T-READ-4） |
| **端口只暴露读方法** | `EventReadPort` 只有 `iter_events` / `max_seq`；`StoreReadAdapter` 只调 `read_since` / `latest_seq` | 同上 |
| **非权威** | 读模型与账本冲突时以账本为准并 `rebuild_all()`（`authority_layers.md` §一 §三 R2） | — |

## 六、测试与真实 `event` 包

- 测试用**真实** `event.store.EventStore` 写账本（真实文件 DB），读侧用 `StoreReadAdapter`
  （只调 `read_since` / `latest_seq`）。
- 导入路径：测试把**仓库根**与 `modules/` 加入 `sys.path`，然后
  `from modules.模块i_EurekaProkaryon.event.store import EventStore`。
  若该路径不可导入（例如以非包形态运行），可用 `importlib` 按文件路径加载
  `modules/模块i_EurekaProkaryon/event/store.py`——**本次实测该导入可用**，未走回退。
- 运行（仓库根）：`python -m pytest "modules/模块i_EurekaProkaryon/readmodel" -q`
- 隔离：每用例 `tempfile.mkdtemp` 独立 DB，`finally` 关闭连接 + 删目录；端到端读回用例起
  1 个真实 shard 子进程（无窗）+ 本地 fake provider（零费用），`finally` 按自身 PID 清理。
- 代码级时间墙：单用例 ≤30s（watchdog 注入 `WallTimeout`）、整轮 ≤180s（module autouse 末检）。

## 七、未覆盖 / 未决（不自行裁）

| 项 | 状态 | 说明 |
|---|---|---|
| **T-READ-6 滞后 ≤ 1000ms** | 未覆盖 | 属运行期测量项（注入事件后轮询首次可见时刻）；本包不启实例，须在 CP1/E0 由 A0-METER 采集 |
| `rm_message` 新增 `content` / `data` 可空列 | 待契约裁定 | additive 扩展，旧列不变；`readmodel_contract@0 §二` 尚未登记（本包写面不含 `contracts/**`），是否随 s 流程登记由 A0-ARCH 裁定 |
| 端到端读回 | 已覆盖 | `test_e2e_readback_real_write_path`：真实写路径 gateway + exec + 1 shard（`EUREKA_MODEL_RUNNER=active`）+ `arms/fake_openai_server.py`；证据落 `test_reports/f701_eureka_prokaryon/run_e0c/ar05/e2e_readback.json` |
| `rm_session` 无 `executor_shard_id` / `fencing_token` 等 lease 字段 | 未决 | `execution_contract@0 §2.4/§2.6` 要求返回，`readmodel_contract@0 §二` 无列；本实现显式标 `not_projected` / `null`，**是否加列或只读关联 `aep_lease` 须 A0-ARCH 裁定** |
| 终态时间 `terminal_at` | 口径说明 | 以 `rm_session.updated_at_ms`（终态时）代替；若要求独立列需契约增列（s 流程） |
| 异步投影 / 滞后上限 | 未实现 | 本包只提供**同步**投影（同进程内事务提交即可见），异步投影滞后预算留给运行期装配 |

## 八、组 C 增补（2026-11-12）

- **只读机判强制**：`readonly.py` 的 `ReadOnlyConnection` 在 SQLite 之前拒绝
  `INSERT/UPDATE/DELETE/REPLACE/CREATE/DROP/ALTER/ATTACH/DETACH/VACUUM/REINDEX` 与
  `PRAGMA x = y`，抛 `ReadOnlyViolation`（`code=READMODEL_READONLY_VIOLATION`；
  继承 `sqlite3.OperationalError`）。`ReadModelQuery.readonly_proof()` /
  `LedgerReadConnection.readonly_proof()` 返回 `mode/pragma_query_only/enforced/write_rejected`。
- **全类型覆盖**：新增 `part.text.delta` → 累积到 `rm_part(type='text', part_id=<mid>:text)`，
  载荷 `{text, streaming:true, deltas}`；`message.assistant.data` 追加
  `ttft_ms/stream/chunks`（additive）。
- **可重建来源**：`rebuild_all(source="hot")`（默认）/ `rebuild_all(source="cold")`；
  冷面经 **duck-typed** `EventReadPort`（`iter_events`/`max_seq`）注入，本包不 import `cold/**`。
  未注入冷面端口 → `READMODEL_COLD_SOURCE_MISSING`（不静默顶替）。
- **一致性判据**：冷面增量投影 + 冷面整表重建 的 `snapshot()` 与热面在线增量投影
  **逐表逐主键逐字段相等**，`rebuild_hash` 相等（`test_rebuild_from_cold_matches_online_projection`）。
