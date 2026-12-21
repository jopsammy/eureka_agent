# L-C 源码归因报告（纯只读）

- 角色：L-C（源码归因叶），隶属 GL-SPEED-RCA
- 范围：`D:\eureka_agent\opencode\` 基线源码（未做任何修改）
- 结论口径：每条仅挂 `file:line` 原文摘录；源码读不出的一律写「当前不可判定」

---

## §1 `track()` 步骤分解

`track` 实体：`packages/opencode/src/snapshot/index.ts:318-347`；对外门面 `:779-781`
（`track: Effect.fn("Snapshot.track")(function* () { return yield* InstanceState.useEffect(state, (s) => s.track()) })`）。

**整体包裹在锁内**：`:319` `return yield* locked(Effect.gen(function* () { ... }))`，
`locked` 定义 `:165` `const locked = <A, E, R>(fx) => lock(state.gitdir).withPermits(1)(fx)`。

| # | 子步骤 | 是否 spawn git 子进程 | 是否在 lock 内 | file:line |
|---|---|---|---|---|
| 0 | 取锁（per gitdir 信号量，permits=1） | 否 | — | `index.ts:165`、`:55-64` |
| 1 | `enabled()`：vcs 判定 + `config.get().snapshot !== false` | 否 | 是 | `:321`、`:167-170` |
| 2 | `exists(gitdir)` / `ensureDir(gitdir)` | 否（fs） | 是 | `:322-323`、`:162` |
| 3 | 首次：`git init` | **是** | 是 | `:324-327` |
| 4 | 首次：7 条 `git config`（autocrlf/longpaths/symlinks/fsmonitor/manyFiles/index.version/index.threads/untrackedCache） | **是**（每条一次） | 是 | `:328-336` |
| 5 | 首次：`seed()` → `git rev-parse --git-common-dir` + 写 alternates + 复制源 index | **是**（1 次 git） | 是 | `:337`、`:198-233` |
| 6 | `add()` → `sync()` → `excludes()`：`git rev-parse --path-format=absolute --git-path info/exclude`，再写 `<gitdir>/info/exclude` | **是**（1 次 git） | 是 | `:340`、`:236`、`:172-193` |
| 7 | `add()`：`git diff-files --name-only -z` 与 `git ls-files --others --exclude-standard -z`（`{ concurrency: 2 }`） | **是**（2 次 git，并发） | 是 | `:239-247` |
| 8 | `add()`：失败即 `logWarning("failed to list snapshot files")` 后 **return（不抛错）** | — | 是 | `:248-256` |
| 9 | `add()`：`ignore(all)` → `git check-ignore --no-index --stdin -z` | **是**（1 次 git） | 是 | `:265`、`:102-130` |
| 10 | `add()`：若命中忽略 → 打印 `"removing gitignored files from snapshot"` + `drop()` → `git rm --cached -f --ignore-unmatch ...` | **是**（1 次 git） | 是 | `:268-272`、`:132-144` |
| 11 | `add()`：对候选文件 `fs.stat` 判 >2MB（`limit = 2*1024*1024`，`:24`），`{ concurrency: 8 }` | 否（fs） | 是 | `:277-293` |
| 12 | `add()`：`sync(block)` 二次写 exclude（若含 >2MB 未跟踪文件，会再 spawn 一次 `git rev-parse`） | 可能**是** | 是 | `:295`、`:182-193` |
| 13 | `add()`：`stage()` → `git add --all --sparse --pathspec-from-file=- --pathspec-file-nul`；失败仅 `logWarning("failed to add snapshot files")` | **是** | 是 | `:297`、`:146-160`（警告 `:156`） |
| 14 | `git write-tree` → `hash = result.text.trim()` | **是** | 是 | `:341-342` |
| 15 | `logInfo("tracking", { hash, cwd, git })`（现场 `tracking hash=""` 即本行） | 否 | 是 | `:343` |
| 16 | 返回 `hash`（**未检查 `result.code`**） | — | 是 | `:341-344` |

**prune 不在 `track()` 内**：`prune = "7.days"`（`:23`），由 `cleanup()`（`:300-316`，`git gc --prune=7.days`）承担，以 1 小时周期后台 fork（`:761-766` `Effect.repeat(Schedule.spaced(Duration.hours(1)))` + `Effect.forkScoped`）。

**lock 的 key = `state.gitdir`**（`:165`），`gitdir = path.join(Global.Path.data, "snapshot", ctx.project.id, Hash.fast(ctx.worktree))`（`:71-73`）。
⇒ **每个 (project.id, worktree) 一个锁**，同 worktree 内所有会话/子会话共用同一把。

---

## §2 跨进程锁判定

- 锁容器是 **进程内 Map**：`:55` `const locks = new Map<string, Semaphore.Semaphore>()`；`:57-64` `lock(key)` 只在本地 Map 里 get/set，`Semaphore.makeUnsafe(1)`。
- 加锁点：`:165` `lock(state.gitdir).withPermits(1)(fx)`；`track/patch/restore/revert/diff/diffFull/cleanup` 全部经此（`:301`、`:319`、`:350`、`:383`、`:409`、`:527`、`:547`）。
- **源码中不存在任何跨进程互斥**（无文件锁、无 `flock`、无共享内存信号量、无 DB 行锁参与快照）。

**结论：无跨进程锁** ⇒ 同一 `gitdir` 被两个进程并发操作时，**唯一互斥是 git 自己的 `index.lock`**（git 内部机制，opencode 代码未做任何补充）。
失败链路：`git add` 失败 → `:155-159` 只 `logWarning` 不抛 → `git write-tree`（`:341`）的 `code` **未校验**，失败时 `text` 为空 → `hash = ""`（`:342`）→ `logInfo("tracking", { hash: "" })`。这与现场 `tracking hash=""` 逐字吻合。

---

## §3 关键路径判定（是否阻塞 LLM 流）

- `packages/opencode/src/session/processor.ts:111`：
  `const initialSnapshot = yield* snapshot.track()`，注释 `:108-110`：
  `// Pre-capture snapshot before the LLM stream starts. The AI SDK may execute tools internally before emitting start-step events, so capturing inside the event handler can be too late.`
  ⇒ `Effect.gen` 内 **`yield*` = 顺序等待**，**不是** `Effect.fork` / `forkIn` / fire-and-forget。**阻塞成立**，位置在 `SessionProcessor.create` 内、LLM 流首次消费之前。
