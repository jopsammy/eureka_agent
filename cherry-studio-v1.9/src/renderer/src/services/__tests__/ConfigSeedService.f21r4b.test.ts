/**
 * F21 R4-B —— 多开配置 seed 渲染层服务（ConfigSeedService）单元测试（通道 A · jsdom 纯函数面）。
 *
 * 变更文档：.trae/documents/20261006_模块0_多开配置seed迁移.md（模块0-20261006-F21R4B）。
 *
 * 纪律（popper-sword-coding）：
 * - 白名单断言 = 消费侧契约（顶层键集/llm 键集恰为白名单枚举），禁断言实现细节；
 * - backup 凭据结构性排除 = 人类裁决红线（store 含 backup/webdav/s3 凭据 ⇒ seed 零出现）；
 * - applySeed 用真 llm reducer 建 mini store（非镜像 mock），未受信 seed 的 rogue 字段被剥离；
 * - 红先证：实现前本套件 RED 跑 = 模块缺席必败（证据 test_reports/f21/r4/impl/red_renderer.txt）。
 */
import { configureStore } from '@reduxjs/toolkit'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { SEED_IMPORTED_EVENT } from '@renderer/hooks/useOnboardingState'
import llmReducer, { initialState as llmInitial, type LlmState, updateProviders } from '@renderer/store/llm'

import { applySeedToStore, buildSeedPayload, isSeedReflectedInLlm } from '../ConfigSeedService'

// ---- 消费侧独立构造的父实例 state 形态（含必须被排除的同级 slice 敏感字段） ----------------

const PARENT_LLM: LlmState = {
  ...llmInitial,
  providers: [
    {
      id: 'openrouter',
      type: 'openai' as const,
      name: 'OpenRouter',
      apiKey: 'sk-parent-abc',
      apiHost: 'https://openrouter.ai/api/v1',
      models: [],
      enabled: true
    }
  ],
  quickAssistantId: 'qa-1',
  settings: {
    ...llmInitial.settings,
    vertexai: { serviceAccount: { privateKey: 'pk-parent', clientEmail: 'ce@x' }, projectId: 'p1', location: 'l1' }
  }
} as LlmState

const PARENT_STATE = {
  llm: PARENT_LLM,
  // —— 以下为白名单外 slice：必须结构性排除（backup 凭据 = 人类裁决绝不迁红线）——
  backup: {
    webdav: { username: 'u-secret', password: 'p-secret', url: 'https://dav.example' },
    s3: { accessKeyId: 'AKIA-secret', secretAccessKey: 'S3-secret' }
  },
  settings: { theme: 'dark', userName: 'parent-user' },
  u6Adjudication: { pending: ['should-not-migrate'] },
  websearch: { searchProvider: 'tavily', apiKey: 'tavily-secret' }
} as never

// 导入后 providers 合并语义断言（问题7 已授权修复：importLlmSeed 由「整体替换」改为「按 id 合并」）。
// 旧断言 `toEqual(PARENT_LLM.providers)` 编码的是被修复前「整体替换」缺陷行为——默认系统目录被 seed
// 的少量 provider 覆盖，故已废弃。新含义：默认 providers 保留 + seed 中 provider 按 id 覆盖/追加。
const expectSeedMergedInto = (actual: LlmState['providers']) => {
  const defaultIds = llmInitial.providers.map((p) => p.id)
  // 默认系统目录保留：条数不少于默认，且每条默认 provider id 仍在
  expect(actual.length).toBeGreaterThanOrEqual(defaultIds.length)
  for (const id of defaultIds) {
    expect(actual.some((p) => p.id === id), `默认 provider 应被保留：${id}`).toBe(true)
  }
  // seed 中的 provider 按 id 覆盖：openrouter（默认目录已有）带上父实例的 key
  expect(actual.find((p) => p.id === 'openrouter')?.apiKey).toBe('sk-parent-abc')
}

describe('F21-R4B buildSeedPayload：白名单精确收集（导出侧）', () => {
  it('顶层键集恰为 {schemaVersion, llm, onboardingCompleted}；llm 键集恰为白名单 7 字段', () => {
    const seed = buildSeedPayload(PARENT_STATE)
    expect(Object.keys(seed).sort()).toEqual(['llm', 'onboardingCompleted', 'schemaVersion'])
    expect(Object.keys(seed.llm).sort()).toEqual(
      [
        'providers',
        'defaultModel',
        'quickModel',
        'translateModel',
        'topicNamingModel',
        'quickAssistantId',
        'settings'
      ].sort()
    )
    expect(seed.schemaVersion).toBe(1)
    expect(seed.onboardingCompleted).toBe(true)
  })

  it('llm 白名单字段逐字段等值（providers/默认模型四件/quickAssistantId/settings）', () => {
    const seed = buildSeedPayload(PARENT_STATE)
    expect(seed.llm.providers).toEqual(PARENT_LLM.providers)
    expect(seed.llm.defaultModel).toEqual(PARENT_LLM.defaultModel)
    expect(seed.llm.quickModel).toEqual(PARENT_LLM.quickModel)
    expect(seed.llm.translateModel).toEqual(PARENT_LLM.translateModel)
    expect(seed.llm.topicNamingModel).toEqual(PARENT_LLM.topicNamingModel)
    expect(seed.llm.quickAssistantId).toBe('qa-1')
    expect(seed.llm.settings).toEqual(PARENT_LLM.settings)
  })

  it('backup 凭据（webdav/s3）与主题/用户名/治理态/websearch key 零出现（红线：绝不迁）', () => {
    const json = JSON.stringify(buildSeedPayload(PARENT_STATE))
    for (const banned of [
      'u-secret',
      'p-secret',
      'AKIA-secret',
      'S3-secret',
      'webdav',
      's3',
      'theme',
      'parent-user',
      'should-not-migrate',
      'tavily-secret'
    ]) {
      expect(json, `seed 不得包含白名单外字段/值：${banned}`).not.toContain(banned)
    }
  })
})

