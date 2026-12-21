# W55 叶1 NOTE — 最小密度表（model-conditional）

> 角色：W55 组级（中层）下的 **叶1**。有独立闭合判据；**不做组级收口、不宣称整体闭合**。
> claim = **model-conditional**（v3 耦合 latent-risk 崩溃模型，`rho=0.5`；三档 hazard）。不推真实世界 / 不宣称 causal / 不宣称产品可用 / 不宣称闭合。
> 召回：`G0-zero-mask-meta-discipline-ritual`（叶）/ `M4-ringofamphoreus`（本支线可写）/ `cross-branch-coordination`（共享面只读、不起实例）。
> `task_id`：**由拉起方记录**（本叶不自称、不伪造）。

---

## 一、工程过程（已完成）

1. 只读读取组级冻结基线：`w55/GROUP_CONTRACT.md`、`params.py`、`common.py`、`strategies.py`、`w54/instrument.py`、`w54/run_leaf1.py`（模板参考，未 import）。未修改任何 params/common/strategies/w54/v2/v3/GROUP_*。
2. 新建 `w55/run_leaf1.py`（只写新文件），实现：
   - 3 画布（`common.build_canvases(base)`，n=128，seeds 20261127/28/29）+ `common.tier_arrays(canvases,tier)`（R=400）取 q/hazard/crash。
   - `tier∈{low,medium,high} × d∈{1,2,3,5,10} × α∈{0.01,0.05,0.10}` 全格。
   - **每个 (tier,d) 先建保护-参数曲线（α 只改阈值、不改放置）**，再对每个 α 取达标最小密度：
     - `uniform_even`：扫 stride `s=1..n`（全格），取满足达标的最大 `s`（=最小密度）。
     - `jitter_uniform`：p 二分（25 iters，放置种子仅依赖 `(tier,d,canvas,p)`，与 α 无关）。
     - `q_tilt`：mean-density 二分（25 iters，种子仅依赖 `(tier,d,canvas,density)`）。
     - `x_hazard`：θ 混合网格（log 1e-3..1 + linear 1..Σq+1，约 219 点）；每画布用自己的 q 放置、自己的 crash 评估、再池化。
     - `oracle`/`spacing_blind`：整数 k 二分；**按 (tier,d,k) 缓存 DP 结果供三个 α 复用**（`strategies.oracle_place` / `spacing_blind_place`，每画布各自 hazard）。
   - 达标 = 3 画布池化事件 `common.passes(hits,events,α)`（Wilson LB ≥ 1-α）。
   - 逐格断言：每画布 `sum(instrument.per_window_counts(c,sess))==ckpts` 且 `density==ckpts/n`（随机策略 `ckpts_total/(R*n)`）。
   - 代码级 `_Watchdog`（≤300s）+ elapsed/RSS/command/seeds；`finally` 无实例可清。
3. 红先证（双跑制，GROUP_CONTRACT §4）先于主循环执行并立即落盘。
4. 运行 2 次（第 1 次线性 θ 网格，第 2 次改混合 θ 网格以修正小 θ 分辨率；两次均 completed / wall_ok）。

## 二、交接状态（三值：**未闭合**）

- 本叶交付物：`w55/run_leaf1.py`、本 NOTE、唯一 run-scoped 证据目录
  `modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w55_mind_fix_20261127T154714Z/`（**修复后正式证据**；`result.json` / `SUMMARY.md` / `RED.log` / `GREEN.log`）。
  旧目录 `f38b_w55_mind_20261127T152606Z/`（含 DP 缓存 bug，**保留作 bug 留痕**，其 `spacing_blind` 列被污染=oracle）与 `..._20261127T152410Z`（线性 θ 网格）均不撤。
- 状态：**未闭合**（叶自评；最终闭合由组级/人类裁决，本叶不宣称）。
- 未闭合项：见 §四。修复记录：见 §七。

## 三、最终结果（可复算证据）

