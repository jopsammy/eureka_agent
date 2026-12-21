---
timestamp: "2026-11-13 09:32:13"
issue_id: "模块i-20261113-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/model_runner.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/aep/shard_worker.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_provider_contract.py"
  - "d:/eureka_agent/test_reports/f34/r13_5/provider_fix/provider_contract.json"
affected_modules: ["模块i"]
---

# prokaryon 显式 provider 契约接入（F701 端到端 turn · 叶 P4）

## 第一章：问题分析

### 问题现象

F701 端到端 turn 未跑通：Cherry dev-51 发出会话后，prokaryon 模型执行面连接被拒绝，
`session.terminal reason=failed`，耗时约 95ms。上一实例使用 dummy base
`http://127.0.0.1:9` + `dummy-r135`；同时 Cherry 侧日志反复出现
`Eureka model provider not found { providerId: 'Cherry-deepseek' }`（dev-51 实测 4 次）。

### 影响范围

- 模块 i（prokaryon）模型执行面：真实 turn 无法调用 provider。
- 仅影响 prokaryon 后端；不触 opencode 核 / 共享桥 / cherry 共享面。

### 根因分析

1. **prokaryon 只有 env 通道，没有显式 provider 契约通道**：
   `modules/模块i_EurekaProkaryon/session/model_runner.py:232-241`
   `ModelRunner.from_env()` 只读 `DEEPSEEK_API_KEY` / `F701_MODEL_BASE` / `F701_MODEL`。
   实例若未注入正确 base/model，只能得到 `127.0.0.1:9` 这类占位值 → 连接拒绝，
   terminal failed 在 ~95ms（网络层立刻失败，无重试）。
2. **Cherry 侧 provider 投影缺口不应成为 prokaryon 执行依赖**：
   `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1451-1456`
   `syncKernelProvider()` 调 `getAvailableProviders()`；dev-51 的 Redux 投影不含
   `Cherry-deepseek` → 只 `logger.warn(...)` 并 `return null`。这是 Cherry 投影缺口，
   prokaryon 执行面不应依赖它来获得 provider/base/model。
3. **真实 provider 契约已存在于核配置**：`~/.config/opencode/opencode.json`
   `provider["Cherry-deepseek"].options.baseURL = https://api.deepseek.com/v1`，
   `options.apiKey` 存在（不得打印 / 复制 / 落盘），models =
   `deepseek-v4-flash` / `deepseek-v4-pro`。实测 `GET /v1/models` 200；
   `deepseek-v4-flash` 与 `deepseek-flash` 均 200（服务端归一到 `deepseek-flash`）。
   **禁用 `deepseek-v4-pro`**（AGENTS v47 模型纪律：测试/实验固定 deepseek-flash）。

**结论**：需要一条**无密钥、可审阅**的显式 provider 契约通道，让 prokaryon 自己解析
provider → base_url / key env / model 映射；密钥仍只从 env 读取。

## 第二章：修复方案

### 方案描述（最小面）

1. 新增契约文件 `test_reports/f34/r13_5/provider_fix/provider_contract.json`（**无密钥**）：
   `{"providers":{"Cherry-deepseek":{"base_url":"https://api.deepseek.com/v1","api_key_env":"DEEPSEEK_API_KEY","models":{"deepseek-v4-flash":"deepseek-flash"}}}}`
2. `model_runner.py` 新增：
   - `ProviderContractError(code, message)`：**fail-closed** typed error（不回落 env / 不猜）；
   - `ModelRunner.from_provider_contract(contract_path, model_ref, env=None)`：
     - `model_ref` 接受 `provider/model` 与 `provider:model` 两种形式；
     - 解析 provider → `base_url` / `api_key_env` / `models[ref_model]`；
     - `api_key` **只**从 `env[api_key_env]` 读；契约里即便出现 `api_key` 字段也**不读**；
     - 缺 provider / 缺模型 / 缺 base / 坏 JSON / 格式非法 / ref 非法 → typed error；
     - key 缺失 → 照既有语义交给 `ModelBlockedError(model_credential_missing)`。
   - `from_env` 默认行为逐字不变。
3. `shard_worker.build_runner()`：`EUREKA_PROVIDER_CONTRACT` 存在时走
   `from_provider_contract(path, os.environ.get("EUREKA_MODEL_REF") or "Cherry-deepseek/deepseek-v4-flash", env)`；
   否则原 `from_env`。启动日志仅打 `provider / model / base_url / skipped`，**绝不打 key**。

### 替代方案与否决理由

- 直接让 prokaryon 读 `~/.config/opencode/opencode.json` 的 `options.apiKey`：
  否决——会把密钥读入 prokaryon 代码路径，违反「密钥只从 env 读取、不落盘、不入日志」。
- 修 Cherry 的 `getAvailableProviders()` 投影缺口：否决——越界（不碰 cherry），
  且即使修好，prokaryon 仍缺 env 通道的显式配置面。
- 继续只用 env（`F701_MODEL_BASE` 指向真实 provider）：否决——无法把 provider→model
  映射与 key env 名集中表达、不可审阅，且 base 仍易被占位值污染。

### 风险评估与缓解

