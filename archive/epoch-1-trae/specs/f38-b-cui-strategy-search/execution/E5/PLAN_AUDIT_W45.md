# f38-b · W45 计划忠诚复核（PLAN_AUDIT_W45）

> **性质**：只读审计整合包，由 W45 复核组中层 lead 汇总四叶（A1–A4）产出；**不闭合 G3/G4/G5**，**不改**任何契约/阈值/夹具/产品代码/`modules/**`。**claim 上限 `model-conditional`**；本文件不宣称策略有效/产品可用/真实九成/causal。
> **输入**：`execution/E3/DENSITY_AUDIT_W31.md`、`execution/E3/CONSISTENCY_GATE.md`、`execution/E4/STAGE4_HANDOFF.md`、`execution/E2/{J_FROZEN,PREREG_ENGINEERING,PREREG_THEORY}.md`、`execution/GROUP_CONTRACT.md`、`execution/E3/S2K3_CALIBER_DECISION.md`、`PLAN.md`、`modules/模块14_崔判官系统/bench/f38b/**`、`test_reports/f38/**`（只读）。
> **三值纪律**：`已证实` = 有代码/数据/复算直接支撑；`推断` = 有方法+证据但非直接钉死；`不可判定` = 缺数据/缺裁决/器械自检不成立。**不把不可判定写成 PASS/FAIL**。
> **写面**：本文件 + `test_reports/f38/f38b_w45_audit/{A1,A2,A3,A4}/**`；其余只读。

---

## §1 一句话判决（≤3 句）

**计划的分阶段迭代逻辑本身仍成立，但“数据+器械已备好、可直接进入策略搜索”这一前提不成立**：当前 coverage 画布只是 35 个 pooled S2 窗中能 join 上的 **20 窗/10 会话/94 写步**（15 窗被静默丢弃，且混入 10 个 `s2k3_a` 稀疏臂点），度量又只含写步。

**更关键的是 H-eq 的强形式被同密度对照直接反驳**：1/窗密度下“窗首写步”覆盖 `.8298`、随机 `.5532`、窗尾 `.1064`（同 n=94），放置是当前最大杠杆；而它的最优解是**确定性的“窗首打点”**，不是 q——q/S4 在现标签下不可识别（灾点=全部 `tool_event` ⇒ 标签熵 0；注入又是固定网格、非风险条件化）。

---

## §2 四叶结论（每叶：已证实 / 推断 / 不可判定，带 file:line）

### A1 · 覆盖度量与画布口径重建

**已证实**
- `canvas = {(sid, window_index, step.seq) | decision_event=="tool_event"}`，即**写步**画布；`n=94`、20 窗、10 会话（`w31_density.py:41`；`consistency.py:3007-3008`；W45 独立复算：pool S2 35 窗，匹配 20 窗，缺 15 窗）。
- `d` 单位 = **window_index 距离**；`d_w=0`（同窗，要求 `step_seq < seq_f`）或 `w_f − r.window_index`；判据 `d_w≤d`（`GROUP_CONTRACT.md:100`；`consistency.py:2909-2913`）。
- 复算命中 W31 锚点：oracle d1=`78/94 .8298`；S0 d1=`10/94 .1064`；S0 d0=0；`first-write d1 = oracle d1 = 78/94`；`last-write d1 = 10/94`。
- W31 的 `oracle_safe = set(canvas)`（`w31_density.py:46`；`consistency.py:3022`）**不含** `oracle_arms.arm_oracle` 的 pre-fault 安全点（`arms.py:191-239`）——两者不是同一物。
- W31 的 S0 重建 `s0_safe={(sid,wi,max(ss))}` **不查 `counted∧verified`**（`w31_density.py:47`）；本数据 94 条全 `counted=True/verified=True`，数值上恰好无影响，但口径与 `arm_density`（`:75`）不一致。
- canvas 混入 `s2k3_a` **10/94** 点（W45 复算 case_mix：`s2k1=8, s2k1_b=28, s2k1_a=36, s2k1_c=12, s2k3_a=10`），即“S2 臂自身决策点集合”，不是纯 k1 穷举。

