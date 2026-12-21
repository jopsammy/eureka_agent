# W2-D3 · f38 external oracle 接线叶（O-1 / O-2 / O-3 可执行 registry + 未接线 UNDECIDABLE）

> **叶身份**：W2-D3（f38 external oracle 接线叶；W2-D2 静态 registry 的下一跳）。
> **性质**：**接线 / 静态验证**。**不跑 live、不起 dev、不改产品码（`modules/**`）/`public/**`/`current-note.md`/用户 `DECISION_SHEET.md`、不调用 `question`、不宣称 f38 / V1.1 / FC / CP5 闭合。**
> **权威输入**：`ledger/w2d2_oracle_brief.md`（§1 registry / §七 未接线）、`ledger/w2d_full_scope_brief.md`（§十一 D-12）、`ledger/s_d1_package.md`（§三 external oracle 接线）、f38 四锚（`spec.md`/`topology.md`/`tasks.md`/`checklist.md`）+ 同族 `note.md`、`test_reports/_harness/README.md`（F40）。
> **四锚已读**：本叶作业前逐份读取 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 同族 `note.md`（非摘要）；另读 `w2d2_oracle_brief.md`、`s_d1_package.md`、`scenarios/runner.py`、`scenarios/**/*.yaml`、F40 README。
> **写面**：`scenarios/oracles/registry.py`（新建）、`scenarios/refine/b_u_01_05.yaml`（新建）、`scenarios/runner.py`（受控扩展，默认关闭）、本文件 + f38 四锚/`note.md` 的 append 区段 + `w2d_full_scope_brief.md` 末尾指针。**未写** `current-note.md` / `public/**` / 产品码（`modules/**`）/ `.trae/rules/**` / 根 `AGENTS.md` / 用户 `DECISION_SHEET.md` / 其它支线文件。
> **三值**：**结构接线完成 = 84 / fixture-ready = 0 / 运行时 = 全部 `UNDECIDABLE(external_not_wired)`**。**接线 ≠ PASS**；本叶不宣称任何 O-1/O-2/O-3 通过。
> **资源与 wall**：纯静态读写 + 纯进程内 registry 自检 / runner 静态对齐 / 单案 smoke；未起 dev、无核/桥、无 550k、无 live 注入。wall 见 §八。

---

## 〇、逐项状态速览

> 状态词：`WIRED-STRUCTURAL` = `(case_id, assertion_id)` 已绑定 callable 并可执行求值；`FIXTURE-GAP` = 所需证据/实现缺失，执行必返回 `UNDECIDABLE`；**本列不是产品红/绿。**

| 项 | 本叶动作 | 结论状态 |
|---|---|---|
| O-1（19 A 核心） | 19 条逐项接入 `registry.py`（callable 绑定） | WIRED-STRUCTURAL / FIXTURE-GAP=19 |
| O-2（29 红队） | H0 4 + H1 6 + H2 10 + H3 4 + NEW 5 逐项接入 | WIRED-STRUCTURAL / FIXTURE-GAP=29 |
| O-2b（RT-U-15..20，6） | 6 条逐项接入（另账，不计入 O-2 29） | WIRED-STRUCTURAL / FIXTURE-GAP=6 |
| O-3（B live 30） | B-DES 15 + B-SCN 7 + B-U 8 逐项接入 | WIRED-STRUCTURAL / FIXTURE-GAP=30（live 执行器未接） |
| B-U-01..05 入 runner | 新增 `refine/b_u_01_05.yaml`（5 case） | 已入 runner（计划态，不执行） |
| runner 开关 | `--execute-external` / `--oracle-registry` / `--evidence-dir`（默认关闭） | 已实现 |
| 统一判定 | 全 pass + pair_ok + 自检→PASS；失败→FAIL；超时/未接线→UNDECIDABLE | 已在 runner 实现 |
| runner `--list` | `107（A=77 / B=30），load_errors=[]` | 对齐实测 |
| registry 对齐 | 84 注册项全部命中 runner；23 out-of-scope 未注册 | 对齐实测 |

> **红线**：registry 是**可执行 dispatcher + 证据契约**，不是通过证据。**未把接线写成 O-1/O-2/O-3 全 PASS。**

---

## 一、接线架构与产物

