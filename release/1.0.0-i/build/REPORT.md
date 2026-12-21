# release_1_0_0_i 打包报告（PASS，最终 attempt 5）

## 结论

- **状态：`PASS`（静态/文本入包核对 62/62 项通过）**——已产出 `D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-i-x64-setup.exe`。
- 最终成功路径：主线程授权 attempt 5 **复用已验证的 out**（attempt 3 完整 renderer 3055 files + attempt 4 重建的 main/preload/proxy），不重跑内存高占用的 `electron-vite build`，直接以一次性子进程 env `ELECTRON_BUILDER_COMPRESSION_LEVEL=5` 运行 `pnpm.cmd exec electron-builder --win --x64` → rc=0，耗时 237.31s；electron-builder `beforePack` 重新 staging 并生成最终安装包。
- 压缩回退原因：attempt 1 与 attempt 3 均在 NSIS 压缩阶段因 `7za.exe a -bd -mx=9 ...` 报 `ERROR: Can't allocate required memory!`（exit 8）；主线程判定为本机 commit/内存资源约束而非源码问题，授权以环境变量一次性降低 7z 压缩级别（不修改仓库配置、不写永久 env）。attempt 4 以 `ELECTRON_BUILDER_COMPRESSION_LEVEL=5` 企图重跑 `pnpm pack:win:x64` 时，先在重复的 `electron-vite build` renderer transform 阶段因原生内存分配失败（`memory allocation of 4951147 bytes failed`，0xC0000409）中止，未到达 7za；故不重复构建，授权 attempt 5 直接运行 electron-builder。
- 本报告仅声明打包构建与静态/文本入包证据；**不宣称**安装器执行、首次启动、多开实机/新窗口、内核/guardian/bridge/UI 实机验收闭合。
- 未修改任何产品源码、版本、配置、依赖、lock 或永久环境变量；未安装、未启动真实打包 app、未杀非本任务进程、未调用 question。

## 已归档 / 未动基线

