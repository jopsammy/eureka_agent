# F701-a-IS · IS-2 增量 VM 设计（P0 v0）

> **性质**：`IS-P0` 设计产物。**不是产品码**；参考桩 = `modules/模块12_集群树可视化/src/__tests__/isDelta.test.ts`（测试文件，**不进生产 import**）。
> **依据**：`subs/F701-a-IS/spec.md §五`（流水线/`IsDelta`/脏集合/批处理/预算/最小终态/R1–R10）。
> **状态**：`未闭合` —— 设计 + 桩级判据；产品态 `未证明`；N/SLO `当前不可判定`（V4 未冻结）。

## 0. 边界

| 项 | 内容 |
|---|---|
| 本文件产出 | 归一/分类/脏集合/批处理/预算/最小终态的**确定性规格** + R1–R10 **可复算判据** + 反例集 |
| 本文件不产出 | 产品实现（P1）、真实测量（P1/IS-6）、终止原生语义（TX/BP） |
| 反局部最优 | ① memo 不算增量（IS-AP1）；② 非终止状态更新也要过 R1–R10（IS-AP2）；③ 不得把成本搬去 commit/paint（L-1：必须全链分段） |

## 1. 流水线（顺序固定）

```text
normalize(event) → IsDelta[]            // 纯归一；未知字段拒绝，不猜
  → classify(delta) → DirtyPatch        // 确定性分类（表 2）
  → dirtySet.add(delta)                 // 去重 + stale seq 丢弃 + 终止覆盖 state
  → batch()                             // 同 tick 合并；终止 P0 立即 flush；不跨可见步
  → flush(priority)                     // P0→P1→P2→P3
  → apply(delta)                        // 对象级更新；未变化对象复用引用
  → derive()                            // stats / edge state / label state / anim 受影响集
  → commit(budget)                      // 按预算分片；记录 touched + 计数
  → verify()                            // 开发/测试：R1–R10 断言；生产采样
```

## 2. `IsDelta` 与分类（确定性，不得"猜"）

```ts
type IsDeltaKind =
  | 'structural' | 'state' | 'display' | 'terminal'
  | 'selection'  | 'camera'| 'stats'  | 'animation'

interface IsDelta {
  kind: IsDeltaKind
  nodeId?: string
  edgeId?: string
  fieldMask: string[]      // 例：['state'] / ['parentId','depth']
  sourceSeq: number        // 单调；stale 丢弃
  confirmed?: boolean      // terminal 必须 true
}
```

| 字段（`fieldMask`） | 分类 | 附带脏面（必须同时标脏） |
|---|---|---|
| `rootId` / `order` / `parentId` / `children` / `depth` | `structural` | layout、iso、points、edgeGeom、labelPlacement（成员/几何）、camera bounds |
| `state` / `terminated` / `arbitration` / `activity` / `incarnation` | `state` | 该节点、其入边 `edgeState`、其 label `labelState`、`stats` |
| `displayName` / `role` | `display` | 该 label 文本（`labelPlacementKey.names` + `labelStateKey.displayName`）、详情卡 |
| `confirmed terminal` | `terminal` | `terminal` + `state` + `stats` + `labels` + `edges` + `animation`（**P0 通道**） |
| `selected` / `hover` | `selection` | 受影响节点/标签/边的**props**（非 placement） |
| `fit` / `focus` / `pan` / `zoom` / `resize` / 结构 bounds | `camera` | world transform + label 屏幕坐标（**不重算 layout/iso/points**） |
| 桶计数变化 | `stats` | HUD 文本 |
| `flow` / `breath` / `growth` / `reduced` | `animation` | 该 edge/node 的 rAF/CSS（**不进 VM**） |

**拒绝规则**：`fieldMask` 出现表外字段 → `classify` 返回 `reject`（不猜、不落 `state`）；`terminal` 且 `confirmed!==true` → `reject`（乐观终止禁止）。

## 3. 脏集合

```ts
interface IsDirtySet {
  structural: Set<string>
  state: Map<string, Set<string>>
  display: Set<string>
  edges: Set<string>
  labels: Set<string>
  terminal: Map<string, { terminalId: string; confirmed: true }>
  selection: boolean
  camera: Set<'bounds' | 'fit' | 'user' | 'resize'>
  stats: boolean
  animation: Set<string>
}
```

**stale 规则**：每个 `(kind,nodeId)` 记 `lastSeq`；`delta.sourceSeq <= lastSeq` → 丢弃（**不**触发 flush）；`terminal` 例外：同 `terminalId` 幂等丢弃，新 `terminalId` 覆盖。
**终止覆盖**：同 tick 内先 `state` 后 `terminal` → 终止胜出（`state` 脏集合保留 `['state','terminated']`，不重复提交）。

