# F34 · B2 实现批 · P1 实施计划（改核 K-3a/K-4/K-5/K-6/K-7/K-9/K-11）

> **锚位**：f34 支线 B2 实现批「P1 实施计划」件（ledger）。
> **性质**：**只读勘察 + 计划**。本文件**不含实现代码**，不修改任何代码文件，不触 `public/**`。
> **依据**：人类 2026-10-20 批准 C-f34-1（「批准，进入实现」）；`ledger/B0_design.md` **v7**（§1.1 判据 / §1.2 动作 / §3.2 活动白名单 / §4.1 结构化取消原因 / §3.3 + N7 参数 / §十一 改核授权表）；`spec.md` §三/§四/§九；`note.md` §⑮；根 `AGENTS.md` §4.2/§4.6；`opencode/AGENTS.md`（Effect 规范 / typecheck+test 命令 / `bun run generate`）。
> **状态**：P1 计划完成 → 待主线程按「文件级改动矩阵 + 并行分组」派发；偏差点见 §八。
> **三段交接**：① 过程 = 锚点原文 + 7 个改核文件逐点取证；② 状态 = **未闭合**（计划件，未实施）；③ 结果 = 每项可行性结论 + 行号校准表 + 偏差清单（§九）。

---

## 〇、行号校准（B0 记录 vs 当前工作区）

B0 v7 的行号基于 2026-10-19 快照，工作区已漂移；**实施一律以本表为准**（重核于 2026-10-20）。

| B0 引用 | 当前实际 | 语义 |
|---|---|---|
| `task.ts:326-333` | `task.ts:322-334`（分支 327/328/329-333） | `raceFirst` 结果消费 + 取消/错误/完成分支 |
| `task.ts:284` | **未漂移** `task.ts:284` | `run: runTask().pipe(Effect.onInterrupt(() => ops.cancel(...)))` |
| `task.ts` Parameters | `task.ts:43-52`（`BaseParameterFields`）/ `56-62`（`Parameters`） | `hangWindow` 落点 |
| `prompt.ts:371` | `prompt.ts:366-377`（error 文本在 371） | handleSubtask interrupt 的 part error |
| `prompt.ts:1058` 注入即 touch | **未漂移** `prompt.ts:1058` | `session.updated` 排除依据（§3.2） |
| `processor.ts:588-589` | **未漂移** `processor.ts:587-590` | abort 清理写 `interrupted:true` |
| `core/background-job.ts:294` | **未漂移** `background-job.ts:294` | `wait` 缺 job 返回 `{timedOut:false}` 无 info |
| `core/background-job.ts:337-358` | **未漂移** `background-job.ts:337-358` | `cancel`（无 reason） |
| `eng_terminate` L9 `groups/session.ts:253-258` | `groups/session.ts:253-264` | abort 端点声明 |
| `eng_terminate` L9 `handlers/session.ts:232-235` | **未漂移** `handlers/session.ts:232-235` | abort handler（**无 requireSession**） |
| `eng_terminate` L11 `status.ts` + `schema/session-status-event.ts:9-32` | `status.ts:8-17,26-50`；`packages/schema/src/session-status-event.ts:8-47` | 活跃态 |

---

## 一、代码事实基线（逐条 file:line）

### 1.1 取消链现状

| # | 事实 | 证据 |
|---|---|---|
| F1 | `background.cancel(id)` 只置 `cancelled`，**无 reason 入参、不写 metadata** | `packages/core/src/background-job.ts:337-358`（`next.info` 仅 `status/completed_at`，343-352） |
| F2 | `Info.metadata` 是自由 `Record<string, unknown>` ⇒ **承载 reason 零 schema 变更** | `background-job.ts:9-19`（metadata 在 18） |
| F3 | `wait` 返回 `snapshot`（含 metadata 拷贝），缺 job 时 `{timedOut:false}` 且无 `info` | `background-job.ts:101-106`、`292-301`（缺 job 出口 294） |
| F4 | 运行被 interrupt（非 `cancel` 调用）时，`settle` 归为 `cancelled`，**不带 reason** | `background-job.ts:146-150`（`Cause.hasInterruptsOnly` → cancelled） |
| F5 | opencode 侧 `background/job.ts` 是 core 服务的实例化包装，`cancel` 签名需同步透传 | `packages/opencode/src/background/job.ts:12-33`（cancel 在 30） |
| F6 | `SessionRunState.cancel(sessionID)` = 先递归 `cancelBackgroundJobs`（按 `id`/`metadata.sessionId`/`metadata.parentSessionId` 传递闭包）→ 再中断 runner | `session/run-state.ts:77-86`、`111-143`（cancel 调用 130） |
| F7 | runner 的 `cancel` 是**无参**中断（无 reason 通道） | `src/effect/runner.ts`（`cancel` 分支 `Fiber.interrupt`，无参数） |
| F8 | `SessionPrompt.cancel(sessionID)` 无 reason；`ops.cancel` 同一签名 | `session/prompt.ts:102-109`、`144-150`、`152-155` |
| F9 | `session.ts` 另有一份**非等价**的 `cancelBackgroundJobs`（单层、不闭包）——P2 K-2 目标，P1 不动 | `session/session.ts:940-955` |

### 1.2 task.ts（父子信号 + 假完成）

