# R15.5e · D1 · F3 静态成本定位（只读）

> 角色：**D1 叶**（只读静态成本定位）。未改任何产品代码 / dist / 测试 / public / 他支线目录；未启停 live/dev/测试进程。
> 纪律：G0（Zero/lelouch，叶）→ `popper-sword` → `popper-sword-coding`；先布探针后判定；红归因锚三件套；**探测候选不写成结论**。
> 唯一写入：本文件。
> 契约：`test_reports/r15_5e/CONTRACT.md` §3.1（写面缺口）。上游：`r15_5c/R15_5C_REPORT.md`、`r15_5d/R15_5D_REPORT.md`、`r15_5d/analysis/f2_fanout.md`。

## 证据等级（全文一致）

| 标签 | 含义 |
|---|---|
| **已读码** | 本轮直接读到 file:line，且该行就是证据本体 |
| **已读原始证据** | 读上游轮次 `r15_5c/arms/clean/cases/*/timeline.json` 的**逐样本 marks 原文**（非摘要、非二手结论）；**不是本轮实测** |
| **已读码推断** | 由已读码 + React 语义必然导出，但无本轮测量值 |
| **候选解释** | 可证伪假设，**不得当结论用**；附探针设计 |
| **当前不可判定** | 现有器械无法区分，登记不猜 |

---

## §0 结论摘要

1. **`label_layout` 不是标签求解成本**：求解 `solveRenderedLabels` 本体实测 **1.3–3.2ms**（`label_start→label_end`，27 样本）；`label_layout` 是 **DOM measure** effect，实测 **3.3–28.5ms**（`label_layout→canvas_layout`）。R15.5C 的「~105ms label 布局」= `label_start → label_layout` 跨段总量，**其主体位于 React commit 内**（无产品 mark），不是 label 计算。
2. **`canvas_layout` 本体接近零**（0.0–0.4ms 至 commit），但 OFF 路径**每次 commit 无条件 `fitCamera()`** → `setCamera(新对象)` → 同步再渲染一次 + `cameraApplies` 一次（已读码推断，可单测钉）。
3. **一个终态帧有多次整树管线**：`p2c01` 观测到 **4 次 commit**（+132.1 / +332.4 / +463.5 / +532.7），`paint` +935.7，`t_ui` +995.2。**首 commit 之后 3 次 commit 全部落在 `D_DOM` 内** ⇒ F3 若降「每次 commit 的管线成本」，**在原理上可以影响 D_DOM**（不只是 D_commit）。
4. **但 F3 的承重热点不在 Q-2 清单内**：`LabelLayer.tsx` / `ClusterTreeCanvas.tsx`（写面缺口，CONTRACT §3.1 已预判）。清单内（`ClusterTreePanel.tsx` / `ClusterTreeCardModel.ts`）**无等价降本**：唯一可做的是去掉漏网的内联回调（`Panel:341`），不足以关掉任何一次重渲染。
5. **写面判定 = `GATE_REQUIRED`**。建议最小缺口 = `LabelLayer.tsx` + `ClusterTreeCanvas.tsx` 两个文件（**不需要** `labelSolver.ts` / `clusterIsoGeometry.ts`，它们不在热路径）。
6. **风险提示（须由中层裁决）**：即便获批，可估算收益 ≈ **10–160ms/帧**（依赖 commit 次数 × 每次去掉的浪费），**不能保证** `D_DOM p50 ≤100`；真正的大杠杆是减少 commit 次数（F1/F2 面），不是单次成本。建议**先补一次 per-commit 计数探针**再决定是否投入 F3 实施。

---

## §A `label_layout` 与 `canvas_layout` 的同步成本落在哪

### A.1 `label_layout`（`LabelLayer.tsx:816-830`，已读码）

```ts
816  useLayoutEffect(() => {
817    r12Mark('label_layout')
820    const origin = overlay.getBoundingClientRect()
821    overlay.querySelectorAll<HTMLElement>('[data-label]').forEach((element) => {
822      const rect = element.getBoundingClientRect()
...
828      element.dataset.followError = ...
829    })
830  }, [followMeasureKey, camera, viewport])
```

