/**
 * f26 WP5 · `config/agent.ts` 三档纯逻辑单测（jsdom project，不渲染 React）。
 *
 * 覆盖（对齐 topology §三 WP5 判据）：
 * - 三档顺序固定（贤者 | 指挥 | 疯狂）
 * - `isEurekaTier` 合法 / 非法
 * - `loadEurekaTier` 缺省 sage、非法值回退 sage（显示态 = 持久态）
 * - `saveEurekaTier` 往返 + 非法档位拒绝写入
 * - `requestApplyTier`：未注入 applier 不抛错且落盘；注入 applier 后被调用一次
 * - applier 失败 → requestApplyTier 抛出且不落盘（对应 `onCommit` 抛错 → hook 回滚前档）
 * - 渲染层不持有「显示名 → 契约键」映射（TIER_LABEL_KEY 只含 i18n key）
 */
import {
  applyTierViaBridge,
  DEFAULT_EUREKA_TIER,
  EUREKA_TIER_ORDER,
  EUREKA_TIER_STORAGE_KEY,
  EUREKA_TIERS,
  interpretEurekaTierChangedEvent,
  isCompactionMenuVisible,
  isEurekaTier,
  loadEurekaTier,
  loadEurekaTierFromBridge,
  requestApplyTier,
  saveEurekaTier,
  setTierApplier,
  subscribeEurekaTierChanged,
  TIER_LABEL_KEY
} from '@renderer/config/agent'
import type { EurekaTier } from '@renderer/config/agent'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const ALL_TIERS: EurekaTier[] = ['sage', 'command', 'council', 'madness']

beforeEach(() => {
  window.localStorage.clear()
  setTierApplier(null)
})

afterEach(() => {
  setTierApplier(null)
  window.localStorage.clear()
  vi.restoreAllMocks()
})

describe('f26 WP5 · 三档枚举与顺序', () => {
  it('四档顺序固定：贤者 | 指挥 | 指挥·议会 | 疯狂', () => {
    // 红先证：以反事实顺序 ['madness','command','sage'] 断言失败证明本判据可红（red_first.txt §1）
    expect(EUREKA_TIERS).toEqual(['sage', 'command', 'council', 'madness'])
    expect(EUREKA_TIER_ORDER).toEqual(['sage', 'command', 'council', 'madness'])
    expect(DEFAULT_EUREKA_TIER).toBe('sage')
  })

  it('isEurekaTier 接受四档、拒绝其余取值', () => {
    for (const tier of ALL_TIERS) expect(isEurekaTier(tier)).toBe(true)
    // 红先证：反事实把 'madness' 当非法 → 失败（red_first.txt §2）
    for (const bad of ['', 'Sage', 'regular', 'normal', null, undefined, 0, {}, ['sage']]) {
      expect(isEurekaTier(bad)).toBe(false)
    }
  })

  it('TIER_LABEL_KEY 只承载 i18n key（不含契约键/显示名）', () => {
    expect(TIER_LABEL_KEY).toEqual({
      sage: 'eureka.mode.tier.sage',
      command: 'eureka.mode.tier.command',
      council: 'eureka.mode.tier.council',
      madness: 'eureka.mode.tier.madness'
    })
    const serialized = JSON.stringify(TIER_LABEL_KEY)
    for (const forbidden of ['常规档', '指挥档', '狂奔档', 'regular', 'preset', 'DISPLAY_TO_PRESET']) {
      expect(serialized).not.toContain(forbidden)
    }
  })
})

describe('f26 WP5 · loadEurekaTier / saveEurekaTier（显示态 = 持久态）', () => {
  it('缺省（无存储）→ sage', () => {
    // 红先证：反事实期望 'command' → 失败（red_first.txt §3）
    expect(loadEurekaTier()).toBe('sage')
  })

  it('非法存储值回退 sage', () => {
    for (const bad of ['madness2', 'COMMAND', 'normal', '']) {
      window.localStorage.setItem(EUREKA_TIER_STORAGE_KEY, bad)
      expect(loadEurekaTier()).toBe('sage')
    }
    expect(window.localStorage.getItem(EUREKA_TIER_STORAGE_KEY)).toBe('')
  })

  it('save → load 往返一致（三档逐一）', () => {
    for (const tier of ALL_TIERS) {
      saveEurekaTier(tier)
      expect(window.localStorage.getItem(EUREKA_TIER_STORAGE_KEY)).toBe(tier)
      expect(loadEurekaTier()).toBe(tier)
    }
  })

  it('saveEurekaTier 拒绝非法档位（不落盘）', () => {
    saveEurekaTier('command')
    expect(() => saveEurekaTier('normal' as unknown as EurekaTier)).toThrow()
    expect(window.localStorage.getItem(EUREKA_TIER_STORAGE_KEY)).toBe('command')
  })
})

