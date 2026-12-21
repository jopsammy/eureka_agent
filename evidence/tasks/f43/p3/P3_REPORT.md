# f43 P3 报告 · chatbox-only + 预热触发 + prebuilt 观测修复

> 执行：f43 P3 中层组 lead（主线程内联实现；未通过 task 工具拉起子代理，不编造 actual agent id）。
> 依据：`EXECUTION_GUIDE.md` §7/§9/§10；前置 P1 `test_reports/f43/p1/P1_REPORT.md`、P2a/P2b、TrackS `p3b/P3B_REPORT.md`、`p3b/PREBUILT_STEP1.md`。
> 变更档：`.trae/documents/20261203_模块0_f43P3chatbox预热与观测修复.md`。
> 三值（整体）：**部分闭合** —— 观测修复 / 三入口 / 预热接线 / prebuilt 官方 Step1 n=25 / 真实 bat 烟测已闭合；预热 bridge attach 残差（诚实 degraded）、packaged prewarm `blocked` 未实测、按钮/动画（P4）不在本波。

## 〇、开工召回、写前闸门、四锚

- 强制召回（skill 工具显式调用）：`G0-zero-mask-meta-discipline-ritual`、`popper-sword-coding`、`X4-kongming-spec-forge`。
- 写前闸门（`s0401` 语义）：写面严格限于本任务 §写面——`start_dev.py`（单写者）、`src/main/index.ts`（最小 defer/wire）、`src/main/services/EurekaRuntimeManager.ts`（仅接线）、`modules/模块0_核适配层/**`（**本波未改**）、`test_reports/f43/p3/**`、变更档。未写 `public/**`、`.eureka/**`、`.trae/rules/**`、`AGENTS.md`、`current-note.md`、renderer hooks/App（P4 线）。
- 四锚已读（路径 `D:\eureka_agent\.trae\specs\f43-startup-runtime\`，2026-12-03）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `EXECUTION_GUIDE.md` + P0 `EVENT_CONTRACT.md` + P1/P2/P3b 报告。
- 未杀共享核/桥（25248 / 26840 前后存活）；未触碰他实例；dev-307 已停。

## 一、观测修复（推荐 A，已闭合）

### 根因（已证）

prebuilt = `electron-vite preview`（`NODE_ENV=production`）⇒ `isDev=false`：
`src/main/constant.ts:4`；CDP 开关 dev 门控 `src/main/index.ts:136`；LoggerService console 输出 dev 门控 `LoggerService.ts:180`；`start_dev._run_chatbox_prebuilt` 另设 `ELECTRON_NO_ATTACH_CONSOLE=1`。既有 stdout-tee + CDP 两条就绪观测全部失效 → `module_top` 永不置位 → launcher 120s 超时。但**同一 strict 首屏门**（`App.tsx installFirstScreenProbe`）仍写 app 日志：`[bb-probe] module-top {marker/reason=first-screen-interactive, hasInput, strict:true, recentLongTaskMs}`。

### 修复（仅 `start_dev.py` 观测侧）

新增第三观测源：tail app 日志（`app_log_dirs` / `snapshot_app_log_offsets` / `scan_app_logs_for_first_screen` / `_watch_first_screen_via_app_log`），与既有 stdout / CDP **先到先得**：
- **只读 spawn 后新增字节**（spawn 前快照各 `app.*.log` 末尾 offset），旧日志不得冒充；
- 严格要求 `marker=reason=first-screen-interactive`、`hasInput=true`、`strict=true`、`recentLongTaskMs<50`、timestamp 新鲜（≥ launch−3s）；
- 识别 `renderer-interactive-blocked` 快速失败；**失败/缺失不置位 → 超时诚实失败（UNDECIDABLE），不假绿**；
- 目录覆盖 `EUREKA_APP_LOG_DIR` / `EUREKA_DEV_USER_DATA/logs` / `%APPDATA%/EurekaAgent[Dev]/logs`。

配套修正（parent 就绪判定，仍不假绿）：prebuilt production 无 vite 且 CDP 关闭，`_evaluate_chatbox_health` 改以 child 基于 strict 首屏门写入的 `phase=chatbox_ready` 为诚实锚点；`_verify_child_port_owners` 对「prebuilt 无 CDP 且首屏已声明 ready」返回 `ok=None(unavailable)` → 父进程判 `degraded`（不伪造 ready、不误判 mismatch 杀实例）。

### 证据（红先证 + 绿）

- 单测（经适配器）：`test_reports/f43/p3/runs/p3_obs_unit_20261203_072001/` → **PASS**。覆盖红先证：旧 offset marker 忽略、non-strict、no-input、longtask、stale timestamp 全部不得判 ready；绿：strict ready / 只消费一次 / blocked 识别 / 目录覆盖。
- 真实修复前：`PREBUILT_STEP1.md §四`（status=timeout，bringup 停在等待）；修复后官方通道见 §三。

## 二、三入口 / 预热如何接线（已闭合）

### 三入口（`start_dev.py`）

`--target {chatbox,eureka,full}`（`--target` > `EUREKA_TARGET` > 默认 `full`；`eureka` 保持既有等价 `full`）。`chatbox` 不 eager 起 kernel/bridge/HSG/CUI（既有分支未改）；`full/eureka` 一步全栈行为不变；`--renderer dev` 默认不变。默认值验证：`resolve_target(None)='full'`、`resolve_renderer(None)='dev'`。

### 主进程（`src/main/index.ts`，最小 defer/wire）

- `EUREKA_LAZY_RUNTIME=1` 时：把 `bootstrapBuiltinAgents` + `apiServer` + `sessionStream/idePanel/blackbox/channels`（mirror/GES 同段）收成 `startDeferredRuntimeServices()`，**延后到 chatbox 真实首屏可交互之后**；缺省 `=0` 仍**立即执行**（`runDeferredRuntimeServices('eager-default')`），行为不变。
- chatbox_ready 观测：主进程 `webContents.executeJavaScript` 读取 renderer **已发布的同一 strict 门** `window.__EUREKA_FIRST_SCREEN__.ready`（`reason=first-screen-interactive` + `hasInput`），**不读窗口存在/动画/端口**。命中后：`recordChatboxReady` → 启动延后服务 → `ensureEurekaRuntime({trigger:'prewarm', priority:'background'})`。
- provider 注入（`EurekaRuntimeManager.setProviders`，仅接线）：kernel/bridge = P2 `createKernelRuntimeProvider()` / `createBridgeRuntimeProvider()`；api/models/agent = 委托「等待延后主进程服务完成」的接线 provider（真实状态，不伪造 ready）。`EUREKA_KERNEL_ON_DEMAND=0` / `EUREKA_BRIDGE_ON_DEMAND=0` 时不注入对应 provider（预热带 blocked，不假绿）。
- 兜底：60s 未观测到首屏 → **只启动延后服务、不伪造 chatbox_ready、不预热**（WARN）。
- packaged：`app.isPackaged` 的 eager 桥启动仅在非 lazy 时保留；lazy 下由 provider 处理；打包运行时缺失 → `packaged_runtime_missing` → `blocked`。

### 预热 live（真实事件）

最终产物（final build）实跑 `EUREKA_LAZY_RUNTIME=1 EUREKA_PREWARM=1`（prebuilt chatbox）：
`test_reports/f43/p3/prewarm_live_final/runtime/f43p3prewarmfinal@20261202T232158Z-23772.jsonl`
- `chatbox_ready`(ok) → `prewarm_started`(avail=13253MB) → `prewarm_step kernel ok`（attach `http://127.0.0.1:23336`）→ `prewarm_step bridge fail`（`bridge_unhealthy`：sidecar ready 但 `/healthz` body 缺 numeric pid；pid 26840 存活，**拒绝 spawn 防双起**）→ `prewarm_degraded`。
- 判定：**预热线真实、诚实 fail-closed**；kernel attach 成功，bridge 因共享桥健康体缺 pid 而 degraded（非假绿、未杀共享桥）。

