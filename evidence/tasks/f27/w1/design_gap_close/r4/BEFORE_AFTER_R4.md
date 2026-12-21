# f27 r4 · BEFORE / AFTER

> 日期：2026-11-02
> 变更档：`.trae/documents/20261102_模块12_CPV根立方体呼吸修正.md`
> 改前 SHA256 全量清单见变更档 §五。

## 一、chip 侧（回滚）

### BEFORE（r3b 交付态）

`cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx`

```tsx
import { ..., deriveEntryBreathing, ... } from '@eureka/cluster-tree'
...
const breathing = deriveEntryBreathing(active, phase)
...
data-cluster-tree-breathing={active ? 'true' : 'false'}
data-r9-entry-breathing={breathing ? 'true' : undefined}
...
{active ? (
  <RunningPulse size={8} />
) : breathing ? (
  <IdleDot data-cluster-tree-idle="true" className="animation-pulse" ... />
) : (
  <IdleDot data-cluster-tree-idle="true" aria-hidden="true" />
)}
```

```tsx
/* R9 ③-01：preparing 期复用既有全局呼吸动画（animation.css）；降动效下静止。 */
&.animation-pulse {
  opacity: 1;
  @media (prefers-reduced-motion: reduce) { animation: none; opacity: 0.8; }
}
```

### AFTER（r4）

```tsx
// import 中已无 deriveEntryBreathing
data-cluster-tree-breathing={active ? 'true' : 'false'}   // :155 —— 唯一由 clusterActivity 驱动
data-r9-entry-chip="1"                                    // :157 保留（文案/计数锚）
data-r9-entry-phase={phase ?? 'idle'}                     // :158 保留
data-r9-entry-pending={pendingIntents}                    // :159 保留
// 无 data-r9-entry-breathing
{active ? (
  <RunningPulse size={8} />                                // :165-166
) : (
  <IdleDot data-cluster-tree-idle="true" aria-hidden="true" /> // :168
)}
```

`IdleDot` 的 `.animation-pulse` 覆盖块已删除；注释改为「R9 ③-01 已回滚（2026-11-02 r4）」。

### 语义差异

| 项 | BEFORE | AFTER |
|---|---|---|
| `data-cluster-tree-breathing` | `active`（r3b 已复原） | `active`（不变） |
| `data-r9-entry-breathing` | 存在（preparing 时为 `true`） | **删除** |
| chip 视觉 | `preparing` ⇒ `animation-pulse` | `preparing` ⇒ 静态 `IdleDot` |
| 设计正本 | 与 `CP_V_DESIGN.md:138` / `CP_V_ERRATA.md:88` 冲突 | 恢复一致 |

---

## 二、根立方体侧（实现）

### BEFORE（r3b 交付态）

- 根立方体：无 `rootPhase` prop、无 `data-r9-root-breathing` 锚；
- `ClusterTreeCanvas`：不接收 `rootPhase`（`ClusterTreeIso` 也未透传）；
- 根 preparing 仅表现为 `data-iso-state='running'` 的既有 running 呼吸：
  `g4BreatheRight = fill-opacity .92 → 1`（`CubeNode.tsx:451-454`），无 ×1.30 振幅。

### AFTER（r4）

`modules/模块12_集群树可视化/src/view/CubeNode.tsx`

```tsx
// :204  rootPhase?: RootPhase
// :216  const rootPreparing = root === true && rootPhase === 'preparing'
// :283  data-r9-root-breathing={rootPreparing ? '1' : undefined}

// :472-480
/**
 * CP-V ③-01 / SUP-R9-01（r4 变体 A）：根 preparing 呼吸。
 * 振幅算式：running 基准 `scale(1.02) − scale(1.00) = 0.02`；×1.30 = 0.026 ⇒ `scale(1.026)`。
 */
const g4RootBreathe = keyframes`
  0%, 100% { transform: scale(1) }
  50% { transform: scale(1.026) }
`

// :646-654
/* R9 r4：根 preparing 呼吸（SUP-R9-01 变体 A，振幅 ×1.30）。 */
&[data-r9-root-breathing='1'][data-iso-state='running'] .iso-right,
&[data-r9-root-breathing='1'] .iso-right {
  transform-box: fill-box;
  transform-origin: center;
  animation: ${g4RootBreathe} 3.2s ease-in-out infinite;
}
```

`modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx`

```tsx
// :165  IsoNodeProps.rootPhase?: RootPhase
// :271  rootPhase={isRoot ? rootPhase : undefined}   // 仅根传给 Cube
// :360  ClusterTreeCanvasProps.rootPhase?: RootPhase
// :1158 rootPhase={rootPhase}                         // 传给 IsoNode
```

`modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx`

```tsx
// :174  rootPhase,               // 解构（props 接口 :101 已存在）
// :450  rootPhase={rootPhase}    // 仅 current 场景 Canvas；replay 不传
```

`modules/模块12_集群树可视化/src/view/rootPhase.ts`

```ts
// :56  @deprecated 2026-11-02 r4：③-01 已改为根立方体 preparing 呼吸
// :68  export const deriveEntryBreathing = ...  // 保留导出，无消费者
```

### 语义差异

| 项 | BEFORE | AFTER |
|---|---|---|
| 根 preparing 呼吸 | 无（仅 running 恒等呼吸） | `scale(1.026)`，3.2s ease-in-out infinite |
| 振幅算式 | — | `0.02 × 1.30 = 0.026` |
| 根呼吸锚 | 无 | `data-r9-root-breathing="1"`（仅根 + preparing） |
| `data-iso-state` | 不改 | 不改（根 preparing 仍 `running`，既有语义保持） |
| 外环弧 | running 既有弧 | 未新增（仍只有 running/settling 既有弧） |
| 第二指示器 | 无 | 无 |
| `prefers-reduced-motion` | 全停 | 全停（沿用 `CubeNode.tsx` 既有规则） |
| VM / 六桶 / stats | 根不入 stats | 不变（preparing 不是第 7 桶） |

---

## 三、证据

- RED：`r4/RED_run.log`（3 failed）
- GREEN：`r4/GREEN_run.log`（3 passed）
- module12 全量：`r4/module12_vitest.log`（15 files / 212 tests passed）
- tsc：`r4/tsc_module12.log`（exit=0）
- cherry：`r4/cherry_tests.log`（4 files / 45 tests passed）
