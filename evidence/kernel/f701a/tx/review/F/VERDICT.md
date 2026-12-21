# F701-a TX · 独立复核叶 F —— FC-TX-2.3B（DB 事务中途崩溃 + `terminal_txn` 迁移状态）

- 复核对象：`test_reports/f701a/tx/tx2/run_tx2_3b_dbtxn.py`、证据 `tx2/evidence/TX23B-RUN-01|02/**`、迁移计划 `tx2/terminal_txn_migration_plan.md`
- 复核角色：独立复核叶 F（只读产品/草案；唯一写面 `review/F/**`；未调用 `question`）
- 复核时点：2026-11-15 19:16–19:2x（本地；UTC 11:16–11:2x）
- 元纪律召回（逐节点显式）：G0（Zero/lelouch）→ 每节点自问「独立闭包/拓扑前提/是否需外置复核」；popper-sword + popper-sword-coding → 定标尺/布探针/证据勘察/结构性注入/先红+归因/收口；对外置复核者同样要求逐节点召回（见 `independent_review.md`）。
- **明确未宣称**：契约冻结 / TX 闭合 / F701-a 闭合。本文件不构成任何闭合声明。

## 证据地图（本叶产出）

| 项 | 路径 |
|---|---|
| F1 复跑 #1 / #2（F40 适配器证据 + 脚本自产） | `review/F/evidence/f1_run01/**`、`f1_run02/**`（各含 `result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json` + `case_out/{assertions,red_green,fixture}.json`） |
| F2/F3/F4 自建探针两跑（权威） | `review/F/evidence/probe_r1c/**`、`probe_r2/**`（facts：`case_out/probe_f_facts.json` + `case_out/red_green.json`；适配器证据 `F-PROBE-03/04/**`） |
| 早期试跑（失败/迭代，保留不删、未用于结论） | `probe_r1/**`（import 路径笔误）、`probe_r1b/**`（曾误把 `wal_size>0` 当崩溃证据，GREEN 4/5） |
| 探针源码 | `review/F/probe_f.py`（sha256 `dd69bb9c4cef5c22c7c1db6763136fe6c5050360a61ac3e13c921b57a88304d2`） |
| F5 写面取证 | `review/F/f5_write_surface.py` + `evidence/f5/write_surface.json` |
| 外置独立复核 | `review/F/independent_review.md`（`task_id=ses_e211030a4ffettZGEiloqciace`） |

---

## F1 复跑（经 F40 唯一入口）

命令形态：`python test_reports/_harness/test_entry_adapter.py --script .../run_tx2_3b_dbtxn.py --script-arg --out ... --case-id <CASE> --evidence-dir ... --case-timeout-s 120 --whole-timeout-s 120`

| run | adapter status | exit | wall | RED | GREEN | `facts_digest` |
|---|---|---|---|---|---|---|
| `TX23B-REVIEW-F-01` | **PASS** | 0 | 1.060s | **3/3** | **3/3** | `sha256:ade9445890b59bd356316adf062d3a040a4cd991e887176571b536fa039150e4` |
| `TX23B-REVIEW-F-02` | **PASS** | 0 | 1.046s | **3/3** | **3/3** | 同上（逐字符相同） |
| （被复核侧 `TX23B-RUN-01`） | PASS | 0 | 1.046s | 3/3 | 3/3 | 同上 |
| （被复核侧 `TX23B-RUN-02`） | PASS | 0 | — | 3/3 | 3/3 | 同上 |

**结论**：四次运行 RED/GREEN 与 `facts_digest` 完全一致；适配器无 `BLOCKED/STALL/TIMEOUT/UNDECIDABLE`。
（注：`facts_digest` 的 `_stable()` 排除了 `pid/at/wal_size` 等易变字段——**「投影相同」不等于 WAL 观测未漂移**，见 F2。）

---

## F2 崩溃真实性 + 回滚（自建探针，不复用 TX23B oracle）

### 2.1 事实（两跑一致；`probe_r1c` 为引用）

| 项 | p1（命中 `INSERT INTO event_sequence` 前） | p2（命中 `INSERT INTO outbox` 前） |
|---|---|---|
| 子进程退出码 | **31**（`os._exit`） | **31** |
| graceful 标记 | **无**（对照 graceful 路径 = 有） | **无** |
| marker pid = child pid | 是（独立复算） | 是 |
| `in_transaction` | **true** | **true** |
| `journal_mode` | wal | wal |
| `wal_size`（崩溃刻） | **0** | **0** |
| 同连接可见行 | event=**1**, sequence=**0**, outbox=0 | event=**1**, sequence=**1**, outbox=**0** |
| 崩溃后（新连接直读） | event=**0**, sequence=**0**, outbox=**0**；`terminal_txn`=**1**, state=`terminal_pending` | 同左 |
| 次级通道 `EventStore` 读数 | event_count=0, terminal_count=0, seqs=[], txn pending | 同左 |
| 崩溃前基线 | 三表 0；`terminal_txn`=1 pending | 同左 |