| # | 事实 | 证据 |
|---|---|---|
| F10 | 工具元数据整对象写出：`{parentSessionId, sessionId, model, background?}`；`ctx.metadata` 会**整体替换** part 的 `metadata` | `tool/task.ts:184-194`；替换语义见 `prompt.ts:333-340`（`{...part.state, ...val}`） |
| F11 | 前台主路径 `Effect.raceFirst(wait, waitForPromotion)` → `waited.info` | `tool/task.ts:322-325` |
| F12 | **假完成**：`result` 为 `undefined`（缺 job）时穿过 327/328，落到 329-333 的 `completed` + `output:""` | `tool/task.ts:326-333` |
| F13 | 取消分支仅抛 `new Error("Task cancelled")`，**未读 `result.metadata.cancelReason`** | `tool/task.ts:328` |
| F14 | 父被中断时：`onAbort` → `ops.cancel(child)`；release 里再 `background.cancel(child)`（均无 reason） | `tool/task.ts:309-314`、`335-345`（338） |
| F15 | 非后台路径的 JSON Schema 由 `BaseParameters` 生成 ⇒ **新字段必须加进 `BaseParameterFields`** 才对模型可见 | `tool/task.ts:43-54`、`349-357`（`jsonSchema` 354） |

### 1.3 prompt.ts / processor.ts（父侧结构化 + 自扰标记）

| # | 事实 | 证据 |
|---|---|---|
| F16 | 父 task part 的 `ctx.metadata` 回调是 `updatePart({...part, state:{...part.state, ...val}})` ⇒ 传全量 metadata 即可保留 | `prompt.ts:333-340` |
| F17 | 子任务执行失败（含取消异常）被 `catchCause` 吞成 `result=undefined`，随后写 error part，`metadata` 保留 `part.state.metadata`（仅 `pending` 时清空） | `prompt.ts:350-359`、`414-428`（424） |
| F18 | 父被中断：`taskAbort.abort()`（无 reason）+ 写 `error:"Cancelled"`，**metadata 仅透传原值** | `prompt.ts:360-379`（362 / 371-374） |
| F19 | 成功分支要求 `part.state.status === "running"` 才写 completed | `prompt.ts:399-412` |
| F20 | 会话中断收尾 `finalizeInterruptedAssistant` 只写 message 级 `AbortedError`，不与 tool part 交互 | `prompt.ts:1203-1211`、`1213-1219`、`1332` |
| F21 | processor abort 清理：把在飞 tool part 标 `error:"Tool execution aborted"` + `metadata:{...metadata, interrupted:true}` | `processor.ts:571-597`（582-592） |
| F22 | 现有测试**已断言**该清理路径与 metadata 保留 | `test/session/processor-effect.test.ts:769-833`（828-830）；`test/session/prompt.test.ts:880-922`（915-916） |
| F23 | V1 tool part error 的 `metadata` 为 `Schema.optional(Schema.Record(String, Any))` ⇒ **零 schema 变更** | `packages/schema/src/v1/session.ts:292-302`（296） |

### 1.4 HTTP 面（terminate / abort）

| # | 事实 | 证据 |
|---|---|---|
| F24 | 路径常量表无 `terminate`；`abort` = `${root}/:sessionID/abort` | `groups/session.ts:78-105`（91） |
| F25 | abort 端点**只声明 `HttpApiError.BadRequest`**，未声明 NotFound | `groups/session.ts:253-264`（257） |
| F26 | abort handler **不调用 `requireSession`**，恒返回 `true` ⇒ 不存在会话也 200 | `handlers/session.ts:232-235` |
| F27 | `requireSession` 已存在且 mapStorageNotFound → 404 | `handlers/session.ts:81-83`；`errors.ts:178-190` |
| F28 | handler 注册表（需新增 `terminate`） | `handlers/session.ts:413-441` |
| F29 | 路由覆盖 harness **强制每个端点有演练**（`--fail-on-missing`），且**现断言「missing abort = 200 no-op」** | `test/server/httpapi-exercise/index.ts:1407-1415`；`package.json` `test:httpapi` |
| F30 | U0 消费方当前按 Boolean/2xx 处理 abort（无 404 分支） | `modules/模块0_核适配层/u0_kernel_adapter.py:793-807` |

### 1.5 活跃态（K-9）

| # | 事实 | 证据 |
|---|---|---|
| F31 | `Info` 三态闭集 `idle / retry / busy`；`idle` 在 `set` 时被删除（不留在 map） | `packages/schema/src/session-status-event.ts:8-30`；`session/status.ts:30-48`（42-45） |
| F32 | 检测器判据「非 idle」可直接由 `GET /session/status` 得到；`retry` 天然非 idle | `handlers/session.ts:77-79`；`groups/session.ts:48,121-131` |
| F33 | **无任何需要新增的枚举** ⇒ K-9 = **无代码改动**（见 §二 K-9） | 同上 |

---

## 二、逐项最小改动方案

> 记号：`+` 新增、`~` 改签名/分支、`⇒` 依赖。

### K-6（基础项，必须最先）`background-job.cancel` 携 reason

