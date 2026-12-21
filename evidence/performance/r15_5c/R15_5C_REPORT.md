# R15.5c · D_DOM 同栈 A/B 定位与机制报告

> 角色：**R15.5c 新中层**（group lead）。**不自闭合**；最终验收归上级 / 人类。
> 纪律：G0（Zero/lelouch，中层参照）→ `popper-sword` → `popper-sword-coding`；先布探针后判定；红归因锚三件套；探测候选不写成结论。
> 人类已批准 **Q-L1**（同栈 A/B）与 **Q-L2**（A_clean 仍 ≈350 时允许查/改 commit→DOM flush 路径）。
> 组级契约：`test_reports/r15_5c/CONTRACT.md`（含两处环境变更：vite 5238→5239、桥 8773→8775，均因第三方/他支线占用，未触碰他路）。

---

## 0. 结论先行

1. **D_DOM 是产品路径，不是 E14 污染/仪器放大。** A_clean（0 会话起步、`EUREKA_F02R9B_INSTRUMENT=0`）实测 **D_DOM p50 = 415.5ms**（n=6）；B_storm（199 会话、仪器 ON）**430.4ms**（n=5）。**Δ = +14.9ms（+3.6%）** ⇒ 风暴/仪器只解释很小一块，主因在 clean 态已存在。
2. **机制不是「二次 commit / 终态属性延迟落地」。** 只读插桩（+29 行，已还原、sha256 逐字一致）显示：**2/2 默认臂样本在首次 commit 时目标节点已带终态标识**（`attr_seen_at_commit`）。
3. **D_DOM = 终态事件所在同一个长任务里、commit 之后的剩余同步工作 + MutationObserver 微任务投递。** 20/20 valid 样本 `t_ui` = 某长任务结束（最坏偏差 **1.0ms**）；恒等式 `LT_dur = (commit − LT_start) + D_DOM`。
4. **承重结构**：`ClusterTreeTrigger.tsx:1520`（`nplus=off` 每次重渲染换 vm）+ `:1590-1596`（layout 按 vm 记忆）⇒ 同一任务内 3–4 轮整树渲染 + 布局（首轮 ~130ms、label 布局 ~105ms，module12），commit 后仍有 **280–333ms** 同任务工作。
5. **最小修复未实施**（停手）：候选需产品默认值 / 跨文件行为 / module12 重建 dist 之一，超出「单叶可自行落地」边界。**R16 未启动**。
6. **修复策略（下一轮建议）**：**F2 终态 fan-out 合并单次渲染**为目标（`subagentTerminal.ts:281-339` + `useClusterTerminalFacts.ts:579-590` 单批 `setFacts`/单次 notify），F1（nplus 默认 ON：441→321，部分降，非终解）、F3（label/canvas 降本，需 module12 重建）为辅助。**先红后绿再 R16。**

---

## 1. 同栈 A/B 数据（先红后绿、F40 唯一入口）

### 1.1 条件表（只变负载与 F02R9B；其余全同）

| 项 | A_clean | B_storm |
|---|---|---|
| 实例 | dev-65 / offset 65 / vite 5239 · cdp 9398 · api 23398 | 同左 |
| 专属桥 / 隔离核 | 8775 / 23335 | 同左 |
| 数据 | 新 `agents.db`（sessions 0，agents/配置保留）+ 新 truth DB | dev-64 现状（agents.db **199** sessions；truth **575 events / 90 session.created**） |
| `EUREKA_F02R9B_INSTRUMENT` | **0** | **1** |
| 渲染层 `__eureka_f02_instrument` | on（否则 marks 缺失、D_DOM 不可测） | on |
| 探针 flags | terminal-channel off / facts-store off / skip-terminal-probe off / stable-nodes off / mirror-wake on | 同左 |
| tier / provider / viewport | single / `deepseek:deepseek-flash` / 同 | 同左 |

### 1.2 逐样本（全分量，ms）

**A_clean（valid 6 / attempted 11）**

| case | D_total | A_main | B_render | D_commit | **D_DOM** | sess@decide | longtask n/max/sum |
|---|---:|---:|---:|---:|---:|---:|---|
| c01 | 741.2 | 406.2 | 335.0 | 216.9 | **50.8** | 2 | 29 / 1066 / 7175 |
| c02 | 879.7 | 194.4 | 685.3 | 183.9 | **491.9** | 4 | 27 / 866 / 6134 |
| c07 | 1188.7 | 607.9 | 580.8 | 162.6 | **411.3** | 10 | 28 / 673 / 5859 |
| c08 | 810.5 | 206.6 | 603.9 | 183.0 | **418.6** | 12 | 22 / 878 / 5420 |
| c10 | 854.7 | 231.9 | 622.8 | 160.8 | **460.0** | 16 | 27 / 675 / 5849 |
| c11 | 961.0 | 394.7 | 566.3 | 148.0 | **412.4** | 18 | 22 / 715 / 4848 |

