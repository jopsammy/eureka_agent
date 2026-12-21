# WP-06 Leaf-3 独立核验报告（冷启动分片）

- 日期：2026-11-15
- 角色：WP-06 **Leaf-3（独立核验叶，general）**；**非**产品作者、**非**探针作者、**非**中层
- 写面：仅 `test_reports/f37/drift/anchor-discovery/impl/wp06/verify/**`（产品 / `public/**` / `.anchors/**` / `.eureka/**` / `.trae/**` / 兄弟证据 / 根 `AGENTS.md` / `current-note.md` 均未改）
- 独立性声明：**不采信** Leaf-1/Leaf-2 自述；本报告所有数字来自 `verify/verify_wp06.py` 独立构造/独立复跑/独立复算；**未 import** Leaf-2 探针断言（探针仅以“隔离包装”方式复跑作交叉核对，见 §2.2）。只 import 产品 `cui.core.sharding` + stdlib + `jsonschema`。
- 性质：**独立核验结论，不是闭合声明**；不宣称 WP-06 合流 / GN-004 / 阶段闭合。

---

## 0. 四要素速览

| 要素 | 内容 |
|---|---|
| **工程过程** | 只读四锚(§10.4/§13.2.5/§13.3.7 D6/I-7)+两 schema+组契约+产品+Leaf 产物+F40 → 写独立 verifier → 直接 smoke（排障，非证据）→ 经 F40+全局重活锁正式复跑 3 轮（verifier / probe all / probe f38）→ 独立复算与代码审查 → 本报告。 |
| **交接状态** | 独立核验**已执行完毕**；14 项判据面全部独立复跑；**57 条独立判据 = 54 PASS / 3 FAIL / 0 UNDECIDABLE**；发现 **2 条 P1** 产品问题（见 §5）。 |
| **最终结果** | 数据正确性（1e5 行数/唯一/去重、五值互异、I-7、旧代回退、发布竞态、静态 review）**PASS**；**resume 跨进程不复用已 complete 片（P1）**；**`read_shard(ok)` 携带 `items` 违反冻结 `Readiness` schema（P1）**。 |
| **残差** | 1e6 未跑（按要求）；性能 ratio 与 Leaf-2 差 >20% 判为 D-T4/环境负载差异；Python `__pycache__` 字节码缓存可能被 import 刷新（非产品源码改动）；未见 BLOCKED/UNDECIDABLE/STALL/TIMEOUT。 |

---

## 1. 输入与证据落点

| 类别 | 路径 |
|---|---|
| 独立 verifier | `impl/wp06/verify/verify_wp06.py` |
| 独立最小复现（resume） | `impl/wp06/verify/repro_resume.py` |
| 探针隔离复跑包装 | `impl/wp06/verify/rerun_probe_isolated.py` |
| 独立输出 | `verify/independent.json` / `verify/schema.json` / `verify/race.json` / `verify/verify_stdout.log` |
| F40 九件套 | `verify/runs/verify_core/**`、`verify/runs/probe_all/**`、`verify/runs/probe_f38/**` |
| 探针隔离产物 | `verify/rerun/artifacts/**`、`verify/rerun/runs/**`（**未写** Leaf-2 的 `impl/wp06/artifacts/**` / `runs/**`，见 §2.2） |

> **写面处理（须披露）**：Leaf-1/2 的 `artifacts/**`、`runs/**` 被任务声明为**只读**，而 `probe_wp06.py` 的输出路径由其 `__file__` 硬编码为 `impl/wp06/artifacts|runs`。为避免改写兄弟证据，item 6 的“F40 复跑探针”未直跑原脚本，而是用 `rerun_probe_isolated.py` **import 未修改的 probe 模块并覆写其 `ARTIFACTS/RUNS/TMPBASE` 全局**，把产物重定向到 `verify/rerun/**` 后经 F40 执行。探针逻辑与参数逐字未改。

---

## 2. 独立复跑命令（正式证据经 F40；>30s 经全局重活锁）

### 2.1 独立 verifier（`verify_core`）

