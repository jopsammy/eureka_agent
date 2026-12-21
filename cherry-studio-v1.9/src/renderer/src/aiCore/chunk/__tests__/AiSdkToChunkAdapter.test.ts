import type { Chunk } from '@renderer/types/chunk'
import { ChunkType } from '@renderer/types/chunk'
import { FinishReasonError } from '@renderer/types/finish-reason-error'
import type { TextStreamPart, ToolSet } from 'ai'
import { describe, expect, it, vi } from 'vitest'

// The real ToolCallChunkHandler pulls in MCP/@agentic/core; these tests never exercise
// tool calls, so stub it to keep the import graph light.
vi.mock('../handleToolCallChunk', () => ({
  ToolCallChunkHandler: class {
    handleToolInputStart() {}
    handleToolInputDelta() {}
    handleToolInputEnd() {}
    handleToolCall() {}
    handleToolError() {}
    handleToolResult() {}
  }
}))

import { AiSdkToChunkAdapter } from '../AiSdkToChunkAdapter'

type Part = TextStreamPart<ToolSet>

const usage = { inputTokens: 5, outputTokens: 3, totalTokens: 8 }

function streamOf(parts: Part[]): ReadableStream<Part> {
  return new ReadableStream<Part>({
    start(controller) {
      for (const part of parts) controller.enqueue(part)
      controller.close()
    }
  })
}

async function run(parts: Part[]): Promise<Chunk[]> {
  const chunks: Chunk[] = []
  const adapter = new AiSdkToChunkAdapter((chunk) => chunks.push(chunk))
  await adapter.processStream({ fullStream: streamOf(parts), text: Promise.resolve('') })
  return chunks
}

function finish(finishReason: string, rawFinishReason?: string): Part {
  return { type: 'finish', finishReason, rawFinishReason, totalUsage: usage } as unknown as Part
}

function finishStep(opencode: { tokens?: unknown; cost?: unknown }): Part {
  return {
    type: 'finish-step',
    finishReason: 'stop',
    providerMetadata: { opencode }
  } as unknown as Part
}

function finishNoUsage(finishReason: string, totalUsage?: unknown): Part {
  return { type: 'finish', finishReason, rawFinishReason: finishReason, totalUsage } as unknown as Part
}

function blockUsage(chunks: Chunk[]): Record<string, number> {
  const block = chunks.find((c) => c.type === ChunkType.BLOCK_COMPLETE) as
    | { response?: { usage?: Record<string, number> } }
    | undefined
  return block?.response?.usage ?? {}
}

describe('AiSdkToChunkAdapter finish reason handling (#16072)', () => {
  it('emits an error chunk for a content-filter finish reason and skips completion', async () => {
    const chunks = await run([finish('content-filter', 'refusal')])

    const errorChunks = chunks.filter((c) => c.type === ChunkType.ERROR)
    expect(errorChunks).toHaveLength(1)
    const error = (errorChunks[0] as { error: unknown }).error
    expect(FinishReasonError.isInstance(error)).toBe(true)
    expect((error as FinishReasonError).finishReason).toBe('content-filter')
    expect((error as FinishReasonError).rawFinishReason).toBe('refusal')

    expect(chunks.some((c) => c.type === ChunkType.LLM_RESPONSE_COMPLETE)).toBe(false)
    expect(chunks.some((c) => c.type === ChunkType.BLOCK_COMPLETE)).toBe(false)
  })

  it.each(['length', 'error', 'other'])('emits an error chunk for the %s finish reason', async (reason) => {
    const chunks = await run([finish(reason)])

    const errorChunks = chunks.filter((c) => c.type === ChunkType.ERROR)
    expect(errorChunks).toHaveLength(1)
    const error = (errorChunks[0] as { error: unknown }).error
    expect(error).toBeInstanceOf(FinishReasonError)
    expect((error as FinishReasonError).finishReason).toBe(reason)
    expect(chunks.some((c) => c.type === ChunkType.LLM_RESPONSE_COMPLETE)).toBe(false)
  })

  it.each(['stop', 'tool-calls'])('completes normally for the %s finish reason', async (reason) => {
    const chunks = await run([finish(reason)])

    expect(chunks.some((c) => c.type === ChunkType.ERROR)).toBe(false)
    expect(chunks.some((c) => c.type === ChunkType.LLM_RESPONSE_COMPLETE)).toBe(true)
    expect(chunks.some((c) => c.type === ChunkType.BLOCK_COMPLETE)).toBe(true)
  })

  it('preserves streamed text blocks emitted before an abnormal finish', async () => {
    const chunks = await run([
      { type: 'text-start', id: 't1' } as Part,
      { type: 'text-delta', id: 't1', text: 'partial answer' } as Part,
      { type: 'text-end', id: 't1' } as Part,
      finish('content-filter')
    ])

    expect(chunks.some((c) => c.type === ChunkType.TEXT_COMPLETE)).toBe(true)
    expect(chunks.filter((c) => c.type === ChunkType.ERROR)).toHaveLength(1)
  })

  it('does not emit a duplicate error or a completion when an error part precedes finish', async () => {
    const chunks = await run([{ type: 'error', error: new Error('boom') } as Part, finish('error')])

    // Exactly one error chunk — from the 'error' part, not a second FinishReasonError.
    const errorChunks = chunks.filter((c) => c.type === ChunkType.ERROR)
    expect(errorChunks).toHaveLength(1)
    expect((errorChunks[0] as { error: unknown }).error).not.toBeInstanceOf(FinishReasonError)
    expect(chunks.some((c) => c.type === ChunkType.LLM_RESPONSE_COMPLETE)).toBe(false)
  })
})

