# f39 · 统一终止语义 · 定形面（spec.md）

> **锚位**：S5 支线 f39 的**四锚之「定形面」**（定形=本文件 / 结构=topology.md / 执行=tasks.md / 证据=checklist.md / 交接=note.md）。
> **性质**：**规划面**。本文件只定语义、判据、接口、红线与门位；**不实现产品代码**，**不写** `public/` / `cherry-studio-v1.9/` / `opencode/`，**不自宣闭合**。
> **依据（已裁决）**：`.trae/documents/20261105_模块0_全局终止语义分析.md`（下称「分析」）§3 入口表 / §5 冲突 / §6 模型 / §8 Q1–Q6 / **§11 裁决回灌**；`.trae/documents/20261105_模块0_run级生命周期与回合存在性.md`（下称「run 设计」）§一/§二/§三/§五；f27 四锚；f34 四锚 + `ledger/v3/{eng_terminate,f27_iface}.md`；`public/schema/subagent/**` + `CHANGELOG.md`；`AGENTS.md §4.2.1/§4.5/§4.15/§4.16`。
> **生命周期**：基线（语义少变）；结构/执行走 topology/tasks 的 append-only 追加。
> **状态**：**未实现、未闭合、T1 警示放行**；本版为 **v14（T1 第十三轮 P2 回修）**：**nodeActivity 载体定案 = renderer `deriveNodeActivity(runState,subtreeActivity)`**（不改 run 状态机/`deriveProjections` 签名/`subagent_tree` 1.0.0）；`coerceLegacyState` 不变 + 独立 `coerceNodeActivity`；`data-state` 保留 9 态 + **`data-node-activity`**；tree-leg kernel-only；`subtreeActivity` API 形状统一；写面/authorization 补齐。**保留 v8 K 链/governance-child/P2 不回退**。**v15（2026-11-06）**：W0 交付 + GN-004 W0 警示放行（P0=0/P1=6/P2=12）+ P1-1..P1-6 / P2-1..P2-12 回修；**V1/V2 可提交但不可冻结/开工；W1 不开始**。

---

## 一、目的与价值

把「终止」从**四层各自定义**（核执行层 / UI 意图层 / cherry 记录层 / URSL 内容层，见分析 §4）收敛为**一条可判定的端到端语义**：用户按一次「终止」= 终止该会话及**所有仍在运行的下级树会话**；空闲/已完成后代**保持原终态，不重写历史**；核是「执行是否停止」的唯一权威；cherry 只记录本次终止事务；renderer 只投影终态；delete/close/abandon/undo 属另一轴，**不混入本语义**。

价值判据：

- 用户不再面对「仅终止该节点 / 含下级」的二选一，也不再出现「执行已停但 UI 仍 running」（分析 §5 C1/C10、f34 T3-5 根因）。
- 审计能回答「这次终止到底停了什么」：一次调用一条聚合 `TerminalRecord`，`affected[]` 由核返回的实际取消集合确定。
- 后代被连带终止有独立可辨语义（`cancelled` + `cause=cascade`），不再与「用户直接终止我」共用 `failed(human_aborted)`。

---

## 二、已裁决语义（逐字落地，不得改写）

> 来源 = 分析 §11.1–§11.5（人类 2026-11-05 裁决回灌）。**本节即本轮唯一语义正本**；实现/契约/测试不得另立口径。

1. **终止范围（v9 run 级）**：**终止 = 结束目标会话的当前 run + 所有仍在运行的下级 run**；**空闲/已完成 run 保持原终态，不标记 terminated、不重写历史**；**会话本身保留，可续接新 run**。`node` 语义**退役**；产品路径不再存在「仅终止该节点」。
2. **UI**：去掉 node/subtree 二选一，**只保留一个「终止」按钮**。
3. **连带终止**：新增语义「**父级终止的连带终止**」。技术承载建议 = `state=cancelled` + `cause=cascade`（**共享 `TerminalCause` 不增 `cascade`；`cascade[]` 条目用独立 const；原话引文中的「MINOR」仅记录语义，版本以 §5.3 V1 结论为准，主推 MAJOR**）；不得用 `failed`（不是失败）、`abandoned`（不是保留分支）、`unknown`（不是证据不足）。
4. **受影响集合（run 级）**：`affectedRuns[]` = 本次终止**实际影响的 run**；`affected[]` = 其 session 投影；**产品链只取目标 abort 的 `K_target := affectedSessionIds`**（Q3=B；分析 §11.3；设计 A）；`terminate` 仅可选探针；id 空间、顺序、去重、kernel-only、root 例外见 §2.1。
5. **事务边界（v9 run 级）**：**一次终止调用 = 一条聚合 `TerminalRecord`**（目标 run + `affectedRuns[]` + `affected[]` + `kernelOnlySessionIds[]` + 每 run cascade 状态；Q4=A）。**root/全局停止按统一根记录**（§2.1/P0-A/P0-B）。
6. **分轴**：终止是**执行面不可逆事件**；`delete`/`close`/`abandon`/`undo` 另轴，**不混入本次终止**；模型 D（动作彻底分轴）为北向终态，**不在本轮实现**。
7. **f34 T3-5**：**N7 可退役；N6/N13 维持 f34 待裁，不得静默退役**；T3-5 以 **subtree 语义**判定；**C-f34-3 记为「未达成」，不是既有绿证**；guard subtree 既有证据按新聚合口径重算。

### 2.0 session / run / turn 拆分（v9 新增，设计前置）

> 依据：`.trae/documents/20261105_模块0_run级生命周期与回合存在性.md`（下称「run 设计」）§一/§二。**本轮终止语义 = run 级**；session/turn 不因终止死亡。

| 对象 | 定义 | 标识 | 说明 |
|---|---|---|---|
| **session** | 可继续对话的容器（核 `ses_*` / cherry `session_*`） | `sessionId` | 长生命周期；终止不删除；只有 close/delete 才结束（另轴） |
| **run / incarnation** | 会话的一次执行：一条 user/task prompt 起，stop/complete/fail 止 | `runId`（来源待 WP1/WP2 设计；无则 `sessionId+startedAt+seq`） | 短生命周期；终态只对该 run 不可逆 |
| **turn** | 父会话的一轮用户交互 | `turnId`（现有 turn boundary/originInputId 体系） | 中生命周期；一个 turn 可含多个 session/run |

1. **终止 = 活动范围终止（activity-scoped）**：作用于目标子树**当前全部运行 run**（目标自身若在运行则含 + 仍在运行的后代）；**「仍在运行」= 非终态 run（含 `blocked` 等待权限/问答的 run）**；空闲/已完成 run 保持原终态；会话保留。**target 自身 idle/已完成不构成 no-op 条件；只有 `runningRuns(subtree) = ∅` 才 no-op**（v12 人类终裁）。
2. **续接**：同一 session 开新 run；父会话同一 `task_id` 续接 = 同一 child session 新 run；节点从 terminated 回到 running（新 run 段）；**旧 terminal record 保留为历史，不覆盖**。
3. **回合存在性（P0-1 改写）**：**节点身份 = session**（`subagent_tree.id` / `ClusterTreeVM.nodes` 键唯一，**不改成 occurrence 节点、不重复节点 id**）；同一 session 跨回合的「存在」**复用现有 `usageInstances` reuse instance**——origin 实例 id = 真实 `childSessionId`，复用实例 id = `reuse:<usageOriginInputId>:<childSessionId>`（`planUsageInstances` / `annotateUsageNodes` / `projectUsageInstanceIds` 既有机制）；当前回合按 usage 注记呈现，**旧回合由 `turnArchive`/归档保留**；**不引入 `(session,turn)` 作为节点 key**。
4. **停止/终止统一到 run 层**；`close`/`delete`/`undo` 另轴（模型 D 北向，不在本轮）。
5. **契约/投影同步**：`TerminalRecord` 是 run 终止记录（含 runId/turnId）；`subagent_state` 按 run 表达，并通过**新 run incarnation 记录**从 terminal 回到 running（**不改写旧终态、不新增终态→running 转移边**）；`subagent_tree` 仍按 **session 唯一 id**；f27/模块12 的 terminalFacts 保持 **sessionId 键 + runId/runStartedAt 有效性门**（R8 E4 已 run-aware），树节点 id 恒为 `childSessionId`。
6. **回合视图不变量**：`subagent_tree.id` 唯一；`turnArchive` 的跨原点业务节点 id 交集 = 0（会话根除外，`intersectTurnIds` 既有口径）；复用实例 id 只活在 usage/归档投影，**不回写真实树 nodeId**。
7. **`blocked` 属终止范围**：`requested/spawning/running/blocked/settling` 均为非终态 run；终止时应被取消；`K_target` 若含之则进 `affectedRuns[]`/`affected[]`；终态（`succeeded/failed/cancelled/unknown`）不重写。

### 2.0.1 runId / turnId 不变式（P1-1；W0 冻结）

**runId 不变式（必须同时成立）**：

1. **同 run 稳定**：同一 run 在其生命周期内 `runId` 不变；record/frame/tree/terminalFacts 引用同一 run 时必须同值。
2. **跨 run 唯一**：同一 session 的不同 run `runId` 不同；`(sessionId, runId)` 全局唯一（合成主键）。
3. **来源优先级（W0 冻结）**：① 核 run/turn 标识（若 WP1 可稳定取得，如 run id / message/part 序列）→ ② `sessionId + startedAt + seq` 回退（`seq` = 同 session 单调递增整数）；两者都不可得 ⇒ 不得伪造，记 `R-RUN-UNMAPPED`。
4. **冻结动作**：W0 必须把「核 id 的具体字段名 / 回退串格式 `run:<sessionId>:<startedAtMs>:<seq>` / seq 单调源」写入 W0-K1 设计档与契约注释；WP8-R 只消费冻结结果，**不得在实现期另造格式**。
5. **`(sessionId, runId)` 去重**：`affectedRuns[]` / `cascade[]` / record store 的主键均用该组合；`affected[]` 只用 `sessionId` 投影去重（见 §2.1）。
6. **turnId**：`turnId := originInputId` 优先（f27 I10 H3=D）；缺失时按现有 turn boundary 派生；再缺失 = `derived`/`unassigned` 显式标签（`turnSource`），**不得把当前回合冒充历史 turn**。

**受理快照（终止入口第一步，先于 abort）**：

- `RunSnapshot`：在受理终止时冻结 `sessionId → {runId, turnId, turnSource, state}`（目标 + 受理时已登记的目标子树会话）；用于把 `K_target`（核 id）映射到 run。
- `K_target` 的每个可映射 cherry 会话按快照取 `runId`；快照无该会话/无 run ⇒ 该 id 记 `R-RUN-UNMAPPED`（证据残余），**不得编造 runId**；T4 的 PASS 要求 `R-RUN-UNMAPPED = 0`；非 0 ⇒ FAIL（可归因后重跑）或 UNDECIDABLE（快照不可得）。
- **不得用 abort 之后的 state/run** 回填快照（避免把「终止后新 run」误判为受影响 run）。

### 2.0.2 活动范围终止（activity-scoped termination；v12 人类终裁，覆盖 v11 no-op 口径）

> **人类终裁（2026-11-06）**：终止 = **活动范围终止**——作用于目标子树当前全部运行 run（目标 + 仍在运行的后代）；**targetRunId 可选**；**affectedRuns[] 权威**；**只有整棵子树全静默才 no-op `already_terminal`**。v11「target 空闲但有运行后代 = no-op」**删除**。

**定义**：

```
runningRuns(subtree) := { target 自身 run（若为非终态）}
                     ∪ { 目标所有后代中状态为非终态的 run }
非终态 = requested / spawning / running / blocked / settling
```

1. **终止作用域**：`runningRuns(subtree)`。target 自身空闲/已完成**不影响**后代运行 run 被终止；target 自身在运行则一并终止。
2. **targetRunId 可选**：target 有运行 run ⇒ `targetRunId` 为该 run（必存在于 `affectedRuns[]`）；target 无运行 run ⇒ `targetRunId` 省略/null，`targetTurnSource='unassigned'`，record 仍可产生（`affectedRuns[]` = 后代运行 run）。
3. **affectedRuns[] 权威**：`affectedRuns[]` = 本次实际影响的运行 run（按 `(sessionId,runId)`）；`affected[]` 仅为其 session 投影；非 root record 仍 `minItems:1`，但 **target 仅在自身有运行 run 时才在 `affected[]`**（A1 条件化，见 §2.1）。
4. **no-op 条件**：**仅当 `runningRuns(subtree) = ∅`** ⇒ `already_terminal` no-op：`record=null`、无 abort/K/frame，登记 `R-ALL-SILENT-NOOP`（不落契约字段）。
5. **UI 入口**：按**子树活动**启用/禁用——`subtreeActivity.active=true`（任一运行 run，含后代）即可终止；只有全部静默才 `data-terminate-disabled="true"`。`ClusterTreeCanvas.tsx:194 canAct` / `NodeActionPanel.tsx:115 confirm` 须改为读子树活动，不得只看 target 自身 state。
6. **核递归断点**：`cancelBackgroundJobs` 本轮修核——沿 session parent 树（不仅 job metadata）递归，中间子会话 job 已完成时仍能找到孙；cherry `/children` 树腿兜底（§5.1/WP1/WP3）。
7. **T4/T10/S6/S9/S10**：record 分支断言 `affectedRuns` 权威；no-op 分支仅全静默；target idle + 后代 running 走 S10；父状态走 T13/S9。
8. **不阻塞 background**：activity-scoped 只影响终止门与状态投影，不改变父回合结束语义（D9 保留）。

### 2.0.3 `nodeActivity` = renderer/节点投影层（v14 定案）

> **终裁（v14）**：`nodeActivity` 是 **renderer/节点投影层**，由 **`deriveNodeActivity(runState, subtreeActivity)`** 计算；**不改 `subagent_state` run 状态机、不改 `deriveProjections(state)` 签名、不改 `subagent_tree` 1.0.0**。`waiting_children` **不是 `SubagentState` 枚举值**，只是 `nodeActivity` 的一个值。父 run 状态仍 `succeeded`（或原终态）。

1. **函数定义（正本）**：`deriveNodeActivity(runState: SubagentState, subtree: SubtreeActivity): NodeActivity`；`NodeActivity = 'running'|'waiting_children'|'completed'|'terminal'|'idle'|'unknown'`。canonical 纯函数落 **`modules/模块12_集群树可视化/src/domain/state.ts`**（经 `@eureka/cluster-tree` 导出）；cherry renderer `services/subagent/subagentState.ts` 消费/转出同一实现，不另造第二套逻辑。
2. **映射优先级（P2-4，钉死）**：
   1. `runState ∈ {spawning,running,settling}`（`blocked` 按现有活动口径）⇒ **`running`**（即使后代也活跃，**不得**标 waiting）；
   2. `runState ∈ {succeeded,failed,cancelled}` 且 `subtree.active || subtree.activityUnknown` ⇒ **`waiting_children`**；
   3. 否则 `runState='succeeded'` ⇒ **`completed`**；`failed/cancelled` ⇒ **`terminal`**；
   4. 无 run/idle ⇒ `idle`；`runState='unknown'` ⇒ `unknown`（不伪造 completed）。
3. **`isRunning` 仍只含 run 态**：`spawning/running/settling`（`blocked` 按现有独立投影）；**不含 waiting_children**。tree activity 判定把 `nodeActivity='waiting_children'` 计为**活动祖先**；`deriveProjections(state)` 签名与输出（`isRunning/isTerminal/isBlocked`）**不变**。
4. **schema 承载（可选，最多）**：W0 如确需 schema，只允许 `subagent_state` 增**可选派生投影字段 `nodeActivity`**（read-only，由 cherry 聚合填充；**不进入 `states`/`transitions`、不参与状态转移**）。不得把 waiting_children 加入 `states` 枚举；不得改 `deriveProjections` 签名或 `subagent_tree` 1.0.0。
5. **权威**：子树活动 = **cherry 投影聚合**。`subtreeActivity(sessionId)` 以核 `/session/status` + `/session/:id/children` **BFS** 计算本会话 + 全部后代；`active=true` 当且仅当任一非终态 run（或 `activityUnknown`）；**renderer 只投影**（`rootPhase.ts`/`ClusterTreeTrigger.tsx`/module12 只消费聚合结果）。
6. **unknown / 假 idle**：任一 `/status` 或 `/children` 查询失败/超时 ⇒ `activityUnknown=true`，**不得**判 completed/inactive；终止门按 active 处理（不 no-op）；`deriveNodeActivity` 返回保守 `waiting_children`（仅当 run 为终态）；审计 `R-SUBTREE-ACTIVITY-UNKNOWN`。**spawn→runner-busy 出生窗**：子会话刚创建、`/status` 尚未登记 busy 时按出生宽限（`spawnGraceUntil`，默认 180s）**不得判不活跃**；宽限内 `active=true`/unknown，宽限后仍无 busy 才转 idle。
7. **UI 锚点（P2-9）**：`data-state` **保留 run state（9 态）不变**；新增 **`data-node-activity="waiting_children"`** 承载父等待。T13 断言 `data-node-activity`，**不要求** `data-state=waiting_children`；避免 V10.3 状态语法/终态区分回归。
8. **T13**：父 run 已 `succeeded` 但子树活跃 ⇒ `data-node-activity=waiting_children`；全部结束 ⇒ `completed`/原终态；不得在子孙运行中显示 `completed`。

### 2.1 affected / cascade 的精确定义（消歧 + id 空间）

**id 空间（强制，P0-1）**：

