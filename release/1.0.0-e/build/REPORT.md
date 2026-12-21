# release_1_0_0_e 打包报告（attempt 2 成功收口证据）

## 结论
- 1.0.0-e Windows x64 安装包已成功产出；打包 rc=0。
- 本报告只声明打包/postpack 证据与隔离 Python 联网探针结果；**不宣称**安装器执行、首次启动、内核/guardian、UI 实机验收闭合。

## 归档与前置
- 旧 1.0.0-d `dist` 归档：`test_reports\release_1_0_0_e\dist_1.0.0-d_archive\`（未触碰旧 `release_1_0_0_d/**`）。
- attempt1 失败半成品 `dist` 归档：`test_reports\release_1_0_0_e\dist_failed_attempt1_7za_memory\`（win-unpacked + builder-debug.yml；保留 attempt1 证据）。
- 打包前确认 `cherry-studio-v1.9\dist` 不存在；清 `EUREKA_*` / `PYTHONPATH` / `PYTHONHOME`。
- preflight（attempt2）：rc=0，`PASS=332 WARN=0 FAIL=0` → `build\preflight_before_attempt2.txt`。
- 可用内存（打包前）：total 28356.9MB / avail 12917.3MB / load 54%；打包后 avail 13769.4MB / load 51%。
- `package.json` version = `1.0.0-e`；未修改源码/配置/版本。

## 打包 attempt 2
- 命令：`pnpm.cmd pack:win:x64`（Python subprocess，cwd `cherry-studio-v1.9`，无窗，timeout 1800s，env 已清）
- rc=0，未超时，耗时 309.46s；日志 `build\pack_attempt2.log`（290,504 bytes，3399 行）；元数据 `build\pack_meta.json`。
- attempt1 首错保留于 `build\failure_first_error.txt` / `pack_attempt1.log`：NSIS 阶段 `7za a ... -mx=9` exit 8 `Can't allocate required memory!`。

## 最终 dist
- 顶层仅：`Eureka-Agent-1.0.0-e-x64-setup.exe`、`builder-debug.yml`、`win-unpacked`；无旧 d/`.7z`/uninstaller 残留；共 2311 files / 3,227,105,749 bytes。
- setup：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-e-x64-setup.exe`
  - size 806,425,957 bytes；mtime 2026-12-20 00:14:24；sha256 `347bab12583410f543220f3bb7f124c07ba4c8482139219b99824667595e2575`
  - PE 头 `MZ`；VersionInfo：FileVersion/ProductVersion `1.0.0-e`，ProductName/CompanyName `Eureka Agent`
  - raw manifest 扫描命中 `level="requireAdministrator"`（UTF-8）与 `requireAdministrator`（ASCII）。
- pack log 计数：`warning 6000`=0、`warning 6001`=0、`Error:`=0、`⨯`=0、`Exit code: 1`=0。
- builder-debug.yml 18013 bytes / sha256 `f47c29aef26fc02899abb6c77fb05a561253fe6dad62c8549939bd3770565f85`。

## 搜索修复入包证据
- `win-unpacked\resources\runtime\modules\模块i_EurekaProkaryon\session\builtin_tools.py` 存在，size 379,873，sha256 `5fd363a97742314257aefadf5aa47a6da5fc50d58a20287f3a19e7e45bf84b59`，与源文件/staged 完全一致。
- 文本命中全部为 true：`DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER`、`def _free_search_provider`、`def _parse_text_search_blocks`、`def _provider_keys_overlay`、`DIRECT_RETRY_USER_AGENT = "opencode"`、`_search_config_candidates`。
- `resources\app.asar`：size 224,142,521；sha256 `72ff6cae3ca26d69b40a37035fca4efe890af132d2cf99f19e33f5c4100bd54d`；raw 扫描全部命中：`data-eureka-search-provider-option`、`eureka-search-provider`、`免费搜索（OpenCode 同款 Exa / Parallel，无需 API Key）`、`DeepSeek 搜索（使用已配置的 DeepSeek Key）`、`搜索方案`、`尚未保存`、`providerFree`/`freeHint`/`deepseekHint`/`notSaved`；asar 内 package.json version `1.0.0-e`。
- renderer 构建产物（`out\renderer\assets\i18n-DkJ6ijOV.js`、`SettingsPage-DQNXgmoe.js`）命中全部上述标签；`out\main\index.js`（27,286,772 bytes）命中中文新文案与 locale 新 key（DOM data 属性仅在 renderer）。
- `resources\runtime\manifest.json`：bridge_guardian/templates/modules/public 版本均为 `1.0.0-e`；bridge_guardian 组件 sha `8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399` 与文件一致且匹配；staged manifest 与 win manifest sha 相同。
- `python313._pth` 含 `..\modules` 且无盘符绝对路径；pycache/pyc/pyo=0、test_context=0（测试前后均 0）。
- provider seed 仅 1 份：sha `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，context=1000000；TUI sha `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`；KEEP.txt 存在；openapi-spec sha 未变（`4efd52f4…a1322ef`）；session 三文件源码/win/staged sha 全等。

## win-unpacked Python 实测（隔离）
- 入口：打包内 `python.exe`，cwd `build\smoke_cwd_attempt2`，`PYTHONDONTWRITEBYTECODE=1`，清 EXA/PARALLEL/DEEPSEEK/EUREKA_DEEPSEEK/EUREKA_SEARCH_PROVIDER/EUREKA_PROVIDER_KEYS_PATH/EUREKA_PROJECT_ROOT/EUREKA_FETCH_PROVIDER 及全部 `EUREKA_*`/PYTHONPATH/PYTHONHOME；`sys.path` 加 win runtime session 目录；`builtin_tools.REPO_ROOT` 指向空目录 `smoke_tmp\empty_root2`；context = `{"session": SimpleNamespace(agent='eureka', session_id=...)}`；未读取真实 provider_keys.json、未打印密钥、未启动内核/guardian/bridge。
- FNV 选路：`ses_probe_20261219_b`→`exa`、`ses_probe_20261219_a`→`parallel`（ok=true）。
- websearch（query `OpenCode Exa Parallel MCP web search`，numResults 3，各 attempt=1 无重试）：
  - exa（session `..._b`）：ok=true，provider=exa，count=3，耗 0.73s；前 3 条 title/url 均非空（`Web search | OpenCode`、`docs: mention Exa and Parallel as web search backends`、`packages/opencode/src/tool/mcp-websearch.ts`）。
  - parallel（session `..._a`）：ok=true，provider=parallel，count=3，耗 1.18s；前 3 条 title/url 均非空（`The best MCP servers for OpenCode in 2026`、`Best MCP Servers for OpenCode in 2026 | Parallel`、`Web search | OpenCode`）。
- webfetch（`https://example.com`，format text）：ok=true，provider=direct，status=200（契约下 ok=true 即 2xx；dispatch 不暴露原始 status），title `Example Domain`，content_len=171，耗 0.39s。
- 测试前后 win-unpacked 文件数均为 2309，added/removed/changed 均为 0；pycache/pyc/pyo/test_context=0。

## 证据文件
- `build\pack_meta.json`、`build\postpack_evidence.json`、`build\postpack_evidence.txt`、`build\REPORT.md`
- `build\preflight_before_attempt2.txt`、`build\pack_attempt2.log`、`build\pack_attempt2_meta.json`、`build\live_probe_runner.py`、`build\postpack.py`
- attempt1 证据：`build\pack_attempt1.log`、`build\failure_first_error.txt`、`build\REPORT.md`（首轮失败记录保留归档于本文件历史）

## 残余 / 未闭合
- 未运行安装器、未首启应用、未做实机 UI/内核/guardian 验收；这些不属本叶闭合范围。
- status=200 为基于 dispatch 契约（ok=true 即 2xx）的记录，非原始 HTTP 状态码读取。