describe('AiSdkToChunkAdapter finish-step opencode token fallback', () => {
  it('uses providerMetadata.opencode.tokens when totalUsage is empty', async () => {
    const chunks = await run([
      finishStep({ tokens: { input: 10, output: 5 }, cost: 0.001 }),
      finishNoUsage('stop', undefined)
    ])

    expect(blockUsage(chunks)).toMatchObject({ prompt_tokens: 10, completion_tokens: 5, total_tokens: 15 })
  })

  it('prefers chunk.totalUsage when present', async () => {
    const chunks = await run([finishStep({ tokens: { input: 99, output: 99 } }), finish('stop')])

    expect(blockUsage(chunks)).toMatchObject({ prompt_tokens: 5, completion_tokens: 3, total_tokens: 8 })
  })

  it('falls back to opencode tokens when totalUsage is all zero', async () => {
    const chunks = await run([
      finishStep({ tokens: { input: 7, output: 2 } }),
      finishNoUsage('stop', { inputTokens: 0, outputTokens: 0, totalTokens: 0 })
    ])

    expect(blockUsage(chunks)).toMatchObject({ prompt_tokens: 7, completion_tokens: 2, total_tokens: 9 })
  })
})

describe('AiSdkToChunkAdapter reasoning segment reset (思考链尾部乱序纵深防御)', () => {
  it('reasoning-start B flushes segment A so the second-segment THINKING_DELTA is pure B', async () => {
    const chunks = await run([
      { type: 'reasoning-start', id: 'r-a' } as Part,
      { type: 'reasoning-delta', id: 'r-a', text: 'AAA' } as Part,
      // 无 reasoning-end / text-start：直接开第二段 reasoning（跨段累计污染场景）
      { type: 'reasoning-start', id: 'r-b' } as Part,
      { type: 'reasoning-delta', id: 'r-b', text: 'BBB' } as Part
    ])

    const thinkingDeltas = chunks.filter((c) => c.type === ChunkType.THINKING_DELTA) as { text?: string }[]
    const thinkingCompletes = chunks.filter((c) => c.type === ChunkType.THINKING_COMPLETE) as { text?: string }[]

    // 修复前：reasoning-start B 不复位，A 段内容混入 B 段累积文本 ⇒ 最后 delta = 'AAABBB'
    const lastDelta = thinkingDeltas[thinkingDeltas.length - 1]
    expect(lastDelta?.text).toBe('BBB')
    expect(lastDelta?.text ?? '').not.toContain('AAA')
    // A 段在 B 段开始前已被收口（reasoning-start 前置 emitThinkingCompleteIfNeeded）
    expect(thinkingCompletes.some((c) => c.text === 'AAA')).toBe(true)
  })
})
