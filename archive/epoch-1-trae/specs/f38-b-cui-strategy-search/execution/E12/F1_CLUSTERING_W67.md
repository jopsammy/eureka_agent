# F1_CLUSTERING_W67 · 真实 Tier-1 信号结块度实测 · v4 谱映射 · q 重判 · 冷启动修复

> **任务**：W67（中层）——回答"真实 Tier-1 信号结不结块"，把实测结块度映射到 v4 结块谱并据此重判 q，并修 W66 的冷启动 `p=0.5` 不稀疏。
> **claim 上限**：`model-conditional`——只在声明的核库 trace 画布（`~/.local/share/opencode/opencode-dev.db`，1.37 GB，本机快照）＋ W_win 结构窗口内成立；**不外推真实世界**；**不宣称**产品可用 / 九成 / causal / 已闭合。
> **三值口径**：已确认 / 未闭合 / 当前不可判定；未跑标「未跑」，不可得标「当前不可判定」。不伪绿、不压扁。
> **召回**：`G0-zero-mask-meta-discipline-ritual`（已显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线执行面可写；涉他支线返回闸门包）＋ `cross-branch-coordination`（TSL：共享面只读，不重启、不起实例）逐字携带。
> **写面**：`execution/E12/**`（本报告 + `w67_cluster_analysis.py` + `w67_coldstart_measure.py`）＋ `test_reports/f38/f38b_w67_cluster/<ts>/**` ＋ `modules/模块14_崔判官系统/cui/f1/cold_start_prior.py`（**仅新增先验模块，不改冻结接口**）。未改 `public/**`、`.eureka/**`、其余 E 目录。
> **正式证据**：`test_reports/f38/f38b_w67_cluster/20261201T043300Z/`（`cluster_analysis.json` / `coldstart_measure.json` / `analysis_run.log` / `coldstart_run.log`）＋ **独立核验叶** `INDEP_VERIFY_W67.md` / `indep_verify.json` / `indep_verify_w67.py`。直跑开发期脚本（分析口径脚本，非 MDLT 活测）；正式 MDLT 取证未跑。

---

## 0 · 一句话总账（正面回答"结不结块"）

**真实 Tier-1 信号在统计上"结块"（过度分散），但**不是**W58-B3 里那种"连续成块（cluster-D）"，而是"散点/弱结块（overdispersed-scattered-spike）"。**

- **强证据的结块**：会话级 Fano = **2.045**（长度对齐的 Bernoulli 零假设 1.153，**p≈0.0005**）；distinct 到达折叠后仍 **1.883（p≈0.0005）**——事件确实比"同长度均匀过程"更集中在少数会话。
- **但不能升格为连续簇聚**：折叠同 step 重复后，within-session burstiness 归零（B=−0.017，**p≈0.20**）、adjacency 仅 borderline（0.277，**p≈0.056**）；**事件集中度低**（top-10% 事件会话仅占 **21.5%** 事件 vs cluster-D 参考 **~77%**）。signal 级的 adjacency z=4.54 系"同一 step 多信号（最多 3 个）"放大，折叠后消失。
- **v4 谱映射**：fano-only 会误配到 `window_cluster(c=0.10,r=30), CV(h)=2.23`（=D 档参数），但该匹配是**假匹配**（预测 173 个事件会话 vs 实测 131；集中度 77% vs 22%）。稳健判据指向 **spike 侧（散点尖峰带 A/B/C）**，而非连续簇聚 D。
- **q 重判**：散点带的 `κ/ρ` 恒 ≈ **10.4%**（W58-B3 spike 天花板，≈r0），与 CV 大小无关；N_ev 需 **≥10⁴**（spike 需精确定位），209 事件**不可达** ⇒ **`ℱ₁` 仍被结构表支配（R-a）**。**与 W65 §4.3「短会话地板下 ℱ₁ 被结构表支配」独立一致。**
- **冷启动修复**：结构先验 `p0=Tier-1 基率(0.0638)`、伪计数 `N0=20`，冷启动 `p@0` 从 **0.5 → 0.064**、前 10 会话密度 **0.302 → 0.131**；切换为共轭权重 `N0/(N0+n)`（n=N0=20 时 50/50），**不改冻结接口**。

