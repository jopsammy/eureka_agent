/**
 * 思考档位纯映射 + 会话级持久化 + i18n key（reasoning-level-control · W3d 基础件 · R5d/R5e）。
 *
 * 纯逻辑（无 React / 无 DOM 挂载）→ 走 jsdom `renderer` project（AGENTS §4.8 例外：
 * 纯逻辑可走 jsdom；非渲染组件）。断言：统一档位 ↔ variant 字符串映射（**显式 auto → 'auto'**）、
 * `eureka:reasoningLevel:<sessionId>` key、读写容错、不可用 → 内存回退、`hasStored` 区分
 * 「从未设置」；三语 `eureka.reasoning.*` key 齐。不复制 provider 方言表。
 */
import { isReasoningModel } from '@renderer/config/models/reasoning'
import thinkingTool from '@renderer/pages/home/Inputbar/tools/thinkingTool'
import { describe, expect, it, vi } from 'vitest'

import enUS from '../../i18n/locales/en-us.json'
import zhCN from '../../i18n/locales/zh-cn.json'
import zhTW from '../../i18n/locales/zh-tw.json'
import {
  buildReasoningLevelRequest,
  hasStoredSessionReasoningLevel,
  isReasoningLevel,
  loadProviderCatalog,
  parseModelRef,
  readSessionReasoningLevel,
  REASONING_LEVELS,
  type ReasoningLevelStorage,
  reasoningLevelStorageKey,
  reasoningLevelToThinkingOption,
  reasoningLevelToVariant,
  resolveReasoningAvailability,
  resolveReasoningCapability,
  thinkingOptionToReasoningLevel,
  variantToReasoningLevel,
  writeSessionReasoningLevel
} from '../agentReasoningLevel'

// 条件测试只需 thinkingTool 的定义对象；桩掉 UI 重依赖，避免本纯逻辑测试拉起整棵渲染图谱。
vi.mock('@renderer/pages/home/Inputbar/types', () => ({
  defineTool: (tool: unknown) => tool,
  registerTool: () => undefined,
  TopicType: { Chat: 'chat', Session: 'session' }
}))
vi.mock('@renderer/pages/home/Inputbar/tools/components/ThinkingButton', () => ({
  default: () => null
}))

function memoryStorage(): ReasoningLevelStorage & { map: Map<string, string> } {
  const map = new Map<string, string>()
  return {
    map,
    getItem: (k) => (map.has(k) ? (map.get(k) as string) : null),
    setItem: (k, v) => {
      map.set(k, v)
    }
  }
}

describe('reasoningLevelToVariant', () => {
  it('显式 auto → 字面 "auto"（发送；核短路空 options 重置残留档位）', () => {
    expect(reasoningLevelToVariant('auto')).toBe('auto')
    expect(reasoningLevelToVariant(' Auto ')).toBe('auto')
  })

  it('空 / 非字符串 → null（不发送 = 从未设置）', () => {
    expect(reasoningLevelToVariant('')).toBeNull()
    expect(reasoningLevelToVariant('   ')).toBeNull()
    expect(reasoningLevelToVariant(null)).toBeNull()
    expect(reasoningLevelToVariant(undefined)).toBeNull()
  })

  it('off/low/medium/high/max → 同名 variant 字符串', () => {
    for (const level of ['off', 'low', 'medium', 'high', 'max'] as const) {
      expect(reasoningLevelToVariant(level)).toBe(level)
    }
  })

  it('未知档位 → null（不伪造；xhigh 不在基础集合）', () => {
    expect(reasoningLevelToVariant('xhigh')).toBeNull()
    expect(reasoningLevelToVariant('bogus')).toBeNull()
  })

  it('大小写 / 首尾空白归一', () => {
    expect(reasoningLevelToVariant(' HIGH ')).toBe('high')
  })
})

describe('variantToReasoningLevel（反向）', () => {
  it('合法 variant → 同名档位', () => {
    for (const level of ['off', 'low', 'medium', 'high', 'max'] as const) {
      expect(variantToReasoningLevel(level)).toBe(level)
    }
  })

  it('空 / auto / 未知 → auto（不假装其它档）', () => {
    expect(variantToReasoningLevel(undefined)).toBe('auto')
    expect(variantToReasoningLevel(null)).toBe('auto')
    expect(variantToReasoningLevel('')).toBe('auto')
    expect(variantToReasoningLevel('auto')).toBe('auto')
    expect(variantToReasoningLevel('weird')).toBe('auto')
  })
})