辅助对照（非 PASS 判据，仅界定窗口）：
- **graceful 对照**：同 `--child` 入口正常完成 → `rc=0`、graceful 标记 **有**、无崩溃 marker；事后 `event=1/sequence=1/outbox=1`（事实已采集，本探针未把它写入断言——见残余）。
- **post_commit 对照**：`store.terminal()` **已返回**后 `os._exit(32)` → `in_transaction=false`、`wal_size=57712`、无 graceful；重开后 `event=1`、seq=[0] 保留。证明 WAL 传感器是活的，但**不**宣称 fsync/掉电持久性。

### 2.2 严格判据（本叶采用，五条合取）

1. **事务处于打开且未提交**：死亡刻 `in_transaction=true`；
2. **事务内确有部分写**（不是只命中路径）：同连接可见 `event=1`；p2 另见 `sequence=1`，而 `outbox=0`；
3. **死亡路径不可能执行 `commit`/`finally`**：精确 `rc=31` + 无 graceful 标记 + marker 断点已到达（pid 匹配）；graceful 对照证明该标记传感器有区分力；
4. **重开后无已提交半写、原已提交状态保留**：新连接直读三表全 0，`terminal_txn` 恰 1 条 `terminal_pending`（与崩溃前一致）；
5. **观测非恒真**：graceful 对照有标记、post_commit 对照 WAL 非 0，排除「标记/传感器恒假」。

⇒ **构成「DB 事务中途崩溃」**：崩溃确实发生在 `BEGIN IMMEDIATE` 内、`INSERT event` 之后、`COMMIT` 之前；未提交改动在进程死亡后不可见，且无半写残行。

### 2.3 「回滚」的严格口径（本叶限定）

- 可以断言：**未提交改动不持久**（进程死亡后不可见）；**没有已提交的半写行**；控制行保持崩溃前的 `terminal_pending`。
- **不能断言**：「WAL 中留有未提交帧并被回滚/丢弃」。本轮 p1/p2 的崩溃刻 `wal_size=0`：SQLite WAL 的帧通常在 COMMIT 时落盘，小事务的未提交页可能仍在连接页缓存中。崩溃后由**新连接**读到 0，是 WAL 隔离的必然结果，**无法区分**「恢复时丢弃了未提交帧」与「帧压根没有写出」。
- **被复核侧（TX23B）的过度解读**：`run_tx2_3b_dbtxn.py:260/:281` 断言 `wal_size > 0`，其 docstring 称「WAL 中留有未提交帧」。其子进程在设 trace 前已执行并 COMMIT `mark_pending`（`:77`），`wal_size=8272` 很可能量的是**先前已提交帧**；本探针把 setup 放在父进程并在关闭时 checkpoint（facts `before.wal_before_open.exists=false`），同一注入点即 `wal_size=0`。⇒ **`wal_size>0` 不是「未提交帧」的有效证据**。

### 2.4 仍未被覆盖的窗口（至少 5 条）

1. **未提交帧已溢写/落盘后再崩溃**（大事务 / `cache_spill` / 页缓存压力）——只有这种形态才能真正触发并验证 WAL recovery 丢弃未提交帧；
2. **COMMIT 边界崩溃**：commit 帧写出前后、`COMMIT` 返回前、fsync 前后；本 probe 的 post_commit 是 `store.terminal()` 返回后才死；
3. **掉电 / 整机崩溃（非进程死亡）**：OS 页缓存与 WAL 尾部可能丢失；本 probe 显式不宣称 fsync 语义；
4. **并发读者 / 第二连接**在事务进行中读取（WAL 快照隔离）；
5. **`TerminalTxnStore._ensure_schema` 的 `BEGIN IMMEDIATE` 窗口**：子进程不构造 `TerminalTxnStore`，建表事务中途崩溃未覆盖。

---

## F3 迁移状态如实性（独立核对）

### 3.1 独立事实（`probe_r1c/r2`）

