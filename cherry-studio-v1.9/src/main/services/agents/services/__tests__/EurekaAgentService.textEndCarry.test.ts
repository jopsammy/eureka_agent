// 2026-12-08 最终回复漏吐修复（A）：主进程 mapTextEnd 透传 A3 `session.next.text.ended`
// 全文 data.text 作 additive `text` 字段。变更档 = .trae/documents/20261208_模块8_最终回复漏吐修复.md。
//
// 缺陷锚：`_DurableTextMapper`（u0_http_bridge.py）ended 帧携带全文（delta 丢帧回填承诺），
// 但 mapTextEnd 此前只透 textID/messageID，丢弃 ended 全文 ⇒ 渲染层仅靠 delta 累积。
//
// 红先证：改前 mapToTextStreamPart(text.ended{data.text}) 输出无 text 键 ⇒ 断言含 text 失败；
// 改后透传。add-only 自证：空/缺失 text 时不产出该键（旧形态逐字节不变）。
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

describe('最终回复漏吐 A：mapTextEnd 透传 ended 全文（add-only）', () => {
  it('RED→GREEN：session.next.text.ended 携带全文 → text-end chunk 含 text', async () => {
    const map = await loadMapper()
    const chunk = map({
      type: 'session.next.text.ended',
      data: {
        sessionID: 'ses_carry',
        textID: 'part_carry',
        partID: 'part_carry',
        messageID: 'msg_carry',
        text: '最终回复'
      }
    }) as any
    expect(chunk).not.toBeNull()
    expect(chunk.type).toBe('text-end')
    // 既有身份字段保留（回归）
    expect(chunk.id).toBe('part_carry')
    expect(chunk.messageID).toBe('msg_carry')
    // 新增：ended 全文透传
    expect(chunk.text).toBe('最终回复')
  })

  it('add-only：ended 无 text / 空 text 时不产出 text 键（旧形态零增量、不伪造）', async () => {
    const map = await loadMapper()
    const missing = map({
      type: 'session.next.text.ended',
      data: { textID: 'p1', messageID: 'm1' }
    }) as any
    expect(missing.type).toBe('text-end')
    expect('text' in missing).toBe(false)

    const empty = map({
      type: 'session.next.text.ended',
      data: { textID: 'p2', messageID: 'm2', text: '' }
    }) as any
    expect(empty.type).toBe('text-end')
    expect('text' in empty).toBe(false)
  })

  it('text.started 不受影响（不新增 text 键）', async () => {
    const map = await loadMapper()
    const chunk = map({
      type: 'session.next.text.started',
      data: { textID: 'p3', messageID: 'm3' }
    }) as any
    expect(chunk.type).toBe('text-start')
    expect('text' in chunk).toBe(false)
  })
})
