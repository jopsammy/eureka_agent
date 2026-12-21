# dev-30 MDLT 事故现场 只读侦察摘要

> 只读侦察，未注入、未改 UI/配置、未杀进程、未重启实例。证据：`recon.json`（本目录）。

## 结论

**verdict = BLOCKED**（前置不满足；不得据此判产品红/绿）

**定性：配置/前置问题，不是注入问题。**

blocked_reasons：
- Agent API 端口错位：渲染层/getStatus/持久化均为 23363（未监听），实际监听 23334 -> AgentApiClient Network Error（配置/前置问题）
- 当前路由 #/ 而非 #/agents（route_ok=false）
- eureka/Madoka 关闭：settings.madokaEnabled=false（eureka_on=false），eureka 场景不可启动
- 未注入：在前置未满足时注入会把配置问题误判为注入问题（本叶未注入）

## 前置条件

| 项 | 值 |
|---|---|
| cdp_ok | True |
| agent_api_ok | True |
| provider_ok | True |
| model_ok | True |
| eureka_on | False |
| textarea_visible | True |
| route_ok | False |
| onboarding_ok | True |

## 关键现场

- 页面：http://127.0.0.1:5203/#/（title=Eureka Agent）
- hash route：`#/`；route_is_agents=False；onboarding-completed=True
- textarea：count=2 visible=1；发送按钮：[{'text': '发送', 'disabled': False, 'visible': True}]
- 顶部按钮含：首页 / Eureka / 助手 / 话题 / 添加助手 / `Qwen | CherryAI`
- eureka/Madoka：settings.madokaEnabled=False -> eureka_on=False
- store runtime.apiServerActualPort=23363；running=True
- settings.apiServer：{'port': 23363, 'host': '127.0.0.1', 'enabled': True, 'apiKey_present': True, 'apiKey_len': 42}

## 端口错位（AgentApiClient Network Error 直接原因）

| 观测 | 值 |
|---|---|
| 渲染层 apiServerActualPort | 23363 |
| 主进程 getStatus.config_port | 23363 |
| 持久化 settings.apiServer.port | 23363 |
| 23334 监听 | True |
| 23363 监听 | False |
| 23333 监听（被其他 Cherry Studio 进程占用） | True |

- `http://127.0.0.1:23334/health` -> 200；`/v1/agents` -> 200（含 eureka agent）
- `http://127.0.0.1:23363/v1/agents` -> ConnectionRefused

## 配置（presence only，不含密钥值）

- user opencode：`C:\Users\jopsa\.config\opencode\opencode.json`；provider=**Cherry-deepseek**；model="model": "Cherry-deepseek/deepseek-flash"；apiKey present=True
- project opencode：keys=['$schema', 'instructions', 'snapshot']；has_provider=False
- agents.db：`D:\eureka_agent\test_reports\instances\dev-30\userData\Data\agents.db`；agents_count=3；eureka agent=[{'id': 'agent_1786455138768_4d2dad0c', 'name': 'eureka', 'type': 'eureka', 'model': 'deepseek:deepseek-flash'}]
- api-server 缓存：port=23363；key present=True
- provider 备注：ProviderFactory 'Provider ID not found: cherryai, using as-is' 为 fallback 告警；cherryai 是系统 provider（config/providers.ts 已注册），非阻断。

## 日志证据（脱敏，最近 20 条）

