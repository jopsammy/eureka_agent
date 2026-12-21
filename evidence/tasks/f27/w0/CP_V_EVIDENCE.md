# W0-INFRA · f27 CP-V 证据包（送 GN-004 复审）

> 批次：S5 W0 解门（2026-11-01）· 组级 lead = W0-INFRA。
> 写面：`test_reports/f27/w0/**`。**未启 dev、未跑 live、未启停共享核/桥、未改产品代码、未改锚点。**
> 性质：**证据整理 + 送审**，不是闭合声明。**CP-V = 双闸门（GN-004 + 人类 [V]）；本批不代签 [V]。**

---

## 一、CP-V 是什么（判据口径）

- 定形：f27 spec §四 `[V]` 价值判断节点（V10.3：**无图例 + 立方体状态语法 + 标签预算**；**呼吸态触发阈值**）。
- 证据面：`f27 checklist.md §四` CP-V 行 —— **双闸门**：① GN-004（执行者可在委派范围内发起并闭环）② 独立 AskUserQuestion 人类裁决。
- 当前三值（本批前置登记）：**未闭合**。已具备 = 设计闸材料 + 上一轮 GN-004 设计审（CAUTION-PASS）；**缺** = 本批 GN-004 复审结论 + 人类 [V]。

---

## 二、设计闸材料（可机判母本）

| 文件 | 内容 | 自检 |
|---|---|---|
| `test_reports/f27/r9/cp_v/CP_V_DESIGN.md` | 九态/六桶不变量、根相位、ghost/real 同现、usage/instance、HUD、DOM 锚点、契约测试清单 | — |
| `test_reports/f27/r9/cp_v/CP_V_SAMPLES.json` | 11 样例（10 intent + 2 cancel 帧 = 12 帧）；19 处 `data-r9-pending-intents` + 5 处 `data-r9-ghost-visibility`；red 41 条 | `json.load` **rc=0**；合法帧旧 token 零残留 |
| `test_reports/f27/r9/cp_v/CP_V_ERRATA.md` | 口径勘误（A1 无弧 / SUP-R9-01/02/03 等） | — |
| `test_reports/f27/r9/cp_v/CP_V_REVISION.md` | r2 修订：P1-1~P1-4 + O-1~O-5 逐条定稿，**硬分叉 0** | 见其 §一/§二 |

- 上一轮 GN-004 设计审：`ses_e85bc837cffe1aEDq2iXapNiC3` → **CAUTION-PASS，无 P0**；P1-1~P1-4 须在 P-1 派发前定稿（已由 r2 定稿）。
- **诚实边界（CP_V_REVISION §三）**：`planUsageInstances` 落地核验属 **P-1 消费前项**（2026-10-27 快照未检索到 usage 实现）；S11 是设计期可执行投影，**不是已运行结果**；规划 §2.1 仍写 RootPhase 4 值（设计以 3 值为准）。

---

## 三、R9 live 证据现状（CP-V 价值判据的实机侧）

> ⚠️ **代际更正（GN-004 复审 P1-1，经 `ses_e6b36ee82ffe4oxtS6FVFInBto` 指出）**：第一轮 `L_LIVE.md` 的 `observed` 已被 `L2_LIVE.md:116` 明令「**不得沿用**」；r9 L2-LIVE **未执行**（V2a/V2b/V3/V4 全未重取）。**本节以下内容为送审时口径，现状一律以 `L2_LIVE.md` 为准；V2a/V2b/V3/V4 当前三值 = 当前不可判定 / 未重取。** 不得据本节判产品绿。

> 证据源：`test_reports/f27/r9/live/L_LIVE.md`（2026-10-28 03:30，dev-14 单窗口）。**所有 `product_verdict = not_evaluated`；`observed` 仅器械级。**

### 3.1 V1（治理族终止 G1–G8）—— **observed（live 观测绿；r9 轮已重取）**

