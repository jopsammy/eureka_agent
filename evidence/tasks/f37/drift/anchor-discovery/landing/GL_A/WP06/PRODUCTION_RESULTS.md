# WP-06 生产接线探针结果（PRODUCTION_RESULTS）

- 日期：2026-11-16
- 角色：WP-06 生产接线探针叶（`general`）
- 性质：**F40 正式证据与结果报告；不是闭合声明**。闭合 / 接受 / 责任在主张者与人类；本叶仅提交可复算证据。
- 写面：只写 `landing/GL_A/WP06/**`（本探针、证据、本报告）。**未改** `cui/core/runtime.py`、`cui/core/sharding.py`、`tests/**`、`public/**`、`.trae/**`、`current-note.md`、`landing/GL_A/WP09/**`。
- 规模：1e4 / 1e5；**未跑** 1e6、dev/live；**WP-06 专属 MDLT 未跑**（全局最小 MDLT `mdlt/RUN_20261116T092540Z` 已 PASS，属全局口径、不等价）；GN-004 未做；未重启核/桥；未 pip。

---

## 0. 结论摘要（四要素 + 边界守卫）

| # | 判据 | 门槛 | 实测（canonical run） | 判断 |
|---|---|---|---|---|
| 1 | **生产路径实际走 sharding** | `read_sharded_entries()` 惰性启动 builder、五值可见、`fallback_used=false` | reader 前 `reason=not_started` → 首调 `not_ready` + builder `state=building`（`rows_count_hint=10000`）→ 0.477s 到 `ok`、items=10000、coverage `complete`、`fallback_used=false` | **PASS** |
| 2 | **1e5 baseline ≤5s** | `start_sharded_baseline(rows, background=False)` ≤5.0s | **1.729771s**；rows=unique=100000；dup=0；10/10 complete | **PASS** |
| 3 | **resume** | `resume_used=true`、final==unique==N、dup=0、complete 片复用 | **0.506396s**；`resume_used=true`；100000/100000；dup=0；10/10；root_hash 全等、shard db mtime 全等（未重写） | **PASS** |
| 4 | **half not_ready** | 半片 ≠ complete；items 不冒充完整；无 fallback tree | 篡改 `hs:03=partial` → `status=not_ready`、coverage `partial`（9 complete / 1 not_ready）、items=**90000**（=100000−10000）、`fallback_used=false`；恢复后 `ok`/100000 | **PASS** |
| 5 | f38 回归（边界守卫） | 103 passed + 37 subtests | `103 passed, 37 subtests passed in 9.47s`（exit 0） | **PASS** |

探针内部：`checks=54/54 True`、`failed_checks=[]`、`machinery=6/6 True`、红先证 4/4 非恒真。

---

## 1. canonical 运行与六值

