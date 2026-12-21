// 缺陷 B（2026-12-04，变更档 20261204_模块0_本地provider核契约覆盖修复.md）：用户自配 provider
// （含本地回环 ollama/lmstudio/vLLM）在 eureka/prokaryon 态可被核解析——核仅读静态
// provider_contract.json，本模块把当前绑定 provider 合并进该契约。
//
// 红先证：本文件先于实现落地，首次运行为 RED（模块不可解析）；实现后 GREEN。
// 测试用自包含内存 IO（不碰真实契约文件，也不依赖 tests/main.setup.ts 的 node:fs 全局 mock）。
import path from 'node:path'

import { describe, expect, it, vi } from 'vitest'

import {
  buildProkaryonProviderEntry,
  isDeepSeekSearchProvider,
  mergeProviderIntoContract,
  type ProkaryonContractIO,
  type ProkaryonProviderEntry,
  readEffectiveProviderLimits,
  readProkaryonProviderLimits,
  resolveProkaryonProviderKeysPath,
  resolveProviderKeyEnv,
  syncModelContextLimit,
  syncProkaryonProviderContract,
  syncProkaryonProviderKeys,
  syncProkaryonSearchProviderKeys} from '../prokaryonProviderContract'

type ProviderLike = {
  id: string
  type?: string
  apiHost: string
  apiKey?: string
  models?: ReadonlyArray<{ id?: string }>
  extra_headers?: unknown
}

function makeProvider(over: Partial<ProviderLike> = {}): ProviderLike {
  return {
    id: 'my-local-vllm',
    type: 'openai',
    apiHost: 'http://127.0.0.1:11434/v1',
    apiKey: '',
    models: [{ id: 'qwen2.5' }],
    ...over
  }
}

const CONTRACT_PATH = '/tmp/eureka/provider_contract.json'

const DEEPSEEK_ENTRY = {
  base_url: 'https://api.deepseek.com/v1',
  api_key_env: 'DEEPSEEK_API_KEY',
  models: { 'deepseek-flash': 'deepseek-flash', 'deepseek-v4-flash': 'deepseek-flash' }
}
const CHERRY_DEEPSEEK_ENTRY = {
  base_url: 'https://api.deepseek.com/v1',
  api_key_env: 'DEEPSEEK_API_KEY',
  models: { 'deepseek-flash': 'deepseek-flash', 'deepseek-v4-flash': 'deepseek-flash' }
}
const EUREKA_LOCAL_ENTRY = {
  base_url: 'http://127.0.0.1:${EUREKA_LOCAL_PORT}/v1',
  api_key_env: 'EUREKA_LOCAL_API_KEY',
  models: { 'qwen2.5-0.5b-instruct-q3_k_m': 'qwen2.5-0.5b-instruct-q3_k_m' }
}

function initialContract(): string {
  return JSON.stringify({
    providers: {
      deepseek: DEEPSEEK_ENTRY,
      'Cherry-deepseek': CHERRY_DEEPSEEK_ENTRY,
      'eureka-local': EUREKA_LOCAL_ENTRY
    }
  })
}

/** 自包含内存文件系统 IO（原子写语义可断言：tmp 落盘 → rename 覆盖 → 无 tmp 残留）。 */
function memoryIO(initial: Record<string, string> = {}): ProkaryonContractIO & {
  files: Map<string, string>
  writes: string[]
  renameCalls: Array<[string, string]>
  unlinkCalls: string[]
} {
  const files = new Map<string, string>(Object.entries(initial))
  const writes: string[] = []
  const renameCalls: Array<[string, string]> = []
  const unlinkCalls: string[] = []

  const io: ProkaryonContractIO & {
    files: Map<string, string>
    writes: string[]
    renameCalls: Array<[string, string]>
    unlinkCalls: string[]
  } = {
    files,
    writes,
    renameCalls,
    unlinkCalls,
    readFileSync(p) {
      if (!files.has(p)) {
        const err = new Error(`ENOENT: ${p}`) as NodeJS.ErrnoException
        err.code = 'ENOENT'
        throw err
      }
      return files.get(p) as string
    },
    writeFileSync(p, data) {
      files.set(p, data)
      writes.push(p)
    },
    renameSync(from, to) {
      if (!files.has(from)) throw new Error(`ENOENT: rename ${from}`)
      files.set(to, files.get(from) as string)
      files.delete(from)
      renameCalls.push([from, to])
    },
    unlinkSync(p) {
      files.delete(p)
      unlinkCalls.push(p)
    }
  }
  return io
}

describe('buildProkaryonProviderEntry', () => {
  it('本地回环 keyless（127.0.0.1, openai 无 key）→ EUREKA_LOCAL_API_KEY，base_url 字面保留，models 含目标 modelId', () => {
    const result = buildProkaryonProviderEntry(makeProvider(), 'qwen2.5')

    expect(result.providerKey).toBe('my-local-vllm')
    expect(result.skippedReason).toBeUndefined()
    expect(result.entry).toEqual({
      base_url: 'http://127.0.0.1:11434/v1',
      api_key_env: 'EUREKA_LOCAL_API_KEY',
      models: { 'qwen2.5': 'qwen2.5' },
      api: 'chat'
    })
  })

  it('localhost / 0.0.0.0 / [::1]（含归一）→ 均判定本地、走 dummy key', () => {
    for (const host of ['http://localhost:1234/v1', 'http://0.0.0.0:1234/v1', 'http://[::1]:1234/v1']) {
      const result = buildProkaryonProviderEntry(
        makeProvider({ id: 'loop', apiHost: host, type: 'openai' }),
        'm'
      )
      expect(result.skippedReason).toBeUndefined()
      expect(result.entry?.api_key_env).toBe('EUREKA_LOCAL_API_KEY')
      expect(result.entry?.base_url).toBe(host)
    }
  })

  it('ollama 类型（即便 apiHost 非回环）无 key → dummy key', () => {
    const result = buildProkaryonProviderEntry(
      makeProvider({ id: 'ollama', type: 'ollama', apiHost: 'http://192.168.1.10:11434/v1', apiKey: '' }),
      'llama3'
    )
    expect(result.skippedReason).toBeUndefined()
    expect(result.entry?.api_key_env).toBe('EUREKA_LOCAL_API_KEY')
  })

  it('models 覆盖 provider 全部模型 + 缺省补齐目标 modelId', () => {
    const result = buildProkaryonProviderEntry(
      makeProvider({ models: [{ id: 'a' }, { id: 'b' }] }),
      'target-model'
    )
    expect(result.entry?.models).toEqual({ a: 'a', b: 'b', 'target-model': 'target-model' })
  })

  it('eureka-local → 跳过，保留动态端口占位符条目', () => {
    const result = buildProkaryonProviderEntry(makeProvider({ id: 'eureka-local' }), 'qwen')
    expect(result.providerKey).toBe('eureka-local')
    expect(result.skippedReason).toBe('bundled_local_kept_placeholder')
    expect(result.entry).toBeUndefined()
  })

  it('base_url 空/非法 → base_url_missing，不产出 entry', () => {
    expect(buildProkaryonProviderEntry(makeProvider({ apiHost: '   ' }), 'm').skippedReason).toBe('base_url_missing')
    expect(buildProkaryonProviderEntry(makeProvider({ apiHost: 'not a url' }), 'm').skippedReason).toBe(
      'base_url_missing'
    )
  })

  it('远端带 key → 专属 EUREKA_PKEY env（不再跳过），entry 不含密钥', () => {
    const result = buildProkaryonProviderEntry(
      makeProvider({ id: 'remote', apiHost: 'https://api.x.com/v1', apiKey: 'sk-super-secret' }),
      'm'
    )
    expect(result.providerKey).toBe('remote')
    expect(result.skippedReason).toBeUndefined()
    expect(result.entry).toEqual({
      base_url: 'https://api.x.com/v1',
      api_key_env: 'EUREKA_PKEY_REMOTE',
      models: { 'qwen2.5': 'qwen2.5', m: 'm' },
      api: 'chat'
    })
  })

  it('openai-response（内置 OpenAI）→ api: responses；openai → api: chat', () => {
    const responses = buildProkaryonProviderEntry(
      makeProvider({ id: 'openai', type: 'openai-response', apiHost: 'https://api.openai.com/v1', apiKey: 'sk-x' }),
      'gpt-6.3-astra'
    )
    expect(responses.entry?.api).toBe('responses')

    const chat = buildProkaryonProviderEntry(
      makeProvider({ id: 'oai', type: 'openai', apiHost: 'https://api.openai.com/v1', apiKey: 'sk-x' }),
      'gpt-5.4'
    )
    expect(chat.entry?.api).toBe('chat')
  })

  it('deepseek 远端带 key → DEEPSEEK_API_KEY（兼容保留）', () => {
    const result = buildProkaryonProviderEntry(
      makeProvider({ id: 'deepseek', apiHost: 'https://api.deepseek.com/v1', apiKey: 'sk-deep' }),
      'deepseek-flash'
    )
    expect(result.entry?.api_key_env).toBe('DEEPSEEK_API_KEY')
  })
})

