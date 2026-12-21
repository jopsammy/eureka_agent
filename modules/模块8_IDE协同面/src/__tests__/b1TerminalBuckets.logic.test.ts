/**
 * F21 B1 —— 多终端实例桶模型 纯逻辑层对抗测试（通道 A · 逻辑层）。
 *
 * 变更文档：.trae/documents/20261006_模块8_多终端标签页与invocation契约.md（模块8-20261006-07）。
 * 人类终裁（2026-10-06）：「B1 会话分组+调用级 tab ✓；否决分屏」。
 * 设计上游：test_reports/f21/r1_research/research_report.md §多终端设计 v2（§5.2 实例模型 / §5.5 帧路由）。
 *
 * 红先证（popper-sword-coding 两跑制）：
 * - RED = 本文件对改前实现跑出断言失败（store 无 terminalBuckets / activeTerminalKey /
 *   closeTerminalBucket / setActiveTerminalKey / resolveActiveTerminalKey /
 *   groupTerminalBucketsBySession——机制缺位红，证据 red_buckets_logic.txt）；
 * - GREEN = 实施后全绿（证据 green_buckets_logic.txt）。
 * import 面只用既有导出（新 API 经 unknown-cast 可选访问）⇒ 改前 collect 不炸，红可归因。
 *
 * 探针与基线（popper-sword-coding 步骤②）：
 * - 观测面 = store 单例 state（terminalBuckets/activeTerminalKey/terminalFrames）；
 * - 基线 = 期望终态（设计 v2 §5.2 生命周期表）；批窗常量 = store 既有 BATCH_WINDOW_MS
 *   （+10ms 余量，标定依据 = 该常量本身——r1a 同款写法）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import * as storeModule from '../idePanelStore'
import { idePanelStore, resetIdePanelStoreForTest, BATCH_WINDOW_MS } from '../idePanelStore'
import type { IdePanelTerminalStreamEvent } from '../types'

/** 桶视图（结构镜像实现；不经 import type 取新类型——改前 collect 安全）。 */
interface BucketView {
  key: string
  base_key: string
  session_id: string
  agent: string
  invocation_id: string | null
  command: string
  seq: number
  frames: IdePanelTerminalStreamEvent[]
  finished: boolean
  exitCode: number | null
}

type StateView = {
  terminalBuckets?: BucketView[]
  activeTerminalKey?: string | null
  terminalFrames: IdePanelTerminalStreamEvent[]
}

const stateOf = (): StateView => idePanelStore.getState() as unknown as StateView
const buckets = (): BucketView[] => stateOf().terminalBuckets ?? []

const base = (): Record<string, unknown> => ({
  session_id: 'ses-a',
  agent: 'main',
  command: 'echo hi',
  stream: 'stdout',
  ts: '2026-10-06T00:00:00Z',
  event_id: 'e-base'
})
const start = (over: Record<string, unknown> = {}): IdePanelTerminalStreamEvent =>
  ({ ...base(), ...over }) as unknown as IdePanelTerminalStreamEvent
const chunk = (over: Record<string, unknown> = {}): IdePanelTerminalStreamEvent =>
  ({ ...base(), chunk: 'out\n', ...over }) as unknown as IdePanelTerminalStreamEvent
const exit = (over: Record<string, unknown> = {}): IdePanelTerminalStreamEvent =>
  ({ ...base(), exit_code: 0, ...over }) as unknown as IdePanelTerminalStreamEvent

/** 推帧 + 推进批窗（BATCH_WINDOW_MS + 10ms 余量）。 */
const push = (...frames: IdePanelTerminalStreamEvent[]): void => {
  for (const f of frames) idePanelStore.addTerminalFrame(f)
  vi.advanceTimersByTime(BATCH_WINDOW_MS + 10)
}

const asMethods = (): {
  closeTerminalBucket?: (key: string) => void
  setActiveTerminalKey?: (key: string | null) => void
} => idePanelStore as unknown as {
  closeTerminalBucket?: (key: string) => void
  setActiveTerminalKey?: (key: string | null) => void
}

beforeEach(() => {
  vi.useFakeTimers()
  resetIdePanelStoreForTest()
})

afterEach(() => {
  vi.useRealTimers()
})

