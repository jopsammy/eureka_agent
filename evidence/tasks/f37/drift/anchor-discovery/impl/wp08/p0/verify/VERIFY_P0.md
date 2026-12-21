# GL-C / P0 独立核验（Leaf-4）· A-C02 / B-REC-01 / B-HOM-01

- 角色：GL-C / P0 独立核验叶（Leaf-4）
- 日期：2026-11-16
- 变更档：`.trae/documents/20261116_模块14_P0三红修复.md`
- 契约：`scenarios/RUN_REPORT.md §3/§4`、`scenarios/B/SCENARIOS.md §3.2/§3.4`
- 独立 harness：本目录 `independent_p0.py`（不 import 任何实现叶 smoke / 场景探针；只 import 产品 API `cui.*`、`u0_anchor_d2`）
- 性质：**只报独立数字与事实一致性；不判产品 PASS/FAIL；不宣称闭合。**

## 0. 结论先行

| 项 | 结论 | 依据 |
|---|---|---|
| A-C02 独立数字 | **数字可复现**（与产品语义一致） | 第二写者 `lock_status().result.reason=lock_held_in_process`、holder_pid/holder_instance 可读；`CUI-E-216` 仍拒；释放后可写；1e4 次观测 10000/10000 结果非空；RED 非恒真 |
| B-REC-01 独立数字 | **数字可复现**（与产品语义一致） | 1e4 语料；预算耗尽 `BUDGET_EXHAUSTED/partial/undecided/paused` + cursor 文件 + `cursor_fsynced=True`；`resume_from==last_key` 且不重头（4353+5647=10000）；complete/preempt 形态成立；RED 非恒真 |
| B-HOM-01 独立数字 | **数字可复现**（API 级，与产品语义一致） | PendingStore 实测 1 行（`homura_unavailable`、`closure_relevant=None`）；preflight 三态 REJECTED / PENDING_ARBITRATION / ALLOWED；P0 正则命中 `True/True/False`（行 331/343/350）；`.anchors` 零写、pending records 不变；RED 非恒真 |
| 代码事实 | **一致（语义）/ 部分 UNDECIDABLE（哈希基线）/ 3 处行号漂移** | 三文件语义事实逐项成立；实现叶未发布 sha256 基线 → 哈希比对 UNDECIDABLE；`runtime.py` 3 个声明行号偏移（不改变语义，见 §4.4） |
| 端到端闭合闸门 | **UNDECIDABLE（不可据此宣称）** | `closure_preflight` 仅 `compat.py` 定义，产品运行期无调用方（D-T 第 2 项）：API 级动态拒绝真实，但 runtime 内部闭合路径未接入 |
| F40 正式执行 | **PASS 5/5（仅表示脚本在墙内自然退出 0，不是产品判据）** | `evidence_f40/run2/summary.json`：PASS 5 / 其它 0；wall_violation=false 全部；orphans=0 全部 |

> 上述「数字可复现」仅指独立复算得到与产品实现语义一致的观测；产品 PASS/FAIL 与闭合归场景 owner / GN-004 / 人类。

## 1. 执行方式（F40 唯一入口 + 代码级墙）

- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）。
- 重活锁：`heavy_case_lock.py run --owner GL-C-P0-VERIFY --timeout 300 -- python ...adapter...`；状态 PASS、`timed_out=false`、elapsed 6.654s、锁已释放（`heavy_case_last_run.json`）。
- 墙：`case=120s` / `whole=120s` / `step=30s` / `stall=30s`；脚本内另有代码级墙（≤120s/案、stall 30s、RSS<1GB、avail≥6144MB、`finally` 清 temp）；子进程 `CREATE_NO_WINDOW`。
- 规模：仅 1e4；**未跑 1e6 / dev / live**；`scenarios/**` 只读且不运行其探针。
- 证据（九件套齐备）：`evidence_f40/run2/0{1..5}_independent_p0.py/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json`。

| adapter case | 脚本 case | status | wall_actual(s) | exit | wall_violation | orphans |
|---|---|---|---:|---:|---|---:|
| 01 | a_c02 | PASS | 2.622 | 0 | false | 0 |
| 02 | b_rec_01 | PASS | 1.094 | 0 | false | 0 |
| 03 | b_hom_01 | PASS | 1.073 | 0 | false | 0 |
| 04 | code_facts | PASS | 0.540 | 0 | false | 0 |
| 05 | redteam | PASS | 0.543 | 0 | false | 0 |

