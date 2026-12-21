/**
 * E60（F14d/SB8·L3，2026-10-02）：多开寻址漂移定向用例。
 *
 * 缺陷（红，带实证）：dev 实例 API Server 顺延到 23334，而 23333 被正式版占用；
 * 渲染层旧码按持久化期望口 23333 寻址 ⇒ 打错口 ⇒「Failed to list agents.」
 * （实证链 evidence/SB2/o3_live/00_SB2_O3_live_iv4_report.md:100/124/135）。
 *
 * 不变量（三选一之失败关闭/对账收口）：渲染寻址口 = 本实例运行时实际口；
 * 运行时实际口缺席时回退持久化期望口（逐位等价改前，不劣化）。
 * 纯函数、事件驱动，无时间窗口断言，无需标定 N。
 */

import { describe, expect, it } from 'vitest'

import { resolveAgentBaseURL } from '../agentBaseURL'

const base = { enabled: true, host: '127.0.0.1', port: 23333, apiKey: 'cs-sk-test' }

describe('E60：渲染层寻址优先取运行时实际口', () => {
  it('运行时实际口在场时必须用它（绿：正式版占 23333 → dev 打 23334）', () => {
    expect(resolveAgentBaseURL(base, 23334)).toBe('http://127.0.0.1:23334')
  })

  it('运行时实际口缺席时回退持久化期望口（不劣化，逐位等价改前）', () => {
    expect(resolveAgentBaseURL(base)).toBe('http://127.0.0.1:23333')
    expect(resolveAgentBaseURL(base, null)).toBe('http://127.0.0.1:23333')
  })

  it('负向对照（消融在案）：去掉覆盖后同输入落到期望口 23333 ≠ 实际 23334', () => {
    // 这正是旧码行为：无覆盖路径 ⇒ 渲染层向 23333（正式版）发请求。
    const withoutOverride = resolveAgentBaseURL(base)
    const withOverride = resolveAgentBaseURL(base, 23334)
    expect(withoutOverride).not.toBe(withOverride)
    expect(withoutOverride).toBe('http://127.0.0.1:23333')
    expect(withOverride).toBe('http://127.0.0.1:23334')
  })

  it('host 自带协议时保持原样（不重复加 http://）', () => {
    expect(resolveAgentBaseURL({ ...base, host: 'https://example.test' }, 24444)).toBe(
      'https://example.test:24444'
    )
    expect(resolveAgentBaseURL({ ...base, host: 'http://example.test' }, 24444)).toBe(
      'http://example.test:24444'
    )
  })
})
