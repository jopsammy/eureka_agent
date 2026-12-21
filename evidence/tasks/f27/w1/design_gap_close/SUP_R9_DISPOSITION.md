# f27 · SUP-R9-01~08 定态表（CP-V-Design ③ · 2026-11-02）

> **授权**：人类 2026-11-02 **D3 = R-2=①**：「SUP-R9-01~08 正式生效或作废」= CP-V-Design 闭合条件（`.trae/documents/20261102_模块0_S5W1第二批待裁说明.md:16,149-188`）。
> **依据纪律**：逐条按「`CP_V_ERRATA.md` 行号 + 代码是否已实现 + 设计是否仍需」裁定；**不得批量宣称生效**；**无代码支撑的一律「作废」或「待实现→Design 未闭合」**。
> **本表不代签**：不宣称 CP-V-Design 闭合；不代签人类 [V]；不改 `CP_V_ERRATA.md` 原文（候选状态原样保留，本表为**裁定层**）。

---

## 一、8 行定态

| # | 条目（ERRATA 行） | 内容摘要 | 代码支撑（生产） | 设计是否仍需 | **裁定** |
|---|---|---|---|---|---|
| 1 | **SUP-R9-01**（`:98-103`）根 preparing 参数（变体 A） | 呼吸振幅 ×1.30；文案「准备中」/「准备上下文」/「建立工作区」；真实 elapsed；无外环弧 | **有**：`rootPhase.ts:43-52`（「准备中」）；`ClusterTreeTrigger.tsx:117-127`（phase 文案）；`ClusterTreeHudTopBar.tsx:111-121`（turn start/duration/work，既有 elapsed）<br>**无**：振幅 ×1.30 / 节点副文案（全树 0 命中） | 文案与相位需要；振幅与副文案**非 F1/F5 判据所需** | **部分生效（文案 + elapsed 生效；呼吸未验证/未实现）**：文案「准备中」/phase 文案 + 既有 elapsed **生效**；**振幅 ×1.30 与节点副文案作废**（无代码支撑、不影响 CP-V 判据）；**呼吸未验证/未实现**——preparing 期无 running 子节点 ⇒ `clusterActivity(running)` 返回 `active=false`（`ClusterTreeTrigger.tsx:736`），`data-cluster-tree-breathing={active}`（`:150`）为 `false`，且 `:160` 走 `active ? <RunningPulse> : <IdleDot>` ⇒ **`IdleDot` 不呼吸**。`CP_V_DESIGN.md:138` 原文引文：「呼吸：**沿用 F5 唯一源 `clusterActivity`，本样张不改阈值、不改呼吸规则**；根 preparing 不计入 running，因此 chip 可能「有文案变化但不呼吸」——这是允许的（F5 语义未被改写）」 |
| 2 | **SUP-R9-02**（`:105-109`）根 preparing 外环虚线（变体 B） | 新增外环虚线 0.9 圈/s | **无**（O-5 已否决） | 否（外弧只归 running/settling） | **作废**（维持 ERRATA 原判；复活须重新登记 G-2 + GN-004 + 人类 [V]） |
| 3 | **SUP-R9-03**（`:111-116`）ghost 呈现参数 | opacity 0.35 固定；虚线流动 1.2s；噪声 ≤2px；scale 0.98；无高光/呼吸；reduced-motion 静态 | **有**：`ClusterIntentGhost.tsx:142`（0.35）/ `:143`（scale .98）/ `:169-173`（dash 1.2s）/ `:175-177`（reduced-motion）；无高光/呼吸（Cube 仅 requested 态） | **是**（瞬态层视觉参数） | **正式生效**（噪声 ≤2px 为上界；实现无噪声 ⇒ 0 ≤2px，满足） |
| 4 | **SUP-R9-04**（`:118-123`）ghost 非立方体语义 | 不进 VM/registry/SUBAGENT block/Dexie/terminalFacts；不占 label budget；不可点击；pendingIntents 独立 | **有**：`intentGhosts.ts:380-390`（mountedGhosts/pending 独立）；`ClusterTreeCanvas.tsx:1142-1155`（GhostLayer 在节点层之外）/ `:146,151-156`（pointer-events none）/ `:1160-1170`（label 只吃 vm/points） | **是**（保证不是第 10 态） | **正式生效** |
| 5 | **SUP-R9-05**（`:125-130`）ghost→real 过渡时序 | reveal 150 / dwell 220 / timeout 3000 / 淡出 120；替换=ghost 同帧移除 + real 淡入 120（首帧 ≥0.6）；reduced-motion 0ms | **有**：`intentGhosts.ts:17-23`（常量）/ `:289-296`（替换立即删）/ `:327-334`（cancel 驻留）/ `:361-369`（timeout）/ `:354-358`（120ms 淡出）；`ClusterIntentGhost.tsx:145`（removing 120ms transition）<br>**无**：真实节点淡入 120ms / 首帧 ≥0.6（全树 0 `REAL_FADE_IN`；实际为 `clusterGrowIn` 700ms，`ClusterTreeCanvas.tsx:1197-1202,1507-1509`，svg 0% `opacity:0`） | **是**（O-2 禁视觉空洞） | **部分生效**：ghost 时序 5 项**生效**；**真实节点淡入 120ms = 待实现 → CP-V-Design 未闭合（单点阻塞）**。不擅自作废（作废即等于接受现 700ms grow 的首帧空洞，属价值/设计取舍，须 GN-004/人类裁） |
| 6 | **SUP-R9-06**（`:132-137`）跨回合 usage 实例语义 | `nodeId=childSessionId`；`instanceId=reuse:<origin>:<child>` 不当 nodeId；planUsageInstances 产出；归档按 instanceId 分组、按 childSessionId 比较 | **有**：`usageInstances.ts:117-118,195`；`ClusterTreeCanvas.tsx:216`（node id=session id）/ `:242-247`（instance/usage attrs）；`archiveGrouping.ts:5-28`；`turnArchive.ts:197-247` | **是**（身份/归档唯一口径） | **正式生效** |
| 7 | **SUP-R9-07**（`:139-144`）DOM 锚点与 HUD 非桶字段 | root-phase / entry-chip / entry-phase / ghost / ghost-visibility / pending-intents / intent-key / intent-child-kernel / node-kind / session-id / instance-id / turn-visibility / usage-count / stat-preparing | **有**：`ClusterTreePanel.tsx:289`、`ClusterTreeTrigger.tsx:144,152-154,425`、`ClusterIntentGhost.tsx:99-103`、`ClusterTreeCanvas.tsx:216,242-247,1144`<br>**无**：`node-kind`（0；仅测试负向断言）/ `turn-visibility`（0）/ `error-boundary`（0） | 已实现锚点仍需要；三项未实现锚点**不再需要**（V2 已改结构/场景/错误代理） | **正式生效（收敛版）**：已实现锚点生效；**`data-r9-node-kind` / `data-r9-turn-visibility` / `data-r9-error-boundary` 作废**；`data-cluster-stat-preparing` 落点**更正为入口触发层**（`ClusterTreeTrigger.tsx:425`，非底栏） |
| 8 | **SUP-R9-08**（`:192-202`）根相位 `generating` 宿主定义 | `generating = rootTurnActive \|\| currentTurnRunningChildCount>0 \|\| pendingIntents>0` | **有**：`ClusterTreeTrigger.tsx:799-800`（逐项对应）；`rootPhase.ts:35-39`（三值派生） | **是**（S1/S9/S10 根相位机判输入） | **正式生效** |

