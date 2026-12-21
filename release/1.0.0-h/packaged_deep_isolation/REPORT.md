# 打包态深隔离自迭代实例拉起 — 实现报告

日期：2026-12-20
变更档：`.trae/documents/20261220_模块0_打包态深隔离自迭代多开支持.md`

## 实现

文件：`cherry-studio-v1.9/src/main/services/EurekaInstanceLauncher.ts`

- `assertSupportedInPackaged`：打包态允许 `regular` 与 `self-iteration`，仅拦类型联合外非法 mode；文案不再称「仅支持多开浅隔离」。
- `computePackagedSelfIterationPorts(offset)`（导出纯函数）：
  - `api = 23333 + offset`
  - `kernel = 23336 + offset`（打包 prokaryon 默认核口）
  - `bridge = 8770 + offset`（`bridgeShared=false`）
  - `vite/cdp` 按 SI 谱偏移仅作展示
- `buildPackagedSelfIterationSpawnEnv({ offset, tag, projectRoot, parentUserData, parentEnv })`（导出纯函数）：
  - 以父 env 为底，删除全部 `EUREKA_*` 与 `XDG_*`，保留非 EUREKA 环境（如 `TEST_KEEP_ME`）。
  - 通过 `buildPackagedRuntimeEnvMap(path.join(childUserData,'eureka'), path, { projectRoot, userDataDir: childUserData })` 生成 child 专属数据路径（kernel lease/guard/truth、bridge sidecar/guard/logs、f34、ledger、runtime_ports、cui、hsg 等）。
  - 显式 env：`EUREKA_CACHE_DIR` / `EUREKA_USER_DATA_DIR` / `EUREKA_DEV_USER_DATA` = childUserData；`EUREKA_PROJECT_ROOT=projectRoot`；`EUREKA_SPECTRUM_OFFSET=offset`；`EUREKA_INSTANCE_TAG=tag`；`EUREKA_API_PORT=23333+offset`；`EUREKA_IS_PACKAGED=1`；`EUREKA_SELF_ITERATION=1`；`EUREKA_ISOLATION=full`；`EUREKA_KERNEL_BACKEND=prokaryon`；`EUREKA_PROKARYON_PORT=EUREKA_KERNEL_PORT=23336+offset`；`EUREKA_KERNEL_BASE_URL=http://127.0.0.1:<kernel>`；`EUREKA_BRIDGE_HOST=127.0.0.1`；`EUREKA_BRIDGE_PORT=8770+offset`；`EUREKA_BRIDGE_BASE_URL=http://127.0.0.1:<bridge>`；`EUREKA_BRIDGE_BIND_MODE=strict`；`EUREKA_HSG_PORT=8779+offset`；`EUREKA_MADOKA_ENABLED=1`。
  - anchors 三键（`EUREKA_BRIDGE_ANCHORS_DIR` / `EUREKA_ANCHORS_STATE_DIR` / `EUREKA_B7_ANCHORS`）指向 `<childUserData>/eureka/anchors`。
  - XDG 四根指向 `<childUserData>/eureka/opencode-{data,cache,config,state}`；`EUREKA_KERNEL_CONFIG_PATH` 指向 `<childUserData>/eureka/opencode-config/opencode/opencode.json`。
  - `EUREKA_LEDGER_PATH` / `EUREKA_SUBMISSION_LEDGER_PATH` / `EUREKA_BRIDGE_LOG_DIR` / `EUREKA_BRIDGE_STDERR_PATH` / `EUREKA_BRIDGE_GUARDIAN_EVENTS` 均由 child envMap 指向 child。
  - provider contract/keys 不继承父（留空，child `packagedBootstrap` 从 bundled source copy 并设置）。
