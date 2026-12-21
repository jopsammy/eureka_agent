// F702 面-B ④D5 LIVE 帧 → EAS 真映射核验（无 UI）。
// 输入 = 隔离真核+专用桥 LIVE 采集的 session.next.text.* 帧（p2_live/live_frames.json，真模型回复）。
// D5_LIVE_FRAMES = .../p2_live/live_frames.json；D5_WRITE_PARTS 可选（落 EAS 产物供 renderer store）。
import { describe, expect, it, vi } from 'vitest'

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))
vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))
vi.mock('../SessionService', () => ({ sessionService: { getKernelSessionMapping: vi.fn() } }))

const FRAMES_PATH = process.env.D5_LIVE_FRAMES
const HAS = !!FRAMES_PATH
const MARKER = process.env.D5_LIVE_MARKER || 'EUREKA-D5-OK'

async function load(): Promise<{ text_frames: any[] }> {
  const fs = await vi.importActual<typeof import('node:fs')>('node:fs')
  return JSON.parse(fs.readFileSync(FRAMES_PATH as string, 'utf-8'))
}

describe('D5 LIVE（真核+真桥 → 真 EAS mapToTextStreamPart）', () => {
  it.skipIf(!HAS)('live 文本帧三态识别 + 文本非空可达（含真模型 marker）', async () => {
    const mod = await import('../EurekaAgentService')
    const { text_frames } = await load()
    const parts = text_frames.map((f) => mod.mapToTextStreamPart(f as any)).filter((c) => c !== null) as any[]
    const types = parts.map((p) => p.type)
    const text = parts.filter((p) => p.type === 'text-delta').map((p) => p.text).join('')
    expect(types).toContain('text-start')
    expect(types).toContain('text-delta')
    expect(types).toContain('text-end')
    expect(text.length).toBeGreaterThan(0)
    expect(text).toContain(MARKER)
  })

  it.skipIf(!HAS)('live 身份字段（H1/H2）+ 同一 part 不双发', async () => {
    const mod = await import('../EurekaAgentService')
    const { text_frames } = await load()
    const parts = text_frames.map((f) => mod.mapToTextStreamPart(f as any)).filter((c) => c !== null) as any[]
    const start = parts.find((p) => p.type === 'text-start')!
    const end = parts.find((p) => p.type === 'text-end')!
    const delta = parts.find((p) => p.type === 'text-delta')!
    expect(String(start.id)).toMatch(/^prt_/)
    expect(String(start.messageID)).toMatch(/^msg_/)
    expect(String(end.id)).toBe(String(start.id))
    expect(String(delta.partID)).toMatch(/^prt_/)
    expect(parts.filter((p) => p.type === 'text-start').length).toBe(1)
    expect(parts.filter((p) => p.type === 'text-end').length).toBe(1)
    const out = process.env.D5_WRITE_PARTS
    if (out) {
      const fs = await vi.importActual<typeof import('node:fs')>('node:fs')
      fs.writeFileSync(out, JSON.stringify({ provenance: 'live real mapToTextStreamPart over captured session.next.text.* frames', parts }, null, 1))
    }
  })
})

