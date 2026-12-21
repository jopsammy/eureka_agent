---
timestamp: "2026-10-27 07:20:00"
issue_id: "模块0-20261027-R9-P1"
status: "已完成（纯函数 + overlay 组件 + 可选 props 集成；宿主接线未做）"
related_files:
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/rootPhase.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/intentGhosts.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterIntentGhost.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/subagentVisual.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/index.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/rootPhase.r9.test.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/intentGhosts.r9.test.ts"
affected_modules: ["模块12"]
---

# R9 T1 · P-1 执行报告：根相位 / intent ghost overlay / 可选 props 集成

> **范围**：module12 `src/view/**` 纯函数与呈现组件 + 通道 A 单测。
> **不宣称**：预委派事件端到端接通、跨回合 UI 闭合、R9-1/R9-2/R9-3 闭合、live 通过。
> **写面**：仅上述 10 个文件。未写 `src/domain/**`、cherry、`public/`、`.trae/**`、`AGENTS.md`；未 build；未启停 dev / 核 / 桥；pnpm 全部经 `python run_pnpm.py`（无窗）。
> **依据**：CP-V §3.2 / §5.1–§5.8 / §8（已人类 [V] 批准；变体 A、0.35、无弧、同帧替换）· `CP_V_SAMPLES.json` S1–S5/S8/S10/S11 · P-3 REPORT / `subagentIntent.ts`（只读类型源）· P-2 REPORT / `usageInstances.ts`（只消费未改）。

---

## 一、交付物

| # | 文件 | 性质 |
|---|---|---|
| 1 | `src/view/rootPhase.ts` | 新建：`RootPhase`（仅 3 值）+ `deriveRootPhase` + `rootPhaseLabel`；纯函数、零计时器 / I/O |
| 2 | `src/view/intentGhosts.ts` | 新建：overlay 状态机 + 结构镜像类型 + 5 常量；不 import cherry |
| 3 | `src/view/ClusterIntentGhost.tsx` | 新建：不可点击 ghost overlay 立方体（复用 `Cube` requested 几何 + `G4_TOKENS`） |
| 4 | `src/view/ClusterTreePanel.tsx` | 可选 props + `data-r9-root-phase` + 透传 |
| 5 | `src/view/ClusterTreeIso.tsx` | 可选 props + `anchorOf` 放置计算 + 归档 / history 抑制 + 透传 Canvas |
| 6 | `src/view/ClusterTreeCanvas.tsx` | 可选 props + `GhostLayer`（`data-r9-pending-intents`）+ 在 World 内渲染 ghost |
| 7 | `src/view/subagentVisual.ts` | E 项：`visualMarkOf` / `colorForRole` 改为 re-export `../domain/identity`，删重复颜色表 |
| 8 | `src/view/index.ts` | F 项：导出新类型 / 函数 / 组件 / 常量 |
| 9 | `src/__tests__/rootPhase.r9.test.ts` | 新建：9 例 |
| 10 | `src/__tests__/intentGhosts.r9.test.ts` | 新建：23 例（含 3 例组件 DOM 锚点） |

**未触碰**：`src/domain/**`（`subagentVisual` 仅 import）、P-2 `usageInstances.ts`、cherry、`public/`、`.trae/**`、`AGENTS.md`。

---

## 二、P-4 接线契约（事件 → 状态机调用顺序）

### 2.1 宿主持有状态

```ts
let ghostState: IntentGhostState = createGhostState()
let rootPhase: RootPhase = 'idle'
```

`ghostState` 只进 overlay；**禁止**写 registry / SUBAGENT block / Dexie / terminalFacts / `vm.nodes|order|stats`。

### 2.2 事件顺序（严格按到达顺序）

