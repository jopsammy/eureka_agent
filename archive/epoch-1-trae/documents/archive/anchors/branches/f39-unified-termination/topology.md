# f39 · 统一终止语义 · 结构面（topology.md）

> **锚位**：四锚之「结构面」（定形=spec.md / 结构=本文件 / 执行=tasks.md / 证据=checklist.md）。
> **定位**：工作图 / WP 矩阵 / 冲突图 / 串并行与共享面令牌 / 组级语义层与叶 / 回退点 / 假设与重开条件。**技术设计与判据住 spec，不在此重复。**
> **生命周期**：滚动；变更走 append-only（§八）。
> **状态**：**未实现、未闭合、T1 警示放行**；**v14（T1 第十三轮 P2 回修）已落纸**：nodeActivity = renderer `deriveNodeActivity`；`coerceLegacyState` 不变 + `coerceNodeActivity`；`data-node-activity`；tree-leg kernel-only；API shape；写面/authorization。**v15（2026-11-06）**：W0 产物交付 + GN-004 W0 警示放行（P0=0/P1=6/P2=12）；P1/P2 回修；**W1 未开始**。

---

## 一、工作图（WP1–WP9）

```mermaid
flowchart TD
  R["f39 root（统一终止语义）"]
  C["WP2 契约（public / s0601）"]
  K["WP1 核 affected ids（opencode / V2）"]
  B["WP6 bridge（U0 事件/affected 透传）"]
  A["WP3 cherry 主进程聚合"]
  U["WP4 module12 UI 单按钮"]
  G["WP5 f34 guard 对齐"]
  T["WP7 测试与 live（双通道）"]
  RN["WP8 run 生命周期"]
  TN["WP9 回合存在性"]
  R --> C
  R --> K
  C --> A
  K --> A
  K --> B
  C --> U
  A --> U
  A --> G
  C --> G
  A --> RN
  C --> RN
  RN --> TN
  U --> TN
  A --> T
  U --> T
  G --> T
  B --> T
  RN --> T
  TN --> T
```

实线 = 严格依赖；接口边见 §三。**WP2 契约先行**（A/U/G/T 均消费 record 形状）。

| WP | 名称 | 一句话 | 主要写面 | 授权门 |
|---|---|---|---|---|
| **WP1** | 内核 affected ids + 递归取消 | **目标 abort** 返回 `K_target`（`terminate` 仅可选探针）；**`cancelBackgroundJobs` 沿 session parent 树递归（中间 job completed 仍找到孙）**；3 层回归 | `opencode/**`（`session/session.ts` 等） | **V2 核授权** + rules-6 + ledger |
| **WP2** | 契约 | `cause=cascade` / `cascade[]` / `affected` 语义 / node 退役标注 + CHANGELOG | `public/schema/subagent/**` | **Geass + s0601（V1）** |
| **WP3** | cherry 主进程聚合 | 以核返回 affected 生成**一条聚合 record** + 同帧终态帧；**activity-scoped 终止（runningRuns(subtree)）** + **`subtreeActivity` 聚合 / `waiting_children`** + `/children` 树腿兜底；**human 全局停止/root 统一记录**；**子叶 A3a root human / A3b global stop / A3c F20 / A3d JOINT-F34 / A3e activity** | `EurekaAgentService.ts`（f39-only 区段 + `interruptKernelSession:1567`/`interruptKernelSessionById:4732` + 类型投影；**JOINT-F34** buildHumanTerminalRecord/buildRootTerminalRecord/stopGovernanceChild + 返回 `ChildLifecycleStatus & { abortK?: KTarget }`（旧字段保留））、`sessionStreamIpc.ts`/`preload` | **AUTH-CH + G-CHERRY 区段令牌 + JOINT-F34 + §4.2.1 主线程补列** |
| **WP4** | module12 UI | 去掉 node/subtree 选择，只留一个终止按钮；cascade 文案/回执；ReceiptDrawer 按 affected 含 target 语义计数；**waiting_children 节点状态/rootPhase（T13）** | `modules/模块12_集群树可视化/**`（**f27 实现归属**，含 `ReceiptDrawer.tsx`） | **AUTH-UI + AUTH-TEST + f27 owner + V5** |
| **WP5** | f34 guard 对齐 | 一次 guard 仲裁归并为一条聚合 record（**G1 已定**；G2 已否决）；**f34 不消费 waiting_children（边界：树级活动/等待由 cherry `subtreeActivity` 门负责）**；JOINT-F34 cause 分支 | `f34_eureka_guard.py` 等 + `buildHumanTerminalRecord`/`stopGovernanceChild` 交错段 | **JOINT-F34（f34 owner + 人类）+ V3** |
| **WP6** | bridge | U0 adapter/bridge 透传 `affectedSessionIds`/`kernelOnlySessionIds`/`cascade`，不改变既有转发；**不得吞响应体**；governance-child 腿 `_handle_child_interrupt` 合并 K | `modules/模块0_核适配层/{u0_kernel_adapter,u0_http_bridge,u0_session_capability_bridge,u0_governance_consumer}.py` + 对应测试 | 自建；共享桥协同 §4.15 |
| **WP7** | 测试与 live | 双通道、红先证、器械自检、四值；S1–S10 run/turn/activity live；**T13 waiting_children + 3 层核递归** | `test_reports/f39/**`（证据域） | 资源门 §4.15/§4.16 |
| **WP8-C**（WP8 拆） | run 契约/状态 | runId/turnId 不变式冻结、subagent_state run incarnation **+ nodeActivity 投影**、subagent_tree 保持 1.0.0、cherry renderer `subagentState.ts` | `public/schema/subagent/{subagent_state,subagent_tree}.schema.json`、f34/M13 契约投影、`EurekaAgentService.ts` 类型投影区段 | **AUTH-C + AUTH-CH + f27/f34 ERRATA** |
| **WP8-R**（WP8 拆） | run record/重激活 | run 级 record store + 查询 API + record 历史 + 新 run incarnation（terminal→running 不覆盖旧记录）；**`targetRunId` 可选/activity-scoped record** | `EurekaAgentService.ts`（terminalRecordStore/record 历史/state transition 区段） | **AUTH-CH + JOINT-F34 + G-RUN** |
| **WP9-F27**（WP9 拆） | f27 回合投影 | terminalFacts 7 点 run-aware 审计、有效 fact 门、旧 turn usage 实例、**waiting_children 投影/T13** | `useClusterTreeActions.ts`/`ClusterTreeTrigger.tsx`/`useClusterTerminalFacts.ts` | **f27 owner + AUTH-UI + V5** |
| **WP9-M12**（WP9 拆） | module12 回合投影 | `usageInstances` reuse instance、`turnArchive` 0 交集、无 occurrence 节点、**nodeActivity/rootPhase 消费** | module12 `src/domain/{turnArchive,clusterTree,state}.ts`、`src/view/{usageInstances,usageView,archiveGrouping}.ts`、`rootPhase.ts` | **f27 owner + AUTH-UI + V5 + `src/domain/**` REC 独占** |

