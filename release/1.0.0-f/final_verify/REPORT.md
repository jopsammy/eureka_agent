# 1.0.0-f 独立复核报告（final_verify 叶）

- 复核时间：2026-12-20 02:2x（本机）
- 角色：1.0.0-f 独立复核叶（general 新会话，非实现/打包者）
- 边界遵守：未改源码/配置/测试/dist/resources/version；未装未启应用/未杀进程；未读取真实 provider_keys.json、未打印密钥、未触真实 `D:\EurekaCache`；仅写 `test_reports/release_1_0_0_f/final_verify/**`；每个命令 ≤5min，live 子进程均 ≤30s（实际 0.25–1.28s）。

## 三值结论

- **本独立复核范围：PASS** —— 产物/归档/日志、修复入包、独立测试复跑、严格隔离 live probe、契约/缺陷检查全部满足预期判据。
- **完整发布：未闭合** —— 安装器执行、首次启动、UI/内核/guardian/bridge 实机、真实 DeepSeek Key 联网、干净机安装、代码签名均未在本叶验证（见「残余」）。

## 1. 产物 / 归档 / 日志

| 项 | 独立实测 | 判据 |
|---|---|---|
| setup 路径 | `D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-f-x64-setup.exe` | — |
| size / mtime | 806,528,771 B / 2026-12-20 02:12:55 | 与打包回报一致 PASS |
| sha256 | `7295fb53ceb70d0b79e4ed05fbe529f41b428b11ee0008aa333f5e32cf011f46` | 一致 PASS |
| PE / VersionInfo | 头 `MZ`；FileVersion=`1.0.0-f`、ProductVersion=`1.0.0-f`、ProductName=`Eureka Agent`、CompanyName=`Eureka Agent` | PASS |
| manifest 执行级别 | raw 字节命中 `requireAdministrator`=1；`asInvoker`=0、`highestAvailable`=0 | PASS |
| dist 顶层 | 仅 `win-unpacked`、`builder-debug.yml`(18,013 B)、`Eureka-Agent-1.0.0-f-x64-setup.exe`；无 e/7z/其它残留 | PASS |
| win-unpacked | 2309 files / 2,420,678,418 B / 467 dirs；runtime 2033 files / 1,797,426,267 B；pycache/pyc/pyo=0 | PASS |
| dist 合计 | 2311 files / 3,227,225,202 B | PASS |
| 旧 e 归档 | `dist_1.0.0-e_archive\dist\Eureka-Agent-1.0.0-e-x64-setup.exe`：size 806,425,957 B / mtime 2026-12-20 00:14:24 / sha256 `347bab12583410f543220f3bb7f124c07ba4c8482139219b99824667595e2575`（未被覆盖） | PASS |
| pack attempt1 | `pack_meta.json`：attempt=1, rc=0, timed_out=false, elapsed_s=274.86, retry=false；日志 290,504 B；计数 `warning 6000`=0、`warning 6001`=0、`Error`=0、`error`=0、`Exit code: 1`=0、`Exit code 1`=0；`[artifact build completed]`=2 | PASS |
| preflight | 输出 `PASS=332 WARN=0 FAIL=0` | PASS |
| package.json | `version=1.0.0-f` | PASS |

证据：`artifact_setup.txt`、`artifact_archive.txt`、`artifact_dist.txt`、`artifact_runtime.txt`、`setup_manifest.txt`、`log_counts.txt`。

## 2. 修复入包

### 2.1 运行时 Python

