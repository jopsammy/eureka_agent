# f42-tui-surface · Phase 1 · cherry 写面提案（P1.8 / P1.9）

> **角色**：f42-tui-surface Phase1 叶（T6 · cherry 写面提案 · **只读调研**），由 Phase1 组级 lead 委派。
> **任务边界**：为 P1.8（TUI→IDE 深链 reveal）与 P1.9（GUI 一键拉起 TUI + 多标签）列出**逐文件** cherry 写面清单与用途。
> **本文性质**：提案/调研，不是授权。**未写、未改任何 `cherry-studio-v1.9/**` 文件**；全部结论来自只读 read/grep。
> **日期**：2026-11-26　**依据锚点**：`.eureka/.anchors/specs/f42-tui-surface/{spec,topology,tasks}.md`（四锚已读）+ `_GROUP/note.md`。
> **纪律**：cherry 写面须人类 [V3] 逐文件 token（spec §2.1 V3）；未授权则 P1.8/P1.9 阻塞，其余照常。

---

## 〇、结论速览（先看这段）

| 点 | 候选 cherry 文件数 | 其中"必改" | 其中"条件改" | 最小可行写面 |
|---|---|---|---|---|
| **P1.8** | **7**（3 个可能为 0 修改，2 个二选一） | 1（1 个 renderer 订阅点，或改 `idePanelHost.ts`） | 6（协议/注册/通道，视 scheme 选型） | **1 个 cherry 文件**（`idePanelHost.ts` 注入 dep 或新增 1 个订阅 hook），其余落模块8 |
| **P1.9** | **10**（含 1 个"新文件 vs 改既有"二选一） | 4（新 TUI launcher / ipc 注册 / IpcChannel / preload） | 6（UI 按钮/挂载/latch/PTY/清理/alternate） | **5–6 个 cherry 文件**（新 launcher + ipc + channel + preload + 1 UI 组件 + 挂载点） |

**最关键 3 个写面（按不可替代性）**：

1. `src/main/services/ProtocolClient.ts`（或 `src/main/index.ts`，二选一按 scheme 选型）—— **深链入口唯一收口**：全仓只有 `handleProtocolUrl()` 把 `eurekaagent://...` 转成 renderer 可消费载荷（`ProtocolClient.ts:27-54`）；`eureka://` 若为目标 scheme，则必须在此注册/匹配（现状只认 `CHERRY_STUDIO_PROTOCOL='eurekaagent'`）。
2. `src/renderer/src/pages/agents/idePanelHost.ts`（**推荐**）或新增 `src/renderer/src/hooks/useEurekaRevealProtocol.ts` —— **reveal 消费点目前不存在**：renderer 只有 oauth/nutstore 两处订阅 `protocol.onReceiveData`，无任何 reveal 订阅；模块8 的 `idePanelStore.requestJump()`（`idePanelStore.ts:864`）是唯一 reveal 通道。
3. `src/main/services/EurekaInstanceLauncher.ts` 或**新增** `src/main/services/EurekaTuiLauncher.ts` + `src/main/ipc.ts` —— **GUI 一键拉起 TUI 没有现成 spawn 路径**：现 `EurekaInstanceLauncher.spawnInstance()`（`EurekaInstanceLauncher.ts:730`）只 spawn `python start_dev.py`，不 spawn module16 Rust TUI 二进制；IPC 注册点在 `src/main/ipc.ts:1106`。

> ⚠️ **重要边界**：`EurekaAgentService.ts` 与 `OpenCodeKernelManager.ts` 属 spec **J5 明列 F702 面 → 禁写**，**不是**本提案候选。
> ⚠️ **共享写面**：`packages/shared/IpcChannel.ts`、`src/preload/index.ts`、`src/main/index.ts` 同时被 P1.8/P1.9 命中 —— 属 P1.8↔P1.9 共享写面，须按 topology §六「cherry dev 错峰」串行，不可并行同改（见 §四）。

---

## 一、证据基线（只读读过，含符号/行号）

### 1.1 深链 / 协议入口

