# F20-B6-1 深度定位报告 —— 委派区组头「N 运行中」停止后 12.3s 才归零

> 任务：F20 追加批 B6-1（人类 2026-10-06 夜裁决「P1' 判红 + 深度定位（波普尔之剑）+ 追加批攻坚」）。
> 方法：显式调用 `popper-sword-coding`——观测先行（先让行为可见再判定）· 红先证 · 三值纪律。
> 纪律：零进程操作 · 未改产品代码 · 未改 `opencode/**`、`public/**`。
> 执行者：B6-1 定位 subagent（general）；本报告交主线程裁修复归属（B6-2）。
> 证据根：`test_reports/f20_live/`（wave = w6 原批证据；b6 = 本轮观测证据）。

---

## 〇、结论先行（一句话）

**「3 运行中」12.3s 归零 = 渲染层「委派块自愈收口」唯一写入链（`AgentChat.runHygienePass`）被其 15s 反查冷却窗（`SELF_HEAL_LOOKUP_COOLDOWN_MS`）拦在门外**：点击停止时三个块恰好各自处于「上次反查 +3~5s」的冷却相位中段，最早到点的块也要等 ~10.0s；到点后查询链只要 0.19~0.95s 即完成收口（协调器早已 failed，纯本地读）。**12.3s ≈ 10.0s（首块冷却剩余相位）+ 1.9s（三块相位错开）+ ≤0.95s（查询→DOM）**。停止确认链（点击→协调器 failed）本身仅 3.4~4.3s，与冷却窗等待**串行叠加**而非并行利用。

**十二个字：不是查不到，是不让查（冷却未到点）。**

---

## 一、更新链逐段 file:line 表

### 1.1 渲染面（DOM ← 计数）

| 段 | file:line | 说明 |
|---|---|---|
| 组头计数源 | `cherry-studio-v1.9/src/renderer/src/pages/home/Messages/Blocks/DelegationGroup.tsx:33-34` | `isSettledDelegation` = status ∈ {DONE, FAILED} |
| 「N 运行中」计算 | `DelegationGroup.tsx:61` | `running = delegations.filter(b => !isSettledDelegation(b)).length` |
| DOM 属性 | `DelegationGroup.tsx:212` | `data-delegation-running={running}`（探针锚点） |
| 组数据源 | `renderer/src/hooks/agents/useDelegatedSubagentBlocks.ts:23-37` | topic messages → blocks，`useMemo([messages, blockEntities])`——**任何块更新（含流式）→ 引用变化 → 下游 effect 重跑** |
| 分桶 | `renderer/src/pages/home/Messages/Blocks/index.tsx:218` | 同 parentDelegationId ≥2 块 ⇒ 组 |

### 1.2 块状态收口链（唯一写入者：runHygienePass 反查）

| 段 | file:line | 说明 |
|---|---|---|
| 反查链实现 | `renderer/src/pages/agents/AgentChat.tsx:232-378`（`runHygienePass`） | 对「活跃 + 有 childSessionId + 未 reconciled」块反查 |
| **触发源 A（块变更）** | `AgentChat.tsx:380-382` | `useEffect(() => runHygienePass(), [runHygienePass])`（依赖 delegatedBlocks） |
| **触发源 B（15s timer）** | `AgentChat.tsx:387-394` | `eligible` 时 `setInterval(runHygienePass, SELF_HEAL_LOOKUP_COOLDOWN_MS)`；无合格块自停 |
| **冷却窗（消耗段）** | `AgentChat.tsx:91`（`SELF_HEAL_LOOKUP_COOLDOWN_MS=15_000`）+ `:244-248`（`if (attemptNow - prevMeta.lastAttemptAt < 15_000) continue`；`lastAttemptAt` 于发起时写入 `:248`） | **每块独立 15s 冷却**——本报告点名的 12.3s 主体 |
| 反查发起 | `AgentChat.tsx:252-253` | `window.api.agentSessionStream.getGovernanceChildStatus(childSessionId, sessionId)` |
| **终态收口写入** | `AgentChat.tsx:275-293` | `settle=mapMadokaStatus(status)` 终态 ⇒ `:293 dispatch(updateOneBlock({status: FAILED/DONE, decision}))`；`:286 reconciledRef.add` |
| ！！！备选写入者 | `renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts:470-503`（`handleSubagentFinish` ⇒ DONE，finish 帧路径） | **停止路径无 finish 帧**（子会话被 abort）⇒ 停止场景不走此腿 |
| 中止副标写入 | `renderer/src/services/delegationAbort.ts:37-80`（`reconcileDelegationHumanAbort`） | 停 IPC `.then` 调；**只写 `failureReason='human_aborted'` + registry settle，不写 status**（L71-75）——**这是修复候选 1 的落点** |

