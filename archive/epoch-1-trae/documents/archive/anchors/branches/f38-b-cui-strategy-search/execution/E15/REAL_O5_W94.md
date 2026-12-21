# W94 · REAL_O5 —— 真实会话数据上的 O5（离线事后 oracle 遗憾）

> **性质 / claim 上限**：`model-conditional`、**离线事后分析**（offline post-hoc）。**不宣称**产品结论 / G3 / 闭合；`product_conclusion = NOT_RUN`，`real_stack = False`（未起核 / 桥 / Cherry，全程只读现有证据、无 spawn）。
> **三值口径**：已确认 / 未闭合 / 当前不可判定（逐项标注，不压扁）。
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线可写；共享面只读）＋ `cross-branch-coordination`（TSL：共享面只读）。
> **权威证据**：`test_reports/f38/f38b_w94_realo5/20261202T062142Z/`（`survey.json` / `o5_sessions.json` / `aggregate.json` / `selfcheck.json` / `redfirst.json` / `w94_real_o5.py`）。
> **代码**：`w94_real_o5.py`（本证据目录内，离线提取 + O5 计算；内置 120s 代码级 deadline + RSS≤1024MB 资源门）。
> **输入文档缺失登记（如实）**：任务点名的 `E10/OBJECTIVES_W72D.md`、`E14/INTEGRATED_W73.md`、`E12/F1_SIGNAL_TIER_W65.md`、`E14/V2_ROLLOUT_W74.md` **在本仓当前不存在**（根目录无 `E10/`、无 `E12/`；`E14/` 仅有 `SCALE_LAW_W72A.md`/`THREAD_ARCH_W72E.md`/`LIVE_E2E_W75.md`/`CHANNEL_A_REAL_W77.md`/`FIX_BASELINE_PREFIX_W79.md`）。改用同支线权威等价件：`f38b_w72d_obj/20261201T061401Z/{RESULTS,META,CROSS_TABLE}.json` + `bench/f38b/v5/objectives_v5.py`（O5 公式正本）；`f38b_w73_integrated/20261201T081637Z/SUMMARY.md`；`f38b_w65_tier/…/INDEP_VERIFY_W65.md`；`f38b_w74_v2/20261201T084149Z/INDEP_VERIFY_W74.md`。`E15/` 原本不存在，本文件为本支线新建首个产物。

---

## §1 数据与样本

### 1.1 证据盘点（只读）

在任务列出的 7 个证据根下递归发现含 `journal.log`（CUI 帧存储）的会话存储，解析帧（`u32_le(len) || json || u32_le(crc32c)`，`cui.core/1.0.0`），并配对同 run 的 `checkpoints.jsonl`（检查点放置）与 `report_f1v2.json` / `*summary*.json`（`f1_v2_signal` 信号历史）。

| 证据根 | 贡献（本 O5 口径） |
|---|---|
| `f38b_w75_live/*` | 7 个 store（6 个不同 session；2 个是同一 session 的 `data_f1v2`/`data_s0` 双份）；arm=`F1`，`n_writes=3`，1 个 S2 信号；检查点 1–3 个（含 step 模式 3 个） |
| `f38b_w76_default/*` | 2 run → 4 store（2 个不同 session，F1-v2 与 S0 双份）；`n_writes=3`，1 个 S2 信号；检查点 1–2 个 |
| `f38b_w89_ui/*` | 1 store（`cui_data`）；`n_writes=1`，**0 个信号**；1 个 turn 检查点 |
| `f38b_w77_ca_real/*` | **无 CUI step-journal**（adapter L0–L5 证据）；仅 L3 一个真实单写会话（`n=1`，已在 `CHANNEL_A_REAL_W77.md` 文档化）——纳入也不改变结论 |
| `f38b_w79_fix/*` | **无 CUI step-journal**（stock-spawn 修复 + 红队 adapter 证据）；L3 一个真实单写会话（`n=1`，`FIX_BASELINE_PREFIX_W79.md`） |
| `f38b_w88b_gui/*` | `cui_data/` 仅有 `b4_learner_snapshot.json` / `f1_arm_state.json`，**无 journal / checkpoints** |
| `f38b_w91_cherry/*` | 仅 renderer/typecheck 证据，**无 CUI store** |

**样本规模（如实）**：`13` 个 store → **`10` 个不同 session**（其中 **`9` 个含信号**）；`n_writes` 最大 **`3`**；信号总数 **`12`**；检查点总数 **`17`**。全部 10 个 session 都是**同一类脚本化 E2E 探针**（一次回复内 `3×write + 1×bash 非零退出 + 1×read`，S2 信号即那次 bash 失败），**不是自然工作负载**。

