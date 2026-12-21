# F1_CORE_EVAL_W63 · 第一代 `ℱ₁(q)` 核心库 + 离线评估 + 稀疏性

> **任务**：W63（中层）· 实现 `ℱ₁(q)` 核心库 + 离线评估 + 稀疏性证明。
> **claim 上限**：`model-conditional`——只在声明的核库 trace 画布（`opencode-dev.db`，mtime 2026-11-27，1.37 GB）+ 声明的结构窗口内成立；**不外推真实世界**，**不宣称**产品可用 / 九成 / causal / 已闭合。
> **三值口径**：已确认 / 未闭合 / 当前不可判定。本文所有数字标注口径；未跑的标「未跑」，不可得的标「当前不可判定」。
> **召回**：`G0-zero-mask-meta-discipline-ritual`（已显式调用）＋ `M4-ringofamphoreus` ＋ TSL（`cross-branch-coordination`）逐字携带。
> **写面**：`modules/模块14_崔判官系统/cui/f1/**`、`modules/模块14_崔判官系统/tests/test_f1_*.py`、`execution/E12/F1_CORE_EVAL_W63.md`、`test_reports/f38/f38b_w63_f1core/**`。未改既有臂 / 冻结物 / `public/**`。
> **证据**：`test_reports/f38/f38b_w63_f1core/20261201T035423Z-primary/`（primary）＋ `-{noabort,H1,H3,H5}`（对照）；含 `INDEP_VERIFY.md`（独立核验）。**开发期直跑，非正式 MDLT 取证**（正式取证须经 `test_reports/_harness/test_entry_adapter.py`）。

---

## 0 · 一句话总账

- **接口**：按冻结契约实现（`F1Policy.p/observe/snapshot/load/VERSION`），`p` 为 O(1) 纯函数（无 IO），每次入口做泄漏断言。
- **数据**：从核 sqlite 可回放信号重建 **20430** 个 step 样本 / **7787** 会话，正样本率 **0.4734**（union，含 S5 abort）/ **0.4420**（仅 tool-fail）。
- **可学性**：held-out（按会话切分）**AUC 0.6428**、**ECE 0.0188**、**Brier 0.2261**、**前向斜率 1.124**——预测信号到达率**明显可学且基本校准**（model-conditional）。
- **稀疏性**：在 `W_win=整会话末端` 粗窗口下，`E[p]=0.4760 ≈ base_rate=0.4757`，即**此窗口下校准的 ℱ₁ 不稀疏**（诚实的否证）；稀疏随窗口收窄上升（H1 `E[p]=0.3323`）。**产品级稀疏性 = 当前不可判定**（需更细的 checkpoint-window close，本库快照不可重建）。
- **红先证**：8 对 RED/GREEN（含泄漏必抛断言），pytest **28 passed**。
- **独立核验**：AUC/Brier/ECE/slope 与数据集统计**逐位一致**，未发现夸大（`INDEP_VERIFY.md`）。

---

## 1 · 接口契约合规（冻结面未改）

契约源：`execution/E12/F1_SPEC.md §5/§5.2/§10`；接线组按此并行开发。实现文件：

| 文件 | 内容 |
|---|---|
| `cui/f1/policy.py` | `F1Policy`（`VERSION="f1-policy/1.0.0"`）＋ `BUCKET_SPEC` |
| `cui/f1/beta_bernoulli.py` | 分层 Beta-Bernoulli（spec §5 候选 A，`VERSION="f1-beta-bernoulli/1.0.0"`） |
| `cui/f1/features.py` | past-only 特征抽取 + 泄漏断言（复用 `cui_validation` 禁键集）＋ 离散分桶 |
| `cui/f1/calibration.py` | isotonic(PAV) / Platt / forward slope / ECE / Brier（离线诊断，不在核步路径） |
| `cui/f1/dataset.py` | 核库 → `(features_t, y_t)` 构造 + 统计 |
| `cui/f1/evaluate.py` | 会话切分、在线训练、指标、基线、消融、稀疏分解 |
| `cui/f1/run_offline_eval.py` | 串起来写 run-scoped 证据目录 |

**冻结接口逐条对拍**：

```
p(features: dict) -> float          # 分桶查表 + 闭式比值，O(1)；纯函数（不含 IO，不改状态）
observe(features, hit: bool)        # 一次观测一次 a/b 自增（学习线程调用，非核步路径）
snapshot() -> dict                  # version + bucket_spec + 估计器计数，可持久化
load(snap) -> None                  # 版本/bucket_spec 不符即 ValueError（不静默）
VERSION: str = "f1-policy/1.0.0"
```

