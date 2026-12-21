# f27 集群树：语义 / 数据模型 / 交互契约 只读审计

> **V10.3 / H1~H4 覆盖（2026-10-23）**：H1=A / H2=E / H3=D / H4=A 已裁。本文 `turnKey`、`turn_key`、人类留言保留等表述为裁决前分析；执行以 `20261023…md §五` 与 f27/f34 四锚为准。H3=D = 不存 `turnKey`，用 `originInputId`；H2=E = 原子终止帧，不走父 `/prompt`。

> 审计日期：2026-10-22
> 审计对象：人类 2026-10-22 十六条要求（重点 4/7/8/10/11/12/13） vs 现有实现
> 性质：**只读审计**。未修改任何生产代码；本文件为唯一产出。
> 证据口径：所有结论带 `文件:行号`。凡当前代码与运行期事实无法区分者，显式标「当前不可判定」，不冒充结论。
> 代码根：`d:/eureka_agent`；渲染层根 `cherry-studio-v1.9/src/renderer/src`（下文简写 `R/`）；主进程 `cherry-studio-v1.9/src/main`（简写 `M/`）；核参考 `opencode/`。

---

## 〇、结论速览

| # | 人类要求 | 结论 | 级别 |
|---|---|---|---|
| 4 | 回合性收纳 | **数据层存在可用的回合键（`round_<msg>`），但集群树完全没有接；当前是「本会话全生命周期子代理」一锅端，且 64 节点静默截断** | P0 |
| 5 | 刚启动显示为已完成 | **确认是产品缺陷，且是「视觉编码」而非状态数据**：立方体 CSS 的选择器混用了**桶名与状态名**（`terminated` 不是状态、`completed` 不是状态），因此 `spawning/settling/requested/succeeded` **以及 `failed/cancelled`** 全部落进「实心暖白」= 图例里的「已完成」 | P0 |
| 6 | 画面自适应 | **不支持**：固定 380px 面板、固定 leafGap/depthGap、固定舞台高度、无 zoom/pan/fit | P0 |
| 7 | 终止反馈语义 | **确认违规**：两处把终止理由/续跑指令作为 **父会话 user message** 注入（F34 自动兜底 + 树内「留言」），且核的 prompt 默认 `delivery=steer` 会改写在跑的父回合 | P0 |
| 8 | 治理型 subagent 聚合 | **未实现**：VM 无治理族字段，渲染按 depth 平铺；`governance_type` 在 VM 层被丢弃 | P0 |
| 10 | 全屏 | **未实现**（无 Fullscreen API、无 immersive 态） | P0 |
| 11 | 上下栏有信息量 | **未实现**：`求解器 = 主会话根 · N 子代理` 与 `SOLVER FIELD / 左→右 层级` 即人类点名的零信息文案 | P1 |
| 12 | 标签策略 | **未实现**：标签恒显示，无 off/hover/on 三态 | P1 |
| 13 | 信息密度 | 未回答「只看树时关心什么」；统计行只呈现 4/7 桶 | P1 |
| 3 | 无理由终止确认 | **不可靠**：核 `source='interrupted'` 同时覆盖「人类点停 / 父运行被打断 / 引擎中断」，而合成器把非 `engine` 一律当 `human_aborted` | P0 |

> 另：**样张层（`test_reports/f27/redesign/v1|v2|v3`）已基本覆盖回合、聚合、全屏、标签、终止回执语义**（V3 `NOTES.md:128-159,196-206`）。因此本轮多数冲突是**产品实现缺陷**，不是样张缺失；样张侧的缺口只有契约字段与口径未冻结（见 §6.3）。
>
> **对照事实（说明这是等轴测路径的回归，而非全仓无能力）**：行视图 `ClusterTreeNode` 按**桶**取色（`BUCKET_TONE`，`R/pages/agents/components/ClusterTreeNode.tsx:53-61`），语义正确；只有 `ClusterTreeIso` 的立方体路径按**原始状态**取样式且选择器写错（见 §6.1 P0-1）。

---

## 一、回合收纳（要求 4）

### 1.1 现状：回合边界「存在」，但集群树「没用」

现有数据链路是**会话级**，不是**回合级**：

| 层 | 事实 | 证据 |
|---|---|---|
| 数据源 | `useChildSessions` 从根会话 BFS 拉**全部**子会话（跨所有回合），上限 64，超出**静默丢弃** | `R/hooks/agents/useChildSessions.ts:27,37-56` |
| 主进程 | `listChildSessions` 按 `parent_session_id` 取全部行，`ORDER BY created_at`，但**返回值不含 created_at** | `M/services/agents/services/SessionService.ts:531-562` |
| 表结构 | `sessions` 表有 `created_at`，**无 turn / root_turn / message_id 列** | `M/services/agents/database/schema/sessions.schema.ts:8-56` |
| 渲染投影 | `useDelegatedSubagentBlocks` 选取**当前 topic 的全部消息**中的 `SUBAGENT` 块（即所有回合），不做回合过滤 | `R/hooks/agents/useDelegatedSubagentBlocks.ts:12-35` |
| 树 VM | C1 四字段 `{rootId, nodes, order, stats}`，节点九字段，**无任何回合字段** | `R/services/subagent/clusterTree.ts:63-83` |
| 装配 | `buildClusterTree` 的 nodes = 全部 `delegatedSessions`；子会话 `parentId` 缺失时**回落到根** | `R/pages/agents/components/ClusterTreeTrigger.tsx:219-236`（`:227`） |
| 呈现 | 页脚「…· N 子代理」= 全生命周期计数 | `R/pages/agents/components/ClusterTreeIso.tsx:493-498` |

⇒ 直接后果：**上一个回合的 A/B/C 与本回合的 D/E 被画在同一棵树里**，横向节点数随会话寿命单调增长（正是人类说的「无限横向/无限节点堆积」）。

### 1.2 关键发现：回合键其实已经存在，只是没被消费

`@shared/projection` 已冻结了消息级回合键：

```
deriveTurnMessageId(firstAssistantRecordId) = `round_${firstAssistantRecordId}`
```
（`cherry-studio-v1.9/packages/shared/projection/index.ts:86-94`）

而历史投影明确以「两条 user 消息之间的连续 assistant 消息」为**一个回合**（`M/services/agents/services/EurekaAgentService.ts:2593-2604`），实时侧块管理器同样按此键 rekey（`R/services/messageStreaming/BlockManager.ts:311`）。委派块 `SubagentMessageBlock` 是挂在某条 assistant 消息下的块，**自带 `messageId`**：

- `BaseMessageBlock.messageId`：`R/types/newMessage.ts:59-69`
- `SubagentMessageBlock`：`R/types/newMessage.ts:170-199`

⇒ **`block.messageId` 就是该次委派的回合归属键**，无需新增数据库列即可派生。