- `:434`（`case "step-start": if (!ctx.snapshot) ctx.snapshot = yield* snapshot.track()`）与 `:445`（`case "step-finish": const completedSnapshot = yield* snapshot.track()`）在 `handleEvent` 内；`handleEvent` 经 `Stream.tap((event) => handleEvent(event))` 消费（`:654-658` `yield* stream.pipe(Stream.tap(...), Stream.takeUntil(...), Stream.runDrain)`）⇒ **每个事件串行处理，track 直接阻塞流消费**。
- **放大点（重要）**：`:118` `snapshot: initialSnapshot`；若 `track()` 返回空串（假值 falsy），`:434` 的 `if (!ctx.snapshot)` **恒真** ⇒ **每个 step 的 step-start 都会再跑一次完整 track**；再加上 `:445` 的 step-finish track，**每 step 至少 2 次 track**。
- 另有 `step-finish` 内 `snapshot.patch(ctx.snapshot)`（`:466-479`）与 `cleanup()` 内 patch（`:548-562`），`patch` 同样 `locked` 且内部再 `add()`（`:352`）。

**每 step 固定开销下界**：`2 × track 墙钟`（现场 ≈2.2s/次）⇒ **≥ ≈4.4s/step**，全部串行前置于后续 step；若含 patch 与首次 init 分支则更高。若 git 侧因 `index.lock` 重试，还会叠加（源码未设超时/重试，见 §2）。

---

## §4 进程内全局串行点清单

| file:line | 作用域 | 作用 / 影响 |
|---|---|---|
| `packages/opencode/src/snapshot/index.ts:55`、`:165` | **每 gitdir（进程内）** = 同 worktree 全会话/子会话共用 | 快照全操作（track/patch/…）串行；现场 12-15 会话即共享同一槽位 |
| `packages/core/src/database/sqlite.node.ts:115-124` | **每进程全局**（单连接） | `Semaphore.make(1)`；`acquirer`/`transactionAcquirer` 均先 take(1) ⇒ **所有 SQL（含 message/part 增量写、查询）串行** |
| `packages/core/src/database/migration.ts:11` | 每进程全局 | `const lock = Semaphore.makeUnsafe(1)`（迁移期串行） |
| `packages/core/src/effect/keyed-mutex.ts:20-42` | 每 key | 通用进程内 keyed mutex（同 key 排队、异 key 并行） |
| `packages/core/src/state.ts:64` | 每进程全局 | `Semaphore.makeUnsafe(1)`（State 全局串行） |
| `packages/core/src/plugin/provider/opencode.ts:82` | 每 provider 加载 | `const loading = Semaphore.makeUnsafe(1)` |
| `packages/codemode/src/interpreter/runtime.ts:610-628` | codemode 解释器内 | `TOOL_CALL_CONCURRENCY` 工具调用并发上限（与 LLM 流无关） |
| `packages/core/src/session/run-coordinator.ts:5`、`:67-79` | **每会话 key** | 注释 `:5` `/** Serializes execution for each key while allowing different keys to run concurrently. */` ⇒ **不跨会话串行** |

