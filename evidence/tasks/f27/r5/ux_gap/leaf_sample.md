# f27 R5 UX-gap — L-SAMPLE 叶报告（只读）

> 角色：L-SAMPLE（只读研究叶）｜日期：2026-10-24｜工作目录：`D:/eureka_agent`
> 只读连接：dev 已在跑（vite 5173 / CDP 9333 / api 23333；kernel 4096；bridge 8770）。未启动/停止任何进程；未改产品代码、`public/`、`.anchors/`、`.trae/specs/`、`current-note.md`、V10.3 冻结目录。
> 写面：本文件、`measure.json`、`shots/*.png`。
> 方法：CDP 9333 `Runtime.evaluate` + `Input.dispatchMouseEvent`（真实指针路径）+ `Emulation.setDeviceMetricsOverride`（1600×980，测后已清除）；样张数字为冻结文件公式推算（本叶未 headless 重渲样张）。
> 实测基线：窗口 962×601 dpr1.5，面板打开后 19 节点（root+18 子代理；12 个 depth1 + 6 个 depth2；15 叶），0 running → 动效 idle。

---

## 1. Sample exact behavior（逐项，带锚点）

### 1) 归档：**是场景标签，不是弹层**
- 样张顶栏是场景导航：`index.html:584-590`
  ```html
  <button class="scene-btn" data-scene-btn="archive" aria-selected="false">归档</button>
  <button class="scene-btn" data-scene-btn="idle" aria-selected="false">非集群</button>
  <button class="scene-btn" data-scene-btn="large" aria-selected="false">大宽度</button>
  ```
- 点“归档”= `setScene('archive')`（`index.html:3007-3013`）→ 整个 stage 换成 `#archiveView`（`index.html:615`），该视图是固定整页区：`.view{position:fixed;top:64px;bottom:72px;...}`（`index.html:210`），不是 popup、没有 backdrop、没有“取消归档”按钮。
- 归档内部自带返回出口：`<button class="btn primary" data-back-current>回到当前回合</button>`（`index.html:2120`，handler `index.html:2185`），外加顶部“当前”标签。
- 归档结构：pinned 当前回合卡（`index.html:2110-2124`）+ 历史日组/回合行（`index.html:2128-2165`）+ 回合拓扑图 modal（`index.html:770-783`）。
- `setScene('archive')` 同时把 `archiveView.hidden=false`、重建当前回合并 fit 相机（`index.html:2079-2088`）。

### 3) 全屏
- 两个入口：场景 chip“全屏”（`index.html:589`）与右上 primary `#fsBtn`（`index.html:593`）。
- 可见文案随状态切换：`$('#fsBtn').textContent=S.fs?'退出全屏':'全屏'`（`index.html:2028`，另见 `2808`/`2838`）。
- `enterFs` 保存相机/选中（`index.html:2805`）；`exitFs(true)` 恢复（`index.html:2825-2832`）。
- 退出路径：`Esc`（`index.html:3097`）、浏览器 `fullscreenchange`（`index.html:3081-3083`）、点击“退出全屏”。
- 全屏**不隐藏 chrome**：顶栏 64 / 底栏 72 仍在；仅 `body[data-fs=true] #govDock{display:none}`（`index.html:328-329`），即左侧治理 dock 默认收起。
- 归档/非集群视图拒绝进入全屏（`index.html:2796-2803`）。

### 5) 左上角标题
- 样张左上角就是 `Eukaryon` + `集群树 · V10.3 收敛`（`index.html:579-582`）：
  ```html
  <span class="brand-name">Eukaryon</span>
  <span class="brand-sub">集群树 · V10.3 收敛</span>
  ```
- `<=900px` 时 `brand-sub` 隐藏（`index.html:474-475`）。样张中没有第二处“集群树”标题。

### 6) 右下角：**样张没有“收起/展开”**
- 全文件 grep `收起|展开` = **0 命中**；grep `总节点|求解器|SOLVER` = **0 命中**。
- 样张右下角是相机仪表：`缩放 100% · 未选中` + `−`/`+`/`适配`（`index.html:672-677`，更新 `index.html:1228`）。
- 回合切换的样张方式 = 归档场景：pinned“回到当前回合”（`index.html:2120`）+ 历史回合行展开（`index.html:2134-2158`）+ `载入只读回放`（`index.html:2205-2208`，`openReplay` `2320-2334`）。不是“收起/展开”。

