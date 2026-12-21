// F702 面-B ④D5（G20 主进程）帧级核验 —— 用 A3 真 mapper 产出的帧序列，经真
// `mapToTextStreamPart` 求值，断言文本可达 / 三态识别 / 身份字段可采 / 无重复。
//
// 输入由 p1_frames/produce_frames.py 用 A3 `_DurableTextMapper` 真实产出：
//   D5_FRAMES_JSON = .../p1_frames/frames.json
//   D5_INPUT = "mapped"（GREEN，喂 A3 映射后 session.next.text.* 帧）
//            | "raw"   （RED，喂 A3 前原始 part.text.* 帧 -> EAS 应不识别 = 缺陷可复现）
//
// 纪律：不手写镜像 chunk；chunk 全部由真 mapToTextStreamPart 对帧求值。
// mock 面沿用 EurekaAgentService.blockOrderChunks.test.ts 既有最小集。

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

const INPUT = process.env.D5_INPUT === 'raw' ? 'raw' : 'mapped'
const FRAMES_PATH = process.env.D5_FRAMES_JSON
// 无输入（如全量 main 套件运行）→ 跳过本文件用例，不影响其它测试。
const HAS = !!FRAMES_PATH

// 注：tests/main.setup.ts 全局 mock node:fs——读文件经 vi.importActual 绕过（B.4 同例）。
let _rawCache: {
  lifecycle: { expected_text: string; frames: any[] }
  single: { expected_text: string; frames: any[] }
  pre_a3_raw_events: any[]
} | null = null
async function loadFrames() {
  if (_rawCache) return _rawCache
  const fs = await vi.importActual<typeof import('node:fs')>('node:fs')
  _rawCache = JSON.parse(fs.readFileSync(FRAMES_PATH as string, 'utf-8'))
  return _rawCache!
}

function pickFrames(
  caseKey: 'lifecycle' | 'single',
  raw: NonNullable<typeof _rawCache>
): { frames: any[]; expected: string } {
  if (INPUT === 'raw') {
    // raw 模式：用 A3 前原始 part.text* 事件（仅取与 lifecycle/single 对应部分）
    // lifecycle 取前 4 条（started/delta/delta/ended）、single 取第 5 条。
    const raws = raw.pre_a3_raw_events
    if (caseKey === 'lifecycle') return { frames: raws.slice(0, 4), expected: raw.lifecycle.expected_text }
    return { frames: raws.slice(4), expected: raw.single.expected_text }
  }
  return caseKey === 'lifecycle'
    ? { frames: raw.lifecycle.frames, expected: raw.lifecycle.expected_text }
    : { frames: raw.single.frames, expected: raw.single.expected_text }
}

describe(`D5 帧级（INPUT=${INPUT}）`, () => {
  it.skipIf(!HAS)('m1+m2：三态识别 + 文本非空可达（text-delta 累文 == 期望全文）', async () => {
    const mod = await import('../EurekaAgentService')
    const { frames, expected } = pickFrames('lifecycle', await loadFrames())
    const parts = frames.map((f) => mod.mapToTextStreamPart(f as any)).filter((c) => c !== null) as any[]
    const types = parts.map((p) => p.type)
    const deltas = parts.filter((p) => p.type === 'text-delta')
    const text = deltas.map((p) => p.text).join('')

    // 三态齐（started/delta/ended 全被识别）
    expect(types).toContain('text-start')
    expect(types).toContain('text-delta')
    expect(types).toContain('text-end')
    // 文本可达：assistant 正文非空且等于全文（ChannelMessageHandler / renderer 均取自 text-delta）
    expect(text.length).toBeGreaterThan(0)
    expect(text).toBe(expected)
  })

  it.skipIf(!HAS)('m2b：单条终态形 part.text 经 A3 一形化后文本非空', async () => {
    const mod = await import('../EurekaAgentService')
    const { frames, expected } = pickFrames('single', await loadFrames())
    const parts = frames.map((f) => mod.mapToTextStreamPart(f as any)).filter((c) => c !== null) as any[]
    const text = parts
      .filter((p) => p.type === 'text-delta')
      .map((p) => p.text)
      .join('')
    expect(text).toBe(expected)
  })

  it.skipIf(!HAS)('m4：H1/H2 所需身份字段可采（text-start id=textID，text-end id=textID，delta partID/messageID）', async () => {
    const mod = await import('../EurekaAgentService')
    const { frames } = pickFrames('lifecycle', await loadFrames())
    const parts = frames.map((f) => mod.mapToTextStreamPart(f as any)).filter((c) => c !== null) as any[]
    const start = parts.find((p) => p.type === 'text-start')!
    const end = parts.find((p) => p.type === 'text-end')!
    const delta = parts.find((p) => p.type === 'text-delta')!
    // H1（首可见）/ H2（终态）需要 (textID/messageID/partID) 定位同一块的首末
    expect(String(start.id)).toMatch(/^prt_/)
    expect(String(start.messageID)).toMatch(/^msg_/)
    expect(String(end.id)).toBe(String(start.id))
    expect(String(end.messageID)).toBe(String(start.messageID))
    expect(String(delta.partID)).toMatch(/^prt_/)
    expect(String(delta.messageID)).toMatch(/^msg_/)
  })

  it.skipIf(!HAS)('m5：同一 part 不双发（started/ended 各恰 1）', async () => {
    const mod = await import('../EurekaAgentService')
    const { frames } = pickFrames('lifecycle', await loadFrames())
    const parts = frames.map((f) => mod.mapToTextStreamPart(f as any)).filter((c) => c !== null) as any[]
    expect(parts.filter((p) => p.type === 'text-start').length).toBe(1)
    expect(parts.filter((p) => p.type === 'text-end').length).toBe(1)
  })

  // 可选：把真 EAS 映射产物落盘（D5_WRITE_PARTS 指到目标路径），供 renderer 真 store 管道消费。
  // 保持默认不写（无副作用）；仅映射求值，不手写镜像。
  it.skipIf(!HAS)('emit: 真 EAS 映射产物落盘（供 renderer store 帧级消费）', async () => {
    const outPath = process.env.D5_WRITE_PARTS
    if (!outPath || INPUT !== 'mapped') return
    const mod = await import('../EurekaAgentService')
    const { frames } = pickFrames('lifecycle', await loadFrames())
    const parts = frames.map((f) => mod.mapToTextStreamPart(f as any)).filter((c) => c !== null)
    const fs = await vi.importActual<typeof import('node:fs')>('node:fs')
    fs.writeFileSync(outPath, JSON.stringify({ provenance: 'real mapToTextStreamPart over A3 frames', parts }, null, 1))
    expect(parts.length).toBeGreaterThan(0)
  })
})
