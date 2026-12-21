---
timestamp: "2026-12-19 12:00:00"
issue_id: "模块i_EurekaProkaryon-20261219-01"
status: "已完成"
related_files:
  - "D:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "D:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_web_tools.py"
  - "D:/eureka_agent/test_reports/release_1_0_0_e/search_group/runtime/pytest_runtime.txt"
  - "D:/eureka_agent/test_reports/release_1_0_0_e/search_group/runtime/runtime_evidence.md"
  - "D:/eureka_agent/test_reports/release_1_0_0_e/search_group/runtime/live_probe_exa.txt"
affected_modules: ["模块i_EurekaProkaryon"]
---

# 免费搜索与 DeepSeek 方案及配置路径修复

## 第一章：问题分析

### 问题现象

1. `websearch` 默认 `auto` 仅按 env key 选路，无任何 key 时直接 `search_provider_unavailable`；用户无法零配置使用免费搜索。
2. 搜索方案值域仍为 `auto|exa|parallel|deepseek`，与 UI 设置页新契约（`free|deepseek`，默认 `free`）不一致；旧值未归一。
3. 配置文件只从模块级 `REPO_ROOT` 读取，未优先读取会话工作根（`CURRENT_REPO_ROOT`），也未兼容 `EUREKA_PROJECT_ROOT`，导致会话级 `search_and_files.json` 不生效。
4. DeepSeek 搜索 / 抓取 key 仅从 env 读取，未兼容 `EUREKA_PROVIDER_KEYS_PATH` 覆盖文件；key 热更新不生效。
5. `webfetch` direct 请求使用 `eureka-agent` UA 与 `Accept: */*`，易被站点 403 拦截。
6. **续接轮真实探针发现**：Exa 公共 MCP（`mcp.exa.ai/mcp`）对 `web_search_exa` 返回的是 3 段纯文本（`Title:/URL:/Published:/Author:/Highlights:`，块间以 `---` 分隔），不是 JSON；`_parse_mcp_results` JSON 失败后整体退化为单条 `{"snippet": stripped}`，导致结果只有 1 条、`title`/`url` 为空、内容被 500 字符截断。Parallel 公共 MCP 返回正常 JSON（主线程实测 0.9s / 3 条）。

### 影响范围

- 模块 i_EurekaProkaryon 会话工具面：`websearch` / `webfetch` 的 provider 解析、配置文件读取、限流/抓取请求头与 key 来源；MCP 搜索响应解析（Exa 纯文本块）。
- 共享契约：`<session workspace root>/.eureka/config/search_and_files.json` 的 `search.provider` 读取口径。

### 根因分析

- `builtin_tools.py` 原 `_resolve_search_provider`（旧 7013-7032）把 `auto` 绑定到 env key 优先级 `EXA → PARALLEL → DEEPSEEK`，没有免费无 key 通道与 FNV 选路。
- 原 `_load_search_and_files_config` 硬编码 `os.path.join(REPO_ROOT, SEARCH_CONFIG_REL_PATH)`，无候选根顺序。
- 原 `_deepseek_api_key` 只读两个 env，未接入 `_provider_keys_overlay`。
- 原 direct webfetch headers 为 `{"User-Agent": "eureka-agent", "Accept": "*/*"}`，未对齐 opencode `webfetch.ts` 的浏览器 UA / Accept / Accept-Language 与 403 重试。
- 原 `_parse_mcp_results`（续接轮前）只尝试 `json.loads`，失败即返回单条 snippet；未识别 Exa 公共 MCP 的纯文本多块结果格式。

## 第二章：修复方案

### 方案描述

