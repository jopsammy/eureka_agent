# f38-b W4 · 独立复核报告（独立复核叶 · 只读批判性核对）

> **角色**：独立复核叶（同一会话，独立于执行组）。**不做**实现、修复、裁定、宣称闭合。
> **对象**：`test_reports/f38/f38b_w4_smoke_20261124T142955Z/`、`test_reports/f38/f38b_w4_verify_20261124T143120Z/`、`modules/模块14_崔判官系统/tests/test_f38b_smoke_discriminator.py`、`modules/模块14_崔判官系统/bench/f38b/smoke_outcome.py`、`modules/模块14_崔判官系统/bench/f38b/fixture.py`、`.trae/.../GROUP_CONTRACT.md §4.1`、`.trae/.../E2/J_FROZEN.md`、旧 W3 run `142500Z`/`141618Z`。
> **写面**：本文件（唯一）。未改 `.trae/**`、`modules/**`、`public/**`、`current-note.md`；未调用 `question`。
> **claim 上限**：本报告只判"红先证 / 度量忠实 / 数字 / 区分力 / 顺序残留 / 风险"，**不**构成产品结论 / G3 / 策略有效 / 九成 / causal。
> **生成时间（UTC）**：2026-11-24T14:35:24Z

---

## §0 召回记录（每节点点名；未点名 = 未召回）

> 我是谁：**独立复核叶**（同一会话，上级链指定为叶；不建代表、不主持协商、不裁定、不宣称闭合、不升格中层）。本任务未向下委派。

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL=cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） | 产物/证据落点 |
|---|---|---|---|---|
| N1 读入 | 叶：只读 + 只写自身写面；不代执行组表态 | 卡4 只读供料叶：I-1 锚点先行（J/GROUP_CONTRACT/report/adapter）；无涉争面 | 叶：判闭合/接口/验收；"自己算的不算独立验证"⇒ 从零重算 | 本文件头 + §1 |
| N2 复算 | 只读复算，不自闭合 | 证据带路径；不改 trace/产品 | 多来源核对 → 先复算再判 | §2 / §3 |
| N3 区分力/红线 | 给判据与三值；不宣称 G3 | 逐条判据；git 无基线处标"不可判定" | 结论交 group lead 复核 | §4 / §5 |
| N4 收口 | 交回：不宣称 G2–G7/全局闭合 | I-7 各锚其锚 | 叶：交付物+证据+未闭合+回退 | §6 / §7 |

---

## §1 依据条款（只读）

- `J_FROZEN.md` body SHA 复算 = `sha256:4d78a70f3cd79650f33ee750df5792a13cfcae83f4cb6c25f2ca9f4dd27de571`（**与声明一致，冻结 body 未被改**；mtime 13:54:59Z）。
- `GROUP_CONTRACT §4.1`（mtime **14:22:57Z**）新增 `d_w`/可用安全点定义。
- `fixture.py`（mtime **14:26:43Z**）——**W3 6 窗 → W4 8 窗 / 32 步，成功写相位 1/2/3，含「无成功写窗口」**（被改）。
- `smoke_outcome.py`（mtime 14:29:50Z）新 `is_d_usable` + `_legacy_eligible`（旧逻辑副本）+ `ARM_SPECS`（新增 S2@k=1）。
- 运行：W4 smoke `20261124T142955Z`（adapter run_id `20261124T142955Z_15436`，started 14:29:55Z）；W4 verify `20261124T143120Z`（run_id `20261124T143120Z_25348`）。
- 旧 W3：`142500Z`（mtime 14:17:22Z）、`141618Z`（14:16:19Z）仍在，mtime 未变。

复算方法：独立 Python 从 `fixture_trace.jsonl` 实际行**从零重实现** fixture→arms→inject→`is_d_usable` 口径→Wilson→配对 bootstrap→density/cost，与 `report.json` 逐项比对；另做「新度量 × 旧夹具」隔离实验；实跑 `unittest`。

