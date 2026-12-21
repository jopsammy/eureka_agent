# LEAF1 — WP-07 运行时强制单写者锁（实现叶报告）

> 角色：GL-C / WP-07 锁实现叶（Leaf-1）。范围仅两处运行期写面 + 本目录冒烟脚本；**不做独立核验、不写收口结论、不改其它文件**。
> 下游独立核对：本报告的可复用结论（锁行为 / 回归结论）应由独立方复核，本叶自审不算独立验证。

---

## 0. 必读输入的可得性（先声明）

任务要求必读的以下文件在**当前工作区不存在**（已用 glob/Test-Path 核实，`landing/` 目录本身原本不存在）：

- `landing/GL_C/WP07/GL_C_WP07_LOCK_ADDENDUM.md` —— **缺失**
- `.trae/documents/20261115_模块14_WP07_单写者锁.md` —— **缺失**
- `gn004/WP07/GN004_WP07_REVIEW.md`（O-1/O-2/O-4/O-6/O-7）—— **缺失**

因此本次实现**严格按任务正文的自包含规格**执行；第 7 节的 O 项处置建议是**基于任务正文的 C-AD-15 口径**给出的推断性建议，**非**对原始 GN-004 条文的逐条对账（见残留 R-1）。

---

## 1. 改动清单（file:line）

| 文件 | 位置 | 改动 |
|---|---|---|
| `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py` | `storage.py:124` | 新增内部辅助 `_WriterFileLock`（跨平台非阻塞 OS 文件锁） |
| 同上 | `storage.py:236` | `SqliteStorage.__init__` 增加 `self._writer_lock: Optional[_WriterFileLock] = None` |
| 同上 | `storage.py:277` | 新增 `_acquire_writer_lock()`：失败 → `CuiError("CUI-E-206", "another writer holds the storage writer lock", ...)` |
| 同上 | `storage.py:290` | 新增 `_release_writer_lock()`（幂等） |
| 同上 | `storage.py:296` | `open()`：`read_only=False` 时在连接前取 `<db_path>.writer.lock` 排他锁；后续 open 步骤失败经 `except BaseException` 释放已取锁；`read_only=True` **不取锁** |
| 同上 | `storage.py:373` | `close()`：无条件调用 `_release_writer_lock()`（即使连接为空也释放，幂等） |
| `modules/模块0_核适配层/u0_anchor_index.py` | `u0_anchor_index.py:125` | 新增**自包含**内部辅助 `_WriterFileLock`（**不跨模块 import**，最小复制） |
| 同上 | `u0_anchor_index.py:940` | `ShardedIndex.__init__`：`data_dir.mkdir` 后、`_router`/`_open_shard` **之前**取 `<data_dir>/.writer.lock` 排他锁；初始化失败经 `except BaseException` 释放 |
| 同上 | `u0_anchor_index.py:975` | 新增 `_acquire_writer_lock()`：失败 → `_reject(IDX_E_BUSY, "another writer holds the index writer lock")` |
| 同上 | `u0_anchor_index.py:984` | 新增 `_release_writer_lock()`（幂等） |
| 同上 | `u0_anchor_index.py:1152` | `ShardedIndex.close()`：释放锁（幂等） |

**未改动**：WAL / `synchronous=NORMAL` / `wal_autocheckpoint` / durable 批处理 / `BEGIN IMMEDIATE`；`MemoryIndex` 不取锁；未触碰 `cui/compat.py`、`runtime/tree/nodes/cbor`、`public/**`、`tests/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根 `AGENTS.md`、`current-note.md`。

---

## 2. 锁辅助实现（要点）

```python
open(path, "a+b") -> seek(0)
  Windows: msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
  POSIX  : fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
