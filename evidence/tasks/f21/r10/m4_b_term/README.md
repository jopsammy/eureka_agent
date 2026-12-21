# F21 M4-B 人类终端探针证据（Stage 1）

- 批：F21 M4-B（人类终端立案与可行性 · Stage 1）
- 日期：2026-10-08
- 主档：`.trae/documents/20261008_模块8_人类终端立案与可行性.md`
- 环境：Windows / 系统 node v24.18.0（ABI 137）/ cherry Electron 41.2.1（ABI 145）/ 候选包 `@homebridge/node-pty-prebuilt-multiarch@0.14.1`
- scratch 安装位：`%TEMP%\opencode\m4b_pty_probe`（不在工程内；探针结束已清）
- 器械纪律：所有 subprocess 带 `creationflags=0x08000000`（无窗）；node 经 python subprocess；探针进程收尾清理（tree4 残留子进程已 taskkill /T 清理）

## 文件索引

| 文件 | 说明 |
|------|------|
| `probe_smoke.js` | v1 冒烟。`-Command -` 参数错误致 PowerShell 打帮助并退出（反例，保留） |
| `probe_smoke2.js` | v2 全链路：spawn → write `echo marker` → onData → chcp 65001 → kill |
| `probe_runner.py` | 窗口可见性监视（ctypes EnumWindows + IsWindowVisible，150ms 轮询）包 smoke2 |
| `probe_kill3.js` | kill 语义 3 轮量化（spawn→900ms→kill→检查 shell/conhost） |
| `probe_tree4.js` | 分离进程（Start-Process 新 console）× useConptyDll=false/true 两组 |
| `probe_tree5.js` | 同 console 子进程（Start-Process -NoNewWindow）级联杀检查 |
| `probe_abi.js` | node-abi 查询：electron 41.2.1→145 / node 24.18.0→137 |
| `log_runner_smoke2_window.log` | 全链路成功 + 零新可见窗口（win-verdict total_new=0） |
| `log_kill3.log` | kill 后 shell 700ms 内即死 3/3；AttachConsole failed 3/3 |
| `log_tree4.log` | 分离进程 kill 后存活（两模式）；OpenConsole=0 |
| `log_tree5.log` | 同 console 子进程 kill 后 1.8s 内随死（+8.3s 复核仍死） |
| `log_abi.log` | ABI 数据 |
| `log_napi_symbols.log` | N-API 符号扫描（napi 43~52 / v8 0） |
| `package.json` | scratch 环境快照（依赖清单） |

## 关键结论摘要

1. 全链路实锤：spawn（~64-73ms）/ write / onData（ANSI 保真）/ kill 全部成功。
2. 零新可见窗口（ConPTY 默认无窗，EnumWindows 实证期间 0 个新可见顶窗）。
3. kill 语义：shell 本体 5/5 即死；同 console 子进程随死；分离进程存活（Windows 结构语义）。
4. N-API 二进制：pty.node/conpty.node/conpty_console_list.node 均 `napi_` 命中 43~52、`v8::`/`NAN_` 零命中 ⇒ Electron ABI 中立、无需 rebuild。
5. Windows 二进制来源 = 包内 `build/Release/`（prebuilds 无 win32-x64 目录）；`prebuild-loader.js` 缺省直接 require build/Release。
6. 瑕疵：`AttachConsole failed`（kill 时 conpty_console_list_agent，无 console 宿主环境）——影响面收窄（级联降级为 console 关闭语义，实测未留残）；Electron 环境复现性 = Stage 2 首验。
7. conhost 无长期残留（事后逐 PID 复核：探针相关 PID 全 GONE；唯一活体 24308 经 psutil 证实为 opencode 自身 conhost = 测量噪声）。

## 复算提示

- 重跑冒烟：`python probe_runner.py`（工作目录 = scratch；需先 npm 安装候选包）。
- 二进制符号扫描：python 读 `node_modules/@homebridge/node-pty-prebuilt-multiarch/build/Release/*.node`，统计 `napi_` / `v8::` 出现次数。
