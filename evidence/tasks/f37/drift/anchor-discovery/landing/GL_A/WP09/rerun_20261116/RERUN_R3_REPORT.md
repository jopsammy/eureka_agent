# WP-09 R3 重跑报告（1e4 · F40 唯一入口）

> 执行叶：WP-09 R3 重跑叶（general，执行/取证）。只跑 1e4 四 case，不跑 1e6 / dev / live。
> 日期：2026-11-16（本地）。
> 写面：仅 `landing/GL_A/WP09/rerun_20261116/**`；未改产品 `cui/**`、`public/**`、`.trae/**`、tests、ledger、current-note、其它 WP。
> **强制召回执行**：本节点已加载 `G0-zero-mask-meta-discipline-ritual`（lelouch / Zero）；角色 = 叶（执行/取证），结论外置（本报告只陈述机判事实与证据路径，不宣称产品闭合）。

## 1. 运行环境与前置

- 工作根：`D:\eureka_agent`；Python：`D:\miniconda3\python.exe`。
- heavy lock：`owner=GL-A-WP09-R3`，`timeout=300s`；preflight PASS（avail≈9581MB、disk free 44.51GB、CPU 14.1%，lock 自持）。
- 结果：heavy lock 正常释放；`heavy_case_last_run.json` = `status=FAIL, exit_code=1, elapsed_s=40.526, timed_out=false`（FAIL 来自 v3 case 的 probe 非零退出，见 §4；不是墙/资源/超时）。

## 2. 命令（实际执行原文）

```powershell
python test_reports/_harness/heavy_case_lock.py run --owner GL-A-WP09-R3 --timeout 300 -- python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/impl/wp08/pack_depth/measure/measure_pack_depth.py" --script-arg PACK_DEFAULT `
  --script "test_reports/f37/drift/anchor-discovery/impl/wp08/pack_depth/measure/measure_pack_depth.py" --script-arg V3_CONTROL `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/probes/wp09_f38_regression.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_crash_recovery.py" --script-arg --mode --script-arg green `
  --case-id pack_default_r3 --case-id v3_control_r3 --case-id f38_r3 --case-id crash_green_r3 `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --parallel 1 `
  --approved-overrun --approval-ref "GL-A-WP09-R3-rerun-20261116" `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/rerun_20261116/run2"
```

> 说明：任务模板未含审批参数，但 F40 对 `whole_timeout_s=300s>120s` 强制 `--approved-overrun + --approval-ref`（RUNBOOK §2.5 同口径）。首次尝试（未带审批）在 0.034s 被 `BLOCKED(approval_required)`、**未 spawn**，已整体移入 `rerun_20261116/attempt1_blocked_approval/` 留存；正式证据 = `run2/`。

## 3. run_id 与六值状态

- **run_id = `20261116T024855Z_31324`**（`run2/summary.json`）。
- 适配器六值：`PASS=3 / FAIL=1 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`；`exit_code=1`；`wall_actual_total=39.847s`（whole 上限 300s，无墙违规）。
- 审批：`approved_overrun=true`、`human_approved=false`、`approval_ref=GL-A-WP09-R3-rerun-20261116`。

## 4. 四 case 结果

| case_id | 适配器六值 | 探针 status | exit | wall_actual | 要点 |
|---|---|---|---|---|---|
| `pack_default_r3` | **PASS** | GREEN | 0 | 11.370s | Δ100 6 轮中位 **47.5483ms ≤50**；`f_median_le_50ms=true`；machinery 5/5 |
| `v3_control_r3` | **FAIL** | RED | 1 | 12.397s | Δ100 中位 **57.4467ms >50**；`f_median_le_50ms=false`（probe RED 非零退出；**非产品门**，见 §6） |
| `f38_r3` | **PASS** | GREEN | 0 | 13.950s | `103 passed, 37 subtests passed in 12.48s`；checks 4/4 |
| `crash_green_r3` | **PASS** | GREEN | 0 | 2.083s | 真 kill→重开；K1–K10 判据通过；machinery 5/5 |

### 4.1 pack_default_r3（1e4 baseline + Δ100）

