/**
 * 历史 assistant usage 物化（2026-12-09 小水杯「打开历史即算」修复）。
 *
 * 真实数据源：桥 `u0_kernel_adapter._project_message` 已把核历史 `data.usage` 投影为
 * `proj.tokens`（见 modules/模块0_核适配层/test_step_ended_tokens.py）。本测试钉 cherry 主进程
 * 的两个消费点：
 *   - `fetchKernelSessionMessages`：透传 `record.tokens`；
 *   - `kernelMessagesToPersisted`：把回合内最后一条 assistant 的 tokens 物化为 `message.usage`。
 * 无 tokens → 不写 usage（不伪造）。
 *
 * 红先证：修复前 `KernelMessageRecord` 无 tokens、persisted 无 usage → 用例 RED。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  fetch: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))

vi.mock('@main/apiServer/portSpectrum', () => ({ resolveBridgeBaseUrl: () => 'http://127.0.0.1:8770' }))

vi.mock('@main/services/eurekaLocalFetch', () => ({ eurekaLocalFetch: hoisted.fetch }))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: vi.fn(),
    getKernelSessionMapping: vi.fn(),
    getSession: vi.fn(),
    registerKernelMirrorSession: vi.fn()
  }
}))

type Mod = typeof import('../EurekaAgentService')

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  return await import('../EurekaAgentService')
}

function jsonResponse(payload: unknown) {
  return {
    ok: true,
    status: 200,
    json: async () => payload,
    text: async () => JSON.stringify(payload)
  } as unknown as Response
}

beforeEach(() => {
  hoisted.fetch.mockReset()
})

afterEach(() => {
  vi.clearAllMocks()
})

describe('fetchKernelSessionMessages —— 核历史 tokens 透传', () => {
  it('assistant 历史消息的 tokens（input/output/reasoning/cache）被保留', async () => {
    hoisted.fetch.mockResolvedValue(
      jsonResponse({
        data: [
          {
            id: 'm-asst',
            type: 'assistant',
            time: { created: 1760000000000 },
            model: { id: 'deepseek-flash' },
            tokens: { input: 75198, output: 946, reasoning: 718, cache: { read: 61440, write: 0 } },
            content: [{ type: 'text', text: 'hello' }]
          }
        ]
      })
    )

    const mod = await loadModule()
    const records = await mod.fetchKernelSessionMessages('ses_hist')
    expect(records).toHaveLength(1)
    expect(records[0].tokens).toEqual({ input: 75198, output: 946, reasoning: 718, cache: { read: 61440, write: 0 } })

    // 红先证（反事实断言，期望 AssertionError）：修复前 tokens 被丢弃 → 必炸
    let red: unknown
    try {
      expect(records[0].tokens).toBeUndefined()
    } catch (error) {
      red = error
    }
    expect(red).toBeInstanceOf(Error)
  })

  it('无 tokens → 记录 tokens 为 undefined（不伪造）', async () => {
    hoisted.fetch.mockResolvedValue(
      jsonResponse({ data: [{ id: 'm-user', type: 'user', time: { created: 1 }, content: [{ type: 'text', text: 'q' }] }] })
    )
    const mod = await loadModule()
    const records = await mod.fetchKernelSessionMessages('ses_hist')
    expect(records[0].tokens).toBeUndefined()
  })
})

describe('kernelMessagesToPersisted —— tokens → message.usage', () => {
  it('回合内最后一条带 tokens 的 assistant 决定 usage（prompt_tokens 真上传输入）', async () => {
    const mod = await loadModule()
    const persisted = mod.kernelMessagesToPersisted(
      [
        {
          id: 'm-u',
          type: 'user',
          text: 'q',
          createdAt: 1000,
          orderedParts: [{ kind: 'text', text: 'q' }]
        },
        {
          id: 'm-a1',
          type: 'assistant',
          text: 'a1',
          createdAt: 2000,
          modelId: 'deepseek-flash',
          orderedParts: [{ kind: 'text', text: 'a1' }],
          tokens: { input: 1000, output: 10 }
        },
        {
          id: 'm-a2',
          type: 'assistant',
          text: 'a2',
          createdAt: 3000,
          modelId: 'deepseek-flash',
          orderedParts: [{ kind: 'text', text: 'a2' }],
          tokens: { input: 75198, output: 946, reasoning: 718, cache: { read: 61440, write: 0 } }
        }
      ],
      'agent-a',
      'sess-1'
    )

    const assistant = persisted.find((p) => p.message.role === 'assistant')!
    expect(assistant.message.usage).toMatchObject({
      prompt_tokens: 75198,
      completion_tokens: 946,
      total_tokens: 76144,
      thoughts_tokens: 718,
      prompt_tokens_details: { cached_tokens: 61440, cache_creation_input_tokens: 0 }
    })
    // 分子恒取 prompt_tokens（≠ output/reasoning/total）
    expect((assistant.message.usage as { prompt_tokens: number }).prompt_tokens).toBe(75198)
  })

  it('无 tokens → assistant 无 usage（不伪造）', async () => {
    const mod = await loadModule()
    const persisted = mod.kernelMessagesToPersisted(
      [{ id: 'm-a', type: 'assistant', text: 'a', createdAt: 1, orderedParts: [{ kind: 'text', text: 'a' }] }],
      'agent-a',
      'sess-1'
    )
    expect(persisted[0].message.usage).toBeUndefined()
  })
})

describe('fetchKernelCompactionInfo —— 压缩纪元（2026-12-11 小水杯）', () => {
  it('operation.upto_seq / updated_at_ms / has_applied_compaction 原样读取', async () => {
    hoisted.fetch.mockResolvedValue(
      jsonResponse({ ok: true, operation: { upto_seq: 42, updated_at_ms: 1234 }, has_applied_compaction: true })
    )
    const mod = await loadModule()
    const info = await mod.fetchKernelCompactionInfo('ses_x')
    expect(info).toEqual({ lastCompactedSeq: 42, lastCompactedAt: 1234, hasAppliedCompaction: true })
    // 红先证（反事实断言）：旧实现无压缩纪元出口 → 必炸
    let red: unknown
    try {
      expect(info.lastCompactedSeq).toBeNull()
    } catch (error) {
      red = error
    }
    expect(red).toBeInstanceOf(Error)
  })

  it('operation=null 仅 has_applied_compaction=true → 边界 null（不可判定，不伪值）', async () => {
    hoisted.fetch.mockResolvedValue(jsonResponse({ ok: true, operation: null, has_applied_compaction: true }))
    const mod = await loadModule()
    const info = await mod.fetchKernelCompactionInfo('ses_x')
    expect(info).toEqual({ lastCompactedSeq: null, lastCompactedAt: null, hasAppliedCompaction: true })
  })

  it('桥不可达 / 非 2xx → 无纪元信号（fail-soft，不阻断历史）', async () => {
    hoisted.fetch.mockRejectedValue(new Error('network down'))
    const mod = await loadModule()
    const info = await mod.fetchKernelCompactionInfo('ses_x')
    expect(info).toEqual({ lastCompactedSeq: null, lastCompactedAt: null, hasAppliedCompaction: false })
  })
})