- **目标语义**：取消可携带结构化原因，落到 `Info.metadata.cancelReason`；`wait`/`get`/`list` 的 snapshot 自然透出。
- **当前事实**：F1/F2/F3/F5。
- **最小改动（伪 diff）**：
  - `packages/core/src/background-job.ts:96` `readonly cancel: (id: string, input?: { reason?: Record<string, unknown> }) => …`
  - `:337` `cancel` 增加 `input?`；`next.info` 增加 `...(input?.reason ? { metadata: { ...job.info.metadata, cancelReason: input.reason } } : {})`（**保留既有 metadata 键**）
  - `packages/opencode/src/background/job.ts:30` 透传 `input`。
- **风险**：① metadata 是弱契约，字段漂移无编译保护 ⇒ 由 §三 schema + 契约测试钉死；② 签名扩散仅 `wrapper`（其余调用点用位置参数，向后兼容）；③ 非 running job 的 `cancel` 走 `{info: snapshot}` 分支（342）→ 不应覆盖已有 reason（实现时只在 running→cancelled 分支写）。
- **回退**：单文件 + wrapper 两处，git 级回退；无持久化影响（job 注册表进程内存，`background-job.ts:113-119`）。
- **测试**（`packages/core/test/background-job.test.ts`）：
  - `cancel records reason in metadata`：cancel 后 `get(id).metadata.cancelReason` 全等入参；断言点 = `reason/sessionId/silenceMs/owner/source` 五字段逐键相等。
  - `cancel without reason preserves original metadata`：`{durable:false}` 原键仍在、无 `cancelReason` 键。
  - **红先证**：上述两条在改前必失败（`cancel` 不接受第二参 → 编译期即红；可另留一跑用 `as any` 传入证明运行期 metadata 缺失）。

### K-4 `session/prompt.ts` abort reason 下传 + part error 结构化

- **目标语义**：取消原因由「谁取消」带给「被取消会话」；父被中断时写进 task part 的 `metadata.cancelReason`（source 取自取消来源）。
- **当前事实**：F7/F8/F16/F18。
- **核心设计（新增最小承载）**：在 `SessionRunState`（已是取消权威）内加 **per-session 原因寄存器**（`InstanceState` 内 `Map<SessionID, CancelReason.Info>`），**不改 `Runner`**：
  - `~ Interface.cancel(sessionID, reason?)`；`~ cancelBackgroundJobs(..., reason?)`（把 reason 传给 `background.cancel`）；
  - `+ cancelReason(sessionID): Effect<Info | undefined>`（**peek，不消费**，因 processor 与 prompt 两处都要读）；
  - `onIdle`（`run-state.ts:60-63`）内 `clear(sessionID)`，防陈旧残留。
- **改动点**：
  - `prompt.ts:103` Interface / `:146` ops / `:152-155` cancel 增可选 `reason`。
  - `prompt.ts:360-379`：`const reason = (yield* state.cancelReason(sessionID)) ?? interrupted(sessionID)`；`taskAbort.abort(reason)`；error part 写 `metadata: { ...part.state.metadata, cancelReason: reason }`。
  - `task.ts:19` `TaskPromptOps.cancel(sessionID, reason?)`；`task.ts:312-314`/`:338` 传 `interrupted` reason（父被中断 → 子 job 亦带同源原因）。
- **风险**：① 新寄存器若不清会有跨回合串味 ⇒ onIdle 清理 + 单测；② `AbortSignal.reason` 的运行期支持（bun 1.3.14 / Node 22 均支持，仍列入 §七 待验）；③ 改动集中在取消入口，不改正常路径分支。
- **回退**：新增字段/参数均为可选，回退=移除寄存器与透传，行为退回 F18/F8。
- **测试**：
  - `packages/opencode/test/session/prompt.test.ts`：扩 `880` 用例为 `failed subtask preserves cancelReason on error tool state`（断言 `state.metadata.cancelReason.source === "interrupted"` 且 `sessionId` 为子会话）。
  - `packages/opencode/test/session/prompt.test.ts:1083/1107/2206` 回归：`prompt.cancel(chat.id, reason)` 后 `MessageAbortedError` 不变（断言不被新参数破坏）。
  - `packages/opencode/test/tool/task.test.ts`：`subtask interrupt propagates reason to child job`（父中断 → `jobs.get(child).metadata.cancelReason.source === "interrupted"`）。
  - **红先证**：任一改前跑，`cancelReason` 断言 `undefined` → `AssertionError`。

### K-5 `session/processor.ts` abort 清理结构化原因

- **目标语义**：被终止会话自身在飞的工具 part，其 `metadata.cancelReason` 反映**谁**终止（arbiter/engine/interrupted），供 §3.2 自扰过滤与取证。
- **当前事实**：F21/F23；`processor` 的 LayerNode deps 未含 run-state（`processor.ts:699-716`）。
- **最小改动**：
  - `+ const runState = yield* SessionRunState.Service`（layer 内）；`deps` 追加 `SessionRunState.node`。
  - `processor.ts:582-592`：`const reason = (yield* runState.cancelReason(ctx.sessionID)) ?? interrupted(ctx.sessionID)`；`metadata: { ...metadata, interrupted: true, cancelReason: reason }`。
  - 不改 `halt`/`failToolCall`（186-201 已保留 metadata，不覆盖）。
