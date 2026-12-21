# f27 · CP-V 判别式改写对照（Design 补齐批 · 2026-11-02）

> **批次**：S5 W1-INFRA · GL-S5-W1-INFRA 组 · f27「Design 补齐批」叶。
> **授权**：人类 2026-11-02 **D3 = R-1=① + R-2=①**（`.trae/documents/20261102_模块0_S5W1第二批待裁说明.md:16,149-188`）；本叶只清「CP-V-Design 三项闭合条件」中的 **① 锚点/判别式**，不宣称 CP-V-Design 闭合。
> **性质**：判别式改写材料 + 只读锚点盘点；**零产品代码改动**、**未起实例**、未连 4096/8770/baseline 9333。
> **母本只读**：`test_reports/f27/r9/cp_v/CP_V_SAMPLES.json`（schema `f27.r9.cp_v.samples/1.1.0`，11 样例 / 46 帧 / red 41）**未被覆盖**；V2 落新文件 `CP_V_SAMPLES_V2.json`。

---

## 一、现存锚点全量盘点（生产代码，精确 token，2026-11-02 只读扫描）

> 复算：`python test_reports/f27/w1/design_gap_close/run_probe.py`（输出 `probe_output.json` 的 `anchors` 段）。
> 扫描面：`modules/模块12_集群树可视化/src` + `cherry-studio-v1.9/src/renderer/src`；排除 `__tests__` / `*.test.ts(x)`。**计数口径 = 精确 token 命中行数（不是子串）**——例如 `data-cluster-replay` 与 `data-cluster-replay-active` 是两个不同 token，前者精确命中 1 行，不得把后者计入。
> **全量去重清单（173 token，含每个 token 首个生产位置）** → `ANCHOR_INVENTORY_FULL.md`；下表只列本批使用 / 判定的关键锚点。

### 1.1 本批使用的现存锚点（生产 > 0）