| 空间 | 形态 | 出现字段 |
|---|---|---|
| **核 id** | `ses_*`（opencode session id） | 核响应 `affectedSessionIds[]`（WP1）；记录 `kernelOnlySessionIds[]`、`cascade[].kernelSessionId?`（对账用） |
| **cherry id** | `session_*`（agents.db / UI session id） | `targetSessionId`、`affected[]`、`cascade[].sessionId` |
| **映射** | `M: ses_* → session_*`（cherry 会话登记表；**列名归属 = WP3**，WP2 只定义契约字段；验收以运行期对账为准） | 对账中间量，不落 record |

**字段正本**：

| 字段 | id 空间 | 正本定义 | 顺序 / 去重 | 明确排除 |
|---|---|---|---|---|
| `targetSessionId` | cherry | 本次终止的**发起目标会话**（单值，身份/幂等锚） | — | — |
| `targetRunId`（v12 optional） | run | 目标会话**当前被终止的运行中 run**（§2.0.1 不变式；受理快照取得）；**target 有运行 run 时必填且必在 affectedRuns；target 空闲时可省略/null（activity-scoped）** | — | 历史 run；未运行 run；未映射 run（记 `R-RUN-UNMAPPED`）；全静默 no-op |
| `targetTurnId` / `targetTurnSource`（v12 required/nullable） | turn | 目标 run 的 turn：`targetTurnId` = `originInputId` 优先 / turn boundary / null；`targetTurnSource ∈ {origin_input, derived, unassigned}`；target 无运行 run ⇒ `targetTurnId=null` + `unassigned` | — | 猜测值；当前回合冒充历史 turn |
| `affectedRuns[]`（v12 activity-scoped 权威） | cherry run | **run 级受影响集合**：`{sessionId, runId, turnId?, state, cause}`；**= `runningRuns(subtree)` 的实际取消集合**：target 当前 run（若有）+ 实际取消的后代运行 run（**含 blocked**）；**未运行/已完成 run 不进**；**kernel-only run 显式豁免**（见 §2.1 末条，由 `kernelOnlySessionIds[]` 作 session 级审计） | target run 首位（若有）+ 核返回顺序；按 `(sessionId,runId)` 去重 | 未运行 / 已完成 / 未被取消 run；kernel-only run（显式豁免，记 `R-KERNEL-RUN-1`） |
| `affected[]`（session 投影） | cherry | 由 `affectedRuns[]` 的 `sessionId` 去重投影；**target 仅在其自身有运行 run 时进入**；root 见 §2.1 root 例外；**保留给旧消费者**；kernel-only 不进入 | target 有 run 时首位 + 核返回顺序经 `M` 映射；去重保首现 | 未运行 / 已完成 / 未被取消的后代；target 空闲时 target 本身；kernel-only / unmapped |
| `kernelOnlySessionIds[]`（新增，条件式版本） | **核** | 核返回**实际取消但无法解析为 cherry 会话**的 id（kernel-only / unmapped）+ **tree-leg 发现的 kernel-only 候选**（`R-TREELEG-KERNEL-ONLY`）；与 `affected[]` 为不同 id 空间；**承载 kernel-only run 的 session 级审计**（run 级精确性本轮显式豁免 `R-KERNEL-RUN-1`） | 核返回顺序；tree-leg 追加；去重保首现 | 可映射 id；未取消 id；cherry id；out-of-subtree/root-self（证据原因） |
| `cascade[]`（可选，条件式版本） | cherry run | 每个**被连带终止且有 cherry id 的后代 run**：`{sessionId, runId, turnId?, kernelSessionId?, state:'cancelled', cause:'cascade', confirmedAt?}` | 与 `affectedRuns[]` 后代同序；按 **`(sessionId,runId)`** 去重（**不是** sessionId） | 目标 run；直接终止/非连带 run；kernel-only（无 cherry id） |
| 顶层 `actor/state/cause`（v13） | — | **终止事务归因**：human ⇒ `cancelled/human_terminated`；guard ⇒ `failed/arbitrated`；**target 自身 run 的归因由 `affectedRuns[]`（若 target run 存在）承载**；target 空闲时顶层仍表达事务归因 | — | `cause=cascade` **不得**作顶层 cause；target run 归因不得与事务归因混用 |

**root / 全局停止的统一根记录（P0-A/P0-B）**：

- `RootTerminalRecord` = **统一根记录**（原「仅 guard、仅 failed」语义退役）：
  - `scope='root'`、`parentSessionId=null`、`targetSessionId` = 根会话 id。
  - `actor`：`guard`（guard 根仲裁）或 `human`（人类根/全局停止）。
  - `state`：guard ⇒ `failed`；human ⇒ `cancelled`。
  - 顶层 `cause`：guard ⇒ `arbitrated`（允许既有 `hung`/`timeout`）；human ⇒ `human_terminated`；**顶层 cause 不得为 `cascade`**（连带终止只进 `cascade[]`）。
  - `affected[]`：**不含根自身**（根由记录顶层承载；保留 root 例外）；可空（root 无运行中后代时 `[]`）。
  - `kernelOnlySessionIds[]`：只放根后代中「核返回但无 cherry 映射」的核 id；**根自身核 id 不得进入**（`root-self` 例外）。
  - `cascade[]`：仅根后代中**有 cherry id** 的连带终止；根自身无 cascade 条目。
  - `evidence`：root human/guard 变体仍须至少 2 条不同 source（典型 = action_receipt + idle_confirm），不得因 human 变体降低证据门。
  - **schema `allOf`（P2）**：`actor=guard` ⇒ `state=failed` 且 `cause ∈ {arbitrated,hung,timeout}`；`actor=human` ⇒ `state=cancelled` 且 `cause=human_terminated`。
- **root run 级例外（P1-4，钉死）**：`affectedRuns[]` 只收**根后代**的 run（不含根 run；根 run 由顶层 `targetRunId` 承载）；`affected[] = unique(affectedRuns[].sessionId) \ {targetSessionId}`（即「affectedRuns 的 session 投影去掉根」）；`affected[]` 可为 `[]`。
- **非 root run 级口径**：`affectedRuns[] = [targetRun] ∪ descendantRuns`；`affected[] = unique(affectedRuns[].sessionId)`（含 target；target 首位）。
- 非 root `TerminalRecord`：`affected[]` **不得为空**（`minItems:1`）；`targetSessionId ∈ affected` **仅当 target 自身有运行 run**（A1 条件化；activity-scoped v12）；target 空闲但后代运行时 `affected[]` = 后代 session 投影，target 不在其中。
- 任何非 root 记录留空 `affected` = 违规；任何 root 记录把根自身写入 `affected`/`kernelOnlySessionIds[]` = 违规。
- **kernel-only run 显式豁免（P1-4）**：`affectedRuns[]` 只收有 cherry id 的 run；kernel-only run 不进入 `affectedRuns[]`（`R-KERNEL-RUN-1`），由 `kernelOnlySessionIds[]` 作 session 级审计。I8/T4 同步为「kernel-only 至少 session 级审计」；若 V1 要求 run 级精确，可在契约增 `kernelOnlyRuns[]`（另裁，不阻塞本轮）。

**K := K_target（P1-a/P1-NEW；设计 A）**：

```
K_target := 目标会话那一次 abort 的响应 affectedSessionIds
```

- **只取目标 abort 的 K**；核 abort 本身递归取消运行中后代，因此该响应应含目标 + 被级联取消的后代。**不要求逐子 abort 汇总**。
- `stopSessionCascade` 的逐子 abort 产生的 K **不汇总**；额外 abort 幂等；缺失/冲突记 `R-TARGET-K-ONLY`。
- `K_target` = 核**实际取消集合**，与核响应/status/DB 一致；**不要求覆盖整棵树的全部后代**；受理前已 idle/已完成者**不在 K_target 属正确排除**（保持原终态）；受理后新 spawn 的会话不属于本次 K_target。**WP1 采集只保留 session id（`ses_*`），过滤非 session job id**（P2-8）。
- 不另设 `actualCancelled` 第二集合；确认窗口 `W_confirm`（默认 30s，须 < §4.16 单次 5min）只用于 **T3 验证**：`K_target` 中任一 id 未在窗口内确认 ⇒ T3/T7 失败。**`unconfirmed` = 证据残余 `R-UNCONFIRMED`，不落契约字段**。
- **`preBusyKernelIds`**（P2-4）：**abort 前采集 busy 快照**；abort 后按 `busy ∩ (K_target_in ∪ 目标子树核 id)` 过滤（全核 id，不跨 id 空间）；`W_confirm` 后任一仍 running ⇒ **RED(MISSING_CANCEL)**（T4 反演）。全局停止须补采集或显式 `N/A`（不得推断）。
- **runId 映射（P1-1）**：`K_target` 的每个可映射 cherry 会话按 §2.0.1 受理快照映射 `runId`；`affectedRuns[]` 只用快照 runId；快照缺失/无 run ⇒ `R-RUN-UNMAPPED`（证据残余，逐 id 落；不编造 runId）。**T4 PASS 要求 `R-RUN-UNMAPPED = 0`**；非 0 时按可归因重跑或 UNDECIDABLE 处理。`targetRunId` 必须来自同一快照。

**K 传输链（P1-NEW；端到端必须可达）**：

| 层 | 现状 | 目标 | 责任 |
|---|---|---|---|
| 核 | `abort` 返 Boolean/acceptance；`terminate` 返 acceptance | **产品链只用 abort**：目标 abort 响应含 `affectedSessionIds`（K_target）；`terminate` 仅可选核探针 | WP1/V2 |
| U0 adapter `u0_kernel_adapter.py:988-1008 interrupt_session` | `-> None`，丢弃响应体 | 返回 `{affectedSessionIds, confirmedAt?}` | WP6 |
| U0 bridge `u0_http_bridge.py:3707-3726 _handle_interrupt_session` | `await interrupt_session(...)` 后 `return None`（200 空 body） | **透传 JSON**；核 envelope `{"data": ...}` 由 cherry 按规则 unwrap | WP6 |
| cherry `interruptKernelSession:1567` / `interruptKernelSessionById:4732` / `tryKernelSessionInterruptOnce` | `interruptKernelSession` = `Promise<void>`；`ById` = `Promise<boolean>` | 保留响应体并返回 `{accepted, affectedSessionIds,...}`；旧 boolean 调用点用 `result.accepted` 适配 | WP3 f39-only |
| cherry `terminateClusterNode` | `affectedFromOutcomes(report.outcomes)` | **用 `stopGovernanceChild` 返回的 `abortK` 计算 `affected`**；`outcomes` 仅校验/兜底 | WP3 |
| cherry `stopGovernanceChild` | 返回 `ChildLifecycleStatus`（`.state/.reason` 等；不承载 K） | **向后兼容返回 `ChildLifecycleStatus & { abortK?: KTarget }`**（保留 `.state/.reason` 等旧字段；唯一新增 `abortK`；`abortK` = 目标 abort 响应）；`ChildSessionCoordinator` 不扩 | WP3/JOINT-F34 |
| governance-child 入口链 | `GovernanceDock.tsx:149-160` → `ClusterTreePanel.tsx:338-345/381-391` → `terminateClusterNode` → `stopGovernanceChild` → `interruptGovernanceChildConfirmed:5325-5331` | 入口不变；下游统一携带 abortK | WP3/WP4 |
| U0 bridge `_handle_child_interrupt:3949-3969` | 调 `interrupt_session` 后只 settlement，无 K | **把 `affectedSessionIds` 合并进返回体，保留 settlement 字段** | WP6 |
| `settle_submission_human_aborted:2033-2053` | 无 `affectedSessionIds` | **由 handler 在 settlement 结果上追加 K**（settlement 本身不改；二者择一已定） | WP6 |
| cherry `tryGovernanceChildInterruptOnce` / `interruptGovernanceChildConfirmed:5325-5331` | 仅 settle，无 abortK | 解析 K；`interruptGovernanceChildConfirmed` 返回 `{...settle, abortK}`；`stopGovernanceChild` 捕获 abortK | WP3 |

- **产品路径 = abort/interrupt**；`terminate` 仅可选核探针，未纳入产品链。目标 abort 空 body/无字段 = **传输链断**，T3/T4 判 FAIL/UNDECIDABLE，不得以 outcomes 兜底冒充 PASS。
- **governance-child target 腿**：`_handle_child_interrupt` 返回体必须含 K；`tryGovernanceChildInterruptOnce` 解析；`interruptGovernanceChildConfirmed` 返回 `{...settle, abortK}`；`stopGovernanceChild` 捕获。不得只留 settlement 丢 K。
- **U0 不得吞响应体**；`u0_kernel_adapter.interrupt_session` 不得再 `-> None`。
- **envelope**：核响应可能为 `{"data": {...}}`；cherry unwrap 规则 = 有 `data` 取 `data`，否则取顶层；两种都须保留 `affectedSessionIds`。
- **多 abort 不汇总**：`stopSessionCascade` 逐子 abort 的 K 不进入 K_target；缺失/冲突记 `R-TARGET-K-ONLY`。

**K_target ∪ cherry-leg 并集口径（P1-3/P2-10）**：

> 下文 `K` 均指 `K_target`。

- `cherryLegConfirmed`：来源 = **`stopGovernanceChild` 返回且 `final.state==='cancelled'` 的 cherry id 集合**；**排除 target**、**排除 `M(K_target_in)`**、**排除 `succeeded`**（除非 preBusy 证明受理时 busy 且被打断）（P2-4/P2-5/P2-new3）。
- **`treeLegConfirmed`（v14）**：来源 = **`/children` / `kernelTreeDescendants` 树腿实际确认停止的 cherry 后代 run**；**仅当 `K_target` 缺失或已记 `R-KERNEL-RECURSE-GAP` 时启用**；**排除 target**、**排除 `M(K_target_in)`**、**排除 `succeeded`**（除非 preBusy 证明受理时 busy 且被打断）；按 `(sessionId,runId)` 去重；runId 经受理快照映射（无法映射记 `R-RUN-UNMAPPED`，不伪造）；**顺序接在 `cherryLegConfirmed` 之后**。树腿只兜底，不替代核修复。**tree-leg kernel-only（P2-5）**：树腿发现但无 cherry 映射的运行/id 不进 `affectedRuns`，**扩展 `kernelOnlySessionIds[]` 来源**并记 **`R-TREELEG-KERNEL-ONLY`** 残余；不得静默丢弃。
- `affected[] = ([target] if target 有运行 run) ∪ M(K_target_in) ∪ cherryLegConfirmed ∪ treeLegConfirmed`（去重；target 有 run 时首位；root 去 target）。
- `kernelOnlySessionIds[]` = `K_target_kernel_only ∪ K_target_unmapped ∪ treeLegKernelOnly`（仅核返回/tree-leg 发现但无 cherry 映射；treeLeg 残余记 `R-TREELEG-KERNEL-ONLY`）。
- `unconfirmed` = `R-UNCONFIRMED` **证据残余**（K_target/cherry-leg 候选在 `W_confirm` 内未确认），不落契约字段，不进 affected。
- `outcomes` 只作**校验**（P2-2/P2-3）：先经 `M` 映射到 cherry 面；**仅 `cancelled/failed` 做矛盾校验**；`succeeded` 若未在 preBusy-busy 中记残余不红；`unknown/refused/error` 记残余不红；`kernel-only` outcomes 与 `kernelOnlySessionIds`（核 id 面）比对，**不得把 no-row 当 union 外 id 误红**；出现真矛盾（outcomes 有 union 外 id、或 cancelled/failed 状态冲突）⇒ `R-OUTCOMES-DIVERGE` 红；**不得作第二权威**，也不得在 K_target 缺失时把 outcomes 结果写成 PASS。

**映射 M 与对账（T4 的可机判定义；P1-b/P1-j）**：

令 `M` = 受理时冻结的核→cherry 映射（**列名归属 = WP3**；WP2 只定义契约字段，不定义列名），`C` = 受理时 cherry 已登记目标子树。**M 查询接口（P2，机判用）**：

```
M(k) -> { found: boolean, parsed: boolean, cherryId?: string,
          reason?: 'no-row' | 'unparsable' | 'out-of-subtree' | 'root-self' }
```

**反向查询定案（P2-9）**：`M^{-1}` 用 **DB 反查（agents.db 会话登记）或 `sessionRelay`**；WP3 不得另造映射源或自定义漂移；验收以运行期查询结果为准。

将 `K` 按 `M` 分区：

| 分区 | 判据 | 去向 |
|---|---|---|
| `K_in` | `M(k)` 解析到 `C ∪ {target}` | 进入 `M(K_target_in)` → `affected[]` |
| `K_kernel_only` | 无 cherry 映射行 | 进入 `kernelOnlySessionIds[]` |
| `K_unmapped` | 有核 id 但映射行不可解析 | 进入 `kernelOnlySessionIds[]` |
| `K_out_of_subtree` | 解析到 `C ∪ {target}` 之外 | **证据闭集原因**；不进 `affected`/`kernelOnly` |
| `K_root_self` | 仅 root：k = 根自身核 id（**优先于 K_in 判定**，即便 `M(k)=target`） | **证据闭集原因**；不进 `affected`/`kernelOnly` |

> **反演 `M^{-1}`**：对每个 cherry 侧 `c ∈ C \ affected[]`，检查是否存在 `k ∈ K` 使 `M(k)=c`。若存在但 k 未确认/未取消 ⇒ `not-running`；若不存在 ⇒ `already-completed`（受理时已 idle/完成）；root 自身 ⇒ `root-self`。反演结果只作证据闭集，不新增契约字段。

