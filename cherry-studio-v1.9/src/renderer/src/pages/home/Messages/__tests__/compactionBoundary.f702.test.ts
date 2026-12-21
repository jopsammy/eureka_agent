import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

import { findCompactionBoundaryMessageId } from '../compactionBoundary'

const read = (rel: string): string => readFileSync(new URL(rel, import.meta.url), 'utf8')

const bannerSource = read('../CompactionStatusBanner.tsx')
const messagesSource = read('../Messages.tsx')
const agentSessionSource = read('../../../agents/components/AgentSessionMessages.tsx')
const blockSource = read('../CompactionBoundaryBlock.tsx')

describe('findCompactionBoundaryMessageId（压缩边界定位，纯逻辑）', () => {
  const messages = [
    { id: 'm_newest', role: 'assistant', createdAt: '2026-12-10T00:00:12.000Z' },
    { id: 'm2', role: 'assistant', createdAt: '2026-12-10T00:00:10.000Z' },
    { id: 'm1', role: 'user', createdAt: '2026-12-10T00:00:05.000Z' },
    { id: 'm_old', role: 'user', createdAt: '2026-12-10T00:00:01.000Z' }
  ]

  it('逆序 displayMessages + started_at_ms → 取 <= started 的最大 createdAt', () => {
    const started = Date.parse('2026-12-10T00:00:10.500Z')
    expect(findCompactionBoundaryMessageId(messages, started)).toBe('m2')
  })

  it('无 started_at_ms → null', () => {
    expect(findCompactionBoundaryMessageId(messages, null)).toBeNull()
    expect(findCompactionBoundaryMessageId(messages, undefined)).toBeNull()
  })

  it('无消息 → null', () => {
    expect(findCompactionBoundaryMessageId([], Date.now())).toBeNull()
    expect(findCompactionBoundaryMessageId(null, Date.now())).toBeNull()
  })

  it('所有消息都晚于 started → null（不误取最新）', () => {
    const started = Date.parse('2026-12-09T00:00:00.000Z')
    expect(findCompactionBoundaryMessageId(messages, started)).toBeNull()
  })

  it('boundary_message_id 优先（存在时直接采用；无 started 亦可）', () => {
    expect(findCompactionBoundaryMessageId(messages, Date.parse('2026-12-10T00:00:10.500Z'), 'm1')).toBe('m1')
    expect(findCompactionBoundaryMessageId(messages, null, 'm1')).toBe('m1')
    expect(findCompactionBoundaryMessageId(messages, Date.parse('2026-12-10T00:00:10.500Z'), 'not_in_list')).toBe('m2')
  })

  it('排除 type=clear 等非对话消息', () => {
    const withClear = [
      { id: 'clear1', role: 'user', type: 'clear', createdAt: '2026-12-10T00:00:09.000Z' },
      { id: 'm1', role: 'user', createdAt: '2026-12-10T00:00:05.000Z' }
    ]
    const started = Date.parse('2026-12-10T00:00:10.500Z')
    expect(findCompactionBoundaryMessageId(withClear, started)).toBe('m1')
  })
})