### 7) 回合缩略图
- `renderThumb(container,tier,nodes)`（`index.html:2238-2304`）：
  - 尺寸：M0 `196×66` / M1 `240×104` / M2 `560×280`（`index.html:2239-2241`；CSS `450-452`）。
  - 布局：`layoutMini` = DFS 叶序 x、父=子均值、`y=-depth`（`index.html:2223-2237`）。
  - 绘制：每个父子一条 `<line>`（`index.html:2269-2273`）+ 节点圆点（`2274-2280`）+ 基线（`2282`）+ 分支字母（`2283-2286`）；M2 另有异常编号（`2288-2297`）。
  - M0/M1 点击 → 打开 M2（`index.html:2300-2302`）。

### 8) 计数器（样张唯一口径）
- 顶栏 ribbon 7 段：本轮 / 回合 / 并行分支 / **规模** / 本轮耗时 / 治理摘要 / 焦点（`index.html:597-603`）。
- 底栏第一行：`#statusCounts` 6 个纯文字计数按钮（**没有“总计”项**，`index.html:1978-1981`）+ `异常 +N` + 标签信息 + `治理` + `回执`（`index.html:661-666`）。
- 底栏第二行：`#branchHealth` + `#scaleInfo`（`深 d · 宽 w · N 委派`）+ `#camInfo` + `−/+/适配`（`index.html:668-677`，写入 `1997-1998`）。
- 重复情况（样张自身）：`并行分支`（ribbon `599` + 底栏 `669`）与 `规模/委派`（ribbon `600` + 底栏 `670/1998`）各出现 2 处。**“总节点 / 求解器”样张没有**；总节点数的唯一来源 = 6 个筛选桶之和（样张不另印 total）。

### 9) 重置
- `resetAll()`（`index.html:3120-3134`）重建 current/large/idle 节点，清 `receipts/terminated/navCount/filter/anomalyOnly/fs/beforeFs`，退出浏览器全屏、关闭所有 overlay、清 drawer body、`setScene('current')`（→ 重算 baseL/layout + `fitCamera(false)`，即**相机也复位**），最后 toast “已重置样张”。

### 10) 背景动效
- 元素 `#bgFx`（`index.html:608`），CSS 仅在 live 时显形：`#bgFx{...opacity:0}` / `body[data-bg="live"] #bgFx{opacity:1}`（`index.html:526-528`）。
- `updateBgFx()`（`index.html:1393-1443`）：`live = !reduced && scene!=='idle'/'archive'/'replay' && sceneNodes.some(bucket==='running')`（`1394-1395`）；live 时生成 3 条 bg-line（`1413-1416`）+ 20 个微立方（`1417-1439`），否则清空 `bgSvg` 并置 `motionBgParticles=0`（`1398-1403`）。
- `prefers-reduced-motion` 下 `#bgFx{display:none}`（`index.html:568-570`）。初始 `data-bg="idle"`（`index.html:3148`）。

### 11) Hover 与 Click（样张的命中路径）
- 命中体 = SVG `<g class="node" data-node=...>` 内的**已绘制面**（`.node{cursor:pointer}` `index.html:104`；node markup `1566`）。没有 2.2L 透明外框。
- 指针下压时先记住节点：`press={... node:g?g.dataset.node:null}` 且 `treeSvg.setPointerCapture(...)`（`index.html:2891-2897`）；抬起时**不依赖 click 事件**，直接 `if(nodeId){handleNodeClick(nodeId)}`（`index.html:2907-2928`）。
- 点击 = `focusNode`：压相机栈 → 320ms 相机动画 → 动画结束后才 `openNodeCard(id)`（`index.html:2487-2515`，`2511-2513`）。
- Hover = `setHover` → 220ms 后 `showHoverCard`（`index.html:2465-2475`），卡片内容 runtime/tools/last（`2443-2454`），位置贴节点右侧（`2455-2463`）。
- 标签本身也是命中体：`labelLayer` 的 click 直接转 `handleNodeClick`（`index.html:903-906`）。

### 2) “集群/大宽度”按钮
- 样张只有 **“非集群”“大宽度”** 两个演示场景按钮（`index.html:587-588`），没有“集群”按钮。它们是样例夹具（`idle`/`large` 数据集），**属 dev-only affordance**。

