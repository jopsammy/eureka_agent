# WP-09 · L3 final F40 证据（2026-11-15）

> 任务：GL-A / WP-09（Δ100 端到端 tree/checkpoint 优化）· L3 探针与证据叶。
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）。代码状态：tree.py 05:15（cache=16384）、
> cbor.py 05:17、checkpoint/runtime 05:05–05:06、storage 05:06。
>
> ## 判定（先写结论）
>
> **WP-09 字面目标未达：Δ100 compact median = 55.40ms > 50ms → 产品红。不得写成 PASS。**
> `closure.can_close_wp09 = false`。本轮未改产品代码、未改探针判据/阈值；红原样记录。

---

## 1. 运行与总账

| 轮 | run_id | counts | exit | whole wall | 审批引用 | 证据目录 |
|---|---|---|---|---|---|---|
| A2（5 case） | `20261115T022113Z_7308` | PASS 4 / FAIL 1 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0 | 1（因产品红） | 195.881s | `GL_A_WP09_L3_finalA2_20261115_whole300`（`--approved-overrun`） | `runs/20261114_wp09_final_A2/` |
| B（4 case） | `20261115T022454Z_12964` | PASS 4 / FAIL 0 / 其余 0 | 0 | 26.735s | `GL_A_WP09_L3_finalB_20261115_whole300`（`--approved-overrun`） | `runs/20261114_wp09_final_B/` |

**被取代的尝试（保留、不作最终证据）**：`runs/20261114_wp09_final_A/`

- attempt#1：preflight `BLOCKED`（whole 300s 未带 `--approved-overrun`，exit 2，0 spawn）；
- attempt#2：完成 compact/legacy/tree；f38 暴露 **D-T2 器械缺陷**（Popen 缺 `cwd` ⇒ pytest
  `ERROR: file or directory not found: tests/test_cui_core.py`，0.79s，UNDECIDABLE）；
  flag_rollback 期间适配器被外部终止（progress 停在 10:19:21，无终态）。
- 处理：只修 instrumentation（`common.spawn_no_window` 增 `cwd`；f38 传 `CUI_ROOT`），**未改任何阈值/断言**，
  然后以 A2 重跑为最终证据。详见 `runs/20261114_wp09_final_A/ATTEMPT_NOTE.md`。

### 1.1 每 case 墙（适配器 `result.json`）

| 轮 | case_id | 状态 | 墙(s) | exit |
|---|---|---|---|---|
| A2 | delta_f_compact | **FAIL** | 9.308 | 1 |
| A2 | delta_f_legacy_red | PASS | 101.030 | 0 |
| A2 | tree_contract | PASS | 3.077 | 0 |
| A2 | f38_regression | PASS | 9.765 | 0 |
| A2 | flag_rollback | PASS | 72.654 | 0 |
| B | delta_persistence | PASS | 11.256 | 0 |
| B | crash_green | PASS | 2.070 | 0 |
| B | crash_red | PASS | 2.583 | 0 |
| B | baseline_1e4 | PASS | 10.784 | 0 |

> `FAIL` 的 reason = `nonzero_exit:1`：探针机判 `checks.f_median_le_50ms=false`（产品红），非墙/非器械。

---

## 2. Δ100（compact 主判据 / legacy 消融）

### 2.1 compact（`CUI_TREE_COMPACT=1`，默认）

6 轮样本（升序可复算）：

```
54.5433, 51.6274, 57.7401, 53.7492, 56.2591, 57.6669
sorted: 51.6274, 53.7492, 54.5433, 56.2591, 57.6669, 57.7401
median = (54.5433 + 56.2591) / 2 = 55.4012ms
```

| 轮 | elapsed_ms | ingest_ms | checkpoint_ms | written_nodes | entries | verify_ok | processed | journal Δ |
|---|---|---|---|---|---|---|---|---|
| 0 | 54.5433 | 14.2475 | 40.2958 | 650 | 10000 | true | 100 | 100 |
| 1 | 51.6274 | 13.5188 | 38.1086 | 650 | 10000 | true | 100 | 100 |
| 2 | 57.7401 | 16.3180 | 41.4221 | 650 | 10000 | true | 100 | 100 |
| 3 | 53.7492 | 13.9210 | 39.8282 | 650 | 10000 | true | 100 | 100 |
| 4 | 56.2591 | 16.0053 | 40.2538 | 650 | 10000 | true | 100 | 100 |
| 5 | 57.6669 | 14.6266 | 43.0403 | 650 | 10000 | true | 100 | 100 |