describe('isReasoningLevel / REASONING_LEVELS', () => {
  it('六档齐全且顺序稳定', () => {
    expect([...REASONING_LEVELS]).toEqual(['auto', 'off', 'low', 'medium', 'high', 'max'])
    for (const level of REASONING_LEVELS) expect(isReasoningLevel(level)).toBe(true)
    expect(isReasoningLevel('xhigh')).toBe(false)
    expect(isReasoningLevel(42)).toBe(false)
    expect(isReasoningLevel(null)).toBe(false)
  })
})

describe('会话级持久化（localStorage key + 容错 + 内存回退）', () => {
  it('key 形如 eureka:reasoningLevel:<sessionId>', () => {
    expect(reasoningLevelStorageKey('ses_1')).toBe('eureka:reasoningLevel:ses_1')
  })

  it('注入 storage：写入后可读回；只存合法档位', () => {
    const storage = memoryStorage()
    writeSessionReasoningLevel('s-write', 'high', storage)
    expect(storage.map.get('eureka:reasoningLevel:s-write')).toBe('high')
    expect(readSessionReasoningLevel('s-write', storage)).toBe('high')
  })

  it('未存储 / 非法存储值 → auto', () => {
    const storage = memoryStorage()
    expect(readSessionReasoningLevel('s-empty-x', storage)).toBe('auto')
    storage.map.set('eureka:reasoningLevel:s-bad', 'banana')
    expect(readSessionReasoningLevel('s-bad', storage)).toBe('auto')
  })

  it('写入非法档位 → 归一为 auto', () => {
    const storage = memoryStorage()
    writeSessionReasoningLevel('s-invalid', 'banana' as never, storage)
    expect(storage.map.get('eureka:reasoningLevel:s-invalid')).toBe('auto')
    expect(readSessionReasoningLevel('s-invalid', storage)).toBe('auto')
  })

  it('storage 抛错（denied/quota）→ 内存回退（写后仍可读回）', () => {
    const throwing: ReasoningLevelStorage = {
      getItem: () => {
        throw new Error('denied')
      },
      setItem: () => {
        throw new Error('denied')
      }
    }
    writeSessionReasoningLevel('s-fallback', 'low', throwing)
    expect(readSessionReasoningLevel('s-fallback', throwing)).toBe('low')
  })

  it('storage=null（显式不可用）→ 内存回退', () => {
    writeSessionReasoningLevel('s-mem', 'max', null)
    expect(readSessionReasoningLevel('s-mem', null)).toBe('max')
  })

  it('会话隔离：不同 sessionId 互不影响', () => {
    const storage = memoryStorage()
    writeSessionReasoningLevel('sess-a', 'high', storage)
    writeSessionReasoningLevel('sess-b', 'off', storage)
    expect(readSessionReasoningLevel('sess-a', storage)).toBe('high')
    expect(readSessionReasoningLevel('sess-b', storage)).toBe('off')
  })
})

describe('hasStoredSessionReasoningLevel（区分「从未设置」与「显式 auto」）', () => {
  it('未设置 → false；写入后（含 auto）→ true', () => {
    const storage = memoryStorage()
    expect(hasStoredSessionReasoningLevel('s-never', storage)).toBe(false)
    writeSessionReasoningLevel('s-never', 'auto', storage)
    expect(hasStoredSessionReasoningLevel('s-never', storage)).toBe(true)
  })

  it('非法存储值不算已设置', () => {
    const storage = memoryStorage()
    storage.map.set('eureka:reasoningLevel:s-junk', 'garbage')
    expect(hasStoredSessionReasoningLevel('s-junk', storage)).toBe(false)
  })

  it('storage=null → 走内存回退判定', () => {
    expect(hasStoredSessionReasoningLevel('s-only-mem', null)).toBe(false)
    writeSessionReasoningLevel('s-only-mem', 'high', null)
    expect(hasStoredSessionReasoningLevel('s-only-mem', null)).toBe(true)
  })
})