- baseline：`baseline_s=4.1239s`；entries `10000`；verify_checked `12583`；verify_ok `true`；written_nodes `12585`。
- Δ100（100 change + 1 checkpoint）×6 轮：samples_ms =
  `[51.8917, 41.5344, 49.2283, 46.8771, 48.2196, 43.3349]`
  - **median_ms = 47.5483**（≤ 50 门）；`median_of_repeats_ms=46.8771`；min/max = 41.5344 / 51.8917。
  - **samples_over_50 = 1/6**（仅首轮 51.8917；按 6 个样本逐值复算）。
- machinery：`M1_processed_eq_100=true`、`M1_journal_delta_eq_100=true`、`M2_written_nodes_positive=true`、`M3_root_entries_consistent=true`、`M4_baseline_checkpoint_published=true`；`machinery_ok=true`。
- `tree_env={mode: compact, CUI_TREE_COMPACT: "1"}`；`error_code=null`。

### 4.2 v3_control_r3（`CUI_TREE_NODE_PACK=0` 对照）

- baseline：`baseline_s=3.7844s`；entries `10000`；verify_ok `true`；written_nodes `12584`。
- Δ100 ×6 轮：samples_ms =
  `[62.4232, 53.4375, 53.3169, 61.4559, 65.5158, 48.3969]`
  - **median_ms = 57.4467**（> 50）；`median_of_repeats_ms=53.4375`；min/max = 48.3969 / 65.5158。
  - **samples_over_50 = 5/6**。
- machinery 5/5 true；`machinery_ok=true`；probe `status=RED`、`failed_checks=["f_median_le_50ms"]`。
- 适配器 FAIL 的成因 = 子进程 exit 1（probe 判据 RED），**非**墙/器械/资源失败。

### 4.3 f38_r3（回归事实）

- probe `status=GREEN`；`exit_code=0`；`duration_s=13.623`（pytest 内部 `12.48s`）；F40 wall 13.950s。
- `checks={exit_zero:true, passed_103:true, subtests_37:true, no_failed_marker:true}`。
- pytest 摘要原文：`103 passed, 37 subtests passed in 12.48s`。
- machinery：`observing_output_nonempty=true`、`pytest_summary_present=true`。

### 4.4 crash_green_r3（真 kill 回归事实）

- probe `status=GREEN`；`exit_code=0`；wall 2.083s；machinery `M1_pid_match/M2_process_exited/M3_writer_progress_seen/M4_tail_before_kill/M5_verifier_observed` 全 true。
- `confirmed_json`：`{checkpointed:true, confirmed:1000, mode:"durable", pid:31448, seq:1, root:"66c50d82dafb51a9c5228b1292ad411157c0d21e685612d1db40a303d953ebab", ts:1794797374.406}`。
- reopen：`state="ready"`；`last_seq=1`；`last_root="66c50d82dafb51a9c5228b1292ad411157c0d21e685612d1db40a303d953ebab"`（与 confirmed root 一致）；`tree_entries=1000`。
- 其他原始事实：`journal_recovery={last_seq:1004, records:1003, torn:false, truncated_bytes:0}`；`journal.event_rows=1000`；`reverse.records_total=1000`、`digests_ok=true`；`integrity_check="ok"`。
- 观测到的非判据字段（原样登记，不做推断）：`not_ready=true`、`ready_for_readers=false`、`last_coverage="partial"`、`manifest_status="partial"`（探针 K1–K10 判据均通过，这些字段不在 K 判据内）。

## 5. 证据路径（九件套）

根：`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/rerun_20261116/run2/`

| case | 九件套目录 |
|---|---|
| pack_default_r3 | `run2/pack_default_r3/{result.json,time_wall.json,preflight.json,cmd.json,stdout.log,stderr.log,progress.txt,resources.json,orphans.json}` |
| v3_control_r3 | `run2/v3_control_r3/{同名九件}` |
| f38_r3 | `run2/f38_r3/{同名九件}` |
| crash_green_r3 | `run2/crash_green_r3/{同名九件}` |

- 汇总：`run2/summary.json`、`run2/adapter.log`。
- 全量指纹清单（38 个文件，含九件套 + 汇总）：`rerun_20261116/EVIDENCE_MANIFEST.json`。
- 首次参数门尝试（非证据，仅过程留痕）：`rerun_20261116/attempt1_blocked_approval/`（BLOCKED approval_required，未 spawn）。