- **成本类型 = DOM measure + dataset 写入**，复杂度 **O(渲染标签数)**；标签数硬帽 = 全屏 ≤8（`:709-712`）/ 非全屏 ≤4（`:722`），实测多数样本 `layout.label_count=1`。
- **附加隐性成本**：`getBoundingClientRect()` 是**强制同步布局**——它把本次 commit 的全部 DOM 变更一次性结算（这部分成本记在**它之前**的 wait 里，见 A.3）。
- **触发次数**：deps 含 `camera`（**对象身份**，`Canvas:1583` 每次渲染新建 `{k,tx,ty}`）+ `followMeasureKey`（OFF 路径 = `rendered` 数组，`:783`）⇒ **每次 LabelLayer 渲染都可能跑一遍**；配合 §B 的「每次 commit 渲染两次」⇒ **每 commit 2 次 measure**（已读码推断）。
- **求解本体**（不是 `label_layout`）：`solveRenderedLabels`（`:265-397`）复杂度 `O(members × 8 anchors × (N + L))`（`:334-336` 三次 `.some`）；`estWidth` 逐字符（`:122-126`）；实测 **1.3–3.2ms** ⇒ **不是热点**。
- **渲染期强制样式读取**（同源隐患）：`readOverlayRects`（`:228-241`）在 **useMemo 体内**（`:750` / `:768`）做 `document.querySelector` + `getComputedStyle` + `getBoundingClientRect`，即**渲染期**读样式。

### A.2 `canvas_layout`（`ClusterTreeCanvas.tsx:800-809`，已读码）

```ts
800  useLayoutEffect(() => {
801    r12Mark('canvas_layout')
802    if (!nplus) { fitCamera(); return }        // ← 默认（nplus OFF）每次 commit 都跑
806    if (fitSignatureRef.current === fitSignature) return
808    fitCamera()
809  }, [fitCamera, fitSignature, nplus])
```

- `fitCamera`（`:762-790`）：`clientWidth/clientHeight`（强制布局，`:768-769`）+ `setEffectiveSafeRight`（有 bail，`:773`）+ `applyCamera`（**OFF 分支无条件 `setCamera(next)`，`:663-667`**）。
- ⇒ **已读码推断**：默认档每个 commit 触发 **1 次同步再渲染**（layout effect 内 setState）+ `cameraApplies` 一次（`:1033-1039`）。nplus ON 由 `fitSignature` 门控（`:797-799`），**默认档没有这层门控**。

### A.3 「~105ms」的真实归属（**关键更正**，已读原始证据）

`r15_5c/arms/clean/cases/p2c01/timeline.json`（相对 `evt`，ms）：

| mark | t | 说明 |
|---|---:|---|
| `render_start` / `render_end` | +3.3 / +4.0 | 宿主 render 体 0.7ms |
| `panel_start` / `panel_end` | +4.0 / +4.0 | 0.0ms |
| `iso_start` / `iso_end` | +4.2 / +4.5 | 0.3ms |
| `canvas_start` / `canvas_end` | +6.3 / +6.5 | 0.2ms |
| `cube_start` / `cube_end` | +16.2 / +16.2 | 0.0ms |
| `label_start` / `label_end` | +19.1 / +21.2 | **2.1ms（求解本体）** |
| **`label_layout`** | **+126.3** | ← **`label_end→label_layout` = 105.1ms** |
| `canvas_layout` | +131.8 | `label_layout→canvas_layout` = **5.5ms（measure 实成本）** |
| `iso_layout` / `commit` | +131.9 / +132.2 | 0.1 / 0.4ms |

跨 27 样本（clean 臂全部 case）：`label_render` 1.3–3.2ms；**`label_end→label_layout` 85.8–187.7ms**；`label_layout→canvas_layout` 3.3–28.5ms。

