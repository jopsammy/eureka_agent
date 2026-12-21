# f34 · B0 v3 引擎层改动取证与设计依据（E-1 / E-2 / E-3）

> ⚠️ **superseded（v6/v7 权威，2026-10-19）**：**语义以 `ledger/B0_design.md` v7 为准**。已知冲突：本件把 `mode:"self"` 列为候选 —— **v7 已弃**（P1 仅接受 `mode:subtree`，`self`/`node` ⇒ 400）；改核项编号以 **`K-1~K-11`** 为准。

> **交付物**：`ledger/v3/eng_terminate.md`（本文件）——f34 支线 B0 设计 **v3（定向改核路线）** 的引擎层改动**取证与设计依据**。
> **口径**：**只读分析**（未修改任何代码/文件；未触核/桥）；行级证据（`file:line`）。产出仅本 md。
> **日期**：2026-10-19。**依据**：人类 2026-10-19 裁决（定向改核）+ `note.md §⑫/§⑬`（BLK-1/2/3）+ `ledger/B0_design.md §十二`（E-1~E-6 方向）。
> **证据根**：`opencode/`（核参考源码，AGENTS.md §4.2「基线零改动」）。本文件所有改法均属**需显式授权的基线改动**（见「五、授权项」）。

---

## 〇、取证范围与方法

**已逐行读取**（行号为本文件取证时的实际行号）：

| 文件 | 读取范围 | 作用 |
|---|---|---|
| `packages/opencode/src/session/run-state.ts` | 全（151 行） | `cancel` / `cancelBackgroundJobs` 递归语义 |
| `packages/opencode/src/tool/task.ts` | 全（359 行） | 前台子 job 注册 / metadata / 等待 / 取消错误 |
| `packages/opencode/src/session/prompt.ts` | `cancel` 区、task 工具执行区（L263-380）、`prompt`/`loop`/`runLoop`（L1052-1346） | abort 动作 / 会话循环 / 消息投递 |
| `packages/core/src/background-job.ts` | 全（365 行） | job 注册表：`cancel`/`wait`/`promote`/`waitForPromotion` |
| `packages/opencode/src/background/job.ts` | 全（37 行） | job 服务的实例域包装 |
| `packages/opencode/src/session/status.ts` | 全（约 60 行） | 会话活跃态词表 |
| `.../httpapi/handlers/session.ts` | abort / status / children / promptAsync 区 | HTTP 入口 |
| `.../httpapi/groups/session.ts` | 路径常量 + abort/children/prompt 端点定义 | HTTP 契约面 |
| `.../httpapi/handlers/experimental.ts` | L155-172 | **既有** `sessionBackground`（promotion）端点 |
| `.../httpapi/groups/experimental.ts` | L228-247 | 同上端点契约 |
| `packages/opencode/src/session/session.ts` | `children` L598-606 / `remove` L608-622 / `cancelBackgroundJobs` L940-955 | 子会话枚举 / 删除级联 / **重复实现** |
| `packages/schema/src/v1/session.ts` | `ToolStateError` L292-302 | 工具错误 part 的可承载字段 |
| `packages/opencode/src/session/processor.ts` | L565-596 | abort 时工具 part 的通用错误 |
| `packages/opencode/src/effect/runner.ts` | 全 | Session Runner 的 `ensureRunning` / `cancel` 语义 |
| `packages/opencode/src/effect/runtime-flags.ts` | 全 | `experimentalBackgroundSubagents` 开关 |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | abort / prompt_async 封装区 | U0 消费面 |

**未取证（诚实边界）**：`abort` 对「工具悬挂 / loop 已退出」两类冻结的**实际生效性**未做运行期验证（本任务只读、不触核/桥）——本文件只给**路由/语义级**证据；生效性属 B0 §十-1「当前不可判定」项。

---

## 一、现状总链路（E-1/E-2/E-3 共用事实基础）

### 1.1 abort 的完整调用链（行级）

```
POST /session/:id/abort            groups/session.ts:91（路径）, :253-258（端点：仅 params，无 payload，success=Boolean）
  └ handlers/session.ts:232-235    abort = promptSvc.cancel(sessionID); return true   ← 未做 requireSession（不存在也返回 true）
      └ prompt.ts:152-155          cancel → state.cancel(sessionID)
          └ run-state.ts:77-86     cancel = ①cancelBackgroundJobs(background, sessionID) ②runner.cancel
              ├ run-state.ts:111-143   cancelBackgroundJobs：按 parentSessionId 链式传递（见 1.2）
              └ runner.ts (cancel)     interrupt 会话 run fiber
                  └ prompt.ts:360-378  runLoop 的 onInterrupt：taskAbort.abort()（L362）+ 将 in-flight task part 标记 error "Cancelled"（L371）
                      └ task.ts:312-314  onAbort（ctx.abort 监听）→ ops.cancel(nextSession.id)  ← 级联第二根线
```

