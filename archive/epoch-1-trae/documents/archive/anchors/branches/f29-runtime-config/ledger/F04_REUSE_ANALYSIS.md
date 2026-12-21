# F04-REUSE · 会话命名链路复用可行性分析（F-04 前置核查）

> **作者**：F04-REUSE（F-04 复用核查叶）
> **日期**：2026-11-08（静态）
> **性质**：**只读核查 + 静态证据**。回答人类裁决前置问题：「cherry 与 opencode 本身是否已有自动会话命名 / 命名模型路由，为什么不能复用？」**不改核、不改 cherry、不写 `public/`、不写 `current-note.md`、不写 `DECISION_SHEET.md`、不跑 live、不起 dev。**
> **写面（本叶实际）**：`test_reports/f29/f04_reuse/**`（证据域）+ `.trae/specs/f29-runtime-config/ledger/F04_REUSE_ANALYSIS.md`（本文件）。
> **四锚已读**：`.trae/specs/f29-runtime-config/{spec,topology,tasks,checklist}.md` + 同目录 `note.md`（2026-11-08）。**四锚已读: spec.md / topology.md / tasks.md / checklist.md**。另读：`PRE_LIVE_DESIGN_FORKS.md` F-04、`f29_wp0_wp8_brief.md`、`w4p1_static_brief.md`、cherry 命名/路由源码、opencode title 机制、`.eureka/config/{naming-prompt.md,settings.schema.json}`。
> **task_id**：本叶由主线程委派；**未从 task 工具结果看到自身 `task_id`，按缺失登记，不编造**；由拉起方捕获回填。
> **wall**：纯静态；F40 适配器 green+red 两 case `wall_actual_total=1.077s`（green 0.529s / red 0.527s），远低于 120s/300s 上限；preflight avail 16200.2MB（≥6144）；本进程 RSS 未越限。无 live / 无 dev / 无无界循环。
> **证据边界**：本文件只给「静态符号 + 只读 DB/索引抽样」。**live（MDLT）未跑**——按用户令「不跑 live」。因此下文「链路可用」是**代码级成立**，不是**运行时实测通过**；两者严格区分。

---

## 〇、首屏结论

1. **现有链路存在且大体可复用**：cherry 已内置**两套自动命名 + 一套共用模型路由**——
   - chat topic：`autoRenameTopic`（流结束触发）；
   - agent session：`renameAgentSessionIfNeeded`（流结束触发）；
   - 两者共用 `fetchMessagesSummary` → `getQuickModel()`（`llm.quickModel`）。
   核侧也已有**根会话自动 title**（`ensureTitle`）、**task 子会话标题**（`description + (@agent subagent)`）、**任意会话 `PATCH /session/:id` 改名**。
2. **F-04 原推断的「961 未命名 / parent 0」是误读来源**：该数字是**共享索引投影** `sessions.index.jsonl` 的状态，不是当前实例 DB 真相。dev-47 DB 抽样：**4565 会话、`未命名` 仅 28、`parent_session_id` 非空 2251**；索引 1159 个 id 中仅 **38 个**命中 dev-47 DB。⇒ **命名实际在工作；陈旧的是跨实例索引投影**。
3. **因此 F-WP8-1 / F-WP8-2 / F-WP8-5 自动消解**（零核是既有事实；两套 apply 路径 + 一套 summary/quick-model 是既有架构；提示词接线点已是 `topicNamingPrompt`）。**F-WP8-4（4–40 vs 4–48）也失去原义**——现有链路两者都不做（topic `truncateText` 15–50；agent session 不设长）。
4. **但裁决不能完全自动消解**：仍有一个**决定性残余 G1 = 索引投影归属**。`sessions.index.jsonl` 是 append-only 投影（DB 为真相），而**改名不追加索引、`registerChildSession` 根本不追加索引** → 跨实例远端行仍是「未命名 / 无父子」。修它要写 cherry **主进程**（TK-1 未覆盖），或改 FC8 口径。另有 G2（命名纪律强度）、G3（治理子会话命名）两个小分叉。
5. **建议再次呈裁，但只裁 G1（+G2/G3）**，不再重开原 5 问。证据：通道 A **green 25/25、red 13/13**（经 F40 唯一入口）。

