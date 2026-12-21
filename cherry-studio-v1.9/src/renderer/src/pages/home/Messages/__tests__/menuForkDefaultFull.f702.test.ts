import { readFileSync } from 'node:fs'

import { describe, expect, it } from 'vitest'

/**
 * 2026-12-11（叶 G）：现场「fork 后只有用户上一次输出、没有上下文」反复出现。
 *
 * 归因：消息菜单曾同时暴露默认 full 与 exclusive「从此处分叉」；用户实际点到 exclusive，
 * 得到 raw 分支（缺父会话后段）。修复：**GUI 菜单只保留 full**（整会话有效上下文）；
 * exclusive API 保留（底层 `fork(messageId)` / TUI `/fork <mid>`），但不在 GUI 菜单暴露。
 *
 * 本测试为静态结构断言（jsdom 无 config include 面可渲染；见 AGENTS §4.8）。
 */

const read = (rel: string): string => readFileSync(new URL(rel, import.meta.url), 'utf8')

const menubarSource = read('../MessageMenubar.tsx')
const opsSource = read('../../../../hooks/useMessageOperations.ts')

describe('消息菜单分叉：仅 full（无 exclusive 歧义入口）', () => {
  it('默认 fork 项走 full（handleForkFull → eurekaActions.forkFull）', () => {
    expect(menubarSource).toContain('eurekaActions.forkFull')
    expect(menubarSource).toMatch(/key: 'eureka-fork'[\s\S]{0,400}handleForkFull\(\)/)
  })

  it('默认 full 项不因首条/未同步禁用（仅 !eurekaCapabilityEnabled；首条 assistant 可用）', () => {
    expect(menubarSource).toMatch(/key: 'eureka-fork'[\s\S]{0,300}disabled: !eurekaCapabilityEnabled\b/)
    // exclusive 的 forkDisabled 约束已随入口移除（不再有 disabled: forkDisabled）
    expect(menubarSource).not.toMatch(/disabled:\s*forkDisabled\b/)
    expect(menubarSource).not.toContain('forkDisabledHint')
  })

  it('不再暴露 exclusive「从此处分叉」', () => {
    expect(menubarSource).not.toContain("key: 'eureka-fork-from-here'")
    expect(menubarSource).not.toContain('eurekaActions.fork(message.id)')
    expect(menubarSource).not.toContain('data-eureka-fork-mode="exclusive"')
    expect(menubarSource).not.toContain('handleForkFromHere')
  })

  it('「再次分叉」= full + nonce（新 child）', () => {
    expect(menubarSource).toMatch(/key: 'eureka-fork-again'[\s\S]{0,400}handleForkFull\(\{\s*nonce:/)
  })

  it('主 label 用 forkSession', () => {
    expect(menubarSource).toContain('messageMenubar.eureka.forkSession')
  })

  it('底层 forkFull 能力仍在 hook（exclusive fork API 不删）', () => {
    expect(opsSource).toContain('forkFull')
    expect(opsSource).toContain('async (messageId: string, options?: { nonce?: string })')
  })
})
