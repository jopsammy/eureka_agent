# 外置独立复核记录（终核 G-1/G-2）—— 叶 F 自建探针与证据

> 触发：G0（叶：自建产物 → 独立复核）+ 用户指令「自写指标/脚本/证据必须外置独立复核」。
> 被复核对象 = 叶 F 的 `final/probe_g2.py`、两跑证据、以及 G-1 对 RUN-05/06 的解读；**不是**产品本身。

## 台账（rules-7-a §四）

| 字段 | 值 |
|---|---|
| `subagent_type` | `general`（只读复核，无写权） |
| `description` | 复核终核 G-1/G-2 |
| `actual_agent_id` | `ses_e20ff84f2ffe43iL0gDDHBa4Fa` |
| `source` | task 工具返回结果中的 `task_id`（由拉起方逐字捕获） |
| `purpose` | 独立核对 RUN-05/06、R7 自愈、暖快路径、只读、怪态、残余、回归测试可红性 |
| `second_location` | 本文件 |
| `status` | 已完成（仅记录，不续接） |
| `previous_task_id` | `ses_e2106693effetXNoV4tm0rXA9D`（上轮 C-1/C-2 复核；不同对象） |

## 被绑定的源码/探针哈希（复核者复算一致）

| 文件 | sha256 |
|---|---|
| `final/probe_g2.py` | `f2707b805df900ea483fdd86563035ea258fe20ec723654c1f5d431d249cf2c9` |
| `modules/.../event/terminal_txn.py` | `db735d82406b2d4eaaf558d9c48b85920b2d35fce1d47efbc7fade319d948232` |
| `modules/.../event/store.py` | `0336ffebba1729ba97374d0c2257eb7175ab1eb1086760b19e87c7bd2afc4927` |

## 复核者结论（结构化摘录，结论未改写）

### A. G-1 事实

- `before` 是崩溃前对父进程 `EventStore` 的**真实读库**（`run_tx2_3b_dbtxn.py:150-159`），非硬编码；
  值 `event=0 / terminal=0 / seqs=[] / outbox=0 / event_sequence_rows=[]`（RUN-05/06）。
- **但 `before` 在 check 中从未被断言**（`run_tx2_3b_dbtxn.py:271-325` 不引用 `f["before"]`）；新 tempdir 下 0 值鉴别力低。
- `delta_changes` p1=1、p2=2（两跑）；`in_transaction=true`、rc=31、graceful=false；两跑 digest 均 `sha256:7bb203…af31b`（独立复算逐字吻合）。
- `after_crash` = event 0 / terminal 0 / outbox_count 0 / event_sequence_rows []，来自**崩溃后新开连接**的直读（`:172,175-186`；event_sequence 直查 `:182-185`）。
- `final` = `confirmed / count=1 / seqs=[0] / terminal_rows=1`；recover 1/2/3 = needs_token=1 / committed=1 / scanned=0。

### B. G-1 结论与缺口

- **成立**：`BEGIN IMMEDIATE` → event/event_sequence/outbox 同事务 → COMMIT（`store.py:394,468-518,520`）；`os._exit(31)` 不 COMMIT/不 finally；`in_transaction=True` + `delta=1/2` + 崩溃后新连接直读全 0 三者合证「事务中途崩溃 + 未提交不持久」。
- 缺口/降级：① `before` 未断言；② `outbox_count` 是 `EventStore` 方法（新建连接，非独立 sqlite 连接，但已与死进程隔离，可接受）；③ 子进程直接调 `store.terminal`（`:111`）**绕过 `TerminalTxnStore.commit`**，本 case 只覆盖**真相面写原子性**，不覆盖控制记录 commit 的多事务窗口（后者由 `test_terminal_txn.py:405-428` 补）。

### C. G-2 覆盖与器械

- 五项真实覆盖：自愈 `probe_g2.py:227-243`、暖快路径 `:246-258`、只读 `:261-292`、缺表怪态 `:295-316`、缺 state 索引残余 `:319-336`；check `:342-408`。
- trace 有效：自愈 `begin=1`（器械确实录到构造期 BEGIN）；暖路径 `begin=0/create=0/select=2/in_transaction_after=false` ⇒ 「暖路径不取写锁」成立。
- 注意 `create` 计入 `CREATE TABLE IF NOT EXISTS` 空操作（自愈 `create=3`），单靠 `create>=1` 偏弱；真正 oracle 是独立 `sqlite_master` 直读的 `index_present_after`。
- 两跑 digest 均 `sha256:b18ab3…ab25c`；probe/产品 SHA 与当前文件逐字匹配。

### D. R7 关闭与残余

