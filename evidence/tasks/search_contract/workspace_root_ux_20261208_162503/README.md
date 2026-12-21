# workspace_root UX 只读测绘（第二批②）

> 角色：workspace-root UX 只读测绘叶（第二批②）。**只读**，不写生产代码，不自闭合。
> 证据目录：`test_reports/search_contract/workspace_root_ux_20261208_162503/`
> 输入证据：`test_reports/search_contract/activation_root_20261208_160457/`（根修正复跑）、`dev58_persist_start_dev.log`
> 时间：2026-12-08 16:25（本机）。

## 〇、三项纪律召回记录（本节点）

- **翁法罗斯之环（M4-ringofamphoreus）**：我是只读测绘叶，节点=检测/只读测绘，执行 M4 §四节点1（检测）+ 只读叶角色；产物=本测绘表+流程图+选项+闸门包；证据=本目录。只读叶，无下级委派（传递义务 N/A）。
- **石心十人（TSL = cross-branch-coordination）**：执行 §五步0 检测 + §七卡4/卡6（只读，不动他方资产）；共享面识别=cherry 写面 vs 核侧。
- **lelouch（G0-zero-mask-meta-discipline-ritual）**：按 G0 角色路由=叶（完成自身闭合、自建产物请独立复核、不越级宣称闭合）。

---

## 一、三个问题的直接回答

### Q1 用户从产品入口如何得到“项目根”的工具工作区？

**工具根 = `session.accessible_paths[0]`**（会话级），经 `EurekaAgentService` 映射成核 `location.directory` → 核 `metadata.workspace_root` → `CURRENT_REPO_ROOT`。因此“得到项目根工作区”= 让该会话的 `accessible_paths[0] = D:/eureka_agent`。产品里有三条可用路径：

1. **eureka agent（chatbox/eureka 入口）**：自动。`initEurekaAgent` 建行时 `accessible_paths: [projectRoot]`（`AgentService.ts:422,438`；projectRoot = `EUREKA_PROJECT_ROOT || getProjectRoot()`）。选它即得项目根。
2. **手动切根**：`#/agents` 会话的聊天导航条里有一个文件夹标签（`SessionWorkspaceMeta`，`AgentContent.tsx:93`）——点击 → `selectFolder` → 把所选目录**前置为 `accessible_paths[0]`**（`SessionWorkspaceMeta.tsx:39-52,80-91` + `workspacePathsSync.ts:17-21`）。切根后下一轮 prompt 携带新 `location.directory`，核 `repo_root` 更新（W6-A2）。
3. **建 agent 时指定目录**：agent 设置里改 `accessible_paths`（新会话继承 `{...agent,...req}`，`SessionService.ts:615-618`）。

**关键缺口**：路径 2 的控件是一个**小文件夹标签**（显示末段目录名，如 `t-default`），不是显式“工作区根”选择器；输入区/ composer 的 `@ 选择路径` 是**附件/引用路径**，不改根。故用户从默认入口“看不出/找不到”如何把根指向项目仓。

### Q2 默认根为何是 agent data dir？

`cherry-assistant-default`（内建 Cherry Assistant）的 `id.substring(id.length-9) = "t-default"`，创建时 `accessible_paths` 为空 → `BaseService.resolveAccessiblePaths` 兜底为 `{userData}/Data/Agents/{shortId}` = `.../Data/Agents/t-default`（`BaseService.ts:286-292` + `utils/index.ts:53-69`）。实证：`dev58_persist_start_dev.log:467` → `workspaceKey: '.../dev-58/userdata/data/agents/t-default'`。**这是 cherry 内建 code-agent 的 legacy 兜底，不是 f44 设计。**

### Q3 最小 UX 修复是什么？

**根修（推荐）= 让 `#/agents` 默认 agent 的工作区默认指向项目根**（`EUREKA_PROJECT_ROOT`），而非 data dir；**辅助 = 把已有的 `SessionWorkspaceMeta` 选择器显性化为“工作区根”入口**。两者都落在**当前未授权文件**上（见 §七闸门包），本叶**不写**，交人类授权。

