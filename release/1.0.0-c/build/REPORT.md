# 1.0.0-c 打包执行报告（2026-12-19）

- 执行叶：打包执行叶（续接 `ses_d7352f843ffegPD2qzh3llQyIw`）
- 结论：**构建成功（rc=0，elapsed=269.64s）并产出 1.0.0-c 安装包，但打包产物烟测发现 1 项真实缺口：`win-unpacked/resources/runtime/bridge_guardian.py` 未随包**（`import bridge_guardian` 烟测 rc=1）。原因（只读定位）：`electron-builder.yml` 的 `extraResources` 逐项列出 runtime（python/modules/public/node/git/llama/models/templates/bin/manifest.json），未包含根级 `runtime/bridge_guardian.py`，虽然 before-pack 已暂存并写入 manifest `components.bridge_guardian`。未修改源码/配置，未重试。其余关键核验全部通过。
- 写面：`cherry-studio-v1.9/dist`（打包自动产物）、`test_reports/release_1_0_0_c/**`；`test_reports/release_1_0_0_b/**` 未改动。

## 1. 环境与归档 1.0.0-b（`build/env_and_archive_record.txt` / `env_snapshot.json`）

- 时间：2026-12-19T17:18:55；内存 avail=**17,336MB** / total=28,356MB（>6144MB 门）。
- 端口 23333 / 23336 / 8770 / 4096 / 5173 / 9334 均 closed；匹配进程仅本执行 python（无 dev/electron/nsis）。
- `EUREKA_SPECTRUM_OFFSET` / `EUREKA_SKIP_RUNTIME_STAGE` / `EUREKA_INSTANCE_TAG` 均为未设置。
- 归当前 1.0.0-b dist（2,310 files / 3,227,061,927 B；顶层 `Eureka-Agent-1.0.0-b-x64-setup.exe` sha256 `faf52d3c…52f2a`、`builder-debug.yml`、`win-unpacked`）→ 同盘 `os.rename` 至 `D:\eureka_agent\test_reports\release_1_0_0_c\dist_1.0.0-b_archive`（2,310 files / 3,227,061,927 B，全部保留）；移动后源 `dist` 不存在。

## 2. 源码前置确认（`build/source_verify.txt` / `.json`，ALL_OK=True）

| 项 | 结果 |
|---|---|
| `package.json version` | **1.0.0-c** ✅ |
| `scripts/before-pack.js` | 含 `..\\modules`、`bridge_guardian.py`、`stageRuntimeRootDeps`、`normalizePythonPth`；`node --check` rc=0 ✅ |
| staged `resources/runtime/python/python313._pth` | `python313.zip / . / Lib\site-packages / ..\modules`（无盘符）✅ |
| staged `resources/runtime/bridge_guardian.py` | 61,635 B，sha256 `8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399`，与根 `D:\eureka_agent\bridge_guardian.py` 同 sha ✅ |
| `modules/模块i_EurekaProkaryon/aep/pool.py` | sha256 `4b329984…970c`；含 `模块i_EurekaProkaryon.aep.shard_worker`，不含旧裸 `"-m", "aep.shard_worker"` ✅ |
| `src/main/services/EurekaDiagnostics.ts` | 含 `eureka-diagnostics:export` / `Eureka-Diagnostics` / `EurekaDiagnostics` ✅ |
| renderer 源 locale | `zh-cn.json` / `PrewarmIndicator.tsx` 含 `导出诊断包` / `预热未完成` ✅ |
| `build/nsis-installer.nsh` | 含 `系统最小内存建议为 8GB`、二次视觉标记（白底 `FFFFFF` / 钢蓝 `3F6E8C` / 白底卡片 / 钢蓝小标题），4 个字体 `Var` 仍在 `!ifndef BUILD_UNINSTALLER` 内 ✅ |
| 源 provider_contract | context=1000000，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155` ✅ |
| `openapi-spec.json` | sha256 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`（未变）✅ |
| `node --check scripts/packaging-preflight.js` | rc=0 ✅ |

## 3. preflight（`build/preflight_before.txt`）

- `node scripts/packaging-preflight.js`（Python subprocess，cwd=`cherry-studio-v1.9`，timeout 120s）
- rc=0，elapsed=1.29s
- **汇总：PASS=330 WARN=0 FAIL=0** ✅（与实际相符）

## 4. 正式打包（`build/pack.log` / `build/pack_meta.json`）

