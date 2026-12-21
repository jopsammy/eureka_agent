# URSL 单写锁 / 默认阻塞 / 抢占 证据（2026-11-05）

> **状态：未闭合。** 本目录只登记执行证据；闭合待上级 GN-004 复核。不自报 `task_id`。

## 一、结论

| 项 | 结果 |
|---|---|
| per-worktree 跨进程单写锁 | `cui/lock.py`（composition 层）+ `cui/core/lock.py`（core 契约 re-export）；`lease + stale takeover + 后来者只读` |
| 锁覆盖面 | `ingest / checkpoint / rollback / undo / restore / marker / residual` 全部经运行时写锁；`ControlServer.undo/restore/recovery` 受同一锁与状态门 |
| op 账本 | 复合写操作落 `op.started` / `op.finished`；崩溃遗留 `op.started` 在 attach 时补 `op.recovered`（lease 可恢复，不靠内存布尔） |
| 默认阻塞 | Undo 在任何副作用前检查 `write_locked` / `recovery_in_progress`，命中返回 `BlockedOutcome`（不产 receipt、不写 journal 副作用） |
| 抢占 | `cui.undo --priority=preempt` = 请求取消 + 等安全点；`cancel_check` 仅在路径边界、发布前触发；不在逐路径写/verify 中间硬杀 |
| 双向优先级 | Recovery > Undo（恢复可取消进行中的 Undo）；preempt Undo 可让 Recovery 在安全点退出并记 `superseded_by_undo` |

## 二、通道 A（测试）

| 套件 | 命令 | 结果 | 文件 |
|---|---|---|---|
| 新增锁回归 | `pytest tests/test_cui_ursl_lock.py -q` | **15 passed** | `f38_lock_new.txt` |
| F38 全量 | `pytest modules/模块14_崔判官系统/tests -q` | **264 passed / 113 subtests** | `f38_full_regression.txt` |
| 模块3 全量 | `pytest modules/模块3_控制面闸门 -q` | **499 passed / 16 skipped** | `m3_full_regression.txt` |
| 合并回归 | `pytest modules/模块3_控制面闸门 modules/模块14_崔判官系统/tests -q` | **763 passed / 16 skipped / 113 subtests** | `combined_regression.txt` |

不回归：F38 原 249 → 264（+15）；模块3 499 不变；合并 748 → 763。

新增 15 用例覆盖：lease/后来者只读/同进程第二实例/陈旧接管/活持有者不接管/外来释放无效；op 帧配对与崩溃恢复；双线程互斥；后来者 undo 前阻断（无副作用）；恢复中 undo 阻断（无副作用）；preempt 等安全点；preempt 停 Recovery；Recovery 抢占 in-flight Undo；取消 fence 路径边界；双进程同 data-dir 串行。

## 三、通道 B（机械活测探针）

| 探针 | 结果 | 文件 |
|---|---|---|
| 进程内 barrier + 120 轮 | `max_concurrent_mutation=1`；`journal_replay_failures=0`；`duplicate_checkpoint_seq=0`；120/120 双向 applied | `inprocess.json` |
| 跨进程 2 进程 × 3 轮 | 3/3：一写者 + 一 `BlockedOutcome(write_locked)`；journal seq 严格 +1；新进程 attach 成功；checkpoint seq 唯一；锁释放 | `xproc.json` |
| 红先证 5 案 | RED 均按设计 `AssertionError`；GREEN 均通过 | `red_first.json` |
| 器械自检 | 进程/线程数、重叠计数、overlap 持锁者、journal/checkpoint 序列、锁释放、fresh attach | `self_check.json` + 各 JSON 内 `self_check` |

### 3.1 跨进程实证要点

- 两子进程 pid 不同；一个 `read_only=false` 执行成功，另一个 `read_only=true` 返回 `write_locked`。
- 失败方证据中可见 holder：`holder_pid / holder_instance / op.kind`（证明其在写者持锁期间尝试写入）。
- 结束后 `lock.json` 已释放；fresh attach `state=ready`；journal `seq=1..N` 无 gap。

### 3.2 进程内实证要点

- barrier 放在 `issue_capability`（两操作第一处共享变更）：互斥存在时后到线程无法进入，barrier 破裂。
- 计数器记录 `max_concurrent_mutation=1`；120 轮中无 journal replay 失败、无重复 checkpoint seq。
- 与排查轮（无锁）的 `mutual_exclusion_present=false`、跨进程 `CUI-E-302` 形成前后对照。

## 四、红先证（RED = 反事实 AssertionError；GREEN = 正向通过）

| # | 判据 | RED | GREEN |
|---|---|---|---|
| 1 | 后来者不获锁 | 断言 `acquired` → AssertionError | `not acquired ∧ read_only` |
| 2 | 恢复中 Undo 阻断 | 断言未 blocked → AssertionError | `blocked(recovery_in_progress)` |
| 3 | preempt 等安全点 | 断言未 preempted → AssertionError | `preempted ∧ ¬recovery_in_progress` |
| 4 | 线程并发 journal 严格序 | 断言存在重复 seq → AssertionError | `seq=1..N` 无重复 |
| 5 | 取消 fence 可见 | 断言不可见 → AssertionError | `cancel_requested=true` |

## 五、实现要点

- 锁实现位置：`cui/lock.py`。`cui/core/lock.py` 仅 re-export（`cui.tools.check_imports` 的 `core_io` 边界保持 0）。
- 同一进程内第二 runtime 实例也降级只读（各实例自带 journal head，不能共享 append 位置）。
- `WorkspaceRuntime.attach` 重放 op 帧：`started − finished − recovered` = abandoned，写者补 `op.recovered`。
- `ingest` 受写锁串行但不落 op 帧：事件级追加不膨胀 recovery 账本；复合写操作才记 op 生命周期。
- 抢占取消检查固定安全点：`RollbackExecutor` 每条路径前；`_execute_plan` 发布 marker 前；原子写 + verify 内部不中断。
- `BlockedReason` 与 `contract/blocked_outcome.schema.json` 枚举新增 `write_locked`（F38 默认阻塞/后来者只读的唯一原因值）。
- 取消结果：`status=partial`、`coverage=partial`、`cancelled=true`、`cancel_reason=superseded_by_undo|superseded_by_recovery`；无已应用路径时不发布新 marker。

## 六、残余 / 未闭合

1. 本批实现 + 证据 = **执行态完成**；URSL/F38 整体 = **未闭合**（待独立 GN-004 / 上级复核）。
2. 跨进程 preempt 的“请求取消”已落 `preempt.json` 并写者侧可读；**只读 joiner 无法在本进程内完成抢占后写入**（需写者释放后重开/重试）；本批只验证同进程 preempt + 跨进程串行。
3. `op.started/op.finished` 未覆盖 event 级 `ingest`（见 §五），只覆盖恢复相关复合写操作。
4. 真实 CUI 传输 / 宿主（V-URSL-3）仍未接；本批在库层与控制面组合根验证。
5. 锁是 per-data-dir（= per-worktree realpath 默认目录）；不同 workspace 天然隔离，未做跨机/集群 lease。

## 七、复算

见 `commands.txt`。
