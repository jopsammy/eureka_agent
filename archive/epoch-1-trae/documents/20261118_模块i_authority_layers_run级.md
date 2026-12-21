---
timestamp: "2026-11-18 15:05:00"
issue_id: "模块i-20261118-05"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/contracts/authority_layers.md"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_r15_authority_layers.py"
  - "d:/eureka_agent/test_reports/r15/w1/e13/probe_r1_semantics.py"
affected_modules: ["模块i"]
---

# 模块i authority_layers.md R1 计数改 run 级（R15 W1-E13）

## 第一章：问题分析

### 问题现象

`contracts/authority_layers.md` §四.3「复算查询」的 R1「终态唯一性」不变式（第 89 行）仍按 **aggregate** 计数：

```sql
SELECT aggregate_id, count(*) FROM event WHERE type='session.terminal' GROUP BY aggregate_id HAVING count(*) <> 1;
```

U-1（R15 W1-E7）落地 run 级复活后，同一 `aggregate_id` 可先后有多个 run，每个 run 各有一条
`session.terminal`（`event/ddl.sql` 的 `event_run_terminal` 表 + `PRIMARY KEY (aggregate_id, run_start_seq)`）。
正常会话复活后该查询会返回 `count(*) = 2..N`，被 `HAVING count(*) <> 1` 判成异常。

### 影响范围

- `contracts/authority_layers.md` R1 区段（仅 §四.3 的「R1: 终态唯一性」SQL 一段）。
- 不涉及实现（`event/ddl.sql` / `event/store.py` 已由 U-1/E7b 对齐 run 级，本批零改动）。
- 不涉及 `public/**`、其他模块内契约（E7b 已改的四份不动）。

### 根因分析

E7b 改的是 `truth_hot_contract@0` / `execution_contract@0`（机读契约），`authority_layers.md` 是**归因口径与复算方法**
（文档级不变式），未被 E7b 的写面覆盖——该文件第 89 行的不变式留在 session/aggregate 级，与实现漂移。
E7b 已在残余项 R-1 显式登记本冲突（`test_reports/r15/w1/e7b/README.md §6`）。

## 第二章：修复方案

### 方案描述

1. 仅替换 R1「终态唯一性」一段：改为 **run 级**计数口径（run 键 = `(aggregate_id, run_start_seq)`），
   并显式说明「旧历史单 run 仍成立；run 复活后同一 aggregate 多条 terminal 属正常」。
2. 计数查询改为与 `event_run_terminal` 终态账对账（双向）——不再按 aggregate 单独分组的 `count(*) <> 1`。
3. 新增契约测试 `session/test_r15_authority_layers.py`：解析 `authority_layers.md` 的 R1 区段，断言
   `run_start_seq` / `event_run_terminal` 存在、所有 `GROUP BY` 子句均含 run 键；并与 `event/ddl.sql` 交叉核对。
4. 红先证：契约更新前该测试 FAIL，更新后 PASS（同一测试、同一断言，两跑制）。

### 替代方案与否决理由

| 方案 | 否决理由 |
|---|---|
| 保留 aggregate 级不变式，加「run 复活除外」脚注 | 复算查询本身仍会对正常会话报异常；判据不可执行 |
| 改用 `count(DISTINCT run_start_seq)` over event 表 | `event` 表无 `run_start_seq` 列（run 边界只在 `event_run_terminal`），需窗口函数重建且易恒真 |
| 删除 R1 终态唯一性一条 | 该不变式是 FC-05 对账口径的一半，删除等于放弃对账 |

### 风险评估

| 风险 | 缓解 |
|---|---|
| 文档改动误伤运行期 | 该文件不被运行时加载；实现零改动；回归 `session/` + `event/` 全绿为证 |
| 新 SQL 口径仍与实现漂移 | 契约测试同时钉文本（run 键）与实现（`event_run_terminal` / PK），双向覆盖 |
| 改到 R1 之外的区段 | 逐行最小改动；只替换 §四.3 的 R1 SQL 段 |

## 第三章：实现步骤

- [x] 步骤 1：勘察 `authority_layers.md` R1 全文、`event/ddl.sql`、`event/store.py` run 级实现、E7b 契约测试解析方式
- [x] 步骤 2：写本变更档（rules-6 先文档）
- [x] 步骤 3：新增 `session/test_r15_authority_layers.py`（3 例：器械自检 / R1 run 级文本 / 契约↔实现一致）
- [x] 步骤 4：RED——消融还原旧 R1 文本后经 F40 适配器跑该测试（2 failed / 1 passed）
- [x] 步骤 5：最小改 `authority_layers.md` R1 区段（仅 §四.3 的 R1 段，+19 行）
- [x] 步骤 6：GREEN——经 F40 适配器复跑（3 passed）；语义探针同步 RED→GREEN
- [x] 步骤 7：回归 `session/` 与 `event/`，记录数字（214/77；当前 suite 221/1，唯一失败为他文件环境 flake）
- [x] 步骤 8：证据落盘 + 回填本档结果

