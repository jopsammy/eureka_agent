# Eureka Agent 1.0.0-h 最终独立复核报告

- 日期：2026-12-20
- 角色：1.0.0-h 独立最终复核叶（general 新会话，非实现/打包者）
- 边界：未改源码/配置/测试/version/dist/resources；未安装、未启动真实 Electron、未读真实密钥、未触真实 `D:\EurekaCache`；只读 + 短测试；只写本目录 `test_reports/release_1_0_0_h/final_verify/**`
- 测试环境：cwd `D:\eureka_agent\cherry-studio-v1.9`，`EUREKA_PROJECT_ROOT=D:\eureka_agent`

## 一、三值结论

| 维度 | 判定 | 说明 |
|---|---|---|
| 产物（final setup） | **PASS** | size/mtime/SHA256/PE/VersionInfo/raw manifest 与报告一致；旧 g 归档 setup SHA 仍一致 |
| 入包（关键标记/版本/文件一致性） | **PASS**（附 1 项非阻断漂移） | out/main 与 asar 内完全一致；关键标记齐；package/asar/manifest 组件版本 1.0.0-h；但 `runtime/manifest.json` 的 modules 计数与实际 dist runtime 有 `.gitkeep` 漂移（F3） |
| 单测 | **PASS** | main 目标 7 文件 **121/121**；blackbox 全套 18 文件 **145/145**；renderer-browser 目标 3 文件 **30/30** |
| 源码复核（可拉起判据） | **PASS** | 未发现会导致打包 SI 实际拉不起来的源码级 spawn/ready 阻断；A/B/C 修复成立；存在 F1–F6 非阻断缺陷/残余（F1/F2/F3 建议发布前裁决） |
| 完整发布（实机验收） | **UNDECIDABLE** | 按边界未真实安装、首启、点击深/浅隔离新窗口、未实机验 HSG/CUI 守护；blackbox 新文件真实目标机 E2E 未验 |

**总判定：静态/打包产物/单测范围通过，可进入目标机安装验收；完整发布尚未闭合（实机验收 UNDECIDABLE），并请对 F1–F3 作发布裁决。**

## 二、独立实测：工件 / 入包 / 版本

### 2.1 final setup 与旧 g 归档

| 项 | 实测 |
|---|---|
| final setup | `cherry-studio-v1.9/dist/Eureka-Agent-1.0.0-h-x64-setup.exe` |
| size | **806,544,409 B** |
| mtime | **2026-12-20T23:05:16.8676018+08:00** |
| SHA256 | **`d666eed778d67ed7c773237d07e05fe5a0f6eddf83f5b24be0a9fce4d5d61ec2`** |
| PE / raw manifest | 首字节 `4D 5A`（MZ）；raw manifest 命中 `requireAdministrator` ×1、`asInvoker` ×0 |
| VersionInfo | FileVersion=`1.0.0-h` / ProductVersion=`1.0.0-h` / ProductName=`Eureka Agent` / FileDescription=`A powerful AI assistant for producer.` / CompanyName=`Eureka Agent`；原始数值 FILEVERSION/PRODUCTVERSION 为 `1.0.0.0`（Windows 4 段数值字段） |
| 旧 g setup | `test_reports/.../dist_1.0.0-g_archive/dist/Eureka-Agent-1.0.0-g-x64-setup.exe`；size 806,536,321；SHA256 **`e23e6e57a0d3c1b65352277cf68af36e4ebcf260a4344eb00c2e9d9646c530ad`**；VersionInfo 字符串 `1.0.0-g`，FileDescription 同 h |

### 2.2 dist 结构 / 体积 / 干净度

- `dist` 顶层仅 3 项：`win-unpacked/`、`builder-debug.yml`、`Eureka-Agent-1.0.0-h-x64-setup.exe`。
- `dist` 全树：**2,311 files / 3,227,302,801 B**；`win-unpacked`：**2,309 files / 2,420,740,379 B**。
- 旧 g 归档：dist 2,311 files / 3,227,242,143 B；win-unpacked 2,309 / 2,420,687,809 B。
- `dist` 全树 `__pycache__` dirs=0、`.pyc`=0、`.pyo`=0。