---

## 1 · 结块统计与泊松对照（在 20430 step / 7787 会话数据集上实测）

### 1.1 组级基线（与 W65 对齐）

`cui.f1.signal_tier.build_tiered_dataset` 逐字复用 W65 分类口径，断言对齐：

| 量 | 值 |
|---|---|
| 样本 / 会话 | **20430 / 7787** |
| S2（完成态 exit≠0）/ S6（public 被拒） | **174 / 35** |
| Tier-1 事件（信号级）/ distinct step 到达 | **209 / 196** |
| 有事件会话 | **131** |
| 同一 step 最多信号数 / 多信号 step 数 | 3 / 12 |
| 每会话信号计数 ≥1/≥2/≥3/≥5/≥10、max | 131 / 52 / 20 / 2 / 0、**5** |
| `p̂`（每步 Tier-1 到达率） | **0.01023** |

> 同 step 多信号（最多 3）是"多信号在同一工具批"的堆积；它对 signal 级"连续性"统计有放大作用，故下文的**稳健判据用 distinct 到达**（折叠同 step）。

### 1.2 到达过程聚集度

**signal 级（Tier-1 信号，含同 step 多重性）**：

| 统计量 | 实测 | Bernoulli 零假设 | p（单侧>） |
|---|---|---|---|
| 会话级 Fano | **2.045**（bootstrap 95% CI [1.78, 2.31]） | 1.153（CI [1.03,1.39]） | **0.0005** |
| gap CV | 1.149 | 0.886 | 0.007 |
| burstiness B=(σ−μ)/(σ+μ) | 0.069 | −0.063 | 0.007 |
| adjacency(frac gap≤1) | **0.397** | 0.208 | **0.0005**（z=4.54） |

**distinct 级（折叠同 step 重复，robust）**：

| 统计量 | 实测 | 零假设均值 | p（单侧>） |
|---|---|---|---|
| 会话级 Fano | **1.883** | 1.142 | **0.0005** |
| gap CV | 0.966 | 0.887 | **0.197（不显著）** |
| burstiness B | −0.017 | −0.063 | **0.197（不显著）** |
| adjacency | 0.277 | 0.197 | 0.056（borderline） |

**自相关（每步事件计数序列，lag 1–10；±1.96/√N 解析带）**：lag1 ρ=0.079、lag2 ρ=0.101、lag3 ρ=0.038、lag4 ρ=0.051 均**越带**；lag5–10 落回带内 → 短程正自相关（信号级，含重复）。

**块级 Fano（会话内，analytic 零假设 1−p≈0.99）**：block=2 → 1.22；block=5 → 1.43；block=10 → **1.71**（随尺度上升 ⇒ 多尺度聚集，signal 级）。

**方差分解（会话级，Bernoulli 零假设：Var=E[组内]+Var[组间长度]）**：`var_obs=0.0549` 对比 `组内=0.0266 + 组间长度=0.0044 = 0.0310`；obs 比零假设高 **77%**（`overdisp_ratio=1.774`）⇒ **存在超出"会话长度"的组间聚集**（事件集中在少数会话）。

### 1.3 会话内 vs 会话间分解（关键）

- **会话间**：Fano 过度分散（signal 2.045 / distinct 1.883，p≈0.0005）**稳健**——少数会话有多事件（hist: ≥2 有 52、≥3 有 20、max 5），比同长度均匀过程更集中。
- **会话内（时序连续）**：折叠同 step 后 **burstiness/CV 归零、adjacency 仅 borderline** ⇒ "连续成串（retry 风暴式连续 step）"**不稳健**；signal 级看到的"连续"主要来自**同一 step 的信号堆积**，不是连续 step 的串。
- **集中度（决定性反证）**：top-10% 有事件会话（13 个）只占 **21.5%** 事件；若是 cluster-D，应占 **~77%**。

