# 1.0.0-g 独立复核报告（final_verify）

- 复核身份：1.0.0-g 独立复核叶（general 新会话，非实现/打包者；只读 + 短测试）
- 时间：2026-12-20（UTC+8 22:0x）
- 约束遵守：未改源码/配置/测试/dist/resources/version；未安装；未启 dev；未启动真实打包 app；未读真实密钥；未触真实 `D:\EurekaCache`；只写 `test_reports/release_1_0_0_g/final_verify/**`
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）已在节点显式加载

## 1. 三值结论（本范围）

| 范围 | 结论 | 说明 |
|---|---|---|
| 产物 / 归档 / 日志 / 版本 | **PASS** | setup 元数据、旧 f 归档、dist 统计、pack/preflight 日志、版本全部独立复核一致 |
| 修复入包（out/main + app.asar + renderer + manifest + seed） | **PASS** | 新消息/标识/renderer 文案在 disk 与 asar entry 双面命中；manifest/provider seed/不变资产独立复核一致 |
| 源 / 单测（main 7 文件 + renderer 2 文件 + 附加回归） | **PASS（附环境前置）** | 设 `EUREKA_PROJECT_ROOT=D:\eureka_agent` 后 7 files/115 tests、2 files/17 tests、附加 4 files/48 tests 全过；裸 cwd 运行 4 files/6 tests 因仓库根夹具缺失失败（见 F7，非打包代码缺陷） |
| 代码 / 契约独立审查 | **PASS with FINDINGS** | 打包 regular 分支逻辑、env 隔离、child 路径、计数、awaitReady、IPC 信封审查成立；仅非阻断风险/未实机验证项 |
| 完整发布 | **未闭合** | 未安装 / 未首启 / 未实机多开新窗口 / 未干净机 / 未签名；打包态运行链路属于 UNDECIDABLE（未执行） |

## 2. 实测数据（独立重算）

### 2.1 最终 setup / 归档 / dist