### 2.3 out/main、app.asar、package、manifest

| 项 | 实测 |
|---|---|
| `out/main/index.js` | 27,353,338 B；SHA256 **`b828fc9a32a915b0a952b52154f2f8abdde7dc0ab8326edba1ea2793a72d201c`** |
| `resources/app.asar` | 224,214,122 B；SHA256 **`319c18736ad056141d09f31267bb0500ac4383274c7c7efe8164b05896101a46`**；entries **6,365** |
| asar 内 `out/main/index.js` | size/SHA256 与磁盘完全相同（`asarEqualsDisk=true`） |
| package.json | root `EurekaAgent@1.0.0-h`；asar 内 `package.json` 同为 `1.0.0-h`、main=`./out/main/index.js`、description 一致 |
| runtime manifest | `resources/runtime/manifest.json` 合法 JSON；`schemaVersion=1.0.0`；`generatedAt=2026-12-20T15:00:04.122Z`；`platform=win32-x64` |
| manifest 组件版本 | `bridge_guardian / templates / modules / public = 1.0.0-h`；`python=3.13 embeddable (F702 1-01c payload)`、`node=24.11.1`、`git=2.56.1.2`、`llama=b12921`、`models=qwen2.5-0.5b-instruct (Q3_K_M)`、`vc_redist=VS 2015-2022 x64 (14.x)`、`tui=release`（旧 g 对应 4 项为 `1.0.0-g`，其余相同） |
| `bridge_guardian.py` | size 61,635；SHA256 **`8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399`**，与 manifest 一致 |
| `python313._pth` | `python313.zip / . / Lib\site-packages / ..\modules`（含 `..\modules`） |
| provider seed | `resources/runtime/modules/模块i_EurekaProkaryon/contracts/provider_contract.json` 存在，3,977 B |

### 2.4 打包记录旁证（非产品判定）

- attempt1：`pack_attempt1_meta.json` rc=1、232.55s；日志确有 7za `ERROR: Can't allocate required memory!`（7za exit 8），失败 dist 已归档。
- attempt2：`pack_attempt2_meta.json` rc=0、346.45s；setup mtime `23:05:16` 与 attempt2 完成一致；两 attempt 时长合计 579.0s。
- 口径提示：`run_cmd.py` 的 `meta.timestamp` 是**完成时刻**而非起始时刻；`pack_meta.json` 的 `start/end`（22:59:17→23:11:03）与 attempt 时序/文件 mtime 不一致（报告生成口径问题，不影响产物）。产物 SHA/mtime 独立复核一致。

## 三、关键标记与 `aux` 语境

### 3.1 out/main（磁盘与 asar packed 内容计数一致）

| 标记 | 计数 | 标记 | 计数 |
|---|---:|---|---:|
| `auxiliary` | 7 | `EUREKA_SELF_ITERATION` | 12 |
| `EUREKA_ISOLATION` | 5 | `EUREKA_PROKARYON_PORT` | 2 |
| `23336` | 11 | `instances` | 338 |
| `instance_launch.log` | 1 | `target-diagnostics.json` | 4 |
| `app-error-digest.json` | 5 | `EUREKA_SPAWN_UNSUPPORTED_PACKAGED` | 2 |
| `PACKAGED_SELF_ITERATION` | 3 | `self-iteration` | 32 |

