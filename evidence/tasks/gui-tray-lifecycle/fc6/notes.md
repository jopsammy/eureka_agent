# f48 FC6 · C3 精确停止入口能力证据

- **FC**：FC6（单实例彻底退出：共享核/桥/guardian/HSG/AEP + Electron 全停，端口全释放）
- **承载点**：C3（C1/C2/C3/C4 联合承载；本目录只记 C3 侧能力）
- **时间**：2026-12-04 17:37:31
- **三值状态**：`未闭合`

> 说明：FC6 的完整判据是**退出前后 PID/端口快照按「实际使用」集合清空**（live，需 C2/C4 集成 + VB-Live 批次）。本目录记录的是 C3 为 FC6 提供的**精确停止入口能力**及其单测/静态证据，不等于 FC6 已闭合。

## 一、C3 对 FC6 的贡献

1. `start_dev.py --stop --exclude-pid <Electron PID>`：本实例精确停止自有栈，且**不杀发起退出的 Electron**（及其自身子树），避免退出编排杀到自身（`topology §六(d)` 第 1 条）。
2. 三 standalone `--stop`（精确单 PID）：
   - `u0_kernel_standalone.py:283` → `kernel_guardian.stop_flow`（guard + kernel）
   - `u0_bridge_standalone.py:1487` → `stop_flow`（guard + bridge + b7 worker）
   - `f34_eureka_guard_standalone.py:784` → `stop()`（supervisor + guard）
   对应 `topology §六(d)` 第 3 条「单实例共享面清理」与第 2 条「SI 独占面」。

## 二、证据

| 项 | 路径 |
|---|---|
| 正向测试（GREEN，exit 0，24 passed / 2 skipped） | `fc6/GREEN.log`（副本，主 `fc13/GREEN.log`） |
| 红先证（RED，exit 1，2 failed 反事实） | `fc6/RED.log`（副本，主 `fc13/RED.log`） |
| 详细核实（P2/P3/P4 file:line + 缺口判定） | `fc13/notes.md` §二 |
| 结构化结果 | `fc6/result.json` / `fc13/result.json` |

## 三、未闭合 / 阻塞

- **未闭合**：FC6 live 快照（需 C2/C4 集成 + VB-Live）。
- **阻塞**：无（`--exclude-pid` 已落地）；`opencode 4096` 共享核精确停止入口（KernelManager.disposeOwned）待执行期核实，缺口则 BLOCKED（`topology §六(d)` 第 5 条）。
