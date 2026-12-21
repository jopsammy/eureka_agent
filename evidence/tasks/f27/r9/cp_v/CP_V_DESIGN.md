# R9 CP-V 设计闸样张：三呈现态 / 快速路径 / 原子替换 / 跨回合 usage

> **性质**：**设计样张（design-gate sample）**，不是实现、不是 live 证据、不是通道 A/B 通过记录。
> **状态**：**未闭合**。CP-V 仍为 checklist §四「未闭合」；本叶**不代签**，不宣称 R9-1/R9-2/R9-3 闭合。
> **修订**：`r2`（2026-10-27）——按 GN-004 CP-V 审查 `ses_e85bc837cffe1aEDq2iXapNiC3`（**CAUTION-PASS，无 P0**）的 P1-1~P1-4 与 O-1~O-5 逐条定稿；处置清单见 `CP_V_REVISION.md`。
> **闸门**：本样张须先经 **GN-004 设计审**，再由 **人类 [V] 裁决**（T0 末设计闸）；裁决记录落 T0 收口，不落本目录。
> **写面**：本叶只写 `test_reports/f27/r9/cp_v/**`。**未改** V10.3 冻结目录 / 产品代码 / `public/` / 锚点；**未启停** dev/核/桥；**未 build**。
> **依据**：`20261027_模块0_W1beta_R9拓扑与串并行规划.md` §2.1/§2.2/§4.1/§4.3 + `20261023_模块0_V10.3冻结与W1β波次重排.md` + V10.3 FROZEN/ERRATA + f27 spec §四（F1–F6）/ checklist §三/§五 + R9 只读调研（`survey_predelegation.md` / `survey_cross_turn.md`）。

---

## 一、定位、边界与闸门

### 1.1 本样张回答什么

R9-1（预委派事件与状态机）与 R9-2（预委派视觉/交互）在人类裁决里被描述为「两种语义对应两种立方体状态、过渡丝滑、不让人类觉得发呆」。本样张把这句话拆成**可实现的呈现语义**与**可机判的判据**：

1. **三呈现态**：根 preparing（真实相位）/ intent ghost（T2 出生，真实 task child）/ 真实节点（T3/start 帧后）。
2. **快速路径**：P95 < 300ms 时 ghost 不出现；主反馈 = 根相位 + 入口 chip；明确「不会有 per-delegation 立方体」。
3. **原子替换**：intentKey/childKernelSessionId 配对；ghost→real 同帧删除 + 建节点；失败/超时/restored 删除；不跳位。
4. **跨回合 usage**：origin 保留 + usage 实例/边；实例 id 与 node id 分离；archive 不 fail-loud。
5. **不变量**：九态 / 六桶不得扩张；`cancelled` 是既有终态；根 preparing 只是 VM 呈现字段。
6. **可测面**：DOM 锚点 + 计数 + 与 V10.3 视觉 token 的对应。

### 1.2 本样张不回答什么

- 不决定实现文件划分（归 P-1/P-2/P-3/P-4，见规划 §3.3）。
- 不决定 intent 帧的契约路径——**已定稿**：按规划 **HD4** 走 **§4.12 显式临时豁免 + 人类特批**（详见 §5.8）。不再有「待裁 / 走 s0601」的开放分支。
- 不提供 P95 实测值（归 V2a 标定）——本样张只定义**判据口径**与**降级开关**。
- 不提供 live 证据（归 V2b/V3，offset 14，G-T2 之后）。

### 1.3 诚实语义红线（贯穿全文）

| 红线 | 含义 |
|---|---|
| R-1 | 根 preparing 只描述「根会话真实在跑，核内准备上下文/工作区」，**不得**说「模型正在思考 / 正在委派」。依据：R9 调研 §三（snapshot / watcher / location services 段）。 |
| R-2 | ghost 的诚实语义 = **「task child 已出生（T2），cherry 尚未登记/投影完成」**，不是 T1、不是「父模型已决定委派」。 |
| R-3 | ghost 只由**真实 task child** 触发；治理 spawn / 普通文本回合 / 用户点击发送**一律不发**。 |
| R-4 | ghost 不写状态机 registry、不建 block、不落 Dexie、不写 terminalFacts；它是**overlay**，不是节点。 |
| R-5 | 快速路径下**不出现任何 per-delegation 立方体**（HD3 已接受）；不得为了「看起来有反馈」在 T0 画子立方体（§六 R3 方案被否决）。 |
| R-6 | 跨回合 usage 是**投影**：创建 origin 不变；不迁移节点、不允许同 id 两处。 |

### 1.4 本轮修订（r2）对照 GN-004 意见

| 意见 | 原问题 | r2 处置 | 落点 |
|---|---|---|---|
| **P1-1** | 样例帧名/字段与已落地生产者不一致（`subagent.intent` / `kernel-session-created` / `register_failed`） | 帧名与字段全量对齐 P-3 落地类型；样例即 guard 合法载荷 | §5.1 / §5.8，`CP_V_SAMPLES.json` 全部 intent/cancel 帧 |
| **P1-2** | 「无 (ghost=1, real=1)」写成**全局**不变量 → 会误杀不同 intentKey 并发 | 局部化为**按 intentKey**；S8 510ms 标注合法；补 120ms 窗口化断言 | §5.4 / §5.7，S8 |
| **P1-3** | S6 把 `instanceId` 当 `nodeId`；archive 交集论证恒真 | nodeId 恒 = `childSessionId`；instanceId 只作分组键；补反例 | §6.1~§6.4，S6 |
| **P1-4** | intent 帧契约路径仍写「待裁」 | 写明 HD4 已获人类批准 + 契约测试清单 | §5.8，`CP_V_ERRATA.md` §三-1 |
| **O-1** | `RootPhase` 第 4 值 `delegating` | **删除**，只有 `idle / preparing / working` | §3.2 |
| **O-2** | crossfade 与同帧删除冲突 | 保留「ghost 同帧删除 + real 淡入 120ms」+ 补无空洞判据 | §5.4 |
| **O-3** | `stats.preparing` 破 VM 形状 | **拒绝**；`pendingIntents` 只作 overlay | §7.2 / §7.3 |
| **O-4** | ghost opacity 0.35 vs 0.2 | **固定 0.35**（SUP-R9-03） | §9，`CP_V_ERRATA.md` SUP-R9-03 |
| **O-5** | 根 preparing 变体 A / B | **固定 A**：仅呼吸 +30% + 文案 + elapsed，**无外环弧** | §3.1 / §9，`CP_V_ERRATA.md` A1/SUP-R9-02 |

---

## 二、冻结基线引用

### 2.1 冻结事实（复算口径）

