---
timestamp: "2026-12-04 00:00:00"
issue_id: "模块8-20261204-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/config/providers.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/useProvider.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/useStore.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/store/migrate.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/store/index.ts"
affected_modules: ["模块8", "模块0"]
---

# 默认 Provider 收敛：CherryIN 默认关闭、未配置时不出现 CherryAI/Qwen 入口

## 第一章：问题分析

### 问题现象

eureka 启动后，Providers 列表默认把 **CherryIN 置为 ON**；模型选择中出现 **Qwen（CherryAI）**，并带“免费/Free”语义（`isFreeModel` 对 `provider === 'cherryai'` 恒真）。但实际仍需要 CherryIN Key（OAuth 或手填 API Key）才能正常调用，默认呈现构成误导。

### 影响范围

- `selectEnabledProviders` / `selectAllProvidersWithCherryAI` / `getStoreProviders` 无条件拼入 `CHERRYAI_PROVIDER` → 未配置时也显示 CherryAI/Qwen。
- `SYSTEM_PROVIDERS_CONFIG.cherryin.enabled = true` → 首次安装/新档案 CherryIN 默认开启。
- 已持久化 store 的旧实例同样会被默认开启，需要迁移纠正。

### 根因分析

1. `cherryin` 系统 Provider 默认 `enabled: true`。
2. `CHERRYAI_PROVIDER`（含 `qwenModel`）在渲染层被无条件注入 Provider 列表，无论 CherryIN 是否已配置。
3. `isFreeModel` 对 `cherryai` 恒返回 true，使该伪 Provider 的 Qwen 始终带免费标记。

## 第二章：修复方案

- `cherryin` 系统配置默认改为 `enabled: false`（用户显式开启/配置后仍可用）。
- 新增 `isCherryInConfigured` 判定（`enabled === true` 且 `apiKey` 非空，覆盖 OAuth 登录会写入 apiKey 的既有行为）。
- 渲染层仅在 CherryIN 已配置时注入 `CHERRYAI_PROVIDER`，未配置时 CherryAI/Qwen 不进入模型列表。
- 新增 persist 迁移 `213`：仅当 CherryIN 未配置（apiKey 为空）时关闭其 enabled，已配置用户不受影响。

### 替代方案

- 直接删除 `CHERRYAI_PROVIDER` / qwenModel：会破坏 CherryIN 已配置用户的免费入口与错误诊断回退模型，否决。
- 仅在 UI 隐藏免费标记：仍保留未配置可选项，不满足“除非配置了”，否决。

### 风险评估

- 未配置用户首启将没有任何 enabled Provider，属预期（需先配置 Provider）。
- 已配置用户（apiKey 非空）不受迁移影响。

## 第三章：实现步骤

- [ ] `config/providers.ts`：`cherryin.enabled` 置 false；导出 `isCherryInConfigured`。
- [ ] `hooks/useProvider.ts`：按配置门控 `CHERRYAI_PROVIDER`。
- [ ] `hooks/useStore.ts`：`getStoreProviders` 同步门控。
- [ ] `store/migrate.ts` + `store/index.ts`：新增迁移 `213`，persist 版本升到 213。
- [ ] 运行 renderer typecheck / 相关测试。

## 第四章：预期效果

### 验证方式

- 全新/未配置档案：CherryIN 默认 OFF；模型选择不出现 Qwen/CherryAI。
- 配置 CherryIN（OAuth 或 API Key）后：CherryAI/Qwen 恢复可见可用。
- 旧档案未配置：迁移后 CherryIN 自动 OFF。

### 回滚方案

恢复上述四处改动并回退 persist 版本至 212。

## 第五章：最终结果

### 实际修改

- `config/providers.ts`：`cherryin.enabled: false`；新增并导出 `isCherryInConfigured`。
- `hooks/useProvider.ts`：`selectEnabledProviders` / `selectAllProvidersWithCherryAI` 仅在已配置时拼入 `CHERRYAI_PROVIDER`。
- `hooks/useStore.ts`：`getStoreProviders` 同门控。
- `store/migrate.ts`：新增 `213`（未配置 CherryIN 关闭）；`store/index.ts`：persist 版本 212→213。

### 验证结论

- `tsgo --noEmit -p tsconfig.web.json --composite false`：本次改动的 5 个文件无告警；输出的 4 条错误均位于未改动的既有文件（`idepanel/traceAggregator.ts` 与 3 个既有测试）。
- 未完成：真实 UI 重启活测（未配置态 CherryIN OFF、无 Qwen；配置后恢复）。

### 经验教训

- CherryAI/Qwen 是“伪 Provider”，由渲染层无条件注入；仅在 `useProvider`/`useStore` 两处门控即可覆盖选择器与 Provider 解析两条路径。
- 存量用户需 persist 迁移纠正，否则 `SYSTEM_PROVIDERS_CONFIG` 默认值只对新档案生效。

