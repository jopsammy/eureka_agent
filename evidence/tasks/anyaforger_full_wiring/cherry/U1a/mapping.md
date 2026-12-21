# U1a · canonical 四轴 / 三态 ↔ UI / registry / blackbox 词汇映射表

> 契约源：`public/schema/terminal/session_state_view.schema.json` 1.4.0（顶层 6 轴键 + `axes`）、`public/schema/session/session_lifecycle.schema.json` 2.0.0、`public/schema/module17/state_envelope.schema.json` 1.0.0。
> 纪律：`axes` 在场为权威结构化投影；缺失兼容顶层 6 轴键；再缺失兼容 legacy。缺失轴一律 null（不臆造）；`unknown≠dead`、不可判定不当终态/死亡。

## 1. canonical 四轴 + terminal_resumable

| canonical 字段 | 值域 | `useSessionStatusView` (U1a) | Cherry 状态徽标 / 模块12 props | `subagentStateRegistry` (U1a) | blackbox（仅观察） |
|---|---|---|---|---|---|
| `lifecycle` | starting / running / completed / failed / interrupted | `deriveSessionStatusAxes().lifecycle` / `SessionStatusSnapshot.lifecycle`；`axes.lifecycle` 优先顶层 `lifecycle` | `SessionStatusStrip.lifecycle`（canonical `Lifecycle`） | `succeeded↔completed`、`failed↔failed`、`cancelled↔interrupted(resumable=false)`；`interrupted(resumable=true)→blocked`（等待，非终态） | `SessionStatus.succeeded/failed/cancelled` 仅观测投影；**不冒充** canonical truth，不驱动 lifecycle |
| `liveness` | active / suspended / stalled（仅 running 非空） | `sessionStatus.liveness`；仅 `running` 有效，否则 null | `SessionStatusStrip.liveness` | `blocked` 承载合法等待（awaiting_human / 可续中断等待）；stalled 属运行判定不在 registry 编造 | 无此轴（观测词汇仅 `ACTIVE/IDLE/...`） |
| `suspend_kind` | task / question / io / phase（仅 suspended 非空） | `sessionStatus.suspendKind`（snake `suspend_kind` + camel 兼容） | `SessionStatusStrip.suspendKind`；question=等待人工确认 | `awaiting_human`/`recovery_required`/`submitted`/`decision_approved` → `blocked` | 无此轴 |
| `transport` | normal / reconnecting / abnormal / disconnected_confirmed | `axes.transport` 在场覆盖 `/healthz.comm` 聚合值；否则 `aggregateTransportHealth` | `SessionStatusStrip.transport`（`abnormal` 仅此轴） | 不参与 registry 判死（transport-never-terminal） | `FiveState.UNKNOWN` 不可观测→绝不映射 `disconnected_confirmed` |
| `terminal_resumable` | true / false / null（仅 interrupted 有意义；null=不可判定/legacy 未回填） | `sessionStatus.resumable`（三态保真；`axes` 在场时不回落顶层） | `SessionStatusStrip.resumable` → 可续/不可续/未知标签 | true→`blocked`（自动续跑等待/可重开）；false→`cancelled`；null→no-op（不臆测永久）；canonical terminal：true→blocked、false→cancelled、null→blocked、legacy 缺字段→cancelled 兼容 | `SessionStatus.cancelled` 对齐 `interrupted+terminal_resumable=false` |
| `run_id` | `rs<seq>` / null | `sessionStatus.runId`（正则 `^rs[0-9]+$`，漂移→null） | additive 透传给 `SessionStatusStrip`（U1b 可选消费） | terminal run 身份门沿用既有 `run_start_seq`/`rs<seq>` 语义 | 不消费 |
| `axes` 对象 | canonical 结构化投影（含 observer/coverage/progress/...） | 在场即权威：缺失轴=null，不回退顶层；非法 lifecycle→fail-closed null + `lifecycleUndecided` | additive 透传 `axesSource` / `lifecycleUndecided` | `mapCanonicalTerminal`/`readCanonicalResumable` 读 `axes.terminal_resumable` 优先 | 不消费 |

## 2. interrupted 三态全链（U1a）

| 输入 | `mapInterruptedStatus` / `mapMadokaStatus(status,resumable)` | registry ingest / canonical terminal | subagentCallbacks finish | subagentCallbacks restored 治理反查 | terminalFacts | 恢复帧（`resumed`） |
|---|---|---|---|---|---|---|
| `interrupted(resumable=true)` | `{to:'blocked'}`（非终态、可重开） | `blocked`（waiting；resumed 可重开回 running） | 不落终态、块保持 WRITING、不写 fact | 不覆盖为 cancelled，registry 经重开原语→blocked | **不写 fact** | `reopenMadokaStatus('running')` → running（与 blocked 自洽） |
| `interrupted(resumable=false)` | `{to:'cancelled'}` | `cancelled` 终态 | 块 CANCELLED + registry cancelled | 覆盖为 CANCELLED + registry cancelled | 可写 cancelled fact（永久） | 永久终态（旧 run 不封新 run，run 门沿用） |
| `interrupted(resumable=null)` | `null`（不臆测永久） | no-op（保持原态/不转终态） | 不写块、不转终态（fail-closed） | 保持第三态 UNKNOWN（不 CANCELLED） | **不写 fact** | 待新证据 |
| legacy `interrupted`（无 resumable 字段） | `{to:'cancelled'}`（既有三源同表兼容） | legacy canonical terminal → `cancelled`（D6 基线） | 既有行为 | 既有行为 | 既有行为 | 既有行为 |

## 3. unknown / 未判定边界

| 语义 | 位置 | 处理 |
|---|---|---|
| canonical lifecycle 不可判定 | `session_state_view` lifecycle=null/`unknown`/`state=unavailable`/`axes` 非法 | `deriveSessionStatusAxes()=null` + `isLifecycleEvidenceUndecidable()=true`；snapshot `lifecycleUndecided=true`，保留上一帧；**不当 failed/dead** |
| registry `SubagentState.unknown` | `subagentState.ts` 9 态终态（可逆，未判定） | 仅 registry 语义；不用于承载 interrupted(resumable=null)（映射 null no-op）；不冒充 lifecycle |
| legacy `SessionLifecycle` 并集 | module12 `session-status`（类型归 U1b 写面） | U1a 兼容边界：legacy `suspended` → 投影 `running+suspended`；legacy `abnormal` **仅属 transport**，永不作为 lifecycle（无其它证据则 null） |
| blackbox `SessionStatus.unknown` / `FiveState.UNKNOWN` | `src/main/services/blackbox/index.ts` | 观测判定：不可观测/fail-closed；`unknown≠dead`；不映射 `disconnected_confirmed`、不参与运行期防呆/不判死 |

## 4. blackbox 仅观察声明（`BLACKBOX_LEXICON_ALIGNMENT`）

- `observeOnly=true` / `canonicalTruth=false` / `runtimeDefense=false`；
- `SessionStatus`（idle/opening/running/stopping/succeeded/failed/cancelled/unknown）与 `FiveState`（ACTIVE/IDLE/ABSENT/UNKNOWN/FAILED）**仅观测词汇**，不冒充 canonical 四轴真相；不新增 kill/terminate/写终态路径；
- `FiveState.FAILED` = 探针观测失败（非会话终态、不写 lifecycle）；`FiveState.UNKNOWN` = 不可观测（不映射 `disconnected_confirmed`）。