round：`PASS 5 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0`，`wall_actual_total=5.951s`；资源 child RSS max 62.4MB、avail min 10450.6MB。

## 2. A-C02 独立数字 vs 探针（并列）

| 观测 | P0 探针 / 实现叶 | 独立复算（run2） | 判读 |
|---|---|---|---|
| 第二写者 read_only/write_locked | true/true（RUN_REPORT） | true/true | 一致 |
| `lock_status().result` | **空**（P0 FAIL 的唯一失败子项） | **非空**，`reason=lock_held_in_process` | 数字可复现（修复面） |
| holder_pid / holder_instance | holder_pid 可见；叶1：pid 4464 / `pid-4464-f3e16c64e4cf` | pid 404 / `pid-404-5ab7269e8e01` | 形态一致；pid 随进程，不跨跑比较 |
| 第二写者 ingest | `CUI-E-216` | `CUI-E-216`（details 内也带 `result.reason`） | 一致（仍拒） |
| 1e4 规模 | 叶1 未做 1e4 | **10000/10000** 次 `lock_status()` 结果非空，reason 全为 `lock_held_in_process`，holder_pid 稳定 | 数字可复现 |
| 真跨进程（独立子进程持锁） | P0 为同进程第二实例（file branch 由 leaf1 手工 live holder 覆盖） | 子进程 pid 28300 持锁 → 父进程 `reason=lock_held`、holder_pid/instance 与子进程一致 | 一致（in-process 与 file/cross-process 两分支均落 `_result`） |
| 释放后可写 | C 可写、ingest accepted | lock.json 删除；C `read_only=false/write_locked=false`、`result.reason=acquired`、ingest accepted | 一致 |
| RED（result None 反事实） | — | `assert result is None` → **AssertionError**（`red_result_none.ok=true`） | 非恒真 |
| 附加 RED（ingest 成功反事实） | — | `assert code is None` → AssertionError | 非恒真 |

## 3. B-REC-01 独立数字 vs 探针（并列）

1e4 语料（sqlite，10000 blobs / 300000 bytes）：

| 观测 | 实现叶（Leaf-2 run2） | 独立复算（run2） | 判读 |
|---|---|---|---|
| full walk | files=10000 | files=10000 / bytes=300000 / `completed/complete` | 一致 |
| 预算耗尽 | `budget_s=0.009099`、files=5121 | `budget_s=0.013165`、files=4353 | 边界随实测全走时间，数值不可跨跑相等；形态一致 |
| 耗尽字段 | BUDGET_EXHAUSTED/partial/undecided/paused/cursor fsync | 全成立：`stop_reason=BUDGET_EXHAUSTED`、`coverage=partial`、`paused=true`、`undecided_ranges=[{from=last_key,reason=BUDGET_EXHAUSTED}]`、`cursor_fsynced=true` | 一致 |
| 游标文件 | 存在、schema/state=PAUSED、last_key 非空 | 同（`cui.reconcile.cursor/1`、PAUSED、last_key 非空、与 result 一致） | 一致 |
| 续跑 | `resume_from==last_key`；partial 6401 + resumed 3599 = 10000 | `resume_from==last_key`；partial 4353 + resumed **5647** = 10000；remaining 独立复算=5647 | 一致（不重头） |
| 完成态 | completed/complete/paused=false/undecided=[] | 同；files=10000；cursor 覆写 IDLE | 一致 |
| preempt | files=64、preempted/partial/paused、cursor PAUSED | files=64、同形态、`cursor_fsynced=true` | 一致（64 为 preempt_files 决定，确定值） |
| P0 探针 | `budget_exhausted_cursor_contract` **硬编码 False**（探针行 426） | 产品面独立数字全成立 | 探针不改则 P0 仍红（D-T 第 1 项） |
| RED（耗尽后 complete / 无字段 / 重头） | — | 三条反事实均 **AssertionError**（`red_complete_after_exhaustion` / `red_completed_after_exhaustion` / `red_budget_field_absent` / `red_resume_from_head` 全 ok） | 非恒真 |

## 4. 代码事实（file:line）

### 4.1 `cui/lock.py`