| 证据 | 位置 | 关键事实 |
|---|---|---|
| 协议常量 | `src/main/services/ProtocolClient.ts:15` | `CHERRY_STUDIO_PROTOCOL = 'eurekaagent'` |
| 协议注册 | `src/main/services/ProtocolClient.ts:17-25` | `registerProtocolClient()` → `app.setAsDefaultProtocolClient(CHERRY_STUDIO_PROTOCOL)` |
| 协议分发 | `src/main/services/ProtocolClient.ts:27-54` | `handleProtocolUrl()`：`switch(urlObj.hostname)` 仅 `mcp` / `providers` 两分支；**其余一律 `mainWindow.webContents.send('protocol-data', {url, params})` 兜底**（`:46-53`） |
| macOS open-url | `src/main/index.ts:377-380` | `app.on('open-url')` → `handleProtocolUrl(url)` |
| Windows/Linux argv | `src/main/index.ts:382-388` | `handleOpenUrl(args)`：`arg.startsWith(CHERRY_STUDIO_PROTOCOL + '://')` |
| second-instance | `src/main/index.ts:391-397` | 第二实例 `showMainWindow()` + `handleOpenUrl(argv)` |
| renderer 订阅面 | `src/preload/index.ts:530-539` | `window.api.protocol.onReceiveData(cb)`，底层 `ipcRenderer.on('protocol-data', ...)` |
| 现有订阅方 | `src/renderer/src/utils/oauth.ts:82,225`；`src/renderer/src/hooks/useNutstoreSSO.ts:9` | **只有 oauth / nutstore 订阅，无 reveal 订阅** |

### 1.2 模块8 reveal 能力（消费侧，非 cherry）

| 证据 | 位置 | 关键事实 |
|---|---|---|
| 跳转载荷 | `modules/模块8_IDE协同面/src/idePanelStore.ts:52-57` | `ChatRefJump = { path: string; line?: number; lineEnd?: number; source: 'chat_ref' \| 'anchor_doc' }` |
| 跳转入口 | `modules/模块8_IDE协同面/src/idePanelStore.ts:864` | `requestJump(ref: ChatRefJump, origin?: IdeRevealOrigin)` → 置 `open:true` + `reveal:{path,line,lineEnd,source,nonce}` |
| 来源类型 | `modules/模块8_IDE协同面/src/activityProbe.ts:34` | `IdeRevealOrigin = 'search' \| 'chat_ref' \| 'trace' \| 'anchor_doc'` |
| 底层 IPC | `src/main/services/idepanel/idePanelIpc.ts:538-594` | `IdePanel_Reveal` handler（三态 ok/clamped/missing） |
| preload reveal | `src/preload/index.ts:622-623` | `idePanel.reveal(path,line,lineEnd)` |
| cherry 薄挂点 | `src/renderer/src/pages/agents/idePanelHost.ts:12,29-64` | `initIdePanelHost(deps)` 注入宿主依赖；`export { IdePanelDock }` |

### 1.3 P1.9 多开 / 窗口 / PTY

| 证据 | 位置 | 关键事实 |
|---|---|---|
| 多开 launcher | `src/main/services/EurekaInstanceLauncher.ts:560-976` | `spawnInstance()`（`:730`）spawn `start_dev.py {--self-iteration,--no-kill}`；`awaitReady()`（`:846`）；`registerIpcHandlers()`（`:921-971`） |
| IPC 注册点 | `src/main/ipc.ts:60,1106` | `eurekaInstanceLauncher.registerIpcHandlers()` |
| 通道枚举 | `packages/shared/IpcChannel.ts:464-471` | `EurekaInstance_{GetInfo,PreviewSpawn,Spawn,ReadSeed,AwaitReady}` |
| preload 面 | `src/preload/index.ts:1172-1194` | `window.api.eurekaInstance.{getInfo,previewSpawn,spawnInstance,readSeed,awaitReady}` |
| 一键按钮 | `src/renderer/src/pages/agents/components/SpawnInstanceButton.tsx:53,113,216` | dev-only + 二次确认 Popover + `handleConfirm()` |
| 挂载点 | `src/renderer/src/pages/agents/AgentNavbar.tsx:26,101` | `<SpawnInstanceButton />` |
| latch/toast | `src/renderer/src/pages/agents/components/eurekaSpawnLatch.ts:19,33,61` | 跨组件 spawn latch + 三段式 toast |
| PTY 服务 | `src/main/services/idepanel/humanTerminalService.ts:53-58,163-358` | `defaultShell()` 固定 powershell/bash；`spawn()` 起 PTY |
| 进程清理钩子 | `src/main/index.ts:33,344` | `registerHumanTerminalCleanup()` 在启动序列调用 |
| 模块8 终端 tab | `modules/模块8_IDE协同面/src/index.ts`（导出列表） | 已导出 `IdeTerminalTabs` / `IdeHumanTerminal`（PTY 多标签 UI 在模块8） |
| 主窗口/标签 | `src/main/services/WindowService.ts:32-751` | 仅 `mainWindow` + `miniWindow`，**无 app 内多标签容器** |

