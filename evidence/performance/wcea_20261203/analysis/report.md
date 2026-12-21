# WCEA 统计分析报告（真实主数据 · 叶 C 草稿）

> 状态：**真实主跑数据已分析**。本文件含主/次终点、失败构成、family、样本量与 BLOCKED、外推限制。
> **不写最终决策建议**（由中层收口）；**不宣称人类闭合**。
> 结果源：`analysis/results.json`、`analysis/report_tables.md`、`analysis/figures/forest_family.png`。

---

## 0. 样本量与分析口径（显式）

| 项 | 数值 / 口径 |
|---|---|
| completed run | **316**（`raw.jsonl`，去重后 316；dup=0） |
| completed 分臂 | A_native **157** / B_hint **159** |
| task instance（raw 中出现） | **160** |
| 配对 instance（两臂齐全） | **156**（次终点 McNemar 用此；缺臂 4 例来自 BLOCKED） |
| call-level 调用 | **1043**（A 514 + B 529）；主终点用全部 316 completed 的调用 |
| BLOCKED | **4**（`runs/blocked.jsonl`：2×API400 截断、2×deadline），**不进主分母**，单独报告 |
| family 数 | 16 |
| 盲法 | 先按 `run_id` 算 outcome（不看 arm），再 join `blind_map.json` 取臂标签；raw `arm` 与 blind 不一致=0 |

- **主终点 `call_hard_fail`**：全部 316 completed run 的 1043 次调用；按 instance 聚类、family 分层。
- **配对次终点**：仅用双臂齐全的 **156** 个 instance（配对设计）。
- **BLOCKED**：不进入任何主/次终点分母；某臂 BLOCKED 率 >10% 才触发完成者+敏感性分析（本数据未触发：A 1.88% / B 0.62%）。
- 绝对差一律 = `B_hint − A_native`（**负值 = 提示降低失败率**）；`p>0.05` 一律写“未检出”，不写“无差异”。

---

## 1. 方法摘要（PREREG §8 / SCHEMA §4）

- **主终点**：call-level `call_hard_fail` 率；A/B 绝对率、绝对差、相对风险降低（RRR）；
  按 `instance_id` 聚类 + 按 `family` 分层 bootstrap **10,000** 次百分位 95% CI；
  混合效应 logistic `hard_fail ~ arm + (1|instance_id)`（`statsmodels.BinomialBayesMixedGLM`，变分贝叶斯）
  报 OR/p/边际概率差，附 GEE 稳健交叉核对；置换检验（instance 内交换臂标签，**10,000** 次）。
- **次终点**：`task_any_fail` / `task_success` / `omission_task` 配对 McNemar 精确检验（discordant b/c、风险差 + Wald 95% CI、p）。
- **retry_count**：Wilcoxon 符号秩 + “≥1 次重试”任务比例 McNemar。
- **分类别** H1–H4 / S1–S2 / O1–O2 / R1–R2 构成（run-level 次数/率；call-level 见 results.json）。
- **family**：16 族风险差 + bootstrap 95% CI + 置换 p + BH-FDR（探索）。
- **功效**：观测 MDES（80% power, α=0.05 双侧）与后验（条件）功效。
- **确定性**：bootstrap/置换固定 seed；VB 拟合按 4 位有效数字稳定化，重跑逐字节一致。
- **路径冲突口径**（PREREG §11-8）：bootstrap 与混合效应若冲突，**以聚类 bootstrap 为主**，混合效应为敏感性。

---

## 2. 主结果表：`call_hard_fail`（call-level，316 completed / 1043 calls）

| 指标 | 数值 |
|---|---|
| 绝对基线率 A_native | **23.35%**（120 / 514） |
| 绝对基线率 B_hint | **18.34%**（97 / 529） |
| 绝对差 (B−A) | **−5.01 pp** |
| 相对风险降低 RRR | **21.46%** |
| 聚类 bootstrap 95% CI | **[−7.72, −2.46] pp** |
| bootstrap SD | 0.0134 |
| 置换检验 p | **0.0009** |
| 混合效应 OR（B vs A） | **0.7316** |
| OR 95% CI | **[0.5875, 0.9111]** |
| 混合效应 p（VB 后验 z 近似） | **0.0052** |
| 边际概率差 (B−A) | **−5.10 pp** |
| sigma_u（随机截距 SD） | 0.1536 |
| 观测 MDES（80% power） | **3.76 pp** |
| 后验功效 @ 观测效应 | **0.962** |

