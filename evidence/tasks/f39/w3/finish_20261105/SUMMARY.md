# f39 W3 收尾叶 · 证据摘要（2026-11-06）

> 叶职责：subtreeActivity IPC/preload、入口活动门、旧测试期望（T2/T9/T10/T11/T13 的**组件/主进程面**）。
> **不宣称 T2/T9/T10/T11/T13 闭合**；live 面一律未执行。三值状态见 §四。

---

## 一、修改文件（逐文件/区段）

### A. cherry 主进程 / preload / trigger
| 文件 | 区段 | 内容 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/channels/sessionStreamIpc.ts` | `:58` 常量；`:146-322` 聚合层；`:476-510` handler | 新增 `agent-session-stream:cluster-subtree-activity`；`buildSubtreeActivityForSession`（cherry 根→核根、cherry 森林后代映射、核 parentID 树 kernel-only、registry 合并、4s deadline、fail-closed）；核会话列表 2s 短 TTL 单飞；非法入参/异常返回 `activityUnknown=true` |
| `cherry-studio-v1.9/src/preload/index.ts` | `:793-818` | 暴露 `agentSessionStream.clusterSubtreeActivity(sessionId)`（请求 `{sessionId}`；响应 `SubtreeActivity`） |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | `:295-309`；`:1267-1310` | 探测/缓存并注入 `subtreeActivityOf`；API 缺失/探测失败/未完成 ⇒ 显式 `activityUnknown=true`（fail-closed unknown），**不发假探测** |

### B. module12（归 f27 owner 令牌；未改 Panel/Canvas/Archive）
| 文件 | 区段 | 内容 |
|---|---|---|
| `modules/模块12_集群树可视化/src/view/ClusterTreeCardModel.ts` | `:82-95` | 新增唯一门 `subtreeTerminableOf(node, activity)`：有聚合只看活动（active/unknown ⇒ 可终止）；无聚合回退 run 态 |
| `modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx` | `:40-41`、`:80-118`、`:209` | 行视图终止入口读 `subtreeActivityOf`（显式 prop 优先，context 兜底）；`data-cluster-can-act` 接活动门；title/aria 含「及其下级」；`NodeActionPanel` 显式接同一 activity |
| `modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx` | `:44-47`、`:155-180` | 详情卡终止入口读 `subtreeActivityOf`；target 空闲+后代 running ⇒ 启用；全静默 ⇒ 禁用；title 含「及其下级」 |
| `modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx` | `:134-138`、`:204`、`:544` | 新增 `subtreeActivityOf` prop 并显式下传 Canvas（Panel 不在本叶写面；live 路径由 `SubtreeActivityProvider` context 提供） |

### C. 测试
| 文件 | 内容 |
|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/sessionStreamIpc.f27ClusterActions.test.ts` | mock 补 f39 依赖；新增 3 例：channel 注册+原样响应、聚合快照注入、busy 不可达 fail-closed（含内联反事实） |
| `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.f27ClusterActions.test.ts` | 13 处旧期望改为 **A1（target 自身有 run ⇒ 进 affected 首位）**；同核多 cherry 行改为「只保留一项」；保留红先证 |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeActions.f27f.test.tsx` | 产品路径恒 `subtree`（禁止 A2/node）；红先证反事实 |
| `modules/模块12_集群树可视化/src/__tests__/f39EntryActivityGate.test.tsx`（新） | 行视图/详情卡活动门：active 启用、silent 禁用、unknown fail-closed、单按钮、文案含「及其下级」、内联反事实 |
| `R5LabelHoverAudit.r2d.test.tsx` | **无需改动**（证据侧 harness 单独跑绿 9/9；改动不触及标签/hover 断言） |

**未写**：`public/**`、`opencode/**`、`EurekaAgentService.ts`、`subagentState.ts`、`terminalFacts.ts`、`current-note.md`、S5；未重启共享核/桥；未启 dev。

---

## 二、验证结果（本叶实跑）

| 命令 | 结果 |
|---|---|
| module12 `pnpm typecheck`（tsc --noEmit） | EXIT 0 |
| module12 `pnpm build`（vite build + dts） | EXIT 0 |
| module12 `pnpm vitest run` | **28 files / 299 tests passed**（基线 27/294 + 新 5） |
| cherry main：`EurekaAgentService.f27ClusterActions` + `sessionStreamIpc.f27ClusterActions` + `preloadActorForward` | **3 files / 65 tests passed** |
| cherry main：`sessionStreamIpc.r17d5` + `sessionStreamIpc.arbitration`（module 导入回归） | **2 files / 7 tests passed** |
| cherry renderer-browser 定向 8 文件：`ClusterTreeActions.f27f`、`R2TerminationAtomic.r2`、`ClusterTreeArbitration.f27b6`、`NodeDetailTerminationReport.r7`、`R4CardJump.r4`、`R5bTerminationPortal.r5b`、`ClusterTreePanel.f27b1`、`ClusterTreeTrigger` | **8 files / 111 tests passed** |
| `R5LabelHoverAudit.r2d`（证据 config + 文件过滤） | **1 file / 9 tests passed** |
| cherry main：`EurekaAgentService.f39W2Pure` | **1 file / 14 tests passed** |
| cherry `typecheck:node` | 仅既有无关错误：`EurekaAgentService.R9BusContract.test.ts(140) service.invoke unknown` |
| cherry `typecheck:web` | 仅既有无关错误：`R2C1DetailSafe.r2c1.test.tsx(17) ISO_DEPTH_FACTOR / ISO_SLOT_FACTOR`（barrel 未导出；非本叶文件） |

---

## 三、红先证 / 非恒真

1. **旧期望红跑（真实发生）**：
   - `ClusterTreeActions.f27f` 修前：`R5-05：默认 scope = node: expected 'subtree' to be 'node'`（1 failed）。
   - `EurekaAgentService.f27ClusterActions` 修前：13 failed，典型 `expected [ 'd1', 'd2' ] to deeply equal [ 'd2' ]` / `['p1ord_a','p1ord_b'] vs ['p1ord_b']`（A1 target 收录）。
2. **内联反事实（证明判据非恒真）**：
   - IPC channel：`expect(() => expect(typeof handlers.get(ACTIVITY_CHANNEL)).toBe('undefined')).toThrow()`。
   - fail-closed：`expect(() => expect(input.busyKernelIds).toEqual(new Set())).toThrow()`。
   - 入口门/文案/单按钮：`f39EntryActivityGate` 与 `f39TerminationModal`/`R2` 均含 `mustThrowAssertion` / `toThrow` 反事实。
3. **限制**：IPC/入口实现与测试在同一叶完成，未做「实现前单独红跑」；非恒真由上述内联反事实与旧期望红跑共同证明。

---

## 四、三值 / 未完成 / live 前置

| 项 | 三值 | 说明 |
|---|---|---|
| T2 UI 单按钮 / 文案 | **未闭合**（组件面绿） | 组件/浏览器证据：`f39TerminationModal` 4、`f39EntryActivityGate` 5、`R2TerminationAtomic` 23；无 live [V] |
| T10 续接（活动门前置） | **未闭合** | 入口活动门组件面绿；live 续接未跑 |
| T13 waiting_children 投影 | **未闭合 / live 当前不可判定** | module12 `f39WaitingChildren` 3 绿；`subtreeActivity` IPC 单测绿；live 未跑 |
| T9 可观测性 | **未闭合 / 当前不可判定** | 需 live record/frame/DOM 对账；本叶未启 dev |
| T11 回合存在性 | **未闭合** | 本叶未触及 |

**Live 前置（未执行）**：真实 dev（offset，按 §4.15 领用）/ 真实核/桥、前置配置门（端口三源、agent API 200、madokaEnabled、路由、provider/model、输入口、free≥6144MB/RSS<1GB）；本叶按要求**未启动 dev / 未重启共享核/桥**。

**残留（不在本叶授权写面）**：
- `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/__tests__/useClusterTreeActions.test.tsx`：仍断言 `scope='node'`（旧期望）。
- `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/__tests__/R2TerminateAction.r2.test.tsx`：`R2-03` 旧 scope；`R2-04/R2-07/R2-09` record fixture 未含 A1 target/run 字段；`E2-R1/R3` 旧 affected 口径。需 f27/G2 owner 或主线程授权后更新。
- `R0*` 红基线（`R0M13TerminateRecord` / `R0RedH2Terminate`）按设计仍红，非产品回归。
- `ClusterTreePanel` 未写入（不在本叶授权名单）：`ClusterTreeIso.subtreeActivityOf` 已具备显式 prop，但生产 wiring 目前经 `SubtreeActivityProvider` context；fallback/Canvas 均吃 context。若要求显式 prop 贯通，需主线程把 Panel 纳入写面。
- `EurekaAgentService.ts` 未改：IPC 聚合在 `sessionStreamIpc.ts` 组装后调用既有 `computeSubtreeActivity`，遵守「不写 EurekaAgentService」边界。

---

## 五、失败回退

- 回退本叶：删除 `f39EntryActivityGate.test.tsx`；还原 `ClusterTreeNode/NodeDetailCard/ClusterTreeCardModel/ClusterTreeIso` 到本叶前；删除 `sessionStreamIpc.ts` 的 `buildSubtreeActivityForSession` / handler / 常量；删除 preload `clusterSubtreeActivity`；还原 `ClusterTreeTrigger` 的 unknown 注入；测试期望还原为旧口径（会重新变红）。
- 产品语义回退（activity-scoped → target-state-only）不在本叶权限内，须走 f39 变更/复审。