### 1.3 停止动作侧（点击 → 协调器 failed）

| 段 | file:line | 说明 |
|---|---|---|
| 停止按钮处理 | `renderer/src/pages/agents/components/AgentSessionInputbar.tsx:391-447` | `abort()` fire-and-forget（`:397`）+ 对每个 running child 发 `interruptGovernanceChild`（`:406-427`）+ `.then` 调 `reconcileDelegationHumanAbort`（`:418`） |
| Abort IPC → 级联 | `main/services/agents/services/channels/sessionStreamIpc.ts:82-95` | `stopSessionCascade(sessionId)` |
| 单子停止 IPC | `sessionStreamIpc.ts:118-134` | `stopGovernanceChild` → 协调器 `stop` |
| 级联实现 | `main/services/agents/services/EurekaAgentService.ts:3449-3553`（`stopSessionCascade`） | registry 腿 + kernel 腿；逐子 `stopGovernanceChild`；outcomes 落 `:3541` |
| 单子停止实现 | `EurekaAgentService.ts:3314-3365`（`stopGovernanceChild`） | 第一停（桥治理 interrupt + pollBusy）→ unknown ⇒ 第二停（会话流端点 + `pollKernelSessionIdle`）；`:3352-3363` 回收 |
| 协调器状态机 | `main/services/agents/services/channels/ChildSessionCoordinator.ts:187-221` | `transition('stopping')` @194 → interrupt @199 → error ⇒ `unknown` @201；accepted + pollBusy idle ⇒ `failed(human_aborted)` @209 |
| **反查链（主进程）** | `EurekaAgentService.ts:2950-3014`（`getGovernanceChildStatus`） | 治理端点 `data.ok===false`（task 类）⇒ `:2985 settleTaskChildFromKernelTruth` |
| task 类对账 | `EurekaAgentService.ts:3068-3117` | ① 协调器终态 @3085-3098（**停止链完成后直接返回 failed/human_aborted，不发任何 HTTP**））；②/③ busy 腿 @3100-3105 |

### 1.4 关键 IPC 通道

- `window.api.agentSessionStream.getGovernanceChildStatus` ← `sessionStreamIpc.ts:102-111`
- `.../interruptGovernanceChild` ← `sessionStreamIpc.ts:118-134`
- `.../abort` ← `sessionStreamIpc.ts:82-95`
- preload 暴露对象 **`Object.isFrozen===true` 且属性不可写/不可 configurable**（本轮 recon 实测 `b6_1_recon.json`）⇒ 渲染层无法 monkey-patch IPC 观测；**桥 access log（`modules/模块0_核适配层/data/logs/bridge.log`）成为反查时间线的事实证据源**（每次 `GET /api/governance/child/<sid>/status` 一行）。

---

## 二、时间线对齐表

### 2.1 w6 正式轮（Run B，2026-10-06 23:15，证据 `wave/w6_p1p2_fixed_2315.json` + `rerun_summary.md` §7）

点击 = **23:16:03.770**（wall=1791299763.77）。三块 = `ses_eee36d1a7f…`(bg-a) / `ses_eee36d7abf…`(bg-b) / `ses_eee36dcc0f…`(fg-c)。