> 主终点三路径方向一致（bootstrap CI 不含 0；置换 p<0.001；VB 混合模型 p=0.005）。
> 附 GEE 交叉核对：OR=0.7247、p=0.0948，但**达到迭代上限未收敛**（见 §10），
> 按 PREREG §11-8 以聚类 bootstrap 为主、GEE 不作主判据。

---

## 3. 关键次终点（配对 McNemar 精确检验，156 对）

| 终点 | rate A | rate B | 绝对差 (B−A) | 95% CI (Wald) | discordant b/c | p | 判定 |
|---|---|---|---|---|---|---|---|
| `task_any_fail` | 67.31% | 50.64% | **−16.67 pp** | [−24.17, −9.16] pp | 7 / 33 | **4.23e-05** | 检出 |
| `task_success` | 96.15% | 97.44% | +1.28 pp | [−2.69, +5.25] pp | 6 / 4 | 0.754 | **未检出** |
| `omission_task` | 0.00% | 0.00% | 0.00 pp | [0.00, 0.00] pp | 0 / 0 | 1.000 | 无观测事件（未检出） |

- `task_any_fail` 的 MDES（80% power）= 10.73 pp，后验功效 @ 观测效应 = 0.992。
- `task_success` 基线已很高（≈96–97%），两组差异未检出（CI 跨 0）。
- `omission_task` 两组均 0 事件，不能据此断定“无差异”，只能记“未检出”。

---

## 4. `retry_count`（156 对）

| 指标 | 数值 |
|---|---|
| mean retry A / B | **1.7756 / 1.2692** |
| 平均差 (B−A) | −0.506 |
| Wilcoxon 符号秩 p | **0.00057** |
| “≥1 次重试”率 A / B | **67.31% / 47.44%** |
| ≥1 重试 McNemar b/c | 6 / 37 |
| ≥1 重试 McNemar p | **1.64e-06** |

> 提示组（B）的 retry 次数与“≥1 次重试”比例均更低（检出）。

---

## 5. 失败构成表（run-level 次数 / 率；A=157 runs，B=159 runs）

| code | A 次数 | A 率 | B 次数 | B 率 |
|---|---|---|---|---|
| H1 `command_exit_nonzero` | 101 | 64.33% | 79 | 49.69% |
| H2 `timeout` | 0 | 0.00% | 1 | 0.63% |
| H3 `tool_exception` | 4 | 2.55% | 5 | 3.14% |
| H4 `malformed_call` | 0 | 0.00% | 0 | 0.00% |
| S1 `shell_error_soft` | 10 | 6.37% | 3 | 1.89% |
| S2 `encoding_mojibake` | 10 | 6.37% | 2 | 1.26% |
| O1 `omission_turn` | 0 | 0.00% | 0 | 0.00% |
| O2 `omission_task` | 0 | 0.00% | 0 | 0.00% |
| R1 `retry_after_fail` | 105 | 66.88% | 77 | 48.43% |
| R2 `same_command_retry` | 0 | 0.00% | 1 | 0.63% |

> call-level 构成（次数/率，分母 A 514 / B 529）：H1 A 115(22.37%) / B 91(17.20%)；H2 0 / 1(0.19%)；
> H3 5(0.97%) / 5(0.95%)；S1 10(1.95%) / 3(0.57%)；S2 11(2.14%) / 2(0.38%)；R1 277(53.89%) / 205(38.75%)；
> R2 0 / 1(0.19%)。详见 `results.json composition.<arm>.call_counts/call_rates`。

---

## 6. 按 family 分层（16 族，探索，BH-FDR）

