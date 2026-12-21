# F701-a-IS · IS-4 标签/相机独立层设计（P0 v0）

> **性质**：`IS-P0` 设计产物；参考桩 = `modules/模块12_集群树可视化/src/__tests__/isLabelCamera.test.ts`（测试文件，**不进生产 import**）。
> **状态**：`未闭合`。标签 placement 的**真实重解次数**与相机真实时序 `当前不可判定`（需 IS-6/IS-7 装置）。
> **依据**：`subs/F701-a-IS/spec.md §5.8/§5.9` + `§三 FC-IS-4.a–f`。

## 1. 只读基座事实

| 事实 | 位置 | 对 IS-4 的意义 |
|---|---|---|
| label solver 中位 ≈1.4ms；`render_end→commit` p50 121.1ms 中 label layout 100.8ms（R13.5c） | `test_reports/f34/r13_5c/**`（只读引用） | 标签是**一个层**；placement 重解必须有计数，不能只报总时间 |
| `LabelLayer` 有 placement 记忆化与 per-label memo | `view/LabelLayer.tsx` | 现成基座；缺的是**键成分纪律**与**计数** |
| `applyCamera` 在 Camera 区段按值 setState；相机变更不触发节点子树 | `view/ClusterTreeCanvas.tsx` | R7/FC-IS-4.e 的基础 |
| `data-camera-k/tx/ty/focus` 已存在 | `view/ClusterTreeCanvas.tsx` | 相机可观测锚点（回归用） |
| `prefersReducedMotion` 门控动画 | `view/ClusterTreeCanvas.tsx` | reduced-motion 回归（IS-7.e） |

## 2. 设计口径

### 2.1 placement / state 分离（硬）

- **placement 键**（K-7）成分：结构键 + 相机(`k,tx,ty`) + viewport(`w,h,dpr,safeRight`) + 预算成员 + 强制成员 + 选中/hover + 名称 + points 几何 + overlay（预终止/已确认终态）+ labelCap。
- **placement 键禁止**包含：`node.state`、`terminated`、动画相位。
- **state 键**（K-8）：bucket + displayName + selected/hover/hidden。只走 per-label props。
- **成员变更**（异常态导致预算入/出）：只对新入/退出成员求解，**不得**全量重解未变化成员。

### 2.2 相机门控（硬）

| 触发 | 允许 | 禁止 |
|---|---|---|
| 首次挂载 | `fitCamera` | — |
| `structuralKey` 的 bounds 变化 | `fitCamera` | — |
| 显式 fit / resize / 聚焦选中（用户动作） | `fitCamera` / `applyCamera` | — |
| 状态 tick / 终止 / 流式文本 | 无 | 任何 `fitCamera`；`cameraV` 递增 |
| 相机变更 | world transform + label 屏幕坐标同帧更新 | 节点子树 re-render；重算 `layout/iso/points` |

- `cameraV` 递增条件：`id` 变化 或 `k/tx/ty` 变化超过 `1e-6`（同值不递增）。
- **禁止**把 `cameraV` 当作"每次渲染都变"的哨兵；它是提交门，不是渲染计数。

### 2.3 per-label bail

- 比较顺序：`labelStateKey`（便宜）→ 值比较（安全网，等价 `r13LabelItemPropsEqual` 口径）→ bail。
- 计数：`labelBails`（未变而 bail 的次数）/ `placementResolves`（placement 重解次数）。两者都必须可观测（测试期计数，生产关闭）。

## 3. 可复算判据（L-1..L-6，对应 FC-IS-4.a–f）

| # | 判据 | 复算方式 | 反例（桩） |
|---|---|---|---|
| L-1 | placement 键**不含** `node.state` | 键成分静态断言 + 状态变异后键相等 | `RF-L1`：键混入 bucket |
| L-2 | 状态-only：`placementResolves` 增量 = 0；`placement` 引用不变 | 计数 + 引用 | 同 `RF-L1` |
| L-3 | 状态-only：`fitCalls` 增量 = 0；`applyCameraCalls` = 0；`cameraV` 不变 | 计数 | `RF-L2`：状态 tick 触发 fit |
| L-4 | `cameraV` 只在 transform 实际变化时递增；同值 apply 不递增 | 计数 | `RF-L2` |
| L-5 | 相机变更：节点子树渲染体 = 0；placement 重解 = 1（可计数） | 计数 | 相机变更重建节点 |
| L-6 | `labelStateKey` 变化但 placement 不变；同 bucket 变化 bail 计数 +1 | 键比较 + 计数 | 状态变化导致 placement 重解 |
| 附 | 预算/强制成员不丢：槽位数 = 成员数；`forced` 进入键 | 结构断言 | 成员被静默丢弃 |

## 4. 与现有 `stateKeyOf` 的关系

`stateKeyOf`（VM 级）不是 label 键；`labelStateKeyOf`（节点级）与之**同源不同粒度**。禁止用 VM `stateKeyOf` 替代 per-label bail（否则任一节点变化 → 全量 label 重渲染）。

## 5. 未证明 / 当前不可判定

| 项 | 状态 | 说明 |
|---|---|---|
| 产品态 placement 重解 = 0（状态-only） | `未证明` | P0 无产品码；`LabelLayer` 未加计数 |
| 真实相机时序（同帧 transform + 投影） | `当前不可判定` | 需 renderer 探针 / CDP |
| 全量 label 重解的真实次数 | `当前不可判定` | 需 IS-6 探针（`labelSolveCount`） |
| 预算/leader/`data-follow-*` parity | `未证明` | 需 IS-7 回归基线 |
| reduced-motion | `未证明` | 桩未覆盖；IS-7 负责 |

## 6. 交接（三段）

- **(1) 工程过程**：只读 `LabelLayer`/`ClusterTreeCanvas`/`labelSolver`；把 FC-IS-4.a–f 改写为 L-1..L-6 + 反例；桩落 `isLabelCamera.test.ts`。
- **(2) 交接状态**：IS-4 = `未闭合`（P0 设计 + 桩）。
- **(3) 最终结果**：本文件 + 桩 + `runs/**`；未闭合项 = 真实重解计数、相机真实时序、预算 parity、reduced-motion。
