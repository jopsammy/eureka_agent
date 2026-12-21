# WP-06 production wiring — independent verification record

- 角色：独立核验叶（general），只读核验 + 仅在本目录新建证据
- 日期：2026-11-16（本地）/ UTC 目录戳 `20261116T065926Z`
- 独立重跑：F40 adapter run_id = `20261116T065941Z_26868`（经 heavy_case_lock，owner `WP06-INDEPENDENT`）
- 既有正式运行：`f40_20261116T065549Z`（run_id `20261116T065549Z_3824`）、`f40_locked_20261116T065649Z`（run_id `20261116T065650Z_13868`）

## 1. 独立重跑命令（实际执行）

```
D:\miniconda3\python.exe D:\eureka_agent\test_reports\_harness\heavy_case_lock.py run \
  --owner WP06-INDEPENDENT --timeout 300 -- \
  D:\miniconda3\python.exe D:\eureka_agent\test_reports\_harness\test_entry_adapter.py \
  --script ...\WP06\probes\probe_wp06_production.py \
  --script ...\WP09\probes\wp09_f38_regression.py \
  --case-id wp06_production --case-id wp06_f38_regression \
  --case-timeout-s 120 --whole-timeout-s 300 \
  --approved-overrun --approval-ref WP06-PROD-INDEPENDENT \
  --evidence-dir ...\independent_verify_20261116T065926Z\f40
```

- heavy lock `status` 于跑前为 `{"held": false}`，跑后回落 `{"held": false}`（正常占有/释放，未绕过）。
- adapter 结果：`PASS 2 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0`，exit_code 0；
  `wp06_production` wall 11.894s、`wp06_f38_regression` wall 13.934s（均 < case 120s）。

## 2. 判据逐项核对（既有运行 + 独立重跑）

| 判据 | 期望 | 既有运行实测 | 独立重跑实测 | 判断 |
|---|---|---|---|---|
| 1e4 production lazy 首调 | reader `not_ready` 且 builder `state=building`、`rows_count_hint=10000` | not_ready / building / 10000（items=0，first elapsed 0.119s） | not_ready / building / 10000（items=0，first elapsed 0.156s） | PASS |
| 1e4 lazy 收敛 | ≤30s 到 `ok`、items=10000、coverage=complete、fallback_used=false | elapsed_to_ok 0.5589s，items 10000，complete，false | 0.5787s，10000，complete，false | PASS |
| 1e5 baseline | elapsed ≤5.0s、rows/unique=100000、dup=0 | 2.459452s，100000/100000，0，shards_complete=10 | 2.289093s，100000/100000，0，10 | PASS |
| resume | resume_used=true、final==unique==100000、dup=0、root_hashes_equal/db_mtimes_equal | true，100000/100000，0，true/true（10/10 片复用） | true，100000/100000，0，true/true（10/10） | PASS |
| half（篡改 hs:03=partial） | status=not_ready、coverage.state=partial、items=90000≠100000、fallback_used=false | not_ready，partial（not_ready_count=1，complete=9），90000，false | 同（90000，9/1，false） | PASS |
| half 恢复 | ok / items=100000 / complete / no fallback | ok，100000，complete，false | 同 | PASS |
| red-first 四条 | 4 条反事实均以 AssertionError 变红 | red_1e5_gt_5s / red_half_complete_pretence / red_resume_final_ne_n / red_pre_reader_ok 全 true | 同（全 true） | PASS |
| checks 总数 | 54 项 | 54 项，失败 0 | 54 项，失败 0 | PASS |
| machinery | 6 项 | builder_started / items_positive / coverage_complete / resume_used / manifest_readback_ok / trigger_distinction 全 true | 同（全 true） | PASS |
| f38 回归 | 103 passed + 37 subtests | stdout `103 passed, 37 subtests passed in 16.26s`（checks passed_103/subtests_37 true） | stdout `103 passed, 37 subtests passed in 12.32s` | PASS |
| 探针总判定 | GREEN | `status=GREEN, failed_checks=[]` | `status=GREEN, failed_checks=[]` | PASS |

## 3. 「生产路径实际走 sharding」独立证据链

1. `status_before_reader = {status: not_ready, reason: not_started}`（两跑一致）——reader 调用前 builder 不存在。
2. 首调 `read_sharded_entries()` 后：`builder_status = {status: building, state: building, rows: 0, rows_count_hint: 10000, shards_complete: 0}`，coverage `partial` + `missing_shards=["manifest"]`，items=0 —— 惰性启动作业而非直接读 tree。
3. 渐进 items 增长（既有运行）：0 → 905 → 3007 → 5977 → 8986 → 10000（6 样本）；
   独立重跑：0 → 905 → 3007 → 4960 → 7981 → 10000（6 样本）。中间值不同、终值一致 ⇒ 样本来自真实构建进度，非回放/硬编码。
