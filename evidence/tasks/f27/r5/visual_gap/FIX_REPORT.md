---
timestamp: "2026-10-24 18:30:00"
issue_id: "模块8-20261024-03"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeHud.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeIso.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeCanvas.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeCard.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/CubeNode.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/LabelLayer.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/labelSolver.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/clusterIsoLayout.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/R5VisualFidelity.r5.test.tsx"
affected_modules: ["模块8"]
---

# f27 集群树 V10.3 视觉对齐修复（r5 / V10.3 第二轮）

> 角色：V10.3 视觉对齐修复组 lead。基线 = `test_reports/f27/redesign/v10.3-frozen/index.html`（FROZEN）。
> 范围：只改渲染层集群树组件与标签求解/布局 bounds；**未改** `public/**`、`.trae/**`、`AGENTS.md`、`current-note.md`、`modules/**`、`opencode/**`、`vitest.config.ts`；未重启 dev、未 npm、未弹窗。
> 不声明 W1-β 闭合；人类视觉终验归主线程。

---

## 第一章：问题分析

### 1.1 现象（人类两次否决）

生产集群树与冻结样张的**几何数值其实已等值**（`ISO_SLOT_FACTOR=1.92` / `ISO_DEPTH_FACTOR=3.25` / `worldL` / `betaFor=1` / fit 常量），但人眼可见差异集中在：

1. 外壳三套重复标题（外壳“集群树” + HUD 标题 + footer），无 64px 顶栏 / 72px 底栏；
2. 无手动相机（滚轮 / 拖拽 / − / + / 适配 / 缩放% / Esc 逐层），点击几乎不放大；
3. 标签只有 6 向候选，无 rail / pinned / `异常 +N`，且全钉在节点上方；
4. 无 terraces / solver pool / G3 slot / soil / 根须，根节点挂固定 62×20 金色 SolverRing；
5. 连线无 A/B/C/D 分支配色；每个节点常驻 ×（已在前轮修为 hover 显现）。

### 1.2 根因

- 外壳与相机是**表现层缺失**，不是 fit 公式错；
- `layoutClusterIso` 的 `bounds` 把**标签盒**并入 fit 包围盒（样张 `worldBBox` 只用立方体），在 962 档把 k 从 1.45 压到 1.22，视觉偏空；
- 标签求解只实现 6 向 + 无 rail；地面/分支色/SolverRing 是未落地的表现层。

### 1.3 与 ANALYSIS.md 的差异登记（以冻结样张为准）

| 报告口径 | 本轮实测 | 处理 |
|---|---|---|
| §2 类 8：点击后 320ms 再开卡（样张 `2487-2515`） | 既有 `R0RED-C6-02` / `R4-2-01` 断言要求**同 tick** 开卡；本轮不得放宽既有断言 | **保持同 tick**；样张延迟列为残余差异 |
| §3 / §5：962 档 k=1.45，且“不得改 fit 公式/常量” | 修复前组件 962 档实测 **k=1.22**（bounds 含标签盒）；fit 公式本身未动 | **只改 bounds 组成**（节点 only，与样张 `worldBBox` 同口径）→ 962 档 **k=1.45** |

---

## 第二章：修复方案（逐项对照）

> “样张行号”均指 `test_reports/f27/redesign/v10.3-frozen/index.html`。