| 风险 | 缓解 |
|---|---|
| 契约文件泄露密钥 | 契约格式不含 key 字段；测试断言异常文本/日志不含 key；测试只用假 key |
| 破坏既有 `from_env` 路径 | `from_env` 逐字不变 + 回归 `session/` 全套 |
| 模型名映射错 | 映射仅为 `deepseek-v4-flash → deepseek-flash`；禁用 v4-pro；测试钉死 |
| 契约格式漂移 | 解析严格校验形状，非法即 typed error（fail-closed，不静默回落） |
| 启动日志泄露敏感信息 | 日志字段白名单 `{event, provider, model, model_ref, base_url, skipped}` |

## 第三章：实现步骤

- [x] 1. 写契约文件（无密钥）`test_reports/f34/r13_5/provider_fix/provider_contract.json`
- [x] 2. `model_runner.py`：`ProviderContractError` + `from_provider_contract`（不动 `from_env`）
- [x] 3. `shard_worker.py`：`build_runner` 契约分支 + 无密钥启动日志
- [x] 4. 新增 `session/test_provider_contract.py`（红先证 → 绿）
- [x] 5. 经 F40 适配器跑测试与 `session/` 全套回归，证据落
      `test_reports/f34/r13_5/provider_fix/p4/**`

**文件与行范围**（落地后）：

- `modules/模块i_EurekaProkaryon/session/model_runner.py`：`ProviderContractError:64`、
  `_split_model_ref:232`、`_load_provider_contract:249`、`__init__:276`（`provider:286`）、
  `from_provider_contract:304`；`from_env:292` 逐字不变。
- `modules/模块i_EurekaProkaryon/aep/shard_worker.py`：常量 `:38-40`、
  `_emit_runner_startup:43`、`build_runner:61`（契约分支 `:74-81`）。

## 第四章：预期效果

### 验证方式

- **红先证（两跑制）**：
  - RED-1（缺陷实证探针）：改前 `from_env({F701_MODEL_BASE:"http://127.0.0.1:9",
    DEEPSEEK_API_KEY:"x"})` 调 `chat` → `ModelCallError`（`model_network_error` /
    `model_timeout`）；且 `ModelRunner` 无 `from_provider_contract`。
  - RED-2（新用例在改前失败）：`test_provider_contract.py` 在未实现时 RED（AttributeError）。
  - GREEN：实现后同契约指向 `arms/fake_openai_server.py` → HTTP 200 + 文本；
    两形 ref、映射、缺件 typed error、缺 key blocked、日志/异常无 key 全绿。
- **回归**：`modules/模块i_EurekaProkaryon/session` 全套 pytest 无损（记录数字）。
- **启动日志样例**：`{"event":"model_runner","provider":"Cherry-deepseek",
  "model":"deepseek-flash","model_ref":"Cherry-deepseek/deepseek-v4-flash",
  "base_url":"...","skipped":false}`（无 key）。

### 回滚方案

- 删 `ProviderContractError` / `from_provider_contract` 与 `shard_worker` 契约分支，
  恢复 `build_runner` 仅 `from_env`；删除契约文件与测试。无数据/账本副作用。

## 结果

### 实际修改

- `session/model_runner.py`：新增 `ProviderContractError`（fail-closed typed error）、
  `_split_model_ref`、`_load_provider_contract`、`ModelRunner.from_provider_contract`；
  `__init__` 增 `provider` 可观测字段；`from_env` 逻辑逐字未改。
- `aep/shard_worker.py`：`build_runner` 在 `EUREKA_PROVIDER_CONTRACT` 存在时走契约
  （缺省 ref `Cherry-deepseek/deepseek-v4-flash`），否则回落 `from_env`；启动日志（stderr）
  仅 `provider/model/model_ref/base_url/skipped`，不含 key。
- `session/test_provider_contract.py`：新增 19 用例。
- `test_reports/f34/r13_5/provider_fix/provider_contract.json`：无密钥契约。

### 测试结果（F40 适配器唯一入口）

| 阶段 | 证据 | 结果 |
|---|---|---|
| RED-1 缺陷实证 | `p4/red1/**` | adapter PASS（缺陷自证）；`model_network_error` + 对照 fake 200 |
| RED-2 改前新用例 | `p4/red2/**` | adapter **FAIL/exit 1**；`16 failed, 3 passed`（3 passed = from_env 对照） |
| GREEN 新用例 | `p4/green/**` | adapter **PASS/exit 0**；`19 passed in 0.44s` |
| GREEN 对照探针 | `p4/green_probe_2/**` | adapter PASS；两形 ref 均 200 `A1-OK`、请求 model=`deepseek-flash`、启动日志无 key |
| 回归 `session/` | `p4/regress_session/**` | adapter **PASS/exit 0**；**`126 passed in 13.76s`** |
| 启动日志样例 | `p4/startup_log/**` | adapter PASS；`key_leaked=false` |

### 经验教训

- 启动日志不能写 stdout：`pool._await_ready()` 只读 stdout 首行 ready 协议，非 ready 行会使
  分片判 `EUREKA_SHARD_DOWN`；因此日志走 stderr。
- 契约解析必须 fail-closed：宁可启动显式失败，也不静默回落到被占位值污染的 env base。

### 残余风险

见 `test_reports/f34/r13_5/provider_fix/p4/REPORT.md` §6（未真调 provider、v4-pro 仅存在于
会话元数据测试输入、契约 env 需 lead 注入、契约非法即启动失败）。
