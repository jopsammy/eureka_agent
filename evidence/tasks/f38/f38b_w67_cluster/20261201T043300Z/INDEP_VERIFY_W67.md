# INDEP_VERIFY_W67 — 独立核验叶报告

- **角色**：W67 独立核验叶（leaf，独立复算）
- **对象**：中层自算的「真实 Tier-1 信号结块度」与「冷启动密度」决定性数字
- **方法独立声明**：聚类统计**全程自写 SQL + 自写 JSON 解析**直读核库 `opencode-dev.db`（88558 parts），**未 import** 中层脚本 `w67_cluster_analysis.py` / `w67_coldstart_measure.py`，**未 import** `cui.f1.signal_tier` / `cui.f1.dataset` 参与聚类复算。唯一产品 import = 被测物本身（`F1Policy` / `cui.f1.cold_start_prior`）；可选冷启动密度复核单独标注为「复用产品 dataset，非独立性关键」。
- **数据源**：`C:\Users\jopsa\.local\share\opencode\opencode-dev.db`（1,368,997,888 B，只读）
- **判定口径**：三值（已确认 / 未确认 / 当前不可判定）；**不宣称闭合**
- **运行**：`indep_verify_w67.py`，sims=2000，自选 seed=987654321（另有 same-seed=20261201 交叉核对），runtime ≈ 14.2s（代码级时间墙 <280s）
- **产物**：`indep_verify.json`（结构化 subject/indep/diff/agree）+ 本报告

---

## 一、基线计数（应与 W65 一致） — 【已确认】

自写解析结果与中层/W65 参照值**逐项精确相等**（差值全 0）。

| 指标 | 中层对照 | 独立复算 | diff | 判定 |
|---|---|---|---|---|
| S2（exit 非零） | 174 | 174 | 0 | 已确认 |
| S6（public deny） | 35 | 35 | 0 | 已确认 |
| Tier-1 去重会话数 | 131 | 131 | 0 | 已确认 |
| Tier-1 信号总数 | 209 | 209 | 0 | 已确认 |
| distinct 到达数（同会话同 step 折叠） | 196 | 196 | 0 | 已确认 |
| 总 step 数 | 20430 | 20430 | 0 | 已确认 |
| 会话数（有 step 的会话） | 7787 | 7787 | 0 | 已确认 |
| 有事件会话数 | 131 | 131 | 0 | 已确认 |
| 单 step 最大多信号 | 3 | 3 | 0 | 已确认 |
| 多信号 step 数 | 12 | 12 | 0 | 已确认 |

**口径复算备注（发现并校正的细节）**：S2 初版按 `metadata.exit 存在且 != 0` 直接判，误把 `exit=None`（107 条，未回填退出码的 running/completed）计入，得 S2=281；按「exit 为**非 None 数值**且 != 0」校正后 S2=174，与中层/W65 完全一致。⇒ 正确口径是 **`exit is not None and exit != 0`**（`exit` 键存在但值为 None 不算非零退出）。此细节独立跑出来即自洽，反证基线解析正确。

---

## 二、结块统计

### 2.1 信号级（含同 step 多重） — 【已确认】

| 指标 | 中层对照 | 独立复算 | diff / 判定 |
|---|---|---|---|
| 会话级 Fano（population var） | 2.044931 | 2.044931 | 0 → 已确认 |
| 相邻到达 adjacency（gap<=1 占比） | 0.397436 | 0.397436 | 0 → 已确认 |
| burstiness B | 0.069243 | 0.069243 | 0 → 已确认 |
| gap CV | 1.148788 | 1.148788 | 0 → 已确认 |
| contiguity_z | 4.536 | 4.5976 | +0.0616（见下，MC 噪声，判定同向） |
| Fano 单侧 p（Binomial(n_steps,p_hat)×2000） | <.001 | 0.0005 | 已确认（同 <.001） |
| adjacency 单侧 p（每会话 k 事件均匀撒入 n step 不放回×2000） | <.001 | 0.0005 | 已确认 |

### 2.2 distinct 级（同 step 多重折叠） — 【已确认】

| 指标 | 中层对照 | 独立复算 | diff / 判定 |
|---|---|---|---|
| 会话级 Fano | 1.882993 | 1.882993 | 0 → 已确认 |
| adjacency | 0.276923 | 0.276923 | 0 → 已确认 |
| burstiness B | -0.01731 | -0.01731 | 0 → 已确认 |
| gap CV | 0.965968 | 0.965968 | 0 → 已确认 |
| contiguity_z | 1.7791 | 1.8334 | +0.0543（MC 噪声，判定同向） |
| Fano p | <.001 | 0.0005 | 已确认 |
| adjacency p | 0.056472 | 0.059970 | 同属 borderline(0.03–0.10) → 已确认 |
| burst p | 0.196902 | 0.172914 | 同属 null(>0.10) → 已确认 |

### 2.3 top-10% 事件会话事件占比 — 【已确认】