describe('provider key env / path', () => {
  it('resolveProviderKeyEnv：deepseek 兼容名，其余 sanitized', () => {
    expect(resolveProviderKeyEnv('deepseek')).toBe('DEEPSEEK_API_KEY')
    expect(resolveProviderKeyEnv('my-remote.v2')).toBe('EUREKA_PKEY_MY_REMOTE_V2')
  })

  it('resolveProkaryonProviderKeysPath：env override 优先；否则 <tmp>/eureka-provider-keys-<tag>.json', () => {
    expect(
      resolveProkaryonProviderKeysPath({ EUREKA_PROVIDER_KEYS_PATH: ' /x/keys.json ' }, () => '/tmp')
    ).toBe('/x/keys.json')
    expect(resolveProkaryonProviderKeysPath({ EUREKA_INSTANCE_TAG: 'dev-default' }, () => '/tmp')).toBe(
      path.join('/tmp', 'eureka-provider-keys-dev-default.json')
    )
    expect(resolveProkaryonProviderKeysPath({}, () => '/tmp')).toBe(
      path.join('/tmp', 'eureka-provider-keys-default.json')
    )
  })
})

describe('mergeProviderIntoContract', () => {
  const entry: ProkaryonProviderEntry = { base_url: 'http://127.0.0.1:11434/v1', api_key_env: 'EUREKA_LOCAL_API_KEY', models: { qwen: 'qwen' } }

  it('保留其它 provider 条目与顶层键，只增/改目标 key（原生 id）', () => {
    const contract = { version: 7, providers: { deepseek: DEEPSEEK_ENTRY, 'eureka-local': EUREKA_LOCAL_ENTRY } }
    const { contract: merged, changed } = mergeProviderIntoContract(contract, 'my-local-vllm', entry)

    expect(changed).toBe(true)
    expect(merged.version).toBe(7)
    expect((merged.providers as Record<string, unknown>).deepseek).toEqual(DEEPSEEK_ENTRY)
    expect((merged.providers as Record<string, unknown>)['eureka-local']).toEqual(EUREKA_LOCAL_ENTRY)
    expect((merged.providers as Record<string, unknown>)['my-local-vllm']).toEqual(entry)
    expect((merged.providers as Record<string, unknown>)['Cherry-my-local-vllm']).toBeUndefined()
    // 原契约对象不被就地修改（逐字保留）
    expect(contract.providers.deepseek).toEqual(DEEPSEEK_ENTRY)
    expect((contract.providers as Record<string, unknown>)['my-local-vllm']).toBeUndefined()
  })

  it('清理：原生名存在时移除重复的 Cherry-<x> 条目（deepseek / eureka-local），无 Cherry- key', () => {
    const contract = {
      providers: {
        deepseek: DEEPSEEK_ENTRY,
        'Cherry-deepseek': CHERRY_DEEPSEEK_ENTRY,
        'eureka-local': EUREKA_LOCAL_ENTRY,
        'Cherry-eureka-local': EUREKA_LOCAL_ENTRY
      }
    }
    const updatedDeepseek = { ...DEEPSEEK_ENTRY, base_url: 'https://api.deepseek.com/v2' }
    const { contract: merged, changed } = mergeProviderIntoContract(contract, 'deepseek', updatedDeepseek)

    expect(changed).toBe(true)
    const providers = merged.providers as Record<string, unknown>
    expect(providers.deepseek).toEqual(updatedDeepseek)
    expect(providers['eureka-local']).toEqual(EUREKA_LOCAL_ENTRY)
    expect(providers['Cherry-deepseek']).toBeUndefined()
    expect(providers['Cherry-eureka-local']).toBeUndefined()
    expect(Object.keys(providers).some((k) => k.startsWith('Cherry-'))).toBe(false)
    // 原契约对象不被就地修改
    expect(contract.providers['Cherry-deepseek']).toEqual(CHERRY_DEEPSEEK_ENTRY)
    expect(contract.providers['Cherry-eureka-local']).toEqual(EUREKA_LOCAL_ENTRY)
  })

  it('目标 key 稳定序列化后未变 → changed=false', () => {
    const contract = { providers: { 'my-local-vllm': { models: { qwen: 'qwen' }, api_key_env: 'EUREKA_LOCAL_API_KEY', base_url: 'http://127.0.0.1:11434/v1' } } }
    const { changed } = mergeProviderIntoContract(contract, 'my-local-vllm', entry)
    expect(changed).toBe(false)
  })
})

