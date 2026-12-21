# FIX_DESIGN · GN-004 冻结 · 最小写面 add-only 修复设计（只设计，不实现）

> 只读审计叶产出。以下**不改任何代码**；仅给方案、改动点、红先证测试与回归命令。
> 设计目标三件同时满足：
> (a) GN-004 返回后 parent 继续内容**能实时（有界）显示**，不依赖终止/下次输入；
> (b) **持续 busy** 场景安全网可收敛，且**不得 clobber 正在流式的部分文本**；
> (c) 终止/历史重载路径**不重复插入、不闪烁**。
> 约束：add-only、最小写面、不改 `public/**`、不改核/桥、优先复用既有 IPC 与既有 `runInitialSnapshotSyncOnce` 单飞。

---

## 1. 方案分层与推荐优先级

| 编号 | 名称 | 覆盖 | 写面 | 风险 | 优先级 |
|---|---|---|---|---|---|
| **P0-1** | IPC 订阅引用计数修复 | (a)(b) 旁路可达性、H-C | `sessionStreamIpc.ts`（~12 行）| 低 | **必修** |
| **P0-2** | 安全网「dirty OR 停滞」触发 + **追加式合并**对账 | (a)(b)(c)、H-A | `finalReplyReconcile.ts` + `AgentSessionMessages.tsx` + 新增 `messageThunk` 合并 thunk（add-only）| 中 | **推荐主修** |
| P1-1 | SSE 消费停滞探针（renderer）| (a)(b) 提前发现 H-B/A | `messageThunk.ts`（高密度文件）| 中高 | 加固 |
| P1-2 | 陈旧构建启动闸门 | H-D | `start_dev.py` / 构建脚本（非 cherry 源码）| 低 | 加固 |
| P1-3 | stale `rm_session` 判据（观察，不擅改）| H-E | 主进程 `/state` 消费点 | 中 | 观察 |

> 推荐落地：**P0-1 + P0-2**。P1 系列为可选加固，分别单独立项。

---

## 2. P0-1：IPC 订阅引用计数（改动点精确）

### 2.1 现状缺陷
- `sessionStreamIpc.ts:47` `const activeSubscriptions = new Map<string, () => void>()`
- `:510` `if (activeSubscriptions.has(sessionId)) return { success: true }`（重复订阅被吞，无计数）
- `:539-544` Unsubscribe 无条件 `unsub()` + `delete`

### 2.2 目标改动（add-only，语义向后兼容）
把句柄升级为带计数的记录，**内存形态内部变化，IPC 载荷/返回值不变**：

```ts
// 改：activeSubscriptions: Map<string, { count: number; unsubscribe: () => void }>
// Subscribe(handler   :506):
//   已有 → entry.count += 1; return {success:true}        // 不再重复建 bus listener
//   无   → create bus listener; entry = {count:1, unsubscribe}; set; return
// Unsubscribe(handler :539):
//   entry 存在 → entry.count -= 1
//     count > 0 → 仅保留（不移除 bus listener）
//     count === 0 → entry.unsubscribe(); delete(sessionId)
//   entry 缺失 → 幂等 return {success:true}
```
- 触发条件不变；仅在「同 id 多次 Subscribe / 逐次 Unsubscribe」时行为从「第二次起幂等、首个退订即杀」变为「计数归零才杀」。
- 失败表现消除：仍挂载视图不会因他处退订而收不到链 B 帧。

### 2.3 回归面
- `sessionStreamIpc.r17d5.test.ts` / `sessionStreamIpc.f27ClusterActions.test.ts` / `sessionStreamIpc.arbitration.test.ts`（确认幂等语义不被破坏）。

---

## 3. P0-2：安全网 dirty-OR-停滞触发 + 追加式合并（推荐主修）

### 3.1 设计要点（回应 a/b/c）
当前问题两条（H-A）：
1. 只 **dirty** 驱动（`finalReplyReconcile.ts:170-182`），而 GUI 活跃文本不经 bus ⇒ 无 dirty；
2. `running=true` 恒 defer（`:238`），连续 busy 永不收敛。

修复思路：**新增一路「停滞触发」**（kill 依赖 dirty），并在命中时执行**追加式合并**（kill clobber 风险），而非 REPLACE。

**触发条件（合并进 `runAttempt`，`finalReplyReconcile.ts:166-216`）**
新增 deps：
```ts
hasLocalProgressSince?: (atMs: number) => boolean  // 渲染侧：自 atMs 起是否收到过本会话可见进展
lastLocalProgressAt?: () => number                 // 渲染侧：最近一次可见进展时刻
stallMs?: number                                   // 默认 e.g. 12000（> connectionRecovery REATTACH 15s 可对齐）
mergeReconcile?: () => Promise<void>               // 追加式合并（新 thunk），与 REPLACE 分开
```
判定改为：
```
dirty = isSessionDirty()
streaming = isStreaming()
if (!dirty && !(streaming && kernelRunning===true && now-lastLocalProgressAt>stallMs)) return
if (streaming) {
   if (kernelRunning === true) {
      if (now-lastLocalProgressAt <= stallMs) return   // 真在流 → defer（不 clobber）
      // 停滞但核在跑：走【追加式合并】，不 REPLACE
      await mergeReconcile(); return
   }
   if (unknown) return
   // running===false 确认态：旧逻辑收口后再 REPLACE（既有 :239-242 保留）
}
// 非 streaming：保留既有 isTurnInProgress 延迟（:193-199）
// 允许 REPLACE（既有 reconcile）
```
> 关键：**停滞 + running=true 时只做 merge（追加），绝不做 REPLACE**，因此不 clobber 正在流式的部分文本（(b) 满足）。merge 由 id 去重，天然 add-only（(c) 不重复插入）。

