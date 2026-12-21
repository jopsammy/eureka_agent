# R15 W1-E6 证据：原生 `session.terminal` 送达 + canonical `session.status` + 去静默降级

- 任务：R15 W1-E6（叶；U-2 = A）
- 变更档：`.trae/documents/20261118_模块0_原生terminal送达.md`（issue_id `模块0-20261118-11`）
- 写面：`modules/模块0_核适配层/u0_kernel_adapter.py`、`u0_http_bridge.py`、新增
  `test_r15_native_terminal.py`、cherry 新增 `EurekaAgentService.r15NativeTerminal.test.ts`
- 未触碰：`public/**`、`modules/模块12/**`、`.trae/specs/**`、`current-note.md`
- 未起 dev / live；未重启共享核/桥；未 kill 任何进程；未调 1200/500/120 常量

---

## 一、结论（三值）

**已闭合（本叶交付面）**：核 durable `session.terminal` 经**原生** `/api/event` 增量通道
到达桥，合成 canonical `session.status`（`runId="rs<run_start_seq>"`），旧 `session.idle`
降为 legacy 边缘视图；terminal 标记但 envelope 不完整时**不再静默降级**为普通 idle，
改为 `bridge.terminal_projection_unavailable`（fail-closed，不可清 busy）。红先证两跑 +
全部回归无损。

> 叶不越级宣称集群闭合：A-2/A-3 复测与 GN-004 观察由上层/后续节点承接。

---

## 二、假设 → 证据（file:line）→ 判定

| # | 假设 | 证据 | 判定 |
|---|---|---|---|
| H1 | 桥/适配当前只订阅 compat `/event`，envelope 无 `appended_at_ms/seq/durable` ⇒ TX 投影失败 ⇒ 静默降级 | 适配层 `connect_event_stream` `u0_kernel_adapter.py:2008`（原）→ `_iter_sse_events`→`_map_v1_event`；`_terminal_compat_raw` 需 `confirmed_at/appended_at_ms`（`_terminal_compat_raw`）→ `None` → 旧 `session.idle` 分支回退 `{sessionID,status:"idle"}` | **成立**（RED 实证：同输入输出普通 idle） |
| H2 | 核原生 `/api/event` 为 durable store-tail，terminal 行含 `appended_at_ms/seq` | `modules/模块i_EurekaProkaryon/session/http_api.py:598-686`（`_serve_sse`）；`:429-431` `/api/event` → raw row `:670-674`；`:155-168` `/event` 仅 `{id,type,properties}` | **成立** |
| H3 | 既有 TX-MAP 单发契约与新 canonical 帧的兼容面 | TX-MAP 仅 `session.terminal`/terminal-idle → 单一 compat idle；canonical 走**独立原生通道**，不进入 TX-MAP，不双发非终态帧 | **成立**（回归 24/24 + 39/39 绿） |
| H4 | mirror 是否认 `session.status` 的 `state/terminal` 字段 | `EurekaAgentService.ts:4466-4474`：`session.status` + `data.status="idle"` ⇒ busy=false；`mirrorTerminalEventOf:4338-4369` 只认 `session.terminal`/terminal-bearing idle；unavailable 两路皆不识别 | **成立 → cherry 无产品改动**（Q-1 回答：canonical 形状不需要 mirror 扩展） |
| H5 | 去重键 / run 身份在桥侧的可用性 | `u0_http_bridge.py::_bp3_run_scope`（`(session, rs<run_start>)`，seq>run_start）与 BP-4 `_bp4_run_start_seq_get`；`None` 分支存在 | **成立**（runId=null 仍送达用例绿） |

---

## 三、改动清单