- `builtin_tools.py`：源与 `win-unpacked\resources\runtime\modules\模块i_EurekaProkaryon\session\builtin_tools.py` size 均 386,872、sha256 均 `a0061eb9f1f391db02a19efa6b74e19db297fff0d12535b1a5723cecf49cac2f`（相等）。
- 文本命中：`_deepseek_contract_entries`=4、`_deepseek_credentials`=5、`_provider_keys_path_candidates`=3、`fallback = {"from": "deepseek"`=1、`_deepseek_api_key`=6、`_deepseek_base_url`=7。
- `manifest.json`：`bridge_guardian`/`modules`/`public`/`templates` 版本 `1.0.0-f`；bridge_guardian sha `8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399` 与文件一致（size 61,635）；modulesMirror 20 模块 / 784 files / 30,356,472 B。
- `python\python313._pth`：`python313.zip`、`.`、`Lib\site-packages`、`..\modules`（含 `..\modules`，无盘符绝对路径）。
- provider seed：整树仅 1 份 `contracts\provider_contract.json`，sha `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，`deepseek-flash.limit.context=1000000`。
- TUI sha `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`；`git\tmp\KEEP.txt` 存在且 `git\tmp` 为目录；openapi-spec sha `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef` 未变；session 三文件源/win sha 全等（`execution.py` `c89d1ed9…edb37`、`model_runner.py` `1c96d508…23bbf`、`provider_runner_pool.py` `5f0a5331…46a1`）；win runtime pycache=0。

### 2.2 app.asar

- size 224,152,161、sha256 `76ab6f93ff65e6f8f9d0753fd8dd52dccb304c090e6d08e8057b47f6ebde1d7a`；header entries 6365；asar 内 `package.json` version=`1.0.0-f`、name=`EurekaAgent`。
- 独立解析 asar entries 并扫描字节（未解包落盘改文件）：
  - 主进程：`syncProkaryonSearchProviderKeys`、`isDeepSeekSearchProvider`、`matchedProviderIds` 均命中 `out/main/index.js`（size 27,291,551，sha `6f077576b739cee5159047323daef2c89cb5056a8c4ded6abf73b360af1e1aef`）。
  - 渲染/locale：`data-websearch-eureka-search-hint`、`data-websearch-eureka-search-jump`、`eureka-search-settings` 命中 `out/renderer/assets/SettingsPage-CMl2LISV.js`；中文 `这里是 Chatbox（聊天窗口）的网页搜索设置`、`前往 Eureka 搜索设置`、`Key 不可用时自动回退到免费搜索` 同时命中 `out/main/index.js` 与 `out/renderer/assets/i18n-fT3v1XaD.js`。

证据：`builtin_tools_check.txt`、`runtime_invariants.txt`、`asar_runtime_check.json`。

## 3. 独立测试复跑 / 源码确认

| 命令（真实 rc） | 结果 | 日志 |
|---|---|---|
| `PYTHONUTF8=1 python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q`（workdir `D:\eureka_agent`） | rc=0；**84 passed, 0 failed**（1.81s） | `pytest_web_tools.txt` |
| `node_modules\.bin\vitest.cmd run --project main src/.../prokaryonProviderContract.test.ts src/.../EurekaAgentService.prokaryonProviderId.test.ts src/.../EurekaAgentService.perfProviderConfig.test.ts`（workdir `cherry-studio-v1.9`） | rc=0；**3 files passed (3), 70 tests passed (70)** | `vitest_main.txt` |
| `node_modules\.bin\vitest.cmd run src/renderer/src/pages/settings/__tests__/WebSearchEurekaHint.test.tsx src/renderer/src/pages/settings/__tests__/eurekaSearchSettings.test.ts --project renderer` | rc=0；**2 files passed (2), 36 tests passed (36)** | `vitest_renderer.txt` |

- 三语 JSON（`zh-cn.json` / `en-us.json` / `zh-tw.json`）全部合法；`settings.tool.websearch.eurekaHintTitle/Body/Fallback/Jump` 四新 key 三语非空齐全；`settings.eureka.search.deepseekHint` 三语均更新且符合回退说明语义（详见 `i18n_check.json`）。
- 源码确认：
  - `WebSearchGeneralSettings.tsx:50-71`：提示块 `data-websearch-eureka-search-hint="true"`、按钮 `data-websearch-eureka-search-jump="true"`，`onClick` 为 `navigate('/settings/eureka', { state: { focusSection: 'eureka-search' } })`；`:78` `<EurekaSearchHint />` 在 `:79` `<BasicSettings />` 之前；未改 `BasicSettings.tsx`。
  - `EurekaConfigSettings.tsx:33` 导出常量 `EUREKA_SEARCH_SETTINGS_ID = 'eureka-search-settings'`；`:2470-2487` 焦点锚点读取 `location.state.focusSection === 'eureka-search'`，`:2478-2479` 以 typeof 可选判定 `scrollIntoView`，`:2482-2484` try/catch 容错；`:2492` `useInRouterContext()`，`:2822` 仅 inRouter 时渲染锚点；`:2854` 搜索区 `id={EUREKA_SEARCH_SETTINGS_ID}` + `data-eureka-search-settings="true"`。
  - 测试本身覆盖提示渲染/顺序/跳转 state、搜索区 id、滚动/不滚动、无 Router 兼容、三语 JSON。

## 4. win-unpacked Python 独立 live（严格隔离）

隔离方式：子进程仅保留清理后的宿主 env（移除全部 `EUREKA_*` 及 `EXA_API_KEY`/`PARALLEL_API_KEY`/`DEEPSEEK_API_KEY`/`EUREKA_DEEPSEEK_API_KEY`/`EUREKA_SEARCH_PROVIDER`/`EUREKA_PROVIDER_KEYS_PATH`/`EUREKA_PROVIDER_CONTRACT`/`EUREKA_USER_DATA_DIR`/`EUREKA_PROJECT_ROOT`/`EUREKA_FETCH_PROVIDER`/`PYTHONPATH`/`PYTHONHOME` 等），注入唯一 `EUREKA_INSTANCE_TAG=verify-isolated-f-20261220022551`；该 tag 对应 `%TEMP%\eureka-provider-keys-<tag>.json` 实测不存在；`builtin_tools.REPO_ROOT=final_verify/tmp/empty_root`；`PYTHONDONTWRITEBYTECODE=1`；`sys.path` 加 win runtime session；session context = `{"session": SimpleNamespace(agent="eureka", session_id=...)}`。隔离探针实测：key overlay 候选仅 `eureka-provider-keys-verify-isolated-f-20261220022551.json`，`_provider_keys_overlay()=={}`、`_provider_contract_path()==""`、`_provider_contract()=={}`、`_deepseek_api_key()==""`，全部被清 env 均未设置。

| 探针 | 实测 | 判据 |
|---|---|---|
| 空 root 默认 free，session `ses_verify_f_b`（hash→exa），query `OpenCode Exa Parallel MCP` numResults=3 | ok=true；provider=**exa**；count=3；title/url 全非空；fallback=null；无 `search_provider_unavailable`；dispatch 0.45s / child 0.71s | PASS |
| 空 root 默认 free，session `ses_verify_f_a`（hash→parallel），同 query/num | ok=true；provider=**parallel**；count=3；title/url 全非空；fallback=null；无 `search_provider_unavailable`；dispatch 1.03s / child 1.28s | PASS |
| 目标场景：`proj_ds/.eureka/config/search_and_files.json`=`{"version":1,"search":{"enabled":true,"provider":"deepseek","max_results":8}}`，`CURRENT_REPO_ROOT.set(proj_ds)`（用后 reset），无 key，session b | ok=true；provider=**exa**；count=3；title/url 全非空；`content.fallback=={"from":"deepseek","reason":"deepseek_api_key_missing"}`；无 `search_provider_unavailable`；dispatch 0.44s / child 0.67s | PASS |
| 同上，session a | ok=true；provider=**parallel**；count=3；title/url 全非空；fallback 同左；无 `search_provider_unavailable`；dispatch 0.99s / child 1.25s | PASS |
| Key 解析（不发网络）：temp contract 含默认 `deepseek`(api_key_env `DEEPSEEK_API_KEY`)+自定义 `my-ds`(base_url `https://api.deepseek.com/v1`, api_key_env `EUREKA_PKEY_MY_DS`)；temp overlay `{EUREKA_PKEY_MY_DS: <fake>}`（仅假值，不打印）；设显式 contract/keys 路径，清其它 key；proj_ds config | `_resolve_search_provider(cfg)==('deepseek', None)`；`_deepseek_contract_entries()` 2 条 envs=`['DEEPSEEK_API_KEY','EUREKA_PKEY_MY_DS']`；`_deepseek_credentials()` 与 `_deepseek_api_key()` 均等于 fake（仅输出 `<redacted>`/长度 13/相等 bool）；`_deepseek_base_url()=="https://api.deepseek.com"`；mock `_http_post_json` 下 websearch/webfetch 共用 Bearer fake，URL 分别 `https://api.deepseek.com/v1/tools/search` 与 `.../fetch`，无 `/v1/v1`，两工具 provider=deepseek、ok=true | PASS |
| 前后 win-unpacked | 2309 files / 2,420,678,418 B / pycache=0 前后完全一致；`final_verify/tmp` 已清理（tmp_cleaned=true） | PASS |

