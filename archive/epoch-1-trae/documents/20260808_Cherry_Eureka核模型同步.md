# 2026-08-08 Cherry Eureka Agent 核模型同步

> **类型**：Cherry 参考仓定向改造（人类授权）
> **依据**：2026-08-08 用户在 Eureka agent 内发送测试消息报错：
> `AI_ProviderSpecificError: KernelStepError`，opencode 核日志显示
> `Provider request failed with HTTP 503: Endpoint is unavailable.`

## 一、问题根因

1. **EurekaAgentService 创建 opencode 核会话时未传模型**：`POST /api/session` payload 只有 `{ agent }`，未携带 Cherry 绑定的 model（`session.model`）。
2. **opencode 核没有 Cherry 的 provider 配置**：opencode serve（4096）启动时加载 `~/.config/opencode/opencode.json`，其中 deepseek 相关 provider 均 `disabled`，仅 `cf-openai` 启用。核因此 fallback 到默认 provider 请求 `cf.xinx.best` → HTTP 503。
3. **opencode serve 无动态 provider 注册 API**（`/api/provider` 仅 list/get 只读）——provider 只能通过全局 config 文件注入。

## 二、修复方案

### 2.1 核 provider 同步（幂等）

1. 从 Cherry redux 读取启用的 provider（`getAvailableProviders`，已做 apiHost 格式化）。
2. 映射为 opencode provider 配置并**合并**写入全局 `~/.config/opencode/opencode.json`（保留用户原有字段）：
   - key：`Cherry-<providerId>`
   - npm：按 provider type 映射（`openai`/`new-api` → `@ai-sdk/openai-compatible`；`anthropic` → `@ai-sdk/anthropic`）
   - options：`{ apiKey: <明文>, baseURL: <apiHost> }`
   - models：该 provider 的全部 models（id → `{ name }`）
3. 幂等：config 已包含同 key 同 apiKey 的 provider 时跳过写盘。
4. 过滤：拒绝 apiKey 为空或以 `http(s)://` 开头的污染值。

### 2.2 一键启动时直接映射（新增 OpenCodeKernelManager）

- **新增** `src/main/services/OpenCodeKernelManager.ts`：opencode 核进程管家
  - `syncAllProviders()`：全量同步启用 provider 到全局 config，返回写入数
  - `ensureRunning()`：核未健康时自动拉起（spawn serve）
  - `restart()`：kill 4096 占用进程（含外部手动起的 serve）+ 重新拉起
  - `ensureReady()`：同步 → config 变化则重启 → 否则确保运行
- **IPC**：`kernel:ensureReady`（IpcChannel.Kernel_EnsureReady + ipc.ts + preload `window.api.kernel.ensureReady`）
- **一键启动**：EurekaQuickStartButton 步骤 0.5 调用 `kernel.ensureReady()`——启动时直接映射好模型

### 2.3 session.create 传模型（EurekaAgentService）

- payload 增加 `model: { id: <modelId>, providerID: 'Cherry-<providerId>' }`（Model.Ref）。
- modelId 从 `session.model`（格式 `providerId:modelId`）解析。
- provider→config 映射提取为共享函数 `buildKernelProviderConfig`（KernelManager 导出，EurekaAgentService 复用，单一真相源）。

### 2.4 工具乱飞根因与修复（同日，终版）

- 现象：问"你是谁"也会疯狂调用大量工具。
- **根因**（定位）：
  1. opencode 核默认 agent = `build`（编码 agent，system prompt："inspecting the workspace... using tools"）。
  2. EurekaAgentService 创建会话时传 Cherry 的 `agent_xxx` id——核内不存在 → `Agent.resolve()` fallback 到默认 `build`。
  3. 会话 location 默认 = serve 的 cwd（D:\eureka_agent 项目目录）→ build 对任意输入都"检查工作区+调工具"。
- 修复：KernelManager 注入 `agent.eureka`（助手人设 prompt，**不 deny 工具**，工具保持可用）+ EurekaAgentService 会话指定 `agent: 'eureka'`。
- 附带修复：SessionMessageService 桥接 `publishToBus: false`——此前 EurekaAgentService 默认双发射（HTTP SSE + SessionStreamBus IPC），GUI 会话双渲染出"两条回复"。

## 三、影响面

- **新增**：`src/main/services/OpenCodeKernelManager.ts`；`packages/shared/IpcChannel.ts`（Kernel_EnsureReady）
- **修改**：`src/main/services/agents/services/EurekaAgentService.ts`（sync + model 传递）、`src/main/ipc.ts`、`src/preload/index.ts`、`src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx`
- **安全注意**：apiKey 以明文写入 `~/.config/opencode/opencode.json`（opencode 核运行所需；CLI 场景 Cherry 用 `{env:...}` 引用，Eureka serve 场景暂用明文，后续由 Cherry 托管进程注入 env 后可改回）
- **回退**：还原 EurekaAgentService 的 createKernelSession 与 invoke、删除 KernelManager 与 IPC/preload/按钮接入点

## 四、验证记录

- [x] 手动重启 serve 后 `GET /api/provider` 可见 `Cherry-deepseek`（模型链路打通）
- [x] typecheck 全绿（tsconfig.node.json + tsconfig.web.json exit 0）
- [x] config 同步链路：一键启动写入 `Cherry-deepseek`（含 key/baseURL/models）成功
- [ ] Eureka agent 发送测试消息 → 文本流正常返回（用户 GUI 实测）
