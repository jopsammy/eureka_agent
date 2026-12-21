# f42-tui-terminal-window —— 定形面（spec.md）

> 任务四锚之定形面：判据 / 边界 / 红线 / 闭合标准。
> 层级：开发侧支线（cherry 写面）。角色：中层群组 lead（group lead）。
> 前置变更档：`.trae/documents/20261126_模块0_f42cherry深链与一键拉起.md`（P1.9 旧态：conhost + dev-only）。
> 本任务新增变更档：`.trae/documents/20261201_模块0_f42TUI现代终端窗口.md`。
> 状态：**draft（待人类授权留痕）**。

---

## 一、目标（一句话）

打包安装 eurekaagent 后，点 UI 的 TUI 入口 → 弹出**现代命令行模拟器窗口**（xterm.js + node-pty 起 `eureka-tui`），**零外部依赖**（不依赖用户是否装 Windows Terminal），跨平台一致。

## 二、现状缺口（已只读核实，2026-12-01）

| # | 缺口 | 证据 |
|---|---|---|
| G1 | TUI 入口 dev-only，安装版无入口 | `LaunchTuiButton.tsx:50` `if(!dev) return null` |
| G2 | `child_process.spawn(windowsHide:false)` 靠 OS 自动分配控制台 → 旧 conhost，非现代终端 | `EurekaTuiLauncher.ts:211-220` |
| G3 | 二进制路径用 `getProjectRoot()`（安装版回落硬编码 `D:\eureka_agent`）；`eureka-tui.exe` 未进 `electron-builder.yml` extraResources/files | `EurekaTuiLauncher.ts:141-147`、`portSpectrum.ts:67-84`、`electron-builder.yml` 全文 |

## 三、既定设计（不改分叉）

**最小化独立 BrowserWindow + xterm.js + node-pty 起 eureka-tui**：

1. **渲染入口**：新增 `src/renderer/tuiTerminal.html`（仿 `traceWindow.html`）+ `src/renderer/src/tuiTerminal/`（极简 xterm 胶水，只 xterm，不引整个应用）。`electron.vite.config.ts` 的 `renderer.build.rollupOptions.input` 追加 `tuiTerminal`。xterm 依赖经 alias 钉到模块8 副本（`@xterm/xterm` 已存在；新增 `@xterm/addon-fit`）。
2. **主进程**：`EurekaTuiLauncher` 重构——`spawn()` = 创建 BrowserWindow（共享 preload `../preload/index.js`；dev 载 `ELECTRON_RENDERER_URL + '/tuiTerminal.html'`，prod `loadFile('../renderer/tuiTerminal.html')`）+ node-pty 起 `eureka-tui`（ConPTY/forkpty；args 保留 `['--surface-origin','human:gui','--bridge',<url>]`；cwd/env 沿用现有消毒逻辑）→ PTY `onData` 推窗口、窗口 input/resize 写回 PTY、窗口关闭杀 PTY、PTY 退出通知窗口。复用 `resolveBridgeBaseUrl`。
3. **打包路径约定**：`app.isPackaged ? path.join(process.resourcesPath,'eureka-tui','eureka-tui'+(win?'.exe':'')) : path.join(getProjectRoot(),'modules','模块16_TUI终端面','target','release','eureka-tui'+(win?'.exe':''))`。
4. **打包**：`scripts/before-pack.js` 增「平台对应 eureka-tui 二进制暂存到 `resources/eureka-tui/`（win 带 .exe）」，缺二进制 **fail-loud** + 构建前置说明（须在目标 OS `cargo build --release`）；`electron-builder.yml` 增 `extraResources: from resources/eureka-tui to eureka-tui`（不进 asar，可直接执行），并从 `files` 排除该目录避免重复打包。
5. **入口**：`LaunchTuiButton` 去 dev-only 门控（改为 **packaged 恒显示**：`dev || import.meta.env.PROD`；缺二进制时点击 → spawn 返回 `{success:false}` → toast 明确报错）。文案保持精简。
6. **共享 IPC 契约**（主/渲染两侧字符串必须逐字一致；沿用 `eureka-tui:*` 字面量，**不改 `IpcChannel.ts/.js`**）见 §四。

## 四、共享 IPC 契约（单一真相源，主/渲染/preload 三侧逐字一致）

| 方向 | 通道（字面量） | 类型 | 载荷 / 返回 |
|---|---|---|---|
| renderer→main invoke | `eureka-tui:spawn` | invoke | → `{success:true,data:{pid,binaryPath,bridgeUrl,surfaceOrigin,args}}` \| `{success:false,error}` |
| renderer→main invoke | `eureka-tui:preview` | invoke | → `{success,data:{binaryPath,binaryExists,bridgeUrl,bridgeError,surfaceOrigin,args}}`（保留） |
| renderer→main invoke | `eureka-tui:kill` | invoke | → `{success:true,data:{killed:number[]}}`（关窗+杀 PTY） |
| renderer→main send | `eureka-tui:input` | send | payload: `string` |
| renderer→main send | `eureka-tui:resize` | send | payload: `{cols:number,rows:number}` |
| main→renderer send | `eureka-tui:data` | send | payload: `string` |
| main→renderer send | `eureka-tui:exit` | send | payload: `{code:number,signal?:number}` |

