# R9 CP-V ERRATA：冻结口径外的瞬态呈现补充（不修改冻结目录）

> **本文件不是** `test_reports/f27/redesign/v10.3-frozen-ERRATA.md` 的替代、续篇或修订。后者修正冻结包自身的可读性/自包含缺口（`design/v10.3-addendum.md` §10 乱码、`NOTES.md` 路径、锚点引用、筛选按钮 title 乱码）；**本文件只登记 R9 新增的瞬态呈现**。
> **冻结目录零改动**：`test_reports/f27/redesign/v10.3-frozen/` 32 文件与 `MANIFEST.sha256.json`（SHA256 `0165f4139d874aaf6593638ccddc9fa94b9342690214cd85842521654a43565c`）保持原样；本文件的任何条目**都不授权**回写冻结件。
> **性质**：ERRATA 候选（candidate），**未生效**。生效条件 = GN-004 设计审 + 人类 [V]；本叶不代签。
> **修订**：`r2`（2026-10-27）——按 GN-004 CP-V 审查 `ses_e85bc837cffe1aEDq2iXapNiC3`（CAUTION-PASS，无 P0）处置 P1-4/O-4/O-5：**HD4 契约路径已获人类批准**（见 §三-1）、ghost opacity 固定 0.35、根 preparing 定稿**无弧**（变体 B 作废）；处置清单 → `CP_V_REVISION.md`。

---

## 一、对照基线

| 项 | 值 | 复算 |
|---|---|---|
| 冻结目录 | `test_reports/f27/redesign/v10.3-frozen/` | 目录存在，未写入 |
| 清单文件数 | 32 | `MANIFEST.sha256.json.files` 长度 = 32 |
| 清单 SHA256 | `0165f4139d874aaf6593638ccddc9fa94b9342690214cd85842521654a43565c` | 原始字节 sha256 一致 |
| 唯一设计口径 | `design/v10.3-addendum.md` | 旧 `baseline.md` / `geometry.md` 已剔除 |
| 冻结纪律 | 只读参考；正式工程另开工作区 | `FROZEN.md` §纪律 |

---

## 二、判据：什么算「改变冻结视觉语法」

采用**最小扩张原则**。只有满足下列任一项，才判「改变冻结视觉语法」，必须进 ERRATA 补充并过人类 [V]：

| # | 语法级变更 | 例 |
|---|---|---|
| G-1 | 新增状态表达通道 | 图例、托盘、状态镜、glyph、色环 |
| G-2 | 新增几何族 | 第二种立方体投影、扁盒、常驻轨道/底环 |
| G-3 | 改写既有状态几何 | requested 不再虚线；failed 缺角改贴片；cancelled 改色不变形 |
| G-4 | 改写光照/材质语义 | 三面光照换序、running 高光移面、磨砂/石质语义互换 |
| G-5 | 改写体高/缩放律 | `betaFor() !== 1`；体高随 LOD/状态变化 |
| G-6 | 新增第二个活动指示器 | 除入口按钮呼吸外的独立「活动灯」 |
| G-7 | 改写 6 桶语义或总数口径 | 第 7 桶；total 含根；筛选作用于桶外元素 |

**不构成**语法级变更（允许登记为参数/文案补充）：

| # | 参数级变更 | 例 |
|---|---|---|
| P-1 | 既有动效的振幅/速度参数 | 呼吸振幅 +30%；弧相位速度调整 |
| P-2 | 透明度/虚线密度/噪声幅度 | ghost opacity 0.35；噪声 ≤2px |
| P-3 | 文案集 | 「准备中」「等待子会话接入」 |
| P-4 | 纯叠加的 DOM 锚点 | `data-r9-*`（add-only） |
| P-5 | 生命期/时序参数 | reveal 150ms / dwell 220ms / timeout 3000ms |

---

## 三、R9 新增项逐条判定

