# INT-W15 · V2 TerminalView confirmed fact 的 run 维度覆盖门设计

- 叶：`INT-V2-GATE`（W15；**设计 only**：不改产品代码、不跑 live、不写 public/current-note）
- 日期：2026-11-16
- 证据基线（只读）：模块12 `terminalViewFact.ts` / `isObjectModel.ts`、cherry `useClusterTerminalFacts.ts` / `terminalFacts.ts` / `clusterTerminalFactsStore.ts`、V2 契约 `session_state_view.schema.json` / `terminal_view.schema.json`、f39 spec、W14 矩阵
- **未自闭合声明**：本文只给设计、判据与缺口审计；不宣称 INT / F701-a / FC5 / R14 闭合，不宣称实现完成，不含 live 证据。
- **写面**：仅 `test_reports/f701a/integration/int_w15_20261116/**`。

---

## 一、问题陈述与证据链（W14 已确认事实）

### 1.1 已确认事实（引用 W14 + 本轮代码复核）

| # | 事实 | 证据 |
|---|---|---|
| F1 | V2 confirmed fact 在 hook 内**持久合并**（duplicate / 离开 `/active` / 本轮无 terminal 均保留） | `useClusterTerminalFacts.ts:139-152`（`mergeV2Facts`）、`:333`（`setV2Facts(prev => mergeV2Facts(prev, updates))`） |
| F2 | V2 fact **无 run 维度**：构造时显式写 `runStartedAt: null` / `runId: null` | `useClusterTerminalFacts.ts:87-88`（`toClusterTerminalFact`） |
| F3 | V2 fact 在最终投影中**无条件覆盖** f39 fact（`{ ...baseFacts, ...v2Facts }`），该覆盖点**未调用任何 run 有效性门** | `useClusterTerminalFacts.ts:453-456` |
| F4 | f39 侧 run 门已存在且是"所有消费面统一有效性门" | `terminalFacts.ts:90-107`（`isTerminalFactActiveForRun`）、`:368-375`（`terminalFactOf`） |
| F5 | 同一 cherry `childSessionId` 可被重新委派为新 run；旧 run 的终止事实**不得**压制新 run（f39 R8 E4 已为该语义做过修复） | `terminalFacts.ts:8-16`；f39 spec §2.0 第 5 条（"terminalFacts 保持 sessionId 键 + runId/runStartedAt 有效性门"） |
| F6 | W14 台账已登记该残余："V2 fact has no run dimension; old confirmed fact can conservatively suppress a re-dispatched run until new terminal_id" | `test_reports/f701a/integration/int_w14_20261116/int_matrix_w14.json:47` |

### 1.2 两条独立缺陷（必须分开处理，不能只补一条）

- **D1｜事实侧缺 run 归属**：V2 fact 的数据结构没有可用的 run 标识（F2），因此无法执行 `fact.runId === currentRunId` 的权威比较。
- **D2｜消费侧绕过门**：即使将来 D1 修好（fact 带上 `runStartedAt/runId`），当前覆盖点是裸合并（F3），**仍不经过** `isTerminalFactActiveForRun`，旧 fact 照样压制新 run。

> 结论：**只修 D1 不修 D2 = 无效**；**只修 D2 不修 D1 = 只能退化为时间启发式**（见 §三/§五）。设计必须同时覆盖两者。

### 1.3 反例时间线（旧 run fact 不得压制新 run）

```
10:00:00  run#1 开始（cherry childSessionId = K）
10:05:00  run#1 terminal confirmed → V2 fact F accepted
          { key=K, terminalId=t1, endedAt=confirmed_at=10:05:00.000Z,
            runStartedAt=null, runId=null }
10:05:03  同一 K 被重新委派 → run#2 开始
10:05:05  /state 对 K 返回 state=running, terminal.confirmed=false（schema 强制）
10:05:10  UI 仍读 entry(K)=F（持久合并未失效）→ 最终投影 v2Facts 覆盖 baseFacts
          ⇒ 树/详情/活动把 run#2 显示为「已终止」= 旧 run fact 压制新 run（缺陷）
```

对照期望：run#2 活跃期间不得出现基于 F 的终止展示；F 应保留为历史（`supersededAt`）而不是删除。

---

## 二、数据源可得性审计（只读；逐字段）

### 2.1 V2 契约面（权威字段集）