### 1.2 `cancelBackgroundJobs` 的递归语义（`run-state.ts:111-143`）

- L115 `const jobs = yield* background.list()`：**启动时快照一次**。
- L116-124 匹配规则（`matches`）：`job.status==="running"`（L119）且 `job.id ∈ pending`（L121）**或** `job.metadata.sessionId ∈ pending`（L122）**或** `job.metadata.parentSessionId ∈ pending`（L123）。
- L130-137 每取消一个 job，就把 `job.id` 与其 `metadata.sessionId` 加入 `pending`，然后 L141 用同一快照**重算 batch**。
- ⇒ 效果 = **自 sessionID 出发的「后代替闭包」**：父 session 的 task 调用（job.id = 子 sessionID，`task.ts:272` + metadata `task.ts:184-189`）被匹中后，子 sessionID 入 pending，下一轮再匹中「子的子」——**逐层向下**。
- 边界：只沿 `parentSessionId` **向下**，**从不触及祖先**；且只命中 `status==="running"`（已 `completed` 的 job 不匹配）；快照固定 ⇒ **取消过程中新建的 job 不会被本轮回收到**。

### 1.3 子 job 注册与等待（`task.ts`）

- metadata：`task.ts:184-189` = `{ parentSessionId: ctx.sessionID, sessionId: nextSession.id, model, (background?) }`；`ctx.metadata(...)` 于 L191-194 落到父的 tool part。
- 前台注册：`task.ts:272-285` `background.start({ id: nextSession.id, type:"task", metadata, onPromote, run:runTask().pipe(onInterrupt(()=>ops.cancel(nextSession.id))) })`——**job.id = 子会话 id**。
- 前台等待：`task.ts:322-325` `Effect.raceFirst(background.wait({id}), background.waitForPromotion(id))`——**无 timeout**。
- 结果分派：L326 `metadata.background===true` → 返回 backgroundResult；L327 `status==="error"` → `Error(result.error ?? "Task failed")`；**L328 `status==="cancelled"` → `new Error("Task cancelled")`**；否则 L329-333 视作 completed（`output ?? ""`）。
- 取消释放：L335-345 `Exit.hasInterrupts` → `Effect.all([cancel, background.cancel(nextSession.id)])`（`cancel = ops.cancel(nextSession.id)`，L310）。

### 1.4 job 注册表语义（`core/background-job.ts`）

- `cancel(id)`：L337-358 置 `status:"cancelled"`、`completed_at`，`Deferred.succeed(done, info)` 唤醒等待者，再 `Scope.close(job.scope)` 打断 job 的 `run` fiber。**Info 无 reason 字段**（L9-19）。
- `wait`：L292-301——`timeout===undefined` 时 `Deferred.await(job.done)`（**无界等待**）；job 不存在时 L294 直接 `{timedOut:false}`（**info 为 undefined**）。
- `waitForPromotion`：L303-308——job 不存在或非 running 时 `Effect.never`（**永不 resolve**）。
- 注册表为**进程内 / 实例域**：`core/background-job.ts:113-119` 注释（重启/scope 关闭即丢）；`background/job.ts:18-33` 用 `InstanceState` 包裹（按目录实例隔离）。
- ⇒ **重要副产物**：若 job 不在注册表（如重启后），`task.ts` 的 `wait` 立刻返回 `{info:undefined}` → L326/L327 不命中 → **L329-333 静默当作 completed（output=""）**，而非报错。

### 1.5 会话活跃态与消息投递（`status.ts` / `prompt.ts`）