---

## 二、WP 点级矩阵（八列：写面/装置/依赖/消费者/成本窗口/验证批次/判据）

| WP | 写面（文件/区段） | 装置 | 依赖 | 消费者 | 成本/窗口 | 验证批次 | 独立闭合判据 |
|---|---|---|---|---|---|---|---|
| WP1 | `opencode/packages/opencode/src/server/routes/instance/httpapi/{groups,handlers}/session.ts`（**目标 abort 响应**；terminate 仅探针）、`session/{run-state,session}.ts`（若需取实际取消集合）、`packages/client/**`（generate） | 真实核 + 单测/HTTP 集成 | 无（只依赖 V2 授权） | WP3/WP6（核 id 面） | 核 lane 宽 1；V2 + 回归；≤1 核改叶 | V-K | `K_target := 目标 abort 响应 affectedSessionIds` 与核 status/DB 一致；**只保留 session id，过滤非 session job id**；**3 层样本（中间 job completed + 孙 running）abort 目标停孙**；**resolver 注入 + 返回 cancelledJobIds/cancelledSessionIds/unresolvedSessionIds**；**只保留 session id**（T3/T4；产品 abort；terminate 探针）；红先证 |
| WP2 | `public/schema/subagent/{subagent_cluster_actions,root_terminal_record}.schema.json`、`CHANGELOG.md` | 契约测试（ajv/TS 投影） | 无（先行） | WP3/WP4/WP5/WP6 | Geass + s0601 窗口；契约测试 ≤1 批 | V-C | 合法/非法载荷双通过/双拒绝；条件式版本（MAJOR 主推）+ root 统一 + 消费者审计齐（T4/T5） |
| WP3 | `EurekaAgentService.ts`（f39-only：terminateClusterNode / stopSessionCascade / affected 结算 / record 构造 / 全局停止 / F20；**JOINT-F34**：buildHumanTerminalRecord / stopGovernanceChild）、`sessionStreamIpc.ts`、`preload/index.ts` | 主进程测试（rolldown alias） | WP1 + WP2 | WP4/WP5/WP7 | 单叶串行；主进程测试 + live；≤5min/案 | V-A（主进程） | 一次调用一条聚合 record；**activity-scoped（runningRuns(subtree)）+ targetRunId 可选**；`subtreeActivity`/waiting_children；K/kernel-only 来自核；root human/guard 变体；F20 定案（T4/T6/T7/T9/T13） |
| WP4 | `modules/模块12_集群树可视化/src/view/{TerminationModal.tsx,NodeActionPanel.tsx,ReceiptDrawer.tsx,types.ts,index.ts}`、`src/__tests__/**`、回执/文案 | renderer-browser（真实 Chromium headless） | WP2（record 形状）；接口依赖 WP3 | WP7 | AUTH-UI/AUTH-TEST + V5；浏览器测试 1–2 组 | V-B | 单弹层 `[data-terminate-entry]`=1 / `[data-terminate-scope]`=0；ReceiptDrawer 按 affected 含 target 语义计数（T2/T5/T9） |
| WP5 | `modules/模块0_核适配层/f34_eureka_guard.py` + 主行动聚合（与 WP3 交界）+ **JOINT-F34** 交错段 | guard pytest + 主进程测试 + live | WP2 + WP3 + f34 ack/JOINT | WP7 | JOINT-F34 + V3；串行于 WP3 | V-G | 一次仲裁 = 一条聚合 record（G1）；**f34 不消费 waiting_children（边界：cherry gate 负责树级活动）**；T3-5 四覆盖重算；C-f34-3 = 未达成（T6/T13） |
| WP6 | `modules/模块0_核适配层/{u0_kernel_adapter,u0_http_bridge,u0_session_capability_bridge,u0_governance_consumer}.py` + 对应测试 | 桥/核集成 + 共享面协调 | WP1 设计形状（与 WP1 同 [P]；不依赖实现） | WP3/WP7 | 桥协同窗口；不改转发语义 | V-K | K_target 透传不丢字段；`_handle_child_interrupt` 合并 K；目标 abort 响应非空；无丢帧（T3/T9） |
| WP7 | `test_reports/f39/**` | renderer-browser + CDP MDLT + 真实核/桥 | WP3/4/5/6/8/9 | CP5/CP6 | offset 领用；≤5min/案；无窗 | V-L | 双通道全绿 + 红先证 + 器械自检 + 四值（T1–T13；S1–S10；含 3 层核递归） |
| **WP8-C** | runId/turnId 不变式（W0 冻结）+ `subagent_state` 1.2.0 run incarnation **+ nodeActivity 投影** + `subagent_tree` 保持 1.0.0 + f34/M13 契约投影；`EurekaAgentService.ts` 类型投影 + **cherry renderer `subagentState.ts`** | 主进程 + 契约 + 静态审计 | WP2/WP3；f27/f34 ERRATA | WP8-R/WP9-F27/WP9-M12 | 串行（与 WP8-R 同文件，先 C 后 R）；≤5min/案 | V-R-C | runId 不变式（稳定/唯一/来源优先级）；state incarnation 不改 run 状态；nodeActivity 投影；tree id 唯一；contract 消费者审计 PASS；T12 |
| **WP8-R** | `EurekaAgentService.ts`（terminalRecordStore/record 历史/state transition 区段）：run 级 record store + `get/list/getByFrameId` + retention + 新 run 重激活记录 | 主进程 + live | WP8-C；JOINT-F34 | WP9-F27/WP9-M12/WP7 | 串行；≤5min/案 | V-R-R | 一次调用一条 record；旧 record 不被新 run 覆盖；旧 record 可查；**targetRunId 可选/activity-scoped**；T6/T10/S7 |
| **WP9-F27** | `useClusterTreeActions.ts`/`ClusterTreeTrigger.tsx`/`useClusterTerminalFacts.ts`：terminalFacts 7 点审计、有效 fact 门、旧 turn usage 实例 | renderer-browser + f27 live | WP8-C/WP8-R；f27 ERRATA | WP7 | f27 令牌 + V5；≤5min/案 | V-T-F27 | 7 点全部 run-aware；有效 fact 门；新 run 不被旧 fact 压制；**waiting_children/T13**；T10/T11（f27 半） |
| **WP9-M12** | module12 `src/domain/{turnArchive,clusterTree}.ts`、`src/view/{usageInstances,usageView,archiveGrouping}.ts`：reuse instance、turnArchive 0 交集、无 occurrence 节点 | renderer-browser + 组件测试 | WP8-C/WP8-R；f27 令牌 | WP7 | f27 令牌 + V5；≤5min/案 | V-T-M12 | origin/reuse 实例可见；`turnArchive` 0 交集；`subagent_tree` id 唯一；**waiting_children/rootPhase**；T11/T13（m12 半） |

