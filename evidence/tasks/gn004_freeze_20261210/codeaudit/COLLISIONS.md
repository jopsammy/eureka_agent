# COLLISIONS · 在飞写面与协调风险（只登记，不执行协调）

> 只读审计叶。依据：`.trae/documents/` 近 ~14h 变更档 + 目标文件 mtime + cherry 仓 git 状态（kernel 2026-12-10 00:5x 采样）。
> 目的：让主线程判断「是否有他线正在改同一文件」以及建议协调方式；**本叶不执行任何协调动作**。

---

## 1. 目标文件 mtime（相对 out 构建与实例启动）

| 文件 | mtime | 与 out/main(23:53:07) / out/renderer(23:53:27) / 实例启动(22:56:25) 的关系 |
|---|---|---|
| `src/main/.../EurekaAgentService.ts` | **2026-12-10 00:19:01** | 晚于 out/main 构建与启动 ⇒ **运行实例不含** |
| `src/renderer/src/services/subagent/finalReplyReconcile.ts` | **2026-12-09 23:52:36** | 晚于启动 22:56、≈ out/renderer 构建；运行实例不含其 23:40 改动 |
| `src/renderer/src/pages/agents/components/AgentSessionMessages.tsx` | **2026-12-09 23:23:59** | 晚于启动；运行实例不含 |
| `src/renderer/src/store/thunk/messageThunk.ts` | **2026-12-09 22:18:51** | 早于启动 22:56 ⇒ 运行实例**可能含**该版 |
| `src/main/.../channels/sessionStreamIpc.ts` | 2026-12-08 15:34:45 | 早于启动 ⇒ 运行实例含 |
| `src/main/.../channels/SessionStreamBus.ts` | 2026-12-01 15:48:40 | 早于启动 ⇒ 运行实例含 |
| `src/renderer/src/hooks/agents/useSessionStream.ts` | 2026-08-04 | 死代码（无消费），可忽略 |

> 结论：`EurekaAgentService.ts` / `finalReplyReconcile.ts` / `AgentSessionMessages.tsx` 三个关键文件在本实例启动后仍被改写 ⇒ 它们是**活跃在飞写面**，且运行实例未加载其最新版本（H-D）。

## 2. cherry 仓 git 状态（未提交 = 在飞）
采样（`git -C cherry-studio-v1.9 status --porcelain`，仅相关路径）：
```
 M src/renderer/src/pages/agents/components/AgentSessionMessages.tsx
?? src/main/services/agents/services/EurekaAgentService.ts
?? src/renderer/src/services/subagent/finalReplyReconcile.ts
```
- `AgentSessionMessages.tsx` 已跟踪、**有未提交改动（M）**。
- `EurekaAgentService.ts` / `finalReplyReconcile.ts` 在该仓为**未跟踪（??）**（新文件或仓结构差异）。
⇒ 三文件均处「未落定」状态，任何修改前应确认当前写者与最近变更档的完成态。

## 3. 近 ~14h 变更档（与目标文件相关者）

| 变更档（mtime） | 触及文件 | 状态 | 与本次修复设计的关系 |
|---|---|---|---|
| `20261209_模块8_最终回复漏吐反式对账修复.md`（12-09 20:38） | finalReplyReconcile.ts（新）、AgentSessionMessages.tsx、其测试 | 已完成（叶不自闭合）| **本设计直接扩展其 FinalReplyReconciler**；该档已把「单句柄引用计数」登记为未红先证未改（:116,118）|
| `20261209_模块8_旧内容闪入新对话修复.md`（12-09 23:53/23:40） | finalReplyReconcile.ts、AgentSessionMessages.tsx、其测试 + 构建 | 已完成；§5.3 自证 preview 需重启才生效 | 本设计必须**保留**其 `isTurnInProgress` 守卫语义（不得回退）|
| `20261209_模块8_终态对账鲁棒与failed语义.md`（12-10 00:22） | EurekaAgentService.ts（reconcileTurnState / runWatchdog）+ wp4 测试 | 已完成 | 触及同一主进程文件；本审计的 G3/H-E 分析与其 reconcile 判据相关 |
| `20261209_模块8_回合模型跟随修复.md`（12-09 23:48） | EurekaAgentService.ts（sendKernelPrompt `:1660,:2177`）+ promptModelBinding 测试 | 已完成 | 同文件在飞改动 |
| `20261209_模块8_UI流闪上下滚修复.md`（12-09 20:23） | AgentSessionMessages.tsx（scroll/stick） | 已完成 | 同组件区段（滚动），与本设计区段不同但同文件 |
| `20261209_模块8_小水杯位置与历史用量修复.md`（12-09 19:29） | renderer 侧 | 已完成 | 低相关 |

> 说明：`EurekaAgentService.ts` 在 23:48（模型跟随）与 00:22（WP4）两档连续被改，且源 mtime 00:19:01，属**多档连续在飞**；`AgentSessionMessages.tsx` / `finalReplyReconcile.ts` 亦有 20:38→23:40→23:53 连续演进。

## 4. 共享证据目录
- 本叶只写 `test_reports/gn004_freeze_20261210/codeaudit/**`。
- 同目录下 `evidence/raw/**`（`agents_ro.db`、`truth_root_dump.txt`、`truth_gn004_window*.txt`、`ring_timeline.txt`、`stat_build.txt`、`query_*.py` 等）由其他叶产出；本叶**只读**引用，未改动（采样时 `agents_ro2.db` 00:58:14、`truth_gn004_window_console.txt` 00:57:11 仍在增长，说明**其他叶在并发写入该证据目录**）。

## 5. 与推荐修复（FIX_DESIGN P0）的写面重叠与协调建议（不执行）

| 拟改文件 | 他线在飞 | 冲突风险 | 建议协调方式（供主线程）|
|---|---|---|---|
| `sessionStreamIpc.ts`（P0-1 引用计数）| 低（mtime 12-08，无近档）| 低 | 可较独立推进；先确认无他线正在改该文件 |
| `finalReplyReconcile.ts`（P0-2 停滞触发）| 高（20:38/23:40/23:52 多档）| **中高**（同模块演进中）| 与 finalReplyReconcile 当前写者取令牌；保留 `isTurnInProgress` 守卫 |
| `AgentSessionMessages.tsx`（P0-2 接线）| 高（20:23/20:38/23:23/23:40）| **中高**（组件文件多档叠加）| 逐区段令牌（滚动区段 vs 安全网区段分离）；避免整文件覆盖 |
| `messageThunk.ts`（P0-2 新 merge thunk）| 中（mtime 22:18；高密度测试 mock 面）| 中 | 仅**新增**导出/函数，不改既有 REPLACE 语义；注意 `AgentSessionMessages.tsx:312-315` 关于「新增命名导出会炸 mock 面」的既有警示 |

## 6. 结论（只登记）
- **存在活跃在飞写面**：三个关键文件在本实例启动后被改写且未提交；`EurekaAgentService.ts` 为多档连续在飞。
- 推荐修复（P0-1 独立、P0-2 跨 3 文件）与在飞写面**部分重叠**，尤以 `finalReplyReconcile.ts` / `AgentSessionMessages.tsx` 为甚。
- **建议**：P0-1 先行独立落地；P0-2 在取到 `finalReplyReconcile.ts` + `AgentSessionMessages.tsx` 当前写者令牌、并确认 23:40 守卫为基线后，按区段（非整文件）追加。**本叶不执行任何协调/写码动作。**
