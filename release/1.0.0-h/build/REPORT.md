# release_1_0_0_h 打包报告

## 结论
- 1.0.0-h Windows x64 安装包已成功产出：`pnpm.cmd pack:win:x64` attempt 1 因 7za `Can't allocate required memory!`（exit 8）失败（任务允许的唯一可重试错误），半成品归档后 attempt 2 成功（rc=0，346.45s，无超时）；总耗时 579.0s，重试 1 次。
- 本报告仅声明打包与静态/文本入包证据；**不宣称**安装器执行、首次启动、多开实机/新窗口、内核/guardian/bridge/UI 验收闭合。
- 未修改源码/测试/配置/版本（`package.json` 已是 `1.0.0-h`）；未安装、未启停 dev、未启动真实打包 app、未杀非己进程；未读真实密钥、未触真实 `D:\EurekaCache`。
- 静态自检 48 项中 47 项通过；唯一未通过项是任务字面期望 `FileDescription=Eureka Agent` 与实际值不一致（实际为 `A powerful AI assistant for producer.`，即 `package.json` 的 `description`；与 1.0.0-g 归档安装包一致，属既有基线、非 1.0.0-h 回归；`ProductName`/`CompanyName` 均为 `Eureka Agent`）。详见 §setup 与 `expectation_discrepancies`。

## 归档与前检
- 旧 1.0.0-g `dist` 已同盘归档到 `test_reports\release_1_0_0_h\dist_1.0.0-g_archive\dist\`（2311 files / 3,227,242,143 bytes；顶层 `Eureka-Agent-1.0.0-g-x64-setup.exe`、`builder-debug.yml`、`win-unpacked`）；归档后旧 setup sha256 = `e23e6e57a0d3c1b65352277cf68af36e4ebcf260a4344eb00c2e9d9646c530ad`，与归档前一致；未触碰 `release_1_0_0_g\dist_1.0.0-f_archive`（其 setup sha256 `7295fb53ceb70d0b79e4ed05fbe529f41b428b11ee0008aa333f5e32cf011f46` 仍不变）。归档后 `cherry-studio-v1.9\dist` 为空再开建。
- 本打包命令子进程 env 仅清理 `EUREKA_*` / `XDG_*` / `PYTHONPATH` / `PYTHONHOME` / `PYTHONSTARTUP`（本次实际移除 0 项）；不删除系统必要环境变量。
- preflight：`node scripts/packaging-preflight.js`（Python subprocess，cwd `cherry-studio-v1.9`）。归档前首次运行因 preflight 自身「旧 dist 已归档（不存在）」2 项检查失败（rc=1）；归档后复跑 rc=0，`PASS=332 WARN=0 FAIL=0` → `build\preflight_before.txt`（32,051 bytes）与 `build\preflight_before_meta.json`。
- `cherry-studio-v1.9/package.json` version = `1.0.0-h`。

## 打包 attempt 1（失败，允许重试）
- 命令：`pnpm.cmd pack:win:x64`（cwd `cherry-studio-v1.9`，无窗，timeout 1800s，干净 env）。
- rc=1，timed_out=false，开始 `2026-12-20T22:59:17`，耗时 232.55s；日志 `build\pack_attempt1.log`（298,750 bytes / 3437 行）；元数据 `build\pack_attempt1_meta.json`。
- 唯一根因：NSIS 阶段 `7za.exe a -bd -mx=9 ... EurekaAgent-1.0.0-h-x64.nsis.7z .` → `ERROR: Can't allocate required memory!`，`7za.exe process failed 8`；日志中其它 `warning 6000/6001` = 0、`Exit code: 1` = 0。
- 半成品归档：`test_reports\release_1_0_0_h\dist_failed_attempt1_7za_memory\dist\`（`win-unpacked` + `builder-debug.yml`，2310 files / 2,420,751,261 bytes）；`dist` 清空后重试；`build\attempt1_failed_archive.json`。

## 打包 attempt 2（成功）
- 同一命令与干净 env；开始 `2026-12-20T23:05:17`，rc=0，timed_out=false，耗时 346.45s；日志 `build\pack_attempt2.log`（290,504 bytes / 3399 行）；元数据 `build\pack_attempt2_meta.json`。
- `build\pack_meta.json`：`start=2026-12-20T22:59:17`，`end=2026-12-20T23:11:03`，`elapsed_s=579.0`，`rc=0`，`retry=true`，`retry_count=1`，含两次 attempt 记录。
- pack attempt2 log 计数：`warning 6000`=0、`warning 6001`=0、`Error:`=0、`Error`=0、`Exit code: 1`=0；含 NSIS `building target=nsis file=dist\Eureka Agent-1.0.0-h-x64-setup.exe` 与 rename 到 `Eureka-Agent-1.0.0-h-x64-setup.exe`。

## 最终 dist（1.0.0-h）
- 顶层仅：`Eureka-Agent-1.0.0-h-x64-setup.exe`、`builder-debug.yml`、`win-unpacked`；无旧 f/g 版本、`.7z`/`.nsis.7z`、`__uninstaller` 残留；共 2311 files / 3,227,302,801 bytes。
- `win-unpacked`：2309 files / 2,420,740,379 bytes；`out`：3064 files / 124,501,571 bytes。
- 污染扫描（整 dist）：`__pycache__` 目录=0、`.pyc`=0、`.pyo`=0、`test_context_*`=0。
- `builder-debug.yml`：size 18,013；mtime 2026-12-20T23:05:16；sha256 `00bd82541a66aa1b3552a77cc3cdc336ca7df2d76f81507eb6c2f9e9c1b7ea90`；patterns-only（含 `firstOrDefaultFilePatterns`）。

## 新 setup
- 路径：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-h-x64-setup.exe`
- size 806,544,409 bytes；mtime `2026-12-20T23:05:16`；sha256 `d666eed778d67ed7c773237d07e05fe5a0f6eddf83f5b24be0a9fce4d5d61ec2`
- PE 头 `MZ`（is_mz=true）；raw manifest 命中 `requireAdministrator`（ASCII=true、`level="requireAdministrator"` UTF-8=true、UTF-16LE=false）。
- VersionInfo：`FileVersion=1.0.0-h`、`ProductVersion=1.0.0-h`、`ProductName=Eureka Agent`、`CompanyName=Eureka Agent`；`FileDescription=A powerful AI assistant for producer.`（**非**任务字面期望的 `Eureka Agent`；等于 `package.json.description`，且与 1.0.0-g 归档安装包一致，既有基线非本轮回归）。
- 旧 g 归档 setup sha 复核：`e23e6e57...c530ad` 仍在归档中且未变。