// 搜索 Key 同步（1.0.0-e 实机修复）：官方 DeepSeek provider（含非当前会话模型 provider /
// 自定义 id + 官方 host）并入核契约 + key overlay；非官方兼容服务不匹配。
describe('isDeepSeekSearchProvider', () => {
  it('id deepseek（大小写不敏感）/ api.deepseek.com / 自定义 id+deepseek host → 匹配', () => {
    expect(isDeepSeekSearchProvider({ id: 'deepseek', apiHost: 'https://api.deepseek.com/v1' })).toBe(true)
    expect(isDeepSeekSearchProvider({ id: 'DeepSeek', apiHost: 'https://api.deepseek.com/v1' })).toBe(true)
    expect(isDeepSeekSearchProvider({ id: 'custom', apiHost: 'https://api.deepseek.com/v1' })).toBe(true)
    expect(isDeepSeekSearchProvider({ id: 'custom2', apiHost: 'https://search.deepseek.com/v1' })).toBe(true)
    expect(isDeepSeekSearchProvider({ id: 'deepseek', apiHost: 'https://api.deepseek.com' })).toBe(true)
  })

  it('非官方 DeepSeek 兼容服务 / 非 deepseek host → 不匹配', () => {
    expect(isDeepSeekSearchProvider({ id: 'minimax', apiHost: 'https://api.minimaxi.com/v1' })).toBe(false)
    expect(isDeepSeekSearchProvider({ id: 'minimax', apiHost: 'https://api.minimax.cn/v1' })).toBe(false)
    expect(isDeepSeekSearchProvider({ id: 'opencode-go', apiHost: 'https://opencode.ai/zen/go/v1' })).toBe(false)
    expect(isDeepSeekSearchProvider({ id: 'notdeepseek.example.com', apiHost: 'https://notdeepseek.example.com/v1' })).toBe(false)
    expect(isDeepSeekSearchProvider({ id: 'proxy', apiHost: 'https://deepseek.com.evil.example/v1' })).toBe(false)
    expect(isDeepSeekSearchProvider({ id: '', apiHost: 'not a url' })).toBe(false)
  })
})

describe('syncProkaryonSearchProviderKeys', () => {
  const SEARCH_KEYS_PATH = '/tmp/eureka/search-provider-keys.json'
  const searchEnv = {
    EUREKA_PROVIDER_CONTRACT: CONTRACT_PATH,
    EUREKA_PROVIDER_KEYS_PATH: SEARCH_KEYS_PATH
  }

  it('多 DeepSeek provider（原生 id + 自定义 id/官方 host）→ 契约 + keys 同时含 DEEPSEEK_API_KEY 与 EUREKA_PKEY_CUSTOM；非官方不匹配；幂等；不泄漏 key', () => {
    const io = memoryIO({ [CONTRACT_PATH]: JSON.stringify({ providers: {} }) })
    const log = { warn: vi.fn() }
    const deepSecret = 'sk-REDACTED'
    const customSecret = 'sk-REDACTED'
    const otherSecret = 'sk-REDACTED'
    const providers = [
      makeProvider({
        id: 'deepseek',
        apiHost: 'https://api.deepseek.com/v1',
        apiKey: deepSecret,
        models: [{ id: 'deepseek-flash' }]
      }),
      makeProvider({
        id: 'custom',
        apiHost: 'https://api.deepseek.com/v1',
        apiKey: customSecret,
        models: [{ id: 'ds-chat-1' }]
      }),
      makeProvider({
        id: 'opencode-go',
        apiHost: 'https://opencode.ai/zen/go/v1',
        apiKey: otherSecret,
        models: [{ id: 'deepseek-v4.1-flash' }]
      }),
      makeProvider({
        id: 'minimax',
        apiHost: 'https://api.minimaxi.com/v1',
        apiKey: otherSecret,
        models: [{ id: 'MiniMax-M4' }]
      })
    ]

    const opts = { env: searchEnv, io, log }
    const r1 = syncProkaryonSearchProviderKeys(providers, opts)
    expect(r1.ok).toBe(true)
    expect(r1.changed).toBe(true)
    expect(r1.matchedProviderIds).toEqual(['deepseek', 'custom'])
    expect(r1.syncedProviderIds).toEqual(['deepseek', 'custom'])
    expect(r1.skippedProviderIds).toEqual([])
    expect(r1.errors).toEqual([])
    expect(JSON.stringify(r1)).not.toContain(deepSecret)
    expect(JSON.stringify(r1)).not.toContain(customSecret)
    expect(JSON.stringify(log.warn.mock.calls)).not.toContain(deepSecret)
    expect(JSON.stringify(log.warn.mock.calls)).not.toContain(customSecret)

    const keys = JSON.parse(io.files.get(SEARCH_KEYS_PATH) as string)
    expect(keys).toEqual({
      DEEPSEEK_API_KEY: deepSecret,
      EUREKA_PKEY_CUSTOM: customSecret
    })
    const contract = JSON.parse(io.files.get(CONTRACT_PATH) as string)
    expect(contract.providers.deepseek).toMatchObject({
      base_url: 'https://api.deepseek.com/v1',
      api_key_env: 'DEEPSEEK_API_KEY'
    })
    expect(contract.providers.custom).toMatchObject({
      base_url: 'https://api.deepseek.com/v1',
      api_key_env: 'EUREKA_PKEY_CUSTOM'
    })
    expect(contract.providers['opencode-go']).toBeUndefined()
    expect(contract.providers.minimax).toBeUndefined()
    expect(io.files.get(CONTRACT_PATH)).not.toContain(deepSecret)
    expect(io.files.get(CONTRACT_PATH)).not.toContain(customSecret)
    expect([...io.files.keys()].some((p) => p.endsWith('.tmp'))).toBe(false)

    const writesAfterFirst = io.writes.length
    const r2 = syncProkaryonSearchProviderKeys(providers, opts)
    expect(r2.ok).toBe(true)
    expect(r2.changed).toBe(false)
    expect(io.writes.length).toBe(writesAfterFirst)
  })

  it('无 key / 无效 URL 跳过；仅非官方 provider → matched 空、不写盘、ok', () => {
    const io = memoryIO({ [CONTRACT_PATH]: JSON.stringify({ providers: {} }) })
    const log = { warn: vi.fn() }
    const opts = { env: searchEnv, io, log }

    const r1 = syncProkaryonSearchProviderKeys(
      [
        makeProvider({ id: 'deepseek', apiHost: 'https://api.deepseek.com/v1', apiKey: '' }),
        makeProvider({ id: 'deepseek', apiHost: 'not a url', apiKey: 'sk-x' }),
        makeProvider({ id: 'custom', apiHost: 'https://api.deepseek.com/v1', apiKey: '' })
      ],
      opts
    )
    expect(r1.ok).toBe(true)
    expect(r1.changed).toBe(false)
    expect(r1.matchedProviderIds).toEqual(['deepseek', 'deepseek', 'custom'])
    expect(r1.syncedProviderIds).toEqual([])
    expect(r1.skippedProviderIds).toEqual(['deepseek', 'deepseek', 'custom'])
    expect(io.writes).toHaveLength(0)

    const r2 = syncProkaryonSearchProviderKeys(
      [makeProvider({ id: 'opencode-go', apiHost: 'https://opencode.ai/zen/go/v1', apiKey: 'k' })],
      opts
    )
    expect(r2.ok).toBe(true)
    expect(r2.changed).toBe(false)
    expect(r2.matchedProviderIds).toEqual([])
    expect(r2.syncedProviderIds).toEqual([])
    expect(io.writes).toHaveLength(0)
  })

  it('首个 model id 作 modelId；无 model 回退 deepseek-flash', () => {
    const io = memoryIO({ [CONTRACT_PATH]: JSON.stringify({ providers: {} }) })
    const log = { warn: vi.fn() }
    const opts = { env: searchEnv, io, log }
    syncProkaryonSearchProviderKeys(
      [
        makeProvider({
          id: 'deepseek',
          apiHost: 'https://api.deepseek.com/v1',
          apiKey: 'sk-1',
          models: [{ id: 'deepseek-v4-pro' }]
        }),
        makeProvider({
          id: 'custom',
          apiHost: 'https://api.deepseek.com/v1',
          apiKey: 'sk-2',
          models: []
        })
      ],
      opts
    )
    const contract = JSON.parse(io.files.get(CONTRACT_PATH) as string)
    expect(contract.providers.deepseek.models['deepseek-v4-pro']).toBe('deepseek-v4-pro')
    expect(contract.providers.custom.models['deepseek-flash']).toBe('deepseek-flash')
  })
})

