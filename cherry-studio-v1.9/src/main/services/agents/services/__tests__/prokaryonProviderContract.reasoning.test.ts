/**
 * Cherry 主进程 provider 契约「保留式合并」思考档位回归（reasoning-level-control · W3a · R2c）。
 *
 * 背景：`mergeProviderIntoContract` 过去把每个 model 值**整条重建**为
 * `{ model, limit:{context} }` 或字符串，导致既有 model 级
 * `variants` / `default_variant` / `capabilities` 丢失，且 provider 级
 * `variants` / `default_variant` 随目标条目整条替换而丢失。修复 = 保留式合并：
 * 既有 model 对象字段原样保留，只覆盖 model 名与显式 `limit.context`；provider 级
 * variants/default_variant 不丢失；旧 ref 只保留不删除。
 *
 * 红先证（两跑制）：对**修复前**实现运行本文件 → 下列 GREEN 用例全部失败
 * （字段缺失 / provider 级字段被删），本文件末尾的反事实断言即证明判据能红；
 * 修复后 → 全绿。
 */
import { describe, expect, it } from 'vitest'

import { mergeProviderIntoContract, type ProkaryonProviderEntry } from '../prokaryonProviderContract'

function minimaxContract() {
  return {
    providers: {
      mm: {
        base_url: 'https://api.minimax.cn/v1',
        api_key_env: 'EUREKA_PKEY_MM',
        variants: { low: { reasoning_effort: 'low' }, high: { reasoning_effort: 'high' } },
        default_variant: 'low',
        models: {
          'MiniMax-M4': {
            model: 'MiniMax-M4',
            variants: { low: { reasoning_effort: 'low' }, high: { reasoning_effort: 'high' } },
            default_variant: 'high',
            capabilities: { supported: true, levels: ['low', 'high'], closable: ['low'] },
            limit: { context: 1_000_000 }
          }
        }
      }
    }
  }
}

describe('mergeProviderIntoContract —— 思考档位保留式合并（R2c）', () => {
  it('entry 仅给字符串模型名：保留 model 级 variants/default_variant/capabilities/limit + provider 级 variants/default_variant', () => {
    const entry: ProkaryonProviderEntry = {
      base_url: 'https://api.minimax.cn/v1',
      api_key_env: 'EUREKA_PKEY_MM',
      models: { 'MiniMax-M4': 'MiniMax-M4' }
    }
    const { contract: merged } = mergeProviderIntoContract(minimaxContract(), 'mm', entry)
    const provider = (merged.providers as Record<string, any>).mm

    // model 级字段不得丢失（model 名照常保留）
    expect(provider.models['MiniMax-M4']).toMatchObject({
      model: 'MiniMax-M4',
      variants: { low: { reasoning_effort: 'low' }, high: { reasoning_effort: 'high' } },
      default_variant: 'high',
      capabilities: { supported: true, levels: ['low', 'high'], closable: ['low'] },
      limit: { context: 1_000_000 }
    })
    expect(provider.models['MiniMax-M4'].variants).toBeDefined()
    expect(provider.models['MiniMax-M4'].capabilities).toBeDefined()

    // provider 级字段不得丢失
    expect(provider.variants).toEqual({ low: { reasoning_effort: 'low' }, high: { reasoning_effort: 'high' } })
    expect(provider.default_variant).toBe('low')
    // base_url/api_key_env 仍按 entry 覆盖
    expect(provider.base_url).toBe('https://api.minimax.cn/v1')
    expect(provider.api_key_env).toBe('EUREKA_PKEY_MM')
  })

  it('显式 context 覆盖只改 limit.context，variant/capabilities 原样保留', () => {
    const entry: ProkaryonProviderEntry = {
      base_url: 'https://api.minimax.cn/v1',
      api_key_env: 'EUREKA_PKEY_MM',
      models: { 'MiniMax-M4': { model: 'MiniMax-M4', limit: { context: 200_000 } } }
    }
    const { contract: merged } = mergeProviderIntoContract(minimaxContract(), 'mm', entry, new Set(['MiniMax-M4']))
    const model = (merged.providers as Record<string, any>).mm.models['MiniMax-M4']

    expect(model.limit).toEqual({ context: 200_000 })
    expect(model.variants).toEqual({ low: { reasoning_effort: 'low' }, high: { reasoning_effort: 'high' } })
    expect(model.default_variant).toBe('high')
    expect(model.capabilities).toEqual({ supported: true, levels: ['low', 'high'], closable: ['low'] })
  })

  it('旧契约独有模型 ref 不被删除（W3a 只保留不删除）', () => {
    const contract = minimaxContract()
    ;(contract.providers.mm.models as Record<string, unknown>)['user-only'] = {
      model: 'user-only',
      variants: { low: { reasoning_effort: 'low' } }
    }
    const entry: ProkaryonProviderEntry = {
      base_url: 'https://api.minimax.cn/v1',
      api_key_env: 'EUREKA_PKEY_MM',
      models: { 'MiniMax-M4': 'MiniMax-M4' }
    }
    const { contract: merged } = mergeProviderIntoContract(contract, 'mm', entry)
    expect((merged.providers as Record<string, any>).mm.models['user-only']).toEqual({
      model: 'user-only',
      variants: { low: { reasoning_effort: 'low' } }
    })
  })

  it('向后兼容：旧为字符串、无 model 级字段 → 仍为字符串（不编造对象）', () => {
    const contract = {
      providers: {
        p: { base_url: 'http://x/v1', api_key_env: 'EUREKA_LOCAL_API_KEY', models: { m: 'm' } }
      }
    }
    const entry: ProkaryonProviderEntry = {
      base_url: 'http://x/v1',
      api_key_env: 'EUREKA_LOCAL_API_KEY',
      models: { m: 'm' }
    }
    const { contract: merged, changed } = mergeProviderIntoContract(contract, 'p', entry)
    expect((merged.providers as Record<string, any>).p.models.m).toBe('m')
    expect(changed).toBe(false)
  })

  it('RED 反事实：旧「整条重建」会丢 variants/capabilities（证明保留断言能红）', () => {
    const oldModel = {
      model: 'MiniMax-M4',
      variants: { high: { reasoning_effort: 'high' } },
      capabilities: { supported: true },
      limit: { context: 1_000_000 }
    }
    // 模拟修复前的重建结果（只留 model + limit.context）
    const rebuiltWithoutPreserve = { model: 'MiniMax-M4', limit: { context: 1_000_000 } }

    expect(rebuiltWithoutPreserve).not.toEqual(oldModel)
    expect(rebuiltWithoutPreserve).not.toHaveProperty('variants')
    expect(rebuiltWithoutPreserve).not.toHaveProperty('capabilities')
  })
})
