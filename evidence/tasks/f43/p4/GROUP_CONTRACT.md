# f43 P4 · 组级契约（冻结基线）

> 中层组 lead 冻结；所有 P4 叶必须遵守。权威 = `EXECUTION_GUIDE.md §8/§10` + P1 `EurekaRuntimeManager.ts`（事件/状态契约）。
> 三值：未闭合（执行中）。

## 一、事实/视觉分离

| 概念 | 来源 | 允许用途 | 禁止 |
|---|---|---|---|
| `MadokaPhase` | `runtime.madoka.phase`（renderer） | 视觉相位 engaging/arriving/leaving/... | 表示功能就绪；被 prewarm 状态改写 |
| `RuntimeState` | main `EurekaRuntimeManager` `RuntimeHandle.state` | 事实（idle/prewarming/prewarmed/engaging/ready/degraded/blocked/failed/cancelled） | 由 renderer 伪造 |
| `data-prewarm` | 派生自 RuntimeState | idle/prewarming/prewarmed/degraded/blocked（按钮/提示层） | 锁按钮；改 MadokaPhase；播到达演出 |

`data-prewarm` 映射（冻结）：`idle`→idle；`prewarming`→prewarming；`prewarmed`/`ready`→prewarmed；`degraded`/`failed`→degraded；`blocked`→blocked；`engaging`→保持上一次 prewarm 值（默认 prewarmed 若即将 ready，否则 prewarming）。

## 二、3.15s 起算（冻结）

- 视觉总长 = `ARCS_ENTERED_MS(900) + MADOKA_MIN_BREATH_MS(1200) + ARRIVE_SETTLE_MS(1050) = 3150ms`。
- **起点 = `eureka_ready` 到达时刻（readyAt），不是 click**。
- click → `MadokaPhase='engaging'` 立即，持续到 ready（cold click 真实 engaging，不假快）。
- ready → `buildEnterPlan(readyAt, now)` 等 `max(0, 900+1200-elapsed)` → `arriving` → `ARRIVE_SETTLE_MS` → idle。
- 预热完成点击（fast path）：ensure 秒回 ready → 仍按 readyAt 起算 3.15s。

## 三、唯一 operation

- renderer 只调 `window.api.eurekaRuntime.ensure(opts)`；单飞/合并/优先级提升由 main 持有。
- renderer 不得自己 Git Bash / `kernel.ensureReady`（主路径）。
- 回退：`ensure` 返回 `blocked` 且 `error.code === 'lazy_runtime_disabled'` → 受控 legacy rollback（§12 `EUREKA_LAZY_RUNTIME=0` 回到一步全栈）；此分支必须显式注释「rollback only」。

## 四、运行时事件契约（`eureka-runtime-event/v0.1`）

字段（P1 冻结）：`schema/run_id/seq(从1连续)/ts/elapsed_ms/event/phase_id/status(started|ok|fail|skip|degraded)/detail/evidence_ref(≥1)/terminal`（可选 `error_code/degraded/degraded_reasons/step/duration_ms/resource_snapshot`）。

事件类型：`run`、`chatbox_ready`、`prewarm_started`、`prewarm_step`、`prewarm_done`、`prewarm_degraded`、`prewarm_skipped`、`eureka_engage_started`、`eureka_step`、`eureka_ready`、`eureka_hydrated`、`eureka_error`、`eureka_cancelled`。

phase_id 实测：`run` / `prewarm`（meta） / `prewarm_step` 的 `phase_id`=步骤名（kernel|bridge|api|models|agent） / `engage`（meta） / `eureka_step` 的 `phase_id`=步骤名（activation|governance） / `governance`（eureka_ready） / `hydrate` / `runtime`（error/cancel）。

## 五、演出判定（startup_ui，冻结）

- 只读消费；seq 必须严格 +1；缺口/重复/乱序/异 run/未知 schema/未知 phase → `UNDECIDABLE`（冻结进度，不绿关）。
- `eureka_ready`（event=`eureka_ready`, status=`ok`）是唯一「进入 eureka 到达」信号。
- `prewarm_done` = 预热完成（chatbox 可用 + 资源就绪），**不是** eureka ready。
- `chatbox_ready` = chatbox 先可用，**不是** eureka ready。
- 动画完成 / 端口监听 / API listening / configHash 旧 / RC=0 / phase=idle 均**不得**触发 ready。
- 失败：`eureka_error`/`prewarm_degraded`/`prewarm_skipped` → 展示原因，不自动绿。
- 到达（可自动关闭/切到完成态）当且仅当 `eureka_ready ok`（且无致命 error）。

## 六、写面（冻结）

- 允许：`cherry-studio-v1.9/src/renderer/src/hooks/{useMadokaMode,useEurekaEngage}.ts`；按钮/提示组件 `components/Eureka/{MadokaSwitch,EurekaToggle}.tsx`（若需）；`modules/模块0_核适配层/startup_ui/**`；`test_reports/f43/p4/**`；`.trae/documents/20261203_模块0_f43P4按钮动画适配.md`。
- 禁写：main/ipc/coordinator（P1/P3）、`start_dev.py`、`public/**`、`.eureka/**`、`.trae/rules/**`、`AGENTS.md`、`current-note.md`。
- 不杀共享核/桥；dev-307 已停，不碰他实例。

## 七、假绿反例（红先证必须 FAIL）

1. 动画完成 = ready
2. `ensureReady` skip / prokaryon skip = 核就绪
3. 端口有人监听 = 本实例健康
4. API listening = 全栈 ready
5. 旧 configHash = prewarmed
6. RC=0 / phase=idle = 成功
