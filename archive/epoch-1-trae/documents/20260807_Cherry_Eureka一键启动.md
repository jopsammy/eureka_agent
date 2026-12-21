# 2026-08-07 Cherry Eureka Agent 一键启动

> **类型**：Cherry 参考仓定向改造（人类授权）
> **依据**：2026-08-07 人类在 S1 阶段集成验证实测后提出的三点体验诉求：
> 1. 顶部导航（首页/智能体旁）直接加「Eureka Agent」按钮，一键启动；
> 2. 添加 agent 时「选择模型」没有东西可选（模型列表为空）——需要自动部署；
> 3. Git Bash 那一步要手动选——需要自动化。
>
> **二次修正（同日）**：一键启动必须与 provider 配置**完全解耦**——即使一个 provider 都没配置也要能拉起 Eureka（启动服务 + 创建 agent + 进入聊天页），模型缺失不再报错阻断，改为在聊天页内显式提示引导配置。
> **AGENTS.md 边界**：cherry-studio-v1.9「本体零改动；S1 定向改造」。本次属于表现层定向改造，不触碰 `CodeToolsService.run()`、claudecode、agent 路由等既有改造面。

---

## 一、问题根因

1. **一键启动缺失**：Cherry 无 Eureka Agent 专用入口，需手动「设置 → API 服务器 → 启用并启动 → 新建 agent → 选 eureka 类型 → 选模型 → 保存」。
2. **模型列表为空**：agents API `GET /v1/models` 读取 `provider.models`（redux `state.llm.providers`），而 Cherry 主 UI 的模型实际来自 `user_model` 表 + 手动"获取模型列表"（`fetchModels`）。未执行过拉取时 `provider.models` 为空数组 → AgentModal 无模型可选、`createAgent` 的 `validateAgentModels` 校验失败。
3. **Git Bash 手动选择**：`getGitBashPathInfo()` 本身会触发 `autoDiscoverGitBash`（findGitBash 自动探测常见 Git 路径），但 AgentModal 仍展示「Select」按钮让用户手动选，未充分利用自动发现结果。

## 二、改造方案（renderer 侧，不碰 main 服务）

### 2.1 顶部 TabBar 新增「Eureka Agent」按钮

`src/renderer/src/components/Tab/TabContainer.tsx` 的 `RightButtonsContainer` 前插入按钮组件（`EurekaQuickStartButton`），点击触发一键启动编排。

### 2.2 一键启动编排（新组件 `EurekaQuickStartButton.tsx`）

顺序执行（**任一步失败均不阻断后续，模型缺失不报错**）：
1. **启动 API server**（若未运行）：`useApiServer().startApiServer()`（已带端口 fallback），等待 `apiServerRunning`。
2. **尽力确保模型可用**（best-effort）：调用 `GET /v1/models`；若为空，从已启用且有 apiKey 的 provider 执行 `fetchModels` 拉取 → dispatch `llm/updateProvider` 注入 `provider.models` → 重新拉取。**没有任何 provider 可拉取时静默跳过，不抛错。**
3. **确保 eureka agent 存在**：查询现有 agents，若无 `type==='eureka'` 的 agent，用第一个可用模型自动创建；**模型为空也创建**（`model: model?.id ?? ''`），由 opencode 核驱动，Cherry 侧 model 只是可选绑定标签。
4. **跳转**：`setActiveAgentId(agent.id)` + `navigate('/agents')`。
5. **Git Bash**：`window.api.system.getGitBashPathInfo()` 已自动发现（幂等），无需用户操作。

### 2.2a 模型解耦支撑（main + renderer 侧）