## 4. 批处理（语义不得改变）

| 规则 | 内容 | 可复算 |
|---|---|---|
| B-1 同 tick 合并 | 同一 microtask/rAF 窗口内的非终止 delta 合并为**一次** flush | flush 计数 = 1，`kinds` 含全部输入 |
| B-2 终止不等待 | `terminal` delta **立即** `priorityFlush(P0)` | P0 flush 在该 delta 之后**下一个** flush 之前完成 |
| B-3 不跨可见步 | 终止 flush 与后续结构重树 flush **必须分开** | flushes = [P0, …, P3]，顺序可断言 |
| B-4 结果等价 | 批处理只改**提交次数**，不改最终状态 | `applySequential(deltas)` 与 `applyBatched(deltas)` 的最终 VM 逐字段相等 |

> **B-4 是最容易被忽略的判据**：合并若改变了最终状态（例如丢了后到的 `state`），即为缺陷，**不得**以"少提交一次"辩解。

## 5. 提交预算（候选；V4 前只作设计输入）

| 通道 | 内容 | 候选预算 | 超预算动作 |
|---|---|---|---|
| **P0 终止** | 目标节点 state/terminated + 终止徽标（最小 overlay）+ 祖先 stats + 入边 + 目标 label bucket | 单次 commit ≤16ms；目标 DOM flip 立即 | 不拆分目标；其余降 P2 |
| **P1 可见状态/选中/hover** | 视口内节点 + 标签 + 边 | ≤8ms（p95） | 按可见集分片（每片 ≤64 节点） |
| **P2 其它状态** | 视口外/非选中 | ≤16ms | 队列延后；**不得丢更新** |
| **P3 结构重树** | layout/iso/points/边几何/标签成员/相机 bounds | ≤16ms 目标 | 按受影响子树分片；下一帧继续 |

- **不丢更新**：超预算只延后，不合并跨步、不跳过（`pendingQueue` 计数可观测，测试期 `data-is-pending`）。
- **预算不得自证**：阈值候选，V4 冻结后写指纹；执行中调参凑绿 = `IS-AP6`。

## 6. 最小终态优先通道（P0 算法）

```text
onTerminalConfirmed(view):                      // 只接受 status=confirmed && integrity=verified && source=kernel
  1. terminalStore.apply(view)                  // 幂等（terminalId）
  2. dirty.terminal.set(nodeId, view)
  3. dirty.state.set(nodeId, ['state','terminated'])
  4. dirty.stats = true
  5. priorityFlush(P0):
       target node state/terminated + 终止徽标（最小 overlay）
       ancestors stats 文本（只改计数）
       target 入边 bucket/state
       target label state bucket（不重解 placement）
  6. scheduleStructuralRetree(nodeId)           // 下一帧 / idle；可拆分
  7. assert t_terminal_commit < t_retree_commit
            t_target_dom_flip  < t_layout_commit
```

**级联**：按 TX `scope/cascade` 逐节点产生 delta；顺序 = 目标 → 祖先 stats → 后代（深度/可见性）；**每个节点先最小反馈**，再统一结构重树。
**禁止**：乐观终止（未 confirmed 写 `terminated/state`）；用 `preTerminationOverlay` entry 充当最小终态；为"先反馈"跳过 stats/边/label 的**最小**更新。
**P0 基线限制**：BP `TerminalView` 未到 → 顺序断言只做**合成 marks**（`isTerminalFirst.test.ts`）；native 段 `当前不可判定`。

## 7. 状态-only 判据 R1–R10（可复算）

> 触发条件：**一次非终止的状态更新**（例：`a: running → succeeded`）。终止路径另见 IS-5。
> 判定：R1–R10 **全部**满足才算"增量"；任一不满足 ⇒ 该次更新不是增量，`FC-IS-2` = `FAIL`。**memo 命中不构成任何一条的替代**。