| 项 | 值 | 复算方式 |
|---|---|---|
| 冻结目录 | `test_reports/f27/redesign/v10.3-frozen/` | 只读；不写入 |
| 入口 | `index.html` | `FROZEN.md` |
| 清单 | `MANIFEST.sha256.json` | `files` 数组长度 = **32** |
| 清单 SHA256 | `0165f4139d874aaf6593638ccddc9fa94b9342690214cd85842521654a43565c` | 对 `MANIFEST.sha256.json` 原始字节求 sha256（本叶已复算一致） |
| 唯一设计口径 | `design/v10.3-addendum.md`（旧 `baseline.md` / `geometry.md` 已剔除） | `v10.3-frozen-ERRATA.md` §3 |
| 冻结纪律 | 冻结目录不再修改；正式工程另开工作区；跳转必须是真实 eureka 子会话 `session_id`，禁止映射 | `FROZEN.md` §纪律 1–3 |

### 2.2 本样张与冻结目录的关系

- 本样张**不修改**冻结目录任何文件，也不复制其代码；只引用**视觉 token 与语义口径**。
- 冻结包已有的可读性缺陷（`design/v10.3-addendum.md` §10 乱码、`index.html:1980` 筛选按钮 title 乱码）由 `test_reports/f27/redesign/v10.3-frozen-ERRATA.md` 处置；**本目录 `CP_V_ERRATA.md` 不是该文件的替代或续篇**，只登记 R9 新增瞬态呈现。
- 冻结包内 `dataset.sample='v10-converged'` 是内部来源标记，实现不依赖。

### 2.3 V10.3 中被本样张视为「不可动」的视觉语法

以下为冻结语法，R9 新增不得改写（详见 §九与 `CP_V_ERRATA.md`）：

1. **无图例 / 无托盘 / 无状态镜 / 无 glyph**；状态只由立方体本体（材质 / 几何 / 光照 / 动效）表达。
2. **`betaFor()=1`**：体高不随缩放 / LOD / 状态变化。
3. **立方体无棱边装饰**；`requested/unknown` 的虚线是**状态几何**，不是装饰。
4. **外环只有一段外侧弧**（90°、`pathLength=360`、6.2s 闭合）；无静态轨道/底环。
5. **光照**：`right #F7F0E4 / top #EADDC8 / left #CDBB9F`；running 高光与呼吸在右侧面。
6. **终态材质**：blocked 半透明琥珀磨砂；failed 去饱和石质 + 真实缺角；cancelled 褪色旧纸 + 真实剪切缺角 + 一次性沉降。
7. **底栏 40px 单行 + 唯一可见总数**（`data-cluster-footer-total` / 总计 N）+ 6 桶筛选。

---

## 三、三呈现态语义

> 三者互斥、按时序推进：**根 preparing（T0→T2/首个进度证据）→ intent ghost（T2 出生，慢路径）→ 真实节点（start 帧 / 登记完成）**。快速路径下 ghost 段长度为 0（见 §四）。

### 3.1 逐态定义

| 维度 | **根 preparing** | **intent ghost** | **真实节点** |
|---|---|---|---|
| 诚实语义 | 根会话真实在跑；核内准备上下文 / 工作区（非思考、非委派） | task child **已出生**（T2），cherry 未登记/未投影 | 已登记 child（`subagent-start` 到达） |
| 立方体有无 | **有**（根立方体本身，不新增） | **有，但只是 overlay 立方体**（不在 VM `nodes`/`order` 内） | **有**（VM 真实节点） |
| 位置 | `vm.rootId` 原槽位（不动） | 父节点锚点 + `pendingSlotIndex` 槽位（**同一 slot 计算函数**，见 §五-3） | 由 `layoutClusterTree` 正常布局；替换时沿用 ghost 的 slot index |
| 相位文案 | 根标签 / 入口 chip：「准备中」；详情副文案「准备上下文 / 建立工作区」 | 无节点标签（不占 label budget）；hover（不可点击）轮播 5 条：「等待子会话接入 / 子会话已出生 / 正在登记会话 / 准备挂入集群 / 稍候，即将显示」 | 沿用现有：`displayName` + 状态桶文案（requested→「请求」） |
| 视觉 | 呼吸振幅 **+30%** + 文案 + 真实 `mm:ss`；**无外环弧**（不新增几何装置；O-5 定稿 = 变体 A，见 §9 与 `CP_V_ERRATA` A1） | 半透明 **0.35**（固定值，SUP-R9-03）、虚线棱边流动 1.2s、噪声 ≤2px、`scale 0.98`、无高光/无呼吸 | 沿用冻结语法：requested 虚线低透明 → running 原地转实 |
| 可点击性 | **可点击**（聚焦 + 开卡；不新增「跳转自身」） | **不可点击**：可 hover 轮播；click 不产生 selection、不开卡、不导航 | **可点击**：聚焦 + 开卡；跳转只走卡内按钮 → 真实 `session_id` |
| HUD / 统计 | 根**不入** cluster stats（既有口径：`stats.total = order.length - 1`）；入口 chip 相位文字变化 | **不入 6 桶、不入 total**；overlay `pendingIntents` = **已过 reveal delay 的 ghost 数**（= DOM `[data-r9-ghost]` 数；hidden 未揭示不计），HUD 可显示「接入中 N」但**不是第 7 桶** | 计入其状态对应桶：requested / running / … |
| 触发 | `generating=true` 且当前 origin 无任何进度证据 | `subagent-intent`（payload `type:'subagent-intent'`；仅 `subagent.kind==='task'`） | `subagent-start`（含 kernel id + cherry id） |
| 退出 | 任一进度证据：真实节点 / pending intent / 首个 assistant 块 / `generating=false` | 真实节点同帧替换；start 帧 `restored=true` 立即删；`subagent-intent-cancelled`；3s 超时 | 按真实状态机推进至终态 |

### 3.2 根相位取值与转移（VM 呈现字段）

```ts
// module12 view 内部类型（C1，非 public）
// 定稿 = 3 值；O-1 已裁：删除 `delegating`
export type RootPhase = 'preparing' | 'working' | 'idle'
```

| 相位 | 进入条件（事件驱动，**禁计时器**） | 退出条件 |
|---|---|---|
| `preparing` | `generating===true` **且** `turnStartAtMs != null` **且** 当前 origin 无进度证据（无 assistant 块内容、无真实节点、无 pending intent） | 任一进度证据 → `working`；`generating===false` → `idle` |
| `working` | 出现任一进度证据（assistant 块 / 真实节点 / pending intent）且 `generating===true`；或 reload 后 `generating===true`（**回退态，不得闪 preparing**） | `generating===false` → `idle` |
| `idle` | `generating===false` | 新回合 `generating=true` → `preparing`（仅当新 origin 有 `turnStartAtMs`） |

