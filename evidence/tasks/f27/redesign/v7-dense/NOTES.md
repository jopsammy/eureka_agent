# v7-dense · 仪表密林 / 高密度审阅（配方 C）

> 日期：2026-10-22　性质：**第二轮 divergent 样张 C**（单文件、无 CDN/构建/外部字体）。
> 边界：只写 `test_reports/f27/redesign/v7-dense/`；未修改生产代码、`public/`、dev/核/桥。
> 输入：`design/baseline.md`（D-01~D-18）、`design/variants.md §1 C`、`geometry.md`、`motion-labels.md`、`interaction.md`、`design/acceptance.md`、人类反馈 `20261022_模块0_f27集群树视觉交互重构.md §七`。
> 产物：`index.html`、`NOTES.md`、`evidence/preflight.json`。

---

## 1. 一句话主张

**密度是可读性的一种**：宁可少一点立体戏剧性，也要在 96 节点 / 1100px 下把异常与结构一眼看完。
实现上押三件事：**G2 实心矮立方体**（β=0.52，竖直棱 + 接触影必须成立）、**D1 默认零循环**（只在 focus/selected 局部 D2）、**全屏标签单一预算公式 + 异常/焦点强留**（maxFull=64，墨迹 ≤5.5%）。

---

## 2. 如何打开 / 操作

- 直接双击 `index.html`（`file://`，无外部请求）。
- 顶栏左侧：`当前 / 归档 / 空闲 / 大规模` 场景；右侧 `全屏`（F）、`墨/砂`（T）。
- 画布：滚轮缩放（0.6–2.4）、拖拽平移、单击节点 = 选中 + 自动聚焦 + 节点卡；双击 = 聚焦整棵分支；Esc / 点空白 = 回退；`0` = 适配。
- 底栏：状态语法条（6 桶 + 非零子态）、`标签 N/预算 · 聚合 +N`、`k`、`归档`、`回执`、`图例 ?`。
- 全屏：标签按求解出现；全屏时治理 dock 收起，底栏出现 `治理 9` chip；退出后标签归零、镜头恢复。
- 终止：节点卡 → `终止` → 选范围 / 理由（3 预设 + 自定义 + 无理由）→ 确认；回执抽屉显示 A/B 完成 + C 终止。**没有第二次确认**。

---

## 3. 密度策略（不堆料）

1. **主体 = G2**：`new Set([...document.querySelectorAll('[data-node]')].map(n=>n.dataset.geom))` 在 large@1600 为 `["G2"]`；只有 L≥28 才出现 G1。
2. **按屏幕边长 L 切 LOD，不按节点数**：
   - `L≥34` → G1 `full`（β=0.85，3 条倒角，9 态）
   - `28≤L<34` → G1 `compact`（1 条倒角，9 态）
   - `18≤L<28` → G2 `compact`（β=0.52，1 条倒角，6 桶）
   - `13≤L<18` → G2 `tiny`（0 倒角，6 桶）
   - `L<13` → 只聚合 **completed 叶**（异常永不聚合）
   - `β<0.45` 无例外（G1/G2 固定 0.85/0.52；本稿无 G3）。
3. **每个场景一个世界单位**：current 22、large 20（仅影响初始缩放落在哪个 LOD；G1/G2 阈值与视觉语法不变）。这不是两套视觉，而是同一渲染器在不同屏幕尺寸下的同一降级。
4. **布局**：深度纵向（4.0U/层）、叶槽横向（2.0U）、分支车道横/纵错位（0.5U/0.55U）；根/分支根/叶三层体量 1.12/1.06/1.0。96 节点只画 3 条层台 + 深度刻度，不画 96 个台。
5. **材质**：3 个面色 token + 4 个状态通道；分支色只在边线 / 角点 / 分支根字母；无渐变、无 `drop-shadow`、无模糊、无大面积 gloss。节点内 **`<rect>` 数 = 0**。
6. **实心三件套**：竖直棱（实测 `|Δx|=0`）、侧面明暗、接触影（紧影 + 散影；`[data-role=contact]` 每节点恰好 1 个，中心到底面中心 0.17L）。G2 矮但不薄。
7. **上下栏只留高价值读数**：ribbon 7 段（本轮/回合/分支/规模/耗时/治理/焦点，1280 以下按需隐藏）、20px 异常条、底栏状态句 + 密度/标签/镜头 + 4 个入口。没有常驻说明卡、没有 onboarding 遮罩。

---

## 4. 6 桶 / 9 态如何降级（明确口径）

