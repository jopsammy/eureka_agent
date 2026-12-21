# P5 renderer 收口（2026-11-22 第二轮）：聊天列表稳定 + 画布 memo + n=23

> 角色：P5 renderer 收口 lead。G0（lelouch）→ popper-sword / popper-sword-coding → mdlt-machinery；F40 hard；四值；真实指针。
> 证据根：`test_reports/f701a/p5_20261122_renderer/`（`final/samples.jsonl`、`final/finalize2`、`ab2/`）。

## 0. 结论

- **渲染面缩窄已落地并有效**：`AgentSessionMessages` 的 `groupedMessages` 外层数组引用稳定 + `ClusterTreeCanvas` 自定义 memo（结构键+状态键）⇒ 5 样本 A/B：B_render **p50 247.2 / p95 289.9（5/5 <300）**（改前同环境 p50 437–473）。
- **默认**：帧路径 `inline`（已回退 after-facts）；`block-first` 保留 opt-in（实测更差：B 402.3，flushSync 的同步块提交把 ev_gap 拉到 ~330）。
- **n=23 KPI：FAIL** `D_total p50 356.8 / p95 848.4`（阈值 300）。
  - `A_main`：p50 **104.6** / p95 150 / max 180.9 ⇒ **23/23 <300**（A 已修好，不再主导 p95）。
  - `B_render`：p50 **260.8（<300）** / p95 **760.6** / <300 = 15/23。
  - 分层：D p50 ≈ A 104.6 + B 260.8；**D p95 由 B 尾部（760）主导**，不是 A_main。
- **残余阻断（renderer）**：B 双峰未消除——15 例快峰（B 226–283；`rend` 52–83）vs 8 例慢峰（B 331–776；`rend` 149–544）。慢峰是「facts 提交把 node 状态渲染包进来」（record 路径先到、registry 更新与 facts 同一次提交）；快峰是帧路径先渲染了状态、facts 只做 panel 增量。

## 1. 改动（本轮）

| 文件 | sha256 |
|---|---|
| `cherry.../pages/agents/components/AgentSessionMessages.tsx` | `2b4c7478c7bc56c7a5d1cbf398da39a02b3dcff2c09c3bd748e407b116b712cf` |
| `.../components/__tests__/AgentSessionMessages.p5RenderNarrow.test.tsx`（新） | `5ede9e5a01c684d6ab943bb64deff6d7e0d8ab0a2e94cd0d1661cff723cf2044` |
| `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx` | `69a11df0fe6ed01aaf67b5275cc0f3c4abf204e815936d00a87af59108bab056` |
| `.../src/__tests__/p5RenderNarrow.canvas.test.tsx`（新） | `6c7df846c93420c883c6e24dc94f56a085f7750445eb46ffdc8c2ffe12f1752f` |
| `test_reports/r17_add_r17/_harness/r17add_case_child_stop.py`（`--narrow-mode`） | `B82B58EA7906E93A8BDFBAE7DE12A61C017776F07332D48105109F9051E8C3F9` |

- `AgentSessionMessages`：`stabilizeGroupedEntries(entries, prev, ablate)`——既有 reconciled 后，若逐项相同则返回**上一轮数组引用**（`__st2_ablate_a2=true` 保留旧行为；回滚 `__eureka_p5_render_narrow=false`）。
- `ClusterTreeCanvas`：`canvasVmEqual`（structuralKey → stateKey → 节点全字段浅值）+ `clusterCanvasPropsEqual`；facts-only 元数据变化不重渲染，target state 变化必重渲染。vm 构建 / CubeNode pointer-events / 四步 / DOM 锚点未改。

## 2. 单测 / 红先证

- `AgentSessionMessages.p5RenderNarrow`：6/6（外层引用 `toBe(first)`；ablate 对照 `not.toBe(a)`；块内容真变 `not.toBe`；集成 render counter 未变更组不增）。
- `p5RenderNarrow.canvas`：7/7（facts-only 渲染计数 +0；target state 变 ≥1；非状态键字段变 ≥1；回滚臂 facts-only ≥1；纯判据反证）。
- 回归：module12 **540 passed / 3 failed**（`domainParity` dist 陈旧 / `terminalViewFact` dist URL / `isNodeEdgeIncremental` 13>12 —— 均改前既有；第 3 项因该 harness 内联回调使新旧比较器都恒 false，差异来源本叶当前不可判定，已交接）；cherry 指定组 browser 11 文件 54 tests PASS（含 historyPaging 5/5）。

## 3. A/B 与 21 收口