- `p` 恒等映射 `p = q`（spec §5.2 第一代默认）；`q` 是**代理信号到达率**，不是灾概率。
- 分层收缩：`q = (a_k + κ·g) / (a_k+b_k+κ)`，`g=(g_a+prior_a)/(g_a+g_b+prior_a+prior_b)`；冷启动回退 `g`（初值 0.5）。`κ=20`、`λ=1`（无遗忘）。
- 桶维度 = `hist_fail_rate(4) × trailing_fail_run(4) × recent_retry_count(3) = 48`（train 命中 **42** 桶）——落在 spec「数十~数百桶」区间。

---

## 2 · 离线数据集（口径冻结 + 规模 + 分布）

**构建口径**（`dataset.py`）：

- **单位 t**：核循环的 `step-start` part（每模型步一次）。
- **窗口**：`W_win` = `t` 到该会话末（`session.terminal` close）。核库无中间 `session.idle` 帧，故取会话末端为唯一可观测 close（F1_SPEC §3.3 合法）。逐样本记 `K_type="W_win"`。
- **标签**：`y_t=1` iff 同会话 `(t, 会话末]` 内出现代理信号。使用的**可 step 对齐**可回放信号（W62B §3）：
  - `tool_fail` = S2（bash `exit≠0`）∪ S3（tool `state.status=="error"`）；
  - `abort` = S5（message `error.name=="MessageAbortedError"`，标在该消息最后一个 part）。
  - **排除**：S1（rollback journal）/ S6（public-deny）虽可回放但**不可 step 对齐**核会话时间线 → 不入 per-step 数据集（显式登记，非静默丢弃）。
- **特征（past-only，仅信号派生）**：`hist_fail_rate / trailing_fail_run / recent_retry_count / prior_step_failed / hist_len / n_prior_tool / time_since_last_fail_s`。**禁价值量**（bytes/edit_size 禁）与**禁未来**（泄漏即 `LeakageError`）。

**规模与正样本率（primary，含 abort）**：

| 指标 | 值 |
|---|---|
| 样本数 / 会话数 | 20430 / 7787（有 step-start；7928 会话中 141 无 step-start 被排除） |
| 正样本率 union / tool-only / abort | **0.4734** / **0.4420** / 0.2545 |
| 正样本近期类型（earliest future） | tool_fail **8902** / abort **770** |
| 有信号会话 / 无信号会话 | 5108 / 2679 |
| 每会话样本数 min/p50/p90/max | 1 / **1** / 5 / 395 |
| 会话内正样本数 min/p50/max | 0 / 1 / 374 |
| 特征均值 | hist_fail_rate 0.166 / trailing_run 0.703 / retry 0.595 / hist_len 38.6 |

> **诚实提示**：会话极短（p50=1 step），所以「整会话窗口」使**早期 step 极易 y=1**、且 `y_t` 在会话内**单调不增**。这不是 bug，是该窗口的固有结构，下文用消融与多窗口档位量化。

---

## 3 · 离线评估（按会话切分防泄漏）

- **切分**：`split_by_session`，per-session md5(seed:sid) 取 20% val。train 16547 / 6204 会话；val 3883 / 1583 会话；**train/val 会话不相交**（独立核验确认）。
- **训练**：`train_online` 按会话时序 `observe`（学习线程语义）。

**多档结果**（`run_offline_eval.py`，κ=20, λ=1, seed=20261201）：

| 档位 | pos_rate | AUC | ECE | Brier | 前向斜率 | E[p] |
|---|---|---|---|---|---|---|
| **W_win（+abort，primary）** | 0.4734 | **0.6428** | 0.0188 | 0.2261 | **1.124** | 0.4760 |
| W_win（tool-only） | 0.4420 | 0.6538 | 0.0267 | 0.2205 | 1.134 | 0.4444 |
| boundedH1（离线数值） | 0.3262 | 0.6426 | 0.0106 | 0.2036 | 1.053 | 0.3323 |
| boundedH3 | 0.4094 | **0.6831** | 0.0121 | 0.2088 | 1.016 | 0.4113 |
| boundedH5 | 0.4273 | 0.6653 | 0.0129 | 0.2167 | 0.991 | 0.4278 |

**对照（primary）**：