| 项 | 值 |
|---|---|
| 入口 | `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口） |
| 外壳 | `heavy_case_lock.py run --owner WP06-PRODUCTION-CANON --timeout 300`（整轮 >30s，按要求持全局重活锁） |
| **run_id** | **`20261116T070233Z_26004`** |
| 六值 counts | `PASS=2 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0` |
| case walls | `wp06_production=9.3s`（≤120s）、`wp06_f38_regression=10.852s`（≤120s） |
| whole wall | `300s` 限额，实际 `20.17s` |
| adapter exit | `0` |
| 审批 | `--approved-overrun --approval-ref WP06-PROD-20261116`（whole 300s >120s 的特批；case 仍 120s） |
| 无窗 / 清理 | adapter 默认 `CREATE_NO_WINDOW`；`orphans.json` 无 orphan |

复跑（同命令，不同 evidence 目录）：

| run_id | 六值 | 1e5 | lazy→ok | f38 |
|---|---|---|---|---|
| `20261116T065549Z_3824`（重复跑 1） | PASS=2，其余 0 | 2.459452s | 0.5589s | 103/37（16.26s） |
| `20261116T065650Z_13868`（持锁跑 2） | PASS=2，其余 0 | 2.459452s | 0.5589s | 103/37 |
| `20261116T070233Z_26004`（**canonical**，持锁跑 3） | PASS=2，其余 0 | 1.729771s | 0.4767s | 103/37（9.47s） |

> D-T4 说明：三次的耗时波动（1.73–2.46s / 0.48–0.63s / 9.47–16.26s）属负载敏感，**判据与终值未变**，不转写产品红/绿。

---

## 2. 命令（可复算）

```powershell
# canonical（持全局重活锁；两个 case 一次跑）
D:\miniconda3\python.exe D:\eureka_agent\test_reports\_harness\heavy_case_lock.py run `
  --owner WP06-PRODUCTION-CANON --timeout 300 -- `
  D:\miniconda3\python.exe D:\eureka_agent\test_reports\_harness\test_entry_adapter.py `
    --script D:\eureka_agent\test_reports\f37\drift\anchor-discovery\landing\GL_A\WP06\probes\probe_wp06_production.py `
    --script D:\eureka_agent\test_reports\f37\drift\anchor-discovery\landing\GL_A\WP09\probes\wp09_f38_regression.py `
    --case-id wp06_production --case-id wp06_f38_regression `
    --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref WP06-PROD-20261116 `
    --evidence-dir ...\WP06\production\evidence_20261116\f40_canonical_20261116T070232Z
```

---

## 3. 证据路径

| 证据 | 路径 |
|---|---|
| **canonical 九件套**（2 case：`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`） | `production/evidence_20261116/f40_canonical_20261116T070232Z/` |
| canonical 快照（探针固定产物副本 + adapter summary） | `production/evidence_20261116/canonical_20261116T070232Z/`（`production_results.json`、`resume_final_unique.json`、`adapter_summary.json`） |
| 持锁跑 2 九件套 | `production/evidence_20261116/f40_locked_20261116T065649Z/`（含 `heavy_case_last_run_run2_transcribed.json`，见 §9 注） |
| 重复跑 1 九件套 | `production/evidence_20261116/f40_20261116T065549Z/` |
| 探针固定产物（最近一次写入 = canonical） | `production/evidence_20261116/production_results.json`、`resume_final_unique.json` |
| 独立核验 | `production/evidence_20261116/independent_verify_20261116T065926Z/`（含 `VERIFY_REPORT.md`、`verify_summary.json`、独立 F40 九件套） |
| 探针脚本 | `probes/probe_wp06_production.py` |

---

## 4. 四要素明细

### 4.1 生产路径实际走 sharding（1e4 lazy）

`create_runtime(backend="memory", workspace=<temp>, attach=False)` → 显式 `attach()`（state=ready）→ ingest **10000** add（`HostEvent` `fs.changed`，source_seq 1..10000）+ `checkpoint()`（`seq=1`，`tree.entries` 10000 条，ingest 2.673s）。

| 观测点 | 实测 |
|---|---|
| attach 前 `sharding_status()` | `not_ready` / `reason=not_started` |
| attach 后（未读） | `not_ready` / `reason=not_started`（**attach 不自动构建**） |
| 首次 `read_sharded_entries()` | `status=not_ready`、items=0、coverage partial/missing_manifest、`fallback_used=false`（0.12–0.16s） |
| 首调后 builder | `state=building`、`status=building`、`shards_complete=0`、`rows_count_hint=10000` |
| 轮询样本（canonical） | `0.0002s not_ready 0条` → `0.0575s not_ready 905条(not_ready=9)` → `0.1465s 3993(6)` → `0.2532s 5977(4)` → `0.3683s 8986(1)` → `0.4767s **ok 10000 complete**` |
| 终态 | items=10000、coverage `complete`（10/10）、`fallback_used=false`、paths 与 ingested 10000 条**完全一致** |
| manifest 独立回读 | 10 片、generation=1、watermark `{q_event:1,q_write:1}`、每片 sha256 与行数均与 manifest 一致 |