### 4) 布局/求解器（样张公式）
- `slot = 1.92*baseL`、`gap = 3.25*baseL`、叶 DFS 铺开、父=子均值、`worldL = 1.28/1.07/1.0 * baseL`、`beta=1`（`index.html:1151-1177`）。
- `baseLFor`：idle 34；`<600` 18；`<900` 22；否则 26（large 22）（`index.html:1168-1173`）。
- `worldBBox`：宽 `1.732*wl`，上 `-(maxBeta+.55)*wl`，下 `.55*wl`（`1189-1199`）；fit 公式 `.88`、pad 36/28/48、maxK 1.70/1.55/1.45、clamp `.6`（`1257-1272`）。

---

## 2. Production actual behavior（逐项，file:line / 实测）

### 1) 归档 = 弹层 + 隐藏开关
- 顶栏“归档”tab 不是场景切换，而是**代理点击一个隐藏 toggle**：`ClusterTreeHud.tsx:284-291`
  ```tsx
  <SceneButton data-scene-btn="archive" aria-selected={archive ? 'true' : 'false'}
    onClick={() => clickPanelToggle('[data-cluster-archive-toggle]')}>归档</SceneButton>
  ```
- 真实 toggle 原在面板左上 `top:52px;left:7px`（`ClusterTreePanel.tsx:249-253`），但被 R5 全局样式强制隐藏：`[data-cluster-archive-toggle]{display:none}`（`ClusterTreeHud.tsx:237-240`），实测 rect `0×0`；打开后 `aria-expanded=true` 而顶栏 tab 仍 `aria-selected=false`、无 `active` class（实测）。
- 打开的是画布上的绝对定位**底部内联层**：`ArchiveInline`（`ClusterTreePanel.tsx:278-291`，`bottom:6px;left/right:6px;max-height:240px;z-index:7`），并被再抬到 `bottom:80px`（`ClusterTreeHud.tsx:241-243`）；实测 `746.7×240 @ (192.7,248.5)`（面板底 −80 −240）。**没有内部关闭/返回按钮**；唯一可见收纳路径 = 再点顶栏“归档”（代理那个 display:none 的 toggle）。
- 归档内容：M0 当前回合点阵缩略图 + “未归属回合节点” + 历史列表（实测 `historyCount=0` → “暂无历史回合”）+ M2 空态（“不把当前回合冒充历史”）。M1/M2 在生产**不可达**：Host 从未传 `archiveHistory`（`ClusterTreeTrigger.tsx:467-476`）。

### 3) 全屏
- **打开面板即自动全屏**：`ClusterTreeTrigger.tsx:374-379` `setClusterFs(true)`；卸载时清（`378`）。
- 可见按钮文案恒为“全屏”（`ClusterTreeHud.tsx:308-318`，文本 `全屏`），fs=true 时只有 `aria-pressed`/`title` 变；**可见文案从不写“退出全屏”**。
- 几何：`body[data-fs='true'] & {position:fixed;inset:0;width:100vw;height:100vh;z-index:2000}`（`ClusterTreeTrigger.tsx:564-578`）。
- 退出：顶栏“全屏”、`Esc`（`ClusterTreeCanvas.tsx:574-594`）、右上 `×`（关闭整个面板，不是退出全屏）。
- 相机：`fitCamera` 依赖 `fs`（`ClusterTreeCanvas.tsx:353-379`），进入/退出全屏都重新 fit；`exitFs` 不恢复进入前的相机/选中（对照样张 `2825-2832`）。
- 实测：打开后 `fs=true`；点顶栏“全屏”后 `fs=true`（文案仍“全屏”）；Esc 后 `fs=false`，面板回到 760 宽。

### 5) 左上角
- 当前源码只有一个品牌行：`Eukaryon` + `集群树 · V10.3 收敛`（`ClusterTreeHud.tsx:274-279`）；旧 PanelHeader/PanelTitle 已删（`ClusterTreeTrigger.tsx:146` 注释）。
- 实测 topbar 文本：`Eukaryon\n集群树 · V10.3 收敛\n当前\n归档\n...` —— **与样张 1:1**，没有第二处“集群树”。

### 6) 右下角“收起/展开”
- `ClusterTreeHud.tsx:547-549`：
  ```tsx
  <DismissButton data-cluster-iso-dismiss="true" onClick={onToggle}>{dismissed ? '展开' : '收起'}</DismissButton>
  ```
- `onToggle` 只做 `setDismissed(v=>!v)`（`ClusterTreeIso.tsx:220`），而 `dismissed ? null : <ClusterTreeCanvas/>`（`ClusterTreeIso.tsx:201-214`）→ **整个画布卸载**，留下空白 stage + 顶/底栏。
- 实测：点“收起”后 `[data-cluster-iso-stage]` 计数 0，按钮变“展开”；再点恢复。样张没有此控件。

