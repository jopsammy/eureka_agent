# wp4_source · 变更源捕获/溢出 + 停机期四值 · 实测 findings

- 叶：**L-G4**（GL-GAP 组下，`wp4_source` 最小可验收单元）
- 日期：2026-11-13
- 组级契约：`gap/_baseline/GROUP_CONTRACT.md`（冻结 v1，只读）
- 共享基线：`gap/_harness/gap_common.py`（只读）
- 被测变更源：`exp3/e4_source/rdcw_watcher.py` 的**逐字复制件** → `gap/wp4_source/rdcw_watcher.py`
  （SHA256 `5E36A961DBAB3A4FD6F50156EA4F2CD980D349171B5134A4902CEA88423BDBB0`，与原文件一致；
  **未改原文件**；复制件文件本身也**未被修改**）
- 写面（仅这些）：`gap/wp4_source/{probe.py,freshness.py,rdcw_watcher.py,result.json,findings.md,runs/**,tmp/**}`
- 全部正式执行**只经 F40 唯一入口** `test_reports/_harness/test_entry_adapter.py`
- 本文件**只交付本 WP 的最小可验收单元**，不宣称 GL-GAP 组或 f37 整体闭合

---

## 0. 结论摘要（TL;DR）

| 项 | 结果 |
|---|---|
| **1e3 捕获（64KB）** | 1000/1000 路径，**0 missing / 0 extra**，`capture_rate=1.0`；2401 raw 事件（599 目录事件） |
| **1e4 捕获（64KB）** | 10000/10000，**0 missing / 0 extra**；24001 raw（5999 目录事件）；**0 overflow** |
| **1e4 捕获（1MB）** | 10000/10000，**0 missing / 0 extra**；同上事件量；**0 overflow** |
| **事件延迟** | 「写入完成→事件」口径 **97.9%~99.6% 为负**（事件先于 Python `write()` 返回）→ clamp 后 p50/p95=0，**不可作延迟口径**；「操作开始→事件」p50 **0.38~0.80ms** / p95 **0.58~1.17ms** / max **7.0~34.2ms** |
| **缓冲区溢出** | 顺序写 1e4 **不触发**（64KB 与 1MB 均 0）；**结构性注入（4KB + 消费者停滞 1.97s）触发静默溢出**：丢 2999/3000 事件、**零错误码、零 overflow 计数** |
| **P0 缺口** | 同步 RDCW 溢出信号是 **`TRUE + lpBytesReturned==0`**，复制件把它当正常读取 → **丢事件完全静默**（`rdcw_watcher.py:214-216`） |
| **停止→重启** | 受控停止（`CancelIoEx` + 995 正常）→ 停机窗口 50 变更 → 重启：索引 **lag=50（missing=20 / extra=10 / stale=20）**；停机窗口事件**不补发** |
| **四值** | 全 4 值结构触发：UNKNOWN / DEGRADED / FRESH / STALE；**watcher-only 稳态合法状态 = DEGRADED（永不 FRESH）** |
| **USN** | 仍 **BLOCKED(WinError 5)**（`opened=false`），与上一轮一致 |
| **红先证** | 10 条判据全部 `non_tautological=true`（R1/R2/R2b/R3/R4/R5 + 三臂 R1/R5） |
| **WP 状态** | **PASS**（8 个 phase 全 PASS；USN 的 BLOCKED 是预期事实，按测量结果记录） |

**一句话**：变更源本身在 1e3/1e4 **顺序写**下捕获完备、事件投递亚毫秒级；
真正危险的不是「事件多」，而是**① 消费者停滞导致的同步 RDCW 静默溢出（当前实现完全看不见）**、
**② watcher 没有持久账本，停机期变更永久缺失（必须靠周期对账）**。
因此产品侧**不得**把「没有事件」当作「没有变更」；四值里 watcher-only 只能落 DEGRADED。

---

## 1. 观测面 / 参照通道 / 结构性触发（波普尔之剑骨架）

