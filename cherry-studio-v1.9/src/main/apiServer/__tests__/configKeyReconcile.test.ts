/**
 * WP1a（2026-12-02）：主进程 apiServer 权威 key 首启收敛（通道 A · node 面）。
 *
 * 背景证据：test_reports/ui_trial_20261202/DIAGNOSIS.md §1——首启主进程在 store 未就绪时
 * 生成临时 fallback key，store 就绪后谱内首启播种又用该临时 key 覆盖 store，形成
 * 「renderer store key ≠ 主进程 config key → AgentApiClient 全 403」分叉。
 *
 * 修复口径（单一真相源 = 主进程 config）：
 * - fallback 无磁盘缓存（true first boot）：store 已持久化 key 是用户可见侧真值 → 采纳它；
 * - 有磁盘缓存：缓存是主进程权威 → 保持缓存 key（renderer 侧对账收敛剩余差异）。
 *
 * 红先证：实现前 seeded 分支恒取 `_config` 临时 key ⇒ 用例 1 RED（得到 fallback temp 而非 store key）。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({
  storeReady: false,
  select: vi.fn(),
  dispatch: vi.fn(),
  readFileSync: vi.fn(),
  writeFileSync: vi.fn()
}))

vi.mock('../../services/ReduxService', () => ({
  reduxService: {
    isStoreReady: () => h.storeReady,
    select: (...args: unknown[]) => h.select(...args),
    dispatch: (...args: unknown[]) => h.dispatch(...args)
  }
}))

// 谱内实例（offset 231）：instanceTag != dev-default，api 期望口 23564
// 路径相对测试文件（__tests__/）→ ../portSpectrum = src/main/apiServer/portSpectrum（config.ts 的 ./portSpectrum）
vi.mock('../portSpectrum', () => ({
  instanceTag: () => 'dev-231',
  resolvePort: () => 23564
}))

vi.mock('fs', () => ({
  readFileSync: (...args: unknown[]) => h.readFileSync(...args),
  writeFileSync: (...args: unknown[]) => h.writeFileSync(...args)
}))

vi.mock('uuid', () => ({ v4: () => 'uuid-fixed' }))

import { ConfigManager } from '../config'

const noDiskCache = () => {
  h.readFileSync.mockImplementation(() => {
    throw new Error('ENOENT: no such file')
  })
}

const withDiskCache = (cfg: unknown) => {
  h.readFileSync.mockReturnValue(JSON.stringify(cfg))
}

const storeSettings = (apiKey: string) => ({
  apiServer: { enabled: false, port: 23333, host: '127.0.0.1', apiKey }
})

describe('WP1a ConfigManager：首启 apiKey 分叉收敛', () => {
  beforeEach(() => {
    h.storeReady = false
    h.select.mockReset()
    h.dispatch.mockReset()
    h.readFileSync.mockReset()
    h.writeFileSync.mockReset()
    h.writeFileSync.mockImplementation(() => undefined)
  })

  it('无磁盘缓存（true first boot）：采纳 store 已持久化 key，不再用临时 key 覆盖（主用例）', async () => {
    noDiskCache()
    const mgr = new ConfigManager()

    // 1) store 未就绪 → fallback 生成临时 key
    const fallback = await mgr.load()
    expect(fallback.apiKey).toBe('cs-sk-REDACTED')

    // 2) store 就绪，谱内首启未配置（enabled=false / port 默认）+ 已持久化 key
    h.storeReady = true
    h.select.mockResolvedValue(storeSettings('cs-sk-REDACTED'))

    const healed = await mgr.get()
    expect(healed.apiKey).toBe('cs-sk-REDACTED')
    expect(healed.enabled).toBe(true)
    expect(h.dispatch).toHaveBeenCalledWith(
      expect.objectContaining({ type: 'settings/setApiServerApiKey', payload: 'cs-sk-REDACTED' })
    )
  })

  it('有磁盘缓存：缓存仍是主进程权威（不被 store 旧值回退覆盖）', async () => {
    withDiskCache({ enabled: true, port: 23564, host: '127.0.0.1', apiKey: 'cs-sk-REDACTED' })
    const mgr = new ConfigManager()

    const fallback = await mgr.load()
    expect(fallback.apiKey).toBe('cs-sk-REDACTED')

    h.storeReady = true
    h.select.mockResolvedValue(storeSettings('cs-sk-REDACTED'))

    const healed = await mgr.get()
    expect(healed.apiKey).toBe('cs-sk-REDACTED')
    expect(h.dispatch).toHaveBeenCalledWith(
      expect.objectContaining({ type: 'settings/setApiServerApiKey', payload: 'cs-sk-REDACTED' })
    )
  })
})
