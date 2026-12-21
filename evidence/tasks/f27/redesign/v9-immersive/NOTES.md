# v9-immersive · F2 沉浸融合 / 夜间观察舱

> 产物：`test_reports/f27/redesign/v9-immersive/index.html`（单文件、`file://` 双击可开，无 CDN / 无构建 / 无外部资源）
> 说明：本文件　证据：`evidence/preflight.json`（20 条 run + 交互流程 + RED/GREEN）与 `evidence/shots/`
> 日期：2026-10-22　配方：**F2 沉浸融合**（`design/variants.md §2 F2`）
> 性质：**只读样张**。未修改生产代码、未修改 `public/`、未启动 dev / 核 / 桥；所有语义为固定 mock，不是生产契约。
> 本轮补齐：人类第二轮「图例两者都要重做」→ L1 状态语法托盘 + L3 状态镜；默认主题改为暮色暖褐 `ink`（保留暖砂切换）；D3 粒子开关可见且默认关。

---

## 0. 一句话

**以 B 的温度为底、A 的立方体几何为骨、V3 的信息设计为思想**：默认就是暮色暖褐的“夜间观察舱”，同时保留暖砂切换；有呼吸、有流动、有温度，但每个动效只回答一个问题，标签是贴地墨字而不是卡片，任何装饰都不承担状态。

---

## 1. 沉浸与朴素的边界

### 1.1 沉浸（做了什么）

| 项 | 取值 | 它回答的问题 |
|---|---|---|
| 温度 | `ink` = **暮色暖褐（默认）**（stage `#1C1611` / top `#5F4B38` / left `#3B2E24` / right `#261C15`）；`sand` 为可切换的暖砂，不是深青太空 | 这是夜间观察舱，不是太空仪表盘 |
| 地面 | 一层**静态**暖色地面光池 + 等轴测网格；全屏 320ms 淡入后静止 | 光只交代“地”，不做环境循环 |
| 几何 | 真等轴测实心立方体 G1 主体；G2 tiny 降级；G3 只给根 + 分支根 + 焦点链（≤9） | 实体感来自三面明暗 / 倒角 / 接地影，不靠发光 |
| 动效 | D2 默认：running 呼吸 + 父→子线流；blocked 一次性双拍；一次性五档；D3 粒子显式开关 | 谁活着 / 谁向谁传 / 谁卡住 / 刚刚变了什么 |
| 标签 | 贴地墨字 + 短引线；全屏按预算求解，异常/焦点/祖先/分支根强留 | “这个节点是谁”，不承担统计 |
| 交互 | 点击 = 自动 320ms 聚焦 + 节点卡（跳转会话 / 详情 / 终止） | 先看近，再决定去哪 |

### 1.2 朴素（明确不做）

- **不做**轨道 / 星座 / 星点 / 扫描线 / 大光晕 / 旋转弧 / 旋转主星布局；V3 只吸收“形 + 色 + 动 + 恰当文字”的信息设计，不吸收空间形式。
- **不做**常驻环境呼吸、全树光晕、逐节点 blur、`drop-shadow` 卡片投影。
- **不做**独立色块 / 色点 / 胶囊图例条；底栏只保留状态句与计数（同源立方体字形）。**L1 状态托盘**按需从「立方体 glyph + ?」入口打开（9 态 / 6 桶、名称 + 计数 + ≤18 字定义、点选筛选 / Esc 关闭）；**L3 状态镜**在 hover 卡与节点卡内出现（当前态 + 同桶兄弟态 + 6 桶归属）。两者与主树共用 `cubeGlyphSVG` / `f27-cube-1` 几何，不是第二套图例。
- **不做**标签底板、圆角、阴影、白 halo；标签只有文字 + 同底色 halo + 引线。
- **不做**药丸节点、节点内 `<rect>`、白描边。
- **不做**长期遮挡的说明卡；hover 增量固定 3 项，全屏固定在左下观察位，不跟着鼠标跑。

---

## 2. 立方体几何 / 九态

