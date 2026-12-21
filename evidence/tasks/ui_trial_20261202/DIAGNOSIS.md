# dev-231 UI 试用问题诊断（只读取证）

- 日期：2026-12-02
- 实例：dev-231（offset 231）
- 端口：vite/render 5404、CDP 9564、API Server 23564、共享核 23336、桥 8770
- 证据目录：`test_reports/ui_trial_20261202/`
- 角色：只读诊断叶（未改源码/配置、未写 current-note、未杀进程；CDP 连接用完即关）

---

## 1. GET /agents 403 根因：首启 apiKey 分叉（renderer store ≠ 主进程 config cache）

### 证据

| 来源 | apiKey 长度 | sha256 前16 | port |
|---|---|---|---|
| renderer `persist:cherry-studio` → `settings.apiServer.apiKey` | 42 | `56d8d60c07c73ac3` | 23333（持久化期望口） |
| 主进程 `userData/api-server-config-cache.json` | 42 | `72620ea4c35ee297` | 23564（真实口） |

- 两 key 长度相同（42 = `cs-sk-` + uuid36）但 **sha256 不同 ⇒ 内容不同**（未打印明文）。
- 服务端鉴权实现：`cherry-studio-v1.9/src/main/apiServer/middleware/auth.ts:24` `await config.get()`；
  `config.get()` 读的是主进程内存/磁盘缓存（`apiServer/config.ts:50-70,200-208`），即 **cache 中的 key 才是服务端认的 key**。
- renderer 取 key 处：`src/renderer/src/hooks/agents/useAgentClient.ts:9-22`
  → `const { apiKey } = apiServer`（来源 `useSettings()` = 持久化 store），`Authorization: Bearer ${apiKey}`。
  `resolveAgentBaseURL(apiServer, actualPort)` 用 `runtime.apiServerActualPort` 修正了端口（故打到 23564 正确口），
  但 **key 仍用 renderer 持久化值** → 与 cache key 不一致 → 403。
- 直打验证（端口 23564）：
  - 携带 **cache key**：`GET /v1/agents -> 200`，`GET /v1/models?limit=1 -> 200`
  - 携带 **renderer store key**（在页面内 fetch，不回显明文）：`GET /v1/agents -> 403 {"error":"Forbidden"}`，`/v1/models -> 403`
  - 证据：`evidence_fetch_renderer_key_v1.json`、`evidence_store.json`

### 分叉形成链（有日志佐证）

- `detached_child.out.log` 13:53:28：`[ApiServerConfig] Redux store not ready, using cached/default config { source: 'defaults' }`
  → 主进程在 renderer store 未就绪时先自生成了 fallback key。
- 13:54:15：`[ApiServerConfig] Spectrum instance first boot: seeded apiServer defaults { port: 23564 }`
  → 主进程 `config.load` 走 `isUnconfiguredSpectrumStore` 分支，`settings/setApiServerApiKey` dispatch 回 store 并写 cache。
- `api-server-config-cache.json` mtime = 13:54:15（只写了一次）。
- 现状：cache = key A，renderer 持久化 = key B（不同）。
  **最可能机制**：主进程在 renderer redux-persist rehydrate 完成前 dispatch 了 `setApiServerApiKey`，随后 REHYDRATE 用旧值覆盖（`config.ts:120-184` 未 await renderer rehydrate；`init.ts:49-71` 对 seed 才做了 await bootstrapped 防护）。
  精确覆盖时序未取得直接日志 → 该「被 REHYDRATE 覆盖」为 **高概率推断**（非已证实事实）。

### 结论

**是「首启 key 分叉 / 主渲染 store 与主进程 config 不一致」**。服务端以 cache key 为准，renderer 用持久化 store 的旧 key → 所有 AgentApiClient 请求 403。属全局性（/agents、/models 等全部受影响），不是单个端点问题。

### 修复层建议（三选一，按侵入性递增）

1. **renderer 取 key 处（最小改动）**：`useAgentClient` 不再用 `useSettings().apiServer.apiKey`，改从主进程权威配置取（新增/复用 IPC，如 `ApiServer_GetConfig` 返回包含 apiKey 的当前配置）；或 `useApiServer` 暴露主进程真值。单一真相源 = 主进程 config。
2. **config.load 播种时序**：主进程 `setApiServerApiKey` dispatch 前确保 renderer redux-persist 已 bootstrapped（对齐 `init.ts` 对 seed 的 await 模式），避免被 REHYDRATE 覆盖。
3. **启动 reconcile（兜底）**：PersistGate rehydrate 完成后，做一次 `store.apiKey vs main config.apiKey` 对账，不一致以主进程为准回写 store（幂等）。

风险：改 renderer 取 key 需确认 IPC 不把 key 暴露到不该到的渲染上下文（当前 webSecurity 已禁、本就同机）；方案 2/3 需小心避免与多实例端口顺延写穿逻辑（`config.ts:214-226` E34 语义）冲突。

