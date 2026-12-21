# MCP 客户端能力（内核原生）· spec

> 任务：为 Eureka 追加 MCP 客户端能力，覆盖默认运行链（Prokaryon 核 → U0 桥 → Cherry eureka 设置页）。
> 授权：人类 2026-12-10 指令「调查是否没有 MCP，确定没有则追加」+ 三项裁决：
> 1) MCP 客户端落点 = **内核原生**；2) 首版范围 = **客户端完整闭环**；3) 信任策略 = **启用即全允许**，且 GUI 设置页须有**显式管理页面**。
> 状态：已实现（program-level；通道 A/B + UI 活测 PASS；GN-004 2026-12-10 CAUTION-PASS，观察项见 note/current-note）。

## 1. 缺口判定（已确认，证据）

默认链路确无可用 MCP 客户端：

| 层 | 证据 | 结论 |
|---|---|---|
| Prokaryon 核 | `session/builtin_tools.py:923` `TOOL_SPECS = _DynamicToolSpecs()`、`ALLOWED_TOOL_NAMES` 静态清单；`session/http_api.py:1421` `/api/agent/tools` 只回静态清单；`session/config.py` 无 mcp 键 | 工具面静态，无 MCP 客户端 |
| 核内唯一 MCP 痕迹 | `session/builtin_tools.py:6458-6459` `EXA_MCP_URL` / `PARALLEL_MCP_URL`，仅把远端 MCP 端点当普通 HTTP 搜索 API 调用（`_mcp_search`） | 不是通用 MCP 客户端 |
| U0 桥 | `modules/模块0_核适配层/u0_http_bridge.py` 仅透传 `/api/agent/tools` 等 | 无 MCP 配置或调用通道 |
| Cherry 前端 | `src/main/services/MCPService.ts` 完整（Cherry 基底）；`R/pages/settings/MCPSettings/**` 存在；`agents.schema.ts:21` / `sessions.schema.ts:23` 有 `mcps` 字段 | UI 与服务存在，但 eureka 运行时未消费 |
| 唯一运行时 | `SessionMessageService.ts:28-34` 全部 agent 走 `EurekaAgentService`；`EurekaAgentService.ts` 无 mcps→内核传参（只有 `rawMcpToolResponse` 展示） | UI 有、能力无 |
| legacy 核 | `opencode/packages/opencode/src/mcp/*` 有原生 MCP | 默认不使用，不算 eureka 默认能力 |

## 2. 目标

1. Prokaryon 核内置 MCP 客户端，支持 `local`（stdio 子进程）与 `remote`（Streamable HTTP / SSE）两类服务器。
2. 启用服务器的工具以命名空间工具形式进入 eureka agent 的模型工具面，并可被 `dispatch_tool` 实际调用；工具调用进入现有 `tool.call` / `tool.result` 事件流与渲染链。
3. 配置为项目级文件 `<repo_root>/.eureka/config/mcp.json`；内核是唯一读写方（GUI 经桥调用，不直写文件）。
4. Cherry eureka 设置页提供显式 MCP 管理页：服务器增删改、enabled 开关、连接状态、工具清单、测试连接、保存/重载。
5. 启用即全允许：服务器 `enabled=true` 后其全部工具可用，不做逐工具审批/逐工具开关（与人类裁决一致）。
6. 安全与卫生：stdio 子进程无窗口（`windowsHide`）、按 PID 精确回收；配置中的 env/headers 不写入日志；错误显式可见，不静默假绿。

## 3. 非目标（首版）

- 不做 MCP server 对外暴露（eureka 工具不暴露为 MCP server）。
- 不做 MCP resources / prompts / sampling / roots / elicitation。
- 不做远程 OAuth 流程（remote 首版支持静态 `headers`）。
- 不改造 Cherry 既有 `MCPService` / `/settings/mcp` 页（保留原样，但 eureka 运行时不消费它）。
- 不做逐工具治理审批；不新增 `public/` 契约。
- 不做多工作区各自独立 MCP 配置（首版为内核实例级项目配置；`repo_root` 由内核配置决定）。

