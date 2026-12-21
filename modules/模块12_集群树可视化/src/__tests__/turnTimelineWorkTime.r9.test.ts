/**
 * f27 R9 T1 / REC-R-T 叶：跨回合时间线 + 工时口径（2026-10-26 真实样本）。
 *
 * 样本来源（只读取证）：`test_reports/f27/r9/survey_cross_turn.md` §4.2
 * - 根会话 cherry `session_1793029373660_buw2s3q1n` / 核 `ses_e871de983ffejHezxTnZltQJKK`
 * - 回合边界 = 根会话非续接 user 消息：
 *     turn1 `msg_178e21726001vR12n3NlqogWVq` 2026-10-26T15:44:05.414Z
 *     turn2 `msg_178e75fc8001y36cGxnfqdBsPP` 2026-10-26T15:49:51.688Z（“终止，我要继续用同一个subagent”）
 *     turn3 `msg_178fe393c0017QHLOb1A8AZM6C` 2026-10-26T16:14:49.148Z
 *     turn4 = `[治理回传]`（不计新回合）
 * - 直接子会话 `created_at`（cherry 行）：
 *     A `ses_e871d8e65ffelccUuFGQrSVxqi` 15:44:28.634Z
 *     B `ses_e871d8714ffez6WEBnyDItSeMH` 15:44:30.538Z
 *     D `ses_e871ce731ffemHbdx8Fo4paxNV` 15:45:11.534Z
 *     C `ses_e871b7dadffeAUop71g1eL9qxD` 15:46:44.133Z
 * - turn2 新建 child = 0（15:49:51.688 之后无新 cherry 行）⇒ 当前树只剩根。
 * - 复用事实：A/B 在 15:50:11/15:50:12 被第二次 prompt（child 自己的 user 消息），
 *   但 `created_at` / block `messageId` 均不变 ⇒ 数据层没有“新回合使用”的痕迹（survey §4.5）。
 *
 * 口径（不可“修正”）：
 * - `formatDuration(<1000ms) => null`（变更档 20261025 §四残余口径）；
 * - `computeTurnWorkTimeMs`：无有效子工时（childMs <= 0）⇒ null（HUD 不显示工时）；
 * - `computeWorkBreakdown`：任一 span 缺源 ⇒ 整体 null（不跳过、不估算）。
 *
 * 说明：endedAt 为**最小重建**（survey 只给了 child 起点与第二次 prompt 时刻），
 * 只在测试内用于验证区间求和口径，不冒充取证值。
 *
 * 红先证（两跑制）：`R9_RT_RED=1` 时期望被替换为反事实值 ⇒ 本 suite 必须变红。
 *
 * 运行：
 *   python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" \
 *     exec vitest run src/__tests__/turnTimelineWorkTime.r9.test.ts
 */
import { describe, expect, it } from 'vitest'

import { isGovernanceContinuationMessage } from '../domain/turnContinuation'
import { formatClock, formatDuration } from '../domain/time'
import {
  buildTurnTimeline,
  currentTreeChildIdSet,
  planTurnTimeline,
  selectRootTurnBoundaries,
  sortTurnPlansDesc,
  type TurnChildInput,
  type TurnMessageLike
} from '../domain/turnTimeline'
import {
  computeTurnWorkTimeMs,
  computeWorkBreakdown,
  computeWorkTimeMs,
  spanElapsedMs
} from '../domain/workTime'

// ============ 红先证开关（只改期望） ============

const RED = process.env.R9_RT_RED === '1'
const expectedGreen = <T>(green: T, red: T): T => (RED ? red : green)

const mustThrowAssertion = (fn: () => void): unknown => {
  try {
    fn()
  } catch (error) {
    return error
  }
  throw new Error('反事实断言未抛出（判据恒真）')
}

// ============ 真实样本（survey §4.2） ============

const T1 = '2026-10-26T15:44:05.414Z'
const T2 = '2026-10-26T15:49:51.688Z'
const T3 = '2026-10-26T16:14:49.148Z'
const T4_PUSH = '2026-10-26T16:15:43.224Z'

