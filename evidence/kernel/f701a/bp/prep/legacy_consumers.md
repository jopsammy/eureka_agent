# BP prep · 旧消费者路径清单（只读；`VC-BP-C` 输入）

> **产出者**：F701-a-BP prep 叶 · **日期**：2026-11-15
> **用途**：作为 `VC-BP-C`（旧消费者 100% 通过）**路径矩阵的输入**。本清单**只列点与依赖字段**，**不判"不破"**（= `未证明`，交 BP-7 / INT）。
> **结构性诚实**：标 **`未穷举`** 的层不得计入"100% 通过"分母；主 `checklist §十五 U-06` 已登记「旧消费者全路径未穷举」——本清单**不消除** U-06。

## 〇、统计与边界

| 层 | 已列路径数 | 穷举状态 |
|---|---:|---|
| L1 cherry 主进程 → 桥/核 HTTP（直接调用） | 13 | **基本穷举**（`EurekaAgentService.ts` 内 `resolveBridgeBaseUrl()` 全部命中；另含 1 条**直连核**的 children 路径 C-07b） |
| L2 cherry 主进程内部消费者（不经 HTTP，消费同一事件形状） | 3 | `未穷举`（类型映射矩阵逐项未核） |
| L3 U0 内部事件消费者（同进程消费 `_map_v1_event` 产物/原始事件） | 4 | `未穷举`（`u0_governance_consumer` 分支未逐条列） |
| L4 渲染层 / 模块12 / apiServer / 测试替身 | — | **`未穷举`（本轮不做）** |

> **口径**：`未穷举` = 不得用于"100% 通过"分母；BP-7 必须先补穷举（或由 PL 授权以"已列路径 + 显式残余"收口），否则 `VC-BP-C` 最高 `UNDECIDABLE`。

---

## 一、L1 · cherry 主进程 → 桥/核 HTTP（13 条）

