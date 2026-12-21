# W54 · 叶2（闭环收敛）NOTE — 三段交接 + 逐节点召回记录

> 角色：**执行叶**（叶2，W54 闭环收敛；不是中层）。
> claim：**model-conditional**（v3 耦合 latent-risk 崩溃模型，rho=0.5）——**不推真实世界 / 不宣称产品可用 / 不宣称 causal / 不宣称闭合**。三值标注，不伪绿。
> 工作区根：`D:\eureka_agent`。未起实例 / 未碰端口 / 共享面只读；未改 v2/v3 冻结物；未改 `w54/instrument.py`。

---

## 一、召回记录（逐节点；三项每次点名，未点名=未召回）

| # | 节点 | 召回（翁法罗斯之环 / TSL / lelouch） | 产物 / 证据落点 |
|---|------|-----------------------------|----------------|
| 1 | 检测 + 读契约 | ① **翁法罗斯之环 M4-ringofamphoreus**：我=叶2（执行叶），节点=检测，按 §一判不触发主持流程（无跨线修复），产物=任务边界确认；② **TSL cross-branch-coordination**：按 §十二 边界，本任务无跨支线协同项，仅守共享面只读；③ **lelouch G0**：按委派契约角色=执行叶，读 `references/leaf.md`，执行本叶闭合。 | 本 NOTE §一 |
| 2 | 器械自检 | ① 环：叶2，节点=自检，遵守只读复用器械；② TSL：共享面只读；③ lelouch：叶动作「保留可复算证据」，自检结论不替代 oracle。 | `smoke_w54.py` 复跑全绿（见 §二） |
| 3 | 实现 runner | ① 环：叶2，节点=实现；② TSL：只写 `w54/**` 与证据目录；③ lelouch：自建产物需可复算证据，不越级宣称。 | `w54/run_leaf2.py` |
| 4 | 红先证 | ① 环：叶2，节点=红先证；② TSL：产物落本叶证据目录；③ lelouch：**自审不算独立验证**，故 RED 必须实抛、GREEN 必须实过。 | `RED.log` / `GREEN.log` |
| 5 | 活跑采集 | ① 环：叶2，节点=活跑；② TSL：共享面只读、不重启；③ lelouch：叶闭合，记录种子/命令/耗时/RSS。 | 证据目录 `results.json` / `SUMMARY.md` / `command.txt` |
| 6 | 收尾交接 | ① 环：叶2，节点=交接（不越级宣称闭合）；② TSL：不代写他线锚点；③ lelouch：返回交付物+证据+未闭合项+回退点。 | 本 NOTE §三/§四 |

> 未向下委派任何节点（执行叶无下级），故无「向下传递召回块」条目；若后续转中层再拆叶，按 §三·补 重嵌召回块。

---

## 二、工程过程

1. **读原文**：`GROUP_CONTRACT.md`、`instrument.py`、`smoke_w54.py`；确认含自身打点语义（`loss_vector` 闭区间）、N_STEPS=48、CANVAS_SEED=20261127、rho=0.5。
2. **器械自检**：复跑 `smoke_w54.py` → loss_vector==loss_matrix=True；DP-vs-brute 全等；dense d=0 prot=1.0；X_hazard d=1 density≈0.31 prot≈0.65（与契约自检一致）。
3. **实现** `run_leaf2.py`（新增文件，不改冻结物）：
   - 闭环：`lambda_hat` 起步 = 常数 0.5（q0 粗）→ `calibrate_theta(λ̂,λ̂,d)` → 观测真实 v3 hazard 崩溃（每轮独立 seed）→ **逐核步 Beta** 更新 `α_i=1+cum_crash_i, β_i=1+(R_round*(r+1)-cum_crash_i), λ̂_i=α/(α+β)`。
   - q̂ 仅作参考记录（`q_ref.used_in_loop=false`），不进 q0、不进更新。
   - 保护率：固定 held-out crash（R_eval=500，每 tier 独立 seed）对每轮 placement 与 oracle placement 同矩阵评估；另记该轮观测样本保护率。
   - oracle-X：真实 hazard + `calibrate_theta(true,true,d)`，同一 held-out。
   - 收敛轮次：首次 `prot ≥ X%·oracle`，X∈{90,95,99}；oracle=0 标不可判定。
   - 反例检查：① round1 保护 ≥90% oracle（对 q 不敏感）；② MAE 未下降（<10% 降幅）= 不收敛。
   - 代码级 `_Watchdog` ≤300s（timer 硬退 + check 带内抛）+ finally 清理；记录 elapsed/RSS/种子/命令；JSON + SUMMARY.md；默认 `evidence\tasks\f38\f38b_w54_closedloop_<UTC>`。
   - 逐格/每轮核对打点数：`realized_ckpts` + `per_window_counts`，断言 `sum(per_window)==realized` 且 `density==realized/n`。
4. **红先证**（两跑制）：RED1/RED2 实测抛出 AssertionError；GREEN 实测通过。
5. **活跑**：`--tiers medium,low,high --d-targets 1,3,5 --rounds 8 --r-round 500 --r-eval 500`。

---

## 三、交接状态（三值）

