# D9 收口 · 分类残余清单（unwhitelisted 244 项逐项归因）

> 来源：`closing_scan.json`（`scan_brand.py --surface b5`，2026-10-19）。总命中 244。
> 分类 = 处置去向；`清理项闭合` 项不在本清单（见 closeout_summary）。

| 类别 | 数量 | 说明 |
|---|---|---|
| code-comment（代码注释） | 21 | 内部注释/文档（非用户可见）——建议后续批分类处理 |
| test-fixture（测试期望/夹具） | 12 | 测试断言或夹具引用功能性品牌串（与功能代码一致，改动需与功能同步）——保持现状 |
| backup-filename-compat（功能面 · 备份文件命名） | 13 | 备份 zip 文件名前缀 `cherry-studio.*` 与 localStorage key——数据兼容（改名将导致旧备份不可识别/状态丢失） |
| resource-path（资源面 · 打包资源路径） | 1 | App 打包资源 `resources/cherry-studio/`（隐私政策/许可页等）路径引用——资源面待决策 |
| provider-config（功能面 · provider 配置） | 10 | 第三方 provider 端点/邀请链接/名称（ppio/alayanew CherryIN 等）——功能外联标识族（U12），不得擅自改造 |
| upstream-header-comment（上游代码维护注释（批量头）） | 152 | 上游 v2 重构期维护注释（Contribution Hold / v2 Refactor PR，指向上游仓库 issue/PR）——非用户可见、非表现面；建议后续批统一清理或白名单化（需人审 U7） |
| db-name-compat（功能面 · 本地数据库名） | 1 | Dexie 库名 'CherryStudio'——数据兼容（改名需迁移） |
| i18n-functional-path（i18n · 功能路径引用） | 12 | OVMS 安装路径 `%USERPROFILE%\.cherrystudio\ovms` 属功能目录（HOME_CHERRY_DIR，U12 刻意保留）——改文案须先改功能目录；待决策 |
| storage-path-compat（功能面 · 存储路径/键） | 5 | sync 路径默认值（/cherry-studio）与 persist key——数据兼容 |
| http-header-identifier（功能面 · HTTP 标识头） | 4 | 第三方服务 HTTP 头（X-Title/HTTP-Referer，mcprouter/websearch）——外联标识（U12 族） |
| model-prompt（功能面 · 模型提示词） | 5 | 错误诊断 LLM 提示词中的产品自称——模型面文案（用户不可见） |
| path-detector（功能面 · 路径探测） | 1 | 知识库文件 URL 的本地数据目录探测条件（includes('CherryStudio')）——功能行为 |
| trace-identifier（功能面 · 遥测标识） | 2 | OpenTelemetry tracer 名——遥测标识（U12 族） |
| export-default-path（功能面 · 导出默认路径） | 1 | 思源笔记导出默认根路径 '/CherryStudio'——功能默认值（占位文案已同步为 /EurekaAgent，默认值待决策） |
| oauth-functional（功能面 · OAuth） | 4 | OAuth 回调 scheme / 登录端点（cherrystudio://、302.ai、ppio）——功能标识，涉及外部注册同步（B1 观察项） |

## code-comment · 代码注释（21）

- 处置：内部注释/文档（非用户可见）——建议后续批分类处理

- `src/renderer/src/aiCore/AI_CORE_DESIGN.md` — L1, L5, L194
- `src/renderer/src/aiCore/chunk/AiSdkToChunkAdapter.ts` — L2, L3, L31, L32, L107, L175
- `src/renderer/src/aiCore/prepareParams/messageConverter.ts` — L3
- `src/renderer/src/aiCore/provider/extensions/index.ts` — L2
- `src/renderer/src/aiCore/utils/options.ts` — L240, L240
- `src/renderer/src/aiCore/utils/reasoning.ts` — L403, L403
- `src/renderer/src/components/Eureka/MadokaRuntime.tsx` — L8
- `src/renderer/src/pages/code/index.ts` — L240, L242
- `src/renderer/src/pages/paintings/NewApiPage.tsx` — L305
- `src/renderer/src/services/import/importers/ChatGPTImporter.ts` — L172, L235

## test-fixture · 测试期望/夹具（12）

- 处置：测试断言或夹具引用功能性品牌串（与功能代码一致，改动需与功能同步）——保持现状