- 正交等轴测：`sx=(X−Z)·cos30°`、`sy=(X+Z)·sin30°−Y`；顶面菱形 1.732:1；左右竖直棱同 x。机测 `isoRatioMaxDev=0`。
- 节点 DOM 只用 `polygon / path / ellipse`；**节点内 `<rect>` = 0**；无白描边、无药丸。
- G1 full（`L≥22`）/ G1 compact（`17≤L<22`，1 条前倒角）/ G2 tiny（`13≤L<17`，β=0.52）/ `L<13` 聚合 completed 叶。
- **G3**：根 + 分支根 + 焦点链，总数 ≤9（实测当前 4、大规模 5、深层聚焦最大 9）；β 按生命周期 0.40/0.55/0.75/1.00；根与分支根有插槽 + 2 条短根须；深层焦点链只换 G3 体量，不画浮空插槽。
- 九态四通道：`core`（outline/rising/fill/settling/split）、`cut`（fracture/shear/open/chip）、面 alpha、接地影；颜色仅低饱和辅助（running 琥珀 / blocked 灰紫 / terminated 锈红）。
- 状态语法调用同一 `cubeGlyphSVG`：底栏 12px、L1 托盘 22px、L3 当前态 20px / 兄弟态 12px / 6 桶 10px；所有项 `data-geom-version=f27-cube-1`，`[data-role=swatch]=0`。
- `failed`（裂缝 + chip）与 `cancelled`（竖切，顶面 5 点）是两种物理叙事；`requested` 空壳 + 虚线核心；`unknown` 缺右面 + 断影。

---

### 2.3 状态语法（L1 / L2 / L3，本轮重做）

- **默认**：不出现独立色块图例条；底栏只保留状态句与计数（12px 同源立方体），没有 `[data-role=swatch]`。
- **L1 状态托盘**：底栏「立方体 glyph + ?」入口（`[data-role=state-tray-trigger]`）→ 9 态 / 6 桶；每项 22px 立方体 + 名称 + 计数 + ≤18 字人话定义；点状态筛选、再点取消、Esc 关闭。
- **L3 状态镜**：hover 节点后悬浮卡出现 `[data-state-mirror]`（当前态 + 同桶兄弟态 + 6 桶归属）；点击节点后同一镜面进入节点卡。只展开当前桶，不并列 9 态。
- **同一几何**：底栏 / 托盘 / 镜面全部由 `cubeGlyphSVG` 绘制，与主树共用 `f27-cube-1` 与九态 core/cut；没有色块 / 药丸 / 第二套图例。
- **主题与粒子**：默认 `ink`（暮色暖褐），可切 `sand`（暖砂）；D3 粒子开关可见、默认关，显式开启 ≤6 粒、>60 节点自动关。
- **实测**（`evidence/preflight.json`）：托盘 9 项 / 6 组、最小面数 6、`swatches=0`、定义最长 9 字；`running` 筛选 17/23 → 再点归零 → Esc 关闭；hover 与节点卡镜面均出现；1600 / 1100 开托盘 `docOverflow=false`；默认 `theme=ink`。

## 3. 全屏标签（F2 的克制重点）

### 3.1 预算与实测

- 单一预算函数（`computeBudget`）：`area/occ/cap` 三约束；`maxFull=44`；**F2 策略上限 = 20**（`data-label-cap=20`）；`innerWidth<1200` 收至 16；`budget=max(B, forced)`。
- 1600×980 / 96 节点全屏：**19/20**（pinned 4，异常 +0，墨迹 2.1%）
- 1280×900 / 96：**20/20**（pinned 0，异常 +0，墨迹 3.1%）
- 1100×760 / 96：**15/16**（pinned 7，异常 +0，墨迹 3.4%）
- 三档均：标签两两重叠 0、标签压节点 0、出界 0、`pointer-events:none`、`exitLabelCount=0`（200ms 内）。

### 3.2 强制集合

1. hover / selected / focus / focus 祖先链；
2. **depth≤2 的 blocked/failed/cancelled 全部**；
3. depth>2 异常前 12（大样本 mock 共 12 个异常，全部落在预算内）；
4. 分支根（它回答“这条枝属于谁”）。

放不下时：先短名 → 就近边缘 → 顶/底 rail `pinned`；**不静默丢弃**。大样本 1600 有 4 条、1100 有 7 条被钉住，均带极淡虚线（`data-pinned-leader=1`）指向节点。

### 3.3 形态

- 贴地墨字：A 12px/600、B 11px/500、C 10.5px/450；3.5px 同底色 halo；0.75px 引线、端点 1.5px。
- **不是卡片**：无底板、无圆角、无阴影；标签 `pointer-events:none`。
- 分支根可读短码？本稿统一用贴地全名，不使用侧面铭牌（二选一，保持一致）。
- 非全屏：默认 **0 标签**；hover 出 1 条 + 恰好 3 个 `[data-hover-field]`（运行时长 / 工具量 / 最后命令）；focus 链 ≤4。
- 底栏：`标签 N/预算（上限20） · 聚合 +N · 异常 +N · 墨迹 x%`。