1. `affected[]` 必须等于 `([target] if target 自身有运行 run) ∪ M(K_target_in) ∪ cherryLegConfirmed ∪ treeLegConfirmed`（去重；target 有 run 时首位）；root 记录去掉 `target`（root 例外）；`cherryLegConfirmed` 只收 registry 腿/核树外子会话中确认已停的 cherry id；`treeLegConfirmed` 只在 K_target 缺失/`R-KERNEL-RECURSE-GAP` 时启用。
2. `kernelOnlySessionIds[]` 必须等于 `K_kernel_only ∪ K_unmapped ∪ treeLegKernelOnly`（逐 id 双向相等，含计数）；**只放核返回/tree-leg 发现但无 cherry 映射的 id**；tree-leg 部分记 `R-TREELEG-KERNEL-ONLY`。
3. **不写 `affected ∩ kernelOnly = ∅` 这种跨 id 空间的恒真断言**；改为断言：`affected` 全为 cherry id、`kernelOnlySessionIds` 全为核 id、`K_in/K_kernel_only/K_unmapped/K_out_of_subtree/K_root_self` 是 `K` 的**互斥完备划分**（逐 id/计数）。
4. **cherry 侧** `C \ affected[]` 的每个 id 必须落入闭集原因并逐 id/计数断言：`already-completed`（受理时已 idle/已完成）/ `not-running`（已登记但无运行 job）/ `root-self`（仅 root）。**禁止泛化「带归因」**。
5. `cascade[]` 必须恰好覆盖 **`affectedRuns[] \ {targetRun}`**（target 有 run 时；target 空闲时 = `affectedRuns[]` 全部；root 同样去根 run），且**只覆盖有 cherry id 的后代 run**；`kernelOnlySessionIds` 的 id **没有** cascade 条目；每条 `state='cancelled'` + `cause='cascade'`；缺一即红。
6. `affected[]` 的 `minItems`：非 root = 1 **仅当存在至少一个 cherry 可映射的受影响运行 run**；**全 kernel-only 时允许 `affected=[]` + `kernelOnlySessionIds` 非空**；root = 0。`affectedRuns[]` 同规则（item 7）。
7. **requiredness（P2，v12 activity-scoped）**：
   - `targetRunId`：**optional**（`string | null`，可缺省）；**target 有运行 run 时必须有且 ∈ `affectedRuns[]`；target 空闲时缺省/null 且不进入 `affectedRuns[]`**；全静默 no-op 不产 record。
   - `targetTurnId`：**record 内 required、可为 null**；`targetTurnSource` required（`origin_input|derived|unassigned`）；`unassigned ⇒ targetTurnId=null`；target 空闲 ⇒ `unassigned/null`。
   - `affectedRuns[]`：**record 内**非 root **required minItems 1，但当次 `runningRuns(subtree)` 全为 kernel-only（无可映射 cherry run）时允许 `affectedRuns=[]` + `kernelOnlySessionIds` 非空**；root **required minItems 0**；条目 `sessionId/runId/state/cause` required，`turnId` optional/nullable；**no-op 不产 record**。
   - `kernelOnlySessionIds[]`：两类记录 **均 required（minItems:0）**。
   - `cascade[]`：**optional**；但当 `affectedRuns[]` 含**有 cherry id 的后代 run** 时必须存在，且**按 `(sessionId,runId)` 覆盖 `affectedRuns[] \ {targetRun}`**（target 空闲 = 全部）；`cascade[].sessionId`/`runId` required、`kernelSessionId` optional。
   - 运行期断言：target 有 run ⇒ `target ∈ affected` 且 `targetRunId ∈ affectedRuns`；target 空闲 ⇒ `target ∉ affected` 且 `targetRunId` 缺省（root 同样 `target ∉ affected`）；`evidence` ≥2 条且 `source` 不同；`frameId`/`idempotencyKey` 非空。
8. **run 级断言（v12）**：`targetRunId` 可缺省；若存在则必在 `affectedRuns[]`；`affectedRuns[]` 至少含一个运行 run（非 root record）；`affected[]` = `affectedRuns[].sessionId` 去重投影；`cascade[].runId` 必填；同一 session 旧 run record 不因新 run 被覆盖；**`terminalFacts` = sessionId 键 + runId/runStartedAt 有效性门（不是字面 `(sessionId,runId)` 复合键）**；run 级 record store 以 `(sessionId,runId)` 为主键。
9. **affectedRuns 构成（activity-scoped）**：`affectedRuns[]` = `runningRuns(subtree)` 的实际取消集合 = target run（若在运行）+ `K_target_in` 对应运行 run + `cherryLegConfirmed` 对应 run + **`treeLegConfirmed` 对应 run（仅 K_target 缺失/`R-KERNEL-RECURSE-GAP` 时）**；root 同样去根 run；`affected[]` 仅为 session 投影，不得反向替代 run 集合。**cascade 去重 = `(sessionId,runId)`；affected 去重 = `sessionId`；不得混用**。
10. **blocked run（P2）**：`blocked`（等待权限/问答）属非终态，终止时应被取消；若 `K_target` 含之则进 `affectedRuns[]`/`affected[]`；终态 run 不进。
11. **activity-scoped no-op**：`already_terminal` 仅当 `runningRuns(subtree)=∅`（target + 全部后代均非终态为空）；target 自身空闲但后代运行 ⇒ **不是 no-op**，产 record（`targetRunId` 可缺省）。`subtreeActivity` 由 cherry 聚合（§2.0.3），renderer 只投影。
12. **RunAffect 值域（P1-2 v11）**：`RunAffectState = {cancelled, failed}`；`RunAffectCause = {human_terminated, arbitrated, hung, timeout, cascade}`。`affectedRuns[]` 条目 `state ∈ RunAffectState`、`cause ∈ RunAffectCause`；**target run 用其原始终态/cause**（human ⇒ `cancelled/human_terminated`；guard ⇒ `failed/arbitrated|hung|timeout`），**后代 run 固定 `cancelled/cascade`**；`cascade[]` 条目固定 `cancelled/cascade`；**共享 `TerminalCause` 不增 `cascade`**（`RunAffectCause` 是 run 投影值域，不是共享 cause 枚举）。

> **A-AFFECTED（v12 条件化）**：A1（`affected` 含目标）= **target 自身有运行 run 时的口径**；A2（无论 target 状态一律排除 target）**删除、不得实现**。activity-scoped 下 target 空闲但后代运行 ⇒ target 无 run、不进 `affectedRuns[]/affected[]`，但 record 仍产；f27/cherry 旧 `affectedFromOutcomes` 排除 target 与 `RootTerminalRecord` 排除根，分别按本表/root 例外对齐；实现侧不得自行改回旧口径，若现有证据需别的口径必须走变更/复审。

---

## 三、不变量（I1–I11）

| # | 不变量 | 依据 |
|---|---|---|
| **I1 终止范围（activity-scoped run 级）** | 任一产品终止入口 = **目标子树当前全部运行 run**（`runningRuns(subtree)`：目标自身若在运行 + 所有仍在运行的后代；含 `blocked`）；空闲/已完成 run 保持原终态；会话保留；**只有整棵子树全静默才 no-op**；不存在「仅该节点」的产品语义；内部 `scope` 若保留，仅作兼容/内部字段，产品 UI 恒为 subtree。 | 分析 §11.1/§11.3；run 设计 §2.1；2026-11-06 人类终裁 v12 |
| **I2 UI 单按钮** | 集群树只有**一个终止入口**；不存在 node/subtree 二选一控件；文案与后果预览表达「该节点及其下级」。 | 分析 §11.1/§11.4 Q6 |
| **I3 cascade 语义** | 被父级终止连带停下的后代 = `state=cancelled` + `cause=cascade`（独立可辨）；**该 `cause=cascade` 约束作用于 `TerminalRecord.cascade[]`（及 renderer terminalFacts 的 cascade 注记），不强制 frame 的 `terminalProjection.cause`**：frame 可沿用 `cancelled/human_terminated`（现有 f27 I5 投影），因为 frame 以 `terminal=cancelled` + `frameId` 收敛，cascade 的可辨性由 record/cascade[] 提供；**不得**因此把 `cascade` 塞进共享 `TerminalCause`。不得回退 `failed(human_aborted)` / `unknown` / `abandoned`。**F20 例外（P1-2）**：F20 **迁移前**允许 `failed(human_aborted)` 作为**已登记残余 `R-F20-1`**；**迁移后 = `cancelled/cascade`**；F20 始终**无 record**。 | 分析 §11.2；P1-2；P2-8 |
| **I4 affected 语义** | `affectedRuns[]` 是**活动范围（`runningRuns(subtree)`）内实际取消的 run 集合**（activity-scoped；Q3=B 的 run 投影）；`affected[]` 是其 session 投影（target 仅自身有运行 run 时进入）；kernel-only/unmapped 必须进入 `kernelOnlySessionIds[]`，不得漏报；不得再用「停止前后快照」单独充当权威（仅作校验/兜底）；cherry `/children` 树腿只作核递归断点兜底。 | 分析 §11.3；§2.0.2/§2.1；v12 |
| **I5 聚合 record** | 一次终止调用 = **一条**聚合 `TerminalRecord`；`frameId`/`idempotencyKey` 唯一，重试幂等；guard 一次仲裁也须归并为一条聚合 record（**G1**；Q4=A 下的设计选择；**G2 已否决**，仅 V3 人类显式改选才启用）。 | 分析 §11.4；§5.5 |
| **I6 核权威** | 「执行停没停」只问核（idle/`MessageAbortedError`/job `cancelled`）；cherry 只能确证、不得伪造；record 缺失 ⇒ UI `unknown`，不回退 failed。 | 分析 §4 权威结论 |
| **I7 URSL 分轴** | 终止不删除历史、不写 tombstone、不触发 undo/abandon；`delete`/`close`/`abandon`/`undo` 不进入本终止链；`kind=terminal`（URSL）与 `TerminalRecord` 明确不同义。 | 分析 §2.6/§11.5；模型 D 不在本轮 |
| **I8 可观测性** | 每个受影响**有 cherry id 的 run** 都必须收敛到可观测终态（record / terminal frame / `data-state`）；不得留 running 残影；审计三面（核真值 / record / renderer）可对账；**kernel-only 本轮为 session 级审计豁免（`R-KERNEL-RUN-1`）：至少 `kernelOnlySessionIds[]` 计数/清单可见，不得静默丢弃；run 级精确性若 V1 要求另增 `kernelOnlyRuns[]`**。 | 分析 §5 C1/C5/C6；f27 I2/I6；P1-4 |
| **I9 run 级终态（v10）** | `terminal` 只对**该 run** 不可逆；同一 session 新 run 通过**新 run incarnation 记录**回到 running（新 run 段），**不是撤销旧终态、不新增终态→running 转移边**；旧 record 保留（record store/terminalFacts history/归档）。 | run 设计 §2.1；P1-5 |
| **I10 回合存在性（v10，P0-1）** | 节点身份 = **session**（id 唯一）；同一 session 跨 turn 的「存在」= **`usageInstances` origin 实例 + `reuse:<origin>:<child>` 复用实例**（`visibleInTurns`/`turnArchive` 保留旧 turn）；**不引入 occurrence 节点、不重复 node id、不破坏 `subagent_tree` id 唯一性**。 | run 设计 §2.2；P0-1 |
| **I11 续接（v10）** | 同一 session 新 run / 父会话同一 `task_id` 续接均为一等路径；父会话可消费新 run 结果；旧 run 结束不导致会话死亡；续接产生**新 run incarnation**（terminal→running 为新记录，不是旧记录改写）。 | run 设计 §2.1/§2.3；P1-5 |

---

## 四、闭合判据（T1–T13，每条可机判/可复算）

> 每条须挂独立证据（checklist §一）。**判据 ↔ 工作包双向覆盖**见 checklist §二。