1. **配置路径优先级**：`_search_config_candidates()` 按 `CURRENT_REPO_ROOT.get()` → `REPO_ROOT` → `EUREKA_PROJECT_ROOT`（若设置）顺序，取第一个实际存在的 `.eureka/config/search_and_files.json`；非法 JSON / 非对象返回 `{}`；每次调用重读不缓存。
2. **搜索方案值域**：`search.provider ∈ {"free","deepseek"}`，默认 `free`；旧值与未知值归一为 `free`。env `EUREKA_SEARCH_PROVIDER` 保留显式 `exa|parallel` 兼容测试 / 高级 env；`deepseek` 缺 key 返回 `(None, "deepseek_api_key_missing")`。`_resolve_search_provider` 签名 / 返回二元组保持兼容。
3. **免费搜索（free）**：按 opencode `selectWebSearchProvider` + `encode.ts checksum` 算法，以 `session_id` 的 UTF-16LE code units 做 FNV-1a 32-bit 校验和，偶数 → `exa`、奇数 → `parallel`，无 `session_id` → `exa`。`content.provider` 报实际 `exa`/`parallel`。Exa/Parallel key 可选：env 优先，其次 `EUREKA_PROVIDER_KEYS_PATH` overlay 同名项；无 key 时不加 `exaApiKey` / `Authorization`。请求形状保持与 opencode 对齐（`type`/`numResults`/`livecrawl=fallback`；Parallel `objective`/`search_queries`/`session_id`）。
4. **DeepSeek key overlay**：key 顺序 `DEEPSEEK_API_KEY` → `EUREKA_DEEPSEEK_API_KEY` → 显式 `EUREKA_PROVIDER_KEYS_PATH` JSON 中 `DEEPSEEK_API_KEY`；每次重读、坏 JSON fail-open、不打印 key。`webfetch` 的 deepseek fetch 共用同一解析。
5. **webfetch direct 加固**：浏览器 UA（Chrome/143）+ 按 format 的 Accept（markdown/text/html 对齐 opencode）+ `Accept-Language: en-US,en;q=0.9`；若 `status=403` 则用 UA `opencode` 重试一次；`_http_get` 签名与既有 404 等行为不变。
6. **文档描述同步**：更新文件头与 `websearch` 工具 description 中过时的 provider/auto 描述（保留既有 description 测试关键字）。
7. **Exa 纯文本多块解析（续接轮）**：`_parse_mcp_results` 保留 JSON/列表解析；JSON 失败时调用 `_parse_text_search_blocks`：
   - 仅按行 `---` 且下一非空行以 `Title:` 开头切块（正文 markdown `---` 不误切），首块可直接 `Title:`；
   - 每块提取 `Title:` / `URL:` / `Published:` / `Author:` / `Highlights:` 正文；输出 `{"title","url","snippet","date","site_name"}`；
   - `Published: N/A` → `date=None`；`Author: N/A` → `site_name` 回退 URL hostname（解析失败 → `None`）；`snippet` 交由既有 `_normalize_search_result` 按 500 字符截断；
   - 无任何 `Title:` 块 → 保持旧 fallback `[{"snippet": stripped}]`；空串 / 纯空白 → `None` 维持既有语义。

### 替代方案

- 保留 `auto` 并在无 key 时回退免费：被否——与冻结契约「默认 free、旧值归一 free」冲突，且 `content.provider` 语义含混。
- 从 opencode 动态拉取选路：被否——无必要网络依赖，且算法为纯函数可直接移植并与 Node 对拍。

### 风险评估

- 旧配置文件中 `exa|parallel` 归一为 `free` 属行为变化，属冻结契约要求；env 显式兼容可覆盖。
- 403 重试仅一次，不会放大请求；超时仍由外层 `TimeoutError` 处理。
- key overlay 坏 JSON fail-open 返回空 overlay，不泄漏文件内容。

## 第三章：实现步骤

- [x] 实读 `opencode/packages/opencode/src/tool/websearch.ts`、`mcp-websearch.ts`、`webfetch.ts`、`opencode/packages/core/src/util/encode.ts` 核对选路算法、请求形状与抓取请求头。
- [x] `builtin_tools.py` 常量区（6920-6961）：新增 `ENV_PROVIDER_KEYS_PATH`、`ENV_PROJECT_ROOT`、`FREE_SEARCH_PROVIDER`、浏览器 UA / Accept 表，默认 provider 改 `free`。
- [x] `builtin_tools.py`（6973-7012）：新增 `_provider_keys_overlay`、`_provider_api_key`，改 `_deepseek_api_key` 支持 overlay。
- [x] `builtin_tools.py`（7015-7044）：`_search_config_candidates` + `_load_search_and_files_config` 候选根读取。
- [x] `builtin_tools.py`（7083-7135）：`_normalize_search_provider`、`_free_search_provider`、重写 `_resolve_search_provider`。
- [x] `builtin_tools.py`（7413-7454）：`_mcp_search` 支持 `free` 与 overlay key。
- [x] `builtin_tools.py`（7470-7525）：`_run_websearch` 实际 provider 记账。
- [x] `builtin_tools.py`（7592-7604）：`_run_webfetch` direct 请求头与 403 重试。
- [x] `builtin_tools.py`（52-60、776-790）：文件头与工具 description 同步。
- [x] `builtin_tools.py`（7396-7471、7473-7491）：新增 `_parse_text_search_blocks`，`_parse_mcp_results` 接入纯文本多块解析并保留 JSON/fallback/空白语义。
- [x] `test_web_tools.py`：更新旧 provider 假设用例，新增 free FNV、无 key/带 key MCP、DeepSeek overlay、配置根优先级、webfetch 头部与 403 重试用例；续接轮新增 Exa 纯文本 3 块（含 `N/A` 与正文 markdown `---` 不误切）、长 Highlights 截断、JSON/fallback/空白语义保持用例。
- [x] 运行 `python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q`（PYTHONUTF8=1）并落盘证据；续接轮重跑 69 passed / 0 failed。
- [x] 续接轮可选真实探针：清空 key 子进程调用 free exa（session `ses_probe_20261219_b`），0.64s 返回 count=8、title/url 全非空，证据 `live_probe_exa.txt`。

