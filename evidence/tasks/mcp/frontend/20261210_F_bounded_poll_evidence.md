# MCP 前端管理面（叶 F）· V2 缺陷修复：有界状态收敛（bounded poll）· 证据

- 时间：2026-12-10（第二轮，叶 F 续接）
- 缺陷：设置页保存/启用/禁用/重载后，`PUT /api/mcp` 返回异步 apply 的早期快照（`state=connecting`、工具数 0），UI 仅 setSnapshot 一次，不自动收敛；点「刷新」才变 `connected/tools=4`。
- 证据来源（V2）：`test_reports/mcp/ui/20261210_offset350_ui/`（`ui_result.json` / `ui_refresh_check.json` / 截图）+ 内核侧 3s 后 GET 已 connected/tools=4。
- 修复范围：**仅前端**，不改核/桥/preload/main 服务；不改变整份 PUT 语义；不引入乐观假 connected。

## 变更文件 / 区段

| 文件 | 区段 | 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/settings/EurekaConfigSettings.tsx` | MCP helper 区段 | 新增纯函数 `hasConnectingServers` / `nextPollDelayMs` / `shouldContinuePolling` + 常量 `MCP_POLL_INTERVAL_MS=750` / `MCP_POLL_MAX_ATTEMPTS=20` |
| 同上 | `EurekaMcpSettings` 组件 | 新增 `useRef` 轮询句柄（timer/gen/mounted）+ 卸载清理 effect + `stopPolling` + `startPolling`；`refresh` / `persist`（保存/开关/删除/编辑保存）/ `handleReload` 成功后启动轮询 |
| `cherry-studio-v1.9/src/renderer/src/pages/settings/__tests__/eurekaMcpSettings.test.ts` | 追加 | 新增 9 个纯逻辑用例（`hasConnectingServers` / `nextPollDelayMs`+上限 / `shouldContinuePolling` / 终止模拟） |

未改：`preload/index.ts`、`main/ipc.ts`、`EurekaMcpService.ts`、核/桥、`public/**`、i18n、`vitest.config.ts`。无须新增 i18n key（沿用既有 `statusConnecting`「连接中」，行内状态标签照常显示）。

## 轮询行为说明

- 触发：`refresh`（含初始加载）/ `persist`（保存、启用、禁用、删除、编辑保存）/ `reload` 成功 → `setSnapshot(返回快照)` 后调用 `startPolling(seed)`。
- 起点判定：`shouldContinuePolling(seed.servers, 0)` 为假（无 `connecting`）→ 不轮询（如仅禁用/已连接）。
- 节奏：`nextPollDelayMs = 750ms`，每 tick 调 `mcpApi.get()` 并 `setSnapshot`；`shouldContinuePolling(next.servers, attempt) = attempt < 20 && hasConnectingServers(...)`。
- 终止（三重）：① 无 `connecting`；② 达上限 `MCP_POLL_MAX_ATTEMPTS=20`（≈15s，`20×750=15000ms`）；③ 组件卸载（cleanup 置 `mounted=false` + 世代号自增 + `clearTimeout`）。
- 防陈旧/重叠：每次 `startPolling`/`stopPolling` 自增 `pollGenRef` 并清理旧 timer；tick 在 `await` 后校验 `mounted && gen` 一致，不一致即丢弃（防 setState after unmount / 旧循环回写）。
- 页面可用性：轮询不再置 `busy`（只单次 GET/PUT 请求期间 busy），轮询期间页面不禁用；轮询 GET 失败 → `setError` 显式呈现并停止（不假绿、不吞错）。
- 语义不变：仍整份 `servers` PUT；`connected` 只来自内核返回快照，绝不本地臆造。

## 测试与类型检查（命令与结果，cwd=`D:\eureka_agent\cherry-studio-v1.9`）

> 均经 Python `subprocess` 调 `node.exe`（本机 PowerShell 直调 node 被拦）。

1) renderer 纯逻辑（本轮新增用例）
```
python -c "import subprocess,sys; r=subprocess.run(['node','node_modules/vitest/vitest.mjs','run','--project','renderer','src/renderer/src/pages/settings/__tests__/eurekaMcpSettings.test.ts'],cwd=r'D:\eureka_agent\cherry-studio-v1.9'); sys.exit(r.returncode)"
```
结果：**28 passed**（原 19 + 新增 9），Duration ≈ 18s。stderr 的 xterm canvas / notes path 为既有环境噪音，不影响断言。

2) main 服务单测（应不受影响）
```
python -c "import subprocess,sys; r=subprocess.run(['node','node_modules/vitest/vitest.mjs','run','--project','main','src/main/services/__tests__/EurekaMcpService.test.ts'],cwd=r'D:\eureka_agent\cherry-studio-v1.9'); sys.exit(r.returncode)"
```
结果：**10 passed**，Duration ≈ 1.5s。

3) 类型检查（tsgo）
```
node node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.web.json --composite false
node node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.node.json --composite false
```
- web：本变更文件零报错；仅 4 处**既存、无关**测试文件报错（`SemGuiSidebar.f702` / `SemGuiInputbarTools.f702` / `remarkClickableFilePaths.test`）。
- node：本变更文件零报错；仅 3 处**既存、无关**文件报错（`EurekaAgentService.promptModelBinding.test.ts` / `blackbox/__tests__/export.test.ts` / `idepanel/idePanelIpc.ts`）。

## 残余风险

- 本叶仅交付修复 + 纯逻辑单测；V2 完整 UI 重测（真实内核 + 桥，验证保存后自动收敛到 connected/tools）由主线程安排后续叶执行，**本叶不宣称 UI 已闭合**。
- 轮询为客户端有界兜底：若内核异步 apply 超过 15s（20 次上限），UI 将停在最后一次 `connecting` 并停止轮询；真实收敛仍需用户「刷新」或等待后续端点推送（未来若内核提供状态推送/SSE 可替代轮询）。
- 轮询以整份 `GET /api/mcp` 拉取，频率 750ms/次、上限 20 次，单次操作最坏约 15s 窗口；多实例/多服务器时负载极小（只读快照）。
