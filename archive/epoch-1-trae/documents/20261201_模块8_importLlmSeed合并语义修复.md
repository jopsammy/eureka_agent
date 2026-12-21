---
timestamp: "2026-12-01 00:00:00"
issue_id: "模块8-20261201-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/store/llm.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/store/__tests__/llm.importLlmSeed.merge.test.ts"
affected_modules: ["模块8"]
---

# 问题7 残余：多开供应商配置恢复完整列表（importLlmSeed 合并语义修复）

> 人类 2026-12-01 已补授权改 `cherry-studio-v1.9/src/renderer/src/store/llm.ts` + 其测试（逐文件单次授权，不泛化）。
> s0401 闸门：目标 = cherry 业务代码 + `.trae/documents/` 工程交接锚点；判定 = ALLOWED（非核心资产、非 public/.trae/rules/AGENTS、非跨模块破坏性动作；人类已显式授权）。

## 第一章：问题分析

### 问题现象

多开新实例首启后，GUI 的「供应商配置」从默认系统目录（`SYSTEM_PROVIDERS_CONFIG`，约 61 条）被覆盖成 seed 携带的少量 provider（当前全局通常只有 `deepseek` 1 条带 key）。用户感知为「供应商配置没传进来 / 只剩一个 / 列表丢了」。

### 影响范围

- 多开路径（`start_dev.py` 已修为遍历所有 `Cherry-*` 实例后，每个新实例首启导入 seed）。
- UI spawn 路径（弹层「携带配置」）同样经同一导入链，语义一并受本次修复影响。
- 不涉及主进程、核、桥、`public/`、其它 cherry 文件。

### 根因分析

seed 导入链：主进程写 `eureka_config_seed.json` → `init.ts#initConfigSeedImport` → `ConfigSeedService.applySeedToStore` → `store/llm.ts#importLlmSeed`。

`importLlmSeed` 原实现为：

```ts
importLlmSeed: (state, action) => {
  Object.assign(state, action.payload)
}
```

`Object.assign` 对 `providers` 数组是**整体替换**——seed 里只有少量 provider 时，默认系统目录被直接丢弃。定位：`cherry-studio-v1.9/src/renderer/src/store/llm.ts:278-294`。

## 第二章：修复方案

### 方案描述

把 `importLlmSeed` 的 `providers` 处理由「整体替换」改为「**按 provider id 合并**」：

- 以当前 store 里已有的 `state.providers`（默认系统目录）为**基础**；
- 遍历 seed payload 的 `providers`：同 id → **覆盖**（保留 seed 的 key/配置），未出现 → **追加**；
- 其余 llm 字段（`defaultModel` / `quickModel` / `translateModel` / `topicNamingModel` / `quickAssistantId` / `settings`）保持原「seed 提供才覆盖」语义；因 provider 已被合并进列表，`defaultModel` 指向的 provider 不会丢失。

### 替代方案（否决）

- **改 `start_dev.py` 让 seed 携带完整目录**：越界（禁写 start_dev），且治标——UI spawn 路径仍会整体替换；不采用。
- **在 `ConfigSeedService.applySeedToStore` 里合并**：越界（其它 cherry 文件），且与 `importLlmSeed` 单一语义点重复；不采用。
- **保持整体替换、只补默认目录到 seed 构造端**：多路径各写一份，易漂移；且仍丢用户已有的非系统 provider；不采用。

### 风险评估

- 首次无默认目录（空 `state.providers`）场景：合并后 = seed providers，行为不变（仍能建立 providers）。
- seed `providers` 缺失/空：`Array.isArray` 守卫下跳过，不崩、不丢现状。
- 与既有 `ConfigSeedService.applySeedToStore` 单元测试的「整体替换」预期冲突（见第四章一致性说明）——两路径现统一为「合并」，属预期内的语义收敛。

## 第三章：实现步骤

