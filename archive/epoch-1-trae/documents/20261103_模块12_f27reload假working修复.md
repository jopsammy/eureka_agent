---
timestamp: "2026-11-03 12:10:00"
issue_id: "模块12-20261103-06"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/rootPhase.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/cpvPhaseSource.r7.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9phase.test.tsx"
affected_modules: ["模块12"]
---

# f27 · W1 · reload 假 working 修复（判据收窄 + 语义修正）

> 叶：S5 W1 f27 reload 语义修复叶（offset 25 / dev-25）。
> **人类裁决（2026-11-03）**：**收窄判据 + 修假 working**——reload 中断在飞回合属预期；
> 但「**无在飞回合却显示 working**」是产品红。
> 写面：`modules/模块12_集群树可视化/**`（f27 自有模块，r8 先例同面）+ §4.2.1 B 组 f27 列名 cherry。
> 未改：`public/**`、`.eureka/**`、`AGENTS.md`、`opencode/**`、主进程服务、`messageThunk.ts`；
> 未做 git 写；共享核 4096 / 桥 8770 / 人类 Cherry 23333 只读不重启。

## 第一章：问题分析

### 问题现象

r8 live（`test_reports/f27/w1/live_r8_20261103/`）reload case：

- post-reload 序列 `idle→working→idle`；`working` **11 帧 / 983.6ms**；
- `reload_kernel_alignment.json`：working 窗口起点（epoch `1793676380977.4`）晚于核
  assistant `completed`（`1793676375576`）**+5401.4ms** ⇒ 该窗口无核运行态支撑；
- 4 次试验中 trial1 `bash` / trial3 `task` 在 reload+0.3s 被 `interrupted` ⇒ reload 中断在飞回合。

### 根因（实证定位，非推断）

dev-25 主进程日志（`dev25_launcher_stdout.log`，`11:26:15`–`11:26:22`，reload 断面）逐条对齐：

| 时刻（epoch） | 事实 |
|---|---|
| `1793676375544` | reload 后新 `timeOrigin`（nav_type=reload） |
| `1793676375576` | 核 assistant `completed`（回合在 reload 边界结束） |
| `1793676380191` | `F20-MIRROR-DIAG`：`getSessionRunningState` 探针 → **`result: false`**（核 idle） |
| `1793676380977` | **`working` 窗口起点**（= 历史快照 thunk 起始 `setTopicLoading(true)`） |
| `1793676381074` | GetHistory 内部 busy 探针 → **`result: false`** ⇒ **envelope `running=false`**（**不是** busy-replay） |
| `1793676381075` | `GetHistory: persisted converted (persistedCount=2)` / `envelope built` |
| `1793676381961` | `working` 窗口终点（≈ `loadAgentSessionMessagesThunk` finally 清除） |

⇒ **根因不是 busy-replay**（信封 `running=false`、mount 探针 `running=false`），而是：

1. **`cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts:1979`**
   `dispatch(newMessagesActions.setTopicLoading({ topicId, loading: true }))`
   —— 历史快照拉取（`loadAgentSessionMessagesThunk`）**无条件**把 topic 级 `loadingByTopic`
   置 true。该标志的原始语义是「消息加载中」，但被相位层当作「回合在飞」消费。
2. 消费链：`useClusterRootTurnActive.ts:37-38`（`loadingByTopic → isTopicRunning`）
   → `ClusterTreeTrigger.tsx:822/907-912`（`generatingForPhase`）
   → `modules/模块12_集群树可视化/src/view/rootPhase.ts:90-96`（r8 分支：
   `turnStartAtMs === null` + `rootTurnActive` ⇒ 生成）→ `deriveRootPhase` 落 `working`。
3. reload 后 store 为空 ⇒ `turnStartAtMs=null`（无回合边界）⇒ r8 分支把「历史拉取的
   loading」直接翻译成 `working`，约 1s 后被 `finally` 清回 ⇒ **0.9–1.0s 假 working**。

> 旁证：主进程 `getAgentSessionHistoryEnvelope`（`EurekaAgentService.ts:2652-2661`）在核
> busy 时会把尾回合 assistant 置 `processing` 并注入 `running=true`；reload 场景两值均为
> false/终态 ⇒ 渲染层没有任何「在飞」证据，只有 loading 标志。

