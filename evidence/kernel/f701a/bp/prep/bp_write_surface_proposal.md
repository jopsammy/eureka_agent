# BP prep · 写面提案（**未生效**；待 V3 后由 PL 在 CP1 逐文件登记）

> **产出者**：F701-a-BP prep 叶 · **日期**：2026-11-15
> **地位**：**提案**。本文件**不是授权**；`tasks.md §六` 的 CP1 白名单仍为"登记模板"。**未登记 = 不可写**；`public/**` 仅 s0601 + V2/V3 + Geass。
> **纪律**：逐文件列名，禁止"同类文件/同目录/只改一行"外推；同文件多叶 = 串行令牌；`public/` 零直写。

## 〇、总原则

| 原则 | 说明 |
|---|---|
| **加法优先** | 新路由/新参数/新 additive 字段；不改旧形状、不改旧值域 |
| **单映射表** | 兼容/原生共用 `normalize → project_compat/project_native`；不双读核、不双写 |
| **无持久真相** | 不新增 sqlite/jsonl/集合作为 session/terminal/active 真值；缓存只读加速 |
| **可回退** | 任何 native 组件失败 → `EUREKA_BRIDGE_SEMANTICS=compat`，旧语义逐字不变 |
| **契约先行** | 新增字段/函数先改 `topology §十五` 接口表 + `public/`（s0601），再实现 |

---

## 一、逐文件提案（U0 / 桥）

### P-1 `modules/模块0_核适配层/u0_kernel_adapter.py`（**最高风险文件**）

| 区段（现 file:line） | 提案 | 归属叶 | 风险 / 备注 |
|---|---|---|---|
| `_mk_mapped_event` `:2098-2100` | **新增** `_mk_native_event(etype, data, src)`：保留 `src` 的信封键（`seq/durable/aggregate_id/schema_version/causation_id/correlation_id/fencing_token/confirmed_at`），供原生面；**不改** `_mk_mapped_event`（兼容面逐字不变） | BP-1/BP-3 | 若改 `_mk_mapped_event` 会波及全部 8 个映射点 → **禁**；只允许加法新函数 |
| `_map_v1_event` `:2346-2389` | **新增** `session.terminal` 分支：compat 输出 `session.idle` + `terminal` additive；native 输出原 type + 信封 | BP-3 | 必须解决**双收口**（与 `session.idle` 分支并存时只收口一次） |
| `session.idle` 分支 `:2365-2374` | 保持 `session.status(idle)` 输出；**仅当**核在 `session.idle` 上携带 terminal 载荷时才 additive 透传（默认无） | BP-3 | 现核 `session.idle` 无 terminal 字段（代码事实）；若强加 = 造字段，**禁** |
| `session.status` 分支 `:2375-2384` | additive 透传 `version`/`seq`（若核提供） | BP-1 | 旧端忽略未知字段（需 C-06 实测） |
| `_iter_sse_events` `:2021-2050` | **保留** `id:` / `event:` 行（当前 `:2044` 显式忽略）→ 产出 `{id, type, event_id?, data}`、支持 `after_seq` 过滤 | BP-4 | 影响所有订阅路径；须 per-stream（多客户端扇出）语义保持 |
| `subscribe_events` `:1964-1997` | 增加可选 `after_seq` / `last_event_id` 参数（默认 None = 旧行为逐字） | BP-4 | 签名变化须 pyi（s0601） |
| `fetch_session_messages` `:1691-1750` | 增加可选 `after_seq` / `limit`（默认 None = 全量旧行为）；**新增** `fetch_session_messages_native(...)` 供原生面（不改旧返回形状） | BP-5 | 旧路径 C-08 依赖旧数组形状 → 不改 |
| **新增** `fetch_session_state(session_id)` | 调核 `GET /session/{id}/state`（prokaryon 有；opencode 无 → `EUREKA_CAPABILITY_MISSING`），归一 `SessionStateView` | BP-2 | 依赖 TX V2；`fencing_token/executor_*` 可能 `not_projected`（F-6） |
| **新增** `fetch_active_sessions()` | 优先 `GET /session?state=busy`（若核有）；否则由 `/session/status` 派生并标 `degraded=active_set_derived` | BP-6 | 不得建第二集合 |
| `interrupt_session` `:1365-1439` | **不改**确认语义；仅 additive 在返回值里标注 `confirm_source ∈ {abort_response,status_poll}`（已内部记录，未回传） | BP-3 | **禁**把 `confirm_source≠terminal` 当 `confirmed_at` |

### P-2 `modules/模块0_核适配层/u0_http_bridge.py`