`preload window.api.eurekaTui` 增：`input(data:string):void`、`resize(cols:number,rows:number):void`、`onData(cb:(data:string)=>void):()=>void`、`onExit(cb:(info:{code:number;signal?:number})=>void):()=>void`。类型经 `WindowApiType = typeof api` 自动派生（`preload/preload.d.ts` 引用）；仓库**无** `preload/index.d.ts`，故"index.d.ts 同步"由 `index.ts` 内显式返回类型承载。

## 五、写面（逐文件，供主线程授权留痕）

**允许改/建**：

| 文件 | 归属叶 |
|---|---|
| `cherry-studio-v1.9/src/main/services/EurekaTuiLauncher.ts` | 主进程叶 |
| `cherry-studio-v1.9/src/preload/index.ts`（eurekaTui 段） | 主进程叶 |
| `cherry-studio-v1.9/src/preload/preload.d.ts`（仅当需显式补充时；预期不改） | 主进程叶 |
| `cherry-studio-v1.9/src/main/ipc.ts`（仅当需注册时；预期不改——launcher 自注册） | 主进程叶 |
| `cherry-studio-v1.9/src/renderer/tuiTerminal.html`（新增） | 渲染叶 |
| `cherry-studio-v1.9/src/renderer/src/tuiTerminal/**`（新增，含 xterm 环境声明 .d.ts） | 渲染叶 |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/LaunchTuiButton.tsx` | 渲染叶 |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/eurekaTuiLaunch.ts` | 渲染叶 |
| `cherry-studio-v1.9/electron.vite.config.ts`（renderer input + `@xterm/addon-fit` alias） | 渲染叶 |
| `cherry-studio-v1.9/electron-builder.yml`（extraResources + files 排除） | 打包叶 |
| `cherry-studio-v1.9/scripts/before-pack.js`（暂存 + fail-loud） | 打包叶 |
| `.trae/specs/f42-tui-terminal-window/**`、`.trae/documents/**`、`test_reports/f42-tui-terminal-window/**` | 全部 |

**禁改**：`public/**`、`modules/**` 源码、`EurekaAgentService.ts`/`OpenCodeKernelManager.ts`（F702 面）、`humanTerminalService.ts`、`IpcChannel.js`/`.ts`、`current-note.md`（子代理只读）。**`SemGuiBrandLaunch.f702.test.tsx` 不在写面**——不改；`dev || import.meta.env.PROD` 门控使既有 `dev=false` 断言在测试环境仍绿（测试 env PROD=false），语义见 §七残余 R2。

> 若确需越界 → 返回闸门包（证据+选项+待决问题），不自裁。

## 六、闭合标准（点级）

| ID | 判据 | 证据 |
|---|---|---|
| FC1 | 主进程 `spawn()` 经 node-pty 起 eureka-tui + 独立 BrowserWindow；PTY↔窗口双向接线（data/input/resize/exit）；窗口关闭杀 PTY；prod 路径 `process.resourcesPath/eureka-tui/...`；dev 路径不变 | 源读 + 单测（mock PTY/window）+ typecheck:node |
| FC2 | preload `window.api.eurekaTui` 四新增方法就位，通道字面量与主进程逐字一致 | 源读一致性断言 + typecheck |
| FC3 | 渲染入口 `tuiTerminal.html` + xterm 胶水 + vite input 追加；`@xterm/addon-fit` alias 就位 | 构建产物含 `tuiTerminal.html` |
| FC4 | `LaunchTuiButton` 去 dev-only 门控（packaged 恒显示）；`eurekaTuiLaunch` 语义不变 | 源读 + typecheck:web |
| FC5 | `before-pack.js` 暂存平台二进制到 `resources/eureka-tui/`，缺则 fail-loud；`electron-builder.yml` extraResources + files 排除 | 源读 + build 产物/暂存目录 |
| FC6 | 零外部依赖：xterm+node-pty 随包，不调 wt/系统终端 | 源读（无 shell.openExternal/系统终端调用） |
| FC7 | 跨平台：二进制后缀按平台；构建前置（各平台各自 cargo build）文档化 | 变更档 + 源读 |
| FC8 | 不得改 module16 渲染逻辑（TUI 本体不掉速）；PTY 输出可合批避免 IPC 洪泛 | 源读（coalesce 实现）+ modules 零改动 |

## 七、残余 / 边界（登记，非本任务闭合）

- **R1 cross-compile 构建前置**：mac/linux 二进制须在目标 OS `cargo build --release`；跨机 Rust 交叉编译不在本任务，标为 build-prerequisite 残余。
- **R2 既有测试标题陈旧**：`SemGuiBrandLaunch.f702.test.tsx` 的「dev=false 不渲染（打包形态门控）」在 `dev || import.meta.env.PROD` 下测试 env 仍绿，但其标题语义已从「打包隐藏」变为「非 dev 非生产隐藏」；测试文件不在写面，登记由主线程复核。
- **R3 真实安装版人类活测**：真实打包 + 安装 + 点击入口弹现代窗口，属人类活测终验；机器不可替代。
- **R4 dev 真窗 smoke**：能跑则跑（CDP/remote-debug 验窗口 DOM 含 xterm），跑不了如实登记为人类活测残余。

## 八、红线

- 不得改 `public/**`、`modules/**` 源码、`IpcChannel.ts/.js`、`humanTerminalService.ts`、F702 面文件。
- 不得以「零引用」为由删任何文件；不得按进程名杀进程（只按自身 PID）。
- 不得假闭合：无证据不得 PASS；`BLOCKED`/`UNDECIDABLE` 不得写成红/绿。