- **依赖环核查**：`run-state → session(session.ts)`；`processor → session`；`session.ts` **不** import processor / run-state ⇒ 无环（已核 import 表）。若实施期出现 TDZ/层环，回退方案 = 把寄存器抽成 `session/cancel-reason.ts`（独立 `LayerNode`），接口同形。
- **风险**：① 新增层依赖可能改变初始化顺序（LayerNode 自动排序，需跑全量 session 测试）；② 若 reason 缺失则默认 `interrupted`（保证 §3.2 过滤恒有效）。
- **测试**：`test/session/processor-effect.test.ts:769` 扩为 `mark pending tools as aborted with cancelReason`（断言 `metadata.interrupted===true` 且 `metadata.cancelReason.source` ∈ 三值、`sessionId===chat.id`）；另加 `source=arbiter 传播`（`runState.cancel(chat.id, arbiterReason)` → 该 source 落到 part）。红先证：改前 `cancelReason` 不存在。

### K-3a `tool/task.ts` 读 cancelReason + 修假完成

- **目标语义**：子会话因仲裁/引擎/中断被取消时，父拿到**可行动的结构化反馈**；**缺 job 不再静默判 completed**。
- **当前事实**：F11-F15、F16-F17。
- **最小改动（`task.ts:322-334` 分支重写，其余不动）**：
  1. `+ if (!result) return yield* Effect.fail(new Error("task job lost: <childSessionId> …"))`（**前置**，消除 F12 假完成）。
  2. `+ if (result.metadata?.cancelReason) { yield* ctx.metadata({title: params.description, metadata: {...metadata, cancelReason}}); return yield* Effect.fail(new Error(renderCancel(...))) }`（**先于** status 判断，防「cancelled 但被 settle 成 completed」的漏网）。
  3. `~ result.status === "cancelled"`：同上取 `cancelReason`（缺失则 `interrupted` 兜底），`ctx.metadata` 先写全量 metadata，再 fail 结构化文本。
  4. 文本模板（⑰ 强制语义，B0 §4.2）必须含：`child session <id> terminated: suspected hang (silent <Ns>)` + 「疑似因合法静默长工具误杀」+ 三条委派指引（①加豁免特批 ②显式优化静默脚本 ③主动引入过程/进度反馈，不得纯静默跑）+ 「大概率是基建/指引问题，不到万不得已不要轻易动用豁免特批」。
- **风险**：① 文本过长挤占上下文 ⇒ 定长模板（≤ 6 行），不拼 JSON；② `ctx.metadata` 整体替换 ⇒ **每次都必须 `...metadata`**（含 `parentSessionId/sessionId/model`）；③ 行为变化：原先「缺 job 静默完成」的路径变为失败，属预期修复，需在变更档登记。
- **回退**：分支级回退（保留 329-333 completed 分支即可）。
- **测试**（`test/tool/task.test.ts`）：
  - `cancelled task surfaces structured cancelReason`：`jobs.cancel(child, {reason})` → 断言 ① `ctx.metadata` 最后一次调用含 `cancelReason` 五字段 ② 抛错文本命中 `/child session ses_.+ suspected hang \(silent \d+s\)/` ③ 文本含三条指引关键词（`hangWindow`/`process feedback`/`delegation guidance`）。
  - `missing job is an error, not an empty completion`（`Layer.mock(BackgroundJob.Service,{wait:()=>Effect.succeed({timedOut:false})})`）→ 断言 `Effect` 失败且**不是** `<task … state="completed">` 空输出。**红先证**：改前该用例落到 completed/output=""（正是 B0 §4.1 记载的假完成）。
  - 存量回归：`task.test.ts:817-932`（取消链）不得改变 `jobs.get(child).status==="cancelled"`。

### K-7 `terminate` 端点 + abort 404

- **目标语义**：仲裁器有一个**专用、可审计、结构化回执**的终止入口；P1 **只接受 `mode:"subtree"`**，`self`/`node` ⇒ 400；不存在会话 ⇒ 404（terminate 与 abort 一致）。
- **当前事实**：F24-F30。
- **最小改动**：
  - `groups/session.ts`：`+ SessionPaths.terminate = ${root}/:sessionID/terminate`（紧随 91）；`+ TerminatePayload`（`74-76` 区）：`{ mode: Schema.Literals(["self","node","subtree"]), reason: optional(Literal("hung")), silenceMs: optional(NonNegativeInt), owner: optional(Owner) }`；`+ TerminateResult`（`{sessionId, mode:"subtree", accepted:true, requestedAt:Int, cancelReason: Schema.optional(CancelReason.Info)}`）；端点声明 `error: [HttpApiError.BadRequest, ApiNotFoundError]`（照 `get` 的 136）。
  - `handlers/session.ts`：`+ terminate`：`requireSession`（404）→ `mode !== "subtree"` ⇒ `HttpApiError.BadRequest`（400）→ 由 session 推导 owner（`projectID`/`agent`/root walk）→ 组 `cancelReason{reason:'hung', sessionId, silenceMs, owner, source:'arbiter'}` → `promptSvc.cancel(sessionID, reason)` → 返回回执（**不含 confirmed**；确认属检测器 N=5s 职责）。
  - `handlers/session.ts:232-235`：`~ abort` 先 `requireSession`（404）。
  - `handlers/session.ts:413-441`：`.handle("terminate", terminate)`。