| 项 | 实测 |
|---|---|
| `PRAGMA user_version` | **0** |
| `schema_migrations` 表 | **不存在** |
| `terminal_txn` 建表来源 | 模块 `terminal_txn.py::_TXN_DDL`：`CREATE TABLE IF NOT EXISTS terminal_txn` + `CREATE UNIQUE INDEX IF NOT EXISTS terminal_txn_session_key`（源码含 `IF NOT EXISTS`） |
| `sqlite_master` 的 `terminal_txn.sql` | 已规范化掉 `IF NOT EXISTS`（`CREATE TABLE terminal_txn (...)`）——因此「是否由 IF NOT EXISTS 建」只能由**源码 + 幂等行为**共同证明，不能只看 sqlite_master |
| 3 次顺序打开 | `errors=[]`；schema 三次逐字相同；`terminal_txn` 行数 `[1,2,3]`（数据保留）；表/索引集合稳定 |
| 模块内迁移代码 | `store.py` 无 `user_version` / `_migrate` / `schema_migrations`；`ddl.sql` 不含 `terminal_txn`；`terminal_txn.py` 的 `executescript` 仅出现在注释（实际逐条 `execute`） |

### 3.2 计划书三条硬结论逐条核对

| 结论 | 判定 | 依据 / 备注 |
|---|---|---|
| ① **「无迁移机制」** | **如实**（准确表述：**无版本化迁移机制**） | `user_version=0`、无 `schema_migrations`、`store.py` 无迁移代码；现状是「create-if-not-exists 引导 + 模块内幂等建表」。模块内 grep 到的 `migration*` 均为 **aep 分片迁移**（`migrate_session`/`migrations_total`），与 schema 迁移无关，不构成反例。 |
| ② **「未落地」** | **如实，但易误读** | 准确含义 = **迁移方案/机制未实现**（计划稿、未改架构、未改 `ddl.sql`）；`terminal_txn` **表本身已由模块幂等建出且可用**（3 次打开、结构稳定、数据保留）。若被读成「表没落地/不可用」即夸大。 |
| ③ **「待裁」** | **如实** | 计划书 §三/§六 明示待 PL/人类裁决方案 B（触及 `store.py` 初始化）；代码中无 `_migrate_terminal_txn` / plan B 实现。 |

### 3.3 夸大 / 遗漏清单

- **夸大**：无（除 ② 的「未落地」措辞歧义，建议改为「迁移机制未落地；表已由模块幂等建出」）。
- **遗漏 / 未点透**：
  1. **`EventStore.__init__(init_schema=True)` 的 `executescript` 语义**：它会**隐式 COMMIT** 且脚本**非原子**（`store.py:311-317`）；计划书只把它列为「既有 schema 入口」，未点出「半套表」风险，也未与 `TerminalTxnStore` 刻意逐条 `execute` 的动机（`terminal_txn.py:133`）并列。
  2. **`_ensure_schema` 每次构造 `TerminalTxnStore` 都执行 `BEGIN IMMEDIATE`**（`terminal_txn.py:130-144`）：即**读路径也取写锁**；只读库、并发首启、共享连接已有事务时可能 `SQLITE_BUSY` / `cannot start a transaction within a transaction`。计划书 R3 只提「首个构造/两进程同时首启（未压测）」，未提「每次构造都是写路径」。
  3. 「未落地」未显式防止「表没建」误读（见 ②）。
  4. 未实测 **schema 演进**（旧库缺列 → 重开）：计划书 R1（未来加列 → 运行期 `no such column`）目前是**推断**，不是本探针的实测结论。

---

## F4 非恒真（三消融，每案 RED=故意断言错误结论必须 AssertionError + GREEN）

| 消融 | 构造 | RED（故意错断言） | GREEN（正向） | 结果 |
|---|---|---|---|---|
| **A 已提交半写** | 手工 `INSERT event` 但不插 `event_sequence`，**COMMIT** | 断言「三表全 0」→ **AssertionError**（实际 event=1） | 半写库 `event=1/sequence=0/outbox=0` ⇒ 零判据 **false**；真实崩溃库 p1 ⇒ **0/0/0 true** | **红** |
| **B 重复恢复** | `terminal` 已提交、txn 行 `terminal_pending`；`recover()` ×2 | 断言「第二次仍 adopt」→ **AssertionError**（实际 0） | `adopts=[1,0]`、`states=[confirmed,confirmed]`、`counts=[1,1]`、raw terminal=1、seq=[0] | **红** |
| **C 双份 terminal** | 删 `event_session_terminal_once` 索引 → 写第二条 terminal | 断言「terminal_count==1」→ **AssertionError**（实际 2） | 基线 1；去索引后计数 **2**；删重复行并恢复唯一索引；重插 → **IntegrityError**；`EventStore` 启动守卫通过 | **红** |

