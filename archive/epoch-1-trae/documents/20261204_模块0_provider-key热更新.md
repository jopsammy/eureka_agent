---
timestamp: "2026-12-04 18:10:00"
issue_id: "模块0-20261204-03"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/provider_runner_pool.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/router.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/prokaryonProviderContract.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/kernelCredentialErrors.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/start_dev.py"
affected_modules: ["模块0", "模块i_EurekaProkaryon", "cherry-studio"]
---

# provider key 热更新（H1）与 model_credential_missing 明确呈现（B）

## 第一章：问题分析

### 现象
用户手工配置 deepseek provider 后：chatbox 正常，eureka 失败并提示「等待内核超时」。
改设置（新 provider / 新 key / 改 key）后必须能**下一次发消息即生效**，不重启核 / app。

### 根因（前序档已实证，本档为根因修复）
1. electron 主进程 env 有 `DEEPSEEK_API_KEY`，但 prokaryon 核进程 env 没有（核是旧链路提前起的 stale 进程）。
2. 核 `provider_runner_pool._runner_for` 用 `env.get(spec.api_key_env)` 取 key = 空 →
   `ModelBlockedError('model_credential_missing')` → terminal failed。
3. app 侧超时路径（`eurekaBridgeRequest` 的 `Eureka kernel request timeout` / 回合等待看门狗）
   未从 terminal 提取 `error_code`，把失败呈现为超时，用户看不到「凭据缺失」。
4. 远端带 key provider 在 `prokaryonProviderContract` 中被 `remote_keyed_requires_env_injection`
   直接跳过——即使 app 有 key，核也拿不到。

### 影响范围
- eureka 态所有需要 API Key 的远端 provider（含 deepseek）。
- 用户在设置里改 key / 新增 provider 后，必须重启核才可能生效（旧实现）。

## 第二章：修复方案

### H1：key 覆盖文件热读（核侧）
- 路径：`<tempdir>/eureka-provider-keys-<tag>.json`，`tag = EUREKA_INSTANCE_TAG || 'default'`；
  核可用 `EUREKA_PROVIDER_KEYS_PATH` 覆盖。
- 内容：`{"<api_key_env>":"<key>", ...}`（如 `{"DEEPSEEK_API_KEY":"sk-..."}`）。
- `ProviderRunnerPool.__init__` 解析路径；`_stat_signature()` 纳入 key 文件 `(mtime_ns,size)`；
  签名变化复用既有 `_runners={}` 逻辑重建 runner。
- `_current_env()` = env 基底 + key 文件 overlay（mtime 缓存，变化才重读）。
- key 文件缺失 / 坏 JSON / IO 异常 → fail-open：忽略 overlay，不抛、不打印。
- **绝不打印 / 记录 key 值**。

### H1：app 写 key 覆盖文件
- `prokaryonProviderContract.ts`：远端带 key provider 不再跳过；非本地 provider 赋
  `api_key_env = EUREKA_PKEY_<sanitized id>`（`deepseek` 兼容保留 `DEEPSEEK_API_KEY`）；
  本地 / keyless 仍 `EUREKA_LOCAL_API_KEY`（dummy）。
- 新增 `syncProkaryonProviderKeys`：读现有 key 文件 → 合并本 provider 的 env→key →
  变化才原子写（tmp+rename）；幂等；异常不抛；不打印 key。
- `EurekaAgentService.syncKernelProvider`（prokaryon 分支）在写契约后调用 keys 写入
  （每次 invoke 都跑，因此改 key 后下一回合即热生效）。

### H1：路径一致性（tag 被消毒的补偿）
- 核进程经 guardian 拉起时 `EUREKA_INSTANCE_TAG` 会被消毒剔除，仅凭 tag 会回落
  `default`，与 electron 的 `dev-default` 不匹配。`start_dev.py` 的
  `build_prokaryon_kernel_env` 追加 `EUREKA_PROVIDER_KEYS_PATH`（按同一 tag 解析绝对路径）。