## 第四章：预期效果

### 验证方式

- 契约测试：更新前 FAIL（R1 无 `run_start_seq`、`GROUP BY aggregate_id` 单独分组）、更新后 PASS。
- 回归：`pytest session` + `pytest event` 全绿，数字记入 `test_reports/r15/w1/e13/`。
- 一致性：R1 文本含 `event_run_terminal` 与 `(aggregate_id, run_start_seq)`；与 `event/ddl.sql` 的 PK 逐字可对照。

### 回滚方案

`authority_layers.md` 为纯文档，回滚 = 恢复上一版 R1 段；新测试文件可删除。实现与 `public/` 未改动。

## 结果（最终填写）

### 实际修改

| 文件 | 实改 |
|---|---|
| `contracts/authority_layers.md` | **仅** §四.3「R1: 终态唯一性」段（原 88-89 两行 → 88-108，+19 行）：删除 `GROUP BY aggregate_id HAVING count(*) <> 1` 的 aggregate 级计数；改为 run 级 `(aggregate_id, run_start_seq)` 双向对账（event terminal ↔ `event_run_terminal` 账），并注明「旧历史单 run 仍成立 / run 复活后多条 terminal 属正常」。其余 §一/§二/§三/§四.1/§四.2/R2/§五 未动；文件 SHA256 = `C41D5A85…8DE0` |
| `session/test_r15_authority_layers.py`（新增） | 3 例：①器械自检（R1 段长度 / 标记数 / GROUP BY 子句 > 0）；②R1 为 run 级（含 `run_start_seq` + `event_run_terminal`，所有 GROUP BY 子句均含 run 键，无 aggregate 级唯一计数措辞）；③R1 ↔ `event/ddl.sql` / `event/store.py` 一致（表 + PK + 唯一索引 + `run_start_seq = last_terminal_seq`） |
| `test_reports/r15/w1/e13/probe_r1_semantics.py`（新增，证据域） | 内存 SQLite 执行契约里的 R1 SQL：run 复活数据集零命中、旧历史单 run 零命中、旧 aggregate 口径仍误判（判据区分力） |

### 测试结果

- RED（消融：临时还原旧 R1 文本）：契约测试 **2 failed / 1 passed**；语义探针 `new_query_row_counts=[1]`（误判）→ FAIL。
- GREEN（还原固定文本，哈希校验一致）：契约测试 **3 passed**；语义探针 `counts=[0,0]`、`legacy=[['s1',2]]` → PASS。
- 回归：`session` **214 passed**（47.3s；= E7b 210 + 本批 3 + E9 1）、`event` **77 passed**（7.9s）。
  当前 suite 已被他支线扩到 222 例：**221 passed / 1 failed**，唯一失败为 `test_r15_e9_sse_longconn`
  的 `socket.connect WinError 10048`（本机 TIME_WAIT ≈ 20.7k > 动态端口 13977，环境端口耗尽）；该用例单独复跑 **PASS**，
  `test_execution.py`（sqlite 守卫）**20 passed**。
- 证据：`test_reports/r15/w1/e13/`（README + cleanup + probe + red/green + f40/{red_pair,green_pair,regress_serial,regress_final4,targeted,…}）。

### 经验教训

1. **执行面静态守卫也会扫测试源码**：首版把语义用例直接写进 `session/`（内存 SQLite），触发
   `guards.assert_no_local_sqlite_write` 判红——被测不变的守卫把"测试代码"也当执行面。修正 = 语义执行迁到证据域，
   `session/` 下只留纯文本断言。这属于装置缺陷（D-T2），如实登记而非放宽断言。
2. **换作用域的不变式要给出"可执行语义"证据**：文本断言能钉住措辞，但钉不住"旧口径真的会误判"。
   用消融（旧文本临时还原）+ 内存库跑契约 SQL，同时证明「新口径不误判」与「旧口径确有区分力（非恒真）」。
3. **共享机全量 suite 的端口耗尽会伪装成产品红**：TIME_WAIT 超过动态端口范围时，任意 HTTP 用例的 `connect` 都可能
   `WinError 10048`。识别法 = 报错栈落在 `socket.connect`/`urllib` 而非断言，且换一个用例受害、单跑即绿。
   按 §4.13 记为 D-T3/D-T4，不判产品红；资源门 BLOCKED 同样不是产品红。
4. **run 复活会静默废掉所有 aggregate 级"恰好一次"不变式**：E7b 改了机读契约，但归因文档里的复算 SQL 仍留 aggregate 级——
   契约漂移不只在 JSON，也在"口径文档"里。后续换作用域时，grep 全部 `count(*) <> 1` / `GROUP BY <aggregate>` 类不变式。