- `parsePackagedSelfIterationTag(tag)`（导出纯函数）：`self-iteration-<N>` 且 `N >= 20000`。
- `previewSpawn('self-iteration')` 打包态：`self-iteration-<offset>`、独占端口、child `instance_launch.log`、`pythonCmd=execPath`、`packaged=true`；不读 `test_reports`/`stateFileRead`/`runtimePortsList`。
- `spawnInstance({ mode: 'self-iteration' })` 打包态：`execPath` args=[]、detached/windowsHide/stdio ignore/unref；seed 落 `packagedSeedPath(parentUserData, tag)`；写 child log；返回独占端口与 `packaged:true`；in-flight/exit/error 守卫沿用。
- `awaitReady` 打包态：接受 `dev-N`（N>0）与 `self-iteration-N`（N≥20000），轮询 child `runtime_ports.json` 的 `ports.api` + netstat LISTENING；无效 tag 仍抛 `EUREKA_SPAWN_UNSUPPORTED_PACKAGED` 且不读端口。
- `countRunningInstances` 打包态沿用扫描 `<parentUserData>/instances/*/eureka/runtime_ports.json`（dev 与 SI 同构）。
- UI：`SelfIterationTrigger` / `trackSpawnReady` 已兼容 `{ api }` 就绪口与错误文案，无需改动。

## 测试

命令（workdir = `cherry-studio-v1.9`）：

```
$env:EUREKA_PROJECT_ROOT='D:\eureka_agent'; npx vitest run --project main `
  src/main/services/__tests__/EurekaInstanceLauncher.packaged.test.ts `
  src/main/services/__tests__/EurekaInstanceLauncher.f21e4.test.ts `
  src/main/services/__tests__/EurekaInstanceLauncher.f21e5.test.ts
```

结果：**rc=0**，`Test Files 3 passed (3)`，`Tests 62 passed (62)`：

- `EurekaInstanceLauncher.packaged.test.ts`：21 passed（SI preview/spawn/awaitReady 成功 + env 隔离/端口/child 路径 + 无效 tag 拒绝 + regular 回归）
- `EurekaInstanceLauncher.f21e4.test.ts`：25 passed
- `EurekaInstanceLauncher.f21e5.test.ts`：16 passed

类型检查：`npx tsgo --noEmit -p tsconfig.node.json --composite false` → rc=2，错误均为既有无关文件（`sessions.ts`、`BridgeProcessManager.*.test.ts`、`SessionService.ts`、`idePanelIpc.ts` 等）；`EurekaInstanceLauncher.ts` 与 `EurekaInstanceLauncher.packaged.test.ts` 零报错。

## 残余

- 未打包、未安装、未启动真实 Electron 深隔离实例（按任务边界）；需实机验收打包态 SI 子进程的 bootstrap/copy provider/独占核桥启动链路。
- `EUREKA_MADOKA_ENABLED=1` 已按契约设置；若父实例处于 chatbox 模式，打包 SI 仍按 eureka 模式起（与 dev SI 清除父 chatbox 标记语义一致）。
- 未触碰 `EurekaAuxServices.ts` / blackbox / `package.json`。

## 补充修正：打包 SI 槽位冲突检测核口基址（2026-12-20 独立复核前发现）

### 缺陷

`previewSpawn` / `spawnInstance` 的 packaged `mode='self-iteration'` 调用 `selectSelfIterationOffset(this.snapshotPorts())` 未传 bases，默认 `kernel=PORT_SPECTRUM.services.kernel.base=4096`；但打包 SI 实际 prokaryon 核口为 `23336+offset`（`computePackagedSelfIterationPorts` / `EUREKA_KERNEL_PORT`）。导致 `23336+20000` 被占时仍可能选 20000 槽（漏检实际核口冲突）。

### 修正

- `cherry-studio-v1.9/src/main/services/EurekaInstanceLauncher.ts`：
  - 新增 `PACKAGED_SELF_ITERATION_BASES = { ...DEFAULT_BASES, kernel: PACKAGED_KERNEL_BASE(23336), bridge: BRIDGE_BASE }`。
  - `previewSpawn`（packaged 分支）与 `spawnInstance`（packaged SI 分支）改用 `selectSelfIterationOffset(used, PACKAGED_SELF_ITERATION_BASES)`；dev SI 与 regular 调用不变。
  - `previewSpawn` 统一读取一次 `packaged` / `used`，与 `spawnInstance` 的 offset 选择逻辑一致。
- `EurekaInstanceLauncher.packaged.test.ts` 新增 4 条回归：
  - preview：占用 `23336+20000` → 选 20100（tag/ports 一致）；
  - preview：占用 dev 旧核口 `4096+20000` 不阻断打包 SI，仍选 20000；
  - preview：占用 `23336+20000` 不影响 regular 仍选 100；
  - spawn：占用 `23336+20000` → 选 20100（tag/env/ports/logFile 一致）。

### 复跑结果

命令（workdir = `cherry-studio-v1.9`）：

```
$env:EUREKA_PROJECT_ROOT='D:\eureka_agent'; npx vitest run --project main `
  src/main/services/__tests__/EurekaInstanceLauncher.packaged.test.ts `
  src/main/services/__tests__/EurekaInstanceLauncher.f21e4.test.ts `
  src/main/services/__tests__/EurekaInstanceLauncher.f21e5.test.ts
```

