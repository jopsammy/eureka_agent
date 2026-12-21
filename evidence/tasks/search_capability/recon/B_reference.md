# B 参考语义与可复用搜索基建

> 侦察范围：参考核 `opencode/packages/opencode/src/tool/` + 本仓 cherry/modules/public。只读静态分析，未运行代码、未联网。
> 证据格式：`file:line`。参数 schema 与数值均逐字取自源码。

## 0. 结论摘要（≤10 条，带证据）

1. **grep/glob 均走 ripgrep（rg）子进程**，不是 Node 递归。核心适配器 `opencode/packages/core/src/ripgrep.ts`；grep 用 `--json`，glob 用 `--files`。（`ripgrep.ts:280-334` / `217-248`）
2. **grep 结果上限固定 100**（`ripgrep.grep limit:100`），输出按路径分组 `Found N matches` + `  Line X: text`；超限提示 "more matches available"。（`grep.ts:63-68,80-101`）
3. **grep 只显式排除 `**/.git/**`**（`--glob=!**/.git/**`），不显式排除 node_modules；`--hidden --no-messages`。（`ripgrep.ts:284-295`）
4. **glob 支持 `**`**（直接透传 rg `--glob`），上限 100，只排除 `.git`，无显式排序。（`glob.ts:49-51`；`ripgrep.ts:222-230`）
5. **read：默认 2000 行 / 单行截断 2000 字符 / 字节上限 50KB / 二进制检测 / 图片 PDF 附件**。常量逐字：`DEFAULT_READ_LIMIT=2000, MAX_LINE_LENGTH=2000, MAX_BYTES=50*1024, SAMPLE_BYTES=4096`。（`read.ts:13-19,162,182-227`）
6. **webfetch：5MB 上限、默认 30s、最大 120s，turndown 转 markdown、htmlparser2 抽文本**；代码只校验 `http(s)://` 前缀，**并不自动升级 https**（与 txt 描述不一致）。（`webfetch.ts:9-11,35-37,182-192`；对照 `webfetch.txt:10`）
7. **websearch provider = exa | parallel**，经 MCP JSON-RPC `tools/call`，超时 **25 秒**；Parallel 支持可选 `PARALLEL_API_KEY` Bearer。（`websearch.ts:27,60-97`；`mcp-websearch.ts:4-7,69-96`）
8. **truncate 通用落盘：2000 行 / 50KB，写 `Global.Path.data/tool-output`，7 天保留**，提示语引导用 Grep/Read/Task。（`truncate.ts:13,15-17,129-131`；`truncation-dir.ts:4`）
9. **本仓 cherry 的 web 搜索在 renderer**（依赖 redux store/localStorage），**ripgrep 全仓搜索在 cherry 主进程**（`child_process.spawn` 自带 rg）；kernel 进程都不能直接 import 复用，需桥代理或 IPC。（`WebSearchService.ts:92,162-170`；`ripgrepSearch.ts:215,496`）
10. **public/schema 已有搜索相关契约**：`ide_panel/ipc.schema.json` 定义 `ide-panel:search` 请求/响应（E19，cherry 主进程 IPC）。（`ipc.schema.json:132,148,329`）

## 1. 参考核搜索工具语义表（逐字参数/上限）

