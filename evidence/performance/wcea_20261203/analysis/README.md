# WCEA 统计分析（叶 C）

单文件分析脚本 `analyze.py`：读取主跑结果，产出主/次终点数值、表与图。盲法、聚类、配对检验与红先证均按
`PREREG.md §8` 与 `SCHEMA.md §2/§4` 实现。

## 运行

```bash
# 1) 红先证（无需真实数据；写 redfirst/selftest_result.json + _selftest_fixture/）
python analyze.py --selftest

# 2) 真实数据分析（默认路径指向 ../runs/main/raw.jsonl 与 ../runs/main/blind_map.json）
python analyze.py --raw ../runs/main/raw.jsonl \
                  --blind-map ../runs/main/blind_map.json \
                  --blocked ../runs/blocked.jsonl \
                  --out-dir .

# 3) 需要时额外生成 report.md（自动草稿；默认不覆盖手写草稿）
python analyze.py ... --emit-report-md

# 可选：加大/减小重采样
python analyze.py ... --n-boot 10000 --n-perm 10000 --seed 20261203
```

- 缺 `runs/main/raw.jsonl`：脚本**报清晰错误并以 exit 2 退出**，不静默产出空值。
- 单次命令资源占用低（纯 Python + numpy/scipy/statsmodels，无重进程、无 API 调用）；10000 次 bootstrap/置换已向量化。

## 输入

| 文件 | 契约 | 用途 |
|---|---|---|
| `runs/main/raw.jsonl` | SCHEMA §2 | 每行一个 run（`call_records`、`outcome_codes`、`oracle_ok`、`retry_count`…） |
| `runs/main/blind_map.json` | SCHEMA §0 | `{run_id: {arm, instance_id, arm_order}}`，**臂标签唯一来源** |
| `runs/blocked.jsonl`（可选） | SCHEMA §2 | BLOCKED 记录；`blocked_reason` 非空的 raw 行亦自动剔除 |

## 盲法实现

1. 先按 `run_id` 用 run 内结果字段计算 outcome（`call_records[].hard_fail/soft_fail/codes`、
   `outcome_codes`、`oracle_ok`、`retry_count`），**完全不读取 arm**。
2. 再 join `blind_map.json` 取臂标签。
3. raw 内 `arm` 字段被忽略；若与 blind_map 不一致，计入 `integrity.arm_field_mismatch` 并告警。

## 输出

| 文件 | 内容 |
|---|---|
| `results.json` | 全部数值（机器可读）：main / secondary / retry / composition / family / mdes_power / blocked / integrity / warnings |
| `report_tables.md` | 主结果表 / 次终点表 / retry / 失败构成 / family / MDES / BLOCKED |
| `figures/forest_family.png` | family 森林图（matplotlib；不可用则 §5 表替代） |
| `redfirst/selftest_result.json` | 红先证：生成参数 + p 值 + 通过与否 |
| `_selftest_fixture/{eff15,null}/` | 合成 raw/blind/results/tables/figures（不污染 `runs/`） |

## 方法要点（对应 PREREG §8 / SCHEMA §4）

### 主终点 `call_hard_fail`（SCHEMA §4.2）
- 定义域 = 全部非 BLOCKED run 的 `call_records`；`hard_fail = codes ∩ {H1–H4} ≠ ∅`。
- 绝对基线率 A/B、绝对差 `B−A`、RRR；按 `instance_id` 聚类、按 `family` 分层的 bootstrap 10000 次百分位 95% CI。
- 混合效应 logistic `hard_fail ~ arm + (1|instance_id)`：
  - 实现 = `statsmodels.genmod.bayes_mixed_glm.BinomialBayesMixedGLM`（变分贝叶斯，随机截距 = instance）；
  - 报告 `OR`、`p`（后验均值/标准差的正态近似双侧）、边际概率差（Gauss-Hermite 对随机截距积分）；
  - 附 `GEE`（exchangeable，population-averaged）稳健交叉核对；
  - 拟合失败/非有限 → 该子项 `UNDECIDABLE`（不伪造）。
