# R15.5e · F3（module12 label/canvas）修复轮报告

> 角色：**R15.5e F3 修复中层**（group lead）。**不自闭合**；最终验收归上级 / 人类。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`；先布探针后判定；红归因锚三件套；探测候选不写成结论。
> 上游：`test_reports/r15_5d/R15_5D_REPORT.md`（F2 后 `D_DOM p50` 199.7）、`test_reports/r15_5c/R15_5C_REPORT.md`（承重 `ClusterTreeTrigger.tsx:1520/1590-1596`）。
> 组级契约：`test_reports/r15_5e/CONTRACT.md`。**R16 未启动**；未碰 E4b / IS / 共享面；未写 `current-note.md`。

---

## 0. 结论先行

1. **F3 未实施，停手上报**。两条独立理由：
   - **① 写面缺口（硬闸门）**：F3 的真实承重文件 `modules/模块12_集群树可视化/src/view/LabelLayer.tsx`、`src/view/ClusterTreeCanvas.tsx` **不在** R15 Q-2 逐文件清单（`topology.md §4.1`）。清单内（`ClusterTreePanel.tsx` / `ClusterTreeCardModel.ts`）逐条评估**无等价降本**。⇒ `GATE_REQUIRED`，按 `checklist.md §九-6 / G-09` 不写。
   - **② 修复前提未证**：本轮 6/6 有效样本的 label 布局（`label_end→label_layout` **88.4–168.3ms**）**全部落在 `D_commit` 窗口内**（早于 `commit`）；`D_DOM` 是 commit **之后**的同任务剩余段。因此「label/canvas 降本 ⇒ `D_DOM` 下降」**当前不可判定**；R15.5c 的「每帧 2–4 commit」在本轮无证据（10/10 timeline 无 `commit1..4`；`seq_env=no_process_env`）。
2. **干净红测已完成**：A_clean（fresh provision、sessions=0、仪器 F02R9B=0）**n=6 valid / 10 attempted**；`D_DOM p50 **165.65**`（p95 227.22）、`D_commit p50 134.0`、`D_total p50 422.65`、`post_idle=null`（`f02r9b_instrument_off`，未伪造 0）。判据 `D_DOM p50 > 100` **成立**。
3. **独立复核（GN-004）**：`CAUTION`，**无 HARD_BLOCK**；确认 gate 判定正确、未发现清单内遗漏；三项送达人类（dist 事实更正、判据口径冲突、D-T4 宿主/实例差）。
4. **R16 不启动**；不叠加 F1/F4。

---

## 1. 写面与环境（s0401 判定）

| 项 | 结果 |
|---|---|
| 本轮产品代码写入 | **0**（module12 src/dist、cherry、主进程均未改；mtime/复核确认） |
| `public/` | **0** |
| 共享核/桥 8770 / 23336 / 23333 / 4096 | 只读 attach；owner 前后逐字一致（28480 / 9712 / 19856 / —） |
| 实例 | dev-65（vite 5239 / cdp 9398 / api 23398；专属桥 8775 / 隔离核 23335）；已 cleanup，五口 free |
| 证据根 | `test_reports/r15_5e/**` |
| 模型 | `deepseek:deepseek-flash`（v47） |
| 唯一测试入口 | `test_reports/_harness/test_entry_adapter.py`（`run_r155c.py` 内嵌调用） |

> **写面缺口明细**：Q-2 清单 = `domain/{clusterTree,forest,identity,state,turnArchive}`、`view/{usageInstances,usageView,ClusterTreeNode,ClusterTreeCardModel,ClusterTreePanel,intentGhosts,NodeActionPanel}` + 6 个指定测试。`LabelLayer.tsx` / `ClusterTreeCanvas.tsx` / `structureState.ts` / `labelSolver.ts` / `clusterIsoGeometry.ts` 均**未列名**。

---

## 2. 干净红测（A_clean，pre-F3）

| 项 | 值 |
|---|---|
| valid / attempted | **6 / 10**（c01,c03,c04,c05,c07,c09） |
| `D_DOM` 逐值 | 190.4 / 169.2 / 162.1 / 239.5 / 137.7 / 130.1 |
| **`D_DOM` p50 / p95** | **165.65** / 227.22（min 130.1 / max 239.5） |
| `D_commit` p50 / p95 | 134.0 / 189.97 |
| `D_total` p50 / p95 | 422.65 / 617.48 |
| `post_idle` | n=0，null（`f02r9b_instrument_off`） |
| 判据 §4 | `D_DOM p50 > 100` → **成立** |
| 无效案 | c02/c08 `UNDECIDABLE(ui_anchor_zero_no_render_defect_claim)`；c06/c10 `BLOCKED(resource_avail_low)`（avail_min 5992.7 / 6086.7） |
| 器械自检 | **6/6**（DOM 命中 1；needle_found 2；端口 owner ∈ 自起树；raw 279k–866k + 五分量齐；`stages_n=0` = clean 臂设计缺失，按 README §5 以五分量齐替代） |
| 资源 | preflight#1 avail 7467MB（target 8192 未达 / hard 6144 通过）；preflight#2 6610MB；valid `avail_mb_min` 6245.6–7072.5；本进程 RSS 峰值 47.2MB |
| 墙 | 单案最大 76.2s；批最大 213.1s；无同号 retry；`NO_WALL_VIOLATION` |
| 清场 | verdict **PASS**；五口 free；共享面 owner 不变；`residue=[]` |

**逐批**：c01–c03 2/3；c04–c06 2/3；c07–c08 1/2；c09–c10 1/2。实例 A 跑 6 例后 stop+restart（防渲染退化假绿），实例 B 跑 4 例；同一 arm，未重新 provision。

**红基线限定（GN-004）**：实例 A（c01/c03/c04/c05）p50 **179.8** vs 实例 B（c07/c09）p50 **133.9**，**零代码改动差 45.9ms** ⇒ D-T4 宿主/实例差；2/10 资源 BLOCKED；窗内有他支线活动。故 `165.65` 不应被当作「稳定的产品电平」，只能用「>100」这一定性结论。

---

## 3. F3 静态成本定位（D1，只读）

| 项 | 结论 | 证据 |
|---|---|---|
| `label_layout` 本体 | **DOM measure**（容器 rect + `querySelectorAll('[data-label]')` + 每 label rect + 写 `data-follow-error`） | `LabelLayer.tsx:816-830` |
| 标签求解本体 | O(members×8 anchors)，**实测 1.2–2.1ms**（便宜） | `LabelLayer.tsx:265-397`；本轮 6/6 复算 |
| `canvas_layout` | `clientWidth/Height` + `setEffectiveSafeRight` + `applyCamera`；本体 0.0–0.4ms | `ClusterTreeCanvas.tsx:800-809` |
| **每 commit 无条件 fitCamera** | nplus=OFF 时 `useLayoutEffect` 直接 `fitCamera()` → `setCamera(新对象)` → 多一次渲染 | `ClusterTreeCanvas.tsx:800-809`（`:802-804`） |
| LabelLayer measure 二次触发 | measure deps 含 `camera` 对象 → camera 身份变化再 measure | `LabelLayer.tsx:830` |
| Panel comparator | nplus=OFF 时恒 false ⇒ Panel 必重渲染 | `ClusterTreePanel.tsx:425-427` |
| 清单内等价降本 | Panel 稳定化 / `onCloseConfirm` useCallback / CardModel 缓存：**收益≈0**（子组件未 memo，`vm`/`layout` 每 tick 换引用） | D1 §C；GN-004 复核 |
| **写面判定** | **`GATE_REQUIRED`** | `topology.md §4.1` |

**对 D1 的两处更正**（GN-004 + 本轮复核）：

- **dist 事实**：dev 渲染层 alias = `modules/模块12_集群树可视化/src/index.ts`（`cherry-studio-v1.9/electron.vite.config.ts:157`），**不是** dist。但 `src/domain/clusterIsoLayout.ts:3` **反向 import `../../dist/index.js`**（`layoutClusterIso` 实现）⇒ dist 确实在布局路径上；**重建 dist 不是纯同步动作**，须评估布局实现漂移。
- **多 commit 前提**：D1 引 R15.5c `p2c01` 的 4 次 commit；本轮 10/10 timeline 无 `commit1..4`（`seq_env=no_process_env`），故「F3 可影响 `D_DOM`」**无本轮证据**。

---

## 4. 红先证 / 绿测 / 回归

| 项 | 状态 |
|---|---|
| 红先证（现状 `D_DOM p50>100`） | **成立**（165.65，n=6，器械 6/6） |
| F3 实施 | **未进行**（写面 gate） |
| 绿测（`D_DOM p50≤100`） | **未进行** |
| 回归（module12 domain/canvas/hook/ClusterTreeTrigger + typecheck） | **未进行**（无改动） |
| 独立复核 | **已完成**（GN-004 `CAUTION`，无 HARD_BLOCK） |

> 未运行回归的理由：本轮未改任何产品代码/测试文件，运行回归不产生新的判据信息；pre-existing `ClusterTreeNode.tsx:41 TS6133` 仍会使 `typecheck:web` RC=2（非本轮引入）。

---

## 5. 独立复核（GN-004）

`test_reports/r15_5e/review/gn004.md`

- 结论等级：**`CAUTION`（警示放行）**；**无 HARD_BLOCK**；未触发 SOFT_BLOCK 三型。
- 确认：红基线数值可复算（p50/p95/D_commit/D_total/identity）；D-T1/D-T2 未触发；`GATE_REQUIRED` 正确；IN_SURFACE 候选排除合理且未见遗漏。
- 送达人类三项：
  1. **dist 事实更正**（alias→src；`clusterIsoLayout.ts:3` 反向取 dist；重建 dist 非纯同步）；
  2. **判据口径冲突**：绿目标 ≤100 恰落在 harness clean band（36–100）之外/“污染带”语义冲突，须绿测前冻结解法 + 增设第二证据源；
  3. **D-T4**：实例 A p50 179.8 vs B 133.9（零代码改动差 45.9ms）；2/10 资源 BLOCKED；窗内有并发活动。
- 另：D1「每帧 2–4 次 commit」在本轮**无证据**；`f40 c06` 的 `wall_violation:true` 系 resource 触发被写成 wall（器械/报告语义瑕疵，非产品）。

---

## 6. 是否可进 R16

**否。** 依据：
- F3 未实施（写面 gate），无绿测；`D_DOM p50` 仍 165.65 > 100。
- R16 门槛本身要求「修复/红绿完成（或人类明确接受当前产品态）」+ n≥21 分臂 + `post_idle p95≤100` + 每臂 ≤6 例/实例 + seq/attr 分落盘 —— 均未满足。

---

## 7. 建议（呈人类裁决）

| 选项 | 内容 | 评价 |
|---|---|---|
| **A（推荐）先补探针** | 只加/启用 per-commit 计数与 commit 后分段探针（不改行为；若需改 `structureState.ts` 则同属未授权文件，须一并授权），确认 `D_DOM` 的 190ms 归属后再决定是否做 F3 | 避免把预算投到不作用于 `D_DOM` 的杠杆 |
| **B 授 F3 写面** | 授 `LabelLayer.tsx` / `ClusterTreeCanvas.tsx`（+ 新测试文件）单次区段令牌，按 P1 最小补丁实施（稳定 camera、OFF fit 门控、measure 去对象身份） | 预期降 `D_commit` 与单次渲染成本；对 `D_DOM` 仍可能 NOT_GREEN |
| **C 重定策略** | 评估 F1（nplus 默认值）或 commit 后路径（passive effects / 其他订阅者）作为下一杠杆 | 需产品默认值决策 / 另立探针轮 |
| **D 接受现状** | 明确接受 `D_DOM > 100` 的当前产品态，停止追 ≤100 | 需人类价值裁决 |

**不建议**：在未补探针前直接实施 F3；叠加 F1/F4；启动 R16。

---

## 8. 残余（显式）

| # | 项 | 性质 |
|---|---|---|
| R15.5e-1 | F3 承重文件不在 Q-2 清单 | **闸门**（需人类授写面） |
| R15.5e-2 | F3 对 `D_DOM` 的作用未证 | label/canvas 成本落在 `D_commit`；需 per-commit/分段探针 |
| R15.5e-3 | 判据口径冲突（≤100 vs clean band 36–100） | 绿测前须冻结解法 + 第二证据源 |
| R15.5e-4 | D-T4 实例/宿主差 45.9ms | 后续需同实例 A/B 或逐样本配对 |
| R15.5e-5 | dist 重建非纯同步（`clusterIsoLayout.ts:3`） | 重建前须评估布局漂移 |
| R15.5e-6 | `ClusterTreeNode.tsx:41 TS6133` | pre-existing；非本轮引入 |
| R15.5e-7 | f40 c06 `wall_violation` 语义瑕疵 | 器械/报告；不判产品 |
| R15.5e-8 | `_harness/README.md` 仍为 R15.5c 文案 | D-T5 文档 stale；不影响本轮证据 |
| R15.5e-9 | c02/c08 `dom_hits=0` | 与 R15.5c c05 / R15.5d c06 同形；UNDECIDABLE，不判渲染缺陷 |

---

## 9. 证据索引

| 内容 | 路径 |
|---|---|
| 组级契约 | `test_reports/r15_5e/CONTRACT.md` |
| 红测汇总 | `test_reports/r15_5e/red/summary.{json,md}` |
| 红测机器证据 | `test_reports/r15_5e/arms/clean/{aggregate,preflight,cleanup,provision}.json`、`cases/cNN/**`、`f40/cNN/**` |
| F3 静态分析 | `test_reports/r15_5e/analysis/f3_cost.md` |
| 独立复核 | `test_reports/r15_5e/review/gn004.md` |
| harness（r15_5e 路径副本） | `test_reports/r15_5e/_harness/**` |
| 红先证器械校验 | `test_reports/r15_5e/_harness/redfirst.json`（`--redfirst` 复跑） |
| 上游 | `test_reports/r15_5d/R15_5D_REPORT.md`、`test_reports/r15_5c/R15_5C_REPORT.md` |

---

## 10. 委派台账

| 节点 | 角色 | subagent_type | task_id | 状态 |
|---|---|---|---|---|
| M1 干净红测 | 叶 | `general` | `ses_e11265bf0ffej6pPQ4lnAZL09z` | 已完成（6 valid；cleanup PASS） |
| D1 F3 静态成本定位 | 叶 | `general` | `ses_e11264334ffeNxBw7nN5NI3DJb` | 已完成（只读；`GATE_REQUIRED`） |
| V1 独立观察 | 独立观察 | `GN-004` | `ses_e11145142ffevvvjcZW3QpWsq7` | 已完成（CAUTION，无 HARD_BLOCK） |
| R15.5e 中层 | 中层 | 主线程（非 subagent） | — | 停手汇报，不自闭合 |

> 拓扑复核：M1 ∥ D1（重装置 + 纯只读，互不争写面）；V1 在 M1 后（避免与延迟敏感测量争 CPU）。未建下级中层：本轮无跨支线组级共享契约。
