# f43 S3 终局提速 · 最终报告（OPTIMIZATION_FINAL）

> 日期：2026-12-02 · 执行：f43 S3 终局提速中层组 lead（主线程内联实现；未造假 agent id）
> 召回（开工前显式加载）：`G0-zero-mask-meta-discipline-ritual` / `popper-sword-coding` / `X4-kongming-spec-forge`
> 变更档：`.trae/documents/20261202_模块0_f43终局提速eager图.md`
> 人类指令（本波）：扩大授权 6 个 cherry 文件；保留 HMR；稳健前提下尽最大努力压榨；资源已释放可直接跑；目标 warm p50 ≤20s。

## 〇、结论先行（如实）

- **代码改动已落地且功能/红先证/回归验证通过**：AgentPage 改懒（移出首屏 eager 图）+ 诚实首屏探针迁至 App（与路由无关）+ start_dev 共享桥探测去重。
- **warm ≤20s 目标：本窗口未能达成、也未获得可信测量**——判 **UNDECIDABLE（环境争用 + 既有主进程 backfill 超时）**，**不宣称更快，也不宣称变慢**。
- **根因不是本波渲染改动**：同窗口消融（AgentPage 改回 eager=105s；`EUREKA_SUBAGENT_DELEGATION=off`=116s；lazy=84~130s）与冷启动（fresh userData，renderer 8.3s）均证明 warm 慢来自**环境争用 + 主进程 `EurekaAgentService` delegation backfill 超时**，二者均在本波授权写面之外。
- 本波授权杠杆（渲染层 eager 图）已正确收口；其收益需在**干净窗口**才能统计隔离。

## 一、改动文件（授权写面内）

| 文件 | 改动 | 说明 |
|---|---|---|
| `src/renderer/src/App.tsx` | 迁入 `<first-screen-gate>` 纯函数 + `installFirstScreenProbe()` | 首屏常驻、与路由无关；保留 marker 供红先证提取；emit tag 不变 |
| `src/renderer/src/pages/agents/AgentPage.tsx` | 移除探针与纯函数（改由 App 承载）；保留既有懒结构 | 不再承载首屏探针 |
| `src/renderer/src/Router.tsx` | `AgentPage` → `lazyWithReload(() => import('./pages/agents/AgentPage'),'agents')` | 移出首屏 eager 图；HomePage 仍 eager（默认直达页） |
| `start_dev.py` | `ensure_bridge_standalone` 返回已轮询到的 `/healthz` 载荷；共享路径据以构造 attach，短路 `probe_shared_bridge` 重复探测 | 热路径省一次端口+健康探测 |
| `test_reports/f43/speed/probe_gate_redgreen.mjs` / `test_probe_gate_redgreen.py` | 红先证提取源 AgentPage→App | 与探针迁移同步 |

> `src/renderer/src/init.ts`：评估了 Backup/Nutstore/WebTrace 动态 import，**已回退为原样**（动态 import 可能触发 Vite 延迟依赖发现→mid-startup reload，收益未证，按稳健原则不纳入）。

## 二、红先证 / 回归（功能正确性）

- **首屏诚实探针红先证**（真实生产代码提取，非镜像）：适配器入口 `test_reports/f43/speed/_runs/probe_rg_final_c/` → **PASS**（8 场景：GREEN 真 agent shell / Madoka-OFF 首页过 grace；RED 空白·dead shell / navbar 未挂 / 长任务阻塞 / 假探针无 paint / shell 缺席超时 / 瞬态首页 before grace）+ 4 接线断言全过。
- **renderer-browser 回归**（真实 Chromium）：
  - `SemGuiAgentNavbar.f702.test.tsx` → **9/9 PASS**
  - `AgentPage.f21r8f2.test.tsx` → **6/6 PASS**
  - `CrossModuleImportGuard.test.ts` → **1/1 PASS**
- 语法：App/Router/init/AgentPage esbuild transform 全 OK；`start_dev.py` `py_compile` OK。
- 端到端：本波每一次 `measure_startup` 真机启动均 `parent rc=0` + 13 真实阶段 + `renderer_interactive ok` + `--stop` 精确停本实例（`residual=[]`）；共享核 23336 / 桥 8770 全程存活未触；dev-231（外部）未触。

### 2.1 真实 E2E（bat/启动窗口路径）与 HMR

- **真实 E2E（`test_f43_real_e2e.py`，经 §4.13 唯一入口适配器，dummy 23333）**：**BLOCKED(resource_rss_high)** —— 适配器 1GB RSS 门在拉起完整 dev 栈（electron ~1.4GB）时触发阻断；`--rss-limit-mb` 提至 2048 属 AGENTS §4.16 仅限 renderer-browser/web typecheck 的例外，**不得用于 E2E**，故本轮不绕过、如实记 BLOCKED。上一波同 E2E 已 PASS（13 阶段/UI==事件/自动关/外部存活）；本波改动**不触碰 `startup_ui/**` 与根 bat**，该路径为纯回归（未改）。
- **HMR**：`electron.vite.config.ts` 与 HMR 机制**零改动**；lazy 化与 HMR 兼容。live 触发因资源窗口（CPU 28~68%）与上述 E2E 阻断未实测——**不宣称 HMR 实测通过**，标未闭合（配置未动、风险低）。

## 三、测量（同口径 `measure_startup.py`；诚实边界）

### 3.1 环境事实（决定本轮不可比）

- 窗口**不干净**：外部 `dev-231` 全栈（electron-vite pid 25240 / electron 4900，已运行 >3.8h）在飞；`Trae CN` IDE、opencode agent 宿主、共享 prokaryon 核（python 25248）持续占用。CPU 采样 28/28/68/48%，avail ~10-11GB（>6144 门，非内存/核饥饿；16 逻辑核）。
- 共享核 `/healthz` 200/117ms、桥 `/healthz` 200/25ms —— 共享面健康，非共享面 down。

