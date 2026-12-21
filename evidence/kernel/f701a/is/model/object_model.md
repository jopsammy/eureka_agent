# F701-a-IS · IS-1 场景对象模型（P0 冻结候选 v0）

> **性质**：`IS-P0` 设计产物 —— **不是产品码、不是闭合证据、不是已验证增量**。
> **写面**：`test_reports/f701a/is/model/**`（本文件）。产品源码未改；`src/domain/isObjectModel.ts` **未创建**（P1 才允许）。
> **消费者**：IS-2（脏集合/预算）、IS-3（节点/边）、IS-4（标签/相机）、IS-5（最小终态）、IS-6（指标对象）、IS-CP1b/V4（冻结对象）。
> **依据**：`subs/F701-a-IS/spec.md §四`（对象总表/版本键/生命周期/传播表/所有权/独立提交矩阵）。
> **状态（三值）**：`未闭合` —— 表与键可审、桩可跑，但**未冻结**（V4 未过）、**未接产品**、**未测量**。

## 0. 口径与边界

| 项 | 口径 |
|---|---|
| 计量 | 工程点 |
| 本文件主张 | 对象/键/生命周期的**设计口径**，以及「如何可复算地检查口径被实现」 |
| 本文件不主张 | 产品已实现；状态-only 已不重建全 VM；SLO 达标；终止已增量 |
| 禁止 | 以本文件或桩变绿作 `FC-IS-1` PASS；以 memo/开关替代对象身份/版本证据 |
| 冻结门 | V4（对象模型 + N 档位 + SLO 阈值 + 路径 + 采样数）；冻结后本文件升为 `v1-frozen` 并记录指纹 |

## 1. 对象总表（8 类：7 对象 + Stats）

| 对象 | key | 身份（identity） | 核心字段 | 版本 | owner（唯一写主） | 生命周期 | 可独立提交 | 消费者 |
|---|---|---|---|---|---|---|---|---|
| **Node** | `nodeId`（呈现 id） | `nodeId @ incarnation`；同一呈现 id **不得跨会话 / 跨 incarnation 复用身份** | `id/parentId/depth/rootId/role/state/displayName/children/terminated/originInputId/originSource/syntheticContinuation/newTurn/arbitration/incarnation` | `structV`、`stateV`、`displayV`、`terminalV` | host VM builder（模块12 入口 / Trigger 投影） | create → state/display update → terminal → tombstone/archive → remove | 是（节点子树） | Canvas、Label、Panel、HUD、Archive |
| **Edge** | `edgeId = childNodeId`（每节点一条入边） | 随子节点身份；父变更 = 结构变更（不是边身份变更） | `from/to/d/branch/duration/bucket/state/dim/fresh/flow` | `edgeGeomV = structV(parent)+structV(child)`；`edgeStateV = stateV(child)+focus/selection` | **host VM builder（几何派生 `from/to/d/duration`）+ Canvas（仅视觉派生 `dim/fresh/flow`）**；Canvas **不改**身份/几何 | 随节点 create/remove | 是（状态属性） | Canvas rails、动画层 |
| **Label** | `nodeId`（外加 placement 槽位） | 随节点；文本/placement **不得跨节点复用** | `text/tier/fontSize/x/y/dx/dy/width/height/anchor/pinned/leader/bucket/hidden/selected/hovered` | `labelPlacementV`（结构+相机+viewport+成员/选中几何+points+overlay+名称）；`labelStateV`（bucket+displayName+selection/hover/hidden） | LabelLayer | 随节点/预算/选中 create/update/remove | 是（label 层） | Overlay、hover 卡 |
| **Camera** | 单例（`Canvas`） | 每次 apply 产生新版本；**不得被状态 tick 隐式重建** | `id/k/tx/ty/instant` | `cameraV` | Canvas（单写） | fit/focus/user(pan,zoom)/resize | 是（world transform + label 投影） | Canvas、Label、HUD 缩放百分比 |
| **Animation** | `nodeId/edgeId + kind` | 随对象；`kind` 独立 | `phase/startMs/duration/reduced` | `animV`（可选，rAF 时钟，**不进 VM**） | Canvas/动画层 | start → running → stop（终止/移除/reduced） | 是（rAF/CSS） | Canvas、Label |
| **Selection** | `selectedId` / `hoverId` | 局部 UI 身份（不是节点身份） | `selectedId/hoverId/focusSets` | `selectionV` | Panel（单写） | set/clear | 是（受影响节点/标签/边） | Node、Label、Edge、Panel、详情卡 |
| **Terminal** | `nodeId + terminalId/requestId` | 一次终止事务一身份；**幂等** | `status/confirmed/integrity/source/confirmedAt/reason/terminalEventId/scope/cascade` | `terminalV` | host（来自 BP `TerminalView`；**UI 不得凭空产生 confirmed**） | pending（非终态 overlay）→ confirmed → archived | 是（优先通道 P0） | Node、Label、HUD、详情卡 |
| **Stats** | 单例 | 由节点桶计数派生（不含根主会话） | `total/running/blocked/requested/completed/terminated/unknown` | `statsKey`（**值键**） | host VM builder | 每次计数变化（根切换重建） | 是（HUD） | HUD、Panel |