| 区段（现 file:line） | 提案 | 归属叶 | 风险 / 备注 |
|---|---|---|---|
| `_ROUTES` `:3031-3144` | **尾部 append**：`^/api/session/(?P<sid>[^/]+)/state$` (GET)、`^/api/session/active$` (GET) | BP-2/BP-6 | `^/api/session/(?P<sid>[^/]+)$` 仅 PATCH/DELETE（`:3117-3118`），GET 不冲突；`/active` 与 `/status` 不冲突 |
| **新增** `_handle_session_state` | 透传/归一 `/state`；错误映射 404/503/502/504 | BP-2 | 不得自造 terminal |
| **新增** `_handle_session_active` | 返回 `{session_ids, observed_at_ms, source:"kernel", stale}`；走 `_coalesced_read` 时 TTL 必须反映到 `stale` | BP-6 | `observed_at_ms` 取快照时刻，不取缓存时刻 |
| `_handle_session_status` `:3410-3428` | **不改**（旧面）；与 active set 同源 | BP-6 | C-07 形状 `{data:string[]}` 冻结 |
| `_handle_fetch_session_messages` `:4067-4091` | 解析 `after_seq`/`limit`；native 模式返回原生形状；compat 默认不变；缓存键含参数 | BP-5 | 缓存需 `source=kernel`/`cached_at_ms`（J-BP-1） |
| `_message_cache` `:2972-2973` | 加 `source` / `cached_at_ms`；`after_seq` 请求**旁路**缓存 | BP-5 | 现缓存无 source（R-5） |
| `_handle_sse` / `_sse_flow` `:4579-4700` | 解析 `after_seq` query、`Last-Event-ID` header；native 模式写 `id:`/`event:` 行；compat 默认只 `data:` | BP-4 | 旧端按 `data:` 前缀解析（`EAS:3012`），加法行须实测忽略 |
| `_stream_events` `:4762+` | 记录每会话 `last_event_id/last_seq`（**仅内存、仅本连接**，不作真值） | BP-4 | 不得写盘；断连不补 |
| **新增** `EUREKA_BRIDGE_SEMANTICS` 读取点 | 单点定义（建议新小模块 `u0_bp_semantics.py` 或桥模块级常量），默认 `compat` | BP-1..8 共用 | 现**不存在**（F-1）；不得散落多处 |

### P-3 **新增** `modules/模块0_核适配层/u0_bp_projection.py`（可选，建议）

| 内容 | 说明 |
|---|---|
| `normalize(event) -> NormalizedEvent` | 纯函数；不落库 |
| `project_compat(n)` / `project_native(n)` | 共用同一 `NormalizedEvent`；禁各自读核 |
| `MAPPING_TABLE`（可导出 JSON） | 与 `test_reports/f701a/bp/mapping/table.json` 同源（单向生成） |
| 依赖 | 无 I/O、无全局状态（除映射常量） |

> **净收益**：把映射从 `u0_kernel_adapter.py`（2402 行）拆出，避免与既有 8 个映射点耦合；**风险**：新增 import 面须保证 U0 薄封装断言不破（`test_u0*.py` 有"只经 adapter 碰核"类断言）。

### P-4 测试（同包/证据域）

| 路径 | 内容 |
|---|---|
| `modules/模块0_核适配层/test_u0_bp_*.py`（新增） | 字段级契约测试（消费方 schema 钉）；红先证两跑 |
| `test_reports/f701a/bp/**` | 全部证据（九件套）；经 F40 唯一入口 |

### P-5 `public/**`（**仅 s0601 + V2/V3 + Geass；BP 不直写**）

| 文件 | 提案 | 前置 |
|---|---|---|
| `public/interface_stub/U0_kernel_adapter.pyi` | 追加：`fetch_session_state`、`fetch_active_sessions`、`subscribe_events(after_seq=...)`、`fetch_session_messages(after_seq=...,limit=...)`（**既有符号零改**） | V2（TX 已提案 2.1.0）+ V3 + s0601 |
| `public/schema/terminal/**` | TX 族的落盘（**TX 所有**，BP 只消费） | V2 + s0601 |
| `public/schema/CHANGELOG.md` | 追加条目 | 同上 |
| （若选 message/part 自定契约）`public/schema/message/**` | **新族**；BP 不自定，须 PL/人类裁 | V2/V3 扩展 |

---

## 二、禁止面（任一命中即停手）

- `public/**` 直写（无 s0601/V2/V3/Geass）；
- `.eureka/.anchors/**`、`.eureka/rules/**`、根 `AGENTS.md`、`current-note.md`、其他子支线文件；
- 核源码 / readmodel / lease（BP 只经 U0 HTTP 边界）；
- 桥新增持久表/第二 sqlite/jsonl；`busy_sessions` 自增真值；
- 改 `GET /api/session/status` 的 `{data: string[]}` 形状、改 `GET /api/session/{id}/message` 默认形状、改 `session.status` 值域；
- cherry `CodeToolsService.run()` / claudecode 相关（永久禁止，与本支线无关）；
- 重启/停止共享核 4096 或桥 8770；触碰人类 Cherry 23333。

---

## 三、令牌 / 串行约束（CP1 登记时须写明）

| 共享文件 | 并发叶 | 约束 |
|---|---|---|
| `u0_kernel_adapter.py` | BP-2 / BP-3 / BP-4 / BP-5 / BP-6 均触碰 | **串行令牌**；建议先 BP-3（terminal/信封）→ BP-2 → BP-4/5/6（不同区段仍需令牌，因同文件 import/常量区共享） |
| `u0_http_bridge.py` | BP-2 / BP-4 / BP-5 / BP-6 | `_ROUTES` 尾部 append 属同一区段 → **必须串行**；handler 各自区段可并行但需令牌 |
| `u0_bp_projection.py`（新） | BP-1 建；BP-2..8 只读消费 | BP-1 冻结后置只读 |

---

## 四、提案的三值与前置

| 项 | 值 | 说明 |
|---|---|---|
| 提案完备性 | `已证明（逐文件、逐区段）` | 本文件 |
| 写面授权 | `未生效` | 须 PL 在 V3 后登记到 CP1 |
| 前置 | V3 全过 + TX V2 冻结 + `EUREKA_BRIDGE_SEMANTICS` 设计确认 + pyi s0601 路径确认 | 缺一 = `BLOCKED(gate)` |
| 实现 | `未开始` | 本叶不写产品码 |