- 旧 `1.0.0-h` dist 已归档到 `test_reports\release_1_0_0_i\dist_1.0.0-h_archive\dist\`（同盘 rename）：
  - 顶层：`Eureka-Agent-1.0.0-h-x64-setup.exe`、`builder-debug.yml`、`win-unpacked`；2311 files / 3,227,302,801 bytes。
  - 归档 setup sha256 = `d666eed778d67ed7c773237d07e05fe5a0f6eddf83f5b24be0a9fce4d5d61ec2`（与任务期望一致）；最终复核仍一致。
- 既有归档未触碰：`release_1_0_0_h\dist_1.0.0-g_archive`（setup sha `e23e6e57…530ad`）、`release_1_0_0_g\dist_1.0.0-f_archive`（setup sha `7295fb53…11f46`）。
- 失败尝试归档保留：`dist_failed_attempt1_7za_memory\dist`、`dist_failed_attempt3_7za_memory\dist`；attempt 1–4 日志/元数据均保留未覆盖。
- 证据：`build\archive_before.json`、`build\archive_dist.py`。

## 定向测试（前序叶运行记录，本打包叶引用）

| 项 | 命令 | rc | 结果 | 日志 |
|---|---|---|---|---|
| About 新测试 | `pnpm.cmd exec vitest run --project renderer src/renderer/src/pages/settings/__tests__/AboutSettings.eureka.test.tsx`（cwd `cherry-studio-v1.9`） | 0 | 1 file / **4 passed** | `build\vitest_about_final.log` / `vitest_about_meta.json` |
| 搜索默认 UI | `pnpm.cmd exec vitest run --project renderer src/renderer/src/pages/settings/__tests__/eurekaSearchSettings.test.ts`（cwd `cherry-studio-v1.9`） | 0 | 1 file / **31 passed** | `build\vitest_search_final.log` / `vitest_search_meta.json` |
| 搜索默认内核 | `python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q`（cwd `D:\eureka_agent`） | 0 | **86 passed** | `build\pytest_search_final.log` / `pytest_search_meta.json` |

- 测试经 `run_cmd.py` 清理 `EUREKA_*`/`XDG_*`/`PYTHONPATH`/`PYTHONHOME`/`PYTHONSTARTUP`（实际移除 0 项）。

## preflight（五次均通过）

- `node scripts/packaging-preflight.js`（cwd `cherry-studio-v1.9`，无窗，timeout 180s）：
  - 归档后/attempt1 前：rc=0，1.61s，`PASS=332 WARN=0 FAIL=0`（`preflight_before.txt`）
  - attempt2 前：rc=0，1.42s，同结果（`preflight_retry.txt`）
  - attempt3 前：rc=0，1.42s，同结果（`preflight_attempt3.txt`）
  - attempt4 前：rc=0，1.74s，同结果（`preflight_attempt4.txt`）
  - **attempt5 前**：rc=0，2.18s，`PASS=332 WARN=0 FAIL=0`（`preflight_attempt5.txt` / `preflight_attempt5_meta.json`，32,051 bytes / 392 行）
- `cherry-studio-v1.9/package.json` version = `1.0.0-i`（未改）。

## attempt 5 前的 out 复用核对（只读，`build\out_reuse_check.json`）

- `out\renderer`：attempt 3 完整产物 **3055 files** / 94,519,494 bytes；7 顶层（`assets`、`index.html`、`miniWindow.html`、`selectionAction.html`、`selectionToolbar.html`、`traceWindow.html`、`tuiTerminal.html`）；最新 mtime `2026-12-21T14:42:56`；14:45 之后写入文件数 = **0**（未被 attempt 4 半写）。
- renderer 资产 raw 扫描全部命中 About 新文案：`data-eureka-about-beta-notice`、zh-cn 新 tagline、zh-cn 内测提醒、zh-tw tagline/betaNotice、en tagline/betaNotice、`betaNotice` key（命中于 `out/renderer/assets/SettingsPage-CZjic3Jt.js` 与 `i18n-DIFYvfrc.js`）。
- `out\main\index.js`：size 27,354,113；mtime `2026-12-21T14:48:56`（attempt 4 重建）；sha256 `638b6bfd43bb5e583f4192582fb44f22720b5d02d820bb67f6f382c1be2f1508`；既有必需标记（13 项）全部命中；`out\preload\index.js`（79,627 B）与 `out\proxy\index.js`（2,521,358 B）均为 `14:48:56`。
- `resources\runtime\manifest.json` 为 attempt 3 staging（components 四件 `1.0.0-i`）；`builtin_tools.py` 源/staged sha 均 `a0061eb9…cac2f`。
- `dist` 为空；旧 h 归档 sha 匹配。**核对 13/13 项全通过后才开始 attempt 5。**

## 打包尝试历史（失败不计入成功结论）

| attempt | 命令 / env | 耗时 | rc | 结果 |
|---|---|---|---|---|
| 1 | `pnpm.cmd pack:win:x64`（clean env） | 177.13s | 1 | NSIS `7za.exe exit 8 / Can't allocate required memory!`（-mx=9）；半成品归档 `dist_failed_attempt1_7za_memory`（2310 files / 2,420,752,942 B） |
| 2 | 同上 | 13.70s | 3221225477 (0xC0000005) | `electron-vite build` renderer 阶段原生崩溃；无归档，dist 保持空 |
| 3 | 同上（授权干净重试） | 172.22s | 1 | 构建/staging 完成（win-unpacked 内 `1.0.0-i`），再因同 7za 内存错失败；半成品归档 `dist_failed_attempt3_7za_memory`（2310 files / 2,420,753,053 B） |
| 4 | 同上 + 子进程 env `ELECTRON_BUILDER_COMPRESSION_LEVEL=5` | 8.98s | 3221226505 (0xC0000409) | `electron-vite build` renderer transform：`memory allocation of 4951147 bytes failed`；未到 electron-builder/7za；dist 保持空 |
| **5** | **`pnpm.cmd exec electron-builder --win --x64` + 子进程 env `ELECTRON_BUILDER_COMPRESSION_LEVEL=5`（复用已验证 out）** | **237.31s** | **0** | **SUCCESS**；`-mx=5` 生效（见下）；产出最终 setup |

- attempt 5 元数据：`start=2026-12-21T14:55:51`（meta timestamp），`end≈14:59:48`，`timed_out=false`，`rc=0`，`log=pack_attempt5.log`（24,902 bytes / 244 行）；`extra_env_overrides_subprocess_only={"ELECTRON_BUILDER_COMPRESSION_LEVEL":"5"}`，`extra_env_prior_values_in_parent={"ELECTRON_BUILDER_COMPRESSION_LEVEL":null}`（父进程原无该变量，未落永久 env）。
- attempt 5 日志计数：`warning 6000`=0、`warning 6001`=0、`Error:`=0、`Error`=0、`Exit code: 1`=0、`Exit code: 8`=0；含 `building target=nsis file=dist\Eureka Agent-1.0.0-i-x64-setup.exe`、`signing with signtool.exe`、`__uninstaller`、`rename file ...Eureka Agent-1.0.0-i-x64-setup.exe to ...\Eureka-Agent-1.0.0-i-x64-setup.exe`。
- **压缩级别证据（FINDING：成功日志不打印 7za 原始 argv）**：
  1. 子进程 env 覆盖 `ELECTRON_BUILDER_COMPRESSION_LEVEL=5`（仅在本次命令进程，`pack_attempt5_meta.json` 记录）；
  2. `node_modules\.pnpm\app-builder-lib@26.8.1_...\node_modules\app-builder-lib\out\targets\archive.js` 的 `compute7zCompressArgs` 读取该 env，`args.push(`-mx=${process.env.ELECTRON_BUILDER_COMPRESSION_LEVEL}`)` 且 `isLevelSet=true`，从而跳过默认 `-mx=9`（已只读核验并记录于 `postpack_evidence.json → compression_impl_evidence`）；
  3. 包体差异佐证：setup 846,085,679 B 相对 h（-mx=9）806,544,409 B **+39,541,270 B（+4.903%）**，符合压缩级别降低后体积增大的预期。日志中 `-mx=` 字样计数为 0（electron-builder 仅在失败堆栈打印 7za 命令行）。

