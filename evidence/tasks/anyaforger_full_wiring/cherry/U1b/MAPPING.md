# U1b 状态词汇映射表（canonical 四轴/三态 ↔ 模块12/模块10 词汇）

> 日期：2026-12-15 · 叶 U1b（anyaforger-full-wiring / Cherry 分支）
> 契约真相源：`public/schema/session/session_lifecycle.schema.json` 2.0.0；`public/schema/terminal/session_state_view.schema.json` 1.4.0；`public/schema/module17/state_envelope.schema.json` 1.0.0。

## 0. canonical 轴（唯一状态真相，U1b 只消费不定义）

| 轴 | 值域 |
|---|---|
| `lifecycle` | `starting` / `running` / `completed` / `failed` / `interrupted` |
| `liveness` | `active` / `suspended` / `stalled`（仅 `lifecycle=running` 非空） |
| `suspend_kind` | `task` / `question` / `io` / `phase`（仅 `liveness=suspended` 非空） |
| `transport` | `normal` / `reconnecting` / `abnormal` / `disconnected_confirmed`（与 lifecycle 正交，永不改写 lifecycle） |
| `terminal_resumable` | `true`（可续）/ `false`（用户显式 stop 永久不可续）/ `null`（不可判定/legacy 未回填，不臆测；仅 `interrupted` 有意义） |

不变量：`unknown≠dead` / `slow≠dead` / `transport-never-terminal` / `closed≠dead`；`unknown` 不可判定不得压扁为终态。

## 1. 模块12 `SessionStatusView`（`sessionStatusView.ts` / `SessionStatusStrip.tsx`）

消费优先级：`axes` 在场优先（仅 canonical 5 值；缺失/越域 → `unknown`/null，不回退、不臆造）→ 顶层 6 键兼容（`lifecycle`/`liveness`/`suspend_kind|suspendKind`/`terminal_resumable|terminalResumable|resumable`/`transport`）→ 缺失保守 null。

| canonical 输入 | 视图投影（`computeSessionStatusView`） |
|---|---|
| `axes.lifecycle=starting` | `lifecycleKind=starting`，非终态 |
| `axes.lifecycle=running` + `liveness=active` | `lifecycleKind=running`，`livenessKind=active`，无进度横幅（回退传输横幅） |
| `axes.lifecycle=running` + `liveness=suspended` + `suspend_kind=task` | `banner=等待中：同步等待子任务`，非终态 |
| 同 + `suspend_kind=question` | `banner=等待中：等待人工确认`（等待人类） |
| 同 + `suspend_kind=io` / `phase` | `banner=等待中：等待外部 IO` / `等待中：阶段等待` |
| `axes.lifecycle=running` + `liveness=stalled` | `banner=无进展，即将收口为中断`，非终态 |
| `axes.lifecycle=completed/failed` | `lifecycleTerminal=true`，`livenessKind/suspendKind/terminalResumable=null`，`banner=null` |
| `axes.lifecycle=interrupted` + `terminal_resumable=true` | `terminalResumable=true`，`canResume=true`，标签`中断（可续）` |
| `axes.lifecycle=interrupted` + `terminal_resumable=false` | `terminalResumable=false`，`canResume=false`，标签`中断（不可续）` |
| `axes.lifecycle=interrupted` + `terminal_resumable=null` | `terminalResumable=null`，`canResume=false`，标签`中断`（不伪造可续/不可续） |
| `axes` 在场但 `lifecycle` 缺失/非 canonical（含 legacy `suspended`/`abnormal`） | `lifecycleKind=unknown`，`lifecycleTerminal=false`，`banner=状态不明（不可判定）` |
| 顶层 legacy `lifecycle=suspended` | 兼容：标签`等待中（同步 task）`，非终态（仅顶层 legacy 路径，canonical axes 不产出） |
| 顶层 legacy `lifecycle=abnormal` | 兼容：`banner=不可观测，恢复中…`（仅顶层 legacy 路径，canonical axes 不产出） |
| 顶层 legacy `lifecycle=unknown` | `lifecycleKind=unknown`，非终态 |
| `axes.transport=abnormal/disconnected_confirmed` + 任意 lifecycle | 只影响 `transportKind`/`degraded`/传输横幅；**不改写** `lifecycleKind` |

## 2. 模块12 `ClusterTreeCardModel`：`NodeLifecycle` 映射边界

`NODE_LIFECYCLE_GRANULARITY = 'lifecycle-only'`：`NodeLifecycle` 粒度只到 lifecycle，不承载 `liveness`/`suspend_kind`；映射结果显式 `liveness: null` / `suspendKind: null`（不臆造 active/suspended/stalled）。

