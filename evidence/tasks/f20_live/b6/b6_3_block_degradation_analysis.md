# F20 B6-3c —— 停风暴中子块提前退化归因（只读定位报告）

> **任务**：B6-3 复跑三轮一致现象——bg task / gov 子块在 kernel-busy 期间提前翻 `error`/`unknown` ⇒ Inputbar `runningChildren` 缺员 ⇒ stopIntent 只标部分子、P1 停止行缺员、error 块 `failureReason` 不回填。本报告定位「谁在写」+「风暴贡献几何」。
> **方法**：显式调用 `popper-sword-coding`（观测先行 / 三值纪律）；**零新跑、零代码修改、不用 CDP**——全部结论来自既有证据的离线归因（探针 JSON + 主/核/桥日志 + Dexie WAL 版本序列 + 代码链 file:line）。
> **执行**：B6-3c subagent（general），2026-10-07。证据根 = `test_reports/f20_live/wave/w6_p1p2_b63_20261007_143625.json`（下称「全案 JSON」）+ `b6_3_rerun_summary.md` + 三日志 + `%APPDATA%\cherrystudioDev\IndexedDB\http_127.0.0.1_5173.indexeddb.leveldb\000064.log`（Dexie WAL，13:27~14:58 覆盖三轮窗口）。
> **时间轴基准**：本地 = UTC+8；R1 点击 = 14:41:40.9（wall 1791355300.9）｜R2 点击 = 14:46:27.95｜R3 点击 = 14:53:21.8。

---

## 〇、结论速览

| # | 结论 | 强度 |
|---|---|---|
| 1 | **`error` 写者 = `baseCallbacks.onError`（`findBlockIdForCompletion` 取 active/末块无类型守卫）**，触发族 = 回合收敛哨兵 **D_div**（15s 静默 + 父会话核 idle ⇒ 误收敛）/ 频道 error 事件；**store-only 写**（agent 会话块更新经 `AgentMessageDataSource.updateBlocks` 静默丢弃，Dexie 行永不落 error） | 确证（写者）/ 高置信（R1 gov 触发腿） |
| 2 | **`unknown` 写者 = restored 帧 re-put**（视图重挂载 ⇒ 订阅即补产 restored `subagent-start` ⇒ R4a 去重因 store 块已被「confirmed-empty REPLACE」清掉而失效 ⇒ 确定性键整块 put 覆盖 Dexie `writing` 行为 `unknown`）——R3 两块 WAL 直接实证 | 确证 |
| 3 | **D_div 对 gov 派发交换是结构性陷阱**：gov 交换只有一帧 start、子会话事件走子频道永不回父频道、父会话核恒 idle ⇒ **只要点击距 gov 建块 >15s，gov 块必翻 error**（R1 Δ24.4s→error vs R2 Δ3.3s→writing，同机制不同相位 = 天然对照） | 确证（时序 + 对照） |
| 4 | `failureReason` 不回填 = 下游必然：error 块经状态机投影非 running ⇒ 不进停止循环（`AgentSessionInputbar.tsx:406-408`）⇒ `reconcileDelegationHumanAbort`/`writeAbortTerminal` 不被调用；E2 反查只看活跃块亦跳过 | 确证 |
| 5 | F21 invalid-session 风暴的贡献 = **放大器 + R3 全链失败的直接外因**（interrupt `fetch failed` ×4 ⇒ 零核 cancel）；但 **R1/R2 的 error/unknown 形态本身与风暴速率不相关**（R1/R2 窗风暴 0~13 条/分亦发生）——排他窗不会消灭 error 形态 | 分层判定见 §五 |
| 6 | 附带新发现（WAL 实证）：**终态回退 re-put**——`aql6d5e3g` 块 `failed(human_aborted)` 后被整块 re-put 回 `writing`（B6-1 §八-4 同族，本轮首次拿到 Dexie 版本序列直接证据）；R3 `vo2wuow5g` 块 `done`→`writing` 同族 | 确证（形态）/ 当前不可判定（具体腿） |

---

## 一、现象登记（证据引用）

