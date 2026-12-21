# W1b — 新核联网工具（websearch / webfetch）证据摘要

- 支线 / 角色：W1b 叶（实现 + 自测），委派方 = 主线程
- 时间：2026-11-29
- 代码面：**add-only**（白名单 / TOOL_SPECS / `_run_*` / dispatch 追加）；既有 10 工具语义与描述未改
- 变更档：由主线程统一维护（本叶写面不含 `.trae/documents/`）

## 一、改动清单（文件 + 行区间）

| 文件 | 行区间 | 内容 |
|---|---|---|
| `modules/模块i_EurekaProkaryon/session/builtin_tools.py` | 56–58 | 新增 `import html` / `socket` / `urllib.parse`（原有 import 未动） |
| 同上 | 45–53（docstring） | 追加联网工具纪律条目（纯文档） |
| 同上 | 77–78 | `ALLOWED_TOOL_NAMES` 追加 `"websearch", "webfetch"` |
| 同上 | 360–407 | `TOOL_SPECS` 追加两个 spec（`websearch` / `webfetch`） |
| 同上 | 1648–2190 | 联网实现块：env 常量 / provider 解析 / `_http_post_json` / `_http_get` / HTML 最小处理 / 结果归一 / MCP 双形态解析 / deepseek search+fetch / `_run_websearch` / `_run_webfetch` |
| 同上 | 2256–2264 | `dispatch_tool` 追加 `websearch` / `webfetch` 分支（`*_internal_error` 兜底） |
| `modules/模块i_EurekaProkaryon/session/test_web_tools.py` | 新建（584 行） | 35 个用例（provider 矩阵 / exa / parallel / deepseek / direct fetch / 失败码 / 取消 / 本地协议层 / 登记表） |
| `modules/模块i_EurekaProkaryon/session/test_task_bash.py` | 236–242 | **仅**更新工具名元组精确断言（追加 2 个新工具） |
| `test_reports/search_capability/w1b/*` | 新建 | 本文件 + `RED_pytest.txt` + `GREEN_pytest.txt` + `REGRESSION_pytest.txt` |

`test_tool_intent.py` / `test_search_tools.py` / `test_governance_file_tools.py` / `test_execution.py` **无需改动**（断言从注册表派生或只判包含关系）。

## 二、两工具参数与 provider 解析

### websearch
| 参数 | 必填 | 语义 |
|---|---|---|
| `query` | **是** | 非空字符串（去首尾空白） |
| `numResults` | 否 | int，默认 8，clamp 到 1..20 |
| `type` | 否 | enum `auto\|fast\|deep`（仅 exa 语义；其它 provider 忽略） |

provider 解析（确定性）：
1. `EUREKA_SEARCH_PROVIDER` ∈ `auto|exa|parallel|deepseek`（默认 `auto`）；
2. 未设时读 `.eureka/config/search_and_files.json` 的 `search.provider`（存在且合法才用；文件缺失/非法 JSON 不报错）；
3. `auto`：`EXA_API_KEY` → exa；否则 `PARALLEL_API_KEY` → parallel；否则 `DEEPSEEK_API_KEY` / `EUREKA_DEEPSEEK_API_KEY` → deepseek；
4. 全无（或显式 deepseek 缺 key）→ **fail-loud** `search_provider_unavailable`，不静默空返回。

返回：`{ok, name:"websearch", content:{provider, query, results[{title,url,snippet,summary,date,site_name}], count, truncated}}`。
- Exa：`https://mcp.exa.ai/mcp`（有 key 时 `?exaApiKey=<key>`），JSON-RPC `tools/call` / `web_search_exa` / `{query,type,numResults,livecrawl:"fallback"}`。
- Parallel：`https://search.parallel.ai/mcp`，`tools/call` / `web_search` / `{objective,search_queries:[query],session_id?}`；`Authorization: Bearer` **仅在有 key 时**出现。
- DeepSeek：`POST {base}/v1/tools/search`，Bearer；请求 `{query,count,need_content:false}`；响应 `results[]` 白名单映射（`content` / `site_icon` / `authority` 不入返回）。
- MCP 响应双形态：整体 JSON → 逐行 `data: ` SSE 帧（对齐参考核 `parseResponse`）。
- 上限：条数 ≤ numResults；snippet ≤500、summary ≤2000（截断加 `…`）；总 payload ≤200KB；任一截断置 `truncated=true`。
- 失败码：`search_provider_unavailable` / `search_timeout` / `search_http_<status>` / `search_bad_response` / `search_cancelled` / `search_internal_error`。

### webfetch
| 参数 | 必填 | 语义 |
|---|---|---|
| `url` | **是** | 绝对 `http://` / `https://`（`file:` / `javascript:` / `data:` / `ftp:` / 空 host 一律 `fetch_bad_url`） |
| `format` | 否 | enum `markdown\|text\|html`（默认 markdown） |