- 证据：`test_reports/f27/r9/live/v1_result_dev14_20261028_012420.json`（第一轮）；**r9 原生重跑件 = `test_reports/f27/r9/live/v1_result_r2_20261028_201302.json`**（GN-004 复审指出，据 `L2_LIVE.md:61`；本包改写时以 r9 件为准）。
- 结果：G1~G8 全绿（无 error boundary / 无 SubagentStateError / 主聊天存活 / 成员 `cancelled` / 无整页 reload / block status=cancelled / terminal fact 持久化 `actor=human`+`frameId` / finish 无错）。
- 目标治理子会话：`session_1793121816467_zeacr0ohm`（family=gn004）。

### 3.2 V2a（根相位 preparing→working→idle）—— **当前不可判定（不得判绿）**

- 10-27 早前口径：两次试跑 `generating` 全程 false，观测动作未发生 ⇒ 按器械自检**不可判定**（`r9_survey.md §十`）。
- 10-28 L-LIVE 口径：`v2a_open_L_20261028.json` verdict=`observed`，但 **n=1**，`intent→start` / `start→DOM` 的 **P50/P95=null（insufficient_samples）**；`ghost_dom_max=0`（自然窗口未捕获）。
- 结论：**三值 = 当前不可判定（样本不足）**。`observed` ≠ 绿；不得据 n=1 判产品通过。补充 n=2 来自 seam 注入（`start_hold=1800ms`），不代表自然时延。

### 3.3 V2b / V3 / V4 —— 部分 observed / 部分不可判定

| 项 | 三值 | 关键证据 |
|---|---|---|
| V2b replacement / start_before_reveal / timeout / governance / concurrency2 | **observed（器械级，seam 已标注）** | `test_reports/f27/r9/live/v2b/*` |
| V2b restored | **当前不可判定**（无真实 `restored=true` start；探针未造假） | `v2b/v2b_restored_20261028_013725.json` |
| V3 跨回合 usage | **当前不可判定**（强自检 `child_node_present=false` / `usage_anchor_present=false`；`usage_total=0`）＋ **产品侧缺口候选**（resumed child 不在当前树） | `v3_cross_turn_L3_20261028.json`、`llive_findings_20261028_032826.json` |
| V4 e2/e4/f34_t2/gov | **observed（器械级）** | `test_reports/f27/r9/live/v4/*` |
| V4 f34_t3 | **当前不可判定**（核内 3 层链存在，DOM 只渲染到 depth 2）＋ **产品侧缺口候选** | `v4/v4_f34_t3_20261028_032311.json` |

---

## 四、B7 桥稳定门缺口（CP-V 之后所有 live 闭合的总闸）

> 权威只读取证：`test_reports/f37/hsg/ui-redesign/audit/architecture_r9.md` §二（2026-10-31）。判据原文 = `f37-b7-reconcile-overhaul/spec.md:169`：**五项同时满足**才允许 R9 恢复 L2-LIVE；**SI 证据不能替代共享 8770 单窗口**。

| # | 判据 | 现状 | 判定 |
|---|---|---|---|
| ① | 单趟 <2s | SI 175ms / 274.3ms 绿；**共享 8770 无证据 JSON**（仅文字 tick1 347ms） | **共享无证据** |
| ② | 第二趟 append=0 | SI trip2 44ms / emitted 0 绿；共享仅文字（tick2 126ms/0），无证据文件 | **共享无证据** |
| ③ | 一次受控 eureka 回合 CPU 峰值 <30% + 5min 回落 | 唯一真实回合：**峰值 43.7% > 30%**、`timedOut=true`、110s、**无 5min 回落采样**；且跑在**旧构建**（pid 4572，修复源码 22:27–22:46）；修复后真实回合未跑（`real_turn_run=false`） | **未通过 / 当前构建未执行** |
| ④ | 0 客户端 CPU <1% | SI 0.586%/0.391% 绿；**共享修复后无证据**；历史反例 0 客户端 96.9→103→99.9% | **共享无证据** |
| ⑤ | healthz 200 | SI 40/40；共享历史 200 | **通过（字面）**；但 RC-2 假就绪未修，healthz 无 tick/trip/watermark 进度判据 |