全案 JSON 逐轮 `pre_click_mb.blocks`（点击前 store 快照，探针直读 `window.store.getState().messageBlocks.entities`）与 `mb4.block_status`（停后）：

| 轮 | 块（child → 核子 id） | pre-click | 停后 | failureReason |
|---|---|---|---|---|
| R1 | aql6d5e3g → iysn2rAR（task1/nest-L1） | **writing** | failed | human_aborted ✓ |
| R1 | xpaend4g7 → S7m8pr58（task2） | **error** | error | **null** |
| R1 | d2dik4gd1 → IgLm2b0k（gov） | **error** | error | **null** |
| R2 | ggn6c1gmm → 0dTAaHOZ（task1） | writing | failed | human_aborted ✓ |
| R2 | w3ge0q2lw → qs6wE2XD（task2） | **error** | error | **null** |
| R2 | wukpzq8cn → eMhTI4fj（gov） | **writing** | failed | human_aborted ✓ |
| R3 | vo2wuow5g → YZg87fZB（task1） | writing | **writing（卡死）** | null |
| R3 | ad4pg6zq3 → o1hYgXaC（task2） | **unknown** | unknown | null |
| R3 | bmm0y0fas → pFwvkO3x（gov） | **unknown** | unknown | null |

关键时序（Dexie `createdAt` + 主日志）：

- R1：task 块生 14:37:40.7 / 14:37:53.1；gov 块生 **14:41:16.585**；点击 14:41:40.9 ⇒ **gov 块龄 24.4s**。
- R2：gov 块生 **14:46:24.655**；点击 14:46:27.95 ⇒ **gov 块龄 3.3s**（gov 块未退化 = 对照）。
- R3：task 块生 14:47:46/49；gov 块生 **14:51:14.841**；unknown 落盘 **06:51:04.073Z / 06:51:14.373Z / 06:51:18.748Z / 06:51:18.999Z**（= 14:51:04~18 本地）；点击 14:53:21.8。

---

## 二、写者判定（核心交付）

### 2.1 排除法：全代码面 `status:'error'` 写者穷举

对 `cherry-studio-v1.9/src/renderer/src` 穷举 `MessageBlockStatus.ERROR`（= 字面 `'error'`）赋值点（grep 全量 21 处，剔除测试/升级脚本）：

| 候选写者 | file:line | 判定 |
|---|---|---|
| `baseCallbacks.onError` possibleBlockId 腿 | `services/messageStreaming/callbacks/baseCallbacks.ts:173-188` | **命中**（见 §2.2）——`findBlockIdForCompletion()` 取 `activeBlockInfo`（SUBAGENT 建块即置，`BlockManager.ts:537`）或**消息末块**，无类型守卫 ⇒ `smartBlockUpdate(块, {status: ERROR})` |
| `baseCallbacks.onError` STREAMING 批量腿 | `baseCallbacks.ts:200-224` | 排除——只触 `status === STREAMING` 的块；委派块恒 `writing` |
| `baseCallbacks.onError` TOOL 腿 | `baseCallbacks.ts:229-257` | 排除——仅 TOOL 块 |
| `toolCallbacks` | `callbacks/toolCallbacks.ts:124,150-153` | 排除——仅 TOOL 块（含 `changes.error` 字段写） |
| `ActionUtils` / `HomeWindow`（迷你窗/划词窗） | `windows/.../ActionUtils.ts:218,240`、`HomeWindow.tsx:408` | 排除——本场景两窗未开 |
| `subagentCallbacks`（onRawData/finish） | `callbacks/subagentCallbacks.ts` | 排除——只写 `WRITING`（live start :376/:442）/ `UNKNOWN`（restored start :345-348/:376）/ `DONE`（finish :477-483），**无 error 写面** |
| `subagentState.ts`（settleFromEvidence / stateFromChildLifecycle / ingest 族） | `services/subagent/subagentState.ts:494-523` | 排除——注册表写面，不写块实体；且 `blockStatusOfState` 投影无 `'error'` 值（:323-329） |
| `delegationAbort`（C1-2 轮询） | `services/delegationAbort.ts:160-178, 186-215` | **排除并核对分权表**——只写 `FAILED`/`DONE`；`unknown` 桥答在 :156/:158 被 T-13 显式短路（**未违规**）；且 `error` 块经 `coerceLegacyState→stateFromBlockStatus('error')→'failed'`（subagentState.ts:176-178）归入终态保护（:195 只落 failureReason 不覆写 status）——本轮 error 块连 failureReason 都没有，是因为该函数**根本未被调用**（见 §2.4），非分权违规 |
| `AgentChat.tsx` E2 反查链 | `pages/agents/AgentChat.tsx:241-310, 353-379` | 排除——只写 `FAILED`/`DONE`（:267/:292/:374）；E2 无证据不收口（:260-273 fail-closed 在案）；且反查对象限定**活跃块**（:244 `isActiveBlockStatus`）⇒ error/unknown 块被跳过 |
| fetch 重建（kernelGetHistory / Dexie 还原） | `services/db/AgentMessageDataSource.ts:288-318` | 排除——消息/非委派块来自核历史信封；SUBAGENT 块仅从 Dexie 取（:314-318），Dexie 行此际恒 `writing`（WAL §三） |
| 直播帧 error 路径（`AgentSessionMessages:374-387`） | `pages/agents/components/AgentSessionMessages.tsx:374-387` | **不是写者本身**——它把 error 事件转 `{type:'error'}` chunk 推流，最终仍经 `AiSdkToChunkAdapter.ts:467-478` → **baseCallbacks.onError**（归入 §2.2 同一写者） |

