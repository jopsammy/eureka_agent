/**
 * OOM reload 二次崩溃面修复 —— rendererCrashRecovery 真值表（通道 A · main project）。
 *
 * 红先证（改前基线 = 旧 WindowService 语义：任意 reason 只看 60s 窗口，OOM 也 reload）：
 *  - RED：OOM 用例期望 notify_oom / 不 reload，旧语义返回 reload → 失败；频率上限用例期望 exit，旧语义返回 reload → 失败。
 *  - GREEN：OOM → notify_oom（不 reload/不 exit/提示用户）；非 OOM 保持 >60s reload / ≤60s exit + 滚动窗口频率上限。
 */
import path from 'node:path'

import { describe, expect, it, vi } from 'vitest'

import {
  DEFAULT_MAX_RELOADS_PER_WINDOW,
  DEFAULT_RELOAD_WINDOW_MS,
  RAPID_CRASH_WINDOW_MS,
  decideRendererCrashRecovery
} from '../rendererCrashRecovery'

const NOW = 2_000_000_000_000

describe('decideRendererCrashRecovery — OOM 路径（不得 reload）', () => {
  it('reason=oom → notify_oom：不 reload、不 exit、显式提示、记录崩溃时间', () => {
    const decision = decideRendererCrashRecovery({
      reason: 'oom',
      exitCode: -536870904,
      nowMs: NOW,
      lastCrashMs: 0,
      recentReloadTimestampsMs: []
    })

    expect(decision.action).toBe('notify_oom')
    expect(decision.shouldNotify).toBe(true)
    expect(decision.shouldReload).toBe(false)
    expect(decision.shouldExit).toBe(false)
    expect(decision.nextLastCrashMs).toBe(NOW)
    expect(decision.nextReloadTimestampsMs).toEqual([])
  })

  it('OOM 即使距上次崩溃 ≤60s 也不得走 exit，仍为 notify_oom', () => {
    const decision = decideRendererCrashRecovery({
      reason: 'oom',
      exitCode: -536870904,
      nowMs: NOW,
      lastCrashMs: NOW - 1_000
    })

    expect(decision.action).toBe('notify_oom')
    expect(decision.shouldReload).toBe(false)
    expect(decision.shouldExit).toBe(false)
  })

  it('reason 大小写/空白归一化后仍识别 OOM', () => {
    const decision = decideRendererCrashRecovery({
      reason: ' OOM ',
      exitCode: -536870904,
      nowMs: NOW,
      lastCrashMs: 0
    })

    expect(decision.action).toBe('notify_oom')
    expect(decision.shouldReload).toBe(false)
  })

  it('OOM 保留既有 reload 历史时间戳但不新增 reload 记录（并按窗口裁剪）', () => {
    const recent = [NOW - 1_000, NOW - DEFAULT_RELOAD_WINDOW_MS - 1]
    const decision = decideRendererCrashRecovery({
      reason: 'oom',
      exitCode: -536870904,
      nowMs: NOW,
      lastCrashMs: 0,
      recentReloadTimestampsMs: recent
    })

    expect(decision.action).toBe('notify_oom')
    expect(decision.nextReloadTimestampsMs).toEqual([NOW - 1_000])
    expect(recent).toEqual([NOW - 1_000, NOW - DEFAULT_RELOAD_WINDOW_MS - 1])
  })
})

describe('decideRendererCrashRecovery — 非 OOM 保持既有语义', () => {
  it('非 OOM 且距上次崩溃 >60s → reload，并写入本次 reload 时间戳', () => {
    const decision = decideRendererCrashRecovery({
      reason: 'crashed',
      exitCode: 1,
      nowMs: NOW,
      lastCrashMs: 0
    })

    expect(decision.action).toBe('reload')
    expect(decision.shouldReload).toBe(true)
    expect(decision.shouldExit).toBe(false)
    expect(decision.shouldNotify).toBe(false)
    expect(decision.nextLastCrashMs).toBe(NOW)
    expect(decision.nextReloadTimestampsMs).toEqual([NOW])
  })

  it('非 OOM 且距上次崩溃 >60s（边界 +1ms）→ reload', () => {
    const decision = decideRendererCrashRecovery({
      reason: 'crashed',
      nowMs: NOW,
      lastCrashMs: NOW - RAPID_CRASH_WINDOW_MS - 1
    })

    expect(decision.action).toBe('reload')
    expect(decision.shouldReload).toBe(true)
  })

  it('非 OOM 且距上次崩溃 ≤60s（边界恰 60s）→ exit(1) 语义', () => {
    const decision = decideRendererCrashRecovery({
      reason: 'crashed',
      nowMs: NOW,
      lastCrashMs: NOW - RAPID_CRASH_WINDOW_MS
    })

    expect(decision.action).toBe('exit')
    expect(decision.shouldExit).toBe(true)
    expect(decision.shouldReload).toBe(false)
    expect(decision.nextLastCrashMs).toBe(NOW)
  })

  it('killed 在 60s 内 → exit（保持连续崩溃退出语义）', () => {
    const decision = decideRendererCrashRecovery({
      reason: 'killed',
      exitCode: 9,
      nowMs: NOW,
      lastCrashMs: NOW - 30_000
    })

    expect(decision.action).toBe('exit')
    expect(decision.shouldExit).toBe(true)
  })

  it('连续崩溃窗口：首崩 reload，30s 后再崩 exit', () => {
    const first = decideRendererCrashRecovery({
      reason: 'crashed',
      nowMs: NOW,
      lastCrashMs: 0
    })
    expect(first.action).toBe('reload')

    const second = decideRendererCrashRecovery({
      reason: 'crashed',
      nowMs: NOW + 30_000,
      lastCrashMs: first.nextLastCrashMs,
      recentReloadTimestampsMs: first.nextReloadTimestampsMs
    })
    expect(second.action).toBe('exit')
    expect(second.shouldExit).toBe(true)
  })

  it('缺省/未知 reason 按非 OOM 兼容处理（>60s reload）', () => {
    const missing = decideRendererCrashRecovery({
      nowMs: NOW,
      lastCrashMs: 0
    })
    expect(missing.action).toBe('reload')
    expect(missing.shouldReload).toBe(true)

    const unknown = decideRendererCrashRecovery({
      reason: 'some-future-reason',
      nowMs: NOW,
      lastCrashMs: 0
    })
    expect(unknown.action).toBe('reload')
    expect(unknown.shouldReload).toBe(true)
  })

  it('缺省 reason 在 ≤60s 内仍 exit', () => {
    const decision = decideRendererCrashRecovery({
      nowMs: NOW,
      lastCrashMs: NOW - 5_000
    })
    expect(decision.action).toBe('exit')
    expect(decision.shouldExit).toBe(true)
  })
})