### 7) 缩略图
- `ArchiveThumb`（`ClusterTreeArchive.tsx:125-170`）：
  - `cols = ceil(sqrt(count*2.2))`，cap 8；`rows=ceil(count/cols)`；所有节点按 `nodeIds` 顺序放进**均匀网格**；
  - 只画 `<polygon>` 菱形（状态色），**没有父子连线、没有 depth/branch 轴、没有布局求解器**；
  - 所有 tier 共用 `viewBox="0 0 240 104"`（`104-105,143`）。
- 实测 M0：19 个 polygon / **0 line** / **0 text** / 1 条 baseline path / `data-thumb-mark=20`；CSS 框 `196×66`，viewBox `240×104` → 等比 letterbox（scale 0.635，内容 152×66，左右各空 ~22px）。
- 对照样张 M0：`196×66` viewBox 与 CSS 同尺寸，DFS 叶序 + 父子线 + 基线 + 分支字母（§1-7）。

### 8) 计数器
- 顶栏 ribbon（`ClusterTreeHud.tsx:326-370`）：`本轮 19 节点 · 0 运行中`、`规模 18 委派 · 深 2 · 宽 15`、`治理 0` 等。
- 底栏（`ClusterTreeHud.tsx:488-553`）：`ClusterTreeStatsRow`（含 **`总计 18`**，`399-447`，`444-447`）+ `异常 +0` + `标签 7/14 · 异常 1` + `治理 0` + `回执 —` + 分支健康 + `深 2 · 宽 15 · 18 委派` + **`总节点 18`**（`527-529`）+ `全屏 开` + **`求解器 = 主会话根 · 18 子代理`**（`531`）+ `缩放 105% · 未选中` + `−/+/适配` + `收起`。
- 实测 18 这个数字出现在：ribbon 规模、`总计`、`总节点`、`求解器…18 子代理`、底栏 `18 委派`、6 个筛选桶之和 = **≥5 处**；样张同类信息为 2 处（ribbon 规模 + footer scale）且**没有总节点/求解器/总计**。

### 9) 重置
- `ClusterTreeHud.tsx:321-323`：`<SceneButton disabled title="样张「重置」为演示操作；生产不重置真实会话">重置</SceneButton>`。
- 实测 `disabled=true`；真实鼠标点击无任何变化（节点 19 → 19，无 toast）。
- 样张 reset 是完整演示复位（§1-9）。

### 10) 背景
- `ClusterTreeCanvas.tsx:783-811`：`motionActive = !reduced && !staticScene && runningNodes.length>0`；`bgLive=motionActive`；写 `body.dataset.bg/motionBgParticles`。
- `BackgroundFx` 仅在 `bgLive` 时挂载（`ClusterTreeCanvas.tsx:928`），20 个微立方 + 3 条线（`938-1032`），常量与样张同源（`BG_SIZES/BG_DURS`）。
- 实测当前：`bg=idle`、`motionActive=0`、`motionBgParticles=0`、`[data-bg-layer]` 未挂载（因为 19 节点全部 completed/unknown，0 running）。
- 运行态旁证：`fix_shots/after_chrome_962x601.png`（1 running）可见淡背景微立方（如左上、底部散点）；与样张 gating 相同。

### 11) Hover / Click（P0）
- 节点是 `NodeWrap` div：`width:0;height:0;position:absolute;left:x;top:y`（`ClusterTreeCanvas.tsx:1174-1183`），命中靠子级 `CubeSvg`（`CubeNode.tsx:197-198,242-248`，`2.2*L` 方框）。
- 节点点击只绑在 `NodeWrap onClick`（`ClusterTreeCanvas.tsx:224-227`）；没有样张那种“pointerdown 记节点 + pointerup 手动回调”的兜底。
- 但 Stage 在 pointerdown 时 `setPointerCapture`（`ClusterTreeCanvas.tsx:663-678`）：
  ```tsx
  panRef.current = {...};
  try { event.currentTarget.setPointerCapture(event.pointerId) } catch {}
  ```
  → pointerup/click 被重定向到 Stage；`handleStageClick`（`712-724`）看到 target 不是节点，按空白处理（fit/回退）。