---

## 2 · v4 结块谱映射

### 2.1 fano-only 拟合是"假匹配"

在真实会话画布（同 `n_steps`，p̂）上拟合 v4 `window_cluster(n_windows=会话, c, r)`（`c`=热门会话占比、`r`=危险倍数）匹配实测 Fano：

| 拟合 | 参数 | Fano_sim | 预测事件会话 | 集中度（hot 事件占比） | 判定 |
|---|---|---|---|---|---|
| fano-only best | c=0.10, r=30, CV(h)=**2.23** | 2.02 | **173**（实测 131） | **0.769**（实测 top-10%=0.215） | **假匹配** |
| composite best | c=0.05, r=30, CV(h)=2.58 | 2.01 | 170 | — | 仍不匹配事件会话数 |

`fano_only_ill_matched=True`：window_cluster(c=0.10,r=30) **只匹配 Fano 均值**（其 fano_sim sd 高达 1.31，分布极宽），却**高估事件会话数 ~32%、集中度 77% vs 22%**——因为实测高 Fano 来自"少数长会话多事件"，**不是**"10% 会话普遍变热"。⇒ Fano 单量**不能**识别 cluster-D。

### 2.2 稳健判据 → overdispersed-scattered（spike 侧）

用**不被同 step 重复放大**的 distinct 到达统计 + 集中度：
- distinct adjacency p=0.056（>0.05，不达连续簇聚门槛）且 burst 为 null；
- top-10% 集中度 21.5% ≪ D 参考 77%；
- 但 distinct Fano 1.883（p≈0.0005）⇒ 确有分散过度。

⇒ **档位 = `overdispersed-scattered (过度分散但非连续簇聚；spike-like)`**，落在 v4 的**散点尖峰带（A/B/C）**一侧，**不是**连续簇聚 D。
- v4 `CV(h)` 的 fano-ridge ≈ [2.23, 2.58]（**仅作 CV 量级参考**，非 cluster 认定）；
- **家族判定以连续性/集中度为准，非 CV 大小**（W58-B3 §9：spike 即使 CV≈3.5 也停在 ~10%）。

---

## 3 · 用实测结块度重判 q（κ/ρ 与 N_ev）

W58-B3 `κ/ρ(shape)` 锚点（α=0.10, n=1600）：spike A/B/C ≈ **10.2/9.7/11.3%**（CV 1.42/2.65/3.46），cluster D ≈ **33.5%**（CV 2.23）；α=0.05 cluster ≈ **13.1%**。**形状（连续簇聚 vs 散点尖峰）是决定性轴，CV 大小不是。**

按 §2 判定的 **spike 侧**插值：

| 项 | 值 |
|---|---|
| 家族 | **spike 侧（overdispersed-scattered）** |
| `κ/ρ` 中心 | **10.4%**（spike 天花板，≈r0） |
| `κ/ρ` 区间（保守↔上限） | **[0%, 10.4%]**（下界趋近均匀；上限 spike 天花板） |
| 是否 > r0(10%) | 中心 10.4% 仅"擦线"，**下界不过线** ⇒ 不稳健超线 |
| N_ev（spike 需精确定位） | **≥10⁴**，209 事件**不可达** |
| **判决** | **`structural_table (R-a)`：q 不值得，走结构间距表** |

**为什么不是 R-b**：R-b 需要"连续簇聚（cluster-D）+ `κ/ρ`≈33% + N_ev≈10¹–10² 可达"。实测是"分散过度但非连续簇聚"，集中度仅 21.5%，`κ/ρ` 停在 spike 天花板 ~10%（≈r0）且 N_ev≥10⁴ 不可达。**与 W65 §4.3「短会话地板把结构密度抬到 ~0.4，ℱ₁ 被结构表支配」结论一致**——本任务从"信号到达结块度"角度独立复证。