describe('f26 WP5 · requestApplyTier（应用档位占位接口）', () => {
  it('未注入 applier：不抛错且落盘', async () => {
    await expect(requestApplyTier('command')).resolves.toBeUndefined()
    // 红先证：反事实期望未落盘（null）→ 失败（red_first.txt §4）
    expect(window.localStorage.getItem(EUREKA_TIER_STORAGE_KEY)).toBe('command')
  })

  it('注入 applier：被调用一次，参数 = tier id（不传显示名/契约键）', async () => {
    const applier = vi.fn(() => undefined)
    setTierApplier(applier)

    await requestApplyTier('madness')

    expect(applier).toHaveBeenCalledTimes(1)
    expect(applier).toHaveBeenCalledWith('madness')
    expect(window.localStorage.getItem(EUREKA_TIER_STORAGE_KEY)).toBe('madness')
  })

  it('非法档位直接抛出，applier 不被调用', async () => {
    const applier = vi.fn(() => undefined)
    setTierApplier(applier)
    await expect(requestApplyTier('preset:command' as unknown as EurekaTier)).rejects.toThrow()
    expect(applier).not.toHaveBeenCalled()
  })

  it('applier 失败 → 抛出且不落盘（onCommit 抛错 → hook 回滚前档）', async () => {
    saveEurekaTier('sage')
    const applier = vi.fn(async () => {
      throw new Error('apply failed')
    })
    setTierApplier(applier)

    await expect(requestApplyTier('madness')).rejects.toThrow('apply failed')
    expect(applier).toHaveBeenCalledTimes(1)
    // 失败不得把显示态写成真实态未达成的档位
    expect(window.localStorage.getItem(EUREKA_TIER_STORAGE_KEY)).toBe('sage')
    expect(loadEurekaTier()).toBe('sage')
  })

  it('setTierApplier(null) 解除注入后回到「仅落盘」态', async () => {
    const applier = vi.fn(() => undefined)
    setTierApplier(applier)
    setTierApplier(null)

    await requestApplyTier('command')

    expect(applier).not.toHaveBeenCalled()
    expect(loadEurekaTier()).toBe('command')
  })
})

describe('f26 WP5 · applyTierViaBridge（F3-A UI 唯一 IPC 通道）', () => {
  type ApiWindow = { api?: { eurekaApplyTier?: (tier: EurekaTier) => Promise<{ default_reply?: string; ec7_enabled?: boolean }> } }

  afterEach(() => {
    delete (window as unknown as ApiWindow).api
  })

  it('调用 window.api.eurekaApplyTier(tier)，且不再直接 fetch / 只传 tier id', async () => {
    const ipc = vi.fn(async () => ({ default_reply: 'allow', ec7_enabled: true }))
    ;(window as unknown as ApiWindow).api = { eurekaApplyTier: ipc }
    // 传入 fetch 替身（签名向后兼容），断言它**不被调用**（渲染层不再直接 fetch 模式端点）。
    const fetchImpl = vi.fn() as unknown as typeof fetch

    const data = await applyTierViaBridge('http://127.0.0.1:8770/', 'command', fetchImpl)

    expect(ipc).toHaveBeenCalledTimes(1)
    // 只传 tier id（映射在模块7 / 主进程桥侧）；不传 base URL / 令牌 / 契约键。
    expect(ipc).toHaveBeenCalledWith('command')
    expect(fetchImpl).not.toHaveBeenCalled()
    expect(data.default_reply).toBe('allow')
  })

  it('IPC reject → 向上抛（onCommit → hook 回滚前档）', async () => {
    const ipc = vi.fn(async () => {
      throw new Error('[eureka] 应用档位失败: HTTP 403')
    })
    ;(window as unknown as ApiWindow).api = { eurekaApplyTier: ipc }

    await expect(applyTierViaBridge('http://127.0.0.1:8770', 'sage')).rejects.toThrow('HTTP 403')
    expect(ipc).toHaveBeenCalledTimes(1)
  })

  it('window.api 缺失 → 抛出（fail-closed，不得静默当成功）', async () => {
    delete (window as unknown as ApiWindow).api
    const fetchImpl = vi.fn() as unknown as typeof fetch

    await expect(applyTierViaBridge('http://127.0.0.1:8770', 'sage', fetchImpl)).rejects.toThrow(
      'eurekaApplyTier'
    )
    expect(fetchImpl).not.toHaveBeenCalled()
  })

  it('非法 tier → 抛出且 IPC / fetch 均不被调用', async () => {
    const ipc = vi.fn()
    ;(window as unknown as ApiWindow).api = { eurekaApplyTier: ipc }
    const fetchImpl = vi.fn() as unknown as typeof fetch

    await expect(
      applyTierViaBridge('http://127.0.0.1:8770', 'preset:command' as EurekaTier, fetchImpl)
    ).rejects.toThrow()
    expect(ipc).not.toHaveBeenCalled()
    expect(fetchImpl).not.toHaveBeenCalled()
  })
})