- `src/renderer/src/aiCore/provider/__tests__/providerConfig.test.ts` — L1022, L1021
- `src/renderer/src/aiCore/services/__tests__/listModels.test.ts` — L60, L652
- `src/renderer/src/aiCore/utils/__tests__/options.test.ts` — L962, L1004, L1184
- `src/renderer/src/aiCore/utils/__tests__/reasoning.test.ts` — L588, L588
- `src/renderer/src/services/__tests__/ErrorDiagnosisService.test.ts` — L12
- `src/renderer/src/utils/__tests__/markdownConverter.test.ts` — L402, L405

## backup-filename-compat · 功能面 · 备份文件命名（13）

- 处置：备份 zip 文件名前缀 `cherry-studio.*` 与 localStorage key——数据兼容（改名将导致旧备份不可识别/状态丢失）

- `src/renderer/src/components/LocalBackupModals.tsx` — L67
- `src/renderer/src/components/S3Modals.tsx` — L38
- `src/renderer/src/components/WebdavModals.tsx` — L44
- `src/renderer/src/services/BackupService.ts` — L66, L220, L401, L909, L909, L916, L916, L1017
- `src/renderer/src/services/NutstoreService.ts` — L81, L139

## resource-path · 资源面 · 打包资源路径（1）

- 处置：App 打包资源 `resources/cherry-studio/`（隐私政策/许可页等）路径引用——资源面待决策

- `src/renderer/src/components/Popups/PrivacyPopup.tsx` — L91

## provider-config · 功能面 · provider 配置（10）

- 处置：第三方 provider 端点/邀请链接/名称（ppio/alayanew CherryIN 等）——功能外联标识族（U12），不得擅自改造

- `src/renderer/src/config/providers.ts` — L908, L910, L911, L912, L1156, L1157, L1158, L1159, L75, L911

## upstream-header-comment · 上游代码维护注释（批量头）（152）

- 处置：上游 v2 重构期维护注释（Contribution Hold / v2 Refactor PR，指向上游仓库 issue/PR）——非用户可见、非表现面；建议后续批统一清理或白名单化（需人审 U7）

- `src/renderer/src/databases/index.ts` — L13, L14, L13, L14
- `src/renderer/src/databases/upgrades.ts` — L13, L14, L13, L14
- `src/renderer/src/hooks/useSettings.ts` — L13, L14, L13, L14
- `src/renderer/src/hooks/useShortcuts.ts` — L13, L14, L13, L14
- `src/renderer/src/hooks/useStore.ts` — L13, L14, L13, L14
- `src/renderer/src/services/db/AgentMessageDataSource.ts` — L13, L14, L13, L14
- `src/renderer/src/services/db/DbService.ts` — L13, L14, L13, L14
- `src/renderer/src/services/db/DexieMessageDataSource.ts` — L13, L14, L13, L14
- `src/renderer/src/services/db/index.ts` — L13, L14, L13, L14
- `src/renderer/src/store/assistants.ts` — L13, L14, L13, L14
- `src/renderer/src/store/backup.ts` — L13, L14, L13, L14
- `src/renderer/src/store/codeTools.ts` — L13, L14, L13, L14
- `src/renderer/src/store/copilot.ts` — L13, L14, L13, L14
- `src/renderer/src/store/index.ts` — L13, L14, L13, L14
- `src/renderer/src/store/inputTools.ts` — L13, L14, L13, L14
- `src/renderer/src/store/knowledge.ts` — L13, L14, L13, L14
- `src/renderer/src/store/llm.ts` — L13, L14, L13, L14
- `src/renderer/src/store/mcp.ts` — L13, L14, L13, L14
- `src/renderer/src/store/memory.ts` — L13, L14, L13, L14
- `src/renderer/src/store/messageBlock.ts` — L13, L14, L13, L14
- `src/renderer/src/store/migrate.ts` — L13, L14, L13, L14
- `src/renderer/src/store/minapps.ts` — L13, L14, L13, L14
- `src/renderer/src/store/newMessage.ts` — L13, L14, L13, L14
- `src/renderer/src/store/note.ts` — L13, L14, L13, L14
- `src/renderer/src/store/nutstore.ts` — L13, L14, L13, L14
- `src/renderer/src/store/ocr.ts` — L13, L14, L13, L14
- `src/renderer/src/store/paintings.ts` — L13, L14, L13, L14
- `src/renderer/src/store/preprocess.ts` — L13, L14, L13, L14
- `src/renderer/src/store/runtime.ts` — L13, L14, L13, L14
- `src/renderer/src/store/selectionStore.ts` — L13, L14, L13, L14
- `src/renderer/src/store/settings.ts` — L13, L14, L13, L14
- `src/renderer/src/store/shortcuts.ts` — L13, L14, L13, L14
- `src/renderer/src/store/tabs.ts` — L13, L14, L13, L14
- `src/renderer/src/store/toolPermissions.ts` — L13, L14, L13, L14
- `src/renderer/src/store/translate.ts` — L13, L14, L13, L14
- `src/renderer/src/store/websearch.ts` — L13, L14, L13, L14
- `src/renderer/src/store/thunk/knowledgeThunk.ts` — L13, L14, L13, L14
- `src/renderer/src/store/thunk/messageThunk.ts` — L13, L14, L13, L14