| # | R9 新增 | 冻结基线 | 判定 | 需要 ERRATA？ | 需要人类 [V]？ |
|---|---|---|---|---|---|
| A1 | 根 preparing 相位（呼吸振幅 +30% + 文案 + 真实耗时；**无外环弧**） | running 呼吸、既有 label；**外弧只归属 running / settling** | **P-1/P-3** | **否**（参数与文案；**无几何新增**） | 否（含在 CP-V 总闸） |
| A2 | ~~根 preparing 新增外环**虚线 0.9 圈/s**（变体 B）~~ **已否决** | 冻结只有 90° 外侧弧；在 preparing 复用外弧 = 状态几何扩张 | 原判 G-2；**O-5 定稿变体 A ⇒ 本项作废** | 否（不生效） | 否（已决） |
| A3 | intent ghost（半透明 **0.35（固定）** / 虚线棱边流动 1.2s / 噪声 ≤2px / scale 0.98 / 不可点击） | requested = hollow + 虚线 + 0.2；虚线是状态几何 | **P-1/P-2**（同一几何族）+ 一个**新增瞬态层**（非 VM 节点） | **是**（SUP-R9-03/04：参数与新层语义需登记） | 否（0.35 已定稿，SUP-R9-03） |
| A4 | ghost 与真实节点「同帧替换」+ 真实节点淡入 120ms | 无对应基线（新增过渡） | **P-5** | **是**（SUP-R9-05，时序语义） | 否 |
| A5 | 跨回合复用实例（instanceId / usageOriginInputId） | 节点外观完全一致 | 非视觉（id 语义） | **否**（登记为语义补充 SUP-R9-06） | 否 |
| A6 | 复用实例工时 = 本次使用区间或 null | 既有 HUD 工时口径 | 非视觉（口径） | **否**（SUP-R9-06 内注明） | 否 |
| A7 | DOM 锚点 `data-r9-*` / `data-cluster-stat-preparing` | add-only | **P-4** | **否**（SUP-R9-07 登记） | 否 |
| A8 | HUD「接入中 N」（独立字段，非第 7 桶） | 6 桶 + 唯一总数 | 不触 G-7（不改桶语义/总数） | **否**（SUP-R9-07 内注明「非桶」） | 否 |
| A9 | 入口 chip 相位文案 | 既有 trigger active/idle | **P-3** | 否 | 否 |
| A10 | `prefers-reduced-motion` 下 ghost 静态虚线、无噪声/无流动/无淡入 | 冻结：reduced-motion 停背景/动效 | 一致（不新增动效） | 否 | 否 |

**净结论（变体 A 定稿）**：R9 新增**不改变冻结视觉语法**（无 G-1~G-7 命中；A2 已作废）。A3/A4 需要补充条目，是因为它们是「冻结口径里没有描述的瞬态层与时序」，而非因为它们改写了既有语法。

### 三-1 intent / cancel 帧的契约路径（HD4 已获人类批准）

**定稿，不再写「待裁 / 走 s0601」**：intent 帧（`subagent-intent`）与撤消帧（`subagent-intent-cancelled`）按规划 **HD4** 走 **§4.12 显式临时豁免 + 人类特批**，**只限于 main↔renderer 的 raw chunk**（不扩至其他进程边界、不扩至持久化）。

| # | 豁免对价（缺一即失效） | 落点 |
|---|---|---|
| 1 | **单一 TS 类型源** + fail-closed guard | `cherry-studio-v1.9/src/renderer/src/types/subagentIntent.ts`（主进程 type-only import，不在 `packages/shared` 建副本） |
| 2 | **双向契约测试** | 生产侧 P-3（11 例：帧序/去重/撤消/guard）+ 消费侧 P-1（S11 双通过/双拒绝） |
| 3 | **非法载荷双拒绝** | guard `false` **且** 消费侧丢弃（不建 ghost、不误删既有 ghost、不抛） |
| 4 | **`R0_CONTRACT` / frame 类型登记 + 追补 `subagent-start` 偏差** | 契约登记簿 + `CP_V_DESIGN.md` §5.1/§5.8；`subagent-start` 既有形状未随 intent 帧统一，**登记为已知偏差**（追补项） |

**契约测试清单（必须全绿）**：合法 intent（含 `ref:''`）/ 合法 cancel `register-failed` / `register-null` **双通过**；`type`（`subagent.intent`、`subagent.intent.cancelled`）/ `childKernelSessionId` / `parentKernelSessionId` / `parentSessionId` / `intentKey` / `atMs` / `source` / `restored` / `reason` **非法双拒绝**（完整表见 `CP_V_DESIGN.md` §5.8 CT-1~CT-10，样例 S11）。

---

## 四、「不改变冻结视觉语法」的论证