**B_storm（valid 5 / attempted 7）**

| case | D_total | A_main | B_render | D_commit | **D_DOM** | post_idle | path | sess@decide |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| c01 | 1213.7 | 612.8 | 600.9 | 161.9 | **525.9** | 44.0 | iso | 92 |
| c02 | 810.2 | 302.9 | 507.3 | 138.5 | **432.1** | 63.0 | iso | 94 |
| c03 | 762.0 | 291.9 | 470.1 | 145.0 | **417.6** | 61.0 | iso | 96 |
| c05 | 861.0 | 355.9 | 505.1 | 159.8 | **430.4** | 64.0 | iso | 99 |
| c07 | 640.0 | 274.3 | 365.7 | 147.7 | **312.8** | 61.0 | iso | 103 |

### 1.3 聚合与判读

| 指标 | A_clean | B_storm | Δ | 判读 |
|---|---:|---:|---:|---|
| **D_DOM p50** | **415.5** | **430.4** | **+14.9（+3.6%）** | 两臂均 ≥300 ⇒ **PRODUCT_PATH**；storm 复现 |
| D_DOM p95 | 483.9 | 507.1 | +23.2 | — |
| D_DOM min/max | 50.8 / 491.9 | 312.8 / 525.9 | — | clean 有低模；storm n=5 未观察低模 |
| valid / attempted | 6 / 11 | 5 / 7 | — | 无效案均如实登记、不 retry |
| D_commit p50 | 172.8 | 149.6 | −23.2 | 与 E14 129.6 同量级，**非本轮回归主体** |
| B_render p50 | 592.3 | 581.8 | −10.5 | 随 D_DOM |

- identity（`A_main + B_render ≈ D_total`）：clean 6/6、storm 5/5 `abs_err = 0.0`。
- **口径**：同栈同 harness 对照；E14（359.5）只作方向参考，不跨轮相减。
- **红先证**：`redfirst.json` `ok=true`（clean「p50>350 才算产品」反事实、storm「p50<100 才非风暴」反事实、缺 D_DOM 不得读 0、n<5 必须 UNDECIDABLE 等 5 RED / 5 GREEN）。
- **器械自检**：每 valid 样本 DOM 锚点>0、注入核侧可检索、端口 owner ∈ 自起树、raw/stages 非空；无效案例外（clean 2 STALL / 2 UNDECIDABLE / 1 TIMEOUT；storm 1 STALL / 1 route_mismatch）。
- **清理**：两臂 `cleanup verdict=PASS`；5239/9398/23398/8775/23335 全 free；共享面 `8770[28480]/23336[9712]/23333[19856]/4096[]` 前后不变；`residue=[]`。

---

## 2. D_DOM 机制定位（消融 + 只读插桩）

### 2.1 假设与判定

| # | 假设 | 判定 | 证据 |
|---|---|---|---|
| H1 | 终态属性在**第二次 commit** 才落地（`commit` 记在无属性的首 commit） | **未成立（默认臂 2/2）** | 插桩 A：`attr_seen_at_commit = seen`；nplus 臂仅 1 次 commit、不可判该命题 |
| H2 | facts flush 被批处理/推到长任务后 | **未成立（3/3 无收益）** | X1 `--facts-flush-sync on` p50 528.2（更慢）；X2 `--p1b-flush-sync on` 428.2（≈基线） |
| H3 | 属性由 registry / `eureka:session-terminal` 旁路驱动 | 部分（旁路存在，但非 D_DOM 主因） | `useClusterTreeActions.ts:368-383`；X3 n=1 `UNDECIDABLE`，不写成结论 |
| H4 | **属性已在 commit 落地；D_DOM = 同任务剩余工作 + observer 投递** | **成立** | `t_ui` = 长任务结束 **20/20**，最坏 1.0ms；`LT_dur = (commit − LT_start) + D_DOM` |
| H5 | mark 归属错误（旧 tid / 另一实例） | **未成立（可判定边界内）** | `ui_flips[tid]` 与 `marks.commit[tid]` 同 key；`dom_nodes` 该 id 唯一（`dom_hits=1`，iso） |

### 2.2 阶段 1 消融（同实例、同输入，D_DOM p50/p95）

| 臂 | 条件 | n | p50 | p95 | 判读 |
|---|---|---:|---:|---:|---|
| X0 | 基线（= A_clean） | 7/8 | **441.1** | 512.1 | 复现 PRODUCT_PATH |
| X1 | `__eureka_terminal_facts_flush_sync=on` | 3 | 528.2 | 644.0 | 无收益（更慢） |
| X2 | `__eureka_terminal_flush_sync=on` | 3 | 428.2 | 469.5 | 无收益 |
| X3 | `__eureka_facts_store_shared=on` | **1/3** | 288.3 | — | **UNDECIDABLE**（2 例 STALL 于 bind） |
| X4 | `__eureka_r13_nplus=on`（诊断） | 3 | 320.7 | 332.0 | 部分降（441→321），未达 ≤100 |