| # | 宿主事件 | 必须调用 | 返回值 / 后续 |
|---|---|---|---|
| 1 | 收到 `chunk.type==='raw'` 且 `rawValue.type==='subagent-intent'` | `ghostState = ingestIntent(ghostState, rawValue, now)` | 非法帧 / 同 `intentKey` 重复 ⇒ 原 state 原样返回（丢弃、不抛） |
| 2 | 收到 `subagent-start` | `const r = ingestStart(ghostState, { childKernelSessionId, childSessionId, restored }, now)`；`ghostState = r.state` | `r.restored===true` ⇒ 建 **history** 节点（`turnVisibility='history'`，不入当前树/统计）；否则用 `r.childSessionId` 建/合并真实节点，继承 ghost slot；`replacedIntentKey` 仅供台账 |
| 3 | 收到 `subagent-intent-cancelled` | `ghostState = ingestCancelled(ghostState, rawValue, now)` | 非法 `reason` / 空字段 ⇒ no-op（**不得误删既有 ghost**） |
| 4 | 每帧 / 短周期（rAF 或 ≤100ms） | `ghostState = tickGhosts(ghostState, now)` | 150ms 揭示、3000ms 超时、`removeAt+120ms` 删除；**不要用定时器直接改 state** |
| 5 | 每次 render | `deriveRootPhase({ generating, turnStartAtMs, hasProgress, hasPendingIntent, restored })` | 3 值；`pendingIntentCount(ghostState)` 供根反馈 |

### 2.3 传给 Panel（P-4 单点装配）

```tsx
<ClusterTreePanel
  vm={vm}
  layout={layout}
  rootPhase={rootPhase}                       // 缺省 ⇒ 'idle'（add-only 属性）
  intentGhosts={mountedGhosts(ghostState)}    // hidden 不计；无 anchor 的仍由 Iso 过滤
  pendingIntents={pendingIntentCount(ghostState)}
  kernelToCherryId={kernelToCherryMap}        // 见 2.5；可选
  ...existingProps
/>
```

- `mountedGhosts` 返回 visible + removing（hidden 不返回）；
- `pendingIntentCount` = `mountedGhosts().length`（**不是** state 内 ghost 总数）。

### 2.4 新增可选 props（全部缺省向前兼容）

| 层 | props | 语义 |
|---|---|---|
| `ClusterTreePanelProps` | `rootPhase?: RootPhase` / `intentGhosts?: readonly IntentGhostVM[]` / `pendingIntents?: number` / `kernelToCherryId?: KernelToCherryIdMap` | 根相位 + overlay + 父锚点映射 |
| `ClusterTreeIsoProps` | 同上（含 `kernelToCherryId`） | Iso 负责 `anchorOf` + slot 放置；Canvas 负责世界坐标渲染 |
| `ClusterTreeCanvasProps` | `intentGhosts?: readonly IntentGhostPlacement[]` / `pendingIntents?: number` | 仅在 World 内渲染，随相机缩放 |

### 2.5 父锚点（关键契约）

- `ingestIntent` 时 intent 帧**没有 cherry id**，`IntentGhostVM.parentNodeId` 先存 **`parentKernelSessionId`**；
- P-4 必须传 `kernelToCherryId`（root 的核 id → `vm.rootId` 也应在表中），否则只有「`parentNodeId` 已是 cherry id」的 ghost 能挂载；
- `anchorOf` 未命中 ⇒ `null` ⇒ Iso **不挂载 DOM**（只保留内部条目到超时），**不猜位置**；
- 孙辈先到（父本身 pending）本叶**不做链式上溯**（签名不含 state/vm）；P-4 需先解析到最近已登记祖先，或接受 `null` 不挂载（显式残余 R5）。

### 2.6 产出 DOM 锚点

| 锚点 | 落点 | 取值 |
|---|---|---|
| `data-r9-root-phase` | `ClusterTreePanel` 根 `PanelRoot` | `preparing｜working｜idle`（缺省 idle） |
| `data-r9-ghost="1"` | `ClusterIntentGhost` 包裹层 | 仅 visible / removing 渲染；hidden 返回 `null` |
| `data-r9-intent-key` | 同上 | `${parent}:${child}` |
| `data-r9-ghost-visibility` | 同上 | `visible｜removing`（永不输出 hidden） |
| `data-r9-intent-child-kernel` | 同上 | intentKey 冒号后段（add-only） |
| `data-r9-pending-intents` | `ClusterTreeCanvas` 的 `GhostLayer` | 已挂载 ghost 数（= `[data-r9-ghost]` 数；不进桶 / total） |