三案均翻转判据；两跑 `5/5 RED + 5/5 GREEN`、`facts_digest` 相同。**语义限定**（外置复核指出）：
- A 是**合成**已提交半写（任务要求如此构造），证明的是「判据有区分力」，不是「产品会产生半写」；
- B 的「第二次不 adopt」是**行已 confirmed、不在 `recover` 扫描集**（`terminal_txn.py:647-662`），不等于「并发 recover 幂等」；并发未测；
- C 未反证「索引缺失时启动守卫会失败」（只证明了恢复后守卫通过）。

---

## F5 写面合规 + public 复核

- `git status --porcelain`：**50** 行，**全部 `??`**（本仓无 git HEAD：`git rev-parse --verify HEAD` = `Needed a single revision`）；无法用 diff 做基线，故用 **mtime**（cutoff = 2026-11-15 19:15 本地）+ 路径归类。
- 本轮（cutoff 后，最终快照）改动：`modules/模块i_EurekaProkaryon/event/**` = **0**；`test_reports/f701a/tx/**` = **84**（全部为本叶证据/探针/复核记录）；`public/**` = **0**；
  - **写面内 = 84**（全部命中 `test_reports/f701a/tx/**`）；**写面外 = 0**。
  - 注：`event/**` 的 `__pycache__` 未在本轮被改写（import 未触发重编译）；探针父进程在 `review/F/__pycache__/` 留下 1 个 `.pyc`（在允许写面内）。
- `public/schema/terminal`：**不存在**（`glob public/schema/terminal*` = 无文件）。
- `public/interface_stub/U0_kernel_adapter.pyi`：`# @version 2.0.0`，mtime `2026-10-15 12:43:03`（本轮未动）。
- `public/` 全树最近 mtime = `2026-11-14 00:12:59`（本轮零改动；因 public 整体是 `??` 未跟踪目录，git 无法证明，mtime 为代理证据）。
- **判定**：**无越界**；产品/契约零改动。观察项：仓库无 HEAD，`public/` 为未跟踪目录，故 F5 的「零改动」依赖 mtime 而非 diff。

---

## 三值结论

| 项 | 三值 | 依据 |
|---|---|---|
| F1 复跑 | **PASS** | 2 跑 PASS、3/3+3/3、digest 与 TX23B RUN-01/02 逐字符相同 |
| F2 崩溃真实性 | **PASS（限定）** | 五条判据合取成立；**仅**宣称「事务中途死亡 → 无已提交半写、未提交改动不可见」，**不**宣称 WAL 回滚机制已证 |
| F3 迁移如实性 | **PASS** | 三项事实（`user_version=0` / 无 `schema_migrations` / 模块 IF NOT EXISTS + 3 次打开幂等）均独立复现；计划书三结论「如实」，带 ≥4 条遗漏/歧义（见 3.3） |
| F4 非恒真 | **PASS** | 三消融全部翻转变红（5/5 RED + 5/5 GREEN，两跑稳定） |
| F5 写面合规 | **PASS（带观察项）** | 写面外 0；`public/` 零改动；`public/schema/terminal` 不存在；U0 stub 仍 2.0.0 |

**综合：PASS（限定范围）**。未宣称契约冻结 / TX 闭合 / F701-a 闭合。

---

## 残余与未覆盖（不隐藏）

1. **WAL 证据的语义缺口（最重要）**：p1/p2 `wal_size=0` ⇒ 本实验**没有**观察到「WAL 未提交帧被 recovery 丢弃」；只观察到「未提交改动在进程死亡后不可见」。TX23B 的 `wal_size>0` 很可能是先前已提交的 `mark_pending` 帧，不能作为未提交帧证据。
2. **未覆盖窗口**（≥5，见 §2.4）：未提交帧已溢写后崩溃 / COMMIT 边界 / 掉电与 fsync / 并发读者 / `_ensure_schema` 写事务窗口。
3. **证据留存缺口**（外置复核指出）：探针 `finally` 删除了原始 DB（事后只能依赖 facts JSON）；子进程 stderr 被 `DEVNULL`；graceful 事后状态未写入断言；探针自身未哈希进 facts（本文件补绑 `dd69bb9c…`）；`facts_digest` 排除了 `wal_size`。
4. **F4 语义**：B 是「扫描集不变」而非并发幂等；C 未反证「索引缺失 → 启动守卫失败」。
5. **F3 未测**：schema 演进（旧库缺列）、`executescript` 非原子性、`_ensure_schema` 每次构造取写锁的副作用、`TerminalTxnStore` 在只读库/并发首启的表现。
6. **环境**：repo 无 git HEAD；Windows 控制台代码页会让中文 traceback 显示为乱码（文件本身 UTF-8 正常，已验证）。