- setup：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-g-x64-setup.exe`
  - size = **806,536,321 B**；mtime = 2026-12-20T21:46:57（UTC+8；UTC 13:46:57）
  - sha256 = `e23e6e57a0d3c1b65352277cf68af36e4ebcf260a4344eb00c2e9d9646c530ad`
  - magic = `MZ`；FileVersion/ProductVersion = `1.0.0-g`；FileDescription = `A powerful AI assistant for producer.`
  - raw manifest：ASCII 命中 `level="requireAdministrator" uiAccess="false"`（UTF-16 未命中，与打包报告口径一致）
- 旧 f 归档：`test_reports\release_1_0_0_g\dist_1.0.0-f_archive` 内 setup sha256 = `7295fb53ceb70d0b79e4ed05fbe529f41b428b11ee0008aa333f5e32cf011f46`（未被覆盖）
- dist 顶层仅：`Eureka-Agent-1.0.0-g-x64-setup.exe` / `builder-debug.yml` / `win-unpacked`；无 `.7z`、无旧 f、无 uninstaller 残留
- dist 统计：files = **2311**，bytes = **3,227,242,143**；`win-unpacked` files = **2309**，bytes = **2,420,687,809**
- `package.json` version = `1.0.0-g`
- pack attempt1：meta rc=0、timed_out=false、elapsed=**366.46s**；log lines=3392（meta 报 3400，按换行/结尾计）、bytes=290,524；`warning 6000`=0、`warning 6001`=0、`Error:`=0、`Error`=0、`Exit code: 1`=0
- preflight：rc=0，末尾汇总 `PASS=332 WARN=0 FAIL=0`

### 2.2 修复入包

- `out/main/index.js`：27,300,768 B；sha256 `4843e1aee22837138927393269829e0bff9efe8fb8e714a52cbdb840f13d6a46`；mtime 2026-12-20T21:41:00（晚于源文件 21:26:47 / 21:29:02）
- `resources/app.asar`：224,161,552 B；sha256 `4a0acbbaadd67074d6a18c27e478b3e2e92d2b1b688994db1920baccecee2213`；entries = **6365**；asar 内 `package.json` version `1.0.0-g`；asar 内 `out/main/index.js` 与磁盘逐字节相等
- main 命中（disk 与 asar 双面）：`EUREKA_SPAWN_UNSUPPORTED_PACKAGED`、`打包态仅支持多开浅隔离`、`instance_launch.log`、`eureka_config_seed.json`、`EUREKA_SPECTRUM_OFFSET`、`EUREKA_CACHE_DIR`、`EUREKA_API_PORT`、`instances`、`buildPackagedRegularSpawnEnv`、`packagedInstanceUserDataDir` 全部 true
- asar 内 built 代码独立读：`assertSupportedInPackaged(action, mode="self-iteration")` 中 `if (mode === "regular") return;` 已入包；`applyPackagedBootstrap({` 在 bundle 偏移 20479，`requestSingleInstanceLock()` 在 26615289（bootstrap 先于单例锁）
- renderer：`out/renderer/assets/AgentPage-Bn_teECb.js`（asar 内同路径，255,314 B）命中 `共享核`、`共享桥`、`浅隔离，新窗口并行`、`eureka-spawn-status`、`拉起多开实例（浅隔离，新窗口并行）`、`spawn-preview`
- `resources/runtime/manifest.json`：12,445 B；sha256 `feec06898fb9a0b67237976b6e08339477759d243a8e87f6fa6e89036e9cd0ac`；解包与 staged manifest 相等；`bridge_guardian` 版本 `1.0.0-g`，声明 sha `8BEC36E0…A399`，实际文件 sha `8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399` / 61,635 B，匹配；`templates/modules/public` 版本均为 `1.0.0-g`
- `python313._pth` = `python313.zip / . / Lib\site-packages / ..\modules`（含 `..\modules`，无盘符绝对路径）
- provider seed（`provider_contract.json`）：win-unpacked 内唯一 1 份，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，`deepseek-flash` context = **1000000**
- 不变资产：TUI sha `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`；`runtime/git/tmp/KEEP.txt` 存在且 tmp 为目录；openapi 源文件 sha `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`；session 三文件（execution.py / model_runner.py / provider_runner_pool.py）win 与源 sha 一致
- win-unpacked 内 `.pyc/.pyo` = 0，`test_context_*` = 0

### 2.3 独立复跑测试

| 集合 | 命令要点 | 实际结果 |
|---|---|---|
| main 目标 7 文件 | `vitest.cmd run <7 files> --project main`，cwd cherry-studio-v1.9，`EUREKA_PROJECT_ROOT=D:\eureka_agent` | rc=0，**7 files / 115 tests passed**（`final_verify/main_vitest_with_envroot.log`） |
| main 目标 7 文件（裸 cwd，不设 env） | 同上但不设 `EUREKA_PROJECT_ROOT` | rc=1，**4 files / 6 tests failed，109 passed**（`final_verify/main_vitest.log`）：f21e4(1)、f21e5(2)、r8(1)、siSpawn(2)，均为 `start_dev.py` / `test_reports/lib/runtime_ports.py` 在 `cherry-studio-v1.9` 下 ENOENT |
| renderer 目标 2 文件 | `vitest.cmd run <2 files> --project renderer-browser` | rc=0，**2 files / 17 tests passed**（`final_verify/renderer_vitest.log`） |
| 附加回归 | packaged + packagedBootstrap + packagedPaths + EurekaAgentService.prokaryonProviderId，--project main，带 env root | rc=0，**4 files / 48 tests passed**（`final_verify/extra_regression_vitest.log`） |

注：此前的 `packaged_multiopen/main_vitest.log` 输出路径含 `D:\eureka_agent\modules\...`，证明其运行时 projectRoot 解析为仓库父根；本次裸测失败纯属仓库夹具位于父根（见 F7）。

## 3. 代码 / 契约独立审查（实读）

实读文件：`src/main/services/EurekaInstanceLauncher.ts`（1–1522）、`SpawnInstanceButton.tsx`、`packagedBootstrap.ts`、`packagedPaths.ts`、`portSpectrum.ts`（runtime_ports/bridge sidecar/getProjectRoot）、`apiServer/config.ts`、`apiServer/server.ts`、`index.ts`（启动序 / 单例锁 / runtime_ports 写入口）、`madokaActivity.ts`。

### 3.1 打包 regular 分支

- `assertSupportedInPackaged`（1047–1054）：打包态 `mode === 'regular'` 直接 return，仅 self-iteration 抛 `EUREKA_SPAWN_UNSUPPORTED_PACKAGED`；`rejectPackagedUnsupported`（1056–1061）用于旧 tag/自迭代 awaitReady；preview/spawn/awaitReady 打包 regular 均不再被拦截；self-iteration 三处（previewSpawn、spawnInstance、awaitReadyPackaged/awaitReady 入口）均抛同 code/新文案。
- dev 路径：`packaged ? … : selfIteration ? … : …` 与 `assertSupportedInPackaged` 非打包直接 return；dev regular env/args/logFile/awaitReady 逐字未改。
- child 路径：`packagedInstanceUserDataDir=<parentUserData>/instances/<tag>`；`packagedSeedPath=<child>/eureka_config_seed.json`；`packagedRuntimePortsPath=<child>/eureka/runtime_ports.json`；`packagedLogFilePath=<child>/instance_launch.log`。
- `buildPackagedRegularSpawnEnv`（682–746）：先剔除全部 `EUREKA_*` / `XDG_*`，仅按 `PACKAGED_SHARED_ENV_KEYS` 恢复 kernel/bridge/provider/anchors 共享键；设置 `EUREKA_CACHE_DIR=childUserData`、`EUREKA_PROJECT_ROOT`、`EUREKA_SPECTRUM_OFFSET`、`EUREKA_INSTANCE_TAG`、`EUREKA_API_PORT=base.api+offset`、`EUREKA_IS_PACKAGED=1`、bridge host/port/base URL；kernel/bridge 口优先父 env，其次注入 sharedKernelPort/bridgePort，其次运行时解析/base 兜底。
- 父实例态不泄漏：`EUREKA_USER_DATA_DIR` / `EUREKA_RUNTIME_PORTS_FILE` / `EUREKA_RUNTIME_EVENT_DIR` / `EUREKA_TRUTH_DB` / `EUREKA_AGENTS_DB` / `EUREKA_LEDGER_PATH` / `EUREKA_F34_AGENTS_DB` / `EUREKA_DEV_USER_DATA` / `XDG_*` 均被剔除且不在共享白名单；测试断言 228–320、376–475 明确覆盖。
- child 路径自洽（静态）：`packagedBootstrap` 读 `EUREKA_CACHE_DIR` → `app.setPath('userData', cacheDir)` → 写 `EUREKA_USER_DATA_DIR=child`；再以 `<userData>/eureka` 重建 `EUREKA_RUNTIME_PORTS_FILE` / `TRUTH_DB` / `LEDGER_PATH` / `RUNTIME_EVENT_DIR` 等，`<userData>/Data/agents.db`（对应 `EUREKA_AGENTS_DB`）；`EUREKA_PROVIDER_CONTRACT/KEYS_PATH` 已在共享 env 中，故不覆盖。
- 单例锁：built bundle 中 `packagedBootstrap` 副作用位于 `requestSingleInstanceLock()` 之前（偏移 20,479 vs 26,615,289）；child 锁目录为 child userData，理论不撞父锁。
- 零 test_reports（打包分支）：打包 preview/spawn/count/awaitReady 均走 `packaged*` 路径，不调 `runtimePortsFileFor` / `runtimePortsList` / `stateFileFor` / `logFileFor`；测试用注入替身断言 `runtimePortsList` / `stateFileRead` 未被调用。
- countRunningInstances：打包走 `countPackagedRunningInstances`（994–1021），扫 `<parentUserData>/instances` 下各 tag 的 child `runtime_ports.json` api 口 × netstat，返回 seen.size+1；不调用 runtimePortsList。dev 分支不变。
- awaitReady：打包仅接受 `dev-<offset>`（offset>0）；`awaitReadyPackaged` 轮询 child runtime_ports `ports.api` + netstat LISTENING；子进程 exit/error 快失败；timeout/ready/failed 均清 inFlight（同 tag）。自迭代/非法 tag 抛 `EUREKA_SPAWN_UNSUPPORTED_PACKAGED`。
- API server：`apiServer/config.ts` `defaultEnabled() = instanceTag() !== 'dev-default'`，child tag `dev-100` 首启缺省 enabled；`DEFAULT_API_PORT = resolvePort('api')` 取 `EUREKA_API_PORT`；首启未配置 store 会播种 enabled=true + 谱端口；`server.ts` 监听后 `writeRuntimePorts({ports:{api}})`（合并写）；`resolveRuntimePortsPath` 优先 `EUREKA_RUNTIME_PORTS_FILE`，打包兜底 `<EUREKA_USER_DATA_DIR>/eureka/runtime_ports.json`（与 `packagedRuntimePortsPath` 同源）。
- spawn：`process.execPath`、args `[]`、cwd projectRoot、`windowsHide:true / detached:true / stdio:'ignore'`、`child.unref()`；seed 在 spawn 前写入 child userData；同步异常/无 pid 抛 `EUREKA_SPAWN_SPAWN_FAILED`；打包日志 append fail-open；in-flight 守卫 `EUREKA_SPAWN_IN_PROGRESS` 保留。
- IPC 信封：`envelopeError` 对 `EurekaSpawnError` 返回 `{success:false,error,code}`；preview/spawn/awaitReady/readSeed 均经 try/catch 包络；preload 五通道顺序对应。

### 3.2 渲染层

- `SpawnInstanceButton.tsx`：packaged 预览文案含 `浅隔离，新窗口并行` / `共享核` / `共享桥` / 日志；按钮标题 `拉起多开实例（浅隔离，新窗口并行）`；spawn 失败 toast 显式；awaitReady 经 `trackSpawnReady`（eureka-spawn-status）三段式；dev 非 PROD 门控保持。

## 4. FINDINGS（非阻断 / 风险 / 未验证）

1. **F1（验证缺口，重要）**：未真实启动打包 app。以下实机链路仅静态/单测证明，尚无运行取证：child `packagedBootstrap` 的 `EUREKA_CACHE_DIR → setPath(userData)` 生效、Electron 单例锁按 child userData 分置、child 窗口实际创建、seed 跨进程导入即删、共享桥/核 attach（含 sidecar/lease 端口）、API server 写 child `runtime_ports.json`、netstat 就绪判定、多开新窗口并行。当前结论应视为“静态入包 + 单测闭合”，不是实机闭合。
2. **F2（env 净化范围，低-中）**：`buildPackagedRegularSpawnEnv` 只剔除 `EUREKA_*` / `XDG_*`，其余父 env 原样继承（含 `ELECTRON_RUN_AS_NODE`、`NODE_OPTIONS`、`NODE_ENV`、`ELECTRON_RENDERER_URL`、代理变量等）。常规双击启动不受影响；若父进程由 Electron/Node 工具链带 `ELECTRON_RUN_AS_NODE=1` 或以特殊 `NODE_OPTIONS` 启动，child 会以 node 模式运行/被注入参数并快速退出（awaitReady 会快失败但无法启动新窗口）。建议后续显式剔除。
3. **F3（大小写，低）**：前缀过滤为大小写敏感 `startsWith('EUREKA_')` / `startsWith('XDG_')`；Windows env 键理论上可能存在混合大小写键而逃过过滤（常见均为大写，风险低）。
4. **F4（展示与实际端口，低）**：`previewSpawn`/`computeRegularPorts` 的 `ports.bridge` 固定 `BRIDGE_BASE`（8770）并在 UI 显示；而 child env 优先采用父 `EUREKA_BRIDGE_PORT` 或 `resolveBridgeActualPort()`（实际口）。桥口漂移时预览显示 base、env 用实际口，存在文案与实际不一致风险。
5. **F5（就绪判据新鲜度，低）**：`awaitReadyPackaged` 只凭 child 目录 `runtime_ports.json` 的 api 数字 + netstat LISTENING；不校验 pid/tag/文件新鲜度。若持久化 `instances/dev-N` 目录残留旧 runtime_ports，且该 api 口被其他进程占用，可能误报 ready（概率低）。
6. **F6（in-flight 残留窗口，低）**：child `exit`/`error` 事件只设置 `entry.exited`，不清 `inFlightSpawn`；需渲染层调用 `awaitReady`（正常流程）或等 210s TTL。若 spawn IPC 返回后渲染层未调用 awaitReady 且 child 已退出，期间再次 spawn 会暂时得到 `EUREKA_SPAWN_IN_PROGRESS`（dev/packaged 同源既有行为）。
7. **F7（测试环境前置，非产品缺陷）**：cwd `cherry-studio-v1.9` 裸跑 main 目标集合时，`getProjectRoot()` 在测试 fs mock 下回落 process.cwd()，而 `start_dev.py` 与 `test_reports/lib/runtime_ports.py` 位于父根 `D:\eureka_agent`，导致 4 files/6 tests ENOENT；设置 `EUREKA_PROJECT_ROOT=D:\eureka_agent` 后 7 files/115 tests 全过。此前打包侧日志路径亦证明使用了父根 projectRoot。
8. **F8（madoka 门控，条件触发）**：`spawnInstance` 要求 `readMadokaEnabled()`；默认 true（无显式 env/override 时），但若父环境显式 `EUREKA_MADOKA_ENABLED=0/false/off` 或内存 override=false，打包 spawn 会先抛 `EUREKA_SPAWN_MADOKA_INACTIVE`（不是 `UNSUPPORTED_PACKAGED`）。`previewSpawn` 不检查 madoka，可能出现预览可点但 spawn 被拒的提示差。
9. **F9（Electron 路径行为，未验证）**：`setPath('userData')` 对 `sessionData`/Chromium profile/缓存实际落点的联动未实机核对；浅隔离设计依赖此行为（在父 userData 下建 child userData）。
10. **F10（发布面）**：未运行安装器、未验证干净机、未验证签名/首次启动；setup 未做 Authenticode 验签（仅 raw manifest/VersionInfo 核验）。

## 5. 残余 / 未闭合项

- 未安装 setup，未首启打包 app，未实机点击「拉起多开实例（浅隔离，新窗口并行）」，未验证新窗口、共享核/桥、seed 导入、API 端口与 `instance_launch.log` 运行落盘。
- 未做多实例并发/去重实机压测（连续点击、child 早退、端口漂移、父退出后兄弟实例存活）。
- 未做干净机与签名/杀软/权限（requireAdministrator）验证。
- 未验证 `test_reports` 之外的临时/日志目录在打包运行中是否全部落到 child userData（仅按代码路径核对）。

## 6. 证据文件（均在 `test_reports/release_1_0_0_g/final_verify/`）

- `main_vitest.log`（裸 cwd 复跑，4 files/6 tests failed，UTF-16LE）
- `main_vitest_with_envroot.log`（带 `EUREKA_PROJECT_ROOT=D:\eureka_agent`，7 files/115 passed）
- `renderer_vitest.log`（2 files/17 passed）
- `extra_regression_vitest.log`（4 files/48 passed：packaged / packagedBootstrap / packagedPaths / prokaryonProviderId）
- `asar_out_main_index.js`（从 app.asar 提取的 `out/main/index.js`，用于独立扫描/对比）
- 复核输入只读引用：`build/pack_attempt1.log`、`build/pack_attempt1_meta.json`、`build/preflight_before.txt`、`build/postpack_evidence.json`、`vendor 源`（仅核对，不依赖其结论）