## 4. 契约

### 4.1 配置文件 `mcp.json`（v1）

路径：`<repo_root>/.eureka/config/mcp.json`；环境变量 `EUREKA_MCP_CONFIG` 可覆盖路径（测试用）。
文件不存在 = 空配置。原子写（temp + `os.replace`）；写前校验；失败不破坏原文件。

```json
{
  "schema_version": "1.0.0",
  "servers": {
    "<server-id>": {
      "type": "local",
      "command": ["npx", "-y", "@modelcontextprotocol/server-filesystem", "D:/work"],
      "environment": { "KEY": "VALUE" },
      "enabled": false,
      "timeout": 120000
    },
    "<remote-id>": {
      "type": "remote",
      "url": "https://example.com/mcp",
      "headers": { "Authorization": "Bearer ..." },
      "enabled": false,
      "timeout": 120000
    }
  }
}
```

约束：
- `server-id` = `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`；`type` ∈ `local|remote`；`enabled` 默认 `false`；`timeout` 默认 120000ms（连接超时 30000ms，可用 `connectTimeout` 覆盖）。
- `local` 必须有非空 `command`（字符串数组）；`remote` 必须有 `http(s)` `url`。
- 与 opencode 兼容键名（`type=local/remote`、`command`、`environment`、`url`、`headers`、`enabled`、`timeout`），便于后续导入。
- 未知字段保留（向后兼容），不因未知键拒绝。

### 4.2 工具命名与 spec

- 命名：`mcp__<server>__<tool>`，`server`/`tool` 中非 `[A-Za-z0-9_-]` 字符替换为 `_`；总长 >64 时追加 8 位 sha1 片段；同一会话内去重。
- 原始 `server`/`tool` 名保存在 hub 映射中，调用时还原。
- tool spec：`{"type":"function","function":{"name":..., "description":"[MCP:<server>] <description>", "parameters": <inputSchema with type=object>}}`。
- 工具结果：成功 `{"ok":true,"name":...,"content":<text 或结构>,"mcp":{"server":...,"tool":...,"content":[...],"structuredContent":...}}`；工具错误 `{"ok":false,"error_code":"mcp_tool_error",...}`；超时 `mcp_timeout`；连接失败 `mcp_not_connected`。

### 4.3 内核对外 API（主进程 Router，经 U0 桥暴露）

- `GET /api/mcp` → `{schema_version, config_path, repo_root, config, servers:[{id,type,enabled,config,status:{state,error,tools:[{name,description,inputSchema}]}}]}`
  - `state` ∈ `disabled|connecting|connected|error`。
- `PUT /api/mcp` body = `{schema_version, servers:{...}}`（整文件替换）→ 校验 + 原子写 + 应用（重连变更服务器）→ 返回同 GET 结构。
- `POST /api/mcp/reload` → 重读文件并应用 → 返回 GET 结构。
- `POST /api/mcp/test` body = 单个 server 配置 → 临时连接、`list_tools`、返回 `{ok,tools,error}`；不持久化、用完即关。
- 上述端点在执行面未就绪时也可用（与 `/settings`、`/api/agent` 同级，位于 `not_ready` 闸门之前）；hub 不可用时 503 `mcp_hub_unavailable`。

### 4.4 桥路由（add-only）

`modules/模块0_核适配层/u0_http_bridge.py` 新增独立 `_MCP_ROUTES`（不改 `_ROUTES` / `_BP2_NATIVE_ROUTES` / `_F45_AGENT_ROUTES` 冻结表）：
- `GET /api/mcp`、`PUT /api/mcp`、`POST /api/mcp/reload`、`POST /api/mcp/test` → 原样代理核；核侧状态码/错误信封透传。

### 4.5 UI（Cherry eureka 设置页）

