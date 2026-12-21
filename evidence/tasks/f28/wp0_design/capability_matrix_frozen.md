# f28 C1 · 能力矩阵（冻结版，2026-11-04）

> **性质**：WP0 正式收口的**能力矩阵冻结**。人读投影；机器真值 = `check_matrix_exhaustive.py` 的 `MATRIX` 常量 + 运行产物 `matrix_exhaustive.json`（二者由脚本的集合断言互相钉住）。
> **判据**：`.trae/specs/f28-capability-fusion/spec.md §三 f28-C1`。
> **证据来源**：`test_reports/f28/w0/`（2026-11-01 设计基线，**未重跑盘点**，人类 2026-11-03 Q1-A 方向）；本文件在其上补冻结、纠偏、机判断言。
> **边界**：只读核/cherry/模块源码取证；**未写** `public/`、`opencode/`、`modules/`、cherry；未起 dev。

---

## 一、口径

### 1.1 范围定义（in / out）

- **in（12 项）**：备忘点 17 明示的 eureka 能力融汇集，是 f28 机制/桥/渲染三处落点的**唯一矩阵行**。capability id 与 `模块3.capability_keys.CAPABILITIES`、`模块0.u0_session_capability_bridge.CAPABILITY_ROUTES` **集合相等**（机判钉死）。
- **out**：核侧或 cherry 侧存在、但**不属于备忘点 17 能力集**的项。逐项显式分类（§三 / §四），避免把「原生项未接桥」误判成「矩阵遗漏」。

### 1.2 三值口径（本矩阵列）

| 列 | 含义 |
|---|---|
| **设计三值（C1）** | 该行在**设计面**（能力语义 / 三处落点 / 意图对齐 / 幂等键）是否冻结。`已闭合` = 四要素齐且证据 file:line 可核；`未闭合` = 缺落点或未冻结；`当前不可判定` = 源不可核。 |
| **实现三值（登记，非 C1 判据）** | 该行当前实现状态，仅供 C2–C6 消费；**不构成本判据的闭合依据**。 |

> **重要**：C1 是**设计与判定冻结**判据，不是实现闭合判据。「C1 已闭合」≠「f28 已闭合」。实现残留在 §六 与 C2–C6 台账，逐项不掩盖。

### 1.3 命名与路径约定

- 核形状路径均省略宿主前缀，形如 `/session/:sessionID/...`；桥对外路径统一 `/api/session/...`（由 `u0_http_bridge` 加前缀，`u0_session_capability_bridge` 不自加）。
- `compact` 对外 id = `compact`，核路由名 = `summarize`（显式映射）。
- 幂等键格式：`cap.<capability>:<sessionID>:<target...>[:<requestID>]`（唯一派生点 = `modules/模块3_控制面闸门/capability_keys.py:83-110`）。

---

## 二、冻结矩阵（12 项，全部 in）

> `session.ts` 行号 = `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts`。
> 路径声明在 `SessionPaths`（:100-128），端点声明在 `HttpApiEndpoint.*`（:130-484）。

