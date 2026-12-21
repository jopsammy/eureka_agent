# R15 W1-E7 · 核侧 run 级复活（模块i / prokaryon）

> 角色：R15 W1 叶（核侧）。写面：`modules/模块i_EurekaProkaryon/session/**` + `event/**`（run 身份相关）。
> 授权：R15 中层 U-1（2026-11-18 第二轮）「核侧修 run 级复活；旧 run terminal 仍 exactly-once」。
> 变更档：`.trae/documents/20261118_模块i_核run级复活.md`（issue_id `模块i-20261118-01`）。
> 本叶**不宣称闭合**：契约文件（G-1/G-2）与共享核重启迁移（G-3）不在本叶写面。

## 1. 结论（三值）

| 判据 | 结论 | 一句话 |
|---|---|---|
| A 旧行为（红） | **成立** | 修复前同 session 终止后 `prompt` = **409 `EUREKA_SESSION_TERMINAL`**（`red/second_prompt.json`）。 |
| B 新行为（绿） | **成立** | 同 session `prompt_async` = **204**，新 run `run_id=rs<旧 terminal seq>`、`seq` 连续单调；旧 terminal 行逐字段不变、计数=1。 |
| C 并发/重复 | **成立** | busy 时重复 prompt 串行化为 pending（run 内 terminal 计数=1）；关闭态迟到写入仍 409；旧 token 写者 = `EUREKA_FENCING_STALE`。 |
| D 兼容 | **成立** | `/session/status` 形状/语义不变（busy→idle）；`session.terminal` 事件与 `data` 字段集不变。 |
| E 回归 | **成立** | 指定 5 套 + 全模块 396 用例 PASS（见 §5）。 |
| F 红先证 | **成立** | RED=`f40/red2`（1 failed/2 passed，409 原文）；GREEN=`f40/green4`（4/4）。 |
| 契约对齐 | **未完成（闸门）** | `contracts/truth_hot_contract@0` / `execution_contract@0` 仍写 session 级口径（G-1/G-2）。 |

> 三值口径：A-F = **已闭合（叶范围）**；任务整体 = **未闭合**（G-1/G-2/G-3 待中层/契约 owner 处置）。

## 2. 假设 → 证据（file:line）→ 判定

| # | 假设 | 证据（改前） | 判定 |
|---|---|---|---|
| H1 | 409 来自路由层 session 级 terminal 标记 | `session/router.py:483-485` | 成立 |
| H2 | shard 侧同样以 session 状态封口 | `session/execution.py:511-513` | 成立 |
| H3 | 账本层 `terminal` 唯一性/后置门按 aggregate(=session) | `event/store.py:421-428`、`event/ddl.sql:33-34` | 成立 |
| H4 | TX4 probe / SSE 回放会把历史 terminal 当当前终态 | `session/router.py:671-685`、`:1097-1112`、`:1231`、`session/execution.py:1213-1222` | 成立 |
| H5 | run 身份无原生字段，按 seq 域推导（run_start_seq = 上一 terminal seq） | `r15-stop-scope-identity/spec.md §2.2`（Q-3 冻结）；桥 BP-4 同域 | 成立（本叶按此实现） |

## 3. 改动清单（文件 + 行段）+ run 身份模型

