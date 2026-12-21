# f27 R9 调研 P2：同一 session 跨回合复用与集群树回合归属（只读）

> 调研叶：f27 R9 P2（只读）
> 日期：2026-10-27
> 范围：只读代码 / 只读 sqlite / 只读日志 / 只读 renderer IndexedDB 字节扫描
> 纪律声明：本轮未改任何代码、未改 `public/`、未改配置、未重启 dev/核/桥、未发起 live 注入。
> 关联锚点：`20261027_模块0_W1beta_预委派与集群树反馈.md` §二、`TREE_STATE_TRACE.md` §3.2、f27 spec I10 / checklist H3 证据口径 / tasks R9-3。

---

## 0. 结论先行

1. **“重新拉起同一 session”在系统中不是单一形态，而是两条路径并存（选项 c）**：
   - task 工具带 `task_id` ⇒ 内核 `sessions.get(task_id)`，**复用同一 child session（同一 `ses_*` id）**，不新建会话；
   - task 工具不带 `task_id` ⇒ `sessions.create(...)`，**新建 child**。
   - 人类实测的“上一回合同一个 session”属于前者，已有真实样本（§4）。

2. **复用不会新增 cherry DB 行，也不会改 `created_at` / `parent_session_id`**：
   - `registerChildSession` 以 `agent_session_id` 幂等查重，命中即返回既有 cherry id（`SessionService.ts:743-780`）；
   - 仅当既有行 `parent_session_id === null` 时才补锚 + 更新 `updated_at`（`:758-774`）；
   - 镜像登记 `registerKernelMirrorSession` 同样幂等短路，不改 `created_at`（`SessionService.ts:907-967`；事件侧 `EurekaAgentService.ts:6252-6253`）。
   - **真实样本中复用后 `updated_at` 与 `created_at` 完全相同**（§4，child A/B/C/D）。

3. **SUBAGENT block 也不会在“新回合”新建**：
   - 桥侧 task 合成器只在 `session.created` 首见时合成 `subagent-start`；`_started` / `_finished` 双短路，task_id resume 无 `session.created`（`u0_task_subagent_synthesizer.py:222-252`，`:31-32` 明写 resume 场景）；
   - 渲染层即便收到重复 start，也按 `childSessionId` 幂等 skip create（`subagentCallbacks.ts:869-925`）；
   - 实测 renderer Dexie：child A/B 的 block 行 **messageId 始终是同一条 turn-1 assistant 消息 UUID**，只有 `status` 变化（§4.3）。

4. **当前回合过滤的失败机制**：turn 归属只用 cherry DB `created_at`（`ClusterTreeTrigger.tsx:790-798`）。旧回合 child 的 `created_at` 早于新回合边界 ⇒ 被归入**旧回合 history**，不进 `currentChildIds`；`currentWindowKnown=true` 时只保留 `currentChildIds` ⇒ **新回合树里完全看不到**（`ClusterTreeTrigger.tsx:800-812`；`dist/index.js:1287-1335`）。
   - 真实样本 turn 2 **没有任何新建 child** ⇒ `currentChildIds=[]` ⇒ 当前树只剩根节点，与人类“无法显示”一致。

5. **“两处同 id 完整显示”不是纯 UI 改动**：`buildTurnArchive` 对“当前回合 × 历史回合”“历史 × 历史”的节点 id 交集做 **fail-loud 抛错**（`test_reports/f27/r8/p/recovered/turnArchive.ts__be4d1b6ede89:231-247`；调用点 `ClusterTreeArchive.tsx:466-474`）。同 id 进两个回合会直接打爆归档面板。checklist 的 H3 验收“跨原点 id 交集 0”（`checklist.md:10`）与此同源。

6. **与 H3=D 一致的推荐方向 = “创建 origin 不变 + usage 投影”**：
   - 节点因果原点仍是 spawn origin（H3=D），旧回合保留原节点；
   - 新回合以**复用实例 / 复用边**显示同一 session（实例 id 与真实 session id 分离）；
   - 不推荐“归属迁到最近使用”（覆盖因果原点）与“同一 id 两处”（破坏分组不变量）。

7. **需要人类裁决的语义点**见 §6；**不可判定项**见 §7。

---

## 1. “重新拉起同一 session”到底是 a / b / c？

### 1.1 内核 task 工具：task_id 即“续接同一 session”

证据（opencode 核源码）：

| 位置 | 事实 |
|---|---|
| `opencode/packages/opencode/src/tool/task.ts:49-52` | `task_id` 参数说明：“pass a prior task_id and the task will continue **the same subagent session** as before instead of creating a fresh one” |
| `task.ts:183-185` | `const session = params.task_id ? sessions.get(SessionID.make(params.task_id)) : undefined` |
| `task.ts:202-218` | `const nextSession = session ?? sessions.create({...})` —— 有 task_id 就复用，否则新建 |
| `task.ts:254-268` | `runTask` 的 `ops.prompt({ sessionID: nextSession.id, ... })` —— 往同一个 child session 里追加新一轮 prompt |
| `task.ts:238-249` | 返回 metadata：`parentSessionId = ctx.sessionID`（本次父会话），`sessionId = nextSession.id`（复用的 child） |

补充事实：`task.ts:183-185` **没有校验被 resume 的 session 是否属于当前 parent**。理论上可跨父会话续接；本轮无样本（§7）。

### 1.2 cherry 侧调用路径：不“调用 task”，而是观测内核事件

cherry 不直接执行 task 工具；它通过桥/内核事件流观测：

| 位置 | 事实 |
|---|---|
| `u0_task_subagent_synthesizer.py:12-19` | 桥侧 task 合成器按 **title 签名** ` (@<agent> subagent)` 识别 task 子会话 |
| `:222-252` | 只在 `session.created` / `session.updated` 且首见（`_started` 未命中、`_finished` 未命中）时合成 `subagent-start` |
| `:235-236` | `child_id in self._started or self._finished.contains(parent_id, child_id)` ⇒ 直接返回（resume 无新 `session.created`，且已 finish 的 child 被排除） |
| `:31-32` | 头注明写“task_id resume 场景 ref 确定性保证渲染层块配对不重复” |
| `EurekaAgentService.ts:1755-1855` | 主进程消费 `subagent-start` → `registerChildSession` → emit 帧 → 建 child 流转发 |
| `SessionService.ts:743-780` | 登记幂等：按 `agent_session_id` 查重，命中返回既有 cherryId |