| # | 判据 | 机判/复算方式 | 承载 WP |
|---|---|---|---|
| **T1 语义冻结** | 上述裁决在 **spec / 契约 / 核 / cherry / UI·测试五面逐条一致**，**无 node 语义执行分支**；`coerce/reject` 兼容分支不计入 node 残留；v10 run/turn/usage 维度一致；**无 occurrence 节点**。 | 静态断言：检索产品 UI/请求路径无 **node 执行**分支（兼容 `coerce→subtree`/`reject` 不计）；occurrence 命中=0；五面对照表逐条 PASS；f27 F3/V10.3 同步登记可核；run/turn/usage 术语一致。 | WP1/WP2/WP3/WP4/WP8-C/WP8-R/WP9-F27/WP9-M12 |
| **T2 UI 单按钮** | 集群树终止面**只有一个终止入口**；无 node/subtree 选择控件。 | **作用域 = 单次确认弹层**：`[data-terminate-entry]`=1、`[data-terminate-scope]`=0；或全局断言「每个节点入口内无 scope 控件」；**不得用全屏全局 entry 计数**（多节点同屏会多命中）。文案含「及其下级」。 | WP4 |
| **T3 核 affected ids** | **产品链只取目标 abort 的 K_target**；**K_target 与核实际取消一致；未运行/已完成不在 K_target 属正确排除；不要求覆盖整棵树**；**3 层递归样本（v12）**：A→B（B job 已 completed）→C（C 仍 running），abort A 必须取消 C，`K_target` 含 C；`cancelBackgroundJobs` 沿 session parent 树递归，不得因 B job 已完成丢失 C；cherry `/children` 树腿仅兜底（命中记 `R-KERNEL-RECURSE-GAP`）；**task-class 与 governance-child target 两腿均须 K 非空**：U0 adapter 返回对象（非 None）→ bridge 透传 JSON（`{"data":...}` unwrap）→ cherry `interruptKernelSession`/`ById` 返回对象 → `terminateClusterNode` 用 K_target；`governance-child` 经 `_handle_child_interrupt` 合并 K → `tryGovernanceChildInterruptOnce` → `interruptGovernanceChildConfirmed` 返回 `{...settle, abortK}`；`terminate` 仅可选探针。 | 真实核探针：task-class 与 governance-child 目标 abort 响应非空、bridge JSON 含 `affectedSessionIds`、cherry 返回对象（非 void）、`terminateClusterNode` 用 K_target、`abortK` 非空；未运行/已完成不在 K 为 PASS 条件；terminate 探针不纳入产品 PASS；红先证。 | WP1/WP3/WP6 |
| **T4 affected 语义（activity-scoped run 级）** | **no-op 分支（v12）**：**仅 `runningRuns(subtree)=∅`** ⇒ `already_terminal`、`record=null`、无 K/frame；**record 分支**：`affectedRuns[]` = 目标子树实际取消的**运行 run**（target 有 run 则含 + 后代运行 run，含 `blocked`）；**全 kernel-only 时允许 `affectedRuns=[]` + `kernelOnlySessionIds` 非空**；**顶层 actor/state/cause = 终止事务归因，target run 归因在 affectedRuns（若存在）**；`targetRunId` 可缺省；`affected[]` = session 投影（target 仅自身有 run 时进入）；`affected[] = ([target] if target run) ∪ M(K_target_in) ∪ cherryLegConfirmed ∪ treeLegConfirmed`；`kernelOnlySessionIds[]` 只放无 cherry 映射（**kernel-only run session 级审计豁免 `R-KERNEL-RUN-1`**）；K_target 分区互斥完备；**runId 经受理快照映射；`R-RUN-UNMAPPED=0` 才 PASS**；**3 层样本：中间 job completed + 孙 running ⇒ K_target 必含孙；缺失却由 `/children` 树腿补停 ⇒ `R-KERNEL-RECURSE-GAP` 红（核修复路径）；tree-leg kernel-only 进 `kernelOnlySessionIds` + `R-TREELEG-KERNEL-ONLY`**；**outcomes 的 `kernelSessionId` 先经 M 映射到 cherry 面；仅 cancelled/failed 做矛盾校验，succeeded 未 preBusy-busy/unknown/refused/error 记残余不红；kernel-only outcomes 与 `kernelOnlySessionIds` 比对，no-row 不误红**；cherryLegConfirmed/treeLegConfirmed 排除 succeeded（除非 preBusy 打断）；差集闭集原因；root 例外（§2.1 root 公式）；**全局停止有 record 才纳入；F20 无 record `R-F20-1`**；**`preBusyKernelIds` 仍 running ⇒ RED(MISSING_CANCEL)**。 | 契约测试 + 集成（fake 核）+ live：task-class/governance-child/3 层递归三腿按 §2.1 对账；断言 `affectedRuns`（按 `(sessionId,runId)`）/`affected`（按 sessionId）投影、targetRunId 可选、runId 快照映射、K_target/union 子集/outcomes 映射后矛盾、具体 id/计数；preBusy 仍 running 即红；F20 无 record 不作对账；**不得用 outcomes 兜底 governance-child**；**no-op 分支仅全静默并断言 `record=null`/无 K/frame/`already_terminal`**。 | WP1/WP2/WP3/WP6/WP8-R |
| **T5 cascade 语义（run 级）** | **归因面**：顶层 `actor/state/cause` = 终止事务归因；target run 归因在 `affectedRuns[]`（若 target run 存在）；**状态机面**：后代 run 终态 = `cancelled`（run 级，不改 session 生命）；**记录面**：`cause=cascade` + `cascade[]` 覆盖 **`affectedRuns[]` 中有 cherry id 的后代 run**；**frame 面**：`terminalProjection.cause` 可沿用 `human_terminated`（I3 允许），cascade 可辨性由 record/cascade[] 承担，**不要求 frame cause=cascade**；**root 拆两变体**：guard root = `failed/arbitrated`、human root = `cancelled/human_terminated`；两者 `affected` 均不含根；**F20 迁移前允许 `failed(human_aborted)` 残余 `R-F20-1`；迁移后 = cascade**；**全局停止有 record 才判**；kernel-only 无 cascade。 | 契约 schema 测试（合法/非法组合）+ live 样本逐 run 断言（状态机与 record 分开断言）；静态断言禁止新写 `human_aborted` cascade（F20 迁移前例外）；root 两变体断言；F20 无 record 残余登记；runId 必填。 | WP2/WP3/WP5/WP7/WP8 |
| **T6 一条聚合 record（run 级）** | 一次调用一条 record；`frameId`/`idempotencyKey` 唯一；重试幂等；guard 一次仲裁 = 一条聚合 record（**G1**；G2 已否决，仅 V3 人类显式改选才启用）；record 为 run 级且旧 run record 不被覆盖。 | 单测/主进程测试：同 key 重放同一 record；live 计数「一次操作 = 1 record」；新 run 后旧 record 仍可查；guard 样本 record 计数。 | WP3/WP5/WP8 |
| **T7 核权威** | record 只确证核已 idle/取消；record 缺失 ⇒ `unknown`；不伪造 `succeeded`/`failed`；`K` 中未确认 id ⇒ T3/T7 失败（不落 `unconfirmed` 字段）。 | 对抗用例：核不可达 / 已自然完成 / job 不在注册表；断言不伪造；live 三源对账。 | WP1/WP3/WP7 |
| **T8 URSL 分轴** | 终止链不调用 delete/remove/tombstone/undo/abandon；不删除任何历史；`kind=terminal` 不被当作执行终止。 | 静态断言（调用图/关键词）+ 契约测试；代码审查确认无 `Session.remove`/`deleteSession`/`tombstone` 进入终止路径。 | WP1/WP2 |
| **T9 可观测性** | 每个 `affected` 在 renderer 收敛到终态（无 running 残留）；**root 自身由记录顶层/根帧收敛**；`kernelOnlySessionIds` 至少审计可见（计数/回执）；record/frame/`data-state` **同帧定义 = `frameId` 相等且时间窗 ≤ 200ms**；**全局停止有 record 才判；F20 无 record 登记 `R-F20-1`**；旧 turn 由 usage 实例/归档保留（**不按 `(session,turn)` 节点 key**）。 | MDLT：终止后逐会话/run 读 DOM `data-state` + registry + record；断言 `frameId` 相等 + 时间差；残影计数 = 0；kernel-only 审计行计数断言；root 帧断言；旧 turn 实例存在性断言；F20 残余登记。 | WP3/WP4/WP6/WP7/WP9-F27/WP9-M12 |
| **T10 续接/重激活（v12）** | **前置**：target 子树有任一运行 run 即可终止（activity-scoped；**仅全静默走 no-op**，target 自身 idle 不阻止终止）；终止后 child → 父会话新信息 → 同一 `task_id` → **同一 session 新 run**（runId 变、`(sessionId,runId)` 新记录）→ 节点从 terminated 回到 running → 新 terminal record；旧 terminal record 仍在、不覆盖；**等待后代期间父节点 `data-node-activity=waiting_children`（run state 仍 succeeded），静默后才 completed**。 | **选择器**：`[data-cluster-node="<sessionId>"]`、`[data-state]`、`[data-run-id]`（**新增锚点，WP8-R 落地**）。**API**：main `terminalRecordStore.get({sessionId, runId})` / `list(sessionId)`；renderer `terminalFactOf(id)`、`terminalFactHistoryOf(id)`、`latestTerminalFactOf(id)`。**命令**：`python test_reports/f39/live/t10_reincarnate.py --session <id> --run1 <runId1> --run2 <runId2> --cdp <9333+N>`；断言 `run1 != run2`、旧 record 可查、state 从 terminal→running（新 run 段）、**父会话消费新 run 结果（parent 侧结果/工具链断言）**；红先证（旧 record 被覆盖即 FAIL）。 | WP8-R/WP3/WP7 |
| **T12 run 契约/状态（v14，WP8-C 专属）** | runId 不变式冻结；turnId 来源标签；`subagent_state` run incarnation 投影；**`deriveNodeActivity` 独立于 run 状态机**；**`deriveProjections(state)` 签名/输出不变**；**`coerceLegacyState` 返回类型不变（`waiting_children` → `unknown`，不抛错）**；新增独立 `coerceNodeActivity`；`subagent_tree` 保持 1.0.0；**不新增 terminal→running 转移边**；消费者审计（state registry/module12/f34/M13）逐项 PASS。 | 契约测试 + 静态断言（runId 唯一/无 waiting 转移/isRunning 不含 waiting/coerceLegacyState 不变/无 occurrence）+ 消费者审计表；红先证（同一 run 两值 / 新 run 覆盖旧 record / waiting 进 isRunning / coerceLegacy 改签名 即 FAIL）。 | WP8-C |
| **T13 父节点投影 waiting_children（v14）** | **父 run 已 `succeeded`（run 状态不改写）**、子树仍有运行 run ⇒ **节点 `data-node-activity=waiting_children`（nodeActivity 投影）**；`data-state` 仍为 run state（9 态）；后代全部结束 ⇒ `completed`/原终态；**不得在子孙运行中显示 completed**；unknown/fail-closed 不得判 completed。 | **选择器** `[data-cluster-node="<parentId>"]` + **`[data-node-activity="waiting_children"]`**（不得断言 `data-state=waiting_children`）；**API** `subtreeActivity(sessionId) -> {sessionId, active, runningRuns:RunRef[], runningSessionIds:string[], activityUnknown, source, observedAt, spawnGraceUntil?}`；**命令** `python test_reports/f39/live/t13_waiting_children.py --parent <id> --child <id> --cdp <9333+N>`；断言父 `data-node-activity` waiting → 子结束后 completed；红先证（子孙运行中父 completed / 误改 data-state 即 FAIL）。 | WP3/WP7/WP9-F27/WP9-M12 |
| **T11 回合存在性（v11，P0-1/P2-2）** | turn1 生成、turn2 召回的同一 child：**同一 session 在 turn1/turn2 的 usage/回合视图都存在**（origin 实例 + `reuse:<origin>:<child>` 复用实例）；**不重复节点 id**；turn1 保留旧 run 终态；turn2 显示新 run；**旧 turn 归档保留**；`subagent_tree` id 唯一性不被破坏。 | **选择器（现役实际锚点）**：`[data-cluster-node="<childSessionId>"]`（真实树节点唯一）、`[data-r9-instance-id="reuse:<origin>:<child>"]`、`[data-r9-usage-instance]`（`ClusterTreeCanvas.tsx:256/259`）。**API**：`planUsageInstances({turns, usages, children})` → `instances[].visibleInTurns`；`annotateUsageNodes`；`projectUsageInstanceIds`；`buildTurnArchive({history})`。**命令**：`python test_reports/f39/live/t11_turn_existence.py --child <sessionId> --turn1 <origin1> --turn2 <origin2> --cdp <9333+N>`；断言 **origin 实例与 reuse 实例两个 `visibleInTurns` 的并集覆盖 turn1+turn2**（**不是**要求单个实例同时含两回合）、`turnArchive` 0 交集、旧 turn 快照保留；红先证（只显示最新一处 / 节点 id 重复即 FAIL）。 | WP9-F27/WP9-M12/WP7 |

### 4.1 验收场景（S1–S10，run 设计 §五 + v12 扩展）

| # | 场景 | 期望 | 判据 |
|---|---|---|---|
| S1 | 终止 child → 父新信息 → 同 task_id | 同 session 新 run；节点 running；旧 record 保留；父得新结果 | T10 |
| S2 | turn1 生成、turn2 召回 | 两回合树都显示该 child；turn1 旧 run 终态；turn2 新 run | T11 |
| S3 | 输入栏停止主会话 | 当前 run + 运行中下级 run 停止；会话保留；继续 = 新 run | T4/T10 |
| S4 | 子会话视图内停止 | 当前 child run + 运行中下级停止；会话保留；**映射 = 输入栏/子会话视图 stop 路径（`EurekaAgentService.ts:1299-1324` isAborted 分支）**；`sessionRelay.parentOf(session.id)` 非空 ⇒ 产 `TerminalRecord(scope=subtree)`（非 root）；K_target 与 root/全局停止同一采集口径；继续 = 新 run | T4/T10 |
| S5 | 全局停止 | 所有运行中 run 停止；会话保留；继续 = 新 run | T4/T10 |
| S6 | 空闲/已完成下级 | 不重写终态；**整棵子树全静默才 `already_terminal` no-op**；target 自身空闲但后代运行 ⇒ 仍可终止（S10）；新 run 来时正常重激活；父节点等待后代时 = `waiting_children`（S9） | T10/T13 |
| S7 | 旧 terminal record | 新 run 后仍可查、不被覆盖（`terminalRecordStore.get/list` + terminalFacts history + 归档）；归档按 turn 保留 | T6/T10/T11 |
| S8 | close/delete/undo | 不走本终止链；另轴 | T8 |
| **S9** | **父等待后代（waiting_children 投影）** | 父 run 已 `succeeded`（run 状态保持）、后代仍 running ⇒ 父节点 `data-node-activity=waiting_children`（nodeActivity 投影；`data-state` 仍 succeeded；不得 completed）；后代全部结束 ⇒ `completed`/原终态；不阻塞 background | T13 |
| **S10** | **活动范围终止（target idle + 后代 running）** | 终止入口按子树活动启用；终止目标子树全部运行 run（后代）；`targetRunId` 可缺省；`affectedRuns[]` 权威；只有全静默才 no-op | T4/T13 |

---

## 五、契约与接口（本轮只定义，不落盘）

### 5.1 核 HTTP 契约变更（**需 V2 核授权 + 留痕；当前未实现**）

> **定性**：这是 **opencode 基线变更**，不是 f39 自建模块代码。`AGENTS.md §4.2` 基线零改动；仅人类显式 V2 授权 + rules-6 变更档 + f39 ledger 后方可实现。**分析 §11.3 的 Q3=B 仅确认方向，不等于文件级授权。**

| 端点 | 现状 | 目标（规划） | 兼容性 |
|---|---|---|---|
| `POST /session/:id/terminate` | `{sessionId, mode:'subtree', accepted, requestedAt, cancelReason}`（groups/session.ts:290-302；handlers/session.ts:312-337） | **可选核探针**：可新增 `affectedSessionIds`，但不纳入产品链；产品只走 abort/interrupt | 仅探针；不作为 T3 产品 PASS |
| `POST /session/:id/abort` | `success = Schema.Boolean`（groups/session.ts:276-289） | **产品链唯一腿**：目标 abort 返回 `{success, affectedSessionIds, confirmedAt?}`（K_target） | 由 V2-1 裁形状；**abort 不得只回 Boolean** |
| U0 adapter `u0_kernel_adapter.py:988-1008` | `interrupt_session(...) -> None`，丢弃响应体 | **返回 `{affectedSessionIds, confirmedAt?}`**（不得 `-> None`） | WP6；U0 不得吞响应体 |
| U0 bridge `u0_http_bridge.py:3707-3726` | `await interrupt_session(...)` 后 `return None`（200 空 body） | **透传 JSON**（含 `affectedSessionIds`）；`{"data":...}` 交 cherry unwrap | WP6；空 body = 传输链断 |
| cherry `interruptKernelSession:1567` / `interruptKernelSessionById:4732` / `tryKernelSessionInterruptOnce` | `interruptKernelSession` = `Promise<void>`；`ById` = `Promise<boolean>` | 保留响应体并返回 `{accepted, affectedSessionIds,...}`；旧 boolean 调用点用 `result.accepted` 适配 | WP3 f39-only |
| cherry `stopGovernanceChild` | 返回 `ChildLifecycleStatus`（`.state/.reason` 等；不承载 K） | **向后兼容返回 `ChildLifecycleStatus & { abortK?: KTarget }`**（保留 `.state/.reason` 等旧字段；唯一新增 `abortK`；`abortK` = 目标 abort 响应）；`ChildSessionCoordinator` 不扩 | WP3/JOINT-F34 |
| governance-child `POST /api/governance/child/:sid/interrupt:4456-4482` | handler 只 settle | `_handle_child_interrupt:3949-3969` 调 `interrupt_session` 后**合并 K 到返回体**（保留 settlement）；`settle_submission_human_aborted:2033-2053` 由 handler 追加 K | WP6 |
| cherry `tryGovernanceChildInterruptOnce` / `interruptGovernanceChildConfirmed:5325-5331` | 仅 settle | 解析 K；`interruptGovernanceChildConfirmed` 返回 `{...settle, abortK}`；`stopGovernanceChild` 捕获 | WP3 |
| SDK | `packages/client` 生成物 | 契约变更后 **`bun run generate`**（不得手改 generated；opencode/AGENTS.md） | 生成物同步 |

> **待 V2 裁点（V2-1）**：`abort` 的 affected 承载形状（响应变体 vs 新端点）；以及 `mode` 是否保留（产品恒 subtree，内部兼容字段）。**产品 abort 必须携带实际取消集合**；`terminate` 仅可选探针；核 lane 宽度 = 1（WP1 独占）。
>
> **单一地址**：核响应字段统一名 `affectedSessionIds`，即 §2.1 的 `K_target`；cherry 不再另命名 `actualCancelled`。V2-1 只裁承载形状，不裁字段语义。**多 abort 不汇总**：逐子 abort 的 K 不进 K_target；缺失/冲突记 `R-TARGET-K-ONLY`。
>
> **`eng_terminate.md` superseded 注记（P2）**：f34 `ledger/v3/eng_terminate.md` 的 node/E-1 候选（「仅终止本级」）已被 **Q1=C 取代（superseded）**，仅作历史；本轮以本 spec 的 subtree 语义为准，不得据旧候选实现 node。

### 5.1.1 核递归取消修复（v13；V2 授权）

> 目标：修 `opencode/packages/opencode/src/session/session.ts:946-992 cancelBackgroundJobs` 的 metadata 递归断点（调查 P8）：中间子会话 job 已 `completed` 时，父 abort 仍须沿 **session parent 树**找到孙 running job。

- **依赖注入（v13）**：`cancelBackgroundJobs` 增加 `deps = { listChildSessionIds(sessionID) }`（由 `Session`/`SessionStore`/DB `parentID` 查询注入；测试可 fake）；**不得**在函数内直接读全局 DB 或依赖 job metadata 作为唯一树源。
- **递归集合 = session parent 闭包**：从目标 session 出发，用 `listChildSessionIds` 构建 `sessionClosure`（不只 `pending` job id）；对每个 running job，若 `job.metadata.sessionId` 或 `job.metadata.parentSessionId` ∈ `sessionClosure`，取消并把其 session 加入闭包；迭代至无新增。
- **中间 completed job 不阻断**：即使 B 的 job 已 completed，只要 C 的 `parentSessionId = B` 且 B ∈ 目标闭包，C 仍被取消。
- **取消集合收集 / 返回值（v13）**：收集 `cancelledJobIds`、`cancelledSessionIds`（含 target 与新发现 session）、`unresolvedSessionIds`（查不到/取消失败）；返回 `CancelBackgroundJobsResult`（caller 可忽略；`Session.remove` 不依赖返回值）；**不得只描述“改查询闭包与匹配谓词”**。
- **不要求**改 `BackgroundJob` 存储结构；`BackgroundJob` 只提供 `list/cancel`。
- **cherry `/children` 树腿兜底**：`EurekaAgentService` 已有 `kernelTreeDescendants`（`EurekaAgentService.ts:6104-6135`）；当 K_target 缺失但 `/children` 发现 running 后代 ⇒ 逐子停止并记 `R-KERNEL-RECURSE-GAP`（不替代核修复）。
- **V2**：opencode 基线变更，需人类 V2 + rules-6 + ledger；3 层样本进 T3/T4/V-K。

### 5.2 cherry 主进程 → renderer 的记录/帧（**实现承载，规划**）