```

- **非阻塞**：失败即抛 `OSError`（Windows `Permission denied`；POSIX `BlockingIOError`），调用方转译成显式 busy 码。
- **保留 fh**：锁句柄在 `open` 生命周期内常驻；`release()` 先 `LOCK_UN`/`LK_UNLCK` 再关闭句柄（幂等）。
- **崩溃自动释放**：锁是 OS 级字节区间锁，进程死亡/被杀时由内核自动释放，无需 stale-PID 接管逻辑。
- **锁文件保留**：`<db>.writer.lock` / `<data_dir>/.writer.lock` 文件本身不删除（删除会与并发打开者竞态）；互斥只由字节锁承载。
- 未依赖既有 `cui/lock.py::WriteLock`：后者是 worktree 级 lease + stale takeover（超时接管），**不能保证崩溃即时释放**，与本题「OS 崩溃自动释放 + 非阻塞」要求不同。

---

## 3. 红先证（判据非恒真）

冒烟脚本 `LEAF1_LOCK_SMOKE.py` 含三组 RED/GREEN：

| 判据 | RED（无锁对照，证明会成功） | GREEN（有锁，证明会拒绝） |
|---|---|---|
| storage 第二写者 | `red_first_storage_direct_sqlite`：两条裸 `sqlite3.connect`，第二连接**成功写入** | `storage_single_writer`：第二 `SqliteStorage.open` → **CUI-E-206** |
| storage 真实构造路径（legacy） | `red_first_storage_legacy`：`CUI_DURABLE_MODE=legacy` + monkeypatch 关锁，两个 `SqliteStorage` **均 open 成功** | 同一 legacy 路径开锁 → 第二 `open` → **CUI-E-206** |
| index 第二写者 | `red_first_index`：monkeypatch `_WriterFileLock` 为空实现，两个 `ShardedIndex` **均构造成功** | 恢复真锁 → 第二 `ShardedIndex` → **IDX-E-BUSY** |

> 说明：durable 模式下 `open` 会 `BEGIN IMMEDIATE`（长事务持有 SQLite 写锁），第二写者即使无文件锁也会在 `_begin` 被 busy 卡住；故 storage 的真实代码路径红证选 **legacy 模式**（该模式不持有长事务），才能真正演示「无文件锁时第二写者成功」，避免把 SQLite 事务锁误当成本叶的区分力来源。

RED 侧均为「第二写者实际发生」的正向断言（非空/非恒假），GREEN 侧为期望码断言；两者同时成立 ⇒ 判据有区分力。

---

## 4. 冒烟（4 项要求 → 7 个用例，全部 PASS）

命令：
```
python landing/GL_C/WP07/impl/lock/LEAF1_LOCK_SMOKE.py
```
结果：`RESULT: 7/7 PASS (0 FAIL)`（各 case 代码级时间墙 `CASE_WALL_S=120s`；temp 目录 `finally` 清理；跨进程子进程 `CREATE_NO_WINDOW` + 硬轮询截止）。

| 要求 | 用例 | 证据 |
|---|---|---|
| ① storage 单写者 | `storage_single_writer` | w1 open → w2 open = **CUI-E-206**；w1 close 后 w2 open 成功；**w1 持锁时 `read_only=True` 仍可 open**；`append_journal` seq=1 |
| ② index 单写者 | `index_single_writer` | `ShardedIndex` 持锁 → 第二个 = **IDX-E-BUSY**；第一个 close 后第二个成功；**`MemoryIndex` 不受影响** |
| ③ 红先证 | `red_first_storage_direct_sqlite` / `red_first_storage_legacy` / `red_first_index` | 见第 3 节，RED 成功 / GREEN 拒绝 |
| ④ 单写者正常读写 | `normal_io_single_writer`（+ ①② 内） | storage `append_journal`+`fsync_journal`+`replay_journal`+`put_blob` OK；index `upsert` + `apply_changes`（insert + delete）OK |
| 额外（崩溃释放） | `cross_process_crash_release` | 子进程持锁 → 父 `open` = CUI-E-206；`terminate()`（不清释放）后 OS 自动释放 → 父 reopen OK |

只读不锁证据：`storage_single_writer` 在 w1 持排他锁期间 `ro.open(tmp, read_only=True)` 成功且 `ro.read_only is True`，随后 `ro.close()` 不影响 w2 的 CUI-E-206 判定。

---

## 5. 回归结果

| 命令 | 结果 |
|---|---|
| `cd modules/模块14_崔判官系统; python tests/test_cui_storage_native.py` | **Ran 32 tests … OK** |
| `python test_wp2_*.py`（4 文件） | 全 OK（`test_wp2_evidence` 内含 `totals … all_pass=True`） |
| `python test_wp3_*.py`（7 文件） | 全 OK（各 `Ran N tests … OK`） |

说明：`test_wp2_*` / `test_wp3_*` 走的是 `track_a` 子系统，不经 `SqliteStorage` / `ShardedIndex`，故对本次锁改动无耦合；`test_cui_storage_native.py` 覆盖 `SqliteStorage` 的 `open/close/read_only/corrupt` 路径，全部通过（含 `storage.open(root, read_only=True)` 与 corrupt DB → `CUI-E-207`）。

---

## 6. 「预期行为（强制单写者）」失败用例清单

**无。** 本次回归中没有任何既有用例同时打开两个写者而失败。若未来出现，应记为「预期行为（强制单写者）」并列出 file/用例，**不改测试**（`tests/**` 非本叶写面）。（检索确认：`SqliteStorage()` 仅出现在 `tests/test_cui_storage_native.py`；`ShardedIndex(` 在生产/测试代码中仅 `u0_anchor_index.py` 自身使用。）

---

## 7. O 项处置建议（基于 C-AD-15 口径；原创 GN-004 原文缺失）

> 前置声明：`gn004/WP07/GN004_WP07_REVIEW.md` 缺失，下列 O 项映射为**推断**，供上游/独立核验对齐，**不作为已对账的结论**。

- **O-1（第二写者语义）**：已由 `open` 期非阻塞 OS 锁解决 —— storage 显式 `CUI-E-206`、index 显式 `IDX-E-BUSY`，**不静默、不交替写**。
- **O-2（并发写者互斥/静默交错）**：writable `open` 期间持续持锁；`close` 释放；进程崩溃由 OS 自动释放。`read_only` 不取锁，读不被写者阻塞。
- **O-6（只读不受影响）**：已实证 `read_only=True` 在 writable 持锁时仍可 open（第 4 节）。
- **O-7（可观测/显式拒绝计数，C-AD-15 口径）**：本叶**未改动** `ShardedIndex.apply_changes` 既有 C-AD-15 计数键（`accepted/applied/explicitly_rejected/idempotent_duplicates`）；锁 busy 以**显式错误码**暴露（而非伪造计数）。若 O-7 还要求把「锁 busy」纳入某计数口径，属 WP-07 其它叶/上层范围，本叶不动计数契约，仅登记为待对齐项。

---

## 8. 残留（Residual）

- **R-1**：任务必读的三份文档（addendum / 变更档 / GN-004 审查）在工作区缺失；实现依据为任务正文自包含规格。建议上游补齐原文后，对第 7 节 O 项做一次逐条对账。
- **R-2**：按指令**未跑** 1e6 / dev / live，未 `pip`，未弹窗；全量测试套件未跑，仅跑指定回归。
- **R-3**：锁语义基于本机 NTFS + msvcrt 实证；网络共享盘（SMB/NFS）上的字节锁语义未测，属平台边界。
- **R-4**：`_WriterFileLock` 在 storage.py 与 u0_anchor_index.py **各存一份最小实现**（任务要求「不得跨模块 import」），存在双份维护成本；若后续抽出公共锁工具，需走对应变更流程并保持两处语义一致。
- **R-5**：durable 模式下 `BEGIN IMMEDIATE` 已提供写事务互斥；本叶文件锁的增量价值是**即时不等待**、**legacy 模式单写者**、以及 **`ShardedIndex` 打开期单写者**（后者原仅靠 per-txn `BEGIN IMMEDIATE` 序列化，允许多实例共存）。此为设计事实，供上层在文档中准确表述锁的职责边界。
- **R-6**：`current-note.md` 未更新（叶角色只读、且非写面）；整体闭合结论不在本叶职责内。
- **R-7**：可写面核对 —— **人工编写的改动**仅命中：`storage.py`、`u0_anchor_index.py`、`landing/GL_C/WP07/impl/lock/LEAF1_LOCK_SMOKE.py`、本报告；`landing/` 目录由本叶新建（写面允许 `landing/GL_C/WP07/impl/lock/**`）。**附带产物（非人工改动）**：Python 导入/`py_compile` 生成的 `__pycache__/*.pyc`；以及运行既有 `test_wp2_evidence.py` 时由该测试自身写出的 `modules/模块14_崔判官系统/evidence/wp2_redgreen.json`（既有测试行为，非本叶改代码所致）。

---

## 9. 复算命令

```
python landing/GL_C/WP07/impl/lock/LEAF1_LOCK_SMOKE.py
cd modules/模块14_崔判官系统 && python tests/test_cui_storage_native.py
cd modules/模块14_崔判官系统 && python test_wp2_journal_cas.py   # 其余 wp2/wp3 同法
```