结论：**a) 与 b) 都存在**。带 `task_id` = a（复用同一 child id）；不带 = b（新 child）。人类实测是 a。

---

## 2. 复用同一 child id 时，DB / block 发生什么？

### 2.1 cherry `sessions` 表

| 字段 | 复用时的行为 | 证据 |
|---|---|---|
| 新增行 | **否**。唯一键（`agent_session_id`）查重命中直接返回 | `SessionService.ts:747-780` |
| `created_at` | **不变**（保留首次登记时刻；task 行 ≈ T3，镜像行 = 镜像回填时刻） | `SessionService.ts:797-844`（insert 时一次性写入） |
| `parent_session_id` | **不变**。仅当既有行为 `NULL` 时补锚；不会因新回合/新父而改父 | `SessionService.ts:758-774` |
| `updated_at` | 通常**不变**；仅在镜像补锚/幂等补锚路径被更新 | `SessionService.ts:758-774`、`:949-956` |
| `configuration.dispatchedAt` | 首次登记时写入，复用不更新 | `SessionService.ts:833-839` |

镜像登记路径（核 `session.created` 镜像，D1）同样只 insert 一次：`EurekaAgentService.ts:6239-6291`，正向缓存 `kernelMirrorRegisteredIds` 在 `:6252-6253` 短路；`SessionService.ts:907-967` 幂等命中不更新 `created_at`。

### 2.2 SUBAGENT block（renderer Dexie）

| 字段 | 复用时的行为 | 证据 |
|---|---|---|
| block 行数 | **不新增**（同 `childSessionId` 确定性键 `blk_subagent_<cherryId>`） | `create.ts:332-334`、`:347-376`；`subagentCallbacks.ts:869-925` |
| `messageId` | **不变**（仍指向首次创建时的 turn-1 assistant 消息） | 实测 §4.3 |
| `createdAt` | **不变**（首次建块时刻，≈ T1） | `create.ts:357`；实测 §4.3 |
| `updatedAt` / `status` | 可变（reopen / finish / restored 重放会改状态） | `subagentCallbacks.ts:539-555`、`:914-924` |

**关键结论**：`block.createdAt` **不能**代表“本次使用时间”；它只是首次委派时间。

### 2.3 现有 `registerChildSession` 是否幂等

是。三层保护：
1. 显式按 `agent_session_id` 查重（`SessionService.ts:747-751`）；
2. 幂等命中后只在缺父锚时补锚（`:758-774`）；
3. 并发唯一冲突兜底重查返回既有 id（`:845-866`）。

---

## 3. 当前回合过滤逐行解释

### 3.1 输入构造

`ClusterTreeTrigger.tsx:789-798`：

```
turnPlan = planTurnTimeline(
  rootTurn.boundaries,                       // 根会话“非续接 user 消息”边界
  delegatedSessions
    .filter(childSessionId 非空)
    .map(entry => ({ id, createdAt: entry.child?.created_at ?? null }))
)
```

- **只取 DB 行 `created_at`**；block-only 条目 `child=null` ⇒ `createdAt=null`（`:796`）。
- `delegatedSessions` 来自 `useDelegatedSessions`：DB 直接子（BFS 子树）∪ 当前 topic 的 SUBAGENT 块，按 `childSessionId` 去重，DB 行优先（`useDelegatedSessions.ts:46-94`）。
- SUBAGENT 块取自**整个 topic 的所有消息**，不只当前回合（`useDelegatedSubagentBlocks.ts:18-33`）；因此旧回合块一直在 `delegatedSessions` 里，只是被下面的回合过滤挡掉。

### 3.2 `planTurnTimeline` 分支表

源码：`modules/模块12_集群树可视化/src/domain/turnTimeline.ts`（当前为 shim）→ 实现 `dist/index.js:1287-1335`；可读来源见 `test_reports/f27/r8/p/recovered/`。

| 分支 | 条件 | 输出集合 | dist 行 |
|---|---|---|---|
| 边界预处理 | 过滤空 `originInputId`；`r = 最后一个边界索引` | `n`, `r` | `1288` |
| `currentWindowKnown` | 最后一个边界的 `startedAt` 可解析 | `a = true/false` | `1288` |
| `unassigned`（c） | `createdAt` 为空 **或** 无任何边界（`r < 0`） | `unassignedChildIds` | `1294-1296` |
| `beforeFirstBoundary`（l） | 找不到“任一 `startedAt <= createdAt` 的边界”（即早于首个边界） | `beforeFirstBoundaryIds` | `1298-1306` |
| 不可归属（c） | 归属边界之后仍存在 `startedAt` 为空的边界（时间线不完整） | `unassignedChildIds` | `1307-1315` |
| 当前回合（s） | 归属边界 == 最后一个边界（`a === r`） | `currentChildIds` | `1316` |
| 历史回合 | 归属边界 < 最后一个边界 | `history[a].childIds` | `1316` |
| 窗口未知 | `currentWindowKnown=false` | `currentChildIds=[]` | `1329-1330` |

`currentTreeChildIdSet(turnPlan)` = `new Set(currentChildIds)`（`dist/index.js:1335`）。

### 3.3 当前树过滤

`ClusterTreeTrigger.tsx:800-812`：

```
allowedChildKey = currentWindowKnown ? currentChildIds.sort().join('\0') : '*'
scopedDelegatedSessions = delegatedSessions.filter(entry => {
  if (childSessionId 为空) return true          // 无 id 条目保留（未归属占位）
  return allowed.has(childSessionId)            // 有 id 条目必须在 currentChildIds 里
})
```