describe('syncProkaryonProviderContract', () => {
  it('本地 keyless provider → 写入契约，保留既有条目；连续两次第二次 changed=false 且不写盘', () => {
    const io = memoryIO({ [CONTRACT_PATH]: initialContract() })
    const opts = { env: { EUREKA_PROVIDER_CONTRACT: CONTRACT_PATH }, io }

    const r1 = syncProkaryonProviderContract(makeProvider(), 'qwen2.5', opts)
    expect(r1.ok).toBe(true)
    expect(r1.changed).toBe(true)

    const written = JSON.parse(io.files.get(CONTRACT_PATH) as string)
    expect(written.providers.deepseek).toEqual(DEEPSEEK_ENTRY)
    expect(written.providers['Cherry-deepseek']).toBeUndefined()
    expect(written.providers['eureka-local']).toEqual(EUREKA_LOCAL_ENTRY)
    expect(written.providers['my-local-vllm']).toEqual({
      base_url: 'http://127.0.0.1:11434/v1',
      api_key_env: 'EUREKA_LOCAL_API_KEY',
      models: { 'qwen2.5': 'qwen2.5' },
      api: 'chat'
    })
    expect(written.providers['Cherry-my-local-vllm']).toBeUndefined()
    // 初始含 deepseek 原生条目 ⇒ 清理后不残留任何 Cherry- key
    expect(Object.keys(written.providers).some((k) => k.startsWith('Cherry-'))).toBe(false)

    const writesAfterFirst = io.writes.length
    const r2 = syncProkaryonProviderContract(makeProvider(), 'qwen2.5', opts)
    expect(r2.ok).toBe(true)
    expect(r2.changed).toBe(false)
    expect(io.writes.length).toBe(writesAfterFirst) // 无谓写盘不触发（避免核热重载）
  })

  it('eureka-local → 跳过，契约不变', () => {
    const io = memoryIO({ [CONTRACT_PATH]: initialContract() })
    const r = syncProkaryonProviderContract(makeProvider({ id: 'eureka-local' }), 'qwen', {
      env: { EUREKA_PROVIDER_CONTRACT: CONTRACT_PATH },
      io
    })
    expect(r.skippedReason).toBe('bundled_local_kept_placeholder')
    expect(io.writes).toHaveLength(0)
  })

  it('原子写：tmp 落盘 → rename 覆盖，无 .tmp 残留；写出的契约不含 apiKey/secret 明文', () => {
    const io = memoryIO({ [CONTRACT_PATH]: JSON.stringify({ providers: {} }) })
    const provider = makeProvider({ apiKey: 'sk-REDACTED' })

    const r = syncProkaryonProviderContract(provider, 'qwen2.5', {
      env: { EUREKA_PROVIDER_CONTRACT: CONTRACT_PATH },
      io
    })
    expect(r.ok).toBe(true)

    // 原子写：先写 tmp，再 rename 覆盖，最终无 tmp 残留
    expect(io.renameCalls).toHaveLength(1)
    expect(io.renameCalls[0][1]).toBe(CONTRACT_PATH)
    expect([...io.files.keys()].some((k) => k.endsWith('.tmp'))).toBe(false)

    const content = io.files.get(CONTRACT_PATH) as string
    expect(content).not.toContain('sk-REDACTED')
    expect(content).not.toMatch(/"apiKey"/)
  })

  it('坏 JSON → 视为 {providers:{}} 并写入（不抛）', () => {
    const io = memoryIO({ [CONTRACT_PATH]: '{ not valid json' })
    const r = syncProkaryonProviderContract(makeProvider(), 'qwen2.5', {
      env: { EUREKA_PROVIDER_CONTRACT: CONTRACT_PATH },
      io
    })
    expect(r.ok).toBe(true)
    const written = JSON.parse(io.files.get(CONTRACT_PATH) as string)
    expect(written.providers['my-local-vllm']).toBeTruthy()
  })

  it('EUREKA_PROVIDER_CONTRACT 缺失 → skippedReason=contract_path_missing，不抛、不读盘', () => {
    const io = memoryIO()
    let threw = false
    let r
    try {
      r = syncProkaryonProviderContract(makeProvider(), 'qwen2.5', { env: {}, io })
    } catch {
      threw = true
    }
    expect(threw).toBe(false)
    expect(r?.skippedReason).toBe('contract_path_missing')
    expect(io.writes).toHaveLength(0)
  })

  it('写盘抛错 → {ok:false,error}，绝不抛出阻断 invoke', () => {
    const io = memoryIO({ [CONTRACT_PATH]: JSON.stringify({ providers: {} }) })
    io.writeFileSync = () => {
      throw new Error('disk full')
    }
    let threw = false
    let r
    try {
      r = syncProkaryonProviderContract(makeProvider(), 'qwen2.5', {
        env: { EUREKA_PROVIDER_CONTRACT: CONTRACT_PATH },
        io
      })
    } catch {
      threw = true
    }
    expect(threw).toBe(false)
    expect(r?.ok).toBe(false)
    expect(r?.error).toContain('disk full')
  })
})