- **已读码结论**：`r12Mark` 每 stage **只记首次**（`domain/r12Marks.ts:22-23`）⇒ 上表是**该样本首 commit**的分段。
- **已读码结论**：`label_end` 在 render 体末尾（`:939`），`label_layout` 在 layout effect 开头（`:817`）。二者之间只有：**render 收尾 + commit mutation（含 styled-components 插入）+ 子组件 layout effects**，**产品内无 mark**。
- ⇒ **结论**：R15.5C/5D 把该 105ms 称作「label 布局」是**口径偏差**；它是 **commit 段成本**，标签本身只占 2.1ms。**该 105ms 计入 `D_commit`（首个 commit），不计入 `D_DOM`**。
- **候选解释（未被证实）**：该段主体是 styled-components 6.1.19（`cherry package.json:420`）在 dev（非 speedy）下的 CSS 插入 / 样式失效重算，或 Canvas 子树 DOM mutation 体量。**无器械可分辨当前不可判定**（见 §F.3 探针）。

---

## §B nplus=OFF 时的重渲染 / 重布局次数（调用链）

**开关事实（已读码）**：`isIncrementalActive(nplus) = nplus || __eureka_is_incremental`（`domain/structureState.ts:168-170`）；产品默认两者皆 false ⇒ 走 **legacy 路径**。

**比较器事实（已读码）**：

| 组件 | 默认档行为 | 证据 |
|---|---|---|
| `ClusterTreePanel` | comparator **恒 false** ⇒ 每次父渲染都重渲染 | `view/ClusterTreePanel.tsx:425-427` |
| `ClusterTreeIso` | **非 memo**（普通组件） | `view/ClusterTreeIso.tsx:218` |
| `ClusterTreeCanvas` | `memo` **默认浅比较**；`vm`/`layout` 身份变化即破 | `view/ClusterTreeCanvas.tsx:580-602` |
| `IsoNodeNPlus` | comparator **恒 false** ⇒ 每节点每次重渲染 | `view/ClusterTreeCanvas.tsx:486-488` |
| `ClusterLabelLayer` | **非 memo** | `view/LabelLayer.tsx:593` |
| `ClusterTreePanelHost` / `ClusterTreePanelShell` / `ClusterTreeEntry` | **非 memo** | `cherry …/ClusterTreeTrigger.tsx:1136` / `:324` / `:839` |
| `layout` memo 键 | nplus OFF ⇒ `layoutMemoKey = vm`（每次状态 tick 换引用） | `cherry …/ClusterTreeTrigger.tsx:1591-1596` |

**单次终态帧的管线（已读码 + 已读码推断）**：

```
facts/stateTick（hook#1 Entry:845 / hook#2 PanelHost:1174）
 → Entry re-render（非 memo）
 → PanelHost re-render（非 memo，父→子级联）
 → ClusterTreePanelShell re-render
 → ClusterTreePanel re-render（comparator false）
 → ClusterTreeIso re-render（非 memo）
      · iso useMemo：OFF ⇒ 每次 layoutClusterIso 重算（Iso.tsx:261-266，bump isoRebuilds/pointsRebuilds）
      · points useMemo 重建 Map（Iso.tsx:291-298）
      · descendantCounts = null（nplus 才预计算，Iso.tsx:301-309）
 → ClusterTreeCanvas re-render（vm/layout 身份变 ⇒ memo 破）
      · branchOf / railGeometry 重算（Canvas:860+ / 1308-1340）
      · descendantCount(每节点) = countDescendants(vm,id) ⇒ O(N²)（Canvas:1547-1551）
      · useLayoutEffect(canvas_layout) ⇒ fitCamera ⇒ setCamera ⇒ **再一次 render**
 → ClusterLabelLayer re-render（非 memo）
      · memberIds useMemo（vm/points 变）⇒ 新数组
      · legacyRendered 重解（bump labelSolves，LabelLayer:740；deps 含 vm/points/memberIds）
      · readOverlayRects（渲染期 querySelector×4 + getComputedStyle×4 + rect×4）
 → useLayoutEffect(label_layout) 强制布局 + per-label rect × 2（两次 render 各一次）
```