- **本叶交付物**：已完成（runner + 证据目录 + NOTE）。
- **实验结论**：`status=completed`，`wall_ok=true`，elapsed=0.321s，rss_max=41.5MB。
- **闭合声明**：**不宣称闭合**——结论为 **model-conditional** 观测，非产品/因果/真实世界结论。交上层（group lead）复核裁决。

---

## 四、最终结果（证据目录 `modules/模块14_崔判官系统/tests/fixtures/f38b/f38b_w54_closedloop_20261127T150126Z/`）

固定口径：ROUNDS=8，R_round=500，R_eval=500，q0=0.5 const。以下 prot 均为 held-out 上 P(L≤d)。

| tier | d | oracle-X prot (density) | 首达 90/95/99% oracle 轮次 | 反例① q 不敏感 | 反例② MAE 是否收敛 | MAE(首→末) |
|---|---|---|---|---|---|---|
| medium | 1 | 0.6994 (0.333) | 1 / 1 / 2 | **是**(ratio 0.962) | 否（收敛） | 0.2023→0.0059（−97.1%） |
| medium | 3 | 0.5578 (0.125) | 1 / 1 / 1 | **是**(0.991) | 否（收敛） | 0.2023→0.0050（−97.5%） |
| medium | 5 | 0.5480 (0.083) | 1 / 2 / 2 | **是**(0.918) | 否（收敛） | 0.2023→0.0066（−96.7%） |
| low | 1 | 0.6681 (0.312) | 1 / 1 / 1 | **是**(1.027) | 否（收敛） | 0.2204→0.0068（−96.9%） |
| low | 3 | 0.5583 (0.125) | 1 / 1 / 2 | **是**(0.973) | 否（收敛） | 0.2204→0.0061（−97.2%） |
| low | 5 | 0.5415 (0.083) | 1 / 2 / 2 | **是**(0.938) | 否（收敛） | 0.2204→0.0057（−97.4%） |
| high | 1 | 0.6820 (0.312) | 1 / 1 / 2 | **是**(0.985) | 否（收敛） | 0.2464→0.0063（−97.5%） |
| high | 3 | 0.5699 (0.125) | 1 / 1 / 2 | **是**(0.971) | 否（收敛） | 0.2464→0.0052（−97.9%） |
| high | 5 | 0.5656 (0.083) | 2 / 2 / 2 | 否(0.890) | 否（收敛） | 0.2464→0.0056（−97.7%） |

**读法（如实）**
- λ̂ 收敛良好：逐核步 Beta 后 MAE 由 ≈0.20–0.25 降至 ≈0.005–0.007，Pearson 由 n/a（常数向量无方差）升至 ≈0.98–0.996；闭环更新**有效**。
- 反例① **普遍成立**（9 格中 8 格）：round1（q0=0.5 常数、spacing 型）保护已达 oracle 的 ≈0.92–1.03 倍。原因：v3 真实 hazard 较平（medium 0.186–0.421），placement 对 q 形状不敏感；故「闭环收敛」在这套模型下**主要价值在 λ̂ 校准**，而非「从坏起点救回保护率」。**不得**把它读成「闭环必要」。
- 部分轮次观测保护 > oracle-X（如 high d=3 round4–6）系 oracle 为同族阈值型 placement 的有限实现 + held-out 采样噪声，非上界违反；oracle 为「同 d 同 E[L] 标定的真实 hazard 参照」，不是全域上界。
- 反例② 全部**未触发**（MAE 显著下降），故不登记为「闭环失效」。

**逐格/每轮打点数核对**：9 格全部 `all_ckpt_recount_ok=true`、`density_equals_realized_over_n=true`（每轮 `realized_ckpts`、`per_window_counts` 已落 `results.json`）。

**红先证**
- RED1：`d=0` 非 dense（uniform p=0.5）保护=0.5080 ≠ 1 → **AssertionError 已抛** ✅
- RED2：`d=0` density=0 保护=0.0（不 >0） → **AssertionError 已抛** ✅
- GREEN：oracle-X d=1 prot=0.6980、d=3 prot=0.5583（∈[0,1]）；dense d=0 prot=1.0 ✅（另 loss_vector==loss_matrix sanity=True）
- 红先证用独立 crash 矩阵（R=300，seed=4248192566843624716），与主 held-out（R=500）不同。

---

## 五、未闭合项 / 观察 / 回退点

- **未闭合（交上层裁决）**：结论 model-conditional 的适用边界；反例①「q 不敏感」是否改变 W54 的叙事（本叶只如实登记，不改口径）。
- **器械观察（非闸门包）**：`instrument.threshold_place` 的 docstring 仍写「checkpoint 不保护自身」，但 `loss_vector` 已按 GROUP_CONTRACT 的**含自身**语义实现（dense d=0 prot=1 证实）。**行为正确、仅 docstring 陈旧**；未构成 bug，故**未改 instrument、未发闸门包**，仅登记备查。若上层认为需修文档，请另开变更。
- **种子/命令/RSS**：见 `command.txt` 与 `results.json.meta`；instrument sha256=`b67116e83097468538529437b43bc821d8d6f522c45357e3d6a03efea832675a`（未改动）。
- **回退点**：若复核要求换 R_round / 增加轮数，直接重跑本 runner（种子固定可复现）；如需删语义层须上层裁决，本叶不自行删墙。