| 文件 | 行段 | 语义 |
|---|---|---|
| `event/ddl.sql` | `36-45` | 新增 `event_run_terminal` + `UNIQUE(aggregate_id, run_start_seq)`（`event_run_terminal_once`）；不再创建 session 级索引 |
| `event/store.py` | `58`、`112`、`352-374` | `RUN_OPENER_TYPE=message.user`；启动守卫索引名改 run 级；旧库**一次性索引迁移**（只 DROP INDEX，不动 event 行） |
| 同上 | `439-455` | append step 6 → run 级门：关闭态仅允许 `message.user`（新 run opener），其余（含二次 terminal/迟到 part/tool）仍 409 |
| 同上 | `547-568` | step 8c：终态登记 `(aggregate_id, run_start_seq)`；PK 冲突 → 409（每 run 恰好一次） |
| 同上 | `760-770`、`871-885` | `is_terminal` = 最新事件是 terminal；`terminal_event`/`_terminal_row_locked` = 最后一条 terminal；`_last_terminal_seq_locked` |
| `session/execution.py` | `199-203`、`210-270` | `SessionState.run_start_seq`；frame/creation_frame/list_row additive 暴露 `run_start_seq`（runId 由消费侧按 Q-3 推导 `rs<run_start_seq>`） |
| 同上 | `520-528`、`531-565` | 终止后新 prompt → `_reopen_run_locked`（清本 run 终态字段、**renew 轮换 fencing token**、halt/cancel 换新实例） |
| 同上 | `1248-1300` | `adopt_session` 取**最后一条** terminal；仅最新事件为 terminal 才置 terminal；据账本推算 run_start_seq |
| `session/router.py` | `118-153`、`396-400` | `SessionMeta.run_start_seq` + frame/creation_frame + `_sync` 同步 |
| 同上 | `492-497` | prompt 删除 session 级 terminal 早退（run 级复活） |
| 同上 | `680-700` | `_probe_terminal` = 仅关闭态返回最后一条 terminal（TX4 受理冲突判定） |
| 同上 | `1110-1150` | `_note_terminal_events` = 仅「terminal 之后账本无事件」才封口（SSE/回放不会误封新 run） |
| 同上 | `1205-1212`、`1263-1270` | 分片发现同步 `run_start_seq`；`_recover` 用 `_closed_terminal` 判定当前 run |
| `session/fake_event_port.py` | `24-27`、`77-116` | 单测双按 run 级门实现（opener/每 run 一条 terminal/迟到 409） |
| `session/test_run_revival.py` | 新增（4 用例） | A-F 契约（e2e 真 gateway+分片）+ adopt 账本重建 |
| `session/test_execution.py` | `349-390` | Guardrail ⑥：旧 409 断言 → run 内封口（更强）+ 新 run 受理 |
| `event/test_event.py` | `457,465`、`475-540` | 启动守卫索引名随 run 级载体；新增旧库迁移 + 双 run terminal 用例 |

### run 身份模型（与 R15 Q-3 对齐）

```
run 边界:  session.terminal 结束当前 run；其后的首个 message.user 开启新 run
run_start_seq(run k) = 上一 run 的 session.terminal.seq      (run 1 = 0 = session.created.seq)
run_id               = "rs<run_start_seq>"                    (桥 BP-4 / 适配 / Q-3 同口径)
新 run 事件满足        seq > run_start_seq
每 run 不变式:        至多一条 session.terminal，且为该 run 的最后一条；旧行只追加不改写
关闭态 (latest = terminal): 唯一允许 append = message.user (新 run opener)
打开态:               执行事实可追加；旧 run 写入被 token 轮换挡为 EUREKA_FENCING_STALE
```

## 4. 红先证（RED / GREEN）

| 轮次 | 证据 | 结果 |
|---|---|---|
| RED（修复前，`f40/red2`） | `red/second_prompt.json` | `status=409 code=EUREKA_SESSION_TERMINAL details.terminal_reason=interrupted`；`1 failed, 2 passed`。失败断言原文：`assert status2 < 400 ... status=409`。同时 `late_write.code=EUREKA_SESSION_TERMINAL`（旧 run 迟到写入）。 |
| GREEN（修复后，`f40/green_final3`） | `green/second_prompt.json` | `POST /session/<sid>/prompt_async` → **204**；`green/run_revival.json`：`state_run1.run_start_seq=0 (seq=3, terminal)` → `state_run2.run_start_seq=3 (state=busy)` → `state_run3.run_start_seq=3 (seq=7, terminal)`（runId 按 Q-3 = `rs0`/`rs3`/`rs3`）；`terminal1` 逐字段等于 RED 时捕获行；`late_old_token.code=EUREKA_FENCING_STALE`（expected_token=2, actual_token=4）。 |

