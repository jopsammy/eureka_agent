# W4-M1c · f26 C5 剩余 23 项门控 · 实施 brief（逐项状态 / 改文件 / 证据 / 残余）

> **角色**：W4-M1c（f26 C5 剩余 23 项能力落地叶）。
> **本波边界（人类/拉起方约束）**：**不跑 live、不起 dev、不改 `public/` / `current-note` / 用户 `DECISION_SHEET`**；不跑 live CDP/MDLT；不碰 `CodeToolsService.run()` / claudecode / 23333；`opencode/` 零改动；不写 f28 token。cherry 主进程按 §4.2.1 **逐文件列名**最小集扩张（N 组）。
> **四锚已读（重入闸门）**：2026-11-08 逐份读原文——`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`；另读 `s5-finalization/ledger/{branch_gap_audit.md}`、`cherry-write-surface.md`、`f26/ledger/{w4m1b_wp7_brief.md,w4m1_impl_brief.md}`、WP7 `madoka_manifest.json`、W4-M1b 代码/测试。
> **task_id**：主线程内联执行（未拉叶；单线程可闭合）。
> **非声明**：本 brief **不宣称** f26 / C5 / C1–C9 / 坐签① 闭合；**不把「代码存在」写成 C5 闭合**；三值以证据原文为准。

---

## 〇、首屏结论

- **23 项逐项已分类并处理**：**主门控已落 4**（#1 eureka-agent-routing / #2 eureka-agent-service / #15 multi-instance / #30 self-iteration-instance）+ **SI 核投影已落 9**（#3/5/6/7/8/17/18/19/20，共享/baseline = BLOCKED）+ **结构门控 1**（#4 kernel-ensureready）+ **传递门控 5**（#13/16/26/27/29）+ **设计豁免 4**（#9 a3 / #23 cwd / #25 topic-position / #28 bridge-watchdog）。
- **关键新增**：主进程门控读取面 `madokaActivity.ts`（**per-instance 内存覆盖**（UI 切换即写）+ env + 显式状态文件；**默认不读工程级共享状态文件**，避免多实例互相污染）+ **启闭 UI↔后端同步**（IPC → 主进程读令牌 → `POST /api/madoka/state`）——补上 W4-M1 登记 R6（启闭同步未接线）。
- **共享核安全**：核配置投影**只在自迭代实例（per-instance 配置）** 生效；共享/baseline 的全局 `~/.config/opencode/opencode.json` 不剥离（§4.15），共享实例的 eureka 面不可达由**路由层**保证。
- **F40 证据**：新增单测 GREEN 17 passed / RED 2 failed（仅反事实，判据非恒真）；回归 4 组 PASS；typecheck node + SessionMessageService 回归 **BLOCKED(resource)**（child RSS 1585.8 / 1609.7 MB > 1536，不得再高）。
- **public 越界 = 零**；本轮无 s0601。
- **变更档（rules-6）** = `.trae/documents/20261108_模块0_f26W4M1c_C5剩余门控实现.md`；cherry 写面扩张 = `s5-finalization/cherry-write-surface.md` **N 组**。

---

## 一、23 项逐项状态

> 分类口径：`门控已落` = 主进程代码门控 + 语法解析/F40 证据；`SI 投影` = 自迭代实例核配置剥离（共享/baseline 不改）；`结构门控` = 唯一调用链天然只在 eureka engage 内；`传递门控` = 仅经 eureka 会话/路由可达，主门控在路由层；`设计豁免` = 本身非 eureka 特有面（chat 也依赖），关它会打断 chatbox 或削弱全局安全。
> 编号沿用 `w4m1b_wp7_brief.md`（30 项）；本波 23 项 = 30 − 已实现 7（#10/11/12/14/21/22/24）。

