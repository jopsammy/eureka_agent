# F2 前端增强叶 — resources/prompts 浏览 + per-server allowedAgents（2026-12-10，Wave B）

## 四锚已读 + spec-v2 已读
- `D:\eureka_agent\.trae\specs\mcp-capability\spec.md`（折叠指针）
- `D:\eureka_agent\.trae\specs\mcp-capability\topology.md`（折叠指针）
- `D:\eureka_agent\.trae\specs\mcp-capability\tasks.md`（折叠指针）
- `D:\eureka_agent\.trae\specs\mcp-capability\checklist.md`（折叠指针）
- `D:\eureka_agent\.trae\specs\mcp-capability\note.md`（折叠指针）
- `D:\eureka_agent\.trae\specs\mcp-capability\spec-v2.md`（活性契约 §2.5 resources/prompts meta-tools、§2.6 allowedAgents、§3 B7/B8）
- `D:\eureka_agent\.trae\documents\20261210_模块0_MCP全面增强设置页.md`
- 读取时间：2026-12-10（本叶执行前）

> 支线四锚已于 2026-12-10 program-level 闭合折叠；本叶为人类「全面增强」授权的 Wave B 增量，不改冻结区。

## 本叶范围（前端；不做核/桥）
- 主进程 `EurekaMcpService`：新增 `resources(id)` / `readResource(id,uri)` / `prompts(id)` / `getPrompt(id,name,args)`；类型；IPC 通道 4 条（自注册，`ipc.ts` 未改）。
- preload：`eurekaMcp.resources/readResource/prompts/getPrompt`（统一信封；错误显式）。
- server config 新字段 `allowedAgents: string[]`（缺省 [] = 全部）。
- 设置页 MCP 区块：服务器行「资源/提示」展开 + 读取/获取 + allowedAgents 展示；编辑模态 allowedAgents 输入。
- i18n 三语仅 `settings.eureka.mcp.*` 追加 key。

## 变更文件（严格 AS 列名）
- `cherry-studio-v1.9/src/main/services/EurekaMcpService.ts`
- `cherry-studio-v1.9/src/main/ipc.ts`（无需改动；F1 未改，service 自注册）
- `cherry-studio-v1.9/src/preload/index.ts`
- `cherry-studio-v1.9/src/renderer/src/pages/settings/EurekaConfigSettings.tsx`
- `cherry-studio-v1.9/src/main/services/__tests__/EurekaMcpService.test.ts`
- `cherry-studio-v1.9/src/renderer/src/pages/settings/__tests__/eurekaMcpSettings.test.ts`
- `cherry-studio-v1.9/src/renderer/src/i18n/locales/{zh-cn,en-us,zh-tw}.json`

未触：public/**、.eureka/**、modules/**、Cherry `/settings/mcp`、MCPService.ts、vitest.config.ts、packages/shared/IpcChannel.*。未新建 cherry 文件/路由/菜单。

## 契约实现要点（spec-v2 §2.5/2.6）
- `GET  /api/mcp/servers/<id>/resources` → `{resources,templates,capabilities}`
- `POST /api/mcp/servers/<id>/resources/read` `{uri}` → 归一化结果（content/attachments/mcp）
- `GET  /api/mcp/servers/<id>/prompts` → `{prompts,capabilities}`
- `POST /api/mcp/servers/<id>/prompts/get` `{name,arguments}` → 归一化结果
- 服务器 id 经 `MCP_SERVER_ID_RE`（`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`）校验 → 非法 `mcp_bad_request` 且不发请求；read 缺 uri / getPrompt 缺 name / arguments 非对象 → `mcp_bad_request`。
- 桥未就绪（K2 并行，端点未落）→ 503 映射 `mcp_hub_unavailable`（显式，不静默）。
- `allowedAgents`：`type` 增加 `allowedAgents?: string[]`；UI 空串不写字段（缺省 [] = 全部，保持 v1 byte 形态不变），非空逗号分隔解析为数组写入 config。

## 机判锚
- `data-eureka-mcp-resources`（resources 列表容器，值=server.id）
- `data-eureka-mcp-resource-read`（读取按钮，值=`server.id::uri`）
- `data-eureka-mcp-prompts`（prompts 列表容器，值=server.id）
- `data-eureka-mcp-prompt-get`（获取按钮，值=`server.id::prompt`）
- `data-eureka-mcp-allowed-agents`（行内展示，值=server.id；`data-allowed-agents` 空时=`__all__`）
辅助锚：`data-eureka-mcp-toggle-browse` / `data-eureka-mcp-browse` / `data-eureka-mcp-resource` / `data-eureka-mcp-resource-read-content` / `data-eureka-mcp-resource-templates` / `data-eureka-mcp-prompts-unsupported` / `data-eureka-mcp-prompt` / `data-eureka-mcp-prompt-form` / `data-eureka-mcp-prompt-arg` / `data-eureka-mcp-prompt-get-submit` / `data-eureka-mcp-prompt-get-content` / `data-eureka-mcp-form-allowed-agents`。

## 命令结果（经 Python subprocess 调 node.exe）
1. `vitest run --project main src/main/services/__tests__/EurekaMcpService.test.ts` → **31 passed**（含 resources/read/prompts/getPrompt 成功、404/503、参数校验、IPC 十字面）。
2. `vitest run --project renderer src/renderer/src/pages/settings/__tests__/eurekaMcpSettings.test.ts` → **51 passed**（jsdom renderer project，§4.8 U-3=A 纯逻辑例外；不挂载 React 树）。
3. `tsgo --noEmit -p tsconfig.node.json --composite false` → 我方文件 **0 错误**；仅既存无关错误（BridgeProcessManager 两测 ×2、EurekaAgentService.promptModelBinding、blackbox export、idePanelIpc）。
4. `tsgo --noEmit -p tsconfig.web.json --composite false` → 我方文件 **0 错误**；仅既存无关错误（SemGuiSidebar.f702、AgentSessionMessages.optimisticProtect、SemGuiInputbarTools.f702、remarkClickableFilePaths ×2、messageThunk.optimisticProtect）。

## UI 行为（本叶交付）
- 「资源/提示」按钮仅 `state==='connected'` 可用；展开时并行 load resources+prompts。
- resources：列 uri/name/mimeType + 模板；「读取」→ readResource → `<pre>` 文本 + attachments 复用 F1 artifact 预览（`eurekaMcp.artifact(id)`）。
- prompts：列 name/description/arguments；「获取」：无参直接取；有参展开小表单（每参 string input，required 标记）→ 提交 getPrompt → `<pre>` messages/content + attachments。
- capability 未声明 → 「不支持 capability」显式提示；加载中/错误显式显示。

## 残余（不宣称 UI 完整闭合）
- UI 资源/提示浏览与 allowedAgents 的端到端形态由 **V 叶人类活测**确认（CDP 注入 + 观感）；本叶只交付实现 + 纯逻辑/主进程机测。
- K2 桥端点未就绪时，resources/prompts 调用返回 503 → UI 显式错误（按契约编码，不静默、不假绿）。
- v1 保存/启用/轮询/自检/artifact 未改语义（仅追加 UI 区块与 helper；`buildServerFromForm` 空 allowedAgents 不写字段以保 v1 byte 形态）。