- 实测（真实 CDP 鼠标输入，962 fullscreen，节点中心 114.7,293.8）：
  - pointerdown target = `polygon.iso-right`（node `…4ytwnr`）
  - pointerup target = `DIV[stage]`
  - click target = `DIV[stage]`
  - `[data-cluster-card]=0`，selected=[]，camera 仍 `k=1.05/fit`
  - 同一点用键盘 Enter（先 `node.focus()`）→ **card=1，camera k=1.38/focus 节点**（证明 handler 链本身正常，坏的是指针路径）
- Hover 实测：鼠标移到立方体中心 600ms → `[data-hover-card]=0`；移到该节点的文字标签 → `[data-hover-card]=1`（内容“运行 sleep 120 命令 / 已完成 / 运行时长 — / 工具量 — / 最后命令 —”）。
  - 生产 hover 卡只由 **Label 的 onMouseEnter** 打开（`LabelLayer.tsx:562-569`，220ms timer `509-517`）；节点 hover 只 setHoverId 让标签出现，**不直接出卡**。样张是节点 hover 直接出卡（`index.html:2465-2475`）。
- 次生命中问题：
  - 透明终止按钮：`ActionButton` 默认 `opacity:0` 但 `pointer-events:auto`（`LabelLayer.tsx:618-649`），实测 `14.5×15.7` 位于节点原点 `+(10,-30)`，`elementFromPoint` 在其中心返回 `BUTTON`（覆盖立方体右上）；点击同样被 capture 吃掉（modal 未开）。
  - 邻居命中框重叠：`CubeSvg` 框 64.2px vs 槽距 52.3px（962/k1.05）→ 重叠 11.9px；两立方体中心连线的中点 `elementFromPoint` = 后一个节点的 `svg`（空框），即视觉缝隙归邻居所有。

### 2) dev-only 场景按钮
- `非集群` / `大宽度` 仍在顶栏，但 `disabled`（`ClusterTreeHud.tsx:292-307`），title 明说“样张演示场景…不伪造”。无“集群”按钮。

### 4) 生产求解器
- 常量/公式与样张同源：`ISO_SLOT_FACTOR=1.92`、`ISO_DEPTH_FACTOR=3.25`、`worldLOf 1.28/1.07/1.0`、`betaFor=1`（`clusterIsoGeometry.ts:17-56`）；`projectClusterIso` DFS 叶 + 父均值（`130-202`）；fit `.88/pad/maxK/clamp`（`ClusterTreeCanvas.tsx:353-375`）。
- 唯一实现差异：样张 safe rect 先扣 12px 边距（`index.html:1212-1216`）；生产直接用 `stage.clientWidth/Height`。宽度受限时生产 k 大 ≤3%。
- 实测不均匀：depth1 12 个兄弟的间距序列 = `1×6, 1.5, 2, 2, 1.5, 1` 槽（962 实测 52.3/78.5/104.7 px；1600 实测 84.86/127.29/169.72 px），stdev/mean = 0.31~0.35，min/max = 0.50。depth2 6 个节点完全均匀（stdev 0）。

---

## 3. Diff table