---

## 二、P1.8 候选文件（TUI→IDE 深链 reveal）

> **语义**：TUI 产出一个深链载荷（spec §六：模块8 行「我产出 = `eureka://reveal`」；cherry 主进程行「我依赖=深链/一键，我产出=深链载荷」）。目标 = 让已在运行的 eureka GUI 把该载荷落到模块8 IDE 面板 `requestJump()`。
> **现状关键事实**：协议 scheme 实际是 `eurekaagent://`（不是 `eureka://`）；`handleProtocolUrl` 对未知 hostname 已做通用转发到 renderer `'protocol-data'`；但 **renderer 无 reveal 订阅方**。

### P1.8-1 `src/renderer/src/pages/agents/idePanelHost.ts`（**推荐首选**）
- **改动类型**：在既有文件追加区段（modify，向 `IdePanelHostDeps` 注入一个 `onProtocolData` / `onRevealProtocol` 回调）。
- **为何必须改**：这是 cherry 给模块8 注入宿主依赖的**唯一薄挂点**（`idePanelHost.ts:29-64` `initIdePanelHost(deps)`）。`window.api.protocol.onReceiveData`（`preload/index.ts:530-539`）只有 renderer 能用；模块8 dist 不直接持有 `window.api`。在此注入订阅回调，模块8 内部调 `idePanelStore.requestJump()`（`idePanelStore.ts:864`），实现"深链→reveal"且把 reveal 逻辑留在模块8。
- **可替代方案**：① 新增 cherry hook `src/renderer/src/hooks/useEurekaRevealProtocol.ts`，直接 `import { idePanelStore } from '@ide-panel'` 调 `requestJump` —— 不碰 `idePanelHost.ts`，但多一个 cherry 新文件且绕过依赖注入约定；② 完全落模块8：模块8 自己订阅（若模块8 能拿 `window.api`）—— cherry 零改动，但模块8 当前无 `window.api` 注入面，需改模块8 `deps.ts`。
- **风险**：低。只加 dep 字段，不改既有渲染；但 `initIdePanelHost` 幂等初始化（`idePanelHost.ts:26-31`）须保持单一订阅，避免重复挂载泄漏。

### P1.8-2 `src/renderer/src/hooks/useEurekaRevealProtocol.ts`（**新增 · 与 P1.8-1 二选一**）
- **改动类型**：新增文件。
- **为何必须改**：若不走 P1.8-1 的 dep 注入，则必须有 cherry 侧订阅者把 `protocol.onReceiveData` 的 `eurekaagent://reveal?path=&line=&lineEnd=` 转成 `idePanelStore.requestJump({path,line,lineEnd,source})`；现状无此订阅（见 §1.1）。
- **可替代方案**：同 P1.8-1 的 ①/②；若采用 `eurekaagent://` 且模块8 侧订阅，则本文件不需要。
- **风险**：低。新文件，不触既有逻辑；须处理路径形态归一（模块8 `requestJump` 已做 `normalizeIdeRefPath`，`idePanelStore.ts:869`）与非法载荷丢弃（不静默崩）。

### P1.8-3 `src/renderer/src/init.ts`（条件改 · 若选 hook 形式）
- **改动类型**：在既有文件追加区段（modify：新增 `initEurekaRevealProtocol()` 并调用）。
- **为何必须改**：`init.ts` 是 renderer 启动副作用收口（`:73-77` 已挂 `initKeyv`/`initConfigSeedImport` 等）。若 reveal 订阅采用"服务初始化"而非 React hook，这里是唯一启动挂载点。
- **可替代方案**：在 `AgentChat`/`IdePanelDock` 挂载的组件内用 `useEffect` 订阅（P1.8-2 形态）；或在 `idePanelHost.ts` 内一次性订阅（P1.8-1 形态）。
- **风险**：低。纯追加一行 init；须保证只订阅一次。

### P1.8-4 `src/main/services/ProtocolClient.ts`（条件改）
- **改动类型**：在既有文件追加区段（modify：`handleProtocolUrl` 的 `switch` 增加 `case 'reveal'`，或在 `registerProtocolClient` 追加第二 scheme 注册）。
- **为何必须改**：**仅在两种情形下必改**：① 要求 scheme 字面为 `eureka://`（现状只注册 `eurekaagent`）；② 要求主进程做 reveal 的额外裁决/工作区解析（而非裸透传）。若接受 `eurekaagent://reveal?...` 且纯透传，则 `handleProtocolUrl` 的兜底 `send('protocol-data')`（`:46-53`）已足够，**本文件可 0 改**。
- **可替代方案**：保持 `eurekaagent://reveal` + renderer 解析（P1.8-1/2），不碰本文件；代价 = scheme 命名偏离 spec 文案 `eureka://`（需人类确认文案口径）。
- **风险**：中。`ProtocolClient` 是全局协议入口，改动影响 mcp/providers/oauth 既有分发；`setAsDefaultProtocolClient` 多 scheme 注册在 dev/packaged 两种 `process.defaultApp` 分支（`:18-24`）须同步，否则打包失效。

