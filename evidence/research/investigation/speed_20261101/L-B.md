# L-B 证伪组叶报告（GL-SPEED-RCA · 纯只读）

- 采集时间：2026-11-01 21:0x（本机，win32 / PowerShell 5.1 / python 3.13, sqlite 3.45.3）
- 约束遵守：未改任何产品代码/锚点/rules/public/opencode 源码；未启停 dev/核/桥；未 kill 进程；未做并发压测；未对数据库做任何写操作（全部 `mode=ro`）。
- 前置实测（E/F/A/B/G）直接引用主线程数据，未重复执行。

---

## §1 假设 → 判据 → 实测 → 裁决

| # | 假设 | 决定性判据 | 实测 | 裁决 |
|---|------|-----------|------|------|
| **H-A** | 模型/API 吞吐是瓶颈 | ①并发升高是否线性恶化 ②总吞吐是否随并发变 ③单步墙钟 vs 按 tok/s 推算的生成时间 | ①12 并发与 16 并发 ×16 万 token 墙钟同为 **21s**（无衰减）②总吞吐恒定 **4.5–5.5 步/分**（并发 3/11/12 不变）③单步 25.0s，而 92–112 tok/s 下 300–1000 输出 token 仅需 3–11s ⇒ **单步墙钟是生成时间的 2–8 倍**；同进程换 provider 不改善（opencode-go 25.0s vs 原生 deepseek-flash 29.2s） | **被证伪**（作为主导瓶颈）。API 层有充足余量，步时开销在 API 之外。 |
| **H-B** | 上下文长度是瓶颈 | 83k 与 152k 上下文的单步墙钟对比 | f26-WP1 cache 83k → **270.1s**；f27 cache 152k → **225.4s**（上下文翻倍，步时反而更短 −17%） | **被证伪**。上下文长度与步时无正相关。 |
| **H-C** | 机器资源（CPU/内存/磁盘）饱和 | 磁盘队列/空闲率 + 进程 CPU + 空闲内存 + 工具执行耗时 | 磁盘：`Current Disk Queue Length` = **0 / 1**，`% Idle Time` = **95.34% / 98.99%** ⇒ 磁盘**未**饱和；内存：free **7415MB**（无耗尽）；**CPU：total 78.74% / 90.97%**，5s 增量采样 4 个 opencode 进程分别为 **108.1% / 141.9% / 127.5% / 145.9%**（聚合 ≈523%，即约 5 个核被占），另 1 个 `serve --port 4096` 仅 1.6%；工具执行 4–16ms（工具路径无阻塞） | **部分被证伪 / 部分未被证伪**：磁盘与内存两条支路被证伪；**CPU 支路未被证伪**，保留为候选（4 个 opencode 进程各烧 >1 核）。因果关系当前不可判定（CPU 高也可能是真实瓶颈的**症状**）。 |
| **H-D** | SQLite（15.5GB 大库）写入/锁等待是瓶颈 | ①库参数与读延迟量级 ②源码是否有进程内全局串行 ③同库内两个会话步时是否**同时**变慢 | ①WAL / page_size 4096 / page_count 3,970,674 / freelist **0** / busy_timeout 5000；**按 session 过滤的热路径读 = 1.68–3.88ms**；但**全局时间序扫描 `part` = 2,599ms（仅 id）/ 15,414ms（带 data）**，`count(part) 近1h` = 2,035ms ②`sqlite.node.ts:115-116` `Semaphore.make(1)` + `withPermits(1)` ⇒ **全进程所有 DB 操作共用 1 条连接串行**；`migration.ts:11` 另有一把全局锁 ③同一库内 **主线程 25.0s/步 vs 隔壁叶 225.4–270.1s/步（差 9–11 倍）** ⇒ 二者并未同时被同等拉慢 | **作为“唯一根因”被证伪**（否则两者应同速恶化）；**作为“放大器/次生串行点”未被证伪**，保留候选：单连接 + `part` 无 `time_created` 索引 + 15.5GB 库 ⇒ 任何全局扫描/聚合（实测 2.0–15.4s）在进程内等价于**全局停顿**；`-wal` 34.1MB ≫ 默认 autocheckpoint 阈值(≈4MB) ⇒ 存在长读快照挡住 checkpoint 的迹象（写入侧代价随 WAL 增长上升）。 |

> 说明：H-D 的「写入锁等待」本身**未直接实测**（本叶铁约束为只读，不允许写库）。已实测的是「读侧代价 + 结构串行性 + 对照差分」。

---

## §2 H-D sqlite 只读探针原始输出