| 载体 | 现状 | 目标 |
|---|---|---|
| `ClusterTerminateResult.record` | `TerminalRecord \| RootTerminalRecord \| null`（契约 1.2.0） | **一条聚合 run 级 record**：`targetRunId`（**可选**）/`targetTurnId`；`affectedRuns[]`（activity-scoped 权威）；`affected[]` = session 投影；`kernelOnlySessionIds[]`；可选 `cascade[]`（每 run `cancelled+cascade`） |
| terminal frame / M9/M10 投影 | 逐 target 发终态；node 不先后代 | **同一 `frameId` 覆盖 target + 全部 affected**；每个 affected 都有终态投影；`kernelOnlySessionIds` 至少聚合审计呈现（计数/回执），不得静默；**同帧 = `frameId` 相等且时间窗 ≤ 200ms** |
| 人类全局停止（root） | 输入栏取消走 human_aborted，产物无根记录（root schema 旧语义 FORBIDDEN） | **统一根记录 human 变体**：`scope=root`、`actor=human`、`state=cancelled`、顶层 `cause=human_terminated`、`affected` 不含根、`cascade`/`kernelOnlySessionIds` 承载后代；**需改 root schema 旧 const（P0-A/P0-B）** |
| 人类全局停止（非 root） | 事实 subtree，后代 `failed(human_aborted)`、无 record（`:1299-1324`） | 常规 `TerminalRecord`（`scope=subtree`、`actor=human`、`state=cancelled`、`cause=human_terminated`）+ `affected`/`cascade` |
| F20 空闲级联 | 无 record、后代 `failed(human_aborted)`（`:6137-6200,6418-6433`） | **P1-2 定案**：F20 **纳入 cascade 语义**（后代投影 = `cancelled/cascade`），但**仍无 record**；**无 record ⇒ 登记残余 `R-F20-1`，不作为 affected 对账对象**；**迁移前允许 `failed(human_aborted)` 作为已登记残余；迁移后 = cascade**；不得写「一律已统一」 |
| `terminalFacts`（E1 改写，P1-2） | **R8 E4 已 run-aware**：sessionId 键 + `runStartedAt` 有效性门；`runId` 字段存在并由事件透传，但当前 record/事件尚未稳定携带；`isTerminalFactActiveForRun` / `noteRunStartEvidence` / `supersededAt` / history max 8 已存在 | **保持 sessionId 键 + runId/runStartedAt 有效性门**（不改成字面 `(sessionId,runId)` 复合键）；record 到达时写入 `runId`；当前回合只消费当前 run 的有效 fact；旧 run fact 保留于**内存 `factHistory`（max 8）**，**localStorage 只持久化每个 session 的当前 fact**（不持久化全部 history）；**runId 门落法**：`isTerminalFactActiveForRun(fact, runStartedAtMs)` 现只吃 `runStartedAt`，本轮保持该签名；**record/event 写入 `runId` 后，消费侧优先 `fact.runId === currentRunId` 判定，runId 不可得时回退 `runStartedAt` 门**；**legacy 无 runId 数据按 `runStartedAt` 安全门处理，迁移不删除**；7 处消费点见 §5.2.3 |
| **`subtreeActivity` / `nodeActivity`（v13）** | 无统一子树活动；协调器在子回合结束即 succeeded；父节点可 completed + 后代 running | **cherry 聚合**：`subtreeActivity(sessionId)` 以核 `/session/status` + `/session/:id/children` BFS；**API 形状**：`{sessionId, active, runningRuns: RunRef[], runningSessionIds: string[], activityUnknown, source, observedAt, spawnGraceUntil?}`，`RunRef={sessionId, runId?|null, state}`，`source ∈ {'kernel_status_children','cherry_projection','mixed','unknown'}`；**spawn→runner-busy 出生宽限**（默认 180s，宽限内不判 inactive，`activityUnknown`/active）；父 run 结束但 active ⇒ **`nodeActivity='waiting_children'`**；全静默 ⇒ `completed`/原终态；unknown/fail-closed 不判 completed；**renderer 只投影**（`rootPhase.ts`/`ClusterTreeTrigger`/module12 消费）；IPC/preload 通道见 §5.6 |
| `useClusterTreeActions` | 只对 `record.scope==='subtree'` 收敛 affected（`:306-309`） | 统一收敛 `affectedRuns[]/affected[]`（不再有 node 分支；target 仅在自身有 run 时在 affected，UI 去重）；节点 id 仍 = session（**不按 `(session,turn)` 做节点 key**）；`waiting_children` 状态渲染 |
| `ReceiptDrawer` | affected 含 target 后的计数语义 | 显示「target + N 后代」或按 distinct id 计数；**target 只计一次**；**root 记录 affected 不含根** |
| **run 级 record store + 查询 API（P1-3，新增）** | 现状 `clusterTerminateResults`（idempotencyKey → Promise，进程内、**上限 256**；不承载 run 历史） | **新增 append-only run 级 store**：主键 `(sessionId, runId)`，索引 `frameId`/`idempotencyKey`；查询 `get({sessionId,runId})` / `list(sessionId)` / `getByFrameId(frameId)`；**旧 run record 不被新 run 覆盖**（同 `(sessionId,runId)` 重复写入返回既有 record）；**retention = 本轮沿用 256 幂等表规模 `TERMINAL_RECORD_HISTORY_LIMIT=256`（仅淘汰最旧）+ renderer `terminalFacts` history max 8 + 归档视图；跨重启持久化/长期 retention 另轴 `R-RETENTION-1`** |

### 5.2.1 全局停止 root human record 的承载/发射设计（P1-4；**W2 实施，当前仅设计**）

> 路径 = `EurekaAgentService.ts:1299-1324` 的 `catch (isAborted)` 分支（当前：`interruptKernelSession` → `void stopSessionCascade` → `finishOnce({type:'cancelled'})`）。

| 步骤 | 设计 |
|---|---|
| **0. 前置 no-op（v12 activity-scoped）** | **仅当 `runningRuns(subtree)=∅`**（target + 全部后代均无运行 run）⇒ 不进入本路径：`already_terminal` no-op，**不产 root/subtree record、不 abort、不发 frame**；登记 `R-ALL-SILENT-NOOP`。全局停止入口 UI 按**子树活动**启用（有任一运行 run 即可），不是只看 target 自身。 |
| 1. 构造时机 | 进入 `isAborted` 分支即 `const requestedAt = <now>` 并构造 record（**先于** `stopSessionCascade` 完成），避免取消被记录等待阻塞 |
| 2. id 分配 | `frameId = trm_<uuid>`；**`idempotencyKey = global-stop:${session.id}:${requestedAt}`**（使用局部 `requestedAt`）；同一 key 重放同一条 record |
| 3. 字段 | **root**：`scope=root`、`targetSessionId=session.id`、`targetRunId`（**可选**，root 有运行 run 时）/`targetTurnId`、`parentSessionId=null`、`actor=human`、`state=cancelled`、`cause=human_terminated`，初始 `affectedRuns=[]`/`affected=[]`；**非 root**：`TerminalRecord(scope=subtree)`（由 `sessionRelay.parentOf(session.id)` 分支），初始 `affectedRuns=[targetRun]`（仅 target 有运行 run；否则空）/`affected=[target]`（仅 target 有 run）；`kernelOnlySessionIds=[]`、`cascade=[]`；**evidence 确认后回填，不伪造** |
| 4. affected 由 K_target 计算（activity-scoped） | **`:1306 await interruptKernelSession` 捕获 K_target**；**先取 `subtreeActivity(session.id)` 的 `runningRuns`**；非 root：`affectedRuns` = target run（若有）+ K/cherry-leg/tree-leg run，`affected` = `([target] if target run) ∪ M(K_target_in) ∪ cherryLegConfirmed ∪ treeLegConfirmed`；**root：`affectedRuns` = K/cherry-leg/tree-leg 后代 run（不含根 run），`affected = unique(affectedRuns.sessionId) \ {target}`（§2.1 root 公式）**；`/children` 树腿仅兜底并记 `R-KERNEL-RECURSE-GAP`；不得用 `outcomes` 作第二权威 |
| 5. 取消不延迟 / 记录后发（P2-new2） | `finishOnce({type:'cancelled'})` 可立即发取消 UI；**record/terminal frame 必须等 K_target/cherry-leg 回填确认后再发射**；`stopSessionCascade` fire-and-forget 挂 `.then` 回填（`affected`/`kernelOnlySessionIds`/`cascade`/`confirmedAt`）；**不得先发空 affected record** |
| 6. 同帧 + terminalContext | 回填后以同一 `frameId` 发 root/subtree terminal frame；**把 `record.frameId` 组进 terminalContext 传入 `stopSessionCascade`**（后代终态帧同帧）；取消 UI 不等待，但 record/帧必须等回填 |
| 7. 超窗 | cascade 超过 `W_confirm` 未报告：record 仍 `cancelled`，未确认后代不得进 `affected`；登记 `R-GLOBAL-STOP-LATE` / `R-UNCONFIRMED` 残余 |
| 8. 非 root 分支（P2-8） | `sessionRelay.parentOf(session.id)` 存在 ⇒ 产 `TerminalRecord(scope=subtree)`；仅根会话走 `RootTerminalRecord(scope=root)` |
| 9. preBusy（P2-4） | **abort 前采集 busy 快照**；abort 后按 `busy ∩ (K_target_in ∪ 目标子树核 id)` 过滤（全核 id）；不能采集则显式 `N/A`，不得推断 |
| 10. 边界 | 不把 `failed(human_aborted)` 写进 record；后代连带终止只进 `cascade[]`；`scope=node` 请求不得进入本路径 |

> **实施状态**：以上为 W2 设计；当前未改 `EurekaAgentService.ts`，不宣称已实现。

### 5.2.2 WP3 运行期 scope 闸门（P1-5）

- **迁移窗口默认（P2-6）**：`scope=node` ⇒ **`coerce→subtree` + `scope_coerced=true` 审计**；与 WP4 同批上线，确保 W2→W3 不重现 T3-5。
- **稳定态**：WP4 单按钮稳定后可改为 **`reject(FORBIDDEN)`**；产品 UI 不得发送 node。
- **兼容备选**：仅当 V2/WP2 明确 legacy 兼容时保留 coerce；不得静默按 node 执行。
- **affected 计算与 scope 解耦（P2-6；v12 activity-scoped）**：无论请求 scope 字段为何，`affected` 始终 = `([target] if target 有运行 run) ∪ M(K_target_in) ∪ cherryLegConfirmed ∪ treeLegConfirmed`（§2.1）；**顺序 = target（若有）首位 → `M(K_target_in)` → `cherryLegConfirmed` → `treeLegConfirmed`**；**不得**再出现 `scope==='subtree' ? affected : []` 分支；**也不得**在 target 空闲但后代运行时返回空 affected/RUN。
- **迁移窗口**：W2→W3 期间若 node 请求未 reject/coerce 且 affected 仍按 scope 截断，即重现 T3-5；该情况 = 违规。

### 5.2.3 terminalFacts 7 处消费点（P1-2；逐点审计）

> 事实源 = `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx`（v10 复核行号；实现漂移须复核）。**统一要求**：消费 `useClusterTerminalFacts` 返回的**有效事实表**（已过 `terminalFactOf` 有效性门）或显式调用 `terminalFactOf(id)`；**不得直接读原始 `facts` map**；新 run 后旧 fact 不得压制。

| # | 消费点 | 现用途 | run-aware 适配 |
|---|---|---|---|
| 1 | `ClusterTreeTrigger.tsx:675` | 读 `terminalFacts[id]` 生成 terminal 摘要文本 | 有效事实表；`fact.runId` 与当前 run 一致才展示摘要 |
| 2 | `:748` | 活动/呼吸判定排除已终止 child | 用有效事实表；新 run 已激活则不计终止 |
| 3 | `:896` | 回合视图排除已终止 child | 用有效事实表；旧 turn 由归档保留，不用旧 fact 屏蔽新 run |
| 4 | `:1058` | 详情弹层排除已终止 child | 用有效事实表；`terminalFactOf(id)` |
| 5 | `:1140` | `terminalFacts[id]?.state ?? ...` 状态列 | 有效事实表；state 仅对当前 run |
| 6 | `:1167` | 读 `fact` 渲染历史/原因 | 可读 `latestTerminalFactOf(id)` 作历史，但**不得回写当前 state** |
| 7 | `:1264` | 选中会话详情 `terminalFacts[selectedSessionId]` | 有效事实表；选中会话当前 run 判定 |

### 5.3 契约字段与版本（**s0601；不放行不得改 public/**）

> **版本推进为条件式（P2）**：主推 **MAJOR**（root 旧 const `actor=guard/state=failed` 与 human 路径 FORBIDDEN 被推翻）；仅当 V1 消费者审计证明「所有消费者可在同一窗口适配且 JSON Schema widening 视为兼容」时，才可降为 MINOR。**由 V1 裁，不由实现侧自选。**

| 契约 | 版本推进（条件式） | 变更内容 | 影响面 |
|---|---|---|---|
| `subagent_cluster_actions.schema.json` | **主推 1.2.0 → 2.0.0（MAJOR）**；备选 1.3.0（MINOR，需 V1 明确） | ① **共享 `TerminalCause` 不增 `cascade`/`hung`**；`cascade[]` 条目用独立 const `cause='cascade'`；root cause 用独立 `RootTerminalCause = {arbitrated,hung,timeout}`；可选 schema `allOf not` 禁止顶层 `cause=cascade`；② `TerminalRecord` 增 `targetRunId`/`targetTurnId`/`targetTurnSource`、`affectedRuns[]`（条目 `state/cause` 用 `RunAffectState`/`RunAffectCause`）、可选 `cascade[]`（条目含 `sessionId+runId`，固定 `cancelled/cascade`）；③ 新增 `kernelOnlySessionIds[]`（核 id 面）；④ `affected` 保留为 session 投影，`affectedRuns[]` 为 run 级权威；⑤ `ClusterTerminateScope` 的 `node` 标记「产品退役/兼容保留」；⑥ `ClusterTerminateRequest.scope` 产品路径恒 `subtree`；⑦ root oneOf 支持 human 变体（run 级） | cherry main/preload/renderer、f27 UI、f34 guard、U0 桥、契约测试 |
| `subagent_state.schema.json` | **1.1.0 → 1.2.0（MINOR，additive）**；若 V1 要求零 schema 变更，则保持 1.1.0 + 外部投影（备选） | **ERRATA（P1-5 + v14）**：终态不可逆仅对**该 run**；**新增 run incarnation 记录**（`{sessionId, runId, state, startedAt, endedAt, terminal?}`）；**`waiting_children` 不进状态机**（`states` 仍 9、`baseStates` 5；**不新增任何 waiting 转移**）；**`nodeActivity` 不在 `derivedProjections`**，由 renderer `deriveNodeActivity` 计算；W0 如确需 schema，**只允许可选 `nodeActivity` 派生投影字段**（不参与状态转移）；**`isRunning` 仍只含 `spawning/running/settling`**（blocked 独立）；**不新增 terminal→running 转移边、不改写旧终态**；`deriveProjections(state)` 签名/输出不变；`unknown` 可逆规则不变 | f27 `subagentState.ts`/`deriveProjections`、module12 `state.ts`/`clusterTree.ts`、M13、f34 guard、测试；**逐点消费者审计见 §5.3.1** |
| `subagent_tree.schema.json` | **保持 1.0.0（P0-1）** | **不升版**：节点身份 = **session**（id 唯一）；跨回合存在性由 `usageInstances` reuse instance + `turnArchive` 承载，**不引入 `(session,turn)` 节点**；仅补文档注释确认 id 唯一性 | f27 UI、module12 tree/archive、测试 |
| `root_terminal_record.schema.json` | **主推 1.0.0 → 2.0.0（MAJOR）**；备选 1.1.0（MINOR，需 V1 明确） | **统一根记录扩展（P0-A/P0-B/P1-4）**：`actor` guard\|human、`state` cancelled\|failed、顶层 `cause` 增 `human_terminated`；**`allOf` actor→state/cause**；新增 `targetRunId`/`targetTurnId`/`targetTurnSource`/`affectedRuns[]`/`cascade[]`/`kernelOnlySessionIds[]`；`affectedRuns` 只收后代 run；`affected = unique(affectedRuns.sessionId) \ {target}`；**root cause guard 闭集含 `hung`**；root 可空 affected | f34 根路径、global stop、f27 UI、cherry main、测试；**root 2.0.0 契约复验 38/38** |
| `subagent_cluster_actions`（abort 响应） | 与主契约同版（条件式） | abort 必须返回 `affectedSessionIds`（响应变体或新端点，V2-1 裁形状） | WP1/WP3 |
| **run 级 record store（内部，不落 public）** | 新增 | `terminalRecordStore` 主键 `(sessionId,runId)`，查询 `get/list/getByFrameId`；append-only；不被新 run 覆盖；retention 见 §5.2 | WP8-R |
| `CHANGELOG.md` | 登记主契约 + state/tree/root 版本四要素 | 版本/内容/原因/影响 + 回退；**必须登记 runId/turnId/affectedRuns、affected 语义、root 统一、human global stop、subagent_state ERRATA、record store、消费者审计** | 审计 |

**RunAffect 值域 schema 草案（P1-2；规划，不落 `public/`）**：

```json
{
  "RunAffectState": { "type": "string", "enum": ["cancelled", "failed"] },
  "RunAffectCause": {
    "type": "string",
    "enum": ["human_terminated", "arbitrated", "hung", "timeout", "cascade"]
  },
  "AffectedRun": {
    "type": "object",
    "required": ["sessionId", "runId", "state", "cause"],
    "properties": {
      "sessionId": { "type": "string", "minLength": 1 },
      "runId": { "type": "string", "minLength": 1 },
      "turnId": { "type": ["string", "null"] },
      "state": { "$ref": "#/definitions/RunAffectState" },
      "cause": { "$ref": "#/definitions/RunAffectCause" }
    }
  }
}
```

- **target run**：`state/cause = 顶层 actor 归因`（human ⇒ `cancelled/human_terminated`；guard ⇒ `failed/arbitrated|hung|timeout`）。
- **后代 run**：`state='cancelled'`、`cause='cascade'`；**不得**把 `cascade` 写入共享 `TerminalCause`，也不得让 target run 使用 `cascade`。
- **CHANGELOG 草案**：`subagent_cluster_actions` 新增 `RunAffectState`/`RunAffectCause`、`AffectedRun` 的 `state/cause` requiredness；**`targetRunId` optional（activity-scoped）**；`cascade[]` 固定 `cancelled/cascade`；共享 `TerminalCause` 不变；`root_terminal_record` 的 `affectedRuns` 同构复用；**`subagent_state` 1.2.0 增 `nodeActivity` 投影（`waiting_children` 非 run 态、`isRunning` 不含之）**；CHANGELOG 须登记 activity-scoped/no-op、treeLegConfirmed、kernel-only `affectedRuns=[]` 例外。

> **requiredness（P2，v13 activity-scoped）**：`targetRunId` **optional**（target 有运行 run 时必填且 ∈ `affectedRuns`；target 空闲时可缺省/null；全静默 no-op 不产 record）；`targetTurnId` required（可为 null）+ `targetTurnSource` required（target 空闲 ⇒ `unassigned`）；非 root `affectedRuns[]` required minItems 1，但**全 kernel-only 时允许 `affectedRuns=[]` + `kernelOnlySessionIds` 非空**；`affected[]` 同例外；root minItems 0；`kernelOnlySessionIds[]` 两类记录 required（minItems:0）；`cascade[]` optional，但当 `affectedRuns[]` 含后代 run 时必须存在且**按 `(sessionId,runId)` 覆盖 `affectedRuns[] \ {targetRun}`**（target 空闲 = 全部）；`cascade[].sessionId`/`runId` required、`kernelSessionId` optional；**`affectedRuns[].sessionId`/`runId`/`state`/`cause` required，`state ∈ RunAffectState`、`cause ∈ RunAffectCause`**。运行期断言：target 有 run ⇒ `target∈affected` 且 `targetRunId∈affectedRuns`；target 空闲 ⇒ `target∉affected` 且 `targetRunId` 缺省；root `target∉affected`；`evidence` ≥2 条且 source 不同。