---

## §2 Q1｜红先证是否真"能红"

**结论：成立（能红，结构必然）。** 三值 = **成立**（附 1 条局限）。

1. **legacy 是否忠实副本**：`_legacy_eligible`（smoke_outcome.py L313-327）与 W3 旧 `_eligible`（W3 代码 `before=(w_s<fault_ord) or (w_s==fault_ord and seq<inject_seq); within_d=(fault_ord-w_s)<=d`）**逻辑逐字一致**；`_legacy_eval_coverage` 只用 `_safe`（counted∧verified）+ `_legacy_eligible` 复现旧 A/B/C。**忠实**（复现"任意全局更早 window-close（跨会话/前窗）都算"的旧口径）。
2. **RED 结构必然失败**：最小跨会话夹具（A w1 close seq2 counted；B w1 内部灾点 seq4）下，legacy 的 `fault_ord`=B w1、A w1 close 的 `w_s`<fault_ord 且 `within_d=1≤d=1` ⇒ **legacy 结构上=1.0**，故断言 `legacy==0.0` **必然 AssertionError**（非数据偶然）。
3. **GREEN 结构必然通过**：NEW 规则同会话 ⇒ A 点（sid_A）不可用；B w1 close seq5 晚于灾点 ⇒ 非"严格更早" ⇒ **new 结构上=0.0**。
4. **"两边调同一新函数"假红？无**：legacy 走 `_legacy_eligible`/`_legacy_eval_coverage`，NEW 走 `is_d_usable`/`eval_trial` —— **不同函数**，不构成假红。
5. **实跑 unittest**（`cd modules/模块14_崔判官系统/tests; python -m unittest test_f38b_smoke_discriminator -v`）：**Ran 7 tests … OK**（7/7 通过，含 `test_red_legacy_assertion_fails` / `test_green_new_matches_analytic_zero` / `test_fixture_probe_new_zero_legacy_one`）。
6. **局限**：RED 是「**旧规则 vs 解析真值**」的 red（证明旧规则错），**不是**「对 NEW 实现做变异体以证能红」。NEW 谓词的负例（跨会话/uncounted/after-fault）由 `TestCoverageDistanceRule` 的 `assertFalse` 承担（green 方向的负例），未做新实现变异体 red。故 red-first 满足 §7「RED=期望AssertionError」字面，但强度弱于变异体 red。

---

## §3 Q2｜距离度量是否忠实于 J（有无偷放宽/收紧）

**J_FROZEN 原文定义句（逐字抄）**：
- §J.6（L82）：「覆盖判据按 **`d ∈ {1,2,5,10}` 逐档矩阵**评估，**不写单一 d**；每档独立报告 `coverage@loss(d)` 的 Wilson 95% 下界。」§J.6（L86）：「`d=1` 与 `d=10` 结果差异巨大，混用即口径漂移（禁止）。」
- §J.7（L90）：「成功（per-d）：存在 `π* ∈ 𝒟` 使在声明档 `d` 上 `coverage@loss(π*, d)` 的 **Wilson 95% 下界 ≥ C_min(0.90)**…」

> **关键事实**：`J_FROZEN.md` **全文并无** "同一会话、`d_w` 单位、严格早于、`d=0`" 的文字定义；它只给「loss 窗口 d 逐档 + Wilson 下界」。上述四项全部来自 **`GROUP_CONTRACT §4.1`**（其自称"J 忠实定义"）。

**§4.1 与 J 逐条比对（实现 `is_d_usable`）**：

| §4.1 约束 | 实现（L290-305） | 相对 J | 放宽/收紧 |
|---|---|---|---|
| ① 同会话 `r.session_id==s_f` | 有 | J 无字面 | **收紧**（排除跨会话） |
| ② counted∧verified（注入后） | 有 | J 隐含（安全点=可用） | 忠实 |
| ③ 严格早于 `(wi,seq)<(w_f,seq_f)` | 有 | J 隐含（灾前） | 忠实/收紧 |
| ④ `d_w≤d`，`d_w=w_f-r.wi`（同窗=0） | 有 | J 只给 `d` 逐档，无 `d_w` 单位 | **定义性新增** |