证据目录（**修复后正式证据**，混合 θ 网格 + DP 缓存修复）：
`D:\eureka_agent\modules\模块14_崔判官系统\tests\fixtures\f38b\f38b_w55_mind_fix_20261127T154714Z\`
（旧 `..._20261127T152606Z` = 含 DP 缓存 bug 的留痕；`..._20261127T152410Z` = 更早线性 θ 网格留痕；均保留可回溯。）

- status=completed，`wall_ok=True`，`elapsed=40.80s`，`rss≈52.4MB`，`count_check_fail_total=0`，`anomalies=0`。
- 红先证：RED1 raised=True，RED2 raised=True，GREEN passed=True（`RED.log`/`GREEN.log`）。
- 逐格打点数核对：**0 失败**。

### 最小密度表 — medium 档（五候选 + spacing_blind + ref 线；`*`=达标且低于 1/(d+1)）

α=0.01
| d | uniform_even | jitter | q_tilt | x_hazard | oracle | spacing_blind | ref 1/(d+1) | α-band |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.5000 | 0.9044 | 未达标 | 0.8646 | 0.4922* | 0.4922* | 0.5000 | 0.4950 |
| 2 | 0.3359 | 0.7934 | 未达标 | 0.7240 | 0.3281* | 0.3281* | 0.3333 | 0.3300 |
| 3 | 0.2500 | 0.6831 | 0.6748 | 0.5599 | 0.2422* | 0.2422* | 0.2500 | 0.2475 |
| 5 | 0.1719 | 0.5325 | 0.5467 | 0.2786 | 0.1641* | 0.1641* | 0.1667 | 0.1650 |
| 10 | 0.0938 | 0.3426 | 0.3520 | 0.1302 | 0.0859* | 0.0859* | 0.0909 | 0.0900 |

α=0.05
| d | uniform_even | jitter | q_tilt | x_hazard | oracle | spacing_blind | ref | α-band |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.5000 | 0.7806 | 未达标 | 0.7656 | 0.4688* | 0.4766* | 0.5000 | 0.4750 |
| 2 | 0.3359 | 0.6367 | 0.6297 | 0.4896 | 0.3125* | 0.3125* | 0.3333 | 0.3167 |
| 3 | 0.2500 | 0.5281 | 0.5350 | 0.3307 | 0.2344* | 0.2344* | 0.2500 | 0.2375 |
| 5 | 0.1719 | 0.3957 | 0.4039 | 0.2552 | 0.1562* | 0.1562* | 0.1667 | 0.1583 |
| 10 | 0.0938 | 0.2362 | 0.2372 | 0.1094 | 0.0859* | 0.0859* | 0.0909 | 0.0864 |

α=0.10
| d | uniform_even | jitter | q_tilt | x_hazard | oracle | spacing_blind | ref | α-band |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.5000 | 0.6890 | 0.6793 | 0.6224 | 0.4375* | 0.4531* | 0.5000 | 0.4500 |
| 2 | 0.3359 | 0.5396 | 0.5377 | 0.3906 | 0.2891* | 0.2969* | 0.3333 | 0.3000 |
| 3 | 0.2500 | 0.4386 | 0.4455 | 0.2786 | 0.2188* | 0.2266* | 0.2500 | 0.2250 |
| 5 | 0.1719 | 0.3162 | 0.3228 | 0.1927 | 0.1406* | 0.1484* | 0.1667 | 0.1500 |
| 10 | 0.0859* | 0.1852 | 0.1885 | 0.0833* | 0.0781* | 0.0781* | 0.0909 | 0.0818 |

其他档（low/high）同结构表见 `result.json` / `SUMMARY.md`；low 与 medium 数值几乎一致（差异在 3 位小数内），high 档同量级。

### 关键判断依据

1. **jitter 数值可用理论复核**：d=1,α=0.01 时 iid 保护 `1-(1-p)^2≥0.99 ⇒ p≥0.9`，实测 minimal p=0.9044（≈0.9）→ 判据口径自洽。
2. **低于结构线 1/(d+1) 的只有结构化放置**：`oracle` 与 q-blind `spacing_blind` 在所有 (tier,d,α) 均降到线以下；`uniform_even`/`x_hazard` 仅在 `d=10,α=0.10` 利用整数 stride 跳档降到线下（0.0859 / 0.0833）；iid 系（jitter/q_tilt）从不低于线。
3. **q 的价值（修复后）**：`oracle`（知真 hazard 的 DP）**弱优于或等于** q-blind `spacing_blind`。**最小密度口径**：45 格中 20 格 oracle 严格更低（每格差 1–2 个打点 = 0.0078/0.0156），25 格相等；**永不更差**。**同密度保护口径**：96 个可匹配密度点上，81 个 oracle 保护更高（低密度处最高 +0.064），无更差点。故 q 在此模型下确有（小幅）价值，而非"完全无收益"（旧结论为 DP 缓存 bug 所致，见 §七）。
4. **q_tilt 在小 d / 紧 α 下不可达**：`p_t∝q` 经 clip 后平均密度上限 < 1，d=1/2 且 α≤0.05 时池化保护上限（Wilson ub）< 1-α → 记"未达标"（非产品红，是策略结构性饱和）。
5. **`x_hazard` 在 d 小、α 紧时显著劣于等间距**：因真 hazard 含 0.5 的 workload 无关 latent 分量，低 q 步仍会崩，累积触发在低 q 区留下 >d 的空档；故 α 紧时其最小密度远高于 `uniform_even`（如 d=1,α=0.01：0.86 vs 0.50）。随 α 放松 / d 增大才逐步接近并局部反超。

### 红先证（原文见 `RED.log` / `GREEN.log`）

- RED1（raised=True）：断言"stride=7（density 0.148<1/6）在 d=5 保护=1" → 实测保护 0.859≠1，抛 `AssertionError`。
- RED2（raised=True）：断言"α=0 能低于 1/(d+1)" → 不存在（等间距满保护最小密度 ceil(128/6)/128=0.1719≥1/6），抛 `AssertionError`。
- GREEN（passed=True）：stride=d+1 保护=1；且 medium d=10,α=0.10 存在线下达标格（stride=12，density 0.0859<0.0909，Wilson LB 0.9194≥0.90）。

## 四、未闭合项

1. `x_hazard` θ 网格为约 219 点混合网格；其最小密度为网格分辨率下的近似（小 θ 已用 log 细化，大 θ 线性步长约 0.19）。更高精度可细化但本次已记录精度，未静默降精度。
2. `q_tilt` 的"未达标"格（d=1/2 紧 α）是策略 cap 下的结论；若允许 γ≠1 或非 clip 变体，结论可能变化——**不在本叶范围**（叶2）。
3. `oracle` 仅**弱优于**（20/45 严格更低、25/45 相等）q-blind `spacing_blind`：`<1/(d+1)` 区间内部的 q 提升强度与异质性阈值仍是叶2 判据对象，本叶不下结论。
4. 仅 1 个 `rho=0.5`、3 画布、R=400；rho/画布/seed 敏感性未在本叶扫（叶2/验证叶范围）。

## 五、接续入口

- 复核/复跑：`python modules\模块14_崔判官系统\bench\f38b\v2\w55\run_leaf1.py`（可用 `--out`、`--R`、`--crash-seed`、`--wall`）。
- 组级整合直接消费 `result.json` 的 `tiers.<tier>.grids.<d>.cells.<strategy>.<alpha>`（含 `density`/`param`/`per_canvas`/`wilson`/`meets`/`below_ref_line`/`count_check_ok`）与 `curves.<strategy>`。
- 下游叶2 关注点：`oracle` 弱优于 `spacing_blind`（最小密度 20/45 严格更低；同密度保护 81/96 更高）——"线内 q 提升"应继续用配对/事件级比较量化强度与阈值。

## 六、三值状态

- **已证实（model-conditional）**：上表最小密度、Wilson 区间、线下/线上标记、逐格打点数（0 失败）、红先证 raised/passed。
- **未证实**：真实世界崩溃行为；causal 断言；产品可用性；闭合。
- **当前不可判定**：线内 q 提升（叶2）；异质性阈值 / rho 扫（叶2）；更高网格精度下的 x_hazard 精确前沿。

> **本叶不宣称闭合**；claim 标 `model-conditional`。

## 七、修复记录（DP 缓存 bug；独立验证叶发现）

### Bug
`run_leaf1.py` 的 `_curve_dp` 中 DP 缓存 `dp_cache` **只按 `k` 作键**，而 `_run_one` 里 `dp_cache = dp_cache_all.setdefault((tier,d), {})` 在 `for which in ("oracle","spacing_blind")` 之间**共享同一 dict**。`oracle` 先写入 `dp_cache[k]` 后，`spacing_blind` 命中同一 `k` 直接返回 oracle 的条目 → **`spacing_blind` 列实际等于 `oracle`**（q-blind 参考被污染）。

### 根因
缓存键缺策略维度；两种策略在同一 `(tier,d)` 缓存上互相串用。且 `_curve_dp` 返回曲线时也未按 `which` 过滤（旧代码返回整个 `dp_cache`），进一步掩盖。

### 修复
1. 缓存键改为 `(which, k)`；`_curve_dp` 的 `curve()` 只取 `key[0]==which` 的条目。`oracle` 与 `spacing_blind` 各自真算。
2. 其余口径不变（n=128、3 画布、R=400、Wilson LB 判据、逐格打点数核对、θ 混合网格、红线证明）。
3. 新增 `--prev-result`，在 result.json 生成 `fix_record`（旧污染值 vs 新真值 + 两口径对照）。
4. `oracle` 列**未被 bug 影响**（bug 只污染后写的 spacing_blind）：`fix_record.oracle_unchanged_sanity.ok=True`（45 格逐格一致）。

### 修复前后对照（medium α=0.10，spacing_blind 最小密度）
| d | 旧 spacing（buggy=oracle） | 新 spacing（真） | oracle（不变） |
|---|---|---|---|
| 1 | 0.4375* | 0.4531* | 0.4375* |
| 2 | 0.2891* | 0.2969* | 0.2891* |
| 3 | 0.2188* | 0.2266* | 0.2188* |
| 5 | 0.1406* | 0.1484* | 0.1406* |
| 10 | 0.0781* | 0.0781* | 0.0781* |

### 两口径对照：`oracle == spacing_blind?`
- **最小密度口径**：**不等**。45 格中 20 格 oracle 严格更低（差 1–2 打点），25 格相等；oracle **永不更差**。差异档集中：low d1/2/3/5(α≥0.05)、medium d1/2/3/5(α≥0.05)、high d1/2/3/5/10(多档)。
- **同密度保护口径**：**不等**。96 个可匹配真实密度点上，81 个 oracle 保护更高（低密度处最高 +0.064），无更差点。
- 结论：q（真 hazard）确有**小幅正向**价值（旧"全等/无收益"结论是 bug 假象）。

### 影响与未受影响的判据
- **红先证不受影响**：RED1/RED2/GREEN 均不涉 DP，修复后仍 raised×2 / passed（沿用）。
- **q 类（x_hazard/q_tilt）相对真 spacing_blind 的方向未变**：在全部 81 个可比较（均达标）格中，q 类最小密度**仍全部更差**（更密），0 更优/0 持平——小 d、紧 α 下 latent 风险填充空档，q 倾斜留 >d 空档。
- 新证据目录：`modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w55_mind_fix_20261127T154714Z/`（completed, wall_ok, elapsed 40.80s, RSS≈52.4MB, count_check_fail_total=0）。
- 旧目录 `..._20261127T152606Z/`（含 bug）保留作留痕，不撤。

