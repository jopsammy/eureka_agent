---
timestamp: "2026-10-27 15:16:23"
issue_id: "模块12-20261027-R9-V"
status: "已完成（module12 view 交付 + 通道 A 绿；宿主接线 / live 未做）"
related_files:
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/intentGhosts.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterIntentGhost.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/usageView.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/index.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/ghostHover.r9.test.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/usageView.r9.test.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/usageCanvas.r9.test.tsx"
affected_modules: ["模块12"]
---

# R9 T3–T5 · V 叶执行报告：ghost hover/slot + usage 呈现（module12 view）

> **写面**：仅 `modules/模块12_集群树可视化/src/view/**` 与 `src/__tests__/**` + 本报告。
> **未触碰**：`src/domain/**`、`usageInstances.ts`（既有语义零改动）、cherry、`dist`、`public/**`、`.trae/**`、根 `AGENTS.md`。
> **未执行**：build（RECOVERY_LOCK）、启停 dev/核/桥、live/CDP。
> **不宣称**：R9 / R9-2 / R9-3 闭合；宿主接线完成；任何 live 证据。

---

## 一、文件清单与改动性质

| # | 文件 | 性质 | 改动 |
|---|---|---|---|
| 1 | `src/view/intentGhosts.ts` | 修改（add-only） | `IntentGhostVM.slot` + `IntentGhostState.nextSlot`（单调分配）；`GHOST_HOVER_COPY`（6 条）/`GHOST_HOVER_COPY_CYCLE_MS=2600`/`GHOST_SLOT_STEP_X=18` + `ghostSlotDx` / `ghostSlotPlacement` 纯函数 |
| 2 | `src/view/ClusterIntentGhost.tsx` | 修改（add-only） | hover 命中区 + 轮播文案（默认 2600ms，`copyCycleMs` 可覆盖）；`reducedMotionOverride`；`GHOST_HOVER_COPY` 首条静态；新增 `data-r9-ghost-*` 锚点；仍无 onClick |
| 3 | `src/view/ClusterTreeIso.tsx` | 修改（add-only） | ghost 按 `slot` 排序 + `anchor + slot` 确定性偏移（替换按到达顺序的局部槽）；新增 `usageByNodeId` / `usageInstanceCount` 可选 props 并仅在 current 场景透传 |
| 4 | `src/view/ClusterTreeCanvas.tsx` | 修改（add-only） | `usageByNodeId` / `usageInstanceCount` props；`IsoNode` 命中时 add-only 三锚点；既有 `data-cluster-node` / `data-r9-node-id`（不存在）不动 |
| 5 | `src/view/ClusterTreePanel.tsx` | 修改（add-only） | 新增 usage 可选 props；根 `data-r9-usage-total={usageInstanceCount ?? 0}` |
| 6 | `src/view/usageView.ts` | **新建** | `UsageNodeAnnotation` + `annotateUsageNodes`（只复用 / 只当前回合 / key=sessionId / usageCount 大者 + instanceId 字典序稳定） |
| 7 | `src/view/index.ts` | 修改 | barrel 导出 usage 纯函数/类型、`annotateUsageNodes` / `UsageNodeAnnotation`、`GHOST_HOVER_COPY` / slot 常量与函数 |
| 8 | `src/__tests__/ghostHover.r9.test.tsx` | **新建** | 13 例：文案集 / hover 显示 / 轮播 / copyCycleMs / reduced（override + 真实 matchMedia）/ 离开 / 不可点击 / pointer-events / slot 单调去重 / 新增 ghost 不移动既有 / 无位移动画 |
| 9 | `src/__tests__/usageView.r9.test.ts` | **新建** | 8 例：只复用 / 同回合 / null / 冲突（usageCount、字典序）/ key 非 instanceId / 多 child / null 工时 / 纯函数不改输入 |
| 10 | `src/__tests__/usageCanvas.r9.test.tsx` | **新建** | 4 例：Canvas 三锚点 + 未命中 / 缺省 / Panel total / archive 不注记 |

**`usageInstances.ts` 未改动**（任务允许 add-only，但无需改动；P-2 语义保持原样）。