- `status.ts`：`Info` 三值 `idle | retry | busy`（`schema/session-status-event.ts:9-32`）；`set` 在 `idle` 时 `data.delete(sessionID)`（status.ts L34-40）⇒ `list()` 只含**非 idle**（即活跃）会话。
- 会话循环：`prompt.ts:1052-1071` `prompt()` = 持久化 user 消息（`createUserMessage`）→ `loop()`；**L1069 `noReply===true` 时持久化后直接返回，不进入 run**。
- `loop()`：`prompt.ts:1343-1347` → `state.ensureRunning(...)`；`runner.ts` `ensureRunning`（L129-148）在 `Running`/`ShellThenRun` 状态下 **`awaitDone(现有 run)` 并丢弃新 work**（L134-137）⇒ **给忙会话发消息只会「join 当前 run」，不会启动新回合**。
- `runLoop()` 每步重读消息：`prompt.ts:1092` `msgs = filterCompactedEffect(sessionID)`，`lastUser` 由此取（L1222）⇒ **已持久化的消息会在下一次 provider step 被消费**。
- promotion：`core/background-job.ts:310-335` `promote(id)` 会把前台 job 转 background（`metadata.background=true`），resolve `promoted`（L332）并执行 `onPromote`（L333）。**既有 HTTP 入口**：`handlers/experimental.ts:159-172` `POST /experimental/session/:id/background`——按 `parentSessionId` 找到该会话的**运行中前台 task job** 逐个 `promote`（L163-170），语义注释即「**Detach any synchronous subagents currently blocking the session and continue them in the background**」（groups/experimental.ts:244-245）。受 `experimentalBackgroundSubagents` 开关门控（`runtime-flags.ts`，默认 false；可用 `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true` 或 `OPENCODE_EXPERIMENTAL` 打开）。

---

## 二、E-1 单会话 / 子树终止语义

### E-1.0 结论先行

**核 `abort` 必然级联取消后代（BLK-1 成立）**：级联由**两根线**共同实现——① `run-state.ts:111-143` 的 `parentSessionId` 闭包；② 父 run fiber 被 interrupt 后 `prompt.ts:362` → `task.ts:312-314` 的 `ops.cancel(子)`。**只切断任一根线都无效**。基线零改动下「只终止本级、不连带整树」不可实现——**除一种情形**：**级联只向下、不向上**，故**终止叶会话**天然等价「单会话」（叶无后代）。

### E-1.1 现状关键推论（决定改法价值）

| # | 推论 | 证据 |
|---|---|---|
| P1 | 级联**只向下**，祖先永不波及 | `run-state.ts:119-123` 只沿 `parentSessionId`/`sessionId` 前推 |
| P2 | 终止**叶**会话 = 事实上的「单会话」；无需任何引擎改动 | 叶无后代 ⇒ `cancelBackgroundJobs` 只匹中该会话自身 job（`job.id===sessionID`，L121） |
| P3 | **case 1 形态（子已完成、父未恢复）无反作用**：子 job 已 `completed`，L119 不匹中 ⇒ abort 父只停父 | `run-state.ts:119`；`task.ts:322-325` 的 wait 已被子完成 resolve |
| P4 | 终止**中间**会话 M 会连带杀死 M 的**运行中**后代（含健康的孙）——`run-state` 取消子孙 job + M 的 task-tool interrupt 再取消直接子 runner | ①`run-state.ts:111-143` ②`prompt.ts:362` ③`task.ts:312-314`、`335-338` |
| P5 | `Session.remove`（delete）另有一套**单层** `cancelBackgroundJobs`（`session.ts:940-955`，不传递），且 `remove` 递归删子树（L619-622）⇒ **毁证据** | 两处实现**重复且语义不一致** |
| P6 | 子树枚举有**权威来源**：`Session.children`（`session.ts:598-606`）+ HTTP `GET /session/:id/children`（groups/session.ts:82,144-155），不必依赖内存 job metadata | 进程重启后 job 注册表丢失（1.4）⇒ 只能在 child 表上枚举子树 |
| P7 | abort **对不存在/已终止会话静默成功**：handler 无 `requireSession`（L232-235），`run-state.cancel` 无 runner 时仅置 idle 返回（L81-84） | ⇒ 无终止确认信号（B3） |

### E-1.2 可行改法候选

#### 候选 A —— 原地加 `mode` 参数（`cancel(sessionID, { descendants })`）

