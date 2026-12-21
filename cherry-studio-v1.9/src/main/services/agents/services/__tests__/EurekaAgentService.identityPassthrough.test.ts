// T9-B.3 B-3/B-4：TS TYPE_MAPPERS 身份字段 add-only 透传测试（实帧驱动）。
//
// 设计档：.trae/documents/f13-infra-sweep/evidence/T9B/test_design.md §一 A-2（fixture
//   机械派生纪律）+ forensics_report §三 断点 B-3（message.updated 在 TYPE_MAPPERS
//   无条目被丢弃 :470-496）/ B-4（mapTextStart 等丢弃 textID :350-379）。
// 变更档：.trae/documents/20260927_模块0_UPC契约层与身份透传.md。
//
// 手法库：#5（schema 生成 mock——输入帧由桥 mapped 实帧机械派生 + 按事件 id 回联
//   核帧并入身份字段，见 fixtures/identity/derive_fixtures.mjs 头注释规则 1-4）。
// 观测面：mapToTextStreamPart 输出 chunk 快照（纯函数断言，无时间窗——同步映射链）。
// 基线：改前行为快照（修前跑同套件录红侧 = 身份字段缺席 / message.updated 返回 null）。
//
// 红先证（I8）：修前 B-3 = mapToTextStreamPart(message.updated) 返回 null（断言
//   raw chunk 在场 → FAIL）；B-4 = mapTextStart 等输出无 id/messageID（断言在场 → FAIL）。
// add-only 自证：既有 chunk 字段（type/text/textDelta/toolCallId/output/finishReason 等）
//   逐字段断言不变。
//
// 注：tests/main.setup.ts 全局 mock node:fs——fixture 经 vite JSON import（A-1 同例）。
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

import fixture from './fixtures/identity/mapped_frames_round1.json'

const F = fixture.frames
type KernelEvent = Record<string, any>

async function loadMapper(): Promise<(event: KernelEvent) => KernelEvent | null> {
  const mod = await import('../EurekaAgentService')
  return mod.mapToTextStreamPart as unknown as (event: KernelEvent) => KernelEvent | null
}

describe('B-3：message.updated 进入 chunk 流（record.id / parentID / role）', () => {
  it('assistant message.updated → raw chunk 携带 recordId/parentID/role/sessionID', async () => {
    const map = await loadMapper()
    const chunk = map(F.messageUpdatedAssistant as KernelEvent)
    expect(chunk).not.toBeNull()
    expect(chunk!.type).toBe('raw')
    const raw = (chunk as any).rawValue
    expect(raw.type).toBe('message.updated')
    expect(raw.recordId).toBe('msg_0dedd9fbd001UiBbhuVad4Oulk')
    expect(raw.parentID).toBe('msg_0dedd9fa0001asbY2vbF4EsRS4')
    expect(raw.role).toBe('assistant')
    expect(raw.sessionID).toBe('ses_f21226260ffeJPiiNgA4EQBrz4')
  })

  it('user message.updated → raw chunk role=user（B.4 role 过滤原料）', async () => {
    const map = await loadMapper()
    const chunk = map(F.messageUpdatedUser as KernelEvent)
    expect(chunk).not.toBeNull()
    const raw = (chunk as any).rawValue
    expect(raw.type).toBe('message.updated')
    expect(raw.role).toBe('user')
    expect(raw.recordId).toBe('msg_0dedd9fa0001asbY2vbF4EsRS4')
  })
})