---

## 一、逐链路核对（file:line 事实）

### 1.1 opencode 核（产物：可复用）

| 能力 | 事实（file:line） | 结论 |
|---|---|---|
| 根会话自动 title | `session/prompt.ts:200-260` `ensureTitle`；`:1143-1148` `yield* title(...).pipe(Effect.ignore, Effect.forkIn(scope))` | **已有**；异步 fork，不阻塞主流程 |
| 标题模型路由 | `prompt.ts:223-228` `agents.get("title")` → `ag.model` 或 `provider.getSmallModel(providerID)`；`:241` `retries: 2` | **已有独立路由**（小模型/专用 agent） |
| title agent | `agent/agent.ts:235-250` `name:"title"`、`native:true`、`hidden:true`、`PROMPT_TITLE`；`agent/prompt/title.txt` | **已有**（≤50 字，同语言，单行） |
| 子会话是否被核命名 | `prompt.ts:206` `if (input.session.parentID) return` | **核不给子会话自动命名**（既有事实） |
| task 子会话标题 | `tool/task.ts:206` `title: params.description + \` (@${next.name} subagent)\`` | **已有**：task/深嵌套每层有可读标题（来自 description） |
| 治理 spawn 标题 | `session/session.ts:49-56` 默认前缀 `New session - ` / `Child session - ` + `isDefaultTitle` | 治理 spawn 默认 `Child session - <ISO>`，**未命名** |
| 任意层级改名 | `server/routes/instance/httpapi/groups/session.ts:258-269` `PATCH update`；`handlers/session.ts:211-218` `payload.title !== undefined` → `setTitle` | **已有**：无需改核即可补名 |

**判读**：核侧已覆盖「根会话自动命名 + task 子会话描述标题 + 任意改名端点」。原假设「需要改核让子会话自动命名」**不成立**——task 子会话本就有标题；只有**治理子会话**仍是默认名，而它可由 `PATCH /session/:id` 补名（零核改动）。

### 1.2 cherry（产物：命名/路由可复用，索引投影有缺口）

| 能力 | 事实（file:line） | 结论 |
|---|---|---|
| chat topic 自动命名 | `renderer/src/hooks/useTopic.ts:118-191` `autoRenameTopic`；`:127` 读 `enableTopicNaming`；`:172` `fetchMessagesSummary`；`:153` `truncateText` 回退 | **已有且已授权**（D 组） |
| topic 触发点 | `renderer/src/services/messageStreaming/callbacks/baseCallbacks.ts:378` `void autoRenameTopic(assistant, topicId)` | 流结束触发 |
| agent session 自动命名 | `renderer/src/store/thunk/messageThunk.ts:593-655` `renameAgentSessionIfNeeded`；`:611` `enableTopicNaming` 门；`:620` `fetchMessagesSummary`；`:651` `client.updateSession({name})`；`:1646` 流结束后调用 | **已有**；失败静默 return（不阻塞，但无兜底名、无长度校验） |
| 命名模型路由（共用） | `renderer/src/services/ApiService.ts:442-558` `fetchMessagesSummary`；`:447` `getStoreSetting('topicNamingPrompt')`；`:448` `getQuickModel()`；`:519` 15s 超时；`AssistantService.ts:183-185` `llm.quickModel` | **已是单一 quick-model 路由** |
| 自动命名开关默认 | `renderer/src/store/settings.ts:355` `enableTopicNaming: true` | **默认开启** |
| WP9 提示词接线 | `settings.ts:357` `topicNamingPrompt: ''`；无任何代码把 `.eureka/config/naming-prompt.md` 读入该设置 | **未接线**（文件存在但未被消费） |
| 默认会话名来源 | `renderer/src/hooks/agents/useCreateDefaultSession.ts:37` `name: t('common.unnamed')` | 「未命名」是**建会话时的默认名**，不是命名失败 |

