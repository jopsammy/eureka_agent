# W53 叶2 — 估计器轴复测（放大画布，rho=0）

> 角色：W53 叶2（估计器轴）。组级契约 = `../GROUP_CONTRACT.md`。
> claim：**model-conditional**（v3 声明式 latent-risk 崩溃模型）；不推真实世界 / product / causal；**不宣称闭合**。
> 召回：G0-zero-mask-meta-discipline-ritual（叶）/ M4-ringofamphoreus（本支线可写；他支线返闸门）/ cross-branch-coordination（共享器械只读，不起实例）。

## 0. 三值状态

- **交接状态：已闭合（本叶范围，model-conditional）/ 全局未闭合**
- 已闭合：n∈{400,1600} × rho=0 的 Δclean、null(500)、risk_oracle / struct_gbm / sim(sigma 0→1.0) 的 Δq_dp、r*(n)、四项独立核对。
- 未闭合（交 group lead / 后续）：见 §6。

## 1. 运行记录

- 命令：
  ```
  python "modules\模块14_崔判官系统\bench\f38b\v2\w53\run_leaf2.py" --ns 400,1600 --canvas-seed 7 --out "modules\模块14_崔判官系统\tests\fixtures\f38b\f38b_w53_leaf2_indep_20261127T103527Z"
  ```
- 画布种子：**canvas_seed = 7**（新鲜，未复用 W52/叶1）；crash seeds=30；null=500；arm=bytes，tier=high，k=1，d=1，rho=0。
- 耗时：**18.195s**（wall_ok=True，deadline 300s）；RSS 峰值：**162.6MB**。
- 证据：`modules\模块14_崔判官系统\tests\fixtures\f38b\f38b_w53_leaf2_indep_20261127T103527Z\{w53_leaf2_results.json,SUMMARY.md}`；独立复算 `./indep_probe.json`。

## 2. 估计器表（Δq_dp，pp；括号内为对 Δclean 的捕获率）

| n | Δclean | null_p95 | null_p99 | risk_oracle | struct_gbm | sim σ=0 | sim σ=0.1 | sim σ=0.3 | sim σ=0.6 | sim σ=1.0 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 400 | +1.167 | 0.434 | 0.734 | +1.167 (100%) | +0.167 | +1.167 (100%) | +0.800 | +0.067 | +0.000 | −1.334 |
| 1600 | +1.668 | 0.276 | 0.409 | +1.668 (100%) | +0.375 | +1.585 (95%) | +1.159 | +0.367 | −0.434 | −0.792 |

sim 列对应的 r_obs_latent：

| n | σ=0 | σ=0.1 | σ=0.3 | σ=0.6 | σ=1.0 |
|---:|---:|---:|---:|---:|---:|
| 400 | 1.000 | 0.890 | 0.516 | 0.269 | 0.193 |
| 1600 | 1.000 | 0.906 | 0.561 | 0.317 | 0.204 |

## 3. 可观测相关阈 r*（仍能压过 null_p95 的最大 σ 对应 r_obs）

- **n=400：r* ≈ 0.890**（σ=0.1 通过 / σ=0.3 失败 → 真阈落在 (0.516, 0.890]）。
- **n=1600：r* ≈ 0.561**（σ=0.3 通过 / σ=0.6 失败 → 真阈落在 (0.317, 0.561]）。
- **随 n 增大 r* 下降**（0.89 → 0.56）：样本越多，越低的可观测相关即可检测出风险分量。σ 网格粗，上述为区间括，非点估。

## 4. 定性（逐 n）

- **n=400：(b) 真但需要风险特征。** Δclean +1.17 > null_p95 0.43（效应非噪声）；risk_oracle 吃满 100%；struct_gbm +0.17 落 null 带（≈无效）；sim 需 r_obs ≳ 0.89（极高可观测性）才压过 null。→ 效应真实、现有 value-blind 结构轴不足，需要风险字段。
- **n=1600：(b) 为主，带弱 (c) 尾巴（未坐实）。** Δclean +1.67 > null_p95 0.28、> null_p99 0.41（真效应）；risk_oracle 吃满；struct_gbm +0.375 仅**勉强越过 p95**（+0.10pp），但 **< p99 0.41 且 ≪ 契约 +3pp 实用阈** → 落 null 带内、非稳健 (c)；sim r* 降至 0.56 即够。**机械分支标签 = c**（run_leaf2 判据 st>p95），但如实定性为 **(b)，(c) 信号弱且未达实用阈**，不硬压进 (c)。

结论对问句「风险分量估计器能否逼近 Δclean？」：**能——只要可观测相关足够**（n=1600 需 r≳0.56、n=400 需 r≳0.89 即捕获 95–100%）。风险信号真实且在原理上可估；**瓶颈是可观测风险字段的缺失**（当前真实 trace 无 tool 类型/重试/错误/时长），与 W52 结论一致（rho=0 时 struct AUC 0.443≈随机）。

## 5. 独立核对（adversarial，四项）

复算见 `./indep_probe.json`（同 canvas_seed=7，独立进程）：

1. **risk_oracle Δq_dp == Δclean**：identity_gap = 0.0（n400/n1600 双双精确） → **过**。
2. **σ=0 必吃 ≥大半 Δclean**：100%(n400) / 95%(n1600) → **过**。σ=1.0 掉回/跌破 null 带：−1.33 / −0.79（< p95）→ **过**。
3. **struct_gbm ≤0 或落 null 带**：n400 +0.17 < p95 0.43（在带内）→ 过；**n1600 +0.375 越 p95 但 < p99 0.41 且 ≪+3pp → 边界（记录，不判硬闸门：仍属 null 带 p99 内，非可用效应）**。
4. **Δclean > null_p95（效应真实）**：n400/n1600 均满足 → 过。
5. 附加：spearman(risk_latent, hazard_risk@rho0)=1.0（σ=0 与 risk_oracle 单调等价；n1600 σ0 仅 95% 因 hazard_risk 在 cap 截断产生并列 → 非 bug）；null_p95 复算逐位一致（确定性）。

## 6. 未闭合 / 接续

- **未闭合**：
  - σ 网格粗，r* 为区间括（建议叶3/group 用更细 σ 或直接对 r_obs 做二分）。
  - n=1600 struct_gbm 越 p95 的弱信号需 group lead 判断：是 MC/弱结构信息，还是结构轴在放大画布上确有微增益（建议换 canvas_seed 复测稳定性）。
  - 本测仅 rho=0、arm=bytes、tier=high、k=d=1；rho>0 / graded 未覆盖（属叶1 范畴）。
  - 「真实可观测字段」仍为模拟替代（obs=risk_latent+N(0,σ)），非真实 trace 字段 → claim 限 model-conditional。
- **接续入口**：group lead 汇总叶1(Δclean 曲线)/叶2(本)/叶3(MDE 曲线) 时消费本 note 的估计器表与 r*(n)。若需加固：同 `run_leaf2.py` 换多个 canvas_seed（如 7,11,13）复测 struct_gbm 与 r* 稳定性。
- **闸门**：无器械 bug；n1600 struct 边界项按以上如实登记，**返 group lead 参考（非阻断闸门）**。

## 7. 回退点

- 证据目录只读可复算；`run_leaf2.py` / `canvas_scale.py` 语义未改（只读输入）。回退 = 依 §1 命令在不同 `--out` 重跑。
