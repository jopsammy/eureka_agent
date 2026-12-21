# F701-a-IS · 增量场景（spec.md）

> **子支线**：F701-a 的集群树增量场景。**共用** `../../note.md` 与 `../../topology.md`；本目录只放本子支线 spec/checklist/tasks。
> **定位**：把集群树 UI 从“默认全树 render/commit”升级为“对象级增量计算 + 提交调度”；终止是最敏感的示波器，不是唯一目标。
> **本版性质**：**执行级增量规格**（v1.1）。读者 = 无上下文接续的 subagent、验证者、独立审查方。
> **不变量边界**：主 `FC4`、`FC-IS-1..7`、`IS-1..7`、对象级身份/版本/脏传播/提交调度、最小终态、N 档位 SLO、**V4 在 IS-P1 前**、**不先上 WebGL**、**F34 R14 外置**均保持；本版只增补**子判据、对象模型、算法、迁移、验证与反局部最优约束**，不改主 FC 编号与语义。
> **禁止**：本文件不授权改主四锚、其他子支线、产品代码、`public/`、`.anchors/`、`current-note.md`。

## 〇、元信息

| 字段 | 值 |
|---|---|
| 子支线 | `F701-a-IS` |
| 分级 | `L2`（随 F701-a） |
| 版本 | `v1.1`（v1 = 提纲；v1.1 = 执行级增量规格） |
| 建立 / 增强日期 | `2026-11-15` |
| 三值状态 | `未闭合（草案；未进入 IS-P0 执行）` |
| 计量 | 工程点 |
| 规划写面 | 仅 `.eureka/specs/F701-a/subs/F701-a-IS/**` |
| 独立审查 | 接续后由执行者在其委派范围内发起 GN-004；本版不自批 |

## 一、Why 与问题定义

### 1.1 目的

让集群树在**状态-only 更新、终止、流式、相机、hover、大 N** 下只更新受影响对象，而不是整棵 VM/树全量重渲；并把“怎样才算真的增量”写成**可复算判据**，防止后续执行者用 memo/开关冒充增量。

### 1.2 价值判据（保持）

1. 状态-only 不重建全 VM；
2. 节点/边/标签/相机/动画独立增量；
3. 终止先给最小反馈，重树后置；
4. N 档位 SLO 可验收；
5. 不先上 WebGL；先对象增量，再按 N 扫描决定底座。

### 1.3 已证伪 / 不得复用的“伪增量”

以下均为工程事实（证据见 `.trae/documents/20261112_模块0_F02第十一轮B_render收口与入口窄化.md`、`20261112_模块0_F02第十二轮子组件RenderCommit优化.md`、`20261113_模块0_F02第十三轮N++工程落地与R13.md`、`20261114_模块0_R13.5c直接插桩再分析与合并报告.md`）：

| 伪增量路径 | 实证结果 | IS 处置 |
|---|---|---|
| 入口订阅窄化（`entryNarrow`） | R11 7 对 A/B：ON p50 368.4 / OFF 376.0，无净收益，默认 OFF | **不得作为 IS 主路径**；仅可作 A/B 对照 |
| `Cube` 子树 `memo`（R12） | 小规模 ON 355.2 / OFF 451.3，配对 Δ −63.2ms、t=−0.42 不显著；store→commit 未降 | **memo 不是增量**；仅可作局部手段 |
| 共享 facts store（R10-P1） | 双订阅拆批处理，总延迟 +121.4ms | **禁止重建** |
| 直写 DOM 终态快车道（U3） | 双路径永久税；终态不得 renderer 合成 | **禁止**；终态只用已确认事实 |
| 把 label solver 当根因 | label solver 中位约 1.4ms；R13.5c `render_end→commit` p50 121.1ms，其中 label layout 100.8ms；`commit→paint` p50 52.8 / p95 289.1 | 标签是**一个层**，不是唯一根因；需分层测量 |

> 结论：IS 的第一等问题是**对象级身份/版本/脏传播/提交调度**；memo、开关、局部快构成不了闭合证据。

### 1.4 当前基线事实（执行者必须先知道）

- `modules/模块12_集群树可视化` 已有 N++ 代码路径：`domain/structureState.ts`（`structuralKeyOf` / `stateKeyOf` / `reuseEqualClusterNodes` / `descendantCountsOf`）、`view/r13PanelMemo.ts`、`view/LabelLayer.tsx` 的 placement 记忆化与 per-label memo、`ClusterTreeCanvas.tsx` 的 rails 几何缓存 / camera 门控 / `IsoNode` 值比较、`ClusterTreeIso.tsx` 的 iso/points 缓存。
- N++ 开关 `__eureka_r13_nplus` **默认 OFF**；R13 实测 `NOT_MET`（single p50 ON 439.6 / OFF 263.8，慢模式由 D_DOM 主导）。**N++ 是可用基座，不等于已闭合。**
- 大 N 路径：`CLUSTER_ISO_MAX_NODES = 160`；`>160` 走 `fallback-large`（`ClusterTreeViewport`，`windowLimit=24`，iso canvas 不挂载）。
- 终止现有“预终止 overlay” `view/preTerminationOverlay.ts` 是**显式非终态**，不得冒充最小终态。
- 主进程/渲染侧的 `A_main`、`D_commit`、`D_DOM` 口径见 F34 R11–R13.5c；IS 不重定义终止语义，只消费 BP 已确认 `TerminalView`。

## 二、不变量

| # | 不变量 | 理由 |
|---|---|---|
| J-IS-1 | **对象级增量**：身份/版本/脏传播/提交调度；memo 只是手段 | 防“开开关式增量” |
| J-IS-2 | 状态-only 更新不得重建全 VM | 根问题 |
| J-IS-3 | 节点/边/标签/相机/动画分层；相机不随 tree commit | 防全树 |
| J-IS-4 | 终止先最小反馈，重树/标签/paint 后置 | 用户感知 |
| J-IS-5 | 大 N 先 N 扫描；WebGL/Canvas 底座后置决策 | 防过度设计 |
| J-IS-6 | 不把 F34 R14 终止测量回归塞进本子支线 | 尾巴在 F701-a FC6 |
| J-IS-7 | 兼容旧交互/可访问性/视觉不退化 | 增量不等于重写视觉 |
| J-IS-8 | 工程点计量 | 与 F701-a 一致 |
| **J-IS-9（增补）** | **单一写主**：每个对象只有一个 owner 写其身份/版本；跨层只读 | 防双真相/互相踩写 |
| **J-IS-10（增补）** | **同 tick 批处理、不跨可见步合并**；终止走优先通道 | 防改变语义/测量口径 |
| **J-IS-11（增补）** | **V4 在 IS-P1 产品码前**；未冻结的 SLO 只作设计输入 | 防先写后定阈值 |
| **J-IS-12（增补）** | **F34 R14 只读引用、不重跑、不塞回归**；R14 尾巴归 FC6/TAIL | 支线解耦 |