> **诚实边界**：① 事件少（209/131，distinct 196），p 值小但效应 CI 宽；② 短会话画布（p50=1 step）上 v4 `c` 分数弱可识别，**稳健的是"家族"不是精确 (c,r)**；③ W_win 窗口下 per-step 与 per-window 单位不同（F1_SPEC §9-1）。若换成**长会话画布**且信号呈**连续 retry 簇**，结论需重测。

---

## 4 · 冷启动修复与实测

### 4.1 修复（不改冻结接口）

W66 §5：`LayeredBetaBernoulli` 默认 `global_prior=Beta(1,1)` ⇒ 冷启动 `p=0.5`，不稀疏。**修复 = 给一个稀疏信息先验**（`F1Policy.__init__` 已接受 `global_prior`，**零接口改动**）：

```
global_prior = Beta(p0·N0, (1-p0)·N0)   ⇒ 冷启动预测均值 = p0（稀疏）
prior_weight(n) = N0/(N0+n)            ⇒ 共轭平滑切换，n=N0 时先验/数据 50/50
```

新模块 `cui/f1/cold_start_prior.py`：`structural_prior_p(...)` / `beta_prior(p0,N0)` / `build_policy(p0,N0)` / `prior_weight(N0,n)` / `RECOMMENDED`。冻结面 `p/observe/snapshot/load/VERSION` 未动。

**`p0` 取值**：推荐 **Tier-1 基率 = 0.0638**（≈ 实测 `y_tier1` W_win 基率 0.0649，且 `q` 量的定义就是该窗口信号概率，`p=q` 恒等 ⇒ 冷启动与暖密度同稀疏区）。备选：每步 Tier-1 到达率 0.0102（更稀疏）；`1/(d_eff+1)`（若 `d_eff` 来自固定点地板 ≈1.45 则 ≈0.41，**不稀疏**，仅当有真实 loss 容差 `d_eff` 时用）。
**`N` 取值 = 20**：与桶收缩 `κ=20` 同尺度；n=20 观测时先验/数据权重各半，之后数据主导。

### 4.2 实测冷启动期密度（按会话起始时间排序、时序喂入 W63/W65 per-step 全量数据）

| 配置 | `p@0` | 前 50 步均值 | 前 200 步均值 | **前 10 会话均值** | 暖密度（后半） |
|---|---|---|---|---|---|
| **baseline Beta(1,1)（W66 现状）** | **0.500** | 0.250 | 0.205 | **0.302** | 0.077 |
| 结构先验 per-step p0=0.0102, N0=20 | 0.0102 | 0.094 | 0.154 | 0.107 | 0.077 |
| Tier-1 基率 p0=0.0638, N0=5 | 0.0638 | 0.164 | 0.179 | 0.194 | 0.077 |
| **Tier-1 基率 p0=0.0638, N0=20（推荐）** | **0.0638** | **0.115** | 0.163 | **0.131** | 0.077 |
| Tier-1 基率 p0=0.0638, N0=50 | 0.0638 | 0.092 | 0.151 | 0.102 | 0.077 |
| `1/(d_eff+1)` p0=0.41, N0=20（反例） | 0.408 | 0.250 | 0.220 | 0.286 | 0.077 |

**判读**：
- **现状确实不稀疏**：baseline `p@0=0.5`、前 10 会话密度 **0.302**（远高于暖密度 0.077）——W66 问题复现。
- **结构先验修复有效**：推荐档 `p@0` 0.5→**0.064**、前 10 会话密度 0.302→**0.131**（≈暖密度 2× 内），且平滑收敛到暖密度 0.077；前 50 步 0.302→0.115。**每步都稀疏**（`p0` 即基率量级）。
- **时序早段本身信号偏密**：所有档前 200 步均值（0.15–0.22）仍高于暖 0.077，因 trace 最早期会话 Tier-1 偏密；先验只负责"起点稀疏 + 平滑切换"，不强扭数据。
- **`1/(d_eff+1)` 反例**：从固定点地板推 d_eff 会得 p0≈0.41（几乎回到 0.5）——**验证了首选 Tier-1 基率、慎用 d_eff 派生**。