**⇒ 唯一能往 SUBAGENT 块写 `'error'` 的代码 = `baseCallbacks.onError` 的 possibleBlockId 腿。**

### 2.2 error 写者的完整因果链（file:line 链）

```
[触发族，三腿皆汇于 onError]
(a) turnConvergenceSentinel D_div（主腿，时序确证）
    turnConvergenceSentinel.ts:288-298  D_div = 已见执行证据 ∧ 桥探针可达 ∧ 该交换核会话 NOT IN busy 集 ∧ ≥15s 无 message 事件 ⇒ fire
    ↳ 哨兵在 channel 路径每交换武装：messageThunk.ts:2973-2992（onConverge → M4 续接失败 ⇒ channelFallbackConverge）
    ↳ messageThunk.ts:2853-2870 emitChannelConvergeError → callbacks.onError（「收敛错误经既有 fail-loud 通道结算」）
(b) 频道 error 事件：AgentSessionMessages.tsx:374-387 → pushChunk({type:'error'}) → complete()
(c) 主进程 invocation 失败：EurekaAgentService.ts:830-840 / ChannelMessageHandler.ts:659 → 同形 error 事件
        ↓ 三腿共同下游
AiSdkToChunkAdapter.ts:467-478  case 'error' → ChunkType.ERROR
        ↓
baseCallbacks.onError  baseCallbacks.ts:142-298
    :173  possibleBlockId = findBlockIdForCompletion()      ← baseCallbacks.ts:69-88：activeBlockInfo ?? 消息末块，【无块类型守卫】
    :179  changes = { status: isErrorTypeAbort ? PAUSED : ERROR }   ← abort ⇒ PAUSED；本轮全为 ERROR ⇒ 非 abort 腿
    :188  blockManager.smartBlockUpdate(possibleBlockId, changes, lastBlockType, true)
        ↓
BlockManager.ts:510  dispatch(updateOneBlock)   ⇒ store 写 ✓
BlockManager.ts:511  saveUpdatedBlockToDB → messageThunk.ts:820-837 → updateExistingMessageAndBlocksInDB:609-635
    → AgentMessageDataSource.updateBlocks:740-799
       :775-778  storeMessage 找不到 ⇒ warn + continue（静默丢）
       （即便找到：agent 会话消息 memory-only（:590-591 `void payload`「不再写入主进程」），块更新进内存缓存/IPC 通道，
         **从不落 Dexie message_blocks** —— Dexie 写者只有 persistSubagentBlockCreated / persistDelegationBlockFields 两族）
    ⇒ 【store-only 写】：store=error，Dexie=writing —— 与 WAL 实证完全一致（§三）
```