**合计：共享面 0/5 可判「五项同时通过」；B7 稳定门未通过 ⇒ R9 L2-LIVE 不得恢复。** 间接后果：V2b/V3/V4 的 live 闭合、`R9-1/2/4` 的 live 面、任何 CP-V 之后的 live 判据都**卡在此门**。

> ⚠️ **补充（GN-004 复审 P1-2）**：本 §四 只承载 B7 **规则门**，**漏了 live 的「直接阻断」**——共享桥 CPU 自旋（PID 32028，0 客户端 96.9→103→99.9%；`architecture_r9.md:16,84-91`、`L2_LIVE.md:69-88`）与归因时窗（该证据早于 W7 修复，修复后未复测 ⇒ 只能判「未验证」，不能判「已消除」或「仍在」）。送 [V] 前须补入。

---

## 五、CP-V 送审要点（供 GN-004 独立判定）

1. **设计闸是否可机判**：九态/六桶不变量、ghost/real 同现按 intentKey 局部化、`pendingIntents` 不进 VM、DOM 锚点期望、S11 契约合法/非法双判 —— 是否可由 `CP_V_SAMPLES.json` + `CP_V_DESIGN.md` 独立复算。
2. **诚实语义**：`observed` 是否被误当绿（尤其 V2a n=1）；`restored` / V3 / f34_t3 是否如实标不可判定；探针 seam 是否逐例标注。
3. **B7 门**：是否承认「共享面 0/5」为 CP-V 之后的总闸，而不是以 SI 证据替代。
4. **不得代签 [V]**：GN-004 只给独立审查结论；人类 [V] 是第二个必须闸门。

---

## 六、三段交接

- **(1) 工程过程**：读 f27 spec/tasks/checklist 的 CP-V 行 → 读 `r9_survey.md` T0/T1/T2 台账 → 读 CP-V 四件（DESIGN/SAMPLES/ERRATA/REVISION）→ 读 `L_LIVE.md`（V1~V4）→ 读 B7 只读审计 `architecture_r9.md` §二 → 整理本证据包 → 送 GN-004 复审。
- **(2) 交接状态**：**CP-V 未闭合**；设计闸材料齐、上一轮 GN-004 = CAUTION-PASS、r2 硬分叉 0；本批 GN-004 复审结论见下方回填；**人类 [V] 未取得**。
- **(3) 最终结果**：本批产出 = 本证据包 + GN-004 复审结论（task_id 逐字见 §七）。**不宣称 CP-V 通过、不宣称 R9/W1-β 闭合。**

## 七、GN-004 复审回填

| 项 | 值 |
|---|---|
| subagent_type | `GN-004` |
| description | W0-INFRA f27 CP-V 证据包独立复审 |
| actual agent id（task 工具返回，逐字） | **`ses_e6b36ee82ffe4oxtS6FVFInBto`** |
| 结论 | **阻断（BLOCKED）**——阻断「以本版材料提交人类 [V]」这一动作，不判定设计闸内容无效 |
| 第二落点 | `.trae/documents/20261101_模块0_W0_INFRA_f27f34f36.md` |
| 状态 | 待复审（修包后） |

> **本审查不代签人类 [V]、不宣称 CP-V 通过 / R9 闭合 / W1-β 闭合。** 仪器声明：点名要求之 `gn004-eurekaspec-review` 未落位，按替代 reviewer 执行（GN-004 自述，见其诚实边界）。

## 八、GN-004 复审发现（本包待修；不得据此送 [V]）

### P0（阻断送审）

