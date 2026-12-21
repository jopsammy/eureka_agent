# f27 · CP-V 拆分送审材料（W1-INFRA）

> 批次：S5 W1-INFRA 组 · f27 叶（2026-11-01）。写面：`test_reports/f27/w1/**` + `.trae/specs/f27-agent-cluster-tree/**` + `.trae/documents/**`。
> **本轮全离线**：未启 dev、未跑 live/CDP、未启停共享核 4096 / 桥 8770、未改产品代码、未做 git 写操作、无无界循环。
> 授权：人类 2026-11-01 批#2 裁决 #3（`20261101_模块0_S5W1启动与批2裁决.md §二-3`）。
> 性质：**送审材料 + 缺口登记**，不是闭合声明；**不代签人类 [V]**；不宣称 CP-V / CP-V-Design / CP-V-Value 任一通过。

---

## 一、F1 / F5 是什么（原文行号）

### 1.1 F1（整树可视 · 含标签预算）

- **判据原文**：`spec.md:65` ——「**整树可视（V10.3）**：从主会话（根）展开整棵集群树；9 态/6 桶由立方体本体材质/几何/光照/动效表达，**无图例/托盘/状态镜/glyph**；底部保留纯文字状态计数 + 筛选。」
- **证据形态**：`spec.md:65` 同格 = 「browser 组件测试 + 活测 DOM 锚 + V10.3 冻结对照」。
- **承载工作包**：R4-1/R4-6（`spec.md:65`）；历史行 `checklist.md:27`（F1 行，标注「旧 V4 证据，V10.3 未重跑」见 `checklist.md:23`）。
- **`[V]` 价值判断部分**：`spec.md:72` 原文 ——「F1 的**无图例 + 立方体状态语法 + 标签预算**与 F5 的**呼吸态触发阈值**为价值判断，进入人类活测前须过 **[V] 双闸门**」。
- **note 未闭合项**：`note.md:61`（未闭合项 3「集群树无图例 + 状态语法 + 标签预算 / 价值判断 `[V]`」）。

> **范围口径（不得擅自收窄 · GN-004 S-2）**：`spec.md:72` 的 F1 `[V]` 原文含三项 —— **无图例 / 立方体状态语法 / 标签预算**。其中「无图例」已由 V10.3 冻结裁决（`spec.md:3` / `checklist.md:3`）与「图例多套呈选取消」覆盖；「状态语法」属 V10.3 冻结既有事实（`note.md:61` 括注仅写「V10.3 已冻结；图例多套呈选取消」，**未称状态语法已免裁**）。因此：
> - **本材料的候选区只覆盖数值项「标签预算」**（这是唯一需要「选数字」的维度）；
> - **「无图例 / 状态语法是否仍需复裁」= 待人类确认的范围项**（登记见 §10.2），**不由本材料代为收窄**。
> 若人类认定状态语法仍需复裁，则候选区须扩展为「状态语法方案 2–4 项」，本材料当前**不覆盖**该项。

### 1.2 F5（呼吸态入口 · 含触发阈值）

- **判据原文**：`spec.md:69` ——「**呼吸态入口**：入口按钮未激活时**灰占位不呼吸**；集群活跃（over-threshold）时**呼吸态**；点击开关树面板。」
- **独立闭合信号**：`checklist.md:31`（WP-C：`active=false → data-cluster-breathing="false"` 且灰；`active=true → data-cluster-breathing="true"`；点击 → 面板 open 翻转）；`checklist.md:57` 给出复算方式「`active` 由 WP-A `clusterActivity` 独立复算」。
- **`[V]` 价值判断部分**：`spec.md:72` 同上；`topology.md:216`（WP-C brief：「**[V] 呼吸态触发阈值 = 价值判断**（暂定 over-threshold，坐签③定）」）。
- **note 未闭合项**：`note.md:62`（未闭合项 4「呼吸态触发口径/阈值」）。

### 1.3 CP-V 门定义（拆分前）

- 拆分前 `checklist.md §四` CP-V 行（当时位置 `:84`；现已由两行取代，**原文保真引文见 `checklist.md` 2026-11-01 CP-V 拆分登记小节 §一**）——「**CP-V 价值判断门 `[V]`（V10.3：无图例 + 状态语法 + 标签预算 + 呼吸态阈值）** | **双闸门**：GN-004（执行者可在委派范围内发起并闭环）+ 独立 AskUserQuestion 人类裁决 | 未闭合」。
- 拆分后两行 = `checklist.md:84-85`（CP-V-Design / CP-V-Value）。
- BV 节点：`tasks.md:46`；`[V]` 节点纪律：`tasks.md:51`。
- 原 CP-V 行全文已以引文形式保留在 `checklist.md` 2026-11-01 小节（append-only，原文保真）。

---

## 二、W0 已具备的材料（设计闸母本）+ 自检结论

