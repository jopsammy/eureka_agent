# F1 前端增强叶 — 自检 + artifact 预览（2026-12-10）

## 四锚已读
- `D:\eureka_agent\.trae\specs\mcp-capability\spec.md`（折叠指针，原文本于 archive）
- `D:\eureka_agent\.trae\specs\mcp-capability\topology.md`（折叠指针）
- `D:\eureka_agent\.trae\specs\mcp-capability\tasks.md`（折叠指针）
- `D:\eureka_agent\.trae\specs\mcp-capability\checklist.md`（折叠指针）
- `D:\eureka_agent\.trae\specs\mcp-capability\spec-v2.md`（活性契约 §2.2/2.3）
- `D:\eureka_agent\.trae\documents\20261210_模块0_MCP全面增强设置页.md`
- 读取时间：2026-12-10（本叶执行前）

## 本叶范围（不做核/桥）
- 主进程 `EurekaMcpService`：新增 `diagnostics()`（GET /api/mcp/diagnostics）、`artifact(id)`（GET /api/mcp/artifact/<id> → bytes → base64 data URL）；类型。
- preload：`eurekaMcp.diagnostics()` / `eurekaMcp.artifact(id)`。
- 设置页 MCP 区块：「自检」按钮 + 诊断面板 + artifact 预览（仅点击拉取）+ 测试结果 attachments。
- i18n 三语仅 `settings.eureka.mcp.*` 追加 key。
- ipc.ts 未改（diagnostics/artifact 已在 `eurekaMcpService.registerIpcHandlers()` 内注册）。

## 变更文件（严格 AS 列名）
- `cherry-studio-v1.9/src/main/services/EurekaMcpService.ts`
- `cherry-studio-v1.9/src/main/ipc.ts`（无需改动）
- `cherry-studio-v1.9/src/preload/index.ts`
- `cherry-studio-v1.9/src/renderer/src/pages/settings/EurekaConfigSettings.tsx`
- `cherry-studio-v1.9/src/main/services/__tests__/EurekaMcpService.test.ts`
- `cherry-studio-v1.9/src/renderer/src/pages/settings/__tests__/eurekaMcpSettings.test.ts`
- `cherry-studio-v1.9/src/renderer/src/i18n/locales/{zh-cn,en-us,zh-tw}.json`

未触：public/**、.eureka/**、modules/**、Cherry `/settings/mcp`、MCPService.ts、vitest.config.ts、packages/shared/IpcChannel.*。未新建 cherry 文件/路由/菜单。

## 机判锚
- `data-eureka-mcp-self-check`（自检按钮）
- `data-eureka-mcp-diagnostics`（诊断面板，值=idle/loading/loaded/error）
- `data-eureka-mcp-artifact`（artifact 容器，值=artifact id）
辅助锚：`data-eureka-mcp-diagnostics-tool-counts` / `-counters` / `-server` / `-tools` / `-logs` / `-error`、`data-eureka-mcp-artifact-view` / `-image` / `-download` / `-error` / `-probe`。

## 命令结果（经 Python subprocess 调 node）
1. typecheck:node（tsgo -p tsconfig.node.json）
   - 我方文件 0 错误；仅 5 条既存无关错误（BridgeProcessManager / EurekaAgentService.promptModelBinding / blackbox export / idePanelIpc）。
2. typecheck:web（tsgo -p tsconfig.web.json）
   - 我方文件 0 错误（修正一处 `res.data` 可能 undefined 的窄化）；仅 4 条既存无关错误（SemGuiSidebar.f702 / SemGuiInputbarTools.f702 / remarkClickableFilePaths）。
3. 主进程测试 `vitest run --project main .../EurekaMcpService.test.ts` → **20 passed**。
4. 渲染纯逻辑测试 `vitest run --project renderer .../eurekaMcpSettings.test.ts` → **35 passed**（jsdom renderer project，§4.8 U-3=A 例外；不挂载 React 树）。

## 契约实现要点
- `diagnostics()` 走既有 `request()`（GET，JSON 透传；503→`mcp_hub_unavailable`，4xx→`mcp_request_failed`）。
- `artifact(id)`：独立字节路径（`arrayBuffer` → `Buffer.from().toString('base64')`）；`Content-Type` 取主型；`content-length`/实际字节 > `MCP_ARTIFACT_MAX_BYTES`（16MB）→ `mcp_artifact_too_large`；id 白名单正则 + 拒绝 `..`（路径穿越）→ `mcp_bad_request`；不记录 base64。
- UI：artifact 仅在用户点击「查看」时拉取（`artifactState` 三态 loading/loaded/error）；图片 `<img>` 限高 120/限宽 240，非图片给 dataUrl 下载链接；失败降级文本；不一次拉取全部 attachments。

## 残余（不宣称 UI 完整闭合）
- UI 自检/预览的端到端形态由 **V 叶人类活测**确认（CDP 注入 + 观感）；本叶只交付实现 + 纯逻辑/主进程机测。
- 真实桥（K1 并行）未就绪时，自检/artifact 调用 503 会显式显示为错误（按契约编码，不静默）。
- diagnostics/测试结果当前契约未强制返回 attachments；UI 已支持（`hasAttachments`/`normalizeAttachments`），实际呈现取决于上游返回。