```powershell
python test_reports/_harness/heavy_case_lock.py run --owner GL-A-WP06-VERIFY --timeout 300 -- `
  python test_reports/_harness/test_entry_adapter.py `
  --script "D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp06\verify\verify_wp06.py" `
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun `
  --approval-ref "GL-A-WP06-VERIFY:independent" --stall-s 30 `
  --evidence-dir "D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp06\verify\runs\verify_core"
```
结果：adapter **exit 0**，`counts={PASS:1}`，`wall_actual_total=17.585s`，case PASS 17.568s，`orphans=[]`，九件套齐全。
（注：首跑因 `whole_timeout_s=300>120` 未带 `--approved-overrun` 被 preflight **BLOCKED(exit 2, 未 spawn)**；补审批后通过——审批门行为正确。）

### 2.2 探针 `--phase all`（`probe_all`，隔离包装）

```powershell
python test_reports/_harness/heavy_case_lock.py run --owner GL-A-WP06-VERIFY --timeout 300 -- `
  python test_reports/_harness/test_entry_adapter.py `
  --script "D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp06\verify\rerun_probe_isolated.py" `
  --script-arg --phase --script-arg all `
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun `
  --approval-ref "GL-A-WP06-VERIFY:probe-all" --stall-s 30 `
  --evidence-dir "D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp06\verify\runs\probe_all"
```
结果：adapter **exit 0**，`{PASS:1}`，`wall=36.031s`，九件套齐全。探针聚合 `overall=PASS`，7 phase 全 PASS（baseline_1e4/1e5、resume、nonblocking、publish_faults、contracts、aggregate），`red_first 14/14 non_tautological`，`selfcheck 34/34 passed`，finding `WP06-PUBLISH-RACE=fixed-verified`。

### 2.3 探针 `--phase f38`（`probe_f38`）

```powershell
python test_reports/_harness/heavy_case_lock.py run --owner GL-A-WP06-VERIFY --timeout 300 -- `
  python test_reports/_harness/test_entry_adapter.py `
  --script "D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp06\verify\rerun_probe_isolated.py" `
  --script-arg --phase --script-arg f38 `
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun `
  --approval-ref "GL-A-WP06-VERIFY:probe-f38" --stall-s 30 `
  --evidence-dir "D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp06\verify\runs\probe_f38"