- `currentWindowKnown=true` 时，**只有当前回合子节点**能进树；
- `currentWindowKnown=false`（最后边界 `startedAt` 不可解析）时 `allowedChildKey='*'`，不过滤（诚实回退）。

### 3.4 “旧回合 child 在新回合使用”落入哪个分支

**落入“历史回合”分支（`history[a].childIds`），不是当前回合。**

原因：`createdAt` 是旧回合的 DB 创建时刻，`createdAt < 新回合边界` ⇒ 归属边界索引 `a < r` ⇒ `o[a].push(id)`。随后被 `:807-811` 过滤掉。

两个相邻边界情形：

| 情形 | 分支 | 当前树是否可见 |
|---|---|---|
| 旧 created_at，新回合复用 | `history[旧回合].childIds` | 否（历史态） |
| block-only（DB 行尚未 reload，createdAt=null） | `unassignedChildIds` | 否（`currentWindowKnown=true` 时被过滤） |
| createdAt 早于首个边界 | `beforeFirstBoundaryIds` | 否 |
| 最后边界 `startedAt` 不可解析 | `currentWindowKnown=false`，`allowedChildKey='*'` | 是（不过滤） |

### 3.5 工时（HUD）也会随之失真

`ClusterTreeTrigger.tsx:832-858`：

- `currentChildIds` 决定当前回合参与工时的子节点；
- 子节点起点取 `entry.child?.created_at ?? entry.block?.createdAt`（`:847`）；
- 若把“复用 child”塞进当前回合，工时会把**上次创建→现在**整段算进来（虚高），因为缺少“本次使用起点”。

结论：任何“把复用 child 放进当前回合”的方案，必须同时定义**本次使用的起点/终点**，否则 HUD 工时错误。

---

## 4. 真实取证（只读 sqlite / Dexie 字节扫描）

### 4.1 环境与数据源

| 源 | 路径 | 读取方式 |
|---|---|---|
| cherry 主库（live dev） | `C:\Users\jopsa\AppData\Roaming\EurekaAgentDev\Data\agents.db` | `sqlite3` `mode=ro` |
| 核真相库 | `C:\Users\jopsa\.local\share\opencode\opencode-dev.db` | `sqlite3` `mode=ro` |
| renderer block 库 | `...\EurekaAgentDev\IndexedDB\http_127.0.0.1_5173.indexeddb.leveldb\*` | 二进制只读扫描（LevelDB log） |
| 桥日志 | `modules/模块0_核适配层/data/logs/bridge.log` | 只读检索 |

### 4.2 核心样本：2026-10-26 人类实测会话（正是“复用同一个 subagent”）

根会话：
- cherry `session_1793029373660_buw2s3q1n`（`created_at 2026-10-26T15:42:53.660Z`）
- 核 `ses_e871de983ffejHezxTnZltQJKK`

根 user 回合边界（核 `message` 表）：

| 回合 | user message | 时间 |
|---|---|---|
| turn 1 | `msg_178e21726001vR12n3NlqogWVq` | 2026-10-26T15:44:05.414Z |
| turn 2 | `msg_178e75fc8001y36cGxnfqdBsPP`（文本：“终止，我要继续用同一个subagent”） | 2026-10-26T15:49:51.688Z |
| turn 3 | `msg_178fe393c0017QHLOb1A8AZM6C` | 2026-10-26T16:14:49.148Z |
| （turn 4 为 `[治理回传]`，`selectRootTurnBoundaries` 跳过，不构成新回合） | `msg_178ff0c78001...` | 2026-10-26T16:15:43.224Z |

turn 1 / turn 2 的 task 工具 part（核 `part` 表）：

| 回合 | assistant message | task part | 工具输入 `task_id` | `metadata.sessionId` |
|---|---|---|---|---|
| turn 1 | `msg_178e2177e001TPr8G8gJG4Au48` | 6 个 task part | 均 `None`（新建） | 6 个 child（含 A/B） |
| turn 2 | `msg_178e7604a0016r2B1I0Y01nade` | `prt_178e7a857001...` | **`ses_e871d8e65ffelccUuFGQrSVxqi`**（child A） | 同左 |
| turn 2 | 同左 | `prt_178e7ab8b001...` | **`ses_e871d8714ffez6WEBnyDItSeMH`**（child B） | 同左 |

> 计数注记：turn 1 内还有第二条 assistant 消息（`msg_178e6c7e4001...`，15:49:12.804），它创建了第 7 个直接子 `session_1793029777316_h2ux7r4ao`（created_at 15:49:37.316）；该 child 仍属 turn 1（早于 turn 2 边界 15:49:51.688），不影响“turn 2 新建 child = 0”的结论。

对应 child 的核会话证据：

| child | 核 `session.time_created` | child 自己的 user 消息（证明被再次 prompt） | cherry 行 `created_at` | cherry 行 `updated_at` |
|---|---|---|---|---|
| A `ses_e871d8e65ffelccUuFGQrSVxqi` | 2026-10-26T15:44:28.570Z | 15:44:28.599Z；**15:50:11.069Z（第二次）** | 2026-10-26T15:44:28.634Z | **同 created_at** |
| B `ses_e871d8714ffez6WEBnyDItSeMH` | 2026-10-26T15:44:30.444Z | 15:44:30.469Z；**15:50:12.923Z（第二次）** | 2026-10-26T15:44:30.538Z | **同 created_at** |
| C（B 的孙）`ses_e871b7dadffeAUop71g1eL9qxD` | 2026-10-26T15:46:43.923Z | 15:46:43.933Z；**15:50:24.089Z（第二次）** | 2026-10-26T15:46:44.133Z | **同 created_at** |
| D（B 的孙）`ses_e871ce731ffemHbdx8Fo4paxNV` | 2026-10-26T15:45:11.374Z | 15:45:11.383Z；**15:50:24.595Z（第二次）** | 2026-10-26T15:45:11.534Z | **同 created_at** |