两条必要的口径补注（避免把「可用」当「无条件可用」）：

1. **rekey 是异步生效的**：live 块在 rekey 前可能暂时持有 live id，rekey 执行时会把该消息下**所有块**的 `messageId` 改写成 `round_<recordId>`（`BlockManager.ts:303-325`，尤其 `:321-324`）。因此派生必须做**归一**：`roundKeyOf(mid) = mid.startsWith('round_') ? mid : lookupRoundOf(mid)`。
2. **rekey 受 feature flag 门控**：`isUpcProjectionEnabled()`（`R/utils/featureFlags.ts:8-19`，默认 ON；`localStorage featureFlag.upcProjection='off'` 可回滚）。flag 关闭时块 id 不是 `round_`，turnKey 必须回落到「按消息时间窗归属」，并在 `attribution` 字段标 `time-window`。

唯一结构缺口：**DB-only 行**（孙辈先于块、或历史重放/回填）没有块，因而没有 `messageId`；且 `listChildSessions` 不返回 `created_at`（`SessionService.ts:531-562`）。

### 1.3 建议 turnKey 与派生优先级（可落地，三步）

**规范定义（人类已裁决：一次用户发送 = 一回合）**：

```
TurnKey := `${rootSessionId}#${roundKey}`
roundKey := `round_${msgId}`        // 与 @shared/projection 同一 id 空间
```

派生优先级（高 → 低，命中即停）：

| 优先级 | 来源 | 适用 | 可靠性 |
|---|---|---|---|
| 1 | 委派块 `block.messageId`（已归一为 `round_<msg>`） | 有块的所有节点 | **权威**（与渲染消息同一键） |
| 2 | 主进程登记时写入的 `turn_key`（新字段；spawn 时从父当前 assistant 消息捕获） | DB-only 行 / 孙辈 | **权威**（需 s0601：sessions 表 + 登记载荷） |
| 3 | `sessions.created_at` 落入根会话「相邻两条 user 消息时间窗」 | 历史数据回填 | **推断**，必须标 `derived` |

不变量：

1. `TurnKey` 归属 = **spawn 回合**，而非「当前活动回合」。长跑子代理跨越回合边界时，仍归原回合，另以 `activeInCurrentTurn: boolean` 表达当前活动——**不得**因活动而改归属（否则历史会因长任务而漂移）。
2. 每个节点**恰好**属于一个 turn。归属不出来的节点进入 `unassigned` 桶并计数（**不得静默并入当前回合，也不得静默丢弃**）。
3. 历史回合**默认不渲染节点**，只渲染一条「回合条」（折叠摘要）；只有 `live turn` 完整展开。

> 为什么不能只用「用户消息 id」：`round_` 键在 UI、持久化、块管理三处已经是同一键空间；改用 user message id 需要反向映射（assistant → 前一条 user），而一条 user 发送可能产生多个 assistant record，映射存在歧义。**用 `round_` 作为 roundKey 是零新增键空间的方案。**

### 1.4 历史归档模型（有界，禁止无限横向）

```
TurnArchiveVM {
  rootSessionId: string
  turns: TurnSummaryVM[]        // 按 startedAt 降序
  liveTurnKey: string | null
  totalTurns: number            // 真实总回合数（含未载入）
  loadedTurns: number
  olderCount: number            // = totalTurns - loadedTurns（显式，不静默）
  unassignedNodeCount: number
}

TurnSummaryVM {
  turnKey: string
  index: number                 // 会话内序号（1 起）
  startedAt: number             // user 消息时间（ms）
  endedAt: number | null
  promptExcerpt: string         // ≤ 80 字，单行
  status: 'live' | 'settled' | 'terminated' | 'interrupted' | 'unknown'
  nodeCount: number
  maxDepth: number
  buckets: ClusterStats         // 复用现有 6 桶（子会话口径）
  governance: GovernanceGroupSummaryVM | null
}
```

**有界策略（建议）**：

- 首屏只载入 `live + 最近 N=8` 个回合（N 可配），其余折叠为 `更早的 K 回合` 一行；
- 任何时刻**渲染的节点数 ≤ 当前回合节点数 + 展开的历史回合节点数**；历史回合默认只显示 1 行；
- 展开历史回合时，节点进入**只读回放**（禁用终止/留言入口），与 V3 样张口径一致（`v3-orbit/NOTES.md:103-107`）；
- `totalTurns`/`olderCount` 必须可见，禁止像现在这样「64 上限静默丢」。

---

## 二、终止反馈（要求 7）

### 2.1 现有链路（事实）

```
渲染层 点击「确认终止」
  └─ useClusterTreeActions.terminateNode(id, scope)
       └─ IPC agent-session-stream:cluster-terminate
            └─ main terminateClusterNode(sessionId, scope, actorSessionId)
                 ├─ stopGovernanceChild → §5.5 gate → 核 id 归一 → interrupt(child)
                 │    └─ 核 cancel(child)              // 只向下级联，不动祖先
                 │    └─ 父 task part 得到 cancelReason（结构化 tool 失败）
                 │    └─ 出口发 subagent-terminal 帧（渲染层 raw chunk）
                 └─ scope=subtree ⇒ stopSessionCascade(child)  // 仅后代
