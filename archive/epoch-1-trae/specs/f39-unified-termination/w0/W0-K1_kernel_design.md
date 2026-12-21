# f39 W0-K1 · 核设计（`K_target` + `cancelBackgroundJobs` 递归 + 传输链）

> **状态**：**设计冻结，未实现。** 本文件是 W1-K2 的唯一输入；`opencode/**` 一行未改。
> **前置**：V2 核授权 + rules-6 变更档 + f39 ledger；未授权不得实施。
> **依据**：f39 `spec.md` §2.0.1/§2.1/§5.1/§5.1.1；`父会话 idle 调查` P8；现役代码只读核对（2026-11-06）。

---

## 一、现状事实（只读核对，基线）

| 位置 | 现状 | 对 f39 的含义 |
|---|---|---|
| `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts:276-289` | `POST /session/:id/abort` 成功类型 = `Schema.Boolean`；可选 `AbortPayload`。 | 不能承载 `K_target`；需 V2-1 裁响应形状（响应变体 vs 新端点）。 |
| 同文件 `:290-302` | `terminate` 返回 `{sessionId,mode,accepted,requestedAt,cancelReason}`。 | **仅可选核探针**；不纳入产品 PASS。 |
| `handlers/session.ts:272-296` | `abort` 返回 `true`；空 body 走 legacy（无 terminal）。 | 需把 `promptSvc.cancel` 的取消集合回传。 |
| `session/prompt.ts:104/153-156` | `cancel(sessionID, reason?) -> Effect<void>`。 | 需改成返回 `{affectedSessionIds, ...}` 或新增 `cancelWithResult`。 |
| `session/run-state.ts:97-121` | `cancel` 调 `cancelBackgroundJobs(...)` 后 `existing.cancel`；返回 void。 | 需收集并返回取消集合。 |
| `session/run-state.ts:12-18` | 已有 `CancelOptions.recurse`（`false` 仅目标自身）。 | 可作为 legacy 兼容入口；f39 产品恒 recursive。 |
| `session/session.ts:946-992` | `cancelBackgroundJobs(background, sessionID, reason?, recurse=true)`：**metadata 递归**，`pending` 只加 `status==="running"` 的 job；中间 job completed ⇒ 孙 job 的 `metadata.parentSessionId` 不匹配。 | **P8 断点**：必须改为 session parent 树闭包 + resolver。 |
| `session/session.ts:452/599-604` | `Session.children(parentID)` 已有（DB `parent_id` 查询）。 | 可作为 `listChildSessionIds` resolver 的落点；也可由 `SessionStore` 注入。 |
| `cherry EurekaAgentService.ts:6104-6135` | `kernelTreeDescendants` 已存在（核 `/children` BFS）。 | tree-leg 兜底现成；只补 residual 记账。 |

> 结论：**核已有“递归取消”的雏形，但不是 f39 需要的“session parent 树闭包”**；且**响应体不携带取消集合**。W1 必须同时修“闭包”与“回传”。

---

## 二、目标接口（W0 冻结）

### 2.1 核 HTTP

```text
POST /session/:id/abort
  request: 可选 AbortPayload（现有；f39 不改语义）
  response (2xx): {
    success: boolean,
    affectedSessionIds: string[],   // K_target: 实际取消的 ses_* 集合；过滤非 session job id
    accepted?: boolean,             // 兼容旧 boolean 调用点
    targetSessionId?: string,
    confirmedAt?: string
  }
```

- **目标是否在 K_target**：目标自身有运行 run 且被取消 ⇒ 目标在 `affectedSessionIds`；目标空闲/已完成 ⇒ 目标**不在**（它没有被取消，属正确排除）。`affectedSessionIds` = 「目标（若被取消）+ 实际取消的运行中后代」。

- **产品链只用 abort/interrupt**；`terminate` 保持现状（可选探针，可加同名字段，但不纳入 T3 产品 PASS）。
- 空 body legacy abort：`affectedSessionIds` 允许 `[]`（没有 terminal 语义），但**产品链不得走空 body**。
- `K_target` = **目标 abort 的响应**；**不汇总逐子 abort**。缺失/冲突记 `R-TARGET-K-ONLY`。
- 只保留 `ses_*`；任何非 session job id（`job_*` 等）在核侧过滤，不得进入响应。

### 2.2 `CancelBackgroundJobsResult`（核内部返回）