| 环 | 本 WP 的落法 |
|---|---|
| **观测面** | `RdcwWatcher` 的 `raw_events` / `observed_paths` / `read_cycles` / `buffer_reads` / `overflow` / `errors` / `aborted_normal`；外加 `InstrumentedWatcher`（probe 内子类）补测 `zero_count_reads` |
| **参照通道 / 基线** | ① 操作清单（planner 生成的 `create/modify/delete` 精确路径集，A 支）；② 全量 FS 扫描 `scan_fs()`（rebaseline / 对账，B 支）；③ `exp3/e4_source/findings.md` 的 K=10/100 旧数字（跨轮对照，非同会话） |
| **结构性触发** | 就绪 = `armed` + **哨兵文件事件已回读**（证明 RDCW 真在投递）；溢出 = **主线程持有解析锁制造确定性的慢消费者** + 小缓冲（非 sleep 撞概率）；四值 = 无 watcher / 停机窗口真实变更 / 对账 lag / watermark 落后 |
| **先红 + 红归因** | 每条判据 RED 必产 `AssertionError`（反事实断言）+ GREEN 正向通过；**红无法归因不得进绿** |
| **器械自检** | 每 phase 落 `armed / read_cycles>0 / raw_events>0 / ops_applied==K / settle_outcome / loss_attributed`；不成立即 `UNDECIDABLE` |

> 说明：`InstrumentedWatcher` 只**在本进程内复写 reader 循环**（与复制件逐行一致），额外计数
> `零字节读取`。**复制件文件未被修改**（SHA256 与 exp3 原文件一致），被测对象仍是同一份代码。

---

## 2. 捕获率 / 延迟 / 缓冲区（A 项）

语料：`tmp/<label>_<pid>/corpus`，`scopes/a/f000000.md…`（含 `anchor-header`），
`scopes/new/` 预建（避免目录创建事件混入）。变更计划：**create 40% / modify 40% / delete 20%**，
确定性交错写入（避免单动作长突发掩盖缓冲区行为）。

| 指标 | K=1000 (64KB) | K=10000 (64KB) | K=10000 (1MB) |
|---|---|---|---|
| ops 应用 | 1000 | 10000 | 10000 |
| 写盘阶段 | 0.836 s | 6.612 s | 13.312 s |
| settle | 0.001 s | 0.006 s | 0.007 s |
| raw 事件 | 2401 | 24001 | 24001 |
| unique 路径 | 1002 | 10002 | 10002 |
| **captured / planned** | **1000/1000** | **10000/10000** | **10000/10000** |
| **missing / extra** | **0 / 0** | **0 / 0** | **0 / 0** |
| 目录事件（父目录 modify） | 599 | 5999 | 5999 |
| 溢出 signals | 0 | 0 | 0 |
| 静默零字节读取 | 0 | 0 | 0 |
| `read_cycles` / `buffer_reads` | 2396 / 2396 | 23995 / 23995 | 23952 / 23952 |

### 2.1 延迟：两个口径，别混用

| 口径 | K=1000 | K=10000 (64KB) | K=10000 (1MB) |
|---|---|---|---|
| 写入完成→事件（raw p50/p95/max） | 0 / 0 / 1.66 ms | 0 / 0 / 6.49 ms | 0 / 0 / 6.34 ms |
| 同上，**负值比例** | **97.9%** | **99.6%** | **99.4%** |
| 同上，raw 最小值 | −4.50 ms | — | −8.40 ms |
| **操作开始→事件 p50 / p95 / max** | **0.50 / 0.90 / 7.00 ms** | **0.38 / 0.58 / 34.23 ms** | **0.80 / 1.17 / 10.56 ms** |

- 负值的含义：事件在**内核写入时**即被唤醒投递，reader 线程解析时刻早于 Python `write()`
  返回，所以「写入完成→事件」大量为负。exp3 记录的 0.0/0.289ms 与此同源。
- **`clamp 后 p50/p95 = 0` 不得引用为「0ms 延迟」**；可用口径是「操作开始→事件」
  （亚毫秒~1.2ms p95），端到端可见延迟另计（不在本 WP）。

### 2.2 缓冲区溢出（A 项的关键结论）

| 场景 | 缓冲 | 结果 |
|---|---|---|
| K=1e4 顺序写（单线程，~1.2k–1.5k ops/s） | 64 KB | **0 溢出，0 丢失** |
| K=1e4 顺序写 | 1 MB | **0 溢出，0 丢失** |
| 8000 连续创建（无停滞） | 64 KB | **0 溢出，0 丢失** |
| **3000 连续创建 + 消费者停滞 1.97s（锁注入）** | **4 KB** | **静默溢出：捕获 1/3000，missing=2999，`zero_count_reads=1`，无任何错误码 / overflow 计数** |

