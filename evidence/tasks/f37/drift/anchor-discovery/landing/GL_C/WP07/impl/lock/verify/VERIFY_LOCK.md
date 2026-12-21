# VERIFY_LOCK — Leaf-4 独立核验（WP-07 单写者锁 + C-AD-15）

> 角色：GL-C / WP-07+WP-08 的独立核验叶（Leaf-4）。**不采信实现叶/探针叶自述**；本报告的全部判定来自本叶自写的独立 harness（`verify/independent_lock_wm.py`，未复用 `LEAF1_LOCK_SMOKE.py` / `probe_wp07_lock.py` 的断言）与对产品源码的 file:line 核对。
> 本报告**只建议、不收口**；最终闭合由 GL-C / 主线程裁决。
> 日期：2026-11-15（本机时间 2026-11-16 00:2x）。

---

## 0. 上游必读输入的可得性（本叶独立核实）

用 `Test-Path` / `os.walk` 独立核实（非引用他人结论）：

| 必读 | 任务给定路径 | 实际 |
|---|---|---|
| WP-07 addendum | `landing/GL_C/WP07/GL_C_WP07_LOCK_ADDENDUM.md` | **给定路径不存在**；仅存在于 `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/GL_C_WP07_LOCK_ADDENDUM.md`（已读该副本） |
| 变更档 | `.trae/documents/20261115_模块14_WP07_单写者锁.md` | 存在（4484B，`status: 修复中`），已读 |
| GN-004 审查 | `gn004/WP07/GN004_WP07_REVIEW.md` | **全仓不存在**（`landing/**` 与 `test_reports/.../landing/**` 均无）；故 O-1..O-7 **无法对原文逐条对账** → 该面对账 `UNDECIDABLE` |
| 被核验 | `LEAF1_REPORT.md` / `probe/LEAF2_REPORT.md` / `probe/**` | 存在，已读（作为被核验对象，不采信其结论） |
| 产品 | `cui/adapters/sqlite/storage.py`、`u0_anchor_index.py`、`cui/compat.py` | 存在，已逐处 file:line 核对 |

> 这与 Leaf-1/2/3 的“上游缺失”自述一致，但本叶用独立路径核实；**不据此把缺失当成通过**。

---

## 1. 方法与纪律

- 唯一正式入口：`test_reports/_harness/test_entry_adapter.py`（F40）。本叶全部正式执行均经适配器；未直跑探针取证。
- 代码级时间墙：脚本内 `CASE_WALL_S=120`、每等待 `WAIT_WALL_S=30`、每 temp 目录 `finally` 删除；子进程 `CREATE_NO_WINDOW=0x08000000`、无 PIPE。
- 两跑制 + 器械自检：每案 RED（反事实断言必须 `AssertionError`）+ GREEN（正向通过）同时成立；每案断言“观测动作确实发生”（持锁句柄存在 / 锁文件存在 / READY 子 PID 匹配 / 子进程已死 / proxy 返回行数）。
- 本叶**自审不算独立验证**：本报告的判据由独立 harness 产生；harness 自身也做过红先证（见 §6 D-T 审计，含本叶自己的假绿 bug）。

---

## 2. 代码事实核对（file:line；逐项 PASS）

全部由 harness `codefacts` case 用正则+切片独立断言（证据：`evidence_f40/final/codefacts/stdout.log`）。

### 2.1 `storage.py`
| 事实 | 行 | 结论 |
|---|---|---|
| `class _WriterFileLock` | 124 | ✅ |
| Windows `msvcrt.locking(..., LK_NBLCK, 1)` | 147 | ✅ 非阻塞 |
| POSIX `fcntl.flock(..., LOCK_EX \| LOCK_NB)` | 151 | ✅ 非阻塞 |
| 锁路径 `<db>.writer.lock`（`db_path + ".writer.lock"`） | 280 | ✅ |
| 失败 → `CuiError("CUI-E-206", ...)` | 284–288 | ✅ |
| `open()` 仅在 `not read_only` 时 `self._writer_lock = self._acquire_writer_lock(...)` | 312–313 | ✅ |
| `read_only=True` 不取锁 | 312（条件分支） | ✅ |
| `close()` 无条件 `_release_writer_lock()`（幂等，含 conn=None） | 392 | ✅ |
| open 中途失败经 `except BaseException` 释放已取锁 | 356–359 | ✅ |
| WAL / `synchronous=NORMAL` 未动 | 323–324（另 `synchronous=FULL` 在 legacy 分支 336） | ✅ |
| `BEGIN IMMEDIATE` 保留（写锁前置） | 426 | ✅ |

