# f38 W8 · impl_needed 扩张 · 组账（group lead，2026-11-16）

> 性质：**执行级**产物 / 证据 / 残差登记；**不是产品闭合**，不代 GN-004、不代人类 `[V]`。
> 基线：`expandable.json`（registry 84 / fixture-ready 28 / 27P·1F·56U·0B / impl 20 / human 3 / live 33）。
> 约束：不跑 live / 550k / dev，不碰共享核/桥，不改 `executable.py` oracle 语义、不改 `_contract.md`。

---

## 〇、结论速览

| 项 | W7（基线） | W8（本批） |
|---|---:|---:|
| registry 结构接线 | 84 | **84**（不变） |
| **fixture-ready** | 28 | **31（+3）** |
| O-1 ready | 15 / 19 | **15 / 19**（不变） |
| O-2 ready | 11 / 29 | **14 / 29**（+3） |
| O-2b ready | 2 / 6 | **2 / 6**（不变） |
| O-3 ready | 0 / 30 | **0 / 30**（live 不碰） |
| 产品 verdict（registry 求值） | 27P·1F·56U·0B | **30P·1F·53U·0B** |
| 真实 fixture（producer 产出） | — | **3（RT-H1-03 / RT-H1-05 / RT-H3-03）** |

> 口径：F40 `PASS` = 执行完成（自然退出 + 证据落盘）≠ 产品 PASS。产品 verdict = `verify_report.json`（84 行逐条）。
> 唯一 FAIL = **RT-H0-04**（`corr(q,p_true)` 未报告）——本批未触碰、未改判。

---

## 一、拓扑与 task_id 链（诚实登记）

- **无子叶**：可诚实全转正的 implement 子集仅 3 条，且共享同一装置窗口 + 同一单文件写面（`cui_sigma.py`/`track_b/rd.py`/`evidence/oracle/**`），串行改动——group lead **自持执行（收缩为叶）**。理由：拆叶只会制造同文件写冲突，净收益为负。
- **task_id 链**：**无子链**（未 spawn 任何 `task`；不编造 `ses_` ID）。独立核验由 **registry 独立求值**（与 producer 不同代码路径）+ F40 两跑承担，非自述采信。
- 若上层要求外置独立复核：本批产物（`gen_impl_hooks.py` + 3 fixture + `verify_report.json`）可直接交给 GN-004 / 独立叶复跑，无需私有上下文。

---

## 二、implement（3 条 · 真实 hook + RED/GREEN + 器械自检）

均满足：**产品 hook 由真实状态计算**、**fixture 由 `run_oracle_fixture` 同构 producer 写入 registry 证据契约**、**RED = 反事实断言对健康产品抛 `AssertionError`（red.passed=false）**、**selfcheck 含正控（判别器非恒真）**。

### 2.1 RT-H1-05 / RT-H1-05-a2（O-2 · tstar_label）

- hook：`cui_sigma.t_star_conditional_report(c,lam,v,x_m,alpha)` → `{tstar_hours, tstar_label='conditional', hard_gate_on_tstar_seconds=0, acceptance_gate_uses_interval_not_tstar=True}`（R7 / 03 §7-4）。
- 判据：`hard_gate_on_tstar_seconds==0 and tstar_label=='conditional'`。
- GREEN：tstar=0.010000、label=conditional、gate=0；RED：`(label!='conditional') or (gate!=0)` → `AssertionError`（false）。
- 证据：`modules/模块14_崔判官系统/evidence/oracle/RT-H1-05/RT-H1-05-a2.json`。

### 2.2 RT-H1-03 / RT-H1-03-a2（O-2 · b 不可识别标记）

- hook：`track_b.rd.rd_identifiability(points)` —— 由 `r2_delta_b_zero`（b 相对 b=0 的 R² 增益）判定可识别性；不可识别 → `exact_kept_b=0.0` + `b_marked_undecidable=True` + `b_label='residual'`（03 H1-3）。
- 判据：`r2_delta_b_zero<1e-6 and exact_kept_b==0 and b_marked_undecidable_without_independent_set`。
- GREEN：r2_delta=0.000e+00、kept_b=0.000e+00、marked=True；RED：`(r2d<1e-6) and (kept_b!=0)` → `AssertionError`（false）。
- 正控：强 b 输入 → `b_identifiable=True / kept_b≈100 / label='provisional'`（证明判别器非恒真）。
- 证据：`.../evidence/oracle/RT-H1-03/RT-H1-03-a2.json`。

### 2.3 RT-H3-03 / RT-H3-03-a2（O-2 · b_label 残差）

- hook：同一 `rd_identifiability`；`b_label∈{provisional,residual}` + `b_in_acceptance_gate`（b 不得复用为 GATE 常量）（03 H3-3）。
- 判据：`b_label in {provisional,residual} and b_in_acceptance_gate==false`。
- GREEN：b=1.5695e-03、label=**residual**（r2_delta≈2e-7<1e-6，印证"取整残差"）、in_gate=False；RED：`(label∉set) or (in_gate==True)` → `AssertionError`（false）。
- 证据：`.../evidence/oracle/RT-H3-03/RT-H3-03-a2.json`。

> 产品语义说明：`rd_identifiability` 的 `residual/provisional` 边界 = **由可识别性（r2 增益）决定**（不可识别→residual；可识别且不在 gate→provisional）。若 owner 认为 residual/provisional 需另一判据，属语义细化，可回退本 hook（无其他消费方）。

---