- **median 55.4012ms**（`median_of_repeats_ms` = 56.2591，后 5 轮口径）；min 51.6274 / max 57.7401。
- 构成：checkpoint 38.11–43.04ms（占单轮 71.6–74.6%），ingest 13.52–16.32ms。
- 器械自检：`processed=100`、`journal_event_delta=100`、`written_nodes=650>0`、`entries=10000`、
  `verify_ok=true`（`verify_checked=13349`）、基线 checkpoint seq=1 root 非空 —— 全 true。
- 波动范围（不取最优）：本轮 **55.40**；final_A 单跑 **60.05**；GL-A dry-run **66.56** ⇒ 55.4–66.6ms。

### 2.2 legacy 消融（`CUI_TREE_COMPACT=0`）

```
193.9331, 179.4877, 178.7022, 188.5529, 204.7513, 225.9617
sorted: 178.7022, 179.4877, 188.5529, 193.9331, 204.7513, 225.9617
median = (188.5529 + 193.9331) / 2 = 191.2430ms
```

- `checks.ablation_red_established=true` → **RED 已建立**（exit 0 ≠ 产品绿）。
- `written_nodes=1624`/轮；器械自检全 true。
- 同机对照：compact 55.40 vs legacy 191.24 ⇒ 压缩确实承重（3.45×），但不足以跨过 50ms。

### 2.3 P / F 双口径（WP-02 `probe_delta_persistence`）

| 口径 | 中位数 | 构成 | 判定 |
|---|---|---|---|
| P（storage：100 ingest + `journal.fsync`） | **15.648ms** | ingest 14.908 + fsync 0.740 | ≤50 ✅（storage 口径达标） |
| F（full runtime：100 ingest + checkpoint） | **56.7585ms** | ingest 13.819 + checkpoint 43.446 | >50 ❌（与 compact 红一致） |

`machinery M1–M5` 全 true（accepted 100/轮、journal +100、fsync 重开可见、checkpoint seq 严格 +1、账本非空）。

---

## 3. tree 契约（`wp09_tree_contract`）

- 父聚合 `checks` **17/17 true**：`both_modes_order_entries_verify`、`both_modes_apply_entries_equal`、
  `both_modes_proof_roundtrip`、`both_modes_proof_contract`、`both_modes_gc_contract`、
  `mode_flag_effective`、`cross_legacy_to_compact_{read_verify_proof,update}`、
  `cross_compact_to_legacy_read_verify_proof`、`child_*` 等。
- **proof 层数（器械）**：compact `[2,2,2]`、legacy `[13,13,13]`；`proof_header_depth_consistent=true`
  （`hamt_depth == level_count`）。
- **跨模式 root hash**：1/2 条相等；64/500 条**不等**（冻结设计 §6 残差，作事实字段，不作判据）；
  跨模式只要求 entries 语义相等 + 读/verify/proof 可用 —— 全 true。
- **红先证**：
  - proof 正向 `ok=True` vs 篡改 / 错 path / 错 entry 分别 `CUI-E-213` / `CUI-E-233` / `CUI-E-215`，全 `ok=False`；
  - GC 控制臂 `aborted=False` vs 删一个可达 internal 后 `aborted=True` + `CUI-E-226`，`tombstoned=[]`。
- 子进程 3/3 `exit=0` + report `GREEN`；`all_sizes_have_nodes=true`（1/2/64/500）。

---

## 4. f38 回归（`wp09_f38_regression`）

原文末行（`stdout.log` 的 `output_tail`）：

```
103 passed, 37 subtests passed in 8.59s
```

- `checks`: `exit_zero=true` / `passed_103=true` / `subtests_37=true` / `no_failed_marker=true`；
  `duration_s=9.363`，case 墙 9.765s。
- **D-T2 器械缺陷（已修、已留痕）**：首次尝试因 Popen 未设 `cwd` 在 `D:\eureka_agent` 下跑 pytest，
  0.79s 报 `ERROR: file or directory not found: tests/test_cui_core.py`（UNDECIDABLE，非产品红）。
  修法 = `spawn_no_window(..., cwd=...)` + f38 传 `CUI_ROOT`；**测试文件与断言零改动**。
- 无 `.pytest_cache`（`-p no:cacheprovider`）、`PYTHONDONTWRITEBYTECODE=1`。

---

## 5. 回退可用（`wp09_flag_rollback`）