| 场景 | 屏幕 L | geom/lod | 可见状态粒度 |
|---|---|---|---|
| current@1600 | ~40 | G1 full | **9 态**（内芯/切口全套） |
| current@1100 | ~30 | G1 compact | **9 态** |
| current@380 | ~13 | G2 tiny | **6 桶**；hover/selected 升 9 态 |
| large@1600 | ~23 | G2 compact | **6 桶**；hover/selected 升 9 态 |
| large@1100 | ~16 | G2 tiny | **6 桶**；hover/selected 升 9 态 |
| large@380 | 12 | G2 tiny + 聚合 | 79 绘制 / 17 completed 叶聚合；异常不聚合 |

- **6 桶签名**（不靠颜色）：`requested` 面 α0.22 + dotted core-outline；`running` 内芯 `fill`；`blocked` split 2 半 + 中缝；`completed` 无 core/无 cut；`terminated` 无 core + cut；`unknown` 缺右面 + α0.30。
- **failed / cancelled 永远形状可分**：failed = 裂缝 + 崩口；cancelled = 过顶面右角竖直切面。**这一条不随 LOD 降级**（6 桶之外仍保留终止形状差异）。
- **hover / selected 给 9 态**：`data-detail="1"`，spawning → `core=rising`，settling → `core=settling`，requested → `core=outline`，blocked → 两半 split（`data-core-gap=1.6`），failed/cancelled → fracture/shear。L3 状态镜同时给出该桶 3 个兄弟态。
- **requested 非实心**：面 α0.22、core 虚线、接地影虚线。`confirmed_at=null` 的未确证节点保持原状态，只加 `[data-term-unconfirmed]` 虚线菱形（large 场景内置 1 个 fixture）。

---

## 5. 全屏标签（唯一算法）

- **预算**（与 `acceptance.md §2.3` 同式）：
  ```
  usableH = stage.h − 64 − 72
  area    = stage.w × usableH
  areaBudget = floor(area × 0.085 / 1680)
  occBudget  = visible ≤ 32 ? visible : ceil(visible × 0.5)
  cap        = clamp(24, round(64 × sqrt(area / 1312000)), 72)
  B = min(cap, occBudget, areaBudget)
  k<0.55 → B=min(B,12); k>1.6 → B=min(cap,B+4); B=max(4,B)
  fullscreen: budget = max(B, |forced|)
  面板（非全屏）: budget = 0；只允许 hover/selected/focus + 最近 3 祖先（≤4）
  ```
  `maxFull=64`。实测：1600 全屏 38/48、1280 26/48、1100 21/34、380 面板 0/0。
- **强留**：hover(100000) > selected(97000) > focus(95000) > 根/分支根；depth≤2 的 blocked/terminated 全部强留；depth>2 前 12；超出 → 顶栏 `异常溢出 +N`（可点筛选，不静默丢失）。实测 forced=15、`forcedMissing=0`、overflow=+5。
- **排序**：运行最久前 4 → 分支根/根 → 浅层关键 → 其余 running → requested → completed（非分支根不常驻）；迟滞 +800；平局按 depth/id 显式比较。
- **放置**：障碍 = 节点 **DOM 实测 bbox（含环/接触影/字母）**、安全区、上下栏、治理 dock、hover/节点卡/图例托盘、已放标签；候选 R/L/T/B/RT/RB/LT/LB；节点边缘到标签 ≥6px；不压任何节点（含自己的）。引线只在离立方体 >10px 时画，截到 26px。
- **稳定性**：无心跳重解；hover/selection 立即、数据变化 80ms、缩放/平移停止 140ms、聚焦 tween 结束一次；成员集合不变时 `data-label-revision` 不递增。
- **视觉**：A 11px/600、B 10.5/500、C 10/450；无底板、无圆角、无阴影；3px 同舞台色 halo；文字前的状态符号是**形状**（● ‖ ╱ ◇ – ○），不是状态色点——标签只承担“谁”。图例折叠触发是**立方体字形 + ?**（不是“图例”两个字，也不是色块/色点）；展开托盘 9 个 22px 立方体行。
- **C 层**：`k>1.2` 且预算富余时出现；实测全屏缩放探针 k=1.459 → tiers `A29 / B5 / C6`，`geoms=["G1"]`。
- **异常/焦点强留**：不因碰撞静默丢弃；放不下先降短名，再钉到 HUD 条带（`data-label-pinned`）。

---

## 6. 交互 / 回合 / 治理 / 终止

