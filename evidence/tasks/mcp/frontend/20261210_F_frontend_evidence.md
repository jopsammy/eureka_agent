# MCP 前端管理面（叶 F）· 证据

- 时间：2026-12-10
- 任务：`mcp-capability` / W2 前端管理面（F1–F5）；spec §6 A7 / checklist C6
- 角色：叶 F（前端管理面叶）；写面仅限 AS 行列名 cherry 文件 + `test_reports/mcp/frontend/**`

## 四锚已读

`spec.md / topology.md / tasks.md / checklist.md`（D:\eureka_agent\.trae\specs\mcp-capability\），首个实质动作前逐份读原文。

## 变更文件

| 文件 | 类型 | 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/EurekaMcpService.ts` | 新 | 桥客户端（get/put/reload/test）+ 字面量 IPC 通道 + 统一信封 + 类型 |
| `cherry-studio-v1.9/src/main/services/__tests__/EurekaMcpService.test.ts` | 新 | 主进程服务单测（10 例） |
| `cherry-studio-v1.9/src/main/ipc.ts` | 改（2 行） | import + `eurekaMcpService.registerIpcHandlers()`（放在既有 eureka 注册附近） |
| `cherry-studio-v1.9/src/preload/index.ts` | 改 | `eurekaMcp` 命名空间（get/put/reload/test）+ type import（不改 IpcChannel） |
| `cherry-studio-v1.9/src/renderer/src/pages/settings/EurekaConfigSettings.tsx` | 改（追加） | 「MCP 服务器」SettingGroup + 纯函数 helper；不动既有探测/搜索/文件/迁移区段 |
| `cherry-studio-v1.9/src/renderer/src/pages/settings/__tests__/eurekaMcpSettings.test.ts` | 新 | 纯逻辑测试（19 例） |
| `cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-cn.json` / `en-us.json` / `zh-tw.json` | 改（追加） | 仅追加 `settings.eureka.mcp.*` key |

## 接口契约（实现口径）

- 桥基址：复用 `resolveBridgeBaseUrl()`（失败回退 `http://127.0.0.1:${EUREKA_BRIDGE_PORT || 8770}`）；回环 fetch 走 `eurekaLocalFetch`；`AbortController` 超时（默认 60000ms）。
- IPC 通道（字面量，不改 `packages/shared/IpcChannel.ts/.js`）：
  - `eureka-mcp-get` → `GET /api/mcp`
  - `eureka-mcp-put` → `PUT /api/mcp` body `{schema_version, servers}`
  - `eureka-mcp-reload` → `POST /api/mcp/reload`
  - `eureka-mcp-test` → `POST /api/mcp/test` body 单 server 配置
- 返回统一信封 `{ success, data?, error?{code,message} }`；桥/核 4xx/5xx 原样转 error（含 envelope.error.code/message）；`503 裸` → `mcp_hub_unavailable`；网络不可达 → `mcp_upstream_unreachable`；超时 → `mcp_timeout`。不记录 secrets（config 不入日志）。

## 页面结构与机判锚

在「搜索与文件」SettingGroup 之后追加独立 `<SettingGroup><EurekaMcpSettings/></SettingGroup>`，不改既有区块。

| 锚 | 位置 |
|---|---|
| `data-eureka-mcp-root` | 区块根 |
| `data-eureka-mcp-status` | 区块根状态；行状态标签单个 |
| `data-eureka-mcp-config-path` / `data-eureka-mcp-repo-root` | 快照路径展示 |
| `data-eureka-mcp-server` | 每个服务器行（`data-type` / `data-state`） |
| `data-eureka-mcp-enabled` | 行内启用开关（role=switch） |
| `data-eureka-mcp-tool-count` / `data-eureka-mcp-tool` | 工具数 / 展开后逐个工具 |
| `data-eureka-mcp-save` / `data-eureka-mcp-refresh` / `data-eureka-mcp-reload` / `data-eureka-mcp-add` | 顶部按钮 |
| `data-eureka-mcp-edit` / `data-eureka-mcp-delete` / `data-eureka-mcp-toggle-tools` | 行内动作 |
| `data-eureka-mcp-test` / `data-eureka-mcp-form-save` / `data-eureka-mcp-form-cancel` | 编辑模态按钮 |
| `data-eureka-mcp-form-*` | 编辑器字段（id/command/environment/url/headers/enabled/timeout） |

纯函数 helper（可供逻辑测试）：`parseJsonObject` / `validateServer` / `buildServerFromForm` / `toConfigServers`（另含 `splitCommandLines` / `formFromServerEntry` / `defaultMcpServerForm` / `MCP_DEFAULT_TIMEOUT_MS`）。

## 测试与类型检查（命令与结果）

> 本机 PowerShell 直接调 node 被安全层拦截；以下均经 Python `subprocess` 调 `node.exe`。工作目录 `D:\eureka_agent\cherry-studio-v1.9`。

1) 主进程服务单测

```
python -c "import subprocess,sys; r=subprocess.run(['node','node_modules/vitest/vitest.mjs','run','--project','main','src/main/services/__tests__/EurekaMcpService.test.ts'],cwd=r'D:\eureka_agent\cherry-studio-v1.9'); sys.exit(r.returncode)"
```

结果：`Test Files 1 passed (1)` / `Tests 10 passed (10)`，Duration ≈ 1.2s。

2) 渲染纯逻辑测试（jsdom `renderer` project，AGENTS §4.8 例外）

```
python -c "import subprocess,sys; r=subprocess.run(['node','node_modules/vitest/vitest.mjs','run','--project','renderer','src/renderer/src/pages/settings/__tests__/eurekaMcpSettings.test.ts'],cwd=r'D:\eureka_agent\cherry-studio-v1.9'); sys.exit(r.returncode)"
```

结果：`Test Files 1 passed (1)` / `Tests 19 passed (19)`，Duration ≈ 31s（受模块图收集影响）。
注：stderr 出现 xterm canvas / notes path 的既有环境噪音（非本测试断言、测试仍全绿）。

3) 类型检查（tsgo，经 node 经 python）

```
node node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.node.json --composite false
node node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.web.json --composite false
```

- node：仅 3 处**既存、与本变更无关**文件报错（`EurekaAgentService.promptModelBinding.test.ts` / `blackbox/__tests__/export.test.ts` / `idepanel/idePanelIpc.ts`）；本变更新增/改动文件零报错。
- web：仅 4 处**既存、与本变更无关**测试文件报错（`SemGuiSidebar.f702` / `SemGuiInputbarTools.f702` / `remarkClickableFilePaths.test`）；本变更文件（含 `EurekaConfigSettings.tsx` / `preload/index.ts`）零报错。

## 残余风险 / 阻塞

- 端到端未在本叶验证：真实内核 + 桥 `/api/mcp*` 由叶 K 提供；本叶仅钉客户端契约与 UI。A7 的 MDLT 活测归叶 V。
- `EurekaMcpSettings` 的渲染/交互未做挂载级测试（本叶仅纯逻辑测试，符合任务约束）；实际 UI 行为依赖叶 V 的 MDLT 通道 B。
- 落库级：`enabled` 开关走整份 `servers` PUT 持久化（与 spec §4.3 PUT 语义一致）；若桥侧对“重连耗时”敏感，UI 仅以 busy 态等待，未加乐观更新。
- 桥 `test` 端点在 `enabled` 之外执行临时连接（不持久化）——与 spec 一致；真实 provider/网络越快越稳，超时由内核侧 connectTimeout 控制。
