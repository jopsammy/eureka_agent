# BP · 写面提案 v2（按 V3 裁决收敛；**未生效**，待 PL 在 CP1 逐文件登记）

> **地位**：**提案**，不是授权。`tasks.md §六` 的 CP1 白名单仍是"登记模板"；**未登记 = 不可写**。
> **前置门（全部满足才可开工）**：① V3 已过（2026-11-15，A）② **V2 契约落 `public/`**（**当前未落盘**，B-1）③ CP1 逐文件登记 ④ `EUREKA_BRIDGE_SEMANTICS` 开关落点确认（B-7）⑤ 共享核/桥由 ops 恢复或明确不在本批写面内。
> **当前结论**：②③④未满足 ⇒ **BP-2..8 产品码 `BLOCKED(gate)`**；本文件只是把"将来要改哪里"钉死，防止实现时漂移。

## 〇、V3 收敛后的写面总览

| 决策 | 对写面的约束 |
|---|---|
| **D1** list/children | **不新增** `/api/session` 或 `/api/session/{id}/children` 路由；不建 parent/child 索引 |
| **D2** AEP | **不新增** `/aep/*`；`/healthz` 不改 |
| **D3** permission/question | **零改动**（两组 handler 不在写面） |
| **D4** 路由 | 只新增 `/api/session/{id}/state`、`/api/session/active`；`/api/event`、`message` 加 **opt-in 参数** |
| **D4.1** 信封 | native SSE = TX 顶层对象 + 帧头；compat 默认只 `data:`；默认 `compat` |

---

## 一、逐文件 / 逐区段

### P-1 `modules/模块0_核适配层/u0_kernel_adapter.py`（2402 行；**最高风险**）

| 区段（现 file:line） | 改动类型 | 内容 | 叶 | 令牌 |
|---|---|---|---|---|
| `_mk_native_event`（**新增**，紧随 `:2098-2100`） | 新增函数 | 保留源事件信封键（`seq/durable/aggregate_id/schema_version/causation_id/correlation_id/fencing_token` + TX `confirmed_at`） | BP-3 | A |
| `_mk_mapped_event` `:2098-2100` | **禁改** | 兼容面唯一信封瓶颈；改它波及 8 个映射点 | — | — |
| `_map_v1_event` `:2346-2389` | 新增分支 | 增 `session.terminal` 分支：compat = `session.idle` + `terminal` additive；native = 原 type + 信封 | BP-3 | A |
| `session.idle` 分支 `:2365-2374` | 保持 + 条件 additive | 仅在核载荷含 terminal 时透传（当前不含 ⇒ 不造） | BP-3 | A |
| `session.status` 分支 `:2375-2384` | additive | 透传 `version`/`seq`（若核提供） | BP-1/BP-2 | A |
| `_iter_sse_events` `:2021-2050` | 修改 | 保留 `id:`/`event:`（当前 `:2044` 显式忽略）；解析 `after_seq`；per-stream 语义不变 | BP-4 | B |
| `subscribe_events` `:1964-1997` | 签名扩展 | `after_seq=None` / `last_event_id=None`（默认 = 旧行为） | BP-4 | B |
| `fetch_session_messages` `:1691-1750` | 签名扩展 | `after_seq=None` / `limit=None`；默认全量旧行为 | BP-5 | C |
| `fetch_session_messages_native`（**新增**） | 新增函数 | 原生形状（**待 B-3 契约**） | BP-5 | C |
| `fetch_session_state`（**新增**） | 新增函数 | 调核 `GET /session/{id}/state`；归一 `SessionStateView`；非 prokaryon → 501 | BP-2 | D |
| `fetch_active_sessions`（**新增**） | 新增函数 | 优先核 `state=busy`；否则 `/session/status` 派生 + `degraded` | BP-6 | E |
| `interrupt_session` `:1365-1439` | **语义禁改**；仅 additive 返回 `confirm_source` | 不得把 abort/busy-poll 结果当 durable confirmed | BP-3 | A |
| `reply_permission` / `reply_question_answers` / `reject_question` `:1236-1362` | **零改动** | D3 | — | — |

> **令牌 A**（`_mk_native_event` + `_map_v1_event` + `interrupt`）必须**单一持有者**：三项共享 `_map_v1_event` 语义与 `session.idle/terminal` 双收口判据，拆分会产生第二决策点。

### P-2 `modules/模块0_核适配层/u0_http_bridge.py`（6060 行）

| 区段（现 file:line） | 改动类型 | 内容 | 叶 | 令牌 |
|---|---|---|---|---|
| `_ROUTES` `:3031-3144` | **尾部 append 两条** | `^/api/session/(?P<sid>[^/]+)/state$` GET；`^/api/session/active$` GET | BP-2/BP-6 | F（**同区段串行**） |
| `_handle_session_state`（**新增**） | 新增 | 透传/归一 `/state`；错误 404/503/502/504 | BP-2 | F |
| `_handle_session_active`（**新增**） | 新增 | `{session_ids,observed_at_ms,source,stale,degraded?}`；不建第二集合 | BP-6 | F |
| `_handle_session_status` `:3410-3428` | **零改动** | C-07 形状冻结 | — | — |
| `_handle_fetch_session_messages` `:4067-4091` | 参数扩展 | 解析 `after_seq`/`limit`；native opt-in；缓存键含参数 | BP-5 | C |
| `_message_cache` `:2972-2973` | 修改 | 加 `source="kernel"` / `cached_at_ms`；`after_seq` 旁路缓存 | BP-5 | C |
| `_handle_sse` `:4579-4598` | 参数扩展 | 读 `after_seq` + `Last-Event-ID`；native 时写 `id:`/`event:` | BP-4 | B |
| `_sse_flow` `:4600-4700` | 修改 | native 模式帧头；compat 默认不变 | BP-4 | B |
| `_stream_events` `:4762+` | 修改 | 每连接记录 `last_event_id/seq`（**仅内存**） | BP-4 | B |
| `_write` 帧构造 `:4800 / :4825` | 修改（native only） | `id:`/`event:` + `data:`（TX 顶层对象） | BP-4 | B |
| 语义开关读取点（**新增**，建议模块级常量或新小模块） | 新增 | `EUREKA_BRIDGE_SEMANTICS` 单点定义；默认 `compat` | BP-1..8 | F（单点） |
| `/healthz` `:4367-4402` | **零改动** | D2 只读 | — | — |