| 文件 | 内容 | 自检 / 结论 |
|---|---|---|
| `test_reports/f27/r9/cp_v/CP_V_DESIGN.md` | 九态 / 六桶不变量；根相位（3 值 `preparing｜working｜idle`）；ghost/real 同现按 intentKey 局部化；usage/instance（`nodeId=childSessionId` / `instanceId=reuse:<usageOriginId>:<childSessionId>`）；HUD 非桶字段；DOM 锚点期望；契约测试清单 CT-1~CT-10 | 常量表 `:153-155`（`REAL_FADE_IN_MS=120` / `GHOST_OPACITY=0.35` / `SAME_INTENT_COEXIST_WINDOW_MS=120`）；同帧判据 `:267`（≤16.7ms）；DOM 锚点表 `:450-455`；HUD `:503`。**「标签预算」0 次（P0-1 事实成立）** |
| `test_reports/f27/r9/cp_v/CP_V_SAMPLES.json` | 11 样例（10 intent + 2 cancel = **12 个 intent/cancel 帧**；全包 `frames` 合计 **46 帧**，本叶复算）；19 处 `data-r9-pending-intents` 期望；5 处 `data-r9-ghost-visibility`；契约样例 S11（合法 4 通过 + 非法 12 拒绝） | `json.load` **rc=0**（本叶实跑）；`samples=11`；`frames` 合计 46；`schema=f27.r9.cp_v.samples/1.1.0`；合法帧旧 token 零残留；red 条目 **41**（`CP_V_REVISION.md:57` 口径；`:97` 的「40」为旧表述，以 41 为准） |
| `test_reports/f27/r9/cp_v/CP_V_ERRATA.md` | 与 V10.3 冻结基线的逐条对照（A1~A8）；补充条目 SUP-R9-01~07；禁止情形 X-1~X-6 | `§五` 标题即「**精确补充条目（候选，未生效；不得写入冻结目录）**」（`:94`）；`§七` 表「本 ERRATA 条目 = **候选；未生效**」（`:173`）；`SUP-R9-02` 已随变体 B 作废（`:105-109`） |
| `test_reports/f27/r9/cp_v/CP_V_REVISION.md` | GN-004 P1-1~P1-4 + O-1~O-5 逐条定稿（r2）；硬分叉 0 | 修订完成、**CP-V 仍未闭合**；`§三` 列 4 项诚实边界（`planUsageInstances` 落地未核 / 未跑 live / 未跑契约测试 / 规划 §2.1 仍写 RootPhase 4 值） |
| 上一轮 GN-004 设计审 | `ses_e85bc837cffe1aEDq2iXapNiC3` → **CAUTION-PASS，无 P0**；P1-1~P1-4 须在 P-1 派发前定稿 | 已在 r2 定稿（`CP_V_REVISION.md:5`） |
| W0 复审 | `ses_e6b36ee82ffe4oxtS6FVFInBto` → **BLOCKED**（阻断「以本版材料提交 [V]」） | `CP_V_EVIDENCE.md §七/§八` |

---

## 三、缺什么（逐项）+ 如何补齐 + 验收方式

| # | 缺口（GN-004 原文口径） | 补齐动作（可执行） | 验收方式 |
|---|---|---|---|
| **P0-1** | CP-V 判据含 F1 标签预算 + F5 呼吸阈值，材料承载的是 R9 瞬态设计，两项待裁值仍挂 `[V]` 在代码常量上 | **本材料 §四 / §五** 各给 2–4 个带具体数值的候选，并与代码现值逐项对账（只读） | 候选数 ≥2 且每项含「具体数值 + 与现值差异 + 改动面 + 验收断言」；现值行号可独立复核（§四.1 / §五.1） |
| **P1-1** | 第一轮 `L_LIVE.md` 的 `observed` 基于旧代码，`L2_LIVE.md:116` 明令不得沿用；本包曾以 `L_LIVE` 作现状 | **§七.1 两轮口径表**：现状一律以 `L2_LIVE` 为准；V1 改引 r9 件 `v1_result_r2_20261028_201302.json` | 表内每项标「轮次 / 代码身份 / 三值 / 引用行号」；`L_LIVE` 仅作历史引文，不作判据 |
| **P1-2** | 漏 live 直接阻断（共享桥 CPU 自旋）与归因时窗 | **§七.2** 登记：桥自旋观测值、PID、0 客户端仍 ~99%；归因时窗（证据早于 W7 修复 ⇒ 只能判「未验证」）；引 `f37 spec.md:169/170` | 三项齐：直接阻断现象 + 归因时窗措辞 + 诚实条款引用；不得把「未验证」写成「已消除」或「仍在」 |
| **P1-3** | `data-r9-node-kind` / `data-r9-turn-visibility` / `data-r9-error-boundary` 在产品代码中 0 处；8/11 样例以 node-kind 为主判别式 ⇒「可机判」只在纸面成立 | **§六 已实现 / 未实现清单 + 锚点差异表**（含本次只读复核计数）；每条给「补齐或改设计」二选一动作 | 双面（module12 / cherry）逐锚点计数可复算；未实现项不得写入「可机判已成立」的结论 |
| **P1-4** | `[V]` 时点后于实现（P-1/P-4 已落地），材料未声明追认性质 | **§六.3** 声明追认性质；**§九** SUP-R9-01~07 逐条标「候选未生效」 | 逐条状态列齐；已落地产物路径与实际文件对得上 |
| **P1-5** | 同帧替换 ≤16.7ms（`CP_V_DESIGN.md:265-269` / `CPV-S2.timing.sameFrameSwap.maxGapMs=16.7`）与探针 `--interval 0.075`（75ms）采样不相容 | **§八** 判「当前不可判定」+ 补齐动作 = 页内 rAF / MutationObserver 帧级采样（0 间隔帧或 ≤16.7ms） | 判据改写后须两跑制红先证（RED 期望 `AssertionError` + GREEN 通过），并注「非恒真」 |
| P2 | red 计数自相矛盾（`CP_V_REVISION.md:57` 41 vs `:97` 40；独立复算 41）；S11 DOM ghost=0 无区分力；「缺席类」判据依赖采样密度；seam 未逐例进包；`data-cluster-stat-preparing` 落点与设计不一致；V1「已达」与「observed」措辞不齐 | 统一以 **41** 为准并保留旧表述引文；其余逐条登记为 CP-V-Value 前待清（不改结论） | 计数口径单点；每条有处置去向 |