---

## 4. 动效预算（每个动效只回答一个问题）

| 动效 | 参数 | 回答 | 实测 |
|---|---|---|---|
| running 呼吸 | 3.2s，opacity 0.55→1，相位按 id 错开；≤20 | 谁活着 | current 4 / large 8 |
| 父→子线流 | 2.0s / 12px，仅 running 边；≤24 | 谁在向谁传 | current 3 / large 8 |
| blocked 双拍 | 进入时 2×120ms，**一次性**，之后静止 | 谁卡住 | 一次性，无循环 |
| spawning / settling / succeeded / failed / cancelled | 700 / 420 / 240 / 240 / 200ms 一次性 | 刚刚变了什么 | 播完 remove，不排队 |
| D3 粒子 | 显式开关；≤6 粒 / 30fps；>60 节点自动关；页面隐藏即停；只在 running 边；终态无粒子 | 用户主动要求“看得更流动” | 开启后 3 粒；large 96 自动关 0 |
| 镜头 | 聚焦 320ms / 回退 280ms / 适配 320ms；`cubic-bezier(.2,.7,.2,1)` | 我正在看哪里 | 点击 320ms 内到位 |
| 全屏 | 进入 320ms 淡入一次；之后只保留 running 相关 | 模式切换 | `exitLabels=0`，camDelta 0 |

- **idle 全静止**：`infinite=0`、`rAF500ms=0`、标签 0、零呼吸/零线流。
- `prefers-reduced-motion`：强制 D1，循环 0，粒子 0，一次性压到 0.001ms。
- 无环境循环、无自动旋转/漂移/视差。

---

## 5. 交互 / 终止

- 单击节点 = 选中 + **320ms 自动聚焦** + 节点卡；卡内主按钮「跳转会话 →」、次「详情」、危险「终止」。**没有「聚焦」按钮**。
- 双击 = 聚焦整棵分支；拖拽 = 平移不聚焦；滚轮 = 缩放，250ms 内点击只选中；空白 = 关卡拉回一级；Esc 分层关闭。
- 跳转会话：模拟 1 次 `NAVIGATE_SUBAGENT`（`navChain=R/A/A1/A1a`），返回恢复相机（实测 `camDelta=0`），不重跑聚焦动画；历史/回放禁用。
- 终止范围：`subtree` 默认 / `node`（叶子隐藏范围）；后果预览从 VM 实时计算（B1 子树实测 3 个运行中；C 子树 0 运行 + 1 阻塞 + 1 请求 + 1 完成保留 + 1 阻塞保留）。
- 理由：**方向不对了 / 证据不够，没法确认 / 我不需要了 / 计划变了 / 其他原因（≤120 字）/ 不提供理由（人类终止）**；理由未选或自定义为空时确认禁用；无二次确认。
- 回执：A/B `task_result completed` + C `task_terminated` 三条并存；`delivery=tool_result`、`renderer_visibility=hidden`、`user_messages_added=0`、`parent_interrupted=false`、`promptCalls=0`、父会话 `role=user` id 差集=0；无理由 = `reason_code=null` + `reason_text=null` + `confirmed_at` + `evidence=2`。
- **未确证模拟**（样张开关）：`confirmed_at=null` ⇒ 节点保持原状态、`[data-term-unconfirmed]` 出现、不显示「人类终止」、也不是 timeout/error。
- 历史只读：归档/回放无终止入口；回放节点卡跳转 `aria-disabled=true`。

---

## 6. 回合归档 / 缩略扩补图 / 治理

- 一次发送 = 一回合（`turnKey=ses_root187#round_msg_2041`）；当前回合钉住卡（LIVE / #187 / 标题 / 提示词 / 分支完成度 / M0）；按日折叠（今天展开，昨天 / 10-20 / 10-19 折叠）；行展开 M1；M1/M0 → M2。
- M0 196×66（≤1280 → 158×56）/ M1 240×104 / M2 560×280；**`[data-thumb] [data-node]=0`、M0/M1 无标签、无缩放/拖拽/导航**；M2 只给异常编号 1–8 + 右侧补注；历史只读。
- 治理：主画布 0 治理节点，只有 ≤8 个 10px 盾形锚点；右下 dock 折叠 4 字段；展开 Geass → Homura → GN-004 三族 9 成员；点击成员只读详情 + 「定位业务父节点」；业务/治理计数分列；全屏 dock 隐藏，底栏 `治理 N` chip。
- 场景：current 23 / archive / idle 1 / large 96 / fullscreen（large 全屏）；1600/1280/1100 全屏均可进入；380 面板 NA（无全屏面）。