**LLM 层：未发现全局串行化。** `packages/llm/**` 的 `Semaphore|Concurrency|concurrency|maxConcurrent` grep 结果为 0；`packages/opencode/src/session/llm.ts:85-103` 的 `LLM.run` 只有 `Effect.logInfo("stream", {...})` 与 `Effect.all(..., { concurrency: "unbounded" })`（`:95-103`），无门槛。

---

## §5 `message=stream` 严格轮转的机制

源码可定位的部分：

- 该日志来自 `packages/opencode/src/session/llm.ts:86-93`：
  `yield* Effect.logInfo("stream", { providerID..., "session.id": input.sessionID, small..., agent..., mode... })`
  ⇒ 它记录的是 **`LLM.run` 入口时刻**（`:85` `const run = Effect.fn("LLM.run")`），**不是流持续时长**；因此「每 23-27s 一条」说明的是 **会话开始消费 LLM 的节拍**，不是「流在跑多久」。
- 该函数内**没有**互斥/信号量；调用链上游 `run-coordinator.ts:5` 明确允许不同 key（不同会话）并发；`SessionExecution` 注释亦为按 session 路由（`packages/core/src/session/execution.ts:16-21`）。

⇒ **当前不可判定**：源码中**找不到**强制「同一时刻只有一个会话在流式」的机制。
缺什么（需运行时证据）：
1. Effect fiber dump（启动时开 fiber 诊断 / 或 `--inspect` 抓 `Fiber.getCurrent`、`run-coordinator.active`、`SessionExecution.active` 快照）；
2. 本仓侧的调度/桥接层证据（U0 桥、spectrum 实例派发、`test_reports/runtime_ports*.json` 对应的桥队列）——这不属于 `opencode/` 基线源码；
3. DB 单连接排队深度（`sqlite.node.ts:115` 的 acquire 等待时长），可用打点确认是否把并发压成串行。

**可观测事实 vs 机制的边界**：§4 的单连接 DB + §1/§3 的 2.2s 阻塞快照，足以让多会话「看起来」排队（每会话每 step 至少 4.4s 纯等待），但「严格轮转、恒 23-27s」这一形态**不能由现有源码推出**，故不宣称。

---

## §6 task 子会话的执行路径

- **同一进程**：`packages/opencode/src/tool/task.ts:202-218` `const nextSession = session ?? (yield* sessions.create({ parentID: ctx.sessionID, ... }))`；执行走 `:254-268` `runTask` → `ops.prompt({ sessionID: nextSession.id, ... })`（`:256-266`），即同一 `Session.Service` / 同一进程内的 `SessionPrompt.prompt`。
- **同一快照仓库 + 同一把锁**：子会话的 prompt 最终进 `processor.create`（`packages/opencode/src/session/prompt.ts:1222-1228`）→ `processor.ts:111` `yield* snapshot.track()`；`Snapshot` 的 `InstanceState` 按 directory 建（`snapshot/index.ts:66-73`），同一 worktree ⇒ **同一 `gitdir` ⇒ 同一进程内信号量槽位**。⇒ **父子会话在快照上必然串行**。
- **同一 DB 连接**：`task.ts:137` `const database = yield* Database.Service`，与父共用；DB 层 `sqlite.node.ts:115` 单连接全局串行。
- **同一后台作业池**：`:330` `background.extend(...)`、`:347-371` `background.start(...)`（`BackgroundJob.Service`，`:132`）——仍在同一进程。
- **不共享的**：会话级运行协调器是 per-session（`run-coordinator.ts:67-79`），**没有**「全局 LLM 并发池」；因此 12-15 会话**除了快照锁与 DB 单连接外**不会被某个显式并发上限排队。

⇒ 回答：**共享进程、共享 DB、共享快照仓库与其进程内槽位**；**不共享**（未发现）通用 LLM 并发池。

---

## §7 设计固有 vs 本仓状态性（初步判定）

**A. opencode 设计固有（与部署无关，读源码即可判定）**