| 臂 | B_render | p50 | p95 | D p50 |
|---|---|---|---|---|
| 改前（同环境，before leaf D） | 385–502 | 472.8 | — | — |
| **narrow + inline（默认）** | 226–290（5/5） | **247.2** | **289.9** | ~343（A~100） |
| narrow + block-first | 402.3 / 402.9 | 402.3 | 402.9 | 484 |
| narrow + deferred | 330 / 365 | — | — | 428（合并大提交） |

**n=23 finalize（narrow+inline）**：
```
verdict = FAIL
reason  = threshold_exceeded(p50=356.8, p95=848.4, threshold=300ms)
valid_n = 23 / denominator 26；root-stop excluded = 0
D_total : min=303.1 p50=356.8 p95=848.4 max=890.9  (<300=0)
A_main  : min=56.4  p50=104.6 p95=150   max=180.9  (<300=23)
B_render: min=226.1 p50=260.8 p95=760.6 max=776.0  (<300=15)
```

## 4. 剩余阻断与下一最小改造点

1. **B 慢峰（facts 提交把 node 状态渲染包进来）**：record 路径先到时，`driveTo`（registry→panel 状态）与 facts 事件同一次提交 ⇒ `rend` 149–544。候选：record 路径**不要同步 flush 事件**（block-mode `inline`/队列），让 registry 渲染先提交、facts 只做 panel 增量；需在稳定窗口 A/B（本轮该臂因 kernel churn `preflight:bridge_up` BLOCKED，未取到样本）。
2. **D p50 结构下限**：A_main ~105 + B 260.8。即使 B 尾部清零，D p50 仍需 B ≤195 才能 <300；进一步需把快峰 226–283 再压 ~60ms（帧路径块提交 ~170–200ms 的聊天块渲染）。这是 renderer 下一轮目标。
3. **A_main**：p50 104.6 / max 180.9（本次 23/23 <300，已修好）；p95 不再由 A 主导。若需再降，属 main/kernel 侧。

## 5. 环境

- kernel guardian 多次重启（窗口内多个 PID）；CDP 多次 `opening handshake timed out`（大量 5.9s 批次）与 1 次 30s stall；`preflight:bridge_up` 偶发 false。n≥21 在多次重试后才凑齐（23 valid）。

## 6. 是否满足可重跑 R17

**不满足**：`p50=356.8 / p95=848.4`（>300），且 D p95 由 renderer B 尾部主导。

## 7. task_id

- 叶 D：`ses_e00f6f413ffe43i7TACm7L5MdY`
- 本 lead：当前不可判定（发起方可见）。

## 8. 第三轮 A/B：慢峰候选（record 路径不 sync flush）

> 配置：narrow on，帧路径 inline；仅 record 路径模式不同。证据 b4/。

| 臂 | 样本 B_render | p50 |
|---|---|---|
| record deferred（现默认；23 样本集） | 226–776 | 260.8（p95 760.6） |
| record inline（不 sync flush，4 样本） | 222.7 / 228.7 / 292.0 **/ 420.0** | 260.4 |

- 结论：**慢峰未消除**（4 样本仍有 1 例 420，rend 202）；A/B 不可判定更优，**默认不改**（保持 record deferred / frame inline / narrow on）。
- 慢峰（rend 149–544）在两种 record 模式下都出现 ⇒ 其触发不是 record 的 flush 单因；更像「node 状态在 facts 提交里被整 panel 渲染」的路径仍可被命中（frame/record 谁先到不确定）。

## 9. 结构下限（n=23）

- D p50 356.8 = A_main 104.6 + B_render 260.8（近似可加）。
- **离目标 D p50<300 还差 56.8ms**。
  - A_main 固定 104.6（23/23<300，main 侧）⇒ B 必须 ≤195.4，**B 还差 65.4ms**。
  - B 固定 260.8 ⇒ A 必须 ≤39.2（main/kernel 侧，非 renderer）。
- D p95 848.4 = B p95 760.6 主导 ⇒ **尾峰还需 −460.6ms**（8/23 慢峰）。

## 10. 唯一可行动作（最小架构改造）

1. **per-node external store（面板）**：终态只写 target node 的 store 槽，IsoNode/NodeLabel/detail 按 id 订阅；这样 facts 提交不再触发整 canvas 状态渲染 ⇒ 同时消掉慢峰（rend 149–544）并压低快峰。
2. **把聊天块更新移出 flip 关键路径**：帧路径的 updateOneBlock（聊天 subagent 块）延后一任务；node flip 只依赖 registry/panel（真实指针/四步/锚点不变）。
3. 两者都需红先证 + 5–8 样本 A/B；若 B 进到 ~195，再叠 A_main 才能 D p50<300。