| 时刻 | 事件 | 来源 |
|---|---|---|
| 23:15:58.472 / 58.869 | bg-b 反查 ×2（建块后首查+补查） | 桥日志 |
| 23:15:59.146 | fg-c 反查（首查） | 桥日志 |
| 23:16:00.358 / 60.657 | bg-a 反查 ×2（首查+补查） | 桥日志 |
| **23:16:03.770** | **点击停止** | w6 JSON |
| 23:16:04~08 | 停止链：治理 interrupt ×3（P3 bridgeOk=false）→ 第二停（会话流 interrupt ×3 + busy 确认）→ 协调器 failed ×3；`F20-E1 cascade stop` 落账 | 主日志 |
| ~23:16:08 | 停 IPC `.then` ×3 → `reconcileDelegationHumanAbort`（写 failureReason） | 推断（主日志 P1 completed 07/07/08） |
| **23:16:13.844** | **bg-b 查询**（= 58.869 + 14.975s）→ 翻转 3→2 | 桥日志 |
| 23:16:14.164 | fg-c 查询（= 59.146 + 15.018s）→ 翻转 2→1 | 桥日志 |
| **23:16:15.609** | **bg-a 查询**（= 60.657 + 14.952s）→ 翻转 1→0 | 桥日志 |
| 23:16:14.47 / 14.87 / 16.10 | w6 采样见 3→2 / 2→1 / 0（0.25s 粒度） | w6 JSON |

**12.329s = 点击(03.770) → 采样见「0 运行中」(16.10)。**

### 2.2 B6-1 复现 case1（2026-10-07 00:00:52.648 点击；证据 `wave/b6_1_probe2.json` + 桥日志）

| 时刻 | 事件 |
|---|---|
| 00:00:46.856 / 47.337 | fg-c 反查×2（首查相位） |
| 00:00:48.647 / 49.078 | bg-b 反查×2 |
| 00:00:51.779 / 52.197 | bg-a 反查×2 |
| **00:00:52.648** | **点击**（ready 后立即；点击距首查相位 0.45~5.3s） |
| 00:00:52~56.1 | 停止链（同构）；`cascade stop` 落账 00:00:56，outcomes 3× failed/human_aborted；**P1 completed 分裂**：bg-b/bg-a 以 `state:'unknown'` 于 @52 返回（两停在该调用内均未确认，轮询窗耗尽）⇒ 渲染层 `.then` 落空；fg-c `failed` @56（.then 成功写 failureReason——采样器实证：rnzk failureReason=human_aborted @dt4.17，而 4wbhnbeu/kmr6wy6s 全程 failureReason=None） |
| **00:01:02.655** | fg-c 查询（= 47.337 + **15.318s**）→ 块 failed @62.877（**+0.22s**）→ 组头 3→2 |
| **00:01:04.735** | bg-b 查询（= 49.078 + **15.657s**）→ 块 failed @64.926（+0.19s）→ 2→1 |
| **00:01:07.670** | bg-a 查询（= 52.197 + **15.473s**）→ 块 failed @68.615（+0.95s）→ 1→0 |

case1 的 `decision` 原文：**「核态对账：task 类子会话被人类中止（协调器观测）」**——直接印记 `settleTaskChildFromKernelTruth` 的协调器腿（`EurekaAgentService.ts:3090-3097` 文案）。

### 2.3 消耗段分解（点名的「哪一段吃掉时间」）

| 段 | w6 Run B | B6 case1 | 性质 |
|---|---|---|---|
| A. 点击 → 停止链完成（协调器 failed / cascade 落账） | 3.4~4.3s | 3.4~4.3s（56.1-52.6） | **主进程停链**（与块收口并行，但收口链不等它） |
| B. 点击 → 首块「冷却到点」 | **10.07s**（03.770→13.844） | **10.01s**（52.648→62.655） | **渲染层 15s 冷却窗剩余相位（主消耗段）** |
| B'. 三块相位错开 | 0.32 / 1.44s | 2.08 / 2.94s | 各块独立冷却相位 |
| C. 查询请求 → 块 status 翻转 → DOM | 0.22~0.95s（每块） | 0.19~0.95s | 快：协调器腿本地读（无 HTTP 网络腿） |
| **合计（归零时刻）** | **12.33s**（首查 10.07 + 错开 + 翻转） | **15.97s**（首查 10.01 + 错开 5.0 + 翻转） | 不稳定来源 = 点击时刻 vs 各块冷却相位 |