describe('F3-A · loadEurekaTierFromBridge（F 启动回读行为）', () => {
  type SnapshotApiWindow = {
    api?: { eurekaGetTier?: () => Promise<{ tier?: string; mode?: string; active?: boolean }> }
  }

  afterEach(() => {
    delete (window as unknown as SnapshotApiWindow).api
  })

  it('IPC 返回合法 tier → 返回该档并落盘（启动同步）', async () => {
    const getTier = vi.fn(async () => ({ tier: 'madness', mode: '狂奔档', active: true }))
    ;(window as unknown as SnapshotApiWindow).api = { eurekaGetTier: getTier }

    const tier = await loadEurekaTierFromBridge()

    expect(tier).toBe('madness')
    expect(getTier).toHaveBeenCalledTimes(1)
    expect(window.localStorage.getItem(EUREKA_TIER_STORAGE_KEY)).toBe('madness')
    expect(loadEurekaTier()).toBe('madness')
  })

  it('IPC 返回非法/缺失 tier → null 且不覆盖本地值', async () => {
    saveEurekaTier('command')
    const getTier = vi.fn(async () => ({ tier: 'bogus' }))
    ;(window as unknown as SnapshotApiWindow).api = { eurekaGetTier: getTier }

    await expect(loadEurekaTierFromBridge()).resolves.toBeNull()
    expect(window.localStorage.getItem(EUREKA_TIER_STORAGE_KEY)).toBe('command')
  })

  it('window.api 缺失 → null（fail-safe，不抛）', async () => {
    delete (window as unknown as SnapshotApiWindow).api
    await expect(loadEurekaTierFromBridge()).resolves.toBeNull()
  })

  it('IPC reject → null（fail-safe，不抛）', async () => {
    const getTier = vi.fn(async () => {
      throw new Error('bridge down')
    })
    ;(window as unknown as SnapshotApiWindow).api = { eurekaGetTier: getTier }
    await expect(loadEurekaTierFromBridge()).resolves.toBeNull()
  })
})