> 说明：`codefacts` 的 `synchronous=NORMAL` 命中的行号 10 是文件头 docstring 提及；实际 PRAGMA 在 **324**（本叶人工复核确认），事实成立。

### 2.2 `u0_anchor_index.py`
| 事实 | 行 | 结论 |
|---|---|---|
| `class _WriterFileLock`（自包含，不跨模块 import） | 125 | ✅ |
| 锁路径 `<data_dir>/.writer.lock`（`self.data_dir / ".writer.lock"`） | 976 | ✅ |
| `ShardedIndex.__init__` 取锁（在 router/shards 之前） | 940 | ✅ |
| 失败 → `IDX-E-BUSY` | 96 / 980–982 | ✅ |
| init 失败经 `except BaseException` 释放锁 | 969–972 | ✅ |
| `ShardedIndex.close()` 释放锁 | 1152 | ✅ |
| `MemoryIndex` 不取锁（`MemoryIndex..ShardedIndex` 切片内无 `_writer_lock`） | 606–918 | ✅ |
| `_reload_mmr` 仍在 | 1275 | ✅ |

### 2.3 `cui/compat.py`
| 事实 | 行 | 结论 |
|---|---|---|
| `TrackARuntime.reconcile_manifests` 存在 | 306 | ✅ |
| 纯函数、无落盘副作用 | 306–485 | ✅（只读 `status()` 与入参，返回 dict） |
| 不 import `cui.core.sharding`（不跨模块 import） | 模块顶部 imports 12–21 | ✅ |
| 有 `projection_note`（“CUI root ≠ index root …”） | 326–329 / 484 | ✅ |
| 不把 CUI root 与 index `root_hash` 判等 | body 无此类比较；GREEN/边界行为证实（§3.2） | ✅ |

---

## 3. WP-07 锁独立复跑（F40 六值：PASS×8）

最终整合轮：`run_id=20261115T163410Z_30640`，`counts={PASS:8, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`，`exit_code=0`，`whole=10.114s`；证据 `landing/GL_C/WP07/impl/lock/verify/evidence_f40/final/`。

### 3.1 第二写者 busy
| 案 | RED（反事实，必红成立） | GREEN | 器械自检 | 结论 |
|---|---|---|---|---|
| storage | ①裸 `sqlite3` 第二连接写入成功 `count=2`；②`_WriterFileLock` 置 Noop + legacy 模式两 `SqliteStorage` 均 open 成功 | 第二可写 `open` → **`CUI-E-206`**；`close()` 后重开成功 | `w1._writer_lock is not None` + `<db>.writer.lock` 存在 | **PASS** |
| index | `_WriterFileLock` 置 Noop → 两个 `ShardedIndex(tmp, shards=8)` 均构造成功 | 第二构造 → **`IDX-E-BUSY`**；`close()` 后重开 + upsert/get 正常 | `a._writer_lock is not None` + `<data_dir>/.writer.lock` 存在 | **PASS** |

### 3.2 只读不锁
- writer 持排他锁期间：`open(tmp, read_only=True)` **成功**，`ro.read_only is True`，`ro._writer_lock is None`。
- 区分力对照：同一持锁状态第二个 **writer** 仍被拒 `CUI-E-206`。→ **PASS**。

### 3.3 跨进程崩溃释放
- 子进程（`verify/verify_lock_holder.py`）取锁 → 写 READY（含自身 PID）；父观测到 busy → `terminate()`（不 clean release）→ 子已死 → 父重开成功。
- storage：busy `CUI-E-206`；index：busy `IDX-E-BUSY`。
- 器械自检：READY PID == `proc.pid`、`proc.poll() is not None`（子确实死）、重开成功。→ **PASS**（OS 字节锁随进程死亡释放，无 stale 接管逻辑）。

### 3.4 顺序 A→B 并集（W-VERIFY-1）
- 空库 `raw leaf_count_sum = 0`；A 写 20 → close → B 写 20 → close → 重开。
- **重开后：`raw leaf_count_sum = 40`、`live_rows = 40`、40 个 id 全部 `get_anchor != None`**。
- 顺序/根一致：单实例同序 `apply(A)` 后 `apply(B)` 的 `root_hash` 与并集重开的 `root_hash` **逐字相同**：
  `sha256:bf223b875f340037d566c3c325db9a539d0575672ce4d275fe29d5915438d1c8`。
- RED：`leaf_sum==39` 与 `leaf_sum==41` 两反事实断言均 `AssertionError`（判据非恒真）。
- → **PASS**。**口径结论：空库并集 = 40，不是 41**（见 §6 U-2）。

