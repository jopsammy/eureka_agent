/**
 * 活跃回合停滞「追加式合并」纯函数红先证（2026-12-10，GN-004 返回后 GUI 冻结残修 B）。
 *
 * 判据（`planStallMerge`，纯函数）：
 *   - 缺失 block → 追加（按 snapshot 顺序插入正确位次）；
 *   - 已存在且 live 非在飞、snapshot 文本更长 → 更新该块（content/updatedAt）；
 *   - 已存在且 live streaming → 跳过（绝不 clobber）；
 *   - 无交集 / 无 live 消息 → 空计划（no-op）；
 *   - 幂等：同一 snapshot 重复执行计划结果不变；永不删除任何 block。
 *
 * 红先证：将 `planStallMerge` 中性化为恒空计划 ⇒ 用例 1/2/3 必红（追加/顺序/陈旧更新缺失）。
 */
import { describe, expect, it } from 'vitest'

import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

import { planStallMerge, type StallMergePlan } from '../liveTurnStallMerge'

const mkMsg = (id: string, role: Message['role'], blocks: string[]): Message =>
  ({ id, role, blocks, status: 'success', createdAt: '2026-12-10T00:00:00.000Z' }) as unknown as Message

const mkText = (
  id: string,
  messageId: string,
  content: string,
  status: MessageBlockStatus = MessageBlockStatus.SUCCESS
): MessageBlock =>
  ({
    id,
    messageId,
    type: MessageBlockType.MAIN_TEXT,
    content,
    status,
    createdAt: '2026-12-10T00:00:00.000Z'
  }) as unknown as MessageBlock

const mkTool = (
  id: string,
  messageId: string,
  toolId: string,
  status: MessageBlockStatus = MessageBlockStatus.SUCCESS
): MessageBlock =>
  ({
    id,
    messageId,
    type: MessageBlockType.TOOL,
    toolId,
    status,
    createdAt: '2026-12-10T00:00:00.000Z'
  }) as unknown as MessageBlock

/** 模拟执行计划（仅用于幂等验证；与适配器同语义：append 按位次插入，update 覆写 content）。 */
function applyPlanToLive(live: Message, liveBlocks: MessageBlock[], plan: StallMergePlan) {
  const blocks = [...live.blocks]
  const blockById = new Map(liveBlocks.map((b) => [b.id, b]))
  for (const action of plan.actions) {
    if (action.kind === 'append' && action.block) {
      if (!blocks.includes(action.blockId)) {
        const pos = Math.max(0, Math.min(action.position, blocks.length))
        blocks.splice(pos, 0, action.blockId)
      }
      blockById.set(action.blockId, action.block)
    } else if (action.kind === 'update' && action.changes) {
      const current = blockById.get(action.blockId)
      if (current) blockById.set(action.blockId, { ...current, ...action.changes } as MessageBlock)
    }
  }
  return {
    message: { ...live, blocks } as Message,
    blocks: blocks.map((id) => blockById.get(id)).filter((b): b is MessageBlock => Boolean(b))
  }
}

