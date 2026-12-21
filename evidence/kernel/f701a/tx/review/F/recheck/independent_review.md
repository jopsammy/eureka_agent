# 外置独立复核记录（定点复核 C-1/C-2）—— 叶 F 自建探针与证据

> 触发：G0（叶：自建产物 → 独立复核）+ 用户指令「自写指标/脚本/证据必须外置独立复核」。
> 被复核对象 = 叶 F 的 `recheck/probe_c2.py`、两跑证据与 C-1 对 RUN-03/04 的解读；**不是**产品本身。

## 台账（rules-7-a §四）

| 字段 | 值 |
|---|---|
| `subagent_type` | `general`（只读复核，无写权） |
| `description` | 复核 C-1/C-2 证据 |
| `actual_agent_id` | `ses_e2106693effetXNoV4tm0rXA9D` |
| `source` | task 工具返回结果中的 `task_id`（由拉起方逐字捕获） |
| `purpose` | 独立核对 RUN-03/04 事实、total_changes 语义、C-2 四项行为、缺索引回归、TOCTOU、计划书 §七 |
| `second_location` | 本文件 |
| `status` | 已完成（仅记录，不续接） |
| `previous_task_id` | `ses_e211030a4ffettZGEiloqciace`（上一轮 F 探针复核；不同对象） |

## 被绑定的源码/探针哈希（复核者读到并复算）

| 文件 | sha256 |
|---|---|
| `recheck/probe_c2.py` | `daa7fd0d3758d83593640fbe6a6b2bf7440d68589d6db161b1b90636fe747f73` |
| `modules/.../event/terminal_txn.py` | `545d24af6fc2e1ec1b964dd38ce9ee14f5b4940455a25a84ca330d9a4664d014` |
| `modules/.../event/store.py` | `0336ffebba1729ba97374d0c2257eb7175ab1eb1086760b19e87c7bd2afc4927` |
| `tx2/run_tx2_3b_dbtxn.py` | `d6bbad2cb5b3d4bd960980fd629f9b815c930c25507c95f90d760a294406de93` |

## 复核者结论（结构化摘录，结论未改写）

### A. C-1 实际值与「事务中途崩溃」是否成立

- RUN-03/04 两跑：p1 `rc=31`、`graceful=false`、`in_transaction=true`、`total_changes=2`、`journal_mode=wal`、`wal_size=8272`；
  p2 `total_changes=3`、tag=`before_outbox_insert`。
- `after_crash` **字段只有** `event_count/terminal_count/seqs/txn_state` = `0/0/[]/terminal_pending`；
  **没有 outbox**；`seqs` 来自 `event` 表投影（`store.py:616-625`），**不是 event_sequence 直读**。
  `before` 是脚本硬编码常量（`run_tx2_3b_dbtxn.py:149`），非实测。
- `final` 两跑均 `confirmed / terminal_count=1 / seqs=[0] / terminal_rows=1`；recover 1/2/3 = `needs_token=1 / committed=1 / scanned=0`。
- **主结论仍成立**（`in_transaction` + `os._exit(31)` + 无 graceful + 重开后半写事件为 0）。
- **缺两条证据**：① `after_crash` 无 outbox 计数；② 无 `event_sequence` 直读。⇒ **「崩溃后直读三表」不成立**。

### B. `total_changes` 语义

- 是**连接累计**（跨事务），不是事务内计数。
- 子进程同一连接的序列：`_ensure_schema`（新快路径只 SELECT，0 变更）→ `mark_pending` UPDATE（1 行，**已提交**）→ `terminal()/append()`：`BEGIN IMMEDIATE` → `INSERT event`（+1）→ `INSERT event_sequence`（+1）→ `INSERT outbox`。
- 故 **p1=2 = 1（已提交 mark_pending）+1（未提交 event）**；**p2=3 = 1+2（event+sequence）**；相对 1/2 的 +1 即已提交的 `mark_pending`。
- `run_tx2_3b_dbtxn.py:89` 注释「事务内已变更行数」命名错误；`>=1/>=2` 断言可被已提交基线单独满足，**偏弱**。
- 更严格写法：`mark_pending` 后存 `base=total_changes`，marker 记 `delta=total_changes-base` 并断言 p1 `==1`、p2 `==2`；或在 `os._exit` 前于同连接同事务内直接 `SELECT COUNT(*)` 三表。

### C. C-2 四项 + trace 器械 + 只读语义

- 四项事实真实（两跑 digest 均 `sha256:c29726db…c5c41e`，复核者独立复算一致）：
  新库 `begin=1/create=3` + 表/两索引；已有表两次 `begin=0/0、create=0`，schema 稳定、行数 1→1；
  只读 `attrib` 含 `R`、`os_access_writable=false`，新路径 `constructed, begin=0`、旧路径 `old-path-ok, begin=1`；
  表缺失+只读：两路径都 `attempt to write a readonly database`；
  20 次：`errors=[]`、`begin_counts` 全 0、行数/结构稳定。