> 时间锚注记：核 `part.time_created` 是 part 行写入/更新时刻，不一定是 task 调用发出的墙钟时刻（C/D 的 resume part 行时间 15:50:33 晚于 child 第二次 user 消息 15:50:24）。做 usage 时间锚时，应优先取**父 assistant 消息时间**或**child 新 user 消息时间**，不要直接用 `part.time_created`。

**turn 2 的新建 child = 0**。根直接子按 `created_at` 排序，15:49:51.688 之后没有任何新行（下一行是 16:15:06 的 GN-004）。因此 turn 2 的 `currentChildIds = []`，`allowedChildKey = ''`，当前树只剩根。

### 4.3 renderer block 证据（Dexie LevelDB 字节扫描）

扫描 `IndexedDB/http_127.0.0.1_5173.indexeddb.leveldb/000011.log`：

| block key | 出现次数 | 不同 `messageId` 集合 | 观察到的 status 序列 |
|---|---|---|---|
| `blk_subagent_session_1793029468634_ows24k5la`（child A） | 7 | **仅 1 个**：`e538e169-2eb5-475d-8d4b-ec85df7b6560` | writing → done → writing → writing → done → failed → writing |
| `blk_subagent_session_1793029470538_4llynzg81`（child B） | 5 | **仅 1 个**：`e538e169-2eb5-475d-8d4b-ec85df7b6560` | writing → done → writing → done → done |
| `blk_subagent_session_1793029511534_b6m87q2ab`（leaf D） | 1 | `round_msg_178e27ad5001OSvCGe3BMCx6MG`（B 自己的 topic） | unknown |

> id 空间注记：block id 用 **cherry child id**（`session_...`）；同一条 block 的 `ref` 才是核 id（`task_ses_e871...`）。上表 key 与 `messageId` 都是 cherry/renderer id 空间，不要与核 `ses_*` / `msg_*` 混用。

解读：
- child A/B 的 block **始终挂在 turn-1 的 assistant 消息 UUID** 上，从未移动到 turn-2 的消息；
- 只有 `status` 被 reopen/finish 改写（这里是 restored 重放 + 二次运行的复合结果）；
- 因此“复用”在块层没有留下“新回合使用”的结构痕迹。

> 该扫描为只读字节匹配，不修改 LevelDB；`messageId` 是 renderer 的 assistant 消息 UUID（与核 `msg_*` 不同 id 空间）。

### 4.4 其他真实跨回合样本（历史）

核 `part` 表中 `tool="task"` 且 `state.input.task_id` 非空（真正的 resume）共 **13** 个 part；按 child 聚合后，**同一 child 出现在 >1 个父 message 的共 11 个**，其中**跨根回合**的样本：

| child（核 id） | 父核会话 | 第一次使用 | 第二次使用 | 跨回合？ |
|---|---|---|---|---|
| `ses_ecea36d4bffei28vhlDL3RxBUg`（f4cd-A） | `ses_ecea39366ffe0nre1ggu3REQQh` | turn 1（2026-10-12 18:25） | turn 2（2026-10-13 03:40，`task_id` resume） | 是 |
| `ses_ecea364d2ffeG4WiilXWVy51iB`（f4cd-B） | 同上 | 同上 | 同上 | 是 |
| `ses_ecea34ddbffeCeglTBJtuBTzIo`（f4cd-A1） | `ses_ecea36d4...` | 2026-10-12 18:25 | 2026-10-13 03:40（resume） | 是 |
| `ses_ecea34a8dffeVn12H0VqrO8Ws2`（f4cd-A2） | 同上 | 同上 | 同上 | 是 |
| `ses_ecea348e7ffejkeE5eyGQ6cQCf`（f4cd-B1） | `ses_ecea364d...` | 同上 | 同上 | 是 |
| `ses_ecea34594ffem5aLAmnmKPSHna`（f4cd-B2） | 同上 | 同上 | 同上 | 是 |
| `ses_ed15329e8ffeh1YTXNdGR0drl7` | `ses_ed155b24...` | 2026-10-12 05:53 | 05:57 两次（**同一回合内**） | 否 |
| `ses_e8c52a312ffelM2VeBVicotW6T` | `ses_e8c53836...` | 2026-10-25 15:27 | 15:30（**同一回合内**） | 否 |

**f4cd 样本的重要副作用（数据源可靠性）**：
- f4cd 的 cherry 行是 **mirror 回填行**（`configuration.kind="delegation-child"`, `mirror:true`），其 `created_at` 为 **2026-10-19T13:59:43Z**，而核 `session.time_created` 是 **2026-10-12T18:25:12Z**——相差约 7 天。
- 说明：**cherry `created_at` 是“cherry 行创建时刻”，不保证等于核会话出生时刻（T2）**。对 live `subagent-start` 登记行，二者仅差 ~60ms（样本 A：28.634 vs 28.570）；对镜像回填行，可能差数天。
- 这直接影响“用 `created_at` 反推 turn 归属”的 H3=D 实现可靠性（详见 §7-1）。

### 4.5 结论

- 跨回合复用是**真实存在且有样本**的（2026-10-26 人类实测 + 2026-10-12/13 f4cd）。
- 复用后 cherry DB 的 `created_at` / `updated_at` 不变（live 行）。
- 复用后 renderer SUBAGENT block 的 `messageId` / `createdAt` 不变。
- 因此“新回合使用”这一事实**目前在数据层没有任何持久痕迹**，只能从**父会话的 task 工具 part（`task_id`）**或**child 自己被再次 prompt 的 user 消息**反推。

---

## 5. 显示语义选项（与 H3=D 一致）

> H3=D（`spec.md:56` / `note.md:53`）：不存 `turnKey`；`originInputId` = 根人类输入，spawn 继承、后代继承；UI 回合只是按 originInputId 的分组投影；缺失显式 `unassigned`。
>
> 现有硬约束：`buildTurnArchive` 要求“跨原点节点 id 交集 = 0”，否则抛 `TurnArchiveError`（`recovered/turnArchive.ts__be4d1b6ede89:231-247`；`checklist.md:10`）。