> **计数恒等式（可复算）**：`running + blocked + requested + completed + terminated + unknown === total`。
> **bucket 映射（9 态 → 6 桶，与产品 `bucketOfState` 单一口径一致）**：`requested → requested`；`spawning | running | settling → running`（产品 `deriveProjections.isRunning`：spawning/running/settling）；`blocked → blocked`；`succeeded → completed`；`failed | cancelled → terminated`；`unknown → unknown`（产品把 `unknown` 列在 `TERMINAL_STATES`，但桶仍为 `unknown`）。
> **键 vs 版本（防混用）**：`stateKeyOf`（K-2）是**粗拒绝键**，覆盖 `state + terminated + displayName`，即 `stateV ∪ displayV` 的合取 —— **不得**把它当 `stateV` 的等值或版本号；版本语义见 `keys_spec.md §2`。

## 2. 生命周期

| 对象 | create | update | 终止/归档 | remove |
|---|---|---|---|---|
| Node | 新 child 登记 / 根建立 | 状态/显示/活动更新；结构变更改 `parentId/children/depth`（→ `structV`） | `terminalV+1`，保留 tombstone 供归档/回放 | 会话删除或显式裁剪；**先**移除边/标签/选中引用 |
| Edge | 随子节点 create | 几何随 `structV`；状态随 `stateV` | 终止后**保留**（只改状态色），不删除 | 随子节点 remove |
| Label | 入预算 / 选中 / hover 链 | 文本或 placement 或 state bucket | 终止后仍可显示（异常/终态），除非预算裁剪 | 随节点 remove 或预算退出 |
| Camera | 首次 fit | fit/focus/user/resize（显式） | **终止不触发 fit** | 卸载 |
| Animation | 结构新增 / 流式 / running | rAF / CSS | 终止/移除/reduced 立即停止 | 随对象 |
| Selection | 用户点击 / hover | 变化 | 终止后**保留**选中（详情卡可读终态） | 节点删除 / 清空 |
| Terminal | 确认终止事实（来自 BP） | scope/cascade 逐节点 | archived | **不回退**（终止不可逆） |
| Stats | VM 构建 | 桶计数变化 | — | 根切换重建 |

## 3. 状态-only 传播表（以「子节点 `running → succeeded`」为例）

| 受影响对象 | 变化（必须更新） | 不变化（必须复用原引用/原值） |
|---|---|---|
| Node | 目标节点新对象（`stateV+1`）；祖先/兄弟节点对象引用不变 | 全 VM 结构、`order`、`parentId/children/depth`、`rootId` |
| Edge | 目标节点入边 `edgeStateV+1`（bucket/state/flow） | `edgeGeomKey`、`d` 字符串、边顺序 |
| Label | 目标 label 的 `labelStateKey` 变化（bucket）；异常态导致预算变化时只影响新增/移除 label | `labelPlacementKey`、placement 数组引用、其它 label |
| Stats | `statsKey` 变化（`running−1 / completed+1`），`total` 不变 | 节点表其余部分 |
| Camera | **不变**；`cameraV` 不递增；`fit` 调用 **0** | — |
| Animation | 若目标原 running：flow/breath 停止；**仅**目标相关 anim key | 其它节点动画 |
| Terminal | 无（非终止） | — |
| Selection | 无 | — |

> **非终止优先**：`FC-IS-2.f` 必须用本表复跑（不得只用终止路径证明增量）。终止 = `terminalV+1` + 本表的**优先通道版本**。

## 4. 独立提交矩阵

| 提交单元 | 可独立提交 | 必须同帧/协调 | 禁止连带 |
|---|---|---|---|
| 节点状态 | 是 | 目标节点 + 其入边 + 其 label + stats | 不重排 layout、不 fit 相机、不重建全 VM |
| 边状态 | 是 | 子节点状态 | 不改几何、不重建 rails 列表 |
| 标签 placement | 是 | camera / viewport / selection | 不触发 tree commit |
| 标签 state | 是 | 节点状态 | 不重解 placement |
| 相机 | 是 | 标签投影（同一提交内算坐标） | 不重渲节点子树、不重算 layout/iso/points |
| 动画 | 是 | rAF / CSS | 不进入 React tree commit |
| 选中 / hover | 是 | 受影响节点 / 标签 / 边 | 不重建 VM |
| 最小终态 | 是（**优先 P0**） | 目标节点 + 祖先 stats + 入边 + 目标 label bucket | 不等待结构重树、不全量 label 重解、不 fit |
| 结构变更（add/remove/reparent/order） | **否**（结构提交） | layout + iso + points + 边几何 + label 成员 + 相机 bounds | **不得伪装成状态-only** |

## 5. 单一写主纪律（J-IS-9）