- 置换检验：instance 内交换臂标签，10000 次，双侧。

### 次终点（SCHEMA §4.3）
- `task_any_fail` / `task_success` / `omission_task`：配对 McNemar 精确检验（`scipy.stats.binomtest`），
  报告 discordant `b/c`、风险差 + Wald 95% CI、p。`task_any_fail` 仅计 H/S（O/R 单列）。

### retry_count（SCHEMA §4.4）
- Wilcoxon 符号秩（配对 A/B）；另报“≥1 次重试”任务比例 McNemar。
- 全零差异时如实标注、p=1，不报伪统计量。

### 失败构成 / family（PREREG §8.1）
- 分类别 H1–H4 / S1–S2 / O1–O2 / R1–R2 的次数与率（run-level；call-level 见 results.json）。
- 按 family 分层：风险差 + bootstrap 95% CI + 置换 p，跨 family 做 BH-FDR；森林图（探索）。

### 功效（PREREG §8.3）
- 观测 MDES（80% power, α=0.05 双侧）= `(1.96 + 0.8416) × SE`；
- 后验（条件）功效 = `Φ(|diff|/SE − 1.96) + Φ(−|diff|/SE − 1.96)`。

### BLOCKED（PREREG §8.4）
- 不进主分母；某臂 BLOCKED > 10% → 自动追加**完成者分析**（两臂都完成的 instance）+
  **敏感性分析**（BLOCKED 视为任务失败的最坏情形），并标注完成者口径。

## 字段与 SCHEMA §2/§4 对应

| SCHEMA 字段 | 分析用法 |
|---|---|
| `call_records[].hard_fail` / `codes` | 主终点 call-level；构成表 |
| `call_records[].soft_fail` / `codes` | `task_any_fail`（H/S）；构成表 S1/S2 |
| `outcome_codes` | O1/O2/R1/R2 构成；`omission_task`（O2）回退 |
| `oracle_ok` | `task_success` |
| `retry_count` | Wilcoxon + ≥1 重试 McNemar |
| `blocked_reason` | BLOCKED 归一（不进分母） |
| `instance_id` / `family` | 聚类 / 分层 |
| `blind_map[run_id].arm` | 臂标签（唯一来源） |

## 红先证（--selftest）

合成数据严格按 SCHEMA §2 最小字段生成（`_selftest_fixture/`）：

| 场景 | 生成 | 观测 | p_glmm | p_perm | 判定 |
|---|---|---|---|---|---|
| eff15 | pA=0.40, pB=0.25, 12 族×6 | −16.07 pp | 6.123e-05 | 0.0056 | 检出 ✔ |
| null | pA=pB=0.35, 12 族×6 | +3.38 pp | 0.384 | 0.579 | 未检出 ✔ |

- 固定 seed；连续两次运行 `eff15/results.json` MD5 一致（确定性已实测）。
- 混合效应变分贝叶斯的 ~1e-7 跨进程抖动按 4 位有效数字稳定化（报告精度足够，避免伪差异）。

## 偏离与残余风险

1. **混合效应实现**：用 `BinomialBayesMixedGLM`（变分贝叶斯）而非频率学派 Laplace/LMM；
   `p` 为后验均值/标准差的正态近似，非经典 Wald/似然比 p。已附 GEE 稳健 p/OR 交叉核对。
   若审稿要求严格频率学派 GLMM，可后续补 `glmmTMB`/`lme4` 等价复算（本机无 R）。
2. **风险差 CI**：配对 McNemar 的风险差 95% CI 用 Wald（配对方差）；主终点 CI 用聚类 bootstrap（首选）。
3. **family 层**：样本小、探索性；BH-FDR 仅控制族内多重比较，不作确证结论。
4. **迷你 harness ≠ eureka runtime**：见 `report.md §8`，不可外推到 f38-b。
