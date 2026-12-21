# f38 fixtures 静态扩张 · W5 组级契约（group lead 冻结 v1，2026-11-12）

> 性质：**组级共享口径与写面契约**（非规范锚点，不产生产品闭合）。基线 = registry 84 / fixture-ready 26（`w2d7_fixture4_20261108_a`）。
> 目标：在**不跑 live / 不启 dev / 不改产品核 / 不改 registry 与 YAML / 不碰 550k**前提下，按 registry 尽量把残余 28 条（O-1 5 / O-2 18 / O-2b 5；O-3 30 为 live，排除）推进为可执行 fixture；不可测者落**真实 probe**，不得冒充 fixture。

## 一、四层状态（口径固定）

| 层 | 含义 | 本组是否可动 |
|---|---|---|
| ① 结构接线 84 | registry `(case_id, assertion_id)` 条目 | **只读** |
| ② oracle callable 33 | `modules/模块14_崔判官系统/oracles/executable.py` | **只读**（本批写面不含产品码） |
| ③ fixture-ready 26 | `evidence/oracle/<case>/<assertion>.json` 存在且被 registry 消费 | **本组扩张对象** |
| ④ 产品 verdict | registry 求值 pass/fail/undecidable | **只登记，不宣称闭合** |

> `fixture-ready` ≠ 产品绿。产品 verdict 只由 registry 证据契约求值；`UNDECIDABLE` 不是绿。
> `RT-H0-04` 保持 **FAIL**，任何叶子**不得改判、不得覆盖其证据**。

## 二、fixture 证据契约（registry 消费；必须严格满足）

路径：`modules/模块14_崔判官系统/evidence/oracle/<case_id>/<assertion_id>.json`

```json
{
  "case_id": "<registry case_id>",
  "assertion_id": "<registry assertion_id，逐字一致>",
  "passed": true,
  "reason": "all_measurable_clauses_true",
  "detail": "<人读摘要：实测数值 + 门限>",
  "red":   {"passed": false, "detail": "<反事实断言（必须为假）>"},
  "green": {"passed": true,  "detail": "<正向断言（真实测量满足门限）>"},
  "selfcheck": {"observation_occurred": true, "witness": {"functions": ["..."], "counts": {"...": 0}}},
  "evidence": {"<raw measured numbers>": "..."},
  "red_first": {"expected": "AssertionError", "observed": "AssertionError", "ok": true},
  "generated_by": "<leaf generator module>",
  "generated_at": "<UTC ISO8601>"
}
```

硬要求：
1. `red.passed` 必须为 `false`；`green.passed` 必须为 `true`（registry `pair_ok = green and not red`）。
2. `selfcheck` 必须非空、`observation_occurred=true`、`witness` 含真实被测函数名与实测计数；**观测动作未发生 → 只能 probe**。
3. `evidence` 必须含**原始实测值**（毫秒/计数/比率/错误码），不得只写布尔。
4. **红先证**：先用反事实断言（故意错）证明能红（期望 `AssertionError`），再跑正向断言；`red_first` 必填。两跑都必须实际执行。
5. 真实实现：必须 import `cui` / `track_b` / `cui_validation` / `cui_sigma` 等真实模块求值；**禁止读旧 evidence 复制、禁止合成数据、禁止硬编码结论**。
6. 生成后必须**由 registry 求值可复现**：`status=pass`（或真实 `fail`，仅当测量确实门限不满足）。

## 三、probe 证据契约（UNDECIDABLE 专用）

路径：`modules/模块14_崔判官系统/evidence/oracle/_probes/<case_id>.json`（**绝不写 `<case>/<assertion>.json`**）

```json
{
  "case_id": "...", "assertion_id": "...",
  "status": "undecidable", "passed": null, "pair_ok": null,
  "reason": "required_clause_unmeasurable:<clause>",
  "detail": "<已实测什么 + 缺什么>",
  "green": {"passed": null, "detail": ""},
  "red":   {"passed": null, "detail": ""},
  "selfcheck": {"observation_occurred": true, "witness": {"functions": ["..."], "counts": {"...": 0}}},
  "evidence": {"<已实测原始值>": "..."},
  "missing_clauses": ["<逐条 oracle clause 缺失项>"],
  "probe_only": true
}
```

硬要求：
1. probe **不得**使 `fixture_ready` 增加——只落 `_probes/`。
2. `missing_clauses` 必须逐条对应 YAML `assertions[].oracle` 或 registry 描述的必需 clause。
3. 已实测部分必须真实（例如已调用 `fit_RD` / `a8_prime` / `ControlServer.restore` 等），`witness` 列函数名。
4. 既有 probe（A-CON-02 / RT-H1-03 / RT-H1-05 / RT-H2-02 / RT-H3-02 / RT-H3-03 / RT-U-19）**允许更新为更完整实测**，但**不得改其在 registry 的 UNDECIDABLE 语义**（写 `_probes/` 不改变 verdict）。

## 四、执行与时间墙（强制）

1. **唯一入口**：所有正式执行必须经
   `python test_reports/_harness/test_entry_adapter.py --script <gen.py> --script-arg --case --script-arg <ID> ... --evidence-dir test_reports/f38/fixtures5_20261112/<leaf>/f40_<run>/ --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref f38-W5D<leaf>-fixtures5-20261112 --rss-limit-mb 1024 --avail-floor-mb 6144 --no-window --parallel 1`
   - 单案 ≤120s；整片 ≤300s；禁 `>300s`（无人类逐轮授权）；禁 `sleep` 长循环。
