# W2-D4 · f38 external oracle 可执行 fixture 叶（O-1/O-2 静态子集）

> **叶身份**：W2-D4（F38-FIXTURE 执行叶；W2-D3 结构接线的下一跳）。
> **性质**：**执行级 fixture 构建 + 真实求值**。经 F40 唯一入口运行；不改 `public/**` / `current-note.md` / 用户 `DECISION_SHEET.md` / rules / 根 `AGENTS.md`；不重启共享核 4096 / 桥 8770；不碰 23333；不按名杀。
> **权威输入**：`ledger/w2d_full_scope_brief.md`、`ledger/w2d2_oracle_brief.md`、`ledger/w2d3_oracle_wiring.md`、`ledger/s_d1_package.md`；`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,volume_04_alignment}.md`。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 同族 `note.md`（2026-11-08 本叶作业前逐份原文，非摘要）；另读 W2-D / W2-D2 / W2-D3 / S-D1 / DECISION_ALIGNMENT / S5_REPLAN_v2 / volume_04。
> **三值**：**f38 / V1.1 / CP5 仍未闭合**。本文件只登记 fixture 执行结果，**不宣称任何 FC/CP5/V1.1 闭合**，不代 GN-004、不代人类 `[V]`。

---

## 〇、结论速览

| 项 | 值 |
|---|---|
| 结构接线（继承 W2-D3） | **84 / 84**（O-1 19 / O-2 29 / O-2b 6 / O-3 30） |
| 本叶执行 oracle | **8**（O-1 5 + O-2 3） |
| fixture-ready（registry 可读证据） | **7**（从 0 → 7） |
| 产品 verdict（8 执行案） | **PASS 6 / FAIL 1 / UNDECIDABLE 1** |
| 产品 verdict（registry 全 84） | **PASS 6 / FAIL 1 / UNDECIDABLE 77** |
| BLOCKED（产品口径） | **0** |
| F40 case 状态 | **11/11 PASS**（= 执行完成，非产品 PASS；产品 verdict 见证据 JSON） |
| 设计分叉 | **未触发**（1 条 scenario/contract 漂移登记为 UNDECIDABLE，未自行改任何锚点/契约） |

---

## 一、`fixture-ready=0` 的直接原因（只读核对结论）

W2-D3 的 registry 不是「缺一条 runner 参数」或「缺一个开关」，而是**求值路径本身只读预置证据、不执行任何断言**：

1. `Registry.evaluate()`（`scenarios/oracles/registry.py:213`）的流程是
   `resolve(entry) → kind==live? → fixture_ready? → 读 evidence_root/<case>/<assertion>.json → 解析 passed/red/green/selfcheck`。
2. `fixture_ready()` 只检查 `evidence_root/<case_id>/<assertion_id>.json` 或 `<case_id>/result.json` 是否存在；`evidence_root` 默认 = `modules/模块14_崔判官系统/evidence/oracle`。
3. 该目录此前**为空**（`fixture-ready=0`），所以每条都返回 `UNDECIDABLE(external_not_wired:missing_fixture)`。
4. runner 的 `--execute-external` / `--oracle-registry` / `--evidence-dir` 都已存在且可用；`--list=107（A77/B30）`、`missing_from_runner=0`。**缺的不是 runner 参数，而是「真实执行并写出证据」的生产者**。

⇒ 直接原因 = **缺 fixture 数据 + 缺执行生产路径**（registry 是 dispatcher/证据契约，不含 oracle 断言实现）。W2-D3 已如实登记 `fixture-ready=0`，本叶负责补上生产者。

---

## 二、本叶做了什么

新建（写面 = `modules/模块14_崔判官系统/**`）：

| 文件 | 职责 |
|---|---|
| `oracles/executable.py` | 8 个真实 oracle callable：直接 import `cui` / `cui_sigma` / `cui_validation`，对真实实现求值；输出 `status/passed/pair_ok/green/red/selfcheck/reason` |
| `oracles/run_oracle_fixture.py` | 单案 CLI（`--case --assertion --evidence-root`）；PASS/FAIL 写 registry 证据契约，UNDECIDABLE 只写 `_probes/`（不伪装成 fixture） |
| `oracles/verify_fixture_report.py` | 只读加载现有 registry（`.trae/specs/.../scenarios/oracles/registry.py`），对 84 条逐条求值并输出六值报告 |
| `oracles/__init__.py` | 包说明 |

未修改 W2-D3 的 `registry.py` / `runner.py` / YAML（不在本叶写面；现有代码已足够消费证据）。

### 2.1 真实性纪律（关键）

