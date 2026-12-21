# W54 叶1 · 密度-保护前沿 —— NOTE（三段交接 + 召回记录）

> 角色：**叶1（执行叶）**，W54「策略 X 的密度-保护前沿与闭环收敛」之**前沿计算**支叶。
> claim：**model-conditional**（v3 `hazard_v3`，rho=0.5；tier low/medium/high）；**不推真实世界 / 不宣称 causal / 不宣称产品可用 / 不宣称闭合**。三值标注，不伪绿。
> 器械：`bench/f38b/v2/w54/instrument.py`（**未修改**）；runner：`bench/f38b/v2/w54/run_leaf1.py`。

---

## 〇、强制召回记录（翁法罗斯之环 + 石心十人 + lelouch，逐节点点名）

> 召回块要求：每个节点显式点名三项，未点名=未召回。以下为本叶执行全程的召回记录（我是谁+节点+卡/条款+产物+证据落点）。

| 节点 | 三项召回（点名） | 本节点产物 | 证据落点 |
|---|---|---|---|
| **1 检测 / 备锚** | ① 翁法罗斯之环(M4)=叶只读执行、不建层不改他线；② 石心十人(TSL)=共享面只读、不起实例/不碰端口、不改 v2/v3 冻结物；③ lelouch(G0)=leaf 角色、自建结论需独立复核 | 确认叶角色、读完 GROUP_CONTRACT/instrument/smoke 原文 | 本 NOTE + 会话 |
| **2 驱动(drive)** | ① M4=本叶自闭合；② TSL=只读 instrument、写自域 runner；③ G0=按叶闭合执行、不越级 | `run_leaf1.py` 实现 + smoke 复跑 ok | runner 源 + `result.json` |
| **3 判定(judge)** | ① M4=仅本线判定；② TSL=发现器械/口径不一致→返回闸门包不静默改口径；③ G0=红先证两跑、自算数字待独立复核 | 红先证 RED1/RED2 raised + GREEN pass；DP 不一致标红；前沿/前沿表/Pareto/配对 CI | `SUMMARY.md` / `result.json` |
| **4 收口(closeout)** | ① M4=叶交付不宣称全局闭合；② TSL=共享面只读未越权；③ G0=三值交接、请求独立盲复算 | 证据目录 + 本 NOTE + 闸门包（DP 不变式） | 见 §三/§四 |

三项每次均点名；未向任何下级委派（本叶无下级，故无下级召回块传递）。

---

## 一、工程过程（已完成哪些，按顺序）

1. **读原文**：`GROUP_CONTRACT.md`（组级冻结口径）、`instrument.py`（唯一共享器械）、`smoke_w54.py`（用法/自检）。
2. **器械自检复跑**：`python .../w54/smoke_w54.py` → 全部 `ok=True`（loss_vector==loss_matrix；DP inclusive 对 n=8 brute 全等；稠密 d=0 保护=1；d=1 density≈0.31 得 prot≈0.65，与契约一致）。
3. **实现 runner** `run_leaf1.py`：
   - `build_session(base)` + `fit_qhat(base)` + `q_by_step`；每 tier 生成一次 `crash_matrix(R=500, seed=20261127)`，**全实验（该 tier 内）复用同一 crash_matrix（common random numbers）**。
   - 6 策略前沿：dense / uniform-k / X_hazard / X_q_tilt(γ=1) / oracle_placement / spacing_blind。
   - X_hazard：θ 网格 ≥12 点（用目标密度反解 theta，覆盖 ~0.021→1.0）→ `threshold_place`→`eval_det`；另对每个 d 用 `calibrate_theta(q,q,d)` 得 E[L]=d 标定点。
   - 逐格核对打点数；达到 0.90/0.95 所需密度表；Pareto 前沿；X_hazard vs uniform 同密度事件级配对 bootstrap（B=2000, 95% CI）。
   - 红先证（两跑制，RED1/RED2/GREEN）；代码级 `_Watchdog(≤300s)`；记录 elapsed/RSS/种子/命令；落 `result.json` + `SUMMARY.md`。