### P1.8-5 `src/main/index.ts`（条件改）
- **改动类型**：在既有文件追加区段（modify：若新增 `eureka://` scheme，则扩展 `handleOpenUrl` 的 `startsWith` 匹配，或新增 `app.on('open-url')` 分支）。
- **为何必须改**：`handleOpenUrl`（`:382-385`）**只匹配 `CHERRY_STUDIO_PROTOCOL + '://'`**；若引入独立 `eureka://` scheme，不扩展匹配则第二实例/启动参数中的 `eureka://` 被丢弃。
- **可替代方案**：复用 `eurekaagent://reveal`（则本文件 0 改，现有匹配已覆盖）。
- **风险**：中。启动/第二实例入口，误改可致协议唤起失效；需单测覆盖 argv 两种 scheme。

### P1.8-6 `src/preload/index.ts`（条件改）
- **改动类型**：在既有文件追加区段（modify：新增 `eurekaReveal.onReveal` 之类命名空间，或扩展 `protocol.onReceiveData` 的载荷类型）。
- **为何必须改**：**仅当**采用专用 IPC 通道（而非复用 `'protocol-data'` 字符串通道）时必改；现状 `protocol.onReceiveData`（`:530-539`）已可承载任意 `{url, params}`，纯透传场景 **0 改**。
- **可替代方案**：复用 `protocol.onReceiveData`，不新增 preload 面。
- **风险**：低-中。preload 是安全边界；新增通道须与 IpcChannel 枚举、main 侧 `webContents.send` 对齐。

### P1.8-7 `packages/shared/IpcChannel.ts`（条件改）
- **改动类型**：在既有文件追加区段（modify：新增 `EurekaReveal_*` 通道常量）。
- **为何必须改**：**仅当**新增专用 IPC 通道时必改（当前 `'protocol-data'` 是裸字符串，未进枚举，见 `preload/index.ts:535`）；若复用裸字符串通道，**0 改**。
- **可替代方案**：复用 `'protocol-data'` 裸通道（代价 = 无类型枚举，符合现状但不如枚举规范）。
- **风险**：低。枚举追加向后兼容；但本文件与 P1.9 共享（见 §四）。

---

## 三、P1.9 候选文件（GUI 一键拉起 TUI + 多标签）

> **语义**（spec FC8 / topology P1.9）：多实例连接 + GUI 一键（已有实例；**拉起的 TUI = spawned、无裁决**）。
> **现状关键事实**：GUI 仅能"多开 dev 实例"（`EurekaInstanceLauncher` spawn `start_dev.py`），**无 spawn module16 Rust TUI 二进制的任何路径**；`WindowService` 只有 `mainWindow`/`miniWindow`，**无 app 内多标签容器**；PTY 多标签 UI 在模块8（`IdeTerminalTabs`），cherry 主进程 PTY 在 `humanTerminalService.ts`。
> **"多标签"口径未定**（见 §六 U3）：可能是 (a) TUI 侧多桥连接标签（模块16）、(b) GUI 内 PTY 标签嵌 TUI（需 cherry PTY 改 + 模块8）、(c) 多个独立 TUI 窗口。下述按最可能 (a)+(b) 给候选。

### P1.9-1 `src/main/services/EurekaTuiLauncher.ts`（**新增 · 推荐**，与 P1.9-10 二选一）
- **改动类型**：新增文件。
- **为何必须改**：GUI 一键拉起 TUI 需要一个主进程 spawn 器；现 `EurekaInstanceLauncher.spawnInstance()`（`EurekaInstanceLauncher.ts:730`）参数/语义钉死 `start_dev.py`，复用它改造成 TUI spawn **回归风险高**（F21 E4/E5/R8 大量测试）。新文件可复用其模式（`spawn` + `windowsHide` + `detached` + offset/port 解析参照 `portSpectrum`），只 spawn `模块16` TUI 二进制并传 `bridge_url`/`--surface-parent`（spawned 令牌，spec J14）。
- **可替代方案**：① 直接改 `EurekaInstanceLauncher.ts`（P1.9-10），省文件但触及 F21 高回归面；② 纯 CLI 脚本由 renderer `child_process` 起（不可行：renderer 无 Node 能力/沙箱）；③ 由模块16 TUI 自起（GUI 只发协议）——但"GUI 一键"要求主进程可控生命周期。
- **风险**：中。新进程生命周期/清理（`app before-quit` 需 kill，参照 `humanTerminalService` 的 `registerHumanTerminalCleanup`，`main/index.ts:33,344`）；须带 `EUREKA_*` 实例态 env 消毒语义（参照 `INSTANCE_STATE_ENV_KEYS`，`EurekaInstanceLauncher.ts:384-413`）。

