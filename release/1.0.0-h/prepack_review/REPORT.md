# 1.0.0-h 打包前源码修复独立复核报告（叶 R）

- 日期：2026-12-20
- 复核角色：叶 R · 独立只读复核（不改源码/测试/配置；只写本目录报告与日志）
- 工作区：`D:\eureka_agent\cherry-studio-v1.9`（测试时 `EUREKA_PROJECT_ROOT=D:\eureka_agent`）
- 边界：未打包、未安装、未启动真实 Electron、未读真实密钥；仅源码实读 + 定向 vitest + 只读静态/内存探针

## 1. 三值结论

| 维度 | 判定 | 说明 |
|---|---|---|
| 实现 | **可进入打包** | 未发现阻断缺陷；17:03 `spawn python.exe ENOENT` 的 HSG/CUI 共享 cwd 根因已从 `aux` 改为 `auxiliary`；打包 SI env/端口/child 数据面/own kernel-bridge-API 路径基本自洽 |
| 契约 | **可进入打包** | 未改 `public/`、blackbox 契约与旧导出文件结构；但存在 2 项隔离洁净度/模式契约偏离（非阻断，见 §5） |
| 测试 | **可进入打包** | 必跑 vitest 全绿（真实 rc/count 见 §2）；`typecheck:node` 仍为存量 rc=2，本次改动文件零新增错误 |

**总判定：可进入打包（0 阻断项；非阻断风险 5 项，建议知悉/按需在打包前顺手修）。**

> 若项目的硬验收明确要求「SI 子实例对用户工程根零目录写入」或「SI 窗口必须自动进入 eureka 模式」，则 §5.1 / §5.2 两项应升级为阻断项；按本次给定口径（解除实机 HSG/CUI ENOENT、深隔离可拉起、blackbox 可观测）未发现硬阻断。

## 2. 独立复跑记录（真实命令 / rc / count）

日志均在 `test_reports/release_1_0_0_h/prepack_review/`：

| 命令（cwd=`cherry-studio-v1.9`，`EUREKA_PROJECT_ROOT=D:\eureka_agent`） | rc | 结果 | 日志 |
|---|---|---|---|
| `npx vitest run --project main src/main/services/__tests__/EurekaAuxServices.test.ts` | 0 | 1 file / 14 tests passed | `vitest_aux.log` |
| `npx vitest run --project main src/main/services/__tests__/EurekaInstanceLauncher.packaged.test.ts src/main/services/__tests__/EurekaInstanceLauncher.f21e4.test.ts src/main/services/__tests__/EurekaInstanceLauncher.f21e5.test.ts` | 0 | 3 files / 66 tests passed | `vitest_launcher.log` |
| `npx vitest run --project main src/main/services/blackbox/__tests__/targetDiagnostics.test.ts .../export.test.ts .../export.e57.test.ts .../export.r9.test.ts .../export.e31.test.ts` | 0 | 5 files / 46 tests passed | `vitest_blackbox_required.log` |
| `npx vitest run --project main src/main/services/blackbox/__tests__` | 0 | 18 files / 145 tests passed | `vitest_blackbox_all.log` |
| 追加回归：`EurekaInstanceLauncher.siSpawn.test.ts` + `.prebuilt.test.ts` + `.r8.test.ts` | 0 | 3 files / 42 tests passed | `vitest_launcher_extra.log` |
| 追加回归：`runtime/__tests__/packagedBootstrap.test.ts` + `packagedPaths.test.ts` | 0 | 2 files / 31 tests passed | `vitest_runtime_extra.log` |
| `npx tsgo --noEmit -p tsconfig.node.json --composite false` | 2 | 存量无关错误（sessions.ts / BridgeProcessManager tests / SessionService / idePanelIpc / `blackbox/__tests__/export.test.ts:137` schemaVersion 字面量），本次改动文件无报错 | `typecheck_node.log` |

另：`package.json` 当前 `version = 1.0.0-h`（符合预期）；`resources/runtime/manifest.json` 的 4 处组件版本仍为 `1.0.0-g`（44/155/166/177 行，记录性观察，未改）。

## 3. 复核对象 1：打包态 HSG/CUI cwd 保留名修复