> 追加臂 `burst64k`（8000 并发创建、无停滞）用于区分「总数」与「速率×停滞」两种归因：
> 总数不是风险变量，**消费者停滞时长才是**。

---

## 3. 停止→重启 + 索引落后（B 项）

语料 240 文件；最小 SQLite 索引（HTM1 风格：`path` 主键 + `size/mtime_ns/sha1` + `watermark`）。

| 阶段 | 动作 | 结果 |
|---|---|---|
| ① live | watcher 运行中改 100（40 create / 40 modify / 20 delete） | 索引 lag=**0**；watermark=180 事件（含重复事件） |
| ② 停止 | `CancelIoEx` + `CloseHandle` | `canceled_io=true`、`aborted_normal_995=true`、`thread_joined=true`（受控停止） |
| ③ 停机窗口 | **无 watcher** 下改 50（20 create / 20 modify / 10 delete） | 这 50 个变更**没有任何事件**（结构性不可观测） |
| ④ 重启 + 改 50 | 新 watcher（arm 哨兵验证）+ 50 变更 | 新事件只覆盖重启后；post 路径 **0 漏检** |
| ⑤ 对账 | 索引 vs 全量 FS（`sha1` 比对） | **lag=50：missing=20（停机期新增）/ extra=10（停机期删除）/ stale=20（停机期修改）** |
| ⑥ 重基线 | `rebaseline`（O(N) 全量） | lag=**0**（可收敛，但必须付 O(N)） |

**判据**：停机期变更是**可检测的落后**（STALE），**不得静默当 FRESH**。
`R2_stop_window_not_silent` 红先证：RED「带 missed 仍报 FRESH」→ `AssertionError`；GREEN「STALE 且 missed>0」→ 通过。

### 3.1 四值迁移（结构触发，非概率）

```
live_watcher_only        → DEGRADED   （watcher-only，无持久账本）
live_persistent_source   → FRESH      （同一对账结果 + 假设持久源）
during_stop_window       → UNKNOWN    （无 watcher：不可观测，非 FRESH）
after_restart_lag        → STALE      （lag=50，requires_rebaseline）
after_rebaseline(watcher-only) → DEGRADED
after_rebaseline(persistent)   → FRESH
```

（`result.json#selfcheck.restart.four_value_matrix_expected.passed = true`）

---

## 4. 四值状态机（C 项）

`freshness.py` 实现：

| 状态 | 结构判据（优先级自上而下） |
|---|---|
| **UNKNOWN** | 无 watcher / 未 armed / **无对账证据**（当前 FS 水位不可观测）→ `trustworthy_for_closure=false` |
| **STALE(rebaseline_required)** | 对账 `lag.total>阈值` 或 `missed>0`；或 `watermark<预期变更数`；或 `索引根哈希≠FS 根哈希` |
| **DEGRADED** | 无持久性（watcher-only）或有**未验证的停机窗口** → 标注「停机期变更可能漏」 |
| **FRESH** | 以上全过 + watermark 覆盖预期 + 根哈希一致 + **持久源（或窗口后已对账）** |

判定表自检 8 场景全过（`selfcheck.freshness.state_machine_table`）；
真机结构矩阵 7 场景全过（`selfcheck.freshness.structural_state_matrix`）。

### 4.1 关键结论：watcher-only 永远不能合法报 FRESH

因为 RDCW **没有持久事件账本**（进程退出/关机期间的变更不补发），
「当前对账一致」只能证明**此刻**一致，不能证明**窗口内**无漏。
所以 `persistence_guarantee=False` 时判定必落 **DEGRADED**（spec §5.4 / C-AD-8 一致）。
这不是策略选择，而是**结构性事实**——「禁止静默当新鲜」的落点就在这里。

---

## 5. USN 复核（D 项）