`public/schema/terminal/session_state_view.schema.json` required 字段：
`schema_version, session_id, state_seq, state, active, active_executor, last_event_seq, last_event_id, terminal, terminal_confirmed, accepted_at, confirmed_at, fencing_token, lease_valid, unavailable_reason, source, stale, observed_at`
（`session_state_view.schema.json:8-27`）

`public/schema/terminal/terminal_view.schema.json` required 字段：
`schema_version, session_id, status, transaction_id, terminal_id, terminal_event_id, reason, cause, error_code, forced, accepted_at, terminal_at, confirmed_at, seq, fencing_token, scope, cascade, integrity, confirmed, source, stale, observed_at`
（`terminal_view.schema.json:20-43`）

**关键事实：两份契约均无 `run_id` / `run_started_at` / `runId` 字段**（全文无匹配）。V2 侧不存在可直接消费的 run 标识。

### 2.2 契约不变量（可作为门的结构性证据）

- `state ∈ {idle, running, stopping}` ⇒ `terminal_confirmed === false` ∧ `terminal.confirmed === false` ∧ `terminal.status !== 'confirmed'`（`session_state_view.schema.json:225-259`）
- `state === 'terminal'` ⇔ `terminal.status==='confirmed' ∧ integrity==='verified' ∧ terminal.confirmed===true ∧ active===false`（`:164-199`、`:262-290`）
- `source === 'bridge_compat'` ⇒ 不得声称 confirmed（`:353-372`）

⇒ **`/state` 的 `state` 字段本身可作为"当前 run 未终止"的结构性证据**（前提：`stale === false`）。这为 §四 状态机提供了一条不依赖 runId 的正向判据。

### 2.3 映射层（模块12）— run 字段不存在

`modules/模块12_集群树可视化/src/domain/terminalViewFact.ts`：

- 入参 `SessionStateTerminalLike`（`:33-42`）只有 `status/confirmed/integrity/source/terminal_id/terminal_event_id/reason/confirmed_at`，**无 run 字段**。
- 输出 `TerminalFactLike`（`:45-52`）只有 `terminalId/terminalEventId/state/endedAt/reason`，**无 run 字段**。
- `endedAt` 只取 `confirmed_at`（`:12-14`、`:125-127`），显式禁止 `accepted_at`/`now()` 冒充。
- `completed` 被显式 withheld（`:14-17`、`:117-124`）——归 completed owner 决策（见 `INT_COMPLETED_OWNER_DECISION.md`）。
- 接受门 `applyTerminalView`（`isObjectModel.ts:479-504`）：`status=confirmed ∧ confirmed ∧ integrity=verified ∧ source=kernel ∧ terminal_id 非空 ∧ 首次见到`。

⇒ **模块12 域层当前无法产出 run 维度**；任何 run 门必须发生在 cherry hook 的合并/投影步，或先扩展域层契约。

### 2.4 消费侧（cherry hook / store）

- `toClusterTerminalFact`：`runStartedAt: null, runId: null`（`useClusterTerminalFacts.ts:87-88`）。
- 持久合并 `mergeV2Facts`：只增/覆盖，不删、不判 run（`:139-152`）。
- 最终覆盖：`return { ...baseFacts, ...v2Facts }`（`:453-456`），**无门**。
- 共享 store 的 f39 投影会调用 `terminalFactOf`（`clusterTerminalFactsStore.ts:149-160`），但 **V2 facts 不经过该 store 的 `project`**，因此共享 store 的门管不到 V2。
- 现有测试 fixture 明确 `runStartedAt: null, runId: null`，且 `mergeV2Facts` 用例（H14-S1..S7）**没有任何 run 维度用例**（`useClusterTerminalFacts.v2key.test.ts:29-34,56-104`）→ 测试盲区确认。

### 2.5 f39 run 证据链（现有可用机制）

- 类型：`TerminalFact.runStartedAt` / `runId` / `supersededAt` / `supersededBy`（`terminalFacts.ts:19-34`）。
- 门：`isTerminalFactActiveForRun(fact, runStartedAtMs, activeRunId)`（`:90-107`）
  - `supersededAt` → inactive；
  - 两侧 runId 都有 → 相等才 active；
  - 否则回退时间门：`runStartMs <= endedMs` → active；任一不可解析 → **保守 active（fail-closed）**。