describe('B1-L1：开桶（called 帧自动开桶；契约核心价值 = 重跑同命令可区分）', () => {
  it('同会话同命令两次调用（不同 invocation_id）→ 独立两桶', () => {
    push(start({ invocation_id: 'c1', event_id: 'e1' }))
    expect(buckets(), '改前红：桶模型缺位（terminalBuckets undefined）').toHaveLength(1)
    expect(buckets()[0].key).toBe('ses-a::c1')
    expect(buckets()[0].invocation_id).toBe('c1')
    expect(buckets()[0].command).toBe('echo hi')
    push(start({ invocation_id: 'c2', event_id: 'e2' }))
    expect(buckets(), '同命令两次调用 → 两桶（command 折叠不满足需求）').toHaveLength(2)
    expect(buckets().map((b) => b.key)).toEqual(['ses-a::c1', 'ses-a::c2'])
  })

  it('未标注兼容桶：无 invocation_id 旧帧归入同会话 __unlabeled__ 桶', () => {
    push(start({ event_id: 'e1' }), start({ event_id: 'e2' }))
    expect(buckets()).toHaveLength(1)
    expect(buckets()[0].key).toBe('ses-a::__unlabeled__')
    expect(buckets()[0].invocation_id).toBeNull()
    expect(buckets()[0].frames).toHaveLength(2)
  })
})

describe('B1-L2：生命周期（完成态不关闭 / 手动关 / 世代重开）', () => {
  it('exit 帧 → 完成态不关闭（finished=true + exitCode，桶保留）', () => {
    push(
      start({ invocation_id: 'c1', event_id: 'e1' }),
      chunk({ invocation_id: 'c1', event_id: 'e2' }),
      exit({ invocation_id: 'c1', exit_code: 0, event_id: 'e3' })
    )
    expect(buckets()).toHaveLength(1)
    const b = buckets()[0]
    expect(b.finished).toBe(true)
    expect(b.exitCode).toBe(0)
    expect(b.frames).toHaveLength(3)
    expect(stateOf().terminalFrames).toHaveLength(3)
  })

  it('手动关（closeTerminalBucket）：桶移除；运行中关闭后尾帧不复活（孤儿帧丢弃）', () => {
    push(start({ invocation_id: 'c1', event_id: 'e1' }))
    const m = asMethods()
    expect(m.closeTerminalBucket, '改前红：closeTerminalBucket 缺位').toBeTypeOf('function')
    m.closeTerminalBucket!('ses-a::c1')
    expect(buckets()).toHaveLength(0)
    // 关闭后同调用尾帧（chunk/exit）到达 → 无开桶对应 → 丢弃（不复活 tab）
    push(chunk({ invocation_id: 'c1', event_id: 'e2' }), exit({ invocation_id: 'c1', event_id: 'e3' }))
    expect(buckets(), '孤儿帧不复活桶').toHaveLength(0)
    // 新调用（新开始帧）正常开桶
    push(start({ invocation_id: 'c2', event_id: 'e4' }))
    expect(buckets()).toHaveLength(1)
  })

  it('同基键完成后重开 → 世代新桶（seq 键唯一——重跑同命令可区分）', () => {
    push(start({ invocation_id: 'c1', event_id: 'e1' }), exit({ invocation_id: 'c1', event_id: 'e2' }))
    push(start({ invocation_id: 'c1', event_id: 'e3' }), exit({ invocation_id: 'c1', event_id: 'e4' }))
    const c1 = buckets().filter((b) => b.base_key === 'ses-a::c1')
    expect(c1).toHaveLength(2)
    expect(new Set(c1.map((b) => b.key)).size, '键唯一（世代后缀）').toBe(2)
  })
})