| 项 | 值 |
|---|---|
| 调用 | `CreateFileW(r"\\.\D:", GENERIC_READ=0x80000000, share=R/W/DELETE, OPEN_EXISTING)` |
| 结果 | `opened=false`，`GetLastError()=5` |
| 状态 | **`BLOCKED(WinError 5)`**（与上一轮 E2/E4 一致，**未变化**） |
| 含义 | 非管理员无卷读权限 → **无持久变更源**，只能靠 watcher + 周期对账 |

证据：`runs/usn/usn_recheck.json`；聚合记录在 `result.json#usn`。

---

## 6. 红先证（两跑制，全部 `non_tautological=true`）

| # | 判据 | RED（必须 `AssertionError`） | GREEN | 结果 |
|---|---|---|---|---|
| **R1** | 捕获对账 | 用**故意错误**的操作清单（多加一个不存在的路径）断言 `missing==0` | 真实清单 `missing/extra==0` | ✅ 三臂均成立 |
| **R2** | 停机期不静默 | 带 missed 仍断言 `state==FRESH` | `state∈{STALE,DEGRADED}` 且 `missed>0` + 三类集合全命中 | ✅ |
| **R2b** | 停机窗口不静默（同一判据的另一结构触发） | 同上 | 同上（lag=7 修改） | ✅ |
| **R3** | UNKNOWN 非 FRESH | 无 watcher 时断言 `state==FRESH` | `state==UNKNOWN` 且 `trustworthy_for_closure=false` | ✅ |
| **R4** | 溢出可观测 | 断言 `overflow_signals==0`（实际 1） | `signals≥1` 且有 raw 证据 + 有丢失 | ✅（1e4 两臂「未触发」→ 按任务要求**如实记为不适用，不伪造**） |
| **R5** | 延迟非 0 / 非猜测 | 断言 `max(latency)==0`（实际 >0；若全 0 则退守 `min(raw)>=0`） | 样本非空、clamp≥0、且存在正延迟或 raw 负值证据 | ✅ |

> `runs/usn` 与 `runs/burst64k` 是**测量臂**，不含红先证判据
> （`redfirst_all_non_tautological=false` 仅表示「无条目」，非「判据恒真」）。

---

## 7. 器械自检（证明观测确实发生）

聚合后 **54 项 selfcheck 全部 passed**（`result.json#selfcheck_all_passed=true`）。逐 phase 关键项：

| phase | 关键自检 |
|---|---|
| capture×3 | `watcher_start` / `watcher_armed` / `arm_probe_delivered`（read_cycles>0 的**结构性就绪**）/ `read_cycles_gt0` / `events_received` / `operations_applied_eq_k` / `settle_outcome` / `event_latency_measured` |
| overflow_stress | 上述 + `burst_applied==3000` / `slow_consumer_injected(lock 1.97s)` / `loss_attributed(captured+missing==3000)` / `silent_overflow_correlates_with_loss` |
| restart | `live_capture_complete` / `stop_controlled(995)` / `no_watcher_not_fresh` / `stop_window_loss_detected` / `post_restart_capture_complete` / `rebaseline_converges` / `four_value_matrix_expected` |
| freshness | `state_machine_table(8/8)` / `watcher_armed` / `live_reconcile_lag0` / `structural_state_matrix(7/7)` |
| burst64k | `burst_applied==8000` / `read_cycles_gt0` / `loss_attributed`（无红先证臂） |
| usn | `usn_observed` |

---

## 8. 缺口清单（P0 / P1 / P2）

### GAP-W4-01 · **P0** · 同步 RDCW 的静默溢出对复制件完全不可见

- **主张**：`ReadDirectoryChangesW` 在内部缓冲溢出时返回 **TRUE + `lpBytesReturned==0`**；
  复制件 `_reader` 把 0 字节读取当作正常读取（`rdcw_watcher.py:214-216`：
  `buffer_reads += 1; if count.value > 0: parse(...)`），**不计 overflow、不进 errors**。
- **证据**：`runs/overflow_stress/result.json` —— `signals=1`、`counter_122=0`、
  `zero_count_reads=1`、`captured=1/3000`、`missing=2999`。
  反向对照：三条 capture 臂共 **~7.1 万次** `buffer_reads`，`zero_count_reads=0` →
  零字节读取**只在丢失场景出现**，可作为溢出判别信号。
