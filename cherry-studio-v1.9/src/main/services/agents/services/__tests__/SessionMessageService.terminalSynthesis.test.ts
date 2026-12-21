// F17 R5 B1 / M7（2026-10-06）：终态合成修复 —— 单测（红先证两跑）
//
// 变更文档：.trae/documents/20261006_模块0_F17R5B1终态合成修复.md
// 依据：R4C C6 根因链——SessionMessageService 'complete' 事件仅 controller.close()，
//       不补终态 chunk ⇒ 渲染层 [DONE] 关流 + 适配器 done→break 不触 onComplete
//       ⇒ 消息永久停在 processing（「永久转圈」；断桥跨过 step.ended 终态事件时必现）。
// 修复面：complete→finish 补帧 / cancelled→abort 补帧；幂等（已发终态不重复）。
//
// 器械说明（§4.9 环境事实）：rolldown-vite 下本地模块 vi.mock 拦截失效（本批探针
// _probe*.log 实证），替身通路 = vitest.config 的 f17-r5-m7-test-seam 插件（按
// 「导入方 SessionMessageService.ts + specifier './EurekaAgentService'」双锚定钉到
// tests/__mocks__/EurekaAgentService.ts 透明出口）+ 本文件 vi.hoisted 预置
// globalThis.__F17_M7_EUREKA_CTOR__ 替换构造器。
//
// 器械自检：断言锚定「流读取面终态 chunk」（真实 ReadableStream 读尽）+ 日志面
// （@logger 替身单例 spy），无恒真判据。红跑：修前形态下 complete/cancelled 两用例
// 失败（见 test_reports/f17_r5/red_unit_run.log 全文留档）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { loggerService } from '@logger'

const hoisted = vi.hoisted(() => {
  const state = {
    logs: [] as Array<[string, unknown?]>,
    lastStream: null as null | { sdkSessionId?: string; emit: (ev: string, payload: unknown) => void }
  }
  class SubstituteEurekaAgentService {
    async invoke() {
      const { EventEmitter } = await import('node:events')
      const stream = new EventEmitter() as typeof state.lastStream & object
      stream!.sdkSessionId = 'ses_kernel_m7'
      state.lastStream = stream
      return stream
    }
  }
  ;(globalThis as { __F17_M7_EUREKA_CTOR__?: unknown }).__F17_M7_EUREKA_CTOR__ = SubstituteEurekaAgentService
  return state
})

vi.mock('electron', () => ({
  app: { getPath: vi.fn(() => '/tmp'), getAppPath: vi.fn(() => '/app') },
  BrowserWindow: vi.fn(),
  ipcMain: { handle: vi.fn(), on: vi.fn(), removeHandler: vi.fn() },
  nativeTheme: { on: vi.fn(), themeSource: 'system', shouldUseDarkColors: false },
  screen: {},
  session: {},
  shell: {}
}))

vi.mock('@electron-toolkit/utils', () => ({
  is: { dev: true, macOS: false, windows: false, linux: true }
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => []),
  validateModelId: vi.fn()
}))

vi.mock('../../database/sessionMessageRepository', () => ({
  agentMessageRepository: { persistExchange: vi.fn() }
}))

vi.mock('@main/utils', () => ({
  getDataPath: vi.fn(() => '/mock/data')
}))

import { SessionMessageService } from '../SessionMessageService'
import type { GetAgentSessionResponse } from '@types'

const makeSession = (id: string): GetAgentSessionResponse =>
  ({ id, agent_id: 'agent_eureka', agent_type: 'eureka', name: 'S', model: '', accessible_paths: [] }) as never

/** 读尽流：返回按序 chunk 列表（含终态；close 后 done）。 */
async function drainStream(stream: ReadableStream<any>): Promise<any[]> {
  const reader = stream.getReader()
  const chunks: any[] = []
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    chunks.push(value)
  }
  return chunks
}

const TERMINAL = (c: any): boolean => c?.type === 'finish' || c?.type === 'abort' || c?.type === 'error'

/** M7 合成日志抽取（@logger 替身单例 spy 捕获面；withContext 返回 this ⇒ 同实例）。 */
const m7Logs = (): Array<[string, unknown?]> => hoisted.logs.filter(([m]) => String(m).includes('F17 R5 M7 terminal synthesis'))