### B：错误映射
- 新增纯函数 `mapKernelTerminalFailure(error_code)`：`model_credential_missing` → 明确中文提示。
- `EurekaAgentService.subscribeTurn`：terminal 事件若带 `error_code=model_credential_missing`，
  以明确错误 reject（不再静默 resolve / 不伪装超时）。
- 超时兜底：回合等待路径在报超时前查询 `/api/session/:id/state`；核侧 terminal failed 时
  优先呈现模型失败 / 凭据缺失，而非「内核请求超时」。
- 核 `/state` 帧新增 additive 字段 `terminal_error_code`（execution + router），
  供超时兜底精确读取；不改既有字段语义。

### 与既有契约/边界
- 不修改 `public/**`、`.eureka/**`、`provider_contract.json` 静态本体（由 app 运行时写）。
- key 只存在覆盖文件与进程 env，不写日志、不入契约。

### 风险评估
- key 文件读失败 fail-open 到 env 原值，不新增失败模式。
- key 文件写失败仅 WARN，不阻断 invoke（核侧仍报可诊断错误）。
- `/state` 新增字段为 additive；旧消费者忽略。
- 多 provider 共享 key 文件：读-合并-原子写；单实例为主，登记并发残余。

## 第三章：实现步骤
- [ ] 核 `provider_runner_pool.py`：keys_path / `_stat_signature` / `_current_env` overlay / 缓存。
- [ ] 核 `execution.py` + `router.py`：`terminal_error_code` additive 投影。
- [ ] app `prokaryonProviderContract.ts`：远端不跳过 + key env 命名 + key 文件同步。
- [ ] app `kernelCredentialErrors.ts`：错误映射纯函数。
- [ ] app `EurekaAgentService.ts`：sync 接线 + terminal 错误 settleReject + 超时前查 state。
- [ ] `start_dev.py`：`EUREKA_PROVIDER_KEYS_PATH` 透传（与默认路径同源）。
- [ ] 单测：核热读/签名/overlay；app 写文件/幂等/远端不跳过/错误映射。
- [ ] typecheck + 既有相关测试。
- [ ] 红先证两跑：key 变化前 RED（缺钥）→ 写新 key 后 GREEN（下次 resolve 用新 key）。

## 第四章：预期效果 / 验证 / 回退

### 验证方式
- 红先证（核，可复算）：
  1. 建立契约 `api_key_env=DEEPSEEK_API_KEY`，pool env 不含该 key、key 文件不存在 → resolve 抛
     `model_credential_missing`（RED）。
  2. 写 `<keys>` `{"DEEPSEEK_API_KEY":"sk-new"}`（不改契约、不重启 pool）→ 下一次 resolve
     runner 使用 `sk-new`（GREEN）。
  3. 改 key 文件为 `sk-rotated` → 下一次 resolve 使用 `sk-rotated`（再次 GREEN，幂等签名重建）。
- 新 provider：只改契约文件 mtime（+ key 覆盖）→ 下一次 resolve 能解析。
- 单测 + typecheck；`grep` 证据确认日志/状态不含 key 值。

### 回滚方案
- 核：删除 keys_path / overlay 逻辑，恢复 `_runner_for` 仅 env。
- app：删除 `syncProkaryonProviderKeys` 调用与 `kernelCredentialErrors`，恢复远端跳过。
- start_dev：删除 `EUREKA_PROVIDER_KEYS_PATH` 注入。
- `/state` 字段为 additive，可保留（不影响回滚）。

### 实现结果

