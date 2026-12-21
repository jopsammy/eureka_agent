# R1-a 报告 · 生成器扩展与可跑性（先做）

> 角色=叶(R1-a)；写面=`r1a/**`；未改任何原件、未起实例/端口/核/桥。三值标注：已证实 / 推断 / 当前不可判定。

## 1. 结论：可复用性（已证实）
**能完全复用，零改原件。** 独立驱动 `driver_gen.py` 以只读方式 import 原件，手法：
- `generator.generate_split(seed, *, tiers=…)` —— `tiers` 是入参 → 用 `tiers=(…,0.70,…)` 加 0.70 档，**文件不动**。
- `N_OBS_CHOICES` / `P_FULL_CAPABILITY` 是模块级全局，`generate_split` 在**调用时**按名读取 → 如需可在**内存** monkeypatch（本例未用即已达标）。
- RNG = `random.Random(seed)`，逐 tier 顺序消耗 → 结果完全可复现（stdlib，无版本耦合）。
- refit 复用 `probe_round3.fit_v3_params`（tiers 由 split 内 `p_true` 唯一值推导）；打分复用 `cui_calibration.estimate_q(v3-eb-posterior)`。**无 BLOCKED。**

## 2. 器械自检（已证实，逐位对齐，阈值 |Δ|<1e-9）
seed=20261119 calibration split，原始 TIERS6 / n=200 / pi0=0.10 / pi1_full=0.80 / pi1_partial=0.55：

| p | mean(q) got | frozen | Δ |
|---|---|---|---|
| 0.01 | 0.12309467263192335 | 同 | 0.0 |
| 0.05 | 0.1542113630954758 | 同 | 0.0 |
| 0.10 | 0.1976057481529603 | 同 | 0.0 |
| 0.20 | 0.25276797342645635 | 同 | 0.0 |
| 0.40 | 0.34018718638434875 | 同 | 0.0 |
| 0.80 | 0.5028130520339809 | 同 | 0.0 |

参考指标 Δ 全为 0.0：ECE10=0.17714279278829723；Brier=0.09001573183428292；pearson=0.6869496607361582。⇒ **器械复现成立**。

## 3. 0.70 档结果（已证实，tiers=7 档自 fit）
| 数据集(seed) | mean(q)@0.70 | bias@0.70 | pearson | ECE10 | Brier |
|---|---|---|---|---|---|
| calib(20261119) refit | 0.500460057116917 | **-0.1995** | 0.69479 | 0.20086 | 0.09836 |
| heldout(20261118) refit | 0.5281409263111992 | **-0.1719** | 0.70242 | 0.19656 | 0.09966 |
| heldout←calib params（次） | 0.5314664161611469 | -0.1685 | 0.70171 | — | — |

7 档全档 mean(q)（calib）：0.01→0.14141, 0.05→0.17926, 0.10→0.22925, 0.20→0.29025, 0.40→0.38294, **0.70→0.50046**, 0.80→0.54380。
**推断**：高 p（0.70）明显低估（bias≈-0.17~-0.20），与 0.80 档此前的系统性压低同源（discrete-support 解码对高段收缩），但「为何」属解释，非本轮直接证据。

## 4. 插入档的 RNG 平移（已证实；是流平移非逻辑改变）
同 seed=20261119，用**固定 baseline-6 params** 打分以隔离数据差异：
- p=0.40：Δ=**0.0**（`block_0.40_rows_identical=true`，0.70 插在 0.40 之后 → 其随机流不变）。
- p=0.80：Δ=**+0.0014276820881188312**（`block_0.80_rows_identical=false`，0.70 插在 0.80 之前 → 0.80 随机流被平移）。
明确：0.80 的微小差异来自**RNG 流平移**，不是解码逻辑改动。

## 5. 红先证（两跑制，均成立）
- RED：`assert abs(mean_q(0.70)-0.70)<1e-12` → **抛 AssertionError**（判据非恒真），traceback → `r1a/RED.log`。
- GREEN：`assert mean_q(0.70)<0.70` → **通过**（mean=0.50046005711691699），→ `r1a/GREEN.log`。
两跑同时成立。`rc` 仅为过程返回码，**结论以上表数值与判据为准**（rc≠结论）。

## 6. 复算命令（python，随机种子已固定记录）
```
python r1a/driver_gen.py selfcheck   # → selfcheck.json（Δ 全 0 则 exit 0）
python r1a/driver_gen.py p070        # → p070.json（7 档 + RNG 平移）
python r1a/driver_gen.py red         # → RED.log（期望 AssertionError）
python r1a/driver_gen.py green       # → GREEN.log（期望 PASS）
```
驱动内建代码级 deadline=110s + 单次全跑 ~1–2s，无无界循环。

## 7. 未闭合 / 边界
- 本轮仅证「可复用 + 0.70 档可跑 + RNG 平移量」，**不**声称校准闭合、不改阈值、不碰 `oracle`/`cui_validation`。
- 当前不可判定项：无（本任务范围内）。
- task_id：**N/A-叶**（叶自身未持有上层返回的 `task_id`）。