```ts
export interface CancelBackgroundJobsResult {
  cancelledJobIds: string[]
  cancelledSessionIds: string[]   // 含 target（若确实有 job/runner 被取消）+ 新发现 session
  unresolvedSessionIds: string[]  // 查不到 / 取消失败 / 无法解析
}
```

- `cancelBackgroundJobs` 返回该结果；**`SessionRunState.cancel` 必须在 `existing?.busy` 分支把 `sessionID` 合入 `cancelledSessionIds`，即使该会话没有任何 background job**；再返回给 `SessionPrompt.cancel`；handler 用它构造 `affectedSessionIds`。
- **target 有运行 run 但无 background job 时不得漏 target**：这是 P1-1 的硬要求；target run 的取消由 runner 的 `existing.cancel` 承担，不能只依赖 `cancelledJobIds`。
- handler 兜底：若 abort 前 `preBusyKernelIds` 含目标且 abort 被受理，目标必须出现在 `affectedSessionIds`；若核返回缺目标 ⇒ 记 **`R-TARGET-MISSING`（红）**，不得静默。
- caller 可忽略返回值（`Session.remove` 不依赖）；**不得**把返回值当唯一取消依据（仍需 `existing.cancel`）。
- **不要求**改 `BackgroundJob` 存储结构；`BackgroundJob` 只提供 `list/cancel`。

### 2.3 `listChildSessionIds` resolver（依赖注入）

```ts
export interface SessionTreeDeps {
  listChildSessionIds(sessionID: SessionID): Effect.Effect<SessionID[]>
}
```

- 由 `Session`/`SessionStore` 注入；**测试可 fake**。
- **不得**在 `cancelBackgroundJobs` 内直接读全局 DB，也**不得**把 job metadata 当作唯一树源。
- 生产实现建议：`Session.children(parentID)` 映射为 id 列表（`session.ts:599-604`）；按需 BFS，避免一次拉全表。

---

## 三、`cancelBackgroundJobs` 目标算法（W0 冻结）

```text
cancelBackgroundJobs(background, sessionID, reason?, recurse=true, deps):
  if recurse === false:
    # legacy 语义：只取消代表 sessionID 自身的 job
    jobs = background.list()
    for job in jobs:
      if job.status == "running" and (job.id == sessionID or job.metadata.sessionId == sessionID):
        cancel(job); cancelledJobIds += job.id
    return {cancelledJobIds, cancelledSessionIds: [], unresolvedSessionIds: []}

  # 1) 构建 session parent 树闭包（不是 job 图）
  closure = { sessionID }
  frontier = [sessionID]
  while frontier not empty:
    parent = frontier.pop()
    children = deps.listChildSessionIds(parent)   # 失败 => unresolvedSessionIds += parent
    for child in children:
      if child not in closure:
        closure.add(child); frontier.push(child)

  # 2) 迭代取消 running job；匹配 sessionId / parentSessionId ∈ closure
  jobs = background.list()
  cancelledJobIds = []
  cancelledSessionIds = []
  loop:
    batch = jobs where status == "running"
            and job.id not in cancelledJobIds
            and (job.metadata.sessionId ∈ closure or job.metadata.parentSessionId ∈ closure
                 or job.id ∈ closure)
    if batch empty: break
    for job in batch:
      cancel(job)                # 失败 => unresolvedSessionIds += resolved session id
      cancelledJobIds += job.id
      sessionIdOfJob = job.metadata.sessionId ?? (job.id ∈ closure ? job.id : null)
      if sessionIdOfJob:
        cancelledSessionIds += sessionIdOfJob
        # 该 session 可能还有未登记的孙：把它加入 closure 并重新枚举
        if sessionIdOfJob not in closure:
          closure.add(sessionIdOfJob)
          children = deps.listChildSessionIds(sessionIdOfJob)
          closure += children

  # 3) 返回
  return {
    cancelledJobIds: unique(cancelledJobIds),
    cancelledSessionIds: unique(cancelledSessionIds ∪ (sessionID if target runner cancelled)),
    unresolvedSessionIds: unique(unresolvedSessionIds)
  }
```

**关键性质**：

1. **中间 job completed 不阻断**：闭包来自 `listChildSessionIds`，不依赖 B 的 job 是否 running；B 在闭包内 ⇒ C（parentSessionId=B）匹配。
2. **新发现 session 动态扩张**：取消一个 running job 后，把它对应的 session 加入闭包并枚举其子；覆盖“孙在取消批次之后才出现”的边界（受同一次 `background.list()` 快照上限约束；再次调用幂等）。
3. **失败可见**：resolver 失败/取消失败逐 id 进 `unresolvedSessionIds`，不得静默。
4. **不递归执行 `Session.remove` 语义**：本函数只取消 job；`Session.remove` 的删除行为不变。

