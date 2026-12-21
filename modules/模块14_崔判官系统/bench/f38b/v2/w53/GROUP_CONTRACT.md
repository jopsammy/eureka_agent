# W53 · 扩画布与效应可检测性 — 组级契约（group lead 冻结）

> 角色：W53 中层 / group lead。三叶（叶1 画布放大 / 叶2 估计器轴 / 叶3 规模-代价）共享本契约。
> claim：**model-conditional**（v3 声明式 latent-risk 崩溃模型）；不推真实世界 / 不宣称产品可用 / 不宣称 causal / **不宣称闭合**。三值标注，不伪绿。

## 1. 组级交付物（instrument，group lead 持有）

唯一共享器械 = `bench/f38b/v2/w53/canvas_scale.py`（即本仓 `modules/模块14_崔判官系统/bench/f38b/v2/w53/`）：

- **画布放大**：`make_canvas(n, canvas_seed, templates, bytes_pool)` — 从真实 S3 会话模板独立重采样出**恰好 n 个 step 点**（每会话新 `session_id` → 新 v3 风险 hash；每 step 的 `bytes_logical` 从合并经验分布独立重抽）。不同 `canvas_seed` **不复用同一样本**。
- **价值引擎 / 精确 C 打点**：复用 W50 `SessionValue` / `dp_exact`（未改）。
- **随机权重 null**：`null_distribution(...)` — ≥500 次 i.i.d. 随机权重 DP，Δ=P(place)−P(value_oracle)，报 mean / p95 / p99（冻结 W52 协议）。
- **Δclean**：`delta_clean(...)` = full_oracle(hazard) − value_oracle；`bootstrap_delta_ci(...)` 事件级 bootstrap 95%。
- **红先证**：`permuted_hazard_maps(...)`（会话内置换 hazard）破坏空间对齐 → Δ 必落回 null 带。

**器械自检（已由 group lead 验证）**：真实 n=19 S3 画布 + W51 legacy 种子 → Δclean = **+5.319pp(bytes) / +7.092pp(graded)**（与 W51 逐位一致，ok=True）。

## 2. 组级口径（冻结）

- `n` = 画布写步点数（真实 S3 = 19 点 / 3 会话）。
- 目标格：`tier=high, k=1, d=1`；`rho ∈ {0, 0.5, 1}`；`arm ∈ {bytes, graded}`。
- n 档：`{19, 100, 400, 1600}`；叶3 额外细网格。
- null ≥ 500 次；bootstrap ≥ 500；种子固定且记录。
- **可检测性判据**：`Δclean > null_p95`；MDE(n) = `null_p95(n)`。
- **写死判决规则**（n=1600）：`Δclean ≤ null_p95` ⇒ 噪声（关 q 线）；`Δclean > null_p99 且 ≥ +3pp` ⇒ 真效应；其余 ⇒ 不可判定 + 所需 n。**若效应落在两分支之间（能压过 null 但 < +3pp），必须如实登记为『真但小、越过 null 带、未达 +3pp 实用阈』，不得硬压进任一伪分支。**

## 3. 三叶分工与验收（叶有独立闭合；串行不等于不能外置）

| 叶 | 交付 | 验收 |
|---|---|---|
| 叶1 画布放大 | 用**新鲜独立 canvas 种子**跑 n∈{19,100,400,1600} × rho∈{0,0.5,1} × {bytes,graded}，Δclean + bootstrap + null(≥500) + 可检测性 + MDE 曲线；跑/验死置换红先证（n=1600）；给冻结规则判决 | 器械自检 ok=True；n=1600 detect 与 null 带一致；红先证『置换后效应消失』；种子/命令/RSS/耗时落盘 |
| 叶2 估计器轴 | 放大画布上（n∈{400,1600}, rho=0）: risk_oracle 上界 / 结构(value-blind) / 模拟可观测字段(obs=risk_latent+N(0,sigma)) 的 Δq_dp；区分 (a)噪声 / (b)真但需风险特征 / (c)真且现有轴够 | 每估计器 vs null_p95；给出可观测相关阈 r*；与组级 Δclean 对账 |
| 叶3 规模-代价 | 细 n 网格 null_p95(n) 表 + `null_p95≈a·n^-b` 对数拟合 + 反解最小 n(Δ) + 生成算力/真实采集代价表 | 拟合 R²、a/b、min-n 与叶1 的 n=1600 点对账 |

## 4. 串并行 / 依赖 / 失败回退

- 三叶**并行**（各自独立 canvas 种子 + 独立证据目录 + 独立 note）；共享只读器械 `canvas_scale.py`。
- 叶1 的 n=1600 必须**分批**（单次脚本 ≤300s 代码级 deadline；n=1600 用 2 个 canvas 种子控时长）。
- 叶发现器械 bug → **返回闸门包**（证据+复现+选项），**不得静默改口径**；group lead 裁决后同一 `task_id` 续接。
- 不改 v2/v3 冻结物；新文件只落 `bench/f38b/v2/w53/**`、`evidence/tasks/f38/f38b_w53_*/`、`execution/E7/SCALE_W53.md`。

## 5. 成本 / 窗口

- 单次脚本 ≤300s（代码级 `_Watchdog`）；RSS 记录；种子固定。
- 若 CPU 争用导致超时：减 canvas 种子 / 减 crash 种子 / 拆更细批次，**不得删语义层**。