**v10 run/turn 投影与消费者（契约 → 实现）**：

| 层 | 目标 | 影响面 / 适配 |
|---|---|---|
| M13 / f34 | `TerminalRecord` 语义 = **run 终止**；guard 只终止 run；`RootTerminalRecord` 也 run 级 | f34 guard record、T3-5 口径、root 测试；**需 f34 ERRATA（重开 tasks.md:585/:670、spec.md:203）** |
| `subagent_state` | 按 run 表达；**新 run incarnation 记录**驱动 running；不改旧终态 | f27 state registry、module12 投影、M13 版本；**需 f27 I2 ERRATA** |
| `subagent_tree` | 节点身份=session（id 唯一）；**不按 `(session,turn)` 出现** | f27 树/归档、module12 tree；保持 1.0.0 |
| f27 / 模块12 | `terminalFacts` = sessionId 键 + runId/runStartedAt 有效性门；树节点 id=childSessionId；旧 turn 用 usage 实例/归档保留 | f27 B 组 + module12 view；需 f27 ERRATA |
| cherry 主进程 | 记录 run 级 record store + old record 历史；`stopSessionCascade` 按 run | WP8-R/WP3 |

**消费者审计（P1-11；`affected` 从「仅后代」改为「含 target」是既有字段语义变化）**：

| 消费者 | 现假设 | 影响 | 适配 / 判据 |
|---|---|---|---|
| `useClusterTreeActions.ts` | 仅 `scope==='subtree'` 收敛 affected（`:306-309`） | 新口径 target 已在 affected；仍按 scope 分支会漏 target 或双计 | 去 scope 分支；UI 按 id 去重；T2/T9 |
| f34 guard | 逐层 N 条 record；affected 不含 target | G1 聚合 + affected 含 target 改变 record 形状与计数 | V3 f34 ack + T3-5/C-f34-3 重算；T6 |
| U0 桥 | 透传 record，无 affected 语义假设 | 新增 `kernelOnlySessionIds`/`cascade` 需透传不丢字段 | 契约投影测试；WP6 |
| 契约测试 / fixture | 旧 fixture 期望 `affected` 不含 target | 旧用例会红（预期） | 更新 fixture + 增加「含 target / kernel-only / root 例外」用例 |
| `ReceiptDrawer` / 回执 UI | 可能按 affected 计数展示 | target 按 affected 含 target 语义计数 | 去重后展示；T9 |
| root record 消费者 / f34 root | 旧 root 只允许 guard/failed、human FORBIDDEN | human root/global stop 新变体 | V1 + root schema 契约测试；T5 |
| global stop 消费者 | 只回 human_aborted、无 record | root human 变体/非 root subtree record | V1 + WP3 测试；T4/T5/T9 |
| `ClusterTreeTrigger.tsx` terminalFacts | 已 run-aware（R8 E4）；`runId` 未填满 | 新 run 可能被旧 fact 压制（若 record 未带 runId） | 保持 sessionId 键 + 有效性门；record 写入 `runId`；7 点审计见 §5.2.3；T10 |
| `Tabs`/`Topics` 树存在性 | 只按 session 展示一处 | 跨 turn 召回只显示最新 | **复用 `usageInstances` reuse instance**（`visibleInTurns`）+ 归档；**不引入 occurrence 节点**；T11 |

**5.3.1 `subagent_state` run 级 + nodeActivity ERRATA 逐点消费者审计（P1-5 / v14）**：