provider：`EUREKA_FETCH_PROVIDER` ∈ `auto|direct|deepseek`（默认 auto）；auto = 有 deepseek key → deepseek，否则 direct。
- `direct`：标准库 `urllib`（无新依赖），5 次重定向上限，25s 超时，`EUREKA_FETCH_MAX_BYTES`（默认 2MB）；非文本 MIME → `fetch_unsupported_content_type`；HTML 最小处理（去 script/style/noscript，块级标签转换行；`format=html` 原样；`markdown` 仅标题降为 `#`，**非**完整 turndown）。
- `deepseek`：`POST {base}/v1/tools/fetch` `{url}` → `{title, content}`；`content` 受 max bytes 截断。
- 失败码：`fetch_bad_url` / `fetch_timeout` / `fetch_http_<status>` / `fetch_unsupported_content_type` / `fetch_too_large` / `fetch_cancelled` / `fetch_internal_error`。

### 共性
- 均 `additionalProperties: false`、typed error、永不抛；`context["session"].halt`（可用时）→ `*_cancelled`。
- 超时 25s，`EUREKA_SEARCH_TIMEOUT_S` / `EUREKA_FETCH_TIMEOUT_S` 可覆写。
- key 不打印、不落盘；错误 detail 不含 key（仅状态码 / 类型名）。
- 网络经模块级 `_http_post_json` / `_http_get`，测试 monkeypatch 注入（不发真实请求）。
- 两条 description 均写明：优先于 bash `Invoke-WebRequest`；websearch 消耗 provider 配额；webfetch 仅 http/https。

## 三、红先证（先红后绿）

1. **红**：先只写 `test_web_tools.py`（工具未实现）跑一次 → `RED_pytest.txt`：**36 failed in 1.90s**；失败形态 = `assert 'tool_not_allowed' is True` / `AttributeError: module has no attribute '_http_get'` / `KeyError: 'websearch'`（spec 未登记）。
   （红跑时含 1 个后被合并的空 URL 用例，故红 36 / 绿 35，属用例整理，非删断言。）
2. **绿**：实现后同文件 → `GREEN_pytest.txt`：**35 passed in 1.45s**。

## 四、测试数字

| 套件 | 结果 | 日志 |
|---|---|---|
| `test_web_tools.py`（新增） | **35 passed** | `GREEN_pytest.txt` |
| `test_search_tools.py` + `test_task_bash.py` + `test_tool_intent.py` + `test_governance_file_tools.py` + `test_execution.py`（回归） | **138 passed** | `REGRESSION_pytest.txt` |

新文件覆盖点：
1. provider 矩阵（无 key fail-loud / EXA→PARALLEL→DEEPSEEK 优先级 / 显式覆盖 / 显式 deepseek 缺 key / 配置文件 provider + env 优先）；
2. Exa 请求体 + URL（无 key / key 编码）+ SSE 双形态 + 默认 numResults=8/type=auto；
3. Parallel Bearer 仅 key 存在时出现 + objective/search_queries；
4. DeepSeek search 请求体 + 字段映射 + snippet/summary 截断 + 条数截断 + base URL 覆写；
5. webfetch direct：HTML 去 script/style、`format=html` 原样、非 200、超大、非文本 MIME、非 HTML 透传；
6. webfetch deepseek 请求/映射 + 显式 direct 忽略 key；
7. 超时（search / fetch）与 halt 取消（取消先于网络，零请求）；
8. 本地 `http.server`：`_http_get` 真实 urllib 路径（302 重定向 / 404 / final_url）+ webfetch 端到端；
9. 登记表与 spec（required / properties / additionalProperties=false / description 关键约束）。

## 五、真实网络连通性（零成本，不带 key）

`socket.create_connection(("api.deepseek.com", 443), 5)` → **reachable 0.018s**（仅 TCP 可达性；未发送任何请求、未读取/携带任何 key）。

## 六、残余风险 / 需主线程裁决

1. **Exa / Parallel 真实响应未验证**（本叶无 key、按纪律不做真实 provider 调用）：MCP `result.content[].text` 的内容形态按「JSON → 常见 results/items 键 → 自然语言单条 snippet 兜底」容错解析；真实返回若是带引用的 markdown 长文，会被归一为单条 `{title:"",url:""}` 结果。建议主线程 MDLT 用真实 key 各跑一次并据实校准 `_parse_mcp_results`。
2. **Exa 公共 MCP 是否免 key 可用未经实测**：无 key 时按参考核直接访问 `https://mcp.exa.ai/mcp`；若真实端点要求鉴权，显式 `provider=exa` 会得到 `search_http_401/403`（typed，不静默）。
3. **HTML→markdown 是最小近似**（仅标题前缀 + 段落文本），不产出链接/列表/代码块等完整 markdown；description 已如实声明。
4. **`format=text` 对 `application/json` 等文本 MIME 原样返回**（不强行剥标签），与「去标签」只在 HTML 上生效一致。
5. **payload ≤200KB 守卫在 numResults≤20 + snippet/summary 上限下达不到**（最大约 60KB），属防御性上限，无对应单测。
6. **未知 `EUREKA_SEARCH_PROVIDER` / `EUREKA_FETCH_PROVIDER` 值按 auto 处理**（不新增未定义错误码）；若需 fail-loud 请裁决。
7. **显式 `EUREKA_FETCH_PROVIDER=deepseek` 但无 key** → `fetch_internal_error(detail=deepseek_api_key_missing)`（任务错误码集合无 `fetch_provider_unavailable`，故复用 internal，且不静默降级 direct）。
8. **未接桥/GUI/TUI**：本叶只交付核层工具面与单测；真实 provider 的端到端验收按委派契约留给主线程 MDLT。