| 事实 | 位置 |
|---|---|
| `_acquire_once` | 247 |
| in-process holder 分支构造并落 `_result` | 259（reason）→ **264 `self._result = result`** |
| `_try_create_file()` 结果统一落 `_result`（acquired / lock_held / takeover_race_lost） | 266 → **274 `self._result = result`** |
| `status()` 读取 `_result.to_dict()` | 400 |
| `_held` 赋值仅 3 处：`__init__`=False / 仅 acquired 后=True / release=False | 144 / 270 / 336 |
| 释放清 `_result=None` | 337 |

结论：失败分支落 `_result`；`_held` 语义未变（`True` 仍只在 `result.acquired` 后设置）。

### 4.2 `cui/compat.py`

| 事实 | 位置 |
|---|---|
| `def closure_preflight` | 306 |
| 布尔字面 `"closure_relevant": True/True/False` | 331 / 343 / 350 |
| `.anchors` 引用 | 0（全文无） |
| pending records 修改 | 无（仅 `row.get("closure_relevant")` 读取） |

### 4.3 `cui/core/runtime.py`

| 事实 | 位置 |
|---|---|
| `def reconcile_walk` | 2420 |
| 游标原子写：`flush()` → `os.fsync(file)` → `os.replace` | 2503 / 2504 / 2505 |
| 目录 fsync best-effort（`os.open(dir)` + `os.fsync`，异常吞掉） | 2514–2526（`os.fsync` 2519） |
| `_load_resume_key`（仅 schema + PAUSED + last_key 非空） | 2472 |
| 续跑过滤 `pair[0] > resume_key` | 2575 |
| 新字段 `budget_exhausted/coverage/undecided_ranges/paused/resume_from/cursor_fsynced` | 2688 / 2689（及既有 coverage 处）/ 2690 / 2691 / 2692 / 2694 |
| `stop_reason` 预算覆盖 | 2673–2675 |

### 4.4 产品哈希 / mtime（与实现叶声明比对）

| 文件 | SHA256 | mtime | 行数 |
|---|---|---|---|
| `cui/lock.py` | `8db831fc7d644e05…b80a1202` | 2026-11-16 16:06:15 | 404 |
| `cui/compat.py` | `31d5eb04cf43c26e…a1242755e8` | 2026-11-16 16:06:22 | 569 |
| `cui/core/runtime.py` | `24d86faba56f32b3…b8a7ed` | 2026-11-16 16:07:00 | 2770 |

- **哈希：UNDECIDABLE**——实现叶报告只声明 file:line，未发布 sha256 基线，无法逐字比对；现行哈希已登记，供后续复核。
- **mtime：一致**——三文件均在变更档（16:00）之后、当日 16:06–16:07 落盘，此后未见改动迹象。
- **file:line：7/10 逐字一致，3 处偏移**（`runtime.py`）：`import json as _json` 声明 2469→实际 2460；续跑过滤声明 2533→实际 2575；`last_key` 跟踪声明 2617→实际 2614。语义均已用内容与运行验证覆盖，偏移不改变结论；作为实现叶声明精度问题登记。

## 5. D-T（测试缺陷 / 器械）逐项与影响

| # | D-T 项 | 事实 | 是否影响结论 |
|---|---|---|---|
| 1 | P0 探针 B-REC-01 硬编码 `False` | `probe_b_hom_rec_ret_scn.py:426` `case.check("budget_exhausted_cursor_contract", False, …)`，未更新 | **否**（产品面独立数字成立）；但 P0 场景仍显示红，需场景 owner 更新探针，不能据此翻绿 |
| 2 | `closure_preflight` 未接入 runtime 内部闭合路径 | 产品仓扫描：仅 `compat.py:306` 定义，0 处外部调用 | **部分**——API 级三态真实；「runtime 闭合拒绝」端到端不可观测，不得宣称 |
| 3 | tree fallback 续跑 key 无序 | `runtime.py:2560` 用 `self._tree.entries(root, None).items()`（dict 序），2575 用字典序 `>` 过滤 | **否（本轮）**——sqlite 走 `iter_oids_interruptible`（key 有序）；fallback 路径的误续跑风险保留为残差 |
| 4 | cursor 原子性 vs Windows 目录 fsync | 文件 `fsync`+`os.replace` 成立；Windows `os.open(dir, O_RDONLY)` 实测 `PermissionError`，产品 try/except 跳过 | **否**——`cursor_fsynced=True` 仅表示文件级原子落盘，不含目录项持久化 |
| 5 | cross-process vs in-process lock | 两分支均落 `_result`：in-process `lock_held_in_process`；真子进程 file branch `lock_held` + 子进程 pid/instance；A-C02 亦含真跨进程子进程 | **否**——两分支均复算通过 |
| 6 | P0 B-HOM-01 的 gate 判据是**静态扫描** | 探针行 264 只检查 `closure_gate_present`（正则扫源）；修复后静态必命中，而 runtime 未接入 | **部分**——静态扫描可「假绿」；动态 API 拒绝已独立验证，但不得当作 runtime 动态闸门 |
| 7 | 本 harness 自身 D-T1（run1） | 首跑 `release_removes_lock_file` 在 `c` 重建 lock.json 后重算，误报 false（run1 a_c02 FAIL） | **否**——器械缺陷（D-T1），已改为 close 后即时捕获，run2 全 PASS；run1 证据保留、不当作产品红 |