describe('parseModelRef（model 表示归一；兼容字符串 model）', () => {
  it("字符串 provider:model / provider/model 拆分", () => {
    expect(parseModelRef('deepseek:deepseek-flash')).toEqual({ providerId: 'deepseek', modelId: 'deepseek-flash' })
    expect(parseModelRef('deepseek/deepseek-flash')).toEqual({ providerId: 'deepseek', modelId: 'deepseek-flash' })
    expect(parseModelRef(' deepseek:deepseek-v4-flash ')).toEqual({
      providerId: 'deepseek',
      modelId: 'deepseek-v4-flash'
    })
  })

  it('裸 model → 仅 modelId', () => {
    expect(parseModelRef('deepseek-flash')).toEqual({ modelId: 'deepseek-flash' })
  })

  it('对象 {provider,id} / {provider,model} → 归一', () => {
    expect(parseModelRef({ provider: 'deepseek', id: 'deepseek-flash' })).toEqual({
      providerId: 'deepseek',
      modelId: 'deepseek-flash'
    })
    expect(parseModelRef({ provider: 'deepseek', model: 'deepseek-flash' })).toEqual({
      providerId: 'deepseek',
      modelId: 'deepseek-flash'
    })
    expect(parseModelRef({ id: 'deepseek-flash' })).toEqual({ modelId: 'deepseek-flash' })
  })

  it('空 / 非法 → {}', () => {
    expect(parseModelRef('')).toEqual({})
    expect(parseModelRef('   ')).toEqual({})
    expect(parseModelRef(':::')).toEqual({})
    expect(parseModelRef(null)).toEqual({})
    expect(parseModelRef(undefined)).toEqual({})
    expect(parseModelRef(42)).toEqual({})
    expect(parseModelRef(['deepseek:deepseek-flash'])).toEqual({})
  })
})

describe('resolveReasoningCapability —— 字符串 model / providerId 兜底（实机根因修复）', () => {
  // 仿桥返回的脱敏 catalog（deepseek 枚举 models，deepseek-flash 有 capabilities，levels 含 auto）。
  const catalog = {
    providers: {
      deepseek: {
        models: ['deepseek-flash', 'deepseek-v4-flash', 'deepseek-v4-pro'],
        variants: ['off', 'low', 'high', 'max'],
        model_capabilities: {
          'deepseek-flash': {
            supported: true,
            levels: ['auto', 'off', 'low', 'medium', 'high', 'max'],
            closable: true,
            approximate: {}
          }
        }
      },
      other: {
        models: ['other-model'],
        model_capabilities: { 'other-model': { supported: true, levels: ['low', 'high'] } }
      }
    }
  }

  it('字符串 "deepseek:deepseek-flash" 经 parseModelRef → resolve 非 null', () => {
    const { providerId, modelId } = parseModelRef('deepseek:deepseek-flash')
    const resolved = resolveReasoningCapability(catalog, providerId, modelId)
    expect(resolved).not.toBeNull()
    expect(resolved?.levels).toEqual(['off', 'low', 'medium', 'high', 'max'])
  })

  it('providerId 缺失但 modelId 存在 → 兜底唯一命中 provider，非 null', () => {
    const resolved = resolveReasoningCapability(catalog, undefined, 'deepseek-flash')
    expect(resolved).not.toBeNull()
    expect(resolved?.levels).toContain('high')
  })

  it('对象 model 回归不破：{provider, id} 仍可解析', () => {
    const { providerId, modelId } = parseModelRef({ provider: 'deepseek', id: 'deepseek-flash' })
    expect(resolveReasoningCapability(catalog, providerId, modelId)).not.toBeNull()
  })

  it('契约无该模型（deepseek-chat 不在 models / capabilities）→ null', () => {
    expect(resolveReasoningCapability(catalog, 'deepseek', 'deepseek-chat')).toBeNull()
    expect(resolveReasoningCapability(catalog, undefined, 'deepseek-chat')).toBeNull()
  })

  it('兜底多命中（多 provider 同 ref）→ null（不猜）', () => {
    const ambiguous = {
      providers: {
        a: { models: ['shared'], model_capabilities: { shared: { supported: true, levels: ['high'] } } },
        b: { models: ['shared'], model_capabilities: { shared: { supported: true, levels: ['low'] } } }
      }
    }
    expect(resolveReasoningCapability(ambiguous, undefined, 'shared')).toBeNull()
  })

  it('RED 反事实：修复前字符串 model 取 .provider/.id 均 undefined → resolve 返回 null（说明修复有效）', () => {
    const legacyString = 'deepseek:deepseek-flash'
    // 旧路径：resolve(catalog, (legacyString as any).provider, (legacyString as any).id) = (undefined, undefined)
    expect(resolveReasoningCapability(catalog, undefined, undefined)).toBeNull()
    // 新路径：parseModelRef 后非 null
    const { providerId, modelId } = parseModelRef(legacyString)
    expect(resolveReasoningCapability(catalog, providerId, modelId)).not.toBeNull()
  })
})

