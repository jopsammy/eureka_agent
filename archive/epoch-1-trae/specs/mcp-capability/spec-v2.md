# MCP 全面增强（v2）· spec

> 人类 2026-12-10 第二轮裁决：**全面增强**（在 v1 内核原生 MCP 客户端基础上）。
> 现场依据：当前实例 `/api/mcp` 200；`server-everything` 已 connected（16 工具）；实测 `get-resource-links` / `get-resource-reference` / `gzip-file-as-resource` 因 `AnyUrl` 不可 JSON 序列化失败；`get-tiny-image` 的 base64 会进入结果；resources/prompts 未消费；无模型侧 MCP 状态自检。
> **状态（2026-12-10）**：Wave A + Wave B 已实现并通过通道 A/B；真实 deepseek-flash E2E **R2 PASS（原始 messages raw 已落盘）**；Wave C（OAuth/对外 server/多工作区/打包）登记未做。GN-004 v2 曾就旧证据链 SB-B 警示，R2 已修正。
> 与 v1 的关系：v1 已 program-level 闭合（spec.md / 四锚 / current-note）。本文件只承载 v2 增量。

## 1. 目标（按波次）

### Wave A（本轮核心）

1. **序列化正确性**：`_model_dump` / `result_payload` 对所有 Pydantic 值使用 JSON 模式；AnyUrl/Uri 等不得导致 `TypeError`；对 unknown 值做 `default=str` 兜底。
2. **内容安全**：text / image / audio / resource / resource_link / embedded_resource / structuredContent / annotations 归一化；**图片/音频/blob 不把 base64 塞进模型 content**；落 artifact 文件并返回 id/path/mime/bytes/sha256；模型 content 只放摘要与 artifact 标记。
3. **Artifact API**：`GET /api/mcp/artifact/<id>`（核 + 桥）返回字节与 content-type；id→路径映射由 hub 维护；路径穿越拒绝；大小上限（默认 16MB/个）。
4. **通知/进度**：`ClientSession` 接 `logging_callback` / `message_handler`；`tools/list_changed` 失效工具缓存；`resources/updated` / `notifications/message` 入有界日志；`call_tool(progress_callback=...)` 记录进度，长调用不误超时。
5. **可观测/自检**：新增 `GET /api/mcp/diagnostics`（snapshot + builtin/mcp 工具名 + 日志尾部 + 计数）；新增核内工具 `mcp_status`（模型可调用，返回启停/connected/工具数/最近错误）；设置页「自检」按钮。
6. **意图边界提示**：eureka system prompt 增加观察/只读请求边界（只观察、不补测试/改文档/启停进程；需要行动先问）。
7. **UI 内容呈现**：设置页/工具结果对 image/resource/structuredContent 展示 artifact 预览或安全摘要（不直接渲染 base64 大对象）。

### Wave B（紧随）

8. **resources/prompts**：客户端 `list_resources/read_resource/list_prompts/get_prompt`；每 server 按 capability 暴露 meta 工具（`mcp__<server>__resources_list` / `resource_read` / `prompts_list` / `prompt_get`）；结果同 Wave A 归一化。
9. **per-server `allowedAgents`**（可选，默认 `[]` = 全部，保持「启用即全允许」）：hub 按 session.agent 过滤工具；dispatch 二次校验；UI 编辑。
10. **UI 资源/提示浏览**：设置页每 server 展开 resources/prompts，读取/复制。

### Wave C（登记，不在本批）

11. remote OAuth（SDK `OAuthClientProvider` + token storage + 授权 UI）。
12. 把 eureka 工具对外暴露为 MCP server（只读子集 + token）。
13. 多工作区隔离（per-workspace hub/config）。
14. 打包：`mcp` SDK 入库（F44-E）。
15. 真实 deepseek-flash E2E（非阻断）。

## 2. 契约

### 2.1 归一化 tool result

```json
{
  "ok": true,
  "name": "mcp__server__tool",
  "content": "text summary; [image: artifact <id> image/png 1234B]; [resource: uri]; structuredContent JSON (bounded)",
  "structuredContent": { "...": "..." },
  "attachments": [
    {"kind": "image|audio|blob", "id": "<hex>", "path": "<abs>", "mimeType": "image/png", "bytes": 1234, "sha256": "..."}
  ],
  "mcp": {
    "server": "server", "tool": "tool",
    "content": [normalized items without raw base64],
    "annotations": {"...": "..."},
    "structuredContent": {"...": "..."},
    "isError": false
  }
}
```