---

## 2. 「本地降级模型（未知）」+ 发消息 401：模型选择错 + provider seed 未生效

### 证据

- 横幅显隐判据：`useLocalModelFallback.ts:93-94` `visible = !isStandardProviderConfigured(providers)`；
  `isStandardProviderConfigured` 要求「enabled + 有非空 apiKey（或 ollama）」（`localModelProvider.ts:32-42`）。
- 运行时 store：`llm_enabledProviderCount = 1`（仅 `cherryin` enabled，apiKey 长度 0）；`deepseek` enabled=false、apiKey 长度 0；
  `defaultModel = cherryai:qwen`（Qwen | CherryAI）。→ 无标准 provider ⇒ 横幅显示。
- 横幅 mode=`unknown`：本地降级模型 status 为空/未运行（`mapBackendToMode(undefined)='unknown'`）。
- 默认模型来自出厂缺省：`config/models/default.ts:3-8` `qwenModel = {id:'qwen', provider:'cherryai'}`；
  `config/providers.ts:70-79` `CHERRYAI_PROVIDER.apiKey=''`。默认助手 `assistant.model = null`（CDP 查得），回落到 `llm.defaultModel` ⇒ Qwen|CherryAI，无 key ⇒ provider 401「API Key 无效」。
- deepseek provider 存在但为 **出厂空壳**：`providers.ts:158-168` enabled=false、apiKey=''，models=`SYSTEM_MODELS.deepseek`=`deepseek-v4-flash / deepseek-v4-pro`（`default.ts:419-432`）——与运行时 store 完全一致。
- **seed 未生效的关键反证**：`start_dev.py:2065-2143` 的 seed 会把 deepseek provider 写成带 key、models=`[deepseek-flash]`，并把 defaultModel 设为 `deepseek-flash`。
  日志显示 seed 已写（13:52:33 `providers=deepseek ... target_model=deepseek-flash has_key=true`）并已被主进程读取删除（13:54:10）。
  但运行时 store 的 deepseek 是「enabled=false + 空 key + v4 型号」且 defaultModel 仍是 qwen → **seed 内容没有落到 renderer store**。
- seed 未生效的直接原因：**UNDECIDABLE**（无成功/失败日志；renderer info 级日志不回传主进程）。
  候选：① 与 apiKey 同类 REHYDRATE 覆盖；② 首启 Redux 未就绪竞态（13:53:28 “Redux store not ready / Timeout waiting for Redux store”）；③ seed 消费后 renderer 全量 reload 导致后续 init 读到空 seed。

### 结论

chatbox 不可用 = **两者叠加，主因是 provider seed 未生效**：
- 默认模型指向无 key 的 CherryAI（出厂缺省）→ 401；
- 本应提供 deepseek key 的 seed 未落 store → 没有可用的标准 provider。
不是「仅模型选择错」——即便手动换模型，deepseek 也无 key。ModelFallbackBanner 只是「无标准 provider」的正确提示。

### 修复层建议

- 保证 seed 在 rehydrate 之后应用且不被覆盖（同 §1 时序问题）；对 seed 应用结果做可观测（成功/失败都落主进程日志）。
- 无可用标准 provider 时，不应把 defaultModel 静默停在无 key 的 `cherryai:qwen`；至少 UI 明确「未配置可用模型」并阻断发送，给出配置入口。

---

## 3. eureka engage 失败点：ensureModels 的 getModels 403（同 §1 key 分叉）

### 证据（真实 CDP 点击 `[data-madoka-switch] [role=switch]`）

- 点击前 `phase=idle, state=chatbox`；点击后相位序列：`engaging → error → idle`（`evidence_engage_click.json` `phases`）。
- Toast 文本（页面 DOM）：`Eureka Agent 启动失败: Failed to get models.`
- renderer console：`[AgentApiClient] Failed to get models. AxiosError: status code 403`
  → `[EurekaEngage] Eureka engage failed`
- 主进程日志（点击时刻 16:43:14）：
  - `API request completed { method: 'GET', path: '/models', statusCode: 403 }`
  - `[mainWindow::AgentApiClient] Failed to get models.`
  - `[mainWindow::EurekaEngage] Eureka engage failed { error: Error: Failed to get models. }`
  - 证据：`engage_tail.log`（从 `log_offset.txt` 偏移起的追加行）
- engage 链 `useEurekaEngage.ts:118-143`：
  0 `system.getGitBashPathInfo` ✓ → 0.5 `kernel.ensureReady` ✓（日志 `kernel backend=prokaryon — skip opencode kernel spawn/...`）
  → 1 `ensureApiServer` ✓ → **2 `ensureModels` ✗**（`useEurekaEngage.ts:49` `client.getModels` 403）→ 后续 addAgent/setActiveAgentId 未执行。