## db-name-compat · 功能面 · 本地数据库名（1）

- 处置：Dexie 库名 'CherryStudio'——数据兼容（改名需迁移）

- `src/renderer/src/databases/index.ts` — L46

## i18n-functional-path · i18n · 功能路径引用（12）

- 处置：OVMS 安装路径 `%USERPROFILE%\.cherrystudio\ovms` 属功能目录（HOME_CHERRY_DIR，U12 刻意保留）——改文案须先改功能目录；待决策

- `src/renderer/src/i18n/locales/en-us.json` — L3200
- `src/renderer/src/i18n/locales/zh-cn.json` — L3200
- `src/renderer/src/i18n/locales/zh-tw.json` — L3190
- `src/renderer/src/i18n/translate/de-de.json` — L3167
- `src/renderer/src/i18n/translate/el-gr.json` — L3167
- `src/renderer/src/i18n/translate/es-es.json` — L3167
- `src/renderer/src/i18n/translate/fr-fr.json` — L3167
- `src/renderer/src/i18n/translate/ja-jp.json` — L3167
- `src/renderer/src/i18n/translate/pt-pt.json` — L3167
- `src/renderer/src/i18n/translate/ro-ro.json` — L3167
- `src/renderer/src/i18n/translate/ru-ru.json` — L3167
- `src/renderer/src/i18n/translate/vi-vn.json` — L3167

## storage-path-compat · 功能面 · 存储路径/键（5）

- 处置：sync 路径默认值（/cherry-studio）与 persist key——数据兼容

- `src/renderer/src/pages/settings/DataSettings/NutstoreSettings.tsx` — L82, L83
- `src/renderer/src/store/index.ts` — L91
- `src/renderer/src/store/nutstore.ts` — L36
- `src/renderer/src/store/settings.ts` — L338

## http-header-identifier · 功能面 · HTTP 标识头（4）

- 处置：第三方服务 HTTP 头（X-Title/HTTP-Referer，mcprouter/websearch）——外联标识（U12 族）

- `src/renderer/src/pages/settings/MCPSettings/providers/mcprouter.ts` — L64, L63
- `src/renderer/src/providers/WebSearchProvider/BaseWebSearchProvider.ts` — L29, L28

## model-prompt · 功能面 · 模型提示词（5）

- 处置：错误诊断 LLM 提示词中的产品自称——模型面文案（用户不可见）

- `src/renderer/src/services/ErrorDiagnosisService.ts` — L102, L162, L171, L266, L321

## path-detector · 功能面 · 路径探测（1）

- 处置：知识库文件 URL 的本地数据目录探测条件（includes('CherryStudio')）——功能行为

- `src/renderer/src/services/KnowledgeService.ts` — L106

## trace-identifier · 功能面 · 遥测标识（2）

- 处置：OpenTelemetry tracer 名——遥测标识（U12 族）

- `src/renderer/src/services/SpanManagerService.ts` — L363
- `src/renderer/src/services/WebTraceService.ts` — L9

## export-default-path · 功能面 · 导出默认路径（1）

- 处置：思源笔记导出默认根路径 '/CherryStudio'——功能默认值（占位文案已同步为 /EurekaAgent，默认值待决策）

- `src/renderer/src/utils/export.ts` — L976

## oauth-functional · 功能面 · OAuth（4）

- 处置：OAuth 回调 scheme / 登录端点（cherrystudio://、302.ai、ppio）——功能标识，涉及外部注册同步（B1 观察项）

- `src/renderer/src/utils/oauth.ts` — L65, L319, L362, L155
