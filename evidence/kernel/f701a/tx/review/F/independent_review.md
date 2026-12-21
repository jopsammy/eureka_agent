# 外置独立复核记录 —— 叶 F 自建探针与证据

> 触发：G0-zero-mask-meta-discipline-ritual（叶：自建产物/独立依赖 → 请求独立复核）+ 用户指令
> 「自写指标/脚本/证据必须外置独立复核」。被复核对象 = 叶 F 的 `probe_f.py` 与其两跑证据，
> **不是**产品代码本身。

## 台账（rules-7-a §四 最小回填）

| 字段 | 值 |
|---|---|
| `subagent_type` | `general`（只读复核，无写权） |
| `description` | 独立复核 F 探针 |
| `actual_agent_id` | `ses_e211030a4ffettZGEiloqciace` |
| `source` | task 工具返回结果中的 `task_id` 字段（由拉起方逐字捕获） |
| `purpose` | 独立核对 F2/F3/F4 探针是否复用被复核 oracle、RED 是否可红、facts 是否支持结论、器械自检是否充分、证据/环境残余 |
| `second_location` | 本文件 `review/F/independent_review.md` |
| `status` | 已完成（仅记录，不续接） |
| `task_id_used` | 新建（首次拉起） |
| `previous_task_id` | — |

## 被绑定的源码版本（复核者读到并计算的哈希）

| 文件 | sha256 |
|---|---|
| `review/F/probe_f.py` | `dd69bb9c4cef5c22c7c1db6763136fe6c5050360a61ac3e13c921b57a88304d2` |
| `review/F/f5_write_surface.py` | `232d425a31642eda1a19908252eb2334536441848ae561bb205d47c6e4c2cbb0` |

> 复核时点：2026-11-15 19:2x（本地）。复核者**未写任何文件**、未起 dev/核/桥、未按名杀进程。
> 本文件由叶 F（主线程侧）转写落盘；复核者原文见 task 会话 `ses_e211030a4ffettZGEiloqciace`。

## 复核者结论（结构化摘录，未改写结论）

**独立结论：PASS（限定范围）** —— 就「F2 崩溃真实性 / F3 迁移如实性 / F4 非恒真」三项目标，
facts 经独立反推成立：73/73 GREEN 谓词成立、5/5 RED 谓词为假、`facts_digest` 与产品文件哈希可复算、
两跑稳定投影一致；**未复用 TX23B 脚本的 oracle**（反而与其 `wal_size>0` 判据相左）。

### A. 是否复用 TX23B oracle —— 否

- `probe_f.py:37-49` 仅 import 标准库；`:51-59` 仅 import 产品模块；无 `run_tx2*` / evidence 读取。
- 判据面不同；关键反证：TX23B `run_tx2_3b_dbtxn.py:260` 断言 `wal_size > 0`，而 `probe_f.py:603-606`
  明确拒绝把 `wal_size>0` 当崩溃证据。**oracle 相反**。复用的只是注入手法（set_trace + os._exit + marker + 对照）。

### B. RED 可红 / GREEN 非恒真 —— 是，但有 D-T1 残余

- 5/5 RED 谓词在 facts 下均为 False（必炸）；GREEN 是同一 facts 上的相反期望，非自证。
- **D-T1 残余**：RED 是「每检查一条」而非「每条断言一条」；`rc` / `pid` / `in_transaction` /
  `seen_*_rows` / `has_schema_migrations` / `schema_stable` 等没有独立反事实，只靠运行内对照
  （post_commit 的 `in_transaction=false`、graceful 标记、p1 vs p2 的 seen 行数互异）补偿。
- `r1b` 的 GREEN 4/5 失败正是被移除的 `wal_size>0` 断言；`r1` 是 import 路径故障（`parents[5]` 笔误）。
  两次失败证据保留，**未用于任何结论**；最终版本 `r1c`/`r2` 两跑 PASS。

### C. F2 崩溃真实性 —— 成立，但语义必须限定

核对两跑 facts：`rc=31`、`graceful=false`（graceful 对照 `true`）、marker pid 匹配、
`in_transaction=true`、p1 `seen_event=1/seq=0`、p2 `seen_event=1/seq=1/outbox=0`、崩溃后三表 0、
`terminal_txn` 恰 1 条 `terminal_pending`、post_commit 对照 `in_transaction=false`/`wal_size=57712`。

**必须限定**：只能称「崩溃发生在未提交事务内，且无已提交半写残留」；**不得**称「WAL 未提交帧已被回滚/恢复」。
理由：`after 三表全 0` 由**新连接**读取，WAL 隔离使其**本来**就看不到未提交数据；
该观测不能区分「SQLite 恢复并丢弃未提交帧」与「帧压根未写出」。

### D. `wal_size=0` 与 TX23B `wal_size=8272` —— 后者是过度解读

- WAL 模式下未提交页**可能**留在 WAL，也可能**根本没有写出**（页缓存）。本探针事务只写 1–2 行，
  `_setup` 关闭最后连接后 WAL 已 checkpoint 删除（facts `before.wal_before_open.exists=false`），
  子进程重开后 WAL 从 0 开始 → 实测 `wal_size=0`。
- TX23B 的 `8272` 很可能来自**子进程内先前已 COMMIT 的 `mark_pending`**（`run_tx2_3b_dbtxn.py:77`），
  而不是 in-flight 未提交帧。**以 `wal_size>0` 证明「WAL 里有未提交帧」不成立。**

