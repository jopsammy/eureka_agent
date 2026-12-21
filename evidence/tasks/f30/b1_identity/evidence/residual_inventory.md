# f30 R1 D3 residual inventory (b1 surface, non-gating reference)

> Source: `evidence/scan_inventory_b1_surface.json` (`--surface b1`, root = `D:\eureka_agent\cherry-studio-v1.9`).

> Totals: files_scanned=574, total_hits=289, whitelisted=65, unwhitelisted=224.

> Whitelist applied: W-DEP-SCOPE + W-LICENSE + W-DEP-PATH (3 active).

> Category is dominant-per-file; per-hit detail in `unwhitelisted_dump.txt`.


## summary (file -> count -> category -> suggested batch)

| file | count | category | suggested batch |
|---|---:|---|---|
| `electron-builder.yml` | 1 | B4（D7 更新源） | B4/D7 |
| `packages/shared/__tests__/utils.test.ts` | 1 | 测试夹具 | 随源码批次 |
| `packages/shared/agents/types.ts` | 1 | 待决策残留 | 待决策 |
| `packages/shared/anthropic/index.ts` | 1 | 待决策残留 | 待决策 |
| `packages/shared/config/constant.ts` | 1 | 待决策残留 | 待决策 |
| `packages/shared/utils/index.ts` | 2 | 功能性外联标识 | 待决策（外联面审计） |
| `src/main/apiServer/app.ts` | 2 | 待决策残留 | 待决策 |
| `src/main/apiServer/generated/openapi-spec.json` | 7 | 待决策残留 | 待决策 |
| `src/main/apiServer/middleware/openapi.ts` | 1 | 待决策残留 | 待决策 |
| `src/main/apiServer/routes/knowledge/__tests__/handlers.test.ts` | 2 | 测试夹具 | 随源码批次 |
| `src/main/apiServer/routes/knowledge/handlers.ts` | 5 | 待决策残留 | 待决策 |
| `src/main/index.ts` | 1 | 待决策残留 | 待决策 |
| `src/main/knowledge/preprocess/PaddleocrPreprocessProvider.ts` | 1 | 功能性外联标识 | 待决策（外联面审计） |
| `src/main/mcpServers/assistant.ts` | 5 | 待决策残留 | 待决策 |
| `src/main/mcpServers/hub/README.md` | 2 | 文档/注释 | 随源码批次 |
| `src/main/services/AnalyticsService.ts` | 1 | 功能性外联标识 | 待决策（外联面审计） |
| `src/main/services/AppMenuService.ts` | 6 | 待决策残留 | 待决策 |
| `src/main/services/AppService.ts` | 4 | 待决策残留 | 待决策 |
| `src/main/services/BackupManager.ts` | 17 | 待决策残留 | 待决策 |
| `src/main/services/CacheService.ts` | 4 | 待决策残留 | 待决策 |
| `src/main/services/CodeToolsService.ts` | 5 | 待决策残留 | 待决策 |
| `src/main/services/ConfigManager.ts` | 4 | 待决策残留 | 待决策 |
| `src/main/services/LocalTransferService.ts` | 1 | 功能性外联标识 | 待决策（外联面审计） |
| `src/main/services/MCPService.ts` | 2 | 功能性外联标识 | 待决策（外联面审计） |
| `src/main/services/NodeTraceService.ts` | 1 | 功能性外联标识 | 待决策（外联面审计） |
| `src/main/services/NutstoreService.ts` | 2 | 功能性外联标识 | 待决策（外联面审计） |
| `src/main/services/OpenClawService.ts` | 4 | 待决策残留 | 待决策 |
| `src/main/services/OpenCodeKernelManager.ts` | 2 | 待决策残留 | 待决策 |
| `src/main/services/ReduxService.ts` | 4 | 待决策残留 | 待决策 |
| `src/main/services/SelectionService.ts` | 2 | 功能性外联标识 | 待决策（外联面审计） |
| `src/main/services/ShortcutService.ts` | 4 | 待决策残留 | 待决策 |
| `src/main/services/StoreSyncService.ts` | 4 | 待决策残留 | 待决策 |
| `src/main/services/TrayService.ts` | 1 | 待决策残留 | 待决策 |
| `src/main/services/WebviewService.ts` | 2 | 功能性外联标识 | 待决策（外联面审计） |
| `src/main/services/__tests__/BackupManager.test.ts` | 15 | 测试夹具 | 随源码批次 |
| `src/main/services/__tests__/LocalTransferService.test.ts` | 2 | 测试夹具 | 随源码批次 |
| `src/main/services/__tests__/OpenClawService.test.ts` | 2 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/README.md` | 1 | 文档/注释 | 随源码批次 |
| `src/main/services/agents/database/DatabaseManager.ts` | 4 | 待决策残留 | 待决策 |
| `src/main/services/agents/drizzle.config.ts` | 6 | 待决策残留 | 待决策 |
| `src/main/services/agents/services/EurekaAgentService.ts` | 3 | 待决策残留 | 待决策 |
| `src/main/services/agents/services/__tests__/EurekaAgentService.delegationBackfill.test.ts` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/services/__tests__/EurekaAgentService.f19r4.test.ts` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/services/__tests__/EurekaAgentService.f20b4m.test.ts` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/services/__tests__/EurekaAgentService.subagentTreeRecursion.test.ts` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/services/__tests__/SessionMessageService.persist.test.ts` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/services/__tests__/SessionService.e19.test.ts` | 4 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/services/__tests__/SessionService.e62.test.ts` | 4 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/services/__tests__/SessionService.test.ts` | 4 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/services/__tests__/fixtures/bisimulation/derive_fixtures.mjs` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/services/__tests__/fixtures/identity/derive_fixtures.mjs` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/services/channels/ChannelMessageHandler.ts` | 4 | 待决策残留 | 待决策 |
| `src/main/services/agents/services/channels/__tests__/subagentState.main.test.ts` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/services/channels/adapters/discord/DiscordAdapter.ts` | 4 | 功能性外联标识 | 待决策（外联面审计） |
| `src/main/services/agents/services/cherryclaw/__tests__/prompt.test.ts` | 4 | 测试夹具 | 随源码批次 |
| `src/main/services/agents/services/cherryclaw/prompt.ts` | 4 | 待决策残留 | 待决策 |
| `src/main/services/idepanel/__tests__/hostLifecycle.test.ts` | 9 | 测试夹具 | 随源码批次 |
| `src/main/services/idepanel/__tests__/watcherClientG5.test.ts` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/idepanel/__tests__/watcherHealthVisibility.test.ts` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/idepanel/__tests__/watcherHostClient.test.ts` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/idepanel/__tests__/watcherHostP1c.test.ts` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/lanTransfer/__tests__/LanTransferClientService.test.ts` | 1 | 测试夹具 | 随源码批次 |
| `src/main/services/lanTransfer/__tests__/handlers/connection.test.ts` | 2 | 测试夹具 | 随源码批次 |
| `src/main/services/mcp/oauth/provider.ts` | 3 | 功能性外联标识 | 待决策（外联面审计） |
| `src/main/services/ocr/builtin/PpocrService.ts` | 1 | 功能性外联标识 | 待决策（外联面审计） |
| `src/main/services/proxy/bootstrap.ts` | 1 | 待决策残留 | 待决策 |
| `src/main/services/urlschema/handle-navigate.ts` | 4 | 待决策残留 | 待决策 |
| `src/main/services/urlschema/handle-providers.ts` | 1 | 待决策残留 | 待决策 |
| `src/main/services/urlschema/mcp-install.ts` | 1 | 待决策残留 | 待决策 |
| `src/main/services/utils/openClawParsers.ts` | 1 | 待决策残留 | 待决策 |
| `src/main/utils/__tests__/bundledBinaries.test.ts` | 3 | 测试夹具 | 随源码批次 |
| `src/main/utils/__tests__/file.test.ts` | 4 | 测试夹具 | 随源码批次 |
| `src/main/utils/__tests__/rtk.test.ts` | 3 | 测试夹具 | 随源码批次 |
| `src/main/utils/__tests__/shell-env.test.ts` | 3 | 测试夹具 | 随源码批次 |
| `src/main/utils/file.ts` | 1 | 待决策残留 | 待决策 |
| `src/main/utils/index.ts` | 1 | 待决策残留 | 待决策 |
| `src/main/utils/init.ts` | 4 | 待决策残留 | 待决策 |
| `src/main/utils/rtk.ts` | 1 | 待决策残留 | 待决策 |
| `src/main/utils/shell-env.ts` | 3 | 待决策残留 | 待决策 |
| `src/main/utils/systemInfo.ts` | 1 | 功能性外联标识 | 待决策（外联面审计） |

