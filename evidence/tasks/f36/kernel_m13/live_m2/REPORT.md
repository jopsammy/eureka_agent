---
timestamp: "2026-10-24 12:45:00"
issue_id: "模块0-20261024-M13-LIVE-M2"
status: "已完成（M2 真机证据；W1-β 未闭合）"
related_files:
  - "d:/eureka_agent/test_reports/f36/kernel_m13/live_m2/evidence.json"
  - "d:/eureka_agent/opencode/packages/schema/src/cancel-reason.ts"
  - "d:/eureka_agent/opencode/packages/opencode/src/tool/task.ts"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
affected_modules: ["模块0"]
---

# M13 · M2 终止投影真机证据（2026-10-24）

> **性质**：M13 内核部署后的**真实模型 + 真实子代理 + 真实人工终止**链证据。非 fake provider、非测试内重建。
> **结论**：**M2（父 task error 结构化 terminal）通过**；父会话 user message 增量 = 0；H1=A / H2=E / H4 在本链成立。
> **未覆盖**：M3（后台 task-result continuation）、root auto-repacing、UI 视觉/回放（R5）。

## 1. 环境

| 项 | 值 |
|---|---|
| 内核 | `opencode.exe serve --port 4096`，pid 24264，version `0.0.0-dev-202610240406`（M13 重建） |
| 桥 | `EurekaU0Bridge/1.0`，pid 33452，port 8770，kernelChannel=up，guard pid 25456 |
| 模型 | `Cherry-deepseek / deepseek-flash`（真实调用，父会话 assistant 有 reasoning/text） |
| 父会话 | `ses_e93ca8030ffeC5yOdw7lR60p8Z`（agent=eureka） |
| 子会话 | `ses_e93ca6ee9ffeRGQ6q6ku4zw4s7`（task/general，执行 `sleep 300`） |
| 终止 | `POST /api/session/{child}/interrupt` body `{terminal: {8 字段}}`；frameId=`live-m2-probe-1`，note=`R5 M2 probe note`，cause=`human_terminated` |

## 2. 证据（父会话 task tool part）

- `state.status = "error"`（终止确证）
- `state.metadata.cancelReason.source = "human"`
- `state.metadata.cancelReason.terminal = { frameId, state:"cancelled", cause:"human_terminated", actor:"human", confirmedAt, note, tags, reasonCode }`（8 字段，与请求同值）
- `state.error` 文本含 terminal 投影 + `child session ... was cancelled (reason=interrupted, source=human, silent 0s)`
- 父会话 `type==="user"` 消息数 = **1**（仅原始 prompt；无额外父 user message）
- 终止后 `/api/session/status` busy = `[]`（子会话已停）

完整 JSON = `test_reports/f36/kernel_m13/live_m2/evidence.json`。

## 3. 合同映射

| 裁决 | 本链证据 |
|---|---|
| H1=A | terminal.state=cancelled + cause=human_terminated + actor=human |
| H2=E | 单条 record 同帧进入父 task error；note/tags/reasonCode 同帧 |
| H4 | 父 task error（结构化 tool_result）；父 user message 增量 0；无 child→parent 裸 prompt |
| M2 | `CancelReason.source=human` + `CancelReason.terminal`；父 LLM 可见 |
| M13 | `frameId` 贯穿；record 字段集 8 子集；无 frame/receipt 双对象 |

## 4. 残余

- M3（后台 `task.ts` cancelled → `synthetic:true`+`taskResult:true`+`frameId` 注入）未构造真机；需后台子代理场景。
- root auto-repacing（H4 窄例外）仍仅 fake provider 证据；真实路径待 R5。
- UI 层（Cherry 渲染）未在本链验证；R5 CDP MDLT 负责。
- 本证据不宣称 f34 final / W1-β 闭合。
