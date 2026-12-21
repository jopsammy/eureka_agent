# DeepSeek 全家桶（搜索/抓取/文件）融入核与桥 —— 设计

> 角色：叶（设计，不写产品代码）。本文件为唯一交付物。
> 事实基线：人类裁决「websearch 主路线 = 核内直连 Exa/Parallel」+「同时融入 DeepSeek 搜索/文件 API」+「GUI 必须有专项配置」。
> DeepSeek 官方事实（端点/字段/限额/purpose 顺序）由主线程逐字核对，本文直接采用，不再 fetch。
> 本文所有 `file:line` 为**写作时实测行号**（2026-11-29 断面）；若后续行号漂移，以函数名 + 相邻注释为二次锚点。

---

## 0. 结论摘要（≤12 条）

1. **核内已具备完整的工具面骨架**：`builtin_tools.py` 的 `TOOL_SPECS`（:63-266）+ `dispatch_tool`（:1118-1166）+ `_run_*` 三件套是现成插入面；`ALLOWED_TOOL_NAMES`（:60-61）是唯一白名单闸门。
2. **新增 `websearch` / `webfetch` 不需要动 model / provider / prompt 装配**——`tool_intent._tool_names()`（`tool_intent.py:44-56`）直接从 `TOOL_SPECS` 提取工具名，登记即自动生效；`execution.py:1615` 默认给工具（V5=A）。
3. **provider 抽象采用「最小侵入」方案 B**：全部读取逻辑**收敛在 `builtin_tools.py` 内的一个新私有模块区**（env → 默认值），**零改动 `config.py`**（该文件是另一条线刚交付面，冲突成本高）。方案 A（`ExecConfig` 新增字段）作为二期，待 config.py 归属稳定后再迁。
4. **默认 provider 建议 `deepseek`**：DeepSeek key 在同一账号下必然存在（`start_dev.py:1926-1933` 已注入 `DEEPSEEK_API_KEY`），Exa/Parallel 为 opt-in。**此为价值判断项，需人类确认**（见 §9-R1）。
5. **Exa/Parallel 的调用协议与 DeepSeek 完全不同**：前两者是 **MCP JSON-RPC `tools/call`**，Exa 的 key 走 **URL query `?exaApiKey=`**（`mcp-websearch.ts:4-7`），Parallel 走 `Authorization: Bearer`（`websearch.ts:54-58`）；DeepSeek 是**普通 REST**。三者**不能共用一个 transport 抽象**，只能共用「选择 + 归一化结果 + 限额」外壳。
6. **文件上传走桥代理**：新 `/api/files*` 路由只能追加进 `_BP2_NATIVE_ROUTES`（`u0_http_bridge.py:6262-6282`），**不得动 `_ROUTES`**（:6138-6251；17 条在前 / 42 条总数是 `test_u0_blackbox` 的 add-only 红线）。
7. **prompt 附件需要三层改动**：桥 `_handle_send_prompt`（:6582-6635）透传 → `u0_kernel_adapter.send_prompt`（:1614-1658）拼 parts → 核 `_opencode_prompt_payload`（`http_api.py:62-87`）+ `execution.prompt`（:1026-1031，当前**只接受 `{type:'text'}`**）放行 `{type:'file'}`，再到 `execution._model_messages`（:1880-1925，当前 user content **是纯字符串**）展开为 OpenAI 多段 content。**这是本设计里最深的一处改动**。
8. **GUI 工具卡归一化在 renderer 边界做**，不在主进程：`MessageTool.tsx:25-43` / `MessageAgentTools/index.tsx:102` 的 `isValidAgentToolsType` 是唯一分流闸；主进程 `EurekaAgentService.ts:2938-2954, 2983-2996` 原样透传 `part.name`（小写），且该文件属 §4.2.1 受控写面。
9. **GUI 不直连 DeepSeek**：附件上传应经主进程 → 桥 `/api/files`（密钥不落 renderer，也不落 settings.json）。
10. **TUI 只读展示附件**（文件名/大小），并补 `websearch` 图标；`tool_icon`（`transcript.rs:1384-1397`）现有 grep/glob/webfetch，**缺 websearch**。
11. **契约变更面很小**：`tool.call.arguments` 已经是 `type: object`（`event_envelope.schema.json:443` 与 `:585`），**任务书里「类型修正」一条不成立，无需改**；真正需要 s0601 的只有 `ide_panel/types.schema.json` 的 `PanelTraceEvent.kind` 枚举（:131-135）与新增 files schema。
12. **`.eureka/config/settings.json` 加 `search` 段触碰 f29 契约**：`settings.schema.json:7` 是 `additionalProperties:false`，新增键必须由 f29 升版到 1.1.0 并改 schema；因此**一期不建议把搜索配置写进 settings.json**，先走 env（见 §7）。

---

## 1. 总体架构图（文字版）

```
                      ┌──────────────────────────────────────────────┐
   GUI (renderer)     │ EurekaConfigSettings / 新增 Search 分区       │
   cherry 1.9         │  - provider 选择（exa|parallel|deepseek）      │
                      │  - key 输入（→ safeStorage，主进程）           │
                      │  - 附件按钮（Inputbar.tsx:105 files 状态）     │
                      └───────┬──────────────────────┬───────────────┘
                              │ IPC                  │ IPC
                      ┌───────▼──────────┐   ┌───────▼──────────────┐
   main (electron)    │ EurekaAgentSvc   │   │ 新增 eurekaFiles svc │
                      │ sendKernelPrompt │   │ POST/GET/DEL file    │
                      │ (:1626 body 加    │   │ (multipart 转封装)    │
                      │  attachments)    │   └───────┬──────────────┘
                      └───────┬──────────┘           │
                              │ HTTP                 │ HTTP
                      ┌───────▼──────────────────────▼───────────────┐
   桥 (U0)            │ u0_http_bridge.py                             │
                      │  _handle_send_prompt (:6582) 透传 attachments │
                      │  _BP2_NATIVE_ROUTES 追加 /api/files* (:6262)  │
                      │  /healthz.bridgeCounters add-only (:8050)     │
                      └───────┬──────────────────────────────────────┘
                              │ HTTP (JSON / multipart)
                      ┌───────▼──────────────────────────────────────┐
   核 (Prokaryon)     │ execution.prompt → _admit_locked → worker     │
                      │ builtin_tools.dispatch_tool (:1118)           │
                      │   ├─ websearch → Exa MCP / Parallel MCP       │
                      │   │            / DeepSeek REST /tools/search  │
                      │   └─ webfetch  → direct urllib / DeepSeek     │
                      │                 REST /tools/fetch             │
                      │ _model_messages (:1880) → 多段 content        │
                      └───────┬──────────────────────────────────────┘
                              │
                    ┌─────────▼──────────┐        ┌────────────────────┐
                    │ api.deepseek.com   │        │ mcp.exa.ai/mcp     │
                    │ /v1/tools/search   │        │ search.parallel.ai │
                    │ /v1/tools/fetch    │        │ (JSON-RPC tools)   │
                    │ /files             │        └────────────────────┘
                    └────────────────────┘

   TUI (模块16)  ── 只读消费桥 SSE ── tool 行 + 附件只读行（无上传能力）
```

---