- 旧 g asar 对照：`auxiliary=0`、`EUREKA_SELF_ITERATION=10`、`EUREKA_PROKARYON_PORT=1`、`PACKAGED_SELF_ITERATION=0`、`target-diagnostics.json=0`、`app-error-digest.json=0`；且旧 g 实际含 `resolveEurekaDataSubdir(e$7, ["aux"], getUserDataDir())`。
- h 的 `aux` 引号字面量仅 2 处：① 关闭步骤标签 `["aux", deps.auxDispose]`（offset 4,594,386）；② blackbox 诊断旧目录检查 `aux: inspectDataDir(..., "aux")`（offset 26,471,592）。`eureka/aux`=0、`resolveEurekaDataSubdir(... ["aux"])`=0。
- h 的打包 cwd 实际为 `PACKAGED_AUX_CWD_SUBDIR = "auxiliary"`（offset 26,168,850：`const cwd = packaged ? resolveEurekaDataSubdir(e$7, [PACKAGED_AUX_CWD_SUBDIR], getUserDataDir()) : projectRoot`）。其余 `auxiliary` 命中均在黑盒诊断/README 文案。

### 3.2 renderer 标记（asar 内 2,768 个 packed JS/HTML）

| 标记 | 计数 | 位置 |
|---|---:|---|
| `共享核` | 2 | `out/renderer/assets/AgentPage-Bn_teECb.js` |
| `共享桥` | 1 | 同上 |
| `浅隔离，新窗口并行` | 2 | 同上（`浅隔离`=2、`新窗口并行`=2） |
| `eureka-spawn-status` | 1 | 同上 |
| `深隔离` | 0 | —（本次未要求该词命中） |

## 四、独立复跑测试（真实 rc/count）

| 命令（cwd=`cherry-studio-v1.9`，`EUREKA_PROJECT_ROOT=D:\eureka_agent`） | rc | 实测结果 | 日志 |
|---|---:|---|---|
| `vitest run --project main`：`EurekaAuxServices.test.ts`、`EurekaInstanceLauncher.packaged/f21e4/f21e5.test.ts`、`portSpectrum.siIsolation.test.ts`、`packagedBootstrap.test.ts`、`packagedPaths.test.ts` | 0 | **7 files / 121 tests passed**（14+25+25+16+6+18+17；121 = 107 估计 + Aux 14） | `vitest_main_targeted.log` |
| `vitest run --project main src/main/services/blackbox/__tests__` | 0 | **18 files / 145 tests passed** | `vitest_blackbox_all.log` |
| `vitest run --project renderer-browser`：`SelfIterationTrigger.f21e5.test.tsx`、`SpawnInstanceButton.f21e4.test.tsx`、`SpawnInstanceButton.f21r4b.test.tsx` | 0 | **3 files / 30 tests passed**（13+14+3） | `vitest_renderer_browser_targeted.log` |

说明：这三个 renderer 测试在 `vitest.config.ts` 注册于 `renderer-browser`（真实 Chromium），不在 jsdom `renderer` 项目。按 `--project renderer` 误跑时 2 条布局断言因 jsdom 无布局失败（日志 `vitest_renderer_targeted.log` / `vitest_renderer_SelfIterationTrigger_isolated.log`），属**测试项目选错**，不计为产品失败；按注册项目重跑全绿。

## 五、源码复核

### A. HSG/CUI 打包 cwd 保留名修复

- `EurekaAuxServices.ts:86-87`：`PACKAGED_AUX_CWD_SUBDIR='auxiliary'`；`:229-233`：packaged cwd=`<userData>/eureka/auxiliary`；`:261-264`：对 spec.cwd 做 `ensureWritableDir`；HSG/CUI 共用 `spawnOptions(spec)` / 同 cwd（`:252-270,344-...`）；CUI `--data-dir` 仍 `<userData>/eureka/cui`（`:279-284`）。
- 新目录不在 bootstrap 预创建，但第一次 aux `ensure` 的 `spawnOptions` 会 `mkdirSync` 创建；目录在 userData 下可写。
- 17:03 ENOENT 根因：**源码级确认**。旧 g asar 明确为 `resolveEurekaDataSubdir(e$7, ["aux"], getUserDataDir())`；`aux` 为 Windows 保留设备名，作为 `spawn` cwd 非法时 `python.exe` spawn 报 ENOENT；h 改为 `auxiliary`，不再命中保留名，且 dev 路径未改。
- 残余：旧 `<userData>/eureka/aux` 不删不迁移；实机首次 HSG/CUI 守护 spawn 未验。