### 3.1 3 层回归样本（W1/T3 必测）

```
A (root) → B (child; B 的 job 已 completed) → C (grandchild; C running)
abort A:
  closure = {A, B, C}            # listChildSessionIds 沿 parent 树
  running jobs = {C.job}         # B.job completed 不匹配也无妨
  C.job.metadata.parentSessionId = B ∈ closure ⇒ cancel C
  result.cancelledSessionIds ⊇ {C}
  HTTP affectedSessionIds ⊇ {C}
```

- 红先证：改前（metadata-only）abort A 时 C 不在取消集合 ⇒ 断言失败。
- 若核未修而 cherry `/children` 树腿补停 C ⇒ 记 `R-KERNEL-RECURSE-GAP`（红，不替代核修复）。

### 3.2 target running + abort（无 background job；P1-1 样本）

```
A running（runner busy），A 无 background job，无后代
abort A:
  SessionRunState.cancel: existing?.busy === true
  ⇒ cancelledSessionIds ⊇ {A}（不是只从 cancelledJobIds 收集）
  ⇒ HTTP affectedSessionIds ⊇ {A}
  ⇒ record: targetRunId = run:<A>:... ∈ affectedRuns[]；target run cause = human_terminated/arbitrated
```

- 红先证：改前只从 `cancelledJobIds` 收集 ⇒ `affectedSessionIds=[]`，targetRunId 无法落到 affectedRuns ⇒ 断言失败。
- T3/T4 必须覆盖该样本，证明 `targetRunId ∈ affectedRuns` 可达。

---

## 四、`K_target` 采集与传输链（端到端）

| 层 | 目标 | 关键约束 |
|---|---|---|
| 核 handler | `abort` 返回 `{success, affectedSessionIds, accepted?}` | 只保留 `ses_*`；`K_target` 来自**目标** abort；不汇总逐子 abort。 |
| U0 adapter `u0_kernel_adapter.py:988-1008` | `interrupt_session(...)` **返回对象**（`{affectedSessionIds, confirmedAt?}`），**不得 `-> None`** | 不吞响应体。 |
| U0 bridge `_handle_interrupt_session:3707-3726` | **透传 JSON**（200 body 非空）；`{"data":...}` 由 cherry unwrap | 空 body = 传输链断。 |
| cherry `interruptKernelSession:1567` / `ById:4732` | 返回 `{accepted, affectedSessionIds, confirmedAt?}` | 旧 boolean 调用点用 `result.accepted`；不得只返回 void/boolean。 |
| cherry `terminateClusterNode` | 用 `stopGovernanceChild` 返回的 `abortK` 计算 affected | `outcomes` 仅校验/兜底，不得作第二权威。 |
| cherry `stopGovernanceChild:5296-5303 + 5360-5368` | **向后兼容**返回 `ChildLifecycleStatus & { abortK?: KTarget }` | `.state/.reason` 等旧字段逐字保留；唯一新增 `abortK`；`ChildSessionCoordinator` 不扩。 |
| governance-child 腿 | `_handle_child_interrupt:3949-3969` 合并 `affectedSessionIds` 进返回体（保留 settlement）；`settle_submission_human_aborted:2033-2053` 由 handler 追加 K；`tryGovernanceChildInterruptOnce` 解析；`interruptGovernanceChildConfirmed` 返回 `{...settle, abortK}`；`stopGovernanceChild` 捕获 | 不得只留 settlement 丢 K。 |
| SDK | 契约变更后 `bun run generate`（`packages/client`） | 不得手改 `src/generated*`。 |

### 4.1 `interruptKernelSessionById` truthiness 迁移（P1-5）

现状：`interruptKernelSessionById` 返回 `Promise<boolean>`。改成对象 `{accepted, affectedSessionIds, ...}` 后，所有 `if (await interruptKernelSessionById(...))` **永真**，必须逐点迁移为 `(await ...).accepted`。

