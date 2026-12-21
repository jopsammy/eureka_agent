# MCP v2 全面增强 — UI/API 活测（V2/V3）evidence manifest

- run-id: `20261210_offset350_v2`
- instance: dev-350, `EUREKA_SPECTRUM_OFFSET=350`, `EUREKA_ISOLATION=full`
- ports: vite 5523 / cdp 9683 / api 23683(+23684) / kernel 23686 / bridge 9120 / hsg 9129
- PIDs: start_dev 9676 / vite 23836 / private kernel 19284 / bridge 35976(owned=false, offset 私有口) / hsg guardian 33332
- config: `EUREKA_MCP_CONFIG` -> 本目录 `mcp.json`（server `everything` = node + server-everything dist/index.js, enabled=true）
- provider: present；start ready 42.7s（finishedAt 2026-12-10T13:33:56+08:00）；stop finishedAt 2026-12-10T13:37:09+08:00
- 起→清理墙钟 ≈236s（≤300s）

## 必读已读
- `D:\eureka_agent\.trae\specs\mcp-capability\spec-v2.md`（§2.1–2.6 契约、§3 B1–B10）
- 变更档 v2：`.trae/documents/20261210_模块i_MCP全面增强.md`、`.trae/documents/20261210_模块0_MCP全面增强设置页.md`（目录命中；未逐字全读，按 spec-v2 与 F 报告执行）
- F1/F2 证据：`test_reports/mcp/v2/frontend/F1_report.md`、`F2_report.md`（机判锚与 UI 行为）
- 四锚（spec/topology/tasks/checklist）沿用 v1 折叠指针；本轮活性契约以 spec-v2 为准

## API（经桥 9120）— 全 PASS
| 判据 | 结果 |
|---|---|
| `GET /api/mcp/diagnostics` 200 | PASS；enabled=true；servers.everything=connected |
| mcp_tools ≥16 | PASS（20） |
| builtin_tools 含 `mcp_status` | PASS |
| model_tool_count = builtin+mcp | PASS（16+20=36） |
| `GET .../everything/resources` | PASS 200；resources=8；templates=4；capabilities.resources=true |
| `POST .../resources/read` 首个 text URI | PASS 200；内容非空（architecture.md） |
| `GET .../everything/prompts` | PASS 200；prompts=4；capabilities.prompts=true |
| `POST .../prompts/get` simple-prompt | PASS 200；messages 非空 |
证据：`api_result.json` / `api_diagnostics.json` / `api_resources.json` / `api_resource_read.json` / `api_prompts.json` / `api_prompt_get.json`

## UI（CDP 页面级，真实点击）— 全 PASS
| 步骤 | 观察 |
|---|---|
| `#/settings/eureka` MCP 区块 | 命中 `data-eureka-mcp-root`；everything 行存在 |
| 点「自检」 | `data-eureka-mcp-diagnostics=loaded`；tool-counts=`16/20/36`；诊断 server everything `data-state=connected`；展开 mcp 工具 20 条（≥16） |
| 展开「资源/提示」 | resources 列表 8 条；templates 容器可见 |
| 读取首个资源 | `data-eureka-mcp-resource-read-content` 非空（len 2019，architecture.md） |
| 提示列表 | prompts 4 条；`simple-prompt` 获取内容非空（len 49） |
| 编辑 allowedAgents | 字段可见；填 `eureka` 保存 → 行 `data-allowed-agents=eureka`；清空保存 → `__all__`（恢复） |
截图：`screenshots/01_root / 02_self_check / 03_resources / 04_prompts / 05_allowed_agents_eureka / 06_allowed_agents_cleared`

- console：MCP 相关错误 0、未捕获异常 0；噪声 9 条为既有（`[bb-probe]`/I18N `agent.instanceBadge.multi`/React DraggableVirtualList），与本功能无关。

## 四值（仅本 V2/V3 范围；不宣称全局闭合）
- **PASS**：v2 API（diagnostics/resources/read/prompts/get）与 UI（自检/资源/提示/allowedAgents）全部成立，无 MCP 相关 console 未捕获错误。

## 过程偏差（如实登记，非产品缺陷）
- 首次 `mcp.json` 由 PowerShell `Set-Content -Encoding UTF8` 写入带 BOM → 核 JSON 解析拒绝（`/api/mcp` config_error=Unexpected UTF-8 BOM，servers 空）。改用无 BOM（`open(...,encoding='utf-8')`）重写并 `POST /api/mcp/reload` 后 everything 正常连接；未重启实例、未改产品代码。属器械写文件问题。

## 清理
`start_dev --stop --json`：status=stopped, ports_released=true, killed [9676, 23836]；guard_stops kernel/bridge/f34 rc0；health_after=false。
核验：5523/9683/23683/23684/23686/9120/9129 无 LISTENER；PID 9676/23836/19284/35976/33332 全 gone；avail 11409MB。未触共享 23336/8770、现有实例。

## 残余
- 仅验证 local/stdio（server-everything）；remote/OAuth（Wave C）未测。
- allowedAgents 仅验证 UI 落盘（eureka / __all__），未验证按 agent 过滤效果（B8 过滤属核侧，另有测试）。
- artifact 预览（F1）本轮未触发真实 image/audio（server-everything 首个资源为文本）；属 spec-v2 Wave A UI，可由后续 artifact 专用用例覆盖。