> **不修结论、不代签**：以上缺口在本材料中**如实登记**，不以「已覆盖」措辞掩盖；凡未闭合者一律计入 §十 三值。

---

## 四、F1 标签预算：候选（2–4）与代码现值对账

### 4.1 代码现值（只读核对，未改一行）

| 项 | 现值 | 行号 |
|---|---|---|
| 全量标签硬上限 | `LABEL_MAX_FULL = 24` | `modules/模块12_集群树可视化/src/domain/labelSolver.ts:22-23` |
| 全屏常驻目标硬上限 | `LABEL_MAX_FULLSCREEN = 8`（只留分支根 / 异常 / 选中 / hover；不允许 20+ 铺满） | `labelSolver.ts:24-28` |
| 全屏预算内缩 | `LABEL_INSET_TOP=64` / `LABEL_INSET_BOTTOM=56` | `labelSolver.ts:29-31` |
| 非全屏常驻上限 | `LABEL_MAX_PERSISTENT = 4`（hover / 选中强留） | `labelSolver.ts:32-33` |
| 预算硬上限 | `labelCapFor = min(24, max(8, round(24·√(area/1312000))))` ⇒ **cap ∈ [8,24]** | `labelSolver.ts:49-53` |
| 渲染期预算 | 非全屏 `target=0`；全屏 density `0.72`(count≤32)/`0.92`；`k<0.55 ⇒ ≤12`；`k>1.6 ⇒ cap+4（≤24）`；返回 `target ∈ [4,8]`、`cap ∈ [8,24]` | `labelSolver.ts:63-75` |
| 实机经验值 | 全屏**标签 7 个**（预算 8/14 口径）、紧凑面板常驻 **0** | `tasks.md:345`、`tasks.md:305` |

### 4.2 候选

| 候选 | 全屏 target 区间 | 非全屏 target | cap 区间 | 与现值差异（改动面） | 验收断言 |
|---|---|---|---|---|---|
| **A（= 现值，基线）** | `[4,8]`（硬上限 8） | `0`（hover/选中 ≤4） | `[8,24]`（`k>1.6` 时 +4 封顶 24） | **零改动** | `labelBudgetFor` 单测现有断言全绿；全屏 live 标签数 ≤8 且不重叠 |
| **B（更克制 · 收紧）** | `[3,6]`（硬上限 6） | `0`（hover/选中 ≤2） | `[8,16]` | 改 3 常量：`LABEL_MAX_FULLSCREEN 8→6`、`LABEL_MAX_PERSISTENT 4→2`、`LABEL_MAX_FULL 24→16`；并同步 `labelCapFor` 上限 | 全屏 N=12/50/200 三档标签数 ≤6 且标签两两不重叠；紧凑面板 0 常驻 |
| **C（规模化放宽 · 大 N 可读）** | `[6,12]`（硬上限 12） | `0`（hover/选中 ≤4） | `[8,32]` | 改 2 常量：`LABEL_MAX_FULLSCREEN 8→12`、`LABEL_MAX_FULL 24→32` | 全屏 N=200 时标签数 ∈[6,12]；不重叠判据与 F6 跟手基准（≤16.7ms）**同时**通过（放开标签不得放宽 F6） |
| **D（等比自适应 · 显式区间）** | `clamp(round(cap×0.72), 5, 10)` ⇒ **包络 [5,10]**（`cap∈[8,24]` 时可达 **≈[6,10]**） | `0`（hover/选中 ≤4） | `[8,24]`（不变） | 以显式 `[5,10]` 包络替代「`k<0.55 → ≤12` + `k>1.6 → +4`」两条经验规则（改 `labelBudgetFor` 逻辑，非仅常量） | 三档 k（0.4 / 1.0 / 2.0）× 三档 N（12/50/200）九格结果落表可复算；红先证：改前断言必须能红 |