- `CUI_TREE_COMPACT=0` 下：1e4 基线 6.0808s（entries=10000、`verify_ok=true`、
  `proof_depth=13` ⇒ flag 真实生效）；Δ100 3 轮 196.1423 / 189.2613 / 191.9439ms，
  **median 191.9439ms**（预期 >50，`timing_expectation_met=true`）。
- `machinery M1–M5` 全 true；`checks` 全 true；status `GREEN`（= 回退可用，非优化达标）。

---

## 6. 基线 / 读回 / 崩溃

### 6.1 1e4 基线读回（`probe_baseline_readback`）

- `elapsed_s = 3.1285`（≤30s ✅）；13 项 `checks` 全 true（`tree_entries_eq_n`、`reverse_records_eq_n`、
  `reverse_api_eq_n`、`journal_events_eq_n`、`frame_le_1mb`、`no_204`、`not_silently_reset` 等）。
- 重开：`state=ready`、`tree_entries=10000`、`reverse_api=10000`、`last_seq=1`、
  `last_root=90ce0d5ba5f0f17603fd302bcb0c5d29684e1e28ab382dc6fda908eac64a46b9`。

### 6.2 崩溃恢复（WP-02 `probe_crash_recovery`，真 kill）

| 臂 | status | 关键事实 |
|---|---|---|
| green（durable + checkpoint） | **GREEN** | writer PID 17324（kill 前后一致）、`exited=true`；journal `fs.written=1000`、`integrity_check=ok`；重开 `last_seq=1`、`last_root=b729a77b…`、`tree_entries=1000`、`reverse_api=1000`、`state=ready`；`green_pass=true` |
| red（消融：legacy + 无 checkpoint） | **RED_ESTABLISHED** | journal 1100 行仅 `fs.written`；重开 `last_seq=0`、`last_root=null`、`reverse_api=0`、`tree_entries=null`、`manifest_status=undecidable`；`red_assertion_observed=true` |

两臂 `machinery M1–M5`（PID 匹配 / 进程已退 / writer 进度 / kill 前尾部 / verifier 观测）全 true。

---

## 7. 红先证映射

| 判据 | 绿侧（是否成立） | 红侧（是否成立） | 结论 |
|---|---|---|---|
| Δ100 F ≤50ms | compact 55.40ms ⇒ **不成立**（产品红） | legacy 191.24ms >50 ⇒ 成立 | 同一判据有区分力；消融证明 compact 承重但不足 |
| tree proof | 正向 `ok=True` | 篡改/错 path/错 entry 全 `ok=False`（213/233/215） | 判据非恒真 |
| tree GC | 控制臂 `aborted=False` | 删可达节点 `aborted=True` + `CUI-E-226` | 判据非恒真 |
| 崩溃 | green：`last_seq=1`/root 非空/reverse=1000 | red：`last_seq=0`/root null/reverse=0 | 崩溃语义判据非恒真 |
| flag | legacy `proof_depth=13` | compact `proof_depth=2` | `CUI_TREE_COMPACT` 真实生效 |

---

## 8. 归因锚（三件套）

### 8.1 测量构成（产品侧）

- Δ100 compact = **55.40ms**：checkpoint **38.11–43.04ms**（71.6–74.6%）+ ingest 13.52–16.32ms。
- `written_nodes = 650`/轮（100 change；compact 后不再重写 13 层祖先链），`verify_checked = 13349`。
- legacy 同机 = 191.24ms、`written_nodes=1624`/轮。
- 与 L1 侧 profile 同构：`tree.py:948 apply` → `_update_hamt`（369/84 调用）、`_write_internal` **269**、
  `_write_shardnode` **184**、`_write_leaf` 100、`_write_shard` 84；`_load_node` 1309（冷）/125（暖）；
  sqlite `execute` 1082；`storage.fsync_journal` 4 / `_commit_pending` 4；每轮 **3 commits**（checkpoint），
  ingest commits = 0。（来源：`leaves/L1/profile_delta_result.json`、`leaves/L1/microbench_result.json`，
  n=3000/1e4 compact；microbench n=1e4 compact median 65.41ms / written_nodes 635，与本轮 650 一致。）

### 8.2 日志/证据行

- `runs/20261114_wp09_final_A2/delta_f_compact/stdout.log`：`checks.f_median_le_50ms=false`、
  `median_ms=55.4012`、`samples_ms=[…]`、`machinery` 全 true。
- `runs/20261114_wp09_final_B/delta_persistence/stdout.log`：`f_total_ms.median=56.7585`、
  `f_checkpoint_ms.median=43.4457`。
