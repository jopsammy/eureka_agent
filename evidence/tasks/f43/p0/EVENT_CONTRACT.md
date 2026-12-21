# f43 P0 · 运行时事件契约草案 `eureka-runtime-event/v0.1`（dev 侧）

> 状态：**dev 侧草案**（不写 `public/`；权威 schema 冻结须走 s0601）。
> 实现：`modules/模块0_核适配层/runtime_events.py`（单写者 JSONL，fail-open）。
> 与 `eureka-bringup-event/v0.1`（13 启动阶段）互补：本契约表达**运行时生命周期**。

## 一、字段（统一）

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `schema` | string | 是 | 固定 `eureka-runtime-event/v0.1` |
| `run_id` | string | 是 | `<tag>@<YYYYMMDDTHHMMSS±HHMM>-<pid>`，全程恒定 |
| `seq` | int | 是 | 从 1 起严格 +1（排序/缺口语义唯一依据） |
| `ts` | string | 是 | ISO8601（本地时区，ms） |
| `elapsed_ms` | int | 是 | 单调时钟自 run 起的毫秒 |
| `event` | string | 是 | 事件类型（见 §二） |
| `phase_id` | string | 是 | 细阶段（如 `chatbox` / `kernel` / `governance` / `run`） |
| `status` | string | 是 | 冻结五值 `started / ok / fail / skip / degraded` |
| `detail` | string | 是 | 非空、不含凭据，≤500 字符 |
| `evidence_ref` | string[] | 是 | ≥1 条；缺省补 `runtime:<event>` |
| `terminal` | bool | 是 | 仅 run 收口为 true |
| `error_code` | string | 否 | fail/degraded 时的可行动错误码 |
| `degraded` / `degraded_reasons` | bool / string[] | 否 | 降级标记与原因 |
| 扩展字段 | any | 否 | 如 `ts_renderer`、`resource_snapshot`、`agent_id`、`handshake_ts` |

落点：`<base>/current.json`（指针）+ `<run_id>.jsonl`（本 run 事件）。`base` = `EUREKA_RUNTIME_EVENT_DIR`
或默认 `test_reports/instances/<tag>/runtime/`。读取：`read_runtime_events` / `validate_runtime_sequence`。

## 二、事件类型（§4.2）

| event | 触发 | 关键字段 |
|---|---|---|
| `run` | run 开始/收口 | `terminal`（收口=true） |
| `chatbox_ready` | 渲染层真实首屏可交互（honest first-screen probe：2 帧 rAF + shell/navbar 挂载，无 longtask） | `elapsed_ms`, `ts_renderer`（可选）, `evidence_ref=['probe:first-screen']` |
| `prewarm_started` | 收到 chatbox_ready 并评估资源 | `resource_snapshot`（P1） |
| `prewarm_step` | kernel/bridge/api/models/agent/activation 每步 | `phase_id=step`, `status`, `elapsed_ms` |
| `prewarm_done` / `prewarm_degraded` / `prewarm_skipped` | 预热终态 | `reason`, steps（P1） |
| `eureka_engage_started` | 用户点击 | `prewarm_state`, click_ts（P4） |
| `eureka_step` | 点击链每步 | `phase_id=step`（P1/P4） |
| `eureka_ready` | governance handshake + 首 prompt 接受 | `handshake_ts`, `agent_id`, `evidence_ref`（P1） |
| `eureka_hydrated` | 历史/mirror 水位完成（不阻塞首 prompt） | —（P1） |
| `eureka_error` / `eureka_cancelled` | 失败/取消 | `error_code`, `phase_id`, retryable |

## 三、判定语义（不假绿）

- **`chatbox_ready` 不得要求 kernel/bridge/HSG**（J1）；本 P0 chatbox-only 实测已核 `kernel={} bridge={}`。
- `eureka_ready` **只由主进程运行时协调器**在「governance handshake + 首 prompt 被接受」后裁决（J2）；
  动画/端口/`phase=idle`/`RC=0` 均不得替代（P1 实现）。
- `terminal` 只用于 run 收口；`chatbox_ready` 本身 `terminal=false`。
- UI 只读事件，不补绿；缺事件 = `UNDECIDABLE`（P4 演出）。

## 四、契约自检（红先证）

`test_reports/f43/p0/test_runtime_events.py`（5/5 PASS）：
① 正向：seq 连续 + `chatbox_ready` 字段齐 + terminal 收口；
② 红：破坏 seq 被 `validate_runtime_sequence` 识别；③ 红：非法 status/event 被拒且 emit fail-open 不写盘；
④ 红：缺必填字段被识别；⑤ terminal 幂等。

## 五、落位与后续

- 本波 **dev 侧**：writer 由 `start_dev.py` 的 `_make_runtime_writer` 使用，`chatbox_ready` 在确认首屏后可交互时写入。
- **P1**：由主进程 `EurekaRuntimeManager` 成为 `prewarm_* / eureka_*` 的权威写者；若事件跨入产品侧（渲染层/打包 exe），
  权威 schema 走 **s0601** 落 `public/schema/`（V4 裁决）。
- 信号链（本波）：`App.tsx` honest first-screen probe → `module-top`（renderer log）→ dev stdout → `start_dev` tee
  → `chatbox_ready` JSONL。P1 将改为 renderer→主进程 IPC→JSONL（主进程 owner）。