| # | 位置 | 现状 | 迁移 |
|---|---|---|---|
| 1 | `EurekaAgentService.ts:5314` | `if (await interruptKernelSessionById(sid, abortTerminal)) return 'accepted'` | `if ((await ...).accepted) return 'accepted'` |
| 2 | `:5317` | `return (await ...) ? 'accepted' : 'error'` | `return (await ...).accepted ? 'accepted' : 'error'` |
| 3 | `:5347` | `interrupt: async (sid) => ((await ...WithRetry(...)) ? 'accepted' : ...)` | `(await ...WithRetry(...)).accepted ? 'accepted' : ...` |
| 4 | `:6334` | `const interrupted = await interruptKernelSessionById(...)` + truthiness | 改读 `.accepted`，并保留 `.affectedSessionIds` |
| 5 | `:6378` | 同上 | 同上 |

- `interruptKernelSessionByIdWithRetry` 内部同步迁移：返回对象，不得把对象当 boolean；重试逻辑用 `.accepted` 判定。
- **红先证（P1-5）**：构造 `accepted=false` 但对象 truthy 的返回；旧 `if (await ...)` 会放行 ⇒ 断言失败；迁移后 `(await ...).accepted` 为 false ⇒ 不得当 accepted。新增 `accepted=false 不得当 accepted` 用例。
- 迁移点必须在同一窗口完成；遗漏任一点 = f39 终止链假绿。

**envelope**：核响应可能为 `{"data": {...}}`；cherry unwrap 规则 = 有 `data` 取 `data`，否则取顶层；两种都必须保留 `affectedSessionIds`。

**不汇总**：`stopSessionCascade` 逐子 abort 产生的 K **不进入** `K_target`；额外 abort 幂等；缺失/冲突记 `R-TARGET-K-ONLY`。

### 4.2 `stopGovernanceChild` 的 `abortK` 捕获/合并（P2-12）

| 路径 | 返回形状 | `abortK` 规则 |
|---|---|---|
| 正常 `cancelled` | `ChildLifecycleStatus & { abortK?: KTarget }` | 捕获目标 abort 的 K；`.state/.reason` 等旧字段逐字保留 |
| `stopping`（仍在停止） | 同上 | **保留已获非空 K**；不得因 `stopping` 返回空/缺省 |
| `unknown` | 同上 | 保留已获非空 K；无则缺省；不得伪造 |
| 早退 `:5269` | `ChildLifecycleStatus & { abortK?: KTarget }` | `abortK` 可缺省；不得改旧 `.state` 形状 |
| 多次尝试（`try...Once` ×2 / retry） | 同上 | **首个非空 K 优先**；后一次空 K 不得覆盖已有非空 K；冲突记 `R-ABORTK-CONFLICT` |

- `terminateClusterNode` 读 `final.abortK` 计算 affected；`outcomes` 只校验/兜底。
- **不得**把 `abortK` 塞进 `ChildLifecycleStatus` 的旧字段或改名；唯一新增 `abortK`。
- 红先证：`stopping`/`unknown` 返回时丢 K、或后一次空 K 覆盖非空 K ⇒ 断言失败。

---

## 五、cherry `/children` tree-leg 兜底（W1-B2/W2-A3e 共享）

- 触发：`K_target` 缺失，或已记 `R-KERNEL-RECURSE-GAP`。
- 来源：`kernelTreeDescendants(mainKernelSessionId)`（`EurekaAgentService.ts:6104-6135`，现有）。
- 只兜底，不替代核修复；命中记 `R-KERNEL-RECURSE-GAP`。
- tree-leg 发现但无 cherry 映射的 run/id ⇒ 扩展 `kernelOnlySessionIds[]` + 记 `R-TREELEG-KERNEL-ONLY`；不得静默丢弃。
- 排除 target、排除已确认的 K 映射、排除 succeeded（除非 preBusy 证明被打断）；按 `(sessionId,runId)` 去重；顺序接在 `cherryLegConfirmed` 之后。

---

## 六、runId / turnId 冻结（spec §2.0.1；W0 必填）

### 6.1 runId 来源冻结（P2-9 / P2-11）