---

## 二、计数（逐条，不批量）

| 裁定 | 条目 | 数量 |
|---|---|---:|
| **正式生效**（含收敛版） | SUP-R9-03、04、06、07、08 | **5** |
| **部分生效** | SUP-R9-01（文案 + elapsed 生效；呼吸未验证/未实现）、SUP-R9-05（ghost 时序生效；真实节点淡入未实现） | **2** |
| **作废** | SUP-R9-02（+ 01/07 的未实现子项、07 的三项锚点） | **1**（主条）+ 子项 |
| 合计 | — | **8** |

> **「正式生效（收敛版）」的含义**：该条目的**已实现部分**成为设计契约；**未实现子项明确作废**，不再作为后续验收输入。不是「整条生效」的模糊表述。
> **「部分生效」的含义**：条目内**已实现子项生效、未实现子项保留为待实现**（不作废），因此该条目**仍贡献 Design 未闭合子项**。SUP-R9-01 的未清子项 = **呼吸**；SUP-R9-05 的未清子项 = **真实节点淡入 120ms / 首帧 opacity ≥0.6**。

---

## 三、对 CP-V-Design 三项闭合条件的影响

| 条件 | 本表贡献 | 三值 |
|---|---|---|
| ① 锚点实现 / 判别式改写 | SUP-R9-07 的三项未实现锚点**作废**，V2 不再依赖；`stat-preparing` 落点更正 | **清**（见 `DISCRIMINATOR_MAP.md`） |
| ② 帧级判据改写 | SUP-R9-05 的 ghost 时序常量（150/220/3000/120）与 120ms removing 由帧级判据覆盖；**P0-1 五项判据（gapMs 上限 / 样本下限 / P95 高抖动 / S2-C15 opacity / S5 no_removing）已实装并红先证** | **部分清（离线）**（见 `frame_probe_design.md` + `RED_FIRST.md`；运行态未执行） |
| ③ SUP-R9-01~08 定态 | 8 条已逐条裁定；**≥2 子项未清：SUP-R9-01 呼吸未验证/未实现 + SUP-R9-05 淡入未实现** | **未清（≥2 子项）** |

