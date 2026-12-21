# R17-TREE-FIX · 叶 A：renderer 消费链静态勘察

> 时间：2026-11-20（本地）
> 角色：R17-TREE-FIX 组的叶 A（renderer 消费链静态勘察）
> 状态：**未闭合 / 组级输入**。本文只读勘察与可证伪假设，不含产品代码修改，不宣称节点闭合。
> 任务边界：未改产品代码；未起停实例；未连接 CDP；未触碰 offset-59 / 共享核 / 桥。

## 0. 召回记录

| 项 | 本节点召回 | 记录 |
|---|---|---|
| **G0 / lelouch** | `G0-zero-mask-meta-discipline-ritual` | 我是叶 A；当前节点 = renderer 消费链静态勘察；执行 leaf 卡：只做自己的闭合、规模不扩张、不越级宣称闭合；本节点产物 = 本文件；证据落点 = `test_reports/r17_tree_fix/analysis/A_renderer_chain.md`。 |
| **TSL / 石心十人** | `cross-branch-coordination` | 本节点为**单线只读勘察**，无跨支线共享面 / 他线依赖 / 资源争用；按协议记录 **不适用**（未进入发起方/对方/协调者角色，无监听义务）。 |
| **波普尔** | `popper-sword` + `popper-sword-coding` | 先布观测面与基线，再列可证伪假设；本文所有 H-R* 均为**探测候选**，不是结论；live 红必须补红归因锚三件套后才可判红。 |
| **M4 / 翁法罗斯之环** | `M4-ringofamphoreus` | 仅跨线协同节点适用；本节点**不适用**（无父中层主持、无权威支线代表、无共享契约争用）。 |

## 1. 观测面与基线

### 1.1 本节点读取的观测点

| 观测面 | 读取点 | 用途 |
|---|---|---|
| DOM 节点 | `[data-cluster-node]` / `[data-cluster-render-node]` | `node_count` 的真实来源；节点 id、depth、state、bucket、activity |
| DOM 标签 | `[data-label]` | `label_count` 的真实来源；标签文本来自 `displayName || id` |
| 面板总量 | `[data-cluster-panel-root]` 的 `data-cluster-node-count` / `data-fs` / `data-scene` | 区分「VM 总量」与「实际 DOM 数量」；区分 compact / fullscreen / archive |
| 根状态代理 | 根节点 `data-state` / `data-node-activity` / `data-cluster-root-terminal` / `data-r9-root-phase` | renderer 侧可见的 root 状态；**不等于** harness 的 `root_busy` |
| 数据源 | `agents.db` 递归树（`sessions.parent_session_id`）、`sessions.agent_session_id` | node/label 与 DB/核的对照基线 |
| 采集诊断 | `useChildSessions` 的 `truncated` / `truncatedReason` / `nextParents` / `omitted` / `orphans` | 判断「9」是否来自 BFS 时间预算/截断 |
| C2 | `globalThis.__eureka_c2` / `readC2Enabled()` / per-node registry 订阅 | A/B 归因；C2 只影响运行态通知，不参与节点发现 |

### 1.2 基线

- 历史 10/3 树（11 nodes / 3 labels；566/616/757ms）是**另一组条件**（旧 root、旧回合、fullscreen 状态未登记），不能直接与 offset-77 的 102s 样本做同条件比较。
- 本任务要求的同 root A/B 基线：
  - **同一 root**、同一输入、同一实例；
  - C2 OFF vs ON 只切换 `globalThis.__eureka_c2`；
  - 标签测量前必须把面板切到 **fullscreen**（见 H-R2）；
  - node 基线 = `agents.db` 递归根树行数；DOM 基线 = `[data-cluster-node]` 去重 id 集；
  - root 基线 = `agents.db.sessions.id=<root>.agent_session_id` 与核 `GET /session/<root_k>` 状态。

## 2. 可证伪假设（H-R1..H-R5）

> 以下每条都先写「假设 + 观察点 + 当前证据」；**没有 live 反事实/红归因锚之前，不得写成产品结论**。

### H-R1：`node_count` 没有「9」这个渲染硬上限；9 更可能来自「当前回合作用域 + BFS 采集截断/时序」

