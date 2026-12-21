# D GUI/TUI 搜索能力消费面缺陷侦察

> 角色：叶（只读侦察）。方法：静态代码阅读，未启动实例、未跑 UI。
> 行号以本次读取为准（GUI = `cherry-studio-v1.9/src`，TUI = `modules/模块16_TUI终端面/src`）。

## 0. 结论摘要（≤10 条，带证据）

1. **GUI 工具帧链路完整，arguments 一路可达渲染层**：`EurekaAgentService.mapToolCall` 读 `event.input` → `tool-call.input`（`main/services/agents/services/EurekaAgentService.ts:653`）→ `handleToolCall` 落 `NormalToolResponse.arguments`（`renderer/src/aiCore/chunk/handleToolCallChunk.ts:242,300-306`）→ `toolCallbacks` 写入 `metadata.rawMcpToolResponse.arguments`（`services/messageStreaming/callbacks/toolCallbacks.ts:129-140`）。
2. **GUI 对 prokaryon 小写工具名一律走"未知工具"兜底**：`AgentToolsType` 是 PascalCase（`Grep`/`Glob`/`WebSearch`…，`MessageAgentTools/types.ts:4-24`）；`MessageTool` 只认 PascalCase 或 `mcp__`，其余靠 `toolType==='provider'` 进 `MessageAgentTools`（`Tools/MessageTool.tsx:40-41`）；再经 `isValidAgentToolsType` 失败 → `UnknownToolRenderer`（`MessageAgentTools/index.tsx:102-104`）。核侧 `grep`/`glob`/`webfetch`/`websearch` 均为小写 → **全部落到 UnknownToolRenderer**。
3. **未知工具的默认可视行为**：header 显示工具名 + 通用标签 `message.tools.labels.tool`（`Tools/MessageAgentTools/UnknownToolRenderer.tsx:78-84,58`），展开区用 `ToolArgsTable` 逐字段列 input/output（`:86-93`；`Tools/shared/ArgsTable.tsx:20-61`）。**无 diff 视图、无参数高亮、无按工具的输出折叠**；图标恒为 `Wrench`（`Tools/ToolHeader.tsx:79-81`）。
4. **已存在 GrepTool/GlobTool/WebSearchTool/WebFetchTool 但当前不可达**：`toolRenderers` 以 PascalCase 为键（`MessageAgentTools/index.tsx:40-58`），且全仓未发现工具名大小写归一化。→ 新工具若保持小写，专用卡片不会命中。
5. **i18n 键已存在但按 PascalCase 取用**：`message.tools.labels.grep/glob/webSearch/webFetch` 在 `renderer/src/i18n/locales/en-us.json:2687,2688,2699,2700`；`ToolHeader.getAgentToolLabel` 只对 PascalCase 分支（`Tools/ToolHeader.tsx:84-122`）。小写名落到 `default: return toolName`。
6. **trace/IDE 面板会完全丢弃搜索工具**：`ToolKind = 'edit' | 'write' | 'bash'`（`main/services/idepanel/traceAggregator.ts:105`），`traceKindOf` 其余返回 `null`（`:116-121`），调用方 `if (!kind) return`（`:206-207`）。契约枚举 = `["edit","write","bash","fs"]`（`public/schema/ide_panel/types.schema.json:133`）。`input.command` 仅 bash 分支读取（`:222,246,287`）→ grep/search 信息零留存。
7. **GUI 审批面当前无生产者，新工具不会"卡审批"，但也没有人工闸门**：渲染层监听 `IpcChannel.AgentToolPermission_Request`（`renderer/src/hooks/useAppInit.ts:189,238`），但**全仓主进程无该通道发送方**（仅 `main/ipc.ts:289` 的 Response 处理 + `preload/index.ts:606`）；prokaryon 侧 permission/question reply 直接 `_handle_capability_missing` → 501（`session/http_api.py:584-590,838-847`）。与 P1.4 root 真实裁决 BLOCKED 一致。
8. **cherry web 搜索设置不作用于 eureka 会话**：eureka init chunk 显式 `tools: []`（`EurekaAgentService.ts:1289-1297`），且 `main/services/agents/**` 内无 `searchOrchestration|webSearchProvider|WebSearchService` 任何引用（grep 0 命中）；`assistant.webSearchProviderId` 只被 aiCore/chatbox 插件消费（`renderer/src/aiCore/plugins/searchOrchestrationPlugin.ts:270,289,334`、`aiCore/tools/WebSearchTool.ts:38-45`）。
9. **TUI 完全不解析工具入参**：`handle_tool` 只取 `tool/name`、`state/status/phase`、`callID`、`output/text/result/delta`（`bridge/event_adapter.rs:750-755`）；测试帧里虽带 `"input":{"command":"ls"}`（`:1115-1116`），handler 不读；`HistoryPart` 仅 `tool_name`/`tool_state`（`bridge/client.rs:694-701`）。→ **grep pattern / path 在 TUI 不可见**。
10. **TUI 同名工具合并会吞掉 grep 输出**：W7M-D 把相邻同名 tool part 合并为一行 `[工具] grep ×N`，`count>1` 分支只输出计数与失败/进行数，**不输出各次 output**（`ui/transcript.rs:701-757`，另见 `:883`）；单次才展开 output（`:718-731`）。配合 W7R 全量渲染（`:22-24,1235-1236`），重复 grep 既丢结果又有大输出滚动压力。