- `/prompt_async` 与 `/prompt` 在核内共享同一实现（`session/http_api.py:357-366` 仅做 parts→text 映射，成功 204）；RED 在 `/prompt` 取证、GREEN 在验收端点 `/prompt_async` 取证，两者走同一 409 产生路径（router→shard→账本）。
- 红先证两跑制：RED 是**修复前真实实现**的失败（非消融）；GREEN 为同一断言通过。

## 5. 回归数字（全部经 F40 唯一入口）

| 套件 | 用例 | 结果 | 证据 |
|---|---|---|---|
| `session/`（目录） | 205 | 205 PASS | `f40/regress_session_dir_final` |
| ↳ `test_terminal_route.py` | 8 | PASS | `f40/regress_session4/01` |
| ↳ `test_cancel.py` | 6 | PASS | `f40/regress_session4/02` |
| ↳ `test_compat_opencode.py` | 19 | PASS | `f40/regress_session4/03` |
| ↳ `test_tx4_terminal_exec.py` | 1 | PASS | `f40/regress_session4/04` |
| ↳ `test_execution.py` | 20 | PASS | `f40/regress_event_exec2/02` |
| `event/`（目录） | 77 | PASS | `f40/regress_event_wire_ui/01` |
| ↳ `test_event.py`（含新迁移用例） | 18 | PASS | `f40/regress_event_exec2/01` |
| ↳ `test_gateway.py` / `test_outbox.py` / `test_terminal_txn.py` | 17 / 9 / 33 | PASS | `f40/regress_event4/02-04` |
| `readmodel/` / `reconcile/` / `compat/` / `cold/` | 18 / 10 / 23 / 11 | PASS | `f40/regress_consumers/01-04` |
| `wire/` / `ui/` / `aep/` | 8 / 7 / 37 | PASS | `f40/regress_event_wire_ui/02-03`、`f40/regress_aep/01` |
| **模块i 去重合计** | **396** | **0 failed** | `regress/regress_summary.json` |

## 6. 器械自检（观测动作确实发生）

| 项 | 证据 |
|---|---|
| 终止后确实进入过 old 409 分支 | `red/second_prompt.json.status=409` + `code=EUREKA_SESSION_TERMINAL`（e2e 真栈，非 mock） |
| 新 run 的 run 标识确实不同 | `green/run_revival.json`：`run_start_seq` **0 → 3**（= 旧 terminal seq；runId `rs0` → `rs3`） |
| 旧 terminal 计数 = 1 且未被改写 | `terminal1` 在 run2 前后逐字段相等；`terminals_after` 长度=2（每 run 1 条）；`seq` 连续 0..7 |
| 新 prompt 内容在核侧可检索 | `message.user.data.text == nonce`（`run2-nonce-1794976344513`），断言通过 |
| 旧 token 写者被 fence | `late_old_token` = `EUREKA_FENCING_STALE`（expected 2 / actual 4） |
| `/session/status` 观察 | run2 busy=`{"type":"busy"}`，run2 终态后 idle=`{"type":"idle"}` |
| adopt 账本重建 | `green/adopt_run_scope.json`：关闭态 `terminal/rs0`，打开态 `idle/rs3`（未把历史 terminal 当当前终态） |
| 适配器孤儿 | 全部 `orphans.json = {"orphans":[]}`；`cleanup.json` |

## 7. 未闭合 / 裁决项（呈 R15 中层）

