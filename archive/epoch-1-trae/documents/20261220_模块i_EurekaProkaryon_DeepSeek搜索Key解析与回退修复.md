---
timestamp: "2026-12-20 02:20:00"
issue_id: "模块i_EurekaProkaryon-20261220-01"
status: "已完成"
related_files:
  - "D:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "D:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_web_tools.py"
  - "D:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/prokaryonProviderContract.ts"
  - "D:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "D:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/prokaryonProviderContract.test.ts"
  - "D:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.prokaryonProviderId.test.ts"
  - "D:/eureka_agent/test_reports/release_1_0_0_f/search_key_fix/verification.md"
  - "D:/eureka_agent/test_reports/release_1_0_0_f/search_key_fix/pytest_web_tools.txt"
  - "D:/eureka_agent/test_reports/release_1_0_0_f/search_key_fix/vitest_provider_contract.txt"
affected_modules: ["模块i_EurekaProkaryon", "模块0"]
---

# DeepSeek 搜索 Key 解析与回退修复

## 第一章：问题分析

### 问题现象

1.0.0-e 实机：用户在模型服务里已配置有效 DeepSeek Key；首次 `websearch` 成功（免费默认 `parallel`），随后
`search.provider` 切到 `deepseek` 后两次稳定失败：
`search_provider_unavailable` / detail `无可用的搜索 provider（deepseek_api_key_missing）`，且无免费搜索回退。

### 影响范围

- 内核工具面 `websearch` / `webfetch` 的 DeepSeek 搜索/抓取 key 与 base_url 解析、显式深搜缺 key 行为。
- 主进程 prokaryon provider 契约/key overlay 同步（不改变当前绑定模型的既有同步语义）。
- 不涉及 UI / locale / 搜索方案枚举 / 设置页 / 版本号 / dist / resources。

### 根因分析

1. `builtin_tools._deepseek_api_key()` 只读 env `DEEPSEEK_API_KEY` / `EUREKA_DEEPSEEK_API_KEY` → overlay 的
   `DEEPSEEK_API_KEY`，未按 provider contract 的 `api_key_env` 解析；`_provider_keys_overlay()` 只在显式
   `EUREKA_PROVIDER_KEYS_PATH` 设置时读单一路径，未覆盖 `<EUREKA_USER_DATA_DIR>/eureka/provider/provider_keys.json`
   与临时目录默认 `eureka-provider-keys-<tag>.json`，显式路径缺失/坏 JSON 也不会尝试后续候选。
2. 主进程 `EurekaAgentService.syncKernelProvider` 只把**当前会话绑定模型**的 provider 同步进契约 + key overlay；
   用户配置了 DeepSeek Key 但当前会话绑定其他模型 provider 时，DeepSeek provider 的 key 从不写入；
   自定义 id + 官方 DeepSeek host 的 provider 需要 `EUREKA_PKEY_<ID>` 契约同步。
3. `_deepseek_base_url()` 只读 env，未使用 contract 中官方 DeepSeek provider 的 `base_url`；且未规范化尾部
   `/v1`，contract 自带 `https://api.deepseek.com/v1` 时会拼成 `/v1/v1/tools/search`。
4. 显式 `deepseek` 且 key 缺失时 `_run_websearch` 直接返回 `search_provider_unavailable`，没有回退到可用免费搜索。

## 第二章：修复方案

### 方案描述

1. **主进程同步**（`prokaryonProviderContract.ts` + `EurekaAgentService.ts`）：
   - 新增 `isDeepSeekSearchProvider`：`id.toLowerCase()==='deepseek'` 或 `apiHost` hostname 为
     `deepseek.com` / `*.deepseek.com` 才匹配；minimax / opencode-go / 非官方 host 不匹配。
   - 新增 `syncProkaryonSearchProviderKeys(providers, opts)`：对匹配 provider 校验 `apiKey` 非空 + URL 合法
     （不满足跳过并记录 `skippedProviderIds`），用首个 model id（无则 `deepseek-flash`）调
     `syncProkaryonProviderContract` + `syncProkaryonProviderKeys`（沿用 env/io/log 注入、幂等原子写）；
     返回 `{ok,changed,matchedProviderIds,syncedProviderIds,skippedProviderIds,errors}`，不含 key。
   - `EurekaAgentService.invoke`：已解析 `providersForDegraded` 后（prokaryon 且非空时）调用该辅助，只 warn
     fail-open，不阻断 invoke、不重复调 `getAvailableProviders`。