- **不写死 `passed:true`**：每个 oracle 都执行真实函数/真实运行时；RED 是**故意错误的断言**，必须为 False 才表示「判据非恒真」。
- **四值纪律**：所有可测 clause 为真 → PASS；有可测 clause 为假 → FAIL；**任一必需 clause 不可测/不存在 → UNDECIDABLE**（不许降成 PASS/FAIL）。
- **F40 = 执行完成状态**：脚本在「已记录 verdict」时 exit 0（适配器记 PASS），产品 verdict 落在证据 JSON；**F40 PASS ≠ 产品 PASS**。超时/异常由适配器写 TIMEOUT/STALL/BLOCKED/UNDECIDABLE，不改写 PASS。

---

## 三、执行级结果（经 F40）

### 3.1 本批 8 案

| # | case | assertion | 产品 verdict | 说明 |
|---:|---|---|---|---|
| 1 | A-CON-01 | A-CON-01-a5 | **PASS** | `CORE_VERSION`=1.0.0；`ERROR_CODES` 前缀集 = {1,2,3,4,5,9} |
| 2 | A-CON-02 | A-CON-02-a3 | **UNDECIDABLE** | 可测：ref 幂等 ✓、capability 单次 ✓；不可测：`healthz.version` 不在冻结 `06 §B.7` 字段集 `{state,last_seq,last_root,revert_enabled,reason}` → `oracle_spec_drift:healthz.version_absent_from_frozen_06_B7` |
| 3 | A-PROP-02 | A-PROP-02-a2 | **PASS** | control undo 同 intent 二次 → `status=noop`、`applied=[]`、checkpoint_ref 不变（scenario 的 `code` 按实现字段 `status` 读，见 §五.2） |
| 4 | A-SEC-02 | A-SEC-02-a2 | **PASS** | self_report 参与=0；θ∈{0,NaN,±inf} 全拒；I-G7 减点被拒（CUI-E-407）；OID=256-bit |
| 5 | A-CAL-01 | A-CAL-01-a2 | **PASS** | `a_cal_01_oracle`：LIB-LEAK=0 / NULL-AUROC=0.4958≤0.55 / recode 被拒 / A8P=1.0 / BOUND=1.0 |
| 6 | RT-H0-01 | RT-H0-01-a2 | **PASS** | `exact_regret_ratio(k>1)≥1`；直接计算=精确式；`LEGACY_REGRET_K2=0.8088<1` 被拒 |
| 7 | RT-H0-03 | RT-H0-03-a2 | **PASS** | `NINE_NINE=9.912` 相对误差 0；`R(D)=a/D+b` 全式；90d b_share 复算；label 见 §五.2 |
| 8 | RT-H0-04 | RT-H0-04-a2 | **FAIL** | LIB-LEAK=0 ∧ recode_rejected=True，但 `corr(q,p_true)` **未被验证面报告**（`02 §V4.10` 要求报 corr 0.902）→ 真实缺口，非器械假红 |

### 3.2 registry 全 84 求值（`verify_fixture_report.py`）

```
registry_validate: ok=true, total=84, O-1=19/O-2=29/O-2b=6/O-3=30
structural_wired: 84
fixture_ready: 7
product_verdicts: { pass: 6, fail: 1, undecidable: 77 }
probes: { A-CON-02: undecidable / oracle_spec_drift:healthz.version_absent_from_frozen_06_B7 }
```

- **fixture-ready 7** = A-CON-01、A-PROP-02、A-SEC-02、A-CAL-01、RT-H0-01、RT-H0-03、RT-H0-04。
- **77 UNDECIDABLE** = 76 无 fixture（O-1 15 / O-2 25 / O-2b 6 / O-3 30）+ 1 probe（A-CON-02）。
- **0 BLOCKED**（本批无资源/审批阻断）。

### 3.3 红先证（器械非恒真）

8 案的 RED 均为故意错误断言，实测全部为 False（`red.passed=false`），与 GREEN 形成 `pair_ok=true`（PASS 案）或 `green.failed`（FAIL 案）。**未用「已红先证」四字代替证据**；每案 `red.detail` / `green.detail` 随证据落盘。

---

## 四、F40 证据路径

- **适配器 run**：`test_reports/f38/fixfixture_20261108_a/`
  - `summary.json`（11/11 PASS，wall≈5.98s，avail≈13433MB，parallel=1，case≤120s/whole≤120s/step=30s/stall=30s，no_window=true）
  - `o1-a-con-01/ … o2-rt-h0-04/`（每案 `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`）
  - `registry-validate/`、`registry-summary/`、`fixture-report/`
  - `verify_report.json`（84 行逐条 verdict + 产品计数）
- **registry 证据（fixture）**：`modules/模块14_崔判官系统/evidence/oracle/<case>/<assertion>.json`（7 个）
- **非 fixture probe**：`modules/模块14_崔判官系统/evidence/oracle/_probes/A-CON-02.json`

---

## 五、残余与需要裁决 / 解读的点

### 5.1 产品面残余

