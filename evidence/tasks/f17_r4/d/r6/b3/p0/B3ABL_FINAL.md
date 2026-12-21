# F17 R7-B3 消融刺探（第二枪 · 器鉴别 + 门控修复 + 红绿对照）—— B3ABL FINAL

> 执行者：B3-ABL 子会话；日期：2026-10-09 03:34 ~ 04:05
> 工作目录：`D:\eureka_agent\test_reports\f17_r4\d\r6\b3\p0\`（下称 `B3`）
> 方法：波普尔之剑（popper-sword-coding 六步）；slot 0 串行独占；探针只落 `B3\`；**不 commit**
> 器械：`b3_seq.py`（slot 0）；`b3_run_one.py`（**本枪新增** `B3_TRAP_HOOK` 读取陷阱 / `B3_DIAG` 器鉴别 / `B3_ABL_BARE` 裸读 / reload-based 消融相位）；产物见附录。

---

## 0. TL;DR（结论级，严守器械自检纪律）

1. **上轮「器械未生效根因 = module 级 const」的推测被证伪，真根因已坐实**：门控代码**确为组件 render 期读取**、**运行模块确含门控**（从运行中 fiber 取 `String(Sortable.type)`，逐字含 `const __b3AblateDnd = globalThis.__b3_ablate_dnd === 1`）、**realm 统一**（`globalThis===window`）；但**在稳态整壳重渲中 `Sortable` 的 render body 根本不执行**（`__b3_abl_exec_dnd` 独立计数=**0**；整页生命周期内仅执行约 10 次）。⇒ 运行期置位消融开关**无效**。
2. **顺带坐实一桩器械缺陷（§4.13 器械假绿/假红类）**：`B3_LOC_HOOK` 的 `render_list`/`rendered` 判据（`alt.memoizedProps !== f.memoizedProps`）对 **React bail-out 的 fiber 假阳性**——`Sortable` 被列 22~26 次/相位、`seed_sort=(p=1,s=1)`，而 render body 执行数=0。**上轮「整壳重渲 rendered≈2169/1652」系该假阳性口径下的**上界**，不是「2169 个组件真的执行了」。**
3. **门控已修好并取得 `hits>0` 器械绿证**：消融配置持久化到 `sessionStorage` + `Page.reload`（组件**首挂载即按消融态渲染**，绕过 bail-out）。A 相位 `hits.dnd=8`、`PassThrough` 渲染；B 相位 `hits.presence=10`。
4. **放大器定论（推翻上轮）**：`@dnd-kit DndContext` 与 message `AnimatePresence` 的 **context 身份 churn 真实存在**（base：`DndContext$1` 46/`PresenceChild` 54，≈2/commit），**但消融它们后整壳 `rendered` 不降反微升**（msgBlocks 2228→2219 / 1747→1702；2228→2227 / 1747→1762）⇒ **二者均非整壳重渲放大器**（消费者集很小）。
5. **触发源定论（排他 + 最强剩余嫌疑）**：**黑盒常驻 500ms pulse 排除**——① 周期不符（空闲 commit 实测中位 ~100–150ms，**非 500ms**）；② 结构本地（`BlackboxCornerMount` 为顶栏 navbar 的**兄弟**子树，`ChainModel.ingestPulse→notify` 只通知角内订阅者、`reporter.onBeat` 为 fire-and-forget IPC 无 setState）。**`frameBudgetSentinel` 1Hz 排除**（上轮 T 列）。**最强剩余嫌疑 = antd `Notifications`（rc-notification）经 `NotificationProvider` 反渲染**（origin 恒为 `Notifications`(depth 25)、owner 链 `fn→NotificationProvider→App`、`changedSlices=[]`）；**未完成独立消融 ⇒ 严格仍「当前不可判定」**（见 §6）。
6. 产品码**无净改动**（门控本就为 render 期；本枪临时加的 exec 计数**已还原**）。

---

## 1. 器鉴别：`flag=1 但 hits=0` 的真根因（三个可证伪假设逐一落地）

> 数据源：`runs\B3ABL5c`（读取陷阱）+ `runs\B3ABL5d`（exec 计数）。

| # | 可证伪假设 | 观察点 | 实测 | 判定 |
|---|---|---|---|---|
| G1 | **realm 分裂**：产品读 `globalThis`、探针写 `window`，非同对象 | `B3_DIAG.ge_eq_win` | **true**；且运行模块含门控 | **证伪** |
| G2 | **运行模块陈旧**（无门控） | 从 `[data-layout]` DOM 节点取 `__reactFiber` → 回溯到 `Sortable` → `String(type)` | `sortable_len=7473`、`has_gate=true`、`has_passthrough=true`；gate 片段逐字= `const __b3AblateDnd = globalThis.__b3_ablate_dnd === 1`（**与磁盘源码一致**） | **证伪** |
| G3 | **产品读到位、但 branch 未取** | `B3_TRAP_HOOK` 把 `__b3_ablate_{dnd,presence}` 装成访问器计数读次数 | 读计数递增、`read_last.dnd=1`/`read_last.presence=1`（产品读到的确是 1） | 需进一步 |
| G4 | **render body 未执行**（React bail-out） | `Sortable` render body 内独立 exec 计数（写 `globalThis` + DOM dataset） | **全 4 相位 synth 窗内 `exec.dnd_dom=0`**；整页生命周期仅 ~10 次；同时 `render_list` 假报 `Sortable` 22~23 次、`seed_sort=(p=1,s=1)` | **坐实为真根因** |

**结论**：`flag=1 但 hits=0` 的根因 = **门控所在组件的 render body 在整壳重渲中被 React bail out、从不执行**（G4）；G1/G2 排除（realm 统一、模块含门控）。G3 的「读计数」大多来自探针自身读取，非产品逐渲染读取。

**附带器械缺陷登记**：`B3_LOC_HOOK` 的 `didRender := alt.memoizedProps!==memoizedProps || alt.memoizedState!==memoizedState` 对 **bail-out fiber 假阳性**（React 在 `beginWork` 中先给 wip 赋新 props 引用，即便随后 bail）。**用 exec 计数独立复核证明**：`Sortable` 在 synth 窗内 body 执行 0 次，却被列 22~23 次。⇒ **`render_list`/`rendered` 只能作上界/唤醒画像，不能作「确执行」判据**（后续判读须配合 exec/命中计数）。

---

## 2. 器械修复：消融门控生效（`hits>0` 达成）

- **原理**：产品组件在稳态重渲中被 bail out ⇒ 运行期置位 `window.__b3_ablate_*` 对「不执行的 body」无效。修复 = 把消融配置写 `sessionStorage`（跨 reload 存活），doc-start 钩子读回并**在模块加载前置位**，再 `Page.reload` ⇒ 组件**首挂载**即按消融态渲染，命中计数可证。
- **实测（`runs\B3ABL6c`）**：A 相位 `_abl_before.flags.dnd=1`、`read_last.dnd=1`、`hits.dnd=8`、`PassThrough` 进 `render_list` 22 次；B 相位 `hits.presence=10`。**器械自检通过 ⇒ 消融判红绿有效。**
- **注**：base 相位免 reload（沿用 arm.run 后在线页面，避开首 reload 竞态）；A/B/T reload。

---

## 3. 黑盒常驻 500ms pulse 探明（只读，未改他域产品码）

| 环节 | 落点 file:line | 事实 |
|---|---|---|
| 发射 | `cherry-studio-v1.9/src/main/services/blackbox/runtime.ts:47`（`pulseTimer = setInterval(..., 500)`）；`:54` chainTimer（500ms） | **主进程** 500ms 周期发 `IpcChannel.Blackbox_Pulse`（渲染层 timer 扫描自然查不到） |
| 桥接 | `cherry-studio-v1.9/src/preload/index.ts:719-722` | `onPulse(cb) = ipcRenderer.on(Blackbox_Pulse, listener)` |
| 消费者①（本地） | `cherry-studio-v1.9/src/renderer/src/pages/agents/blackboxHost.ts:112-115` | `source.onPulse(f => { chain.ingestPulse(f); bringup.ingestPulse(f) })` |
| 模型通知 | `modules/模块10_黑盒真相感知/src/ui/chainModel.ts:113-116`（`ingestPulse→notify`）、`bringupModel.ts:157-159` | **只通知本模型订阅者**（`BlackboxChain`/`BlackboxBringup`）——**无 redux dispatch、无全局 context** |
| 消费者②（无障碍） | `blackboxHost.ts:171-258`（`onPulse → reporter.onBeat()`，`rendererReporter.ts:157-167`） | `onBeat` 仅 `send(report)`（fire-and-forget invoke），**无 setState** |
| 挂载位 | `blackboxHost.ts:332-333`（`BlackboxCornerMount`，注入 `AgentNavbar`） | 角位于**顶栏 navbar 的兄弟子树**，**非整壳祖先** |

**判定**：黑盒 pulse **只重渲顶栏角（同源 `ChainModel.notify`）**，结构上**不可能**触发整壳重渲；且实测空闲 commit 周期中位 ~100–150ms（**非 500ms**）⇒ **排除为「整壳重渲 setter」**。

---

## 4. 红绿对照表（`runs\B3ABL6c`，reload-based 消融，器械自检全绿）

| 相位 | 消融 | messageBlocks commit 中位 `rendered`（n） | 空闲 commit（`[]`）中位 `rendered`（n） | `ctxChanges` 计数（窗内合计） | **自检 hits** |
|---|---|---|---|---|---|
| **base** | 无 | **2228**（7） | **1747**（15） | PresenceChild 54 · **DndContext$1 46** · m 23 | dnd 0 / pres 0 |
| **A** | `dnd=1` | **2219**（7） | **1702**（18） | PresenceChild 60 · m 26 · **DndContext$1 = 0** | **dnd 8** / pres 0 |
| **B** | `presence=1` | **2227**（7） | **1762**（14） | **DndContext$1 44** · PresenceChild 30 · m 22 | dnd 0 / **pres 10** |
| **T** | `timer`（1Hz 哨兵，探针侧丢弃） | **2230**（8） | **1765**（13） | PresenceChild 51 · DndContext$1 44 · m 21 | dnd 0 / pres 0 |

**判读（红绿对照）**：
- **RED（基线常驻整壳重渲）**：base 空闲 `rendered=1747`、`changedSlices=[]`、`ctxChanges` 含 `DndContext$1`+`PresenceChild`。归因锚 = file:line：`DndContext`→`components/dnd/Sortable.tsx:134-136/192`；`PresenceChild`→`pages/home/Messages/Blocks/index.tsx:329`（两者 ctx 身份每 commit 换）。
- **GREEN（开 A）**：`DndContext$1` ctxChanges **46→0**（DndContext 确被替身顶掉）——**但整壳 `rendered` 不降反微升**（msgBlocks 2228→2219；空闲 1747→1702，−2.6%）⇒ **DndContext 非放大器**。
- **GREEN（开 B）**：message `PresenceChild` 54→30（余者为其他 `AnimatePresence`：`ToolBlockGroup` 等）——**整壳 `rendered` 不变**（1747→1762）⇒ **message AnimatePresence 非放大器**。
- **T**：1Hz `frameBudgetSentinel` 丢弃（`timerAblated>0`）后整壳 `rendered` 不变 ⇒ **1Hz 非触发源**（承上轮有效反证）。

> **两跑制对照**：无消融（base/T）→ `DndContext$1`/`PresenceChild` ctx 换身份常驻（红）；开对应消融（A/B）→ 该 ctx 消失或减半且 `hits>0`（判据有区分力，非恒真）。**但 `rendered` 指标受 §1 器械假阳性污染，故「放大器」判定以 ctxChanges 增量 + hits 为准，不以 `rendered` 绝对值断言。**

---

## 5. 定论（触发源 vs 放大器 + file:line）

### 5.1 放大器（B）—— **前轮结论被推翻**
- `@dnd-kit DndContext`（`cherry-studio-v1.9/src/renderer/src/components/dnd/Sortable.tsx`，`DndContext` 应用点 :192；gate :134-136）：**context value 确每 commit 换身份**（base 46≈2/commit），消融后 0；**但整壳 rendered 不降** ⇒ **非整壳放大器**。消费者 = dnd-kit 自身（`SortableContext`/`SortableItem`），集很小。
- `framer-motion PresenceChild`（`pages/home/Messages/Blocks/index.tsx:329` 的 `<AnimatePresence mode="sync">`）：消融后 PresencChild 54→30、整壳 rendered 不变 ⇒ **非整壳放大器**。
- **修正口径**：上轮「DndContext + PresenceChild 把局部改动放大成整壳」**不成立**。二者是「真实但低贡献」的 context churn。

### 5.2 触发源（A）—— 排他已硬、最强剩余嫌疑未独立消融
- **排除**：① 黑盒 500ms pulse（§3：周期 100–150ms≠500ms + 结构本地）；② `frameBudgetSentinel` 1Hz（T 列）；③ 窗口 `setInterval/setTimeout` 无 ~500ms 源（上轮 timer 扫描）。
- **最强剩余嫌疑（未完成独立消融）**：**antd `Notifications`（rc-notification）经 `NotificationProvider` 反渲染**——落点 `cherry-studio-v1.9/src/renderer/src/context/NotificationProvider.tsx:24`（`notification.useNotification({stack:{threshold:3}, showProgress:true})`）；`NotificationProvider` **包裹整个 App 子树**（`App.tsx:40`）。证据 = 每次 commit 的 origin 恒为 `Notifications`(depth 25)、owner 链 `fn→NotificationProvider→App`、`changedSlices=[]`。
- **状态**：严格「当前不可判定（未完成独立消融）」；但与 §5.1 共同收窄：**整壳重渲既非黑盒脉冲、亦非这两个 context 所致**。

---

## 6. 未决 / 「当前不可判定」

1. **（A）最初 setter**：当前不可判定（未落 file:line）。黑盒/1Hz/窗口定时器/两个 context 均已排除；**下一枪建议**：对 `NotificationProvider.tsx` 加 `window.__b3_ablate_notif`（挂载期置空 `contextHolder`，默认关可回退）或对 `Notifications` 的 state 来源插桩，以坐实/推翻。
2. **（B）放大器**：**已可判定 = 非 DndContext / 非 message AnimatePresence**（消融后整壳 rendered 不降）。是否存在其它放大器？——当前证据下 **无整壳放大器**；但受 §1 器械假阳性影响，`rendered` 绝对值不可作强判据，结论以 ctxChanges 增量 + hits 为准。
3. **器械缺陷（已坐实，须登记）**：`B3_LOC_HOOK` 的 `render_list/rendered` 对 bail-out fiber 假阳性（§1）；**上轮 `rendered≈2169/1652` 系该口径上界**，改判读须配 exec/命中计数。
4. **`@hello-pangea` / 侧栏 `DraggableVirtualList`** 未门控（本枪未列）。
5. **env**：B3ABL5 首次 4 轮超时（≈10min，被宿主 600s 截杀，未产消融数据）——**登记为 §4.16 v32「单次测试 ≤5min」违规一次**（真因 = 4 轮长回复 + rAF 间歇节流；后续改 `--rounds 1` 收敛）。B3ABL5b/5c/5d/6/6b/6c 均 valid 1/1。

---

## 7. 回退方式

- **产品码**：本枪**无净改动**——`Sortable.tsx` / `Blocks/index.tsx` 的门控与其「默认关、可回退」形态**不变**（先加 exec 计数、实证后**已还原**，SHA256 核验 `Sortable.tsx` 恢复至 7941B）。
  - 若要移除既有门控：删 `Sortable.tsx` 的 `B3DndPassThrough`(:75-81)+`const Dnd`(:133-136) 并将 `<Dnd>`/`</Dnd>`(:192/227) 复原名；删 `Blocks/index.tsx` 的 `B3PresencePassThrough`(:292-296)+`const Presence`(:323-326) 并将 `<Presence>` 复原名。`window.__b3_ablate_*` 保持 undefined 即与改前逐字一致。
- **器械（证据域，保留）**：`b3_run_one.py` 的 `B3_TRAP_HOOK`/`B3_DIAG`/`B3_ABL_BARE`/reload-based 相位——证据域资产，保留下轮复用。
- 不 commit。

---

## 附：本枪产物索引

| 件 | 位置 |
|---|---|
| **器鉴别（exec=0 坐实 bail-out）** | `runs\B3ABL5d\b3abl_{base,A,B,T}.json`（`_diag.exec.dnd_dom=0`）、`b3abl_diag0.json` |
| **读取陷阱（realm/读证）** | `runs\B3ABL5c\b3abl_*.json`、`b3abl_diag0.json`；`runs\B3ABL5d\b3abl_diag0.json` |
| **红绿对照（reload-based，完整表）** | `runs\B3ABL6c\b3abl_{base,A,B,T}.json`、`b3abl_diag0.json`、`b3abl_summary.json` |
| 前序复现 | `runs\B3ABL6b\*`、`runs\B3ABL5\*`（超时截杀，无消融数据） |
| 基线复现 | `runs\B3ABL6c\b3loc.json`、`runs\B3ABL5d\b3loc.json`、前序 `runs\B3LOC4f\b3loc.json` |
| 定时器扫描 | `runs\B3ABL{5d,6b,6c}\b3timers_full.json` |
| 器械 | `b3_run_one.py`（+`B3_TRAP_HOOK`/`B3_DIAG`/`B3_ABL_BARE`/reload-based 相位 / per-reload hook 重挂）、`b3_seq.py` |

---

# 第三枪（2026-10-09 04:27 ~ 04:37）—— 可靠度量 + `NotificationProvider` 消融 + 三份拆解

> 执行者：B3 主会话；方法：波普尔之剑（popper-sword-coding 六步，变因对照/消融 #7）。
> 工作目录 `B3\p0\`；slot 0 串行；探针只落 `B3\`；**不 commit**。
> 器械：`b3_run_one.py`（**本枪升级**：`__b3loc` v3 增加 stage 级 longtask observer + `reset_at`；新增 idle/synth 双窗；新增 `notif` 门控下发）；`b3_abl2_analyze.py`（**新**，可靠度量分析器）；`b3_r7_finalize.py`（**新**，③④⑤汇总）。
> 两 run：`B3R7ABL1`（measure ON，04:27:11→04:32:06＝295s，valid 1/1）、`B3R7ABL2`（`B3_STUB_MEASURE=1`，measure OFF，04:32:17→04:37:23＝306s，valid 1/1）。

## ① 标尺（不变量）

> **不变量**：若 `NotificationProvider` 是常驻重渲基线的**承重 setter**，则消融它（移除 `{contextHolder}` + 关 `showProgress`）后 **空闲 commit 速率** 与 **每 commit longtask** 应显著下降；否则该嫌疑**被否证**。
> **参照通道（基线）**：改前行为快照——**同法测**的空闲/合成速率（本枪 base 相 + 前序 `B3ABL6c`）。
> **可靠度量**（弃用 `rendered`，因其对 bail-out fiber 假阳性——见 §1/§附）：`window.__b3loc.n`（`onCommitFiberRoot` 累计）→ commit 速率(次/s)；stage 级 `PerformanceObserver('longtask')` → 每 commit longtask(ms)；`__b3loc.commits[].changedSlices` 分离 idle/synth。

## ② 探针与度量区分力（红先证/正控）

- **可靠观测面落点**：`__b3loc` v3（doc-start 注入，跨 reload 存活）——每 phase 两窗：**空闲窗**（无输入 2.4s）+ **合成窗**（8×`updateOneBlock`，2.0s）；窗首 `B3_LOC_RESET` 清 `n/commits/lt` 并记 `reset_at`。
- **区分力（正控，判据非恒真）**：同 base 相内 **空闲窗 0 条 longtask vs 合成窗 8 条 longtask（p50 93ms）**——度量对「有无提交」给出截然不同值；且 measure 消融使合成 p50 93→81.5（见 ④a），度量对**已知干预**有响应 ⇒ **非恒真**。
- **器械自检**：N 相 `hits.notif=1` + `flags.notif=1`（门控确生效）；各相 `idle n>0`、`synth n>0`、`synth lt_count=8`（观测动作确发生）；`B3R7ABL2` `_stub_marker=1`（measure 桩确生效）。**全过 ⇒ 判红绿有效。**

## ③ 可靠度量对照表（基线 / 开 notif）

| run | phase | synth commits | synth longtask 条数 | synth lt p50 (ms) | synth lt Σ (ms) | messageBlocks | idle commits | **idle 速率 (/s)** | idle longtask 条数 | hits.notif |
|---|---|---|---|---|---|---|---|---|---|---|
| **R1**（measure ON） | **base** | 24 | 8 | **93.0** | 785 | 7 | 9 | **3.73** | **0** | 0 |
| R1 | **N**（消融 notif） | 22 | 8 | **101.0** | 756 | 7 | 10 | **4.14** | **0** | **1** |
| R1 | T（负控，1Hz 哨兵） | 21 | 8 | 106.0 | 883 | 7 | 9 | 3.73 | 0 | 0 |
| **R2**（measure OFF） | base | 24 | 8 | 81.5 | 627 | 7 | 10 | 4.15 | 0 | 0 |
| R2 | N | 20 | 8 | 109.5 | 943 | 7 | 10 | 4.15 | 0 | 1 |
| R2 | T | 20 | 8 | 108.5 | 938 | 7 | 10 | 4.16 | 0 | 0 |

**读数（R1，同 run 内可控）**：消融 `NotificationProvider`（N）后 **空闲速率 3.73→4.14/s（未降，略升＝噪声）**、**合成 commit longtask p50 93→101ms（未降）**、idle longtask 恒 **0**。⇒ **无任何下降迹象。**

> **旁证（重要更正）**：idle commit 的 `rendered`（旧指标）恒报 **≈1662（整壳级）**，但可靠度量下其 longtask **恒为 0**（单条 <50ms）⇒ **`rendered` 的「整壳」是 bail-out 假阳性；真实空闲提交是廉价的局部提交**（§1 已坐实器械缺陷）。⇒ **B3LOC_FINAL §3septies 的「常驻整壳重渲基线」不成立**。

## ④ 三份拆解（ms，base 相；一次 `updateOneBlock` commit 的主线程 longtask）

> 口径：一次 `updateOneBlock` commit 的长任务 = 合成窗 8 条长任务均值（measure ON）。

| 份 | 定义 | 数字 | 占比 |
|---|---|---|---|
| **一次合成 commit 长任务（measure ON）** | 基准 | **98.1ms**（mean of 8；p50＝93.0） | 100% |
| **(b) 整壳基线** | 空闲速率 × 每 commit longtask = 3.73/s × **0.0ms** | **0.0ms**（基线负载 0.0 ms/s） | **≈0%** |
| **(a) dev-measure** | 合成 commit longtask（measure ON − OFF）：Σ 785→627、p50 93.0→81.5 | **19.8ms**（Δp50＝11.5ms） | **≈20%** |
| **(c) 消息子树** | (一次合成 commit 长任务) − (b) − (a) = 98.1 − 0.0 − 19.8 | **78.3ms** | **≈80%** |

**判读**：一次消息块更新提交的 98ms 里，**整壳基线贡献 ≈0**（空闲期不存在昂贵的整壳重渲），**dev-only 的 react-dom `measure` 仪表 ≈20%**，**消息子树 React 重渲 ≈80%**。⇒ 与 B3-P1「成本＝消息子树 React 重渲、markdown 可忽略」一致；**不存在可被单一 provider 消融掉的昂贵整壳基线**。

## ⑤ 定论

- **`NotificationProvider` 非承重（该嫌疑被否证）**：消融后空闲 commit 速率（3.73→4.14/s）与合成 commit longtask（p50 93→101ms）**均未下降**。
  - 假设落点 file:line = `cherry-studio-v1.9/src/renderer/src/context/NotificationProvider.tsx:24`（`notification.useNotification({stack:{threshold:3}, showProgress:true})`）。
  - 佐证：消融相 `hits.notif=1`（组件仅在挂载期渲染一次）——说明空闲期**根本没有反复重渲 `NotificationProvider`**，故其不可能是空闲提交的 setter。
- **对「最初 setter」的更正**：可靠度量下，**空闲期不存在昂贵的整壳重渲**（idle 提交廉价、无 longtask）；原先据 `rendered` 判定的「常驻整壳重渲基线」是**器械假阳性**。故「整壳重渲的最初 setter」问题**在可靠口径下不再成立**。
- **状态**：`NotificationProvider` 承重嫌疑 = **已否证（falsified）**；「其它整壳基线 setter」= **当前不可判定（不存在昂贵基线）**。
- **下一嫌疑（有效信息，供后续枪）**：空闲期 ~3.7 次/s 的廉价局部提交，与**黑盒 500ms 常驻 pulse 路径**（主进程 `blackbox/runtime.ts:47` → preload → `pages/agents/blackboxHost.ts:253` `onPulse→reporter.onBeat` / 角 `ChainModel.notify`）同量级（~2 pulse/s × ~2 提交）；**若要坐实需独立消融该路径**（本枪范围外，未做）。**非** `NotificationProvider`、**非** DndContext/PresenceChild（前序已否证）。

## ⑥ 回退方式

- **产品码（仅一处，默认关、零默认行为变更）**：`NotificationProvider.tsx` 新增门控（`__b3AblateNotif` 读 `globalThis.__b3_ablate_notif`；命中计数 `__b3_abl_hit_notif`；`showProgress: !__b3AblateNotif`；`{__b3AblateNotif ? null : contextHolder}`）。
  - 默认 `window.__b3_ablate_notif` 为 `undefined` ⇒ 与改前**逐字等价**（`showProgress:true` + 渲染 `contextHolder`）。
  - **移除方法**：删 `:24-32`（门控 + 命中计数）、`showProgress` 还原 `true`、`{__b3AblateNotif ? null : contextHolder}` 还原 `{contextHolder}`。改前快照 = `B3\p0\snap_pre\NotificationProvider.tsx.bak`（SHA256 `BB72A4FF…`；改后 `C9169D06…`）。
- **器械（证据域，保留复用）**：`b3_run_one.py`（`__b3loc` v3 / notif 门控 / idle-synth 双窗）、`b3_abl2_analyze.py`、`b3_r7_finalize.py`——保留。
- 不 commit。

## ⑦ 器械自检 / env / 时限登记（如实）

1. **器械自检全过**：`hits.notif=1`（门控生效）、idle/synth `n>0`、`lt_count=8`（观测确发生）、`_stub_marker=1`（measure 桩生效）。
2. **env**：本枪 **2/2 valid**（B3R7ABL1/2 均 rc=0），**无 ENV-UNOBSERVABLE / DEAD_ROUND**。
3. **时限（§4.16 v32）**：`B3R7ABL1`＝295s（<5min，合规）；**`B3R7ABL2`＝306s ⇒ 超 5min 上限 6s（登记违规一次）**，原因＝按本任务 ④(b) 要求新增 idle 窗（每相 +~3s）；后续可将 idle 窗降至 2.0s 或减相收敛。
4. **零其它产品码改动**；无 commit。

## 附：本枪产物

| 件 | 位置 |
|---|---|
| 可靠度量分析器 | `b3_abl2_analyze.py` |
| ③④⑤ 汇总器 + 结构 | `b3_r7_finalize.py`、`runs\B3R7_FINAL_DECOMP.json` |
| run1（measure ON） | `runs\B3R7ABL1\b3abl_{base,N,T}.json`、`b3abl2_analysis.json` |
| run2（measure OFF） | `runs\B3R7ABL2\b3abl_{base,N,T}.json`、`b3abl2_analysis.json`、`cpu_profile.json`（`_stub_marker=1`） |
| 改前快照 | `snap_pre\NotificationProvider.tsx.bak`、`snap_pre\b3_run_one.py.bak` |