4. half 篡改 `hs:03` 为 partial 后 items 精确等于 `100000 - 10000 = 90000`，coverage `not_ready_count=1/complete=9`，`fallback_used=false` —— 结果来自 shard db/manifest 读，而非 fallback tree（该 workspace 无 checkpoint，tree 无行可回退）。
5. 代码级佐证（只读）：`modules/模块14_崔判官系统/cui/core/runtime.py:2356-2396` `read_sharded_entries()` 仅在 `self._sharding is None` 时 `start_sharded_baseline(resume=True)`，随后直接 `self.sharded_reader.read_all()` 返回；无任何 `tree.entries` 回退分支。
6. `manifest_readback.ok=true`（10 片 sha256/行数独立回读与 manifest 一致），`generation=1`，`input_watermark={q_event:1,q_write:1}`。

## 4. 边界核对（只读，未改动）

- 仓库无受控提交（`git status --porcelain` 全部为 `??`），无法用 diff 判界；改用文件 mtime 判定。
- `cui/core/sharding.py`：mtime 2026-11-15 23:31:58（本轮未动）。
- `cui/core/runtime.py`：mtime 2026-11-16 14:40:28（= 实现叶写面，早于本次核验 14:59:41）。
- `modules/模块14_崔判官系统/tests/**`：最新 mtime 2026-11-16 13:25:31；无文件 ≥14:50（本轮未动）。
- `public/**`：76 文件，最新 mtime 2026-11-14 00:12:59；≥14:50 计数 0（本轮未动）。
- `current-note.md`：mtime 2026-11-16 14:59:09（早于我 adapter 启动 14:59:41；非本次核验所写，属并行主线程 closeout 行为）。
- `.trae/**`：有 3 个文件 mtime ≥14:50（14:57:51 / 14:59:36 / 14:59:51，均为「模块0 U39/U40/U41、rules 冲突清单、GN004 语义」类变更档，与本任务无关）。**本核验叶未写 `.trae/**` 任何文件**；该等变更来自并行工作线，构成观察项（见 §6）。
- 本核验唯一写入 = `independent_verify_20261116T065926Z/**`（本报告、pre/post 快照、f40 证据）。

## 5. 器械自检（观测真的发生了）

- 独立重跑确实执行：adapter 产出 9 件套 ×2 case、`adapter.log` 有两次 spawn 与 natural exit rc=0、summary run_id `20261116T065941Z_26868`。
- 探针确实覆写固定产物：`production_results.json` 由 14:57:05 → 14:59:52，sha256 `C63BB396…` → `700D3E83…`；`resume_final_unique.json` 14:57:02 → 14:59:50，`A00A7E7A…` → `ABDBEC16…`。前后哈希不同 + 目录内 `prerun_*`/`postrun_*` 双快照可复核。
- 输出非空：两 case stdout 各 1 行 JSON；f38 stdout 含 pytest 汇总 `103 passed, 37 subtests passed`。
- 进程/资源：`orphans=[]`（两 case），child_rss max 556.5MB / 126.7MB（<1024MB），avail_min 8952.4MB（>6144MB）。
- 结论：观测动作全部真实发生 → 本报告判据具备可判定性（非 UNDECIDABLE）。

## 6. 差异 / 疑点 / 观察项（不影响判据）

1. **数值波动（D-T4 负载敏感，允许）**：1e4 lazy `elapsed_to_ok` 0.5589→0.5787s；1e5 2.459→2.289s；resume 0.740→0.612s；渐进样本中间点 5977/8986 → 4960/7981。判据与终值全部未变（items=10000/100000、dup=0、complete、no fallback）。
2. **red-first 的方法学边界**：4 条反事实断言是对**已观测值**施加错误期望并期待 `AssertionError`，证明「断言式具备区分力」，但不构成对测量链的独立重测。属可接受的红先证形态，记录为口径说明。
3. **既有两次正式运行均为单次 F40 run**：`f40_20261116T065549Z`（无 lock 目录名）与 `f40_locked_20261116T065649Z`；后者 summary run_id 后缀 `_13868` 与目录戳不同（目录 065649Z / run 065650Z），属秒级进位，非缺陷。
4. **并发写面**：采集窗口内 `.trae/**` 有他线写入、`current-note.md` 于 14:59:09 被改（非本叶）。若需严格「窗口冻结」结论，须由主线程按协同纪律另行裁决。
5. **既有运行 evidence 目录名 `f40_20261116T065549Z` 无 `locked` 前缀**，但其 summary `args_effective.approved_overrun=true, approval_ref=WP06-PROD-20261116`，审批链完整；是否经 heavy lock 仅能由外部锁日志确认，本次未核。

## 7. 未覆盖 / 无法判定

- 未验证 `.cui/shards` 在真实 CUI 生产调用方（HTM1）链路上的接线；本核验止于 `WorkspaceRuntime.read_sharded_entries()` 出口。
- 未跑 1e6 / dev / live / MDLT；未做 GN-004 独立审查。
- 未核 heavy_case_lock 内部实现与其锁日志（仅用 `status` 观测 held 状态）。
- 既有两次运行是否真的持有 heavy lock：无法从现有证据判定（见 §6-5）。
