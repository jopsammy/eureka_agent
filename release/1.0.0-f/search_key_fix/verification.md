# 搜索 Key 修复叶取证汇总（1.0.0-f / search_key_fix）

## 目标
修复 1.0.0-e 实机反馈：模型服务已配置有效 DeepSeek Key，但 `search.provider=deepseek` 时稳定失败
`search_provider_unavailable`（`deepseek_api_key_missing`），且无免费搜索回退。

## 测试证据

### 1. Python 内核单测（websearch / webfetch）
- 命令：`python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q --color=no`（`PYTHONUTF8=1`，workdir=`D:\eureka_agent`）
- 结果：**83 passed, 0 failed**，rc=0
- 原始输出：`pytest_web_tools.txt`

覆盖点：
- `_provider_keys_overlay()` 候选：显式 `EUREKA_PROVIDER_KEYS_PATH` → `<EUREKA_USER_DATA_DIR>/eureka/provider/provider_keys.json` → `<tmp>/eureka-provider-keys-<tag>.json`；显式不存在/坏 JSON 不放弃后续候选；先读有效 JSON object 返回；坏 JSON fail-open。
- provider contract（`EUREKA_PROVIDER_CONTRACT` 或 userData 默认）缺少/坏 JSON fail-open。
- contract 自定义 id + `base_url=https://api.deepseek.com/v1` + `api_key_env=EUREKA_PKEY_CUSTOM` + overlay key → 请求 `https://api.deepseek.com/v1/tools/search`，Authorization 来自该 key。
- base_url 带/不带 `/v1`、带尾斜杠与 env override 均规范化为单一 `/v1/tools/search`（不重复 `/v1/v1`）。
- 显式 `deepseek` 无 key → 透明回退 `free`（按 session 选 `exa`/`parallel`），`ok=true`、`content.fallback={"from":"deepseek","reason":"deepseek_api_key_missing"}`、`content.provider` 为实际 `exa`/`parallel`、免费请求无 `Authorization`。
- 有合法 key 时仍走 `deepseek`，`content` 无 `fallback`。
- `webfetch` deepseek 共用同一 contract/overlay key 解析，请求 `https://api.deepseek.com/v1/tools/fetch`。
- 原有 free/deepseek/MCP/webfetch 语义回归通过。

### 2. TypeScript 主进程单测
- 命令：`npx vitest run --project main src/main/services/agents/services/__tests__/prokaryonProviderContract.test.ts src/main/services/agents/services/__tests__/EurekaAgentService.prokaryonProviderId.test.ts src/main/services/agents/services/__tests__/EurekaAgentService.perfProviderConfig.test.ts`（workdir=`D:\eureka_agent\cherry-studio-v1.9`）
- 结果：**3 files passed, 70 tests passed**，rc=0
- 原始输出：`vitest_provider_contract.txt`
- `prokaryonProviderContract.test.ts`：56 passed（含新增 `isDeepSeekSearchProvider` 匹配矩阵 + `syncProkaryonSearchProviderKeys` 多 provider 同步/幂等/跳过/无 key 泄漏）。

覆盖点：
- `isDeepSeekSearchProvider`：id `deepseek`（大小写不敏感）、`api.deepseek.com`、`*.deepseek.com`、自定义 id + 官方 host → 匹配；minimax / opencode-go / `notdeepseek.example.com` / `deepseek.com.evil.example` / 非 URL → 不匹配。
- 同步多 provider：原生 id `deepseek` + 自定义 id `custom`（host 官方）→ keys 文件同时含 `DEEPSEEK_API_KEY` 与 `EUREKA_PKEY_CUSTOM`，契约写入两 provider 条目；opencode-go / minimax 不写入；返回值/日志/契约不含密钥；二次调用幂等 `changed=false` 不写盘。
- 无 key / 无效 URL 跳过并结构化记录 `skippedProviderIds`；仅非官方 provider → matched 空、不写盘。
- 首个 model id 作为 modelId，无模型回退 `deepseek-flash`。
- `EurekaAgentService.prokaryonProviderId`（2）与 `perfProviderConfig`（12）回归通过（含 mock 补齐新导出）。

### 3. TypeScript 类型检查（参考）
- 命令：`npx tsgo --noEmit -p tsconfig.node.json --composite false`（workdir=`D:\eureka_agent\cherry-studio-v1.9`）
- 结果：rc=2，存在仓库既有无关错误（sessions.ts / BridgeProcessManager tests / SessionService / idePanelIpc 等）；
- 过滤我方改动文件（`prokaryonProviderContract.ts`、`EurekaAgentService.ts`、对应测试）→ **零错误**。

## 未验证 / 残余
- 未使用真实 DeepSeek Key 做联网搜索/抓取（单测网络全部 mock，遵守不读取真实密钥纪律）。
- 未启动 dev / 未重新打包 / 未改 dist、resources、UI、locale、版本号。
- 实际打包运行态 key 文件路径（`EUREKA_USER_DATA_DIR` / `EUREKA_PROVIDER_KEYS_PATH`）由既有打包注入覆盖，本轮未在打包应用内实机复测。
- 本叶不宣称整体发布闭合。

## 续接修复（多官方 DeepSeek 条目同时存在时的凭证选择）
- 缺口：contract 同时存在默认 `deepseek` 条目（key 未同步/缺失）与自定义官方 DeepSeek 条目（base_url `api.deepseek.com`、`api_key_env=EUREKA_PKEY_MY_DS`、overlay 有 key）时，旧逻辑直接取默认条目 → 误报 `deepseek_api_key_missing`。
- 修复：`builtin_tools.py` 新增 `_deepseek_contract_entries()`（id 小写 `deepseek` 优先 + 其余 `_is_deepseek_base_url(base_url)` 条目，保序去重）与 `_deepseek_credentials()`（遍历条目按 `api_key_env` 经 env→overlay 找首个有 key 的条目并取其 base_url；都无则回退 env/overlay `DEEPSEEK_API_KEY`/`EUREKA_DEEPSEEK_API_KEY` 与 env/首条目/默认 base）。`_deepseek_api_key()` / `_deepseek_base_url()` 保持签名并共享该解析；env base override 仍优先对 base。
- 新增用例：`test_deepseek_contract_prefers_entry_with_key_over_default`（websearch + webfetch 均选自定义条目 key/base，不回退）。
- 重跑命令：`python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q --color=no`（`PYTHONUTF8=1`）
- 结果：**84 passed, 0 failed**，rc=0（更新 `pytest_web_tools.txt`）。
- 未改其它文件（TS 未动）；仍未真实联网测试 DeepSeek Key。
