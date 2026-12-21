# R10.1 · WP1 研究报告：主线程工作成分（Q1） + 可搬走/可并行 Amdahl（Q2）

> **角色**：R10.1 研究拓扑 **WP1 叶执行者**（不是 group lead，不再向下委派）。
> **写面**：仅 `test_reports/f34/r10_1/wp1/**`。**未改**产品代码 / `public/` / 核 / 根 `AGENTS`；未起 dev 实例；未做新的 live 测量。
> **依据**：`R10_1_RESEARCH_PLAN.md` §5 Q1/Q2、§7 证据纪律、§8 永久账单、§14 反模式；R10 证据（`tier_metrics.json` / `derived_models.json` / `stats_round10.json` / `F02_ROUND10_BRIEF.md` / `F02_DEEP_DIVE_10.md`）。
> **标注约定**：`[实测]` = R10 已测得并可从证据文件复算；`[推断]` = 由实测/代码推出的估计（附依据与不确定度）；`[UNMEASURED]` = 现有证据无法决定，给出可执行测量方案。
> **时间**：2026-11-10。**总耗时**：离线统计 1.07s（F40 适配器墙内）。

---

## 0. 器械自检（先证明「观测确实发生」）

- `tier_metrics.json → self_check.crosscheck_max_diff_ms = 0`，`timeline_files_parsed = 135`，`matrix_samples = 153`，`all_tiers_nonempty = true`，`dom_anchor_hits_positive = true`。
  ⇒ 本次引用的 R10 矩阵不是空跑：135 个 `timeline.json` 被真实解析，重算 p50 与 f34 独立 stats **逐 tier 差 0.0ms**。
- WP1 自身：`wp1/evidence_stats.json → self_check`：`stats_samples=376`、`single_n=21`、`timeline_files_parsed=55`、`mutation_joined=21`、`identity_max_abs_err_ms=0.0`、`baseline_p50_matches_363_4=true`。
- 红先证（两跑制）：`wp1/f40_red/…/stderr.log` 记录反事实断言 `AssertionError: RED-FIRST counterfactual must raise (got 376)`；`wp1/f40_green/…/result.json` = PASS。判据非恒真。
- 唯一入口：两次执行均经 `test_reports/_harness/test_entry_adapter.py`（case/whole 墙各 120s）。

---

## 1. Q1 — 主线程工作成分（`store→commit` = 170.4ms 拆解）

### 1.1 基线分段（single，tier p50；[实测]）

| 段 | p50 (ms) | p95 (ms) | 说明 |
|---|---:|---:|---|
| D_abort（点击→核停） | 52.7 | 102.6 | 核 abort 底噪 |
| A_main（record→帧发射） | 119.0 | 170.0 | stop 确证 + 核/镜像释放 busy + 传输；P4 已削 25.3ms |
| **B_render（帧→目标 UI）** | **231.4** | 622.9 | 主战场 |
| ├ frame→stream（帧到 renderer） | 4.8 | **441.0** | p95 = 忙碌窗口碰撞 |
| ├ stream→store_pre | 1.5 | 1.9 | 事件解析/入 store 前 |
| ├ store apply（写 store 本身） | **0.0** | 0.0（max 0.1） | **写 store 免费** |
| ├ **store→commit** | **170.4** | 185.8 | React 渲染/提交主段 |
| └ commit→DOM（布局效果→DOM 翻转被观测） | 48.4 | 407.7 | 浏览器提交/布局/观察者 |
| D_total_click | **363.4** | **757.1** | — |

> **加性口径**：逐样本恒等式 `frame→stream + stream→store_pre + store_apply + store→commit + commit→DOM = B_render` **误差 0.0ms（n=21）[实测]**；但**跨样本中位数不可相加**。R10 代表样本（D_total=363.4）加性拆分为 `6.4 + 2.4 + 0.0 + 175.2 + 46.4 = 230.4` [实测，R10 brief §三]。

### 1.2 170.4ms 的内部成分（`store→commit`）

**已实测的边界**：