1. **状态表达通道未扩张**：9 态仍只由立方体本体表达；ghost 不是第 10 态、不是新节点类型、不参与状态机；根 preparing 不是状态，是 VM 呈现字段（`rootPhase`），且根不入 cluster stats。
2. **几何族未扩张**：ghost 复用 `requested` 的 hollow + 虚线几何；根 preparing 只复用根立方体本体与呼吸参数，**不渲染外环弧**（外弧只归属 running / settling，故无几何扩张）。无第二投影、无扁盒、无轨道/底环（变体 A 定稿）。
3. **既有状态几何未被改写**：requested 仍虚线；failed 仍石质 + 真缺角；cancelled 仍旧纸 + 真剪切缺角；blocked 仍琥珀磨砂。R9 只**新增一个瞬时叠加层**（ghost）与**一个相位参数**（根呼吸）。
4. **光照/材质语义未改**：沙色三面 `#F7F0E4/#EADDC8/CDBB9F` 不变；running 高光/呼吸仍在右侧面；ghost 不引入新材质（仅降低 opacity、加虚线流动）。
5. **体高律未改**：`betaFor()=1`；ghost `scale 0.98` 是**入场缩放参数**，不是体高比，也不随 LOD/状态变化。
6. **6 桶与总数未改**：`Σ6 === total === order.length - 1` 保持；ghost / pending **不入桶、不入 total**；「接入中 N」是独立字段，标题明确「不计入统计」。
7. **无第二个活动指示器**：入口呼吸仍唯一由 `clusterActivity` 决定；chip 只变文案，不新增灯。

因此定稿方案（变体 A）可表述为：**「在冻结语法内新增两个瞬态呈现（根相位、ghost overlay），不新增状态、不新增几何族、不改 6 桶」**。

---

## 五、精确补充条目（候选，未生效；不得写入冻结目录）

> 每条格式：`ID / 作用域 / 取值 / 与冻结基线关系 / 失效条件`。作用域标签按 `rules-8` 第四级：`[本实例]`。

### SUP-R9-01 根 preparing 参数（变体 A，**定稿**）

- **作用域**：`[本实例]` 根节点呈现。
- **取值**：呼吸振幅 ×1.30；文案集 =「准备中」（chip）/「准备上下文」「建立工作区」（节点副文案）；真实 `mm:ss` elapsed（既有）；**不渲染任何外环弧**（外弧只归属 running / settling，preparing 复用 = 状态几何扩张）。
- **基线关系**：P-1/P-3；只复用既有 running 呼吸参数 + 既有 label，**无几何新增、无新弧**。
- **失效条件**：若人类要求根在准备期**无任何动效**（纯静态 + 文案），本条失效；**变体 B 已否决（O-5），不得再作为可选分支复活**（复活须重新过 CP-V + GN-004 + 人类 [V]）。

### SUP-R9-02 根 preparing 外环虚线（变体 B，**已否决 / 作废**）

- **状态**：**不生效**。O-5 定稿变体 A；GN-004 判定「外环弧仅 running / settling 渲染，preparing 复用 = 状态几何扩张」。
- **原文保真**（作废前取值）：「新增外环虚线，0.9 圈/s；与既有 90° 外弧并存或替换（须明确二选一，不得叠加成双环）」。
- **失效条件已触发**；若未来仍要新增，必须重新登记为 X-1（新增几何装置 G-2），走「GN-004 → 人类 [V] → 新工作区/重新冻结」，不得援引本条。

### SUP-R9-03 ghost 呈现参数（**opacity 0.35 固定，O-4 定稿**）

- **作用域**：`[本实例]`；仅 `scene='current'`。
- **取值**：opacity **0.35（固定，不再作为可裁项）**；虚线棱边流动 **1.2s**；噪声 **≤2px**；`scale 0.98`；无高光、无呼吸；`prefers-reduced-motion` ⇒ 静态虚线、无噪声/流动/淡入（**仍出现**，不因降动效丢失反馈）。
- **基线关系**：P-1/P-2；与冻结 `requested`（0.2、静态虚线）同族但**数值不同**。
- **失效条件**：仅当人类后续显式要求 ghost 与真实 requested **完全同值**（0.2/静态）时本条失效；本版**不得**自行回退到 0.2。