### 影响范围

- 集群树入口 chip `data-r9-entry-phase` / 面板 `data-r9-root-phase` 的 `working` 语义
  （f27 CP-V 根相位）；reload 后 0.9–1.0s 假阳性。
- 不影响：同帧替换（swap）、真实回合相位（`idle→preparing→working→idle`）。

## 第二章：修复方案

### 方案描述（最小改动）

`modules/模块12_集群树可视化/src/view/rootPhase.ts` `deriveGeneratingForPhase`：

- `runningChildren > 0 || pendingIntents > 0` ⇒ 生成（不变，独立活跃证据）；
- `rootTurnActive === true` **且 `turnStartAtMs !== null`**（本会话已有非续接 user 回合边界）
  ⇒ 生成；
- 其余 ⇒ 不生成（idle）。

即：**`loadingByTopic` 只有在「存在回合上下文」时才被认作回合在飞**；reload 后 store 为空
（无回合边界）的历史拉取窗不再被判 `working`。真实回合（发送后 user 消息已在 store）
不受影响；核 busy 时 GetHistory 把尾 assistant 置 `processing`、回合边界在场，仍判 working。

### 替代方案（未采纳）

- **改 `messageThunk.ts:1979`（根因层）**：历史拉取不置回合级 loading（或拆出独立
  `historyLoading`）。更彻底，但该文件**不在 f27 授权写面**（renderer store，非 §4.2.1
  列名文件）⇒ 本叶不改，见闸门包 §四。
- **改 `useClusterRootTurnActive.ts`**：把「回合在飞」判定下沉到 hook。该文件亦非列名文件。
- **改 `deriveRootPhase` 的 `turnStartAtMs===null ⇒ working` 回退**：会把「有活跃子节点但
  无回合上下文」的合法 working 也压成 idle ⇒ 否决（仅收紧 `rootTurnActive` 这一输入）。

### 风险评估

- 真实回合：`sendMessage` 在 `queue.add` 之前已 `addMessage(user)`（`messageThunk.ts:1903`
  → `:1927`），`fetchAndProcess*` 内才置 loading（`:1750`）⇒ 置位时 `turnStartAtMs` 已非 null
  ⇒ 相位不变（`preparing` 可达）。
- 核 busy 的 reload / 切回：GetHistory `lastTurnInFlight=true` ⇒ 尾 assistant `processing`
  + 回合边界在场 ⇒ 仍 working。
- 残余（如实登记）：同一 topic **已有消息**时的二次快照重拉（dirty / frameGap）仍会在拉取窗
  出现短 working（此时 `turnStartAtMs` 非 null）——不属本次 reload 判据；根治仍需
  `messageThunk` 拆分 history loading（闸门包）。

### 回滚方案

按 §三 的改前 SHA256 还原三个文件（备份在
`test_reports/f27/w1/reload_fix_20261103/backup/`）。

## 第三章：实现步骤

- [x] 1. 只读定位根因（dev-25 r8 日志 + 代码链），确认非 busy-replay。
- [x] 2. 改前字节备份 + SHA256（见 §五）。
- [x] 3. `rootPhase.ts`：`deriveGeneratingForPhase` 收紧（保留 r8 原文引文）。
- [x] 4. 同步测试期望：`cpvPhaseSource.r7.test.ts`（模块12，红先证保留）；
      `ClusterTreeTrigger.r9phase.test.tsx`（cherry，r8 旧断言随人类裁决同步）。
- [ ] 5. module12 vitest + cherry 相关 renderer-browser 测试。
- [ ] 6. live 复测（offset 25）：reload 后采样「无假 working」+ 红先证 + 器械自检。
- [ ] 7. 同帧 / 相位回归（不复跑不回退）。

## 第四章：预期效果

### 验证方式

- 通道 A：`deriveGeneratingForPhase({turnStartAtMs:null, rootTurnActive:true})` ⇒ `false`；
  `{turnStartAtMs:1000, rootTurnActive:true}` ⇒ `true`（红先证两跑）。
- 通道 B（MDLT）：真实 dev reload 后 2s 内 `working=true` 时长 = **0**，且核侧无 running 回合；
  器械自检 = `timeOrigin` 变 + `nav_type=reload` + 核 `/session/{id}/message` 可检索注入。

