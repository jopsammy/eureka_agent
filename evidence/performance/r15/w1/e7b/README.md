# R15 W1-E7b · 模块内契约 run 级更新（证据）

> 叶：R15 中层派发的 W1-E7b。结论：**已闭合（本叶闭合范围）**——模块内契约已与 U-1 的 run 级实现对齐，
> 契约漂移由新增契约测试钉死；残余项（他文件 session 级表述）逐项登记，未越界写。

## 1. 结论三值

**已闭合**。四份模块内契约（`truth_hot_contract@0` / `execution_contract@0` 的 JSON + MD）全部改为 run 级，
版本 `0.1.0 → 0.2.0`（MINOR）并登记 changelog；新增契约测试 `session/test_r15_run_contract.py` 红先证成立（RED 4 failed → GREEN 5 passed）。

## 2. 契约改动清单

### `contracts/truth_hot_contract@0.json`
| 键路径 | 改动 |
|---|---|
| `version` | `0.1.0` → `0.2.0` |
| `changelog` | 新增（0.2.0 + 0.1.0，含 date/type/change/reason/impact） |
| `ddl[6]`（原 1 条） | 删除 `CREATE UNIQUE INDEX event_session_terminal_once ON event(aggregate_id) WHERE type='session.terminal'` |
| `ddl[6..7]`（新 2 条） | `CREATE TABLE event_run_terminal(... PRIMARY KEY (aggregate_id, run_start_seq))` + `CREATE UNIQUE INDEX event_run_terminal_once ON event_run_terminal(aggregate_id, run_start_seq)` |
| `append_protocol.steps[5]`（step 6） | session 级「已有 terminal 即拒」→ run 级门（仅新 run 的 `message.user` opener 受理） |
| `terminal_fact.run_boundary` / `opener_type` | 新增：run 边界 = 上一条 terminal 的 seq（run 1 = 0）／opener = `message.user` |
| `terminal_fact.exactly_once` | → 按 run 恰好一次（`event_run_terminal` PK + `event_run_terminal_once`） |
| `terminal_fact.post_terminal` | → 当前 run 关闭仅接受新 run opener；**session 级 terminal 唯一约束已废弃** |
| `append_only.startup_guard` | 索引名 `event_session_terminal_once` → `event_run_terminal_once` |
| `contract_tests_required` | T-HOT-5 / T-HOT-6 重写为 run 级；新增 T-HOT-11（run 复活） |
| `rejected_alternatives` | 新增「保留 session 级 terminal 唯一索引 → 破坏 run 复活，拒绝」 |

### `contracts/truth_hot_contract@0.md`
版本行 → `0.2.0`；§三 DDL 换为 `event_run_terminal` + 旧库迁移注记；§四 step 6 run 级；§五 拒绝语义表（3 行改写/新增）；
§七 run 边界 + tombstone 废弃；§八 启动守卫索引名；§十 T-HOT-5/6 重写 + T-HOT-11；新增 §十一 changelog。

### `contracts/execution_contract@0.json`
| 键路径 | 改动 |
|---|---|
| `version` / `changelog` | `0.2.0` + changelog |
| `single_execution_contract.run_lifecycle` | 新增（run 是 session 内执行单元） |
| `single_execution_contract.run_scope` | 新增（`run_key` / `run_id` / `opener` / `closed_state` / `terminal_exactly_once_per=run` / `session_level_tombstone=已废弃`） |
| `single_execution_contract.terminal_exactly_once` | `per-session 恰好一条` → 按 run 恰好一次 |
| `single_execution_contract.post_terminal_rule` | 「任何执行事实一律 409，无例外」→ 仅新 run opener 可写 |
| `single_execution_contract.interrupt_rule` | 限定「当前 run 关闭前」 |
| `single_execution_contract.a0_session_scope` | 「session = 单次 run」→ session 可承载多 run（终态后新 prompt = 新 run，202） |
| `http.endpoints[E2].response.409` | 移除裸 `EUREKA_SESSION_TERMINAL`；显式「不再由本端点返回」 |
| `state_transition_table` | 新增 `terminal → busy(prompt_admitted(new_run))`；`terminal/*` 的 `allowed` 增 `prompt(new_run)` |
| `metric_support.M1_additional` | 限定「当前 run 内」terminal 行数 == 1 |

### `contracts/execution_contract@0.md`
版本行 → `0.2.0`；§一.3/§一.4（run 级终态 + run 单元）；§二.2（E2 409 改写）；§二.3.4（当前 run）；§二.9 状态机表 +1 行；
§六 禁止事项 #3（当前 run）；新增 §七 changelog。

## 3. 红先证（先红后绿，同一测试同一断言）

| 阶段 | 命令（F40 唯一入口） | 结果 | 证据 |
|---|---|---|---|
| RED（契约更新前） | `test_entry_adapter.py --script .../session/test_r15_run_contract.py --case-id e7b_red` | **FAIL**（4 failed / 1 passed） | `f40/red/e7b_red/{result.json,stdout.log}` + `red/*.json` |
| GREEN（契约更新后） | 同上 `--case-id e7b_green` | **PASS**（5 passed） | `f40/green/e7b_green/{result.json,stdout.log}` + `green/*.json` |
| GREEN（MD 措辞收尾后终态复跑） | 同上 `--case-id e7b_green_final` | **PASS**（5 passed） | `f40/green_final/e7b_green_final/{result.json,stdout.log}` + `green/*.json` |

RED 归因锚（三件套）：

