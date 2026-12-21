# f29 · WP0 静态核查 + WP8 命名打通静态设计（brief）

> **性质**：**静态 / 只读叶**。未启 dev、未跑 live、未重启核、未触共享核 4096 / 桥 8770 / 人类 Cherry 23333；**未写**产品码、核源码、`public/**`、`current-note.md`、`DECISION_SHEET.md`、rules、根 `AGENTS.md`、其他支线。
> **写面（本叶实际）**：`test_reports/f29/**`（证据域）+ `.trae/specs/f29-runtime-config/{ledger,tasks,note,checklist}.md`（append）。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md` 原文（2026-11-08）。**四锚已读: spec.md / topology.md / tasks.md / checklist.md**。
> **同读输入**：`ledger/w4p1_static_brief.md`、`ledger/s_c4_package.md`、`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2}.md`（f29/WP8 段）、`closeout_progress.md`、`topology_proposal.md §17.4`、`test_reports/f29/w4p1_static/**`、`cherry-write-surface.md` D 组、`.eureka/config/**` 现状、`test_reports/f29/**` 既有证据。
> **task_id**：本叶由主线程委派；**未从 task 工具结果看到自身 `task_id`，按缺失登记，不编造**；由拉起方捕获回填。
> **时间墙**：纯静态；F40 适配器 green+red `wall_actual_total=1.088s`（case 各 ~0.53s），远低于 120s/300s 上限；资源门 avail 13285.5MB（≥6144）。**无 live / 无 dev / 无无界循环。**
> **结论先行**：**WP0 静态核查完成，但 FC0 仍 `未闭合`**（缺 f29 支线级 V2 留痕）；**WP8 静态设计就绪，执行 `BLOCKED`**（cherry 主进程写面 + TK-3/TK-1 未授权）；**发现零核改动可行路径 → 登记分叉候选 F-WP8-1（不自行推进）**。

---

## 〇、首屏结论

1. **WP0**：核查表 + 核现态指纹已落盘（`test_reports/f29/wp0_checklist.md` + `wp0_fingerprint.json`）；核 `1.18.11` / HEAD `1882c33827` / lease `31acf043…`（pid 29888 / guard 28840 / port 4096 / generation 1 / ready）/ 端口 owner 4096=29888、8770=24132、23333=16492 / avail 13387MB。**V2 按支线留痕未落 → FC0/CP0b `未闭合`；改核路径 `阻塞`**。
2. **WP8 静态设计完成**：title 链逐段 file:line 已钉（见 §三、`test_reports/f29/wp8_static/title_chain_manifest.json`）；写面/令牌清单已列（§四）；判据（4–40 / 泛名 / 子会话格式 / 失败降级）与索引回填路径已定（§五、§六）；红先证 + 双通道计划已定（§七、§八）。
3. **零核改动路径存在**：根会话已自动命名（`prompt.ts:200-260`）、task 子会话已带描述标题（`task.ts:206`）、任意会话可 `PATCH /session/:id` 改名（`handlers/session.ts:217`）、U0 已有 `title.update`（`u0_http_bridge.py:3950-3955`）。**若采纳，WP8 不再需要 V2/TK-10** —— 属架构/拓扑取舍，**登记 F-WP8-1，不自行推进**。
4. **真正硬缺口在 cherry 主进程写面**：`messageThunk.ts`（agent session 自动命名真实入口）/ `SessionService.ts`（索引回填写者）/ `handlers/sessions.ts` / `ApiService.ts` **均未列入 cherry-write-surface D 组** → `BLOCKED`（B-WP8-1/2/3）。
5. **一致性核查**：`load-list.json` / `naming-prompt.md` 与 `settings.schema.json` **一致**（`prompt_ref` 默认 `config/naming-prompt.md`；`anchor_hotload.mode` 默认 `off`；`settings.json` **不存在**，生效面保持 off/compat）。
6. **通道 A 证据（经 F40 唯一入口）**：green **76/76** PASS；red **11/11** 反事实全抛 `AssertionError`；整轮 `exit_code=0`、`wall_actual_total=1.088s`。证据 `test_reports/f29/wp8_static/`。
7. **三值**：WP0 = `未闭合`（静态面完成，V2 留痕缺）；WP8 = `未开始`（静态设计就绪，执行 BLOCKED）；WP7/WP9 状态不因本波改变；CP2/CP3/CP4/CP6/f29 = `未闭合`。**不宣称任何闭合。**

---

## 一、WP0 · 触核前置核查（结果与指纹）

### 1.1 前置门状态

| # | 前置 | 现状 | 三值 |
|---|---|---|---|
| P1 | **V2 按支线一次性授权** | S5 批#1 已批准 V2 两 scope；**f29 支线级留痕未落**（`tasks.md §四` WP0 = 未开始；`checklist §三 CP0b` = 未闭合） | **`未闭合`** |
| P2 | **WP0 核查表** | 本叶已落盘（`test_reports/f29/wp0_checklist.md`） | **静态面完成** |
| P3 | **核现态指纹** | 已采集（`test_reports/f29/wp0_fingerprint.json`） | **已采集** |
| P4 | **令牌** | TK-10 未取得；TK-3 f29 WP8 队列位（f28 WP2→f26 WP3→f29 WP6/WP4→f29 WP8→f36）；TK-1 cherry 未覆盖主进程；TK-9 `.eureka/**` 文件级隔离可用 | **未就绪（TK-10/TK-1）** |
| P5 | **不重启核** | lease generation/guardSeq/pid 未变；端口 owner 前后一致 | **满足** |

> **门结论**：P1/P4 未满足 ⇒ **改核路径（WP4/WP6/WP8）不得启动**；WP0 静态面完成不等于 V2 批准。

### 1.2 核现态指纹（摘要；完整表见 `wp0_fingerprint.json`）

| 项 | 值 |
|---|---|
| 核版本 | `opencode@1.18.11` |
| git HEAD | `1882c33827`（worktree dirty：32 tracked modified + 6 untracked，porcelain 共 38 条） |
| 核可执行 | `.../dist/opencode-windows-x64/bin/opencode.exe` |
| 已加载配置 | `C:\Users\jopsa\.config\opencode\opencode.json`，SHA256 `5678F9BF…034E3A` |
| lease configHash | `5678f9bf…034e3a`（**与已加载配置一致**） |
| 项目配置 | `.opencode/opencode.json` SHA256 `76959C13…2086C` |
| eureka 核配置 | `.eureka/config/opencode.eureka.json` SHA256 `F2B95FB1…214B44` |
| settings.json | **不存在**（默认 off/compat） |
| lease | leaseId `31acf043-…029c8`；guardPid `28840`；pid `29888`；actualPort `4096`；state `ready`；generation `1`；adopted `false`；fallback 未用 |
| 端口 owner | 4096=`29888` / 8770=`24132` / 23333=`16492` |
| 资源 | avail `13387MB` / total `28357MB` |
| 索引基线 | `sessions.index.jsonl` 1163 行；`未命名` 961；`parent_session_id` 非空 **0**；malformed 0 |

### 1.3 核配置加载路径区段登记（file:line）

| 面 | file:line | 事实 |
|---|---|---|
| 配置根/上溯 | `config/paths.ts:14-49` | 全局 + 项目 `opencode.json(c)` + `.opencode`（受 `OPENCODE_DISABLE_PROJECT_CONFIG`） |
| 加载顺序 | `config/config.ts:402-437, 469-477` | `OPENCODE_CONFIG` → 项目 → 目录 → `OPENCODE_CONFIG_CONTENT` |
| 单次加载 | `config/config.ts:601-608` | `InstanceState.make` 按实例缓存 |
| reload | `groups/config.ts:48-54` + `handlers/config.ts:34-41` + `config/config.ts:638-645` | `POST /config/reload`；清缓存重读；**不处置会话** |
| dispose | `groups/instance.ts:43-69` + `handlers/instance.ts:24-26` + `lifecycle.ts:23-54` | `POST /instance/dispose` → 响应后 dispose |
| instruction | `session/instruction.ts:110-169` | 项目首个命中优先；每轮重读；受 mask flag 控制 |
| skill | `skill/index.ts:173-235, 259-315` | `.claude/.agents` + config dirs + `skills.paths`；InstanceState 缓存 |
| title | `session/prompt.ts:200-260, 1141-1148`；`session/session.ts:49-56, 524, 760-761`；`tool/task.ts:206`；`agent/agent.ts:235-250`；`agent/prompt/title.txt` | 根会话自动命名；**子会话不自动命名**；task 标题 = description + `(@agent subagent)`；`PATCH /session/:id` 可改名 |
| U0 title | `u0_http_bridge.py:3071, 3950-3955`；`u0_session_capability_bridge.py:84-90` | `PATCH /api/session/:sid` → `title.update` |

### 1.4 「需改核区段」逐一登记（按 WP）

| WP | 计划写面 | 静态核查结论 | 需改核源码 |
|---|---|---|---|
| WP4 屏蔽/双投影 | 核 `config/**` mask | 既有 `OPENCODE_DISABLE_PROJECT_CONFIG` + `OPENCODE_CONFIG`；FC4 已闭合 | **否（0 行）** |
| WP6 热加载 | 核 `config/**` reload/watch | 既有 `/config/reload` + `/instance/dispose`；FC6a/b 已闭合 | **否（0 行）** |
| WP8 命名 | 核 `title/**` | 现有 title/rename 能力已足够（零核改动路径） | **否（推荐）**；仅「核侧子会话自动命名」才需改 `prompt.ts:206` 等 → V2/TK-10 |

> **WP0 结论**：本轮静态核查**没有发现必须改核的区段**；四锚中「WP8 触核 title」的假设可被零核改动路径替代（**分叉候选 F-WP8-1**）。

---

## 二、WP8 · title 链路现状（逐段）

> 完整机器可读版：`test_reports/f29/wp8_static/title_chain_manifest.json`。

### 2.1 核侧

| 段 | 事实 | 影响 |
|---|---|---|
| 根会话 `ensureTitle`（`prompt.ts:200-260`） | `step===1` 异步生成；重试 2；>100 截断 97+`...` | 主会话已有自动命名 |
| 子会话早退（`prompt.ts:206`） | `if (input.session.parentID) return` | **子会话不会被核自动命名** |
| task 子会话（`task.ts:206`） | `title = params.description + " (@<agent> subagent)"` | task/深嵌套每层都有标题（依赖模型给的 description） |
| 治理 spawn（`session.ts:524`） | 默认 `Child session - <ISO>` | 治理子会话恒默认名 |
| 改名端点（`groups/session.ts:258-268` → `handlers/session.ts:217`） | `PATCH /session/:id {title}` → `setTitle` | **任意层级可改名，无需改核** |

### 2.2 U0 桥侧

| 段 | 事实 |
|---|---|
| `u0_http_bridge.py:3071` | 路由 `PATCH /api/session/:sid` → `_handle_session_title_update` |
| `u0_http_bridge.py:3950-3955` | `_forward_capability("title.update", …)` |
| `u0_session_capability_bridge.py:84-90` | `title.update` → `PATCH /session/{session_id}`（幂等） |
| `u0_task_subagent_synthesizer.py:22-23` | 识别 task 标题签名 `(@<agent> subagent)$` |

> **结论**：U0 title 改名通道已存在；WP8 若只需「改名/补名」，**不需要新增核源码**；若需「子会话自动命名编排」，可在 U0 title 区段（TK-3）加一个失败容忍的改名调用。

### 2.3 cherry 侧（两套命名系统）

| 系统 | 入口 | 现状 | 写面授权 |
|---|---|---|---|
| chat topic 命名 | `hooks/useTopic.ts:118-191` `autoRenameTopic`；`services/messageStreaming/callbacks/baseCallbacks.ts:378`；`Messages.tsx:196` | `enableTopicNaming` + 快速模型 summary + `truncateText(15–50)` + 手动编辑保护 + 锁 | **D 组已授权**（`useTopic.ts`） |
| agent session 命名 | `store/thunk/messageThunk.ts:593-655` `renameAgentSessionIfNeeded`；`hooks/agents/useUpdateSession.ts:36-50`；`SessionItem.tsx:51-52,143-155` | 快速模型 summary → `AgentApiClient.updateSession`；需 `apiKey` + `enableTopicNaming`；失败静默 return（不阻塞，但无兜底名） | **未授权**（`messageThunk.ts`/`useUpdateSession.ts` 不在 D 组；`SessionItem.tsx` 属 f28 H 组） |
| 主进程落库 | `handlers/sessions.ts:230-250` → `SessionService.updateSession:589-680` | 更新 DB 名称；**仅 workspaceMoved 才 append 索引**（645/654） | **未授权**（主进程文件未列名） |
| 索引写者 | `workspaceSessionIndex.ts:118-137` `appendFileSync` + last-wins fold；`:140-158` tombstone；`:164-178` remote list | append-only、失败容忍、无整表重建 | **未授权**（同上） |
| 提示词注入 | `ApiService.ts:447` `getStoreSetting('topicNamingPrompt')` | WP9 `naming-prompt.md` **未接线** | **未授权**（`ApiService.ts` 未列名） |

### 2.4 关键数据缺口（实测）

- `sessions.index.jsonl` 1163 行：`parent_session_id` 非空 **0** → 索引没有父子链，无法支撑「父任务: 本任务」与集群树定位（G-WP8-3）。
- 纯改名不写索引（`SessionService.updateSession` 仅 workspaceMoved 分支）→ FC8「索引 name 被自动填充」在现有写者下不可达（G-WP8-2）。
- agent session 自动命名真实入口在未授权的 `messageThunk.ts`（G-WP8-4）。

---

## 三、WP8 · 可执行设计

### 3.1 总体策略（两条可选路线）

- **路线 A（推荐，零核改动）**：cherry 渲染层/主进程命名编排 + U0 `title.update` 改名 + 索引回填；**不碰 `opencode/**`**。
- **路线 B（四锚原假设）**：改核 `prompt.ts` 的 `parentID` 早退 + title prompt，让核侧自动命名子会话；需 **V2 + TK-10**，且仍不能解决索引回填。

> 本叶**只给出设计**，路线选择登记为 **F-WP8-1**，由主线程/人类裁决；不自行改四锚。

### 3.2 精确写面清单（文件/区段/令牌/授权）

| # | 文件/区段 | 令牌 | 授权状态 | 计划改动 |
|---|---|---|---|---|
| W1 | `cherry.../renderer/src/services/sessionNaming.ts`（新） | TK-1 | **AUTHORIZED（D 组）** | 命名纯函数：`normalizeName` / `validateName` / `childName` / `fallbackName`；编排入口（可注入依赖） |
| W2 | `cherry.../renderer/src/hooks/useTopic.ts`（`autoRenameTopic` 区段） | TK-1 | **AUTHORIZED（D 组）** | 复用 W1 归一化；保留 `isNameManuallyEdited` / 锁 / fallback；**不破坏 chat topic 语义** |
| W3 | `.eureka/sessions.index.jsonl` | TK-9 | **AUTHORIZED（f29/WP8，定点追加/更新）** | append-only 名称回填行（last-wins）；禁整表重建 |
| W4 | `modules/模块0_核适配层/**`（title 区段：`u0_http_bridge.py` / `u0_session_capability_bridge.py` / `u0_task_subagent_synthesizer.py`） | TK-3 | **QUEUED**（f28 WP2→f26 WP3→f29 WP6/WP4→f29 WP8→f36） | 复用 `title.update`；如需自动补名，加失败容忍的改名调用（不阻塞） |
| W5 | `opencode/packages/opencode/src/session/prompt.ts`（`ensureTitle` 区段）+ `agent/agent.ts:235-250` + `agent/prompt/title.txt` | TK-10 | **NOT GRANTED**（需 V2 按支线留痕） | **推荐不启用**（路线 B 才需要） |
| W6 | `cherry.../renderer/src/store/thunk/messageThunk.ts`（`renameAgentSessionIfNeeded` 区段） | TK-1 | **BLOCKED（未列名）** | 归一化 + 子会话前缀 + 兜底名（agent session 真实入口） |
| W7 | `cherry.../main/services/agents/services/SessionService.ts`（`updateSession` / 新 helper 区段） | TK-1 | **BLOCKED（未列名）** | 名称变更 append 索引；子会话行 append（`parent_session_id`） |
| W8 | `cherry.../main/apiServer/routes/agents/handlers/sessions.ts`（patch 区段） | TK-1 | **BLOCKED（未列名）** | 若选路由层触发命名/回填 |
| W9 | `cherry.../renderer/src/services/ApiService.ts`（`fetchMessagesSummary` prompt 区段） | TK-1 | **BLOCKED（未列名）** | WP9 提示词接线点 |

> **写面结论**：W1–W5 可覆盖「命名归一 + 核 title 改名 + 索引追加（若 U0 能写索引——当前不能）」，但 **W6/W7 是 FC8 的必要写者**（agent session 自动命名 + 索引回填），当前未授权 → **BLOCKED**。

### 3.3 每步判据

| 步 | 判据（可机判） |
|---|---|
| S0 前置 | V2 留痕 / F-WP8-1 裁决；TK-3 取得；W6/W7 授权或替代方案；TK-9 文件级隔离；offset 端口 FREE；avail ≥6144；无核重启 |
| S1 归一化 | `4 ≤ len ≤ 40`（硬上限 48 仅容忍）；单行、无控制符；非泛名黑名单；含 CJK/Latin；不堆叠标点/emoji |
| S2 子会话格式 | `父任务(≤12 字) + 冒号(:/：) + 本任务`；父任务头与父名匹配（允许截断到 12） |
| S3 失败降级 | 模型错误 / 超时 / 空输出 → `父任务: 子任务 N`；**不阻塞会话创建**；不抛到 UI |
| S4 核 title | `PATCH /session/:id` 后 `GET /session/:id.title` 读回 = 目标名；幂等；失败容忍 |
| S5 索引回填 | append-only 新行；last-wins 后 `name` = 目标名；`parent_session_id` 有值；**不整表重建**；重复事件不产生重复生效行 |
| S6 主/子/深嵌套 | 主会话非「未命名」；task 子会话标题含任务描述；深嵌套 ≥3 层每层有可辨识名；集群树可读 |
| S7 幂等/降级 | SSE 重放 / 重复事件不重复改名；命名失败不阻断 `session.created` 链路 |

### 3.4 `.eureka/sessions.index.jsonl` 回填路径

- **物理路径**：`<workspace_key>/.eureka/sessions.index.jsonl`（`workspaceIndexPath`，`workspaceSessionIndex.ts:55-60`）。
- **行形状**：`{id, agent_id, agent_type, name, accessible_paths, model, source, parent_session_id, created_at, updated_at, workspace_key, instanceTag?, deleted?}`。
- **写语义**：**append-only**；读侧 `foldRowInto` last-wins；`deleted:true` 剔除；半行跳过 warn。
- **所需补的两类行**：
  1. **改名行**：同 `id` + 新 `name`（last-wins 生效）。触发点 = `SessionService.updateSession` 检测到 `name` 变化（**W7，未授权**）。
  2. **子会话行**：`registerChildSession` / `registerKernelMirrorSession` 插入 DB 后 append（含 `parent_session_id`）（**W7，未授权**）。
- **现有落点**：`createSession` 成功后 append（`SessionService.ts:329`）；搬仓时旧 tombstone + 新 append（645-666）。**其余路径不写**。
- **禁止**：整表重建 / truncate / 覆盖写；渲染层直接写索引（会与主进程写者竞态）。

### 3.5 失败降级设计

- `sessionNaming.ts` 所有入口 **try/catch + 返回值**，不抛穿到会话创建链。
- 空/超时/模型错 → `fallbackName(parent, seq)`。
- 核 title 改名失败 → 保留现有标题（task 子会话已有 description 标题），**不回滚会话**。
- 索引 append 失败 → 主进程现有 `appendLine` 已 **warn 容忍**（projection drift tolerated）；DB 仍为真相源。

---

## 四、一致性核查（`.eureka/config` × `settings.schema.json`）

| # | 项 | 结果 |
|---|---|---|
| C1 | `settings.schema.json#naming.prompt_ref.default` = `config/naming-prompt.md`，且 `.eureka/config/naming-prompt.md` 存在 | **一致** |
| C2 | `anchor_hotload.mode.default = off`；`load-list.activation.switch = .eureka/config/settings.json#anchor_hotload`；`current_state=not_activated` | **一致**（清单不生效） |
| C3 | `load-list.mode = conservative` ∈ schema enum `{off, conservative, full}` | **一致** |
| C4 | `load-list` 仅启用 `current-note.md`（core / risk medium）；`AGENTS.md` disabled | **一致**（保守不变式） |
| C5 | `enabled_tokens = 13927` = 启用锚点 token 之和；`≤ budget 16384` | **一致** |
| C6 | `settings.example.json#anchor_hotload.anchors = ["current-note.md"]` = load-list enabled 路径 | **一致** |
| C7 | `.eureka/config/settings.json` **不存在** | **生效面保持 off/compat**（未创建） |
| C8 | `naming-prompt.md` 规则 4–40（硬上限 48） vs 既有 checker 接受 4–48 | **口径不一致（G-WP8-6）**；建议产品口径 4–40，48 仅容忍带 |
| C9 | `load-list.estimate.method` 为 agent 代理（ceil(chars/1.6)），schema 无 token 字段 | **设计差**（非契约冲突）；live 需实测 |

> **结论**：契约文件**无冲突**；C8/C9 为需要冻结的口径差，登记见 §六/§七。

---

## 五、红先证设计

### 5.1 静态红先证（已执行，通道 A）

- 已实现 `test_reports/f29/wp8_static/check_wp8_static.py`：
  - GREEN **76/76**：契约一致性、命名语料（正例 4 / 反例 8）、子会话格式、title 链符号、索引基线。
  - RED **11/11**：反事实全部抛 `AssertionError`（判据非恒真）。
- 证据：`channelA_green.json` / `channelA_red.json` / `f40_summary.json` + `f40_run/{green,red}/` 各 10 件；经 **F40 唯一入口**。

### 5.2 live 红先证（设计，未执行）

| RED 用例 | 反事实期望 | GREEN 对应用例 |
|---|---|---|
| R1 坏命名 | 注入/构造 `未命名` → 命名 oracle 必须判红（`AssertionError`） | 合规名 `f29: 校核 load-list` |
| R2 超长 | 41/60 字符 → 判红 | 40 字符边界 |
| R3 子会话无冒号 | `校核 load-list`（无父前缀）→ 判红 | `f29: 校核 load-list` |
| R4 失败阻塞 | 令命名函数抛错，断言「会话创建被阻塞」→ 必须失败 | 会话仍创建 + 兜底名 |
| R5 索引整表重建 | 断言存在 `writeFileSync`/truncate → 判红 | append-only |
| R6 索引未回填 | 断言索引 `name` 仍「未命名」→ 判红 | last-wins 新行生效 |
| R7 重复行 | 同一事件两次 → 断言生效行数 >1 → 判红 | 幂等后 1 行 |
| R8 父子链缺失 | 子会话行 `parent_session_id` 为空 → 判红 | 父 id 有值 |

> 纪律：每案先报「观测动作确实发生」（DOM 命中 >0 / 注入核侧可检索 / PID+端口 owner / reload timeOrigin），再报红绿；不成立 → `UNDECIDABLE`。

---

## 六、双通道测试计划

### 6.1 通道 A（静态 / 契约）

| 用例 | 判据 | 状态 |
|---|---|---|
| A1 命名纯函数 | 4–40 / 黑名单 / 子会话格式 / 兜底 | **静态已绿 76/76** |
| A2 契约一致性 | load-list / naming-prompt / settings.schema / example / settings.json 缺失 | **静态已绿** |
| A3 title 链符号 | `ensureTitle` 早退、`task.ts:206`、`PATCH /session/:id`、U0 `title.update`、索引 append-only | **静态已绿** |
| A4 索引 last-wins / tombstone | 主进程单测（`workspaceSessionIndex` 折叠函数） | **未执行**（需执行批；主进程测试写面不在本叶） |
| A5 `sessionNaming.ts` TS 单测 | normalize / child / fallback / 幂等 | **未执行**（新文件落地后） |
| A6 红先证两跑 | RED 反事实 + GREEN 正向 | **静态已成立；TS/live 待跑** |

### 6.2 通道 B（真实会话命名 live，设计）

**前置门（不过门不注入）**：
1. 实例归属：`OFFSET_REGISTRY` + `runtime_ports_dev-<N>.json` + 实际 owner 一致；**建议 offset 47 或 48**（11:27 实测 5220/9380/23380、5221/9381/23381 均 FREE）。
2. 端口三源对账：`runtime_ports` == 渲染层实际口 == 主进程 `getStatus.config_port` == 实际 LISTEN owner。
3. agent API 200；eureka 状态 `madokaEnabled=true`（真实 UI 开关）；路由 `#/agents`；provider/model/apiKey 就绪；textarea >0 / send enabled。
4. 资源：avail ≥6144MB（开工 13285.5MB）；本实例 RSS <1GB；共享核 4096 / 桥 8770 / 人类 23333 **只读 attach，不重启/不替换**。

**触发路径（MDLT）**：
- 受控 textarea 原生 setter + `input` + Enter 注入提示词；
- 轨迹 1：主会话创建 → 断言主会话名非「未命名」；
- 轨迹 2：主会话拉起 `task` 子会话 → 断言子会话名含任务描述 / `父: 任务` 格式；
- 轨迹 3：子会话再拉起深嵌套（≥3 层）→ 断言每层有可辨识名；
- 轨迹 4：触发一次命名失败（错误模型/空输出）→ 断言会话仍创建 + 兜底名。

**机判判据（逐环）**：
- 核 `GET /session/:id` 的 `title`；
- cherry 会话列表 / `SessionItem` 显示名；
- `.eureka/sessions.index.jsonl` fold 后 `name` 与 `parent_session_id`；
- 集群树节点标签（f27 消费）；
- 无「未命名」残留；无重复生效行；无阻塞（会话创建时间不因命名失败显著抬升）。

**时间墙 / 四值**：单案 ≤120s；step 读回 10s 无变化 = `step_timeout`；stall 30s；`PASS/FAIL/BLOCKED/UNDECIDABLE` 四值；`BLOCKED/UNDECIDABLE` 不得写成产品红/绿。

**证据落点**：`test_reports/f29/wp8_live/**`（本叶不执行）。

---

## 七、BLOCKED / 分叉候选

### 7.1 BLOCKED（需跨线令牌 / 公共契约 / 写面授权）

| ID | 缺口 | 影响 | 解除条件 |
|---|---|---|---|
| **B-WP0-1** | f29 支线级 V2 留痕未落（仅 S5 批#1） | 改核路径阻塞；FC0 未闭合 | 主线程 GN-004 + 人类裁决，落 f29 侧记录 |
| **B-WP0-2** | TK-10 未取得 | 路线 B 不可启动 | 同 B-WP0-1 |
| **B-WP8-1** | `messageThunk.ts`（agent session 自动命名真实入口）未列入 cherry D 组 | FC8 无法覆盖 agent session 自动命名 | 人类补列写面 / 改由 U0 编排 |
| **B-WP8-2** | `SessionService.ts` / `handlers/sessions.ts` / `workspaceSessionIndex.ts` 未授权 | 索引回填 + 父子链不可达（FC8 硬缺口） | 人类补列主进程写面 / 新专线命名 IPC |
| **B-WP8-3** | `ApiService.ts` 未授权 | WP9 提示词无法接线到 summary | 补列或改由 `sessionNaming.ts` 自带提示词 |
| **B-WP8-4** | TK-3 队列位未到（f29 WP8 在 f29 WP4 之后） | U0 侧自动补名不可开工 | 按 TK-3 队列取令 |
| **B-WP8-5** | `sessions.index.jsonl` 当前无父子链（parent 非空 0） | 「父任务: 本任务」与集群树定位缺数据 | B-WP8-2 解除后补行 |

### 7.2 分叉候选（架构/拓扑取舍，呈主线程/人类）

| ID | 分叉 | 选项 | 本叶立场 |
|---|---|---|---|
| **F-WP8-1** | **WP8 是否需要触核 title** | A 零核改动（推荐）/ B 改核子会话自动命名（V2+TK-10） | 静态证据支持 A；**不自行改四锚** |
| **F-WP8-2** | chat topic 命名 vs agent session 命名 | A 统一为一套编排 / B 显式分列两套并分别闭合 / C 仅覆盖 agent session | **必须显式裁决**；不得把 topic 绿证当 agent session 绿证 |
| **F-WP8-3** | 索引写者归属 | A 主进程 `SessionService`（推荐，原子性最好）/ B 新命名 IPC / C U0 直写 | 需人类裁决 + 写面授权 |
| **F-WP8-4** | 命名长度口径 | A 产品 4–40（推荐）/ B 4–48（硬上限当口径） | 需冻结；建议 A |
| **F-WP8-5** | WP9 提示词接线点 | A `ApiService.fetchMessagesSummary`（需授权）/ B `sessionNaming.ts` 自带提示词/模型调用 / C 后置批 | 需裁决 |

---

## 八、产出物清单

| # | 文件 | 类型 |
|---|---|---|
| 1 | `test_reports/f29/wp0_checklist.md` | WP0 核查表 |
| 2 | `test_reports/f29/wp0_fingerprint.json` | 核现态只读指纹 |
| 3 | `test_reports/f29/wp8_static/title_chain_manifest.json` | title 链 file:line + 写面/令牌 + 缺口 |
| 4 | `test_reports/f29/wp8_static/check_wp8_static.py` | 静态复算器（通道 A） |
| 5 | `test_reports/f29/wp8_static/channelA_{green,red}.json` / `f40_summary.json` / `f40_run/**` | F40 证据 |
| 6 | `.trae/specs/f29-runtime-config/ledger/f29_wp0_wp8_brief.md` | 本文件 |
| 7 | `.trae/specs/f29-runtime-config/{tasks,note,checklist}.md` | append（本批记录） |

**未改**：`public/**`、`.eureka/**` 实体（仅只读）、`modules/**`、`cherry/**`、核 `opencode/**`、根 `AGENTS.md`、`current-note.md`、`DECISION_SHEET.md`、`settings.json`（保持不存在）。

**回退点**：删除上述 1–7（第 7 项仅删本批追加段）即可；核/端口/lease 未改动。

---

## 九、三段交接

### (1) 工程过程（按序）

1. 逐份读 f29 四锚 + note 原文；同读 `w4p1_static_brief`、`s_c4_package`、`DECISION_ALIGNMENT` / `S5_REPLAN_v2` f29/WP8 段、`closeout_progress`、`topology_proposal §17.4`、`test_reports/f29/w4p1_static/**`。
2. 只读采集核现态指纹（版本 / git HEAD / lease / 配置 hash / 相关文件 mtime+SHA256 / 端口 owner / 资源）。
3. 只读核对核配置加载路径与 title 链（file:line），确认 WP4/WP6/WP8 的改核必要性。
4. 只读核对 `.eureka/config/{load-list,naming-prompt}` × `settings.schema.json` 一致性；确认 `settings.json` 不存在。
5. 产出 WP0 核查表 + 指纹 + title 链 manifest。
6. 实现静态复算器并经 **F40 唯一入口**跑 green/red（76/76、11/11）。
7. 写本 brief + append `tasks v21` / `note §二十六` / `checklist §二十七`。

### (2) 交接状态（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| WP0 静态核查表 | **已完成（静态面）** | `wp0_checklist.md` |
| 核现态指纹 | **已采集** | `wp0_fingerprint.json` |
| WP0 / FC0 | **`未闭合`** | 缺 f29 支线级 V2 留痕（B-WP0-1） |
| CP0b | **`未闭合`** | 同上 |
| WP8 静态设计 | **已完成** | 本文件 §二~§六；manifest |
| WP8 / FC8 | **`未开始`（执行 BLOCKED）** | B-WP8-1/2/3/5；F-WP8-1 未裁 |
| 通道 A（静态） | **PASS（76/76 + 11/11）** | F40 证据 |
| 通道 B（live） | **未执行（设计已定）** | §6.2；本叶不跑 live |
| CP2 / CP3 / CP4 / CP6 / f29 | **`未闭合`** | 不越级宣称 |

### (3) 最终结果 / 接续入口

**验证结论**：WP0 静态面与 WP8 静态设计面可复算通过；索引/title 链的硬缺口已定位到**具体文件与行号**；零核改动路径存在但需裁决。

**接续入口（优先级）**：
1. **主线程/人类裁 F-WP8-1**（零核 vs 改核）→ 决定是否还需要 V2/TK-10。
2. **裁 F-WP8-2/F-WP8-3**（命名系统范围 + 索引写者）→ 决定 cherry 写面补列清单。
3. 补列 B-WP8-1/2/3 的主进程 / renderer 写面（人类授权）→ 解除 BLOCKED。
4. 取 TK-3（U0 title 区段）→ 执行 U0 自动补名（若选）。
5. 静态 TS 单测（`sessionNaming.ts` + 索引折叠）→ 通道 A 补全。
6. live 前置门通过后，按 §6.2 在 offset 47/48 跑三轨迹 + 失败降级。

**本叶 `task_id`**：未从 task 工具结果看到，按缺失登记，不编造；由拉起方回填。