- **R7 关闭**：DROP 唯一索引 → 构造 → `index_present_after=true`、`row_count_after=1`（独立 `mode=ro` 打开 artifact 复核：两个索引均在、rows=1）。
- **残余（低危，非 HARD）**：缺非唯一 `terminal_txn_state` 索引时，快路径不修复（`state_index_after_new=false`），旧路径修复（`true`）。仅影响 `WHERE state IN` 查询性能，不影响正确性；且 R7 之前就未覆盖，非本次引入。
- **「缺表但索引在」不可能**：对缺失表建索引 → `OperationalError: no such table: main.terminal_txn`；索引不能脱离表存在。
- **只读 + 缺唯一索引 → 显式失败**（`attempt to write a readonly database`），不是静默成功；只读全齐 → 构造成功且 `begin=0`。

### E. 新问题（按严重性）

- **未发现 HARD**。非 HARD 残余：
  1. 索引存在性**只按名判**（`terminal_txn.py:138-140`），同名但非 UNIQUE/列不同的索引会被误判为就绪；app 层 `SELECT`+`BEGIN IMMEDIATE` 仍兜底唯一性，风险低。
  2. **旧 schema 缺列不会被修**：快路径跳过、慢路径只 `CREATE TABLE IF NOT EXISTS` 不做 ALTER；`user_version=0` → 将来加列需手工迁移（既有限制）。
  3. **TOCTOU**：读检查与 `BEGIN IMMEDIATE` 非原子（`:135-144`）；并发 DROP 落在窗口内可致本连接无索引继续运行；`IF NOT EXISTS` 使重复修复无害，低风险。
  4. 只读失败抛裸 `OperationalError` 而非语义化 `EventStoreError/TxnError`。
  5. 探针 `_seed` 用 `_TXN_DDL.split(";")`（测试侧脆弱）；未覆盖并发构造。

### F. 新增回归测试可红性

- `test_schema_self_heals_missing_unique_index`（`test_terminal_txn.py:289-310`）：fixture 已建索引 → 另一连接 DROP 并断言缺失 → 新构造 `TerminalTxnStore` → 断言索引存在。
- **能真红**：若快路径退化为「只判表」，会在 `terminal_txn.py:141-142` 提前 return，索引保持缺失，`:306-308` 断言失败。
- 弱点：只按名断言存在，不校验 UNIQUE/列；未钉暖路径性能（由 G-2 warm 探针单独覆盖）。

### G. 测试缺陷（D-T1..D-T5）

- D-T1：RED 都是对**同一批 facts 的反事实断言**，不是独立 pre-fix 运行；`non_tautological` 标志实为「全红且全绿」，命名过度；`check_state_index_residual` 的 GREEN 把残余当预期（characterization，修好会转红）。
- D-T2：trace 对 BEGIN 有效；`create` 计入空操作（已由索引直读兜底）。
- D-T3：tempdir 隔离好；只读用 chmod/attrib 模拟，非真只读挂载；`_seed` 按 `;` 切 DDL 脆弱。
- D-T4：单线程确定性、有代码级墙（90s / 30-120s），无 sleep 轮询；未覆盖并发 self-heal。
- D-T5：硬编码索引名与 11 列 INSERT；产品改名/加列会误判或崩。

## 复核者独立结论

- **G-1 = PASS（证据充分性；非产品红/绿）**：主结论由两跑 `in_transaction` + `delta_changes` + 崩溃后新连接直读 + 同 digest 支撑。保留：`before` 未断言；本 case 绕过 `TerminalTxnStore.commit`。
- **G-2 = PASS（证据充分性）**：R7 唯一索引自愈、暖路径零写事务、只读全齐可构造/缺索引显式失败、缺表+索引不可能，均有独立可复算证据；两跑同 digest。保留：非唯一 state 索引残余（低危）、只读失败非语义化、索引仅按名判、异常路径未断言 rollback。
- **未发现 HARD**；均为非 HARD 残余。
- 未给产品红/绿，不宣称契约冻结/TX 闭合；未写任何文件。

## 叶 F 的采纳

- 采纳：`before` 未断言；绕过 `TerminalTxnStore.commit` 的覆盖边界；state 索引残余低危但应登记（建议 R7b 或快路径同时检查两个索引）；索引按名判、旧 schema 缺列、TOCTOU 低危、裸 `OperationalError`、D-T1/3/5 残余。
- 不修改最终探针（保持 `g2_r1/g2_r2` 与 `f2707b…` 绑定）；残余写入 VERDICT 终核段，不静默。
- 附：叶 F 已用 F40 入口单独跑新增回归测试 `G2-PYTEST-01` → PASS（exit 0，1.571s）；该次证据在 `final/evidence/g2_pytest/**`，未改产品。