**次数（已读原始证据，`p2c01`）**：commit 标记 4 次（+132.1 / +332.4 / +463.5 / +532.7），`paint` +935.7，`t_ui` +995.2。⇒ **每终态帧整树管线跑 2–4 次**（偶发更多由未打点的后段工作引起）。

- **已读码结论**：`iso`/`points` 的重算**是 O(N) 且本身很便宜**（`iso` render 体 0.1–0.4ms）；**重算不是成本主体**，成本在 commit 段与被放大的 DOM 变更量。
- **当前不可判定**：commit 2..4 各自的 commit 段成本与 label/canvas 占比（`r12Mark` 首点语义 + `f02Mark` 只在 PanelHost 且 deps `[vm, rootSessionId]`）——**需 per-commit 计数探针**（§F.3）。

---

## §C 能否在 Q-2 授权文件内完成等价降本（逐条判定）

Q-2 清单（`topology.md §4.1`）：`domain/{clusterTree,forest,identity,state,turnArchive}`、`view/{usageInstances,usageView,ClusterTreeNode,ClusterTreeCardModel,ClusterTreePanel,intentGhosts,NodeActionPanel}` + 6 个指定测试文件。

| 候选 | 可行？ | 理由（file:line） |
|---|---|---|
| `ClusterTreePanel.tsx` 内稳定化 `layout` / `treeVm` / 子组件 props | **部分可行但无效** | 子组件未 memo（Iso `:218`、LabelLayer `:593`），props 稳定不会跳过渲染；`treeVm` 已是 `vm` 的 memo 视图（`:199-203`）。**不能降低 commit 段成本**（本帧必须重渲染才能上屏终态）。 |
| `Panel:341` 内联 `onCloseConfirm={() => setConfirmId(null)}` 改 `useCallback` | **可行，收益≈0** | 它确实每次换身份并**打破 Canvas 的 `memo` 浅比较**（`Canvas:500` + `:580`），但同一帧 `vm`/`layout` 身份也变了 ⇒ 仍会重渲染。单独修 **不减少任何一次渲染**。 |
| 在 Panel 内按结构键记忆 `layout`（自算 `layoutClusterTree`） | **可行但语义风险高、收益不确定** | `layoutClusterTree` 在 `domain/clusterTree.ts:633`（**在清单内**），可按 `structuralKeyOf(vm)` 记忆；但 Panel 并不拥有 layout 语义（宿主 `Trigger:1591-1596` 是其唯一生产者），双源会与 nplus 的 key 规则漂移；且 Canvas 仍因 `vm` 变化重渲染 ⇒ 收益≈0。 |
| 把重布局/求解移出同步段（延后/rAF/idle） | **不可行（在清单内）** | 目标代码在 `LabelLayer.tsx:737-830`（不在清单）。 |
| 跳无用工作（如 OFF 路径的 `countDescendants` O(N²)、`fitCamera` 每次 commit） | **不可行（在清单内）** | 调用点在 `ClusterTreeCanvas.tsx:1547-1551` / `:800-809`（不在清单）；`ClusterTreeCardModel.countDescendants` 只是被调用方，改它不改语义也不改调用次数。 |
| 用 `ClusterTreeCardModel.ts` 提供缓存化后代计数 | **部分可行、收益小** | 可在 `countDescendants` 内加 WeakMap 缓存（文件在清单内），但它是 O(N) 小 N（实测 2 节点）⇒ 收益 <1ms。 |

**结论（已读码）**：清单内**没有等价降本**；能做的只有边际修饰。⇒ 若 F3 要触及承重热点，**必须越出 Q-2 清单**。

---

## §D 若必须改：最小必要文件集与最小改动点（只设计，不实施）