## 第四章：预期效果

### 验证方式

- `python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q`，预期全部通过（本次 69 passed / 0 failed，rc=0）。
- 证据：`test_reports/release_1_0_0_e/search_group/runtime/pytest_runtime.txt`、`runtime_evidence.md` 与 `live_probe_exa.txt`。
- 真实探针（续接轮）：清空所有 key/env，session `ses_probe_20261219_b` → free exa，`ok=true`、`elapsed_s=0.64`、`count=8`，8 条 title/url 非空、`site_name` 合理（每条 `snippet_len=500` 因 Highlights 超长按既有上限截断，`truncated=true`）。
- FNV 算法与 Node 版 opencode `checksum` 对拍一致（`ses_demo`→exa、`ses_abc`→parallel、`😀`→exa）。

### 回滚方案

- 还原 `builtin_tools.py` 与 `test_web_tools.py` 上述行范围即可回到旧 `auto` 行为；本变更不涉及 `public/`、dist、配置迁移或落盘密钥。

---

## 三段交接

### (1) 工程过程

1. 实读 opencode 参考实现与 `builtin_tools.py` 现有联网代码、`test_web_tools.py` 全部既有用例、UI 设置页 `EurekaConfigSettings.tsx` 的归一化口径。
2. 落地契约 1/2/3/4/6：配置根优先级、provider 值域归一与免费选路、keyless MCP、DeepSeek key overlay、webfetch 请求头 + 403 重试、文档描述同步。
3. 更新/新增 `test_web_tools.py` 用例并运行通过。
4. 续接轮（task_id=`ses_d71052b70ffeTgstJjg66eLnuy`）：根据主线程真实探针发现，补 Exa 公共 MCP 纯文本多块解析（`_parse_text_search_blocks` + `_parse_mcp_results` 接入），新增 3 个解析/回退用例，重跑 pytest 69 passed，并对真实公共 Exa MCP 做一次无 key 探针验证 count=8、title/url 非空。

### (2) 交接状态

- 本叶交付单元状态：**已闭合**（pytest rc=0，69 passed / 0 failed，单测与真实 exa 探针证据已落盘）。
- 整体发布状态：**未闭合**（本叶不宣称整体发布闭合；UI 叶与集成链路另行闭合）。

### (3) 最终结果

- 改动文件：`builtin_tools.py`（52-60、776-790、6920-6961、6973-7012、7015-7044、7083-7135、7396-7491、7413-7454、7470-7525、7592-7604）；`test_web_tools.py`（环境清理、provider 矩阵、free FNV/MCP、Exa 纯文本多块、DeepSeek overlay、配置根优先级、webfetch 头部/403 重试用例）。
- 测试命令：`python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q`（workdir=`D:\eureka_agent`，`PYTHONUTF8=1`）→ rc=0，69 passed，0 failed。
- 真实探针：`ses_probe_20261219_b` → free exa，0.64s，`count=8`，title/url 全非空，无 key 泄漏。
- 产出物 / 证据：`test_reports/release_1_0_0_e/search_group/runtime/pytest_runtime.txt`、`runtime_evidence.md`、`live_probe_exa.txt`。
- 残余风险：单测网络均为 mock；真实探针本轮仅 Exa（Parallel 沿用主线程此前实测，DeepSeek 未真实联网）；长 Highlights 按既有 500 字符上限截断；旧配置文件 `exa|parallel` 归一 `free` 为有意行为变化；`EUREKA_PROJECT_ROOT` 回退未在真实打包运行态核验；UI 提示文案归 UI 叶。