- **是否偷放宽？无**——四项均为**收紧/界定**，无一放宽。
- **是否引入定义外约束？是（收紧型新增）**：`同会话` + `d_w=整窗丢失` + `d=0 合法` 是 §4.1 的**新增界定**，非 J 字面已有。作为物理解释（跨会话不可回滚）可辩护，但「J 忠实」是**执行组自宣的解释**，不是从 J 文本直接推出。
- **`d_w` 单位自洽性**：`d=1` ⇒ 上一窗 close（`d_w=1`）**可用**（`1≤1`）；`d=0` ⇒ 上一窗 close（`d_w≥1`）**不可用**；同窗灾前点 `d_w=0` 可用。与「d=整窗丢失」口径一致（用 `≤` 而非 `<`，与 §4.1 文本 `d_w≤d` 一致）。**无矛盾**。
- **`d=0` 处理自洽**：单元测试 `test_previous_window_close_not_usable_at_d0` / `test_same_window_earlier_is_d0_usable` 均通过。**自洽**。

**三值：实现忠实于 §4.1 定义（无放宽）；但"§4.1 = J 忠实"是执行组的解释性新增（收紧型），J 字面未载——需 group lead/人类确认该解释，不能仅凭执行组自宣。**

---

## §4 Q3｜新数字复算（结论：**全一致**）

独立从零重算 vs `report.json`：**coverage / Wilson / false_protection / A·B·C / 配对 bootstrap / density / cost 全部 0 处不一致**；`strict_better_both = 17/20` 复算一致。

关键复算表（报告值 / 我的值 / 一致）：

| arm | d | 灾 | 报告 cov / Wilson / fp / A·B·C | 我的 cov / Wilson / fp / A·B·C | 一致 |
|---|---:|---|---|---|---|
| S0 | 1 | crash | 0.285714 / 0.138139 / 0.357143 / 6·6·6 | 同 | ✔ |
| S0 | 2 | crash | 0.714286 / 0.500436 / 0.357143 / 15·15·15 | 同 | ✔ |
| S2@k=1 | 1 | crash | 0.714286 / 0.500436 / 0.285714 / 15·15·15 | 同 | ✔ |
| S2@k=3 | 1 | crash | 0.0 / 0.0 / 0.5 / 0·0·0 | 同 | ✔ |
| S3 | 1 | crash | 0.380952 / 0.207510 / 0.325397 / 8·8·8 | 同 | ✔ |
| oracle | 1 | crash | 1.0 / 0.845361 / 0.268398 / 21·21·21 | 同 | ✔ |
| oracle | 1 | storage_window | 0.714286 / 0.500436 / 0.147186 / 21·15·15 | 同 | ✔ |
| S0 | 1 | storage_window | 0.285714 / 0.138139 / 0.142857 / 6·6·6 | 同 | ✔ |

臂级 density / cost（报告 / 我的 / 一致）：S0 0.0·24.0 ✔；S2@k=1 3.0·24.0 ✔；S2@k=3 0.0·24.0 ✔；S3 0.0·20.0 ✔；oracle 3.125·24.0 ✔；random 0.0·20.0 ✔。
配对 bootstrap：Δ(o−r)/CI 与 Δ(o−s0)/CI 逐格一致；strict_better_both = **17/20**（3 个 storage_window 格 oracle=S0=0.7143 ⇒ Δ(o−s0)=0 不合格）。smoke 与 verify 两次报告除 `run_meta` **逐字相同**（确定性）。

**三值：一致（已闭合，数字无算错）。**

---

## §5 Q4｜区分力是"真恢复"还是"造出来的"

