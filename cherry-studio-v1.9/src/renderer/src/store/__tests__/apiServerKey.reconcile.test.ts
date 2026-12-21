/**
 * WP1a（2026-12-02）：apiServer 权威配置对账（renderer）单元测试（通道 A · jsdom 纯逻辑面）。
 *
 * 背景证据：test_reports/ui_trial_20261202/DIAGNOSIS.md §1——首启 renderer store key
 * ≠ 主进程 config key（服务端鉴权读主进程 config）→ AgentApiClient 全 403。
 *
 * 红先证：实现前 `reconcileApiServerConfig` 不存在 ⇒ 本套件 RED（导入失败）；
 * 实现后 GREEN。断言消费侧可观察结果（dispatch 了哪些 action / changed），不断言实现细节。
 */
import type { Dispatch } from '@reduxjs/toolkit'
import { describe, expect, it, vi } from 'vitest'

import { reconcileApiServerConfig } from '@renderer/services/ConfigSeedService'
import type { ApiServerConfig } from '@renderer/types'

type Action = { type: string; payload?: unknown }

function makeStore(initial: ApiServerConfig) {
  const actions: Action[] = []
  let state = { settings: { apiServer: initial } }
  const dispatch = vi.fn((action: Action) => {
    actions.push(action)
    // 最小 reducer：仅供对账链路自洽断言（真实 reducer 语义由 settings 单测覆盖）
    if (action.type === 'settings/setApiServerApiKey') {
      state = { settings: { apiServer: { ...state.settings.apiServer, apiKey: action.payload as string } } }
    } else if (action.type === 'settings/setApiServerPort') {
      state = { settings: { apiServer: { ...state.settings.apiServer, port: action.payload as number } } }
    } else if (action.type === 'settings/setApiServerEnabled') {
      state = { settings: { apiServer: { ...state.settings.apiServer, enabled: action.payload as boolean } } }
    }
    return action
  })
  // 仅用于把对账调用签名对齐真实 store（运行时仍是 vi.fn 可断言）
  const typedDispatch = dispatch as unknown as Dispatch
  return { dispatch: typedDispatch, getState: () => state, actions }
}

const STORE_DEFAULT: ApiServerConfig = {
  enabled: false,
  host: '127.0.0.1',
  port: 23333,
  apiKey: 'cs-sk-REDACTED'
}

describe('WP1a reconcileApiServerConfig：主进程权威 → store', () => {
  it('旧 key vs 权威 key → dispatch 新 key（主用例，RED→GREEN）', () => {
    const store = makeStore({ ...STORE_DEFAULT })
    const result = reconcileApiServerConfig(store, {
      apiKey: 'cs-sk-REDACTED',
      port: 23333,
      enabled: false
    })
    expect(result.changed).toBe(true)
    expect(result.applied).toEqual(['apiKey'])
    expect(store.getState().settings.apiServer.apiKey).toBe('cs-sk-REDACTED')
    expect(store.actions.map((a) => a.type)).toEqual(['settings/setApiServerApiKey'])
  })

  it('首启分叉（key + enabled + port 均不同）→ 三字段一并收敛', () => {
    const store = makeStore({ ...STORE_DEFAULT })
    const result = reconcileApiServerConfig(store, {
      apiKey: 'cs-sk-REDACTED',
      port: 23564,
      enabled: true
    })
    expect(result.changed).toBe(true)
    expect([...result.applied].sort()).toEqual(['apiKey', 'enabled', 'port'])
    const final = store.getState().settings.apiServer
    expect(final.apiKey).toBe('cs-sk-REDACTED')
    expect(final.enabled).toBe(true)
    expect(final.port).toBe(23564)
  })

  it('已一致 → 零 dispatch（避免无谓写）', () => {
    const store = makeStore({ ...STORE_DEFAULT })
    const result = reconcileApiServerConfig(store, {
      apiKey: STORE_DEFAULT.apiKey,
      port: STORE_DEFAULT.port,
      enabled: STORE_DEFAULT.enabled
    })
    expect(result.changed).toBe(false)
    expect(store.dispatch).not.toHaveBeenCalled()
  })

  it('稳态只差 port（运行时顺延）→ 不回写 port（E34：顺延不写穿持久化期望口）', () => {
    const store = makeStore({ ...STORE_DEFAULT, enabled: true })
    const result = reconcileApiServerConfig(store, {
      apiKey: STORE_DEFAULT.apiKey,
      port: 23334,
      enabled: true
    })
    expect(result.changed).toBe(false)
    expect(store.dispatch).not.toHaveBeenCalled()
    expect(store.getState().settings.apiServer.port).toBe(23333)
  })

  it('权威 key 缺失/空白 → 零 dispatch（不得把空 key 写进 store）', () => {
    for (const authority of [null, undefined, { apiKey: '', port: 1, enabled: true }, { apiKey: '   ', port: 1, enabled: true }]) {
      const store = makeStore({ ...STORE_DEFAULT })
      const result = reconcileApiServerConfig(store, authority as never)
      expect(result.changed).toBe(false)
      expect(store.dispatch).not.toHaveBeenCalled()
    }
  })
})
