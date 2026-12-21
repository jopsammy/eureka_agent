# f43 P0 报告 · F7 审计 + 事件契约 v0.1 + chatbox-only Step 1 基线

> 执行：f43 P0 中层组 lead（主线程内联；未通过 task 工具拉起子代理，不编造 actual agent id）。
> 依据：`EXECUTION_GUIDE.md` §10.2（P0 串行先做、不改默认行为）；采纳 `GUIDE_ADOPTION.md`。
> 变更档：`.trae/documents/20261202_模块0_f43P0chatbox基线与F7审计.md`。
> 三值（整体）：**未闭合**（P0 管线成立；Step 1 统计量 n 不足，目标未达）。

## 一、结论摘要

| 项 | 结论 |
|---|---|
| **F7 packaged 运行时** | **`blocked`**（Python / `modules/模块0_核适配层` / `模块i_EurekaProkaryon` / sidecar / f44 runtime 均未随包）；`electron-builder.yml` 未改 |
| **事件契约 v0.1** | 已定义 + 实现 `modules/模块0_核适配层/runtime_events.py`；单测红先证 5/5 PASS |
| **chatbox_ready 埋点** | 复用 `App.tsx` honest first-screen probe（`module-top`）→ dev stdout → `start_dev` → runtime JSONL；不改 MadokaPhase/按钮 |
| **chatbox-only 入口** | `start_dev.py --target chatbox` / `EUREKA_TARGET=chatbox`（opt-in）；默认 `full` 行为不变 |
| **Step 1 基线（launcher→chatbox_ready）** | n=2 PASS：**82.4s / 107.1s**（p50≈94.7s，p95≈107.1s；n<9，统计判 `UNDECIDABLE`，未达 ≤20s） |
| **默认行为** | 不变（无 `--target`/`EUREKA_TARGET` → `full`；chatbox 分支 gated） |
| **回归** | py_compile OK；runtime 单测 5/5；未改 cherry/TS → renderer/HMR N/A |

## 二、F7 打包运行时审计（见 `F7_AUDIT.md`）

逐项缺口（应在包 / 当前 / 缺口）：Python 运行时（缺）· `modules/模块0_核适配层`（缺）· `modules/模块i_EurekaProkaryon`（缺）·
bridge/kernel sidecar 落点（默认依赖仓库根，packaged 不可用）· f44 本地模型 runtime（defer 未随包）。
`electron-builder.yml:99-104` 既有注释已登记「模块树/Python 运行时随包布局未定档，须人类打包批」。
**packaged prewarm 只能 `blocked`**；补齐走 F44 packaging（需人类另立/授权）。

## 三、Step 1 基线（chatbox-only，dev-default）

器械：`test_reports/f43/p0/test_f43_chatbox_step1.py`（代码级 deadline + 心跳；正式经适配器）。
run：`test_reports/f43/p0/_runs/step1_c/`（adapter `PASS 2/2`，total 205.5s，RSS 门 3072 DUT 豁免，approval_ref `f43-P0-step1-DUT-dev-stack-20261202`）。

| 样本 | launcher→chatbox_ready (ms) | status | kernel/bridge | chatbox_ready event | runtime seq |
|---|---|---|---|---|---|
| 01 | **82,355** | ready | `{}` / `{}` | seq=2 | 连续/单 run_id |
| 02 | **107,102** | ready | `{}` / `{}` | seq=2 | 连续/单 run_id |

- **n = 2**（失败 0）。p50 ≈ **94,728 ms**，p95（nearest-rank, n=2）≈ **107,102 ms**；bootstrap CI **N/A（n 太小）**。
- **诚实边界**：n<9/21，**统计量判 `UNDECIDABLE`**；且环境与 S3/S4/S5 同源（共享核/内容量/渲染首屏）。
- **关键发现**：chatbox_ready 由**渲染层真实首屏**主导（~82–107s），**不是** kernel/bridge 时间；仅拆 chatbox 未接近 ≤20s 目标——真正杠杆在渲染首屏（P4/P5）。
- **外部安全**：共享核 25248 / 桥 26840 前后存活；本实例 `--stop` 精确清理（vite/dev owned）。