---

## 二、契约实现口径（可复核）

### 2.1 ghost slot（C-2）

- `ingestIntent` 新 ghost 取 `state.nextSlot`，随后 `nextSlot+1`；同 `intentKey` 去重直接返回原 state（slot 不变）；删除不回退（单调）。
- `ghostSlotDx(slot) = (max(0, trunc(slot)) + 1) * 18`；`ghostSlotPlacement(anchor, slot) = { x: anchor.x + dx, y: anchor.y }`（纯函数）。
- `ClusterTreeIso`：`intentGhosts` 先按 `slot`（再按 `intentKey`）排序，再以 `anchor + slot` 计算；**y 固定**，同一 ghost 生命周期内 x/y 不变（无位移动画）。
- 既有 `anchorOf`、scene 过滤、`turnVisibility='history'` 抑制全部保留。

### 2.2 hover 轮播（C-2）

- 文案集 6 条：`正在链接集群拟态神经…` / `等待子会话接入` / `正在接入子会话` / `正在链接集群拟态神经… 等待子会话接入` / `正在链接集群拟态神经… 正在建立接入通道` / `等待子会话接入… 正在准备接入`。
- 禁止词（测试断言不含）：失败 / 出错 / 完成 / 错误 / 中止。
- 默认周期 2600ms；`copyCycleMs` 仅覆盖周期（<=0/非有限回退默认）。
- `prefers-reduced-motion: reduce`（真实 `matchMedia` 或 `reducedMotionOverride`）⇒ index 恒 0、`data-r9-ghost-copy-static="1"`、无轮播；`GhostCopy` 动画为 `none`。
- **不可点击**：无 `onClick` / 无 `button` / 无 `role="button"`；立方体 SVG/面 `pointer-events:none !important`；仅 `[data-r9-ghost-hover-hit]` 命中区 `pointer-events:auto`。点击前后 `container.innerHTML` 逐字相等。

### 2.3 usage 注记（C-3）

`annotateUsageNodes(instances, turnOriginInputId)`：

| 规则 | 实现 |
|---|---|
| 只复用 | `instanceId === sessionId`（origin 实例）跳过 |
| 只当前回合 | `usageOriginInputId === turnOriginInputId`（回退 `originInputId`）；null ⇒ `{}` |
| key | `sessionId`（非 instanceId；缺失回退 `childSessionId`） |
| 冲突 | `usageCount` 大者；相等取 `instanceId` 字典序小者（输入顺序无关） |
| 值 | `{ instanceId, sessionId, originInputId, usageCount, workTimeMs }`；`workTimeMs` 非有限数 ⇒ null（不伪 0） |
| 纯函数 | 不改输入（测试 `structuredClone` 对照） |

`data-r9-usage-total` = `usageInstanceCount ?? 0`（Panel 根）；archive / replay 不传 usage 到 Canvas ⇒ 历史节点零注记（测试直接渲染 `scene='archive'` 断言全局 0）。

---

## 三、DOM 锚点表（add-only）

| 锚点 | 落点 | 取值 / 条件 |
|---|---|---|
| `data-r9-ghost-hover="1"` | `GhostCopy` 包裹层 | **仅 hover 时存在** |
| `data-r9-ghost-copy-index` | 同上 | `0..5`（reduced 恒 0） |
| `data-r9-ghost-copy` | 同上 | 当前文案（与文本一致） |
| `data-r9-ghost-copy-static="1"` | 同上 | 仅 reduced-motion |
| `data-r9-ghost-hover-hit="1"` | 命中区 | 常驻；唯一 `pointer-events:auto` 面；无 click 处理器 |
| `data-r9-instance-id` | `[data-cluster-node]` 节点 | 仅 usage 命中（current） |
| `data-r9-usage-count` | 同上 | 命中时 `String(usageCount)` |
| `data-r9-usage-session` | 同上 | 命中时 `sessionId`（真实 child id） |
| `data-r9-usage-total` | `[data-cluster-panel-root]` | `usageInstanceCount ?? 0` |
| 既有锚点 | — | `data-r9-ghost` / `intent-key` / `ghost-visibility` / `data-cluster-node` / `data-r9-node-id`（不存在）均未改名、未删除 |

