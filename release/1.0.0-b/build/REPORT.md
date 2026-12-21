# Eureka Agent 1.0.0-b 打包执行报告（2026-12-19）

- 执行叶：首次实际打包执行叶（续接 `ses_d7352f843ffegPD2qzh3llQyIw`）
- 结论：**打包失败（rc=1，耗时 247.36s）——未产出 1.0.0-b 安装包**。失败点为 NSIS 卸载器编译阶段：`warning 6001: Variable "EurekaUiFontHero" not referenced or never set, wasting memory!` 被 electron-builder 视为 error（`Error: warning treated as error`）。未修改源码/配置，未重试。
- 写面：仅 `dist/**`（构建自动产物）、`test_reports/release_1_0_0_b/build/**`；1.0.0-a dist 备份完整保留。

## 1. 归档 1.0.0-a dist（`build/dist_1.0.0-a_archive_record.txt`）

- 归档前：`cherry-studio-v1.9\dist` 存在，2,310 files / 3,227,050,066 B，顶层：
  - `Eureka-Agent-1.0.0-a-x64-setup.exe`：806,492,200 B，mtime 2026-12-19T13:34:59，sha256 `e2035d0accacbcaf3f7391c321c1dc9164d05685abc05704b0703928ed119760`
  - `builder-debug.yml`：18,013 B，sha256 `b085eb75667f38b2ae4a761ae45f75268452d4fd2ecd08e273dbe523aff4c99a`
  - `win-unpacked\`：2,308 files / 2,420,539,853 B
- 同盘 `os.rename` → `D:\eureka_agent\test_reports\release_1_0_0_b\dist_1.0.0-a_archive`（全部保留）。
- 移动后源 `dist` 不存在（空/缺失确认），随后以干净 dist 进入预检与打包。

## 2. 源码前置确认（`build/source_verify.txt` / `.json`，ALL_OK=True）

| 项 | 结果 |
|---|---|
| `package.json` version | **`1.0.0-b`** ✅ |
| `src/main/services/EurekaRuntimeManager.ts` | mtime 2026-12-19T14:19:24；含 `RESOURCE_GATE_MB` / `RESOURCE_WARN_MB` / `3072` / `6144` / `resource_tight` / `warning` 全部为 true ✅ |
| `build/nsis-installer.nsh` | mtime 2026-12-19T14:25:14；含 `系统最小内存建议为 8GB` 与 `8GB 内存提醒高亮框` 注释 ✅ |
| 源 `modules\模块i_EurekaProkaryon\contracts\provider_contract.json` | `deepseek-flash.limit.context = 1000000`，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155` ✅ |
| `node --check scripts/before-pack.js` | rc=0 ✅ |
| `node --check scripts/packaging-preflight.js` | rc=0 ✅ |

## 3. preflight before（`build/preflight_before.txt`）

- `node scripts/packaging-preflight.js`（Python subprocess，cwd=`cherry-studio-v1.9`，timeout 120s）
- rc=0，elapsed=1.17s
- **汇总：PASS=320 WARN=0 FAIL=0** ✅（干净 dist 下符合预期）

## 4. 正式打包（`build/pack.log` / `build/pack_meta.json`）

- `pnpm.cmd pack:win:x64`（Python Popen，no-window `0x08000000`，shell=False，cwd=`cherry-studio-v1.9`，timeout 1800s；`EUREKA_SPECTRUM_OFFSET` / `EUREKA_SKIP_RUNTIME_STAGE` / `EUREKA_INSTANCE_TAG` 均未设置）
- 开始 2026-12-19T14:28:41 → 结束 2026-12-19T14:32:48；**rc=1**，timed_out=false，**elapsed=247.36s**（pack.log 3,501 行）
- 已通过阶段：
  - `generate:openapi`、`electron-vite build`（built in 5.04s / 235ms / 27ms / 11.87s）
  - `pnpm rebuild selection-hook`
  - before-pack staging：`runtime stage：模块镜像树（20 模块 / 784 文件 / 30.34MB）`、`runtime bundle 校验通过`、`4203 files / 1810.5MB`
  - `win-unpacked` 打包完成（2,308 files / 2,420,546,255 B）
  - `dist\EurekaAgent-1.0.0-b-x64.nsis.7z` 生成（805,920,597 B）
- **失败阶段（NSIS / makensis）**：
  - `• building target=nsis file=dist\Eureka Agent-1.0.0-b-x64-setup.exe archs=x64 oneClick=false perMachine=true`
  - `⨯ ...\Bin\makensis.exe process failed ERR_ELECTRON_BUILDER_CANNOT_EXECUTE`
  - `Command line defined: "BUILD_UNINSTALLER"` → `UNINSTALLER_OUT_FILE=...\dist\Eureka Agent-1.0.0-b-x64-setup.__uninstaller.exe`
  - **首错（first error）**：`warning 6001: Variable "EurekaUiFontHero" not referenced or never set, wasting memory!`
  - `Error output:` → `Error: warning treated as error`（`builder-util`，Exit code 1）
  - `ELIFECYCLE Command failed with exit code 1.`