> 验证批次：V-K 核/桥；V-C 契约；V-A 主进程；V-B 组件；V-G guard；**V-R-C run 契约/状态**；**V-R-R run record/重激活**；**V-T-F27 f27 回合投影**；**V-T-M12 module12 回合投影**；V-L live（MDLT）。

---

## 三、冲突图（边型四分类）

| 边 | 型 | 依据 / 处置 |
|---|---|---|
| **WP2 → WP3/4/5** | **严格依赖** | record 形状（`cascade[]`/`affected` 语义）是消费输入；契约未冻 ⇒ 下游只能用内部类型，不得伪造 public |
| **WP1 → WP3** | **严格依赖** | 无核 affected ids 就无法满足 T3/T4；**A2 已删除**，WP3 只能等 WP1，不得退回快照口径 |
| **WP1 → WP6** | **接口依赖（可 [P]；与 P1 一致）** | 桥只消费 `affectedSessionIds` **形状**（W0 WP1 设计冻结）；不依赖 WP1 实现/运行期值。若形状未冻结 ⇒ 降为串行 |
| **WP3 → WP4** | **接口依赖（可 [P]）** | UI 只依赖 record 形状 + action 签名；契约冻结后可用 stub 并行 |
| **WP3 ↔ WP5** | **严格串行（同文件 + 同事务边界）** | 均触 `EurekaAgentService.ts` 的终止/record 区段；**JOINT-F34 交错段**必须串行并取得联合令牌 |
| **WP1 ↔ 共享核（4096）** | **共享面** | V2 授权 + 核重启/替换走 §4.15 协同；核 lane 宽度 = 1 |
| **WP6 ↔ 共享桥（8770）** | **共享面** | 桥重启/替换需协同通告 + ack；桥侧只读/透传，不改转发语义 |
| **WP3 ↔ §4.2.1 cherry 写面** | **授权边（门）** | AUTH-CH 覆盖 f39-only 区段；**f34 交错段 = JOINT-F34（f34 owner + 人类）**；**§4.2.1 补列仍待主线程**；否则 WP3 BLOCKED |
| **WP3 ↔ 全局停止 / F20 空闲级联** | **定案边（P1-2）** | human 全局停止 = 有 record（root/unified）；F20 纳入 cascade 但**始终无 record** ⇒ 残余 `R-F20-1`，不作为 affected 对账对象；迁移前 human_aborted 例外 |
| **WP4 ↔ f27 B 组（`useClusterTreeActions`/`ClusterTreeTrigger`）** | **跨支线写面（令牌）** | 文件级隔离 + 区段令牌；f39 不覆盖 f27 已落段；module12 归 f27，WP4 需 f27 owner 令牌 + V5（F3/V10.3 同步） |
| **WP5 ↔ f34 写面（guard / I 组）** | **跨支线协同（串行）** | f34 owner ack + JOINT-F34 + V3；**G1 已定、G2 已否决**；T3-5/C-f34-3 四覆盖重算；C-f34-3=未达成；N6/N13 待裁 |
| **WP2 ↔ public/** | **契约门（s0601）** | Geass 唯一写入；f39 不直写 |
| **WP7 ↔ dev/renderer 装置** | **调度边** | offset 领用；renderer-browser 合并批次；主进程改动受控重启 |
| **WP8-C ↔ WP8-R** | **严格串行（同文件 + 形状先行）** | WP8-C 冻结 runId/turnId/state incarnation；WP8-R 消费该形状落 record store；先 C 后 R |
| **WP8-C/R ↔ WP3/契约** | **严格依赖 + 共享写面** | record/state 形状由 WP8-C 定义；`EurekaAgentService` 与 record 区段串行；`subagent_state` 契约门 |
| **WP9-F27 ↔ WP9-M12** | **接口依赖（可 [P]）** | 两侧共享 usage/回合口径但写面不同（cherry renderer vs module12）；口径由 WP8-C/WP9-M12 提供；若口径未冻则串行 |
| **WP9-F27 ↔ f27-B** | **跨支线写面（令牌 + ERRATA）** | terminalFacts 7 点、有效 fact 门；f27 owner 令牌；V5 |
| **WP9-M12 ↔ f27/module12** | **跨支线写面（令牌 + REC 独占）** | `src/domain/**` = f27 REC 独占；usageInstances/turnArchive/archiveGrouping；V5 |
| **WP8-C/R ↔ f27/f34「终态不可逆」** | **ERRATA 门** | 旧 session 终态 → run 终态；不得静默改判；f27/f34 append/ack |

> 无「未归因严格依赖」：每条严格依赖均能答「若并行，具体坏在哪」。

---

## 四、串并行与共享面令牌

### 4.1 默认串并行

| 批次 | 内容 | 并行性 |
|---|---|---|
| **P0** | WP2 契约草案 ∥ WP1 核设计（设计层，不落地） | **[P]×2**（不同写面；WP1 未授权前只设计） |
| **P1** | WP2 s0601/冻结；WP1 核实现（V2 后）∥ WP6 桥 | WP1 核 lane **宽 1**；**WP1→WP6 = 接口依赖（W0 形状冻结）→ 同 [P]**；形状未冻则串行 |
| **P2** | WP3 cherry 聚合（串行唯一叶；**activity-scoped / subtreeActivity / waiting_children / A3e**；human 全局停止/root 统一；F20 定案；JOINT-F34） | 单叶 |
| **P3** | WP4 UI ∥（WP5 设计/预审，不落地） | **[P]×2**；WP5 实现须等 WP3 |
| **P4** | WP5 guard 实现（G1；与 WP3 已串行完成）∥ WP7 测试装置 | **[P]×2**（不同写面/装置） |
| **P5** | **WP8（graph 节点）：WP8-C → WP8-R**（C 契约/状态先冻结，R record/store 后落；同文件串行） | 串行（与 WP3/契约交界） |
| **P6** | **WP9（graph 节点）：WP9-F27 ∥ WP9-M12**（写面不同；口径由 WP8-C/WP9-M12 提供） | 串行于 P5；内部 [P]×2（口径未冻则串行） |
| **P7** | WP7 live（S1–S10，含 T13 waiting_children / S10 activity-scoped / 3 层核递归）+ 收口 | 串行（单窗单目标；≤5min/案） |

> **WP3→WP4 可 [P] 的理由（P2）**：UI 只消费 **record 形状 + action 签名**（契约 stub 可先行），写面在 module12（cherry 之外）；风险 = record 字段漂移 → 以 WP2 契约测试锁定，WP4 不读 WP3 实现内部。若 WP2 未冻结，WP4 只能做静态/文案，不得宣称 T2/T5。
>
> **WP4→WP7 串行理由**：T9 需要真实 record/frame；WP7 通道 B 依赖 WP3/WP4 落地，不提前 live。

### 4.2 共享面令牌（逐项）

| 共享面 | 令牌规则 | 冻结/解冻 |
|---|---|---|
| **opencode 核** | **核 lane 宽 1**；任何时点仅一个 WP1 核改叶；V2 授权 + 变更档 | 核改完成并回归通过前，WP3/WP6 不得依赖新响应 live |
| **public/schema** | **Geass 单写**；s0601 冻结前下游只读草案；版本条件式（MAJOR 主推 / MINOR 备选） | 契约落盘 = 解冻 WP3/WP4/WP5 的 public 消费 |
| **EurekaAgentService.ts** | **AUTH-CH f39-only 区段令牌**（terminateClusterNode / stopSessionCascade / affected 结算 / record 构造 / **subtreeActivity / nodeActivity / activity-scoped 门 / `/children` 兜底** / 全局停止 / F20）+ **JOINT-F34**（buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707 / stopGovernanceChild:5296-5303 + 5360-5368 + 返回 `ChildLifecycleStatus & { abortK?: KTarget }`（旧字段保留））；WP3 与 WP5 **串行** | WP3 落定并自检后交 WP5；WP5 不得覆盖 WP3 已落段；§4.2.1 补列前以 AUTH-CH/JOINT 记录为凭 |
| **module12** | **f27 实现归属**（不是 f39 自建）；WP4/WP9 需 **AUTH-UI（f27 owner + 人类）+ AUTH-TEST**；含 `ReceiptDrawer.tsx`、**`rootPhase.ts` / waiting_children**；与 f27 B 组文件 **文件级隔离** | V5（f27 F3/V10.3 + run/turn 同步）后方可落；未令牌不写 |
| **f34 写面** | **JOINT-F34 = f34 owner + 人类**；guard/主行动区段 + 交错 cause 分支 + WP8 run record | G1 已定；f34 ack + T3-5 重算前不落地；**C-f34-3 = 未达成**；run 级 ERRATA 先行 |
| **`subagent_state` / `subagent_tree`** | **Geass 单写 + V1**；WP8/WP9 只读草案 | 契约落盘 = 解冻 run/turn 投影 |
| **f27 树/归档** | **f27 owner 令牌 + V5**；WP9 文件级隔离 | f27 ERRATA 后允许改；旧 turn 不覆盖 |
| **bridge 8770** | 共享桥协同；只读/透传；重启需通告+ack | 桥侧变更窗口与 WP7 live 错峰 |
| **dev/CDP/renderer-browser** | offset 领用（`test_reports/instances/OFFSET_REGISTRY.md`）；禁 baseline；无窗 + deadline | WP7 自管实例，结束精确清理 |

### 4.3 独立集 / 着色复算（P1-14）

> **口径**：§一/§二 的批次表 = **按冲突边（§三）着色的独立集**；同一 [P] 组内不得有严格依赖/共享写面/共享装置冲突。**WP1→WP6 为接口依赖（形状在 W0 冻结），不是冲突边**；因此 P1 {WP1, WP6} 是合法独立集。

| 色（批次） | 独立集 | 被切掉的冲突边（示例） | 复算命令 |
|---|---|---|---|
| P0 | {WP1, WP2} | WP2→WP3/4/5（未到）、WP1→WP3（未到） | `python test_reports/f39/graph/check_independent_set.py --set WP1,WP2` |
| P1 | {WP1, WP6} | WP3↔WP5（未到）、WP1↔共享核（单实例） | `--set WP1,WP6` |
| P2 | {WP3} | WP3↔WP5 同文件（串行） | `--set WP3` |
| P3 | {WP4, WP5-design} | WP4↔f27 B（令牌）、WP5 未实现 | `--set WP4,WP5-design` |
| P4 | {WP5, WP7-A} | WP3↔WP5（已串行完成）、WP7 自管装置 | `--set WP5,WP7-A` |
| P5 | {WP8} | WP8↔WP3/契约为串行；f27/f34 ERRATA | `--set WP8` |
| P6 | {WP9} | WP9↔f27-B（令牌）；WP4→WP9 依赖 | `--set WP9` |
| P7 | {WP7-B} | 单窗单目标；不得与 P4/P5/P6 live 并行 | `--set WP7-B` |

**冲突边清单（与 §三 对齐）**：`WP2-WP3`、`WP2-WP4`、`WP2-WP5`、`WP1-WP3`、`WP3-WP5`、`WP4-f27-B`、`WP5-f34`、`WP3-global-stop`、`WP1-kernel`、`WP6-bridge`、`WP7-A-dev-cdp`、`WP2-WP8`、`WP3-WP8`、`WP9-f27-B`。

**v12 严格序补充**：`WP3 → WP7-B`（activity-scoped/T13 live 必须在 WP3 聚合之后）；`WP1 → WP3` 已含 3 层核递归样本；checker 仍以 `edges.json` 为准。

**非冲突接口依赖**：`WP1→WP6`（形状由 W0 冻结；若 W0 未冻结，运行时降为串行）；`WP2→WP6`（字段投影）；`WP9-F27↔WP9-M12`（共享 usage/回合口径，写面不同；未冻则串行）。

**子包映射（v10）**：graph 节点 `WP8` = `WP8-C → WP8-R`（同文件串行）；`WP9` = `WP9-F27 ∥ WP9-M12`（不同写面）。独立集 checker 仍按 WP8/WP9 复算；子包闭合判据与证据目录见 §二 / tasks §二。

**证据目录（v10 统一）**：`w0` 契约/核设计；`w1` 核/桥；`w2` cherry；`w3` UI；`w4` 通道 A；`w5` run（C: `w5/contract/**`，R: `w5/record/**`）；`w6` turn（F27: `w6/f27/**`，M12: `w6/m12/**`）；`w7` 通道 B/live/收口。

**可运行 checker（已落盘，规划态可复算）**：

- `test_reports/f39/graph/edges.json`（节点 + 冲突边 + 严格偏序 + 批次集）
- `test_reports/f39/graph/check_independent_set.py`（独立集 + `--check-order` 严格偏序 + nodes 覆盖断言）
- 每批 log：`test_reports/f39/graph/{P0..P7,ALL,ORDER,RED_conflict_expected,RED_order_expected}.log`

```powershell
python test_reports/f39/graph/check_independent_set.py --set WP1,WP2
python test_reports/f39/graph/check_independent_set.py --set WP1,WP6
python test_reports/f39/graph/check_independent_set.py --set WP3
python test_reports/f39/graph/check_independent_set.py --set WP4,WP5-design
python test_reports/f39/graph/check_independent_set.py --set WP5,WP7-A
python test_reports/f39/graph/check_independent_set.py --set WP8
python test_reports/f39/graph/check_independent_set.py --set WP9
python test_reports/f39/graph/check_independent_set.py --set WP7-B
python test_reports/f39/graph/check_independent_set.py --check-order
python test_reports/f39/graph/check_independent_set.py --edges test_reports/f39/graph/edges_bad_order.json --check-order  # 期望 FAIL
```

> **判据**：每个 [P] 组 = 独立集（无冲突边）；批次顺序满足严格依赖；组内共享装置窗口已声明。复算不通过 → 先调 topology 再派活（rules-7-b §三-2）。

---

## 五、组级语义层与叶（准入三问）

| 组 | 类型 | 组级契约/产物 | 叶 | 理由 |
|---|---|---|---|---|
| **G-KERNEL**（WP1+WP6） | 组级语义层（子代理承载） | 核响应形状 + affected 口径 + **`cancelBackgroundJobs` 3 层递归** + 桥透传契约；产物 = `ledger/G-KERNEL.md` + `test_reports/f39/w1/**` | WP1 核改叶、WP6 桥叶 | 两叶共享「affected 形状」这一下游消费契约 + 同一核/桥装置窗口 ⇒ 必须建组级层 |
| **G-CHERRY**（WP3+WP5） | 组级语义层（子代理承载） | 聚合 record 事务边界（G1）+ 同帧帧协议 + **activity-scoped 门 / subtreeActivity / waiting_children / `/children` 兜底**；产物 = `ledger/G-CHERRY.md` + `test_reports/f39/w2/**` | WP3 子叶 A3a root human / A3b global stop / A3c F20 / A3d JOINT-F34 / A3e activity、WP5 guard 叶 | 多叶共享 `EurekaAgentService.ts` 写面与「一次事务 = 一条 record」契约 ⇒ 必须建组级层；且串行 |
| **WP2 契约** | **直派叶（Geass/s0601）**，**不建组级语义层** | —（契约包由 Geass 单写；无组级产物） | WP2 | 单 WP + Geass 单写；无 ≥2 叶共享组级产物；其契约是 G-KERNEL/G-CHERRY 的输入，不建空壳层 |
| **G-UI**（WP4） | 直派叶（但受 f27 令牌） | —（f27 四锚同步包由 f27 owner 出） | WP4 | 单 WP、写面独立、无组级共享契约 ⇒ 直派叶（防空壳层）；f27 owner 令牌/V5 为外部门 |
| **G-TEST**（WP7） | 组级语义层（子代理承载） | 双通道计划 + 红先证/自检模板 + live 窗口 + **T13 waiting_children / S9/S10 / 3 层核递归**；产物 = `ledger/G-TEST.md` + `test_reports/f39/w4/**`（通道 A）+ `test_reports/f39/w7/**`（通道 B/live） | 通道 A 叶、通道 B 叶 | 两叶共享同一装置窗口与判据口径 ⇒ 建组级层 |
| **G-RUN**（WP8） | 组级语义层（子代理承载） | runId/turnId 不变式 + state incarnation **+ nodeActivity 投影** + record store/历史 + **targetRunId 可选**；**f14/F19 状态机 owner ack**；产物 = `ledger/G-RUN.md` + `test_reports/f39/w5/**` | **WP8-C 契约/state 叶、WP8-R record 叶** | 多叶共享 run 级契约/记录/状态与 M13/f34 交界 ⇒ 建组级层 |
| **G-TURN**（WP9） | 组级语义层（子代理承载） | usageInstances 复用实例 + 归档保留 + terminalFacts 有效 fact 门 + **waiting_children/T13 投影**；产物 = `ledger/G-TURN.md` + `test_reports/f39/w6/**` | **WP9-F27 叶、WP9-M12 叶** | 多叶共享 usage/回合/terminalFacts 写面与 f27 令牌 ⇒ 建组级层 |

---

## 六、失败回退锚点

| WP | 回退点 |
|---|---|
| WP1 | 删除核改动（含 `cancelBackgroundJobs` 递归）+ 恢复基线 + 撤销 SDK 生成物；登记 V2 未获/回退原因；cherry `/children` 兜底仍保留 |
| WP2 | 契约停在当前版本（root 1.0.0 / cluster_actions 1.2.0）；删除条件式草案；下游继续内部类型（不伪造 public） |
| WP3 | 回退 cherry 终止链到当前实现（target-state-only 门），登记 activity-scoped/subtreeActivity/waiting_children 未落地 |
| WP4 | 回退 module12 终止面到当前弹层（node/subtree 二选一），不保留半成品按钮 |
| WP5 | 回退 guard 到逐层 N 条 record 现状；C-f34-3 双态（f34 §23.2 授权闭合 / f39 重算未达成）；N6/N13 维持待裁，不静默退役 |
| WP6 | 回退桥到只读透传现状；不影响既有转发 |
| WP7 | 证据作废，重开窗口；不得以旧证据冒充 |
| **WP8-C** | 回退 run 级字段/state 迁移；旧 session 终态口径恢复；删除 run incarnation 投影 |
| **WP8-R** | 回退 record store/record 历史；保留既有 `clusterTerminateResults` 幂等 map；删除新 run 历史投影 |
| **WP9-F27** | 回退 terminalFacts 7 点改动；恢复 session 键 + 既有有效性门；不删除 history |
| **WP9-M12** | 回退 usageInstances/turnArchive 改动；恢复单回合视图；保留 `src/domain/**` 原状（REC 独占由 f27 负责） |

**支线级回退**：删除 `.trae/specs/f39-unified-termination/**` + 变更档；产品代码零改动（本轮不实现）。

---

## 七、假设清单与重开条件

### 7.1 假设（推断项不得用于合并/拆分决策）

| # | 假设 | 状态 |
|---|---|---|
| H1 | 核 `promptSvc.cancel` 能返回/可观测「实际被取消 session id 集合」 | **推断**（现实现只回 Boolean/acceptance；需 V2 + 实现验证） |
| H2 | `affected` 含目标（A1）可由契约描述 + 运行期断言落地，不改 `string[]` 类型 | **已定**（Q3=B+Q4=A；A2 删除）；需 WP2 契约测试 |
| H3 | `cascade` 作记录/帧注记即可满足审计/UI，不必进 `subagent_state` | **推荐**；若人类要求进状态机则重开 WP2 |
| H4 | guard 可在不改 f34 T3-5 证据语义的前提下归并为一条聚合 record（G1） | **G1 已定**；仍需 f34 owner ack/JOINT-F34；C-f34-3 双态（f34 §23.2 授权闭合 / f39 重算未达成） |
| H5 | `EurekaAgentService.ts` 的 f39-only 区段可落地；`buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707` / `stopGovernanceChild:5296-5303 + 5360-5368` 需 JOINT-F34 | **AUTH-CH + JOINT-F34**（2026-11-05）；**§4.2.1 补列仍待主线程** |
| H6 | F20 纳入 cascade 语义但无 record；迁移前允许 `failed(human_aborted)` 残余 | **P1-2 定案**：F20 后代 = `cancelled/cascade`（迁移后）；**无 record = `R-F20-1`**，不作为 affected 对账对象；迁移前 human_aborted 为已登记残余 |
| H7 | root 旧 const（actor=guard/state=failed/human FORBIDDEN）可被统一根记录替换 | **待 V1**；主推 MAJOR 2.0.0；未批不得改写旧语义 |
| H8 | runId 可由核 run/turn 或 `sessionId+startedAt+seq` 稳定生成 | **W0 冻结**（来源优先级/回退格式/seq 单调源）；WP8-R 只消费；见 spec §2.0.1 |
| H9 | f27/f34 终态不可逆可 ERRATA 为 run 级而不否决既有证据 | **待 f27/f34 owner ack**；ERRATA 前不得引用旧口径为 f39 绿证 |
| H10 | terminalFacts 已 run-aware（R8 E4），本轮只需补 runId 填充/迁移/7 点审计 | **已实证**（代码 `services/subagent/terminalFacts.ts`：`isTerminalFactActiveForRun` 只吃 `runStartedAt`；history 为**内存 max 8**；localStorage 只持久化当前 fact）；**runId 优先、runStartedAt 回退**；不重写机制 |
| H11 | 跨回合存在性可用 `usageInstances` reuse instance 承载，且不破 `subagent_tree` id 唯一 / `turnArchive` 0 交集 | **已实证**（`usageInstances.ts` / `archiveGrouping.ts` / `turnArchive.ts`）；**不引 occurrence 节点** |
| H12 | 子树活动可由 cherry 聚合核 `/status`+`/children` 得到；`nodeActivity=waiting_children` 可表达父等待（非 run 状态） | **已定**（v12/v13）；unknown fail-closed；spawn 宽限；renderer 只投影 |
| H13 | 核 `cancelBackgroundJobs` 可通过 session parent 闭包修复中间 job completed 的断点 | **静态推断**（调查 P8）；需 V2 + 3 层真实样本；cherry `/children` 兜底 |

### 7.2 重开条件

| 触发 | 动作 |
|---|---|
| 人类 V2 拒绝核改 | WP1 停；**不得退回 A2/快照口径**（已删除）；统一语义不可达 → 呈人类裁 + 登记缺口；spec §5.1 重评 |
| 人类要求 `cause` 进 `subagent_state` | WP2 重开：`subagent_state` 在 run incarnation 1.2.0 基础上 1.2.0→1.3.0 MINOR + 重审 f27 I2/M13 |
| f34 ack / JOINT-F34 / T3-5 重算未确认 | WP5 停；C-f34-3 记「未达成」；N6/N13 维持待裁；V3 不上报通过 |
| §4.2.1 未补列 f39（含 R2 测试 / ReceiptDrawer） | WP3/WP4/WP5 BLOCKED；AUTH-CH/UI/TEST 不替代补列；不得绕过 |
| f27 owner 未给 module12 令牌 / V5 未过 | WP4 停；不得以「f39 自建」直写 |
| 全局停止/F20 无 record 被当作有 record 对账 | 立即停；改记 `R-F20-1`；不得写「一律已统一」 |
| root 版本未过 V1 | WP3/WP5 不落 root human 变体；旧 guard-only 语义保持 |
| f34 T3-5 证据被推翻 | 返回闸门包（证据 + 选项）→ 人类；不得自行改判 |
| 新终止入口出现（close/delete/abandon） | 重评「另一轴」边界；不得并入本语义（I7） |
| WP8 runId/state 迁移与 M13/f34 冲突 | WP8 停；f27/f34 ERRATA + 人类裁；不得静默改判 |
| WP9 usage instance/terminalFacts 与 f27 冲突 | WP9 停；f27 owner 令牌/ERRATA；不得覆盖旧 turn；不得回退 occurrence 节点 |

---

## 八、变更区（append-only）

- **v1（2026-11-06）**：初版——WP1–WP7、六列矩阵、冲突图、串并行/令牌、组级层/叶、回退、假设/重开。依据 = spec §二/§五。
- **v2（2026-11-06，T1 阻断回修）**：P0-1 id 空间分面（核/cherry/kernelOnly；WP1/WP3/WP6）；P0-2 G1 已定、G2 已否决；P0-3 module12 归 f27 + 令牌/V5；P1-4 全局停止/F20 入 WP3/WP7；P1-8 f39 vs f34 I 组区段拆分；P1-9 组级产物路径；P1-10 WP4 测试落点；P1-13 V5；P1-14 独立集/着色复算；P2 WP 消费者/成本窗口、WP6 精确文件、WP3→WP4 并行理由、依赖边更新。
- **v3（2026-11-06，T1 聚焦复审 P0=4/P1=10）**：P0-A/B root 统一记录 + human global stop；P0-C R2/ReceiptDrawer 授权；P0-D f34 JOINT-F34 + C-f34-3 双态（f34 §23.2 授权闭合 / f39 重算未达成） + N6/N13 待裁；P1-a K 单一地址；P1-b K 分区/M 反演；P1-c F20 定案；P1-d N6/N13/C-f34-3；P1-e G1 单一真相；P1-f 授权层级/区段令牌签发人；P1-g ReceiptDrawer；P1-h WP1→WP6 接口依赖 + 可运行 checker；P1-i T2 作用域；P1-j cascade 只对有 cherry id；P2 条件式版本/checker/log/WP2 组级判断。
- **v4（2026-11-06，T1 第三轮 P0=1/P1=5）**：红线 JOINT 矛盾清零；C-f34-3 双态；F20 定案；root 2.0.0 消费者审计；global stop root record 设计；WP3 scope 运行期闸门；P2 项。
- **v5（2026-11-06，T1 第四轮 P0=0/P1=1）**：K 传输链（U0 adapter/bridge→cherry→terminateClusterNode）；K∪cherry-leg；T3/T4 机判；checker `--check-order`；P2-1~10。
- **v6（2026-11-06，T1 第五轮 P1-NEW）**：设计 A 收敛 `K := K_target`；不扩 ChildSessionCoordinator；产品链 abort/interrupt，terminate 仅探针；多 abort 不汇总；preBusy 限定；outcomes 子集校验；测试授权补 rootTerminal/clusterActions。
- **v7（2026-11-06，T1 第六轮 P1-NEW）**：语义收敛「所有下级 = 仍在运行」；`stopGovernanceChild` 返回 `{final, abortK?}` 唯一 K 载体；目标 abort K_target 权威；T4 outcomes 先经 M 映射；TerminalCause 不增 cascade；record 回填后发；cherryLeg 排除 M(K_target_in)。
- **v8（2026-11-06，T1 第七轮 P1-1）**：governance-child K 腿补 `_handle_child_interrupt` 合并 K、`interruptGovernanceChildConfirmed` 返回 `{...settle, abortK}`、`stopGovernanceChild` 捕获；P2-1~10 同步。
- **v9（2026-11-06，run/turn 重写）**：新增 WP8 run 生命周期 / WP9 回合存在性、G-RUN/G-TURN、P5/P6/P7、S1–S8、f27/f34 ERRATA；T10/T11；保留 v8 K 链。
- **v10（2026-11-06，T1 第九轮回修）**：P0-1 回合存在性改为 `usageInstances` reuse instance（不引 occurrence）；P1-1 runId/turnId 不变式；P1-2 terminalFacts 已 run-aware + 7 点；P1-3 record store；P1-4 root/kernel-only run；P1-5 state/f34 ERRATA；P1-6 T10/T11 选择器/API；P1-7 module12 `src/domain/**` REC 独占；P1-8 WP8-C/WP8-R、WP9-F27/WP9-M12 + 证据目录（w5/w6/w7、G-RUN/G-TURN）；P2 cascade `(sessionId,runId)`/requiredness/blocked。**graph 节点仍 WP8/WP9（子包在矩阵拆分），P0..P7 批次保持；checker 复算见 §4.3**。
- **v11（2026-11-06，T1 第十轮回修）**：P1-1 idle/终态 target no-op；P1-2 RunAffect 值域；P1-3 `stopGovernanceChild` 向后兼容 `ChildLifecycleStatus & { abortK?: KTarget }`；P2-1 cascade 去重；P2-2 T11 实际锚点/并集；P2-3 `data-run-id` 新增；P2-4 f34 `spec.md:203`；P2-5 record store 256；P2-6 run 设计 superseded；P2-7 terminalFacts 持久化/门；P2-8 I3 frame/record 边界；P2-9 T12。P0..P7 批次/图不变。
- **v12（2026-11-06，T1 第十一轮回修；人类终裁）**：activity-scoped 终止（runningRuns(subtree)、targetRunId 可选、全静默 no-op）；`waiting_children` + `subtreeActivity`（T13/S9/S10）；WP1 `cancelBackgroundJobs` session parent 树递归 + `/children` 兜底；WP3 A3e；WP5 waiting 树豁免；WP7 3 层/T13；WP8 waiting/targetRunId 可选；WP9 waiting 投影；P0..P7 批次保持，checker 增加 WP3→WP7-B 显式序。
- **v13（2026-11-06，T1 第十二轮回修）**：`waiting_children` 降为 **`nodeActivity` 投影覆盖层**（非 run 状态、非 `isRunning`）；WP8-C 加 cherry renderer `subagentState.ts`，WP9-M12 加 module12 `src/domain/state.ts`；`treeLegConfirmed`；kernel-only `affectedRuns=[]` 例外；顶层归因 = 终止事务；核 `cancelBackgroundJobs` 注入 resolver/返回取消集合；f34 边界（不消费 waiting）；P0..P7 图不变。
- **v14（2026-11-06，T1 第十三轮 P2 回修）**：nodeActivity 载体定案 = renderer `deriveNodeActivity(runState,subtreeActivity)`；不改 run 状态机/`deriveProjections` 签名/`subagent_tree` 1.0.0；`coerceLegacyState` 不变 + `coerceNodeActivity`；`data-state` 9 态 + `data-node-activity`；tree-leg kernel-only；subtreeActivity API 统一；AUTH-UI/§4.2.1 ⑧落地；P0..P7 图不变。
- **v15（2026-11-06，GN-004 W0 审查回修）**：W0 交付（actual id `ses_e5047a37cffeAEhVxIOunklRFw`）；W0 审查 = 警示放行（P0=0/P1=6/P2=12）；P1-1 target run 收录 / P1-2 subtreeActivity id 空间 / P1-3 blocked merge / P1-4 terminalFacts.ts 写面 / P1-5 interruptById truthiness / P1-6 台账；P2-1..P2-12 尽量；P0..P7 图不变；W1 未开始。