> **落点说明（与任务措辞的细微差异）**：usage 三锚点挂在 `NodeWrap`（承载 `[data-cluster-node]` 的真实节点容器），不是内部 `<svg>` 立方体本体；这样 node id 与注记同一元素、不污染既有 cube SVG 锚点。若 lead 要求锚点落在 `<svg data-iso-state>`，可 add-only 迁移（当前无此需求）。

---

## 四、测试与红先证（通道 A）

### 4.1 命令（module12 cwd，经 `run_pnpm.py` 无窗；单次 ≤5min）

```powershell
# 本叶新增（聚焦）
python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" exec vitest run src/__tests__/ghostHover.r9.test.tsx src/__tests__/usageView.r9.test.ts src/__tests__/usageCanvas.r9.test.tsx --reporter=default

# 模块12 全量回归
python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" exec vitest run --project module12-cluster-tree --reporter=default

# L0 静态
python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" exec tsc --noEmit
```

### 4.2 运行记录

| 轮次 | rc | 计数 | 墙钟（vitest） |
|---|---|---|---|
| **RED（实现前）** | **1** | **15 failed**（输出尾 `13/15`、`14/15`、`15/15`）；`usageView` 模块尚未创建 | ~3s |
| GREEN（新增 3 文件） | 0 | **25 passed / 25** | 4.27s |
| 全量回归（12 files） | **0** | **198 passed / 198** | 5.34s |
| `tsc --noEmit` | **0** | — | ~6s |

### 4.3 红先证明细

| 层级 | 做法 / 证据 |
|---|---|
| 文件级 | **先写测试后写实现**：首次运行 rc=1，15 个失败；可见失败点含 `TypeError: (0, ghostSlotPlacement) is not a function`、`data-r9-instance-id` 为 null、`data-r9-usage-total` 为 null；`usageView.ts` 当时不存在 |
| 用例级 | 3 个新测试文件共 25 个 `it`，每个至少 1 处 `mustThrowAssertion(...)` 反事实断言（故意错误期望，捕获 `error.name === 'AssertionError'`）；调用点覆盖 14 + 9 + 4 次 |
| 判据非恒真 | 正向断言与反事实断言同测例并存；若判据恒真/恒假，反事实断言不会抛 AssertionError，GREEN 不可能 25/25 |
| 实现回归自检 | 若移除 slot 分配 ⇒ `slot 单调` 用例红；若改回按到达顺序局部槽 ⇒ `新增 ghost 不移动既有` 用例红；若移除 Canvas 三锚点 ⇒ usageCanvas 红；若 annotate 把 origin 实例也算入 ⇒ usageView 红 |

---

## 五、残留 / 未闭合（三值）

| # | 项 | 三值 | 归属 |
|---|---|---|---|
| R1 | 宿主装配：cherry 扫描 task block → `planUsageInstances` → `annotateUsageNodes` / `usageInstanceCount` 传入 Panel | **未闭合** | H 叶（lead） |
| R2 | 宿主 ghost 接线：`kernelToCherryId`、ghost 生命周期 tick、真实节点继承 slot | **未闭合** | H 叶（lead） |
| R3 | 人类语义签收：`GHOST_HOVER_COPY` 6 条文案最终措辞（测试只钉主句/禁止词/接入语义） | **未闭合（待人类 [V]）** | 人类 / CP-V |
| R4 | slot 全局单调（跨父锚点共享）；极端多 ghost 的边界收缩/避让未做 | **未闭合（设计增强）** | 后续 |
| R5 | hover 命中区为立方体矩形包围盒（非逐面）；无键盘/焦点交互（ghost 设计为不可聚焦） | **当前不可判定（非需求）** | 后续如需再裁 |
| R6 | live / V2b / V3 未跑（无 dev、无 CDP、无提示词注入证据） | **未闭合** | L / P |
| R7 | `usageInstanceCount` 在 Canvas 被接受但未渲染（总数只在 Panel 根） | **已闭合（按 C-3 口径）** | — |
| R8 | R9 / R9-2 / R9-3 任务闭合 | **未闭合** | R9 lead |