const ORIGIN_T1 = 'msg_178e21726001vR12n3NlqogWVq'
const ORIGIN_T2 = 'msg_178e75fc8001y36cGxnfqdBsPP'
const ORIGIN_T3 = 'msg_178fe393c0017QHLOb1A8AZM6C'
// survey 原文截断（`msg_178ff0c78001...`）；此处保留前缀 + 显式后缀，仅作 block 挂点。
const ORIGIN_PUSH = 'msg_178ff0c78001_governance_push'

const CHILD_A = 'ses_e871d8e65ffelccUuFGQrSVxqi'
const CHILD_B = 'ses_e871d8714ffez6WEBnyDItSeMH'
const CHILD_C = 'ses_e871b7dadffeAUop71g1eL9qxD'
const CHILD_D = 'ses_e871ce731ffemHbdx8Fo4paxNV'

const BLOCKS: Record<string, { type?: unknown; content?: unknown }> = {
  b_t1: { type: 'main_text', content: '开始本轮' },
  b_t2: { type: 'main_text', content: '终止，我要继续用同一个subagent' },
  b_t3: { type: 'main_text', content: '收尾' },
  b_push: { type: 'main_text', content: '[治理回传] 会话已恢复，继续' }
}

const blockOf = (id: unknown) => (typeof id === 'string' ? BLOCKS[id] : undefined)

const ROOT_MESSAGES: TurnMessageLike[] = [
  { id: ORIGIN_T1, role: 'user', createdAt: T1, blocks: ['b_t1'] },
  { id: 'msg_178e2177e001_assistant', role: 'assistant', createdAt: '2026-10-26T15:44:06.000Z', blocks: ['b_t1'] },
  { id: ORIGIN_T2, role: 'user', createdAt: T2, blocks: ['b_t2'] },
  { id: ORIGIN_T3, role: 'user', createdAt: T3, blocks: ['b_t3'] },
  { id: ORIGIN_PUSH, role: 'user', createdAt: T4_PUSH, blocks: ['b_push'] }
]

const CHILDREN: TurnChildInput[] = [
  { id: CHILD_A, createdAt: '2026-10-26T15:44:28.634Z' },
  { id: CHILD_B, createdAt: '2026-10-26T15:44:30.538Z' },
  { id: CHILD_D, createdAt: '2026-10-26T15:45:11.534Z' },
  { id: CHILD_C, createdAt: '2026-10-26T15:46:44.133Z' }
]

const PLAN = planTurnTimeline(
  selectRootTurnBoundaries(ROOT_MESSAGES, blockOf),
  CHILDREN
)

/** 最小重建的 turn1 子工时区间（见文件头注）。 */
const TURN1_SPANS = [
  { startedAt: '2026-10-26T15:44:28.634Z', endedAt: '2026-10-26T15:44:35.000Z' },
  { startedAt: '2026-10-26T15:44:30.538Z', endedAt: '2026-10-26T15:44:40.000Z' }
]

const TURN1_WINDOW_MS = Date.parse(T2) - Date.parse(T1) // 346274
const A_SPAN_MS = Date.parse('2026-10-26T15:44:35.000Z') - Date.parse('2026-10-26T15:44:28.634Z') // 6366
const B_SPAN_MS = Date.parse('2026-10-26T15:44:40.000Z') - Date.parse('2026-10-26T15:44:30.538Z') // 9462
const CHILD_MS = A_SPAN_MS + B_SPAN_MS // 15828

// ============ 1. 回合边界（治理回传不新开回合） ============