**触发条件小结**：error 帧/error 收敛到达时，该交换的 **active 块或末块恰为 SUBAGENT 块**（建块即 active，`BlockManager.ts:537`；gov 交换只有这一块，恒命中；task 交换中后建的 task2 块在其后无文本块时为末块）。

### 2.3 R1 gov 块 = D_div 时序确证（含 R2 天然对照）

gov 派发交换的结构性静默：gov 子会话事件走**子会话自身频道**（`EurekaAgentService.ts:2864-2883 startChildStreamBridge` publish 到 child 的 cherryId），**永不回父频道**；父会话核恒 idle（探针 `main_idle_before_gov=true` 强制）；gov 交换唯一一帧 = subagent-start（内容帧 ⇒ 物化 assistant 消息 PROCESSING ⇒ `isMessageActive=true`）。

- R1：gov 块生 14:41:16.585（主日志 14:41:16 `[probe] delivered consumer=relay type=subagent-start ref=f20b63-gov-kagf9p` + `Governance child session registered`）。D_div 最早可火时刻 = 14:41:16.6 + T_DIV 15s（+5s 轮询相位）≈ **14:41:31.6~36.6**。pre-click 快照（~14:41:35-40）gov 块已 `error` ✓。
- R2（对照）：gov 块生 14:46:24.655，点击 14:46:27.95，**Δ=3.3s < 15s ⇒ D_div 未及火 ⇒ gov 块 writing** ✓。
- 佐证：窗口内桥探针可达（桥日志 14:41:32.212/14:41:45.888 child status 200；仅 gateState 侧 `kernel busy status unreachable` 间歇 2 条/次，反而 fail-closed 抑制 D_div，不构成反证）；窗口内 kernel/桥日志 **零 `step.failed`**（腿 (c) 之 kernel 事件映射排除）；error 非 PAUSED ⇒ abort 腿排除。

### 2.4 failureReason 不回填 / P1 行缺员 = 前置退化的下游必然

- 停止循环成员过滤：`AgentSessionInputbar.tsx:406-408` `runningChildren = delegatedBlocks.filter(b => childSessionId && runningChildIds.has(childSessionId))`——`runningChildIds` 来自状态机投影（`useSubagentRunning.ts:42-51`）；error 块 → `stateFromBlockStatus('error')='failed'`（subagentState.ts:176-178）→ isRunning=false ⇒ **不进循环** ⇒ 不发 `interruptGovernanceChild`、不调 `reconcileDelegationHumanAbort`（:427）⇒ `writeAbortTerminal` 永不触 ⇒ failureReason 恒 null ✓。
- P1 行缺员：同因（探针预期每子一行 P1，实际 1~2 行 = 仅 running 成员）。
- 停后无 reconcile：E2 反查只看**活跃块**（AgentChat.tsx:244），error/unknown 块永不回查 ⇒ 永久滞留 error（直到 reload 后被 Dexie `writing` 行/新帧覆盖——即 §六-6 的回退形态，WAL `failed→writing`、`done→writing` 实证）。

### 2.5 unknown 写者 = restored 帧 re-put（R3 WAL 直接实证）

R3 两 unknown 块的 Dexie 版本序列（§三）+ 主日志三波重挂载：

```
14:47:35 / 14:48:09  GetHistory: brand-new session (row exists, no mapping, no local messages) → confirmed-empty（×2）
                     ↳ 核会话映射未写就绪前，GetHistory 按「全新会话」判空（EurekaAgentService.ts:2095）；
                       此时 agent 会话**本地持久化恒空**（memory-only），判据中的 "no local messages" 对活跃交换恒真 ⇒ 误判
14:48:10             fetch → messages=[] → messagesReceived REPLACE 空集 ⇒ 活跃消息+块从 store 清除
                     （证据：同刻 'SUBAGENT block skipped: no matching or fallback assistant message' ×2——消息集为空的直接读出）
14:49:10             GetHistory ok(2)（映射就绪）
14:50:59 / 14:51:12 / 14:51:17  [DBG-U6] ipc subscribe（already:false ×3 —— AgentSessionMessages 反复重挂载）
                     ↳ 每次订阅即补产：'F19 R4a: view delegation restore emitted' children=2/2/3, emitted=2/2/3
14:51:06/14/14/18    'UPC placeholder rekey skipped: old block not in store' + 'SUBAGENT placeholder block missing from store'
                     （R4a 去重依赖的 store 块已不在 —— 去重失效的独立读出）
14:51:04/14/18       WAL unknown 落盘（ad4pg6zq3 ×3 版本、bmm0y0fas ×1）—— 确定性键整块 put，覆盖同键 writing 行
```

