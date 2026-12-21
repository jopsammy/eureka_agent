/**
 * 渲染侧会话消息流幂等（f14 SB5 / E40）——重挂载不产生新 assistant 消息。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话视图语义与流幂等.md
 * 依据：spec §五 IV1（同一性：同一会话任意时刻/入口进入，消息 id 有序集合与块序一致）；
 *       plans/01 §5.2（消灭单指针族）+ §10.2（E40 流幂等：治「重挂载致 REPLACE 全量重拉 +
 *       streamCtrl 重建 → 新 assistant 消息」）。
 *
 * 缺陷机制（file:line）：`AgentChat.tsx` 主视图与子会话视图为两个不同分支 + 不同 key ⇒
 * 进入/退出子会话视图时主会话消息组件**卸载 + 重挂载**。原 `AgentSessionMessages` 用
 * **组件本地 ref** `exchangeDoneRef`（`AgentSessionMessages.tsx:184`）记录「交换是否已收口」，
 * 重挂载即归零 ⇒ 收口后迟到的孤立帧触发 `getOrCreateStream()` → `setupChannelStream`
 * 新建一条 assistant 消息（`messageThunk.ts:2252-2256`）。
 *
 * 修复：把「交换是否已收口」**上提为模块级 per-session guard**（跨重挂载存活）。
 * 语义与既有 F2/F3 一致——新的活动开头帧（`text-start` / `reasoning-start` /
 * `raw.subagent-start`）与 `user-message` 复位 guard，仅「收口后孤立迟到帧」被丢弃。
 *
 * 复杂度纪律（M1/M2/M3）：纯内存 Set + O(1) 查表，运行期零 I/O；不内联进任何事件信封。
 */

export interface MessageLike {
  id: string
  blocks?: string[] | null
}

/**
 * 会话投影签名（IV1 的可机算判据）：id 有序集合 + 块序签名（每条 `id:block1>block2>…`）。
 * 两次进入同一会话的签名必须逐位一致。
 */
export const sessionProjectionSignature = (messages: ReadonlyArray<MessageLike>): string =>
  messages.map((m) => `${m.id}:${(m.blocks ?? []).join('>')}`).join('|')

/** 同快照判定（幂等重拉跳过用）。 */
export const isSameSnapshot = (
  a: ReadonlyArray<MessageLike>,
  b: ReadonlyArray<MessageLike>
): boolean => sessionProjectionSignature(a) === sessionProjectionSignature(b)

/**
 * 新活动开头帧（kernel 侧新一轮次的开头；与既有 F2/F3 判定一致）：
 * 同回合 start 必先于其 complete，故 start 类帧只可能是新回合开头。
 *
 * F21 R15 Lane F（2026-10-11）：增补 `tool-call`——新工具段起 = 新块创建类帧
 * （m5 §1.5-2：重入后工具三态/续流全被丢弃的根因是白名单过窄；工具段起解冻后
 * 后续 tool-result/delta 经同一放行通道续流）。文本续流 delta 仍不放行（E40 恒等：
 * 真收口后的孤立迟到 delta 不得重建流）。
 */
export const isNewActivityStart = (chunkType?: string | null, rawType?: string | null): boolean =>
  chunkType === 'text-start' ||
  chunkType === 'reasoning-start' ||
  chunkType === 'tool-call' ||
  (chunkType === 'raw' && rawType === 'subagent-start')

/**
 * 交换收口 guard（模块级单例，跨组件重挂载存活）。
 * - `markComplete(sid)`：交换收口（complete / error / 卸载时仍有开流）；
 * - `reset(sid)`：新交换开始（user-message / 新活动开头帧）；
 * - `mayConsumeChunk(sid, chunkType, rawType)`：收口态下仅放行新的活动开头帧（并复位），
 *   其余（孤立迟到 delta 等）丢弃 ⇒ 不再新建 assistant 消息。
 */
export class ExchangeGuard {
  private readonly completed = new Set<string>()

  markComplete(sessionId: string | null | undefined): void {
    if (sessionId) this.completed.add(sessionId)
  }

  reset(sessionId: string | null | undefined): void {
    if (sessionId) this.completed.delete(sessionId)
  }

  isComplete(sessionId: string | null | undefined): boolean {
    return !!sessionId && this.completed.has(sessionId)
  }

  mayConsumeChunk(sessionId: string | null | undefined, chunkType?: string | null, rawType?: string | null): boolean {
    if (!sessionId || !this.completed.has(sessionId)) return true
    if (isNewActivityStart(chunkType, rawType)) {
      this.completed.delete(sessionId)
      return true
    }
    return false
  }

  size(): number {
    return this.completed.size
  }

  clear(): void {
    this.completed.clear()
  }
}

/** 进程级单例 guard（渲染层唯一）。 */
export const exchangeGuard = new ExchangeGuard()

// ===== F19 E4 / 4.3 + 4.2（2026-10-05）：视图切换卸载语义 + 首挂载模块级同步 ============
// 变更档：.trae/documents/20261005_模块0_F19E4子会话重复渲染.md
// 依据：F19 spec §四 E4.2 V4.1（进入子视图不中断主视图流）/ V4.4（幂等）+ E4.5
// 折中——f14 SB5/E40 卸载收口是有意设计（防孤立迟到帧），修正 = 区分卸载语义：
// 仅「真实卸载会话」（切会话/离页）收口（行为恒等）；「视图切换」（主↔子下钻/
// 返回，会话未变）不 markComplete（保流——交换语义未收口，切回后新帧经
// setupChannelStream 活动复用续写，数据完整性由核快照对账兜底）。

export interface NavDigest {
  rootSessionId: string | null
  mode: 'main' | 'subagent'
}