- **风险**：① **契约连带**：HttpApi 变更 ⇒ `packages/client` 必须 `bun run generate`（K-10），否则 `check:generated` 红；② `self`/`node` 显式 400 是**故意**的（Phase-2 才实现），调用方须按 400 分支；③ abort 404 改变既有语义 → F29 用例与 U0 适配（F30）都要跟；④ 回执**不得**暗示「已确认 idle」（避免假绿）。
- **回退**：删端點 + 恢复 abort 无 requireSession（一处 handler + 一处 group + 一处 exercise）。
- **测试**：
  - `test/server/httpapi-exercise/index.ts`：`~` 1407-1415 期望改 404（`session.abort.missing`）；`+` `session.terminate`（subtree → 200 且回执 `mode==="subtree"`）、`session.terminate.self`（→400）、`session.terminate.node`（→400）、`session.terminate.missing`（→404）。红先证：改前 terminate 路由不存在（404/路由缺失）、abort missing 返回 200 → 断言失败。
  - `test/tool/task.test.ts` 复用：`terminate(subtree) 解除父阻塞`：父 task 等待子 job → handler 逻辑路径（或直接 `runState.cancel(child, arbiterReason)`）→ 断言父 task 失败文本含 reason（与 K-3a 联动）。

### K-9 活跃态（结论：**P1 无代码改动**）

- **目标语义**：`/session/status` 的「非 idle」即活跃；`retry` 计入无活动（N6 人类裁 A）。
- **事实**：F31-F33 — 三态闭集已足够，`busy(s) := type !== "idle"` 无需新增枚举/事件。
- **最小改动**：**无**（不新增 `session-status-event` 枚举，避免 Protocol 变更与无消费者表面 —— 符合 demand-first）。
- **风险**：无；**唯一风险是把「不需要改」误记为「已实现」** ⇒ 因此要求一条钉死判据的测试。
- **测试**：`+ packages/opencode/test/session/status.test.ts`（新增小文件）：断言 `SessionStatus.Info` 可解码 `{type:"busy"}` 与 `{type:"retry",attempt,message,next}`，且 `status.get()` 对未设会话返回 `{type:"idle"}`（→ 检测器 `type!=="idle"` 判据的契约锚）。红先证：不适用布尔判定，改写为「若未来把 retry 移出闭集，该测试必炸」的守门断言。

### K-11 per-task `hangWindow`

- **目标语义**：允许调用方**自填**窗口（默认 15min），越权突破须显式；核只做**承载 + 校验**，审计落 U1（N7）。
- **当前事实**：F15；`Schema.Int` / `Schema.isGreaterThanOrEqualTo` 在仓库已有先例（`tool/lsp.ts:26-29`；`core/src/tool/webfetch.ts:25`）；`ToolJsonSchema.fromSchema` 会把 `check` 映射为 `minimum/maximum`（`tool/json-schema.ts:12-21,83-85`）。
- **最小改动**：
  - `task.ts:43-52` `BaseParameterFields` `+ hangWindow: Schema.optional(Schema.Int.check(Schema.isGreaterThanOrEqualTo(1000), Schema.isLessThanOrEqualTo(86_400_000)).annotate({description:"…milliseconds; default 900000 (15min); per-task exemption, audited"}))`（**进 Base 字段**，非后台路径 jsonSchema 才可见，F15）。
  - `task.ts:184-189` metadata `+ ...(params.hangWindow ? { hangWindowMs: params.hangWindow } : {})`（`ctx.metadata` 与 `background.start(metadata)` 共用 ⇒ 父 task part 的 `metadata` **与** job `Info.metadata` 双向可读）。
  - 检测器读取路径：**父 task part `state.input.hangWindow`（主）/ `state.metadata.hangWindowMs`（备）**（`processor.ts:330-352` 已把 args 写入 `state.input`）。
- **审计留痕（N7）**：核**不**写 U1；F34-D 检测器读到 `hangWindowMs` 后写 `{hang_window_ms, tree_root_id, ts}`（B0 §十五-⑤）——**但受 §八 D-5 阻塞**（U1 schema `additionalProperties:false`）。
- **风险**：① 单位歧义（ms vs min）⇒ 参数名保持 `hangWindow`，metadata 键强制 `hangWindowMs` 消歧；② 源侧无上限会让机制失效 ⇒ 采用 24h 上限（**D-3 待裁**）；③ 模型自填被滥用 ⇒ 审计 + 后续档位策略。
- **测试**：`test/tool/task.test.ts`：`hangWindow is carried to part and job metadata`（传 `60_000` → `jobs.get(child).metadata.hangWindowMs === 60000` 且 `ctx.metadata` 末次含同键）；`invalid hangWindow is rejected`（`0` / 负数 / `1.5` → 参数校验失败，不 spawn 子会话）。红先证：改前字段不存在（decode 丢键 / 严格 schema 拒绝未知键）。

---

## 三、单一 `cancelReason` schema：落点与 TS 定义

**落点（建议）**：`packages/schema/src/cancel-reason.ts`（**最底层 wire/storage 契约**，可被 server/core 同时消费；避免把契约塞进 core 或 opencode 造成反向依赖）。命名空间自导出：`export * as CancelReason from "./cancel-reason"`。

```ts
// 语义定义（非实现代码，仅字段契约）
Source = Literals(["arbiter", "engine", "interrupted"])
Owner  = Struct({ projectId: String, agent: optional(String), treeRootId: String })
Info   = Struct({
  reason: Literal("hung"),                 // ← 见 D-1（是否扩为 hung|interrupted）
  sessionId: SessionID,
  silenceMs: NonNegativeInt,
  owner: Owner,                            // ← 见 D-2（是否 optional）
  source: Source,
})
```