| # | 判据 | 复算方式（桩内实现） | 反例（必须 RED） |
|---|---|---|---|
| **R1** | `structuralKeyOf(prev) === structuralKeyOf(next)` | 键字符串逐字比较（K-1） | 把 `state` 混入结构键 → 状态变化键不等（`RF-R1`，由 `isObjectModel` M-2 覆盖，模式恒定） |
| **R2** | 新建节点对象数 ≤ 脏节点数 + 1 | `count(nodes[id] !== prev.nodes[id])` | 全量重建（每个节点新对象）→ 计数 = N |
| **R3** | `layout` 引用不变 | `prev.layout === next.layout` | 状态 tick 重算 layout |
| **R4** | `iso` 与 `points` 引用不变 | `prev.iso === next.iso && prev.points === next.points` | 状态 tick 重建 points Map |
| **R5** | `railGeometry` 引用不变；`d` 逐字一致 | 引用比较 + 逐 rail `d` 字符串比较 | 状态 tick 重建 rails / 重新拼 `d` |
| **R6** | `labelPlacementKey` 不变；未受影响 label props 相等 | 键比较 + per-label `labelStateKey`/值比较 | placement 键含 state → 全量重解 |
| **R7** | `cameraV` 不变；`fitCalls === 0`；`applyCameraCalls === 0` | 计数器 | 状态 tick 后 fit / 相机版本递增 |
| **R8** | commit 触及节点 ⊆ 脏节点 ∪ 祖先（仅 stats）；DOM mutation 有上界 | `touchedNodes` 集合 + `domMutations ≤ 6`（单节点状态：node attrs + rail attrs + stats 文本） | 全量渲染 → touched = N、mutation 数线性增长 |
| **R9** | `IsoNode` 渲染体计数 ≤ 脏节点数 + 可见 chrome | 计数器 | 全量 render（=N） |
| **R10** | 本次更新无 `terminal` 参与 | dirty 记录中无 `terminal` | 把状态更新走终止通道（甚至写 `terminated`）→ 语义污染 |

**非终止强制**：`FC-IS-2.f` 用本表跑 `running → succeeded`（**不得**只跑终止）。`isDelta.test.ts` 的 `M-14` 明确用非终止路径复跑 R1–R10。

## 8. 反例清单（桩实现，`IS_IMPL=bad`）

| 反例 id | 注入 | 应红判据 |
|---|---|---|
| `RF-R2` | 每个节点重建新对象 | R2 |
| `RF-R3` | 每次 `layout = {...layout}` | R3 |
| `RF-R4` | 每次 `points = new Map(...)` | R4 |
| `RF-R5` | 每次重建 rails（新对象 + 重拼 `d`） | R5 |
| `RF-R6` | placement 键/对象每次重建 | R6 |
| `RF-R7` | 每次 `fit()` + `cameraV+1` | R7 |
| `RF-B3` | 终止与结构重树合并为一个 flush | B-3 |

> 六类（R2–R7）+ 批处理（B-3）必须在 RED 跑中**全部命中**，否则判据恒真（`D-T1`），桩作废。**实际结果**（权威证据）= `test_reports/f701a/is/model/runs/20261115_is_p0_stub_r3/summary_is_p0.json`（`run_id=20261115T075127Z_12452`）；`runs/.../debug_*` 为**调试跑、非证据**。

**R8/R9 的器械边界（重要）**：桩内 `domMutations` / `isoNodeRenders` / `chromeRenders` 是**参考实现自报常量**，不是 DOM/渲染观测 ⇒ R8/R9 在桩层面只能证明"判据形式可复算"，**不能**证明真实 DOM/渲染受控；真实观测归 IS-P1/IS-6。不得用桩绿替代真实 DOM 上界。

## 9. 未证明 / 当前不可判定

| 项 | 状态 | 原因 |
|---|---|---|
| 产品态 R1–R10 | `未证明` | P0 无产品码 |
| R8/R9（真实 DOM/渲染上界） | `未证明（器械缺失）` | 桩内为自报常量，无 MutationObserver/Profiler 观测面 |
| 预算数值（16/8ms） | `当前不可判定` | V4 未冻结；P0 不测 |
| 批处理在真实事件流下的等价性 | `未证明` | 需 IS-P1 接真实事件源 |
| 终止顺序（native） | `当前不可判定` | BP `TerminalView` 未到 |
| 全链分段（render/commit/paint） | `未证明` | P0 无测量（L-1 要求在 IS-6 报全链，不得只报单段） |

## 10. 交接（三段）

- **(1) 工程过程**：按 `spec §五` 落流水线/分类/脏集合/批处理/预算/最小终态；把 R1–R10 逐条改写为"可复算方式 + 反例"；与现有 `structureState`/`r13PanelMemo`/Canvas 缓存事实对照（只读）。
- **(2) 交接状态**：IS-2 = `未闭合`（P0 设计 + 桩）；产品实现待 V4/CP1b。
- **(3) 最终结果**：本文件 + `isDelta.test.ts` 桩 + `runs/**` 证据；未闭合项 = 产品实现、真实事件流批处理、预算实测、终止 native。