---

## 二、workspace_root 产生链测绘表（file:line 证据）

| # | 环节 | 文件:行 | 事实 |
|---|---|---|---|
| 1 | 用户数据根 | `cherry-studio-v1.9/src/main/utils/index.ts:53-69` | `getDataPath()` = `path.join(app.getPath('userData'),'Data')` |
| 2 | **默认根兜底（根因）** | `.../agents/BaseService.ts:286-292` | 空 `accessible_paths` → `path.join(getDataPath(),'Agents', shortId)`，`shortId=id.substring(id.length-9)` |
| 3 | 内建 assistant 建行 | `.../agents/services/AgentService.ts:244-267` | `resolveAccessiblePaths([], id)` → `{dataPath}/Agents/t-default`（id=`cherry-assistant-default`） |
| 4 | eureka agent 建行 | `.../AgentService.ts:422,428-440` | `projectRoot = EUREKA_PROJECT_ROOT || getProjectRoot()`；`accessible_paths:[projectRoot]` |
| 5 | 内建 bootstrap | `.../builtin/BuiltinAgentBootstrap.ts:31-33,70-76` | 并行 init 三内建；`ensureDefaultSession` 用 `createSession(agentId,{})` 建默认会话 |
| 6 | 会话建行继承 | `.../SessionService.ts:615-618` | `sessionData = {...agent, ...req}` → 新会话继承 agent.accessible_paths |
| 7 | workspace 键 | `.../SessionService.ts:632` + `.../workspaceKey.ts:38-43` | `workspaceKeyFromPaths(accessible_paths)` = 归一化 `[0]` |
| 8 | 会话行落库 | `.../SessionService.ts:636-660,680-688` | `workspace_key` 落库；显式仓 upsert 目录 |
| 9 | **workdir 解析** | `.../EurekaAgentService.ts:1513` | `workdir = session.accessible_paths[0] || EUREKA_PROJECT_ROOT` |
| 10 | 建核会话 | `.../EurekaAgentService.ts:2042-2053` | `payload.location = { directory: workdir.replace(/\\/g,'/') }` |
| 11 | prompt 逐轮切根 | `.../EurekaAgentService.ts:2082-2083` | `payload.location` 随 workdir 下发（W6-A2） |
| 12 | 核 create_session | `modules/模块i_EurekaProkaryon/session/execution.py:1592-1611` | 优先 `location.directory`，其次 `metadata.workspace_root`；**绝对+存在校验**，非法 400；存 `metadata.workspace_root` |
| 13 | 会话根持久 | `execution.py:1699,1736` | 出生事实 `workspace_root` + `SessionState.repo_root` |
| 14 | turn 绑定 | `execution.py:2556-2561` | `CURRENT_REPO_ROOT.set(_workspace_root(sess, config))` |
| 15 | 工具根 | `session/builtin_tools.py:1292-1294` | `_repo_root_path() = CURRENT_REPO_ROOT.get() or REPO_ROOT`；`read/grep/glob/list` 用它 |
| 16 | 应用根回退 | `session/prompt_assembly.py:94-99` | `_workspace_root = sess.repo_root or config.repo_root`（AGENTS.md 注入等） |
| 17 | UI 默认 agent | `R/pages/agents/AgentPage.tsx:58-62` + `hooks/agents/useAgents.ts:42` | `setActiveAgentId(agents[0])`；agents 按 `sort_order asc` → 内建 code-agent 常居首 |
| 18 | 工作区标签选择器 | `R/pages/agents/components/AgentChatNavbar/SessionWorkspaceMeta.tsx:39-52,80-91` | 点击文件夹标签 → `selectFolder` → `updateSession({accessible_paths: promoteAccessiblePath(...)})` |
| 19 | 标签渲染 | `.../AgentChatNavbar/AgentContent.tsx:93,101-103` | 渲染 `SessionWorkspaceMeta` + `OpenExternalAppButton(workdir=accessible_paths[0])` |
| 20 | 前置为根 | `.../AgentChatNavbar/workspacePathsSync.ts:17-21` | `promoteAccessiblePath` = 所选前置为 `[0]` |
| 21 | IDE roots 双向同步 | `.../AgentChatNavbar/useAccessiblePathsIdeSync.ts:40-67` | session→IDE addRoot；IDE→session 差集**追加尾部**（不改 `[0]`） |
| 22 | 新建默认会话 | `R/hooks/agents/useCreateDefaultSession.ts:34-40` | `createSession({...agent})` → 继承 agent 根 |
| 23 | 路由 | `R/renderer/src/Router.tsx:96` | `#/agents` → `AgentPage` |
| 24 | 实证 | `test_reports/dev58_persist_start_dev.log:467` | `workspaceKey: .../data/agents/t-default`（cherry-assistant-default） |