**关键裁定**：

- `rootPhase` **不是** `SubagentState`，**不得**写进 `node.state`、不得序列化进 `public/`、不得参与 `stateFromBlockStatus` 往返。
- **O-1 已定稿（删除第 4 值）**：根相位只有 `idle | preparing | working`。委派证据由**子节点 / ghost** 承载，根语义只有「准备 / 执行 / 空闲」；保留空值会让「委派」在根上再次变成可伪造的装饰。
- **规划待同步**：规划 §2.1 当前仍写 4 值（`'preparing' | 'delegating' | 'working' | 'idle'`）——**规划待同步，以本设计为准**（本叶不改规划文件，仅在此登记偏差）。
- reload 后 `turnStartAtMs` 不可恢复 → 相位只能落在 `working`；断言「reload 后 200ms 内 `data-r9-root-phase` 不得为 `preparing`」（样例 S10）。

### 3.3 入口 chip

| 项 | 设计 |
|---|---|
| 归属 | `ClusterTreeTrigger`（P-4 单写；P-1 不写 cherry） |
| 载体 | 既有 `data-cluster-tree-trigger="active|idle"` + 新增 `data-r9-entry-chip="1"` + `data-r9-entry-phase="preparing|working|idle"` |
| 文案 | `preparing` →「集群树（准备中）」；`working` →「集群树（运行中）」；`idle` →「集群树」 |
| 呼吸 | **沿用 F5 唯一源 `clusterActivity`，本样张不改阈值、不改呼吸规则**；根 preparing 不计入 running，因此 chip 可能「有文案变化但不呼吸」——这是允许的（F5 语义未被改写） |
| 反例 | 不得用 chip 呼吸冒充「委派已发生」；不得新增第二个活动指示器 |

---

## 四、快速路径定义（P95 < 300ms）

### 4.1 参数与语义

| 常量 | 值 | 语义 |
|---|---|---|
| `GHOST_REVEAL_DELAY_MS` | **150** | 从**渲染层收到 intent** 起算；150ms 内收到 `subagent-start` ⇒ ghost **从不挂载**（不是「挂了又删」） |
| `GHOST_MIN_DWELL_MS` | **220** | 仅约束**无后继的消失**（cancel / timeout）；有后继（替换）不等 dwell |
| `GHOST_TIMEOUT_MS` | **3000** | 从**收到 intent** 起算（含 150ms 隐藏期）；超时 → 删除，不无限悬挂 |
| `GHOST_FADE_OUT_MS` | **120** | 无后继消失的淡出；**替换**不走淡出（见 §5.4） |
| `REAL_FADE_IN_MS` | **120** | 替换后真实节点淡入（`prefers-reduced-motion` 下为 0）；**首帧 opacity ≥ 0.6**（防 120ms 视觉空洞） |
| `GHOST_OPACITY` | **0.35** | ghost 半透明度（固定值，SUP-R9-03；不得回 0.2） |
| `SAME_INTENT_COEXIST_WINDOW_MS` | **120** | 同 intentKey 的 ghost/real 同现观测窗口（见 §5.7） |
| 降级开关 | `clusterTree.ghost.enabled`（view 级，默认 true） | 一键关闭 ghost：关闭后**只保留根相位 + chip**，不得退化为「无反馈」 |

### 4.2 逐样本保证（不是 P95 保证）

**快速路径的硬保证是逐样本的**：`start.atMs - intent.atMs < 150` ⇒ `ghostMounts === 0`。
P95 < 300ms 只说明「大多数人不会看到 ghost」，**不保证** 150–300ms 这一段不出现短暂 ghost。因此：

- `P95 < 300ms` → 允许人类按数据把 `GHOST_REVEAL_DELAY_MS` 调到 0（常显）或关闭 ghost；**同一份代码覆盖两条分支**。
- 150–300ms 的少量样本：ghost 可能显形 0–150ms 后同帧替换；由真实节点淡入保证不闪断。
- **禁止**用 P95 单值替代逐样本判据（否则 150–300ms 的闪烁永远测不到）。

### 4.3 主反馈不是 ghost

| 时段 | 主反馈 | 依据 |
|---|---|---|
| T0 → T2（当前 6–12s） | **根 preparing 相位**（立方体呼吸 + 文案 + 真实 `mm:ss`）+ 入口 chip「准备中」 | 调研 §三 / §六 |
| T2 → start（40–150ms 常见，慢路径更久） | ghost（**仅慢路径**）+ 根相位已切 `working` | 规划 §2.1 |
| start → running | 真实节点 requested → running | 既有状态机 |

### 4.4 「不会有 per-delegation 立方体」

HD3 已明示接受：**快速路径（P95<300ms）下不会出现 per-delegation 立方体**；反馈由根相位 + 入口 chip 承担。
本样张把它写成**可机判断言**：

- 在 `[intent.atMs, start.atMs)` 内（gap < 150）：
  - `[data-r9-ghost]` 计数 = **0**
  - `[data-r9-node-kind="real"]` 计数 = **0**
  - `[data-r9-root-phase]` ∈ {preparing, working}
  - `[data-r9-entry-chip]` 存在且 phase 非空
- 反例（红）：上述任一时段出现 ghost 或真实子节点 ⇒ 判「快速路径退化为伪造反馈」。

---

## 五、原子替换（ghost → real）

### 5.1 身份与配对

```ts
// 唯一配对键（跨 main↔renderer 稳定）
intentKey = `${parentKernelSessionId}:${childKernelSessionId}`

// 一次 intent 帧（payload 原文；投递载体 = chunk{type:'raw', rawValue}）
// 与 P-3 已落地单一类型源逐字段一致：
// cherry-studio-v1.9/src/renderer/src/types/subagentIntent.ts
interface SubagentIntentRawValue {
  type: 'subagent-intent'                  // 不是 'subagent.intent'
  childKernelSessionId: string             // 与 start 帧配对的唯一键
  parentKernelSessionId: string            // 事件 owner
  parentSessionId: string                  // 父会话 cherry id（渲染层寻址空间）
  ref: string                              // 审计字段，**允许空串但键必须在**
  intentKey: string                        // `${parentKernelSessionId}:${childKernelSessionId}`
  task: string                             // 核 title（展示前去 ` (@xxx subagent)`）
  subagent: { name: string; kind: string } // kind==='task' 才发
  atMs: number                             // 主进程 Date.now()；仅排序/去重辅助
  source: 'main-subagent-start'            // 唯一合法值（不是 'kernel-session-created'）
  restored: 'unknown'                      // 发点不可知；start 帧才可判
}

// 撤消帧（登记失败显式撤消）
interface SubagentIntentCancelledRawValue {
  type: 'subagent-intent-cancelled'        // 不是 'subagent.intent.cancelled'
  childKernelSessionId: string
  intentKey: string
  atMs: number
  reason: 'register-failed' | 'register-null'  // 连字符形；不是 'register_failed'
}
```