> **写面缺口声明**：以下文件**均不在 Q-2 清单**（`topology.md §4.1` / `CONTRACT.md §3.1`）。**直写 = 越界**，须返回闸门包。

| 文件 | 必要性 | 最小改动点（设计） |
|---|---|---|
| `modules/…/src/view/ClusterTreeCanvas.tsx` | **必须（承重）** | ① `:1583` 传 `camera` 的**新对象**改为 `useMemo(() => camera ? {k,tx,ty} : null, [camera?.k, camera?.tx, camera?.ty])`（去 label 层 measure 的身份抖动）；② `:800-809` 把 `fitSignature` 门控**扩展到 OFF 路径**（＝删掉 `if (!nplus)` 早退，改用同一结构签名），从而去掉每次 commit 的 `setCamera` 再渲染；③ 给 `ClusterTreeCanvas` 加 **自定义比较器**把**未消费**的 `layout`（`:492-494` 声明、`:580-602` 未解构）排除出比较，或直接删除该 prop（牵动 `Iso:628`、多个测试调用点 ⇒ **不建议**）。 |
| `modules/…/src/view/LabelLayer.tsx` | **必须（次承重）** | ① `:816-830` measure 的 deps 中 `camera`（对象）改 `k`（`CAMERA_KEYS`），并把 per-label 写入合并到一次 `requestAnimationFrame`（保 `data-follow-error` 语义）；② `:228-241` `readOverlayRects` 从渲染期（`:750`/`:768`）改为 **layout effect 内计算 + ref 提供**（每 commit 至多一次）；③ 给 `ClusterLabelLayer` 加 `memo`（`props` 值比较：`vm`/`points`/`camera`/`fullscreen`/`selectedId`/`hoverId`/`reduced`）。 |
| `modules/…/src/view/ClusterTreeIso.tsx` | 可选 | `:252` `scopeVm` / `:384-388` 的 `iso_layout` 探针可留；`iso`/`points` 已 memo，**不需要改**。 |
| `modules/…/src/domain/labelSolver.ts`、`clusterIsoGeometry.ts` | **不需要** | 求解实测 1.3–3.2ms；几何布局实测 0.1–0.4ms。改动属**范围蔓延**（且 `domain/index.ts:19-21` 导出会被 `domainParity.r9.test.ts` 钉死）。 |
| `modules/…/src/domain/clusterIsoLayout.ts`（+ `dist`） | **不需要** | `:3` 从 `../../dist/index.js` 反向取实现；改它需改 **dist 源码**，且 `domainParity` 以 dist 为基线 ⇒ 高风险零收益。 |
| 新测试文件（如 `src/__tests__/f3*.test.tsx`） | 实施期需要 | **不在 Q-2 的 6 个测试文件清单内** ⇒ 同样需授权（或临时并入清单内的 `clusterTree.test.ts`，但那会污染 domain 测试语义）。 |

> **dist 依赖链（已读码）**：cherry 经 vite alias 消费 `modules/模块12_集群树可视化/dist/index.js`（2.88MB，2026-11-16 21:38）；`dist` 由 `vite build`（`package.json:14`）产出。**改 src 不重建 dist = 线上零效果**。

---

## §E 最小补丁方案（≤2 个）与收益推算

> 推算口径：单次 commit 可去掉的浪费 ≈ **fitCamera 触发的 1 次额外 render + 1 次 label measure（3.3–28.5ms）+ label 求解（1.3–3.2ms）+ 渲染期样式读取（4×`getComputedStyle`+4×rect）** ≈ **6–35ms/commit**；乘以 **2–4 次 commit/帧** ⇒ **≈12–140ms/帧**（区间为推算，非断言）。
> **同时必须承认**：`label_end→label_layout` 的 **85–188ms（commit 段）不属本方案直接命中面**（除非 styled-components 候选解释成立，而它需探针先证）。

### 方案 P1（推荐·最小）：去「每次 commit 的重复渲染与重复 measure」

