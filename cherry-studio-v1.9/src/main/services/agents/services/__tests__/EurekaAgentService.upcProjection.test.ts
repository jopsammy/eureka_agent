// A-3【T9-B.4】历史腿对拍不变量 + fail-open 双轨 + chunk 再生 guard 测试
// （test_design §一 A-3：UPC_历史(快照fixture).keys == expected（核快照 part 集
//   机械派生的第三独立反查源）；A-3c = 身份缺失时行为恒等于现状）。
//
// 变更档：.trae/documents/20260927_模块0_UPC双路接入与rekey.md。
//
// 手法库：#5（schema/实帧生成 fixture——history_records_*.json 由
//   fixtures/bisimulation/derive_fixtures.mjs 机械派生，禁手写）+ #7（变因对照：
//   身份摘除 vs 保留 / flag off vs on 对照行为 diff）。
// 观测面：fetchKernelSessionMessages → kernelMessagesToPersisted 出口的
//   AgentPersistedMessage 键集合（纯函数/单 fetch 桩链，无时间窗——注释声明：
//   本套件无时间维度断言，依据 = fetch 桩即时 resolve + 同步转换链）。
// 基线：expected_keys_round1.json（assistantDomain = 终态 UPC 判据；
//   legacyHistoryExpectation = 改前公式机械重放 = fail-open 判据）。
//
// 红先证（I8）：A-3a 历史腿改前部分红——text 块 id 为序号型 blk_<recId>_t<i>
//   而非 blk_text_<part.id>（差集 = text 域全量，落盘
//   evidence/T9B/a3_red_bisimulation_history.json）；A-3c 红形态 = 双轨实现
//   引入行为差即红（legacy 判据改前即绿，须保持）。
//
// chunk 再生 guard：chunks_round1.json / chunks_noidentity_round1.json 由真
//   mapToTextStreamPart 对 mapped 序列求值——WRITE_BISIM_CHUNKS=1 时重生成，
//   否则逐元素比对（renderer 腿消费同一 fixture，保证双端同一输入）。

import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { beforeEach, describe, expect, it, vi } from 'vitest'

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

// 注：tests/main.setup.ts 全局 mock node:fs——fixture 经 vite JSON import（A-1/A-2 同例）；
// chunk 重生成落盘经 vi.importActual('node:fs') 绕过 mock（仅 WRITE_BISIM_CHUNKS=1 时）。
import expected from './fixtures/bisimulation/expected_keys_round1.json'
import historyRecordsNoIdentity from './fixtures/bisimulation/history_records_noidentity_round1.json'
import historyRecords from './fixtures/bisimulation/history_records_round1.json'
import mappedSequenceNoIdentity from './fixtures/bisimulation/mapped_sequence_noidentity_round1.json'
import mappedSequence from './fixtures/bisimulation/mapped_sequence_round1.json'

const HERE = dirname(fileURLToPath(import.meta.url))

async function loadModule() {
  return await import('../EurekaAgentService')
}

/** fetch 桩：按给定桥投影响应体应答（即时 resolve，无时间窗）。 */
function stubFetchWith(body: unknown) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => ({
      ok: true,
      status: 200,
      json: async () => body
    }))
  )
}

/** 收集历史腿 assistant 域键集（round_* 消息 + 其 blk_* 块）。 */
function collectHistoryKeys(persisted: any[]) {
  const messageKeys = persisted.map((p) => p.message.id).filter((id: string) => id.startsWith('round_')).sort()
  const blockKeys = persisted
    .flatMap((p) => p.blocks ?? [])
    .map((b: any) => b.id)
    .filter((id: string) => id.startsWith('blk_'))
    .sort()
  return { messageKeys, blockKeys }
}

beforeEach(() => {
  vi.unstubAllGlobals()
})

describe('A-3a 对拍不变量（历史腿）：核快照经 kernelMessagesToPersisted 产出的键集 == expected', () => {
  it('assistant 域消息键与块键逐元素相等（E3 闭合必要判据）', async () => {
    const mod = await loadModule()
    stubFetchWith(historyRecords)
    const records = await mod.fetchKernelSessionMessages('ses_f21226260ffeJPiiNgA4EQBrz4')
    const persisted = mod.kernelMessagesToPersisted(records, 'agent-eureka', 'ses_f21226260ffeJPiiNgA4EQBrz4')
    const keys = collectHistoryKeys(persisted)
    expect(keys.messageKeys).toEqual(expected.assistantDomain.messageKeys)
    expect(keys.blockKeys).toEqual(expected.assistantDomain.blockKeys)
  })
})

describe('A-3c fail-open 双轨（历史腿）：身份缺失时行为恒等于现状（diff=0）', () => {
  it('身份摘除输入 → legacy 键集逐元素等于改前公式机械重放（锚定判据，改前即绿须保持）', async () => {
    const mod = await loadModule()
    stubFetchWith(historyRecordsNoIdentity)
    const records = await mod.fetchKernelSessionMessages('ses_f21226260ffeJPiiNgA4EQBrz4')
    const persisted = mod.kernelMessagesToPersisted(records, 'agent-eureka', 'ses_f21226260ffeJPiiNgA4EQBrz4')
    const keys = collectHistoryKeys(persisted)
    expect(keys.messageKeys).toEqual(expected.legacyHistoryExpectation.messageKeys)
    expect(keys.blockKeys).toEqual(expected.legacyHistoryExpectation.blockKeys)
  })

  it('flag off + 身份在场 ≡ 身份摘除 legacy 输出（diff=0）', async () => {
    const { setUpcHistoryProjectionEnabled } = await import('../upcFeatureFlags')
    const mod = await loadModule()
    setUpcHistoryProjectionEnabled(false)
    try {
      stubFetchWith(historyRecords)
      const records = await mod.fetchKernelSessionMessages('ses_f21226260ffeJPiiNgA4EQBrz4')
      const persisted = mod.kernelMessagesToPersisted(records, 'agent-eureka', 'ses_f21226260ffeJPiiNgA4EQBrz4')
      const keys = collectHistoryKeys(persisted)
      expect(keys.messageKeys).toEqual(expected.legacyHistoryExpectation.messageKeys)
      expect(keys.blockKeys).toEqual(expected.legacyHistoryExpectation.blockKeys)
    } finally {
      setUpcHistoryProjectionEnabled(null)
    }
  })
})

describe('chunk 再生 guard（renderer 腿输入与主进程 mapper 同源）', () => {
  it('mapped_sequence 经真 mapToTextStreamPart 求值 == committed chunks fixture（WRITE_BISIM_CHUNKS=1 重生成）', async () => {
    const mod = await loadModule()
    const derive = (frames: any[]) => frames.map((f) => mod.mapToTextStreamPart(f as any)).filter((c) => c !== null)

    const cases = [
      { src: mappedSequence.frames, out: 'chunks_round1.json' },
      { src: mappedSequenceNoIdentity.frames, out: 'chunks_noidentity_round1.json' }
    ]
    for (const { src, out } of cases) {
      const chunks = derive(src)
      const outPath = resolve(HERE, 'fixtures/bisimulation', out)
      if (process.env.WRITE_BISIM_CHUNKS === '1') {
        const fs = await vi.importActual<typeof import('node:fs')>('node:fs')
        fs.writeFileSync(
          outPath,
          JSON.stringify(
            {
              provenance:
                '真 mapToTextStreamPart 对 mapped 序列求值（WRITE_BISIM_CHUNKS=1 重生成，guard 测试钉定防漂移）；禁止手改',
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
