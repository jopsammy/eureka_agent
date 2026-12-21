// EurekaAgentService.mapToolFailed —— WPD/WFTS 搜索回执失败帧传输契约（2026-12-08）。
//
// 人类授权（2026-12-08，测试位）：主进程失败帧若携带搜索回执（state∈{FOUND,ABSENT,INCOMPLETE}）
// 的 `data.result`，必须透传到 chunk 的 output/result（UI 可取到），使 ok=false 的 INCOMPLETE
// 仍显示 coverage/next_action/resume（D2=B：ok=false 仅 state=INCOMPLETE 且无正 witness）。
// 普通工具失败帧（result 非回执 / 无 result）行为与改前一致（只 error，不显示数据）。
//
// 手法：直调导出纯映射 `mapToTextStreamPart`（与 identityPassthrough 同缝；见其 mock 头）。
import { describe, expect, it, vi } from 'vitest'

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    getKernelSessionMapping: vi.fn()
  }
}))

type KernelEvent = Record<string, any>

async function loadMapper(): Promise<(event: KernelEvent) => KernelEvent | null> {
  const mod = await import('../EurekaAgentService')
  return mod.mapToTextStreamPart as unknown as (event: KernelEvent) => KernelEvent | null
}

/** 构造桥映射后的失败帧（session.next.tool.failed.data 携带 result/error/input…）。 */
function failedFrame(data: Record<string, unknown>): KernelEvent {
  return {
    id: 'evt_failed_1',
    type: 'session.next.tool.failed',
    data: {
      sessionID: 'ses_t',
      callID: 'call_1',
      tool: 'grep',
      partID: 'p1',
      messageID: 'm1',
      error: 'search_incomplete',
      ...data
    }
  }
}

const INCOMPLETE_RECEIPT = {
  state: 'INCOMPLETE',
  claim: 'no_match_not_proven',
  next_action: 'continue',
  resume: 'eyJ2IjoxfQ==',
  matches: [],
  coverage: { path_complete: false, content_complete: false, scanned: 5, candidates: 5, skipped: {}, stop_reason: 'bytes' }
}

describe('mapToolFailed — WPD/WFTS 搜索回执失败帧传输（D2=B）', () => {
  it('① search_incomplete 失败帧带 result → chunk 保留 output/result + input；error 语义不变', async () => {
    const map = await loadMapper()
    const chunk = map(failedFrame({ result: INCOMPLETE_RECEIPT, input: { pattern: 'foo' } })) as any
    expect(chunk.type).toBe('tool-error')
    expect(chunk.toolCallId).toBe('call_1')
    // UI 可取到回执（payload 不吞）
    expect(chunk.output).toEqual(INCOMPLETE_RECEIPT)
    expect(chunk.result).toEqual(INCOMPLETE_RECEIPT)
    expect(chunk.output.coverage.path_complete).toBe(false)
    expect(chunk.output.next_action).toBe('continue')
    expect(chunk.output.resume).toBe('eyJ2IjoxfQ==')
    // 失败语义不变
    expect(chunk.error).toBeDefined()
    expect(chunk.input).toEqual({ pattern: 'foo' })
    expect(chunk.partID).toBe('p1')
    expect(chunk.messageID).toBe('m1')
  })

  it('② 普通 failed 帧（无 result）→ 仅 error/身份字段，无 output/result（与改前一致）', async () => {
    const map = await loadMapper()
    const chunk = map(failedFrame({ error: 'denied' })) as any
    expect(chunk.type).toBe('tool-error')
    expect(chunk.error).toBeDefined()
    expect('output' in chunk).toBe(false)
    expect('result' in chunk).toBe(false)
    expect(chunk.partID).toBe('p1')
    expect(chunk.messageID).toBe('m1')
  })

  it('③ 无 result 的 failed 帧不崩（error 兜底）', async () => {
    const map = await loadMapper()
    let chunk: any
    expect(() => {
      chunk = map(failedFrame({}))
    }).not.toThrow()
    expect(chunk.type).toBe('tool-error')
    expect(chunk.error).toBeDefined()
    expect('output' in chunk).toBe(false)
  })

  it('④ 非搜索 output（如 {detail}）不被误当回执（仍只 error）', async () => {
    const map = await loadMapper()
    const chunk = map(failedFrame({ error: 'denied', result: { detail: 'denied' } })) as any
    expect(chunk.type).toBe('tool-error')
    expect(chunk.error).toBeDefined()
    expect('output' in chunk).toBe(false)
  })

  it('⑤ state 非枚举（如 {state:"running"}）不被误当回执', async () => {
    const map = await loadMapper()
    const chunk = map(failedFrame({ result: { state: 'running', matches: [] } })) as any
    expect(chunk.type).toBe('tool-error')
    expect('output' in chunk).toBe(false)
  })
})