### 1.2 写事件 / 信号 / 检查点 的取法

- **写事件（step 时间线）**：`journal.log` 中 `kind="fs.change"` 的记录，按 `seq` 排序；`n = n_writes`。
- **信号位置**：`f1_v2_signal`（本批全部为 `S2_exit_nonzero`）。以 `raw_f1v2.jsonl` 复核工具顺序：3 个 `write` 的 `tool.result`（`ok=true`）**均先于** `bash` 的 `tool.result`（`ok=false, exit=1`）⇒ 信号落在写带之后，记作虚拟位置 `s = n_writes`（在 `0..n` 写域内"写完之后的边界"）。此映射写入 `o5_sessions.json` 的 `signals` 字段，可复核。
- **检查点放置**：`checkpoints.jsonl` 每条取 `total_entries`（该检查点覆盖的写数）→ 写位置 `min(total_entries, n) − 1`（0-indexed，最后一个被覆盖的写）。`C = 不同检查点位置数 / n`。`arm` 取 `arm_id`。
- **覆盖 / 损失**：沿用 W54 **inclusive 损失** `loss_vector`（某步被「不晚于它」的最近检查点保护；检查点保护自身；`L = 0`）。

---

## §2 O5 定义与参数

### 2.1 定义（W72-D 正本，`objectives_v5.py::frontier_regret`）

对放置 `X`（检查点布尔/位置集）与真实信号集：

```
Δ(X) = Σ 在 oracle 前沿 g=(V(g), C(g)) 上取最小：
       min_g [ α · max(0, V(g) − V(X))_+  +  β · max(0, C(X) − C(g))_+ ]
```

- `V` = **被覆盖的信号价值**（此处信号等权，`V = 被覆盖信号数 / 信号总数`；覆盖判据 `L ≤ d`）。W72-D 的 O1 即真危险率加权覆盖质量；本真实数据每个信号是观测到的 Tier-1 事件（点质量），故 `V ∈ {0,1}` 的分数形式。
- `C` = **打点密度** `#checkpoints / n`。
- `frontier` = 在信号已知前提下，用 oracle 放置（贪心最大化覆盖、同预算）对密度扫描 `ρ ∈ {0.03,0.06,0.10,0.15,0.25,0.50,1.0}` 生成 `(V(g), C(g))` 的 Pareto 点集（模拟"上帝前沿"）。
- `Δ = 0` ⟺ X 落在前沿（不存在同时更少打点、不少覆盖的 g）；`Δ > 0` ⟺ 相对前沿有可削减的加权距离。

### 2.2 参数（主判据 + 敏感性）

| 项 | 主判据 | 敏感性 |
|---|---|---|
| 容差 d | **5**（W72-D / W74 「O5 d5」口径） | α/β 敏感性；d∈{1,3}（边界，见 §4.2） |
| α（价值差权重） | **0.1** | 1.0（W72-D 默认） |
| β（打点差权重） | **1.0** | 0.1 |
| 预算 k | 三策略同预算：`k = F1-v2 实际检查点数` | — |

三策略：`F1-v2` = 实际发布的检查点放置；`S-DP` = 结构均匀间距（同预算 k）；`oracle` = 已知信号位置下的最优放置（同预算 k）。收益定义沿用 W74：`gain = (O5_SDP − O5_F1) / O5_SDP`（**S-DP O5=0 时不可定义**）。

> **对照量说明（诚实）**：W74 `INDEP_VERIFY_W74.md` 记的 **+51.4% / +62.0%**（L=1e4/1e5）是 **v5 估计器级**、在建模画布（`R_ANTI/R_DUR/W_DUR/W_DENY` 为假设、非逐事件重放）上算的 `adv=(O5_SDP−O5_v2)/O5_SDP`；W73 饱和值 `O5_d5≈60.3%`。二者共同构成任务所说的 **"+51~62%"合成估计**。

### 2.3 器械自检与红先证（证明判据非恒真）