> 该链证明：读结果来自生产 `WorkspaceRuntime` 的惰性构建 + `ShardReader`（渐进 items 增长），不是直接调模块、也不是一次性伪造。

### 4.2 1e5 baseline

| 项 | 实测 |
|---|---|
| `start_sharded_baseline(rows, background=False)` | **1.729771s**（builder 内部 `elapsed_s=1.699895`）≤5.0s |
| rows / unique / duplicates | 100000 / 100000 / 0 |
| shards complete | 10/10；generation=1；watermark `{1,1}` |
| `read_sharded_entries()` | `ok`、items=100000、coverage complete、`fallback_used=false` |

### 4.3 resume（同 workspace 新 runtime）

seed（同步 1e5 构建）→ 关闭 runtime → 新建 runtime `start_sharded_baseline(rows, resume=True, background=False)`：

| 项 | 实测 |
|---|---|
| status / resume_used | `complete` / **true** |
| rows / unique / duplicates | 100000 / 100000 / 0 |
| shards complete | 10/10 |
| complete 片复用 | 10/10 片 `root_hash` **全等** + shard db `mtime_ns` **全等**（未重写）；证据 `resume_final_unique.json` |
| 耗时 | 0.506396s（复跑 0.74–0.81s） |

### 4.4 half not_ready（半片 ≠ 完整）

完成构建后，把 `manifest.json` 的 `hs:03` `status` 改为 `partial`（原文件备份 `manifest.json.wp06.bak`）：

| 项 | 实测 |
|---|---|
| `read_sharded_entries()` | `status=not_ready` |
| coverage | `state=partial`、`complete_shard_count=9`、`not_ready_count=1`、`timeout_count=0` |
| items | **90000**（=100000 − hs:03 的 10000），≠100000 |
| fallback_used | **false**（无 fallback tree） |
| 恢复 manifest 后 | `ok`、items=100000、coverage complete、`fallback_used=false` |

> 篡改后 items 精确减少被篡改片行数，且该 workspace 无 checkpoint 可回退——这是「读自 shard manifest/db」而非 tree 的直接证据。

### 4.5 f38（不改测试）

经 F40 跑 `WP09/probes/wp09_f38_regression.py`（未修改）：`exit 0`，`103 passed, 37 subtests passed`（canonical 9.47s；复跑 12.32–16.26s）；探针 checks `passed_103=true`、`subtests_37=true`、`no_failed_marker=true`。

---

## 5. 红先证（RED = 反事实断言必须 AssertionError）

| 反事实 | 期望 | 结果 |
|---|---|---|
| 断言 1e5 `elapsed > 5.0s` | AssertionError | **RED 成立**（实际 1.73s） |
| 断言 half 结果为 `ok` 且 items=100000 | AssertionError | **RED 成立**（实际 not_ready/90000） |
| 断言 resume `unique != 100000` | AssertionError | **RED 成立** |
| 断言首次 reader（未启动）`status == "ok"` | AssertionError | **RED 成立**（实际 not_started→not_ready） |

补充绿侧：`pre_reader_not_ok`、`post_reader_ok`、`pre_post_reader_distinguished`。

## 6. 器械自检（观测动作确实发生）

| 自检项 | 值 |
|---|---|
| builder started（生产路径启动 sharding） | true（首调后 `state=building`，`rows_count_hint=10000`） |
| items > 0 | true（终态 10000；half 90000） |
| coverage complete | true（10/10） |
| resume_used | true（且 root/mtime 复用） |
| manifest readback | true（10 片 sha256 + 行数独立复算一致） |
| 观测触发区分 | true（`not_started/not_ready` → `ok`） |
| 资源 | probe RSS 148.1MB / 600.8MB 峰值（<1GB）；adapter child RSS ≤556.5MB；avail ≥8952MB |

---

## 7. 边界核对