> **因此 CP-V-Design 仍为未闭合**（D3 要求三项全清 + GN-004 复审）。本表**不宣称闭合**。

---

## 四、剩余缺口与下一步

1. **剩余实现缺口（≥2 子项，不再写「唯一」）**：
   - **③-a SUP-R9-01 呼吸**：preparing 期 chip `active=false` ⇒ `IdleDot` 不呼吸（证据见 §一 第 1 行）；是否实现 preparing 呼吸或正式接受「不呼吸」需 GN-004/人类裁。
   - **③-b SUP-R9-05 淡入**：真实节点淡入 120ms / 首帧 opacity ≥0.6 未实现（现 700ms `clusterGrowIn`，首帧 0）。
   - 另：**② 判据补齐（5 项）已在 2026-11-02 复审修正批实装并红先证通过（离线）**，但 DOM/FRAME **运行态仍未执行**，不并入上述「实现缺口」。
   - 可选路径 A：在 module12 `src/view/**` 实现最小淡入/呼吸（另批、变更档 + 红先证 + 改前/改后 hash）；
   - 可选路径 B：由 GN-004 / 人类裁定「以现 700ms grow 替代 120ms fade」/「接受 preparing 不呼吸」并**正式作废**对应子项（属设计取舍，不由本叶代裁）。
2. 路径确定后 → CP-V-Design 送 GN-004 复审（`ses_e68d29ee2ffeYjgQ09LCcxAcMD` 阻断结论仍待复审；本叶不拉起、不自签）。
3. 复审通过前，CP-V-Design / CP-V-Value / CP-V 整体**均保持未闭合**。

---

## 五、复算

```powershell
# 锚点存在性
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\run_probe.py"
# 逐条代码支撑（只读）
Select-String -Path "D:\eureka_agent\modules\模块12_集群树可视化\src\view\ClusterIntentGhost.tsx" -Pattern "opacity|scale|1.2s|reduced-motion"
Select-String -Path "D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeTrigger.tsx" -Pattern "generatingForPhase|data-r9-entry-phase|data-cluster-stat-preparing"
```

---

## 六、2026-11-02 r3 实现批更新（append-only；保留原表述）

> 授权：人类 2026-11-02 裁 **S1 = 两项残余都实现（不作废）**。本表 §一/§二 的原始裁定**原样保留**（不静默改写）；本节为状态推进登记。
> 证据：`test_reports/f27/w1/design_gap_close/r3/`；变更档 `.trae/documents/20261102_模块12_CPV呼吸与淡入实现.md`。

| # | 条目 | 原表述引文（保留） | r3 新状态 |
|---|---|---|---|
| 1 | **SUP-R9-01** | 「**部分生效（文案 + elapsed 生效；呼吸未验证/未实现）**：…**呼吸未验证/未实现**——preparing 期无 running 子节点 ⇒ `clusterActivity(running)` 返回 `active=false`…⇒ **`IdleDot` 不呼吸**」 | **已实现（待 live 验证）**：新增 `deriveEntryBreathing(active, phase) = active \|\| phase==='preparing'`（`rootPhase.ts:63`）；`ClusterTreeTrigger` 以派生值输出 `data-cluster-tree-breathing` + `data-r9-entry-breathing`，preparing 期以既有全局 `animation-pulse` 呼吸；`clusterActivity` 零改动。离线证据：`r3/GREEN_run.log`（分支矩阵）。**待 live**：chip 真实 DOM/视觉呼吸 |
| 5 | **SUP-R9-05** | 「**部分生效**：ghost 时序 5 项**生效**；**真实节点淡入 120ms = 待实现 → CP-V-Design 未闭合（单点阻塞）**…实际为 `clusterGrowIn` 700ms…svg 0% `opacity:0`」 | **已实现（待 live 验证）**：`REAL_FADE_IN_MS=120` / 首帧 `0.6`；`clusterFadeIn` + `120ms` 动画（`ClusterTreeCanvas.tsx:123/1206/1515`）。离线证据：computed animation=`120ms`、keyframes 0%=`0.6`。**待 live**：S2-C15 替换后前 2 帧逐帧 opacity |