**假设**：DOM `node_count` = `vm.order.length`（扣除治理节点后）在 Canvas 中逐节点渲染；不存在 9 的硬上限。若出现 9，来源优先怀疑：① BFS 时间预算截断；② 当前回合过滤；③ 新回合替换旧树；④ 治理节点 C4 剔除；⑤ 观测时 DB 本身尚未到 10。

**观察点**：
- DOM 节点逐条来自 `iso.nodes.map(...)`，无 `slice(0, 9)`：`modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:1536-1548`。
- `data-cluster-node={node.id}` 在此生成：`ClusterTreeCanvas.tsx:300-317`。
- 大 N 的显式阈值是 **160**，超过才回退行窗口；不是 9：`modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx:28`、`ClusterTreeIso.tsx:312-314`。
- `data-cluster-panel-root` 暴露 VM 总节点数 `data-cluster-node-count={vm.order.length}`：`ClusterTreePanel.tsx:323-326`。
- VM 的成员来自 `scopedWithOptimistic`，即「当前回合子节点 + 本回合复用 child + optimistic」：`ClusterTreeTrigger.tsx:1329-1358`、`:1565-1585`。
- 当前回合过滤是 C-6 设计：`modules/模块12_集群树可视化/src/domain/turnTimeline.ts:170-244`；过滤实现 `ClusterTreeTrigger.tsx:1329-1345`。
- 治理节点会被 `partitionClusterTree` 物理剔除，主树 `treeVm` 再进 Canvas：`modules/模块12_集群树可视化/src/domain/governanceGroup.ts:177-180`、`ClusterTreePanel.tsx:201-203`、`ClusterTreeIso.tsx:159-188`。

**支持证据**：
- 现有代码没有 9 的节点上限；`CLUSTER_ISO_MAX_NODES=160` 是唯一的显式大 N 界。
- `agents.db` 的递归树在 102s 窗口内是**持续增长**的（TREE-C* → G1/G2 → G1L/G2L），9 可能只是观测时刻的当前回合子集，而非封顶。
- 若 `data-cluster-node-count` ≥10 而 `[data-cluster-node]` <10，则问题在治理剔除/排除，不在采集；若两者都 <10，则优先查采集/回合作用域。

**当前不可判定**：
- offset-77 的 102s 样本是否在 `data-cluster-node-count` 上也 <10（现有摘要只给了 DOM `max_node=9`，未给该属性）。
- 9 是否为 BFS 截断、当前回合过滤、治理剔除，三者需要 live 差分才能定。

**判定**：`未定`（「9 不是渲染硬上限」有强代码证据；「9 的具体根因」当前不可判定）。

### H-R2：`label_count=0` 在 compact 浮窗下是**设计行为**；`label_count>1` 需要 fullscreen 或 hover/选中链

**假设**：`label_count` 是 `[data-label]` 的数量，不是「有几种 label / 几个回合」。标签文本 = `node.displayName || node.id`；标签不是 agent name 的独立字段，也不是 scene/turn 编号。非全屏时标签预算目标为 **0**，只有 hover/选中链最多 4 个；全屏才常驻渲染（最多 8）。因此 102s 样本的 `max_label=0` 若发生在 compact 浮窗，是产品有意设计，不是缺陷。

**观察点**：
- `labelBudgetFor`：非全屏 `return { target: 0, cap }`；全屏目标再受 `LABEL_MAX_FULLSCREEN=8` 收紧：`modules/模块12_集群树可视化/src/domain/labelSolver.ts:28`、`:33`、`:63-74`。
- 非全屏只渲染 hover/选中链（`LABEL_MAX_PERSISTENT=4`）；全屏才加入 depth=1 分支根与异常：`modules/模块12_集群树可视化/src/view/LabelLayer.tsx:707-728`。
- `[data-label]` 在此生成：`LabelLayer.tsx:1000-1004`。
- 标签文本来自 `node.displayName || node.id`：`LabelLayer.tsx:320`、`:346`；`solveRenderedLabels` 的 label 文本同源。
- 探针把 `[data-label]` 作为 `label_count`：`test_reports/r17/_harness/probe_r17.py:1571-1580`。
- 探针自己承认「persistent [data-label] only renders in cluster fullscreen」：`probe_r17.py:1600-1606`；`build_tree_r17.py:428-440` 在 gate 之后才进入 fullscreen。