- [x] 步骤1：改写 `llm.ts#importLlmSeed`（约 :293）：`Object.assign` → 按 id 合并 `providers` + 其它字段逐个覆盖。
- [x] 步骤2：新增单测 `store/__tests__/llm.importLlmSeed.merge.test.ts`：
  - 主用例：N 条默认 + seed 同 id 覆盖 + 新 id 追加 → N+1 且默认保留、目标被覆盖（红先证 RED → GREEN）。
  - 空 store 场景：`providers=[]` + seed 1 条 → 1 条。
  - seed `providers` 缺失/空 → 不崩、providers 不变。
  - 其它 llm 字段按原语义覆盖。
- [x] 步骤3：跑 `renderer`（jsdom）纯逻辑测试 + `tsgo` web typecheck（关闭既有他支线错误不计本批）。

## 第四章：预期效果

### 验证方式

- 单测：`vitest run --project renderer`（目标文件）；红先证：改前 RED（providers 被替换为少量），改后 GREEN（默认保留 + seed 覆盖/追加）。
- typecheck：`tsgo --noEmit -p tsconfig.web.json`（仅看本文件相关错误；traceAggregator 等他支线错误不计本批）。

### 与 UI spawn 路径一致性说明

- 两条路径（多开 seed / UI spawn seed）均经 `ConfigSeedService.applySeedToStore → importLlmSeed`，本次修复使二者统一为「按 id 合并」，**两路径一致**。
- 既有 `ConfigSeedService.f21r4b.test.ts` 的 `expect(providers).toEqual(PARENT_LLM.providers)`（整体替换断言）编码的是旧语义，本次改动后该断言将失败；该测试文件不在本批补授权写面（其它 cherry），须由获授权后续工作包按合并语义更新（改为断言「默认目录 + seed 覆盖」）。**保持两路径一致不因测试陈旧而回退。**

### 回滚方案

- `git` 无基线时：还原 `llm.ts#importLlmSeed` 为 `Object.assign(state, action.payload)` 即回退；单测文件可独立删除。

## 修复结果

### 实际修改

- `cherry-studio-v1.9/src/renderer/src/store/llm.ts`：`importLlmSeed` providers 改为按 id 合并（基础 = 当前 `state.providers`，seed 同 id 覆盖 / 新 id 追加）；其它 6 个 llm 字段保持「seed 提供才覆盖」。
- `cherry-studio-v1.9/src/renderer/src/store/__tests__/llm.importLlmSeed.merge.test.ts`（新）：4 用例。

### 验证结论

- 红先证：改前跑新测试 = **RED**（主用例 `received ['deepseek','my-custom']` vs `expected ['openai','deepseek','anthropic','my-custom']`；缺 providers 用例 `TypeError: Cannot read properties of undefined (reading 'map')`）。
- 改后跑新测试 = **GREEN**：`Test Files 1 passed`，`Tests 4 passed`（含默认保留 + 同 id 覆盖 + 新 id 追加 / 空目录建立 / 缺 providers 不崩 / 其它字段覆盖）。
- typecheck（`tsgo --noEmit -p tsconfig.web.json`）：本文件与新增测试 **0 error**；全项目剩 4 条均为既有他支线错误（`traceAggregator.ts:308` + 3 个 f702 测试），不计本批。

### 两路径一致性（重要·残余）

- 修后两条导入路径（多开 seed / UI spawn）都经 `ConfigSeedService.applySeedToStore → importLlmSeed`，**统一为按 id 合并，两路径一致**。
- **已知残余（超出本批写面，需获授权后续处理）**：`src/renderer/src/services/__tests__/ConfigSeedService.f21r4b.test.ts` 的 `:120` 与 `:163` 断言 `expect(llm.providers).toEqual(PARENT_LLM.providers)`（整体替换旧语义），修后**必红**（实测 5 passed / 2 failed）。该测试文件不属本批补授权写面（其它 cherry）。
  - 建议改法（由获授权工作包执行）：将两处断言改为「默认目录被保留 + seed provider 被覆盖」，例如断言 `store.getState().llm.providers.find(p => p.id === 'openrouter')?.apiKey === 'sk-parent-abc'` 且 `providers.length >= llmInitial.providers.length`，而非 `toEqual([openrouter])`。
  - **未回退合并语义**：陈旧断言编码旧缺陷行为，不应压制修复。