| 指标 | 中层对照 | 独立复算 | diff / 判定 |
|---|---|---|---|
| top-10% event-session 事件占比（topk=ceil 10%×131=13） | 0.215311 | 0.215311 | 0 → 已确认 |

### 关于 contiguity_z 的 ±0.06 差

`contiguity_z = (adj_obs − mean(null))/std(null)`：**分子 adj_obs 精确相等**（0.397436 / 0.276923，差 0），差的只是 2000 次置换的**零分布均值/标准差**（模拟量），随 RNG 流不同自然浮动 ±0.06。我额外做了 **same-seed=20261201 交叉核对**：因我的 RNG 消费顺序与中层 `main()` 不同（我按 signal→distinct 分块，中层全局穿插），同 seed 仍得 4.6131 / 1.8839 —— 说明这是**零分布矩的 Monte Carlo 噪声**，非口径分歧；判定量（p、obs adjacency）全部同向对齐。

---

## 三、冷启动密度 — 【已确认】

| 指标 | 中层对照 | 独立复算 | diff / 判定 |
|---|---|---|---|
| `F1Policy()`（默认 Beta(1,1)）首次 p() | 0.5 | 0.5 | 0 → 已确认 |
| `build_policy(p0=0.0638, N0=20)` 首次 p() | 0.0638 | 0.0638 | 0 → 已确认 |
| `prior_weight(N0=20, n=20)`（50/50 顶点） | 0.5 | 0.5 | 0 → 已确认 |
| （可选）baseline first-10-sessions 密度 | 0.302384 | 0.302384 | 0 → 已确认 |
| （可选）struct first-10-sessions 密度 | 0.130702 | 0.130702 | 0 → 已确认 |

- 空桶 bucket `0|0|0` 无观测 → 返回 global 先验均值：uniform Beta(1,1) → **0.5**；结构化先验 `Beta(p0·N0, (1−p0)·N0)` → **p0=0.0638**。
- `prior_weight(N0,n)=N0/(N0+n)`：n=0→1.0、n=20（N0=20）→**0.5**（50/50 平滑切换）、n=50→0.28571。与中层公式一致。
- 可选 first-10-sessions 密度经复用产品 `signal_tier.build_tiered_dataset`（**非独立性关键**，仅旁证）按会话起始时间排序喂入，baseline≈0.30 vs 结构≈0.13，与中层逐位相等。

---

## 四、R-a 结论是否被独立支持 — 【已确认】

中层结论：**过度分散但非连续结块（overdispersed-scattered / spike-like）→ 结构表 R-a**。

独立复算的支持证据（全部来自自写解析）：

- **过度分散成立（两级）**：signal Fano=2.045、distinct Fano=1.883，均远大于 Bernoulli 零分布（p<.001，两级同向）。
- **非连续结块**：distinct 级 adjacency **仅 borderline**（p≈0.060 > 0.05，落在 0.03–0.10；中层 0.056，同区间），burstiness 为 **null**（B=−0.017，p≈0.17>0.10）。
- **集中度不高**：top-10% 事件会话仅占 **21.5%** 事件（远低于 cluster-D 参照 ~77%，亦 < 0.40 阈值）→ 不是 cluster-D 式热窗结块。
- **信号级 adjacency z 偏高是假象**：signal 级 adjacency z≈4.5–4.6 被「同 step 多重信号（max 3/step，12 个 multi step）」放大；折叠为 distinct 后 z 跌到 ~1.8、p 升到 borderline。这正是中层判定「spike 而非 cluster」的关键区分，独立复算确认。

⇒ **独立复算支持中层的 R-a 判断**：结块是「过度分散的散射尖峰」，不是「连续结块」，不应据此把 q 判成值得在线学习（R-b）。

---

## 五、三值总表与边界

| 核验项 | 三值 |
|---|---|
| 基线计数（S2/S6/会话/事件/distinct/step/session/multi） | **已确认**（10/10 精确相等） |
| 信号级结块（fano/adjacency/burst/cv/p） | **已确认** |
| distinct 级结块（fano/adjacency/burst/cv/p） | **已确认** |
| top-10% 事件集中度 | **已确认** |
| 冷启动 p@0 / 顶点 / 可选密度 | **已确认** |
| R-a（scattered-spike → 结构表）结论 | **已确认**（被独立支持） |

**边界（不宣称闭合）**：

1. contiguity_z 为非确定量（零分布矩），独立种子下 ±0.06 属 Monte Carlo 噪声；判据量（obs adjacency、p 值区间）全部同向对齐，不影响结论。
2. 本核验为 **model-conditional** 的统计复算，只核「中层报出的数字/结论是否被逐步复现」，不对 F1 策略本身做价值裁决。
3. 事件量小（209 events / 131 sessions / 196 distinct），p 值小但效应 CI 宽——与中层 caveat 一致，非本核验新增分歧。
4. 可选的 first-10-sessions 密度复用了产品 `signal_tier.build_tiered_dataset`，属旁证（非独立复算关键项），已如实标注。
5. **未写入**任何产品码 / 接口 / `public/**` / `.eureka/**`；写面仅限本 run 目录三文件。