### 回滚方案

见第二章。

## 第五章：修复结果（2026-11-03 完成）

### 改前 / 改后 SHA256

| 文件 | 改前 | 改后 |
|---|---|---|
| `modules/模块12_集群树可视化/src/view/rootPhase.ts` | `518D58CB1B11C7713C61764EDD3DF6E3FED638A6692FCECDE18FC6BDBAA4198D` | `4B39E0F18DE6AC6876C034625C3D842B72977843B8823C7B0BE6469C0350B5C0` |
| `modules/模块12_集群树可视化/src/__tests__/cpvPhaseSource.r7.test.ts` | `C0CD8292299B1CE6E37C8F9F8FC1AE78148D261B8F4DD8E1668520EB3EBE3E2D` | `D29F02C0B3EAA0E5FF4848D964A889A0637C15BF51F2E9EF79234315C99942EA` |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9phase.test.tsx` | `591D99EC3C6A273C8EECFDA36AE1989B761F80AA3D0BBFAD7500399FFA8B868B` | `94F6FC419E7391543FD891DB22B13251AFC45E453CCFEFDB90FFA2AF4D863281` |

改前字节备份：`test_reports/f27/w1/reload_fix_20261103/backup/`；diff：
`test_reports/f27/w1/reload_fix_20261103/diff.patch`。

### 实际修改

- `rootPhase.ts`：`deriveGeneratingForPhase` 收紧为
  `runningChildren>0 || pendingIntents>0 || (rootTurnActive && turnStartAtMs !== null)`；
  文件头与函数头保留 r8 原文引文并标注推翻时点。
- `cpvPhaseSource.r7.test.ts`：reload 用例期望 `true/working → false/idle`（红先证保留）。
- `ClusterTreeTrigger.r9phase.test.tsx`：reload 用例期望 `working → idle`（旧断言保留为引文）。

### 测试结果

| 项 | 结果 |
|---|---|
| module12 目标两文件 | 19/19 passed |
| module12 全量 | 20 files / 259 tests passed |
| module12 `tsc --noEmit` | exit=0 |
| cherry `ClusterTreeTrigger.r9phase` | 7/7 passed |
| cherry `r9intent` / `r9e2e` / `ClusterTreeTrigger.test` / `ClusterRootTurnActive.r9` | 15 / 1 / 22 / 3 passed |
| cherry `typecheck:web`（tsgo） | rc=2，**2 个既有基线错误**（`R2C1DetailSafe.r2c1.test.tsx` 引 `clusterIso` 的 `ISO_DEPTH_FACTOR/ISO_SLOT_FACTOR`，与本改动无关）；本次改动文件 0 错误 |
| live reload a/b（12s 窗） | working=0/0、fake=0/0；loading 帧 14/13（全 idle） |
| 跨版本红先证 | 修前 11 帧/983.6ms vs 修后 0/0；RED AssertionError + GREEN 通过 |
| 同帧回归 | fix1/fix3：coexist=0、hole_frames=0、empty_commits=0、同批替换（hole_ms 负载敏感） |
| 相位回归 | t1/t2 `idle→preparing→working→idle`，panel=chip 0 mismatch（446/531） |

### 经验教训

- 「loadingByTopic」是**双语义**标志（历史加载 / 回合在飞）；相位层直接消费必产生假 working。
- r8 的 `reload ⇒ working` 是**设计口径**而非实证语义；reload 会中断在飞回合（本次 b 跑核侧
  `MessageAbortedError` 直证），该口径不成立。
- 归因必须对齐**同一时刻**的核态与渲染态：r8 把 `working` 归因为 busy-replay，但信封
  `running=false`、mount 探针 `false` ⇒ 归因错误，真因是历史拉取置位。

### 残余

- 根因层（`messageThunk.ts:1979` 拆分 history/turn loading）未改 → 闸门包 G1（见证据 README §6.2）。
- 同一 topic 已有消息时的二次快照重拉仍可能出现短 working（不属 reload 判据）。
- cherry 测试文件 `ClusterTreeTrigger.r9phase.test.tsx` 属 §4.2.1 列名外写，已在证据 README §6.1 登记。
