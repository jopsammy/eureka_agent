# f42-tui-terminal-window —— 结构面（topology.md）

> 任务四锚之结构面：工作图 / 点级矩阵 / 冲突图 / 独立集 / 委派 / 调度。
> 状态：**draft**。

---

## 一、工作图总览

```text
主线程（group lead）
  │
  ├─ [P] 叶-M 主进程（EurekaTuiLauncher + preload）        ── 写面：launcher / preload（+可选 ipc）
  ├─ [P] 叶-R 渲染入口（html + xterm 胶水 + 按钮 + vite）    ── 写面：tuiTerminal.* / LaunchTuiButton / eurekaTuiLaunch / vite.config
  ├─ [P] 叶-P 打包（before-pack + electron-builder）        ── 写面：before-pack.js / electron-builder.yml
  │
  └─ 叶-V 独立验证（实现后，串行于 M/R/P 之后）             ── 只读 + 跑门（typecheck/build/产物断言）
```

**批次**：

| 批次 | 成员 | 并行性 | 说明 |
|---|---|---|---|
| T0 | 叶-M ∥ 叶-R ∥ 叶-P | **跨叶 [P]** | 写面文件级互斥，无共享文件 |
| T1 | 叶-V | 串行（依赖 T0 全部落盘） | 独立验证者 ≠ 实现者；不预告知结论 |

## 二、冲突图（写面隔离）

| 叶 | 写面 | 与他叶交叠 |
|---|---|---|
| 叶-M | `EurekaTuiLauncher.ts`、`preload/index.ts`（+`ipc.ts` 仅必要时） | 无 |
| 叶-R | `tuiTerminal.html`、`src/renderer/src/tuiTerminal/**`、`LaunchTuiButton.tsx`、`eurekaTuiLaunch.ts`、`electron.vite.config.ts` | 无 |
| 叶-P | `scripts/before-pack.js`、`electron-builder.yml` | 无 |
| 叶-V | 只读 + `test_reports/f42-tui-terminal-window/**` | 无（只写证据目录） |

→ 三实现叶**文件级独立集**，可全并行；验证叶只读 + 证据写，串行于其后。

## 三、点级矩阵（七列）

| 叶 | 交付物 | 装置 | 依赖 | 消费者 | 成本/窗口 | 独立闭合判据 |
|---|---|---|---|---|---|---|
| 叶-M | node-pty+BrowserWindow 版 launcher + preload 四方法 | 无（单测 mock） | 无（契约见 spec §四） | 叶-R（renderer 调 api）、叶-V | M（1 会话） | FC1/FC2/FC8 |
| 叶-R | tuiTerminal 入口 + 按钮门控 + vite input/alias | 无（构建） | spec §四契约（preload 类型由叶-M 提供） | 主进程 loadFile、叶-V | M | FC3/FC4/FC6 |
| 叶-P | before-pack 暂存 + builder extraResources | electron-builder（构建门） | 二进制源 `modules/模块16_TUI终端面/target/release` | 安装版运行时 | S/M | FC5/FC7 |
| 叶-V | 验证报告 + 证据 | typecheck/build/产物断言 | 叶-M/R/P 全落盘 | 主线程闭合 | M（≤5min/跑，超时如实登记） | 全部 FC 复核 |

## 四、委派契约（每叶七项，摘要；完整见 tasks.md 台账）

- **叶-M**：角色=实现叶；边界=只写 launcher/preload；交付=重构 launcher + preload 四方法；消费者=叶-R/运行时；验收=FC1/FC2/FC8 + 单测；回退=sha256 快照；依赖=spec §四契约；成本=M。
- **叶-R**：角色=实现叶；边界=只写渲染面 + vite.config；交付=html+胶水+按钮门控+vite input/alias；消费者=主进程 loadFile/运行时；验收=FC3/FC4/FC6；回退=sha256；依赖=spec §四契约；成本=M。
- **叶-P**：角色=实现叶；边界=只写打包两文件；交付=暂存+fail-loud+extraResources；消费者=安装版运行时；验收=FC5/FC7；回退=sha256；依赖=二进制源路径；成本=S/M。
- **叶-V**：角色=独立验证叶；边界=只读 + 证据目录；交付=验证报告；消费者=主线程；验收=全部 FC 复核（红先证 + typecheck + build + 产物）；回退=不适用（只读）；依赖=三叶落盘；成本=M。

## 五、调度与回退

- **T0 并行**：三实现叶同时拉起（资源门：avail≥6144MB，实测 14.9GB 通过）。
- **T1**：叶-V 在三叶全返回后拉起；独立验证者不接收实现者的"结论"，只接收交付物路径与契约，自行复核。
- **回退**：任叶失败 → 回到该叶 sha256 快照，主线程决定重派/自修；不改他叶写面。
- **动态复核点**：批次开始/结束、叶返回、验证发现失败时，显式回答「拓扑是否仍最优」。
