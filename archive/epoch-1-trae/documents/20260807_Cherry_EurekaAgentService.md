# 20260807 Cherry EurekaAgentService 实现

> 对应 tasks.md Task 6（[P]-3）。S1 spec 人类批准后 Batch 4 交付。

## (1) 做到哪里

- 创建文件：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（约 670 行含注释）。
- `invoke()` 五步链路：create_session（POST /api/session，`lastAgentSessionId` 复用、409 退化新建）→ send_prompt（POST /api/session/:id/prompt，payload `{prompt:{text}}`）→ 订阅 SSE（GET /api/event，fetch streaming + 手写帧解析，按 sessionID 过滤）→ SSE→TextStreamPart 映射（复制 U0 sse_mapper.py 同款 9 种分发表）→ 双通道发射（aiStream.emit('data') + sessionStreamBus.publish 直达 IPC）。
- 字段适配：以 Cherry 渲染层实际消费为准——text-delta/reasoning-delta 用 `text` 字段、tool-result 用 `output` 字段（证据：claudecode/transform.ts L202-206、AiSdkToChunkAdapter L214、SessionMessageService L72、handleToolCallChunk.ts L326）；映射器保留 U0 语义字段同时补齐 Cherry 消费字段。
- 生命周期：abort → POST /api/session/:id/interrupt → emit cancelled；SSE 连接/监听器 finally 清理；finishOnce 互斥单发。
- `publishToBus` 选项（默认 true）：若经 SessionMessageService 桥接接入应置 false 避免双发射。`aiStream.sdkSessionId` = opencode session id。
- **permission.v2.asked / question.v2.asked 分流至 handleControlRequest，绝不 emit chunk**（留 U3 通道）。

## (2) 未闭合

- 真实核连通性联调（opencode serve 未运行）+ Cherry 依赖未安装（node_modules 空），运行时验证留待阶段集成验证。
- Task 7 发现共享类型缺口：`renderer/src/types/agent.ts` 的 `AgentTypeSchema = z.enum(['claude-code'])` 不含 eureka——并入 Task 9（SDK 移除）一并收敛。
- s0402 前端三重闸（单测/E2E/Mock 回归）未执行——依赖就绪后由主线程拉起。

## (3) 下一步

- Batch 5：Task 8（A3 硬拦截 + 资源边界声明层）串行启动。
- Batch 6：Task 9（SDK 移除 + 类型缺口收敛 + 流适配验证）。
