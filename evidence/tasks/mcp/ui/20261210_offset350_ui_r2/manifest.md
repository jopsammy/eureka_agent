# MCP 设置页 UI 活测 R2（自动收敛复测）— manifest

- run-id: `20261210_offset350_ui_r2`（复测 F 修复：保存/启用后 UI 有界轮询自动收敛）
- instance: dev-350, `EUREKA_SPECTRUM_OFFSET=350`, `EUREKA_ISOLATION=full`
- ports: vite 5523 / cdp 9683 / api 23683(+23684) / kernel 23686 / bridge 9120 / hsg 9129
- config: `EUREKA_MCP_CONFIG` -> 本目录 `mcp.json`（初始 `servers:{}`）
- provider: present；启动 ready 42.75s（finishedAt 2026-12-10T03:27:25+08:00）
- 起→清理墙钟 ≈115s（≤300s）

## 四锚已读（沿用/复核）
- spec.md / topology.md / tasks.md / checklist.md（D:\eureka_agent\.trae\specs\mcp-capability\，沿用上一轮首个实质动作前逐份读取；本轮复核 F 修复位于 EurekaConfigSettings.tsx）

## F 修复复核（在盘）
`EurekaConfigSettings.tsx`：`MCP_POLL_INTERVAL_MS=750`、`MCP_POLL_MAX_ATTEMPTS=20`（≤15s），`hasConnectingServers`/`shouldContinuePolling`/`startPolling` 有界轮询 + 卸载清理（pollGen/clearTimeout）。

## 复测结果（不点刷新，真实 UI 驱动）
| 用例 | 观察 | 结果 |
|---|---|---|
| MCP 区块可达 | `#/settings/eureka` 命中 `data-eureka-mcp-root` loaded | PASS |
| 添加 fakemcp(local, python+fake_stdio, enabled=true) | 编辑器填写+启用 | PASS |
| 测试连接 | test-result=ok | PASS |
| 保存后即时态 | state=`connecting`（PUT 异步返回） | 预期中间态 |
| 保存→自动 connected | **1.77s** 自动收敛 connected，工具数=「工具 4 个」 | PASS |
| 工具渲染 | 展开含 echo/add/slow/fail | PASS |
| enabled=false 保存→自动 disabled | **0.33s** 自动变 disabled | PASS |
| 重新启用→自动 connected | **1.81s** 自动 connected，工具数=4 | PASS |
| 删除（确认） | 行消失；confirm 对话框出现并被接受 | PASS |

- console：MCP 相关 0、未捕获异常 0；噪声 9（既有 `[bb-probe]`/I18N `agent.instanceBadge.multi`/React DraggableVirtualList setState-in-render，与本功能无关）。
- 截图：01_root / 02_editor / 03_auto_connected / 04_tools / 05_auto_disabled / 06_auto_reenabled / 07_after_delete。

## 结论（四值，仅本 V2 UI 范围；不宣称全局闭合）
- **UI = PASS**：F 的有界轮询生效——保存/启用后无需手动刷新即在 ≤15s 内自动从 connecting→connected（实测 1.77s / 1.81s）并显示工具 4；禁用自动 disabled（0.33s）；删除正常；无 MCP 相关 console 错误。

## 清理
`start_dev --stop --json`：status=stopped, ports_released=true, killed [40852, 25992]；guard_stops kernel/bridge/f34 rc0；health_after=false。
核验：5523/9683/23683/23684/23686/9120/9129 无 LISTENER；PID 40852/25992/39364/39612/23988 全 gone；avail 15084MB。未触共享 23336/8770。

## 证据文件
- `start_dev.json.out` / `stop.json.out`
- `ui_autoconverge.py`、`ui_result.json`
- `screenshots/`（01..07）
- `mcp.json`（临时配置，初始空）