**支持证据**：
- compact 下 `label_count=0` 是预期；102s 摘要的 `max_label=0` 与「面板默认 compact（`cluster_fullscreen=off`）」一致（`state_r17_77.json` 的 switches 记录为 `cluster_fullscreen: "off"`，但该文件对应的是 r3lt 样本，不是 102s 样本；需 live 侧确认 102s 样本的 fullscreen 状态）。
- 所以「label>0」不是 renderer 缺陷指标，而是「测量动作是否进入 fullscreen」指标。

**当前不可判定**：
- 102s 样本测量时面板是否已 fullscreen；现有摘要未给 `data-fs` / fs toggle 状态。

**判定**：`支持`（label=0 在 compact 下是设计行为；`>1` 需要 fullscreen 或 hover/选中）。**不得把 label=0 直接判成产品红**。

### H-R3：C2 不影响 node 发现 / label / root_k；`root_busy` 也不是 renderer 派生

**假设**：C2（per-node registry + terminal-facts 收窄 + `notifyCoalesced`）只改变**子节点运行态通知的粒度与合并**，不改变：
- 节点发现（来自 `useChildSessions` 的 DB BFS + `useDelegatedSessions` 合并）；
- 标签（来自 LabelLayer 的 fullscreen/hover 策略）；
- root_k（来自 `sessions.agent_session_id` 的 DB 映射）；
- `root_busy`（harness 的核 `/session/status` 查询，不是 renderer 属性）。

**观察点**：
- C2 默认值：`C2_DEFAULT_ENABLED=true`：`cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts:856`。
- C2 选择器：`__eureka_c2` → 旧键 → env → 默认 true：`subagentState.ts:870-887`。
- C2 在 `useRunningChildSessions` 中只接管 per-node 订阅与 terminal facts 快照收窄：`hooks/agents/useSubagentRunning.ts:117-185`；运行集合仍由 blocks + registry 投影派生：`:239-257`。
- `AgentChat` 的 C2 调用点：`pages/agents/AgentChat.tsx:292`。
- 集群树的活动面 `useClusterActivity` 使用**全局** `subscribeSubagentState`，不读 C2：`ClusterTreeTrigger.tsx:866-885`。
- 根活跃源是 topic loading：`pages/agents/hooks/useClusterRootTurnActive.ts:32-38`；根状态落位是 `rootStateOf(rootTurnActive, rootTerminalState)`：`ClusterTreeTrigger.tsx:618-626`、`:1565-1585`。
- `root_busy` 的 harness 定义：`str(stmap.get(root_k)) == "busy"`，其中 `stmap` 来自核 `/session/status`：`test_reports/r17/_harness/build_tree_r17.py:385-393`、`f02deep_common_r17.py:410-432`。

**支持证据**：
- node/label 的数据源链路在 C2 之外；C2 不写 `delegatedSessions`、不写 LabelLayer 的 `fullscreen`、不写 `sessions.agent_session_id`。
- `root_busy` 在 harness 中只取决于 `root_k` 是否非空 + 核状态；root_k 为空时按代码必然得到 false（`stmap.get(None)`），不是 renderer idle。

**当前不可判定**：
- live 同 root A/B 是否真的零差异（静态上应零差异；仍需实测排除 C2 间接重渲染时序）。

**判定**：`支持`（静态链路）；A/B 预期 node/label/root_k 无差异，差异只可能出现在子节点状态/通知/commit 时序。

### H-R4：`root_k` 的空值不是 renderer 能修的；根映射只在回合结束/镜像合并时落库，活跃回合内可能为空

**假设**：`root_k`（cherry session id ↔ kernel session id）在 renderer 侧**没有根映射路径**；但它的 live 可解析性有**两条独立路径**，必须分开归因：
- **路径 A（harness nonce）**：`build_tree_r17.py:325-336` 从注入 nonce 在核侧找根 `sessionId`，直接赋 `root_k`；这条路径不依赖 DB 根映射。
- **路径 B（DB 根映射）**：`sessions.agent_session_id` 是权威落点（`SessionService.listChildSessions` 读它，`:980-1009`）；主进程只在流结束/取消/错误时写（`SessionMessageService.ts:313-314`、`:369`、`:425`、`:628-638`），而 `messageThunk` 的 `persistAgentSessionId` 只写消息行、不写 sessions 表（`store/thunk/messageThunk.ts:1536-1580`）。
- renderer 侧只覆盖**子**映射：`useClusterIntentBridge` 的 `kernelToCherryId` 只记录 subagent-start 的子 kernel → 子 cherry（`useClusterIntentBridge.ts:303-309`）；`useClusterUsageInstances` 只从 child 的 `agent_session_id` 建映射（`ClusterTreeTrigger.tsx:1285-1292`、`usageInstances.ts:252-259`）。根 kernel 从不进入这两张表。
- kernel mirror 行可能先持有根 kernel id，但原 cherry 根行在 `persistAgentSessionId` 合并前仍为空：`SessionService.ts:1328-1369`（mirror 幂等与父锚）。