| 消费点 | 现假设 | 适配 | 版本/判据 |
|---|---|---|---|
| `cherry.../channels/ChildSessionCoordinator.ts` | 子会话自身回合结束即 `succeeded`；不检查后代 | **不扩协调器状态机**；由 `subtreeActivity` + `nodeActivity` 投影覆盖父节点（子自身 succeeded 仍成立） | T13 |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts`（registry / `deriveProjections` / `coerceLegacyState`） | 按 session 键、终态不可逆、9 态；词表外→unknown | **`deriveProjections(state)` 签名/输出不变**；**`coerceLegacyState` 返回类型不变**：`coerceLegacyState('waiting_children')` 仍返回 `unknown`（不抛错），现有调用点不改；新增独立 **`coerceNodeActivity`**（waiting_children→waiting_children）；`deriveNodeActivity` 从 module12 共享实现消费 | 1.2.0 MINOR；契约测试 |
| `modules/模块12_集群树可视化/src/domain/state.ts`、`clusterTree.ts`、`rootPhase.ts` | `stateOf(id)` 单值、rootPhase 只看 running | **canonical `deriveNodeActivity(runState, subtreeActivity)` 落此**；`stateOf` 保持 run state；`nodeActivity` 独立选择器；`waiting_children` 只进节点活动/tree activity（活动祖先），不进 `isRunning`；`bucketOfState` 不得把 waiting 当 run 终态；`coerceNodeActivity` 独立 | module12 测试/T13 |
| **现有 `coerceLegacyState` 调用点（P2-2，全部不改）** | `delegationAbort`、`useSubagentRunning`、`useClusterTreeActions`、`AgentChat`、`subagentCallbacks`、`DelegationGroup`、`SubagentBlock`、module12 `clusterTree` | 继续接收 9 态/unknown；`waiting_children` 只经 `coerceNodeActivity`（节点投影） | 静态检索 + 契约测试；不得改调用点签名 |
| `ClusterTreeTrigger.tsx` / `useClusterTerminalFacts` | 有效 fact 门、节点状态 | 当前 run 选择 + 旧 run history；**`data-state` 保留 run state；`data-node-activity` 读 nodeActivity（waiting_children）** | T10/T13 |
| f34 guard / `f34_eureka_guard.py` | guard 终止 = session 死亡；idle 父不是候选 | **边界登记（v13）**：f34 **不消费** `waiting_children`；f34 `_candidate` 仍只判自身 busy，idle 父不仲裁；**树级活动/等待由 cherry `subtreeActivity` 终止门负责**；guard 只终止 run；C-f34-3 按 run record 重算 | f34 ERRATA（M3）；§5.7 E7 |
| M13 `TerminalRecord` | 会话终止；targetRunId required | run 终止；**`targetRunId` 可选（activity-scoped）**；顶层 actor/state/cause = 终止事务归因；target run 归因在 affectedRuns（若有） | 契约/类型 |
| f27 I2 | 「状态唯一口径」 | ERRATA：口径不变；`deriveProjections(state)` 仍输出 run 级投影；**`deriveNodeActivity(runState, subtreeActivity)` 独立输出节点活动**；`isRunning` 不混入 waiting；不得另立 `status===WRITING` | f27 owner append |

**`stopGovernanceChild` 返回形状消费者审计（P1-3 v11；向后兼容）**：

> **返回形态 = `ChildLifecycleStatus & { abortK?: KTarget }`**：`.state/.reason/...` 旧字段逐字保留；仅**新增可选 `abortK`**。因此 `sessionStreamIpc.ts:229-234`（读 `.state`）与 `stopSessionCascade:6325-6361`（读 `.state`/`.reason`）**无需改形状**；`terminateClusterNode:5865` 显式读 `.abortK`。

| 消费点 | 适配 owner | 同窗口判据 | 兼容性 |
|---|---|---|---|
| `sessionStreamIpc.ts:229-234` | AUTH-CH + G-CHERRY | 继续读 `status.state`；不读 `abortK` | **无需改形状**（旧字段保留） |
| `EurekaAgentService.ts:6325/6333/6357/6361`（`stopSessionCascade`） | G-CHERRY | 继续读 `.state`/`.reason`；`abortK` 可忽略 | **无需改形状** |
| `terminateClusterNode:5865` | G-CHERRY | 读 `final.abortK` 计算 affected；`.state` 仍用于 record 门 | 新增读取点 |
| 早退 `:5269` | G-CHERRY | 返回 `{childSessionId,state:'unknown'}`（已是 `ChildLifecycleStatus` 形态，`abortK` 可缺省） | **无形状变化** |
| `EurekaAgentService.{c13ShortCircuit,b6_6StopRetry,e1e2,actorGate}.test.ts` / `SessionMessageService.e1e2abort.test.ts` | f34/f27 + AUTH-TEST | 旧断言（`.state`）继续成立；新增 `.abortK` 断言按需 | 向后兼容 |
| **新增** `b8Coalesce.test.ts` / `m13AbortTerminal.test.ts` / `terminalFrame.test.ts` / `timing.test.ts` / `w1PreflightDedup.test.ts` / `w2BusyPush.test.ts` | f34/f27 + AUTH-TEST | 断言 `.state` 语义不变；`.abortK` 可选/非空按路径 | 纳入 AUTH-TEST |

> **AUTH-TEST 补充**：上述文件纳入 AUTH-TEST（或登记迁移）；**`sessionStreamIpc.ts:229-234` 区段纳入 AUTH-CH / §4.2.1**；`stopGovernanceChild` 早退/正常路径同一兼容形态。

**root 2.0.0 消费者审计（P1-3；每项须同窗口适配）**：

| 消费点 | 适配 owner | 同窗口判据 | 类型不兼容点 |
|---|---|---|---|
| `EurekaAgentService.ts:5070-5086`（RootTerminalRecord 接口） | f34 owner + G-CHERRY | `actor:'guard'\|'human'`、`state:'cancelled'\|'failed'`、`cause` 含 `human_terminated`；新增 `runId`/`turnId`/`affectedRuns[]`/`cascade[]`/`kernelOnlySessionIds[]` | 现为 `actor:'guard'`、`state:'failed'`、cause 仅 arbitrated/hung/timeout、无 run |
| `useClusterTreeActions.ts:79-95/98/223/307` | f27 owner + f39 G-CHERRY | 接受 root human；`affected` 始终从 record 读取（不再 `scope==='subtree'` 才收敛） | 现 RootTerminalRecord 仅 guard/failed；`:223/:307` 仅 subtree 分支 |
| `modules/模块12_集群树可视化/src/view/types.ts:70-86` | f27 owner + f39 WP4 | 同 root 2.0.0 联合类型；`TerminalRecordLike` 接受 human root | 现 `actor:'guard'`、`state:'failed'`、cause 三值 |
| `modules/模块12_集群树可视化/src/view/index.ts:25` | f27 owner | re-export 联合类型不窄化 | 现导出旧 RootTerminalRecord 类型 |
| `modules/模块12_集群树可视化/src/view/NodeActionPanel.tsx:64` | f27 owner + f39 WP4 | `record` 接受 root human；单按钮 | 现 `TerminalRecordLike` 旧联合，状态渲染假定 failed/guard |
| `modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:19` | f27 owner + f39 WP4 | 按「affected 含 target」计数语义展示 | 现按后代计数，需按 affected 含 target 语义计数（target 只计一次） |
| `EurekaAgentService.rootTerminal.test.ts:82` | f34 owner + f39 G-CHERRY | 增加 human root、cascade/kernelOnly、root 契约 38/38（2.0.0） | 现断言 guard/failed/arbitrated |
| `clusterActionsContract.test.ts:517` | f34 owner + f39 WP2 | root 2.0.0 schema 投影 + 正反载荷 | 现 fixture 为 root 1.0.0 oneOf |

> **版本判定（P0-A/P0-B/P1-11）**：`affected` 语义变化 + root 旧 const 推翻 + human global stop 新记录 = **行为破坏**。**主推 MAJOR 2.0.0**；仅当上表消费者在同一窗口完成适配、且 V1 明确认定可兼容时，才降 MINOR。若任一消费者无法适配，不得静默改旧字段语义，也不得以平行字段规避 root 语义变更。
>
> **CHANGELOG 必填**：版本/内容/原因/影响 + 回退；明确列 `affected` 语义变化（含 target）、`kernelOnlySessionIds[]`、`cascade[]`、abort 响应、node 退役、root 统一（guard/human）、human global stop、F20 残余，以及上表消费者审计结论。
>
> **s0601 要求**：契约变更必须经 **Geass + 人类批准**，不得直接编辑 `public/`（`AGENTS.md §4.5/§4.12`）。**若人类要求 `cause` 进入 `subagent_state` 状态机**，则在本轮 run incarnation **1.2.0 基础上再 1.2.0→1.3.0 MINOR**，并需重审 f27 I2/M13；**本 spec 推荐不进入**（本轮 1.2.0 只承载 run incarnation）。
>
> **5.4 cascade 承载（推荐；cascade 条目 schema 见下）**：`cascade` 只作**记录/帧注记**——`TerminalRecord.cascade[]` + renderer `terminalFacts` 的 cause 注记；`subagent_state` 按 **run** 表达，`cancelled` 是该 run 终态，`deriveProjections` 按 run 键。理由：不改 session 生命，且满足「可区分语义」的审计/UI 需求。**共享 `TerminalCause` 不增 `cascade`**；`cascade[]` 条目独立 const `cause='cascade'`（P2-new1）。
>
> **`cascade[]` 条目（条件式版本）**：
>
> ```json
> {
>   "sessionId": "session_...",
>   "runId": "run_...",
>   "turnId": "turn_...",
>   "kernelSessionId": "ses_...",
>   "state": "cancelled",
>   "cause": "cascade",
>   "confirmedAt": "2026-11-06T00:00:00.000Z"
> }
> ```
>
> - `sessionId`（必填）= **cherry id**；`kernelSessionId`（可选）= 核 id，用于 `K/M` 对账；
> - `state` 固定 `cancelled`、`cause` 固定 `cascade`；`confirmedAt` 可选（确认窗口内）；
> - 只覆盖**后代**（不含 target）；按 **`(sessionId,runId)`** 去重（**不是** sessionId），顺序与 `affectedRuns[]` 后代一致；
> - kernel-only 后代**没有** cascade 条目（无 cherry id），由 `kernelOnlySessionIds[]` 承载。

### 5.5 聚合 record 与 f34 guard 的对齐（**G1 已定；G2 已否决**）

> 事实：f34 guard 一次仲裁（deepest-first）当前对**每个 target 各产一条 record**（分析 §5 C5；f34 `T3/t3_5_terminal_events_strict.json` 3/3 各独立 record）；而 Q4=A 要求**一次终止调用 = 一条聚合 record**。二者**不是同一事务边界**。

| 方案 | 内容 | 优点 | 缺点 |
|---|---|---|---|
| **G1（已定；Q4=A 下的设计选择）** | 一次 guard 仲裁 = 一次终止事务：统一 `frameId`/`idempotencyKey`，把本次所有被终止 target + affected 收进**一条聚合 record**（target 可取 guard 作用域根 / 首个终止目标，需与 f34 共同定义） | 与 M13/f27 单条 record 一致；审计可答「这次仲裁停了什么」 | 需改 f34 guard 与 main-action 的聚合层；与 f34 现有 T3-5 证据口径重算 |
| **G2（已否决）** | 保留 N 条 record，在契约新增 `groupId`（或 `transactionId`）把它们归组 | 改动较小；保留逐层可追溯 | 需新增契约字段；审计需二次分组；与 Q4=A 字面张力 |

> **口径结论（P0-2）**：人类 Q4 已选 **A（一次终止调用 = 一条聚合 record）**，因此 **G1 = 已定的设计选择**，不再是待裁选项；**G2 已否决**，仅当 V3 人类**显式改选 G2** 才启用（当前不启用）。V3 **不再问 G1 vs G2**。
>
> **执行前置（不是再裁语义）**：WP5 落地前须取得 **f34 owner ack + JOINT-F34**，只确认三件事：① G1 聚合 record 的 target 选取与 `frameId`/`idempotencyKey`；② T3-5/C-f34-3 按下方四覆盖重算（C-f34-3 记「未达成」）；③ root 统一记录（guard=failed/arbitrated、human=cancelled/human_terminated；`affected` 不含根自身）。未 ack = WP5 BLOCKED；不得自行把 f34 证据改判。
>
> **v9 run 级**：guard 只终止 **run**，不把会话永久判死；`TerminalRecord`/`RootTerminalRecord` 均 run 级；C-f34-3/T3-5 按 run 级 record 重算；需 f34 ERRATA，不得引用旧口径为绿证。

**f34 T3-5 / C-f34-3 影响面（P0-D/P1-d）**：

- **N7 可退役**；**N6/N13 维持 f34 待裁，不得静默退役**。T3-5 以 **subtree 语义**判定；f34 guard 本身固定 subtree。
- **C-f34-3 双态（P1-1）**：f34 现行 §23.2 = **已闭合（授权口径；CP-f34-2 未闭合）**；f39 按 Q4=A 聚合口径重算 = **未达成**。需 f34 owner/人类 **ERRATA**；**ERRATA 前不得把 f34 授权闭合引用为 f39 绿证**。M3 须含「重开 f34 `tasks.md:670 [x]` / 重跑 root 契约 **38/38（2.0.0）**」。
- G1 只重算 **guard 聚合证据**，不得把 N6/N13 说成 node 变体已退役。
- **G1 后 T3-5 复算规则 = record / frame / affected / cascade 四覆盖**：一次仲裁一条 record；frame 覆盖 target + affected；`affected` 含 target + 实际取消后代；`cascade` 覆盖有 cherry id 的后代；无 cherry id 的走 `kernelOnlySessionIds`。
- **f34 联合令牌（P0-D/P1-f）**：`buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707` 与 `stopGovernanceChild:5296-5303 + 5360-5368` 的 cause 分支是 **f34 交错段**；允许改，但须 **f34 owner + 人类联合令牌**（JOINT-F34），并与 AUTH-CH 共同签字；**不是只读，也不是与 f39 不重叠**。
- **f34 四锚待同步（本叶只登记，不越权改 f34；待主线程/f34 owner append）**：
  1. `f34 spec.md` / `checklist.md` / `note.md`：N7 可退役、N6/N13 待裁；C-f34-3 = 未达成；T3-5 按新聚合四覆盖重算。
  2. `f34 tasks.md`：T3-5 复算任务 + G1 聚合 record 验证（record/frame/affected/cascade）+ JOINT-F34 区段登记。
  3. `f34 ledger/v3/eng_terminate.md`：标注 **superseded by f39 Q1=C**（node/E-1 候选仅历史）；`ledger/v3/f27_iface.md` 同步 `affected`/`cascade`/`kernelOnlySessionIds` 字段。
  4. f34 owner ack（V3）后才可 append；未 ack = WP5 BLOCKED。

### 5.6 写面与授权（**规划边界 + 2026-11-05 人类授权登记**）

> 授权只解除「允许进入实现/契约」，**不绕过** GN-004 / s0601 / V1 / V2 / V3 / V5。**§4.2.1 仍须主线程补列**（见 tasks §七）。

**授权层级（P1-f；区段令牌签发人明确）**：

| 令牌 | 覆盖 | 签发人 |
|---|---|---|
| **AUTH-K** | `opencode/**`（WP1） | 人类 V2 + rules-6 + ledger |
| **AUTH-C** | `public/schema/subagent/**`（WP2） | Geass + s0601 + 人类 V1 |
| **AUTH-CH** | cherry **已列文件**（EurekaAgentService.ts / sessionStreamIpc.ts / preload/index.ts）的 **f39-only 区段** | 人类 AUTH-CH + **G-CHERRY lead 区段令牌** |
| **AUTH-UI** | module12 **已列文件**（含 `ReceiptDrawer.tsx`） | **f27 owner + 人类**（AUTH-UI） |
| **AUTH-TEST** | `R2TerminationAtomic.r2.test.tsx`（仅终止断言区段）+ `EurekaAgentService.rootTerminal.test.ts` + `clusterActionsContract.test.ts`（root 2.0.0/生产者区段） | **f27/f34 owner + 人类**（AUTH-TEST） |
| **JOINT-F34** | `buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707` / `stopGovernanceChild:5296-5303 + 5360-5368` 的 cause 分支 + **返回 `ChildLifecycleStatus & { abortK?: KTarget }`（旧字段保留；唯一 K 载体）** + **run 级 record**（f34 交错段） | **f34 owner + 人类**；G-CHERRY 共同签字 |

> **区段令牌规则**：f39-only cherry 区段 = G-CHERRY lead 签发；f34 交错段 = **f34 owner + 人类**（JOINT-F34，不是只读）；module12/R2 = f27 owner + 人类。任何区段令牌须写入 `ledger/authorization.md` 并附路径/行号/签发人。
>
> **AUTH-CH 边界**：覆盖 cherry 四文件（EurekaAgentService.ts / sessionStreamIpc.ts / preload/index.ts / **renderer `services/subagent/subagentState.ts`**）；**新增的 `ReceiptDrawer.tsx` 走 AUTH-UI，`R2TerminationAtomic.r2.test.tsx` 走 AUTH-TEST**，不混入 AUTH-CH。module12 `src/domain/state.ts` 走 AUTH-UI/f27 owner，不在 AUTH-CH。

| 面 | 归属 | f39 可写范围 | 授权 / 门 |
|---|---|---|---|
| `modules/模块12_集群树可视化/**` | **f27 自身实现归属**（T14.5 / f27 I1）；**不是 f39 自建可写**；**`src/domain/**` = f27 REC 独占**（f27 I1） | WP4/WP9：`src/view/{TerminationModal.tsx,NodeActionPanel.tsx,ReceiptDrawer.tsx,types.ts,index.ts}`、`src/__tests__/**`、树/归档/terminalFacts 投影；**WP9-M12（需 f27 owner 令牌 + REC 独占）**：`src/domain/{turnArchive.ts,clusterTree.ts,state.ts}`、`src/view/{usageInstances.ts,usageView.ts,archiveGrouping.ts}`、`rootPhase.ts` | **AUTH-UI**（f27 owner + 人类）；**`src/domain/**` 仅 f27 REC / 授权写者**；f27 F3 / V10.3 + run/turn 四锚同步（V5） |
| `cherry.../EurekaAgentService.ts` | cherry I 组 / f34 交错段；**f39 逐区段** | f39-only：`terminateClusterNode` / `stopSessionCascade` / `affected` 结算 / `record` 构造 / 全局停止 / F20 空闲级联；**JOINT-F34**：`buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707` / `stopGovernanceChild:5296-5303 + 5360-5368` 的 cause 分支 + **返回 `ChildLifecycleStatus & { abortK?: KTarget }`（旧字段保留；唯一 K 载体）** | **AUTH-CH + G-CHERRY 区段令牌**；**JOINT-F34 = f34 owner + 人类**；§4.2.1 补列待主线程 |
| `cherry.../channels/sessionStreamIpc.ts`、`preload/index.ts` | 既有通道；f39 AUTH-CH | 仅 affected/cascade/record 透传区段 + **`sessionStreamIpc.ts:229-234` stopGovernanceChild 消费（向后兼容，不读 abortK）** + **新增 `agent-session-stream:cluster-subtree-activity` invoke**（请求 `{sessionId}`；响应 `subtreeActivity` 形状见 §5.2；preload 对应方法） | AUTH-CH + G-CHERRY 区段令牌；§4.2.1 补列待主线程 |
| `cherry.../renderer/.../useClusterTreeActions.ts`、`ClusterTreeTrigger.tsx` | f27 **B 组**列名 | 不单方覆盖；受影响收敛逻辑需 f27 令牌 | f27 owner 令牌 |
| `cherry.../renderer/.../__tests__/R2TerminationAtomic.r2.test.tsx` | f27 测试；含 node 断言 | **AUTH-TEST：仅终止断言区段**（或迁 module12 `src/__tests__/`） | **AUTH-TEST**（f27 owner + 人类）；迁移 = cherry 删除 + module12 新增，需主线程授权 |
| `EurekaAgentService.rootTerminal.test.ts` / `clusterActionsContract.test.ts` | f34/f27 测试；root 1.0.0/契约投影 | **AUTH-TEST**（root 2.0.0/生产者区段） | f34/f27 owner + 人类；与 root 38/38 复验同窗口 |
| `opencode/**` | 核基线 | WP1 affected ids + SDK generate | **V2 核授权 + rules-6 + ledger** |
| `public/**` | 契约 | WP2 | **Geass + s0601（V1）** |
| `f34` 写面（`f34_eureka_guard.py` 等） | f34 owner | WP5 + JOINT-F34 交错段 + **WP8-R run 级 record** | **f34 owner ack + 人类 + V3**；不得改其未授权区段 |
| **WP8-C** `EurekaAgentService.ts`（runId/turnId 投影区段）/ `subagent_state` / `subagent_tree` / **`cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts`** | cherry + M13 | runId/turnId 冻结、run incarnation 投影、state/tree 契约投影、**nodeActivity/coerceLegacyState 不降 unknown** | **AUTH-C + AUTH-CH + JOINT-F34 + f27/f34 ERRATA** |
| **WP8-R** `EurekaAgentService.ts`（record store/record 历史/state transition 区段） | cherry + f34 | terminalRecordStore、旧 record 历史、新 run 重激活记录 | **AUTH-CH + JOINT-F34 + G-RUN** |
| **WP9-F27** `useClusterTreeActions.ts` / `ClusterTreeTrigger.tsx` / `useClusterTerminalFacts.ts` / **`services/subagent/terminalFacts.ts`（中央服务）** | f27 B 组 | terminalFacts 7 点审计、有效 fact 门、旧 turn 实例、runId 门/history；直接/间接消费者审计（`useClusterTerminalFacts`/`useRunningDelegatedSessions`/`useSubagentRunning`/`SubagentBlock`/`subagentCallbacks`） | **f27 owner + AUTH-UI/V5** |
| **WP9-M12** module12 `src/domain/{turnArchive,clusterTree,state}.ts`、`src/view/{usageInstances,usageView,archiveGrouping}.ts`、`rootPhase.ts` | f27 / module12 | usageInstances reuse instance、turnArchive 0 交集、无 occurrence 节点、**nodeActivity 投影/coerceLegacyState** | **f27 owner + AUTH-UI/V5 + `src/domain/**` REC 独占** |

**f39 vs f34 I 组区段拆分（P0-D/P1-f）**：

| 区段 | f34 I 组（§4.2.1） | f39 需要 |
|---|---|---|
| record 归因（`guard/failed/arbitrated`） | ✅ 已列名；**buildHumanTerminalRecord/buildRootTerminalRecord 见下方 JOINT** | **JOINT-F34**（不是只读） |
| 主行动 id 映射 | ✅ 已列名 | f34 owner 协同（非 f39 写面） |
| `buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707` cause 分支 | ⚠️ f34 交错段 | **JOINT-F34**（f34 owner + 人类） |
| `stopGovernanceChild:5296-5303 + 5360-5368` cause 分支 + 返回 `ChildLifecycleStatus & { abortK?: KTarget }` | ⚠️ f34 交错段 | **JOINT-F34**（f34 owner + 人类） |
| `terminateClusterNode` / `stopSessionCascade` | ❌ | AUTH-CH + G-CHERRY 区段令牌 |
| `affected` 结算 / `record` 构造 | ❌ | AUTH-CH + G-CHERRY 区段令牌 |
| 全局停止 / F20 空闲级联 | ❌ | AUTH-CH + G-CHERRY 区段令牌 |

**类型投影 / 生产者区段（P2-3，f39-only/AUTH-CH）**：`TerminalCause:5003`、`TerminalRecord:5043+`、`TerminalAttribution/resolveTerminalAttribution:5007-5028`、`interruptKernelSession:1567`、`interruptKernelSessionById:4732`。这些区段与 JOINT-F34 的 `buildHumanTerminalRecord:5614-5657` / `buildRootTerminalRecord:5665-5707` / `stopGovernanceChild:5296-5303 + 5360-5368` 相邻但不重叠；若改动同时触及，按 AUTH-CH + JOINT-F34 双令牌。

**§4.2.1 待补列（主线程，逐条；module12 不在此列；①–⑦ 与 tasks §七 M1 / ledger/authorization 逐字一致）**：① `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（AUTH-CH f39-only + JOINT-F34 交错段）；② `.../channels/sessionStreamIpc.ts`；③ `.../preload/index.ts`；④ `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/R2TerminationAtomic.r2.test.tsx`（AUTH-TEST 仅终止断言区段）；⑤ `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.rootTerminal.test.ts`；⑥ `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts`；⑦ 同目录 `__tests__/{EurekaAgentService.c13ShortCircuit,EurekaAgentService.b6_6StopRetry,EurekaAgentService.e1e2,EurekaAgentService.actorGate,SessionMessageService.e1e2abort}.test.ts`（`stopGovernanceChild` 形状）；⑧ `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts`（WP8-C；nodeActivity/coerceLegacyState）；⑨ **module12 `src/domain/state.ts` 登记（实际授权归 §4.1 / f27 owner + AUTH-UI，不在 §4.2.1 cherry 授权内）**。**module12 归 §4.1 / f27 owner 令牌，不进 §4.2.1**。

**f27 四锚待同步（本叶只登记，不改 f27）**：f27 `spec.md` F3 当前写「node / subtree 域」、V10.3 冻结 UI 有 node/subtree 二选一；f39 单按钮 = f27 F3 判据与冻结 UI 的**有意变更**，需 f27 owner 在 V5 前 append/ERRATA，并在 f27 四锚登记。`R2TerminationAtomic.r2.test.tsx` 的 node 断言按 AUTH-TEST 同步改/迁（P1-10）。**v9 run/turn**：f27/模块12 tree/turn 文件走 AUTH-UI + f27 owner + V5；M13 `subagent_state`/`subagent_tree` 走 AUTH-C/s0601/V1；f34 guard run record 走 JOINT-F34。

**`coerceLegacyState` 调用点边界（P2-2）**：`delegationAbort` / `useSubagentRunning` / `useClusterTreeActions` / `AgentChat` / `subagentCallbacks` / `DelegationGroup` / `SubagentBlock` / module12 `clusterTree` **全部不改**；`coerceLegacyState` 返回类型与 9 态行为不变（`waiting_children` 仍 → `unknown`，不抛错）；`waiting_children` 只经新增 `coerceNodeActivity` / `deriveNodeActivity` 进入 `data-node-activity` 投影。

### 5.7 v14 与 f27/f34「终态不可逆」的 ERRATA/重开项

> **原则**：run 级重写与既有「terminal 对 session 不可逆」直接冲突，**不得静默改判**；以下为待 f27/f34 owner + 人类 append 的 ERRATA。

| # | 对象 | 冲突 | ERRATA/重开 |
|---|---|---|---|
| E1 | f27 terminalFacts | 旧口径写「按 sessionId 单调、旧 fact 压新 run」；实际 **R8 E4 已 run-aware** | **E1 改写（P1-2）**：terminalFacts = **sessionId 键 + runId/runStartedAt 有效性门**；`isTerminalFactActiveForRun` / `noteRunStartEvidence` / `supersededAt` / **内存 history max 8** 既有；**localStorage 只持久化当前 fact，不持久化 history**；本次补 `runId` 由 record 写入 + **runId 优先、runStartedAt 回退**的门 + legacy 迁移 + 7 点消费审计（§5.2.3）；**不改成字面复合键** |
| E2 | f27 树节点 | 旧口径「节点=任务一生，跨 turn 只显示一处」 | **E2 改写（P0-1）**：**复用 `usageInstances` reuse instance**（`reuse:<origin>:<child>`）承载跨回合存在；**节点身份仍 = session**；**不改成 occurrence 节点、不破 `subagent_tree` id 唯一性**；`turnArchive` 0 交集不变量保留；旧 turn 归档保留 |
| E3 | f27 F3/F4/V10.3 | 终止=会话终态、不可逆 | 改为 run 级终止；新 run 可 terminal→running（**新 incarnation 记录，不撤销旧终态**） |
| E4 | f34 guard | guard 终止=会话永久死亡；T3-5 按 session record | guard 只终止 run；C-f34-3 按 run 级 record 重算；N6/N13 待裁；ERRATA 前不得引用为绿证 |
| E5 | M13 | TerminalRecord 语义=会话终止 | 契约明确 run 级；新增 `targetRunId`/`targetTurnId`/`affectedRuns[]`；旧 record 历史保留（record store + terminalFacts history + 归档） |
| E6 | f27 I2 | 「状态唯一口径」按 session 单值 | **ERRATA（P1-5 + v14）**：口径不变（仍须 `deriveProjections`）；**`deriveProjections(state)` 签名/输出不变**；`deriveNodeActivity(runState, subtreeActivity)` 独立输出节点活动；**`waiting_children` 不进 run 状态机、不进 `isRunning`**；**不新增 terminal→running 转移边**；`subagent_state` 1.2.0 MINOR（或外部投影备选）；T13 |
| E7 | f34 guard 树级豁免 | idle 父不是候选；f34 无 waiting 数据源 | **边界登记（v14）**：f34 **不消费** `waiting_children`（无 cherry projection 数据源）；f34 `_candidate` 仍只判自身 busy，idle 父不仲裁；**树级活动/等待由 cherry `subtreeActivity` 终止门负责**；guard 只终止 run；C-f34-3 按 run record 重算 |
| E8 | M13 / `subagent_state` | TerminalRecord targetRunId required；9 态 | **ERRATA（v14）**：`targetRunId` 可选（activity-scoped；全静默才 no-op）；`waiting_children` = **nodeActivity 投影**（不是 run 状态）；`subagent_state` 状态仍 9 态；M13 run 级 record 保留；顶层归因 = 终止事务 |

---

## 六、红线（任一违反即不合规）

1. **不删历史**：终止链不得调用 `Session.remove` / `deleteSession` / tombstone / undo / abandon；不得删除消息、会话、事件（I7）。
2. **不伪造 complete**：无核确证不得写 `succeeded`/`failed`；record 缺失 ⇒ `unknown`；不得把核已 abort 的后代留成 running 或伪造为已完成（I6）。
3. **不改 `public/` 不走 s0601**：任何 `public/schema/**` 变更必须经 Geass + 人类 + CHANGELOG；不得直接编辑（§4.5）。
4. **不动 f27/f34 未授权区段**：不得改 `useClusterTreeActions.ts`/`ClusterTree*` 的 f27 语义、`subagentState` 唯一状态机（v9 run 级改造须先取 f27 ERRATA/令牌与人类门）；`EurekaAgentService.ts` **只写 §5.6 列名的 f39 区段**；**f34 归因段 = JOINT-F34（f34 owner + 人类联合令牌），非只读；未取令牌不得写；JOINT 范围含 buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707 / stopGovernanceChild:5296-5303 + 5360-5368 的 cause 分支**；不得静默改判 f34 T3-5 既有证据。module12 写面须 f27 owner 令牌，不得以「f39 自建」为由直写。
5. **不把 node 语义复活**：产品路径不得新增 `scope=node` 分支/文案/测试判据。**迁移窗口豁免（P2-8）**：`coerce→subtree + scope_coerced` 不按 node 执行，不属于「复活 node」；稳定后改 reject-only。
6. **不引入 occurrence 节点 / 不改写旧终态**：`subagent_tree.id` / `ClusterTreeVM.nodes` 键唯一；跨回合用 `usageInstances` reuse instance；新 run 用 incarnation 记录；`terminal→running` 不得以撤销/覆盖旧终态实现。
7. **不在子孙运行中显示 completed**：父自身 run 结束但 `subtreeActivity.active` ⇒ `waiting_children`；renderer 不得自行 BFS 取代 cherry 聚合；`activityUnknown` 不得判 completed；终止 no-op 仅 `runningRuns(subtree)=∅`。
8. **不宣称本轮已实现**：四锚产出 ≠ 实现；不得代 GN-004 或人类签收。

---

## 七、[V] 价值判断节点（双闸门）

| # | [V] 节点 | 触发点 | 闸门 |
|---|---|---|---|
| **V1 契约冻结** | `subagent_cluster_actions` + `root_terminal_record` + **`subagent_state`（1.2.0）/ `subagent_tree`（保持 1.0.0）** 条件式版本（含 `cause=cascade` / `cascade[]` / `kernelOnlySessionIds[]` / `affected` + `affectedRuns` / abort / **root guard\|human** / **runId/turnId/targetTurnSource** / **usageInstances 复用实例（不引 occurrence）** / 消费者审计 / record store） | s0601 提交前 | ① GN-004 独立审查；② 人类批准（不可代签） |
| **V2 核授权** | `opencode/**` 的 affected ids 变更 + SDK 再生成 | WP1 实现前 | ① GN-004；② **人类显式 V2 核授权 + rules-6 变更档 + ledger** |
| **V3 聚合/guard 落地** | **G1 已定，不再问 G1 vs G2**；只确认 **f34 owner ack + JOINT-F34 令牌** + T3-5/C-f34-3 四覆盖重算 + **root guard/human 统一记录**（§5.5） | WP5 设计前 | ① GN-004；② f34 owner ack + 人类确认（不改选 G1） |
| **V4 人类终验** | 双通道全绿后 | CP6 | ① GN-004；② 人类 [V]（体验/价值裁决） |
| **V5 UI 冻结面变更** | f27 F3 / V10.3 冻结 UI 因 f39 单按钮变更；**v10 归档/terminalFacts run-aware + usageInstances 复用实例 + 无 occurrence 节点** | WP4/WP9 实现前 | ① GN-004；② f27 owner ack；③ 人类 [V]（f27 四锚 append/ERRATA） |

---

## 八、验收

- **支线门槛**：T1–T13 + S1–S10 全满足（§四/§4.1），证据齐备（checklist §一）；四锚 + note 齐；GN-004 T1 警示放行且 P0/P1 清。
- **执行模型**：主线程按 topology 独立集并行委派；子代理可在自身委派范围内自行发起并闭环 GN-004，**不得越级宣称闭合**。
- **测试**：**双通道**——通道 A（契约/单测/集成/对抗）+ 通道 B（MDLT 真实 UI 终止/续接/跨回合 + 逐环机判）；红先证两跑 + 器械自检 + 四值（PASS/FAIL/BLOCKED/UNDECIDABLE）。**全绿才进人类活测**（§4.10/§4.13）。
- **终审**：人类 [V]（CP6），机械化仅为前置闸门。
- **G2 全局锚点同步（主线程 closeout）**：本任务涉及全局终止语义与 current-note 现状，**必须有主线程 G2 closeout**（`tasks.md` 主线程任务 / `checklist.md` G2 判据 / `topology.md` 节点与写面）；子代理只读 `current-note.md`；**未过 G2 不得宣称全局闭合**。若最终判定无全局影响，须显式写 `G2=N/A + 理由`。

---

## 九、风险与降级（摘要，详表见 tasks §五）

| 风险 | 缓解 |
|---|---|
| 核改（V2）被拒 / SDK 断裂 | WP1 BLOCKED；**不退回 A2/快照口径**（已删除）；统一语义不可达 → 呈人类裁并显式登记缺口 |
| s0601 未批 / Geass 不可达 | 契约变更停；实现侧只用内部类型（不伪造 public） |
| §4.2.1 未补列 f39 写 cherry | WP3/WP4/WP5 BLOCKED；AUTH-CH/AUTH-UI/AUTH-TEST 不替代 §4.2.1 补列；补列清单见 tasks §七 M1 |
| f27 owner 未给 module12 令牌 / F3-V10.3 未同步 | WP4/V5 BLOCKED；不得以「f39 自建」直写 |
| f34 交错段未取 JOINT-F34 | WP5 BLOCKED；`buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707` / `stopGovernanceChild:5296-5303 + 5360-5368` 不得按只读处理 |
| guard G1 与 f34 证据冲突 | V3 f34 ack + T3-5 四覆盖重算；**C-f34-3 双态（f34 §23.2 授权闭合 / f39 重算未达成；ERRATA 前不得引用为绿证）**；N6/N13 维持 f34 待裁 |
| id 空间/映射漂移 | §2.1 `K` 单一地址 + `M` 冻结 + `kernelOnlySessionIds` 对账；T4 分区逐 id/计数 |
| root 统一记录旧 const 冲突 | root 1.0.0 actor=guard/state=failed、human FORBIDDEN 被推翻；按主推 MAJOR 2.0.0 走 s0601；未批不得改写旧语义 |
| 全局停止/F20 定案 | human 全局停止有 record（root/unified）；F20 纳入 cascade 但**始终无 record**，登记 `R-F20-1`，不作 affected 对账对象；迁移前允许 `failed(human_aborted)` 残余，迁移后=cascade |
| runId/turnId 不稳定 / 键漂移 | WP8/WP9 停；先冻结运行标识；旧 record 不得覆盖 |
| f27/f34 终态不可逆 ERRATA 未取 | WP8/WP9 停；不得静默改判旧终态；返回闸门包 |
| `subtreeActivity` 不可用/unknown 被当 completed | WP3/WP9 停；保守 `waiting_children` + `R-SUBTREE-ACTIVITY-UNKNOWN`；不得 no-op |
| 3 层递归断点（中间 job completed + 孙 running） | WP1/WP3 停；核修复 + `/children` 兜底；`R-KERNEL-RECURSE-GAP` 未登记不得 PASS |
| 父在子孙运行中显示 completed | T13 FAIL；WP9 停；改 `waiting_children` |
| 旧 turn 被最新覆盖 | WP9 FAIL；归档保留旧 turn；T11 红 |
| 多实例资源/共享面 | §4.15 offset 领用；§4.16 资源门/≤5min/无窗 |

---

## 十、写前闸门（s0401 判定记录）

- **触发场景**：写入工程交接锚点（spec/topology/tasks/checklist/note）+ 变更档。
- **场景归类**：工程交接锚点（非核心资产、非跨进程破坏性动作、非 `public/`）。
- **命名/格式校验**：目录 `f39-unified-termination`（`fN-<slug>`）；五档齐；变更档 `20261105_模块0_f39统一终止语义立项.md`。
- **判定结果**：**ALLOWED**（回常规写盘）。
- **回滚锚点**：新目录/新文件，删除即回滚；无既有资产被覆盖。

---

## 十一、交接状态（三段交接）

- **(1) 工程过程**：读分析全文（§3/§5/§6/§8/§11）→ 读 f27/f34 四锚 + ledger + public schema + 现役代码（EurekaAgentService / useClusterTreeActions / module12 UI / 核 session·run-state·httpapi）→ 冻结裁决语义 → 产出四锚 + note。
- **(2) 交接状态**：**四锚 + note 已落盘；状态 = 未实现、未闭合、待 T1**；**v10（T1 第九轮回修）已落纸**；所有 [V] 未取得。
- **(3) 最终结果**：本文件 + topology/tasks/checklist/note + 变更档；无产品代码、无 `public/`/cherry/opencode 写入；**v9 只改规划面/证据域 checker**。

---

## 十二、GN-004 审查记录

- **T1 第一轮（f39 四锚组织审查）**：**阻断（P0=3 / P1=14，2026-11-06）**；v2 已回修。
- **T1 第二轮（聚焦复审）**：**阻断（P0=4 / P1=10，2026-11-06）**；v3 按 P0-A~D / P1-a~j / P2 逐项回修。
- **T1 第三轮**：**阻断（P0=1 / P1=5，2026-11-06）**；v4 按 P0-1 / P1-1~5 / P2 逐项回修。
- **T1 第四轮**：**P0=0 / P1=1（K 传输链端到端不可达）**；v5 补 spec/topology/tasks/checklist + P2。
- **T1 第五轮**：**P1-NEW（K 传输链仍阻断）**；v6 设计 A 收敛 `K_target`、不扩 ChildSessionCoordinator、产品 abort/interrupt。
- **T1 第六轮**：**P1-NEW（K 传输链仍阻断）**；v7 收敛「所有下级 = 仍在运行」、`stopGovernanceChild` 返回 `{final, abortK?}`、目标 abort 唯一 K、outcomes 映射后子集校验。
- **T1 第七轮**：**P1-1（governance-child K 腿未闭合）**；v8 补 `_handle_child_interrupt` 合并 K、`interruptGovernanceChildConfirmed` 返回 `{...settle, abortK}`、`stopGovernanceChild` 捕获；P2 同步。
- **v9（run/turn 重写）**：人类裁「一次性全做」；session/run/turn 拆分、I9–I11、T10/T11、WP8/WP9、S1–S8、f27/f34 ERRATA；**待 T1 复审**。
- **T1 第九轮（v9 四锚复审）**：**P0=1 / P1=8 / P2=6**（2026-11-06）。
- **v10（本轮回修）**：P0-1 删除 occurrence 节点写法 → 复用 `usageInstances`（T11/E2/I10 同步）；P1-1 runId/turnId 不变式 + 受理快照 + `R-RUN-UNMAPPED`；P1-2 E1 改写为 terminalFacts 已 run-aware（7 消费点）；P1-3 run 级 record store + 查询 API + retention；P1-4 root 公式 + kernel-only run 豁免 + I8/T4；P1-5 `subagent_state` 1.2.0 / f27 I2 / f34 M13 ERRATA + 重开点；P1-6 T10/T11 选择器/API/命令 + S4 映射；P1-7 WP9 module12 `src/domain/**` REC 独占 + 文件列名 + §4.2.1 ①–⑦；P1-8 WP8-C/WP8-R、WP9-F27/WP9-M12 + 证据目录 + w5/w6/w7 + G-RUN/G-TURN；P2 cascade `(sessionId,runId)`、requiredness、root `hung`、checklist P0..P7、terminalFacts 7 点、blocked 入终止范围。**保留 v8 K 链不回退**。
- **T1 第十轮（v11 四锚复审）**：**P0=0 / P1=3 / P2=8**（2026-11-06）。
- **v11（本轮回修）**：P1-1 idle/终态 target no-op + `targetRunId` 条件 required；P1-2 `RunAffectState`/`RunAffectCause`；P1-3 `stopGovernanceChild` 向后兼容 `ChildLifecycleStatus & { abortK?: KTarget }` + 消费者审计；P2-1 cascade `(sessionId,runId)`；P2-2 T11 实际锚点/并集；P2-3 `data-run-id` 新增；P2-4 f34 `spec.md:203`；P2-5 record store 256；P2-6 run 设计 superseded；P2-7 terminalFacts 持久化/history/runId 门；P2-8 I3 frame/record 边界；P2-9 T12。**保留 v8 K 链不回退**。
- **T1 第十一轮（v12 四锚复审；人类终裁）**：activity-scoped 终止 + waiting_children + 核递归修复 + T13/S9/S10（2026-11-06）。
- **v12（本轮回修）**：删除 v11 idle-target no-op；`runningRuns(subtree)` / targetRunId 可选 / affectedRuns 权威 / 全静默 no-op；`subagent_state` 1.2.0 `waiting_children`（**v13/v14 校正：waiting_children = nodeActivity 投影，不是 run 态；`states` 仍 9、`isRunning` 不含之**）；`subtreeActivity` cherry 聚合；核 `cancelBackgroundJobs` 3 层递归 + `/children` 兜底；T13/S9/S10；f27/f34/M13 ERRATA；WP1/WP3/WP5/WP7/WP8/WP9/A3e。
- **T1 第十二轮（v13 四锚复审）**：P0=0 / P1=3 / P2=8（2026-11-06）。
- **v13（本轮回修）**：`waiting_children` 降为 nodeActivity 投影（非 run 状态/非 isRunning）；写面补 cherry `subagentState.ts` / module12 `state.ts`；`treeLegConfirmed`；kernel-only `affectedRuns=[]`/`affected=[]` 例外；顶层归因=终止事务；`cancelBackgroundJobs` resolver/取消集合/返回值；f34 边界；subtreeActivity API shape/spawn 宽限。
- **T1 第十三轮（v14 P2 回修）**：P0=0 / P1=0 / P2=9；**警示放行**（2026-11-06）。
- **v14（本轮回修）**：nodeActivity 载体 = renderer `deriveNodeActivity`；不改 run 状态机/deriveProjections 签名/subagent_tree 1.0.0；`coerceLegacyState` 不变 + `coerceNodeActivity`；`data-node-activity`；tree-leg kernel-only；API shape；写面/authorization；f14/F19 owner ack 登记。
- **W0 审查（GN-004）**：**警示放行（P0=0 / P1=6 / P2=12）**（2026-11-06）；W0 设计叶 actual id = `ses_e5047a37cffeAEhVxIOunklRFw`；v15 回修 P1-1..P1-6 + P2-1..P2-12；**V1/V2 可提交但不可冻结/开工；W1 不开始**。
- **v15（W0 回修，本轮回修）**：target run 收录（P1-1）/ subtreeActivity cherry↔核 id 空间（P1-2）/ blocked merge（P1-3）/ `terminalFacts.ts` 写面（P1-4）/ `interruptKernelSessionById` truthiness 5 点（P1-5）/ 四锚台账（P1-6）；P2-1 requested/blocked+coerceNodeActivity、P2-2 cause 矩阵、P2-3 target cause≠cascade（semantic checker）、P2-4 root fixture id 空间、P2-5 waiting 文案统一、P2-6 terminalFacts 7 点语义重定位、P2-7 单规则红先证、P2-8 消费方投影矩阵、P2-9 runId 冻结、P2-10 activityUnknown+grace K=∅ 无 record、P2-11 runSeq 源、P2-12 abortK 合并/BFS deadline/source 分支。
- **T2（关键检查点）**：[待填充]
- **T3（交付前）**：[待填充]

---

## 十三、人类授权记录（2026-11-05）

> **授权只解除「允许进入实现/契约」，不绕过形式门。** 本节为 f39 的授权正本登记；镜像落盘 = `ledger/authorization.md`；变更档同步记录。

| # | 授权面 | 授权内容 | 仍受约束 |
|---|---|---|---|
| **AUTH-K 核** | `opencode/**` | WP1：目标 abort 返回 `K_target` + **`cancelBackgroundJobs` 沿 session parent 树递归（3 层）** + SDK `generate`；terminate 仅可选探针 | **V2 核授权 + rules-6 变更档 + ledger**；不得手改 generated |
| **AUTH-C 契约** | `public/schema/subagent/**`（条件式 MAJOR 2.0.0 / MINOR 备选） | WP2：`cause=cascade` / `cascade[]` / `kernelOnlySessionIds[]` / `affected` 语义 / node 退役 / abort 响应 / **root 统一记录** / **runId/turnId/targetTurnSource/affectedRuns（targetRunId 可选） / subagent_state 1.2.0 run incarnation + waiting_children / subagent_tree 保持 1.0.0（session 唯一 id，不引 occurrence）** | **Geass + s0601（V1）+ CHANGELOG + 人类批准** |
| **AUTH-CH cherry** | `EurekaAgentService.ts`（f39-only 区段）+ `channels/sessionStreamIpc.ts` + `preload/index.ts` + **`renderer/src/services/subagent/subagentState.ts`** | WP3：f39-only 区段（terminateClusterNode/stopSessionCascade/affected/record/全局停止/F20 + **`subtreeActivity`/nodeActivity/activity-scoped 门/`/children` 兜底**）；WP8-C：`coerceLegacyState`/`deriveProjections`/nodeActivity | **AUTH-CH + G-CHERRY 区段令牌 + §4.2.1 主线程补列**；f34 交错段另走 JOINT-F34 |
| **AUTH-UI module12** | `modules/模块12_集群树可视化/**`（含 `ReceiptDrawer.tsx`；**WP9-M12：`src/domain/{turnArchive,clusterTree,state}.ts`、`src/view/{usageInstances,usageView,archiveGrouping}.ts`、`modules/模块12_集群树可视化/src/view/rootPhase.ts`；`src/domain/**` = f27 REC 独占**） | WP4+WP9：单按钮 / 去 node-subtree / cascade 文案 / 回执 / **usageInstances 复用实例 / 归档 / terminalFacts（WP9-F27）/ nodeActivity 节点状态与 rootPhase（T13）** | **f27 owner + 人类（AUTH-UI）+ f14/F19 状态机 owner ack**；f27 F3/V10.3 + run/turn 四锚同步（V5）；**module12 归 f27 实现，不是 f39 自建** |
| **AUTH-TEST 测试** | `R2TerminationAtomic.r2.test.tsx`（仅终止断言区段）+ `EurekaAgentService.rootTerminal.test.ts` + `clusterActionsContract.test.ts` + `EurekaAgentService.{c13ShortCircuit,b6_6StopRetry,e1e2,actorGate}.test.ts` + `SessionMessageService.e1e2abort.test.ts` + **`b8Coalesce/m13AbortTerminal/terminalFrame/timing/w1PreflightDedup/w2BusyPush`** | 测试同步：node 断言改/迁；root human/cascade/kernelOnly；`stopGovernanceChild` = `ChildLifecycleStatus & { abortK?: KTarget }`（旧 `.state` 断言保留） | **f27/f34 owner + 人类（AUTH-TEST）**；迁移需主线程授权 |
| **JOINT-F34 联合令牌** | `buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707` / `stopGovernanceChild:5296-5303 + 5360-5368` cause 分支 | WP5：guard/human cause 分支 | **f34 owner + 人类（JOINT-F34）**；G-CHERRY 共同签字；不是只读 |

> **形式门不变**：V1 契约冻结 / V2 核授权 / V3 guard 落地 / V5 UI 冻结面变更 / GN-004 T1-T3 / s0601 全部仍需按门执行；**本授权不构成任何闭合声明**。
