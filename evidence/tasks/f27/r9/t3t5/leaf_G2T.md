# G2-T 叶子报告（W1-β R9 / G2-FIX）：module12 view 呈现层

日期：2026-10-27　范围：module12 usage 锚点 / 复用视觉 / archive 按 instanceId 分组
声明：**不宣称 R9 / W1-β 闭合**（本叶仅交付 view 层写面与判据证据）。

## 一、改动文件（含 SHA256）

| 文件 | 变更 | SHA256 |
|---|---|---|
| `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx` | 修改（add-only 锚点 + 徽标） | `A06182C82F94CC452AF35C58CBAADE08F6E22A4FBB6BB71589F6D156CA8185A0` |
| `modules/模块12_集群树可视化/src/view/ClusterTreeArchive.tsx` | 修改（archive 投影 + M0 反向映射） | `BBE8388CAFD867895AC3B0DC0D134C0F42900EF0C806F65B10EBF17ADA9D867B` |
| `modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx` | 修改（1 行：archive 视图透传 usageByNodeId） | `D0978A2FDF4AC013AC15AD074823517112C268D93B14501522C7669EA48A5656` |
| `modules/模块12_集群树可视化/src/view/archiveGrouping.ts` | **新增**（纯函数投影） | `78CA4A54BC88E87413F6CC64F099A35E5B607386DD2BEE6B88C78FC60ACE6F07` |
| `modules/模块12_集群树可视化/src/__tests__/usageCanvas.r9.test.tsx` | 修改（+1 用例 / 既有断言加强） | `F1323D9F5A1D022B305A91C458C6CEC70DC5362638DC50E665E1416A6FD2AF5C` |
| `modules/模块12_集群树可视化/src/__tests__/archiveGrouping.r9.test.ts` | **新增**（5 用例） | `FB1F55DB08ACC850F53BBD78EEDA860953540CD60922296336FF65D0D9F77D87` |

未触碰：`src/domain/**`（含 turnArchive.ts）、`src/view/index.ts`、`usageInstances.ts`、`usageView.ts`、`cherry-studio-v1.9/**`、`public/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`。未 build module12、未启停任何 dev/live/核/桥。

## 二、新增 / 修改的 DOM 锚点（逐条，来源 = `ClusterTreeCanvas.tsx` IsoNode → NodeWrap）

| 锚点 | 值 | 条件 | 来源字段 |
|---|---|---|---|
| `data-r9-usage-instance` | `usage.instanceId`（与既有 `data-r9-instance-id` 同值） | 命中 usage | `UsageNodeAnnotation.instanceId` |
| `data-r9-usage-origin` | `usage.originInputId`（本次使用回合 origin） | 命中 usage | `UsageNodeAnnotation.originInputId` |
| `data-r9-usage-reuse` | `"true"` | 命中 usage（无命中 → 属性不存在 = null） | `usage` 存在性 |
| `data-r9-usage-badge` | `String(usage.usageCount)`，文本 `×{usageCount}` | 命中 usage | `UsageNodeAnnotation.usageCount` |

徽标定位：`style={position:absolute; right:-6px; top:-6px; pointer-events:none}`（`UsageBadge` styled 承载配色 = `G4_TOKENS`）。
**NodeWrap 自身无内联 style**（测试断言 `getAttribute('style') === null`）；NodeWrap 仍为 `position:absolute; width:0; height:0` 的零尺寸锚点，徽标不参与布局流、不改尺寸/兄弟位置/节点 id/层级/位置算法。

`data-r9-usage-total`（Panel 根）语义未改（仍 = `usageInstanceCount ?? 0`）。

## 三、archive 投影语义（`src/view/archiveGrouping.ts`）

`projectUsageInstanceIds(vm, usageByNodeId)`：
- 仅对 `usageByNodeId[id]` 存在、`instanceId` 非空且 `!== id` 的**真实存在**节点替换；
- 同步重写 `nodes` 键、`node.id`、`node.parentId`、`node.children`、`order`；`rootId` 被映射时同步（另同步 `node.rootId` 保持投影 VM 自洽）；
- `instanceToNodeId`: `instanceId → 原 node id`（首个命中优先，遍历 `vm.order` 保证确定性）；
- **原 VM 不改**：结构逐层浅拷贝（节点对象 / children 数组 / order / stats 均新建）；
- 无注记（缺省/null/空/`instanceId === id`）⇒ 等价投影（`toEqual(vm)`、`instanceToNodeId = {}`）。