- `runs/20261114_wp09_final_A2/delta_f_legacy_red/stdout.log`：`ablation_red_established=true`。

### 8.3 状态快照（每轮 root/entries/verify）

| 轮 | root_oid | entries | verify_ok | verify_checked |
|---|---|---|---|---|
| 0 | `82b8e010…b62dba` | 10000 | true | 13349 |
| 1 | `e869f40d…22ee62` | 10000 | true | 13349 |
| 2 | `849d0333…451fa` | 10000 | true | 13349 |
| 3 | `9319c16e…0d62f` | 10000 | true | 13349 |
| 4 | `9aa24012…b022` | 10000 | true | 13349 |
| 5 | `c895d53d…8dee2` | 10000 | true | 13349 |

### 8.4 函数/行锚

`cui/core/runtime.py:909 checkpoint`、`:928 _checkpoint_locked`、`cui/core/checkpoint.py:188 publish`；
`cui/root/tree.py:948 apply`、`:692 _update_hamt`、`:370 _write_internal`、`:400 _write_shardnode`、
`:327 _load_node`；`cui/api.py:363 _NormalizedTree.apply`；`cui/adapters/sqlite/storage.py:421 fsync_journal`、
`:277 _commit_pending`。

---

## 9. 器械自检汇总

| case | 器械自检 |
|---|---|
| delta_f_compact / legacy | `processed=100`、journal Δ=100、`written_nodes>0`、root/entries 一致 + verify ok、baseline checkpoint 已发布（两臂） |
| tree_contract | 3 child `exit=0`+report GREEN；各 size nodes>0；proof 头部 `(d,d)`；GC/proof 双臂可区分 |
| f38 | 子进程输出非空、pytest 摘要存在、`PYTHONDONTWRITEBYTECODE=1` |
| flag_rollback | proof 层数=13（flag 生效）、baseline/轮次 entries+verify、`written_nodes>0`、root oid 可解析 |
| persistence | M1–M5 全 true |
| crash green/red | M1–M5 全 true；真 kill；verifier 独立观测 |
| baseline_1e4 | 重开 `tree_entries=10000`、`reverse_api=10000`、`state=ready` |

---

## 10. 与 50ms 的差距与选项（交 GL-A / 人类裁决）

- 差距：**+5.40ms（+10.8%）**；中位 55.40ms（历史 60.05 / 66.56）。
- 构成上 checkpoint 已占 71.6–74.6%；ingest 13.5–16.3ms 已接近 P 口径（P=15.65ms）。

可能选项（本叶不自行裁决）：

1. **契约级**：接受暖态 / checkpoint-only 口径（checkpoint-only 38–43ms ≤50）——需契约变更 + 人类授权，
   且与「100 change + checkpoint」字面口径不同。
2. **格式/几何级**：进一步减写（internal 批量写 / 减少 shard 数或 `SHARD_MERKLE_DEPTH`）——改 root 几何/格式，
   触碰 f38 与兼容边界，风险高。
3. **重基线阈值**：把 WP-09 字面门槛从 50ms 调整（如 80ms）——需人类裁决，且推翻变更档与
   GROUP_CONTRACT 冻结值。
4. **维持现状记红**：接受 55–67ms 作为当前现状，待后续批次决定，不得静默改绿。

---

## 11. 诚实边界

1. `final_A` 为失败/混合尝试（preflight BLOCKED + 外部终止 + f38 D-T2），**最终证据只取 A2/B**。
2. compact 三次中位 55.40 / 60.05 / 66.56，**按范围引用，不取最优值**；即使取最优 55.40 仍 >50。
3. f38 首次失败是 D-T2 器械缺陷（缺 cwd），已修 instrumentation 后绿；未改阈值/断言。
4. legacy case 101–110s 的主体是探针每轮全树 verify（110,603 节点）×6，**非产品 Δ100**；
   verify 在计时窗口外，不影响 legacy median。
5. P 口径达标 ≠ F 口径达标；不得用 P 绿覆盖 F 红。
6. 本报告不宣称 WP-09 闭合；`can_close_wp09=false`。

---

## 12. 证据索引

```
evidence/
  RESULTS.md / RESULTS.json / RAW_EXTRACT.json
  runs/20261114_wp09_final_A2/   # 最终 5-case（含 1 个预期 FAIL）
  runs/20261114_wp09_final_B/    # 最终 4-case（P/崩溃/基线）
  runs/20261114_wp09_final_A/    # 被取代尝试 + ATTEMPT_NOTE.md（保留，不作证据）
```
