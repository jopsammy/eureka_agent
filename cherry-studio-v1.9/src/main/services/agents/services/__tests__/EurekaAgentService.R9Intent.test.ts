// R9 T0 P-3（2026-10-27）：预委派 intent 帧（`subagent-intent` / `subagent-intent-cancelled`）。
//
// 目的：T2 birth intent ghost 的数据源——主进程在 `subagent.kind === 'task'` 的 live
// subagent-start 处理点、**登记之前**先发 intent；登记失败显式发 cancel（不静默消失）。
// 治理 spawn / 普通文本不得发 intent（无真实委派语义不得装饰）。
//
// 红先证（口述，实测证据 → test_reports/f27/r9/p3/red_evidence.md）：
//   实现前两条路径都不发 intent ⇒ a/b/c/d 的 intent/cancel 断言全红（见 red 跑记录）；
//   实现后转绿。判据本身先红后绿，非恒真。
//
// 模块加载纪律：与 delegationBackfill / subagentTreeRecursion 同款（VITEST 守卫跳过
// 自动接线，手动注入 deps；@main 重依赖 mock）。
//
// 覆盖：turn 路径（EurekaAgentService.handleSubagentStart / emitChunk）+
//       relay 路径（SessionRelay.handleSubagentStart / sessionStreamBus.publish）。
// 未覆盖（设计边界，非本叶）：backfill 差集回填路径（restored 语义，不产生 intent）；
// renderer 侧 ghost 渲染/去重/替换归 P-1。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  isSubagentIntentCancelledRawValue,
  isSubagentIntentRawValue,
  type SubagentIntentRawValue
} from '../../../../../renderer/src/types/subagentIntent'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession
  }
}))

// rolldown-vite 下相对路径 vi.mock 拦截不稳定（§4.9 同款双保险，见 delegationBackfill 头注）。
vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession
  }
}))

type KernelEvent = Record<string, unknown>
type EurekaModule = typeof import('../EurekaAgentService')

async function loadModule(): Promise<EurekaModule> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

const makeSession = (id: string) => ({ id, agent_id: 'eureka' }) as never

const taskStartEvent = (parentKernel: string, childKernel: string): KernelEvent => ({
  type: 'subagent-start',
  sessionID: parentKernel,
  parentSessionId: parentKernel,
  childSessionId: childKernel,
  ref: 'S2:步1',
  subagent: { name: 'eureka', kind: 'task' },
  task: '统计 .py 文件数 (@eureka subagent)'
})

const governanceStartEvent = (parentKernel: string, childKernel: string): KernelEvent => ({
  type: 'subagent-start',
  sessionID: parentKernel,
  parentSessionId: parentKernel,
  childSessionId: childKernel,
  ref: 'gov:Geass',
  subagent: { name: 'geass', kind: 'governance' },
  task: '契约审查'
})

const rawTypes = (frames: Array<{ rawValue?: { type?: string } }>): string[] =>
  frames.map((f) => String(f.rawValue?.type))

const rawValues = (frames: Array<{ rawValue?: Record<string, unknown> }>): Array<Record<string, unknown>> =>
  frames.map((f) => f.rawValue ?? {})

