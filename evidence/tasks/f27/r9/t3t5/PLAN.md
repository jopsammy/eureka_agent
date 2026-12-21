# R9 T3–T5 组级计划（R9 lead）

> 日期：2026-10-27。范围：R9-1~R9-5 剩余项（根相位真实活跃源 / ghost 交互 / usage 实例 / 探针 / live / 收口）。
> 本文件是**组级契约与调度**，不是闭合声明。live 未跑（等待 dev-14 由主线程另派 Env 叶起栈）。

## 一、关键事实（已确证，勿重复调查）

- `runtime.generating` 在 agents/eureka 回合**从不置 true**（仅 paintings 流程）；`ClusterTreeTrigger` 的 `rootActive` / `generatingForPhase` 用它 ⇒ `preparing` 不可能出现。
- 真实活跃源 = `buildAgentSessionTopicId(rootSessionId)` + `selectNewTopicLoading` + `isTopicRunning`（与输入栏停止钮 / `AgentWorkingIndicator` 同源）。
- `useClusterIntentBridge.rootActivity` 是**会话级**（会话切换才重置），不是回合级 ⇒ 第二个回合永远 `hasProgress=true`，preparing 被吞。必须改为回合级（`lastProgressAt`）。
- ghost 交互缺 hover 5–6 条轮播；`ghost.slot` 不存在 ⇒ 并发 ghost 位置依赖外部顺序。
- usage 纯函数已绿（8/8）；宿主未扫描 task block、未装配实例、module12 未渲染；`view/index.ts` 未导出。
- SUP-R9-06（CP-V ERRATA）：**`instanceId` 不得当 nodeId**；节点身份恒为 `childSessionId`；归档分组用 `instanceId`，但树节点 id 交集允许 =1（同 child 跨回合复用）。
- SUP-R9-07：`data-r9-session-id` = node id；`data-r9-instance-id` 不是 node id。

## 二、组级契约

### C-1 根相位（cherry 宿主，H 叶单写）

```
topicId      = buildAgentSessionTopicId(rootSessionId)
topicLoading = useAppSelector(selectNewTopicLoading(state, topicId))
rootTurnActive = isTopicRunning(topicLoading)          // 唯一真实活跃源
rootActive   = rootTurnActive || activity.running > 0  // 后者只喂 useRootTurnMeta tick / F1a
generatingForPhase = rootTurnActive || currentTurnChildCount > 0 || pendingIntents > 0
hasProgress  = turnScopedProgress || currentTurnChildCount > 0 || toolCount > 0
turnScopedProgress = lastProgressAt !== null && turnStartAtMs !== null && lastProgressAt >= turnStartAtMs
```
- `deriveRootPhase` 三值契约不变；`node.state` 仍九态（根 `rootStateOf(...)` 输入换 `rootTurnActive || childActive`）。
- 历史 running 子节点**不得**把相位钉在 working（`currentTurnChildCount` 只认 `created_at >= 本回合起点`）。
- reload：`rootTurnActive=false` ⇒ idle；即使被迫进入相位，`turnStartAtMs=null` ⇒ working（不闪 preparing）。

### C-2 ghost 交互（module12 view，V 叶单写）

- `IntentGhostVM` 增 `slot: number`（ingest 时单调分配；并发 ghost 各自固定槽，新增 ghost 不移动既有 ghost）。
- hover：5–6 条「正在链接集群拟态神经…」轮播（文案集 `GHOST_HOVER_COPY`，与 CP-V P-3「文案集」一致，不得自创与人类语义冲突的文案）；`prefers-reduced-motion: reduce` ⇒ 静态首条（仍可见，不丢反馈）。
- 不可点击：无 `onClick`；立方体表面 `pointer-events:none`；仅 hover 命中区 `pointer-events:auto`。
- slot 固定：`x/y` 在 ghost 生命周期内恒定（无位移动画）；替换 = 同帧移除（P-1 已实现）。
- DOM：`data-r9-ghost-hover` / `data-r9-ghost-copy-index` / `data-r9-ghost-copy`（add-only）。