- 失败根因（只读观察，未修改）：`build/nsis-installer.nsh` 第 32 行 `!ifndef BUILD_UNINSTALLER` 守卫在第 446 行结束；新增字体变量声明 `Var EurekaUiFontHero` / `Var EurekaUiFontAlertTitle` / `Var EurekaUiFontNotice` / `Var EurekaUiFontBody` 位于第 450-453 行（守卫之外），其使用在 `!macro customWelcomePage` 内（第 455 行起）。`makensis` 的卸载器 pass（`BUILD_UNINSTALLER` 已定义）不展开 `customWelcomePage`，因此该 pass 中 `EurekaUiFontHero` 已声明但从未使用 → `warning 6001` → 被当作 error。修复方向由上游决定（本叶无源码写权，未改）。
- 非致命警告（记录）：npm `Unknown env config` ×4；vite `[EVAL] Warning: Use of direct eval`（@protobufjs/inquire）；node DEP0190；`dependency not found on disk`（非 win 平台 sharp-libvips 排除项）。

## 5. 失败后现场（`build/failure_evidence.json` / `.txt`）

- `dist` 当前为**失败残留**（未删除、未归档）：
  - 顶层：`EurekaAgent-1.0.0-b-x64.nsis.7z`（805,920,597 B）、`builder-debug.yml`（18,013 B）、`win-unpacked\`（2,308 files / 2,420,546,255 B）
  - **无** `Eureka-Agent-1.0.0-b-x64-setup.exe`（NSIS 失败，未产出安装包）
  - 总计 2,310 files / 3,226,484,865 B
- 新代码已进入部分构建物（仅作诊断，不构成成功交付）：
  - `out/main/index.js`：27,261,769 B，mtime 2026-12-19T14:28:48，sha256 `3da95cb07a33911c94776f1ee526e707bea4d23230f7bbe621dfa805a863a7d7`；含 `resource_tight` = true、`model_context_overflow` = true、`系统内存偏紧` = true（UTF-8 字节扫描）
  - `win-unpacked\resources\app.asar`：224,101,982 B，sha256 `b46a7878897168a36f635e1498da91283bbf54ae56500a345042659054545a3c`；原始字节扫描含 `resource_tight` = true、`model_context_overflow` = true、`系统内存偏紧` = true
  - `EurekaRuntimeManager.ts` mtime 14:19:24 早于 `out/main/index.js` 14:28:48 ✅（新逻辑已编译）
- 1.0.0-a 备份确认完好：`dist_1.0.0-a_archive\Eureka-Agent-1.0.0-a-x64-setup.exe`（806,492,200 B，sha256 `e2035d0a…119760`）。
- 未运行安装器、未启动 dev、未做首启/干净机验证；未修改任何源码/配置。

## 6. 证据文件（`build/`）

- `dist_1.0.0-a_archive_record.txt`
- `source_verify.txt` / `source_verify.json`
- `preflight_before.txt`
- `pack.log`、`pack_meta.json`
- `failure_evidence.txt` / `failure_evidence.json`
- `REPORT.md`（本文件）
- 脚本：`archive_dist.py`、`verify_sources.py`、`run_preflight.py`、`run_pack.py`、`failure_evidence.py`

---

# attempt2 成功（2026-12-19，1.0.0-b 最终安装包已产出）

> 上轮失败已由上游修复：`build/nsis-installer.nsh:451-456` 将 4 个 `Var EurekaUiFont*` 包入 `!ifndef BUILD_UNINSTALLER`（安装器/卸载器最小探针 rc=0/0，反事实复现 6001）。本轮归档上轮失败残留后，从干净 dist 完整重跑并成功。

## A2-1. 归档上轮失败残留（`build/dist_failed_attempt1_archive_record.txt`）

- 移动前：`dist` 存在，2,310 files / 3,226,484,865 B，顶层 `EurekaAgent-1.0.0-b-x64.nsis.7z`（805,920,597 B，sha256 `5763c549…df5e`）、`builder-debug.yml`（18,013 B，sha256 `c8f49f3f…8f51`）、`win-unpacked`（2,308 files / 2,420,546,255 B）。
- `os.rename` → `D:\eureka_agent\test_reports\release_1_0_0_b\dist_failed_attempt1_fontvars`（全部保留）。
- 移动后源 `dist` 不存在；1.0.0-a 归档 `dist_1.0.0-a_archive` 保持不变。

## A2-2. 源码确认（`build/source_verify_attempt2.txt` / `.json`，ALL_OK=True）

- `package.json version = 1.0.0-b` ✅
- `EurekaRuntimeManager.ts`（mtime 2026-12-19T14:19:24）含 `RESOURCE_GATE_MB` / `RESOURCE_WARN_MB` / `3072` / `6144` / `resource_tight` / `warning` ✅
- `build/nsis-installer.nsh`（mtime 2026-12-19T14:34:43）：含 `系统最小内存建议为 8GB`；4 个字体 `Var` 确认被 `!ifndef BUILD_UNINSTALLER … !endif` 包裹 ✅
- 源 `modules\模块i_EurekaProkaryon\contracts\provider_contract.json`：context=1000000，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155` ✅
- `node --check scripts/before-pack.js` rc=0；`node --check scripts/packaging-preflight.js` rc=0 ✅