1. **Node/Edge 身份与版本**：host VM builder 写；Canvas 只读 node；Canvas 只写 edge 视觉派生（`dim/fresh/flow`），**不改** edge 身份/几何。
2. **Camera**：Canvas 单写；Label 只读 camera 投影，不得 setCamera。
3. **Selection**：Panel 单写；Canvas/Label 只读。
4. **Terminal**：host 从 BP 写；UI 不得凭空产生 confirmed（含"本地超时补一个终态"）。
5. **Label placement 缓存**：LabelLayer 单写；Panel/Canvas 不得清空它来"求稳"。
6. 任何跨层写入必须登记（`checklist.md`）；未登记即越界 → 回退。

## 6. 与现有产品代码的差异登记（D-IS-*，只登记、不修产品）

> 目的：防止"设计写一套、实现是另一套"的静默漂移。差异在 P1 由 CP1 写面处理；P0 **不改产品码**。

| id | 现有事实（只读代码） | 本模型要求 | 处置 |
|---|---|---|---|
| `D-IS-1` | `structureState.structuralKeyOf` 直接用 `;`/`|`/`.` 拼接，**未转义** | 键必须对分隔符转义（`%25/%3B/%7C/%2C`），否则 id 含分隔符可碰撞 | 登记；P1 由 IS-2 在**新**键实现中修（不改既有导出语义），或经 PL 裁决是否更新既有函数 |
| `D-IS-2` | `structuralKeyOf` 用 `order.length` + 逐 id 迭代（order 隐式在序） | 本模型同口径；但要求**显式**写入 order digest（`order` 序列），避免"同长不同序"仅在迭代时才可辨 | 登记；P1 键函数增 `order` digest |
| `D-IS-3` | `stateKeyOf` 覆盖 `state/terminated/displayName`，产品侧已用 `nodeValueEqual` 安全网 | 本模型保持"`stateKeyOf` 只作快速拒绝"纪律 | 一致；不得弱化 |
| `D-IS-4` | `isoNodePropsEqual` 为手写字段白名单 | 新增消费字段时必须同步比较器 | 登记为 P1 检查项（新增字段 → 比较器同步） |
| `D-IS-5` | `preTerminationOverlay` 为显式非终态（TTL 15s，`shouldShowPreTerminating` 门） | **不得**作为 `FC-IS-5` 的最小终态 | 一致；P0 顺序断言不得用 overlay entry |
| `D-IS-6` | `CLUSTER_ISO_MAX_NODES = 160`；`>160` → `fallback-large`（`windowLimit=24`） | N=200 必须走 fallback 且**显式 omitted**，不得用 iso 数据冒充 | 一致；IS-6 记录路径 |
| `D-IS-7` | 产品 `bucketOfState`（`clusterTree.ts:179-189`）+ `deriveProjections`（`state.ts:57-64`）：`spawning` 属 **running** | v0 草案曾误写 `spawning → requested` | **已按产品口径修正**（2026-11-15，独立审阅 V1 发现）；桩同步 |
| `D-IS-8` | `stateKeyOf` 含 `displayName`，而版本语义把 `displayName` 归 `displayV` | 键是**粗拒绝键**（stateV ∪ displayV），不得当 `stateV` 等值 | 已明确；IS-2 分类须按字段分（`display` vs `state`） |
| `D-IS-9` | Edge 几何由 host 派生（`from/to/d`），Canvas 只写 `dim/fresh/flow` | 单一写主：几何不得由 Canvas 写 | v0 草案 owner 误写为 Canvas → **已修正**（V1 发现）。**与 `subs/F701-a-IS/spec.md §4.1` 的 "Edge owner=Canvas" 措辞冲突**：本模型按单一写主解释（几何=host / 视觉=Canvas），**不私改 spec**，留 V4/PL 统一 |

## 7. 未证明 / 当前不可判定（显式）

| 项 | 状态 | 原因 |
|---|---|---|
| 产品已实现对象级增量 | `未证明` | P0 无产品码 |
| 状态-only 不重建全 VM（产品态） | `当前不可判定` | 未接产品、未测量；P0 只到判据与桩 |
| 终止最小终态先于重树（产品态） | `当前不可判定` | BP `TerminalView` 未到；native 未接 |
| N 档位 SLO | `当前不可判定` | V4 阈值未冻结 |
| 回退 `master OFF` 逐字旧行为 | `未证明` | 开关未实现（P1） |

## 8. 交接（三段）

- **(1) 工程过程**：读 `spec §四` + 现有 `structureState.ts` / `r13PanelMemo.ts` / `preTerminationOverlay.ts` / Canvas/Iso/LabelLayer 关键区段（只读）；产出本模型表 + 差异登记 D-IS-1..6。
- **(2) 交接状态**：IS-1 = `未闭合`（P0 草案 v0）；对象模型**未冻结**（V4 待）。
- **(3) 最终结果**：对象/版本/生命周期/传播表/提交矩阵/写主纪律/差异登记落盘；下一步 = IS-CP1b/V4 冻结 → IS-1 桩并入 P1 键实现 → IS-2 脏集合消费。