describe('1.0.0-k · 跨窗口档位事件解释与订阅', () => {
  type ChangedApiWindow = {
    api?: {
      eurekaOnTierChanged?: (cb: (payload: unknown) => void) => (() => void) | void
    }
  }

  afterEach(() => {
    delete (window as unknown as ChangedApiWindow).api
    vi.restoreAllMocks()
  })

  it('interpretEurekaTierChangedEvent：合法 remote 事件 → tier + remote=true；本窗口发起 → remote=false；非法载荷 → null', () => {
    expect(interpretEurekaTierChangedEvent({ tier: 'command', isSource: false })).toEqual({
      tier: 'command',
      remote: true
    })
    expect(interpretEurekaTierChangedEvent({ tier: 'council', isSource: true })).toEqual({
      tier: 'council',
      remote: false
    })
    // 缺 isSource（旧主进程/未知形态）按非本窗口处理
    expect(interpretEurekaTierChangedEvent({ tier: 'madness' })).toEqual({ tier: 'madness', remote: true })
    for (const bad of [null, undefined, 'sage', 0, [], {}, { tier: 'bogus' }, { tier: 123 }]) {
      expect(interpretEurekaTierChangedEvent(bad)).toBeNull()
    }
  })

  it('subscribeEurekaTierChanged：订阅转发、退订幂等、退订后迟到事件不回调', () => {
    let captured: ((payload: unknown) => void) | null = null
    const unsubscribeSpy = vi.fn()
    ;(window as unknown as ChangedApiWindow).api = {
      eurekaOnTierChanged: vi.fn((cb: (payload: unknown) => void) => {
        captured = cb
        return unsubscribeSpy
      })
    }
    const listener = vi.fn()
    const off = subscribeEurekaTierChanged(listener)
    expect(captured).not.toBeNull()
    captured!({ tier: 'command' })
    expect(listener).toHaveBeenCalledWith({ tier: 'command' })

    off()
    expect(unsubscribeSpy).toHaveBeenCalledTimes(1)
    captured!({ tier: 'madness' })
    expect(listener).toHaveBeenCalledTimes(1)

    // 幂等退订：不重复调用底层退订
    off()
    expect(unsubscribeSpy).toHaveBeenCalledTimes(1)
  })

  it('subscribeEurekaTierChanged：api 缺失 / 订阅抛错 / 回调抛错均不抛且不影响后续事件', () => {
    delete (window as unknown as ChangedApiWindow).api
    expect(() => subscribeEurekaTierChanged(vi.fn())()).not.toThrow()

    const unsubscribeSpy = vi.fn()
    let captured: ((payload: unknown) => void) | null = null
    ;(window as unknown as ChangedApiWindow).api = {
      eurekaOnTierChanged: () => {
        throw new Error('ipc broken')
      }
    }
    const off = subscribeEurekaTierChanged(vi.fn())
    expect(() => off()).not.toThrow()

    ;(window as unknown as ChangedApiWindow).api = {
      eurekaOnTierChanged: (cb) => {
        captured = cb
        return unsubscribeSpy
      }
    }
    let first = true
    const listener = vi.fn(() => {
      if (first) {
        first = false
        throw new Error('render error')
      }
    })
    const off2 = subscribeEurekaTierChanged(listener)
    expect(() => captured!({ tier: 'sage' })).not.toThrow()
    expect(() => captured!({ tier: 'command' })).not.toThrow()
    expect(listener).toHaveBeenCalledTimes(2)
    off2()
  })
})

describe('人类手动压缩入口 · 全档可见（agent 暴露仍按档位）', () => {
  it('sage/command/council/madness 全部 true（人类入口与 agent 暴露解耦）', () => {
    for (const tier of ALL_TIERS) {
      expect(isCompactionMenuVisible(tier)).toBe(true)
    }
  })
})

// 红先证（反事实断言，期望 AssertionError）：由 F3_UI_RED_FIRST=1 启用，
// run_red.py 断言「渲染层仍直接 fetch」这一反事实能红（证明本判据有区分力、非恒真）。
const F3_UI_RED = process.env.F3_UI_RED_FIRST === '1'

describe.skipIf(!F3_UI_RED)('F3-A · 红先证（反事实断言，期望 AssertionError）', () => {
  type RedWindow = { api?: { eurekaApplyTier?: (tier: EurekaTier) => Promise<{ default_reply?: string }> } }

  afterEach(() => {
    delete (window as unknown as RedWindow).api
  })

  it('red_first_renderer_still_directly_fetches', async () => {
    const fetchImpl = vi.fn()
    ;(window as unknown as RedWindow).api = { eurekaApplyTier: vi.fn(async () => ({})) }
    await applyTierViaBridge('http://127.0.0.1:8770', 'command', fetchImpl as unknown as typeof fetch)
    // 反事实期望：若渲染层仍直接 fetch，则 fetchImpl 会被调用；当前实现只走 IPC → 此处必红。
    expect(fetchImpl).toHaveBeenCalled()
  })
})
