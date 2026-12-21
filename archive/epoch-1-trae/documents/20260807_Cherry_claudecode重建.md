# 20260807 Cherry claudecode SDK 完全自建替换

> 对应 tasks.md Task 10（Batch 6 扩展，人类裁决核心工程）。2026-08-07 人类裁决：`@anthropic-ai/claude-agent-sdk` 必须完全移除，claudecode 换自建实现，此为本工程根本面。

## (1) 做到哪里

- 新建（2 个）：
  - `cherry-studio-v1.9/src/main/services/agents/services/claudecode/sdk-types.ts`（509 行）——自建 SDKMessage 判别联合（assistant/user/stream_event/system init+compact_boundary/result）、PermissionResult/PermissionUpdate/PermissionMode/CanUseTool、HookCallback/HookInput/HookJSONOutput、SdkPluginConfig/McpHttpServerConfig/McpSdkServerConfigWithInstance/McpServerConfig、Options 全集。ContentBlockParam/ImageBlockParam/TextBlockParam 从 `@anthropic-ai/sdk` 保留导入。类型 shape 以 .pnpm store 中保留的 SDK 0.3.185 真实 sdk.d.ts 为基准精确对齐（含必填性）。
  - `claude-runtime.ts`（~240 行）——自建 query() 等价物：child_process.spawn claude 二进制 + `--output-format stream-json --input-format stream-json --verbose`；options 映射 CLI 参数（resume/permission-mode/allowed-tools/disallowed-tools/max-turns/settings/add-dir/system-prompt/effort/thinking/strict-mcp-config/mcp-config/include-partial-messages/dangerously-skip-permissions/permission-prompt-tool）；stdin 写 stream-json 用户帧、stdout 逐行 JSON 解析 yield SDKMessage、stderr 转发、AbortSignal kill。
- 改造（10 个）：index.ts（import 改自建）、transform.ts（SDKMessage→自建）、tool-permissions.ts（Permission→自建）、packages/shared/agents/claudecode/types.ts（内联最小 ClaudeCodeSystemMessage + PermissionUpdate，避免 renderer 编译图触碰 main）、renderer env.d.ts/preload/index.ts/store/toolPermissions.ts/useAgentToolApproval.ts（PermissionUpdate→@shared/agents/claudecode/types）、bundledBinaries.ts（CLAUDE_BINARY_PATH 环境变量→常见安装路径→where/which claude 三级探测，移除 SDK require_）、__tests__/transform.test.ts 与 tools.test.ts（import 来源改自建）。
- 验证：12 个改动文件 GetDiagnostics 零诊断；`tsc --noEmit` main/renderer 过滤相关文件零错误；全局 Grep `@anthropic-ai/claude-agent-sdk` 零残留 import（仅注释/文档字符串/不可改测试字符串）。
- 未触碰：CodeToolsService.ts、`@anthropic-ai/sdk` 全部 import、nativeRuntime/runtimeEnv/utils 三个测试。

## (2) 未闭合

- `bundledBinaries.test.ts`（不在可写清单）：`expect(resolveClaudeExecutablePath()).toContain('@anthropic-ai+claude-agent-sdk')` 断言与新解析逻辑不匹配，运行该测试会失败——需后续更新该测试断言。
- 运行时验证（真实 spawn claude 二进制 + opencode serve 联调）留待阶段集成验证。
- pnpm 环境：node_modules 顶层链接整体缺失（仅 .pnpm store），pnpm install 因私有包 `@cherrystudio/ripgrep@1.0.0` tarball 404 失败——完整 `npm run build` 无法在当前环境执行，以 tsc 过滤验证替代（subagent 手工恢复了 16 个关键包 junction 链接用于验证）。

## (3) 下一步

- 阶段集成验证（四门槛）+ 锚点文档收尾 + GN-004 T3 审查。
- 更新 `bundledBinaries.test.ts` 断言（列入收尾）。
