# W50 · 价值加权三档 v 下的策略对比（W50B_COMPUTE）

> **角色**：叶 W50-b（计算）。与 W50-a（理论）并行；共享基线 = `test_reports/f38/f38b_w50_group/GROUP_FREEZE.md`（已逐字阅读 §0–§10 并逐条遵守）。
> **召回（本节点 = 叶）**：`G0-zero-mask-meta-discipline-ritual`（叶，读 `references/leaf.md`；自建指标⇒请求独立盲复算）· `M4-ringofamphoreus`（单支线写面，无跨支线修复/共享面）· `cross-branch-coordination`/TSL（共享面只读，未起实例/端口，未碰核/桥/Cherry）。
> **claim 上限**：`model-conditional`（受声明崩溃模型 `crash_model.hazard` / `generate_crashes` 约束）；**不推真实世界、不宣称产品可用 / causal / 闭合**。
> **三值**：`[已证实]`=脚本直算且可复算（本器械内，**待独立盲复算**）；`[推断]`=机理归因未独立核；`[当前不可判定]`=缺数据/越界。
> **写面**：新增 `modules/模块14_崔判官系统/bench/f38b/v2/w50/{__init__.py,value_loss.py,run_w50b.py}`、`test_reports/f38/f38b_w50_b_20261127T090148Z/`、本 md。**未改** `v2/**` 既有文件、`w48/**`、`w49/**`、`public/**`、`.eureka/**`、冻结物（`execution/E2/J_FROZEN.md`、`PREREG_*`、`execution/GROUP_CONTRACT.md`）、`execution/E7/VALUE_WEIGHTED_W50.md`（group lead 产物）。
> **G2**：N/A —— 任务级分析交付，不改全局现状；`current-note.md` 归主线程 closeout。

---

## §0 器械与口径（先于新结论）

- 数据：S3（3 会话 / 10 工作窗 / 19 点）、S2k3（2 / 7 / 11）。崩溃事件由 `crash_model.generate_crashes`（seeds 0..59）采样；`q̂` 由 `w48/equal_budget.py`（tier-blind 中性先验 medium，仅作 `q̂·v` 排序器，无 tier / Y_phys 入路）。
- 值函数 v（per-session 归一，均值=1）：`const`（=1，复现 W48 距离）；`bytes`（`bytes_logical/mean`）；`graded`（每会话按 bytes 排序三分位 1/2/3，并列按 seq 升序，再除均值）。**gap 规则**：v 定义在 `[min_seq,max_seq]` 每个 seq 单位上，记录步用臂值，空洞 seq 单位填中性 `1.0`（使 `const` 精确复现 W48 `L=crash.seq−safe.seq`）。
- **两套口径**（GROUP_FREEZE §2）：
  - **event 口径**（头条，W48 可比）：崩溃事件从 hazard 采样，等事件权重的 `P(V_lost≤d)`（≈q 采样）。
  - **step-level**：对全部记录步精确求 `sU`（等步权 `Σ1[V_lost≤d]/N`）与 `sQ`（q 权 `Σq_t1[…]/Σq_t`）。
- **值损失**：`V_lost(t)=Σ_{u∈(s(t),t]} v(u)`；`s(t)`=严格早于 t 的最近打点，无则会话起点；**打点落在 i 不保护 i**（故 `V_lost` 恒含崩溃步自身价值 v(t)）。
- 五策略**恰 C 点**（C=`Σ_w min(k,|w|)`，与 uniform 同）：`uniform-k` / `spacing`(v=1,q=1 DP) / `value-oracle`(真 v,q=1 DP) / `q-weighted`(`q̂·v` 全局降序+前一步，补至 C；另报 `floor1`) / `full-oracle`(真 q·v DP)。

---

## §1 器械自检（REPRO，先于新结论）

| 项 | 值 | 判定 |
|---|---|---|
| `q_weighted`(point), v=const, S3·rc·high·k1·d1 | **0.5302** | ref W48 `.5302`，Δ=**0.0**，tol ±0.02 ⇒ **ok=true** |

> ⇒ 价值引擎已绑定到已知距离引擎（`v=const` 下 `q̂·v=q̂`、`V_lost=L`）。**不达则全案 UNDECIDABLE；本跑达。** `[已证实]`
> 🔧 **续接修复（event 口径值引擎错配）**：首版 `event` 口径对 v 相关策略错用 `SessionValue(const)` 引擎 ⇒ `spacing` 的 event 在 const/bytes/graded 三档均报 .4966。本节点已修：`event` 评估一律用对应 `SessionValue(arm)`（`spacing` 仍按**距离**放置，但**评估**用该 arm 的 v 引擎）。修复后 `spacing` event(d1) = const **.4966** / bytes **.2047** / graded **.2953**（与 group lead 独立复算一致）；REPRO 仍 **.5302**、budget **72/72**、`q_weighted−value_oracle` event 显著为正格数**仍为 0**。旧值 = `[当前不可判定]`（被本修复取代）。