**判定：造出来的（更准确：metric 真被修，但"§5 显著区分"由【改夹具】制造；而 §4.1 明禁改夹具）。**

证据（隔离实验，全在 NEW 度量下）：

| 场景 | S0 | oracle | Δ(o−s0) | Δ 的配对 bootstrap 95% CI | §5 strict(CI[0]>0)? |
|---|---:|---:|---:|---|---|
| **旧 W3 夹具（24步）+ 新度量**，crash，d=1 | 0.7143 | 0.8571 | 0.1429 | **[0.0, 0.4286]** | **否（下限=0）** |
| 旧 W3 夹具 + 新度量，d=2/5/10 | 0.7143 | 0.8571 | 0.1429 | [0.0, 0.4286] | 否 |
| **新 W4 夹具（32步）+ 新度量**，crash，d=1 | 0.2857 | 1.0000 | **0.7143** | [0.238, 0.619] | **是** |
| 新 W4 夹具 + 新度量，d=2/5/10 | 0.7143 | 1.0000 | 0.2857 | [0.095, 0.476] | 是 |

- **metric 修复是真**：旧夹具上 S0 由 W3 的 1.0 降至 0.7143、oracle 0.8571（**点估计 tie 已破**），跨会话泄漏确被消除。
- **但 metric 修复非充分**：旧夹具 + 新度量下 Δ(o−s0)=0.1429，**CI 下限=0.0 ⇒ 按 §5 硬判据"Δcoverage 95% CI 下界 > 0"仍不成立**（仅 1/7 配对差，bootstrap 有 ~34% 重采样为 0）。
- **§5 显著区分只在改夹具后出现**：W4 把 6 窗改为 8 窗、加入「无成功写窗口」（A w2、B w2）与「会话首窗内部灾点」（inject 3→A w1、18→B w1），使 d=1 的 S0 骤降至 0.2857、Δ=0.7143、CI[0.238,0.619]>0。
- **oracle 侧是否被"只让 S0 吃亏"**：oracle 的 1.0 来自其**定义本身**（`arm_oracle` 每步 `emit=True`＝理想化全密度+完美回滚，正对照上界），**不是**夹具给 oracle"专属已知位置"；任何人拿到 oracle 定义都恒有预灾点。所以 oracle=1.0 属**定义必然**（这点公平）。真正被夹具操控的是 **S0 的洞**（无成功写窗口 + 首窗灾点）——它们使 S0<1，且这正是 §4.1 禁止的"改夹具"。
- **公平性反证**：oracle 在 `storage_window` 也只有 0.7143（整窗被毁），并非全程 1.0——说明结果不是"oracle 全胜"的人为造神，而是真实失效模式；但 §5 的"oracle 严格优于 S0"仍是 17/20（3 个 storage_window 格 tie）。

**缺什么才算"真恢复"**：应在**不改夹具**的前提下（即保留旧 W3 夹具或先冻结一份夹具再修度量），用**足够配对样本/更多灾点**让 metric 修复自身产生 CI[0]>0；或在 §4.1 中**显式授权**改夹具并说明为何不构成"为出显著性改夹具"。当前做法两头都不满足。

**三值：造出来的**（metric 修复真但只破点估计 tie；§5 显著区分由禁用性改夹具驱动）。

---

## §6 Q5｜顺序与残留核对

