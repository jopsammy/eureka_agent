# release_1_0_0_f 打包报告

## 结论
- 1.0.0-f Windows x64 安装包已成功产出；`pnpm.cmd pack:win:x64` attempt 1 即成功（rc=0，未超时，274.86s，无重试）。
- 本报告仅声明打包/postpack 证据与隔离 Python 实测结果；**不宣称**安装器执行、首次启动、内核/guardian/bridge、UI 实机验收闭合。
- 未修改源码/配置/版本（`package.json` 已是 `1.0.0-f`）；未启动/停止 dev，未杀非己进程。

## 归档与前置
- 旧 1.0.0-e `dist` 已整体同盘归档到 `test_reports\release_1_0_0_f\dist_1.0.0-e_archive\dist\`（旧 setup sha256 `347bab12583410f543220f3bb7f124c07ba4c8482139219b99824667595e2575`，确认匹配）；归档后 `cherry-studio-v1.9\dist` 为空再开建；未触碰旧归档。
- 打包前清除 `EUREKA_*` / `PYTHONPATH` / `PYTHONHOME`。
- preflight：`node scripts/packaging-preflight.js`（Python subprocess，cwd `cherry-studio-v1.9`）rc=0，`PASS=332 WARN=0 FAIL=0` → `build\preflight_before.txt`。
- `package.json` version = `1.0.0-f`。

## 打包 attempt 1
- 命令：`pnpm.cmd pack:win:x64`（Python subprocess，cwd `cherry-studio-v1.9`，无窗，timeout 1800s，env 已清）。
- rc=0，timed_out=false，耗时 274.86s；日志 `build\pack_attempt1.log`（290,504 bytes / 3399 行）；元数据 `build\pack_meta.json`。
- 未发生 7za `Can't allocate required memory` / exit 8，因此按规则未重试；不存在 `dist_failed_attempt1_7za_memory`。
- pack log 计数：`warning 6000`=0、`warning 6001`=0、`Error:`=0、`Error`=0、`⨯`=0、`Exit code: 1`=0。

