# F702 livebackfill L5 · 面-B B1 + B3 · 判定（live 四值；叶视角，**待独立复核**）

> run = `test_reports/f702/livebackfill/l5/run-20261126T071625Z/`
> 判定 owner = 本 live 回填叶（≠ 实现者）→ 结论 **待独立复核**；叶不宣称点闭合。
> 判定值仅用 `PASS / FAIL / BLOCKED / UNDECIDABLE`；终态码取自 live truth DB `event` 表 `session.terminal.data.error_code`（唯一 durable writer 产物）。

## 一、B1 四类安全阀（live）

| # | 判据 | 注入 / 受控 | 四值 | 终态（reason / error_code） | 证据 |
|---|---|---|---|---|---|
| V1 | 无进展 → 有界收口 | `EUREKA_SAFETY_PROGRESS_TIMEOUT_S=2`；provider stall 注入（模型冻结） | **PASS** | `failed / TX_STOP_TIMEOUT`（terminal seq=3；dt≈2.257s） | `b1/v1/result.json`（stall_hits=1；events 0..3） |
| V2 | 单 run 墙钟 → 有界收口 | `EUREKA_SAFETY_RUN_WALL_CLOCK_S=3`；provider stall 注入 | **PASS** | `failed / TX_STOP_TIMEOUT`（terminal seq=3；dt≈3.167s） | `b1/v2/result.json`（stall_hits=1） |
| V3 | 资源越限 → 有界收口 | `EUREKA_SAFETY_RSS_LIMIT_MB=1`；真实 provider | **PASS** | `failed / TX_UNAVAILABLE`（terminal seq=3；dt≈0.853s） | `b1/v3/result.json` |
| V4 | 真实 turn 中 interrupt → interrupted，不挂起 | 真实 provider 流式（`delta_sink=1`）；流式中途 interrupt | **PASS** | `interrupted / null`（`state_at_accept=busy`；interrupt HTTP 202；terminal seq=5） | `b1/v4_progress/result.json`（terminal 前有 `part.text.started` + `part.text.delta`）；`b1/v4/result.json`（早中断补充，PASS） |

- 全部终态合法：`reason∈{failed,interrupted}`；`failed` 的 `error_code∈{TX_STOP_TIMEOUT,TX_UNAVAILABLE}`（`public/schema/terminal/terminal_error_codes.json` 目录内）；`interrupted` 不带 error_code。
- V4 强化证据：`events` = `session.created, message.user, session.status, part.text.started, part.text.delta, session.terminal(interrupted)`；`progress_events_before_interrupt=2`。

## 二、B1「无固定轮次上限」（live）

| 判据 | 四值 | 证据 |
|---|---|---|
| 真实多轮工具任务不在轮次上被拒 | **PASS** | `b1/step5/result.json`：真实 deepseek-flash 连续 **6** 条 `tool.call` + **6** 条 `tool.result` + **7** 条 `message.assistant`，终态 `completed`（seq=23），**无任何 `ROUND_LIMIT` 拒绝**；`DEFAULT_MAX_TOOL_ROUNDS=None` 且 `DEFAULT_MAX_MODEL_CALLS=None`（同源 `execution.py` 静态核对） |

## 三、B3 lease 终态释放（live）

| # | 判据 | 四值 | 证据（原始值） |
|---|---|---|---|
| ① | 真实会话 terminal 后 lease `active → released` | **PASS** | run1 后 `aep_lease.state=released`，`fencing_token=2`（`b3/verdict.json` `run1.lease_after_terminal`） |
| ② | release 在最后一条 durable 事实之后 | **PASS** | 末条 durable 事实 = `session.terminal` seq=5（`terminal_is_last_fact=true`）；`terminal.appended_at_ms=1795677755894`，`lease.updated_at_ms=1795677755896`（release 晚 2ms）。因果不变式：`/state` 报 terminal 时 release 已在同一 `sess.lock` 内完成（terminal 写入 `request_terminal` 返回后才 `_release_lease_on_terminal_locked`） |
| ③ | 迟到写入 = `EUREKA_FENCING_STALE`（人类裁决 A：fencing-first） | **PASS** | 以 released 旧 token=2 追加 `part.text.delta` → 抛 `EUREKA_FENCING_STALE`（`details.lease_state=released, expected_token=2, actual_token=2`），**非** `EUREKA_SESSION_TERMINAL` |
| ④ | run2 复活：prompt 2xx + 新 run terminal + 重新 acquire | **PASS** | run2 `prompt` → **202**；新 run 终态 `completed`；`run_start_seq=5` == run1 terminal seq；lease 重新 acquire（token `2→4`）后再次 `released`；run1 terminal 行逐字段不变；`terminal_count=2` |

- B3 专用桥已起并核对 `kernel_backend.base_url=http://127.0.0.1:23495`（`b3/verdict.json` `bridge`）；lease 语义在核执行面，会话经核 HTTP 驱动（见 MANIFEST §二-2）。
- b3 首次尝试因**测试装置 fixture bug**（迟到写入 `event_id` 非法格式 → `EUREKA_BAD_REQUEST`）作废，原样保留于 `b3_attempt1_harness_event_id_bug/`；修正 fixture（改用合法 `evt_` id）后全新复跑（非改判据/阈值）。

## 四、总判定

- **B1：四类安全阀 live 全 `PASS` + 无固定轮次上限 live `PASS`。**
- **B3：四项 live 全 `PASS`。**
- **叶视角结论：live PASS（待独立复核 / 待人类签收）**——不宣称点闭合；G2 全局同步归主线程。
- **未发现新的真实缺陷**（live 行为与设计一致；无停手项）。

## 五、未决 / 残差（显式）

1. V1/V2 的「模型不动」由 provider 侧 stall 注入构造（真实模型无法按需冻结）；语义 = 任务书允许的「注入慢 runner」等价故障注入，非被测路径造假。
2. V3 以 `RSS≤1MB` 强制越限（确定性触发）；psutil 缺失时资源阀按设计 fail-open（本 run psutil 7.2.2 可用）。
3. 本 run 为一点级 main-process live 腿（纯核 HTTP/SSE/DB），**非** Electron 全栈 UI 活测；未覆盖 UI/桥→Cherry 渲染链。
4. 判定 owner ≠ 实现者；`A2/E12` 等既有回归未在本 run 重跑（不在本叶判据内）。