| 对照 | Brier | ECE | AUC |
|---|---|---|---|
| 常数边际基率（p=base 0.4757） | 0.2488 | 0.0122 | 0.5 |
| 均匀/stride 常数（p=固定点密度上限） | 0.5364 | — | 0.5 |
| **ℱ₁** | **0.2261** | **0.0188** | **0.6428** |

- **Brier skill vs 常数基率 = +9.13%**（>0，真实但不巨大）。
- **校准诊断**（**in-sample-on-val，仅诊断，不作泛化宣称**）：isotonic `ECE=0.0 / slope=1.0`；Platt `A=1.1904, B=-0.0254, slope=0.9949`。**可信的 held-out 校准是原始那组**：`ECE=0.0188、slope=1.124`（策略 train 后直接打 val；校准映射本身在 val 上拟合，故 iso/platt 偏乐观）。
- **消融（primary，held-out 单特征排序 AUC）**：`hist_len`（位置）**0.3600（<0.5，位置单独反向）**、`n_prior_tool` 0.3756、`hist_fail_rate` **0.5569**、`trailing_fail_run` **0.5885**。
  - **关键更正**：`W_win` 单调性会让「位置」单独预测**反向**（越靠后越无未来信号），故 ℱ₁ 的 0.643 **不是位置假象**，而来自失败历史/重试特征（单特征即 >0.55）。这是本报告对「AUC 是否被位置灌水」的诚实回答。

---

## 4 · 稀疏性：`总密度 = 固定点 + ℱ₁` 的分解（含诚实的粗窗口否证）

- **ℱ₁ 期望密度** `E[p]`（primary val）= **0.4760**（≈ base_rate 0.4757；差 2.5e-4）。
- **固定点密度** `d_fix`：**精确每会话固定点数 = 当前不可判定**（核库无每会话治理时点帧）。按两档假设给界：
  - `d_fix_low` = 1 固定点/会话（仅人类回合起点）→ **0.4077**；
  - `d_fix_high` = 5 固定点/会话（完整五时点回合）→ **2.0384**（>1，因会话平均仅 ~2.6 step，五时点假设对多数非治理会话无意义）。
- **分解**：`total_low = d_fix_low + E[p] = 0.8837`；`total_high = 2.5144`；`E[p]/d_fix_high = 0.23`。

**判定（三值）**：

- **粗窗口下 ℱ₁ 稀疏性 = 否证**：`E[p]≈base≈0.48`，等价于「几乎对一半 step 打点」——**不稀疏**。原因：`W_win=整会话`把 base rate 抬到 0.47。
- **稀疏随窗口收窄单调上升**：H1 `E[p]=0.3323` → H3 0.4113 → H5 0.4278 → W_win 0.4760；说明稀疏是**窗口宽度的函数**，而非策略常数。
- **产品级稀疏性 = 当前不可判定**：产品打点密度锚在更细的 `checkpoint window close`（producer 的 idle/凡可逆写窗口）与真实核步计数器上；本 DB 快照无法重建该细窗口。**不得**把这里的 `E[p]` 当作产品稀疏承诺。

> 结论口径：本代能把「预测信号到达率」做成**可学、可校准**（AUC/ECE/slope 已确认）；**不能**在本数据上宣称「稀疏防灾已成立」。稀疏性需要更细的结构窗口与产品核步计数器，属未闭合项。

---

## 5 · 红先证（pytest，8 对 RED/GREEN，28 passed）

`tests/test_f1_policy.py`、`test_f1_features_calibration.py`、`test_f1_dataset_eval.py`：

| # | 判据 | RED（期望会红） | GREEN（正向） |
|---|---|---|---|
| 1 | 泄漏真值键 `label` | `pytest.raises(LeakageError)` | 干净 dict 返回 [0,1] |
| 2 | 价值量键 `bytes`/`edit_size` | `pytest.raises(LeakageError)` | 干净 dict 通过 |
| 3 | 在线更新方向 | 反转更新的 `_BrokenInvertedUpdate` **必失败**同一谓词 | 真实策略命中后 q 上升 |
| 4 | 冷启动收缩 | 过自信 `_BrokenOverconfident` 返回 1.0 **必失败** | 未见桶落 (0,1) |
| 5 | snapshot 往返 | 版本不符 `ValueError` | 往返后 p 相等 |
| 6 | 尾随失败连击复位 | 不复位的累加器**必失败** | 成功后 `trailing_fail_run=0` |
| 7 | isotonic 单调 | 原始递减序列**非单调→断言失败** | PAV 拟合非降 |
| 8 | 前向斜率方向 | 反校准（1−p）**slope<0→断言失败** | 校准数据 slope>0.5 |