| # | 事项 | 性质 | 处置建议 |
|---|---|---|---|
| **G-1** | `contracts/truth_hot_contract@0.{json,md}`：DDL 文本、T-HOT-6「terminal 后任意写入 409」、`_REQUIRED_INDEXES` 描述仍为 session 级 | 契约级；**不在本叶写面** | 由契约 owner 按 U-1 更新为 run 级（本叶只交代码 + 变更档） |
| **G-2** | `contracts/execution_contract@0.{json,md}` §4「A0 session = 单次 run」/ `post_terminal_rule` / E2 409 语义 | 契约级；不在本叶写面 | 同上；建议「run 级 terminal；新 prompt = 新 run」 |
| **G-3** | 旧库索引迁移只在 `EventStore(init_schema=True)` 启动时执行；共享核 23336 本叶禁重启 | 部署时序 | 由 R15 中层协调核重启窗口；**共享库当前仍未迁移（read-only 核查：legacy index 在、246 terminals、无新表）** |
| **G-4** | `public/schema/terminal/terminal_event.schema.json`（V2 draft）描述「必须是 session 执行流最后一条」 | public；禁写 | 登记契约支线；本叶未改 public |
| **R-1** | 模块i 读模型 `rm_session.state` 不消费 `session.status(busy)`；新 run 期间该投影短暂为 terminal（真值面/`/state`/`/session/status` 正确） | 残余；non-write-surface | 另立读模型叶（消费 `session.status`）；不计本叶闭合 |
| **R-2** | `gateway /healthz.counters.terminal_total` 现按「每个 run 一条」累计（> session 数） | 计数器语义 | 供下游按 run 口径解读；如需按 session 计数另立契约 |
| **R-3** | 独立复核（GN-004）/中层验收未做 | 流程 | 交 R15 中层独立复跑（同 E1-E5 口径） |

## 8. time_wall 与越墙

| 轮次 | 墙参数 | 实测 | 越墙 |
|---|---|---|---|
| RED（`red2`） | case 120s / whole 300s（approved-overrun）/ step 30 / stall 30 | total 3.714s，单案 ~1.3s | 否 |
| GREEN（`green_final3`） | 同上 | total 2.100s | 否 |
| 回归 4 套（session） | 同上，parallel 3 | total 4.330s，单套 ≤2.25s | 否 |
| 回归 4 套（event） | 同上，parallel 3 | total 5.903s | 否 |
| `session/` 全目录（最终实现） | case 240 / whole 300（approved） | total 35.735s，205 passed | 否 |
| 消费面 4 目录 / event+wire+ui / aep | case 240 / whole 300 | 12.682s / 6.850s / 15.207s | 否 |
| 资源 | RSS <1GB / avail ≥6144MB | 适配器 resources.json 全 PASS（见各 f40 目录） | 否 |

> 清理：所有测试 DB 为 `%TEMP%` 独立文件，`finally` 删除；e2e 分片/gateway 在 `finally` 精确 shutdown；未按名/按端口杀进程；共享核 9712@23336 与桥 28480@8770 前后存活且 `/healthz` 200。

## 9. 证据索引

```
test_reports/r15/w1/e7/
  README.md                  ← 本文件
  red/                       ← 修复前证据（second_prompt=409 / late_write / same_run / shape）
  green/                     ← 修复后证据（second_prompt=204 / run_revival / adopt / same_run / shape）
  regress/regress_summary.json
  f40/red2                    ← RED（F40 唯一入口，result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）
  f40/green_final3            ← GREEN（最终实现；`green/` 为同轮落盘证据）
  f40/regress_session_dir_final ← session/ 全目录 205（最终实现复跑）
  f40/regress_session4        ← E 指定 4 套
  f40/regress_execution       ← test_execution
  f40/regress_session_dir     ← session/ 全目录 205
  f40/regress_event4          ← test_gateway/outbox/terminal_txn（改前索引名轮次）
  f40/regress_event_exec2     ← test_event(18)+test_execution(20)
  f40/regress_event_wire_ui   ← event/(77)+wire(8)+ui(7)
  f40/regress_consumers       ← readmodel/reconcile/compat/cold
  f40/regress_aep             ← aep(37)
  cleanup.json
```