| # | 项 | 样张行号 | 生产改后落点 | 验收证据 |
|---|---|---|---|---|
| 1 | **P0 chrome 重构**：64px 顶栏（32 品牌/场景 + 32 ribbon×7）/ 72px 底栏（36 筛选+6 桶+异常+治理/回执 + 36 分支健康+缩放%+−/+/适配） | `46-87,577-604,659-679,182-207` | `ClusterTreeHud.tsx:25`（inset 常量）、`:254-370`（TopBar）、`:467-556`（BottomBar）；`ClusterTreeIso.tsx:150-220`（三态统一接线）；`ClusterTreeTrigger.tsx:146-156`（删除外壳标题行，仅保留关闭出口） | 组件 962：top **64** / bottom **72**；重复“集群树”文本 **0**；ribbon **7**；`[data-status-count]` **6**；cam controls **3**；真机 `live_fit_after.json` 同值 |
| 2 | **P0 相机/交互**：滚轮指针锚定、拖拽平移、−/+/适配、缩放%、点击聚焦 `clamp(kfit,1.35,1.8)`、dim、Esc 逐层 | `201-207,1217-1272,2477-2555,2891-3104` | `ClusterTreeCanvas.tsx:399`（branch）、`:467-493`（focusBBox）、`:496-537`（zoomAt/returnOne/fitAll）、`:553-563`（wheel）、`:650-711`（drag/blank/Esc）、`:219-220`（dim/ancestor 属性） | `R5-VIS-05`：滚轮 k↑、**锚点漂移 ≤2px**、拖拽 tx/ty 变化、+/- 改变 k、适配回 fit；`R5-VIS-06`：dim 5 / ancestor 1 / focus-ms 320 / k∈[1.35,1.8]；真机：1.45→1.68→1.45→1.62 |
| 3 | **P0 标签**：10px 贴边、8 向候选、rail（≤260）、pinned 虚线、A/B/C、引线 ≤22px、`异常 +N`、非全屏 0 | `94-102,1602-1717,1722-1930` | `labelSolver.ts:80`（8 向）、`:83`（gap 10）、`:223`（rail）；`LabelLayer.tsx:399-450`（8 向+rail）、`:431`、`:481`（overflow） | `R5-VIS-08`：8 向 / gap 10 / 引线 22 上限（纯函数）；DOM 全屏标签 >0、tier A/B/C、非 pinned ≤22、**不压 cube**；非全屏 0；真机 `标签 6/14 · 异常 0` |
| 4 | **P1 地面/台地**：pool + terraces + G3 slot/soil/根须；移除 SolverRing | `1340-1358,119-123,1478-1487` | `ClusterTreeCanvas.tsx:748-761,833-855`（pool/terraces）；`CubeNode.tsx:237-295`（G3 slot/soil/root hairs）、`:577`（删 SolverRing 导出）；`Canvas` 删调用/import | `R5-VIS-07`：terrace **3**（fixture depth 0/1/2）、pool 1、root/depth1 slot、depth2 无 slot、2 根须、root 无装饰 span；真机 flat 树 terraces 2（真实 depth 0/1，样张同口径） |
| 5 | **P1 连线**：A/B/C/D 4 色（真实顶层子序派生，索引 %4，子孙继承，孤儿用顶层祖先） | `30,167-180,1360-1386` | `ClusterTreeCanvas.tsx:397-433`（派生）、`:856-866`（class + `data-edge-branch`） | `R5-VIS-07`：branches = `['a','b','c','d']`；真机同一结果；dash/粒子 18px/s 保留 |
| 6 | **P1 卡片/终止入口**：状态中文化、字段顺序、I/O 收纳、不遮底栏；终止入口 hover 显现（非常驻×） | `541-567,2395-2425` | `ClusterTreeCard.tsx:281-291`（中文状态）、`:592`；卡壳 `bottom:80px`；`LabelLayer.tsx` 的 `ActionButton` 保持 `opacity:0` → hover 1 | `R4CardJump` 28 案 / `R2TerminationAtomic` 18 案全绿；真机：`cardClearsBottomBar=true`、`cardState=已完成`、6 个 terminate 按钮 **opacity=0**、跳转 enabled |
| 7 | **fit bounds 对齐**（报告未列，属修复中发现） | `1189-1199`（`worldBBox` 只算节点） | `clusterIsoLayout.ts:10-14,37-50`（bounds 去标签盒） | 962 档 k **1.22 → 1.45**（与样张等值）；fit `.88/pad/maxK` 常量未改 |

### 2.1 明确未改（防过度重写）

`ISO_SLOT_FACTOR=1.92`、`ISO_DEPTH_FACTOR=3.25`、`worldL 1.28/1.07/1.0`、`betaFor=1`、fit `.88/pad 36·28·48/maxK 1.70·1.55·1.45`、`G4_TOKENS`、9 态语法、20 微立方 + 3 等高线、320ms `cubic-bezier(.2,.7,.2,1)`、R1/R2/R3/M13/`identityOf` 数据链。

---

## 第三章：实现步骤

1. **L0 `chrome-hud`（串行）**：重写 `ClusterTreeHud.tsx` —— 64px TopBar（品牌/场景/7 段 ribbon）+ 72px BottomBar（筛选/6 桶/异常/治理/回执/分支健康/缩放%/±/适配）；全屏 store 与相机 store 迁入 Hud（Camera 由 Canvas 发布）；`ClusterTreeIso` 三态统一挂 Top/Bottom；`ClusterTreeTrigger` 删除重复标题行（保留关闭出口）。
2. **L1 `camera-canvas`（并行叶）**：相机命令/轮滚/拖拽/±/适配/Esc/聚焦 bbox/dim/terraces/pool/分支边/删 SolverRing 调用。
3. **L2 `labels`（并行叶）**：8 向 + rail + pinned + 22px 引线 + 异常 overflow。
4. **L3 `cube-parity`（并行叶）**：G3 slot/soil/根须 + 删 SolverRing 导出。
5. **L4 `card-flow`（并行叶）**：状态中文 / 卡壳避开底栏 / 字段顺序 / I/O 收纳保持。
6. **lead 合并**：fit bounds 去标签盒；Panel 浮动归档/治理条移出 chrome（`ChromeIntegrationStyle`），底栏「归档/治理」chip 委托真实 toggle；扩 `R5VisualFidelity` 8 案 + 962/1600 截图。
7. **验收**：17 个既有/新增测试文件分批亲跑 + typecheck web/node + 真机 CDP 只读探针。