命令：`python -m pytest tests/test_f1_policy.py tests/test_f1_features_calibration.py tests/test_f1_dataset_eval.py -q` → **28 passed**。

---

## 6 · 独立核验（G0 独立核对段）

- 由**独立叶**（不同 agent，自写代码，消费 `val_predictions.jsonl` + 自写 SQL 直读核库）复算，未复用被审方评估函数。
- 结果：AUC/Brier/ECE/slope **逐位一致**（差 0；n_val=3883, pos_rate=0.4636）；step-start 20430、会话 7787、pos_union 0.4734、tool_only 0.4420、abort 0.2545、sessions_with_signal 5108 **全部一致**；泄漏红先证成立；`hist_len_position_auc=0.3600 (<0.5)`、`E_p≈base` **属实**；4 档对照 diff=0；train/val 结构不相交。
- three-valued：**通过复核**——未发现数字被夸大或错误。报告：`test_reports/.../20261201T035423Z-primary/INDEP_VERIFY.md`。
- 局限（已登记）：`p` 本身未独立重产（消费预测，未重跑在线训练）；train 侧未逐行枚举（结构不相交已证）。

---

## 7 · 诚实边界：这些数字能推到哪、不能推到哪

**能说（model-conditional）**：

- 在**本核库 trace 画布**与 `W_win` 声明下，「代理信号到达率」**可学**：held-out AUC **0.643 > 0.5**，且信号来自失败历史/重试（非位置假象）。
- 该信号估计**基本校准**：held-out ECE **0.019**、前向斜率 **1.12**；Brier 优于常数基率 **~9%**。
- `ℱ₁` 的 `p` 满足冻结接口、O(1) 纯函数、泄漏受断言保护、可持久化复现。

**不能说**：

- **产品稀疏性 / 防灾 / 九成 / causal**：本数据粗窗口下 `E[p]≈0.47` **否证稀疏**；产品细窗口不可得 → 产品稀疏性**当前不可判定**。
- **外推真实世界**：数据是单机核库快照（8531 会话、mtime 2026-11-27），非真实灾分布；信号含噪（S5 abort 混入系统/引擎终止；tool-fail 多为模型自纠正常路径）。
- **产品核步 = 本数据 step**：本数据集单位是 `step-start`；产品计数器只对「已完成可逆写」+1，密度分母不同（F1_SPEC §9-1 未实测）。
- **S1/S6 未纳入**：rollback/public-deny 不可 step 对齐，本数据集不含；不得据此声称覆盖全部六类信号。
- **isotonic ECE=0.0 不作泛化**：那是 val 内拟合的诊断，非 held-out。

**结构性风险（未闭合）**：

- 会话极短（p50=1 step/session），长会话样本稀缺（max 395）→ 长程 regime 欠采样。
- `W_win=整会话` 使标签单调；本报告已用位置消融（<0.5）证明 AUC 非位置灌水，但窗口本身仍是粗代理。

---

## 8 · 未闭合 / 复用入口 / 台账

**未闭合（不宣称闭合）**：

- 产品级稀疏性：需 finer `checkpoint window close` + 产品核步计数器（**当前不可判定**）。
- 真值窗完整性：T1 回合键未闭合，`W_turn`/回合起点本代不启用（默认 `W_win`）。
- S1/S6 per-step 对齐：需埋点（W62B §2 A/L），本代排除。
- 正式 MDLT 取证：本次为**开发期直跑**，非 `test_entry_adapter` 正式证据。

**复用入口**：

```
python modules/模块14_崔判官系统/cui/f1/run_offline_eval.py --out <dir>            # W_win 默认
python modules/模块14_崔判官系统/cui/f1/run_offline_eval.py --horizon-steps 3 ...  # 离线细窗口
python -m pytest modules/模块14_崔判官系统/tests/test_f1_*.py -q
python -c "from cui.f1.policy import F1Policy; ..."   # 接线组按冻结接口调用
```

**task_id 台账（rules-7-a §四）**：

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 中层 W63（本会话） | — | 由拉起方（主线程）捕获 | 核心库 + 数据集 + 评估 + 本报告 | 不宣称闭合 |
| 独立核验叶 | general | `ses_dd1f97c2effekNvlZ7eQCH1AMQ` | `INDEP_VERIFY.md` | 已完成（通过复核） |

**运行元数据（primary）**：build 4.66s / evaluate 0.30s / total 5.03s（单脚本 << 5min）；κ=20, λ=1, seed=20261201, val_frac=0.2。