2. **内核 Key/Base 解析**（`builtin_tools.py`）：
   - `_provider_keys_path_candidates` / `_provider_keys_overlay`：显式 `EUREKA_PROVIDER_KEYS_PATH` →
     `<EUREKA_USER_DATA_DIR>/eureka/provider/provider_keys.json`（env 存在时）→
     `<tempfile.gettempdir()>/eureka-provider-keys-<EUREKA_INSTANCE_TAG or 'default'>.json`；每次重读无缓存，
     跳过不存在/坏 JSON/非对象直到首个有效 JSON object。
   - `_provider_contract()`：显式 `EUREKA_PROVIDER_CONTRACT` → `<EUREKA_USER_DATA_DIR>/eureka/provider/provider_contract.json`；
     缺失/坏 JSON fail-open → `{}`。
   - `_deepseek_contract_entries()`：收集 contract 全部官方 DeepSeek 条目（id 小写 `deepseek`
     优先，其次 `_is_deepseek_base_url(base_url)` 条目，保序去重）；`_deepseek_contract_entry()`
     保留为首条目兼容入口。
   - `_deepseek_credentials()`：遍历官方条目，按每条 `api_key_env` 经 env→overlay 找首个有 key
     的条目并返回该 key + 该条目 base_url（默认 `deepseek` 条目无 key 不屏蔽有 key 的自定义官方
     条目）；都无 key → env/overlay `DEEPSEEK_API_KEY`/`EUREKA_DEEPSEEK_API_KEY`，base 用 env
     override 或首条目 base 或默认。
   - `_deepseek_api_key()` / `_deepseek_base_url()` 保持既有签名并共享 `_deepseek_credentials()`；
     env `EUREKA_DEEPSEEK_BASE_URL`/`F701_MODEL_BASE` 仍优先对 base；搜索/抓取共用同一解析。
3. **透明回退**（`_run_websearch`）：`_resolve_search_provider` 保持返回 `(None, "deepseek_api_key_missing")`；
   `_run_websearch` 在该错误下改为 `provider='free'` 按既有 FNV 选路 `exa`/`parallel`，返回 `content` 增加 additive
   字段 `fallback={"from":"deepseek","reason":"deepseek_api_key_missing"}`；`content.provider` 为实际
   `exa`/`parallel`；免费请求也失败时仍按原失败码返回。
4. 文档同步：更新 `builtin_tools.py` 文件头与 `websearch` 工具 description（参数 schema 不变）。

### 替代方案

- 仅把当前会话模型 provider 之外的 DeepSeek 懒同步到 Python 侧：被否——内核只认 contract/key overlay，主进程统一
  同步与既有单写ver 对齐，避免两套 key 发现逻辑漂移。
- 显式 deepseek 缺 key 继续 fail-loud：被否——实机反馈明确要求有免费可用时不得整体失败，回退并增加 `fallback`
  标注即可保持可观测。

### 风险评估

- 新增主进程同步只对官方 DeepSeek provider 生效，非官方兼容服务（opencode-go / minimax / 代理）不会被误写。
- key 只写入既有 overlay 文件，不进入返回值/日志/契约；失败/异常 fail-open 只 warn。
- overlay 多候选读取每次重读无缓存，坏 JSON 静默跳过，不泄漏文件内容。
- 回退不伪造 `content.provider`，旧 `search_provider_unavailable` 仅在无可用 provider 时保留。

## 第三章：实现步骤

- [x] `prokaryonProviderContract.ts`（622-723）：新增 `pickFirstModelId` / `isDeepSeekHost` /
      `isDeepSeekSearchProvider` / `syncProkaryonSearchProviderKeys`。
- [x] `EurekaAgentService.ts`（105-108、1788-1811）：导入新辅助；`invoke` prokaryon 路径复用已解析
      `providersForDegraded` 同步官方 DeepSeek provider（fail-open 只 warn）。
- [x] `builtin_tools.py`（52-67、780-795）：文件头与 `websearch` description 同步（参数 schema 未改）。
- [x] `builtin_tools.py`（6984-7124）：overlay 多候选、contract 读取、官方 DeepSeek 条目查找、key/base 解析与
      `/v1` 规范化。
- [x] `builtin_tools.py`（7664-7726）：`_run_websearch` 缺 key 透明回退 `free` + `content.fallback`；
      `webfetch` 的 DeepSeek fetch 复用已解析 base/key（无需改动请求结构）。
- [x] `test_web_tools.py`（44-49、78-86、180-214、910-948、990-1193）：清理新 env、重定向默认临时目录、更新旧
      缺 key 用例为回退语义、新增 overlay 候选 / contract 自定义 id / base `/v1` 规范化 / webfetch contract key 用例。