---

## §2 预算逐格核对

- **72 格**（`dataset×tier×v×k`）全部 `match=true`，**0 不匹配**。示例 S3·high·k1：`uniform=spacing=value=qweighted=floor1=full=8`；k2=12 / k3=14 / k4=16。`[已证实]`
- 无 `budget_mismatch`；`n_undecidable_cells=0`。（单元格 `UNDECIDABLE` 仅阈 n<30 或预算不等；本例未触发。）

---

## §3 计算表（S3 · risk_conditioned · high · k=1；event 点/WilsonLB · sU · sQ · E[V_lost]q）

### v=const（阴性对照，=距离）
| 策略 | d1 event / sU / sQ | d6 event / sU | E[V_lost]q(d1) |
|---|---|---|---|
| uniform | .3960/.3505 · .3483 · .4017 | .9799 · .9588 | 2.131 |
| **q_weighted** | **.5302/.4826 · .4210 · .5388** | .8758 · .8947 | 2.356 |
| spacing | .4966/.4492 · .4210 · .5140 | 1.0000 · 1.0000 | 2.567 |
| value_oracle | .4966/.4492 · .4210 · .5140 | 1.0000 · 1.0000 | 2.567 |
| full_oracle | .6007/.5533 · .4210 · .6018 | 1.0000 · 1.0000 | 1.565 |

### v=bytes
| 策略 | d1 event / sU / sQ | d6 event / sU | E[V_lost]q |
|---|---|---|---|
| uniform | .1812/.1474 · .1903 · .1858 | .9765 · .9588 | 2.236 |
| q_weighted | .2617/.2221 · .2105 · .2706 | 1.0000 · 1.0000 | 1.779 |
| spacing | .2047/.1690 · .2105 · .2342 | .9094 · .9474 | 2.757 |
| **value_oracle** | **.2819/.2411 · .2632 · .2948** | 1.0000 · 1.0000 | 2.319 |
| full_oracle | .2953/.2538 · .2632 · .2967 | 1.0000 · 1.0000 | 1.784 |

### v=graded
| 策略 | d1 event / sU / sQ | d6 event / sU | E[V_lost]q |
|---|---|---|---|
| uniform | .2081/.1721 · .2053 · .2156 | .9530 · .9281 | 2.146 |
| q_weighted | .2953/.2538 · .2632 · .3206 | .8825 · .7895 | 1.914 |
| spacing | .2953/.2538 · .2632 · .3206 | .9094 · .9474 | 2.705 |
| **value_oracle** | **.3725/.3278 · .3158 · .3811** | 1.0000 · 1.0000 | 2.378 |
| full_oracle | .3859/.3407 · .3158 · .3831 | 1.0000 · 1.0000 | 1.591 |

> **口径读法（重要，供 group lead 整合时避免误读）**：
> - `sU`（step-uniform）是 `value_oracle` 的**原生目标** ⇒ `value_oracle ≥ spacing` 恒成立（const 相等；bytes .2632≥.2105；graded .3158≥.2632），`full_oracle` 的 **`sQ`** 恒最高（其原生目标）。`[已证实]`
> - `event` 口径为 hazard 采样，含“崩溃步自身价值”⇒ 短 d 对高价值崩溃步天然不利（d=1 在 bytes/graded 上整体走低）。**修复后**（event 一律用 arm 引擎）`event·d1` 亦满足 `value_oracle ≥ spacing`（bytes .2819≥.2047；graded .3725≥.2953），与 `sU` 排序一致；整合 §3 时以 **`sU`/`sQ` 判策略本义、`event` 判运行期观测量**。

---

## §4 判决量（成对增量；S3·rc·high·v=const·k1，A−B）

| 增量 | d1 ev Δ (WilsonLB) | d1 sUΔ / sQΔ | d1 显著? | d6 ev Δ |
|---|---|---|---|---|
| q_weighted − uniform | **+0.1342** (+0.1321) | +0.0728 / +0.1371 | **是**（结构混淆） | −0.1040 |
| q_weighted − spacing | +0.0336 (+0.0333) | 0.0000 / +0.0248 | 否 | −0.1242 |
| **q_weighted − value_oracle（★）** | **+0.0336 (+0.0333)** | **0.0000** / +0.0248 | **否**（bootLB 0.0） | −0.1242 |
| value_oracle − uniform | +0.1007 (+0.0987) | +0.0728 / +0.1123 | 否 | +0.0201 |
| full_oracle − value_oracle | +0.1040 (+0.1041) | 0.0000 / +0.0878 | 否* | 0.0000 |
| q_weighted − full_oracle | −0.0705 (−0.0707) | 0.0000 / −0.0630 | 否 | −0.1242 |