| # | id | layer/kind | 门控点 / 消费点（现状） | 本轮状态 | 分类 | 协作 / 依赖 / 验收 |
|---:|---|---|---|---|---|---|
| 1 | eureka-agent-routing | main/registration | `SessionMessageService.startSessionMessageStream`（`SERVICE_REGISTRY` 之后、invoke 之前） | **门控已落**：`agent_type==='eureka'` + chat ⇒ 抛 `MadokaInactiveError` | **门控已落（静态）** | `code-agent` 不受影响；验收：off 不路由 eureka |
| 2 | eureka-agent-service | main/process | `EurekaAgentService.invoke()` 入口 | **门控已落**：`agent_type==='eureka'` + chat ⇒ 抛 `MadokaInactiveError`（防御纵深） | **门控已落（静态）** | 该服务亦承载 code-agent，故必须判 agent_type；验收：off 不访桥 |
| 3 | kernel-agent-config | kernel/registration | `OpenCodeKernelManager.ensureReadyInternal`（`agent.eureka` 注入后） | **SI 投影已落**：chat 态删 `agent.eureka`；共享/baseline 不改全局配置 | **SI 投影 / 共享 BLOCKED** | 共享核跨实例（§4.15）；验收（SI）：off 配置无 `agent.eureka` |
| 4 | kernel-ensureready | main/process | `useEurekaEngage.engage()`（ensureReady 唯一调用链） | **结构门控**：`engage` 仅在 `useMadokaMode.enter()`（off→on）内调用；eureka 发送兜底亦被 #1 路由门拦 | **已实现未接→结构门控** | f29；不直接加 selector 门（enter 前 `madokaEnabled` 仍 false，会断 enter） |
| 5 | geass-registration | kernel/registration | `OpenCodeKernelManager` 三族注册 | **SI 投影已落**（同 #3） | **SI 投影 / 共享 BLOCKED** | 同 #3 |
| 6 | homura-registration | kernel/registration | 同 #5 | **SI 投影已落** | **SI 投影 / 共享 BLOCKED** | 同 #3 |
| 7 | gn004-registration | kernel/registration | 同 #5 | **SI 投影已落** | **SI 投影 / 共享 BLOCKED** | 同 #3 |
| 8 | madoka-permission-compile | kernel/permission | `OpenCodeKernelManager.applyMadokaProductionConfig`（`--production-apply`） | **SI 早退**：chat + SI ⇒ 不注入权限编译产物 | **SI 投影 / 共享 BLOCKED** | 同 #3；共享核红线 |
| 9 | a3-boundary | main/permission | `a3Boundary.evaluateBoundary`（`EurekaAgentService.runInvocation` 内） | **设计豁免**：A3 是 public/ 全局安全边界，`code-agent` 同样生效；按 madoka 关会削弱 public 保护 | **设计豁免** | 不按 madoka 关；监督由核 permission + 声明层承载 |
| 13 | ide-capability | main/process | `idePanelBridge.createFsEventPipeline` + IdePanelDock（`/agents`） | **传递门控**：IDE 面板仅在 `/agents`（route guard）与 eureka 会话可达；fs-event 推送是共享服务，不随单实例 madoka 生灭 | **传递门控** | f27/f29；验收：off 无 IDE 面板入口 |
| 15 | multi-instance | main/process | `EurekaInstanceLauncher.spawnInstance()` 入口 | **门控已落**：chat ⇒ 抛 `EUREKA_SPAWN_MADOKA_INACTIVE` | **门控已落（静态）** | f29；回归 f21e4/f21e5 PASS；验收：off 无多开 |
| 16 | delegation-forest | main/process | `subagentTree`（eureka 子会话委派链） | **传递门控**：委派森林仅在 eureka 会话内产生 | **传递门控** | f27/f14；验收：off 无委派森林 |
| 17 | eureka-system-prompt | main/prompt | `OpenCodeKernelManager:379`（prompt 含 `{file:active.md}`） | **SI 投影已落**（剥离 `agent.eureka` 即无该 prompt） | **SI 投影 / 共享 BLOCKED** | f26 WP3/WP9；同 #3 |
| 18 | homura-prompt | main/prompt | `OpenCodeKernelManager` 三族 prompt | **SI 投影已落** | **SI 投影 / 共享 BLOCKED** | 同 #3 |
| 19 | gn004-prompt | main/prompt | 同 #18 | **SI 投影已落** | **SI 投影 / 共享 BLOCKED** | 同 #3 |
| 20 | geass-prompt | main/prompt | 同 #18 | **SI 投影已落** | **SI 投影 / 共享 BLOCKED** | 同 #3 |
| 23 | cwd-anchor | main/process | `OpenCodeKernelManager:111` `EUREKA_PROJECT_ROOT`（核 spawn cwd） | **设计豁免**：项目根 cwd 为 code-agent 共用锚；eureka 特有注入仅核 spawn（SI engage） | **设计豁免** | f29；不按 madoka 关（关会改 chat 工作目录） |
| 25 | topic-position-left | renderer/dom | `store/settings.ts:289` `topicPosition:'left'` | **设计豁免**：会话栏布局持久化默认，chat/eureka 共享，非能力门 | **设计豁免** | f29；关非可行（会改 chat 布局） |
| 26 | u6-signal-part | main/registration | `EurekaAgentService` `eureka-u6-signal` part | **传递门控**：仅在 eureka 会话事件流内发射 | **传递门控** | f28；验收：off 无 part |
| 27 | kernel-mirror-session | main/registration | `SessionService.registerChildSession` | **传递门控（eureka/governance）**：chat task 子会话共享此登记路径，直接关会打断 chat 委派 UI | **传递门控** | f27/f14；不在共享路径硬关 |
| 28 | bridge-watchdog | bridge/process | `BridgeProcessManager.waitReady` + 桥内看护 | **设计豁免**：桥是全机共享资源（§4.15），不随单实例 madoka 生灭；治理端点已由桥侧 `madoka_state` 门控 | **设计豁免** | f29；共享面 |
| 29 | dev-only-entry | renderer/dom | `SelfIterationTrigger.tsx:69` `import.meta.env.DEV` | **设计豁免 + 传递门控**：dev-only 与 madoka 正交；eureka 可达性由 `/agents` route guard | **设计豁免 / 传递门控** | f29；验收：off 不可达 |
| 30 | self-iteration-instance | main/process | `EurekaInstanceLauncher.spawnInstance({mode:'self-iteration'})` | **门控已落**：chat ⇒ `EUREKA_SPAWN_MADOKA_INACTIVE`（#15 同门，mode 区分理由） | **门控已落（静态）** | f29；验收：off 无实例 |