### 3.5 C-AD-15 非恒真（增量真值）+ storage journal 幂等
- 作用域声明：**`ShardedIndex.apply_changes` 四计数**；storage journal 幂等为**单列独立检查**；**不承诺多写者**。
- 场景：seed 1 行 → 同一 `anchor_id` 连续 `apply_changes` 10 次（10 次独立读回真值，非返回字典自证）。
- 实测：`applied_total=10`；generation `gen0=2 → gen1=12`，**`gen_delta=10`**；`row_version rv0=0 → rv1=10`，**`rv_delta=10`**。
- 断言：`gen_delta==applied_total ∧ rv_delta==applied_total` 成立；RED（`delta==applied-1`）两断言均红。
- storage journal：同 `idempotency_key` 二次 `append_journal` → `idempotent=True`、同 `seq`、`replay_journal()` 行数 = 1。
- → **PASS**；**注意 generation 绝对值不是 0**（2→12），故有意义的真值是**增量**（见 §6 U-3）。

### 3.6 1e4
- 本叶未跑 WP-07 专用 1e4 大循环（Leaf-2 的 1e4 属其通道 A）；本叶的 1e4 量级跑在 WP-08 `cad14`（10,000 行基线与 10,000 锚点索引，见 `VERIFY_WM.md` §4）。无 >30s 重活，故未领用 `heavy_case_lock`（纪律：仅 >30s 需持锁）。

---

## 4. 回归（经 F40 适配器；均 PASS）

| 测试 | 结果 | run_id / 证据 |
|---|---|---|
| `tests/test_cui_storage_native.py` | **Ran 32 tests … OK**（stderr） | `reg_storage` / `evidence_f40/reg_storage/`（`20261115T163316Z_25432`） |
| `test_wp2_journal_cas.py` | Ran **9 tests … OK** | `reg_wp23` / `evidence_f40/reg_wp23/`（`20261115T163331Z_29504`） |
| `test_wp3_oid_cas.py` | Ran **10 tests … OK** | 同上 |

> 副作用披露：上述既有测试自身写入了 `modules/模块14_崔判官系统/evidence/wp2_journal_cas.json`、`wp3_oid_cas.json`（测试行为，非本叶手改代码）；`.pyc` 亦为解释器生成。见 §7。

---

## 5. WP-07 独立判定

| 项 | 判定 | 关键数字/证据 |
|---|---|---|
| storage 第二写者 | **PASS** | `CUI-E-206`；RED 两路成立 |
| index 第二写者 | **PASS** | `IDX-E-BUSY`；RED 成立 |
| 只读不锁 | **PASS** | `read_only=True` 成功且 `_writer_lock is None`；写者仍被拒 |
| 跨进程崩溃释放 | **PASS** | READY PID 匹配 + 子死 + OS 释放后重开成功 |
| 顺序 A→B 并集 | **PASS** | leaf=40 / live=40 / present=40 / root 逐字一致 |
| C-AD-15 非恒真 | **PASS** | Δgen=10、Δrv=10、applied=10；RED 两红；journal idem=1 行 |
| 代码事实 vs 自述 | **一致** | 无矛盾（见 §2） |

**结论（只建议）**：WP-07 锁的行为面与代码事实与 Leaf-1/Leaf-2 自述**一致**，未发现产品级矛盾；可建议 GL-C 采信为 WP-07 技术证据的一部分（O-1..O-7 对原文对账仍 `UNDECIDABLE`，见 §6 U-1）。

---

## 6. 反 D-T 审计（D-T1..D-T5）

- **U-1（上游 GN-004 原文缺失）→ D-T5 / UNDECIDABLE**：`GN004_WP07_REVIEW.md` 全仓不存在；addendum 仅在 drift 副本。O-1..O-7 无法对原文逐条对账。**不影响** §2–§5 的行为判定（这些是代码事实 + 独立复跑），但 O 项本身的“已对账”不可宣称。
- **U-2（空库并集=40 vs 41）→ Leaf-2 正确，非缺陷**：本叶独立复现空库 0、并集 40、逐片分布 `{8,6,2,3,4,8,6,3}`、root 一致；并显式把 `==41` 作为必红反事实。**Leaf-2 的 U-2 披露真实**，未把 41 写成通过。
- **U-3（generation 绝对值 vs 增量）→ Leaf-2 正确**：本叶独立得 `gen0=2, gen1=12, Δ=10`；绝对 generation 非 0，增量才等于 applied。Leaf-2 的 U-3 披露真实。
- **D-T1（判据恒真/恒假）**：C-AD-15 使用增量真值 + 反事实两红 → 非恒真；未发现 Leaf-2 cad15 用构造恒真式。**本叶自身**曾出现一处 D-T1 器械缺陷：早期 harness 在 case 返回 `verdict=FAIL` 但无异常时仍 `exit 0`（把 cad14 的 FAIL 报成适配器 PASS）。已在 `main()` 修复为“按 case verdict 汇总退出码”，并在修复后重跑；该 bug 记录在此以示不隐瞒。
- **D-T2（器械）**：`codefacts` 初版 `index.close_releases_lock` 正则误配到 `MemoryIndex.close` 造成假红；已改为在 `class ShardedIndex` 切片内按方法体断言。属器械缺陷，非产品。
- **D-T3（fixture/环境）**：锁语义仅在**本机 NTFS + msvcrt** 实证；SMB/NFS 未测（承接 Leaf-1 R-3）。崩溃释放依赖 OS 语义，跨文件系统未证。
- **D-T4（flake/负载）**：并发/时序案（crash_release）依赖 30s 等待窗与 PID 匹配，已做自检；重复多轮均 PASS。未发现影响判定的 flake。
- **D-T5（stale/契约漂移）**：见 U-1（addendum/GN-004 路径漂移）。

