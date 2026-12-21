/**
 * 旧内容闪入新对话 · 回合未收口快照守卫（红先证，jsdom `renderer` project）。
 *
 * 变更档：.trae/documents/20261209_模块8_旧内容闪入新对话修复.md
 *
 * 症状（人类唯一事实源）：重启后打开旧会话、再次输入新任务，回合/顺序把**一部分之前对话的内容**
 * 渲染进新对话并瞬闪。
 *
 * 根因链（本测试以真实组件件坐实）：
 *   ① 反式对账安全网（FinalReplyReconciler）在「非流式但回合未收口」的 send 启动窗命中 dirty
 *      ⇒ 执行 `loadAgentSessionMessagesThunk` 快照 REPLACE；此刻内核快照**尚不含本回合**或只含
 *      旧相位 ⇒ 刚置入的乐观 user + assistant 被从 `messageIdsByTopic` 冲掉；
 *   ② 随后 `coalesceTurnFragments` 看到「上一回合 assistant（核快照无 askId）」与「新回合
 *      assistant（带 askId）」相邻（中间的 user 已被 REPLACE 冲掉）⇒ 当作同回合碎片合并，
 *      并把上一回合的块折叠进新回合、`askId` 取新回合值 ⇒ 旧内容渲染进新回合分组；下一拍
 *      快照纠正后消失 = 瞬闪。
 *
 * 测试用**真实** `coalesceTurnFragments` + **真实** `FinalReplyReconciler`：以内存数组模拟
 * topic 的 `messageIdsByTopic`→`entities` 投影与 `messagesReceived` REPLACE（= 快照 ids 覆盖）。
 * 判据：携带 NEW 块的消息**不得**同时携带 OLD 块（= 旧内容未折叠进新回合）。
 *
 * RED：守卫未实现（isTurnInProgress 被忽略）⇒ reconcile 冲掉 user ⇒ coalesce 折叠 ⇒ NEW 携带 OLD。
 * GREEN：非流式 + 回合进行中 ⇒ 延迟对账 ⇒ 不冲掉 ⇒ 不折叠。
 */
import { AssistantMessageStatus, type Message } from '@renderer/types/newMessage'
import { describe, expect, it } from 'vitest'

import { coalesceTurnFragments } from '@renderer/pages/agents/components/turnCoalesce'

import { FinalReplyReconciler, isAgentTurnInProgress } from '../finalReplyReconcile'

const OLD_BLOCK = 'blk-old'
const NEW_BLOCK = 'blk-new'

const mk = (partial: Partial<Message> & Pick<Message, 'id' | 'role'>): Message =>
  ({
    assistantId: 'agent-a',
    topicId: 'agent-session:s1',
    createdAt: '2026-12-09T00:00:00.000Z',
    status: AssistantMessageStatus.SUCCESS,
    blocks: [],
    ...partial
  }) as Message

// 上一回合（来自核快照：assistant 无 askId，id=round_prev）
const uPrev = mk({ id: 'u-prev', role: 'user', blocks: ['blk-u-prev'] })
const aPrev = mk({ id: 'round_prev', role: 'assistant', blocks: [OLD_BLOCK], status: AssistantMessageStatus.SUCCESS })
// 本回合（乐观）：user 先置入、assistant 后物化（带 askId）
const uNew = mk({ id: 'u-new', role: 'user', blocks: ['blk-u-new'], createdAt: '2026-12-09T00:01:00.000Z' })
const aNew = mk({
  id: 'a-new',
  role: 'assistant',
  askId: 'u-new',
  blocks: [NEW_BLOCK],
  status: AssistantMessageStatus.PROCESSING,
  createdAt: '2026-12-09T00:01:01.000Z'
})

/** 携带某块 id 的消息（模拟渲染：块归属该消息 ⇒ 该消息分组会渲染此块）。 */
const carrierOf = (messages: Message[], blockId: string): Message | undefined =>
  messages.find((m) => (m.blocks ?? []).includes(blockId))

