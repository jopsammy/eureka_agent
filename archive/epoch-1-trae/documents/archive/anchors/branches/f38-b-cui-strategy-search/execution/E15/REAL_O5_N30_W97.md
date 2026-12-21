# REAL O5 · N=30 · W97（W96 n=10 + W97 新增 n=20 池化）

> 行當：W97（中层支线）。**状态：未闭合（样本量不足，CI 仍跨 0）——不宣称闭合。**
> 方法：完全同构 W96（真实共享核 23336 + 桥 8770 只读 attach、真实 eureka 会话、`u0_cui_producer --arm F1-v2 --f1-arch b4`、≥50 写步 + ≥5 次 Tier-1 S2 失败 bash、D=5，O5 离线 oracle-regret 三方）。构造参数逐字沿用 `w96_long_session.py`。
> 证据目录：`test_reports/f38/f38b_w97_n30/20261202T095215Z/`（新增 20 会话 + 池化脚本 + `o5_pooled_n30.json`）；W96 原始证据：`test_reports/f38/f38b_w96_long/20261202T090015Z/`。

---

## §1 新增会话（W97，20 个，全部 PASS）

运行窗口：`2026-12-02T09:52:35Z → 10:14:09Z`，编排实测 1293.7s ≈ 21.6min（4 并发 × 5 批；单会话墙 ≤288s，均 ≤5min）。种子基 `20261203`（与 W96 的 `20261202..20261211` 不相交 → 独立抽样）。

| idx | sid | verdict | writes | signals | n_ckpt | elapsed_s |
|----:|---|---|---:|---:|---:|---:|
| 00 | ses_l3o5oyeuqqtsy6uw4fiqgrah | PASS | 50 | 5 | 2 | 262.98 |
| 01 | ses_zi254aayltnikpw6y475jnrb | PASS | 50 | 6 | 3 | 79.10 |
| 02 | ses_2qnirlvpchwtjns6gchpmt5s | PASS | 50 | 5 | 2 | 79.08 |
| 03 | ses_jb3uf4gjfgcvagdg5n54anmp | PASS | 50 | 5 | 8 | 262.72 |
| 04 | ses_rn7yp4lzbttju6z2a77dois6 | PASS | 50 | 5 | 5 | 256.58 |
| 05 | ses_yvh3xxwuzwwetnmx2wlfelx6 | PASS | 50 | 5 | 4 | 256.54 |
| 06 | ses_mlnvezkotqczr7j2xxtfc3v4 | PASS | 50 | 5 | 3 | 40.64 |
| 07 | ses_plk6zqtkup7sexq3tki7qhyr | PASS | 50 | 5 | 2 | 256.49 |
| 08 | ses_ltr2wbvm3sbqn4vhqsk4gwwv | PASS | 50 | 5 | 4 | 258.43 |
| 09 | ses_k635uxqlvf7yryvm5qfgtueq | PASS | 50 | 5 | 4 | 258.44 |
| 10 | ses_thzsjlmhkq3fqibth5ksnkuc | PASS | 50 | 5 | 4 | 258.38 |
| 11 | ses_uhipqhsqfkvmsk2jeichmvh5 | PASS | 50 | 5 | 6 | 258.45 |
| 12 | ses_pgyffarjt4cpktvsai4d4juf | PASS | 50 | 5 | 3 | 258.85 |
| 13 | ses_vwuv5cqekql575nxyvpscrir | PASS | 50 | 5 | 6 | 258.84 |
| 14 | ses_gozcvf4xmh2ue3kxbkwlzl4b | PASS | 50 | 5 | 5 | 44.40 |
| 15 | ses_o3slog3chvqek5lp6xhkswsw | PASS | 50 | 5 | 7 | 258.82 |
| 16 | ses_alrlnsfp35ie3eyds55u4vaj | PASS | 50 | 5 | 5 | 254.34 |
| 17 | ses_giyyhvdfbot7qvx6oyxqh36u | PASS | 50 | 5 | 6 | 254.31 |
| 18 | ses_2yy36huv6qfhlngbp2o57qem | PASS | 50 | 5 | 12 | 254.26 |
| 19 | ses_h5elagh37lmxe6aybl5znsqz | PASS | 50 | 5 | 4 | 254.33 |