> **对账结论**：代码现值 = **候选 A**；其余三候选均需改 `labelSolver.ts` 常量或逻辑，**本批一律不改**（只读核对）。**选择权在人类 [V]（CP-V-Value 内）**，本材料不代选。

---

## 五、F5 呼吸阈值：候选（2–4）与代码现值对账

### 5.1 代码现值（只读核对）

| 项 | 现值 | 行号 |
|---|---|---|
| 默认阈值 | `CLUSTER_ACTIVITY_DEFAULT_THRESHOLD = 1`（注释自述「暂定口径 / `[V]` 待裁」） | `clusterTree.ts:474-478` |
| 判定核 | `clusterActivity(stats, threshold=1) ⇒ active = stats.running >= threshold` | `clusterTree.ts:490-496` |
| 入口默认取用 | `ClusterTreeEntry({ threshold = CLUSTER_ACTIVITY_DEFAULT_THRESHOLD })` | `cherry-studio-v1.9/.../ClusterTreeTrigger.tsx:739` |
| 呼吸属性 | `data-cluster-tree-breathing={active ? 'true' : 'false'}`；`data-cluster-tree-trigger={active ? 'active' : 'idle'}` | 同文件 `:148-150` |
| 相关但**不驱动呼吸**的合成量 | `rootActive = rootTurnActive \|\| activity.running > 0`（用于根回合 meta） | 同文件 `:754` |

### 5.2 候选

| 候选 | 判定式 | 具体数值 | 与现值差异（改动面） | 验收断言 |
|---|---|---|---|---|
| **A（= 现值，基线）** | `running ≥ threshold` | `threshold = 1` | **零改动** | `clusterActivity` 单测（running=0→false / 1→true / 5→true）；browser：`active=false` 灰且 `breathing=false` |
| **B（集群语义 · 收紧）** | `running ≥ threshold` | `threshold = 2` | 改 1 常量 `1→2` | 单测：running=1→**false**、2→true；live 单子回合不呼吸、双子呼吸（观感，属 CP-V-Value） |
| **C（去抖 / 驻留）** | `running ≥ 1` + 进入驻留 **2000ms** / 退出驻留 **3000ms** | `threshold=1`；`ENTER_DWELL_MS=2000`；`EXIT_DWELL_MS=3000` | 新增驻留层（判定核仍为纯函数 `clusterActivity`，驻留放 Trigger effect，避免污染 I2 唯一源） | 假时钟单测：1.9s 不呼吸 / 2.1s 呼吸 / running 归零后 2.9s 仍呼吸 / 3.1s 停；器械自检（effect 确实触发） |
| **D（含根回合）** | `rootTurnActive \|\| running ≥ 1` | `threshold=0` 语义 + 根生成态 | 把 `:754` 已有的合成量接到 `:843` 的呼吸入口（**属行为扩大**） | 单测：仅根生成（running=0）→ 呼吸；仅子 running → 呼吸；两者皆无 → 不呼吸；browser 三态断言 |

> **对账结论**：代码现值 = **候选 A**（threshold 1）。B/C/D 均需改代码（常量 / effect / 合成接线），**本批一律不改**。**选择权在人类 [V]（CP-V-Value 内）**。

---

## 六、已实现 / 未实现清单 + 锚点差异（P1-3 / P1-4）

### 6.1 DOM 锚点双面复核（2026-11-01 只读 grep 计数）

| 锚点 | `modules/模块12_集群树可视化/src` | `cherry-studio-v1.9/src/renderer/src` | 判定 |
|---|---|---|---|
| `data-r9-node-kind` | **1**（唯一命中 = `src/__tests__/intentGhosts.r9.test.ts:393` 的 `not.toContain(...)` 负向断言 ⇒ 生产 **0**） | 0 | **未实现（生产）** |
| `data-r9-turn-visibility` | 0 | 0 | **未实现** |
| `data-r9-error-boundary` | 0 | 0 | **未实现**（该选择器永不匹配 ⇒ 恒真判据，D-B5-1 同类） |
| `REAL_FADE_IN` / 淡入（`REAL_FADE_IN_MS=120`、首帧 opacity ≥0.6） | **0**（`REAL_FADE_IN` / `realFadeIn` / `fadeIn` 三个键在 `modules/模块12_集群树可视化/src` 全树 **0 命中**） | 0（cherry 的 `fade-in` 2 命中为 `SelectionToolbar` 无关 CSS） | **未实现**（W0 放行条件 4 点名项；`CP_V_SAMPLES.json` S2 `timing.realFadeIn` + red R4 因此同为**纸面判据**） |
| `data-cluster-stat-preparing` | 0（module12） | **5**（cherry） | **落点与设计不一致**（设计写底栏，实际在 cherry 侧） |
| `data-r9-pending-intents` | 1（`view/ClusterTreeCanvas.tsx:1144`） | 1 | 已实现 |
| `data-r9-ghost-visibility` | 8 | 0 | 已实现（module12 侧） |
| `data-r9-root-phase` | 1 | 4 | 已实现 |
| `data-r9-entry-chip` | 0 | 3 | 已实现（cherry 侧） |
| `data-r9-ghost` | 48 | 15 | 已实现 |