| 工具 | 参数 schema（逐字） | 输出 / 上限 | 权限键 | 关键实现要点 |
|---|---|---|---|---|
| **grep** | `pattern:string`(必填), `path?:string`, `include?:string`（`grep.ts:10-18`） | 文案 `Found {N} matches` + `{path}:` 分组 + `  Line {n}: {text}`；`limit=100`，超限 truncated 提示（`grep.ts:63-68,80-101`） | `grep`（`grep.ts:39-48`） | rg `--json --hidden --no-messages --glob=<include> --glob=!**/.git/**`；空 pattern 抛错；非法正则→`InvalidPatternError`（`ripgrep.ts:151-153,197-199`；`grep.ts:35-37`）；不可解 record 计数告警不失败（`ripgrep.ts:79-100`） |
| **glob** | `pattern:string`(必填), `path?:string`（`glob.ts:10-15`） | 绝对路径逐行；空结果 `No files found`；`limit=100`，超限 `truncated: showing first 100`（`glob.ts:49-63`） | `glob`（`glob.ts:28-36`） | rg `--files --glob=<pattern> --glob=!**/.git/**`（支持 `**`）；**无显式排序**（未传 `--sort`），顺序为 rg 默认；path 为文件则抛错（`glob.ts:41-43`；`ripgrep.ts:222-230`） |
| **read** | `filePath:string`(必填,绝对), `offset?:NonNegativeInt`, `limit?:NonNegativeInt`（`read.ts:28-36`） | 文件行前缀 `{n}: {text}`；目录逐条（子目录尾 `/`）；默认 2000 行；单行 >2000 字符截断加 `... (line truncated to 2000 chars)`；字节上限 50KB 时提示用 offset 续读；越界 offset 报错（`read.ts:13-17,162,331-351`） | `read`（`read.ts:255-260`） | 二进制检测：扩展名白名单 + NUL + 不可打印比 >0.3（`read.ts:182-227`）；图片/PDF 以 base64 data URL 附件返回（`read.ts:306-325`）；先读 4096 样本嗅探 MIME（`read.ts:301-303`） |
| **webfetch** | `url:string`(必填), `format?:'text'\|'markdown'\|'html'`(默认 markdown), `timeout?:number`(秒, max 120)（`webfetch.ts:13-22`） | 5MB 上限；超限抛 "Response too large"；超时抛 "Request timed out"；图片为附件（`webfetch.ts:96-124`） | `webfetch`（`webfetch.ts:39-48`） | `MAX_RESPONSE_SIZE=5MB, DEFAULT_TIMEOUT=30s, MAX_TIMEOUT=120s`（`webfetch.ts:9-11`）；markdown=turndown（`182-192`）、text=htmlparser2（`158-180`）；Cloudflare 403 challenge 用 UA=opencode 重试（`79-91`）；URL 非 http(s) 抛错（`35-37`），**不自动升级 https** |
| **websearch** | `query:string`(必填), `numResults?:number`(默认8), `livecrawl?:'fallback'\|'preferred'`(默认fallback), `type?:'auto'\|'fast'\|'deep'`, `contextMaxCharacters?:number`(默认10000)（`websearch.ts:10-25`） | 返回 provider 文本或 "No search results found..."（`websearch.ts:133-139`） | `websearch`（`websearch.ts:119-131`） | provider=exa/parallel（`websearch.ts:27`）；选择：env `OPENCODE_WEBSEARCH_PROVIDER` > flags > session checksum%2（`30-37`）；经 `McpWebSearch.call` 超时 **"25 seconds"**（`78,95`）；parallel 可选 `PARALLEL_API_KEY` Bearer（`54-58`） |
| **mcp-websearch**（辅助） | `SearchArgs{query,type,numResults,livecrawl,contextMaxCharacters?}`；`ParallelSearchArgs{objective,search_queries[],session_id?,model_name?}`（`mcp-websearch.ts:43-56`） | 解析直 JSON 或 SSE `data: ` 行的 `result.content[].text`（`30-41`） | — | `EXA_URL`（有 `EXA_API_KEY` 时附 `?exaApiKey=`）/`PARALLEL_URL=https://search.parallel.ai/mcp`（`4-7`）；JSON-RPC 2.0 `tools/call`（`58-67`） |
| **truncate**（内部服务） | `Options{maxLines?,maxBytes?,direction?:'head'\|'tail'}`（`truncate.ts:22-26`） | 超限→写盘并返回预览+提示（`truncate.ts:85-141`） | — | `MAX_LINES=2000, MAX_BYTES=50KB`（`15-16`）；落盘 `Global.Path.data/tool-output`（`truncation-dir.ts:4`）；保留 7 天（`13`）；有 task 工具时提示委托 explore（`129-130`） |
| **registry**（注册面） | 映射 `tool.id`→工具（`registry.ts:204-244`） | builtin 列表含 grep/glob/read/edit/write/fetch(webfetch)/search(websearch)/task/skill/patch（`226-244`） | 权限键在各自 `ctx.ask` 内，非 registry | websearch 仅当 `providerID===opencode` 或 flags.exa/parallel 才可见（`58-60,288-290`）；patch 与 edit/write 按模型互斥（`292-295`） |
| **edit**（相邻缺口） | `filePath:string`(必填,绝对), `oldString:string`, `newString:string`(须与 old 不同), `replaceAll?boolean`（`edit.ts:47-56`） | 成功文案 + LSP 诊断（`edit.ts:232-247`） | `edit`（`edit.ts:120-128,181-189`） | **唯一匹配约束**：`index!==lastIndex` 则跳过→最终 "Found multiple matches" 抛错；未找到→"Could not find oldString"；oldString==newString 抛错；多级模糊 replacer 兜底（`edit.ts:718-765`）。**注意残留 debug：向 `127.0.0.1:7777/event` POST**（`edit.ts:102-119,163-180`） |
| **write**（相邻缺口） | `content:string`, `filePath:string`(须绝对)（`write.ts:20-25`） | "Wrote file successfully." + LSP 诊断（`write.ts:74-100`） | `edit`（write 复用 edit 键，`write.ts:54-62`） | 无唯一匹配概念（整文件覆盖）；BOM 保留（`47-49`） |