## 6. 证据指纹（mtime 本地时间 / sha256）

| case | 文件 | mtime | sha256 |
|---|---|---|---|
| pack_default_r3 | stdout.log | 2026-11-16T10:49:06 | f4611590649f0347f09b34d86d8c020be0dd782208ffe22b7a2e828216a14480 |
| pack_default_r3 | result.json | 2026-11-16T10:49:07 | c73c7065070f06fd96952b8c178ff2bb06e8e41088747c399d483c58a7128229 |
| pack_default_r3 | time_wall.json | 2026-11-16T10:49:07 | fc5b32d6aa3ee1dee21cf5ccd799570a85b84c27319164c2b49f16cb379fe557 |
| v3_control_r3 | stdout.log | 2026-11-16T10:49:19 | 61099a80c51b2d8cf2d468834fd1f901078cb1f55d00d340144f4307cc03af71 |
| v3_control_r3 | result.json | 2026-11-16T10:49:19 | 3941c5b79107e2c7b48972a2ab3088447fe379000b77c9bce113dc24d11b9f07 |
| v3_control_r3 | time_wall.json | 2026-11-16T10:49:19 | 3619d7e54332a4cae7e412651352c15a8eedcb6c8b2e1deaee373cdba9be1b53 |
| f38_r3 | stdout.log | 2026-11-16T10:49:33 | 669a30f7460687040cd57def6c8bd0f41905b5d4834bca80d5eb79f6da295385 |
| f38_r3 | result.json | 2026-11-16T10:49:33 | ed32f9016ae349e4753b2ebeaea9c725ea27d17bc47c95958e5455e07d8dc829 |
| f38_r3 | time_wall.json | 2026-11-16T10:49:33 | 515797de18c001f5251565829497a14becc4f2c3dee47759176b94b5c14b2274 |
| crash_green_r3 | stdout.log | 2026-11-16T10:49:35 | 5b296fad0cc59abdc59f9ca4b91eef8a0dc0e19ead88c825c93146b3c9a23fde |
| crash_green_r3 | result.json | 2026-11-16T10:49:35 | 5afe6075a4e535304d0124b4f073567f92e1a7699eb199a40d709971e5934461 |
| crash_green_r3 | time_wall.json | 2026-11-16T10:49:35 | 81b870003aec08637fc5f4ce445d08ca352b31a5bc14dcc224eae16274d1955d |

- `run2/summary.json` sha256：`426300a444592d66b699904d09dacf3b0302d1bed3236252568be877f5a00991`
- `run2/adapter.log` sha256：`69ccc2203eae368c81ce4b27f3258238c9d9457758eb6eb7ca70998eefa38166`
- `EVIDENCE_MANIFEST.json` sha256：`9f24412811343dcf0e3d9d5df5045916edf46146aced4bf14244cc9a5417307f`

## 7. 口径与边界（不得越写）

1. 本报告只记录**本轮重跑事实**：`pack_default_r3` median **47.5483ms**（≤50）、`v3_control_r3` median **57.4467ms**（>50，probe RED，非产品门）、f38 `103 passed + 37 subtests`、crash 真 kill 恢复事实。
2. **不写 WP-09 产品 PASS / 不宣称闭合 / 不替代 GN-004 结论**；`can_close_wp09` 不在本叶判定范围。
3. f38 / crash 为**回归事实**；pack / v3 为 **median 复核**（同一冻结 probe、6 轮中位、50ms 阈值未改）。
4. v3 的适配器 `FAIL` 仅表示 probe 判据 RED（`f_median_le_50ms=false`），不是器械/墙/资源失败，也不构成本轮其它 case 的阻断。
5. 未跑项（按指令）：**1e6、dev、live、1e7**；未跑 `CACHE_OFF_RED` 与其它 WP；未重启核/桥、未 pip、未弹窗（F40 `--no-window` 默认、子进程无窗）。
6. 未改任何测试/探针/产品/台账/ledger/current-note；证据目录只追加（首跑已移入 `attempt1_blocked_approval/` 留存，不删除）。
