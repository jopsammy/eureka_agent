// A-4【T9-B.5】E6 块序套件 chunk 再生 guard（test_design §一 A-4 手法 #5 纪律：
//   renderer 腿消费的 chunk 序列必须由真 mapToTextStreamPart 对 mapped 帧序列求值，
//   禁手写镜像——本 guard 钉定防漂移）。
//
// 变更档：.trae/documents/20260927_模块0_E6交错开块块序语义.md。
//
// chunks_fail_b5.json / chunks_control_b5.json 由真 mapToTextStreamPart 对
// fixtures/blockorder/mapped_sequence_{fail,control}_b5.json 求值——
// WRITE_BLOCKORDER_CHUNKS=1 时重生成，否则逐元素比对。
//
// 本套件无时间维度断言（同步纯映射求值 + JSON 比对，注释声明）。

import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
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

// 注：tests/main.setup.ts 全局 mock node:fs——fixture 经 vite JSON import（B.4 同例）；
// chunk 重生成落盘经 vi.importActual('node:fs') 绕过 mock（仅 WRITE_BLOCKORDER_CHUNKS=1 时）。
import mappedSequenceControl from './fixtures/blockorder/mapped_sequence_control_b5.json'
import mappedSequenceFail from './fixtures/blockorder/mapped_sequence_fail_b5.json'

const HERE = dirname(fileURLToPath(import.meta.url))

describe('A-4 chunk 再生 guard（renderer 块序套件输入与主进程 mapper 同源）', () => {
  it('mapped_sequence_{fail,control}_b5 经真 mapToTextStreamPart 求值 == committed chunks fixture（WRITE_BLOCKORDER_CHUNKS=1 重生成）', async () => {
    const mod = await import('../EurekaAgentService')
    const derive = (frames: any[]) => frames.map((f) => mod.mapToTextStreamPart(f as any)).filter((c) => c !== null)

    const cases = [
      { src: mappedSequenceFail.frames, out: 'chunks_fail_b5.json' },
      { src: mappedSequenceControl.frames, out: 'chunks_control_b5.json' }
    ]
    for (const { src, out } of cases) {
      const chunks = derive(src)
      const outPath = resolve(HERE, 'fixtures/blockorder', out)
      if (process.env.WRITE_BLOCKORDER_CHUNKS === '1') {
        const fs = await vi.importActual<typeof import('node:fs')>('node:fs')
        fs.writeFileSync(
          outPath,
          JSON.stringify(
            {
              provenance:
                '真 mapToTextStreamPart 对 mapped 序列求值（WRITE_BLOCKORDER_CHUNKS=1 重生成，guard 测试钉定防漂移）；禁止手改',
              chunks
            },
            null,
            1
          )
        )
        continue
      }
      const { readFileSync } = await vi.importActual<typeof import('node:fs')>('node:fs')
      const committed = JSON.parse(readFileSync(outPath, 'utf-8'))
      expect(chunks).toEqual(committed.chunks)
    }
  })
})