- **样例帧即 P-3 guard 的合法载荷；非法载荷必须双拒绝**：① `isSubagentIntentRawValue` / `isSubagentIntentCancelledRawValue` 返回 `false`；② 消费侧丢弃且不抛、不建 ghost、不改 VM（清单见 §5.8，样例 S11）。
- **配对只看 `childKernelSessionId`**（冗余在 `intentKey` 内）；`childSessionId`（cherry）只用于**建真实节点 / 导航 / 详情 / 状态**——intent 帧**不携带** cherry id。
- `restored` 在 intent 发点**不可知**（`isRestoredSubagentStart` 在 `registerChildSession` 之后才反查）——因此 intent 一律 `'unknown'`，由 start 帧纠正。
- **反例（红）**：任何 `type:'subagent.intent'` / `source:'kernel-session-created'` / `reason:'register_failed'` / 缺 `parentSessionId` 或 `ref` 键的载荷，都不得被当作合法帧消费（样例 S11 R1~R4）。

### 5.2 ghost 数据模型（overlay，不是 VM 节点）

```ts
interface IntentGhostVM {
  intentKey: string
  parentNodeId: string | null         // 解析不到的父节点 ⇒ 不挂载（只计数）
  label: string
  visibility: 'hidden' | 'visible' | 'removing'   // 呈现生命周期，禁止命名 state
  receivedAtMs: number
  revealAtMs: number | null
  removeAtMs: number | null
  removal: 'replaced' | 'restored' | 'cancelled' | 'timeout' | null
}
```

- **不进** `ClusterTreeVM.nodes` / `order` / `stats`；只进 `overlay.intentGhosts`。
- **`pendingIntents` 定义（定稿）**：**只含已通过 `GHOST_REVEAL_DELAY_MS` 的 ghost**（即已显形 / 正在消失者）；`count` 必须与 DOM `[data-r9-ghost]` 数**逐一相等**；`hidden` 未揭示期**不计**（此时 DOM=0 且 count=0）。它不进 6 桶、不进 `total`、不进 `vm.stats`。
- 归档场景（`scene='archive'`）**不得渲染 ghost**（ghost 只属于当前回合）。
- **history 视图纪律**：`data-r9-turn-visibility="history"` 的历史节点**不建 ghost**；若该历史节点真实存在，它在 history 视图下**必须 DOM 可见**（`[data-r9-node-kind="real"][data-r9-turn-visibility="history"]`），**不得以 ghost 冒充**历史节点（样例 S5 `historyScene`）。

### 5.3 父锚点解析（`anchorOf`）

1. `parentKernelSessionId === rootKernelSessionId` ⇒ `parentNodeId = vm.rootId`。
2. 否则查 `kernelSessionId → cherrySessionId` 映射（已登记子会话）；命中且节点在树 ⇒ 用该节点。
3. 父本身也 pending（孙辈先到）⇒ 沿 intent 链上溯到最近已登记祖先；**仍无** ⇒ `parentNodeId=null`，**不挂载 ghost**（不占 DOM、不进 `pendingIntents` 计数，只保留内部条目等超时清理，不得猜位置）。

### 5.4 替换事务（同帧）

`subagent-start` 到达时，一次状态更新内完成：

1. 按 `childKernelSessionId` 找 ghost；
2. **删除 ghost DOM**；
3. 用 `childSessionId` 建/合并真实节点（若该 id 已存在 → 只做标记翻转，不新增）；
4. 继承 ghost 的 `slotIndex` 与 `originInputId`；相机 / 焦点 / 选中态不变；
5. 真实节点以 `opacity 0→1` 淡入 120ms（`prefers-reduced-motion` ⇒ 0ms）。

**「同帧」的机器定义**（写进样例）：

- 相邻两次 rAF 采样：`(ghost=1, real=0)` → `(ghost=0, real=1)`，间隔 ≤ 16.7ms；
- **不存在同一 `intentKey` 的 `(ghost=1, real=1)` 采样**（无重叠）——判据**按 intentKey 局部**，不同 intentKey 并发同现**合法**（见 §5.7 与样例 S8）；
- 不存在 `(ghost=0, real=0)` 的采样（无空洞）。

**淡入不得造成视觉空洞（O-2 定稿判据）**：从 0 起淡入不得让 120ms 内出现「看不见」的空档——判据为**首帧即 ≥0.6**，或**0ms 起即可见**（`opacity ≥ 0.6` 在替换后第一个采样帧成立）；`prefers-reduced-motion` ⇒ 0ms、首帧即 1.0。反例（红）：替换后首帧 `opacity < 0.6` 且持续时间 > 1 帧 ⇒ 判「120ms 视觉空洞」。

> **设计裁定（O-2 定稿）**：规划写「crossfade 120ms」，但真正的交叉淡出会让 ghost 在 120ms 内仍在 DOM，与「同帧删除」判据冲突。定稿采用 **ghost 立即移除 + 真实节点淡入 120ms**（视觉连续性由淡入承担，且首帧 ≥0.6 防空洞），使「同帧」可机判。

### 5.5 消失路径（无后继）

| 路径 | 时机 | 行为 | 判据 |
|---|---|---|---|
| start 帧 `restored=true` | start 到达瞬间 | **立即删除，不淡出**（历史重放不是「正在发出」） | 下一帧 ghost=0；真实节点若建则 `data-r9-turn-visibility="history"`，不入当前树/统计；**history 视图下该节点真实可见，ghost 不得冒充** |
| `subagent-intent-cancelled`（`reason='register-failed' \| 'register-null'`） | cancel 帧到达 | 删除；若已显形，驻留到 `max(now, revealAt+220)` 后再淡出 120ms | 最终 ghost=0；**无失败立方体**、无 ErrorBoundary、无 alert；非法 `reason` 的帧**不生效**（不得误删既有 ghost） |
| 超时 | `receivedAt + 3000` | 删除（同上驻留规则；超时点已 > dwell） | 3330ms 内 ghost=0；无节点、无 block、无 registry 写 |
| `ghost.enabled=false` | 配置 | 永不挂载 | ghost=0；根相位/chip 仍工作 |

### 5.6 「不跳位」

- ghost 与真实节点使用**同一个 slot 函数**：`pendingSlotIndex` = 该父节点下 pending intent 的到达序号（0-based）；真实节点入树时继承该序号。
- 判据分两级：
  - **强（恒真）**：`real.slotIndex === ghost.slotIndex`（同一 child 不得二次占位）。
  - **弱（单委派样例）**：替换前后该 child 的屏幕中心位移 ≤ **2px**（`POSITION_DELTA_MAX_PX`）。
