// F20 批 3 / D（R1-F1，2026-10-06）：abort/cancel 路径的会话登记链修复 —— 红先证 I8
//
// 变更文档：.trae/documents/20261005_模块0_F20E1E2停止链路修复.md
// 依据：R1-F1（evidence/r1_fi_redfirst.md 附表）——主回合被中止 ⇒ agents.db 零行
//       （父映射 + 子登记全灭；本轮复核：R1 会话 session_1791205786247_zug2cxon8
//       至今无行、其核 id ses_ef3d0a6a… 全库无映射）。「出生-登记分叉」修复方向 =
//       cancelled 状态也登记：abort/cancel 路径在写映射前保障 sessions 行在场，
//       否则 persistAgentSessionId 的 UPDATE 命中 0 行即静默丢映射。
//
// 独立成文件理由（与 EurekaAgentService.e1e2.test.ts 互斥）：本文件 vi.mock
// '../EurekaAgentService' 默认导出（器械替身流），与真本体测试不能同文件。
//
// 器械自检（I7）：断言锚定在 DB mock 调用记录（insert/update 形状）+ logger 捕获面，
// 无恒真判据；红跑记录于 evidence/e1e2_batch3_redfirst.md §四（复算命令同文件）。
//
// 2026-10-12 R17 R2a（变更档 .trae/documents/20261011_模块8_R17_e1e2abort修复.md）：
// logger 捕获面更新为 @logger 替身单例 spy（§4.9 现行；替身 withContext 返回 this ⇒ 与
// SessionMessageService 的模块级 logger 同实例）——原 vi.mock(真实 LoggerService 绝对路径)
// 在 alias 替身生效后永久 inert（探针 A captured=0 / B captured=1 双机制对比实锤；
// 先例 = SessionMessageService.terminalSynthesis.test.ts 同款捕获）。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { EventEmitter } from 'node:events'

import { loggerService } from '@logger'

const hoisted = vi.hoisted(() => ({
  infoCalls: [] as Array<[unknown, Record<string, unknown>?]>,
  errorCalls: [] as Array<[unknown, Record<string, unknown>?]>,
  lastStream: null as (EventEmitter & { sdkSessionId?: string }) | null
}))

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

vi.mock('../EurekaAgentService', () => ({
  // 器械替身流：invoke 即返回可发射 AgentStreamEvent 的假流（sdkSessionId = 核 id），
  // 句柄暴露在 hoisted.lastStream 供用例注入 cancelled 事件 / 触发 cancel 回调。
  default: class MockEurekaAgentService {
    async invoke() {
      const stream = new EventEmitter() as EventEmitter & { sdkSessionId?: string }
      stream.sdkSessionId = 'ses_kernel_abort'
      hoisted.lastStream = stream
      return stream
    }
  }
}))

vi.mock('../../database/sessionMessageRepository', () => ({
  agentMessageRepository: { persistExchange: vi.fn() }
}))

vi.mock('@main/utils', () => ({
  getDataPath: vi.fn(() => '/mock/data')
}))

import { sessionsTable } from '../../database/schema'
import { SessionMessageService } from '../SessionMessageService'
import { sessionService } from '../SessionService'
import { workspaceKeyOf } from '../workspaceKey'
import type { GetAgentSessionResponse } from '@types'

interface RecordedCall {
  table: unknown
  payload?: Record<string, unknown>
  values?: Record<string, unknown>
}

/**
 * abort 路径 DB 器械：按 select 投影列区分三个读点——
 *   {agent_session_id} = getLastAgentSessionId；{id} = 行保障查行；{id,configuration} = 持久化仲裁 holder。
 * insert/update 全量记录（断言观测面）。
 */
function makeAbortDb(opts: { existingRow?: Record<string, unknown> } = {}) {
  const inserts: RecordedCall[] = []
  const updates: RecordedCall[] = []
  const selectRows = (columns: Record<string, unknown>): unknown[] => {
    const keys = Object.keys(columns).sort().join(',')
    if (keys === 'agent_session_id') return [opts.existingRow?.['agent_session_id'] ? opts.existingRow : undefined].filter(Boolean)
    if (keys === 'id,configuration') return []
    if (keys === 'id') return opts.existingRow?.id ? [opts.existingRow] : []
    return []
  }
  const limit = vi.fn(async function (this: { __rows?: unknown[] }) {
    return (this.__rows ?? []) as unknown[]
  })
  const database = {
    select: (columns: Record<string, unknown>) => {
      const rows = selectRows(columns)
      const chain = {
        __rows: rows,
        from: () => chain,
        where: () => chain,
        limit: () => limit.call(chain)
      }
      return chain
    },
    insert: (table: unknown) => ({
      values: (values: Record<string, unknown>) => {
        inserts.push({ table, values })
        return Promise.resolve(undefined)
      }
    }),
    update: (table: unknown) => ({
      set: (payload: Record<string, unknown>) => {
        updates.push({ table, payload })
        return { where: () => Promise.resolve(undefined) }
      }
    }),
    delete: (_table: unknown) => ({ where: () => Promise.resolve(undefined) })
  }
  return { database, inserts, updates }
}

const makeSession = (id: string, accessible_paths: string[] = []): GetAgentSessionResponse =>
  ({ id, agent_id: 'agent_eureka', agent_type: 'eureka', name: 'S', model: '', accessible_paths }) as never