### C-3 usage（宿主 H 装配 + view V 呈现）

- 宿主扫描当前 topic 的 **tool block**（`type===TOOL`，`toolName==='task'`）的 `input/arguments.task_id`：**object 与 JSON 字符串双形态**；非法/缺失跳过。
- 回合归属：按消息顺序定位该 block 所在消息 → 落在哪两个 `rootTurn.boundaries` 之间（最后一个 `originInputId` 的消息索引 ≤ 该消息索引）。`turnId = originInputId`（本版回合身份 = 因果原点，不新增 turnKey）。
- `atMs` = block.createdAt（真实 task 调用时间）；`endedAtMs` = 下一回合起点（历史回合）或 `null`（当前回合未结束 ⇒ 工时 null）。
- `children` 注入：`{childSessionId, createdAtMs: Date.parse(child.created_at)}`（防 origin 误标）。
- 当前回合可见性：当前回合若复用了旧 child，则**把该 child 加回当前树**（nodeId 仍 = `childSessionId`，不改 id 空间），并以 `annotateUsageNodes` 标注 `instanceId`。
- 详情 / 导航 / 终止：一律解析到 `childSessionId`（`sessionIdOf(nodeId)` 单点解析器；nodeId 就是 childSessionId，解析器为防御性单一入口）。
- HUD 工时：当前回合存在 usage 实例时，复用 child 的工时 = **usage 区间或 null**（不得用旧 `created_at`）；未知则从聚合中剔除（不得伪 0）。
- 归档：`buildTurnArchive` 入参保持真实 id 子集（不注入复用节点），因此不抛；跨回合分组证据 = `planUsageInstances().instances` 的 `instanceId` 集合交集 0（V3 断言）。

### C-4 探针（P 叶单写，`test_reports/**` only）

- V2a 相位取数：面板关闭读 `[data-r9-entry-phase]`（入口 chip 常驻），面板打开再读 `[data-r9-root-phase]`；**两种取数必须在同一案内交叉验证**。
- 面板关闭时 `[data-cluster-node]` 恒 0 属预期（陷阱 7），不得当产品红。
- 每案器械自检（CDP / 锚点命中 / 注入回读 / 端口 owner v4+v6 去重）+ 红先证两跑制；不成立 ⇒ `undecidable`。
- V2b 6 例：替换后 ghost=0/real=1、reveal 前 start⇒0、超时 3s⇒0、restored⇒0、治理⇒0、2 并发⇒2 且各自替换。

## 三、写面互斥

| 写面 | owner |
|---|---|
| `cherry/.../ClusterTreeTrigger.tsx` / `useClusterIntentBridge.ts` / 新建 `useClusterUsageInstances.ts` / 对应测试 / `vitest.config.ts` 一行登记 | **H（R9 lead 本人）** |
| `modules/模块12/src/view/**`（含新增 `usageView.ts`、barrel） | **V 叶** |
| `modules/模块12/src/domain/**` | 冻结（只读） |
| `test_reports/f27/r9/probes/**` | **P 叶** |
| `test_reports/f27/r9/t3t5/**`、`live/**` 汇总 | R9 lead |

## 四、调度

| 组 | 类型 | 内容 | 产出 |
|---|---|---|---|
| H | 主线程（lead 本人） | 根相位真实活跃源 + 回合级 progress + usage 宿主装配 + HUD + 测试 | 代码 + `evidence/h_report.md` |
| V | general 叶 | ghost hover/slot + usage 呈现 props + 测试 | 代码 + 报告 |
| P | general 叶 | V2a 标定探针 + V2b 6 例 conductor + 红先证 | 探针 + 报告 |
| G | GN-004 | G-T2b（任何 live 前独立审查） | 审查结论 |
| L | 等待 dev-14 | V2a→V2b→V3→V4 live | live JSON |

## 五、live 门（未过则不得跑 live）

1. H/V 代码 + 通道 A 绿；
2. P 探针静态自检绿 + 红先证存档；
3. GN-004 G-T2b 无 P0；
4. dev-14（5187/9347/23347）就绪 + bundle 指纹 + 窗口内无 HMR。
