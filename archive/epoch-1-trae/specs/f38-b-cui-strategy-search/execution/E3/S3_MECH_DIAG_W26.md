# f38-b · S3 机制诊断（W26-A · real S3 vs fake v6.7 S3，calibration 集）

> **角色**：W26-A/B 执行叶（叶；不建代表、不主持、不裁定；G0 点名锚定固定叶）。
> **性质**：只诊断，不改代码；在 **SPLIT_V8 calibration 集**（非 holdout）上对比 real S3 与 fake v6.7 S3 的机制。
> **claim 上限**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

## §0 召回记录（逐节点三项点名；未点名=未召回）

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/诊断 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（SPLIT_V8 + real step_trace + fake 机制），无涉争/停手 | 叶 ref：判闭合/接口 | 本文件 |
| N2 收口 | 叶：交回，不自闭合；叶不自裁 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | 本文件 §2–§4 |

## §1 对比口径与数据源

- **calibration 集**：SPLIT_V8（`eeab72d5…0dc431`）calib 41 窗；其中 S3 臂 17 个 window_key，与 real step_trace 可匹配 **7 窗**。
- **real S3 来源**（只读）：`test_reports/f38/f38b_w14_arms_*` / `f38b_w18_arms*` 的 `step_trace.jsonl`（当前协议 W14+W18；`counted∧verified` 计点）。
- **fake v6.7 S3 来源**：`bench/f38b/fixture_v6_4.py:156 arm_checkpoints`（v6.7 经 `fixture_v6_7.py:162` 直接调用）——`fixture_v6_4.py:50 REAL_S3_CP_DIST`、`:163 rng.sample`。

## §2 三项机制对比（带可复算证据）

### 2.1 每窗 `checkpoints_per_window` 完整直方图

| 来源 | cp/window 直方图 | n | mean | 备注 |
|---|---|---|---|---|
| **real S3（calib）** | `{1:1, 2:1, 3:3, 4:2}` | 7 | **2.857** | 偏 3–4，无 5 |
| **fake v6.7 S3**（REAL_S3_CP_DIST） | `{1:3, 2:6, 3:3, 4:3, 5:1}` | 16 | **2.5625** | 偏 2，含 5 |

- 归一化比例：real `{1:.143,2:.143,3:.429,4:.286}`；fake `{1:.188,2:.375,3:.188,4:.188,5:.063}`。
- **打点数**：real mean 2.857 > fake 2.5625（fake 略少，但差距不大；非主导）。

### 2.2 落点规则（是否按写步 / 均匀 / 随 seed）

- **real S3（calib）**：7/7 窗的落点 `landing_seqs` 均为**连续写步块**：
  `[1,2,3] / [1] / [3,4,5] / [6,7,8,9] / [1,2] / [1,2,3] / [4,5,6,7]` —— 全部为**连续整数段**（block），即「采样整块写步、块内每步都打点」。
- **fake v6.7 S3**：`fixture_v6_4.py:163 chosen = sorted(rng.sample(w["seqs"], c))` —— **从窗内写步里均匀随机抽 c 个离散步**（scatter），**不保证连续**。

### 2.3 每窗 `propensity` 分布

- **real S3（calib）**：**分层 propensity**——共 20 点：`0.333×15`（中间步）+ `1.0×5`（窗末/终端决策步）。示例：`[.333,.333,1.0] / [1.0] / [.333,.333,1.0] / [.333,.333,.333,1.0]`。
- **fake v6.7 S3**：**无 propensity 字段**（`arm_checkpoints` 只产 `{sid,wi,seq}`）。

## §3 差异根因判定（三选一，带数字）

> **判定 = 「落点不同」（主因）**；cp/window 分层次之；canvas 不同不成立为主因。

| 候选 | 支持/排除 | 数字证据 |
|---|---|---|
| **打点数少** | 次要（非主） | real mean 2.857 vs fake 2.5625（差 0.295/窗，约 10%）；不致 Δcov≈0.17 |
| **落点不同（主因）** | ✅ 主 | real 7/7 = 连续块；fake = `rng.sample` 均匀散布。约束 `coverage_for` 判「fault 前置同/前窗点」——连续块从低位起布点，比均匀散布更常覆盖 fault 前位置；且 fake 无 propensity（real 用 `.333/1.0` 分层） |
| **canvas 不同** | ✗ 不成立为主 | real S3 窗 cp≥1（非空）；`coverage_for` 只对**非空 fault 窗**计分母（`fixture_v6_4.py:169 faults_from_canvas` 仅 `n_writes≥1`）；fake 用同协议语料参数化 canvas，非「不同源」问题 |

**结论**：fake v6.7 S3 与 real S3 的核心机制差异 = **落点规则（连续块 vs 均匀散布）+ 缺 propensity 分层**，cp/window 分布次之。B 阶段据此**只对齐机制**（cp 分布→calib、落点→连续块、propensity→.333/1.0），**不触碰覆盖率**。

## §4 与 B 的衔接

- 对齐清单（B）：`CALIB_S3_CP_DIST={1:1,2:1,3:3,4:2}`；落点=**连续块**（窗内 `[start, start+c)`）；propensity=`0.333`（非终端）/`1.0`（会话终端步）。
- **coverage 仍须涌现**（不对 holdout 拟合、不以覆盖率为目标）；若机制对齐后仍不达 CB-1（δ_abs=0.10）⇒ 如实 FAIL，停止迭代。