```
结果：adapter **exit 0**，`{PASS:1}`，`wall=17.032s`；**`103 passed, 37 subtests passed`**（与 f38 基线一致）。探针合计 `red_first 15/15`、`selfcheck 37/37`（all 14+1 / 34+3），与 Leaf-2 自述数量吻合（但本报告不据此采信其结论）。

---

## 3. 独立结论表（PASS/FAIL/UNDECIDABLE）

**总计：54 PASS / 3 FAIL / 0 UNDECIDABLE**（逐条见 `verify/independent.json.criteria`）。

| 判据面 | 判据（独立） | 结论 |
|---|---|---|
| **1e5 baseline** | build `complete`；独立 `perf_counter` ≤5.0s；`sum(manifest.rows)==100000`；`read_all` items=unique=100000、dup=0；每片 manifest 真 schema valid；root_hash=`sha256(db bytes)` | **PASS** |
| **resume 数据** | 子进程 `os._exit(7)` 中断（3 完整片）；`resume=True` → A/B `final=unique=10000`、`dup=0`、全 complete；半片 `not_ready(partial)`→重建后 `ok`；`resume_used=True` | **PASS** |
| **resume 复用** | 跨进程（fresh `ShardedBaseline`）resume 后 **complete 片未被重建**（mtime/root_hash 不变） | **FAIL（P1，见 §5.1）** |
| **五值互异** | ok / not_ready / timeout / failed / corrupt：state 逐值正确、key-set 两两不同 | **PASS** |
| **冻结 schema** | `read_shard(ok)` 原样过 `definitions.readiness`（`additionalProperties:false`） | **FAIL（P1，见 §5.2）** |
| **I-7** | `items==0+partial` 不判空；`items==0+complete` 判空；timeout≠empty；半片≠complete；`InjectionSegment` 拒 partial-无因、收 complete-0 | **PASS** |
| **publish race** | 构建期紧读 `manifest.json`（30623 次）+ `read_shard`（597 次）下 build 仍 `complete`、0 failed；`_replace_with_retry` 无 `os.replace` 旁路 | **PASS** |
| **旧代回退** | 破坏当前 manifest → prev 回退 `fallback_used=True`，旧代 1000 行逐 id 精确；双坏 → `corrupt`（evidence 非空），不返回 ok-空 | **PASS** |
| **静态 review** | `_replace_with_retry` 覆盖唯一 `os.replace`；DB `tmp→fsync→replace` 序；manifest 后发；resume 代/水位/片数一致性门；`read_all` 覆盖计数；错误码；stdlib-only；无 protected 写；非 mock | **PASS**（全部 ok，见 §8） |
| **性能 ratio/p95** | build/idle p95 ratio <5（实测 1.654） | **PASS** |
| **数字复算** | 与 Leaf-2 对比 | 见 §4（2 项 >20% → D-T4） |

---

## 4. 关键数字（独立复算；不抄 Leaf-2）

| 指标 | 独立值 | Leaf-2 值 | 差异 | 归类 |
|---|---:|---:|---:|---|
| 1e5 build 秒数 | **1.581s** | 1.652s | 4.27% | within-20% |
| 1e5 read_all 秒数 | **0.508s** | 0.505s | 0.66% | within-20% |
| 1e5 rows_sum / items / unique / dup | **100000 / 100000 / 100000 / 0** | 同 | — | — |
| resume_started_from | **3** | 3 | 0% | — |
| resume A/B final rows·unique·dup | **10000·10000·0** | 同 | — | 数据正确 |
| publish race：构建期 manifest 紧读 / reader 查询 | **30623 / 597** | 101876+18272 / 391 | 频率不同 | 见 §4.1 |
| build p95 | **47.369 ms** | 33.3 ms | **42.25%** | **D-T4/环境或负载** |
| idle p95 | **28.633 ms** | 30.7 ms | 6.73% | within-20% |
| p95 ratio | **1.654** | 1.086 | **52.34%** | **D-T4/环境或负载** |

> **§4.1 差异归因（D-T4，非产品红）**：ratio/build-p95 属**负载敏感时序量**：本次紧读者线程数与采样窗口不同（30623 次 manifest 打开 vs Leaf-2 的 12 万+），且经全局重活锁串行运行、机器负载不同。比值仍 **1.654 ≪ 5.0 阈值**，判据通过；差异按 `D-T4` 记，**不转写为产品红/绿**。resume**数据**计数与 Leaf-2 一致。

---

## 5. P1 产品问题（独立发现；不替产品圆场）

### 5.1 WP06-RESUME-NO-REUSE（P1，功能/契约偏差）

- **现象**：跨进程 resume（新 `ShardedBaseline` 对象，真实崩溃恢复形态）`resume=True` **报告 `resume_used=True`，却把每个 complete 片全部重建**——DB `mtime` 改变而 `root_hash` 不变（同样行被重写）。
- **独立证据**：`verify/independent.json` 中 `resume_a_complete_not_rebuilt` / `resume_b_complete_not_rebuilt`（hs:00–02 before/after mtime 变、root_hash 同）；`verify/verify_child_a.log`。
- **根因（file:line）**：`modules/模块14_崔判官系统/cui/core/sharding.py`
  - `_run_build` 在 `:597` 调 `_plan(...)`，而 `self._generation`/`self._watermark` 直到 `:600-602` 才赋值；
  - `_plan` 在 `:749` 调 `self._shard_matches(entry)`；`_shard_matches` 在 `:788` 比较 `entry.generation != self._generation`、`:790` 比较 `self._watermark`；新对象默认 `generation=0 / watermark={0,0}` ⇒ 全部不匹配 ⇒ `reusable` 恒空 ⇒ 全片重建。
- **为何 Leaf-1/2 漏检**：Leaf-1 单测（`test_cui_resume_reuses_...`）**复用同一 baseline 对象**（此时 `self._generation` 已=1），进程内复用成立；Leaf-2 只断言 `resume_used=True` 与终态计数，**未校验跨进程 complete 片是否真复用**。
- **独立最小复现**：`python impl/wp06/verify/repro_resume.py` →
  `{"label":"same_object","resume_used":true,"rebuilt_complete_shards":0,...}` / `{"label":"fresh_object","resume_used":true,"rebuilt_complete_shards":10,...}`。
- **影响**：数据正确（终态 N/unique/dup 对），但**断点续跑实际退化为全量重建 O(N)**，违反组契约 §3.5「复用 complete 片」与 C-AD-7「可断点续读」，且 `resume_used=True` 属**静默误导**。
- **修复建议**：在 `_plan` 内先算并临时使用 `candidate_gen/candidate_watermark`（或把二者作为参数传入 `_shard_matches`），再评估复用；补一条**新对象** resume 且断言 complete 片 mtime 不变的测试。

### 5.2 WP06-READ_SHARD-OK-ITEMS（P1，冻结契约 schema 违规）

- **现象**：`ShardReader.read_shard(state="ok")` 返回 `{state, rows, items}`（`sharding.py:1249`），而冻结 `public/schema/anchor/shard_manifest.schema.json#definitions.readiness` 的 `ok` 分支为 `{state, rows}` 且 **`additionalProperties:false`**。多出的 `items` 使**合法的 ok 读数**在消费方按 schema 校验时被拒（`oneOf` 全失败）。
- **独立证据**：`verify/schema.json` → `readiness.ok.valid=false`，错误 `oneOf: {... 'items': [...]} is not valid`；同载荷去掉 `items` 后（`ok_projected_valid=true`）才 valid —— 证明问题**仅**在 `items` 额外键。
- **为何被掩盖**：Leaf-1 单测（`test_cui_sharding.py:306-310`）与 Leaf-2 探针（`probe_wp06.py` 的 `ok_projection`）都**先剔除 `items` 再校验**，在契约边界处隐藏了该违规。
- **严重度裁量**：属**契约形状违规**（非运行期数据错误）。但冻结 schema 明示 `additionalProperties:false` 且组契约 §3.7 要求五值 schema 收紧，故按 **P1** 报出；最终升降由 GL-A / WP-01 裁。
- **修复建议（二选一）**：① `read_shard` 返回 `{state,rows}` 投影，`items` 经独立方法/字段暴露；② 若确需在 `read_shard` 内联 `items`，走 **WP-01 s0601** 修订 `definitions.readiness`（不得静默放宽）。