## 三、闭合判据（主 FC 不变；新增子判据）

> 主判据编号与语义保持不变；`FC-IS-x.a/b/...` 为执行级子判据，全部通过才可主张对应主判据通过。证据落点仍为 `test_reports/f701a/is/**`。

| # | 主判据（保持） | 子判据（增补） | 证据 |
|---|---|---|---|
| **FC-IS-1** | 场景对象模型冻结（Node/Edge/Label/Camera/Animation/Selection/Terminal） | 1.a 七类对象有 key/字段/版本/owner/生命周期表；1.b 版本与键函数可复算；1.c 独立提交矩阵完整；1.d 状态-only 传播表逐对象定义；1.e 模型单测 + 红先证 | `is/model/**` |
| **FC-IS-2** | 状态-only 更新不重建全 VM；脏传播可复算 | 2.a 事件→脏集合分类确定；2.b 同 tick 批处理 + 不跨步合并；2.c 提交预算与优先通道；2.d R1–R10 可复算判据全过；2.e 全量重建反例必须 RED；2.f 非终止状态更新同样满足（不只终止路径） | `is/diff/**` |
| **FC-IS-3** | 节点/边（rails）按身份/版本增量；不全量 map | 3.a 未变化节点对象引用复用；3.b 未变化边几何引用复用；3.c 状态-only 只改 class/属性；3.d 结构变更走受影响子树/显式记录；3.e 节点渲染体计数 ≤ 脏节点 + 可见 chrome；3.f 无全量 `iso.nodes.map` 重建证据 | `is/node_edge/**` |
| **FC-IS-4** | 标签/相机独立层；相机不被 tick 重置；标签按需重解 | 4.a label placement 键不含 node.state；4.b 状态-only 不重解 placement；4.c 相机版本只在结构 bounds/显式 fit/resize/focus/用户操作时递增；4.d 状态-only fit 调用数 = 0；4.e 相机变更不触发 tree commit；4.f per-label 值比较 bail 可计数 | `is/label_camera/**` |
| **FC-IS-5** | 终止最小终态反馈先提交；重树后置 | 5.a 终止事实必须来自已确认 `TerminalView`（禁止乐观）；5.b 目标节点 DOM flip 早于结构重树 commit；5.c 级联终止按 scope/cascade 逐节点最小反馈；5.d 预终止 overlay 不满足本判据；5.e 最小终态不触发全量 label 重解/camera fit；5.f 顺序断言可复算 | `is/terminal_ui/**` |
| **FC-IS-6** | N 档位 SLO：10/20/50/100/160/200 的 FPS/long task/commit；**阈值由 V4 冻结**；未冻结则当前不可判定 | 6.a 六档各 ≥21 有效样本（或声明不可判定）；6.b 路径记录（iso/fallback）；6.c FPS/long task/commit/label/camera/terminal 六类指标齐全；6.d V4 阈值指纹在案；6.e 未达写 `NOT_MET`，不得改判据；6.f 大 N 决策路径有记录 | `is/n_slo/**` |
| **FC-IS-7** | 旧交互/视觉/可访问性无回归 | 7.a DOM 锚点 parity；7.b 键盘/焦点/aria；7.c hover/选中/终止/回放/归档交互；7.d 标签预算/避让/leader；7.e reduced-motion；7.f 视觉截图或结构对比基线 | `is/regression/**` |

## 四、场景对象模型（执行级冻结草案；V4 前可文字级调优，V4 后冻结）

### 4.1 对象总表

| 对象 | key | 身份 | 核心字段 | 版本 | owner | 生命周期 | 可独立提交 | 消费者 |
|---|---|---|---|---|---|---|---|---|
| **Node** | `nodeId`（呈现 id；真实 child session id 另存映射） | 同一呈现 id 不得跨会话/跨 incarnation 复用 | `id/parentId/depth/rootId/role/state/displayName/children/terminated/origin*/newTurn/arbitration/incarnation` | `structV`, `stateV`, `displayV`, `terminalV` | host VM builder（Trigger） | create → state/display update → terminal → tombstone/archive → remove | 是（节点子树） | Canvas、Label、Panel、HUD |
| **Edge** | `edgeId = childNodeId`（每节点一条入边） | 随子节点身份；父变更即结构变更 | `from/to/d/branch/duration/bucket/state/dim/fresh/flow` | `edgeGeomV = structV(parent)+structV(child)`；`edgeStateV = stateV(child)+focus/selection` | Canvas | 随节点 create/remove | 是（状态属性） | Canvas rails、动画 |
| **Label** | `nodeId` | 随节点；文本/placement 不得跨节点复用 | `text/tier/fontSize/x/y/dx/dy/width/height/anchor/pinned/leader/bucket/hidden/selected/hovered` | `labelPlacementV`（结构+相机+viewport+成员/选中几何+points+overlay+名称）；`labelStateV`（state bucket+displayName+selection/hover） | LabelLayer | 随节点/预算/选中 create/update/remove | 是（label 层） | Overlay、hover 卡 |
| **Camera** | 单例/Canvas | 每次 apply 产生新版本；不得被状态 tick 隐式重建 | `id/k/tx/ty/instant` | `cameraV` | Canvas | fit/focus/user/pan/zoom/resize | 是（world transform + label 投影） | Canvas、Label |
| **Animation** | `nodeId/edgeId + kind` | 随对象；kind 独立 | `phase/startMs/duration/reduced` | `animV`（可选，rAF 时钟） | Canvas/动画层 | start → running → stop（终止/移除/reduced） | 是（rAF/CSS） | Canvas、Label |
| **Selection** | `selectedId` / `hoverId` | 局部 UI 身份 | `selectedId/hoverId/focusSets` | `selectionV` | Panel | set/clear | 是（受影响节点/标签/边） | Node、Label、Edge、Panel |
| **Terminal** | `nodeId + terminalId/requestId` | 一次终止事务一身份；幂等 | `confirmed/endedAt/reason/scope/cascade/source` | `terminalV` | host（来自 BP） | pending（非终态 overlay）→ confirmed → archived | 是（优先通道） | Node、Label、HUD、详情卡 |
| **Stats** | 单例 | 由节点桶计数派生 | `total/running/blocked/requested/completed/terminated/unknown` | `statsKey`（值键） | host VM builder | 每次计数变化 | 是（HUD） | HUD、Panel |