## 三、prebuilt 官方通道 Step1（最终产物，已闭合）

- 产物：`cherry-studio-v1.9/out`（final build 2026-12-03 07:20，`build_result_final.json` rc=0 / 21.51s / fresh）。
- 通道：`start_dev --target chatbox --renderer prebuilt` → 官方 runtime `chatbox_ready`（经 §一 第二观测源），适配器 run-scoped：`p3finalA_20261203_072217`（15）+ `p3finalB_20261203_072546`（10）。
- **n=25 PASS 25 / FAIL 0**：

| n | p50 | p95 | mean / std | bootstrap 95% CI(median) | min / max |
|---|---|---|---|---|---|
| **25** | **5517 ms** | **6628 ms** | 5657.3 / 432.7 | **[5505, 5761] ms** | 5201 / 7000 ms |

- 汇总：`test_reports/f43/p3/OFFICIAL_STEP1_STATS.json`；逐样本：各 case `case_result.json`（含 `samples_ms`）。
- 口径：launcher → 真实首屏可交互（runtime `chatbox_ready.elapsed_ms`）；chatbox 未起 kernel/bridge；外部共享核/桥前后存活。
- 说明：资源参数 `--rss-limit-mb 3600` 仅用于容纳 **DUT Electron child tree**（实测 ~1.6GB；适配器自身仍受门；avail 全程 ≥6GB），与 P3b 同口径；非「测试进程/装置」放宽。