---

## 7. 实际写过的路径（写面自证）

**本叶手写/生成（均在授权写面内）**
- `landing/GL_C/WP07/impl/lock/verify/independent_lock_wm.py`（独立 harness，覆盖 WP-07+WP-08）
- `landing/GL_C/WP07/impl/lock/verify/verify_lock_holder.py`（崩溃释放子进程）
- `landing/GL_C/WP07/impl/lock/verify/independent_result.json`
- `landing/GL_C/WP07/impl/lock/verify/evidence_f40/{smoke,smoke2,fast,fast2,final}/**`（F40 九件套）
- `landing/GL_C/WP07/impl/lock/verify/VERIFY_LOCK.md`（本文件）
- `landing/GL_C/WP08/impl/wm/verify/independent_result.json`
- `landing/GL_C/WP08/impl/wm/verify/VERIFY_WM.md`
- `landing/GL_C/WP08/impl/wm/verify/evidence_f40/{cad14,cad14_v2,cad14_v3,wm,reg_storage,reg_wp23}/**`

**非本叶手写、由执行副作用产生的文件（如实披露）**
- `modules/模块14_崔判官系统/evidence/wp2_journal_cas.json`（既有 `test_wp2_journal_cas.py` 自身写出）
- `modules/模块14_崔判官系统/evidence/wp3_oid_cas.json`（既有 `test_wp3_oid_cas.py` 自身写出）
- `__pycache__/*.pyc`（解释器/`py_compile` 生成）
- 工作区外临时：`C:\Users\jopsa\AppData\Local\Temp\opencode\glc_read\*.md`（只读上游文档的 ASCII 副本，用于规避控制台编码）

**未写**：产品源码 / `tests/**` / `public/**` / `.trae/**` / `.anchors/**` / `.eureka/**` / cherry / 根 `AGENTS.md` / `current-note.md` / 其它 impl 子目录。

---

## 8. F40 六值 / 证据路径

| 运行 | run_id | 六值 | exit | 证据 |
|---|---|---|---|---|
| WP-07 全量（含 codefacts+锁+并集+C-AD-15+wm） | `20261115T163410Z_30640` | PASS 8 / 其余 0 | 0 | `.../verify/evidence_f40/final/summary.json` |
| WP-08 wm | `20261115T163144Z_2056` | PASS 1 | 0 | `.../wm/verify/evidence_f40/wm/summary.json` |
| WP-08 cad14 | `20261115T163353Z_5148` | PASS 1 | 0 | `.../wm/verify/evidence_f40/cad14_v3/summary.json` |
| 回归 storage 32 | `20261115T163316Z_25432` | PASS 1 | 0 | `.../wm/verify/evidence_f40/reg_storage/summary.json` |
| 回归 wp2/wp3 | `20261115T163331Z_29504` | PASS 2 | 0 | `.../wm/verify/evidence_f40/reg_wp23/summary.json` |

---

## 9. 残留（Residual）

- R-1：`GN004_WP07_REVIEW.md` 缺失 → O-1..O-7 原文对账 `UNDECIDABLE`。
- R-2：锁语义仅 NTFS+msvcrt 实证；SMB/NFS 未测。
- R-3：未跑 1e6/1e7、未跑 dev/live、未重启核/桥、未 pip、未弹窗。
- R-4：本报告为独立核验叶结论，**只建议、不收口**；未更新 `current-note.md`（叶角色只读/非写面）。
- R-5：本叶曾修复自身 harness 的一处 D-T1 假绿（见 §6），修复后所有数字均来自修复后重跑。