---

## 三、根流程图

```mermaid
flowchart TD
  U[用户进入 #/agents] --> AP[AgentPage: setActiveAgentId agents[0]]
  AP --> AG[cherry-assistant-default / 内建 code-agent]
  AG -->|accessible_paths 空| BS[BaseService.resolveAccessiblePaths 兜底]
  BS --> DD["{userData}/Data/Agents/t-default  ← 默认根(数据目录)"]
  U2[用户进入 chatbox/eureka] --> EU[eureka agent]
  EU -->|initEurekaAgent| PR["EUREKA_PROJECT_ROOT (D:/eureka_agent)  ← 项目根"]

  DD --> SS[SessionService.createSession: {...agent,...req}]
  PR --> SS
  SS --> WK[workspace_key = norm accessible_paths[0]]
  WK --> EAS[EurekaAgentService: workdir = accessible_paths[0] || EUREKA_PROJECT_ROOT]
  EAS -->|POST /api/session location.directory| KER[核 execution.create_session]
  KER -->|abs+isdir 校验| META[metadata.workspace_root / SessionState.repo_root]
  META -->|turn| CRT[CURRENT_REPO_ROOT]
  CRT --> TOOL["read/grep/glob/list 以 CURRENT_REPO_ROOT 为 universe"]

  META -. 手动切根 .-> SWM[SessionWorkspaceMeta 点击文件夹标签]
  SWM -->|promoteAccessiblePath 前置[0]| SS
```

**结论**：默认 `#/agents` 走“数据目录”分支 → 结构搜索 universe = `Data/Agents/t-default`（仅 `.eureka/` + 样例文件）→ 看不到项目仓；eureka 入口走“项目根”分支 → 结构搜索覆盖 `D:/eureka_agent`。

---

## 四、12:09 事故 vs `#/agents` t-default 的创建路径对比

| 维度 | 12:09 chatbox/eureka 会话（D:/eureka_agent） | `#/agents` t-default 会话（Data/Agents/t-default） |
|---|---|---|
| 入口 | chatbox / eureka 入口 | `#/agents` 默认落位 |
| agent | `type='eureka'`（动态 id） | `cherry-assistant-default`（`type='code-agent'`） |
| 建行者 | `AgentService.initEurekaAgent` | `AgentService.initBuiltinAgent` |
| 根来源 | `accessible_paths:[projectRoot]`（`AgentService.ts:438`） | `resolveAccessiblePaths([],id)` 兜底（`AgentService.ts:245` + `BaseService.ts:286-292`） |
| workdir | `D:/eureka_agent` | `.../Data/Agents/t-default` |
| 核 workspace_root | `D:/eureka_agent`（复跑三证一致） | `.../Data/Agents/t-default`（dev58 日志实证） |
| 结构搜索 | 覆盖项目仓，glob/list FOUND | 只覆盖数据目录，看不到项目仓 |

> 注：12:09 事故会话的 `workspace_root` 经复跑证实应为 `D:/eureka_agent`；上一轮误记 `Data/Agents/t-default` 的会话是 **`#/agents` 默认入口**，不是 12:09 事故会话本身。两者是“正确根”与“默认入口错根”的对照。

---

## 五、UI 现状：工作区选择器/展示/@/附件/IDE根/agent设置 是否影响工具根