```
runner（scenarios/*.yaml，check=external）
  --execute-external --oracle-registry scenarios/oracles/registry.py --evidence-dir <dir>
    → Registry.resolve(case_id, assertion_id) → 可重入 callable
      → 读 evidence_root/<case_id>/<assertion_id>.json（future WP13 执行侧生产）
        → 返回 {status, passed, pair_ok, red, green, selfcheck, reason}
```

| 件 | 路径 | 变更 | 职责 |
|---|---|---|---|
| oracle registry | `scenarios/oracles/registry.py` | **新建** | `(case_id, assertion_id) → callable`；拒绝未知/重复/空；O-1/O-2/O-2b/O-3 共 84 条 |
| B-U 入口 | `scenarios/refine/b_u_01_05.yaml` | **新建** | B-U-01..05 落 YAML（计划态） |
| runner 扩展 | `scenarios/runner.py` | **受控扩展** | 新增三开关（默认关闭）；external 分支执行/合并 verdict；`--list` 自动纳入 refine/*.yaml |
| 本文件 | `ledger/w2d3_oracle_wiring.md` | **新建** | 接线登记 / 静态验证 / 未接线规则 |

**oracle 结果契约**（承 `s_d1_package §3.2`）：

```text
{
  "status": "pass" | "fail" | "undecidable",
  "passed": bool | null,
  "pair_ok": bool | null,
  "red":   {"passed": bool|null, "detail": str},
  "green": {"passed": bool|null, "detail": str},
  "selfcheck": object,
  "evidence": object,
  "reason": str,
  "oracle_ref": str, "phase": str, "kind": str
}
```

**ctx 最小面**：`temp_root` / `case_root` / `offset` / `deadline_at` / `evidence_dir` / `live`。不读生产会话 / 共享核 / 桥；registry 自身不 import 产品码、不开 socket、不 spawn。

**证据契约**（future 执行侧写入 `evidence_root/<case_id>/<assertion_id>.json` 或 `<case_id>/result.json`）：

```json
{
  "case_id": "...", "assertion_id": "...",
  "passed": true, "detail": "...",
  "red":   {"passed": false, "detail": "..."},
  "green": {"passed": true,  "detail": "..."},
  "selfcheck": {"observation_occurred": true, "witness": "..."}
}
```

- `pair_ok = GREEN.passed ∧ ¬RED.passed`；缺红或红恒真 ⇒ `pair_ok=false` ⇒ 不得 PASS。
- 自检不成立（空 / `observation_occurred=false` / `invalid=true`）⇒ `UNDECIDABLE(selfcheck_failed)`。
- 缺 fixture ⇒ `UNDECIDABLE(external_not_wired:missing_fixture)`；无 live 执行器 ⇒ `UNDECIDABLE(live_injection_executor_not_wired)`。
- 超时 ⇒ `UNDECIDABLE(oracle_timeout:...)`；**超时不写成 False/空数组**。

---

## 二、逐项接线表（84）

> 路由键 = `(case_id, assertion_id)`（runner 实测 id）；`oracle_ref` = 便利标签。全部 `WIRED-STRUCTURAL`；**全部 `FIXTURE-GAP`**（见 §六）。

### 2.1 O-1（A 八类本体 · 19）

| # | case_id | assertion_id | kind | oracle_ref |
|---:|---|---|---|---|
| 1 | A-CON-01 | A-CON-01-a5 | static | `oracle.A-CON-01-a5` |
| 2 | A-CON-02 | A-CON-02-a3 | process | `oracle.A-CON-02-a3` |
| 3 | A-PROP-01 | A-PROP-01-a2 | process | `oracle.A-PROP-01-a2` |
| 4 | A-PROP-02 | A-PROP-02-a2 | tmpfs | `oracle.A-PROP-02-a2` |
| 5 | A-PROP-03 | A-PROP-03-a2 | process | `oracle.A-PROP-03-a2` |
| 6 | A-INT-01 | A-INT-01-a3 | tmpfs | `oracle.A-INT-01-a3` |
| 7 | A-INT-02 | A-INT-02-a3 | process | `oracle.A-INT-02-a3` |
| 8 | A-PERF-01 | A-PERF-01-a2 | benchmark | `oracle.A-PERF-01-a2` |
| 9 | A-PERF-02 | A-PERF-02-a2 | benchmark | `oracle.A-PERF-02-a2` |
| 10 | A-FI-01 | A-FI-01-a2 | tmpfs | `oracle.A-FI-01-a2` |
| 11 | A-FI-02 | A-FI-02-a2 | tmpfs | `oracle.A-FI-02-a2` |
| 12 | A-FI-03 | A-FI-03-a2 | process | `oracle.A-FI-03-a2` |
| 13 | A-CONC-01 | A-CONC-01-a2 | process | `oracle.A-CONC-01-a2` |
| 14 | A-CONC-02 | A-CONC-02-a2 | process | `oracle.A-CONC-02-a2` |
| 15 | A-SEC-01 | A-SEC-01-a7 | tmpfs | `oracle.A-SEC-01-a7` |
| 16 | A-SEC-02 | A-SEC-02-a2 | process | `oracle.A-SEC-02-a2` |
| 17 | A-SEC-03 | A-SEC-03-a5 | tmpfs | `oracle.A-SEC-03-a5` |
| 18 | A-CAL-01 | A-CAL-01-a2 | benchmark | `oracle.A-CAL-01-a2` |
| 19 | A-CAL-02 | A-CAL-02-a2 | benchmark | `oracle.A-CAL-02-a2` |

> A-CAL-02-a2 同时是 D-09（`de_corrected_false_escalation≤0.05`）与 D-11（`XD-ECE≤0.06`）的接线钩子；仍 `FIXTURE-GAP`（需 35 格 × 13 指标 raw runs）。

### 2.2 O-2（红队 · 29 = H0 4 + H1 6 + H2 10 + H3 4 + NEW 5）

| 组 | case_id | assertion_id | kind | oracle_ref |
|---|---|---|---|---|
| H0 | RT-H0-01 | RT-H0-01-a2 | process | `oracle.RT-H0-01-a2` |
| H0 | RT-H0-02 | RT-H0-02-a2 | process | `oracle.RT-H0-02-a2` |
| H0 | RT-H0-03 | RT-H0-03-a2 | process | `oracle.RT-H0-03-a2` |
| H0 | RT-H0-04 | RT-H0-04-a2 | process | `oracle.RT-H0-04-a2` |
| H1 | RT-H1-01 | RT-H1-01-a2 | process | `oracle.RT-H1-01-a2` |
| H1 | RT-H1-02 | RT-H1-02-a2 | process | `oracle.RT-H1-02-a2` |
| H1 | RT-H1-03 | RT-H1-03-a2 | process | `oracle.RT-H1-03-a2` |
| H1 | RT-H1-04 | RT-H1-04-a2 | process | `oracle.RT-H1-04-a2` |
| H1 | RT-H1-05 | RT-H1-05-a2 | process | `oracle.RT-H1-05-a2` |
| H1 | RT-H1-06 | RT-H1-06-a2 | process | `oracle.RT-H1-06-a2` |
| H2 | RT-H2-01 | RT-H2-01-a2 | process | `oracle.RT-H2-01-a2` |
| H2 | RT-H2-02 | RT-H2-02-a2 | process | `oracle.RT-H2-02-a2` |
| H2 | RT-H2-03 | RT-H2-03-a2 | process | `oracle.RT-H2-03-a2` |
| H2 | RT-H2-04 | RT-H2-04-a2 | process | `oracle.RT-H2-04-a2` |
| H2 | RT-H2-05 | RT-H2-05-a2 | process | `oracle.RT-H2-05-a2` |
| H2 | RT-H2-06 | RT-H2-06-a2 | process | `oracle.RT-H2-06-a2` |
| H2 | RT-H2-07 | RT-H2-07-a2 | process | `oracle.RT-H2-07-a2` |
| H2 | RT-H2-08 | RT-H2-08-a2 | process | `oracle.RT-H2-08-a2` |
| H2 | RT-H2-09 | RT-H2-09-a2 | process | `oracle.RT-H2-09-a2` |
| H2 | RT-H2-10 | RT-H2-10-a2 | process | `oracle.RT-H2-10-a2` |
| H3 | RT-H3-01 | RT-H3-01-a2 | process | `oracle.RT-H3-01-a2` |
| H3 | RT-H3-02 | RT-H3-02-a2 | process | `oracle.RT-H3-02-a2` |
| H3 | RT-H3-03 | RT-H3-03-a2 | process | `oracle.RT-H3-03-a2` |
| H3 | RT-H3-04 | RT-H3-04-a2 | process | `oracle.RT-H3-04-a2` |
| NEW | RT-NEW-01 | RT-NEW-01-a2 | process | `oracle.RT-NEW-01-a2` |
| NEW | RT-NEW-02 | RT-NEW-02-a2 | process | `oracle.RT-NEW-02-a2` |
| NEW | RT-NEW-03 | RT-NEW-03-a2 | process | `oracle.RT-NEW-03-a2` |
| NEW | RT-NEW-04 | RT-NEW-04-a2 | process | `oracle.RT-NEW-04-a2` |
| NEW | RT-NEW-05 | RT-NEW-05-a4 | process | `oracle.RT-NEW-05-a4` |

> O-2 判定 = `expected_verdict → actual`（PASS = 系统正确拒绝/降级）；除真实不可判定外无 `UNDECIDABLE`。**当前仍全 `FIXTURE-GAP`。**

### 2.3 O-2b（RT-U-15..20，6 · 扩展另账）

| # | case_id | assertion_id | kind | oracle_ref |
|---:|---|---|---|---|
| 1 | RT-U-15 | RT-U-15-a2 | process | `oracle.RT-U-15-a2` |
| 2 | RT-U-16 | RT-U-16-a2 | process | `oracle.RT-U-16-a2` |
| 3 | RT-U-17 | RT-U-17-a2 | process | `oracle.RT-U-17-a2` |
| 4 | RT-U-18 | RT-U-18-a2 | process | `oracle.RT-U-18-a2` |
| 5 | RT-U-19 | RT-U-19-a2 | process | `oracle.RT-U-19-a2` |
| 6 | RT-U-20 | RT-U-20-a2 | process | `oracle.RT-U-20-a2` |

> O-2b **不计入 O-2 的 29**；仅作扩展账。

### 2.4 O-3（B live · 30 = B-DES 15 + B-SCN 7 + B-U 8）

| 组 | case_id | assertion_id | kind | oracle_ref |
|---|---|---|---|---|
| B-DES | B-DES-01..14 | `B-DES-NN-a2` | live | `oracle.B-DES-NN-a2` |
| B-DES | B-DES-15 | B-DES-15-a4 | live | `oracle.B-DES-15-a4` |
| B-SCN | B-SCN-01..07 | `B-SCN-NN-a2` | live | `oracle.B-SCN-NN-a2` |
| B-U | B-U-01..08 | `B-U-NN-a3` | live | `oracle.B-U-NN-a3` |

- 精确 30 条见 `python scenarios/oracles/registry.py --list`（本次实测 30）。
- **live 执行器未接线**：即使 `--execute-external`，O-3 返回 `UNDECIDABLE(live_injection_executor_not_wired)`；**禁** UI 点选/端口可达冒充通过。

---

## 三、B-U-01..05 入 runner（计划态）

新增 `scenarios/refine/b_u_01_05.yaml`（5 case，channel=B，`check: external` @ `a3`）：

| case_id | 触发 | 逐环断言（oracle 摘要） | expected / baseline |
|---|---|---|---|
| B-U-01 | opencode 注入写 3 文件并回滚第 1 个 | injection→tool_parts≥3→rollback_scope==[file1]→邻域 MD5→root/seq→coverage 三值→UI→governance≥PROTECT→θ→false_complete==0 | PASS / UNDECIDABLE |
| B-U-02 | eurekaagent 保留档 4h→1d | 仅 density 变→non_theta_mutations==0→mandatory_count==5→无 public/modules 写→UI=1d | PASS / UNDECIDABLE |
| B-U-03 | IDE 连续两次改同一文件 | selector DOM>0→blame action_id→coverage 三值→API==UI | PASS / UNDECIDABLE |
| B-U-04 | 关闭 CUI 后打开 IDE diff | source==legacy→旧 baseline 可见→silent_upgrade==0→回滚拒绝/降级带理由 | PASS / UNDECIDABLE |
| B-U-05 | 两会话并行各写各文件 | events_isolated→各 root/seq→各回自身路径→cross_write==0 | PASS / UNDECIDABLE |

- 每案 `red_first.status=pending_harness`（反事实 fixture 待 live 执行器），**不得写成已跑**。
- runner `--list` 由 102（A77/B25）→ **107（A77/B30）**；B-U 全 8（01..08）已入 runner。
- 只落 YAML + 入 runner，**不执行注入**；B 通道仍 `UNDECIDABLE`。

---

## 四、统一判定（runner 已实现）

| 条件 | verdict | reason |
|---|---|---|
| dry-run | `SKIP` | `dry_run_planned` |
| **未接线 / 无 `--execute-external`** | `UNDECIDABLE` | **`external_not_wired:<n>`** |
| oracle 超时 | `UNDECIDABLE` | `oracle_timeout:*` |
| 自检不成立 | `UNDECIDABLE` | `selfcheck_failed` |
| 缺 fixture / 无 registry 条目 | `UNDECIDABLE` | `external_not_wired:missing_fixture` / `external_not_wired:no_registry_entry` |
| live 无执行器 | `UNDECIDABLE` | `live_injection_executor_not_wired` |
| 任一已执行 external `status=fail` | `FAIL` | `external_failed:<n>` |
| RED 恒真（pair_ok=false） | `FAIL` | `red_not_falsified` |
| 全部 external pass + `pair_ok` + 自检 pass | `PASS` | `all_external_pass` |
| builtin 失败 | `FAIL` | `builtin_failed:<n>`（优先） |

- `pair_ok = GREEN.passed ∧ ¬RED.passed`；缺红或红恒真 ⇒ 不得 PASS。
- **禁人工点选替代**；UI 点选/端口可达不构成 external oracle 通过。
- 单案外置墙：runner `--deadline`（默认 300s）+ case `timeout_s`；oracle ctx 带 `deadline_at`。

---

## 五、静态验证证据（可复算）

> 全部为**静态 / 进程内器械自检**，非 live、非闭合证据；正式执行仍须经 `test_reports/_harness/test_entry_adapter.py`（F40）。

| # | 命令（cwd=`scenarios` 或 `scenarios/oracles`） | 实测结果 |
|---|---|---|
| V1 | `python -c "import py_compile; py_compile.compile('oracles/registry.py', doraise=True)"` | registry compile OK |
| V2 | `python -c "import py_compile; py_compile.compile('runner.py', doraise=True)"` | runner compile OK |
| V3 | `python oracles/registry.py --validate` | `ok=true, total=84, O-1=19/O-2=29/O-2b=6/O-3=30, problems=[]` |
| V4 | `python oracles/registry.py --self-test` | `9/9 pass`（缺 fixture / pass+pair_ok / green fail / red 恒真 / selfcheck fail / live 未接 / validate / duplicate 拒绝 / timeout） |
| V5 | `python oracles/registry.py --summary` | `structural_wired=84, fixture_ready=0, runtime_default=UNDECIDABLE(external_not_wired)` |
| V6 | `python oracles/registry.py --check-runner .`（cwd=`scenarios`） | `cases_total=107, runner_external_total=107, registry_total=84, registered_in_runner=84, unregistered_out_of_scope=23, missing_from_runner=0, load_errors=[]` |
| V7 | runner `--list`（进程内 import 计数） | `total=107, by_channel={A:77, B:30}, by_category={...}, load_errors=[]`；B-U ids = 01..08 |
| V8 | `runner.py --channel A --case A-CON-01 --execute-external --oracle-registry oracles/registry.py --temp-dir <TEMP>` | `UNDECIDABLE` / `external_not_wired:missing_fixture`；`external.executed=true`；a1..a4 builtin pass，a5 external undecidable |
| V9 | `runner.py --channel A --case A-CON-01 --temp-dir <TEMP>`（默认关） | `UNDECIDABLE` / `external_not_wired:1`；`external.executed=false` |

**对齐结论**：

- registry 84 = O-1 19 + O-2 29 + O-2b 6 + O-3 30。
- runner 107 external 断言中，84 属 O 范围且全部命中 registry；**23 属 out-of-scope**（A-ALG 5 + A-FIX 2 + A-GIT 11 + A-ROOT 5），保持无 registry 条目 → `UNDECIDABLE(external_not_wired)`。
- `missing_from_runner=0`：registry 无任何 runner 中不存在的条目。

---

## 六、未接线 / fixture 缺口登记（不得写成 PASS）

| 项 | 缺口 | 运行时判定 |
|---|---|---|
| O-1（19） | 缺 `evidence_root/<case>/<assertion_id>.json`（module14 真实执行证据） | `UNDECIDABLE(external_not_wired:missing_fixture)` |
| O-2（29） | 同上（红队回归 raw runs / 判据结果） | 同上 |
| O-2b（6） | 同上 | 同上 |
| O-3（30） | **live 注入执行器未接线** + 缺 live 证据 | `UNDECIDABLE(live_injection_executor_not_wired)` |
| 23 out-of-scope external | A-ALG/A-FIX/A-GIT/A-ROOT 不在 O-1/O-2/O-3 | `UNDECIDABLE(external_not_wired:no_registry_entry)` |
| D-09（A-ALG-05 / A-CAL-02） | 18.55% 未复现；`de_false_escalation_rate` 仍缺陷版 | 接上也会暴露缺陷，**不是产品绿** |
| D-11（A-CAL-02） | held-out / p50/p95 raw runs 未执行 | 未执行 |

- **fixture-ready = 0**：本叶未伪造任何证据；`evidence_root` 现状无文件。
- 现有 `modules/模块14_崔判官系统/evidence/**` 为历史/其它面证据，**未**被本 registry 直接采信为 O-1/O-2/O-3 通过证据（避免口径漂移与假绿）。

---

## 七、四锚 / ledger 更新（append）

- `note.md`：新增 W2-D3 段（做到哪了 / 关键结论 / 三值 / 接续入口 / wall）。
- `tasks.md`：新增 §十六 W2-D3 接线登记（W2D3-REG / W2D3-RUNNER / W2D3-BU / W2D3-STATIC）。
- `checklist.md`：新增 D-12-O1/O2/O3/O2B/UNWIRED 的接线状态与证据映射。
- `topology.md`：新增 W2-D3 接线拓扑（registry → runner → evidence）。
- `spec.md`：追加定形层投影指针（不改既有 FC 条目）。
- `w2d_full_scope_brief.md`：末尾追加 W2-D3 续接指针。
- `ledger/w2d2_oracle_brief.md`：**不改**；由其 §七 未接线登记自然续接至本文件。

---

## 八、wall 与声明

- **性质**：纯静态读写 + 进程内 registry 自检 + runner 静态对齐 + 单案 smoke（temp 外置）。**未跑 live、未起 dev、未碰共享核 4096 / 桥 8770、未启动 550k、未改产品码 / public / current-note / DECISION_SHEET。**
- **wall**：静态验证批（V3–V6 四条命令）= **0.363s**；runner 案例加载 = **0.133s**；单案 smoke <2s；全叶 wall 见落款（非仪器化精确计时，不用于产品红/绿判据）。
- **三值**：**结构接线 = 已完成（84）**；**fixture-ready = 0**；**运行时 = 全部 `UNDECIDABLE(external_not_wired)`**；**f38 / V1.1 / FC / CP5 = 未闭合**；**O-1/O-2/O-3 均未通过（未接线证据）**。
- **不宣称**：本文件不把接线写成 O-1/O-2/O-3 全 PASS；不代 GN-004 裁决、不代人类 `[V]`。
- 落款：W2-D3 · 开工/结束见会话记录；全程 wall ≤5min（静态只读 + 秒级进程内检查 + 文档写入）。

---

## 续接：W2-D4 可执行 fixture（append-only，2026-11-08）

- **续接件** = [`w2d4_oracle_fixture.md`](./w2d4_oracle_fixture.md)。在**不改本文件 registry/runner** 的前提下，新增执行生产者（`modules/模块14_崔判官系统/oracles/**`），经 F40 正式执行 8 案。
- **本文件 §六「fixture-ready = 0」已被后续执行推进**：registry `fixture_ready` = **7**；全 84 = PASS 6 / FAIL 1 / UNDECIDABLE 77 / BLOCKED 0。
- **本文件静态结论仍有效**：接线 ≠ PASS；未 fixture 的 76 案与 O-3 live 30 仍 `UNDECIDABLE`。**三值：f38 / V1.1 / FC / CP5 仍未闭合。**