- 写者：`subagentCallbacks.handleSubagentStart` restored 分支（subagentCallbacks.ts:342-349 状态 UNKNOWN + :87-101 `persistSubagentBlockCreated` 整块 put）。
- 失守点①：R4a 去重（`hasRestoredBlockInTopic`，subagentCallbacks.ts:206-220）只查 **store**——confirmed-empty REPLACE 已把块清掉 ⇒ 去重空转。
- 失守点②：`restoreDelegationBlocksForView`（EurekaAgentService.ts:4288-4340，sessionStreamIpc.ts:64 订阅即触发）对**仍在运行**的子会话也按「历史重放」重发 restored 帧——「历史第三态」语义放过了活体。
- gov 块 bmm0y0fas：生 14:51:14.8（relay live 帧），第三波补产（14:51:17，children=3）4s 后 re-put 为 unknown（06:51:18.999Z）——**re-put 先于 D_div（需 15s）**，故其形态是 unknown 而非 error（D_div 贡献被排除，非「当前不可判定」）。
- R1/R2 无重挂载波（14:41:16-40 / 14:46:24-28 窗无 subscribe 行）且 WAL 无 unknown 版本 ⇒ R1/R2 error 与 restored re-put 无关，两机制判然分离。

---

## 三、Dexie WAL 版本序列（store-only 与回退的直接证据）

`000064.log`（覆盖 13:27~14:58）逐块多版本（leveldb 追加序 = 写入序；status 序列）：

| 块 | 版本序列（status） | 读出 |
|---|---|---|
| R1 aql6d5e3g | `writing` → `failed`+`human_aborted`+decision → `writing` → `writing` | 停止收口 ✓ 后**回退 re-put**（§六-6） |
| R1 xpaend4g7 | `writing`（**仅此一版**） | **error 从未落盘** ⇒ store-only 铁证 |
| R1 d2dik4gd1 | `writing`（**仅此一版**） | 同上 |
| R2 ggn6c1gmm | `writing` → `failed`+`human_aborted` → `writing` | 收口 ✓ + 回退 |
| R2 w3ge0q2lw | `writing`（**仅此一版**） | store-only 铁证 |
| R2 wukpzq8cn | `writing` → `failed`+`human_aborted` → `writing` | 收口 ✓ + 回退 |
| R3 vo2wuow5g | `writing` → `done` → `writing` | done 后回退（探针停前读 writing ✓） |
| R3 ad4pg6zq3 | `writing` → `unknown`(06:51:04.073Z) → `writing`(re) → `unknown`(06:51:14.373Z) → `unknown`(06:51:18.748Z) | **三波 re-put 与三波订阅补产一一对应** |
| R3 bmm0y0fas | `writing`(06:51:14.841Z) → `unknown`(06:51:18.999Z) | 建块 4s 后被补产覆盖 |

附：R1 aql6d5e3g 初始行 `ref="task_ses_eeaead594ffev9T486S7m8pr58"`（= **task2** 的核 id）而其 childSessionId/短路映射归 task1（iysn2rAR）——**ref 审计字段跨线**（不影响配对主键 childSessionId，登记为数据点）。

---

## 四、写者判定表（逐块终表）

