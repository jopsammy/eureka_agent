/**
 * 第二通道收敛红先证：冷启动「!hasSynced ∧ 回合进行中」核快照取数模式（2026-12-10）。
 *
 * 变更档：.trae/documents/20261210_模块8_回合重放与重复渲染修复.md §五。
 *
 * 判据：
 * - 危险窗 `!hasSynced ∧ turnInProgress` ⇒ 必须 `merge`（add-only 对账合并、保留乐观回合），
 *   不得 `replace`（REPLACE 冲掉尚不在核快照内的乐观回合 ⇒ coalesce 折叠旧内容）。
 * - F20 RT D2 保留：空 store 冷启动（turnInProgress=false）⇒ `replace`（重启恢复 running
 *   回合仍需核快照）。
 * - 既有延迟：`hasSynced ∧ turnInProgress` ⇒ `local`（零变化）。
 * - 无取数需求 ⇒ `local`。
 *
 * 红锚（修前）：危险输入在旧公式（need ? (hasSynced∧turnInProgress?local:replace) : local）下
 * 返回 `replace`；后果用例在 REPLACE 冲掉乐观 user 后由真实 coalesceTurnFragments 折叠旧块。
 */
import { AssistantMessageStatus, type Message } from '@renderer/types/newMessage'
import { describe, expect, it } from 'vitest'

import { coalesceTurnFragments } from '@renderer/pages/agents/components/turnCoalesce'
import { isAgentTurnInProgress } from '@renderer/services/subagent/finalReplyReconcile'

import { decideKernelSnapshotMode, type KernelSnapshotMode } from '../kernelSnapshotDecision'

const base = {
  dirty: false,
  hasCache: true,
  hasSynced: true,
  frameGapSuspect: false,
  turnInProgress: false
}

describe('decideKernelSnapshotMode（挂载期核快照取数模式）', () => {
  it('【红锚】危险窗 !hasSynced ∧ turnInProgress ⇒ merge（不得 replace）', () => {
    const mode = decideKernelSnapshotMode({ ...base, hasSynced: false, turnInProgress: true })
    expect(mode, '冷启动首挂载 + 回合进行中必须对账合并，不得 REPLACE 冲掉乐观回合').toBe('merge')
    // 反事实锚：旧公式在此输入返回 replace（证明红侧非恒真）。
    const oldFormula = (i: typeof base): KernelSnapshotMode => {
      const need = i.dirty || !i.hasCache || !i.hasSynced || i.frameGapSuspect
      return !need ? 'local' : i.hasSynced && i.turnInProgress ? 'local' : 'replace'
    }
    expect(oldFormula({ ...base, hasSynced: false, turnInProgress: true })).toBe('replace')
  })

  it('D2 保留：空 store 冷启动（turnInProgress=false）⇒ replace（恢复 running 回合）', () => {
    expect(decideKernelSnapshotMode({ ...base, hasCache: false, hasSynced: false, turnInProgress: false })).toBe(
      'replace'
    )
    expect(decideKernelSnapshotMode({ ...base, dirty: true, hasSynced: false, turnInProgress: false })).toBe('replace')
  })

  it('既有延迟：已同步 ∧ 回合进行中 ⇒ local（零变化）', () => {
    expect(decideKernelSnapshotMode({ ...base, dirty: true, hasSynced: true, turnInProgress: true })).toBe('local')
  })

  it('无取数需求（干净 + 有缓存 + 已同步 + 无疑云 + 非进行中）⇒ local', () => {
    expect(decideKernelSnapshotMode({ ...base })).toBe('local')
  })
})

// ===== 后果用例：模式 → REPLACE/保留 → coalesce 是否折叠旧内容 =====
const OLD_BLOCK = 'blk-old'
const NEW_BLOCK = 'blk-new'

const mk = (partial: Partial<Message> & Pick<Message, 'id' | 'role'>): Message =>
  ({
    assistantId: 'agent-a',
    topicId: 'agent-session:s1',
    createdAt: '2026-12-10T00:00:00.000Z',
    status: AssistantMessageStatus.SUCCESS,
    blocks: [],
    ...partial
  }) as Message

const uPrev = mk({ id: 'u-prev', role: 'user', blocks: ['blk-u-prev'] })
const aPrev = mk({ id: 'round_prev', role: 'assistant', blocks: [OLD_BLOCK], status: AssistantMessageStatus.SUCCESS })
const uNew = mk({ id: 'u-new', role: 'user', blocks: ['blk-u-new'], createdAt: '2026-12-10T00:01:00.000Z' })
const aNew = mk({
  id: 'a-new',
  role: 'assistant',
  askId: 'u-new',
  blocks: [NEW_BLOCK],
  status: AssistantMessageStatus.PROCESSING,
  createdAt: '2026-12-10T00:01:01.000Z'
})

/** 以取数模式驱动 topic 投影：replace = 核快照覆盖（冲掉乐观回合）；merge/local = 保留（add-only 不破坏）。 */
const applyMode = (mode: KernelSnapshotMode, current: Message[], kernelSnapshot: Message[]): Message[] => {
  if (mode === 'replace') return kernelSnapshot.slice()
  return current // merge(add-only)/local：保留乐观回合（最坏形态也不冲掉）
}

/**
 * 复现「重启后首挂载 + 回合进行中」的 syncFromKernel 一拍：
 * 进行中判定用真实 `isAgentTurnInProgress`；REPLACE 冲掉乐观 user 后用真实 `coalesceTurnFragments`
 * 观察旧块是否折叠进新回合。
 */
const runColdMountInProgress = (): Message[] => {
  const kernelSnapshot = [uPrev, aPrev] // 核快照尚不含本回合
  let current: Message[] = [uPrev, aPrev, uNew] // 乐观 user 先置入
  const turnInProgress = isAgentTurnInProgress(current, true) // 真实谓词：user + runIntent ⇒ true
  const mode = decideKernelSnapshotMode({
    dirty: false,
    hasCache: true,
    hasSynced: false, // 进程重启后首挂载
    frameGapSuspect: false,
    turnInProgress
  })
  current = applyMode(mode, current, kernelSnapshot)
  current = [...current, aNew] // assistant 随后物化
  return coalesceTurnFragments(current)
}

describe('后果：危险窗 REPLACE ⇒ coalesce 折叠旧内容（旧内容闪入新对话红锚）', () => {
  it('新回合 assistant 不得携带上一回合 OLD 块；乐观 user 不被冲掉', () => {
    const coalesced = runColdMountInProgress()
    const newCarrier = coalesced.find((m) => (m.blocks ?? []).includes(NEW_BLOCK))
    expect(newCarrier, 'NEW 块必须有承载消息').toBeTruthy()
    expect(
      (newCarrier!.blocks ?? []).includes(OLD_BLOCK),
      '新回合 assistant 不得折叠上一回合 OLD 块（旧内容闪入新对话）'
    ).toBe(false)
    expect(coalesced.some((m) => m.id === 'u-new'), '乐观 user 不应被快照 REPLACE 冲掉').toBe(true)
  })
})