### P1.9-2 `src/main/ipc.ts`（必改）
- **改动类型**：在既有文件追加区段（modify：`eurekaTuiLauncher.registerIpcHandlers()`，与 `:1106` 同范式）。
- **为何必须改**：所有 main IPC handler 在此统一注册（`eurekaInstanceLauncher.registerIpcHandlers()` 在 `:1106`）；不注册则 renderer 无法 invoke。
- **可替代方案**：把 handler 注册塞进 `EurekaTuiLauncher` 构造函数并在 import 时副作用执行 —— 违背现有"显式注册"范式，不推荐。
- **风险**：低。纯追加一行注册；须保证 launcher 单例与清理钩子次序。

### P1.9-3 `packages/shared/IpcChannel.ts`（必改）
- **改动类型**：在既有文件追加区段（modify：`EurekaTui_Spawn` / `EurekaTui_Preview` / `EurekaTui_Kill` 等，参照 `EurekaInstance_*` `:464-471`）。
- **为何必须改**：typed IPC 通道必须在此枚举；preload/main 两侧同源。
- **可替代方案**：复用 `EurekaInstance_*` + 增 `mode:'tui'` —— 可省通道，但把 TUI 语义塞进"多开实例"枚举，类型/测试语义混叠（`EurekaSpawnMode` 现仅 `regular|self-iteration`）。
- **风险**：低（枚举追加）；但与 P1.8 共享本文件 → 错峰。

### P1.9-4 `src/preload/index.ts`（必改）
- **改动类型**：在既有文件追加区段（modify：新增 `eurekaTui` 命名空间，参照 `eurekaInstance` `:1172-1194`）。
- **为何必须改**：renderer 只能经 preload 暴露面调 IPC；不暴露则按钮无法 invokes。
- **可替代方案**：复用 `window.api.eurekaInstance.spawnInstance('tui', ...)` —— 需改 P1.9-3 枚举 + launcher，且 `EurekaSpawnMode` 扩展。
- **风险**：低-中。preload 安全边界；类型须与 IpcChannel、launcher 返回信封（`EurekaIpcEnvelope`）一致。与 P1.8 共享本文件 → 错峰。

### P1.9-5 `src/renderer/src/pages/agents/components/LaunchTuiButton.tsx`（**新增**）
- **改动类型**：新增文件。
- **为何必须改**：需要"一键拉起 TUI"的人机入口（二次确认 + 目标实例/bridge 选择 + 三段式 toast + **显式标注 launched=spawned 无裁决**）。现 `SpawnInstanceButton.tsx:53` 是 dev-only 且专语义于"多开 dev 实例"，直接塞 TUI 语义会污染既有按钮与测试。
- **可替代方案**：改 `SpawnInstanceButton.tsx`（P1.9-7）加一个 TUI 分支；省文件但触发其 `f21e4/f21r4b` 测试回归，且 dev-only 门控（`:53,161`）与"TUI 一键"是否 dev-only 的口径需另定。
- **风险**：低。新组件；复用 `eurekaSpawnLatch`（P1.9-6）避免并发拉起。

### P1.9-6 `src/renderer/src/pages/agents/AgentNavbar.tsx`（必改）
- **改动类型**：在既有文件追加区段（modify：import + `<LaunchTuiButton />`，紧邻 `:101` 的 `<SpawnInstanceButton />`）。
- **为何必须改**：AgentNavbar 是多开/自迭代/实例徽标的统一挂载区（`AgentNavbar.tsx:20-26,100-103`）；新按钮须有可见入口。
- **可替代方案**：挂在 `ClusterTreeTrigger` 或 `InstanceBadge` 旁 —— 仍需改本文件（同一挂载区）。
- **风险**：低。纯 JSX 追加；注意 dev-only / 布局/`max-[1000px]:hidden` 一致。

