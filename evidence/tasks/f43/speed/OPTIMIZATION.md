# f43 S2/S3 稳健提速优化 · 报告（OPTIMIZATION）

> 日期：2026-12-02 · 执行：f43 S2/S3 稳健提速优化中层组 lead（主线程内联实现；未造假 agent id）
> 召回：G0-zero-mask-meta-discipline-ritual / popper-sword-coding / X4-kongming-spec-forge（均已显式加载）
> 变更档：`.trae/documents/20261202_模块0_f43稳健提速优化.md`
> 结论先行：**代码改动已落地并经功能/红先证验证；但本轮环境被其他支线（活跃 dev-231 + f38 等）严重争用，无法产出可信的“更快”统计结论；warm 目标未达标，cold 被资源门阻断（BLOCKED）。不宣称极速。**

## 一、改动文件（授权写面内）

| 文件 | 改动 |
|---|---|
| `start_dev.py` | ① `BASELINES_FOREGROUND_CAP_S` 2.0→0.0（baselines 完全后台；前台上限=0 时不发 degraded 事件）；② tee 识别 `renderer-interactive-blocked`，渲染层等待循环二选一早停（不自等 180s）；③ 日志/事件文案改为“真实首屏 shell”。 |
| `cherry.../pages/agents/AgentPage.tsx` | ① `AgentChat`/`AgentSidePanel` 改 `React.lazy`+`Suspense`（shell/navbar 先挂载）；② 新增 `<first-screen-gate>` 纯判定函数 + 真实首屏探针（模块级调度，任意路由执行）；③ 探针只在真实 shell/navbar 挂载 + ≥2 帧 rAF 后发 `module-top`；超 15s 不可交互发 `renderer-interactive-blocked`（不含 module-top）。 |
| `cherry.../pages/agents/AgentNavbar.tsx` | `ClusterTreeTrigger` / `HsgEntry` 改 `React.lazy`+`Suspense`；`AgentSidePanelDrawer` 改为点击时动态 import（`AgentSidePanel` 不再进首屏 eager）；`BlackboxCornerMount` 保持同步（f702 同步断言）。 |
| `cherry.../pages/agents/blackboxHost.ts` | ① 原模块求值期 `module-top` 打点降级为 `module-eval` 诊断 tag（不再冒充首屏可交互）；② `@ide-panel`（528KB dist）改按需动态加载。 |

## 二、红先证（首屏探针真实代码，非镜像）

- 器械：`probe_gate_redgreen.mjs` 从 `AgentPage.tsx` 的 `<first-screen-gate>` 区提取真实函数，经 esbuild 转译后在 node 执行；`test_probe_gate_redgreen.py` 为适配器入口。
- 适配器正式运行：`test_reports/f43/speed/_runs/probe_rg_adapter/` → **PASS（8 场景 + 5 接线断言全过）**。
  - GREEN：真 agent shell / Madoka-OFF 首页（过 grace）→ ready。
  - RED：空白/dead shell、navbar 未挂载、长任务阻塞（超 15s 未绘制）、假探针无 paint、shell 缺席超时、boot-land 瞬态首页 → 全部 not-ready。
  - 接线：探针确调判定函数、仅 ready 发 module-top、超限发 blocked；start_dev 确识别 blocked 并早停。

## 三、真实 E2E（唯一入口适配器）

- 运行：`test_reports/f43/speed/_runs/e2e_after_adapter/f43-e2e-after/case_result.json`
- **功能判据 E2–E7/E9/E10 全 PASS**：parent rc=0；run terminal ok；13 真实阶段齐全；`renderer_interactive ok`(seq25) < terminal(seq26)；UI 显示==事件、就绪后自动关闭 rc=0；`--stop` 精确停本实例。
- 未过项 E0/E8/E11：硬编码外部 pid 22768（Cherry）在 **E0（任何动作之前）已 False**——本轮开始时该外部 Cherry 已自行退出（23333 空闲）；共享核 25248 / 共享桥 26840 / HSG 4224 **前后均存活**。→ 非本改动误杀，属环境事实 + E2E 脚本硬编码 pid 过时。

## 四、测量（同口径 `measure_startup.py`，改后 warm）

### 4.1 环境事实（关键，决定本轮测量不可比）