describe('syncProkaryonProviderKeys', () => {
  const KEYS_PATH = '/tmp/eureka/provider-keys.json'
  const keysEnv = { EUREKA_PROVIDER_KEYS_PATH: KEYS_PATH }

  const remote = (over: Partial<ProviderLike> = {}) =>
    makeProvider({ id: 'remote', apiHost: 'https://api.x.com/v1', apiKey: 'sk-secret-1', ...over })

  it('远端带 key → 原子写入覆盖文件；不写契约；无 key 明文泄漏到日志', () => {
    const io = memoryIO()
    const log = { warn: vi.fn() }
    const r = syncProkaryonProviderKeys(remote(), 'm', { env: keysEnv, io, log })

    expect(r.ok).toBe(true)
    expect(r.changed).toBe(true)
    expect(JSON.parse(io.files.get(KEYS_PATH) as string)).toEqual({ EUREKA_PKEY_REMOTE: 'sk-secret-1' })
    expect(io.renameCalls).toHaveLength(1)
    expect(io.renameCalls[0][1]).toBe(KEYS_PATH)
    expect([...io.files.keys()].some((p) => p.endsWith('.tmp'))).toBe(false)
    expect(JSON.stringify(r)).not.toContain('sk-secret-1')
    expect(JSON.stringify(log.warn.mock.calls)).not.toContain('sk-secret-1')
  })

  it('幂等：同 key 第二次 changed=false 且不写盘；改 key 第二次写入新值', () => {
    const io = memoryIO()
    const opts = { env: keysEnv, io }
    const r1 = syncProkaryonProviderKeys(remote(), 'm', opts)
    expect(r1.changed).toBe(true)
    const writesAfterFirst = io.writes.length

    const r2 = syncProkaryonProviderKeys(remote(), 'm', opts)
    expect(r2.ok).toBe(true)
    expect(r2.changed).toBe(false)
    expect(io.writes.length).toBe(writesAfterFirst)

    const r3 = syncProkaryonProviderKeys(remote({ apiKey: 'sk-secret-2' }), 'm', opts)
    expect(r3.changed).toBe(true)
    expect(JSON.parse(io.files.get(KEYS_PATH) as string)).toEqual({ EUREKA_PKEY_REMOTE: 'sk-secret-2' })
  })

  it('deepseek → DEEPSEEK_API_KEY', () => {
    const io = memoryIO()
    const r = syncProkaryonProviderKeys(
      makeProvider({ id: 'deepseek', apiHost: 'https://api.deepseek.com/v1', apiKey: 'sk-deep' }),
      'deepseek-flash',
      { env: keysEnv, io }
    )
    expect(r.ok).toBe(true)
    expect(JSON.parse(io.files.get(KEYS_PATH) as string)).toEqual({ DEEPSEEK_API_KEY: 'sk-deep' })
  })

  it('本地 / keyless → 不写 key；删除该 provider 的 stale 项（不碰 dummy）', () => {
    const io = memoryIO({
      [KEYS_PATH]: JSON.stringify({ EUREKA_PKEY_LOCAL: 'stale', DEEPSEEK_API_KEY: 'keep' })
    })
    const r = syncProkaryonProviderKeys(
      makeProvider({ id: 'local', apiHost: 'http://127.0.0.1:11434/v1', apiKey: '' }),
      'qwen',
      { env: keysEnv, io }
    )
    expect(r.ok).toBe(true)
    expect(JSON.parse(io.files.get(KEYS_PATH) as string)).toEqual({ DEEPSEEK_API_KEY: 'keep' })
  })

  it('坏 JSON → 视为 {} 起写（不抛）', () => {
    const io = memoryIO({ [KEYS_PATH]: '{ not json' })
    const r = syncProkaryonProviderKeys(remote(), 'm', { env: keysEnv, io })
    expect(r.ok).toBe(true)
    expect(JSON.parse(io.files.get(KEYS_PATH) as string)).toEqual({ EUREKA_PKEY_REMOTE: 'sk-secret-1' })
  })

  it('写盘抛错 → {ok:false,error}，绝不抛出', () => {
    const io = memoryIO()
    io.writeFileSync = () => {
      throw new Error('disk full')
    }
    let threw = false
    let r
    try {
      r = syncProkaryonProviderKeys(remote(), 'm', { env: keysEnv, io })
    } catch {
      threw = true
    }
    expect(threw).toBe(false)
    expect(r?.ok).toBe(false)
    expect(r?.error).toContain('disk full')
  })

  it('eureka-local → 跳过，不读写 key 文件', () => {
    const io = memoryIO()
    const r = syncProkaryonProviderKeys(makeProvider({ id: 'eureka-local' }), 'qwen', { env: keysEnv, io })
    expect(r.skippedReason).toBe('bundled_local_kept_placeholder')
    expect(io.writes).toHaveLength(0)
  })
})

// 上下文用量展示（2026-12-09）：分母 limit.context 的「合并保留」与「只读投影」。
// 红先证：本段先于实现落地（新导出缺失 → RED），实现后 GREEN。
describe('mergeProviderIntoContract —— 保留模型 limit.context（人类补齐后不被同步冲掉）', () => {
  const limitContract = () => ({
    providers: {
      deepseek: {
        base_url: 'https://api.deepseek.com/v1',
        api_key_env: 'DEEPSEEK_API_KEY',
        models: {
          'deepseek-flash': { model: 'deepseek-flash', limit: { context: 128000 } },
          'deepseek-v4-flash': 'deepseek-flash'
        }
      }
    }
  })

  it('新值为字符串但旧契约同 ref 为对象含合法 context → 合并为对象并保留 context，changed=false', () => {
    const entry: ProkaryonProviderEntry = {
      base_url: 'https://api.deepseek.com/v1',
      api_key_env: 'DEEPSEEK_API_KEY',
      models: { 'deepseek-flash': 'deepseek-flash', 'deepseek-v4-flash': 'deepseek-flash' }
    }
    const { contract: merged, changed } = mergeProviderIntoContract(limitContract(), 'deepseek', entry)
    const models = ((merged.providers as Record<string, any>).deepseek as any).models
    expect(models['deepseek-flash']).toEqual({ model: 'deepseek-flash', limit: { context: 128000 } })
    // 旧为字符串（无限额）→ 仍为字符串，不编造 limit
    expect(models['deepseek-v4-flash']).toBe('deepseek-flash')
    expect(changed).toBe(false)
  })

  it('旧 context 非法（0 / 负数 / 非整数 / 非数字）→ 不保留，保持字符串（不伪造）', () => {
    for (const bad of [0, -1, 1.5, 'abc', true]) {
      const contract = {
        providers: {
          deepseek: {
            base_url: 'https://api.deepseek.com/v1',
            api_key_env: 'DEEPSEEK_API_KEY',
            models: { 'deepseek-flash': { model: 'deepseek-flash', limit: { context: bad } } }
          }
        }
      }
      const entry: ProkaryonProviderEntry = {
        base_url: 'https://api.deepseek.com/v1',
        api_key_env: 'DEEPSEEK_API_KEY',
        models: { 'deepseek-flash': 'deepseek-flash' }
      }
      const { contract: merged } = mergeProviderIntoContract(contract, 'deepseek', entry)
      const models = ((merged.providers as Record<string, any>).deepseek as any).models
      expect(models['deepseek-flash']).toBe('deepseek-flash')
    }
  })
})