- `cui/core/runtime.py` 本任务**未改**（实现叶写面，早于本次探针；独立核验以 mtime 核对）。
- `cui/core/sharding.py` 未改（mtime 仍 2026-11-15 23:31:58）。
- `tests/**` 未改（最新 mtime 早于本次运行；f38 探针只读）。
- `public/**`、`.trae/**`、`current-note.md` 非本叶写入（独立核验采集窗口内他线有改动，已如实标注，非本叶）。
- 本叶唯一写入：`landing/GL_A/WP06/**`。

## 8. 独立核验（G0 外置）

- task_id：`ses_e1cd9db1effexLkyDiS9R36N7o`（general，携带 G0 逐字召回块）。
- 独立结论：**PASS**；独立 run_id **`20261116T065941Z_26868`**（经 heavy lock，owner `WP06-INDEPENDENT`；adapter 六值 PASS=2、其余 0；wall 11.894s + 13.934s；`orphans=[]`）。
- 独立重跑实测：1e5 **2.289093s**、lazy→ok 0.5787s、resume 0.612s、half items=90000、f38 `103 passed, 37 subtests passed`；checks 54/54、machinery 6/6。
- 独立指出的口径说明（不改变判据）：red-first 是对已观测值施加错误期望（证明断言有区分力，不是对测量链的二次测量）；既有两次跑是否持锁无法从其证据判定（锁记录被后续他线覆盖，见 §9）。
- 未覆盖：HTM1 等真实调用方链路（止于 `read_sharded_entries()` 出口）、1e6/dev/live、WP-06 专属 MDLT（全局最小 MDLT 已 PASS，不代表 WP-06）、GN-004。

## 9. 残差与观察

1. 首调 reader 返回 `not_ready` 是**契约预期**（惰性后台构建未完成）；消费方须按五值轮询，**不得把首调 not_ready 当空**（本探针三次均观测到，且随后 ≤0.63s 收敛到 ok）。
2. `sharding_status()` 会读全片 hash（较重）；探针仅在关键点调用。
3. **锁记录覆盖**：`test_reports/_harness/heavy_case_last_run.json` 在 canonical 跑之后被其他支线（GL-B-WP04，15:02:54）覆盖，故 run 3 的锁记录未保留；run 2（`20261116T065650Z_13868`）的锁记录已在当时抓取并原样落为 `canonical_.../heavy_case_last_run_run2_transcribed.json`（含 provenance 说明）。run 3 同样经 `heavy_case_lock run` 执行（`LOCKRUN_EXIT=0`）。
4. `production_results.json` / `resume_final_unique.json` 是探针固定输出文件，会被后续运行覆写；canonical 值已快照到 `canonical_20261116T070232Z/`。
5. 未跑 1e6；分层性能只覆盖 1e4/1e5。

## 10. 子代理台账（本叶）

| 角色 | subagent_type | description | actual_agent_id（task_id） | 第二落点 | 状态 |
|---|---|---|---|---|---|
| 生产接线探针叶 | general（本叶） | WP06 生产接线探针 | `ses_e1cd9db1effexLkyDiS9R36N7o`（其拉起方=上层；本叶仅登记被拉起关系由主线程回填） | 本文件 + `production/evidence_20261116/**` | 进行中（交回主线程） |
| 独立核验叶 | general | WP06 生产接线独立核验 | `ses_e1cd9db1effexLkyDiS9R36N7o` | `production/evidence_20261116/independent_verify_20261116T065926Z/VERIFY_REPORT.md` | 已完成（PASS） |

> 说明：上表 task_id 为独立核验叶的返回 ID；本探针叶自身的 `task_id` 由拉起方（上层/主线程）从 `task` 工具结果捕获并回填，本叶不自造。

---

**未声称**：本报告不构成 PASS 闭合、不构成 GN-004、不构成 LAND-VERIFY、不构成人类验收。闭合由主张者/人类裁决。