- 修复实读：`EurekaAuxServices.ts:86-87` 新增 `PACKAGED_AUX_CWD_SUBDIR='auxiliary'`；`229-233` 打包 cwd = `<userData>/eureka/auxiliary`；`261-264` 对 `spec.cwd` 做 `ensureWritableDir`；`344-361/372-404` HSG/CUI 共用该 cwd。CUI `--data-dir` 仍为 `<userData>/eureka/cui`（`279-284`），非保留名。
- 独立静态扫描：`src/main` 中 `resolveEurekaDataSubdir` 调用点为 `auxiliary` / `bridge` / `model/logs` / `model/llama/<backend>`；未再发现 `aux` 作为打包 cwd/目录段。`EurekaAuxServices.test.ts` 已覆盖保留名检查器、新旧路径反例、`mkdirSync` 作用于新目录、CUI `--data-dir` 为安全 `cui`（14 tests passed）。
- 判定：**能解除 17:03 HSG/CUI `spawn python.exe ENOENT`（源码级根因与单测/静态扫描成立）**。CUI data-dir 本身安全；新 cwd 建目录逻辑正确；旧 `aux` 未删未迁移属既定残余。仍待实机打包环境复验（本轮按边界未启真实 Electron）。

## 4. 复核对象 2：打包态深隔离 self-iteration

### 4.1 端口谱与 env（实读）
- 已知疑点（`selectSelfIterationOffset` 用 dev 核口 4096 漏检）**已修**：`PACKAGED_SELF_ITERATION_BASES`（`EurekaInstanceLauncher.ts:218-222`）将 kernel 改为 23336 / bridge 8770；`previewSpawn`（`:1221`）与 `spawnInstance`（`:1290`）均传入该 bases；`computePackagedSelfIterationPorts`（`:368-377`）与实际 env 一致
  - api=23333+offset、kernel=23336+offset、bridge=8770+offset（`bridgeShared=false`）、hsg=8779+offset。
- `buildPackagedSelfIterationSpawnEnv`（`:797-850`）实测断言与独立代码复核：
  - 父 env 全量剔除 `EUREKA_*` / `XDG_*`，非 EUREKA 透传；
  - `EUREKA_CACHE_DIR/USER_DATA_DIR/DEV_USER_DATA` = `<parentUserData>/instances/self-iteration-<offset>`；
  - `EUREKA_PROJECT_ROOT` = 用户工程根（workspace）；XDG 四根、`EUREKA_KERNEL_CONFIG_PATH`、anchors 三键、ledger、runtime_ports、bridge guard/sidecar、kernel guard/lease/truth、F34、CUI/HSG 路径均指向 child 数据面；
  - kernel/prokaryon/bridge/api/hsg 端口与 `SELF_ITERATION=1`、`ISOLATION=full`、`KERNEL_BACKEND=prokaryon`、`BRIDGE_BIND_MODE=strict` 均设置；provider contract/keys 未继承（删除后由 child bootstrap 处理）。
- 偏移选槽缺口（非阻断，见 §5.3）：`selectSelfIterationOffset`（`:387-410`）检查 vite/cdp/api/kernel/bridge，**未检查 hsg 8779+offset**。

### 4.2 provider / config / bootstrap 时序
- `packagedBootstrap.ts:202-245`：child 用 `EUREKA_CACHE_DIR` 设 userData=childUserData，再建 child `dataBase`；因 launcher 未预置 `EUREKA_PROVIDER_CONTRACT/KEYS_PATH`，bootstrap 会把 bundled `runtime/modules/模块i_EurekaProkaryon/contracts/provider_contract.json`（已在 `resources/runtime` 实测存在）复制到 child `eureka/provider/provider_contract.json` 并设置 env；`provider_keys.json` 指向 child 路径。**不会因 preset env 漏 copy。**
- `config.ts:11-22`：child 因 `EUREKA_DEV_USER_DATA=childUserData` 走显式分支，`resolveDataRoot('user_data') = EUREKA_DEV_USER_DATA`；userData 保持 child，不会回退 `<userData>Dev`。
- `ensureSelfIterationEnv` 的“仅缺省填”不会覆盖 preset env（独立探针 `appliedKeys=[]`）；但存在无条件 mkdir 副作用，见 §5.1。