## A2-3. preflight before（`build/preflight_before_attempt2.txt`）

- `node scripts/packaging-preflight.js`（Python subprocess），rc=0，elapsed=1.12s
- **PASS=320 WARN=0 FAIL=0** ✅

## A2-4. 正式打包（`build/pack_attempt2.log` / `build/pack_attempt2_meta.json`）

- `pnpm.cmd pack:win:x64`（Python Popen，no-window `0x08000000`，shell=False，cwd=`cherry-studio-v1.9`，timeout 1800s；三个 EUREKA 环境变量均未设置）
- 开始 2026-12-19T14:36:50 → 结束 2026-12-19T14:41:02；**rc=0**，timed_out=false，**elapsed=252.02s**（pack_attempt2.log 共 3,408 行）。
- staging：`runtime bundle 校验通过`；`4203 files / 1810.5MB`；`模块镜像树（20 模块 / 784 文件 / 30.34MB）`。
- **NSIS 成功**：`building target=nsis file=dist\Eureka Agent-1.0.0-b-x64-setup.exe` → 签名 `...setup.__uninstaller.exe` / `...setup.exe` → `[artifact build completed] rename file ...\dist\Eureka Agent-1.0.0-b-x64-setup.exe to ...\dist\Eureka-Agent-1.0.0-b-x64-setup.exe`。
- pack.log 扫描（`postpack_evidence_attempt2.json.pack_log_scan`）：`warning 6000` 命中 0、`warning 6001` 命中 0、错误标记（`⨯`/`Error:`/`ERR_ELECTRON`/`ELIFECYCLE`/`Exit code: 1`/`failedTask`）命中 0。
- 非致命警告（照实记录）：npm `Unknown env config` ×4；vite `[EVAL] Warning: Use of direct eval` ×2；node DEP0190；`dependency not found on disk`（非 win 平台 sharp-libvips 排除项）。

## A2-5. 最终产物与取证（`build/postpack_evidence_attempt2.json` / `.txt`）

### dist 顶层（仅 3 项；无残留）

| 条目 | 类型 / 字节 | mtime | sha256 |
|---|---|---|---|
| `D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-b-x64-setup.exe` | 文件 / **806,497,246 B** | 2026-12-19T14:41:02 | **`faf52d3cdc4c1fc867e216ad68b5d7549fa5a1332defb5a099c1caa05f552f2a`** |
| `D:\eureka_agent\cherry-studio-v1.9\dist\builder-debug.yml` | 文件 / 18,013 B | 2026-12-19T14:41:02 | `55eeb86ed5a3f9da8c92ffe812ad63c09df0813dd36f2cc28781fe21878270d7` |
| `D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked` | 目录 / **2,308 files / 2,420,546,668 B** | — | — |

- `dist` 总计 2,310 files / 3,227,061,927 B。
- 残留检查：`nsis_7z_present = false`、`uninstaller_present = false`、`version_1_0_0_a_entries = []`；顶层无 1.0.0-a、无空格名旧文件。
- `builder-debug.yml` 内容仅为 files 匹配模式配置（不含版本/产物名），`contains_1_0_0_b = false`、`mentions_setup_name = false`（如实记录，不适用断言）。
- **PE 与版本信息**：`is_mz = true`（magic `MZ`）；VersionInfo：`FileVersion = 1.0.0-b`、`ProductVersion = 1.0.0-b`、`ProductName = Eureka Agent`、`CompanyName = Eureka Agent`、`FileDescription = A powerful AI assistant for producer.` ✅

### 新代码入包核验（1.0.0-b 特性）