## the three intentional residues (gating check)

| # | file:line | pattern | snippet | disposition |
|---|---|---|---|---|
| 1 | `electron-builder.yml:165` | `domain` | `url: https://releases.cherry-ai.com` | B4/D7 更新源批次（publish.url），有意保留 |
| 2 | `packages/shared/config/constant.ts:473` | `name` | `export const HOME_CHERRY_DIR = '.cherrystudio'` | 功能性数据目录常量，改名需消费面审计 + 数据迁移，刻意留 |
| 3 | `src/main/index.ts:261` | `name` | `// Extract bundled rtk binary to ~/.cherrystudio/bin/ on first run` | 与 HOME_CHERRY_DIR 现状一致的注释，刻意留 |

## category legend

- **B4（D7 更新源）**: publish/update source URLs; B4 owns replacement.
- **功能性外联标识**: UA / telemetry channel / service discovery / MCP client identity / HTTP headers; renaming changes external protocol behavior and needs an external-surface audit.
- **待决策残留**: user-visible strings, autostart/backup/drizzle identity, temp-dir names, docs/comments; needs per-family decision (rename vs keep).
- **测试夹具**: test fixtures/expectations; to be updated with their source batch.

See `evidence/identity_diff.patch` for the D3 source change set and `README.md` for the observed follow-ups.
