# A3 · 密度-覆盖律与放置无关性（W45 审计叶 A3 · 只读复算）

> 范围：仅在 W31 canvas（pooled W15 S2 写步，20 窗 / 10 会话 / 94 灾点）上离线复算；非 G3/阶段门裁决。
> 复算脚本：`a3_analysis.py`；中间结果：`A3_analysis.json`；运行日志：`run_log.txt`。B=2000, Wilson z=1.96。
> 复现校准：oracle_full@d1=0.8298、random2(seed7)@d1=0.734、S0@d1=0.1064 —— 与 `w31_density.json` 逐点一致。

## §A 复算设置
- 覆盖律 = `consistency.py::_w16_ind/_w16_cov`（同会话、counted∧verified、严格早于、`d_w≤d`），脚本忠实复现，未 import 重依赖。
- 放置：`front_k`=每窗最早 k 步（=oracle_k）；`stride_k`=`arm_s2` 的 per-k 分量（每窗第 k,2k,… 步，bytes 触发关闭）；`random_k(seed)`=每窗均匀抽 k（种子 7/1/2 + 1..30 扫描）；`full`=全部步；`back_k`=每窗最晚 k 步；`S0`=窗末。
- **机制引理（实证）**：对任意 safe 集 S、任意 d≥1，`coverage(S)=coverage({每窗被选最小步})`（20 窗 × 全放置 × d1/2/5/10 全部 `equal=True`）。因同窗较早点覆盖其后全部灾点、跨窗覆盖与窗内位置无关。
  ⇒ `oracle_k(front)` 的每窗最小步=窗首=最小值 ⇒ **`oracle_k = oracle_full`（k≥1, 全部 d）**；`oracle_k` 为精确最优（最大窗穷举 front_is_optimal=True，非仅上界）。

## §B d=1 同密度三对照（n=94，Wilson LB）
| k | oracle_full | oracle_k | stride_k | back_k | random(s7) | random(1..30 mean±sd) |
|---|---|---|---|---|---|---|
| 1 | .8298/.741 | .8298 | .8298 | .1064 | .5532/.453 | .4667±.062 (min .309/max .575) |
| 2 | .8298/.741 | .8298 | .6489 | .2766 | .7340/.637 | .6479±.040 |
| 3 | .8298/.741 | .8298 | .5000 | .4043 | .7553/.660 | .7121±.045 |
| 4 | .8298/.741 | .8298 | .3723 | .5319 | .8191/.729 | .7660±.028 |

放置效应量（paired bootstrap 95% CI）：
- `oracle_k − random(s7)`：k1 **+.2766 [.192,.372]**；k2 **+.0957 [.043,.160]**；k3 **+.0745 [.032,.138]**；k4 +.0106 [.000,.032]。
- `stride_k − random(s7)`：k1 +.2766；k2 **−.0851 [−.170,−.011]**；k3 **−.2553 [−.351,−.160]**；k4 **−.4468 [−.553,−.340]**（stride≈random 扫描均值 .6489≈.6479，仅 k1 相位对齐时=oracle）。
- `oracle_full − oracle_k`：**0.0000 [0.000,0.000] 全部 k**。
- 注：W31 采的 seed7 对 random 偏乐观（k2: .734 vs 均值 .648）；按扫描均值 k2 放置缺口≈.182。

## §C d∈{2,5,10}
- `oracle_full`：d2=.8511、d5=d10=.8936（会话窗号非连续，d 增大补上跨 gap 覆盖）。
- `oracle_k(front)` 在 d2/5/10、k=1..4 **恒等于 oracle_full**（`oracle_full−oracle_k=0`）。
- `oracle_k−random(s7)`：d2 k1 .2554 / k2 .0639 / k3 .0745 / k4 .0107；d5=d10 k1 .1808 / k2 .0425 / k3 .0532 / k4 .0106。
- `w31_density.json` 的 `density_response_random` d2/d5/d10 字段**可复现、可用**（seed7 k1..4 逐点一致），但**只含 random**，无 deterministic/oracle-k。
- 结论：**放置无关在所有 d 档均不成立**（低 k 最显著，k≥窗宽时 degenerate 到 random=full=oracle）。