| 锚点 | 生产命中 | 生产落点（文件:行） | 语义 / 取值 |
|---|---:|---|---|
| `data-r9-ghost` | 4 | `modules/.../src/view/ClusterIntentGhost.tsx:99`（DOM；另 :10/:11/:87 为注释） | ghost overlay 立方体（`"1"`） |
| `data-r9-ghost-visibility` | 3 | `ClusterIntentGhost.tsx:101`（DOM；:11/:87 注释） | `visible` / `removing`（`hidden` 不渲染 DOM） |
| `data-r9-ghost-removal` | 1 | `ClusterIntentGhost.tsx:103` | `replaced` / `restored` / `cancelled` / `timeout`（**仅 removing 期可观测**；replaced/restored 立即卸载，见 §四） |
| `data-r9-intent-key` | 2 | `ClusterIntentGhost.tsx:100`（DOM；:10 注释） | `${parent}:${child}` |
| `data-r9-intent-child-kernel` | 1 | `ClusterIntentGhost.tsx:102` | `ses_*` |
| `data-r9-pending-intents` | 1 | `modules/.../src/view/ClusterTreeCanvas.tsx:1144` | GhostLayer 常驻；值 = 已揭示 ghost 数（含 removing） |
| `data-r9-session-id` | 1 | `ClusterTreeCanvas.tsx:216` | 真实节点 id（= childSessionId；根 = root session id） |
| `data-cluster-node` | 13 | `ClusterTreeCanvas.tsx:215`（节点宿主） | 真实节点宿主（**ghost 不是 data-cluster-node**） |
| `data-cluster-solver` | 1 | `ClusterTreeCanvas.tsx:228` | 根节点 = `"true"`（`isRoot`） |
| `data-cluster-state` | 2 | `ClusterTreeCanvas.tsx:220` / `ClusterTreeNode.tsx:130` | 九态原值 |
| `data-cluster-bucket` | 15 | `ClusterTreeCanvas.tsx:221` / `ClusterTreeHudBottomBar.tsx:48-56` | 六桶 |
| `data-cluster-terminated` | 2 | `ClusterTreeCanvas.tsx:222` / `ClusterTreeNode.tsx:132` | `"true"` / `"false"` |
| `data-cluster-stat-total` | 1 | `ClusterTreeHudBottomBar.tsx:93` | 六桶总数（不含根） |
| `data-cluster-stat-running` | 1 | `ClusterTreeHudBottomBar.tsx:94` | running 桶计数 |
| `data-cluster-stat-terminated` | 1 | `ClusterTreeHudBottomBar.tsx:98` | terminated 桶计数 |
| `data-cluster-stat-preparing` | 1 | `cherry/.../ClusterTreeTrigger.tsx:425` | **仅 pendingIntents>0 时渲染**；值 = 接入中 N（非第 7 桶） |
| `data-r9-root-phase` | 2 | `modules/.../ClusterTreePanel.tsx:289`（PanelRoot）/ `cherry/.../ClusterTreeTrigger.tsx:144`（TriggerShell） | `preparing` / `working` / `idle`；**双宿主**：同一选择器可命中 2 个元素。V2 的 S10-C6 已改用 `[data-r9-entry-chip]` 作主判断器，`data-r9-root-phase` 仅作面板副证 |
| `data-r9-entry-chip` | 2 | `cherry/.../ClusterTreeTrigger.tsx:152`（DOM；:133 注释） | `"1"` |
| `data-r9-entry-phase` | 2 | `cherry/.../ClusterTreeTrigger.tsx:153`（DOM；:133 注释） | 同 rootPhase |
| `data-r9-entry-pending` | 1 | `cherry/.../ClusterTreeTrigger.tsx:154` | 入口 pending 数（副证） |
| `data-r9-instance-id` | 2 | `ClusterTreeCanvas.tsx:242` / `:338` | `reuse:<usageOriginInputId>:<childSessionId>`（**不是 node id**） |
| `data-r9-usage-count` | 2 | `ClusterTreeCanvas.tsx:243` / `:338` | 同回合合并后的使用次数 |
| `data-r9-usage-badge` | 2 | `ClusterTreeCanvas.tsx:265` / `:340` | `×N` 徽标 |
| `data-cluster-scene` | 5 | `ClusterTreeIso.tsx:313/376/393/410/427` | `current` / `archive` |
| `data-cluster-replay` | 1 | `ClusterTreeIso.tsx:311` | 回放模式（**精确 token**；`data-cluster-replay-active`（`ClusterTreePanel.tsx:284`）是另一个 token，不计入本行） |
| `data-cluster-action-error` | 1 | `TerminationModal.tsx:195` | 终止动作错误面（错误边界代理） |
| `data-cluster-panel-root` | 1 | `ClusterTreePanel.tsx:281` | 面板根（存活代理） |
| `data-cluster-message-input` | 3（**全部注释**；JSX=0） | `ClusterTreeNode.tsx:21` / `NodeActionPanel.tsx:6` / `TerminationModal.tsx:14` | 已退役；DOM 必须为 0 |

### 1.2 未实现锚点（本批改写的根因）

| 锚点 | 生产命中 | 测试命中 | 判定 |
|---|---:|---:|---|
| `data-r9-node-kind` | **0** | 1（`intentGhosts.r9.test.ts:393` 的 `not.toContain` 负向断言） | 未实现；旧 11 样例中 9 个使用它（GN-004 记 8/11 为主判别式） |
| `data-r9-turn-visibility` | **0** | 0 | 未实现 |
| `data-r9-error-boundary` | **0** | 0 | 未实现（选择器永不匹配 = 恒真，D-B5-1 同类） |
| `REAL_FADE_IN` / `realFadeIn` / `fadeIn` | **0** | 0 | 未实现；真实节点插入用 `clusterGrowIn` 700ms（`ClusterTreeCanvas.tsx:1197-1202,1507-1509`，svg 0% opacity=0） |

> **结论**：现存锚点足以改写 11/11 样例；**不需要**新增 DOM 锚点，**未改产品代码**。

---

## 二、选择器改写表（old → new）