describe('readProkaryonProviderLimits —— 只读分母投影', () => {
  it('对象含合法 int>0 context → 数值；字符串 / 无 limit / 非法 → null', () => {
    const contract = {
      providers: {
        deepseek: {
          models: {
            'deepseek-flash': { model: 'deepseek-flash', limit: { context: 128000 } },
            'deepseek-v4-flash': 'deepseek-flash',
            noLimit: { model: 'x' },
            badLimit: { model: 'y', limit: { context: 'abc' } }
          }
        },
        qwen: { models: { 'qwen2.5-0.5b-instruct-q3_k_m': { model: 'q', limit: { context: 32768 } } } }
      }
    }
    const result = readProkaryonProviderLimits(contract)
    expect(result.models['deepseek-flash']).toEqual({ context: 128000 })
    expect(result.models['qwen2.5-0.5b-instruct-q3_k_m']).toEqual({ context: 32768 })
    expect(result.models['deepseek-v4-flash']).toEqual({ context: null })
    expect(result.models.noLimit).toEqual({ context: null })
    expect(result.models.badLimit).toEqual({ context: null })
    // 2026-12-11 复合键（additive，向后兼容）：provider:model 与裸 model 键并存。
    expect(result.models['deepseek:deepseek-flash']).toEqual({ context: 128000 })
    expect(result.models['qwen:qwen2.5-0.5b-instruct-q3_k_m']).toEqual({ context: 32768 })
  })

  it('空/畸形 contract → 空 models（不抛）', () => {
    expect(readProkaryonProviderLimits(null).models).toEqual({})
    expect(readProkaryonProviderLimits({}).models).toEqual({})
    expect(readProkaryonProviderLimits({ providers: 'oops' }).models).toEqual({})
  })
})

describe('readEffectiveProviderLimits —— 从生效契约文件读取分母', () => {
  it('EUREKA_PROVIDER_CONTRACT 缺失 → 空表 + asOf（不抛）', () => {
    const io = memoryIO()
    const r = readEffectiveProviderLimits({}, io)
    expect(r.models).toEqual({})
    expect(typeof r.asOf).toBe('number')
    expect(io.writes).toHaveLength(0)
  })

  it('有效契约文件 → 投影（含 qwen 32768，deepseek 字符串 → null）', () => {
    const text = JSON.stringify({
      providers: {
        deepseek: { models: { 'deepseek-flash': 'deepseek-flash' } },
        qwen: { models: { 'qwen2.5-0.5b-instruct-q3_k_m': { model: 'q', limit: { context: 32768 } } } }
      }
    })
    const io = memoryIO({ [CONTRACT_PATH]: text })
    const r = readEffectiveProviderLimits({ EUREKA_PROVIDER_CONTRACT: CONTRACT_PATH }, io)
    expect(r.models['qwen2.5-0.5b-instruct-q3_k_m']).toEqual({ context: 32768 })
    expect(r.models['deepseek-flash']).toEqual({ context: null })
    expect(typeof r.asOf).toBe('number')
  })

  it('坏 JSON / 文件不可读 → 空表（不抛、不 500）', () => {
    const io = memoryIO({ [CONTRACT_PATH]: '{ not json' })
    const r = readEffectiveProviderLimits({ EUREKA_PROVIDER_CONTRACT: CONTRACT_PATH }, io)
    expect(r.models).toEqual({})

    const io2 = memoryIO()
    const r2 = readEffectiveProviderLimits({ EUREKA_PROVIDER_CONTRACT: '/missing/contract.json' }, io2)
    expect(r2.models).toEqual({})
  })
})

// 上下文窗口 GUI 设置（2026-12-09）：逐模型 context 并入 build，explicitLimitRefs 清除/保留语义。
// 红先证：本段先于实现落地（新导出 / 新行为缺失 → RED），实现后 GREEN。
describe('buildProkaryonProviderEntry —— 逐模型 context 并入 limit', () => {
  it('provider.models 带合法 context → 对象形 {model, limit:{context}}', () => {
    const r = buildProkaryonProviderEntry(
      { id: 'p', apiHost: 'http://127.0.0.1:1/v1', models: [{ id: 'm1', context: 128000 }] },
      'm1'
    )
    expect(r.entry?.models['m1']).toEqual({ model: 'm1', limit: { context: 128000 } })
  })

  it('无 context → 字符串（向后兼容）', () => {
    const r = buildProkaryonProviderEntry({ id: 'p', apiHost: 'http://127.0.0.1:1/v1', models: [{ id: 'm1' }] }, 'm1')
    expect(r.entry?.models['m1']).toBe('m1')
  })

  it('非法 context（0 / 负数 / 非整数 / NaN）→ 视未知，写字符串', () => {
    for (const bad of [0, -1, 1.5, NaN]) {
      const r = buildProkaryonProviderEntry(
        { id: 'p', apiHost: 'http://127.0.0.1:1/v1', models: [{ id: 'm1', context: bad as any }] },
        'm1'
      )
      expect(r.entry?.models['m1']).toBe('m1')
    }
  })
})

describe('mergeProviderIntoContract —— explicitLimitRefs 清除 / 保留语义', () => {
  const base = () => ({
    providers: {
      p: {
        base_url: 'http://x/v1',
        api_key_env: 'EUREKA_LOCAL_API_KEY',
        models: {
          target: { model: 'target', limit: { context: 111 } },
          other: { model: 'other', limit: { context: 222 } }
        }
      }
    }
  })

  it('显式 ref 且本次为字符串（清除）→ 该 ref 移除 limit；非显式 ref 保留旧 limit', () => {
    const entry: ProkaryonProviderEntry = {
      base_url: 'http://x/v1',
      api_key_env: 'EUREKA_LOCAL_API_KEY',
      models: { target: 'target', other: 'other' }
    }
    const { contract: merged } = mergeProviderIntoContract(base(), 'p', entry, new Set(['target']))
    const models = (merged.providers as Record<string, any>).p.models
    expect(models.target).toBe('target')
    expect(models.other).toEqual({ model: 'other', limit: { context: 222 } })
  })

  it('非显式 ref 保留既有限额（不被字符串入参冲掉）', () => {
    const entry: ProkaryonProviderEntry = {
      base_url: 'http://x/v1',
      api_key_env: 'EUREKA_LOCAL_API_KEY',
      models: { target: 'target', other: 'other' }
    }
    const { contract: merged } = mergeProviderIntoContract(base(), 'p', entry)
    const models = (merged.providers as Record<string, any>).p.models
    expect(models.target).toEqual({ model: 'target', limit: { context: 111 } })
    expect(models.other).toEqual({ model: 'other', limit: { context: 222 } })
  })

  it('显式 ref 给新值 → 覆盖为新 limit；其余保留', () => {
    const entry: ProkaryonProviderEntry = {
      base_url: 'http://x/v1',
      api_key_env: 'EUREKA_LOCAL_API_KEY',
      models: { target: { model: 'target', limit: { context: 999 } }, other: 'other' }
    }
    const { contract: merged } = mergeProviderIntoContract(base(), 'p', entry, new Set(['target']))
    const models = (merged.providers as Record<string, any>).p.models
    expect(models.target).toEqual({ model: 'target', limit: { context: 999 } })
    expect(models.other).toEqual({ model: 'other', limit: { context: 222 } })
  })
})

