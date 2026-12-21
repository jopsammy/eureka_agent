# F02-DEEP10 · 第十轮「renderer 主线程减负四项 + 同实例交错配对 A/B」技术附录

> **身份**：F02-R10 组 lead｜2026-11-10｜f34 支线｜offset 45（vite 5218 / cdp 9378 / api 23378）。
> **环境**：共享核 4096（pid 20004）/ 桥 8770（pid 3084）**只读 attach，未重启**；人类 Cherry 23333 **未触**；dev-45 fresh userData（最终轮）；F40 唯一入口。
> **主阅读入口**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND10.html`（9 图；图1 为 R1→R10 六线图）。
> **文本同叙事版**：`ledger/F02_ROUND10_BRIEF.md`。上一轮：`F02_DEEP_DIVE_9.md` / `F02_ROUND9_BRIEF.md`。
> **变更档**：`.trae/documents/20261110_模块0_F02第十轮renderer主线程减负与配对AB.md`。
> **四锚已读**：f34 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（读取时间 2026-11-10）。
> **显式加载**：`G0-zero-mask-meta-discipline-ritual`（lelouch，主线程锚定）+ `popper-sword` → coding 域；按需 `performance-lowering-meta`（本轮未触发下移）。
> **未宣称**：f34 完全闭合；＜300ms 达成；任何 `BLOCKED/UNDECIDABLE` 为产品红/绿；A/B 无收益 ≠ 产品无问题。

---

## 〇、首屏结论（A/B 已定，矩阵见 §五）

| # | 杠杆 | 配对 A/B（同实例/同剧本/交错） | 裁决 |
|---|---|---|---|
| P1 | 共享 facts store 单订阅 | n=21/21；D_total **+121.4ms**（t=5.02，wins 0/7）；B_render +124.8；store→commit −17.2 但 commit→DOM **+158.9** | **ROLLBACK**（默认 OFF） |
| P2 | 跳过已确认终态节点的子树重探 | n=42/42（追加 7 对）；D_total **−10.6ms**（t=−0.80，wins 7/7）；B_render −10.5（t=−1.0） | **ROLLBACK**（不显著） |
| P3 | 集群树结构/状态分段（稳定节点/布局） | n=21/21；D_total **−0.2ms**（t≈0）；B_render −8.3（t=−0.82）；A_main +10.1（t=2.05） | **ROLLBACK** |
| P4 | A_main 事件驱动 mirror 唤醒 | n=21/20；D_total **−64.7ms**（t=−2.26，wins 6/1）；B_render −50.1（t=−2.48）；A_main −25.3（t=−2.69）；**帧→renderer −378.1ms（t=−7.34）** | **KEEP**（默认 ON） |

**一句话**：R10 把四项都实现并逐项做了同实例交错配对 A/B。**只有 mirror 事件唤醒（P4）取得统计显著且方向一致的收益**（把 stop 确证提前，使终态帧落在 renderer 空闲窗口，帧→renderer 从 ~420ms 降到 ~4ms）。共享 store 用 `useSyncExternalStore` 把原本被 React 批处理的两次 `setState` 拆成两次同步提交（commit→DOM +159ms），净效果更差；跳过重探与结构分段分别只有 −10.6ms / −0.2ms，不显著/无总收益——按纪律回滚，不硬留。

---

## 一、G0 调度与拓扑（task_id 台账）

- **角色**：主线程/集群根（显式点名锚定 lelouch）。四叶并行实现、主线程负责集成/live/复算/报告。
- **拓扑**：4 个独立写面并行（P1 renderer hook/store；P2 renderer Trigger；P3 module12 domain/view；P4 main+preload），无共享文件冲突；集成后单实例 live。
- **独立复算**：`analyze_r10.py` 从 `out/*/timeline.json` + 主进程日志独立重算 A_main/B_render/内部分段与配对 A/B；HTML 与数字同源。
- **任务台账**：

| WP | 内容 | subagent_type | actual agent id（task_id） | 状态 |
|---|---|---|---|---|
| WP1 | 共享 facts store 单订阅 | general | `ses_e3eb980f8ffeEKl26UqbonQIcK` | 已完成（A/B 后回滚默认） |
| WP2 | 跳过已终态节点重探 | general | `ses_e3eb966d8ffegL7c2P42kvmvok` | 已完成（A/B 后回滚默认） |
| WP3 | 结构/状态分段（稳定节点/布局/points） | general | `ses_e3eb944b1ffetzQu2wuCq2J2gF` | 已完成（A/B 后回滚默认；布局 memo 已接生产但默认 OFF） |
| WP4 | A_main mirror 事件唤醒 + 运行时 A/B | general | `ses_e3eb91b3effe5V1oTfmLxSTBva` | 已完成（KEEP，默认 ON） |

> 主线程 G2 closeout 待四锚 append 后统一登记；本卷不宣称全局闭合。

---

## 二、popper-sword 六步（coding 域）

| 步骤 | 本轮落点 |
|---|---|
| ① 定标尺 | 不变量：(a) `A_main+B_render=D_proj`（逐样本）；(b) 每 stage 首次打点；(c) A/B 必须机判开关（renderer_flags / stop_tuning 回显）；(d) 交错配对控制漂移；(e) 终态判定仍为 `pollBusy` 三态（mirror 唤醒只作时序提示）。 |
| ② 布探针 | renderer `__f02m`：stream/handle/evt/store_pre/store_post/commit/paint/vm/probe_skip；主进程 `F02R9 A stage` + `F20 terminal frame emitted`；新增 A/B 回显（`renderer_flags.r10_*` / `stop_tuning.mirrorWake`）。 |
| ③ 证据勘察 | `useClusterTerminalFacts` / `clusterTerminalFactsStore` / `ClusterTreeTrigger` / `ClusterTreeCanvas` / `ChildSessionCoordinator` / `applyKernelBusyMirrorEvent`。 |
| ④ 注入设计 | 不注入故障；开关运行时切换（同实例、同剧本、交错配对）；`ENSURE madoka` 只在 chatbox 时点击（避免 busy 相误切换 OFF）。 |
| ⑤ 先红+归因 | 每 WP 单测均带反事实红先证（红文件/反事实断言），主线程复跑绿；live 侧以 paired t + 胜场判读。 |
| ⑥ 收口 | 只有 P4 显著 → KEEP；P1/P2/P3 回滚并保留 opt-in 代码与证据；Worker 未做登记 NOT_DONE。 |

**测试装置/环境事故**：本轮 live 前半段被「共享核累积 ~6865 会话 + 启动期 kernel mirror 全量回填」拖慢（12s 冷样本、CDP 注入超时）。处置：fresh userData + 用**既有产品 env 旋钮**把回填限到 1 页 100 条（`EUREKA_KERNEL_MIRROR_PAGE_LIMIT=100` / `MAX_PAGES=1`），复现 R9 的 ~100 会话实例；**未重启/未清理共享核/桥**。该配置记入 §九。

---

## 三、四项实现（文件 / 语义 / 回退）

| 项 | 文件 | 语义 | 开关 |
|---|---|---|---|
| P1 | `renderer/src/services/subagent/clusterTerminalFactsStore.ts`（新）；`pages/agents/hooks/useClusterTerminalFacts.ts` | 模块级按 root 分桶、单监听/单订阅/稳定快照；hook 用 `useSyncExternalStore` | `__eureka_facts_store_shared`（默认 **false**） |
| P2 | `pages/agents/hooks/subtreeProbeSkip.ts`（新）；`ClusterTreeTrigger.tsx` | 终态且无新 run 证据的子节点跳过 subtree 重探；根恒探测 | `__eureka_subtree_skip_terminal`（默认 **false**） |
| P3 | `modules/模块12/.../domain/clusterTree.ts`、`clusterIsoGeometry.ts`、`view/ClusterTreeIso.tsx`、`domain/f02R10Switches.ts`（新） | 全字段值相等复用 node/point；布局按结构签名缓存；`ClusterTreeTrigger` 接 `memoizedLayoutClusterTree` | `__eureka_tree_stable_nodes`（默认 **false**） |
| P4 | `main/.../channels/ChildSessionCoordinator.ts`、`EurekaAgentService.ts`、`sessionStreamIpc.ts`、`preload/index.ts` | confirm 循环 `race(sleep, waitForChange)`；mirror 事件唤醒；内部 IPC `agent-session-stream:set-stop-tuning` | 主进程 `STOP_MIRROR_WAKE_ENABLED`（默认 **true**）；运行时可 A/B |

**语义红线**：P4 不改变 `pollBusy` 三态（unknown ≠ 已停；idle 必须在一致性回写之后）；P1/P2/P3 不触碰 F6（不抢先终态）、不改 `terminalFacts` 单调/run 门；P3 用全字段深比较（非裁剪比较），宁少复用不陈旧。

---

## 四、配对 A/B 明细（同实例 / 同剧本 / 交错）

> 设计：每项 ON/OFF 在同一 dev-45、同一 probe、同一 tier（single）、交错顺序（ABBA）；样本按 3/例，7 例/臂；配对 = 同一 run index 的样本均值之差（ON−OFF）。P2 追加 7 对（共 14 对）以提功效。

| 项 | n ON/OFF | D_total p50 ON/OFF | Δmean (t) | wins ON/OFF | B_render Δmean (t) | A_main Δmean (t) | store→commit Δmean (t) | commit→DOM Δmean (t) | 裁决 |
|---|---|---|---|---|---|---|---|---|---|
| P1 facts | 21/21 | 483.8 / 311.3 | **+121.4 (5.02)** | 0/7 | +124.8 (5.02) | +0.2 (0.04) | −17.2 (−2.81) | **+158.9 (7.61)** | ROLLBACK |
| P2 skip | 42/42 | 641.8 / 664.6 | −10.6 (−0.80) | 7/7 | −10.5 (−1.00) | +1.2 (0.26) | +0.5 (0.25) | +26.1 (0.88) | ROLLBACK |
| P3 stable | 21/21 | 624.0 / 615.4 | −0.2 (−0.01) | 4/3 | −8.3 (−0.82) | +10.1 (2.05) | +2.4 (1.37) | +17.3 (0.51) | ROLLBACK |
| P4 mirror | 21/20 | 647.6 / 729.3 | **−64.7 (−2.26)** | **6/1** | −50.1 (−2.48) | −25.3 (−2.69) | +13.9 (4.07) | +251.8 (7.45) | **KEEP** |

**判读**：
- **P1**：共享 store 让 `store→commit` 快 17ms，但 `useSyncExternalStore` 的两个订阅者各自触发同步更新（外部 store 更新不走 React 事件批处理），形成两次提交；`commit→DOM` 从 ~32ms 涨到 ~238ms。净效果 +121ms → 证伪「共享 store 单订阅能削 commit」的**实现假设**（底层观察成立，但 React 批处理已经把旧路径合成一次提交）。
- **P2**：追加到 14 对后效应从 −27.8ms 收缩到 −10.6ms、t=−0.80；方向一致但不显著。按「只保留显著收益」回滚。
- **P3**：single 树只有 2 个节点，结构复用收益被常数开销淹没；总延迟无差（t≈0）。树规模效应应在 parent/deep/long-tail 上另行检验，本轮不以外推冒充。
- **P4**：mirror 事件唤醒让 stop 确证不必等固定 50ms 拍；更关键的是**把终态帧发射提前到 renderer 尚未进入 follow-up 忙碌窗口之前**——`frame→renderer` 从 OFF 的 p50 420.6ms 降到 ON 的 3.9ms（t=−7.34）。这是本轮唯一强显著、方向一致的杠杆。

---

## 五、七类矩阵（最终生产默认：facts off / skip off / stable off / mirror on）

| 场景 | n | D_total p50 | p95 | std | A_main p50 | B_render p50 | 帧→renderer p50 | store→commit p50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| single | 21 | 363.4 | 757.1 | 160.9 | 119.0 | 231.4 | 4.8 | 170.4 |
| tool-in-flight | 21 | 361.7 | 783.4 | 192.2 | 115.0 | 228.3 | 4.3 | 165.6 |
| chain | 21 | 353.2 | 794.4 | 151.8 | 115.0 | 229.5 | 4.5 | 170.2 |
| parent | 24 | 440.0 | 839.4 | 177.1 | 186.0 | 244.6 | 2.6 | 183.2 |
| deep | 24 | 472.8 | 816.8 | 150.0 | 161.0 | 248.8 | 4.2 | 183.8 |
| multi-session | 20 | 378.6 | 864.1 | 214.4 | 122.5 | 247.8 | —（collector 无 marks） | — |
| long-tail | 22 | 456.6 | 831.5 | 155.1 | 195.5 | 242.9 | 4.0 | 181.9 |

- **七类全部 ≥20，总有效矩阵 153**（21+21+21+24+24+20+22）。**multi-session 本轮可观测（20）**：干净实例（mirror 回填限 100）下第二 root 的稳定 UI 绑定成立；R9 的 BLOCKED 是当时实例/负载下的产物，不是永久不可测。
- 延迟随树深/扇出上升：parent/deep/long-tail 的 A_main 明显高于 single/tool/chain（更长的 stop/级联窗口）；B_render 始终是最大段。
- **双峰**：single 21 个样本中约 15 个落在 324–418ms，5 个落在 690–765ms；后者对应 `frame→renderer` ≈440ms（终态帧再次撞上 renderer 忙碌窗口）。这说明 P4 有效但**不保证每次都落在空闲窗口**；p50 好不代表尾延迟好。
- 绝对值仍不可跨环境比较（共享核 ~6865 会话 vs R9 ~100）；结构结论优先。

---

## 六、B_render 内部结构（代表样本 + tier p50）

代表样本（single，最接近 p50 363.4）：`D_total=363.4`；`D_abort=54.0`、`A_main=126.0`、`B_render=230.4`。B_render 内部：

| 段 | ms | 占 B_render |
|---|---:|---:|
| 帧→renderer（stream） | 6.4 | 2.8% |
| stream→store_pre | 2.4 | 1.0% |
| store apply | 0.0 | 0.0% |
| store→commit | 175.2 | 76.0% |
| commit→DOM | 46.4 | 20.1% |
| （DOM→paint，提交后帧） | 230.8 | 不在 B_render 内 |

- **commit 是当前最大段**（tier p50 store→commit 165–184ms）。P4 已把帧→renderer 压到 p50 2.6–4.8ms；剩余主战场是 React 提交本身（终态事实 + 树/面板重渲）与浏览器提交/绘制。
- 帧→renderer 的 p95 仍达 360–454ms（parent/deep/tool/chain/long-tail）：尾部是「帧到达时主线程正忙」的窗口碰撞，而不是 IPC 投递慢。
- multi-session 的 collector 不读 renderer marks，故该行分段显示 `—`；其 D_total/B_render 仍由主/核/DB 面独立取得。

---

## 七、R6→R10 结构对比

| 轮 | D_total p50 | A_main | B_render | n | 环境 / 备注 |
|---|---:|---:|---:|---:|---|
| R6 | 535.1 | 132.5 | 389.5 | 22 | O5 binary rebuild |
| R7 | 597.4 | 145.0 | 439.0 | 20 | P1-a/P1-b/P2/F6 |
| R8 | 485.0 | 133.0 | 350.7 | 25 | P1-b OFF；facts ON |
| R9 | 753.4 | 167.0 | 579.9 | 31 | fresh 实例 + 共享核 ~100 会话 + 人类 Cherry |
| R10 | **363.4** | **119.0** | **231.4** | 21 | 最终默认（mirror ON；P1/P2/P3 回滚）+ 共享核 ~6865 会话 + mirror 回填限 100 |

- 结构上：B_render 仍是主导（R10 约 64% of D_proj），但比 R9 的 78% 明显下降；A_main 从 167→119（P4 的 stop 确权提前）。
- **绝对毫秒不可比**：R10 的 363.4 不是「比 R9 快 390ms」的因果结论；可归因的是 P4 的配对 A/B（−64.7ms，t=−2.26）。R9 的 753 受当时实例/负载影响。
- R10 仍未跨 300（gap +63.4ms）。

---

## 八、为什么仍不能宣称 ＜300ms

- **R10 single p50 = 363.4ms，距 300 = +63.4ms**；p95 = 757.1ms。尺寸上已经比 R9 接近很多，但**未达标**。
- 逐项物理下限（single 代表样本）：
  - `D_abort ≈ 52.7ms`（点击→核停）：O5 后的核 abort 底噪；不可能归零。
  - `A_main ≈ 119.0ms`（record→帧）：stop 确证 + 核/镜像释放 busy + 事件传输；P4 已把其中 25ms 削掉，剩余仍受「核/镜像何时真正 idle」约束。
  - `B_render ≈ 231.4ms`：其中 `store→commit 170.4ms`（React 提交终态事实 + 树/面板重渲）+ `commit→DOM 48.4ms`（浏览器提交/样式/布局）+ `帧→renderer 4.8ms`。
- 因此剩余 ~63ms 只能从 **React 提交**或 **A_main** 里省：需要把 `store→commit` 砍掉 ~1/3，或把 `A_main` 再砍一半。P1（共享 store）和 P3（结构分段）都没有做到——P1 因双同步提交反噬 +121ms；P3 在 single 树上无总收益。**Worker/Offscreen 卸载树构建/布局/流式派生**是下一候选，但本轮按可选项未做（NOT_DONE），不冒充收益。
- **尾部**：5/21 样本仍 ~700ms（帧撞忙碌窗口）。即便 p50 达到 363，用户仍会偶发感到「慢一拍」；p95 757 是比 p50 更诚实的体验指标。
- 不宣称 ＜300ms，也不把「R10 363 比 R9 753 小」当成跨环境因果结论。

---

## 九、环境、confound 与诚实边界

- **共享核 4096 / 桥 8770**：全程只读 attach，未重启。共享核已累积 **~6865 个会话**（跨轮共享，未清理）；R9 当时约 100。绝对毫秒不可跨环境比较。
- **dev-45**：fresh userData；用产品既有 env 旋钮把 kernel mirror 启动回填限制为 **1 页 100 条**（`EUREKA_KERNEL_MIRROR_PAGE_LIMIT=100` / `MAX_PAGES=1` / `RECONCILE_BUDGET_MS=15000`），复现 R9 的 ~100 会话实例；正常 birth 登记不受影响。未改产品契约/未改默认行为。
- **probe 修补（测量装置，不是产品）**：每例 warmup + 单 root 复用；每样本后 kernel-direct abort root follow-up；madoka 只在 chatbox 时点击（避免 busy 相误切换）；per-sample stall cap 按 tier 分档。所有修补均记录在本目录脚本 diff。
- **F40**：每例 ≤120s（适配器执行）；总批次为有界步进（固定步数 + 全局 deadline）。
- **清理**：`cleanup.json` verdict=**PASS**——5218/9378/23378 全 FREE；共享核 4096 owner 20004 / 桥 8770 owner 3084 前后不变；23333（pid 27772）未触；avail 17414MB。
- **不触碰**：`public/`、`current-note.md`、`DECISION_SHEET`、23333。
- **不再重跑**：H6 专用通道 / flushSync / DOM-only fastpath / F6 抢先终态（R9 已证伪或人类永久否决）。

---

## 十、证据 / 复算 / 三值

- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`。
- **原始 timeline**：`test_reports/f34/w3i/f02deep10/out/ab_*/timeline.json`、`out/r10_matrix_*/timeline.json`。
- **主进程日志**：`f02deep10/dev45_f02deep10_stdout.log`（`F02R9 A stage` / `F20 terminal frame emitted` / `F20-MIRROR-DIAG`）。
- **统计**：`f02deep10/stats_round10.json`（独立复算）。
- **复现**：

```powershell
python test_reports\f34\w3i\f02deep10\analyze_r10.py
python test_reports\f34\f02_report\charts_round10\make_round10_report.py
# -> F02_TERMINATION_REPORT_ROUND10.html + charts_round10/*.png
```

- **三值**：
  - P1/P2/P3 实现 = 已闭合（代码 + 单测 + typecheck），**净收益 = 无显著收益（回滚默认 OFF）**；
  - P4 实现 = 已闭合（代码 + 单测 + typecheck），**净收益 = 显著（KEEP，默认 ON）**；
  - 七类矩阵 = **已闭合（7/7 ≥20，总 153）**；
  - ＜300ms = **未达**（single p50 363.4，gap +63.4；p95 757.1）；f34 完全闭合 = **未宣称**；
  - Worker 卸载 = **NOT_DONE**（可选；本轮未兑现，不冒充）。

---

## 十一、三段交接（rules-5；不宣称 f34 闭合）

### (1) 工程过程
四锚+note 已读 → G0/lelouch + popper-sword→coding → 4 叶并行实现（P1/P2/P3/P4）→ 集成 typecheck web/node RC0 + module12 tsc RC0 + 目标测试全绿 → fresh dev-45（mirror 回填限 100）→ preflight PASS → 4 项交错配对 A/B → 裁决（P4 KEEP；P1/P2/P3 ROLLBACK）→ 代码默认切回旧路径 → 最终默认矩阵 → analyze → HTML → 文档/四锚 append → 清理。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| P1/P2/P3 实现 | 已闭合（代码+单测+typecheck） |
| P1/P2/P3 净收益 | 无显著收益（回滚，默认 OFF） |
| P4 实现 | 已闭合 |
| P4 净收益 | 显著（KEEP，默认 ON） |
| 七类矩阵 | 已闭合（7/7 ≥20，总 153；multi-session 本轮 20 可观测） |
| ＜300ms | 未达（single p50 363.4，gap +63.4；p95 757.1） |
| f34 完全闭合 | 未宣称 |

### (3) 接续入口
① 若继续逼近 300ms：优先攻 **renderer 主线程可用性**（P4 已证明「让帧落在空闲窗口」有效）；可评估 Worker 卸载树/布局/流式派生（本轮 NOT_DONE）；② P3 的树规模效应应在 parent/deep/long-tail 上单独 A/B，不在 single 上外推；③ multi-session 先解决第二 root 稳定绑定；④ 不以本卷当 f34 闭合，不把 BLOCKED/UNDECIDABLE 当产品红/绿。

---

*F02-DEEP10｜2026-11-10｜共享核 4096 / 桥 8770 只读未重启；23333 未触｜P4 KEEP（D_total −64.7ms，t=−2.26；帧→renderer −378ms）；P1/P2/P3 ROLLBACK｜不宣称 ＜300ms / f34 闭合*