| # | 旧判别式依赖 | 新判别式 | 依据 |
|---|---|---|---|
| 1 | `[data-r9-node-kind="real"]` | `[data-cluster-node][data-r9-session-id]:not([data-cluster-solver="true"])` | 真实子节点 = 节点宿主 + session id，且非根 |
| 2 | `[data-r9-node-kind="root"]` | `[data-cluster-node][data-cluster-solver="true"]` | 根标记在 `ClusterTreeCanvas.tsx:228` |
| 3 | 节点上的 `data-r9-root-phase` | `[data-r9-entry-chip][data-r9-entry-phase]`（入口）/ `[data-cluster-panel-root][data-r9-root-phase]`（面板） | 相位实际落点在 TriggerShell / PanelRoot，不在节点 |
| 4 | `[data-r9-turn-visibility="history"]` | `[data-cluster-scene="archive"]` + `[data-cluster-replay="true"]` + `[data-cluster-node][data-r9-session-id]` | 历史/回放由 scene/replay 锚点表达；turn-visibility 作废 |
| 5 | `[data-r9-error-boundary]` | `[data-cluster-action-error]` count=0 **且** `[data-cluster-panel-root]` count=1 | 错误边界锚不存在；用现存错误动作锚 + 面板存活代理 |
| 6 | `[data-cluster-stat-preparing][data-r9-count="0"]`（假设恒在） | `[data-r9-pending-intents="0"]`（常驻） | stat-preparing 仅在 pending>0 时渲染；0 值用常驻 pending 判 |
| 7 | `REAL_FADE_IN` 常量 / `firstFrameMinOpacity` | `getComputedStyle(realCubeSvg).opacity` 逐帧采样（首 2 帧） | 无常量可读；CSS 计算值是浏览器可复算量，无需新锚点 |

---

## 三、11 样例逐条判别式改写

> 「可机判」= 判据本身有确定性锚点 / 结构 / 等值 / 帧序判据，**不依赖人看**。
> 「观测手段」：`DOM` = querySelector/getAttribute；`FRAME` = 页内 rAF/MutationObserver；`UNIT` = 纯函数/契约测试；`CSS` = getComputedStyle。

| 样例 | 旧判别式（依赖未实现项） | 新判别式（V2） | 可机判 | 观测手段 |
|---|---|---|---|---|
| **S1** fast-path | `node-kind="real/root"`；根相位挂在节点；`stat-preparing` 恒在 | 根=`[data-cluster-solver="true"]`；真实子节点=`REAL_CHILD`；相位=`[data-r9-entry-phase]`；pending=`[data-r9-pending-intents]`；`stat-preparing` 只在 pending>0 时断言存在 | **是** | DOM |
| **S2** slow-path | `node-kind="real"`；sameFrameSwap 靠外部 75ms 采样；`REAL_FADE_IN` 首帧 opacity；位置 | ghost=`[data-r9-ghost]`；real=`REAL_CHILD`/`[data-r9-session-id]`；同帧替换=页内 rAF 帧序（相邻帧、禁 overlap/hole、gapFrames=1）；位置=rect 中心 ≤2px；淡入=`getComputedStyle(svg).opacity` 首 2 帧 ≥0.6 | **是**（S2-C15 静态预期红） | DOM + FRAME + CSS |
| **S3** ghost-timeout | `node-kind="real"`；ghost 计数 | ghost/real 计数 + `[data-r9-ghost-removal="timeout"]`（MutationObserver 捕获 removing 期）+ UNIT 零副作用 | **是** | DOM + FRAME + UNIT |
| **S4** register-failure-cancel | `node-kind="real"`；`[data-r9-error-boundary]` | ghost/real 计数 + `[data-cluster-state="failed"]`=0 + `[data-cluster-action-error]`=0 且面板存活 + `removal="cancelled"` | **是** | DOM + FRAME + UNIT |
| **S5** restored-discard | `node-kind="real"`；`turn-visibility="history"` | ghost 立即归零 + 无 removing 帧（FRAME）+ 当前树无该 session + 归档/回放场景 `scene=archive`/`replay=true` 且该 session 节点可见 | **是** | DOM + FRAME |
| **S6** cross-turn-reuse | `node-kind="real"`；usage 锚点（本已存在） | `[data-r9-session-id]`/`[data-r9-instance-id]`/`[data-r9-usage-*]` + UNIT `planUsageInstances`/`buildTurnArchive` 交点 | **是** | DOM + UNIT |
| **S7** cancelled-terminal | `node-kind="real"`；`error-boundary`；`message-input` | `state=cancelled`/`bucket=terminated`/`terminated=true` + 统计桶 + `message-input`=0 + `action-error`=0 且面板存活 + UNIT 九态互逆 | **是** | DOM + UNIT |
| **S8** concurrent-intents | `node-kind="real"`；ghost 计数 | 双 ghost 的 `data-r9-intent-key` 身份 + real session id + 120ms 同 intent 共存窗口（FRAME）+ UNIT crossPairing | **是** | DOM + FRAME + UNIT |
| **S9** non-delegation | `node-kind="root/real"`；节点上的 root-phase | `[data-r9-entry-phase]` + `REAL_CHILD`=0 + `stat-total`=0 + 治理 session id 不在树中 | **是** | DOM |
| **S10** reload-no-preparing-flash | `node-kind="root"`；节点上的 root-phase | `[data-r9-entry-chip][data-r9-entry-phase]`（**主判断器**；S10-C6 已从裸 `[data-r9-root-phase]` 改来，避开 TriggerShell/PanelRoot 双宿主）+ FRAME 统计 preparing 帧数=0 + ghost=0 | **是** | DOM + FRAME |
| **S11** intent-contract-payload | DOM `[data-r9-ghost]`=0（单独无区分力，P2） | UNIT guard 合法 4 通过 / 非法 12 拒绝 / 消费侧丢弃；DOM ghost=0 仅副证 | **是** | UNIT（+DOM 副证） |