- 当前 run 证据来源（均按 **cherry childSessionId** 为键）：
  - `live-start`：`subagentCallbacks.ts:910`
  - `block-createdAt`：`useSubagentRunning.ts:120`、`useRunningDelegatedSessions.ts:99`
  - `reuse-run-start` + `new-run` runId：`ClusterTreeTrigger.tsx:1395,1398`
  - `restored-running-authority`：`subagentCallbacks.ts:622`
- **键空间一致**：`noteRunStartEvidence` / `noteRunIdEvidence` 的 id 与 `blockCreatedAtOf` 匹配的 `block.childSessionId`、V2 `cherry_session_id` 同为 cherry child session id（`useClusterTerminalFacts.ts:94-104` vs `clusterTerminalFactsStore.ts:58-89`）。⇒ **可直接用 f39 证据门 V2 fact**，不需要另建证据链。

### 2.6 逐字段结论表

| 候选字段 | 来源（现状） | 可得性 | 时序可靠性 | 能否作 run 等价键 | 结论 |
|---|---|---|---|---|---|
| `runId` | V2 契约**无此字段**；f39 有类型与 map，但 V2 fact 写 null | V2 侧 **不存在**；f39 侧条件存在 | f39 侧由 renderer 合成（spec §2.0.1 冻结格式 `run:<sessionId>:<startedAtMs>:<seq>`），非核权威 | 仅当两侧同源才可用 | **UNDECIDABLE**（V2 侧缺失；需契约/生产端补） |
| `runStartedAt` | V2 契约**无此字段**；f39 map 有 | V2 侧不存在；f39 侧条件存在 | 可在 fact 到达后迟到（live-start / block createdAt / reuse 证据），存在竞态 | 只能做时间比较，非等价键 | **UNDECIDABLE**（不可伪造；见 §6 禁止 stamp） |
| terminal fence（`fencing_token`） | V2 `terminal.fencing_token` / `active_executor.fencing_token`（schema required） | 存在 | 核侧生成，可信；但语义是**执行器租约 fencing**，不是 run 身份；终态时当前 run 无 fence 可对标 | 否 | **不可用**（语义不匹配；除非 owner 定义 run↔fence 映射，当前 UNDECIDABLE） |
| `accepted_at` | V2 terminal / state（confirmed 时非空） | 存在 | 核侧时间；是"终止事务被受理"时刻，早于 confirmed_at，不是 run 起点 | 否（可作弱下界） | **仅辅助**，不足以归属 run |
| `confirmed_at` | V2 terminal（confirmed 时非空） | 存在 | 核侧终结时刻；已被 `endedAt` 采用 | 否；可作**已结束**时间锚 | **可用作时间门**（与 run 起点跨时钟域比较，见 §5.3 边界） |
| `terminal_id` / `terminal_event_id` | V2 terminal | 存在 | 每个终止事务唯一；K-11 首见去重 | 否（是 fact 身份，不是 run 身份） | **可作"新事实"信号**；不能证明同 run |
| `state` / `stale` | V2 `/state`（required） | 存在 | 桥侧读取时刻；`stale=true` 表示不可信 | 否 | **可用作结构性证据**（`running/stopping` ⇒ 当前 run 未终止；`terminal` ⇒ 当前确认终止） |
| `state_seq` / `last_event_seq` / `seq` | V2 | 存在 | 会话内有序；跨 run / 重启可比性未定 | 否 | **UNDECIDABLE**（排序可以，归属不行） |

> 纪律：表中标 `UNDECIDABLE` 的字段，本文**不伪造**其可得性；owner 需补什么见 §七。

---

## 三、状态机设计（每状态：fact 是否可用 / 是否合并 / 是否显式 withheld）

> 记：`K` = cherry childSessionId（V2 fact key）；`F` = 该 key 的 V2 持久 fact；`R` = f39 run 证据（`currentRunStartOf(K)` / `currentRunIdOf(K)`）；`S` = 本轮 `/state` 对 K 的观测（`state` / `stale` / `terminal`）。