| `NodeLifecycle` (+ `NodeStoppedReason`) | `nodeLifecycleToKernelLifecycle` → canonical 投影 |
|---|---|
| `preparing` | `{ lifecycle:'starting', resumable:null, liveness:null, suspendKind:null }` |
| `running` | `{ lifecycle:'running', resumable:null, liveness:null, suspendKind:null }`（进度子轴不在此粒度） |
| `stopped` + `completed` | `{ lifecycle:'completed', resumable:null, liveness:null, suspendKind:null }` |
| `stopped` + `failed` | `{ lifecycle:'failed', resumable:null, liveness:null, suspendKind:null }` |
| `stopped` + `terminated` | `{ lifecycle:'interrupted', resumable:false, liveness:null, suspendKind:null }` |
| `stopped` + `human_terminated` | `{ lifecycle:'interrupted', resumable:false, liveness:null, suspendKind:null }` |
| `stopped` + `mechanical_stop` | `{ lifecycle:'interrupted', resumable:null, liveness:null, suspendKind:null }` |
| `stopped` + 无原因 | `{ lifecycle:'interrupted', resumable:null, liveness:null, suspendKind:null }` |
| `unknown` | `{ lifecycle:'unknown', resumable:null, liveness:null, suspendKind:null }`（未判定，不压扁） |

边界：`canReviveLifecycle(lifecycle)` 仅为 UI 复活入口门（仅 `stopped` true），**不是** canonical 死亡/可续判据（canonical 可续 = `interrupted ∧ terminal_resumable===true`）。`NodeLifecycle` 投影不含 legacy `suspended`/`abnormal`。

### `SubagentState`（模块12 既有 `domain/state.ts` 9 态；U1b 未改其状态机）

| `SubagentState` | `lifecycleOfRunState` → `NodeLifecycle` | 备注（baseline B-1/B-2） |
|---|---|---|
| `requested/spawning/running/blocked/settling` | `running` | `blocked` 的合法等待语义需上游 `lifecycle=running+liveness=suspended+suspend_kind` 承载；`NodeLifecycle` 无 liveness 粒度 |
| `succeeded` | `stopped` + `completed` | → canonical `completed` |
| `failed` | `stopped` + `failed` | → canonical `failed` |
| `cancelled` | `stopped` + `terminated`/`human_terminated`（cause 可覆盖） | → canonical `interrupted(resumable=false)` |
| `unknown` | `unknown`（绝不 stopped） | registry 侧 `unknown` 为唯一可逆终态；与会话 `lifecycle` 未判定**同名异义**（U1a/cherry registry 边界）；U1b 不将其当 canonical 死亡/终态判据 |

## 3. 模块10 黑盒（仅观察/非关键路径；不参与运行期防呆、不构成死亡证据源、不判死/不写终态）

显式常量（`collector/types.ts`）：`BLACKBOX_NON_CRITICAL_PATH = true`、`BLACKBOX_IS_DEATH_EVIDENCE_SOURCE = false`、`BLACKBOX_SESSION_STATUS_DOMAIN = 'observation-only'`；映射均带 `observationOnly: true`。

| `SessionStatus`（8 态，观测域） | `mapSessionStatusToCanonicalAxes` → canonical 投影（仅词汇对齐） |
|---|---|
| `idle` | `{ lifecycle:'starting', terminalResumable:null, observationOnly:true }` |
| `opening` | `{ lifecycle:'starting', terminalResumable:null, observationOnly:true }` |
| `running` | `{ lifecycle:'running', terminalResumable:null, observationOnly:true }` |
| `stopping` | `{ lifecycle:'running', terminalResumable:null, observationOnly:true }`（非终态过渡） |
| `succeeded` | `{ lifecycle:'completed', terminalResumable:null, observationOnly:true }` |
| `failed` | `{ lifecycle:'failed', terminalResumable:null, observationOnly:true }` |
| `cancelled` | `{ lifecycle:'interrupted', terminalResumable:false, observationOnly:true }`（人类/治理终止，不折成 failed/succeeded） |
| `unknown` | `{ lifecycle:null, terminalResumable:null, observationOnly:true }`（观测未知，不判死/不压终态） |
| 词表外 | fail-closed 回退 `unknown` 投影 |

`panelModel.ts`：`PanelSessionView.status` 保留原值透传；新增 `canonical` 字段挂上述投影。`orchestrator.ts`：仅注释对齐，行为零变（cancelled/unknown 原值透传、activeCount 不计、无 terminate/kill/writeTerminal 能力）。

### `FiveState`（探针/模块矩阵观测判定词表）

| `FiveState` | canonical 边界（`FIVE_STATE_CANONICAL_BOUNDARY`） |
|---|---|
| `ACTIVE` / `IDLE` / `ABSENT` | `domain=probe_observation`，`canonicalLifecycle=not_applicable`，`terminal=false`，`deathEvidence=false` |
| `UNKNOWN` | 同上；观测未知/不可判定（`unknown≠dead`；非死亡证据，不压终态） |
| `FAILED` | 同上；探针判定失败（`tcp_refused`/`http_5xx` 等；不冒充 canonical `lifecycle=failed`，非死亡证据） |

**「仅观察不判死」声明**：模块10 全部词汇/映射仅用于观测面呈现与跨报告消除同名异义；黑盒不得作为运行期防呆输入、不得判死/终止/写会话终态、不得作为任何独立死亡证据来源；canonical 判死仅来自独立死亡证据（核/治理 policy）。