---

## 第四章：验收效果（证据）

### 4.1 测试（renderer-browser，真实 Chromium headless）

| 批次 | 文件 | 结果 |
|---|---|---|
| `r5_vfinal_a` | R5VisualFidelity / R4CameraLayout / R4LabelMotion / R4Hud / R4Integration | **5 files, 42 tests passed** |
| `r5_vfinal_b` | R4ArchiveGovernance / R4CubeGrammar / R4CardJump / R2TerminationAtomic / R0RedF2ClickV103 | **5 files, 80 tests passed** |
| `r5_vfinal_c` | StateIntegration / Actions / Arbitration / Panel f27b1 / Viewport / Trigger | **6 files, 49 tests passed** |
| `r5_vfinal_f6` ×2 | ClusterTreePanelF6 | 各 **1/1 passed** |

合计 **17 文件 / 172 案全绿**（171 批内 + F6 隔离）。
早前并行三批同跑时 `ClusterTreePanelF6` 曾红一次（57.2ms ≥ 50ms，负载敏感时序）；隔离复跑 ×2 全绿 → 按 AGENTS §4.13/§4.10 R-04 口径归“负载敏感、非产品红”。

**typecheck**：`r5_vfinal_web` / `r5_vfinal_node` 均 **exit=0 / 0 error**。
**日志**：`test_reports/f27/r1/integration/logs/<label>.log`（上述每个 label 均留档）。

### 4.2 真机只读（CDP 9333，未重启 dev / 未 npm）

`live_fit_after.json`（view 954×597，全屏）：

```
top={h:64} bottom={h:72} stage={h:461} cameraK=1.45 zoom="缩放 145% · 未选中"
ribbon=7 statusCounts=6 nodes=7 labels=6 terraces=2 slots=7 roothairs=14
fsToggles=1 camControls=3 anomalyChip="异常 +0" dupClusterTitles=0
labelBudget="10/14" labelOverflow="0" branches=["a","b","c","d"]
```

`live_audit_after.json`（交互序列）：`1.45 → +（1.68）→ 适配（1.45）→ 滚轮（1.62）`。
`live_focus_after.json`：`cameraK=1.80`、`dimCount=5`、`ancestorCount=1`、`focused=1`、卡片 `bottom=517 ≤ 底栏 525`、`cardState=已完成`、`terminateVisible=0`（hover 才显现）。

`live_chips_after.json`（底栏/顶栏 chip 真实性）：
```
govDockOpened=true  govMembers=0  govDockClosed=true
archiveInlineOpened=true  archiveView=1  archiveInlineClosed=true
receiptDisabled=true  nonClusterDisabled=true  resetDisabled=true
```
即：`治理` / `归档` chip 委托真实 toggle 并真实开合；`回执 / 非集群 / 重置` 无数据源 → 禁用 + title（U2/U3）。

### 4.3 截图（`test_reports/f27/r5/visual_gap/fix_shots/`）

| 类型 | 文件 |
|---|---|
| 修复前（真机，分析轮留存） | `before_live_962x601.png`、`before_live_running_962x601.png`、`before_live_compact_760.png` |
| 修复后（组件，962×601） | `after_chrome_962x601.png`、`after_camera_962x601.png`、`after_ground_962x601.png`、`after_labels_962x601.png` |
| 修复后（组件，1600×980） | `after_chrome_1600x980.png` |
| 修复后（真机 954×597） | `after_live_962x601.png`（适配态）、`after_live_focus_962x601.png`（聚焦 dim + 卡片）、`after_live_interaction_962x601.png`（滚轮 162%） |
| 样张参照 | `reference_sample_1600x980.png`、`reference_sample_1100x760.png` |

> **before 1600 缺证**：本轮修复前的组件级 1600×980 截图不存在（修复前未落该档），真机实例固定 954×597；不伪造。以 `before_live_962x601` + 样张 1600 参照对比。

---

