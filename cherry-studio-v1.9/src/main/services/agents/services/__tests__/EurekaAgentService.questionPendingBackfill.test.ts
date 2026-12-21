// 2026-12-10：question 历史回填待答态修复 —— kernelMessagesToPersisted 状态映射（先红后绿）。
//
// 缺陷：核快照回填 question 工具时，适配器曾发 completed → 主进程映射 'done'；修复后
// 适配器发 pending，主进程须对 question 非终态保真为 rawMcpToolResponse.status='pending'
// （渲染层 AskUserQuestionCard isPending 以 'pending' 判待答），普通工具仍 'running'。
//
// 判据（先红：修前 question 非终态 → 'running'）：
//   - question + state.pending/running ⇒ raw status='pending'，block.status='processing'
//   - question + completed ⇒ raw 'done' / block 'success'（不回退）
//   - question + error ⇒ raw 'error' / block 'error'
//   - 普通工具 task pending ⇒ raw 'running'（既有语义不变）
//
// 变更档：.trae/documents/20261210_模块0_question历史回填待答态修复.md
import { afterEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  getKernelSessionMapping: vi.fn(),
  getSession: vi.fn(),
  ensureReady: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: hoisted.ensureReady },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    getKernelSessionMapping: hoisted.getKernelSessionMapping,
    getSession: hoisted.getSession,
    registerKernelMirrorSession: vi.fn()
  }
}))

type Mod = typeof import('../EurekaAgentService')

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

type TestRecord = Mod['kernelMessagesToPersisted'] extends (r: infer R) => unknown ? R : never

/** assistant 记录含单 tool part（orderedParts 主路径）。 */
const mkRound = (name: string, stateStatus?: string): TestRecord[] =>
  [
    {
      id: 'msg_q1',
      type: 'assistant',
      text: '',
      createdAt: 2000,
      contentParts: [],
      orderedParts: [
        {
          kind: 'tool',
          id: 'call_q1',
          name,
          state: stateStatus === undefined ? undefined : { status: stateStatus }
        }
      ]
    }
  ] as unknown as TestRecord[]

/** 兜底分支（无 orderedParts）：contentParts + 顶层 text。 */
const mkFallbackRound = (name: string, stateStatus?: string): TestRecord[] =>
  [
    {
      id: 'msg_q2',
      type: 'assistant',
      text: 'fallback round',
      createdAt: 2000,
      contentParts: [
        {
          type: 'tool',
          id: 'call_q2',
          name,
          state: stateStatus === undefined ? undefined : { status: stateStatus }
        }
      ]
    }
  ] as unknown as TestRecord[]

function toolBlock(result: ReturnType<Mod['kernelMessagesToPersisted']>): Record<string, any> {
  const blocks = result.flatMap((p) => p.blocks as Array<Record<string, any>>)
  const tool = blocks.find((b) => b.type === 'tool')
  expect(tool).toBeDefined()
  return tool!
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('2026-12-10 question 历史回填：kernelMessagesToPersisted 状态映射', () => {
  it('question + pending ⇒ raw status=pending + block processing（先红：修前 running）', async () => {
    const mod = await loadModule()
    const block = toolBlock(mod.kernelMessagesToPersisted(mkRound('question', 'pending'), 'eureka', 'ses_q1'))
    expect(block.status).toBe('processing')
    expect(block.metadata?.rawMcpToolResponse?.status).toBe('pending')
  })

  it('question + running ⇒ raw status=pending（非终态保真待答）', async () => {
    const mod = await loadModule()
    const block = toolBlock(mod.kernelMessagesToPersisted(mkRound('question', 'running'), 'eureka', 'ses_q2'))
    expect(block.status).toBe('processing')
    expect(block.metadata?.rawMcpToolResponse?.status).toBe('pending')
  })

  it('question + completed ⇒ raw done / block success（已答不回退）', async () => {
    const mod = await loadModule()
    const block = toolBlock(mod.kernelMessagesToPersisted(mkRound('question', 'completed'), 'eureka', 'ses_q3'))
    expect(block.status).toBe('success')
    expect(block.metadata?.rawMcpToolResponse?.status).toBe('done')
  })

  it('question + error ⇒ raw error / block error（已拒不回退）', async () => {
    const mod = await loadModule()
    const block = toolBlock(mod.kernelMessagesToPersisted(mkRound('question', 'error'), 'eureka', 'ses_q4'))
    expect(block.status).toBe('error')
    expect(block.metadata?.rawMcpToolResponse?.status).toBe('error')
  })

  it('普通工具 task + pending ⇒ raw running（既有语义不变）', async () => {
    const mod = await loadModule()
    const block = toolBlock(mod.kernelMessagesToPersisted(mkRound('task', 'pending'), 'eureka', 'ses_q5'))
    expect(block.status).toBe('processing')
    expect(block.metadata?.rawMcpToolResponse?.status).toBe('running')
  })

  it('兜底分支：question + pending ⇒ raw pending（同构）', async () => {
    const mod = await loadModule()
    const block = toolBlock(mod.kernelMessagesToPersisted(mkFallbackRound('question', 'pending'), 'eureka', 'ses_q6'))
    expect(block.status).toBe('processing')
    expect(block.metadata?.rawMcpToolResponse?.status).toBe('pending')
  })
})