**仍未覆盖的窗口（复核者列 ≥5 条）**：
1. 未提交帧已溢写/落盘后再崩溃（大事务 / cache_spill / 页缓存压力）→ 才能真正验证 recovery 丢弃；
2. 提交瞬间崩溃（COMMIT 帧写出前后、返回前、fsync 前后）；post_commit 是 `store.terminal()` 返回后才死；
3. 掉电/整机崩溃（非进程死亡）；
4. 并发读者 / 第二连接在事务进行中读取（WAL 快照隔离）；
5. `TerminalTxnStore._ensure_schema` 的 `BEGIN IMMEDIATE` 窗口（子进程不构造 TerminalTxnStore）。

### E. F3 —— 支持「无版本化迁移机制 / 迁移方案未实现」；「未落地」需防误读

- 支持：`user_version=0`、无 `schema_migrations`、3 次顺序打开 `[1,2,3]` 行且 `errors=[]`、schema 稳定；
  模块 `_TXN_DDL` 含 `IF NOT EXISTS`，`sqlite_master` 规范化掉该子句（唯一来源 `terminal_txn.py:53`）。
- **夸大风险**：「未落地」若读成「表没建/不可用」= 错（facts `has_terminal_txn=true`）。准确表述 =
  「迁移方案未实现；表由模块内幂等 DDL 建」。
- **遗漏**（复核者指出）：
  1. `EventStore.__init__` 的 `executescript` 语义（隐式 COMMIT、非原子脚本；`store.py:311-317`）未被检验；
  2. `_ensure_schema` 每次构造都 `BEGIN IMMEDIATE`（`terminal_txn.py:130-144`）→ 只读库 / 并发首启 /
     已有事务中可能 `SQLITE_BUSY` 或 "cannot start a transaction within a transaction"；3 次顺序打开未覆盖；
  3. `_assert_ready` 只查 `event` / `outbox` + 两索引（`store.py:105-108,347-370`），**不含 `terminal_txn`**；
  4. 未测 schema 演进（旧库缺列 → 重开），故 R1 的「运行期 no such column」仍是推断不是实测；
  5. `[1,2,3]` 是「每开一次插一行 request」的结果，是数据保留证据，不是「迁移幂等」的强证据。

### F. F4 三消融 —— 真翻转，未发现假红

- A：半写库 `event=1/sequence=0/outbox=0` → 「三表全 0」必失败；GREEN 与真实崩溃库 `0/0/0` 对照。
  注意：合成半写证的是**判据区分力**，不是产品会产生半写（任务要求如此构造）。
- B：`adopts=[1,0]`、`states=[confirmed,confirmed]`、`counts=[1,1]`。语义偏弱：第二次不 adopt 是
  「行已 confirmed、不在 `recover` 扫描集（`terminal_txn.py:647-662`）」，**不是并发幂等**；并发 recover 未测。
- C：`baseline=1`、去索引后 `count=2`、恢复索引后重插 `IntegrityError`、`guard_ok_after_restore=true`。
  潜在「恰好红」（若插入失败则 `None==1` 也抛 AssertionError）已被 GREEN 的 `count==2` 排除；
  但**未反证**「索引缺失时启动守卫会失败」。

### G. 器械自检 —— 基本够，不充分

已具备：tempdir 真建库、独立 sqlite3 复读、`store_view` 第二通道、marker pid 匹配（复核者独立复算）、
graceful 双向对照、post_commit 负/正对照、p1 vs p2 seen 行数互异、before/before_read 双基线。

缺口：原始 DB 被 `finally` 删除（事后只能依赖 facts JSON）；子进程 stderr 被 `DEVNULL`；
graceful 事后状态未断言（facts 实际 `event=1/seq=1/outbox=1`）；无 `PRAGMA integrity_check`；
探针自身未哈希进 facts；digest 排除了 `wal_size`（恰是争议字段）。

### H. 环境/证据残余

- 仓库无 git HEAD（`git rev-parse HEAD` 失败、status 全 `??`）→ 只能靠 facts 的 `module_sha256` 钉产品源码；
  复核者独立复算 5 个哈希与 facts 一致。探针自身未绑版本（本文件补绑 `dd69bb9c…`）。
- 两跑 `facts_digest = sha256:76cc233a90df790012e97159659dd5255794893c82f910e80e965485a2c5c018`（复核者独立复算一致）。
- adapter：`F-PROBE-03/04` 均 PASS / exit 0 / wall 1.553s、2.099s / limit 120s；`orphans=[]`；
  `creationflags=134217728`（无窗）；`avail≈10.5GB`。但 adapter 的 PASS 只是「脚本 exit 0」，
  语义不独立 —— 语义必须由 facts 反推（已做）。

## 叶 F 对保留意见的吸收

- **采纳并写入 VERDICT**：F2 限定语义、TX23B `wal_size` 过度解读、F3 防误读与四条遗漏、
  F4-B 语义（扫描集 ≠ 并发幂等）、F4-C 未反证守卫失败、证据留存缺口、无 git HEAD。
- **不改最终探针源码**：保持 `r1c`/`r2` 证据与 `dd69bb9c…` 源码绑定（已复核）。
  上述缺口作为「残余 / 未覆盖窗口」显式列出，不静默。