describe('decideRendererCrashRecovery — 自动 reload 频率上限（滚动窗口）', () => {
  it('窗口内达到上限（默认 3 次）后再崩溃 → exit 停止自动 reload', () => {
    const recent = [NOW - 3 * 60_000, NOW - 2 * 60_000, NOW - 60_000]
    const decision = decideRendererCrashRecovery({
      reason: 'crashed',
      nowMs: NOW,
      lastCrashMs: NOW - 10 * 60_000,
      recentReloadTimestampsMs: recent
    })

    expect(decision.action).toBe('exit')
    expect(decision.shouldExit).toBe(true)
    expect(decision.shouldReload).toBe(false)
    expect(decision.decisionReason).toBe('reload-rate-limit')
  })

  it('窗口外的旧 reload 记录被裁剪，不占配额', () => {
    const recent = [NOW - DEFAULT_RELOAD_WINDOW_MS - 1, NOW - DEFAULT_RELOAD_WINDOW_MS - 2, NOW - DEFAULT_RELOAD_WINDOW_MS - 3]
    const decision = decideRendererCrashRecovery({
      reason: 'crashed',
      nowMs: NOW,
      lastCrashMs: NOW - 10 * 60_000,
      recentReloadTimestampsMs: recent
    })

    expect(decision.action).toBe('reload')
    expect(decision.nextReloadTimestampsMs).toEqual([NOW])
  })

  it('可配置上限与窗口：max=2 / window=60s 时第 2 次后触发上限', () => {
    const opts = {
      reason: 'crashed',
      nowMs: NOW,
      lastCrashMs: NOW - 5 * 60_000,
      recentReloadTimestampsMs: [NOW - 30_000, NOW - 20_000],
      maxReloadsPerWindow: 2,
      reloadWindowMs: 60_000
    }
    const decision = decideRendererCrashRecovery(opts)

    expect(decision.action).toBe('exit')
    expect(decision.decisionReason).toBe('reload-rate-limit')
  })

  it('默认常量合理且导出（3 次 / 10 分钟 / 60s 连崩窗）', () => {
    expect(DEFAULT_MAX_RELOADS_PER_WINDOW).toBe(3)
    expect(DEFAULT_RELOAD_WINDOW_MS).toBe(10 * 60 * 1000)
    expect(RAPID_CRASH_WINDOW_MS).toBe(60 * 1000)
  })

  it('不修改输入数组、同输入同输出（确定性纯函数）', () => {
    const recent = [NOW - 2 * 60_000]
    const input = {
      reason: 'crashed',
      nowMs: NOW,
      lastCrashMs: 0,
      recentReloadTimestampsMs: recent
    }
    const a = decideRendererCrashRecovery(input)
    const b = decideRendererCrashRecovery(input)

    expect(a).toEqual(b)
    expect(recent).toEqual([NOW - 2 * 60_000])
    expect(input.recentReloadTimestampsMs).toBe(recent)
  })
})

describe('WindowService 接入静态接缝（无运行期副作用）', () => {
  it('WindowService render-process-gone 经 decideRendererCrashRecovery 决策，且 OOM 不 reload', async () => {
    // tests/main.setup.ts 全局 mock 了 node:fs（readFileSync 为空桩）；此处取真实 fs 只读源码。
    const realFs = await vi.importActual<typeof import('node:fs')>('node:fs')
    const src = realFs.readFileSync(path.resolve(process.cwd(), 'src/main/services/WindowService.ts'), 'utf-8')
    expect(src).toContain("from './rendererCrashRecovery'")
    expect(src).toContain('decideRendererCrashRecovery(')
    expect(src).toContain("decision.action === 'notify_oom'")
    expect(src).toContain('dialog.showErrorBox')
    // 旧的无条件 60s reload 分支不得残留
    expect(src).not.toContain('currentTime - lastCrashTime > 60 * 1000')
  })
})
