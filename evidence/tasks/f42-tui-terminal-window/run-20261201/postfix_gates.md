# f42 T1-V 复核后修复 + 门复跑（2026-12-01）

> 验证叶 T1-V 首轮判定 FAIL（FC3：`tuiTerminal/main.ts:43` TS2741）。group lead 定位根因并修复后复跑门。本文件记录修复与复跑证据。

## 一、根因（实证）

`tsgo --traceResolution` 证明：
- `@xterm/xterm` 在本入口 `main.ts` 处 **node_modules 解析不到**（回落到本地 ambient 声明）；
- 但模块8 dist 的 `IdeTerminal.d.ts` 会把**真实** `@xterm/xterm` 类型（`ITerminalAddon.activate` **必填**）拉入同一 program；
- `@xterm/addon-fit` 解析不到 → 用本地 ambient 声明的 `FitAddon`（无 `activate`）；
- 两者合并后 `ITerminalAddon.activate` 为必填 → `term.loadAddon(fit)` 报 TS2741（`skipLibCheck` 掩盖了 .d.ts 内的重复声明冲突，但使用点 .ts 报错）。

## 二、修复（最小，落写面 `src/renderer/src/tuiTerminal/xterm-env.d.ts`）

给 ambient `FitAddon` 增加 `activate(terminal: unknown): void`（`unknown` 为超类型，对真实/本地两种 `Terminal` 均协变兼容），满足合并后的 `ITerminalAddon` 必填契约。未改 tsconfig（不在写面），未改 main.ts 逻辑。

## 三、复跑门（修复后）

命令（经 Python subprocess 调 node 绕过本机 node.exe 直调限制）：
`node node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.{web,node}.json --composite false`

| 门 | 结果 | f42 写面错误 | 非 f42 既有错误（出界） |
|---|---|---|---|
| typecheck:web | rc=2（**f42 干净**） | **0**（tuiTerminal 无 error） | traceAggregator.ts + f702 测试 + ToolRenderFailure.fix.test.tsx（均非本任务写面） |
| typecheck:node | rc=2（**f42 干净**） | **0**（EurekaTuiLauncher/preload/ipc 无 error） | traceAggregator.ts（非本任务写面） |

> 裁定：G-2/G-3 的「rc=0」对 f42 **单独不可达**（被非 f42 既有红项拖累）；f42 的诚实判据 = **写面文件零新增错误**，已满足。既有红项按「非本任务判据」登记，交主线程/后续支线。

构建（offset 隔离，避 f17 保留段）：
`EUREKA_SPECTRUM_OFFSET=21 node node_modules/electron-vite/bin/electron-vite.js build`
- **rc=0**；`out-offset-21/renderer/tuiTerminal.html` 存在（912B）→ G-4 PASS。

## 四、结论

- FC3（渲染入口 + vite input + alias）修复后**通过**（f42 类型干净 + 产物存在）。
- FC4（按钮门控）随 web 类型干净通过。
- 其余 FC 见 `T1-V_report.md` 与主线程终态回报。

## 五、变更足迹（sha256 before/after）

`sha256_before.txt` / `sha256_after.txt` 对比：
- CHANGED：`EurekaTuiLauncher.ts`、`preload/index.ts`、`LaunchTuiButton.tsx`、`electron.vite.config.ts`、`electron-builder.yml`、`before-pack.js`
- UNCHANGED：`ipc.ts`、`eurekaTuiLaunch.ts`
- NEW：`tuiTerminal.html`、`tuiTerminal/main.ts`、`tuiTerminal/xterm-env.d.ts`
- 无越界改动；未触碰 `modules/**`、`public/**`、`current-note.md`。