- 允许多子并发时既有节点因布局整体重排（既有行为），但**该 child 自身不得在替换后 120ms 内再发生第二次位移**。

### 5.7 去重与并发

- 桥 / 主进程单例幂等 + renderer 按 `intentKey` 二次去重（多 SSE 客户端 / 多路径）。
- 同一 child 重复 start：ghost 已删除则 no-op；真实节点计数恒为 1。
- N 个并发 task ⇒ N 个 ghost，各自独立替换；**不得合并**、不得交叉配对（样例 S8）。
- **ghost/real 同现判据 = 按 intentKey 局部**（P1-2 定稿）：
  - **同一 `intentKey`**：任何 **≤120ms 窗口**内不得同时 `ghost=1` 且 `real=1`；
  - **不同 `intentKey`**：并发同现**合法**（S8 `t=510ms`：A 已替换为真实节点，B 仍是 ghost —— 这是正确形态，不是重叠缺陷）；
  - 禁止把该判据写回**全局**「无 (ghost=1, real=1)」——那会把任意并发回合误判成红（GN-004 P1-2 指出）。

### 5.8 契约路径与契约测试清单（HD4 已获人类批准）

**契约路径（定稿，不再写「待裁 / 走 s0601」）**：intent / cancel 帧按规划 **HD4** 走 **§4.12 显式临时豁免 + 人类特批**，**只限于 main↔renderer 的 raw chunk**。豁免的四项对价（缺一即不成立）：

| # | 对价 | 落点 |
|---|---|---|
| 1 | **单一 TS 类型源** | `cherry-studio-v1.9/src/renderer/src/types/subagentIntent.ts`（主进程 type-only import，不在 `packages/shared` 建副本） |
| 2 | **双向契约测试** | 生产侧（P-3，11 例）+ 消费侧（P-1，样例 S11 双通过/双拒绝） |
| 3 | **非法载荷双拒绝** | guard `false` **且** 消费侧丢弃（不建 ghost、不删既有 ghost、不抛） |
| 4 | **`R0_CONTRACT` / frame 类型登记 + 追补 `subagent-start` 偏差** | 契约登记簿 + 本档 §5.1；`subagent-start` 既有形状未随之统一，登记为已知偏差 |

**契约测试清单（必须全绿）**：

| # | 用例 | 期望 |
|---|---|---|
| CT-1 | 合法 intent（含 `ref:''`） | `isSubagentIntentRawValue === true`；renderer 建 ghost（guard 通过） |
| CT-2 | 合法 cancel `register-failed` | `isSubagentIntentCancelledRawValue === true` |
| CT-3 | 合法 cancel `register-null` | 同上 true |
| CT-4 | 非法 `type`（`'subagent.intent'` / `'subagent.intent.cancelled'`） | 双拒绝 |
| CT-5 | 非法 `childKernelSessionId`（空串）/ `parentKernelSessionId`（空串）/ 缺 `parentSessionId` 键 | 双拒绝 |
| CT-6 | 非法 `intentKey`（空白串）/ `atMs`（`NaN` / 非有限数） | 双拒绝 |
| CT-7 | 非法 `source`（任何非 `'main-subagent-start'`） | 双拒绝 |
| CT-8 | 非法 `restored`（非 `'unknown'`） | 双拒绝 |
| CT-9 | 非法 `reason`（`'register_failed'` / `'timeout'` / 其他） | 双拒绝；**不得删除既有 ghost** |
| CT-10 | `subagent: null` / `task` 非 string | 双拒绝 |

> 样例 `CPV-S11` 即 CT-1~CT-10 的可执行投影；每条 `illegal[]` 条目的 `expected=false` 为 GREEN 侧，对应 `red[]` 为 RED 侧（两跑制）。

---

## 六、跨回合 usage（R9-3 第一版）

### 6.1 语义

| 概念 | 规则 |
|---|---|
| 创建 origin | `originInputId` = 首次 spawn 的根用户输入（H3=D）；**永不因复用而改变** |
| **节点 id（nodeId）** | **`nodeId === childSessionId`**（origin 节点身份）；状态 / 详情 / 导航 / 终止 / 身份解析一律按它 |
| 复用实例 | `instanceId = 'reuse:' + usageOriginInputId + ':' + childSessionId`；**只作归档分组键与展现角标，不得当 nodeId** |
| 使用 origin | `usageOriginInputId` = 本次使用所在回合（H3=D 的 groups 仍按 origin） |
| 节点 id vs 实例 id | `childSessionId` 是唯一身份；`instanceId` 只活在 renderer C1 视图；**不得互换**（P1-3） |
| 解析 | 单一解析器 `sessionIdOf(nodeId)`；禁止把 instanceId 当 key |
| 产出方 | `usageCount` / `visibleInTurns` / `instanceId` 由 **`planUsageInstances`（P-2 输出）** 给出；P-1 只消费，不自行推导 |
| 归档 | **按 `instanceId` 分组**；**交集判据按 `childSessionId`（node id）集合比较**（见 U2）；`buildTurnArchive` **不得**因同 child 复用而抛错 |
| HUD 工时 | 复用实例 = 本次使用区间（有终点才有值），**否则 null**；不得用旧 `created_at` 硬算 |
| 未观测祖先 | 孙辈复用但父链未观测 ⇒ 显式 `unassigned` / 不显示；不得伪造层级 |

### 6.2 第一版 usage 来源（renderer 派生，零主进程改动）

- 扫描当前 topic 的 `task` 工具 block，读 `arguments.task_id`；
- **同时接受两种历史形态**：对象 `{task_id}` 与 JSON 字符串 `'{"task_id":"..."}'`；
- 同一回合多次使用同一 child → **合并为 1 个实例**（`usageCount` 记次数）；
- 只覆盖**直接子**；孙辈后续用 U0 事件或 child user message 补（未观测 = 不显示）。
- **钉死函数名 `planUsageInstances`（P-2 输出契约）**：纯函数，输入 = 当前 topic 的 task block 集合 + 回合 origin 表，输出 = `{ instanceId, sessionId, originInputId, usageOriginInputId, usageCount, visibleInTurns, workTimeMs }[]`；落 `src/view/usageInstances.ts`（P-2 新建），**不写 `src/domain/**`**；由 P-4 以参数注入 host，domain 不 import view。（**落地核验**：P-1 首次消费前须确认该函数与上述字段；本叶未在快照中独立核到实现，见 `CP_V_REVISION.md` §三-1。）
- **禁止**：消费侧另写一套实例推导（双源漂移）；把 `instanceId` 写回 node id 或 `subagentTree`。