- 测量期间存在**活跃的外部 `dev-231` 全栈**（`start_dev --foreground` pid 2536 / electron-vite 25240 / electron 4900 等，日志 17:12 仍在写）+ f38 等其它支线进程；`CPU ~95%`，`avail` 一度跌破 6144MB（适配器 `resource_avail_low` 触发 BLOCKED），并出现一次 `PermissionError WinError 5`（instances 目录文件争用）。
- 这些是**其他工作线的在飞负载**（AGENTS §4.15 降级观察项，非我方可清场对象）。

### 4.2 改后 warm n=21（`baseline_warm_after.jsonl`，**受污染，不作提速结论**）

| 指标 | 改前基线 S1 | 改后（本轮，负载争用） |
|---|---:|---:|
| n(PASS) | 21 | 20（1 例 `WinError 5` 环境失败，非判据） |
| p50 | 39316 ms | **48555 ms** |
| p95 | 49035 ms | **62885 ms** |
| mean | 40097 ms | 51564 ms |
| std | 5205 | 7498 |
| bootstrap 95% CI(median) | [37387, 40196] | [45519, 57186] |

- 该表**不能**读作“变慢”：改后各阶段（vite 中位 10.5s vs 8.1s、renderer 29.5s vs 21.9s）整体被外部 CPU 争用放大 ~30-40%。**统计对比判定 = UNDECIDABLE（环境混淆）**，不宣称更快/更慢。
- 同一会话**低负载窗口**的 n=5 初测（`_smoke/warm5.jsonl`，标注非权威）：p50 ≈ **31.4s**、p95 ≈ 39.0s（renderer 阶段中位 ≈17.2s，较基线 21.9s 降约 4.7s；disk_gate 治理侧 3.0s→~1.0s）。仅作趋势参考，不构成闭合证据。

### 4.3 cold n≥21

- **BLOCKED（未执行）**：外部 CPU ~95% / avail 一度<6144MB（适配器已 trigger `resource_avail_low`），按 AGENTS §4.16「资源趋势恶化即停手、不叠加新负载」停止起 cold 自有核/桥/HSG。cold 未获任何有效样本；不改写为红/绿。

### 4.4 HMR

- vite 配置与 HMR 机制**未改动**；lazy 化与 HMR 兼容。live 触发验证本轮被同一资源门阻断（`_runs/hmr_adapter2` → BLOCKED `resource_avail_low`），**未宣称实测通过**。

## 五、剩余瓶颈（诚实）

按低负载初测的分阶段，warm 总时长 ≈ pre-dev(~3s: disk/kernel/bridge) + vite(~8s) + renderer(~17s)：

1. **renderer 模块图求值（最大头 ~17s）**：主体在 **`App.tsx` / `Router.tsx` / `init.ts` 的 eager 图**（`@renderer/databases`、`MadokaRuntime`、`U6AwaitingGlobalMount`、Backup/Nutstore/StoreSync/WebTrace；`HomePage`/`AgentPage` 由 Router 同步 import）。这些**不在本任务授权写面**（要在第 4+ 个 cherry 文件）。
2. **vite 主进程全量构建 ~4.5-8s**：需 prebuilt-main / 缓存通道（风险中-高，或牺牲 HMR 的 preview 通道）。
3. **api ~4.2s**：当前非 wall 关键路径，主要是与 renderer 的 CPU 争用；优化点在 chery 主进程 `index.ts`（非授权）。

## 六、闸门包（需人类裁决，未自行扩写写面）

- 证据：本文 + `probe_gate_redgreen.{json,py,mjs}` + `baseline_warm_after.jsonl` + `AFTER_stats.json` + `_runs/e2e_after_adapter/**`（功能 PASS）。
- 待决问题与选项：
  - **Q1 是否授权第 4/5 个 cherry 文件**：A) 授权 `Router.tsx`（HomePage/AgentPage 改 lazy）+ `App.tsx`/`init.ts` 非关键 eager 延后——这是达成 ≤20s 的真实主杠杆（BOTTLENECK R1/R3 估 5-10s）；B) 不授权，接受当前安全改动、目标如实未达标。
  - **Q2 是否授权 fast-dev/prebuilt-main 通道**：可再省 ~3.5-4.5s，但引入启动器复杂度（默认仍保 HMR，可作独立通道）。
  - **Q3 干净测量窗口**：需协调暂停/避让活跃 `dev-231` 与 f38 等支线，或指定低负载时段，才能给出可信的 warm/cold n≥21 统计对比（本轮为 UNDECIDABLE）。
