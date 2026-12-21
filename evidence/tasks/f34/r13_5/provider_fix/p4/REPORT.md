# F701 / R13.5 · 叶 P4 证据包（prokaryon 显式 provider 契约 / 注入）

> 交付叶：P4（只改 `modules/模块i_EurekaProkaryon/**` 的 2 个产品文件 + 1 个新测试；
> 新增契约文件与证据；**未改** public / cherry / U0 / r12_equiv3；未重启任何共享进程）
> 变更档：`.trae/documents/20261113_模块i_prokaryon显式provider接入.md`
> 契约（无密钥）：`test_reports/f34/r13_5/provider_fix/provider_contract.json`

## 1. 根因（file:line）

| # | 根因 | 证据 |
|---|---|---|
| 1 | prokaryon 模型面**只有 env 通道**：`ModelRunner.from_env()` 只读 `DEEPSEEK_API_KEY` / `F701_MODEL_BASE` / `F701_MODEL` | `session/model_runner.py:292`（改前 `:232`）；RED-1：占位 base `127.0.0.1:9` + `dummy-r135` → `ModelCallError(code=model_network_error)`，`env_placeholder_base.raised=true` |
| 2 | Cherry 侧 provider 投影缺口**不应成为执行依赖**：dev-51 `getAvailableProviders()` 不含 `Cherry-deepseek` → 只 warn 并 `return null` | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1451-1456`（`:1453-1456` 即 not-found 分支） |
| 3 | 真实 provider 契约已在核配置（base/key/models），但 prokaryon 未消费 | `~/.config/opencode/opencode.json`：provider `Cherry-deepseek`、`options.baseURL=https://api.deepseek.com/v1`、models `deepseek-v4-flash` / `deepseek-v4-pro`（**key 存在但不打印/不复制**） |

## 2. 改动（file:line）

| 文件 | 改动 |
|---|---|
| `modules/模块i_EurekaProkaryon/session/model_runner.py` | `ProviderContractError` `:64`；`_split_model_ref` `:232`；`_load_provider_contract` `:249`；`__init__` 增 `provider` 参数 `:276/:286`；`from_provider_contract` `:304`；`from_env` 逐字不变 `:292` |
| `modules/模块i_EurekaProkaryon/aep/shard_worker.py` | `ENV_PROVIDER_CONTRACT` / `ENV_MODEL_REF` / `DEFAULT_MODEL_REF` `:38-40`；`_emit_runner_startup`（无 key 日志）`:43`；`build_runner` 契约分支 `:61/:74-81` |
| `modules/模块i_EurekaProkaryon/session/test_provider_contract.py` | 新增（19 用例） |
| `test_reports/f34/r13_5/provider_fix/provider_contract.json` | 新增契约（无密钥） |

**契约形状（无 key）**：

```json
{"providers":{"Cherry-deepseek":{"base_url":"https://api.deepseek.com/v1",
 "api_key_env":"DEEPSEEK_API_KEY","models":{"deepseek-v4-flash":"deepseek-flash"}}}}
```

**语义**：`model_ref` 接受 `provider/model` 与 `provider:model`；缺 provider / 模型 / base /
key env 名 / 坏 JSON / 坏形状 / 坏 ref / 文件不可读 → `ProviderContractError`（fail-closed，
不回落 env）；key **只**取 `env[api_key_env]`（契约里 `api_key` 字段被忽略）；key 缺失 →
`ModelBlockedError(model_credential_missing)`。

## 3. 红先证（两跑制）

- **RED-1（改前缺陷实证）**：`red1/01_red_pre_fix.py/stdout.log`，adapter PASS（探针自证缺陷），2.601s。
  - `has_from_provider_contract=false`；`env_placeholder_base={raised:true, code:"model_network_error",
    base_url:"http://127.0.0.1:9", model:"dummy-r135"}`；`control_fake_server={ok:true, http_status:200,
    text:"A1-OK"}`；`defect_confirmed=true`。
  - 归因：对照（同 chat 对 fake server 200）排除「chat 本身坏」；失败仅来自 base 由 env 占位值污染。