### 4.3 child 能否真正起 own kernel / bridge / API
- Kernel：`KernelRuntimeProvider.ts:341-386, 459-494, 631-650` 显式 base 不健康时经 `u0_kernel_standalone --backend prokaryon --port <kernel>` 冷启；child guard env 保留 child `EUREKA_USER_DATA_DIR` 与 kernel lease/guard/paths（`u0_kernel_standalone.py:60-77`、`kernel_guardian.py:180-237, 3545-3565`），guard 路径/租约/日志/truth 全 child；bundled python/modules 存在（实测 `resources/runtime` 路径为 True）。
- Bridge：`BridgeProcessManager.ts:119-168, 276-367` 在 child 解析到 bundled python/modules、cwd `<childUserData>/eureka/bridge`、sidecar child；`EUREKA_BRIDGE_BIND_MODE=strict` + `EUREKA_BRIDGE_PORT=8770+offset` 传入 `u0_http_bridge`（`u0_http_bridge.py:13957-14016, 14263-14268`），不会 attach 父共享桥（health 探测 base 为 28770）。
- API：`apiServer/config.ts:17-30, 144-179` 以 `instanceTag() !== 'dev-default'` 缺省启用/播种，child tag=self-iteration-N 成立；API onListening 以 `EUREKA_RUNTIME_PORTS_FILE` child 路径写 runtime_ports（`server.ts:108-115`；`portSpectrum.ts:609-622`）。
- awaitReady：`EurekaInstanceLauncher.ts:1426-1439, 1507-1550` 接受 `self-iteration-<N≥20000>`，轮询 child `<parentUserData>/instances/<tag>/eureka/runtime_ports.json` 的 api + netstat；不读 `test_reports`。单测与独立复跑成立。
- dev 路径：`buildSelfIterationSpawnEnv` / `buildRegularSpawnEnv` 未改；`siSpawn`/`prebuilt`/`r8`/`f21e4`/`f21e5` 全通过。

## 5. 非阻断风险 / 偏离（建议知悉；第 1、2 项最值得关注）

1. **SI child 仍会在用户工程根创建 2 个空目录（隔离洁净度偏离）**
   - `portSpectrum.ts:562-605`：`ensureSelfIterationEnv()` 即使所有映射键已被 launcher 预置（`appliedKeys=[]`），仍执行 `fs.mkdirSync(selfIterationDataBase())`；child 的 `EUREKA_PROJECT_ROOT`=用户工程根、`EUREKA_INSTANCE_TAG=self-iteration-N`，故创建 `<projectRoot>/.eureka-self-iteration/self-iteration-N`。独立探针已实证（`side_effect_probe.log`：`before=false, sideEffect=true, appliedKeys=[]`）。
   - `packagedBootstrap.ts:202-214` + `packagedPaths.ts:221-226, 322-334`：`collectRuntimeDataDirs(dataBase, ..., {projectRoot, userDataDir: childUserData})` 默认把 anchors 算作 `<projectRoot>/.eureka/.anchors/state`，`safeMkdir` 会创建它，尽管 child env 已把 anchors 三键覆写为 `<childDataBase>/anchors`。独立探针 `projectRootDirs=[.../.eureka/.anchors/state]`。
   - 影响：不污染父实例数据（内容写入仍全 child），但违反「避免写用户工程根」的洁净度要求，且可能让用户工程多出隐藏目录。最小修法：`ensureSelfIterationEnv` 仅在 `Object.keys(applied).length>0` 时 mkdir（或 mkdir 实际 applied 路径）；`collectRuntimeDataDirs`/bootstrap 按实际 env 覆盖（或传入 child anchors 路径 / SI 时跳项目根 anchors）生成目录。

2. **`EUREKA_MADOKA_ENABLED=1` 不能保证 SI 新 profile 自动进入 eureka 模式**
   - launcher 设 `EUREKA_MADOKA_ENABLED=1`（`EurekaInstanceLauncher.ts:843`），主进程 `readMadokaEnabled` 优先级中 env 仅第二（`madokaActivity.ts:82-88`）；renderer 启动挂载 `useMadokaMode.ts:149-167` 对新建 child（`settings.madokaEnabled` 默认 false，`store/settings.ts:364`）调用 `syncMadokaEnabled(false)` → `applyMadokaEnabledThroughBridge(false)` → `setMadokaEnabledOverride(false)`（`EurekaModeControlService.ts:232-241`）直接覆盖 env；桥就绪后 pending 还会写 child madoka state=false。且 `EUREKA_TARGET` 被剔除，`WindowService.ts:117` 传 `--eureka-target=`。
   - 影响：子实例进程/kernel/bridge/API 仍可起并 ready，但首屏 UI 落 chatbox（需用户手动点 Eureka 开关）；任何依赖 `isMadokaEnabled()` 的 child 侧门控（如 child 内再 spawn、配置投影、aux 查询）在手动切换前按 chatbox 处理。最小修法：SI fresh profile 初始化 `madokaEnabled=true` 或渲染层 SI 不执行 false 同步；或把 target/env 语义与主进程覆盖优先级对齐。

