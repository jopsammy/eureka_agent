# f27 · agent 集群树 · 结构面拓扑（topology.md）

> **V10.3 冻结覆盖（2026-10-23，人类批准）**：V10.3 冻结样张生效后，旧 WP-A~F 的视觉/交互写面不再是正式工程执行单元；新拓扑**已裁计划**为 **R0 契约/红基线 → R1 状态真相 → R2∥R3 终止与回合/治理 → R4 视觉集成 → R5 双通道/人类门**（组级 G0~G6 由子代理承载，主线程只调度/人类门）；**R0-M13 修订包已交付（G0-r2）；GN-004 阻断 P0/P1 修复批已落、待复审；R0-M13 已闭合（警示放行级）；R1~R5 未启动**。**H1=A / H2=E（原子终止帧 = 单条 `TerminalRecord`）/ H3=D（originInputId 因果原点）/ H4=A（root 窄例外）已裁。**工作图、写面、依赖、冲突图与串并行矩阵见 [w1b_topology_reoptimization.md](file:///d:/eureka_agent/test_reports/f27/redesign/w1b_topology_reoptimization.md)；人类裁决/波次见 [20261023_模块0_V10.3冻结与W1β波次重排.md](file:///d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md)。**旧 f27 topology 的 WP/CP 表保留为历史，不得再作为 V10.3 执行判据。**

> **M13 覆盖（2026-10-23 已裁；G0-r2 修订批同步）**：终止语义 = 单条 **`TerminalRecord`**（`frameId / idempotencyKey / targetSessionId / parentSessionId / scope / affected / actor / state / cause / requestedAt / confirmedAt / evidence / note? / tags? / reasonCode?`），载体 = **`ClusterTerminateResult.record`**；M2（task error/tool_result）/ M3（后台 task-result continuation）/ M4（terminate IPC）/ M9/M10（事件/状态）均为**同一 record 的投影**；C2/C3 **不再分 frame/receipt 两套**；`parentProjection` 常量（`userMessagesAdded=0` 等）**下沉为测试断言，不作 schema 字段**；**UI 单步 terminate（一次携带 `note/tags/reasonCode`），不再第二步 `sendParentMessage`**；`subagent_state` **不加** `cause`，`subagent_signal` **不加** terminal。（本文旧称「原子终止帧」= 单条 `TerminalRecord` 的同义表述，不另有独立 frame/receipt 语义。）

> **H4=A（措辞修正）**：仅 root 自身 continuation 可以走 user message；**禁止 child→parent 的裸 user prompt；允许结构化 terminal projection / tool_result / frame**。M3 后台注入必须是 kernel 生成的 task-result continuation（`synthetic:true` + `taskResult:true` + `frameId`），不是 child→parent 裸 prompt。

> **委派与审查口径**：本文件中的 `parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → opencode `general`；`general` 可并行、可嵌套（`task` 权限 allow，`subagent_depth` 已启用）；不得据此断言「无 Task 工具」或「不能嵌套」。子代理可在自身委派范围内自行发起并闭环 GN-004 审查；不得越级自行宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接。

> **锚位**：S5 支线 f27 的**四锚点之「结构面」**（定形=spec.md / 结构=本文件 / 执行=tasks.md / 证据=checklist.md）。
> **定位**：承载 f27 的**工作图 / 点级矩阵（工作包级） / 冲突图 / 最大独立集 / 委派 / 调度设计**。读者 = 调度者（主线程）与 GN-004。**技术设计不混入本文件。**
> **生命周期**：滚动；变更走 append 区（§十四），不覆写已闭合结论。
> **纪律**：本层拓扑**必须与 S5 的「波次图」异质**——S5 上层规划可波次化；**f27 是落地支线，必须工作包化**（点=最小可独立闭合交付单元）。依据 `03_S5规划优质实践记录.md §6.3/§6.4`。
> **依据**：`02_S5_Spec方法论建设总纲.md` §4.6（拆点四步）/§4.7（自检 A–E）/§4.8（集群树构造 F 组）/§3.5（准入三问）；`AGENTS.md §4.16`（宽度以资源余量为准，不设固定上限）。
> **修订记录 v1（2026-10-15）**：初版——工作包 A–F、六列矩阵、冲突图、最大独立集、调度、逐工作包 brief、回退、证据落点。
> **修订记录 v2（2026-10-15）**：GN-004 T1 警示放行修正——§三 口径改「分层/关键路径宽度」（MIS=4 / 调度宽度=3，附 D-IS1 调度理由）+ §九-B4 同步；WP-C 挂点收敛为 `AgentNavbar`（`AgentChat` 非 §5.3 登记交集）+ §二/§十二 同步；WP-B/WP-C brief 增 `[V]` 价值判断节点。
> **修订记录 v3（2026-10-16）· 写法归一（结构统一 v-next）**：按 `.trae/specs/s5-finalization/_统一写法规范.md` §一 重排为 15 节——补「〇 支线定位」；**新增 §一 工作图总览 + mermaid 委派拓扑图**（实线=严格依赖、虚线=接口依赖；原技术文本无图）；术语按规范 §三 统一；「独立闭合判据」按规范 §四 EARS 化。**语义不变**：工作包（6）/判据数值/独立集双口径（**MIS=4、调度宽度=3**）/冲突边逐条一致。

---

## 〇、支线定位（一个「整体方案」）

**一句话主题**：agent 集群树——把委派区从**列表**升级为**可点进 / 可终止 / 可上级留言**的**集群树视图**；含数据/布局纯函数、树可视组件、入口按钮+呼吸态、终止+上级留言、性能跟手路径、跟手基准+双通道证据。

**为何本单元不可再拆**：集群树六面**须融汇贯通**——数据/布局（WP-A）是树可视（WP-B）、入口呼吸态（WP-C）、性能窗化（WP-E）的**同一模型源**（禁第二套状态/身份判定源，I2/I3）；终止+留言（WP-D）经同一 hook+IPC 契约闭合；性能（WP-E）在渲染层共享 WP-B 的 Node/契约。若拆为多条支线，必然出现「模型双源 / 树与身份两套判定源」，违反「一个**整体方案** = 一条支线」原则。故 f27 **内部只做工作包级并行委派（扁平）**，不再上拆支线；基座为**已闭合**的 F18/F19/F20 委派区。

**单元级回退**：F18/F19/F20 委派区现状（见 §十）。

---

## 一、工作图总览（含委派拓扑图）

- **根（本支线）**：f27「agent 集群树」——**一个「整体方案」**（集群树视图 + 点进 + 终止+上级留言 + 性能 + 呼吸态，须融汇贯通）。
- **工作包（WP）**：**6 个（WP-A~WP-F）**，每个 = 最小可独立闭合交付单元。
- **中层**：本支线**不设独立中层**（扁平即成立——6 工作包规模不足以让中层净收益 > 开销；反模式"空壳层"规避见 §七）。

**委派拓扑图**（**实线 = 严格依赖边；虚线 = 接口依赖边**；调度边不入图，见 §六）：

```mermaid
flowchart TD
  R["f27 root（agent 集群树）= 一个整体方案"]
  A["WP-A 数据/布局纯函数"]
  B["WP-B 树可视组件"]
  C["WP-C 入口按钮+呼吸态"]
  D["WP-D 终止+上级留言"]
  E["WP-E 性能跟手路径"]
  F["WP-F 跟手基准+双通道证据"]
  R --> A
  A --> B
  A --> C
  A --> E
  B -.-> C
  B -.-> E
  B -.-> D
  B --> F
  C --> F
  D --> F
  E --> F
```

**工作包清单（文本对应图）**：WP-A 数据/布局纯函数 · WP-B 树可视组件 · WP-C 入口按钮+呼吸态 · WP-D 终止+上级留言 · WP-E 性能跟手路径 · WP-F 跟手基准+双通道证据。

---

## 二、从交付物反推拆点（§4.6 四步）

> 按 §4.6「从交付物到点」：**先列交付物**（spec §六 输出契约的产出物），**每个交付物 = 一个点候选**，再经**闭合检验**（写得出独立闭合判据）+ **粒度双界**（E1）落到工作包。**跑测不与代码分离**（跑测是点的闭合判据，合体或显式串行）。

**交付物 → 工作包 映射**：

| # | 交付物（spec §六） | 工作包 |
|---|---|---|
| 1 | 集群树视图模型 + 布局纯函数 | **WP-A** |
| 2 | 树可视化组件（点进 + 状态条） | **WP-B** |
| 3 | 入口按钮 + 呼吸态 + 面板外壳 | **WP-C** |
| 4 | 终止回执（V10.3）（动作 hook + 薄 IPC） | **WP-D** |
| 5 | 性能路径（虚拟化/窗口容器） | **WP-E** |
| 6 | 双通道证据 + 基准 | **WP-F** |

**粒度双界**：下界 L_min = 可独立判定（如"一行对不对"不合格 → 布局/统计整体为一个点）；上界 S = 单闭合单元/单上下文可稳定完成（大 N 渲染与窗化拆为 WP-B / WP-E）。六个点落在 [L_min, S] 内。

---

## 三、点级矩阵（工作包级 · 六列）

> 六列：**写面〔文件/函数/区段〕 · 装置 · 依赖 · 验证批次 · 上下文 · 独立闭合判据**。无"待定"。

| 工作包 | 写面（文件 / 函数 / 区段） | 装置 | 依赖 | 验证批次 | 上下文 | 独立闭合判据 |
|---|---|---|---|---|---|---|
| **WP-A**<br>数据/布局纯函数 | `services/subagent/clusterTree.ts`（新）：`buildClusterTree` / `clusterActivity` / `layoutClusterTree` / 类型 `ClusterTreeVM` `ClusterTreeNodeVM` `ClusterStats` `ClusterTreeLayout`；`services/subagent/__tests__/clusterTree.test.ts` | vitest（renderer node 纯函数） | 只读消费 `subagentTree.ts` / `subagentState.ts` / `subagentSpec.ts`；无前置点 | **V-A** 单测 | 可隔离 | 当给定 forest+registry，`buildClusterTree` 产出的 `stats` 应与状态机投影同口径，以便按输入复算核对；当同一输入重复调用 `layoutClusterTree`，应产出同输出（纯函数）；当运行 vitest，套件应全绿 |
| **WP-B**<br>树可视组件 | `pages/agents/components/ClusterTreePanel.tsx`、`ClusterTreeNode.tsx`（新）；`components/__tests__/ClusterTree*.test.tsx` | renderer-browser project（真实 Chromium headless） | **严格依赖 WP-A**（消费模型/布局 API） | **V-B** 组件 | 可隔离 | 当 browser 渲染 N 节点，应产出对应 DOM；点击节点应聚焦居中 + 打开节点卡（DOM 断言）；点“跳转会话”才 emit `NAVIGATE_SUBAGENT` 且真实 `session_id` / `navChain` 完整；状态统计行 `data-*` 文本应匹配 |
| **WP-C**<br>入口按钮 + 呼吸态 | `pages/agents/components/ClusterTreeTrigger.tsx`（新）；挂点：**`AgentNavbar`**（S5 §5.3 登记交集）**一处**；`__tests__/ClusterTreeTrigger.test.tsx` | renderer-browser project | **严格依赖 WP-A**（`clusterActivity` 判定）；**接口依赖 WP-B**（面板 props，冻结后可 [P]） | **V-B** 组件 | 可隔离 | 当 browser 下无活跃，应为灰占位且不呼吸（data-attr）；当模拟 over-threshold，应呈呼吸态（data-attr）；当点击，应开关面板 |
| **WP-D**<br>终止回执（V10.3） | `pages/agents/hooks/useClusterTreeActions.ts`（新）；主进程 `main/services/agents/services/channels/sessionStreamIpc.ts`（新 channel 段）+ `EurekaAgentService.ts`（结构化回执段）；`preload/index.ts`（新方法段）；`__tests__/useClusterTreeActions.test.ts` + 主进程渠道测试 | 主进程测试（rolldown-vite alias 替换）+ node | 契约前置（IPC 载荷冻结）；消费既有 stop 链（`interruptGovernanceChild`） | **V-A** 单测 | 可隔离 | 终止应产出结构化 `tool_result` 回执字段齐备；**父会话 user 增量=0、parent_interrupted=false、prompt 调用=0**；当 actor 越权，应 fail-loud；H2=E 原子终止帧（不再有独立留言通道） |
| **WP-E**<br>性能跟手路径 | `pages/agents/components/ClusterTreeViewport.tsx`（新）——虚拟化/窗口容器（rAF 节流 + 窗口上限）；`__tests__/ClusterTreeViewport.test.tsx` | renderer-browser project | **严格依赖 WP-A**（布局坐标）；**接口依赖 WP-B**（Node 作 renderItem，冻结后可 [P]） | **V-B** 组件 + **V-D** 基准 | 可隔离 | 当大 N 下渲染，DOM 渲染节点数应 ≤ 窗口上限；当走交互路径，帧率/延迟应达标（阈值见 WP-F/checklist） |
| **WP-F**<br>跟手基准与双通道证据 | `test_reports/f27/**`（证据域，非代码写面） | renderer-browser + CDP（MDLT）+ 基准探针 | WP-B/C/D/E 落地（被测对象）；测试意图隔离启动 | **V-C** MDLT + **V-D** 基准 | 可隔离（隔离启动） | 当大 N 运行，帧率/交互延迟应达标；器械自检应成立 + 红先证两跑（RED 期望 `AssertionError` + GREEN 通过） |

> **验证批次口径**：V-A = 纯函数/主进程单测；V-B = renderer-browser 组件（合并一次启动跑 B/C/E）；V-C = MDLT 活测（提示词注入 → 端到端逐环机判）；V-D = 大 N 性能基准（独占窗口）。

---

## 四、冲突图（工作包级 · 边型四分类）

> 边分类规则依 §4.6。**共享装置 = 调度边（非必然串行）**；**严格依赖 = 阻断性门禁**；**接口依赖 = 并行边 + 风险标注**（接口冻结后可并行）。

| 边 | 型 | 依据（可复算：文件/装置/接口） |
|---|---|---|
| **A → B** | **严格依赖** | B 无 `ClusterTreeVM`/`ClusterTreeLayout` 即无渲染输入（前置产出是后续逻辑输入） |
| **A → C** | **严格依赖** | C 的呼吸态判定唯一源 = A 的 `clusterActivity(stats)` |
| **A → E** | **严格依赖** | E 的窗化需 A 的 `layoutClusterTree` 坐标 |
| **B → C** | **接口依赖（并行边 + 风险）** | C 面板外壳挂载 B 内容组件；只依赖 **props 契约**（冻结后可 [P]，风险=接口漂移） |
| **B → E** | **接口依赖（并行边 + 风险）** | E 注入 B 的 `ClusterTreeNode` 作 `renderItem`；只依赖**组件签名契约** |
| **B → D** | **接口依赖（并行边 + 风险）** | B 节点上的终止/留言按钮调用 D 的 `useClusterTreeActions` hook；只依赖**hook 签名契约** |
| **B / C / E ↔ renderer-browser 装置** | **调度边** | 三者共用同一浏览器 project → 合并测试批次，不并列起多个浏览器实例 |
| **C 挂点 ↔ f25/f26/f29** | **跨支线写面（占位避让）** | 共享 `AgentNavbar`（S5 topology §5.3 登记的 f27 交集；`AgentChat` 未登记，非 f27 挂点）；文件级隔离 |
| **D ↔ 主进程 bundle** | **调度边** | 主进程改动不热加载 → 改后受控重启 dev（`AGENTS.md §4.13` 陷阱⑤） |

> **无"未归因"边**：每条严格依赖边均答"若并行，具体坏在哪（B/C/E 拿不到 A 的模型即无法闭合）"；接口边均以**可冻结契约为依据**，非裸声明。

---

## 五、最大独立集（MIS）+ 宽度声明

> **前置：契约冻结门**（见 §六）。冻结三张接口后，按"写面不相交 + 无严格依赖 + 装置可共存/已调度"复算。
> **口径声明（v2 修正）**：本节区分两个口径——**全域最大独立集（MIS，图论上界）** 与 **分层/调度批次宽度（本支线实际排程）**。二者不等价，**不得混称"最大独立集宽度"**。

**① 全域最大独立集（MIS，接口冻结视图）**：

| 集 | 工作包 | 独立性依据 |
|---|---|---|
| **MIS** | **{WP-B, WP-C, WP-D, WP-E}** | A 完成后，B/C/D/E **两两之间只有接口边（可 [P] 并行边）或调度边，无任何严格依赖** → 可共存于同一并行集 → **MIS 宽度 = 4** |

**② 宽度声明（双口径）**：

- **全域最大独立集宽度 = 4**（`{WP-B,WP-C,WP-D,WP-E}`，图论上界）。
- **分层 / 关键路径宽度 = 3**（= max(|IS1|,|IS2|,|IS3|) = |IS2|，本支线实际排程的并行度；分批见 §六）。

二者口径不同：**MIS 宽度是图论上界**，**分层宽度是本支线实际排程的并行度**。宽度均为**工程参数**（依 `AGENTS.md §4.16`：资源护栏不构成并行度上限；s0203/`rules-0 §四-4` 的 ≤2/≤3 已被 §4.16 取代，S5 topology §5.2 同口径）。

**B4 独立集口径校验**：MIS = `{B,C,D,E}`（宽 4）成立——B/C/D/E 两两无严格依赖（组件/hook 契约已冻结），**无无冲突点被人为放进不同批次**；本支线调度宽度 3 为 MIS 上界内的自愿降载（D 前置 IS1，理由见 §六）。

---

## 六、调度设计

### 6.1 契约冻结门（前置：使接口依赖边可 [P]）

> 目的：使 IS2 = {B,C,E} 的接口边成为**可 [P] 的并行边**。冻结为**类型/签名层**（写在 WP-A/WP-D 的类型文件首部即可，不作独立交付物）。

| 契约 | 内容 | 冻结落点 |
|---|---|---|
| C1 树视图模型 | `ClusterTreeVM { rootId; nodes: Record<id,ClusterTreeNodeVM>; order: string[]; stats: ClusterStats }`；`ClusterTreeNodeVM { id; parentId; depth; rootId; originInputId; role; state; displayName; children; terminated }`；`originInputId` 为 H3=D 因果原点（可空 → `unassigned`） | WP-A `clusterTree.ts` 类型导出 |
| C2 面板/触发 props | `ClusterTreePanel({ vm, layout, actions, onNavigate })`；`ClusterTreeViewport({ vm, layout, renderItem, windowLimit })`；`ClusterTreeTrigger({ active, open, onToggle })` | WP-B/E/C 组件签名（首行冻结） |
| C3 动作 hook + IPC 载荷 | `useClusterTreeActions(actorSessionId): { terminateNode(id, scope, options?: { idempotencyKey?; note?; tags?; reasonCode? }) }`；**M13/H2=E**：单次 terminate 产生**一条 `TerminalRecord`**（响应载体 `ClusterTerminateResult.record`），**不再有 `sendParentMessage` 独立方法/第二步**；IPC 载荷 `{sessionId, scope, actorSessionId, idempotencyKey?, note?, tags?, reasonCode?}`；`reasonCode` 仅 4 个字面量 + null（`direction_drift / insufficient_evidence / human_withdrawal / human_note`） | WP-D hook 签名 + preload 方法签名 |

> **注**：C3 的 IPC 载荷若被判为 eureka 独有 schema（§4.12），权威定义**走 s0601**（spec §五 输入 7 / §九）——此为**接口前置依赖**，f27 不写 `public/`。**H2=E 的父留言端点（`ClusterParentMessageRequest/Result`）属 legacy 冲突面：R0-3 登记 s0601 删除/废弃；R2 前不得作为生产通道。**

### 6.2 分层 / 调度批次（本支线排程选择）

| 批次 | 工作包 | 排程依据 |
|---|---|---|
| **IS1** | **{WP-A, WP-D}** | 写面不相交（A=`services/subagent/`；D=`pages/agents/hooks` + 主进程 + preload）；**无相互依赖**（D 用既有 stop IPC，不经 A） |
| **IS2** | **{WP-B, WP-C, WP-E}** | A 完成后；B/C/E 之间为**接口边**（组件/hook 签名冻结 → 各以 stub 开发），写面**文件级隔离**（B=`ClusterTreePanel/Node`；C=`ClusterTreeTrigger`+挂点；E=`ClusterTreeViewport`）；装置同属 renderer-browser → **合并测试批次**可共存 |
| **IS3** | **{WP-F}** | 被测对象（B/C/D/E）就位后 |

### 6.3 D 为何置于 IS1（而非 MIS 中的 IS2）——调度理由

①D 与 A **无任何边**（连接口边都没有：A 是 `services/subagent/` 纯函数，D 是 hook + 主进程 + preload），**最早可行起点即 IS1**，前置可缩短关键路径；②D 含**主进程改动（须受控重启 dev）**，前置到 IS1 可使其重启窗口与 IS2 的 renderer-browser 批次**错峰**（§四 `D ↔ 主进程 bundle` 调度边）；③D **不被任何后继严格依赖**（F 只依赖其产物落地），早完成不外溢。故**调度批次取 IS2=3**，是在 **MIS 上界（4）内的自愿降载**，**非"未取最大独立集"**。

### 6.4 保守串行视图（风险对冲）

若接口冻结不充分（接口漂移风险高），退化为 `{A,D} → {B} → {C,E} → {F}`（宽度 2）——**这是允许的降级**，因为它以"接口未冻结"为真实依据。

### 6.5 共享装置调度 / 验证批次合并

- **renderer-browser 装置**：WP-B/C/E 共用同一浏览器 project → **合并测试批次**，不并列起多个浏览器实例（§四「B/C/E ↔ renderer-browser 装置」调度边）。
- **主进程 bundle**：WP-D 改动不热加载 → 改后**受控重启 dev**（`AGENTS.md §4.13` 陷阱⑤；§四「D ↔ 主进程 bundle」调度边）。
- **验证批次合并**：V-B 一次启动跑 B/C/E（见 §十一 C2）。

---

## 七、委派结构与深度（准入三问 + 深度自定）

- **根**：主线程（受人类指挥）——全局定形、工作包切分、接口冻结、预算与调度（spec §八）。
- **分支（中层）**：**f27 内部不另设中层**——工作包 A–F 各自过**准入三问**后**扁平管理**（根直接委派到工作包）。理由：f27 规模（6 工作包）不足以让中层净收益 > 开销；**避免空壳层**（§4.8 反模式）。
- **工作包**：A–F（= 单点工作包；干净 / 上下文可隔离 / 闭合判据明确）。
- **嵌套允许**：WP-B（树可视）**内部允许再拆**（节点绘制 / 状态条 / 点进接线 / 终止+留言按钮位置）——**指示性**，由执行者二次细化时自定（S5 裁决㉔：深度不在 S5 层固定）。

**准入三问（建层资格，各工作包为单点工作包，此处仅证 f27 不建中层）**：

| 拟建层 | 闭包证据 | 接口证据 | 净收益 | 结论 |
|---|---|---|---|---|
| f27 内中层 | 有（工作包已各具闭合判据） | 有 | **净收益为负**（6 叶规模小；建层=增加父层开销） | **不建中层（扁平）** |

---

## 八、逐工作包委派就绪 brief（+ 回退点 + 证据落点）

> 每个工作包可直接交付执行 agent 开工（委派就绪三准绳：任务干净 / 上下文可隔离 / 闭合判据明确）。brief 五要素 = **边界 / 接口 / 判据 / 禁区 / 前置**；回退点见 §十，证据落点见本节末表。

**WP-A 集群树数据/布局纯函数层**
- **边界**：只写 `services/subagent/clusterTree.ts` + 其单测；只读消费 `subagentTree/subagentState/subagentSpec`。
- **接口**：产出 C1（`ClusterTreeVM` 等类型 + 三函数）。
- **判据**：单测全绿；统计与状态机投影同口径（可复算）；布局纯函数。
- **禁区**：禁止新建状态/身份判定源（I2/I3）；禁止读文件/网络（纯内存）。

**WP-B 树可视化组件（V10.3：聚焦+卡+跳转；历史 WP 仅回溯）**
- **边界**：只写 `ClusterTreePanel.tsx` / `ClusterTreeNode.tsx` + browser 测试。
- **接口**：消费 C1；按 C2 暴露 `ClusterTreePanel` props；点击=聚焦+开卡；“跳转会话”才走 `NAVIGATE_SUBAGENT`（真实 `session_id`，I4）。
- **判据**：F1/F2（渲染树 + 聚焦/开卡 + 真实 session 跳转 + 统计行）。**[V] 无图例 + 状态语法 + 标签预算 = 价值判断**；图例多套呈选已取消 → 进入人类活测前须过 **GN-004 + AskUserQuestion 双闸门**。
- **禁区**：禁止自定义审批/导航；禁止就地硬编码 role 视觉（查 `subagentVisual` 表）；状态一律经投影。

**WP-C 入口按钮 + 呼吸态 + 面板外壳**
- **边界**：只写 `ClusterTreeTrigger.tsx` + 一处挂点 + browser 测试。
- **接口**：消费 A 的 `clusterActivity`；按 C2 暴露 trigger/panel 挂载；复用 `RunningPulse`。
- **判据**：F5 + 面板开关（F2 外壳）。**[V] 呼吸态触发阈值 = 价值判断**（暂定 over-threshold，坐签③定）→ 过 **GN-004 + AskUserQuestion 双闸门**。
- **禁区**：挂点触碰 `AgentNavbar` 须**占位避让**（I9；`AgentChat` 非 S5 §5.3 登记交集，不列为挂点）；呼吸态判定唯一源在 A，不得就地判定。

**WP-D 终止回执（V10.3；历史 WP 仅回溯）**
- **边界**：只写 hook + 主进程渠道段 + preload 段 + 单测。
- **接口**：按 C3；终止复用既有 stop 链（I5）；H2=E 原子终止帧（子终态 + 父级 terminal 投影同帧）；父会话零 user message。
- **判据**：F3/F4（3 预设+自定义+无理由；父 user diff=0；越权 fail-loud）。
- **禁区**：禁止绕过协调器直杀进程（I5）；无理由必须可确证；不得向父会话注入 user message。

**WP-E 性能跟手路径（虚拟化/窗口）**
- **边界**：只写 `ClusterTreeViewport.tsx` + browser 测试。
- **接口**：按 C2 接收 `renderItem`（B 的 Node）；消费 A 布局。
- **判据**：DOM 节点数 ≤ 窗上限；大 N 帧率/延迟达标（阈值 = WP-F 标定）。
- **禁区**：不得改变树的语义数据（窗化只在渲染层，omitted 显式不静默丢）。

**WP-F 跟手基准与双通道证据**
- **边界**：只写 `test_reports/f27/**`（证据域）。
- **接口**：消费 B/C/D/E 落地产物。
- **判据**：F6 + 双通道全绿 + 器械自检 + 红先证两跑。
- **禁区**：禁止用"UI 点选通过"代替行为系统活测（`AGENTS.md §4.13`）；探针须带无窗旗标 + 内建 deadline（§4.16）。

**逐工作包证据落点（双通道）**：

| 点 | 通道 A（过饱和机械化） | 通道 B（MDLT：提示词注入 → 端到端逐环机判） | 证据落点 |
|---|---|---|---|
| WP-A | 单测（模型/布局纯函数；边界：孤儿/环/大 N） | 注入 2–3 subagent 委派 → 打开树 → DOM 统计 vs 状态机 running 计数**一致** | `test_reports/f27/wp-a/**` |
| WP-B | browser 组件测试 | 点击 = 聚焦+开卡；点“跳转会话” → 真实 `session_id`（DOM `data-nav-current` 校验） | `test_reports/f27/wp-b/**` |
| WP-C | browser（灰/呼吸 data-attr） | 活跃时按钮呼吸 data-attr + 点击开关面板 | `test_reports/f27/wp-c/**` |
| WP-D | 主进程单测 + hook 单测（回执字段） | 注入委派 → 树上终止节点 → 子会话终态 + **父会话 user 增量=0** + 结构化回执 | `test_reports/f27/wp-d/**` |
| WP-E | 大 N 基准（帧率） | 大 N 下交互延迟（展开/平移）机判 | `test_reports/f27/wp-e/**` |
| WP-F | 汇总基准复跑 | 全链 MDLT（多委派 → 开树 → 聚焦/开卡 → 真实跳转 → 终止回执） | `test_reports/f27/bench/**` + `.../mdlt/**` |

**红线**：每案**器械自检**（观测动作发生性断言：reload/DOM/注入/进程 四类）+ **红先证**（两跑制）；不成立 → 判"当前不可判定"，不得报产品红/绿。

---

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| WP-A → WP-B/C/E | `ClusterTreeVM` / `ClusterTreeLayout` / `clusterActivity` | — | `services/subagent/` |
| WP-B → WP-C/E | `ClusterTreePanel` / `ClusterTreeNode` 组件签名 | WP-A 模型 | 组件 props |
| WP-B → WP-D | 终止/留言按钮的调用点 | `useClusterTreeActions` hook | hook 签名 |
| F18/F19/F20 → f27 | 委派区现状（森林 / 状态机 / 中止 / 导航） | 已闭合 | cherry `pages/agents`、`services/subagent` |
| f29 → f27 | 子会话命名（displayName 增强） | 非阻塞 | 会话显示名 |
| s0601 → f27 | 留言 IPC 载荷契约（若新 schema） | 接口前置 | `public/schema/`（**f27 不写**） |

---

## 十、失败回退锚点

| 点 | 失败回退点 |
|---|---|
| WP-A | 删除 `clusterTree.ts`（新文件，无既有资损） |
| WP-B | 回退到 F18 委派列表现状（无树组件） |
| WP-C | 回退到无入口按钮现状（挂点还原；占位避让解除） |
| WP-D | 回退到 F20 现状（**终止已有**；留言作废，I6 终止不依赖留言） |
| WP-E | 回退到 WP-B 默认渲染（限量展开替代窗化） |
| WP-F | 证据作废，重开基准 |

**支线级回退**：回退 **F18/F19/F20 委派区现状**（S5 topology §九 f27 行）。

---

## 十一、树级自检 A–F

- **A 结构完整**：A1 判据 F1–F6 ↔ 工作包 A–F 双向覆盖 ✅（见 checklist §一）；A2 六列填满无"待定" ✅；A3 边标型 + 依据 ✅。
- **B 并行合理性**：B1 IS2 逐对无冲突（写面不相交 + 无严格依赖 + 装置合并）✅；B2 严格依赖边归因（A→B/C/E 答"拿不到模型即无法闭合"）✅；B3 逐点扫"未归因严格依赖"——无 ✅；B4 独立集口径校正 ✅（**全域 MIS = {B,C,D,E} 宽 4**；本支线**分层/调度宽度 = 3**（D 前置 IS1），为 MIS 上界内自愿降载 → 见 §五/§六）。
- **C 调度**：C1 共享装置/写面冲突有调度设计（§六 契约冻结 + §六 装置合并 + §一 C 挂点占位避让）✅；C2 验证批次合并（V-B 一次跑 B/C/E）✅。
- **D 可复算**：D1 矩阵→冲突图→独立集重算一致 ✅；D2 假设清单（§十二）✅——**推断项不得用于合并/拆分**。
- **E 风险**：E1 回退点（§十）✅；E2 重开条件（§十三）✅。
- **F 树级**：F1 准入证据在案（§七）✅；F2 接口表（§九）✅；F3 工作包 = 单点工作包 ✅；F4 无空壳层（不建中层）/无"整体方案拆成多支线" ✅；F5 净收益 ✅；F6 跨簇共享面（C 挂点）有避让设计 ✅。
- **通过标准**：A–F 全过 + 无"未归因" → 可提交 T1。

---

## 十二、假设清单（推断项不得用于合并/拆分）

- **已验证**：F18/F19/F20 已闭合；`subagentTree/subagentState/subagentTerminal/delegationAbort/navPath/subagentBatch/subagentVisual` 在现役代码中存在；`preload.agentSessionStream` 暴露 `interruptGovernanceChild/getGovernanceChildStatus/getGovernanceChildLifecycle`；主进程有 `stopGovernanceChild`（含 subtree 级联）与 prompt 派发路径（`/api/session/:sessionID/prompt`）；`RunningPulse` 组件存在（呼吸点复用）。
- **推断**：f27 内扁平（不建中层）的净收益判断；renderer-browser 可承载大 N 基准；图形化布局（V10.3 等轴测）在 web 渲染下可跟手（**须由 WP-F 基准验证，验证前不得作为拆分依据**）。

---

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| 人类对 V10.3 冻结视觉/交互提出变更（图例已取消，裁决⑱ 不再适用） | 更新冻结样张/ERRATA 后，调整 WP-B/E 视觉与布局契约 |
| 终止帧字段被要求落 `public/schema`（§4.12） | **H2=E 已裁**：终止帧含 `note/tags/reason`，不再有独立留言 API；需要时走 s0601（保持零父 user message） |
| f29 命名落地 | WP-A `displayName` 增强接入（非阻塞） |
| 大 N 基准不达标 | WP-E 窗化策略重评；必要时 WP-B 限量展开 |
| cherry 挂点与 f25/f26/f29 实况冲突 | 重评 §四 跨支线写面边与占位避让 |
| WP-C 实作确需在 `AgentChat` 挂载（新增交集，未登记 S5 §5.3） | 视为**新增交集**：回登 S5 §5.3 文件所有权图后，再评估占位避让（当前 I9 收敛为 `AgentNavbar`） |
| 依赖误判暴露（如 B 组件接口未冻结） | 退化为保守串行视图（§六） |

---

## 十四、变更区（append-only）

- **v2（2026-10-15）· GN-004 T1 警示放行（无 HARD）后就地修正留痕**（与文首「修订记录 v2」一致）：
  - **变更日志**：① §三 口径改「分层/关键路径宽度」（**全域 MIS = 4 / 分层调度宽度 = 3**，附 D 置于 IS1 的调度理由）；② §九-B4 口径同步；③ WP-C 挂点收敛为 **`AgentNavbar`**（`AgentChat` 非 S5 §5.3 登记交集，不作挂点）；④ §二/§十二 同步；⑤ WP-B/WP-C brief 增 `[V]` 价值判断节点（图例/几何风造型、呼吸态阈值）。
  - **影响面**：仅本支线结构面；工作包 A–F 计数不变；独立集/批次结构不变。
  - **回退点**：回退本 v2 条目即恢复 v1 措辞。
- **v2.1（2026-10-15）· 跨单元一致性对账（本轮回灌）**：
  - **变更日志**：**F7**——S5 上游 §5.3 文件所有权图 f27 行原误记 `Sessions.tsx`/`services/subagent/**`，已在上游更正为**实测写面**（`ClusterTreePanel/Node/Trigger/Viewport.tsx` + `useClusterTreeActions.ts` + `services/subagent/clusterTree.ts` 均新建；`Sessions.tsx` 仅只读参照）；本支线 §一（WP-B/C/D/E 写面）为该更正之依据，**本支线内容无需改**。
  - **影响面**：无（本支线侧仅登记上游更正来源）。
  - **回退点**：无代码/结构影响。
- **v3（2026-10-16）· 写法归一（结构统一 v-next）**
  - **变更日志**：按 `.trae/specs/s5-finalization/_统一写法规范.md` §五 执行**外壳归一（仅结构/图/术语/规约句式）**——① 补「〇 支线定位」节（提炼自原 §五 委派结构 + spec，无新语义）；② **新增 §一 工作图总览 + mermaid 委派拓扑图**（原文本无图；实线=严格依赖、虚线=接口依赖，与 §四 冲突图一致）；③ 节号重排为统一 15 节（原「〇 拆点方法说明」→§二、原 §一 矩阵→§三、原 §二 冲突图→§四、原 §三 独立集→§五/§六 拆分、原 §四 契约冻结门→§六.1、原 §五 委派结构→§七、原 §六 brief→§八、原 §七 回退→§十、原 §八 证据→§八 末表、原 §九 自检→§十一、原 §十 接口表→§九、原 §十一 假设→§十二、原 §十二 重开→§十三、原 §十三 变更→§十四）；④ 术语统一（「叶」→「工作包」、「严格依赖（串行边）」→「严格依赖」）；⑤ 「独立闭合判据」列按规范 §四 **EARS 化**（数值/文件名照抄）。
  - **影响面**：仅本支线结构面外壳；**语义不变**——工作包（6）、判据数值、冲突边、独立集双口径（**MIS = {B,C,D,E} 宽 4 / 分层调度宽度 = 3**）逐条不变；无新增/删除工作包。
- **v4（2026-10-19）· F34 联动协同登记（不改基线结构）**
  - **变更日志**：登记跨支线协同 [20261019_模块0_F34F27_集群树仲裁联动协同.md](file:///d:/eureka_agent/.trae/documents/20261019_模块0_F34F27_集群树仲裁联动协同.md)；**仲裁联动设计面停手**（C1 状态模型扩展 / WP-B 仲裁徽标 / WP-D 终止原因扩展）；**基线工作包 A–F、独立集、批次、判据全部不变**。若 D1=A 获裁，仲裁联动作为**追加批 B6**（依赖 f34 C-f34-1 + 接口冻结），不改 C1 `state` 语义（新增可选叠加注记）。
  - **影响面**：仅登记；无工作包增减、无基线排程变化。
  - **回退点**：删除本条即回到 v3；B6 未启动前无代码影响。
  - **回退点**：回退本 v3 条目即恢复 v2.1 外壳（节序与措辞回退；语义本就不变）；**改前全文快照**存 `.trae/specs/s5-finalization/_snapshots/f27_topology.pre-struct-unify.md`。


---

## ???2026-10-25 ???????12 ?? + R5 26 ????append-only?

- **??**??????? `R5-01..R5-26`????? = `test_reports/f27/r5/FIX_SPEC3.md`?
- **P0 ??**?????? + ??? + ??????????????????? host port / VM v2 / TerminalRecord / insets / ??????????????
- **#21 ??**?????? subagent ???**??????**?????? user ????? origin/startedAt?????????????????
- **????**??? `modules/??12_??????`?cherry ??? trigger + Mount + vite alias???12 ?? = `src` ??? cherry ?? + ?? depDag ???????8/9/10 ????
- **??**?R0 ?? ? R1 ??+????#1/#12/#21?? R2 ? owner ???? ? R3 ??/??A ? R4 ?????B + GN-004 + CP-V??? 6 owner / ?12 ??????????????
- **??**?Card/HUD ??? owner ???`#9/#10/#23/#14/#3/#21` ????????old R0-R5 ???? R0-R4 ?????????? R5x ?? tasks ???????
- **??**?R0 ????? cherry ????????

> **编码损坏登记（2026-11-02，不改内容）**：上方 2026-10-25 节原文在落盘时已损失为 ASCII `?` 序列，**无法从本文件自证恢复**；本叶**保留原文、不猜测重写**。语义来源可回查 `.trae/documents/20261025_模块0_集群树模块12抽取与R5收口.md`（§3 26 条分组 / §5 批次 / §7 人类裁决），但**不据此回写原文**。登记来源 = GN-004 P1-8。

## 2026-10-27 R9 拓扑重评前置（未启动）

- 人类反馈锚点 = [20261027_模块0_W1beta_预委派与集群树反馈.md](file:///d:/eureka_agent/.trae/documents/20261027_模块0_W1beta_预委派与集群树反馈.md)。
- **当前拓扑不得直接沿用**：下一 W1-β 接手者必须先按 R9-0 调研（预委派 T1 事件、同 session 跨回合、治理族终止崩溃、T0–T5 复核），再重新评估串并行/嵌套/装置窗口，更新本文件后才可派工。
- 预委派节点与 T4 真 child 的替换关系、临时 id 生命周期、失败消失语义，属于新的结构面；未定稿前不得以“视觉补丁”直接并入。

## 2026-11-01 CP-V 拆分后的门位与依赖（W1-INFRA · append-only）

> **授权**：人类 2026-11-01 批#2 裁决 #3。**本节只追加门位/依赖/回退**，不改 §一~§十四 的既有工作包结构（WP-A~F、MIS、批次、判据全部不变）。
> 口径同步：`checklist.md` 2026-11-01 小节（证据面）/ `tasks.md` 2026-11-01 小节（执行面）/ `spec.md §四` 追加段（定形面）。

### 一、门位（在既有链路上的位置）

```
R4（视觉系统交付）
   │
   ├──► CP-V-Design   ← 可在 B7 门前判（离线；只看材料 + 代码现值对账）
   │        │
   │        ├── GN-004（材料层，执行者在自身委派范围内可发起并闭环）
   │        │
   │        └──► CP-V-Design 缺口补齐批（GN-004 S-3 补登）
   │                 ① 锚点实现或判别式改写（node-kind / turn-visibility / error-boundary / fade-in）
   │                 ② 同帧判据改页内 rAF/MutationObserver 帧级采样（16.7ms）
   │                 ③ SUP-R9-01~08 由「候选未生效」转正式生效或作废
   │
B7 稳定门（f37 spec.md:169 五项同时通过；共享 8770 单窗口，SI 不替代）
   │
   ├──► r9 轮 live 重取（V2a / V2b / V3 / V4）
   │        │
   │        └──► CP-V-Value  ← 位于 B7 → live 重取 → 人类 [V] 之后
   │                 │
   │                 └── GN-004（按需）+ AskUserQuestion 人类 [V]（不可代签）
   │
CP5 人类坐签③（f27+f28 集群+能力体验）→ CP6 交付前 T3 + 人类终审
```

> **三值口径对齐（GN-004 S-3）**：`checklist.md` 把上列 ①②③ 三处缺口计入 **CP-V-Design = 未闭合**（`checklist.md` 2026-11-01 小节 §二/§四）。因此门位图上「CP-V-Design → 缺口补齐批」是**闭合必要边**，不是可选优化；未清 ①②③ 时 CP-V-Design 不得标闭合。

### 二、依赖与冲突口径

| 边 | 型 | 依据 |
|---|---|---|
| CP-V-Design → CP-V-Value | **不构成严格依赖**；为**信息供给边** | Design 产出的 F1/F5 候选是 Value 的裁决输入之一；但 Value 的前置是 B7 门 + live，不是 Design 闭合。二者可并行推进（Design 离线、Value 等窗口） |
| B7 稳定门 → CP-V-Value | **严格依赖（门禁）** | `f37 spec.md:169`：五项同时满足才允许恢复 L2-LIVE；`L2_LIVE.md:106-116` 实证「桥风暴 ⇒ V2a/V2b/V3/V4 未执行」 |
| CP-V-Value → CP5 坐签③ | **严格依赖** | 坐签③ = 体验终审，须有人类 [V] 与真实 live 证据 |
| CP-V-Design ↔ 产品代码 | **只读边** | 本门只做材料对账（`clusterTree.ts` / `labelSolver.ts` / `ClusterTreeTrigger.tsx` 只读），**不改产品代码** |
| CP-V-Design ↔ R9-5 | **弱相关（非同一门）** | R9-5 = 双通道 + GN-004（R9 批次）；Design = 材料可机判 + F1/F5 候选。R9-5 通过不等于 Design 闭合 |

- **共享装置**：无新增装置。全线**离线**（不启 dev / 不跑 CDP），故不产生新的调度边。
- **写面**：本批写面 = `.trae/specs/f27-agent-cluster-tree/**` + `.trae/documents/**` + `test_reports/f27/w1/**`；与 R4/R5 的产物域不交叠。

### 三、回退点

| 点 | 回退 | 触发条件 |
|---|---|---|
| CP-V-Design 材料判定被推翻（GN-004 阻断） | 回退到「CP-V 单门（未闭合）」口径：`checklist.md` 2026-11-01 小节 §一 已保留原行原文，可直接还原为单行 | GN-004 结论 = 阻断且不可就地修补 |
| **CP-V-Design 缺口补齐批未清（①②③）** | 回退点 = **不进入 CP-V-Design 闭合**；维持三值「未闭合」，缺口清单以 `checklist.md` 2026-11-01 小节 §四 为准（GN-004 S-3） | 锚点未实现 / 帧级判据未改写 / SUP 条目仍「候选未生效」任一未清 |
| F1/F5 候选全部被否 | 回退到代码现值（候选 A = 现值，零改动）：`clusterTree.ts:474-478`（threshold=1）、`labelSolver.ts:22-33,63-75`（全屏 8 / compact 0 / cap 8–24） | 人类 [V] 判定「四候选均不可接受」 |
| B7 门长期不过 | CP-V-Value 保持「前置未满足」；**不得**以 SI 私面证据替代共享 8770 单窗口（`f37 spec.md:169`、R-04 执行口径 3） | B7 共享面持续 0/5 |
| live 证据代际混淆 | 回退到 `L2_LIVE.md` 口径；`L_LIVE.md` 一律作历史引文（`L2_LIVE.md:116`） | 发现有人引用第一轮 `observed` 作现状 |
| 拆分后口径漂移（出现第三套解释） | 回退到 `checklist.md` 2026-11-01 小节（唯一口径源）+ 本节门位图 | 四锚出现互相冲突的 CP-V 定义 |
| **CP-V-Design 三项实现缺口未清（2026-11-02 D3 · R-2=①）** | **回退点 = 不进入 CP-V-Design 复审送审**；维持三值「未闭合」，缺口清单以 `checklist.md` 2026-11-01 小节 §六 + §四 为准 | 锚点未实现/未改写 · 帧级判据未改写 · SUP-R9-01~08 仍「候选未生效」——任一未清 |

### 四、三段交接（本节）

- **(1) 工程过程**：读 §十（失败回退锚点）+ §十四（变更区）+ R9 拓扑段 → 读批#2 裁决 #3 → 在文末追加门位图、依赖口径、回退点（不改既有 §一~§十四 语义）。
- **(2) 交接状态**：门位与依赖**已登记**；CP-V-Design / CP-V-Value **均未闭合**；结构面无新增工作包、无新增装置、无新增调度边。
- **(3) 最终结果**：本节为纯追加，既有工作包（6）/ MIS（4）/ 调度宽度（3）/ 判据数值逐条不变；未宣称任何门通过。

### 五、2026-11-02 D3 落裁后的门位（append-only）

> **授权**：人类 2026-11-02「全部批准，按推荐走」→ **D3 = R1-① + R2-①**（`.trae/documents/20261102_模块0_S5W1第二批待裁说明.md:16,149-188`；材料原始登记 `test_reports/f27/w1/CPV_SPLIT_MATERIALS.md §10.2`）。
> **与 §一 的关系**：§一 门位图**原文保留**；本小节是 D3 后的**门位修订**（只追加，不删不改 §一）。

#### 5.1 修订后的门位

```
R4（视觉系统交付）
   │
   ├──► CP-V-Design   ← 可在 B7 门前判（离线）
   │        │
   │        │  【D3 R-2=①】其闭合 = 材料/候选/GN-004 复审 + 三项实现缺口全清：
   │        │      ① 模块12 最小锚点实现（或判别式改写）+ 红先证
   │        │      ② 帧级判据改写（页内 rAF/MutationObserver）+ 红先证
   │        │      ③ SUP-R9-01~08 正式生效或作废
   │        ▼
   │   CP-V-Design 实现补齐批（另叶；离线可达，与 live 无关）
   │        │
   │        └──► GN-004 复审（阻断结论 ses_e68d29ee2ffeYjgQ09LCcxAcMD 仍待复审）
   │
B7 稳定门（f37 spec.md:169 五项同时通过；共享 8770 单窗口，SI 不替代）
   │
   ├──► r9 轮 live 重取（V2a / V2b / V3 / V4）
   │        │
   │        └──► CP-V-Value  ← 判据与前置不变（B7 + live + 人类 [V]）
   │
CP5 人类坐签③（f27+f28）→ CP6 交付前 T3 + 人类终审
```

#### 5.2 依赖口径（D3 后）

| 边 | 型 | 依据 |
|---|---|---|
| CP-V-Design → 三项实现缺口补齐批 | **严格依赖（闭合必要边）** | R-2=①：三项缺口 = CP-V-Design **闭合条件**，未清不得闭合；与 `checklist.md` 2026-11-01 小节 §六 一致 |
| 实现补齐批 → CP-V-Design 复审送审 | **严格依赖** | 缺口清后才能送 GN-004 复审；复审结论仍待另行拉起 |
| CP-V-Design ↔ live / B7 / 共享核 8770 | **无依赖** | Design = 离线判据（材料 + 实现 + 帧级采样）；**不启 dev、不跑 live** |
| CP-V-Value 前置 | **不变** | D3 不吸收 Value 判据、不提前人类 [V] |
| F1 `[V]` 范围 | **收窄为标签预算** | 无图例 / 状态语法 = V10.3 冻结覆盖，移出待裁队列（`spec.md:65` 判据不变） |

#### 5.3 写面提示（给补齐批，非本叶授权）

- 补齐批预计触及 `modules/模块12_集群树可视化/src/**`（锚点实现 / 判据改写）——**属 f27 自身实现归属（I1）**，但仍须**另批派工 + 红先证**，不得由本轮落裁叶直接改。
- 若改用现存锚点（`data-r9-ghost` / `data-r9-pending-intents` / `data-r9-ghost-visibility`），写面可收缩到纯判据层，优先评估该路线。

#### 5.4 三段交接（本节）

- **(1) 工程过程**：读 §一 门位图 + §三 回退点 → 读人类 D3 原文 → 追加本节门位修订 + 依赖口径 + 写面提示；并在 §三 回退点表追加 1 条。
- **(2) 交接状态**：门位修订**已登记**；CP-V-Design = **未闭合**（含三项实现缺口）；CP-V-Value = **未闭合（前置未满足）**；CP-V 整体 = **未闭合**；无新增工作包 / 装置 / 调度边。
- **(3) 最终结果**：纯追加（本节 + §三 一条回退点）；§一 原门位图与既有工作包（6）/MIS（4）/调度宽度（3）逐条未改；未宣称任何门通过。

### 六、2026-11-02 Design 补齐批执行登记（append-only · 门位不变）

> **授权**：D3 = R-1=① + R-2=①。**结论**：本批执行**未改变门位**——CP-V-Design 仍在 B7 之前、仍为「材料/候选/GN-004 复审 + 三项实现缺口」的合取门；无新增工作包 / 装置 / 调度边。

| 项 | 状态 | 证据 |
|---|---|---|
| ① 锚点实现 / 判别式改写 | **清** | `test_reports/f27/w1/design_gap_close/DISCRIMINATOR_MAP.md`；未实现依赖 30 → 0（`BEFORE_AFTER.md`） |
| ② 帧级判据改写 | **部分清（离线）** | `frame_probe_design.md`；`RED_FIRST.md`（**40 / 19 RED / 21 GREEN / 0 failed**）；5 项判据已实装；运行态未执行 |
| ③ SUP-R9-01~08 定态 | **未清（≥2 子项）** | `SUP_R9_DISPOSITION.md`；SUP-R9-01 呼吸 + SUP-R9-05 淡入待实现 |
| 门位变化 | **无** | CP-V-Design 仍未闭合；CP-V-Value 前置不变 |

- **回退点追加**：若路径 B（人类/GN-004 裁定作废 SUP-R9-05 淡入 / 接受 SUP-R9-01 不呼吸）成立，则对应子项可清；若路径 A（另批实现淡入/呼吸）成立，则回退点 = 「本批证据包 + 改前 hash」，实现后重跑对应帧级判据。
- **写面实况**：本批零产品改动、未起实例；`modules/**` / `cherry/**` 未写（hash 见 `SELFCHECK.md §六`）。

### 七、2026-11-02 复审修正批（append-only · 门位不变）

> **输入**：GN-004 `ses_e639e2c2effeZIEbD6VxoJSoju` = 警示放行 + SOFT_BLOCK SB-B（P0 4 / P1 8）。**门位不变**：无新增工作包 / 装置 / 调度边。逐条证据 → `test_reports/f27/w1/design_gap_close/FIX_LOG.md`。

| 项 | 状态（修正后） | 证据 |
|---|---|---|
| ① 锚点/判别式 | **清** | `DISCRIMINATOR_MAP.md`；30 → 0（before=30 为人工分解，已标注） |
| ② 帧级判据 | **部分清（离线）** | 5 项判据实装 + 红先证 40/19/21；运行态未执行 |
| ③ SUP 定态 | **未清（≥2 子项）** | SUP-R9-01 呼吸 + SUP-R9-05 淡入 |
| 门位变化 | **无** | CP-V-Design 未闭合 |

- **子项计数同步**：`SUP_R9_DISPOSITION.md §二`（正式生效 5 / 作废 1 / 部分生效 2）与本节、`checklist.md`、`tasks.md`、`note.md` 一致。
- **编码损坏登记（P1-8）**：本文件 §（2026-10-25 模块12 + R5 节，约 L335-343）为**原文 ASCII `?` 编码损坏**，无法从该文件自身恢复；**本叶不改内容、不猜测重写**。语义来源可回查 `.trae/documents/20261025_模块0_集群树模块12抽取与R5收口.md`（§3 26 条分组 / §5 批次 / §7 人类裁决），但**不据此回写原文**。

### 八、2026-11-02 r3 实现批 + r3b 复审修正批（append-only · **结构未变**）

> 结论：**topology 结构未变，无需改动**（无新增工作包 / 装置 / 调度边 / 依赖边）；本节只登记复核结论与冲突指针，不重画结构。

| 项 | 结论 | 依据 |
|---|---|---|
| 工作包（6）/ MIS（4）/ 调度宽度（3） | **未变** | r3/r3b 仅实现 + 证据 + 锚点登记；无新增闭包单元 |
| 依赖边 / 门位 | **未变** | CP-V-Design 仍在 B7 前；CP-V-Value 前置不变 |
| 写面拓扑 | **未变** | 仅 `modules/模块12_集群树可视化/**` + `cherry .../ClusterTreeTrigger.tsx`（§4.2.1 B 组列名）+ 证据/锚点面 |
| 新冲突（语义面，非拓扑面） | **已裁 = 解释 A（根立方体）**（2026-11-03 r4b 更正；见 §九） | ③-01 实现面（入口 chip）vs 设计正本（`CP_V_DESIGN.md:138` / `CP_V_ERRATA.md:88`）→ `r3b/DESIGN_CONFLICT_GATE.md`。**原文保真（更正前，2026-11-02 r3b 口径）**：「**待人类裁**」 |

- **(1) 工程过程**：读 §一 门位图 / §三 回退点 → 复核 r3/r3b 写面与闭包单元 → 判定结构未变 → 追加本节。
- **(2) 交接状态**（2026-11-03 r4b 更正）：拓扑**已复核（未变）**；结构与依赖边逐条保持；语义冲突**已裁 = 解释 A（根立方体）**，呼吸机制 r4 → r4b 更正。**原文保真（更正前）**：「语义冲突**待裁**（本叶不代裁）」。
- **(3) 最终结果**：纯追加；未改 §一 / §三 / §五 / §六 / §七 任何既有行。


### 九、2026-11-02 r4 + 2026-11-03 r4b 修正批（append-only · **结构未变**）

> 结论：**topology 结构未变，无需改动**（无新增工作包 / 装置 / 调度边 / 依赖边）；本节只登记复核结论、冲突已裁与实现面更正，不重画结构。

| 项 | 结论 | 依据 |
|---|---|---|
| 工作包（6）/ MIS（4）/ 调度宽度（3） | **未变** | r4/r4b 仅实现 + 证据 + 锚点登记；无新增闭包单元 |
| 依赖边 / 门位 | **未变** | CP-V-Design 仍在 B7 前；CP-V-Value 前置不变 |
| 写面拓扑 | **未变** | r4：`modules/模块12_集群树可视化/**` + `cherry .../ClusterTreeTrigger.tsx`（§4.2.1 B 组列名）+ 证据/锚点面；**r4b：仅模块12 + 证据/锚点面（cherry 零改动）** |
| ③-01 语义冲突 | **已裁 = 解释 A（根立方体）** | 人类 2026-11-02 裁定；`r3b/DESIGN_CONFLICT_GATE.md §五`、`SUP_R9_DISPOSITION.md §八` |
| ③-01 呼吸机制 | **r4 → r4b 更正** | r4 的 `scale(1.026)` 作废 → r4b 的 `fill-opacity` 0.896↔1（0.08 × 1.30 = 0.104）；`r4b/IMPL_NOTES.md` |

- **(1) 工程过程**：读 §一 门位图 / §三 回退点 → 复核 r4/r4b 写面与闭包单元（r4b cherry 零改动）→ 判定结构未变 → 追加本节并更正过期状态。
- **(2) 交接状态**：拓扑**已复核（未变）**；结构与依赖边逐条保持；③-01 语义**已裁（解释 A）**，机制 r4b 已更正；live / GN-004 r4b 未取。
- **(3) 最终结果**：纯追加 + 一行状态更正；未改 §一 / §三 / §五 / §六 / §七 / §八 任何既有结构行。

### 十、2026-11-03 运行态取证批（append-only · **结构未变**）

> 结论：**topology 结构未变，无需改动**（无新增工作组 / 装置 / 调度层 / 依赖边）；本节只登记复核结论与本批装置事实。

| 项 | 结论 | 依据 |
|---|---|---|
| 工作包 / 调度宽度 | **未变** | 本轮为单叶 live 取证（无新增闭包单元），证据落 `test_reports/f27/w1/live/**` |
| 依赖边 / 门位 | **未变** | CP-V-Design 仍待 GN-004 复审；CP-V-Value 前置不变 |
| 写面拓扑 | **未变（产品零改动）** | 仅新增 `test_reports/f27/w1/live/**`（只读探针）+ `.trae/documents/20261103_模块12_CPV运行态取证.md` + 四锚追加 + `OFFSET_REGISTRY.md` append |
| 装置通道 | **新增一次性装置（已登记）** | offset 24 / CDP 9357 / 页内 rAF 探针（非产品注入）；单案 ≤5min；装置无窗 |
| 共享面 | **只 attach** | 4096 / 8770 未启停；核于取证完成后失效，随后由 guardian 自愈（generation 3 / pid 32628 / ready；非本批动作） |

- **(1) 工程过程**：复核写面/装置 → 起 offset 24 → 四案取证 + 红先证 → 清理与登记 → 判定结构未变。
- **(2) 交接状态**：拓扑**已复核（未变）**；四案绿；CP-V-Design 待复审。
- **(3) 最终结果**：`test_reports/f27/w1/live/SUMMARY.md`；清理后 5197/9357/23357 closed。

---

## 2026-11-03 r5 产品修（CP-V 同帧替换 + 根相位 working · append-only）

> 人类裁决：**两项都产品修**。写面仅模块12 + f27 锚点/证据；**cherry 未改**。
> 变更档：`.trae/documents/20261103_模块12_CPV同帧替换与相位修正.md`；
> 证据：`test_reports/f27/w1/design_gap_close/r5/`。

### 三值

| 项 | 三值 | 依据 |
|---|---|---|
| 同帧替换（SUP-R9-05） | **实现达成（离线）/ live 当前不可判定** | `r5/RED_run.log` 3 failed → `r5/GREEN_run.log` 5/5；真实节点 `data-r9-swap-mode=same-frame` / `gapFrames=1` / `gapMs=16.67`；hold 上限 3s；资源门 6902MB<8500 未起 dev |
| 根相位 preparing→working | **部分达成** | `rootPhase.ts` 新增 `ProgressEvidence` / `deriveRootPhaseFromEvidence` / `refineRootPhase`；Panel 用模块12 可见证据（当前回合进行中真实节点 / pending intent / `turn.tools`）+ 宿主可选 `assistantText`；**宿主 assistantText 供源未接线（cherry 红线）** |
| CP-V-Design | **未闭合** | live 未执行 + 宿主 `assistantText` 供源残余 |

### 证据与回归

- 证据：`r5/RED_FIRST_R5.md` / `RED_run.log` / `GREEN_run.log` / `SELFCHECK_R5.md` / `BEFORE_AFTER_R5.md` / `IMPL_NOTES.md` / `module12_vitest.log` / `tsc_module12.log`。
- 回归：module12 **18 files / 232 tests passed**；`tsc --noEmit` **exit=0**。
- **live 未执行**：起 dev 前 `FreePhysicalMemory=6902MB < 8500MB`（按任务指令只做代码 + 单测）；未占端口、未起进程、未触碰共享核 4096 / 桥 8770；`OFFSET_REGISTRY.md` 追加「未启用（资源门）」。

### 未闭合 / 下一步

1. 宿主侧 `assistantText` 供源（`useClusterIntentBridge` raw progress 计数 或 `ClusterTreeTrigger` 传 `progressEvidence`）——超出本叶写面（禁改 cherry）。
2. live 运行态：offset 24 起 dev → 页内 rAF 采样 `[data-r9-swap-ghost]` / 真实节点 `data-r9-swap-*` / 相位序列 `idle→preparing→working→idle`。
3. 设计正本未改；未宣称 CP-V-Design 闭合、未代签 [V]。

> 更正（同日追加）：module12 全量回归最终为 **18 files / 233 tests passed**
> （新增 1 条 `swapHold`「同 intentKey pending 让位」用例）；`tsc --noEmit` 仍 exit=0。


---

## 2026-11-03 r6 产品修：真同帧 + assistantText 供源（append-only）

> 人类裁决 **B：真正同帧**（SB-A 前提不成立；两项都产品修）。写面 = 模块12 + f27 列名 cherry
> `ClusterTreeTrigger.tsx`；**未改设计正本 / public / .eureka / AGENTS / opencode / f34/f36**。
> 变更档：`.trae/documents/20261103_模块12_CPV真同帧与相位接线.md`（`模块12-20261103-03`）。
> 证据：`test_reports/f27/w1/design_gap_close/r6/`。

### 机制

- **start 同 commit 注入真实节点**（`ClusterTreeTrigger.tsx`）：ghost 的 intentKey 记录 childKernel；
  start 帧把 `childKernel→childCherry` 写入 `kernelToCherryId`（与 ghost 删除同一状态更新）；
  入口在同一 render 追加 optimistic delegated child ⇒ `buildHostClusterTree` 立刻产出真实节点。
- **视图层一帧 overlap**（`swapHold.ts` / `ClusterTreeIso.tsx`）：ghost 从 `intentGhosts` 消失且
  真实节点已在 VM ⇒ 本 commit 仍以 `data-r9-ghost="1"` 渲染 ghost（overlap），真实节点输出
  `data-r9-swap-mode="same-frame"` / `gap-frames=0` / `gap-ms=0`；下一 rAF 撤下 ghost。
- **第三态撤回**：`data-r9-swap-ghost` 已移除；hold 仅作隐藏实现（真实节点未上屏时 ghost 继续
  `data-r9-ghost` 驻留，3s 上限）。
- **cancel / timeout**：沿用 removing 语义，不延长、不标记。**restored**：同 start 注入路径 ⇒
  同帧 overlap + 标记后撤下，不留可见幻影。
- **根相位**：`rootTurn.endedAt !== null` ⇒ `progressEvidence.assistantText` → Panel
  `refineRootPhase`（`preparing + assistantText → working`；无证据保持 preparing；idle 不提升）。

### 三值

| 项 | 三值 | 依据 |
|---|---|---|
| 同帧替换（SUP-R9-05） | **实现达成（离线）/ live 当前不可判定** | 替换 commit `ghost=1/real=1` + `same-frame` + `gap=0`；下一帧 `ghost=0`；旧 live 帧回放新规则 `hole_frames=0` |
| 根相位 assistantText | **实现达成（供源已接线）/ live 当前不可判定** | `progressEvidence.assistantText` 生产透传；Panel 判据 23/23 |
| CP-V-Design | **未闭合** | live 未执行 + cherry r9intent 旧契约闸门 |

### 证据与回归

- 证据：`r6/RED_FIRST_R6.md` / `RED_run.log` / `GREEN_run.log` / `SELFCHECK_R6.md` /
  `BEFORE_AFTER_R6.md` / `IMPL_NOTES.md` / `module12_vitest.log` / `tsc_module12.log` /
  `cherry_tests.log` / `replay_before_fix.log` / `replay_after_fix.log`。
- module12 **18 files / 236 tests passed**；`tsc --noEmit` **exit=0**。
- 红先证：`RED_run.log` 3 failed（改前语义）；`replay_before_fix.log` `hole_frames=97 / gap_ms=1242.2`。
- 改后回放：`replay_after_fix.log` `hole_frames=0 / overlap_frame=816 / gap_frames=0 / gap_ms=0`。
- cherry（10 文件逐个）：8 pass；1 fail = `ClusterTreeTrigger.r9intent.test.tsx:505`「无 seam ⇒ 同帧归零」
  （r5 旧契约，与人类裁决 B 冲突；**未改未列名 cherry** ⇒ 闸门）；1 文件不存在
  （`ClusterStateIntegration.r1.test.tsx` 不在仓库/include）。

### 闸门（有）

- 精确路径：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9intent.test.tsx:505`。
- 最小改法：该行断言改为「start 后 ghost 仍可见（`data-r9-ghost="1"`）或 optimistic 真实节点已在场」，
  追加一帧后 `ghost=0`；`data-r9-entry-pending` 仍为 0。
- 备选：撤销 overlap（ghost start 即删）——与任务「替换帧 ghost=1/real=1」冲突，不采用。

### live

- **未执行**：`avail=9571MB` 达标，但存在其它活跃 dev `dev-22`（`electron-vite dev` node pid 35244 /
  user-data-dir `test_reports/instances/dev-22`）；任务硬门「无其它活跃 dev」不成立。
- 未占端口、未起进程、未触碰共享核 4096（owner 36228）/ 桥 8770（owner 39560）。

### 口径注记

- 替换帧采用**一帧 overlap**（ghost=1 且 real=1）以满足任务「替换帧 ghost=1/real=1、下一帧 ghost=0」；
  与 `CP_V_DESIGN.md:268`「无 overlap」字面存在口径差，已登记；**设计正本未改**。
- `gap=0` 的权威证据 = 同一 DOM 快照 ghost 与 real 同现（真实渲染路径），非 hold 计数器自指。

---

## 2026-11-03 r7：真无 overlap + 相位单源（append-only）

> 人类裁决 A；`r9intent:505` 保留不改（`CP_V_DESIGN.md:267-268`）。
> 变更档 `20261103_模块12_CPV无overlap与相位单源.md`（`模块12-20261103-04`）；
> 证据 `test_reports/f27/w1/design_gap_close/r7/`。

- **真无 overlap**：real 出现（同一 commit）即撤 ghost（含 ghost 仍在 `intentGhosts`）；
  `swapHold.ts` 输出 `suppressed` + 实测 `marks`（`gapFrames=frame差` / `gapMs=performance.now差`）；
  无 carry/hold/第三态。
- **相位单源**：Panel 删除二次 `refineRootPhase`；assistantText = 当前回合非空 `main_text` +
  `endedAt >= turnStartAtMs`；`deriveGeneratingForPhase` 消除 `turnStartAtMs=null` 伪 working 脉冲。
- **结果**：RED 3/4；GREEN 25；module12 19/245；tsc 0；cherry 9/10（**505 绿**；
  r9phase reload 断言 = 闸门）；回放 hole 97→0 / overlap 0。
- **三值**：真无 overlap / 相位单源 = 已闭合（离线）；live = 当前不可判定（未执行）；CP-V-Design = 未闭合。

---

## 2026-11-03 r8：同帧收口 + 相位接线（append-only）

> 人类裁决 **A = 真无 overlap**；reload ⇒ working；assistantText 接入 `hasProgress`。
> 变更档 `20261103_模块12_CPV同帧收口与相位接线.md`（`模块12-20261103-05`）；
> 证据 `test_reports/f27/w1/design_gap_close/r8/`。

> **口径更正**：r7「hole 97→0」= 无效回放（GN-004 SB-B）；r7 live 实际 **空窗 4 帧 / 75.0ms**
> （ghost 420–422、real 427，同现 0）。r8 仅在离线成立，**live 待 GL 合窗验证**。

### 拓扑/调度

- 单叶 f27-r8：写面 = `modules/模块12_集群树可视化/**` + §4.2.1 B 组 f27 列名
  `ClusterTreeTrigger.tsx`；无共享装置窗口、无并行写面冲突。
- 任务分两枝（A 同帧收口 / B 相位接线）但共享同一测试与日志落点 ⇒ 由同一叶串行闭合（不拆空壳层）。

### 机制

- `planReplacement`：`suppressed` + **有界 carry**（1s，超界 `expired` fail-closed）+
  `composeRenderedPlacements`；real 已在 VM ⇒ 同 commit 撤 ghost（同现=0）；
  ghost 离开状态机、real 未到 ⇒ 快照继续渲染（空窗=0）。
- 相位：`hasProgress` 含 `assistantTextEvidence`；`deriveGeneratingForPhase` rootActive ⇒ true
  （reload=working）；Panel 不二次 refine。

### 三值

| 项 | 三值 |
|---|---|
| 同帧收口（离线） | **已闭合（实现达成）** |
| 相位接线（离线） | **已闭合（实现达成）** |
| live | **当前不可判定**（GL 合窗） |
| CP-V-Design | **未闭合**（live 未执行） |

---

## 2026-11-03 收口准备（结构面 append-only）

> 证据包 = `test_reports/f27/closeout_package.md`；GN-004 = `ses_e5e5de775ffeUS6PZTbnwJ1Dsk`（警示放行）。

- **拓扑未变**：无新增工作包 / 无新增写面 / 无新增依赖边。
- **闭包位置**：CP-V-Design 的 ① 判别式 / ② 帧级判据 / ③ SUP 定态均已出证；材料层（F1/F5 候选 + 代码现值对账）引 `test_reports/f27/w1/CPV_SPLIT_MATERIALS.md §四/§五`。
- **外部阻断**：G1/G2/G3（f27 写面外）、B7（f37）、CP1~CP4 检查点重签、CP5/CP6、R9-1~R9-5、F6 V10.3。
- **闸门包 A~H** = `closeout_package.md §四`；本层不代裁。
- **不变量 / 冲突图 / 独立集 / 调度**：逐条未变。

---

## 2026-11-04 B7 五项推进（结构面 append-only）

- **拓扑未变**：f27 无新增工作包 / 无新增写面 / 无新增依赖边；B7 仍归 f37-b7 支线，f27 只消费其稳定门证据。
- **B7 技术面 5/5 真实绿样本**（私面隔离窗口）；**共享 8770 单窗口 3/5 + B7-3/B7-4 当前不可判定**（2 被动 SSE 客户端 + bridge idle 20.3%）。
- **CP-V-Value 前置 = 未满足（严格共享单窗口）**；闸门包 = `test_reports/f37/b7/run_20261104/GATE_PACKAGE.json`（A/B/C）。
- **共享面外部阻断不变**：B7 严格共享单窗口未过前 CP-V-Value 不能判；清场/暂停被动客户端须 §4.15 协同。

---

## 2026-11-05 f34 契约 1.2.0 record 投影适配（结构面 append-only · 拓扑未变）

- **拓扑未变**：单叶（f27 B 组列名 `useClusterTreeActions.ts` 类型适配）；无新增工作包 / 写面 / 依赖边 / 调度边，无共享装置窗口。
- **写面实况**：仅 `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts`（类型新增/放宽）+ f27 四锚/note + 变更档 + `test_reports/f27/root_record_typecheck/**`；**未改 `public/`、f34 代码、其他 cherry 文件、模块12**；未起 dev；未碰共享核/桥；未 git。
- **闸门（结构外溢，需授权）**：① `modules/模块12_集群树可视化/src/view/types.ts:64-75` 结构副本仍窄；② `.../channels/__tests__/clusterActionsContract.test.ts:516-518` 测试投影仍窄。两者不改变拓扑，但阻断 `typecheck:web/node` 全绿。
- **回退点**：还原本 hook 本批类型新增/放宽即可（无运行时分支变化）。

### 2026-11-05 叶 2 追加：module12 补齐（拓扑未变）

- **拓扑未变**：仍单叶；module12 为 f27 自有实现归属（I1），无新增支线 / 工作包 / 依赖边 / 共享装置窗口。
- **写面实况**：`modules/模块12_集群树可视化/src/view/{types.ts,NodeActionPanel.tsx,ReceiptDrawer.tsx,index.ts}` + f27 四锚/note + 变更档 + `test_reports/f27/root_record_typecheck/**`；未改 `public/`、f34、cherry、其他 modules；未起 dev；未碰共享核/桥；未 git。
- **闸门剩余**：仅 `clusterActionsContract.test.ts:516-517`（cherry 主进程测试，非 §4.2.1 列名面）；不改变拓扑。
- **回退点**：还原 module12 四个文件的本批类型新增/放宽（无运行时分支变化）。

### 2026-11-05 叶 3 追加：cherry 主进程契约测试 `projectM4`（拓扑未变）

- **拓扑未变**：仍单叶；该测试文件由人类 2026-11-05 J 组授权为列名写面，无新增工作包 / 依赖边 / 共享装置窗口。
- **写面实况**：仅 `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts`（import + `projectM4` 返回类型）+ f27 四锚/note + 变更档 + `test_reports/f27/root_record_typecheck/**`；未改 `public/`、f34、其他 cherry、modules；未起 dev；未碰共享核/桥；未 git。
- **闸门剩余**：record 面清零；`typecheck:node` 整体 RC=2 仅预存在无关项 `R9BusContract.test.ts:140`；不改变拓扑。
- **回退点**：还原该测试文件 import 与 `projectM4` 返回类型（无运行时分支变化）。
