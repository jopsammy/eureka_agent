# F701-a-IS · IS-1 键函数规格（P0 v0）

> **性质**：`IS-P0` 设计产物。**不是产品实现**；参考桩在 `modules/模块12_集群树可视化/src/__tests__/isObjectModel.test.ts`（仅测试文件，**不进生产 import**）。
> **纪律**：所有键函数 = **纯函数**（零 I/O、零时间/随机、不抛、不改输入）+ **可复算**（同输入同输出，字符串可逐字比较）。
> **状态**：`未闭合`（设计口径 + 桩级验证；产品态 `未证明`）。

## 0. 通用规则

| 规则 | 内容 |
|---|---|
| G-1 转义 | 所有参与拼接的字符串先转义：`%`→`%25`、`;`→`%3B`、`|`→`%7C`、`,`→`%2C`、`=`→`%3D`。目的：id/名称含分隔符时不得碰撞（`D-IS-1`）。 |
| G-2 数值规范化 | 几何类（x/y/dx/dy/width/height/k/tx/ty）统一 `num2(n)=Math.round(n*100)/100`，再 `String()`。目的：浮点尾差不得产生新版本。**维度/深度/计数**用整数直接字符串化。 |
| G-3 缺失值 | `null`/`undefined` 统一写 `∅`；缺失节点（`vm.nodes[id]` 不存在）写 `id|∅`，**不得跳过该 id**（否则丢节点不改变键）。 |
| G-4 顺序 | 成员集合类（`memberIds`/`forcedIds`/`overlayIds`）**先排序再拼接**（字典序）；`vm.order` **不排序**（顺序即语义）。 |
| G-5 纯净 | 不改输入、不缓存外部状态（允许 `WeakMap` 身份缓存，但命中/未命中结果必须一致——缓存只是加速，不是语义）。 |
| G-6 空输入 | `vm=null/undefined/形状非法` → `'∅'`（既有 `structureState` 同口径）。 |
| G-7 禁止混入 | 每个键有明确"不覆盖"清单（见各键）；不得为"更保险"把别的层字段塞进去（否则判 `IS-AP1`/失效判据）。 |

## 1. 键表（12 键）

