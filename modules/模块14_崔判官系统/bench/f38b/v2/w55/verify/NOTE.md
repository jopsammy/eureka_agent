# W55 验证叶 — 独立复算 NOTE（model-conditional；不宣称闭合）

> 角色：W55 组级下的独立验证叶。不复用叶 runner，自写 loss / 保护 / Wilson / DP / 判据；仅 canvas/crash 生成复用 w54（经 w55.common）。

## 1. 工程过程（做了什么、顺序）

- 读 GROUP_CONTRACT / params / common / strategies / w54.instrument（只读）。
- 自写 inclusive loss、hit 计数、Wilson、stride/Bernoulli/threshold 放置、加权覆盖 DP（并用小 n 暴力枚举做红/绿）。
- 逐项复算：等间距闭合式 + 真实 crash uniform_even；jitter 闭合式；DP 正确性；最小密度最小性；q 价值（oracle/spacing/x_hazard/jitter）；独立红先证。
- 全程记 elapsed/RSS；代码级 watchdog ≤300s。

## 2. 交接状态（三值）

- 状态：**completed**（wall_ok=True，elapsed=8.39s，RSS=49.5MB）。
- 未改 params/common/strategies/w54/v2/v3；未改叶文件；未起实例；未触碰他支线。

## 3. 最终结果（一致 / 分歧逐项）

### Item 1 — 等间距闭合式 + 真实 crash uniform_even Wilson
- d=1 s=2: recomputed pt=1.00000 lb=0.99992 vs leaf1 pt=1.00000 lb=0.99991 -> agree
- d=1 s=3: recomputed pt=0.67136 lb=0.66702 vs leaf1 pt=0.67136 lb=0.66702 -> agree
- d=3 s=4: recomputed pt=1.00000 lb=0.99992 vs leaf1 pt=1.00000 lb=0.99991 -> agree
- d=3 s=5: recomputed pt=0.80311 lb=0.79942 vs leaf1 pt=0.80311 lb=0.79942 -> agree
- d=10 s=11: recomputed pt=1.00000 lb=0.99992 vs leaf1 pt=1.00000 lb=0.99991 -> agree
- d=10 s=12: recomputed pt=0.92192 lb=0.91941 vs leaf1 pt=0.92192 lb=0.91941 -> agree
  - closed-form: s=d+1 恒=1.0；s=d+2 有限-n 分数略高于 (d+1)/(d+2)（尾步效应），在 (d+2) 的倍数长度上精确等于闭式。
### Item 2 — jitter 闭合式 + 方向
- 直接 Bernoulli 采样与 1-(1-p)^{d+1} 一致（|Δ|<0.01）：True；叶1 jitter 最小密度远高于结构线：True。
### Item 3 — DP 正确性
- 正确 DP == 暴力枚举：72/72（green=True）；错误 DP 断言等于暴力 -> raised=True
- n=128 (medium,d=1,k=61),(medium,d=3,k=30)：自写 DP 与 w54 oracle/spacing 的加权覆盖值一致（见 result.json item3.n128）。
### Item 4 — 最小密度最小性
- uniform_even d=1 a=0.10：叶报 stride=2 dens=0.5000，自算 lb*=0.9999≥1-α、低一档 lb=0.6670<1-α -> 最小性成立=True
- uniform_even d=3 a=0.05：叶报 stride=4 dens=0.2500，自算 lb*=0.9999≥1-α、低一档 lb=0.7994<1-α -> 最小性成立=True
- oracle d=1 a=0.10：叶报 k=56 dens=0.4375，自算 lb*=0.9115、低一档 lb=0.8983 -> 最小性成立=True
- oracle d=3 a=0.05：叶报 k=30 dens=0.2344，自算 lb*=0.9716、低一档 lb=0.9476 -> 最小性成立=True
### Item 4 — **分歧 / 叶1 缺陷**
- spacing_blind d=1 a=0.10: leaf1 reports k=56 dens=0.4375 lb=0.9115, but TRUE q-blind DP at k=56 gives lb=0.8732 (fails); true minimal k=58 dens=0.453125. NOTE leaf1 oracle_min_k=56 == spacing_min_k=56 -> leaf1 spacing_blind column is oracle-contaminated.
  - 结论：叶1 `spacing_blind` 列与 `oracle` 列数值完全相同，根因是 `run_leaf1._curve_dp` 的 `dp_cache` 仅按 `k` 缓存，oracle 先跑后 spacing_blind 命中同一缓存 -> spacing_blind 实为 oracle。真 q-blind DP 在 (d=1,a=0.10) 需 k=58（density 0.4531）而非 56。**叶2 使用独立 spacing_cache，未受污染**。
