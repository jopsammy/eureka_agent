# 20260807 Cherry SDK 移除（Task 9）

> 对应 tasks.md Task 9（Batch 6）。断网导致首份报告丢失，此处为恢复后的确认记录。

## (1) 做到哪里

- `package.json`：`@anthropic-ai/claude-agent-sdk` 0.3.185 已从 dependencies 移除，8 个平台 optionalDependencies 已移除（git diff 确认）。
- `AgentStreamInterface.ts`：`AgentThinkingOptions` 已内联定义（无 SDK 类型依赖，注释说明与 renderer AgentEffortSchema/AgentThinkingConfigSchema 同步）。
- `renderer/src/types/agent.ts`：`AgentTypeSchema = z.enum(['claude-code', 'eureka'])`（Task 7 遗留缺口收敛）。
- 流适配：EurekaAgentService 产出 TextStreamPart 已按 AiSdkToChunkAdapter 消费字段对齐（text-delta/reasoning-delta 用 text、tool-result 用 output）。
- **范围扩展（人类裁决）**：SDK 移除导致 claudecode 编译失败——人类裁决「SDK 必须完全移除，claudecode 换自建实现」，转入 Task 10。

## (2) 未闭合

- claudecode 重建（Task 10）——人类裁决核心工程，已完成。

## (3) 下一步

- Task 10 交付后：阶段集成验证 + GN-004 T3。