> 全部位于 `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（下称 `EAS`），除注明者。

| # | 路径 | 位置 | 依赖字段/形状 | 若 BP 改动的破坏风险 |
|---|---|---|---|---|
| **C-01** | `GET /api/event`（SSE 订阅） | `channels/GlobalEventStream.ts:235`；`EAS:34`（注释契约） | 帧格式 `data: <json>\n\n`；只调 `decodeFrame`（`EAS:3012` 只认 `data:` 行） | 新增 `id:`/`event:` 行**必须被旧端忽略**（当前解析器按行前缀过滤，理论安全，须实测） |
| **C-02** | 事件类型分派（9 类文本流） | `EAS:752-762`（`TYPE_MAPPERS`） | `session.next.text.started/ended`、`text.delta`、`reasoning.*`、`tool.called/success/failed`、`step.ended/failed` | 改这些 type 的载荷键 = 直接破（`mapTextDelta` 等逐字段读） |
| **C-03** | 回合完成判定 | `EAS:2341-2356`（`isTurnComplete`） | `session.next.step.ended.finish`（`!== 'tool-calls'`）、`session.next.step.failed`、兜底 `session.status.status === 'idle'`、`sessionID` | **敏感**：若 BP 把 `session.terminal` 也映射成 `session.status(idle)` 或额外发 `session.idle` → 双收口（R-8） |
| **C-04** | 回合完成（另一处） | `EAS:1775`、`:1779`（`processKernelEvent` 调用点） | 同上 | 同上 |
| **C-05** | 子 agent 回合完成 | `EAS:3027-3046`、`:3098-3100` | `session.next.step.ended.finish`、`step.failed`、`session.status='idle'` | 同上 |
| **C-06** | 状态事件消费（busy/idle/retry） | `EAS:4056-4059`（mirror 更新） | `session.status.sessionID` + `status` | 新增 additive 字段安全；改 `status` 值域 = 破 |
| **C-07** | busy 集合读取 | `EAS:4236-4252`（`getKernelBusySessionIds`） | `GET /api/session/status` → `{data: string[]}` | **若把 `/api/session/status` 改成对象形状 = 破**；新面必须另立路由 |
| **C-07b** | 会话列表 + children（**直连核**，不经桥） | `EAS:8869`（`listKernelSessionsFromKernel`）、`:7263-7273`（`childrenOfKernelSession` → `GET {KERNEL_MIRROR_BASE_URL}/session/{id}/children`，基址 `:8750`）、`:7276-7298`（失败回退全表 parentID 派生 + BFS）、`:7318-7323`（catch 后回退）、`:7261`/`:7306`（`KERNEL_CHILDREN_MAX_NODES=5000`，**仅护直连 BFS**） | 核 `GET /session`、`GET /session/{id}/children`；`parentKernelSessionId` | **V3-D1 关键事实**：消费侧已"直连 + 回退"；若桥再做树 = 第二树路径。注意：回退腿**无** 5000 上限（仅 `seen` 环保护） |
| **C-08** | 历史消息读取 | `EAS:1834`、`:2439` | `GET /api/session/{sid}/message` → `{data: [{id,type,content,time,model,finish?}]}`（最新在前） | **若改默认形状为原生 messages/parts = 破**；需 opt-in 或新参数 |
| **C-09** | permission reply | `EAS:947`、`:2260`、`:2283` | `POST /api/session/{sid}/permission/{rid}/reply`（body `{reply, message?, question_id?}`） | 新核 501 已是现状；不得改 200 假成功 |
| **C-10** | question reply / reject | `EAS:1095`、`:1112` | `POST .../question/{rid}/reply`（`{answers: string[][]}`）、`.../reject`（无 body） | 同上 |
| **C-11** | prompt | `EAS:1586`、`:7152` | `POST /api/session/{sid}/prompt`（`{prompt:{text}, agent?}`） | 不在 BP 写面；不回归 |
| **C-12** | interrupt | `EAS:1599`、`:4868` | `POST /api/session/{sid}/interrupt`（可选 `{terminal}`），读 `{data:{affectedSessionIds, confirmedAt?}}` | **若 BP-3 改确认语义（confirmed_at 来源）→ 此路径读的 `confirmedAt` 可能被误当 durable 确认**（R-2） |

**L1 依赖的字段清单（按路径聚合，供矩阵列头）**：
`sessionID`、`status`、`finish`、`delta`、`textID`、`callID`、`tool`、`input`、`result`、`error`、`tokens{input,output}`、`cost`、`messageID`、`partID`、`{data}` 包装、旧消息数组 `{id,type,content,time,model}`、`{data:string[]}`。

---

## 二、L2 · cherry 主进程内部消费者（3 条；`未穷举`）

| # | 消费者 | 位置 | 依赖 | 状态 |
|---|---|---|---|---|
| **C-13** | blackbox 事件字段提取 | `src/main/services/blackbox/index.ts:240-269` | `data.sessionID`、`data.name|tool`、`data.callID`、`data.agent`、`data.model`、`data.finish`、`data.tokens.input/output`、`data.cost`、`data.attempt`、`data.status`、`data.info.role|id`、`data.messageID`；「v2 优先、顶层兜底」双层回退 | 已列（单点） |
| **C-14** | blackbox 事件摘要/导出 | `blackbox/index.ts`（同文件，多分支） | `session.next.*` 全族 + `session.status` | `未穷举` |
| **C-15** | `sse_mapper.py`（U0 自建的 TextStreamPart 映射） | `modules/模块0_核适配层/sse_mapper.py:31-44,165-198` | 9 种 `session.next.*` + `step.ended.finish/tokens/cost`；`permission.v2.asked`/`question.v2.asked` 独立分流 | 已列（单点）；调用面 `未穷举` |

> **注意**：`sse_mapper.py` 的 docstring（`:17-19`）把帧写成含 `durable`，但 `_mk_mapped_event`（`u0_kernel_adapter.py:2098-2100`）**不产出 `durable`** —— 文档与实现已漂移（登记为文档级 D-T5，非产品缺陷）。

---

## 三、L3 · U0 内部事件消费者（4 条；`未穷举`）

| # | 消费者 | 位置 | 依赖 | 备注 |
|---|---|---|---|---|
| **C-16** | 治理回合边界（B7 tick） | `u0_governance_consumer.py:3249`（`_b7_turn_boundary("session.idle", settle_anchors=False)`） | `session.idle`（原始 type，不经映射） | 与 `step.ended`/`session.status(idle)` 共用 TickBuffer（`test_f37_terminal_fallback.py:201-266`） |
| **C-17** | 子 agent 状态机 | `u0_subagent_state.py:244-256` | `session.status(busy/running/idle)`、`step.ended`、`session.idle`、`step.failed` | `session.idle → succeeded`（`:252`） |
| **C-18** | 挂起守护（活动白名单/噪声） | `f34_hang_guard.py:102-126`、`:755`、`:777` | `message.part.delta`、`session.next.tool.progress` 计活动；`session.status/idle/updated/...` 明确**不计活动** | 若 BP 新增事件类型未登记白名单 → 可能被当活动/噪声误判 |
| **C-19** | 子会话终态观察（治理侧结算） | `u0_governance_consumer.py:2685-2716` | `fetch_session_messages`（step-finish）+ `fetch_session_busy`（busy 谓词） | **终止推断路径**，非 durable terminal（BP-3/R-2 相关） |

---

## 四、L4 · 未穷举层（显式，禁止计入分母）

| 层 | 为何未穷举 | 影响 |
|---|---|---|
| 渲染层（React store / hooks） | 经 IPC 消费主进程投影后的数据，非直连桥；本轮只读 prep 未展开 | 若 BP 改主进程投影字段，渲染层可能间接受影响 |
| `模块12_集群树可视化` | 消费 U0/主进程接口；`src` 不导入 cherry | FC-IS 范围；BP 改动经接口传导 |
| `cherry-studio-v1.9/src/main/apiServer/**` | 内部 API server 另有一套 SSE/消息路由（`routes/chat.ts:217` 等），与桥 `api/event` 不同源 | 是否复用桥形状待查 |
| 测试替身/夹具 | 大量 `__tests__` 以 `session.next.*` 形状构造 SSE | 改形状会导致测试全红（信号，不是产品红） |
| 人类 Cherry 手工路径 | 需人类活测 | 不在本叶 |

---

## 五、给 BP-7 / INT 的结论与残余

> **复核记录**：L1 全表由独立盲复核叶 `ses_e219c3044ffe3umMFSuM67CbZk` 复核；C1–C22 中 21 条 `SUPPORTED`、1 条措辞修正（C4）；补核 N1/N2（children 直连 + 回退）均 `SUPPORTED`，并纠正一处：`KERNEL_CHILDREN_MAX_NODES=5000` **只护直连 BFS**，回退腿无该上限（已在 C-07b 更正）。

1. **已列出 20 条路径**（L1 13 + L2 3 + L3 4），其中 **L1 视为基本穷举**、其余 `未穷举`。
2. **高风险点（改动即破）**：
   - `GET /api/session/status` 的 `{data: string[]}` 形状（C-07）；
   - `GET /api/session/{sid}/message` 的旧数组形状（C-08）；
   - `session.status` 的 `status` 值域与 `session.next.step.ended.finish` 语义（C-02/C-03/C-05）；
   - `interrupt` 响应的 `confirmedAt` 语义（C-12，R-2）；
   - `children`：cherry 已直连核 `/session/{id}/children` 并有全表回退（C-07b）——桥若新增 children 代理 = **第二树路径**（V3-D1 选 B 时须显式裁）。
3. **可安全新增（须实测旧端忽略）**：SSE 帧头 `id:`/`event:`（C-01）、新路由 `/state`、`/api/session/active`、`after_seq`/`limit` 参数、additive 字段。
4. **残余**：
   - `U-06`（路径未穷举）**未消除**；
   - 本清单**不构成** `VC-BP-C` 通过证据；
   - 运行期"是否真不破"需 BP-7 通道 B（提示词注入 → 旧 UI 逐环机判）。