## 最高风险一条（证据/闭合层，需上游裁决）

**把 `wal_size>0` 当作「WAL 中留有未提交帧」的证据是无效判据**：同一注入点在独立探针中 `wal_size=0`（未提交页仍在连接页缓存），TX23B 的 8272 可由子进程先前已提交的 `mark_pending` 解释。若下游据此宣称「WAL 回滚机制已证」，就是把「未提交改动不持久」误读为「回滚已发生」——**假闭合风险**。建议：F2 结论固定为「事务中途进程死亡 → 无已提交半写、未提交改动不可见」；把「未提交帧溢写后 recovery」「COMMIT/fsync 边界」「掉电」列为未覆盖窗口并交由上游决定是否补测。

> 相关产品风险（非本叶可改）：迁移版本号缺失（`user_version=0`）+ `_ensure_schema` 每次构造取写锁——计划书 R1/R3 已列，但**未落地**；本叶不修改产品/草案。

---

## 交接段（rules-5 三段）

- **(1) 工程过程**：加载 G0/Zero + popper-sword + popper-sword-coding → 读被复核脚本/证据/迁移计划/产品源码 → F1 经 F40 适配器复跑两次 → 自建 `probe_f.py`（F2 崩溃 + 直接 sqlite 回读；F3 迁移事实；F4 三消融）经适配器两跑（另含 r1/r1b 失败迭代）→ F5 mtime + git status + public 只读核对 → 外置独立复核（`ses_e211030a4ffettZGEiloqciace`，只读）→ 汇总本文件。
- **(2) 交接状态**：**已完成**（F1–F5 全部产出；无未闭合检查点）。未宣称任何契约冻结/TX 闭合/F701-a 闭合。
- **(3) 最终结果**：F1 两跑 PASS（3/3、3/3、digest 一致）；F2 崩溃真实性成立（五条判据合取；WAL 回滚机制不宣称；≥5 条未覆盖窗口）；F3 三结论如实（带 4 条遗漏/歧义）；F4 三消融全红；F5 写面外 0、public 零改动、`public/schema/terminal` 不存在、U0 stub 2.0.0。三值 **PASS（限定）**；最高风险见上。

---

# 定点复核（C-1/C-2/C-3；2026-11-15 19:3x，续接）

> 范围：只核上轮 F2/F3 意见落改后的三点；**不做全量重做**。写面仍为 `review/F/**`（新增 `recheck/**`）。
> 被复核改动：①崩溃判据移除 `wal_size`、改 `in_transaction` + `total_changes`；②`_ensure_schema` 只读快路径；③计划书 §七。
> 证据：`recheck/evidence/c2_r1c/**`、`c2_r2/**`（自建探针两跑）；`tx2/evidence/TX23B-RUN-03|04/**`（被复核侧新证据）。
> 外置独立复核：`recheck/independent_review.md`（`task_id=ses_e2106693effetXNoV4tm0rXA9D`，只读）。

## C-1 证据有效性（RUN-03/04）

| 项 | RUN-03 | RUN-04 | 判定 |
|---|---|---|---|
| p1 `in_transaction` / `total_changes` | true / **2** | true / **2** | 落在预期（用户预期 p1=2） |
| p2 `in_transaction` / `total_changes` | true / **3** | true / **3** | 落在预期（用户预期 p2=3） |
| p1/p2 `rc` / graceful | 31 / false | 31 / false | 非优雅死亡 |
| `after_crash` | event_count=0、terminal_count=0、seqs=[]、txn=terminal_pending | 同左 | **event 已 0；event_sequence/outbox 未直读**（见下） |
| `final` | confirmed / count=1 / seqs=[0] / rows=1 | 同左 | 恢复后终态正确 |
| `facts_digest` | `sha256:5d952126…f45d` | 同左 | 两跑一致 |