- **点击**：单击 = 选中 + 320ms 自动聚焦（`cubic-bezier(.2,.7,.2,1)`，目标落在安全区 55%/50%）+ 节点卡（跳转会话 → / 详情 / 终止）。**没有“聚焦”按钮**。双击 = 聚焦整棵分支（pointerup 双点兜底：镜头移动后第二下落在空白也能识别）。拖拽 6px 不聚焦；滚轮后 250ms 内只选中；Esc/空白回退（280ms，相机栈 8）。
- **跳转会话**：节点卡主按钮；保存 `ReturnAnchor`（k/tx/ty/selected/focus/turnKey/nodeId），进入只读会话视图（`[data-nav-path]` 根→…→目标，`[data-return-cluster]` 返回）；返回不重跑聚焦动画。hover 卡与缩略图不出现跳转。
- **终止**：范围 `subtree`（默认）/`node`（叶子隐藏范围 + 孤儿警告），后果预览来自 VM；理由 3 预设 + 自定义（空值禁用）+ 不提供理由；**无二次确认**；提交中全禁用；幂等（提交中/完成后不再发）。回执只走 `tool_result`：A/B 完成 + C 终止三条独立回执，`user_messages_added=0`、`parent_interrupted=false`、`delivery=tool_result`、`evidence≥2`、无理由 `reason_code=text=null` 且 `confirmed_at!=null`。未确证（`confirmed_at=null`）节点保持原状态 + `[data-term-unconfirmed]`，不显示“人类终止”。
- **回执抽屉**：三徽标 + A/B/C 卡片 + 事件流（白名单）+ 原始 JSON；C 卡片 `[data-receipt-kind="task_terminated"]`。
- **回合归档**：`turnKey` 贯穿画布/行/缩略图；当前回合钉住卡（LIVE / 摘要 / 分支完成度 / M0 / 回到当前回合 / `[data-unassigned-count]`）粘在滚动区顶部；8 个历史回合 / 4 个日期组（今天默认展开）；行展开含状态桶、分支完成度、治理摘要、M1、`载入只读回放` + 禁用跳转（`aria-disabled=true`）。历史只读：`[data-readonly=true]`、无终止、跳转禁用。
- **缩略图**：M0 196×66（≤1280 → 158×56）/ M1 240×104（≤1280 → 190×92）/ M2 560×280。只画结构 + 状态 + 异常；**无 `[data-node]`、无 `[data-label]`、无缩放/拖拽**；分支根字母；M0/M1 异常角标（红点），M2 编号 1~8 与右侧补注**同一排序**（终止 > 阻塞 > 请求 > 深度）；省略 = `data-thumb-omitted` + 图外 `+N`（t5 大样本：M1 60/140 +80，M2 120/140 +20）。整图点击 → M2；M2 `载入只读回放`。
- **治理**：折叠 dock 四字段（治理 9 · 运行 3 · 阻塞 1 · 最深 3 层），业务/治理分列；展开三族 Geass → Homura → GN-004（9 成员），成员点击只读详情、默认不发导航；`[data-gov-node]=0`，画布只允许 ≤8 个盾形 `[data-gov-anchor]`（实测 7）；全屏 dock 隐藏，底栏 `治理 9` chip 打开只读 dock。
- **主题**：`sand` 默认、`ink` 切换；同 DOM / 同布局 / 只换 token。
- **场景**：current（23）/ archive / idle（1，0 委派/0 治理/0 回执）/ large（96，深 6 宽 28）/ fullscreen（large 全屏）；`replay` 只读回放。

---

## 7. 偏离基线的取值（允许分歧，已登记）

| 项 | 本稿取值 | 说明 |
|---|---|---|
| 体量策略 | **G2 主体**（β=0.52）；G1 仅 `L≥28` | variants §1 C 允许的“体量策略”分歧；D-05 的按 L 切换原则保留 |
| LOD 阈值 | G1 `≥34` full / `≥28` compact；G2 `≥18` compact / `≥13` tiny；`<13` 聚合 | C 稿的“G2 到 28px”取值 |
| 动效 | **D1 默认 0 循环**；仅 focus/selected 的 running 局部 D2（core + ring 呼吸、全屏父→子边流） | C 配方；空转 preflight `infinite=0, rAF=0` |
| 标签 | `maxFull=64`、墨迹上限 5.5%、A/B/C 三层、C 仅 `k>1.2` | C 配方 |
| 面板标签 | 默认 **0**；hover/selected/focus 链 ≤4 | D-10 |
| 场景单位 | current 22 / large 20 | 让 current 近看落 G1、large 落 G2；同一 LOD 语法 |
| 主题 | `sand` 默认 + `ink` 可切 | D-12 |
| 全屏 | `data-fs` 模式（不调用原生 Fullscreen API） | acceptance 允许；`nativeFallback=true` |
| 标签量 | 1600 全屏 38/48、1280 26/48、1100 21/34 | 低于预算；碰撞与墨迹双约束下的实际值 |