> **结论**：`CP_V_DESIGN.md §8.1` 的锚点期望**部分只在纸面成立**。凡以未实现锚点为主判别式的样例（GN-004 统计 8/11），当下**不可机判**。补齐动作二选一：① 实现锚点（P-4 范围，须另批、须红先证）；② 改用现存锚点（`data-r9-ghost` / `data-r9-pending-intents` / `data-r9-ghost-visibility`）改写判别式。**本批不改代码、不改设计文件。**

### 6.2 已实现（P-1 / P-4 落地物，2026-11-01 逐路径 `Test-Path` 复核）

- `modules/模块12_集群树可视化/src/view/ClusterIntentGhost.tsx`（ghost 呈现组件）
- `modules/模块12_集群树可视化/src/view/intentGhosts.ts`（ghost 纯函数层；`GHOST_REVEAL_DELAY_MS=150` / `GHOST_MIN_DWELL_MS=220` / `GHOST_TIMEOUT_MS=3000`，见 `:17,19,21`）——**注意：在 `view/` 而非 `domain/`**
- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:144-153`（相位/呼吸属性段）
- `modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx`——ghost 接入点：`:35`（type import）/ `:87`（props `intentGhosts?`）/ `:146`（解构）/ **`:314`（`intentGhosts={intentGhosts}` 实际传入）**
  > 更正（GN-004 B-2）：本材料初版曾写 `:289`，实测该行无 ghost 内容；`Panel:289` 是其他段落。以本条为准。

> **更正（GN-004 B-1）**：本材料初版曾把 `intentGhosts.ts` 记为 `src/domain/intentGhosts.ts`（该路径 `Test-Path=False`）。实际位置 = `src/view/intentGhosts.ts`；`CP_V_DESIGN.md:355` 的「domain 不 import view」分层口径不与本条冲突（该文件本就属 view 层）。

### 6.3 追认性质声明（P1-4）

`[V]` 的**时点后于实现**：P-1（intent ghost）/ P-4（入口 chip 与锚点）已在 R9 批次落地，本 CP-V 拆分材料对其作 **追认性质** 登记——即：人类 [V] 若批准，其效果是**追认既有实现 + 选定 F1/F5 数值**，而不是「先裁后做」。此项**不改变**任何已落地代码，也不构成对已落地实现的合规判定。

---

## 七、两轮 live 口径（P1-1）与 live 直接阻断（P1-2）

### 7.1 两轮口径表（现状一律以 L2_LIVE 为准）

| 轮次 | 文件 / 代码身份 | V1 | V2a | V2b | V3 | V4 | 可否作现状 |
|---|---|---|---|---|---|---|---|
| 第一轮 | `test_reports/f27/r9/live/L_LIVE.md`（2026-10-28 03:30，dev-14 单窗口，**旧代码**） | observed（器械级） | observed（n=1，P50/P95=null） | 部分 observed（seam 注入） | 当前不可判定 | 部分 observed | **不得沿用**（`L2_LIVE.md:116` 明令） |
| **r9 轮（现状）** | `test_reports/f27/r9/live/L2_LIVE.md`（r9 代码） | **重取：`v1_result_r2_20261028_201302.json`**（`L2_LIVE.md:61`） | **未执行**（`L2_LIVE.md:110`） | **未执行**（`:111`） | **未执行**（`:112`） | **未执行**（`:113-114`） | **是** |

> **诚实边界**：V2a/V2b/V3/V4 在 r9 轮的**三值 = 未执行 ⇒ 当前不可判定**；第一轮的 `observed` 一律降级为历史引文，**不得作绿**、**不得作默认通过**。

### 7.2 live 直接阻断：共享桥 CPU 自旋 + 归因时窗（P1-2）

| 项 | 事实 | 引用 |
|---|---|---|
| 直接阻断现象 | 共享桥 8770（**PID 32028**，guard 35144）healthz 200 但 **CPU 持续 ~99%**；0 客户端仍自旋 | `L2_LIVE.md:101`、`:65-78`（96.9 → 100.0 → 103.0 → 停 dev 后 99.9 → 30s 后 99.9 → 5min 后 99.9） |
| 后果 | **V2a 批量 / V2b 六例 / V3 / V4 全部未执行**——live 被闸门中止，不是探针失败 | `L2_LIVE.md:106-116` |
| 归因时窗 | 该自旋证据（2026-10-28）**早于 W7 修复**；修复后**未复测** ⇒ 只能判「**未验证**」，**不能判「已消除」也不能判「仍在」** | `L2_LIVE.md:69-88`；`test_reports/f37/hsg/ui-redesign/audit/architecture_r9.md:16,84-91` |
| 规则门（B7 稳定门） | 五项同时满足才允许 R9 恢复 L2-LIVE；**SI 证据不能替代共享 8770 单窗口** | `f37-b7-reconcile-overhaul/spec.md:169` |
| 诚实条款 | B7 已验证部分 / 排队门不归因 / 上游最近接口 / 可证伪 | `f37-b7-reconcile-overhaul/spec.md:170` |

> **B7 共享面现状 = 0/5 可判「五项同时通过」**（逐项：①单趟<2s 共享无证据；②第二趟 append=0 共享无证据；③受控回合 CPU 峰值 43.7% > 30% 且无 5min 回落采样、且跑在旧构建；④0 客户端 CPU<1% 共享修复后无证据；⑤healthz 200 通过字面但 RC-2 假就绪未修）。详见 `CP_V_EVIDENCE.md §四`（该节口径有效，仅需叠加本节「直接阻断 + 归因时窗」）。

---

## 八、16.7ms 同帧判据与 75ms 采样的不相容（P1-5）

| 项 | 内容 |
|---|---|
| 判据侧 | `CP_V_DESIGN.md:265-269`：相邻两次 rAF 采样 `(ghost=1, real=0) → (ghost=0, real=1)`，间隔 **≤ 16.7ms**（= `CPV-S2.timing.sameFrameSwap.maxGapMs=16.7`） |
| 采样侧 | live 探针 `--interval 0.075`（**75ms**），见 `L_LIVE.md:78` 附近口径 |
| 结论 | **当前不可判定**（采样粒度 75ms > 判据 16.7ms，绿/红都无法区分「同帧」与「跨 4–5 帧」） |
| 补齐动作 | 改为**页内帧级采样**：在 `ClusterTreeCanvas` 宿主页注入 `requestAnimationFrame` 环 + `MutationObserver`（同页内、非 CDP 轮询），记录 `(ghost, real)` 每帧快照；判据改写为「存在相邻两帧 (1,0)→(0,1)，中间无 (1,1) 帧」 |
| 验收方式 | 两跑制：RED = 人为插入 60ms ghost/real 共存 → 期望断言失败；GREEN = 正常路径通过；并在判据旁注明「非恒真 / 帧级采样」 |

---

## 九、SUP-R9-01~08 状态（P1-4 / P2）

| 条目 | 内容 | 状态（本次登记） |
|---|---|---|
| SUP-R9-01 | 根 preparing 参数（变体 A：呼吸 ×1.30 + 文案 + elapsed，**无外环弧**） | **候选 · 未生效**（`CP_V_ERRATA.md:94,98-103`） |
| SUP-R9-02 | 根 preparing 外环虚线（变体 B） | **已否决 / 作废**（`:105-109`） |
| SUP-R9-03 | ghost 呈现参数（opacity **0.35 固定**，虚线 1.2s，噪声 ≤2px，scale 0.98） | **候选 · 未生效**（`:111-116`） |
| SUP-R9-04 | ghost 非立方体语义（overlay，不进 VM / registry / Dexie / 终端事实 / 标签预算） | **候选 · 未生效**（`:118-123`） |
| SUP-R9-05 | ghost → real 过渡时序（reveal 150 / dwell 220 / timeout 3000 / 同帧移除 + 淡入 120） | **候选 · 未生效**（`:125-130`） |
| SUP-R9-06 | 跨回合 usage 实例语义（`nodeId=childSessionId`；`instanceId` 不当 nodeId） | **候选 · 未生效**（`:132-137`） |
| SUP-R9-07 | DOM 锚点与 HUD 非桶字段 | **候选 · 未生效**（`:139-144`）；且 §6.1 已复核部分锚点**产品未实现** |
| SUP-R9-08 | 根相位 `generating` 的**宿主定义**（`data-r9-root-phase` 的机判输入） | **候选 · 未生效**（`CP_V_ERRATA.md:192`；**GN-004 S-4 补登**——S1/S10 样例的根相位机判依赖该定义，缺登记则「可机判」缺一输入） |

> **「候选未生效」= 不得写入冻结目录、不得作为既有契约引用**；`CP_V_ERRATA.md §五` 标题与 `§七:173` 已有同义表述，本表做**逐条显式化**，不改原文。

---

## 十、三值判定（本批）

| 门 | 三值 | 依据 |
|---|---|---|
| **CP-V-Design**（设计合规门） | **未闭合** | 材料完整性：F1/F5 候选已给（§四/§五）+ 现值对账可复核；P1-1~P1-5 逐项已登记可执行补齐动作（§三）。**「可达可判阈值」≠「已闭合」**：三处隔离缺口仍在——① §6.1 四处产品未实现（三锚点 + fade-in，可机判只在纸面）；② §八 帧级判据未改写（当前不可判定）；③ §九 SUP-R9-01~08 仍「候选未生效」。 |
| **CP-V-Value**（价值/体验门） | **未闭合**（**前置未满足**） | 前置① **B7 桥稳定门 = 共享面 0/5**（`f37 spec.md:169`，SI 不可替代）；前置② **r9 轮 V2a/V2b/V3/V4 全未执行**（`L2_LIVE.md:106-114`）；前置③ 人类 [V] 未取得。**三条均非本批可解**。 |

> **CP-V 整体 = 未闭合**（= 两门任一未闭合）。**本材料不宣称任何门通过。**

### 10.1 若判「可判」的理由（CP-V-Design）

1. F1/F5 的**数值裁决输入**已首次齐备：每门 ≥2 候选、带具体数值、带与现值差异与验收断言（§四.2 / §五.2）。
2. **代码现值可独立复核**：`clusterTree.ts:474-478,490-496`、`labelSolver.ts:22-33,49-53,63-75`、`ClusterTreeTrigger.tsx:148-150,739,754`（只读）。
3. 剩余缺口均为**已知的、带动作的隔离项**（实现缺口 / 采样口径 / 候选状态），不是「材料缺失或互相矛盾」——可由 GN-004 在材料层判定，不必等 live。

### 10.2 待人类确认的范围项（不代裁）

| # | 项 | 现状 | 需人类确认什么 |
|---|---|---|---|
| R-1 | F1 `[V]` 的**待裁范围**：`spec.md:72` 原文三项（无图例 / 状态语法 / 标签预算）vs 本材料候选区只覆盖「标签预算」 | 本材料**未擅自收窄**，已在 §1.1 显式登记为待确认项 | ① 确认「无图例 + 状态语法」已由 V10.3 冻结覆盖、无需复裁；或 ② 要求把状态语法也列入候选区（本材料当前不覆盖） |
| R-2 | **CP-V-Design 是否吸收 P-1/P-4 实现缺口**（锚点实现 / 帧级判据改写 / SUP 生效是否算 Design 门内的闭合条件） | 未定；`checklist.md` 缺口表按「属 CP-V-Design 未闭合」登记 | 选择 ① Design 门吸收这些实现缺口（则 Design 闭合须等另批实现）或 ② Design 门只管材料与数值、实现缺口另立门/另登记 |

> 两项均属**价值/范围判断**，本材料只给选项，不代为决定。

---

## 十一、GN-004 送审回填

| 项 | 值 |
|---|---|
| 是否送审 | **已送审**（CP-V-Design 判定 = 已达可判阈值，见 §10.1；仅在自身委派范围内拉起 **1 次**，不重拉） |
| subagent_type | `GN-004` |
| description | f27 CP-V-Design 材料独立审查 |
| actual agent id（task 工具返回，逐字） | **`ses_e68d29ee2ffeYjgQ09LCcxAcMD`** |
| source | task 工具返回结果 `task id` 字段 |
| 送审范围 | 本材料 + `test_reports/f27/r9/cp_v/{CP_V_DESIGN.md,CP_V_SAMPLES.json,CP_V_ERRATA.md,CP_V_REVISION.md}` + 拆分后四锚（`.trae/specs/f27-agent-cluster-tree/{spec,topology,tasks,checklist}.md`） |
| 结论 | **阻断（BLOCKED）** —— 阻断对象 = 「以本版材料作为 CP-V-Design 的送审/接续母本」；**不判定设计内容无效**，不宣称 CP-V / CP-V-Design / CP-V-Value 任一通过 |
| 第二落点 | `.trae/documents/20261101_模块12_CPV拆分.md §4.4` |
| 状态 | **阻断结论在案；4 项阻断已就地修正，待复审（本叶不重拉、不自签复审通过）** |

### 11.1 GN-004 阻断项与处置（逐条）

> **纪律**：**不修结论、不代签**。以下「处置」= 就地修正文本/记录，**不改变阻断结论**；复审须由上级或后续叶另行拉起。

| # | 阻断项（GN-004 原文要点） | 处置 | 状态 |
|---|---|---|---|
| **B-1** | 「已实现清单」把 `intentGhosts.ts` 指为 `src/domain/`，实测 `Test-Path=False`；实际在 `src/view/intentGhosts.ts` | §6.2 已改为 `src/view/intentGhosts.ts` 并附 `Test-Path` 复核与 B-1 更正说明 | **已就地修正** |
| **B-2** | `ClusterTreePanel.tsx:289` 无 ghost 内容；实际接入在 `:314`（另有 `:35/:87/:146`） | §6.2 已改为 `:314` + 列出全部接入点 + B-2 更正说明 | **已就地修正** |
| **B-3** | 变更档曾预写「已经 GN-004 警示放行、缺 S-1~S-4 修正」，而当时 §4.4 为「待执行」，且 `S-1~S-4` 全仓无定义 ⇒ 以记录冒充核验（GN-004 引用位置 `:153`） | 变更档 §4.4 **按真实结论回填**（阻断 + 真实 `task_id`）；§4.5 (2) 的预写措辞**已删除**（改为「未闭合 · GN-004 阻断结论在案 · 阻断项已就地修正待复审」） | **已就地修正** |
| **B-4** | `note.md:201` 声称「GN-004 已拉起 1 次」，当时无任何 `task_id` ⇒ 违反 rules-7 `POST_TASK_ID_GATE` | `note.md` 该行已改为逐字登记真实 `task_id` = `ses_e68d29ee2ffeYjgQ09LCcxAcMD` + 结论 = 阻断 | **已就地修正** |

### 11.2 须修项（S-1~S-4）与观察项（O-1~O-3）

| # | 项 | 处置 | 状态 |
|---|---|---|---|
| **S-1** | §6.1 漏 `fade-in` / `REAL_FADE_IN`（W0 放行条件 4 点名项） | §6.1 已补行：`REAL_FADE_IN` / `realFadeIn` / `fadeIn` 在 module12 `src` 全树 **0 命中** ⇒ 产品未实现；S2 `timing.realFadeIn` + red R4 标「纸面判据」 | **已就地修正** |
| **S-2** | 把 F1 `[V]` 静默收窄为「标签预算」，与 `spec.md:72` 三项不一致 | §1.1 已改为「**不得擅自收窄**」+ 显式登记为待人类确认项（§10.2 R-1）；本材料候选区只覆盖数值项，不代裁范围 | **已就地修正（范围裁决仍待人类）** |
| **S-3** | `topology.md` 门位图缺「CP-V-Design 缺口补齐批」节点与对应回退点 | `topology.md` 2026-11-01 小节已补该节点（含 ①②③ 三缺口）+ 新增 1 条对应回退点（回退点表共 6 条），与 `checklist.md` 缺口表对齐 | **已就地修正** |
| **S-4** | 材料 §九 与 checklist 缺口表只列 SUP-R9-01~07，漏 `SUP-R9-08`（`CP_V_ERRATA.md:192`，根相位 `generating` 宿主定义） | §九 已补 SUP-R9-08 行；`checklist.md` 缺口表同步补 | **已就地修正** |
| **O-1** | 候选 D 写 `⇒[5,10]` 易被读成可达集 | §4.2 已改为「包络 [5,10]（可达 ≈[6,10]）」 | 已改 |
| **O-2** | 「12 帧」与全包 46 帧口径易混 | §二 已改为「12 个 intent/cancel 帧；全包共 46 帧」 | 已改 |
| **O-3** | §四 表格为「替换」而非纯追加 | `checklist.md` 已披露 + 逐字引文 + 可回退；`spec.md §十三` 已明写「§四 表格行为替换（非纯追加）」 | 已改 |

> **诚实边界**：以上修正**未经第二次 GN-004 复审**（本叶 brief 只允许拉起 1 次）。因此 **GN-004 最新结论仍为「阻断」**，材料当前状态 = 「阻断项已就地修正，**待复审**」，**不得**表述为「阻断已解除」或「已警示放行」。

> **GN-004 同样指出的须人类裁定项**：S-2（`[V]` 范围）与 O-3（Design 门是否吸收实现缺口）= 本材料 §10.2 R-1 / R-2，**本叶不代裁**。

> **GN-004 未独立验证项（其自述）**：运行态全未取（B7 0/5、桥自旋、V1 绿、V2a~V4 未执行均据文本）；未运行任何测试；未核 L2_LIVE 所指 JSON 内容；未核 `test_reports/f37/w7/**`；未核 SUP 条目实际落地状态；未做 f27 四锚全量 T1 审查。

---

## 十二、三段交接

- **(1) 工程过程**：读 f27 四锚（spec §四 / checklist §四 / tasks §一 BV / topology §八 WP-C brief / note §三）→ 读批#2 裁决 #3 → 读 W0 证据包 + GN-004 阻断发现（P0-1 / P1-1~P1-5 / P2 / 放行条件）→ 读四件 cp_v 材料（DESIGN / SAMPLES / ERRATA / REVISION）→ 只读核对产品代码现值与锚点计数（module12 / cherry 双面）→ 写本材料（F1/F5 各 4 候选 + 现值对账 + 缺口逐项动作）→ 判定两门三值 → 送 GN-004（`ses_e68d29ee2ffeYjgQ09LCcxAcMD`）→ 按阻断项就地修正（B-1~B-4 / S-1~S-4 / O-1~O-3）→ 回填本节。
- **(2) 交接状态**：**CP-V-Design = 未闭合**（材料已达可判阈值；GN-004 结论 = **阻断**，4 项阻断已就地修正、**待复审**）；**CP-V-Value = 未闭合（前置未满足，B7 共享 0/5 + live 未重取 + 人类 [V] 未取）**；**CP-V 整体 = 未闭合**。
- **(3) 最终结果**：产出 = 本材料 + 变更档 `.trae/documents/20261101_模块12_CPV拆分.md` + 四锚 append-only 追加（原 CP-V 行与已闭合结论均以引文保留，无静默改写）。**未改产品代码 / 未跑 live / 未动共享面 / 未代签 [V] / 未宣称任何门通过。**