4. **红先证修正**：首版把 DP 失败逐格写进 anomalies（212 条噪声）；改为**结构化 `verification.dp_invariant`**（逐格红 + 汇总），顶层 anomalies 收敛为 6 条摘要。数字不变（种子确定）。
5. **实跑**：`status=completed`、`wall_ok=True`、`elapsed≈2.84s`、`RSS≈47.5MB`、`EXIT=0`。

---

## 二、交接状态（三值）

| 项 | 三值 | 说明 |
|---|---|---|
| 前沿点估计 + Wilson 95% | **已闭合（本叶交付范围内）** | 3 tier × 6 策略 × 5 d，全部落 `result.json`/`SUMMARY.md` |
| “达到 0.90/0.95 所需密度”表 | **已闭合（本叶交付范围内）** | 6 策略 × 5 d × 3 tier |
| Pareto 前沿 | **已闭合（本叶交付范围内）** | 每 tier × d 非支配集 |
| X_hazard vs uniform 同密度 + CI | **已闭合（本叶交付范围内）** | 配对 bootstrap 95% CI，B=2000 |
| 红先证两跑（RED1/RED2 raised + GREEN pass） | **已闭合** | RED1 raised(prot 0.52)、RED2 raised(0.0)、GREEN passed |
| 逐格打点数核对（DP 断言 realized==C） | **当前不可判定（待 group lead 裁决）** | **不变式对饱和格不成立**（见 §四 闸门包）；非我的口径可单方裁定 |
| 自建 runner 结论的独立盲复算 | **未证实（待外置）** | 自审不算独立验证；建议 group lead/叶2 或独立叶盲复算 |
| 闭环收敛 | **当前不可判定** | 属叶2 范围，不在本叶 |

---

## 三、最终结果（摘要）