| # | capability id | 范围 | 核路由（方法 + 路径；file:line） | 机制层落点 | 桥层落点 | 渲染层落点（chatbox / 会话栏） | 幂等键（冻结） | 设计三值 |
|---|---|---|---|---|---|---|---|---|
| 1 | `revert` | in | `POST /session/:sessionID/revert` — session.ts:122（路径）/ :408-421（端点）/ payload `RevertPayload` :75 | `capability_keys.py:23-36`（受控清单）+ `:83-110`（派生） | `u0_session_capability_bridge.py:56-62`（路由形状）；`u0_http_bridge.py:2948`（注册）/ `:3559-3567`（handler） | `MessageMenubar.tsx:334-340`（`eureka-revert`，锚 `data-eureka-capability="revert"`）；`useMessageOperations.ts:646-652`；`Topics.tsx:680-684`（revert 态） | `cap.revert:{sid}:{messageID}[:{partID}]` | 已闭合（设计） |
| 2 | `unrevert` | in | `POST /session/:sessionID/unrevert` — session.ts:123 / :422-433 | 同上 | `u0_session_capability_bridge.py:63-69`；`u0_http_bridge.py:2949` / `:3569-3571` | `useMessageOperations.ts:654-657`（钩子已备）；**UI 触发点未实现**（设计 = 回滚态「恢复」，见 §六-2） | `cap.unrevert:{sid}` | 已闭合（设计） |
| 3 | `compact` | in | `POST /session/:sessionID/summarize` — session.ts:117 / :342-354 / payload `SummarizePayload` :67-71（**强制** providerID+modelID） | 同上 + f26 `self_compaction_gate` 门控语义（对齐，不重复定义） | `u0_session_capability_bridge.py:70-76`；`u0_http_bridge.py:2950` / `:3573-3606`（档位门控 :3579-3591；模型解析 :3592-3600；内容边界键 :3601-3606） | `MessageMenubar.tsx:342-352`（`eureka-compact`，仅指挥/狂奔档渲染）；`useMessageOperations.ts:659` | `cap.compact:{sid}:content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>`（空内容 `content-0-empty`；w0 `mid/session` 旧公式已被 C6 实现与 live 证据取代，2026-11-04） | 已闭合（设计） |
| 4 | `fork` | in | `POST /session/:sessionID/fork` — session.ts:112 / :263-275 / payload `ForkPayload` :61 | 同上 + 创造型键规则（`capability_keys.py:38-39`） | `u0_session_capability_bridge.py:77-83`；`u0_http_bridge.py:2951` / `:3608-3629`（请求头 `X-Eureka-Request-Id` / `X-Eureka-Idempotency-Key`）；`u0_capability_ledger.py:114-140`（回放/记账） | `MessageMenubar.tsx:353-359`（`eureka-fork`）；`useMessageOperations.ts:660-668`（附键）；`Topics.tsx:680-684`（fork 态） | `cap.fork:{sid}:{messageID}:{requestID}`；无 messageID → `cap.fork:{sid}:session:{requestID}` | 已闭合（设计） |
| 5 | `title.update` | in | `PATCH /session/:sessionID` — session.ts:111 / :250-262 / `UpdatePayload.title` :51-60 | 同上 | `u0_session_capability_bridge.py:84-90`；`u0_http_bridge.py:2952` / `:3631-3636` | `Topics.tsx:290-309`（重命名；**命名链 f29 主导**，f28 只接线） | `cap.title.update:{sid}:{normalizedTitle}` | 已闭合（设计） |
| 6 | `session.delete` | in | `DELETE /session/:sessionID` — session.ts:110 / :238-249 | 同上 | `u0_session_capability_bridge.py:91-97`；`u0_http_bridge.py:2953` / `:3638-3644` | `Topics.tsx:507-516`（删除话题，危险项置底） | `cap.session.delete:{sid}` | 已闭合（设计） |
| 7 | `message.delete` | in | `DELETE /session/:sessionID/message/:messageID` — session.ts:125 / :448-460 | 同上 | `u0_session_capability_bridge.py:98-104`；`u0_http_bridge.py:2954-2958` / `:3646-3650` | `MessageMenubar.tsx:1020-1035`（delete 按钮）；registry `messageMenubar.ts:14,27-40` | `cap.message.delete:{sid}:{messageID}` | 已闭合（设计） |
| 8 | `part.delete` | in | `DELETE /session/:sessionID/message/:messageID/part/:partID` — session.ts:126 / :461-471 | 同上 | `u0_session_capability_bridge.py:105-111`；`u0_http_bridge.py:2959-2963` / `:3652-3659` | `MessageMenubar.tsx:3`（DeleteIcon 导入）/ `:367-373`（编辑路径）；**f28 不新增片段入口，保留 cherry 原生** | `cap.part.delete:{sid}:{messageID}:{partID}` | 已闭合（设计） |
| 9 | `part.update` | in | `PATCH /session/:sessionID/message/:messageID/part/:partID` — session.ts:127 / :472-483 | 同上 | `u0_session_capability_bridge.py:112-118`；`u0_http_bridge.py:2964-2968` / `:3661-3672` | `MessageMenubar.tsx:367-373`（edit）/ `:795`（user-edit） | `cap.part.update:{sid}:{messageID}:{partID}:{contentHash}` | 已闭合（设计） |
| 10 | `regenerate` | in | **复用** `POST /session/:sessionID/prompt_async` — session.ts:119 / :368-381（实际 U0 路径 = `u0_kernel_adapter.py:869` `send_prompt`） | 同上 + 创造型键规则 | `u0_session_capability_bridge.py:119-125`（`reuse="prompt"`，无独立 handler） | `MessageMenubar.tsx:753`（user-regenerate）/ `:816`（assistant-regenerate）；registry `:27-40` | `cap.regenerate:{sid}:{messageID}:{requestID}` | 已闭合（设计） |
| 11 | `branch` | in | **复用** `POST /session/:sessionID/fork` — session.ts:263-275（语义不同：UI 内消息分支 ≠ 核会话分叉） | 同上 + 创造型键规则 | `u0_session_capability_bridge.py:126-132`（`reuse="fork"`；仅形状参考，**渲染层未接桥**） | `MessageMenubar.tsx:375-380`（`new-branch`，cherry 原生事件） | `cap.branch:{sid}:{messageID}:{requestID}`（**禁止与 fork 共用同一键**） | 已闭合（设计） |
| 12 | `export` | in | 无核路由（本地能力） | 无（纯呈现/文件，不进机制层） | `u0_session_capability_bridge.py:133-139`（`path=None`，`build_request` 拒绝构造） | `MessageMenubar.tsx:411-419` / `Topics.tsx:420-`（多格式导出，cherry 原生） | 无（本地幂等；`cap.export:{sid}` 可派生但不用于去重） | 已闭合（设计） |