---

## 7. 偏离基线 / 配方的取值（显式登记）

| # | 偏离 | 理由 |
|---|---|---|
| 1 | **全屏标签硬上限 20**（配方 F2 `maxFull=44`，基线默认 48）；`innerWidth<1200` 收至 16 | 本轮人类明确要求“1600 大样本目标常驻 ≤20”；预算仍是单一公式，只在末尾加策略上限，`data-label-cap` 暴露 |
| 2 | 大样本异常数 = **12**（5 阻塞含 C / 3 失败 / 4 取消） | 让全部异常能在 ≤20 标签内强留（无 HUD 溢出）；这是 mock 数据设计，不是验收阈值 |
| 3 | 钉住标签带**极淡虚线长引线**（1600 max 271px / 1100 max 351px） | 密度兜底；不让顶部 rail 被读成“图例条”。正常标签引线仍 ≤26px；`leaderMaxPx` 记录的是 pinned 例外 |
| 4 | 归档为**全屏视图**，不是右侧抽屉 | 沿用 V5 稳定骨架；缩略图仍 ≤M2、不随全屏放大、历史只读 |
| 5 | 380 面板 current / large **聚合 completed 叶**（18/80 drawn；+5/+16 aggregated） | D-13；异常/running/requested/unknown 永不聚合 |
| 6 | 未确证终止是**样张开关**（弹窗内 checkbox） | R5 需要可操作入口；生产不提供该开关 |
| 7 | **已加入 L1 状态托盘 + L3 状态镜**（本轮补齐）；默认仍不常驻 9 态图例条，只保留 L2 状态句 / 计数与「立方体 glyph + ?」入口 | 人类第二轮明确「图例两者都要重做」：节点几何与状态语法一起重做；托盘/镜面共用主树立方体几何，避免回到色块图例 |
| 8 | D3 只在 ≤60 节点可开（current 23）；large 96 自动关 | 配方 F2 明确 >60 自动关；当前场景是粒子演示面 |
| 9 | 默认 `ink`；全屏保持 ink，退出恢复进入前主题（若此前切到 `sand` 则恢复暖砂） | D-12 的“全屏/夜间第二主题”具体落法；默认态也已调整为暮色暖褐，与 V8 暖砂明确区分 |
| 10 | 一次性动效用 opacity 过渡，不改几何拓扑 | 保证“没有动效也能读”；几何形态本身就是静态状态语法 |

---

## 8. 机判锚点（已做 / 未做）

### 已做

- 节点：`[data-node]`、`data-state`(9)、`data-bucket`(6)、`data-geom`、`data-geom-version="f27-cube-1"`、`data-lod`、`data-body-ratio`、`data-z`、`data-terrace`、`data-depth`、`data-branch`、`data-turn-key`、`data-core`、`data-cut`、`aria-label`。
- 面：`top / left / right / bevel-nw / bevel-ne / bevel-front / core-top / core-side / chip / cut`、`[data-role=contact]`；节点内 `rect=0`。
- 标签：`[data-label]`、`data-label-count`、`data-label-budget`、`data-label-cap`、`data-label-tier`(A/B/C)、`data-label-forced`、`data-label-pinned`、`data-label-overflow`、`data-label-ink-ratio`、`data-leader-max`、`[data-hover-field]`（恰好 3）。
- 图例：`[data-legend-item]` ×6，每项 ≥3 个面；`[data-role=swatch]=0`；`aria-pressed` 筛选可逆。
- 缩略图：`[data-thumb]`、`data-thumb-tier`(M0/M1/M2)、`data-thumb-nodes`、`data-thumb-anomalies`、`data-thumb-omitted`、`[data-anomaly-index]`、`data-readonly`。
- 镜头：`[data-cam-world]` transform、`data-cam-k/tx/ty`。
- 动作：`[data-node-card]`、`[data-jump-session]`、`[data-detail]`、`[data-terminate]`、`[data-nav-path]`、`[data-return-cluster]`。
- 终止：`[data-term-modal]`、`[data-term-scope]`、`[data-term-reason]`、`[data-term-consequence]`、`[data-term-unconfirmed]`、`#termConfirm`。
- 回执：`[data-receipt-kind="task_terminated"]`、`data-receipt-delivery`、`[data-receipt-badge]`。
- 治理：`[data-gov-dock]`、`[data-gov-field]`(4)、`[data-gov-family]`(3)、`[data-gov-member]`(9)、`[data-gov-node]`(0)、`[data-gov-anchor]`(4–5)。
- 回合：`[data-turn-key]`、`[data-readonly]`、`[data-unassigned-count]`。
- 全屏 / 运动：`data-fs`、`data-motion-active`、`data-motion-breathing`、`data-motion-flow`、`data-motion-particles`、`data-motion-variant`、`data-idle-static`、`data-aggregated-count`、`data-g3-count`、`data-hover-id`。

