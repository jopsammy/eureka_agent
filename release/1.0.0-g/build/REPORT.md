# release_1_0_0_g 打包报告

## 结论
- 1.0.0-g Windows x64 安装包已成功产出；`pnpm.cmd pack:win:x64` attempt 1 即成功（rc=0，未超时，耗时 366.46s，无重试）。
- 本报告仅声明打包与静态/文本入包证据；**不宣称**安装器执行、首次启动、多开实机/新窗口、内核/guardian/bridge/UI 验收闭合。
- 未修改源码/配置/版本（`package.json` 已是 `1.0.0-g`）；未安装、未启停 dev、未启动真实打包 app、未杀非己进程；未读真实密钥、未触真实 `D:\EurekaCache`。

## 归档与前检
- 1.0.0-f `dist` 已整体同盘归档到 `test_reports\release_1_0_0_g\dist_1.0.0-f_archive\dist\`（2311 files / 3,227,225,202 bytes；旧 setup sha256 `7295fb53ceb70d0b79e4ed05fbe529f41b428b11ee0008aa333f5e32cf011f46` 与归档前一致）；归档后 `cherry-studio-v1.9\dist` 为空再开建；未触碰 `release_1_0_0_f` 旧归档。
- 本打包命令的子进程 env 仅清理 `EUREKA_*` / `XDG_*` / `PYTHONPATH` / `PYTHONHOME`（本次实际移除 0 项）；不删除系统必要环境变量。
- preflight：`node scripts/packaging-preflight.js`（Python subprocess，cwd `cherry-studio-v1.9`）rc=0，`PASS=332 WARN=0 FAIL=0` → `build\preflight_before.txt`（32,051 bytes）。
- `package.json` version = `1.0.0-g`。

## 打包 attempt 1
- 命令：`pnpm.cmd pack:win:x64`（Python subprocess，cwd `cherry-studio-v1.9`，无窗，timeout 1800s，env 已清）。
- rc=0，timed_out=false，耗时 366.46s；日志 `build\pack_attempt1.log`（290,524 bytes / 3400 行）；元数据 `build\pack_meta.json`。
- 未发现 7za `Can't allocate required memory` / exit 8，按规则不重试；不存在 `dist_failed_attempt1_7za_memory`。
- pack log 计数：`warning 6000`=0、`warning 6001`=0、`Error:`=0、`Error`=0、`Exit code: 1`=0。

## 最终 dist
- 顶层仅：`Eureka-Agent-1.0.0-g-x64-setup.exe`、`builder-debug.yml`、`win-unpacked`；无旧 f 版本 / `.7z` / uninstaller 残留；共 2311 files / 3,227,242,143 bytes（`win-unpacked` 2309 files / 2,420,878,009 bytes）。
- setup：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-g-x64-setup.exe`
  - size 806,536,321 bytes；mtime 2026-12-20T21:46:57；sha256 `e23e6e57a0d3c1b65352277cf68af36e4ebcf260a4344eb00c2e9d9646c530ad`
  - PE 头 `MZ`；VersionInfo：FileVersion/ProductVersion `1.0.0-g`，ProductName/CompanyName `Eureka Agent`
  - raw 扫描命中 `requireAdministrator`（ASCII 与 `level="requireAdministrator"` UTF-8 均命中；UTF-16LE 未命中）
- `builder-debug.yml`：size 18,013；mtime 2026-12-20T21:46:57；sha256 `981487954129ef7b724b89fe4be9a8e1c97ce7a5d7afd91166f1ab8377c0a590`；含 `firstOrDefaultFilePatterns`（patterns-only YAML）。

## 打包态多开修复入包证据（静态/文本）
- `out\main\index.js`：size 27,300,768；mtime 2026-12-20T21:41:00；sha256 `4843e1aee22837138927393269829e0bff9efe8fb8e714a52cbdb840f13d6a46`
  - 命中必需字符串：`EUREKA_SPAWN_UNSUPPORTED_PACKAGED`、`打包态仅支持多开浅隔离`、`instance_launch.log`、`eureka_config_seed.json`、`EUREKA_SPECTRUM_OFFSET`、`instances` 全部 true
  - 命中标识/环境键：`EUREKA_CACHE_DIR`、`EUREKA_API_PORT`、`EUREKA_IS_PACKAGED`、`EUREKA_INSTANCE_TAG`、`buildPackagedRegularSpawnEnv`、`packagedInstanceUserDataDir`、`packagedSeedPath`、`packagedRuntimePortsPath`、`packagedLogFilePath` 全部 true
- `resources\app.asar`：size 224,161,552；sha256 `4a0acbbaadd67074d6a18c27e478b3e2e92d2b1b688994db1920baccecee2213`；asar 内 `package.json` version `1.0.0-g`；asar 共 6365 entries
  - raw 扫描 main + renderer 全部 needles 命中
  - entries 定位：`out/main/index.js`（size 27,300,768，sha256 `4843e1ae…d6a46`，与磁盘产物一致）命中全部 main 必需字符串与标识；`out/renderer/assets/AgentPage-Bn_teECb.js` 命中 `共享核`、`共享桥`、`浅隔离，新窗口并行`、`eureka-spawn-status`、`拉起多开实例（浅隔离，新窗口并行）`、`spawn-preview`
- 磁盘 `out\renderer` 扫描与 asar 一致：上述 6 个 renderer needles 均命中于 `out\renderer\assets\AgentPage-Bn_teECb.js`（打包态预览文案含 api / 共享核 / 共享桥 / 日志片段）。
- `resources\runtime\manifest.json`：size 12,445；sha256 `feec06898fb9a0b67237976b6e08339477759d243a8e87f6fa6e89036e9cd0ac`；`components_1_0_0_g` = `["bridge_guardian","modules","public","templates"]`；manifest 文本无 `1.0.0-a..f` 旧版本残留
  - bridge_guardian 组件 version `1.0.0-g`，sha256 `8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399`（大小写归一后匹配）且与实际文件 sha/size 一致
  - win manifest 与 staged manifest sha/size/components/schemaVersion/generatedAt/modulesMirror 全等
- `python313._pth`：`python313.zip / . / Lib\site-packages / ..\modules`，含 `..\modules` 且无盘符绝对路径。
- provider seed：唯一 1 份，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，`deepseek-flash` context=1000000。
- TUI sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb` 未变；`runtime\git\tmp\KEEP.txt` 存在且 `tmp` 为目录；openapi-spec sha256 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef` 未变；session 三文件（execution.py / model_runner.py / provider_runner_pool.py）源与 win/staged sha 全等。
- pycache/pyc/pyo=0、test_context=0（win runtime 扫描；resources 下无 test_context_*.py）。
- 汇总：postpack 检查 `all_checks_pass=true`（`build\postpack_evidence.json` 的 `checks` 全 true，`failed_checks=[]`）。

## 残余 / 未闭合
- 未启动真实打包 app：未首启、未验证 packaged 多开新窗口、未实机验证预览 UI / IPC / 子实例 userData / runtime_ports / instance_launch.log / 共享核 / 共享桥 / api 端口。
- 未运行安装器；未运行 live Python/UI probe；未在本叶复跑 Node 单测（由独立复核承担）。
- 未修改任何源码/配置/版本；本轮仅产出打包产物与静态取证。
- 证据文件：`build\archive_before.json`、`build\preflight_before.txt`、`build\pack_attempt1.log`、`build\pack_meta.json`、`build\postpack_evidence.json`、`build\postpack_evidence.txt`、`build\REPORT.md`、`build\archive_dist.py`、`build\run_cmd.py`、`build\postpack.py`。