- **归档 / 历史**：`scene==='archive'` 时 Canvas 不渲染（既有结构）；父节点运行期带 `turnVisibility==='history'` 时 Iso 不放置 ghost；真实历史节点仍由真实节点渲染，不以 ghost 冒充。
- `data-r9-pending-intents` 采用 **ghostPlacements.length**（保证与 DOM 逐一相等）；若 P-4 只传 `pendingIntents` 而 ghosts 数组缺省，则降级显示该值（此时无 ghost DOM，属调用方误用，不得作为 live 判据）。

---

## 三、测试（通道 A · 红先证两跑制）

**命令**（module12 cwd，经 `run_pnpm.py` → `pnpm.cmd`，无窗；单次 ≤5min）：

```powershell
python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" exec vitest run --project module12-cluster-tree src/__tests__/rootPhase.r9.test.ts src/__tests__/intentGhosts.r9.test.ts --reporter=default
```

### 3.1 运行记录

| 轮次 | rc | 计数 | 墙钟 |
|---|---|---|---|
| **RED（实现缺失）** | **1** | 2 failed suites / **0 tests**（`Failed to resolve import "../view/rootPhase"`、`"../view/intentGhosts"`） | 1.45s |
| 中间轮（测试自身键错误） | 1 | 28 passed / 1 failed（anchor 用例取 ghost 用错 key） | 1.47s |
| **GREEN（P-1 两文件）** | **0** | **32 passed / 32**（rootPhase 9 + intentGhosts 23） | 2.51s（进程墙钟 3.88s） |
| 回归 `clusterTree.test.ts` + `clusterIso.test.ts` | **0** | **38 passed / 38** | 2.64s（进程墙钟 4.36s） |
| 模块12 全量 | **0** | **172 passed / 172**（9 files） | 3.62s |
| L0 静态 `tsc --noEmit` | **0** | — | 5.80s |

> 运行口径：测试以 `--project module12-cluster-tree` 显式指定（任务命令）；`run_pnpm.py` 固定 cwd = cherry，故用 `pnpm --dir` 切换。

### 3.2 用例清单（32）

**rootPhase（9）**：idle 优先级（含 progress/pending/restored）、preparing、progress→working、pending→working、restored→working、reload `turnStartAtMs=null`→working、null 时禁止 preparing、label 三值、枚举闭合（不含 `delegating`）。

**intentGhosts（23）**：常量 / 空状态 / S1 fast-path / S2 150ms 揭示 / 已显形 tick 幂等 / S3 3000ms 超时 + 120ms 淡出 / S4 cancel 已显形驻留 / S4 cancel 未显形直删 / S4 非法 reason 不误删 / S4 非法 cancel 载荷 no-op / S5 replaced / S5 restored 立删 / S5 restored 未显形 / start 无 ghost no-op / S8 不同 intentKey 并发 / S8 同 key 去重 / anchor root·child·null / pending=mounted / 11 类非法 intent 帧 / 状态不可变 / 组件 visible·hidden·removing DOM 锚点。

### 3.3 红先证明细

| 层级 | 做法 | 证据 |
|---|---|---|
| 文件级 | 先写测试、后写实现：首次运行 2 suites 均因 import 解析失败 rc=1、0 tests | §3.1 RED 行 |
| 用例级 | 每个 `it` 内置 `mustThrowAssertion(...)`：故意断言错误期望（如 `expect(pendingIntentCount(state)).toBe(1)` while 0、`rootPhaseLabel('preparing')==='集群树'`、`data-r9-ghost-visibility="hidden"`）并捕获 `error.name==='AssertionError'` | 测试源码 `mustThrowAssertion` 调用点 |
| 判据非恒真 | 正向断言与反事实断言同测例并存；若判据恒真/恒假，反事实断言不会抛 AssertionError | GREEN 32/32 |