describe('resolveReasoningCapability（核 catalog → 合法档位；W3c）', () => {
  it('catalog 不可达（null）→ null（不显示静态六档）', () => {
    expect(resolveReasoningCapability(null, 'deepseek', 'deepseek-flash')).toBeNull()
    expect(resolveReasoningCapability(undefined, 'deepseek', 'deepseek-flash')).toBeNull()
    expect(resolveReasoningCapability({}, 'deepseek', 'deepseek-flash')).toBeNull()
  })

  it('provider/model 缺失 → null', () => {
    const catalog = { providers: { deepseek: { variants: ['low', 'high'] } } }
    expect(resolveReasoningCapability(catalog, 'unknown', 'm')).toBeNull()
    expect(resolveReasoningCapability(catalog, '', 'm')).toBeNull()
    expect(resolveReasoningCapability(catalog, 'deepseek', '')).toBeNull()
  })

  it('supported=false → null（未知/不支持不伪造）', () => {
    const catalog = { providers: { p: { model_capabilities: { m: { supported: false, levels: ['high'] } } } } }
    expect(resolveReasoningCapability(catalog, 'p', 'm')).toBeNull()
  })

  it('capabilities.levels 优先 + approximate + closable=false', () => {
    const catalog = {
      providers: {
        p: {
          variants: ['low', 'high'],
          model_capabilities: {
            m: { supported: true, levels: ['off', 'low', 'high'], closable: false, approximate: { low: 'folded' } }
          }
        }
      }
    }
    expect(resolveReasoningCapability(catalog, 'p', 'm')).toEqual({
      levels: ['off', 'low', 'high'],
      approximate: { low: true },
      closable: false
    })
  })

  it('无 capabilities → 回退 model_variants，再回退 provider.variants', () => {
    const viaModel = { providers: { p: { variants: ['off'], model_variants: { m: ['low', 'max'] } } } }
    expect(resolveReasoningCapability(viaModel, 'p', 'm')?.levels).toEqual(['low', 'max'])
    const viaProvider = { providers: { p: { variants: ['off', 'high'] } } }
    expect(resolveReasoningCapability(viaProvider, 'p', 'm')?.levels).toEqual(['off', 'high'])
  })

  it('无任何 variants（空）→ null（控件隐藏）', () => {
    const catalog = { providers: { p: { variants: [] } } }
    expect(resolveReasoningCapability(catalog, 'p', 'm')).toBeNull()
  })

  it('归一/过滤：剔除 auto/xhigh/未知、去重、小写', () => {
    const catalog = {
      providers: { p: { model_capabilities: { m: { supported: true, levels: ['HIGH', 'auto', 'xhigh', 'high', 'bogus'] } } } }
    }
    expect(resolveReasoningCapability(catalog, 'p', 'm')?.levels).toEqual(['high'])
  })
})

describe('buildReasoningLevelRequest（下发参数纯逻辑；W3d）', () => {
  it('从未设置 → {}（不携带 reasoningLevel 字段）', () => {
    const storage = memoryStorage()
    expect(buildReasoningLevelRequest('req-never', 'high', storage)).toEqual({})
  })

  it('显式 auto 已设置 → { reasoningLevel: "auto" }（核重置残留档位）', () => {
    const storage = memoryStorage()
    writeSessionReasoningLevel('req-auto', 'auto', storage)
    expect(buildReasoningLevelRequest('req-auto', 'auto', storage)).toEqual({ reasoningLevel: 'auto' })
  })

  it('已设置具体档 → 原值下发', () => {
    const storage = memoryStorage()
    writeSessionReasoningLevel('req-high', 'high', storage)
    expect(buildReasoningLevelRequest('req-high', 'high', storage)).toEqual({ reasoningLevel: 'high' })
  })

  it('已设置但传入非法值 → 归一 auto', () => {
    const storage = memoryStorage()
    writeSessionReasoningLevel('req-bad', 'low', storage)
    expect(buildReasoningLevelRequest('req-bad', 'bogus', storage)).toEqual({ reasoningLevel: 'auto' })
  })
})

