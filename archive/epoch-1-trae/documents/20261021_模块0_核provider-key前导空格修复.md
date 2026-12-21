---
timestamp: "2026-10-21 22:05:00"
issue_id: "模块0-20261021-19"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/__tests__/OpenCodeKernelManager.siConfig.test.ts"
affected_modules: ["模块0"]
---

# Cherry provider apiKey 前导空格导致核 401（2026-10-21）

## 一、问题分析

### 1.1 现象

- 真实 eureka 会话调用 `Cherry-deepseek/deepseek-flash` 返回
  `APIError 401 Authentication Fails, Your api key: ****3a4d is invalid`。
- 同一 key 直接请求 `https://api.deepseek.com/models` 与 `/v1/chat/completions` 均 200。
- 核 `/config` 中 `Cherry-deepseek.options.apiKey` 长度为 **36**，`repr` 首字符为空格；
  文件 `deepseekapi.md` key 长度 **35**、无空格。

### 1.2 根因

`OpenCodeKernelManager.buildKernelProviderConfig(provider)` 直接使用
`provider.apiKey` 写入核配置；Cherry provider 记录的值带前导空格。
`isSyncableProvider` 只对 trim 后的值做「非空/非 URL」校验，**未把 trim 结果回写**。
于是核收到带空格的 Authorization key，DeepSeek 判 invalid；直接请求用无空格 key 正常。

### 1.3 影响

- eureka 真实模型调用全部 401；f27 通道 B / F34-E 真实链被阻断。
- 不是 key 失效、不是网络/端点问题、不是 DeepSeek 侧故障。

## 二、修复方案

- 在 `buildKernelProviderConfig` 内对 `provider.apiKey` 与 `provider.apiHost` 做
  `trim()` 归一后再写核配置；key 为空时保持原值由上游 `isSyncableProvider` 拒绝。
- `EurekaAgentService.syncKernelProvider` 的幂等比较使用同一归一值（当前
  `provider.apiKey` 直接比较；改为 trim 后比较/写入，避免「file 已 trim、Cherry 存
  空格」反复判定不同步）。
- 不改 public 契约；不改 provider 注册表 schema。

## 三、实现步骤

- [x] 写本变更档（rules-6 先写后改）
- [x] `OpenCodeKernelManager.buildKernelProviderConfig` key/host trim
- [x] `EurekaAgentService.syncKernelProvider` 使用归一 key 比较
- [x] 单测：带前导/尾随空格 provider → 核配置 key 无空格（9 passed）
- [x] `pnpm exec vitest ...` + `typecheck:node`（9 passed；RC 0）
- [x] 手工 trim + 核 reload 复核（kernel config len 35；真实 eureka 返回 `EUREKA-4096`）
- [x] 回填结果与证据（`test_reports/f34/f34e/live/REPORT.md` §四）

## 四、预期效果与回滚

- 预期：核 provider 收到无空格 key；真实 eureka 返回 `EUREKA-4096`；f27 通道 B 可继续。
- 回滚：仅恢复两个函数的归一逻辑；不涉及数据迁移。
- 风险：低；trim 是输入卫生，不改变合法 key 语义。