### P1.9-7 `src/renderer/src/pages/agents/components/eurekaSpawnLatch.ts`（条件改）
- **改动类型**：在既有文件追加区段（modify：latch 键扩展或复用同一 `spawnLatch`）。
- **为何必须改**：若 TUI 拉起与 dev 多开共享"同时只允许一个 spawn 在飞"的护栏（`eurekaSpawnLatch.ts:33` `spawnLatch`），须让 TUI 拉起也 `begin()/end()`；否则可并发连点。
- **可替代方案**：TUI 拉起用独立 latch（新文件或组件内 state），代价 = 与 dev 多开可并发（是否允许需人类定）。
- **风险**：低。共享 latch 状态机，误改可致既有 `SpawnInstanceButton`/`SelfIterationTrigger` 互斥行为变化（有 `f21e4/f21e5` 测试）。

### P1.9-8 `src/main/services/idepanel/humanTerminalService.ts`（条件改 · 仅"GUI 内 PTY 标签嵌 TUI"口径）
- **改动类型**：在既有文件追加区段（modify：`spawn()`/`defaultShell()` 支持自定义 `file/args`，以便 PTY 直接跑 module16 TUI 二进制）。
- **为何必须改**：若"多标签"= 在模块8 `IdeTerminalTabs` 的 PTY 标签内运行 TUI，则 PTY 现在**硬编码 `defaultShell()` = powershell/bash**（`:53-58`），无法起 TUI 二进制；须让 `spawn` 接收自定义命令。
- **可替代方案**：不经 PTY，TUI 作为独立窗口（P1.9-1 detached spawn），多标签由 TUI 自身或模块8 新容器承载（模块8 写，非 cherry）。
- **风险**：中。`humanTerminalService` 是"人类终端"安全面（`:9-13` 明确"人类直操、不经治理链"）；若允许任意 `file/args`，须限白名单（仅 TUI 二进制路径），否则变成任意命令执行面。**这是安全敏感改动，须人类 [V3] 明确。**

### P1.9-9 `src/main/index.ts`（条件改）
- **改动类型**：在既有文件追加区段（modify：`app before-quit`/`will-quit` 增加 TUI 子进程清理，参照 `registerHumanTerminalCleanup()` `:33,344`）。
- **为何必须改**：若 P1.9-1 起 detached 子进程，进程清理须在 app 退出钩子收口；否则残留 TUI 进程。
- **可替代方案**：launcher 内部 `app.on('before-quit')` 自注册（不碰 index.ts），代价 = 分散、与既有 cleanup 范式不一致。
- **风险**：低-中。启动/退出生命周期；与 P1.8 共享本文件 → 错峰。

### P1.9-10 `src/main/services/EurekaInstanceLauncher.ts`（条件改 · 与 P1.9-1 二选一）
- **改动类型**：修改既有逻辑（modify：扩展 `EurekaSpawnMode` 或新增 `spawnTui()`）。
- **为何必须改**：若不走新文件，则复用同族 launcher（已有 offset/port/netstat/awaitReady 基建）。
- **可替代方案**：新增独立 `EurekaTuiLauncher.ts`（P1.9-1，**推荐**，隔离回归面）。
- **风险**：**高**。本文件被 F21 E4/E5/R8 大量测试覆盖（`EurekaInstanceLauncher.f21e4/f21e5/f21r4b/r8.test.ts`），且含 in-flight 守卫/seed/awaitReady 复杂状态；改它易引发回归。**建议仅当人类要求"统一多开入口"时才选。**

---

## 四、逐文件 token 需求（[V3] 纪律）

> spec §2.1 V3：**cherry 写面授权（深链/一键）——逐文件 token；未授权则阻塞 P1.8/P1.9**。本节 = 提交人类 [V3] 的授权清单。**本文不构成授权；绝不写 cherry。**

### 4.1 授权清单（逐文件列名，禁止"同类文件"外推）

**P1.8 申请 token（按推荐最小集）：**

| # | cherry 文件（相对 `cherry-studio-v1.9/`） | 改动 | 是否最小集 | 备注 |
|---|---|---|---|---|
| A1 | `src/renderer/src/pages/agents/idePanelHost.ts` | 追加 dep 注入 | ✅ 首选 | 或与新 hook 二选一 |
| A2 | `src/renderer/src/hooks/useEurekaRevealProtocol.ts` | 新增 | ⬜ 二选一 | 替代 A1 |
| A3 | `src/renderer/src/init.ts` | 追加 init 行 | ⬜ 条件 | 仅在 A2 采用服务式初始化时 |
| A4 | `src/main/services/ProtocolClient.ts` | 追加 case/注册 | ⬜ 条件 | 仅 `eureka://` 或主进程裁决时 |
| A5 | `src/main/index.ts` | 追加 scheme 匹配 | ⬜ 条件 | 仅 `eureka://` scheme |
| A6 | `src/preload/index.ts` | 追加 IPC 面 | ⬜ 条件 | 仅专用通道时 |
| A7 | `packages/shared/IpcChannel.ts` | 追加枚举 | ⬜ 条件 | 仅专用通道时 |

