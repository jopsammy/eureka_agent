# `terminal_txn` 建表与迁移方案（**计划稿，未落地**）

> 状态：`待 PL/人类裁`。本文件只评估与提案，**未改架构、未改 `ddl.sql`**。
> 日期：2026-11-15。

## 一、现状（只读事实）

| 项 | 事实 | 证据 |
|---|---|---|
| 建表位置 | `TerminalTxnStore.__init__` → `_ensure_schema()` 逐条 `CREATE TABLE IF NOT EXISTS` + `CREATE UNIQUE INDEX IF NOT EXISTS` | `modules/模块i_EurekaProkaryon/event/terminal_txn.py`（`_TXN_DDL` / `_ensure_schema`） |
| 幂等性 | 同一 DB 顺序打开 3 次：无错误、表结构一致、已有行保留（3 条） | `test_reports/f701a/tx/tx2/evidence/TX23B-RUN-01/**`（`facts.migration`） |
| 事务语义 | `_ensure_schema` 用 `BEGIN IMMEDIATE` + 逐条 `execute`（**不用 `executescript`**，避免隐式 COMMIT） | 同上（上一轮 R-3 修复） |
| 迁移版本 | **无**：`PRAGMA user_version = 0`，无 `schema_migrations` 表 | `facts.migration.has_user_version == 0` |
| 既有 schema 入口 | `EventStore.__init__(init_schema=True)` 执行 `ddl.sql + OUTBOX_DDL`（`executescript`）；无版本号、无迁移链 | `store.py:311-316`、`_read_ddl` |
| 启动守卫 | 只校验 `event` / `outbox` 与两个索引是否就绪（`EUREKA_NOT_READY`），**不含 `terminal_txn`** | `store.py` `_assert_ready` |

⇒ 结论：**仓库没有迁移机制**（DDL 是"create-if-not-exists 一次性脚本"）。因此按 PL 指示走"写计划 + 待裁"分支，不动架构。

## 二、风险（当前做法的代价）

| # | 风险 | 具体后果 |
|---|---|---|
| R1 | 无版本号 | 未来给 `terminal_txn` 加列（如 `running_at_accept`）时，旧库不会被升级（`IF NOT EXISTS` 不校验列）→ 运行期 `no such column` |
| R2 | 无回滚 | 表结构错误只能手工 `DROP TABLE`，且会丢控制记录（真相面 `event` 不受影响） |
| R3 | 建表时机隐式 | 首个构造 `TerminalTxnStore` 的调用点决定建表时刻；若两进程同时首启，需依赖 SQLite 锁（未压测） |
| R4 | 与 `ddl.sql` 双源 | `terminal_txn` 不在 canonical DDL 中 → 备份/迁移工具只懂 `ddl.sql` 时会漏表 |
| R5 | 启动守卫不覆盖 | `EventStore` 认为"就绪"时，`terminal_txn` 可能缺席（旧库）→ 首次 TX 调用才建 |

## 三、方案对比（供裁）

| 方案 | 内容 | 工作量 | 风险 | 建议 |
|---|---|---|---|---|
| **A 保持现状 + 文档** | 仅把 R1–R5 写进契约/运维说明 | 0 | 加列时仍会静默失败 | 不推荐（只延后） |
| **B 最小版本化迁移（推荐）** | 在 `store.py` 初始化末尾加：`PRAGMA user_version` 读版本 → 若 `< 1` 执行 `terminal_txn` 幂等 DDL → `PRAGMA user_version = 1`；`TerminalTxnStore._ensure_schema` 保留为兜底（幂等） | 小（~30 行，单点） | 触及 `store.py` 初始化路径（属架构边缘）→ **需人类/PL 批准** | **推荐** |
| **C 并入 `ddl.sql`** | 把 `terminal_txn` DDL 移入 canonical `ddl.sql`，删模块内 DDL | 中 | `ddl.sql` 只在 `init_schema=True` 跑；旧库不会自动补 → 仍需 B 的版本步骤；且扩大 `ddl.sql` 语义范围（event store 变成含终端事务） | 可与 B 组合，不单独用 |
| **D 完整迁移框架**（`schema_migrations` 表 + 有序脚本 + 回滚） | 新架构 | 大 | 超出 TX-2 范围，影响全体 event store 使用者 | 不建议本轮 |

## 四、推荐方案 B 的最小设计（**未实现**）

```python
# store.py（示意，未写入）
TERMINAL_TXN_MIGRATION_VERSION = 1

def _migrate_terminal_txn(conn) -> None:
    version = int(conn.execute("PRAGMA user_version").fetchone()[0])
    if version >= TERMINAL_TXN_MIGRATION_VERSION:
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        for stmt in TERMINAL_TXN_DDL.split(";"):   # 与 terminal_txn.py 共源
            if stmt.strip():
                conn.execute(stmt)
        conn.execute(f"PRAGMA user_version = {TERMINAL_TXN_MIGRATION_VERSION}")
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
```

