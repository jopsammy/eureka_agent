# MCP 设置页 UI 活测（V2）— evidence manifest

- run-id: `20261210_offset350_ui`
- instance: dev-350, `EUREKA_SPECTRUM_OFFSET=350`, `EUREKA_ISOLATION=full`
- ports: vite 5523 / cdp 9683 / api 23683(+23684) / kernel 23686 / bridge 9120 / hsg 9129
- config: `EUREKA_MCP_CONFIG` -> 本目录 `mcp.json`（初始 `servers:{}`）
- provider: present（start 摘要 credential_present=true）；本次仅 UI+MCP 管理，不驱动模型
- 启动 finishedAt 2026-12-10T03:09:46+08:00（ready 43.9s）；stop finishedAt 2026-12-10T03:20:23+08:00

## 四锚已读（C0）
- D:\eureka_agent\.trae\specs\mcp-capability\spec.md
- D:\eureka_agent\.trae\specs\mcp-capability\topology.md
- D:\eureka_agent\.trae\specs\mcp-capability\tasks.md
- D:\eureka_agent\.trae\specs\mcp-capability\checklist.md
（首个实质动作前逐份读取）

## P0 预检（全绿）
- `GET http://127.0.0.1:9120/healthz` 200，kernelChannel=up，kernelBaseUrl=http://127.0.0.1:23686
- `GET http://127.0.0.1:9120/api/mcp` 200，config_path=本 run 的 mcp.json，repo_root=D:\eureka_agent，servers=[]
- `GET http://127.0.0.1:9683/json/version` 200（Electron 41.2.1 / Chrome 146）

## 方法与器械自检
- Playwright `connect_over_cdp` 在 Electron 41 浏览器级 CDP 握手挂起（WS 已连、15s/45s 均超时）→ 改用页面级 CDP（`/json/list` 目标 ws + websockets，Runtime/Page 域）。
- 点击用 `Input.dispatchMouseEvent` 真实鼠标事件（可信点击）；模态按钮在 `overflowY:auto` 模态内，需 `scrollIntoView` 后重算坐标（首轮因未滚动致点击落空，已修复）。
- 删除确认：`Page.javascriptDialogOpening` 事件 -> `Page.handleJavaScriptDialog{accept:true}`（实测收到 confirm 对话框）。
- 截图器械自检：`screenshots/*.png` 实拍；DOM 摘录 `dom_root_initial.html`。
- 前端入口：HashRouter，路由 `#/settings/eureka`；机判锚 `data-eureka-mcp-*` 全部命中。

## 交互观测（真实 UI）
| 步骤 | 结果 | 证据 |
|---|---|---|
| MCP 区块可达 | PASS `data-eureka-mcp-root`，status=loaded | `screenshots/01_settings_root.png` |
| 添加服务器 | PASS 编辑器开；id=fakemcp / type=local / command=python.exe+fake_stdio_server.py / enabled=true | `02_editor_filled.png` |
| 测试连接 | PASS `data-eureka-mcp-test-result=ok` | `03_test_connection.png` |
| 保存 | PASS 列表出现 fakemcp 行 | `04_connected_row.png` |
| 保存后即时状态 | **未达预期**：state=`connecting`、toolCount=0（UI 不轮询/不自动刷新） | `ui_result.json` checks.connected=false |
| 手动刷新后 | PASS state=`connected`，toolCount=「工具 4 个」，展开含 echo/add/slow/fail | `10_after_refresh_tools.png`, `ui_refresh_check.json` |
| 刷新/重载保持 | PASS 重载后仍存在且 connected | `06_after_reload.png`, checks.persist_reload_connected=true |
| 禁用 | PASS state=disabled | `07_disabled.png` |
| 禁用重载保持 | PASS 重载后仍 disabled | checks.disabled_persist_reload=true |
| 重新启用 | 保存后同样停在 connecting；重载后 connected | checks.reenable_connected=false（即时）/ persist true |
| 删除（确认） | PASS 行消失；confirm 对话框出现并被接受 | `09_after_delete.png`, dialogs=[confirm] |

## 内核侧定性（直接 API 探针，佐证 UI 缺口非内核缺陷）
`api_put_probe.py`：`PUT /api/mcp`(enabled=true) 立即返回 `state=connecting, tools=0`；3s 后 `GET /api/mcp` 返回 `state=connected, tools=4`。
=> 内核异步连接正常；UI 在 PUT 后只渲染一次返回快照，未轮询/未触发刷新，故停在 connecting。

## 结论（四值，仅本 V2 UI 范围；不宣称全局闭合）
- **UI 判定 = FAIL**（隔离缺口）：MCP 区块可达，添加/测试/保存/启用/禁用/删除/持久化/工具列表四件套均真实可用；但「保存/启用后即时显示 connected + 工具数」不成立——UI 保存后停在「连接中」/工具 0，需手动『刷新/重载』后才 connected 并显示 4 工具。属前端 F 侧即时状态刷新缺口（或内核 PUT 未阻塞到应用完成）。
- 其余未出现功能错误；MCP 相关 console 错误 0、未捕获异常 0（仅既有 `[bb-probe]`/I18N missing key/React DraggableVirtualList 既有噪声，与本功能无关）。
- 建议回派 F：保存/启用/删除 PUT 后对状态做短轮询或定时刷新（kernel 异步 apply 后状态收敛），或 kernel PUT 改为 apply 完成再返回。

## 清理
`start_dev.py --stop --json`：status=stopped, ports_released=true, killed [start_dev child 32164, dev 26604]；guard_stops kernel/bridge/f34 均 rc0；健康 after=false。
核验：5523/9683/23683/23684/23686/9120/9129 无 LISTENER；自有 PID 32164/26604/35936/33064/2724 全部 gone；avail 16273MB。

## 过程偏差（如实登记）
- 整轮墙钟约 10.5 分钟（03:09:46 ready → 03:20:23 stop），超过本任务 300s 墙。主因 = Playwright 浏览器级 CDP 挂起后改用页面级 CDP + 首轮模态滚动缺陷修复的器械调试开销；**产品测试动作本身均为真实 UI 驱动**。此项为过程/器械风险，不伪造 PASS。

## 证据文件
- `start_dev.json.out`, `stop.json.out`
- `p0_probe.py`（输出见终端），`api_put_probe.py`
- `ui_driver.py`（Playwright 失败留档）, `ui_driver_cdp.py`, `ui_refresh_check.py`
- `ui_result.json`, `ui_refresh_check.json`
- `dom_root_initial.html`
- `screenshots/`（01,02,03,04,05,06,07,08,09,10,99）
- `mcp.json`（临时配置，初始空）