describe('syncModelContextLimit —— 端到端写回契约', () => {
  const seed = () =>
    JSON.stringify({
      providers: {
        p: {
          base_url: 'http://x/v1',
          api_key_env: 'EUREKA_LOCAL_API_KEY',
          models: {
            target: { model: 'target', limit: { context: 111 } },
            other: { model: 'other', limit: { context: 222 } }
          }
        }
      }
    })

  it('写入目标 context，保留其它 ref 既有限额', () => {
    const io = memoryIO({ [CONTRACT_PATH]: seed() })
    const r = syncModelContextLimit(
      { id: 'p', apiHost: 'http://x/v1', models: [{ id: 'target' }, { id: 'other' }] },
      'target',
      64000,
      { env: { EUREKA_PROVIDER_CONTRACT: CONTRACT_PATH }, io }
    )
    expect(r.ok).toBe(true)
    const written = JSON.parse(io.files.get(CONTRACT_PATH) as string)
    expect(written.providers.p.models.target).toEqual({ model: 'target', limit: { context: 64000 } })
    expect(written.providers.p.models.other).toEqual({ model: 'other', limit: { context: 222 } })
  })

  it('context=null → 清除目标 limit（回字符串），其它保留', () => {
    const io = memoryIO({ [CONTRACT_PATH]: seed() })
    const r = syncModelContextLimit(
      { id: 'p', apiHost: 'http://x/v1', models: [{ id: 'target' }, { id: 'other' }] },
      'target',
      null,
      { env: { EUREKA_PROVIDER_CONTRACT: CONTRACT_PATH }, io }
    )
    expect(r.ok).toBe(true)
    const written = JSON.parse(io.files.get(CONTRACT_PATH) as string)
    expect(written.providers.p.models.target).toBe('target')
    expect(written.providers.p.models.other).toEqual({ model: 'other', limit: { context: 222 } })
  })
})

// 内置 opencode / opencode-go provider 契约映射（2026-12-15）：原生 id、apiHost 原样 base_url、
// 专属 EUREKA_PKEY_* env、api=chat、models 映射，且 entry/返回值/日志不含密钥明文。
describe('opencode / opencode-go 内置 provider 契约映射', () => {
  const cases = [
    {
      id: 'opencode',
      apiHost: 'https://opencode.ai/zen/v1',
      keyEnv: 'EUREKA_PKEY_OPENCODE'
    },
    {
      id: 'opencode-go',
      apiHost: 'https://opencode.ai/zen/go/v1',
      keyEnv: 'EUREKA_PKEY_OPENCODE_GO'
    }
  ]

  for (const c of cases) {
    it(`${c.id} → providerKey 原生 id / base_url / ${c.keyEnv} / api=chat / models 映射 / entry 不含密钥`, () => {
      const secret = `sk-${c.id}-secret-sentinel`
      const provider = makeProvider({
        id: c.id,
        type: 'openai',
        apiHost: c.apiHost,
        apiKey: secret,
        models: [{ id: 'deepseek-v4.1-flash' }]
      })
      const result = buildProkaryonProviderEntry(provider, 'deepseek-v4.1-flash')

      expect(result.providerKey).toBe(c.id)
      expect(result.skippedReason).toBeUndefined()
      expect(result.entry?.base_url).toBe(c.apiHost)
      expect(result.entry?.api_key_env).toBe(c.keyEnv)
      expect(result.entry?.api_key_env).toBe(resolveProviderKeyEnv(c.id))
      expect(result.entry?.api).toBe('chat')
      expect(result.entry?.models).toEqual({ 'deepseek-v4.1-flash': 'deepseek-v4.1-flash' })
      const entryJson = JSON.stringify(result)
      expect(entryJson).not.toContain(secret)
      expect(entryJson).not.toMatch(/"apiKey"/)
    })
  }

  it('syncProkaryonProviderKeys(opencode-go) → 写 EUREKA_PKEY_OPENCODE_GO，返回值/日志不含 key 明文', () => {
    const secret = 'sk-REDACTED'
    const keysPath = '/tmp/eureka/provider-keys-opencode-go.json'
    const io = memoryIO()
    const log = { warn: vi.fn() }
    const provider = makeProvider({
      id: 'opencode-go',
      type: 'openai',
      apiHost: 'https://opencode.ai/zen/go/v1',
      apiKey: secret,
      models: [{ id: 'deepseek-v4.1-flash' }]
    })

    const r = syncProkaryonProviderKeys(provider, 'deepseek-v4.1-flash', {
      env: { EUREKA_PROVIDER_KEYS_PATH: keysPath },
      io,
      log
    })

    expect(r.ok).toBe(true)
    expect(r.changed).toBe(true)
    expect(JSON.parse(io.files.get(keysPath) as string)).toEqual({
      EUREKA_PKEY_OPENCODE_GO: secret
    })
    expect(io.renameCalls).toHaveLength(1)
    expect(io.renameCalls[0][1]).toBe(keysPath)
    expect([...io.files.keys()].some((p) => p.endsWith('.tmp'))).toBe(false)
    expect(JSON.stringify(r)).not.toContain(secret)
    expect(JSON.stringify(log.warn.mock.calls)).not.toContain(secret)
  })
})

