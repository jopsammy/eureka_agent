---
timestamp: "2026-12-04 00:00:00"
issue_id: "模块0-20261204-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/prokaryonProviderContract.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/eurekaDegradedToolAudit.ts"
  - "d:/eureka_agent/start_dev.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/prokaryonProviderContract.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/__tests__/eurekaDegradedToolAudit.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.prokaryonProviderId.test.ts"
affected_modules: ["模块0"]
---

# 去除 prokaryon 路径 provider 的 `Cherry-` 前缀

## 第一章：问题分析

- **问题现象**：用户在主 UI 看到 eureka provider 带 `Cherry-` 前缀（如 `Cherry-deepseek`）。实证：dev-268 truth DB `session.created` 事件 → `model={id:'deepseek-flash', providerID:'Cherry-deepseek'}`；本地 provider 为 `providerID:'Cherry-eureka-local'`。用户要求「模型就是模型，哪里都不应该这样子」。
- **影响范围**：prokaryon（默认新核）路径下所有 eureka 会话的 `model.providerID`，以及运行时合并进 `provider_contract.json` 的所有 provider 条目键。
- **根因分析**：
  1. `prokaryonProviderContract.ts` 的 `buildProkaryonProviderEntry` 用 `providerKey = 'Cherry-' + provider.id` 作为契约条目键，导致合并进核契约的条目名为 `Cherry-<id>`，核按此键解析 → 会话 model.providerID = `Cherry-<id>`。
  2. `EurekaAgentService.syncKernelProvider` 在 prokaryon 分支直接返回 `providerKey`（即 `Cherry-<id>`）作为 `providerID`，经 `createKernelSession` 写入核会话 → truth DB 出现 `Cherry-`。
  3. `start_dev.py` 的 `PROKARYON_DEFAULT_MODEL_REF = 'Cherry-deepseek/deepseek-v4-flash'` 进一步把 `Cherry-` 命名为默认 model ref。
- **边界**：legacy opencode 路径（`opencode.json` 读写）仍沿用 `providerKey = Cherry-<id>`，**保持不变**。

## 第二章：修复方案

- **prokaryon 原生 id**：`buildProkaryonProviderEntry` 的 `providerKey = provider.id`（原生）；`syncKernelProvider` 在 prokaryon 下返回 `provider.id`，legacy 仍返回 `providerKey`。
- **运行时清理**：`mergeProviderIntoContract` 写入后，遍历 providers 删除所有「`Cherry-<x>` 且 `<x>` 同时作为原生 key 存在」的重复条目；绝不删除无原生对应的能力。`changed` 改为对比合并+清理前后的整个 providers。
- **start_dev**：`PROKARYON_DEFAULT_MODEL_REF` 改为原生 `deepseek/deepseek-v4-flash`。
- **legacy 不变**：`opencode.json` 读写 / 幂等判断继续用 `providerKey`；`eurekaDegradedToolAudit` 同时兼容 `eureka-local:` 与 `Cherry-eureka-local:`。
- **替代方案**：仅在读取/展示层剥离 `Cherry-` 而不动写入——否决，因为 truth DB 是真相源，前缀污染需在写入侧根治。
- **风险评估**：清理逻辑需精确（只删有原生对应的 `Cherry-<x>`），否则可能误删能力。以「`key.startsWith('Cherry-')` 且 `key.slice(7)` 存在于 providers」为唯一判据，并新增清理用例与红先证覆盖。

## 第三章：实现步骤

- [x] 1) `prokaryonProviderContract.ts`：`buildProkaryonProviderEntry` `providerKey = provider.id`；`mergeProviderIntoContract` 原生写入 + 清理 `Cherry-<x>` 重复 + `changed` 对比整体；更新头注释与 doc。
- [x] 2) `EurekaAgentService.ts`：`syncKernelProvider` 引入 `isProkaryon` / `kernelProviderId`；prokaryon 分支用 `isProkaryon`；三个返回点返回 `kernelProviderId`；legacy 仍用 `providerKey`；更新注释。
- [x] 3) `eurekaDegradedToolAudit.ts`：仅更新注释（两前缀兼容，不改逻辑）。
- [x] 4) `start_dev.py`：`PROKARYON_DEFAULT_MODEL_REF` 改原生；核对 `PROKARYON_KERNEL_DEFAULT_MODEL` 与 `_build_seed_provider`；更新 :2013-2019 注释。
- [x] 5) 测试：更新 `prokaryonProviderContract.test.ts`；确认 `eurekaDegradedToolAudit.test.ts`；新增 `EurekaAgentService.prokaryonProviderId.test.ts`。
- [x] 6) 红先证：先改测试不改源码 → RED；再改源码 → GREEN。
- [x] 7) `typecheck:node`。

## 第四章：预期效果