## 四、事件契约 v0.1（见 `EVENT_CONTRACT.md`）

`eureka-runtime-event/v0.1`：`run_id + 连续 seq + phase_id + status(5 值) + detail + evidence_ref + terminal + elapsed_ms`；
事件枚举含 `chatbox_ready / prewarm_step / eureka_step / eureka_ready / eureka_hydrated / eureka_error` 等。
实现 `runtime_events.py`（单写者、fail-open、`read/validate`）；**仅 dev 侧，不写 `public/`**（V4 未裁）。

## 五、chatbox_ready 埋点与 chatbox-only 入口

- **埋点**：复用现有 honest first-screen 信号（`App.tsx:23-105` 的 `evaluateFirstScreenInteractive` + probe `module-top`；
  `blackboxHost.ts` 观测通道不改）；`start_dev.py` tee 侦测到 `module-top` 后写 `chatbox_ready`（真实观测，不补绿）。
  **P1 迁移**：改由主进程 `EurekaRuntimeManager` 成为 owner（renderer→IPC→JSONL）。
- **入口**：`--target {chatbox,eureka,full}` / `EUREKA_TARGET`；`resolve_target` 默认 `full`（行为不变），`eureka` 暂等同 `full`。
  chatbox 分支不 eager 起 kernel/bridge/HSG/CUI；父进程 detach 就绪按 **pid alive + vite**（J1），`_verify_child_port_owners(require_api=False)`。
- **回退**：`EUREKA_TARGET=full`（等价旧一步全栈）；`EUREKA_LAZY_RUNTIME=0` 等按指导文档 §12 由 P1/P3 接线。

## 六、回归 / 默认行为

- `python -m py_compile start_dev.py modules/模块0_核适配层/runtime_events.py` → **OK**。
- `test_runtime_events.py` → **5/5 PASS**（含红先证）。
- 默认 `full`：`resolve_target(None,{})` → `full`；chatbox 逻辑仅在 `target=='chatbox'` 分支，full 主路径未改（`_verify_child_port_owners` 默认 `require_api=True` 保持原语义；`_wait_child_ready` sig 增加 `updatedAt` 仅提升心跳活性判定）。
- **未改 cherry / TS** → renderer 套件与 HMR **N/A（无前端改动）**；未重启共享核/桥。

## 七、未闭合 / 下一步（P1 入口）

1. **Step 1 统计补测**：干净窗口 n≥9/21（当前 n=2，UNDECIDABLE）；目标 ≤20s 未达 → 渲染首屏优化（P4/P5）。
2. **P1**：主进程 `EurekaRuntimeManager`（单飞/状态机/事件/IPC）+ 事件 owner 迁移；冻结 event/status 名后再分头实现。
3. **F7 补齐**：F44 packaging（Python/modules/sidecar/f44 runtime 随包）→ 重判 packaged prewarm。
4. `chatbox` 仍受 provider 预检 + prokaryon 契约前置约束（chatbox 不需核契约，后续按需放宽，登记为残差）。
5. GN-004 独立观察未发起（P0 结束由主线程决定）。

## 八、证据路径

- F7：`test_reports/f43/p0/F7_AUDIT.md`
- F1–F8：`test_reports/f43/p0/F1_F8_CHECK.md`
- 事件契约：`test_reports/f43/p0/EVENT_CONTRACT.md`；实现 `modules/模块0_核适配层/runtime_events.py`；单测 `test_reports/f43/p0/test_runtime_events.py`
- Step 1：`test_reports/f43/p0/_runs/step1_c/**`（adapter summary + case_result + cmd + phases）
- runtime JSONL：`test_reports/instances/dev-default/runtime/*.jsonl`（run-scoped）