**推断**
- S0 d1 低不是“S0 差”，而是 **(a) 口径**：S0 唯一检查点在 window_close=`max(seq)`，同窗灾点都严格更早 ⇒ 同窗覆盖恒 0；**(c) 池化窗稀疏/多单窗会话**：`window_index` 断档（6/10 间隔 >1）与单窗会话使 d=1 无前窗可计；**(b) 次因**：读-only turn 占用 `window_index`，但读步不进 trace（`trace_loader.py:60-62,76-81`；`step_trace` 无读步）。
- `oracle=.8298` 是**画布结构上限**（“窗首写灾点”不可由同窗更早点覆盖；20 个窗首写中仅 4 个由相邻前窗补上），不是“信息/密度上限”。

**不可判定**
- 把读步/全 step 纳入 canvas 后的 coverage：缺 pooled 全窗逐 step `{seq,tool_kind,persisted,verified}`；raw_replay 仅一份样例 ⇒ 不可判定。按 `INV-B3`，非持久化读步作安全点本身应被契约否决（`GROUP_CONTRACT.md:114`）。
- §5 定义 oracle（含 pre-fault）的精确值：真值 ∈ `[.8298, 1.0]`；当前只能给下界。
- 15 个被丢窗后的“完整 canvas”数值：join 缺口（case 命名/窗口集不一致）未修 ⇒ 不可判定。

### A2 · 灾点结构与 q 的可分性

**已证实**
- coverage 的“灾点”= **S2 臂全部 `tool_event` 记录**（穷举，不是抽样）：`consistency.py:2986-2987,3007-3008,3022`；`w31_density.py:41,46`。⇒ 标签恒 1，`H(y)=0`。
- 注入的“灾点”= **单个 `inject_seq` 步**，来自冻结网格 `INJECT_SEQS=(3,6,9,11,18,27,31)`（`smoke_outcome.py:148`；`fixture_v3.py:98,111-112`）；`inject.py:58-79,151-176` 是**确定性定点**，非 i.i.d.、非风险条件化；缺失时锚到后继可观测点（`:167-176`）。
- 读步不入 trace：`Step.has_success_write` 要求 `reversible is True ∧ bytes_logical>0`（`trace_loader.py:76-81`），features 禁 truth key（`:42-57`）。⇒ coverage 是**写步覆盖率**，不是“全体动作覆盖率”。
- `d_w` 分布（每窗 tool_event 数，n=20）：min 1 / p25 2 / 中位 6 / 均值 4.7 / p75 6 / p95 6.3 / max 12；双峰（k1 稠密窗 vs k3 稀疏窗）。

**推断**
- q 可用预测信息上界 ≈ **0 bit**：主目标（coverage 灾点）单类，MI/AUC 无定义；备选注入网格标签（n=94，正类 25）AUC `0.5055` bootstrap 95% CI `[0.371,0.643]`，5 折 CV 均值 0.5102；MI `0.0045 bit` 低于插件偏差地板 `0.0153 bit`。⇒ q 最好只能复现基率；S4 在现画布上**无信号可学**。
- “同 k/窗”不等于“同 per-step 密度”：窗大小异构 + `min(k,len)` 饱和（`w31_density.py:66`；`consistency.py:3015-3021`）⇒ 现行 density-response 的“同密度”实为“同 k/窗”，被窗大小污染。

**不可判定**
- 真实每步自然故障概率 / 对自然失败的 AUC：语料无自然失败标签（truth key 被禁），不可判定。
- canvas 混入 `s2k3_a` 造成的 coverage 偏差量级：未拆 k1/k3 分层，不可判定。
- 注入网格在真实多会话 `step.seq` 上的落点唯一性：`inject_seq` 为绝对值，真实多会话无唯一性保证，不可判定。

### A3 · 密度-覆盖律与放置无关性