**不稳定性的解释（5.3s / 12.3s / >15.7s 三观测同构）**：点击瞬间各块距其「上次反查」的间隔决定剩余等待（最大 15s）。w6 22:33 轮点击时某块冷却剩 5.3s ⇒ 5.3s 归零；Run B 首块剩 10.07s；Run A >15.7s（首块冷却剩 >15.7s 或不稳定触发）。

### 2.4 差异对照 case2：自然完成路径（`b6_1_probe2.json` case natural_done）

| 时刻 | 事件 |
|---|---|
| 00:01:32.514 | fire（1 子任务 sleep 12s） |
| 00:01:38.83 / 38.91 | 子会话核消息创建（user / assistant 第一步） |
| 00:01:39.007 / 39.785 | 反查×2（建块期） |
| 00:01:54.312 | **子会话核回合完成**（最后 assistant `time.completed`） |
| 00:01:55.612 | 反查（= 39.785 + 15.83s，冷却到点） |
| **00:02:00.518** | **块 writing→done**（= 核完成 + 6.2s） |

- 对照意义 ①：**自然完成也会被 15s 冷却节奏支配**（38.8→55.6 间隔 15.8s 的查询）；② 但自然完成块最终 done 时点（核完成 +6.2s）**早于下一次冷却窗口**（55.6+15=70.6）⇒ **done 不是本次反查写入**，推断为 finish 帧（SSE 合成器）延迟到达（+6.2s，未采 decision 佐证——器械缺口，见 §八）；③ **停止路径无 finish 帧**（子会话被 abort），只能等反查——这就是停止路径比自然路径更坏的结构原因。
- 附带证据：F19 note §5.6-6 已登记「主视图 L1 块约数十秒后经核态对账转 done」——与本案同链。

---

## 三、根因假设（含支撑证据与反证条件）

### H\*（主根因，采纳）：冷却窗无豁免 + 停止确认不驱动收口

**假设**：停止点击后，块收口的唯一写入链 = `runHygienePass` 反查；该链受「每块 15s 冷却」节流（`AgentChat.tsx:91/:244-248`）。停止动作（Inputbar 的 `interruptGovernanceChild` → `reconcileDelegationHumanAbort`）**只写 failureReason，不写 status**（`delegationAbort.ts:71`），故收口必须等「上次反查 +15s」且被下一次 pass 触发（pass 触发存在 ~1s 级节奏，见 §五-J3）。

**支撑证据（六锚）**：
1. w6：三块「点击前最后查询 → 点击后首查」= 14.975 / 15.018 / 14.952s（桥日志）。
2. case1：三块同差 = 15.318 / 15.657 / 15.473s（桥日志）。
3. 六锚全部 ≈15.000s±0.66（J1 判据，红先证有效）。
4. 查询→翻转 0.19~0.95s（J2 判据）⇒ 查询链不是消耗段。
5. 停止链完成时刻（cascade 落账 56.x / P1 completed）远早于首块收口（62.877）⇒ **协调器早已 failed 却闲置等待**（`settleTaskChildFromKernelTruth` ①直接返回，无网络）。
6. 点击后 store entities 变化以 ~1s 节奏持续（case1 change-ticks 28 次/25s）⇒ pass 触发不缺；缺的是**冷却到点**。
7. **渲染层中止副标链的竞态落空实证**：case1 中 bg-a/bg-b 的 `.then` 以 unknown 提前返回、无第二次通知（failureReason 全程 None），而协调器最终 failed——即「停止事件驱动的收口」在当前链路上本就只覆盖部分块（3 块中 1 块），**即使不看冷却窗，现行 .then 单点收口也不完整**。