| # | 样张期望（锚点） | 生产实际（file:line / 实测） | 判定 |
|---|---|---|---|
| 1 | 归档=场景标签，整页切换，自带“回到当前回合”（`index.html:585-586,615,2120`） | 顶栏 tab 代理 display:none 的 toggle，弹出底部内联层（`bottom:80`，实测 746.7×240）；无内部关闭；tab 无 active 态（`Hud:237-243,284-291`、`Panel:146-165,249-291`；实测） | **P1**（交互模型不符） |
| 2 | 仅“非集群/大宽度”演示场景（`index.html:587-588`） | 同样两个按钮仍随包发布，只是 disabled（`Hud:292-307`） | **P1**（应删，不应 ship） |
| 3 | 全屏显式进入，按钮文案“退出全屏”，Esc 退出，退出恢复相机（`index.html:2028,2805,2825-2832`） | 开面板自动全屏；按钮恒显示“全屏”；退出重新 fit，不恢复相机（`Trigger:374-379`、`Hud:308-318`、`Canvas:353-379`；实测） | **P1** |
| 4 | 同视口同节点数下几何一致（§4） | 公式一致；1600/19 节点逐项相等；差异仅来自拓扑（1/1.5/2 槽） | **P1（均匀性）/ 求解器=no-diff** |
| 5 | 左上只有 `Eukaryon / 集群树 · V10.3 收敛`（`index.html:579-582`） | 完全相同（`Hud:274-279`；实测 topbar 文本），无第二处“集群树” | **no-diff** |
| 6 | 无“收起/展开”；右下是缩放 % + −/+/适配；回合导航在归档（`index.html:672-677,2120`） | “收起/展开”卸载整个画布（`Hud:547-549`、`Iso:201-214`；实测 stage 消失） | **P1** |
| 7 | M0/M1 = DFS 拓扑缩略：边+节点+基线，尺寸精确（`index.html:2223-2299`） | 均匀网格菱形点阵，无任何边；单一 240×104 viewBox 塞进 196×66（`Archive:125-170`；实测 19 polygon/0 line） | **P1（H3 confirmed）** |
| 8 | 6 筛选桶（无总计），total 只隐含在桶和里；规模在 ribbon+footer 2 处（`index.html:1978-1981,1997-1998`） | 18 出现在 总计/总节点/求解器/18 委派×2/桶和 ≥5 处（`Hud:399-447,527-531`；实测） | **P1** |
| 9 | 重置=完整演示复位（含相机）（`index.html:3120-3134`） | 按钮 disabled，title 明说生产不重置；点击无反应（`Hud:321-323`；实测） | **P1（死控件）** |
| 10 | 仅 running + 非 idle/archive/replay 时有背景（`index.html:1394-1395`） | gating 完全相同；当前 0 running → 0 粒子；运行态截图可见淡背景 | **no-diff / 运行态 undecidable** |
| 11 | 节点 hover 出卡；点击 320ms 聚焦后开卡；标签也可点（`index.html:2465-2475,2487-2515,903-906`） | 真实鼠标点击全部被 Stage pointer capture 吃掉（pointerup/click→Stage，card=0）；立方体 hover 无卡（仅标签 hover 有卡）；键盘 Enter 正常（`Canvas:663-678,712-724,224-227`、`LabelLayer:562-569`；实测） | **P0** |

---

## 4. Geometry measurements（同视口 / 同节点数）

> 样张 = 冻结公式推算（§1-4）；生产 = 实测 DOM（CDP）。"silhouette" = 可见立方体轮廓宽 `1.732*worldL*k`；生产 `[data-cluster-node] svg` 框宽 = `2.2*worldL*k`。可见缝 = 槽距 − 轮廓宽。

| 指标 | 样张 954×597 / 7 节点 | 生产 954×597 / 7（既有 probe） | 样张 962×601 / 19（15 叶） | 生产 962×601 / 19 | 样张 1600×980 / 19（15 叶） | 生产 1600×980 / 19 |
|---|---|---|---|---|---|---|
| k | 1.45（clamp） | **1.45** | 1.0201 | **1.05** | 1.70（clamp） | **1.70** |
| 槽距 slot | 72.38 | **72.39** | 50.92 | **52.3** | 84.86 | **84.86** |
| depth1 轮廓宽 | 69.87 | **69.86** | 49.15 | **50.6** | 81.92 | **81.91** |
| 可见缝（depth1） | 2.51 | **2.53** | 1.77 | **1.70** | 2.95 | **2.95** |
| depth1 间距序列 | —（6 叶均分） | — | 1/1.5/2 槽 | **52.3/78.5/104.7** | 1/1.5/2 槽 | **84.86/127.29/169.72** |
| depth1 间距 stdev / min-max ratio | — | — | — | **22.1 / 0.50** | — | **33.18 / 0.50** |
| depth2 间距 | — | — | 1 槽 | **52.3（stdev 0）** | 1 槽 | **84.86（stdev 0）** |
| 生产 svg 命中框宽 | (1.732L) | 83.55 / 69.86 | — | 76.7 / 64.2 / 60.0 | — | 124.45 / 104.04 / 97.24 |
| 相邻命中框重叠 | 0 | 0 | — | **11.9（d1）/ 7.7（d2+）** | — | **19.1 / 12.4** |

补充（compact 760 面板 / 962 窗口）：生产 `k=0.83`、slot `41.34`、轮廓 `39.9`、可见缝 `1.44`；样张 760 视口规则（`baseL=22`）推算 `k=0.947`、slot `40.0`、轮廓 `38.6`、缝 `1.4` → **绝对值差 ≤3.5%**（production 用 window 宽 962 取 baseL=26 的偏差被更低的 k 抵消）。

**结论**：同视口、同节点数下，间距/尺寸与样张公式**逐项相等**（1600 两者都 clamp 到 1.70）；962 差 2.9%（样张先扣 12px 安全边距）。"巨大差距"不是求解器差异，而是**拓扑**：生产的 depth1 是 12 个同级子代理（9 叶 + 3 个各带 2 个 depth2 子节点），父=子均值把这 3 个放在半槽位，导致 1/1.5/2 槽的洞；样张 current 的 depth1 只有 3 个分支根，天生间距 3.5/4 槽，看不到这种混排。