**与 PLAN.md / CP-V ERRATA 的冲突**：无实质冲突。唯一实现细节差异见 §三末「usage 锚点落在 `NodeWrap` 而非内部 `<svg>`」；`instanceId` 未用于 node id / `data-r9-node-id`，符合 SUP-R9-06/07。

---

## 六、三段交接

- **(1) 工程过程**：读 `PLAN.md`（C-2/C-3/写面）→ `CP_V_ERRATA.md`（SUP-R9-03~07）→ P-1 / P-2 报告 → 现有 7 个 view 文件与 3 个测试 → **先写 3 个新测试文件** → RED（rc=1，15 failed）→ 实现 `slot`/hover/slot 放置 → 新建 `usageView` → Panel/Iso/Canvas props + DOM → barrel → 聚焦 25/25、全量 198/198、`tsc` 0。
- **(2) 交接状态**：**V 叶范围内已完成（module12 view + 通道 A）**；宿主接线（R1/R2）与 live（R6）**未开始/未闭合**；R9 任务**未闭合**。
- **(3) 最终结果**：10 个代码/测试文件 + 本报告；证据 = §4 命令与计数（可复跑）＋ §4.3 红先证；残余 = §五 R1–R8。

---

## 七、G-T2b 修正批（2026-10-27，GN-004 `ses_e8350b1b0ffeN233wTTf5OmSwE`）

> **范围**：仍只写 `modules/模块12_集群树可视化/src/view/**` + `src/__tests__/**` + 本报告。未改 domain / cherry / dist / public / .trae / AGENTS.md；未 build；未启停 dev/核/桥。
> **上位口径**：§二「ghostSlotDx … * 18」为修正前历史表述，**本批已由 48 取代**（保留原文、不静默删除）。

### 7.1 P1-11 `data-r9-session-id` 缺失

- **问题**：SUP-R9-07 要求 `data-r9-session-id` = node id，生产缺失 ⇒ 探针 `node_pairing` 的 node_attr 分支永空。
- **改动**：`src/view/ClusterTreeCanvas.tsx:216` 在 `NodeWrap`（与 `data-cluster-node` / usage 三锚点同一元素）add-only `data-r9-session-id={node.id}`；未改/未删 `data-cluster-node`；`data-r9-node-id` 仍不存在；未写 instanceId。
- **测试**：`src/__tests__/usageCanvas.r9.test.tsx:97-111` 断言命中/未命中节点均为真实 node id、且 `!== usage.instanceId`。
- **红先证（真实两跑）**：
  - RED：先加断言、未加实现 → `vitest run usageCanvas.r9.test.tsx` **rc=1，1 failed / 3 passed**，`expected null to be 'session_child_1'`（18:09:17）。
  - GREEN：加实现后同命令 **rc=0，4/4 passed**（18:09:45）。

### 7.2 P1-12 「新增 ghost 不移动既有」恒真

- **问题**：旧用例只比较同一纯函数两次返回值，未渲染第二个 ghost，判据恒真。
- **改动**：测试改为**真实渲染 `ClusterTreeIso`（current）**；`src/__tests__/ghostHover.r9.test.tsx:379-399`：
  1. 仅 A（slot 0）渲染 → 记录 A 的 computed `left/top`（`48px / -84.5px`）；
  2. 再以 `[B(slot1), A(slot0)]` 顺序渲染第二个 ghost → A 坐标**逐字不变**；B−A 横向 = `GHOST_SLOT_STEP_X`；
  3. 反事实：若 A 被推到第二槽（`now + step`），断言必须 `AssertionError`。
- **实现（未改语义，仅确认）**：`src/view/ClusterTreeIso.tsx:207-222` 按 `slot` 排序 + `ghostSlotPlacement(anchor, ghost.slot)`；无位移动画。
- **红先证（消融式）**：临时把 Iso 改成按数组下标分配槽（`ablationIndex`），`vitest run ghostHover -t P1-12` → **rc=1，1 failed / 1 passed / 13 skipped**，`left 96px ≠ 48px`（18:14:06）；恢复 slot 实现后同测例 **rc=0**。

