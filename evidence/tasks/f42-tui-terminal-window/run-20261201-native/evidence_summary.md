# f42 TUI —— node-pty 原生件补齐 + 构建守卫（run-20261201-native）

> run-scoped 证据目录。任务：f42 TUI 运行时依赖前提补齐 + `scripts/before-pack.js` fail-loud 守卫。
> 判定：本机 win32 原生件校验 PASS；守卫红先证两跑 OVERALL PASS；跨平台（mac/linux）须目标 OS 构建（残余，非本轮闭合面）。

## 1. 补齐方式

- 首选官方路线（成功）：在包目录 `D:\eureka_agent\cherry-studio-v1.9\node_modules\@homebridge\node-pty-prebuilt-multiarch`，
  经 Python→node 运行 `node_modules/.pnpm/node_modules/prebuild-install/bin.js --verbose`。
  - 拉取官方同版本 `win32-x64` prebuild（tarball 缓存：`%APPDATA%\npm-cache\_prebuilds\932ce2-node-pty-prebuilt-multiarch-v0.14.1-node-v137-win32-x64.tar.gz`）。
  - 解包至 `build/Release`：`pty.node` / `conpty.node` / `conpty_console_list.node` / `winpty-agent.exe` / `winpty.dll`（+ .pdb）。
  - 日志：`prebuild_install.json`。
- 补件：官方 prebuild tarball **不含** `build/Release/conpty/{conpty.dll,OpenConsole.exe}`（默认 `useConptyDll=false` 运行时不强制），
  从含该产物的完整 node-pty build 副本 `%TEMP%\opencode\npty-build\pkg\build\Release\conpty\` 复制补入（保留目录结构）。
  - provenance：临时副本，来源为上一验证叶产出的同版本 0.14.1 win32-x64 完整 build（非源码改动，仅 node_modules 内补件）。

最终 `build/Release` 5 件齐（win 守卫目标）：
`pty.node` `conpty.node` `conpty_console_list.node` `conpty/conpty.dll` `conpty/OpenConsole.exe`。

## 2. 校验结果（`validate_pty_result.json`）

- `require('@homebridge/node-pty-prebuilt-multiarch')` → OK（pkgVersion=0.14.1）。
- 加载环境：Node v24.18.0，`process.versions.modules=137`。
- `spawn(ComSpec, ['/c','echo ok'], {name:'xterm-256color',cols:80,rows:24,cwd:'C:\\',env})`
  - `onData` 收到 `ok`（原始输出含 ANSI 帧），RESULT OK，rc=0。
  - PTY pid=25796，`kill` 后按自身 pid 核对：已清理、无残留。
  - 无可见窗（Python subprocess `creationflags=0x08000000`）。
- 附注：kill 期间 forked `conpty_console_list_agent` 打印 `AttachConsole failed`（shell 已先退出导致，benign，不影响主进程结果）。

## 3. ABI 形态

- `binding.gyp` 走 `node-addon-api`（N-API，ABI 中立）；`lib/prebuild-loader.js` 回退 `../build/Release/pty.node`。
- 本地在 Node ABI 137 直接加载成功；**Electron 同构加载为预期**（N-API 跨 Node/Electron 同构），
  但未在 Electron 进程内单独验（诚实边界）。

## 4. 构建守卫红先证（`guard_test_result.json`）

- 新增 `scripts/before-pack.js` `assertNodePtyNative(platformName, arch, pkgDir?)`。
- RED：空桩目录 → `windows/x64` / `linux/x64` 均抛错（期望失败，证判据非恒真）。
- GREEN：真实包目录 → `windows/x64`（5 件齐）/ `linux/x64`（prebuilds/linux-x64 node.abi*.node 存在）均通过。
- `OVERALL PASS`，rc=0。
- 走查：red 脚本实际经 `createRequire(cherry/package.json)` 载入真实 `before-pack.js`，非桩函数。

## 5. 改前/改后快照

- `sha256_before.txt`：`807B2CC1C26B03A48D4032CB8C09127A86EB5BF0C44C62787063A65597D56D2D`
- `sha256_after.txt`：`06B79C08C2BC3FECFBB4F9284139E5F794ACE2E1CB982D408AE90AF32746C9E2`
- 仅改 `cherry-studio-v1.9/scripts/before-pack.js`（+ 文档/四锚）；node_modules 内仅补原生件（非源码）。

## 6. 诚实边界 / 残余

- conpty/ 两件 provenance = 临时完整 build 副本（非官方 prebuild tarball 自带）。
- Electron ABI 未在 Electron 进程内单独验。
- mac/linux 原生件须目标 OS 联网 `pnpm install` / `npx prebuild-install` 生成，跨机不可复用本机件。
- 真实安装版人类活测（机器不可替代）。