- **改法**：
  - `run-state.ts`：`cancel(sessionID, opts?: {descendants?: boolean})`（默认 `true` 保持兼容）；`cancelBackgroundJobs(..., {descendants})`——`descendants===false` 时**只匹 `job.id===sessionID || job.metadata.sessionId===sessionID`**（该会话自身 job），**去掉** `metadata.parentSessionId` 分支（L123）。
  - **统一重复实现**：把 `session.ts:940-955` 的单层版本替换为调用同一函数（消除 P5 不一致）。
  - **抑制 task-tool 级联（关键）**：`descendants===false` 时，父 M 的 in-flight task 调用不得再取消其直接子 C。两条可行接线：
    - (a) **detach 先行**：取消 M 前，对 M 的直接子 job 调 `background.detach(id)`（新增，见候选 C），`task.ts:312-314/335-338` 读到 detached 标记则跳过 `ops.cancel(child)`；
    - (b) **模式经 abort reason 下传**：`prompt.ts:323` 的 `taskAbort` 在 `abort(reason)` 时携带 `{mode:"self"}`，`task.ts:312` 的 `onAbort` 读 `signal.reason` 决定是否取消子。
- **调用方**：`handlers/session.ts:233`（路由 abort）、`prompt.ts:146`（`ops.cancel` 供 task 工具用）、`task.ts:310/313/338`、`session.ts:618`（remove）。
- **影响面**：`run-state.ts`、`session.ts`、`task.ts`、`prompt.ts`、`handlers/session.ts`（若暴露 mode 需加 payload）。
- **风险**：① 默认语义一变极易**回归用户「停止」行为**（必须默认 subtree）；② detach 留**孤儿 job**，其结果日后经 `notify`（`task.ts:244-253`）**回流注入已终止的父**、可能重新唤醒父——须定义孤儿收养/丢弃策略；③ detach 与 cancel 的**竞态**。

#### 候选 B —— 新增专用「终止」端点 + 服务（推荐承载面）

- **改法**：新增 `POST /session/:id/terminate`，payload `{ mode:"self"|"subtree", reason, silenceMs, cancelJobs:boolean }`，返回**终止回执** `{ sessionId, mode, runnerTerminated, cancelledJobs:[...], status:"confirmed"|"pending", notFound? }`；内部复用候选 A 的 `cancel(..., {mode})`。**`abort` 语义保持不变**（用户停止 = subtree）。
- **新增服务**：`SessionTermination`（或并入 `SessionRunState`）——承担「确认 + 升级」（候选 A 无此位置）。
- **影响面**：+ HTTP 端点（groups/session.ts、handlers/session.ts）+ **SDK 再生成**（`packages/client` 需跑 `bun run generate`，见 `opencode/AGENTS.md`）+ U0 适配（`u0_kernel_adapter.interrupt_session` 增 `terminate_session(mode,…)`）。
- **风险**：API 面增长；**仍必须落地候选 A 的级联抑制**，否则 `mode:"self"` 是空话（BLK-1 原样）。

#### 候选 C —— 子 job「解除父子绑定 / 收养」（与 A/B 正交的机制件）

- **改法**：`background.detach(id)`（新增）——清除/改写 `metadata.parentSessionId`（或置 `adoptedBy`），使 `cancelBackgroundJobs` 与 `task.ts` 级联都不再命中；可选**重挂到 M 的父**（祖父可继续收集）。`task.ts` 的 onAbort/release 以 metadata 为准跳过子取消。
- **风险**：孤儿生命周期、双重归属、notify/inject 路由复杂；**是候选 A「self」模式的必要件**，不可单独作为 f34 方案。

#### 候选 D —— 零引擎改动的**策略收口**（f34 立即可用）

- **改法**：仲裁器**只终止「沉默树中的最深沉默会话」**，并以现行**传递式 abort** 执行。
- **为何安全**：由 P1/P2/P3——最深节点是叶则级联为空（= 单会话）；若其上有沉默父，父只是**等待者**，子 job 被 cancel 后 `wait` resolve → 父逐层解开；case 1（子已完成）不匹配 running job ⇒ 父被安全停止；**从不误杀健康孙**（树级活动豁免保证「有活跃后代的父」不被判卡死）。
- **风险**：无「杀中间节点、留健康子」的显式能力（f27 交互式「终止此节点」会需要 A/B）；正确性依赖树级豁免判据（B1）。

### E-1.3 推荐 + 验证判据