- **写入时保留既有键**（B0 §4.1 硬要求）：任何 `ctx.metadata(...)`/`info.metadata` 写入点一律 `{ ...existing, cancelReason }`；实施点 = `task.ts:184-194`、`prompt.ts:333-340 调用方`、`prompt.ts:371-374`、`processor.ts:582-592`、`background-job.ts:343-352`。
- **四处一致**（`tests_v6_delta §三`）：`task.ts`（父信号）/ `prompt.ts`（父 part）/ `processor.ts`（本会话 part）/ `background-job.ts`（job Info）全部引用同一 `CancelReason.Info`。
- **零 schema 变更成立**：承载面是 `Info.metadata`（自由 `Record`，F2）与 V1 tool part `metadata`（自由 `Record`，F23）⇒ **不触 `public/schema`**。
- **与 `public/schema/subagent_signal` 的分工**：本 schema 是**核内/机→机**载体；⑨ 的 `notification + payload` 属 F34-E/D 的信号出口，走 **s0601**，**不在 P1**。

---

## 四、`hangWindow` per-task 参数（汇总）

| 面 | 内容 |
|---|---|
| Schema 字段 | `task` 工具 `hangWindow`（`BaseParameterFields`，可选整数，建议范围 `[1000, 86_400_000]` ms） |
| 缺省语义 | 未填 = 15min（`900000`）。**核不实现默认值**，由检测器按缺省窗口应用（核只承载，避免双默认源） |
| 校验 | decode 期 fail-loud（`Schema.Int` + `>=1000` + 上限）；非法参数 → 工具参数错误，不 spawn |
| 持久化 | 父 task part：`state.input.hangWindow`（原始 args，`processor.ts:330-352`）+ `state.metadata.hangWindowMs`（`task.ts:191-194`）；job：`Info.metadata.hangWindowMs`（`:272-276`） |
| 审计 | **检测器侧**写 U1（`hang_window_ms` + `tree_root_id` + `ts`）；核内仅 `Effect.logInfo` 记录（可选，不落 U1 契约字段）→ 受 D-5 约束 |
| 检测器读取 | ① 由父 part metadata 的 `sessionId` 绑定到子会话 → 取 `hangWindow`；② 无父 part（根/历史）→ 默认窗口 |

---

## 五、文件级改动矩阵 + 并行分组

| # | 文件 | K-项 | 变更性质 | 串/并约束 |
|---|---|---|---|---|
| A1 | `packages/schema/src/cancel-reason.ts`（+ `index` 投影按需） | K-4/K-5/K-6/K-7 | 新增契约模块 | **G0 首件**（其余全依赖） |
| A2 | `packages/core/src/background-job.ts` | K-6 | 签名 + metadata 写入 | G0（依赖 A1 的类型仅作 `Record`，可先做） |
| A3 | `packages/opencode/src/background/job.ts` | K-6 | 包装透传 | **串行于 A2**（同签名） |
| B1 | `packages/opencode/src/session/run-state.ts` | K-4 | 寄存器 + `cancel(reason?)` + `cancelBackgroundJobs(reason?)` | **串行于 A2/A3** |
| B2 | `packages/opencode/src/session/prompt.ts` | K-4 | `cancel` 签名 + interrupt 分支 + part metadata | 串行于 B1；与 C1 共享 `TaskPromptOps.cancel` 签名 |
| C1 | `packages/opencode/src/tool/task.ts` | **K-3a + K-11** | 分支重写 + schema 字段 + metadata | **同文件串行**（K-3a/K-11 必须同批）；依赖 B2 的签名 |
| C2 | `packages/opencode/src/session/processor.ts` | K-5 | 清理分支 + LayerNode dep | **可与 C1 并行**（不同文件，均依赖 B1） |
| D1 | `.../httpapi/groups/session.ts` | K-7 | 路径/载荷/端点 | 依赖 A1 + B2 签名 |
| D2 | `.../httpapi/handlers/session.ts` | K-7 | terminate + abort requireSession + 注册 | **串行于 D1** |
| E1 | `packages/opencode/test/server/httpapi-exercise/index.ts` | K-7 | 期望改写 + 新演练 | 串行于 D2 |
| E2 | `packages/opencode/test/tool/task.test.ts` | K-3a/K-4/K-11 | 新增/扩用例 | 与 C1/C2 同批 |
| E3 | `packages/opencode/test/session/prompt.test.ts` | K-4 | 扩 880 / 回归 1083 | 与 B2 同批 |
| E4 | `packages/opencode/test/session/processor-effect.test.ts` | K-5 | 扩 769 | 与 C2 同批 |
| E5 | `packages/opencode/test/session/status.test.ts` | K-9 | 新增小测试 | 独立（可任意时刻） |
| E6 | `packages/core/test/background-job.test.ts` | K-6 | 新增 2 用例 | 与 A2 同批 |
| F1 | `packages/client/src/generated/**` | K-10 | **再生成**（禁手改） | **最后**（D1/D2 完成后） |

**可并行分组（建议）**