| 成分 | 值 | 标注 | 依据 |
|---|---:|---|---|
| store 写入本身 | **0.0ms** | [实测] | `store_apply` p50=0.0；即 170ms **不含** store 写 |
| 帧到达→事件解析 | 1.5ms | [实测] | `stream→store_pre`，与 170ms 无关 |
| 纯派生计算（VM build + layout + 20 份历史 + iso/label 派生） | **≤0.3ms（上界）** | [推断, 高置信] | f27 bench 内插：N=2 → build 0.010ms、layout 0.0003ms、20×history 0.202ms；N=5 → ≤0.53ms。见 §3 |
| 其余（React render / reconcile / commit-DOM / layout-effect / 排队） | **~170ms** | [实测总量] / [UNMEASURED 内部比例] | 无 React Profiler；`commit` 打点 = 首次 `useLayoutEffect`（`f02Probe.ts` L32-42 **只记首次**），涵盖 render→reconcile→DOM 提交→layout effect |

**关键实测旁证（不是推断）**：

1. **P1 共享 store A/B**：`store→commit` **−17.2ms**，但 `commit→DOM` **+158.9ms**，总延迟 **+121.4ms**。
   ⇒ 170ms 这条路径对「同步提交次数」极敏感；React 批处理被拆成两次同步提交即反噬。说明这段是 **React 提交机制**，不是 store/数据搬运。（`ab_paired.facts` [实测]）
2. **P2 跳过终态子树重探**：−10.6ms（t=−0.80，不显著）；**P3 结构/状态分段**：−0.2ms（t≈0）。
   ⇒ 组件级/节点级优化在 single（2 节点）上**几乎没有**撼动 170ms。两次实测尝试合计可移除 **≤10.6ms（≤6.2%）[实测]**。（`ab_paired.skip/stable`）
3. **节点数不解释 170ms**：single `mutation_events` p50=685、`dom_nodes`=2；`store→commit` 与 mutation 数相关 **r = −0.76**（负相关）。⇒ 不是「DOM 变更越多越慢」。（`q1_correlations` [实测]）
4. **层级不敏感**：七 tier 的 `store→commit` p50 = 165.6 / 170.2 / 170.4 / 181.9 / 183.2 / 183.8（tool/chain/single/long-tail/parent/deep），`B_render` p50 全部落在 **228.3–248.8ms**。
   ⇒ 渲染提交成本≈**固定开销**，2→5 节点几乎不变；不是「树越大 VM/布局越贵」。（`q1_tier_segments` [实测]）

**结论（必要 vs 可减）**：

| 分类 | 数值 | 标注 |
|---|---:|---|
| store→commit 总量 | 170.4ms | [实测] |
| 其中 store 写 | 0.0ms | [实测] |
| 其中纯计算（上界） | ≤0.3ms（≤0.2%） | [推断] |
| **已证明可减**（P2+P3 实测） | **≤10.6ms（≤6.2%）** | [实测] |
| **假设可减**（L1/L3 杠杆带，未证） | 10–60ms（6%–35%） | [推断, low–medium] |
| 剩余未分类（React 管线/排队） | **110–160ms（65%–94%）** | [UNMEASURED] |

> **必要工作量下限：现证据无法给出。** 不能声称「170ms 里只剩 10ms 是必要的」——只能证明「尝试过的三种组件级手段只移走 ≤10.6ms」。要回答「必要 vs 可减」，R11 必须先上 **React Profiler + longtask/GC trace**（见 §4 测量方案）。这不是保守措辞，是 §7 纪律：没有 Profiler 数据不得定性成分。

### 1.3 441ms「忙碌窗口」主线程在跑什么

**实测事实**：

- `frame→stream` 双峰：p50 **4.8ms**、p95 **441.0ms**；21 个 single 样本中 **3 个 ≈ 439.9/441.0/441.6ms**，2 个 `frame→stream` 正常（1.5/3.2ms）但 `commit→DOM` = **407.7 / 430.6ms**。（`q1_tail_extra_attribution` [实测]）
- 慢样本（5/21，D_total 690–764.6）vs 快样本（16/21，324.7–417.7）：