---

## 6. 五值 / schema / I-7 专项（独立）

- **五值互异**：`ok`(rows>0) / `not_ready(partial)` / `timeout` / `failed(CUI-E-920)` / `corrupt(evidence)` —— 5 个 `state` 逐值正确，5 个 key-set 两两不同（PASS）。
- **独立真 schema 逐路校验**：`not_ready/timeout/failed/corrupt` 原样 valid；`ok` 原样 **invalid（因 `items`，P1）**，去 `items` 投影 valid。
- **I-7**（语义 + 结构）：`items==0 + pending(10)` → `is_confirmed_empty=False`；`items==0 + complete` → `True`；`timeout` → `False`（timeout≠empty）；半片≠complete；`InjectionSegment` 对 `partial` 无因载荷**拒绝**、对 `complete+items0` **接受**（PASS）。
- **契约五分支**：`definitions.readiness.oneOf` 分支数=5、required 集两两不同（PASS）。

## 7. publish race + 旧代回退（独立）

- **race**：后台 build（`shards=10,batch=1`）+ 2 个紧读 `manifest.json` 线程 + 3 个 `read_shard` 读者；构建期紧读 **30623** 次、reader 查询 **597** 次；**build 最终 `complete`、0 failed**；`p95 ratio=1.654 <5`。静态确认 `os.replace` **唯一**出现在 `_replace_with_retry` 内（`sharding.py:129`），`_atomic_write_bytes`（`:144`）与 shard DB 替换（`:846`）均走该函数，**无旁路**。
- **旧代回退**：gen1(1000,`old:*`) → gen2(1500,`new:*`) 产生 `manifest.prev.json` + `shard_NN.prev.db`；破坏当前 manifest → `fallback_used=True`、旧代 **1000 行逐 id 精确**、`status=ok`；当前+prev 双坏 → `corrupt`（evidence 非空）、`is_confirmed_empty=False`（不返回 ok-空）。