### 4.2 版本与键（必须纯函数、可复算）

| 键 | 覆盖字段 | 不覆盖（禁止混入） | 用途 |
|---|---|---|---|
| `structuralKeyOf(vm)` | `rootId/order/parentId/depth/children` | `state/terminated/displayName/arbitration` | 布局、iso、rails 几何、结构提交 |
| `stateKeyOf(vm)` | `state/terminated/displayName` | `parent/children/depth/order` | 快速拒绝；**不单独作为语义等价判据** |
| `nodeValueEqual(a,b)` | 节点全字段浅值（数组逐元素、对象逐键一层） | — | 节点对象复用 / memo 安全网 |
| `displayKeyOf(node)` | `displayName/role` | `state` | 标签文本/角色 |
| `edgeGeomKeyOf(edge)` | `from/to/d/branch/duration` | `bucket/state/dim/fresh` | rails 几何缓存 |
| `edgeStateKeyOf(edge)` | `bucket/state/dim/fresh/flow` | `d` | 只改 class/属性 |
| `labelPlacementKeyOf(labelInput)` | `structuralKey + camera + viewport + memberIds + forcedIds + hover/selected + names + points 几何 + overlays` | `node.state`（bucket 除外） | placement 记忆化 |
| `labelStateKeyOf(node, selection)` | `state bucket + displayName + selected/hovered/hidden` | `x/y/anchor/leader` | per-label bail |
| `cameraV` | 每次 `applyCamera` 递增；值未变不 setState | 节点状态 | 相机提交 |
| `selectionV` | 每次 selected/hover 变化递增 | 节点状态 | 选中提交 |
| `terminalV` | 每次 confirmed terminal 递增 | pending overlay | 最小终态 |
| `statsKey` | 六桶 + total 的值 | 节点顺序 | HUD 提交 |

> 纪律：`stateKeyOf` 只覆盖部分字段，**不得**用它单独判断“语义无变化”；必须叠加 `nodeValueEqual` / `clusterTreeValueEqual` 安全网（现有 `r13PanelMemo.ts` 已按此纪律实现，IS 沿用，不得弱化）。

### 4.3 生命周期

| 对象 | create | update | 终止/归档 | remove |
|---|---|---|---|---|
| Node | 新 child 登记 / 根建立 | 状态/显示/活动更新；结构变更改 parent/children/depth | `terminalV+1`，保留 tombstone 供归档/回放 | 会话删除或显式裁剪；先移除边/标签/选中引用 |
| Edge | 随子节点 create | 几何随结构；状态随子节点 | 终止后保留（状态色变化），不删除 | 随子节点 remove |
| Label | 入预算/选中/hover 链 | 文本/placement/state bucket | 终止后仍可显示（异常/终态），除非预算裁剪 | 随节点 remove 或预算退出 |
| Camera | 首次 fit | fit/focus/user 显式 | 终止不触发 fit | 卸载 |
| Animation | 结构新增/流式/running | rAF/CSS | 终止/移除/reduced 停止 | 随对象 |
| Selection | 用户点击/hover | 变化 | 终止后保留选中（详情卡可读终态） | 节点删除/清空 |
| Terminal | 确认终止事实 | scope/cascade 逐节点 | archived | 不回退（终止不可逆） |
| Stats | VM 构建 | 桶计数变化 | — | 根切换重建 |

### 4.4 状态-only 传播表（示例；执行时必须逐类覆盖）

以“子节点 `running → completed`”为例：

| 受影响对象 | 变化 | 不变化（必须复用） |
|---|---|---|
| Node | 目标节点新对象（`stateV+1`）；祖先/兄弟节点对象引用不变 | 全 VM 结构、order、parent/children/depth |
| Edge | 目标节点入边 `edgeStateV+1`（bucket/state/flow） | `edgeGeomKey`、`d` 字符串、边顺序 |
| Label | 目标 label 的 `labelStateKey` 变化（bucket）；若异常态导致预算变化，只影响新增/移除的 label | `labelPlacementKey`、placement 数组引用、其它 label |
| Stats | `statsKey` 变化（running−1/completed+1） | 节点表其余部分 |
| Camera | **不变**；`cameraV` 不递增；fit 调用 0 | — |
| Animation | 若目标原 running：flow/breath 停止；仅目标相关 anim key | 其它节点动画 |
| Terminal | 无（非终止） | — |
| Selection | 无 | — |

> 终止是 `terminalV+1` + 上述 state 传播的**优先通道**版本；不得把“终止优先”实现成“只有终止才走增量”。

### 4.5 所有权与写面纪律

1. **Node/Edge 的身份与版本由 host VM builder 写**；Canvas 只读 node，写 edge 的视觉派生状态（`dim/fresh/flow`）不得改 edge 身份/几何。
2. **Camera 由 Canvas 单写**；Label 只读 camera 投影，不得 setCamera。
3. **Selection 由 Panel 单写**；Canvas/Label 只读。
4. **Terminal 由 host 从 BP 写**；UI 不得凭空产生 confirmed。
5. **Label placement 缓存由 LabelLayer 单写**；Panel/Canvas 不得清空它来“求稳”。
6. 任何跨层写入必须在 `checklist.md` 登记；未登记即越界，回退。

### 4.6 独立提交矩阵