**未偏离的红线**：投影数学（1.732 顶面、竖直棱）、`[data-node] rect=0`、requested 非实心、failed/cancelled 形状可分、标签无底板、终止不注入父会话、6 桶/9 态映射。

---

## 8. 保留的 V4 细节

ribbon 7 段 + 底栏计数/镜头/回执入口；缩略扩补图 M0/M1/M2 + 当前钉住 + 按日归档 + 只读回放；终止弹窗（范围 / 理由 / 后果预览）与回执抽屉（三徽标 + 原始 JSON）；A/B 完成 + C 终止并存；治理 dock 四字段 + 三族展开；双主题同布局；全屏快照恢复（镜头 / 标签 / 治理开合；选中在退出时清空以保标签归零，见 §10）；fit/zoom/pan。

---

## 9. 机判锚点（已实现）

节点 `[data-node]`、`data-state`(9)、`data-bucket`(6)、`data-geom`(G1/G2)、`data-geom-version="f27-cube-1"`、`data-lod`、`data-body-ratio`、`data-z`、`data-terrace`、`data-turn-key`、`aria-label`、`data-detail`、`data-parent`、`data-branch-root`、`data-anomaly`。
面 `[data-face=top|left|right|bevel-nw|bevel-ne|bevel-front|core-top|core-side|cut|chip|ring|symbol]`、`[data-core]`、`[data-cut]`、`[data-core-gap]`、`[data-role=contact]`、`[data-role=contact-ambient]`。
标签 `[data-label]`、`data-label-count/budget/forced/forced-missing/overflow/ink-ratio/revision/tier/forced/pinned/anchor/bucket`、`[data-hover-field]`(3)、`data-visible-nodes`。
图例 `[data-legend-item]`、`data-legend-item` 内 `[data-face]≥3`、`[data-role=swatch]=0`、`aria-expanded`、`aria-pressed`。
缩略图 `[data-thumb]`、`data-thumb-tier/nodes/anomalies/omitted/total`、`[data-thumb-node]`、`[data-thumb-letter]`、`[data-anomaly-index]`、`[data-thumb] [data-node]=0`。
镜头 `data-cam-k/tx/ty`、`#camWorld` transform。
动作 `[data-node-card]`、`[data-jump-session]`、`[data-detail]`、`[data-terminate]`、`[data-nav-path]`、`[data-return-cluster]`。
终止 `[data-term-modal]`、`[data-term-scope]`、`[data-term-reason]`、`[data-term-consequence]`、`[data-term-unconfirmed]`、`#termConfirm`。
回执 `[data-receipt-kind="task_terminated"]`、`data-receipt-delivery`、`[data-receipt-badge]`。
治理 `[data-gov-dock]`、`[data-gov-field]`(4)、`[data-gov-family]`(3)、`[data-gov-member]`(9)、`[data-gov-node]`(=0)、`[data-gov-anchor]`(7)。
回合 `[data-turn-key]`、`[data-readonly]`、`[data-unassigned-count]`、`[data-date-group]`。
全屏/运动 `data-fs`、`data-motion-active/breathing/flow/particles`、`data-idle-static`。
`data-iso` 不单独设；顶面 4 点可直接复算比例。

---

## 10. 未做 / 已知不足（诚实清单）