// 自定义请求头透传（2026-12-16，变更档 20261216_模块0_Eureka内核自定义请求头透传.md）：
// provider.extra_headers → 规范化 entry.headers → provider_contract.json providers.<name>.headers，
// 清空后合并删除旧 headers。红先证：本段先于实现落地，首次运行应为 RED。
describe('provider 自定义请求头 —— extra_headers 规范化与契约透传', () => {
  const okProvider = (extra_headers: unknown) =>
    makeProvider({ id: 'hdr', apiHost: 'http://127.0.0.1:11434/v1', extra_headers })

  it('string→string 写入 entry.headers；缺省 / 空对象 / 全被过滤 → 不写 headers 字段', () => {
    const r = buildProkaryonProviderEntry(okProvider({ 'X-Custom': 'value-1', 'X-Api-Key': 'k-1' }), 'm')
    expect(r.entry?.headers).toEqual({ 'X-Custom': 'value-1', 'X-Api-Key': 'k-1' })

    const missing = buildProkaryonProviderEntry(okProvider(undefined), 'm')
    expect('headers' in (missing.entry as Record<string, unknown>)).toBe(false)

    const empty = buildProkaryonProviderEntry(okProvider({}), 'm')
    expect('headers' in (empty.entry as Record<string, unknown>)).toBe(false)

    const allFiltered = buildProkaryonProviderEntry(okProvider({ Authorization: 'Bearer x' }), 'm')
    expect('headers' in (allFiltered.entry as Record<string, unknown>)).toBe(false)
  })

  it('保留/禁止头大小写不敏感全部过滤；允许头保留原值（不 trim、不改名）', () => {
    const r = buildProkaryonProviderEntry(
      okProvider({
        Authorization: 'Bearer a',
        'proxy-authorization': 'Basic b',
        Host: 'evil.example',
        'CONTENT-LENGTH': '10',
        'Content-Type': 'text/plain',
        'Transfer-Encoding': 'chunked',
        Connection: 'close',
        Upgrade: 'h2c',
        TE: 'trailers',
        Trailer: 'X-Foo',
        'User-Agent': '  my-ua  ',
        'X-Opencode-Session': 'ses-1',
        'X-Custom': ' raw value '
      }),
      'm'
    )
    expect(r.entry?.headers).toEqual({
      'User-Agent': '  my-ua  ',
      'X-Opencode-Session': 'ses-1',
      'X-Custom': ' raw value '
    })
  })

  it('非法名 / 非法值 / 非 string 值 / extra_headers 非 plain object 全部丢弃', () => {
    const r = buildProkaryonProviderEntry(
      okProvider({
        'bad name': 'v',
        'bad:name': 'v',
        'X-Bad\n': 'v',
        '中文头': 'v',
        'empty-name-ok': 'v',
        'X-Cr': 'a\rb',
        'X-Lf': 'a\nb',
        'X-Nul': 'a\0b',
        'X-Num': 123,
        'X-Null': null,
        'X-Obj': { nested: 'v' },
        'X-Bool': true,
        'X-Arr': ['v'],
        'X-Good': 'ok'
      }),
      'm'
    )
    expect(r.entry?.headers).toEqual({ 'empty-name-ok': 'v', 'X-Good': 'ok' })

    for (const bad of [null, [], ['X-A', 'v'], 'X-A: v', 42, true]) {
      const res = buildProkaryonProviderEntry(okProvider(bad), 'm')
      expect('headers' in (res.entry as Record<string, unknown>)).toBe(false)
    }
  })

  it('mergeProviderIntoContract：entry 带非空 headers 覆盖旧 headers', () => {
    const contract = {
      providers: {
        p: {
          base_url: 'http://x/v1',
          api_key_env: 'EUREKA_LOCAL_API_KEY',
          headers: { 'X-Old': 'old' },
          models: { m: 'm' }
        },
        other: { base_url: 'http://y/v1', api_key_env: 'EUREKA_LOCAL_API_KEY', models: { n: 'n' } }
      }
    }
    const entry: ProkaryonProviderEntry = {
      base_url: 'http://x/v1',
      api_key_env: 'EUREKA_LOCAL_API_KEY',
      headers: { 'X-New': 'new' },
      models: { m: 'm' }
    }
    const { contract: merged, changed } = mergeProviderIntoContract(contract, 'p', entry)
    const providers = merged.providers as Record<string, any>
    expect(changed).toBe(true)
    expect(providers.p.headers).toEqual({ 'X-New': 'new' })
    expect(providers.other).toEqual({
      base_url: 'http://y/v1',
      api_key_env: 'EUREKA_LOCAL_API_KEY',
      models: { n: 'n' }
    })
    expect(contract.providers.p.headers).toEqual({ 'X-Old': 'old' })
  })

  it('mergeProviderIntoContract：entry 不带 headers 时删除 merged target 旧 headers，其它字段/清理不变', () => {
    const contract = {
      version: 3,
      providers: {
        p: {
          base_url: 'http://x/v1',
          api_key_env: 'EUREKA_LOCAL_API_KEY',
          headers: { 'X-Old': 'old' },
          variants: { low: { reasoning_effort: 'low' } },
          models: { m: 'm' }
        },
        'Cherry-p': { base_url: 'http://x/v1', api_key_env: 'EUREKA_LOCAL_API_KEY', models: { m: 'm' } }
      }
    }
    const entry: ProkaryonProviderEntry = {
      base_url: 'http://x/v1',
      api_key_env: 'EUREKA_LOCAL_API_KEY',
      models: { m: 'm' }
    }
    const { contract: merged, changed } = mergeProviderIntoContract(contract, 'p', entry)
    const providers = merged.providers as Record<string, any>
    expect(changed).toBe(true)
    expect(merged.version).toBe(3)
    expect('headers' in providers.p).toBe(false)
    expect(providers.p.variants).toEqual({ low: { reasoning_effort: 'low' } })
    expect(providers['Cherry-p']).toBeUndefined()
    expect(contract.providers.p.headers).toEqual({ 'X-Old': 'old' })
  })
})

describe('syncProkaryonProviderContract —— headers 写盘与幂等', () => {
  it('首次写契约含 headers；二次同内容幂等 changed=false 不写盘；清空后再 sync 删除旧 headers 且 changed=true', () => {
    const io = memoryIO({ [CONTRACT_PATH]: JSON.stringify({ providers: {} }) })
    const opts = { env: { EUREKA_PROVIDER_CONTRACT: CONTRACT_PATH }, io }
    const withHeaders = makeProvider({
      extra_headers: { 'X-Custom': 'v1', 'User-Agent': 'ua-1', Authorization: 'Bearer nope' }
    })

    const r1 = syncProkaryonProviderContract(withHeaders, 'qwen2.5', opts)
    expect(r1.ok).toBe(true)
    expect(r1.changed).toBe(true)
    const written1 = JSON.parse(io.files.get(CONTRACT_PATH) as string)
    expect(written1.providers['my-local-vllm'].headers).toEqual({
      'X-Custom': 'v1',
      'User-Agent': 'ua-1'
    })
    expect(JSON.stringify(written1)).not.toContain('Bearer nope')

    const writesAfterFirst = io.writes.length
    const r2 = syncProkaryonProviderContract(withHeaders, 'qwen2.5', opts)
    expect(r2.ok).toBe(true)
    expect(r2.changed).toBe(false)
    expect(io.writes.length).toBe(writesAfterFirst)

    const r3 = syncProkaryonProviderContract(makeProvider(), 'qwen2.5', opts)
    expect(r3.ok).toBe(true)
    expect(r3.changed).toBe(true)
    const written3 = JSON.parse(io.files.get(CONTRACT_PATH) as string)
    expect('headers' in written3.providers['my-local-vllm']).toBe(false)
  })
})