- **推荐**：**Phase 1 = 候选 D（立即，零核改动，闭合 f34 实际需求）**；**Phase 2 = 候选 B（承载面）+ A 内部机制 + C 机制件**（为 f27「终止此节点 / 保留子树」及防御纵深）。理由：f34 的核心是**无活动仲裁**，其合法目标按树级豁免只可能是「叶或全沉默子树」，D 已充分；A/B/C 的真实需求方是 f27 的交互式树操作——**以真实需求承载改动**（避免为未出现的消费者先建大面）。
- **验证判据（红先证两跑，短窗口 30~60s）**：
  1. **self 模式**（若采纳候选 B）：3 级链 root→M→C，令 C 跑可观测长任务；`terminate(M,{mode:"self"})` → 断言 **C 仍 busy 且其 job 仍 running**、M 从 `/session/status` 消失、root 的 task part error 带结构化 reason。**RED（改前）**：`terminate(M)` 后 C 亦 idle/被取消。
  2. **subtree 模式**：同链 `terminate(M,{mode:"subtree"})` → 断言 C idle、C job `cancelled`。
  3. **case 1 反作用**：子已完成、父静止 → 终止父 → 断言父 idle、子及其 job **不变**。
  4. **注册表丢失**：模拟 job 不在注册表 → 断言 terminate **返回 `notFound` 类回执**（RED：今日 `abort` 返回 `true` 且 `task.ts` 把缺 job 当 completed）。
  5. **不存在会话**：`terminate(不存在)` → **404**（RED：今日返回 200/true）。

---

## 三、E-2 结构化终止原因

### E-2.0 现状（行级：三条通用/静默通道）

| # | 位置 | 现状文本 | 问题 |
|---|---|---|---|
| 1 | `task.ts:328` | `new Error("Task cancelled")` | 子 job 被取消 → 父仅得**通用串**，无 `reason/sessionId/silenceMs` |
| 2 | `prompt.ts:371` | tool part `error:"Cancelled"` | abort 时父的 in-flight task part 通用串（`metadata` 仅透传原值） |
| 3 | `processor.ts:588-589` | `error:"Tool execution aborted"` + `metadata.interrupted:true` | 会话 abort 清理路径的通用串 |
| 4 | `task.ts:327` | `result.error ?? "Task failed"` | job error 无 reason 概念 |
| 5 | `core/background-job.ts:343-352` | `cancel` 置 `cancelled`，**无 reason 字段** | 取消原因不可承载 |
| 6 | `core/background-job.ts:294` + `task.ts:326/329-333` | 缺 job → `{info:undefined}` → **静默判 completed（output=""）** | **假完成**（比通用串更危险） |

### E-2.1 改法：结构化 error，尽量**零 schema 变更**

- **承载点一（推荐，零契约变更）**：`background-job.Info.metadata` 是自由 `Record<string,unknown>`（`core L18`），且 `wait` 返回 `snapshot`（L295/300）⇒ 给 `Info` 增加 `cancelReason` / `cancelledBy` / `silenceMs` 无 schema 变更。
- **承载点二**：工具错误 part 的 `metadata` 同为自由字段（`schema/v1/session.ts:296`），`error` 为 string（L295）⇒ 结构化字段可挂 `metadata`，`error` 给**可行动文本**。
- **具体改法**：
  1. `core/background-job.ts:337-358`：`cancel(id, opts?:{reason})` 写 `info.metadata.cancelReason`（如 `{kind:"hang_suspected", bySessionId, silenceMs, source:"arbiter"}`）。
  2. `task.ts:328`：改为读 `result.metadata?.cancelReason`，产出**结构化错误**——`error` 文本含可行动指引（如 `child session <id> terminated: suspected hang (silent 912s)`），并把原对象写入该 tool part 的 `metadata`（经 `ctx.metadata` 或失败路径携带）。
  3. `prompt.ts:371` / `processor.ts:588`：在 abort 清理路径写入同一结构化字段（区分「用户停止」vs「仲裁终止」）。
  4. **修 6（假完成）**：`task.ts:326-333` 对 `wait` 返回的 `{timedOut:false, info:undefined}` 显式判为**未知/失败**，而非 completed。（`core L294` 语义可保持，改消费侧。）
- **影响面（错误消费方）**：
  - 模型侧：tool result 文本 → 父模型据以决策（这是「拒绝必须以带理由的反馈让 agent 知道」的机→机对偶）。
  - U0/cherry：`modules/模块0_核适配层/u0_governance_consumer.py`（存在 `Aborted`/`human_aborted` 判定分支）与 `EurekaAgentService` 停止级联需适配新字段。
  - 若走 `info.error`（而非 metadata）或新增 SDK 类型 ⇒ **需 schema/SDK 变更**（避免；优先 metadata）。