---

## 5 · 结论与三值 / 独立核验 / 证据 / 台账

**已确认（model-conditional，本画布 + W_win）**：
1. **基线口径**：Tier-1 = S2(174)+S6(35) = 209 事件 / 131 会话 / 196 distinct 到达；与 W65 逐位一致（独立叶 10/10 diff=0）。
2. **结块是"过度分散"而非"连续簇聚"**：会话级 Fano 2.045（signal）/1.883（distinct），p≈0.0005；但折叠同 step 后 burstiness/CV 归零、adjacency 仅 p≈0.056、集中度 21.5%（≪cluster-D 77%）。
3. **v4 映射 = overdispersed-scattered（spike 侧）**：fano-only 对 cluster-D 的匹配是假匹配（事件会话/集中度不符）。
4. **q 重判 = R-a（结构表）**：spike 侧 κ/ρ≈10.4%（[0,10.4]%），N_ev≥10⁴ 不可达；与 W65 独立一致。
5. **冷启动修复有效且不改接口**：p0=Tier-1 基率、N0=20 共轭平滑；p@0 0.5→0.064、前 10 会话 0.302→0.131、暖 0.077。

**未闭合 / 当前不可判定（不宣称闭合）**：
- 事件少（209）→ 结块效应 CI 宽；短会话画布（p50=1）使 v4 `c` 弱可识别（稳健的是家族，不是精确参数）。
- **长会话/连续 retry 簇画布未测** → 若真实长程出现连续簇聚，R-b 可能性不能被本画布否定（`当前不可判定`）。
- 产品核步 ≠ 本数据 step；per-step/per-window 单位偏差未实测（F1_SPEC §9-1）。
- 冷启动先验**未接线**到 `producer`/活体学习线程（本任务仅交付先验模块 + 测量；接线属 W64 层）。

**独立核验（G0 独立核对段）**：独立叶（自写 `indep_verify_w67.py`，自写 SQL 直读核库，未 import 中层分析函数）复算：**计数 10/10 diff=0；结块信号/distinct 全 diff=0；冷启动全 diff=0**；仅 zero-distribution 矩有 ±0.06 Monte-Carlo 噪声（obs 精确相等）。判定：**"R-a（overdispersed-scattered→结构表）"被独立复算支持**；并指出 S2 须排除 `exit=None`（107 行）方得 174（与本口径 `exit is not None and exit!=0` 一致）。

**证据（run-scoped）**：`test_reports/f38/f38b_w67_cluster/20261201T043300Z/`
- `cluster_analysis.json`（§1–§3 全量）/ `analysis_run.log`；`coldstart_measure.json` / `coldstart_run.log`。
- 独立核验：`INDEP_VERIFY_W67.md` / `indep_verify.json` / `indep_verify_w67.py`。
- 复现：`python execution/E12/w67_cluster_analysis.py --out <dir> --sims 2000`（9.7s）；`python execution/E12/w67_coldstart_measure.py --out <dir>`（~8s）。单脚本均 ≪5min。

**task_id 台账（rules-7-a §四）**：

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 中层 W67（本会话） | — | 本会话为被拉起方；由拉起方（主线程）捕获 | 分析 + 冷启动模块 + 本报告 | 不宣称闭合 |
| 独立核验叶 | `general` | `ses_dd1d430c5ffeUAa0GAC7S5ujwR` | `INDEP_VERIFY_W67.md` + `indep_verify.json` | 已完成（计数/结块/冷启动 diff=0，支持 R-a） |

**运行元数据**：`w67_cluster_analysis.py` runtime 9.68s（≤120s）；`w67_coldstart_measure.py` ~8s；DB `opencode-dev.db` 1.37 GB（本机快照）；seed=20261201；sims=2000；claim `model-conditional`。