describe('统一档位 ↔ Chat ThinkingOption 双向映射', () => {
  it('level→ThinkingOption：auto→default；off→none；low/medium/high 同名；max→xhigh', () => {
    expect(reasoningLevelToThinkingOption('auto')).toBe('default')
    expect(reasoningLevelToThinkingOption('off')).toBe('none')
    expect(reasoningLevelToThinkingOption('low')).toBe('low')
    expect(reasoningLevelToThinkingOption('medium')).toBe('medium')
    expect(reasoningLevelToThinkingOption('high')).toBe('high')
    expect(reasoningLevelToThinkingOption('max')).toBe('xhigh')
    expect(reasoningLevelToThinkingOption(null)).toBe('default')
  })

  it('ThinkingOption→level：default/auto→auto；none→off；minimal→low；low/medium/high 同名；xhigh→max', () => {
    expect(thinkingOptionToReasoningLevel('default')).toBe('auto')
    expect(thinkingOptionToReasoningLevel('auto')).toBe('auto')
    expect(thinkingOptionToReasoningLevel('none')).toBe('off')
    expect(thinkingOptionToReasoningLevel('minimal')).toBe('low')
    expect(thinkingOptionToReasoningLevel('low')).toBe('low')
    expect(thinkingOptionToReasoningLevel('medium')).toBe('medium')
    expect(thinkingOptionToReasoningLevel('high')).toBe('high')
    expect(thinkingOptionToReasoningLevel('xhigh')).toBe('max')
    expect(thinkingOptionToReasoningLevel(undefined)).toBe('auto')
  })

  it('往返：selectable 档位 level→option→level 稳定', () => {
    for (const level of ['off', 'low', 'medium', 'high', 'max'] as const) {
      expect(thinkingOptionToReasoningLevel(reasoningLevelToThinkingOption(level))).toBe(level)
    }
    expect(thinkingOptionToReasoningLevel(reasoningLevelToThinkingOption('auto'))).toBe('auto')
  })
})

describe('thinkingTool.condition（恒 true，一般性好用）', () => {
  const condition = thinkingTool.condition!
  const deepseekFlash = { id: 'deepseek-flash', provider: 'deepseek', name: 'DeepSeek' } as any

  it('对 deepseek-flash 等非推理模型也返回 true（Chatbox 不再被挡）', () => {
    expect(condition({ model: deepseekFlash } as any)).toBe(true)
  })

  it('Session（含 reasoningLevel）返回 true', () => {
    expect(condition({ model: deepseekFlash, session: { reasoningLevel: 'auto' } } as any)).toBe(true)
  })

  it('字符串 model 不抛并返回 true（agent 会话）', () => {
    expect(() => condition({ model: 'deepseek:deepseek-v4-flash' } as any)).not.toThrow()
    expect(condition({ model: 'deepseek:deepseek-v4-flash' } as any)).toBe(true)
  })

  it('RED 反事实：旧判定 isReasoningModel(deepseek-flash) 为 false（修复前据此必隐藏）', () => {
    expect(isReasoningModel(deepseekFlash)).toBe(false)
    // 旧 condition = isReasoningModel(model) || session?.reasoningLevel !== undefined
    expect(isReasoningModel(deepseekFlash) || false).toBe(false)
  })
})