- **trace 器械有效**：同一计数器能出 0（快路径）与 1（新库/旧路径），`create=3` 证明 CREATE 计数也活。
- **「只读语义改善」被夸大**：表+索引已存在时旧路径也成功（`IF NOT EXISTS` 全是 no-op，不写页）；差别只是旧路径取 `BEGIN IMMEDIATE`（写事务/写锁），新路径只 SELECT。准确表述 = **消除每次构造的写事务**；「只读/无写锁环境下的可用性优势」本次未测。
- 措辞不实：脚本注释说「chmod + attrib +R」，实际只 `chmod` 再**读** attrib（效果等价，但描述应改）。
- 「20 次无锁错误」仅**顺序**覆盖，未触发并发锁竞争。

### D. 缺索引场景 = 新风险（回归）

- 表存在、`terminal_txn_session_key` 缺失时：**新快路径不修复**（`new_path_restored_index=false`）；**旧路径修复**（`old_path_restored_index=true`）。
- 旧实现每次构造重跑 `_TXN_DDL`（含 `CREATE UNIQUE INDEX IF NOT EXISTS`），因此「索引被删/旧版本缺索引」会自愈；新快路径把这自愈关掉。
- **严重性中高（静默）**：`_assert_ready` 的必需索引只有 `event_aggregate_seq_uidx / event_session_terminal_once`（`store.py:105-108`），**不覆盖 terminal_txn**，无任何守卫报警。
- 最小修复方向：快路径前置改为「表 **且** 必需索引（必要时列/版本）齐备」，任一缺失落到 DDL 路径；或按计划书方案 B 用 `user_version` 做版本门。

### E. TOCTOU

- 两进程同时判「表不存在」→ 都进 DDL：`BEGIN IMMEDIATE` 串行化 + `IF NOT EXISTS` no-op + DDL 在事务内 → **安全**，无「双建/半建」TOCTOU。
- **真正的漏洞不是 TOCTOU，而是「存在性判断 ≠ 一致性判断」**：表存在但索引缺失/旧 schema 时，快路径直接返回，静默留下不完整 schema（可写库旧路径会补齐；只读库旧路径会显式失败，快路径则静默成功——fail-open 味道）。

### F. 测试缺陷 / 证据缺口

- D-T1：`total_changes >=` 偏弱；`before` 硬编码；**`check_missing_index` 的 GREEN 把「新快路径不修复索引」写成期望值**——该 GREEN 是「按实现写断言」，修好后反而会红（应改为「已知缺陷/待裁决」口径）；「20 次无锁错误」措辞过强。
- D-T2：`_old_path_trace` 是**按 `_TXN_DDL` 手写的旧路径复刻**，不是历史产物本体；证据应显式标注「参照通道 = 复刻」。
- D-T3：只读 fixture 有效（表缺失场景两路径都报 readonly，证明 R 位真挡写）。
- **复核者的一处误归因（不采纳）**：其称 `c2_r1` 是 `UnicodeEncodeError: gbk '\u0123'`；实际 `c2_r1/C2-PROBE-01/stderr.log` 为 `ModuleNotFoundError: No module named 'ģ��i_EurekaProkaryon'`（探针 `parents[4]` 路径笔误；中文只是 GBK 控制台渲染）。按 popper-sword 归因二次验证，此条不计入。
- D-T5：`instrument_self_check.wal_evidence_required` 仍为 `true`（`run_tx2_3b_dbtxn.py:389`），而 `wal_size` 已从判据移除——**陈旧元数据**。
- 证据缺口：C-1 无 outbox / event_sequence 直读；C-2 无并发双进程构造（TOCTOU 仅推断）、无「表存在但缺列/旧 schema」、无「只读且索引缺失」组合（该组合最能暴露 D 的静默性）。

### G. 计划书 §七

- 已吸收 F-1（无版本化）、F-2→R6（`executescript` 非原子）、F-3（快路径）、F-4（R1 推断）、F-5（wal 判据移除）。
- **两处新的夸大/遗漏**：① §7.2 写「不改变建表语义」——被 C-2 缺索引证据推翻，应登记新风险（建议 R7）；② §七 F-5 写「崩溃后直读三表」——实际 `after_crash` 无 outbox，`seqs` 是 event 投影；③ 重复了「p1≥1、p2≥2」的弱口径。

## 复核者独立结论

- **C-1 = PASS（带保留）**：主结论由 facts 支撑、两跑 digest 一致、RED/GREEN 独立复算成立；保留：无 outbox/event_sequence 直读、`total_changes` 偏弱、`before` 硬编码、`wal_evidence_required` 陈旧。
- **C-2 四项观测 = PASS；C-2 变更评估 = FAIL**：快路径不修复缺失索引 = 本轮引入的**静默 schema 漂移回归**（中高）；`check_missing_index` 的 GREEN 口径需改；只读改善须收窄；旧路径对照是复刻；20 次仅顺序。
- 不给产品红/绿，不宣称契约冻结/TX 闭合；未写任何文件。

## 叶 F 对保留意见的吸收

- 采纳：C-1 的 outbox/event_sequence 证据缺口；`total_changes` 连接累计与弱断言；`before` 硬编码；stale `wal_evidence_required`；
  「只读语义改善」收窄为「消除写事务」；缺索引回归 = 新风险；计划书 §7.2/§七 需更正。
- 不采纳：复核者关于 `c2_r1` 的 `UnicodeEncodeError` 归因（实际为路径笔误，证据见上）。
- 不改最终探针源码：保持 `c2_r1c/c2_r2` 证据与 `daa7fd0d…` 绑定；回归风险写入 VERDICT 并建议上游修复。
