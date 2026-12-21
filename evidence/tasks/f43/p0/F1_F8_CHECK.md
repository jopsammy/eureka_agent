# f43 P0 · F1–F8 事实核对（file:line + 三值）

> 指导文档 §2 事实基线逐条复核。三值：`已证实` / `已证伪` / `当前不可判定`。
> P0 新变化：新增 `--target chatbox`（opt-in，默认 full），故 F4/F7 补充现状。

| # | 指导文档事实 | 核对证据（file:line） | 三值 | 纠正 / 补充 |
|---|---|---|---|---|
| **F1** | 左上角按钮链：`useMadokaMode.enter` → `useEurekaEngage.engage`（Git Bash → kernel.ensureReady → API Server → 模型 → agent → 激活） | `cherry-studio-v1.9/src/renderer/src/hooks/useMadokaMode.ts:21,52-71`（`useEurekaEngage` 引入、`enter`）；`useEurekaEngage.ts:2-6`（engage 语义：ensureReady→API→模型→agent→激活） | **已证实** | 无 |
| **F2** | prokaryon 下 `kernel.ensureReady()` 是 skip 门，不 spawn/attach/探测 | `src/main/services/OpenCodeKernelManager.ts:334`（`if resolveKernelBackend()==='prokaryon' return this.skipForProkaryonBackend('ensureReady')`）；`:367`；另 `:588/663` | **已证实** | 无 |
| **F3** | 桥不在 engage 链；dev 主进程不代管桥（`if (app.isPackaged)`）；dev 桥由 `start_dev.py` 起 | `src/main/index.ts:249-250`（`if (app.isPackaged) bridgeProcessManager.ensureReadyAndWait`）；`BridgeProcessManager.ts:28-32,55-56,73-83`；`start_dev.py` chatbox 前 `ensure_bridge_standalone(env,...)`（当前 ~`:5385`） | **已证实** | dev 桥现默认 `standalone-attach`（A′ W2），非栈内 supervisor；P0 chatbox 目标**不起桥** |
| **F4** | `start_dev.py` 无条件先起 kernel → bridge → dev；HSG 在 dev 之后 | `start_dev.py:_startup_and_wait`：`kernel` emit ~`:5203`、`ensure_bridge_standalone` ~`:5385`、dev spawn `subprocess.Popen([NODE, electron_vite,'dev'])` | **已证实（full 默认）** | **P0 新增 opt-in**：`--target chatbox` 跳过 kernel/bridge/HSG/CUI，只起 dev；默认 `full` 行为不变 |
| **F5** | 产品默认 `madokaEnabled=false`（chatbox）；chatbox 走 provider 直连 | `src/renderer/src/store/settings.ts:364` `madokaEnabled: false` | **已证实** | 无 |
| **F6** | 现有 warm/cold 是「chatbox shell + eureka 全栈」混合数，未拆两段 | `test_reports/f43/speed/BASELINE.md`、`baseline_warm*.jsonl` / `baseline_cold*.jsonl`（wall=launcher→renderer_interactive 全栈） | **已证实** | P0 新增 Step 1（launcher→chatbox_ready）独立口径 |
| **F7** | 打包运行时是否含 Python/kernel/bridge 模块：未审计 | `electron-builder.yml:99-119`（extraResources 无 Python/modules/sidecar/f44）；`BridgeProcessManager.ts:32,73-83`；`portSpectrum.ts:67-75,647-652` | **已审计 → `blocked`**（原「当前不可判定」已判定） | 逐项缺口见 `F7_AUDIT.md`；packaged prewarm 只能报 blocked |
| **F8** | 点击视觉转场约 3.15s（900+1200+1050） | `useMadokaMode.ts:24`（`MADOKA_MIN_BREATH_MS=1200`）、`:26`（`ARCS_ENTERED_MS=900`）、`:28`（`ARRIVE_SETTLE_MS=1050`）；合计 3150ms | **已证实** | 指导文档要求「3.15s 从 ready 起算」属 P4，本 P0 不改 |

## 补充（P0 实测修正）

- **Step 1 实测（chatbox-only，dev-default，n=2）**：launcher→`chatbox_ready` = **82.4s / 107.1s**（raw；n<9，统计判 `UNDECIDABLE`）。
  说明：chatbox_ready 时间由**渲染层真实首屏**主导（honest probe），与 kernel/bridge 无关；拆分未带来 ≤20s 达标（目标 P5 另论）。
- **F4 三值边界**：`--target chatbox` 仅为 opt-in；未传 `--target` 且无 `EUREKA_TARGET` 时解析 `full`（默认行为不变，`start_dev.py:resolve_target`）。