describe('R9 跨回合 · 回合边界（真实样本）', () => {
  it('selectRootTurnBoundaries：3 个真实回合，[治理回传] 不计新回合', () => {
    const boundaries = selectRootTurnBoundaries(ROOT_MESSAGES, blockOf)
    expect(boundaries.map((b) => b.originInputId)).toEqual(
      expectedGreen([ORIGIN_T1, ORIGIN_T2, ORIGIN_T3], [ORIGIN_T1, ORIGIN_T2, ORIGIN_T3, ORIGIN_PUSH])
    )
    expect(boundaries).toHaveLength(3)
    expect(boundaries[1].summary).toBe('终止，我要继续用同一个subagent')
    expect(boundaries[2].startedAt).toBe(T3)
  })

  it('isGovernanceContinuationMessage：turn4 的 push 消息被判为同回合续接', () => {
    const push = ROOT_MESSAGES[4]
    expect(isGovernanceContinuationMessage(push, blockOf)).toBe(expectedGreen(true, false))
    expect(isGovernanceContinuationMessage(ROOT_MESSAGES[2], blockOf)).toBe(false)
  })
})

// ============ 2. origin 不变 / 跨回合 child 复用 ============

describe('R9 跨回合 · origin 不变与复用落位', () => {
  it('planTurnTimeline：历史 origin 保持 turn1，当前 origin = turn3', () => {
    expect(PLAN.history.map((turn) => turn.originInputId)).toEqual([ORIGIN_T1, ORIGIN_T2])
    expect(PLAN.history[0].originInputId).toBe(expectedGreen(ORIGIN_T1, ORIGIN_T2))
    expect(PLAN.currentOrigin).toBe(ORIGIN_T3)
    expect(PLAN.currentWindowKnown).toBe(true)
  })

  it('两回合复用：A/B/C/D 的 created_at 属 turn1 ⇒ 全部落历史，当前回合为空', () => {
    expect(PLAN.history[0].childIds).toEqual(expectedGreen([CHILD_A, CHILD_B, CHILD_D, CHILD_C], []))
    expect(PLAN.history[1].childIds).toEqual([])
    expect(PLAN.currentChildIds).toEqual(expectedGreen([], [CHILD_A, CHILD_B]))
    expect(PLAN.unassignedChildIds).toEqual([])
    expect(PLAN.beforeFirstBoundaryIds).toEqual([])
  })

  it('复用不迁移节点：turn2 复用 A/B 后 A 仍在 turn1 历史（origin 不被改写）', () => {
    const reused = planTurnTimeline(
      selectRootTurnBoundaries(ROOT_MESSAGES, blockOf),
      CHILDREN
    )
    expect(reused.history[0].childIds).toContain(CHILD_A)
    expect(reused.history[0].childIds).toContain(CHILD_B)
    expect(reused.currentChildIds).not.toContain(CHILD_A)
    expect(reused.currentChildIds).not.toContain(CHILD_B)
    expect(currentTreeChildIdSet(reused).has(CHILD_A)).toBe(expectedGreen(false, true))
  })

  it('幂等：同一输入两次规划逐字相同（无内存态）', () => {
    const again = planTurnTimeline(
      selectRootTurnBoundaries(ROOT_MESSAGES, blockOf),
      CHILDREN
    )
    expect(again).toEqual(PLAN)
    expect(again).not.toBe(PLAN)
  })

  it('历史回合降序：turn2 在前、turn1 在后（createdAt 降序）', () => {
    const sorted = sortTurnPlansDesc(PLAN.history)
    expect(sorted.map((turn) => turn.originInputId)).toEqual(expectedGreen([ORIGIN_T2, ORIGIN_T1], [ORIGIN_T1]))
  })
})

// ============ 3. 边界：窗口未知 / 未归属 ============

