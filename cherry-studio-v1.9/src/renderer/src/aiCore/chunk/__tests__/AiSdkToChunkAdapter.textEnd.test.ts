// 2026-12-08 最终回复漏吐修复（B）：AiSdkToChunkAdapter `text-end` 在 chunk.text 非空时
// 写入 providerMetadata.text.value（既有全文约定），TEXT_COMPLETE.text 仍保留 final.text。
// 变更档 = .trae/documents/20261208_模块8_最终回复漏吐修复.md。
//
// 红先证：改前 text-end 不消费 chunk.text ⇒ providerMetadata.text.value 缺席（断言失败）；
// 改后写入。回归：无 chunk.text 时行为不变（providerMetadata 无 text）。
import type { Chunk } from '@renderer/types/chunk'
import { ChunkType } from '@renderer/types/chunk'
import type { TextStreamPart, ToolSet } from 'ai'
import { describe, expect, it, vi } from 'vitest'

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

function streamOf(parts: Part[]): ReadableStream<Part> {
  return new ReadableStream<Part>({
    start(controller) {
      for (const part of parts) controller.enqueue(part)
      controller.close()
    }
  })
}

async function run(parts: Part[], accumulate?: boolean): Promise<Chunk[]> {
  const chunks: Chunk[] = []
  const adapter = new AiSdkToChunkAdapter((chunk) => chunks.push(chunk), [], accumulate)
  await adapter.processStream({ fullStream: streamOf(parts), text: Promise.resolve('') })
  return chunks
}

const textCompleteChunks = (chunks: Chunk[]) =>
  chunks.filter((c) => c.type === ChunkType.TEXT_COMPLETE) as Array<{
    text?: string
    providerMetadata?: { text?: { value?: unknown } }
  }>

describe('最终回复漏吐 B：adapter text-end 消费 ended 全文', () => {
  it('RED→GREEN：text-end{text} 无 delta → TEXT_COMPLETE.providerMetadata.text.value = 全文', async () => {
    const chunks = await run([
      { type: 'text-start', id: 't1' } as Part,
      { type: 'text-end', id: 't1', text: '最终回复' } as unknown as Part
    ])
    const completes = textCompleteChunks(chunks)
    expect(completes).toHaveLength(1)
    expect(completes[0].providerMetadata?.text?.value).toBe('最终回复')
    // TEXT_COMPLETE.text 仍保留 final.text（无 delta ⇒ 空），兼容旧路径
    expect(completes[0].text).toBe('')
  })

  it('回归：delta + text-end{text} → 权威全文与 final.text 均到位', async () => {
    const chunks = await run([
      { type: 'text-start', id: 't2' } as Part,
      { type: 'text-delta', id: 't2', text: '最终回复' } as Part,
      { type: 'text-end', id: 't2', text: '最终回复' } as unknown as Part
    ])
    const completes = textCompleteChunks(chunks)
    expect(completes).toHaveLength(1)
    expect(completes[0].providerMetadata?.text?.value).toBe('最终回复')
    expect(completes[0].text).toBe('最终回复')
  })

  it('add-only：text-end 无 text 时 providerMetadata 不新增 text 键（旧路径不变）', async () => {
    const chunks = await run([
      { type: 'text-start', id: 't3' } as Part,
      { type: 'text-delta', id: 't3', text: 'hello' } as Part,
      { type: 'text-end', id: 't3' } as Part
    ])
    const completes = textCompleteChunks(chunks)
    expect(completes).toHaveLength(1)
    expect(completes[0].providerMetadata?.text).toBeUndefined()
    expect(completes[0].text).toBe('hello')
  })
})