**反证条件**：
- ① 若任一复现中观测到「停止后首查 − 该块前次查询 < 14.0s」（冷却被绕过/豁免），则 H* 不成立；
- ② 若「收口后」归零仍 >5s（在 H* 修复后），则另有第二名约束（候选：协调器 failed 晚于级联落账 / 块被 restore 重建打回 / 停 IPC .then 迟到）；
- ③ 若某块查询→翻转 >2s（负载场景），则查询链亦需加速。

### H2（次要假设，未采纳为主因）：查询执行慢

**否**：查询→翻转 ≤0.95s；停止场景查询走协调器腿（无 HTTP）；`decision` 文案证实路径。

### H3（次要假设，未采纳）：触发源缺失

**否**：change-ticks 实证 ~1s 节奏；冷却到点后 0.3~0.7s 内被查到（case1 三锚 +0.318/+0.657/+0.473）。

---

## 四、修复候选 + 修面归属 + 与 F19 关系

### 4.1 候选（按推荐序）

**候选 1（首选·最小改动·F20 写面）：「停止确认即收口」**
- 落点：`renderer/src/services/delegationAbort.ts:66-79`——`isHumanAborted(snapshot)` 成立时（协调器已落 failed/human_aborted），对匹配块**除 failureReason 外同时写终态**：
  - 若块当前为活跃态（WRITING / UNKNOWN 等）⇒ `dispatch(updateOneBlock({ status: FAILED, decision: '人类中止' }))` + `persistDelegationBlockFields`；
  - 已有终态（DONE/FAILED）不覆盖（沿用禁降级语义）。
- **覆盖条件（本次实证，必须纳入设计）**：`reconcileDelegationHumanAbort` 现行触发点（停 IPC `.then`）**存在竞态落空**——case1 实证：bg-a/bg-b 的 IPC 响应在点击后 <1s 即以 `state:'unknown'` 返回（两停在该调用内未确认，轮询窗耗尽），此刻协调器尚未 failed ⇒ `isHumanAborted` 为 false ⇒ **不写、且无第二次 .then**（其后协调器由级联/后续路径落 failed，渲染层不再被通知）。因此候选 1 不能止于「.then 单点收口」，须叠加以下之一：
  - **1c（自包含，推荐给 B6-2 先试）**：`.then` 内对该 child **轮询 lifecycle 至终态**（如 500ms×10 上限，fail-soft），未知态时继续等第二停/级联完成——上限内覆盖全部块；
  - **1b/3**：主进程（级联完成后）推终态帧——架构解，见候选 3。
- 预期效果：归零时刻 ≈ 停 IPC `.then`/轮询发现时刻 = **点击后 ~4.0~5.0s**（case1 级联落账 00:00:56 即 3.4s；轮询 ε 后再收口），且**稳定**（不再依赖冷却相位）；逐块 3→2→1→0。
- 残留 gap：人类裁决「1~2s 可接受」——候选 1+1c 后 ~4~5s 仍超；**2s 内的达成需叠加候选 2（停链压缩）与/或中间态**。
- 风险：`delegationAbort.ts` 的注释（L19-35）声明「失败副标生产者只写 failureReason」的字段分包约定——需在变更档更新约定（改为「中止确证 ⇒ 收口 FAILED」），并给「只对活跃态块写」护栏；测试面：`DelegationAbortBadge.test.ts` / `BlockFieldLevelIdempotency.test.ts` 需连带更新（先红后绿）。

**候选 2（叠加·主进程侧·F20 写面）：「task 类子会话直走会话流端点」**
- `stopSessionCascade`/`stopGovernanceChild` 对「无上交记录」的 task 类子会话，第一停（桥治理端点 interrupt，对 task 类注定 `bridgeOk=false`）可短路或并行，直接走第二停（会话流端点+idle 确认），压缩停链 3.4s → ~1.5s（对照 case1 桥日志：第一停占 52.6~55.3）。
- 归属：`main/services/agents/**`（F20 写面）。