### 未做 / 部分

1. **L1 状态托盘 / L3 状态镜已实现（本轮补齐）**：托盘 9 态 / 6 桶、22px 同源立方体、定义 8–9 字；镜面在 hover 卡与节点卡内出现（当前态 + 同桶兄弟 + 6 桶归属）。仍保留 L2 状态句；默认不常驻 9 态名称。
2. **`data-label-revision` / 140ms 成员冻结读数**：未暴露；求解只在事件点触发（数据变化 / hover / 镜头停止 / resize / 全屏），但没有 revision 计数与“同输入 10 次求解”的机测。
3. **`spawning` / `settling` 的几何形变**：只有 opacity 一次性；core 的 rising/settling 是静态形态（没有 700/420ms 的 height 动画）。
4. **RED 先证**：`redGreen` 记录的是“反事实断言不成立”的观察（v5 口径），不是 16 条真正抛出 `AssertionError` 的独立 RED 套件。
5. **灰度机测**：九态的结构签名以 DOM/data 属性表达，但本稿没有跑“转灰度后 6 桶两两不同”的截图灰度测试。
6. **生产真实链路**：全部是固定 mock；`user_messages_added=0` / `promptCalls=0` 是样张内模拟值，不是核/桥/Cherry 实测。

---

## 9. 机器预闸结果

运行：

```powershell
python D:\eureka_agent\test_reports\f27\redesign\v9-immersive\evidence\preflight_runner.py
```

结果（`evidence/preflight.json`）：

- **20 runs：19 PASS / 0 FAIL / 0 UNDECIDABLE / 1 NA**（`fullscreen@380`，`panel-viewport: no fullscreen surface`）
- `playable: true`；1600/1280/1100/380 全场景 `docOverflow=false`；`console=0`、`pageerror=0`、`externalRequests=0`
- 全屏标签：1600 大样本 **19/20**、1280 **20/20**、1100 **15/16**；pinned 4/0/7；overlaps / nodeOverlaps / outOfStage 全 0；墨迹 2.1% / 3.1% / 3.4%
- 全屏退出：`exitLabelCount=0`、`labelExitMs=200`、`cameraRestoreDeltaPx=0.0`、`nativeFallback=false`
- 动效：current `breathing=4 / flowing=3`；large/FS `breathing=8 / flowing=8`；`particles=0`（默认）；idle `infinite=0 / rAF500ms=0`；D3 开启 3 粒；large 96 自动关
- 几何：`rect=0`、`isoRatioMaxDev=0`、`zInversions=0`、G3 4/5（聚焦最大 9）、非 G3 body ratio ≥0.52、G3 ≥0.75
- 归档：M0/M1/M2 均存在；`[data-thumb] [data-node]=0`、thumb labels=0、readonly=true；M2 `anomaly-indexed=4`
- 交互 flows：终止（有理由/无理由/未确证）、跳转（1 次、camDelta 0）、归档 M1/M2、D3 开关/自动关、全屏标签上限，均见 JSON
- `redGreen`：11 条（running≠completed / requested≠completed / rect=0 / thumb 隔离 / idle 静止 / G3≤9 / 全屏≤20 / D3 默认关 / **默认 ink + 粒子开关可见且默认关** / **托盘共用立方体几何且 swatch=0** / 未确证保持原状态）
- 状态语法：L1 托盘 **9 态 / 6 桶**（`swatches=0`、`geom=f27-cube-1`、定义 ≤9 字）；点选 `running` 过滤 17/23、再点归零、Esc 关闭；L3 状态镜 hover 与节点卡均出现（同桶兄弟 3、6 桶归属 6、当前桶 1）；1600 / 1100 开托盘 `docOverflow=false`
- 主题 / 粒子：默认 `theme=ink`；`#particleBtn` 可见且 `aria-pressed=false`、默认 0 粒；显式开启后 3 粒、`motionVariant=D3`

