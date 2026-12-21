# GL-C · WP-07 · Leaf-2 通道 A 报告（多写者探针 + F40 正式执行）

- 日期：2026-11-15
- 角色：Leaf-2（通道 A 探针叶；**只做过饱和机械化测试 + F40 正式执行**；不做独立核验〔归 Leaf-3〕、不写收口结论、不宣称整体闭合）
- 组契约：`test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/GL_C_WP07_GROUP_CONTRACT.md`（§5 红先证/并发注入、§6 时间墙）
- 变更档：`.trae/documents/20261115_模块14_WP07_多写者.md`
- 四锚：`.trae/specs/f37-anchor-discovery/{tasks.md §2 WP-07, topology.md §10.5, checklist.md C-AD-15}`（本叶读原文段落）
- 被测产品（Leaf-1 已落地，本叶未改）：
  - `modules/模块0_核适配层/u0_anchor_index.py` → `ShardedIndex.apply_changes(expected_versions=...)` / `get_row_version` / `IDX-E-CONFLICT` / `IDX-E-BUSY`
  - `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py` → durable `append_journal` 幂等 + `BEGIN IMMEDIATE` / `CUI-E-206`

> 本报告只陈述通道 A 事实与实测数字；**C-AD-15 最终判定需 Leaf-3 独立核验**，本叶不写收口结论、不宣称通过验收。

---

## 1. 交付物

| 文件 | 作用 |
|---|---|
| `impl/probe_wp07.py` | 探针（6 案：R1–R6；每案 RED/GREEN + 器械自检 + 代码级时间墙 + finally 清理） |
| `impl/worker_wp07.py` | 子进程工作脚本（`naive_rmw` / `cas_increment` / `hold_txn` / `hold_storage`；文件握手，无 PIPE 长读） |
| `impl/results/<stamp>_<case>.json` | 探针逐步证据（selfcheck / red_first / measurements，只追加） |
| `impl/evidence_f40/<run>/` | F40 适配器证据（summary/每案 result/time_wall/preflight/stdout/…） |
| `impl/LEAF2_REPORT.md` | 本文件 |

## 2. 正式执行命令（F40 唯一入口 + 全局重活锁）

R6 含 1e4 批量 → **整轮持重活锁**；whole=300s > 120s 按适配器审批门需 `--approved-overrun`（授权依据 = 组契约 §6「whole ≤300s」）。

```text
python test_reports/_harness/heavy_case_lock.py run --owner GL-C-WP07 --timeout 300 -- `
  python test_reports/_harness/test_entry_adapter.py `
    --script <abs>\impl\probe_wp07.py --script-arg=--case --script-arg=R1 `
    --script ... --script-arg=--case --script-arg=R2 `
    --script ... --script-arg=--case --script-arg=R3 `
    --script ... --script-arg=--case --script-arg=R4 `
    --script ... --script-arg=--case --script-arg=R5 `
    --script ... --script-arg=--case --script-arg=R6 `
    --case-timeout-s 120 --whole-timeout-s 300 `
    --approved-overrun --approval-ref "GL_C_WP07_GROUP_CONTRACT_sec6_whole_le_300" `
    --evidence-dir <abs>\impl\evidence_f40\20261115T141500Z_wp07_full `
    --cwd D:\eureka_agent