**小计**：门控已落 4（#1/2/15/30）· SI 核投影 9（#3/5/6/7/8/17/18/19/20；共享 = BLOCKED）· 结构门控 1（#4）· 传递门控 5（#13/16/26/27/29）· 设计豁免 4（#9/23/25/28）。合计 **23**。

> **#10/12/14（u0-bridge-spawn / u6-signal-gateway / blackbox-capability）** 不在本波 23 项内：桥面门控已于 W4-M1b 落地；其主进程面属共享桥资源（同 #28 口径，不按单实例 madoka 关）。

---

## 二、改文件清单（逐文件）

**新增**
- `cherry-studio-v1.9/src/main/services/madokaActivity.ts` — 主进程门控读取面（per-instance 覆盖 > env > 显式 per-instance 状态文件 > 默认 true；默认不读全局 shared 文件；`assertMadokaEnabled` / `madokaInactiveResult` / `setMadokaEnabledOverride`）。
- `cherry-studio-v1.9/src/main/services/__tests__/madokaActivity.test.ts` — 14 用例 + 红先证。
- `.trae/specs/f26-mode-switch-system/ledger/w4m1c_c5_brief.md`（本文件）。
- `.trae/documents/20261108_模块0_f26W4M1c_C5剩余门控实现.md`（变更档）。