- 在 `R/pages/settings/EurekaConfigSettings.tsx` 追加「MCP 服务器」SettingGroup（不新建路由/菜单；页面已有 eureka 入口）。
- 内容：配置路径说明 + 服务器列表（id/type/enabled/状态/工具数）+ 添加/编辑模态 + 测试连接 + 保存/重载 + 删除确认。
- 主进程新增 `EurekaMcpService.ts`（桥客户端 + IPC）与 `ipc.ts` 注册行；`preload/index.ts` 追加 `eurekaMcp` 命名空间（字面量通道，不动 `packages/shared/IpcChannel.*`）。
- i18n：`settings.eureka.mcp.*`，三语（zh-cn / en-us / zh-tw）只追加 key。
- 机判锚：`data-eureka-mcp-*`（页面根/行/开关/保存/测试/状态）。

## 5. 行为语义

- 启动：内核主进程加载配置，异步连接所有 `enabled=true` 的服务器（不阻塞内核就绪）；连接失败记入状态，不影响其它服务器与内核。
- 工具面：每个 turn 组装工具时从 hub 取当前已连接服务器的工具（短超时 + 短缓存；hub 不可用 → 本轮无 MCP 工具，不阻断对话）。
- 调用：`dispatch_tool` 识别 `mcp__` 前缀 → 经 hub 调用；调用串行化到 server 级锁；超时/错误返回 typed 结果。
- 配置变更：PUT/reload 后；被删除/禁用的服务器断开并回收进程；新增/修改的服务器重连。
- 生命周期：内核退出时 hub 关闭所有客户端并精确回收子进程（PID 树，禁止按名杀）。
- 契约外：不改变现有内置工具的语义；MCP 工具与内置工具一样进入现有事件流与 UI 工具块。

## 6. 验收标准

| # | 判据 | 证据 |
|---|---|---|
| A1 | 配置读写：缺省/合法/非法/原子写/路径覆盖 | pytest |
| A2 | stdio 客户端：initialize / tools.list / tools.call / 超时 / 进程回收 | pytest + fake MCP server |
| A3 | remote 客户端：Streamable HTTP（JSON 与 SSE 响应）tools.list/call | pytest + fake HTTP server |
| A4 | 工具注入：enabled 工具出现在 turn tools；disabled/故障不出现 | pytest |
| A5 | 调用路由：`dispatch_tool('mcp__...')` 成功/错误/超时/未知工具 | pytest |
| A6 | 内核 API + 桥：GET/PUT/reload/test 全链路状态码与信封 | pytest（核+桥单测） |
| A7 | 前端：页面渲染、增删改、enabled、保存/重载、测试连接、错误展示 | renderer logic test + MDLT |
| A8 | 端到端：真实内核 + 桥 + 真实 stdio MCP 测试服务器，agent 真实调用 MCP 工具并落 `tool.call/tool.result` | MDLT（通道 B） |
| A9 | 进程卫生：无可见窗、退出后无残留 MCP 子进程 | 证据（PID/RSS/清单） |
| A10 | 不变性：既有工具/搜索/治理工具测试不回归 | 回归测试 |

## 7. 回退

- 删除 `.eureka/config/mcp.json` 或全部 `enabled=false` → 回到零 MCP 工具面。
- 内核侧 `EUREKA_MCP_DISABLE=1` 可整功能关闭（hub 不启动；API 返回 503）。
- 单服务器故障隔离：只影响该服务器工具，不阻断内核/会话。
- UI 侧不改变既有 eureka 设置页其它区块；新增区块可独立隐藏/回退。

## 8. 边界与纪律

- 不改 `public/**`（无公共契约变更）；模块级 schema 放 `modules/模块i_EurekaProkaryon/contracts/mcp_config.schema.json`。
- 不引 claudecode / `CodeToolsService.run()` / 23333。
- Kernel 侧可用已安装的官方 `mcp` Python SDK（懒加载；缺失时状态显式 `mcp_sdk_missing`，不静默假绿）。
- Cherry 写面按 §4.2.1 逐文件列名新增授权行后执行（见 `cherry-write-surface.md` AS 行）。
- 所有正式测试经 `test_reports/_harness/test_entry_adapter.py`；MDLT 按 recipe 跑 P0–P3。