证据：`live_probe_results.json`、`live_probe_children.log`、`live_probe.py`、`run_live_probes.py`。

## 5. 契约 / 缺陷检查

- `prokaryonProviderContract.ts:645-652` `isDeepSeekSearchProvider`：仅 `id.toLowerCase()==='deepseek'` 或 `apiHost` hostname 为 `deepseek.com` / `*.deepseek.com`；minimax / opencode-go / `deepseek.com.evil.example` / 非 URL 不匹配（单测覆盖）。
- `prokaryonProviderContract.ts:675-733` `syncProkaryonSearchProviderKeys`：只遍历官方 DeepSeek provider；空 key / 非法 URL 记入 `skippedProviderIds` 跳过；每个命中 provider 调 `syncProkaryonProviderContract` + `syncProkaryonProviderKeys`；返回值/日志只含 providerId / modelId / skippedReason / error，**不含 key 值**（单测含 sentinel 断言）；不抛出（fail-open）。`syncProkaryonProviderContract`（:444-514）与 `syncProkaryonProviderKeys`（:549-619）均结构化返回、原子写 tmp+rename、幂等 `changed=false`、无 key 进日志。
- `EurekaAgentService.ts:1767` 创建单飞 memo resolver `makeProviderResolver`（实现 :2050-2066），`:1773` 取一次 `providersForDegraded`；`:1792` 条件 `(EUREKA_KERNEL_BACKEND||'').trim()==='prokaryon' && providersForDegraded.length>0` 才调用同步（:1794），try/catch 仅 warn 不阻断（:1806-1810）；调用发生在 `createKernelSession`（:1824）、订阅就绪（:1883）与 `sendKernelPrompt`（:1900）之前；`ensureSessionModel`/`syncKernelProvider` 共用同一 memo resolver（不重复调 `getAvailableProviders`）。
- 运行时：`builtin_tools.py:6984-7001` key overlay 候选顺序为显式 `EUREKA_PROVIDER_KEYS_PATH` → `<EUREKA_USER_DATA_DIR>/eureka/provider/provider_keys.json` → `<tmp>/eureka-provider-keys-<tag>.json`；`:7004-7021` 取首个存在且可读 JSON object（缺失/坏 JSON/非对象继续；fail-open）；`:7060-7083` 官方 DeepSeek 条目按 `deepseek` 优先 + 官方 base_url host 保序去重；`:7101-7146` 按条目 `api_key_env` 经 env→overlay 取首个有 key 条目并取其 base_url，都无则回退 env/overlay `DEEPSEEK_API_KEY`/`EUREKA_DEEPSEEK_API_KEY`；`:7154-7159` 规范化去尾 `/` 与 `/v1`；`:7268-7287` 默认 free 不读 DS key（单测 `test_default_free_ignores_deepseek_and_other_keys`），显式 deepseek 有 key 仍走 deepseek（单测 `test_deepseek_provider_env_key` / `test_explicit_provider_env_overrides_auto` / `test_deepseek_search_request_and_mapping`），无 key 返回 `(None,'deepseek_api_key_missing')`；`:7737-7747` 显式 deepseek 缺 key 透明回退 free 并置 `fallback={"from":"deepseek","reason":"deepseek_api_key_missing"}`；search/webfetch 共用 `_deepseek_credentials`（`:7687-7690`、`:7806-7810`）。
- 包装态 `packagedBootstrap.ts:244` 会 `setEnvIfEmpty('EUREKA_PROVIDER_KEYS_PATH', <userData>/eureka/provider/provider_keys.json)`，与运行时显式候选一致。