> \*`full_oracle−value_oracle` 单格 Wilson 判“否”，但 `sQ` 上 `full` 恒 ≥ `value`（.6018>.5140），属其**原生 q 目标**下的天花板（见 §3 读法）。
> **跨全 864 格**：`q_weighted − value_oracle` 的 **event 显著为正格数 = 0**；最大点增量 **+0.0503**（S3·rc·high·const·k4·d1，`significant=False`，bootLB 0.0099）；最小 **−0.40**（S2k3·uc·high·graded·k1，退化小画布）。`[已证实]`

---

## §5 Cov(q,v) 表（pooled；per-session 见 JSON `cov_table`）

| dataset\|tier\|v | Pearson(q̂,v) | Spearman(q̂,v) | Cov(q̂,v) | Var(v) | Pearson(h,v) |
|---|---|---|---|---|---|
| S3\|medium\|const | n/a | n/a | n/a | 0.000 | n/a（Var=0） |
| S3\|medium\|bytes | **+0.0289** | +0.2372 | +0.00528 | 0.3672 | **+0.4791** |
| S3\|medium\|graded | **−0.0261** | −0.0621 | −0.00295 | 0.1399 | +0.1892 |
| S2k3\|medium\|bytes | **+0.2878** | +0.5389 | +0.01103 | 0.0333 | +0.1363 |

- **per-session Pearson(h,v)（S3·medium·bytes）**：`1.000 / 0.778 / 0.604`，与 GROUP_FREEZE §0 的 `1.00/0.76/0.57(med)` **一致（≈）**——**真 hazard 与 v 强正相关**。`[已证实]`
- **但部署用 q̂ 与 v 的相关弱**：S3 pooled `Pearson(q̂,v)=+0.029`（Simpson 池化稀释；单会话 .53/.14/.01），`Spearman=+0.24`；graded 近 0 / 略负。⇒ **“Cov(q,v)>0 由构造保证”对真 hazard 成立、对 q̂ 估计器只是弱正**（这本身是 q 增量小的直接线索）。`[已证实]`（数值）+ `[推断]`（对结论范围的影响）

---

## §6 红先证（两跑制，逐字按 freeze §7）

| 编号 | 断言（RED 须抛 / GREEN 须过） | 结果 | 三值 |
|---|---|---|---|
| **P0**（brief 字面，如实登记） | `q_weighted` 显著优于 `uniform`（rc·high·k1·d1，v=const） | **显著=True；RED raised=False**（预期：W48 结构混淆；**如实登记，非 bug**） | `[已证实]` |
| **P1**（q 隔离，主） | `q_weighted − value_oracle` 显著 > 0 | RED **raised=True**（Δ=+0.0336，LB+0.0333<5pp，bootLB 0.0）；GREEN passed=True；**pair_ok=True**（“不显著”成立） | `[已证实]` |
| **P2**（天花板 sanity） | `full_oracle` 显著劣于 uniform | RED **raised=True**；GREEN passed=True（full≥uniform 点）；**pair_ok=True** | `[已证实]` |
| **REPRO**（器械自检） | `q_weighted`(v=const, S3·rc·high·k1·d1) ≈ `.5302±0.02` | **0.5302，Δ=0.0，ok=True** | `[已证实]` |

> `all_pairs_ok=true`。**修复跑复验**：P0/P1/P2/REPRO 均为 v=const（不受 event 值引擎错配影响），数值与首版一致；`RED.log`/`GREEN.log` 见修复后证据目录。

---

## §7 Pareto（S3，3 目标 cp↓ / bytes↓ / LB↑；event Wilson LB；d∈{1,6}）

前沿摘要（`[已证实]`，数值见 `w50b_results.json:pareto_S3`）：
- **v=const · rc · high · d1**：`uni-k1(cp8,B27988,LB.3505)` 被支配；前沿 = `spacing/value-k1(cp8,B23853,.4492)` → `full-k1(cp8,B26613,.5533)` → `full-k2(cp12,.6319)` → `full-k3(cp14,.6839)` → `full-k4(cp16,.7401)`。⇒ **同 cp 下 full-oracle 用略高 bytes 换更高保证**。
- **v=bytes / graded · rc · high · d1（修复后）**：前沿 = `spacing-k1`（bytes cp8 B23853 LB.1690 / graded cp8 LB.2538）→ `value-k1`（bytes .2411 / graded .3278）→ `full-k1`（bytes .2538 / graded .3407）→ `full-k2`（bytes cp12 .3019 / graded .3832）→ `full-k3`（.3538 / .4426）→ `value/full-k4`（.3701 / .4426）。⇒ **修复后 value/full 在 event·d1 上沿**（首版因 spacing 事件错用 const 引擎而虚高被误当沿）。
- **d6**：各臂多为 `value/full-k1` 并沿（天花板饱和 .9910；spacing d6 修复后 bytes/graded event LB .8782）。
- **uc（uniform_crash）**：Pareto 与 rc 结构不同（负对照），详见 JSON。

