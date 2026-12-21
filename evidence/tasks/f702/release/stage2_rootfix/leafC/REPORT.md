# F702 D2 · submission 账本跨进程写锁 — 叶 C 报告

- 任务：F702 S2 root-fix · leaf C（D2 submission 账本跨进程写锁 / 单写者化）
- 边界遵守：只改 `modules/模块3_控制面闸门/submission_store.py` + 新增 `modules/模块3_控制面闸门/test_submission_store_f702_lock.py`；未改 `_TRANSITIONS` 与任何 public 方法签名/语义；未动其它模块、`public/`、`.eureka/`、`.trae/rules/`；未碰共享账本 `data/submission_events.jsonl`（所有测试用 `tmp_path`/`TemporaryDirectory`）。
- 改前备份：`C:\Users\jopsa\AppData\Local\Temp\opencode\stage2\leafC\submission_store.py.bak`（MD5 `5ED7664597FFB0E56AA3A39C2DA72D12`，已核对为改前原文）。
- 未起 dev 栈 / 未触碰共享核 / 桥 / live 实例；未打印或落盘任何密钥。
- 显式召回：`G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）+ `mdlt-machinery`（本 leaf 为单一闭合单元，元纪律自查，无再委派）。

## 一、改动文件与位置

### `modules/模块3_控制面闸门/submission_store.py`

| 位置 | 改动（一句话） |
|---|---|
| `:10` | `import contextlib`（上下文管理器装饰器）。 |
| `:20-23` | 平台锁库条件导入：`os.name=="nt"` → `msvcrt`；否则 `fcntl`。 |
| `:458-487` `_interprocess_write_lock()`（新增） | 基于 `<events_path>.lock` 的跨进程独占写锁；win32 先保证锁文件 ≥1 字节（`os.write(b"\0")`+fsync）后 `msvcrt.locking(fd, LK_LOCK, 1)`，POSIX `fcntl.flock(LOCK_EX)`；内层 `finally` 解锁、外层 `finally` `os.close(fd)`；异常一律向上抛（不静默）。 |
| `:489-533` `_durable_tail(submission_id)`（新增） | 顺序读 JSONL，收集该 submission 的合法行（跳过坏 JSON / 缺字段 / 非 dict）；按 tolerant 口径折叠出 `(version, status, events)`：未知类型仅吸收 seq、终态后事件丢弃、非法前态吸收 seq、合法迁移推进 status；无文件 → `(0, None, [])`。 |
| `:535-540` `_accepted_content_hash(events)`（新增） | 取首个 `accepted` 事件的 `content_hash`（幂等比较用）。 |
| `:542-546` `_realign_projection(submission_id, events)`（新增） | `pop` 该 submission 后按事件顺序 `_apply_event(..., tolerant=True)` 重建；只动这一个 key，失败不波及其它 submission。 |
| `:548-587` `_append(...)`（重写） | 外层仍由调用方持 `self._lock`；进入 `_interprocess_write_lock()` 后先 `_durable_tail`：① `accepted` 且已有 accepted → 同哈希 no-op（对齐投影后返回）/ 异哈希抛「同一 submission_id 的内容摘要不一致」；② 任何事件若 `durable_status == 目标状态` → no-op；③ 迁移校验用 `durable_status`；④ `version = durable_version`，`expected_version` 不符抛既有「事务版本冲突」；⑤ 构造 `sequence=version+1` 事件 append + flush + fsync；⑥ 锁内按 `durable_events + [new_event]` 对齐本地投影；⑦ 仅实际写入才 `self._changed.notify_all()`。 |

### `modules/模块3_控制面闸门/test_submission_store_f702_lock.py`（新增，5 例）

| 位置 | 用例 |
|---|---|
| `:140` `test_01_noop_lock_reproduces_duplicate_sequence` | 例1 RED（反事实）：`_interprocess_write_lock` 置 no-op，8 个独立 store 并发 `dispatch_started` 同一 submission；断言出现重复 `sequence`（3 次尝试内未复现则如实 `skipTest`）。 |
| `:166` `test_02_real_lock_keeps_sequence_contiguous_and_unique` | 例2 GREEN：同负载真锁下 3 个阶段（dispatch / execution_started / report_execution）各并发 8 路，断言 `sequence` 严格 `1..6` 连续唯一、终态 `execution_succeeded`、`repairs==0`。 |
| `:198` `test_04_idempotent_concurrent_submit` | 例4 幂等：6 store 并发同 `content_hash` → 只落 1 条 accepted；不同 hash → 抛 `SubmissionStoreError` 且不新增行。 |
| `:354` `test_03_cross_process_real_lock_no_dup_no_gap` | 例3 GREEN：父进程起 2 个 python 子进程（`Popen` + `ready`/marker 握手，`CREATE_NO_WINDOW`，`communicate(timeout=120)`），各 5 次推进同一账本；断言 `1..6` 连续唯一、终态 `execution_succeeded`。 |
| `:365` `test_03b_cross_process_noop_lock_reports_honestly` | 例3 RED（跨进程）：3 子进程 no-op 锁臂尝试复现 dup；未复现如实 `skip`，不复伪造。 |

- 并发规模：进程内 8 store × 8 线程（`threading.Barrier` 同步，`join` 带 60s 超时）；跨进程 2–3 子进程 × 5 次，子进程 `communicate` 带 120s 超时、`pytest` 整体 < 5min。
- 子进程在自身脚本内 `sys.path` 注入模块目录并 monkeypatch（no-op 臂仅存在于测试脚本，生产代码无任何测试开关）。

## 二、红先证

### RED-A（实现前，旧 `submission_store.py` 原文，GREEN 臂断言）

临时回退改前原文（备份）后跑例2（真锁臂，不依赖 no-op patch）：

```
$env:PYTHONUTF8=1; python -m pytest "modules/模块3_控制面闸门/test_submission_store_f702_lock.py::InProcessLockTestCase::test_02_real_lock_keeps_sequence_contiguous_and_unique" -q
F                                                                        [100%]
>       self.assertEqual(_ledger_sequences(self.events_path, self.sid), [1, 2, 3, 4])
E       AssertionError: Lists differ: [1, 2, 3, 4, 4, 4, 4, 4] != [1, 2, 3, 4]
E       First list contains 4 additional elements.
1 failed in 0.32s
```

→ **旧逻辑真复现 dup**：8 路并发 dispatch 产生 4 条重复 `seq=4`。

### RED-B（实现后，no-op 锁臂，例1）

```
[RED] attempt=0 sequences=[1, 2, 3, 4, 4, 4, 4, 4] duplicates=4 results=[]
```

→ 无跨进程锁时 `_durable_tail` 的 read-modify-write 竞态仍必现重复 sequence；证明「锁」是防 dup 的必要件。

### RED-C（实现后，跨进程 no-op 臂，例3b）

```
[RED xproc] sequences=[1, 2, 3, 4, 4, 4, 5, 5, 6] duplicates=3 results=[{'written': 3, 'skipped': 2, 'errors': 0}, {'written': 3, 'skipped': 2, 'errors': 0}, {'written': 3, 'skipped': 2, 'errors': 0}]
```

→ **跨进程真实复现 dup**（3 条重复），非仅进程内。

## 三、GREEN

```
$env:PYTHONUTF8=1; python -m pytest "modules/模块3_控制面闸门/test_submission_store_f702_lock.py" -q -s -p no:cacheprovider
[RED] attempt=0 sequences=[1, 2, 3, 4, 4, 4, 4, 4] duplicates=4 results=[]
...[GREEN xproc] results=[{'written': 0, 'skipped': 4, 'errors': 1}, {'written': 3, 'skipped': 2, 'errors': 0}]
.[RED xproc] sequences=[1, 2, 3, 4, 4, 4, 5, 5, 6] duplicates=3 results=[...]
.
5 passed in 27.79s
```

- 例2 真锁臂：dispatch 后 `[1,2,3,4]`，execution_started 后 `[1,2,3,4,5]`，report_execution 后 `[1,2,3,4,5,6]`；终态 `execution_succeeded`；`load_report["repairs"]==0`。
- 例3 GREEN：最终 `sequence == [1..6]` 唯一连续、终态 `execution_succeeded`。诚实注记：其中一子进程报告 `errors=1`（`非法状态迁移`）——该子进程持有早于同伴的本地快照，等它拿到锁时同伴已把账本推进过 `decision_approved`（快速推进），`durable_status` 已不在 `dispatch_started` 的合法前态集合，故按既有语义抛错并为下一轮重载；账本仍保持 `1..6` 连续唯一。此为并发陈旧快照的预期行为，不是 dup/gap。
- 例1/3b RED 臂在实现后仍分别复现 4 / 3 条 dup；二者均为「锁之必要性」的反事实断言，不是实现失败。

## 四、回归

```
# 任务指定入口（既有 6 例 + 新增 5 例）
$env:PYTHONUTF8=1; python -m pytest modules/模块3_控制面闸门/test_submission_store.py modules/模块3_控制面闸门/test_submission_store_f702_lock.py -q
...........                                                              [100%]
11 passed in 26.89s