连接串（**只读，防写入**）：`file:///C:/Users/jopsa/.local/share/opencode/opencode.db?mode=ro`（`sqlite3.connect(uri, uri=True, timeout=5)`）

```
db=C:\Users\jopsa/.local/share/opencode/opencode.db sizeGB=15.15 walMB=34.1
PRAGMA journal_mode = ('wal',)
PRAGMA page_size = (4096,)
PRAGMA page_count = (3970674,)
PRAGMA freelist_count = (0,)
PRAGMA cache_size = (-2000,)        # 探针新连接默认 2MB；应用侧 database.ts:30 设 -64000(=64MB)
PRAGMA busy_timeout = (5000,)
tables=['account','account_state','control_account','credential','data_migration','event','event_sequence','message','migration','part','permission','project','project_directory','session','session_context_epoch','session_input','session_message','session_share','todo','workspace']

session_recent5            ms=[4.21, 1.68, 1.47]        median_ms=1.68
part_recent20_len          ms=[52570.41, 15413.86, 12426.65]  median_ms=15413.86   # 全局 ORDER BY time_created 取 data
part_by_session_recent     ms=[5.54, 1.66, 1.77]        median_ms=1.77
count_part_1h              ms=[2421.91, 1949.47, 2035.36]     median_ms=2035.36

part indexes=['part_session_idx','part_message_id_id_idx','sqlite_autoindex_part_1']
   part_session_idx cols=['session_id']
   part_message_id_id_idx cols=['message_id','id']
   sqlite_autoindex_part_1 cols=['id']
message indexes=['message_session_time_created_id_idx','sqlite_autoindex_message_1']
   message_session_time_created_id_idx cols=['session_id','time_created','id']
session_message indexes=[... 'session_message_time_created_idx'(time_created), 'session_message_session_time_created_id_idx'(session_id,time_created,id), ...]

part max rowid=(429979)        # 429,979 行 / 15.15GB ⇒ 平均 ~36KB/行
session count=(1485)

hot_part_by_session  ms=[4.63, 3.34, 3.88]    median=3.88     # WHERE session_id=? ORDER BY time_created DESC LIMIT 200（含 data）
whole_part_orderby_time ms=[2599.43, 2448.33, 2898.97] median=2599.43
whole_msg_orderby_time  ms=[449.01, 103.93, 80.34]      median=103.93
```

**库文件（未查询前基线）**：`opencode.db` 15,502.1MB（mtime 2026-11-01 20:53:36）、`opencode.db-wal` **34.1MB**、`opencode.db-shm` 0；备用 `opencode-dev.db` 642.1MB（mtime 18:29:13）。

**判读**
1. 按会话取数（应用热路径）**极快**（1.7–3.9ms），不存在普遍性「大库读慢」。
2. `part` **没有 `time_created` 索引**（只有 `session_id` 与 `message_id,id`），任何跨会话按时间排序/聚合都退化为全表（2.6s 仅取 id，15.4s 取 payload，1h count 2.0s）。
3. WAL 34MB 长期高于默认 autocheckpoint（1000 页 ≈ 4MB）⇒ 存在长期存活读快照 / 频繁长读，checkpoint 被推迟；WAL 越大，写事务需维护的索引页越多。
4. `freelist_count = 0` ⇒ 页面碎片/空洞不是原因（排除「库膨胀导致空转」这一常见猜测）。

---

## §3 源码侧串行化线索（grep `file:line`）

| 位置 | 内容 | 含义 |
|---|---|---|
| `opencode/packages/core/src/database/sqlite.node.ts:115` | `const semaphore = yield* Semaphore.make(1)` | **进程内 DB 单许可信号量** |
| `opencode/packages/core/src/database/sqlite.node.ts:116` | `const acquirer = semaphore.withPermits(1)(Effect.succeed(connection))` | 所有查询/写入都必须先拿这 1 个许可 ⇒ **全进程单连接串行** |
| `opencode/packages/core/src/database/sqlite.node.ts:117-124` | `transactionAcquirer` = `semaphore.take(1)` + finalizer release | 事务独占同一许可 ⇒ 长事务/长读期间其它会话的 DB 操作排队 |
| `opencode/packages/core/src/database/sqlite.node.ts:151-159` | `new DatabaseSync(...)`；非只读时 `PRAGMA journal_mode = WAL` | 单 `DatabaseSync` 实例（同步 API，天然阻塞事件循环） |
| `opencode/packages/core/src/database/database.ts:27-32` | `WAL` / `synchronous = NORMAL` / `busy_timeout = 5000` / `cache_size = -64000` / `wal_checkpoint(PASSIVE)` | 写入无每笔 fsync（NORMAL+WAL）；但**写者等锁最长可阻塞 5s** |
| `opencode/packages/core/src/database/migration.ts:11` | `const lock = Semaphore.makeUnsafe(1)` | 迁移全局锁（仅启动路径，非稳态热点） |
| `opencode/packages/core/src/database/sqlite.bun.ts:121-122` | 同一 `Semaphore.make(1)` 形态 | bun 侧同构 |
| `opencode/packages/core/src/session/sql.ts:95-96` | `index("part_message_id_id_idx")`、`index("part_session_idx")` | **`part` 无 `time_created` 索引**（与 §2 实测吻合） |
| `opencode/packages/core/src/session/projector.ts:280-281,299-300,306-307,318-322` | 按 `message_id+session_id` / `id` 读写 `part`，`onConflictDoUpdate` 整列 `data` 覆盖 | 每次 part 更新**重写整条 JSON blob**（平均 36KB/行）；均为索引命中，但写放大可观 |