2. 生成器内建：`time.monotonic` deadline、单步超时、`finally` 清理自建临时目录；git 子进程必须用 plumbing（自带无窗 + Deadline）或 `creationflags=0x08000000` + `timeout`。
3. 资源门：spawn 前 `free >= 6144MB`；本进程树 RSS < 1GB；不得启 dev / CDP / 共享核 4096 / 桥 8770 / 23333。
4. **禁按进程名 kill**；只清自建 PID/临时目录。
5. 不改写 `public/**`、`.trae/specs/**`（本组契约另批由 group lead append）、`current-note.md`、rules、根 `AGENTS.md`、f34、`modules/**` 产品码。

## 五、写面（逐叶独立，禁止交叉）

| 叶 | 独占 case 集 | 可写路径 |
|---|---|---|
| L1 (W5-D1) | A-PERF-01 / A-PERF-02 / A-FI-02 / A-CAL-02 / A-CON-02 | `test_reports/f38/fixtures5_20261112/L1_*/**`；`evidence/oracle/A-PERF-01/**`；`evidence/oracle/_probes/{A-PERF-02,A-FI-02,A-CAL-02,A-CON-02}.json` |
| L2 (W5-D2) | RT-U-15 / RT-U-17 / RT-U-18 / RT-U-19 / RT-U-20 | `.../L2_*/**`；`evidence/oracle/RT-U-15/**`；`_probes/{RT-U-17,RT-U-18,RT-U-19,RT-U-20}.json` |
| L3 (W5-D3) | RT-H1-01..05 / RT-H3-01..04 / RT-NEW-01..02 | `.../L3_*/**`；`_probes/{RT-H1-01,RT-H1-02,RT-H1-03,RT-H1-04,RT-H1-05,RT-H3-01,RT-H3-02,RT-H3-03,RT-H3-04,RT-NEW-01,RT-NEW-02}.json` |
| L4 (W5-D4) | RT-H2-02 / RT-H2-03 / RT-H2-05 / RT-H2-07 / RT-H2-08 / RT-H2-09 / RT-H2-10 | `.../L4_*/**`；`_probes/{RT-H2-02,RT-H2-03,RT-H2-05,RT-H2-07,RT-H2-08,RT-H2-09,RT-H2-10}.json` |

## 六、已核实的可行性锚（group lead 预检，不代替叶的独立测量）

- **A-PERF-01 可行（静态 bench，纯内存）**：`bench/wp3_od.py` 提供 `_build(F)` / `_measure(tree,reg,root,delta,reps)`；本机预检 2k build 0.24s、70k build 8.47s、D0=5.89ms、D10=8.34ms、D100=23.23ms、70k-D10=11.48ms → FLAT=3.14ms。**必须自建测量（不要调用 `bench.run()`，它会写产品 evidence/data）**，临时目录落系统 temp 并清理。
- **RT-U-15 可行（受控 git 子进程）**：`git 2.52.0.windows.1` 可用；`cui.adapters.git` 硬化含 `core.hooksPath=<empty>` / `core.fsmonitor=false` / `--no-filters` / `GIT_CONFIG_NOSYSTEM=1` / `GIT_CONFIG_GLOBAL=<empty>` / `protocol.*.allow=never`，且 `GitPlumbing._validate_extra_env` 拒绝 `GIT_*` 注入。可用 sentinel 标记文件 + socket 计数实测 `hooks_exec/filter_exec/alias_exec/fsmonitor_exec/outbound`。
- **其余 26 条**（A-CON-02 / A-PERF-02 / A-FI-02 / A-CAL-02 / RT-U-17/18/19/20 / H1 5 / H2 7 / H3 4 / NEW 2）按 `fixtures_static_20261110/REPORT.md §三~§五` 仍缺实现面/口径/550k 授权；叶子须**独立复核**，确不可测 → probe，**不得为凑数造 fixture**。

## 七、叶交付物（每个叶子必交）

1. `test_reports/f38/fixtures5_20261112/<leaf>/leaf_report.md`：逐 case 三值 + 判据 + 实测值 + 证据路径 + 未闭合项 + wall 实测。
2. `test_reports/f38/fixtures5_20261112/<leaf>/cases.json`：机器可读数组 `[{case_id, assertion_id, result: fixture|probe, status: pass|fail|undecidable, evidence_path, reason}]`。
3. `test_reports/f38/fixtures5_20261112/<leaf>/f40_<run>/summary.json`（F40 适配器证据）。
4. 生成器源码（`gen_*.py`）留在叶目录，可复跑。

## 八、合并与验收（group lead）

- 我独立复跑 registry 全 84 求值 + 复跑两个新 fixture 生成器（同 entry adapter，独立 evidence dir）后，才计入 ready 数。
- 只登记；**不宣称 f38 / V1.1 / CP5 闭合**；不改 `RT-H0-04`。
- 落账：`test_reports/f38/fixtures5_20261112/GROUP_LEDGER.md` + f38 `note.md` / `tasks.md` **append-only**。