### 选项 A（推荐）：创建 origin 保留 + “复用实例/复用边”投影

**语义**：同一 child 的因果 origin 永远是首次 spawn 的回合；旧回合保留原节点。新回合出现一个“复用实例”（视图层节点，instanceId 与真实 sessionId 分离）或一条“复用边”，表示“本回合使用了该 session”。详情卡同时显示“创建回合”和“本次使用回合”。

**数据需要**：
- 新增 usage 记录：`{ childSessionId, usageOriginInputId, usedAt, source(taskIdToolPart|childUserMessage|u0Event), parentSessionId }`；
- 节点 VM 增补（renderer 内部 C1，非 public schema）：
  - `instanceId`（视图唯一，如 `reuse:<usageOrigin>:<childSessionId>`）；
  - `sessionId`（真实 session，用于导航/详情/状态）；
  - `originInputId`（创建 origin，H3=D 权威）；
  - `usageOriginInputId` / `usedAt`（投影用，可空）。

**是否需要改 public schema / s0601**：
- **不需要 s0601**，若 usage 由现有核 task part（`input.task_id`）或 child user message 派生、且不持久化新的 eureka 实体；
- **需要 s0601**，若决定新增“eureka 自有持久 usage 实体 / 新 subagent-use 帧契约”并落 `public/schema/`（`subagent_tree.schema.json` 节点 id 语义为 sessionId 全局唯一，见 `public/schema/subagent/subagent_tree.schema.json:30-34`；实例 id 只能停留在 renderer C1，不能直接改写该契约）。

**代码插入点**：
| 层 | 位置 | 改动性质 |
|---|---|---|
| usage 采集（renderer，最小） | 新 hook（如 `useDelegatedUsages`）扫描当前 topic 的 Tool block：`toolName==='task'` 且 `arguments.task_id` 非空 | 只读派生；无主进程改动 |
| usage 采集（嵌套覆盖，增强） | U0 桥 `u0_task_subagent_synthesizer.py` 或 relay：对“已 finish child 再次 busy / 再次出现 user prompt”产 `subagent-use` 帧 | 主进程/桥改动（需 U0 owner 协同，f27 视觉叶不得直接改 `modules/模块0`，spec I1） |
| 回合计划 | `ClusterTreeTrigger.tsx:789-798` | `planTurnTimeline` 增加 usage 输入，输出 `currentUsageInstances` / 每回合 usage 列表 |
| 当前树过滤 | `ClusterTreeTrigger.tsx:800-812` | 保留 `currentChildIds` + `currentUsageInstances`（两类分开） |
| 节点构建 | `ClusterTreeTrigger.tsx:556-581`（`buildHostClusterTree`） | 传入 `usageInstances`；节点带 `instanceId/sessionId/originInputId/usageOriginInputId` |
| 状态/详情/导航查表 | `ClusterTreeTrigger.tsx:814-819`、`597-638`、`904-928`、`:966-987` | 统一按 `sessionId` 解析（不能拿 instanceId 当 key） |
| 历史快照 | `ClusterTreeTrigger.tsx:933-958` | 历史回合快照也包含该回合的 usage 实例 |
| 归档 | `ClusterTreeArchive.tsx:454-474`、`490-496` | `buildTurnArchive` 的 `nodeIds` 用实例 id；因果关系仍用 `originInputId` |
| 工时/HUD | `ClusterTreeTrigger.tsx:832-858`、`:860-870` | 当前回合工时用 usage 起点（本回合 task call 时间）而非 child `created_at`；增加“复用 N”可选计数 |

**对现有过滤/归档/HUD 的影响**：
- 过滤：旧逻辑不变（`currentChildIds` 仍只代表“本回合新建”）；新增 usage 实例单独加入，不混入 `currentChildIds`；
- 归档：实例 id 与真实 id 不同 ⇒ **交集仍为 0**，不触发 `TurnArchiveError`；旧回合记录不变；
- HUD：需要“本次使用工时”口径；若不做，复用实例的工时应显示为 null（不估算），而不是拿旧 created_at 硬算。

**测试判据**：
1. 同一 child 的 `created_at` 在旧回合 → 旧回合快照包含它；新回合 usage 实例包含它（instanceId 不同、sessionId 相同）；
2. `buildTurnArchive` 不抛错（跨回合真实 id 交集 0；实例 id 不在因果组内）；
3. 点击复用实例的“跳转会话”打开同一真实 `ses_*`；
4. 旧回合工时不变；新回合工时 = usage 区间或 null（不得等于旧 created_at 起算）；
5. 浏览器/DOM：两个回合缩略图都能看到同一 session（不同实例 id）；
6. 回归：无复用时与现行行为逐项一致（A10/B5 不退化）。

**与 H3=D 一致性**：**强**。因果原点不变；usage 是显式投影；缺 usage 证据时显式 `unassigned`/不显示，不伪造。

---

### 选项 B：归属 = 最近使用 origin（把节点迁到新回合）

**语义**：节点只出现在“最近一次使用”的回合；旧回合历史中它消失。

**数据需要**：每 child 的 `lastUsedAt` / `lastUsageOriginInputId`（可由 task part 或 child user message 派生）。

**代码插入点**：
- `ClusterTreeTrigger.tsx:789-798`：`createdAt` 改为 `lastUsedAt ?? created_at`；
- `:833-858`：工时起点改为 usage 起点；
- `buildTurnSnapshot` 的 `turn.childIds` 自然随 `plan.history` 改变（旧回合少一个节点）。

**public schema / s0601**：若只派生，不需要；若持久化 `lastUsedAt` 到 sessions/配置，需要（eureka 自有字段，s0601）。

**影响**：
- 过滤：当前回合能看到复用节点（简单直接）；
- 归档：仍单归属，交集 0，**不抛错**——实现最省；
- HUD：旧回合工时/节点数会随新回合使用而“变少”（历史不稳定）；
- 语义：**覆盖了 H3=D 的因果原点**（origin 变成 usage），与“spawn 继承”冲突。