`ClusterTreeArchiveView`：
- `buildTurnArchive({ vm: projection.vm, ... })` ⇒ 当前回合组键 = instanceId；
- `history` 记录原样传入（保持真实 `childSessionId`，创建 origin 实例）；
- M0 缩略图：`m0NodeIds = currentIds.map(groupId => instanceToNodeId[groupId] ?? groupId)`，仍用真实 `vm` 渲染真实节点；`data-archive-m0-count` 仍 = 组键数；
- **无 try/catch**：`TurnArchiveError` 不吞。

## 四、RED / GREEN（两跑）

日志：`C:\Users\jopsa\AppData\Local\Temp\opencode\g2t_red.log` / `g2t_green.log`（另 `g2t_all.log` / `g2t_tsc.log`）。

**RED（实现前，EXIT_CODE = 1）**：
- `Failed Suites 1`：`archiveGrouping.r9.test.ts` —— `Error: Failed to resolve import "../view/archiveGrouping" ... Does the file exist?`
- `Failed Tests 1`：`usageCanvas.r9.test.tsx > R9 usage DOM：Canvas 节点注记 > 命中节点：usage-instance / usage-origin / usage-reuse 新锚点…` —— `AssertionError: expected null to be 'reuse:msg_root_t2:session_child_1' // Object.is equality`
- 计数：`Test Files 2 failed (2)` / `Tests 1 failed | 4 passed (5)`

**GREEN（实现后，EXIT_CODE = 0）**：定向两文件 `Test Files 2 passed (2)` / `Tests 10 passed (10)`。
- `archiveGrouping.r9.test.ts`：5 passed
- `usageCanvas.r9.test.tsx`：5 passed（原 4 + 新 1）

## 五、archive 反例 / 正例结论（domain 只读 import 真实 `buildClusterTree` + `buildTurnArchive`）

构造：root + `session_child_1`（origin = `msg_root_t2` 当前回合）；history 记录 `originInputId=msg_root_t1`、`nodeIds=['session_child_1']`、snapshot 独立（rootId=`root`）。

| 方向 | 结论 |
|---|---|
| **反例（不投影）** | `buildTurnArchive({vm, rootInputId:'msg_root_t2', history})` **抛出 `TurnArchiveError`**，message 含 `session_child_1`（跨原点业务节点 id 交集非 0）。断言 `toBeInstanceOf(TurnArchiveError)` 通过 ⇒ 判据非恒真。 |
| **正例（投影后）** | 不抛；`currentTurn.nodeIds` 含 `reuse:msg_root_t2:session_child_1`、不含 `session_child_1`、含 `root`；组键交集（current vs history）= `[]`；`history.nodeIds = ['session_child_1']`；`history.nodeIds ∩ instanceIds = []`；`instanceToNodeId['reuse:msg_root_t2:session_child_1'] = 'session_child_1'`（真实 nodeId 交集 = 1 属合法复用）。 |
| **纯函数性** | 原 vm `toEqual(structuredClone(vm))` 且引用不同；投影 VM 键/节点 id/parentId/children/order 同步；无注记 ⇒ 等价投影 + 空映射；`instanceId === id` 不替换；`null` 入参同无注记。 |

## 六、module12 全量 + tsc

- 全量：`Test Files 13 passed (13)` / `Tests 206 passed (206)`（既有 200 + 新增 6 = archiveGrouping 5 + usageCanvas 1）。
- `tsc --noEmit`：`EXIT_CODE = 0`。
- 每次单跑墙钟 ≤ 5s（远低于 5min 上限）。

## 七、残余风险 / 偏差

1. **`archive.replay` 跟随投影**：`buildTurnArchive` 内 `replay = deepFreezeTree(replayOf ?? vm)`，传入投影 VM 后 `archive.replay`（当前组件未消费）也带 instanceId。若后续消费者需要「真实 id 回放」，需显式用 `replayOf` 传入原 vm（未改，属下游接线问题）。
2. **`node.rootId` 一并映射**：任务只点名 `nodes` 键/`node.id`/`parentId`/`children`/`order`/`rootId`；本实现额外同步 `node.rootId` 以保持投影 VM 内部自洽。行为在「root 无注记」下零差异（测试覆盖）。
3. **Panel 未改动**：已确认 `ClusterTreePanel` 已把 `usageByNodeId` 透传给 `ClusterTreeIso`，archive 透传只需 Iso 一行；`data-r9-usage-total` 未动。
4. **无变更文档**：本叶写面被限定为列出的源码/测试/报告路径，未新增 `.trae/documents/` 变更档（批次变更档归上游）。
5. **徽标视觉未做人类观感验收**：仅 DOM/内联定位机判；配色取 `G4_TOKENS`，位置 `right/top = -6px` 按任务给定值。