### 6.3 不变量

| # | 不变量 | 机判 |
|---|---|---|
| U1 | 旧回合保留原节点；新回合出现实例；`instanceId !== sessionId` | 两回合快照同时存在 |
| U2 | `buildTurnArchive` 跨回合不抛；**归档交集按 `childSessionId`（node id）集合比较** | 见下 §6.4 |
| U3 | 跳转实例 → 打开**同一真实** `ses_*` | 导航目标 id = `sessionId` |
| U4 | 工时 = usage 区间或 null | 反例「= now − created_at」必须失败 |
| U5 | 实例 id 不进 public forest / `subagentTree`；`instanceId` 不得充当 `nodeId` | 契约断言 |
| U6 | 同回合重复使用合并为 1 实例（`usageCount` 累加） | `usageInstances === 1` |

### 6.4 archive 交集判据（P1-3 定稿，替换恒真论证）

**旧论证作废**：「跨 origin 的真实 id 交集仍为 0」是恒真论证——两回合 id 空间天然不同（`session_child_1` vs `reuse:…`），任何实现都「通过」，无区分力。

**新判据**（S6 实测口径）：

| 集合 | turn1 | turn2 | 期望 |
|---|---|---|---|
| `nodeIdSet`（= `childSessionId`） | `{session_child_1}` | `{session_child_1}` | **交集 = 1** —— 这是**同一 child 的合法复用**，必须被识别，**不是冲突**、不得 fail-loud |
| `groupKeySet`（= `instanceId`） | `{session_child_1}` | `{reuse:msg_root_t2:session_child_1}` | **交集 = 0** —— 不撞组，`buildTurnArchive` 不抛 |
| `nodeIdSet(turn2) ∩ instanceIdSet(turn2)` | — | — | **必须 = 0**（不得把 instanceId 当 nodeId） |

**反例（红）**：若把 `instanceId` 当 `nodeId`，则 `nodeIdSet(turn2) ∩ instanceIdSet(turn2) ≠ ∅`（交集非 0）⇒ node id 语义被 instanceId 污染，身份解析与归档分组混用 ⇒ **判红**。同时按 `childSessionId` 比较的交集会算成 0（而非 1），把「同一 child 的合法复用」误判为「无复用」——即旧的「交集 = 0」恰好是**假绿**。

> 注：本判据要求 P-2 `planUsageInstances` 输出 `sessionId`（node id）与 `instanceId` 两个字段且不互换；S6 `expected.archive` / `archiveCounterexample` 即其可执行投影。

---

## 七、九态 / 六桶不变量

### 7.1 九态（`public/schema/subagent/subagent_state.schema.json` v1.1.0，冻结 9 值）

`requested / spawning / running / blocked / settling / succeeded / failed / cancelled / unknown`

- **不得新增第十态**；`preparing` **不是**状态。
- **`cancelled` 是既有终态**（终态集 4 值之一），不是 R9 新造；R9-4 只修「投影把它写成 failed」的缺陷。
- `node.state` 恒 ∈ 九态；根相位是**VM 呈现字段**，与状态机无交集。

### 7.2 六桶（`BUCKET_ORDER` 冻结 6 值）

| 桶 | 状态 |
|---|---|
| `running` | spawning / running / settling |
| `blocked` | blocked |
| `requested` | requested |
| `completed` | succeeded |
| `terminated` | **failed / cancelled** |
| `unknown` | unknown |

**守恒式**：
`running + blocked + requested + completed + terminated + unknown === stats.total === vm.order.length - 1`

- 根**入树入节点但不入 stats**（既有口径，样例全程依赖）。
- ghost / pendingIntents **不得**进入任何桶，也不得进入 `total`。
- `preparing` 不得成为第 7 桶：HUD 如需展示，只允许 `data-cluster-stat-preparing` / `data-r9-pending-intents`（**add-only DOM 字段，非桶、非 VM 字段**），值 = overlay `pendingIntents`，标题显式「已出生、待登记（不计入统计）」。

### 7.3 与既有测试形状的冲突（O-3 定稿：拒绝 `stats.preparing`）

规划 §2.1 拟写 `stats.preparing`。但 `clusterTree.test.ts` 对 `vm.stats` 做**精确对象相等**断言（`expect(vm.stats).toEqual({total,…})`），且对 `Object.keys(vm).sort()` 断言为 `['nodes','order','rootId','stats']`。**任何新增 VM 字段都会打破既有行为中性契约**。

⇒ **定稿（O-3）**：**拒绝 `stats.preparing`**；`pendingIntents` **只作 overlay**（`overlay.pendingIntents` / `overlay.ghostsMounted`），由 P-4 单独传给 HUD；**不新增 VM 顶层字段、不改既有断言**。若后续确需进 VM，必须同批更新上述断言并登记为「VM 形状变更」（新提案，不在本轮）。

### 7.4 禁项一览

| 禁项 | 原因 |
|---|---|
| 把 `preparing` 放进 `SubagentState` / `node.state` | 破九态契约 |
| 新增第 7 桶 / 把 ghost 计入 total | 破六桶守恒 |
| 把 ghost 写成 registry 条目 / SUBAGENT block | 假 id 污染状态机 |
| 用 `ghost` 代替真实节点参与终止 / 跳转 | 无真实 `session_id` |
| 复用实例改写 `originInputId` | 破 H3=D |
| **同一 `instanceId`（分组键）**出现在两个回合的因果组 | `buildTurnArchive` fail-loud |
| 把同一 `childSessionId` 跨回合复用**误判为冲突** | 合法复用；分组键是 `instanceId`，node id 交集 = 1 属预期（§6.4） |
| 以「两回合 id 空间不同」充当 archive 交集恒真论证 | 无区分力（§6.4 已作废） |

---

## 八、DOM 锚点与可测面

### 8.1 新增锚点（add-only；不删改既有锚点）