## 最终 setup（1.0.0-i）

- 路径：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-i-x64-setup.exe`
- size **846,085,679 bytes**；mtime **2026-12-21T14:55:51**；sha256 **`804aee467be532401269a6e2af96bb57b683438979eef1c7b93f8f528923c062`**
- 相对 h 806,544,409 B：`+39,541,270 B`（`+4.903%`）。
- PE 头 `MZ`（is_mz=true）；raw manifest：ASCII `requireAdministrator`=true、`level="requireAdministrator"` UTF-8=true（UTF-16LE=false）；`manifest_level_requireAdministrator_hit=true`。
- VersionInfo：`FileVersion=1.0.0-i`、`ProductVersion=1.0.0-i`、`ProductName=Eureka Agent`、`CompanyName=Eureka Agent`、`FileDescription=A powerful AI assistant for producer.`。
- `FileDescription` 非字面 `Eureka Agent`（等于 `package.json.description`），与 1.0.0-h 归档安装包一致，属既有基线、非本轮回归（非阻断 FINDING）。

## 最终 dist 结构 / 残留

- `dist\` 顶层仅：`Eureka-Agent-1.0.0-i-x64-setup.exe`、`builder-debug.yml`、`win-unpacked`；总 **2311 files / 3,266,845,804 bytes**。
- `win-unpacked`：2309 files / 2,420,742,112 bytes；`out\`：3064 files / 124,503,304 bytes。
- `builder-debug.yml`：size 18,013；mtime `2026-12-21T14:55:51`；sha256 `2600c60e17fc219817072ce70b08ac034cfdda01ff4584ce25294dc078324d92`；patterns-only=true。
- 残留扫描：无 `.7z`/`.nsis.7z`、无 `__uninstaller`、无旧版本（`1.0.0-[a-h]`）路径条目、`__pycache__`=0、`.pyc`=0、`.pyo`=0、`test_context_*`=0（dist 与 resources 均无）。

## resources/app.asar 与 out/main 一致性

- `dist\win-unpacked\resources\app.asar`：size **224,215,855**；sha256 `8db2a3c5c694efb1f86b028b46099a5df7bb8ab928d806f4d67aa449130c66b9`；entries **6365**；顶层 keys：`node_modules`、`out`、`package.json`、`resources`；前缀计数：`node_modules`=3246、`out`=3064、`resources`=54、`package.json`=1（无顶层 dist 条目，同既有结构）。
- asar 内 `package.json`：name `EurekaAgent`、version **`1.0.0-i`**。
- asar 内 `out/main/index.js` 与磁盘 `out\main\index.js` **逐字节一致**（size 27,354,113 / sha256 `638b6bfd…1508` 均相等）；主进程必需标记 13 项全命中、标识符 9 项全命中；`auxiliary` / `target-diagnostics.json` / `app-error-digest.json` 保留；旧 `eureka/aux` 计数 0、`PACKAGED_AUX_CWD_SUBDIR = "auxiliary"` 存在。
- asar raw 扫描（整包）全部命中 About 新文案与既有 renderer 标记；asar 内 renderer 条目命中：
  - `out/renderer/assets/SettingsPage-CZjic3Jt.js`：`data-eureka-about-beta-notice`、`betaNotice`；
  - `out/renderer/assets/i18n-DIFYvfrc.js`：zh-cn tagline / zh-cn 内测提醒 / zh-tw tagline / zh-tw 内测提醒 / en tagline / en 内测提醒 / `betaNotice`；
  - 必需三语/属性核对全通过（实际三语 6 条文案 + 属性 + key 全部命中，磁盘 `out/renderer/assets` 扫描一致）。
- renderer 既有标记全命中：`共享核`、`共享桥`、`浅隔离，新窗口并行`、`eureka-spawn-status`（另命中 `拉起多开实例（浅隔离，新窗口并行）`、`spawn-preview`）。

## resources/runtime 与历史基线对比

- `manifest.json`：size 12,445；`generatedAt=2026-12-21T06:52:01.225Z`（attempt 5 beforePack staging，本地 14:52:01）；`schemaVersion=1.0.0`；platform `win32-x64`；`bridge_guardian`/`templates`/`modules`/`public` 均为 **`1.0.0-i`**；manifest 文本无旧 `1.0.0-[a-h]` 残留；win 与 staged（`resources/runtime/manifest.json`）sha/size/components/schemaVersion/generatedAt/modulesMirror **全等**。
- `bridge_guardian.py`：61,635 B，sha `8bec36e0…a399`（与组件记录一致，同 h）。
- `python313._pth`：`python313.zip / . / Lib\site-packages / ..\modules`，含相对 `..\modules`、无盘符绝对路径。
- `builtin_tools.py`：源 / staged / win-unpacked 三处 all equal，size 386,872，sha256 **`a0061eb9f1f391db02a19efa6b74e19db297fff0d12535b1a5723cecf49cac2f`**；含 `DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER`。
- 与 h 归档对比（`win-unpacked\resources` 对 `dist_1.0.0-h_archive\dist\win-unpacked\resources`）：
  - provider seed：唯一 1 份，sha `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`（未变），`deepseek-flash` context=1000000；
  - TUI `eureka-tui.exe`：2,949,632 B，sha `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`（未变）；
  - `git\tmp\KEEP.txt`：47 B，sha `2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373`（未变），`git\tmp` 为目录；
  - `openapi-spec.json`：90,317 B，sha `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`（未变；五次 attempt 前后均一致，`generate:openapi` 命中 mtime cache）；
  - session 三文件（`execution.py` `c89d1ed9…db37`、`model_runner.py` `1c96d508…3bbf`、`provider_runner_pool.py` `5f0a5331…a1`）：源 / staged / win 三处相等，且与 h 归档 win 相同（未变）。

## 静态/文本检查汇总

- `build\postpack_evidence.json`：`checks` **62 项全部 true**，`failed_checks=[]`，`all_checks_pass=true`。
- `build\attempt5_state.json`：本次成功尝试的关键快照（setup/dist/asar/manifest/builtin_tools/compare/compression 证据）。

## FINDINGS / 残余 / 未闭合

- **FINDING-1（基线事实，非阻断）**：`FileDescription` 实际为 `A powerful AI assistant for producer.`（= `package.json.description`），非任务早期字面 `Eureka Agent`；`ProductName`/`CompanyName` 均为 `Eureka Agent`，且与 1.0.0-h 归档安装包一致（既有基线，未改源码/配置）。
- **FINDING-2（日志口径，非阻断）**：attempt 5 成功日志不输出 7za 原始命令行（`-mx=` 计数 0）；`-mx=5` 由 env 覆盖记录 + app-builder-lib `compute7zCompressArgs` 源码路径 + setup 体积增量 +4.903% 三重佐证（详见上）。
- **残余风险 / 未在本叶闭合**：
  - 未运行安装器、未首启真实打包 app、未验证多开新窗口/深隔离 self-iteration/HSG-CUI auxiliary cwd/blackbox 导出/共享核桥端口；未执行 live Python/UI probe。
  - 压缩级别 5 为环境资源约束下的一次性回退（包体较 h +4.90%）；如后续要求 -mx=9 打包，需在 commit/内存资源充足的条件下另行授权重跑。
  - 未运行全仓 typecheck/lint（前序叶注明工作区有既有非本改改动；定向测试与 preflight 已通过）。
  - 临时 out 复用前提：attempt 5 复用 attempt 3 renderer + attempt 4 main/preload/proxy，已按只读核对 13/13 项并记录；未重新运行 electron-vite build。
- **证据/脚本索引**：`build\archive_before.json`、`archive_dist.py`、`archive_failed.py`、`run_cmd.py`、`run_cmd_attempt.py`、`prepack_snapshot.json`、`verify_out_reuse.py`、`out_reuse_check.json`、`check_compression_level_impl.py`、`postpack.py`、`postpack_evidence.json` / `.txt`、`attempt5_state.json`、`pack_meta.json`、`pack_attempt{1..5}.log` / `_meta.json`、`attempt{1,3}_failed_archive.json`、`attempt3_state.json`、`attempt4_state.json`、`preflight_{before,retry,attempt3,attempt4,attempt5}.txt` / `_meta.json`、`vitest_*`、`pytest_*`、`REPORT.md`。