- **G0（地基，串行）**：A1 → A2 → A3。
- **G1（双支并行）**：B1 → {B2, E3} ∥ {C2, E4}；C1 待 B2 完成后单独开工（`task.ts` 同文件承载 K-3a+K-11）。
- **G2（HTTP，串行）**：D1 → D2 → E1。
- **G3（收口）**：E2/E5/E6 汇总 → F1 `bun run generate` → 全量 typecheck + 定向测试。
- **冲突点**：`prompt.ts ∩ task.ts` 的 `TaskPromptOps.cancel` 签名必须**一次改完**（B2+C1 同批提交），否则中间态 typecheck 红。

---

## 六、验证命令清单（**不得从仓库根跑**）

> 本机已实测 `bun --version` = **1.3.14**，可直接在包目录调用；若遇安全层拦截 `node.exe`，按根 `AGENTS.md` 用 Python `subprocess` 绕行。

```powershell
# core 层
cd D:\eureka_agent\opencode\packages\core
bun typecheck
bun test test/background-job.test.ts

# opencode 层
cd D:\eureka_agent\opencode\packages\opencode
bun typecheck
bun test test/tool/task.test.ts
bun test test/session/prompt.test.ts
bun test test/session/processor-effect.test.ts
bun test test/session/status.test.ts
bun run test:httpapi              # 覆盖/授权/effect 三模式，含 --fail-on-missing

# 客户端再生成（契约连带，禁手改 generated）
cd D:\eureka_agent\opencode\packages\client
bun run generate
bun typecheck
bun run check:generated           # 生成物稳定（git diff 为空）

# 回归（可选，收口批）
cd D:\eureka_agent\opencode\packages\opencode
bun test test/session
```

- 单次测试/复跑 **≤5min**（根 `AGENTS.md` §4.16）；若某文件超时，拆文件跑。
- 禁止 `tsc` 直调（`opencode/AGENTS.md` Type Checking）。

---

## 七、明确「当前不可判定」项

| # | 项 | 为何不可判定 | 影响 | 处置 |
|---|---|---|---|---|
| U-1 | `abort` 对**悬挂工具**（bash 子进程持有 stdout / loop 已退出）的实际生效性 | B0 §十-1 未验证；fiber interrupt 能否终止子进程取决于工具 scope finalizer，静态不可读 | K-7 只保证「发出终止 + 父解除阻塞」，不保证「子进程被收割」 | B3 通道 B（case 0/A）实测；P1 文档中不得声称已杀子进程 |
| U-2 | case 1（子任务已完成、父未恢复）根因是否被 K-3a 覆盖 | 该形态父侧根本无 part 前进，可能落在 job 竞态/`waitForPromotion` 之外 | P1 不承诺修复 case 1；由检测器 terminate 父解链 | 保留为 B3/B4 复验项 |
| U-3 | `AbortSignal.reason` 在本工程实际运行栈（bun/Electron node）全链路可用 | 未在本仓运行期验证 | K-4 的 reason 下传可用性 | 实施首日加一条最小单测（`abort(reason)`→listener 读 `event.reason`）；失败则退回「listener 内读寄存器」 |
| U-4 | `owner.treeRootId` 跨 parent 链推导在 V2/local placement 下是否恒一致 | `Session.Info.parentID` 语义在 V2 迁移期未有专门验证 | K-7 回执的 owner 可能为空/错根 | 实施时以 `session.get` 链为准 + 失败降级 `treeRootId = sessionID`；B3 对账验证 |
| U-5 | `cancelBackgroundJobs` 扫描与 job 创建之间的竞态（产生「cancelled 但无 reason」的 job） | 时序窗口未实测 | 父可能收到缺失 reason 的取消（K-3a 有 `interrupted` 兜底） | 兜底已覆盖；真实窗口留 B3 观测 |
| U-6 | `bun run generate` 在本机依赖完整可用 | 未执行（计划期只读） | K-10 阻塞风险 | 实施批首日先跑一次空生成，确认生成物无 diff |
| U-7 | `retry` 期间 `/session/status` 是否可能被并发覆盖成 idle（N6 判据稳定性） | 需真实 provider 长重试窗口 | 检测器可能漏判 1 个窗口 | N6 用例（A-N6）在 B3 覆盖 |

---

## 八、需人类 / 主线程裁决的偏差点