**为什么是 2/3 而不是 1/2**：`sqlite3.Connection.total_changes` 是**连接累计**（跨事务）。子进程同一连接在 trace 前已执行并 **COMMIT** 了 `mark_pending` 的 `UPDATE terminal_txn`（+1）；进入 `append()` 后 p1 再 `INSERT event`（+1）→ 2；p2 再 `INSERT event_sequence`（+1）→ 3。相对 1/2 的 **+1 = 已提交的 mark_pending**。
⇒ `run_tx2_3b_dbtxn.py:89` 注释「事务内已变更行数」**命名不准确**；`>=1/>=2` 断言可被已提交基线满足，**偏弱**（建议存 `base=total_changes` 后断言 `delta==1/2`，或在 `os._exit` 前同连接同事务内直读三表）。

**C-1 结论：事务中途崩溃仍成立** —— `in_transaction=true` + 精确 `rc=31` + 无 graceful + 重开后半写 event 为 0 + 恢复后 `confirmed/count=1/seq=[0]`，四项可独立支撑；`wal_size` 移除不影响主结论。
**但证据仍缺两条**：① `after_crash` **没有 outbox 计数**；② **没有 `event_sequence` 直接读**（`seqs` 是 `event` 表投影）。⇒ **「崩溃后直读三表」不成立**。本叶上轮 `probe_f.py` 曾在同一两注入点直读 outbox/event_sequence 均为 0（`evidence/probe_r1c/**`），**合并证据**支持「三表 0」，但 **RUN-03/04 单独不支持**。另：`before` 是硬编码常量（`run_tx2_3b_dbtxn.py:149`），非实测；`instrument_self_check.wal_evidence_required` 仍为 `true`（`:389`）——陈旧元数据。

## C-2 `_ensure_schema` 快路径行为（自建探针两跑）

探针：`recheck/probe_c2.py`（sha256 `daa7fd0d…`）；两跑 5/5 RED + 5/5 GREEN、digest 均 `sha256:c29726db…c5c41e`；adapter 均 PASS（1.06s / 1.05s，limit 120s）。

| # | 项 | 实测 | 判定 |
|---|---|---|---|
| 1 | 新 DB 首次构造 | `begin=1, create=3`；表 + `terminal_txn_session_key` + `terminal_txn_state` 均在 | **通过**（真实建表） |
| 2 | 已有表构造两次 | `begin=0/0, create=0/0`；schema 三段逐字相同；行数 1→1 | **通过**（幂等、数据保留、结构稳定） |
| 3 | 只读（`chmod 0o444`，attrib 含 `R`、`W_OK=false`） | 新路径 `constructed, begin=0`；**旧路径 `old-path-ok, begin=1`**；表缺失+只读时两路径均 `attempt to write a readonly database` | **构造成功；但「只读语义改善」不成立**——表+索引已存在时旧路径也成功（`IF NOT EXISTS` 全是 no-op）；可观测差异只有**消除了每次构造的写事务/写锁**（begin 1→0）。「连写锁/ WAL 都拿不到的环境」未测 |
| 4 | 重复构造 20 次 | `errors=[]`；`begin_counts` 全 0；行数 1→1；schema 稳定 | **通过（顺序）**；未覆盖并发 |

> 器械自检：trace 计数器在「新库/旧路径」能出 `begin=1`、在快路径出 `begin=0`（非恒 0）；只读位由 `attrib` 显示 `R` 与 `os.access(W_OK)=false` 双证；表缺失+只读两路径都显式失败，证明只读 fixture 真挡写。

## C-3 新风险（TOCTOU 判定 + 快路径漏修）

- **TOCTOU（并发双判「表不存在」）**：**安全**。两进程都进 DDL 时，`BEGIN IMMEDIATE` 串行化（`busy_timeout=5000`）+ `CREATE ... IF NOT EXISTS` no-op + DDL 在同一事务内；不会双建/半建，崩溃整笔回滚。
- **真正的新风险（确定性，不是 TOCTOU）**：快路径只做「**表存在性**」判断，不做「**schema 一致性**」判断。实测：表存在但 `terminal_txn_session_key` 唯一索引缺失时，**新快路径不修复**（`new_path_restored_index=false`），**旧路径修复**（`old_path_restored_index=true`）。
  - 旧实现每次构造重跑 `_TXN_DDL`（含 `CREATE UNIQUE INDEX IF NOT EXISTS`），因此「索引被删 / 旧版本缺索引」会自愈；新快路径把这自愈关掉。
  - **严重性：中高（静默）**。`_assert_ready` 的必需索引只有 `event_aggregate_seq_uidx / event_session_terminal_once`（`store.py:105-108`），**不覆盖 `terminal_txn`**，没有守卫会报警；唯一索引是 `(session_id, idempotency_key)` 幂等性的 DB 级兜底。
  - **最小修复方向（本叶不改代码）**：快路径前置改为「表 **且** 两个索引（必要时列/版本）齐备」，任一缺失落到 DDL 路径；或按计划书方案 B 用 `user_version` 版本门。建议计划书补登 **R7**（快路径关闭索引自愈）。