| 提交单元 | 可独立提交 | 必须与谁同帧/协调 | 禁止连带 |
|---|---|---|---|
| 节点状态 | 是 | 目标节点 + 其入边 + 其 label + stats | 不重排 layout、不 fit 相机、不重建全 VM |
| 边状态 | 是 | 子节点状态 | 不改几何、不重建 rails 列表 |
| 标签 placement | 是 | camera/viewport/selection | 不触发 tree commit |
| 标签 state | 是 | 节点状态 | 不重解 placement |
| 相机 | 是 | 标签投影（同一提交内算坐标） | 不重渲节点子树 |
| 动画 | 是 | rAF/CSS | 不进入 React tree commit |
| 选中/hover | 是 | 受影响节点/标签/边 | 不重建 VM |
| 最小终态 | 是（优先） | 目标节点 + 祖先 stats + 入边 | 不等待结构重树、不全量 label 重解 |
| 结构变更（add/remove/reparent/order） | 否（结构提交） | layout + iso + points + 边几何 + label 成员 + 相机 bounds | 不得伪装成状态-only |

## 五、增量算法

### 5.1 流水线

```text
Event(stream/SSE/legacy facts)
  → normalizeEvent()        // 归一为 IsDelta[]（kind/id/fieldMask/sourceSeq/confirmed）
  → classifyDelta()         // structural | state | display | terminal | selection | camera | stats | animation
  → dirtySet.add()           // 去重；终止覆盖 state；stale seq 丢弃
  → batch()                  // 同 tick/同 sourceSeq 窗口；不跨可见步
  → flush(priority)          // 终止优先；其余 rAF/microtask
  → applyDelta()             // 对象级更新；复用未变化对象
  → derive()                 // stats/edges/labels/anim 的受影响集
  → commit()                 // 按预算分片；记录 touched set
  → verify()                 // 开发/测试：R1–R10 断言 + 计数
```

### 5.2 `IsDelta` 与脏集合

```ts
type IsDeltaKind = 'structural' | 'state' | 'display' | 'terminal' | 'selection' | 'camera' | 'stats' | 'animation'

interface IsDelta {
  kind: IsDeltaKind
  nodeId?: string
  edgeId?: string
  fieldMask: string[]          // 例：['state'] / ['parentId','depth']
  sourceSeq: number            // 单调；stale 丢弃
  confirmed?: boolean          // terminal 必须 true
}

interface IsDirtySet {
  structural: Set<string>       // 影响布局的身份
  state: Map<string, Set<string>>
  display: Set<string>
  edges: Set<string>
  labels: Set<string>
  terminal: Map<string, TerminalDelta>
  selection: boolean
  camera: Set<'bounds' | 'fit' | 'user' | 'resize'>
  stats: boolean
  animation: Set<string>
}
```

**分类规则（确定性，不得“猜”）**：

- `parentId/children/depth/order/rootId` → `structural`；
- `state/terminated/arbitration/activity/incarnation` → `state`；
- `displayName/role` → `display`；
- `confirmed terminal` → `terminal` + `state` + `stats` + `labels` + `edges` + `animation`；
- `selected/hover` → `selection`（派生 labels/edges/node props）；
- `fit/focus/pan/zoom/resize/结构 bounds` → `camera`；
- 桶计数变化 → `stats`；
- `flow/breath/growth/reduced` → `animation`。

### 5.3 批处理

- **同 tick 合并**：同一 microtask/rAF 窗口内到达的 delta 合并为一次 flush；终止 delta **不等待**，立即优先 flush。
- **不跨可见步合并**：不得把“用户点击 → 终止”与后续“结构重树”合并成一个 commit；否则最小终态顺序不可证。
- 批处理只改变**提交次数**，不得改变最终状态：最终 VM/DOM 必须与逐条应用一致（差分断言）。

### 5.4 提交预算与优先通道

> 预算参数是**候选默认**，V4 冻结前只作设计输入；V4 冻结后写入 `checklist.md` 指纹，不得执行中调参凑绿。

| 通道 | 内容 | 候选预算（V4 前） | 超预算动作 |
|---|---|---|---|
| P0 终止 | 目标节点状态/终止徽标/祖先 stats/入边 | 单次 commit ≤16ms；目标 DOM flip 立即 | 不拆分目标；其余降级到 P2 |
| P1 可见状态/选中/hover | 视口内节点 + 标签 + 边 | 单次 ≤8ms（p95） | 按可见集分片（每片 ≤64 节点） |
| P2 其它状态 | 视口外/非选中节点 | 单次 ≤16ms | 队列延后到后续帧；不得丢更新 |
| P3 结构重树 | layout/iso/points/边几何/标签成员/相机 bounds | 单次 ≤16ms 目标；超时按受影响子树分片 | 下一帧继续；期间保留最小终态 |

- **不丢更新**：超预算只延后，不合并跨步、不跳过。
- **可观测**：测试期用 `data-is-pending` / 计数器暴露队列，生产不显示。

### 5.5 最小终态算法（终止优先）

```text
onTerminalConfirmed(delta):
  1. terminalStore.apply(delta)                 // 只接受 confirmed；幂等
  2. dirty.terminal.set(nodeId, delta)
  3. dirty.state.set(nodeId, ['state','terminated'])
  4. dirty.stats = true
  5. priorityFlush(P0):
       - 目标节点 state/terminated + 终止徽标/最小 overlay
       - 祖先 stats 文本（只改计数）
       - 目标入边 bucket/state
       - 目标 label state bucket（不重解 placement）
  6. scheduleStructuralRetree(nodeId)            // 下一帧/idle；可拆分
  7. assert: t_terminal_commit < t_retree_commit
             t_target_dom_flip < t_layout_commit
```

级联终止：

- 按 TX `scope/cascade` 逐节点产生 terminal delta；
- 顺序 = 目标节点 → 祖先 stats → 后代（按深度/可见性）；
- 每个节点先最小反馈，再统一结构重树；不得等全部节点处理完才反馈第一个。

禁止：

- 乐观终止（未 confirmed 不写 `terminated/state`）；
- 用 `preTerminationOverlay` 的 entry 满足 FC-IS-5；
- 为了“先反馈”跳过 stats/边/label 的**最小**更新（允许后置重解，不允许状态错）。

### 5.6 状态-only 不重建全 VM：可复算判据

一次状态-only 提交必须同时满足（开发/测试断言，生产可采样）：