> 器械假绿排除：`x2c02=64.6` 出现在同实例跑满 ~16 例后的渲染层退化态（基线对照同样失败），**两个方向都不作判据**；R16 需「≤6 例/实例重启 + d1 子节点健康门」。

### 2.3 阶段 2 插桩（probe A，+29 行只读；已还原）

- 插入点：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:1604-1607`（`f02Mark('commit')` 之前）；记录目标节点 `data-cluster-terminated` / `data-cluster-state`、commit 序号；写入有界 `globalThis.__r155c_commits`。
- 结果（相对 `evt`，ms）：`p2c01` commit1 **132.1** / commit2 332.4 / commit3 463.5 / commit4 532.7 / t_ui 495.1；`p2c03` 同型。**首次 commit 已带终态属性**，之后仍在同任务内继续多轮渲染。
- 恒等式：`p2c01: 494 ≈ (commit 131.2) + D_DOM 362.9`。
- 收口：插桩已还原；备份 `test_reports/r15_5c/instrument/backup/ClusterTreeTrigger.tsx.bak` 与还原后文件 sha256 一致。
- rules-6 变更档：`.trae/documents/20261118_模块12_DDOM二次更新探针.md`。

### 2.4 红归因锚（H4 的三件套）

```yaml
red_attribution_anchor:
  defect_stack:
    - "探针 A：attr_seen_at_commit=seen（首次 commit 已带 data-cluster-terminated）"
    - "承重代码：ClusterTreeTrigger.tsx:1520（nplus=off 换 vm）+ :1590-1596（layout 按 vm 记忆）"
  log_line:
    - "longtask 对齐 20/20：|t_ui − LT_end| 最坏 1.0ms（read.timeOrigin 锚；已持久化于 timeline.json）"
  state_snapshot:
    - "p2c01 相对 evt：commit1 132.1 / commit2 332.4 / commit3 463.5 / commit4 532.7；t_ui 495.1"
    - "同任务：commit 后仍有 280–333ms 其它同步工作（逐组件未测）"
  attribution_argument:
    - "若 D_DOM 是属性延迟落地，首 commit 应 attr=false 且 D_DOM≈第二次 commit−第一次；实测首 commit 已 seen，且 t_ui 恒等于长任务结束 ⇒ 排除 H1/H2；H4 成立（同一 JS 任务剩余段 + observer 微任务投递）"
