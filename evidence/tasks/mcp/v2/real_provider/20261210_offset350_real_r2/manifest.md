# MCP v2 真实 provider E2E — R2（SB-B 修正重跑）— manifest

- run-id: `20261210_offset350_real_r2`（旧目录 `../20261210_offset350_real/` 已加 `README_SB-B_historical.md`，保留为历史，不作 PASS）
- instance: dev-350, `EUREKA_SPECTRUM_OFFSET=350`, `EUREKA_ISOLATION=full`
- ports: vite 5523 / cdp 9683 / api 23683(+23684) / kernel 23686 / bridge 9120 / hsg 9129
- PIDs: start_dev 40772 / vite 28760 / private kernel 13308 / bridge 28468(owned=false, offset 私有口) / hsg guardian 34236
- config: `EUREKA_MCP_CONFIG` -> 本目录 `mcp.json`（server-everything node stdio, enabled，无 BOM）
- provider: 真实（start 摘要 credential_present=true, allowNoProvider=false）；`EUREKA_MODEL_REF=deepseek/deepseek-flash`；会话 model=deepseek/deepseek-flash（实际 `model=deepseek-flash`）。**未用 fake provider；本轮未读取/打印/落盘密钥**（仅凭 start_dev 摘要判断 provider 存在）。
- start ready 45.9s（finishedAt 2026-12-10T14:02:06+08:00）；stop finishedAt 2026-12-10T14:04:27+08:00；起→清理 ≈187s（≤300s）

## 四锚已读
- `D:\eureka_agent\.trae\specs\mcp-capability\spec-v2.md`
- V3 证据：`test_reports/mcp/v2/ui/20261210_offset350_v2/`
- V1 事件驱动：`test_reports/mcp/integration/20261210_mcp_integration_v1/drive_e2e.py`
- 本轮 SB-B 修正约束（GN-004）：limit=200、assistant-only DONE、raw 落盘、terminal 等待、单一 verdict

## SB-B 修正要点（对比旧目录）
- 消息拉取 `limit=200`（合法上限 1..200），每次 poll 原始 JSON 落盘 `outputs/messages_raw_poll01..08.json`（合法 `{session_id,messages,next_cursor}`，非错误体）。
- final assistant 仅从 `role=assistant` 的 content/parts(text) 提取，排除 user prompt 中的 “DONE”。
- 等待终态：`terminal_seen=true`（SSE `session.status idle` 或 `message.assistant` 文本含 DONE）。
- 单一 `result.json` 单一 verdict（不再派生 PASS）。

## tool 序列（真实 turn）
- `skill`（模型自选，无害）→ `mcp_status` → `mcp__everything__echo`
- `mcp_status` tool.result ok=true，content：
  `{enabled:true, servers:[{everything, connected, tools:16, last_error:null}], mcp_tool_count:20, builtin_tool_count:16, config_path:.../mcp.json}`
- `mcp__everything__echo` tool.result ok=true，content=`Echo: MCP-V2-REAL2-8d4ac8`（marker）
- final assistant（role=assistant，model=deepseek-flash）：content=`DONE`（提取为 `DONEDONE`=content+part text 拼接，含 DONE）
- error 事件：0

## 判据（result.json）
| 判据 | 结果 |
|---|---|
| mcp_status tool.call+result ok 且含 connected / 16 tools | PASS |
| mcp__everything__echo tool.call+result ok 且含 marker | PASS |
| assistant 文本含 DONE（raw 可复算：messages_raw_poll08.json assistant 序列 [None,'', 'DONE']） | PASS |
| 无未捕获错误 | PASS |
- **四值 = PASS（仅本 V2/V4-R2 范围；不宣称全局闭合）**

## 直接 MCP 探针（不经模型）— gzip-file-as-resource
- 用 `mcp_client.open_client('everything', cfg)` 直连同一 server；`list_tools` 找到 `gzip-file-as-resource`；args=`{data:'data:text/plain;base64,...', outputType:'resource'}`。
- 结果：不抛；`attachments`=1；content=`[blob: artifact e970e63eec8c360b]`；content 无 base64（正则 200+ base64 run 与 `;base64,` 均不命中）。
- 证据：`outputs/gzip_probe.json`；判据 no_throw/attachments_present/content_no_base64/artifact_marker_in_content 全 PASS。

## 清理
`start_dev --stop --json`：status=stopped, ports_released=true, killed [40772, 28760]；guard_stops kernel/bridge/f34 rc0；health_after=false。
核验：5523/9683/23683/23684/23686/9120/9129 无 LISTENER；PID 40772/28760/13308/28468/34236 全 gone；avail 9206MB。未触共享 23336/8770。

## 残余 / 风险
- 仅覆盖 local/stdio（server-everything）；remote/OAuth（Wave C）未测。
- 模型本次额外调用 `skill` 工具（无害，不影响断言）；echo/mcp_status 均真实成功。
- 密钥卫生：本轮未读取/打印/落盘 provider 配置（对比上一轮的历史泄露事件，见旧目录 README；如担心上一轮会话记录，仍建议轮换 key）。

## 证据文件
- `start_dev.json.out` / `stop.json.out`
- `result.json`（单一 verdict + checks + polls 摘要）
- `outputs/messages_raw_poll01..08.json`（原始 GET 响应，limit=200）
- `outputs/sse_raw.txt`（SSE 原始；含 session.status idle 终态）
- `outputs/gzip_probe.json`
- `drive_r2.py` / `gzip_probe.py` / `mcp.json`