| 文件 | 改动 |
|---|---|
| `u0_kernel_adapter.py` | ① `_iter_sse_raw` 抽取（`_iter_sse_events` 语义逐字不变）+ `EventStreamHandle.aiter_raw()`；② `connect_native_event_stream()`（`GET /api/event`，非 2xx fail-closed）；③ 新增 `TERMINAL_PROJECTION_UNAVAILABLE_TYPE`、`_terminal_compat_failure_reason`、`_terminal_unavailable_frame`、有界诊断去重；④ `_map_v1_event` 的 terminal-bearing `session.idle` 分支：投影失败 → 显式诊断（不再回退普通 idle） |
| `u0_http_bridge.py` | ① `_Bp3NativeTerminalCanonicalizer`（canonical + legacy edge + duplicate/unavailable 诊断；run 身份/exactly-once/历史回放抑制）；② `_native_terminal_pump` + `_stream_events` 接入（per-client、单连接、无独立重连）；③ `_BridgeServerMetrics` 7 个 add-only counters + `bridgeCounters` |
| `test_r15_native_terminal.py`（新增） | 16 用例（适配层诊断 / canonical 形状 / exactly-once / 历史抑制 / 端到端 fake 核 + 桥 / counters）+ `--red-before` + 器械自检 |
| `test_u0_terminal_mapping.py`（改既有 1 例） | `test_compat_idle_missing_v2_falls_back_to_legacy_status` → `..._is_explicit_diagnostic`（Guardrail ⑥：钉旧缺陷契约的用例随裁决更新，非放宽） |
| cherry `EurekaAgentService.r15NativeTerminal.test.ts`（新增） | 4 用例：canonical 清 busy（含 runId=null）、unavailable 不清 busy、诊断后 canonical 仍生效 |
| `.trae/documents/20261118_模块0_原生terminal送达.md` | 本变更档（先文档后改） |

### 帧形状

canonical（唯一真相；每 terminal 一次）：

```json
{
  "type": "session.status",
  "sessionID": "ses_...",
  "runId": "rs<run_start_seq> | null",
  "state": "terminal",
  "status": "idle",
  "seq": 9,
  "terminal": {
    "reason": "completed",
    "confirmedAt": "<ISO8601 from native appended_at_ms>",
    "eventId": "evt_...",
    "seq": 9,
    "terminal_event_id": "evt_..."
  },
  "data": { "sessionID": "...", "status": "idle", "state": "terminal", "runId": "...", "seq": 9, "terminal": { } }
}
```

legacy edge（旧视图，幂等）：`type="session.idle"`、`source_type="session.terminal"`、
`legacy=true`、`terminal` 对象 snake/camel 双名。

diagnostic（fail-closed，**不含 status**，不可清 busy）：
`type="bridge.terminal_projection_unavailable"`、`reason`、`fail_closed=true`、`confirmed=false`。

duplicate（有界去重）：`type="bridge.post_terminal_event"`、
`action="duplicate_terminal_not_projected"`、`duplicate=true`、`runId`。

### 去重 / run 身份规则

- run 可判定（`seq > BP-4 run_start`）：键 = `(sessionId, runId)`；同 run 第二次 terminal
  → 只出 duplicate diagnostic。
- run 不可判定：只按 `terminal_event_id` 有界去重；**不同 terminal 事件视为可能的新 run**
  （不按 session 封口）。
- 历史回放抑制：原生全局流从 `after_seq=-1` 回放；run 不可判定时仅接受
  `appended_at_ms >= 订阅基线` 的行（防历史 terminal 造成假 idle）。
- 适配层诊断按 terminal 事件 id 有界去重（10000 FIFO），防 compat 历史回放刷屏。

---

## 四、红先证（两跑制）

### RED（修复前代码，`red/red_before.json`）

| 用例 | 反事实断言 | 结果 |
|---|---|---|
| `red_no_silent_idle` | 真实核 compat 形状（仅 `terminal_seq`）不得产出可清 busy 的普通 idle，且必须有 fail-closed 诊断 | **AssertionError（缺陷复现）**；观测输出 `out_types=["session.status"]`、`out_status=["idle"]` |
| `red_canonical_delivered` | 原生 durable 行必须送达恰 1 条 canonical | **AssertionError（缺陷复现）**；`out_types=["session.status"]`（无 terminal 身份） |

器械自检（RED）：`adapter_plain_idle_for_terminal=1`（观测动作确实发生）、
`canonical_frame_count=0`（无原生通道）。红归因锚：
- defect stack：`AssertionError` 原文 + 产品符号 `_map_v1_event`（旧 :2749-2762）
- log line：观测输出（plain `session.status`/`idle`）
- state snapshot：输入 compat 形状（丢弃 `seq/appended_at_ms/durable`）→ 输出普通 idle
- 归因论证：compat envelope 丢字段（`http_api.py:155-168`）→ `_terminal_compat_raw=None`
  → 旧回退分支；三件套排除测试自身写坏（同一输入在修复后出诊断/原生行出 canonical）。

### GREEN（修复后，`green/green_summary.json`）

`tests_run=16, failures=[], errors=[], green_ok=true`。红绿对照：
同一 RED 断言在修复后转为「诊断帧存在且无 status」/「canonical 恰 1 帧」，且新增
legacy edge、exactly-once、历史抑制、端到端桥用例全绿。