- [x] `prokaryonProviderContract.test.ts`（13-23、287-436）：新增匹配矩阵、多 provider 契约+keys 同步/幂等/
      跳过/不泄漏用例；`EurekaAgentService.prokaryonProviderId.test.ts` 补齐新导出 mock。
- [x] 测试与证据：Python 83 passed rc=0；Vitest 3 files / 70 tests passed rc=0；tsgo 仅仓库既有无关错误，我方
      改动文件零错误。证据落 `test_reports/release_1_0_0_f/search_key_fix/`。
- [x] 续接修复：`builtin_tools.py`（7060-7164）：`_deepseek_contract_entries()` + `_deepseek_credentials()`
      支持默认 `deepseek` 条目无 key 时选中自定义官方 DeepSeek 条目（key + base_url），`_deepseek_api_key()`/
      `_deepseek_base_url()` 共享解析；`test_web_tools.py`（1056-1111）新增
      `test_deepseek_contract_prefers_entry_with_key_over_default`（search + webfetch 同 key/base、不回退）；
      重跑 pytest 84 passed / rc=0，更新证据与 `verification.md`。

## 第四章：预期效果

### 验证方式

- `python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q --color=no` → rc=0，83 passed
  （续接修复后 84 passed，含多官方条目凭证选择用例）。
- `npx vitest run --project main <3 test files>` → rc=0，3 files / 70 tests passed。
- 证据：`test_reports/release_1_0_0_f/search_key_fix/verification.md`、`pytest_web_tools.txt`、
  `vitest_provider_contract.txt`。

### 回滚方案

- 还原上述 5 个源/测试文件及 `EurekaAgentService.prokaryonProviderId.test.ts` 的 mock 行即可回旧行为；不涉及
  `public/`、dist、配置迁移或版本号。

---

## 三段交接

### (1) 工程过程

1. 实读 `builtin_tools.py` 联网段、`test_web_tools.py`、`prokaryonProviderContract.ts`、`EurekaAgentService.ts`
   invoke/provider 同步路径及相关测试。
2. 落地主进程官方 DeepSeek provider 契约+key 同步（匹配/跳过/幂等/不泄漏）。
3. 落地内核 overlay 多候选、contract 解析、base `/v1` 规范化与显式 deepseek 缺 key 透明回退。
4. 更新/新增 Python 与 TypeScript 单测并运行通过，证据落盘。
5. 续接轮（task_id=`ses_d708e2edbffeZGpSCuvWaFia3F`）：修复默认 `deepseek` 条目无 key 时未选中
   有 key 自定义官方 DeepSeek 条目的边界；新增 `_deepseek_contract_entries()` / `_deepseek_credentials()`，
   重跑 Python 测试 84 passed / rc=0，更新证据与文档。

### (2) 交接状态

- 本叶交付单元：**已闭合**（目标测试 rc=0；证据已落盘）。
- 整体发布状态：**未闭合**（本叶不宣称整体发布闭合；未打包、未改 UI/locale/版本/dist）。

### (3) 最终结果

- 改动文件与行：
  - `modules/模块i_EurekaProkaryon/session/builtin_tools.py`（52-67、780-795、6984-7164、7664-7726）
  - `modules/模块i_EurekaProkaryon/session/test_web_tools.py`（44-49、78-86、180-214、910-948、990-1202）
  - `cherry-studio-v1.9/src/main/services/agents/services/prokaryonProviderContract.ts`（622-723）
  - `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（105-108、1788-1811）
  - `cherry-studio-v1.9/src/main/services/agents/services/__tests__/prokaryonProviderContract.test.ts`（13-23、287-436）
  - `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.prokaryonProviderId.test.ts`（27-40）
- 测试命令与结果：
  - `python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q --color=no` → rc=0，84 passed / 0 failed（续接修复后）。
  - `npx vitest run --project main src/main/services/agents/services/__tests__/prokaryonProviderContract.test.ts src/main/services/agents/services/__tests__/EurekaAgentService.prokaryonProviderId.test.ts src/main/services/agents/services/__tests__/EurekaAgentService.perfProviderConfig.test.ts` → rc=0，3 passed / 70 tests。
  - `npx tsgo --noEmit -p tsconfig.node.json --composite false` → rc=2（仓库既有无关错误）；改动文件零错误。
- 证据：`test_reports/release_1_0_0_f/search_key_fix/verification.md`、`pytest_web_tools.txt`、`vitest_provider_contract.txt`。
- 残余/未验证：未用真实 DeepSeek Key 做联网搜索/抓取（遵守不读取/不打印真实密钥）；未在打包运行态实机复测
  overlay/contract 路径注入；不改 UI / locale / 搜索方案枚举 / 版本 / dist / resources；不宣称整体发布闭合。