| 状态 | 识别条件 | fact 可用 | 合并（覆盖 base/live 投影） | withheld | 处理 |
|---|---|---|---|---|---|
| **no-run** | `R.runStart==null ∧ R.runId==null`，且 S 未观测到 K（或从未在 `/active` 复现）；**不存在任何 run 记录** | 未证明 | **否**（默认极性，见 §6） | **是**（保留历史，标 `runAffiliation:'unmapped'`） | 不猜；等 run 证据或同轮 `/state` 复确认 |
| **active-run** | ① `F.runId === R.runId`（两侧非空）；或 ② **同轮复确认**：`S.stale===false ∧ S.state==='terminal' ∧ S.terminal.terminal_id===F.terminalId`；或 ③ 时间门：`R.runStart!=null ∧ F.endedAt >= R.runStart` 且无新 run 正证据 | **是** | **是** | 否 | ③ 标 `runAffiliation:'time-heuristic'`，soundness 见 §5.3 |
| **stale-fact** | ① 两侧 runId 非空且不等；或 ② `F.endedAt < R.runStart`（严格早于）；或 ③ `S.stale===false ∧ S.state∈{running,stopping}`（schema 保证 terminal 未确认）；或 ④ 已 `supersededAt`；或 ⑤ 同 key 出现更新的 terminal_id 事实 | 否 | **否** | **是** | 标 `supersededAt/supersededBy`，**保留历史不删除**；不得回写 running |
| **new-run** | 有正证据表明 K 已开始新 run（`reuse-run-start` / 新 run 块 / `S.state=running` / 新 runId）且晚于 F | 旧 F 否；新 run 的新 fact 待接受 | 旧 F **否**；新 fact（若 accepted）**是** | 旧 F **是** | 旧 F 进历史；新 fact 到达后按同 key 覆盖（见 §5.4） |
| **unknown** | 证据存在但**不可比**：`F.endedAt` 不可解析、`R.runStart` 不可解析、`S.stale===true`、JSON 形状非法、或时间比较落在跨时钟域无法判定区间 | 未证明 | **否** | **是** | 显式 `reason=run_gate:unknown(<detail>)`；不猜、不崩、不删 |

**状态优先级（求值顺序）**：`superseded/stale` > `active(同轮复确认/runId 相等)` > `stale(时间/state)` > `active(时间门)` > `unknown` > `no-run`。
（理由：新 run 的正证据必须先于任何"沿用旧 fact"的路径；否则旧 fact 会先被应用。）

**单调性**：stale/unknown 只改变"是否覆盖当前投影"，不改变事实存储；F 保留在持久集合与历史中，`supersededAt` 可逆性不做（终止事实不可逆，但可见性可随证据恢复——仅当后续出现同轮复确认/同 runId 证据时）。

---

## 四、PASS 判据（可机判）

### 4.1 判定函数（伪代码，纯函数；建议落模块12 domain）

```
decideV2FactRunGate(F, R, S, tolMs) -> {
  state: 'no-run'|'active-run'|'stale-fact'|'new-run'|'unknown',
  usable: boolean,          // 是否可作"当前 run 已终止"的证据
  merge: boolean,           // 是否允许覆盖 base/live 投影
  withheld: boolean,        // 是否显式 withheld（保留历史）
  reason: string,           // 机器可读原因码
  runAffiliation: 'runId'|'state-confirm'|'time-heuristic'|'unmapped'|'unknown'
}
```

```
if F == null                     -> state=no-run,   usable=false, merge=false, withheld=false (无 fact，不属门)
if F.supersededAt != null        -> state=stale-fact, usable=false, merge=false, withheld=true, reason='superseded'

// 1) runId 权威等价（两侧都必须非空）
if isId(F.runId) && isId(R.runId):
    if F.runId == R.runId        -> active-run(runId)
    else                         -> stale-fact(newer_run_id)

// 2) 同轮 /state 复确认（源结构性证据）
if S && S.stale === false && S.terminal && isId(S.terminal.terminal_id):
    if S.state == 'terminal' && S.terminal.terminal_id == F.terminalId
                                 -> active-run(state-confirm)
    if S.state in {'running','stopping'}
                                 -> stale-fact(state_not_terminal)

// 3) 时间门（仅在可解析时；tolMs 必须标定，见 5.3）
eMs = parseMs(F.endedAt)
rMs = R.runStartMs
if eMs != null && rMs != null:
    if eMs < rMs (超出 tolMs)     -> stale-fact(ended_before_run_start)
    else                         -> active-run(time-heuristic)   // 注意：非充分判据，见反例

// 4) 缺标识 / 不可比 / 乱序：不猜
if !isId(F.runId) && !isId(R.runId) && (rMs == null || eMs == null)
                                 -> unknown(missing_run_identity)
if S && S.stale === true         -> unknown(state_stale)
else                             -> unknown(not_comparable)
```