- 计划书 §七：F-1～F-5 已吸收、R6 已登；但 §7.2「不改变建表语义」与 C-3 实测冲突，§七 F-5「直读三表」与 C-1 证据缺口冲突——应更正。

## 定点复核三值

| 项 | 三值 | 依据 |
|---|---|---|
| C-1 事务中途崩溃仍成立 | **PASS（带保留）** | `in_transaction` + rc31 + 无 graceful + 重开 event=0 + final 恢复正确；但 `after_crash` 缺 outbox/event_sequence 直读，`total_changes` 断言偏弱 |
| C-2 四项行为观测 | **PASS** | 新库建表、已有表幂等、只读构造成功、20 次顺序稳定；两跑 digest 一致 |
| C-2 改动保持建表语义 | **FAIL** | 缺索引时新快路径不修复（旧路径修复）——静默 schema 漂移回归 |
| C-3 TOCTOU | **PASS（无 TOCTOU）**，但**存在确定性漏修风险** | 并发 DDL 安全；快路径存在性判断 ≠ 一致性判断 |
| **综合** | **FAIL（需修复/人类裁决后才可接受）** | C-2 引入的索引自愈回归未修复；C-1 证据缺口需补 outbox/event_sequence 直读或收窄「三表」措辞 |

**最高风险（本轮）**：`_ensure_schema` 快路径把「索引/旧 schema 自愈」关掉，且无守卫覆盖 `terminal_txn`——旧库/被删索引会**静默**留下不完整 schema；这比并发 TOCTOU 更现实、更静默。**明确未宣称契约冻结 / TX 闭合 / F701-a 闭合。**

---

# 终核（G-1/G-2/G-3；2026-11-15 19:4x，续接）

> 范围：只核 R7 修复 + 证据缺口修复；不做全量重做。写面仍为 `review/F/**`（新增 `final/**`）。
> 被复核改动：①快路径改为「表 **且** `terminal_txn_session_key`」；②新增回归 `test_schema_self_heals_missing_unique_index`；
> ③脚本 `before` 真实读库 + `after_crash` 增 `outbox_count`/直读 `event_sequence_rows` + marker `base_changes/delta_changes` + 去掉 `wal_evidence_required`。
> 证据：`final/evidence/g2_r1|g2_r2/**`（自建探针两跑）、`final/evidence/g2_pytest/**`（新增回归测试经 F40 入口）、`tx2/evidence/TX23B-RUN-05|06/**`。
> 外置独立复核：`final/independent_review.md`（`task_id=ses_e20ff84f2ffe43iL0gDDHBa4Fa`，只读）。

## G-1 证据复核（RUN-05/06）

| 项 | RUN-05 | RUN-06 | 判定 |
|---|---|---|---|
| `before`（真实读库） | event=0, terminal=0, seqs=[], outbox=0, event_sequence_rows=[] | 同左 | 真实读库（`:150-159`）；**但 check 未断言 `before`** |
| p1 `in_transaction` / `delta_changes` | true / **1** | true / **1** | 符合预期 |
| p2 `in_transaction` / `delta_changes` | true / **2** | true / **2** | 符合预期 |
| p1/p2 rc / graceful | 31 / false | 31 / false | 非优雅死亡 |
| `after_crash` | event=0、terminal=0、**outbox_count=0**、**event_sequence_rows=[]** | 同左 | 崩溃后**新连接**直读；event_sequence 直查 |
| `final` | confirmed / count=1 / seqs=[0] / rows=1 | 同左 | 恢复终态正确 |
| `facts_digest` | `sha256:7bb20307947889ee3d9c870811340100cade6976d7222b6191d51fb183eaf31b` | 同左 | 两跑一致 |

**G-1 结论：成立** ——「事务中途崩溃 + 未提交不持久」由 `in_transaction=true` + `delta_changes=1/2`（同连接、提交前）+ 精确 `rc=31` + 无 graceful + 崩溃后**新连接**直读 event/outbox/event_sequence 全 0 + `final` 恢复 `confirmed/count=1/seq=[0]` 合证。
**尚缺/偏弱**：① `before` 被采集但**未断言**（新 tempdir 下 0 值鉴别力低）；② `outbox_count` 是 `EventStore` 方法（新建连接，已与死进程隔离；但非独立 sqlite 连接）；③ 子进程直接调 `store.terminal`，**绕过 `TerminalTxnStore.commit`**——本 case 只覆盖真相面写原子性，不覆盖控制记录 commit 的多事务窗口（后者由 `test_terminal_txn.py:405-428` 补）。