- **为何是缺口**：丢事件完全静默 → 下游把「没事件」当「没变更」→ 静默陈旧（违反 C-AD-4）。
- **修复方向**：`count==0` 计入 overflow 并**强制 rebaseline/重扫**；或改 OVERLAPPED+IOCP
  并把 `122 / 1022 / 0 字节` 三态都接住。
- **验证**：复跑 `overflow_stress`，要求 overflow 或 zero_count 被记录，且触发 STALE/重扫。

### GAP-W4-02 · **P0** · watcher-only 无持久账本：停机期变更永久缺失

- **主张**：停机窗口 50 个变更在重启后**无任何事件补发**；索引 `lag=50`
  （missing=20 / extra=10 / stale=20），必须付 O(N) 重基线才归零。
- **证据**：`runs/restart/result.json`（`index_lag_after_restart=50`、
  `lag_after_rebaseline=0`）+ `four_value_matrix(restart)`。
- **为何是缺口**：不做周期对账 → 停机期变更永久消失；仅 watcher 时稳态**只能是 DEGRADED**。
- **修复方向**：低频周期对账/rebaseline（O(N)，可后台/分片）或管理员 USN 回放；
  四值必须落 DEGRADED/STALE 并带 missed 证据。
- **验证**：复跑 restart，停机窗口变更必须出现在 lag 中且 state∈{STALE,DEGRADED}。

### GAP-W4-03 · **P1** · 缓冲阈值由「速率 × 停滞」决定，不由变更总数决定

- **证据**：64KB+1e4（24001 事件）0 溢出；64KB+8000 连续创建 0 溢出；
  **4KB + 停滞 1.97s → 丢 2999**。
- **修复方向**：缓冲 ≥ 设计最大速率 × 设计最大停滞 × 单条记录大小；且溢出后必须可恢复（重扫）。
- **验证**：按「速率 × 停滞」二维复跑。

### GAP-W4-04 · **P1** · 延迟口径：「写入完成→事件」不可用

- **证据**：负值比例 97.9%/99.6%/99.4%；clamp 后 p50/p95=0；可用口径 p95=0.58~1.17ms。
- **修复方向**：指标统一为「操作开始→事件」或端到端可见延迟；保留原始负值样本。
- **验证**：复跑对照两口径与负值比例。

### GAP-W4-05 · **P1** · 目录事件占比高、类型判定依赖 `is_dir()`

- **证据**：1e4 的 24001 raw 中 **5999 条**是父目录 modify（25%）；`rdcw_watcher.py:302-315`
  用汇总时 `is_dir()` 归一。
- **为何是缺口**：被删目录会被误归为文件事件；目录事件放大计数类判据。
- **修复方向**：事件侧按路径类型快照标注/过滤目录 modify。

### GAP-W4-06 · **P2** · USN 仍 `BLOCKED(WinError 5)`

- 非管理员无卷读权限 → 无持久源（与 GAP-W4-02 同一后果）。
- 修复方向：管理员/服务账户或可持久化日志；产品默认按 watcher-only 设计。

### GAP-W4-07 · **P2** · 重命名（action 4/5）未在本轮断言

- 本轮变更只覆盖 add/modify/remove；rename 的路径归属/去重语义未验证。
- 修复方向：新增 rename 专项（文件/目录、跨层、连续改名）。

### GAP-W4-08 · **P2** · 未测高并发写入速率

- 1e4 顺序写仅 ~1.2k–1.5k ops/s（单线程 Python 写盘瓶颈）→ **未触达 watcher 上限**；
  不能据「1e4 无溢出」推断「高并发无溢出」。
- 修复方向：多线程并发写压测（或直接以 GAP-W4-03 的停滞维度为主风险）。

---

## 9. 诚实边界（不得外推）

1. **顺序写 ≠ 高并发写**：本 WP 的 1e4 是单线程顺序写；事件速率 ~1.2k–2.7k/s。
2. **4KB 缓冲不是产品建议**：它只用于**结构触发**溢出；产品缓冲应按 GAP-W4-03 计算。
3. **「锁注入」是实验器械**：它模拟「消费者停滞」，不是产品代码路径；
   复制件本身未修改，注入仅在 probe 进程内。
