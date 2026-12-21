# W5-D1（L1）· f38 fixtures 静态扩张叶报告（O-1 残余可执行化）

> **叶身份**：W5-D1（L1），f38 fixtures group lead 之下执行；**未向下建叶**（未建下级 subagent）。
> **性质**：静态 fixture/probe 构建 + 真实求值（纯进程内 / 纯内存 + 系统 temp；不跑 live、不启 dev、不碰共享核/桥/550k）。
> **组级契约**：[`../GROUP_CONTRACT.md`](../GROUP_CONTRACT.md)（schema / 红先证 / 写面 / 时间墙 / 四值纪律，逐字执行）。
> **三值**：本叶 = **执行级完成**；**f38 / V1.1 / CP5 仍未闭合**；不宣称任何产品闭合，不代 GN-004、不代人类 `[V]`。

---

## 一、四锚已读（原文）

`四锚已读: spec.md / topology.md / tasks.md / checklist.md（2026-11-12T11:50Z 前后）`

| 文件 | 读到的活性段 |
|---|---|
| `.trae/specs/f38-cui-panguan-system/spec.md` | 结构 + 执行/证据面相关段 |
| `.trae/specs/f38-cui-panguan-system/topology.md` | W2-D 系列现行活性段 |
| `.trae/specs/f38-cui-panguan-system/tasks.md` | §十四–§二十（W2-D / W2-D2..W2-D7 全文） |
| `.trae/specs/f38-cui-panguan-system/checklist.md` | §W2-D3..§W2-D7 |
| `.trae/specs/f38-cui-panguan-system/note.md` | W2-D / W2-D2..W2-D7 追加段 |
| `.trae/specs/f38-cui-panguan-system/ledger/w2d7_oracle_fixture4.md` | 全文 |

另读（只读）：`scenarios/oracles/registry.py`、`scenarios/a_contract.yaml`、`a_fault.yaml`、`a_performance.yaml`、`a_calibration_crossdomain.yaml`；实现 `bench/wp3_od.py`、`cui/api.py`、`cui/core/{runtime,journal,coverage,checkpoint,rollback}.py`、`cui/types.py`、`track_b/{tree,manifest,cas}.py`、`oracles/executable.py`、`tests/test_cui_anti_disaster.py`。旧阶段段未逐行重读（本叶只产出新证据，不改旧结论）。

---

## 二、逐 case 三值

| case / assertion | 结果 | 状态 | 证据 |
|---|---|---|---|
| A-PERF-01 / A-PERF-01-a2 | **fixture** | **pass** | `modules/模块14_崔判官系统/evidence/oracle/A-PERF-01/A-PERF-01-a2.json` |
| A-PERF-02 / A-PERF-02-a2 | probe | undecidable | `.../evidence/oracle/_probes/A-PERF-02.json` |
| A-FI-02 / A-FI-02-a2 | probe | undecidable | `.../evidence/oracle/_probes/A-FI-02.json` |
| A-CAL-02 / A-CAL-02-a2 | probe | undecidable | `.../evidence/oracle/_probes/A-CAL-02.json` |
| A-CON-02 / A-CON-02-a3 | probe | undecidable | `.../evidence/oracle/_probes/A-CON-02.json` |

> `fixture-ready` 只 +1（A-PERF-01）；4 条 probe **不得**使 `fixture_ready` 增加，只落 `_probes/`。

---

## 三、A-PERF-01（真实静态 bench fixture，PASS）

**判据（YAML）**：`DJCT-D0<=10 and DJCT-D10<=50 and DJCT-D100<=300 and DJCT-FLAT<=5`（ms）。

**实现**：`track_b.cas.MemoryCAS` + `track_b.tree.TreeStore.apply` + `track_b.manifest.{make_manifest,Registry}`，镜像 `bench/wp3_od.py` 的 `_build` / `_measure`（delta=0/10/100，2k 与 70k 两棵树，reps=7，p50=median）；**未调用 `bench.run()`**；临时目录 = `tempfile.mkdtemp()`（系统 temp），`finally` 清理。

| 指标 | 实测 | 门限 | 结果 |
|---|---|---|---|
| p50 D0（70k） | **5.190 ms** | ≤10 | pass |
| p50 D10（70k） | **7.895 ms** | ≤50 | pass |
| p50 D100（70k） | **32.291 ms** | ≤300 | pass |
| p50 D10（2k） | 8.311 ms | — | — |
| **FLAT** = \|p50_70k_D10 − p50_2k_D10\| | **0.415 ms** | ≤5 | pass |
| build_2k / build_70k | 0.253 s / 7.562 s | — | — |
| reps | 7 | — | — |
| 进程 RSS（构建+量完） | 324.7 MB | <1024 | — |

> 上表 = **最终正式轮**（`f40_final_20261112T1153Z`，fixture `generated_at=2026-11-12T11:53:04Z`）实测值；早前探路轮数值略异（D0=5.061 / D10=8.742 / D100=34.290 / FLAT=1.255），两轮均满足全部门限。

