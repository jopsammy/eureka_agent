# f29 · WP0 触核授权核查表（静态 / 只读）

> 性质：**只读静态核查**。未重启核、未起 dev、未触共享核 4096 / 桥 8770 / 人类 Cherry 23333；未改任何产品码 / 核源码 / `public/` / `current-note.md`。
> 采集时间：2026-11-08 11:27:10 +08:00。
> 只读指纹证据：`test_reports/f29/wp0_fingerprint.json`。
> 四锚已读：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md` 原文（2026-11-08）。**四锚已读: spec.md / topology.md / tasks.md / checklist.md**。
> 结论先行：**WP0 静态核查完成；FC0 仍 `未闭合`**（缺 f29 支线级 V2 授权留痕，见 §1）；**本轮不宣称 V2 / WP0 / FC0 闭合**。

---

## 一、触核前置门（逐项）

| # | 前置 | 要求（四锚） | 现状 | 三值 | 证据 |
|---|---|---|---|---|---|
| P1 | **V2 按支线一次性授权** | f29 触核前必须有 f29 侧授权留痕 + GN-004 + 人类裁决；不得以「S5 已批」代替 | S5 批#1 已批准 V2 两 scope；**f29 侧留痕未落**（`tasks.md §四` WP0 = 未开始；`checklist §三` CP0b = 未闭合） | **未闭合** | `spec.md §2.2/§八`；`tasks.md §四`；`checklist.md §三 CP0b` |
| P2 | **WP0 状态** | 核查表落盘 + 需改核区段逐一登记（file:line）+ 核现态指纹 | 本文件 + `wp0_fingerprint.json` 已落盘；区段登记见 §3 | **静态面完成；V2 留痕未落** | 本文件；`wp0_fingerprint.json` |
| P3 | **核现态指纹** | 核版本 / 配置 hash / 相关文件 mtime / lease / 端口 owner（只读） | 已采集，见 §2 | **已采集** | `wp0_fingerprint.json` |
| P4 | **令牌** | TK-10（核 `opencode/`）＋ TK-3（U0 区段）＋ TK-1（cherry）＋ TK-9（`.eureka/**`） | TK-10 未取得（f28→f29 一次性授权未落 f29 侧）；TK-3 队列 f29 排在 f28 WP2 / f26 WP3 之后、f36 之前；TK-1 cherry 由集成叶/授权面决定；TK-9 文件级隔离可用 | **未就绪**（TK-10/TK-1） | `S5_REPLAN_v2 §101/§295`；`topology_proposal.md §17.4`；`topology.md §六` |
| P5 | **不重启核** | 本叶只读；核生命周期不动 | lease `generation=1`、`guardSeq=1859`、`state=ready`；端口 owner 前后一致 | **满足** | `wp0_fingerprint.json#lease/port_owners` |

> **门结论**：P1 / P4 未满足 ⇒ 按四锚，**WP4 / WP6 / WP8 的「改核」路径不得启动**。P2/P3 已完成静态面，为后续人类裁决提供证据。

---

## 二、核现态指纹（只读快照）

| 项 | 值 | 来源 |
|---|---|---|
| 核版本 | `opencode@1.18.11` | `opencode/packages/opencode/package.json` |
| git HEAD | `1882c33827`（worktree dirty：32 tracked modified + 6 untracked，porcelain 共 38 条） | `git status --porcelain` |
| 核可执行 | `opencode/packages/opencode/dist/opencode-windows-x64/bin/opencode.exe` | `test_reports/kernel_birth/29888.json` |
| 已加载配置 | `C:\Users\jopsa\.config\opencode\opencode.json`，SHA256 `5678F9BF…034E3A` | 同上 + lease |
| lease configHash | `5678f9bf…034e3a`（**与已加载配置一致**） | `modules/模块0_核适配层/data/logs/kernel_instance.json` |
| 项目配置 | `.opencode/opencode.json` SHA256 `76959C13…2086C`（116 B） | 只读计算 |
| eureka 核配置 | `.eureka/config/opencode.eureka.json` SHA256 `F2B95FB1…214B44`（`skills.paths=[".eureka/skills"]`） | 只读计算 |
| `settings.json` | **不存在**（生效面 = schema 默认：mask=compat / anchor_hotload=off / naming.auto=true） | 只读 `Test-Path` |
| lease | leaseId `31acf043-…029c8`；guardPid `28840`；pid `29888`；actualPort `4096`；state `ready`；generation `1`；adopted `false`；fallback 未用 | lease 文件 |
| 端口 owner | 4096=`29888`(opencode) / 8770=`24132`(python) / 23333=`16492`(Cherry Studio) | `Get-NetTCPConnection` 只读 |
| 资源 | avail `13387MB` / total `28357MB`（≥6144MB 门） | `Win32_OperatingSystem` |

**关键文件 mtime / SHA256**（完整表见 `wp0_fingerprint.json#relevant_files`）：

| 文件 | mtime | SHA256 前 12 |
|---|---|---|
| `opencode/.../session/prompt.ts` | 2026-11-06 21:17:29 | `F5A0C3EBF938` |
| `opencode/.../session/session.ts` | 2026-11-06 21:22:04 | `10098BFEE287` |
| `opencode/.../tool/task.ts` | 2026-10-24 11:53:52 | `1FEC5EA319C1` |
| `opencode/.../agent/agent.ts` | 2026-10-19 23:34:54 | `4103B493EEEA` |
| `opencode/.../agent/prompt/title.txt` | 2026-08-02 23:30:25 | `BE721481130F` |
| `modules/模块0_核适配层/u0_http_bridge.py` | 2026-11-08 06:55:30 | `69217D94FAA9` |
| `modules/模块0_核适配层/u0_session_capability_bridge.py` | 2026-11-04 14:35:52 | `EE2F3255503D` |
| `modules/模块0_核适配层/u0_task_subagent_synthesizer.py` | 2026-10-23 23:39:06 | `0C40058176C7` |
| `cherry.../renderer/src/hooks/useTopic.ts` | 2026-08-04 00:01:23 | `D940EF5CA5FB` |
| `cherry.../main/.../SessionService.ts` | 2026-10-25 03:23:03 | `E1E1A03EFAA9` |
| `cherry.../main/.../workspaceSessionIndex.ts` | 2026-10-02 19:57:22 | `35207186E439` |
| `.eureka/config/settings.schema.json` | 2026-11-02 20:36:56 | `0F7457453AFC` |
| `.eureka/config/load-list.json` | 2026-11-08 02:38:38 | `60C1F54B525D` |
| `.eureka/config/naming-prompt.md` | 2026-11-08 02:38:39 | `6788766E721B` |
| `.eureka/sessions.index.jsonl` | 2026-11-08 11:11:03 | `D3E9FBC846B4` |

> **未授权时指纹不变**：本叶采集前后 lease / 端口 owner / 上述文件均未改动（本叶只读）。

---

## 三、核配置加载路径区段登记（file:line）

> 路径均相对 `D:\eureka_agent\`。行号为 2026-11-08 现态实测。

### 3.1 配置根与加载顺序

| 区段 | file:line | 事实 |
|---|---|---|
| 配置文件上溯 | `opencode/packages/opencode/src/config/paths.ts:14-31` | `projectFiles` 从 directory 向 worktree 上溯 `opencode.json(c)` |
| 配置目录集合 | `opencode/packages/opencode/src/config/paths.ts:33-49` | 全局 config + 项目 `.opencode`（受 `OPENCODE_DISABLE_PROJECT_CONFIG` 控制）+ home + `OPENCODE_CONFIG_DIR` |
| 显式配置优先 | `opencode/packages/opencode/src/config/config.ts:402-404` | `OPENCODE_CONFIG` 指向的文件先 merge |
| 项目配置读取 | `opencode/packages/opencode/src/config/config.ts:407-416` | 未设 `OPENCODE_DISABLE_PROJECT_CONFIG` 才读项目 `opencode.json(c)` |
| 目录配置 | `opencode/packages/opencode/src/config/config.ts:417-437` | `.opencode` / `OPENCODE_CONFIG_DIR` |
| 内联配置 | `opencode/packages/opencode/src/config/config.ts:469-477` | `OPENCODE_CONFIG_CONTENT` |
| **单次加载（按实例缓存）** | `opencode/packages/opencode/src/config/config.ts:601-608` | `InstanceState.make` → `loadInstanceState`；`get()` 走实例缓存 |

### 3.2 mask / 项目配置屏蔽杠杆

| 区段 | file:line | 事实 |
|---|---|---|
| Flag 定义 | `opencode/packages/core/src/flag/flag.ts:21-22`、`:54-56`、`:63-64` | `OPENCODE_CONFIG` / `OPENCODE_CONFIG_CONTENT`；`OPENCODE_DISABLE_PROJECT_CONFIG`；`OPENCODE_CONFIG_DIR` |
| 项目配置屏蔽点 | `config/paths.ts:26-31`、`config/config.ts:407`、`session/instruction.ts:123` | 同时排除项目 `AGENTS.md/CLAUDE.md` 与项目 `.opencode` 配置/skills |
| 显式 eureka 配置注入 | `config/config.ts:402-404` | guardian 已注入 `OPENCODE_CONFIG=.eureka/config/opencode.eureka.json`（现状 `skills.paths`） |

### 3.3 reload / dispose

| 区段 | file:line | 事实 |
|---|---|---|
| reload 路由 | `.../httpapi/groups/config.ts:48-54` | `POST /config/reload` |
| reload 处理 | `.../httpapi/handlers/config.ts:34-41` | `configSvc.reload()` + 清默认 model 缓存 |
| reload 语义 | `opencode/packages/opencode/src/config/config.ts:638-645` | 清 global + 实例缓存并重读；**不处置会话**（in-flight 回合继续） |
| dispose 路由 | `.../httpapi/groups/instance.ts:43-44`、`:62-69` | `POST /instance/dispose` |
| dispose 处理 | `.../httpapi/handlers/instance.ts:24-26` → `lifecycle.ts:23-54` | `markInstanceForDisposal` → 响应后 `store.dispose` |
| skill 缓存随实例处置 | `opencode/packages/opencode/src/skill/index.ts:259-287`、`:290-315` | `discovery` / `state` 均 `InstanceState.make`；实例处置后重建 |

### 3.4 instruction / skill 发现面

| 区段 | file:line | 事实 |
|---|---|---|
| instruction 文件集 | `opencode/packages/opencode/src/session/instruction.ts:61-67` | 全局 + home `AGENTS.md/CLAUDE.md` |
| systemPaths（项目优先） | `session/instruction.ts:110-153` | 项目级首个命中优先；受 `OPENCODE_DISABLE_PROJECT_CONFIG` 控制 |
| system() 逐次读盘 | `session/instruction.ts:155-169` | 每轮重读 instruction 文件 |
| skill 外部目录 | `opencode/packages/opencode/src/skill/index.ts:21-22` | `.claude` / `.agents` |
| skill 发现 | `skill/index.ts:173-235` | 外部目录 + config dirs + `cfg.skills.paths` + urls |
| `.eureka/skills` 注入 | `.eureka/config/opencode.eureka.json` + guardian `resolve_eureka_config_env` | 现状 `/skill` 已含 `eureka-migration`（IN-02 修复） |

### 3.5 title 区段（WP8 相关）

| 区段 | file:line | 事实 |
|---|---|---|
| 默认标题前缀 | `opencode/packages/opencode/src/session/session.ts:49-56` | `New session - <ISO>` / `Child session - <ISO>`；`isDefaultTitle` |
| 创建时默认标题 | `session/session.ts:524` | `input.title ?? (parentID ? childPrefix : parentPrefix)+ISO` |
| 标题写入 | `session/session.ts:760-761` | `setTitle` → `patch({title})` |
| **根会话自动命名** | `opencode/packages/opencode/src/session/prompt.ts:200-260` | `ensureTitle`：**`if (input.session.parentID) return`（子会话不自动命名）**；最多重试 2；清洗 think 块；截断 >100 → 97+`...` |
| ensureTitle 触发 | `session/prompt.ts:1141-1148` | loop `step===1` 时 `forkIn(scope)` 异步生成 |
| title agent | `opencode/packages/opencode/src/agent/agent.ts:235-250` | 隐藏 `title` agent，`prompt=PROMPT_TITLE` |
| title 提示词 | `opencode/packages/opencode/src/agent/prompt/title.txt` | 单行 ≤50 字符，语言随用户，禁工具名等 |
| **task 子会话标题** | `opencode/packages/opencode/src/tool/task.ts:206` | `title: params.description + \` (@${next.name} subagent)\``（description 由调用模型提供，3–5 词） |
| title 更新端点 | `.../httpapi/groups/session.ts:258-268` + `handlers/session.ts:211-218` | `PATCH /session/:id`（`UpdatePayload.title`）→ `session.setTitle` |
| U0 title 路由 | `modules/模块0_核适配层/u0_http_bridge.py:3071`、`:3950-3955` | `PATCH /api/session/:sid` → `_forward_capability("title.update", …)` |
| U0 能力表 | `modules/模块0_核适配层/u0_session_capability_bridge.py:84-90` | `title.update` → `PATCH /session/{session_id}`（幂等） |
| U0 子会话 title 签名识别 | `modules/模块0_核适配层/u0_task_subagent_synthesizer.py:22-23` | `(@<agent> subagent)$` 签名（task 路径唯一产生点） |

---

## 四、本轮「需改核区段」逐一登记（按 WP）

| WP | 四锚计划写面 | 本轮静态核查结论 | 是否需改核源码 |
|---|---|---|---|
| **WP4 屏蔽/双投影** | 核 `config/**` mask 区段 | 既有杠杆 = `OPENCODE_DISABLE_PROJECT_CONFIG` + `OPENCODE_CONFIG`；guardian 已实现；FC4 已闭合 | **否**（0 行） |
| **WP6 热加载** | 核 `config/**` reload/watch 区段 | 既有 `POST /config/reload` + `POST /instance/dispose`；FC6a/FC6b 已闭合 | **否**（0 行） |
| **WP8 命名打通** | 核 `title/**` | 根会话已自动命名；task 子会话已由 `task.ts:206` 带描述签名；任意会话可用 `PATCH /session/:id` 改名；U0 `title.update` 已就位 | **否（推荐路径）**；仅当要求「核侧子会话自动命名（不依赖 U0 改名）」才需改 `session/prompt.ts:200-260`（`ensureTitle` 的 `parentID` 早退）+ `agent/prompt/title.txt` / `agent/agent.ts:235-250` → 触发 **V2 + TK-10** |

> **WP8 结论**：静态证据表明 **WP8 存在「零核改动」可行路径**（复用 `task.ts` 描述标题 + `PATCH /session/:id` + U0 `title.update`）。该结论**改变四锚对 WP8 的触核假设**，属**架构/拓扑取舍**，按任务纪律**只登记为分叉候选，不自行推进**（见 ledger brief §六）。

---

## 五、WP0 结果与门状态

| 项 | 三值 | 说明 |
|---|---|---|
| WP0 静态核查表 | **已完成（静态面）** | 本文件 + `wp0_fingerprint.json` |
| 核现态指纹 | **已采集** | §2；未授权时不变 |
| **V2 按支线授权** | **`未闭合`** | 缺 f29 侧留痕；不得以 S5 批#1 代替 |
| **FC0** | **`未闭合`** | WP0 全量判据（核查表 + V2 记录 + 指纹）未齐 |
| CP0b | **`未闭合`** | 同上 |
| 改核路径（WP4/WP6/WP8 若改核） | **`阻塞`** | P1/P4 未满足 |

**不宣称**：V2 / WP0 / FC0 / CP0b / WP4 / WP6 / WP8 / f29 任一闭合。

---

## 六、取证纪律自查

- **只读**：`Read` / `Get-Content` / `Get-FileHash` / `Get-Item` / `Get-NetTCPConnection` / `Get-CimInstance` / `git status` / Python 只读解析；**无写产品码**。
- **不重启核**：lease `generation=1`、`guardPid=28840`、`pid=29888` 未变；未调用 stop/restart/respawn/dispose。
- **不触共享面**：4096 / 8770 / 23333 owner 前后一致；未起 dev；未占用任何 offset 端口。
- **资源门**：avail 13387MB ≥ 6144MB；未 spawn 进程。
- **回退点**：删除本文件 + `wp0_fingerprint.json` 即回退；核照现状冻结，无代码可回退。