### 更新后计数（逐条，不批量）

| 裁定 | 条目 | 数量 |
|---|---|---:|
| 正式生效（含收敛版） | SUP-R9-03、04、06、07、08 | 5 |
| 已实现（待 live 验证） | SUP-R9-01（呼吸）、SUP-R9-05（真节点淡入 120ms / 首帧 ≥0.6） | 2 |
| 作废 | SUP-R9-02（+ 01/07 的未实现子项、07 的三项锚点） | 1 |
| 合计 | — | 8 |

> **本节不宣称 CP-V-Design 闭合**：③ 的「实现」子项已清，但闭合仍要求 **GN-004 复审 + live 证据**（S2-C15 逐帧、chip 呼吸 DOM）；本表不代签 [V]、不改 `CP_V_ERRATA.md` / `CP_V_SAMPLES_V2.json` 原文。

---

## 七、2026-11-02 r3b 复审修正批（append-only；保留原文）

> **输入**：GN-004 r3 复审 `ses_e6324fa5cffe5A63rQt3Oo0jzk`（警示放行）P1-1 指出 ③-01 实现与冻结设计正本冲突。
> **本表不代裁、不改设计正本**；冲突全文与选择题 → `r3b/DESIGN_CONFLICT_GATE.md`。

| # | 条目 | 原表述引文（保留） | r3b 登记状态 |
|---|---|---|---|
| 1 | **SUP-R9-01** | §一 第 1 行：「**部分生效（文案 + elapsed 生效；呼吸未验证/未实现）**…」；§六 第 1 行：「**已实现（待 live 验证）**：新增 `deriveEntryBreathing(active, phase) = active \|\| phase==='preparing'`…」 | **实现面 = 入口 chip（按人类 S1 授权实现）**；**与 `CP_V_DESIGN.md:138` / `CP_V_ERRATA.md:88` 的冻结表述冲突**——正本原文为「沿用 F5 唯一源 `clusterActivity`…chip 可能『有文案变化但不呼吸』——这是允许的」/「入口呼吸仍唯一由 `clusterActivity` 决定」；而 `SUP-R9-01` 自身作用域逐字为「**根节点呈现**」、取值为「**呼吸振幅 ×1.30**」。**待人类裁定是否修订设计正本**（A：根立方体振幅 / B：入口 chip 呼吸）。 |

### 7.1 本批 add-only 解耦（不预设裁决结果）

- 既有锚 `data-cluster-tree-breathing` **恢复 `= active`**（`ClusterTreeTrigger.tsx:163`），满足 `CP_V_DESIGN.md:438 §8.1`「add-only」；
- preparing 呼吸**只**由 add-only 新锚 `data-r9-entry-breathing` 承载（`:167`）；
- 视觉分支（preparing `animation-pulse`）保留，**视觉与既有锚语义解耦**。

> 无论最终裁 A 还是 B，**既有锚点语义均不再被改写**；剩余差异只在「preparing 入口 chip 是否应呼吸」的设计语义本身。

---

## 八、2026-11-02 r4 人类裁定 A 落地（append-only；保留 r3/r3b 原文引文）

> **人类裁定**：r3b `DESIGN_CONFLICT_GATE.md` 的 A/B 选择题 → **解释 A**：③-01 原义 = **根立方体 preparing 呼吸**；r3/r3b 的入口 chip 呼吸属实现面错误，须回滚。
> **变更档**：`.trae/documents/20261102_模块12_CPV根立方体呼吸修正.md`；**证据**：`test_reports/f27/w1/design_gap_close/r4/`。
> **设计正本未改**：`CP_V_ERRATA.md` / `CP_V_DESIGN.md` / `CP_V_REVISION.md` 一字未动。