- `pnpm.cmd pack:win:x64`（Python Popen，no-window `0x08000000`，shell=False，cwd=`cherry-studio-v1.9`，timeout 1800s；三个 EUREKA 环境变量未设置）
- 开始 2026-12-19T17:19:52 → 结束 2026-12-19T17:24:21；**rc=0**，timed_out=false，**elapsed=269.64s**（pack.log 输出 3,400 行；文件共 3,411 行）。
- staging：pth 规范化为 `python313.zip | . | Lib\site-packages | ..\modules`；`根级运行依赖 bridge_guardian.py 已暂存（61635 bytes）`；modules 12 模块/500 文件/11.15MB；模块镜像 20 模块/784 文件/30.34MB；manifest components 含 `bridge_guardian`；`runtime bundle 校验通过`；总计 `4204 files / 1810.5MB`。
- NSIS：`building target=nsis file=dist\Eureka Agent-1.0.0-c-x64-setup.exe` → 签名 uninstaller/setup → `[artifact build completed] rename file ...\dist\Eureka Agent-1.0.0-c-x64-setup.exe to ...\dist\Eureka-Agent-1.0.0-c-x64-setup.exe`。
- pack.log 扫描：`warning 6000` 命中 0、`warning 6001` 命中 0；错误标记（`⨯`/`Error:`/`ERR_ELECTRON`/`ELIFECYCLE`/`Exit code: 1`/`failedTask`）命中 0；无 `EUREKA_SKIP_RUNTIME_STAGE`/跳过暂存证据。
- 非致命警告（照实）：npm `Unknown env config` ×4；vite `[EVAL] Warning: Use of direct eval` ×2；node DEP0190；`dependency not found on disk`（非 win 平台 sharp-libvips 排除项）。

## 5. 产物与取证（`build/postpack_evidence.json` / `.txt`）

### dist 顶层（仅 3 项；无残留）

| 条目 | 类型 / 字节 | mtime | sha256 |
|---|---|---|---|
| `D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-c-x64-setup.exe` | 文件 / **806,505,960 B** | 2026-12-19T17:24:21 | **`e5bec41a4500c564de7049b907cca4de4e5ee5d619ebd5a91d86f67dd41b4b47`** |
| `D:\eureka_agent\cherry-studio-v1.9\dist\builder-debug.yml` | 文件 / 18,013 B | 2026-12-19T17:24:21 | `70d16fca6e20ec0a34e19188e8d6a52d9a8d5b8174fef93b6afbe0aa194daac7`（仅 files 模式配置） |
| `D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked` | 目录 / **2,308 files / 2,420,580,371 B** | — | — |

- dist 总计 2,310 files / 3,227,104,344 B；`nsis_7z_present=false`、`uninstaller_present=false`、旧版本条目 `[]`、`unexpected_top=[]`。
- **PE / VersionInfo**：`MZ` = true；`FileVersion=1.0.0-c`、`ProductVersion=1.0.0-c`、`ProductName=Eureka Agent`、`FileDescription=A powerful AI assistant for producer.`、`CompanyName=Eureka Agent`。
- **manifest（UAC）**：
  - `FindResourceW(RT_MANIFEST)` API 读取失败（`err=1813`），方法如实记录；
  - **setup exe 原始字节扫描**：ASCII `requireAdministrator` = **true**，UTF-8 `level="requireAdministrator"` = **true**（UTF-16LE 未命中）；另 `win-unpacked\Eureka Agent.exe` 也含 `requireAdministrator` 与 `level="requireAdministrator"`。⇒ manifest 中存在 requireAdministrator，不是 UAC 未弹的代码缺失证据。
- **8GB 安装器文本**：setup exe raw 扫描（UTF-8 / UTF-16LE）`系统最小内存建议为 8GB` 均未命中（NSIS 压缩，未从二进制确认）；`nsis-installer.nsh` 新布局/8GB 文案已确认，pack.log 安装器与卸载器均编译成功且 0 warning 6000/6001；真实安装页显示未验证。

### 关键入包核验