describe('B1-L3：配额（每桶 ring 200 / 桶上限 50 淘汰最旧已完成 / 运行中永不淘汰）', () => {
  it('每桶 ring 200：221 帧 → 保留 200（尾窗）', () => {
    push(start({ invocation_id: 'c1', event_id: 'e0' }))
    for (let i = 1; i <= 220; i += 1) push(chunk({ invocation_id: 'c1', event_id: `e${i}` }))
    const b = buckets()[0]
    expect(b.frames).toHaveLength(200)
    expect(b.frames.at(-1)!.event_id).toBe('e220')
    expect(
      b.frames.some((f) => f.event_id === 'e0'),
      '最旧帧出环'
    ).toBe(false)
  })

  it('超限淘汰：>50 桶淘汰最旧已完成；运行中桶永不淘汰', () => {
    for (let i = 1; i <= 50; i += 1) {
      push(start({ invocation_id: `c${i}`, event_id: `s${i}` }), exit({ invocation_id: `c${i}`, event_id: `x${i}` }))
    }
    expect(buckets()).toHaveLength(50)
    push(start({ invocation_id: 'c51', event_id: 's51' }), exit({ invocation_id: 'c51', event_id: 'x51' }))
    expect(buckets(), '超限 → 淘汰最旧已完成（c1）').toHaveLength(50)
    expect(buckets().some((b) => b.key === 'ses-a::c1')).toBe(false)
    expect(buckets().some((b) => b.key === 'ses-a::c51')).toBe(true)
    // 运行中不淘汰：再开 1 运行中 → 淘汰下一个最旧已完成（c2），run1 留存
    push(start({ invocation_id: 'run1', event_id: 'sr1' }))
    expect(buckets().some((b) => b.key === 'ses-a::c2'), '最旧已完成继续被淘汰').toBe(false)
    expect(buckets().some((b) => b.key === 'ses-a::run1'), '运行中桶留存').toBe(true)
    expect(buckets()).toHaveLength(50)
  })
})

describe('B1-L4：选定与派生（activeTerminalKey / 回退最新 / 分组）', () => {
  it('activeTerminalKey：set 生效 / 关闭清空 / 失效回退最新桶', () => {
    push(start({ invocation_id: 'c1', event_id: 'e1' }), start({ invocation_id: 'c2', event_id: 'e2' }))
    const m = asMethods()
    expect(m.setActiveTerminalKey, '改前红：setActiveTerminalKey 缺位').toBeTypeOf('function')
    m.setActiveTerminalKey!('ses-a::c1')
    expect(stateOf().activeTerminalKey).toBe('ses-a::c1')
    m.closeTerminalBucket!('ses-a::c1')
    expect(stateOf().activeTerminalKey, '关闭激活桶 → active 清空（派生回退）').toBeNull()
    const resolve = storeModule as unknown as {
      resolveActiveTerminalKey?: (key: string | null, bs: BucketView[]) => string | null
    }
    expect(resolve.resolveActiveTerminalKey, '改前红：resolveActiveTerminalKey 缺位').toBeTypeOf('function')
    expect(resolve.resolveActiveTerminalKey!('ses-a::gone', buckets())).toBe('ses-a::c2')
    expect(resolve.resolveActiveTerminalKey!(null, buckets())).toBe('ses-a::c2')
    expect(resolve.resolveActiveTerminalKey!(null, [])).toBeNull()
  })

  it('groupTerminalBucketsBySession：按会话分组（首见序）+ 组内 seq 序', () => {
    push(start({ session_id: 'ses-b', invocation_id: 'b1', event_id: 'e1' }))
    push(
      start({ session_id: 'ses-a', invocation_id: 'a1', event_id: 'e2' }),
      start({ session_id: 'ses-a', invocation_id: 'a2', event_id: 'e3' })
    )
    const group = storeModule as unknown as {
      groupTerminalBucketsBySession?: (bs: BucketView[]) => Array<{ session_id: string; buckets: BucketView[] }>
    }
    expect(group.groupTerminalBucketsBySession, '改前红：分组 helper 缺位').toBeTypeOf('function')
    const gs = group.groupTerminalBucketsBySession!(buckets())
    expect(gs.map((g) => g.session_id)).toEqual(['ses-b', 'ses-a'])
    expect(gs[1].buckets.map((b) => b.key)).toEqual(['ses-a::a1', 'ses-a::a2'])
  })
})

describe('B1-L5：兼容视图（terminalFrames 跨桶拼接——r1a/R5/R6 既有断言保护）', () => {
  it('跨桶拼接计数 + event_id 去重不因分桶改变', () => {
    push(
      start({ invocation_id: 'c1', event_id: 'e1' }),
      start({ session_id: 'ses-b', invocation_id: 'b1', event_id: 'e2' })
    )
    expect(buckets(), '分桶视图在场（红侧：改前缺位）').toHaveLength(2)
    expect(stateOf().terminalFrames).toHaveLength(2)
    // 重复投递（event_id 重复）→ 零增长
    idePanelStore.addTerminalFrame(start({ invocation_id: 'c1', event_id: 'e1' }))
    vi.advanceTimersByTime(BATCH_WINDOW_MS + 10)
    expect(stateOf().terminalFrames).toHaveLength(2)
  })
})