## G-2 R7 修复验证（自建探针两跑；`final/probe_g2.py` sha256 `f2707b…`）

两跑 5/5 RED + 5/5 GREEN、digest 均 `sha256:b18ab3a73118947ed64dc111467a078a07d0affde257c10b6431b124d4aab25c`；adapter 均 PASS（1.058s / 1.056s）。

| # | 项 | 实测 | 判定 |
|---|---|---|---|
| 1 | **索引自愈**：DROP `terminal_txn_session_key` → 构造 | `index_absent_before=true` → `index_present_after=true`；`begin=1/create=3`；行数保留 1 | **R7 关闭**（唯一索引；独立 `mode=ro` 打开 artifact 复核两索引均在、rows=1） |
| 2 | **暖快路径**：表+索引齐备 → 构造 | `begin=0/create=0/select=2`；`in_transaction_after=false` | **不取写锁** |
| 3 | **只读** | 全齐：构造成功、`begin=0`；缺唯一索引：`OperationalError: attempt to write a readonly database`（显式失败，非静默） | 符合 fail-closed |
| 4 | **怪态：缺表但索引在** | `CREATE INDEX ... ON terminal_txn` → `no such table: main.terminal_txn`；索引不存在 | **结构上不可能** |
| 5 | **残余：缺非唯一 `terminal_txn_state` 索引** | 新快路径不修（`state_index_after_new=false`），旧路径修（`true`） | **低危残余（非 HARD）**——仅查询性能，不影响正确性；非本次引入 |
| 附 | 新增回归测试（F40 入口） | `test_schema_self_heals_missing_unique_index` → **PASS**（exit 0，1.571s） | 回归可执行；代码路径上若快路径退化为「只判表」会红 |

## G-3 是否仍有 HARD / 新风险

- **未发现 HARD**。R7（唯一索引不自愈）已关闭；证据缺口（outbox/event_sequence）已补（`after_crash` 直读）。
- **非 HARD 残余**：
  1. 缺非唯一 `terminal_txn_state` 索引时快路径不修复（性能索引，低危；建议快路径同时检查两个索引，或登记 R7b）；
  2. 索引存在性**只按名判**（同名但非 UNIQUE/列不同会误判；app 层 `SELECT`+`BEGIN IMMEDIATE` 仍兜底唯一性）；
  3. 旧 schema **缺列不修**（快路径跳过；慢路径只 `CREATE TABLE IF NOT EXISTS`，不做 ALTER；`user_version=0`）——既有限制；
  4. **TOCTOU 低危**：读检查与 `BEGIN IMMEDIATE` 非原子；并发 DROP 落在窗口内可致本连接无索引继续运行；`IF NOT EXISTS` 使重复修复无害；并发构造未测；
  5. 只读失败抛裸 `OperationalError`（非语义化 `EventStoreError/TxnError`）；
  6. `before` 未断言；本 case 绕过 `TerminalTxnStore.commit`（控制面多事务窗口不在本 case）；
  7. 探针/测试硬编码索引名与 11 列 INSERT（D-T5）；`_seed` 按 `;` 切 DDL（测试侧脆弱）。

## 终核三值

| 项 | 三值 | 依据 |
|---|---|---|
| G-1 事务中途崩溃 + 未提交不持久 | **PASS** | 两跑 `in_transaction/delta=1,2` + rc31 + 无 graceful + 崩溃后新连接直读三表 0 + final 恢复正确；digest 一致 |
| G-2 R7 修复 | **PASS** | 唯一索引自愈、暖路径零写事务、只读 fail-closed、缺表+索引不可能；两跑 digest 一致；回归测试 PASS |
| G-3 是否仍有 HARD | **无 HARD** | 残余均为非 HARD（state 索引低危、按名判、旧 schema 列、TOCTOU 低危、裸错误类型、before 未断言、绕过 commit 窗口） |
| **综合** | **PASS（限定）** | R7 与证据缺口已修；残余显式登记，不静默 |

**终核最高风险（一条）**：缺**非唯一** `terminal_txn_state` 索引时快路径仍不修复（低危、非 HARD）；若上游要求「schema 完全自愈」，应把快路径前置扩为「表 + **两个**索引（或 `user_version`）齐备」，否则该残余会长期存在。

**明确未宣称契约冻结 / TX 闭合 / F701-a 闭合。**