- **风险**：metadata 是弱契约（无校验）——须在 f34 侧定义**字段约定**并在通道 A 契约测试钉死（防漂移）。

### E-2.2 验证判据（红先证）

1. **结构化 reason 到达父**：注入「取消子 job 带 `{kind:"hang_suspected", silenceMs}`」→ 断言父 task part 的 error/metadata 含该三字段。**RED**：今日只有 `"Task cancelled"`。
2. **可行动性**：断言 error 文本能被模型/消费者解析出「子会话 id + 原因 + 建议」三段（正则/结构断言）。**RED**：今日无结构。
3. **假完成修复**：构造「job 不在注册表」→ 断言工具**报错/未知**而非 completed。**RED（改前）**：今日判 completed 且 output 为空串 → 判据非恒真（此例即 RED）。
4. **区分用户停止 vs 仲裁终止**：两条路径产生的 reason 不同且可机判。

---

## 四、E-3 疑卡死信号运输（被阻塞父收不到消息）

### E-3.0 现状（行级：为何「收不到」）

- 被阻塞父的形态：父的 `runLoop` 停在 task 工具调用内 → `task.ts:322-325` 的 `wait` 无 timeout（`core:292-301`）→ **父 fiber 活着但不前进**。
- 给忙会话发消息：`ensureRunning` **join 现有 run 并丢弃新 work**（`runner.ts:134-137`）⇒ 新回合**不会**被启动；消息是否被看见，取决于**当前 run 能否前进到下一步**（`prompt.ts:1092` 每步重读消息）。
- ⇒ **「收不到」的准确含义是**：在阻塞解除前，消息**无法被消费**；若阻塞永不解（`waitForPromotion` 的 `Effect.never`，`core:303-308`），则**永不消费**。消息本身可**持久化**（`createUserMessage` 在 `loop` 之前，`prompt.ts:1057`）。

### E-3.1 可行送达路径候选

#### 路径 A —— **cancel + 同步注入**（推荐主路径）

- **机理**：先用 `POST /session/:id/message` + **`noReply:true`**（`prompt.ts:1069` 持久化后即返回、**不 join run、不阻塞**）向**直接父**写入「疑似卡死」结构化消息 → 再终止子（E-1）→ 父的 `wait` resolve → `task.ts:327/328` 出错 → `runLoop` 继续下一步（`prompt.ts:1092` 重读）→ **消费已持久化的消息**。
- **可行性**：**全部为现有原语，零引擎改动**（`noReply` 已在 `PromptInput`，`prompt.ts:1504`；U0 已封装 `prompt_async`）。
- **风险**：① 若父的阻塞是 `Effect.never`（job 缺失），此时它已无等待者；需**父自身窗口到期后直接终止父**（逐层解链），此时消息随父一起停；② 顺序竞态——须**确认消息已落库**（`POST` 返回即已入库）再终止子；③ 消息作为 user 消息注入父，会**改变父的下一次模型输入语义**（属预期，但须在 spec 声明）。

#### 路径 B —— **pending promotion（既有端点）解除阻塞但不终止**

- **机理**：`POST /experimental/session/:id/background`（`handlers/experimental.ts:159-172`）把父的**运行中前台 task job** `promote` 成 background（`core:310-335`）→ `waitForPromotion` resolve（`core:307`）→ 父的 task 工具返回 **backgroundResult**（`task.ts:326`）→ 父**继续运行**，随后消费注入消息。
- **可行性**：**端点已存在**（受 `experimentalBackgroundSubagents` 门控，默认关）。
- **风险**：① 它**不终止**疑卡死子——子继续跑，仅**解除父的阻塞**，语义是「离手」而非「仲裁」；② 对真卡死子，父拿到的是「已在后台运行」的**假活跃**结果；③ 门控开关须在 f34 运行前提为 on。**建议**：仅作「父需快速恢复但子可继续（非卡死）」的辅助，**不作为卡死仲裁主路径**。

#### 路径 C —— **投递更上层（越级）**

- **机理**：跳过直接父，向**更上层**投递。但上层**同样被阻塞在同一链条**（⑧-2 级联）⇒ 需先解除上层阻塞：对**上层的 job** 走路径 A/B（cancel 或 promote）。**净效果**：与 R-c「向上跃迁」一致，但本质是**逐层线的组合**，不新增原语。
- **风险**：越级会造成**多级同时终止**，恢复代价与竞态上升；须与「逐层解链（有界 = 深度×窗口）」权衡。