**P1.9 申请 token（按推荐最小集）：**

| # | cherry 文件（相对 `cherry-studio-v1.9/`） | 改动 | 是否最小集 | 备注 |
|---|---|---|---|---|
| B1 | `src/main/services/EurekaTuiLauncher.ts` | 新增 | ✅ | 或与 B10 二选一 |
| B2 | `src/main/ipc.ts` | 追加注册 | ✅ | |
| B3 | `packages/shared/IpcChannel.ts` | 追加枚举 | ✅ | 与 A7 共享文件 |
| B4 | `src/preload/index.ts` | 追加命名空间 | ✅ | 与 A6 共享文件 |
| B5 | `src/renderer/src/pages/agents/components/LaunchTuiButton.tsx` | 新增 | ✅ | |
| B6 | `src/renderer/src/pages/agents/AgentNavbar.tsx` | 追加挂载 | ✅ | |
| B7 | `src/renderer/src/pages/agents/components/eurekaSpawnLatch.ts` | 追加/复用 | ⬜ 条件 | 共享 latch 才需 |
| B8 | `src/main/services/idepanel/humanTerminalService.ts` | 追加自定义命令 | ⬜ 条件 | **安全敏感**，仅 PTY 嵌 TUI 口径 |
| B9 | `src/main/index.ts` | 追加清理钩子 | ⬜ 条件 | 与 A5 共享文件 |
| B10 | `src/main/services/EurekaInstanceLauncher.ts` | 修改扩展 | ⬜ 二选一 | **高回归**，替代 B1 |

### 4.2 授权与阻塞语义

- **逐文件 token**：上述每个 `A*/B*` 须人类 [V3] 逐一批准；**未批准的文件一律不改**。
- **共享文件错峰**：`IpcChannel.ts`（A7/B3）、`preload/index.ts`（A6/B4）、`main/index.ts`（A5/B9）被 P1.8/P1.9 双方命中 —— topology §六「cherry dev 错峰」⇒ **同一文件不得由 P1.8/P1.9 并行修改**，须串行/单写。
- **未授权后果**：P1.8/P1.9 保持 `未闭合`（spec 风险表「cherry token 未批 → P1.8/P1.9 阻塞，其余照常」；spec §十一「回退 dev 直接跑」）。
- **授权不替代闸门**：即使人类口头/指令授权，落盘前仍须经 s0401 写前闸门判定路径归类（AGENTS §4.5 / rules-0 §四-10 精神）。
- **禁止**：以"同类文件""同目录""只改一行"外推授权；不得改未列名文件。

---

## 五、禁改区 / 越界风险（明确不碰）

| 对象 | 依据 | 处理 |
|---|---|---|
| `src/main/services/agents/services/EurekaAgentService.ts` | spec J5 明列 F702 面 | **禁写**，非候选 |
| `src/main/services/OpenCodeKernelManager.ts` | spec J5 明列 F702 面 | **禁写**，非候选 |
| `session/**` / `u0_http_bridge.py` / `u0_kernel_adapter.py` / `builtin_tools.py` / `u0_capability_ledger.py` / `u0_subagent_batch.py` / `u0_task_subagent_synthesizer.py` / f29 文件 | spec J5 | 禁写（且非 cherry） |
| `CodeToolsService spawn run()` | 任务点名"禁改区示例" | **未在 cherry-v1.9 定位到该服务**（见 §六 U4）；若指 opencode 核 `packages/core/src/tool/**` 或其它仓，按对应禁改规则，本提案不含 |
| `public/**` | rules-0 §四-10 / rules-4 | 禁直改，须 s0601 |
| `cherry-studio-v1.9/**` 本体 | 本次任务 = 只读调研 | **一律不写**；提案仅列候选 |

---

## 六、未验证 / 未定位清单（诚实边界）