| 段 | 快样本 p50 | 慢样本 p50 | 差 |
|---|---:|---:|---:|
| D_total | 358.4 | 751.3 | +393 |
| frame→stream | 4.75 | 439.9（3 例） | +435 |
| **store→commit** | **174.7** | **148.1** | **−26.6（更小）** |
| commit→DOM | 48.5 | 38.8（3 例）/ 408–431（2 例） | 视落点 |
| mutation_events（整样本） | 677.5 | 1101 | +423 |

**判读**：

- **[实测]** 慢尾不是「终态提交变慢」——慢样本的 `store→commit` 反而**更小**；额外 ~400–440ms 是一段**独立的主线程占用块**，它要么挡在帧到达前（`frame→stream`），要么挡在 layout effect 后（`commit→DOM`）。同一段忙碌，落点不同，总延迟同量级。
- **[实测]** 慢样本 `mutation` 总数更大，但 **mutation 速率（events/ms）与 `frame→stream` 相关仅 r=−0.15、与 `store→commit` r=+0.09** —— 总数大主要是「样本更长」的结果，**不能据此证明忙碌块是流式密度**。
- **[推断, medium]** 该忙碌块最可能由**非终态工作**（父回合继续流式、其他会话/面板的后续重渲染、连续 React 更新）占据；**不是**终态提交本身（s2c 更小），**不是** GC（无 GC 证据；且若有 GC 也不在数据里可辨）。
- **[UNMEASURED]** 忙碌块在 commit / 流式 / GC / 布局 / 其他会话之间的**具体占比不可决定**：现有探针只有计数与首末打点，没有 CPU 采样、没有 longtask、没有 GC 事件。
- **器械警示**：`dom_to_paint`（commit 后嵌套 rAF）p50=238ms，在 headless/被遮挡 dev 窗口下受 **rAF 节流**污染，**不得**当作「主线程忙 238ms」的证据；本节不采用它做归因。

### 1.4 Q1 的诚实边界

- `store→commit` 内部的 render / reconcile / commit-DOM / layout-effect 四段**没有分离测量**（`commit` 是首个 layout effect，前面整段合成一个数）。→ **UNMEASURED**。
- 忙碌窗口的成分（流式 vs GC vs 布局 vs 其他会话）→ **UNMEASURED**。
- 必要工作量下限 → **不可决定**，需 Profiler。

---

## 2. Q2 — 可搬走 / 可并行的纯计算（Amdahl）

> **N 的口径**：N = 集群树**节点数**（与 f27 bench 的 `build/layout` 同口径），**不是** subagent 进程数。
> **基准**：R10 single `D_total` p50 = **363.4ms** [实测]。
> **纯计算清单**（全部是可在 Worker 里重算的同步 JS，输入/输出都是普通对象）[实测/代码]：
> VM build（`buildClusterTree`）、布局（`layoutClusterTree` / `memoizedLayoutClusterTree`）、iso 投影（`projectClusterIso`）、label 求解（`labelSolver.solveLabelPlacement`）、回合计划（`planTurnTimeline`）、工时/派生（`computeTurnWorkTimeMs` 等）、**20 份历史快照重建**（`useClusterTurnHistory` 循环 `buildSnapshot`，上限 `MAX_CLUSTER_TURN_HISTORY=20`）。
> **不可搬**：React render/reconcile、DOM mutation、style/layout/paint、`useSyncExternalStore` 订阅派发、`setState` 批处理（见 §2.3）。

### 2.1 Amdahl 表（[推断] = f27 bench 内插；N=500/2000/5000 为 [实测] bench）

