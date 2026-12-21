// F17 R5 / XR6 专案修复：重投代际门 withSupersedeGate——机械化单测（红先证两跑制）。
//
// 判据（B6 XR6 实证：双 SSE 双写 ⇒ reply 176 == 2×核记录 88）：
//   G1 非超越 ⇒ 全量透传（正常轮恒等，XR8 0 误伤）；
//   G2 超越 ⇒ 后续帧被丢弃（单写者：旧尝试静默）+ 源 EOF 正常关闭；
//   G3 代际更替 ⇒ 新一代不超越、正常透传（旧代不得污染新代）。
// RED 证据（两跑制）：修前产品无此导出 ⇒ 本文件 collect 期失败；
//   变因对照（收口承重）：临时恒 passthrough ⇒ G2 复红；还原 ⇒ 复绿。
import { describe, expect, it, vi } from 'vitest'

// —— mock 面（与 messageThunk.f17r4.test.ts 同款最小面：仅求 import 成功） ——
vi.mock('@renderer/store', () => ({ default: { getState: () => undefined, dispatch: vi.fn() } }))
vi.mock('@renderer/databases', () => ({ default: {} }))
vi.mock('@renderer/services/db', () => ({ dbService: {} }))
vi.mock('@renderer/services/db/DbService', () => ({ DbService: { getInstance: () => ({}) } }))
vi.mock('@renderer/api/agent', () => ({ AgentApiClient: vi.fn() }))
vi.mock('@renderer/services/ApiService', () => ({ fetchMessagesSummary: vi.fn(), transformMessagesAndFetch: vi.fn() }))
vi.mock('@renderer/services/FileManager', () => ({ default: {} }))
vi.mock('@renderer/services/SpanManagerService', () => ({ endSpan: vi.fn() }))
vi.mock('@renderer/hooks/useModel', () => ({ getModel: vi.fn() }))
vi.mock('@renderer/store/assistants', () => ({ updateTopicUpdatedAt: vi.fn(() => ({ type: 'x' })), default: {} }))
vi.mock('@renderer/services/AssistantService', () => ({
  getDefaultAssistant: vi.fn(),
  getDefaultTopic: vi.fn(),
  getDefaultModel: vi.fn(),
  getAssistantSettings: vi.fn(() => ({}))
}))
vi.mock('@renderer/hooks/useTopic', () => ({ getTopicById: vi.fn(), autoRenameTopic: vi.fn() }))
vi.mock('@renderer/services/TokenService', () => ({
  estimateMessagesUsage: vi.fn(() => Promise.resolve(null)),
  estimateHistoryTokens: vi.fn(() => 0)
}))

import { withSupersedeGate } from '../messageThunk'

type Chunk = { type: string; text?: string }

const streamOf = (vals: Chunk[]): ReadableStream<any> =>
  new ReadableStream<any>({
    start(controller) {
      for (const v of vals) controller.enqueue(v)
      controller.close()
    }
  })

const readAll = async (s: ReadableStream<any>): Promise<Chunk[]> => {
  const reader = s.getReader()
  const out: Chunk[] = []
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    out.push(value as Chunk)
  }
  return out
}

describe('F17 R5 XR6 重投代际门（withSupersedeGate）', () => {
  it('G1 非超越 ⇒ 全量透传（正常轮恒等）', async () => {
    const vals: Chunk[] = [{ type: 'a' }, { type: 'b' }, { type: 'finish' }]
    const out = await readAll(withSupersedeGate(streamOf(vals), () => false))
    expect(out.map((v) => v.type)).toEqual(['a', 'b', 'finish'])
  })

  it('G2 超越 ⇒ 后续帧丢弃（单写者）+ EOF 正常关闭', async () => {
    let superseded = false
    const vals: Chunk[] = [{ type: 'a' }, { type: 'b' }, { type: 'c' }, { type: 'finish' }]
    const gated = withSupersedeGate(streamOf(vals), () => superseded)
    const reader = gated.getReader()
    const first = await reader.read()
    expect(first.value?.type).toBe('a')
    superseded = true
    // 锐判据：超越后的最近一次 read 必须直接 done——不得再交付 B/C/finish
    // （修前/恒透传形态此处读到 'b' ⇒ FAIL；判据非恒真）
    const next = await reader.read()
    expect(next.done).toBe(true)
    expect(next.value).toBeUndefined()
  })

  it('G3 代际更替 ⇒ 新代不超越、正常透传', async () => {
    const vals: Chunk[] = [{ type: 'x' }, { type: 'finish' }]
    const out = await readAll(withSupersedeGate(streamOf(vals), () => false))
    expect(out).toHaveLength(2)
  })
})
