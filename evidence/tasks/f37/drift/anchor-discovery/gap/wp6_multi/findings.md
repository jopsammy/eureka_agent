# wp6_multi — 多写者 / 跨进程恢复 / 写锁降级 刺探

- 日期：2026-11-13
- 角色：GL-GAP 组 · 叶 L-G6（最小可验收单元；不越级宣称闭合）
- 性质：**只做刺探实验 + 呈裁，不写产品代码**
- 唯一执行入口：`test_reports/_harness/test_entry_adapter.py`（四 case 串行，exit_code=0）
- 结论：**可行 PASS**（A 读多写一 / B 两写者 / C 崩溃恢复 / D 写锁降级 全部实测通过）

## 1. 背景与目标

wp1 已确认 SQLite `files(path PK, anchor_id)` 索引在 1e5/1e6/1e7 的热路径可接受。本 WP 回答：
多进程同时使用该索引时，**读并发、写并发、崩溃恢复、CUI 写锁降级**是否安全，以及哪里必须加约束。
若不可行须明确 `BLOCKED`，不得假装通过。

## 2. 方法（观测面 / 参照通道 / 结构性触发）

合成索引：`gap/_harness/synth.py build_bulk` N=1e5（+6 个 marker 行，共 100006 行），
`PRAGMA journal_mode=WAL / synchronous=NORMAL`。子进程一律 `CREATE_NO_WINDOW`，只按自有 PID 清理。

| 子实验 | 观测面 | 参照/基线 | 结构性触发（禁 sleep 撞概率） |
|---|---|---|---|
| A 读多写一 | R 查询延迟(id/path)、BUSY、命中数；W commit 延迟 | 单写者形态 / 旧值 OLD_DIRTY | W 持续 8000 次独立事务写；R 循环查询直到 `w_done` |
| A 脏读 R1 | R 在窗口内/提交后读到的 marker 值 | 旧值 OLD_DIRTY → 新值 NEW_DIRTY | `ready`(W 已 BEGIN 未 COMMIT) → R 查询 → `reader_done` → W COMMIT → `committed` |
| B1 显式 BUSY | 两写者 acquired/busy；最终 size | size 初值 1000 | 双方等 `go` 后同时 `BEGIN IMMEDIATE`（busy_timeout=0）；赢家持锁等 `release`，父进程见双方报告后放锁 |
| B2 串行增量 | 两写者 ok/busy；最终 size | size 初值 0，期望 +20 | 双方等 `go2` 后各 10 轮 `BEGIN IMMEDIATE`（busy_timeout=2000） |
| B3 naive RMW | 两写者读到的 base、写回值、最终 size | size 初值 0 | 双方等 `go3` 读同一 base → 等双方都读完后各自写回（跨事务读后写） |
| C1 事务中 kill | integrity_check、marker 值、行数 | C1_OLD | W `BEGIN IMMEDIATE`+UPDATE 后写 `ready`；父进程见 `ready` 即 `proc.kill()` |
| C2 提交后 kill | integrity_check、marker 值、行数 | C2_NEW | W `COMMIT` 后写 `committed`；父进程见 `committed` 即 `proc.kill()` |
| D 写锁降级 | 两实例 read_only / held / holder_pid | 先到者持锁 | 两进程同 `data_dir` 各 `create_runtime(enable_write_lock=True)`；后到者等 `holder_ready` |

## 3. 先红 / 器械自检（全部 non-tautological）

`result.json`：`selfcheck_all_passed=true`（25 项）、`redfirst_all_non_tautological=true`（5 项）。
RED = 反事实断言抛 `AssertionError`；GREEN = 正向断言通过。

| 判据 | RED（必须失败） | GREEN（必须通过） | 结果 |
|---|---|---|---|
| R1 不脏读 | during == NEW_DIRTY | during == OLD_DIRTY 且 after == NEW_DIRTY | non-taut |
| R2 无静默丢写 | 两写者都成功且 final == 10 | final == 20 或显式 busy | non-taut |
| R3 崩溃回滚 | kill 后未提交行可见 | 不可见且 integrity_check == ok | non-taut |
| R4 已提交可恢复 | commit 后 kill 行丢失 | 行仍在 == C2_NEW | non-taut |
| R5 写锁降级非静默 | 第二实例 read_only == False | 第二实例 read_only == True | non-taut |