3. **`selectSelfIterationOffset` 未把 HSG 端口纳入冲突检测**
   - `EurekaInstanceLauncher.ts:198, 387-410` 只查 vite/cdp/api/kernel/bridge；但 child env 设 `EUREKA_HSG_PORT=8779+offset`（`:842`），`EurekaAuxServices.ts:59-66, 336-356` 实际使用该口。若 `8779+offset` 被外部进程/残留守护占用，仍会选该槽，导致 HSG attach 到不健康/外部服务或不可用。最小修法：bases 增 `hsg: PACKAGED_HSG_BASE` 并把 `hsg` 纳入 `used.has(base+n)`（至少对 SI 谱）。

4. **blackbox 诊断的采集窗口是上界，不是全量保证**
   - `targetDiagnostics.ts:1176-1187` 只扫最近 3 个 `app.*.log`，每文件尾窗 4MB；`loggerTransportSpecs.ts:34-46` 单文件可到 10MB、保留 20 份。17:03 ENOENT 只有在最近 3 文件 × 4MB 尾窗内才可见；噪声极大/多次轮转仍可能漏。另 `index.ts:538-627` 的 2s `runCollectorWithTimeout` 包不住同步 `fs` 扫描（大慢盘最坏值可超过 2s）。属可观测性上界/性能残余，不阻断导出（导出侧已 fail-open 写 absent）。

5. **其它记录项**
   - `getInstanceInfo()`：SI child 正确返回 `self-iteration-N` / mode / offset 及 env kernel=43336+offset；打包基线父实例 offset=0 时 kernel 仍走 `resolvePort('kernel')`（无 `EUREKA_KERNEL_PORT` 时为 4096，属既有行为，本轮未改）。
   - `resources/runtime/manifest.json` 组件版本仍 `1.0.0-g`，而 `package.json` 已 `1.0.0-h`；若打包不重生成 manifest 会留下版本串不一致（记录，未改）。
   - 目标机反馈的可选项（模块4不可判定、manifest 模块5p 缺失、模块13/14现状、heartbeat escalation 挂起）：本轮新增 blackbox 诊断能在导出包中显式暴露模块缺失/漂移、HSG/CUI/aux/auxiliary 目录、端口与多日志错误摘要；不自动修复目标机磁盘缺模块或 escalation 挂起。实机模块5p 缺失可由新 `modules.missingModules`/`fileCountDiff` 直接观测（本地 `resources/runtime` 实测 manifest 与磁盘 20 模块/784 文件完全一致；仅目标机实况缺失才报缺失）。

## 6. 复核对象 3：blackbox 导出增强（结论摘要）

- 实读 `targetDiagnostics.ts`、`export.ts`、`index.ts` 与 `targetDiagnostics.test.ts`：
  - `target-diagnostics.json`：manifest 模块缺失/额外/文件数漂移、HSG/CUI/aux/auxiliary 数据目录、端口 expected/actual/listening、runtime_ports/sidecar 可读状态、数据目录警告；缺源显式 absent+reason，不抛。
  - `app-error-digest.json`：最近 3 个 `app.*.log` 尾窗提取错误行、去噪、指纹（规范化时间戳/session id/路径末段）、top≤30、first/last 时间；样本与报告均过 `sanitizeSummary` + 密钥形态脱敏。
  - `export.ts:283-295, 332-375` 固定落盘新 2 文件；异常/超时/未注入落显式 absent JSON，不阻断其余导出；README 追加两段且旧测试全保留（全 blackbox 145 tests 通过）。
  - 生产接线 `index.ts:429-466, 538-721`：真实只读 node:fs/net 探针、runtime_ports/sidecar/instanceInfo/env、logs 多文件尾窗；无写用户数据/杀进程；`packages/blackbox` 契约未改（本地 `resources/runtime` manifest 实际格式 `modulesMirror.modules[]` 与解析器匹配；Node 独立对账 20 模块/784 文件完全一致，见 `manifest_disk_check.log`）。
- 未发现阻断缺陷；风险见 §5.4 与 §5.5（类型检查存量错误非本次新增）。

## 7. 证据/日志清单

- `vitest_aux.log`（14）
- `vitest_launcher.log`（66）
- `vitest_launcher_extra.log`（42）
- `vitest_blackbox_required.log`（46）
- `vitest_blackbox_all.log`（145）
- `vitest_runtime_extra.log`（31）
- `typecheck_node.log`（rc=2 存量）
- `manifest_disk_check.log`（bundled manifest ↔ 磁盘对账 20/784 一致）
- `side_effect_probe.log`（ensureSelfIterationEnv 建目录 + collectRuntimeDataDirs 生成项目根 anchors 目录）