## 2. 核层插入点与 provider 抽象

### 2.1 工具登记（`builtin_tools.py`）

| 改动 | 插入点 | 说明 |
|---|---|---|
| 白名单 | `builtin_tools.py:60-61` `ALLOWED_TOOL_NAMES` | 追加 `"websearch"`, `"webfetch"`（现有：`f701_echo, task, bash, read, write, governance_submit, skill`） |
| TOOL_SPECS | `builtin_tools.py:266`（`]` 之前） | 追加两个 `{"type":"function",...}` 项；**name 必须小写**（与参考核 `websearch.ts:100` / `webfetch.ts` 的 `Tool.define("websearch"/"webfetch")` 一致） |
| 实现函数 | `builtin_tools.py:1116`（`_run_skill` 之后、`dispatch_tool` 之前） | 新增 `_run_websearch(parsed, context, name)` / `_run_webfetch(parsed, context, name)`；复用 `_error()`（:364-368）与 `_env_float`/`_env_int`（:325-342） |
| 分派 | `builtin_tools.py:1161-1165`（`skill` 分支之后）+ 保留 :1166 兜底 | 两个 `if name == ...: try/except → _error(name, "<tool>_internal_error")`，与既有风格一致 |

**工具参数（对齐参考核签名，避免模型侧行为漂移）**

`websearch`（参数取参考核 `websearch.ts:10-25` 的子集，去掉 reference 独有的 `livecrawl/type` 之外的冗余）：
```jsonc
{ "query": string,            // 必填，1..400 字符（DeepSeek 限 1..128，见 2.4）
  "numResults": number,       // 可选，默认 8，上限 50
  "livecrawl": "fallback"|"preferred",  // 可选，仅 exa 生效
  "type": "auto"|"fast"|"deep",          // 可选，仅 exa 生效
  "contextMaxCharacters": number }       // 可选，仅 exa 生效
```

`webfetch`（对齐 `webfetch.ts:13-22`）：
```jsonc
{ "url": string,                        // 必填，必须 http:// 或 https://
  "format": "text"|"markdown"|"html",   // 默认 markdown
  "timeout": number }                   // 秒，上限 120
```

**context 依赖**：两者**不需要** `{service, session}`（与 `read/write` 同级，纯网络 I/O），因此 `dispatch_tool` 里不需要 `_context_parts` 校验；只在需要读「实例配置」时才回退 env。

### 2.2 provider 抽象（两方案与权衡）

**方案 B（推荐，一期）——收敛在 `builtin_tools.py` 内**

在 :303（治理文件工具常量块）之后新增一段：

```python
# --------------------------------------------------- 联网能力（websearch / webfetch）
ENV_SEARCH_PROVIDER  = "EUREKA_SEARCH_PROVIDER"    # exa|parallel|deepseek
ENV_FETCH_PROVIDER   = "EUREKA_FETCH_PROVIDER"     # direct|deepseek
ENV_SEARCH_API_KEY   = "EUREKA_SEARCH_API_KEY"     # 通用覆盖
ENV_EXA_KEY          = "EXA_API_KEY"
ENV_PARALLEL_KEY     = "PARALLEL_API_KEY"
ENV_DEEPSEEK_KEY     = "DEEPSEEK_API_KEY"          # 已在用（model_runner.py:43）
ENV_SEARCH_TIMEOUT_S = "EUREKA_SEARCH_TIMEOUT_S"   # 默认 25
ENV_SEARCH_MAX       = "EUREKA_SEARCH_MAX_RESULTS" # 默认 8，上限 50
ENV_FETCH_MAX_BYTES  = "EUREKA_WEBFETCH_MAX_BYTES" # 默认 2MiB
DEFAULT_SEARCH_PROVIDER = "deepseek"
DEFAULT_FETCH_PROVIDER  = "direct"
EXA_URL      = "https://mcp.exa.ai/mcp"
PARALLEL_URL = "https://search.parallel.ai/mcp"
DEEPSEEK_SEARCH_URL = "https://api.deepseek.com/v1/tools/search"
DEEPSEEK_FETCH_URL  = "https://api.deepseek.com/v1/tools/fetch"
DEEPSEEK_BASE_URL   = "https://api.deepseek.com"   # F701_MODEL_BASE 可覆盖
```

- **读取**：`_search_provider()` / `_fetch_provider()` 纯 env + 默认值；找不到 key 时返回 typed 错误而不是静默降级（见 2.5）。
- **优点**：零改动 `config.py`（该文件 :85-254 刚被另一线交付，`from_env` 已有 30+ 键，改动即冲突面）。
- **缺点**：配置读取分散（一处内置工具面 + 一处 `start_dev.py`），不如 `ExecConfig` 统一；GUI/桥无法通过「运行时配置」热改（需重启核）。
- **回退开关**：`EUREKA_SEARCH_PROVIDER=off` → 两工具均返回 `*_not_configured`（保留工具登记以便模型侧行为稳定，但不出网）。

**方案 A（二期，可选）——`ExecConfig` 字段化**

- 落点：`config.py:142`（`prompt_segment_path` 之后）+ `from_env` :249-251 之后。
- 优点：单一配置源，可被 `/state` 或 UI 读取；缺点：与刚交付面冲突、需要重新跑 `test_settings.py` / `test_provider_contract.py`。
- **结论**：一期 B；二期在 config.py 归属明确（f702/设置面冻结）后再迁 A，迁移时保持 env 覆盖优先。

### 2.3 三 provider 的 transport（关键差异，不可抽象成一个函数）

| provider | 端点 | 协议 | 鉴权 | 超时 |
|---|---|---|---|---|
| `exa` | `https://mcp.exa.ai/mcp`（有 key 时 `?exaApiKey=<key>`；`mcp-websearch.ts:4-6`） | JSON-RPC `tools/call`，`name="web_search_exa"`，`arguments={query,type,numResults,livecrawl,contextMaxCharacters}`（`websearch.ts:83-96`） | URL query（**无 Authorization 头**） | 25s（`websearch.ts:78,95`） |
| `parallel` | `https://search.parallel.ai/mcp` | JSON-RPC `tools/call`，`name="web_search"`，`arguments={objective,search_queries:[query],session_id?,model_name?}`（`websearch.ts:66-81`） | `Authorization: Bearer $PARALLEL_API_KEY`（`websearch.ts:54-58`）+ `User-Agent: opencode/<ver>` | 25s |
| `deepseek` | `https://api.deepseek.com/v1/tools/search` | REST `POST {query,count,ori_question?,localization?,need_content?}` | `Authorization: Bearer $DEEPSEEK_API_KEY` | 25s（建议同口径） |

**响应解析（Exa/Parallel）必须双形态**：先整体 JSON，再逐行 `data: ` SSE 帧，取 `result.content[].text` 第一条（`mcp-websearch.ts:22-41`）。**这两步不要抄成「只 parse JSON」**——参考核明确写了 SSE 回退。

**响应解析（DeepSeek）**：`{results:[{rerank_score,title,url,snippet,summary,content,site_name,site_icon,date,authority}]}`；**只取白名单字段**，`content` 不入返回（可能极大，见 2.4 字节上限），或按 `need_content=false` 直接不要。

### 2.4 结果契约与上限