4. **`sha1` 对账是实验索引口径**：产品可用 (size, mtime_ns) 或内容哈希，成本不同。
5. **跨会话计时不可直接比**：1e4 写盘 6.6s vs 13.3s 的差异属机器/磁盘抖动（D-T4 已登记）。
6. **UNKNOWN 不等于失败**：它是「不可观测」的合法状态；`BLOCKED/UNDECIDABLE` 不写成产品红/绿。
7. **未覆盖**：网络盘/加密盘、权限撤销、跨卷 move、多 watcher 并发、长时间运行积压、
   目录删除的 `is_dir()` 误归（未构造）、重命名专项。
8. **独立复核未做**：本 WP 全部数字由本叶自产；按元纪律需外置独立核对
   （GL-GAP 的 verify 叶），本轮**未执行**，故结论只到「本叶可复算」层级。

---

## 10. 复算（唯一入口 F40）

```powershell
cd D:\eureka_agent
$probe = "test_reports\f37\drift\anchor-discovery\gap\wp4_source\probe.py"
$ev    = "test_reports\f37\drift\anchor-discovery\gap\wp4_source\runs"
$common = @("--script",$probe,"--cwd","D:\eureka_agent",
            "--case-timeout-s","120","--whole-timeout-s","300",
            "--stall-s","30","--step-timeout-s","30",
            "--approved-overrun","--approval-ref","GL-GAP wp4_source L-G4")

# 捕获三臂
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg capture1000      --evidence-dir "$ev\f40_capture1000"
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg capture10000_64k --evidence-dir "$ev\f40_capture10000_64k"
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg capture10000_1m  --evidence-dir "$ev\f40_capture10000_1m"

# 溢出（结构触发）+ 64KB 突发对照
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg overflow_stress --evidence-dir "$ev\f40_overflow_stress"
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg overflow_stress `
  --script-arg --label --script-arg burst64k `
  --script-arg --burst-count --script-arg 8000 `
  --script-arg --burst-buffer --script-arg 65536 `
  --script-arg --no-hold-lock --script-arg --no-require-overflow `
  --evidence-dir "$ev\f40_burst64k"

# 停止→重启 + 四值 + USN + 聚合
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg restart    --evidence-dir "$ev\f40_restart"
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg freshness  --evidence-dir "$ev\f40_freshness"
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg usn        --evidence-dir "$ev\f40_usn"
python test_reports\_harness\test_entry_adapter.py @common `
  --script-arg --phase --script-arg aggregate  --evidence-dir "$ev\f40_aggregate"
```

| 证据 | 路径 |
|---|---|
| WP 汇总（schema） | `gap/wp4_source/result.json` |
| 逐 phase 结果 | `gap/wp4_source/runs/<phase>/result.json` |
| 停止→重启索引 | `gap/wp4_source/runs/restart/index.sqlite` |
| USN | `gap/wp4_source/runs/usn/usn_recheck.json` |
| F40 证据 | `gap/wp4_source/runs/f40_<phase>/01_probe.py/{result,time_wall,preflight,cmd,resources,orphans}.json` + `stdout/stderr/progress` |
| 代码 | `gap/wp4_source/{probe.py,freshness.py,rdcw_watcher.py}` |
| 临时语料 | `gap/wp4_source/tmp/`（运行期创建，`finally` 清理；当前为空） |

---

## 11. 返回 GL-GAP（逐字要点）

- **四值**：`UNKNOWN / DEGRADED / FRESH / STALE` 全部结构触发通过；
  **watcher-only 稳态只能 DEGRADED（永不 FRESH）**；停机窗口 → UNKNOWN / STALE。
- **1e3/1e4**：捕获率 1.0（三臂），missing/extra=0；事件延迟可用口径 p95 0.58–1.17ms；
  1e4 顺序写 64KB/1MB **0 溢出**。
- **停止→重启**：lag=50（20/10/20），重基线后 0；停机期事件不补发。
- **红先证**：10 条全部 `non_tautological`。
- **USN**：`BLOCKED(WinError 5)`（未变化）。
- **缺口**：2×P0、3×P1、3×P2（见 §8）。
- **自检**：54 项全 passed。
- **task_id**：未收到（GL 拉起本叶未下发 `task_id`），**未嵌套**。