#### 路径 D —— **直达 UI（观测侧信道）**

- **机理**：由仲裁器发布**会话事件**（如扩展 `session.status`，`schema/session-status-event.ts:9-32`）或经 U0 桥发布专用事件，渲染层 / f27 集群树直接呈现「疑似卡死 / 仲裁中 / 已终止」；**不依赖模型消费**。
- **可行性**：f27（`f27-agent-cluster-tree`）正是可视载体（B0 §12.3）；U0 桥已是事件出口。
- **风险**：**纯观测，不解冻**；若新增事件枚举 ⇒ **schema/Protocol 变更 + Geass 流程 + 人类**（B0 决策点⑨）。

### E-3.2 推荐 + 验证判据

- **推荐**：**A 为主（机器可达且零核改动）+ D 为辅（人类/渲染可见）+ C 作为「上层自身也卡」时的逐层升级**；B **仅作非卡死场景的软解除**，不用于仲裁。
- **验证判据（红先证）**：
  1. **端到端送达**：3 级链 root→M→C，令 C 静止；仲裁终止 C 前向 M 注入 `noReply` 结构化消息 → 断言 **M 的下一步模型输入含该消息**、且 M 的 task part error 带 reason。**RED（改前）**：仅 abort C，不注入 → M 醒来时**无信号**（仅通用 `"Task cancelled"`）。
  2. **持久化先于终止**：断言注入 `POST` 先返回（消息已在 `GET /session/:id/message` 可见）→ 再发起终止；**RED**：颠倒顺序时偶发「M 醒来无消息」。
  3. **promotion 辅助**：对运行中前台 job 调 `sessionBackground` → 断言父 task part 转为 background（`metadata.background===true`）且父恢复运行，**子仍在跑**；**RED**：关 flag 时端点返回 false 无效果。
  4. **直达 UI**：断言仲裁事件在渲染层/f27 树可见（器械自检：目标锚点命中数 > 0）。**RED**：不上报时无节点状态。
  5. **上层也卡**：M 自身窗口到期后终止 M → 断言 root 的 task part error 带 reason（逐层解开）。

---

## 五、改动落点清单（文件:行）与授权项

### 5.1 落点清单（目标语义）

| # | 文件:行 | 目标语义 | 服务 |
|---|---|---|---|
| L1 | `packages/opencode/src/session/run-state.ts:77-86,111-143` | `cancel(sessionID,{descendants})`；`cancelBackgroundJobs` 支持非递归分支 | E-1 |
| L2 | `packages/opencode/src/session/session.ts:940-955`（+`:618` remove 调用点） | 统一重复实现（消除单层/传递不一致）；remove 走同一函数 | E-1 |
| L3 | `packages/opencode/src/tool/task.ts:312-314,335-338` | interrupt 时按 detach/mode 跳过 `ops.cancel(子)` | E-1 |
| L4 | `packages/opencode/src/tool/task.ts:326-333` | ①`cancelled` 读结构化 reason；②修「缺 job 静默 completed」假完成 | E-1/E-2 |
| L5 | `packages/opencode/src/session/prompt.ts:323,362,371` | `taskAbort.abort(reason)`；part error 携带结构原因 | E-1/E-2 |
| L6 | `packages/opencode/src/session/processor.ts:583-592` | abort 清理路径写结构化原因（区分用户停止/仲裁） | E-2 |
| L7 | `packages/core/src/background-job.ts:337-358` | `cancel(id,{reason})` 写 reason 到 `info.metadata`（零 schema 变更） | E-2 |
| L8 | `packages/core/src/background-job.ts` | 新增 `detach(id)`（清/改 `metadata.parentSessionId`） | E-1（候选 C） |
| L9 | `.../httpapi/groups/session.ts:253-258` + `handlers/session.ts:232-235` | 新增 `terminate`（payload mode/reason + 结构化回执）；abort 补 `requireSession`（404） | E-1/E-2 |
| L10 | `.../httpapi/handlers/experimental.ts:159-172`（+groups） | `sessionBackground` 增回执（哪些 job 被 promote） | E-3 |
| L11 | `packages/opencode/src/session/status.ts` / `packages/schema/src/session-status-event.ts:9-32` | E-5 活跃态谓词（`busy`/`retry` 视为活跃；`awaiting_human` 需另取 permission/question 待决） | E-5 |
| L12 | `packages/client/**`（生成物） | HTTP 契约变更后 `bun run generate` 再生成 SDK（不得手改 generated） | 全 |
| L13 | `modules/模块0_核适配层/u0_kernel_adapter.py:793-807` | `interrupt_session` 丢弃 Boolean 响应（L807）→ 改为接收回执；新增 `terminate_session(mode,reason)` | E-1/E-2 |
| L14 | `modules/模块0_核适配层/u0_kernel_adapter.py:1560-1612`（`_map_v1_event`） | E-4 事件词表对齐（桥面 `session.next.*` vs 核 SSE `message.part.*` 含 `delta`） | E-4 |

