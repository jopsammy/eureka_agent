# 20260807 Cherry claude 彻底铲除（Task 11）

> 对应 tasks.md Task 11。2026-08-07 人类裁决终版：claudecode 的 SDK/CLI 彻底铲除，后续一切 agent 功能走 opencode 核；Skill 系统一并移除；agent.type 自研化。Task 10（claudecode 重建）因裁决升级废弃。

## (1) 做到哪里（四波）

**第一波 claudecode 目录整删（17 文件）**：
- 删除 `src/main/services/agents/services/claudecode/`（15 文件：index/transform/tool-permissions/claude-runtime/sdk-types/claude-stream-state/runtimeEnv/tools/commands/utils + 5 测试）
- 删除 `packages/shared/agents/claudecode/`（types.ts/constants.ts）
- 新建 `packages/shared/agents/types.ts`：迁移 PermissionUpdate/AgentRawValue/AgentSystemMessage/GLOBALLY_DISALLOWED_TOOLS/SOUL_MODE_DISALLOWED_TOOLS/CHANNEL_SECURITY_PROMPT
- `SessionMessageService.ts` registry → `{ 'code-agent': EurekaAgentService, 'eureka': EurekaAgentService }`，统一 new
- `BaseService.ts`：`SUPPORTED_AGENT_TYPES = ['code-agent', 'eureka']`，listMcpTools 移除 claude builtin 注入
- `SessionService.ts`/`AgentService.ts`：'claude-code' → 'code-agent'
- `bundledBinaries.ts`：删除 resolveClaudeExecutablePath/getClaudeNativePackageCandidates 等 5 个函数（仅保留 ripgrep）
- renderer/preload 7 文件 import 改 `@shared/agents/types`；agent.ts/AgentModal/codeTools/migrate/messageThunk/agentSession/openapi-spec 类型字眼改 'code-agent'

**第二波 Skill 系统移除（24 文件）**：
- 删除 SkillService/SkillRepository/SkillInstaller/AgentSkillRepository、builtinSkills.ts、mcpServers/skills.ts、migrateSkillsPerAgent.ts、SkillSearchService.ts、useSkills.ts、两个 SkillsSettings 页面、types/skill.ts、fixtures、相关测试
- `ipc.ts` 删 9 个 skill handler；`AgentService.ts` 删 3 处 initSkillsForAgent；preload/IpcChannel 同步清零；`BuiltinAgentProvisioner.ts` 移除 .claude/skills 拷贝；`DataMigrationService.ts` 删 data_0002 条目；`markdownParser.ts` 删 skill 专属函数；`cherryclaw/prompt.ts` 删 SKILLS_GUIDANCE；SettingsPage/AgentSettingsPopup/useResourcePanel 移除 skill 入口
- 数据库决策：skills/agent_skills 表定义保留（数据兼容），data_0002 迁移条目删除

**第三波（并入）**：agent type 自研化 'code-agent' 完成（'code-agent' + 'eureka' 均走 opencode 核）

**第四波 CLAUDE_* 残留清理（7 文件 11 处）**：
- AgentStreamInterface.ts/cherryclaw prompt.ts/WeChatProtocol.ts 注释去 claude
- `SessionService.ts` `.claude/commands` → `.agent/commands`（行为变更：既有 .claude/commands 配置不再读取，需迁移）
- apiServer agents handlers/messages.ts、utils/mcp.ts、renderer types/agent.ts 注释清理

## (2) 未闭合

- **环境限制**：node_modules 部分安装（tsc 无法全量运行），以 GetDiagnostics + 过滤验证替代；改动文件全部零诊断。
- **运行时验证**：Cherry 启动 + eureka/code-agent 可用 + 阶段集成验证（四门槛）留待环境就绪。
- **已知保留项（需后续波次）**：`CodeToolsService.ts` 的 claudeCode CLI 工具链（S1 禁止触碰）；`codeTools.ts`/`migrate.ts` 中 'claude-code' 是 CLI 工具 key（非 agent type，配套 CodeToolsService）；`resources/builtin-agents/cherry-assistant/agent.json` 的 `"type": "claude-code"` 死数据；`tests/apis/agents/agents.http` 过时请求体；provider/模型/logo/i18n 品牌（用户裁决保留）。
- `bundledBinaries.test.ts` 的 claude 断言已删（保留 ripgrep 4 用例）。

## (3) 下一步

- 阶段集成验证（四门槛）+ 锚点文档收尾（current-note.md/README.md）+ GN-004 T3 审查。
- 环境依赖修复后：完整 `npm run build` + Cherry 启动验证。