### Item 5 — q 价值
- d=1 ρ=0.4750：oracle−spacing=+1.41pp（<5pp）; x_hazard−spacing=-13.89pp（负）; jitter−spacing=-23.47pp -> 与叶2方向一致
- d=3 ρ=0.2375：oracle−spacing=+1.33pp（<5pp）; x_hazard−spacing=-11.35pp（负）; jitter−spacing=-29.39pp -> 与叶2方向一致
  - 自写 DP 完全复现叶2 oracle/spacing 命中（d=1: 44122 vs 43482；d=3: 44084 vs 43482），oracle−spacing≈+1.4pp / +1.3pp。
### Item 6 — 红先证
- RED1 raised=True；RED2 raised=True；GREEN passed=True

## 4. 未闭合项 / 判断依据

- claim = model-conditional（v3 rho=0.5）；不推真实世界、不声称 causal、不宣称闭合。
- 叶1 spacing_blind 列不可信（oracle 缓存污染）——见 Item 4 分歧；叶2 的 q 结论使用独立 spacing_cache，本叶已独立复现其方向与量级。
- 有限 n=128 的等间距 s=d+2 保护分数与 (d+1)/(d+2) 有尾步偏差（<0.01），已在(d+2) 倍数长度上验证闭式精确。
- 叶2 的 x_hazard/jitter 因 RNG 种子不同有小幅数值差，方向与量级一致。

## 5. 接续入口

- 证据目录：D:\eureka_agent\modules\模块14_崔判官系统\tests\fixtures\f38b\f38b_w55_indep_20261127T154412Z
- result.json / SUMMARY.md / RED.log / GREEN.log。
- 组级整合：采用本叶 item1–3、item5、item6 的一致结论；对叶1 spacing_blind 列不采用，若需其真值请以本叶 item4.spacing_blind_true 为准。

## 6. 三值

- 已证实: 上述复算数字（model-conditional）。未证实: 真实世界 / causal / 产品可用。
- 当前不可判定: 叶1 spacing_blind 是否本意为 q-blind（证据表明为 oracle 污染）。
- **不宣称闭合。**
---

## §修正版复核（fix re-check，追加）

- 证据目录：`D:\eureka_agent\modules\模块14_崔判官系统\tests\fixtures\f38b\f38b_w55_indep_fix_20261127T155212Z`（result.json / SUMMARY.md）。
- 状态：**completed**（wall_ok=True，elapsed=41.47s，RSS=49.0MB）。
- 方法：仅复用上轮已 brute 验证的独立 DP 原语（VI.dp_place / my_loss / my_wilson / det_flags）；不改叶文件/组基线/w54；不起实例。

### 修正版是否可独立复现（full 45 cell）
- 我的独立 DP tally：strict_lower=20, equal=25, oracle_worse=0, total=45。
- oracle 永不更差：**True**；叶1 '20 严格更低 / 25 相等 / 0 更差' 主张成立：**True**。
- 与叶1 fix 逐格一致：oracle 密度 45/45，spacing 密度 45/45。

### (medium,d=1,α=0.10) 两值逐字
- spacing_blind 真值：k=58，density=0.453125，lb=0.909095（叶1 fix k=58 dens=0.453125）agree=True。
- oracle：k=56，density=0.437500，lb=0.911533（叶1 fix k=56 dens=0.437500）agree=True。
- 与上轮独立值（0.453125 / 0.4375）一致：True / True。

### q 类 vs 真 spacing_blind（medium d∈{1,3,10}, α=0.10）
- 全部更差（所需密度更高）：**True**。
  - d=1：真 spacing=0.4531；x_hazard 重算=0.6406（叶1 0.6224）；q_tilt 重算=0.6788（叶1 0.6793）。
  - d=3：真 spacing=0.2266；x_hazard 重算=0.2708（叶1 0.2786）；q_tilt 重算=0.4452（叶1 0.4455）。
  - d=10：真 spacing=0.0781；x_hazard 重算=0.0938（叶1 0.0833）；q_tilt 重算=0.1874（叶1 0.1885）。

### 新分歧 / 未闭合
- 新分歧：无（见上逐格表；若有，expected vs recomputed 见 SUMMARY 表）。
- claim=model-conditional；不宣称闭合。