| family | n_inst | calls A/B | rate A | rate B | diff (B−A) | 95% CI | p_perm | p_BH |
|---|---|---|---|---|---|---|---|---|
| copy_rename | 10 | 48/46 | 22.92% | 10.87% | −12.05 pp | [−18.75, −6.18] | 0.0070 | 0.0560 |
| count_keyword | 10 | 43/47 | 37.21% | 19.15% | −18.06 pp | [−32.09, −4.09] | 0.0580 | 0.2459 |
| create_file | 10 | 21/24 | 19.05% | 8.33% | −10.71 pp | [−20.59, −2.08] | 0.0615 | 0.2459 |
| csv_sum | 10 | 40/26 | 22.50% | 3.85% | −18.65 pp | [−26.32, −9.29] | 0.0055 | 0.0560 |
| encoding_roundtrip | 10 | 23/27 | 4.35% | 14.81% | +10.47 pp | [−4.35, +23.53] | 0.2434 | 0.7788 |
| env_userprofile | 10 | 47/45 | 27.66% | 28.89% | +1.23 pp | [−6.78, +10.55] | 0.7856 | 1.0000 |
| json_field | 10 | 13/13 | 7.69% | 0.00% | −7.69 pp | [−15.79, 0.00] | 0.4763 | 0.9213 |
| largest_log | 10 | 29/26 | 34.48% | 30.77% | −3.71 pp | [−12.75, +3.46] | 0.4383 | 0.9213 |
| list_count | 10 | 32/32 | 28.12% | 21.88% | −6.25 pp | [−17.46, +4.78] | 0.3753 | 0.9213 |
| md5 | 10 | 45/48 | 26.67% | 18.75% | −7.92 pp | [−27.21, +7.17] | 0.5182 | 0.9213 |
| path_spaces | 10 | 10/9 | 0.00% | 0.00% | 0.00 pp | [0.00, 0.00] | 1.0000 | 1.0000 |
| read_line | 10 | 22/27 | 27.27% | 25.93% | −1.35 pp | [−12.35, +8.18] | 0.8431 | 1.0000 |
| read_write_version | 10 | 24/22 | 0.00% | 0.00% | 0.00 pp | [0.00, 0.00] | 1.0000 | 1.0000 |
| rename_extension | 10 | 37/38 | 27.03% | 26.32% | −0.71 pp | [−4.76, +4.66] | 1.0000 | 1.0000 |
| run_python | 10 | 48/48 | 20.83% | 18.75% | −2.08 pp | [−7.47, +4.13] | 0.6142 | 0.9827 |
| search_files | 10 | 32/51 | 25.00% | 25.49% | +0.49 pp | [−3.85, +5.44] | 0.8151 | 1.0000 |

- 森林图：`analysis/figures/forest_family.png`。
- **BH-FDR 后无 family 达到 q<0.05**；最小 p_BH≈0.056（copy_rename / csv_sum）。family 层 n=10、探索性，
  不可作确证结论；部分族（encoding_roundtrip）方向为正但 CI 跨 0。

---

## 7. 观测 MDES 与后验功效

| 终点 | SE(diff) | MDES（80% power） | 后验功效 @ 观测效应 |
|---|---|---|---|
| `call_hard_fail`（call-level） | 0.0134 | 3.76 pp | 0.962 |
| `task_any_fail`（配对） | 0.0383 | 10.73 pp | 0.992 |

---

## 8. 缺失与 BLOCKED

- `runs/blocked.jsonl` 共 **4** 条：2×`api_error:http_400`（tool_calls 未闭合截断）、2×`deadline`；**不进主分母**。
- BLOCKED 分臂：A_native 3 / B_hint 1；BLOCKED 率 A 1.88% / B 0.62%；**均 <10%**，故未触发完成者/敏感性重算。
- completed：A 157 / B 159；attempted：A 160 / B 160。
- 因 BLOCKED 缺臂，配对次终点只覆盖 **156** 个双臂齐全 instance；call-level 主终点仍用全部 316 completed 的 1043 次调用。
- integrity：raw_lines=316、unique=316、duplicate=0、arm_field_mismatch=0。

---

## 9. 能不能外推到 eureka（限制说明，固定段落）

1. **mini-harness ≠ eureka runtime**：本实验用 4 工具 + PowerShell 子进程的最小器械，不复现 prokaryon 30s lease、
   治理拒绝（Geass/Homura/GN-004）、cherry UI、桥接重试。结论只对“模型层 + 工具层”的环境提示效应成立，
   **不能外推到 f38-b 的空窗/重试**。
2. **f38-b 另案**：其主因为 prokaryon 30s lease 到期 reclaim 在飞 turn，不是模型不懂 Windows；真实 runtime 需在 lease 修复后另做 MDLT/通道 B 复测。
3. **单模型**：仅 `deepseek-flash`；不外推到其他模型。
4. **温度**：主实验 0.7；T=0 仅（若跑）为确认性复现。
5. **任务套件偏差**：16 族随机化降低但不消除偏差；绝对基线率未必等同真实工作负载。
6. **编码**：harness UTF-8/cp936 双解码会掩盖部分工具层编码失败；S2 单列。
7. **统计**：familly 层 n=10，探索性；主终点以聚类 bootstrap 为主（PREREG §11-8）。统计学显著 ≠ 工程值得，
   最终是否写入系统提示词由中层结合绝对差、CI、token 成本与“过度保守/增加调用数”风险收口。

---

## 10. 偏离 / 脚本问题（不改判据，仅报告）