## 四、真实 bat 烟测（已闭合）

- 入口：`启动Eureka座签活测.bat --no-pause`（默认 `EUREKA_TARGET=chatbox` + `EUREKA_RENDERER=prebuilt`）。
- 结果：**PASS**。
  - state：`status=ready`、`phase=chatbox_ready`；
  - runtime：`chatbox_ready` seq=2 **elapsed_ms=5863**，terminal ok；
  - bringup（启动演出窗口消费源）：`renderer_interactive ok`，detail 含 **`source=app-log:strict`**（真实首屏，非动画/窗口冒充）；
  - 窗口实际可交互（strict 门 `hasInput=true / recentLongTaskMs=0`）。
- 证据：`test_reports/f43/p3/bat_smoke/BAT_SMOKE.json` + 同目录 runtime/bringup JSONL。

## 五、默认行为 / 回滚 / 回归

- **默认 `--target full`**：`resolve_target(None)='full'`；`EUREKA_LAZY_RUNTIME` 缺省 0 → 主进程立即启动服务（原行为）；manager 不介入（P1 单测「默认回滚」仍绿）。
- **回滚开关**：`EUREKA_LAZY_RUNTIME=0`（整体回一步全栈）/ `EUREKA_PREWARM=0`（不预热，仅延后服务）/ `EUREKA_KERNEL_ON_DEMAND=0`、`EUREKA_BRIDGE_ON_DEMAND=0`（不注入对应 provider → 预热带 blocked，不假绿）。
- **通道 A 回归**：
  - `vitest --project main` 33/33 passed（`vitest_regression_final.log`）；
  - `tsgo --noEmit -p tsconfig.node.json` 新增/修改文件无错；仅既有无关 `idepanel/traceAggregator.ts:308` TS2322（residual）；
  - `start_dev` 既有套件经适配器 3/3 PASS：`runs/p3_regress_20261203_071950/`（ports unit / adversarial ports / bringup）；
  - `py_compile start_dev.py` OK。

## 六、剩余风险 / 未闭合（显式）

1. **预热 bridge attach 残差**：共享桥 `/healthz` body 缺 numeric pid → provider 诚实 `bridge_unhealthy` + degraded（拒绝双起）。需桥 health 契约补 pid 或显式 external base 才可 attach（非本波写面）。
2. **packaged prewarm 未实测**：F7 运行时打包未审计；设计上缺失 → `blocked`，未做打包真跑。
3. **api/models/agent provider 为接线委托**：真实状态来自延后主进程服务；完整 eureka_ready（handshake + 首 prompt）属 P4/P5。
4. **P4 渲染层并发写**：测量窗口内 `MadokaSwitch.tsx` 等曾被 P4 更新导致 staleness；最终测量前已重建并确认 `fresh`。renderer 首屏门 `App.tsx` 未变（含在产物内）。
5. **`EUREKA_BRIDGE_EXTERNAL` 语义** 与 `index.ts` dev/packaged 判定的统一仍待（P2b 已登记）。
6. GN-004 独立观察未发起（由主线程按流程决定）。

## 七、证据路径汇总

- 代码：`start_dev.py`（观测 helper + prebuilt 接入 + chatbox health/owner 诚实门）；`cherry-studio-v1.9/src/main/index.ts`（lazy defer/observe/prewarm）；`.../services/EurekaRuntimeManager.ts`（`setProviders`）。
- 变更档：`.trae/documents/20261203_模块0_f43P3chatbox预热与观测修复.md`。
- 官方 Step1：`test_reports/f43/p3/OFFICIAL_STEP1_STATS.json`；`runs/p3finalA_20261203_072217/`、`runs/p3finalB_20261203_072546/`（25 样本）。
- 观测单测：`runs/p3_obs_unit_20261203_072001/`；回归：`runs/p3_regress_20261203_071950/`；vitest：`vitest_regression_final.log`。
- bat 烟测：`test_reports/f43/p3/bat_smoke/`。
- 预热 live：`test_reports/f43/p3/prewarm_live_final/runtime/`；早期：`prewarm_live/runtime/`。
- 构建：`build_final.log` / `build_result_final.json`；staleness=`fresh`。