**不变量**：
- `usable ⇔ state==='active-run'`
- `merge ⇒ usable`（**禁止**未证明同 run 的 fact 覆盖当前投影）
- `withheld ⇒ 不删除 F`（历史保留，可复算）
- `state==='unknown'` 必须带 `reason`，不得退化为 `active` 或 `no-run`
- 门函数**不抛异常**、不改入参（纯函数）

### 4.2 PASS / FAIL 真值表（门实现的最小验收集）

| 用例 | 输入摘要 | 期望 state | 期望 merge | 期望 withheld |
|---|---|---|---|---|
| P1 同 run（runId 相等） | F.runId=r1, R.runId=r1 | active-run(runId) | true | false |
| P2 旧 run（runId 不等） | F.runId=r1, R.runId=r2 | stale-fact | false | true |
| **P3 顺序重派（关键回归）** | F.endedAt=10:05:00, R.runStart=10:05:03 | **stale-fact** | **false** | **true** |
| P4 同 run 时间门 | F.endedAt=10:05:00, R.runStart=10:00:00 | active-run(time-heuristic) | true | false |
| P5 观测到运行中 | S.state=running, terminal.confirmed=false | stale-fact | false | true |
| P6 同轮复确认 | S.state=terminal, terminal_id==F.terminalId | active-run(state-confirm) | true | false |
| P7 缺 run 标识且无复确认 | F.runId=null, R.runId=null, R.runStart=null | unknown | false | true |
| P8 已 superseded | F.supersededAt≠null | stale-fact | false | true |
| P9 时间不可解析 / 形状非法 | F.endedAt='not-a-date' | unknown | false | true |
| P10 重叠 run 且有 runId | F.runId=r1, R.runId=r2（时间上 F 晚于 r2 起点） | stale-fact | false | true |
| P11 重叠 run 且无 runId | F.endedAt 晚于 R.runStart，无 runId | active-run(time-heuristic) | true | **false**（**已知不可判**，见 4.3） |
| P12 新 run 的新 fact 到达 | 同 key 新 terminal_id | 旧 F stale，新 fact active | 新 fact 覆盖 | 旧 F withheld |

> P3 即"旧 run fact 不得压制新 run"的**机判反例**；P1/P10 证明 runId 门优先于时间门。

### 4.3 明确反例（时间门的非充分性，必须写入测试注释/设计残余）

**反例（重叠 run）**：

```
10:05:30  run#2 开始（K）
10:06:00  run#1 的 terminal confirmed（旧 run 收尾晚于新 run 起点）→ F.endedAt=10:06:00
```

- 时间门（`endedAt >= runStart`）→ `active-run` → **错误**地把 run#2 判为已终止。
- 只有 `F.runId !== R.runId` 能证伪。V2 侧当前 `runId=null` ⇒ 该形态 **UNDECIDABLE**。
- ⇒ 时间门只能"证明 stale"（`endedAt < runStart`），**不能证明同 run**。任选 `endedAt >= runStart` 即 `active` 是**保守取向**，必须显式标 `time-heuristic` 并在残余登记，不得声称 sound。

**乱序/时钟域**：`F.endedAt` 来自核（`confirmed_at`），`R.runStart` 可能来自 renderer（`live-start = Date.now()`，`subagentCallbacks.ts:910`）→ 跨时钟域。毫秒/秒级偏差可翻转边界结论。`tolMs` **不得拍脑袋**（popper-sword 标定纪律）：未标定前只允许 `tolMs=0` 并标 `boundary=UNDECIDABLE`；标定数据由 owner 提供（见 §七）。

### 4.4 门的落位（设计建议，不实施）

1. **纯函数落点**：建议放 `modules/模块12_集群树可视化/src/domain/`（与 `terminalViewFact.ts` 同域，零 I/O、可纯测）；cherry hook 仅消费。理由：域层已承载 V2→fact 的纯映射与接受门，run 门与其同层可避免第二套逻辑。
2. **必须替换覆盖点**：`useClusterTerminalFacts.ts:453-456` 的裸合并改为门控合并（仅 `active-run` 的 V2 fact 可覆盖 `baseFacts`）。
3. **持久层不改删除语义**：`mergeV2Facts` 保持"只存不删"，但增加 `supersededAt/supersededBy` 标记（或投影时算），避免历史丢失。
4. **触发依赖（关键实现细节）**：`noteRunStartEvidence` / `noteRunIdEvidence` 变化必须能触发 V2 门重算。现状在 shared 模式下 hook **不订阅** `subscribeTerminalFacts`（`useClusterTerminalFacts.ts:244-247` 仅 `!shared` 时订阅），且 store 在"有效 f39 集合未变"时可能不通知桶（`clusterTerminalFactsStore.ts:172-188`）→ **run 证据变化可能不引起重渲染**。owner 需补显式版本/订阅（不属本叶写面）。
5. **禁止做法**：不得在 ingest 时把 `currentRunStartOf(K)` 直接 stamp 进 `F.runStartedAt`——旧 fact 迟到时会被盖成"新 run 起点"，把 stale 伪装成 same-run（伪造证据）。门必须在**判定时**读当前证据。