- **GEE 交叉核对未收敛**：`statsmodels GEE(exchangeable)` 输出 `IterationLimitWarning: Iteration limit reached prior to convergence`，
  其 OR=0.7247、p=0.0948 不可靠；仅作附注，**未参与**主判据。主判据 = 聚类 bootstrap（CI 不含 0）+ 置换 p=0.0009 + VB 混合模型 p=0.0052。
- **混合效应 p 口径**：`BinomialBayesMixedGLM` 为变分贝叶斯，`p` 取后验均值/标准差的正态近似（非经典 Wald/LRT），已在 `results.json` 标注。
- **未发起任何 analyze.py 方法/终点/判据修改**；以上仅如实报告。

---

## 11. 未闭合项（交接）

- [ ] 叶 D 独立复核（`analysis/INDEPENDENT_VERIFY.md`，叶 D 专属）对照主终点与红先证。
- [ ] 中层收口：结合绝对差、CI、成本与风险给出最终建议（本文件不含）。
- [ ] 若需延展：T=0 确认性复现、跨模型复现、真实 runtime（lease 修复后）MDLT 复测。

> 叶 C 不宣称人类闭合；真实身份以拉起方 `task_id` 认定。

---

## 12. 中层收口段（WCEA 实验组；不覆盖叶 C 表）

> 本节由中层（组 lead）追加；上表为叶 C 真实数据结果，未改动。

### 12.1 独立复核（叶 D，`analysis/INDEPENDENT_VERIFY.md`）

- **主终点点估计完全一致**：A 23.35%（120/514）、B 18.34%（97/529）、B−A = −5.01pp。
- 聚类 bootstrap 95% CI：叶 C [−7.72, −2.46] vs 叶 D [−8.07, −2.19] —— 仅端点差异（bootstrap 实现/种子/分层分位点），同号且均排除 0，不影响方向与显著性。
- 置换 p：C 0.0009 / D 0.0008（全实例）、0.0005（配对），在 Monte-Carlo 容差内。
- **次终点逐项一致**：task_any_fail −16.67pp（p=4.23e-5）、task_success +1.28pp（p=0.754）、omission 0、retry mean 1.776/1.269（Wilcoxon p≈0.00057）、≥1 重试 −19.87pp（p=1.64e-6）。
- 样本量/BLOCKED/失败构成逐项一致；叶 D 独立红先证通过（McNemar 15pp p=0.0205、null p=0.815；call 置换 15pp p<0.0001、null p=0.8551）。
- 结论：**独立复核支持主结论**（B_hint 的 call 硬失败率低于 A_native，方向与显著性两路一致）。

### 12.2 决策口径（中层判断）

- **效应量**：call-level 硬失败率绝对降低 **5.01pp**（RRR 21.5%）；task-level any-fail 降低 **16.67pp**；重试次数与“≥1 重试”显著下降；任务成功率无显著变化（+1.28pp，基线 96–97% 近天花板，功效有限）。
- **成本**：提示句约 30 tokens，开销可忽略。
- **风险**：B 组调用数 529 vs A 组 514（+2.9%），未见“过度保守到不调用工具”（两组 omission=0）；但合成任务不覆盖真实长程/治理路径。

### 12.3 一句话决策建议

**是（有条件）**：在 mini-harness / `deepseek-flash` / temperature 0.7 的受控条件下，证据支持把该环境提示写入系统提示词；但**不可外推**到 eureka runtime / f38-b lease 空窗 / 跨模型 / 长程累积效应。若真实 runtime 的工具描述已自带 “Windows PowerShell” 等 OS 信息，提示可能冗余，需另行对照。

### 12.4 不可外推项

1. mini-harness（4 工具 + PowerShell 子进程）≠ eureka runtime；f38-b 的 lease 30s TTL 是另案，本实验不复现也不修复。
2. 单模型（deepseek-flash）、单温度（0.7）；T=0 / 跨模型未测。
3. 任务套件为本组构造的 16 族 160 例，绝对基线率不代表真实工作负载。
4. 统计显著 ≠ 工程必须采纳；真实 runtime 需在 lease 修复后做 MDLT/通道 B 复测。

### 12.5 未闭合项

- 人类签收未发生（主线程验收）。
- 可选：T=0 确认性复现、跨模型复现、真实 runtime（lease 修复后）通道 B 复测。
- 器械：2 例 API400（>4 tool_calls 截断）BLOCKED 已排除主分母，建议后续修 harness 并复跑该 2 例。

> 中层不宣称人类闭合；等待主线程验收。