| 控件 | 位置 | 是否影响工具根 | 说明 |
|---|---|---|---|
| **工作区标签（`SessionWorkspaceMeta`）** | 聊天导航条（`AgentContent.tsx:93`） | **是** | 点击→选目录→**前置为 `accessible_paths[0]`**→影响后续轮 root。**但只是小文件夹标签，非显式“工作区根”选择器** |
| `OpenExternalAppButton` | 导航条（`AgentContent.tsx:101`） | 否 | 只是打开外部 App，`workdir=accessible_paths[0]` 只作参数 |
| `@ 选择路径` / 附件 | 输入区 | **否** | 附件/引用路径级（`AgentSessionInputbar.tsx:146` 把 accessiblePaths 传给工具做文件解析），**不改 `[0]`** |
| IDE roots | 模块8 IDE 面板 | **部分** | `useAccessiblePathsIdeSync` 双向同步：IDE→session 差集**追加尾部**，不改 `[0]`；除非移除 `[0]` 否则根不变 |
| agent 设置 | `AgentSettingsPopup` | **间接** | 改 agent.accessible_paths → 新会话继承；已存在会话需手动切 |
| 默认 agent 选择 | `AgentPage.tsx:58-62` | **是（隐式）** | 直接取 `agents[0]`（sort_order asc），**不读 `defaultAgent` 设置**，内建 code-agent 常居首 |

**结论**：存在“能改根”的控件（`SessionWorkspaceMeta`），但**不显性、不叫“工作区根”、不在输入区**；默认入口又不主动指向项目根。

> **与既有证据对账**：`activation_root_20261208_160457/README.md:58` 记“当前 UI 无可见工作区选择器”。本测绘更正为更精确口径：**存在**一个 `SessionWorkspaceMeta` 文件夹标签（`AgentContent.tsx:93`）可切根，但它①仅显示末段目录名（如 `t-default`），②不标注“工作区根”，③不在输入区/首屏显眼处。故“用户看不出/找不到”这一**可用性缺口结论不变**；差异仅在“有无控件”的措辞——有控件但不显性。`@ 选择路径` 确为附件/引用路径、非根，与原证据一致。

---

## 六、per-session root（f44）是设计还是回归？

- **设计**：`execution.py` W6-A/W6-A2 实现“会话级工作目录”，`workspace_root` 随 `location.directory`/`metadata` 持久化，逐轮可切根；f44 D3 复跑证成 `per-session 根读面 metadata.workspace_root=A`、A→B 热加载、逐轮切根（`.trae/specs/f44-runtime-bundle/tasks.md:54`、`note.md:972`）。**工具根 = 会话根是设计。**
- **“默认根=数据目录”是 legacy 兜底，不是 f44 设计**：来自 cherry 原有 `BaseService.resolveAccessiblePaths`，仅当 `accessible_paths` 为空时生效；eureka agent 显式传 projectRoot 即绕开。因此对“项目检索”场景，`#/agents` 默认 code-agent 落 data dir 是**回归/产品缺口**（f44 未覆盖默认入口的根选择），不是 f44 期望行为。
- **项目检索的正确入口**：① eureka agent（chatbox/eureka 入口）；② `#/agents` 里手动点文件夹标签切到项目根；③ 建/选一个 `accessible_paths[0]=D:/eureka_agent` 的 agent。**目前无显式“工作区根”按钮。**

---

## 七、最小 UX 修复选项对比 + 推荐

> 共同前提：工具根 = `session.accessible_paths[0]`。所有选项最终都作用于“让默认入口的会话根 = 项目根”。