**判读**：命名触发、模型路由、提示词通道**都已存在**。缺口是：① WP9 文件未接入 `topicNamingPrompt`；② agent session 命名无纪律校验/兜底；③ 索引投影不回填。

### 1.3 索引投影（产物：**决定性缺口**）

| 能力 | 事实（file:line） | 结论 |
|---|---|---|
| 索引定位 | `workspaceSessionIndex.ts:1-24` 注释明写「**索引是投影不是真相源**（本地 DB 为权威）」；`:118-137` `appendFileSync`（append-only，失败 warn 容忍）；无 `writeFileSync` | 只追加，不重建 |
| 行 schema | `workspaceSessionIndex.ts:33-49` 含 `name`、`parent_session_id`、`deleted`、`instanceTag` | 结构够用 |
| 写路径 | `SessionService.ts:227-348` createSession 后追加（`:329`，仅 `workspaceKey` 非空）；`:589-684` updateSession **仅 `workspaceMoved`** 才追加（`:654-681`）；`:733-877` `registerChildSession` **不追加**；`:899+` `registerKernelMirrorSession` **不追加** | **改名 / 子会话登记都不写索引** |
| 读路径 | `SessionService.ts:455-457` `listRemoteWorkspaceSessions(workspaceKey, localIds)` 仅合并**远端**行；本地会话读 DB | 本地 UI 命名走 DB（正常）；索引只影响跨实例远端视图 |
| 实测基线 | `.eureka/sessions.index.jsonl`：raw 1163 / folded 1159 / `未命名` **961** / `parent_session_id` 非空 **0** | 与 F-04 背景一致 |
| 对照 DB（dev-47 抽样） | 4565 会话；`name='未命名'` **28**；`parent_session_id` 非空 **2251**；source：delegation 1746 / governance 533 / user 2286；`New session - %` 668、`Child session - %` 20、含 `subagent` 1654；**索引 id ∩ dev-47 DB = 38** | **DB 已命名且有父子链；索引严重滞后且跨实例** |

**判读**：`sessions.index.jsonl` 的「961 未命名 / parent 0」是**跨实例投影陈旧**，不是当前实例命名失败。FC8 若严格要求「索引 name 自动填充」，那是一个**投影同步**问题；若以 DB 为真相（代码注释即如此），则 FC8 的索引条款应重新解释。

---

## 二、可复用判定（阻塞点 / 性能 / 语义 / 写面）

| 能力 | 可复用？ | 阻塞点 | 性能 | 语义 | 写面 |
|---|---|---|---|---|---|
| 根会话命名 | ✅ 是 | 无 | 异步 fork，小模型，retries 2，不阻塞 | 已符合「一眼看出做什么」 | 零 |
| task/深嵌套子会话命名 | ✅ 是（description） | 无 | 零额外模型调用 | 已是可读标题；格式为 `<desc> (@agent subagent)`，非 `父: 子` | 零 |
| 治理子会话命名 | ⚠️ 部分 | 默认 `Child session - <ISO>` | 可复用 `PATCH /session/:id` | 需补名 | U0 `title.update`（TK-3）或核改（不建议） |
| chat topic 命名 | ✅ 是 | 无 | quick model + 15s 超时 | 已稳定 | 零 |
| agent session 命名 | ✅ 是 | `enableTopicNaming` + `apiKey` 门；失败静默无兜底 | quick model + 15s 超时 | 直接用 summary，无 4–40/黑名单/子格式 | 零（复用现有 `messageThunk` 路径，**无需改**） |
| 命名模型路由 | ✅ 是 | 无 | `llm.quickModel` / 核 `getSmallModel` | 单点 | 零 |
| WP9 提示词接线 | ⚠️ 部分 | 文件存在但 `topicNamingPrompt` 默认空、无 loader | 零 | 提示词可经设置注入 | 若做 loader：cherry 主进程/渲染层（未授权） |
| 索引 name / parent 回填 | ❌ 否 | 改名不写索引；子会话登记不写索引 | append 低频，成本低 | DB 已正确；索引跨实例陈旧 | **cherry 主进程 `SessionService.ts`（TK-1 未覆盖）** |