## 最终 dist
- 顶层仅：`Eureka-Agent-1.0.0-f-x64-setup.exe`、`builder-debug.yml`、`win-unpacked`；无旧 e / `.7z` / uninstaller 残留；共 2311 files / 3,227,225,202 bytes。
- setup：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-f-x64-setup.exe`
  - size 806,528,771 bytes；mtime 2026-12-20 02:12:55；sha256 `7295fb53ceb70d0b79e4ed05fbe529f41b428b11ee0008aa333f5e32cf011f46`
  - PE 头 `MZ`；VersionInfo：FileVersion/ProductVersion `1.0.0-f`，ProductName/CompanyName `Eureka Agent`
  - raw 扫描命中 `requireAdministrator`（ASCII / `level="requireAdministrator"` UTF-8）
- builder-debug.yml 18013 bytes。

## 修复入包证据
- `builtin_tools.py`：`win-unpacked\resources\runtime\modules\模块i_EurekaProkaryon\session\builtin_tools.py` size 386,872，sha256 `a0061eb9f1f391db02a19efa6b74e19db297fff0d12535b1a5723cecf49cac2f`，与源文件及 staged 完全一致。
  - 文本命中：`_deepseek_contract_entries`、`_deepseek_credentials`、`fallback = {"from": "deepseek"`、`_provider_keys_path_candidates` 均为 true；`EUREKA_PKEY` 字面量不在此文件（相关 key overlay 机制通过 `EUREKA_PROVIDER_KEYS_PATH` / `_provider_keys_path_candidates` / `_provider_keys_overlay` 落在该文件，`EUREKA_PKEY_*` 条目名在 contract/测试侧）。
- `resources\app.asar`：size 224,152,161；sha256 `76ab6f93ff65e6f8f9d0753fd8dd52dccb304c090e6d08e8057b47f6ebde1d7a`；asar 内 package.json version `1.0.0-f`；asar 内 6365 entries。
  - raw 与 entries 扫描全部命中：`data-websearch-eureka-search-hint`、`data-websearch-eureka-search-jump`、`eureka-search-settings`、中文 `这里是 Chatbox（聊天窗口）的网页搜索设置`、`前往 Eureka 搜索设置`、全量 `Key 不可用时自动回退到免费搜索`、以及 `syncProkaryonSearchProviderKeys` / `syncProkaryonProviderContract` / `isDeepSeekSearchProvider` / `matchedProviderIds` / `skippedProviderIds`。
  - entries 定位：DOM/设置命中 `out/renderer/assets/SettingsPage-CMl2LISV.js`；中文 hint 命中 `out/renderer/assets/i18n-fT3v1XaD.js`（与 `out/main/index.js`）；主进程逻辑标记命中 `out/main/index.js`。
- `out\main\index.js`：size 27,291,551；sha256 `6f077576b739cee5159047323daef2c89cb5056a8c4ded6abf73b360af1e1aef`；命中三语中文文案与 `syncProkaryonSearchProviderKeys` / `syncProkaryonProviderContract` / `isDeepSeekSearchProvider` 等标记。
- `resources\runtime\manifest.json`：组件版本 `1.0.0-f` 覆盖 bridge_guardian / modules / public / templates；bridge_guardian 组件 sha `8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399` 与文件一致且匹配；win manifest 与 staged manifest sha/size/components/modulesMirror 全等。
- `python313._pth` 含 `..\modules` 且无盘符绝对路径。
- provider seed 仅 1 份：sha `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，context=1000000。
- TUI sha `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`；KEEP.txt 存在且 `runtime\git\tmp` 为目录；openapi-spec sha 未变（`4efd52f4…a1322ef`）；session 三文件（execution.py / model_runner.py / provider_runner_pool.py）源码/win/staged sha 全等。
- pycache/pyc/pyo=0、test_context=0（测试前后均 0）。

## win-unpacked Python 实测（隔离）
- 入口：打包内 `python.exe`，cwd `build\smoke_cwd`，`PYTHONDONTWRITEBYTECODE=1`；清宿主 EXA/PARALLEL/DEEPSEEK/EUREKA_DEEPSEEK/EUREKA_SEARCH_PROVIDER/EUREKA_PROVIDER_KEYS_PATH/EUREKA_PROVIDER_CONTRACT/EUREKA_USER_DATA_DIR/EUREKA_INSTANCE_TAG/EUREKA_PROJECT_ROOT/EUREKA_FETCH_PROVIDER 及全部 `EUREKA_*`/PYTHONPATH/PYTHONHOME；随后注入测试隔离 `EUREKA_INSTANCE_TAG` + `smoke_tmp` 路径，确保不触碰宿主共享 temp overlay；`sys.path` 加 win runtime session；未启动内核/guardian/bridge；每子进程 timeout 30s。
- 空 root 默认 free（query `OpenCode Exa Parallel MCP`，numResults 3，attempt=1 无重试）：
  - session `ses_probe_20261219_b` → provider `exa`，ok=true，count=3，title/url 全非空，0.66s；
  - session `ses_probe_20261219_a` → provider `parallel`，ok=true，count=3，title/url 全非空，1.12s。
- 复现+验证回退：`smoke_tmp\proj_deepseek\.eureka\config\search_and_files.json` 写 `{"version":1,"search":{"enabled":true,"provider":"deepseek","max_results":8}}`，`CURRENT_REPO_ROOT` 指向 proj_deepseek，无 key 调用 `websearch`：
  - ok=true，provider `exa`，count=3，title/url 全非空，0.67s；`content.fallback == {"from":"deepseek","reason":"deepseek_api_key_missing"}`；无 `search_provider_unavailable`。
  - 隔离说明：宿主 `%TEMP%\eureka-provider-keys-default.json` 存在；首次未隔离的默认 tag 探测曾返回 provider=deepseek/fallback=null，已丢弃（该子进程可能经宿主 temp 候选取到 key，未打印任何 key 明文）；正式记录证据全部来自隔离 tag/路径的复跑。
- 验证 Key 解析（不发真实请求，fake overlay 仅 `EUREKA_PKEY_MY_DS` + fake contract `deepseek` 无 key / 自定义 `my-ds` base_url `https://api.deepseek.com/v1`）：
  - `_resolve_search_provider(cfg)` == `('deepseek', None)`；
  - `_deepseek_credentials()` / `_deepseek_api_key()` 命中 `my-ds` 的 `EUREKA_PKEY_MY_DS`（entry_count=2，entry envs `["DEEPSEEK_API_KEY","EUREKA_PKEY_MY_DS"]`，key_equal_fake=true，key 仅以 `<redacted>` 输出，length=13）；
  - `_deepseek_base_url() == "https://api.deepseek.com"`；未调用网络（0.24s）。
- 测试前后 win-unpacked 文件数均 2309，added/removed/changed 均为 0，pycache/pyc/pyo/test_context=0。

## 清理与残余
- 临时目录已清理：`test_reports\release_1_0_0_f\smoke_tmp` 不存在、`build\smoke_cwd` 不存在；win-unpacked 最终文件数 2309。
- 证据文件：`build\preflight_before.txt`、`build\pack_attempt1.log`、`build\pack_meta.json`、`build\postpack_evidence.json`、`build\postpack_evidence.txt`、`build\postpack_run.log`、`build\live_probe_runner.py`、`build\postpack.py`、`build\REPORT.md`。
- 残余/未闭合：未运行安装器、未首启应用、未做实机 UI/内核/guardian/bridge 验收（不属本叶闭合范围）；本次仅声明打包与隔离活测证据。