**证据目录（权威）**：
`D:\eureka_agent\modules\模块14_崔判官系统\tests\fixtures\f38b\f38b_w54_frontier_20261127T150530Z\`
- `result.json`（全量结构，含 seeds / red_first_proof / verification / pareto / hazard_vs_uniform）
- `SUMMARY.md`（人读表：同密度对比 / 所需密度表 / Pareto / 打点数核对）

**关键数字（X_hazard vs uniform-k 同密度，配对 bootstrap diff=prot_xh−prot_uniform）**：

| tier | d=1 rho/prot_xh/prot_uniform/diff | d=3 rho/prot_xh/prot_uniform/diff |
|---|---|---|
| low | 0.312 / 0.645 / 0.544 / **+0.102** [+0.086,+0.118] | 0.125 / 0.558 / 0.449 / **+0.109** [+0.093,+0.126] |
| medium | 0.312 / 0.643 / 0.538 / **+0.105** [+0.089,+0.121] | 0.125 / 0.544 / 0.453 / **+0.091** [+0.075,+0.107] |
| high | 0.312 / 0.643 / 0.534 / **+0.109** [+0.092,+0.126] | 0.125 / 0.547 / 0.450 / **+0.097** [+0.080,+0.115] |

- d=1..5：X_hazard 显著优于 uniform（CI 不含 0，diff≈+0.09~+0.11）。
- **d=10：优势消失**（diff≈+0.005~+0.014，CI 基本含 0）——极稀密度（~0.042）下二者无显著差。

**“达到 90%/95% 所需密度”（d=1，代表 tier=medium）**：uniform 0.698/0.782；x_hazard 0.554/0.610；x_q_tilt 0.583/0.638；oracle 0.419/0.460；spacing 0.438/0.469；dense 1.0/1.0。（x_hazard 在 q 类策略中最省；oracle/spacing 因知结构/hazard 最省。）

**Pareto 前沿成员（tier=medium，代表 d=1）**：x_q_tilt(低密度端)、oracle_placement(中段多点为支配者)、x_hazard(0.188,0.399)、uniform(0.102,0.211)、终点 oracle/spacing(0.5,1.0)。详见 `SUMMARY.md`。

---

## 四、闸门包：DP 不变式 `realised == C` 在饱和格不成立（需 group lead 裁决）

> 叶纪律：发现器械/口径不一致 → 返回闸门包（证据+复现+选项），**不静默改口径**。本叶**未改** `instrument.py`，也未在 runner 里偷偷强制 exact-C；按任务要求“任何不一致标红并说明”。

**现象**：`GROUP_CONTRACT §2` 断言“DP 格断言 `realised == C`”。但冻结器械 `instrument._dp_inclusive` 的 DP 返回**至多 C 个**点：当用少于 C 个点即可达成**满覆盖（protection=1.0）**时，它返回 `best_m < C`，故 `realised < C`。

**证据**（`result.json → tiers.<tier>.verification.dp_invariant`）：
- low 68/120 格、medium 67/120、high 68/120 出现 `realised != C`；
- **`fail_cells_all_full_protection=True`**：**所有**不一致格的 protection 均 = 1.0；
- 分 d 失败数：low `{1:8,2:12,3:14,5:15,10:19}`（d 越大越易饱和）。

**关键结论**：不一致**只发生在已经满保护（prot=1.0）的饱和格**；在 **protection<1 的区域 `realised==C` 恒成立**，故 **亚满前沿未受污染**。此时 `density=realised/n` 恰是“达成满保护所需的**最小**密度”，语义诚实。

**最小复现**（tier=low, oracle, d=10, grid=0.30）：`C=max(1,min(48,round(0.3*48)))=14`，`oracle_place(haz,48,14,10).sum()==9`（<14），但 `eval_det(...,(10,))[10].point==1.0`。
**填充不变性验证**：对上述几格把放置补到 exact C，重算 protection，**delta=0.0**（覆盖已饱和），即“强制 exact-C 不改保护”。

**选项（呈 group lead）**：
- **A（当前采用，保守）**：接受 `density=realised/n`，把不变式解读为 DP 用 **≤C**；亚满前沿不受影响，饱和格记录最小满保护密度。**已实装**。
- **B（对齐契约字面）**：在 `run_leaf1.py` 内对 DP 结果补冗余填充至 exact C（**不改 instrument.py**；已证 protection 不变 delta=0），使 oracle/spacing 的密度轴 == 网格 g，与 uniform 在**同预算**下可比。需 group lead 认定此口径可接受。
- **C（视为器械 bug 修器械）**：修改 `_dp_inclusive` 强制恰好 `ceff` 点——**超出本叶权限**（不得改 instrument.py），须 group lead/器械 owner 决策。

> 本叶**默认不选 B/C**：二者改变实验口径/器械，须 group lead 裁决后按同一 `task_id` 续接。选 A 时交付即当前证据。

**另：qtilt 饱和（informational，非 bug）**：`qtilt_p` 把 p clip 到 [0,1]，高密度目标（0.8/0.9/1.0）实际 realised≈0.65/0.68/0.69，为策略自身上界，已在 `verification.qtilt_saturation` 记录。

---

## 五、未闭合项 / 接续入口

- **未闭合**：DP 不变式口径（§四 闸门包，待 group lead 选 A/B/C）；自建 runner 的独立盲复算（建议外置）。
- **接续入口**：group lead 裁决 §四 选项后，(A) 直接引用本证据目录；(B) 在同一 runner 增加“事件填充至 exact C”路径并复跑（≤5min）；(C) 器械 owner 改 DP 后本 runner 无需改。

## 六、命令 / 种子（可复算）

- 命令：`python "D:\eureka_agent\modules\模块14_崔判官系统\bench\f38b\v2\w54\run_leaf1.py" --base "D:\eureka_agent\evidence\tasks\f38" --out "<UTC dir>"`
- 种子：`canvas_seed=20261127`、`crash_seed=20261127`、`rho=0.5`、`R_mc=500`、`bootstrap_B=2000`、`n_steps=48`、`session_id=w54syn_48_20261127_S3`。
- 结果：`status=completed`、`wall_ok=True`、`elapsed≈2.84s`、`RSS≈47.5MB`。