| # | 判据 | 复算方式 |
|---|---|---|
| R1 | `structuralKeyOf(prev) === structuralKeyOf(next)` | 纯函数对比 |
| R2 | 新建节点对象数 ≤ 脏节点数 + 1（stats 可新） | 对象身份集合差 |
| R3 | `layout` 引用不变（memo 命中） | `prev.layout === next.layout` |
| R4 | `iso` 与 `points` Map 引用不变 | `prev.iso === next.iso && prev.points === next.points` |
| R5 | `railGeometry` 引用不变；`d` 字符串逐字一致 | 引用 + 字符串对比 |
| R6 | `labelPlacementKey` 不变（忽略 state bucket）；未受影响 label 的 item props 相等 | 键 + `r13LabelItemPropsEqual` |
| R7 | `cameraV` 不变；`fitCamera` 调用数 = 0；`applyCamera` 调用数 = 0（状态-only） | 版本计数 + 探针 |
| R8 | React commit 触及节点 ⊆ 脏节点 ∪ 祖先（仅 stats）；DOM mutation 计数有上界 | MutationObserver / 探针 |
| R9 | `IsoNode` 渲染体计数 ≤ 脏节点数 + 可见 chrome（选中/确认中） | 测试计数器 |
| R10 | 无 `terminal` 参与（本判据只测非终止状态更新） | dirty 记录 |

> 任一不满足：该次更新**不是增量**，FC-IS-2 判 `FAIL`；不得以“有 memo”辩解。R1–R10 的反例必须能 RED（见 checklist 红先证矩阵）。

### 5.7 结构变更算法（分阶段，不冒充状态-only）

- **S1（IS-P1 最小）**：结构变更允许全量 `layoutClusterTree` / `layoutClusterIso` 一次；但必须满足：
  - 只在 `structuralKey` 变化时发生；
  - 状态-only 绝不进入；
  - 相机仅按结构 bounds 规则更新；
  - 变更后仍复用未变化节点对象（`reuseEqualClusterNodes`）。
- **S2（仅当 SLO 需要）**：受影响子树增量重排（parent/children/depth/order 局部）；必须证明与全量 layout 结果等价（差分断言）。
- **S3（可选，V4 后）**：新增/删除的 offscreen 子树延迟布局；不得丢节点/丢边。

### 5.8 相机与 tree commit 解耦

- `cameraV` 只在 `applyCamera` 且 `k/tx/ty` 实际变化时递增；`fitCamera` 只在：
  - 首次挂载；
  - `structuralKey` 的 bounds 变化；
  - 显式 fit 按钮 / resize；
  - 聚焦选中（用户动作）。
- 状态-only / 终止 / 流式文本**不得**调用 `fitCamera`。
- 相机变更时：world transform + label 屏幕坐标同帧更新；节点子树不 re-render（节点只读 camera 的 transform）。
- 相机变更不得触发 `layout/iso/points` 重算。

### 5.9 标签 / 边 / 动画独立层

- **标签**：
  - placement（x/y/anchor/leader）只依赖结构/相机/viewport/成员/选中几何/overlay/名称；
  - state bucket、selected/hovered、hidden 走 per-label props，不重解 placement；
  - 预算成员变化（异常/hover/选中）是**成员变更**，允许只对新入/退出 label 求解；不得全量重解未变化成员。
- **边**：
  - 几何按 `edgeGeomKey` 缓存；状态-only 只改 `bucket/state/dim/fresh/flow`；
  - 动画流只对 `flow` 边启用 rAF/CSS，不对静态边逐帧 setState。
- **动画**：
  - growth（新节点入边 700ms）/ breath（running）/ flow（running 边）；
  - 终止/移除/reduced 立即停止；动画状态不进入 VM。

## 六、迁移策略（从当前默认全树到增量）

### 6.1 目标形态

- 默认路径仍可回退到**旧全树**（`__eureka_is_incremental=false` 时逐字旧行为）；
- 增量路径以 N++ 为基座，补上**终止优先通道**、**提交预算**、**大 N 策略**、**可复算断言**；
- 不引入第二真相：所有对象仍由现有 VM/terminal facts 派生。

### 6.2 分阶段

| 阶段 | 内容 | 产品码 | 入口条件 | 回退 |
|---|---|---|---|---|
| **M0 = IS-P0** | 对象模型 + 键/算法 + 测试桩 + 基线采集 | 否（只设计/测试桩） | P0 / CP1 写面登记 | 无产品影响 |
| **M1 状态-only** | 以 N++ 为基座：结构/状态分离、对象复用、layout/iso/points 缓存、rails 几何、label placement、camera 门控 | 是（IS-P1） | **V4 + IS-CP1b** | master OFF → 旧路径 |
| **M2 终止优先** | 最小终态优先通道；结构重树后置 | 是（IS-P1） | M1 + BP `TerminalView` 接口 | 终止子开关 OFF |
| **M3 大 N 策略** | iso ≤160；>160 fallback 24 行；label 预算；可选 offscreen 延迟/子树折叠 | 是（IS-P1） | M1 + N 扫描 | 大 N 子开关 OFF |
| **M4 结构增量（可选）** | 受影响子树增量 layout / offscreen 延迟 | 仅当 SLO 不达标且 V4 批准 | M1–M3 证据 | 回 M1 全量结构 |

> **不先上 WebGL**：M1–M4 均在 DOM/SVG。WebGL 是 M4 之后的独立评估项，不在 IS-P1 闭合范围。

### 6.3 开关设计（可回退、可 A/B）

| 开关 | 默认 | 作用 | 备注 |
|---|---|---|---|
| `__eureka_is_incremental` | `false` | IS 总开关；OFF = 逐字旧行为 | IS-P1 验收通过后才允许默认 ON；默认值变更须 V4/人类 |
| `__eureka_is_terminal_priority` | `false` | 最小终态优先通道 | 仅 master ON 生效 |
| `__eureka_is_large_policy` | `false` | 大 N 分层/窗口/预算策略 | 仅 master ON 生效 |
| `__eureka_r13_nplus` | `false` | 既有 N++ 内部开关 | master ON 时作为基座；不得单独作为 IS 证据 |
| `__eureka_is_probe` | `false` | 只读计数/断言/Profiler mark | 测试用；生产关闭 |
| `__eureka_is_force_path` | 未设 | `iso`/`fallback` 路径强制 | 仅测试；不得伪造 n>160 数据 |

- 开关读取纪律：模块12 侧可在每次渲染现读 `globalThis`（与 N++ 现有做法一致）；cherry 侧如需开关文件，必须在 CP1 登记并取得人类授权。
- **回退验证**：master OFF 时 DOM 锚点/交互与基线逐字一致（FC-IS-7 子判据）。

