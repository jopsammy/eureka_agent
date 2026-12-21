---
timestamp: "2026-12-03 19:20:00"
issue_id: "模块i-20261203-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/contracts/provider_contract.json"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/model_runner.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/provider_runner_pool.py"
  - "d:/eureka_agent/start_dev.py"
  - "d:/eureka_agent/modules/模块0_核适配层/kernel_guardian.py"
affected_modules: ["模块i", "模块0"]
---

# prokaryon provider 契约正式化 + 本地兜底语义

## 第一章：问题分析

### 问题现象

dev-268（专属 prokaryon 核 23604，PID 4224）发 prompt 后核 `session.terminal = failed`，`cause/error_code = provider_contract_provider_missing`（或 `provider_contract_model_missing`），0 token；renderer 回合哨兵约 90s 后收敛为 `TurnConvergenceError`。

dev-268 truth DB（`test_reports/instances/dev-268/kernel-data/truth_eureka.db`）实证三类失败：

| 会话 | 核会话 model（providerID / id） | terminal cause |
|---|---|---|
| `ses_ivcxc3az7...` | `Cherry-deepseek` / `deepseek-flash` | `provider_contract_model_missing` |
| `ses_zojw7aw2...` | `Cherry-deepseek` / `deepseek-flash` | `provider_contract_model_missing` |
| `ses_pxfc6zofa...` | `Cherry-eureka-local` / `qwen2.5-0.5b-instruct-q3_k_m` | `provider_contract_provider_missing` |
| `ses_vmoywlo7...` | `Cherry-eureka-local` / `qwen2.5-0.5b-instruct-q3_k_m` | `provider_contract_provider_missing` |
| `ses_ciojaeswj...` | `deepseek` / `deepseek-flash`（裸名，核默认） | `provider_contract_provider_missing` |

### 根因

1. `modules/模块i_EurekaProkaryon/contracts/provider_contract.json` 仅有 `Cherry-deepseek`，且其 `models` 只映射 `deepseek-v4-flash`，**没有** `deepseek-flash`、没有裸 `deepseek`、没有 `eureka-local`/`Cherry-eureka-local`。
2. Cherry 主进程对 prokaryon 下发的 model ref 是 `Cherry-<provider.id>:<modelId>`（`OpenCodeKernelManager.buildKernelProviderConfig` 的 `Cherry-` 前缀是旧 opencode 核防覆盖机制残留），故实际请求到核的 provider 是 `Cherry-deepseek` / `Cherry-eureka-local`；model 是 `deepseek-flash` / `qwen2.5-0.5b-instruct-q3_k_m`。
3. 若 Cherry 侧 provider 查找失败（session model provider 与 Redux provider id 不一致），`syncKernelProvider` 返回 null，核回落 `EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash`（裸名）→ 仍 provider_missing。
4. 本地 llama-server（127.0.0.1:3379，`qwen2.5-0.5b-instruct-q3_k_m.gguf`）已就绪（`/v1/models` 200、`/v1/chat/completions` 返回 200），但契约无对应 provider → 核无法调用本地。
5. 本地 llama 端口运行时分配；静态契约不得写死端口。

### 共享核影响

共享核 23336（PID 23064）与 dev-268 核读取**同一**默认契约路径（`EUREKA_PROVIDER_CONTRACT` 均指向 `modules/模块i_EurekaProkaryon/contracts/provider_contract.json`），且均使用 `EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash`、`EUREKA_MODEL_REF=Cherry-deepseek/deepseek-v4-flash`。因此本次修复**只做纯新增/向后兼容**：保留 `Cherry-deepseek`，不删除任何既有条目。

## 第二章：修复方案

1. **契约正式化（A/D）**：新增正式名 `deepseek`（base_url `https://api.deepseek.com/v1`，api_key_env `DEEPSEEK_API_KEY`，models 同时映射 `deepseek-flash` 与 `deepseek-v4-flash`）；`Cherry-deepseek` 保留为过渡别名，并补 `deepseek-flash` 映射（修复 `Cherry-deepseek:deepseek-flash` 的 model_missing）。
2. **本地 provider（A/B）**：新增 `eureka-local` 与过渡别名 `Cherry-eureka-local`，base_url 使用 env 占位符 `http://127.0.0.1:${EUREKA_LOCAL_PORT}/v1`（**静态契约不写死端口**），api_key_env `EUREKA_LOCAL_API_KEY`（本地 llama 忽略 key，仅需非空以通过凭证门）。
3. **动态端口（B，选①env 注入覆盖）**：在 `model_runner.py` 增加 `_expand_env_placeholders`（支持 `${VAR}`、`${VAR:-default}`）；`ProviderRunnerPool` 在 resolve/runner 构造时按运行期 env 展开 base_url；`ModelRunner.from_provider_contract` 同步展开。启动器/核启动时注入 `EUREKA_LOCAL_PORT`（或 `EUREKA_LOCAL_BASE_URL`）即可覆盖本地 base_url，无需改静态契约。
4. **凭证默认（B）**：`start_dev.py` 与 `kernel_guardian.py` 构造核 env 时 `setdefault EUREKA_LOCAL_API_KEY=dummy`，保证「无任何 provider（无 DEEPSEEK key）」时本地兜底仍能通过凭证门。
5. **兜底语义核实（C）**：`withLocalProviderFallback` 已是「仅当无标准 provider 且本地 running 才注入」；`ModelFallbackBanner`（可见横幅「本地降级模型 · 建议配置标准模型 · 去配置」）已挂 App.tsx。**有 provider + API 故障不会自动切本地**（`isStandardProviderConfigured` 只看 enabled + 非空 key/ollama，不含可用性探测）。
6. 不改任何 cherry 文件（避免触发 S5 受控写面闸门）。