# 既有账本鲁棒性（4 情形 + 坏 JSON + 幂等 + 真账本只读副本 + fail-soft）
$env:PYTHONUTF8=1; python -m pytest modules/模块3_控制面闸门/test_submission_store.py modules/模块3_控制面闸门/test_submission_store_robustness.py -q
...............                                                          [100%]
15 passed in 0.72s

# 下游消费者（E22 advisory / U0 governance submission / U0 p4 进程态）
$env:PYTHONUTF8=1; python -m pytest modules/模块3_控制面闸门/test_e22_advisory_routing.py modules/模块0_核适配层/test_u0_governance_submission.py modules/模块0_核适配层/test_u0_p4_process_state.py -q
80 passed, 1 skipped in 4.20s

# S3a e2e submission / U0 subagent spawn budget / U5
$env:PYTHONUTF8=1; python -m pytest modules/模块3_控制面闸门/test_s3a_e2e_submission.py modules/模块0_核适配层/test_u0_subagent_spawn_budget.py modules/模块5_独立评测调度/test_u5.py -q
44 passed in 1.48s
```

`test_submission_store_robustness.py` 中真账本交叉校验仅**只读**加载 `data/submission_events.jsonl`（既有测试行为），未写入共享账本。

## 五、并发规模与是否真复现 dup（诚实）

| 臂 | 规模 | 结果 |
|---|---|---|
| 旧代码（例2 断言） | 8 线程 × 1 次 dispatch | **真复现 dup**：`[1,2,3,4,4,4,4,4]` |
| 新代码 no-op 锁（例1） | 8 store/线程 × 1 次 dispatch | **真复现 dup**：4 条重复（3 次尝试内第 1 次即现） |
| 新代码 no-op 锁（例3b） | 3 子进程 × 5 次 | **真复现 dup**：`duplicates=3`（`[1,2,3,4,4,4,5,5,6]`） |
| 新代码真锁（例2） | 8 store/线程 × 3 阶段 | 无 dup / 无 gap，`1..6` 连续唯一 |
| 新代码真锁（例3） | 2 子进程 × 5 次 | 无 dup / 无 gap，`1..6` 连续唯一 |

## 六、残留 / 边界事实

1. **Windows 锁超时**：`msvcrt.LK_LOCK` 为「重试约 10 次 × 1s 后抛 `OSError`」语义；若持锁方卡死 > ~10s，等待方会 fail-closed 抛错（不静默挂死、不产生 dup）。未为本超时专门造长卡死用例（会触及 5min 纪律与资源护栏）。
2. **锁文件副产品**：首次 `_append` 会在账本旁生成 `<events_path>.lock`（≥1 字节）。这是跨进程锁的载体，属预期；不在共享账本本体之内。
3. **`_load` 读路径不加锁**：读取方仍可能在另一进程 `open(...,"a")` 单行写入的瞬间读到半行；既有 tolerant 加载会按坏行跳过并留修复日志（本变更未改变该行为，也未扩围）。
4. **锁为 advisory**：绕过 store 直接向 JSONL 追加的写者不受保护。
5. **`_durable_tail` 为 O(整本账本) 扫描/每次 append**：按任务规格顺序读全文收集该 submission 行；提交为低频操作，暂未做 offset 增量优化。
6. **幂等语义微变（规格要求）**：非 accepted 事件在 `durable_status == 目标状态` 时由「旧逻辑可能抛非法迁移」变为 no-op（例如重复 `decide`/`dispatch_started`）；既有 6 例 + 下游 80 例回归未见依赖旧抛错语义的用例。
7. 未触碰 `_TRANSITIONS`；未改任何 public 方法签名。

## 七、结论（叶内，非越级闭合）

- D2 目标闭环：`_append` 现为「跨进程锁 → 磁盘真实尾部复核 → 幂等/迁移/版本校验 → append+fsync → 本地投影对齐」，并发（进程内 + 跨进程）不再产生 dup/gap。
- 红先证成立（旧代码与 no-op 锁臂均真实复现 dup，跨进程亦复现）；真锁全绿。
- 回归：任务指定 11 例全绿；鲁棒性 15 例、下游 80 例（1 skip）、S3a/U0 budget/U5 44 例均绿。
- 待上级/人类裁决：Windows `LK_LOCK` 超时口径与锁文件副产品是否需另行登记（本报告已如实列残留）。