- **红先证**（`redfirst.json`）：构造一条 **n=60 合成长会话**、两信号位于 `[12,40]`；`S-DP`（均匀 3 点 `[0,20,40]`）`V=0.5`，F1 式知情放置 `V=1.0`；`O5_SDP=0.500`、`O5_F1=0.000`，`red_ok=true`、`green_ok=true`。⇒ **O5 器械在可辨识输入上确实能给出非零、可区分结果**（不是恒 0）。
- **自检**（`selfcheck.json`）：13 store 全部帧解析成功、`stores_torn=0`；信号总数 12、检查点总数 17；`elapsed_s=0.909`（≪120s 代码级墙）；未 spawn 任何子进程。
- **适配器口径**：本件是**对既有证据的离线事后分析**，不驱动真实系统、不产生 live 观测，故不走 MDLT 唯一入口 `test_entry_adapter.py`（该入口约束的是通道 A/B 的正式执行/取证）。本件用代码级 deadline + RSS 门替代装置资源纪律。

---

## §3 逐会话表（主判据：d=5，α=0.1，β=1.0）

> `V=F1-v2` 的覆盖（三策略在 d=5 下 V 均为 1）；`C` = F1-v2 密度；`gain` = F1-v2 相对 S-DP 的 O5 降幅。位置为 0-indexed 写步。

| # | store (rel) | session | arm | n_wr | n_sig | n_ckpt | F1 pos | S-DP pos | V | C | O5 F1 | O5 S-DP | O5 orc | gain |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | f38b_w75_live\20261201T090415Z\data_f1v2 | ses_wbkddlqn3hvtuluwantc4fw5 | F1 | 3 | 1 | 3 | [0,1,2] | [0,1,2] | 1 | 1.000 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |
| 2 | f38b_w75_live\20261201T090913Z\data_f1v2 | ses_jicucrrjslvzbk3znqjjmlny | F1 | 3 | 1 | 2 | [0,2] | [0,2] | 1 | 0.667 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |
| 3 | f38b_w75_live\20261201T091023Z\data_f1v2 | ses_s7oskedah2izzdgcz3cajs4t | F1 | 3 | 1 | 1 | [2] | [0] | 1 | 0.333 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |
| 4 | f38b_w75_live\20261201T091134Z\data_s0 | ses_e4ywwpknio4pl3wyet6ftv4m | F1 | 3 | 1 | 1 | [2] | [0] | 1 | 0.333 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |
| 5 | f38b_w75_live\20261201T091224Z\data_f1v2 | ses_s3o2pde56df7ah5tayztbbho | F1 | 3 | 1 | 1 | [2] | [0] | 1 | 0.333 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |
| 6 | f38b_w75_live\20261201T091631Z\data_f1v2 | ses_zf56v3yv5migygcpgoeaffvt | F1 | 3 | 1 | 1 | [2] | [0] | 1 | 0.333 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |
| 7 | f38b_w75_live\20261201T091758Z\data_f1v2 | ses_ojrdxtnlgxcbsqhfbfccexat | F1 | 3 | 1 | 1 | [2] | [0] | 1 | 0.333 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |
| 8 | f38b_w75_live\20261201T091758Z\data_s0 | ses_ojrdxtnlgxcbsqhfbfccexat | F1 | 3 | 1 | 1 | [2] | [0] | 1 | 0.333 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |
| 9 | f38b_w76_default\20261201T094741Z\data_f1v2 | ses_xr3bptzgwpa5nq64bi4fzurq | F1-v2 | 3 | 1 | 1 | [2] | [0] | 1 | 0.333 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |
| 10 | f38b_w76_default\20261201T094741Z\data_s0 | ses_xr3bptzgwpa5nq64bi4fzurq | F1-v2 | 3 | 1 | 1 | [2] | [0] | 1 | 0.333 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |
| 11 | f38b_w76_default\20261201T095147Z\data_f1v2 | ses_dfwelyg4zl6tsn6of5laif3p | F1-v2 | 3 | 1 | 2 | [1,2] | [0,2] | 1 | 0.667 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |
| 12 | f38b_w76_default\20261201T095147Z\data_s0 | ses_dfwelyg4zl6tsn6of5laif3p | F1-v2 | 3 | 1 | 1 | [2] | [0] | 1 | 0.333 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |
| 13 | f38b_w89_ui\20261202T045240Z\cui_data | ses_fnbwl7zybahsw5ctvfq3na2n | F1-v2 | 1 | 0 | 1 | [0] | [0] | n/a (0 信号) | 1.000 | 0.000 | 0.000 | 0.000 | n/a (S-DP O5=0) |

**逐会话读法**：全部 13 行的三策略 `O5` 均为 `0.000`；`V` 恒为 1（row 13 无信号，`V` 不适用）。原因见 §4.1——`n_writes ≤ 3 ≤ d = 5`。