---

## 三、若可复用：最小接线 / 实现（遵守 TK-1/3/10；不碰 public）

> 本节只是**最小方案草图**，不执行、不申请写面。任何落码都先取令牌。

1. **命名本身（零改动）**：保持 `enableTopicNaming=true`；`fetchMessagesSummary` 已走 quick model。主/子命名无需新增 `sessionNaming.ts`。
2. **WP9 提示词（极小接线，二选一）**：
   - 纯配置：把 `.eureka/config/naming-prompt.md` 内容写入 cherry `topicNamingPrompt` 设置（需一个受控加载器或一次性种子），不改 `ApiService`；
   - 或保持空 → 用 i18n 默认提示词（**不接受 4–40 纪律**）。
3. **索引投影（决定性，需 G1 裁决）**：
   - 最小改法：`SessionService.updateSession` 在 `name` 变化时 append 索引；`registerChildSession`/`registerKernelMirrorSession` 插入后 append（含 `parent_session_id`）。写面 = cherry 主进程（TK-1 需补列）。
4. **治理子会话**：U0 `title.update` 补名（TK-3 队列位），失败容忍、不阻塞。

---

## 四、残余设计分叉与备选（再次呈裁用）

### G1（决定性）· 索引投影归属 / FC8 索引条款解释

- **A · 主进程补投影**：`SessionService.updateSession` 改名时 append；`registerChildSession`/`registerKernelMirrorSession` 插入后 append（含 parent）。优点：跨实例远端视图正确、FC8 原文可满足；代价：**需 cherry 主进程写面授权（TK-1 未覆盖）**，回归索引 last-wins/多实例并发。
- **B · DB 为真相，重解释 FC8**：不改索引；FC8 的「索引自动填充」改为「本地 DB 命名 + 父子链可查」，索引只做 best-effort。优点：零代码、与代码注释「DB 是真相」一致；代价：跨实例远端行仍显示「未命名/无父子」，与 FC8 原文冲突，须人类改口径。
- **C · 读时对账重建**：由索引读取侧按 DB 对账/补全。优点：不动写路径；代价：跨实例/跨进程真相不可得（远端实例 DB 不在本机），实施复杂，易造竞态，不建议。
- **推荐**：**A（若跨实例命名是产品要求）或 B（若可接受索引 best-effort）**；不建议 C。二者都属**写面/口径**决定，非技术细节，需人类裁。

### G2 · 命名纪律强度（原 F-WP8-4 并入）

- **A · 仅提示词**：用 WP9 提示词引导，不做硬校验（现有链路即此形态的近亲）。
- **B · 提示词 + 校验器 + 降级**：在命名输出后加 4–40/黑名单/子格式校验，失败降级 `父任务 + 序号`（需改 cherry 命名路径/写面）。
- **C · 延后**：先打通，纪律后补。

### G3 · 治理子会话命名

- **A · 接受默认名**（`Child session - <ISO>`）。
- **B · U0 `title.update` 补名**（TK-3）。
- **C · 改核**（不建议，触发 V2/TK-10）。

### 决策填写行（建议）

```
F-04-G1（索引投影 / FC8 口径）= ______（A 主进程补投影 / B DB为真相、放宽FC8索引条款 / C 读时对账 / 暂缓）
F-04-G2（命名纪律强度）      = ______（A 仅提示词 / B 提示词+校验器+降级 / C 延后）
F-04-G3（治理子会话命名）    = ______（A 接受默认 / B U0 title.update 补名 / 暂缓）
```