- **共源**：`_TXN_DDL` 由 `terminal_txn.py` 导出（单点），`store.py` 引用，避免双源。
- **幂等**：`IF NOT EXISTS` + 版本号短路；重复执行不报错（现状已证 3 次打开幂等）。
- **回滚**：`PRAGMA user_version = 0` + `DROP TABLE terminal_txn`（控制面数据丢弃；`event` 真相面不受影响）；必须写"回滚丢控制记录"的告知。
- **启动守卫**：可选在 `_assert_ready` 增加 `terminal_txn` 存在性检查（若加，旧库首次启动会失败 → 必须先跑迁移；建议**只在 `init_schema=True` 路径检查**）。

## 五、验收（若批准执行）

1. 旧库（无 `terminal_txn`、`user_version=0`）打开 → 自动建表 + 版本置 1；
2. 再次打开 → 不重复执行（版本短路），数据保留；
3. 迁移中途崩溃（复用本轮 trace_callback 注入）→ 无半写表结构（DDL 在事务内）+ 版本不前进；
4. 回滚脚本可执行且取证；
5. 全量回归不降（当前基线 319 passed）。

## 六、本轮结论

- **迁移：`未落地（计划稿）`**；当前为"模块内幂等建表 + 无版本号"。
- **不宣称**：迁移已完成 / 可回滚 / 与 `ddl.sql` 同源。
- 待 PL/人类裁决：是否批准方案 B（触及 `store.py` 初始化 = 架构边缘），或先接受 R1–R5 风险并登记。

---

## 七、独立复核反馈（叶 F，2026-11-15）与修订

| # | 复核意见 | 处置 |
|---|---|---|
| F-1 | "无迁移机制"应准确表述为 **"无版本化迁移"**（`user_version=0`、无 `schema_migrations`）；`terminal_txn` 表本身**已**由模块幂等建出（3 次打开行数 1/2/3，结构稳定） | 已采纳；§一/§六 措辞按此理解 |
| F-2 | 计划**遗漏** `EventStore(init_schema=True)` 的 `executescript` **隐式 COMMIT / 非原子**语义（迁移若并入该路径，崩溃可能留下部分 DDL） | 已登记为 R6（见下）；方案 B 明确用 `BEGIN IMMEDIATE` + 逐条 `execute`，不得用 `executescript` |
| F-3 | `TerminalTxnStore._ensure_schema` **每次构造**都 `BEGIN IMMEDIATE`（读路径也取写锁；并发首启/只读库有副作用） | **已修**：先只读查 `sqlite_master`，表存在即返回（`terminal_txn.py::_ensure_schema`）；不存在才进写事务 |
| F-4 | R1「未来加列静默失败」属**推断**，未实测 | 标注为"推断（未实测）"，不当作已证明风险 |
| F-5 | `wal_size>0` **不能**作为"未提交帧"证据（可能来自先前已提交的 `mark_pending`；同点实测可为 0） | 已从崩溃判据移除；改用 `in_transaction=True` + `conn.total_changes`（p1≥1、p2≥2）+ 崩溃后**直读三表** |

### 7.1 新增风险登记

| # | 风险 | 说明 |
|---|---|---|
| R6 | `init_schema` 路径的 `executescript` 非原子 | 若把 `terminal_txn` DDL 塞进 `ddl.sql`，中途崩溃可能留下部分 DDL（部分表/索引已建）；方案 B 必须绕开该路径 |
| **R7** | **快路径"只判表存在"会静默放过缺索引的旧库** | 复核叶 F 实测：表在但 `terminal_txn_session_key` 缺失时，**旧路径会修复、只判表的快路径不修复**（`new=false / old=true`）。已修：快路径改为「表 **且** 必需唯一索引」都齐备才跳过；并加回归 `test_schema_self_heals_missing_unique_index` |

### 7.2 状态（复核后）

- 迁移仍 **`未落地`**；本文件为计划稿，等 PL/人类裁。
- 已改代码 1 处：`_ensure_schema` 快路径（**表 + 唯一索引**都齐备才跳过；否则进写事务用 `IF NOT EXISTS` 自愈）。
  - 语义等价性：**已恢复**"缺索引自愈"（R7 修复 + 回归测试），不再与旧路径有行为差异；
  - 可观测收益：省掉每次构造的 `BEGIN IMMEDIATE`（写锁），只读库上构造不再需要写锁；**但**"只读库上构造成功"在旧路径同样成立（`IF NOT EXISTS` 是 no-op），故此项**不算功能改善**，仅减少锁竞争。
- 仍未证：并发首启双进程同时判"缺失"→ 两者都进 DDL；`BEGIN IMMEDIATE` 串行 + `IF NOT EXISTS` 理论安全，但**未压测**（列为待测，不作已证明）。