1. `track()` 在 LLM 关键路径且同步阻塞：`processor.ts:111`、`:434`、`:445` + `Stream.tap`（`:654-658`）。⇒ 快照慢 = 每 step 直接付代价。
2. 空 hash 触发**每 step 额外一次** track：`:118` + `:434` 的 `if (!ctx.snapshot)` 判真。⇒ 失败会自我放大（失败→空串→再失败）。
3. 锁为**进程内、per-gitdir**：`snapshot/index.ts:55`、`:165`。⇒ 跨进程无互斥，只有 git `index.lock`。
4. 快照失败**降级静默**：`add()` 失败仅警告并 return（`:155-159`、`:248-256`），`write-tree` 退出码不校验（`:341-344`）⇒ `tracking hash=""` 且调用方无异常。
5. 快照仓库路径由 `project.id + Hash.fast(worktree)` 决定（`:71`）⇒ **同一 project/worktree 的两个进程会命中同一 gitdir**，这是路径设计使然。
6. DB 为单连接 + 全局信号量（`sqlite.node.ts:115`）⇒ 进程内所有 SQL 串行，属实现取向。

**B. 本仓状态性（属部署/用法，不是 opencode 缺陷）**

1. 两实例（run `385c5a19` 与 `d7059e1e`）**共用同一快照仓库** `.../snapshot/global/ee07c444...` ⇒ 跨进程并发打同一 `index.lock`。源码无跨进程锁（§2）⇒ 每 ~7s `index.lock: File exists` 是**状态性**（两个 dev 实例同 project/worktree 同库）而非内核设计缺陷。
2. 同一进程内 12-15 会话（含 subagent）共享**一把**快照信号量（§6）⇒ 排队放大。这是使用规模问题，非机制缺陷。
3. 16GB DB + 单连接（`sqlite.node.ts:115`）⇒ 查询/写入变慢会更长地占用全局 semaphore；属数据/规模状态性。
4. 现场 `tracking hash=""` 的**直接原因**可判为 A4（静默降级）**在** B1（跨进程撞锁）条件下被触发——即「设计上的 fail-soft」+「状态性的共库并发」联合致因。

**判别证据（可复算）**：
- A1/A2：`processor.ts:111`、`:434`、`:445`，`:654-658`，`:118`。
- A3/A4/A5：`snapshot/index.ts:55-64`、`:71`、`:155-159`、`:341-344`。
- B1：同一 `gitdir` 常量来源 `:71`；现场两 run 共用路径（外部观测，非源码）。
- B2：`snapshot/index.ts:66-73`（InstanceState per directory）+ `task.ts:202-218`（子会话同目录同服务）。
- B3：`sqlite.node.ts:115-124`。

---

## §8 未能实证清单（当前不可判定）

1. **`message=stream` 严格轮转的机制**：源码无对应全局互斥（§5）；需 fiber dump / 桥接层日志 / DB acquire 打点。
2. **`index.lock` 冲突的实时归属**（哪一个 PID 持锁、重试了几次、单次耗时构成）：需 git 侧 stderr 与进程时间线对齐；本次为只读源码，无运行时取证。
3. **`track()` 单次 ≈2.2s 的内部构成**（init / add / check-ignore / write-tree 各占多少）：需带 `idx` 的 git trace（`GIT_TRACE_PERFORMANCE`），未运行。
4. **部署实际走 V1 processor 还是 V2 runner**：`packages/core/src/session/runner/llm.ts:66` 仍标 `// [ ] Persist snapshots, patches, and retry notices incrementally`，且该文件 `:107` 仅注入 `Snapshot.Service`；现场 `tracking hash` 日志形态与 V1 `processor.ts:343` 一致，但无运行期日志指纹确认，记为不可判定。
5. **`prune` 是否参与本次失败**：源码中 prune 仅在 1 小时周期 `cleanup()`（`:761-766`），与 ~7s 级冲突不同频，判定「不参与」，但未做运行期排除。

---

## §9 给主控的三行摘要

1. **是阻塞**：`yield* snapshot.track()` 在 `processor.ts:111` 以及事件处理 `:434`/`:445`，非 fork；空 hash 时每 step ≥2 次，按现场 2.2s/次 ⇒ **≥4.4s/step 固定开销**。
2. **无跨进程锁**：`snapshot/index.ts:55`/`:165` 的 `locks` 是进程内 Map、key 为 gitdir ⇒ 跨进程只靠 git `index.lock`；失败被静默吞成 `hash=""`（`:155-159`、`:341-344`）。
3. **全局串行点**：快照 per-gitdir（`snapshot/index.ts:165`）、DB 单连接（`core/src/database/sqlite.node.ts:115`）、迁移锁（`database/migration.ts:11`）；LLM 层无全局串行点。