**支持证据**：
- 代码中根 kernel → cherry 的映射不是 renderer 派生的；`root_k` 空不能用 renderer selector 修。
- 若活跃回合内 `sessions.agent_session_id` 为空，harness 的 `bind_active_root` 等待 12s 后仍会返回 `None`：`probe_r17.py:1784-1814`。
- `activate_existing_root` 先要求树 gate，再读 kernel 映射；gate 不满足会直接 `root_kernel_mapping_missing` 或更早 blocked：`probe_r17.py:1653-1771`。

**当前不可判定**：
- offset-77 的 102s 样本 `root_k=null` 是「根行 agent_session_id 尚未落库」还是「probe 的 nonce/bind 没命中」；两者都表现为 null，需要 live 查 DB 行与核 nonce 才能分开。

**判定**：`支持`（root_k 不是 renderer 派生；根映射落库时机是 main/DB 问题）；具体归因 `当前不可判定`。

### H-R5：BFS 采集是串行 HTTP、单次预算 2000ms、hook 不续采；这可以稳定把 13 节点树截到约 9

**假设**：`useChildSessions` 的 BFS 每个 parent 发一次 `listChildSessions` HTTP；默认时间预算 2000ms；预算耗尽时返回部分结果 + `nextParents`；但 hook **不消费** `nextParents`，只保存截断计数。每次 `onSessionsListChanged` 都从根重新 BFS，若每次都在 2s 截断，深层节点会长期不可见，稳定表现为「根 + 前 8 个左右」。

**观察点**：
- 默认采集界 **256**：`hooks/agents/useChildSessions.ts:39`；默认时间预算 **2000ms**：`:42`；集中读取 `resolveSubtreeCollectLimit()`：`:48-56`。
- 预算判定与截断：`:177-181`、`:186-197`、`:219-229`；返回 `nextParents` / `visitedIds`：`:232-245`。
- hook 只调用一次 `collectChildSessionsBfs`，把结果 setState；没有 `while (truncated) resume`：`:301-330`。
- `useDelegatedSessions` 只解构 `childSessions` / `reload`，**丢弃** `truncated` / `omitted` / `nextParents`：`hooks/agents/useDelegatedSessions.ts:101-112`。
- 重新触发点：`SUBAGENT_MANIFESTED`（`:342-356`）、`onSessionsListChanged` 60ms 去抖（`:366-386`）、`DELEGATION_SUBTREE_REFRESH`（`:394-403`）、focus/visibility（`:411-422`）。
- 单 parent 查询是 HTTP（`axios.get`）：`cherry-studio-v1.9/src/renderer/src/api/agent.ts:256-286`；主进程是 sessions 表直接子查询：`SessionService.ts:980-1009`。
- 历史 `MAX_SUBTREE_NODES` 已降为 deprecated 别名，值同 256：`useChildSessions.ts:59-62`；注释里仍写 `MAX_SUBTREE_NODES=64` 是历史说明，不是当前值：`:33-38`。

**支持证据**：
- 机制上存在「2000ms + 串行 HTTP + 不续采 + 每次重载从根重来」的自限结构；节点数越多，越容易在深层截断。
- 13 节点树（根 + C1/C2/C3 及 G/L）在 102s 内逐步生成；如果每个 parent 查询约 200ms，9 个查询正好接近 2s，与 `max_node=9` 数值吻合（该延迟量级是候选，不是实测）。
- `truncated` 没有进入 UI/面板属性，因此截断是静默的；这违反「不静默丢节点」的设计意图，但当前没有证据显示本次样本确实 `truncated=true`。