- 07:17:22 [INFO] (+12411.6s) [dev] [36m07:17:22.056[0m [1m[33m<WARN>[0m[0m [[4mmainWindow[0m::[4mProviderFactory[0m] Provider ID not found in registered extensions, using as-is {
- 07:17:22 [INFO] (+12411.7s) [dev] [36m07:17:22.060[0m [1m[33m<WARN>[0m[0m [[4mmainWindow[0m::[4mProviderFactory[0m] Provider ID not found in registered extensions, using as-is {
- 07:17:27 [INFO] (+12416.6s) [dev] [36m07:17:27.103[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:17:34 [INFO] (+12423.8s) [dev] [36m07:17:34.351[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:17:39 [INFO] (+12428.6s) [dev] [36m07:17:39.153[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:18:06 [INFO] (+12455.6s) [dev] [36m07:18:06.191[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:18:21 [INFO] (+12470.9s) [dev] [36m07:18:21.406[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:19:03 [INFO] (+12512.7s) [dev] [36m07:19:03.231[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:20:03 [INFO] (+12572.9s) [dev] [36m07:20:03.448[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:20:37 [INFO] (+12606.7s) [dev] [36m07:20:37.260[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:20:49 [INFO] (+12618.8s) [dev] [36m07:20:49.303[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:21:06 [INFO] (+12635.8s) [dev] [36m07:21:06.342[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:21:53 [INFO] (+12682.9s) [dev] [36m07:21:53.414[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:22:05 [INFO] (+12694.7s) [dev] [36m07:22:05.289[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:23:00 [INFO] (+12750.0s) [dev] [36m07:23:00.509[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:23:30 [INFO] (+12779.9s) [dev] [36m07:23:30.462[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:25:22 [INFO] (+12892.0s) [dev] [36m07:25:22.528[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:25:29 [INFO] (+12898.5s) [dev] [36m07:25:29.069[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:25:41 [INFO] (+12910.6s) [dev] [36m07:25:41.113[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error
- 07:25:53 [INFO] (+12922.6s) [dev] [36m07:25:53.151[0m [1m[31m<ERROR>[0m[0m [[4mmainWindow[0m::[4mAgentApiClient[0m] Failed to list agents. Error: Network Error

## 卡死归因判断

卡死归因判定：**配置/前置问题，不是注入问题**。证据：① Agent API 实际监听 23334，/health 与 /v1/agents 均 200，eureka agent 存在；② 但渲染层 runtime.apiServerActualPort=23363、主进程 getStatus.config_port=23363、持久化 settings.apiServer.port=23363，而 23363 未监听 -> AgentApiClient 连 23363 被拒 -> 日志反复 'Network Error' / 'Failed to list agents'；③ 当前页面为 #/ 而非 #/agents；④ window.store.settings.madokaEnabled=false（eureka/Madoka 关闭）；⑤ 可见 textarea=1、发送按钮 enabled、onboarding-completed 存在，说明注入面本身在，但 eureka 场景的前置未满足。结论 BLOCKED 仅表示前置不满足，不据此判产品红/绿。

## 最小修复建议（不执行，供主线程决策）

- 端口对齐（首选）：让渲染层 runtime.apiServerActualPort 与主进程 getStatus.config_port 取实际绑定口 23334；或把实例 api-server 配置改回空闲口并受控重启（重启归主线程，本叶未执行）。
- 修复 spectrum 种子口与 launcher 等待口不一致：日志显示 seeded port=23363、launcher 等 23363/23364 超时 180s，而 app 实际绑 23334。
- 先开 Eureka/Madoka（settings.madokaEnabled=true）并进入 #/agents，再评估注入面；该操作属配置/UI 变更，本叶未执行。
- provider 告警 `Provider ID not found: cherryai` 为 ProviderFactory fallback（系统 provider 已注册），非阻断；为稳妥可把模型选择从 CherryAI 切到已配置 provider。
- 上一叶 420s 轮询超 §4.16 单次 ≤5min：后续探针须内建 deadline 且先验配置（agent_api_ok / route_ok / eureka_on），不得先注入后查配置。

## 器械自检

- CDP：`connect_over_cdp(9363)` ok；target=page `http://127.0.0.1:5203/#/`；evaluate ok；timeOrigin=1793747791883.1
- 端口 owner：vite 5203=node 25100；api 23334=electron 10480；cdp 9363=electron 10480；23333=另一 Cherry Studio 进程 26436
- 45s DEADLINE + watchdog 已内建；每次 evaluate 受 5s 默认超时与 45s 硬止损约束；未无界轮询
- 完整自检 JSON 见 `recon.json.selfcheck`
