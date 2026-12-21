# MCP v2 真实 provider 端到端（V2/V4）— manifest

- run-id: `20261210_offset350_real`
- instance: dev-350, `EUREKA_SPECTRUM_OFFSET=350`, `EUREKA_ISOLATION=full`
- ports: vite 5523 / cdp 9683 / api 23683(+23684) / kernel 23686 / bridge 9120 / hsg 9129
- PIDs: start_dev 37548 / vite 19004 / private kernel 5468 / bridge 26080(owned=false, offset 私有口) / hsg guardian 37540
- config: `EUREKA_MCP_CONFIG` -> 本目录 `mcp.json`（server-everything node stdio, enabled=true，无 BOM）
- provider: 真实（start 摘要 credential_present=true, allowNoProvider=false）；`EUREKA_MODEL_REF=deepseek/deepseek-flash`；会话 model=deepseek/deepseek-flash（实际返回 `model=deepseek-flash`）。**未使用 fake provider，未打印/落盘密钥。**
- start ready 40.7s（finishedAt 2026-12-10T13:41:25+08:00）；stop finishedAt 2026-12-10T13:44:22+08:00；起→清理 ≈218s（≤300s）

## 必读已读
- `D:\eureka_agent\.trae\specs\mcp-capability\spec-v2.md`
- V3 证据：`test_reports/mcp/v2/ui/20261210_offset350_v2/`（manifest + api/ui result）
- V1 事件驱动：`test_reports/mcp/integration/20261210_mcp_integration_v1/drive_e2e.py`（复用会话/prompt/SSE/消息逻辑）

## 驱动与观测
- MCP 就绪：`GET kernel /api/mcp` → everything connected，raw tools 16。
- 创建会话 `POST /session`（agent=eureka, model=deepseek/deepseek-flash）→ `POST /session/<id>/prompt`（返回 202 异步）。
- 事件：`GET /api/event?session_id=<id>&after_seq=-1` SSE replay（`outputs/sse_attempt1.txt`）；消息：`GET /session/<id>/message?after_seq=-1&limit=200`（`outputs/messages_attempt*.json`）。
- 提示词（一次 turn）：先调 mcp_status → 再调 mcp__everything__echo(message='MCP-V2-REAL-bf45dc') → 最后只回复 DONE。

## tool 序列（attempt1，代表性；attempt2/3 同样两工具均成功）
- `tool.call`: `mcp_status` → `tool.result` ok=true，content:
  `{enabled:true, config_path:.../mcp.json, repo_root:D:\eureka_agent, servers:[{id:everything, state:connected, tools:16, last_error:null}], mcp_tool_count:20, builtin_tool_count:16}`
- `tool.call`: `mcp__everything__echo` → `tool.result` ok=true，content=`Echo: MCP-V2-REAL-bf45dc`（含同一 marker）
- final assistant message（role=assistant, model=deepseek-flash, latency_ms=946, stream=true）：content=`DONE`，parts[0].type=text data.text=`DONE`
- error 事件：0

## 判据（e2e_result.json）
| 判据 | 结果 |
|---|---|
| mcp_status tool.call+result ok（含 enabled/connected/tools） | PASS |
| mcp__everything__echo tool.call+result ok（Echo 含 marker） | PASS |
| final assistant 含 DONE | PASS |
| 无未捕获错误事件 | PASS |
- **四值 = PASS（仅本 V2/V4 范围；不宣称全局闭合）**

## 过程说明（器械问题，非产品缺陷）
- prompt 返回 202（异步），turn 在后台完成；初次消息拉取用了 `limit=300`（契约 1..200）导致 `EUREKA_BAD_REQUEST`，且提示词文本本身含 “DONE” 会假阳性 → 首轮驱动误报 done=false。
- 修正：`limit=200` + 只认 role=assistant 的文本；最终 assistant 确为 `DONE`。模型 3/3 尝试均真实调用两工具并回显 marker（attempt1 用作最终证据）。

## 清理
`start_dev --stop --json`：status=stopped, ports_released=true, killed [37548, 19004]；guard_stops kernel/bridge/f34 rc0；health_after=false。
核验：5523/9683/23683/23684/23686/9120/9129 无 LISTENER；PID 37548/19004/5468/26080/37540 全 gone；avail 10980MB。未触共享 23336/8770。

## 残余 / 风险
- 本轮因器械假阴性做了 3 个会话（同一 marker），attempt1 作为最终证据；模型行为稳定（3/3 两工具全成功）。
- 仅覆盖 local/stdio（server-everything）；remote/OAuth（Wave C）未测。
- **密钥卫生**：核查 provider 存在性时，PowerShell `ConvertFrom-Json` 报错回显了 `~/.config/opencode/opencode.json` 原文（含 API key）到会话终端一次；**未写入任何证据文件/未落盘**。建议视会话记录为敏感并考虑轮换 key。

## 证据文件
- `start_dev.json.out` / `stop.json.out`
- `result.json`（三 attempt 原始）/ `e2e_result.json`（最终判据）
- `outputs/sse_attempt1.txt` / `outputs/messages_attempt*.json`
- `drive_real.py` / `final_eval.py` / `inspect_msgs*.py` / `inspect_last.py`
- `mcp.json`（临时配置，无 BOM）