---

## 五、原 F-WP8 五个子分叉的处置（哪些自动消解）

| 原子分叉 | 复用核查后的处置 | 依据 |
|---|---|---|
| **F-WP8-1** 零核 vs 改核 | **自动消解 = A（零核）** | 核已命名根会话 + task 子会话；改核无增益，仍触 V2/TK-10 |
| **F-WP8-2** 一套 vs 两套命名 | **自动消解 = B（两套 apply，共用 summary/quick-model）** | 现状即如此：topic 与 agent session 各一套 apply，共用 `fetchMessagesSummary` |
| **F-WP8-3** 索引写者 | **不消解 → G1** | 现有写者不覆盖 rename/child；需主进程写面或改口径 |
| **F-WP8-4** 4–40 vs 4–48 | **失去原义 → G2** | 现有 topic `truncateText` 15–50、agent session 不限；两者都不是 |
| **F-WP8-5** WP9 接线点 | **自动消解 = A（现有 `topicNamingPrompt`/`fetchMessagesSummary`）** | 接线点已存在；只缺文件→设置的值 |

---

## 六、是否需再次呈裁

**需要，但已大幅收窄。** 依据用户裁决口径「若现有链路无决定性阻塞/意图对不齐则自动消解；若仍有设计分叉，给充分理由/测试证据/备选后再次呈裁」：

- **无决定性阻塞的部分**（命名触发/模型路由/两套 apply/零核/提示词通道）→ **自动消解**，不需人类再选。
- **仍有决定性分叉的部分** → **G1**：它不是「实现难」，而是：
  1. FC8 原文要求索引 name 自动填充，但索引是投影、DB 才是真相；
  2. 满足原文需 **cherry 主进程写面（TK-1）**，非本叶可自决；
  3. A/B 两种解释对「跨实例远端正名」的产品语义不同，不能由执行者代选。
- G2/G3 是纪律/覆盖范围的小分叉，随 G1 一并裁即可。

**故建议：只呈裁 G1（必选），G2/G3（可选）。**

---

## 七、证据与复算

### 7.1 通道 A（经 F40 唯一入口）

**命令（实际执行）**：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f29/f04_reuse/check_f04_reuse.py --script-arg --mode --script-arg green --script-arg --json-out --script-arg test_reports/f29/f04_reuse/channelA_green.json `
  --script test_reports/f29/f04_reuse/check_f04_reuse.py --script-arg --mode --script-arg red --script-arg --json-out --script-arg test_reports/f29/f04_reuse/channelA_red.json `
  --case-id green --case-id red --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f29/f04_reuse/f40_run --json-out test_reports/f29/f04_reuse/f40_summary.json