> **令牌 F**：`_ROUTES` 与开关读取点是**全局单点**；BP-2/BP-4/BP-5/BP-6 都碰同一区段 → **必须串行**。
> **令牌 B/C**：`subscribe_events`/`_iter_sse_events` 与 message 路径虽不同函数，但同文件 import 区/常量区共享 → 仍按**串行**处理（避免并发改同文件）。

### P-3 `modules/模块0_核适配层/u0_bp_projection.py`（**新增**，建议）

| 内容 | 说明 |
|---|---|
| `normalize(event) -> NormalizedEvent` | 纯函数；不落库 |
| `project_compat(n)` / `project_native(n)` | 同一 `NormalizedEvent` 双纯函数 |
| `MAPPING_TABLE` 生成 | 从 `test_reports/f701a/bp/mapping/mapping_table.json` 复制/嵌入（单向；不反向写） |
| 依赖 | 无 I/O、无全局可变状态 |

> **净收益**：避免把投影塞进 2402 行 adapter；**成本**：新增 import 面须过既有"只经 adapter 碰核"类断言（`test_u0*.py`）。

### P-4 测试

| 路径 | 内容 |
|---|---|
| `modules/模块0_核适配层/test_u0_bp_*.py` | 字段级契约测试（消费方 schema 钉死；从 `mapping_table.json` 生成断言） |
| `test_reports/f701a/bp/**` | 证据（九件套；经 F40） |

### P-5 `public/**`（**仅 s0601 + V2/V3 + Geass；BP 零直写**）

| 文件 | 提案 | 前置 |
|---|---|---|
| `public/schema/terminal/**`（7 文件） | TX V2 已批，待 Geass 落盘 | **B-1（治理不可达，当前未落）** |
| `public/interface_stub/U0_kernel_adapter.pyi` → 2.1.0 | 追加 `fetch_session_state` / `fetch_active_sessions` / `subscribe_events(after_seq)` / `fetch_session_messages(after_seq,limit)`；**既有符号零改** | V2 + s0601 |
| `public/schema/CHANGELOG.md` | 追加 | 同上 |
| `public/schema/message/**`（若 B-3 选 b） | 新族 | V2 扩展 + s0601 |

---

## 二、串行令牌总表（CP1 登记时必须逐行确认）

| 令牌 | 覆盖写面 | 持有叶 | 可并行对象 |
|---|---|---|---|
| **A** | `u0_kernel_adapter.py`：`_mk_native_event`/`_map_v1_event`/terminal 分支/`interrupt` 注释 | BP-3 | 只读（BP-1 映射表） |
| **B** | `u0_kernel_adapter.py` SSE 解析 + `u0_http_bridge.py` SSE 写出 | BP-4 | message/active（不同区段，但同文件 → 串行） |
| **C** | `u0_kernel_adapter.py` message 读取 + 桥 message handler + 缓存 | BP-5 | 同上 |
| **D** | `u0_kernel_adapter.py` state 读取 | BP-2 | 与 A 同文件 → 串行 |
| **E** | `u0_kernel_adapter.py` active 读取 | BP-6 | 同上 |
| **F** | `u0_http_bridge.py` `_ROUTES` + 语义开关 | BP-1/2/4/5/6 | **全局单点，必须串行** |

> **实操建议顺序**：BP-3（A）→ BP-2（D）→ BP-4（B）→ BP-5（C）→ BP-6（E）→ BP-7/8（只读+证据）。建议的"并行"仅指**不同文件/不同测试装置**；同文件一律串行。

## 三、禁止面（任一命中即停手）

- `public/**` 直写（未 s0601 / 未 V2 落盘）；
- 新增 children/list 代理（D1）、`/aep/*`（D2）、改 permission/question（D3）；
- 改 `GET /api/session/status` 的 `{data:string[]}`、message 默认旧数组形状、`session.status` 值域；
- 桥新增持久表/第二 sqlite/jsonl；`busy_sessions` 自增真值；
- 触碰/重启共享核 4096、共享桥 8770、人类 Cherry 23333；
- `CodeToolsService.run()` / claudecode 相关（永久禁止，与本支线无关）。

## 四、三值与前置

| 项 | 值 |
|---|---|
| 提案完备性 | `已证明（逐文件、逐区段）` |
| 写面授权 | **`未生效`**（待 PL 登记 CP1） |
| 前置满足度 | V3 ✅ / V2 人类批准 ✅ / **public 落盘 ❌** / CP1 ❌ / 开关 ❌ |
| 实现 | `未开始`（BP-2..8 `BLOCKED(gate)`） |