## 2. 可复用基建盘点（表）

| 基建 | 进程位置 | 可用性 | 证据 |
|---|---|---|---|
| cherry `WebSearchTool.ts`（`builtin_web_search`） | renderer | **仅 renderer**（依赖 `@renderer/services`、redux） | `WebSearchTool.ts:1-5,37-45`；name 常量 line 8；最多 3 query line 10 |
| cherry `WebSearchService.ts`（搜索编排 + RAG/cutoff 压缩） | renderer | **仅 renderer**（`store.getState().websearch`） | `WebSearchService.ts:92,155-171,514-548` |
| cherry `webSearchProviders.ts`（provider 列表） | renderer（配置常量） | 数据可读；调用需 renderer | `webSearchProviders.ts:68-125` |
| cherry `store/websearch.ts`（Redux slice） | renderer | 仅 renderer；persist 到 localStorage | `store/websearch.ts:63-76`；persist `store/index.ts:21,54,69,87` |
| cherry `providers/WebSearchProvider/*`（各 provider 实现） | renderer | 仅 renderer（`fetch`/ExaClient） | `BaseWebSearchProvider.ts:33-53`（key 轮换 `window.keyv`）；`ExaMcpProvider.ts:44-46,85-93`（MCP 25s 免 key）；`ExaProvider.ts:12-20`（需 key） |
| cherry `main/mcpServers/brave-search.ts` | **主进程 MCP server** | 可被主进程/任何 MCP 客户端调用；**需 `BRAVE_API_KEY`** | `brave-search.ts:291-299`（构造校验 key）；`net.fetch` line 164；限速 1/s、15000/月 line 66-88 |
| cherry `main/services/idepanel/ripgrepSearch.ts`（`searchWorkspace`） | **主进程** | 需 `child_process.spawn`；kernel（python/其它进程）不可直接 import，需 IPC/桥代理 | `ripgrepSearch.ts:215,328-402,496-601`；上限 `maxHits=1000`(40)、`filenameMaxLines=500k`(43)、`overall 5s`(46)、`nodeWalk 20k`(49)、`threads=2`(58)、`max-filesize 2M`(65)、内容最小 2 字符(73)；排除 `TREE_IGNORED_DIRS`（node_modules 等，`346`） |
| 模块8 `IdeSearchBar.tsx`（IDE 搜索 UI） | renderer（模块8） | 仅 renderer，消费 `ide-panel:search` IPC | 命中文件 `modules/模块8_IDE协同面/src/IdeSearchBar.tsx`（grep 命中）；IPC 契约见 `public/schema/ide_panel/ipc.schema.json:132,148,329` |
| 模块9 `fsWatchAdapter.ts` / `shared/ignoreRules.ts` | 主进程（监视宿主） | 文件**监视**与 ignore 规则，**非文本搜索** | `modules/模块9_IDE监视宿主/src/host/engine/fsWatchAdapter.ts`、`src/shared/ignoreRules.ts`（grep 命中） |
| 模块10 黑盒真相感知 | 主进程（感知） | **无搜索能力**（会话事件采集） | `modules/模块10_黑盒真相感知/src` 无 search/grep/glob 命中 |
| 模块16 `completion/scan.rs` + `score.rs` | Rust 库（TUI 内） | 有界 BFS 文件索引 + fzf 子序列打分；**Rust 库，非 TS/py 可直接调**（需构建/绑定） | `scan.rs:16`（SKIP_DIRS 含 `.git,target,node_modules,.trae,.eureka`）、`mod.rs:22-31`（`MAX_ENTRIES=200000, MAX_DEPTH=16, shallow=3, DEFAULT_LIMIT=50, MAX_LIMIT=200`）、`score.rs:13-26`（`score_path`） |
| `public/schema/ide_panel/ipc.schema.json` | 契约 | 已有 `ide-panel:search` 请求/响应定义（cherry 主进程 IPC） | `ipc.schema.json:132,148,329` |

## 3. 后端选项事实层（不推荐，只列事实）

