# reasoning-level-control · note（三段交接）

## (1) 工程过程

- 2026-12-10：人类指令「GUI/TUI 缺显式合理的 provider 思考链长度参数入口；各 provider 写法不同；考虑巧妙优雅方案」。
- 只读勘察四路（核桥/GUI/TUI/方言）+ W1 只读实现设计。
- 人类裁决（[V]）：A 统一档位+复用 variant、auto+五档+可选预算、代码内置方言表、授权 GUI 写面。
- 四锚 v1 → GN-004 七轮（v1–v6 均 HARD：8/3/1/3/1/1；v7 **CAUTION-PASS，HARD=0**）→ 执行。
- 波1（W1a/b、W3a/b、W4a）→ 波2（W1c/d/e、W2=N/A）→ 波3b（W3c/d/e、W4b/c/d）→ 通道 A。

## (2) 交接状态

- **实现完成；整体未闭合**（三值：`未闭合`）。
- 已闭合（机测）：R1/R2/R2b/R2c/R3/R3b/R4a/R4b/R5（纯逻辑）/R6。
- 未闭合：W5b 通道 B `BLOCKED`（无 key）；W5d 人类活测未发生；组件挂载测试未建（A 组 token）；cargo 1 既有失败；W4 `client.rs` 恢复无基线 diff。
- 定档：L2（四锚 + GN-004 七轮）。

## (3) 最终结果

### 落盘文件
- **模块i**：`session/provider_dialects.py`（新）、`provider_runner_pool.py`、`http_api.py`；测试 `test_provider_dialects.py`（新）+ 3 个扩展。
- **模块0**：`u0_provider_catalog.py`、`u0_http_bridge.py`；测试 `test_u0_provider_catalog.py`（扩展）、`test_u0_provider_catalog_route.py`（新）。
- **cherry**：`prokaryonProviderContract.ts`、`EurekaAgentService.ts`、`SessionMessageService.ts`、`messageThunk.ts`、`types/agent.ts`、`Inputbar/types.ts`、`ThinkingButton.tsx`、`thinkingTool.tsx`、`AgentSessionInputbar.tsx`、`services/agentReasoningLevel.ts`（新）、`ipc.ts`、`preload/index.ts`、三语 locales；测试 3 个（新）。
- **模块16**：`ui/command.rs`、`app.rs`、`bridge/client.rs`、`ui/layout.rs`。

### 测试（主线程独立复跑）
- pytest：**133 passed**（模块i/模块0 核心 8 文件）。
- cherry vitest：**43 passed / 3 files**（新增 reasoning 测试）。
- cargo：**527 passed / 1 failed / 1 ignored**；失败 = `app::completion::tests::portsel_query_budget_large_index_red_first`（FileIndex 50k debug ≤30ms；completion 不引用命令表，非本次文件，隔离亦失败 → 环境敏感/既有）。

### 机制（最终）
- 统一档位 `auto/off/low/medium/high/max`（xhigh 仅 catalog 声明时出现）；UI 选档 → 会话 `variant`。
- 显式 `auto` 发字面 `'auto'`（核短路空 options，重置残留）；未设置不携带。
- 方言表唯一真源 = 模块i `provider_dialects.py`；capabilities 由 pool 生产；桥只代理核 catalog。
- UI 只渲染 `model_capabilities.levels` 合法档 + 近似/不可关闭标注；catalog 不可达 → 控件隐藏/仅 auto。

### 残差（显式）
1. 通道 B BLOCKED（无 key）；真实 provider 接受度 O1 未验证。
2. 人类活测/签收未发生（GUI 需构建重启；TUI `/think` 实发）。
3. 组件挂载测试未建（vitest.config.ts = A 组 token，按裁决停手）。
4. cargo 1 项既有性能预算失败（环境敏感，不宣称全绿）。
5. W4 `bridge/client.rs` 恢复风险：grep 确认 fork/limits/prompt_tokens/providerID/variant/model_ref/usage 均在（2317 行），但无不可变基线逐行 diff；建议合流前人工复核。
6. cherry 既有 renderer-browser collect 失败（非本次）。

### 实测缺陷修复（2026-12-10 追加）
- 缺陷：agent 会话看不到思考灯泡。根因 = AgentSessionInputbar 传字符串 model（provider:model），ThinkingButton 按对象取 provider/id → undefined → capability null → 隐藏。
- 修复：parseModelRef + esolveReasoningCapability modelId 唯一匹配兜底 + ThinkingButton 解析；deepseek:deepseek-chat（契约无）→ 仍隐藏（正确）。
- 验证：主线程独立复跑 67 passed；已 build（out/ 2:27）；待重启活测。

### 一般性修复（2026-12-10 二次追加）
- 缺陷：全 GUI 无灯泡（deepseek-flash/minimax-m4）。根因 = 	hinkingTool.condition 依赖 isReasoningModel 白名单（Chat）与 session 就绪（Agent）。
- 修复：condition 恒 true；ThinkingButton catalog 驱动（有档即显示，Chat/Agent 同）；无档回退 Legacy；Chat 写 ssistant.settings.reasoning_effort，Agent 写 localStorage+variant。
- 位置：输入栏左侧工具栏（可右键显隐/拖动）。
- 验证：49+25+27 passed；已 build（out/ 2:48）。

### 进入 eureka UI 崩溃修复（2026-12-10 三次追加）
- 根因：sessionData 未就绪 → onReasoningLevelChange undefined → ThinkingButton 误走 Chat → useAssistant(agent id) 抛错 → ErrorBoundary。
- 修复：render 传 scope；ThinkingButton 以 scope 判定 agent；AgentReasoningControl 无 capability → null（不回退 Legacy）。
- 验证：74 passed；build out/ 2:54；待重启。
- 教训：agent scope 组件挂载测试缺失（A 组 token）。

### 空白壳与五态降级（2026-12-10 四次追加）
- 现象：eureka 输入栏 30px 空白不可点。
- 根因：AgentReasoningControl capability null → return null，ToolWrapper 仍占 30px。
- 修复：五态（loading/ready/unavailable/no-model/unsupported）灰色灯泡 + tooltip + 点击重试；1.5s 有界重试；IPC 回退 8770。
- 验证：60+25+27 passed；build out/ 3:09。
- 待：人类重启看 tooltip 文案，定位 catalog/model 上游。

### 止血 fallback（2026-12-10 五次追加）
- 现象：deepseek-flash/minimax-m4 全灰。
- 修复：catalog unavailable/unsupported + modelId → fallback 五档可用（标注通用档位）；IPC 四候选（resolved→sidecar→env port→硬编码 8770）。
- 验证：60+25+27 passed；build out/ 3:22。
- 未闭合：catalog 失败逐环根因未实证；Chat fallback 仍 Legacy。