**计数（机判）**：矩阵行 12 = `CAPABILITIES` 12 = `CAPABILITY_ROUTES` 12；核 in-scope 唯一 method+path = **10**（11 个「有核路径」capability 条目，`branch` 复用 `fork` 路由）；生产 handler = 9（`regenerate`/`branch`/`export` 无独立 handler）。

---

## 三、核侧 out-of-scope 分类（18 条，显式理由）

> 机判：`session.ts` 解析出的 28 条会话路由 = in-scope 10 + out-of-scope 18，**无未分类、无重叠、无 out 表多余**（`matrix_exhaustive.json.checks[kernel_route_classification_bidirectional]`）。

| 核路由 | 理由 |
|---|---|
| `GET /session` | 会话列表（读投影，非能力项） |
| `GET /session/status` | 会话状态（读投影） |
| `GET /session/:sessionID` | 会话详情（读投影/探活） |
| `GET /session/:sessionID/children` | 子会话列表（读投影） |
| `GET /session/:sessionID/todo` | Todo 列表（读投影） |
| `GET /session/:sessionID/diff` | 文件 diff（读投影） |
| `GET /session/:sessionID/message` | 消息列表（读投影） |
| `GET /session/:sessionID/message/:messageID` | 单条消息（读投影） |
| `POST /session` | 新建会话（不在备忘点 17 能力集） |
| `POST /session/:sessionID/abort` | 中止（eureka 另有 interrupt 通道） |
| `POST /session/:sessionID/terminate` | 终止（eureka 另有终止/守卫链） |
| `POST /session/:sessionID/init` | 初始化 AGENTS.md（不在备忘点 17） |
| `POST /session/:sessionID/share` | 分享（不在备忘点 17） |
| `DELETE /session/:sessionID/share` | 取消分享（不在备忘点 17） |
| `POST /session/:sessionID/message` | 同步 prompt（`SessionPaths.prompt`）；f28 `regenerate` 实际复用 U0 `send_prompt` → `prompt_async` |
| `POST /session/:sessionID/command` | 命令（不在备忘点 17） |
| `POST /session/:sessionID/shell` | shell（不在备忘点 17） |
| `POST /session/:sessionID/permissions/:permissionID` | 权限应答（治理通道，非能力融汇项） |

---

## 四、cherry 项分类（chatbox / 会话栏）

> **真相源声明（取代 w0 旧矩阵）**：本冻结矩阵（含 §四-2 的 `f28_wiring` 分类）是 f28 能力口径的**唯一真相源**（I5）。`test_reports/f28/w0/f28_w0_capability_matrix.md` 与本文件冲突时，**以本冻结矩阵为准**；`test_reports/f28/w1/c45_20261104/item_sets.json` 的 `matrix_source` 指向 w0 旧矩阵，属**历史输入**，其 C5-1 项集合口径按本文件 §四-2 重判（不构成第三套口径）。

> 机判逐 key 分类；未分类 key 数为 0（`matrix_exhaustive.json.checks[cherry_items_classified_against_matrix]`）。

