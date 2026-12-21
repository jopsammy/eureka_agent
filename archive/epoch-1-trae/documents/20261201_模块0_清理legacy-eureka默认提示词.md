---
timestamp: "2026-12-01 00:00:00"
issue_id: "模块0-20261201-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts"
  - "C:/Users/jopsa/.config/opencode/opencode.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/AgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/useEurekaEngage.ts"
affected_modules: ["模块0"]
---

# 清理 legacy eureka 默认提示词（EUREKA-4096 残留）

## 第一章：问题分析

### 问题现象

问题8 主修复已处理 prokaryon 活路径（`eureka_system.md` 已删、`prompt_assembly` 对 eureka 不再注入
默认人设）。但同一套「Eureka 默认人设 / 身份 EUREKA-4096 / 治理上交协议 / checkpoint webfetch 引导」
在 **legacy opencode 核路径**仍有拷贝：

1. `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` `config.agent.eureka.prompt`
   （约 :452-511）——大段含 `EUREKA-4096`、治理上交协议、checkpoint webfetch 引导。
2. `~/.config/opencode/opencode.json` `agent.eureka.prompt`——上面大段的持久化副本。
3. `AgentService.ts`（约 :432-433）与 `useEurekaEngage.ts`（约 :96）的 eureka `instructions`
   `You are Eureka, an assistant governed by the Eukaryon governance layer.`
4. `out-*/main/index.js` 编译残留含 `EUREKA-4096` 字符串（旧构建产物，下次 build 自动覆盖）。

### 影响范围

- 仅 legacy 核路径（prokaryon 后端经 `resolveKernelBackend()==='prokaryon'` 短路 `ensureReady`，
  不读取这些 prompt/instructions）。
- 人类要求「很多地方都清掉」：清理后 legacy 路径不再注入该大段人设；prokaryon 本就无行为变化。

### 根因分析

历史遗留：legacy 路径以 `config.agent.eureka.prompt`（OpenCodeKernelManager 每次 ensureReady 覆写）
作为 eureka 人设唯一真相源，并被持久化到 `opencode.json`；`instructions` 为产品侧显示文本。

## 第二章：修复方案

### 方案描述

- `OpenCodeKernelManager.ts`：删除 `eureka` agent 的整段 `prompt:` 字段；保留 `description` / `mode` /
  `permission` 保留逻辑（`...(existingAgents.eureka?.permission ? { permission: ... } : {})`）。
  不动 `:351 resolveKernelBackend()==='prokaryon'` 的 `skipForProkaryonBackend` gate。
- `opencode.json`：仅删 `agent.eureka.prompt` 键，保留 `provider` / `apiKey` / `model` 等一切其它内容；
  写前先 `json.load` 校验可解析；不打印任何 key。
- `AgentService.ts` / `useEurekaEngage.ts`：`instructions` 置中性 `Eureka Agent`（仅产品显示，不进 model）。
- `out-*`：仅报告清单，不强行删除（避免误删他实例运行目录；当前 dev-122 = `out-offset-122` 保留）。

### 替代方案

- 保留 `prompt` 但缩为中性命名字符串：会保留「同一套人设还有一处在写」的认知负担，且 async 会再扩散；
  不如彻底删。否决。
- 删整个 `eureka` agent 键：会丢 `permission` 保留逻辑与 description/mode，legacy agent 解析可能回退默认
  编码 agent；超出本批最小清理面。否决。

### 风险评估

- prokaryon 活路径零影响（不读该 prompt）。
- legacy 路径：eureka agent 不再有人设 prompt；`permission` 保留逻辑不变，行为仅少一段文本注入。
- `opencode.json` 删键可能破坏 JSON：以 `json.load` 预校验 + `json.dump` 回写保证合法。

## 第三章：实现步骤