describe('F17 R5 B1 / M7 终态合成（complete→finish / cancelled→abort）', () => {
  const service = SessionMessageService.getInstance()

  beforeEach(() => {
    hoisted.logs.length = 0
    hoisted.lastStream = null
    vi.clearAllMocks()
    vi.spyOn(loggerService, 'info').mockImplementation(((...args: unknown[]) => {
      hoisted.logs.push([String(args[0]), args[1]])
    }) as never)
    // 私有协作者替身：隔离 DB/映射副作用，聚焦事件泵收口语义（单测边界）。
    vi.spyOn(service as never, 'getLastAgentSessionId' as never).mockResolvedValue('' as never)
    vi.spyOn(service as never, 'persistAgentSessionId' as never).mockResolvedValue(undefined as never)
    vi.spyOn(service as never, 'ensureSessionRowForAbortPersistence' as never).mockResolvedValue(false as never)
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('complete 无终态 chunk ⇒ close 前合成 finish（主判据；修前红）', async () => {
    const result = await service.createSessionMessage(makeSession('session_m7_c1'), { content: 'hi' } as never, new AbortController())
    expect(hoisted.lastStream).toBeTruthy()
    hoisted.lastStream?.emit('data', { type: 'chunk', chunk: { type: 'text-delta', text: 'hello' } })
    hoisted.lastStream?.emit('data', { type: 'complete' })
    const chunks = await drainStream(result.stream)

    // 内容帧透传 + 终态帧合成（幂等标记：恰一枚）
    const terminals = chunks.filter(TERMINAL)
    expect(terminals).toHaveLength(1)
    expect(terminals[0]).toMatchObject({ type: 'finish', finishReason: 'stop' })
    // 合成发生性证据（器械自检：修复代码确实执行）
    const log = m7Logs()
    expect(log).toHaveLength(1)
    expect(log[0][0]).toContain('F17 R5 M7 terminal synthesis')
    expect(log[0][1]).toMatchObject({ type: 'finish', sessionId: 'session_m7_c1' })
  })

  it('cancelled 无终态 chunk ⇒ close 前合成 abort（中止路径同构；修前红）', async () => {
    const result = await service.createSessionMessage(makeSession('session_m7_c2'), { content: 'hi' } as never, new AbortController())
    expect(hoisted.lastStream).toBeTruthy()
    hoisted.lastStream?.emit('data', { type: 'cancelled', error: new Error('Request aborted by client') })
    const chunks = await drainStream(result.stream)

    const terminals = chunks.filter(TERMINAL)
    expect(terminals).toHaveLength(1)
    expect(terminals[0]).toMatchObject({ type: 'abort' })
    const log = m7Logs()
    expect(log).toHaveLength(1)
    expect(log[0][1]).toMatchObject({ type: 'abort', sessionId: 'session_m7_c2' })
  })

  it('已发过 finish chunk ⇒ 不重复合成（幂等，零 M7 日志）', async () => {
    const result = await service.createSessionMessage(makeSession('session_m7_c3'), { content: 'hi' } as never, new AbortController())
    hoisted.lastStream?.emit('data', { type: 'chunk', chunk: { type: 'finish', finishReason: 'stop' } })
    hoisted.lastStream?.emit('data', { type: 'complete' })
    const chunks = await drainStream(result.stream)

    const terminals = chunks.filter(TERMINAL)
    expect(terminals).toHaveLength(1)
    expect(m7Logs()).toHaveLength(0)
  })

  it('已发过 error chunk ⇒ 不合成 finish（失败路径不谎报 success）', async () => {
    const result = await service.createSessionMessage(makeSession('session_m7_c4'), { content: 'hi' } as never, new AbortController())
    hoisted.lastStream?.emit('data', { type: 'chunk', chunk: { type: 'error', error: new Error('boom') } })
    hoisted.lastStream?.emit('data', { type: 'complete' })
    const chunks = await drainStream(result.stream)

    const terminals = chunks.filter(TERMINAL)
    expect(terminals).toHaveLength(1)
    expect(terminals[0]).toMatchObject({ type: 'error' })
    expect(m7Logs()).toHaveLength(0)
  })
})