**合并语义（新 thunk，add-only）**
`messageThunk.ts` 新增（不改既有 `loadAgentSessionMessagesThunk`：2020-2107）：
```ts
export const mergeAgentSessionMessagesFromKernel =
  (sessionId: string) => async (dispatch, getState) => {
    // 1) 复用 dbService.fetchMessages(topicId) 取核快照（同 loadAgentSessionMessagesThunk:2036）
    // 2) 以「kernel message id / part id」为去重键：
    //    - 快照消息在 store 已存在同 id → 仅补缺失 block（upsertManyBlocks 幂等）
    //    - store 不存在 → 追加（addMessage），但**排除当前在飞回合的尾消息**：
    //        若 store 最新为活动 assistant 且其 blocks 非空，则快照里时间戳 >= 该活动消息起点的
    //        assistant 消息一律不追加（避免与 SSE 实时写者双写重复）
    //    - 永不删除现有 store 消息/块（与 REPLACE 相反）
    // 3) 不清 dirty 之外无副作用；不触碰 loading
  }
```
- 去重键来源：`KernelMessageRecord.orderedParts` 的 `id/partID/messageID`（`EurekaAgentService.ts:3104-3128` 已含）；`kernelMessagesToPersisted` 生成稳定 id（同文件 ID 派生）。
- **in-flight 排除**：避免与链 A/链 B 的实时写者冲突；只合并「已定稿的、严格早于当前活动回合」的 kernel 内容。

**渲染侧接线（`AgentSessionMessages.tsx`）**
- `mergeReconcile`: `() => dispatch(mergeAgentSessionMessagesFromKernel(sessionId))`（新 ref/回调，区段近 `:1001-1008`）。
- `lastLocalProgressAt`: 复用既有 `lastProgressAtRef`（`:475,670`）+ SSE 侧也需更新——**注意**：`lastProgressAtRef` 目前仅在链 B `onChunk` 更新（`:670`），GUI 活跃回合走链 A 不触它。需补一个「SSE 可见进展」源（见 P1-1 或最小法：以 store 的 block 更新时间/内容长度变化作为进展源，纯读取）。
- `hasLocalProgressSince`: 基于上条进展源。

### 3.2 适用条件 / 代价 / 风险
- 适用：活跃回合 SSE 停摆但核仍 busy；或链 B 误杀后需要补。
- 代价：停滞期每 `stallMs`（12s）做一次核历史拉取（`dbService.fetchMessages`）+ 合并；**有界**（仅停滞时，非每 2s），可接受。dirty=false 且未停滞时零拉取（保留既有 GetHistory ≤2/topic/min 量级纪律）。
- 风险：合并去重键若不稳（kernel id 漂移）可能重复；**必须**用 in-flight 排除 + 幂等 upsert，并以红先证覆盖「流式中不重复、不 clobber」。
- (c) 终止闪烁：终止走 REPLACE（`useSessionChanged` headless 强载 `:27-31` 或既有 reconcile），因 merge 已使 store 与核内容签名接近，`loadAgentSessionMessagesThunk` 的同签名跳过（`:2080`）会抑制无谓 REPLACE ⇒ 降低闪烁。

### 3.3 红先证测试设计（jsdom `renderer` project；纯逻辑/无 React 挂载）

**T1 · 停滞触发（RED 反事实）** — 扩展 `src/renderer/src/services/subagent/__tests__/finalReplyReconcile.test.ts`
- RED：现有实现下，`isSessionDirty=false`、`isStreaming=true`、`probe running=true`、`lastLocalProgressAt` 很久不变 ⇒ 断言「应调用 mergeReconcile」→ **当前失败（mergeReconcile 调用 0）**。
- GREEN：改后断言 `merged === 1` 且 `reconciles(REPLACE) === 0`（不 clobber）。
- 断言要素：`metrics.deferredWhileStreaming` 不因停滞而无限增长；单飞（`inFlight`）不并发拉取。

**T2 · 合并去重/不 clobber** — 新增 `src/renderer/src/store/thunk/__tests__/loadAgentSessionMessages.merge.test.ts`
- 造 store：活动 assistant（Cherry uuid，带块 [A]）+ 历史若干；
- 快照：含历史 + 一条与活动回合时间重叠的 assistant（kernel id）；
- GREEN：merge 后 store **仍只有 1 条活动 assistant**、其块 [A] **未被覆盖**、历史消息不重复；同日 `signature` 稳定。
- RED（反事实）：把 merge 换成既有 `loadAgentSessionMessagesThunk`（REPLACE）⇒ 活动 assistant 被冲掉 / 出现两条 ⇒ 断言失败（证明能红）。