**已证实**
- 同密度（同 k/窗，n=94）`oracle_k − random(seed7)`：k1 `+.2766 [.192,.372]`；k2 `+.0957 [.043,.160]`；k3 `+.0745 [.032,.138]`；k4 `+.0106 [.000,.032]`。
- **机制引理**：d≥1 时 `coverage(S) = coverage({每窗被选最小步})`（20 窗 × 全放置 × d1/2/5/10 实证 equal）；⇒ `oracle_k`（每窗最早 k 步）= `oracle_full`（全 k≥1、全 d），差 `0.0000 [0.000,0.000]`。
- `deterministic` 并非一律更优：**窗首对齐 front(=oracle_k) 显著更优**；**周期性 stride（每 k,2k,…）在 k≥3 显著劣于随机**：k2 `−.0851 [−.170,−.011]`、k3 `−.2553 [−.351,−.160]`、k4 `−.4468 [−.553,−.340]`。
- d 扩展：`oracle_full` d2 `.8511`、d5=d10 `.8936`；`oracle_k(front)` 在所有 d、k=1..4 **恒等于 oracle_full**；同密度 `oracle_k−random` 在 d2/5/10 仍非 0（低 k 最显著）。
- `CB-3` 的“**同密度 random==oracle, gap=0**”（`GROUP_CONTRACT.md:142-148`）在 operative density（k≈2/窗）**不成立**：random k2 `.7340` vs oracle `.8298`，gap `.0958`；只有 k≥窗宽（random=全步=oracle）的退化点成立。
- `STAGE4_HANDOFF §4` 的“同密度对照”**未完整落地**：现有仅 `oracle_arms.py` 的 `random/s3_density_matches_s2`（**决策数**同密度，无放置对照）；CB-3/CB-4 改的是密度响应/嵌套阶梯（测密度、不隔离放置），**同 k 放置对照(oracle-k vs random-k) 无实现、无波次产物**。

**推断**
- 放置敏感集中于**多步窗**（random 未命中早期步）：`ses_rr2fppa…/w5` 6 步，front 5/6 vs random 2/6，`+.500 [.167,.833]`；`ses_yn2h7cn…/w2` `+.333`；`ses_bkdktop…/w1`、`ses_rr2fppa…/w1`、`ses_a4fkkvoo…/w5` 各 `+.167`。短窗（n=1,2）stride 周期性完全失手（`−1.0`/`−0.5`）。
- 单窗显著性受功效限制：仅 `rr2fppa/w5` 单窗 CI 排 0；聚合 n=94 缺口 CI 显著，单窗为描述性。

**不可判定**
- 结论限 W31 canvas（20 窗/94 点）；V9-holdout S2（47 窗）未复跑 ⇒ 不可外推。
- `oracle_k=full` 依赖“canvas 点均可 placeable safe”的理想化；真实 S2 以 `has_success_write` 每 k 步打点，未必能置窗首 ⇒ “1 点/窗达满覆盖”是**指标+理想画布性质**，不是已实现的真实策略结论。

### A4 · 预注册与可证伪性

**已证实**
- `C_min=0.90` 在**固定单一 d** 上可证伪（Wilson LB 是机械谓词，`J_FROZEN.md:88-96`；`PLAN.md:211`）；但在 **d* 未定**（`PLAN.md:365` P-2；`J_FROZEN.md:120-132`）时，“∃π* 在主口径 d* 上达标”不是单一良定义命题：多 d 择优 + `∃π*` 选择会引入未控制的 winner's curse。
- **n=28 时 Wilson 95% LB 在 p̂=1.0 也只有 `0.8794 < 0.90`**（n=35→0.9011；n=47 p̂=1.0→0.9244、p̂=.99→0.9069、p̂=.95→0.8471）。⇒ S3 现 n=28 时 `C_min=0.90` **数学上不可达**（恒假，不是策略失败）。
- 功效缺口：`n_power=150`（CB-6）vs S2=47 / S3=28（`GROUP_CONTRACT.md:161-173`）；CB-7 自报 95% 上界 `.1840`、power `.312`、弱认证。
- CB-5 内部矛盾：CI 上界≤0.10 与 n_min=38 不可同时满足（n=40 上界≈.18，需 n≈384）；`note.md:958-973` 明载为规格错误，CB-5 CI-form 标 `SUPERSEDED`。
- CB-3 时间线：`note.md:321` 明载“CB-3 在 W30 `oracle>random` FAIL 之后（04:27→05:01）引入”，自评“失败后 criterion swap”。
- CB-7 时间线：以 n=47 GOF 结果为准并登记 `.1840/.312`（`GROUP_CONTRACT.md:169-173`；`note.md:1035,1093`）。
- `B_max` 单位口径冲突：`J_FROZEN.md:61-65` 裁“bytes/window，当前可裁定”；`GROUP_CONTRACT.md:51` 仍写“当前不可裁定”。
- 最新 G3 记录（W43）为 `UNDECIDABLE(S3 28/30)`（`note.md:1080,1093`），而 `STAGE4_HANDOFF.md:3` 写“G3 = 已闭合（限定）”——“限定闭合”若指接受残余，不能写成 G3 PASS；阶段 4 入口须显式区分。