| # | 项 | 状态 | 需要确认 |
|---|---|---|---|
| U1 | **深链 scheme 口径**：spec §六文案 `eureka://reveal`，但仓内实际注册的是 `eurekaagent://`（`ProtocolClient.ts:15`） | **未定**（文案 vs 实现冲突） | 人类/主线程裁定：沿用 `eurekaagent://`（0 改协议）还是新增 `eureka://`（改 ProtocolClient + index.ts）。这直接决定 A4/A5 是否需要 token |
| U2 | TUI 深链**产生方式**：TUI 在终端里点击 `eureka://...` 由 OS 唤起 GUI？还是 TUI 经桥/后端口让 GUI 运行时收？ | **未定位** | 取决 P1.8 设计；若是"OS 唤起"，走 §1.1 协议链；若是"运行时注入 renderer"，可能不经 ProtocolClient，改走 IPC 通道（A6/A7） |
| U3 | **P1.9"多标签"语义**：(a) TUI 自身多桥连接标签 / (b) GUI 内 PTY 标签嵌 TUI / (c) 多个独立 TUI 窗口 | **未定位** | 三选一决定是否需要 B8（PTY 改，安全敏感）与模块8 写入；若 (a)/(c) 则 cherry PTY 0 改 |
| U4 | `CodeToolsService spawn run()` 位置 | **未定位** | cherry-v1.9 内仅见 `codeTools` 枚举（`packages/shared/config/constant.ts:215`）与 `CodeToolsRunResult`（`types.ts:7`），**未见该 Service**；可能在 opencode 核或另稿。请主线程/人类指明，以免误判禁改面 |
| U5 | `EurekaTuiLauncher` 的 **spawned 令牌**传递细节（`--surface-parent`）与 TUI 二进制路径解析 | **未验证** | 依赖 P1.4（SurfaceMode 不可伪造）+ 模块16 二进制产物路径；本提案只列 cherry 侧挂点，不预设模块16 实现 |
| U6 | TUI 二进制**就绪判定**（现 `awaitReady` 只认 vite/api 口 + `runtime_ports_*.json`） | **未验证** | TUI 是终端进程，非 dev 栈；需新的就绪判据（如探测 bridge 连通 / 进程存活），不在 cherry 现成能力内 |
| U7 | renderer 是否已在**非 AgentChat 页面**初始化 `idePanelHost`（导致 reveal 订阅挂载范围） | **未验证** | 仅读到 `idePanelHost.ts:64` 模块顶层 `ensureIdePanelHost()`；实际 import 链（AgentChat/blackboxHost）未逐一追踪 |

---

## 七、推荐结论（给组级 lead / 主线程）

1. **P1.8 走"最小 cherry 写面"**：优先"复用 `eurekaagent://reveal` + 在 `idePanelHost.ts` 注入协议订阅 dep"，把 reveal 逻辑留模块8 → **cherry 仅 1 个文件**（A1）。若人类坚持 `eureka://`，则追加 A4/A5，总 3 个文件。
2. **P1.9 走"新 launcher"隔离回归**：新增 `EurekaTuiLauncher.ts`（B1）+ ipc 注册（B2）+ channel（B3）+ preload（B4）+ UI（B5/B6）→ **cherry 6 个文件**；**不碰** `EurekaInstanceLauncher.ts`（B10 高回归）与 `EurekaAgentService.ts`/`OpenCodeKernelManager.ts`（J5 禁写）。
3. **"多标签"先请人类裁 U3**：若选 (b) PTY 嵌 TUI，则 B8（`humanTerminalService.ts`）是**安全敏感面**，须单独显式授权并限二进制白名单。
4. **共享文件错峰**：`IpcChannel.ts` / `preload/index.ts` / `main/index.ts` 由 P1.8↔P1.9 串行，禁并行同改。
5. **全部提交 [V3] 逐文件 token**；未批则 P1.8/P1.9 = `未闭合`，其余点不受阻（spec 已明示）。

---

## 八、自检（元纪律 · 只读确认）

- **G0 元纪律**：本叶已显式加载 `G0-zero-mask-meta-discipline-ritual`（叶级自查）；闭合 = 单产物提案文档；调研跨多源但为单一交付，无独立子闭合 → 叶保持，不升中层（规模可由组级 lead 再分）。
- **只读确认**：本次**未写、未改任何 `cherry-studio-v1.9/**` 文件**；未写 `public/**`、`.eureka/**`、其他 modules、`current-note.md`；未 git；未启停共享核/桥；未按进程名清场。
- **唯一产物**：`test_reports/f42/phase1/_GROUP/cherry_write_surface_proposal.md`。
- **证据可复算**：§一 全部给出相对路径 + 行号/符号，可直接 read/grep 复核。
- **诚实边界**：§六 明列 7 项未定位/未验证，不冒充实测。
