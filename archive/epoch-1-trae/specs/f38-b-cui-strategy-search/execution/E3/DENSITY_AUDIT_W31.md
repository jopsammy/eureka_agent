# W31 · 密度审计 + density-response 曲线 + C1/C2/C3（只读离线）

> 快照 sha=7287838395292af6；canvas=real S2 写步(20 窗/94 灾点)
> **判定 = C1**：random 密度(≈2/窗/中位)显著低于 oracle 满密度(≈4.70/窗)；coverage 随密度上升(升幅 0.277)，oracle>random 失败主要由密度差解释 ⇒ 判据本身不适用(C1 密度混淆)。

## A · 密度审计（每窗 checkpoint 中位/均值）

| 臂 | 中位 | 均值 | min/max | n窗 | 规则(file:line) |
|---|---|---|---|---|---|
| oracle | 6.0 | 4.7 | 1/12 | 20 | consistency.py:3022 oracle_safe=set(canvas) 全写步 |
| random | 2.0 | 1.9 | 1/2 | 20 | consistency.py:3015-3021 samp=2/window seed=7 |
| S0 | 1.0 | 1.0 | 1/1 | 20 | window_close 1/窗 |
| S2k1 | 6 | 6.261 | 1/18 | 23 | S2 dense counted∧verified |
| S2k3 | 2.0 | 2.312 | 2/4 | 32 | S2@k3 sparse counted∧verified |
| S3 | 3 | 3.0 | 1/8 | 41 | S3 sparse counted∧verified |

- **random vs oracle 密度比 = 2.474 倍**（均值）/ 3.0 倍（中位）
- random 均值=1.9/窗；oracle 均值=4.7/窗 ⇒ **random 仅 ~40% oracle 密度**

## B · density-response（random 各密度档 coverage@d1，seed7）

| k/窗 | 密度比vs oracle | d1 点/Wilson | k/n |
|---|---|---|---|
| 1 | 0.213 | 0.5532/0.4526 | 52/94 |
| 2 | 0.426 | 0.734/0.6368 | 69/94 |
| 3 | 0.638 | 0.7553/0.6595 | 71/94 |
| 4 | 0.851 | 0.8191/0.7293 | 77/94 |
| 6 | 1.277 | 0.8085/0.7175 | 76/94 |
| 8 | 1.702 | 0.8298/0.7413 | 78/94 |
| 10 | 2.128 | 0.8298/0.7413 | 78/94 |
| 12 | 2.553 | 0.8298/0.7413 | 78/94 |

- oracle(满密度 d1)=0.8298；S0(最小 d1)=0.1064；random@2/窗 d1=0.734
- **单调上升：False**
- **达 oracle 90% 需：{'k': 3, 'point': 0.7553, 'ratio_vs_oracle': 0.638}**
- **达 oracle 95% 需：{'k': 4, 'point': 0.8191, 'ratio_vs_oracle': 0.851}**

## C · 判定依据

- oracle−S0 = 0.7234；coverage 密度敏感=True（升幅 0.2766）
- **C1**：random 密度(≈2/窗/中位)显著低于 oracle 满密度(≈4.70/窗)；coverage 随密度上升(升幅 0.277)，oracle>random 失败主要由密度差解释 ⇒ 判据本身不适用(C1 密度混淆)。

> 证据：test_reports/f38/f38b_w31_density_20261126T124444Z/w31_density.json

---

## D · 产品级结论（阶段 5/6 策略卡与 Go/No-Go 核心输入；**非 G3 的一部分**）

- **"稀疏不是免费的"**：拿 90% 稠密覆盖需 **~64% 密度**（k=3/窗，d1 .755）；95% 需 **~85% 密度**（k=4/窗，d1 .819）；**21% 密度（k=1）只有 67% 覆盖**（d1 .553 vs oracle .830）。
- ⇒ 产品命题"用更低资源获得几乎等价稠密防灾效果"**未在低密度成立**；低资源防灾需 ~64–85% 密度，不是"廉价稀疏"。
- 该结论作为 **阶段 5/6 策略卡与 Go/No-Go 的核心输入**（**非 G3 判据的一部分**）；引用 note §四十四。
