import { SYSTEM_MODELS } from '@renderer/config/models'
import { getProviderLogo, PROVIDER_URLS, SYSTEM_PROVIDERS_CONFIG } from '@renderer/config/providers'
import enUS from '@renderer/i18n/locales/en-us.json'
import zhCN from '@renderer/i18n/locales/zh-cn.json'
import zhTW from '@renderer/i18n/locales/zh-tw.json'
import { isSystemProviderId, SystemProviderIdSchema, SystemProviderIds } from '@renderer/types'
import { describe, expect, it } from 'vitest'

import migrate from '../../store/migrate'

const EXPECTED = {
  opencode: {
    name: 'OpenCode Zen',
    apiHost: 'https://opencode.ai/zen/v1',
    modelCount: 85
  },
  'opencode-go': {
    name: 'OpenCode Go',
    apiHost: 'https://opencode.ai/zen/go/v1',
    modelCount: 31
  }
} as const

const ALLOWED_GROUPS = ['Claude', 'GPT', 'Gemini', 'DeepSeek', 'Qwen', 'GLM', 'Grok', 'Kimi', 'MiniMax', 'MiMo', 'Mistral', 'Other']

const OPENCODE_IDS = ['opencode', 'opencode-go'] as const

describe('built-in opencode providers', () => {
  it('registers opencode and opencode-go as system provider ids', () => {
    for (const id of OPENCODE_IDS) {
      expect(SystemProviderIds[id]).toBe(id)
      expect(SystemProviderIdSchema.safeParse(id).success).toBe(true)
      expect(isSystemProviderId(id)).toBe(true)
    }
  })

  it('exposes exact SYSTEM_PROVIDERS_CONFIG contract for both providers', () => {
    for (const id of OPENCODE_IDS) {
      const provider = SYSTEM_PROVIDERS_CONFIG[id]
      expect(provider).toBeDefined()
      expect(provider.id).toBe(id)
      expect(provider.name).toBe(EXPECTED[id].name)
      expect(provider.type).toBe('openai')
      expect(provider.apiKey).toBe('')
      expect(provider.apiHost).toBe(EXPECTED[id].apiHost)
      expect(provider.isSystem).toBe(true)
      expect(provider.enabled).toBe(false)
      expect(provider.models).toEqual(SYSTEM_MODELS[id])
    }
  })

  it('keeps only chat models from the live GET /models lists', () => {
    for (const id of OPENCODE_IDS) {
      const models = SYSTEM_MODELS[id]
      expect(models).toHaveLength(EXPECTED[id].modelCount)
      expect(new Set(models.map((m) => m.id)).size).toBe(models.length)
      expect(models.some((m) => m.id === 'deepseek-v4.1-flash')).toBe(true)
      for (const model of models) {
        expect(model.id).toBeTruthy()
        expect(model.name).toBe(model.id)
        expect(model.provider).toBe(id)
        expect(ALLOWED_GROUPS).toContain(model.group)
        expect(model.id).not.toMatch(/(embedding|embed|tts|speech|transcri|whisper|realtime|midjourney)/i)
      }
    }
  })

  it('excludes known non-chat endpoints from the live list', () => {
    const nonChatIds = [
      'gpt-image-2.5-sunburst',
      'gemini-nano-banana-2.1',
      'grok-imagine-image-2.0',
      'text-embedding-3-small',
      'gemini-embedding-001',
      'codestral-embed',
      'whisper-large-v3',
      'gpt-transcribe',
      'grok-voice-tts-1.0',
      'gemini-3.8-flash-tts',
      'grok-imagine-video-1.5',
      'veo-3.1',
      'gpt-live-1',
      'gemini-decision-1',
      'gpt-6-luna-decision'
    ]
    const allIds = new Set(
      OPENCODE_IDS.flatMap((id) => SYSTEM_MODELS[id].map((m) => m.id))
    )
    for (const id of nonChatIds) {
      expect(allIds.has(id)).toBe(false)
    }
  })

  it('provides API URLs and logos for both providers', () => {
    for (const id of OPENCODE_IDS) {
      expect(PROVIDER_URLS[id].api.url).toBe(EXPECTED[id].apiHost)
      expect(getProviderLogo(id)).toBeTruthy()
    }
    expect(PROVIDER_URLS.opencode.api.url).toBe('https://opencode.ai/zen/v1')
    expect(PROVIDER_URLS['opencode-go'].api.url).toBe('https://opencode.ai/zen/go/v1')
  })

  it('localizes provider names in zh-cn / en-us / zh-tw', () => {
    for (const locale of [zhCN, enUS, zhTW]) {
      const provider = (locale as { provider: Record<string, string> }).provider
      expect(provider.opencode).toBe('OpenCode Zen')
      expect(provider['opencode-go']).toBe('OpenCode Go')
    }
  })

  it('migration 214 adds both providers without duplicating existing entries', async () => {
    const freshState = {
      llm: { providers: [] },
      _persist: { version: 213, rehydrated: false }
    }
    const migrated: any = await migrate(freshState as any, 214)
    const addedIds = migrated.llm.providers.map((p: any) => p.id)
    expect(addedIds).toContain('opencode')
    expect(addedIds).toContain('opencode-go')
    for (const id of OPENCODE_IDS) {
      const provider = migrated.llm.providers.find((p: any) => p.id === id)
      expect(provider.apiHost).toBe(EXPECTED[id].apiHost)
      expect(provider.name).toBe(EXPECTED[id].name)
    }

    const existingState = {
      llm: {
        providers: [
          { id: 'opencode', name: 'Custom', type: 'openai', apiKey: 'custom-key', apiHost: 'https://custom', models: [] }
        ]
      },
      _persist: { version: 213, rehydrated: false }
    }
    const migratedExisting: any = await migrate(existingState as any, 214)
    expect(migratedExisting.llm.providers.filter((p: any) => p.id === 'opencode')).toHaveLength(1)
    expect(migratedExisting.llm.providers.find((p: any) => p.id === 'opencode').apiHost).toBe('https://custom')
    expect(migratedExisting.llm.providers.filter((p: any) => p.id === 'opencode-go')).toHaveLength(1)
  })
})