### 风险评估

- 契约纯新增，不删除既有条目 → 共享核 23336 无回归。
- env 占位符仅在 base_url 出现 `${...}` 时展开；既有条目无占位符 → 行为逐字不变。
- `EUREKA_LOCAL_API_KEY=dummy` 仅在缺失时 setdefault，不覆盖既有 env。

## 第三章：实现步骤

- [x] 写本变更档（rules-6 先写后改）
- [x] 改 `provider_contract.json`（新增 deepseek/eureka-local/Cherry-eureka-local + Cherry-deepseek 补 deepseek-flash）
- [x] 改 `model_runner.py`（env 占位符展开）
- [x] 改 `provider_runner_pool.py`（resolve 时按 env 展开 base_url）
- [x] 改 `start_dev.py` / `kernel_guardian.py`（EUREKA_LOCAL_API_KEY=dummy）
- [x] 红先证：写契约前后 resolve 对比
- [x] 端到端：dev-268 核 23604 热加载契约 + prompt → assistant token + terminal completed
- [x] 本地兜底 E2E（受控）
- [x] 回归：既有 provider 契约单测（34 passed）

## 第四章：预期效果

### 验证方式

- 红：改前 `ProviderRunnerPool.resolve("deepseek","deepseek-flash")` → `provider_contract_provider_missing`。
- 绿：改后同调用解析成功；dev-268 核 prompt → assistant 出 token、terminal=completed。
- 本地：`EUREKA_LOCAL_PORT=3379` 时 `resolve("Cherry-eureka-local","qwen2.5-0.5b-instruct-q3_k_m")` → 真实 200。

### 回滚方案

`provider_contract.json` 恢复改前内容（sha256 记录见下）；回退 `model_runner.py` / `provider_runner_pool.py` / `start_dev.py` / `kernel_guardian.py` 对应片段。

### 契约 sha256

- 改前：`F065B476C0A21BDC2F01860E63E6F36B39393CBCE19F6414B42E232110F73345`
- 改后：`06483B5775CE6EA1D4171D37A6ADDEA8EB481E31F5826DABF8DE2BB377F3F2BB`

## 结果

### 修复点

| 文件 | 改动 |
|---|---|
| `modules/模块i_EurekaProkaryon/contracts/provider_contract.json` | 新增正式 `deepseek`（models 映射 `deepseek-flash`/`deepseek-v4-flash`）；`Cherry-deepseek` 保留并补 `deepseek-flash`；新增 `eureka-local`/`Cherry-eureka-local`（base_url 用 `${EUREKA_LOCAL_PORT}` 占位符，不写死端口） |
| `modules/模块i_EurekaProkaryon/session/model_runner.py` | 新增 `expand_env_placeholders`（`${VAR}`/`${VAR:-default}`）；`from_provider_contract` 展开 base_url |
| `modules/模块i_EurekaProkaryon/session/provider_runner_pool.py` | `_runner_for` 按运行期 env 展开 base_url；`status()` 展开（缺失时显示原文不抛） |
| `start_dev.py` | `build_prokaryon_kernel_env` 补 `EUREKA_LOCAL_API_KEY=dummy`（setdefault） |
| `modules/模块0_核适配层/kernel_guardian.py` | 构造核 env 补 `EUREKA_LOCAL_API_KEY`（尊重既有 env） |

### 验证结论

- 红先证成立：改前契约对 `deepseek` / `Cherry-deepseek:deepseek-flash` / `Cherry-eureka-local` 分别 provider_missing / model_missing / provider_missing（与生产 truth DB cause 一致）。
- 绿成立：dev-268 核 23604 热加载后，`deepseek:deepseek-flash` 与 `Cherry-deepseek:deepseek-flash` 均 `terminal=run_completed` + assistant `http_status=200`（`PROC-E2E-OK` / `CHERRY-E2E-OK`）。
- 本地 provider：`EUREKA_LOCAL_PORT=3379` 时解析到 `http://127.0.0.1:3379/v1` 并真实 200；缺 env → `provider_contract_base_missing`（fail-closed）。
- 场景③：`deepseek` 指死口 + 本地可用 → 解析仍为 deepseek、`chat` 报 `model_network_error`，**无本地替代**。
- 回归：`test_provider_contract.py` + `test_provider_runner_pool.py` 34 passed。
- 取证：`test_reports/instances/dev-268/provider_fix/EVIDENCE.md`。

### 残余 / 未闭合

1. **本地兜底全量 eureka 回复受本地模型上下文限制**：llama-server `-c 2048` 小于 eureka 全系统提示+工具 schema → `model_http_400`。属产品能力边界（需调大本地 ctx / 精简本地降级提示 / 仅 chatbox 走本地），非本次契约缺陷。相关 cherry 文件（EurekaLocalModelService）不在 S5 受控写面，需人类裁决（闸门包）。
2. **本地端口 → 核 env 的生产自动接线缺失**：当前需注入 `EUREKA_LOCAL_PORT`/`EUREKA_LOCAL_BASE_URL`（E2E 由受控注入验证）。Cherry 本地模型服务分配端口后自动写核 env/契约属跨进程接线（cherry/bridge 写面），未在本单执行。
3. `Cherry-deepseek` / `Cherry-eureka-local` 为过渡别名，**待共享核迁移后清理**。
4. 若未来 GUI provider catalog 走 `u0_provider_catalog.write_provider_contract` 全量覆盖，需确保保留 `Cherry-` 过渡别名（当前无生产调用方，登记为风险）。