结果：**rc=0**，`Test Files 3 passed (3)`，`Tests 66 passed (66)`：

- `EurekaInstanceLauncher.packaged.test.ts`：25 passed（原 21 + 槽位冲突回归 4）
- `EurekaInstanceLauncher.f21e4.test.ts`：25 passed
- `EurekaInstanceLauncher.f21e5.test.ts`：16 passed

## 补充修正 2：打包 SI 不再在用户工程根创建空目录（2026-12-20 独立复核发现）

### 缺陷

1. `portSpectrum.ensureSelfIterationEnv()` 即使全部映射键已显式预置（`applied` 为空）仍无条件 `fs.mkdirSync(base)`，会在 `<projectRoot>/.eureka-self-iteration/<tag>` 创建空目录。
2. `packagedBootstrap` 调 `buildPackagedRuntimeEnvMap` / `collectRuntimeDataDirs` 未传显式 `anchorsStateDir`，默认 `projectRoot/.eureka/.anchors/state`，即使 child env 已预置 `EUREKA_ANCHORS_STATE_DIR=<child>/eureka/anchors` 仍在工程根 mkdir anchors state。

### 修正

- `cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts:600`：`ensureSelfIterationEnv()` 仅当 `Object.keys(applied).length > 0` 时 `fs.mkdirSync(base,{recursive:true})`；全预置（packaged SI child env）零触碰工程根；dev 路径仍由既有逻辑建 base。
- `cherry-studio-v1.9/src/main/services/runtime/packagedPaths.ts:209,225-230`：`PackagedRuntimeEnvOptions` 增加可选 `anchorsStateDir`；`buildPackagedRuntimeEnvMap` 优先 trim 非空显式值，否则沿用 projectRoot 默认；`collectRuntimeDataDirs` 随 envOptions 生效。
- `cherry-studio-v1.9/src/main/services/runtime/packagedBootstrap.ts:209-214`：env 中非空 `EUREKA_ANCHORS_STATE_DIR`（缺省回退 `EUREKA_BRIDGE_ANCHORS_DIR`）作为 `envOptions.anchorsStateDir`，envMap 与目录创建均用显式 child anchors。
- 测试：
  - `portSpectrum.siIsolation.test.ts:98,120`：全量预置不 mkdir / dev 路径仍 mkdir base；
  - `packagedPaths.test.ts:333,355`：显式 anchorsStateDir 优先、空白回退默认；
  - `packagedBootstrap.test.ts:261,290`：显式 `EUREKA_ANCHORS_STATE_DIR` / 仅 `EUREKA_BRIDGE_ANCHORS_DIR` fallback 时 mkdir 含 child anchors 且不含 `projectRoot/.eureka/.anchors/state`；无显式行为保持原测试覆盖。

### 复跑结果

命令（workdir = `cherry-studio-v1.9`）：

```
$env:EUREKA_PROJECT_ROOT='D:\eureka_agent'; npx vitest run --project main `
  src/main/apiServer/__tests__/portSpectrum.siIsolation.test.ts `
  src/main/services/runtime/__tests__/packagedBootstrap.test.ts `
  src/main/services/runtime/__tests__/packagedPaths.test.ts `
  src/main/services/__tests__/EurekaInstanceLauncher.packaged.test.ts `
  src/main/services/__tests__/EurekaInstanceLauncher.f21e4.test.ts `
  src/main/services/__tests__/EurekaInstanceLauncher.f21e5.test.ts
```

结果：**rc=0**，`Test Files 6 passed (6)`，`Tests 107 passed (107)`：

- `portSpectrum.siIsolation.test.ts`：6 passed
- `packagedBootstrap.test.ts`：18 passed
- `packagedPaths.test.ts`：17 passed
- `EurekaInstanceLauncher.packaged.test.ts`：25 passed
- `EurekaInstanceLauncher.f21e4.test.ts`：25 passed
- `EurekaInstanceLauncher.f21e5.test.ts`：16 passed