```

证据：
- 渲染层：`R/pages/agents/hooks/useClusterTreeActions.ts:103-120`
- IPC：`M/services/agents/services/channels/sessionStreamIpc.ts:275-288`
- 主进程：`M/services/agents/services/EurekaAgentService.ts:4969-5003`（终止）、`:4815-4912`（停止链）
- 只中断子会话：`M/services/agents/services/EurekaAgentService.ts:4447-4450`
- 级联只取后代：`:5192-5230`（`layeredDelegation` 的 `byDepth.slice(1)`；核 BFS 只向下）
- 核「只向下、不向上」：`.trae/specs/f34-subagent-hang-guard/ledger/v3/eng_terminate.md:60,92,98`
- 结构化通道存在：`opencode/packages/opencode/src/tool/task.ts:382-390`（写 `metadata.cancelReason` 并 `Effect.fail`）、`:93-108`（`renderCancelReason`）、`opencode/packages/schema/src/cancel-reason.ts:7-26`
- **真机已证实父侧拿到的是结构化 cancelReason**：`.trae/specs/f27-agent-cluster-tree/tasks.md:160`（「核侧父 task part `cancelReason=interrupted`、子 `MessageAbortedError`」）
- 渲染层隐藏：`EurekaAgentService.ts:4735-4808`（发布 raw chunk，不写消息）+ `R/services/subagent/subagentTerminal.ts:10-18`（只更新块状态）

**结论**：停止链本身**不会** abort 父会话；父会话的 task 工具会以结构化 `cancelReason` 失败返回，父线程凭此继续。**这一半语义已经是正确的。**

### 2.2 违规路径（逐条 + 证据）

#### P0-A：F34 自动兜底把「终止原因 + 续跑指令」作为父会话 user message 注入

`f34_eureka_guard.py` 在「父侧未观测到结构化 cancelReason」时，会拼一段文本并通过 `POST /api/session/<parent>/prompt` 投给父会话：

- 文本构造含 `terminationCause: suspected_hang` / `cancelReason: {...}` / `guidance:` / `请基于现有上下文继续未完成的工作`：
  `modules/模块0_核适配层/f34_eureka_guard.py:709-730`
- 投递：先走主进程 `/parent-message`，失败则**直连桥 prompt**：
  `f34_eureka_guard.py:732-827`（`:749-753`、`:787-789`）
- 触发条件：基类确认 `deliveredToParent=false`：
  `f34_hang_guard.py:1910-1926`（判定）→ `f34_eureka_guard.py:967-984`（触发）

⇒ 这就是人类说的「把终止/理由粗暴注入父会话 user 消息」。它不是渲染层提示，而是**真实的 user 消息**：会被持久化、会出现在父会话聊天流、会参与下一轮模型输入。

#### P0-B：树内「向上级留言」= 父会话 user prompt 注入

- UI 把「终止」与「留言」放在同一个确认条：`R/pages/agents/components/ClusterTreeIso.tsx:291-328`（`:311-320` 输入框，`:158-200` 确认逻辑）
- 终止成功后立刻投递：`ClusterTreeIso.tsx:172-191`（`:175` `sendParentMessage(node.parentId, text)`）
- hook 明确把它定义为 IPC 留言：`useClusterTreeActions.ts:122-131`
- 主进程实现是 `POST /api/session/<parent>/prompt`，注释写明「薄一发」：
  `EurekaAgentService.ts:5035-5087`（`:5056-5065`）
- 规格层已把它定义为「父会话新增一条消息」并当作通过判据：
  `.trae/specs/f27-agent-cluster-tree/checklist.md:47,171`；`.trae/specs/f27-agent-cluster-tree/note.md:152`（「核侧父会话 user 消息命中」）

⇒ 与 P0-A 同一违反面；而且此路径**每终止一次就可能注入一次**，是主要触发源。

#### P0-C：核 prompt 默认 `delivery=steer`，会改写「正在跑的父回合」

- 端点契约：`opencode/packages/protocol/src/groups/session.ts:205-215`（`delivery` 可选，未带则默认）
- 语义：`opencode/AGENTS.md:159`——「Prompts **steer by default** and promote at the next safe provider-turn boundary while the current drain requires continuation…Promoting any new user input **resets** the selected agent's provider-turn allowance」
- cherry 的投递载荷只有 `{prompt:{text}}`，**不带 delivery**：`EurekaAgentService.ts:5062`

⇒ 在父线程 busy 时注入，不是「留言」而是**对当前回合的 steer**：父模型会在下一个安全边界看到一条「人类用户说的话」，并可能因此改变本回合的推理方向/长度。人类的「不得打断父线程」在这条路径上**实证不成立**（语义层打断，不是进程层 abort）。

#### P1-D：父被阻塞时这条路径「既不生效也有害」

F34 自己的勘察已写明：

- 「父被阻塞时 prompt 不会被处理（case C）——送达 ≠ 生效；无 payload 结构（只有纯文本 `text`）」
  `.trae/specs/f34-subagent-hang-guard/ledger/v3/assets.md:17,43`
- 「消息作为 user 消息注入父，会改变父的下一次模型输入语义（属预期，但须在 spec 声明）」
  `.trae/specs/f34-subagent-hang-guard/ledger/v3/eng_terminate.md:201`

⇒ 正解（结构化 tool-result）在白忙一场时被「人类口吻的提示词」替代，父模型无法区分「这是子任务结果」还是「人类又说话了」。

#### P1-E：根会话「起搏」也是 user prompt 注入

`_attempt_root_repacing` 向根会话发 `CONTINUATION_TEXT`：
`modules/模块0_核适配层/f34_eureka_guard.py:898-912`

⇒ 与要求 7 的「渲染层隐藏、非 user 消息」直接冲突（虽主题是续跑不是终止），应一并纳入「机→父不得用 user message」的统一纪律。

### 2.3 正确语义与「父线程可见/不可见」边界

**目标（人类原文）**：A/B 正常完成回执 + C 结构化终止上递；**非用户消息**、**渲染层隐藏**、**父线程继续**。

| 事实 | 通道 | 父模型可见 | 渲染层可见 | 现在是否如此 |
|---|---|---|---|---|
| A/B 正常完成 | 核 task tool 结果（`task_result`） | ✅ 可见（作为工具结果） | ✅ 委派块 DONE | ✅ |
| C 人类终止 | 核 task tool 失败 + `metadata.cancelReason`（`task_error`） | ✅ 可见（**工具结果**，非用户消息） | ✅ 委派块 TERMINATED；聊天流**不出现**用户消息 | ✅（通道在） |
| C 终止的「人类理由」 | 应作为 receipt 的**附注**随工具结果/块元数据下行 | ⚠️ 可选（作为结构化字段，不作自然语言指令） | ✅ 详情抽屉 | ❌ 现在是 user message |
| 终止后的「继续跑」指令 | **不需要**——父线程本来就会继续 | ❌ 不应出现 | ❌ 不应出现 | ❌ F34 注入 |
| 子会话终态广播 | `subagent-terminal` raw chunk | ❌ 不可见（正确） | ✅ 仅块状态 | ✅ |

**边界规则（建议冻结）**：

1. 终止类信息**只允许**经两条通道进入父侧：① 核 task tool 的 `metadata.cancelReason` + 失败结果；② 主进程 `subagent-terminal` 帧（渲染层专用）。
2. **禁止**对父会话调用 `prompt` / `prompt_async` 来传递「终止 / 理由 / 继续 / 起搏」语义。若确需唤醒父线程，应使用「结构化事件 + 由父侧运行时决定是否续跑」，而不是伪造人类输入。
3. 「人类留言」若保留，必须与终止回执**解耦**，且不得走 `prompt`（当前 `delivery` 默认 steer）。最小可行：留言进入 receipt 的 `humanNote` 字段，渲染层展示；若要送达模型，走**显式 queue/只读系统注记**通道，并明确禁止 steer。
4. 渲染层：父会话聊天流中**不得**出现任何由终止派生出的 user 消息。可机判：终止前后父会话 `role=user` 消息数差 = 0（V3 样张正是这个判据：`v3-orbit/NOTES.md:143-145`）。

---

## 三、无理由终止的「可确认性」（要求 3）

### 3.1 现状：`human_aborted` 是被「猜」出来的，不是被「确证」的

核的 cancelReason 词表只有三源：

```
Source = arbiter | engine | interrupted
Info   = { reason: hung|interrupted, sessionId, silenceMs, owner, source }
```
（`opencode/packages/schema/src/cancel-reason.ts:7-26`）

核的通用中断（含父运行被打断）统一产出：

```
interrupted(sessionId, owner) = { reason:'interrupted', source:'interrupted', silenceMs:0 }
```
（`opencode/packages/opencode/src/session/run-state.ts:151-159`）

人类在 UI 点终止时，**task 类子会话**（集群树最常见对象）走的是**无理由 abort**——`stopGovernanceChild` 的短路腿直接调 `interruptKernelSessionById`（`EurekaAgentService.ts:4850-4868`），U0 再落到：

```python
async def interrupt_session(session_id):
    await _request_json("POST", f"/session/{session_id}/abort")   # 不带任何 reason