| 项 | 结果 |
|---|---|
| `resources\app.asar` | 224,102,395 B，sha256 `66860d0da2249e0e31b1d4414b825c840841fce9c76aa4268351b6011ff933b7`；**原始字节只读扫描**（中文用 UTF-8 编码匹配，另查 UTF-16LE）：`resource_tight` = **true**；`model_context_overflow` = **true**；`系统内存偏紧`（UTF-8）= **true**（UTF-16LE = false）；`EUREKA_SPAWN_UNSUPPORTED_PACKAGED` = true |
| `out/main/index.js` | 27,262,198 B，mtime 2026-12-19T14:36:57，sha256 `fb593e92fe412ae3711117fd2b54811f7265b2e2b818c294b77d66b27c0a0e89`；同法扫描 `resource_tight` = true、`model_context_overflow` = true、`系统内存偏紧` = true |
| 源码 mtime 早于 out | `EurekaRuntimeManager.ts` mtime 2026-12-19T14:19:24 早于 `out/main/index.js` 14:36:57 ✅ |
| renderer 产物标记 | `out/renderer/assets/` 中命中含 `resource_tight` 或 `系统内存偏紧` 的文件 3 个：`dnd-Ds3tq6zC.js`、`i18n-Ua8H6hrS.js`、`index-B3OLLviy.js` |
| 8GB 安装器页面 | 源码 `nsis-installer.nsh` 含 `系统最小内存建议为 8GB` 且字体 `Var` 已入 `!ifndef BUILD_UNINSTALLER`；NSIS 编译成功（见 A2-4）；安装器页面实际显示/截图未验证（未运行安装器） |

### win-unpacked 复核

| 项 | 结果 |
|---|---|
| provider 种子 | `resources\runtime\modules\模块i_EurekaProkaryon\contracts\provider_contract.json`：3,977 B，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，`deepseek-flash.limit.context = 1000000`；win-unpacked/resources 全树仅此 1 份 ✅ |
| TUI exe | `resources\eureka-tui\eureka-tui.exe`：2,949,632 B，sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`（源/staged/win 同 hash）✅ |
| `git/tmp/KEEP.txt` | 47 B，sha256 `2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373`，内容 `MSYS/Git Bash /tmp 目录占位，请勿删除\n`；`git/tmp` 为目录；与 staged 同 hash ✅ |
| session 三文件 | 源 / staged / win-unpacked 三处同 hash：`execution.py` 477,280 B `c89d1ed9…edb37`；`model_runner.py` 82,789 B `1c96d508…3bbf`；`provider_runner_pool.py` 35,143 B `5f0a5331…b6a1` ✅ |
| manifest / modulesMirror | win manifest 12,174 B，sha256 `8e83a8395f654d5d9e54a77fe3895098dcd2748e42777559f6e54bf7b7bd07a8`（与 staged 同 hash），`generatedAt=2026-12-19T06:37:17.206Z`；`modulesMirror` = 20 模块 / 784 文件 / 30,336,406 B ✅ |
| `openapi-spec.json` | sha256 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`（未变）✅ |
| 污染扫描 | `test_context_*.py` 命中 0；win-unpacked runtime `__pycache__`=0、`.pyc/.pyo`=0 ✅ |
| 关键件在位 | `python\python.exe`、`node\node.exe`、`git\cmd\git.exe`、`git\usr\bin\bash.exe`（=sh hash `3fdb5db6…acbef`）、`git\usr\bin\msys-2.0.dll`、`llama\{cpu,cuda,vulkan}\llama-server.exe`、模型 432,041,824 B、`vc_redist.x64.exe` 25,635,768 B、`templates\eureka\{rules,skills,agents}`、模块17 两文件均在位 ✅ |

## A2-6. 残余/说明

1. 未运行安装器、未启动 dev、未做首启/干净机/实际页面截图验证；不宣称安装、首启或干净机闭合。
2. 构建非致命警告照实保留：npm Unknown env config ×4；vite direct eval ×2；DEP0190；非 win 平台 sharp-libvips 依赖不在盘（排除项）。
3. `selection-hook.node` 仍沿用 2026-09-11 旧文件（`pnpm rebuild selection-hook` 经 `node-gyp-build` 未刷新）。
4. 成功产物保留原位 `dist/`；三个归档（1.0.0-a 归档、1.0.0-b 失败残留归档、本轮成功）均保留。

### attempt2 证据文件（`build/`）

- `dist_failed_attempt1_archive_record.txt`
- `verify_sources_attempt2.py`、`source_verify_attempt2.txt` / `.json`
- `preflight_before_attempt2.txt`
- `pack_attempt2.log`、`pack_attempt2_meta.json`
- `postpack_evidence_attempt2.json` / `.txt`
- 脚本：`archive_failed_attempt1.py`、`verify_sources_attempt2.py`、`run_pack_attempt2.py`、`postpack_attempt2.py`