## §D 反例窗口（front − random(seed7)，per-window paired CI）
| session / window | n_steps | steps | front | random | diff | paired 95% CI |
|---|---|---|---|---|---|---|
| ses_rr2fppa… / 5 | 6 | 19–24 | 5/6 | 2/6 | **+.500** | **[.167,.833]** |
| ses_yn2h7cn… / 2 | 6 | 1–6 | 5/6 | 3/6 | +.333 | [.000,.667] |
| ses_bkdktop… / 1 | 6 | 7–12 | 5/6 | 4/6 | +.167 | [.000,.500] |
| ses_rr2fppa… / 1 | 6 | 7–12 | 5/6 | 4/6 | +.167 | [.000,.500] |
| ses_a4fkkvoo… / 5 | 12 | 7–18 | 11/12 | 9/12 | +.167 | [.000,.417] |
- 方向：放置敏感集中在**多步窗**（random 未命中早期步）；**短窗（n=1,2）stride 周期性完全失手**（bkdktop/w3 −1.0、多个 n=2 窗 −0.5）。
- 功效限制：单窗 n=1–12 极小，仅 rr2fppa/w5 单窗 CI 排除 0；**聚合 n=94 的缺口 CI 显著**，单窗仅描述性。

## §E C1 补救判定 + STAGE4 §4 是否落地
- **C1 方向对、结论不足**：C1「密度混淆 ⇒ 判据不适用」应改为**同密度放置对照重做 validity**。复算显示同密度下 `oracle_k−random` 非 0：k2 +.096(s7)/≈+.182(均值)，k1 +.277，k3 +.075（CI 均不含 0）。
- **GROUP_CONTRACT §4.4.5(b) CB-3「同密度 random==oracle, gap=0」不成立**（在 operative density k≈2/win）；仅在 k≥窗宽（random=全部步=oracle）时退化成立。W31 的「random@12=oracle」即该退化点。
- **STAGE4_HANDOFF §4「同密度对照」口径未完整落地到代码/后续波**：
  - 已落：`oracle_arms.py` 的 `random/s3_density_matches_s2`（仅**决策数**同密度，无放置对照）；
  - CB-3/CB-4 把 validity 改为**密度响应/嵌套阶梯**（测密度，不隔离放置）；
  - 未落：**同 k 的放置对照（oracle-k vs random-k）** 无任何实现/波次产物（grep 仅命中口径文字）。
- 建议（交中层/人类裁）：validity 增补 **matched-k placement control**（front/窗口对齐 vs random），再谈 oracle>random 或密度响应。

## §F 不可判定 + 解锁
1. **语料范围**：结论仅限 W31 canvas（20 窗/94 点），非 V9-holdout S2（47 窗）。解锁：在同协议 V9-holdout S2 上复跑本脚本。
2. **理想化放置**：`oracle_k=full` 依赖「每个 canvas 点均可作为 placeable safe point」（oracle 本就 idealized）；真实 S2 以 `has_success_write` 每 k 步打点，未必能在窗首放置。⇒「1 点/窗达满密度覆盖」是**指标+理想画布性质**，非真实可执行策略结论。解锁：真实臂跑窗首对齐放置。
3. **per-window 显著性**：单窗 n 小、单 seed；仅聚合显著。解锁：更多会话/窗、多种子配对。
4. **s2k3_a 窗**：其 canvas 仅含稀疏决策步（窗首非真实首写步）；本审计在该画布口径内自洽，但窗首语义与 s2k1 窗不完全同质。
5. **裁决边界**：CB-3 premise 的正式修订属契约/口径层，由中层/人类裁；本叶只给复算证据，不裁。