> 本轮未再改产品代码；默认保持 narrow on / frame inline / record deferred。环境：kernel guardian 多次重启、CDP 握手超时、preflight:bridge_up 偶发 false；A/B 多次重试后取到 4 样本。

## 11. 第四轮：defer-block 实验（结构改造尝试）

- 新增帧模式 defer-block（块延后一个宏任务、事件只 enqueue 不提前 flush）：subagentTerminal.ts sha 225CA275…473C136；新测例 5/5（红先证：退化为 inline ⇒ 2 红）；既有 50/50 + browser 2/2。默认仍 inline。
- live 2 样本（narrow on）：
`
B=352.3 A=78.7 ev_gap=9  rend=343
B=348.8 A=95.0 ev_gap=4  rend=344
`
- 结论：**defer-block 更差**。事件确实提前（ev_gap 5–9ms），但 registry 状态渲染与 facts 提交仍被合并成一次 ~343ms 的大提交；也就是说「聊天块」不是慢峰主因。
- 对照：inline 快峰 = **两次较小提交**（ev_gap 172–200 里含 registry 状态渲染 + rend 52–83 facts 增量，合计 226–283）；一旦合并成一次提交就变成 331–352（dev 模式合并提交成本更高）。

## 12. 结构下限（更新，含新证据）

- 快峰最优 226–283 = 「registry/panel 状态渲染 ≈170–200」 + 「facts 增量 52–83」；**flip 必须等 panel 状态渲染**，这是 B 的地板。
- 要 B ≤195.4：**panel 状态渲染必须 ≤ ~120–140ms**（当前 ~170–200）。
- 要 D p50<300（A 104.6）：B ≤195.4（差 65.4ms）；D p95（848.4）由 B 慢峰主导（还需 −460.6ms，慢峰 = 合并提交 331–776）。
- **唯一下一步**：把「panel 状态渲染」从 flip 关键路径里再拆——具体是把 **NodeDetailCard（选中节点详情，含 useClusterChildDetail 拉取/重渲染）与 canvas 的 state 订阅分离**：节点 DOM 锚点只依赖 IsoNode（按 id 订阅 registry 槽），详情卡用独立 per-id store 在 flip 之后更新。这样 flip 提交只剩 target node 的 IsoNode/label（目标 ~10–50ms），facts/详情卡随后。当前代码里详情卡与 canvas 同处 panel 提交，是 170–343ms 的主要组成。
- 该改造属于 per-node external store + 详情卡分流的架构级改动，需独立一轮（红先证：旧合并提交慢峰可复现；新结构 flip 提交不含详情卡）。

> 本轮未改默认（仍 narrow on / frame inline / record deferred）；未再跑 21（结构未变，最优仍为 23 样本 FAIL：D p50 356.8 / p95 848.4）。

## 13. 第五轮：NodeDetailCard 证据 + 分流（本轮）

### 13.1 取证（instrumented，diag_detail/samples.jsonl）
慢峰 B=663.7，marks 相对 confirm click：detail_render **+164.5**（帧提交内）→ iso_layout +302.7 → evt +393.5 → commit +725.0（facts 提交 330ms）。⇒ **NodeDetailCard 确实参与 flip（帧）提交**，分流有证据支持。

### 13.2 改动（leaf F）
| 文件 | sha256 |
|---|---|
| modules/模块12.../src/view/nodeDetailCardMemo.ts（新） | CDFB78DF…E1DF55 |
| modules/模块12.../src/view/NodeDetailCard.tsx | DBD50234…C3C5B9 |
| modules/模块12.../src/view/ClusterTreePanel.tsx | 49B80AFA…93AA99 |
| modules/模块12.../src/view/r12Marks.ts（mark） | A274887C…5DD791 |
| modules/模块12.../src/view/NodeDetailCard marks / cherry useClusterChildDetail marks | 见 §13.1 取证 |
| cherry.../pages/agents/components/ClusterTreeTrigger.tsx（detail defer） | D2F5F330…60A7BC |
| modules/模块12.../__tests__/nodeDetailCardMemo.p5.test.tsx（新） | D2AA18E8…4C3E22 |
| modules/模块12.../__tests__/detailMarks.f02.test.tsx（新） | 53AAF05B…689D99 |
| cherry.../__tests__/detailUpdateMarks.f02.test.ts（新） |  8DBA204…64319 |
| cherry-studio-v1.9/vitest.config.ts（仅 1 行 include） | EAB9D9F2…80CB83 |