`websearch` 返回（与既有 `{ok,name,content}` 形状一致，见 `builtin_tools.py:502` / :561）：

```jsonc
{"ok": true, "name": "websearch",
 "content": {
   "provider": "deepseek|exa|parallel",
   "query": "…",
   "results": [{"title":"…","url":"https://…","snippet":"…",
                "summary":"…","date":"…","site_name":"…"}],   // 字段可选
   "count": 8,
   "truncated": false }}     // true = 命中条数/字节上限被裁剪
```

`webfetch`：

```jsonc
{"ok": true, "name": "webfetch",
 "content": {"url":"https://…","title":"…","content":"<markdown>",
             "provider":"direct|deepseek","bytes":12345,"truncated":false}}
```

**硬上限（三处一致）**

| 维度 | 值 | 依据/理由 |
|---|---|---|
| 结果条数 | 默认 8，上限 50 | Exa 默认 8（`websearch.ts:91`）；DeepSeek `count` 上限 50 |
| query 长度 | ≤ 128 字符 | DeepSeek 硬限；超出**截断并置 `truncated=true`**（不静默丢） |
| 单次响应字节 | 2 MiB | 与 `MAX_WRITE_BYTES`（`builtin_tools.py:313`）同量级；参考核 webfetch 为 5MiB（`webfetch.ts:9`），2MiB 更保守 |
| 超时 | 25s（search）/ 30s 默认、120s 上限（fetch） | 同参考核 |
| 重定向 | ≤ 3 跳 | 防环 / 防 SSRF 跳跃 |

**为什么 content 单独限**：工具结果经 `execution.py:1674-1679` `json.dumps({ok,content,error_code})` 整体进模型上下文；不设限单次 fetch 可直接撑爆一轮 context。

### 2.5 失败码（沿用既有 typed error 风格，`_error()` :364-368）

| code | 触发 | agent 可见含义 |
|---|---|---|
| `websearch_bad_arguments` / `webfetch_bad_arguments` | 参数类型/必填错 | 可修正 |
| `websearch_not_configured` / `webfetch_not_configured` | 缺 key 或 `provider=off` | 环境未配置（不可重试） |
| `websearch_timeout` / `webfetch_timeout` | 超时 | 可换 query/缩短 |
| `websearch_provider_error` / `webfetch_provider_error` | 非 2xx / 解析失败 | 含 `detail`（≤300 字符，沿用 `_error` 的截断） |
| `webfetch_invalid_url` | 非 http/https 或命中禁止域 | 可修正 |
| `webfetch_too_large` | 超字节上限且无法截断（二进制） | 换源 |
| `<tool>_cancelled` | 父会话 halt 置位（与 `bash_cancelled` :605-606 同源） | 停止 |

**取消**：`websearch/webfetch` 是同步阻塞 HTTP。建议实现为「带 `cancel` 可分片等待」——`urllib` 无原生命中，故用**分片读 + 每 0.1s 检查 `session.halt`**（与 `_run_bash` 的轮询风格 :633-643 一致）；无 context 时退化为纯超时。**注意** `dispatch_tool` 的 context 对这两工具可能为 `None`，需容错。

### 2.6 安全白名单（webfetch）

- 协议：**仅 `http` / `https`**（参考核同口径 `webfetch.ts:35-37`）。
- 禁止 host：`localhost`、`127.0.0.0/8`、`::1`、`0.0.0.0`、`169.254.0.0/16`、`*.local`、裸 IPv4 私网段、`[::]` —— 理由：核进程跑在本机，`webfetch` 是模型可触发的出网口，不设防等于把内核变成 **SSRF 跳板**（可打本机管理端点、云元数据）。**建议拒绝**（而非仅告警）。
- **不解析重定向目标即跟随**：先 `HEAD`/首跳校验 scheme，最多 3 跳，每跳重新校验 host 白名单。
- 大小上限见 2.4；`Content-Length` 预检 + 实际读取二次校验（参考核 `webfetch.ts:97-103` 同法）。

---

## 3. 桥层端点与配置下发

### 3.1 是否需要桥代理搜索

**结论：不需要。** 依据：人类裁决 = 核内直连 Exa/Parallel/DeepSeek；搜索是**模型侧工具调用**，由核 worker 在 `dispatch_tool` 内发起，桥不在链路上。
但 **GUI 的搜索设置要经桥（或主进程）才能到达核**：核读 env，而 env 由 `start_dev.py` 构造；GUI 只能（a）写 key 到安全存储供启动器读取，或（b）写配置文件再要求重启。见 §3.4 与 §7。

### 3.2 文件上传代理端点（`u0_http_bridge.py`）

| 路由 | 方法 | handler | 说明 |
|---|---|---|---|
| `^/api/files$` | POST | `_handle_files_upload` | multipart → DeepSeek `/files`（**重编码时 `purpose` 必须排在 `file` 之前**） |
| `^/api/files$` | GET | `_handle_files_list` | `after/limit/order/purpose` 透传 |
| `^/api/files/(?P<fid>[^/]+)$` | GET | `_handle_files_get` | 单文件元数据 |
| `^/api/files/(?P<fid>[^/]+)$` | DELETE | `_handle_files_delete` | 删除 |

**落点**：追加进 `_BP2_NATIVE_ROUTES`（`u0_http_bridge.py:6262-6282`，当前末项 `^/api/session$` GET 在 :6281）。**禁止**改 `_ROUTES`（:6138-6251）：该表 17 条在前 / 总数 42 是 `test_u0_backbox` 的 add-only 红线（注释见 :6253-6255、:6279-6280）。
`_dispatch` 的匹配循环已把两个列表相加（:6486），追加即生效，无需改分派。

**实现要点（三处非显然）**

1. **multipart 读取**：现有 `_read_json_body()` 只处理 JSON。需新增 `_read_multipart_body(max_bytes)`：读 `Content-Length` → 上限校验（`EUREKA_FILES_MAX_BYTES`，默认 32MiB，文档类上限 100MiB 时按 env 放开）→ 按 boundary 切分 → 提取 `purpose` 与 `file`（filename / content-type）。
2. **重编码顺序**：向 DeepSeek 转发时必须**自己拼 multipart**（不能用「原样透传 + 补字段」），保证 `purpose` 段在 `file` 段之前——这是官方硬要求，顺序错了服务端直接报 400。
3. **流的边界**：桥是 `BaseHTTPRequestHandler` 同步模型，禁止把 100MiB 读成一份无界 `bytes` 再复制三份。建议：`Content-Length` 预检 → 分块读入临时文件（`tempfile` + `finally` 清理）→ 转发完即删。

**错误映射（桥 → 调用方）**

| 上游 | 桥状态码 | 响应体 |
|---|---|---|
| DeepSeek 413 / 本地超限 | 413 | `{"error":"file_too_large","limit_bytes":N}` |
| 上游 408 / 本地读超时 | 408 | `{"error":"file_upload_timeout"}` |
| 上游 504 / 网关超时 | 504 | `{"error":"file_upstream_timeout"}` |
| 上游 429 | 429 | 透传 `Retry-After`（若存在） |
| 上游 5xx 其它 | 502 | `{"error":"file_upstream_error","upstream_status":N}` |
| 缺 `purpose` 或非法值 | 400 | `{"error":"bad_request","field":"purpose"}` |

