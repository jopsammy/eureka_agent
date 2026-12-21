# R2a 功能组 A 执行报告（回合真相 / 历史 / 耗时 / 工时 / 最后工具 / 治理续接 / logo）

- 日期：2026-10-25
- Owner：R2 功能组 A（唯一 owner；直接改模块12 + cherry 宿主）
- 范围：R5-01 / R5-02（支持）/ R5-10（数据侧）/ R5-16 / R5-17 / R5-22（分类）/ R5-26
- 未触碰：TerminationModal / Receipt / Actions / Canvas / Label / Card 详情（B/C/D 组）；`public/`；`current-note.md`；未启动 dev。
- 变更档：`.trae/documents/20261025_模块12_R5功能组A回合真相与工时.md`

## 一、ID 逐条状态

| ID | 状态 | 改动 | 证据 |
|---|---|---|---|
| R5-01 | 已实现（通道 A 绿） | 历史改为纯派生：`turnTimeline.selectRootTurnBoundaries`（消息边界）+ `planTurnTimeline`（`sessions.created_at` 落回合）+ `useClusterTurnHistory`（只读快照，无内存 Map）；当前树**仅当前回合**子节点；无 `created_at` → `unassigned`（不进树；隐藏机判锚计数；不伪造）；启动/重载=同输入同输出 | module12 `turnTimeline.test.ts` 8/8（含幂等、无 created_at、早于首条边界）；cherry `ClusterTreeReplay.r5b2` 9/9（含两回合、幂等、上限） |
| R5-02 | 已提供数据面 + 两回合单测（未跑真实 LLM，按指令） | 两回合轨迹夹具 `src/__tests__/fixtures/twoTurnTrajectory.ts`；`turnTimeline`/`useClusterTurnHistory` 可直接被集成/活测复用 | module12 `turnTimeline.test.ts` 两回合/治理回传/无源用例；cherry `ClusterTreeReplay.r5b2` ②两回合 + 端到端回放 |
| R5-10 | 数据侧已交付（**未改 Card 渲染**） | `ClusterChildDetail.lastTool` = 最后一条 TOOL 的 `toolName · command/首个参数`（换行压平单行；无工具 → null）；running 时 2s 轻量重读（同一 loader/解析面） | cherry `R2aTurnTruth.r2a.test.ts` 2 条；typecheck 0 |
| R5-16 | 已修复 | 顶部文案 `回合` → `耗时`；`startedAt` 消息 createdAt（缺失用块最早时间兜底）；`endedAt` 对 assistant 消息+块取最大时间；倒挂/非法/未结束 → null（不伪造 00:00） | cherry `ClusterTreeTurnMeta.r5b` 10/10（含治理回传不入回合、块兜底、倒挂）；`R4Hud.r4` 11/11（browser） |
| R5-17 | 已实现 | 新增 `工时 = 根当前回合耗时 + 当前回合全部子代理 span 之和`；span 起点 `created_at`、非运行终点 `updated_at`、running 用 `now`（1s tick）；任一 span 缺源 → 整笔 `null`（不估算）；`listChildSessions` 返回 `updated_at`（列已存在，**无设计分叉**），zod 可选投影 | module12 `workTime.test.ts` 5/5；main `SessionService.test.ts` 39/39（含 updated_at 映射）；`R4Hud.r4` 工时渲染断言 |
| R5-22 | 已实现共享判据 | 唯一判据 `turnContinuation.ts`：`[治理回传]` user 消息（首个 MAIN_TEXT 前缀）+ `governanceFamilyOf`（Geass/Homura/GN-004/unknown）同回合续接；`rootInput`/`useRootTurnMeta`/`turnTimeline` 三处共用；真实时序不改写、不新增 origin | cherry `R2aTurnTruth`（origin 跳过回传）；`ClusterTreeTurnMeta`（startedAt/summary/耗时跳过回传）；module12 ⑥；`R3TurnOrigin` 25/25 |
| R5-26 | 已实现 | HUD 左上品牌图形改纯黑白（黑填充 + 白分隔线，18px，40px chrome 不变）；机判锚 `data-cluster-brand-mark="monochrome"` | `R4Hud.r4` 断言语义 + 浏览器 computed `rgb(0,0,0)` |

## 二、改动文件

### 模块12（`modules/模块12_集群树可视化`）
- 新增：`src/domain/turnContinuation.ts`、`src/domain/turnTimeline.ts`、`src/domain/workTime.ts`
- 修改：`src/domain/rootInput.ts`、`src/domain/index.ts`、`src/view/ClusterTreeHudMeta.ts`、`src/view/ClusterTreeHudTopBar.tsx`、`src/view/types.ts`
- 测试：`src/__tests__/turnTimeline.test.ts`、`src/__tests__/workTime.test.ts`、`src/__tests__/fixtures/twoTurnTrajectory.ts`

### cherry（`cherry-studio-v1.9`）
- 新增 shim：`src/renderer/src/services/subagent/turnTimeline.ts`
- 修改：`src/renderer/src/hooks/agents/useRootInputId.ts`、`src/renderer/src/pages/agents/hooks/useRootTurnMeta.ts`、`.../useClusterTurnHistory.ts`、`.../useClusterChildDetail.ts`、`.../components/ClusterTreeTrigger.tsx`
- 主进程/类型：`src/main/services/agents/services/SessionService.ts`（`updated_at`）、`src/renderer/src/types/agent.ts`（zod 可选）
- 测试：新增 `.../hooks/__tests__/R2aTurnTruth.r2a.test.ts`；更新 `ClusterTreeReplay.r5b2.test.tsx`（生产者改为纯派生）、`ClusterTreeTurnMeta.r5b.test.tsx`（boundaries/续接/块兜底）、`R4Hud.r4.test.tsx`（耗时/工时/logo）、`SessionService.test.ts`（updated_at）