## 1. GUI 工具帧链路（逐层行号）

1. **核事件 → TextStreamPart**
   - `TYPE_MAPPERS` 注册 `session.next.tool.called/success/failed`（`main/services/agents/services/EurekaAgentService.ts:785-800`）。
   - `mapToolCall`：`toolCallId = event.callID`，`toolName = event.tool`，`input = event.input ?? {}`（`:645-657`）。
   - `mapToolResult` 同时填 `output` 与 `result`（`:660-678`）；`mapToolFailed` → `tool-error`（`:681-692`）。
2. **TextStreamPart → chunk**
   - `AiSdkToChunkAdapter` 分派 `tool-call → handleToolCall`、`tool-result → handleToolResult`、`tool-error → handleToolError`（`renderer/src/aiCore/chunk/AiSdkToChunkAdapter.ts:309-319`）。
3. **chunk → NormalToolResponse**
   - `determineToolType` 三分支：`builtin_` → `type:'builtin'`；mcp 命中 → mcpTool；否则 `type:'provider'`（`handleToolCallChunk.ts:73-92`）。prokaryon 工具全落 `provider`。
   - `handleToolCall` 产出 `MCP_TOOL_PENDING`，`arguments: args`（`:293-314`）；`handleToolResult` 产出 `MCP_TOOL_COMPLETE`，`arguments: input`、`response: output`（`:345-373`）。无 start 的迟到 result 被守卫丢弃（`:334-342`）——跨回合工具帧会不渲染（已知边界）。
4. **响应 → 消息块**
   - `toolCallbacks` 写 `metadata.rawMcpToolResponse`（`services/messageStreaming/callbacks/toolCallbacks.ts:34-42,50-51,72-74,140-147`），完成时合并 `arguments`（`:129-140`），`partialArguments` 置空（`:141`）。
5. **块 → 组件**
   - `pages/home/Messages/Blocks/ToolBlock.tsx:5,14`、`ToolBlockGroup.tsx:17,381` → `Tools/MessageTools.tsx:10-20`（`tool.type==='mcp'` 分流 Mcp）→ `Tools/MessageTool.tsx:24-44` → `MessageAgentTools/index.tsx:201-266`。

## 2. GUI 未知工具默认行为 + 图标/i18n 现状

- **默认分支代码原文**（`MessageAgentTools/index.tsx:102-104`）：
  ```ts
  const renderedItem = isValidAgentToolsType(toolName)
    ? renderTool(toolName, (input ?? {}) as Record<string, unknown>, output)
    : UnknownToolRenderer({ toolName: toolName ?? 'Tool', input, output })
  ```
