# f43 收口 · bat 默认预热 + persisted `/agents` 首屏 longtask（产品修复）

> 执行：f43 收口中层组 lead（主线程内联实现；未拉起子代理）。
> 权威：`.trae/specs/f43-startup-runtime/EXECUTION_GUIDE.md` §7/§8/§9/§12；前置 P3 / P4 / P5b 报告。
> 变更档：`.trae/documents/20261203_模块0_f43收口bat默认预热与agents首屏.md`。
> 三值（整体）：**已闭合（本收口范围）** —— bat 默认 lazy/prewarm、persisted `/agents` 首屏修复、红先证、正常（持久）userData 复验、回归均落地；残差见 §九。

## 〇、召回 / 四锚 / 写面

- 强制召回（skill 工具显式调用）：`G0-zero-mask-meta-discipline-ritual`、`popper-sword-coding`、`X4-kongming-spec-forge`。
- 四锚已读（`D:\eureka_agent\.trae\specs\f43-startup-runtime\`，2026-12-03）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `EXECUTION_GUIDE.md` + P3/P4/P5b 报告。
- 写面：`启动Eureka座签活测.bat`、`cherry-studio-v1.9/src/renderer/src/Router.tsx`、`test_reports/f43/closure/**`、变更档。**未写** `public/**`、`.eureka/**`、`.trae/rules/**`、`AGENTS.md`、`current-note.md`；未新增未授权 cherry 文件；`start_dev.py` / `src/main/index.ts` 未改（现有 lazy 接线已足够）。
- 资源：共享核 23336(pid 25248) / 桥 8770(pid 26840) **全程存活、未杀**；offset 0（本实例 vite 5173/cdp 9333/api 23333）；**dev-266（offset 266）未触碰**；单栈串行、avail ≥ 6144MB、按自身 tag 清理。

## 一、缺口 1：人类 bat 默认未预热（已修）

### 改动

`启动Eureka座签活测.bat`（GBK，原样保留编码）在 target/renderer 默认之后追加：

```bat
if /i "%EUREKA_TARGET%"=="chatbox" if not defined EUREKA_LAZY_RUNTIME set "EUREKA_LAZY_RUNTIME=1"
if /i "%EUREKA_TARGET%"=="chatbox" if not defined EUREKA_PREWARM set "EUREKA_PREWARM=1"
```

- 仅 `chatbox` 路径默认开；`EUREKA_TARGET=full` / 直接 `python start_dev.py`（dev/agent）不设 → 主进程缺省 `EUREKA_LAZY_RUNTIME=0` 不变。
- env 可覆盖（`if not defined`）。

### 证据

- 静态：bat 解码后逐行见 `BAT_DEFAULT_PROOF.txt`。
- 逻辑两跑（cmd，见 `BAT_DEFAULT_PROOF.txt`）：默认 → `LAZY=1 PREWARM=1`；显式 `EUREKA_LAZY_RUNTIME=0` → 保持 `0`；`EUREKA_TARGET=full` → 两者均未设置。
- 活测（bat 等价 env：chatbox+prebuilt+lazy=1+prewarm=1 + 持久 userData，见 §三）：自动 `prewarm_started` → 5×`prewarm_step`（kernel attach 23336 / bridge attach 8770 shared / api / models / agents=1）→ `prewarm_done`，**恰一次、无双起**。

## 二、缺口 2：persisted `/agents` 首屏 longtask（产品修复）

### 根因

`MadokaRuntime`（`cherry-studio-v1.9/src/renderer/src/components/Eureka/MadokaRuntime.tsx`）在持久 `madokaEnabled=true` 时**挂载即** `navigate('/agents')` + 静默 engage；`/agents` 重型链（AgentChat / blackboxHost→`@eureka/blackbox`）在 chatbox 首屏可交互之前同步求值，触发 `renderer-interactive-blocked(reason=longtask-blocking)`，拖住/阻断 `chatbox_ready`。P5b 用 per-run 隔离 userData 绕过（`P5B_REPORT.md §九-1`）。

### 修复（`Router.tsx`，最小包裹）

新增 `DeferredMadokaRuntime`：lazy 生效（`EUREKA_LAZY_RUNTIME=1` 或 chatbox 目标）时，把 `MadokaRuntime` 挂载**延后到 renderer 诚实首屏门** `window.__EUREKA_FIRST_SCREEN__.ready`（App.tsx 既有 strict 判定：2 帧 rAF + 输入 enabled + 最近窗无 ≥50ms longtask + settle）。缺省（lazy off）立即挂载，行为不变；12s 兜底挂载保证 OFF 态守卫不永久缺席（该兜底不冒充 ready）。未改探针判据、未跳过输入、未改 longtask 阈值。

### 绿（正常持久 userData + Madoka ON persisted，lazy=1）

- 持久 userData：`.eureka-self-iteration/f43closure/userData`（同一 tag 跨 run 保留；seed 一次写入 `madokaEnabled=true` 后不再清除）。
- n=6（`runs/green*`）：**6/6 PASS**；`chatbox_ready.elapsed_ms` **p50 3013.5ms / p95 3165.0ms**（min 2871 / max 3170）；每次 `prewarm_done`。
- 首屏诚实性（`green_state_samples`）：`madokaEnabled=True`，首屏快照 `hasHomeShell=True / hasAgentShell=False / hasInput=True / recentLongTaskMs=0 / ready=True / reason=first-screen-interactive`；之后 `url=…#/agents`（boot-landing 延后到 ready 后）→ 重型 Agents 链在 chatbox_ready 之后加载。

### 红先证（persisted `/agents` + 真实长任务仍被正确判定）

- `runs/red`：lazy=0（legacy，`/agents` 立即落位）+ CDP 注入 **真实 4000ms 主线程长任务**（`BLOCK_LONG_EXPR`，结构性触发，非 sleep 撞概率）。
- 结果：`fake_green=false`，`probe_longtask_judged=true`，`startdev_alive_during_inject=true`；样本 `reason=longtask-blocking`、`ready=false`、`recentLongTaskMs=86~140`（`hasInput=true`）。**探针未在长任务存在时假绿**；仅长任务消失后才可能 ready。
- 说明（诚实）：本次构建/暖缓存下 `persisted /agents` 裸启动未稳定复现原始 cold longtask-blocking（`runs/red` 首版 `RED_NOT_REPRODUCED` 留存于 `runs/red/result.json` 历史被覆盖前的 `live_run.py` 语义），故红先证采用**确定性长任务注入**证明「长任务存在 → 不 ready、无假绿」；产品修复本身由绿态首屏 `hasHomeShell=true` 与 `/agents` 后移证明。

## 三、复验：真实 bat 等价 + 正常（持久）userData

| 项 | 结果 | 证据 |
|---|---|---|
| chatbox_ready（persisted Madoka ON） | p50 **3013.5ms** / p95 3165ms（n=6） | `runs/green*/result.json` |
| 自动预热 | `prewarm_started`→5 step→`prewarm_done`（kernel/bridge/api/models/agents 全 ok；bridge attach shared 8770） | `runs/green/runtime/*.jsonl` |
| 不双起 | 每 run 恰 1×`prewarm_started` + 1×`prewarm_done` | 同上 |
| 首屏真实可交互 | 首屏快照 `hasHomeShell=true / hasInput=true / recentLongTaskMs=0` | `green_state_samples` |
| CDP 点击 → eureka_ready | `runs/seed`：click `ok` → `eureka_ready`（handshake + first prompt accepted，agent_id 真实） | `runs/seed/result.json` |
| 启动 UI 真实事件 | headless replay：seed → `state=READY, ready=true, last_seq=14`；green → `state=PREWARMED, ready=false`（不假绿） | `seed_ui_replay.txt` / `green_ui_replay.txt` |

## 四、回归（默认不变）

| 套件 | 结果 | 证据 |
|---|---|---|
| renderer 纯逻辑（madokaSwitch.wp6 + madokaP4） | **PASS（28/28）** | `vitest_renderer.log` |
| manager 单测 | **PASS（15/15）** | `vitest_manager.log` |
| startup_ui 全量 | **107 passed** | `startup_ui.log` |
| start_dev 套件（ports unit / adversarial / bringup） | **3/3 rc=0** | `startdev3.json` |
| tsgo web typecheck | 本波文件 0 error；仅 4 条既有无关（traceAggregator + 3 个 f702 test） | `tsgo_web_closure.log` |

- 默认不变：`EUREKA_LAZY_RUNTIME` 缺省关闭（full/dev 立即启动服务）；`EUREKA_TARGET` 缺省 `full`（未改 start_dev）；`EUREKA_LAZY_RUNTIME=0` 时 `DeferredMadokaRuntime` 立即挂载（旧 boot-landing 时机）。
- 构建：`electron-vite build` rc=0（24.79s），`out/renderer` 含 `DeferredMadokaRuntime`/`__EUREKA_FIRST_SCREEN__`（`build_closure.log`）。

## 五、证据路径

- 变更档：`.trae/documents/20261203_模块0_f43收口bat默认预热与agents首屏.md`
- 报告：`test_reports/f43/closure/CLOSURE_REPORT.md`
- bat：`BAT_DEFAULT_PROOF.txt`；活测：`runs/{seed,green,green_1..5,red}/`；统计：`green_stats.json`
- UI：`seed_ui_replay.txt` / `green_ui_replay.txt` / `seed_ui_observation.json` / `green_ui_observation.json`
- 回归：`vitest_renderer.log` / `vitest_manager.log` / `startup_ui.log` / `startdev3.json` / `tsgo_web_closure.log` / `build_closure.log`
- 工具：`live_run.py`（run-scoped 证据、代码级 deadline、只按自身 tag 清理、共享核/桥只 attach）

## 六、未闭合 / 残差（显式）

1. 本次暖缓存下原始 cold `/agents` longtask 未稳定复现；红先证改用确定性长任务注入（证明探针不假绿），非冷缓存原缺陷的直接复现。
2. persisted Madoka ON 下 boot-landing 的 `enter()` 因 `enabled=true` 提前返回（既有语义，非本波写面）：绿态会落 `/agents` 但**不自动 engage**（无 `eureka_engage_started`）；`click→eureka_ready` 由 Madoka OFF 的 seed run 证明。如需「持久 ON 自动 engage」另案。
3. 持久 userData 使用 `.eureka-self-iteration/f43closure`（真实持久、非 per-run），未使用人类真实 `%APPDATA%` userData（避免扰动）；语义等价（Madoka ON persisted）。
4. 预热 bridge 依赖共享桥 `/healthz` 含 numeric pid（本机已满足）；他机若健康体缺 pid 仍会诚实 `degraded`。
5. GN-004 独立观察未发起（由主线程按流程决定）。