- **验证方式**：
  - 单测：`prokaryonProviderId.test.ts` GREEN 用例断言 prokaryon 下 `providerID === 'deepseek'`、无 `Cherry-`；`it.fails` 反事实断言旧行为 `Cherry-deepseek`。`perfProviderConfig.test.ts` legacy 用例（`providerID='mock-provider'`）保持绿。
  - 契约：merge/sync 用例断言写出的 providers 无任何 `Cherry-` key。
  - truth DB 只读复算（见下）。
  - `typecheck:node` 0 错误。
- **truth DB 可复算方法（只读，不打印 key）**：truth DB 路径来自 `EUREKA_TRUTH_DB`（prokaryon 默认 `modules/模块i_EurekaProkaryon/data/truth_eureka.db`；实例见 `test_reports/instances/dev-268/kernel-data/truth_eureka.db`）。实测 schema：`event(type, data, appended_at_ms)`，`session.created` 事件的 `data` JSON 内含 `model.providerID`。只读片段：

```python
import sqlite3, os, json, sys
p = sys.argv[1]  # truth DB 路径（只读打开，不写、不打印 key）
c = sqlite3.connect('file:' + p.replace(os.sep, '/') + '?mode=ro&immutable=1', uri=True)
def find_model(o):
    if isinstance(o, dict):
        m = o.get('model')
        if isinstance(m, dict) and ('providerID' in m or 'provider_id' in m):
            return m
        for v in o.values():
            r = find_model(v)
            if r is not None: return r
    elif isinstance(o, list):
        for v in o:
            r = find_model(v)
            if r is not None: return r
    return None
for eid, typ, data, ts in c.execute(
    "select event_id, type, data, appended_at_ms from event "
    "where type like '%session.created%' order by appended_at_ms desc limit 20"):
    print(ts, find_model(json.loads(data)))
```

修复后期望：某 eureka 会话 `model.providerID` 为原生 `deepseek`（本地降级为 `eureka-local`），不出现 `Cherry-` 前缀。修复前 dev-268 实测含 `Cherry-deepseek` / `Cherry-eureka-local`（即本缺陷证据）。
- **回滚方案**：还原上述 4 个源码文件与 `start_dev.py` 常量即可；测试改动可保留。

## 结果（实现后回填）

- **实际修改**：
  - `prokaryonProviderContract.ts:126` `providerKey = provider.id`（去 `Cherry-`）；`:185-193` `mergeProviderIntoContract` 原生写入 + 清理 `Cherry-<x>`（`x` 为原生 key 存在时）+ `changed` 对比整体 providers；头注释/doc 同步。
  - `EurekaAgentService.ts:1870-1871` 新增 `isProkaryon` / `kernelProviderId`（prokaryon=provider.id，legacy=providerKey）；`:1884` 分支改 `if (isProkaryon)`；`:1943` / `:1970` 返回 `{ providerID: kernelProviderId, modelId }`；opencode.json 读写/幂等仍用 `providerKey`。
  - `eurekaDegradedToolAudit.ts:24-26` 注释说明两前缀（逻辑不变，`isDegradedModelRef` 仍同时匹配）。
  - `start_dev.py:111` `PROKARYON_DEFAULT_MODEL_REF = 'deepseek/deepseek-v4-flash'`；`:2013-2016` 注释改为原生 id；`PROKARYON_KERNEL_DEFAULT_MODEL`(:112) 与 `_build_seed_provider`(:2072) 已原生，核对无需改。
- **测试结果**：
  - **RED（先改测试、源码未改）**：`Test Files 2 failed | 2 passed (4)`，`Tests 8 failed | 38 passed (46)`，exit 1。失败含：`prokaryonProviderContract.test.ts` 的 build providerKey 3 例（期望原生却得 `Cherry-*`）、merge 清理 1 例、sync 本地 keyless 1 例（`Cherry-deepseek` 残留）、sync 坏 JSON 1 例；`EurekaAgentService.prokaryonProviderId.test.ts` 2 例（GREEN：`expected 'Cherry-deepseek' to be 'deepseek'`；it.fails：`Expect test to fail`）。
  - **GREEN（改源码后）**：`Test Files 4 passed (4)`，`Tests 46 passed (46)`，exit 0。分文件：prokaryonProviderContract 26、eurekaDegradedToolAudit 6、EurekaAgentService.prokaryonProviderId 2（GREEN + it.fails 均通过）、perfProviderConfig 12（legacy `providerID='mock-provider'` 保持绿）。
  - `typecheck:node`：exit 2，耗时约 2.3s，仅 1 处错误 `src/main/services/idepanel/traceAggregator.ts(308,11) TS2322`（`'glob'` 不在 `'bash'|'edit'|'fs'|'write'` 联合中）——**非本任务改动文件，属既有偏差**；本任务 4 个源码/测试文件无 type 错误。
- **经验教训**：契约键从 `Cherry-<id>` 迁移到原生 id 必须同时清理旧重复键，否则核仍可能命中旧条目；`changed` 必须对比整体 providers 才能让「一次性清理」落盘且之后幂等。`it.fails` 反事实需在修复前制造「旧行为断言通过 → 测试报红」，修复后断言抛错 → 反事实转绿。