## out/main/index.js 与关键标记
- 磁盘 `out\main\index.js`：size 27,353,338；mtime 2026-12-20T22:59:40；sha256 `b828fc9a32a915b0a952b52154f2f8abdde7dc0ab8326edba1ea2793a72d201c`。
- 全部必需标记命中=true：`EUREKA_SPAWN_UNSUPPORTED_PACKAGED`、`PACKAGED_SELF_ITERATION`、`self-iteration`、`23336`、`EUREKA_SELF_ITERATION`、`EUREKA_ISOLATION`、`auxiliary`、`target-diagnostics.json`、`app-error-digest.json`、`EUREKA_PROKARYON_PORT`、`instances`、`instance_launch.log`、`PACKAGED_AUX_CWD_SUBDIR`。
- 标识符命中=true：`buildPackagedRegularSpawnEnv`、`packagedInstanceUserDataDir`、`packagedSeedPath`、`packagedRuntimePortsPath`、`packagedLogFilePath`、`EUREKA_CACHE_DIR`、`EUREKA_API_PORT`、`EUREKA_IS_PACKAGED`、`EUREKA_INSTANCE_TAG`；`eureka_config_seed.json`、`EUREKA_SPECTRUM_OFFSET` 亦命中。
- 旧文案 `打包态仅支持多开浅隔离` 未命中（false；按深隔离 self-iteration 支持为预期变化；`EUREKA_SPAWN_UNSUPPORTED_PACKAGED` 仍在，用于非法 tag）。
- 旧 `aux` 打包 cwd 字面量核查：`eureka/aux` 出现 0 次；`resolveEurekaDataSubdir(..., ["aux"])` 出现 0 次；`PACKAGED_AUX_CWD_SUBDIR = "auxiliary"` 存在且 packaged cwd 调用 `resolveEurekaDataSubdir(e$7, [PACKAGED_AUX_CWD_SUBDIR]`；仅剩 2 处 `"aux"` 字符串字面量：① 资源关闭步骤标签 `["aux", deps.auxDispose]`；② blackbox target-diagnostics 中 `inspectDataDir(..., "aux")` 对旧数据目录的只读巡检，均非 packaged 启动 cwd。