> 读法：**Pareto 用 event Wilson LB 作保证轴**（GROUP_FREEZE §2「Pareto 用事件级」）；`bytes` 成本取实际落点 `bytes_logical` 之和（uniform 取 60 放置均值）。

---

## §8 判决语言（“在什么条件下成立”；禁“策略 X 就是……”）

1. **在 v=const（价值=距离）且 event 口径下**：`q_weighted` 相对 `uniform` 显著 +13.4pp，但相对**干净基线** `value_oracle`（=spacing，距离最优）仅 **+3.36pp、不显著**（LB 3.33pp<5pp 门、bootstrap LB 0）⇒ **可归因于“q 排序”的干净增量在本画布不成立**。`[已证实]`
2. **在 v=bytes / graded（价值=bytes 信息）且价值损失口径下**：`value_oracle`（知 v）与 `full_oracle`（知 v+q）在 `sU`/`sQ` **及修复后 event** 上均 ≥ `spacing`/`q_weighted`；`q_weighted − value_oracle` 的 event 显著为正格数 **全 864 格 = 0**（修复前后一致）。⇒ **当 v 已承载 bytes 信号时，`value_oracle` 吃掉大部分价值；`q_weighted` 未提供可归因于 q 的额外价值**（与 GROUP_FREEZE §0.5 候选机制一致）。`[已证实]`
3. **d≥6**：uniform/spacing/value/full 多已到保证天花板（≈1.0），`q_weighted` 因“集中打点”在 const·d6 反更低（−10.4pp，W48 同向）；**q 的短窗结构优势不延伸到长窗**。`[已证实]`
4. **Cov(q,v)**：真 hazard 与 v 强正（per-session Pearson .60–1.00），但部署 `q̂` 与 v 仅弱正（pooled .03–.29，Spearman .24–.54；graded 近 0）⇒ **“即使 Cov(h,v)>0，估计器也未必把该相关转为增益”** 在此器械上是可观测现象。`[已证实]`（数值）/`[推断]`（机理）

> **一句话**：*在本声明器械与画布内、价值加权三档下，q-自适应放置相对“已知价值”的干净增量不成立（≈0 或更差）；表面收益主要是放置结构 / v 信号 / 分配规则；不越界宣称真实世界结论。*

---

## §9 未闭合 / 诚实边界（不宣称闭合）

| 项 | 三值 | 解锁条件 |
|---|---|---|
| 本器械内所有数值 | `[已证实]` | 已脚本直算；**待独立盲复算**（叶不自行宣称闭合） |
| “q 干净增量≈0”外推到真实失败分布 | **当前不可判定** | 自然崩溃标签 / 生产 trace；本轮全 model-conditional |
| `event` vs `step-level` 位移对结论的敏感性 | `[推断]` | 追加 confound-free 协议（uniform 也限“前一步”位置集） |
| `value-oracle-perwindow` 敏感度（freeze §3“若可行”） | **本轮未跑（如实登记）** | 追加限制到每窗位置的 DP 变体 |
| 画布统计分辨率 | `[当前不可判定]` | S3 19 点 / S2k3 11 点极小；需更大画布 + 多重比较校正 |

- **修复记录**：event 口径值引擎错配（spacing 事件评估误用 const 引擎），由 group lead 独立复算捕获，**已修**；旧值 = `[当前不可判定]`（被 `f38b_w50_b_fix_*` 取代）。`sU`/`sQ`（step 口径）不变（已验证正确）。
- **回退点**：删除 `v2/w50/**` 与 `f38b_w50_b_*` 即回 W49 状态；冻结物与 `v2` 既有文件未受影响。
- **资源/时限**：纯离线；单脚本代码级 deadline 120s（watchdog+finally），实测 **3.507s**，`wall_ok=true`；无实例/端口/核桥/Cherry；种子写入 JSON（crash 0..59、selfcheck 0..39、bootstrap 500）。

## §10 证据落点与复算

- 证据（**权威，修复后**）：`test_reports/f38/f38b_w50_b_fix_20261127T091158Z/{w50b_results.json, SUMMARY.md, RED.log, GREEN.log, value_loss.py, run_w50b.py, README.md}`。
- 旧证据（**修复前，event 口径失效，仅存档**）：`test_reports/f38/f38b_w50_b_20261127T090148Z/`（event spacing 三档误报 .4966）。
- 复算：`python modules\模块14_崔判官系统\bench\f38b\v2\w50\run_w50b.py --out <新目录>`。
- `task_id`：由拉起方（group lead W50）从 `task` 工具返回捕获并逐字落盘；叶自身不可见，**不伪造**。