#### H1 核侧（key 覆盖文件热读）
- `modules/模块i_EurekaProkaryon/session/provider_runner_pool.py`
  - `provider_keys_path()`（:79）：`EUREKA_PROVIDER_KEYS_PATH` 覆盖；否则
    `<tempfile.gettempdir()>/eureka-provider-keys-<tag>.json`（tag = `EUREKA_INSTANCE_TAG || 'default'`）。
  - `__init__`（:201）解析 `keys_path`；`_key_file_signature()`（:206）/`_keys_overlay_cached()`
    （:214）按 `(mtime_ns,size)` 缓存读取；坏 JSON / 缺失 / IO 异常 fail-open。
  - `_current_env()`（:234）= env 基底 + key overlay；`_stat_signature()`（:241）纳入 key 文件签名
    ⇒ 文件变化即 `_runners={}` 重建 runner。
- key 只在内存 overlay 使用；未新增任何 key 日志/状态输出。

#### H1 app 侧（写 key 覆盖文件）
- `cherry-studio-v1.9/src/main/services/agents/services/prokaryonProviderContract.ts`
  - `sanitizeProviderKeyEnvSuffix`（:68）/`resolveProviderKeyEnv`（:81）：`deepseek` →
    `DEEPSEEK_API_KEY`；其余 → `EUREKA_PKEY_<sanitized id>`。
  - `resolveProkaryonProviderKeysPath`（:87）：与核侧同口径。
  - `buildProkaryonProviderEntry`（:121；`api_key_env` 决策 :146-147）：远端带 key 不再跳过，赋专属 `api_key_env`；
    本地 / ollama / keyless → `EUREKA_LOCAL_API_KEY`。
  - `syncProkaryonProviderKeys`（:316）：读-合并-原子写（tmp+rename）、幂等、
    keyless 删除 stale；异常不抛；不打印 key。
- `EurekaAgentService.ts:1893` `syncKernelProvider` prokaryon 分支调用 keys 同步
  （每次 invoke 都跑 ⇒ 改 key 后下一回合热生效）。

#### H1 路径一致性
- `start_dev.py:2272` `build_prokaryon_kernel_env` 追加 `EUREKA_PROVIDER_KEYS_PATH`
  绝对路径（按同一实例 tag）；`:1773/:1775` `_build_kernel_guard_args` 经 guard `--env`
  显式下发，补偿 guardian 消毒剔除 `EUREKA_INSTANCE_TAG`。

#### B 错误映射
- 新增 `kernelCredentialErrors.ts`：`mapKernelTerminalFailure`（`model_credential_missing`
  → 「模型凭据缺失：请在设置中配置该 provider 的 API Key 后重试」）。
- `EurekaAgentService.subscribeTurn`（:2243；`terminalErrorCodeOf` :4833）terminal 事件命中凭据缺失 → `settleReject`
  （不再静默 resolve / 不伪装超时）；`terminalErrorCodeOf` 同时读原生 `data.error_code`
  与 compat `data.terminal.error_code`。
- `EurekaAgentService` 超时兜底（:1620 / :1638）：报超时前查 `/state`，优先读取
  `terminal_error_code` / `terminal_reason=failed` 并呈现明确失败。
- 核 `/state` additive 字段 `terminal_error_code`：`execution.py`（:462/:520/:975/:1720/:3163）
  + `router.py`（SessionMeta :165、frame :194、_sync :573、发报 :1409/:1448/:1500/:2078/:2409）。

#### 验证
- 核单测（`python -m pytest`）：
  - `test_provider_runner_pool.py` **18 passed**（含新增 RED→GREEN 热 key：缺钥 RED →
    写 key → 下次 resolve GREEN → 轮换 key 再 GREEN；overlay 覆盖 env；坏 JSON/缺失 fail-open；
    key 不进 status）。
  - 回归：`test_execution.py test_cancel.py test_run_revival.py test_terminal_route.py
    test_tx7_consumer_contract.py` **41 passed**；
    `test_a1_model.py test_provider_contract.py test_healthz_counters.py` **64 passed**；
    `test_f701a_lease_heartbeat.py test_f701a_lease_hardening.py test_tx5_replay.py`
    **12 passed, 1 skipped**。