**推断**
- CB-3 / CB-4 / CB-7 属“事后口径变更”（CB-4 是收紧前版，CB-7 是结果后弱化）；CB-2 是合法代数细化但发生在 W23 后（适用域收窄）；CB-1 的 0.10 理由是结果无关先验，但同节已载 W18 读数，动机**不可判定**。
- 若按“H2 冻结 d* + d 网格 + FWER + π* 选择 + n_main + 独立评估 split”补齐，可把多 d 问题降为单一预注册检验；这是最小充分条件，不是现状。

**不可判定**
- CB-1 的真实动机（是否见结果后选 0.10）：原文自称结果无关，无法从文本证伪。
- 人类是否已把 CB-3/4/7 作为“新 episode + 新旧并列”批准：需 note/人类签收原文核对；当前只见口径文本。
- `B_max` 的真值/单位最终裁决：H2 未裁。

---

## §3 四条“证据链 → 计划后果”

### 链 1｜数据/器械链：A1 + A2

- **证据**：pool S2 35 窗 → 仅 20 窗/94 点可 join（15 窗静默丢弃）；canvas 混入 10/94 `s2k3_a`；只含写步；W31 oracle 缺 pre-fault；S0 重建不查 `counted`；G3 最新仍 `UNDECIDABLE(S3 28/30)`。
- **推翻的前提**：“数据 + 器械已备好，可直接进入阶段 4 策略搜索。”
- **后果**：在现画布上做“首轮策略搜索”会是在 **20 窗/10 会话的有偏子集**上搜；任何 Pareto/策略排序都不可外推到 S2 总体（更不用说 V9-holdout），且与 `RETRO_STAGE3` 的 57.1% 仪器/口径返工模式同源。
- **替代路线**：先把“画布 join + 写步/读步语义 + S0 counted + oracle 定义”修到可判，再重跑 W31/W45；修好前阶段 4 只能出 `UNDECIDABLE(caliber)`，不能出策略结论。

### 链 2｜放置链：A1 + A3

- **证据**：同密度 1/窗：first-write `.8298`、random `.5532`、last-write `.1064`；`oracle_k=oracle_full` 全 k≥1/全 d；`oracle_k−random` k1/k2/k3 CI 均 >0；多步窗 `rr2fppa/w5 +.500`。
- **推翻的前提**：“`coverage@loss` 近似只由密度决定，S2≈S3≈random≈oracle 同密度；放置无所谓。”
- **后果**：**H-eq 强形式不成立**；“稀疏不免费”应改写为“**随机稀疏**不免费；窗首确定性稀疏在现画布可达上限（理想化，待真臂验证）”。产品级结论 `DENSITY_AUDIT_W31.md §D` / `STAGE4_HANDOFF §4` 的“达 90% 需 ~64% 密度”是 **random placement** 的曲线，不是 density 本身的曲线。
- **替代路线**：把“窗首写步打点”（S2-front / S0 镜像）立为第一代确定性候选；在固定放置下重画 density-response；同密度对照至少含 front / stride / random / oracle-k 四组。

### 链 3｜q 链：A2