| 轮·块 | 退化形态 | 写者（file:line） | 触发条件 | 持久化 | 判定 |
|---|---|---|---|---|---|
| R1·d2dik4gd1(gov) | error | `baseCallbacks.ts:179+188`（经 `findBlockIdForCompletion:69-88` 取 active 块） | **D_div**：gov 交换 15s+ 静默 ∧ 父核 idle（哨兵 `turnConvergenceSentinel.ts:288-298`，接线 `messageThunk.ts:2973-2992→2866`） | store-only（`AgentMessageDataSource.updateBlocks:740-799` 丢） | **确证** |
| R1·xpaend4g7(task2) | error | 同上 | 主交换 error 收敛（D_div〔complete 迟到/丢失〕或频道 error 事件——两腿无法从现有日志分辨，渲染层 info/debug 不落盘） | store-only | 写者**确证**；触发腿**当前不可判定** |
| R2·w3ge0q2lw(task2) | error | 同上 | 同上 | store-only | 同上 |
| R2·wukpzq8cn(gov) | 未退化（writing→正常收口） | —（对照：Δ3.3s<15s，D_div 未及火） | — | — | **对照确证**（15s 阈值行为） |
| R3·ad4pg6zq3(task2) | unknown | `subagentCallbacks.ts:342-349+:87-101`（restored re-put） | 三波视图重挂载→订阅补产（`sessionStreamIpc.ts:64`、`EurekaAgentService.ts:4288+`）；去重失效前置 = confirmed-empty REPLACE 清 store（`EurekaAgentService.ts:2095` + `messageThunk.ts:1587-1605`） | **落盘**（整块 put） | **确证**（是否曾先 error 后被覆盖：当前不可判定） |
| R3·bmm0y0fas(gov) | unknown | 同上（第三波，建块后 4s） | 同上；re-put(4s) 先于 D_div(15s) ⇒ D_div 排除 | 落盘 | **确证** |
| R3·vo2wuow5g(task1) | 卡 writing+stopping | **无写者**（停止链外因失败：interrupt `fetch failed`×4 ⇒ 零核 cancel） | F21 风暴窗（80+76 条/分）内核 HTTP 拒答；产品侧无停止失败重试/兜底（探针已登记 B6-3 §六-4） | — | 外因**确证**；「无兜底重试」= 产品缺口登记 |

---

## 五、因果分层（三值，逐轮逐块）

### 确证（产品自身、与风暴无关的结构缺陷）

1. **gov 交换 D_div 误收敛**（R1 gov error）：结构性——gov 派发交换只有 start 帧、子事件走子频道、父核 idle，D_div 的「核 idle」探针对**委派交换**语义错误（应视会话树后代 busy）。R2 对照（Δ3.3s）证明与负载无关、纯 15s 时序。
2. **onError 对 SUBAGENT 块无类型守卫**（R1/R2 task2 error 的写者面）：委派块生命周期归 subagentCallbacks/delegationAbort/E2 写者分权表管辖，`findBlockIdForCompletion` 把它当普通可终态化块。
3. **store-only 持久化断裂**：agent 会话块经 `updateBlocks` 的更新静默丢弃 ⇒ store↔Dexie 分叉（error 不落盘 / 落盘终态又会被 stale re-put 回退——WAL `failed→writing`、`done→writing`）。
4. **restored 补产覆盖活体**（R3 unknown）：confirmed-empty 误判（映射未就绪 + memory-only 本地恒空）→ REPLACE 清 store → 订阅补产对运行中子会话重放「历史第三态」。触发链里的「视图反复重挂载」是否风暴诱发见 §五-3，但**链条每一环都是产品代码**。
5. **退化块的停止面豁免**（failureReason null / P1 缺员 / MB-2 计数语义降级）：`runningChildren` 以块状态投影为成员资格，退化块结构性退出停止面。
6. **停止失败无兜底重试**（R3 卡 writing）：P1 ok:false/unknown 后 toast 即止（B6-3 已登记，此处从写者角度复核成立）。

### 确证（外源、F21 风暴直接致因）

7. **R3 全链失败**：点击后 4×`Failed to interrupt governance child session (confirmed) error="fetch failed"`（14:53:26-27 主日志）+ 零核 cancel（探针 `kernel_cancel_rel_s={}`）——与 F21 `h3_inject.py`（14:53:23 执行，点击后 2s）+ invalid-session 风暴 80+76 条/分同窗。**R3 的「停止不动」外因确证**。
8. R1/R2 时延放大（P1 elapsed 5~7s、预检腿 1~4s/子）：窗口内 6~9 外来活跃会话的负载贡献（B6-3 §六-3 已登记，本报告不改判）。