- app 单测（`vitest --project main`）：`prokaryonProviderContract.test.ts` +
  `kernelCredentialErrors.test.ts` + `EurekaAgentService.perfProviderConfig.test.ts`
  **40 passed**。
- typecheck：`pnpm typecheck:node` 仅剩既有无关错误 `idepanel/traceAggregator.ts:308`
  （非本档改动）；本档改动文件 0 错误。
- eslint：本档 5 个 TS 文件 `--no-cache --fix` 后 **0 error**。
- 可复算 RED/GREEN 命令：
  `cd modules/模块i_EurekaProkaryon/session; python -m pytest test_provider_runner_pool.py -q -k key_file`
- key 不打印证据：`prokaryonProviderContract.ts` 全部 `log.warn` 仅含 `keysPath`/`error`；
  `syncProkaryonProviderKeys` 返回值不含 key；核 `status()` 不含 key（单测断言 `SECRET not in status_text`）。

#### 关键路径与格式（供主线程验证）
- 默认路径：`<tempdir>/eureka-provider-keys-<tag>.json`；本机 dev 实测
  `<EUREKA_INSTANCE_TAG>=dev-default` →
  `C:\Users\jopsa\AppData\Local\Temp\eureka-provider-keys-dev-default.json`。
- 格式：`{"<api_key_env>":"<key>", ...}`，例如
  `{"DEEPSEEK_API_KEY":"sk-...","EUREKA_PKEY_CUSTOM":"..."}`。
- 核可用 `EUREKA_PROVIDER_KEYS_PATH` 覆盖；dev 由 `start_dev.py` 透传同一路径。

#### 独立复核台账
| 节点 | subagent_type | task_id | 结论 |
|---|---|---|---|
| 独立只读复核（H1 热读 RED/GREEN + key 不泄漏 + 文档一致性） | general | `ses_dbf7fc1b0ffebDhBuLpAJbiLNo` | 成立；未发现 key 泄漏或逻辑缺陷 |

#### 未闭合项 / 残余
- readmodel（rm_session/rm_terminal）未投影 `error_code`：核内存态 `/state` 有
  `terminal_error_code`；仅在「meta 被淘汰 + readmodel durable 读路径」时退化为
  `terminal_reason=failed` 的通用文案（不新增误报，登记）。
- 多 provider 共享 key 文件为读-合并-原子写；极端并发（多实例同 tag）仍可能后写覆盖，
  沿用既有契约同步的过渡单写者边界，登记。
- 需主线程受控重启核 / app 后做 live 复验（本档未重启在线核、未动用户 app）。

#### 主线程 live 复验（2026-12-04 18:20，H1 热读）
- 构建：`electron-vite build` rc=0，`out/main/index.js` 含 `syncProkaryonProviderKeys` / `mapKernelTerminalFailure` / `resolveProviderKeyEnv`。
- 隔离 live（不经 guardian，直起 `session/server.py` @23399，临时 DB；核 env **无** `DEEPSEEK_API_KEY`，key 仅来自 `EUREKA_PROVIDER_KEYS_PATH`）：
  - S1 文件真实 key → `run_completed`/http200；
  - S2 文件改 bogus（不改 env/契约/不重启）→ `model_http_550`（每次重读、非缓存）；
  - S3 恢复真实 key → 再次 `run_completed`/http200。
  - 证据 `test_reports/local_sidecar_fix/20261204_172500_providerkey/hot_key_result.json`；verdict=`PASS`。
- 结论：**核侧 key 热读成立**；改 key/新 provider 在核下次请求即生效。
- 待激活：运行中的 `dev-268`（核 4416 / electron 27088 均为 17:39–17:40 启动，早于本档 17:48/构建 18:08）仍是旧代码；需**一次性重启 dev-268** 加载新代码，之后改设置即热生效（无需再重启）。
- 任务台账：实施叶 `ses_dbf938dd1ffeQyzoEkUU335dYC`；独立复核 `ses_dbf7fc1b0ffebDhBuLpAJbiLNo`。