- **证据**：coverage 灾点=全部 `tool_event` ⇒ 标签恒 1、`H(y)=0`；注入是冻结网格定点、非 i.i.d./非风险条件化；注入网格 AUC `.5055 [.371,.643]`；读步不入 trace。
- **推翻的前提**：“唯一没被检验的杠杆是 q 驱动/风险自适应放置（S4），而它只是被 BLOCKED。”
- **后果**：S4 不是“被阻塞的潜力”，而是**现标签下不可识别**（没有负类/没有风险条件化机制）；继续为 q 投入阶段 4 的搜索预算，期望收益≈0。真正的杠杆是**确定性放置 + 窗口边界语义**，不需要 q。
- **替代路线**：把 S4 标 `UNDECIDABLE(no_labels)` 并移出第一代；若未来要用 q，先补“自然失败标签/风险代理+人类语义裁定”，否则不做。

### 链 4｜预注册/功效链：A4

- **证据**：d* 未定 ⇒ “∃π* 在 d* 上达标”非单一预注册命题；n=28 时 C_min=.90 数学不可达；n=47 vs n_power=150 仅弱认证；CB-3/4/7 事后口径变更；`B_max` 单位冲突。
- **推翻的前提**：“阶段 4/5 可在现有 J/预注册下给出 Go/No-Go。”
- **后果**：即使数据修好，阶段 4/5 的“达标/不达标”仍**不可判**：d* 可事后选、n 不足、阈值单位冲突；任何“Go”都会是弱认证/口径漂移。
- **替代路线**：H2 冻结 `d* + d 网格 + FWER + π* 选择 + n_main + 独立 split`；CB-3/4/7 重开 episode（新旧并列）；先修 `B_max` 单位冲突；在此之前阶段 4/5 只出 `UNDECIDABLE` 与“候选可算”。

---

## §4 必须由人类裁决的分叉（≤4，选择题 + 代价）

### F1｜先修口径，还是继续搜？
- **A. 先修口径再搜（推荐）**：修 canvas join（35→完整或明写缺失）、写步/读步语义、S0 `counted`、oracle 定义，重跑 W31/W45。代价：1–2 波 + 重算已发布数字；收益：恢复可判性，避免在有偏子集上搜。
- **B. 在现画布上继续阶段 4**：代价：结论仅限 20 窗/94 点、不可外推；收益：快，但大概率返工（与 57.1% 仪器返工同源）。
- **C. 改 `d` 为“write-turn 序”并列旧口径**：代价：所有已发布 `d` 数字需并列重算；收益：消除读-only turn 对 `d` 的污染（A1 反例 `ses_rr2fppa…`）。

### F2｜第一代策略方向？
- **A. 立 S2-front（窗首成功写步确定性打点）为第一代候选**：代价：新臂接线/复算；收益：在现画布上 1/窗可从 `.553` 提到 `.830`（理想化，待真臂验证），且不需要 q。
- **B. 只做 validity 修复，不新增臂**：代价：保留“稀疏不免费”原结论；收益：改动最小，但可能错过最大杠杆。
- **C. 继续 q/S4**：代价：无标签/无信号，大概率 `UNDECIDABLE`；收益：≈0（不推荐）。

### F3｜预注册怎么处理？
- **A. H2 冻结 `d* + d 网格 + FWER + π* 选择 + n_main + 独立 split`，CB-3/4/7 标“事后口径变更”重开 episode**：代价：人类裁决 + 重跑；收益：阶段 4/5 可判。
- **B. 接受弱认证，阶段 4/5 只出弱认证结论**：代价：不能声称 90%；收益：快，但产品 Go/No-Go 仍不可用。
- **C. 暂停阶段 4/5**：代价：进度停；收益：不产出不可判结论。

### F4｜“稀疏不免费”产品结论怎么改？
- **A. 改写为“随机稀疏不免费；窗首确定性稀疏在现画布达上限（理想化，待真臂验证）”并同步策略卡/Go-No-Go**：代价：文案/锚点更新；收益：诚实且指向新臂。
- **B. 保留原结论 + 标注“仅 random placement”**：代价：易被误读为 density 定律；收益：改动小。
- **C. 撤回待重跑**：代价：产品输入空窗；收益：最保守。

---

## §5 主线程可直接消费的“下一步最小工作包”（≤5，按价值/代价排序）