**红先证（两跑制）**：RED = 反事实断言 `not(D0<=10 and D10<=50 and D100<=300 and FLAT<=5)`，实测 `observed=AssertionError`、`red.passed=false`；GREEN = 正向断言 `assert gates_ok`，`green.passed=true`。`red_first={expected:"AssertionError",observed:"AssertionError",ok:true}`。

**registry 求值**：`status=pass`、`pair_ok=true`、`reason=all_external_pass`（见 `selfcheck_report.json`）。

---

## 四、probe 明细（UNDECIDABLE，全部真实测量可测部分）

> 共同口径：必需 clause 不可测 → `UNDECIDABLE`；`probe_only=true`；不写 `<case>/<assertion>.json`；不改变 registry verdict。

### A-PERF-02（RTO/550k）
- **已实测（真实入口）**：`tests/test_cui_anti_disaster.py::test_a_rto`（`EVIDENCE_DIR` 重定向到 temp，不写产品证据）→ RTO-SINGLE `p95=1.047ms`(n=24, verified=true, pass=true)；RTO-FULL `p50=228.618ms`(n=20, pass=true)。
- **缺失**：`K550-TIME<=600`、`K550-MEM<=150`、`max(rss)<=1024MB` —— **550k 未授权/未测**；`cui/api.py` 仍 `rto_ms=null`。
- `reason` = `required_clause_unmeasurable:550k_not_authorized`。

### A-FI-02（半写 / watcher 静默丢 / 盘满）
- **已实测**：真实 fs runtime 写入后向 `journal.log` 追加 4 字节坏尾 → 重开恢复 `torn=true`、`code=CUI-E-306`、`truncated_bytes=4`、`valid_offset=2313`、`last_seq=4`（tear 被检测）；`classify_coverage(q_event=1, window_end=5)` → `partial`，对照 `complete` 用例 → `complete`（watcher_loss ⇒ coverage≠complete 成立）。
- **缺失**：`disk_full_code=='CUI-E-208'`（全仓扫描：仅 `cui/errors.py` / `cui_contract.py` 的错误码表引用，**0 个 raise 站点**）；`tear_marked_undecidable`（实测 `status.last_coverage=complete`、`healthz.state=ready`，torn 尾被截断后**未**显式标记 undecidable —— 机器可读标记不存在）。
- `reason` = `required_clause_unmeasurable:disk_full_code==`。

### A-CAL-02（35 格 × 13 指标）
- **已实测**：`cui_validation` 公开面枚举 —— 仅 `calibration_error`（单样本 ECE），无 grid / cross-domain / held-out 入口（`grid_like_functions=[]`）；`evidence/cui/verify/xd_ece/` 不存在、无交叉域 raw-run 产物。
- **缺失**：`cells==35`、`metrics_per_cell==13`、`n_total==21000`、`XD-ECE<=0.06`、`XD-ECE-TRANS<=0.035`、`de_corrected_false_escalation<=0.05`。
- **未合成任何数据**。`reason` = `required_clause_unmeasurable:no_35x13_raw_runs`。

### A-CON-02（ref 幂等 / capability 单次 / healthz 版本）
- **已实测（真实 `cui.api.create_runtime`）**：`checkpoint()` 后 `checkpoint_ref()` 两次 → 完全一致（`root/seq/manifest_oid/coverage` 全等，`ref_idempotent=true`）；`issue_capability` → 首次 `verify_capability.valid=true`，二次（used）→ `code=CUI-E-401 reason=already_used`（`capability_single_use=true`）。
- **缺失**：`healthz.version=='1.0.0'` —— healthz 键集 = `{state,last_seq,last_root,revert_enabled,reason,read_only}`，**无 version**；`runtime.status()["v"]="cui.core/1.0.0"`（字段名与位置均漂移）。
- `reason` = `required_clause_unmeasurable:healthz.version`。

---

## 五、registry 自检（真实求值）

由 `selfcheck_l1.py`（经 F40 运行）逐条求值：`selfcheck_report.json`

```
registry_validate: ok=true, total=84 (O-1 19 / O-2 29 / O-2b 6 / O-3 30)
A-PERF-01-a2 -> pass (fixture present, pair_ok=true)
A-PERF-02-a2 / A-FI-02-a2 / A-CAL-02-a2 / A-CON-02-a3 -> undecidable (missing_fixture)
fixture_ready: 28   (baseline 26 + 本叶 1 = 27；并发旁叶同时新增 RT-U-15 = +1 → 观察到 28)
a_perf01_ready: true ; problems: []
```

> **口径说明**：本叶对 `fixture_ready` 的贡献恰为 **+1**（26→27）。观察值 28 中包含并发旁叶（L2）新增的 `RT-U-15/RT-U-15-a2`；该文件非本叶写面，本叶未触碰。`concurrent_extra_fixture_ready=1` 已记录。