```
（`modules/模块0_核适配层/u0_kernel_adapter.py:907-921`）

> 治理族子会话另有治理中断腿（`interruptGovernanceChildConfirmed`），但其回执同样不携带「人类」标记；unknown 时仍回落到同一条 abort 回收腿（`EurekaAgentService.ts:4877-4898`）。

⇒ 核据此产出 `interrupted(...)`（`run-state.ts:151-159`），父 task part 的 `cancelReason.reason = 'interrupted'`、`source = 'interrupted'`（真机记录：`.trae/specs/f27-agent-cluster-tree/tasks.md:160`）。

而 U0 合成器的判定是：

```python
if reason == "interrupted":
    failure_kind = "error" if source == "engine" else "human_aborted"
```
（`modules/模块0_核适配层/u0_task_subagent_synthesizer.py:179-186`）

⇒ **`source='interrupted'`（绝大多数非 arbiter 中断）被直接当成「人类终止」**。这既会把「网络/引擎/父运行被打断」误报成人类终止，也无法把「人类终止（无理由）」与「其它中断」区分开——因为人类终止走的也是 `interrupt`，同样落到 `source='interrupted'`。

另有独立反证：测试只把 `source='engine'` 排除在 `human_aborted` 之外（`test_u0_task_subagent_synthesizer.py:289-303`），说明 `interrupted` 仍在 human 分支内。

### 3.2 判定矩阵（现状 vs 应有）

| 触发 | 核 cancelReason | 现状投影 | 应为 |
|---|---|---|---|
| 人类在树上点终止（无理由） | `interrupted` / `interrupted` | human_aborted | **human, no-reason** |
| 人类在树上点终止（选了理由） | 无字段承载（理由只走留言） | human_aborted + 无理由信息 | **human + reasonText** |
| F34 仲裁终止 | `hung` / `arbiter` | timeout | suspected_hang |
| 父回合被人类全停（cascade） | `interrupted` / `interrupted` | human_aborted | **human_cascade**（actor=人类，scope=上层） |
| 父 run 被引擎打断 | `interrupted` / `engine` | error | parent_interrupt |
| SSE 断连/桥超时/进程崩溃 | 无 cancelReason（或 `unknown`） | unknown | **unknown（不是 human）** |
| 核返回 succeeded 竞态 | — | succeeded | completed |

**核心结论**：当前数据模型**没有 actor 概念**，所以「谁终止的」不可判定；`failureKind` 三值（`error|human_aborted|timeout`，`R/services/subagent/subagentState.ts:32,85`）把「动作来源」和「失败原因」压成一维，是无法修补的信息缺失。

### 3.3 所需字段（TerminationReceipt）

最小字段与语义见 §7.3。关键点：

- `actor: 'human' | 'guard' | 'parent' | 'engine' | 'unknown'` —— **谁发起的**
- `cause: 'human_terminated' | 'suspected_hang' | 'timeout' | 'parent_interrupt' | 'cascade' | 'unknown'` —— **为什么**
- `reasonText: string | null` —— 人类选填；`null` = 明确「无理由」，**不得用空串或 'interrupted' 顶替**
- `requestedAt` / `confirmedAt` —— **`confirmedAt` 必须存在才可显示「已终止」**（当前 `ok` 已隐含该语义：`EurekaAgentService.ts:4407-4409`）
- `evidence: { kind, id, source, at }` —— 可复算锚（复用现有 `TransitionEvidence`，`subagentState.ts:34-42`）

### 3.4 展示口径（人类可读、不可混淆）

| 状态 | 节点文案 | 详情文案 | 颜色/形状 |
|---|---|---|---|
| 人类终止（无理由） | `人类终止` | `人类终止（未填写理由）· 确认于 hh:mm:ss` | 终止色（实心/断裂枝干） |
| 人类终止（有理由） | `人类终止` | `人类终止 · 理由：<text>` | 同上 |
| 仲裁终止 | `疑似卡死终止` | `F34 仲裁 · 静默 45.4s · 已确认 idle` | 终止色 + 仲裁徽标（现有 overlay 可复用） |
| 父级联终止 | `随上层终止` | `由 <parent> 的全停级联 · 确认于 …` | 终止色（淡） |
| 引擎/父打断 | `被中断` | `父运行被打断（source=engine）` | 终止色（虚线） |
| 证据不足 | `状态未知` | `未收到终止证据（不得当作人类终止）` | unknown 灰 |

> **红线**：只要 `confirmedAt` 缺失或 `evidence` 为空，就**不得**显示「人类终止」。当前合成器的 `interrupted → human_aborted` 必须拆除。

---

## 四、治理聚合（要求 8）

### 4.1 现状：完全没有聚合，且 VM 丢掉了治理族信息

| 事实 | 证据 |
|---|---|
| 节点 VM 只有 `role`（governor/reviewer/authorizer 词表），**无 origin、无治理族、无 authority** | `R/services/subagent/clusterTree.ts:63-75` |
| 身份解析本身支持治理族：`governance_type ∈ {homura, gn004, geass}` → 三角色映射 | `R/services/subagent/subagentSpec.ts:127-131,321-334` |
| `ChildSessionEntity` 携带 `governance_type` | `R/types/agent.ts:420-429` |
| 装配时把 `entry.child` 原样交给 `safeResolve`，**解析结果只保留 `role`** | `R/pages/agents/components/ClusterTreeTrigger.tsx:225-232` + `clusterTree.ts:222-235` |
| 是否治理族：已有数据驱动谓词 `isGovernanceRole(role)` | `R/services/subagent/subagentVisual.ts:45-46` |
| 渲染：所有节点按 `depth` 平铺在同一轨道，无「治理舱」概念 | `R/pages/agents/components/ClusterTreeIso.tsx:473-489` |
| 样张已有正确形态：`scene.gov` 与主树**物理分离**，折叠显示「数量 / 状态摘要 / 最深 N 层」 | `test_reports/f27/redesign/v3-orbit/NOTES.md:128-133,196-206` |

### 4.2 派生规则（建议）

**成员判定**（唯一口径，禁止按名字猜）：

```
isGovernance(node) := origin(node) === 'governance'
origin 由 subagentSpec.axesFromRecord 派生（governance_type > kind > source）
```

**聚合规则**：

1. **跨任意嵌套深度**：从当前回合的树中取所有 `origin==='governance'` 节点，**不论其父是业务节点还是治理节点**，全部收进同一个 `GovernanceGroupVM`。
2. **不改变原始树**：聚合是**投影**，不修改 `parentId/depth/order/children`；group 只持有 `memberIds` 与派生摘要。
3. **业务树中留「锚点」**：每个被抽走的治理节点在其原父下保留一个**不可展开的占位锚**（`gov-anchor`，指向 group + 该节点），否则父子链视觉断裂、用户会以为节点消失。样张的「治理舱」是「唯一收纳点」，但结构完整性需要锚点（建议二者并存：舱内可展开完整嵌套，主树留 1 个锚）。
4. **每个治理节点恰好属于一个 group**（当前回合一个）。`governance` 节点不再计入业务树节点数与业务深度——但 `ClusterStats.total`（子会话口径）保持包含它们，另出 `businessStats` / `governanceStats`。
5. **族标签**：`geass→Geass/authorizer`、`homura→Homura/governor`、`gn004→GN-004/reviewer`；`unknown` 单独成组（**不得**默认归 Homura）。

### 4.3 折叠摘要字段（回答「显示什么」）

```
GovernanceGroupVM {
  id: string                      // `gov:${turnKey}`
  turnKey: string
  memberIds: string[]             // 稳定序（先序）
  memberCount: number
  families: Array<{
    family: 'Geass' | 'Homura' | 'GN-004' | 'unknown'
    count: number
    state: 'running' | 'blocked' | 'terminated' | 'idle' | 'unknown'
  }>
  maxDepthAbs: number             // 绝对深度（相对根）
  maxDepthRel: number             // 组内相对深度（最浅成员=0）
  buckets: ClusterStats           // 6 桶，仅治理成员
  latestActivityAt: number | null
  latestActivityNodeId: string | null
  collapsed: boolean
  orphanMemberCount: number       // 父不在本回合树中的成员（显式）
}
```

折叠态建议只显示 **4 个字段**（避免堆料，呼应要求 13）：

`治理 7 · 运行 2 / 终止 1 · 最深 3 层 · 最近活动 12s 前`

- 数量（`memberCount`）
- 状态摘要（`running / blocked / terminated`，只在非零时出现）
- 最大嵌套深度（建议显示**相对**深度，绝对深度作为 hover 增量）
- 最新活动（相对时间）

### 4.4 如何避免与业务树混淆

| 手段 | 说明 |
|---|---|
| 空间分离 | 治理舱固定在画布一侧/底部（样张做法），**不与业务分枝共轨** |
| 形状/色相区分 | 治理用「盾形/六边形 + 冷色」；业务用「立方体 + 暖白」。**当前实现只按 role 上色，形状无差别**（`ClusterTreeIso.tsx:67-89,641-698`） |
| 计数分离 | 上栏同时给 `业务 N（深度 D）` 与 `治理 M（最深 d）`；不得合并成一个「总计」 |
| 交互分离 | 治理舱展开后是**列表/缩进**，不参与业务树布局求解（不挤占业务节点坐标） |
| 文案纪律 | 治理节点不得使用业务动作词（「执行/工具调用」），用「裁决/审查/写契约」 |

---

## 五、全屏 / 标签 / 信息密度（要求 6、10、11、12、13）

### 5.1 现状：全屏与标签策略「不存在」

| 能力 | 现状 | 证据 |
|---|---|---|
| 面板尺寸 | `position: fixed; top:52px; right:16px; width:380px; max-height:min(70vh,640px)` — **写死** | `R/pages/agents/components/ClusterTreeTrigger.tsx:329-338` |
| 舞台高度 | `height = clamp(260, iso.height, 420)` — **写死上限** | `R/pages/agents/components/ClusterTreeIso.tsx:466` |
| 画布最小宽 | `Math.max(iso.width, 380)` — 写死 | `ClusterTreeIso.tsx:467` |
| 布局密度 | `leafGap=40 / depthGap=74 / top=64 / left=36` — 常量，无缩放 | `R/services/subagent/clusterIso.ts:13-19` |
| 缩放/平移 | 无（只有外层 `overflow:auto`） | `ClusterTreeIso.tsx:590-604` |
| 全屏 | 无 Fullscreen API、无 immersive 态 | 全仓 `pages/agents` 仅输入栏/IDE 面板有 fullscreen（`AgentSessionInputbar.tsx:568`），集群树无 |
| 标签 | **恒显示**（`Label` 无条件渲染），无 off/hover/on | `ClusterTreeIso.tsx:247-289` |
| 大 N | `>160` 直接回退「行窗口列表」，只渲染 24 行，显式声明省略数 | `ClusterTreeIso.tsx:32,372,424-455` |

⇒ 要求 6（自适应）、10（全屏）、12（标签策略）在当前实现中**均为未实现**，不是「做得不好」。

### 5.2 建议的 UI 状态（ClusterViewState）

```
type PanelMode   = 'normal' | 'immersive' | 'fullscreen'
type LabelMode   = 'off' | 'hover' | 'on'
type TurnView    = 'live' | 'archive' | 'replay'
type FitMode     = 'auto' | 'manual'
type Density     = 'comfortable' | 'compact'
```

联动规则（默认，可显式覆盖）：

| mode | labels 默认 | 画布行为 | 上下栏 |
|---|---|---|---|
| `normal`（380px 停靠） | `hover` | 自动 fit，节点最小 12px，超密度自动聚合 | 精简单行：回合 + 规模 + 状态 |
| `immersive`（面板内放大，非 OS 全屏） | `hover`（选中节点常显） | fit + 可 zoom/pan | 完整信息条 |
| `fullscreen`（OS Fullscreen API） | `on` | fit + zoom/pan + 聚焦 | 全量上下栏 + 详情抽屉 |

不变量：
- 进入/退出 fullscreen **不得**改变 `turnView` 与 `selectedTurnKey`（V3 样张：从归档进全屏先回当前回合，是特例需显式规则，见 `v3-orbit/NOTES.md:159`）；
- `labels` 可被用户覆盖，但覆盖只在当前 mode 内生效；
- 任何 view state **不写回数据层**（纯呈现）；
- resize / 节点集变化时 `FitMode=auto` 必须重算（`ResizeObserver`）。

### 5.3 上下栏信息层级（先回答「只盯树时关心什么」）

**用户只看集群树时，按顺序关心 5 件事**：

1. **现在这一回合在干什么 / 有没有卡住**（状态、运行数、阻塞数）
2. **规模**（节点数、深度、宽度）
3. **跑了多久 / 还要多久**（回合耗时、最老运行节点时长）
4. **治理有没有动作**（治理数量、是否有仲裁/终止）
5. **我刚点的/最该看的那个节点**（焦点节点的状态、耗时、最后动作）

**上栏（必须含真实信息）**：

```
回合 #187 · 2026-10-22 03:41 · 「修复 f27 集群树终止语义…」
运行 3 / 阻塞 1 / 完成 5 / 终止 1 / 共 12 · 深 4 · 宽 6 · 已 3m12s
治理 7（GN-004 ×3 · Homura ×2 · Geass ×2）· 仲裁中 1
焦点：C2「写入治理锚点」· 运行 42s · 工具 6 次 · 最后：write .anchors/…
```

**下栏（hover/选中时补充）**：

```
C2 · role=worker · 起始 03:42:10 · 运行 42s · 工具 6 · 最后命令 write …
父：C「修复终止回执」 · 本回合第 3 个委派 · 无阻塞
```

**反例（现存，必须删）**：

| 文案 | 位置 | 为什么零信息 |
|---|---|---|
| `求解器 = 主会话根 · {N} 子代理` | `ClusterTreeIso.tsx:494` | 没有本回合状态/规模/时长/焦点；「求解器」是命名不是信息 |
| `SOLVER FIELD · 主会话根 / 等轴测` | `ClusterTreeIso.tsx:461` | 描述画法而非状态 |
| `左→右 层级 · 上→下 先序 · 方块 状态` | `ClusterTreeIso.tsx:462` | 恒真图例；按需（首次/帮助）出现即可 |
| `主会话 · 求解器`（title/aria） | `ClusterTreeIso.tsx:233-234` | 应显示「主会话 · 回合 #187 · 运行 3」 |

### 5.4 信息密度的两条硬约束

1. **每屏只允许一层「摘要 + 一层增量」**：上栏摘要恒在；hover/选中增量出现，且不超过 3 行。
2. **统计行只呈现完整的桶**：现在只显示 `running/completed/terminated/total` 4 项，而 VM 已算出 `blocked/requested/unknown`（`ClusterTreeIso.tsx:43-50,346-362`）——「阻塞/排队/未知」被隐藏，等于**隐藏了最需要人介入的状态**。必须补齐（全屏全显；小窗可折叠为「+2 阻塞」）。

---

## 六、当前实现与人类要求的冲突清单

### 6.1 P0（原则性 / 语义错误，必须先修再谈视觉）

| # | 冲突 | 证据 | 性质 |
|---|---|---|---|
| P0-1 | **「刚启动=已完成」是视觉编码缺陷**：`Cube` 收到的是**原始状态**（`data-iso-state={state}`，取值 `requested/spawning/running/blocked/settling/succeeded/failed/cancelled/unknown`），但 CSS 只写了 `running / terminated / blocked / unknown`。`terminated` 是**桶名不是状态名**，永不命中 ⇒ **`failed/cancelled` 也渲染成实心暖白**；`spawning/settling/requested/succeeded` 同样落默认填充 ⇒ 与图例「实心=已完成」同形。**A+C 批只修好了数据桶**（`checklist.md:154,159`），立方体仍不会变红：终止节点的 `state='failed'`，而 CSS 写的是 `[data-iso-state='terminated']` | `ClusterTreeIso.tsx:67-89`（`:71` 写入原始状态）、`:641-698`（`:647-664` 默认填充；`:657` running；`:665` `terminated`；`:674` blocked；`:683` unknown）、`:34-41`（`running` 与 `completed` 同色）、`:566-588`（图例混用 `completed/terminated` 桶名） | 产品缺陷（视觉语义，**比单纯缺状态更严重：终止态也不红**） |
| P0-2 | 测试只断言 `data-cluster-bucket`/`data-cluster-state`，**从不验证视觉编码**；`spawning/requested/settling/failed` 从未被渲染断言 | `R/pages/agents/components/__tests__/ClusterTreePanel.f27b1.test.tsx:39-42,101-106`（STATES 只含 running/succeeded/failed，断言只读 data-*） | 测试覆盖缺陷（要求 5 的第二半；这正是「过饱和测试却漏掉产品缺陷」的机制） |
| P0-3 | **无回合边界**：树 = 会话全生命周期子代理；`block.messageId`（现成回合键）被丢弃；`listChildSessions` 不返回 `created_at` | §1.1 全部证据 | 产品缺陷（架构缺失） |
| P0-4 | **上限 64 静默截断**：BFS 到 64 直接停，无提示；树/统计都当完整 | `R/hooks/agents/useChildSessions.ts:27,37-56` | 产品缺陷 |
| P0-5 | **终止理由作为父会话 user message**（自动兜底） | `f34_eureka_guard.py:709-730,787-789`；`f34_hang_guard.py:1910-1926,967-984` | 产品缺陷（违反要求 7） |
| P0-6 | **树内「留言」= 父会话 prompt 注入**，且与终止同框提交 | `ClusterTreeIso.tsx:158-200`（`:175`）、`EurekaAgentService.ts:5056-5065`、`checklist.md:171` | 产品缺陷（违反要求 7） |
| P0-7 | 注入使用默认 `delivery=steer`，可改写正在跑的父回合 | `opencode/packages/protocol/src/groups/session.ts:205-215`；`opencode/AGENTS.md:159`；`EurekaAgentService.ts:5062` | 产品缺陷（违反要求 7「不打断」） |
| P0-8 | **人类终止不可确证**：`interrupted`（非 engine）一律 → `human_aborted`；人类无理由终止与引擎/父打断不可区分 | `u0_task_subagent_synthesizer.py:179-186`；`cancel-reason.ts:7-26`；`run-state.ts:151-159`；`handlers/session.ts:246-250` | 产品缺陷（违反要求 3） |
| P0-9 | **治理聚合未实现**，且 VM 丢掉 `governance_type` | `clusterTree.ts:63-75`；`ClusterTreeTrigger.tsx:225-232`；`ClusterTreeIso.tsx:473-489` | 产品缺陷（违反要求 8） |
| P0-10 | **无全屏 / 无自适应 / 无 zoom·pan·fit**：面板 380px 写死、布局常量写死、舞台高度写死 | `ClusterTreeTrigger.tsx:329-338`；`clusterIso.ts:13-19`；`ClusterTreeIso.tsx:466-467,590-604` | 产品缺陷（违反要求 6、10） |

### 6.2 P1（实现缺陷 / 信息设计错误）

| # | 冲突 | 证据 | 性质 |
|---|---|---|---|
| P1-1 | 「呼吸态」计数取**全局注册表**（跨会话、跨回合），不是当前树 | `ClusterTreeTrigger.tsx:177-183` | 产品缺陷 |
| P1-2 | 子会话无 `parent_session_id` 时**静默挂根**，破坏 I3.4「无孤儿」与「孤儿碎片显式」纪律 | `ClusterTreeTrigger.tsx:227` vs `clusterTree.ts:158-160` | 产品缺陷（一致性） |
| P1-3 | block-only / 未归属委派被 `filter(childSessionId !== '')` **静默丢弃** | `ClusterTreeTrigger.tsx:224` | 产品缺陷 |
| P1-4 | 上/下栏零信息文案（人类点名） | `ClusterTreeIso.tsx:459-463,493-498` | 产品缺陷（要求 11） |
| P1-5 | 标签恒显示，无 off/hover/on；全屏增量信息不存在 | `ClusterTreeIso.tsx:247-289` | 产品缺陷（要求 12） |
| P1-6 | 统计只在 7 桶中显示 4 桶，隐藏 `blocked/requested/unknown` | `ClusterTreeIso.tsx:43-50,346-362` | 产品缺陷（要求 13） |
| P1-7 | 大 N（>160）退化为「行列表 + 24 行窗口」，与「全屏看整棵集群的呼吸状态」相悖 | `ClusterTreeIso.tsx:32,372,424-455` | 产品缺陷（要求 6、10） |
| P1-8 | 状态色只有 5 个图例 / 9 态；`running` 与 `completed` 同色 | `ClusterTreeIso.tsx:34-41,566-588` | 产品缺陷（要求 5 邻域） |
| P1-9 | 根会话「起搏」用 user prompt 注入 | `f34_eureka_guard.py:898-912` | 产品缺陷（同要求 7 纪律） |
| P1-10 | 样张与实现的终态词表不一致：样张用 `cancelled + human_aborted`，实现落 `failed(human_aborted)` | `v3-orbit/NOTES.md:141` vs `EurekaAgentService.ts:4901-4909` | 契约不一致（需冻结） |

### 6.3 P2（体验 / 结构 / 样张缺口）

| # | 冲突 | 证据 | 性质 |
|---|---|---|---|
| P2-1 | 无「收起为呼吸态」与「全屏」两级；只有面板内 `收起`（隐藏舞台，标题/统计仍在） | `ClusterTreeIso.tsx:465,493-498` | 交互缺口 |
| P2-2 | 无回合切换 / 归档总览 / 历史回放 | §1 | 产品缺陷（P0-3 的表现层部分） |
| P2-3 | 节点 hover 无「运行时长 / 工具调用量 / 最后命令」增量 | `ClusterTreeIso.tsx:263-275`（只有状态 + depth） | 要求 12 未落地 |
| P2-4 | 大场景标签碰撞兜底为「向下找 24 行」，可能压到别的标签/节点；样张也承认 large 只显示 75/90 | `clusterIso.ts:142-157`；`v3-orbit/NOTES.md:304` | 实现/样张共有 |
| P2-5 | 样张的治理舱只冻结了「数量 / 状态 / 最深 N 层」，**未定义「最新活动」与相对/绝对深度口径** | `v3-orbit/NOTES.md:130` | 样张缺口（轻度） |
| P2-6 | 样张的回执只是叙事对象（`task_terminated / human_aborted / parent_turn`），**未冻结字段与不变量** | `v3-orbit/NOTES.md:199-206` | 样张缺口（需转契约，见 §7.3） |

### 6.4 判定为「不是缺陷」的事项（避免误伤）

- 根节点不可终止：`ClusterTreeIso.tsx:120`（`node.parentId !== null`）——符合 §5.5 严格祖先 + 「主会话全停走输入栏」。
- 终止只向下级联、不波及祖先：`EurekaAgentService.ts:4447-4450,5192-5230`、`eng_terminate.md:60,92,98`——符合「不得打断父线程」的进程层语义。
- `subagent-terminal` 帧只更新块、不写消息：`subagentTerminal.ts:10-18`——已是要求的正确形态。
- 大 N 显式声明省略数（而不是静默丢）：`ClusterTreeIso.tsx:432-434`——行为本身正确，问题在「回退成列表」这一形态。

---

## 七、建议契约（不实施，仅提案）

> 说明：以下为**渲染层视图模型**提案；`TurnArchiveVM` / `GovernanceGroupVM` / `TerminationReceipt` / `ClusterViewState` 不写入 `public/schema/`，先作为 f27 内部 C1/C4 契约（可选字段，add-only）。只有涉及 **IPC 载荷**（终止理由、turnKey 落库）的部分才需要 s0601。

### 7.1 `TurnArchiveVM`（回合收纳）

```
TurnArchiveVM {
  rootSessionId: string
  turns: TurnSummaryVM[]            // startedAt 降序
  liveTurnKey: string | null
  totalTurns: number
  loadedTurns: number
  olderCount: number                // totalTurns - loadedTurns
  unassignedNodeCount: number
}