describe('R9 跨回合 · 时间线边界', () => {
  it('最后边界 startedAt 缺失 ⇒ currentWindowKnown=false 且当前回合不吸收 child', () => {
    const plan = planTurnTimeline(
      [
        { originInputId: ORIGIN_T1, startedAt: T1, summary: null },
        { originInputId: ORIGIN_T2, startedAt: null, summary: null }
      ],
      CHILDREN
    )
    expect(plan.currentWindowKnown).toBe(expectedGreen(false, true))
    expect(plan.currentChildIds).toEqual([])
    expect(plan.currentOrigin).toBe(ORIGIN_T2)
  })

  it('无 created_at / 早于首边界 ⇒ unassigned / beforeFirst（不伪造归属）', () => {
    const plan = planTurnTimeline(
      selectRootTurnBoundaries(ROOT_MESSAGES, blockOf),
      [
        { id: 'child_no_time', createdAt: null },
        { id: 'child_pre', createdAt: '2026-10-26T15:40:00.000Z' },
        { id: 'child_bad', createdAt: 'not-a-date' }
      ]
    )
    expect(plan.unassignedChildIds).toEqual(expectedGreen(['child_no_time', 'child_bad'], []))
    expect(plan.beforeFirstBoundaryIds).toEqual(expectedGreen(['child_pre'], []))
    expect(plan.currentChildIds).toEqual([])
  })

  it('buildTurnTimeline：消息入口与 planTurnTimeline 口径一致', () => {
    const plan = buildTurnTimeline(ROOT_MESSAGES, CHILDREN, blockOf)
    expect(plan).toEqual(PLAN)
    expect(plan.boundaries).toHaveLength(expectedGreen(3, 4))
  })

  it('空输入：无边界 / 无 child，窗口不可判定', () => {
    const plan = buildTurnTimeline([], [])
    expect(plan.boundaries).toEqual([])
    expect(plan.currentOrigin).toBe(null)
    expect(plan.currentWindowKnown).toBe(false)
    expect(plan.history).toEqual([])
  })
})

// ============ 4. 工时区间 / null 口径 ============

describe('R9 跨回合 · 工时（区间 / null 口径）', () => {
  it('turn1 两子会话区间求和（6366 + 9462 = 15828）', () => {
    expect(spanElapsedMs(TURN1_SPANS[0])).toBe(A_SPAN_MS)
    expect(spanElapsedMs(TURN1_SPANS[1])).toBe(B_SPAN_MS)
    expect(computeWorkBreakdown({ rootElapsedMs: TURN1_WINDOW_MS, children: TURN1_SPANS })).toEqual(
      expectedGreen(
        { rootMs: 346274, childMs: 15828, totalMs: 362102 },
        { rootMs: 346274, childMs: 0, totalMs: 346274 }
      )
    )
    expect(computeWorkTimeMs({ rootElapsedMs: TURN1_WINDOW_MS, children: TURN1_SPANS })).toBe(
      expectedGreen(362102, 346274)
    )
    expect(computeTurnWorkTimeMs({ rootElapsedMs: TURN1_WINDOW_MS, children: TURN1_SPANS })).toBe(362102)
  })

  it('turn2 新建 child = 0 ⇒ 回合工时 null（HUD 不显示），窗口工时仍为 root', () => {
    const input = { rootElapsedMs: TURN1_WINDOW_MS, children: [] }
    expect(computeTurnWorkTimeMs(input)).toBe(expectedGreen(null, TURN1_WINDOW_MS))
    expect(computeWorkTimeMs(input)).toBe(TURN1_WINDOW_MS)
    expect(computeTurnWorkTimeMs(input)).not.toBe(0)
  })

  it('复用 child 的“本次使用”区间 ≠ 用 created_at 起算的虚高值', () => {
    const reuseSpan = {
      startedAt: '2026-10-26T15:50:11.069Z', // child 第二次被 prompt（survey §4.2）
      endedAt: '2026-10-26T15:50:13.000Z'
    }
    const createdBased =
      Date.parse('2026-10-26T15:50:13.000Z') - Date.parse('2026-10-26T15:44:28.634Z')
    expect(spanElapsedMs(reuseSpan)).toBe(expectedGreen(1931, createdBased))
    expect(spanElapsedMs(reuseSpan)).not.toBe(createdBased)
    expect(formatDuration(1931)).toBe('00:01')
    expect(formatDuration(createdBased)).toBe(expectedGreen('05:44', '00:01'))
  })

  it('running 口径：取 now；缺终点 / 终点早于起点 ⇒ null', () => {
    const now = Date.parse('2026-10-26T15:50:14.069Z')
    expect(spanElapsedMs({ startedAt: '2026-10-26T15:50:11.069Z', running: true }, now)).toBe(
      expectedGreen(3000, 1931)
    )
    expect(spanElapsedMs({ startedAt: '2026-10-26T15:50:11.069Z' })).toBe(null)
    expect(
      spanElapsedMs({ startedAt: '2026-10-26T15:50:13.000Z', endedAt: '2026-10-26T15:50:11.069Z' })
    ).toBe(null)
    expect(spanElapsedMs({ startedAt: 'not-a-date', endedAt: '2026-10-26T15:50:13.000Z' })).toBe(null)
  })

  it('任一 span 缺源 ⇒ 整体 null（不跳过、不估算、不是 0）', () => {
    const partial = computeWorkBreakdown({
      rootElapsedMs: TURN1_WINDOW_MS,
      children: [TURN1_SPANS[0], { startedAt: '2026-10-26T15:50:11.069Z' }]
    })
    expect(partial).toBe(expectedGreen(null, { rootMs: 346274, childMs: 6366, totalMs: 352640 }))
    expect(computeWorkTimeMs({ rootElapsedMs: TURN1_WINDOW_MS, children: [{ startedAt: '2026-10-26T15:50:11.069Z' }] })).toBe(null)
    expect(computeTurnWorkTimeMs({ rootElapsedMs: TURN1_WINDOW_MS, children: [{ startedAt: '2026-10-26T15:50:11.069Z' }] })).toBe(null)
  })

  it('root 边界 0 / 999 / 1000 / 负数：totalMs > 0 与 childMs > 0 两条判据', () => {
    expect(computeWorkTimeMs({ rootElapsedMs: 0, children: [] })).toBe(null)
    expect(computeWorkTimeMs({ rootElapsedMs: 999, children: [] })).toBe(expectedGreen(999, null))
    expect(computeWorkTimeMs({ rootElapsedMs: 1000, children: [] })).toBe(1000)
    expect(computeWorkTimeMs({ rootElapsedMs: -1, children: [] })).toBe(null)
    expect(computeWorkTimeMs({ rootElapsedMs: Number.NaN, children: [] })).toBe(null)
    expect(
      computeTurnWorkTimeMs({
        rootElapsedMs: 0,
        children: [{ startedAt: '2026-10-26T15:44:28.634Z', endedAt: '2026-10-26T15:44:28.634Z' }]
      })
    ).toBe(null)
  })
})