### SUP-R9-04 ghost 非立方体语义（overlay 定位）

- **作用域**：`[本实例]`。
- **取值**：ghost 不进 `ClusterTreeVM.nodes/order/stats`；不写 `subagentStateRegistry` / SUBAGENT block / Dexie / terminalFacts；不占 label budget；不可点击（可 hover 轮播 5 条）；`pendingIntents` 独立计数。
- **基线关系**：新增「瞬态层」概念，但**不改状态语法**（不是第 10 态、不是新节点类型）。
- **失效条件**：若实现改为「真实占位节点」（进 VM），本条失效并升级为**状态语法变更**（需重新过 CP-V + 契约）。

### SUP-R9-05 ghost → real 过渡时序

- **作用域**：`[本实例]`。
- **取值**：reveal 150ms（自 intent 接收）；min dwell 220ms（仅无后继消失）；timeout 3000ms（自 intent 接收）；无后继淡出 120ms；替换 = **ghost 同帧移除 + 真实节点淡入 120ms**（非交叉淡出）；reduced-motion 淡入 0ms。
- **基线关系**：P-5；冻结无对应过渡描述。
- **失效条件**：若人类要求「真交叉淡出」（ghost 参与淡出），则「同帧 ghost=0」判据必须改写为「≤120ms 内归零」，并重跑 CP-V。

### SUP-R9-06 跨回合 usage 实例语义（非视觉）

- **作用域**：`[本实例]` renderer C1 视图。
- **取值**：**`nodeId = childSessionId`**（origin 节点身份，勿与实例 id 混淆）；`instanceId = reuse:<usageOriginInputId>:<childSessionId>`（**不得当 nodeId**）；`originInputId` 恒为创建 origin；状态/详情/导航按 `nodeId`（= childSessionId）；`instanceId` / `usageCount` / `visibleInTurns` 由 **`planUsageInstances`（P-2）** 产出；归档按 `instanceId` 分组，**交集按 `childSessionId` 集合比较**（同 child 跨回合复用 ⇒ node id 交集 = 1 属合法，分组键交集 = 0 才是不撞组）；HUD 工时 = usage 区间或 `null`。
- **基线关系**：不触视觉语法；不新增 public schema。
- **失效条件**：若 usage 需持久化 / 进 `public/schema`（§4.12），本条失效并走 s0601；若人类改判 origin = 最近使用（覆盖 H3=D），整条重写。

### SUP-R9-07 DOM 锚点与 HUD 非桶字段

- **作用域**：`[本实例]`。
- **取值**：`data-r9-root-phase` / `data-r9-entry-chip` / `data-r9-entry-phase` / `data-r9-ghost` / `data-r9-ghost-visibility`（只取 `visible` / `removing`；`hidden` 不渲染 DOM）/ `data-r9-pending-intents`（= 已揭示 ghost 数，必须与 `[data-r9-ghost]` 逐一相等）/ `data-r9-intent-key` / `data-r9-intent-child-kernel` / `data-r9-node-kind` / `data-r9-session-id`（= node id）/ `data-r9-instance-id`（**不得当 node id**）/ `data-r9-turn-visibility` / `data-r9-usage-count` / `data-cluster-stat-preparing`（非桶，值 = overlay `pendingIntents`）。
- **基线关系**：P-4，add-only；既有锚点不改名、不删除；`data-cluster-message-input` 必须保持 0（H2）。
- **失效条件**：若与 f30 收敛段的锚点命名冲突，按 S5 topology §6.3 占位避让重新命名；不得删既有锚点。

---

## 六、需要「真 ERRATA / 重新冻结」的情形（当前禁止执行）

以下任一发生，**不得**直接改冻结目录，必须：登记本文件 → GN-004 → 人类 [V] → 另开工作区或重新冻结（新 manifest）：

| # | 情形 | 为什么不能就地改 |
|---|---|---|
| X-1 | 人类选择变体 B（外环虚线）——**该分支已于 O-5 否决；如复活须走本行流程** | 新增几何装置（G-2），属语法级 |
| X-2 | 要求 ghost 进入 VM / 成为第 10 态 / 新增第 7 桶 | 破九态/六桶冻结契约 |
| X-3 | 要求改 `requested` 的全局 opacity / 虚线语义 | 改写既有状态几何（G-3），影响所有 requested 节点 |
| X-4 | 要求改 `betaFor()` 或体高律 | 直接推翻冻结 §10 修正 |
| X-5 | 要求新增图例/托盘/状态镜/glyph | 推翻 V10.3 核心裁决（无图例） |
| X-6 | 要求改 6 桶名称/顺序/总数口径 | 破坏既有 HUD 契约与测试 |