## resources/app.asar
- size 224,214,122；sha256 `319c18736ad056141d09f31267bb0500ac4383274c7c7efe8164b05896101a46`；entries 6365。
- 顶层 keys：`node_modules`、`out`、`package.json`、`resources`；条目数：node_modules=3246、out=3064（其中 out/main=7、out/renderer=3055）、resources=54、package.json=1。
- asar 内 `package.json`：name `EurekaAgent`，version `1.0.0-h`（=1.0.0-h true）。
- asar 内 `out/main/index.js`：size 27,353,338、sha `b828fc9a…72d201c`，与磁盘 `out/main/index.js` **逐字节一致**（size/sha/bytes_equal 均 true）；命中全部必需 main 标记与标识符。
- asar raw 扫描 main + renderer needles 全命中；renderer 必需 4 项均命中于 `out/renderer/assets/AgentPage-Bn_teECb.js`：`共享核`、`共享桥`、`浅隔离，新窗口并行`、`eureka-spawn-status`（另命中 `拉起多开实例（浅隔离，新窗口并行）`、`spawn-preview`）；磁盘 `out\renderer` 扫描一致。
- 关键文件结构合理：package.json + node_modules(3246) + out(3064) + resources(54) 均存在（asar 内无顶层 dist 条目，0 个，属 electron-builder 既有结构）。

## resources/runtime 与历史抽查
- `resources\runtime\manifest.json`：size 12,445；sha256 `835041b48814e7ec24e7cb42208b7bc05e9c09777b9cbd580196b9dc779f0951`；mtime 2026-12-20T23:00:04；`generatedAt=2026-12-20T15:00:04.122Z`（+08:00 即 23:00:04，attempt 1 staging 时重新生成）；`schemaVersion=1.0.0`；platform `win32-x64`。
  - components 版本：`bridge_guardian`/`templates`/`modules`/`public` 均为 `1.0.0-h`；其余为 python/node/git/llama/models/vc_redist/tui 的组件自身版本标识。manifest 文本无 `1.0.0-a..g` 旧版本残留；与 `package.json` 版本（1.0.0-h）一致（**注**：版本叶文档曾记录 4 处组件为 1.0.0-g，本次打包 staging 已重新生成为 1.0.0-h）。
  - win manifest 与 staged `resources/runtime/manifest.json`：sha/size/components/schemaVersion/generatedAt/modulesMirror 全等。
- `bridge_guardian.py`：size 61,635；sha256 `8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399`；与 manifest 组件 sha/size 一致（sha 未变）。
- `python313._pth`：`python313.zip / . / Lib\site-packages / ..\modules`，含 `..\modules` 且无盘符绝对路径。
- provider seed：唯一 1 份 `resource\runtime\modules\模块i_EurekaProkaryon\contracts\provider_contract.json`，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，`deepseek-flash` context=1000000。
- TUI sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb` 未变；`runtime\git\tmp\KEEP.txt` 存在且 `tmp` 为目录；openapi-spec sha256 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef` 未变；session 三文件（execution.py / model_runner.py / provider_runner_pool.py）源与 win/staged sha 全等。
- `auxiliary` 与 `target-diagnostics.json`/`app-error-digest.json` 已确认进入 `out/main/index.js` 与 `app.asar`。

## 静态/文本检查汇总
- `build\postpack_evidence.json`：`checks` 48 项，47 true；`failed_checks=["setup_file_description_eureka_agent_literal"]`；`all_checks_pass=false`（仅该字面期望项，原因见上）；`expectation_discrepancies` 已显式记录。
- 其余检查全 true：归档、仅 7za 内存错重试、attempt2 rc=0、dist 结构/无残留、旧 g/f 归档完好、setup MZ/版本号/ProductName/FileDescription-匹配-package-description/requireAdministrator、package.json 版本、attempt2 日志零错误、out/main 标记/标识符/aux 旧字面量、asar 版本/主入口逐字节一致/renderer 标记/关键结构、manifest 版本与一致性、pth、seed、tui、keep、openapi、session 三文件、污染零。

## 残余 / 未闭合
- 未启动真实打包 app：未首启、未验证 packaged 多开新窗口、未实机验证深隔离 self-iteration 子实例、HSG/CUI auxiliary cwd、blackbox 导出、共享核/共享桥/api 端口。
- 未运行安装器；未运行 live Python/UI probe；未在本叶复跑 Node 单测（由独立复核承担）。
- `FileDescription` 实际为 `A powerful AI assistant for producer.`（package.json description），与任务字面期望 `Eureka Agent` 不一致；未改源码/配置（属既有基线，1.0.0-g 相同）。
- 证据文件：`build\archive_before.json`、`build\attempt1_failed_archive.json`、`build\preflight_before.txt`、`build\preflight_before_meta.json`、`build\pack_attempt1.log`、`build\pack_attempt1_meta.json`、`build\pack_attempt2.log`、`build\pack_attempt2_meta.json`、`build\pack_meta.json`、`build\postpack_evidence.json`、`build\postpack_evidence.txt`、`build\REPORT.md`、`build\archive_dist.py`、`build\run_cmd.py`、`build\postpack.py`、`build\scan_aux.py`。