### 7.3 P2-3 ghost 点击冒泡清选择

- **问题**：ghost 命中区点击冒泡到 `Stage.onClick` → `returnOne()` 清掉节点选择。
- **改动**：`src/view/ClusterTreeCanvas.tsx:888-889` 在 `handleStageClick` 增加纯防御早退 `target.closest('[data-r9-ghost]') ⇒ return`。**未给 ghost 增加 onClick / 业务动作**（保持「无 onClick」）；Stage 的其他 Esc/空白点击阶梯不变。
- **测试**：`src/__tests__/ghostHover.r9.test.tsx:401-425`：点击真实节点 ⇒ `data-selected="1"`；再点击 ghost 命中区（pointerdown + click）⇒ 仍 `data-selected="1"`。
- **红先证（真实两跑）**：
  - RED：先加测试、未加早退 → `vitest run ghostHover.r9.test.tsx` **rc=1，1 failed / 14 passed**，`expected '0' to be '1'`（18:11:15）。
  - GREEN：加早退后同命令 **rc=0，15/15 passed**（18:12:02）。

### 7.4 P2-4 slot 步进小于立方体宽

- **问题**：`GHOST_SLOT_STEP_X=18px` < 立方体投影宽（≈45px @ edge 26）⇒ 并发 ghost 重叠。
- **改动**：`src/view/intentGhosts.ts:47` 改为 **48px**（`2·0.866·26 ≈ 45.03`，留 ≈3px）；`ghostSlotDx` / `ghostSlotPlacement` 公式不变；固定槽/无位移动画/A 不因 B 移动的语义不变。
- **测试**：`src/__tests__/ghostHover.r9.test.tsx:342-343` 显式 `toBe(48)` 且 `toBeGreaterThan(45)`；真实 Iso 用例（7.2）验证 A 不动、B−A=48。
- **红先证（真实两跑）**：
  - RED：先把常量断言改为 48、未改实现 → `vitest run ghostHover.r9.test.tsx` **rc=1，1 failed / 14 passed**，`expected 18 to be 48`（18:12:48）。
  - GREEN：改常量后 **rc=0，15/15 passed**（18:13:23）。

### 7.5 本批验证计数（module12 cwd，经 `run_pnpm.py` 无窗）

| 命令 | rc | 计数 | 墙钟 |
|---|---|---|---|
| `exec vitest run src/__tests__/ghostHover.r9.test.tsx src/__tests__/usageCanvas.r9.test.tsx src/__tests__/usageView.r9.test.ts` | **0** | **27 / 27 passed**（15 + 4 + 8） | 2.85s |
| `exec vitest run --project module12-cluster-tree` | **0** | **200 / 200 passed**（12 files） | 5.19s |
| `exec tsc --noEmit` | **0** | — | ~6s |

**新增/变化用例**：ghostHover 13→15（+P1-12 真实 Iso、+P2-3 点击冒泡）；usageCanvas 4（P1-11 扩展断言，无新增 it）；usageView 8（未改）。

### 7.6 本批残余（三值）

| # | 项 | 三值 | 归属 |
|---|---|---|---|
| G1 | 宿主 usage/ghost 装配、真实节点继承 slot | **未闭合** | H 叶（lead） |
| G2 | live / V2b / V3（含 `node_pairing` node_attr 分支实跑） | **未闭合** | L / P |
| G3 | `GHOST_HOVER_COPY` 人类语义签收 | **未闭合（待人类 [V]）** | 人类 / CP-V |
| G4 | ghost 命中区拖拽仍可平移画布（纯视图操作，非业务动作；未纳入本轮 GN-004 项） | **当前不可判定（可选优化）** | 后续 |
| G5 | slot 跨锚点全局单调 + 边缘避让（48px 仅解决同锚点并发重叠） | **未闭合（设计增强）** | 后续 |
| G6 | R9 / R9-2 / R9-3 任务闭合 | **未闭合** | R9 lead |