| 锚点 | 落点 | 取值 | 用途 |
|---|---|---|---|
| `data-r9-root-phase` | 根节点包裹层（`data-cluster-node=rootId`）**与**入口 chip 容器 | `preparing｜working｜idle` | 根相位机判；两处值必须相等 |
| `data-r9-entry-chip` | `ClusterTreeTrigger` | `"1"` | 入口 chip 存在性 |
| `data-r9-entry-phase` | 同上 | 同 `rootPhase` | chip 文案相位 |
| `data-r9-ghost` | ghost overlay 立方体包裹层 | `"1"` | ghost 存在性 / 计数（**hidden 期不渲染 DOM**，故其数 = `pendingIntents`） |
| `data-r9-ghost-visibility` | 同上 | `visible｜removing` | 生命周期；**`hidden` 不渲染 DOM**，故此属性只取 `visible` / `removing`（若出现 `hidden` 值即实现违约） |
| `data-r9-pending-intents` | ghost overlay 容器（**非桶**） | 整数文本 + 机器属性同名 | `pendingIntents` 计数（= 已揭示 ghost 数，必须与 `[data-r9-ghost]` 逐一相等） |
| `data-r9-intent-key` | ghost 包裹层 | `${parent}:${child}` | 配对 / 去重 / 交叉污染检测 |
| `data-r9-intent-child-kernel` | ghost 包裹层 | `ses_*` | 与 start 帧配对 |
| `data-r9-node-kind` | 节点包裹层（根 + 子） | `root｜real` | 区分根与真实子节点 |
| `data-r9-session-id` | 真实节点 | 真实 cherry `session_*`（= node id） | 导航 / 状态解析（**唯一 id 语义**） |
| `data-r9-instance-id` | 复用实例节点 | `reuse:<usageOriginInputId>:<childSessionId>` | 归档分组 / 去重计数（**不得与 `data-r9-session-id` 混用**） |
| `data-r9-turn-visibility` | 真实节点 | `current｜history` | restored / 旧回合节点不得计入当前树；history 视图下真实历史节点**可见** |
| `data-r9-usage-count` | 复用实例节点 | 整数文本 | 同回合多次使用合并次数（由 `planUsageInstances` 产出） |
| `data-cluster-stat-preparing` | 底栏（**非桶**） | 整数文本 + 机器属性 `data-r9-count` | 接入中计数（= overlay `pendingIntents`，不计入 total） |

**锚点期望（P1-1/P2 补充）**：

| 场景 | 期望 |
|---|---|
| 未揭示期（`receivedAt < revealAt`） | `[data-r9-ghost]` = 0 且 `[data-r9-pending-intents]` = 0（hidden 不计） |
| 已揭示期 | `[data-r9-ghost]` = n 且 `[data-r9-pending-intents]` = n（逐一相等）；每个 ghost 的 `data-r9-ghost-visibility` ∈ {`visible`,`removing`} |
| 替换 / 消失后 | 两者同时归零（同一次状态更新内） |
| 并发 n 个 intent | `[data-r9-pending-intents]` = 已揭示 ghost 数（S8：380ms=2、510ms=1、600ms=0） |
| `scene='archive'` / history 视图 | ghost 恒 0；真实历史节点以 `data-r9-turn-visibility="history"` 可见 |

### 8.2 沿用锚点（不得改名）

`data-cluster-node` / `data-cluster-depth` / `data-cluster-state` / `data-cluster-bucket` / `data-cluster-can-act` / `data-cluster-terminated` / `data-cluster-stats` / `data-cluster-stat-{total,running,blocked,requested,completed,terminated,unknown}` / `data-cluster-tree-trigger` / `data-cluster-tree-open` / `data-cluster-message-input`（终态样本必须为 0）/ `data-cluster-footer-total`。

### 8.3 器械自检（每案必交）

| 观测类型 | 自检项 |
|---|---|
| DOM | 目标锚点 `querySelectorAll` 命中数 > 0（根节点 / 底栏必命中，否则判「当前不可判定」） |
| 注入 | intent 帧在核侧可检索（`session.created` + task title 签名），且 renderer 收到计数 > 0 |
| reload | `timeOrigin` 已变 + `nav_type=reload` |
| 进程/端口 | 本实例 CDP / vite / api 端口 owner（IPv4+IPv6 全枚举去重），不得 `-First 1` |

> 若「根节点锚点 = 0」而判红，属器械假红（D-B5-1 教训）；必须判「当前不可判定」。

### 8.4 红先证（两跑制）

每个新判据必须：

1. **RED**：故意写反事实期望（如「ghost 在快速路径出现」），**必须** `AssertionError`；
2. **GREEN**：正向断言通过；
3. 两者同时成立才判「判据非恒真」。样例文件每个 `red[]` 条目即 RED 侧；GREEN 侧由 `expected` 承载。

---

## 九、与 V10.3 视觉 token 的对应

| R9 元素 | 复用冻结 token | 新增值 | 是否新视觉语法 |
|---|---|---|---|
| 根 preparing | 根立方体本体 + 既有 running 呼吸参数 + 既有 label | 振幅 **+30%**；文案集；真实 `mm:ss` elapsed | **否**（参数 + 文案） |
| 根 preparing **弧** | **不渲染外环弧**（冻结外弧只归属 running / settling；在 preparing 复用 = 状态几何扩张） | 无 | **否**（**无弧**；变体 B 已否决，见下） |
| 根 preparing（变体 B，**已否决**） | — | ~~外环虚线 0.9 圈/s~~ | **否**——O-5 定稿变体 A，B 项作废（`CP_V_ERRATA` SUP-R9-02 失效） |
| intent ghost | `requested` 状态几何（hollow + 虚线棱边；虚线是状态几何，非装饰） | opacity **0.35**（固定）、虚线流动 **1.2s**、噪声 ≤2px、`scale 0.98`、无高光/无呼吸 | **否**（同一几何族；参数/动效差异已登记 SUP-R9-03） |
| 真实节点 requested→running | 完全沿用（沙色 `#F7F0E4/#EADDC8/CDBB9F`、右侧面高光/呼吸） | 无 | 否 |
| cancelled | 褪色旧纸 + 真实剪切缺角 + 一次性沉降 | 无 | 否（既有终态） |
| 复用实例 | 与普通真实节点**完全相同**的外观 | 无（仅 id 语义与角标可选） | 否 |
| HUD 接入中 | 底栏 40px 单行、6 桶原样 | 独立 `data-cluster-stat-preparing` 文本 | 否（非桶、不影响总数式） |
| 入口 chip 相位 | 既有 trigger active/idle | `data-r9-entry-phase` 文案 | 否 |

**结论**：定稿（变体 A）下 R9 新增**不改变冻结视觉语法**——无新图例 / 新 glyph / 新几何族 / 新状态表达 / **无新增弧**；仅新增瞬态参数与文案。变体 B（外环虚线）**已否决**（O-5），不再作为待裁项。

---

## 十、判据映射与样例索引