**测试判据**：当前回合含节点；旧回合不含；archive 不抛错；详情卡 origin 显示为“最近使用”（需明确这是非 H3=D 口径）。

**与 H3=D 一致性**：**弱/冲突**。除非人类明确改判 H3=D 的 origin 定义为“最近使用”，否则不建议。

---

### 选项 C：两处都完整显示（同一 node id 出现在多个回合）

**语义**：把同一 child 同时放进所有使用过它的回合快照，节点 id 保持不变。

**数据需要**：usage 集合（同 A）。

**代码插入点**：
- `planTurnTimeline` 每回合 `childIds` = 创建 + 使用；
- `buildTurnSnapshot` 按并集构建；
- `buildTurnArchive` **必须放宽**交集=0（`recovered/turnArchive.ts__be4d1b6ede89:231-247`）；
- `checklist.md:10` 的 H3 验收“跨原点 id 交集 0”必须改口径（属于验收口径变更，需人类裁决 + GN-004）；
- 归档缩略图/DOM 的 `data-thumb-dot={point.id}`（`ClusterTreeArchive.tsx:431`）需确认跨回合 key 不冲突（不同缩略图容器内可重复，但统计/去重需明确）；
- HUD 统计需按“实例”或“去重 id”二选一（否则同一 child 多回合重复计数）。

**public schema / s0601**：`subagent_tree.schema.json` 明确 node id = sessionId、全局唯一（`:30-34`）；如果坚持“同 id 多回合”，不一定要改 public schema（cluster VM 是 C1），但会与 H3 的分组不变量和归档 fail-loud 冲突；若把 usage 写进 public schema，则需 s0601。

**影响**：
- 过滤：当前树能看到；
- 归档：**当前实现会抛错**（除非改不变量）；这是最大风险；
- HUD：重复计数风险；
- 语义：一个节点属于多个 origin 组，与 H3=D“按 originInputId 分组”的定义张力最大。

**测试判据**：两回合都能看到同 id；`buildTurnArchive` 不抛（需改判定）；HUD 计数不重复；H3 验收口径已更新并有 GN-004 记录。

**与 H3=D 一致性**：**中/弱**。需要重新定义“回合分组 = 使用关系”而非“因果 origin”；这与 spec I10 的原文冲突，必须人类裁决。

---

### 选项 D（过渡/最小）：旧回合保留 + 新回合只加“复用边/角标”，不新增立方体

**语义**：当前树把旧 child 以“复用角标/虚线边”显示（不新增独立立方体），归档两回合都显示（同一节点，或不显示新回合）。这是 A 的裁剪版。

**数据需要**：usage 集合（同 A/B）。

**代码插入点**：仅 `ClusterTreeTrigger.tsx:800-812` + `:556-581` + 节点视觉（角标/边）；归档可暂不改。

**影响**：实现最小；但“同一 session 同时出现在多个回合内显示”的**完整语义不成立**（新回合没有独立可见节点）。

**与 H3=D 一致性**：强，但不满足人类“多回合显示”的原话；适合作为 A 的第一步（先有 usage 证据，再长节点）。

---

### 5.1 选项对比总表

| 维度 | A 创建 origin + usage 投影（推荐） | B 最近使用 origin | C 同 id 两处 | D 边/角标过渡 |
|---|---|---|---|---|
| 旧回合保留 | 是（因果节点） | **否**（迁走） | 是 | 是 |
| 新回合可见 | 是（复用实例） | 是（节点） | 是（同 id） | 部分（角标） |
| 与 H3=D | **强** | 弱（改 origin 定义） | 中/弱（改分组定义） | 强 |
| archive 交集=0 | 满足（实例 id 不同） | 满足 | **破坏，需改不变量** | 视实现 |
| 现有代码风险 | 中（新增实例 id 贯通） | 低 | **高（archive throw + 计数）** | 低 |
| public schema / s0601 | 派生则不需要；持久化则需要 | 持久化则需要 | 若改 public 则需要 | 派生则不需要 |
| HUD 工时 | 需 usage 区间（可 null） | 需 usage 区间 | 需实例口径 | 可不改 |
| 嵌套复用覆盖 | 需 child 自己再次 prompt / U0 事件 | 同 A | 同 A | 同 A |

---

## 6. 需要人类裁决的语义点（选择题式）

> 以下均为价值/语义裁决，不是实现细节；建议逐项给出 A/B/C 选项。

**Q1（显示语义，核心）**：同一 session 在新回合应如何显示？
- A. 旧回合保留原节点 + 新回合显示“复用实例/复用边”（创建 origin 不变，usage 是投影）。**推荐**。
- B. 节点迁到“最近使用”的回合（旧回合消失）。
- C. 同一 node id 同时完整出现在多个回合（需放宽 archive 交集=0 与 H3 验收口径）。
- D. 只在旧回合保留，新回合仅加角标/边（不新增立方体）。

**Q2（H3=D 的 origin 定义是否允许被 usage 覆盖）**：
- A. 不允许；origin 永远是 spawn origin；usage 另立字段。**推荐**。
- B. 允许；把“最近使用”作为 origin（等于改判 H3=D）。
- C. 允许“双 origin”（创建 origin + 使用 origin 并列），UI 明确两者。

**Q3（usage 数据来源与权威）**：
- A. renderer 从父会话 task 工具 part 的 `input.task_id` 派生（覆盖直接子；零主进程改动；不需 s0601）。**推荐作为第一版**。
- B. U0 桥/relay 对“已 finish child 再次 busy / 再次被 prompt”产 `subagent-use` 帧（覆盖任意深度；需 U0 owner 协同；若成新帧契约则需评估 s0601）。
- C. 从 child 自己的新 user 消息时间反推（覆盖任意深度；需按 child 拉取消息，成本较高）。

