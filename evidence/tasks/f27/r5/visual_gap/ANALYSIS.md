# f27 集群树 V10.3 视觉差距分析（r5）

> 角色：分析子代理（只读）。未改生产代码 / 契约 / 锚点；未启动 dev / npm / 核 / 桥。
> 基线：`test_reports/f27/redesign/v10.3-frozen/index.html`（FROZEN，只读）。
> 生产：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/*` + `services/subagent/*`。
> 真机证据：`test_reports/f27/r5/live/visual/*`（dev 962×601，CDP 9333；非本轮新启）。
> 关键图已复制到 `shots/`（sample_fullscreen_1600x980 / sample_fullscreen_1100x760 / sample_current_1600x980 / prod_fullscreen_962x601 / prod_fullscreen_running / prod_compact_760）。
> 复算口径：样张数值由 `index.html` 公式按**同等 7 节点**推算；生产 962 档为实测 JSON，1600 档为代码常量推算（标注“推算”）。单轮分析 <15 分钟。

---

## 0. 方法与两条前置警告

1. **对拍基线错配（必须先纠正）**：冻结样张的 `fullscreen_1600x980.png` 是 **95 节点 large 场景**，`current_1600x980.png` 是 **22 节点**；生产真机是 **7 节点**。节点数差 3~13 倍时，任何“谁更满”的结论都不可靠。本报告的可比量化一律按 **7 节点同构夹具** 推算，并单列“实测节点数”。
2. **几何/相机常量其实已经对齐**：`slot=1.92·baseL`、`depth=3.25·baseL`、`worldL=1.28/1.07/1.0`、`fit=min((w-2p)·.88/bbox, ...)`、`maxK=1.70/1.55/1.45`、`clamp≥0.6`、`beta=1` 在生产与样张一致（`clusterIsoGeometry.ts:17-27,40-43,130-201`；`ClusterTreeCanvas.tsx:323-341`；样张 `index.html:1151-1177,1257-1272`）。**“差异巨大”不是 fit 公式错，主要是外壳、缺失的相机交互、标签/地面/连线的表现层缺失。** 因此本轮不应重写几何内核。

---

## 1. 一页结论：最大 5 个可见差异（按人眼严重度）

| # | 差异 | 人眼一句话 | 级别 | 证据 |
|---|---|---|---|---|
| 1 | **外壳完全不是一套** | 生产：760px 卡片里纵向堆了 3 条头部（“集群树”×2 + 元信息 + 统计），底部只剩一行“总节点/全屏/收起”；样张：64px 双行顶栏（品牌 + 当前/归档/非集群/大宽度/全屏 + 7 段 ribbon）+ 72px 双行底栏（筛选胶囊 / 6 桶计数 / 异常+N / 治理 / 回执 / 缩放% / −/+/适配）。 | **P0** | 样张 `index.html:46-87,596-604,659-679`；生产 `ClusterTreeTrigger.tsx:146-158`、`ClusterTreeIso.tsx:130-190`、`ClusterTreeHud.tsx:117-253` |
| 2 | **没有手动相机** | 滚轮缩放、拖拽平移、`−`/`+`/`适配`、缩放百分比、Esc 返回全部不存在；点击也不会按聚焦包围盒放大（停在 fit 的 1.45）。样张这些是常驻底栏控件。 | **P0（功能+视觉）** | 全仓 grep `wheel/pointerdown/onPointerDown/drag/zoom` 在集群树组件中 **0 命中**；样张 `index.html:201-207,672-677,1217-1256,2544-2555`；生产 `ClusterTreeCanvas.tsx:323-433`（仅 fit / 点击定位） |
| 3 | **标签排布/层级不是样张体系** | 生产全屏 6 条标签全部钉在立方体正上方约 26px 处、视觉同重、无引线/无 B/C 层级/无 rail/无 `异常 +N`；样张标签贴边 10px、A/B/C 三档字号色重、短引线 ≤22px、pinned 走 rail、异常溢出进 HUD。 | **P0** | 样张 `index.html:94-102,1602-1645,1684-1697,1722-1930`；生产 `LabelLayer.tsx:310-430,643-668`（同 tick 跟手已实现，差在候选位/rail/层级观感）；实测图 `prod_fullscreen_962x601.png` |
| 4 | **地面/台地系统缺失** | 样张根/分支根有 G3 菱形 slot + 土壤椭圆 + 两条根须，整图有 3 层极淡菱形等高线；生产没有 terraces，根节点改用一个**固定 62×20px 的金色 SolverRing**（截图中的半圈金弧），既不是样张语义也不随 k 缩放。 | **P1** | 样张 `index.html:1340-1358,1478-1487`；生产 `CubeNode.tsx:525-535`（硬编码 62/20px）、`ClusterTreeCanvas.tsx:208-217`（SolverRing 唯一调用点）；全仓无 `terrace/g3-slot/soil/roothair` |
| 5 | **连线无分支语义 + 每个节点常驻 × 按钮** | 样张 4 条 branch 各自配色（A/B/C/D）；生产所有边只有灰/琥珀/锈三态，没有分支色。且每个子节点右上角常驻一个 15px 的“×”（终止按钮），样张明确把终止收进节点卡，不在画布上挂控件。 | **P1** | 样张 `index.html:30,1360-1386`；生产 `ClusterTreeCanvas.tsx:815-835`（Rails 仅 default/hot/dead）；`LabelLayer.tsx:55-89,581-610`（常驻 ActionButton） |

> 补充：立方体材质、9 态语法、20 微立方背景、3 条背景等高线、`beta=1`、50%/320ms 聚焦常量 **基本已对齐**（见 §6 不要改）。

---

## 2. 差距矩阵（10 类）

| # | 类别 | 样张怎么做（行号） | 生产现在怎么做（文件:行） | 人眼可见差异 | 量化（962×601 / 1600×980） | 级别 | 修复落点 |
|---|---|---|---|---|---|---|---|
| 1 | 外壳与 chrome | 64px 顶栏=32px 品牌+场景 chips / 32px 7 段 ribbon（`46-87,577-604`）；72px 双行底栏：筛选+6 桶胶囊+异常+治理+回执 / 分支健康+缩放%+−/+/适配（`659-679,1951-2004`） | 面板头“集群树”+关闭（`Trigger 146-158`）→ Iso 头“集群树 / SOLVER FIELD / 元信息 / 左右次序提示”（`Hud 117-145`）→ 统计行（`Hud 168-230`）→ 画布 → 单行 footer“总节点/全屏/求解器/收起”（`Hud 231-253`） | **纵向三重复标题**、无品牌/场景/ribbon、底栏缺 90% 控件；760 紧凑态更明显（图 `prod_compact_760.png`） | 962：header 101.2px vs 样张 64（+37.2）；footer 26.1 vs 72（−45.9）；可见控件 4 vs 15+。1600（推算）：101/26 vs 64/72 | **P0** | `ClusterTreeTrigger.tsx` + `ClusterTreeIso.tsx` + `ClusterTreeHud.tsx`（同一所有者，串行） |
| 2 | 画布/相机 | `safeRect` 含 64/72 inset（`1212-1216`）；fit pad 36/28/48、`.88`、clamp 0.6~1.45/1.55/1.70（`1257-1272`）；滚轮/拖拽/±/适配/Esc（`201-207,2544-2555`）；点击 320ms（`2487-2515`） | fit 公式与 maxK 已同源（`Canvas 323-341`）；**无 wheel/pointer/drag/±/适配**；Esc 仅清选中（`365-381`）；点击立即 `onActivate`（`414-433`）→ 卡片同 tick 打开 | 无法放大看细节/无法平移构图；点击几乎不放大，卡片先于镜头出现 | 962：k=1.45、可见内容 450×216（47%×46%）；1600（推算）k=1.70、506×248（32%×29%）。样张 7 节点同值（见 §3）→ 差异不在 fit，在“无交互 + 无地面/外壳” | **P0** | `ClusterTreeCanvas.tsx`（唯一写者） |
| 3 | 布局 | 叶子 DFS `slot 1.92·baseL`、`gap 3.25·baseL`、root `1.28L`、d1 `1.07L`（`1151-1173`）；solver pool 径向渐变 + 3 层 terraces（`1340-1358`） | 常量已对齐（`clusterIsoGeometry.ts:17-27,130-201`）；`layoutClusterIso` 只算 bounds+标签位（`clusterIsoLayout.ts:21-66`）；**无 pool/terraces** | 骨架位置相同；样张“沙盘台地”层次，生产只剩网格 | 962 实测：slot 72.4px、depth 122.5px、root box 106.2/轮廓 83.5、child box 88.7/轮廓 69.9；1600 推算：84.7/143.7/124.5(98.0)/104.0(81.9) | P1（缺地面） | 地面层随 2（Canvas）落，几何常量不动 |
| 4 | 立方体 | 无内缩 bevel、真实缺角、接地影、running 侧扫光/单弧/呼吸、blocked 磨砂、requested/unknown 虚线（`104-120,1470-1556`） | 面 token 完全一致（`CubeNode.tsx:26-65`）、接地影/缺角/磨砂/扫光/弧均已实现（`218-390`）；**无 G3 slot/soil/根须**；根节点加 SolverRing（`525-535`） | 单体立方体已很接近；根节点多一圈不属于样张的金弧、且尺寸固定不缩放；缺“种在土里”的锚定感 | 轮廓宽：962 root 83.5 / child 69.9；1600 推算 98.0 / 81.9（与样张同值） | P1 | `CubeNode.tsx`（去 SolverRing 装饰可放 Canvas 所有者） |
| 5 | 边 | 4 色 `branch-a/b/c/d`（`30`）；父底→子上缘贝塞尔；dash 4 8；1 粒/边、18px/s、父→子（`1360-1386,375-386`） | 贝塞尔锚点同源（`Canvas 435-462`）；仅 default/hot/dead 三色（`815-835`），**无 branch 配色**；dash/粒子已有 | 样张能一眼区分 A/B/C/D 枝；生产所有枝同样灰 | 962：22 条边场景样张分 4 色；生产 6 条边全灰（running 时 1 条琥珀） | P1 | `ClusterTreeCanvas.tsx` Rails（与 2 同一写者） |
| 6 | 标签 | 裸字 + 同底色 halo；A/B/C=11.5/11/10.5、600/500/450、ink/ink-soft/muted；10px 间隙、近场候选 8 向、rail、引线 ≤22px、预算 22/24、`异常+N`（`94-102,1602-1930`） | 字号/权重/颜色/halo 已同源（`643-668`）；tier 判定同源（`118-145`）；但候选只有 R/L/T/B 且**没有 rail**（`350-368`）；非全屏口径正确（target=0，hover/选中 ≤4，`labelSolver.ts:53-60`、`LabelLayer.tsx:280`）；实测全屏 6 条全部上方 | 生产标签像“表格字段”整齐浮在上方；样张像“贴在节点边上”的注记；无 `异常+N`；无 rail 兜底 | 962 实测：6 条/预算字段 10/14；样张同 7 节点：全屏 7 条、非全屏 0 条；1600 样张 22/24（22 节点） | **P0** | `LabelLayer.tsx` + `labelSolver.ts`（独立写者） |
| 7 | HUD/统计/筛选 | 6 个纯文字计数**胶囊按钮** + 筛选帽 + `异常+N` + 治理/回执 chip（`514-524,661-666,1974-1982`）；缩放% / 未选中（`672`） | 6 个 StatusCount 按钮（存在，但视觉为无边框文字流）+“总计”+ mismatch 兜底（`168-230`）；无异常 chip、无治理/回执、无缩放% | 样张底栏是“仪表盘”；生产是“一行说明文”；筛选可点但不像控件 | 962：底栏 1 行 26px；样张 2 行 72px，信息项 15 vs 4 | P1 | `ClusterTreeHud.tsx`（随 1 串行） |
| 8 | 交互流 | 点击=选中+聚焦 320ms **后**开卡（`2487-2515`）；卡 2 条 I/O 收纳条；归档 M0/M1/M2；治理 dock；全屏进出（`39-44,615-655`） | 点击同 tick 打开卡（`Canvas 414-433` + `Panel 118-121`）；卡/跳转/终止已存在（`compact_card.json` 三真）；归档/治理有内联入口（`Panel 146-180`）；全屏打开即强制 true（`Trigger 376-380`） | 卡片与镜头“抢拍”；样张是“先看镜头到位再读卡”；全屏开关在画布右上而非顶栏 | 320ms 常量存在（`Canvas:65`）但只用于镜头，卡片未延迟 | P1 | `ClusterTreeCanvas.tsx`（卡片延迟）+ `ClusterTreeCard.tsx`（内容，可并行） |
| 9 | 动效/背景 | 20 微立方 + 3 等高线；idle/archive/reduced 静止；粒子 1/边 18px/s；弧相位按 id 哈希（`525-540,1393-1443,1530-1536`） | 20 微立方 + 3 bg-line 已实现（`Canvas 603-700`）；motionActive gating 已实现（`472-489`）；弧相位哈希已实现（`CubeNode 150-155`） | 基本同源；背景立方体在当前 962 截图里偏淡但存在（底部暖 pool 可见） | 962 idle=0 / live=20；样张同 | **不改** | — |
| 10 | 密度/留白 | 7 节点时由公式得 k=1.45，内容 432×212（45%×45%）；但 64/72 chrome + terraces + pool + ribbon + 标签体系填充“结构感” | 962 实测内容 450×216（47%×46%），k=1.45，**几何上与样张等值**；空感来自：header 101 里三行文字、无 ribbon、无 terraces、仅 6 标签、无底栏控件 | “看起来空” ≠ fit 错；是**外壳信息密度 + 地面/标签层次**不足；且当前只有 7 节点 | 962：内容占 47%×46%；1600 推算 32%×29%（样张同值）。**要更满只能提高 maxK 或加节点，二者都不该在本轮做** | P1（感知） | 不新增“放大补丁”；先修 1/2/4/6，重新用**同数据**对拍 |

---

## 3. 两档量化表（962×601 / 1600×980）

> 样张 = 冻结公式在**同等 7 节点**下的推算值（`baseL=26`，全屏 pad 36，`.88`，clamp）；生产 962 = 实测 JSON；生产 1600 = 代码常量推算。尺寸“轮廓宽”= `1.732·L·k`；“box 宽”=`2.2·L·k`（生产 CubeSvg 视框，比轮廓宽 27%）。

| 指标 | 样张 962×601 | 生产 962×601（实测） | 样张 1600×980 | 生产 1600×980（推算） |
|---|---|---|---|---|
| header 高 | 64 | **101.2** | 64 | **101** |
| footer 高 | 72 | **26.1** | 72 | **26** |
| stage 高 | 465（安全区 441） | **474.0** | 844（安全区 844） | **853** |
| fit k | 1.45（clamp） | **1.45** | 1.70（clamp） | **1.70** |
| root 轮廓宽 / box | 83.5 / 106.2 | 83.5 / **106.2** | 98.0 / 124.5 | 98.0 / **124.5** |
| depth1 轮廓宽 / box | 69.9 / 88.7 | 69.9 / **88.7** | 81.9 / 104.0 | 81.9 / **104.0** |
| slot（叶间距） | 72.4 | **72.4** | 84.7 | **84.7** |
| depth gap（原点） | 122.5 | **122.5**（bbox 顶差 109.9） | 143.7 | **143.7** |
| 内容占屏（宽×高） | 45%×45%（7 节点） | **47%×46%** | 32%×29%（7 节点） | **32%×29%** |
| 常驻标签 | 0（非全屏）/ 7（全屏同构） | 0（紧凑）/ **6**（全屏） | 0 / 7 | 7（推算） |
| 底栏控件数 | 15+ | **4** | 15+ | 4 |
| 画布上 × 控件 | 0 | **6**（每个子节点常驻） | 0 | 6 |

**结论**：几何数值几乎逐项相等 → **不得改 `clusterIsoGeometry` / `clusterIsoLayout` / fit 常量**。差距集中在“外壳、相机交互、标签表现、地面/连线语义”。

---

## 4. 修复拓扑（建议 4 叶 + 1 串行前置）

> 原则：共享文件只能有一个写者；带组级契约（stage 高度/相机/标签坐标）的中层由同一所有者先定基线，再并行。

### 串行前置（必须先做，1 个叶）

**L0 `chrome-hud`（P0）**
- 写面：`ClusterTreeTrigger.tsx`、`ClusterTreeIso.tsx`、`ClusterTreeHud.tsx`
- 内容：去掉重复标题；落地 64px 双行顶栏（品牌/场景 chips/ribbon）+ 72px 双行底栏（筛选胶囊/6 桶/异常+N/治理/回执/缩放%/±/适配）；全屏开关移入顶栏；输出稳定的 stage inset 变量（top 64 / bottom 72）供 L1 使用。
- 先做的理由：它决定 stage 高度与安全区；L1/L2 的量化对拍都以新外壳为基准。
- 闭合判据（同数据 7 节点，962×601 与 1600×980）：`header=64±1`、`footer=72±1`；无重复“集群树”；DOM 计数：filter pills=6、cam controls=3、ribbon seg=7、footer chips≥4；截图 A/B。

### 并行阶段（L0 合并后）

| 叶 | 写面（唯一） | 内容 | 闭合判据 |
|---|---|---|---|
| **L1 `camera-canvas`（P0）** | `ClusterTreeCanvas.tsx`（含 Rails/ground/SolverRing 调用点） | 滚轮以指针为锚缩放、拖拽平移、±/适配/Esc；`data-camera-k` 与缩放%回传；点击按聚焦包围盒 `kfit` clamp 1.35~1.8，**320ms 后再开卡**；用 3 层 terraces + pool + G3 slot/soil 替换 SolverRing；rails 按 branch 上色 | 962/1600 两档：wheel 后 k 变化且指针锚点漂移 ≤2px；drag 后 tx/ty 变化；`适配` 回到 fit；Esc 回退一层；卡片出现时间 ≥320ms；`terrace=3`、`branch-a..d` 各≥1；截图 A/B |
| **L2 `labels`（P0）** | `LabelLayer.tsx`、`labelSolver.ts` | 10px 贴边、8 向候选 + rail、引线 ≤22px、pinned 虚线、A/B/C 三档、`异常+N`、非全屏 0 常驻 | 同数据全屏：标签数=min(预算,可见节点)、重叠=0、出界=0、最短间隙≥6px；非全屏常驻=0；`leaderMax≤22`（pinned 除外）；截图 A/B |
| **L3 `cube-parity`（P1）** | `CubeNode.tsx` | 移除/降级 SolverRing 导出（调用点由 L1 处理）；核对 running 扫光在右侧面、blocked 磨砂、failed/cancelled 真实缺角；不新增符号/图例 | 9 态样本 DOM：`rect=0`、`data-status-icon=0`；running sweep/arc=1；completed sweep/arc=0；截图对照 |
| **L4 `card-flow`（P1，可后置）** | `ClusterTreeCard.tsx`（如触碰 `Panel` 需另开串行） | 卡片信息重排（名称/状态词/上级/分支/耗时/工具/最后命令 + 输入/输出两收纳条），跳转真实子会话，终止入口只在卡内 | `compact_card.json` 三真保持；`父线程|证据|签名=0`；点击后卡在 320ms 后出现；截图 |

> **不要建空壳层**：L1 与 L3 若都只改一个文件，直接派叶，不设组 lead。真正的组级契约（stage inset + camera 状态）由 L0 一次性产出，L1/L2 消费即可。

---

## 5. 明确“不要改”的既有正确项（防过度重写）

1. **几何内核**：`ISO_SLOT_FACTOR=1.92`、`ISO_DEPTH_FACTOR=3.25`、`worldLOf=1.28/1.07/1.0`、`betaFor=1`（`clusterIsoGeometry.ts:17-53`）。
2. **相机 fit 公式与阈值**：`.88`、pad 36/28/48、`maxK 1.70/1.55/1.45`、`clamp 0.6`（`Canvas 323-341`）。
3. **立方体 token 与 9 态语法**：`G4_TOKENS`（`CubeNode 26-65`）、接地影/真实缺角/磨砂/扫光/单弧、`rect=0`、无状态图标。
4. **背景**：20 微立方 + 3 条 bg-line + idle/archive/reduced 全停（`Canvas 603-700,472-489`）。
5. **标签字体层级**：11.5/11/10.5、600/500/450、ink/ink-soft/muted、halo（`LabelLayer 643-668`）。
6. **聚焦/动画常量**：320ms、`cubic-bezier(.2,.7,.2,1)`、`prefers-reduced-motion` 全关。
7. **全屏语义**：打开面板即全屏、关闭复位 `data-fs`（`Trigger 376-380`）；不要退回 380px 小卡。

---

## 6. 尚未闭合 / 需要人类裁决

1. **同数据对拍夹具**：建议用冻结样张的 22 节点 `current` 数据注入生产（仅测试夹具，不进产品），或反向给样张喂 7 节点；否则“空/满”不可判定。
2. **外壳信息取舍**：样张顶栏的“非集群 / 大宽度”是样张演示场景，生产是否需要保留为真实入口，需人类裁决（本报告按“保留 chips 形态、真实场景可少”设计，不擅自删）。
3. **分支配色数据源**：生产 VM 是否已有 `branch` 字段可直接映射 A/B/C/D，需 L1 落地前确认；若无，不得伪造配色（先取 `clusterTree.ts` 分支根信息）。
4. **本轮不建议先做“相机/交互”而跳过 chrome**：相机控件在样张里就长在底栏；先做相机等于在旧外壳上再叠一套控件，下一轮 chrome 重构会二次返工。**建议顺序：L0 chrome → L1 camera + L2 labels 并行 → L3/L4。**

---

## 7. 复算命令（只读）

```powershell
# 生产 962 实测几何
Get-Content "D:\eureka_agent\test_reports\f27\r5\live\visual\after_fix_geometry.json" -Encoding UTF8

# 样张关键区（只读）
Get-Content "D:\eureka_agent\test_reports\f27\redesign\v10.3-frozen\index.html" -Encoding UTF8 |
  Select-Object -Skip 1149 -First 130

# 本报告图表
Get-ChildItem "D:\eureka_agent\test_reports\f27\r5\visual_gap\shots"
```

> 结论：**不建议重写几何/相机内核；建议先 chrome 重构（L0），再并行相机 + 标签（L1/L2）。** 当前 7 节点画面“空”主要是数据量与外壳/地面/标签层次不足，而非 fit 错误。