describe('R9 P-3：预委派 intent 帧（主进程）', () => {
  let mod: EurekaModule
  beforeEach(async () => {
    hoisted.registerChildSession.mockReset()
    hoisted.registerChildSession.mockResolvedValue('cherry_child_1')
    mod = await loadModule()
    // 器械隔离：流桥/子 relay 真实现会触达 coordinator/GES fetch（生产链由通道 B 承证）。
    vi.spyOn(mod.sessionRelay, 'startChildStreamBridge').mockImplementation(() => undefined)
    vi.spyOn(mod.sessionRelay, 'registerChildRelay').mockImplementation(() => undefined)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  describe('turn 路径（EurekaAgentService.handleSubagentStart + emitChunk）', () => {
    const driveTurn = async (event: KernelEvent) => {
      const service = new mod.default()
      const frames: Array<{ rawValue?: Record<string, unknown> }> = []
      const promise = (
        service as unknown as {
          handleSubagentStart: (
            e: KernelEvent,
            s: unknown,
            emit: (chunk: { rawValue?: Record<string, unknown> }) => void,
            kernelSessionId: string
          ) => Promise<void>
        }
      ).handleSubagentStart(event, makeSession('cherry_parent'), (chunk) => frames.push(chunk), 'ses_parent')
      return { frames, promise }
    }

    it('a1 task kind ⇒ 先 subagent-intent 再 subagent-start，字段/intentKey 正确', async () => {
      const { frames, promise } = await driveTurn(taskStartEvent('ses_parent', 'ses_child_1'))
      await promise

      expect(rawTypes(frames)).toEqual(['subagent-intent', 'subagent-start'])

      const intent = rawValues(frames)[0] as unknown as SubagentIntentRawValue
      expect(isSubagentIntentRawValue(intent)).toBe(true)
      expect(intent).toMatchObject({
        type: 'subagent-intent',
        childKernelSessionId: 'ses_child_1',
        parentKernelSessionId: 'ses_parent',
        parentSessionId: 'cherry_parent',
        ref: 'S2:步1',
        intentKey: 'ses_parent:ses_child_1',
        task: '统计 .py 文件数 (@eureka subagent)',
        subagent: { name: 'eureka', kind: 'task' },
        source: 'main-subagent-start',
        restored: 'unknown'
      })
      expect(Number.isFinite(intent.atMs)).toBe(true)

      // start 帧既有字段/时序不变（intent 是新增帧，不改 start）。
      expect(rawValues(frames)[1]).toMatchObject({
        type: 'subagent-start',
        childSessionId: 'cherry_child_1',
        childKernelSessionId: 'ses_child_1',
        parentSessionId: 'cherry_parent'
      })
    })

    it('a2 治理 kind（name=geass）⇒ 不发 intent（仅 subagent-start）', async () => {
      const { frames, promise } = await driveTurn(governanceStartEvent('ses_parent', 'ses_gov_1'))
      await promise
      expect(rawTypes(frames)).toEqual(['subagent-start'])
    })

    it('b registerChildSession 返回 null ⇒ intent → cancelled(register-null)，且 P0-4 仍抛', async () => {
      hoisted.registerChildSession.mockResolvedValueOnce(null)
      const { frames, promise } = await driveTurn(taskStartEvent('ses_parent', 'ses_child_null'))

      await expect(promise).rejects.toThrow(/P0-4/)
      expect(rawTypes(frames)).toEqual(['subagent-intent', 'subagent-intent-cancelled'])
      expect(rawValues(frames)[1]).toMatchObject({
        type: 'subagent-intent-cancelled',
        childKernelSessionId: 'ses_child_null',
        intentKey: 'ses_parent:ses_child_null',
        reason: 'register-null'
      })
      expect(isSubagentIntentCancelledRawValue(rawValues(frames)[1])).toBe(true)
    })

    it('c registerChildSession 抛错 ⇒ intent → cancelled(register-failed)，原错误原样上抛', async () => {
      const boom = new Error('sqlite unavailable')
      hoisted.registerChildSession.mockRejectedValueOnce(boom)
      const { frames, promise } = await driveTurn(taskStartEvent('ses_parent', 'ses_child_err'))

      await expect(promise).rejects.toBe(boom)
      expect(rawTypes(frames)).toEqual(['subagent-intent', 'subagent-intent-cancelled'])
      expect(rawValues(frames)[1]).toMatchObject({
        type: 'subagent-intent-cancelled',
        childKernelSessionId: 'ses_child_err',
        intentKey: 'ses_parent:ses_child_err',
        reason: 'register-failed'
      })
    })
  })

  describe('relay 路径（SessionRelay.handleSubagentStart + sessionStreamBus.publish）', () => {
    const driveRelay = async (event: KernelEvent) => {
      const { sessionStreamBus } = await import('../channels/SessionStreamBus')
      const publish = vi.spyOn(sessionStreamBus, 'publish')
      mod.sessionRelay.register('ses_parent_r', 'cherry_parent_r', 'agent_x')
      const promise = (
        mod.sessionRelay as unknown as {
          handleSubagentStart: (e: KernelEvent, parentKernelSessionId: string) => Promise<void>
        }
      ).handleSubagentStart(event, 'ses_parent_r')
      return { publish, promise }
    }

    const publishedRaw = (publish: { mock: { calls: unknown[][] } }) =>
      publish.mock.calls.map((call) => {
        const payload = call[1] as { chunk?: { rawValue?: Record<string, unknown> } }
        return payload.chunk?.rawValue ?? {}
      })

    it('a3 task kind ⇒ 先 publish subagent-intent 再 subagent-start（父 cherry 寻址）', async () => {
      const { publish, promise } = await driveRelay(taskStartEvent('ses_parent_r', 'ses_child_r1'))
      await promise

      const values = publishedRaw(publish)
      expect(values.map((v) => v.type)).toEqual(['subagent-intent', 'subagent-start'])
      expect(values[0]).toMatchObject({
        childKernelSessionId: 'ses_child_r1',
        parentKernelSessionId: 'ses_parent_r',
        parentSessionId: 'cherry_parent_r',
        intentKey: 'ses_parent_r:ses_child_r1',
        source: 'main-subagent-start',
        restored: 'unknown'
      })
      expect(isSubagentIntentRawValue(values[0])).toBe(true)
      expect(values[1]).toMatchObject({
        type: 'subagent-start',
        childSessionId: 'cherry_child_1',
        parentSessionId: 'cherry_parent_r'
      })
    })

    it('a4 治理 kind ⇒ 不 publish intent（仅 subagent-start）', async () => {
      const { publish, promise } = await driveRelay(governanceStartEvent('ses_parent_r', 'ses_gov_r1'))
      await promise
      expect(publishedRaw(publish).map((v) => v.type)).toEqual(['subagent-start'])
    })

    it('b2 register 返回 null ⇒ publish intent → cancelled(register-null)，且 P0-4 仍抛', async () => {
      hoisted.registerChildSession.mockResolvedValueOnce(null)
      const { publish, promise } = await driveRelay(taskStartEvent('ses_parent_r', 'ses_child_rnull'))

      await expect(promise).rejects.toThrow(/P0-4/)
      const values = publishedRaw(publish)
      expect(values.map((v) => v.type)).toEqual(['subagent-intent', 'subagent-intent-cancelled'])
      expect(values[1]).toMatchObject({
        childKernelSessionId: 'ses_child_rnull',
        intentKey: 'ses_parent_r:ses_child_rnull',
        reason: 'register-null'
      })
    })

    it('c2 register 抛错 ⇒ publish intent → cancelled(register-failed)，原错误原样上抛', async () => {
      const boom = new Error('agents.db locked')
      hoisted.registerChildSession.mockRejectedValueOnce(boom)
      const { publish, promise } = await driveRelay(taskStartEvent('ses_parent_r', 'ses_child_rerr'))

      await expect(promise).rejects.toBe(boom)
      const values = publishedRaw(publish)
      expect(values.map((v) => v.type)).toEqual(['subagent-intent', 'subagent-intent-cancelled'])
      expect(values[1]).toMatchObject({
        childKernelSessionId: 'ses_child_rerr',
        intentKey: 'ses_parent_r:ses_child_rerr',
        reason: 'register-failed'
      })
    })
  })

  describe('d 类型 guard（fail-closed）', () => {
    const validIntent: SubagentIntentRawValue = {
      type: 'subagent-intent',
      childKernelSessionId: 'ses_child',
      parentKernelSessionId: 'ses_parent',
      parentSessionId: 'cherry_parent',
      ref: '',
      intentKey: 'ses_parent:ses_child',
      task: 'task',
      subagent: { name: 'eureka', kind: 'task' },
      atMs: 1_700_000_000_000,
      source: 'main-subagent-start',
      restored: 'unknown'
    }

    it('合法载荷 true（ref 允许空串）', () => {
      expect(isSubagentIntentRawValue(validIntent)).toBe(true)
    })

    it('空 child id / restored!==unknown / type 错 / atMs 非有限数 ⇒ false', () => {
      expect(isSubagentIntentRawValue({ ...validIntent, childKernelSessionId: '' })).toBe(false)
      expect(isSubagentIntentRawValue({ ...validIntent, parentKernelSessionId: '' })).toBe(false)
      expect(isSubagentIntentRawValue({ ...validIntent, parentSessionId: '' })).toBe(false)
      expect(isSubagentIntentRawValue({ ...validIntent, intentKey: '' })).toBe(false)
      expect(isSubagentIntentRawValue({ ...validIntent, restored: true })).toBe(false)
      expect(isSubagentIntentRawValue({ ...validIntent, type: 'subagent-start' })).toBe(false)
      expect(isSubagentIntentRawValue({ ...validIntent, atMs: Number.NaN })).toBe(false)
      expect(isSubagentIntentRawValue({ ...validIntent, source: 'bridge' })).toBe(false)
      expect(isSubagentIntentRawValue({ ...validIntent, subagent: null })).toBe(false)
      expect(isSubagentIntentRawValue(null)).toBe(false)
    })

    it('cancel guard：reason 冻结枚举 + 非空键', () => {
      const valid = {
        type: 'subagent-intent-cancelled',
        childKernelSessionId: 'ses_child',
        intentKey: 'ses_parent:ses_child',
        atMs: 1_700_000_000_000,
        reason: 'register-null'
      }
      expect(isSubagentIntentCancelledRawValue(valid)).toBe(true)
      expect(isSubagentIntentCancelledRawValue({ ...valid, reason: 'timeout' })).toBe(false)
      expect(isSubagentIntentCancelledRawValue({ ...valid, childKernelSessionId: '' })).toBe(false)
      expect(isSubagentIntentCancelledRawValue({ ...valid, intentKey: '' })).toBe(false)
      expect(isSubagentIntentCancelledRawValue({ ...valid, atMs: Number.POSITIVE_INFINITY })).toBe(false)
      expect(isSubagentIntentCancelledRawValue({ ...valid, type: 'subagent-intent' })).toBe(false)
    })
  })
})


// R9-1 live 修复（2026-10-27，dev-14 实证）：GUI 会话 `publishToBus=false` 下 intent 仍须进 bus。
describe('R9-1 bus carve-out（GUI 会话 publishToBus=false）', () => {
  const intent = { type: 'raw', rawValue: { type: 'subagent-intent' } }
  const cancelled = { type: 'raw', rawValue: { type: 'subagent-intent-cancelled' } }
  const text = { type: 'text-delta', textDelta: 'x' }
  const u6 = { type: 'eureka-u6-signal' }

  it('publishToBus=false：text 抑制；intent / cancel / start / U6 不被抑制', async () => {
    const m = await loadModule()
    const start = { type: 'raw', rawValue: { type: 'subagent-start' } }
    expect(m.shouldPublishChunkToBus(false, text)).toBe(false)
    expect(m.shouldPublishChunkToBus(false, intent)).toBe(true)
    expect(m.shouldPublishChunkToBus(false, cancelled)).toBe(true)
    expect(m.shouldPublishChunkToBus(false, start)).toBe(true)
    expect(m.shouldPublishChunkToBus(false, u6)).toBe(true)
    // 红先证（反事实）：未做 carve-out 时 intent 会被抑制
    expect(() => expect(m.shouldPublishChunkToBus(false, intent)).toBe(false)).toThrow()
  })

  it('publishToBus=true/undefined：全部放行（既有语义不变）', async () => {
    const m = await loadModule()
    expect(m.shouldPublishChunkToBus(true, text)).toBe(true)
    expect(m.shouldPublishChunkToBus(undefined, text)).toBe(true)
    expect(m.isSubagentIntentPart({ type: 'raw', rawValue: { type: 'subagent-start' } })).toBe(true)
    expect(m.isSubagentIntentPart({ type: 'raw', rawValue: { type: 'subagent-finish' } })).toBe(false)
    expect(m.isSubagentIntentPart(text)).toBe(false)
    expect(m.isSubagentIntentPart(null)).toBe(false)
  })
})
