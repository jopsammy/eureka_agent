/**
 * importLlmSeed 按 provider id 合并语义修复（问题7 残余）。
 *
 * 变更档：.trae/documents/20261201_模块8_importLlmSeed合并语义修复.md
 *
 * 红先证（popper-sword-coding 红先证据）：
 * - 改前 `importLlmSeed` 用 Object.assign 整体替换 providers → 主用例 RED（providers 变 seed 的少量条目，默认目录丢失）；
 * - 改后按 id 合并 → 默认目录保留 + seed 同 id 覆盖 / 新 id 追加 → GREEN。
 *
 * 纪律：纯逻辑 reducer 断言（jsdom `renderer` project），不挂 React；断言消费侧可观察结果（providers 列表），不断言实现细节。
 */
import { describe, expect, it } from 'vitest'

import llmReducer, { importLlmSeed, initialState, type LlmState } from '@renderer/store/llm'
import type { Provider } from '@renderer/types'

function provider(id: string, extra: Partial<Provider> = {}): Provider {
  return {
    id,
    type: 'openai',
    name: id.toUpperCase(),
    apiKey: '',
    apiHost: 'https://example.invalid/v1',
    models: [],
    enabled: false,
    ...extra
  } as Provider
}

const withProviders = (providers: Provider[]): LlmState => ({ ...initialState, providers })

describe('importLlmSeed：providers 按 id 合并（问题7 残余）', () => {
  it('默认 N 条 + seed 同 id 覆盖 + 新 id 追加 → 保留全部默认、覆盖目标、追加新增（RED→GREEN 主用例）', () => {
    const base = withProviders([provider('openai'), provider('deepseek'), provider('anthropic')])

    const next = llmReducer(
      base,
      importLlmSeed({
        providers: [provider('deepseek', { apiKey: 'sk-seed', enabled: true }), provider('my-custom')],
        defaultModel: base.defaultModel,
        quickModel: base.quickModel,
        translateModel: base.translateModel,
        topicNamingModel: base.topicNamingModel,
        quickAssistantId: base.quickAssistantId,
        settings: base.settings
      })
    )

    // 默认目录不被整体替换：id 序列 = 原三条 + 追加的新 provider
    expect(next.providers.map((p) => p.id)).toEqual(['openai', 'deepseek', 'anthropic', 'my-custom'])
    // 默认条目仍在
    expect(next.providers.find((p) => p.id === 'openai')).toBeTruthy()
    expect(next.providers.find((p) => p.id === 'anthropic')).toBeTruthy()
    // 同 id 被 seed 覆盖（带上 key）
    expect(next.providers.find((p) => p.id === 'deepseek')?.apiKey).toBe('sk-seed')
    expect(next.providers.find((p) => p.id === 'deepseek')?.enabled).toBe(true)
    expect(next.providers).toHaveLength(4)
  })

  it('首次无默认目录（空 providers）场景：seed 仍能建立 providers', () => {
    const base = withProviders([])
    const next = llmReducer(
      base,
      importLlmSeed({
        providers: [provider('deepseek', { apiKey: 'sk-seed' })],
        defaultModel: base.defaultModel,
        quickModel: base.quickModel,
        translateModel: base.translateModel,
        topicNamingModel: base.topicNamingModel,
        quickAssistantId: base.quickAssistantId,
        settings: base.settings
      })
    )
    expect(next.providers.map((p) => p.id)).toEqual(['deepseek'])
    expect(next.providers[0].apiKey).toBe('sk-seed')
  })

  it('seed providers 缺失 / 空数组：不崩、现状 providers 不变', () => {
    const base = withProviders([provider('openai'), provider('deepseek')])
    const missing = llmReducer(
      base,
      importLlmSeed({
        providers: undefined as unknown as Provider[],
        defaultModel: base.defaultModel,
        quickModel: base.quickModel,
        translateModel: base.translateModel,
        topicNamingModel: base.topicNamingModel,
        quickAssistantId: base.quickAssistantId,
        settings: base.settings
      })
    )
    expect(missing.providers.map((p) => p.id)).toEqual(['openai', 'deepseek'])

    const empty = llmReducer(
      base,
      importLlmSeed({
        providers: [],
        defaultModel: base.defaultModel,
        quickModel: base.quickModel,
        translateModel: base.translateModel,
        topicNamingModel: base.topicNamingModel,
        quickAssistantId: base.quickAssistantId,
        settings: base.settings
      })
    )
    expect(empty.providers.map((p) => p.id)).toEqual(['openai', 'deepseek'])
  })

  it('其它 llm 字段（defaultModel / quickAssistantId）仍按原语义被 seed 覆盖', () => {
    const base = withProviders([provider('openai')])
    const seedModel = { id: 'seed-model', name: 'Seed Model', provider: 'openai' }
    const next = llmReducer(
      base,
      importLlmSeed({
        providers: [provider('openai', { apiKey: 'sk-x' })],
        defaultModel: seedModel as unknown as LlmState['defaultModel'],
        quickModel: base.quickModel,
        translateModel: base.translateModel,
        topicNamingModel: base.topicNamingModel,
        quickAssistantId: 'qa-seed',
        settings: base.settings
      })
    )
    expect(next.defaultModel).toEqual(seedModel)
    expect(next.quickAssistantId).toBe('qa-seed')
    // defaultModel 指向的 provider 仍存在（未被替换丢失）
    expect(next.providers.find((p) => p.id === 'openai')).toBeTruthy()
  })
})