```

**结果**：

| case | status | 说明 |
|---|---|---|
| green | **PASS** | 25/25 静态断言（核 8 + cherry 9 + 索引 8） |
| red | **PASS** | 13/13 反事实全部抛 `AssertionError`（判据非恒真） |
| 整轮 | `exit_code=0`，`wall_actual_total=1.077s` | 远低于 5min 硬上限；无 live / 无 dev |

**证据目录**：`test_reports/f29/f04_reuse/{channelA_green.json,channelA_red.json,f40_summary.json,check_f04_reuse.py}` + `f40_run/{green,red}/` 各 10 件。

> **器械自检 / 红先证**：green 断言直接读取源码符号与索引基线（非恒真）；red 13 条反事实全部 `AssertionError`（含 `red.index_parent_present`、`red.child_registration_appends_index`、`red.rename_append_unconditional`），证明判据有区分力。索引基线为只读复算（raw 1163 / `未命名` 961 / parent 0）。

### 7.2 只读 DB 抽样（非闭合证据，仅作交叉核对）

| 面 | dev-47 `agents.db` | opencode-dev.db |
|---|---|---|
| session 总数 | 4565 | 4554 |
| `name='未命名'` | **28** | 0 |
| `New session - %` | 668 | 625 |
| `Child session - %` | 20 | 471 |
| 含 `subagent` | 1654 | 1823 |
| `parent_session_id` 非空 | **2251** | 2272 |

> **口径**：DB 抽样仅说明「当前实例 DB 已命名且有父子链」，**不是**运行时 live 通过证明；索引 id 与 dev-47 DB 交集仅 38，说明索引主要是跨实例历史投影。

### 7.3 复算命令（只读）

```powershell
python test_reports/f29/f04_reuse/check_f04_reuse.py --mode green
python test_reports/f29/f04_reuse/check_f04_reuse.py --mode red
# 正式复跑须经 F40 适配器（§7.1）；直跑仅限只读排障，不得作为闭合证据。
```

---

## 八、改文件清单（逐项）

| # | 文件 | 类型 | 写面依据 |
|---|---|---|---|
| 1 | `test_reports/f29/f04_reuse/check_f04_reuse.py` | 新建（静态复算器，通道 A） | 证据域；经 F40 入口 |
| 2 | `test_reports/f29/f04_reuse/{channelA_green,channelA_red,f40_summary}.json` + `f40_run/**` | 新建（证据） | 证据域 |
| 3 | `.trae/specs/f29-runtime-config/ledger/F04_REUSE_ANALYSIS.md` | 新建（本文件） | f29 支线 ledger |

**未改**：`public/**`、`current-note.md`、`DECISION_SHEET.md`、`.eureka/rules|skills|agents|specs|documents|.anchors`、`modules/**`、cherry、核 `opencode/**`、根 `AGENTS.md`、f29 四锚正文（仅新增本 ledger）。**未取/未用 TK-1/TK-3/TK-10 写面。**

---

## 九、三段交接

### (1) 工程过程

读 F-04 / f29 两 brief / f29 四锚与 note → 逐段核对 opencode title 链（prompt/agent/task/session/handler）→ 逐段核对 cherry 命名链（useTopic/messageThunk/ApiService/AssistantService/settings/SessionService/workspaceSessionIndex）→ 只读查询 dev-47 DB 与索引基线 → 实现静态复算器（green 25 / red 13）→ 经 F40 跑绿/红 → 写本文件。

### (2) 交接状态（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| 复用可行性核查 | **已完成（静态）** | 本文件 §一/§二 |
| 通道 A（静态） | **PASS（25/25 + 13/13）** | `f40_summary.json` |
| live（通道 B） | **未执行（按用户令不跑 live）** | 本文件 §七 |
| F-WP8-1/2/5 | **自动消解（A/B/A）** | §五 |
| F-WP8-3 → G1 | **仍为设计分叉，待人类裁** | §四/§六 |
| G2 / G3 | **待人类裁（可选）** | §四 |
| WP8 / FC8 / f29 | **`未闭合`** | 不越级宣称 |

### (3) 最终结果 / 接续入口

**结论**：命名链路（触发 + 模型路由 + 两套 apply + 零核 + 提示词通道）**可复用**；原 5 问多数自动消解。**唯一决定性残余 = 索引投影（G1）**，需人类在主进程写面（A）与 FC8 口径（B）之间选择。**本叶不写产品码、不宣称闭合。**

**接续入口**：
1. 人类裁 G1（必选）、G2/G3（可选）→ 见 §四填写行。
2. 若选 A：补列 cherry 主进程写面（`SessionService.ts`）→ 取 TK-1 → 最小改 append → 通道 A 补单测。
3. 若选 B：按 §四 B 重写 FC8 索引条款 → 更新 f29 checklist 口径。
4. 任一选择后，live 命名链验证（主/子/深嵌套 + 失败降级）按 `f29_wp0_wp8_brief §6.2` 设计执行（本叶不跑）。

**本叶 `task_id`**：未从 task 工具结果看到，按缺失登记，不编造；由拉起方回填。
