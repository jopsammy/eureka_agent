# R15.5f · B1 静态路径图：`commit` 打点之后、longtask 结束（`t_ui`）之前的候选工作

> 角色：**B1 叶（只读静态路径图）**。本文件只交「候选清单 + 排除项 + 需授权清单」，**不作判定**（判定权在本中层 / GN-004 / 人类）。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`：**先布探针后判定**；探测候选不写成结论；红归因锚三件套；无证据处标 `当前不可判定`。
> 输入：`test_reports/r15_5f/CONTRACT.md §1.2`、`test_reports/r15_5f/analysis/pre_marks.md`（R15.5e A_clean 6/6 valid）、`test_reports/r15_5e/_harness/probe_r155c.py`、`modules/模块12/**`、`cherry-studio-v1.9/**` 只读。
> 只读复算：见 §7。**未运行新 case、未起 dev、未改产品代码 / 四锚 / public / current-note。**

---

## 0. 本图观测窗口的精确口径（先钉事实，避免把投递点当写入点）

D_DOM 观测窗口 = `commit` 打点 → `t_ui`（同一 longtask 末）。三处关键口径：

| 事实 | file:line | 说明 |
|---|---|---|
| `commit` 打点 = 宿主 `useLayoutEffect` 内的 `f02Mark('commit', tid)` | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:1604-1617`（`f02Mark('commit')` 在 `:1607`，`f02Seq('commit')` 在 `:1608`） | layout effect 在整个 commit 的 mutation + 子 layout effect 之后运行（React 子先父后） |
| `vm` = 同文件更早 `useEffect` 的 `f02Mark('vm', tid)` | `ClusterTreeTrigger.tsx:1600-1603`（`f02Mark('vm')` 在 `:1602`） | passive effect 首打点 |
| `t_ui` = **MutationObserver 回调里** `performance.timeOrigin + performance.now()` | `test_reports/r15_5e/_harness/probe_r155c.py:974-983`（`OBS_MULTI`：`new MutationObserver(chk)`，回调内 `t.flips[id]=now()`），读取在 `:1626` / `:1669` | **MO 回调是 microtask**，在 JS 栈清空（当前 longtask 结束）时投递；故 `t_ui` ≈ 该 longtask 末，**不等于属性实际写入时刻** |
| `f02Mark` / `r12Mark` 均 **first-write-wins** | `cherry-studio-v1.9/src/renderer/src/services/subagent/f02Probe.ts:38`；`modules/模块12_集群树可视化/src/domain/r12Marks.ts:23` | 同一 `stage+id` 只记首次 ⇒ **第二次 commit 的 `commit`/`vm`/`label_layout` 不会被现有 6/6 证据捕获** |
| A_clean 臂 **N++ = OFF** | `test_reports/r15_5f/_harness/run_r155c.py:727`（`--arm __eureka_r13_nplus=off`） | 下方所有「OFF 路径」即本次实测路径 |

> **推论（仍是候选，非结论）**：`t_ui` 是 MO 投递点，因此「`commit→t_ui` 125–229ms」**不能直接证明**终态属性在 commit 之后 125ms 才写；它只证明「commit 之后主线程又忙了 125–229ms 才让出」。要区分「第二 commit」与「同任务尾工作」，需要 §3 中「P2 可区分签名」的**独立写入时刻探针**（尤其 `Element.prototype.setAttribute` 打点），现有 6/6 证据不足。

---

## 1. 必须回答①：终态属性谁写、何时写

### 1.1 谁写（live 画布路径 = 唯一命中 `[data-cluster-node]` 的点）

| 属性 | 输出组件 / 行 | 路径 |
|---|---|---|
| `data-cluster-state` | `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:290`（`{node.state}`）；另 `data-state` 在 `:300` | **live 画布**：Panel→Iso→Canvas→IsoNode（`:275-331`） |
| `data-cluster-terminated` | `ClusterTreeCanvas.tsx:292`（`{node.terminated ? 'true' : 'false'}`） | 同上 |
| （行/回退视图）| `modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:182` / `:189` | **非 live 画布路径**；live 实测命中的是 Canvas（probe 选择器 `[data-cluster-node],[data-cluster-render-node]`，Canvas `:285` 输出 `data-cluster-node`） |

- 这两个属性是 **React JSX 属性**，在 React commit 的 **mutation phase** 写入 DOM（属性写入先于 layout effect）。
- 树内有一条设计注释直接断言这一点：`ClusterTreeCanvas.tsx:632-644` `useLayoutEffect` 内 `isMark('terminal_commit')` / `:640-641` 注释「该 effect 在 commit 之后运行 ⇒ DOM 已 flip」，并打 `dom_flip:${id}`（`:641`）。**这是代码自述 / 设计意图，不是运行时取证**，只能作候选证据。

### 1.2 何时写（**当前不可判定写入时刻**）

- 静态可确认：属性由 JSX 在 **commit mutation phase** 写出（React 语义 + `:640` 注释）。
- 运行时**不能**由现有 6/6 证据判定写入落在**第一 commit 还是第二 commit**：`t_ui` 是 MO 回调（microtask，任务末投递，`probe_r155c.py:974-983`），与属性写入时刻解耦。
- 因此，题面「若属性在 commit 打点前已写入，则 `t_ui` 只是投递点，不是第二 commit」——**逻辑成立**，但**尚未被现有证据证实**；需 P2 用 `setAttribute` 打点（§3 签名 S0）取证后才能定。

> **本条结论**：谁写 = 已钉死（Canvas `:290/:292`）；何时写 = **当前不可判定**（缺写入时刻探针）。

---

## 2. 必须回答②：`commit` 之后、同任务内还能跑什么（file:line 全列）

下表按「触发面」列，**是否为 live 路径 / 是否可能同任务内**逐项标注。`[候选]` = 有静态理由可贡献后段；`[否]` = 静态上不在 live 画布路径或不产生同任务同步工作。

### 2.1 commit 之后仍会跑的 layout effect（同任务内，紧随 mutation）

| # | 位置 | 内容 | 备注 |
|---|---|---|---|
| L1 | `modules/模块12_集群树可视化/src/view/LabelLayer.tsx:816-830` | `r12Mark('label_layout')`（:817）+ `overlay.getBoundingClientRect()`（:820）+ **逐 `[data-label]` `element.getBoundingClientRect()`（:822）并写 `dataset.followError`（:828）** | **不 setState**；read/write 交错（:822 读 → :828 写 → 下一轮再读）= 强制同步布局抖动。`label_layout` 打点在**循环开始前**，故循环成本落在 `label_layout`→`commit` 之间（首 commit）；第二次 commit 会再跑一遍 |
| L2 | `ClusterTreeCanvas.tsx:632-644` | `terminal_commit:${id}` / `dom_flip:${id}` 打点 | 不 setState |
| L3 | `ClusterTreeCanvas.tsx:646-653` | `retree_commit` 打点（topologyKey 变化时） | 不 setState |
| L4 | `ClusterTreeCanvas.tsx:800-809` | **`canvas_layout`**：`if(!nplus) fitCamera()`（:802-804）→ `applyCamera` → **`setCamera`** | **OFF 路径每次 render 都调 `fitCamera`**；`applyCamera` OFF 分支 `setCamera(next)` 用新对象（`:663-666`）⇒ **layout effect 内 setState ⇒ 同任务内触发额外 render+commit** `[候选 H-2nd-commit]` |
| L5 | `ClusterTreeCanvas.tsx:815-827` | 读 `element.clientWidth`（:818）→ `setEffectiveSafeRight`（:821） | 值不变则 React bail；变则再 commit `[候选，低频]` |
| L6 | `ClusterTreeIso.tsx:384-388` | `r12Mark('iso_layout')` + `replacementFrameRef.current += 1` | 不 setState |
| L7 | `ClusterTreeCanvas.tsx:1033-1039` | `publishClusterCam(...)`（:1038） | 通知 Hud store（`subscribeClusterCam`）⇒ Hud 组件重渲染，**非本树** `[低]` |

> 顺序纪律：layout effect **子先父后** ⇒ `LabelLayer`(L1) → `Canvas`(L2/L3/L4/L5/L7) → `Iso`(L6) → 宿主 `commit`（`ClusterTreeTrigger.tsx:1604-1617`）。故 `commit` 打点时**首 commit 的所有 layout effect 已完成**；L4 的 setState 会把**第二个 commit** 排到 `commit` 打点之后。

### 2.2 commit 之后的 passive effect（`useEffect`）

| # | 位置 | 内容 | 备注 |
|---|---|---|---|
| P1 | `LabelLayer.tsx:794-810` | 写 `body.dataset.labelBudget/Count/Forced/Overflow/Members/Skipped` | 仅属性写，不 setState；`[低]` |
| P2 | `LabelLayer.tsx:626-639` | `measure()` 读 `clientWidth/Height` + `ResizeObserver` → `setStage`（:632） | 尺寸真变才 setState → 可能第二 commit `[候选，低频]`；`deps=[]` 仅挂载 |
| P3 | `LabelLayer.tsx:620-624` | `resize` 监听 → `setViewport` | 非终止触发 |
| P4 | `ClusterTreeCanvas.tsx:733-750` | `growthIds` 比对 → `setGrowthIds`（仅新增节点 id） | 终止不新增 id `[否]` |
| P5 | `ClusterTreeCanvas.tsx:830-854` | `ResizeObserver(()=>requestAnimationFrame(fitCamera))`（:838-848） | 尺寸真变才触发；`rAF` 跨到后续帧 `[候选，低频]` |
| P6 | `ClusterTreeIso.tsx:394-410` | 写 `prevRenderedRef` / `markedChildrenRef` 等 ref | 不 setState |
| P7 | `ClusterTreeTrigger.tsx:1340-1367` | `Promise.all(subtreeActivityApi(...)).then(setSubtreeActivities)`（:1346-1363） | **异步 IPC，await 后投递**；不占当前同步任务；结果差异会引发**后续任务**的 commit（更可能进 `t_ui→paint` 或之后）`[候选 S7]` |
| P8 | `ClusterTreeTrigger.tsx:1377-1381` | `setInterval(...,1500)` → `setSubtreeRefreshTick` | 1.5s 周期，非本窗口 `[否]` |
| P9 | `ClusterTreeTrigger.tsx:1184` | `subscribeSubagentState(()=>setStateTick)` | settle 时同步 notify（见 2.4）`[候选]` |
| P10 | `ClusterTreeTrigger.tsx:1192-1193` | arbitration 订阅 → `setArbitrationTick` | 终止不必然触发 `[低]` |

### 2.3 `requestAnimationFrame` / `queueMicrotask` / `MessageChannel` / `setTimeout(0)`

| # | 位置 | 内容 | 备注 |
|---|---|---|---|
| R1 | `ClusterTreeTrigger.tsx:1610-1612` | `commit` 后 `rAF` → `rAF` → `f02Mark('paint')` | 属 `t_ui→paint` 段（2 帧），**不在** `commit→t_ui` 的同步尾 |
| R2 | `ClusterTreeCanvas.tsx:846-847` | ResizeObserver → `requestAnimationFrame(fitCamera)` | 见 P5 |
| R3 | `modules/模块12_集群树可视化/src/view/ClusterTreeViewport.tsx:150` | `rafRef.current = requestAnimationFrame(...)` | **非 live 画布路径**（Panel 挂 `ClusterTreeIso`，不挂 Viewport）`[否]` |
| R4 | `LabelLayer.tsx:843/863/907/1021` | hover 卡 / hold 的 `setTimeout` | 事件驱动，非终止链 `[否]` |
| R5 | `useClusterTerminalFacts.ts:70`（`withTimeout` 的 `setTimeout`）、`:522-524`（V2 5s `setInterval`） | V2 轮询超时/周期 | 跨任务 `[否]`（除非恰逢 5s tick，见反证 §5） |
| R6 | 全仓 grep：`queueMicrotask` / `MessageChannel` / `postMessage` | 终止链相关文件**未命中** | `[否]` |

### 2.4 `useSyncExternalStore` / 订阅链路（终止事件 → 重渲染的入口）

| # | 位置 | 内容 |
|---|---|---|
| S1 | `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts:96-120`（`bridgeTerminalFrameFact`，`:106` `window.dispatchEvent(new CustomEvent('eureka:cluster-terminal',...))`） | 终态帧到达即同步派发宿主事件 |
| S2 | `cherry-studio-v1.9/src/renderer/src/services/subagent/clusterTerminalFactsStore.ts:230-299`（`onTerminalEvent`）：`f02Mark('evt')` :247、`f02SetTerm` :248、`store_pre` :286、`persistBucket`（**`localStorage.setItem`**）:291 / :190-196、`store_post` :293、**`refreshAllBuckets(true)` :298** | 同步完成「落盘 → 通知」 |
| S3 | `clusterTerminalFactsStore.ts:162-170`（`notifyBucket`）→ `:180-182`（`refreshAllBuckets`）→ useSyncExternalStore 监听器 | 同步逐个 `listener()` |
| S4 | `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts:396`（`useSyncExternalStore(subscribeShared, readShared, readShared)`） | 宿主/Panel 两处 hook 实例订阅同一 bucket |
| S5 | `subagentTerminal.ts:362-400`（`converge`）：`bridge` :364-365 → `settleFromEvidence` :381-388 → `clearSubagentStopIntent` :398 | 同一同步块内的后续 setState 源 |
| S6 | `subagentState.ts:613-619`（`apply` 内同步 `for (const l of this.listeners) l(next)`）→ `subscribeSubagentState`（`:795-797`、`:824-826`）→ `ClusterTreeTrigger.tsx:1184` `setStateTick` | settle 同步 fan-out |
| S7 | `AgentSessionMessages.tsx:388-408`（`handleTerminalRaw`）、`:594-600`（`route_chunk`）、`:670-676`（`route_dedicated`）；`:822`/`:986` `subscribeSubagentState(()=>setStateTick)` | 同一终止帧还会驱动消息面组件的 re-render |

> **观察（候选，非结论）**：S1→S2→S3→S4 与 S5→S6 在同一次 `converge()` 同步块内先后发 setState；若 React 自动批处理（同一同步块）则合并为**一次宿主 render+commit**；若其间存在微任务/调度边界，则可能出现**多次 commit**。**是否批处理 = 当前不可判定**（缺少 render 次数/commit seq 证据）。

---

## 3. 必须回答③：候选段清单（段名 → 触发点 file:line → 预期耗时形态 → P2 可区分签名）

> 5±2 条。每条均标 `候选`（探测候选，不作结论）。签名设计优先选**不依赖产品改码**的 CDP 注入法。

| # | 段名（候选） | 触发点 file:line | 预期耗时形态 | **P2 可区分签名** |
|---|---|---|---|---|
| **S0** | **母题：属性写入时刻 split（区分 H-2nd-commit vs H-same-task-tail）** | 写入点 `ClusterTreeCanvas.tsx:290/292`；commit 打点 `ClusterTreeTrigger.tsx:1607` | 决定 §0 口径 | **CDP 注入 patch `Element.prototype.setAttribute`（及 `removeAttribute`）**：命中 `data-cluster-state`/`data-cluster-terminated` 时记 `performance.timeOrigin+now()`。判读：写入时刻 **< commit 打点** ⇒ 首 commit mutation phase（H-same-task-tail）；写入时刻 **> commit 打点** ⇒ 第二 commit（H-2nd-commit）。**这是唯一能直接定写入时刻、且不改产品的签名。** 注：需确认 React 对 `data-*` 走 `setAttribute`（默认是；若走 property 则改用 `attachShadow` 无关，改 patch property descriptor） |
| **S1** | **Canvas `fitCamera` layout-effect 第二 commit**（OFF 路径） | `ClusterTreeCanvas.tsx:800-809`（:802-804 OFF `fitCamera()`）→ `:762-790`（`fitCamera`，:787 `applyCamera`）→ `:663-678`（OFF `setCamera(next)` :665）→ `:658`（`useState(camera)`） | 一次额外 render+commit（Canvas 子树：Cube/Rail/LabelLayer 全重渲染）+ 一次 `label_layout` 复测；量级随节点/标签数放大 | ① `window.__f02seq`（`EUREKA_F02R9B_SEQ=on`）出现 >1 条 `commit` 条目——**但只覆盖宿主 commit，抓不到 canvas-local commit**；② 读现有 IS 计数 `canvasRenders`/`fitCalls`/`cameraApplies`/`labelSolves` 在窗口内各 +1（`isProbeBump` 累加，`structureState.ts:192-201`）——**当前未暴露到 `window`**，P2 需 `isProbeSnapshot()` 暴露或用 §5 的 DOM 批次法；③ **DOM 批次法**：同一 longtask 内出现**第二批** `[data-label] style(transform)/data-follow-*` 变更而**无** `data-cluster-state` 变更 |
| **S2** | **`LabelLayer` 跟手复测 getBoundingClientRect 循环（首次 commit 内 + S1 第二 commit 内各一次）** | `LabelLayer.tsx:816-830`（`:820` origin GBCR，`:821-822` 逐 label GBCR，`:828` 写 `followError`） | 逐 label 强制同步布局（read/write 交错，:822↔:828）；随标签数线性增长；`label_layout` 打点在循环前 | ① CDP patch `Element.prototype.getBoundingClientRect`，统计 `[data-label]` 元素调用次数与总耗时；② 在 P2 侧用 `performance.mark` 包裹不可行（无产品改动）→ 用 GBCR patch 测**单次 >30ms 或总量**；③ 判「跑一次还是两次」= GBCR 调用 batches 数 |
| **S3** | **终端事实 store 同步收敛段（落盘 + notify）** | `clusterTerminalFactsStore.ts:286-298`（`store_pre`→**`localStorage.setItem`** `:192/:291`→`store_post`→`refreshAllBuckets(true)`）；同段 `subagentTerminal.ts:364-398` | `localStorage.setItem` 同步写；`blockCreatedAtOf` 扫全部 messageBlocks（`:58-89`）；notify 逐个 listener | ① CDP patch `Storage.prototype.setItem` 计时：**>5ms** 即命中；② `window.__f02m` 的 `store_pre`/`store_post`（首写）给区间；③ 注意：**本段落在 `store_post` 之前**（`setItem` 在 `:291`，`store_post` 在 `:293`）⇒ 计入 `D_commit` 而非 `D_DOM`；`refreshAllBuckets` 在 `store_post` **之后**（`:298`）才落入 D_DOM |
| **S4** | **终止事件 fan-out → 多 setState 是否批次成单 commit** | S1 事件链 + `subagentState.ts:613-619` → `ClusterTreeTrigger.tsx:1184` / `AgentSessionMessages.tsx:822,986` | 若未批处理：宿主 + 消息面多次 render/commit | ① `EUREKA_F02R9B_SEQ=on` → `__f02seq.commit` 条目计数；② `render_start`/`render_end`（首写）无法计数 → 需 seq/新增 occurrence；③ DOM 批次法：统计同一窗口内 `[data-cluster-node]` 属性批次数量 |
| **S5** | **`LabelLayer` 渲染期 overlay 量测（GBCR + getComputedStyle）** | `LabelLayer.tsx:737-754`（OFF `legacyRendered`）内 `:750` `readOverlayRects(overlayRef.current?.getBoundingClientRect())` → `:228-241`（`:234` getComputedStyle、`:236` getBoundingClientRect，遍历 4 个 overlay 选择器） | **渲染期**（commit 前）强制布局读取 + `getComputedStyle`；每次 solve 都跑（OFF 每次 render 重解，`:737-754`）→ 属 `D_commit` 侧；第二 commit 再跑 | ① GBCR patch 区分 `[data-cluster-overlay]`/overlay 选择器调用；② 计时单次 GBCR >某阈值；③ 与 S2 共享 patch 计数即可拆分「渲染期 vs layout 期」 |
| **S6** | **Canvas `safeRight` layout-effect setState + ResizeObserver `fitCamera` rAF** | `ClusterTreeCanvas.tsx:815-827`（`setEffectiveSafeRight` :821）；`:830-854`（RO→rAF→`fitCamera` :847） | 尺寸/安全区真变才 setState → 额外 commit；RO 回调 rAF 跨帧 | ① `isProbeBump('fitCalls')`/`cameraApplies` 增量；② `data-cluster-safe-right` 变化；③ RO 回调计时（CDP patch `ResizeObserver`） |
| **S7** | **异步子树活动重探（IPC）落地后 commit** | `ClusterTreeTrigger.tsx:1340-1367`（`Promise.all(...).then(setSubtreeActivities)` :1356-1363） | 异步：await IPC → 后续任务 setState；结果差异时触发晚于本 longtask 的 commit | ① IPC 往返耗时；② `setSubtreeActivities` 前后 map 差异；③ 该 commit 落在 `t_ui` 之后 ⇒ 主要解释 `ui→paint` 124–453ms（CONTRACT §1.2 事实4），**不占** `commit→t_ui` |

> 覆盖度：S1–S7 已覆盖题面点名的每一面（LabelLayer layout setState=否但 GBCR 循环=S2；Canvas camera=S1/S6；Iso layout=S6 邻接但本身不 setState；terminal store 链路=S3/S4；subagentTerminal settle/clear=S3/S4；rAF/微任务/定时器=§2.3）。

---

## 4. 必须回答④：候选最小修复（**只列，不实施**）

> 写面判定依据：`modules/模块12` → `.trae/specs/r15-stop-scope-identity/topology.md §4.1`（逐文件白名单，`:87-104`）；cherry → `.trae/specs/s5-finalization/cherry-write-surface.md`（逐文件列名）。**清单外 = 需人类授权**。

| # | 候选修复 | 目标文件 | R15 写面内？ | 预期压掉哪个段 | 风险 / 是否会「只挪测量点」 |
|---|---|---|---|---|---|
| F1 | **抑制冗余 `fitCamera` setState**：`applyCamera` 即使 N++ OFF 也做值相等 bail（id/k/tx/ty/instant 全等则不 setState），或 `canvas_layout` 按 fit 签名门控（把 N++ 的 `fitSignature` 逻辑对 OFF 也启用） | `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx` | **否 → 需人类授权**（不在 Q-2 清单） | 压掉 S1 的额外 render+commit（及连带的 S2 第二次复测） | 低风险语义面；但**若真凶不是 S1**，改它只是把一次 commit 挪走——须先由 S0/S1 签名证明 S1 承重，否则等同「只挪测量点」 |
| F2 | **拆分 LabelLayer 布局 effect 的读/写相位**：先批量收 `getBoundingClientRect`，再统一写 `dataset.followError`；仅值变化时写 | `modules/模块12_集群树可视化/src/view/LabelLayer.tsx` | **否 → 需人类授权**（不在 Q-2 清单） | 压 S2（layout 期强制布局抖动），间接缩短 `label_layout`→`commit` 与第二 commit 复测 | 不改几何/语义；**测量点仍在 layout effect 内** ⇒ 若 D_DOM 由 S1 第二 commit 承载，本修只缩短每次测量、不消除第二 commit；须防「把测量移出 layout effect 就算修好」的假绿 |
| F3 | **渲染期 overlay 量测移出 render**（缓存 overlay rects / 用 ref 复用 / 只在 overlay 变化时重读） | `LabelLayer.tsx` | **否 → 需人类授权** | 压 S5（渲染期 GBCR + getComputedStyle）→ 缩短 `D_commit` | 缓存过期会导致标签避障错位（视觉回归）；须有 overlay 变化失效判据 |
| F4 | **终端收敛段减负**：`localStorage.setItem` 去抖/异步化、`blockCreatedAtOf` 限定候选块、notify 去重 | `clusterTerminalFactsStore.ts`（+ 可能 `subagentTerminal.ts`） | `subagentTerminal.ts` 有 **R/F2 授权区段**（cherry-write-surface Row R，`:260-373`）；`clusterTerminalFactsStore.ts` **未列名 → 需人类授权** | 压 S3（`setItem`/扫块）——但**多数落在 `D_commit` 侧**（`store_post` 前） | 去抖可能推迟「已停止」显示；`blockCreatedAtOf` 改范围可能漏 run 起点证据（违反 run 门）——高风险，需证据 + 回归 |
| F5 | **确保单次批处理 commit**（合并 store notify 与 settle notify 到同一 React 批次；或收敛为一次 projection） | `useClusterTerminalFacts.ts`（**F2/R 授权区**，`cherry-write-surface` Row R `:527-607`）、`ClusterTreeTrigger.tsx`（terminalFacts 读序授权区） | 部分在授权区；跨文件/`store` 本体 = **需人类授权** | 压 S4（若确有多次 commit） | 批处理改变「已停止」时序；须先证明确有多 commit，否则无意义 |
| F6 | **（探针侧，非产品）P2 加写入时刻/计数签名**：patch `setAttribute`/`getBoundingClientRect`/`Storage.setItem`，读 `__f02seq` 与（暴露后的）IS 计数 | `test_reports/r15_5f/_harness/**` | **在**（证据域可写） | 不压耗时；**产出判定依据**（S0 母题） | 无产品风险；探针自身须过器械自检 + 红先证（防「patch 未命中仍报结论」= D-T2） |

> **授权清单（清单外 = 需人类授权，逐项）**：
> 1. `ClusterTreeCanvas.tsx`（F1）、`LabelLayer.tsx`（F2/F3）、`ClusterTreeIso.tsx`、`domain/structureState.ts`（若需暴露 IS 计数）——均**不在** Q-2 清单。
> 2. `cherry .../clusterTerminalFactsStore.ts`（F4/F5）——**未在** cherry-write-surface 列名。
> 3. `cherry .../f02Probe.ts`、`.../AgentSessionMessages.tsx`——**未在** cherry-write-surface 列名。
> 4. 已列名可写但仍需按授权区段：`ClusterTreeTrigger.tsx`（仅 terminalFacts 读序/F2 区）、`useClusterTerminalFacts.ts`（仅 `:527-607` F2 区）、`subagentTerminal.ts`（仅 `:260-373` F2 区）。
> 5. `modules/.../view/ClusterTreeNode.tsx`、`view/ClusterTreePanel.tsx` 在 Q-2 清单内（若需，仅限这两个文件的对应改动）。

---

## 5. 必须回答⑤：反证检查（排除了什么、还缺什么）

### 5.1 已能排除的（限定范围）

| 命题 | 是否被排除 | 依据 / 限定 |
|---|---|---|
| 「终态属性是某个 **setTimeout/setInterval 异步任务** 写的」 | **可排除（针对终止帧主链）** | 终止帧 → `handleSubagentTerminal` → `converge()` 同步块 → `bridgeTerminalFrameFact` 同步 `dispatchEvent`（`subagentTerminal.ts:106`）→ store 同步 `onTerminalEvent`（`clusterTerminalFactsStore.ts:230-299`）→ 同步 `notify`（`:162-170`）；无 `setTimeout(0)`/`queueMicrotask`/`MessageChannel`（grep 空）|
| 「`t_ui→paint` 的 124–453ms 计入 `D_DOM`」 | **可排除** | pre_marks 明确 paint 在 `t_ui` 之后（`rAF`×2，`ClusterTreeTrigger.tsx:1610-1612`）；`D_DOM = t_ui - t_commit` 不含 paint |
| 「`D_commit` 主体是 `label_layout` 之后的循环」 | **可排除为 D_commit 主体**（保留为第二 commit 候选） | `label_layout` 打点在循环**开始前**（`LabelLayer.tsx:817`），`D_commit ≈ store_post→label_layout`（render 期）；循环成本落在 `label_layout→commit`（首 commit 内，7–21ms 量级）|
| 「行视图 `ClusterTreeNode` 是 live 命中点」 | **可排除** | live = Panel→Iso→Canvas；Canvas `:285` 输出 `data-cluster-node`，`ClusterTreeNode` 不在 live 画布 render 树 |

### 5.2 **不能**排除的（重点：题面两个竞争解释都仍成立）

| 竞争解释 | 现状 | 缺什么 |
|---|---|---|
| **H-2nd-commit**（`vm` 后触发第二 render+commit，属性写于第二 commit） | **未被排除**；静态上 `ClusterTreeCanvas.tsx:800-809` OFF 路径 `fitCamera`→`setCamera`（`:665`）确实会在 layout effect 内 setState，具备产生第二 commit 的结构条件 | 缺**写入时刻**（S0 patch `setAttribute`）、**commit 次数**（`__f02seq` 只覆盖宿主 commit；canvas-local 需 IS 计数暴露或 DOM 批次法）、**longtask 条目是否 >1**（pre_marks 仅列窗口内命中的 LT，未 dump 全量） |
| **H-same-task-tail**（属性在首 commit mutation phase 已写；`vm` 后是同任务其余同步工作） | **未被排除**；`t_ui` 作为 MO 回调（`probe_r155c.py:974-983`）本就会在任务末投递，与「属性早已写好」完全相容；`ClusterTreeCanvas.tsx:640` 注释亦支持「layout effect 时 DOM 已 flip」 | 同上：缺写入时刻；若 S0 显示写入 < commit，则本解释坐实，「125ms 尾」需另行归因（S2 首 commit 复测 / S5 渲染期 / 其它）|

### 5.3 关键盲区（现有 6/6 证据的结构性缺口）

1. **first-write-wins**（`f02Probe.ts:38`、`r12Marks.ts:23`）⇒ 第二次 `commit`/`vm`/`label_layout` **不可见**；现有 6/6 **在信息上无法区分** 单/双 commit。
2. **`t_ui` 是 MO 投递点**（microtask，任务末）⇒ 不能反推属性写入时刻；「ends_at_ui 6/6 误差 ≤2ms」是 MO 语义的自然结果，**不是**「单 commit」的证据。
3. **`isProbeBump` 计数**（`structureState.ts:192-201`）累加但**未暴露到 `window`**（grep：仅单测引用）⇒ 现探针读不到 `canvasRenders`/`fitCalls`/`labelSolves` 增量。
4. **`f02Seq` 仅记录宿主 `commit`**（`ClusterTreeTrigger.tsx:1608`；`f02Probe.ts:55-67` 门控 `EUREKA_F02R9B_SEQ=on`），**不记录 canvas-local commit**。
5. **`label_layout` 只有开始打点**（`:817`），**无循环结束/耗时打点**⇒ 无法直接读出 105–196ms 中「渲染 vs 测量」的拆分。
6. 无 `localStorage.setItem` / `dispatchEvent` / `getBoundingClientRect` 的运行时耗时打点。

---

## 6. 当前不可判定项（显式清单）

1. **终态属性实际写入时刻**（第一 commit mutation phase vs 第二 commit）— 当前不可判定（需 S0 `setAttribute` 打点）。
2. **是否存在第二 commit**（宿主级 / canvas-local）— 当前不可判定（first-write-wins + seq 缺口）。
3. **`commit→t_ui` 125–229ms 的具体归属**（S1 / S2复测 / S5 / S3 尾部 / 其它）— 当前不可判定（缺分段耗时）。
4. **store notify 与 settle notify 是否被 React 批处理为单 commit** — 当前不可判定。
5. **`localStorage.setItem` 是否 >5ms 且是否为 `D_commit` 承重** — 当前不可判定（需计时；且位置在 `store_post` 前）。
6. **`subtreeActivities` 异步回填是否落在 `t_ui` 之后并推高 paint** — 当前不可判定（需异步时序证据）。

> 以上 6 项均按四值记为 **UNDECIDABLE（当前不可判定）**，**不得写成产品红/绿**。

---

## 7. 只读复算方式（本次实际执行，≤5 条）

```powershell
# 1) commit/vm 打点与子树 effect 面（注意文件含异常换行，以 Select-String 行号为准）
Select-String -Path 'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeTrigger.tsx' -Pattern "f02Mark|useLayoutEffect|useEffect|useSyncExternalStore|requestAnimationFrame|setTimeout|data-cluster" | Select-Object LineNumber,Line

# 2) 终态属性输出点（live=Canvas；row=ClusterTreeNode）
Get-ChildItem -Path 'D:\eureka_agent\modules\模块12_集群树可视化\src','D:\eureka_agent\cherry-studio-v1.9\src\renderer\src' -Recurse -Include *.ts,*.tsx -File | Select-String -Pattern 'data-cluster-state|data-cluster-terminated'

# 3) modules12 view 层 layout/rAF/GBCR/setState 面
Get-ChildItem -Path 'D:\eureka_agent\modules\模块12_集群树可视化\src\view' -Include *.tsx -Recurse -File | Select-String -Pattern 'useLayoutEffect|requestAnimationFrame|getBoundingClientRect|setCamera|ResizeObserver|setTimeout'

# 4) t_ui 的 MO 语义 + first-write-wins + seq 门控
Select-String -Path 'D:\eureka_agent\test_reports\r15_5e\_harness\probe_r155c.py' -Pattern 'OBS_MULTI|MutationObserver|flips\[id\]=now'
Select-String -Path 'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\f02Probe.ts' -Pattern 'slot\[id\] == null|EUREKA_F02R9B_SEQ|export function f02Seq'

# 5) 写面判定：Q-2 清单 + cherry 列名 + 臂开关
Get-Content -LiteralPath 'D:\eureka_agent\.trae\specs\r15-stop-scope-identity\topology.md' | Select-Object -Skip 86 -First 20
Select-String -Path 'D:\eureka_agent\test_reports\r15_5f\_harness\run_r155c.py' -Pattern '__eureka_r13_nplus'
```

- 辅助只读核对：`Get-Content`/`read` 读了 `LabelLayer.tsx`（全文）、`ClusterTreeCanvas.tsx`（620-879、230-349、1020-1089）、`ClusterTreeIso.tsx`（248-307、370-429）、`ClusterTreeNode.tsx`（全文）、`ClusterTreePanel.tsx`（175-459）、`clusterTerminalFactsStore.ts`（全文）、`useClusterTerminalFacts.ts`（全文）、`subagentTerminal.ts`（全文）、`subagentState.ts`（595-714）、`AgentSessionMessages.tsx`（375-434、580-689）、`pre_marks.py`（全文）、`f02Probe.ts`（全文）、`r12Marks.ts`（全文）、`structureState.ts`（185-237）。
- 未使用的可选分析脚本：无（本图全部由只读命令 + 文件阅读得出）。

---

## 8. 台账占位（由 B1 拉起方从中层 task 工具结果逐字回填 `task_id`）

| 节点 | subagent_type | task_id | 状态 | 第二落点 |
|---|---|---|---|---|
| B1 静态路径图 | `general` | `（留空——由拉起方逐字回填）` | 交付待审 | `test_reports/r15_5f/analysis/post_commit_map.md` |

---

## 9. 交接（三段）

- **(1) 工程过程**：读 CONTRACT §1.2 + pre_marks → 钉 `commit`/`vm`/`t_ui` 口径 → 钉终态属性输出点 → 枚举 commit 后 effect/订阅/rAF/定时器 → 建 S0–S7 候选与 P2 签名 → 反证与不可判定清单。
- **(2) 交接状态**：**未闭合（交付候选，不自信闭合）**。判定权在本中层；本叶不宣称任何产品红/绿。
- **(3) 最终结果 / 下一步**：建议 P2 先实现 **S0 `setAttribute` 写入时刻探针**（决定性、零产品改动），再按 S1/S2/S3 的 DOM 批次/计时签名分段。若 S0 判出「写入 > commit」，目标转 S1（Canvas `fitCamera` 二次 commit）；若「写入 < commit」，目标转 S2/S5（首 commit 内测量/渲染）+ S7（异步 paint）。