TurnSummaryVM {
  turnKey: string                   // `${rootSessionId}#round_<msg>`
  index: number
  startedAt: number
  endedAt: number | null
  promptExcerpt: string             // ≤80
  status: 'live' | 'settled' | 'terminated' | 'interrupted' | 'unknown'
  nodeCount: number
  maxDepth: number
  buckets: ClusterStats
  governance: GovernanceGroupSummaryVM | null
  attribution: 'block' | 'persisted' | 'time-window' | 'unassigned'
}
```

**不变量**

| # | 不变量 |
|---|---|
| T1 | `turnKey` 全局唯一；同一节点恰好一个 `turnKey` |
| T2 | `turns` 严格按 `startedAt` 降序，`liveTurnKey` ≤ 1 个 |
| T3 | `totalTurns = loadedTurns + olderCount`，三者均可见 |
| T4 | 归属为 `spawn` 回合（不可因活动漂移）；当前活动用独立字段表达 |
| T5 | `unassignedNodeCount > 0` 必须可见（禁止静默并入 live 或丢弃） |
| T6 | 历史回合默认不产生节点 DOM（只有 1 条回合条），展开后只读 |

### 7.2 `GovernanceGroupVM`（治理聚合）

```
GovernanceGroupVM {
  id: string                        // `gov:${turnKey}`
  turnKey: string
  memberIds: string[]
  memberCount: number
  families: Array<{ family: 'Geass'|'Homura'|'GN-004'|'unknown'; count: number; state: GovState }>
  maxDepthAbs: number
  maxDepthRel: number
  buckets: ClusterStats
  latestActivityAt: number | null
  latestActivityNodeId: string | null
  collapsed: boolean
  orphanMemberCount: number
  anchors: Array<{ nodeId: string; parentId: string | null }>  // 主树占位锚
}
```

**不变量**

| # | 不变量 |
|---|---|
| G1 | 成员判定唯一口径：`origin === 'governance'`（禁止按 name/标题/role 字面量猜族） |
| G2 | 每个治理节点恰好属于一个 group；`memberCount === memberIds.length` |
| G3 | 聚合不修改 `parentId/depth/children/order`；业务树结构快照前后一致 |
| G4 | `maxDepthRel ≤ maxDepthAbs`；两者必须都可得，展示用 rel、hover 用 abs |
| G5 | 治理节点不计入「业务深度/业务宽度」，但仍计入 `ClusterStats.total` |
| G6 | 组内状态是**派生摘要**，不新增状态源（仍经 `bucketOfState`） |
| G7 | 折叠态字段 ≤ 4 个（数量 / 状态 / 最深 / 最近活动），其余进展开 |

### 7.3 `TerminationReceipt`（终止回执）

```
TerminationReceipt {
  id: string
  sessionId: string                 // 被终止子会话（cherry id）
  turnKey: string                   // spawn 回合
  actor: 'human' | 'guard' | 'parent' | 'engine' | 'unknown'
  cause: 'human_terminated' | 'suspected_hang' | 'timeout' | 'parent_interrupt' | 'cascade' | 'unknown'
  scope: 'node' | 'subtree'
  reasonText: string | null         // null = 明确无理由
  requestedAt: number
  confirmedAt: number | null        // null ⇒ 不得显示「已终止」
  evidence: {
    kind: 'action_receipt' | 'cancel_reason' | 'idle_confirm'
    id: string
    source: string
    at: number
  }
  affectedSessionIds: string[]      // subtree 时随上游终止的下级
  delivery: 'tool_result' | 'block_only'
  parentVisibleToModel: boolean     // 恒 true 仅经 tool_result
  rendererVisibility: 'hidden' | 'badge' | 'drawer'
}
```

**不变量**

| # | 不变量 |
|---|---|
| R1 | `confirmedAt !== null` 才可呈现终态；否则只能 `unknown` |
| R2 | `actor='human'` 必须同时有 `evidence` 与 `confirmedAt`（可复算） |
| R3 | 「无理由」= `reasonText === null`；**禁止**用 `''`/`'interrupted'`/`'human_aborted'` 冒充 |
| R4 | `cause` 只能由 `actor + evidence` 派生；不得从 `state==='failed'` 反推 |
| R5 | 父线程可见性只允许 `tool_result`；**禁止**任何 receipt 走 `prompt` 注入 |
| R6 | receipt 不改变父 turn 的身份与续跑状态（父线程继续） |
| R7 | `affectedSessionIds ⊆ subtree(sessionId)`，`scope='node'` 时为空 |

### 7.4 `ClusterViewState`（纯呈现态）

```
ClusterViewState {
  mode: 'normal' | 'immersive' | 'fullscreen'
  labels: 'off' | 'hover' | 'on'
  turnView: 'live' | 'archive' | 'replay'
  selectedTurnKey: string | null
  focusNodeId: string | null
  zoom: number
  pan: { x: number; y: number }
  fitMode: 'auto' | 'manual'
  density: 'comfortable' | 'compact'
  governanceExpanded: boolean
  archivedExpanded: boolean
  labelOverrides: Record<string, boolean>
}
```

**不变量**

| # | 不变量 |
|---|---|
| V1 | 默认联动：`normal→hover`、`fullscreen→on`；用户覆盖只在当前 mode 生效 |
| V2 | `fitMode='auto'` 时，resize / 节点集变化必须重算 zoom+pan |
| V3 | 进出 fullscreen 保持 `turnView` / `selectedTurnKey` / `focusNodeId` |
| V4 | `turnView='replay'` 时禁止终止/留言/写操作 |
| V5 | view state 不写回数据层；不参与 `buildClusterTree` 输入 |
| V6 | `labels='off'` 时仍必须有可访问名（`aria-label`），不得把信息藏到不可达处 |

### 7.5 契约落位与迁移路径

| 提案 | 落位 | 是否需 s0601 |
|---|---|---|
| `TurnArchiveVM` / `SummaryVM` | f27 C1 扩展（`clusterTree.ts` 内新增纯函数 + 类型） | 否（渲染层内部 VM） |
| `GovernanceGroupVM` | f27 C1 扩展（新增派生纯函数） | 否 |
| `ClusterViewState` | 渲染层组件 state + 可选 localStorage | 否 |
| `TerminationReceipt`（渲染层投影） | f27 C4（`services/subagent/terminationReceipt.ts`） | 否 |
| **父侧显式 human 终止标记** | 需核 `CancelReason.Source` 增加 `'human'`（或 receipt 侧载） | **是**（核基线变更，须人类裁决） |
| **`turn_key` 落库** | `sessions` 表 + `registerChildSession` 载荷 | **是**（s0601 + 迁移） |
| **终止请求携带 `reasonText`** | `public/schema/subagent/subagent_cluster_actions.schema.json` 的 `ClusterTerminateRequest` | **是**（s0601 MINOR） |

> 最小改动路径（推荐）：先做**渲染层三项**（回合归档、治理聚合、view state）+ **拆除两条 user-message 注入**；`turn_key` 落库与核 `source='human'` 作为第二批 s0601 提案。这样可以在不改核的前提下先满足要求 4/8/10/12 与要求 7 的「不注入」部分。

---

## 八、待人类裁决 / 当前不可判定

| # | 事项 | 状态 |
|---|---|---|
| 1 | 核 `CancelReason.Source` 是否允许新增 `'human'`（基线变更） | **H1=A 已裁**：`cancelled` + `cause=human_terminated`；是否需扩 Source 由 R0-3 s0601 判定 |
| 2 | 「人类留言」是否保留 | **H2=E 已裁**：不保留父消息；留言/标签作为原子终止帧字段随终态投影 |
| 3 | `turn_key` 落库 vs 纯渲染派生 | **H3=D 已裁**：不落库、不存 `turnKey`；用 `originInputId` 因果原点 |
| 4 | 治理节点是否在业务树留锚点 | **仍待非 H 设计裁决**（V10.3 G1~G7；H1~H4 已裁） |
| 5 | 终止后父线程「继续」是否有可机判证据 | **当前不可判定**：需一次真实核 + dev 活测，比对父会话 `role=user` 消息数差与 turn 身份是否变化 |
| 6 | 人类终止是否真的会 steer 父回合 | **当前不可判定（语义推断强）**：`delivery` 默认 steer 是契约事实，但实际是否在同一父 drain 内被 promote，取决于父是否 busy；需活测取证 |

---

## 九、审计方法说明（可复算）

1. 静态阅读：人类裁决档、f27/f34 spec·checklist·note、渲染层五个目标文件、主进程动作链、核 task/cancel-reason/run-state。
2. 交叉核对：代码注释与 spec 的「真机通过」记录 vs 代码实际实现（发现 F4 的「通过」判据本身就是被人类否决的形态）。
3. 未执行：未启动 dev、未跑测试、未写入任何受保护路径。凡需运行期确认者已标「当前不可判定」。
4. 证据优先级：运行期事实 > 代码 > 注释 > spec 叙述；本审计中所有「现状」结论均落到代码行。