**修改（cherry N 组，逐文件列名）**
- `cherry-studio-v1.9/src/main/services/agents/services/SessionMessageService.ts` — eureka 路由门控区段。
- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` — `invoke()` 入口 eureka 门控区段。
- `cherry-studio-v1.9/src/main/services/EurekaInstanceLauncher.ts` — `spawnInstance()` 入口门控 + `EUREKA_SPAWN_MADOKA_INACTIVE` 错误码。
- `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` — `applyMadokaProductionConfig` SI 早退 + `ensureReadyInternal` SI chatbox 投影。
- `cherry-studio-v1.9/src/main/services/EurekaModeControlService.ts` — `applyMadokaEnabledThroughBridge` + `EurekaSetMadokaEnabled` handler。
- `cherry-studio-v1.9/packages/shared/IpcChannel.ts` / `.js` — `EurekaSetMadokaEnabled` 键（守卫测试 `ipc-channel-sync.test.ts` 需同步，未改动该测试）。
- `cherry-studio-v1.9/src/preload/index.ts` — `eurekaSetMadokaEnabled` 区段。
- `cherry-studio-v1.9/src/renderer/src/hooks/useMadokaMode.ts` — `syncMadokaEnabled`（enter/leave）。
- `.trae/specs/s5-finalization/cherry-write-surface.md` — **N 组逐文件列名扩张**。

**未改（越界声明）**：`public/**`、`current-note.md`、`DECISION_SHEET.md`、`opencode/**`、`CodeToolsService.run()`/claudecode/23333、任何 N 组未列名 cherry 文件、f28 token、rules/AGENTS。

---

## 三、证据（全部经 F40 唯一入口）

| 运行 | evidence-dir | 结果 | wall |
|---|---|---|---|
| 门控读取面 GREEN（含 per-instance 覆盖 / 跨实例安全用例） | `test_reports/f26/w4m1c/unit_green2_r1536` | **PASS**；17 passed（首轮 `unit_green_r1536` 14 passed 为前身） | 4.829s |
| 门控读取面 RED（`F26_RED_FIRST=1`） | `test_reports/f26/w4m1c/unit_red2_r1536` | **FAIL（预期红）**；仅 2 反事实用例 failed / 15 passed（首轮 `unit_red_r1536` 为前身） | 4.798s |
| 多开/自迭代回归（f21e4/f21e5） | `test_reports/f26/w4m1c/spawn_regression_r1536` | **PASS** | 5.816s |
| 模式通道 + 门控回归 | `test_reports/f26/w4m1c/modecontrol_regression_r1536` | **PASS** | 4.76s |
| 渲染三档回归（wp6/useToggleTransition/agentMadokaGate） | `test_reports/f26/w4m1c/renderer_regression_r1536` | **PASS** | 6.875s |
| 渲染 wp6 复跑（enter 顺序 / 启动同步调整后） | 	est_reports/f26/w4m1c/renderer_wp6_post3_r1536 | **PASS**（前身 post/post2 亦 PASS） | 6.351s |
| 渲染三档复跑（enter 调整后） | `test_reports/f26/w4m1c/renderer_regression2_r1536` / `renderer_regression3_r1536` | **BLOCKED(resource D-T4)**；adapter+child ≈1541 MB > 1536（同一测试集前次 PASS；三文件合并树 RSS 波动） | 4.266s / 5.479s |
| IPC 键同步守卫（shared） | `test_reports/f26/w4m1c/ipc_sync_r1536` | **PASS**；`.ts`/`.js` 键一致 | 4.341s |
| typecheck:node | `test_reports/f26/w4m1c/typecheck_node_r1536` | **BLOCKED(resource)**；child RSS 1609.7 MB > 1536 | 7.326s |
| SessionMessageService 回归 | `test_reports/f26/w4m1c/sessionmsg_regression_r1536` | **BLOCKED(resource)**；child RSS 1585.8 MB > 1536 | 5.862s |
| 语法解析（esbuild，非正式证据） | — | 9 个改动 TS/TSX 文件全部 OK | 未仪器化 |

- **适配器参数**：`case=120s / whole=300s / step=30s / stall=30s`；`--rss-limit-mb 1536 --approval-ref W4-M1c-f26-static-20261108`（§4.13 重载运行器例外；avail ≥ 10.4GB ≫ 6144；**未再高**）。
- **红先证（两跑制）**：RED 仅 2 个反事实断言失败（其余 15 passed）→ 判据非恒真。
- **BLOCKED 口径**：typecheck / SessionMessageService 回归为**资源门**（非产品红）；按纪律不复跑更高 RSS、不改写成 PASS。
- **未跑**：live / dev / CDP / MDLT（通道 B）；渲染 browser 全量。

---

## 四、残余 / 依赖（显式三值）

| # | 残余 | 三值 | 归属 / 依赖 |
|---|---|---|---|
| R1 | **C5「关=一切 eureka 特有面不可达」** 尚未以 live 逐项遍历取证 | **未闭合** | 通道 B（MDLT）逐项遍历；本波只落静态门控 |
| R2 | 共享/baseline 核配置（#3/5/6/7/8/17/18/19/20）不按单实例 madoka 剥离 | **BLOCKED（共享核跨实例）** | 前置 = 实例隔离配置（per-instance kernel config）或人类显式裁决；当前共享实例靠路由层门控 |
| R3 | typecheck node/web | **BLOCKED（resource）** | child RSS >1536（1609.7 / 1585.8）；不得再高；需后续资源窗口或分片 |
| R4 | SessionMessageService / EurekaAgentService 主进程门控未直接单测 | **未闭合（测试）** | 测试文件导入 DB/drizzle 树 RSS >1536；当前由门控模块单测 + esbuild 解析覆盖 |
| R5 | 主进程门控 = per-instance 覆盖（UI 切换即写）；桥侧同步为 best-effort——桥/令牌不可用时**主进程已跟随 UI**，但**共享桥的 Python 全局状态可能滞后**（桥门暂开） | **残余（登记）** | 渲染层 + 主进程覆盖仍是主门控；共享桥全局状态属既有架构（全机 1 桥），live 复验同步时延 |
| R6 | `IpcChannel` 守卫测试 `ipc-channel-sync.test.ts` 未复跑（键已同步） | **未跑** | 小体量测试，后续补跑 |
| R7 | live 上下文连续 / 六组合 | **未闭（未跑）** | live 窗 |

**不宣称**：C5 / C1–C9 / WP7 / f26 闭合 / 坐签① 均未发生；本 brief 不构成任何 PASS 或人类签收。

---

## 五、三段交接 + wall

- **(1) 工程过程**：读四锚 + branch_gap_audit + cherry-write-surface + w4m1b/w4m1 brief + manifest → 23 项分类 → 新增门控读取面 + 启闭同步 IPC → 路由/invoke/spawn/SI 核投影门控 → cherry 写面 N 组扩张 + 变更档 → F40 GREEN/RED/回归/资源门 → 本 brief + 四锚 append。
- **(2) 交接状态**：**未闭合（仅静态门控面）**。4 门控已落 + 9 SI 投影 + 1 结构 + 5 传递 + 4 豁免；共享核与 live 显式 BLOCKED/未闭合。
- **(3) 最终结果**：新增 1 门控模块 + 1 测试；改 8 个 cherry 文件（N 组逐文件）+ 写面扩张 + 变更档；`public/`、`current-note`、未列名 cherry 零改动。
- **wall**：F40 十五次运行累计 ≈ 84.6s（含 GREEN/RED 各两轮 + 回归 + 资源门 BLOCKED + IPC 守卫）；外加文档/代码编辑与 esbuild 解析未仪器化；**无 live / 无 dev / 无端口占用 / 无共享核桥触碰 / 无无界循环**；单次 ≤5min，全程经 F40。注：机器上另有他人 electron-vite dev 进程（非本叶所有，未触碰），renderer 三文件合并树 RSS 受系统负载波动（D-T4）。