**`/healthz` 计数**：`bridgeCounters`（`_handle_healthz` :8047-8050，取 `self.server._metrics.snapshot()`）为 add-only 嵌套对象，新增键不破坏既有消费者（:8031-8034 已审计）。建议在 `_BridgeServerMetrics` 增 `filesAccepted / filesRejected / filesBytesIn / filesUpstreamErrors`。落点：metrics 定义处（`u0_http_bridge.py` 内 `_BridgeServerMetrics`，:9135 区域注释）。

### 3.3 prompt 附件（add-only）

**当前链**

1. GUI → `EurekaAgentService.sendKernelPrompt`：body **只有两键**——`{"prompt":{"text":...},"agent":"eureka"}`（`EurekaAgentService.ts:1630-1634`）。
2. 桥 `_handle_send_prompt`（`u0_http_bridge.py:6582-6635`）：读 `body["prompt"]["text"]`（:6592-6595），HSG 注入（:6601），`send_prompt(session_id, prompt_text, agent=agent)`（:6622）。
3. 适配器 `u0_kernel_adapter.send_prompt`（:1614-1658）：拼 `{"parts":[{"type":"text","text":prompt}]}`（:1636）+ `agent`（:1637-1638），POST `/session/{sid}/prompt_async`（:1642）。
4. 核 `http_api._opencode_prompt_payload`（:62-87）：把 parts 里的 text 合并成单 `text`（:75-83）；**遇非 text part 直接 400**（:77-81）。
5. 核 `execution.prompt`（:1014-1062）：`text` 与 `parts` 恰好一个非空（:1019-1025）；parts **只允许** `{type:'text',text}`（:1026-1031）。
6. 核 `execution._model_messages`（:1880-1925）：user 产 `{"role":"user","content": text}`（:1896）——**纯字符串**。

**add-only 扩展（四步，逐跳独立可测）**

- 第 1 跳（GUI/主进程）：`sendKernelPrompt` body 追加可选键
  `attachments: [{file_id:"file-api-…", filename, purpose, bytes}]`。**不传该键 = 行为完全不变**。
- 第 2 跳（桥）：`_handle_send_prompt` 在 :6596 附近读 `body.get("attachments")`，校验形状（白名单 `purpose`，`file_id` 前缀 `file-api-`），原样传给 `send_prompt(..., attachments=)`；不改 `prompt_text` 语义。
- 第 3 跳（适配器）：`send_prompt(..., attachments=None)`；`payload["parts"]` 变为
  `[{"type":"file","file_id":...}, …, {"type":"text","text":prompt}]`（file 段在前，与官方 Chat Completions 示例一致）。
- 第 4 跳（核）：`_opencode_prompt_payload` 放行 `{type:"file",file_id}`（:77-81 的判定放宽为 `type in {"text","file"}`）；`execution.prompt` :1026-1031 同步放行；`_admit_locked` 把 attachments 写进 durable `message.user` data（:1148 附近 `data={message_id, role, text, …}` 追加 `attachments`）；`_model_messages` :1896 在**有 attachments 时**产出
  `{"role":"user","content":[{"type":"file","file_id":…},…,{"type":"text","text":…}]}`，无 attachments 时保持纯字符串（**零回归**）。
- 历史回放：`_project_history_nodes`（:449-498）需从 `message.user` data 取回 `attachments`（:483 附近），否则 run 复活（:2722）后附件丢失。

**provider 绑定约束**：DeepSeek Files 的 `file_id` 只对 DeepSeek 有效。若当前 provider 非 DeepSeek，核应在 `_model_messages` 阶段返回 typed 错误或把 file 段降级为文本占位（**建议 fail-loud**，不静默丢附件）。

### 3.4 桥是否保存/下发密钥

**桥当前没有「实例配置写面」用于密钥**：
- `u0_eureka_settings.py` 是**只读校验器**（`read_settings` :66、`validate_settings` :80、`load_effective` :126），**没有写入路径**；且它读写的是 `.eureka/config/settings.json`（:137），`settings.schema.json:7` 为 `additionalProperties:false`。
- `u0_mode_control.py` 有**唯一写入面**：`persist_mode`（:114）+ `append_mode_switch_audit`（:303），写入目标是 `.eureka/config/mode_switch.jsonl`（`_DEFAULT_AUDIT_PATH` :67）与 mode state——**与搜索密钥无关**。

**提议（区分密钥与非密钥）**

| 类别 | 落点 | 写入者 | 生效方式 |
|---|---|---|---|
| **密钥**（Exa/Parallel/DeepSeek） | Electron `safeStorage`（主进程加密存储），**不进 `.eureka/config/settings.json`、不进 git** | GUI 主进程 | 启动器 `start_dev.py` 读安全存储导出 env（见 §7），**需重启核** |
| 非密钥（provider 选择、开关、上限） | 一期 env（`start_dev.py` 注入）；二期 `.eureka/config/settings.json` 新 `search` 段（**需 f29 升 schema 1.1.0**） | f29 / start_dev | 一期重启；二期热读（若核新增 settings 读取） |

---

## 4. GUI 专项配置面 + 附件上传 + 工具卡归一化

### 4.1 现有结构（实测）