- 改动：`ClusterTreeCanvas.tsx` ①②（稳定 camera 对象 + OFF 路径 fitSignature 门控）；`LabelLayer.tsx` ①（measure deps 去 camera 对象 + rAF 合并 per-label 写入）。
- 预期：`canvasRenders` **2→1**/commit，`label_layout` **2→1**/commit；帧级 **≈8–70ms**。
- 语义/视觉风险：**低-中**。fit 门控需以 `iso.bounds + fs + reduced` 为签名（与 nplus 路径同源，`:797-799`），否则全屏切换/尺寸变化不再重 fit（回归：`R5VisualFidelity`、`R2C1DetailSafe`）；camera 值不变时不再写 `publishClusterCam` ⇒ HUD 缩放%需回归（`ClusterTreeHudBottomBar`）。
- 产品默认开关值：**不改**（不碰 `__eureka_r13_nplus` / facts-store / flushSync）。

### 方案 P2（次选·先探针后改）：加 per-commit 计数，再决定是否投入

- 改动：仅加**只读探针**（`isProbeBump('labelLayouts')` 之类）并暴露 `isProbeSnapshot()` 给 CDP；**零产品行为变更**。
- 预期：把「commit 2..4 的 label/canvas 占比」从 **当前不可判定** 变为可判定；据此定量 P1 收益与是否需要 P3（= nplus 类 memo 化，属 F1 面）。
- 风险：**低**（add-only，无默认值变更）。代价：多一轮 live（本轮 CONTRACT 只允许 F3 一轮 + 红/绿）。
- **建议**：若人类不接受「F3 后仍 NOT_GREEN」，走 P2 前探针；若要一次到位，走 P1 并在绿测中如实判 `NOT_GREEN`（停手条件已冻结：`CONTRACT.md §4`）。

---

## §F 红先证设计（单测层，稳定制造「重布局被执行」判据）

### F.1 观测面与基线（步骤②）

| 项 | 内容 |
|---|---|
| 观测面 | 产品自带计数器 `isProbeBump` / `isProbeSnapshot`（`domain/structureState.ts:192-201`）——**计数器在 OFF/ON 两路径都自增**，不需要插桩：`canvasRenders`（`Canvas:606`）、`cameraApplies`（`:1037`）、`fitCalls`（`:767`）、`labelSolves`（`LabelLayer:740`）、`labelItemRenders`（`:533`，仅 nplus）。 |
| 参照通道（基线） | **改前行为快照**：同一测试在未打补丁的实现上跑同一断言（即 RED 侧）；GREEN 侧 = 打补丁后同断言。 |
| 触发条件（结构性） | **不设 flags**（`__eureka_r13_nplus` / `__eureka_is_incremental` 都不设）→ 强制走**生产默认 legacy 路径**（现有 `isLabelCameraIncremental` / `isNodeEdgeIncremental` 都在 `setFlags(true)` 下跑，**从未覆盖默认档**，见 `isLabelCameraIncremental.test.tsx:56-61`）。 |
| 器械自检 | 先断言 `canvasRenders ≥1`（渲染体确实执行）+ `container.querySelectorAll('[data-cluster-node]').length === N`；否则判 `UNDECIDABLE`，**不得报红**。 |

### F.2 断言句式（两跑制；RED = 反事实断言，GREEN = 补丁后同断言通过）

建议文件：**`src/__tests__/f3CanvasLayoutCount.test.tsx`**（新文件；**不在 Q-2 测试清单** ⇒ 需同批授权）。