1. **shift/ctrl 多选未实现**：只抑制聚焦，不维护多选集合。
2. **面包屑未实现**：聚焦回退靠 Esc / 空白 / `0` 适配；相机栈（深度 8）本身已实现。
3. **节点被移除 → 聚焦父节点**未实现：样张为静态夹具，无 live 移除路径。
4. **一次性动效未播放**：spawning 700ms / settling 420ms / succeeded 240ms / blocked 双拍属于“状态变化时”；样张不做 live 状态迁移，D1 默认保持静止。hover/selected 的 9 态是静态形态 + L3 兄弟态。
5. **C 的 `parent.turn_state` 恒为 `continued`**：未构造“父回合已结束”的 not_active 分支。
6. **回执的 `promptCalls=0` 是样张内 mock 计数**（无网络、无核/桥）；不是真实核运行期测量，真实父消息差集需在 f27 生产验收中跑。
7. **`NAVIGATE_SUBAGENT` 为 mock**：只累计 `window.__navEvents` 并显示 `navChain`；未接真实事件总线。
8. **全屏用 `data-fs`**，不调用 `document.requestFullscreen()`（`nativeFallback=true`）；因此 acceptance 的 `fullscreenElement` 为 false 属预期。
9. **归档“载入更早”未实现**：固定 8 个历史回合 / 4 个日期组。
10. **M1/M2 节点最小间距未做碰撞求解**：用采样上限 + 均匀槽位；t5 140 节点 → M1 60/140、M2 120/140，省略量显式。M0/M1/M2 的图内异常编号与右侧列表已对齐（同一排序）。
11. **380 面板**：宽树被裁剪（k 下限 0.6），可拖拽平移；面板常驻标签为 0；large@380 聚合 17 个 completed 叶（异常不聚合），所以 `[data-node]` 为 79 而 VM 总数 96。
12. **标签 C 层只在 `k>1.2` 出现**：1600 全屏默认 k=1.163 只有 A/B；缩放/聚焦到 k>1.2 后出现（preflight 的 zoomProbe：k=1.459，C=6）。
13. **引线在实践中很少出现**：标签落在节点 DOM bbox 外 6px，离立方体本体通常 ≤10px，因此多数不画引线；只有更远的落点才画 6–26px 短线。
14. **标签放置的文本高度估计（18/16px）比实际行高保守**；墨迹面积用真实 DOM rect 回填 `data-label-ink-ratio`（实测 3.7%），裁剪时用保守估计作为安全余量。这是“预算 + 安全余量”，不是两套预算公式。
15. **全屏退出清空 selected**（保留镜头/焦点概念但关闭卡片），以严格满足“退出 200ms 内标签归零”；这与 V4 的“恢复选中”是取舍。
16. **红色/绿色语义**：failed 锈红裂缝、cancelled 暗锈竖切；ink 主题下红色对比经过人工检查，但未做正式 4.5:1 机测。
17. **RED 先证**：`preflight.json` 的 `redGreen` 是**反事实求值**（同一判据下故意断言错误，确认真实页面为假），不是独立的 16 条两跑脚本；未执行的项见 `knownNotRun`。机器绿 ≠ 人类批准。

---

## 11. 机器预闸结果（`evidence/preflight.json`）

- 方法：Chrome headless（CDP）+ `file://`；5 场景 × 4 视口 = 20 run；DOM/CSSOM 断言 + 截图非空方差 + rAF 探针。
- 结果：**19 PASS / 0 FAIL / 0 UNDECIDABLE / 1 NA**（`fullscreen@380`，`panel-viewport: no fullscreen surface`）→ `playable: true`。
- 关键实测：
  - `node.rectCount=0`、`zInversions=0`、`isoMaxDev≈0`、`vertEdgeMax=0`、`bevelBad=0`、`bodyRatioFloorOk=true`。
  - `labelOverlaps=0`、`labelNodeOverlaps=0`、`outOfStage=0`、`pointerEvents=none`。
  - 全屏 1600：`38/48`、forced 15、`forcedMissing=0`、ink 3.68%、overflow +5；1280 `26/48`；1100 `21/34`；380 面板 `0/0`。
  - `infinite=0`、`rAF500ms=0`、`particles=0`；`idle` 1 节点且全静止；`reduced-motion` 0。
  - 全屏退出：标签 17ms 归零、镜头 delta 0。
  - 终止探针：无理由 `reason_code/text=null + confirmed_at + evidence=2`；自定义 `human_note` 原文；subtree `affected=["C2"]`；未确证→节点保持 running + marker；A/B/C = `task_result/task_result/task_terminated`。
  - 无 console/pageerror、无外部资源请求、无页面溢出（1600/1280/1100/380）。
- 复算方式：`preflight.json` 内每个 run 都含 `stage`、`camera`、`label`、`motion`、`instrument` 与 `issues`；`redGreen` 记录 20 条反事实/正向判据。要重跑机器预闸，按 `acceptance.md §2` 的字段从 DOM 复算；本样张不依赖任何构建。

> 机器绿 ≠ 人类批准；本稿仍可能在“密不密、G2 是否够实心、6 桶是否够用、1100 是否可用”上被人类否决。Directions C 的价值就在于把这些问题逼到台面上。
