# R15.5f · D_DOM 追平 R13.5（P2 分段 → 红归因 → 最小修复 → 迭代）

> 角色：**R15.5f 新中层（group lead）**。**不自闭合**；最终验收归上级 / 人类。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`；**先布探针后判定**；红归因锚三件套；探测候选不写成结论。
> 组级契约：`test_reports/r15_5f/CONTRACT.md`；变更档：`.trae/documents/20261119_模块12_相机bailout实验开关.md`。
> **R16 未启动**；未跑 E4b / IS；共享核/桥只读；`current-note.md` 未写。

---

## 0. 结论先行

1. **未达成 `D_total p50 < 352.1`，也未达成 `D_DOM p50 ≤ 100`**（最好 p50：`D_DOM 118.2`、`D_commit 96.5`、无离群样本 `D_total 342.3 / 358.4`，n=4，cross_batch）。**停手上报**（依据见 §7）。
2. **P2 分段完成**：opt-in 探针（默认 OFF）记录 commit 后的 DOM 写/读/派发/storage/rAF/Canvas/MutationObserver/longtask；**末端锚定 CPU profiler** 修正了旧映射 1.33–1.44× 拉伸缺陷（D-T1/D-T2），5/5 `accounted/window=99.8–100.7%`。
3. **红归因锚（按 GN-004 更正）**：`D_DOM` 窗口 **75.8–99.3%** 落在一次 **React render**（`runWithFiberInDEV → beginWork` 链，app 全局组件），但其**入口函数按样本不同**：
   - c02/c03/c07/c15：`processRootScheduleInMicrotask → flushSyncWorkAcrossRoots_impl → performSyncWorkOnRoot → renderRootSync → workLoopSync`（「`PRSIM`+`beginWork`」同时出现的精确占比 **53.6% / 58.9% / 62.0% / 60.1%**）；
   - c01：`performWorkUntilDeadline → performWorkOnRoot → renderRootSync → …`（**79.8%，无 `PRSIM`**）。
   ⇒ 「同任务内二次同步 render（微任务）」只对 4/5 成立；c01 是**调度任务**入口。终态属性 `data-cluster-state/terminated` 单次写且早于 commit = **5/6**（c01 窗内无这两条写，RUN1 §4）。`t_ui` 是任务末 MO 投递，不是属性写入时刻（对 5/6 可判；c01 的翻转来源**当前不可判定**）。
4. **最小修复 1 项（默认 OFF）**：`ClusterTreeCanvas.applyCamera` 的 OFF 路径等值 bail（`__eureka_camera_bailout`）→ 同实例 A/B `D_DOM p50 186.5→140.9`（−45.6 / −24.5%）。**部分有效，未跨 100**。
5. **产品默认值杠杆（只测未改）**：`__eureka_r13_nplus=on` → `D_DOM p50 118.2`、`D_commit p50 96.5`；两例无离群 `D_total 342.3 / 358.4`（另两例 `A_main` 390.5/428.9 离群拉高 p50）。**n=4 不足以判定，且属产品默认值决策 → 停手汇报**。

---

## 1. 逐项基线表（p50，ms）

| 分量 | R13.5 参考 | R15.5e A_clean（n=6） | 本轮最好有效 | 目标 | 结论 |
|---|---:|---:|---:|---|---|
| `D_total` | **352.1** | 422.65 | **342.3 / 358.4**（RUN5 无离群两例） | **< 352.1** | **未达成**（p50 483.4，n=4，离群） |
| `A_main` | 118.9 | **125.2** | RUN4 OFF **119.7**；RUN5 p50 261.4（离群 390.5/428.9） | 不劣化 | RUN4 持平；RUN5 离群不可判 |
| `B_render` | 190.6 | **294.2** | RUN5 p50 **222.4**；RUN4 OFF 322.2 | 不劣化 | RUN5 改善 |
| `D_commit` | 132.2 | **134.0** | RUN5 p50 **96.5**；RUN4 ON 112.8 | 不劣化 | **改善** |
| `D_DOM` | **36.0** | **165.65** | **118.2**（RUN5）/ 140.9（RUN4 ON） | 先 ≤100，再 36 | **未达成** |
| `post_idle` | n/a | null（F02R9B=0） | 未采 | — | 不适用 |

- **口径**：R13 恒等式逐样本 `D_total = A_main + B_render`（RUN4 OFF p50 119.7+322.2 = 441.9 ≈ 441.4），**p50 差值不可加**。
- **参考集口径**：人类提供的 R13.5 `A_main 118.9 + B_render 190.6 = 309.5 ≠ 352.1`；本报告只用 `D_total 352.1` 作硬门，分量只作方向。
- **结构比**：R15.5e `D_DOM/D_total = 39.2%`、`D_commit = 31.7%`、`A_main = 29.6%`；R13.5 `D_DOM/D_total = 10.2%` ⇒ 回归集中在 commit→DOM 段。

### 1.1 逐轮数据（全部 A_clean、F40、同 harness）

| 轮 | 臂 / 开关 | n valid | `D_DOM` p50 | `D_commit` p50 | `A_main` p50 | `B_render` p50 | `D_total` p50 |
|---|---|---:|---:|---:|---:|---:|---:|
| R15.5e | 基线（nplus=off） | 6 | 165.65 | 134.0 | 125.2 | 294.2 | 422.65 |
| RUN1 | seg 探针 | 6 | **235.0**（宿主负载高） | 194.75 | 157.15 | 443.0 | 630.2 |
| RUN3 | seg+prof（末端锚） | 5 | **217.3**（profiler 开销） | 181.3 | 115.5 | 400.4 | 555.5 |
| RUN4 OFF | seg-only | 3 | **186.5** | 119.4 | 119.7 | 322.2 | 441.4 |
| RUN4 ON | `camera_bailout=on` | 4 | **140.9** | 112.8 | 143.4† | 260.7 | 398.4 |
| RUN5 | `nplus=on`（cross_batch） | 4 | **118.2** | 96.5 | 261.4† | 222.4 | 483.4 |

† 含离群（RUN4 c26 `A_main 493.5`；RUN5 c31/c33 `A_main 390.5/428.9`）。离群原样保留，不剔除；p50 不受单离群主导（RUN5 p50 被两例拉高）。

---

## 2. P2 逐 commit / 分段探针（opt-in，默认 OFF）

### 2.1 探针能力（`test_reports/r15_5f/_harness/probe_r155c.py`）

| 开关 | 内容 | 默认 |
|---|---|---|
| `--r155f-seg on` | 包裹 `Element.setAttribute/removeAttribute`（`data-cluster*` 明细 + 全 name 聚合）、`getBoundingClientRect`、`document.querySelectorAll`、`offset/client*` getter、`Storage.setItem`、`eureka:*` dispatchEvent、rAF 调度/回调、Canvas 2D 24 方法、`appendChild/insertBefore/removeChild/replaceChild`、`nodeValue/textContent` setter、`setProperty`；自带 MutationObserver 批次；按 `[t_commit−60, t_ui+80]` 读取 | **off**（零额外 CDP eval） |
| `--r155f-prof on` | CDP `Profiler.enable/start/stop/disable`；**末端锚 + 斜率 1**：`page_ms(ts) = js1 + (ts−prof_end)/1000`；`span_check.delta1_ms` 显式记录 start 早于 js0 的偏移；`window_seq`（窗口内连续段）+ `fn_totals`（全量按函数）+ `top(200)` | **off** |
| selftest | `selftest_r155f_seg.py` → `selftest_r155f_seg.json`：RED（空载荷 / 缺 attrs / 把 commit 后写移到 commit 前 / 旧两点拉伸 `accounted_gt_window` / prof 全样本在 commit 前）+ GREEN（合成窗口）；静态 token + 默认 OFF guard；`all_ok=true` | — |

**器械修复（D-T1/D-T2）**：RUN2 旧映射把 profile 拉伸到 JS span，5/5 `accounted/pct = 133–143%`。原因：`Profiler.start` 实际采样早于 `js0` eval（`delta1 = 370.7–548.2ms`），速率 1:1；改用末端锚后 5/5 `selected_prof_ms` 与 `window_ms` 偏差 **−0.542~+1.533ms**。

### 2.2 分段结论（RUN1 + RUN3）

| 事实 | 数值 | 证据 |
|---|---|---|
| 终态属性写入时刻 | **5/6 在 commit 之前**（−14.6~−31.3ms），单次写；c01 窗内无 `data-cluster-state/terminated` 写（翻转来源**当前不可判定**） | RUN1 `seg_run1.md`；GN-004 复核 |
| commit 后窗口 DOM 读 | 5.1–7.9ms（2.3–3.2% `D_DOM`） | RUN1 seg（`getBoundingClientRect` / `querySelectorAll`） |
| commit 后窗口 DOM 写 | `in_task` 1 条（zoom-percent），`after_task` 3 条 | RUN1 |
| `commit → vm` | 5.9–8.9ms（passive effect 首次打点） | RUN1 / RUN3 |
| `vm → t_ui` | 181.7–289.4ms（97–98% `D_DOM`） | RUN1 |
| 含 commit 的 longtask 结束 | **= `t_ui`**（6/6，≤2ms） | `analysis/pre_marks.md` |
| `t_ui → paint` | 124.7–453.2ms（2 次 rAF 被推迟） | 同上 |

### 2.3 红归因锚（RUN3 raw profile，末端锚定）

| 锚 | 内容 |
|---|---|
| **缺陷栈** | `runWithFiberInDEV → beginWork → …` 在窗口占比 **99.3% / 84.7% / 75.8% / 86.7% / 75.9%**（c01/c02/c03/c07/c15）；**入口按样本不同**：c02/c03/c07/c15 经 `processRootScheduleInMicrotask → flushSyncWorkAcrossRoots_impl → performSyncWorkOnRoot`（`PRSIM`+`beginWork` 精确占比 53.6/58.9/62.0/60.1%），c01 经 `performWorkUntilDeadline`（79.8%，无 `PRSIM`）（GN-004 复核 `r15_5f/review/gn004.md`） |
| **log/状态** | 窗口函数构成：`createElement 15.2%`、`jsxDEV 13.0%`、`insertBefore 11.1%`（单样本 c01）、`getBoundingClientRect 5.2%`、`ReactElement 1.3%`、`GC 2.0%`；组件覆盖 app 全局（`useSettings` / `Virtualizer` / `AgentSessionMessages` / `MarqueeText` / i18n / styled-components / redux / dnd） |
| **状态快照** | `window_ms = 274.6 / 217.3 / 214.3 / 206.3 / 232.4`；`accounted_ms = 274.06 / 216.93 / 215.09 / 207.08 / 233.93`；`commit_like` 命中 2/5（c02 `reconcileChildren`、c15 `commitRoot`） |
| **归因论证** | `D_DOM` = **窗口内一次 React render（app 全局）** 的耗时（≥75.8%）；`t_ui` 在任务末 MO 投递，故这段落入 `D_DOM`。**已排除**：属性写入时刻（5/6 在 commit 前）、DOM 读布局抖动（2–3%）、IPC/storage（可忽略）。**当前不可判定**：① 二次 render 的**第一触发点**（入口既有微任务又有调度任务，需 renderer 通知点逐点探针）；② c01 的翻转来源。 |

---

## 3. 修复轮

### 3.1 F-CAM（已实施，默认 OFF）

- 文件：`modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx`
  - 新增 `isCameraBailoutEnabled()`（读 `globalThis.__eureka_camera_bailout`，不缓存、永不抛）；
  - `applyCamera`：`if (!nplusRef.current && !isCameraBailoutEnabled())` 走旧的直接 `setCamera`；否则走已有 `id/k/tx/ty/instant` 等值 bail updater。
- **默认行为零变化**（开关缺省 = false）；变更档 `.trae/documents/20261119_模块12_相机bailout实验开关.md`。
- **写面偏离（显式）**：该文件不在 `topology.md §4.1` Q-2 清单内；本轮依据 R15.5f 人类指令「只针对承重段做最小修复；若需改 public/契约/产品默认值，停手汇报」实施**默认 OFF、可逆、零契约/零默认值变更**，并在此上报待人类确认。

### 3.2 RUN4 A/B（同实例、同输入、seg-only）

| 指标 | OFF 逐值 | OFF p50 | ON 逐值 | ON p50 | p50 差 |
|---|---:|---:|---|---:|---:|---:|
| `D_DOM` | [186.5, 132.2, 237.4] | **186.5** | [137.6, 143.4, 138.5, 148.6] | **140.9** | **−45.6（−24.5%）** |
| `D_total` | [441.4, 369.4, 481.2] | 441.4 | [372.7, 373.7, 753.2†, 423.0] | 398.4 | −43.0 |
| `D_commit` | [132.7, 104.7, 119.4] | 119.4 | [106.0, 122.7, 115.7, 109.9] | 112.8 | −6.6 |
| `A_main` | [119.2, 125.0, 119.7] | 119.7 | [125.6, 103.6, 493.5†, 161.3] | 143.4 | +23.7† |
| `B_render` | [322.2, 244.4, 361.5] | 322.2 | [247.1, 270.1, 259.7, 261.7] | 260.7 | −61.5 |
| `t_ui→paint` | [144.1, 274.8, 287.4] | 274.8 | [414.4, 315.8, 280.3, 275.6] | 298.1 | +23.3 |

† c26 离群（`D_total 753.2 / A_main 493.5`）原样保留。
**判定**：RED（p50>100）两臂均成立；GREEN（≤100）**未成立**（140.9）；`t_ui→paint` 反升 ⇒ 不能断言用户可感知提前。

### 3.3 RUN5 N++ 杠杆（只测，不改默认）

| case | `nplus` 回读 | `D_DOM` | `D_total` | `A_main` | `B_render` | `D_commit` | `t_ui→paint` |
|---|---|---:|---:|---:|---:|---:|---:|
| c28 | true | 113.5 | 358.4 | 117.2 | 241.2 | 125.0 | 110.9 |
| c30 | true | 118.1 | 342.3 | 132.3 | 210.0 | 89.3 | 136.9 |
| c31 | true | 118.4 | 608.5 | 390.5† | 218.0 | 97.9 | 133.1 |
| c33 | true | 127.9 | 655.8 | 428.9† | 226.9 | 95.1 | 143.3 |
| **p50** | — | **118.2** | 483.4 | 261.4 | 222.4 | **96.5** | 135.0 |

- 与 RUN4 OFF（[186.5,132.2,237.4]）**cross_batch（非 paired）**：`D_DOM −68.3 p50（−36.6%）`，`D_commit −22.9`，`B_render −99.8`，`t_ui→paint −139.8`；`A_main +141.7`（c31/c33 离群主导）。
- **判定**：`D_DOM ≤100` 与 `D_total <352.1` 均**未成立**（118.2 / 483.4）；无离群两例 `D_total` 342.3 / 358.4 说明**接近门**，但 n=4 与离群不足以判定；`nplus` 属**产品默认值** ⇒ 不停留实施，上报人类。

---

## 4. R13 逐项对齐（每轮）

- **D_DOM** 仍是唯一未达标的主分量：165.65（R15.5e）→ 140.9（camera bail）→ 118.2（nplus）。R13.5 为 36.0；差距 **+82ms**。
- **D_commit** 已回落到 R13.5 以下（96.5 vs 132.2）在 nplus 臂；camera bail 臂 112.8 也 ≤132.2。
- **A_main** 在 RUN4 OFF（119.7）与 R13.5（118.9）持平；RUN5 的 261.4 由离群（390.5/428.9）造成，**不作产品结论**。
- **B_render** 随 D_DOM 同向：294.2 → 260.7（camera bail）→ 222.4（nplus）；仍高于 R13.5 190.6。
- **防假绿**：`t_ui→paint` 在 camera bail 臂反升（274.8→298.1），说明 D_DOM 的下降**部分来自后移**；nplus 臂 `t_ui→paint` 135.0（较 OFF 下降），无「只挪测量点」迹象。

---

## 5. 是否达 `D_total p50 < 352.1`

**否。** 最好有效数据：`D_total` 342.3 / 358.4（nplus=on，两个无离群样本）；同臂 p50 483.4（n=4，含两例 `A_main` 离群）。**n 不足 + 分量异常（D_DOM 118.2 >100；A_main 离群）⇒ 不满足 G-D。**

**R16 未启动**：门槛（n≥21、全分量、R13 对照、HTML report）均未满足。

---

## 6. 证据索引

| 内容 | 路径 |
|---|---|
| 组级契约 / 基线表 | `test_reports/r15_5f/CONTRACT.md` |
| 预读（R15.5e marks 再分析） | `test_reports/r15_5f/analysis/pre_marks.{py,json,md}` |
| RUN1 分段 | `test_reports/r15_5f/analysis/seg_run1.{json,md}`、`RUN1_EVIDENCE.md` |
| RUN2（旧映射，**不作归因**） | `analysis/seg_run2.{json,md}`、`RUN2_EVIDENCE.md` |
| RUN3 profiler + raw | `analysis/seg_run3.{json,md}`、`analysis/run3_ancestry.{py,json,md}`、`arms/clean/cases/cNN/r155f_prof_raw.json` |
| RUN4 camera bail A/B | `analysis/run4_ab.{py,json,md}`、`RUN4_EVIDENCE.md` |
| RUN5 nplus 杠杆 | `analysis/run5_nplus.{json,md}`、`RUN5_EVIDENCE.md` |
| 探针 / 自测 | `_harness/probe_r155c.py`、`_harness/selftest_r155f_seg.{py,json}`、`_harness/redfirst.json` |
| 变更档 | `.trae/documents/20261119_模块12_相机bailout实验开关.md` |
| 独立复核 | `test_reports/r15_5f/review/gn004.md` |

---

## 7. 停手依据（人类指令 #4 / #8）

1. `D_DOM` **已可解释**（窗口内一次 React render 占 ≥75.8%，`runWithFiberInDEV → beginWork`；入口按样本不同：c01 调度任务 79.8%，其余 4 例微任务 `PRSIM` 53.6–62.0%），不是「无法解释区间」；但**未 ≤100**。
2. 进一步下降需要：**renderer 通知/状态扇出**（cherry renderer `subagentState.apply` 同态通知去重 / `useClusterTreeActions.driveTo` 与 `subagentCallbacks.reconcileTerminalFromEvidence` 的重复通知合并 / `useRunningDelegatedSessions` 的全局订阅收窄）——超出本轮已登记写面（Q-2 清单 + cherry 逐文件清单）；或 **产品默认值翻转（nplus）**——按人类指令停手汇报。
3. 已连续 3+ 轮（RUN3/RUN4/RUN5）在同一承重段上迭代，未出现「重复同一失败」：RUN4 与 RUN5 分别量化了两条不同杠杆（−45.6 / −68.3 p50）。

### 7.1 下一步选项（呈人类裁决）

| 选项 | 内容 | 预期 | 代价 / 风险 |
|---|---|---|---|
| **A（推荐）renderer 通知去重** | 在 cherry renderer 增加「同态不通知」守卫（`subagentState.apply`）与/或合并 `driveTo` 与 `reconcileTerminalFromEvidence` 的重复通知；先红后绿 | 消除二次 app 全局 render，`D_DOM` 可能落到 ~10–60ms | 需 cherry renderer 逐文件授权；语义需验（evidence/audit 不丢） |
| **B 产品默认值翻转（nplus）** | `__eureka_r13_nplus` 默认 ON | 已实测 `D_DOM 118.2 / D_commit 96.5`；无离群 `D_total 342.3–358.4` | 产品默认值决策；需 n≥21 + 全分量分臂；可能影响 R14 A/B 臂语义 |
| **C 收窄全局订阅** | `useRunningDelegatedSessions` 从页面级降到组件级，或对 `subscribeSubagentState` 做选择器化 | 二次 render 面变小 | 大改 cherry 渲染层；回归面大 |
| **D 接受现状** | 人类明确接受 `D_DOM > 100` | — | 需价值裁决；R16 门槛需重定 |

### 7.2 残余（显式）

| # | 项 | 性质 |
|---|---|---|
| R15.5f-1 | `D_DOM 118.2–140.9 > 100`；`D_total` 最好 342.3/358.4 但 n 不足 | 未闭合 |
| R15.5f-2 | 二次 render 的精确第一触发点 | 当前不可判定（需 renderer 通知点探针） |
| R15.5f-3 | RUN5 `A_main` 离群（390.5/428.9） | 单样本；不作产品结论 |
| R15.5f-4 | RUN5 主集前有 2 次实例重启 | 已标 `instance_restarted=true`；跨实例未合并 |
| R15.5f-5 | `ClusterTreeCanvas.tsx` 写面偏离（Q-2 清单外，默认 OFF） | 待人类确认（可单行回滚） |
| R15.5f-6 | R13.5 参考集口径 `118.9+190.6≠352.1` | 未解释；仅用 D_total 作硬门 |
| R15.5f-7 | `--r155f-prof` 观察者效应（prof_on `D_DOM` 高于 seg-only） | 器械已知；A/B 只用 seg-only |
| R15.5f-8 | RUN3 c06/c13 等 invalid 与 raw 文件残留 | 无效样本，不纳入统计 |

---

## 8. 台账

| 节点 | 角色 | subagent_type | task_id | 状态 |
|---|---|---|---|---|
| M0 基线/契约/预读 | 中层 | 主线程 | — | 已完成 |
| B1 静态路径图 | 叶 | `general` | `ses_e10edfff5ffeq5N2KlTUjMZV21` | 已完成 |
| P2-instr（3 次续接） | 叶 | `general` | `ses_e10edd645ffe0m07vmSnQXWriO` | 已完成 |
| RUN1 | 叶 | `general` | `ses_e10e88336ffevO38GM053RHGKH` | 已完成 |
| RUN2 | 叶 | `general` | `ses_e10ca7ecbffePBkuy6nTtVsYwZ` | 已完成（映射器械缺陷） |
| RUN3 | 叶 | `general` | `ses_e10abe4e6ffe51fCEyo27VdZrM` | 已完成 |
| RUN4 | 叶 | `general` | `ses_e1091bea8ffed9HG6e3o5DRmGR` | 已完成 |
| RUN5 | 叶 | `general` | `ses_e106e941fffe55FDVbhHIe2btw` | 已完成 |
| V1 独立观察 | 独立观察 | `GN-004` | `ses_e1049833effeGNPQOghJkP9SD5` | 已完成（`SOFT_BLOCK`，无 HARD_BLOCK） |
| R15.5f 中层 | 中层 | 主线程 | — | **停手上报，不自闭合** |

---

## 9. 独立观察（GN-004）处置

- 结论：**`SOFT_BLOCK`（警示放行），无 HARD_BLOCK**；原文 `test_reports/r15_5f/review/gn004.md`。
- 已吸收并更正：
  1. **归因具名链夸大** → §0.3 / §2.3 已改为「一次 React render ≥75.8%；入口 c01=`performWorkUntilDeadline`（79.8%），其余 4 例 `PRSIM` 53.6–62.0%」；不再声称「84.7–99.3% 全在 `PRSIM→beginWork`」。
  2. **「终态属性 6/6 早于 commit」** → 更正为 **5/6**（c01 窗内无该两条写；其翻转来源 UNDECIDABLE）。
  3. **`accounted≈window` 效力** → 明示为**覆盖/连续性检查**，`selected_prof_ms` 用同一锚与同一 delta 重算，**不独立于映射假设**；rate 1:1 / `delta2=0` 为假设（未真机端到端标定）。
  4. **`current-note.md` mtime 00:53:43** → 内容无 `R15.5x` 字样，非 R15.5f 写入（R15.5f 全程未写 `current-note.md`）；属其他线程窗口内写入，待主线程核对。
  5. **写面偏离** → 保持上报（§3.1/§7.2），未追加第二处越界。
- 数值复算：GN-004 独立复算 R15.5e 六 valid 分量、RUN4/RUN5 p50 与报告一致；RED 可红、`camera_bailout` 默认路径语义等价、无假绿。
- GN-004 反馈为**输入**，不构成闭合；最终验收归人类。

---

## 10. R15.5g 接续（2026-11-19；A 通知去重 + B nplus 默认 ON + C 订阅收窄；RUN6 完成；R16 未启动）

> 报告 = `test_reports/r15_5g/R15_5G_REPORT.md`（+ HTML）；契约 = `test_reports/r15_5g/CONTRACT.md`。

- **写面追认**：`ClusterTreeCanvas.tsx`（默认 OFF）已纳入 R15 `topology.md §4.1/§4.1a`；`cherry-write-surface` 补行 S（A/B/C）。
- **A（通知去重）**：`subagentState.apply` 投影同态不 notify；`reconcileTerminalFromEvidence` 合并进 `driveTo`。红→绿：`r15_5g/redfirst/A/` → `green/A2/`（52/52）。
- **B（nplus 默认 ON）**：`ClusterTreeCanvas` / `LabelLayer` / `ClusterTreeTrigger` 缺省 `false→true`；红→绿：`redfirst/B/` → `green/B/`（4/4）；module12 N++ 回归 + typecheck PASS。
- **C（订阅收窄）**：`useRunningDelegatedSessions` 回填选择器化；红→绿：`redfirst/C/` → `green/C/`（15/15）。
- **RUN6 A/B（A+B+C，offset 67）**：
  - A_clean n=7：`D_DOM p50 131.2` / `D_commit 127.8` / `A_main 121.5` / `B_render 259.5` / `D_total p50 424.7`。
  - B_storm n=5：`D_DOM p50 140.8` / `D_commit 140.8` / `A_main 152.5` / `B_render 269.4` / `D_total p50 419.9` / `post_idle p95 70.4`（≤100 PASS）。
  - 逐级：A+B 强制 OFF `D_DOM 160.6` → A+B 默认 ON `147.25`（B −13.35）→ A+B+C `131.2`（C −16.05）。
- **`D_total < 352.1` 未达成**（clean 424.7 / storm 419.9；clean 2/7 例达标）；**`D_DOM ≤60` 未达成**（131.2 / 140.8）。
- **R16 未启动**：按「A+B(+C) 达标后启动」门槛停手；n=0，不伪造；`post_idle p95 70.4` 已 PASS 但不足单独启动。
- 下一步（呈人类）：先查 `A_main` 离群（疑似共享核/实例负载）；或接受当前产品态并重定门槛；或人类覆盖门槛直接跑 R16（需显式授权）。