- **isValidAgentToolsType**：`Object.values(AgentToolsType).includes(toolName)`（`:83-85`）。
- **UnknownToolRenderer**：`getToolDisplayName`（`mcp__` 规范为 `server:tool`，否则原样，`:15-23`）；header `ToolHeader` + `Wrench` + 描述 = `message.tools.labels.mcpServerTool` / `message.tools.labels.tool`（`:54-59,75-85`）；body = `ToolArgsTable`（input/output）+ `message.tools.noData` 兜底（`:86-93`）。
- **`grep`/`glob`/`webfetch`/`websearch` 当前专门渲染？** 均有同名 PascalCase 组件（`MessageAgentTools/GrepTool.tsx`、`GlobTool.tsx`、`WebFetchTool.tsx`、`WebSearchTool.tsx`），但 `toolRenderers` 键为 `Grep`/`Glob`/`WebFetch`/`WebSearch`（`index.tsx:40-58`），小写名**不命中**。→ 现状 = 通用 UnknownToolRenderer（无 diff/折叠/高亮）。
- **i18n**：`labels.*` 键齐（`en-us.json:2683-2701`），但按 PascalCase 取；`ToolHeader.tsx:84-122` 的 `default: return toolName` 即小写名的实际表现。图标默认 `Wrench`（`ToolHeader.tsx:79-81`）。
- **可用的既有参数摘要能力未被利用**：`ToolHeader.getToolDescription` 已支持 `args.pattern/query/command/url`（`ToolHeader.tsx:125-132`），但 UnknownToolRenderer 传的是通用标签而非该摘要。

## 3. GUI 工具入参可见性（arguments 是否可见）

- **可见（展开区）**，链路与字段名：
  - 生产：`event.input` → `tool-call.input`（`EurekaAgentService.ts:653`）。
  - 落盘：`NormalToolResponse.arguments`（`handleToolCallChunk.ts:300-306`）；完成后合并到 `rawMcpToolResponse.arguments`（`toolCallbacks.ts:129-140`）。
  - 消费：`MessageAgentTools` 解构 `arguments: args`（`index.tsx:203`），传 `input={args ?? parsedPartialArgs}`（`:260`）；`UnknownToolRenderer` → `ToolArgsTable`（`UnknownToolRenderer.tsx:88`）。
  - 渲染：`ToolArgsTable` 遍历 `Object.entries(args)`，`formatArgValue` 对对象 `JSON.stringify`（`ArgsTable.tsx:8-14,32-46`）。
- **流式期**：`partialArguments` 经 `partial-json` 解析为 `parsedPartialArgs`（`index.tsx:209-216`）。
- **限制**：折叠态 header **不显示** pattern/path（仅通用标签）；值仅展开后以 JSON 表格可见。长值 `white-space: pre-wrap` + `word-break: break-all`（`ArgsTable.tsx:94-99`），无行数上限折叠。fixture 示例：`SemGuiToolsRenderer.f702.test.tsx:65-72`（`input:{path:'/tmp/x'}` 可渲染）。
- **结论**：桥/核**并未**丢 arguments；GUI 能显示 grep 的 pattern，但仅在展开的通用参数表里，而非 grep 专用卡片。

## 4. GUI trace/IDE 面板 ToolKind 缺口

- `type ToolKind = 'edit' | 'write' | 'bash'`（`main/services/idepanel/traceAggregator.ts:105`）。
- `traceKindOf(tool)`：`edit`→edit、`write`→write、`bash`→bash，其余 `null`（`:116-121`）；调用处 `if (!kind) return`（`:206-207`）。
- 契约枚举：`public/schema/ide_panel/types.schema.json:131-135`（`enum:["edit","write","bash","fs"]`）。
- 字段假设：bash 用 `asString(input.command)`（`:222,246,287`）；edit/write 用 `asString(input.filePath)`（`:286`）。工具名为 opencode 小写（`:117-119`）。→ **grep/glob/webfetch/websearch 不产生任何 trace 帧**；若要让搜索进面板，需扩 `ToolKind` + schema（s0601，属契约变更）。
- 另有 `terminal_txn`/`fs` 分支（`:312-346`），与搜索无关。

## 5. GUI 权限面（是否卡审批）

- 渲染层：`useAppInit` 监听 `IpcChannel.AgentToolPermission_Request`（`renderer/src/hooks/useAppInit.ts:189,238`），收到后 `toolPermissionsActions.requestReceived(payload)`（`:222,227`）→ `selectPendingPermission`（`store/toolPermissions.ts:136-142`）→ `ToolPermissionRequestCard`（`MessageAgentTools/index.tsx:250-254`）。
- 主进程：**全仓仅见 Response 处理**（`main/ipc.ts:289`，`preload/index.ts:606`），**未见 Request 发送方**（grep `AgentToolPermission_Request` 于 main 无命中）。
- prokaryon：`POST /permission/{id}/reply`、`/question/{id}/reply` 均 `_handle_capability_missing` → 501（`modules/模块i_EurekaProkaryon/session/http_api.py:584-590,838-847`）；工具直接 `dispatch_tool`，注册表 `TOOL_SPECS`（`session/builtin_tools.py:62-163`），白名单 `ALLOWED_TOOL_NAMES` 拒非法名（`:993-1002,1036`）。
- **判定**：新工具**不会**被 GUI 审批卡住（无生产者）；但也**没有**审批 UI 兜底。若产品要求人工闸门，属主线程裁决项（与 P1.4 BLOCKED 同源）。