describe('B-4：text/reasoning 系保留 part 身份 + messageID', () => {
  it('text.started → text-start chunk 保留 id(=textID) + messageID', async () => {
    const map = await loadMapper()
    const chunk = map(F.textStarted as KernelEvent) as any
    expect(chunk.type).toBe('text-start')
    expect(chunk.id).toBe(F.textStarted.data.textID)
    expect(chunk.messageID).toBe(F.textStarted.data.messageID)
  })

  it('text.ended → text-end chunk 保留 id + messageID', async () => {
    const map = await loadMapper()
    const chunk = map(F.textEnded as KernelEvent) as any
    expect(chunk.type).toBe('text-end')
    expect(chunk.id).toBe(F.textEnded.data.textID)
    expect(chunk.messageID).toBe(F.textEnded.data.messageID)
  })

  it('reasoning.started/ended → 保留 id(=reasoningID) + messageID', async () => {
    const map = await loadMapper()
    const started = map(F.reasoningStarted as KernelEvent) as any
    expect(started.type).toBe('reasoning-start')
    expect(started.id).toBe(F.reasoningStarted.data.reasoningID)
    expect(started.messageID).toBe(F.reasoningStarted.data.messageID)
    const ended = map(F.reasoningEnded as KernelEvent) as any
    expect(ended.type).toBe('reasoning-end')
    expect(ended.id).toBe(F.reasoningEnded.data.reasoningID)
    expect(ended.messageID).toBe(F.reasoningEnded.data.messageID)
  })

  it('text.delta → 既有字段不变 + messageID/partID 透传', async () => {
    const map = await loadMapper()
    const chunk = map(F.textDelta as KernelEvent) as any
    expect(chunk.type).toBe('text-delta')
    // add-only 自证：既有字段逐字段不变
    expect(chunk.text).toBe(F.textDelta.data.delta)
    expect(chunk.textDelta).toBe(F.textDelta.data.delta)
    expect(chunk.messageID).toBe(F.textDelta.data.messageID)
    expect(chunk.partID).toBe(F.textDelta.data.partID)
  })

  it('reasoning.delta → 既有字段不变 + messageID/partID 透传', async () => {
    const map = await loadMapper()
    const chunk = map(F.reasoningDelta as KernelEvent) as any
    expect(chunk.type).toBe('reasoning-delta')
    expect(chunk.text).toBe(F.reasoningDelta.data.delta)
    expect(chunk.textDelta).toBe(F.reasoningDelta.data.delta)
    expect(chunk.messageID).toBe(F.reasoningDelta.data.messageID)
    expect(chunk.partID).toBe(F.reasoningDelta.data.partID)
  })
})

describe('B-4：tool 系保留 callID 之外补 partID/messageID', () => {
  it('tool.called → 既有字段不变 + partID/messageID', async () => {
    const map = await loadMapper()
    const chunk = map(F.toolCalled as KernelEvent) as any
    expect(chunk.type).toBe('tool-call')
    expect(chunk.toolCallId).toBe(F.toolCalled.data.callID)
    expect(chunk.toolName).toBe('bash')
    expect(chunk.input).toEqual(F.toolCalled.data.input)
    expect(chunk.partID).toBe(F.toolCalled.data.partID)
    expect(chunk.messageID).toBe(F.toolCalled.data.messageID)
  })

  it('tool.success → 既有字段不变 + partID/messageID', async () => {
    const map = await loadMapper()
    const chunk = map(F.toolSuccess as KernelEvent) as any
    expect(chunk.type).toBe('tool-result')
    expect(chunk.toolCallId).toBe(F.toolSuccess.data.callID)
    expect(chunk.output).toBe(F.toolSuccess.data.result)
    expect(chunk.result).toBe(F.toolSuccess.data.result)
    expect(chunk.partID).toBe(F.toolSuccess.data.partID)
    expect(chunk.messageID).toBe(F.toolSuccess.data.messageID)
  })

  it('tool.failed → 既有字段不变 + partID/messageID', async () => {
    const map = await loadMapper()
    const chunk = map(F.toolFailed as KernelEvent) as any
    expect(chunk.type).toBe('tool-error')
    expect(chunk.toolCallId).toBe(F.toolFailed.data.callID)
    expect(chunk.error).toBeDefined()
    expect(chunk.partID).toBe(F.toolFailed.data.partID)
    expect(chunk.messageID).toBe(F.toolFailed.data.messageID)
  })
})

describe('add-only 自证与分流不变量', () => {
  it('step.ended 映射形状不变（finishReason/providerMetadata）', async () => {
    const map = await loadMapper()
    const chunk = map(F.stepEnded as KernelEvent) as any
    expect(chunk.type).toBe('finish-step')
    expect(chunk.finishReason).toBe('tool-calls')
    expect(chunk.providerMetadata?.opencode?.tokens).toEqual(F.stepEnded.data.tokens)
  })

  it('control/未知事件仍返回 null（分流不变）', async () => {
    const map = await loadMapper()
    expect(map({ id: 'e1', type: 'permission.v2.asked', data: {} })).toBeNull()
    expect(map({ id: 'e2', type: 'session.next.unknown', data: {} })).toBeNull()
    expect(map({ id: 'e3', type: 'session.status', data: { status: 'busy' } })).toBeNull()
  })
})