| # | 偏差 | 现状冲突 | 建议 | 若不裁的后果 |
|---|---|---|---|---|
| **D-1** | `cancelReason.reason` 闭集 | B0 §4.1 只写 `reason:'hung'`；但 §3.2 要求 `source` 可为 `interrupted`（用户停止/父中断）——把用户停止标成 `hung` 是**语义错标** | **扩为 `Literal("hung") \| Literal("interrupted")`**（仍单一 schema）；`engine` 沿用 `hung` | 用户停止会被父/取证侧误读为「疑似卡死」 |
| **D-2** | `owner` / `silenceMs` 是否必填 | B0 列出两字段但未说「非仲裁路径」怎么填 | **必填 + 核内推导**：`owner` 由 `Session.Info`（`projectID`/`agent`）+ parent 链推导；非 hung 路径 `silenceMs=0` 并在文档注明「0 = 不适用」 | 要么实现不了（字段缺失 decode 失败），要么字段名存实亡 |
| **D-3** | `hangWindow` 单位与上限 | B0 只说「默认 15min、可特批突破」，未定单位/上限；测试需 30~60s 短窗 ⇒ 下限不能是 15min | **单位 = ms**；范围 `[1000, 86_400_000]`（24h 上限） | 单位歧义会导致 15min 被当 15ms；无上限等于机制可被单参数废掉 |
| **D-4** | `source:"engine"` 的**生产者**未定义 | B0 闭集含 `engine`，但未说谁产生；P1 内实际只有 arbiter（terminate）与 interrupted（用户/父中断） | **P1 只定义枚举、不设生产者**（Phase-2 级联抑制 K-3b 接入时再用） | 若强行造生产者，会引入无消费者的分支 |
| **D-5** | N7 审计字段落 U1 | `public/schema/governance_event_log.schema.json:8` **`additionalProperties:false`** 且 `event_type` 为五类闭集 ⇒ `hang_window_ms`/`tree_root_id` **无法**合法写入 | 二选一：**(a)** 检测器把三字段写入 `decision`/`rationale` 文本（可 grep、零契约变更）；**(b)** 走 **s0601** 增可选属性（干净但需 Geist+人类） | N7 的「账本可检索」验收会**直接红** |
| **D-6** | K-9 落地形态 | 授权表把 K-9 列为 P1 改核项，但结论是「无需改枚举」 | **记为「授权已核、结论无改动」**，仅补一条守门测试 | 交付时 K-9 看起来「没做」 |
| **D-7** | abort 404 的下游冲击 | F29（exercise 现断言 200 no-op）+ F30（U0 无 404 分支） | P1 **按 B0 改 404**，同步改 exercise；U0 适配登记到 F34-D 实现批 | 不改 exercise → `test:httpapi` 红；不改 U0 → 运行期把 404 当连接错误 |
| **D-8** | `hangWindow` 是否由**核**决定默认值 | 检测器（Python）与核双默认源会漂移 | **核不设默认**：缺省即「未声明」，检测器按 15min 应用 | 双默认源必然漂移 |

---

## 九、逐项可行性结论（供主线程排批）

| K | 结论 | 理由（一句） |
|---|---|---|
| **K-6** | ✅ 可行（地基，先做） | 自由 metadata + 向后兼容可选参，两文件，无 schema 变更 |
| **K-4** | ✅ 可行（含 1 处新承载） | 需在 `SessionRunState` 加 per-session 原因寄存器；`Runner` 不动；签名扩散 3 处需同批 |
| **K-5** | ✅ 可行 | 依赖 K-4 寄存器 + 新增一层依赖；现有清理测试可直接扩展 |
| **K-3a** | ✅ 可行（含行为变更） | 分支重写 + 假完成修复；行为变化须在变更档登记 |
| **K-7** | ✅ 可行（含契约连带） | 新端点 + abort 404；**必须**同批改 `httpapi-exercise` 与跑 `generate` |
| **K-9** | ⚪ 无需改动（授权已核） | 三态闭集即满足「非 idle = 活跃」；仅补守门测试 |
| **K-11** | ✅ 可行（审计面受阻） | 核只承载/校验；N7 账本受 D-5 阻塞 |

**未闭合项（本计划不覆盖）**：`graceMs/confirmMs` 与 `subagent_signal payload`（s0601，P2/契约批）；检测器本体（F34-D）；U0 适配（F34-D/E）；`K-1/K-2/K-3b`（P2）。

**交接待续**：主线程确认 §八 D-1/D-2/D-3/D-5 后 → 按 §五 G0→G1→G2→G3 派发 → 每项闭合须附「红先证两跑」+ 器械自检证据（根 `AGENTS.md` §4.13）。

---

*文件：`ledger/P1_impl_plan.md`｜2026-10-20｜只读勘察 + 计划（未实施）｜依据 `B0_design.md` v7*


---

## 十、主线程裁定（2026-10-20，C-f34-1 批准后）

| # | 裁定 | 理由 |
|---|---|---|
| D-1 | **采纳**：
eason 扩为 hung \| interrupted（仍单一 schema；engine 沿用 hung） | source 已区分来源；把用户停止标成 hung 会让父/取证误读为疑似卡死 |
| D-2 | **采纳**：owner/silenceMs 必填 + 核内推导；非 hung 路径 silenceMs=0（文档注明 0=不适用） | 避免字段名存实亡或 decode 失败 |
| D-3 | **采纳**：单位 ms；范围 [1000, 86_400_000] | 测试需 30–60s 短窗；24h 上限防机制被单参数废掉 |
| D-4 | **采纳**：P1 只定义 engine 枚举、不设生产者 | 无消费者的分支不引入；Phase-2 K-3b 接入 |
| D-5 | **采纳 (a)**：N7 审计写 U1 decision/rationale 文本（可 grep，零契约变更）；s0601 增属性留后续 | 避免 P1 被契约变更阻塞；审计可检索性保留 |
| D-6 | **采纳**：K-9 记「授权已核、无代码改动」+ 守门测试 | 三态闭集已满足判据 |
| D-7 | **采纳**：P1 按 B0 改 abort 404 + 同步 exercise；U0 404 分支登记到 F34-D 实现批 | 契约一致性优先；U0 属产品侧适配 |
| D-8 | **采纳**：核不设默认窗口；缺省 = 未声明，检测器按 15min 应用 | 避免双默认源漂移 |

> 执行分组 = §五 G0 → G1 → G2 → G3；每项闭合附红先证两跑 + 器械自检证据。