| 样例（`CP_V_SAMPLES.json`） | 覆盖 | 通道 | 首选 live 复用 |
|---|---|---|---|
| S1 fast-path | 快速路径无 ghost、无 per-delegation 立方体、根相位退出 | A | V2a 自然窗口 |
| S2 slow-path | ghost 显形、同帧替换、不跳位 | A | V2b（注入 800ms） |
| S3 ghost-timeout | 3000ms 兜底、零副作用 | A | V2b |
| S4 register-failure-cancel | 显式 cancel（`register-null`；样例 S11 补 `register-failed`）、无失败立方体、无 ErrorBoundary | A | V2b（故障注入） |
| S5 restored-discard | start 帧 `restored=true` 立即删（不淡出）、不入当前树；**history 视图不建 ghost，真实历史节点 DOM 可见** | A | V3/V2b |
| S6 cross-turn-reuse | origin 保留、nodeId=childSessionId、instanceId 分离、archive 按 node id 比较、HUD 区间/null、`planUsageInstances` | A | V3 |
| S7 cancelled-terminal | 九态 + terminated 桶 + 三面同 token + 零父 user message（start 420ms < reveal 450ms ⇒ ghost 从不挂载，pendingPeak=0） | A | V1 / V4 |
| S8 concurrent-intents | 2 ghost 独立替换、不交叉配对；**不同 intentKey 并发同现合法** + 同 intentKey 120ms 窗口禁同现 | A | V2b |
| S9 non-delegation | 普通文本 / 治理 spawn 零 ghost；根相位由 assistant 块推进 | A | V2a |
| S10 reload | reload 不闪 preparing、无 ghost | A | V1（器械自检） |
| S11 intent-contract-payload | 合法 intent/cancel 双通过；type/child/parent/intentKey/atMs/source/restored/reason 非法双拒绝（HD4 对价） | A | P-1 消费侧契约测试（无 live） |

**通道 B（MDLT）要求**：S1–S10 中 S2/S3/S4/S5/S6/S7 必须在 dev-14（5187/9347/23347）上以**提示词注入**驱动端到端，逐环机判；注入 `EUREKA_TEST_INTENT_DELAY_MS` 时必须标注「注入」，自然窗口不作为判绿依据（规划 §4.3 假绿风险 2）。

---

## 十一、修订处置与呈裁（r2 定稿；本叶不代签）

> GN-004 CP-V 审查（`ses_e85bc837cffe1aEDq2iXapNiC3`）= **CAUTION-PASS，无 P0**；P1-1~P1-4 已在本轮全部定稿。下表 O 项**均为已决**，**不再是开放分叉**。

| # | 项 | r2 决定 | 依据 | 残留 |
|---|---|---|---|---|
| **O-1** | `RootPhase` 第 4 值 `delegating` | **删除**；只有 `idle / preparing / working`；规划 §2.1 待同步，以本设计为准 | GN-004 P2/O-1 | 无（规划同步归主线） |
| **O-2** | ghost 同帧删除 vs crossfade | **保留**「ghost 同帧删除 + real 淡入 120ms」；补「首帧 ≥0.6 或 0ms 起可见」无空洞判据；reduced-motion 0ms | GN-004 O-2 | 无 |
| **O-3** | `stats.preparing` | **拒绝**；`pendingIntents` 只作 overlay，不进 VM / `vm.stats` | GN-004 O-3 | 无 |
| **O-4** | ghost opacity | **固定 0.35**（SUP-R9-03） | GN-004 O-4 / SUP-R9-03 | 无 |
| **O-5** | 根 preparing 变体 | **固定 A**：仅呼吸 +30% + 文案 + elapsed；**无外环弧**；**不使用外环弧**（外弧只归属 running / settling） | GN-004 O-5 + 状态几何扩张判定 | 无 |
| **O-6** | cancel 驻留 220ms | 保持本设计口径（驻留到 `revealAt+220` 再淡出 120ms）；无后继才适用 | 本叶设计 | 无（非硬分叉） |
| **O-7** | reduced-motion | 仍出现 ghost（静态虚线、无噪声/流动/淡入） | 本叶设计 | 无（非硬分叉） |
| **O-8** | intent 契约路径 | **已获人类批准**：HD4 = §4.12 显式临时豁免 + 人类特批（限 main↔renderer raw chunk，四项对价见 §5.8） | 人类批准 | 无（追补 `subagent-start` 偏差登记） |

> **CP-V 闸门（重申）**：本样张 + `CP_V_SAMPLES.json`（11 样例）+ `CP_V_ERRATA.md` 组成 T0 末设计闸材料；P1/P2/O 修订后**剩 0 个硬分叉**，只余 **CP-V 总闸**（GN-004 复审 → 人类 [V]）。**本叶不代签，CP-V 状态仍为未闭合。**

---

## 十二、三段交接

- **(1) 工程过程**：读 R9 规划 §2.1/§2.2/§4.1/§4.3、V10.3 冻结与重排档、FROZEN/ERRATA、f27 spec §四 + checklist §三/§五、R9 预委派/跨回合调研 → 复算冻结 MANIFEST（32 文件 / SHA256 一致）→ 读九态契约与六桶实现（`ClusterTreeHudMeta.ts` / `clusterTree.test.ts`）→ 读既有 DOM 锚点（`ClusterTreeCanvas.tsx` / `ClusterTreeNode.tsx` / `CubeNode.tsx` / `ClusterTreeTrigger.tsx`）→ 产出本样张 + 样例 JSON + ERRATA 补充建议。**r2（2026-10-27）**：读 GN-004 CP-V 审查意见 + P-3 落地类型（`subagentIntent.ts`）与 `p3/REPORT.md` → 逐条处置 P1-1~P1-4 / O-1~O-5 → 帧字段全量重写为 P-3 实形 → 判据局部化（按 intentKey）→ S6 nodeId/instanceId 分离与 archive 反例 → pendingIntents 定义收紧 → 新增 S11 契约样例。
- **(2) 交接状态**：**未闭合（设计样张）**。CP-V = 未闭合；P1/P2/O 修订后**剩 0 个硬分叉**，待 GN-004 复审 → 人类 [V]（CP-V 总闸）→ T1 P-1 实现 → T3 实现对照。
- **(3) 最终结果**：产出 4 文件（本档 / `CP_V_SAMPLES.json` / `CP_V_ERRATA.md` / `CP_V_REVISION.md`）；JSON 解析自检 rc=0、样例数 11（≥10）；未闭合项 = CP-V 总闸一项；未宣称任何 R9 任务闭合。

### 12.1 本叶动作声明

- **写**：仅 `test_reports/f27/r9/cp_v/` 下 4 个文件。
- **未写**：V10.3 冻结目录（含 MANIFEST）、`modules/**`、`cherry-studio-v1.9/**`、`public/**`、`.trae/**`、锚点、`current-note.md`。
- **未启停**：dev / 核 / 桥；**未 build**；**未跑 live**；**未改配置**。
- **只读复算**：冻结清单 32/32 与 SHA256；九态 schema；六桶映射；既有 DOM 锚点；P-3 类型源与报告。