### 5.2 与「核基线零改动」冲突的**具体授权项**

> 依据 AGENTS.md §4.2：`opencode/` 为参考源码，**基线零改动**；迄今唯一例外 = S1 的 `packages/core/src/tool/edit.ts`、`write.ts`（feedback 透传）。以下为本次定向改核**必须逐项显式授权**的基线文件（授权外置，须人类 §4.5/s0601 流程裁决）：

| 授权项 | 基线文件 | 最小范围 | 触发依据 |
|---|---|---|---|
| **A-1** | `packages/opencode/src/session/run-state.ts` | `cancel`/`cancelBackgroundJobs` 增非递归分支 | BLK-1 |
| **A-2** | `packages/opencode/src/session/session.ts` | 统一 `cancelBackgroundJobs`（去重复实现） | BLK-1（P5） |
| **A-3** | `packages/opencode/src/tool/task.ts` | 级联抑制 + 结构化取消原因 + 假完成修复 | BLK-1/BLK-2 |
| **A-4** | `packages/opencode/src/session/prompt.ts` | abort reason 下传 + part error 结构化 | BLK-2 |
| **A-5** | `packages/opencode/src/session/processor.ts` | abort 清理路径结构化原因 | BLK-2 |
| **A-6** | `packages/core/src/background-job.ts` | `cancel` 增 reason / 可选 `detach` | BLK-2（E-2） |
| **A-7** | `.../httpapi/groups/session.ts` + `handlers/session.ts` | 新增 `terminate` 端点/回执；abort 补 404 | E-1/E-2 |
| **A-8** | `.../httpapi/groups/experimental.ts` + `handlers/experimental.ts` | `sessionBackground` 回执增强（可选） | E-3 |
| **A-9** | `packages/opencode/src/session/status.ts` + `packages/schema/src/session-status-event.ts` | 活跃态谓词 / 事件（若新增枚举） | E-5 |
| **A-10** | `packages/client/**`（generated） | **再生成**（非手改） | 契约变更连带 |
| 非基线（自建，无需 A 授权） | `modules/模块0_核适配层/u0_kernel_adapter.py` | E-1/E-2/E-4 消费面 | f34 自建 |
| 公开契约（走 s0601） | `public/schema/subagent_signal`、`public/config_template/subagent_limits` | 若新增枚举/参数（B0 §12.5 待人类补裁） | B0 §四 |

**冲突澄清**：本文件全部改法**均为基线改动**，与 AGENTS.md §4.2 直接冲突；**人类 2026-10-19「定向改核」裁决**是其上位依据，但**具体文件级授权仍须逐项落痕**（建议以本表作为授权清单，走 [V] 登记 + rules-6 变更文档）。

---

## 六、与 B0 v2 的机械修正衔接

- **E-1**：给出「级联双线」的准确机制（候选 A/B/C/D），修正 v2「单会话作用域可实现性」的无据表述；候选 D 提供**零核改动**可行路径。
- **E-2**：明确指出**零 schema 变更可行**（`Info.metadata` / tool part `metadata` 均自由字段），并补出 v2 未覆盖的第 6 条「**缺 job 静默假完成**」（`task.ts:326-333`）。
- **E-3**：补出**既有** `sessionBackground` promotion 端点（v2 未盘点）+ **`noReply:true` 同步注入**原语；把「运输路径未定义」落到**可执行原语**。
- **未独立验证项（仍当前不可判定）**：abort 对「工具悬挂 / loop 已退出」的实际生效性；跨进程重启后 job 丢失下的真实行为；`experimentalBackgroundSubagents` 在 eureka 运行期的开关状态。

---

*文件：`.trae/specs/f34-subagent-hang-guard/ledger/v3/eng_terminate.md`｜只读取证（2026-10-19）｜服务 B0 v3（定向改核路线）→ GN-004 三审 → 人类批准（C-f34-1）*