### 4.1 chatbox 消息菜单（`MessageMenubar.tsx` + registry）

**in（指向矩阵行）**

| cherry 项 | 矩阵 capability | 证据 |
|---|---|---|
| `eureka-revert`（`data-eureka-capability="revert"`） | `revert` | MessageMenubar.tsx:335-340 |
| `eureka-compact`（`data-eureka-capability="compact"`） | `compact` | MessageMenubar.tsx:343-352 |
| `eureka-fork`（`data-eureka-capability="fork"`） | `fork` | MessageMenubar.tsx:353-359 |
| `edit`（下拉）/ `user-edit`（按钮） | `part.update` | MessageMenubar.tsx:367-373 / :795 |
| `new-branch` | `branch` | MessageMenubar.tsx:375-380 |
| `save`/`file`/`knowledge` | （out：save 原生，见下） | — |
| `export` 及其子项（`copy_message_plain_text`/`img`/`image`/`markdown`/`markdown_reason`/`word`/`notion`/`yuque`/`obsidian`/`joplin`/`siyuan`） | `export` | MessageMenubar.tsx:411-503 |
| `delete`（按钮） | `message.delete` | MessageMenubar.tsx:1020-1035；registry :14 |
| `user-regenerate` / `assistant-regenerate`（按钮） | `regenerate` | MessageMenubar.tsx:753 / :816；registry :27-40 |

**out（保留 cherry 原生，不接 eureka 机制）**

| cherry 项 | 理由 |
|---|---|
| `copy` | 纯本地复制，无核/机制语义 |
| `translate` / `translate-copy` / `translate-close` | 纯呈现层翻译 |
| `multi-select` | 纯 UI 选择模式 |
| `save` / `file` / `knowledge` / `notes` | 本地保存/知识库，不在备忘点 17 |
| `assistant-mention-model` / `useful` / `trace` / `inspect-data` | 模型选择/反馈/可观测/开发者调试 |
| `more-menu` | 容器项，非能力 |

### 4.2 会话栏（`Topics.tsx`）

**in（指向矩阵行）**

| cherry 项 | 矩阵 capability | 证据 |
|---|---|---|
| `rename` | `title.update` | Topics.tsx:290-309 |
| `delete` | `session.delete` | Topics.tsx:507-516 |
| `export` 及子项 | `export` | Topics.tsx:420-487 |
| `data-eureka-topic-state`（revert/fork 两态徽标） | `revert` / `fork` 的呈现面 | Topics.tsx:680-684；SessionItem.tsx:222-225 |

**out（保留 cherry 原生 / 归 f29）**

| cherry 项 | 理由 |
|---|---|
| `auto-rename` | 话题自动命名链，f29 主导（f28 不新增命名逻辑） |
| `topic-prompt` | 话题提示词编辑（cherry 原生） |
| `pin` | 话题固定（本地） |
| `clear-messages` | 清除消息（本地） |
| `notes` / `save` / `knowledge` | 本地保存/知识库 |
| `copy` / `img` / `md` / `plain_text` | 本地复制 |
| `topic-position` / `left` / `right` / `move` | 纯 UI 位置/移动 |
| `image` / `markdown` / `markdown_reason` / `word` / `notion` / `yuque` / `obsidian` / `joplin` / `siyuan` | `export` 子格式（已映射到 `export`，非独立能力） |

> **C5 范围澄清**：`auto-rename` / `pin` / `clear-messages` / `topic-prompt` 属 **C5 项集合**（spec C5 原文或 C5 证据项），但 f28 **不接桥** → `f28_wiring = out(native)`（逐项见 §四-2）；`copy` / `save` / `notes` / `topic-position` / `move` 不在 C5 项集合（纯 cherry 原生附加项）。

---

## 四-2、会话栏（C5）项集合冻结（`f28_wiring` 分类）

> **口径**：本表是 C5 项集合的**唯一真相源**（I5）。spec C5 原文所列 5 项**逐项**在本表落位，`f28_wiring` 显式二值：
> - `in` = f28 矩阵归口并接线/新增呈现（`rename` 接桥；`export` 保留 cherry 原生但归口矩阵；`data-eureka-topic-state` 为 f28 新增呈现）。
> - `out(native)` = 保留 cherry 原生、**不接桥**（f28 不新增/不改写）。
>
> 「在 C5 范围内」≠「f28 接桥」：前者是判据覆盖，后者是本列分类。二者不再混用。