- `content` 是模型可见文本；单条上限 64KB，超出截断并标记。
- `mcp.content` 中 image/audio/blob 替换为 `{type, mimeType, id, bytes, sha256}`，不含 `data`。
- `attachments` 供 UI 预览；无则 `[]`。

### 2.2 Artifact

- 目录：`<repo_root>/.eureka/mcp_artifacts/<server>/<sha256[:16]>.<ext>`；写权限原子；单文件 ≤16MB；总量上限（默认 256MB）可后续加。
- `GET /api/mcp/artifact/<id>`：核返 bytes + `Content-Type`；桥原样代理；未知/越界 404；不列目录。
- id = `sha256[:16]`（冲突时加 server 前缀/后缀）；hub 有映射表（artifact_id → path/mime）。

### 2.3 Diagnostics

`GET /api/mcp/diagnostics` →
```json
{
  "schema_version": "1.0.0",
  "enabled": true,
  "config_path": "...",
  "repo_root": "...",
  "servers": [{"id":"...","state":"connected","tools":16,"last_error":null}],
  "builtin_tools": ["read","grep",...],
  "mcp_tools": ["mcp__everything__echo", ...],
  "model_tool_count": 35,
  "logs": [{"ts":..., "level":"...", "server":"...", "message":"..."}],
  "counters": {"calls":0,"errors":0,"artifacts":0}
}
```
- 只读；不触发新连接；hub 不可用 503 `mcp_hub_unavailable`。
- 不泄露 headers/env/secret。

### 2.4 `mcp_status` 工具

- Name: `mcp_status`；无参数；返回 diagnostics 摘要（servers/state/tool_count/config_path/last_error）。
- 始终在内置工具表（不受 MCP enabled 影响）；MCP 禁用时返回 `{enabled:false}`。
- 目的：模型可自检，不再依赖 bash 猜文件。

### 2.5 resources/prompts meta-tools（Wave B）

- `mcp__<server>__resources_list`（无参）
- `mcp__<server>__resource_read`（`uri`）
- `mcp__<server>__prompts_list`（无参）
- `mcp__<server>__prompt_get`（`name`, `arguments?: object<string,string>`）
- 仅在 server `initialize` 声明对应 capability 时暴露；重名时 `__2` 后缀；`allowedAgents` 过滤。
- 结果归一化同 2.1。

### 2.6 `allowedAgents`（Wave B）

```json
"allowedAgents": ["eureka", "general"]  // 缺省 [] = 全部（保持全允许）
```
- injection 与 dispatch 双重过滤；显式列表 fail-closed；缺省 `[]` = 全部（保持全允许）。

## 3. 验收

| # | 判据 |
|---|---|
| B1 | AnyUrl/image/resource_link 结果可 JSON 序列化；hub `/call` 不抛 TypeError |
| B2 | 图片/音频/blob 落 artifact；模型 content 不含 base64；artifact GET 可读 |
| B3 | structuredContent/annotations 保留且可读；text 截断有标记 |
| B4 | tools/list_changed 后工具缓存刷新；progress/logging 入有界日志；长调用不误超时 |
| B5 | `/api/mcp/diagnostics` 200；`mcp_status` 工具可调用且返回状态 |
| B6 | 设置页自检显示 builtin/mcp/tool_count/最近错误；artifact 预览/摘要可用 |
| B7 | resources/prompts 四 meta 工具在 server-everything 上真实可读（Wave B） |
| B8 | `allowedAgents` 过滤：列表内可见/可调用，列表外不可见/不可调用（Wave B） |
| B9 | 意图边界提示出现在 eureka system prompt，且不影响 local-chat |
| B10 | v1 回归（38 核 + 35 桥 + 前端 38）不回归 |

## 4. 证据

- `test_reports/mcp/v2/kernel/**`：pytest + fake server（image/resource/structured/AnyUrl/list_changed/progress）+ server-everything 真实探针。
- `test_reports/mcp/v2/{kernel,frontend,ui,real_provider}/**`（kernel：pytest + fake server + server-everything；frontend：类型/测试；ui：offset350_v2；real_provider：offset350_real_r2，含 raw messages + gzip probe）。
- `test_reports/mcp/v2/ui/**`：设置页自检/artifact 预览/资源提示（如 Wave B）。
- 变更档：`20261210_模块i_MCP全面增强.md`、`20261210_模块0_MCP全面增强设置页.md`；写面 AS2 行（逐文件）。

## 5. 非目标/回退

- Wave C 不本批做；登记 current-note。
- 每个 Wave 可独立回退：Wave A 不改 v1 tool 名/配置语义；Wave B 的 meta-tools 可由 server capability 缺失自然不出现。
- `mcp_status` 与 diagnostics 只读；不改变 agent 工具语义。
