# R3-1 叶交付说明（origin/归档 VM + 主进程 created_at 读取面）

> 叶：W1-β / G3「回合/治理」组 · R3-1。**本文件不自称 W1-β 闭合**，只报告本叶。

## 1. 写面（实际改动）

| 文件 | 性质 | 关键位置 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/services/subagent/turnArchive.ts` | 新建 | `TurnArchiveError` L23；`BuildTurnArchiveInput` L62；`deepFreezeTree` L95；`createTurnSnapshot` L128；`buildTurnArchive` L182 |
| `cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts` | 修改（仅读取面） | 返回类型 `created_at: string` L540；映射 `created_at: row.created_at` L563 |
| `cherry-studio-v1.9/src/main/services/agents/services/__tests__/SessionService.test.ts` | 修改（仅期望补字段） | L528-550（旧期望原文以注释保留） |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/R3TurnOrigin.r3.test.ts` | 新建（已预登记） | 19 用例（13 正/负例 + 6 反事实 RED） |

未触碰：`clusterTree.ts`、`subagentSpec.ts`、`useChildSessions.ts`、`governanceGroup.ts`、`vitest.config.ts`、`public/**`、`opencode/**`、`.trae/specs/**`、`AGENTS.md`、`current-note.md`。
（`subagentSpec.ts` / `useChildSessions.ts` 的 mtime 变化来自并行叶 R3-2/R3-3，不是本叶写入。）

## 2. RED → GREEN

| 跑 | rc | Tests | 墙钟 | 日志 |
|---|---|---|---|---|
| RED（先落测试、模块不存在） | 1 | `no tests`（收集期 import 失败） | 5.003s | `red_renderer_browser.log` |
| GREEN（实现后） | 0 | **19 passed (19)** | 4.222s | `green_renderer_browser.log` |
| GREEN main 回归 | 0 | **38 passed (38)** | 4.927s | `green_main.log` |
| typecheck:web | 0 | 0 error（自检 7156 文件、命中新文件） | 2.474s | `typecheck_web.log` |
| typecheck:node | 0 | 0 error（自检 5131 文件、命中改文件） | 2.769s | `typecheck_node.log` |

红侧证据：`Failed to resolve import "@renderer/services/subagent/turnArchive"`（模块不存在）。
绿侧逐条：同原点分组 / 缺失原点 unassigned / 历史降序 + null 最后 + 同值稳定序 / 跨原点交集 0 / 同原点 history 抛 `TurnArchiveError` / 跨 origin 节点重叠抛错 / 深拷贝只读（改 live 不影响 snapshot、replay）/ 递归冻结 / createdAt 仅排序辅助 / 禁止键扫描 / 6 条反事实 RED（判据非恒真）。

## 3. 语义要点（与契约对齐）

- `currentOrigin` = 非空 `rootInputId` → 根节点非空 `originInputId` → `null`。
- `currentTurn` 仅在 origin 非空时成组；`originSource='unassigned'` 的节点**永不成组**，全部进 `unassignedNodeIds`（不伪造）。
- 组根 = `rootId` 若在组内，否则首节点；`newTurn` / `syntheticContinuation` 取组根派生值。
- `createdAt` 只对组根读取（`createdAtOf(rootId)` → 输入 `createdAt` → null），**不参与分组**。
- `history` 降序（null 最后、同值稳定），记录归一为深拷贝 + 冻结；与当前回合同 origin 或节点交集 > 0 ⇒ fail-loud。
- `replay` = `replayOf ?? vm` 深拷贝 + 递归冻结；不共享 live 引用。
- 无 `turnKey` / `turn_key` / `round_*` 字段（测试做递归键扫描）。

## 4. 残余 / 不可判定

1. **created_at 到不了渲染层**（本叶确认，不越界修）：`api/agent.ts:268` 用 `ChildSessionEntitySchema.safeParse(row)` 逐行校验，Zod 默认剥离未声明键；`types/agent.ts` 的 `ChildSessionEntitySchema`（L420-429）无 `created_at`，且不在本叶写面 ⇒ main 读取面已就绪，渲染层投影缺口需由拥有 `types/agent.ts` 的叶补。
2. SSE 恢复帧（`restoreDelegationBlocksForView`，`EurekaAgentService.ts:6327-6345`）未携带 `created_at`（不属本叶写面）。
3. `turnArchive.ts` 目前无生产消费者接线（归 G3 lead merge / 后续叶），本叶只交付 VM + 测试。
4. 未跑通道 B（MDLT）/真机，符合本批 §二「本批不跑」。