RED 非恒真汇总（两跑制之 RED 侧，均为预期 `AssertionError`）：A-C02 2 条、B-REC-01 4 条、B-HOM-01 2 条，全部 `ok=true`；对应 GREEN 侧断言同时通过。

## 6. 残差 / 未闭合

1. **哈希基线缺失**：实现叶未发布 sha256；当前值已登记，历史一致性无法回验（UNDECIDABLE）。
2. **runtime.py 3 处行号漂移**：实现叶声明与实际差 3–42 行（语义无关，但影响按行号复核）。
3. **闭合闸门端到端缺口**：`closure_preflight` 未被 runtime 闭合路径调用；B-HOM-01 只能证明 API 级拒绝，不能证明「产品闭合动作被拒」。
4. **P0 探针未更新**：B-REC-01 子项硬编码 False；B-HOM-01 依赖静态扫描（可能假绿）。需场景 owner 更新探针后由 P0 复核。
5. **tree fallback 续跑无序**：非 sqlite 回退路径可能少计/漏计；本轮未覆盖（登记）。
6. **Windows 目录 fsync 不可用**：cursor 仅文件级原子性。
7. **A-C02 跨进程持锁体为 raw `WriteLock` 子进程**：未启动第二个完整 runtime 进程；runtime 级跨进程行为沿同一文件分支（代码同源），但未做双 runtime 进程端到端。
8. **规模/环境**：仅 1e4；未跑 1e6 / dev / live / 1e5 包线。
9. **Budgets 时间敏感**：预算耗尽边界随实测全走时间变化（4353 vs 5121），仅形态/关系可跨跑比较。

## 7. 实际写过路径

- `test_reports/f37/drift/anchor-discovery/impl/wp08/p0/verify/independent_p0.py`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/p0/verify/independent_result.json`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/p0/verify/evidence/{a_c02,b_rec_01,b_hom_01,code_facts,redteam}.json`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/p0/verify/evidence_f40/run1/**`（首跑，含 harness D-T1 记录）
- `test_reports/f37/drift/anchor-discovery/impl/wp08/p0/verify/evidence_f40/run2/**`
- `test_reports/f37/drift/anchor-discovery/impl/wp08/p0/verify/VERIFY_P0.md`（本文件）
- 附：`test_reports/_harness/heavy_case_last_run.json`（heavy lock 运行记录，工具自写）

未写：产品、`scenarios/**`、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根锚点。

## 8. 复算命令（run2）

```powershell
python test_reports\_harness\heavy_case_lock.py run --owner GL-C-P0-VERIFY --timeout 300 -- `
  python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\verify\independent_p0.py --script-arg a_c02 `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\verify\independent_p0.py --script-arg b_rec_01 `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\verify\independent_p0.py --script-arg b_hom_01 `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\verify\independent_p0.py --script-arg code_facts `
  --script test_reports\f37\drift\anchor-discovery\impl\wp08\p0\verify\independent_p0.py --script-arg redteam `
  --parallel 1 --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports\f37\drift\anchor-discovery\impl\wp08\p0\verify\evidence_f40\run2 `
  --json-out test_reports\f37\drift\anchor-discovery\impl\wp08\p0\verify\evidence_f40\run2\summary.json
```

> 本报告不改变任何产品契约、锚点或闭合结论；产品红/绿、P0 场景 verdict 归场景 owner，闭合归 GN-004 与人类。