let navDigest: NavDigest = { rootSessionId: null, mode: 'main' }

/**
 * AgentChat 渲染期写入当前 nav 摘要（模块级）。
 * ⚠️ 必须在 render phase（而非 effect）调用：React 卸载旧子树的 effect cleanup
 * 先于新 effect 运行——effect 期写入会令 cleanup 读到旧值；render phase 同步写
 * 模块变量幂等（并发渲染多次写同值无害）。
 */
export function setNavDigest(digest: NavDigest): void {
  navDigest = digest
}

export function getNavDigest(): NavDigest {
  return navDigest
}

/**
 * 视图切换卸载判定：当前 nav 处于子视图态且根会话 = 该会话 ⇒ 该会话主视图的
 * 卸载属「视图切换」（下钻子视图）而非「真实卸载」。切会话（digest root 变化
 * 或 mode=main）/ 离页 / 子视图自身卸载（root ≠ childSessionId）均判 false。
 */
export function isViewSwitchAway(sessionId: string | null | undefined): boolean {
  return !!sessionId && navDigest.mode === 'subagent' && navDigest.rootSessionId === sessionId
}

/** 测试隔离用：恢复默认 digest。 */
export function resetNavDigestForTest(): void {
  navDigest = { rootSessionId: null, mode: 'main' }
}

/**
 * F19 E4 / 4.2：首挂载核快照同步登记（per-session，跨重挂载存活——同 exchangeGuard
 * 上提先例）。重挂载时「无 dirty + 有缓存 + 本断面已同步过」走本地读，不再无条件
 * 核快照重拉；dirty / 无缓存路径不受影响（relay 置脏 ⇒ 切回仍对账）；进程重启归
 * 零 = 冷启动首挂载对账不变。
 */
const initialSyncedSessions = new Set<string>()

export const markInitialSynced = (sessionId: string): void => {
  initialSyncedSessions.add(sessionId)
}

export const isInitialSynced = (sessionId: string): boolean => initialSyncedSessions.has(sessionId)

/**
 * F21 R17 D5（2026-10-11）：首挂载核快照同步单飞 + 「成功才登记」（mark-after-pull）。
 *
 * 修前缺陷（AgentSessionMessages.tsx:220-241）：进入核快照分支时**先**置位
 * markInitialSynced、**再** clearSessionDirty、`if (cancelled) return` 位于 thunk 之前——
 * 冷挂载瞬间另一数据面（订阅即补产委派帧）写 store ⇒ sessionMessageCount 变化 ⇒
 * effect 清理重跑：重跑落在「clear 在飞、thunk 未发」窗内即被取消吞噬 ⇒
 * 「已同步」标记已置位而拉取从未发生 ⇒ 重跑/重入永久走本地读（R15V §八 tab 冷挂载
 * 历史全缺且重入不恢复 / R15 m2 §八「重挂载零回补」之「清除过早」态）。
 *
 * 修复语义：per-session 在途 Promise 单飞（重跑/重挂载加入同一在途，不重复拉取）；
 * `markInitialSynced` 仅在拉取**成功**后置位；失败/未完成 ⇒ 不置位 ⇒ 后续挂载自动
 * 重试（挂载级自愈语义内建）。finally 幂等移除在途项（身份比对防误删新在途）。
 */
const initialSyncInflight = new Map<string, Promise<void>>()

export function runInitialSnapshotSyncOnce(sessionId: string, run: () => Promise<void>): Promise<void> {
  const existing = initialSyncInflight.get(sessionId)
  if (existing) return existing
  let inflight: Promise<void>
  inflight = run()
    .then(() => {
      markInitialSynced(sessionId)
    })
    .finally(() => {
      if (initialSyncInflight.get(sessionId) === inflight) initialSyncInflight.delete(sessionId)
    })
  initialSyncInflight.set(sessionId, inflight)
  return inflight
}

/** 测试隔离用：清空首同步登记 + 在途单飞表。 */
export const clearInitialSyncForTest = (): void => {
  initialSyncedSessions.clear()
  initialSyncInflight.clear()
}

// ===== F21 R15 Lane F / C 案渲染侧（2026-10-11）：丢帧疑云（离开视图窗口的核快照回补） ====
// 变更档：.trae/documents/20261011_模块8_R15F_渲染层两链修复.md
// 依据：m2 §三-放大环2——主视图卸载（下钻子会话）后 SessionStreamBus 无订阅者丢帧
// （>1000 帧实证），三次重挂载零核快照回补（dirty 未促成回补，确切原因当前不可判定）。
// 语义：卸载时若「流仍开 / 交换仍在飞」（无人订阅窗口内可能有丢帧）⇒ 置疑云；
// mount sync 读它 ⇒ dirty 等价地强制核快照回补（一次，拉取前清——无界循环护栏）。
// 待对接点：主进程 SessionStreamBus 丢帧置 dirty 接口（另一 lane）落地后，isSessionDirty
// 即覆盖此形；若其扩展为「可查丢弃范围」，渲染侧沿用 dirty===true 触发即可，本标记
// 供其收窄/淘汰评估。
const frameGapSuspectSessions = new Set<string>()

export const markFrameGapSuspect = (sessionId: string | null | undefined): void => {
  if (sessionId) frameGapSuspectSessions.add(sessionId)
}

export const isFrameGapSuspect = (sessionId: string | null | undefined): boolean =>
  !!sessionId && frameGapSuspectSessions.has(sessionId)

export const clearFrameGapSuspect = (sessionId: string | null | undefined): void => {
  if (sessionId) frameGapSuspectSessions.delete(sessionId)
}

/** 测试隔离用：清空丢帧疑云登记。 */
export const clearFrameGapSuspectForTest = (): void => {
  frameGapSuspectSessions.clear()
}
