# L-U1 RESULT — 共享账本跨进程锁（Wave 5）

> 状态：**applied**（U1 内部实现 + 新测试落地；未宣称全局闭合）。
> 依据：`test_reports/longrun_soak/GOVERNANCE_POLICY.md` §1。
> 变更档：`.trae/documents/20261205_模块1_共享账本跨进程锁.md`（先写后改）。

## 1. 改动文件

| 文件 | 改动 |
|---|---|
| `modules/模块1_治理事件日志/u1_governance_ledger.py` | 新增跨进程文件锁（`msvcrt.locking` / `fcntl.flock`）、有界等待、显式超时错误、env 开关；`_append` 将「append + manifest 更新」纳入同一临界区 |
| `modules/模块1_治理事件日志/test_u1_shared_write.py`（新） | 回归：跨进程 0 丢行 / 锁超时显式错误 / 崩溃释放 / 回退开关 / 锁路径 |
| `modules/模块1_治理事件日志/u1_ledger_manifest.py` | **未改**（跨进程互斥在 `_append` 临界区完成；manifest 仍保留 C1 进程内 RLock） |
| `test_reports/longrun_soak/wave5/L-U1/u1_mp_soak.py`（新） | RED/GREEN 多进程 soak 驱动（无窗 subprocess workers） |
| `test_reports/longrun_soak/wave5/L-U1/u1_lock_probes.py`（新） | 锁超时 / 崩溃释放探针 |
| `test_reports/longrun_soak/wave5/L-U1/u1_governance_ledger.py.orig` | 回退备份（证据） |
| `modules/模块1_治理事件日志/u1_governance_ledger.py.orig` | 回退备份（同目录，沿 C1 惯例） |

## 2. RED → GREEN（6 进程 × 150 写，合成临时账本）

| 项 | RED（旧行为，`EUREKA_LEDGER_SHARED_WRITE=0`） | GREEN（默认，`=1` 跨进程锁） |
|---|---|---|
| expected | 900 | 900 |
| distinct_ids / valid_lines | 891 / 891（两次复跑：888、891） | **900 / 900** |
| **lost** | **9**（复跑 12） | **0** |
| invalid_lines | 0 | 0 |
| manifest_consistent | true（但 stderr 出现 WinError 32 / 2 / 5、quarantine） | **true** |
| 不变量 `invariant_ok` | **false（rc=1）** | **true（rc=0）** |

- RED 见 `RED.log`（rs=1，`lost=9`，manifest 侧车 WinError 32/2/5 竞态告警）。
- GREEN 见 `GREEN.log`（rc=0，`lost=0`，manifest committed_bytes == file_size，total_rows == valid_lines）。
- `samples.jsonl`：GREEN 一运行记录，`distinct_worker_pids=6`、`worker_counts=[150×6]`（证明真实多进程写入）。

## 3. 锁超时 / 崩溃释放（`u1_lock_probes.py selfcheck`，见 GREEN.log）

| 场景 | 结果 |
|---|---|
| 他进程持锁，`EUREKA_LEDGER_LOCK_WAIT_S=0.3` | `LedgerLockTimeoutError`（显式），elapsed ≈ 0.309s；**未写入事件**、不静默丢弃 |
| 释放锁后同一账本再 append | 成功（`recovered_after_release=true`） |
| 持锁进程被强制终止后 append | 成功，elapsed ≈ 0.006s（OS 随进程退出释放 advisory 锁，无死锁） |
| 默认锁文件 | `<账本>.lock`（与账本同目录），`EUREKA_LEDGER_LOCK_PATH` 可覆盖 |

## 4. 默认值 / 回退开关

- `EUREKA_LEDGER_SHARED_WRITE`：默认 **1（开）**；`=0` = 逐字节旧行为（无跨进程锁，单写者拓扑）。
- `EUREKA_LEDGER_LOCK_WAIT_S`：默认 **10**（非法/负值退默认）。
- `EUREKA_LEDGER_LOCK_PATH`：默认 `<ledger>.lock`（同目录，**不落 public/**）。
- 回退：运行时 `EUREKA_LEDGER_SHARED_WRITE=0`；文件级还原 `u1_governance_ledger.py.orig`。

## 5. 回归

- `pytest.log`：U1 既有套件（u1 / manifest / manifest_concurrency / read_side / ch1）+ 新 `test_u1_shared_write.py` = **52 passed**（12.92s）。
- 既有语义未变：`append` / `replay` / `replay_fold` / `watermark` 签名与读侧行为零改动。

## 6. 器械自检 / 边界

- **多进程写确实发生**：每个 worker 独立进程（`subprocess.Popen` + `CREATE_NO_WINDOW`），打印自身 pid/计数；GREEN `distinct_worker_pids=6`、各 150。
- **RED 真红 / GREEN 真绿**：同一不变量（`lost==0 && invalid==0 && manifest_consistent`）在 env=0 为 false（rc=1）、env=1 为 true（rc=0）。
- **未触碰共享栈 / 共享 DB**：全部使用 `tempfile` 临时目录；worker 预注入 `模块0_核适配层.u0_http_bridge` 桩，阻断 `touch_unit` 真实跨进程上报；不读写共享核/桥/DB，不重启共享栈，不按名杀。
- **无窗 / 清理**：全部子进程 `creationflags=0x08000000`；运行结束无残留 `u1_mp_soak|u1_lock_probes` 进程；临时目录随后清理。
- **资源**：avail ≈ 11189MB（≥6144）；本进程 RSS 远低于 1GB；单次 soak / 探针均数秒内，远低于 5min。

## 7. 残差（设计级，呈上层）

1. 锁粒度为「每账本一把锁」：共享账本写在高并发下串行（正确性优先，非推荐默认拓扑）。
2. 跨主机共享文件系统上的 advisory 锁语义不在支持范围（本机 Windows/POSIX 本地文件为限）。
3. 推荐拓扑仍是**每实例独立账本单写者**；共享写现为**安全支持**而非推荐默认。