### 选项 A — 默认 `#/agents` 新会话绑定项目根（根修，推荐）
- 思路：内建 code-agent 建行时把根设为 `projectRoot`（或会话建行时把空根兜底为 `EUREKA_PROJECT_ROOT`）。
- 改动点（逐文件）：`cherry-studio-v1.9/src/main/services/agents/services/AgentService.ts:245`（`resolveAccessiblePaths([],id)` → `resolveAccessiblePaths([projectRoot],id)`）；或 `.../agents/BaseService.ts:286-292`（空路径兜底改项目根，需限定 eureka/code-agent 形态）。
- 授权：**均未在 cherry 写面清单**（AgentService.ts / BaseService.ts 未列名）→ **需新授权**。
- 最小 diff：AgentService.ts 1 行（引入 `projectRoot` 并传给 `resolveAccessiblePaths`）。
- 风险：中——改变所有内建 code-agent 的默认工作区（可能影响 Cherry Assistant/CherryClaw 既有沙箱语义）；需限定 `EUREKA_PROJECT_ROOT` 存在时；需回归 code-agent 文件工具。
- 测试点：新建 `cherry-assistant-default` 会话 → 核 `metadata.workspace_root` 三证 = projectRoot；glob/list universe = 项目根；无 EUREKA_PROJECT_ROOT 时回退 data dir（不破坏单机/沙箱）。

### 选项 B — 显性化已有工作区选择器（辅助，推荐与 A 组合）
- 思路：把 `SessionWorkspaceMeta` 从“小文件夹标签”升级为带“工作区根”标签的显式控件，并（可选）在输入区加入口。
- 改动点（逐文件）：`R/pages/agents/components/AgentChatNavbar/SessionWorkspaceMeta.tsx`（标签/图标/文案）；`R/pages/agents/components/AgentChatNavbar/AgentContent.tsx:93`（挂载/布局区段）；可选 `R/pages/agents/components/AgentSessionInputbar.tsx`（输入区入口）。
- 授权：**SessionWorkspaceMeta.tsx 未列名**；AgentContent.tsx = E 组（f37 只读）+ Y 组（仅删 eureka/session 两段）；AgentSessionInputbar.tsx = Y/Z 组（非 workspace 区段）→ **需新授权/区段令牌**。
- 最小 diff：SessionWorkspaceMeta.tsx 改文案/加 `title`/前缀图标；不改行为逻辑（已能切根）。
- 风险：低——纯展示增强；但需避免与 E/Y 组既有区段冲突。
- 测试点：标签可见“工作区根”语义；点击仍回写 `accessible_paths[0]`；i18n key 新增不删改他线 key。

### 选项 C — 仅文档/提示“去 eureka 入口/切根”（零代码，最保守）
- 思路：不改代码，只在产品内提示/文档说明“做项目检索请用 eureka 入口或点工作区标签切根”。
- 改动点（逐文件）：`.trae/documents/` 变更档（**已授权开发侧**）；如需 UI 内提示 → i18n key（需对应 i18n 组授权）。
- 授权：文档 OK；UI 提示需 i18n 授权。
- 风险：最低，但不解决根因（用户仍易踩坑）。
- 测试点：文案可达；无代码回归。

### 选项 D — 其他：默认 agent 改为 eureka / 尊重 `defaultAgent` 设置
- 思路：`AgentPage` 默认选 eureka（其根=projectRoot）或尊重 settings.`defaultAgent`，而非盲取 `agents[0]`。
- 改动点：`R/pages/agents/AgentPage.tsx:58-62`（默认选择逻辑）；`R/hooks/agents/useAgents.ts:42`（排序/过滤）。
- 授权：**均未列名** → 需新授权。
- 风险：中——改变 `#/agents` 默认落位语义，影响所有用户；`defaultAgent` 语义与 home 预设可能耦合。
- 测试点：默认落位确定性；切换 agent 后会话根正确；不破坏已有 activeAgentId 恢复。

### 推荐
**A + B 组合**（A 治根、B 治可见性），C 作为即时兜底（无授权即可先做文档说明）。
- 仅 A：治根但用户仍不知情（默认对了就无感）。
- 仅 B：用户可自救但仍需手动。
- A+B：默认即项目根 + 可显式切换 → 覆盖“默认对 + 可纠正”。
- 若暂不能改主进程：退化为 **C + B 的最小可见版**（仅展示层，风险最低）。

---

## 八、写面闸门包（逐文件；本叶不写）

> 判定依据：`cherry-write-surface.md`（唯一授权清单，未列名=不可写，不得外推）。

