# f42-tui-terminal-window · T1-V 独立验证报告

> 角色：独立验证叶 T1-V（非实现者；只读源码 + 跑门 + 写证据，未改任何源/配置/锚点）。
> run 目录：`D:\eureka_agent\test_reports\f42-tui-terminal-window\run-20261201\`（唯一）。
> 判定值：`PASS / FAIL / BLOCKED / UNDECIDABLE`（未压扁）。
> G0 召回：多文件、多门、需独立判断；"通过"均附可复现证据。

---

## V1 独立源码对抗审查（逐项）

| # | 判据 | 结论 | 证据（文件:行） |
|---|---|---|---|
| 1 | launcher 用 node-pty（createRequire + @homebridge），不再 child_process.spawn 起 TUI | **PASS** | `EurekaTuiLauncher.ts:40-41`（`import { createRequire } from 'node:module'`）、`:51`（`createRequire(import.meta.url)`）、`:162-167`（`require_('@homebridge/node-pty-prebuilt-multiarch')` → `nodePty.spawn`）；grep 无 `node:child_process`/`child_process` import；`package.json` deps `@homebridge/node-pty-prebuilt-multiarch@0.14.1` |
| 2 | 双向接线（onData→data / input·resize→PTY / closed→杀 PTY / exit→exit）+ sender 校验 | **PASS** | onData `:418-420` → send data `:455`；input `:537-547` + `ipcMain.on` `:595-597`；resize `:550-566` + `:598-600`；closed→teardown `:414-416` → `pty.kill()` `:480-487`；exit `:422-424` → `:458-471`（send exit `:466`）；sender 校验 `:540`、`:553`（`event.sender !== session.window.webContents`） |
| 3 | 输出合批（coalesce 定时器）+ 未加载缓冲（did-finish-load flush） | **PASS** | `OUTPUT_COALESCE_MS=12` `:122`；`scheduleFlush` `:434-442`（setTimeout+unref）；`flushOutput` `:444-456`；did-finish-load flush `:408-412`；未加载只缓冲 `:427-432`/`:449` |
| 4 | 二进制路径 packaged/dev 双分支；prod 用 process.resourcesPath | **PASS** | `binaryPath()` `:246-253`（packaged→`path.join(process.resourcesPath,'eureka-tui',fileName)`；dev→`path.join(root(), ...TUI_BINARY_REL)`） |
| 5 | main 与 preload 7 通道字面量逐字一致（脚本举证） | **PASS** | V2 脚本 GREEN rc=0：main_set == preload_set == getInfo.channels == 契约 7 元集合（见 `V2_green.txt`） |
| 6 | preload eurekaTui 四新增方法签名 + getInfo.channels 含 7 键 | **PASS** | `index.ts:1242`（`input:(data:string):void`）、`:1244`（`resize:(cols,rows):void`）、`:1246-1250`（`onData(cb):()=>void`）、`:1252-1256`（`onExit(cb):()=>void`）；`getInfo.channels` `:1213-1235`（7 键，V2 脚本断言键集=7） |
| 7 | 渲染入口 main.ts 接线 + 全可选链；html script src + #terminal | **PASS** | `main.ts:57`（`api?.onData?.(`）、`:58`（`onExit?.`）、`:61`（`input?.`）、`:64`（`resize?.`）；`tuiTerminal.html:26`（`<script ... src="/src/tuiTerminal/main.ts">`）、`:25`（`<div id="terminal">`） |
| 8 | vite renderer input.tuiTerminal + @xterm/addon-fit alias→模块8；@xterm/xterm 仍在 | **PASS** | `electron.vite.config.ts:253`（`tuiTerminal: resolve(...tuiTerminal.html)`）、`:190`（`'@xterm/addon-fit': resolve('../modules/模块8_IDE协同面/node_modules/@xterm/addon-fit')`）、`:187`（`'@xterm/xterm': ...` 仍在）；模块8 两包均存在 |
| 9 | LaunchTuiButton 门控 `!(dev \|\| import.meta.env.PROD)`；不再 `if(!dev) return null` | **PASS** | `LaunchTuiButton.tsx:54`（`if (!(dev || import.meta.env.PROD)) return null`）；全文无 `if(!dev) return null` |
| 10 | before-pack 源两级 `..` / 目标 resources/eureka-tui / 缺则 throw；builder extraResources + files 排除 | **PASS** | `before-pack.js:98-107`（`path.join(__dirname,'..','..','modules','模块16_TUI终端面',...)` 两级 `..`→repo 根）、`:114`（`path.join(__dirname,'..','resources','eureka-tui')`）、`:108-112`（缺则 `throw` fail-loud）；`electron-builder.yml:118-119`（`from: resources/eureka-tui / to: eureka-tui`）、`:72`（`!resources/eureka-tui/**`） |
| 11 | 零外部依赖：无 shell.openExternal / wt / 系统终端调用 | **PASS** | grep f42 四文件（launcher/main.ts/LaunchTuiButton/eurekaTuiLaunch）对 `openExternal\|wt\.exe\|wt\|powershell\|cmd\.exe\|WindowsTerminal\|gnome-terminal\|xterm -e` = 0 命中 |
| 12 | 未改 module16（`git status --porcelain -- modules/` 空） | **UNDECIDABLE** | 命令返回 `?? modules/`（非空）。根因：整仓未跟踪——`git ls-files -- modules/` = 0 行，`git status --porcelain` 全树皆 `??`。**git 无基线，无法证"未改"**。旁证（非判据）：`modules/模块16_TUI终端面/src` mtime `2026-11-27 17:09` < f42 实现日 `2026-12-01`；release 二进制 `eureka-tui.exe` sha256 `A02E1FC3…4A07B35` 存在但无改前哈希可对。→ 交主线程/人类裁定（G-5 无法由 git 满足） |

---

## V2 红先证（两跑制）

脚本：`run-20261201\verify_channels.py`（自包含；读 main `EUREKA_TUI_CHANNELS` / preload 全文字面量 / preload `getInfo.channels` 块，三者均须等于契约 7 元集合）。

| 跑 | 命令 | rc | 结果 |
|---|---|---|---|
| GREEN | `python verify_channels.py green` | **0** | `PASS: main / preload / getInfo.channels match contract` |
| RED | `python verify_channels.py red` | **1** | `AssertionError: main_set != expected_lits`（Traceback 记录于 `V2_red.txt`） |

- **RED 反事实**：期望集合故意删去 `eureka-tui:exit`（`expected_lits = CONTRACT - {exit}`），断言 `main_set == expected` 失败 → 证明判据非恒真。
- 证据：`V2_green.txt`（含 4 集合打印 + `EXIT_CODE=0`）、`V2_red.txt`（含断言栈 + `EXIT_CODE=1`）。
- 实测三处集合均 = 7 元：`{preview,spawn,kill,input,resize,data,exit}`。

---

## V3 静态门（typecheck）

| 门 | 命令 | rc | 关键错误 | 与本任务关系 |
|---|---|---|---|---|
| typecheck:node | `npm run typecheck:node`（tsconfig.node.json） | **2 (FAIL)** | `src/main/services/idepanel/traceAggregator.ts(308,11): TS2322 Type '"glob"' not assignable to '"bash"\|"edit"\|"fs"\|"write"'` | **非 f42 写面**（mtime 2026-11-30，早于 f42）；grep 无 f42 文件报错。但 G-2 字面 rc≠0 |
| typecheck:web | `npm run typecheck:web`（tsconfig.web.json） | **2 (FAIL)** | ① **`src/renderer/src/tuiTerminal/main.ts(43,18): TS2741 Property 'activate' is missing in type 'FitAddon' but required in type 'ITerminalAddon'`（f42 真缺陷）**；② `traceAggregator.ts:308`（非 f42）；③ 三个 `*.f702.test.tsx` 报错（非 f42，mtime 11/27） | ① = **FC3/FC4 硬门 G-3 失败**（f42 生产渲染入口） |

证据：`V3_typecheck_node.txt`、`V3_typecheck_web.txt`（均含 `EXIT_CODE=2`）。
**f42 缺陷根因（只读判断）**：本地环境声明 `xterm-env.d.ts` 的 `FitAddon` 类未声明 `activate`，而 tsc 解析到的 `ITerminalAddon.activate` 为必填（模块8 真实 `@xterm/xterm/typings/xterm.d.ts:1312` `activate(terminal: Terminal): void;`）→ `term.loadAddon(fit)`（`main.ts:43`）类型不兼容。修复须在 f42 写面内（补 `activate` 或调整 `loadAddon` 入参），属实现叶责任。
**重要**：即使修好 ①，typecheck:web 仍因 ②③ 等**既有非 f42 错误** rc≠0 → G-3「rc=0」当前对 f42 单独不可达，需主线程裁定门口径（是否剔除既有红项）。

---

## V4 构建门（offset 隔离，300s 墙）

- 命令：`EUREKA_SPECTRUM_OFFSET=21` + `node node_modules/electron-vite/bin/electron-vite.js build`（Python subprocess，`creationflags=0x08000000` 无窗，`timeout=290s`）。脚本 `run_build.py`。
- 资源门：构建前 avail ≈ 14157MB（≥6144）。
- **rc = 0（PASS）**，`built in 14.22s`（未触 290s 墙）。证据 `V4_build.txt`（`EXIT_CODE=0`）。
- 产物断言：`out-offset-21/renderer/tuiTerminal.html` **存在**（912 bytes，mtime `2026-12-01T15:34:07`；构建前为 `ABSENT`，故为本次新产物）→ G-4 PASS。
- 暂存源只读核对：`D:\eureka_agent\modules\模块16_TUI终端面\target\release\eureka-tui.exe` **存在**（未跑 before-pack，避免副作用）；`resources/eureka-tui/eureka-tui.exe` 不存在 = 预期（build 不触发 before-pack）。
- 说明：vite 用 esbuild/swc 剥类型，故 typecheck 红（V3）**不阻断** build——两门相互独立。

---

## V5 dev 真窗 smoke

- 探测 CDP：`127.0.0.1:9333/9334/9335/9354` 全部 **closed**；`test_reports/runtime_ports*.json` 无文件。
- **结论：`BLOCKED(无现成实例)`** —— 遵守 §4.15，未新起 dev/核/桥。dev 真窗 DOM（含 xterm）验证 = 人类活测残余（spec R4）。

---

## 缺陷清单（按严重度）

| 级别 | 缺陷 | 证据 | 归类 |
|---|---|---|---|
| **高（FC 失败）** | `tuiTerminal/main.ts:43` 类型错误 `FitAddon` 缺 `activate`，typecheck:web rc=2 → G-3 红，FC3 不闭合（FC4 因共享 G-3 亦不能宣称闭合） | `V3_typecheck_web.txt:11`；`xterm-env.d.ts:55-60`；模块8 `xterm.d.ts:1312` | **FC 失败（f42 写面内，须实现叶修）** |
| 中（门口径） | typecheck:node/web 含**非 f42 既有错误**（`traceAggregator.ts:308`、3×`f702.test`），使 G-2/G-3「rc=0」对 f42 单独不可达 | `V3_typecheck_node.txt:5`、`V3_typecheck_web.txt:5,7-10`；mtime 11/27–11/30 | **非本任务判据（out-of-scope）**，但阻塞字面门 → 交主线程裁定 |
| 低（不可判定） | 无法用 git 证 module16 未改（整仓未跟踪，`?? modules/`，`ls-files`=0） | `git status --porcelain -- modules/` = `?? modules/` | **UNDECIDABLE（残余，交人类裁定 G-5）** |
| 残余 | 真实安装版人类活测 / dev 真窗 smoke 未做（无现成实例；打包终验机器不可替代） | V5 BLOCKED；spec R3/R4 | **人类活测残余** |

**明确区分**：
- **FC 失败** = FC3（typecheck:web 在 f42 渲染入口报错）。
- **残余/不可判定** = V1.12（module16 未改无法由 git 证）、V5（dev smoke 无实例）、V3 的非 f42 既有红项（out-of-scope，但阻塞字面门）。
- **非本任务判据** = traceAggregator / f702 test 的既有错误（早于 f42 落盘，非 f42 引入）。

---

## 总体判定：**FAIL**

覆盖的 FC：
- **FC1**（node-pty+BrowserWindow+双向接线+prod/dev 路径）：源读 **PASS**；但 G-2 typecheck:node rc=2（非 f42 错误）→ 字面门红，**不能宣称闭合（UNDECIDABLE@gate）**。
- **FC2**（preload 四方法+通道一致）：源读 + V2 GREEN **PASS**；同受 G-2 影响。
- **FC3**（tuiTerminal 入口+胶水+vite input/alias）：G-4 产物 **PASS**，但 **G-3 typecheck:web 红（f42 真错误）→ FAIL**。
- **FC4**（按钮去 dev-only 门控）：源读 **PASS**；G-3 红（错误在 FC3 文件，非 FC4 文件）→ **UNDECIDABLE@gate**。
- **FC5**（before-pack+builder）：源读 **PASS**（未跑 before-pack）。
- **FC6**（零外部依赖）：源读 **PASS**。
- **FC7**（跨平台后缀/前置文档）：源读 **PASS**。
- **FC8**（module16 零改动 + 合批）：合批源读 **PASS**；module16 零改动 **UNDECIDABLE**（git 无基线）。

**理由**：存在一个可复现、位于 f42 写面内的真实类型缺陷（FC3 / G-3），故不可判绿；其余多为源读 PASS，V2/V4 绿。建议：实现叶修 `main.ts:43`/`xterm-env.d.ts` 的 `activate` 声明 → 复跑 typecheck:web（并裁定既有非 f42 红项是否纳入门）→ 再由主线程闭合。