### 3.2 warm（dev-default / 共享核桥）——**受污染，判 UNDECIDABLE**

| 指标 | S1 基线（n=21） | 本轮（n=6，争用窗口） |
|---|---:|---:|
| wall p50 | 39316 ms | **97429 ms** |
| wall p95 | 49035 ms | **126478 ms** |
| mean / std | 40097 / 5205 | 102413 / 16027 |
| bootstrap 95% CI(median) | [37387, 40196] | [86894, 122916] |
| renderer_interactive 各样本 | p50 21939 | 84.6 / 89.2 / 92.1 / 102.8 / 115.8 / 130.0 s |

- 6/6 PASS（非失败）；但 renderer 段被放大 4~6 倍。**不读作“变慢”**：同窗口 `vite` 段亦在 8~32s 大幅抖动，属整体争用。

### 3.3 同窗口消融（popper-sword 手法#7 变因对照）

| 变量 | wall | 说明 |
|---|---:|---|
| lazy AgentPage（本波） | 84~130s（6 样本） | 目标形态 |
| AgentPage 改回 eager | 105s | 证明 lazy 非致慢源（eager 不更快） |
| `EUREKA_SUBAGENT_DELEGATION=off` | 116s | 证明 delegation backfill 非唯一致慢源 |
| cold（fresh userData，offset 230，自有核/桥） | wall 52.5s，**renderer 8.3s** | 冷路径 renderer 干净；慢在自有核/桥冷启 |

⇒ 结论：warm 慢与代码版本无关，来自**环境争用 + 主进程 backfill**。

### 3.4 cold

- 本轮 cold 仅 1 个有效探针样本（renderer 8.3s，wall 52.5s；自有 kernel 4.3s / bridge 14.5s / api 14.2s / vite 8.9s）。S1 cold 基线（n=21）：wall p50 43902 / renderer p50 3828 / p95 12158。**cold 目标 ≤24s 同样未达**：瓶颈是自有核/桥冷启 + api（基建面，非渲染）。

## 四、剩余瓶颈（诚实，均在本波授权外）

1. **环境争用（最大）**：外部 `dev-231` 全栈 + Trae IDE + agent 宿主 + 共享核，使 Vite dev 渲染层模块图求值/转译从 ~22s 放大到 84~130s。⇒ 需**干净窗口**才能做可信 n≥21。
2. **主进程 `EurekaAgentService` delegation presentation backfill 超时**：`src/main/services/agents/services/EurekaAgentService.ts:9562/9593/9744`——`backfillDelayMs=20000` 后 `list source unreachable (operation aborted due to timeout)`，日志 +86.7s 才落，紧随其后 module-top。属 cherry **main** 文件（第 7+ 文件），本波未授权；且 `off` 消融未消除慢，说明它与环境争用叠加。
3. **mid-startup Vite full reload**：`[vite] (client) page reload src/services/messageStreaming/callbacks/textCallbacks.ts`（+75.6s）——延迟依赖发现/失效触发整页重载，进一步拉长首屏。
4. **cold 核/桥冷启 + api**（~30s）：基建面。
5. **vite 主进程构建 ~8s**：本波仅允许 start_dev 安全优化，未改 vite 配置（改配置需闸门包）。

## 五、与目标的差距

- warm p50 目标 ≤20s：**未达成、本窗口不可判定（UNDECIDABLE）**。不达标原因是环境与授权外瓶颈；渲染层 eager 图改动本身无法在争用窗口被隔离证明。
- **未放宽阈值 / 未改判据 / 未以提前探针制造假绿**（红先证覆盖长任务/空白/dead shell）。

## 六、闸门包（需人类裁决 / 协调，未自行扩写写面）

- **Q1 干净测量窗口**：需协调暂停/避让外部 `dev-231`、Trae 索引、他路 agent 负载的高峰，或指定低负载时段，才能产出可信 warm/cold n≥21 与差值的 bootstrap CI。当前窗口判 UNDECIDABLE。
- **Q2 授权主进程 delegation backfill 与首屏解耦**：把 `startDelegationPresentationBackfill` 的冷启动触发延后到 `renderer_interactive` 之后（`EurekaAgentService.ts`，cherry main，第 7 文件），预计可在其超时场景下省去数十秒。
- **Q3 授权 vite fast-dev / prebuilt-main 通道**（config / 新启动器，可能牺牲 HMR；可作独立通道，dev 保留 HMR）。
- **Q4 接受本波安全改动**：lazy+探针迁移+桥去重已功能收口；性能结论待干净窗口补测。

## 七、证据索引

- 改动档：`.trae/documents/20261202_模块0_f43终局提速eager图.md`
- 红先证：`test_reports/f43/speed/_runs/probe_rg_final_c/`（适配器 PASS）、`probe_gate_redgreen.json`
- warm 样本（争用）：`test_reports/f43/speed/baseline_warm_final.jsonl`、`_smoke/final_stats.json`
- cold 探针：`test_reports/f43/speed/_smoke/cold1_probe.jsonl`
- 消融：`_smoke/warm1_eager.jsonl`（eager）、`_smoke/warm1_nodeleg.jsonl`（delegation off）、`_smoke/warm1_dummy.jsonl`（dummy 23333）
- 基线：`test_reports/f43/speed/baseline_warm.jsonl`、`baseline_cold.jsonl`、`BASELINE_stats.json`
- 回归：vitest renderer-browser（Navbar f702 9/9、AgentPage f21r8f2 6/6）、renderer（CrossModuleImportGuard 1/1）