**结论**：串行性**在结构上成立**（进程内单许可 + 同步驱动的单连接）。因此「一次 2.0–15.4s 的全局查询」= 全进程 DB 停机，而非仅某会话变慢。但**已 grep 到的 core 内 part 读取全部带 session/message 过滤**，未发现 core 自身发起全局时间序扫描——该放大器的触发点可能在 core 之外（server/app/SDK 消费方未被审计）。

---

## §4 汇总

**被证伪的假设**
1. **H-A 模型/API 吞吐是瓶颈** —— 并发 12→16 零衰减（21s/21s）、总吞吐恒定 4.5–5.5 步/分、单步 25s ≫ 生成所需 3–11s、换 provider 不改善。
2. **H-B 上下文长度是瓶颈** —— 83k 用 270.1s，152k 用 225.4s（反向）。
3. **H-C 的「磁盘饱和」与「内存耗尽」两条支路** —— 磁盘队列 0–1、空闲率 95–99%；free 7415MB。
4. **H-D 作为「唯一串行根因」** —— 同库内主线程 25.0s/步 与隔壁叶 225–272s/步 差 9–11 倍，未同时恶化。

**仍未被证伪（保留为候选根因）**
1. **CPU 侧饱和/忙烧（H-C 剩余支路）** —— 4 个 opencode 进程各 108–146% CPU（聚合 ≈523%），total CPU 79–91%；但因果方向未定（可能是症状）。
2. **DB 单连接串行作为放大器（H-D 剩余支路）** —— 单许可 + 单 `DatabaseSync` + `part` 无 `time_created` 索引 + 15.5GB：任何全局扫描/聚合（实测 2.0–15.4s）即全进程 DB 停顿；WAL 34MB 提示长读/延迟 checkpoint。
3. **part 投影写放大（新增候选）** —— `projector.ts:318-322` 每次 part 更新整列覆盖 data（均 ~36KB/行），叠加单连接 ⇒ 流式输出期间写与读共用同一许可。

---

## §5 未闭合项（当前不可判定 + 缺哪个观测面）

| # | 不可判定项 | 缺的观测面 |
|---|---|---|
| 1 | CPU 那 ~5 核到底烧在哪（JSON 解析/序列化？SSE 扇出？事件投影？GC？） | 采样剖析器（`--cpu-prof` / 定期 stack 采样）或 CPU 火焰图；本叶未做 |
| 2 | H-D 的**写入侧**锁等待/写延迟是否显著 | 需要写库探针（`BEGIN IMMEDIATE` 持锁计时 / 写事务墙钟）——被只读约束禁止，须另案授权 |
| 3 | 是否存在 core 之外的全局 `part` 时间序扫描/聚合调用者 | 审计 `packages/server`、`packages/opencode`、SDK 消费方与前端加载路径（本叶只 grep 了 `core/src`） |
| 4 | dev 实例实际用的是 `opencode.db`(15.5GB) 还是 `opencode-dev.db`(642MB) | 需核侧配置/启动参数或 `lsof`-类句柄观测（本机无 lsof，未做）；当前仅按 mtime（20:53 活跃）推断为 `opencode.db` |
| 5 | WAL 34MB 背后的长读快照是谁持有 | 需 `PRAGMA wal_checkpoint` 返回的 (busy, log, checkpointed) 读数 + 活跃读句柄；本叶未取（避免对活跃库加压力） |
| 6 | 25.0s 与 225–272s 的会话间差异是否只是时段不同（不同负载窗口） | 需两会话**同一时间窗**内的并行步时采样（本叶受「禁并发压测」与时长约束未做） |