---

## 六、F40 执行与 wall / 资源

**最终正式轮**（6 case 全绿）：`f40_final_20261112T1153Z/summary.json`
- `run_id=20261112T115256Z_23220`；`counts={PASS:6, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`；`exit_code=0`
- **`wall_actual_total=17.323s`**（≤300s）；逐案 wall：APERF01 8.857s / APERF02 6.236s / AFI02 0.534s / ACAL02 0.534s / ACON02 0.548s / SELFCHECK 0.545s
- 墙参数：case=120s / whole=300s（`--approved-overrun`, `approval-ref=f38-W5D1-fixtures5-20261112`）/ step=30s / stall=30s / `--no-window` / `--parallel 1`
- 资源：`avail_mb_min=7620.1`（≥6144）；child RSS 峰值 **348.09MB**（A-PERF-01，<1024）；adapter RSS ≤27.7MB；逐案 `orphans` 无残留；`blocked_reason=null`。

**修复历史（诚实登记，均属测试器械缺陷，未据此判产品红）**：
| run | 结果 | 原因 |
|---|---|---|
| `f40_20261112T115052Z` | 5 PASS / 1 FAIL | ACON02 器械缺陷：空 runtime 直接 `checkpoint_ref()` → `CuiError:no published checkpoint root`（D-T3 fixture 前置缺失）→ 修复：先 `checkpoint()` 再取 ref |
| `f40_20261112T1151r2` | ACON02 FAIL + SELFCHECK PASS | 器械缺陷：`dict(Capability)` → `TypeError`（D-T2 器械）→ 改为属性构造 |
| `f40_20261112T1152r3` | ACON02 FAIL | 器械缺陷：`CheckpointRef` 不可 JSON 序列化（D-T2）→ 改为 `.full()` |
| `f40_20261112T1152r4` | ACON02 PASS（单案复跑） | 修复确认 |
| `f40_final_20261112T1153Z` | **6/6 PASS** | 最终正式轮 |

> 上述失败均为生成器/观测代码缺陷（对应 §4.13 `D-T2`/`D-T3`），期间未把失败写成产品红，也未放宽任何门限或判据。

---

## 七、未闭合项

1. **A-PERF-02**：RTO 已实测通过，但 550k（`K550-TIME<=600` / `K550-MEM<=150` / 全程 RSS 采样）需人类逐轮授权；未授权前保持 UNDECIDABLE。
2. **A-FI-02**：`disk_full → CUI-E-208` 无实现 raise 路径；`tear_marked_undecidable` 无机器可读标记（torn 尾截断后 runtime 仍 ready、coverage=complete）。二者需实现/契约 owner 决策，本叶不改产品码。
3. **A-CAL-02**：需真实 35 格 × 13 指标 × 21000 raw runs 的校准 harness；禁止合成数据。
4. **A-CON-02**：`healthz.version` 与冻结字段集漂移（spec/impl drift），需 owner 统一口径；按人类既定指令保持 UNDECIDABLE。
5. 本叶未改 registry / YAML / `oracles/executable.py` / 任何产品码；所有结论只经 registry 证据契约求值。

---

## 八、写面与纪律合规

- **写入**：`test_reports/f38/fixtures5_20261112/L1_w5d1_20261112/**`（`gen_l1.py` / `selfcheck_l1.py` / `cases.json` / `leaf_report.md` / `selfcheck_report.json` / `f40_*` 证据）；`modules/模块14_崔判官系统/evidence/oracle/A-PERF-01/A-PERF-01-a2.json`；`.../evidence/oracle/_probes/{A-PERF-02,A-FI-02,A-CAL-02,A-CON-02}.json`。
- **未写**：`oracles/executable.py`、`tests/**`、产品码、`.trae/specs/**`、`public/**`、`.eureka/**`、`current-note.md`、rules、根 AGENTS、f34；未触碰旁叶 `_probes/*`（只按名单覆盖本叶 4 个）。
- **未启** dev/live/CDP/共享核/桥；未跑 550k；未按进程名 kill；所有临时目录 `finally` 清理。
- 生成器内建 `time.monotonic` 截止（默认 100s）+ 单步 deadline + PROGRESS heartbeat；正式执行全部经 F40 唯一入口。

---

## 九、三值

| 项 | 三值 |
|---|---|
| 本叶（W5-D1） | **执行级完成**（1 fixture pass + 4 真实 probe）；≠ 产品闭合 |
| f38 / V1.1 / CP5 | **未闭合** |
| O-1 残 5 | A-PERF-01 转 fixture；A-PERF-02 / A-FI-02 / A-CAL-02 / A-CON-02 仍 UNDECIDABLE（probe） |
| RTO/SA/550k | RTO 已实测（本叶 probe）；550k 未授权/未测 |
| RT-H0-04 | 仍 FAIL（本叶未触碰） |