| C5 项（spec 原文 / 证据项） | capability id | cherry 落点 | f28_wiring | 说明 |
|---|---|---|---|---|
| 编辑话题名 | `title.update` | `rename` | in | 接桥 `PATCH /api/session/:sid`；命名链 f29 主导，f28 只接线 |
| 导出 | `export` | `export` | in | cherry 原生多格式导出；矩阵归口（无桥） |
| 重新生成话题名 | `title.autorename` | `auto-rename` | out(native) | 命名链 f29 主导；f28 不接桥、不新增 |
| 固定 | `topic.pin` | `pin` | out(native) | 本地 UI 状态；f28 不接桥 |
| 清除 | `topic.clear` | `clear-messages` | out(native) | 本地清除；f28 不接桥 |
| 删除话题（C5 证据项） | `session.delete` | `delete` | in | 接桥 `DELETE /api/session/:sid` |
| 回滚态呈现（C5 证据项） | `revert.state` | `data-eureka-topic-state` | in | 只读呈现（revert 锚，Topics + SessionItem 双面） |
| 分叉态呈现（C5 证据项） | `fork.state` | `data-eureka-topic-state` | in | 只读呈现（fork 锚，Topics + SessionItem 双面） |
| 编辑话题提示词（C5 证据项） | `topic.prompt.edit` | `topic-prompt` | out(native) | cherry 原生；不在 spec 原文 5 项，作为证据项显式 out |

**机器判据**：脚本从本表解析 C5 项集合（不再用脚本内常量）并逐项核对 spec 原文 5 项；缺项/多项/非法 `f28_wiring`/`in` 项不在 12 能力矩阵内 → AssertionError。红先证 `F28_WP0_RED=c5-missing|c5-extra`。


---

## 五、幂等键冻结表（12 项）

| capability | 键（冻结） | 创造型（必须 requestID） | 备注 |
|---|---|---|---|
| `revert` | `cap.revert:{sid}:{mid}[:{pid}]` | 否 | 重复回滚收敛到同一回滚点 |
| `unrevert` | `cap.unrevert:{sid}` | 否 | 会话级 |
| `compact` | `cap.compact:{sid}:content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>` | 否 | **内容边界键**（C6 实际实现）：排除 compaction 消息后的消息 id 序列指纹；空内容 → `content-0-empty`。**w0 `mid/session` 旧公式已被 C6 实现与 live 证据取代（2026-11-04）** |
| `fork` | `cap.fork:{sid}:{mid}:{requestID}` / `cap.fork:{sid}:session:{requestID}` | **是** | 同键回放同一 child |
| `title.update` | `cap.title.update:{sid}:{normalizedTitle}` | 否 | 标题归一化后进键 |
| `session.delete` | `cap.session.delete:{sid}` | 否 | 终态幂等 |
| `message.delete` | `cap.message.delete:{sid}:{mid}` | 否 | — |
| `part.delete` | `cap.part.delete:{sid}:{mid}:{pid}` | 否 | — |
| `part.update` | `cap.part.update:{sid}:{mid}:{pid}:{contentHash}` | 否 | 内容 hash 进键 |
| `regenerate` | `cap.regenerate:{sid}:{mid}:{requestID}` | **是** | 新 assistant 回合，非重复副作用 |
| `branch` | `cap.branch:{sid}:{mid}:{requestID}` | **是** | **禁止**与 `fork` 共用同一键 |
| `export` | 无（本地） | — | 无核路由，不构造桥请求 |

**同源纪律**：派生唯一实现 = `capability_keys.idempotency_key`；桥层经 `u0_capability_ledger.derive_key` 间接调用（`u0_capability_ledger.py:56-71`）；渲染层 `useMessageOperations.ts:533-535` 使用**同一格式**构造 fork 键。桥层对调用方显式传入的键做同源校验（`u0_session_capability_bridge.py:299-310`）。

---

## 六、冻结时纠偏与已登记残余（不掩盖）