| # | 键 | 组成（精确） | 不覆盖（禁止混入） | 对应现有产品函数 | 用途 |
|---|---|---|---|---|---|
| K-1 | `structuralKeyOf(vm)` | `r=<esc(rootId)>` `;n=<order.length>` `;o=<esc(order.join(','))>` `;` 逐 `id∈order`：`<esc(id)>\|<esc(parentId ?? '')>\|<depth>\|<children.map(esc).join(',')>` | `state/terminated/displayName/arbitration/origin*/syntheticContinuation/newTurn/incarnation` | `domain/structureState.structuralKeyOf`（无 order digest / 无转义 → `D-IS-1/2`） | 布局、iso、rails 几何、结构提交门 |
| K-2 | `stateKeyOf(vm)` | 逐 `id∈order`：`<esc(id)>\|<state>\|<terminated?1:0>\|<esc(displayName)>` | `parentId/children/depth/order/rootId/role/arbitration/origin*` | `structureState.stateKeyOf` | **粗拒绝键**（≈ `stateV ∪ displayV`）；**不得单独作语义等价判据**，也不得当作 `stateV` 版本号（必须叠加 K-3/K-13） |
| K-3 | `nodeValueEqual(a,b)` | 全自有键：原始值 `Object.is`；数组逐元素；对象**逐键一层**；键集长度不同即不等 | —（它就是安全网） | `r13PanelMemo.nodeValueEqual` / `structureState.shallowEqualNode` | 节点对象复用 / memo 安全网 |
| K-4 | `displayKeyOf(node)` | `<esc(role)>\|<esc(displayName)>` | `state/terminated/parent/children` | 无（新增，P1 落 `isObjectModel.ts`） | 标签文本/角色层 |
| K-5 | `edgeGeomKeyOf(edge)` | `<esc(from)>\|<esc(to)>\|<esc(d)>\|branch=<branch>\|dur=<num2(duration)>` | `bucket/state/dim/fresh/flow` | 无（P1 新增；rails `d` 已在 Canvas 缓存） | rails 几何缓存 |
| K-6 | `edgeStateKeyOf(edge)` | `<bucket>\|<state>\|dim=<dim?1:0>\|fresh=<fresh?1:0>\|flow=<flow?1:0>` | `d/from/to/branch/duration` | 无（P1 新增；现为 rails 属性重算） | 只改 class/属性 |
| K-7 | `labelPlacementKeyOf(input)` | `S=<K-1>` `;cam=<num2(k)>,<num2(tx)>,<num2(ty)>` `;vp=<w>x<h>@<dpr>,safe=<safeRight>` `;mem=<sorted memberIds>` `;forced=<sorted forcedIds>` `;sel=<selectedId\|∅>,hov=<hoveredId\|∅>` `;names=<sorted id:displayName>` `;pts=<sorted id:num2(x),num2(y),num2(labelX),num2(labelY),num2(labelW)>` `;ovl=<sorted preTerminatingIds>\|<sorted confirmedTerminalIds>` `;cap=<labelCap>` | **`node.state` bucket**（state 只走 K-8）；`terminated`（同上）；动画相位 | 无（现有 `LabelLayer` 的 placement 记忆化 key 为内部实现，未导出） | placement 记忆化 / 重解门 |
| K-8 | `labelStateKeyOf(node, sel)` | `<bucket>\|<esc(displayName)>\|sel=<sel?1:0>\|hov=<hov?1:0>\|hid=<hidden?1:0>` | `x/y/dx/dy/anchor/leader/width/height` | 无（P1 新增；现有 per-label memo 为内部实现） | per-label bail |
| K-9 | `cameraV` | 单调计数器；`applyCamera(next)`：`id` 变化 **或** `|k-k'|>1e-6` **或** `|tx-tx'|>1e-6` **或** `|ty-ty'|>1e-6` → `+1`；否则不变 | 节点状态/结构/选中 | `ClusterTreeCanvas.applyCamera`（现有按值 setState，未暴露版本） | 相机提交 / 状态-only 不得递增 |
| K-10 | `selectionV` | 单调计数器；`selectedId`/`hoverId`/`focusSets` digest 变化 → `+1` | 节点状态/相机 | Panel 内部 state（未暴露版本） | 选中提交 |
| K-11 | `terminalV` | 单调计数器；**仅** `status=confirmed && integrity=verified && source=kernel` 且 `terminalId` **首次**见到 → `+1`；同 `terminalId` 重放 → 不变；`pending/failed/aborted` → 不变 | `pending` overlay、UI 本地超时 | 无（P1 新增；现为 `terminalFacts`/直接 props） | 最小终态 |
| K-12 | `statsKey(vm)` | `t=<total>\|r=<running>\|b=<blocked>\|q=<requested>\|c=<completed>\|x=<terminated>\|u=<unknown>` | 节点顺序 / 节点对象 | 无（P1 新增；HUD 现按 `vm.stats` 引用/字段） | HUD 提交 |
| K-13 | `clusterTreeValueEqual(prev,next)` | `rootId` + `order` 序列 + `nodes` 键集逐节点 K-3 + `stats` 值 | —（安全网） | `r13PanelMemo.clusterTreeValueEqual` | VM 级快速拒绝后再做语义等价 |

> **K-13 存在的理由**：`stateKeyOf` 覆盖不全（不含 `arbitration/origin*/children`），单用会**吞掉**真实变化 → 必须 `structuralKey` → `stateKey` → `clusterTreeValueEqual` 三级。**不得弱化为"只用 stateKey"**。

## 2. 版本语义（谁递增）