| # | 条目 | 原表述引文（保留，不静默改写） | r4 新状态 |
|---|---|---|---|
| 1 | **SUP-R9-01** | §一 第 1 行：「**部分生效（文案 + elapsed 生效；呼吸未验证/未实现）**：…**呼吸未验证/未实现**——preparing 期无 running 子节点 ⇒ `clusterActivity(running)` 返回 `active=false`…⇒ **`IdleDot` 不呼吸**」<br>§六 第 1 行：「**已实现（待 live 验证）**：新增 `deriveEntryBreathing(active, phase) = active \|\| phase==='preparing'`…」<br>§七 第 1 行：「**实现面 = 入口 chip（按人类 S1 授权实现）**；**与 `CP_V_DESIGN.md:138` / `CP_V_ERRATA.md:88` 的冻结表述冲突**…」 | **已实现：根立方体振幅 ×1.30（r4）；chip 维持仅 `clusterActivity`**。<br>根立方体：`CubeNode.tsx:216`（`rootPreparing`）/ `:283`（`data-r9-root-breathing`）/ `:474-479`（`g4RootBreathe`：`scale(1.026)` = 0.02×1.30）/ `:649-654`（仅复用既有 `.iso-right`，3.2s ease-in-out infinite，无外环弧）。<br>chip 回滚：`ClusterTreeTrigger.tsx:155` `data-cluster-tree-breathing={active}`；`data-r9-entry-breathing` / `animation-pulse` 分支已删除；`deriveEntryBreathing` 标 `@deprecated`（无消费者）。<br>离线证据：`r4/GREEN_run.log`（3/3）、`r4/SELFCHECK_R4.md`。**待 live**：根立方体真实视觉呼吸。 |

### 更新后计数（逐条，不批量）

| 裁定 | 条目 | 数量 |
|---|---|---:|
| 正式生效（含收敛版） | SUP-R9-03、04、06、07、08 | 5 |
| 已实现（待 live 验证） | SUP-R9-01（根立方体振幅 ×1.30，r4）、SUP-R9-05（真节点淡入 120ms / 首帧 ≥0.6） | 2 |
| 作废 | SUP-R9-02（+ 01/07 的未实现子项、07 的三项锚点） | 1 |
| 合计 | — | 8 |

> **本节不宣称 CP-V-Design 闭合**：③ 的实现子项已落地，但闭合仍要求 **GN-004 r4 复审 + live 证据**；本表不代签 [V]、不改设计正本原文。
> **保留原文**：r3 的 chip 实现与 r3b 的「实现面 = 入口 chip / 待人类裁」表述**原样保留在本节上方**（§六、§七），本节只追加裁定结果。

---

## 九、2026-11-03 r4b 呼吸机制作废与更正（append-only；保留 r4 原文引文）

> **输入**：GN-004 r4 复审 `ses_e62f4246dffe3644p2Mt4Gkh7c` = 警示放行，P1-1 / P1-2 必须修。
> **变更档**：`.trae/documents/20261102_模块12_CPV根呼吸口径修正.md`；**证据**：`test_reports/f27/w1/design_gap_close/r4b/`。
> **设计正本未改**：`CP_V_ERRATA.md` / `CP_V_DESIGN.md` / `CP_V_REVISION.md` 一字未动。

### 9.1 r4 原文引文（作废，不静默删除）

```ts
/**
 * CP-V ③-01 / SUP-R9-01（r4 变体 A）：根 preparing 呼吸。
 * 振幅算式：running 基准 `scale(1.02) − scale(1.00) = 0.02`；×1.30 = 0.026 ⇒ `scale(1.026)`。
 */
const g4RootBreathe = keyframes`
  0%, 100% { transform: scale(1) }
  50% { transform: scale(1.026) }
`
```

```css
&[data-r9-root-breathing='1'][data-iso-state='running'] .iso-right,
&[data-r9-root-breathing='1'] .iso-right {
  transform-box: fill-box;
  transform-origin: center;
  animation: ${g4RootBreathe} 3.2s ease-in-out infinite;
}
```

### 9.2 作废原因

1. **机制**：新增了第二种 `scale` 呼吸通道并覆盖既有 running 的 `fill-opacity` 呼吸；`CP_V_ERRATA.md:102` 要求「**只复用既有 running 呼吸参数**」。
2. **基准**：0.02 取自 `g4SettleIn`（一次性 `iteration-count: 1` 沉降），不是 running 循环呼吸；running 呼吸振幅 = `1 − 0.92 = 0.08`。
3. **oracle**：测试以 1.02/0.026 为基准，与源码事实脱钩。