**计数**：判据**形态**可机判 **11/11**、当前不可判定 **0/11**（判据层面）。**注意**：这是「判据可执行」的判定，不是「产品已通过」；UNIT 类（S6/S11）本轮已离线实跑 3 个测试文件（28 tests 全过），DOM/FRAME 类仍未执行——11/11 的运行态三值仍为 **当前不可判定**（见 `MACHINE_JUDGEABLE.md` §二）。

---

## 四、三条必须写明的边界（防止假绿）

1. **`data-r9-ghost-removal` 的 replaced/restored 不可观测**：`ingestStart` 直接 `removeGhost`（`intentGhosts.ts:289-296`），不会进入 `removing`，因此 S2/S5 不能用 removal 原因判「同帧/立即删」，必须用**帧序**（相邻帧、无 removing 帧）。cancelled/timeout 才进入 `removing`（`:327-334` / `:361-369`），可用 removal 原因判。
2. **`stat-preparing` 不是常驻**：只在 `pendingIntents>0` 渲染（`ClusterTreeTrigger.tsx:424-428`）。旧样例在 pending=0 时断言其存在/值为 0，是**恒假/恒真混合**；V2 改用常驻 `data-r9-pending-intents`。
3. **错误边界锚不存在**：`[data-r9-error-boundary]` 生产 0，任何 `count=0` 断言都是恒真（D-B5-1 同类）。V2 改为「`[data-cluster-action-error]`=0 **且** 面板根存活」，并保留 UNIT 的 errorBoundaries/alerts 计数。
4. **观测前提：面板必须打开**：`data-r9-ghost` / `data-r9-pending-intents` / `data-cluster-node` / 统计条都在 `[data-cluster-panel-root]` 内；面板关闭时这些 DOM 不存在，**不得把「面板未打开」判成 ghost=0 / 节点=0 的产品绿**（D-B5-1 器械假红/假绿同类）。入口 chip（`data-r9-entry-chip` / `data-r9-entry-phase`）与 TriggerShell 的 `data-r9-root-phase` 不受此限。
5. **相位落点**：根相位不在节点上；`[data-cluster-panel-root][data-r9-root-phase]` 与 `[data-r9-entry-chip][data-r9-entry-phase]` 可能同时存在（面板开时两者都有），断言应选**单一宿主**（V2 统一用 entry chip 作主判，面板相位作副证），避免「count=2」误判。

---

## 五、复算方式

```powershell
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\build_v2.py"
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\run_probe.py"
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\verify_selfcheck.py"
```

- `build_v2.py`：只读母本 → 生成 `CP_V_SAMPLES_V2.json`（11 样例 / 126 条 criteria / 48 条 red）。
- `run_probe.py`：静态锚点扫描 + **40 条 red/green 判据（19 RED / 21 GREEN；RED 必须抛预期异常，GREEN 必须通过）** → `probe_output.json`。唯一权威值 = `total=40 red=19 green=21 failed=0`。
- `verify_selfcheck.py`：`SELFCHECK.md §二` 锚点表 ↔ `probe_output.json.anchors` 逐行对账（`MATCH 27/27`）。
- 母本 `CP_V_SAMPLES.json` 的 mtime/内容未被本批写入（见 `BEFORE_AFTER.md` §四）。