describe('F21-R4B applySeedToStore：守卫 + 白名单合并 + onboarding 置位（导入侧）', () => {
  afterEach(() => {
    localStorage.clear()
  })

  const miniStore = () => configureStore({ reducer: { llm: llmReducer } })

  it('合法 seed → true：7 白名单字段合并进真 llm reducer；onboarding 键置 true；SEED_IMPORTED_EVENT 派发', async () => {
    const store = miniStore()
    const seed = buildSeedPayload(PARENT_STATE)
    const heard = vi.fn()
    window.addEventListener(SEED_IMPORTED_EVENT, heard)

    const ok = await applySeedToStore(store, seed)

    expect(ok).toBe(true)
    const llm = store.getState().llm
    expectSeedMergedInto(llm.providers)
    expect(llm.quickAssistantId).toBe('qa-1')
    expect(llm.settings.vertexai.serviceAccount.privateKey).toBe('pk-parent')
    expect(localStorage.getItem('onboarding-completed')).toBe('true')
    expect(heard).toHaveBeenCalledTimes(1)
    window.removeEventListener(SEED_IMPORTED_EVENT, heard)
  })

  it('未受信 seed 的 rogue 字段被白名单剥离（纵深防御：合并前重拾白名单键）', async () => {
    const store = miniStore()
    const rogue = {
      ...buildSeedPayload(PARENT_STATE),
      llm: { ...buildSeedPayload(PARENT_STATE).llm, rogueField: 'INJECTED' } as never
    }
    const ok = await applySeedToStore(store, rogue)
    expect(ok).toBe(true)
    expect(JSON.stringify(store.getState().llm)).not.toContain('rogueField')
    expect(Object.keys(store.getState().llm).sort()).toEqual(Object.keys(llmInitial).sort())
  })

  it('非法 seed（版本不符/llm 缺席/providers 非数组/null）→ false：零 dispatch、零 localStorage 写', async () => {
    const store = miniStore()
    const before = store.getState().llm
    const bads: unknown[] = [
      null,
      undefined,
      { schemaVersion: 2, llm: { providers: [] }, onboardingCompleted: true },
      { schemaVersion: 1, onboardingCompleted: true },
      { schemaVersion: 1, llm: { providers: 'nope' }, onboardingCompleted: true },
      'junk'
    ]
    for (const bad of bads) {
      expect(await applySeedToStore(store, bad)).toBe(false)
    }
    expect(store.getState().llm).toEqual(before)
    expect(localStorage.getItem('onboarding-completed')).toBeNull()
  })

  it('onboardingCompleted !== true 时不置位 onboarding（仅迁 llm——范围裁剪自由度）', async () => {
    const store = miniStore()
    const seed = { ...buildSeedPayload(PARENT_STATE), onboardingCompleted: false as never }
    const ok = await applySeedToStore(store, seed)
    expect(ok).toBe(true)
    expectSeedMergedInto(store.getState().llm.providers)
    expect(localStorage.getItem('onboarding-completed')).toBeNull()
  })
})

describe('WP1a isSeedReflectedInLlm：seed 应用回读（防 REHYDRATE 覆盖后无感丢失）', () => {
  const miniStore = () => configureStore({ reducer: { llm: llmReducer } })

  it('应用前未反映 → false；应用后 → true（主用例，RED→GREEN）', async () => {
    const store = miniStore()
    const seed = buildSeedPayload(PARENT_STATE)
    expect(isSeedReflectedInLlm(store.getState().llm, seed)).toBe(false)
    await applySeedToStore(store, seed)
    expect(isSeedReflectedInLlm(store.getState().llm, seed)).toBe(true)
  })

  it('模拟 REHYDRATE 覆盖后再应用一次 → 重新反映（幂等恢复路径）', async () => {
    const store = miniStore()
    const seed = buildSeedPayload(PARENT_STATE)
    await applySeedToStore(store, seed)
    expect(isSeedReflectedInLlm(store.getState().llm, seed)).toBe(true)

    // 模拟 persist REHYDRATE 用旧快照覆盖 providers（openrouter 回到出厂空壳）
    store.dispatch(updateProviders(llmInitial.providers))
    expect(isSeedReflectedInLlm(store.getState().llm, seed)).toBe(false)

    // init.ts 的幂等再应用路径
    await applySeedToStore(store, seed)
    expect(isSeedReflectedInLlm(store.getState().llm, seed)).toBe(true)
    expect(store.getState().llm.providers.find((p) => p.id === 'openrouter')?.apiKey).toBe('sk-parent-abc')
  })

  it('默认模型不一致 → false（不只是 provider key）', async () => {
    const store = miniStore()
    const seed = buildSeedPayload(PARENT_STATE)
    await applySeedToStore(store, seed)
    const mismatched = {
      ...seed,
      llm: { ...seed.llm, defaultModel: { ...seed.llm.defaultModel, id: 'another-model' } }
    }
    expect(isSeedReflectedInLlm(store.getState().llm, mismatched)).toBe(false)
  })

  it('非法 seed → false（不抛）', () => {
    const store = miniStore()
    expect(isSeedReflectedInLlm(store.getState().llm, null)).toBe(false)
    expect(isSeedReflectedInLlm(store.getState().llm, { schemaVersion: 2 })).toBe(false)
  })
})