### 结论

engage 失败点 = **第 2 步 ensureModels 的 `client.getModels` 403**，根因与 §1 完全同一（renderer 用错 apiKey）。kernel.ensureReady / ensureApiServer 均成功，不是核或 API Server 未就绪。

### 修复层建议

修 §1（key 单一真相源）即同时修复 engage。另建议 engage 的错误提示区分「鉴权失败/配置缺失」与「核未就绪」，并修正缺失的 i18n key（日志有 `Missing key: eureka.quickStart.error`）。

---

## 4. 输出截断：静态审计 + 判据（运行期验证 UNDECIDABLE）

### 已核查的「不截断」结论

- **核 model_runner**：`modules/模块i_EurekaProkaryon/session/model_runner.py:638-851`
  - 逐 chunk 累积 `content_parts`，最后 `"".join(content_parts)`；`reasoning` 同理。
  - 仅在 `[DONE]` 结束；未收到 `[DONE]` → 抛 `model_stream_incomplete`（不静默丢尾）。
  - **无 max_tokens 设置**（全仓 grep 未见 `max_tokens`）；**不读取 finish_reason**（见下方疑似点）。
- **execution**：`execution.py:2095-2118` `part.text.ended` 携带全文 `full="".join(state["text"])`；
  `execution.py:2378-2393,2445-2467` `message.assistant.text`/`part.text` 均为完整 `response.text`。无截断。
- **桥 SSE 写**：`u0_http_bridge.py:3562-3569` `_send` 对大帧按 `_max_send` **切片但循环发完全部**（不丢）。
- **renderer SSE 解析**：`messageThunk.ts:700-790` 标准 buffer 累积 + `\n\n` 分帧；无内容长度裁剪。
- **renderer 文本累积**：`messageThunk.ts:1609-1614` 明确 `accumulate=true`（注释记录过「false 时只剩最后一个字符」的历史 bug）。

### 「疑似截断」清单 + 判据

| # | 位置 | 机制 | 当前运行期证据 | 判据/验证方式 |
|---|---|---|---|---|
| A | 桥 `_CoalescingWriter.write` `u0_http_bridge.py:3531-3546` | 缓冲超 `SSE_COALESCE_MAX_BUFFER_BYTES` 时**丢弃新帧**（返回 n、计数 `sseWriteDrops`） | `GET :8770/healthz` → `sseWriteDrops=0, sseDeltaDrops=0, sseWriteFailures=0`（uptime 12.2h） | 复现背压（下游停读）后看 healthz drop 是否增长；若增则尾部/整帧可能丢 |
| B | 桥 `_send` 切片 | 仅切片，不丢（已确认） | — | 无需 |
| C | 核未检查 `finish_reason` `model_runner.py:757-786` | provider 因自身 max token 截断（finish_reason='length'）时，核按正常结束收纳，**不报错、不标记** | 无运行期复位证据 | 抓 provider 原始 SSE 的 `finish_reason`；出现 `length` 即 provider 级截断，需上层感知 |
| D | renderer 遇 `[DONE]` 立即 close `messageThunk.ts:726-733` | 若 `[DONE]` 之后还有内容帧会被丢 | 协议上 `[DONE]` 为末帧；无异常证据 | 检查服务端是否可能在 `[DONE]` 后补发 `part.text.ended`；若有则会被丢 |
| E | 工具输出预算截断 `builtin_tools.py`（多处 `truncated/budget/bytes`） | 工具结果按预算截断（**设计如此**，非助手正文） | — | 与助手正文截断无关，仅工具观测需注意 |

### 运行期验证：UNDECIDABLE（未执行）

未通过核 API 直发真实 prompt 验证回复完整性，理由：
- 核 23336 为**全机共享核**，直发会写入共享 truth DB/会话账本，存在污染他路风险；
- 即便直发也只覆盖 core→execution，无法覆盖 renderer 订阅面（而 renderer 当前 apiKey 403，无法走真实链路）；
- 因此不做，标 **UNDECIDABLE**，除非后续在隔离实例+授权下补跑。

### 建议

- 若后续出现可复现的「回复被截断」样本，优先看 `healthz.bridgeCounters.sseWriteDrops/sseDeltaDrops` 与 provider 原始 `finish_reason`；两者可区分「桥丢帧」「provider 截断」「核/渲染裁剪」。

---

## 附：本次生成/使用的证据文件

- `evidence_store.json` — renderer store（key 仅长度+sha16；providers/defaultModel）
- `evidence_assistants.json` — 默认助手与模型
- `evidence_fetch_renderer_key_v1.json` — renderer key 直打 403
- `evidence_engage_click.json` — 点击相位 + console 事件 + toast
- `engage_tail.log` — 点击时刻主进程日志追加行
- `cdp_eval.py` / `cdp_click_madoka.py` / `expr_*.js` — 只读取证脚本
