# F701-a-IS · IS-P1 视图层实测与判据登记（2026-11-15）

> **性质**：IS-3/4/5/7 的**实测记录 + 判据登记**（含 GN-004 复核后的处置）。
> **边界**：`r1r10_good.json` 是**真实插桩**（`IsoNodeImpl` 渲染体 / 缓存 miss / placement 求解 / 相机提交）在 **jsdom 单测**下的读数；**不是**浏览器 FPS/SLO 证据。无 live ⇒ 收益 `未证明`。

## 1. R1–R10 在真实实现上的实测（state-only：`child_a: running → succeeded`）

来源：`r1r10_good.json`（GREEN 跑写入）与 `r1r10_bad.json`（RED/旧路径对照）。

| # | 判据 | 实测值（GREEN） | 层级 | 状态 |
|---|---|---|---|---|
| R1 | `structuralKey` 不变 | `true` | view + domain | **已实测** |
| R2 | 新建节点对象 ≤ 脏+1 | — | host VM builder | `not-applicable-at-view-layer`（fixture 每次重建对象；domain `isDiff` 覆盖） |
| R3 | `layout` 引用不变 | — | 上游（Panel/调用方） | `not-applicable-at-view-layer`（Canvas 不重算 layout） |
| R4 | `iso`/`points` 引用不变 | `isoRefReused=true`、`pointsRefReused=true`、`rebuildDelta=0` | `ClusterTreeIso` 记忆化 | **已实测** |
| R5 | `railGeometry` 引用不变、`d` 逐字 | `railRebuildDelta=0`、`railTextEqual=true` | `ClusterTreeCanvas` | **已实测** |
| R6 | `labelPlacementKey` 不变 | `labelSolveDelta=0`、`labelReuseDelta=1`；且 `L-6` 证明**非空集合**复用（≤0 标签的空真已被排除） | `LabelLayer` | **已实测** |
| R7 | `cameraV` 不变、`fit=0`、`applyCamera=0` | `cameraApplyDelta=0`、`fitDelta=0` | `ClusterTreeCanvas` | **已实测** |
| R8 | commit touched ⊆ 脏 ∪ 祖先；DOM mutation 有界 | `changedNodeAttrs=1`；`domMutations=null` | jsdom 无 MutationObserver | **部分**：变更节点集已测；DOM mutation 计数 `未证明` |
| R9 | 渲染体 ≤ 脏 + chrome | `isoNodeRenderDelta=1`（脏 1） | `IsoNodeImpl` 插桩 | **已实测** |
| R10 | 无 terminal 参与 | — | 该路径无 terminal | `not-applicable-at-view-layer`（domain `R10` 覆盖；`R10:terminal-in-state-only` 有域层断言） |

> **不可写成**「增量已证明 / 收益已达标」：R8 的 DOM 上界与全链 render/commit/paint 分段仍缺；SLO 归 IS-6（未跑）。

## 2. 判据登记：RED（有区分力）vs GREEN-only（无反事实）

| 判据 | 文件 | RED 命中 | 说明 |
|---|---|---|---|
| RF-N1 节点复用/渲染体 | `isNodeEdgeIncremental` | ✅ | 旧路径全量重绘 ⇒ 断言失败 |
| RF-N2 rails 几何 | 同上 | ✅ | 旧路径每次重拼 |
| RF-N3 iso/points 缓存 | 同上 | ✅ | 旧路径每次重算（`ClusterTreeIso` 内计数） |
| RF-N4 结构门控 | 同上 | ✅（**归因限定**） | RED 失败来自同案「状态-only 不重建」子断言；**结构变更必重建**半段为 GREEN-only（见下） |
| RF-L1 placement 复用 | `isLabelCameraIncremental` | ✅ | 旧路径重解 |
| RF-L2 状态-only 相机不动 | 同上 | ⚪ **GREEN-only** | 旧路径 fit 由 deps 门控，BAD 下也不 refit ⇒ 无反事实；已登记，不作红证 |
| RF-L3 相机不变树 commit | 同上 | ✅ | 旧路径相机变化 → 全节点重绘 |
| RF-T1 只接受已确认 | `isTerminalPriority` | ✅ | 通道关闭 ⇒ 无终态 |
| RF-T2 终态先于重树 | 同上 | ✅ | 通道关闭 ⇒ 无标记 |
| RF-G0 master 开关锚点 | `isRegression` | ✅ | OFF 无 `data-is-incremental` |
| G1 OFF/ON parity | `isRegression` | ⚪ GREEN-only + 反事实自检 | 用「换状态后快照必须不同」证明比较非恒真；未做失败进程级 RED |

## 3. 探针与 OFF 旁路（GN-004 S-01 处置）

- 计数器**常开**（廉价自增）：原因 = RED 臂需要同一组观测面，否则「旧路径」无法量化；不影响渲染语义与 DOM。
- **OFF 逐字旧行为**：master OFF 时 `nplus` 仍等于 `__eureka_r13_nplus`（默认 false）；`data-is-*` **不产出**；`terminalFactOf` 立即返回 `undefined`；回归 parity（G1）成立。
- 残余：探针函数调用本身在 OFF 下仍执行（无 DOM/无状态写入）——登记为已知 INFO。

## 4. IS-5 边界（GN-004 S-05 处置后）

- 接受面**收紧为冻结规则**：`confirmed === true && integrity === 'verified' && source === 'kernel'`（缺一 fail-closed）；新增 `T-6` 断言 unverified / bridge_compat 被拒。
- 终态细分：`terminalState?: 'cancelled'|'failed'|'succeeded'`（缺省 `cancelled`），不再硬编码单一态。
- **仍未实现/未证明**：级联（TX `scope/cascade` 逐节点）未实现；祖先 stats（HUD）不在 Canvas；`terminalFacts` 无生产调用方（host 未接）⇒ **native 链路 `当前不可判定`**。

## 5. 仪器与证据

| 项 | 值 |
|---|---|
| 视图 case | `test_reports/f701a/is/model/runs/20261115_is_p1_view_r4/`（`run_id=20261115T101228Z_14028`，PASS，37.571s，峰值 ≤779.5MB） |
| 域 case（IS-1/2） | `.../runs/20261115_is_p1_domain_r2/`（`run_id=20261115T100028Z_10360`，PASS，25.075s） |
| 全量回归 | `.../runs/20261115_is_p1_regression_r5/`（12 分片全 PASS；47 files / 470 tests / 0 failed；56.07s；峰值 ≤940.9MB） |
| 类型 | module12 `tsc --noEmit` 经 Python→node `rc=0` |
| 独立复核 | `../gn004/gn004_is_p1_view_review.md`；结论 `警示放行`；HARD 0 / SOFT 8 / INFO 6 |

> 证据目录只追加；`debug_*` 为调试跑，不是证据（见 `../model/runs/DEBUG_NOTES.md`）。