## 8. 代码审查（file:line）

| 项 | 结论 | file:line |
|---|---|---|
| `_replace_with_retry` 覆盖唯一 `os.replace`，指数退避、10s 上限、仅重试 WinError 5/32/EACCES/EPERM/EBUSY | PASS | 定义 `:120-135`；唯一 replace `:129`；使用 `:144`、`:846` |
| DB 原子序 `tmp → flush+fsync → replace → manifest` | PASS | `:800-851`（`_fsync_file(tmp)` `:844`，`replace` `:846`），`_write_shard_manifest` `:873-879`，`_publish_global` `:881-903` |
| resume 代/水位/片数一致性 | **条件存在，但复用判定提前于赋值 ⇒ 失效** | `:739-751`（`_plan`），`:787-796`（`_shard_matches`），赋值 `:600-602`（见 §5.1） |
| `read_all` 覆盖计数（complete/not_ready/timeout/missing） | PASS | `:1013-1027` |
| 错误码 `CUI-E-920/921/922` | PASS | `:31-33` |
| stdlib-only（无 adapter/mock 导入）、无 protected 写 | PASS | imports `:17-26` |
| 非 mock（1285 行实实现） | PASS | 全文件 |

## 9. 红先证 / 器械自检（独立）

- **红先证**：verifier `red_first 10/10 non_tautological=True`（含 1e5≤5s、rows==N、unique==N、resume final/unique/dup、half≠complete、read_shard-ok-schema-detector、p95ratio<5、race complete、fallback prev、double-bad≠empty）。两跑制：RED 反事实必 `AssertionError` + GREEN 正向通过。
- **器械自检**：verifier `selfcheck 20/20 passed`（manifest 回读 10 条、items=1e5、root_hash 与磁盘字节回算一致、子进程 exit=7、complete 片已捕获 3/9、半片 `.tmp` 在/final 无、race 紧读>0、overlap>0、idle 查询≥200、五值/schema 计数、旧代 prev 文件在等）；探针 `selfcheck 34/34`（all）+ `3/3`（f38）。
- **未出现** `BLOCKED/UNDECIDABLE/STALL/TIMEOUT`（除首跑审批门 BLOCKED，已补审批）。

## 10. 未闭合项 / 残差

1. **1e6 未跑**（任务明确 1e6 不跑；契约仅要求 1e5）。
2. **§5.1 / §5.2 两条 P1 未修**——本叶只核验与报出，修复归 GL-A（Leaf-1 同 task_id 续接或新叶），复审归 Leaf-3/LAND-VERIFY。
3. **性能 ratio/build-p95 与 Leaf-2 差 >20%** 判 `D-T4`（环境/负载），非产品红；比值本身满足 `<5`。
4. **探针复跑为隔离包装**：直跑原脚本会改写兄弟证据，故经 `rerun_probe_isolated.py` 覆写输出全局（探针逻辑未改），产物落 `verify/rerun/**`；已在 §2.2 披露。
5. **Python 字节码缓存**：import 产品/探针可能刷新 `modules/**/__pycache__`、`impl/wp06/__pycache__` 的 `.pyc`（**非源码、非证据**）；verifier 与 wrapper 已设 `sys.dont_write_bytecode=True` 以最小化后续写入。
6. **f38 与 WP-06 单测未在本报告内重跑**（任务只要求 f38 103/37；本叶未复跑 `test_cui_sharding.py` 14/15 案；如需可作为补充项）。
7. **组级重活锁 bookkeeping**：`test_reports/_harness/heavy_case_last_run.json` / `.heavy_case.lock` 为强制 F40/重活锁的工具状态，非本叶 authored 证据。

## 11. 明确不宣称

- 不宣称 GN-004 通过、不宣称 WP-06 合流/闭合、不宣称整体/阶段闭合、不宣称人类验收。
- 独立结论仅供 GL-A / LAND-VERIFY / GN-004 / 人类消费；**两条 P1 未闭合前，WP-06 不应视为可合流**。