器械自检：`writer_pid_alive_at_start=true`、`reader_queries=7957>0`、
`busy_counter_observed`（surface_present=true，值 0 也观测）、`integrity_check_ran=true`、
`dirty_window_structural=true`（W 确见 reader_done、R 确见 committed）、
`c1_killed_after_begin` / `c2_killed_after_commit` 均 true（结构性 kill，非概率）。

## 4. 关键数字（N=1e5 合成索引，100006 行）

### A. 两进程读多写一（WAL）
- W：8000 次独立事务更新，**commit median 0.0228 ms / p95 0.0508 ms**，BUSY=0。
- R：7957 次查询（循环至 W 完成），id 查询 **median 0.0212 ms / p95 0.0728 ms**；
  path 查询 **median 0.0255 ms / p95 0.0774 ms**；命中 7957/7957，**BUSY=0**。
- 脏读：窗口内读到 `OLD_DIRTY`，提交后读到 `NEW_DIRTY` → **WAL 下读不阻塞写、不脏读**。

### B. 两写者
- B1 结构性争用：`busy_total=1, acquired_total=1, final=1001`（初值 1000 +1）
  → 输家得到**显式 `database is locked`**，未静默写。
- B2 串行增量：两写者各 10 轮全成功（ok=20），`final=20`（初值 0+20）→ **无丢写**。
- B3 naive RMW 对照：两写者 `base1=base2=0`、均报 success、`final=1`
  → **静默丢写**（两个增量只体现一个）。这是「必须用 BEGIN IMMEDIATE/版本校验」的直接证据。

### C. 崩溃恢复
- C1（事务中 kill）：`integrity_check=ok`，marker=`C1_OLD`（未提交已回滚），行数 100006 不变。
- C2（提交后 kill）：`integrity_check=ok`，marker=`C2_NEW`（已提交可读回），行数 100006 不变。
- 注：恢复后 `-wal` 文件被 SQLite checkpoint 消耗（`c1_wal_present_after_crash=0`），属正常恢复路径，非数据丢失。

### D. CUI 写锁降级（跨进程实测）
- 先到者：`read_only=false`、`held=true`。
- 后到者：`read_only=true`、`held=false`、`holder_pid=先到者 pid`（**未偷锁**）。
- 降级可观测证据成立；但降级**原因字符串**未暴露（见 GAP-WP6-03）。

## 5. 缺口（P0/P1/P2）

- **GAP-WP6-01 · P1**：多写者若用 naive read-modify-write（跨事务读后写）会**静默丢写**；
  HTM1 `apply_changes` 为纯 UPDATE，无版本号、无 `BEGIN IMMEDIATE`。
  证据：B3 `base1=base2=0, final=1`；`exp3/adapters/htm1.py:293-352`。
  修复方向：写入统一 `BEGIN IMMEDIATE` + busy_timeout 退避，或乐观版本号 `WHERE version=?` 并校验 rowcount。
  验证：B2 已实测 `final==20`；B1 已实测显式 BUSY。
- **GAP-WP6-02 · P2**：WAL 单写锁使并发写者串行；写者吞吐受 commit 串行化限制。
  证据：`stream_writer_commit_median_ms=0.0228 / p95=0.0508`；CUI 现状 `adapters/sqlite/storage.py:107 synchronous=FULL`。
  修复方向：单写者聚合写队列 / 批事务提交。
- **GAP-WP6-03 · P2**：后加入者降级原因（`lock_held`）未通过 `lock_status()` 暴露——非 holder 的
  `AcquireResult.reason` 丢失，只能从 `held/holder_pid` 间接推断。
  证据：`cui/lock.py:247-271`（仅 acquired 时 `self._result=result`）、`cui/lock.py:386-397`（status 用 `_result`）；
  实测 `second.lock_status.result == null`。
  修复方向：`WriteLock.status()` 缓存最近一次 `AcquireResult`（含非 holder）。

> 探测模式只产异常候选，不产最终裁决；GAP 的优先级与修复方向供中层整合呈裁。

## 6. 外推 / 未闭合

- 本实验 N=1e5 合成行；1e6/1e7 的并发延迟可参照 wp1 热路径（查询与 N 弱相关），未在本 WP 重测。
- 未覆盖：网络文件系统（SMB/NFS）下的 WAL 语义、跨机并发、SQLite 版本差异、真实 CUI 写路径的
  `synchronous=FULL` 与 WAL 组合的写并发退化（本 WP 用 WAL+NORMAL）。
- CUI 写锁仅测「后到者降级」，未测租约过期后的 stale takeover 竞争（lock.py 已实现，需单独用例）。