## 6. GUI web 搜索设置是否作用于 eureka agent

- eureka 建会话发射 `{type:'raw', rawValue:{type:'init', …, tools: []}}`（`EurekaAgentService.ts:1289-1297`）——**cherry 不向核传工具清单**。
- `main/services/agents/**` 内 grep `searchOrchestration|webSearchProvider|WebSearchService|web_search` = **0 命中**。
- `assistant.webSearchProviderId` 消费点全在 aiCore/chatbox：`aiCore/plugins/searchOrchestrationPlugin.ts:270,289,334`、`aiCore/tools/WebSearchTool.ts:38-45`、`pages/home/Inputbar/tools/components/WebSearchQuickPanelManager.tsx:76-99`。
- **判定**：cherry 的 web 搜索设置**仅作用于 chatbox（aiCore 管线）**，对 eureka agent 会话无效。eureka 需要用核侧 `websearch`/`webfetch` 工具补齐。

## 7. GUI 已有搜索入口清单（与 agent 工具搜索的区别）

| 入口 | 位置 | 搜什么 | 与 agent 搜索关系 |
|---|---|---|---|
| 历史会话/消息搜索 | `pages/history/components/SearchMessage.tsx:21`；快捷键 `search_message`（`store/migrate.ts:1582-1590`，Ctrl+Shift+F） | 已持久化聊天历史 | 本地 UI 检索，不驱动 agent |
| 会话内容查找 | `components/ContentSearch.tsx:137`；用于 `pages/home/Chat.tsx:52`、`pages/agents/AgentChat.tsx:893` | 已渲染消息文本 | 本地查找高亮 |
| IDE 面板工作区搜索 | `main/services/idepanel/ripgrepSearch.ts`（`searchWorkspace`）；IPC `main/services/idepanel/idePanelIpc.ts:49` | 文件系统 ripgrep | 人类手动搜；不是 agent 工具 |
| 全局搜索命中契约 | `public/schema/ide_panel/types.schema.json:120-124`（SearchHit path/line/text） | 面板结果列表 | 仅面板 UI |
| 命令/斜杠补全 | `pages/home/Inputbar/tools/slashCommandsTool.tsx`；`components/RichEditor/CommandListPopover.tsx` | 命令名 | 无关代码/网页搜索 |
| 通用选择弹窗 | `components/Popups/SearchPopup.tsx`（`SearchPopup.hide/onCancel`，非会话搜索） | 选项过滤 | 无关 |

→ 以上均为**UI 本地搜索**；目前**没有**"让 agent 搜代码库/网页"的入口（eureka 侧连工具都没有）。

## 8. TUI 工具帧解析与渲染

1. **解析**（`bridge/event_adapter.rs`）
   - `handle_tool`（`:750-783`）：`name = first_str(data, ["tool","name","tool_name","toolName"])`（`:751`）；`state = ["state","status","phase"]`（`:753`）；`call_id = ["callID","call_id","callId","id"]`（`:754`）；`output = ["output","text","result","delta"]`（`:755`）。**无 input/arguments**。
   - 事件类型判定：`tl.contains("tool") → handle_tool`（`:342-343`）。
   - `canonical.rs` 为 stub：`project_canonical` 直接返回 `Err("stub: canonical projection gated (P2.4, T4)")`（`bridge/canonical.rs:1-4`）→ 规范投影未落地，无法补入参。
   - 历史回填：`HistoryPart { tool_name, tool_state }`（`bridge/client.rs:694-701`），解析 `:968-993`、`:1059-1077` ——**无 input 字段 → 历史回看也拿不到参数**。