describe('isAgentTurnInProgress（回合进行中纯谓词）', () => {
  it('最新=活动 assistant ⇒ true；最新=终态 assistant ⇒ false', () => {
    expect(isAgentTurnInProgress([uPrev, aPrev], false)).toBe(false) // success assistant
    const active = mk({ id: 'a', role: 'assistant', status: AssistantMessageStatus.PROCESSING })
    expect(isAgentTurnInProgress([uPrev, active], false)).toBe(true)
  })

  it('最新=user：runIntent 在场 ⇒ true（send 启动窗）；无 intent ⇒ false（历史 user 不误判）', () => {
    expect(isAgentTurnInProgress([uPrev, uNew], true)).toBe(true)
    expect(isAgentTurnInProgress([uPrev, uNew], false)).toBe(false)
  })

  it('空主题 ⇒ false', () => {
    expect(isAgentTurnInProgress([], true)).toBe(false)
  })
})

describe('反式对账在「回合未收口」窗不得冲掉乐观回合（旧内容闪入新对话红锚）', () => {
  /**
   * 驱动真实 FinalReplyReconciler。`reconcile` 以「当前内核快照」覆盖 topic（模拟
   * messagesReceived REPLACE 的 ids 覆盖语义）——快照在 send 启动窗尚不含本回合。
   */
  const runSendWindowAgainstReconciler = async (turnInProgress: boolean): Promise<Message[]> => {
    // 内核快照 = 仅上一回合（尚无本回合）——send 启动窗的真相。
    const kernelSnapshot = (): Message[] => [uPrev, aPrev]
    let current: Message[] = kernelSnapshot()

    const reconciler = new FinalReplyReconciler({
      sessionId: 's1',
      isSessionDirty: async () => ({ dirty: true }),
      // 非流式（loading 已落）——正是漏洞窗（fix #2 的 isStreaming 不覆盖它）。
      isStreaming: () => false,
      isTurnInProgress: () => turnInProgress,
      reconcile: async () => {
        // 快照 REPLACE：topic 被内核快照 ids 覆盖（乐观回合被冲掉）。
        current = kernelSnapshot().slice()
      }
    })

    // send 启动：乐观 user 先置入（真实 sendMessage：addMessage(user) 后 markRunIntent）。
    current = [...current, uNew]
    // 反式对账一拍（真实 notifyTurnSettled / 2s tick 的 runAttempt 路径）。
    await reconciler.attempt()
    // assistant 随后物化（真实 sendMessage：await save 后 addMessage(assistant{askId})）。
    current = [...current, aNew]
    return current
  }

  it('【红锚】回合进行中（守卫应延迟）⇒ 新回合 assistant 不得携带上一回合 OLD 块', async () => {
    // RED：守卫未生效时 reconcile 冲掉 uNew ⇒ [aPrev, aNew] 相邻 ⇒ coalesce 折叠 OLD 进 NEW。
    // GREEN：延迟对账 ⇒ [uPrev, aPrev, uNew, aNew] ⇒ 不折叠。
    const topic = await runSendWindowAgainstReconciler(true)
    const coalesced = coalesceTurnFragments(topic)

    // 症状锚（先判，使红侧直接报『旧内容折叠』而非数据中间态）：
    const newCarrier = carrierOf(coalesced, NEW_BLOCK)
    expect(newCarrier, 'NEW 块必须有承载消息').toBeTruthy()
    expect(
      (newCarrier!.blocks ?? []).includes(OLD_BLOCK),
      '新回合 assistant 不得折叠上一回合 OLD 块（旧内容闪入新对话）'
    ).toBe(false)
    // 上一回合 OLD 仍应独立存在于其自身消息（未被并入新回合）。
    expect(carrierOf(coalesced, OLD_BLOCK)?.id, 'OLD 块应留在上一回合消息').toBe('round_prev')
    // 数据层根因：乐观 user 必须仍在（被冲掉即 REPLACE 冲掉了尚不含的回合）。
    expect(coalesced.some((m) => m.id === 'u-new'), '乐观 user 不应被快照 REPLACE 冲掉').toBe(true)
  })

  it('对照：回合未进行（无守卫需求）⇒ 对账正常执行（修复未削弱原补回语义）', async () => {
    // 无回合进行中时，reconciler 照常 reconcile（快照覆盖）——证明守卫只在未收口窗生效。
    const topic = await runSendWindowAgainstReconciler(false)
    // 非进行中：uNew 被快照冲掉属预期（无活跃回合，快照为权威）；此用例只钉「reconcile 仍会执行」。
    expect(topic.some((m) => m.id === 'u-new')).toBe(false)
  })
})