- **P0-1 材料范围与 CP-V 判据定义不匹配**：CP-V 定义含 **F1 标签预算 + F5 呼吸阈值**（`spec.md:72` / `checklist.md:84` / `tasks.md:46`），但本包承载的是 R9 瞬态设计（`CP_V_DESIGN.md:1,138`，「标签预算」在四件中 **0 次**）。两项待裁值仍以「`[V]` 待裁」挂在代码：`modules/模块12_集群树可视化/src/domain/clusterTree.ts:474-478`（阈值默认 1）、`labelSolver.ts:22-33,63-75`（全屏 8 / compact 0 / cap 8–24）。

### P1（须修）

- **P1-1 旧轮 observed 已被作废**：`L2_LIVE.md:116` 明写「第一轮 `L_LIVE.md` 的 observed 基于旧代码，**不得沿用**」；`L2_LIVE.md:106-114` 列 V2a/V2b/V3/V4 **未执行**。本包 §三 以 `L_LIVE.md` 作现状、且 `L2_LIVE` 命中 0 次 → **须改写为两轮关系表**；V1 改引 r9 件（`v1_result_r2_20261028_201302.json`）。
- **P1-2 漏掉 live 直接阻断**：共享桥 CPU 自旋（PID 32028，0 客户端 96.9→103→99.9%；`architecture_r9.md:16,84-91`；`L2_LIVE.md:69-88`）与归因时窗（2026-10-28 证据早于 W7 修复，修复后未复测 → 只能判「未验证」）未入包。
- **P1-3 关键锚点在产品代码中不存在**：`data-r9-node-kind` / `data-r9-turn-visibility` / `data-r9-error-boundary` 均 **0 处**（`modules/模块12_集群树可视化/src` + cherry renderer 只读扫描）；8/11 样例以 `node-kind` 为主判别式 → 「可机判」只在纸面成立；`error-boundary` 选择器永不匹配 = 恒真（D-B5-1 同类）。
- **P1-4 [V] 时点后于实现**：P-1/P-4 已落地（`ClusterIntentGhost.tsx` / `intentGhosts.ts` / `ClusterTreeTrigger.tsx:144-153` / `ClusterTreePanel.tsx:289`），材料未声明「追认性质」；`REAL_FADE_IN` 120ms / `data-r9-turn-visibility` / `node-kind` 未实现。
- **P1-5 同帧替换 ≤16.7ms 与探针 75ms 采样不相容**：`CP_V_DESIGN.md:265-269` + `CPV-S2.timing.sameFrameSwap.maxGapMs=16.7` vs live 探针 `--interval 0.075`（`L_LIVE.md:78`）→ 该判据当下**不可判定**，须补页内 rAF/MutationObserver 采样口径。

### P2（观察）

red 计数自相矛盾（REVISION `:57` 41 vs `:97` 40；独立复算 41）；S11 DOM ghost=0 无区分力；「缺席类」判据依赖采样密度；seam 未逐例进包；`data-cluster-stat-preparing` 落点与设计不一致；SUP-R9-01~07 未标「候选未生效」；V1「已达」与「observed」措辞不齐。

### 复审放行条件（GN-004 明示）

1. 补 **F5 呼吸阈值候选 + F1 标签预算候选**（2–4 选项，EC-7 选择题）与代码现值对账；
2. §三 改两轮现状（以 `L2_LIVE` 为准），V1 改引 r9 件；
3. 补直接阻断（桥自旋）+ 归因时窗 + `f37 spec.md:170` 诚实条款；
4. 出「已实现 / 未实现」清单 + 锚点差异（`node-kind` / `turn-visibility` / `fade-in` / `stat-preparing` 落点）；
5. SUP-R9-01~07 标「候选未生效」；建立第二落点文档。

> **次序建议（GN-004）**：先请人类裁「CP-V 是否拆分为 `CP-V-Design`（R9 瞬态）/ `CP-V-Value`（F1/F5 数值）」→ 按裁定补包 → GN-004 复审 → 人类 [V] → 才进入 B5 人类活测。