| 项 | W0 冻结值 |
|---|---|
| `runIdSource` | **`cherry_fallback`**（当前核没有可稳定取得的 run id） |
| `kernelRunIdField` | **`null`（当前基线无字段）**。若 W1/V2 引入核 run id，必须以**实际字段名**回填本表并更新契约注释；**不得把猜测字段写入契约**。 |
| 回退格式 | `run:<sessionId>:<startedAtMs>:<seq>` |
| `sessionId` 空间 | **cherry 会话 id（`session_*`）**；与 `affectedRuns[].sessionId` 同空间；核 id 另由 `cascade[].kernelSessionId` / `kernelOnlySessionIds` 对账 |
| `startedAtMs` 来源 | cherry 主进程 run start 事件时间 → 首个 user/task message `time.created` → prompt 受理时间；三者都不可得 ⇒ **不伪造**，记 `R-RUN-UNMAPPED` |
| `seq` 来源 / 落点 | **`EurekaAgentService.ts`（AUTH-CH / WP8-C）新增 per-session `runSeqBySession: Map<cherrySessionId, number>`**；首次使用 seed = `terminalRecordStore.list(sessionId).length + 1`（WP8-R store 未就绪则 1）；同进程单调递增；重启后以 `max(existingSeq, recordCount+1)` 防碰撞；**不得**全局计数器、不得跨 session 共享 |
| `seq` 持久化 | 本轮**不落 public**；如需跨重启严格单调，随 `agents.db` session 元数据或 WP8-R record store 的 `max(seq)` 恢复；否则 `startedAtMs` 已提供唯一性兜底（登记 `R-SEQ-RESTART` 残余） |
| `turnId` | `originInputId` 优先 → 现有 turn boundary 派生 → `unassigned`/null；**不得**把当前回合冒充历史 turn |

- 若核 id 与回退都不可得 ⇒ `R-RUN-UNMAPPED`（不造 runId）。
- `(sessionId,runId)` 为 record store / affectedRuns / cascade 的主键；`affected[]` 只用 sessionId 投影去重。

### 6.2 不变式

- 同 run 稳定：同一 run 生命周期内 `runId` 不变。
- 跨 run 唯一：同一 session 不同 run `runId` 不同；`(sessionId,runId)` 全局唯一（合成主键）。
- `affectedRuns[]` / `cascade[]` / record store 主键均用 `(sessionId,runId)`；`affected[]` 只用 `sessionId` 投影去重。

### 6.3 turnId

- `turnId := originInputId` 优先（f27 I10 H3=D）；缺失时按现有 turn boundary 派生；再缺失 = `derived`/`unassigned` 显式标签（`turnSource`）。
- **不得**把当前回合冒充历史 turn。

### 6.4 受理快照

- 终止入口第一步（先于 abort）冻结 `RunSnapshot: sessionId → {runId,turnId,turnSource,state}`（目标 + 已登记目标子树会话）。
- `K_target` 的每个可映射 cherry 会话按快照取 `runId`；快照无该会话/无 run ⇒ `R-RUN-UNMAPPED`（逐 id 落），**不得编造**。
- **不得用 abort 之后的 state/run 回填快照**。

---

## 七、V2 授权与实施边界

- **V2-1 待裁**：`abort` 的 affected 承载形状（响应变体 vs 新端点）；`mode` 是否保留（产品恒 subtree，内部兼容）。
- **V2-2 待裁（已建议）**：`cancelBackgroundJobs` 注入 resolver 的 profile（`Session` vs `SessionStore`）；W0 推荐 `Session.children` 映射，测试 fake。
- 实施顺序（W1）：`cancelBackgroundJobs` + 单测（3 层）→ handler K → SDK generate → U0 adapter/bridge → cherry 传输链。
- **回退**：删除核改动（含递归）+ 恢复基线 + 撤销 SDK 生成物；cherry `/children` 兜底保留；登记 V2 未获/回退原因。

---

## 八、验收钩子（W1/T3/T4）

1. task-class 与 governance-child 两腿：目标 abort 响应非空、bridge JSON 含 `affectedSessionIds`、cherry 返回对象（非 void）、`terminateClusterNode` 用 `K_target`、`abortK` 非空。
2. 3 层样本：A→B（job completed）→C（running），abort A 必停 C 且 `K_target` 含 C。
3. 只保留 session id：响应中不得出现非 `ses_*` job id。
4. terminate 仅探针：不得作为 T3 产品 PASS。
5. 红先证：改前无字段 / `-> None` / metadata-only 递归 ⇒ `AssertionError`（见 tasks §3.1）。
6. 器械自检：真实核探针的 PID/端口 owner 与预期一致；观测动作发生才判红/绿。

---

## 九、W0 未做

- 未改 `opencode/**`、未改 U0、未改 cherry；未跑核/bridge live；未启 dev。
- 未宣称 V2 已获；未宣称 T3/T4 通过。
