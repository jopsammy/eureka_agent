# URSL Recovery × Undo 竞态排查 · 证据摘要（2026-11-04）

> 任务：排查正常运转下 Recovery 与 Undo 同时发生是否存在「合理的极端反例」。
> 性质：只读代码 + 临时目录探针 + 文档；未改产品代码 / public / cherry / current-note；未起 dev；未碰共享核 4096 / 桥 8770；未 git。
> 结论：**未举出「必须真并发」的合理反例** → 采用默认阻塞 + `cui.undo --priority=preempt`；但当前实现**没有任何互斥**（进程内/跨进程），必须先补「per-worktree 单写者锁 + recovery_in_progress 状态」再暴露入口。

## 1. 环境

| 项 | 值 |
|---|---|
| Python | 3.13.5（`D:\miniconda3\python.exe`） |
| 被测代码 | `modules/模块14_崔判官系统/cui/**`（统一底座，P1 现状） |
| 语义层 | `modules/模块3_控制面闸门/undo_semantics/**`（纯编译器，无 IO） |
| 探针目录 | `C:\Users\jopsa\AppData\Local\Temp\opencode\ursl_race_20261104\` |
| 证据目录 | `test_reports/ursl/race_20261104/` |
| 子进程 | `creationflags=0x08000000`（无窗）；全部临时目录；未触仓库 |

## 2. 探针与命令

```powershell
cd C:\Users\jopsa\AppData\Local\Temp\opencode\ursl_race_20261104
python probe_inprocess.py --iterations 120 --out inprocess.json
python probe_xproc.py > xproc_stdout.txt 2>&1
python red_first.py
```

- `probe_inprocess.py`：内存后端 + 假 FS；`threading.Barrier` 放在 `WorkspaceRuntime.issue_capability`（两个操作的第一处共享变更）之前。
  - 若存在互斥，后到线程根本到不了 barrier ⇒ 先到者等待 ⇒ `BrokenBarrierError`。
  - 实测 barrier 通过、两线程均到达 ⇒ **无互斥**。
- `probe_xproc.py` + `probe_xproc_child.py`：两个独立 Python 进程，同一临时 workspace + 同一 data-dir（模拟 CLI+sidecar / 两个同工作区实例），gate 文件同时放行；一个 `undo`、一个 `restore`。
- `red_first.py`：对三条判据做 RED（反事实断言期望 `AssertionError`）+ GREEN；并做器械自检。

## 3. 结果

### 3.1 进程内（120 次并发 undo × restore）

| 指标 | 结果 |
|---|---|
| 到达首个共享变更的线程数 | **2**（barrier 通过，无 `BrokenBarrierError`） |
| `mutual_exclusion_present` | **false** |
| undo 成功 / restore 成功 | 120 / 120 |
| undo `verdict` | **partial ×120** |
| restore `coverage` | **complete ×120** |
| 最终文件 | `old-a` ×120（per-path pre-image guard 生效，未双写） |
| journal 重放失败 | 0（同进程 MemoryStorage 未触发 seq 竞态） |
| checkpoint seq 重复 | 0（`restore` 当前不发布 checkpoint；只有 `undo` 发布一次） |

**含义**：同一路径被两个操作都「成功」处理；一个 applied、另一个 `skipped(already_rolled_back)`。`restore` 对全 skipped 特判为 `complete`，`undo` 不特判 ⇒ **同一结果得到两个互相矛盾的收据**（`complete` vs `partial`）。内容安全（pre-image guard），**账本/收据不安全**。

### 3.2 跨进程（3/3 次并发 undo × restore，同一 data-dir）

| 指标 | 结果 |
|---|---|
| 子进程 rc | 0 / 0（两边都认为成功） |
| 最终文件 | `old-a`（3/3） |
| journal 原始帧数 | 6 / 6 / 6 |
| journal seq | `1,2,3,3,4,4`（**seq 3 与 seq 4 各重复两次，prev_hash 分叉**） |
| 二次打开 `Journal.recover()` | **失败 `CUI-E-302: journal seq gap`**（3/3） |
| 新进程 `create_runtime(attach=True)` | **失败 `CUI-E-302`**（3/3） |
| checkpoint registry 重复 seq | 否（当前只有 undo 发布；两个 undo/Recovery 发布时会重复） |

**含义**：两个写者各自从同一 `_next_seq/_last_hash` 起算，写出重复 seq 的两条链 → **journal 被写坏，下一次启动直接失败**。这是比「收据错乱」更严重的写冲突。默认 data-dir 按 workspace realpath 分目录（`api._default_data_dir`），但多开/CLI+sidecar 共用同一 workspace 时会命中同一目录；且统一底座 `create_runtime` **未接 `track_a/lock.py`**。

### 3.3 红先证 + 器械自检（`red_first.json`）

| 判据 | RED（期望 AssertionError） | GREEN |
|---|---|---|
| J1 undo/restore 无互斥 | 成立 | 通过（2 线程到达，mutex=false） |
| J2 并发 undo=partial / restore=complete | 成立 | 通过（120/120） |
| J3 跨进程并发写坏 journal | 成立 | 通过（3/3 `CUI-E-302`） |

器械自检：`threads_reaching_mutation=2`；`inprocess_runs=120`；`xproc_runs=3`；`raw_frame_counts=[6,6,6]`；`duplicate_seq=[true,true,true]`；`verdict=PASS`。

## 4. 边界与不可判定

1. **产品入口当前不可达**：`ControlServer.undo/restore` 只在 `tests/` 中被 `create_control` 调用；无 HTTP/IPC/CLI 暴露（V-URSL-3 未裁）。因此「产品路径上的 R×U 同时发生」= **当前不可判定**；本报告证明的是**库层并发不安全**。
2. **Recovery 尚未实现**：`cui.recovery` 命令、`compile_recovery()`、`RecoveryProfile` 均不存在；最接近的 `restore` 只允许 `target.root == head.root`，不能回到更早的 last-safe ancestor（否则 `status=failed, coverage=undecidable`）。
3. **`recovery_in_progress` 不存在**：`BlockedReason` 枚举无该值；`ControlServer.undo` 无任何 in-flight 检查。
4. **同进程未观察到 journal 损坏**：CPython GIL + MemoryStorage 使 120 次未触发；这不等于线程安全（barrier 已证明无互斥；窗口存在）。

## 5. 文件

| 文件 | 内容 |
|---|---|
| `inprocess.json` | 进程内 barrier 证明 + 120 次竞态统计 |
| `xproc.json` | 3 次跨进程竞态（含 journal/checkpoint/fresh-attach 检查与子进程输出） |
| `red_first.json` | 三条判据 RED/GREEN + 器械自检 + 原始帧扫描 |
| `probe_inprocess.py` / `probe_xproc.py` / `probe_xproc_child.py` / `red_first.py` | 可复跑探针源码 |

> 本证据目录为 append-only；不得覆盖历史。