---

## 5. Hypothesis tests

### H1（间距）：**公式相同；不是求解器 bug**
- 常量与公式逐项同源：`clusterIsoGeometry.ts:17-56,130-202` ↔ `index.html:1151-1177`；fit `ClusterTreeCanvas.tsx:353-375` ↔ `index.html:1257-1272`。
- 唯一差异项：样张 safe rect = `innerWidth-24 / innerHeight-64-72-24`（`index.html:1212-1216`）；生产用 `stage.clientWidth/Height`。宽度受限时 k 相差 ≤3%（962：1.05 vs 1.020）。
- 用样张公式套生产拓扑：15 叶 → `spanX=747.06 world`，962 下 `k=1.020`，与生产 1.05 一致；1600 下两者都 clamp 1.70。**逐项数值见 §4。**
- 可见“不均匀”是 `parent = mean(children)`（样张 `index.html:1160` / 生产 `clusterIsoGeometry.ts:180`）作用在“9 个叶子兄弟 + 3 个有 2 子的兄弟”上的必然结果；样张演示数据没有这种混排。**改求解器常量不能解决**；若要均匀，需给 depth1 每个兄弟预留整数槽（布局变体），属产品取舍，不是 parity 修复。

### H2（点击/悬停）：**P0 成立；根因 = Stage pointer capture 重定向，不是 overlay 遮挡**
- 观测动作自检：面板 `[data-cluster-tree-panel]=1`、`[data-cluster-node]=19`、`[data-label]=7`；立方体中心 `elementFromPoint` 命中**本节点已绘制 polygon**（不是 overlay）→ 观测有效。
- 真实鼠标序列（CDP `Input.dispatchMouseEvent`）：`pointerdown → polygon[node]`、`pointerup → DIV[stage]`、`click → DIV[stage]`；`[data-cluster-card]=0`、相机不动。→ **点击确实没发生**（不是“看不到卡”）。
- 机制：`Stage.onPointerDown` → `setPointerCapture`（`ClusterTreeCanvas.tsx:663-678`）把后续 pointerup 重定向到 Stage；click 的 target 变成 down/up 的最近公共祖先 = Stage；`handleStageClick`（`712-724`）把它当空白点击。节点 `onClick`（`224`）永远不触发。
- 反证：同节点 `focus()` + Enter → card=1、k 1.05→1.38。**handler 链是好的，坏的是指针路径**；`element.click()` / 键盘 / 既有 `compact_card.json` 的“点击成功”都绕过了 hit-test → 假绿。
- 悬停：立方体 hover 只让 `hoverId` 变化（标签出现），卡片只在 **Label** hover 220ms 后出现（`LabelLayer.tsx:509-517,562-569`）。样张节点 hover 直接出卡。→ “悬停根本没有”在立方体上是真的。
- 次生：透明终止按钮（14.5×15.7，opacity 0，pointer-events auto）在立方体右上抢 hit-test（实测 `elementFromPoint=BUTTON`）；2.2L 命中框使相邻节点重叠 11.9px，缝隙中点归属后一个节点（实测 gap hit = 邻居 svg）。两者都不是主因，但会加剧“点不准”。

### H3（缩略图）：**成立；实现不是拓扑**
- 生产 `ArchiveThumb` 是**网格打包**：`cols=ceil(sqrt(count*2.2))`、`cellW=(240-24)/cols`、`radius=min(cellW,cellH)*.26`（`ClusterTreeArchive.tsx:136-140`），按 `nodeIds` 顺序 row-major 摆放，只画 polygon；**不调用任何布局/相机/求解器，无父子边**。
- 实测 M0：19 polygon / 0 line / 0 text，viewBox 240×104，CSS 196×66 → letterbox。
- 样张 `renderThumb` 用 `layoutMini`（DFS 叶序/父均值/depth 轴）+ 每父子 `<line>` + 圆点 + 分支字母，且 M0 viewBox=CSS=196×66。→ 不是“缩略图 k 被 clamp/VM 过期”，而是**从未实现拓扑绘制**。
- M1/M2 在生产不可达（`archiveHistory` 从未传入，实测 history 0）；同一 `ArchiveThumb` 代码路径，缺陷同源。

---

## 6. Instrument self-check log