### B. packaged `self-iteration` 深隔离

- 端口/环境对齐：`EurekaInstanceLauncher.ts:212-222,368-377,797-850` 设定 api=23333+offset、kernel=23336+offset、bridge=8770+offset（独占，`bridgeShared=false`）、hsg=8779+offset；与 `guardian_config.FULL_MODE_PORT_BASE`（kernel=23336/bridge=8770/hsg=8779）及 `packagedBootstrap` 23336 一致。`EUREKA_PROKARYON_PORT=EUREKA_KERNEL_PORT=23336+offset`、`EUREKA_KERNEL_BASE_URL`、`EUREKA_BRIDGE_*`、`EUREKA_BRIDGE_BIND_MODE=strict` 均设。
- 槽位：`selectSelfIterationOffset` 在 packaged preview/spawn 均传 `PACKAGED_SELF_ITERATION_BASES`（kernel=23336/bridge=8770），已消除 4096 漏检；`awaitReadyPackaged` 读 `<parentUserData>/instances/<tag>/eureka/runtime_ports.json` 的 api 并 netstat LISTENING（`1507-1550`），路径与 env `EUREKA_RUNTIME_PORTS_FILE` 同源；tag 解析要求 `self-iteration-<N≥20000>`。
- child env：过滤父 `EUREKA_*`/`XDG_*` 后仅注入 child 专属值；runtimeMap 全部落 child（kernel/bridge/api/hsg、anchors 三键、ledger、XDG 四根、truth DB、F34/CUI/HSG 守护路径、runtime_ports）。uppercase 标准键无父泄漏（单测+独立实读）。
- 隔离洁净度：`ensureSelfIterationEnv` 在映射全预置时 `applied={}` 且不 mkdir（`portSpectrum.ts:562-608`）；packagedBootstrap 显式 `anchorsStateDir` 取自 child env，`packagedPaths.ts:205-241`、`packagedBootstrap.ts:204-220` 将 envMap/mkdir 全部指向 child anchors，不在 projectRoot 建 `.eureka/.anchors/state`（测试 18/17 通过；源码路径成立）。
- provider：child env 删除 `EUREKA_PROVIDER_CONTRACT/KEYS_PATH`；`packagedBootstrap.ts:222-250` 从 bundled runtime modules 复制 contract 到 `<child>/eureka/provider/provider_contract.json` 并设 keys path；bundled source 实测存在。
- single-instance/userData：`packagedBootstrap` 用 `EUREKA_CACHE_DIR=childUserData` 调 `app.setPath('userData')`；`config.ts:11-22` 因显式 `EUREKA_DEV_USER_DATA`/自迭代走 child userData，`resolveDataRoot('user_data')` 返回 child；单例锁不会撞父。
- 生产拉起路径：`spawnInstance` 用 execPath（无 args）、detached/windowsHide/ignore/unref；seed 落 child 根；`countPackagedRunningInstances` 扫 parent `instances`。API server 对 `instanceTag() !== 'dev-default'` 缺省启用，`awaitReady` 以 API LISTENING 判 ready；kernel/bridge 走 providers（lazy prewarm）且环境/端口 child 自洽。**未发现 spawn/ready 级源码阻断。**
- 非阻断问题见 F1（F34 守护缺失）、F2（首屏 madoka 覆盖）、F4（HSG 槽位未检）、F6（大小写 env 过滤加固）。

### C. blackbox `targetDiagnostics.ts` / 导出