| 位置 | 内容 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/settings/SettingsPage.tsx:163-168` | 菜单项 `Eureka` → `/settings/eureka` |
| 同文件 `:200` | `<Route path="eureka" element={<EurekaConfigSettings />} />` |
| 同文件 `:169-173, :201` | 菜单项 `Prokaryon` → `/settings/prokaryon` → `<ProkaryonSettings />` |
| 同文件 `:101-105, :186` | 既有 `WebSearchSettings`（**cherry 自有联网搜索，不是 eureka 核搜索**） |
| `EurekaConfigSettings.tsx:1-15` 文件头 | 明确边界：只写 `.eureka/config/*.json`；`data-eureka-*` 锚点；f29 归属 |
| `EurekaConfigSettings.tsx:126-146` | `settingsPathFor()` + `window.api.file.get/readText/mkdir/write`——**GUI 已能直接改 settings.json** |
| `ProkaryonSettings.tsx:87-200` | iframe 内嵌核 UI（`http://127.0.0.1:<port>/ui/settings`），只做端口/重载 |

### 4.2 新增「Eureka 搜索与文件」分区

**落点建议**：在 `EurekaConfigSettings.tsx` 的 `SettingGroup` 序列里追加一个 `<SettingGroup>`，内容抽成新组件
`cherry-studio-v1.9/src/renderer/src/pages/settings/EurekaSearchSettings.tsx`（新建，f29 写面内）。

**为什么放这里而不是 `WebSearchSettings`**：`WebSearchSettings`（`pages/settings/WebSearchSettings/index.tsx`）管的是 **cherry assistant 自己的 provider 搜索**，与核工具的 provider 是两条链；混在一起会让用户误以为改一处两边都生效。

**分区字段**

| 字段 | 控件 | 默认 | 持久化 |
|---|---|---|---|
| 搜索 provider | Select（Exa / Parallel / DeepSeek） | `deepseek` | env `EUREKA_SEARCH_PROVIDER`（一期） |
| 抓取 provider | Select（Direct / DeepSeek） | `direct` | env `EUREKA_FETCH_PROVIDER` |
| Exa key | Input(password) | 空 | safeStorage（`exaApiKey`） |
| Parallel key | Input(password) | 空 | safeStorage（`parallelApiKey`） |
| DeepSeek key | Input(password，可选复用已有） | 继承 provider 配置 | safeStorage（若已有则只读回显「已配置」） |
| 单次结果上限 | InputNumber 1..50 | 8 | env `EUREKA_SEARCH_MAX_RESULTS` |
| 单次附件上限（MB） | InputNumber | 32 | env `EUREKA_FILES_MAX_BYTES` |
| 文件默认 purpose | Select（`user_data`/`text_recognition`/`rich_layout_recognition`） | `user_data` | 桥/GUI 本地 |
| 允许联网 | Switch | on | `EUREKA_SEARCH_PROVIDER=off` 表达 |

**密钥 vs settings.json 的取舍**：不要用 `EurekaConfigSettings` 既有的 `window.api.file.write` 写密钥——`.eureka/config/` 是工程内明文目录（会被 `git status` 看到、也违背 §4.1.1 的「f29 单写」纪律）。**推荐主进程 `safeStorage` + 新增 IPC**（`eurekaSearchSetKeys` / `eurekaSearchGetKeyState`，只回 `configured: boolean` 不回声密钥）；preload 在 `src/preload/index.ts` 的 `api` 对象内侧（现有 `eurekaApplyTier` 等 eureka 方法在 :207-220 附近，同区段追加）。
**权衡**：safeStorage 需主进程新增服务文件（cherry 主进程写面受 §4.2.1 约束，需登记新文件）；若人类更看重「零新文件」，退化为「只读 env、GUI 仅提示去改 `.env`/启动脚本」——但那等于 GUI 没有配置能力，不满足裁决「GUI 必须有专项配置的地方」，故**推荐 safeStorage 方案**。

### 4.3 附件上传 UI

现状：`Inputbar.tsx:105` 有 `files: [] as FileMetadata[]` 状态（`useInputbarToolsState/Dispatch` :140-141）；发送时 `FileManager.uploadFiles(files)`（:249-253）把文件写本地并把 `baseUserMessage.files`（:253）挂到消息上；渲染在 `AttachmentPreview.tsx`（:140-243，用 `file://` + `getSafePath`）。

**问题**：`FileManager.uploadFiles`（`services/FileManager.ts:76`）是**本地落盘**（`window.api.file.upload`，preload :268），与 DeepSeek Files 无关；eureka 会话需要的是 `file_id`。

**建议链路（eureka 会话专用的旁路，不改 cherry 全局上传语义）**

1. `Inputbar` 发送分支按 `session.agent === 'eureka'`（或 `agentType`）分流：不调 `FileManager.uploadFiles`，改调新 `EurekaFileManager.uploadForSession(files)`。
2. `EurekaFileManager`（新建，renderer service）逐文件读字节（复用 `FileManager.readBase64File` :38 或 `window.api.file.binaryImage`）→ 调新 IPC `window.api.eurekaFiles.upload({name, bytesBase64, purpose})`。
3. 主进程 `EurekaFilesService`（新建）→ `POST <bridge>/api/files` multipart → 拿 `{id, filename, bytes, purpose}` → 返回 renderer。
4. renderer 把 `file_id` 存进 `FileMetadata` 的扩展字段（`ext` 允许附加字段）或消息 `metadata.attachments`，发送时经 `EurekaAgentService.sendKernelPrompt` 的 `attachments` 传出（§3.3）。
5. UI：上传进度（单文件 spinner + 失败 toast「文件过大（>NMB）」/「未配置 DeepSeek key」）；会话历史里附件以**文件名 + 大小 + 可点开**（`AttachmentPreview` 复用，但 src 改为本地临时预览或占位图标，因 `file_id` 无本地路径）。**注意**：`file://` 预览依赖本地副本，若为省磁盘不落本地，历史里只能显示「已上传的文档」占位——**建议保留本地副本**（`FileManager.addFile`）以便预览，`file_id` 只作模型侧引用。

**不直连**：renderer 绝不能直接 `fetch('https://api.deepseek.com/files')`——密钥会进渲染进程与 devtools。

### 4.4 工具卡归一化

**事实**：核工具名小写；GUI 判定闸是 `isValidAgentToolsType`（`MessageAgentTools/index.tsx:83-85`）→ `Object.values(AgentToolsType)`（`types.ts:4-24`，PascalCase）。未命中即走 `UnknownToolRenderer`（`index.tsx:104`）。主进程把 `part.name` **原样**写进 `tool:{name, type:'provider'}`（`EurekaAgentService.ts:2938-2954` 主分支 / `:2983-2996` 兜底），且 `MessageTool.ChooseTool` 用 `tool.type==='provider'` 放行到 `MessageAgentTools`（`MessageTool.tsx:24-43`）。

**方案选择**

| 方案 | 落点 | 评价 |
|---|---|---|
| A. 主进程 mapper | `EurekaAgentService.ts:2938/2983` | **不推荐**：该文件属 §4.2.1 A/D 组受控写面，且把展示语义塞进数据层会污染 `toolName`（历史/导出都变） |
| B. renderer 归一化函数 | `MessageAgentTools/index.tsx:83-105` 新增 `normalizeToolName(raw)` | **推荐**：单点、可单测、不碰受控面 |

**归一化规则（建议）**

```ts
const LOWER_TO_PASCAL: Record<string, AgentToolsType> = {
  read: AgentToolsType.Read, write: AgentToolsType.Write, edit: AgentToolsType.Edit,
  bash: AgentToolsType.Bash, task: AgentToolsType.Task, skill: AgentToolsType.Skill,
  grep: AgentToolsType.Grep, glob: AgentToolsType.Glob,
  webfetch: AgentToolsType.WebFetch, websearch: AgentToolsType.WebSearch,
}
// normalizeToolName：先精确匹配 PascalCase，再查小写表，兜底原样
```

**专用渲染器已就绪**（无需新建）：`GrepTool.tsx`、`GlobTool.tsx`、`WebFetchTool.tsx`、`WebSearchTool.tsx`；注册表 `index.tsx:46-50`。
**需新增的渲染器**：无。但 `GrepTool`/`GlobTool` 的 input 形状需核对——核的 `grep`/`glob` 工具**当前不存在**（`TOOL_SPECS` 无此项）；本次只新增 `websearch`/`webfetch`，因此 **Grep/Glob 归一化属于「预置但暂不触发」**（写入表里无害，且未来核补 grep/glob 时自动生效）。**此点须在实施批次里明确，避免被当成已交付能力**。

**i18n 键（现有路径）**

- 描述：`message.tools.<ToolName>.description`——`zh-cn.json:761-765` 已有 `WebFetch` / `WebSearch` 条目；`en-us.json` 同路径（需核对存在）。
- 标签：`message.tools.labels.*`（消费方 `Messages/Tools/ToolHeader.tsx:87-103`）；`WebSearchTool.tsx:26` 用 `message.tools.units.result`。
- **需补**：`message.tools.labels.webFetch` / `webSearch`（若 ToolHeader 走 label 分支）；`zh-cn`/`en-us` 双写。
- **红线**：§4.2.1 C 组「f26 i18n 仅 `eureka.*`」——本批新增键**不属于** `eureka.*` 命名空间，需在实施时确认归属批次（建议挂 f29 GUI 批次，键名保持 `message.tools.*` 不变）。

### 4.5 traceAggregator

- 现状：`traceAggregator.ts:105` `type ToolKind = 'edit'|'write'|'bash'`；`traceKindOf(tool)`（:116-120）只认三者；其余返回 `null`（不产 trace 行）。
- 扩枚举：`'edit'|'write'|'bash'|'websearch'|'webfetch'` + `traceKindOf` 增两分支。
- **契约**：`public/schema/ide_panel/types.schema.json:131-135`（`PanelTraceEvent.kind.enum`）当前只有 `["edit","write","bash","fs"]`——**注意 schema 已有 `fs`，代码 `ToolKind` 没有**；这说明两者已存在偏差（`fs` 由 `emitFsTrace` :340-342 直接产出，不走 `traceKindOf`）。加入 `websearch`/`webfetch` 必须走 **s0601 MINOR**（枚举新增 = 向后兼容）。
- **顺带发现（记入 §9-R5）**：`ToolKind` 与 schema 的 `kind` 枚举不同步（`fs` 缺失），本批若动 schema 应一并登记该偏差的处置。

---

## 5. TUI 呈现

| 关注点 | 落点 | 改动 |
|---|---|---|
| 工具图标 | `modules/模块16_TUI终端面/src/ui/transcript.rs:1384-1397` `tool_icon` | 新增 `"websearch" => "⌕"`（或与 webfetch 区分，如 `"websearch" => "☌"`）；**现状已有 `"webfetch"|"fetch" => "↯"`（:1393）** |
| 工具行参数 | `src/bridge/event_adapter.rs:1061-1075` `render_tool` | **当前只打「name + state」，不展示参数**。建议 add-only：从 `data` 里取 `input`/`arguments` 的 `query`（websearch）或 `url`（webfetch），输出 `[tool] websearch "query"`。注意 `render_tool` 是通用函数，需按 name 分支提取 |
| 工具事件入口 | 同文件 `handle_tool` :750 | 无需改（除非要在 tool 行同时展示 provider） |
| 用户附件（只读） | `event_adapter.rs:429-435`（`message.user` 分支，`view.transcript.push_user(&text)` :432） | add-only：`data.attachments` 存在时，在 user 文本之后追加一行 `[附件] name.pdf (1.2 MB)`；`transcript.rs` 侧复用 `push_user` 或新增 `push_user_attachment`（建议新函数，避免污染文本段语义） |
| 上传能力 | — | **不支持**（TUI 无文件选择/上传面；只读展示） |
| 测试 | `event_adapter.rs:1105+` `mod tests` | 新增 1 条：`message.user` 带 `attachments` → transcript 出现附件行；1 条：`websearch` tool 事件 → 图标/参数渲染 |

**说明**：`transcript.rs:301` 有 `pub tool_name: Option<String>` 字段、:562/:615 有赋值——说明 part 结构已能带工具名，附件行建议走 `push_user` 的变体而非塞进 `tool_name`（避免与工具行混淆）。

---

## 6. 契约与 s0601 清单

| # | 文件 | 变更 | 类 | 理由 |
|---|---|---|---|---|
| C1 | `public/schema/ide_panel/types.schema.json:131-135` | `PanelTraceEvent.kind.enum` 增 `websearch` / `webfetch` | **MINOR** | 枚举新增向后兼容；消费方 `traceAggregator.traceKindOf` 同步 |
| C2 | `public/schema/eureka/files.schema.json`（新建） | 桥 `/api/files*` 请求/响应契约（`{id,object,bytes,created_at,filename,purpose,expires_at?}`） | **MINOR**（新增文件） | eureka 独有 schema 按 §4.12 落 `public/schema/`；新增目录 `eureka/` 需确认与前缀惯例一致（`prokaryon/`/`ide_panel/` 同构） |
| C3 | `public/schema/prokaryon/event_envelope.schema.json` | `message.user` data 增可选 `attachments`（数组，元素 `{file_id,filename,purpose,bytes}`） | **MINOR** | durable 事件需承载附件 id，否则 run 复活丢附件（`:483` 回放）；该 schema 多处 `additionalProperties:true`（:433/:571），仅需在 `message_user_data` 定义处补 `attachments` 并保持可选 |
| C4 | `public/schema/prokaryon/event_envelope.schema.json:443, :585` | **`tool.call.arguments` 已是 `type:"object"`** | **无变更** | 任务书「类型修正」前提不成立——修正为 `oneOf` 反而破坏既有载荷 |
| C5 | `.eureka/config/settings.schema.json:7` | 新增 `search` 段（provider/开关/上限） | 非 s0601，但**需 f29** | `additionalProperties:false`；升 `1.1.0`（MINOR）+ f29 写面（§4.1.1）；**二期才做** |
| C6 | `public/schema/ide_panel/frames.schema.json` | 是否需登记新工具名 | **当前不可判定** | 未核对 `frames.schema.json` 是否对 `tool` 名做枚举约束；若为自由字符串则零改动。实施前用 `grep -n '"tool"' public/schema/ide_panel/frames.schema.json` 确认 |
| C7 | 核 HTTP API（`/prompt` 的 `parts[].type=file`） | 内部契约，记入 `modules/模块i_EurekaProkaryon/session/README.md` 的端点表（:44 附近） | **不走 s0601** | 核 HTTP API 不在 `public/schema/` 管辖（§4.12 只管 eureka 独有对外 schema）；但**必须**在 README + 契约测试里钉死，否则下次改动会漂移 |

**s0601 汇总**：C1 + C2 + C3 = 三条 MINOR，**同一批次**提交可共享一次 Geass 执行；C5 待 f29；C6 需先核验。

---

## 7. 配置键总表

| 键 | 默认 | 读取方 | 持久化位置 | 生效方式 |
|---|---|---|---|---|
| `EUREKA_SEARCH_PROVIDER` | `deepseek` | 核 `builtin_tools._search_provider()` | 一期 env（`start_dev.py`）／二期 settings.json `search.provider` | 重启核 |
| `EUREKA_FETCH_PROVIDER` | `direct` | 核 | 同上 | 重启核 |
| `EXA_API_KEY` | 空 | 核（Exa URL query） | **safeStorage** → 启动器导出 env | 重启核 |
| `PARALLEL_API_KEY` | 空 | 核（Bearer） | safeStorage → 启动器导出 env | 重启核 |
| `EUREKA_SEARCH_API_KEY` | 空 | 核（通用覆盖，优先于具体 key） | 手动/env | 重启核 |
| `DEEPSEEK_API_KEY` | 无（provider absent 时不注入） | 核 `model_runner.py:43`（**已存在**）+ 新搜索/文件 | `~/.config/opencode/opencode.json` → `start_dev.py:1926-1933` 注入 | 启动时 |
| `EUREKA_SEARCH_TIMEOUT_S` | 25 | 核 | env | 重启核 |
| `EUREKA_SEARCH_MAX_RESULTS` | 8（上限 50） | 核 | env | 重启核 |
| `EUREKA_WEBFETCH_MAX_BYTES` | 2097152 | 核 | env | 重启核 |
| `EUREKA_FILES_MAX_BYTES` | 33554432 | 桥 `/api/files` | env | 重启桥 |
| `EUREKA_FILES_BASE_URL` | 空→派生 `api.deepseek.com/files` | 桥 | env | 重启桥 |
| `EUREKA_TOOL_POLICY` | `default`（已有 `tool_intent.py:97-106`） | 核 | env | 重启核（**与本批无关，列出以示新增工具自动被 default 策略覆盖**） |

**env 注入点（精确）**

- 核：`start_dev.py:1908-1936` `build_prokaryon_kernel_env()`；在 :1926-1933 的 provider 分支内追加：
  ```python
  for src, dst in ((provider.get('exa_api_key'), 'EXA_API_KEY'),
                   (provider.get('parallel_api_key'), 'PARALLEL_API_KEY')):
      if src: env[dst] = src
  # 非密钥开关原样从 base_env 透传即可（无需显式赋值）
  ```
  `config.py` 的 provider 契约（`model_runner.py:308-360`，`providers.<name>.api_key_env`）已支持「key 只从 env 取」——**新增 key 不需要改 model_runner**。
- 桥：桥进程 env 由 `u0_bridge_standalone.py` / `EurekaInstanceLauncher.ts:761-789` 构造；`EUREKA_FILES_*` 追加进 `buildRegularSpawnEnv`（`EurekaInstanceLauncher.ts:424-426` 区域）。

**`kernel_guardian` 消毒名单核对（`kernel_guardian.py:145-175`）**

- 结论：`INSTANCE_ENV_KEYS` 是**删除名单**（:144 注释「核 env 消毒名单」），列出 `EUREKA_SPECTRUM_OFFSET` … `PYTHONPATH` / 代理族（:168-174）。
- `DEEPSEEK_API_KEY`、`EXA_API_KEY`、`PARALLEL_API_KEY`、`EUREKA_SEARCH_*`、`EUREKA_FILES_*`、`EUREKA_FETCH_*` **均不在名单中** → **自动透传，无需改 guardian**。
- **注意**：名单含 `PYTHONPATH` 与全部代理变量——若搜索走企业代理，需在核进程内显式处理（当前设计**不支持代理**，记入 §9-R4）。

---

## 8. 测试计划

### 8.1 通道 A（过饱和机械化）

| 层 | 用例 | 判据 | 现有样板 |
|---|---|---|---|
| 核·工具面 | A1 `_run_websearch` fake provider：注入 `FakeTransport` 返回固定 `results`，断言 `content.count` / `provider` / 字段白名单 | 字段集**恰好**为白名单，多余字段不出现在返回值 | `test_task_bash.py`（`:85-86` 有 messages 断言样板）/ `test_execution.py` |
| 核·工具面 | A2 `_run_webfetch` 拒绝 `file://` / `localhost` / `169.254.169.254` | `error_code == 'webfetch_invalid_url'`，且**未发起连接**（可用 monkeypatch 计数器证明） | 同上 |
| 核·工具面 | A3 字节上限：fake 返回 3MiB → `truncated==true` 且 `len(content)<=2MiB+ε` | 红先证：改上限到 1 字节必须变红 | 同上 |
| 核·prompt | A4 `parts:[{type:'file'},{type:'text'}]` → `_model_messages` 产出多段 content；**无 attachments 时逐字等于字符串**（回归） | 两断言同测（新旧共存） | `test_execution.py` / `test_run_revival.py:286-301` |
| 核·历史 | A5 `message.user` 带 `attachments` → `_project_history_nodes` 回放后 attachments 仍在 | 复活后不丢 | `test_run_revival.py` |
| 桥 | A6 `/api/files` multipart：伪造上游 → 断言**转发体里 `purpose` 段在 `file` 段之前** | 顺序断言（字符串 index 比较） | `test_u0_http_bridge.py` |
| 桥 | A7 错误映射表 4 行（413/408/504/429）逐条 | 状态码 + `error` 字段 | `test_u0_bridge_errors.py` |
| 桥 | A8 add-only 红线：`_ROUTES` 仍 42 / 17 在前 | 现成 `test_u0_blackbox`/`test_f28_route_coverage.py` 直接跑 | `test_f28_route_coverage.py` |
| GUI | A9 `normalizeToolName('websearch') === AgentToolsType.WebSearch`；`'WebSearch'` 不变；未知原样 | 三断言 | `MessageAgentTools/__tests__/ToolDispatch.test.tsx` |
| GUI | A10 `traceKindOf('websearch')==='websearch'` + schema 校验通过 | zod/schema 双通过 | `traceAggregator.test.ts` |
| TUI | A11 `message.user` + attachments → transcript 含附件行；A12 `websearch` → 图标非 `⚙` | `cargo test` | `event_adapter.rs:1105+ mod tests` |

**统一入口**：全部经 `test_reports/_harness/test_entry_adapter.py`（§4.13 唯一入口）；直跑 pytest/vitest/cargo 不构成证据。

### 8.2 通道 B（MDLT，recipe 草案 `eureka_search_live`）

**manifest 字段**：`recipe_id: eureka_search_live` / `version: 1.0.0` / `applies_to: ["eureka","modules/模块i_EurekaProkaryon","modules/模块0_核适配层","cherry"]` / `phases{P0..P3}` / `evidence`。

**P0 preflight（任一不满足 → `BLOCKED`）**
- 实例归属：`test_reports/runtime_ports*.json` + 实际监听 owner 一致；CDP 连**本实例**口（9333+offset）。
- `GET /healthz` 2xx 且 `kernelChannel=="up"`。
- 核 provider 就绪：`EUREKA_PROVIDER_ABSENT` 未置位；`DEEPSEEK_API_KEY` 非空（**只判存在性，不打印**）。
- `EUREKA_SEARCH_PROVIDER` 已设且 ≠ `off`。
- 资源门：`avail ≥ 6144MB`；本进程 RSS ≤ 1GB。
- **密钥门**：缺 Exa/Parallel key 且 provider=exa/parallel → `BLOCKED(provider_key_absent)`，**不得**借降级到 deepseek 冒充通过。

**P1 drive（谱 1：核工具链）**
1. `POST /api/session` 建会话 → 取 `sid`。
2. `POST /api/session/{sid}/prompt` body `{"prompt":{"text":"use the websearch tool to search for 'DeepSeek Files API'"}}`。
3. 动作后**立即读回**：`GET /api/session/{sid}/message`，找 `tool` part `name=="websearch"`，取 `state.input.query`。

**P2 judge（逐环）**
- 环 1 `tool.call` 存在且 `name=="websearch"` → 核侧。
- 环 2 桥 SSE `session.next.tool.called`（或 `tool.call` 投影）带 `input.query` 且与环 1 一致。
- 环 3 GUI 工具卡：DOM 命中 `WebSearch` 卡片（`data-*` 锚以实施时补；**不得**用「截图肉眼」当判据）且不落 `UnknownToolRenderer`。
- 环 4 TUI 工具行：`[tool] websearch` 且图标非 `⚙`。
- 环 5 `tool.result` `ok==true` 且 `content.provider` ∈ 期望集、`content.results` 非空。
- 器械自检：每环附「观测动作确实发生」证据（DOM 命中数>0 / SSE 帧含 event id / 进程 PID 一致）。

**P2 附（谱 2：文件链路）**
1. GUI 上传（或直接 `POST /api/files` 代替 UI 动作，**须在案卷写明是代替**）→ 得 `file_id`。
2. `POST /api/session/{sid}/prompt` 带 `attachments:[{file_id,…}]`。
3. 判：核 `message.user` data 含 `attachments[0].file_id`；发往模型的 messages 里 user content 为数组且含 `{"type":"file","file_id":同值}`（**从核日志/探针读，不从模型回答猜**）。
4. 模型回答引用文件内容（弱判据，仅作附加，不作主判据）。

**P3 closeout**
- 四值归并（`PASS/FAIL/BLOCKED/UNDECIDABLE`）；`off`/`warn` 产物**不得**充当正式证据。
- 清理：按适配器记录的 PID 树精确清理；删上传的测试文件（`DELETE /api/files/{id}`）。
- 残差登记：真实 provider 若不稳 → `UNDECIDABLE`，不得写 `FAIL` 冒充产品红。

**时间墙**：单案 ≤120s、整轮 ≤300s（§rules-MDLT §六）。真实 provider 模型 ID 固定 `deepseek-flash`。

---

## 9. 风险与未决项

| ID | 风险/未决 | 影响 | 建议处置 |
|---|---|---|---|
| **R1** | 默认搜索 provider = `deepseek` vs `exa` | 决定开箱可用性：deepseek 必有 key，exa 多数环境没有 | **呈人类裁决**（本文建议 deepseek） |
| **R2** | `execution._model_messages` 从「纯字符串 content」改为「可多段」 | 核最深处改动，历史回放 + 幂等指纹（`:1045 payload_fingerprint`）都可能受影响 | 严格「有 attachments 才多段」；`payload_fingerprint` 需把 attachments 纳入指纹，否则同 text 不同附件被误判幂等重放 |
| **R3** | 哨兵/密钥外泄 | GUI 若把 key 写进 `.eureka/config/settings.json` = 明文入库 | 强制 safeStorage；CI 加「`settings.json` 禁含 `api_key`/`apiKey` 键」的静态检查 |
| **R4** | 无代理支持 | 企业网络下 Exa/DeepSeek 可能不可达；且 guardian 消毒名单**删除**全部代理变量（`kernel_guardian.py:169-174`） | 一期明确「不支持代理」并在 P0 给出可判定失败；二期评估「核内显式代理配置」 |
| **R5** | `ToolKind`（代码）与 schema `kind` 枚举（`fs`）已不同步 | 本批改 schema 会顺带触碰既有偏差 | 本批只加两值；偏差单独立项登记，不顺手修（避免混批） |
| **R6** | `websearch` 与参考核「同名不同义」 | 参考核有 `livecrawl/type/contextMaxCharacters` 仅 exa 生效；DeepSeek 无对应语义 | 参数保留但对 deepseek **静默忽略**并在描述里写明（否则模型会以为生效） |
| **R7** | 结果字节上限 2MiB 是拍定值 | 太小会截断长文档；太大撑爆 context | 以 `EUREKA_WEBFETCH_MAX_BYTES` 可配；P2 用真实样本标定后回填 |
| **R8** | GUI 批次归属（§4.2.1 逐文件列名） | 新增 `EurekaSearchSettings.tsx` / `EurekaFilesService.ts` / preload 方法**不在现有授权清单** | 实施前须把新文件登记进 `cherry-write-surface.md`（A/D 组模板），否则不可写 |
| **R9** | 附件在 TUI 的 `transcript` 数据模型 | `push_user` 只吃文本（`event_adapter.rs:432`） | 新增 `push_user_attachment` 独立函数，不复用文本段 |
| **R10** | DeepSeek Files 文件生命周期（`expires_at`） | 过期后 `file_id` 失效 → 历史会话再跑会 400 | `_model_messages` 前校验；失败给 typed `attachment_expired` 并提示重传 |

---

## 10. 分批实施建议

**依赖图（→ = 必须先完成）**

```
B1 核工具面（websearch/webfetch + provider 抽象 + fake provider 测试）
   ├→ B2 桥 /api/files*（可并行，只要 C2 schema 先落）
   │     └→ B3 prompt attachments 三跳透传（依赖 B2 出 file_id）
   │           └→ B4 核 _model_messages 多段 content + 历史回放（依赖 B3）
   ├→ B5 GUI 工具卡归一化 + traceKindOf（独立，不依赖 B2/B3）
   └→ B6 TUI tool_icon + 参数行（独立）
B7 GUI 专项配置面（依赖 R1 裁决 + R8 授权）
B8 GUI 附件上传 UI（依赖 B2 + B7 的 purpose 默认值）
B9 契约批次（C1+C2+C3 一次 s0601 MINOR，**B2/B4/B5 的阻塞前置**）
```

**批次划分（建议 5 批）**

| 批 | 内容 | 可并行 | 前置 | 预估风险 |
|---|---|---|---|---|
| **批 0** | 契约 C1+C2+C3 一次 s0601 MINOR（Geass 执行） | 否（串行闸门） | 人类批准 | 低 |
| **批 1** | B1 核工具面（含 fake provider + 白名单/超时/上限/安全） | 与 B5/B6 并行 | 批 0 的 C3（`message.user.attachments` 只 `_model_messages` 需要，B1 可先起） | 中（三 transport 差异） |
| **批 2** | B5 GUI 归一化 + B6 TUI 渲染 | 并行 | 无 | 低 |
| **批 3** | B2 桥一 `/api/files*` + 计数 + 错误映射 | 与批 2 并行 | 批 0 C2 | 中（multipart/顺序/大文件） |
| **批 4** | B3+B4 附件全链路（桥透传 → 适配器 parts → 核多段 content + 回放） | 否（串行，最深） | 批 3 | **高**（R2） |
| **批 5** | B7 配置面 + B8 上传 UI | 二者串行（B8 依赖 B7 的 purpose 默认） | R1 裁决 + R8 授权 + 批 3 | 中 |

**并行建议**：批 1 / 批 2 / 批 3 三者**写面互不相交**（核 `builtin_tools.py` / renderer+TUI / 桥 `u0_http_bridge.py`），可在批 0 后同时开三条线；批 4 必须独占（跨三层，冲突面最大）。

**每批闭合前置**：通道 A 全绿 + 该批对应的 MDLT 子谱（批 1 → 谱 1；批 3/4 → 谱 2）`PASS`；两通道缺一不得进人类活测（§4.13 双通道闸门）。

---

## 附：本文的取证方式与可信边界

- 所有 `file:line` 均由本次只读检索实测（`grep`/`read`），未做任何写操作。
- 未实测项已显式标 `当前不可判定`：C6（`frames.schema.json` 是否枚举 tool 名）、TUI 附件渲染的具体测试基线行号。
- 未核对项：`en-us.json` 是否已有 `message.tools.WebFetch/WebSearch`（只核了 `zh-cn.json:761-765`）。
- 本文**不含**任何真实网络调用（未消耗 API 费用）。