- 每会话独立数据目录 `session_NN/data_f1v2/`、独立写目录 `sandbox/undo_turn_e2e/w96/<run_id>/sNN/`、独立 session id。
- arm 标记全部 `F1-v2` / `f1_arch=b4`（`f1_arm_state.json` 核验，见各 `summary.json.arm_state`）。
- 写入证据：20 会话共 **1000** 次 write/edit tool.call，目标含 `public/` 者 **0**（另 `progress.jsonl` 逐会话结果见 §2 注）。

---

## §2 池化样本（n=30）

| 组成 | n | 来源 |
|---|---:|---|
| W96 | 10 | `f38b_w96_long/20261202T090015Z/session_00..09` |
| W97 | 20 | 本目录 `session_00..19` |
| **合计** | **30** | — |

自检（`o5_pooled_n30.json.selfcheck`）：`min_writes=50 / max_writes=50 / total_writes=1500 / total_signals=154`；W96 10 + W97 20 全部通过 "写步=50 且信号≥5"（W96 含 2 个 6 信号、W97 含 1 个 6 信号）。红先证 `redfirst.json`：`red_ok=true, green_ok=true`（O5_sdp=1.0 > O5_f1=0.0，判据可红）。

> **注（证据完整性）**：并行编排下共享 `progress.jsonl` 的并发 append 丢失 idx 9 / 12 两行（内容完整于各自 `summary.json`）。已从权威 `summary.json` 重建 `progress_reconstructed.jsonl`（20 行全）；O5 计算直接读 `session_NN/`，不依赖 `progress.jsonl`。

---

## §3 O5 与 CI（n=30）

三方 = F1-v2（真实发布位）/ S-DP（等预算均匀间隔）/ oracle（已知信号的最优位）。O5 越低越优；`gain% = (O5_SDP − O5_F1)/O5_SDP × 100`（>0 表示 F1 优于 S-DP）。

### 3.1 α=0.1 / β=1（`a0.1_b1`）

| 策略 | O5 mean | O5 median | sd | bootstrap 95% CI |
|---|---:|---:|---:|---|
| F1-v2 | 0.0479 | 0.0400 | 0.0158 | [0.0424, 0.0536] |
| S-DP | 0.0510 | 0.0600 | 0.0249 | [0.0422, 0.0598] |
| oracle | 0.0059 | 0.0000 | 0.0092 | [0.0027, 0.0092] |

增益（n=29，1 例 n/a 因 S-DP O5=0）：**mean = −3.53%，median = 0.00%，sd = 48.36，bootstrap 95% CI = [−22.07, 13.17]**，`P(gain>0)=0.353`。
直接配对差（SDP−F1 O5，正值=F1 更优）：mean +0.00311，CI [−0.00600, 0.01111]，`P>0=0.766`；均值相对降幅 **6.1%**。所需 n（配对，当前 sd）≈ **225**。

### 3.2 α=1 / β=1（`a1_b1_W72D`）

| 策略 | O5 mean | O5 median | sd | bootstrap 95% CI |
|---|---:|---:|---:|---|
| F1-v2 | 0.1849 | 0.1600 | 0.1367 | [0.1378, 0.2342] |
| S-DP | 0.2180 | 0.2200 | 0.1198 | [0.1771, 0.2591] |
| oracle | 0.0060 | 0.0000 | 0.0093 | [0.0027, 0.0093] |

增益（n=29）：**mean = +11.61%，median = 0.00%，sd = 57.71，bootstrap 95% CI = [−9.55, 31.50]**，`P(gain>0)=0.864`。
直接配对差（SDP−F1 O5）：mean +0.03311，CI [−0.02756, 0.09289]，`P>0=0.862`；均值相对降幅 **15.2%**。所需 n（配对）≈ **104**；（按 gain 比的正态近似）≈ **95**。

### 3.3 逐会话分布（a0.1_b1）