/** 轮询等待（fire-and-forget persist 的窗口化判据）。 */
async function waitFor(cond: () => boolean, windowMs: number, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

describe('D / R1-F1 abort 路径登记链（cancelled 状态也登记）', () => {
  const service = SessionMessageService.getInstance()

  beforeEach(() => {
    hoisted.infoCalls.length = 0
    hoisted.errorCalls.length = 0
    vi.clearAllMocks()
    // @logger 替身单例 spy 捕获面（§4.9 现行；withContext 返回 this ⇒ 同实例）
    vi.spyOn(loggerService, 'info').mockImplementation(((...a: [unknown, Record<string, unknown>?]) => {
      hoisted.infoCalls.push(a)
    }) as never)
    vi.spyOn(loggerService, 'error').mockImplementation(((...a: [unknown, Record<string, unknown>?]) => {
      hoisted.errorCalls.push(a)
    }) as never)
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('cancelled 事件路径：sessions 行缺失 ⇒ 先补登记（最小行）再写映射 + 结果落盘（修前红）', async () => {
    const { database, inserts } = makeAbortDb() // 行缺失 = R1-F1 活体形态
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    // 2026-12-12 起 persistAgentSessionId 已委托 SessionService.bindKernelSessionMapping（单一收敛实现）；
    // 此处按委托契约捕获映射写回（修前红断言 insert 不变）。
    const bindSpy = vi.spyOn(sessionService, 'bindKernelSessionMapping').mockResolvedValue(true)

    const abortPaths = ['D:\\Repo\\Abort']
    await service.createSessionMessage(
      makeSession('session_abort_d1', abortPaths),
      { content: 'hi' } as never,
      new AbortController()
    )
    // 器械自检：替身流真的接上了（start 已订阅）再注入 cancelled 事件（runInvocation
    // isAborted 分支 finishOnce({type:'cancelled'}) 的到达形态）
    expect(hoisted.lastStream).toBeTruthy()
    hoisted.lastStream?.emit('data', { type: 'cancelled', error: new Error('Request aborted by client') })

    // 红主断言（修前红，redfirst §四 D-RED）：修前 abort/cancel 路径只发 UPDATE——
    // 行缺失时命中 0 行，映射静默丢失（inserts 恒空）。
    const registered = await waitFor(
      () => inserts.some((i) => i.table === sessionsTable && i.values?.id === 'session_abort_d1'),
      2000
    )
    expect(registered).toBe(true)
    const insertValues = inserts.find((i) => i.table === sessionsTable)?.values
    expect(insertValues).toMatchObject({
      id: 'session_abort_d1',
      agent_id: 'agent_eureka',
      source: 'user',
      // 2026-12-17 #4：abort 补登记行必须同源落 workspace_key（严格过滤下才可见）
      workspace_key: workspaceKeyOf('D:\\Repo\\Abort'),
      accessible_paths: JSON.stringify(abortPaths)
    })
    // 映射写回（persist 委托 bindKernelSessionMapping 面在场）
    const mappingWritten = await waitFor(
      () => bindSpy.mock.calls.some(([sid, kid]) => sid === 'session_abort_d1' && kid === 'ses_kernel_abort'),
      2000
    )
    expect(mappingWritten).toBe(true)
    // R1-F1 观测面（活测 L-5）：abort 路径 persist 结果 info 落盘
    const persistedLog = hoisted.infoCalls.find(([msg]) => String(msg).includes('F20 R1-F1') && String(msg).includes('persist'))
    expect(persistedLog).toBeTruthy()
  })

  it('cancel 回调路径（消费者断流）：同样保障登记 + 映射（两路径同构）', async () => {
    const { database, inserts } = makeAbortDb()
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    const bindSpy = vi.spyOn(sessionService, 'bindKernelSessionMapping').mockResolvedValue(true)

    // 直接驱动 ReadableStream cancel:（apiServer 断连形态）——替身流不发射事件，
    // 只有 cancel 回调执行
    const result = await service.createSessionMessage(makeSession('session_abort_d2'), { content: 'hi' } as never, new AbortController())
    await result.stream.cancel('Client disconnected')

    const registered = await waitFor(
      () => inserts.some((i) => i.table === sessionsTable && i.values?.id === 'session_abort_d2'),
      2000
    )
    expect(registered).toBe(true)
    const mappingWritten = await waitFor(
      () => bindSpy.mock.calls.some(([sid, kid]) => sid === 'session_abort_d2' && kid === 'ses_kernel_abort'),
      2000
    )
    expect(mappingWritten).toBe(true)
  })

  it('sessions 行已在场 ⇒ 不重复登记（幂等，零 INSERT）', async () => {
    const { database, inserts } = makeAbortDb({
      existingRow: { id: 'session_abort_d3', agent_session_id: '' }
    })
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    const bindSpy = vi.spyOn(sessionService, 'bindKernelSessionMapping').mockResolvedValue(true)

    const result = await service.createSessionMessage(makeSession('session_abort_d3'), { content: 'hi' } as never, new AbortController())
    await result.stream.cancel('Client disconnected')

    const mappingWritten = await waitFor(
      () => bindSpy.mock.calls.some(([sid, kid]) => sid === 'session_abort_d3' && kid === 'ses_kernel_abort'),
      2000
    )
    expect(mappingWritten).toBe(true)
    expect(inserts.filter((i) => i.table === sessionsTable)).toEqual([])
  })
})