**T3 · 连续 busy 不误 REPLACE** — `finalReplyReconcile.test.ts`
- 断言：streaming && running=true && 未停滞 ⇒ 仅 defer，`reconciles===0` 且 `merged===0`。

**T4 · 终止后不重复/签名一致** — 复用 `AgentSessionMessages.snapshotLoop.test.tsx`（renderer-browser）
- 断言：merge 后紧接 REPLACE 因同签名跳过（GetHistory 不二次 REPLACE），DOM 无重复节点。

### 3.4 回归命令（node 经 Python subprocess；单次 ≤5min；无窗）
> 本机 PowerShell 直调 `node.exe` 被安全层拦截，须经 Python `subprocess`（`creationflags=0x08000000`）。
> 优先复用仓内既有 `run_pnpm.py`（变更档已用此脚本，见 `20261209_模块8_旧内容闪入新对话修复.md:171`）。

```powershell
# 纯逻辑 jsdom（P0-1/P0-2 主测试）
python D:\eureka_agent\run_pnpm.py exec vitest run --project renderer `
  src/renderer/src/services/subagent/__tests__/finalReplyReconcile.test.ts `
  src/renderer/src/services/subagent/__tests__/agentTurnInProgressSnapshotGuard.test.ts `
  src/renderer/src/store/thunk/__tests__/loadAgentSessionMessages.merge.test.ts

# 主进程订阅引用计数（P0-1）
python D:\eureka_agent\run_pnpm.py exec vitest run --project main `
  src/main/services/agents/services/channels/__tests__/sessionStreamIpc.r17d5.test.ts `
  src/main/services/agents/services/channels/__tests__/sessionStreamIpc.f27ClusterActions.test.ts

# 渲染回归（真实 Chromium）
python D:\eureka_agent\run_pnpm.py exec vitest run --project renderer-browser `
  src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.snapshotLoop.test.tsx `
  src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.r15f.test.tsx `
  src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.f19e4.test.tsx `
  src/renderer/src/store/thunk/__tests__/loadAgentSessionMessages.f19e4.test.ts `
  src/renderer/src/store/thunk/__tests__/loadAgentSessionMessages.threeValue.test.ts

# 类型检查（既有口径）
python D:\eureka_agent\run_pnpm.py exec tsgo --noEmit -p tsconfig.web.json --composite false
```
> RED 两跑制：先以「守卫中性化 / merge 换成 REPLACE」跑出失败，再恢复跑绿；输出与命令记入变更档。

### 3.5 回滚
- P0-1：恢复 `Map<string, ()=>void>` 单句柄（或保留计数但退化为首次退订即删）。
- P0-2：删除新 thunk + 新 deps + 停滞分支，`runAttempt` 退回纯 dirty 驱动。
- 无持久化/契约迁移；回滚零数据影响。

---

## 4. P1 可选加固（概述，不纳入 P0）

- **P1-1 SSE 停滞探针**：在 `createAgentMessageStream`/`withAbortStreamPart` 记录「最后 chunk 到达时刻」；若 > stallMs 且 `getKernelRunningState=running`，置一个 per-topic 停滞标记（不改流语义），由安全网消费。风险：`messageThunk.ts` 为高密度测试 mock 面（`AgentSessionMessages.tsx:312-315` 注释已警示），新增命名导出会炸 mock 面——**优先走 store 事件/`globalThis` 通道**，避免新增导出。
- **P1-2 陈旧构建闸门**：`start_dev.py` 启动前比对 `max(src mtime) > out mtime` 则告警/拒绝 preview；或在 `--skipBuild` 时打印显著 stale 警告。属工程脚本，不碰 cherry 产品代码。
- **P1-3 stale `rm_session`**：仅作观测，先核对 `/state` 是否由 busy 事件合成；不擅改 canonical 判据（避免违 INV-B-2）。

---

## 5. 验收呼应（三目标）
- (a) GN-004 返回后 parent 续跑：停滞 ≤ stallMs 内由 merge 补齐——**不依赖终止/下次输入**。
- (b) 连续 busy：停滞才 merge、running 时绝不 REPLACE ⇒ 不 clobber 流式文本；非停滞仍 defer。
- (c) 终止/历史重载：merge 幂等 + 同签名跳过 ⇒ 不重复、不闪烁。

## 6. 未闭合（三值）
- 停滞阈值 `stallMs` 标定（12s 初值，需真实长回合活测校准）：`当前不可判定`。
- merge 去重键在旧桥/旧核（缺 partID/messageID）下的稳定性：`当前不可判定`（需旧核样本）。
- 是否需同时改主进程（如让 relay 对 GUI 也承载活跃文本）：属架构取舍，**不擅自设计**，交主线程/人类裁决（AGENTS §4.11）。
