# 1.0.0-e 最终包独立复核报告

- 复核叶：`1.0.0-e` 独立复核叶（general 新会话；非实现 / 非打包者）
- 复核时间：2026-12-20（本地）
- 待复核产物：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-e-x64-setup.exe`
- 证据目录：`D:\eureka_agent\test_reports\release_1_0_0_e\final_verify\`

## 三值结论

- **本复核范围：`PASS`（已闭合）** —— 最终包身份、修复入包、指定测试、win-unpacked 独立 live 探针、集成契约均经独立实读 / 实算 / 实跑确认；阻断项 0。
- **完整发布：`未闭合`** —— 安装 / 首启 / UI 实机交互 / 干净机 / 代码签名均未在本叶验证（见「残余与未闭合」）。

## 边界声明

- 仅只读核对 + 短测试 / 隔离 live probe；未修改源码 / 配置 / 测试 / `dist` / `resources` / `version`。
- 写盘仅落在 `test_reports/release_1_0_0_e/final_verify/**`（含临时脚本与 JSON 证据）。
- 未读取真实 `provider_keys.json`，未打印密钥，未触碰真实 `D:\EurekaCache`；live probe 环境已清空 `EUREKA_*` / `EXA_API_KEY` / `PARALLEL_API_KEY` / `DEEPSEEK_API_KEY` / `PYTHONPATH` / `PYTHONHOME`。
- 每个命令 ≤5min；单个 live probe 子进程 timeout=30s（实测均 <1.1s）。

---

## 1. 产物 / dist / 归档

| 项 | 独立实测值 | 结论 |
|---|---|---|
| setup size / mtime | `806,425,957` B / `2026-12-20 00:14:24` | 与回报一致 |
| setup sha256 | `347bab12583410f543220f3bb7f124c07ba4c8482139219b99824667595e2575` | 一致 |
| PE 魔数 | `MZ` | 通过 |
| VersionInfo | FileVersion=`1.0.0-e`；ProductVersion=`1.0.0-e`；ProductName=`Eureka Agent` | 通过 |
| raw manifest | setup 原始字节扫描 `requireAdministrator` 命中 1 次、`level="requireAdministrator"` 1 次、`asInvoker` 0 次 | 通过 |
| dist 顶层 | 仅 `Eureka-Agent-1.0.0-e-x64-setup.exe` / `builder-debug.yml` / `win-unpacked` | 通过 |
| dist 残留扫描 | 递归未发现 `*.7z` / `*1.0.0-d*` / `*.tmp` | 通过 |
| 旧 d 归档 | `test_reports/release_1_0_0_e/dist_1.0.0-d_archive/Eureka-Agent-1.0.0-d-x64-setup.exe`，`806,530,825` B，sha256 `dcd788b8a23dab1e901b666f92c066e5fe1c412f54821cbb25a0f61b0b586076` | 归档存在、旧 sha 未覆盖 |
| failed attempt1 归档 | `test_reports/release_1_0_0_e/dist_failed_attempt1_7za_memory`（含 `win-unpacked` + `builder-debug.yml`） | 存在 |
| `pack_attempt2` | meta `rc=0` / `timed_out=false` / `elapsed_s=309.46`；log `290,504` B / `3,399` 行；`6000`=0、`6001`=0、`error`(忽略大小写)=0、`Exit code … 1`=0 | 通过；13 行含 `warn` 为非致命 npm env / rollup eval 警告 / DEP0190 / 资产名含 warning |
| preflight | `preflight_before_attempt2.txt`（UTF-16LE）`PASS=332 WARN=0 FAIL=0`（332 行，`[PASS]` 计数 332） | 通过 |
| `package.json` | `name=EurekaAgent`、`version=1.0.0-e` | 通过 |

## 2. 修复入包

### 2.1 `builtin_tools.py`

- 源：`modules/模块i_EurekaProkaryon/session/builtin_tools.py`
- 包内：`win-unpacked/resources/runtime/modules/模块i_EurekaProkaryon/session/builtin_tools.py`
- 两者：`379,873` B，sha256 `5fd363a97742314257aefadf5aa47a6da5fc50d58a20287f3a19e7e45bf84b59`（完全一致）。
- 文本命中（全为 True）：
  - `DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER`
  - `def _free_search_provider`
  - `def _parse_text_search_blocks`
  - `def _provider_keys_overlay`
  - `DIRECT_RETRY_USER_AGENT = "opencode"`
  - `_search_config_candidates`

### 2.2 `app.asar`

- size `224,142,521` B；mtime `2026-12-20 00:10:53`；sha256 `72ff6cae3ca26d69b40a37035fca4efe890af132d2cf99f19e33f5c4100bd54d`。
- asar 内 `package.json`：`name=EurekaAgent`、`version=1.0.0-e`。
- 独立 asar 解析 + 内容扫描（`out/renderer/assets/SettingsPage-DQNXgmoe.js` 与 `i18n-DkJ6ijOV.js`）：
  - `SettingsPage` 命中：`data-eureka-search-provider-option`、`settings.eureka.search.{providerFree,providerDeepSeek,providerLabel,providerHint,freeHint,deepseekHint,keyHint}`、`settings.eureka.files.notSaved`。
  - `i18n` 命中：中文「免费搜索（OpenCode 同款 Exa / Parallel，无需 API Key）」「DeepSeek 搜索（使用已配置的 DeepSeek Key）」「搜索方案」「尚未保存」；英文 `Free search (OpenCode-style Exa / Parallel, no API key required)` / `DeepSeek search (uses your configured DeepSeek key)` / `Search option`；繁体 `免費搜尋無需 API Key（OpenCode 同款 Exa / Parallel）` / `DeepSeek 搜尋（使用已設定的 DeepSeek Key）` / `搜尋方案` / `尚未儲存`；以及三语 `keyHint` 对应中文整句。

### 2.3 manifest / 资源未回归

- `runtime/manifest.json`（`12,445` B，sha256 `65a686dd3ae133ceef2335190748f5b696f2b15b6d4b0e85e98a5f905b27a130`；与 staged manifest sha 一致）：
  - `schemaVersion=1.0.0`；组件版本 `bridge_guardian/templates/modules/public = 1.0.0-e`；
  - `components.bridge_guardian.sha256 = 8BEC36E0289C716C008F84809530280E42720C8FA6EE2AACE4A60EC8C1E5A399`，文件实际 sha256 `8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399`、size `61,635`（一致）。
- `python/python313._pth`：`python313.zip` / `.` / `Lib\site-packages` / `..\modules`（含 `..\modules`，无盘符绝对路径）。
- seed：runtime 下仅 1 个 `provider_contract.json`（`模块i_EurekaProkaryon/contracts/`），`3,977` B，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，`deepseek-flash.limit.context=1000000`。
- TUI：`resources/eureka-tui/eureka-tui.exe` `2,949,632` B，sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`。
- KEEP：`resources/runtime/git/tmp/KEEP.txt` 存在，`47` B，sha256 `2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373`，`tmp` 为目录。
- openapi：`cherry-studio-v1.9/src/main/apiServer/generated/openapi-spec.json` sha256 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`（与既定未变值一致）。
- session 三文件（`execution.py` / `model_runner.py` / `provider_runner_pool.py`）：源与 win-unpacked sha 分别 `c89d1ed9…edb37` / `1c96d508…3bbf` / `5f0a5331…6a1`，三对全相等。
- 污染计数（win-unpacked 全树 2,309 文件）：`__pycache__`=0、`.pyc`=0、`.pyo`=0、`test_context_*.py`=0。

## 3. 独立复跑测试与语义核对

| 命令 / 范围 | 结果 |
|---|---|
| `PYTHONUTF8=1 python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q` | `69 passed in 1.81s`，rc 0 |
| `node_modules\.bin\vitest.cmd run src/renderer/src/pages/settings/__tests__/eurekaSearchSettings.test.ts --project renderer`（cwd `cherry-studio-v1.9`） | `1 file / 30 tests passed`，`Duration 16.51s` |
| `pytest modules/模块i_EurekaProkaryon/session/test_question_runtime.py -q` | `13 passed in 0.91s` |
| `pytest test_question_runtime.py test_attach_file.py -q`（`-p no:cacheprovider`，`PYTHONDONTWRITEBYTECODE=1`） | `39 passed in 5.47s`（attach_file 26 + question_runtime 13） |
| `pytest test_mcp_v2_hub.py -q`（同上隔离） | `12 passed in 6.68s` |
| 附加相关短测：`test_question_specialization.py` | **1 failed / 41 passed**（见 FINDINGS，非阻断、与本轮搜索修复无关） |
| 对照：`test_f702_kernel_safety_valve.py`；`test_k2_policy_unification.py -k "valve or resource"` | `13 passed`；`3 passed, 14 deselected` |

### 语义 / UI 静态核对

- 三语 locale（`zh-cn.json` / `en-us.json` / `zh-tw.json`）：`settings.eureka.search` 均含新 key `providerFree` / `providerDeepSeek` / `providerLabel` / `providerHint` / `freeHint` / `deepseekHint` / `keyHint`；`files.notSaved` 在 zh-cn 为「尚未保存，当前使用默认配置（免费搜索）；选择搜索方案后会立即保存。」。
- `EurekaConfigSettings.tsx`：`SEARCH_PROVIDERS = ['free','deepseek']`；`DEFAULT_SEARCH_FILES_INPUT.searchProvider = 'free'`；`normalizeSearchProvider` 仅保留 `deepseek`，`free` / legacy `auto|exa|parallel` / 未知一律归 `free`。
- radio：`data-eureka-search-provider-option="free"`（默认 checked） / `"deepseek"`，`onChange` 调 `handleSearchProviderChange`，该回调先 `setSearchFiles` 再 `void persistSearchFiles(next)`（切换即保存）。
- 初始加载：`resolveInitialEurekaRoot(stored, defaultRoot)`；stored 为空时调用 `window.api.eurekaProject.defaultRoot()` → `setRoot` + `persistStorage` + `loadSearchFilesForRoot`；已有 root 不覆盖；异步期间用户输入 root 时不覆盖。
- 缺配置：`loadSearchFilesForRoot` 中 `doc === null` → `warnings=[]`、`status='missing'`、`error=null`；状态文本 `missing → settings.eureka.files.notSaved`；warnings 区域仅 `length > 0` 时渲染。无「加载失败」误报。
- `keyHint`（zh-cn）：明确「免费搜索无需 API Key；DeepSeek 搜索使用模型服务中已配置的 DeepSeek Key（或对应环境变量）；密钥不写入此配置文件」，与配置不含密钥、key 来自 env / overlay 的实现一致。
- `execution.py:258` `_strip_question_for_child`：仅根会话保留 `question`，子会话按 `parent_id` / 元数据剔除 `question` spec（K4 设计，不修改）；附加 `test_question_specialization` 中 C 组通过。
- 配置根：UI `searchFilesPathFor(root)` = `<root>/.eureka/config/search_and_files.json`；Python `_search_config_candidates()` 顺序 = `CURRENT_REPO_ROOT`（turn 绑定的会话工作根）→ `REPO_ROOT` → `EUREKA_PROJECT_ROOT`，`_load_search_and_files_config` 取首个存在的配置文件（每调用重读）。`EurekaProjectInitService.defaultRoot()` 优先 `EUREKA_PROJECT_ROOT`，packaged 回退 `<Documents>/EurekaProjects`。

## 4. win-unpacked Python 独立 live 探针

- 执行文件：`win-unpacked/resources/runtime/python/python.exe`（`-B -X utf8`，`PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`）
- 导入：`builtin_tools.__file__` 确认为 win-unpacked 的 `resources/runtime/modules/模块i_EurekaProkaryon/session/builtin_tools.py`
- 环境：清空全部 `EUREKA_*` 及 `EXA_API_KEY` / `PARALLEL_API_KEY` / `DEEPSEEK_API_KEY` / `F701_MODEL_BASE` / `PYTHONPATH` / `PYTHONHOME`；`builtin_tools.REPO_ROOT` 指向空目录 `final_verify/tmp/empty_root`（无配置）
- 解析：`_resolve_search_provider() == ("free", None)`、`_resolve_fetch_provider() == ("direct", None)`
- 子进程 timeout=30s；实测：

| 调用 | 结果 | provider | count / 内容 | 耗时（调用内 / 进程） |
|---|---|---|---|---|
| websearch `ses_probe_20261219_b`，query=`OpenCode Exa Parallel MCP web search`，numResults=3 | `ok=true` | `exa` | count=3；title+url 均非空=3（含 `Web search \| OpenCode` → `https://opencode.ai/docs/websearch/` 等） | 0.486s / 0.76s |
| websearch `ses_probe_20261219_a`（同上） | `ok=true` | `parallel` | count=3；title+url 均非空=3（含 `The best MCP servers for OpenCode in 2026` 等） | 0.818s / 1.086s |
| webfetch `https://example.com` format=`text` | `ok=true` | `direct` | title=`Example Domain`；content 长度=171 | 0.148s / 0.397s |

- 测试前后 win-unpacked 快照：文件数 `2309 → 2309`；added/removed/changed 全为 0；`__pycache__`=0、`.pyc`=0、`test_context`=0；空 root 测试后仍为空。
- 备注：webfetch 返回体不含 HTTP status 字段，本叶按 `ok=true` + 直接抓取成功推断 2xx（无法从返回体独立读出 status 数值，见「残余」）。

## 5. 集成契约核对

独立 mock 探针（`final_verify/tmp/contract_probe.py`，拦截 `_http_post_json`，零网络）：

| 场景 | 结果 |
|---|---|
| 同时设置 `DEEPSEEK_API_KEY=dk` / `EXA_API_KEY=ek` / `PARALLEL_API_KEY=pk`，session `…_b`（free 路由 exa） | provider=`exa`，URL=`https://mcp.exa.ai/mcp?exaApiKey=ek`，headers 无 DeepSeek 凭据（仅 Accept/UA；未使用 Parallel key） |
| 同环境，session `…_a`（free 路由 parallel） | provider=`parallel`，URL=`https://search.parallel.ai/mcp`，`Authorization: Bearer pk`（未使用 Exa/DeepSeek key） |
| 仅设 `DEEPSEEK_API_KEY=dk`（无 EXA/PARALLEL），session `…_b` | provider=`exa`，URL=`https://mcp.exa.ai/mcp`（无 query key）；DeepSeek key 不参与 free 选路、不导致切换 |
| 显式 `EUREKA_SEARCH_PROVIDER=deepseek` 且无 key | `ok=false`、`error_code=search_provider_unavailable`、`detail=无可用的搜索 provider（deepseek_api_key_missing）`、HTTP 调用=0 |

- 单测覆盖：`test_web_tools.py` 中 `test_default_free_ignores_deepseek_and_other_keys`、`test_deepseek_key_from_provider_keys_overlay_reread`（每调用重读 overlay，env 优先）、`test_deepseek_key_overlay_bad_json_fail_open`、`test_deepseek_key_overlay_missing_file_is_unavailable`、`test_explicit_deepseek_without_key_is_unavailable`、`test_config_root_priority_and_defaults`、`test_config_current_root_beats_env_project_root`、`test_webfetch_direct_browser_headers_per_format`、`test_webfetch_direct_403_retries_once_with_opencode_ua`、`test_webfetch_direct_403_retries_only_once` 等均通过；`eurekaSearchSettings.test.ts` 30 通过（默认 free、legacy 归一、warnings、defaultRoot、round-trip 无密钥等）。
- 结论：UI 写出 `search.provider = free | deepseek`，Python 读同路径同值并归一 legacy；DeepSeek 缺 key 的 typed error 路径成立；free 默认不因 DeepSeek key 切换，仅所选 exa/parallel provider 使用其对应 key。

---

## FINDINGS

### 阻断
- 无。

### 非阻断
1. **预存测试 / 策略不一致（与本轮修复无关）**：`test_question_specialization.py::test_b_resource_valve_not_exempt_during_question_wait` 单独运行亦失败（`1 failed in 2.37s`）。实测原因：`question_waiting_depth=1` 时 module17 策略对 V3 资源阀返回 `action=wait`、`reason_code=suspended_question_legitimate_wait`（看护线程记录 `safety_valve.policy_denied`），未触发 cancel；而测试期望 V3 在 question 等待期间不豁免。对照组同一资源阀路径在非 question 等待时触发正常（`test_f702_kernel_safety_valve.py::test_resource_valve_trips_on_high_rss` 等 13 项全过）。文件时间戳：`execution.py` 2026-12-18 21:08、`test_question_specialization.py` 2026-12-08 14:15、本轮改动 `builtin_tools.py` 2026-12-19 23:58；该失败不在本轮搜索/UI 修复面，不影响本包交付，但属源码树既有红点，建议后续单独裁决「测试过期 vs 策略意图」。
2. **本叶附加测试选择偏差留痕**：本叶额外跑了 `test_question_specialization.py`（非任务点名的必跑集），因此暴露了上项预存失败；任务点名集与同范围相关短测均全绿。

## 残余与未闭合（完整发布）

- 未验：安装器真实安装 / 升级 / 卸载、首启流程、真实 UI 实机交互（设置页 radio 点击、defaultRoot 回填在安装环境的端到端）、干净机（无预装运行时/无 Python/无 Node）验收。
- 未验：代码签名有效性（打包日志有 `signing with signtool.exe` 行，但未验证证书链/受信签名）；完整发布前需独立核验。
- 未验：`defaultRoot()`（packaged `<Documents>/EurekaProjects` 或 `EUREKA_PROJECT_ROOT`）与实际 turn `CURRENT_REPO_ROOT`（会话工作根）在安装态下的绑定关系；本叶仅静态核对两侧路径/候选顺序与相对位置一致，未实机驱动。
- 残余（非缺陷）：`webfetch` 返回体无 status 数值，本次以 `ok=true`、provider=`direct`、title/content 非空推断 2xx；`execution._strip_question_for_child` 隐藏子会话 `question` 属既定 K4 设计，按只读核对不修改；`keyHint` 所称「模型服务中已配置的 DeepSeek Key」经 overlay/env 链路，未在本叶联调真实模型服务配置写入路径。
- 未跑全量测试套件（仅指定测试与相关短测）；`test_question_specialization` 的预存失败见 FINDINGS。

## 证据文件

- `final_verify/artifacts_check.json`：setup / dist / 归档 / manifest / seed / TUI / KEEP / openapi / session / asar 独立实测 JSON
- `final_verify/live_probe_result.json`：win-unpacked live 探针完整结果（含 before/after 快照 diff）
- `final_verify/tmp/check_artifacts.py`、`probe_child.py`、`run_live_probe.py`、`contract_probe.py`：本次复核脚本
- `final_verify/REPORT.md`：本报告