### FINDINGS

- **无阻断缺陷**。
- FINDINGS-1（非阻断 / 低 / 边角一致性）：`EurekaAgentService.ts:1792` 的 prokaryon 判定用 `(process.env.EUREKA_KERNEL_BACKEND || '').trim() === 'prokaryon'`（大小写敏感），而 `OpenCodeKernelManager.ts:260` 等处按 trim+小写判定 prokaryon。若运行环境把该 env 写成 `ProKaryon`/`PROKARYON`，内核按 prokaryon 运行但本处搜索 key 同步会被跳过。打包态 `packagedBootstrap.ts:125` 默认注入小写 `prokaryon`，本轮实测路径不触发；仅记为非阻断边角，未改代码。

## 6. 残余 / 未闭合（不属本叶范围）

- 未运行安装器、未首次启动应用、未做 UI/内核/guardian/bridge 实机验收。
- 未使用真实 DeepSeek Key 做联网 search/fetch；本轮 live 仅验证免费搜索真实联网、显式 deepseek 无 key 回落、key 解析与 URL/Authorization 组装（HTTP 以 mock 拦截，未发真实 DeepSeek 请求）。
- webfetch 在打包运行时的真实网络状态码/内容映射仅由单测与源码/helper 调用覆盖，未做真实联网抓取验证。
- 其他语言 locale 缺新增 `eurekaHint*` key，按 i18n fallback 英文；未逐语言验收。
- 仓库既有无关 typecheck 错误（非本次改动）未在本轮重跑全量；本叶仅复跑指定测试与静态检查。
- 完整发布闭合还需：安装/首启/UI 实机/真实 DeepSeek Key 联网/干净机/签名等外部验收。

## 报告路径

`D:\eureka_agent\test_reports\release_1_0_0_f\final_verify\REPORT.md`