### 当前不可判定（如实登记）

9. R1/R2 task2 error 的**具体触发腿**（D_div on 主交换 vs 频道 error 事件）：渲染层 info/debug 日志不落主日志（本轮实测：`onError`/`SUBAGENT block created` 等 info/debug 零命中而 warn 级满在）——判腿需复跑时临时抬高渲染层日志级或插桩。
10. R3 ad4pg6zq3 是否在 re-put 前曾先被 D_div 打成 error（store 中间态无采样）。
11. R3 三次视图重挂载（14:50:59/14:51:12/14:51:17）与 14:52:31 整页 reload 的**第一因**（风暴诱发 vite/dev 实例不稳 vs 产品内部状态抖动）——排他窗可分辨（见 §六-P2）。
12. 终态回退 re-put（failed→writing / done→writing）的具体腿（fetch upsertManyBlocks 用 stale Dexie 行 vs 重投 live 帧）——WAL 证形态，腿待钉。

---

## 六、对 B6-3b 排他复验的可证伪预测

排他窗 = F21 并发批结束 + 无 invalid-session 风暴 + 无并发探针。若下列预测不成立，对应归因被证伪：

| # | 预测 | 证伪 ⇒ 推翻 |
|---|---|---|
| P1 | **gov 块 error 形态不消失**（只要点击距 gov 建块 >15s——R1/R3 相位）：gov 块将在建块后 15~20s 翻 error（D_div 结构性） | 若排他窗 gov 块全轮保持 writing ⇒ D_div 归因错，改查风暴相关 error 事件腿 |
| P2 | **R2 相位（即点，Δ<15s）gov 块保持 writing 且正常收口**；**unknown 形态消失**（无重挂载/无 reload 时）——若排他窗仍见 unknown ⇒ 重挂载第一因是产品内部（非风暴诱发），§五-11 改判 | 对应 §五-3/4 归因 |
| P3 | **task2 error 形态**：若排他窗消失 ⇒ R1/R2 task2 = 风暴致 complete 丢失/error 事件（外因放大）；若仍在 ⇒ 主交换 D_div 结构性（产品）——**本项就是排他复验要回答的问题**（§五-9 的判腿实验） | — |
| P4 | **failureReason=null 与 P1 行缺员在 error/unknown 块上恒复现**（停止面豁免与窗口无关） | 若排他窗 error 块被回填 failureReason ⇒ §五-5 归因错 |
| P5 | 停止链时延（C1-3 4~8s）应显著回落（外来会话 6~9 → ~0）但仍 >1.8s（结构性预检腿）——与 B6-3 §六-1 一致，本报告不改判 | — |
| P6 | 复跑时抽查 Dexie（WAL）：error 块仍应只有 writing 版本（store-only 特征）；若排他窗 error 块**落盘**了 ⇒ 写者另有其人（本报告 §二 推翻） | §二写者判定 |

---

## 七、修复候选（只列不实施）