describe('planStallMerge（停滞追加式合并）', () => {
  it('① 缺失 block ⇒ 追加（target 命中当前回合 snapshot assistant）', () => {
    const live = mkMsg('live-1', 'assistant', ['blk_text_prt_1', 'blk_text_prt_3'])
    const liveBlocks = [mkText('blk_text_prt_1', 'live-1', 'A'), mkText('blk_text_prt_3', 'live-1', 'C')]
    const snap = [mkMsg('snap-1', 'assistant', ['blk_text_prt_1', 'blk_text_prt_2', 'blk_text_prt_3'])]
    const snapBlocks = [
      mkText('blk_text_prt_1', 'snap-1', 'A'),
      mkText('blk_text_prt_2', 'snap-1', 'B'),
      mkText('blk_text_prt_3', 'snap-1', 'C')
    ]

    const plan = planStallMerge(snap, snapBlocks, live, liveBlocks)
    expect(plan.targetMessageId).toBe('snap-1')
    expect(plan.appended).toBe(1)
    expect(plan.updated).toBe(0)
    expect(plan.actions).toHaveLength(1)
    expect(plan.actions[0]).toMatchObject({ kind: 'append', blockId: 'blk_text_prt_2', position: 1 })
  })

  it('② 顺序：多缺失块按 snapshot 顺序插到正确位次', () => {
    const live = mkMsg('live-1', 'assistant', ['blk_text_prt_1', 'blk_text_prt_3'])
    const liveBlocks = [mkText('blk_text_prt_1', 'live-1', 'A'), mkText('blk_text_prt_3', 'live-1', 'C')]
    const order = ['blk_text_prt_1', 'blk_text_prt_2', 'blk_text_prt_3', 'blk_text_prt_4']
    const snap = [mkMsg('snap-1', 'assistant', order)]
    const snapBlocks = order.map((id, i) => mkText(id, 'snap-1', String.fromCharCode(65 + i)))

    const plan = planStallMerge(snap, snapBlocks, live, liveBlocks)
    expect(plan.appended).toBe(2)
    expect(plan.actions.map((a) => [a.blockId, a.position])).toEqual([
      ['blk_text_prt_2', 1],
      ['blk_text_prt_4', 3]
    ])

    // 执行后顺序正确且不删除既有块
    const applied = applyPlanToLive(live, liveBlocks, plan)
    expect(applied.message.blocks).toEqual(order)
  })

  it('③ 陈旧更新：live 非在飞且 snapshot 文本更长 ⇒ 更新 content', () => {
    const live = mkMsg('live-1', 'assistant', ['blk_text_prt_1'])
    const liveBlocks = [mkText('blk_text_prt_1', 'live-1', 'ab')]
    const snap = [mkMsg('snap-1', 'assistant', ['blk_text_prt_1'])]
    const snapBlocks = [mkText('blk_text_prt_1', 'snap-1', 'abcdef')]

    const plan = planStallMerge(snap, snapBlocks, live, liveBlocks)
    expect(plan.updated).toBe(1)
    expect(plan.appended).toBe(0)
    expect(plan.actions[0]).toMatchObject({ kind: 'update', blockId: 'blk_text_prt_1' })
    expect((plan.actions[0].changes as { content?: string }).content).toBe('abcdef')
  })

  it('④ streaming 跳过：live 块在飞 ⇒ 绝不 clobber（即便 snapshot 更长）', () => {
    const live = mkMsg('live-1', 'assistant', ['blk_text_prt_1'])
    const liveBlocks = [mkText('blk_text_prt_1', 'live-1', 'ab', MessageBlockStatus.STREAMING)]
    const snap = [mkMsg('snap-1', 'assistant', ['blk_text_prt_1'])]
    const snapBlocks = [mkText('blk_text_prt_1', 'snap-1', 'abcdef')]

    const plan = planStallMerge(snap, snapBlocks, live, liveBlocks)
    expect(plan.actions).toHaveLength(0)
    expect(plan.appended).toBe(0)
    expect(plan.updated).toBe(0)
  })

  it('⑤ 幂等：同一 snapshot 重复执行计划结果不变，二次计划为空', () => {
    const live = mkMsg('live-1', 'assistant', ['blk_text_prt_1', 'blk_text_prt_3'])
    const liveBlocks = [mkText('blk_text_prt_1', 'live-1', 'A'), mkText('blk_text_prt_3', 'live-1', 'C')]
    const snap = [mkMsg('snap-1', 'assistant', ['blk_text_prt_1', 'blk_text_prt_2', 'blk_text_prt_3'])]
    const snapBlocks = [
      mkText('blk_text_prt_1', 'snap-1', 'A'),
      mkText('blk_text_prt_2', 'snap-1', 'B'),
      mkText('blk_text_prt_3', 'snap-1', 'C')
    ]

    const plan1 = planStallMerge(snap, snapBlocks, live, liveBlocks)
    const plan1Again = planStallMerge(snap, snapBlocks, live, liveBlocks)
    expect(plan1Again).toEqual(plan1) // 同一输入 → 同一计划

    const applied = applyPlanToLive(live, liveBlocks, plan1)
    const plan2 = planStallMerge(snap, snapBlocks, applied.message, applied.blocks)
    expect(plan2.actions, '执行一次后再次计划必须收敛为空（幂等）').toHaveLength(0)
  })

  it('⑥ 无交集 ⇒ 空计划（no-op）', () => {
    const live = mkMsg('live-1', 'assistant', ['blk_text_prt_x'])
    const liveBlocks = [mkText('blk_text_prt_x', 'live-1', 'X')]
    const snap = [mkMsg('snap-1', 'assistant', ['blk_text_prt_1', 'blk_text_prt_2'])]
    const snapBlocks = [mkText('blk_text_prt_1', 'snap-1', 'A'), mkText('blk_text_prt_2', 'snap-1', 'B')]

    const plan = planStallMerge(snap, snapBlocks, live, liveBlocks)
    expect(plan.targetMessageId).toBeNull()
    expect(plan.actions).toHaveLength(0)
  })

  it('⑦ 无 live 消息 ⇒ 空计划（不新建消息）', () => {
    const snap = [mkMsg('snap-1', 'assistant', ['blk_text_prt_1'])]
    const snapBlocks = [mkText('blk_text_prt_1', 'snap-1', 'A')]
    const plan = planStallMerge(snap, snapBlocks, null, [])
    expect(plan.actions).toHaveLength(0)
    expect(plan.targetMessageId).toBeNull()
  })

  it('⑧ 选中最后一条有交集的 snapshot assistant（当前回合优先）', () => {
    const live = mkMsg('live-1', 'assistant', ['blk_text_prt_1', 'blk_text_prt_2'])
    const liveBlocks = [mkText('blk_text_prt_1', 'live-1', 'A'), mkText('blk_text_prt_2', 'live-1', 'B')]
    const snap = [
      mkMsg('snap-old', 'assistant', ['blk_text_prt_1']),
      mkMsg('snap-new', 'assistant', ['blk_text_prt_1', 'blk_text_prt_2', 'blk_text_prt_3'])
    ]
    const snapBlocks = [
      mkText('blk_text_prt_1', 'snap-old', 'A'),
      mkText('blk_text_prt_2', 'snap-new', 'B'),
      mkText('blk_text_prt_3', 'snap-new', 'C')
    ]

    const plan = planStallMerge(snap, snapBlocks, live, liveBlocks)
    expect(plan.targetMessageId).toBe('snap-new')
    expect(plan.actions.map((a) => a.blockId)).toEqual(['blk_text_prt_3'])
  })

  it('⑨ tool-call 身份去重：live 已存在同 toolId 的块 ⇒ 不追加（D3 守卫）', () => {
    // 旧核/身份缺失路径：live tool 块落 uuid id，但 toolId(=callID) 相同。
    const live = mkMsg('live-1', 'assistant', ['blk_text_prt_1', 'uuid-tool-live'])
    const liveBlocks = [
      mkText('blk_text_prt_1', 'live-1', 'A'),
      mkTool('uuid-tool-live', 'live-1', 'call_1')
    ]
    const snap = [mkMsg('snap-1', 'assistant', ['blk_text_prt_1', 'blk_tool_call_1'])]
    const snapBlocks = [mkText('blk_text_prt_1', 'snap-1', 'A'), mkTool('blk_tool_call_1', 'snap-1', 'call_1')]

    const plan = planStallMerge(snap, snapBlocks, live, liveBlocks)
    expect(plan.targetMessageId, 'text 块交集使当前回合被选中').toBe('snap-1')
    expect(plan.actions, '同 toolId 已存在 ⇒ 跳过追加（防同内容两块）').toHaveLength(0)
    expect(plan.appended).toBe(0)
  })

  it('⑩ tool-call 身份不同 ⇒ 正常追加（D3 守卫不误杀）', () => {
    const live = mkMsg('live-1', 'assistant', ['blk_text_prt_1', 'uuid-tool-live'])
    const liveBlocks = [
      mkText('blk_text_prt_1', 'live-1', 'A'),
      mkTool('uuid-tool-live', 'live-1', 'call_1')
    ]
    const snap = [mkMsg('snap-1', 'assistant', ['blk_text_prt_1', 'blk_tool_call_2'])]
    const snapBlocks = [mkText('blk_text_prt_1', 'snap-1', 'A'), mkTool('blk_tool_call_2', 'snap-1', 'call_2')]

    const plan = planStallMerge(snap, snapBlocks, live, liveBlocks)
    expect(plan.appended).toBe(1)
    expect(plan.actions.map((a) => a.blockId)).toEqual(['blk_tool_call_2'])
  })

  /**
   * ⑪【2026-12-10 回合重放与重复渲染·红先证】合并回合 snapshot 不得前插旧回合块。
   *
   * 形态来源：kernel 历史构造器把「两 user 消息之间的连续 assistant」合并为一条 message，
   * blocks 顺序拼接（EurekaAgentService.ts:3607）。新 prompt 尚未落入快照（持久化滞后）时，
   * 当前 assistant 快照 = [旧回合块A, 旧回合块B, 当前回合块1, 当前回合块2]；live 仅含当前
   * 回合块1。修前 planStallMerge 以 previousPresentIndex=-1 把旧回合块插入 position 0/1
   * （头部前插）⇒ 人类所见「上回合大量内容闪到本次回复之上」。
   *
   * 判据：只追加当前回合**首个已 present 块之后**的缺失块；旧回合前导块一律不追加。
   * 红锚（修前）：appended=3（prev-a@0, prev-b@1, cur-2@3）、actions 含 prev-a/prev-b；
   * 修复后须 appended=1 且仅 cur-2，应用后块序 = [cur-1, cur-2]。
   */
  it('⑪ 合并回合 snapshot 前导旧块 ⇒ 不前插，仅追加当前回合后继块', () => {
    const live = mkMsg('live-cur', 'assistant', ['cur-1'])
    const liveBlocks = [mkText('cur-1', 'live-cur', 'C1')]
    const snap = [mkMsg('snap-merged', 'assistant', ['prev-a', 'prev-b', 'cur-1', 'cur-2'])]
    const snapBlocks = [
      mkText('prev-a', 'snap-merged', 'OLD-A'),
      mkText('prev-b', 'snap-merged', 'OLD-B'),
      mkText('cur-1', 'snap-merged', 'C1'),
      mkText('cur-2', 'snap-merged', 'C2')
    ]

    const plan = planStallMerge(snap, snapBlocks, live, liveBlocks)
    // 器械自检：target 命中合并回合
    expect(plan.targetMessageId, '自检：合并回合被选中').toBe('snap-merged')
    // 红锚：修前 appended=3 且含旧回合前导块
    expect(plan.appended, '旧回合前导块不得被追加，仅补平当前回合后继块').toBe(1)
    expect(plan.actions.map((a) => a.blockId)).toEqual(['cur-2'])
    expect(
      plan.actions.some((a) => a.blockId === 'prev-a' || a.blockId === 'prev-b'),
      '旧回合块不得前插到当前回复之上'
    ).toBe(false)

    // 应用后：旧内容 0、当前回合补平
    const applied = applyPlanToLive(live, liveBlocks, plan)
    expect(applied.message.blocks).toEqual(['cur-1', 'cur-2'])
  })
})