---

## §4 聚合与 CI

### 4.1 主判据聚合（d=5，α/β 三档）

| 参数档 | F1-v2 O5 (mean/median, 95% boot) | S-DP O5 | oracle O5 | gain |
|---|---|---|---|---|
| α=0.1, β=1.0（主） | 0.000 / 0.000, CI[0,0] | 0.000 / 0.000, CI[0,0] | 0.000 / 0.000, CI[0,0] | **不可定义**（S-DP O5=0） |
| α=1.0, β=1.0（W72-D 默认） | 0.000 / 0.000, CI[0,0] | 0.000 / 0.000, CI[0,0] | 0.000 / 0.000, CI[0,0] | 不可定义 |
| α=1.0, β=0.1 | 0.000 / 0.000, CI[0,0] | 0.000 / 0.000, CI[0,0] | 0.000 / 0.000, CI[0,0] | 不可定义 |

- 参与聚合：`n=13` store（`10` distinct session，`9` 含信号）；去重后 9 个可用样本。
- **`O5` 方差 = 0**：三档 α/β 与 d=5 下全部为 0。CI 的 `[0,0]` 不是"精确"，而是**无信息**（样本内恒等，退化）。

### 4.2 为什么恒 0（数学原因，非器械失效）

W54 inclusive 损失：无检查点时，写位置 `i` 的损失 `L_i = i+1 ≤ n`；有检查点时 `L_i ≤ i+1 ≤ n`。因此 **当 `n ≤ d` 时，任意放置（含 0 检查点）都满足 `L ≤ d`** ⇒ `V = 1` 对所有策略成立。本真实数据 `n_writes ≤ 3 < d = 5` ⇒ **覆盖饱和**：三策略同 `V=1`，又与 oracle 同预算，故 `Δ = β·max(0, C_X − C_g)` 在前沿包含同密度点时恒为 0。红先证（§2.3）已证明器械在 `n=60 > d` 时能给出非零 `O5`（`O5_SDP=0.5`），故恒 0 是**输入退化**而非判据恒真。

### 4.3 d 敏感性（边界证据，**不是** W72-D O5）

| d | F1-v2 O5 mean | S-DP O5 mean | gain（非退化样本） |
|---|---|---|---|
| 5（主） | 0.000 | 0.000 | 不可定义 |
| 3 | 0.000 | 0.000 | 不可定义 |
| **1** | 0.000 | **0.692**（median 1.0，CI[0.46,0.92]） | **100%**（9/9，CI 退化 [100,100]） |

`d=1` 看似"F1-v2 完胜"（100%），但这是**脚本化结构的假象**，不能当结论：本批探针把 S2 信号固定放在写带末尾（虚拟位置 `n`），而 F1-v2 的 turn 检查点恰好落在末尾附近（`L=1` 覆盖），S-DP 均匀从位置 0 起（`L=n>1` 不覆盖）。9/9 完全一致 ⇒ CI 退化，且方向由探针脚本决定，**不外推**。故 `d=1` 不能替代 `d=5` 主判据。

### 4.4 结论（三值）

**`UNDECIDABLE(n=10 distinct sessions / 9 with signals)`**：真实数据在 W72-D 的 `d=5` 口径下**覆盖饱和、O5 恒 0**，无法给出 F1-v2 相对 S-DP 的可辨识增益，更无法复现/否定合成 `+51~62%`。

---

## §5 与合成 `+51~62%` 的对照

| 维度 | 合成（W73/W74，`+51.4%/+62.0%`） | 本件真实数据 |
|---|---|---|
| 位置域 | 微观核步 `L=10^3..10^7`（`n_crash=10^4`；`d=5/19`） | **写事件步** `n ≤ 3` |
| 信号 | 危险率过离散（hot/cold、Fano≈2），海量样本 | 每个 session 仅 **1 个**观测 S2 事件（12 个信号/10 session） |
| 可辨识条件 | `n ≫ d`，S-DP 会在信号间留 >d 的空隙 | `n ≤ d`，任何放置都覆盖全部 ⇒ **V 饱和** |
| S-DP O5 | 0.0191–0.0207（L≥1e4） | **0.000** |
| F1-v2 O5 | 0.0067–0.0135 | **0.000** |
| 增益 | +51.4%/+62.0%（估计器级）；饱和≈60.3% | **不可定义（O5 恒 0）** |
| 判读 | `model-conditional`（非产品） | `UNDECIDABLE` |

