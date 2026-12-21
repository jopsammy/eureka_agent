# f42-tui-terminal-window —— 证据面（checklist.md）

> 任务四锚之证据面：闭合判据→独立证据映射 / 双通道 / 硬闸门 / 盲审 / 停手条件。
> 状态：**draft**。

---

## 一、闭合判据 → 证据映射

| FC | 判据 | 独立证据 | 通道 |
|---|---|---|---|
| FC1 | node-pty+BrowserWindow 版 launcher；双向接线；prod/dev 路径；窗口关杀 PTY | 源读 + 单测（mock PTY/window，红先证）+ typecheck:node | A |
| FC2 | preload 四方法 + 通道字面量逐字一致 | 源读一致性断言 + typecheck | A |
| FC3 | tuiTerminal.html + xterm 胶水 + vite input/alias | 构建产物含 `tuiTerminal.html` | A |
| FC4 | 按钮去 dev-only 门控（packaged 恒显示）；eurekaTuiLaunch 语义不变 | 源读 + typecheck:web | A |
| FC5 | before-pack 暂存 + fail-loud；builder extraResources + files 排除 | 源读 + 暂存目录/构建产物 | A |
| FC6 | 零外部依赖（不调 wt/系统终端） | 源读 | A |
| FC7 | 跨平台后缀 + 构建前置文档化 | 变更档 + 源读 | A |
| FC8 | 不改 module16 渲染逻辑；PTY 输出合批 | 源读 + modules 零改动（sha/差异） | A |
| FC9 | node-pty 原生件前提（R）：本机 win32 原生件已补齐（build/Release 5 件）+ `require`/`spawn echo ok` 通过；`before-pack.js` fail-loud 守卫已加（win 5 件 / unix ≥1 prebuild，缺则 throw）；跨平台构建前置文档化 | build/Release 实存 + `require`+spawn 证据 + 守卫红先证两跑 + 源读 | A |

## 二、双通道

- **通道 A（过饱和机械化）**：定向 vitest（launcher 纯函数/接线 mock 单测；eurekaTuiLaunch 既有/新增纯逻辑）+ typecheck node/web + electron-vite build（offset 隔离）产物断言。
- **通道 B（MDLT 机械活测）**：dev 真窗 smoke（有 CDP/remote-debug 则注入/验窗口 DOM 含 xterm；否则如实登记 `BLOCKED`/人类活测残余）。真实安装版人类活测 = 人类终验（机器不可替代）。

## 三、硬闸门

| 闸门 | 判据 | 不过动作 |
|---|---|---|
| G-1 | 改前 sha256 快照已存 | 不开始改 |
| G-2 | typecheck:node rc=0 | 不宣称 FC1/FC2 闭合 |
| G-3 | typecheck:web rc=0 | 不宣称 FC3/FC4 闭合 |
| G-4 | 构建产物含 `tuiTerminal.html` | 不宣称 FC3 闭合 |
| G-5 | 零 module16 改动 | 不宣称 FC8 闭合 |
| G-6 | 红先证两跑（RED 反事实失败 + GREEN 通过） | 判据未证非恒真，不判绿 |
| G-7 | node-pty 原生件齐（win：build/Release 5 件；unix：prebuilds/<os>-<arch>/node.abi*.node ≥1）+ 守卫红先证两跑 | 不宣称 FC9 闭合；不得打包 |

## 四、红先证（两跑制）

- 对新增关键判据（如「spawn 必须经 node-pty 起 PTY」），先跑反事实断言期望 `AssertionError`（RED），再跑正向断言期望通过（GREEN），两跑记录入证据目录。
- **node-pty 原生件守卫（FC9）**：RED = 空桩目录传 `assertNodePtyNative('windows'|'linux','x64',empty)` 均 throw；GREEN = 真实包目录均通过 → `OVERALL PASS`。证据：`test_reports/f42-tui-terminal-window/run-20261201-native/guard_test_result.json`。
- **本机原生件运行时 smoke**：`require` + `spawn cmd /c echo ok` 收到 `ok`、按自身 pid 清理。证据：`.../run-20261201-native/validate_pty_result.json`。

## 五、盲审（独立验证）

- 叶-V 为独立验证者，不接收实现者结论，只接收交付物路径 + 契约，自行复核。
- 结论值：`PASS / FAIL / BLOCKED / UNDECIDABLE`（不得压扁）。

## 六、停手条件（§4.16）

- 单次测试/复跑 ≤5min；超时如实登记（不得硬凑）。
- avail <6144MB / 本进程 RSS >1GB（重载例外除外）→ 停手。
- 无代码级时间墙或未获批超墙 = P0 事故 → 停手上报。
- 按自身 PID 精确清理，不按进程名杀；测试子进程带 windowsHide 无窗旗标。

## 七、证据落点

- run-scoped 唯一目录：`test_reports/f42-tui-terminal-window/<run>/`；禁固定文件名、禁跨 run 覆盖。
- 本项（node-pty 原生件 + 守卫）：`test_reports/f42-tui-terminal-window/run-20261201-native/`（`sha256_before/after`、`prebuild_install.json`、`validate_pty_result.json`、`guard_test_result.json`）。
- 正式执行尽量经 `test_reports/_harness/test_entry_adapter.py`（唯一入口）。
