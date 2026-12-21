# W30-B · Validity 精度分析（先算后采）

> 执行叶：f38-b W30-B（叶）。数据源：`test_reports/f38/f38b_w29_g3_20261126T025114Z/w29_g3_strict.json`（oracle/random/S0 逐灾点）+ 复算脚本 `test_reports/f38/f38b_w30_arms_20261126T041148Z/precision.py`（复制 consistency_snapshot.py，只读源）。
> **口径**：paired diff = 逐 holdout 灾点 `o_ind − r_ind`（`CS._w16_ind`，d=1）∈{−1,0,1}；Δ=mean(diff)；须 `Δ − 1.96·σ_d/√n > 0` ⇒ `n > (1.96·σ_d/Δ)²`。**σ_d=总体标准差(ddof0)**。

## 1. 原始（n=42）精度

| 量 | 值 |
|---|---|
| n | 42 |
| a (+1：oracle 命中 & random 未中) | **3** |
| b (−1：oracle 未中 & random 命中) | **0** |
| c0（同命中/同未中） | 39 |
| Δ = mean | **0.071429**（= .6667−.5952） |
| σ_d（ddof0） | **0.257539** |
| paired 95% CI（bootstrap seed=1） | **[0.0, 0.166667]**（下界=0 → 不严格） |
| **所需 n = (1.96·σ_d/Δ)²** | **49.94 → 50** |
| 成本判定 | **50 ≤ 200 ⇒ 不高（可扩样）** |
| n_req>200 的 σ_d 阈值 | 0.515384（实际 0.2575 ≪，故非高成本） |

**公式**：`n_req = (1.96·σ_d/Δ)²`；解 `Δ − 1.96·σ_d/√n > 0`。

## 2. 采后复算（含 W30 2 子 case，n=54）

| 量 | n=42 | n=54（+W30） |
|---|---|---|
| a | 3 | **3** |
| b | 0 | 0 |
| c0 | 39 | 51 |
| Δ | 0.071429 | **0.055556**（稀释） |
| σ_d | 0.257539 | 0.229061 |
| paired 95% CI | [0.0, 0.1667] | **[0.0, 0.12963]**（下界仍 0） |
| **n_req** | **50** | **65.31 → 66** |

## 3. 关键结论（诚实）

1. **盲补使 Δ 稀释**：新增 12 个 holdout 灾点**全部 concordant**（oracle 与 random 同命中/同未中，a,b 不变，仅 c0↑），Δ 从 .0715 → .0556，**n_req 反升 50→66**，CI 下界仍 0。
2. ⇒ **单纯"再采更多窗"不收敛到 strict**；要 CI 下界 >0，必须增加 **discordant 对（oracle 命中而 random 未中，a 增大）**，而非普通窗。
3. **停止盲扩**（本批仅 1 批/2 子 case，未跑第 2–3 批）：继续同法只会继续抬 n_req。
4. **需 group lead 裁决路径**（非本叶可裁）：
   - (i) 明确 validity 判据是否要求 strict CI>0（当前 effect=UNDECIDABLE，oracle .6667 vs random .5952 差距小、discordant 仅 3）；
   - (ii) 若要 strict，需**定向构造 discordant**（更强 oracle 或更强 random 对比），或接受"oracle>S0 strict=True（0.6667 vs 0.0476）"作为有效性证据（S0 基线显著分离）；
   - (iii) 或将 validity 判为结构性 UNDECIDABLE（oracle 与 random 在 d=1 近乎不可分）。

> 本文件只做**精度分析**，不改判据、不宣称九成/causal。所需 n 依 Δ,σ_d 假设；实采后 Δ,σ_d 变化，故 n_req 随之变（已如实列 50→66）。