**当前不可判定**：
- 102s 样本的 `truncatedReason` / `queryTimeouts` 未记录；单次 `listChildSessions` 的实际 RTT 未测。
- 9 是否等于「BFS 前 9 个」需要 live 读取 DOM id 集与 DB BFS 序做前缀比对。

**判定**：`机制成立`（可稳定截断）；`本次 9 的归因未定`。这是本叶认为最值得优先做 live 差分的一条。

## 3. 最小修复提案（只提案，不改）

### 3.1 本组授权可改（renderer 消费链）

| # | 文件:行 | 提案 | 判据 |
|---|---|---|---|
| **P1** | `cherry-studio-v1.9/src/renderer/src/hooks/agents/useChildSessions.ts:301-330` | `reload` 内消费 BFS 的 `nextParents` / `visitedIds`：在**有界总预算**内循环续采（例如 2–3 轮或总 5s），每轮检查 `seq !== reloadSeqRef.current` 即中止；合并 `childSessions` 并按 id 去重。保留 256 采集界，不改成产品硬上限。 | 13 节点树在无 `truncated` 情况下 DOM 与 DB 一致；若总预算仍截断，必须把 `truncated` 暴露到面板/诊断，不得静默。 |
| **P2** | `useChildSessions.ts:248-263` + `useDelegatedSessions.ts:101-112` + `ClusterTreePanel.tsx:323-326` | 把 `truncated` / `truncatedReason` / `omitted` 作为加性返回面传到宿主，在 `data-cluster-panel-root` 上增加只读诊断属性（如 `data-cluster-subtree-truncated` / `data-cluster-subtree-omitted`）。 | live 可直接区分「DB 有、DOM 无」是截断还是回合作用域。 |
| **P3（可选）** | `ClusterTreeTrigger.tsx:1329-1345` | **不要**在本任务改当前回合过滤。仅当 live 证明「DB 当前回合子节点被误判为历史」时，才提案调整 `turnPlan` 边界/`created_at` 解析；该改动属 C-6 语义，需闸门包。 | 先证明 `data-cluster-node-count` 与 DB 当前回合 id 集不一致，再谈改。 |

### 3.2 需闸门包 / 非 renderer（main 或装置侧）