> 中间轮 1 次失败为**测试代码**（`ghostOf` 未传非默认 key），修正测试取值而非放宽实现；实现语义未因此变更。

---

## 四、E 项（`subagentVisual.ts`）收口

- `visualMarkOf` / `colorForRole` 现由 `../domain/identity` 唯一实现，`subagentVisual` 仅 re-export；删除本地 `VISUAL_COLORS` / `MARK_ICONS` 中的重复颜色实现。
- `iconForRole` / `accentForRole` 保留为兼容导出（`accentForRole = colorForRole`），既有调用点零改动。
- 导出面核对：domain 的 `visualMarkOf(role, roles?)` / `colorForRole(role, roles?)` 与原 view 实现签名一致（默认 roles = `ROLES` = `DEFAULT_MODEL_DATA.roles`）；**无需兼容别名**，仅保留原有 view 扩展函数。

---

## 五、残余 / 明确未做（不得视为闭合）

| # | 项 | 归属 |
|---|---|---|
| R1 | **宿主接线**：cherry `subagent-intent` / `subagent-start` / `cancelled` 帧 → 本状态机、rAF tick、`kernelToCherryId` 装配、`turnVisibility` 标记 | **P-4** |
| R2 | **入口 chip 相位**：`data-r9-entry-chip` / `data-r9-entry-phase` + 文案 + 根 preparing 视觉（呼吸 +30%、elapsed、无弧） | **P-4**（P-1 只提供 `rootPhase` / label） |
| R3 | **slot / 不跳位**：本叶 ghost 用「父锚点 + 固定偏移」呈现；真实节点继承 slot、≤2px 位移判据归 P-4 | P-4 |
| R4 | **hover 5 条轮播文案**：CP-V §3.1 的 ghost hover copy 未实现（本叶只做不可点击 + 半透明视觉） | P-4 / 后续 |
| R5 | **孙辈先到链式上溯**：`anchorOf` 只做单级映射，无 state 无法上溯；未命中 ⇒ 不挂载 | P-4 先解析 / 后续增强 |
| R6 | **`data-cluster-stat-preparing` 底栏计数** | P-4（P-1 不写底栏 / 不进桶） |
| R7 | **live / 通道 B**：未启 dev、未注入提示词、无 CDP 证据；S2/S3/S4/S5/S8 端到端未跑 | V2b/V3（G-T2 后） |
| R8 | **`pendingIntents` 与无 anchor ghost**：纯函数计数包含无 anchor 的已揭示 ghost；DOM 计数只含可挂载者。P-4 若需严格相等，应先过滤或接受「内部条目只等超时」 | P-4 口径确认 |
| R9 | **超时淡出**：3000ms 进入 removing，3120ms 删除（符合 S3 `ghostRemovedByMs=3330`；若 live 要求 3000ms 当帧归零需另行裁决） | 设计已容 |

**明确不宣称**：R9-1 / R9-2 / R9-3 闭合；CP-V 总闸通过；预委派 UI 已接通；跨回合 UI 已闭合；任何 live 证据。

---

## 六、三段交接

- **(1) 工程过程**：读 CP-V §3.2/§5/§8、样例 JSON、P-3 类型源与报告、P-2 报告、module12 view/domain 现状与测试风格 → 先写 32 例测试 → RED（rc=1，0 tests）→ 实现 `rootPhase` / `intentGhosts` → 测试键修正 1 处 → GREEN 32/32 → 组件 + Panel/Iso/Canvas 可选 props 集成 → `subagentVisual` re-export → barrel 导出 → 全量回归 172/172 + `tsc` 0。
- **(2) 交接状态**：**P-1 范围内已完成（纯函数 + overlay 组件 + 可选 props）**；**宿主接线（P-4）未开始**；**live 未跑**；R9 任务**未闭合**。
- **(3) 最终结果**：10 个文件落盘；`tsc --noEmit` rc=0；R9 新增 32 例全绿；既有 38 例与模块12 全量 172 例零新红；红先证见 §3.3；残余 R1–R9 如上。