- NodeDetailCard 改 memo（值比较 node/detail/childDetail/vm 可见字段）；ClusterTreeTrigger 对 detailOf/childDetailWithTerminal 包 useDeferredValue（开关 __eureka_p5_detail_defer，默认 ON）；ClusterTreePanel 的 onRequestTerminate 改 useCallback。
- 红先证：memo 同值 0 次 / 值变 1 次；分流 ON：紧急提交卡片不重渲染，延迟 flush 后 +1 且 DOM 终态 detail；OFF：紧急提交 +1（旧行为）。
- 回归：module12 553 passed / 3 failed（3 为改前既有）；cherry browser 10 files / 132 tests 全绿；module12 typecheck RC=0。

### 13.3 live A/B（narrow on，frame inline，record deferred；defer ON）
`
B = 616.4 / 246.0 / 537.3 / 295.6   → p50 295.6 / max 616.4
seg: ev_gap 182–275, rend 64–351（慢峰仍 341–351）
A_main 69.8–170.6（p50 108.9）
`
⇒ **分流未消除慢峰**：detail_render 在帧提交内被证实，但延迟/备忘后 facts 提交仍有 ~340ms 的重渲染（慢峰 rend 341–351 原样存在）。说明慢峰主项**不只是详情卡**（或 useClusterChildDetail 更新后的二次渲染仍在关键路径）。5 样本判据（B p50≤220 且 p95<300）**未达** ⇒ 未跑 21。

### 13.4 结构下限（更新）
- 分母：A 108.9 + B 295.6 = 404.5（4 样本）；目标 D p50<300 ⇒ **还差 ~104.5ms**；B 需 ≤191.1（**还差 ~104.5ms**）；慢峰 616 需 **−316ms**。
- 慢峰 ~340ms 的 facts 提交在 detail 分流后仍存在 ⇒ 下一轮必须在 **panel 内部继续拆**：给 ClusterLabelLayer/ClusterTreeIso/NodeLabel/useClusterChildDetail 更新分别加 mark，确认 340ms 的组成（本报告不把候选当结论）。
- 唯一可行动作：继续 per-section 取证后再做 per-section 分流（label/canvas/detail）；A_main 108.9 仍属 main 侧，非 renderer。

> 默认：narrow on / frame inline / record deferred；__eureka_p5_detail_defer 默认 ON（可 alse 回滚）。本轮未跑 21（5 样本未达 B≤220 且 p95<300）。环境：kernel guardian 重启、4/5 valid。

## 14. 第六轮：per-node facts store + per-commit marks（最后一轮）

### 14.1 改动（leaf G）
| 文件 | sha256 |
|---|---|
| cherry services/subagent/f02Probe.ts（02MarkLatest） | 354b6163…bfdb83 |
| module12 src/domain/r12Marks.ts（latest 变体） | 197647e4…7260db |
| module12 src/view/nodeFactsStore.ts（新） | 2d16dbb…1953 |
| module12 src/view/ClusterTreeCanvas.tsx（per-id facts） |  b438ac8…c9f9d |
| module12 src/view/LabelLayer.tsx（per-id label） | 5973c093…e97b8 |
| module12 src/view/ClusterTreeIso.tsx | 4d5a3e54…98987 |
| module12 src/view/ClusterTreePanel.tsx | 79e66a1c…e9b9 |
| module12 src/view/index.ts | 72ef23d9…4706d |
| cherry hooks/useClusterChildDetail.ts | df1164f7…9afb |
| cherry components/ClusterTreeTrigger.tsx（宿主写 store） | ca3eb64d…018aad |
| 新测试 
odeFactsStore.p5 / .canvas / perCommitMarks.p5 | 41defdfb… / 2426af49… / 2d2c344c… |
| 变更档 20261122_模块12_节点事实store与per-commit marks.md（新） | — |

- store：setNodeFacts 按 5 字段值 diff，只通知变化 id；useNodeFact = useSyncExternalStore；canvas 	erminalFacts 不再参与渲染/memo，IsoNode/RailView/NodeFactsMarker/NodeLabel/LabelItem per-id 订阅；label placement key 不含 state。
- per-commit marks（latest 覆盖）：iso_layout / label_end / label_layout / 
ode_label_render[<id>] / detail_update[<id>]。
- 红先证：store ON facts-only ⇒ canvas render Δ0（旧 +1 对照臂红）；target IsoNode +1；label solves Δ0、target label +1；VM 进入新 run ⇒ canvas +1（不吞非 facts 变化）。

### 14.2 回归
module12 **564 passed / 3 failed**（3 为改前既有）；cherry browser **19 files / 194 tests 全绿**；module12 typecheck RC=0；cherry typecheck 仅既有 1 错。