describe('压缩完成态：时间线分割块（源码断言）', () => {
  it('CompactionStatusBanner 成功态 return null，且无 sticky 悬浮条', () => {
    expect(bannerSource).toMatch(/if \(state === 'succeeded'\) \{\s*return null/)
    expect(bannerSource).not.toContain('position: sticky')
    expect(bannerSource).not.toContain('top: 8px')
    expect(bannerSource).not.toContain('succeededNoSeq')
    expect(bannerSource).toContain('position: static')
  })

  it('Messages / AgentSessionMessages 插入 CompactionBoundaryBlock 于边界 group 前', () => {
    for (const source of [messagesSource, agentSessionSource]) {
      expect(source).toContain('CompactionBoundaryBlock')
      expect(source).toContain('findCompactionBoundaryMessageId')
      expect(source).toContain('compactionBoundaryGroupKey')
      expect(source).toMatch(/key === compactionBoundaryGroupKey && succeededCompaction/)
    }
  })

  it('CompactionBoundaryBlock：data 锚 + label/seq/摘要 + 静态（非 sticky）', () => {
    expect(blockSource).toContain('data-eureka-compaction-boundary="true"')
    expect(blockSource).toContain('data-eureka-compaction-state="succeeded"')
    expect(blockSource).toContain('compaction.boundary.compacted')
    expect(blockSource).toContain('compaction.boundary.seq')
    expect(blockSource).toContain('compaction.boundary.viewSummary')
    expect(blockSource).toContain('compaction.boundary.hideSummary')
    expect(blockSource).toContain('white-space: pre-wrap')
    expect(blockSource).toContain('position: static')
    expect(blockSource).not.toContain('position: sticky')
    expect(blockSource).not.toContain('compaction.banner.retry')
    expect(blockSource).not.toContain('compaction.banner.cancel')
  })
})

// ==== 压缩中呼吸动效（2026-12-12）====
// 用户反馈：压缩功能正确但压缩过程 GUI 没有任何呼吸动效；需明显且克制的呼吸/脉冲。
// 机判锚：data-eureka-compaction-breathe="true"，仅在 state==='compacting' 渲染；
// failed/cancelled 不得呼吸；succeeded 仍 return null。prefers-reduced-motion 降级为静态可读。
// 说明（测试口径，见变更档）：本仓 §4.8 规定 jsdom 不可挂载 React 树、渲染组件只能走
// renderer-browser；而 renderer-browser 的 include 清单位于 cherry 根 vitest.config.ts（非本叶
// 可写面）。故与既有压缩 UI 锚（compactionBoundary.f702.test 对 blockSource 的断言）同口径，
// 以源码结构断言钉住「仅在 compacting 分支渲染呼吸锚」。
describe('压缩中呼吸动效（GUI active 呼吸，2026-12-12）', () => {
  const BREATHE_RED = typeof process !== 'undefined' && process.env?.COMPACTION_BREATHE_RED === '1'
  const breatheAnchor = 'data-eureka-compaction-breathe="true"'
  const compactingIdx = bannerSource.indexOf("state === 'compacting'")
  const failedIdx = bannerSource.indexOf("state === 'failed'")
  const cancelledIdx = bannerSource.indexOf("state === 'cancelled'")

  it('1) compacting 分支渲染呼吸锚（仅 active）', () => {
    expect(compactingIdx).toBeGreaterThan(0)
    expect(bannerSource).toContain(breatheAnchor)
    const breatheIdx = bannerSource.indexOf(breatheAnchor)
    expect(breatheIdx).toBeGreaterThan(compactingIdx)
    expect(breatheIdx).toBeLessThan(failedIdx)
  })

  it('2) failed / cancelled 分支不含呼吸锚；succeeded 仍 return null', () => {
    expect(failedIdx).toBeGreaterThan(compactingIdx)
    expect(cancelledIdx).toBeGreaterThan(failedIdx)
    const failedBlock = bannerSource.slice(failedIdx, cancelledIdx)
    const cancelledBlock = bannerSource.slice(cancelledIdx)
    expect(failedBlock).not.toContain('data-eureka-compaction-breathe')
    expect(cancelledBlock).not.toContain('data-eureka-compaction-breathe')
    expect(bannerSource).toMatch(/if \(state === 'succeeded'\) \{\s*return null/)
  })

  it('3) prefers-reduced-motion 降级存在（静态可读，不靠动画传达状态）', () => {
    expect(bannerSource).toContain('prefers-reduced-motion')
    expect(bannerSource).toContain('animation: none')
  })

  it('呼吸点参数：三点 / 5px / primary / 1.8s / index*0.18s', () => {
    expect(bannerSource).toMatch(/\[0,\s*1,\s*2\]/)
    expect(bannerSource).toContain('5px')
    expect(bannerSource).toContain('var(--color-primary)')
    expect(bannerSource).toContain('1.8s')
    expect(bannerSource).toContain('0.18')
  })

  it('不改变 data-eureka-compaction-state（语义/状态机不动）', () => {
    expect(bannerSource).toContain('data-eureka-compaction-state={state}')
  })

  it('RED counterfactual：呼吸锚断言可失败（区分力证明）', () => {
    if (!BREATHE_RED) return
    expect(bannerSource).toContain('data-eureka-compaction-breathe="__absent__"')
  })
})