```

**仍未闭合**：commit 之后 280–333ms 的**逐组件占比**（React re-render / label 布局 / 其它订阅者）未测；因此「F2 合并 fan-out 能降多少」仍是设计预期，不是结论。

---

## 3. 修复策略（未实施；先红后绿设计已就绪）

| 候选 | 改法（file:line） | 预期 | 为什么本轮不落地 |
|---|---|---|---|
| **F1 局部开关** | `ClusterTreeTrigger.tsx:1105-1110` `isR13NPlusEnabled()` 默认改 ON（或首段默认开启） | 实测 441→**321**（n=3），减少可观测提交 | 只解决 1 个渲染源，**仍 >100**；改产品默认值属 F34-R13 决策面 |
| **F2 终态 fan-out 合并单次渲染（推荐）** | `subagentTerminal.ts:281-339` 多路径 `updateOneBlock` + `useClusterTerminalFacts.ts:579-590` 的 `setFacts`/`localStorage` 合并为**一批**：一次 notify / 一次 render | 目标 `D_DOM p50 ≤100` 且 `D_commit` 不劣化 | 跨文件行为改动（terminal/settlement 路径），需完整回归 + 红先证；属 Q-L2「flush 路径」但影响面需人类确认 |
| F3 降成本 | `modules/模块12_集群树可视化/src/view/LabelLayer.tsx` / `ClusterTreeCanvas.tsx`（label/canvas 布局 ~105ms/次，O(节点×边)） | 每次渲染成本 ↓ | **module12 改后需重建 dist**；超出本叶写面 |

**建议的下一轮（1 轮，先红后绿）**
1. 先补「commit 后剩余段逐组件归因」（只读探针：各组件 render/layout 起止 + 其它订阅者回调），**再**改 F2；
2. F2 红：现实现下 `D_DOM p50 >300`（红先证）；绿：同输入 ≥3 样本 `D_DOM p50 ≤100`，且 `D_commit`/`post_idle`/`B_render` 不劣化；
3. 若 F2 不足，叠加 F1 + F3；F3 需 module12 写权与重建授权；
4. 全程禁止改 `public/`；cherry 区段按 `cherry-write-surface.md` 逐文件登记（当前该文件**无 R15 行**，须先补登记）。

---

## 4. 停手 / R16

**停手：是。** 依据 CONTRACT §7：机制已定位到 H4 + 承重 file:line；但最小修复需产品默认值/跨文件行为/module12 重建之一，**预计再 1 轮**；已到「预计 ≥3 轮」边界前的最后可停点。

**R16 不启动。** 门槛（冻结）：
- D_DOM 策略定干净 + **修复/红绿完成**（或人类明确接受当前产品态）；
- n ≥ 21 valid、全 7 分量、**干净/风暴分臂且不混算**、`post_idle p95 ≤100`；
- 每臂 **≤6 例/实例重启**（防退化假绿）+ `d1` 子节点健康门；
- `seq`/`attr_term`/`attr_state` 分开落盘；`judge.verdict` 与 valid 口径并列；
- 输出 HTML report。

---

## 5. 残余（显式，不沉默）

| # | 项 | 性质 |
|---|---|---|
| R15.5c-1 | commit 后 280–333ms 的逐组件占比 | 未测；F2 收益因此只是设计预期 |
| R15.5c-2 | X3（shared facts store）n=1，2 例 STALL 于 bind | UNDECIDABLE，未写成「不承重」 |
| R15.5c-3 | clean 同实例累计 43 sessions（非严格 1–2） | 但 c01=50.8 / c02=491.9 已在低会话数横跨两态，结论不依赖后期高会话 |
| R15.5c-4 | `seq`（`__f02seq`）全 null | 仪器缺口；「二次 commit」在有 seq 通道前不可再判 |
| R15.5c-5 | `D_DOM` 与 `B_render` 数值重叠 | 不可相加；R16 须并列呈现 |
| R15.5c-6 | X3 因果、退化根因、terminated vs state 未分落盘 | 待 R16 / 下一轮 |
| R15.5c-7 | `OFFSET_REGISTRY` 行仍为历史 8773/5238 文案 | append-only；以 CONTRACT §4 + harness README §6 为准 |
| R15.5c-8 | GN-004 观察 = SOFT_BLOCK（5 项），已按观察逐项改口径 | 未宣称闭合；两处「红先证替换」已登记 |

---

## 6. 证据索引

| 内容 | 路径 |
|---|---|
| 组级契约（含环境变更） | `test_reports/r15_5c/CONTRACT.md` |
| A/B 汇总（机器） | `test_reports/r15_5c/ab_summary.json` |
| A_clean 逐样本 + 判读 | `test_reports/r15_5c/ab_clean_summary.{json,md}` |
| B_storm 逐样本 + 判读 | `test_reports/r15_5c/ab_storm_summary.{json,md}` |
| A_clean 原始/F40 九件 | `test_reports/r15_5c/arms/clean/{cases,f40,out,raw,trace}/**` |
| B_storm 原始/F40 九件 | `test_reports/r15_5c/arms/storm/{cases,f40,out,raw,trace}/**` |
| 静态机制勘察（H1–H5 + 探针设计） | `test_reports/r15_5c/ddom_mechanism.md` |
| 消融 + 插桩 + 红归因锚 | `test_reports/r15_5c/ddom_ablation.{json,md}` |
| 修复候选 + 红绿设计 + 回滚 | `test_reports/r15_5c/fix/README.md` |
| 插桩补丁与备份 | `test_reports/r15_5c/instrument/{probe_A.patch,backup/**}` |
| 红先证 | `test_reports/r15_5c/_harness/redfirst.json` |
| harness 使用说明 + 陷阱 | `test_reports/r15_5c/_harness/README.md` |

---

## 7. task_id / 委派台账

| 节点 | 角色 | subagent_type | task_id | 状态 |
|---|---|---|---|---|
| L1 D_DOM 静态机制 | 叶 | `general` | `ses_e11e9f421ffeoTpxcMxDtnOi43` | 已完成（只读） |
| L2 harness 构建 + A_clean + B_storm | 叶（同一子会话续接） | `general` | `ses_e11e9d067ffe3imM35ebDEcsvO` | 已完成（3 次续接：构建 / clean / storm） |
| L5 消融与插桩 | 叶 | `general` | `ses_e11b6be46ffeJlhqsQ2yXomTji` | 已完成（停手，未实施修复） |
| R15.5c 中层 | 中层 | 主线程（非 subagent） | — | 停手汇报，不自闭合 |

> 拓扑复核：L1 ∥ L2 并行（只读 + 新建目录）；clean/storm 串行（单重栈，§4.16）；L5 独立（单实例）。中层在拿到 A_clean 后**重估拓扑**：B_storm 降为补全 A/B（不改判读），机制定位优先 → 先 L5 后 B_storm 的排序由「决定性判据优先」驱动。