// ============ 5. 展示口径（formatDuration / formatClock） ============

describe('R9 跨回合 · 展示口径', () => {
  it('formatDuration：<1000ms ⇒ null（原口径）；1000 ⇒ 00:01；真实窗口 05:46', () => {
    expect(formatDuration(999)).toBe(expectedGreen(null, '00:00'))
    expect(formatDuration(0)).toBe(null)
    expect(formatDuration(1000)).toBe('00:01')
    expect(formatDuration(CHILD_MS)).toBe('00:15')
    expect(formatDuration(TURN1_WINDOW_MS)).toBe('05:46')
    expect(formatDuration(-1)).toBe(null)
  })

  it('formatClock：同一时刻的不同时区表示逐字相同（TZ 无关等价）', () => {
    const sameInstant = formatClock('2026-10-26T23:44:05.414+08:00')
    expect(formatClock(T1)).toBe(sameInstant)
    expect(formatClock(T1)).toMatch(/^\d{2}:\d{2}:\d{2}$/)
    expect(formatClock('not-a-date')).toBe(null)
  })
})

// ============ 6. 器械自检（判据非恒真） ============

describe('R9 跨回合 · 红先证自检', () => {
  it('反事实：故意错期望必须抛 AssertionError', () => {
    const error = mustThrowAssertion(() => expect(PLAN.currentChildIds).toEqual([CHILD_A]))
    expect((error as Error).name).toBe('AssertionError')
  })

  it('工时判据能红：故意把 null 期望成 0 必须抛错', () => {
    const error = mustThrowAssertion(() =>
      expect(computeTurnWorkTimeMs({ rootElapsedMs: 346274, children: [] })).toBe(0)
    )
    expect((error as Error).name).toBe('AssertionError')
  })

  it('RED 开关本身可观测（GREEN 跑必须关闭）', () => {
    expect(RED).toBe(expectedGreen(false, true))
  })
})