### 6.4 N++ / R12 / entryNarrow / 共享 store 的取舍

| 方案 | 取舍 | IS 结论 |
|---|---|---|
| N++ 结构/状态分离 | 已有代码、无 GPU、回退简单 | **采用为基座**；补齐缺口，不重写 |
| R12 `Cube` memo | 已证伪；只影响局部 | 不使用；可留作 A/B 对照 |
| R11 `entryNarrow` | 已证伪；入口订阅窄化无净收益 | 不使用；不作为 IS 前置 |
| R10 共享 facts store | 已证伪（+121ms） | 禁止重建 |
| 直写 DOM 终态 | 双路径永久税 | 禁止 |
| WebGL/G++ | 大 N iso 有局部优势，但 VRAM/路径不符；n>160 生产走 fallback | **不先上**；M4 后再评估 |

### 6.5 迁移验收门

- M1 后：状态-only R1–R10 全过；N≤100 的 commit 不劣于基线（统计显著或非劣）。
- M2 后：FC-IS-5 顺序断言通过；非终止状态更新仍满足 R1–R10。
- M3 后：N=160/200 路径记录正确；fallback 不静默丢节点。
- 任一阶段未过：**停在该阶段**，不得跳到 M4/WebGL；按 checklist 重开条件处理。

## 七、大 N 与 SLO

### 7.1 N 档位与路径

| N | 路径 | 说明 |
|---|---|---|
| 10 / 20 | iso | 小 N 基线；禁止 worker/WebGL/window 过度设计 |
| 50 | iso | 中等 |
| 100 | iso | N++ Phase-3 合成证据的对照档 |
| 160 | iso 边界 | `CLUSTER_ISO_MAX_NODES=160` |
| 200 | fallback-large | 24 行窗口；iso canvas 不挂载；不得用 iso 数据代替 |

> 每档必须记录**实际路径**（`data-cluster-iso` / `data-cluster-window-count` / `data-cluster-iso-force-fallback`）；混算即证据无效。

### 7.2 指标定义（与 F34 口径一致，不另造）

| 指标 | 定义 | 采集 |
|---|---|---|
| `FPS` | rAF 间隔的 p50/p95（idle 5s + 状态突发 5s） | renderer 探针 |
| `long task` | `PerformanceObserver('longtask')` 计数/最长时长 | renderer |
| `D_commit` | `store_post → commit`（React commit/layout effect 完成） | f02 marks |
| `D_DOM` | `commit → 目标 DOM flip` | MutationObserver |
| `label` | `label_start→label_end`、`label_end→label_layout`；placement 重解次数 | f02 marks + 缓存计数 |
| `camera` | `cameraV` 增量、fit 调用数、状态-only fit=0 | 探针 |
| `terminal` | `D_total`（decide→DOM）、`t_terminal_commit`、`t_retree_commit` | f02 marks + 顺序断言 |

### 7.3 候选 SLO（V4 冻结；冻结前只作设计输入，不作通过判据）

| N | FPS p50/p95 | long task（突发 5s） | 状态-only `D_commit` p95 | label p50 | terminal `D_total` p50 | camera |
|---|---|---|---|---|---|---|
| 10 / 20 | ≥55 / ≥45 | 0 | ≤50ms | ≤8ms | <300ms | 状态-only fit=0 |
| 50 | ≥50 / ≥40 | ≤1 | ≤80ms | ≤12ms | <300ms | 同上 |
| 100 | ≥45 / ≥35 | ≤2 | ≤120ms | ≤20ms | <300ms | 同上 |
| 160 | ≥30 / ≥25 | ≤3 | ≤200ms | ≤30ms | <450ms | 同上 |
| 200（fallback） | ≥30 / ≥25 | ≤3 | ≤80ms（窗口内） | ≤12ms | <450ms | 同上 |

> V4 必须冻结：N 档位、路径、每档阈值、指标口径、采样数（每档 ≥21 有效样本）。未冻结 → FC-IS-6 = `当前不可判定`，不得写通过/失败。

### 7.4 大 N 测试设计

每档独立 case（F40 唯一入口）：

1. **idle**：打开面板、无事件 5s，采 FPS/long task；
2. **state burst**：注入 k 个节点状态变更（k=min(N,20)），采 `D_commit`、R1–R10、label 重解数、camera fit 数；
3. **terminal**：终止 1 个（N≥20 时再终止一个子树），采最小终态顺序、`D_total`；
4. **camera**：pan/zoom 前后，采 cameraV、tree commit 次数（应为 0 节点 re-render）；
5. **path**：记录 iso/fallback 与窗口计数；N=200 必须 fallback；
6. **repro**：同档 ≥21 样本；p50/p95；异常样本单列，不得过滤。

### 7.5 大 N 分层/窗口/底座决策规则

按顺序执行，**前一步不达标才进入下一步**：

1. **保持 iso**：N≤160 且 SLO 达标 → 不引入新层。
2. **预算/裁剪**：label budget cap、非可见节点延迟、动画降级（reduced）。
3. **窗口/分层**：N>160 或 iso 不达标 → fallback-large / 子树折叠 / overview；必须显式 omitted，不静默丢节点。
4. **WebGL 评估**：仅当 1–3 全失败且 V4/人类批准；作为 M4 后独立项，**不在 IS-P1 闭合**。

> 禁止：为小 N 提前上窗口/worker/WebGL；为达 SLO 删功能（label/边/动画/详情）；用 fallback 数据冒充 iso。

## 八、执行指引

### 8.1 IS-P0 / IS-P1 门

| 阶段 | 允许写 | 禁止写 | 产出 |
|---|---|---|---|
| **IS-P0（设计/测试桩）** | 本目录；`test_reports/f701a/is/**`；`modules/模块12_集群树可视化/src/__tests__/is*.test.ts(x)` 测试桩；不进入生产 import | 产品源码、`public/`、`.anchors/`、主四锚、cherry 生产文件 | 对象模型、键/算法草案、测试桩、基线 |
| **IS-P1（产品码）** | CP1 白名单内文件（§8.3） | 白名单外任何文件；未授权 cherry；共享核/桥 | 增量实现、N SLO、回归 |
| **IS-CP1b 门** | — | 未过 V4 不得写 IS-P1 产品码 | V4 记录 + 阈值指纹 |

### 8.2 IS-1..IS-7 七项 brief