### 14.3 live 探针（环境阻断）
只取到 **1 个 valid 样本**（两次批次共 22s/27s 即结束，树 gate/CDP 失败）：
`
B=301.8  A=391.8（A 离群）  ev_gap=173  rend=129
`
- 5 样本判据未达（样本不足）；**未跑 21**。
- leaf 自报残余：**首拍竞争**——宿主在 layout effect 写 store，而 VM 首次折叠事实在同一 render ⇒ 该次提交仍可能重渲染 canvas；本样本 end=129 与之一致（尚未完全消除）。

### 14.4 结构结论
- 剩余差距（以最优已知 n=23 计）：B 260.8 → 191 需 **−69.8ms**；把首拍竞争消除（store 先于 VM 折叠 / render 期静默同步）是唯一下一步；本样本 end=129 说明首拍仍付了 canvas 渲染。
- per-commit marks 已就绪，下一轮可直接读回 facts 提交内部各段（iso/label/detail）。
- A_main 391.8 为离群（另案，main/kernel）。

## 15. 第七轮：store-before-VM（终局候选）

### 15.1 改动（leaf H）
| 文件 | sha256 |
|---|---|
| modules/模块12.../src/view/nodeFactsStore.ts（merge/applyStoreFirst） | 166c376c…2b88 |
| modules/模块12.../src/view/index.ts | 804a8e6e…ec23 |
| modules/模块12.../__tests__/nodeFactsStore.p5.storeFirst.test.tsx（新） | cf40c53b…b76a |
| cherry.../services/subagent/subagentTerminal.ts | 35709322…557d |
| cherry.../pages/agents/hooks/useClusterTreeActions.ts | d7e0ceef…488f |
| 相关测试（subagentTerminal.* / useClusterTreeActions / blockFirst/deferBlock 配置） | 见叶 H 回报 |
| .trae/documents/20261122_模块12_store先于VM.md | 6541abc4…6949 |

- 事件入口先 pplyStoreFirstTerminalFacts(target)（merge，不删兄弟）→ 再 registry/VM；store-first ON 时帧路径强制 defer-block（块 setTimeout(0)、事件只 enqueue）；record 路径在 driveTo 前写 store。开关 __eureka_p5_store_first（默认 ON，false 旧行为）。
- 红先证：顺序 ['fact','driveTo']（OFF ['driveTo']）；ON 终结 VM 收敛 ⇒ **canvas Δ0 / target IsoNode +1**；OFF ⇒ canvas +1（对照臂红）。

### 15.2 回归
module12 566 passed / 3 failed（3 为改前既有）；	sc RC0；cherry subagentTerminal 26/26、blockFirst 6/6、deferBlock 5/5、f2batch 3/3、flushSync 3/3、serialization 4/4、useClusterTreeActions 13/13；ClusterTree 代表组 14/14 + 3 文件 PASS；R2TerminateAction 3 项预存失败（__eureka_p5_store_first=false 复跑形态一致 ⇒ 非本变更）。

### 15.3 5 样本 A/B（store-first ON + narrow + defer-block）
`
B = 136.4 / 130.3 / 121.4 / 118.2 / 123.9 / 120.8 / 104.2
B n=7 min=104.2 p50=121.4 p95=136.4 max=136.4  (<300 = 7/7)  ← 目标 B≤191 达成
D = 200.2 / 281.9 / 210.0 / 199.5 / 201.9 / 178.7 / 454.3
D n=7 min=178.7 p50=222.2 p95=454.3 max=454.3  (<300 = 6/7；唯一 454.3 = A_main 350.1 离群)
A n=7 p50=99.2 max=350.1
`

### 15.4 21 收口：**BLOCKED（不判）**
- 计划 10 批 ×4；实际 9/10 批次在 ~6s 失败（cdp_unreachable: opening handshake timed out），仅 1 valid（B=126.9 / D=221 / A=94.1）。
- 按纪律：**环境不足 → BLOCKED，不判 PASS/FAIL**。需在稳定窗口重跑 21。

### 15.5 结论
- **renderer 结构改造成功**：store-before-VM 把 B 从 p50 260.8 降到 **121.4**（p95 136.4），D p50 **222.2**（<300）；根因即「VM 先折叠事实导致首拍整 canvas 渲染」，提前写 store 后 flip 由 per-id 订阅驱动。
- **D p95 取决于 A_main**：7 样本中唯一超标项 D=454.3 由 A_main=350.1（kernel guardian 离群）造成，非 renderer。
- **KPI 仍未判**（n=1 <21，环境 BLOCKED）。恢复稳定后只需跑 21 即可给出终局。
