---
支线: F19 — 委派状态与子会话生命周期
文档: spec（三件套之一·计划锚点）
独立 note: 本目录 `note.md`（唯一进度源）
change-id: f19-delegation-state-lifecycle
创建: 2026-10-05
状态: **已闭合（2026-10-07 人类终裁「批准闭合」）**（Task 0~11 执行面全闭合 + GN-004 八道全警示放行 + craft 批2 通道审查〔值得更新 18/18〕；闭合时挂起项 = P2c〔待 s0601 + 授权〕/ craft H4〔待批准〕/ 呈裁项；见 §十/§十一；主控 task `converge-s45-render-alignment` 下）
上游: F16（送显帧真值/人类输入模拟为渲染类判据验证前置）；f14-session-abstraction（E51-c/E39-E40/H4/SB5 证据承接）；f8-delegation-presentation（呈现前序）
上游主控: `.trae/specs/converge-s45-render-alignment/spec.md`
机械活测 API: `d:/eureka_agent/deepseekapi.md`
写面: `cherry-studio-v1.9/src/renderer/src/**` + `cherry-studio-v1.9/src/main/services/agents/**`（`public/**` 零擅动）
---

# F19 — 委派状态与子会话生命周期 —— spec（深化版）

> **状态块**：**已闭合（2026-10-07 人类终裁「批准闭合」）**——Task 0~11 执行面全闭合 + GN-004 八道全警示放行 + craft 批2 通道审查〔值得更新 18/18〕；挂起项 = ① P2c（待 s0601 + 授权）② craft 批2 H4（待批准）③ 呈裁项（登记级）。
> **一句话**：修复委派条目的**状态语义**与**子会话（子视图）生命周期**——消除"**假失败 / 滞留 / 重复渲染 / 空会话**"，收束为**一次会话呈现正确性跃迁**。
> **独立 note**：本支线进度/交接/台账一律写本目录 [note.md](file:///d:/eureka_agent/.trae/specs/f19-delegation-state-lifecycle/note.md)（唯一进度源）。
> **定位与前置**：完整 spec 规划支线任务（非降级产物；主控 §二.五），规格深度达「可直接作为某系统/agent 的唯一行动依据」；渲染类判据以 F16 为验证前置门（**F16 已就绪 2026-10-05**，判据已全部取得真值证据）。

---

## 〇、路径基准与元数据

### 0.1 路径基准（本文件全篇 file:line 短名 → 全路径）

| 短名 | 全路径 |
|---|---|
| `EurekaAgentService.ts` | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` |
| `ChildSessionCoordinator.ts` | `cherry-studio-v1.9/src/main/services/agents/services/channels/ChildSessionCoordinator.ts` |
| `subagentCallbacks.ts` | `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts` |
| `subagentState.ts` | `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts` |
| `SubagentBlock.tsx` | `cherry-studio-v1.9/src/renderer/src/pages/home/Messages/Blocks/SubagentBlock.tsx` |
| `AgentChat.tsx` | `cherry-studio-v1.9/src/renderer/src/pages/agents/AgentChat.tsx` |
| `AgentSessionMessages.tsx` | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx` |
| `messageThunk.ts` | `cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts` |
| `newMessage.ts` | `cherry-studio-v1.9/src/renderer/src/store/newMessage.ts` |
| `AgentMessageDataSource.ts` | `cherry-studio-v1.9/src/renderer/src/services/db/AgentMessageDataSource.ts` |
| `create.ts` | `cherry-studio-v1.9/src/renderer/src/utils/messageUtils/create.ts` |

> 承前证据（只读）：`d:/eureka_agent/.trae/documents/f14-session-abstraction/evidence/SB5/00_SB5_E39E40_execution_report.md`、`d:/eureka_agent/.trae/documents/f14-session-abstraction/evidence/H4_gate/01_收口核对报告.md`、`d:/eureka_agent/.trae/documents/f14-session-abstraction/note/00_支线总纲与进度.md`。

### 0.2 元数据

| 项 | 值 |
|---|---|
| 发端 | 人类 2026-10-04 活测反馈：「所有委派显示『委派失败』」「滞留『正在委派』」「进 subagent 中断 + 显示两次会话」「主线程结束后多一个空会话」 |
| 上游依据（只读） | 主控 spec §1.3 委派相关四条；F16 spec §二（送显帧真值/人类模拟/渲染成功探针/机测可信度判据/对抗用例集）；`f14` SB5/H4 证据 |
| 为什么归本支线 | 四类症状同属「委派条目状态词表 + 子会话生命周期」一域：状态语义错（E1/E3）、状态收敛缺（E2）、子会话生命周期错（E4/E5） |
| 写面 | 见 frontmatter；`public/**` 零擅动 |
| 本文件性质 | 支线计划锚点（不含执行过程；过程/证据落同目录 `note.md` 与 `.trae/documents/`） |

---

## 一、依赖 F16 与二次规划协议

- **结论**：F19 显式依赖 F16（渲染类判据验证前置门；E51 教训「机测闭合 ≠ 人类所见」）。二次规划已于 2026-10-05 触发（F16 人类终审批准闭合）；P-1~P-8 补齐路径全部就位、随 Task 2~5 执行落地；「渲染类判据未取得 F16 真值证据前不得以机测顶替」纪律已全程守持（对账见 checklist §零/§七）。
- **全文（1.1 依赖声明 / 1.2 二次规划触发条件与触发登记 / 1.3 待补内容清单 P-1~P-8 与补齐登记 / 1.4 F16 未就绪执行纪律）** → 归档 12 §A2。

---

## 二、现状与已确立事实（据实·file:line）

| # | 事实 | 来源（file:line） |
|---|---|---|
| 1 | backfill 差集回填**无条件 `restored:true`**（注释明示系 E51-c 三批 C22 红证的有意设计） | `EurekaAgentService.ts:3578-3582` |
| 2 | 渲染层 restored 帧据 `event.restored===true` 派生 `status: FAILED` + decision，并落库（fail-loud，不冒充成功） | `subagentCallbacks.ts:166-173`、`:197-199` |
| 3 | 历史委派恒无 finish 可自愈 ⇒ **永久 FAILED**；重连/冷启动重跑 backfill 蔓延 | 同 1+2 推论（复现见 §四 E1） |
| 4 | finish 帧经 per-invoke SSE，回合结束即丢（代码自述） | `AgentChat.tsx:116-121` |
| 5 | 自愈反查只覆盖治理提交、不覆盖 task 类子会话（`!result.ok \|\| !result.status` 直接 return） | `AgentChat.tsx:132-139` |
| 6 | relay 路径投递点未打 restored 标；fresh WRITING 残块逃逸 T1/T2 清理 | `EurekaAgentService.ts:2768-2784`；`AgentChat.tsx:179-240` |
| 7 | 渲染层非 done/failed **一律显示"委派中"**（`isWriting = !isDone && !isFailed`） | `SubagentBlock.tsx:61-63` |
| 8 | 状态词表三源不一致：`mapMadokaStatus` 不收裸 `succeeded`/`failed`（另收 `running`/`awaiting_human`）；主进程同收 `succeeded/execution_succeeded`；协调器七态 | `subagentState.ts:271-286`；`EurekaAgentService.ts:2815-2822`；`ChildSessionCoordinator.ts:19-21` |
| 9 | 主/子视图不同 key ⇒ 进入子视图主视图卸载；卸载时若仍有开流则 `complete()` + `exchangeGuard.markComplete` | `AgentChat.tsx:472-481`；`AgentSessionMessages.tsx:299-311` |
| 10 | 子视图首挂载 `didInitialSyncRef` 归零 ⇒ 无条件核快照重拉；thunk 有"同签名幂等跳过"但受条件限制，未跳过则 `messagesReceived` REPLACE | `AgentSessionMessages.tsx:143-172`；`messageThunk.ts:1138-1189`（`:1157-1173` 幂等跳过）；`newMessage.ts:143-159` |
| 11 | `setupChannelStream` 新活动开头先建 assistant（注释明示系为消息顺序保证） | `messageThunk.ts:2263-2280` |
| 12 | 委派块双渲染源：策略 A 块级去重（循环内 `existingBlockIds`）+ 目标 message 按 `blockIdsByMessage` 附加；策略 B `keptLocal` 消息级按 roundMessageId 去重；block id 仅在 `isUpcProjectionEnabled() && childSessionId` 时为确定性键 | `AgentMessageDataSource.ts:290-338`、`:347-376`；`create.ts:334-363` |
| 13 | 核自主回合无 user 消息先行 ⇒ start 类帧复位守卫开新流；空泡抑制仅组级 | `AgentSessionMessages.tsx:262-274`、`:335-359` |
| 14 | SB5 自登记「重挂载未彻底消除」 | `documents/f14-session-abstraction/evidence/SB5/00_SB5_E39E40_execution_report.md:100` |
| 15 | H4 明示「父 topic 不新增空 assistant」**逐字实测未见、未能核验** | `documents/f14-session-abstraction/evidence/H4_gate/01_收口核对报告.md:126/139`；`documents/f14-session-abstraction/note/00_支线总纲与进度.md:102` |

> **未验证项（Task 0.1 须复核，未复核前不得据以闭合）**：
> - N-1：事实 12 的「块级未去重」口径——代码中策略 A 循环内存在 `existingBlockIds` 去重（`:312-315`），"同 block id 挂两条 message"是否源于 `blockIdsByMessage` 把块附到非 `block.messageId` 的 target message，**当前未能核验**，Task 0.1 复核后回填结论。
> - N-2：事实 6 的「fresh 残块逃逸 T1/T2」中，T2 的 G1 守护（`firstSeen - createdMs < grace` ⇒ 不误清 live）与"已死但 `createdAt≈首见` 的 fresh 残块"之间是否存在漏网（live 块与死块在这一判据下不可区分），**当前未能核验**，Task 0.1 复核。
> - 除上表所列 file:line 外，本 spec 不扩展任何新事实；凡未列出处者，状态标「未验证」。

**结论**：委派"假失败/滞留"根因在**状态语义与收敛链路**（E1/E2/E3）；"重复渲染/空会话"根因在**子会话视图生命周期**（E4/E5）。核态与渲染态割裂形态与主控 C2/C3 一致——**核态干净，坏在「核态 → 渲染投影/呈现」这一公里**。

---

## 三、范围与 E 项（概览）

| E | 名称 | 一句话定位 | 交付判据（顶层） |
|---|---|---|---|
| **E1** | 委派失败误显修复 | backfill 无条件 `restored:true` ⇒ 渲染 restored 帧诞生即 FAILED；历史委派永久 FAILED。修正须以 **E51-c 回归约束** 为前提 | 核 `succeeded` ⇒ 不显示失败；重放/历史委派以**显式第三态**呈现；fresh 残块收口回归评估落盘且通过 |
| **E2** | 滞留「正在委派」收敛 | finish 帧丢 + 自愈不覆盖 task 类 + relay 未打标 + 渲染层"非 done/failed 即委派中"四子因叠加 | 无"**已完成却滞留正在委派**" |
| **E3** | 状态词表三源统一 + id 空间归一 | 渲染词表 / 主进程口径 / 协调器七态三源不一致；行 id ↔ 核 id 跨空间 | **三处口径一致**（词表 + id 空间），均有红先证用例 |
| **E4** | 子会话视图重复渲染消除 | 主/子视图 key 不同 ⇒ 卸载收口；首挂载无条件 REPLACE；`setupChannelStream` 另建 assistant；委派块双渲染源 | 进入子视图不再"**中断 + 重放两遍**"；同一委派块**仅渲染一次** |
| **E5** | 空白会话消除 | `setupChannelStream` 先建空 assistant；核自主回合各开新流；抑制仅组级 | **逐字实测**父 topic 不新增空 assistant；抑制升级为**消息级** |
| **E6+** | 渐进深化项（开放） | 随每轮刺探新增（占位）：状态与子会话生命周期的其他收敛缺口 | 由 note 逐轮明细并回写本表 |

---

## 四、逐 E 深化（核心）

> 每项统一给出：**根因链（file:line，标注"病灶/设计约束"）→ 可独立验证判据 → 红先证路径 → 闭环判据 → 易翻车点**。
> 凡标「F16 真值」的判据，F16 未就绪时状态为「当前不可判定」。

### E1 —— 委派失败误显修复

#### E1.1 根因链（三环，区分病灶与设计约束）

1. **投递环（设计约束，非病灶）**：backfill 差集回填**无条件** `restored:true`（`EurekaAgentService.ts:3578-3582`）。注释明示系 **E51-c 三批（C22 红证）有意设计**：本投递点产出的 `subagent-start` = "非本 turn 实时 spawn 凭证"的历史补呈现；其工程目的是把**历史/回灌的 fresh 残块锁在投递缝显式结算**，避免残块滞留 WRITING 或被冒充成功。
2. **渲染投影环（病灶）**：渲染层据 `event.restored===true` 派生 `restoredOverrides = { status: FAILED, decision: '状态对账：历史会话重放（非本回合实时委派），已显式结算为未判定' }`（`subagentCallbacks.ts:166-173`），并落 Dexie（`:197-199`）。**病灶 = 以 `FAILED` 作为"未判定"的载体**——把"历史重放"与"真失败"混为一态，且无法与核态 `succeeded` 区分。
3. **自愈环（放大）**：历史委派恒无 finish 帧可自愈，故 restored→FAILED 为**终态且持久**（回灌取回同态，`:162-165` 注释"不复发"），永久 FAILED。

#### E1.2 E51-c 回归约束（关键·不得直接反转）

> **红线**：`restored:true` 与 `subagentCallbacks.ts` 的 fail-loud 语义均为 E51-c 有意设计。**修正不得直接反转/删除它们**，而须以「**fresh 残块收口回归评估**」为前提。回归评估产出物 = 约束清单（落 `.trae/documents/YYYYMMDD_模块0_E1委派误显与E51c回归.md`，命名遵 `rules-6`）：

```yaml
E51c_regression_constraints:
  C1_fresh残块必收口: 本 turn 投递缝产生、无终态的 WRITING 块仍必须被显式收口为终态（T1/T2 或 restored 链），不得回到永久 WRITING
  C2_fail_loud保留: restored 帧不得冒充成功（不得映射 DONE）；"未判定"必须显式化
  C3_落库幂等: restored 终态块经 persistSubagentBlockCreated 落 Dexie 后，下次回灌取回同一显式态不复发
  C4_核态优先: 一旦核反查得终态（succeeded/failed），显式第三态必须被真实终态覆盖，不锁死
  C5_收敛不放宽: "核 succeeded ⇒ 不显示失败"成立，且不因新增第三态而放宽任何既有收敛判据
```

**修正方向（设计约束，非实现细节）**：**保留** `restored` 标记与 fail-loud 语义，把渲染投影层的 restored → **显式第三态**（`历史重放/未判定`，视觉与语义均区别于 `FAILED` 与"委派中"），并接核态对账（C4）；第三态须入 E3 词表（否则被 `coerceLegacyState` 降级 unknown）。

#### E1.3 可独立验证判据

| 判据 | 内容 | 数据类型 | F16 依赖 |
|---|---|---|---|
| **V1.1 反例绿** | 构造"核态 succeeded 的历史委派"，主/子视图渲染**不出现 FAILED**；重启回灌后仍不出现 FAILED | 状态字段 + 上屏 | **F16 真值（已就绪）**：上屏 = `e3_render_probes.py` 渲染成功探针判定块状态词上屏 + `e1_tracing_frames.py` 送显帧序列佐证；机测 = `f19_case1_false_failure.py` |
| **V1.2 第三态存在** | 历史重放且核态不可达时，显示**区别于 FAILED 与"委派中"**的显式"未判定/历史重放"态，人类可辨认 | 状态字段 + 上屏 | **F16 真值（已就绪）**：上屏 = `e3_onscreen_criterion.py` 判定第三态文案上屏（区别于 FAILED/委派中词表） |
| **V1.3 E51-c 回归绿** | fresh 残块（无终态）仍被显式收口为终态（T1/T2 或 restored 链），不滞留 WRITING | 状态字段 + 落库 | 不依赖（逻辑层可机测） |
| **V1.4 幂等绿** | restored 块落库后回灌，取回同态、不复发 | 落库/回灌 | 不依赖 |
| **V1.5 核态覆盖绿** | 反查得 `succeeded`/`failed` 后，第三态被真实终态覆盖（C4） | 状态字段 | 不依赖 |

#### E1.4 红先证路径

| 步骤 | 动作 | 期望 |
|---|---|---|
| **R1 先红** | 造历史委派（核态 `succeeded`），当前实现下渲染显示 FAILED | **红**（复现脚本 + 卡片状态/送显帧证据） |
| **R2 消融回红** | 把修正回退（恢复无条件 `restored:true` + FAILED 映射） | V1.1 **变红** ⇒ 证明判据承重 |
| **R3 E51-c 消融回红** | 在修正版上临时关闭"fresh 残块收口"路径 | V1.3 **变红** ⇒ 证明修正未破坏 E51-c |
| **R4 覆盖回红** | 关闭核态对账（C4） | V1.5 **变红** ⇒ 证明第三态不锁死 |

#### E1.5 闭环判据

V1.1~V1.5 全绿 **且** E51-c 回归评估落盘（C1~C5 逐条通过）**且** R1~R4 消融回红记录齐全 **且** 渲染类判据经 F16 复核（P-2/P-6）。

#### E1.6 易翻车点

- **翻车1（禁止）**：直接反转 `restored:true`（删标记/改 false）⇒ fresh 残块回 WRITING 滞留，破坏 E51-c 三批。
- **翻车2（禁止）**：把 restored 改映射为 DONE（冒充成功）⇒ 违反 C2 fail-loud。
- **翻车3**：新增第三态但未接核态对账 ⇒ 历史委派永久停留"未判定"，是另一种滞留。
- **翻车4**：只改渲染层不改落库/回灌 ⇒ 重启后 FAILED 复发（C3 未覆盖）。
- **翻车5**：机测绿当人眼绿（E51 教训）⇒ 必须 F16 送显帧真值。
- **翻车6**：第三态未入 E3 词表 ⇒ 被 `coerceLegacyState` 降级 `unknown`。

---

### E2 —— 滞留「正在委派」收敛

#### E2.1 根因链（四子因叠加）

| 子因 | file:line | 性质 |
|---|---|---|
| ① finish 帧经 per-invoke SSE，回合结束发布会丢 | `AgentChat.tsx:116-121`（自述） | 病灶（task 类委派块可永久 WRITING） |
| ② 自愈反查不覆盖 task 类（`getGovernanceChildStatus` 未命中直接 return） | `AgentChat.tsx:132-139` | 病灶 |
| ③ relay 路径投递点未打 restored 标（本 turn 实时 spawn，未打标本身正确）；fresh WRITING 残块逃逸 T1/T2 | `EurekaAgentService.ts:2768-2784`；`AgentChat.tsx:179-240`（T1 30min 阈值 / T2 首见晚于 createdAt 超 `RESTORE_GRACE_MS`，G1 守护不误清 live） | 病灶（收口面缺口，见 N-2） |
| ④ 渲染层非 done/failed 一律"委派中" | `SubagentBlock.tsx:61-63` | 病灶（呈现层，与 E1 第三态同文件） |

#### E2.2 可独立验证判据

| 判据 | 内容 | 数据类型 | F16 依赖 |
|---|---|---|---|
| **V2.1 无滞留** | 核态已终态（succeeded/failed）的委派，渲染**不显示"委派中"** | 状态字段 + 上屏 | **F16 真值（已就绪）**：上屏 = `e3_render_probes.py` 判定"委派中"文案**不**上屏；机测 = `f19_case2_stuck_delegating.py`（窗口常量按 F16 finish 帧时延标定后启用） |
| **V2.2 task 类覆盖** | task 类子会话（无治理提交）经自愈/反查可收口 | 逻辑 | 不依赖 |
| **V2.3 relay 路径纳入清理且不误清 live** | fresh WRITING 残块经 T1/T2 或等价路径收口；**长跑 live 块（G1 守护）不误清** | 逻辑 + 落库 | 不依赖 |
| **V2.4 渲染判定健壮** | `SubagentBlock` 状态判定不再"非 done/failed 即委派中"——区分第三态/未知与"活跃委派中" | 状态字段 + 上屏 | **F16 真值（已就绪）**：上屏 = `e3_onscreen_criterion.py` 三态词表区分判定 |

#### E2.3 红先证路径

- **R1**：构造「回合结束后 finish 帧丢失」，当前渲染永久"委派中" ⇒ **红**。
- **R2（消融）**：关闭自愈对 task 类的覆盖 ⇒ V2.2 回到红。
- **R3（误清回归）**：在修正版上喂"挂载即在场的长跑 live 块" ⇒ V2.3 的 G1 守护须仍绿（**不得误清**）。

#### E2.4 闭环判据

V2.1~V2.4 全绿 + R1~R3 记录齐全 + 渲染类经 F16 复核（P-3）。

#### E2.5 易翻车点

- T2 阈值过激 ⇒ 误清长跑 live 块（破坏 G1 守护）。
- 自愈反查频繁 ⇒ 反激（须受 F-N GetHistory 次数约束类测试约束）。
- 子因④渲染判定与 E1 第三态**同触 `SubagentBlock.tsx`** ⇒ 文件级串行（E1 先定第三态语义）。

---

### E3 —— 状态词表三源统一 + id 空间归一（**支线基线，先行**）

#### E3.1 根因链

| 源 | file:line | 现状 |
|---|---|---|
| A 渲染层注册表 | `subagentState.ts:271-286` | `mapMadokaStatus` 只收 `running`/`awaiting_human`/`execution_succeeded`/`execution_failed`；**裸 `succeeded`/`failed` → default → null**（丢弃） |
| B 主进程桥 | `EurekaAgentService.ts:2815-2822` | 反查同时收 `succeeded` 与 `execution_succeeded`（`failed`/`execution_failed`） |
| C 协调器 | `ChildSessionCoordinator.ts:19-21` | 七态 `idle/opening/running/stopping/succeeded/failed/unknown` |
| id 空间 | 主控 §1.1（32 条 `unauthorized_parent_claim` 跨空间误报）；`kernelSessionId` 映射 | 核 id `ses_…` vs 行/会话 id `session_…`，跨空间比较恒不等 |

#### E3.2 可独立验证判据

| 判据 | 内容 | 数据类型 | F16 依赖 |
|---|---|---|---|
| **V3.1 词表一致** | 同一核态字符串经三源映射得一致语义态；建立映射表并红证三源分歧点 | 单测 | 不依赖 |
| **V3.2 裸值覆盖** | 对裸 `succeeded`/`failed` 有显式归一（当前 default→null ⇒ 红） | 单测 | 不依赖 |
| **V3.3 id 空间归一** | 行 id ↔ 核 id 经 `kernelSessionId` 唯一映射，跨空间比较零误报、真越权仍检出 | 单测 | 不依赖 |
| **V3.4 第三态入词表** | E1 第三态进入词表，`coerceLegacyState`（`subagentState.ts:289-292`）不降级 unknown | 单测 | 不依赖 |

#### E3.3 红先证路径

- **R1**：单测直接喂裸 `succeeded` ⇒ 当前 `mapMadokaStatus` 返回 null ⇒ **红**；修正后绿。
- **R2**：构造跨空间 id 对（`ses_…` vs `session_…`）⇒ 当前判"越权" ⇒ **红**；修正后零误报。
- **R3**：喂第三态字符串 ⇒ 修正前 `coerceLegacyState`→unknown ⇒ **红**。

#### E3.4 闭环判据

V3.1~V3.4 全绿 + 三源映射表落盘 + R1~R3 记录齐全。

#### E3.5 易翻车点

- E3 是 E1/E2 的**基线**（词表 + id 空间），必须先行，否则 E1/E2 判据无稳定口径。
- 与 **F16 E6** 同根因（id 空间归一）：F16 修 blackbox 检出器，本支线修渲染/主进程投影；**须共享同一 `kernelSessionId` 映射约定并登记协调**，避免重复劳动与二次不一致。
- 词表新增第三态若与 f8 呈现契约冲突 ⇒ 需评估（不触 `public/**`，但呈现语义需登记）。

---

### E4 —— 子会话视图重复渲染消除

#### E4.1 根因链

| 环 | file:line | 性质 |
|---|---|---|
| ① 主/子视图不同 key ⇒ 进入子视图主视图卸载；卸载若仍有开流则 `complete()` + `exchangeGuard.markComplete` | `AgentChat.tsx:472-481`；`AgentSessionMessages.tsx:299-311` | 病灶（可能中断主视图流 / 呈现"中断"假象） |
| ② 子视图首挂载 `didInitialSyncRef` 归零 ⇒ 无条件核快照重拉；未命中幂等跳过则 `messagesReceived` REPLACE | `AgentSessionMessages.tsx:143-172`；`messageThunk.ts:1138-1189`（`:1157-1173` 同签名幂等跳过）；`newMessage.ts:143-159` | 病灶（重放/REPLACE） |
| ③ `setupChannelStream` 新活动开头另建 assistant | `messageThunk.ts:2263-2280` | 病灶（与快照/重放叠加生重复 assistant） |
| ④ 委派块双渲染源：策略 A 块级去重（循环内 `existingBlockIds`）+ `blockIdsByMessage` 附加；策略 B `keptLocal` 消息级去重；block id 仅在 UPC+childSessionId 时确定 | `AgentMessageDataSource.ts:290-338`、`:347-376`；`create.ts:334-363` | 病灶（跨源去重缺口，见 N-1） |

#### E4.2 可独立验证判据

| 判据 | 内容 | 数据类型 | F16 依赖 |
|---|---|---|---|
| **V4.1 不中断** | 进入子视图不中断主视图流（或明确设计为"切会话"且不呈现"中断"假象） | 行为 + 上屏 | **F16 真值（已就绪）**：人类路径 = `e2_pw_replay_subview_enter_return.py`（playwright 进出子视图）；上屏 = `e1_tracing_frames.py` 送显帧序列无断档 |
| **V4.2 不重放两遍** | 进入子视图不出现同一内容重放两遍（以 SB5 自登记为回归基线） | 行为 + 上屏 | **F16 真值（已就绪）**：同 V4.1 + `e5_case_duplicate.py` 对抗用例；机测 = `f19_case3_duplicate_render.py` |
| **V4.3 同块仅一次** | 同一 block id 在任一视图仅渲染一次（跨策略 A/B 去重） | 数据层 + 上屏 | **F16 真值（已就绪）**：数据层等值判据（`f19_case3` 机测）+ 上屏 DOM 锚点计数 = 1（e3 探针） |
| **V4.4 幂等/确定性** | 同签名快照 REPLACE 为 no-op；身份确定时 block id 稳定；confirmed-empty 仍可 REPLACE 收敛 | 单测 | 不依赖 |

#### E4.3 红先证路径

- **R1**：以 SB5 证据为基线，构造"进入子视图"脚本 ⇒ 当前出现中断 + 重放两遍 ⇒ **红**；修正后绿。
- **R2（消融）**：恢复首挂载无条件 REPLACE ⇒ 重放两遍复发 ⇒ 红。
- **R3（confirmed-empty 回归）**：喂 confirmed-empty 快照 ⇒ V4.4 须仍能 REPLACE 收敛（**不得为去重牺牲空收敛**）。

#### E4.4 闭环判据

V4.1~V4.4 全绿 + SB5 回归基线绿 + R1~R3 记录齐全 + 渲染类经 F16 复核（P-4）。

#### E4.5 易翻车点

- 与 **F21** 同触渲染层（`AgentChat.tsx`/`AgentSessionMessages.tsx`）⇒ **文件级串行**（人类并发指挥时）。
- 幂等跳过（`isSameSnapshot`）在 confirmed-empty 场景必须仍能 REPLACE 收敛（`messageThunk.ts:1160` 注释语义）——不得为去重牺牲空收敛。
- 卸载收口（f14 SB5/E40）是**有意设计**（防孤立迟到帧重建流），修正不得简单移除，须折中：仅真实卸载会话时收口，切换视图不清主会话流。
- N-1 未核验前，block 级去重缺口定位不成立；Task 0.1 复核后回填。

---

### E5 —— 空白会话消除

#### E5.1 根因链

| 环 | file:line | 性质 |
|---|---|---|
| ① `setupChannelStream` 新活动开头先建 assistant（注释明示为消息顺序保证） | `messageThunk.ts:2263-2280` | 病灶（落库层真新增空 assistant） |
| ② 核自主回合无 user 消息先行 ⇒ start 类帧复位守卫开新流 ⇒ 各开新流 | `AgentSessionMessages.tsx:262-274` | 病灶 |
| ③ 空泡抑制仅组级（`groupHasVisibleContent`）——抑制只在渲染层，不改落库 | `AgentSessionMessages.tsx:335-359` | 病灶（抑制层级不足） |
| ④ H4「父 topic 不新增空 assistant」逐字实测未见、未能核验 | `H4_gate/01_收口核对报告.md:126/139`；`note/00_支线总纲与进度.md:102` | 证据缺口 |

#### E5.2 可独立验证判据

| 判据 | 内容 | 数据类型 | F16 依赖 |
|---|---|---|---|
| **V5.1 逐字实测** | 父 topic 在核自主回合/委派流后**不新增空 assistant**（含**落库层计数**，非仅渲染抑制） | 落库计数 + 上屏 | **F16 真值（已就绪）**：落库计数 = IPC `agent-message:get-history` before/after Δ（`f19_case4_empty_session.py`）；人类路径 = `e2_pw_*` 发消息基座；上屏 = `e3_render_probes.py` |
| **V5.2 消息级抑制** | 空泡抑制升级为**消息级**，且不误伤有内容消息 | 单测 + 上屏 | 单测不依赖；上屏 = `e3_onscreen_criterion.py`（误伤回归 R2 用） |
| **V5.3 顺序不变** | 消除空 assistant 同时保持消息顺序正确（`setupChannelStream` 注释的顺序保证不被破坏） | 行为 | 不依赖 |
| **V5.4 H4 核验** | 以 F16 人类输入模拟 + 送显帧真值逐字实测，替换 H4"未能核验" | 人类路径 + 上屏 | **F16 真值（已就绪）**：`e2_pw_*` 人类路径 + `e1_tracing_frames.py` 送显帧 + `f19_case4` 落库计数三通道互证 |

#### E5.3 红先证路径

- **R1**：构造核自主回合（无 user 先行），当前落库新增空 assistant（计数 +1）⇒ **红**；修正后绿。
- **R2（误伤回归）**：喂合法短消息 ⇒ V5.2 消息级抑制**不得隐藏**该消息。
- **R3（顺序回归）**：构造"先 user 后 assistant"标准序 ⇒ V5.3 顺序须正确。

#### E5.4 闭环判据

V5.1~V5.4 全绿 + H4 逐字实测落盘 + R1~R3 记录齐全 + 渲染类经 F16 复核（P-5）。

#### E5.5 易翻车点

- 顺序保证（`setupChannelStream` 注释）：直接删除"先建 assistant"可能破坏消息顺序 ⇒ 需替代机制（占位延迟落库 / 按 start 帧惰性创建）。
- 消息级抑制若过激会隐藏合法短消息 ⇒ R2 回归。
- **H4 未核验项不得当作已闭合** ⇒ V5.1 须**逐字实测**，未实测一律「当前不可判定」。

---

## 五、串并行策略（支线内·显式）

> 人类多环境并发（主控 §四）：本支线可被独立 run；**支线内**以下串并行须显式遵守。

### 5.1 文件冲突矩阵（决定可否 [P]）

| 文件 | 涉及 E |
|---|---|
| `EurekaAgentService.ts`（main） | E1（`:3578-3582`）、E2（`:2768-2784`）、E3（`:2815-2822`） |
| `ChildSessionCoordinator.ts`（main） | E3 |
| `subagentState.ts`（renderer） | E3 |
| `subagentCallbacks.ts`（renderer） | E1 |
| `SubagentBlock.tsx`（renderer） | E1、E2 |
| `AgentChat.tsx`（renderer） | E2（`:116-240`）、E4（`:472-481`） |
| `AgentSessionMessages.tsx`（renderer） | E4（`:143-172`,`:299-311`）、E5（`:262-274`,`:335-359`） |
| `messageThunk.ts`（renderer） | E4（`:1138-1189`）、E5（`:2263-2280`） |
| `newMessage.ts`（renderer） | E4 |
| `AgentMessageDataSource.ts`（renderer） | E4 |
| `create.ts`（renderer） | E4 |

> 冲突裁决：同文件多 E ⇒ **文件级串行**（参照 f14 §6.4）；不同文件 ⇒ 可 [P] 并行。**单批并行上限 2**（`rules-0 §四-4`）。

### 5.2 串行链与 [P] 组（批次编排）

```
批次0（串行）  Task 0 基线（证据复核 N-1/N-2 + 复现脚本骨架 + E51-c 回归评估初稿）
   │
批次1（串行门）Task 1（E3 词表三源统一 + id 空间归一）—— E1/E2 的口径基线，必须先做
   │
批次2 [P]      ┌ Task 2（E1）  —— 主触 subagentCallbacks / SubagentBlock / EurekaAgentService(投递环)
               └ Task 4（E4）  —— 主触 AgentSessionMessages / messageThunk / DataSource / create / AgentChat(472-481)
   │           （文件级不相交：E1 不触 AgentChat/DataSource；E4 不触 subagentCallbacks/SubagentBlock）
批次3 [P]      ┌ Task 3（E2）  —— 主触 AgentChat(116-240) / EurekaAgentService(2779) / SubagentBlock
               └ Task 5（E5）  —— 主触 messageThunk(2263) / AgentSessionMessages(262-359)
   │           （E2 与批次2的 E1 共享 SubagentBlock → 已跨批串行；E5 与批次2的 E4 共享 AgentSessionMessages/messageThunk → 已跨批串行；E2 与 E4 共享 AgentChat → 已跨批串行）
批次4（串行）  Task 6（F16 复核）→ Task 7（收口）
```

- **串行链（不可并行）**：`Task0 → E3 → E1 → E2`（E3 是词表/id 空间基线；E2 子因④的渲染判定须在 E1 第三态语义定稿后接）。
- **[P] 理由**：批次2/3 的并行对之间**主写文件不相交**（见 5.1 矩阵）；共享文件均落在**不同批次**，天然文件级串行。
- **失败回退**：任一 [P] 分支失败 ⇒ 仅回退该分支（`rollback_branch_only`），保留另一分支成果与批次1、批次0。

### 5.3 非 F16 依赖部分（可先做，不等 F16）

| 可先做项 | 关联 E | 依据 |
|---|---|---|
| 词表三源统一 + id 空间归一（含裸值归一、第三态入词表） | E3 | 单测类，不属渲染类判据 |
| 委派块数据层去重 / block id 确定性（`create.ts`/`AgentMessageDataSource.ts`） | E4 | 数据层可机测（须先过 N-1 复核） |
| E51-c 回归影响评估（`.trae/documents/` 分析文档） | E1 前置 | 分析类，不依赖渲染真值 |
| 自愈反查覆盖 task 类（逻辑层） | E2 | 逻辑可机测 |
| `setupChannelStream` 落库层空 assistant 消除 + 消息级抑制 | E5 | 落库计数/单测可机测（须先过顺序回归 R3） |

### 5.4 F16 就绪后二次深化部分

| 二次深化项 | 关联 | 依据 |
|---|---|---|
| L1/L2/L4/L5 渲染类判据的「人类视角真值」证据脚本重写 | E1/E2/E4/E5 | §1.3 P-1~P-5 |
| E51-c 消融回红的机测可信度背书（R3 加 F16 J4 背书） | E1 | §1.3 P-6 |
| 四类症状复现脚本接入 F16 E2 人类操作基座 | 全部 | §1.3 P-7 |
| 引入 F16 E5「重复渲染」「空会话」两类对抗用例 | E4/E5 | §1.3 P-8 |
| checkpoint 判据按 F16 真值重写；note 记录二次规划增量 | 全部 | §1.2 |

---

## 六、Checkpoint 设计（含跃迁/闭环语义）

> checkpoint 语义 = **能力跃迁点**（不是打勾）；每点给出跃迁内容、闭环判据、回退点。

| CP | 名称 | 跃迁内容（从→到） | 闭环判据 | 回退点 |
|---|---|---|---|---|
| **CP0** | 基线就绪 | 从"猜测"→"可复现入口就绪" | 证据复核（N-1/N-2 结论回填）+ 四类复现脚本骨架（非 F16 部分机测）+ E51-c 回归评估初稿落盘 | 本支线启动点（批准态） |
| **CP1** | 口径统一跃迁 | 从"状态三源割裂"→"唯一口径" | E3 完成：V3.1~V3.4 全绿 + 三源映射表落盘 + R1~R3 记录 | CP0 |
| **CP2** | 状态正确性跃迁 **[V]** | 从"假失败"→"真值呈现（含显式第三态）" | E1 完成：V1.1~V1.5 全绿 + E51-c 回归 C1~C5 通过 + R1~R4 记录；渲染类待 F16 复核 | CP1（E1 回归未过 ⇒ 维持 `restored:true` 现状并登记） |
| **CP3** | **会话呈现正确性跃迁 [V]** | 从"假失败/滞留/重复渲染/空会话"→"**核 succeeded ⇒ 渲染不显示失败 + 无滞留 + 进入子视图不中断重放 + 无空会话**" | E2+E4+E5 完成：V2.1~V2.4 + V4.1~V4.4 + V5.1~V5.4 全绿 + SB5 回归基线绿 + H4 逐字实测（F16 就绪后）；渲染类待 F16 复核 | CP2 |
| **CP4** | F16 复核跃迁 | 从"机测绿"→"人眼绿（送显帧真值 + 人类点击模拟）" | L1/L2/L4/L5 渲染类判据全部取得 F16 真值证据（送显帧序列 `e1_tracing_frames` + 渲染成功探针 `e3_*` + playwright 人类路径 `e2_pw_*` + 对抗用例 `e5_case_*`；资产已就绪，见 §1.3 补齐登记）；任何判据未取得真值证据 ⇒ 该判据标「当前不可判定」，不得机测顶替 | CP3 |
| **CP5** | 收口 | 从"支线闭合候选"→"交付就绪" | L1~L6 全通过 + GN-004 交付前审查 + note/主控登记 | CP4 |

- **CP2/CP3 为 [V] 价值判断节点**（第三态语义定稿 / 会话呈现口径定稿）：按 `rules-0 §四-5` 触发**双重闸门**（GN-004 独立审查 + 人类 AskUserQuestion），[V] 不因 GN-004 通过而免于人类裁决。在 subagent 上下文中不得自行拉起，须显式提醒主线程。
- **跃迁可核验**：CP1→CP2 须给出"三源割裂→唯一口径"的可验证跨越；CP2→CP3 须给出"四类症状存在→四类症状消除"的可验证跨越（含消融回红）；非打勾。

---

## 七、闭环判据 / 失败回退点 / 风险降级

### 7.1 支线闭环判据

本支线**闭合** = 同时满足：

1. 四类症状消除：假失败 / 滞留 / 重复渲染 / 空会话（L1~L5 判据全绿）；
2. 渲染类判据经 **F16 复核**（L6；P-1~P-8 补齐）；
3. **E51-c 未被破坏**（C1~C5 通过，fresh 残块收口回归绿）；
4. H4「父 topic 不新增空 assistant」**逐字实测**通过；
5. GN-004 交付前审查通过 + note/主控登记完成。

### 7.2 失败回退点（分级）

| 失败层级 | 回退点 |
|---|---|
| 单个 [P] 分支失败 | 仅回退该分支；保留同批另一分支与批次1/批次0 |
| 某 E 项失败 | 回退本支线最近已闭合 checkpoint（见 §六） |
| E1 回归评估未过 | **维持 `restored:true` 现状并登记**（不反转），E1 挂起 |
| F16 未就绪 | 渲染类判据标「当前不可判定」，仅推进非 F16 部分 |
| 契约触及 `public/**` | 走 s0601 + 人类授权；未授权 ⇒ 回退维持现状 |

### 7.3 风险与降级

| 风险 | 缓解 | 降级路径 |
|---|---|---|
| E1 修正反转 E51-c 有意设计、破坏「fresh 残块收口」 | 先做回归影响评估（C1~C5）+ 消融回红（R3）；未过不反转 | 维持 `restored:true`，E1 挂起并登记 |
| 词表/空间三源归一引入新不一致 | E3 先行统一 + 红先证 + 与 F16 E6 共享 `kernelSessionId` 约定 | 单源权威化后逐源对齐 |
| 子会话生命周期改动引发"重挂载未彻底消除"复发 | 以 SB5 证据为回归基线；重挂载用例红先证 | 回退到 SB5 已闭合态 |
| 机测通过即宣告闭合（E51 教训） | L6 + CP4 强制：渲染类未过 F16 ⇒ 当前不可判定 | 登记未闭合项，不勾选 |
| H4 未核验项被当作已闭合 | V5.1 要求逐字实测（含落库计数） | 未实测一律「当前不可判定」 |
| T2 阈值过激误清 live 块 | G1 守护回归（R3）；阈值显式可配 + 消融 | 回退阈值，仅保留 T1 |
| 与 F21 同触渲染层冲突 | 文件级串行（人类并发指挥） | 按文件级排队 |

---

## 八、边界与写面

- **写面**：`cherry-studio-v1.9/src/renderer/src/**` + `cherry-studio-v1.9/src/main/services/agents/**`。
- **`public/**` 零擅动**：若任何 E 项触及契约（`public/**`），必须走 **s0601 + 人类授权**（`[V]`），不得直接编辑。
- **E1 不得直接反转**：`restored:true` 系 E51-c 有意设计，修正须以「fresh 残块收口回归评估（C1~C5）」为前提，未过 ⇒ 维持现状并登记。
- **不改内核语义**（opencode 基线零改动）。
- 渲染类判据**必须经 F16 复核**；F16 未就绪一律「当前不可判定」。

---

## 九、验收

- E1~E5 判据逐条通过（L1~L5）；**渲染类判据经 F16 复核**（L6）。
- checkpoint CP0~CP5 的跃迁判据逐点达成（CP2/CP3 过 [V] 双重闸门）。
- E6+ 为开放深化项：允许分多轮闭合，每轮增量落 note/spec。
- **本支线闭合** = §7.1 五条全部满足。

### 判据形态（L 层汇总）

```yaml
L1_误显可纠: 核 succeeded ⇒ 渲染不显示失败；历史/重放以显式第三态呈现；fresh 残块收口回归 C1~C5 通过
L2_滞留可敛: 无"已完成却滞留正在委派"（覆盖 E2 四子因）
L3_口径可统一: 状态词表三源一致 + id 空间归一，均有红先证用例
L4_重复可消: 进入子视图不再"中断+重放两遍"；同 block id 仅渲染一次
L5_空泡可消: 逐字实测父 topic 不新增空 assistant（含落库计数）；抑制为消息级
L6_渲染经F16: L1/L2/L4/L5 渲染类判据全部经 F16 复核；F16 未就绪 ⇒ 当前不可判定
```

---

## 十、协同后任务规划（2026-10-07）

- **结论**：F20×F19 协同共识达成（F20 采纳 F19 修正 3 处〔写者分权 / 发射点单点收敛+幂等第二道 / 1c 轮询对象改 `getGovernanceChildStatus`〕+ 建议 7 条全采纳）。Task 10（收口修正批）已闭合、Task 11（收口登记 + 终裁复呈）已执行 ⇒ 人类终裁 = 批准闭合（2026-10-07）；唯一未来串行点 = P2c（Task 12 条件批，s0601 + 授权后启动）。
- **全文（Task 10~12 全景 / 协同登记 / 执行顺序）** → 归档 12 §A3。

## 十一、交接状态（三段）

- **(1) 工程过程**：主控 task 立项（2026-10-04 人类活测反馈委派四类症状）→ 代码只读定位 → 首版 spec → 深化（依赖 F16 + 二次规划协议 + 逐 E 深化 + 串并行 + checkpoint）→ Task 0~11 执行 → 收口修正批 → 终裁。
- **(2) 交接状态**：**F19 = 已闭合（2026-10-07 人类终裁「批准闭合」）**；挂起项 = ① P2c（Task 12 条件批；待 s0601 + 授权）② craft 批2 H4（待人类批准）③ 呈裁项（登记级）。接续入口 = ①（条件）Task 12 P2c；② 合流收口批（已由 2026-10-13 S4.5 全闭合完成）。
- **(3) 最终结果**：Task 0~9 产出与证据链全落盘（变更档 ×8 + `test_reports/f19_live/` 证据族）；F20×F19 协同共识达成；零契约改动、`public/**` 零擅动。
- **三段全文（逐字；含旧接续口径）** → 归档 12 §A4。