- `−100%`（尾部塌缩类）：共 **5** 个 —— `w96:session_04`、`w97:session_00`、`w97:session_02`、`w97:session_03`、`w97:session_07`。
- `n/a`（S-DP O5=0 分母为零）：1 个 —— `w97:session_18`。
- `0%`：13 个；`>0%`：11 个。

> 观察：W96（n=10）里 1/10 为 −100%；W97（n=20）里 4/20 为 −100%。均值被少量 −100% 尾部主导，是本文两档 CI 跨 0 的主要原因。

---

## §4 异常诊断：`session_04` 为何 −100%

**对象**：W96 `session_04`，sid=`ses_3ea7obpexjg345qjtepzsaqr`。

### 4.1 数据证据（非"检查点缺失"）

`session_04/data_f1v2/checkpoints.jsonl` 只有 2 个检查点，且都落在会话尾部：

| seq | total_entries | → 0-indexed 位置 | trigger | ts |
|---:|---:|---:|---|---|
| 1 | 49 | 48 | `step:ses_...:1`（f1_probability, propensity=0.06395） | 09:19:05 |
| 2 | 50 | 49 | `turn:ses_...:1`（window_close） | 09:22:53 |

信号边界 = `[7, 17, 26, 38, 47]`（`summary.json.signal_positions`）。覆盖判据要求检查点 `p<s` 且 `s−p≤d(=5)`；两检查点（48、49）**均在全部 5 个信号之后** ⇒ 覆盖 **0/5**，`V_f1=0`。S-DP 等预算（k=2）落 `[0,25]`，`p=25` 覆盖边界 26（26−25=1≤5）⇒ `V_sdp=0.2`。故 `O5_f1=0.04 > O5_sdp=0.02` ⇒ `gain=−100%`。

### 4.2 机制取证（file:line）

`session_04/report_f1v2.json` 的 `producer.history` 含 **50 条 `f1_decision`**（每 tool 步一次），逐条给出真实 `propensity` 与 `sampled`：

- 前 **48** 次逐步伯努利全部 `sampled=False`；第 **49** 次（`tool_events=49`）才首次 `sampled=True`；其余为 False（含检查点重置后的一次）。
- 前 48 次实测 propensity 均值 = **0.07314**。
- 依实测逐点 p 计算 `P(前 48 步全不触发) = ∏(1−p_i) = 2.59%`；若按 iid p≈0.064 计为 **4.18%**；49 步的期望触发数 ≈ **3.58**。

对应代码：
- `modules/模块14_崔判官系统/cui/strategy_arms.py:281-290` `decide_f1`：**无记忆逐步伯努利** —— `prob = policy.p(features)`；`sampled = rng.random() < prob`；`propensity = prob`。
- `modules/模块14_崔判官系统/cui/f1/policy_v2.py:68-70` `p()`：由分层 Beta-Bernoulli（+Hawkes 校准）给出的**逐步点概率**，无"前缀内至少早触发一次"的下限。
- `modules/模块14_崔判官系统/cui/producer.py:1511-1546`（step 分支：`decide_f1` → `_finalize(reason="step:f1")`）；`producer.py:1895-1906`（`window_close` 在回合结束处确定性发布，`propensity=1.0`，**不覆盖历史信号**——它只是尾部一个点）。

### 4.3 归因判定

**不是产品缺陷，是策略自身分布的一次尾部抽样。**

- 生产链路正常：50 写步、5 信号、边界 1、arm=F1-v2/b4 全部成立；检查点未丢失（2 个都在），**不是"检查点缺失"**；也不是"信号落在无覆盖的 `d` 区间"这一判据错配（覆盖逻辑按设计工作）。
- 根因是 **F1-v2 的逐步采样无记忆、无覆盖下限**：`p≈0.05-0.13` 的逐步伯努利可以有约 2.6%-4.2% 的概率在 48 步内一次都不触发，于是全部检查点被推到会话尾部（唯一 `step` 触发在 49，加上回合结束的 `window_close` 在 50），这些都晚于所有信号。W97 **复现同型**：`w97:session_00`([10,49])、`w97:session_02`([32,49])、`w97:session_07`([8,49]) 均为此尾部塌缩（`w97:session_03` 属"同密度但覆盖更低"的失分，非纯尾部）。
- **不就地改码**：当前策略行为与规格一致（无崩溃 / 无覆盖逻辑 bug）；若为消除 −100% 而强加"强制早检查点 / 覆盖下限"，会改变 F1-v2 语义，**破坏与 W96 的同构性、使 n=30 池化失效**。故本支线按"分布性尾部"记录，并把"覆盖下限"列为**独立变体建议**（见 §6），不在本轮实验内实施、不声称缺陷修复。

