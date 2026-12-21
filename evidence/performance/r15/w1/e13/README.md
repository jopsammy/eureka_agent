# R15 W1-E13 · `authority_layers.md` R1 终态唯一性改 run 级（证据）

> 叶：R15 中层派发的 W1-E13（E7b 遗留 R-1）。结论：**已闭合（本叶闭合范围）**——
> R1 不变式已从 aggregate 级改为 **run 级 `(aggregate_id, run_start_seq)`**，契约测试与可执行语义探针均红先证成立；
> 实现与 `public/**` 零改动。

## 1. 结论三值

**已闭合**。`contracts/authority_layers.md` §四.3 的 R1「终态唯一性」不再按 aggregate 计数；
新增 `session/test_r15_authority_layers.py`（3 例）钉住文本口径，`test_reports/r15/w1/e13/probe_r1_semantics.py`
用内存库执行 R1 SQL 证明「run 复活不误判、旧历史单 run 仍成立、旧口径确实误判」。
RED（旧文本）`2 failed / 1 passed` + 探针 `run_revival_zero_hits=false` → GREEN（新文本）`3 passed` + 探针 `checks` 全 true。

## 2. R1 改动前后对照（最小跨度：仅 §四.3 的 R1 段）

**改前**（唯一两行，`authority_layers.md:88-89`）：

```sql
-- R1: 终态唯一性
SELECT aggregate_id, count(*) FROM event WHERE type='session.terminal' GROUP BY aggregate_id HAVING count(*) <> 1;
```

缺陷：run 复活后同一 `aggregate_id` 有 N 个 run / N 条 terminal，该 SQL 返回 `count(*)=N≠1` → **正常会话被判异常**。

**改后**（同位置，`authority_layers.md:88-108`）：

```sql
-- R1: 终态唯一性（run 级；键 = (aggregate_id, run_start_seq)，与 event/ddl.sql 的
-- event_run_terminal 主键 / event_run_terminal_once 唯一索引同口径）。
-- 每 run 恰好 1 条 session.terminal；旧历史单 run 仍成立（run 1 的 run_start_seq = 0）。
-- run 复活后同一 aggregate 可有多条 terminal（分属不同 run）——属正常，不是差异。
-- (1) 正向：event 里每条 session.terminal 必须被 run 终态账登记（未登记 → A-PROJ / A-REG）
SELECT e.aggregate_id, e.seq, e.event_id
FROM event e
LEFT JOIN event_run_terminal r
  ON r.aggregate_id = e.aggregate_id
 AND r.terminal_event_id = e.event_id
WHERE e.type = 'session.terminal' AND r.aggregate_id IS NULL;
-- (2) 反向：每个 (aggregate_id, run_start_seq) 账行恰好对应 1 条 session.terminal
SELECT r.aggregate_id, r.run_start_seq, count(e.event_id) AS terminal_count
FROM event_run_terminal r
LEFT JOIN event e
  ON e.aggregate_id = r.aggregate_id
 AND e.event_id = r.terminal_event_id
 AND e.seq = r.terminal_seq
 AND e.type = 'session.terminal'
GROUP BY r.aggregate_id, r.run_start_seq
HAVING count(e.event_id) <> 1;
```

未改动：`§一` 权威层级、`§二` 四本账、`§三` R1/R2/R3 表、`§四.1` 归因类别、`§四.2` 模板、`R2` 空洞查询、`§五` 状态。
文件仅由 114 行 → 133 行（+19，全部在 R1 段内）；改后 SHA256 = `C41D5A85064CBD821D1794864B11A92EDD66739E3C91BA2D40541209817D8DE0`。

## 3. 红先证（RED → GREEN，同一测试 / 同一断言）

### 3.1 契约测试（文本口径，`session/test_r15_authority_layers.py`）

| 阶段 | 方式 | 结果 | 证据 |
|---|---|---|---|
| RED | 临时还原旧 R1 文本（消融，手法 7） | **FAIL — 2 failed / 1 passed** | `f40/red_pair/e13_red_test/{result,stdout}.log` + `red/instrumentation.json` |
| GREEN | 还原固定文本（哈希校验一致） | **PASS — 3 passed** | `f40/green_pair/e13_green_test/*` + `green/instrumentation.json` |

RED 归因锚（三件套）：