```ts
// T1：状态-only tick ⇒ 一次 commit 只应渲染一次 Canvas
render(canvasOf(vm1, scene))
const before = isProbeSnapshot()
render(canvasOf(vmStateOnlyChanged, scene))           // 同结构，仅 node.state 变
const d = delta(before, isProbeSnapshot())
expect(d.canvasRenders).toBe(1)     // RED：默认档实测 2（fitCamera→setCamera→同步再渲染）
expect(d.labelSolves).toBe(1)       // RED：若 camera 值变则再解一次（亦可能 2）
expect(d.cameraApplies).toBe(1)     // 控制项：证明补丁没把相机初始化删掉（不得为 0 后宣称收益）

// T2：label measure 每 commit 只应执行一次
const rectSpy = vi.spyOn(Element.prototype, 'getBoundingClientRect')
render(canvasOf(vmStateOnlyChanged, scene))
const labelMeasures = rectSpy.mock.calls.length   // 需按 [data-label-layer] 归属过滤
expect(labelMeasures).toBe(1)       // RED：默认档 2（camera 对象身份每次换，LabelLayer:830 deps）
```

- **判据区分力（红先证）**：RED 侧断言 `1` 必须**失败**且实测读数为 `2`；仅当「实测值 ≠ 1」才算判据有区分力。**若实测已是 1，则本假设被证伪，不得改断言凑绿**（改为登记「无浪费」结论）。
- **窗口常量**：本设计**无时间窗口**（计数判据），无需标定。

### F.3 live 侧红归因锚（若走 P2 探针；供实施叶预留）

```yaml
red_attribution_anchor:
  defect_stack:
    - "单测断言失败原文（期望 canvasRenders=1，实测 2）+ 产品栈：ClusterTreeCanvas.tsx:800-809 → :787 → :663-667"
  log_line:
    - "live：__f02m.label_layout[id] 与 commit 标记同帧对比（r15_5c timeline 结构），或新增 labelLayouts 计数快照"
  state_snapshot:
    - "改前：{canvasRenders:+2, labelSolves:+2, cameraApplies:+1}/commit；补丁后：{+1,+1,+0..1}"
  attribution_argument:
    - "计数器全部来自产品代码内的 isProbeBump 调用点（不作测试侧自造），红来自 fitCamera 无条件写入 + camera 对象身份抖动，而非测试夹具"
```

---

## §G 回归集与 typecheck 风险

### G.1 必跑（module12，文件名级）

| 文件 | 为什么必跑 |
|---|---|
| `src/__tests__/isLabelCamera.test.ts` | label 相机 / `data-follow-error` / 预算锚点 |
| `src/__tests__/isLabelCameraIncremental.test.tsx` | `labelSolves`/`labelSolveReuses`/`cameraApplies`/`fitCalls` 判据（与本案同观测面） |
| `src/__tests__/r13LabelIncremental.test.ts` | placement 键 / per-label 比较器 |
| `src/__tests__/r13CanvasMemo.test.ts` | iso/points 复用 + IsoNode 值比较器 |
| `src/__tests__/r13PanelMemo.test.ts` | Panel comparator 语义 |
| `src/__tests__/clusterIso.test.ts` | 布局几何（若动相机/尺寸相关须跑） |
| `src/__tests__/isNodeEdgeIncremental.test.tsx` | 节点/边增量 + `canvasRenders`（**Q-3 登记为 pre-existing 红**，`tasks.md:389`） |
| `src/__tests__/domainParity.r9.test.ts` | dist 基线 parity（**重建 dist 后必跑**；已知 pre-existing 红） |
| `src/__tests__/r15NodeStates.test.ts`、`usageCanvas.r9.test.tsx`、`f39*` | 节点状态 / usage / f39 呈现（Canvas 渲染面回归） |

### G.2 必跑（cherry，renderer-browser）

| 文件 | 为什么 |
|---|---|
| `pages/agents/components/__tests__/ClusterTreeTrigger.test.tsx` | Panel/PanelHost 接线 + 22 案（R15.5d §7 已跑） |
| `__tests__/R5LabelHoverAudit.r2d.test.tsx`、`R5VisualFidelity.r5.test.tsx`、`R2C1DetailSafe.r2c1.test.tsx` | label 预算 / 安全区 / 卡片（**F3 最可能回归的三处**） |

### G.3 typecheck 风险