> 机器绿 ≠ 人类批准；样张绿 ≠ 生产绿。R1 状态真相 / R2 终止语义 / R3 回合 / R4 视觉仍未因本样张闭合。

---

## 10. 已知不足（如实登记）

1. **1100 全屏有 7 条强制标签被钉在顶部 rail**（1600 是 4 条），带极淡虚线；它们不是“贴地”形态，而是密度兜底。若人类不接受，优先减少大样本异常数或扩大 1100 的可用画布，而不是偷偷撤掉异常。
2. **钉住引线长度 >26px**（1600 271px / 1100 351px），与“短引线”口径有偏差；正常标签仍 ≤26px。`leaderMaxPx` 会显示这个值，不应误读为全部标签。
3. **1100 标签只有 15 条**；因为 12 个异常 + 分支根全部强留，且大样本树很密，剩余预算只能放少数非异常。看起来会比 1600 更“空”，这是强留异常的代价。
4. **L1 托盘 / L3 状态镜的可发现性仍依赖 glyph 入口**：默认不常驻 9 态名称，第一次使用需点「立方体 glyph + ?」；这是对「所有图例都不好」的克制取舍。若人类认为入口太弱，可提高入口对比度，但不恢复常驻色块图例条。
5. **全屏大样本是 96 节点的宽树**，不是 V6 那种更松的 4 分支布局；1100 下仍是密集网格。若人类觉得“像墙”，应调整 mock 布局而不是加标签。
6. **D3 粒子只在 current（23 节点）可演示**；large 96 按配方自动关，粒子按钮在大规模下是 disabled 状态。
7. **未确证终止是样张开关**；生产必须由 `confirmed_at` 的真实缺失触发，不能提供一个“模拟未确证”按钮。
8. **归档是全屏视图，不是抽屉**；若生产坚持“归档抽屉 + 全屏不常驻缩略图”，容器需要再改一轮。
9. **380 面板聚合完成叶**：current 18/23、large 80/96；底栏显式 `聚合 +N`，不是静默隐藏。
10. **`redGreen` 不是 16 条真实 RED 套件**；它只证明反事实断言不成立，没有逐条保存 `AssertionError` 栈。
11. 暗色下 `cancelled` 暗锈红与 `blocked` 灰紫的对比未做灰度/色盲机测；形态（竖切 vs 双竖条 + 缺口）承担了区分，但仍建议人类重点看这一对。
12. 全部语义为固定 mock；`promptCalls=0`、`user_messages_added=0` 是样张值，非生产证据。
13. **状态镜只展开当前桶**：为避免变成第二套大图例，L3 只显示当前态 + 同桶兄弟态 + 6 桶归属（小立方体）；完整 9 态在 L1 托盘里按需查看。
14. **托盘筛选是样张视觉筛选**：点状态只改节点透明度，不改 VM / 计数；底栏计数仍是全量。生产接入需补真实筛选器与契约测试。

---

## 11. 文件与边界

- `index.html`：单文件自包含；无外部图片、字体、CDN、fetch；`file://` 可开。
- `NOTES.md`：本文件。
- `evidence/preflight.json`：20 runs + 12 条 flows（含状态托盘 / 状态镜 / 1100 托盘 / D3 默认态）+ redGreen；`evidence/shots/`：20 张场景图 + 交互流程截图（新增 `flow_state_tray.png` / `flow_state_mirror.png` / `flow_state_tray_1100.png`）。
- `evidence/preflight_runner.py`：预闸复算脚本（Playwright，`file://`，headless；截图方差为真实像素标准差）。
- 未改动：生产代码、`public/`、`.trae/rules/`、模块目录、参考仓。

**一句话边界**：这是 F2 配方的可试玩样张，用来裁决“暮色暖褐是否有温度但不花、全屏 19/20 标签是否既不满也不空、D3 是否值得留、立方体是否立得住”；不是 f27 生产实现，也不是 R1–R4 的闭合证据。