| # | 候选 | 落点 | 归属建议 |
|---|---|---|---|
| F-1 | `findBlockIdForCompletion` 增加块类型守卫：SUBAGENT（及一切非文本管线自有块）不得被 onError/onComplete 终态化 | `baseCallbacks.ts:69-88, 173-188` | F20 写面（与 F19 写者分权表对齐：委派块终态仅 subagentCallbacks/delegationAbort/E2 三站） |
| F-2 | D_div 对委派交换的核 idle 判据改「会话树后代 busy 并集」（或：交换内容仅 subagent-start 帧时豁免/延展 D_div） | `turnConvergenceSentinel.ts:288-298` / `messageThunk.ts:2979` | F20×F17 共享面（先与 F17 对齐阈值语义） |
| F-3 | restored 补产对**协调器/kernel 仍运行**的子会话不发历史第三态帧（活体不是历史） | `EurekaAgentService.ts:4288-4340`（restoreDelegationBlocksForView） | F19 R4 域 |
| F-4 | R4a 去重回退查 Dexie（childSessionId 索引）而非只查 store | `subagentCallbacks.ts:206-220`（+ message_blocks 增索引） | F19 R4 域（动 schema 需走 s0601 评估） |
| F-5 | confirmed-empty 判据修正：映射未就绪 + store 有活跃交换（topic loading / 活跃 assistant）时不得按空 REPLACE | `EurekaAgentService.ts:2095` + `messageThunk.ts:1587-1605` | F20 写面（E3 止血语义的补全） |
| F-6 | agent 会话块字段级持久化统一走 `persistDelegationBlockFields`（或 updateBlocks 对 SUBAGENT 块显式落 Dexie + fail-loud 日志）——消除 store-only 静默分叉 | `AgentMessageDataSource.ts:740-799` | F20×F19 共享 |
| F-7 | 停止面成员资格双源：块投影 ∪ 会话树/kernel busy 真相（或至少对 error/unknown 退化块补 failureReason 反查回填） | `AgentSessionInputbar.tsx:406-408` / `delegationAbort.ts` | F20 写面 |
| F-8 | 终态保护块禁止 stale re-put 回退（put 前读现值，终态层级高者不被 writing/unknown 覆盖——`subagentTerminalTier` 已有现成序） | `subagentCallbacks.ts:87-101`（persistSubagentBlockCreated）/ fetch upsert 路径 | F19 R1 域 |
| F-9 | 停止失败兜底重试/自愈反查（P1 unknown 后一轮有界重试）——B6-3 §六-4 已登记，此处保留编号对齐 | `AgentSessionInputbar.tsx:415-436` | F20 写面 |

---

## 八、器械缺口与未闭合项（如实登记）

1. **渲染层 info/debug 不落主日志**——onError/建块/哨兵 fire 均不可直接观测（本轮以 WAL + 主进程 warn/info + 探针 store 快照三角夹逼；判腿实验见 P3）。后续若需判腿，临时抬日志级或插桩（须另批授权，本批未做）。
2. WAL 为运行库活文件（本轮读取期间发生过一次瞬时锁）；版本序结论已固化于本报告，复核请趁 dev 实例空闲。
3. R1 aql6d5e3g 块 `ref` 字段跨线（指向 task2 核 id）——不影响主键配对，成因未查（登记）。
4. §五-9~12 四项当前不可判定——均已给出可判定路径（P3/P2/P6/复跑抽样）。

## 九、证据索引

| 件 | 路径 / 锚 |
|---|---|
| 全案 JSON | `test_reports/f20_live/wave/w6_p1p2_b63_20261007_143625.json`（rounds[1].pre_click_mb / rounds[1].mb4 / rounds[2].* / rounds[3].* / c1_3 / m_of_c） |
| 汇总 | `test_reports/f20_live/b6/b6_3_rerun_summary.md`（§一污染声明 / §六归因分层——本报告将其 §六-2 的「现象级」结论升格为 file:line 级） |
| 主日志 | `%APPDATA%\cherrystudioDev\logs\app.2026-10-07.7.log`（R1/R2：14:38:26 fetch-skip、14:41:16-49 停窗、14:43:24 fetch-skip）/ `.8.log`（R3：14:47:35+14:48:09 confirmed-empty ×2、14:50:59/14:51:12/14:51:17 三波 subscribe+restore emitted、14:51:06/14/14/18 rekey/store-missing warn、14:52:47 GetHistory ok(2)、14:53:26-27 fetch failed ×4） |
| 核日志 | `~/.local/share/opencode/log/opencode.log`（06:36~06:58Z 窗：零 `step.failed`——腿 (c) 排除依据） |
| 桥日志 | `modules/模块0_核适配层/data/logs/bridge.log`（14:37:52~14:41:45 child status 200 序列、14:41:47/48 interrupt 200、14:41:18 gov prompt_async） |
| Dexie WAL | `%APPDATA%\cherrystudioDev\IndexedDB\http_127.0.0.1_5173.indexeddb.leveldb\000064.log`（§三版本序列） |

> 主线程回填提示：`.trae/specs/`（F20 tasks 6.3c 勾选 / note 台账）在主线程边界，本 subagent 未触碰。