**Q4（工时/HUD 口径）**：
- A. 复用实例工时 = 本次使用起点→本次使用终点；缺源显示 null，不估算。**推荐**。
- B. 复用实例工时 = 整段 child 生命周期（会虚高）。
- C. 复用实例不计入工时，只在详情里显示“本次复用”。

**Q5（祖先闭包）**：当只复用孙辈、其父辈未复用时：
- A. 同时显示“祖先链占位（虚线/暗淡）”以保证层级可读。**推荐**。
- B. 复用实例直接挂到当前回合根节点（放弃真实层级）。
- C. 不显示，等父辈也有 usage 再显示。

**Q6（同一回合内多次使用同一 child）**：
- A. 合并为一个节点/实例（现行去重口径），只在详情显示“本回合 N 次使用”。
- B. 每次使用一个实例（更细，但与 `mergeDelegatedSessions` 去重和 HUD 冲突）。
- 建议 A，除非人类要求逐次可见。

**Q7（是否允许跨父会话 resume）**：内核当前不校验 parent 归属（`task.ts:183-185`）。
- A. 保持内核行为，cherry 侧拒绝/标记跨父复用（fail-loud）。
- B. 允许，并在树上标记“跨父复用”。
- C. 交由内核后续收紧（本轮不处理）。
- 本轮无样本，建议先记录，不阻塞 R9-3。

### 6.1 建议的最小推进顺序（供上级拓扑决策，不是本轮执行）

1. **先裁 Q1/Q2/Q3**（推荐 Q1=A、Q2=A、Q3=A 第一版）。
2. **红先证锚点（已有现成样本）**：
   - RED：在 2026-10-26 样本上，turn 2 的 `turnPlan.currentChildIds` 必须为 `[]`，`scopedDelegatedSessions` 不含 child A/B（当前实现应红/为空）；
   - GREEN：实现 usage 投影后，turn 2 必须出现 child A/B 的复用实例（sessionId 相同、instanceId 不同），且旧回合 turn 1 仍含原节点；
   - 归档：两回合快照同时存在时 `buildTurnArchive` 不抛错。
3. **第一版只做 renderer 派生（Q3=A）**：扫描当前 topic 的 task tool block `arguments.task_id` → usage 边；覆盖直接子（A/B）。
4. **第二版补嵌套（Q3=B/C）**：若要覆盖 C/D 这类孙辈，需要 U0 事件或 child user message 反推；在此之前，UI 对“未观测到 usage 的祖先”应显式不显示/标 unassigned，不得猜。
5. **每条判据先做红先证**（反向断言 + 正向断言），再进双通道；不得用“UI 上看起来有了”替代机械判据。

---

## 7. 不可判定 / 数据缺口

1. **`created_at` 不等于核出生时间的普遍性**：live 样本差 ~60ms；mirror 回填样本（f4cd）差 ~7 天。无法仅凭代码判定历史库中有多少行属于 mirror 回填偏差。若 H3=D 继续用 `created_at` 反推 origin，需要先量化该偏差（建议：对 `configuration.mirror=true` 的行改用核 `time_created` 或 `configuration.parentKernelId` + 父 task part）。
2. **嵌套复用的 usage 覆盖**：本轮只证明“父会话 task part 的 `task_id`”可直接观测；孙辈在 child session 内被 resume 时，根 topic 的 task part 看不到该次使用。要覆盖任意深度，必须走 child user 消息或 U0 事件（Q3-B/C）。本轮未实证 U0 事件路径。
3. **跨父会话 resume**：内核允许（无 parent 校验），但历史库中 11 个多 use child 的 parent 均唯一，**无样本**，不能判定 cherry 侧实际行为（可能根本不登记/不显示）。
4. **同一 child 多次使用的精确工时**：现有 runStartEvidence 以 childSessionId 为键（`terminalFacts.ts` / `useRunningDelegatedSessions.ts:43-52`），不是 per-use；多 use 场景的起止不可由现有字段唯一还原。
5. **人类实测的确切观感时点**：本轮只能从 DB/块推断“turn 2 当前树为空”；不能证明人类当时面板是否已打开、是否在 current 还是 archive 场景。
6. **“复用后 status 被 reopen 为 writing”的触发帧**：块 status 序列证实被重开，但本轮没有捕获到对应的 `subagent-start(restored)` 实时帧/日志（桥不记录 task 合成帧）。可判定“不是新建块”，但不判定“由哪一帧触发”。
7. **archive 当前是否已经因历史样本抛错**：真实样本中同一 child 目前只落在单一回合（旧回合），所以未触发；一旦按选项 C 实现，会触发。需在实现前做红先证。

---

## 8. 证据索引（file:line）

### 8.1 内核 / 桥

| 主题 | 证据 |
|---|---|
| task_id 参数语义 | `opencode/packages/opencode/src/tool/task.ts:49-52` |
| resume 同一 session | `task.ts:183-185`、`:202-218`、`:254-268` |
| resume 无 parent 校验 | `task.ts:183-185`（仅 `sessions.get`） |
| task 元数据（child id / parent） | `task.ts:238-249` |
| 桥侧 task 合成条件 | `modules/模块0_核适配层/u0_task_subagent_synthesizer.py:222-252` |
| resume 幂等/终态短路 | `u0_task_subagent_synthesizer.py:235-236`、`:31-32` |
| 合成器 finish 语义 | `u0_task_subagent_synthesizer.py:254-324` |

### 8.2 cherry 主进程

| 主题 | 证据 |
|---|---|
| subagent-start 消费 | `EurekaAgentService.ts:1755-1855` |
| 登记（幂等） | `SessionService.ts:733-780` |
| 登记 insert（created_at/updated_at/parent） | `SessionService.ts:797-844` |
| 镜像登记幂等 | `SessionService.ts:899-967` |
| 镜像出生首见短路 | `EurekaAgentService.ts:6239-6291`（`:6252-6253`） |
| mapToolCall 透传 input（含 task_id） | `EurekaAgentService.ts:514-526` |
| 历史 tool block 带 arguments（含 task_id） | `EurekaAgentService.ts:2665-2704`（`:2687`、`:2698`） |
| listChildSessions 返回 created_at/updated_at | `SessionService.ts:543-587` |