| N | build ms | layout ms | 纯计算上界（20 回合历史） | 上界占 363ms | 无限 Worker 上限加速 | 中档（5 回合） | 下界（1 回合） |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.005 | 0.0001 | 0.106 | **0.03%** | 1.000× | 0.031ms / 0.008% | 0.010ms / 0.003% |
| 2 | 0.010 | 0.0003 | 0.213 | **0.06%** | 1.001× | 0.061 / 0.017% | 0.021 / 0.006% |
| 5 | 0.025 | 0.0007 | 0.532 | **0.15%** | 1.001× | 0.153 / 0.042% | 0.051 / 0.014% |
| 10 | 0.051 | 0.0014 | 1.064 | **0.29%** | 1.003× | 0.305 / 0.084% | 0.103 / 0.028% |
| 50 | 0.253 | 0.0071 | 5.321 | **1.46%** | 1.015× | 1.525 / 0.42% | 0.513 / 0.14% |
| **100** | **0.506** | **0.014** | **10.643** | **2.93%** | **1.030×** | **3.051 / 0.84%** | **1.026 / 0.28%** |
| 500 | 2.531 | 0.071 | 53.213 | 14.6% | 1.172× | 15.254 / 4.2% | 5.132 / 1.4% |
| 1000 | 4.713 | 0.165 | 99.132 | 27.3% | 1.375× | 28.441 / 7.8% | 9.590 / 2.6% |
| 2000 | 9.077 | 0.353 | 190.970 | 52.6% | 2.108× | 54.815 / 15.1% | 18.507 / 5.1% |
| 5000 | 23.080 | 1.094 | 485.780 | 99.9% | —（夹具失效） | 139.575 / 38.4% | 47.254 / 13.0% |

> **上界 = 20 回合、每回合都重建一个 N 节点全量 VM**（最坏假设）；**中档 = 5 回合**；**下界 = 历史总量≈当前一棵树**。三者都在 `wp1/evidence_stats.json → q2_amdahl` 里可复算。
> **N≥500 的行是「共享同一 363ms 分母」的示意值**：真实大树上 React reconcile / DOM / 布局同样随 N 增长且**不可搬**，所以这些行只说明「纯计算占比」，**不是**可兑现的端到端加速。N=5000 分母已失效（同一 363ms 不成立）。

### 2.2 N=1/10/50/100 的结论

| N | 可搬比例（上界） | Worker 期望收益（上界） | 能否补 300ms 的 +63.4ms 缺口 |
|---:|---:|---:|---|
| 1 | 0.03% | ~0.1ms（1.000×） | ❌ 不可能 |
| 10 | 0.29% | ~1.1ms（1.003×） | ❌ 不可能 |
| 50 | 1.46% | ~5.3ms（1.015×） | ❌ 不可能 |
| 100 | 2.93% | ~10.6ms（1.030×）；中档仅 3.1ms | ❌ 差 1 个数量级 |

**⇒ 在当前规模（N≤100）把纯计算搬进 Worker，最多省 ~10ms（上界）；中档 ~3ms；下界 ~1ms。Worker 不是 300ms 的解法，是「大树规模的伸缩对冲」。**

### 2.3 看似并行其实不行（宁可不做，也别做错）

1. **React render / reconcile / commit → 主线程刚性**：React 组件不能放进 Worker；把 `render` 搬走等于换范式（§C2 本轮不做）。
2. **DOM mutation / style / layout / paint → 主线程**：树是 DOM（非 Canvas，C2 不做 Canvas/WebGL）。
3. **170ms store→commit 里没有可搬的字节**：store 写实测 0.0ms、纯计算 ≤0.3ms、节点 DOM=2 ⇒ 搬计算碰不到这条主战场。
4. **`useSyncExternalStore` / setState 派发 → 主线程**；P1 实测证明「多一次同步提交」= commit→DOM **+158.9ms**，比省下的 17ms 高一个量级。
5. **Worker 异步会引入二次提交**：Worker 结果回来需再 `setState`→再 commit；按 P1 的教训，除非首次提交就足够且 Worker 只做预取，否则净亏。
6. **流式文本/Markdown 渲染 → DOM 主线程**；解析可搬，但解析已在 1.5ms 量级，无收益。
7. **「多会话并行渲染」不成立**：所有会话共用一个 renderer 主线程；并行调度不增加主线程吞吐。
8. **GC → 不可搬**；主线程 V8 GC 无法下游化，只能靠减分配（R11 可评估，但本轮无证据）。
9. **20 份历史快照**：可搬，但只有在大 N 才值钱（N=100 上界 ~10ms，N=2 ~0.2ms）。**在 single（2 节点）上搬它没有意义。**
10. **clone/序列化成本未测**：Worker 必须 `postMessage` 输入 VM（结构化克隆，O(N) 字节）、回传结果；另有 roundtrip。**上表未扣这笔成本** → 真实净收益更低。**UNMEASURED**（测量方案见 §4）。