```yaml
defect_stack:
  - "AssertionError: assert False（has_run_start_seq），section 原文 = '-- R1: 终态唯一性\nSELECT aggregate_id, count(*) ... GROUP BY aggregate_id HAVING count(*) <> 1;'"
  - "被测产物行 = contracts/authority_layers.md:88-89（非测试代码）；同一断言在改后文本上通过"
log_line:
  - "r1_run_level_observed.json（RED）: group_by_clauses=['aggregate_id HAVING count(*) <> 1'] / has_run_start_seq=false / has_event_run_terminal=false"
  - "对照组（GREEN）: group_by_clauses=['r.aggregate_id, r.run_start_seq'] / has_run_start_seq=true"
state_snapshot:
  - "instrumentation.json（RED）: r1_section_chars=177 / r1_terminal_mark_hits=1 → 解析动作确实发生（非 0 命中）"
  - "GREEN: r1_section_chars=959 / r1_run_key_hits=5 / r1_run_terminal_hits=4"
attribution_argument:
  - "RED/GREEN 唯一变量 = R1 段文本（其余文件与断言不变；哈希经消融前备份校验）；红来自契约文本漂移，排除测试自身写坏"
```

### 3.2 可执行语义探针（`probe_r1_semantics.py`，内存 SQLite 执行契约里的 R1 SQL）

| 阶段 | 结果 | 关键字段 | 证据 |
|---|---|---|---|
| RED（旧文本） | **FAIL** | `statements=1 / new_query_row_counts=[1] / legacy=[['s1',2]]` → 旧 R1 对 run 复活误判 | `f40/red_pair/e13_red_probe/*` + `red/r1_semantics.json` |
| GREEN（新文本） | **PASS** | `statements=2 / new_query_row_counts=[0,0] / single_run_flagged_rows=0 / legacy=[['s1',2]]` | `f40/green_pair/e13_green_probe/*` + `green/r1_semantics.json` |

探针**只读**契约文本；数据集 = `s1`（2 run / 2 terminal / 2 账行）+ `s2`（旧历史单 run）。
`legacy_aggregate_query_rows=[['s1',2]]` 是**判据区分力**（非恒真）证据：旧口径在同一正常数据集上确实红。

### 3.3 一次自伤与修正（如实登记，D-T2 器械缺陷）

首版把语义用例直接写进 `session/test_r15_authority_layers.py`（含 `sqlite3.connect(":memory:")`），
触发产品守卫 `session/guards.py::assert_no_local_sqlite_write`（执行面源码不得出现 SQLite 写句柄）——
`test_execution.py::test_exec_plane_has_no_sqlite_write_handle` 判红（`regress_final/`）。
修正：语义执行迁至证据域 `probe_r1_semantics.py`，`session/` 下测试改为**纯文本**断言；
`targeted/guard_only` 复跑 `test_execution.py` → **20 passed**。

## 4. 回归数字（F40 唯一入口）

| case | 命令 | 结果 | wall |
|---|---|---|---|
| `regress_serial/regress_session` | `python -m pytest modules/模块i_EurekaProkaryon/session -q` | **PASS — 214 passed** | 47.324s |
| `regress_serial/regress_event` | `python -m pytest modules/模块i_EurekaProkaryon/event -q` | **PASS — 77 passed** | 7.946s |
| `regress_final4/regress_session` | 同上（并行分支已把 suite 扩到 222 例） | **221 passed / 1 failed** | 46.272s |
| `regress_final4/regress_event` | 同上 | **PASS — 77 passed** | 7.397s |
| `targeted/e13_only` | `pytest session/test_r15_authority_layers.py -q` | **PASS — 3 passed** | 2.131s |
| `targeted/guard_only` | `pytest session/test_execution.py -q` | **PASS — 20 passed** | 5.802s |
| `targeted/e9_only` | `pytest session/test_r15_e9_sse_longconn.py -q` | **PASS — 1 passed** | 5.818s |
| `targeted_clean/e13_clean_cache` | 同 `e13_only`（清 `__pycache__` 后冷启动） | **PASS — 3 passed** | 2.176s |

说明：

- `214 = 210`（E7b 基线）+ `3`（本批）+ `1`（E9 同批新增）。
- `regress_final4` 的唯一失败 = `test_r15_e9_sse_longconn`（**非本批文件**）在 `socket.connect` 处
  `OSError [WinError 10048]`（本机 TIME_WAIT ≈ 20.7k > 动态端口范围 13977，环境端口耗尽）；同一用例**单独复跑 PASS**
  （`targeted/e9_only`）。属 `D-T3/D-T4`（环境/负载敏感），**不判产品红**。
- 同一环境因素另造成两次 `BLOCKED(resource_avail_low)`（`regress_final2` / `regress_final3`：运行中 avail 跌破 6144MB，
  并行分支重活）；按 §4.15/§4.16 停手不叠加负载，未越墙、未改判据。

