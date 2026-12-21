# E1 · 器械自检与红先证（SELFCHECK）

> 范围：本叶新增的**观测/判定器械**（`gen_registry_matrix.py`、`gen_expandable.py`、`e1_classify.py`）。
> 产品判据未被新增或修改；`RT-H0-04` 的判定与证据均未触碰。
> 所有执行均经 F40 唯一入口（`test_reports/_harness/test_entry_adapter.py`）。

---

## 一、观测动作发生性（证明「看的是真文件、真求值」）

| 自检项 | 期望 | 实测 | 证据 |
|---|---|---|---|
| registry 求值行数 | 84 | **84**（`PROGRESS done total=84`；`validate.ok=true`） | `f40_final_20261113/E1_registry_matrix/stdout.log` |
| 阶段分布 | 19/29/6/30 | **19 / 29 / 6 / 30** | `registry_matrix.json.by_phase` |
| fixture 路径命中 | 28/28 存在 | **28/28** | `Test-Path` 遍历 `evidence_path`（见下命令） |
| probe 路径命中 | 26/26 存在 | **26/26** | 遍历 `probe_path` |
| probe 未污染 fixture | 0 重叠 | 28 ready 行 `probe_path=null`；26 非 ready 行 `fixture_ready=false` | `registry_matrix.json.rows` |
| 产品 verdict 计数 | 27/1/56/0 | **27 pass / 1 fail / 56 undecidable / 0 blocked** | 同上 + `verify_report.json.product_verdicts` |
| RT-H0-04 观测 | fail + external_failed | **fail / external_failed / pair_ok=false / green=false** | `registry_matrix.json.rt_h0_04` |

可复算自检命令（只读）：

```powershell
$m = Get-Content registry_matrix.json -Raw -Encoding UTF8 | ConvertFrom-Json
(@($m.rows | Where-Object { $_.fixture_ready -and (Test-Path -LiteralPath $_.evidence_path) }).Count)  # -> 28
(@($m.rows | Where-Object { -not $_.fixture_ready -and $_.probe_path -and (Test-Path -LiteralPath $_.probe_path) }).Count)  # -> 26
```

> 判定：观测动作**确实发生**（读到 28 个 fixture 文件与 26 个 probe 文件的内容并完成求值），本报告数字可判。

---

## 二、红先证（两跑制；新增判据 = `gen_expandable` 的 fail-closed 全覆盖）

### 2.1 RED（期望非零退出 / AssertionError 等价）

- 构造：把 `registry_matrix.json` 中一条非 ready、非 O-3 的行 `RT-H1-01` 篡改为未分类的 `RT-H1-99`（其余行不动），作为 `selftest_red/registry_matrix.json`。
- 命令：F40 adapter `--script gen_expandable.py --out-dir ...\selftest_red`（case=`E1_expandable_RED2`）。
- 期望：退出码 1，`problems=["unclassified_non_ready:RT-H1-99"]`，`classified_rows=55 != non_ready=56`。
- 实测：**rc=1 / status=FAIL**；stdout：
  `"classified_rows": 55`、`"problems": ["unclassified_non_ready:RT-H1-99"]`。
- 证据：`f40_verify_20261113/E1_expandable_RED2/{result.json,stdout.log}` + `selftest_red/expandable.json`。

### 2.2 GREEN（正向通过）

- 命令：F40 adapter 终轮三案（matrix / verify_fixture_report / expandable），`--expect-fixture-ready 28`。
- 期望：rc=0，`classified_rows=56`，`static_now=0`，`problems=[]`。
- 实测：**3/3 PASS，exit_code=0**；`"classified_rows": 56`、`"class_counts": {human_needed:3, live_needed:33, impl_needed:20}`、`"problems": []`。
- 证据：`f40_final_20261113/summary.json` + 各 case `stdout.log`。

### 2.3 结论

判据**非恒真**：RED 能在输入缺失分类时明确失败，GREEN 在真实输入上通过 → 两跑成立。

---

## 三、器械缺陷登记（D-T2，非产品红）

- 首次 RED 输入由 PowerShell `Set-Content -Encoding UTF8` 写入，带 BOM；`json.load(open(..., encoding="utf-8"))` 报 `Unexpected UTF-8 BOM`，RED 因**器械输入编码**失败，而非目标判据失败。
- 处置：改用 `UTF8Encoding($false)` 重写输入（首字节 `{`），重跑得有效 RED（`E1_expandable_RED2`）。首次失败运行保留为 `E1_expandable_RED`，**不作为产品红/绿证据**。
- 分类：`D-T2`（器械/夹具缺陷），已排除；不影响结论。

---

## 四、未触碰项核对

| 项 | 状态 |
|---|---|
| `modules/**` 产品码 / `executable.py` / `registry.py` / YAML | 未写（只读 import / 只读加载） |
| `evidence/oracle/**` 的 fixture / probe | 未新增、未修改、未覆盖 |
| `RT-H0-04` 判定与证据 | 未改判、未覆盖（保持 FAIL） |
| `public/**` / `.trae/specs/**` / `current-note.md` / `note.md` / rules / 根 `AGENTS.md` | 未写 |
| live / dev / CDP / 550k / 共享核 / 桥 / Cherry | 未启、未连 |
| 进程清理 | `orphans=[]`；只记录自身 PID，无按名 kill |