## 第五章：未对齐项与原因（不得静默）

| # | 未对齐项 | 原因 | 级别 |
|---|---|---|---|
| U1 | **根节点无文字标签**（样张 7 节点→7 标签；生产根 `labelWidth=0`） | 生产既有口径“根无标签”；加根标签会占预算并可能压根立方体，属视觉取舍 | P1（可下轮裁决） |
| U2 | **非集群 / 大宽度 / 重置** 为禁用 + title | 样张演示场景，生产无对应真实数据源；按任务纪律**不得伪造** | 设计内 |
| U3 | **回执 —** 禁用 | 本视图无回执数据源；终止回执在节点卡 / 治理 dock，不造数 | 设计内 |
| U4 | **卡片同 tick 打开**（样张 320ms 后） | 既有 `R0RED-C6-02` / `R4-2-01` 断言锁定；本轮禁放宽 | 契约内 |
| U5 | **terrace 层数 = 真实 depth 数**（真机 flat 树 2 层；样张“3 层”针对 depth≥2） | 与样张 `useDepths` 同口径；flat 树不伪造第三层 | 数据内 |
| U6 | **1600×980 内容占比 ~32%×29%**（6 节点 fixture） | 与样张公式等值；样张 1600 截图是 95 节点大样本，节点数不可比 | 数据内 |
| U7 | **分支健康/ribbon 文本截断**（4 分支在 962 档） | 样张 `.seg .v` 本身就是 ellipsis；4 分支文本比样张 3 分支长 | 设计内 |
| U8 | 卡片「分支」显示分支根 **displayName** 而非 A/B/C | `R4-4-01` 既有断言锁定 displayName；本轮禁放宽 | 契约内 |

### 需要人类裁决（仅数据源 / 契约级取舍，附选项）

1. **根标签**：A. 保持无根标签（当前）；B. 全屏时给根补一条 A 级标签（预算 +1，需重跑 1600 标签预算断言）。
2. **卡片开卡时序**：A. 保持同 tick（当前，沿用 R0RED-C6-02）；B. 改为样张 320ms 后开卡（需人类批准修改既有断言）。
3. **回执 chip**：A. 保持禁用（当前）；B. 接 `ReceiptDrawer` 真实数据（需改 Panel/IPC 写面，本轮未授权）。

---

## 第六章：叶 task_id 台账

| 叶 | subagent_type | actual_agent_id（task_id 逐字） | 写面 | 状态 |
|---|---|---|---|---|
| L0 `chrome-hud` | lead 自执行（组级契约） | —（主线程） | Trigger/Iso/Hud（并对 Canvas 做最小 fs-store 迁移，见下） | 已完成 |
| L1 `camera-canvas` | general | `ses_e92e9c9e7ffeAwb4vR1YBS7SdE` | ClusterTreeCanvas.tsx | 已完成 |
| L2 `labels` | general | `ses_e92e9b545ffeTWfuZ0iFR5UF6L` | LabelLayer.tsx + labelSolver.ts | 已完成 |
| L3 `cube-parity` | general | `ses_e92e9a2beffeRZTP4lATMKq4DQ` | CubeNode.tsx | 已完成 |
| L4 `card-flow` | general | `ses_e92e99005ffeS60qRIKqjAEkKN` | ClusterTreeCard.tsx | 已完成 |

> 组级契约：`test_reports/f27/r5/visual_gap/GROUP_CONTRACT.md`。各叶均未触碰写面外生产文件（L4 曾报告 CubeNode 未使用变量，为 L3 并行中间态，合并后 typecheck 0）。
> **L0 的 Canvas 最小改动（lead 合并级）**：全屏 store 从 `ClusterTreeCanvas.tsx` 迁入 `ClusterTreeHud.tsx`（Canvas 仅 re-export），删除 Canvas 内的全屏按钮；目的是消除 `Hud↔Canvas` 循环依赖并落实“全屏开关移入顶栏”。其余 Canvas 改动全部归 L1。

---

## 第七章：合并测试计数 / 结论

- **测试**：17 文件 / 172 案（171 批内 + F6 隔离）；0 放宽既有断言；新增 R5 8 案（R5 共 11 案）均含反事实红先证。
- **typecheck**：web 0 error / node 0 error。
- **真机**：top 64 / bottom 72 / k 1.45 / 7 ribbon / 6 桶 / 3 相机控件 / 1 全屏开关 / 0 重复标题 / 4 分支 / dim+卡片+缩放均活。
- **仍未闭合**：U1/U2/U3/U4/U8 + 三项人类裁决；**不宣称 W1-β 闭合**。