### 8.3 renderer

| 主题 | 证据 |
|---|---|
| DB∪block 合并去重（childSessionId） | `hooks/agents/useDelegatedSessions.ts:46-94`、`:101-113` |
| 当前 topic 全部 SUBAGENT 块 | `hooks/agents/useDelegatedSubagentBlocks.ts:18-33` |
| 子会话 BFS / 刷新触发 | `hooks/agents/useChildSessions.ts:50-98`、`:128-148`、`:155-164`、`:172-181`、`:189-200` |
| 回合边界（非续接 user） | `pages/agents/hooks/useRootTurnMeta.ts:131-137`、`:150` |
| turnPlan 只取 DB created_at | `pages/agents/components/ClusterTreeTrigger.tsx:789-798` |
| 当前树过滤 | `ClusterTreeTrigger.tsx:800-812` |
| 工时取 created_at | `ClusterTreeTrigger.tsx:832-858`（`:847`） |
| 历史快照按回合子集 | `ClusterTreeTrigger.tsx:933-958` |
| 节点构建（无 originOf，继承当前 rootInputId） | `ClusterTreeTrigger.tsx:556-581` |
| 详情 createdAt 取 DB 行 | `ClusterTreeTrigger.tsx:597-638`（`:633`） |
| start 幂等 skip create | `services/messageStreaming/callbacks/subagentCallbacks.ts:869-925` |
| reopen 终态块 | `subagentCallbacks.ts:539-555` |
| 确定性 block id | `utils/messageUtils/create.ts:332-334`、`:347-376` |
| 历史 SUBAGENT 块按 createdAt 就近挂回 | `services/db/AgentMessageDataSource.ts:385-399`（注释） |
| 归档构建调用 | `modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:454-474`、`:490-496` |

### 8.4 模块12 domain（dist / 可读恢复源）

| 主题 | 证据 |
|---|---|
| planTurnTimeline 全分支 | `modules/模块12_集群树可视化/dist/index.js:1287-1335` |
| currentTreeChildIdSet | `dist/index.js:1335` |
| 节点 origin 派生（spawn_inherited） | `dist/index.js:632-672` |
| buildTurnArchive 交集 fail-loud | `test_reports/f27/r8/p/recovered/turnArchive.ts__be4d1b6ede89:197-250`（关键 `:231-247`） |
| ClusterTreeNodeVM 字段 | `test_reports/f27/r8/p/recovered/clusterTree.ts__f4669e5d17e3:90-107` |
| origin 派生恢复源 | 同上 `:270-330` |
| 归档视图 buildTurnArchive | `dist/index.js:10370-10392` |

### 8.5 规格 / 裁决

| 主题 | 证据 |
|---|---|
| H3=D（originInputId，不存 turnKey） | `.trae/specs/f27-agent-cluster-tree/spec.md:56` |
| H3 证据口径（跨原点 id 交集 0） | `.trae/specs/f27-agent-cluster-tree/checklist.md:10` |
| R9-3 验收（新回合复用旧 child 可见 + 与 H3=D 一致） | `.trae/specs/f27-agent-cluster-tree/tasks.md:479` |
| useClusterChildDetail 的 originInputId 注入 | `tasks.md:399` |
| H3=D 回合取舍说明 | `.trae/specs/f27-agent-cluster-tree/note.md:53` |
| W1-β 人类反馈（同 session 跨回合） | `.trae/documents/20261027_模块0_W1beta_预委派与集群树反馈.md:56-64` |
| 现有立方体/回合过滤线索 | `test_reports/f27/r8/speed2/TREE_STATE_TRACE.md:94-104` |

---

## 9. 复算命令（只读，建议在复核时使用）

```python
# 1) cherry 行：复用前后 created_at/updated_at/parent
import sqlite3, os
p = os.path.expanduser(r"~/AppData/Roaming/EurekaAgentDev/Data/agents.db")
c = sqlite3.connect("file:"+p+"?mode=ro", uri=True)
for r in c.execute("SELECT id,parent_session_id,agent_session_id,name,created_at,updated_at,source FROM sessions WHERE agent_session_id=?", ("ses_e871d8e65ffelccUuFGQrSVxqi",)):
    print(r)

# 2) 核 task part：turn1 新建 / turn2 task_id resume
p2 = os.path.expanduser(r"~/.local/share/opencode/opencode-dev.db")
k = sqlite3.connect("file:"+p2+"?mode=ro", uri=True)
import json
for pid, sid, mid, t, data in k.execute(
    "SELECT id,session_id,message_id,time_created,data FROM part WHERE data LIKE '%\"tool\":\"task\"%'"
):
    d = json.loads(data); st = d.get("state") or {}; inp = st.get("input") or {}
    if inp.get("task_id"):
        print(t, sid, mid, inp.get("task_id"))

# 3) child 被再次 prompt（第二次 user 消息）
for mid, t, d in k.execute(
    "SELECT id,time_created,data FROM message WHERE session_id=? ORDER BY time_created",
    ("ses_e871d8e65ffelccUuFGQrSVxqi",),
):
    print(t, json.loads(d).get("role"), mid)
```

Dexie 字节扫描（只读）：在 `IndexedDB/http_127.0.0.1_5173.indexeddb.leveldb/*` 中查找
`blk_subagent_session_1793029468634_ows24k5la`，读取其后的 `messageId` / `createdAt` / `status`；
本轮结果见 §4.3。

---

## 10. 本轮动作声明

- 只读：源码、sqlite（`mode=ro`）、桥日志、renderer IndexedDB log（字节匹配）。
- 未改任何代码 / `public/` / 配置；未重启 dev/核/桥；未发起 live 注入。
- 本文件为 R9-0/P2 的调研交付，不构成 R9-3 闭合；闭合仍需人类裁决（§6）+ 实现 + 双通道 + GN-004。