- **已知 pre-existing**：`modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:41 TS6133`（`canTerminateLifecycle` 未使用）——`R15_5d` §5 已归因**非 R15 引入**，但会使 `typecheck:web` **RC=2**。**F3 不得把它当自身回归**，也不得顺手改（`ClusterTreeNode.tsx` 在 Q-2 清单内，但属另一议题）。
- **若删 `ClusterTreeCanvasProps.layout`**：`ClusterTreeIso.tsx:628`、`isLabelCameraIncremental.test.tsx:88`、`r13CanvasMemo.test.ts` 等调用点会破 ⇒ **建议保留 prop、改比较器**。
- **若改 `LabelLayer` 导出面**：`r13LabelIncremental.test.ts` / `isLabelCamera*.test.*` 直接 import `solveRenderedLabels` / `r13MemoLabelSolve` / `r13LabelItemPropsEqual` ⇒ **签名必须保持**（add-only）。
- **若重建 dist**：`domainParity.r9.test.ts` 以 **dist 为仲裁基线**（`:28`）——同源重建后应无新增差异，但必须跑并留日志。

---

## §H 写面判定与闸门包

**判定：`GATE_REQUIRED`**（非 `IN_SURFACE`）。

- 依据：承重热点 = `LabelLayer.tsx`（`r12Mark('label_layout')` / measure / 求解 memo）与 `ClusterTreeCanvas.tsx`（`canvas_layout` / `fitCamera` / camera 对象 / `countDescendants`），二者**均不在** `topology.md §4.1` 的 Q-2 逐文件清单；清单内（`ClusterTreePanel.tsx` / `ClusterTreeCardModel.ts`）经逐条判定**无等价降本**（§C）。
- **待决问题（供中层 → 人类）**：
  1. 是否授予 `src/view/LabelLayer.tsx` + `src/view/ClusterTreeCanvas.tsx` 的**单次区段令牌**（仅 E-P1 所列改动点）？
  2. 是否同时授权新增测试文件 `src/__tests__/f3CanvasLayoutCount.test.tsx`（Q-2 的 6 个测试文件清单外）？
  3. 是否接受「F3 后仍可能 `NOT_GREEN`」（停手条件已冻结）→ 若是，建议先走 P2 探针一轮再决定实施。
- **回退点**：本叶无写入产品面；回退 = 不实施。改前备份要求见 `CONTRACT.md §5`（实施叶负责）。

## §I 未闭合 / 当前不可判定（显式登记）

| # | 项 | 状态 |
|---|---|---|
| D1-1 | `label_end→label_layout`（85–188ms）的**构成**（styled-components CSS 插入 vs DOM mutation vs 未打点 layout effect） | **候选解释**，无器械可分辨 ⇒ `当前不可判定`（需 F.3 探针或 CDP `Performance` trace） |
| D1-2 | commit 2..4 的单次成本与 label/canvas 占比（现有 `r12Mark` 首点语义 + `f02Mark` 仅 PanelHost） | `当前不可判定`（需 per-commit 计数） |
| D1-3 | Canvas 每 commit 渲染 2 次（fitCamera→setCamera） | **已读码推断**，待 F.2 T1 钉 |
| D1-4 | `label_layout` 每 commit 执行 2 次（camera 对象身份） | **已读码推断**，待 F.2 T2 钉 |
| D1-5 | F3 能否把 `D_DOM p50` 压到 ≤100 | **推算不可保证**（12–140ms/帧）；不作结论 |
| D1-6 | `r15_5c` marks 数值的可迁移性（不同轮次/负载） | 只作**结构性证据**（分段比例），不与 R15.5d 数值直接相减 |

---

## 附：本轮未做（避免越界）

- 未修改任何产品代码 / `dist` / `public` / 测试文件 / 他支线目录。
- 未启停任何 live/dev/测试进程；未跑 live 探针（只读 `r15_5c` 既有证据 JSON 与本仓源码）。
- 未写 `current-note.md` / `tasks.md` / `note.md`（主线程 / 中层写权）。