| 项 | 结论 | 证据 |
|---|---|---|
| 新 smoke 是否在 J 冻结之后 | **是** | J 冻结 13:54:53Z；W4 smoke started 14:29:55Z；§4.1 14:22:57Z；fixture 14:26:43Z；run 14:29:55Z。 |
| 是否走 `test_entry_adapter.py` | **是（但非正式 MDLT）** | 两 run 均有 `adapter/summary.json` + P0–P3 phases + `result.json` + `orphans=0` + exit 0。**`mdlt_gate="off"`、`manifest=null`** ⇒ 按 `rules-MDLT §四-4` **不是正式 MDLT 证据**，仅 screening；报告亦标 `product_conclusion=NOT_RUN`/`instrument-screening`。**"off" 标注诚实但含义须读作"非正式证据"**。 |
| 目录名时间 vs 内部记录 | **已修（一致）** | W4 smoke 目录 `...T142955Z` == run_id `20261124T142955Z_15436` == generated 14:29:56Z；verify `...T143120Z`==run_id `143120Z_25348`。W3 的 14:25 vs 14:17 问题**不再出现**。 |
| 旧 run 是否被删/覆盖 | **未删（保留）** | `f38b_w3_smoke_20261124T141618Z`（mtime 14:16:19Z）/`...T142500Z`（14:17:22Z）目录与文件仍在，mtime 未变；W4 report 以 `SUPERSEDED-BY-W4` 标注取代（不删）。 |

**三值：满足（顺序/目录/旧 run 均正确；唯 `mdlt_gate=off` 只能算 screening 证据，非正式 MDLT）。**

---

## §7 Q6｜最重要剩余风险 + 最可能自欺之处

**#1（最重要）：为恢复区分力而【改夹具】，而 §4.1 明文禁止改夹具——§5 级显著区分实为改夹具所造，却被表述为"metric 修复恢复区分力"。**
- 证据链：① `GROUP_CONTRACT §4.1`（mtime **14:22:57Z**）逐字写「**不得为出显著性改 `d` 或夹具（只允许按本定义修正实现）**」；② `fixture.py` 在 **14:26:43Z**（§4.1 之后 3.7 分钟）被改成 8 窗/32 步/含无成功写窗/首窗灾点；③ 隔离实验：旧夹具 + 新度量 Δ(o−s0)=0.1429、**CI 下限=0**（§5 不成立）；新夹具 d=1 Δ=0.7143、CI[0.238,0.619]（§5 成立）。⇒ 满足 §5 的区分力**只在新夹具上出现**。
- 自欺点：把「改夹具让 S0 多出洞」包装成「修复实现恢复 headroom」；caveat 只说「not by changing any threshold」（确实没改阈值），却回避「改了夹具」这一 §4.1 明令。
- **次位**：`oracle>S0` 部分是**定义必然**（oracle 每步 `emit=True`＝理想完美回滚上界），故"区分力恢复"含同义反复成分；且 §5 硬判据未全过（**17/20**，3 个 storage_window 格 oracle=S0 平）。
- **三位**：`random` 与 `S3` 决策逐字同（同一 `rng.sample`/target，仅 propensity 异）⇒ `random` 是 S3 的同密度别名，**非独立阴性对照**（报告已诚实标注，但 §5 的"oracle 严格优于 random"对 S3 无独立意义）。
- **四位**：`mdlt_gate=off` ⇒ 非正式 MDLT 证据；`fixture.py` 未列入本轮"被复核对象/变更清单"却被实质修改（变更面披露不全）。

---

## §8 三值交接

- **(1) 过程**：N1 读入（J 复算 SHA 一致 / §4.1 / fixture 改版 / runner / 报告 / adapter）→ N2 从零重算（数字全一致）→ N3 实跑 unittest（7/7）+ 隔离实验「新度量×旧夹具」+ bootstrap CI + mtime/git/git-无基线核对 → N4 成文。
- **(2) 交接状态**：Q1=成立（附局限）；Q2=忠实于 §4.1、但"=J 忠实"为解释性新增（需确认）；Q3=一致；**Q4=造出来的**（metric 真修但 §5 区分由禁用性改夹具驱动）；Q5=满足（除 mdlt_gate=off）；Q6=见 §7。**本叶不宣称 G2–G7/全局闭合。**
- **(3) 结果**：数字与红先证可复算且成立；核心争点是 **fixture 被改（违 §4.1）驱动 §5 显著区分**，需 group lead/人类裁决「改夹具是否被授权/是否构成'为出显著性改夹具'」。报告唯一写面=本文件。