- **Exa MCP 端点**：`https://mcp.exa.ai/mcp`；若设 `EXA_API_KEY` 则请求 URL 追加 `?exaApiKey=<key>`；**无 key 也可直连**（公开 MCP，JSON-RPC `tools/call` name=`web_search_exa`）。（`mcp-websearch.ts:4-6`；`websearch.ts:83-96`）
- **Parallel MCP 端点**：`https://search.parallel.ai/mcp`；**key 可选**——有 `PARALLEL_API_KEY` 时加 `Authorization: Bearer`，否则仅 `User-Agent`。（`mcp-websearch.ts:7`；`websearch.ts:54-58`）
- **cherry provider id 列表（逐字）**：`zhipu, tavily, searxng, exa, exa-mcp, bocha, local-google, local-bing, local-baidu, querit`（`webSearchProviders.ts:68-125`）。鉴权事实：
  - 需 apiKey：`zhipu / tavily / exa / bocha / querit`（provider 对象含 `apiKey` 字段）；
  - `searxng`：`basicAuthUsername/basicAuthPassword`；
  - 免 key：`exa-mcp`（默认 `apiHost=https://mcp.exa.ai/mcp`）、`local-google / local-bing / local-baidu`（拼 URL，浏览器式）。
  （`webSearchProviders.ts:10-125`；`BaseWebSearchProvider.ts:33-53`）
- **新核直连外部搜索 API 需注意（待核验）**：
  - 需 env：`EXA_API_KEY` / `PARALLEL_API_KEY`（或所选 provider 的 key）；
  - 网络出口在**核进程**（python 新核直连）或**桥进程**（走 `/api/search` 代理）；
  - 是否与 `EUREKA_ISOLATION` / env sanitize 冲突：**待核验**（本侦察未追该机制源码）。
- **桥代理 `/api/search` 可行性**：桥路由为**正则表驱动**——`_ROUTES`（`u0_http_bridge.py:6139-6281`）+ `_BP2_NATIVE_ROUTES`（`6263-6281`），分发循环 `for pattern,route_method,handler_name in self._ROUTES + self._BP2_NATIVE_ROUTES`（`6483-6487`）。新增端点 = 追加一条 `(re.compile(...), "POST", "_handle_search")` + 一个 handler 方法，**框架层面便于加**（HTTP 框架本身不涉及搜索逻辑）。

## 4. 对"给新核补搜索"的语义建议（仅事实推导，标注推断）

- **建议抄 grep / glob / read 三者语义**（推断：它们覆盖"找文件/找内容/看内容"最小闭环，且都是 rg + 明确数值上限，最易在新核对齐）：grep `pattern/path/include` + limit 100 + 按路径分组输出；glob `pattern/path` + `**` + limit 100；read offset/limit + 单行 2000 + 50KB + 二进制检测。
- **webfetch 若要抄**：注意代码与 txt 不一致——参考实现**不自动升级 https**，只校验 `http(s)://`，且 5MB/30s/120s 是硬上限；HTML→markdown 用 turndown。（推断：新核宜显式决定是否补 https 升级，语义以源码为准。）
- **websearch 若在新核直连**：语义 = MCP JSON-RPC `tools/call` + 25s 超时；Exa 免 key、Parallel key 可选。这是"三条路线"的事实差异（见 §5）。（推断：直连 vs 桥代理需权衡网络出口与隔离；事实层已列出。）
- **truncate 语义可复用思路**：任何大输出（grep/read/搜索）统一走"超 2000 行/50KB→写盘→给预览+续读提示"，避免撑爆上下文。（推断：新核可自建等价落盘策略。）
- **edit 缺口**：新核无 edit 是相邻缺口；参考语义 = `oldString/newString` 唯一匹配（多匹配必须报错而非猜），write = 整文件覆盖（新核已具备 write）。

## 5. 待主线程裁决的问题

1. **websearch 三条路线选哪条**（事实已备，不代为决策）：
   - (A) 新核**直连** Exa/Parallel MCP（免 key/可选 key，25s，网络出口在核进程）；
   - (B) 走**桥代理 `/api/search`**（复用 `u0_http_bridge.py` 路由表，网络出口在桥进程，绕开核隔离问题）；
   - (C) **复用 cherry renderer websearch**（仅 renderer，kernel 不可直接调，需跨进程桥接——成本最高）。
2. **新核 grep/glob 的 excluded dirs 口径**：参考核 grep/glob **仅排除 `.git`**（不排 node_modules）；而 cherry 主进程 `searchWorkspace` 排除 `TREE_IGNORED_DIRS`（含 node_modules）。新核要对齐哪一个口径？
3. **是否补 https 自动升级**：参考 webfetch 源码不升级（txt 声称升级，存在文实不符）——新核是否需要该行为需明确。
4. **edit 是否纳入本轮**：新核当前无 edit；本任务是"补搜索"，edit 为相邻缺口，是否同批处理？
5. **websearch 输出形态**：参考核直接返回 MCP `result.content[].text` 原文（非结构化 JSON）；新核是否要结构化（title/url/content）？
6. **参考核 edit.ts 残留 debug 外发**（`edit.ts:102-119,163-180` 向 `127.0.0.1:7777/event` POST）——仅登记事实，供主线程判断是否影响"参照基线洁净度"。