| # | 工作包 | 价值 | 代价 | 产出/验收 |
|---|---|---|---|---|
| 1 | **修 canvas join + 分层**：把 35 个 pooled S2 窗全部匹配或明写缺失原因；剔除/分层 `s2k3_a`；重跑 W31 口径 | 高（恢复可判性） | 中（1 波离线） | 新 `w31` 产物 + 与旧值并列；`n`/窗数/会话数可核对 |
| 2 | **立 S2-front 臂并跑同密度对照**：窗首成功写步打点 vs S2@k / random / S0；同一 `_w16_cov` | 高（最大杠杆） | 中（新臂 + 离线复算） | front/stride/random/oracle-k 四组 + CI；真实 trace |
| 3 | **口径契约裁决**：write-step vs read-step、`d`=window index vs write-turn、oracle 是否含 pre-fault、S0 `counted` | 高（防再返工） | 低（人类/契约裁决） | 一份口径裁决 + 对 W31/STAGE4 的影响清单 |
| 4 | **预注册修复**：H2 冻结 `d*`、FWER、`π*` 选择、`n_main`；CB-3/4/7 重开 episode；修 `B_max` 单位冲突 | 高（阶段 4/5 可判） | 低计算/需人类 | H2 裁决 + 新版 J/CB 并列 |
| 5 | **若仍保留 q：先补自然失败标签/风险代理；否则关闭 S4** | 低（现无信号） | 高（采标签） | S4 标 `UNDECIDABLE(no_labels)` 或新标签数据集 |

> 排序理由：1/3 是“让现有数字可信”的前置；2 是唯一可能改变产品结论的正向杠杆；4 是“结论可判”的前置；5 价值最低、成本最高，建议不做除非有标签来源。

---

## §6 附录

### 6.1 复算命令 / 脚本

```powershell
cd D:\eureka_agent
$env:PYTHONIOENCODING="utf-8"
python test_reports\f38\f38b_w45_audit\A1\recompute.py
python test_reports\f38\f38b_w45_audit\A2\a2_analyse.py
python test_reports\f38\f38b_w45_audit\A3\a3_analysis.py
```
- A1 产物：`A1/recompute.py`、`A1/findings.json`（复现 `78/94`、`10/94`、变体口径/放置扫描）。
- A2 产物：`A2/a2_analyse.py`、`A2/a2_report.json`、`A2/A2_SUMMARY.md`（灾点标签/注入网格/AUC/MI/d_w 分布）。
- A3 产物：`A3/a3_analysis.py`、`A3/A3_analysis.json`、`A3/SUMMARY_A3.md`、`A3/run_log.txt`（同密度四组 + d 扩展 + 反例窗）。
- A4 产物：`A4/REPORT.md`（CB 时间线/功效/不可答判据）。
- 独立抽检（本中层）：`C:\Users\jopsa\AppData\Local\Temp\opencode\w45_integrate_check.py`（pool 35/匹配 20/94 点/case_mix/first=oracle/last=10/94，已复现）。

### 6.2 反例清单（具体到 session/window/seq）

| # | 反例 | 证据 | 影响 |
|---|---|---|---|
| 1 | 读-only turn 消耗 `d` | `ses_rr2fppa3us4gjdlv26wurrzf`：`turn_info` 显示 turn2/4 `write_turn:false`，`window_index_set=[1,3,5]`；w3/seq13、w5/seq19 为窗首写，d=1 前窗 index 差=2 ⇒ 不可覆盖 | 说明 `d` 以 window_index 计会被读-only turn 污染；S0/oracle d1 被压低 |
| 2 | 单窗会话 → S0 结构必 0 | `ses_...mt2qjnza`、`ses_...geulai7s`（各 1 窗） | S0 无跨窗通道；S0 d1 低不是策略差 |
| 3 | 单写窗 | `ses_...j66i77ss` w2 仅 seq13 一步（首即尾） | S0 d1 唯一非零例（w1 close 覆盖） |
| 4 | 窗首写不可覆盖 | 20 个窗首写灾点中 16 个在所有 d 下不可覆盖（10 会话首步 + 6 窗号断档首步） | oracle=.8298 是画布结构上限，不是信息上限 |
| 5 | 同 k 不同 per-step 密度 | k3 稀疏窗（中位 2）vs k1 稠密窗（中位 6，max 12） | “同密度对照”被窗大小污染 |
| 6 | 放置敏感窗 | `rr2fppa/w5` front 5/6 vs random 2/6 `+.500 [.167,.833]`；`yn2h7cn/w2 +.333`；`bkdktop/w1 +.167` | H-eq 的反例；放置非无关 |
| 7 | 15 个 pooled S2 窗被丢 | pool S2=35，join 仅 20；`pool_meta` 与 `step_trace` case/窗口集不一致 | canvas 是有偏子样本，绝对数不可外推 |
| 8 | canvas 混入 k3 | 94 点中 `s2k3_a=10` | “全部 tool_event”不纯；需分层 |