**候选 3（架构解·与 F19 邻接）：「停止完成推终态帧」**
- 主进程在 `stopSessionCascade` / 各子 stop 完成时，经 turn 发射器 / `agentSessionStream` 帧向渲染层推「child 终态」帧 → 渲染层收口。**与 F19 R4c 的「活跃 turn 发射器路由」是同一机制底座**（复用即可），但触及主进程-渲染帧协议，需与 F19 协调设计。
- 归属：主进程（F20 写面）+ 渲染层（与 F19 邻接）——**共享面**。

**候选 4（不推荐单独用）**：停止时清/豁免 15s 冷却——冷却 `lastAttemptAt` 在 AgentChat 组件内 ref，跨组件无法触达（Inputbar 无法碰）；若为此提升状态会造成更大改动面，且仅解决「更早发起查询」，不解决「停止链 3.4s 内无收口」。备选意义：可作为候选 1 的补充（若停链已快而冷却仍拦）。

### 4.2 修面归属

| 候选 | 文件 | 写面 |
|---|---|---|
| 1 | `renderer/src/services/delegationAbort.ts`（+ 测试） | **F20 写面**（renderer/**）；与 F19 在飞文件不重叠 |
| 2 | `main/services/agents/services/EurekaAgentService.ts` | F20 写面（main/services/agents/**）；**与 F19 R4 已闭合文件同文件**（需查 F19 是否有新批触碰——当前 R4 已闭合，若观察项 #4 批触碰该文件需串行） |
| 3 | 主进程 + `subagentCallbacks.ts` 帧处理 | 主进程 = F20 写面；渲染帧处理 = 与 F19 域邻接（**共享**） |

### 4.3 与 F19 R4c 的关系（重要更正）

- **R4c 已不是「在飞」**：`f19 tasks.md:122` = 「R4 live 闭环已完成（R4a/R4c PASS：登记 0.80/0.41s、L1 块 1.81s、L2 块三面齐产）」；运行实例已加载 R4 构建（22:18 主进程启动 + 23:03 live 验证 + 23:15/00:00 我们的观测窗口内 `delegation hot watch started` 在场）。**本报告 12.3s 的观测是在 R4 修复已加载的构建上取得的**。
- **不同源判定**：R4c 修的是「出生/登记/嵌套呈现」（投递腿淤塞 ~11.6s 的**登记延迟** + L2 块补产）；本案修的是「**终止**收口被渲染层 15s 冷却窗拦」——两者在链路上不相交（反查不经 GES 投递腿，经渲染层→主进程 IPC + 协调器本地读）。
- **邻接点 ①**：R4c 的「1s 热扫 / turn 发射器」机制 = 候选 3 的实现底座（若做「终态推送」，复用该机制，勿另造第二套）。
- **邻接点 ②（串行警示）**：F19 的「观察项 #4 另起修复批」疑似在飞——23:51+ 有 `f19-e9r4b-live-dedup` 探针持 CDP 锁（23:59 我方按 600s 陈旧规则接管），00:01:15 观测到「Governance child session already registered (idempotent hit)」+ 本例一块（rnzk40u7）在收口后 **dt 22.9s 被改回 writing**（疑似 restore 补产 fail-open 重建 / 并发探针扰动）。**该批触碰 `subagentCallbacks.ts`（R4a-3 占位检查）——与候选 1（`delegationAbort.ts`）不同文件；但「停止收口后的块不得被 restore 重建打回」是跨 F19/F20 的版本序治理点**（禁降级语义的延伸），建议在 B6-2 开工前与 F19 对齐该边界。
- 文件级串行纪律：候选 1 若要动 `subagentCallbacks.ts`（否——不动）；候选 3 若要动该文件，需与观察项 #4 批串行。

---

## 五、差异实验与红先证

### 5.1 差异实验（区分性对照）

| 实验 | 结果 | 区分结论 |
|---|---|---|
| w6 三观测（5.3s / 12.3s / >15.7s 不同相位） | 同一机制、不同点击相位 → 不同等待 | 排除「固定延时」类假设（如固定 12s 管道），支持「冷却相位决定」 |
| case1 复现（六锚之一 + 1s 触发节奏） | 冷却到点后 0.3~0.7s 即查 | 触发源不缺（H3 否） |
| case2 自然完成对照 | 收口也吃冷却节奏，但 finish 帧兜底（核完成 +6.2s done）；停止路径无此兜底 | H\* 的「停止特化」成立（缺推送 + 冷却拦） |
| IPC 冻结 recon（`b6_1_recon.json`） | contextBridge 对象 frozen ⇒ 渲染层不可插桩 | 迫使使用桥 access log 作为独立证据源（反而是更强的第二证据源） |

### 5.2 红先证（`b6_1_redfirst.py` / `.json`，两跑制）

| 判据 | RED（反事实） | GREEN（实测） | 有效 |
|---|---|---|---|
| J1「停止后首查 = 前次查询 + 15.0s（±1.0s 标定：触发节奏 ≤1s）」 | PASS（10s 假设被拒） | PASS（6 锚） | ✓ |
| J2「查询→翻转 ≤1.0s」 | PASS（人为 +8s 被拒） | PASS（0.19~0.95s） | ✓ |
| J3「触发节奏 ≤1.5s」 | PASS（5s 间隔序列被拒） | PASS（中位数 ~1.0s） | ✓ |

### 5.3 I7 器械自检（观测动作发生性）

- 采样器：samples=94 / entChanges=29 / msgsChanges=6（页面内 250ms 采样确实发生）✓
- 点击：`found:true`（x=891.5,y=565.5）✓
- 桥日志：本跑 9 条 per-child status 行可见（46.856~67.670）✓
- 场景就绪：3 子会话 + busy≥2 + 委派 DOM + 暂停钮 ✓
- 进程类：5173/9333/4096/8770 owner + healthz 200 ✓
- **缺口（如实登记）**：case2 的 `child_kid` 未捕获（gate kernel-scan 误将子会话核 id 当主会话核 id）⇒ case2 busy 通道未达（已用核消息 time.completed 替代，语义等价登记）。

---

## 六、三态框架素材初判（供 B6-4）

**现状：无中间态呈现。**
- 文本面：点击后「停止中 / 正在委派」全程 0 命中（w6 STALL_JS 证据）；组头「N 运行中」不变直至收口。
- 数据面已有货：
  - 协调器 `stopping` 态已实现（`ChildSessionCoordinator.ts:194`；`getGovernanceChildLifecycle` 已能返回 `state:'stopping'`；主日志 `unifiedState:'settling'` 已在流）；
  - 渲染层 `subagentStateRegistry` 词表**无** stopping/settling 投影（当前仅 running/等），`useRunningChildSessions` 投影不含「终止中」维；
  - Inputbar 触停处（`AgentSessionInputbar.tsx:403-427`）天然持有「本回合已发停止」的局部上下文（runningChildren 列表）。
- **最小挂点（若 B6-4 决定做「终止传递中」）**：
  1. `delegationAbort.ts` 的停 IPC `.then` 已有「协调器快照」——中间态可在此前置标记（**但不该晚于点击 ~立即**——更早的源是 Inputbar 触停瞬间）；
  2. `SubagentBlock.tsx:61-63` 的 `isWriting = !isDone && !isFailed`（文案「委派中」）→ 可依「settling」投影显示「终止命令传递中」；
  3. `DelegationGroup.tsx` 组头可仿 `FailureBadge`（:149-154）加「终止中」徽标；
  4. 数据源建议 = 「点击后渲染层本地置 settling（Inputbar 发起时）」∪「协调器 stopping 态（反查/lifecycle 返回）」双源——简单起步用前者（不依赖 IPC 往返）。
- **与 1~2s 感知的关系**：中间态在点击瞬间呈现（<100ms），终态收口（候选 1 后 ~4s；叠加候选 2 后 ~2s 级）——「1~2s 可接受」可由「中间态 + 快速终态」共同满足。

---

## 七、修复候选汇总（供主线程裁）

1. **B6-2 最小修**（候选 1）：`delegationAbort.ts` 停止确证即写 FAILED（+ 只对活跃态块 + 测试更新）→ P1' 从 10~16s 收敛到 ~4~5s，且稳定。
2. **可选叠加**（候选 2）：task 类直走会话流端点，停链 3.4s → ~1.5s。
3. **架构解**（候选 3）：停止完成推终态帧（与 F19 R4c 发射器机制同底座）——建议与 F19 协同设计，不在 B6-2 单批吞。
4. 候选 1+2 落地后复跑 w6（B6-3）：预期 G1 判定达到「首个块 ≤2s、全归零 ≤2.5s」或接近；若仍差，用候选 3。

---

## 八、未独立验证项清单

1. **触发源本体未钉死**：点击后 ~1s 节奏的 entities 变化来自哪个组件（候选：R4c 热扫帧 / 其他周期更新 / 流收尾）——只证「存在 ≤1.5s 触发」，未证来源；不影响主根因（冷却窗为主拦点）。
2. **case2 的块 done 写入者**：推断 finish 帧（未采 decision 佐证、未捕获帧本身）；「核完成 +6.2s」的 6.2s 构成未拆（桥合成器延迟 vs GES 腿）。
3. **case2 child_kid 捕获失败**（gate 误判）——器械缺口，已如实登记。
4. **rnzk40u7 收口后回退 writing（dt 22.9s）**：疑似并发探针（`f19-e9r4b-live-dedup`）或 R4a restore 补产 fail-open 重建；未独立归因。**若成立，会直接影响 B6-3 G1 复跑判读**（收敛后采样到回退会被判滞留）——建议 B6-3 前与 F19 对齐该形态。
5. **停 IPC ok=false（unknown）时的「停止失败」toast 可能性**：case1 中 bg-a/bg-b 第一停返回 `ok:false`（`sessionStreamIpc.ts:130` 语义 = 未确证），Inputbar `.then`（`:413-415`）在 `ok===false` 时 `message.error`——但级联第二停随后会落 failed；UI 是否误弹未实测（w6/人类活测未报）。登记待查。
6. **Run A（w6 20:5x，>15.7s 未收敛）**未复跑核实其锚——仅用模型解释（冷却相位）。
7. **修复候选效果未验证**（属 B6-2/B6-3 范畴）。

---

## 九、附：证据文件索引

| 文件 | 内容 |
|---|---|
| `test_reports/f20_live/b6/b6_1_probe.py` + `wave/b6_1_probe.json` | 探针 v1（case1 因核瞬断失败；case2 首版数据：writing→done 41.3s 观察） |
| `test_reports/f20_live/b6/b6_1_probe2.py` + `wave/b6_1_probe2.json` | 探针 v2（两跑成功；250ms 采样器 + 桥日志增量 + 主日志增量） |
| `test_reports/f20_live/b6/b6_1_analyze.py` | 离线时间线提取（块翻转 / 组头变化 / change ticks） |
| `test_reports/f20_live/b6/b6_1_redfirst.py` + `b6_1_redfirst.json` | J1/J2/J3 红先证两跑（全有效） |
| `test_reports/f20_live/b6/b6_1_recon.py` + `wave/b6_1_recon.json` | IPC 可插桩性 recon（frozen 实证） |
| `test_reports/f20_live/b6/_log_window_runB.jsonl` | w6 Run B 主日志窗口（3231 行，含 §5.5 闸门 warn 时序） |
| 桥日志 | `modules/模块0_核适配层/data/logs/bridge.log`（per-child status 请求 = 反查时间线事实源；w6 窗口 23:15:58~16:15 / case1 窗口 00:00:46~01:07） |
| w6 正式证据 | `test_reports/f20_live/wave/w6_p1p2_fixed_2315.json`（SHA256 `805C5552…74C7A`）+ `rerun_summary.md` §7 |