```

- `heavy_case_last_run.json`：`status=PASS`，`exit_code=0`，`elapsed_s=7.172`，`timed_out=false`，`avail_before=8265.7MB / after=7623.3MB`，preflight `disk_free=44.62GB / cpu=47.4%`，锁 `held=true` 后正常释放（现 `status.held=false`）。
- 每案子进程均 `CREATE_NO_WINDOW`；`orphans.json` 六案全 `[]`（无残留、无可见弹窗）；子进程临时目录 `finally` 清理（本叶 temp 前缀 `wp07_R*_` 已无残留）。

## 3. F40 六值结论（formal）

`summary.json`：`exit_code=0`，`counts={'PASS':6,'FAIL':0,'BLOCKED':0,'UNDECIDABLE':0,'STALL':0,'TIMEOUT':0}`，`wall_actual_total=6.389s`。

| 案 | F40 status | wall_actual | probe elapsed | 器械自检 | RED/GREEN（非恒真） |
|---|---|---|---|---|---|
| R1 naive RMW | **PASS** | 1.068s | 0.386s | 6/6 pass | red_ok=True green_ok=True |
| R2 两写者 20/20 | **PASS** | 1.047s | 0.433s | 5/5 pass | red_ok=True green_ok=True |
| R3 争用显式 busy | **PASS** | 1.551s | 0.835s | 5/5 pass | 2 组 red/green 均 True |
| R4 kill/integrity | **PASS** | 1.050s | 0.536s | 6/6 pass | red_ok=True green_ok=True |
| R5 幂等重复单列 | **PASS** | 0.530s | 0.078s | 4/4 pass | red_ok=True green_ok=True |
| R6 规模 1e4 | **PASS** | 1.049s | 0.489s | 3/3 pass | red_ok=True green_ok=True |

> 全部 6 案 `PASS`（墙内自然 `exit 0`）；单案墙 120s / 整轮墙 300s 实际远未触及（max wall 1.551s；max probe elapsed 0.835s）。无 TIMEOUT / STALL / BLOCKED / UNDECIDABLE。

## 4. 每案 RED/GREEN + 实测数字

> 判据两跑制：RED = 反事实断言（**必须** `AssertionError`）证明判据非恒真；GREEN = 正向断言（**必须**通过）。每案先落器械自检（观测动作确实发生），否则只能 `UNDECIDABLE`。

### R1 — naive RMW 静默丢写（control，红先证）

- 结构：两子进程各读同一行 `generation`（`base=1`）→ 文件握手确认**双方都读过** → 各自写回 `base+1`（**不带** `expected_versions`）。
- 器械自检（6/6）：`two_writer_pids`（pid1=13536 / pid2=9708）、`both_opened`、`both_read_files`（read_1/read_2）、`both_exit0`、`both_reported_success`、`final_generation_observed=2`。
- **RED**：`assert final_gen == base+2 (=3)` → 失败（AssertionError）✅
- **GREEN**：`assert lost_update is True`（base1=base2=1、两方 success、final=2）→ 通过 ✅
- 实测：`base_1=1, base_2=1, wrote_1=2, wrote_2=2, final_generation=2, lost_update=true`；两方 `apply_changes` 均返回 `accepted=applied=1`。**= 静默丢写被观测到**（control 成立）。

### R2 — 版本保护（两写者 20/20，CAS 重读重试）

- 结构：两子进程各 20 轮；每轮「读 `(generation, row_version)` → 用 `expected_versions={id: row_version}` 写 `generation+1`」；`IDX-E-CONFLICT` → 重读重试；`IDX-E-BUSY` → 计入 rejected 后退避重试。
- 器械自检（5/5）：`two_writer_pids`（32372 / 1696）、`both_opened`、`both_exit0`、`final_generation_observed`（init=0 / final=40）、`per_call_counters_ok`（每次成功 `accepted==applied==1 且 explicitly_rejected==0`）。
- **RED**：`assert final_gen == applied_total - 1`（期望恰丢 1 次）→ 失败 ✅
- **GREEN**：`assert applied_1==20 and applied_2==20 and final==applied_total and accepted_total==applied_total+rejected_total` → 通过 ✅
- 实测：
  - `applied_1=20, applied_2=20`（**两写者 20/20**）
  - `rejected_1=2, rejected_2=1`（CAS 冲突显式计入，重试后成功）
  - `calls_1=22, calls_2=21` → `accepted_total=43`
  - `applied_total=40`，`explicitly_rejected_total=3`
  - `initial_generation=0, final_generation=40, generation_delta=40`
  - **`accepted_total(43) == applied_total(40) + explicitly_rejected_total(3)` = true**（C-AD-15 守恒）
  - `no_silent_loss: generation_delta(40) == applied_total(40)` = true（**零静默丢写**）

### R3 — 争用显式 busy（index `IDX-E-BUSY` / storage `CUI-E-206`）

- index：同进程双连接真实 SQLite 写锁（owner `BEGIN IMMEDIATE` 持锁，`ANCHOR_INDEX_BUSY_TIMEOUT_MS=150`，第二写者 `upsert`）。
- storage：跨进程（worker `hold_storage` 打开 durable 即 `BEGIN IMMEDIATE` 持锁，`CUI_SQLITE_BUSY_TIMEOUT_MS=150`，主进程 `second.open`）。
- 器械自检（5/5）：`index_owner_lock_held=true`、`index_code_observed=IDX-E-BUSY`、`storage_worker_alive_at_ready`（pid=4696）、`storage_worker_exit0`、`storage_code_observed=CUI-E-206`。
- **RED（index）**：`assert code != IDX-E-BUSY`（若吞异常/无 busy 必非 BUSY）→ 失败 ✅；**GREEN（index）**：`assert code == IDX-E-BUSY` ✅
- **RED（storage）**：`assert code != CUI-E-206` → 失败 ✅；**GREEN（storage）**：`assert code == CUI-E-206` ✅
- 实测：`index_contention_code=IDX-E-BUSY`、`storage_contention_code=CUI-E-206`、`storage_durable_mode=durable`、`index_silent_success=false`、`storage_silent_success=false`（**均非静默成功**）。
- 说明：「无限等待」路径未被实测采样（会触发 stall），以反事实断言证明判据对「吞掉 busy」有区分力。

### R4 — kill 持有写事务进程后 integrity / 回滚

- 结构：预置 `body_hash=ORIG` → worker 打开 index 并对同片 `BEGIN IMMEDIATE + UPDATE body_hash=UNCOMMITTED`（未提交）→ touch ready → 父进程 `kill` → 重开 shard DB 做 `PRAGMA integrity_check` + 读值。
- 器械自检（6/6）：`worker_ready_before_kill`（pid=7088）、`worker_killed=true`、`shard_db_exists`、`integrity_check_ran`、`rollback_value_observed`（before/after）、`integrity_check_has_discrimination=true`。
- **RED**：`assert after == "UNCOMMITTED"`（未提交可见）→ 失败 ✅
- **GREEN**：`assert after == "ORIG" and integrity_check == "ok"` → 通过 ✅
- 非恒真证据（器械自检）：另建一个**故意损坏**的 sqlite 库（覆写 page-1 b-tree 头），`PRAGMA integrity_check` 被检出非 `ok`/抛错 → `corrupt_db_detected=true`，证明 `integrity_check` 判据能红。
- 实测：`integrity_check=ok`、`before_body_hash=ORIG`、`after_body_hash=ORIG`、`uncommitted_visible=false`（kill 后未提交数据**未被**当作已提交）。

### R5 — 幂等重复单列

- 结构：durable `append_journal` 同 `idempotency_key="k1"` 同 payload 两次 → 关库后直查 `journal WHERE idem='k1'`。
- 器械自检（4/4）：`storage_opened_durable`、`first_not_idempotent`（seq=1）、`second_idempotent`（seq=1）、`single_journal_row`（rows_for_key=1）。
- **RED**：`assert second.idempotent is False` → 失败 ✅
- **GREEN**：`assert second.idempotent and first.seq==second.seq and count==1` → 通过 ✅
- 实测：`first_idempotent=false, second_idempotent=true, first_seq=second_seq=1, journal_rows_for_key=1`（**单列，只算 1 次**；幂等重复走 storage 层、不并入 index 的 `accepted/applied`）。

### R6 — 规模 1e4（单写者 `apply_changes`）

- 结构：`ShardedIndex(shards=8)` 单次 `apply_changes(10000 rows, [], validate=False)`（不跑 1e6/1e7；本叶无 dev/live）。
- 器械自检（3/3）：`apply_changes_returned`、`final_row_count_observed=10000`、`elapsed_observed=0.191s`。
- **RED**：`assert applied == n-1`（丢一行）→ 失败 ✅
- **GREEN**：`assert accepted==applied==n and explicitly_rejected==0 and final_count==n` → 通过 ✅
- 实测：`n=10000, processed=10000, delta=10000, accepted=10000, applied=10000, explicitly_rejected=0, idempotent_duplicates=0, final_row_count=10000, elapsed_s=0.191`。**`accepted == applied == 10000`（无冲突路径 `accepted==applied+0`）**。

## 5. C-AD-15 计数聚合（实测）

| 指标 | R2（两写者 CAS） | R6（1e4 单写者） | 等式 |
|---|---|---|---|
| `accepted` | 43（43 次变更提交） | 10000 | — |
| `applied` | 40 | 10000 | — |
| `explicitly_rejected` | 3（CAS 冲突，显式） | 0 | — |
| `idempotent_duplicates`（单列） | 0（不并入 accepted/applied；R5 单测证明单列） | 0 | — |
| **`accepted == applied + explicitly_rejected`** | **43 == 40+3 ✅** | **10000 == 10000+0 ✅** | 成立 |
| 无静默丢写（`generation_delta == applied` / `final_count == applied`） | 40 == 40 ✅ | 10000 == 10000 ✅ | 成立 |
| 两写者 20/20 | applied_1=20 ∧ applied_2=20 ✅ | — | 成立 |

## 6. 器械自检与红先证

- **器械自检**：6/6 案全通过（观测动作确实发生：子进程 PID/握手文件/DB 实际行数/真实行值/行版本计数 >0 或已定义）；无任一案因观测未发生而降级。
- **红先证（两跑制）**：6/6 案 RED 均按预期 `AssertionError`、GREEN 均通过 → 全部 `non_tautological=true`；R4 另加「故意损坏库 → integrity_check 非 ok」证明完整性判据能红。
- 结论：**器械自检成立、红先证成立**（以本探针证据为准；独立复算归 Leaf-3）。

## 7. 实际写过的路径（本叶自证）

1. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/probe_wp07.py`
2. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/worker_wp07.py`
3. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/results/*.json`（探针证据，只追加）
4. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/evidence_f40/**`（F40 证据，只追加）
5. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/LEAF2_REPORT.md`（本文件）

未写：产品代码（`storage.py` / `u0_anchor_index.py`）、`cui/core/runtime.py`、`cui/root/tree.py`、`cui/cbor.py`、`cui/root/nodes.py`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根 `AGENTS.md`、`current-note.md`。子进程 `PYTHONDONTWRITEBYTECODE=1` + `sys.dont_write_bytecode`，未向产品树写 `.pyc`（已核 `u0_anchor_index`/`storage`/`gap_common` 的 pyc mtime 均早于本叶运行）。

## 8. 残留 / 未判定项

| 项 | 状态 / 去向 |
|---|---|
| C-AD-15 最终判定 | **未由本叶收口**；本叶只交付通道 A 实测证据（6/6 PASS），独立核验与代码事实核对归 Leaf-3 |
| R3「无限等待」路径 | 未实测（会触发 stall）；以反事实断言证判据对「吞掉 busy」有区分力 |
| 跨片 CAS 非原子（router.db ↔ shard_n.db 无 2PC） | 承接组契约残差 R4 / `WP07-SEQ` → WP-08；R2/R6 均在单库/单片语义内验证 |
| busy 超时值 | 探针用 150ms；产品默认 5000ms（`ANCHOR_INDEX_BUSY_TIMEOUT_MS` / `CUI_SQLITE_BUSY_TIMEOUT_MS`），属运维可调（`WP07-BUSY`） |
| 1e5 / 1e6 / dev / live / 重启核桥 / pip | 本叶未跑（组契约 §6 禁止或超范围） |
| 其他支线遗留 temp 目录（`wp07_s3_*` / `wp07_wp03_*` / `wp07_probe_*`） | 非本叶产物，按纪律只清自身（`wp07_R*_`），未触碰 |