| 检查 | 结果 |
|---|---|
| 面板真打开 | `[data-cluster-tree-panel]=1`；打开方式 = trigger dispatch click（DOM 复核） |
| 锚点命中 | topbar 1 / bottombar 1 / stage 1 / nodes 19 / labels 7 / bg particles 0 |
| 观测动作发生（H2） | 立方体中心 `elementFromPoint` 19/19 返回同一 `[data-cluster-node]` 的 polygon 或该节点 svg 框 |
| 真实指针 | CDP `Input.dispatchMouseEvent`：down=polygon[node]、up=stage、click=stage；card 0 |
| 反事实/正对照 | 键盘 Enter（同节点）= card 1 + 相机聚焦 1.38 → 证明 handler 链完好 |
| Hover 正对照 | 立方体 hover=无卡；标签 hover=有卡（同一节点） |
| 几何自检 | 生产 962 k=1.05 / 1600 k=1.70；slot 实测 52.3 / 84.86，与 `1.92*26*k` 相符 |
| 缩略图自检 | `[data-thumb="M0"]` 存在，polygon 19、line 0、viewBox 240 104、CSS 196×66 |
| 归档自检 | `[data-cluster-archive-inline]=1`（746.7×240），隐藏 toggle `display:none`，tab `aria-selected=false` |
| 复位 | 测后已关闭面板（`panel=0, fs=false`），未重启任何进程；1600 覆盖已 `clearDeviceMetricsOverride` |
| 截图 | `shots/live_panel_open.png`、`live_after_click_cube.png`、`live_after_click_label.png`、`live_archive_open.png`、`live_after_dismiss.png`、`live_fs_toggled.png`、`live_compact_962.png`、`live_1600x980.png` |

---

## 7. Undecidable / 边界

1. **item 10 运行态背景**：当前会话 0 running，无法在不改变会话（发 prompt / 拉子代理）的前提下观测 live 粒子；代码 gating 与样张逐行同源，运行态截图（1 running）可见淡背景。判“no-diff + 运行态不可判定”，不伪造。
2. **item 7 M1/M2 运行时**：生产 Host 从未传 `archiveHistory`（实测 history 0），M1/M2 不可达；缺陷由 M0 + 同一 `ArchiveThumb` 代码判定。
3. **样张本叶未 headless 重渲**：样张数字为冻结文件公式推算；样张作者已有 `evidence/preflight.json` 的 headless 证据，本叶未复跑（避免新起浏览器/文件系统夹具）。
4. **观感级“空/满”**：截图与数值都在案；同视口同节点数数值一致（§4），“巨大差距”的感知部分来自比较基线（样张 1600 vs 生产 962、样张 22/95 节点 vs 生产 19 节点），无法给出人眼感知度量。
5. **compact 760 的 baseL 口径**：生产按 `window.innerWidth`（962）取 26，样张按视口取（760→22）；本叶只量化（≤3.5% 绝对值差），是否改为按面板宽取值属产品裁决。

---

## 8. 复算入口

```powershell
# 原始数值（本叶）
Get-Content "D:\eureka_agent\test_reports\f27\r5\ux_gap\measure.json" -Encoding UTF8

# 生产：pointer capture / 节点 onClick / Stage click
Select-String -Path "D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeCanvas.tsx" -Pattern "setPointerCapture|handleStageClick|onClick=\{handleActivate\}|width: 0" 

# 生产：隐藏归档 toggle / 弹层
Select-String -Path "D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreePanel.tsx" -Pattern "data-cluster-archive-toggle|ArchiveInline|top: 52px"

# 生产：缩略图网格
Select-String -Path "D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeArchive.tsx" -Pattern "Math.sqrt|THUMB_WIDTH|viewBox"

# 样张：命中交接 / 归档场景 / 缩略图
Select-String -Path "D:\eureka_agent\test_reports\f27\redesign\v10.3-frozen\index.html" -Pattern "press=\{x:e.clientX|data-back-current|layoutMini|Math.min\(\(safe.w-2\*pad\)"
```

> 结论：**唯一 P0 = item 11（真实鼠标点击全失效，H2 已证；悬停只在标签上出卡）**；item 1/3/6/7/8/9 为 P1 交互/信息/实现缺陷；item 5/10 与样张无差异（5 的文案本就在样张里；10 是 idle 设计内静止）；item 4 的求解器与样张同源，均匀性差异来自“12 个同级子代理 + 父均值”的拓扑，不是公式。