| 版本 | 递增条件 | 不递增 |
|---|---|---|
| `structV` | `rootId/order/parentId/children/depth` 任一变化 | 状态/显示/终止/仲裁/原点 |
| `stateV` | `state/terminated/arbitration/incarnation`（含 `activity` 若进入 VM） | 结构/相机/选中/`displayName`（归 `displayV`） |
| `displayV` | `displayName/role` | 状态 bucket |
| `terminalV` | K-11 条件 | pending overlay / 重复 terminalId / UI 本地推断 |
| `edgeGeomV` | `structV(parent) ∪ structV(child)` | 子节点状态 |
| `edgeStateV` | `stateV(child) ∪ selectionV(影响该边) | 几何 |
| `labelPlacementV` | K-7 键变化（**不含 state**） | bucket/selected/hovered/hidden（走 K-8） |
| `labelStateV` | K-8 键变化 | placement 字段 |
| `cameraV` | K-9 条件 | 状态 tick/终止/流式文本 |
| `selectionV` | K-10 条件 | 节点状态 |
| `statsKey` | 任一桶计数变化 | 节点顺序 |
| `animV` | 动画 start/stop/reduced 或相位推进 | 进入 VM |

## 3. 不变式（键级，可复算）

| # | 不变式 | 复算方式 |
|---|---|---|
| KINV-1 | K-1 对 `state/terminated/displayName/arbitration/origin*` 变化**不变** | 逐字段变异后比较键字符串 |
| KINV-2 | K-1 对 `parentId/children/depth/order/rootId` 变化**必变** | 逐字段变异后比较 |
| KINV-3 | K-2 对结构字段变化**不变**；对 `state/terminated/displayName` 变化**必变** | 同上 |
| KINV-4 | K-7 对 `node.state` 变化**不变**；对 camera/viewport/member/forced/selection/names/points/overlay/cap **必变** | 逐成分变异 |
| KINV-5 | K-8 对 placement 字段变化**不变**；对 bucket/displayName/selection/hover/hidden **必变** | 逐成分变异 |
| KINV-6 | K-5 对 `bucket/state/dim/fresh/flow` **不变**；K-6 对 `d/from/to/branch/duration` **不变** | 交叉变异 |
| KINV-7a | **拼接型键**（K-5 `edgeGeomKeyOf`、K-7 的 `mem/names/pts/ovl` 段）对分隔符安全：任意 id/`d` 含 `; \| , = %` 时不得碰撞 | 构造碰撞对（见 `criteria.md` M-7） |
| KINV-7b | **K-1 结构键**的分隔符碰撞：**未构造出反例**（组成含 `n=`/`o=` digest，显著降低碰撞面） | 已尝试 `id` 含 `\|` / `children` 含 `.` / `order` 含 `,` 等构造，均因 `n`/`o` 不同而可分 → **`未证明`**；G-1 仍作为**防御性**要求保留，不得据此宣称"已防碰撞" |
| KINV-8 | 无跨会话/incarnation 身份复用：同 `nodeId` 不同 `incarnation` 必须产生不同**节点身份**（`structV` 或 `stateV` 递增） | 构造同 id 双 incarnation |
| KINV-9 | K-11 幂等：同 `terminalId` 重复 apply **不**递增；pending 不递增 | 连发 3 次 / pending 先发 |
| KINV-10 | K-9 幂等：同值 `applyCamera` **不**递增 | 连发同值 |
| KINV-11 | 所有键纯：不改输入（深比较前后相等）、不抛（含 null/缺节点/环引用） | 输入快照对比 + 异常捕获 |
| KINV-12 | 键的**计算顺序**不影响结果（`memberIds/forcedIds` 排序） | 乱序输入同键 |

## 4. 边界与反例（必须能 RED）

| # | 反例（错误实现） | 应触发哪条 KINV | 期望 |
|---|---|---|---|
| C-1 | 把 `state` 混入 K-1 | KINV-1 | 键在状态变化时不等 → 判据失效 → **必须红** |
| C-2 | 把 `node.state` 混入 K-7 | KINV-4 | 状态-only 时 placement 键变化 → 全量重解 → **必须红** |
| C-3 | 用 `stateKeyOf` 单独判定"语义无变化" | KINV-3 + K-13 | `arbitration` 变化被吞 → **必须红** |
| C-4 | K-9 每次 apply 都递增 | KINV-10 | 状态-only 相机版本被刷新 → **必须红** |
| C-5 | K-11 对 pending/重复 terminalId 递增 | KINV-9 | 最小终态可重复提交/乐观 → **必须红** |
| C-6 | 不转义分隔符（**拼接型键**：K-5/K-7 段） | KINV-7a | `('a\|b','c')` 与 `('a','b\|c')` 同键 → **必须红**（已证实） |
| C-6b | 不转义分隔符（**K-1 结构键**） | KINV-7b | **未能构造碰撞对** → 标 `未证明`；不得把 C-6a 的红算作 K-1 的证据 |
| C-7 | 数值不规范化 | KINV-4 | 浮点尾差导致 placement 键抖动 → **必须红** |

> 以上反例的**实际跑法**见 `criteria.md §3`（`IS_IMPL=bad` 两跑制）。

## 5. 交接（三段）

- **(1) 工程过程**：从 `spec §四.2` 的 12 键骨架出发，补齐转义/数值/缺失/顺序规则与"不覆盖"清单；与现有 `structureState`/`r13PanelMemo` 逐条对照，登记 `D-IS-1/2/3`。
- **(2) 交接状态**：键规格 `v0 草案`；参考桩存在但**未并入产品**；V4 未冻结。
- **(3) 最终结果**：12 键 + 12 不变式 + 7 反例落盘；下一步 = V4 冻结键位 → IS-2 以 K-1..K-13 构造脏集合 → IS-3/4 消费。