> 完整七项 brief（角色/边界、交付物、消费者、验收、回退、拓扑依赖、成本窗口）见 `tasks.md §五`；本节只给执行要点。七个叶点编号与主 `IS-1..IS-7` 一致，不新增叶点。

- **IS-1 对象模型**：冻结 §四；纯 domain，零 view。
- **IS-2 增量 VM**：实现 §五脏集合/批处理/预算/断言；不碰 view。
- **IS-3 节点/边**：消费 IS-2；只改节点/rails 增量；不做终止。
- **IS-4 标签/相机**：消费 IS-2；placement/state 分离；相机独立。
- **IS-5 最小终态**：消费 BP `TerminalView`（P0 用旧 facts）；优先通道；顺序断言。
- **IS-6 N/SLO**：测量 + 报告；不改产品语义；V4 阈值。
- **IS-7 回归**：视觉/交互/可访问性；不通过不得合流。

### 8.3 写面 / CP1 白名单（候选；CP1 由 PL/主线程登记后生效）

| 文件 | 允许区段 | 归属叶 | 备注 |
|---|---|---|---|
| `modules/模块12_集群树可视化/src/domain/isObjectModel.ts`（新） | 全文件 | IS-1 | 对象/键/类型；纯函数 |
| `modules/模块12_集群树可视化/src/domain/isDelta.ts`（新） | 全文件 | IS-2 | 归一/脏集合/预算/断言 |
| `modules/模块12_集群树可视化/src/domain/structureState.ts` | 追加版本键/复用辅助；不改既有导出语义 | IS-2 | 现有 API 保持 |
| `modules/模块12_集群树可视化/src/domain/clusterTree.ts` | 仅 add-only 版本字段/构建钩子 | IS-2 | 不改 C1 冻结四字段语义 |
| `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx` | rails/camera/`IsoNode` 增量区段 | IS-3/4 | 不改视觉 token |
| `modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx` | iso/points 缓存/结构提交 | IS-3 | 不改 fallback 语义 |
| `modules/模块12_集群树可视化/src/view/LabelLayer.tsx` | placement/state 分离、per-label | IS-4 | 不改预算/leader 契约 |
| `modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx` | props/memo 区段 | IS-2/4 | 不改内部 state 行为 |
| `modules/模块12_集群树可视化/src/view/r13PanelMemo.ts` | 追加 IS 判据 | IS-2 | 不改既有等价语义 |
| `modules/模块12_集群树可视化/src/view/preTerminationOverlay.ts` | 只读消费/不改语义 | IS-5 | 预终止 ≠ 终态 |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | host 接线/开关/探针区段 | IS-2/5 | **需人类授权 + CP1 登记**；未授权则不改 |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/f02OptimizationSwitches.ts` | 追加 IS 开关读取 | IS-2 | **需人类授权 + CP1 登记**；可改为模块12 自读 `globalThis` |
| `modules/模块12_集群树可视化/src/__tests__/is*.test.ts(x)` | 新增测试 | 全部 | 测试文件不属于产品码 |

**禁止**：白名单外任何产品文件；`public/`；`.eureka/.anchors/`；主四锚；其他子支线；共享核/桥；未授权的 cherry 文件。

### 8.4 执行者接续顺序

1. 读主四锚 + 本子三件 + `../../note.md`（四锚已读记录）。
2. 读 §四/§五，确认对象/键/算法；跑 IS-P0 测试桩。
3. 过 **IS-CP1b / V4**（对象模型、N 档位、SLO 阈值、路径、采样数）。
4. 按 IS-1 → IS-2/3 → IS-4/5 → IS-6/7 执行；每叶先红后绿。
5. 每叶完成后更新 `tasks.md` 台账 + `checklist.md` 证据；不写 `note.md`（PL 汇总）。
6. IS 内部闭合后交 INT；**不得宣称 F701-a 全局闭合**。

## 九、验证矩阵

| 层 | 内容 | 工具 / 方法 | 证据 |
|---|---|---|---|
| **IS-A1 对象模型单测** | 键/版本/生命周期/独立提交矩阵 | renderer-browser / vitest | `is/model/**` |
| **IS-A2 差分断言** | ON/OFF 同事件序列最终 VM/DOM 等价；R1–R10；脏集合可复算 | 纯函数 + renderer-browser | `is/diff/**` |
| **IS-A3 节点/边** | 对象引用复用计数；rails 几何字符串；渲染体计数 | 探针 + Profiler | `is/node_edge/**` |
| **IS-V4 标签/相机** | placement 重解数；cameraV；fit 调用；per-label bail | 探针 + DOM | `is/label_camera/**` |
| **IS-V5 最小终态** | `t_terminal_commit < t_retree_commit`；目标 DOM flip；级联顺序 | marks + MutationObserver | `is/terminal_ui/**` |
| **IS-V6 N 扫描** | 六档 FPS/long task/commit/label/camera/terminal；路径记录 | F40 + renderer 探针 | `is/n_slo/**` |
| **IS-V7 回归** | DOM 锚点、键盘/焦点/aria、hover/选中/终止/回放、reduced-motion、视觉基线 | renderer-browser + 截图/结构对比 | `is/regression/**` |
| **B1 live 注入** | 真实 dev 提示词注入 → 状态变更/终止 → 最小终态 → 场景增量；逐环机判 | MDLT / F40 | `is/live/**` |
| **B2 相机/Hover** | UI 动作（pan/zoom/hover/select）→ 相机/标签独立；不触发 tree commit | MDLT / CDP | `is/live/**` |
| **B3 大 N live** | N=100/160/200 实际路径；FPS/long task；fallback 窗口 | MDLT / F40 | `is/n_slo/live/**` |
| **C 红先证** | 每个新判据 RED（反事实期望 AssertionError）+ GREEN（正向通过） | 两跑制 | `is/redfirst/**` |
| **D F40 证据** | 九件套齐全；六值状态；代码级墙；cleanup | `test_entry_adapter.py` | 各 case 目录 |
| **E 器械自检** | 观测动作确实发生（reload/DOM/注入/进程/端口） | 各案前置 | 各案 `preflight.json` |

**硬约束**：

- 所有通道 A/B 正式执行经 `test_reports/_harness/test_entry_adapter.py`；缺证据不得 PASS。
- 通道 B 必须以**提示词注入驱动真实行为链**；纯 UI 点选只用于纯形态验证（相机/布局可达性可单独，但状态/终止必须注入）。
- 真实 provider 模型 ID 固定 `deepseek-flash`（AGENTS v47）；不得改用其他模型；密钥只读注入、不落盘。
- 器械自检不成立 → `UNDECIDABLE`，不得报产品红/绿。
- 红先证两跑制：RED 必须 `AssertionError`；GREEN 必须通过；两者同时成立才算判据非恒真。

## 十、反局部最优与升级

| # | 反模式 | 判据 / 处置 |
|---|---|---|
| IS-AP1 | **memo 当增量** | R1–R10 任一不过即 FAIL；memo 只可作局部手段，不作闭合证据 |
| IS-AP2 | **只为终止做增量** | 必须用**非终止**状态更新复跑 R1–R10；终止优先通道不是唯一路径 |
| IS-AP3 | **小 N 过度设计** | N≤20 不得引入 worker/WebGL/窗口/复杂调度；新增抽象必须被 ≥2 路径使用或 SLO 证明；否则回退 |
| IS-AP4 | **把 F34 R14 回归塞进来** | R14 只读引用；不重跑、不改 R14 判据；R14 尾巴归 FC6/TAIL |
| IS-AP5 | **为达 SLO 删功能** | 不得删 label/边/动画/详情/可访问性；缺失必须显式计账，不得写成性能收益 |
| IS-AP6 | **改判据/放宽阈值凑绿** | 阈值由 V4 冻结；改阈值/采样/路径 = 重开 V4，不得执行中调参 |
| IS-AP7 | **用 fallback 数据冒充 iso** | 每档记录路径；混算即证据无效 |
| IS-AP8 | **双真相/双写** | 对象 owner 表 + 单一 VM/terminal facts；发现双写即停手回退 |
| IS-AP9 | **提前 WebGL** | 未过 §7.5 步骤 1–3 不得评估 WebGL；评估须 V4/人类批准 |

**冲突升级**（不得自行裁决）：

- 对象模型与 BP 契约冲突；
- SLO 与 feature parity/可访问性冲突；
- N++ 基座与 fallback/收纳路径冲突；
- WebGL 诱惑 / 大 N 底座分叉；
- cherry 写面未授权 / 共享核桥/dev 资源冲突；
- 主 FC 或主四锚需要变更。

升级路径：执行者返回**闸门包**（证据 + 选项 + 待决问题 + 产物路径）→ F701-a-PL / 主线程 → 人类；不得越级宣称闭合、不得私改主 FC。

## 十一、人类汇报（IS 完成后向 F701-a / 人类汇报什么）

### 11.1 必报内容

1. **改动摘要**：文件、开关默认值、路径（iso/fallback）、是否改 cherry（授权编号）。
2. **判据状态表**：FC-IS-1..7 + 子判据，逐项 `PASS / FAIL / BLOCKED / UNDECIDABLE / NOT_MET`，附证据路径。
3. **N 表**：10/20/50/100/160/200 的 FPS/long task/commit/label/camera/terminal；实际路径；样本数。
4. **关键模型/算法**：对象/版本/脏集合/批处理/预算/最小终态；与基线的差异。
5. **回归**：视觉/交互/可访问性；ON/OFF parity；旧路径回退验证。
6. **未证明项**：逐条列 `未证明` / `当前不可判定` 及原因（缺证据、窗口不可用、V4 未冻结、接口未到）。
7. **残余风险**：大 N、慢模式、paint/long task、fallback 收纳、cherry 授权、共享资源。
8. **回退**：master OFF 行为；子开关；数据/证据不丢。
9. **边界声明**：IS 子支线状态 ≠ F701-a 全局闭合；R14 未跑；下一步 INT/TAIL。

### 11.2 未证明项标记纪律

- 无证据：`未证明`（不得写“基本通过/应该可以”）。
- 证据缺口/窗口不可用：`当前不可判定`。
- 证据与预期相反：`FAIL` / `NOT_MET`。
- 只有“前置 PASS + 器械自检 PASS + 逐环判据满足”才写 `PASS`。
- **不得**用“memo 已开/代码已写/单测绿”替代对象级增量证据。

## 十二、风险与降级

| 风险 | 缓解 |
|---|---|
| UI 重写失控 | 场景模型 P0 + 分阶段 M0–M4；先最小终态 + 状态差分 |
| 增量对象模型过复杂 | 只覆盖关键对象；N 扫描驱动；IS-AP3 过度设计门 |
| 相机/标签独立后不同步 | 明确 cameraV/placementV；回归 + 顺序断言 |
| 大 N 底座不确定 | N 扫描后再决定分层/窗口/WebGL；不先上 WebGL |
| 终止最小 UI 违反 F6 | 只用已确认 terminal；预终止 overlay 不满足判据 |
| 慢模式/paint 长任务 | 分层测量（label/commit/paint/longtask）；不把未归因写成 0 |
| R14 尾巴遗忘 | FC6/TAIL；本子支线只读引用 |
| cherry 写面未授权 | 优先模块12 自读 `globalThis`；必须改 cherry 时走 CP1 + 人类授权 |

## 十三、变更区（append-only）

> v1（2026-11-15）：IS 初版；对象级增量、分层、最小终态、N SLO；WebGL 后置。
> v1.1（2026-11-15）：增强为执行级增量规格；新增对象模型/版本键/脏传播/提交预算/最小终态算法/状态-only R1–R10/迁移 M0–M4/大 N 决策/七项 brief 指针/验证矩阵/反局部最优/人类汇报；主 FC4、FC-IS-1..7、IS-1..7、三重语义、MIS、波次、27 叶点不变。

## 十四、交接（三段，强制）

- **(1) 工程过程**：已读 F701-a 主四锚/note、IS 三件、R11/R12/R13/R13.5c 变更档、模块12 代码结构；已把提纲增强为对象/算法/迁移/验证可执行规格。
- **(2) 交接状态**：IS `未闭合（草案；未进入 IS-P0）`；V4 未冻结；IS-P1 产品码未启动；主四锚未改。
- **(3) 最终结果**：本文件 + `tasks.md` + `checklist.md` 构成 IS 执行级三件；未闭合项 = V4/CP1b、对象模型冻结、增量实现、N SLO、回归、R14 尾巴（外部）；不得宣称闭合。