| # | 文件:行 | 提案 | 边界 |
|---|---|---|---|
| **P4** | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1280-1297`；`SessionMessageService.ts:313-314`、`:628-638` | 在 `createKernelSession` 成功后**立即**把根 `sessions.agent_session_id` 落库（复用/新增一个幂等写口），而不是只在流结束/取消时写。这样 active 回合内 `root_k` 可解析，`root_busy` 才有真实基线。 | 属 GROUP_CONTRACT §6 的 main 最小修复；仍建议由中层确认写口与幂等（UNIQUE 约束、mirror 合并）后再改。 |
| **P5** | `test_reports/r17/_harness/probe_r17.py:1784-1814`；`build_tree_r17.py:385-393`、`:428-440` | ① bind 阶段若根映射为空，先记录 `root_k=null` 为 `UNDECIDABLE`，不要当 root_busy=false；② `root_busy` 采样不要依赖 node gate（当前只有 `why=="gate"` 才采样）；③ 标签测量前显式 fullscreen（或记录 `data-fs`），compact 下不得用 label=0 判红。 | 装置/探针侧，不是产品；用于消除「未测量」被写成 false/0。 |
| **P6** | `test_reports/r17/_harness/*` | live 判别前检查 `globalThis.__eureka_subtree_collect_limit` 是否被遗留覆盖（例如 8/64）；若是 8，DOM 9 可能只是 root+8 子节点的采集界，不是时间预算。 | 只读诊断；不改产品。 |

### 3.3 明确不建议改

- **不要**为了 `label>0` 把非全屏标签改成常驻：`labelBudgetFor` 的非全屏 target=0 是冻结设计（`labelSolver.ts:63-74`）。
- **不要**把 `CLUSTER_ISO_MAX_NODES=160` 改成 9/10；它不是 9 的来源（`ClusterTreeArchive.tsx:28`）。
- **不要**用 renderer 补 root_k：根映射不在 renderer 的 `kernelToCherryId` / usage map 中（H-R4）。
- **不要**在没有 `data-cluster-node-count` 对照的情况下直接改 C-6 当前回合过滤。

## 4. 为 live A/B 设计的判别动作（供中层执行）

> 目的：把「9 / 0 / null / false」拆成可判定的四类：采集截断 / 回合作用域 / 展示模式 / 映射缺失。
> 以下只描述动作与读取点；不启动实例、不连 CDP。

### 4.1 同 root A/B（C2 OFF vs ON）

1. 固定同一 root、同一输入、同一实例；先 `globalThis.__eureka_c2='off'`，再 `'on'`（或反向），每次只改一个变量。
2. 每次确保：面板 open、`scene=current`、**fullscreen 已开**（读 `[data-cluster-panel-root]` 的 `data-fs="true"`；读 `[data-cluster-fs-toggle]` 的回退文案）。
3. 在 **T0（注入后）、T1（agents.db 递归树 ≥10）、T2（停止后）** 各采一次：
   - `document.querySelectorAll('[data-cluster-node],[data-cluster-render-node]').length`；
   - 去重 id 集：`[data-cluster-node]` 的 `data-cluster-node` 值；
   - `[data-cluster-panel-root]`：`data-cluster-node-count`、`data-fs`、`data-scene`、`data-cluster-pending-ghosts`；
   - `[data-label]` 数量 + `body.dataset.labelCount` + `body.dataset.labelMembers` + `body.dataset.labelSkipped`；
   - 根节点：`data-state`、`data-node-activity`、`data-cluster-root-terminal`、`data-cluster-arbitration`；面板：`data-r9-root-phase`；
   - DB：`agents.db` 递归 `id,parent_session_id,agent_session_id,created_at`；核：`GET /session/<root_k>` / `/session/status`。
4. **判读**：
   - C2 OFF/ON 的 node id 集 / `data-cluster-node-count` / `[data-label]` / `root_k` 若一致，而 DB 更大 → 采集/回合/展示问题，不是 C2；
   - C2 OFF/ON 只在子节点 state、commit 时序、notify 上不同 → C2 正常；
   - 若 C2 OFF 反而 node 更多，才说明 C2 通知链间接影响渲染，需进一步取证（静态不支持该路径）。

### 4.2 节点 9 的三分法

| 观察 | 判定 |
|---|---|
| DOM id 集是 DB BFS 序的**前缀**（根 + 前 N 个），缺少更深 G/L | **BFS 时间预算/截断**优先（H-R5）；查 `truncatedReason` / `queryTimeouts` |
| DOM 缺少的是**旧 `created_at`** 的节点，而当前回合节点在 | **C-6 当前回合过滤**（设计行为；不是截断） |
| `data-cluster-node-count` > DOM 数，差额等于治理成员数 | **C4 治理剔除**（设计行为；查 `data-gov-chip` / `data-cluster-gov-chip`） |
| DB 在 T1 本身 <10，DOM 与 DB 一致 | **生成速度/观测窗**，不是树缺陷；不要在 9 时判红 |

### 4.3 root_k 判别

1. 在 T1 直接查 `agents.db`：`SELECT id, agent_session_id, parent_session_id FROM sessions WHERE id=<root_cherry>`。
2. 若 `agent_session_id` 为空，而核已存在 root kernel（nonce 命中）→ **根映射落库时机**（H-R4 / P4），不是 renderer。
3. 若 `agent_session_id` 非空但 probe `root_k=null` → **probe bind/nonce 命中**（P5），不是产品。
4. 若存在 `mirror:true` 行持有该 kernel id，而原根行为空 → 记录 mirror 行 id 与合并时序，作为 P4 证据。

### 4.4 root_busy 判别

1. 不要用 node gate 的结果代替 root_busy；独立读取核状态：`GET /session/<root_k>` 的 `state`，或 `/session/status` 的 `root_k` 值。
2. renderer 侧只作对照：根节点 `data-state` / `data-r9-root-phase` / `data-node-activity`（`waiting_children` 不等于 idle）。
3. 若 `root_k=null`，`root_busy` 只能记 `UNDECIDABLE`，不得写成 `false`（当前 `build_tree_r17.py:385-393` 的 false 是「没查」的默认结果风险）。

### 4.5 label 判别

1. 先在 compact 读 `[data-label]`：若 0，再切 fullscreen 读一次；若 fullscreen >1，则 0 是展示模式，不是缺陷。
2. 或 hover 任一 depth=1 节点 / 选中根子节点，读 forced labels（≤4）；这也能让 compact 出现标签。
3. 若 fullscreen 仍 0，才查 LabelLayer 的 budget/skipped（`body.dataset.labelSkipped`）与碰撞/safe 区。

### 4.6 红归因锚三件套（live 时补）

> 本文不产生红；以下为 live 判红时必须补齐的格式（popper-sword-coding 红归因锚）。

```yaml
red_attribution_anchor:
  defect_stack:
    - "live FAIL 输出原文（DOM node/label/root_k 断言）"
    - "指向 useChildSessions.ts:301-330 或 SessionMessageService.ts:313-314 的产品栈/证据"
  log_line:
    - "useChildSessions truncatedReason=time_budget / queryTimeouts>0 的日志或诊断"
    - "或 agents.db 根行 agent_session_id='' 的查询结果行"
  state_snapshot:
    - "T1: DB 递归 13 行 / DOM 9 行 / data-cluster-node-count=9 / truncated=? / root_k=null"
    - "T2: 停止后 DB 13 行 / DOM 13 行 / root_k=ses_... / root_busy=busy"
  attribution_argument:
    - "9 来自 BFS 2s 截断（非 C2/非渲染上限）：DOM id 集 = DB BFS 序前 9 个，且 truncatedReason=time_budget"
```

## 5. 反例 / 风险（避免把有意设计判成缺陷）

1. **label=0 不是必然缺陷**：compact 非全屏 target=0，只有 hover/选中/全屏才有持久标签（`labelSolver.ts:63-74`、`LabelLayer.tsx:707-728`）。把 label=0 当产品红会误伤设计。
2. **node=9 可能是生长时序**：102s 内 DB 树仍在增长；若 T1 的 DB 本身 <10，DOM 9 与 DB 一致，属观测窗不足，不是树缺陷。
3. **node<DB 可能是 C-6 有意过滤**：当前树只渲染当前回合 + 显式复用 child（`ClusterTreeTrigger.tsx:1329-1345`）；旧回合节点在 archive，不应强塞进 current。
4. **node<VM 可能是 C4 治理剔除**：治理族从主树物理剔除（`governanceGroup.ts:177-180`）；`data-cluster-node-count` 是 VM 总量，DOM 是主树量，二者不相等不一定错。
5. **C2 A/B 可能零差异**：C2 只影响 per-node 通知/终态 facts 收窄（`subagentState.ts:842-926`、`useSubagentRunning.ts:117-185`），不参与节点发现；A/B 无 node/label/root_k 差异是**预期**，不能据此说 C2 无效。
6. **root_k 不是 renderer 指标**：renderer 的 `kernelToCherryId` 只有子 start 帧；根映射在 DB `sessions.agent_session_id`（H-R4）。在 renderer 里加根映射会造第二真相源。
7. **root_busy=false 可能是「未测量」**：`build_tree_r17.py:385-393` 只在 `pause_at_gate && why=='gate'` 时采样；node gate 未过时 root_busy 不会被查。必须独立读核状态。
8. **160 / 256 都不是 9**：`CLUSTER_ISO_MAX_NODES=160` 是大 N 回退阈值；`DEFAULT_SUBTREE_COLLECT_LIMIT=256` 是采集界；`MAX_SUBTREE_NODES` 注释里的 64 是历史说明（`useChildSessions.ts:33-39`、`:62`）。不要用旧 64 解释 9。
9. **静默截断风险**：`useChildSessions` 暴露了 `truncated` / `nextParents`，但 `useDelegatedSessions` 丢弃、面板不展示（`useDelegatedSessions.ts:101-112`、`useChildSessions.ts:319-325`）。这是「不静默丢节点」纪律的缺口，建议 P1/P2 修复，但当前样本是否触发仍 `当前不可判定`。

## 6. 本叶结论边界

- 本文是**组级输入**，不是节点闭合；不得据此宣称 `TREE_READY`。
- 未改任何产品代码；未起停任何实例；未连接 CDP；offset-59 / 共享核 / 桥均未触碰。
- 跨支线协同（TSL/M4）本节点记录为**不适用**。
- 本叶 task_id 未在本会话上下文中注入；按 rules-7-a 由拉起方从 `task` 工具结果捕获并逐字回填。当前状态：`task_id 当前不可判定（待拉起方回填）`。