- 生产接线：`blackbox/index.ts:444-456` 将 `collectRealTargetDiagnostics` / `collectRealAppErrorDigest` 注入 `runDiagnosticsExport`；`index.ts:465-527` 真身只读 `node:fs`（含尾读 `openSync/readSync/closeSync` 有界）、`probeLocalTcp` 400ms；`:669-721` collector 传 app/instance/runtimeRoot/userData/runtimePorts/bridgeSidecar。
- `export.ts:283-295` 写 `target-diagnostics.json` / `app-error-digest.json` 并追加 README；`collector` 有 2s timeout + 异常/null fail-open 为 absent JSON；`deepSanitizeDiagnosticReport` 统一脱敏（含 key 形态与路径末段）；旧导出文件与 README 结构保留；blackbox 145/145 通过。
- 错误摘要：扫最近 3 个 `app.*.log`（`maxFiles=3`）× 每文件尾 4MB（`:1176-1177`），含 ENOENT 匹配与指纹聚合；测试 fixture 的早期 ENOENT（位于尾窗内）进入 top 指纹；样本/指纹经脱敏。**边界**：超出 3 文件或 4MB 尾窗的早期 ENOENT 不可见；2s timeout 不能抢占同步 fs 扫描（见 F5）。
- 旧 blackbox 文件兼容：`export.test.ts` 旧文件清单断言更新后仍全过；全套 145 通过。
- F3：生产 `buildTargetDiagnostics` 对实际 dist runtime 会报模块缺失/漂移（见下），属真实观测结果而非 collector 崩溃。

## 六、FINDINGS（均为非 spawn/ready 阻断；请裁决/安排）

1. **[中 · B · 新发现] packaged SI 缺失 F34 guard**
   - 证据：`EurekaInstanceLauncher.ts:833` 设 `EUREKA_ISOLATION=full`；`kernel_guardian.py:1698-1710` 在 `full` 下让 `_f34_supervise_enabled('auto')` 返回 False；`u0_kernel_standalone.py:421` / `kernel_guardian.py:3673` 因此不建 F34 supervisor。dev 路径由 `start_dev.py` `_wire_hang_guard` 拉起（`:3102,6351-6368`），但打包 `resources/runtime` 无 `start_dev.py`，cherry 主进程只有停止 F34 guard（`EurekaExitOrchestrator.ts:123,304`）与 F34 main action server（`index.ts:501`），没有拉起代码。
   - 影响：打包 SI 可正常 spawn/kernel/bridge/API，但无 F34 hang guard 覆盖（full 隔离假设的 `start_dev owns guard` 在打包路径不成立）。建议在 packaged full 下由主进程托管拉起 F34 guard，或允许 kernel guardian supervisor 在 packaged full 生效。
2. **[中低 · B · 既知未修] 新 SI profile 首屏可能落 chatbox**
   - `EUREKA_MADOKA_ENABLED=1`（`Launcher.ts:843`）在 `madokaActivity.ts:82-88` 的优先级低于内存 override；fresh profile `store/settings.ts:364 madokaEnabled=false`，`useMadokaMode.ts:148-166` 挂载即 `eurekaSetMadokaEnabled(false)`，`EurekaModeControlService.ts:232-245` 写入 override=false。影响首屏模式/需手动切回 eureka；**不阻断 spawn/API ready**（deferred services 与 prewarm 不依赖 madoka）。建议 SI seed 注入 madokaEnabled=true 或 fresh SI 跳过 false 同步。
3. **[中 · C/入包 · 既有但被新诊断放大] runtime manifest 的 modules 元数据与实际 dist 不一致**
   - 实测：`resources/runtime/manifest.json` `modulesMirror` 记 20 模块 / 784 文件 / 30,356,472 B；`dist/win-unpacked/resources/runtime/modules` 实际 **19 模块 / 773 文件 / 30,354,055 B**。差 11 个全部是 `.gitkeep`（`staged` 784 → dist 773；`模块5p_Subagent治理域` 仅有 `.gitkeep`，整目录被 electron-builder 排除）；无 `.py` 代码缺失。旧 g 同样 19/773，属 g 已有漂移。
   - 影响：清机运行新 `targetDiagnostics` 会稳定得到 `missingModules=[模块5p_Subagent治理域]`、fileCountDiff=-11、modules fileCountDrift，overall=degraded；同时 manifest 的 modules size/fileCount/sha 不再与实际文件树一致。建议生成 manifest 时排除 `.gitkeep`/隐藏占位文件（或打包时保留占位），并重打 manifest。