- [x] `OpenCodeKernelManager.ts`：删除 eureka `prompt:` 字段（整段含 EUREKA-4096），保留 description/mode/permission 保留逻辑；同步注释。
- [x] `~/.config/opencode/opencode.json`：python 读→删 `agent.eureka.prompt`→写回，JSON 合法校验。
- [x] `AgentService.ts`：`instructions` → `Eureka Agent`。
- [x] `useEurekaEngage.ts`：`instructions` → `Eureka Agent`。
- [x] 验证：OpenCodeKernelManager / AgentService / useEurekaEngage 相关单测或 typecheck；opencode.json `json.load`。
- [x] 报告 `out-*` 残留清单（不删）。

## 第四章：预期效果

### 验证方式

- `src` 全量 `grep EUREKA-4096 / You are Eureka` → 仅剩历史文档/测试负断言，`src` 无残留注入。
- `opencode.json` `python -c "json.load(...)"` 通过，`agent.eureka` 不再含 `prompt`。
- 相关仓单测（若存在）与 typecheck 通过（排除既有 `traceAggregator.ts` 等他支线错误）。

### 回滚方案

- 恢复 `OpenCodeKernelManager.ts` 的 `prompt:` 字段（原文见本变更档 / git 前态）。
- `opencode.json` 的 `agent.eureka.prompt` 若需恢复，可从核下次 ensureReady 或备份重建；
  `permission` / `provider` 等未触碰。

## 结果

已完成：

- `OpenCodeKernelManager.ts`：eureka agent 删除整段 `prompt:`（含 EUREKA-4096 / 治理上交协议 /
  checkpoint webfetch 引导）；保留 `description` / `mode: 'all'` / permission 保留逻辑；prokaryon gate 未动。
- `opencode.json`：`agent.eureka.prompt` 键已删除，`json.load`（写前 + 写后二次）通过；
  `agent.eureka` 现为 `description` / `mode` / `permission`，`provider`（1 项）/ `model` / 顶层键全保留；
  未打印任何 key。改动前原件已备份至**进程外临时目录**（`%TEMP%\opencode_json_pre_cleanup_20261201.json.bak`，
  含 key，**不在仓库、不可提交**），未落入 `.trae/documents/` 可提交区。
- `AgentService.ts` / `useEurekaEngage.ts`：eureka `instructions` → 中性 `Eureka Agent`。
- `OpenCodeKernelManager.ts`：删除 eureka `prompt:` 后，连带删除仅供该 prompt 使用的
  `resolveBridgeCheckpointPort()` 及其独占 import（`resolveBridgeActualPort` / `resolveServicePort`），
  避免 ESLint `no-unused-vars`；`resolveManagedKernelPort` 等其余逻辑与 prokaryon gate 未动。

### 验证结果

- 单测（vitest `--project main`）：OpenCodeKernelManager 6 文件 **40 tests passed**；
  AgentService（`AgentService.test.ts` + `AgentService.w9model.test.ts`）**10 tests passed**。
- typecheck：`tsgo -p tsconfig.node.json` 仅 1 条**既有他支线**错误（`traceAggregator.ts:308`，非本批）；
  本批三文件 **0 error**。`tsgo -p tsconfig.web.json` 共 4 条**既有他支线**错误（traceAggregator + f702 测试），
  `useEurekaEngage.ts` **0 error**。
- `src` 全量 `grep EUREKA-4096 / You are Eureka`：仅剩本批**注释**引用，无活跃注入字符串。
- `opencode.json`：`json.load` 通过。

### `out-*` 编译残留清单（仅报告，未删除）

- 命中：**43 / 43** 个 `out*` 目录的 `main/index.js` 均含 `EUREKA-4096` 旧构建字符串
  （`out` + 42 个 `out-offset-*`，含**当前实例在用** `out-offset-122`）。
- 处置：下次 build 自动覆盖；**本批未删除任何 out 目录**（避免误删他实例）。删除需在确认无实例使用后
  由人类/后续批次执行。

未闭合项：`out-*` 残留删除（需确认无实例占用后执行，本批仅报告）。