> 冻结目录 32 文件的任何修改都需要人类显式授权并重新生成 manifest；本轮**一律不执行**。

---

## 七、闸门状态与本叶声明

| 项 | 状态 |
|---|---|
| CP-V（checklist §四） | **未闭合** |
| 设计闸（本目录 4 文件） | 材料齐备（P1/P2/O 已定稿），**待** GN-004 复审 |
| 人类 [V] | **未执行**；仅剩 **CP-V 总闸**一项（O-4/O-5 已定稿，不再是独立裁项） |
| HD4 契约路径 | **已获人类批准**（§4.12 显式临时豁免 + 人类特批，四项对价见 §三-1） |
| 本 ERRATA 条目 | **候选**；未生效（SUP-R9-02 已随变体 B 作废） |
| 冻结目录 | 未改动（32/32 + SHA256 一致） |

**本叶不代签**：不宣称 CP-V 通过、不宣称 R9-1/R9-2 闭合、不宣称「不改变冻结视觉语法」已获人类认可。本文件的论证只是**提案**，裁决权在 GN-004 + 人类。

---

## 八、三段交接

- **(1) 工程过程**：复算冻结 32 文件与 MANIFEST SHA256 → 读 `FROZEN.md` / `v10.3-frozen-ERRATA.md` / `design/v10.3-addendum.md` → 对照 R9 规划 §2.1 的三呈现态与参数 → 按 G-1~G-7 / P-1~P-5 判据逐条分类 → 产出补充条目 SUP-R9-01~07 与禁止情形 X-1~X-6。**r2（2026-10-27）**：按 GN-004 意见修正 A1（**无弧**）/ A2（作废）/ A3（0.35 定稿）/ SUP-R9-01~03/06/07，并新增 §三-1 HD4 契约路径与契约测试清单。
- **(2) 交接状态**：**未闭合（ERRATA 候选）**；P1/P2/O 已定稿，剩 0 个硬分叉；待 GN-004 复审 → 人类 [V]（CP-V 总闸）。
- **(3) 最终结果**：本文件 + `CP_V_DESIGN.md` + `CP_V_SAMPLES.json` + `CP_V_REVISION.md`；冻结目录零改动；未宣称任何闭合。

---

## 九、宿主口径澄清（r3 候选，P 级 · 非视觉；未生效）

> 触发：GN-004 G-T2b r2 指出「根相位生成态」的宿主口径需登记（CP-V §3.2 原文只写 `generating===false ⇒ idle`）。

### SUP-R9-08 根相位 `generating` 的宿主定义（候选）

- **作用域**：`[本实例]` 根相位派生输入（`deriveRootPhase.generating`）。
- **取值**：宿主侧 `generating = rootTurnActive || currentTurnRunningChildCount > 0 || pendingIntents > 0`：
  - `rootTurnActive = isTopicRunning(messages.loadingByTopic[buildAgentSessionTopicId(rootSessionId)])`（与输入栏停止钮同源）；
  - `currentTurnRunningChildCount` = 本回合（`created_at ≥ 本回合起点`）且 registry `isRunning` 且无 terminalFact 的子节点数；
  - `pendingIntents` = 已揭示 intent ghost 数。
- **与冻结基线关系**：P-1/P-3（参数/语义补充，非视觉、非几何）；不新增状态、不改 6 桶、不改 `node.state` 九态；`deriveRootPhase` 三值不变。
- **理由**：回合结束后「本回合曾有子节点」不构成活跃证据；若沿用「子节点存在」会把入口 chip 永远钉在 working，与 §3.2「`generating=false ⇒ idle`」的可感知行为冲突。
- **失效条件**：若人类/CP-V 裁定根相位活跃只看 `topic loading`（不含活动子节点），本条失效并按裁定实现（届时 `loading=false` 即 idle，子代理运行中也不显示「运行中」）。
- **状态**：**候选，未生效**；随 CP-V 总闸一并呈人类 [V]。