| 项 | 结果 |
|---|---|
| `win pth` | `python313.zip\n.\nLib\site-packages\n..\modules\n`；含 `..\modules`，无盘符 ✅ |
| `aep/pool.py` | win-unpacked 与源同 sha `4b329984…970c`；含新入口 `模块i_EurekaProkaryon.aep.shard_worker`，无旧裸 `aep.shard_worker` 命令 ✅ |
| **`resources/runtime/bridge_guardian.py`（win-unpacked）** | **MISSING** ❌（staged 存在且与源同 sha；win-unpacked 全树搜索 `bridge_guardian` 命中 0；manifest `components.bridge_guardian` 却声明 size=61635 / path `bridge_guardian.py`） |
| manifest（win-unpacked） | 12,445 B，sha256 `8a6481d067ee39f680726f18a1dff582b9dc3dbf3e5e6cac24faa00de8a7b39d`（与 staged 同 hash）；`generatedAt=2026-12-19T09:20:18.262Z`；components 含 `bridge_guardian`（sha `8BEC36E0…A399`，size 61635，paths `["bridge_guardian.py"]`）；`modulesMirror` 20 模块 / 784 文件 / 30,336,925 B（模块体积随 pool.py 更新变化，如实记录） |
| `app.asar` | 224,135,296 B，sha256 `6e4319f848cab226ae35bdc48936810a77f56e09f82657a9a27024063fd13aa5`；raw 扫描（UTF-8 中文）：`eureka-diagnostics:export`=true、`Eureka-Diagnostics`=true、`EurekaDiagnostics`=true、`导出诊断包`=true、`预热未完成`=true、`系统内存偏紧`=true、`resource_tight`=true、`model_context_overflow`=true、`EUREKA_SPAWN_UNSUPPORTED_PACKAGED`=true ✅ |
| `out/main/index.js` | 27,285,221 B，mtime 2026-12-19T17:19:58，sha256 `8655b693d3c8c24a02fbfeb49dde427b780e00f972792729cca7521ae71284a0`；含 `eureka-diagnostics:export` / `Eureka-Diagnostics` / `EurekaDiagnostics` / `resource_tight` / `model_context_overflow` / spawn 标记全 true；`EurekaDiagnostics.ts` mtime 16:57:28 早于 out ✅ |
| `out/renderer` | 3 个命中文件：`dnd-DZdlIOIi.js`（`resource_tight`）、`i18n-DFuimMvv.js`（`导出诊断包`/`预热未完成`/`resource_tight`）、`index-QszeiSPY.js`（`resource_tight`）✅ |
| provider seed | win-unpacked/resources 仅 1 份 `provider_contract.json`，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，context=1000000 ✅ |
| TUI | 2,949,632 B，sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb` ✅ |
| KEEP.txt | `git/tmp` 为目录；`KEEP.txt` 47 B，sha256 `2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373` ✅ |
| session 三文件 | 源 / staged / win-unpacked 三处同 hash（`execution.py` `c89d1ed9…edb37`、`model_runner.py` `1c96d508…3bbf`、`provider_runner_pool.py` `5f0a5331…b6a1`）✅ |
| 污染扫描 | `test_context_*.py` 命中 0；win-unpacked runtime `__pycache__`=0、`.pyc/.pyo`=0 ✅ |

## 6. 打包产物 python 烟测（`build/postpack_evidence.json.smoke`）

- 环境：`dist\win-unpacked\resources\runtime\python\python.exe`；cwd=`build\smoke_cwd`（临时）；移除 `PYTHONPATH`/`PYTHONHOME`/`EUREKA_*`；附加 `PYTHONDONTWRITEBYTECODE=1`（避免向 dist 写 pycache）；无窗、timeout 30s。

| 测试 | rc | 结果 |
|---|---|---|
| `importlib.util.find_spec('模块0_核适配层')` / `find_spec('模块i_EurekaProkaryon')` | **0** | 均非 None：origin 指向 `win-unpacked\resources\runtime\modules\…\__init__.py` ✅（经 `..\modules` pth 解析成功） |
| `-m 模块0_核适配层.u0_kernel_standalone --status` | **0** | 输出状态 JSON（backend/lease null、f34Guard absent；guardPath 指向 runtime\test_reports 仅为状态路径计算，未创建目录）✅ |
| `import sys; sys.path.insert(0, '<runtime>'); import bridge_guardian` | **1** | **ModuleNotFoundError: No module named 'bridge_guardian'** ❌ — 因 `win-unpacked\resources\runtime\bridge_guardian.py` 缺失（见 §5/§7） |
| `-m 模块i_EurekaProkaryon.aep.shard_worker --help` | **0** | 输出 usage（`--shard-id`/`--host`/`--port`）✅ |
| 烟测后污染 | — | `__pycache__`=0、`.pyc`=0；win-unpacked 仍 2,308 files / 2,420,580,371 B（smoke 未写入/改动产物） |

## 7. 残余与需上级/人类处置

1. **【阻断级缺口】`bridge_guardian.py` 未随包**：before-pack staging 与 manifest 已包含它，但 `electron-builder.yml` 的 `extraResources` 没有 `resources/runtime/bridge_guardian.py → runtime/bridge_guardian.py` 映射，导致 win-unpacked（及安装包载荷）缺少该根级依赖；打包 python 烟测 `import bridge_guardian` 明确失败（rc=1）。修复需在 `electron-builder.yml` 增加映射（或等效配置），本叶未改配置/未重跑。
2. 安装器页面实际视觉/8GB 文案未能从二进制确认（NSIS 压缩）；`nsis-installer.nsh` 二次视觉版与 8GB 文案已静态确认，NSIS installer/uninstaller 编译均成功、0 warning 6000/6001。
3. PE manifest API（FindResourceW）读取 `err=1813`，但 setup raw 扫描确含 `level="requireAdministrator"`（ASCII/UTF-8），且 `win-unpacked\Eureka Agent.exe` 亦含该 manifest。
4. 未运行安装器、未启动 dev、未做首启/干净机/UI 活测；不宣称验收闭合。
5. 非致命构建警告照实保留（npm Unknown env ×4、vite direct eval ×2、DEP0190、非 win sharp 排除）；`selection-hook.node` 仍沿用旧件（同前轮）。

## 8. 证据文件（`test_reports/release_1_0_0_c/build/`）

- `env_snapshot.json`、`env_and_archive_record.txt`
- `source_verify.txt` / `.json`
- `preflight_before.txt`
- `pack.log`、`pack_meta.json`
- `postpack_evidence.json` / `.txt`
- `post_smoke_check.json`
- `REPORT.md`（本文件）
- 脚本：`archive_and_env.py`、`verify_sources.py`、`run_preflight.py`、`run_pack.py`、`postpack.py`、`check_post_smoke.py`
- 归档：`dist_1.0.0-b_archive/`（1.0.0-b 成功产物完整保留）

---

# attempt2 重打成功（2026-12-19，补入 bridge_guardian.py 后完整通过全部烟测）

> 上游修复：`electron-builder.yml:171-175` 新增 `from: resources/runtime/bridge_guardian.py → to: runtime/bridge_guardian.py`；`packaging-preflight.js` 新增 2 断言。本轮先归档上轮缺 `bridge_guardian.py` 的 1.0.0-c 产物，再从干净 dist 重跑。**上节 §7-1 的阻断缺口已闭合（打包产物级）**。

## A2-1. 归档上轮失败产物 + 环境（`build/attempt2_env_and_archive_record.txt`）

- 时间 2026-12-19T17:29:13；`package version=1.0.0-c`；内存 avail=17,578MB / total=28,356MB；端口 23333/23336/8770/4096/5173/9334 均 closed；匹配进程仅本执行 python；三个 EUREKA 环境变量均未设置。
- 归档前 `dist`：2,310 files / 3,227,104,344 B，顶层 `Eureka-Agent-1.0.0-c-x64-setup.exe`（806,505,960 B，sha256 `e5bec41a…b4b47`）、`builder-debug.yml`（sha256 `70d16fca…daac7`）、`win-unpacked`（2,308 files / 2,420,580,371 B）。
- `os.rename` → `D:\eureka_agent\test_reports\release_1_0_0_c\dist_failed_c_missing_bridge_guardian`（全部保留）；源 `dist` 不存在；`dist_1.0.0-b_archive` 保持不动。
- `electron-builder.yml` 映射确认：`from: resources/runtime/bridge_guardian.py` = true、`to: runtime/bridge_guardian.py` = true。

## A2-2. preflight（`build/preflight_before_attempt2.txt`）

- `node scripts/packaging-preflight.js`（Python subprocess，cwd=`cherry-studio-v1.9`，timeout 120s）
- rc=0，elapsed=1.10s；**汇总：PASS=332 WARN=0 FAIL=0** ✅

## A2-3. 正式打包（`build/pack_attempt2.log` / `build/pack_attempt2_meta.json`）

- `pnpm.cmd pack:win:x64`（Python Popen，no-window `0x08000000`，shell=False，cwd=`cherry-studio-v1.9`，timeout 1800s；EUREKA 三个变量移除/未设置）
- 开始 2026-12-19T17:29:31 → 结束 2026-12-19T17:34:55；**rc=0**，timed_out=false，**elapsed=324.17s**（输出 3,400 行；`pack_attempt2.log` 共 3,411 行）。
- staging：`根级运行依赖 bridge_guardian.py 已暂存（61635 bytes）`；manifest components 含 `bridge_guardian`；`runtime bundle 校验通过`；`4204 files / 1810.5MB`。
- NSIS：`building target=nsis file=dist\Eureka Agent-1.0.0-c-x64-setup.exe` → 签名 uninstaller/setup → `[artifact build completed] rename ... to ...\dist\Eureka-Agent-1.0.0-c-x64-setup.exe`。
- pack.log 扫描：`warning 6000` 命中 0；`warning 6001` 命中 0；错误标记（`⨯`/`Error:`/`ERR_ELECTRON`/`ELIFECYCLE`/`Exit code: 1`/`failedTask`）命中 0；仅记录到 env 行 `EUREKA_SKIP_RUNTIME_STAGE=None`（无跳过暂存证据）。
- 非致命警告（照实）：npm `Unknown env config` ×4；vite `[EVAL] Warning: Use of direct eval` ×2；node DEP0190；`dependency not found on disk`（非 win 平台 sharp-libvips 排除项）。

## A2-4. 最终产物（`build/postpack_evidence_attempt2.json` / `.txt`）

| 条目 | 类型 / 字节 | mtime | sha256 |
|---|---|---|---|
| `D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-c-x64-setup.exe` | 文件 / **806,520,283 B** | 2026-12-19T17:34:55 | **`7c1908ea7eafb82a718405fbe4c28950308e5d65ffc254fa8a414d07f1bb8d00`** |
| `D:\eureka_agent\cherry-studio-v1.9\dist\builder-debug.yml` | 文件 / 18,013 B | 2026-12-19T17:34:55 | `a0fdd0aaa459abb5c42d86b360d857001c0ae55718cea2b8e47d3db230f4d84a`（仅 patterns 配置） |
| `D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked` | 目录 / **2,309 files / 2,420,642,142 B** | — | — |

- dist 总计 2,311 files / 3,227,180,438 B；无 `.nsis.7z`、无 `.__uninstaller`、无旧版本条目、`unexpected_top=[]`。
- **PE / VersionInfo**：`MZ`=true；`FileVersion=1.0.0-c`、`ProductVersion=1.0.0-c`、`ProductName=Eureka Agent`、`FileDescription=A powerful AI assistant for producer.`、`CompanyName=Eureka Agent`。
- **manifest（UAC）**：setup raw 扫描 `requireAdministrator`（ASCII）= true、`level="requireAdministrator"`（UTF-8）= true（UTF-16LE 未命中）。
- **8GB 文案**：setup raw（UTF-8/UTF-16LE）未命中（NSIS 压缩，未从二进制确认）；`nsis-installer.nsh` 新视觉布局 + 8GB 文案已静态确认，installer/uninstaller 编译成功且 0 warning 6000/6001。

## A2-5. bridge_guardian 与关键入包核验（本轮关键）

| 项 | 结果 |
|---|---|
| **`win-unpacked\resources\runtime\bridge_guardian.py`** | **EXISTS**，61,635 B，sha256 **`8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399`**，与源 `D:\eureka_agent\bridge_guardian.py` 及 staged 同 sha ✅ |
| manifest `components.bridge_guardian` | 存在：`size=61635`、`sha256=8BEC36E0289C716C008F84809530280E42720C8FA6EE2AACE4A60EC8C1E5A399`、`paths=["bridge_guardian.py"]`、`version=1.0.0-c`；与 win 文件 size/sha 一致（`bridge_guardian_component_matches_file=true`）✅ |
| `python313._pth`（win） | `python313.zip\n.\nLib\site-packages\n..\modules\n`；含 `..\modules`、无盘符绝对路径 ✅ |
| `aep/pool.py`（win） | 82,973 B，sha256 `4b329984…970c`（与源相同）；含 `模块i_EurekaProkaryon.aep.shard_worker`，无旧裸 `aep.shard_worker` 命令 ✅ |
| manifest（win） | 12,445 B，sha256 `77b73c5f794c69d8e3948c3c9cf3f53e38f85ee41612aa0e50f6b520e525ca55`（与 staged 同 hash）；`generatedAt=2026-12-19T09:30:07.024Z`；components 含 `bridge_guardian`；modulesMirror 20 模块 / 784 文件 / 30,336,925 B |
| `app.asar` | 224,135,432 B，sha256 `1443910a910f80cda5e90c1d6b67d2be05954765992e14bf0e43ec3e9b07ce6a`；raw 扫描：`eureka-diagnostics:export` / `Eureka-Diagnostics` / `EurekaDiagnostics` / `导出诊断包` / `预热未完成` / `系统内存偏紧` / `resource_tight` / `model_context_overflow` / `EUREKA_SPAWN_UNSUPPORTED_PACKAGED` 全 **true** ✅ |
| `out/main/index.js` | 27,285,341 B，mtime 2026-12-19T17:29:38，sha256 `050112f9bccb0eef5b21d1135ed3c5faf86edf11538a6c529c14ef2397416860`；含 `eureka-diagnostics:export`、`Eureka-Diagnostics`、`resource_tight`、`model_context_overflow` 全 true ✅ |
| renderer | 3 个命中：`dnd-CNVikUzz.js`（resource_tight）、`i18n-DFuimMvv.js`（导出诊断包/预热未完成/resource_tight）、`index-BHjfCsEY.js`（resource_tight）✅ |
| provider seed | 仅 1 份，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，context=1000000 ✅ |
| TUI | 2,949,632 B，sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb` ✅ |
| KEEP.txt | `git/tmp` 为目录；`KEEP.txt` 47 B，sha256 `2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373` ✅ |
| session 三文件 | 源 / staged / win 三处同 hash（`execution.py` `c89d1ed9…edb37`、`model_runner.py` `1c96d508…3bbf`、`provider_runner_pool.py` `5f0a5331…b6a1`）✅ |
| openapi-spec | sha256 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`（未变）✅ |
| 污染扫描 | `test_context_*.py`=0；win runtime `__pycache__`=0、`.pyc/.pyo`=0 ✅ |

## A2-6. win-unpacked 真实烟测（`postpack_evidence_attempt2.json.smoke`）

- 环境：`dist\win-unpacked\resources\runtime\python\python.exe`；cwd=`build\smoke_cwd_attempt2`；移除 `PYTHONPATH`/`PYTHONHOME`/`EUREKA_*`；`PYTHONDONTWRITEBYTECODE=1`；无窗、timeout 30–60s。

| 测试 | rc | 摘要 |
|---|---|---|
| `find_spec('模块0_核适配层')` / `find_spec('模块i_EurekaProkaryon')` | **0** | 均非 None，origin 位于 `win-unpacked\resources\runtime\modules\…\__init__.py` ✅ |
| `-m 模块0_核适配层.u0_kernel_standalone --status` | **0** | 输出状态 JSON（guard/lease/f34Guard 状态；guardPath 仅路径计算，未创建目录）✅ |
| `sys.path.insert(0, runtime); import bridge_guardian` | **0** | `__file__ = D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked\resources\runtime\bridge_guardian.py` ✅ |
| `-m 模块i_EurekaProkaryon.aep.shard_worker --help` | **0** | 输出 usage（`--shard-id`/`--host`/`--port`）✅ |
| `import 模块0_核适配层.kernel_guardian` | **0** | `__file__ = win-unpacked\resources\runtime\modules\模块0_核适配层\kernel_guardian.py`（其 `_load_bridge_guardian` 成功导入 runtime 根依赖）✅ |
| `import 模块0_核适配层.u0_http_bridge` | **0** | `__file__ = win-unpacked\resources\runtime\modules\模块0_核适配层\u0_http_bridge.py` ✅ |
| 烟测文件变化/污染 | — | win runtime 文件数 2,033 → 2,033；added=[]、removed=[]；`__pycache__`=0、`.pyc`=0 ✅ |

## A2-7. 残余/说明

1. 未运行安装器、未启动 dev、未做首启/干净机/UI 活测；不宣称安装/首启/验收闭合。
2. 安装器页面实际视觉与 8GB 文案未能从二进制确认（NSIS 压缩）；源码布局/8GB 已确认，NSIS 编译 0 warning 6000/6001。
3. 非致命构建警告照实保留（npm Unknown env ×4、vite direct eval ×2、DEP0190、非 win sharp 排除）；`selection-hook.node` 仍沿用旧件。
4. 成功产物保留在 `dist/`；上轮失败产物归档 `dist_failed_c_missing_bridge_guardian/`；1.0.0-b 归档 `dist_1.0.0-b_archive/` 保留。

### attempt2 证据文件（`build/`）

- `attempt2_env_and_archive_record.txt`
- `preflight_before_attempt2.txt`
- `pack_attempt2.log`、`pack_attempt2_meta.json`
- `postpack_evidence_attempt2.json` / `.txt`
- `REPORT.md`（本文件，含本 attempt2 节）
- 脚本：`attempt2_archive_and_env.py`、`run_pack_attempt2.py`、`postpack_attempt2.py`