| 文件 | 改动 |
|------|------|
| `src/main/services/agents/BaseService.ts` | `validateAgentModels()` 对 `type==='eureka'` 直接 return（eureka 由 opencode 核驱动，Cherry 侧 model 非硬性要求） |
| `src/main/services/agents/services/SessionService.ts` | `createSession` 的 `insertData.model` 由 `|| null` 改为 `|| ''`——sessions.model 列 NOT NULL，空模型 agent 的默认 session 插入不再违反 SQLITE_CONSTRAINT_NOTNULL（与 AgentService.createAgent 的 `req.model` 空串处理一致） |
| `src/renderer/src/types/agent.ts` | `CreateAgentRequestSchema` 用 `superRefine`：仅非 eureka 类型要求 model 非空 |
| `src/renderer/src/pages/agents/AgentChat.tsx` | eureka agent 且 `!agent.model` 时，在 Header 下渲染 Alert 提示条：「Eureka Agent 未绑定模型 / 请在设置 → 服务商（Provider）中配置模型后，再回到这里开始对话。」 |
| `src/renderer/src/components/Popups/agent/AgentModal.tsx` | onSubmit 校验放行 eureka 空模型（`!form.model && form.type !== 'eureka'` 才报错） |

### 2.3 AgentModal Git Bash 体验优化（可选）

自动发现成功后（`source==='auto'`）隐藏「Select」按钮，仅显示路径与「Auto-discovered」提示。

## 三、行为变更

| 场景 | 改造前 | 改造后 |
|------|--------|--------|
| 使用 Eureka Agent | 手动 4-5 步配置 | 顶部一键，自动启动+模型部署+agent 创建+跳转 |
| 模型列表为空（有 provider 可拉取） | AgentModal 无模型可选，创建失败 | 一键启动自动拉取模型注入，AgentModal 可选 |
| **未配置任何 provider** | **启动报错「No available models」，无法进入** | **照常拉起：API server 启动 + eureka agent 创建（空模型）+ 进入聊天页，页内 Alert 提示「未绑定模型 → 去设置 → 服务商配置」** |
| Git Bash | 手动选路径 | 自动发现，无需操作 |

## 四、影响面

- **新增**：`src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx`（含编排逻辑）
- **修改**：`src/renderer/src/components/Tab/TabContainer.tsx`（挂载按钮）
- **修改**：`src/renderer/src/pages/agents/AgentChat.tsx`（eureka 无模型 Alert）、`src/renderer/src/components/Popups/agent/AgentModal.tsx`（放行 eureka 空模型）
- **修改**：`src/renderer/src/types/agent.ts`（CreateAgentRequestSchema superRefine）、`src/main/services/agents/BaseService.ts`（validateAgentModels eureka 分流）
- **复用**：`useApiServer` / `useAgents` / `useActiveAgent` / `fetchModels` / `llm/updateProvider`——零新服务端逻辑
- **回退**：删除按钮组件与 TabContainer 挂载点、还原 BaseService/agent.ts/AgentChat/AgentModal 即可

## 五、验证记录

- [x] 顶部出现「Eureka Agent」按钮（TabContainer RightButtonsContainer，HMR 生效）
- [x] typecheck 全绿（tsconfig.node.json + tsconfig.web.json 均 exit 0）
- [x] 模型链路实测：`GET /v1/models` 原返回 0 → 根因确认（provider.models 空、cherryin 可拉取）；`open.cherryin.net/v1/models` 实测 200 返回模型列表
- [x] cherryin provider type='openai'，被 ensureModels 候选过滤覆盖
- [x] Git Bash 自动发现：`C:\Program Files\Git\bin\bash.exe` 存在，`getGitBashPathInfo` 自动发现幂等；AgentModal source='auto' 时隐藏 Select 按钮
- [x] 模型解耦链路（静态验证）：BaseService eureka 分流 + CreateAgentRequestSchema superRefine + AgentModal 放行 → 空模型创建 eureka agent 不报错；AgentChat 无模型 Alert 已挂载
- [ ] 一键点击实测（未配置 provider 场景）：点击顶部「Eureka Agent」→ 应直接进入 eureka 聊天页 + 显示「未绑定模型」提示条（需用户在 Cherry GUI 点击验证）