- **RED-2（新用例改前失败）**：`red2/01_python/stdout.log`，adapter **FAIL/exit 1**，12.008s。
  - `16 failed, 3 passed in 1.15s`；失败原文 `AssertionError: ModelRunner.from_provider_contract
    未实现（RED：显式契约通道缺失）`、`ProviderContractError 未实现`。
  - **3 passed = `from_env` 对照**（默认行为/honor env/legacy）——**判据非恒真**。
- **GREEN**：`green/01_python/stdout.log`，adapter **PASS/exit 0**，2.123s，`19 passed in 0.44s`。
  覆盖：两形 ref、`deepseek-v4-flash→deepseek-flash` 实际请求体、缺件 typed error（7 类）、
  缺 key blocked 且零 provider 请求、key 只从 env（契约 decoy 被忽略）、日志/异常/状态无 key、
  `build_runner` 契约/回落/legacy 三分支。
- **GREEN 对照探针（与 RED-1 同构）**：`green_probe_2/01_green_post_fix.py/stdout.log`，
  adapter **PASS/exit 0**，0.553s：`has_from_provider_contract=true`；两形 ref 均
  `http_status=200 / text="A1-OK" / model="deepseek-flash"`；`request_models=["deepseek-flash",
  "deepseek-flash"]`；`startup_contains_key=false`；`ok=true`。
- **器械缺陷如实登记（D-T2）**：首个 green 探针 `green_probe/**` 因脚本漏加
  `arms/` 到 `sys.path` 报 `ModuleNotFoundError: fake_openai_server`（脚本缺陷，非产品缺陷）；
  修复脚本后 `green_probe_2/**` PASS。两目录均保留，不删除。

## 4. 回归

- `session/` 全套：`regress_session/01_python/stdout.log`，adapter **PASS/exit 0**，15.163s，
  **`126 passed in 13.76s`**（含 `test_e2e_real_shard_model_path` 真分片子进程路径）。
- 说明：p1 期同一命令记录为 `103 passed`；本叶新增 19 例后为 126，余量 4 例来自 p1/其他叶对
  `session` 的既有增量（本叶未改既有用例；无失败）。

## 5. 启动日志样例（无 key）

`startup_log/01_startup_log_sample.py/stdout.log`（adapter PASS，0.554s；假 key 哨兵
`sk-REDACTED`，`key_leaked=false`）：

```json
{"event":"model_runner","provider":"Cherry-deepseek","model":"deepseek-flash",
 "model_ref":"Cherry-deepseek/deepseek-v4-flash","base_url":"https://api.deepseek.com/v1",
 "skipped":false}
```

回落分支样例（`skipped=true`, `provider=null`, `model_ref=null`）由
`test_build_runner_falls_back_to_from_env_without_contract` 钉死。

## 6. 残余 / 风险

1. **未真调 provider**：按边界不调真实 provider、不用真实 key。契约 base 仅被解析；
   `GET /v1/models` 200 由 lead 侧既有实测提供，本叶未复调。
2. **`deepseek-v4-pro`**：契约 models 只映射 `deepseek-v4-flash`；既有 `session/test_a1_model.py`
   的 `_MODEL = {"provider":"deepseek","model_id":"deepseek-v4-pro"}` 是**会话元数据测试输入**、
   不触 provider（runner 不消费该字段），本叶未改。
3. **启动日志走 stderr**：`pool._await_ready()` 只读 stdout 首行 ready 协议
   （`aep/pool.py:474-504`），故启动日志必须走 stderr；已按此实现，e2e 真分片回归通过。
4. **契约路径由 env 提供**（`EUREKA_PROVIDER_CONTRACT`）：本叶未改 lead 的 dev 实例 env；
   端到端接入需 lead 在 prokaryon 实例注入该 env（+ 可选 `EUREKA_MODEL_REF`）。
5. **fail-closed 边界**：契约不可读/非法即抛 `ProviderContractError`，启动会显式失败；
   不静默回落 env（避免「看起来跑起来、实则调错 base」）。