---

## 五、失败关闭与极性（必须由 owner 裁决的一点）

任务口径要求："缺 run 标识 / 时序不可比 / 乱序 → withheld，不猜"。把它落到"是否覆盖当前投影"上存在一个**极性选择**，因为两种误判的可见代价不同：

| 极性 | 行为 | 误判方向 | 可见代价 |
|---|---|---|---|
| **A（本文默认，符合任务口径）** | 仅 `active-run` 可覆盖；`unknown/no-run` 一律 withheld | 可能把"确实已终止"的 K 显示为运行中 | UI 出现"假运行"（需 f39 路径/下一次复确认收敛） |
| **B（f39 legacy 对齐）** | `unknown` → 视为有效（fail-closed = 保留终止展示） | 旧 fact 可能继续压制新 run | 正是本设计的**目标缺陷** |

**依赖事实**：A 的"假运行"风险取决于 `/active` 是否持续包含 terminal 会话（若立即剔除，则 fact 只在接受轮被复确认一次，下一轮即 `unknown` → withheld → 可能闪烁）。该时序为 **S4 = UNDECIDABLE**（W14 矩阵 `:75-82`：`/active` terminal 消失时序未观测）。

⇒ **推荐 A（任务口径）+ 同轮复确认豁免（P6）**，但把"S4 未观测"列为 **A 上线的阻塞前置**；若 S4 证明 terminal 会话立即离开 `/active`，则 A 会造成已终止会话回落为运行中，此时应改为 **A′**：`unknown` 仅在"存在活跃 run 正证据"时 withheld，否则保留展示（等价于 B 的窄化版）。此裁决需 INT owner + UI owner + 人类 `[V]`（不是本叶可自定）。

---

## 六、数据源缺口与 owner 需求（不伪造）

| 缺口 | 现状 | 影响 | 需要谁补什么 | 状态 |
|---|---|---|---|---|
| V2 契约无 run 标识 | `session_state_view/terminal_view` 无 `run_id`/`run_started_at` | 无法做权威同 run 判定；只能时间启发式 | **V2 契约 owner（TX-1）+ 桥 owner + 核/桥生产端**：在 `/state.terminal`（或 `/state`）增 `run_id` 或 `run_started_at`（走 s0601 MINOR；需契约版本 + CHANGELOG + 语义定义：同 run 稳定 / 跨 run 唯一，对齐 f39 spec §2.0.1） | **UNDECIDABLE** |
| f39 runId 为 renderer 合成 | spec §2.0.1 允许 `sessionId+startedAt+seq` 回退；实现为 `run:<sid>:<atMs>:1`（ClusterTreeTrigger 注释） | 与非核来源不可交换；边界比较不可靠 | **f39 owner**：确认合成 runId 是否可与 V2 生产端共享同一格式与 `seq` 源；否则不得用于跨源等价 | **UNDECIDABLE** |
| 跨时钟域容差 `tolMs` | 无实测 | 边界误判 | **INT owner（测量）+ f39/UI owner（采用）**：采样 kernel `confirmed_at` vs renderer `runStart` 偏差分布，标定 `tolMs` 并注释算式 | **UNDECIDABLE** |
| `/active` terminal 保留时序（S4） | 未观测 | 决定极性 A/A′ 是否可行 | **通道 B（MDLT）owner**：真实核+桥观测 terminal→idle/离开 active 的时序 | **UNDECIDABLE** |
| run 证据触发重渲染 | shared 模式下 hook 不订阅 facts 变化 | 门可能滞后一帧/一轮 | **cherry hooks owner** | 设计缺口（可修） |
| `completed` 语义 | withheld | UI「完成」无映射 | 见 `INT_COMPLETED_OWNER_DECISION.md` | **UNCLOSED(owner_decision)** |

---

## 七、推荐方案与备选