**对照结论**：合成 `+51~62%` 是**建模画布上的估计器级**结果；真实会话证据在 `d=5` 下**不含任何可区分 O5 差异的信息**。因此本件**既不确认也不推翻**该估计——`+51~62%` 在真实数据上的可迁移性 = **当前不可判定**。真实数据唯一支持的定性事实是：在这些短探针上，F1-v2 的打点密度可从 0.33 升到 1.0（`step` 模式），但**打点更多不等于 O5 更优**，本数据无法裁决。

---

## §6 边界与所需样本量

1. **样本极小且同质**：`10` 个 distinct session（`13` store），全部为同一脚本化探针（3 写 + 1 bash 失败 + 1 read）；不是自然长程工作负载。信号类型单一（仅 `S2_exit_nonzero`），无 `S3/S4/S5/S6`、无多信号会话。
2. **覆盖饱和是结构性**：`n_writes ≤ 3 < d = 5` ⇒ `V≡1`，`O5≡0`。这不是器械坏，而是输入长度不足以让 `d` 产生意义（红先证 `n=60` 已自证器械可分）。
3. **信号位置映射为近似**：以"写带之后"的虚拟位置 `s=n_writes` 表征 S2；已用 `raw_f1v2.jsonl` 工具顺序（3 write result 先于 bash result）逐会话核过。若未来信号落在写带中间，需改为按 `tool.result` 序号精确定位。
4. **检查点语义压缩**：以 `total_entries−1` 作为放置位置，`supersedes` 链被折叠为最终位置；未建模窗口的"部分覆盖"细化。
5. **前沿包含密度 1.0**：故 `density=1.0` 的策略（如 row 1 的 3 检查点）天然落前沿、`O5=0`；这解释了为何"打更多点"不被罚——在 `n≤d` 下本就无法被罚。
6. **α/β 敏感性无信息**：三档全 0，因 `O5` 本身为 0；敏感性需在非退化输入上才有意义。
7. **d=1 的 100% 不作结论**：见 §4.3，方向由脚本结构决定，CI 退化。
8. **所需样本量（判断，非实测）**：要让 `d=5` 的 O5 可辨识，至少需 `n_writes ≫ d`（每会话应 ≥50 写步、且含 ≥5–10 个 Tier-1 信号使覆盖可 <1）；要得到有意义的增益 CI，粗估需 **≥30 个独立会话**（或一条 `~10^3–10^4` 步的长会话以逼近合成 `N*≈2–3×10^3`）。当前 `n_writes≤3` 距此差约 1–3 个数量级。**在下一次真实长程会话取证前，真实 O5 = `UNDECIDABLE`。**
9. **未宣称闭合 / 未起真实栈**：本件为离线事后统计，`product_conclusion=NOT_RUN`；未 start/stop 共享核 / 桥 / Cherry；未领用 offset；只读证据 + 本支线输出。
10. **形态归类**：`已确认`——数据盘点、O5 复算、饱和恒 0、红先证可分；`未闭合`——真实长程数据上的 O5 点估计与 CI；`当前不可判定`——F1-v2 在真实数据上的 O5 增益、与 `+51~62%` 的可迁移性。

---

## §7 证据清单 / task_id 台账（rules-7-a §四）

| 文件 | 内容 |
|---|---|
| `w94_real_o5.py` | 离线提取 + O5 计算（帧解析 / 信号映射 / 三策略 / 前沿 / 红先证 / deadline + RSS 门） |
| `survey.json` | 13 store 的 root / session / arm / n_writes / signals / checkpoints / 去重 session 列表 |
| `o5_sessions.json` | 逐会话：位置、V、C、三策略 O5（三档 α/β）、d∈{1,3,5} 敏感性、前沿 |
| `aggregate.json` | 主判据聚合（mean/median/CI）+ d_sweep 聚合 |
| `selfcheck.json` | 解析成功数 / torn=0 / 信号与检查点总数 / 时长 |
| `redfirst.json` | n=60 合成可分性证明（`O5_SDP=0.5 > O5_F1=0`） |

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| W94（本会话） | —（直接会话执行，未起 subagent） | `当前不可判定`（未见自身 `task` 工具返回的 `ses_…`；由拉起方主线程捕获回填） | `E15/REAL_O5_W94.md` + 证据目录 | 不宣称闭合 |

> _disclaimer: W94 real-data O5 · offline post-hoc · UNDECIDABLE(n=10 distinct sessions) · NOT product · NOT closure_