4. **[低 · B] `selectSelfIterationOffset` 未检查 HSG `8779+offset`**
   - 检查仅覆盖 vite/cdp/api/kernel/bridge（`EurekaInstanceLauncher.ts:387-410`），child env 却把 HSG 设为 8779+offset（`:842`）。若该口被外部/残留占用，会选该槽；HSG 失败仅 WARN 或可能 attach 到外部健康服务。非 spawn 阻断；建议纳入槽位占用集。
5. **[低 · C] app-error-digest 窗口与 timeout 是上界**
   - 只扫最近 3 文件 × 每文件末 4MB（`targetDiagnostics.ts:1176-1177`）；更早/更大日志的 ENOENT 会漏。`export.ts:185,310` 的 2s `runCollectorWithTimeout` 无法抢占同步 fs 扫描（`index.ts:465-527` 全部同步 stat/readdir/read），慢盘下可超 2s；导出侧会 fail-open 写 absent，不阻断导出。属可观测性/性能残余。
6. **[低 · B 加固] env 过滤大小写敏感**
   - `buildPackagedSelfIterationSpawnEnv` 以 `key.startsWith('EUREKA_') / startsWith('XDG_')` 过滤；Windows 环境名大小写不敏感，若父环境存在小写 `eureka_*`/`xdg_*` 键会透传。标准大写 env 现有单测/实测零泄漏；建议 Windows 上改大小写不敏感过滤。另非 `EUREKA_` 的 `PYTHON`/`PYTHONPATH` 属继承面（pre-existing），用户环境显式 `PYTHON` 可越过 bundled python 选择，建议打包态强制 bundled。

## 七、残余与完整发布未闭合项

- **未真实安装/首启**，未启动真实 Electron；未验证安装器 UAC 流程、安装后 `resources` 目录、首次启动初始化白屏/首屏时间。
- **未实机点击**「深隔离自迭代新窗口」「浅隔离新窗口」；未验证打包 SI 的 seed 导入、provider key 写入、kernel/bridge/HSG/CUI 实际守护启动与退出清理。
- **F1/F2 未闭环**：F34 guard 缺失、fresh SI 首屏 madoka 覆盖；需人类决定是否发布前修复或接受。
- **F3 未闭环**：新 `target-diagnostics.json` 在真实目标机首跑会对 manifest 漂移报 degraded；模块 5p 实际仅 `.gitkeep`，无代码丢失。
- **模块 4/5p/13/14 其他目标机项**：本包只验证了 13/14 的 `aux → auxiliary` cwd 源码修复与单测；模块 4/5p 的 manifest/磁盘对账由 C 观测面暴露（5p 见 F3）；13/14 实机 HSG/CUI 守护启动未验。
- **blackbox 新文件真实目标机 E2E 未验**：仅单测 fixture + 源码复核；生产 collector 的 Electron 进程内实际导出、2s 超时与日志轮转行为待目标机确认。
- packaged SI anchors 路径为 `<child>/eureka/anchors`（非 `.anchors` 段）；env 直接消费方按路径工作，但任何依赖 `.anchors` 权限通配的核侧路径仍待实机治理写锚点验证。

## 八、证据文件（本目录）

- `vitest_main_targeted.log`
- `vitest_blackbox_all.log`
- `vitest_renderer_browser_targeted.log`
- `vitest_renderer_targeted.log`、`vitest_renderer_SelfIterationTrigger_isolated.log`（jsdom 项目误跑留存，见 §四说明）
- `asar_markers.json`、`scan_asar_markers.js`（out/main/asar/renderer 标记与 aux 语境、SHA 对比）
- `runtime_modules_check.json`、`source_runtime_diff.json`、`staged_vs_dist_modules.json`（modules 对账）