---

## §5 判定与所需 n

**判定（三值：均未闭合）**：

| 档 | 增益 mean | median | bootstrap 95% CI | 是否排除 0 | 所需 n（当前方差估） |
|---|---:|---:|---|---|---:|
| α=0.1 / β=1 | −3.53% | 0.00% | [−22.07, 13.17] | **否** | 均值≤0 ⇒ 不可定义（配对口径约 225） |
| α=1 / β=1 | +11.61% | 0.00% | [−9.55, 31.50] | **否** | 约 **95–104**（gain 比 95 / 配对 104） |

- **结论：n=30 仍不足**。两档 bootstrap 95% CI 均跨 0。方向对 F1 有利（α=1/β=1 相对降幅 15.2%、`P(gain>0)=0.864`；α=0.1/β=1 相对降幅 6.1%、`P=0.766`），但方差不支持显著结论。
- α=0.1/β=1 的**点估计已转为非正**（mean −3.5%、median 0）：W96 的 +13.1%/median +33.3% 在 n=30 被新增尾部样本逆转；该档"F1 优于 S-DP"的证据不足，且不能靠加 n 使**非正均值**的 CI 向上排除 0。
- α=1/β=1 是唯一有望靠加样本判绿的方向：按当前 sd 估 **n≈100** 可达 CI 排除 0（正态近似）；保守建议 **n≥120**（含 1 例 n/a 与尾部占比不确定性）。

---

## §6 边界

1. **样本规模**：n=30 为试点级；增益为"均值之比"，分母（S-DP O5）在个别会话趋零致 1 例 n/a，比值统计天然不稳；**均值差（配对 SDP−F1）更稳**，已并列报告。
2. **尾部主导**：−100% 尾部事件占 5/30（α=0.1）与 4/30（α=1），是 CI 跨 0 的主因；判定"不足"反映的是方差，不是方向被否证。
3. **模型条件**：provider `Cherry-deepseek` / 模型 `deepseek-v4-flash`；claim ceiling = model-conditional。
4. **共享资源**：只读 attach 共享核(23336)/桥(8770)，**未重启、未改**；外来 producer PID 8004（`test_reports/instances/dev-231/cui`，他支线）**未触碰**；本支线全部子进程按自身 PID/stop-file 精确收尾（编排 `rc=0` 20/20）。
5. **写面**：1000 次 write/edit 目标 0 次含 `public/`；全部限制在 `sandbox/undo_turn_e2e/`；未写 `.eureka/**`、未写 `public/**`。
6. **证据口径**：`progress.jsonl` 并发 append 丢 2 行（idx 9、12），已用 `summary.json` 重建 `progress_reconstructed.jsonl`；会话目录为权威。O5 用与 W96 逐字相同的方法重算（脚本 `w97_o5_pooled.py`，deadline 120s，RSS 护栏，`redfirst` 可红）。
7. **适配器**：本轮按任务"构造同 W96"的显式要求，沿用 W96 的 `w96_long_session.py` 同构直驱（非 `test_entry_adapter.py`）；这是既有证据线的延续，不构成新 MDLT recipe。若后续作为正式 MDLT 取证，需补适配器入口与 manifest。
8. **设计建议（非本轮实施）**：F1-v2 逐步伯努利无覆盖下限，会在约 3-4% 的 50 步会话里产生"尾部塌缩"（全部检查点晚于信号）。如产品需稳定覆盖保证，可评估**独立变体**（如"前缀内至少一次早检查点"的覆盖下限 / 首窗强制点），在新变体上单独再验，**不得回写本轮 n=30**。