## 三、测试执行（Python subprocess → node.exe；creationflags=0x08000000；≤5min/轮；未启 dev）

| # | 轮次 | 命令口径 | rc | 结果 |
|---|---|---|---|---|
| 1 | module12 全量 | `vitest run --config modules/模块12…/vitest.config.ts` | 0 | **6 files / 82 tests passed**（原 69 + 新增 13） |
| 2 | cherry renderer（jsdom 定向） | `vitest run --project renderer <4 files>` | 0 | **4 files / 48 tests passed**（R2aTurnTruth 4、R3TurnOrigin 25、Replay 9、TurnMeta 10） |
| 3 | cherry renderer-browser（TopBar/HUD/Trigger/Replay 组） | `vitest run --project renderer-browser <5 files>` | 0 | **5 files / 47 tests passed**（R4Hud 11、Replay 9、Reuse 3、TurnMeta 10、Trigger 14） |
| 4 | cherry renderer-browser（回归扩面） | 10 files：Detail/Actions/Arbitration/Panel/PanelF6/ArchiveGovernance/Integration/R5Visual/Chrome/Background | 0 | **10 files / 74 tests passed** |
| 5 | cherry main（SessionService） | `vitest run --project main src/main/.../SessionService.test.ts` | 0 | **1 file / 39 tests passed** |
| 6 | typecheck web | `tsgo --noEmit -p tsconfig.web.json --composite false` | 0 | **0 errors** |
| 7 | typecheck node | `tsgo --noEmit -p tsconfig.node.json --composite false` | 0 | **0 errors** |

> 说明：module12 本地 `node_modules` 仅 `.vite` 缓存；为执行单测，创建了 `vitest`/`vite` → cherry `node_modules` 的**目录联接**（环境向、非代码、未入库）。cherry 渲染层测试按 AGENTS §4.8 以 `renderer-browser`（真实 Chromium）为主；纯函数 hook 测试在 jsdom 定向跑亦绿。

## 四、关键判定与证据

1. **updated_at 可得（无设计分叉）**：`sessionsTable.updated_at` 已存在且写入路径齐全（注册/更新均写）；仅需在 `listChildSessions` 投影与 zod 加可选字段。**未触发闸门包**。
2. **回合落位口径**：边界=非续接 user 消息（消息顺序权威）；子会话 `created_at` 落在 `[边界.start, 下一边界.start)`；最后边界吸收其后子会话；`created_at` 缺失/时间窗歧义 → `unassigned`；**早于首条已知边界**（消息分页未加载更早回合）→ `beforeFirstBoundaryIds`，**不进当前树**（不冒充当前回合）。
3. **当前树口径（严格）**：`currentWindowKnown=true` 时当前树 = **仅当前回合**已落位子节点；`unassignedChildIds`（无 `created_at`/歧义）与 `beforeFirstBoundaryIds` **均不进当前树**，前者以隐藏机判锚 `data-cluster-unassigned-count` 显式计数（不伪造归属）。`currentWindowKnown=false`（当前边界时间不可判定）时不做时间过滤（诚实回退，显示全部 delegated）。
4. **历史快照状态**：快照 VM 由同一 `buildHostClusterTree` 按回合子集构建；历史节点 state 取实时 registry（缺失 = `unknown`，不伪造）。重启后旧回合 state 可能 unknown（已知边界，非本组验收项）。
5. **R5-22 时序不改写**：仅跳过续接消息作为 origin/startedAt/summary，不重排消息、不注入/删除消息。

## 五、未决 / 已知边界（当前不可判定项）

- **通道 B（真实多回合活测）未执行**：按指令未启 dev / 未跑真实 LLM；R5-02 仅交付数据面与两回合单测。真实「第一回合回放 / 第二回合当前 / 重启后再看」需 R4 活测车道执行（探针可直接消费 `TWO_TURN_MESSAGES`/`TWO_TURN_CHILDREN` 夹具）。
- **历史节点状态持久化**：无 `created_at` 之外的回合状态持久源；重启后历史快照 state 可能 `unknown`（不伪造）。若需精确历史状态，需新增投影（超出本组范围）。
- **块-only 子会话**：无 DB `created_at`/`updated_at` 时不计入当前树（显式 unassigned 计数）；工时整笔 `null`（无源不估算，符合指令）。DB 行登记后按 `created_at` 正常落回合。
- **lastTool running 刷新成本**：选中且运行中的子会话每 2s 读一次 DB（单查询）；未做负载标定，R4 活测观察即可。
- **logo 范围假设**：本组按「HUD 左上 40px chrome 内品牌图形」实现；若人类指应用级左上 logo（非集群树 HUD），需另行确认目标资产。
- **R5-21 全屏标签 5/7**：属 V/S 组，本组未动。

## 六、风险与下一步

- 风险：当前树严格按 DB `created_at` 落位；若某实例 DB 时间戳异常早于当前 user 消息，该子节点会进历史而非当前树（诚实时序口径）；块-only 子会话在 DB 行登记前暂不显示（`data-cluster-unassigned-count` 计数可见）。建议 R4 活测一并核对首轮子节点可见性/登记时延。
- 下一步（建议）：R3 集成跑全量回归 + 真实两回合活测（通道 B）；C 组消费 `lastTool` 做单行缩略；V/S 组处理 R5-21。