### 8.1 必须改但**未授权**的文件（禁止本叶写，需人类授权）

| 选项 | 文件 | 当前授权状态 | 需要的授权 |
|---|---|---|---|
| A | `cherry-studio-v1.9/src/main/services/agents/services/AgentService.ts` | **未列名** | 新增授权（仅 `initBuiltinAgent` 根解析区段） |
| A | `cherry-studio-v1.9/src/main/services/agents/BaseService.ts` | **未列名** | 新增授权（仅 `resolveAccessiblePaths` 兜底区段） |
| B | `R/pages/agents/components/AgentChatNavbar/SessionWorkspaceMeta.tsx` | **未列名** | 新增授权（展示区段） |
| B | `R/pages/agents/components/AgentChatNavbar/AgentContent.tsx` | E 组只读 + Y 组（仅删 eureka/session 两段） | **区段令牌**（workspace 挂载区段） |
| B | `R/pages/agents/components/AgentSessionInputbar.tsx` | Y 组（armed/auto-send）、Z 组（f45 自定义代理） | **区段令牌**（workspace 入口区段，若无则不加） |
| D | `R/pages/agents/AgentPage.tsx` | **未列名** | 新增授权（默认 agent 选择区段） |
| D | `R/hooks/agents/useAgents.ts` | **未列名** | 新增授权（排序/过滤区段） |
| C(UI) | `R/i18n/locales/{zh-cn,en-us,zh-tw}.json` | 多组共享（仅各自命名空间可追加） | 需指定命名空间追加 key 的授权 |

### 8.2 明确**禁止**触碰（即使看似相关）

- `R/pages/agents/components/Sessions.tsx` — 禁止项 #2 明确“含 Sessions.tsx 无授权”。
- `cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts` — P 组仅索引投影/治理命名区段，`createSession` 根解析不在授权段。
- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1513` — I/K/N/P/T 均为终止/命名/门控区段，workdir 解析不在授权段。
- `public/**`、`.eureka/**`（除白名单）、`packages/shared/IpcChannel.js` — 不在本项范围。

### 8.3 可在**已授权**路径内完成的部分

- **选项 C 的文档说明**：可写 `.trae/documents/YYYYMMDD_模块N_....md`（开发侧变更档，已授权路径），记录“默认入口根=数据目录、正确入口=eureka/切根”并给用户指引。**这是本叶之外唯一无需新授权的即时动作**。
- 其余（A/B/D 代码修复）**均需人类先授权对应文件**；本叶按纪律**不写生产代码、不自闭合**。

### 8.4 建议的授权形态（供人类裁决）

- A（主）：授权 `AgentService.ts` 的 `initBuiltinAgent` 根解析**单区段**（1 行），绑定“内建 code-agent 默认根 = `EUREKA_PROJECT_ROOT`（存在时）”。
- B（辅）：授权 `SessionWorkspaceMeta.tsx` 展示区段 + `AgentContent.tsx` workspace 挂载区段令牌。
- 若人类选保守：先只批 C（文档），A/B 后续单独批。

---

## 九、证据清单 / 残余

- 本目录：`README.md`（本文）、`chain_evidence.json`（机读测绘表）、`options_matrix.json`（选项/授权/风险/测试机读）。
- 引用：`test_reports/search_contract/activation_root_20261208_160457/README.md`、`result_root.json`（根修正复跑）；`test_reports/dev58_persist_start_dev.log:467`（t-default 实证）。
- 残余（本叶未闭合，交父/人类）：
  1. **UX-default-workspace（product-gap）**：默认 `#/agents` 不绑项目根（见 §一/§六）。
  2. **selector-discoverability（product-gap）**：`SessionWorkspaceMeta` 存在但不显性；`@` 非根选择器。
  3. **default-agent-selection（observation）**：`AgentPage` 盲取 `agents[0]`，不读 `defaultAgent`，默认落位受 sort_order 竞态影响。
  4. **授权缺口（gate）**：A/B/D 所需文件均未授权，需人类裁决。
- 本叶不宣称闭合；`does_not_self_close: true`。