| 项 | 状态 |
|---|---|
| 76 个 oracle 仍无 fixture | **UNDECIDABLE**（不得写 PASS） |
| O-3 B live 30 | **UNDECIDABLE**（live 注入执行器未接线；本叶未伪造） |
| RT-H0-04 `corr(q,p_true)` 未报告 | **FAIL**（真实缺口；`02 §V4.10` 要求） |
| A-CON-02 `healthz.version` | **UNDECIDABLE**（scenario v1 与冻结 `06 §B.7` 冲突） |
| FC27 / RTO / SA / 550k | **未实测 / 未授权**（本叶未触碰） |

### 5.2 两处已登记的字段/标签别名（不改变求值语义）

1. **A-PROP-02**：scenario oracle 写 `second.code=='NOOP'`；冻结实现返回字段为 `status=="noop"`。本叶按 `status` 读取并在 detail 标注「field alias code→status」，未改 scenario。
2. **RT-H0-03**：scenario oracle 写 `label=='identity'`；`01 §2.2` 现行权威标签为「口径命名常数 `NINE_NINE=9.912`」。本叶接受「v1 `identity` ↔ 冻结 `口径命名常数`」为同一意图，并在 detail 标注别名。

### 5.3 是否触发设计分叉

**未触发。** 本叶未改 V1.1 入口判据、未动 `public/**`、未改任何契约/规则/根 AGENTS。A-CON-02 的 `healthz.version` 属 **scenario v1 与冻结 `06 §B.7` 的记录漂移**：两条都是只读输入，任选其一改写都会超出本叶写面（scenario 也不在本叶写面）。按四值纪律记 `UNDECIDABLE` 并在此登记，**建议后续由 f38 owner 以变更档统一 scenario 字段（不改契约）**；RT-H0-04 的 corr 缺口是产品/报告面真实 FAIL，建议作为独立修复项（不在本叶自行修）。

---

## 六、下一步

1. 将 A-CON-02 的 scenario oracle 从 `healthz.version` 对齐到冻结 `06 §B.7` 字段（或补 healthz.version 契约——后者属 s0601，需裁决）；两者取其一前保持 `UNDECIDABLE`。
2. RT-H0-04：在 `cui_validation` 增加 corr(q,p_true) 报告（需真实/受控数据；不得伪造），再复跑。
3. 继续扩展 O-1 可静态构造案（A-PROP-01、A-INT-02、A-SEC-01 等）与 O-2 H1/H2/H3 的机判 clause；仍按「不可测即 UNDECIDABLE」。
4. O-3 B live 必须接真实提示词注入执行器（MDLT v2 前置门 + 八环机判），不得以 UI 点选/端口可达代替。
5. 所有正式执行继续经 F40；不得直跑产生闭合证据。

---

## 七、三值

| 项 | 三值 |
|---|---|
| 本叶（W2-D4 fixture 构建与执行） | **已完成（执行级）**；≠ 产品闭合 |
| **f38** | **未闭合** |
| **V1.1** | **未闭合 / 待人类裁决** |
| **CP5** | **未闭合** |
| FC19–FC29 | 未闭合 |
| RTO/SA/550k | 未实测 / 未授权 |

> **不宣称**：本文件不宣称 O-1/O-2/O-3 全通过、不宣称 f38/V1.1/FC/CP5 闭合、不代 GN-004、不代人类 `[V]`。F40 的 11/11 PASS 是**执行完成**，不是产品 PASS；产品 verdict 以 `evidence/oracle/**` 与 `verify_report.json` 为准。

---

## 八、wall / 资源

- **开发与 smoke**：本叶先做进程内原型（秒级），随后正式执行全部经 F40。
- **正式 F40 轮**：`summary.json` 实测 `wall_actual_total≈5.98s`，`case_timeout_s=120`、`whole_timeout_s=120`、`step=30s`、`stall=30s`、`parallel=1`、`avail≈13433MB`、`rss_limit=1024MB`、`no_window=true`。
- **资源门**：avail 远高于 6144MB；未 spawn 可见窗；未启动 dev/live/550k；未触碰共享核/桥；`orphans` 无残留（见各案 `orphans.json`）。
- **落款**：W2-D4 · 开工/结束见会话记录；正式执行 wall ≤6s（≤5min）。

---

## 九、W2-D5 计数更新（append-only，2026-11-08）

> 后继叶 W2-D5 已扩展 fixture：**fixture-ready 7 → 19**；registry 全 84 = **PASS 18 / FAIL 1 / UNDECIDABLE 65 / BLOCKED 0**（O-1 13 / O-2 6 fixture-ready）。本文件 §〇/§三 的 7 与 6/1/77 为 W2-D4 时点历史值，保留不改；现行值以 [`w2d5_oracle_fixture2.md`](./w2d5_oracle_fixture2.md) 与 `test_reports/f38/w2d5_fixture2_20261108_a/verify_report.json` 为准。**f38 / V1.1 / CP5 仍未闭合。**
