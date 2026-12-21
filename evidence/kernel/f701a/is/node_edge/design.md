# F701-a-IS · IS-3 节点/边（rails）增量设计（P0 v0）

> **性质**：`IS-P0` 设计产物；参考桩 = `modules/模块12_集群树可视化/src/__tests__/isNodeEdge.test.ts`（测试文件，**不进生产 import**）。
> **状态**：`未闭合`。产品态增量 `未证明`；结构分片（S2/S3）`未启动`。
> **依据**：`subs/F701-a-IS/spec.md §5.7`（结构变更分阶段）+ `§三 FC-IS-3.a–f`。

## 1. 只读基座事实（不得当已闭合）

| 事实 | 位置 | 对 IS-3 的意义 |
|---|---|---|
| `railGeometry` 按 `topologyKey`（`structuralKeyOf`）缓存 | `view/ClusterTreeCanvas.tsx`（`railGeometry` useMemo，依赖 `topologyKey`） | 几何只需在结构变更时重算；状态-only 只改属性 → 与 R5 一致 |
| `IsoNode` 用**值比较器** `isoNodePropsEqual` 且仅 N++ 开启时生效 | `view/ClusterTreeCanvas.tsx` | 值比较 ≠ 对象复用；R2/R9 仍须单独断言 |
| `reuseEqualClusterNodes` 已存在（等值节点复用） | `domain/structureState.ts` | 现成复用工具；但**未被全路径强制** |
| `iso/points` 按 `structuralKey+baseL` 缓存 | `view/ClusterTreeIso.tsx` | R4 的实现基础 |
| `CLUSTER_ISO_MAX_NODES=160`；`>160` → fallback（`windowLimit=24`） | `view/ClusterTreeArchive.tsx` | 大 N 路径由 IS-6 记录；IS-3 不改变 fallback 语义 |

> 以上为**读代码所得事实**，不是运行期测量；不得据此写「增量已生效」。

## 2. 增量口径（S1 = P1 最小形态）

| 项 | 口径 |
|---|---|
| 节点对象 | 未变化节点**保持旧对象引用**；仅脏节点新建（等价 `reuseEqualClusterNodes`，但需在**所有**入口强制） |
| 节点渲染 | `IsoNode` 渲染体计数 ≤ 脏节点 + 可见 chrome（选中/确认中/ghost） |
| 边几何 | `edgeGeomKeyOf` 不变 ⇒ `railGeometry` 引用不变、`d` 逐字不变 |
| 边状态 | 只改 `bucket/state/dim/fresh/flow`（`edgeStateKeyOf`）；**不得**改 `d`/`from`/`to` |
| 结构变更 | **仅当** `structuralKeyOf` 变化时 `layout/iso/points/edgeGeom/labelPlacement/camera bounds` 重算一次；状态-only **绝不**进入 |
| 结构增量（S2） | 仅当 SLO 不达标且 V4 批准；必须与全量 layout 结果**差分等价** |
| 换根 | 不复用旧树对象；先清边/标签/选中引用，再建新树 |
| 动画 | `flow/breath/growth` 走 rAF/CSS，**不进** React tree commit |

## 3. 可复算判据（N-1..N-6，对应 FC-IS-3.a–f）

| # | 判据 | 复算方式 | 反例（桩） |
|---|---|---|---|
| N-1 | 未变化节点对象复用数 = N − 脏节点数 | `count(next.nodes[id] === prev.nodes[id])` | `RF-N1`：全量新建节点对象 |
| N-2 | `railGeometry` 引用不变；`d` 逐字；状态-only `railRebuilds` 不增 | 引用 + 字符串 + 计数 | `RF-N2`：每次重拼 rails |
| N-3 | 状态-only 只改属性/bucket；`points/layout/iso` 引用不变 | 引用比较 | 同 `RF-N1/N2`（重建会连带） |
| N-4 | 结构变更只在 `structuralKey` 变化时发生；同键输入不得触发 layout | 双向断言（同键不增 / 变键必增） | 状态 tick 走结构提交 |
| N-5 | 节点渲染体计数 ≤ 脏节点 + chrome | 计数器 | 全量 render（=`RF-N1` 附带） |
| N-6 | 换根不复用旧树；新增/删除清理边与选中引用 | 复用数 = 0 + 边数对 | 换根复用旧节点 |

## 4. 与 R1–R10 的关系（防重复造判据）

- N-1/N-3/N-5 是 **R2/R4/R9 的对象/渲染视图**；N-2 是 **R5** 的实现侧；N-4 是 **结构门**（R1 的补强：R1 只说"键不变"，N-4 说"键不变时不许重算"）。
- **不新增**第五套口径；`isDelta.test.ts` 的 R 判据为准，N-1..N-6 只补"实现侧可观测"。

## 5. 未证明 / 当前不可判定

| 项 | 状态 | 说明 |
|---|---|---|
| 产品态节点/边增量 | `未证明` | P0 无产品码；现有 N++ 开关默认 OFF |
| 全路径强制对象复用 | `未证明` | `reuseEqualClusterNodes` 存在但不保证所有入口调用 |
| 结构分片（S2/S3） | `未启动` | 需 SLO 证据 + V4 |
| 渲染体计数（真实 Profiler） | `当前不可判定` | 需 IS-6 装置窗口 |
| 大 N（>160 fallback）行为 | `当前不可判定` | 需 IS-6 路径扫描 |

## 6. 交接（三段）

- **(1) 工程过程**：只读 Canvas/Iso/structureState 事实；把 FC-IS-3.a–f 改写为 N-1..N-6 + 反例；桩落 `isNodeEdge.test.ts`。
- **(2) 交接状态**：IS-3 = `未闭合`（P0 设计 + 桩）；产品实现待 V4/CP1b。
- **(3) 最终结果**：本文件 + 桩 + `runs/**`；未闭合项 = 全路径复用、真实渲染计数、结构分片、大 N。