## 5. 器械自检（观测动作发生性 + 判据区分力）

- 文本解析面：`instrumentation.json`（GREEN）`authority_md_chars=5625`、`r1_section_chars=959`、
  `r1_terminal_mark_hits=1`、`r1_group_by_clauses=['r.aggregate_id, r.run_start_seq']`（全部 > 0）。
- DDL/实现对照面：`contract_vs_impl.json`（GREEN）`ddl_run_terminal_pk_run_level=true`、
  `ddl_run_terminal_once_run_level=true`、`store_inserts_run_key=true`、`store_run_boundary_from_last_terminal=true`。
  → 基线（实现）先成立，再断言文档；非"拿文档自证文档"。
- 语义面：`r1_semantics.json`（GREEN）`checks={has_r1_statements, run_revival_zero_hits, single_run_zero_hits, legacy_query_false_positive}` 全 `true`；
  RED 同字段 `run_revival_zero_hits=false`（两跑制成立）。
- 锚点命中数为 0 的情形未出现（解析段长度 / GROUP BY 子句 / 语句条数均 > 0）。

## 6. 残余 / 裁决

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| R-1 | 本叶目标（E7b R-1：`authority_layers.md:89`） | **已闭合** | 已改 run 级 + 测试钉死 |
| R-2 | E7b 其余遗留（`architecture_contract@0` / `A0_ARCH_PACKAGE.md` / `README.md` / `compat` schema 的 session 级表述） | **未闭合（不在本叶写面）** | 归上级按原计划排批 |
| R-3 | `event/README.md:54,58` 仍列旧 `event_session_terminal_once` DDL 片段 | **未闭合（不在本叶写面）** | 文档同步 |
| R-4 | 全量 session suite 在共享机高负载下会因 TIME_WAIT 端口耗尽出现 socket 抖动（非产品缺陷） | **环境观察** | 建议后续把长连接/全栈用例的本地端口回收纳入测试基建（D-T3/T4 治理），本叶不改测试基建 |
| R-5 | `red/r1_semantics_observed.json` / `green/r1_semantics_observed.json` 为**已被取代的中间产物**（4 例版测试，含 sqlite 用例） | 保留留痕 | 权威终态观测 = `red|green` 下其余 json + `r1_semantics.json` |

无 `public/**`、实现、他支线写面改动；未起 dev、未重启共享核、未 kill 任何进程。

## 7. time_wall 与越墙

| 项 | 值 |
|---|---|
| 单命令 / 单步 | ≤ 30s（实测最长单步 = guard_only 5.8s） |
| 单案墙 | 120s（全部 case；无 `>120s` 特批需求） |
| 整轮墙 | 120s（全部 run） |
| stall | 30s（适配器默认，未触发） |
| 实际 | RED 3.243s + probe 0.562s / GREEN 2.157s + probe 0.550s / 回归 47.3s + 7.9s / targeted 13.8s |
| 越墙 | **无**（`wall_violation=false`；BLOCKED 两轮为资源门，`wall_violation` 未触发产品红） |
| 资源 | adapter RSS ≤ 28.6MB / child RSS ≤ 174.5MB / `avail_mb_min` 最低 7298.6MB（测试运行）；BLOCKED 两轮为 avail 跌破 6144 门的真实环境门 |
| 清理 | 全部 run `orphans.json` = `[]`；`cleanup.json` 记录无 kill / 无 dev / 无核重启 |

## 8. 目录

```
test_reports/r15/w1/e13/
  README.md                     # 本文件
  cleanup.json                  # 资源 / 清理 / 适配器 run 汇总
  probe_r1_semantics.py         # 可执行语义探针（证据域；内存 SQLite）
  red/                          # 契约测试自身落盘（RED 阶段；含被取代中间产物）
  green/                        # 契约测试自身落盘（GREEN 阶段）
  f40/red, green                # 首轮（3 例版）
  f40/red_final, green_final    # 中间轮（4 例版；已回退）
  f40/red_pair, green_pair      # **权威红先证**（契约测试 + 语义探针，消融对照）
  f40/regress                   # 并行回归（环境 flake 留痕）
  f40/regress_serial            # **权威全量回归**（session 214 / event 77）
  f40/regress_final2/3          # 资源门 BLOCKED 留痕
  f40/regress_final4            # 当前 suite 回归（221/1，唯一失败为 E9 环境 flake）
  f40/targeted                  # 单点复跑（本测试 3 / guard 20 / E9 1）
  <run>/                        # 每 case：result / time_wall / preflight / cmd / stdout / stderr / progress / resources / orphans
```