### 2.4 Worker 阈值（[推断]）

- **净收益 > 0 的必要条件**：`node-proportional pure compute > clone + roundtrip + 二次提交风险`。
- 乐观假设 overhead ≈ 1–3ms（未测），则门槛约 **N ≳ 500–1000** 才可能净为正；N≤100 必然负/近零。
- 但 N≥500 时 React reconcile/DOM 也同步变大且**不可搬** ⇒ Worker 只削「纯计算那一小块」，天花板受限（N=1000 上界 1.375×，中档仅 1.085×，且未扣 overhead）。

### 2.5 Q2 的诚实边界

- f27 bench 只覆盖 **500/2000/5000**；N<500 为**线性内插 [推断]**，N=1000 为 500↔2000 内插 [推断]。真实小 N 的常数开销（对象分配、Map 建立）会让实际值高于线性、但仍是亚毫秒级。
- 「20 回合 × N 节点」是**上界**；真实历史回合数/每回合节点数未知（`MAX=20` 只是上限）。
- clone/序列化/roundtrip **未测**；Worker 净收益表未扣此成本。
- N≥500 的端到端加速**不可从 363ms 分母外推**（大树下该分母不成立）。

---

## 3. 与现有衍生模型的一致性核对

- `derived_models.json → amdahl`（N=2/5/100/500/2000/5000）与本报告同源（f27 bench），数值一致（如 N=100 上界 10.643ms、N=500 53.213ms）。
- 差异：`derived_models` 仅给「20 回合上界」单值；本报告补 **中档（5 回合）/下界（1 回合）**，因为「20×N」是最坏假设，单值会系统性高估。
- `derived_models.dom_churn.tier_p50_correlation=0.564` 与 WP1 的 within-sample `r(store→commit, mutation)=−0.76` 不矛盾：前者是**跨 tier 均值**（sample size 7，且 tier 间 A_main/树深混杂），后者是**同 tier 逐样本**；跨 tier 均值不能当因果证据（`derived_models` 注释亦如此声明）。

---

## 4. 若要「决定」而非「推断」——R11 测量方案（交 group lead 决策，本轮不跑）

> 均属 R11，需要人类授权与 dev 实例；WP1 **不自行开跑**。

1. **Q1 细分 170ms**：renderer 内加 `PerformanceObserver('longtask')` + `performance.mark/measure`（render start / commit start / layout-effect / paint）+ React DevTools Profiler（按组件统计 render/commit）。判据（可机判）：`render_ms + reconcile_ms + commitdom_ms + layout_ms ≈ store→commit`（误差 ≤5%）。
2. **忙碌窗口归因**：Chrome trace categories（`devtools.timeline`,`v8.gc`,`blink`,`disabled-by-default-v8.gc`）+ `performance.memory`；比较「有/无流式」两臂的 longtask 数与 GC 次数。判据：忙碌块中「流式 React 任务 / GC / 布局 / 其他」占比可复算。
3. **Worker 净收益**：原型把 `buildClusterTree + layout + 20×history` 放 Worker，测 `postMessage` clone 时间、roundtrip、二次提交次数与 p50/p95；与同步版同实例交错 A/B（沿用 R10 配对法）。判据：净 Δp50 与「是否新增 commit」（计数）。
4. **器械前置**：`dom_to_paint` 的 rAF 节流需先标定（可见 vs 遮挡窗口），否则不得用于归因。

---

## 5. 交付物自评（对照验收）

- Q1：已回答（含 `[实测]` 成分表 + 忙碌窗口实测/推断分离 + 必要/可减比例 + 不可决定项）。
- Q2：已回答（N=1/2/5/10/50/100/500/1000/2000/5000 Amdahl 表 + 可搬比例/收益/阈值 + 「看似并行其实不行」清单 + 未测项）。
- 每个数字带 `[实测]/[推断]/[UNMEASURED]`；证据索引见 `evidence_index.md`（含复算命令）。
- 未改任何禁写路径；仅写 `wp1/**`。
- 器械自检已写入 §0（`crosscheck_max_diff_ms=0`、`timeline_files_parsed=135`）。