```yaml
defect_stack:
  - "AssertionError: assert 'event_run_terminal_once' in \"CREATE TABLE IF NOT EXISTS event_sequence ... CREATE UNIQUE INDEX IF NOT EXISTS event_session_terminal_once ON event(aggregate_id) WHERE type = 'session.terminal';\""
  - "契约文件 contracts/truth_hot_contract@0.json:ddl[6]（被测产物行，非测试代码）"
log_line:
  - "stdout.log: test_contract_matches_implementation 中 contract_ddl 打印出 session 级唯一索引；同一断言对 event/ddl.sql 已通过 → 差异由契约文本造成"
state_snapshot:
  - "RED instrumentation.json: truth_top_keys=19 / truth_ddl_entries=7 / envelope_fields=11 → 解析动作确实发生（非空指针/非 0 命中）"
  - "RED contract_vs_impl.json: ddl_creates_legacy_session_index=false（实现） vs contract_ddl_creates_legacy_session_index=true（契约）→ 契约←→实现分叉实证"
attribution_argument:
  - "同一断言分别作用于实现（ddl.sql）与契约（JSON）：实现对、契约错 ⇒ 红来自契约漂移，排除测试自身写坏"
```

## 4. 回归数字（F40 入口，`f40/regress/`）

| case | 命令 | 结果 | wall |
|---|---|---|---|
| `regress_session` | `pytest modules/模块i_EurekaProkaryon/session -q` | **PASS — 210 passed** | 38.143s / 上限 240s |
| `regress_event` | `pytest modules/模块i_EurekaProkaryon/event -q` | **PASS — 77 passed** | 6.860s / 上限 240s |

说明：session 由改前 205 → 210（+5 = 新增契约测试 5 例）；`event` 77 全绿未被契约文本改动影响。

## 5. 器械自检

- 观测动作发生性：`green/instrumentation.json` 记录 `truth_top_keys=20`、`truth_ddl_entries=8`、`truth_envelope_fields=11`、
  `exec_endpoints=8`、`exec_state_rows=8`、`ddl_sql_chars=2833`、`store_py_chars=37482`（全部 > 0 且符合契约既有体量）。
- DDL 列级自检：`contract_vs_impl.json.ddl_run_terminal_columns = [aggregate_id, run_start_seq, terminal_event_id, terminal_seq]`（4 列，非 0）。
- 实现常量对照：`required_indexes = [event_aggregate_seq_uidx, event_run_terminal_once]`、`terminal_type=session.terminal`、`opener_type=message.user`。
- 判据区分力（非恒真）：同一 4 项断言在 RED 阶段全红、GREEN 阶段全绿（两跑制成立）。

## 6. 残余 / 裁决

**未越界写、需上级裁决或另批处理**（均在本叶写面之外）：

| # | 位置 | 冲突点 | 建议 |
|---|---|---|---|
| R-1 | `contracts/authority_layers.md:89` | R1「终态唯一性」不变式 `HAVING count(*) <> 1`（per aggregate）——run 复活后每 aggregate 的 terminal 行数可 > 1，该不变式将对正常会话报违规 | 改为 per `(aggregate_id, run_start_seq)` 或按 `event_run_terminal` 计数 |
| R-2 | `contracts/architecture_contract@0.json:76,175` | 「per session 恰好 = 1」「partial unique index 保证 per-session 恰好一次」 | 契约换代时同步（或注明 @0 已被 @1 承接） |
| R-3 | `A0_ARCH_PACKAGE.md:105,176` | `A0-ASSUME-1 = A0 session = 单次 run` | 同上 |
| R-4 | `README.md:54` | DDL 片段仍列 `event_session_terminal_once` | 文档同步 |
| R-5 | `compat/proposed_schemas/prokaryon/event_envelope.schema.json:513` | `description` 仍写「终态事实（per-session 恰好一次…）」 | 提案 schema 同步 |
| R-6 | `truth_hot_contract@0.{json,md}` `terminal_fact.producer = event/terminal.py`；`redlines.md:19`、`permanent_bill.md:55` 同 | 仓内无 `event/terminal.py`（实现为 `EventStore.terminal()` + `event/terminal_txn.py`）——**既有陈述漂移，非本批引入** | 另开一笔「producer 路径对齐」，本叶不猜 |

**裁决请求**：R-1 是**行为级**冲突（会用错不变式判定 run 复活为异常），建议优先；其余为文档/描述级。

## 7. time_wall 与越墙

| 项 | 值 |
|---|---|
| 单命令 / 单步 | ≤ 30s（实测最长 6.9s 的单步命令） |
| 单案墙 | 120s（RED/GREEN）；240s（回归两案，`--approved-overrun --approval-ref R15-W1-E7b-regress`） |
| 整轮墙 | 120s（RED/GREEN）/ 300s（回归） |
| stall | 30s（适配器默认，未触发） |
| 实际 | RED 2.105s / GREEN 2.120s / GREEN-final 1.595s / regress 38.16s |
| 越墙 | **无**（`wall_violation=false`，全部自然退出） |
| 资源 | adapter RSS ≤27.7MB / child RSS ≤172.1MB / avail ≥10405.8MB（≥6144 门） |
| 清理 | 4 次运行 `orphans.json` 均为 `[]`；未起 dev、未重启共享核、未 kill 任何进程 |

## 8. 目录

```
test_reports/r15/w1/e7b/
  README.md            # 本文件
  red/                 # 测试自身落盘观测（RED 阶段）
  green/               # 测试自身落盘观测（GREEN 阶段）
  f40/red/e7b_red/     # 适配器证据契约（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）
  f40/green/e7b_green/
  f40/green_final/e7b_green_final/
  f40/regress/regress_session/
  f40/regress/regress_event/
  cleanup.json
```