### 6.3 未闭合项（三值 + 解锁）

| # | 项 | 三值 | 解锁条件 |
|---|---|---|---|
| 1 | canvas 完整 join（35 窗） | **未闭合/不可判定** | 修 `pooled_windows × step_trace` join，重跑 W31 |
| 2 | 读步/全 step 语义 | **不可判定（需契约裁决）** | `INV-B3` 语义裁定；补逐 step `tool_kind/persisted/verified` |
| 3 | §5 oracle（含 pre-fault）精确值 | **不可判定** | 对 pooled trace 跑 `arms.arm_oracle` + `bench.materialize`，再 `_w16_cov` |
| 4 | `d` = window index vs write-turn | **不可判定（需 H2/契约）** | 并列两口径重算，人类选主口径 |
| 5 | q 可用性 / S4 | **UNDECIDABLE(no_labels)** | 自然失败标签/风险代理 + 人类语义裁定；否则关闭 |
| 6 | V9-holdout 复现（47 窗） | **未执行** | 同协议 V9-holdout S2 复跑 A3 脚本 |
| 7 | `C_min` 可证伪（d*） | **未闭合** | H2 冻结 d* + FWER + π* 选择 + n_main |
| 8 | 功效（n_power=150） | **未闭合（弱认证）** | 补到 n≥150 或人类接受弱认证 |
| 9 | CB-3/4/7 事后性 | **待人类裁决** | 新 episode + 人类批 + 新旧并列 |
| 10 | `B_max` 单位冲突 | **未闭合** | H2 数值 + 同步 `GROUP_CONTRACT §2` 与 `J.3` |
| 11 | G3“限定闭合”与 W43 `UNDECIDABLE` | **口径冲突** | 在阶段 4 入口显式定义“接受残余”vs“未闭合” |
| 12 | S2-front 真实可实现性 | **未执行** | 新臂接线 + 真 trace 同密度对照 |

### 6.4 台账（task_id 逐字；本中层自身上报限制）

| 角色 | subagent_type | task_id（逐字，来自 task 工具返回） | 状态 |
|---|---|---|---|
| W45-A1 | general | `ses_de4d0919effeeX6Pd1mtgMh117` | 已返回（叶报告 + A1 产物） |
| W45-A2 | general | `ses_de4d05cc9ffeqrbaCvGg3VLshh` | 已返回（叶报告 + A2 产物） |
| W45-A3 | general | `ses_de4d022d8ffefC5oMquElTNGUP` | 已返回（叶报告 + A3 产物） |
| W45-A4 | general | `ses_de4cfecedffexnF52699TnD0Kx` | 已返回（叶报告 + A4 产物） |
| W45 中层 lead（本会话） | general | **当前不可判定**（由集群根从 `task` 工具返回结果捕获；本会话不可见自身 `task_id`，不得编造） | 已整合，不宣称闭合 |

### 6.5 边界声明

- 本审计**只读**：未跑 bench、未注入、未起进程/端口、未碰核桥/Cherry；未改 `modules/**`、夹具、契约、阈值。
- 本审计**不闭合 G3/G4/G5**；四叶自算数字建议由独立主体盲复算后再入策略卡。
- 本审计的“已证实”只到“在给定画布/代码/文本上成立”；不构成产品可用/真实九成/causal 证据。
- “限定闭合”的 G3 与 W43 最新 `UNDECIDABLE(S3 28/30)` 的口径差异，须在阶段 4 入口由人类明确，不得用“限定闭合”替代三值判定。