### 9.3 r4b 更正态

| 项 | r4b |
|---|---|
| 通道 | 既有 `fill-opacity` |
| 振幅 | `0.08 × 1.30 = 0.104`；低位 `1 − 0.104 = 0.896` |
| 规则 | preparing 规则仅 `animation`（删 `transform-box` / `transform-origin` / `scale`） |
| 既有 running `g4BreatheRight` | **原样保留、未删未改**（`CubeNode.tsx:469-472` / `:647-649`） |
| 锚 | `data-r9-root-breathing="1"` 保留（add-only，仅根 + preparing） |
| 回归 | module12 15 files / 213 tests + tsc rc=0 + cherry 10 files / 80 tests（2 files 当前不可判定） |

### 9.4 更新后计数（逐条，不批量）

| 裁定 | 条目 | 数量 |
|---|---|---:|
| 正式生效（含收敛版） | SUP-R9-03、04、06、07、08 | 5 |
| 已实现（待 live 验证） | SUP-R9-01（根立方体，**r4b fill-opacity ×1.30**）、SUP-R9-05（真节点淡入 120ms / 首帧 ≥0.6） | 2 |
| 作废 | SUP-R9-02（+ 01/07 的未实现子项、07 的三项锚点） | 1 |
| 合计 | — | 8 |

> **本节不宣称 CP-V-Design 闭合**：③ 的实现子项已落地且机制已更正，但闭合仍要求 **GN-004 r4b 复审 + live 证据**；本表不代签 [V]、不改设计正本原文。
> **保留原文**：`§八` 的 r4 表述（含 `scale(1.026)` / `0.02×1.30`）**原样保留在上方**，本节只追加作废与更正结果。

---

## 十、2026-11-03 live 定态推进（append-only；保留 §一/§六/§七/§八/§九 原文）

> **依据**：`test_reports/f27/w1/live/SUMMARY.md`（四案 live 绿）+ 本轮 GN-004 收口复审 `ses_e5e5de775ffeUS6PZTbnwJ1Dsk`（警示放行）最小修正清单第 2 项。
> **性质**：把 §九 仍标「待 live」的两条子项推进为**正式生效**；**不宣称 CP-V-Design 闭合**（闭合另受材料层 / GN-004 落账 / Gate D 约束）。

| # | 条目 | §九 原表述（保留引文） | §十 新状态 | live 证据 |
|---|---|---|---|---|
| 1 | **SUP-R9-01** | 「**已实现（待 live 验证）**：根立方体，**r4b fill-opacity ×1.30**…」 | **正式生效** | `live/SUMMARY.md` ①：1408/1408 preparing 帧命中 `[data-r9-root-breathing="1"]`；computed `3.2s ease-in-out infinite`；CSSOM `0.896↔1`；非 preparing 命中 0。①′ 仅根子项有源码强证据 `CubeNode.tsx:217`（`root === true` 结构门）+ `:284`（仅 `rootPreparing` 输出锚）；非根共存未在 live 行使（弱口径，如实保留） |
| 2 | **SUP-R9-05** | 「**已实现（待 live 验证）**：…**待 live**：S2-C15 替换后前 2 帧逐帧 opacity」 | **正式生效**（淡入子项） | `live/SUMMARY.md` ④：首帧 0.6 / 次帧 0.6；ramp 0.6→1.0 证明动画在跑；判据取下界（采样帧） |

### 更新后计数（逐条，不批量）

| 裁定 | 条目 | 数量 |
|---|---|---:|
| **正式生效**（含收敛版 + live 定态） | SUP-R9-01、03、04、05、06、07、08 | **7** |
| 作废 | SUP-R9-02（+ 01/07 的未实现子项、07 的三项锚点） | **1** |
| 部分生效 / 待 live | — | **0** |
| 合计 | — | **8** |

> **仍不宣称 CP-V-Design 闭合**：③ 的 8 条已全部定态（7 生效 / 1 作废）；但 CP-V-Design 闭合还要求 Gate D 口径确认、GN-004 落账、①′ 弱口径处置（材料层已在 `test_reports/f27/closeout_package.md §2.2` 出证）。本表只完成 D3 ③ 的定态，不代签 [V]、不改设计正本。