describe('resolveReasoningAvailability（止血：unavailable/unsupported→fallback 可用；no-model 仍灰）', () => {
  const catalog = {
    providers: {
      deepseek: {
        models: ['deepseek-flash'],
        model_capabilities: { 'deepseek-flash': { supported: true, levels: ['off', 'high'] } }
      }
    }
  }
  const FIVE = ['off', 'low', 'medium', 'high', 'max']

  it('no-model：modelId 空（无论 catalogState）仍为灰', () => {
    expect(resolveReasoningAvailability(catalog, 'deepseek', undefined, 'ready').status).toBe('no-model')
    expect(resolveReasoningAvailability(catalog, 'deepseek', '', 'ready').status).toBe('no-model')
  })

  it('loading：catalog 拉取中（短暂）', () => {
    expect(resolveReasoningAvailability(undefined, 'deepseek', 'deepseek-flash', 'loading').status).toBe('loading')
  })

  it('unavailable + modelId → fallback ready（通用五档，不再灰口袋）', () => {
    const a = resolveReasoningAvailability(null, 'deepseek', 'deepseek-flash', 'unavailable')
    expect(a.status).toBe('ready')
    expect(a.capability?.source).toBe('fallback')
    expect(a.capability?.levels).toEqual(FIVE)
    const b = resolveReasoningAvailability(undefined, 'deepseek', 'deepseek-flash', 'ready')
    expect(b.status).toBe('ready')
    expect(b.capability?.levels).toEqual(FIVE)
  })

  it('ready：真实 catalog 有合法档位 → 真实 capability（非 fallback）', () => {
    const a = resolveReasoningAvailability(catalog, 'deepseek', 'deepseek-flash', 'ready')
    expect(a.status).toBe('ready')
    expect(a.capability?.levels).toEqual(['off', 'high'])
    expect(a.capability?.source).not.toBe('fallback')
  })

  it('unsupported（有 catalog 但模型未声明）→ 仍 fallback 可用（已有模型都能控）', () => {
    const a = resolveReasoningAvailability(catalog, 'deepseek', 'deepseek-chat', 'ready')
    expect(a.status).toBe('ready')
    expect(a.capability?.source).toBe('fallback')
    expect(a.capability?.levels).toEqual(FIVE)
  })

  it('RED 反事实：旧 resolve 返回 null（无档可渲染）→ 新 fallback 可控（不再灰）', () => {
    expect(resolveReasoningCapability(null, 'deepseek', 'deepseek-flash')).toBeNull()
    const after = resolveReasoningAvailability(null, 'deepseek', 'deepseek-flash', 'unavailable')
    expect(after.status).toBe('ready')
    expect(after.capability?.levels.length).toBe(5)
  })
})

describe('loadProviderCatalog（有界重试 + 调用计数）', () => {
  const noSleep = async () => {}

  it('一次成功 → 调用 1 次', async () => {
    let calls = 0
    const got = await loadProviderCatalog(
      async () => {
        calls += 1
        return { providers: {} }
      },
      { retries: 1, retryDelayMs: 1500, sleep: noSleep }
    )
    expect(calls).toBe(1)
    expect(got).toEqual({ providers: {} })
  })

  it('失败一次后成功 → 调用 2 次（重试一次）', async () => {
    let calls = 0
    const got = await loadProviderCatalog(
      async () => {
        calls += 1
        if (calls < 2) throw new Error('boom')
        return { providers: {} }
      },
      { retries: 1, retryDelayMs: 1500, sleep: noSleep }
    )
    expect(calls).toBe(2)
    expect(got).toEqual({ providers: {} })
  })

  it('持续失败 → 最多 2 次（不无限）→ null', async () => {
    let calls = 0
    const got = await loadProviderCatalog(
      async () => {
        calls += 1
        throw new Error('down')
      },
      { retries: 1, retryDelayMs: 1500, sleep: noSleep }
    )
    expect(calls).toBe(2)
    expect(got).toBeNull()
  })

  it('resolves null 视为失败并重试 → 2 次 → null', async () => {
    let calls = 0
    const got = await loadProviderCatalog(
      async () => {
        calls += 1
        return null
      },
      { retries: 1, retryDelayMs: 1500, sleep: noSleep }
    )
    expect(calls).toBe(2)
    expect(got).toBeNull()
  })

  it('retries:0 → 仅 1 次', async () => {
    let calls = 0
    const got = await loadProviderCatalog(
      async () => {
        calls += 1
        throw new Error('x')
      },
      { retries: 0, retryDelayMs: 1500, sleep: noSleep }
    )
    expect(calls).toBe(1)
    expect(got).toBeNull()
  })
})

describe('i18n eureka.reasoning.* key（三语齐备 · R5e）', () => {
  const required = [
    'label',
    'auto',
    'off',
    'low',
    'medium',
    'high',
    'max',
    'approximate',
    'notClosable',
    'unsupported',
    'loading',
    'unavailable',
    'noModel',
    'retry',
    'fallback'
  ]

  it.each([
    ['zh-cn', zhCN],
    ['en-us', enUS],
    ['zh-tw', zhTW]
  ])('%s 具备全部 eureka.reasoning key', (_name, locale) => {
    const reasoning = (locale as { eureka?: { reasoning?: Record<string, string> } }).eureka?.reasoning
    expect(reasoning).toBeTruthy()
    for (const key of required) {
      expect(typeof reasoning?.[key]).toBe('string')
      expect(reasoning?.[key]?.length).toBeGreaterThan(0)
    }
  })
})