2. **渲染**
   - `upsert_tool(call_id,name,state,output_delta)`：按 `call_id` 复用 part，写入 `tool_name`/`tool_state`/`text`（`ui/transcript.rs:598-624`）。
   - `push_tool_block`：header = `tool_icon + state_glyph + name + state`，随后**逐行全量**输出（`ui/transcript.rs:1237-1267`）。
   - `tool_icon`（`:1384-1397`）：`bash|shell→$`、`edit→✎`、`write→✍`、`read→▤`、`grep|rg→⌕`、`glob|ls→⌗`、`task|agent→⛓`、`webfetch|fetch→↯`、`todowrite|todo→☑`、默认 `⚙`。**无 `websearch`**。
3. **coalesce（W7M-D）**
   - `logical_rows` 合并相邻同名 tool part（`:701-757`）：`count==1` 时保留 output（`:718-731`）；`count>1` 只输出 `[工具] {name} ×{count}` + 失败/进行数（`:732-753`），**丢弃每次 output**。第二处同规则在 `:883`。
   - 对 grep 的影响：一轮里多次 `grep`（不同 pattern）会被塌缩为 `[工具] grep ×N`，**结果内容不可见**。
4. **大输出（W7R）**
   - 明确移除 80 行 / 8 KiB 上限：`ui/transcript.rs:22-24`、`:1235-1236`、`:1204`；`has_tool_parts` 恒 `false`（`:633-638`）。
   - 测试：`tool_output_all_lines_red_first`（`:1725`）、`tool_output_has_no_byte_cap`（`:1749`）、`thousand_line_tool_output_last_line_reachable_by_scroll_red_first`（`:1761`）。
   - **风险**：grep 命中数千行时全量入 transcript，滚动/内存/渲染压力无上限（设计取舍 = 人类已裁定不截断，需产品层决定是否需要搜索专用折叠）。

## 9. TUI 参数可见性 / 大输出风险

- **参数不可见（缺陷）**：链路三处均无 input：帧解析（`event_adapter.rs:750-755`）、part 模型（`transcript.rs:598-624`）、历史模型（`client.rs:694-701`）。grep 的 `pattern`/`path`/`include` 在 TUI 用户侧完全不可见；用户只能看到 `⌕ ~ grep running` + 输出行。
- 证据反例：测试帧含 `input`（`event_adapter.rs:1115-1116`）但断言仅查前缀文本（`:1254`），**没有 input 断言**。
- 大输出：见 §8.4；`sanitize_text` 仅清洗控制字节，不截断（`transcript.rs:1269-1274`），宽字符走 `cjk` 折行。

## 10. TUI 已有 /find 与 agent 搜索的区别

- `/find <text>` + Ctrl-F：`app.rs:1213-1304` —— `search_open`（`:1218`）、`search_find`（`:1268-1285`，空参给用法提示 `:1271-1274`）、`search_push_char/backspace`（`:1247-1265`）、`search_next`（`:1296`）、`search_refresh`（`:1289`）。
- 搜索对象 = **已渲染的 transcript 逻辑行**（`transcript.rs` `logical_rows`/`styled_tail_search`，`:695-793,1455`）；大小写不敏感、跨工具/推理文本（提示文案 `:1273`）。
- 命令面板/补全：`ui/palette.rs:1-115` 仅过滤 `PaletteItem.name/summary`（`:72-87`），`completion/*` 同理为命令/输入补全。
- **判定**：二者都是 **UI 本地检索**；与"让 agent 搜代码库/网页"是两回事——前者搜已发生文本，后者需 agent 工具 + 核侧执行。

## 11. GUI / TUI "必须改 / 可选改" 清单（带证据）