---

## 五、回归数字（F40 唯一入口）

| 套件 | 结果 |
|---|---|
| `test_u0_terminal_mapping.py` | 13 tests OK（含 1 例按 Guardrail ⑥ 更新） |
| `test_u0_bridge_terminal_projection.py` | 24 tests OK（16 green + 8 red judges） |
| `test_u0_bridge_compat_reconcile.py` | 39 tests OK（25 green + 18 red judges，K2C=0 保持） |
| `test_u0_http_bridge.py` | 79 tests OK |
| `test_r15_run_scope_terminal.py` | 13 tests OK |
| `test_r15_stop_fresh_read.py` | 4 tests OK |
| `test_u0_blackbox.py`（额外安全面） | OK |
| cherry `EurekaAgentService.w2BusyPush.test.ts` | 8 passed |
| cherry `EurekaAgentService.r15MirrorTerminal.test.ts` | 10 passed |
| cherry `EurekaAgentService.r15NativeTerminal.test.ts`（新增） | 4 passed |
| cherry `EurekaAgentService.r15StopFresh.test.ts` | 7 passed |

> `test_u0_http_bridge.py` 首次复跑触发 adapter 默认 30s stall（无输出增长，疑似输出缓冲/
> 长尾）；`--stall-s 60` 复跑 79/79 OK（48s）。该次未报产品红/绿，按器械参数复跑登记。

---

## 六、器械自检

`green/green_summary.json.instrument`：

```json
{
  "native_frame_count": 5,
  "canonical_frame_count": 3,
  "legacy_frame_count": 3,
  "adapter_diagnostic_count": 2,
  "adapter_plain_idle_for_terminal": 0,
  "canonical_double_emit": {},
  "canonical_double_emit_count": 0,
  "canonical_per_instance": [1, 0],
  "canonical_per_instance_double": false,
  "observation_occurred": true
}
```

- native 帧计数 > 0（5）✔
- canonical 发射 = 1/terminal（per-instance [1, 0]）✔
- double-emit 计数 = 0 ✔
- 修复后 terminal 标记→普通 idle = 0 ✔
- 端到端：fake 核 audit 确认收到 `GET /api/event`；桥 `/healthz.bridgeCounters`
  `terminalNativeFrames / terminalCanonicalEmitted / terminalLegacyEdgeEmitted >= 1` ✔

`public/` 未改：本回合无任何写操作指向 `public/**`；审计 = `public/**` 最大 mtime
`2026-11-17T02:30:17Z`（早于本回合 `2026-11-18T04:40:00Z` 起跑），见
`public_fingerprint_now.json`（当前聚合指纹，供后续比对）。

---

## 七、未闭合 / 裁决

1. **原生订阅无独立重连**：单次连接；核重启/断流由 cherry SSE 重连驱动新泵。若需
   桥内独立指数退避，另开增量（不在本叶裁决面）。
2. **历史基线抑制**：订阅前发生且 run 起点不可判定的 terminal 视为历史不补发
   （run 可判定时不受影响）。这是「防止历史 terminal 假 idle」与「补发旧终态」的取舍。
3. **兼容面重复 legacy**：若核 compat 同时给出完整 terminal（E7 部署后），可能出现
   canonical + 两条 legacy idle；canonical 唯一真相、legacy 幂等（mirror terminal-id 有界去重），
   不属「非终态重复」。如需单条 legacy，另开跨通道 legacy 去重（非本叶验收项）。
4. **Q-1（cherry mirror 是否需扩展）**：**不需要**。canonical 走 `session.status(status="idle")`
   既有清 busy 路径；`unavailable` 非 terminal/非 status，mirror 不产生证据。新增测试钉住。
5. **typecheck**：新增 cherry 文件为测试文件，vitest transform 通过；未单独跑全量 tsgo
   （重载、非本叶验收项，登记为未观测面）。

---

## 八、time_wall 与越墙

- 单命令 ≤30s；单测试 ≤120s/案；整轮 ≤300s（F40 已按 `--approved-overrun` 审批）。
- 本叶无越墙运行；`test_u0_http_bridge.py` 单轮 47.7s（stall 复跑参数 60s，未越整轮墙）。
- 资源：avail ≥ 6144MB、进程树 RSS < 1GB（adapter resources.json 记录）。
- 清理：所有 ephemeral server 由测试 shutdown/close；adapter `orphans.json` 全空；
  今日编译生成的 `.pyc` 已删除。