1. **`compact` 桥端点定稿**：w0 给的是「`/compact` 或 `/summarize` 二选一」；冻结 = 桥对外 `/api/session/:sid/summarize`（生产已实现 `u0_http_bridge.py:2831`），capability id = `compact`，核路由 = `summarize`。w0 的开放项至此关闭。
2. **`unrevert` 渲染落点**：设计 = 回滚态（`data-eureka-topic-state="revert"`）上的「恢复」动作；当前只有 `useMessageOperations.ts:654-657` 钩子，**无 UI 触发点**。登记为 C5 追加批残余，不在 C1 假装已实现。
3. **`regenerate` 路由字面漂移（归 C3）**：`CAPABILITY_ROUTES["regenerate"]["path"] = "/session/{session_id}/prompt"` 是**复用哨兵**，不是真实核路由；实际复用通道 = U0 `send_prompt` → 核 `POST /session/:sid/prompt_async`（`u0_kernel_adapter.py:869`；`session.ts:368-381`）。本叶**只登记不改模块0**；脚本用 `DOCUMENTED_ROUTE_DRIFT` 钉住该字面，改错即红。归 C3 追加批。
4. **`branch` ≠ `fork`**：语义不同（UI 内消息分支 vs 核会话分叉）；桥表保留 `reuse="fork"` 仅作形状参考，渲染层仍走 cherry 原生 `new-branch`；二者幂等键**分开**。
5. **`part.delete` 渲染落点**：保留 cherry 原生片段编辑/删除路径，f28 不自造入口；矩阵只登记，不计新增实现。
6. **I4 条件项**：`u0_capability_ledger` 直接 `import 模块3.capability_keys`（`u0_capability_ledger.py:64`），触及「模块间不直接 import 实现」。属 C3 架构残余（human/Geass 待裁），**不影响 C1 契约判定结论**（见 `contract_decision.json`）。
7. **C1 不判实现**：上表「实现三值」不在本文件主张；C2–C6 各自台账为准。
8. **H1 修复（C5 矩阵源）**：本文件 §四-2 为 C5 项集合唯一真相源；spec C5 原文 5 项（rename / export / auto-rename / pin / clear）逐项落位并带 `f28_wiring=in|out(native)`。`w0` 旧矩阵与 `c45_20261104/item_sets.json` 在此口径下**以本冻结矩阵为准**（§四 开头声明）。「在 C5 范围」与「f28 接桥」不再混用。
9. **H2 修复（compact 键）**：§二/§五 已改为 C6 实际内容边界键公式（`content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>`），与 `u0_http_bridge.py:385-413`（`compact_boundary_targets` / `_fetch_compact_boundary_targets`）+ `:3601-3606`（handler 传 `targets`）一致；机判钉住，注入旧公式即红。
10. **O3 残余（如实登记，不得写成已解决）**：compact 边界键基于**消息 id 序列**（排除 compaction 消息）。因此「编辑既有 part」或「切换 provider-model」若不改变消息 id 序列，**键不变 → 同键会回放旧响应**，尽管内容已变。本批无资源窗重跑 live，保留为 **O3 残余**（归 C6/后续批），本文件不声称已解决。

---

## 七、复算

```powershell
# 真机判（GREEN，两跑留档见 pytest_or_run.txt）
python test_reports/f28/wp0_design/check_matrix_exhaustive.py

# 红先证（两跑制；期望 AssertionError + rc=1，见 red_first.txt）
$env:F28_WP0_RED="extra";       python test_reports/f28/wp0_design/check_matrix_exhaustive.py
$env:F28_WP0_RED="missing";     python test_reports/f28/wp0_design/check_matrix_exhaustive.py
$env:F28_WP0_RED="c5-missing";  python test_reports/f28/wp0_design/check_matrix_exhaustive.py
$env:F28_WP0_RED="c5-extra";    python test_reports/f28/wp0_design/check_matrix_exhaustive.py
$env:F28_WP0_RED="compact-old"; python test_reports/f28/wp0_design/check_matrix_exhaustive.py
Remove-Item Env:F28_WP0_RED
```

**GREEN 实测计数**（2026-11-04，H1/H2 整改后）：核 in-scope 10 unique routes（11 entries）/ 矩阵行 12 / CAPABILITIES 12 / CAPABILITY_ROUTES 12 / session.ts 路由 28（out 18）/ chatbox 12 buttons + 24 dropdown keys / 会话栏 27 keys / eureka 锚点 `{compact, fork, revert}` / **C5 冻结表 9 行（spec 5 + 证据 4；`in` 5 / `out(native)` 4）** / **compact 键 = 内容边界键**。