### GUI — 必须改
1. **工具名归一化 / 小写映射**：`MessageTool.tsx:40-41` + `MessageAgentTools/index.tsx:83-85,102-104`。否则 `grep`/`glob`/`webfetch`/`websearch` 永远走 UnknownToolRenderer，专用卡片失效。
2. **专用渲染器接线**：`MessageAgentTools/index.tsx:40-58` 增加小写键（或映射到 `AgentToolsType.Grep` 等），并核对 `GrepTool.tsx:31-32` 取 `input.pattern/output_mode` 与核侧参数名一致（核可能是 `pattern`/`include`，无 `output_mode`）。
3. **i18n 标签走小写**：`ToolHeader.tsx:84-122` 的 switch 需支持小写名，或 `getAgentToolLabel` 前做归一化；否则永远不会显示 `Grep`/`Glob` 标签。
### GUI — 可选改
4. **折叠态摘要**：让 `ToolHeader.getToolDescription`（`ToolHeader.tsx:125-132`）在 Unknown 分支生效，header 直接显示 `pattern`/`query`/`url`。
5. **websearch 图标/标签**：`labels.webSearch` 已有（`en-us.json:2700`），仅需映射。
6. **trace/IDE 面板**：如需搜索进时间线，扩 `ToolKind`（`traceAggregator.ts:105`）+ `types.schema.json:133` 枚举 + `public/schema` CHANGELOG（**需主线程裁决 / s0601**）。
7. **审批闸门**：如产品要人工确认搜索，需新增 Request 发送方（当前 `useAppInit.ts:238` 无对应生产者）——**主线程裁决**。

### TUI — 必须改
1. **帧解析补 input/arguments**：`event_adapter.rs:750-755` 增字段；`HistoryPart`（`client.rs:694-701`）与 `Part` 增 `tool_input`；`upsert_tool`（`transcript.rs:598-624`）签名扩展。
2. **参数展示**：`push_tool_block`（`transcript.rs:1237-1267`）header 或首行显示关键参数（grep pattern/path）。
### TUI — 可选改
3. **`tool_icon` 补 `websearch`/`web_search`**（`transcript.rs:1384-1397`，当前落 `⚙`）。
4. **coalesce 语义**：`count>1` 分支（`transcript.rs:732-753`）保留末次 output 或按参数分组，避免 grep 结果被吞。
5. **大输出折叠**：W7R 已裁定不截断（`:22-24`），若要防 grep 撑爆，应做"按工具展开/折叠"而非截断——**产品裁决**。

## 12. 测试面与可复用范式

### TUI（`cargo test`，crate `eureka-tui`，`modules/模块16_TUI终端面/Cargo.toml:2`）
- 可复用范式（红先证 + 反向环境变量）：
  - 工具帧 → 文本：`event_adapter.rs:1254` `tool_event_renders_prefixed_text`（帧 fixture `:1115-1116`）。
  - 历史回填：`:1509` `history_rehydrates_tool_part_fields`。
  - 计数/合并：`:1767` `tool_calls_counted_once_per_call_and_coalesced`。
  - upsert 状态/输出：`transcript.rs:1524` `tool_upsert_updates_state_and_output`。
  - 不截断：`:1725` / `:1749` / `:1761`（含 `*_RED` 反事实）。
  - 搜索：`app.rs:1933,1966,1983,1998,2009,2023`。
  - 调色板：`palette.rs:141-178`（含 `F42_PALETTE_RED`）。
- 新增工具测试建议：仿 `tool_event_renders_prefixed_text` 增设 `input` 帧 → 断言 header 含 pattern（当前必红，红先证成立）。

### GUI（Vitest renderer-browser）
- 可复用范式：`MessageAgentTools/__tests__/SemGuiToolsRenderer.f702.test.tsx`（Harness + i18n + Collapse 真渲染，`:36-44`）；`MessageAgentTools.test.tsx:155-157` 直接钉 i18n 标签；`MessageTool.test.tsx` 覆盖 ChooseTool 分流。
- 新增工具测试建议：以小写 `grep` + `input:{pattern}` 断言落到 `UnknownToolRenderer`（现状）；归一化改造后断言命中 `GrepTool`（红先证）。

## 13. 待主线程裁决的问题

1. GUI 是否要把 prokaryon 工具名归一化后复用既有 PascalCase 卡片（改造面小、风险低），还是为核侧工具新建小写渲染族？
2. `grep` 输出大：GUI 现为通用 `max-h-96 overflow-scroll`（`MessageAgentTools/index.tsx:119`），是否需要专用折叠/计数视图？TUI 是否要新增可折叠块（与 W7R "不截断"不冲突）？
3. trace/IDE 面板是否纳入搜索类工具（需 `public/schema` 变更 → s0601 + 人类批准）？
4. eureka 审批面：是否要补 `AgentToolPermission_Request` 生产者（当前完全缺失；与 P1.4 BLOCKED 关联）？
5. `websearch`/`webfetch` 在 TUI 的图标与显示语义（当前 `websearch` 落默认 `⚙`）。