### 7.1 推荐：**两阶段门 + 极性 A + 同轮复确认豁免**

1. **D2 先修（不依赖契约）**：在 V2 覆盖点引入 `decideV2FactRunGate`，使用 f39 现有 run 证据（`currentRunStartOf` / `currentRunIdOf`）与 `/state` 观测（`state`/`stale`/`terminal_id`）；仅 `active-run` 可覆盖。
2. **D1 后修（契约级，owner）**：V2 生产端补 `run_id`（或冻结 `run_started_at`）；门优先 runId 等价，时间门降级为兜底。
3. **极性**：`unknown/no-run` → withheld（A）；同轮 `/state=terminal` 且 `terminal_id` 相同 → `active-run`（P6），避免正常终止闪烁。
4. **历史保留**：stale/withheld 标 `supersededAt/supersededBy`，不删除、不回写 running。
5. **测试**：把 §4.2 真值表作为门纯函数 oracle；必须含 P3（顺序重派）与 P10/P11（重叠 run 音/不可判）双跑；红先证要求：先以当前实现（无门）跑 P3 得 FAIL（红），再加门转绿；P11 标 `UNDECIDABLE`，不得写 PASS。

**优点**：不依赖未获批契约变更即可消除"顺序重派"这一已确认缺陷；保留历史；可渐进升级到 runId 权威门。
**缺点**：时间门对重叠 run 不可判；A 极性依赖 S4。

### 7.2 备选 A′（极性保守变体）

`unknown` 仅在"存在新 run 正证据"时 withheld，否则沿用 f39 legacy（视为有效）。适合 S4 证明 terminal 会话立即离开 `/active` 的情况；代价是重叠 run 可能继续被旧 fact 压制（P11 残余）。

### 7.3 备选 B（纯契约优先，不走时间门）

等 V2 生产端补齐 `run_id` 后再落地门；在此之前保持现状（明确登记"旧 fact 可压制新 run"残余）。**缺点**：已确认缺陷在契约落地前持续存在，不符合本轮"证据先行、能修的先修"取向；仅在契约排期不可控时采用。

### 7.4 不推荐

- 在 ingest 时 stamp `runStartedAt`（伪造证据，见 §4.4-5）。
- 用 `fencing_token` 冒充 run 标识（语义不符）。
- 只改 `toClusterTerminalFact` 的 `runId` 字段而不改覆盖点（D2 未修，无效）。
- 把 `completed` 顺手并入（越权 UI 语义，另案）。

---

## 八、残余与未闭合

1. **未实现**：本文为设计；门函数、覆盖点改造、触发依赖、测试均未写入产品代码（本叶写面禁止）。
2. **UNDECIDABLE**：V2 `run_id`/`run_started_at`（契约缺失）、`fencing_token` 作 run 键、`state_seq/seq` 跨 run 可比性、跨时钟容差 `tolMs`、S4 terminal 保留时序、run 证据触发路径。
3. **极性未定**：A vs A′ 需 INT/UI owner + 人类 `[V]`；本文只给推荐与依赖。
4. **completed**：另案 owner 决策，不改 UI 语义。
5. **未跑 live / 通道 B / 红先证**：本叶未执行任何测试；不得把本文判据写成 PASS 证据。
6. **task_id**：本叶未在自身返回中看到 `task_id` → `当前不可判定`，由拉起方捕获（不伪造）。

---

## 九、复算（只读）

```powershell
# 1) V2 契约无 run 字段（期望 0 命中）
Select-String -Path public\schema\terminal\session_state_view.schema.json,public\schema\terminal\terminal_view.schema.json -Pattern '"run_?id"|run_started'

# 2) V2 fact 构造为 null run 维度 + 覆盖点无门
Select-String -Path cherry-studio-v1.9\src\renderer\src\pages\agents\hooks\useClusterTerminalFacts.ts -Pattern 'runStartedAt: null|runId: null|\.\.\.baseFacts, \.\.\.v2Facts'

# 3) f39 门存在且键为 cherry childSessionId
Select-String -Path cherry-studio-v1.9\src\renderer\src\services\subagent\terminalFacts.ts -Pattern 'export const isTerminalFactActiveForRun|export const terminalFactOf|currentRunStart'
```

> 注：`public/**` 的读取请用只读工具（本叶 shell 对 `public/**` 有 deny 规则）；以上命令为复算意图说明，实际复核以上文 file:line 引用为准。