## 三、keep_undecidable（17 条 · 真实证据，不改 verdict）

逐条 missing_clauses / hook / 为什么本批不能诚实落地 → `impl_triage.json`。分组：

| 阻塞类别 | case | 原因 |
|---|---|---|
| 需真实统计估计器/区间 | RT-H1-01 / RT-H1-02 / RT-H2-03 / RT-H3-04 / A-CAL-02 | 部分识别/操作点/检测器/35×13 raw runs；盲造会违反 R4/R10 |
| 需真实故障/负载窗口 | A-FI-02（ENOSPC→CUI-E-208） / RT-H2-08（无 breaker 本体） | 静态无真实盘满/熔断负载；标签对不存在本体=fake |
| 需设计/bench 面定义 | RT-H2-09 / RT-H3-01 / RT-H3-02 | order/reference、决策-vs-审计预算、cross-sample-c/heavy 语义未钉 |
| 需状态机/因果/审计面 | RT-H1-04 / RT-NEW-01 / RT-NEW-02 / RT-U-20 | IV/因果 bounds、可逆预测+ESCALATE、漂移+降权、RTO/SA 度量门 |
| 报告面≠修门（语义裁决） | RT-H2-02 | 只补报告面 → 前两子句仍为假 → 预期 FAIL（≠PASS）；"补报告面 ≠ 修常数策略门"待裁 |
| 可延后（本轮为只落全绿而暂缓） | RT-H2-05 / RT-H2-07 | label/字段可加，但依赖 flip/worse 或合成闭环生成器；下一批处理 |

> 四值纪律：必需 clause 不可测 → `UNDECIDABLE`；**无任何 PASS 伪造、无 probe 写成 fixture、无放宽判据**。

---

## 四、human_needed（3 条 · 决策包，不改 verdict）

- `human_decisions.md`：A-CON-02（healthz.version 口径）/ RT-H2-10（A6 bench_not_verifiable 口径）/ RT-U-19（2xx vs 9xx 类别漂移）。
- 每条 2–3 选项 + 影响面 + 回退 + 建议；**本批一律保持 UNDECIDABLE**，等人类选。

---

## 五、不变量核对

| 项 | 结果 |
|---|---|
| RT-H0-04 | **仍 FAIL**（`external_failed`，corr 未报告）——未改判 |
| RT-U-19 | **仍 UNDECIDABLE**（2xx/9xx 待裁）——未改判 |
| RT-H2-02 | **仍 UNDECIDABLE**（未补半面报告、未制造 PASS） |
| O-3 30 条 live | **未碰**（无 live/dev/CDP/550k） |
| `_contract.md` | **未改**（术语/R1–R10/FC/WP/红线未重开） |
| `executable.py` | **未改**（oracle 语义保持；producer 独立） |

---

## 六、执行 / wall / 资源（实测）

| 轮 | 目录 | 结果 | wall | 资源 |
|---|---|---|---:|---|
| PRODUCER | `f40_producer_20261116T114856Z` | 1/1 PASS（rc=0，all_passed=true） | **0.543s**（case 0.532s） | avail=10024.8MB；no_window；orphans 无残留 |
| VERIFY | `f40_verify_20261116T114901Z` | 1/1 PASS（rc=0，expect-ready=31 成立） | **0.544s** | avail≥6144MB；no_window |
| REGRESS | `f40_regress_20261116T115500Z` | 1/1 PASS（pytest：**84 passed in 0.95s**） | **5.863s** | 仅新增产品函数，既有契约未破 |

- 墙：`case=120s / whole=300s（approved-overrun, approval-ref=f38-W8-impl-20261116）/ step=30s / stall=30s`；`rss_limit=1024MB`；`avail_floor=6144MB`；`--parallel 1`；`--no-window`。
- 唯一入口：两轮均经 `test_reports/_harness/test_entry_adapter.py`。无 dev/live、无 550k、无共享核/桥、无按名 kill；无界循环=无；finally 清理由 producer（`_write_json` 原子写、无临时残留）与 adapter 执行。

---

## 七、禁写核查

- 本批实际写：`modules/模块14_崔判官系统/{cui_sigma.py,track_b/rd.py}`（**仅新增函数**）、`modules/模块14_崔判官系统/evidence/oracle/{RT-H1-03,RT-H1-05,RT-H3-03}/**`、`test_reports/f38/w8_impl_20261116/**`、`.trae/specs/f38-cui-panguan-system/{note.md,tasks.md}`（append）。
- 未改：`opencode/**`、`public/**`、`.eureka/**`、`current-note.md`、`.opencode/rules/**`、根 `AGENTS.md`、其他 `modules/` 模块、f37/f34/f39、`_contract.md`、`executable.py`、`scenarios/**`、`registry.py`、`tests/**`。

---

## 八、三值

| 项 | 三值 |
|---|---|
| 本组（W8 impl_needed 扩张） | **执行级完成**；≠ 产品闭合 |
| registry external oracle | 结构 84 / fixture-ready **31** / runtime **30P·1F·53U·0B** |
| O-1 / O-2 / O-3 | **均未通过** |
| **f38 / CP5 / V1** | **未闭合** |
| 550k / RTO / SA / live | 未实测 / 未授权 |
| RT-H0-04 | **仍 FAIL（未改判）** |

> **不宣称**：不宣称 O-1/O-2/O-3 全 PASS、不宣称 f38/CP5/V1 闭合、不代 GN-004、不代人类 `[V]`。
